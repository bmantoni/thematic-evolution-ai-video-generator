"""Read a private, data-only bundle into a verified in-memory snapshot.

The caller selects a trusted input directory and a separate output directory.
manifest.json contains version 1, storyboard and starter relative filenames,
a references array, and a sha256 object mapping every payload name to its
lowercase SHA-256. The manifest is excluded from its own digest inventory.
No file is created. Consumers must use the returned bytes, never reopen paths.
"""
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
from types import MappingProxyType
from typing import Mapping

from render_settings import DEFAULT_LIMITS
from render_validation import RenderPlan, validate_storyboard


@dataclass(frozen=True)
class RenderInputs:
    manifest_sha256: str
    hashes: Mapping[str, str]
    storyboard_bytes: bytes
    starter_bytes: bytes
    references: Mapping[str, bytes]
    plan: RenderPlan
    output: Path

    @property
    def storyboard(self):
        # Return a fresh object so callers cannot mutate the verified snapshot.
        return json.loads(self.storyboard_bytes.decode('utf-8'))


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON key')
        result[key] = value
    return result


def _constant(value):
    raise ValueError('Non-finite JSON number')


def _integer(value):
    if len(value.lstrip('-')) > 20:
        raise ValueError('Excessive JSON integer')
    return int(value)


def _json(data, limit, limits):
    if not 0 < len(data) <= limit:
        raise ValueError('JSON byte limit exceeded or empty JSON')
    try:
        text = data.decode('utf-8')
        # Bound nesting before json.loads constructs containers.
        depth = 0
        quoted = escaped = False
        for char in text:
            if quoted:
                if escaped:
                    escaped = False
                elif char == '\\':
                    escaped = True
                elif char == '"':
                    quoted = False
            elif char == '"':
                quoted = True
            elif char in '[{':
                depth += 1
                if depth > limits.max_json_depth:
                    raise ValueError('JSON nesting limit exceeded')
            elif char in ']}':
                depth -= 1
        value = json.loads(text, object_pairs_hook=_pairs, parse_constant=_constant,
                           parse_int=_integer)
        pending = [value]
        count = 0
        while pending:
            item = pending.pop()
            count += 1
            if count > limits.max_json_nodes:
                raise ValueError('JSON node limit exceeded')
            if isinstance(item, dict):
                pending.extend(item.keys())
                pending.extend(item.values())
            elif isinstance(item, list):
                pending.extend(item)
            elif isinstance(item, float) and not math.isfinite(item):
                raise ValueError('Non-finite JSON number')
            elif isinstance(item, str):
                item.encode('utf-8')
        if not isinstance(value, dict):
            raise ValueError('Expected a JSON object')
        return value
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError('Invalid UTF-8 JSON') from exc


def _name(name):
    if not isinstance(name, str) or len(name) > 240:
        raise ValueError('Invalid bundle path')
    parts = name.split('/')
    if len(parts) > 4 or any(
            not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,95}', part)
            or part.endswith('.') for part in parts):
        raise ValueError('Expected a safe relative bundle path')
    return name


def _inventory(manifest, limits):
    if (set(manifest) != {'version', 'storyboard', 'starter', 'references', 'sha256'}
            or type(manifest['version']) is not int or manifest['version'] != 1):
        raise ValueError('Expected private manifest version 1 and exact fields')
    board = _name(manifest['storyboard'])
    starter = _name(manifest['starter'])
    refs = manifest['references']
    if not isinstance(refs, list) or len(refs) > limits.max_references:
        raise ValueError('Invalid or excessive reference inventory')
    names = [board, starter] + [_name(name) for name in refs]
    if not board.lower().endswith('.json') or '/' in board:
        raise ValueError('Storyboard must be a JSON file at the bundle root')
    if any(not name.lower().endswith(('.png', '.jpg', '.jpeg')) for name in names[1:]):
        raise ValueError('Expected PNG or JPEG image names')
    if len({name.casefold() for name in names + ['manifest.json']}) != len(names) + 1:
        raise ValueError('Duplicate or reserved bundle path')
    hashes = manifest['sha256']
    if not isinstance(hashes, dict) or set(hashes) != set(names):
        raise ValueError('Manifest hashes must cover exactly the declared files')
    if any(not isinstance(digest, str) or not re.fullmatch('[0-9a-f]{64}', digest)
           for digest in hashes.values()):
        raise ValueError('Expected lowercase SHA-256 digests')
    return board, starter, refs, hashes


def _directory(path):
    path = Path(path)
    if '..' in path.parts:
        raise ValueError('Parent traversal is forbidden')
    path = path.absolute()
    for component in reversed((path, *path.parents)):
        if component.is_symlink():
            raise ValueError('Directory links are forbidden')
    return path.resolve(strict=False)


def _read(parent, name, limit):
    info = os.stat(name, dir_fd=parent, follow_symlinks=False)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError('Bundle files must be regular files without links')
    if not 0 < info.st_size <= limit:
        raise ValueError('Bundle file byte limit exceeded or empty file')
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    fd = os.open(name, flags, dir_fd=parent)
    with os.fdopen(fd, 'rb') as stream:
        opened = os.fstat(fd)
        if (not stat.S_ISREG(opened.st_mode) or opened.st_nlink != 1
                or not os.path.samestat(info, opened)):
            raise ValueError('Bundle file changed during validation')
        data = stream.read(limit + 1)
        if len(data) != info.st_size or len(data) > limit:
            raise ValueError('Bundle file changed or exceeded byte limit')
        return data


def _payloads(root_fd, board, hashes, limits, manifest_size):
    remaining = limits.max_bundle_bytes - manifest_size
    payloads = {}
    directories = {prefix for name in hashes for prefix in (
        '/'.join(name.split('/')[:i]) for i in range(1, len(name.split('/'))))}
    if directories & (set(hashes) | {'manifest.json'}):
        raise ValueError('Bundle file and directory paths conflict')

    def visit(parent, prefix):
        nonlocal remaining
        with os.scandir(parent) as entries:
            for entry in entries:
                name = prefix + entry.name
                if name == 'manifest.json':
                    continue
                if name in directories:
                    if not entry.is_dir(follow_symlinks=False):
                        raise ValueError('Expected a real bundle directory without links')
                    child = os.open(entry.name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                                    dir_fd=parent)
                    try:
                        visit(child, name + '/')
                    finally:
                        os.close(child)
                elif name in hashes:
                    cap = limits.max_storyboard_bytes if name == board else limits.max_image_bytes
                    data = _read(parent, entry.name, min(remaining, cap))
                    remaining -= len(data)
                    if hashlib.sha256(data).hexdigest() != hashes[name]:
                        raise ValueError('Bundle SHA-256 mismatch')
                    payloads[name] = data
                else:
                    raise ValueError('Undeclared bundle file or directory')
    visit(root_fd, '')
    if set(payloads) != set(hashes):
        raise ValueError('Missing declared bundle file')
    return payloads


def validate_bundle(directory, output, *, limits=DEFAULT_LIMITS, expected_manifest_sha256=None,
                    local_scenes=False):
    """Validate a Linux/Modal directory and return an immutable payload snapshot.

    Output is a caller-selected fresh job directory outside the input tree.
    A trusted expected manifest digest can pin repeated preflight reads.
    """
    if not all(hasattr(os, flag) for flag in ('O_NOFOLLOW', 'O_DIRECTORY', 'O_NONBLOCK')):
        raise ValueError('Private bundle validation requires no-follow directory access')
    try:
        root = _directory(directory)
        destination = _directory(output)
        if root == destination or root in destination.parents or destination in root.parents:
            raise ValueError('Input and output directories must be separate')
        if destination.exists():
            raise ValueError('Output job directory already exists')
        if not destination.parent.is_dir():
            raise ValueError('Output parent must be an existing trusted directory')
        root_fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            raw = _read(root_fd, 'manifest.json', min(limits.max_manifest_bytes,
                                                       limits.max_bundle_bytes))
            digest = hashlib.sha256(raw).hexdigest()
            if expected_manifest_sha256 is not None and digest != expected_manifest_sha256:
                raise ValueError('Pinned manifest SHA-256 mismatch')
            manifest = _json(raw, limits.max_manifest_bytes, limits)
            board, starter, names, hashes = _inventory(manifest, limits)
            payloads = _payloads(root_fd, board, hashes, limits, len(raw))
        finally:
            os.close(root_fd)
        storyboard = _json(payloads[board], limits.max_storyboard_bytes, limits)
        if storyboard.get('start_image') != starter:
            raise ValueError('start_image must match the declared starter')
        references = {name: payloads[name] for name in names}
        plan = validate_storyboard(storyboard, payloads[starter], references, limits,
                                   local_scenes=local_scenes)
        return RenderInputs(digest, MappingProxyType(hashes), payloads[board],
                            payloads[starter], MappingProxyType(references), plan, destination)
    except OSError as exc:
        raise ValueError('Cannot safely read private bundle or resolve output directory') from exc
