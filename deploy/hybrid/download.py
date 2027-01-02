"""One CPU-only transfer from public, immutable Hugging Face revisions."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from urllib.request import urlopen


def provision(root, models):
    # An interrupted installation can leave verified files. Never replace them.
    if (root/'ok.json').exists():
        raise ValueError('Volume already has a receipt')
    for repo, revision, source, kind, size, digest in models:
        path = root/kind/Path(source).name
        path.parent.mkdir(exist_ok=True)
        if path.exists():
            with path.open('rb') as stream:
                if path.stat().st_size != size or hashlib.file_digest(stream, 'sha256').hexdigest() != digest:
                    raise ValueError(f'Unexpected existing model {path.name}')
            continue
        url = f'https://huggingface.co/{repo}/resolve/{revision}/{source}'
        count = 0
        sha = hashlib.sha256()
        with urlopen(url, timeout=110) as response, tempfile.NamedTemporaryFile(
                dir=path.parent, delete=False) as out:
            partial = Path(out.name)
            while chunk := response.read(8 * 1024 * 1024):
                count += len(chunk)
                if count > size:
                    raise ValueError('Oversize download')
                sha.update(chunk)
                out.write(chunk)
        if count != size or sha.hexdigest() != digest:
            raise ValueError(f'Incorrect download {path.name}')
        partial.rename(path)
    with (root/'ok.json').open('x') as receipt:
        json.dump(models, receipt)


if __name__ == '__main__':
    provision(Path('/weights'), json.loads(sys.argv[1]))
