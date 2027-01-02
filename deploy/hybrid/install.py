"""Install the reviewed ComfyUI archive and verify Triton's compiler prerequisites."""
import ctypes
import hashlib
import io
from pathlib import Path
import subprocess
import sysconfig
import tarfile
import tempfile
from urllib.request import urlopen


REVISION = 'a277b5bf213e8a44fa34817b7770b54f86ef4cea'
SHA256 = 'adc831a3215d6181a8b3f6e801222a710f3baa8056101b9afdca1a05ed4973a3'


def install():
    with urlopen('https://codeload.github.com/Comfy-Org/ComfyUI/tar.gz/'+REVISION, timeout=90) as src:
        data = src.read(64 * 1024 * 1024)
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError('Unexpected ComfyUI archive')
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as archive:
        archive.extractall('/opt', filter='data')
    Path('/opt/ComfyUI-'+REVISION).rename('/opt/ComfyUI')
    with tempfile.TemporaryDirectory() as tmp:
        library = tmp+'/probe.so'
        subprocess.run(['gcc', '-x', 'c', '-I'+sysconfig.get_paths()['include'],
                        '-shared', '-fPIC', '-o', library, '-'],
                       input=b'#include <Python.h>\nint probe(void) { return 23; }\n', check=True)
        if ctypes.CDLL(library).probe() != 23:
            raise ValueError('Compiler probe failed')


if __name__ == '__main__':
    install()
