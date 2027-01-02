"""Create private ComfyUI input packages from tested one- and two-guide graphs."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image


def graph_for_shot(template, shot, index):
    graph = deepcopy(template)
    times = shot['guide_frames']
    if (not times or times[0] != 0 or times != sorted(set(times))
            or any(type(i) is not int or i % 8 for i in times)
            or (len(times)>1 and times[-1] != 96)):
        raise ValueError('Invalid guide positions')
    if graph['8']['inputs']['length'] != 97 or graph['5']['inputs']['frame_rate'] != 24:
        raise ValueError('Expected the four-second LTX graph')
    if (len(times) > 1) != ('34' in graph):
        raise ValueError('Select the matching start-only or two-guide template')
    strength = shot.get('middle_strength', 1.)
    if type(strength) not in (int, float) or not 0 < strength <= 1:
        raise ValueError('Intermediate strength must be in (0, 1]')
    graph['3']['inputs']['text'] = shot['direction']
    graph['6']['inputs']['image'] = 'start.png'
    graph['20']['inputs']['filename_prefix'] = f'Sequence/shot-{index}/ltx'
    if len(times) > 1:
        graph['31']['inputs']['image'] = 'end.png'
    for j, time in enumerate(times[1:-1]):
        load, prep, low, high = [str(100+4*j+k) for k in range(4)]
        if any(k in graph for k in (load, prep, low, high)):
            raise ValueError('Unexpected graph node collision')
        graph[load] = dict(class_type='LoadImage', inputs=dict(image=f'guide-{time}.png'))
        graph[prep] = dict(class_type='LTXVPreprocess',
                           inputs=dict(image=[load, 0], img_compression=18))
        for tail, key in [('34', low), ('35', high)]:
            graph[key] = deepcopy(graph[tail])
            graph[key]['inputs']['strength'] *= strength
            graph[key]['inputs'].update(frame_idx=time, image=[prep, 0])
            for slot, name in enumerate(('positive', 'negative', 'latent')):
                graph[tail]['inputs'][name] = [key, slot]
    return graph


def package(folder, template, shot, index, sources):
    """Sources are unpadded selections or a decoded endpoint from the previous shot."""
    times = shot['guide_frames']
    if len(times) != len(sources):
        raise ValueError('Provide exactly one image per guide time')
    graph = graph_for_shot(template, shot, index)
    files = {}
    for t, path in zip(times, sources):
        name = {0:'start.png', 96:'end.png'}.get(t, f'guide-{t}.png')
        with Image.open(path) as image:
            pixels = np.array(image.convert('RGB'))
        if pixels.shape == (1008, 1792, 3):
            pixels = np.pad(pixels, ((8,8),(0,0),(0,0)), mode='reflect')
        elif pixels.shape != (1024, 1792, 3):
            raise ValueError(f'Expected a native frame or padded endpoint: {path}')
        files[name] = pixels
    if set(files) != {n['inputs']['image'] for n in graph.values() if n['class_type']=='LoadImage'}:
        raise ValueError('Unexpected graph image inputs')
    dest = Path(folder)/'inputs'
    dest.mkdir(parents=True)
    for name, pixels in files.items():
        Image.fromarray(pixels).save(dest/name)
    (dest/'workflow-api.json').write_text(json.dumps(graph, indent=2))
    hashes = {name: hashlib.sha256((dest/name).read_bytes()).hexdigest()
              for name in [*files, 'workflow-api.json']}
    (dest/'SHA256SUMS').write_text(''.join(f'{v}  {k}\n' for k,v in hashes.items()))
    return hashes
