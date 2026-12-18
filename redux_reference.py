"""Resolve storyboard references and attach the optional Redux conditioning branch."""
import copy
import hashlib
import io
import json
import random
from pathlib import Path

from PIL import Image

from storyboard_timing import number

FORMATS = {'.png', '.jpg', '.jpeg', '.webp'}
VISION_MODEL = 'sigclip_vision_patch14_384.safetensors'
STYLE_MODEL = 'flux1-redux-dev.safetensors'
LIBRARY = Path(__file__).resolve().with_name('references')
BRANCH_VERSION = 1


def read_image(data):
    with Image.open(io.BytesIO(data)) as image:
        return image.convert('RGB')


class References:
    def __init__(self, storyboard, directory, output, resume=False, *, declared_assets=None):
        # Private callers supply the already validated bytes. Never fall back to
        # the working directory or the local reference library in this mode.
        self.declared_assets = declared_assets
        self.directory = directory
        self.archive = output / 'redux_references'
        self.seed = storyboard.get('reference_seed', 0)
        if type(self.seed) is not int or not 0 <= self.seed < 2**64:
            raise ValueError('reference_seed must be an unsigned 64-bit integer')
        self.active = None
        self.strength = 1.0
        self.activations = []
        self.assets = {}
        self.candidates = None
        self.saved = None
        if resume and self.archive.exists():
            self.saved = json.loads((self.archive / 'index.json').read_text(encoding='utf-8'))

    def apply(self, event, frame):
        if 'reference_strength' in event:
            self.strength = number(event['reference_strength'], 'reference_strength')
            if self.strength <= 0:
                raise ValueError('reference_strength must be positive; set reference_image to null to disable')
        if 'reference_image' not in event:
            return
        requested = event['reference_image']
        if requested is None:
            self.active = None
            return
        if not isinstance(requested, str) or not requested.strip():
            raise ValueError('reference_image must be a path, random, or null')
        if self.declared_assets is not None and (
                requested == 'random' or requested not in self.declared_assets):
            raise ValueError('Expected a declared private reference_image')
        index = len(self.activations)
        if self.saved is not None:
            saved = self.saved['activations']
            if index >= len(saved) or (saved[index]['frame'], saved[index]['request']) != (frame, requested):
                raise ValueError('Reference activations differ from the archived render')
            identity = saved[index]['reference']
            if self.declared_assets is None:
                data = (self.archive / identity['sha256']).read_bytes()
            else:
                data = self.declared_assets[requested]
            if hashlib.sha256(data).hexdigest() != identity['sha256']:
                raise ValueError('Archived Redux reference checksum mismatch')
        else:
            path, data = self.choose(requested, index)
            identity = {'name': path.name, 'sha256': hashlib.sha256(data).hexdigest()}
        self.assets[identity['sha256']] = data
        self.active = identity
        self.activations.append({'frame': frame, 'request': requested, 'reference': identity})

    def choose(self, requested, index):
        if self.declared_assets is not None:
            if requested == 'random' or requested not in self.declared_assets:
                raise ValueError('Expected a declared private reference_image')
            return Path(requested), self.declared_assets[requested]
        if requested != 'random':
            path = self.directory / requested
            if not path.is_file():
                path = Path(requested)
            if path.suffix.lower() not in FORMATS or not path.is_file():
                raise ValueError(f'Expected a local PNG, JPEG or WebP reference: {requested}')
            data = path.read_bytes()
            read_image(data)
            return path, data
        if self.candidates is None:
            self.candidates = []
            for path in sorted(LIBRARY.glob('*'), key=lambda p: (p.name.casefold(), p.name)):
                if path.is_file() and path.suffix.lower() in FORMATS:
                    try:
                        data = path.read_bytes()
                        read_image(data)
                    except (OSError, ValueError):
                        continue
                    self.candidates.append((path, data))
            if not self.candidates:
                raise ValueError(f'No readable PNG, JPEG or WebP references in {LIBRARY}')
        return random.Random(f'redux:{self.seed}:{index}').choice(self.candidates)

    def plan_fields(self):
        if self.active is not None:
            return {'redux_reference': self.active, 'reference_strength': self.strength}
        return {}

    def metadata(self):
        return {'version': BRANCH_VERSION, 'seed': self.seed, 'activations': self.activations,
                'vision_model': VISION_MODEL, 'style_model': STYLE_MODEL}

    def save(self, write_json):
        if not self.activations:
            return
        self.archive.mkdir()
        for digest, data in self.assets.items():
            (self.archive / digest).write_bytes(data)
        write_json(self.archive / 'index.json', self.metadata())


def add_branch(graph, filename, strength):
    """Attach only to the positive conditioning socket of the current sampler."""
    ids = ('23001', '23002', '23003', '23004', '23005')
    if any(node in graph for node in ids):
        raise ValueError('Workflow uses node IDs reserved for the Redux branch')
    load, vision, encode, style, apply = ids
    positive = graph['56:52']['inputs']['positive']
    graph.update({
        load: {'class_type': 'LoadImage', 'inputs': {'image': filename}},
        vision: {'class_type': 'CLIPVisionLoader', 'inputs': {'clip_name': VISION_MODEL}},
        encode: {'class_type': 'CLIPVisionEncode', 'inputs': {
            'clip_vision': [vision, 0], 'image': [load, 0], 'crop': 'center'}},
        style: {'class_type': 'StyleModelLoader', 'inputs': {'style_model_name': STYLE_MODEL}},
        apply: {'class_type': 'StyleModelApply', 'inputs': {
            'conditioning': copy.copy(positive), 'style_model': [style, 0],
            'clip_vision_output': [encode, 0], 'strength': strength, 'strength_type': 'multiply'}},
    })
    graph['56:52']['inputs']['positive'] = [apply, 0]
