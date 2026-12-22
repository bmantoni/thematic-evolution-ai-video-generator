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
from tools.stage_proof_image import DEFINITION

ROOT = Path(__file__).resolve().parents[1]
PROJECT = 'thematic-evolution-ai-video-generator'


def verify_payload(archive, prefix, version, state):
    def read(name):
        return archive.read(prefix + name)

    if version not in read('RELEASE-NOTES.md').decode().splitlines()[0].split():
        raise ValueError('Update RELEASE-NOTES.md for this version')
    key = json.loads(read('engine-versions.json'))[version]
    if not re.fullmatch('[a-f0-9]{64}', key):
        raise ValueError('Expected a pinned release digest')
    release = registry.resolve_private(state, key)
    for name, expected in release['files'].items():
        path = 'deploy/proof/' + name if name in DEFINITION else name
        if hashlib.sha256(read(path)).hexdigest() != expected:
            raise ValueError(f'Packaged file differs from the registered engine: {path}')
    return key


def verify_extracted(source=ROOT):
    for args in (['-m', 'unittest', 'discover', '-s', 'tests'],
                 ['chain_flux.py', '--storyboard', 'samples/storyboard_miles_from_mars.json',
                  '--dry-run', '--modulate']):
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
         commit, '--', '.', ':(exclude).autonomous/tasks'], cwd=ROOT)
    _, state = registry.read_public()
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        release = verify_payload(archive, prefix, version, state)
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
