"""CPU scene recognition. Only the explicit installation step uses the network."""
import hashlib
import math
from pathlib import Path
import shutil
import sys
import tempfile
import time

import numpy as np
from PIL import Image, ImageOps


# Matched image/text encoders, tokenizer and preprocessing from the same export.
REVISION = '6b7c523703ae26e39be4b03774966f8571c7f523'
BASE = f'https://huggingface.co/Xenova/clip-vit-base-patch32/resolve/{REVISION}'
ASSETS = {
    'onnx/vision_model_quantized.onnx': '583fd1110a514667812fee7d684952aaf82a99b959760c8d7dca7e0ab9839299',
    'onnx/text_model_quantized.onnx': '73baab855d406190da9faa498cfedf65f15cf309f4cc7385b7b032e6d08e5c3a',
    'tokenizer.json': 'f7f3b7af117d467b58374797691a6438d3e6b9e9cef800dfd5dced7f697a90cd',
}
MODEL = Path(sys.prefix) / 'share' / 'visualizer' / 'clip-b32-v1'
CLIP = 'clip-b32-v1'
TIMING = 'timing-v1'


def mode():
    return CLIP if MODEL.exists() else TIMING


def verify(folder):
    for name, digest in ASSETS.items():
        path = folder / Path(name).name
        if not path.is_file():
            raise ValueError(f'Missing local scene model asset: {path}')
        with path.open('rb') as f:
            if hashlib.file_digest(f, 'sha256').hexdigest() != digest:
                raise ValueError(f'Local scene model checksum mismatch: {path}')


def install(source=None, *, image=False):
    if MODEL.exists():
        verify(MODEL)
        return
    if sys.prefix == sys.base_prefix and not image:
        raise ValueError('Activate a virtual environment before installing the scene model')
    MODEL.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=MODEL.parent) as tmp:
        stage = Path(tmp) / 'model'
        stage.mkdir()
        for name in ASSETS:
            out = stage / Path(name).name
            if source:
                shutil.copyfile(source / out.name, out)
            else:
                from urllib.request import urlopen
                with urlopen(f'{BASE}/{name}', timeout=90) as stream, out.open('xb') as f:
                    shutil.copyfileobj(stream, f)
        verify(stage)
        stage.rename(MODEL)


def unit(vector):
    length = np.linalg.norm(vector)
    if not (np.isfinite(length) and length > 0):
        raise ValueError('Invalid local scene embedding')
    return vector / length


class Clip:
    """One CPU session pair per render. No prompt or image leaves the machine."""

    def __init__(self):
        started = time.perf_counter()
        verify(MODEL)
        try:
            import onnxruntime as ort
            from tokenizers import Tokenizer
        except ImportError as exc:
            raise ValueError('Install requirements-scenes.txt in this Python environment') from exc
        options = ort.SessionOptions()
        options.intra_op_num_threads = 3

        def session(kind):
            path = MODEL / f'{kind}_model_quantized.onnx'
            return ort.InferenceSession(str(path), options, providers=['CPUExecutionProvider'])

        self.vision = session('vision')
        self.language = session('text')
        self.tokenizer = Tokenizer.from_file(str(MODEL / 'tokenizer.json'))
        self.tokenizer.enable_truncation(max_length=77)
        self.prompts = {}
        self.startup = time.perf_counter() - started
        self.image_seconds = self.text_seconds = 0.
        self.images = 0

    def timings(self):
        """Report counts and CPU time spent waiting for matching, without prompt text."""
        return dict(model=CLIP, provider='cpu', images=self.images, prompts=len(self.prompts),
                    startup_seconds=round(self.startup, 4),
                    image_seconds=round(self.image_seconds, 4),
                    text_seconds=round(self.text_seconds, 4))

    def text(self, prompt):
        if prompt not in self.prompts:
            started = time.perf_counter()
            tokens = np.array([self.tokenizer.encode(prompt).ids], dtype=np.int64)
            result = self.language.run(['text_embeds'], {'input_ids': tokens})
            self.prompts[prompt] = unit(result[0][0])
            self.text_seconds += time.perf_counter() - started
        return self.prompts[prompt]

    def image(self, path):
        started = time.perf_counter()
        with Image.open(path) as im:
            crop = ImageOps.fit(im.convert('RGB'), (224, 224), method=Image.Resampling.BICUBIC)
        x = np.asarray(crop) / 255.
        x = (x - [.48145466, .4578275, .40821073]) / [.26862954, .26130258, .27577711]
        pixels = x.astype(np.float32).transpose(2, 0, 1)[None]
        vector = unit(self.vision.run(['image_embeds'], {'pixel_values': pixels})[0][0])
        self.images += 1
        self.image_seconds += time.perf_counter() - started
        return vector


class Readiness:
    """Veto early or unconvincing choices without changing the visual detector."""
    def __init__(self, spec, first, fps, path, clip=None):
        self.end = spec['end']
        self.destination = spec.get('destination_frame', first)
        self.earliest = max(first + max(2, math.ceil(.75 * fps)), self.destination + 1)
        self.path = path
        self.clip = clip
        self.streak = 0
        if clip:
            self.before = clip.text(spec['outgoing'])
            self.target = clip.text(spec['destination'])
            self.baseline = float(clip.image(path(first - 1)) @ self.target)

    def check(self, frame):
        if frame < self.destination:
            return {'waiting': 'Transition prompt still active'}
        if frame + 2 >= self.end:
            return {'waiting': 'Too little room before the next cue'}
        info = {}
        if self.clip:
            vector = self.clip.image(self.path(frame))
            old, new = float(vector @ self.before), float(vector @ self.target)
            # Relative similarities, not probabilities. A generic description
            # may already score well before the transition starts.
            gain = new - self.baseline
            match = new - old >= .01 and gain >= .015
            self.streak = self.streak + 1 if match else 0
            info.update(outgoing=round(old, 5), destination=round(new, 5),
                        gain=round(gain, 5), consecutive=self.streak)
            if self.streak < 2:
                info['waiting'] = ('Confirming destination' if match else
                                   'Destination not yet distinct from the previous scene')
        if frame < self.earliest and 'waiting' not in info:
            info['waiting'] = 'Allowing the transition to develop'
        return info


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Install the optional local CPU scene matcher')
    parser.add_argument('action', choices=['install'])
    parser.add_argument('--from-dir', type=Path, help='Use the three downloaded files from this directory')
    parser.add_argument('--image', action='store_true', help='Install in the dedicated container interpreter')
    args = parser.parse_args()
    install(args.from_dir, image=args.image)
    Clip()
    print('Local scene matcher verified:', MODEL)
