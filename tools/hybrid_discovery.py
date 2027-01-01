"""Capture a resumable candidate chain for the next unrendered transformation."""
import hashlib
import io
import sys
import json
import os
from pathlib import Path
import tempfile
import zipfile

from PIL import Image

from tools.hybrid_story import signature
from tools.reference_replay import digest, read

RECIPE = 'z-image-director-1'
STRENGTHS = (.57, .68, .73, .64, .56, .49)


def save(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as fp:
        fp.write(data)
    os.replace(fp.name, path)


def save_json(path, data):
    save(path, json.dumps(data, indent=2, allow_nan=False).encode())


def png(data, size, *, crop=False):
    with Image.open(io.BytesIO(data)) as img:
        img = img.convert('RGB')
        w, h = size
        if crop and img.size == (w, h+16):
            img = img.crop((0, 8, w, h+8))
        if img.size != (w, h):
            raise ValueError(f'Expected {w} x {h} image, got {img.size}')
        buf = io.BytesIO()
        img.save(buf, 'PNG')
        return buf.getvalue()


def endpoint(state, folder, index, size, *, padded=False):
    cache = state['cache']
    root = folder / cache['path']
    manifest = root/'manifest.json'
    if digest(manifest) != cache['sha256']:
        raise ValueError('Cached source changed')
    m = read(manifest)
    shot = m['shots'][index]
    def verified(key):
        name = shot[key]
        path = (root/name).resolve()
        if not path.is_relative_to(root.resolve()) or digest(path) != m['files'][name]:
            raise ValueError(f'Changed cached {key}')
        return path
    with zipfile.ZipFile(verified('archive')) as archive:
        data = archive.read('frame_096.png')
    if hashlib.sha256(data).hexdigest() != read(verified('receipt'))['frames']['frame_096.png']:
        raise ValueError('Wrong endpoint')
    if padded:
        return png(data, (size[0], size[1]+16))
    return png(data, size, crop=True)


def pixels(data):
    # Different versions of libpng can compress identical pixels differently.
    with Image.open(io.BytesIO(data)) as im:
        return hashlib.sha256(im.convert('RGB').tobytes()).hexdigest()


def context(plan, state, story, record):
    index = plan['cached']
    if index == len(plan['shots']):
        raise ValueError('All shots are already cached')
    shot = plan['shots'][index]
    target = next((s for s in plan['scenes'] if s.get('begin') == shot['start']), None)
    if target is None:
        raise ValueError('Discovery needs a transition starting at the current cached endpoint')
    size = tuple(plan['resolution'])
    start = shot['start']
    override = state['guides'].get(str(start))
    projected = None
    if 'handoff' in state:
        from tools.hybrid_handoff import load
        source, projected, _ = load(state['handoff'], record.parent, size)
    elif override:
        source = png((record.parent/override['path']).read_bytes(), size)
    elif index:
        source = endpoint(state, record.parent, index-1, size)
    else:
        source = png((story.parent/plan['starter']['path']).read_bytes(), size)
    if any(start < int(f) <= target['arrival'] for f in state['guides']):
        raise ValueError('Transition already has explicit guides. Use another production record.')
    ref = target.get('reference')
    previous = plan['scenes'][shot['cue']-1]['prompt']
    source_hash = pixels(source)
    root = record.parent/(record.stem + '.discovery')
    # An optical flow fit can differ by a fraction of a pixel across hosts.
    # Reuse the exact first img2img input when collection and ranking are split.
    motion = None
    binding = state.get('handoff')
    if binding and binding['project']:
        motion = root / ('motion-' + signature([RECIPE, binding['receipt'], size, source_hash]))
        marker = motion.with_suffix('.json')
        if marker.exists():
            projected = motion.with_suffix('.png').read_bytes()
            if hashlib.sha256(projected).hexdigest() != read(marker)['sha256']:
                raise ValueError('Changed discovery motion image. Restore the original before continuing.')
    intent = shot.get('discovery_intent', shot['intent'])
    legacy = signature(['z-image-1', intent, source_hash, STRENGTHS])
    old_recipe = projected is None and (root/legacy).is_dir()
    key = legacy if old_recipe else signature([RECIPE, intent, source_hash, STRENGTHS,
                                              pixels(projected) if projected else None])
    directory = root/key
    return dict(key=key, directory=directory, source=source, start=start, size=size, motion=motion,
                projected=projected, legacy=old_recipe,
                target=target, previous=previous, style=plan['style'], director=plan.get('director', 2),
                reference=story.parent/ref['path'] if ref else None)


def direction(ctx, step):
    target = ctx['target']
    if not ctx.get('legacy'):
        from tools.hybrid_director import BEATS
        beats = BEATS[target['transition']]
        focus = beats[min(step-1, 2)]
        return ' '.join(filter(None, [target['prompt'], focus, target.get('camera'),
                            target.get('elaboration') if step >= 3 else None, ctx['style'],
                            'Preserve spatial relationships, coherent light and fine surface detail.']))
    focus = ('Early signs of the new forms are emerging from existing surfaces. '
             'Retain the original landforms, light and perspective.' if step == 1 else
             'The new subject dominates the near and middle distance. Clearly recognizable forms '
             'with organic branching detail grow directly from the original structures.')
    return ' '.join([target['prompt'], target.get('elaboration', ''), target.get('camera', ''),
                     focus, ctx['style'], 'Immersive photographic depth, rich natural shadows, '
                     'crisp intricate material detail, layered forms at different distances.'])


def collect(ctx, client, count):
    if not 3 <= count <= len(STRENGTHS):
        raise ValueError('Choose 3 to 6 local candidates')
    root = ctx['directory']
    if client is not None:
        root.mkdir(parents=True, exist_ok=True)
        motion = ctx.get('motion')
        if motion and not motion.with_suffix('.json').exists():
            seed_image = ctx['projected']
            save(motion.with_suffix('.png'), seed_image)
            save_json(motion.with_suffix('.json'), dict(sha256=hashlib.sha256(seed_image).hexdigest()))
    data = ctx['source']
    previous = None
    files = []
    for i in range(count+1):
        path = root/f'{i}.png'
        receipt = root/f'{i}.json'
        if receipt.exists():
            meta = read(receipt)
            if (meta['key'] != ctx['key'] or meta['parent'] != previous or
                    meta['sha256'] != digest(path) or
                    (not i and pixels(path.read_bytes()) != pixels(data))):
                raise ValueError(f'Stale discovery sample {i}')
            data = path.read_bytes()
        else:
            if client is None:
                raise ValueError(f'Candidate {i} missing. Use --generate with local ComfyUI')
            if path.exists():
                raise ValueError(f'Unverified image {path}. Check before retrying.')
            nodes = None
            if i:
                ref = ctx['reference']
                reference = None
                if ref and i == 1:
                    with Image.open(ref) as image:
                        reference = png(ref.read_bytes(), image.size)
                seed = int(signature([ctx['key'], i])[:15], 16)
                print(f'Generating candidate {i}/{count}', flush=True, file=sys.stderr)
                seed_image = (ctx.get('projected') or data) if i == 1 else data
                output, nodes = client.generate(seed_image, direction(ctx, i), seed, STRENGTHS[i-1], reference)
                data = png(output, ctx['size'])
            save(path, data)
            meta = dict(sha256=digest(path), key=ctx['key'], parent=previous, graph=nodes)
            save_json(receipt, meta)
        previous = meta['sha256']
        files.append(path)
    return files
