"""Build a release ZIP from a reviewed commit. No tag or deployment is created."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

from tools import engine_registry as registry
from tools.stage_proof_image import source_path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = 'thematic-evolution-ai-video-generator'


def verify_payload(archive, prefix, version, state):
    def read(name):
        return archive.read(prefix + name)

    key = json.loads(read('engine-versions.json'))[version]
    if not re.fullmatch('[a-f0-9]{64}', key):
        raise ValueError('Expected a pinned release digest')
    release = registry.resolve_private(state, key)
    for name, expected in release['files'].items():
        path = source_path(name)
        if hashlib.sha256(read(path)).hexdigest() != expected:
            raise ValueError(f'Packaged file differs from the registered engine: {path}')
    return key


def verify_hybrid(archive, prefix, version, catalog):
    """Reconstruct the candidate input hashes from the ZIP, independent of the checkout."""
    from tools.hybrid.deployment import CONTEXT
    from tools.hybrid.files import signature
    from tools.hybrid.models import animation_rows
    from tools.hybrid.providers import releases

    def read(name):
        return archive.read(prefix + name)

    key = json.loads(read('tools/hybrid/versions.json'))[version]
    if not re.fullmatch('[a-f0-9]{64}', key):
        raise ValueError('Expected an immutable hybrid release ID')
    _, release = releases.resolve(catalog, key)
    rows = animation_rows(json.loads(read('tools/hybrid/models.json'))['huggingface'])
    files = {Path(name).name: hashlib.sha256(read(name)).hexdigest() for name in CONTEXT}
    files['models.json'] = hashlib.sha256(json.dumps(rows).encode()).hexdigest()
    if (rows != release['models'] or signature(files) != release['context']
            or any(files.get(k) != v for k, v in release['contracts'].items())):
        raise ValueError('Packaged hybrid files differ from the registered candidate')
    return key


def verify_version(archive, prefix, version):
    notes = archive.read(prefix + 'RELEASE-NOTES.md').decode()
    if version not in notes.splitlines()[0].split():
        raise ValueError('Update RELEASE-NOTES.md for this version')
    if version.startswith('v1.'):
        _, state = registry.read_public()
        return verify_payload(archive, prefix, version, state)

    import modal
    from tools.hybrid import deployment
    from tools.hybrid.providers import releases

    catalog = deployment.volume(modal, releases.CATALOG)
    return verify_hybrid(archive, prefix, version, catalog)


def verify_extracted(source=ROOT):
    commands = [['-m', 'unittest', 'discover', '-s', 'tests']]
    if (source / 'tools/hybrid/versions.json').exists():
        board = 'samples/porcelain-passage.json'
        commands.extend([['visualizer', 'plan', board],
                         ['visualizer', 'produce', board, '--through', '4']])
    commands.append(['chain_flux.py', '--storyboard', 'samples/storyboard_miles_from_mars.json',
                     '--dry-run', '--modulate'])
    for args in commands:
        subprocess.run([sys.executable, '-B', *args], cwd=source,
                       stdout=subprocess.DEVNULL, check=True)


def build(version, output, ref='HEAD', image=None):
    if not re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+', version):
        raise ValueError('Use a version such as v1.3.0')
    prefix = f'{PROJECT}-{version}/'
    path = output / (prefix[:-1] + '.zip')
    if path.exists():
        raise FileExistsError(path)
    commit = subprocess.check_output(
        ['git', 'rev-parse', '--verify', '--end-of-options', ref + '^{commit}'],
        cwd=ROOT, text=True).strip()
    payload = subprocess.check_output(
        ['git', '-c', 'core.autocrlf=false', 'archive', '--format=zip', '--prefix=' + prefix,
         commit, '--', '.'], cwd=ROOT)
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        release = verify_version(archive, prefix, version)
        if image:
            # Unpack into a Linux filesystem. Windows bind mounts change link semantics.
            program = """
import io, os, sys, zipfile
with zipfile.ZipFile(io.BytesIO(sys.stdin.buffer.read())) as archive:
    archive.extractall()
os.chdir(sys.argv[1])
sys.path.insert(0, os.getcwd())
from tools.package_release import verify_extracted
verify_extracted()
"""
            subprocess.run(['docker', 'run', '--rm', '-i', '--pull=never', '--network=none',
                            '--read-only', '--tmpfs', '/tmp:exec', '-w', '/tmp',
                            '--entrypoint', 'python', image, '-B', '-c', program, prefix],
                           input=payload, check=True)
        else:
            with tempfile.TemporaryDirectory() as temp:
                archive.extractall(temp)
                verify_extracted(Path(temp) / prefix)
    output.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(payload)
    print(f'Commit {commit}\nEngine {release}\nZIP {path}\nSHA-256 {hashlib.sha256(payload).hexdigest()}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('version')
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--ref', default='HEAD')
    parser.add_argument('--test-image', help='Run the full suite in this local Linux Docker image')
    args = parser.parse_args()
    build(args.version, args.output, args.ref, args.test_image)
