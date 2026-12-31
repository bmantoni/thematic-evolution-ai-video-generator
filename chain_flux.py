"""Recursive FLUX renderer with guarded feedback, camera holds and optional FFmpeg."""
import argparse, copy, hashlib, io, json, math, pathlib, subprocess, time, urllib.request, urllib.parse, uuid, shutil, random, sys
from fractions import Fraction
from PIL import Image, ImageOps
from storyboard_resolution import fit_starter, parse_resolution
from storyboard_timing import (FEEDBACK_COLOR_EFFECTS, SCENE_DEFAULTS, MusicalClock, generation_due, hold_frames, is_unified,
                               modulation_for_stage, number, split_storyboard, uses_scenes)
from checkpoint_store import Checkpoint, publish, read_png, run_lock, signature, write_json

def stabilize(generated, transformed, reference, blend, coherence, *, stages=None, guarded=True):
    """Blend new detail, then partially match active reference chroma histograms in YCbCr space."""
    if guarded and 0 < blend < 1:
        from precision_feedback import feedback_mix, rgb
        mixed = rgb(feedback_mix(transformed, generated, blend))
    else:
        mixed = Image.blend(transformed, generated, blend)
    if stages is not None:
        stages['blend'] = mixed
    if coherence == 0: return mixed
    y, cb, cr=mixed.convert("YCbCr").split()
    _, rb, rr=reference.convert("YCbCr").split()
    def match(channel, target):
        h=channel.histogram(); t=target.histogram(); total=sum(h); rt=sum(t)
        cumulative=0; j=0; tc=t[0]; lut=[]
        for i,count in enumerate(h):
            cumulative+=count
            while j<255 and tc/rt<cumulative/total:
                j+=1; tc+=t[j]
            lut.append(round(i*(1-coherence)+j*coherence))
        return channel.point(lut)
    return Image.merge("YCbCr",(y,match(cb,rb),match(cr,rr))).convert("RGB")

def generation_count(fps, duration, board):
    """Count from the validated board before the clock rounds musical seconds."""
    fps = Fraction(str(fps))
    if is_unified(board) and 'duration_bars' in board:
        music = board['music']
        beats = Fraction(str(board['duration_bars'])) * music.get('beats_per_bar', 4)
        duration = beats * 60 / Fraction(str(music['bpm']))
    else:
        duration = Fraction(str(duration))
    n = math.ceil(fps * duration)
    return n


def resume_count(out, fps, duration, current):
    # Past releases used either float multiplication or decimalized clock seconds.
    # The archived length only selects a calculation. Rebuild the full plan and
    # check both its signature and the archived bytes under the normal run lock.
    historical = {math.ceil(fps * duration),
                  math.ceil(Fraction(str(fps)) * Fraction(str(duration)))}
    if historical != {current} and (out / 'plan.json').is_file():
        archived = json.loads((out / 'plan.json').read_text(encoding='utf-8'))
        if isinstance(archived, list) and len(archived) in historical:
            return len(archived)
    return current


def adaptive_config(storyboard):
    raw = storyboard.get('adaptive_denoise', {})
    if not isinstance(raw, dict): raise ValueError('adaptive_denoise must be an object')
    enabled = raw.get('enabled', False)
    if type(enabled) is not bool: raise ValueError('adaptive_denoise.enabled must be boolean')
    if not enabled: return None
    defaults = dict(baseline=0.3, threshold=0.65, decay_rate=6.0, exponent=2.0, hold_seconds=0.5)
    unknown = set(raw) - set(defaults) - {'enabled'}
    if unknown: raise ValueError(f'Unknown adaptive_denoise keys: {unknown}')
    c = {k: raw.get(k, v) for k,v in defaults.items()}
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in c.values()):
        raise ValueError('adaptive_denoise parameters must be finite numbers')
    if not (0 <= c['baseline'] <= c['threshold'] < 1 and c['decay_rate'] >= 0 and c['exponent'] > 0 and c['hold_seconds'] >= 0):
        raise ValueError('Require 0 <= baseline <= threshold < 1, nonnegative rate/hold and positive exponent')
    return c


def effective_denoise(requested, elapsed, c):
    if c is None or requested <= c['threshold']: return requested
    rate = c['decay_rate'] * ((requested-c['threshold'])/(1-c['threshold']))**c['exponent']
    return c['baseline'] + (requested-c['baseline'])*math.exp(-rate*max(0,elapsed-c['hold_seconds']))


CAMERA_SETTINGS = ('zoom', 'pan_x', 'pan_y', 'rotation')


def camera_easing_seconds(storyboard):
    if 'camera_easing' not in storyboard:
        return None
    config = storyboard['camera_easing']
    if not isinstance(config, dict) or set(config) not in ({'duration_seconds'}, {'duration_beats'}):
        raise ValueError('camera_easing requires exactly one of duration_seconds or duration_beats')
    units, duration = next(iter(config.items()))
    duration = number(duration, f'camera_easing.{units}')
    if units == 'duration_beats':
        if not is_unified(storyboard):
            raise ValueError('camera_easing.duration_beats requires a unified musical storyboard')
        duration *= MusicalClock.from_config(storyboard['music'], strict=True).beat_seconds
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError('camera_easing duration must be positive and finite')
    return duration


def camera_value(key, ramp, time, duration):
    onset, start, target = ramp
    if start == target or time - onset + 1e-9 >= duration:
        return target
    if time == onset:
        return start
    progress = (time - onset) / duration
    weight = progress * progress * (3 - 2 * progress)
    if key == 'zoom':
        return math.exp((1 - weight) * math.log(start) + weight * math.log(target))
    return start + (target - start) * weight



def flux_canvas(image):
    """Keep native Full HD pixels centered on a 16-aligned sampling canvas."""
    if image.size != (1920, 1080):
        return image
    canvas = Image.new('RGB', (1920, 1088))
    canvas.paste(image, (0, 4))
    canvas.paste(ImageOps.flip(image.crop((0, 0, 1920, 4))), (0, 0))
    canvas.paste(ImageOps.flip(image.crop((0, 1076, 1920, 1080))), (0, 1084))
    return canvas


def generated_image(raw, size):
    """Reject unexpected engine dimensions before decoding or blending feedback."""
    with Image.open(io.BytesIO(raw)) as image:
        if image.size != size:
            raise ValueError(
                f'Generated image size {image.width}x{image.height} does not match '
                f'effective resolution {size[0]}x{size[1]}'
            )
        return image.convert('RGB')


def checkpoint_image(checkpoint, index, original):
    return original if index < 0 else read_png(checkpoint.frame(index), original.size)


def interpolation_settings(board):
    settings = board.get('interpolation', {})
    if not isinstance(settings, dict) or type(settings.get('enabled', False)) is not bool:
        raise ValueError('Invalid interpolation settings')
    return {
        'enabled': settings.get('enabled', False),
        'model': settings.get('model', 'rife-v4'),
        'crf': settings.get('crf', 17),
    }


def main(argv=None, *, probe=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workflow',default='flux-fp16-image-to-image.json'); p.add_argument('--storyboard',required=True)
    p.add_argument('--image'); p.add_argument('--output'); p.add_argument('--server',default='http://127.0.0.1:8188'); p.add_argument('--dry-run',action='store_true')
    p.add_argument('--branch-request', type=pathlib.Path, help=argparse.SUPPRESS)
    p.add_argument('--resume', action='store_true', help='Continue an existing checkpointed run')
    p.add_argument('--skip-interpolation', action='store_true', help='Skip RIFE; retry it separately')
    p.add_argument('--modulate', action='store_true', help='Apply unified storyboard effects after generation')
    p.add_argument('--audio', type=pathlib.Path, help='Master audio for --modulate (starts at video time zero)')
    a=p.parse_args(argv); base=a.server.rstrip('/')
    if a.audio and not a.modulate:
        p.error('--audio requires --modulate')
    if a.audio and not a.audio.is_file():
        p.error(f'Audio file does not exist: {a.audio}')
    if a.resume and a.dry_run:
        p.error('--resume and --dry-run cannot be combined')
    def req(path,data=None,headers=None):
        with urllib.request.urlopen(urllib.request.Request(base+path,data=data,headers=headers or {}),timeout=120) as r: return r.read()
    def post(path,obj): return json.loads(req(path,json.dumps(obj).encode(),{'Content-Type':'application/json'}))
    def view(name,folder='',kind='input'): return req('/view?'+urllib.parse.urlencode(dict(filename=name,subfolder=folder,type=kind)))
    def upload(im):
        b=io.BytesIO(); im.save(b,format='PNG'); boundary=uuid.uuid4().hex; name='recursive_'+uuid.uuid4().hex+'.png'
        data=(f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="{name}"\r\nContent-Type: image/png\r\n\r\n').encode()+b.getvalue()+f'\r\n--{boundary}--\r\n'.encode()
        r=json.loads(req('/upload/image',data,{'Content-Type':'multipart/form-data; boundary='+boundary})); return '/'.join(filter(None,[r.get('subfolder'),r['name']]))
    w=json.loads(pathlib.Path(a.workflow).read_text()); s=json.loads(pathlib.Path(a.storyboard).read_text(encoding='utf-8-sig')); sampler=w['56:52']['inputs']; prompt=w['56:51']['inputs']['text']
    resolution = parse_resolution(s)
    out = pathlib.Path(a.output or s.get('output', 'recursive_test'))
    # Never change the feedback path mid-render. This hint only selects the
    # defaults. The complete plan and manifest are still verified under lock.
    scene_defaults = SCENE_DEFAULTS
    saved = None
    if a.resume and uses_scenes(s):
        manifest = Checkpoint(out).manifest
        if manifest.is_file():
            saved = json.loads(manifest.read_bytes())['compatibility']
            scene_defaults = saved.get('scene_defaults')
            if scene_defaults not in (None, 'coherence-v1', 'choreography-v1', SCENE_DEFAULTS):
                raise ValueError('Incompatible resume configuration: unknown scene defaults')
    duration, generation_timeline, modulation = split_storyboard(s, scene_defaults=scene_defaults)
    visual_references = None
    if 'reference_seed' in s or any('reference_image' in e or 'reference_strength' in e
                                    for e in generation_timeline):
        from redux_reference import References, add_branch, read_image
        visual_references = References(s, pathlib.Path(a.storyboard).parent, out, a.resume)
    fps=float(s.get('generation_fps',4)); outfps=int(s.get('output_fps',24)); assert fps>0 and duration>0 and outfps>0
    interpolation=s.get('interpolation', {})
    if not isinstance(interpolation, dict): raise ValueError('interpolation must be an object')
    enabled=interpolation.get('enabled', False)
    if not isinstance(enabled, bool): raise ValueError('interpolation.enabled must be boolean')
    enabled = enabled and not a.skip_interpolation
    interp_script=pathlib.Path(__file__).resolve().with_name('interpolate_frames.py')
    n = generation_count(fps, duration, s)
    if a.resume:
        n = resume_count(out, fps, duration, n)
    held = hold_frames(generation_timeline, n, fps)
    if probe is not None:
        probe.validate(n, out)
    interp_args=[]
    if enabled:
        if outfps<=fps or n<2: raise ValueError('Interpolation requires at least two frames and output_fps > generation_fps')
        crf=interpolation.get('crf',17)
        if type(crf) is not int or not 0<=crf<=51: raise ValueError('interpolation.crf must be an integer from 0 to 51')
        model=interpolation.get('model','rife-v4')
        if not isinstance(model,str) or not model: raise ValueError('interpolation.model must be a nonempty string')
        interp_args=['--source-fps',str(fps),'--output-fps',str(outfps),'--model',model,'--crf',str(crf)]
        rife=interpolation.get('rife') or shutil.which('rife-ncnn-vulkan.exe') or shutil.which('rife-ncnn-vulkan')
        if not a.dry_run:
            if not interp_script.is_file(): raise FileNotFoundError(interp_script)
            if not rife: raise RuntimeError('RIFE not on PATH; set interpolation.rife to the executable path')
            rife=pathlib.Path(rife).resolve()
            if not rife.is_file() or not (rife.parent/model).is_dir() or not shutil.which('ffmpeg'): raise RuntimeError('RIFE executable, model directory or FFmpeg missing')
        if rife: interp_args+=['--rife',str(pathlib.Path(rife).resolve())]
    events=sorted(generation_timeline,key=lambda e:e['seconds']); state=dict(prompt=prompt,denoise=sampler['denoise'],zoom=1.015,rotation=0,pan_x=0.0,pan_y=0.0,seed=sampler['seed'],seed_mode="fixed",color_coherence=0.0,feedback_blend=1.0,steps=sampler["steps"],cfg=sampler["cfg"],sampler_name=sampler["sampler_name"],scheduler=sampler["scheduler"]); idx=0
    if a.modulate:
        if modulation is None or not modulation.get('enabled', True):
            p.error('--modulate requires a unified storyboard with enabled music')
        from modulate_video import bloom_half_life, schedule
        bloom_half_life(modulation)
        post_duration = round(n * outfps / fps) / outfps
        post_events = schedule(modulation_for_stage(modulation, 'post'), post_duration)
        if not a.dry_run and not shutil.which('ffmpeg'):
            p.error('--modulate requires FFmpeg on PATH')
    feedback_events = []
    if modulation is not None:
        feedback_config = modulation_for_stage(modulation, 'pre_flux')
        if feedback_config['events'] or feedback_config['modulations']:
            from modulate_video import feedback_color, schedule, values
            feedback_events = schedule(feedback_config, duration)
    adaptive = adaptive_config(s)
    camera_duration = camera_easing_seconds(s)
    camera_ramps = {}
    trigger_frame = 0
    plan=[]
    for i in range(n):
        reference_event=None
        while idx<len(events) and generation_due(events[idx]['seconds'], i, fps):
            event=events[idx]
            if visual_references is not None:
                visual_references.apply(event, i)
            if 'denoise' in event: trigger_frame = i
            if 'color_reference' in event:
                reference_event=event['color_reference']
                if reference_event not in ('current','original'): raise ValueError('color_reference must be current or original')
            if 'luminance_coherence' in event:
                strength = number(event['luminance_coherence'], 'luminance_coherence')
                if not 0 <= strength <= 1:
                    raise ValueError('luminance_coherence must be in [0, 1]')
                # Preserve legacy plan hashes when disabled.
                if strength:
                    state['luminance_coherence'] = strength
                else:
                    state.pop('luminance_coherence', None)
            state.update({k:v for k,v in event.items() if k in state}); idx+=1
        if not 0<=state['denoise']<=1 or number(state['zoom'], 'zoom')<1: raise ValueError('denoise must be 0–1; v1 zoom must be >=1')
        if any(type(state[k]) not in (int,float) or not math.isfinite(state[k]) or abs(state[k]) > 0.5 for k in ('pan_x','pan_y')): raise ValueError('pan_x and pan_y must be finite fractions in [-0.5, 0.5]')
        if state['seed_mode'] not in ('fixed','increment','random'): raise ValueError('invalid seed_mode')
        if not all(0<=state[k]<=1 for k in ('color_coherence','feedback_blend')): raise ValueError('coherence and blend must be 0–1')
        if not isinstance(state['seed'],int) or not 0<=state['seed']<2**64: raise ValueError('seed must be an unsigned 64-bit integer')
        if not isinstance(state['steps'],int) or state['steps']<1 or state['cfg']<0: raise ValueError('invalid steps or cfg')
        v=dict(state)
        if i in held:
            v["hold_anchor"] = held[i]
        if camera_duration is not None:
            frame_time = i / fps
            for key in CAMERA_SETTINGS:
                target = number(state[key], key)
                ramp = camera_ramps.get(key, (frame_time, target, target))
                if target != ramp[2]:
                    current = camera_value(key, ramp, frame_time, camera_duration)
                    ramp = (frame_time, current, target)
                camera_ramps[key] = ramp
                v[key] = camera_value(key, ramp, frame_time, camera_duration)
        if adaptive is not None:
            v['requested_denoise'] = state['denoise']
            v['denoise'] = effective_denoise(state['denoise'], (i-trigger_frame)/fps, adaptive)
        if v['seed_mode']=='increment': v['seed']=(v['seed']+i)%2**64
        elif v['seed_mode']=='random': v['seed']=random.Random(f"{v['seed']}:{i}").getrandbits(64)
        if reference_event is not None: v["color_reference"]=reference_event
        if feedback_events:
            current = values(feedback_events, i / fps, fps)
            pulse = {key: current[key] for key in FEEDBACK_COLOR_EFFECTS if current[key]}
            if pulse:
                v['pre_flux_color'] = pulse
        if visual_references is not None:
            v.update(visual_references.plan_fields())
        plan.append(v)
    if any('adaptive_hold' in e for e in events):
        from tools.adaptive_holds import schedule as schedule_holds
        schedule_holds(events, plan, fps)
    readiness = clip = None
    if uses_scenes(s):
        from tools.scene_lifecycle import schedule as schedule_scenes
        if scene_defaults == 'readiness-v1' and any('scene' in event for event in events):
            from tools.scene_readiness import CLIP, TIMING, Clip, mode
            readiness = mode()
            if saved is not None:
                readiness = saved.get('scene_readiness')
                if readiness not in (CLIP, TIMING):
                    raise ValueError('Incompatible resume configuration: unknown scene readiness')
        schedule_scenes(events, plan, fps, infer=s.get('scene_stabilization', False),
                        readiness=readiness)
        if readiness:
            methods = {cue.get('adaptive_hold', {}).get('readiness') for cue in plan}
            if CLIP in methods:
                clip = Clip()
                print('Checking scene destinations locally with CLIP on CPU.')
            elif TIMING in methods:
                print('Scene timing and visual checks only. No destination matching.')
    adaptive_holds = any('adaptive_hold' in cue for cue in plan)
    if adaptive_holds:
        from tools.adaptive_holds import AdaptiveHolds
    branch = None
    if a.branch_request:
        branch = json.loads(a.branch_request.read_bytes())['branch']
        keep = branch['after_frame'] + 1
        if not 0 < keep < n or len(branch['hashes']) != keep:
            raise ValueError('Invalid branch boundary')
        for cue, seed in zip(plan, branch['seeds'], strict=True):
            if type(seed) is not int or not 0 <= seed < 2**64:
                raise ValueError('Invalid branch seed')
            cue['seed'] = seed
        if signature(plan) != branch['plan']:
            raise ValueError('Local frame settings differ from the selected take. Check the engine and CPU scene model.')
    if a.dry_run:
        for i,v in enumerate(plan): print(i,round(i/fps,3),v)
        if enabled: print("Interpolation enabled:", interp_args)
        if feedback_events: print(f"Pre-FLUX modulation: {len(feedback_events)} scheduled effects")
        if a.modulate: print(f"Post-render modulation: {len(post_events)} scheduled effects")
        return
    source = a.image or s.get('start_image') or w['56:57']['inputs']['image']
    path = pathlib.Path(source)
    if not path.is_file():
        relative = pathlib.Path(a.storyboard).parent / path
        if relative.is_file():
            path = relative
        elif path.name == source:
            # Archived storyboards still refer to the previous root filenames.
            sample = pathlib.Path(__file__).resolve().parent / 'samples' / path
            if sample.is_file():
                path = sample

    compatibility = {
        'workflow': signature(w),
        'plan': signature(plan),
        'generation_fps': fps,
        'duration': duration,
        'output_fps': outfps,
        'server': base,
        'starter_source': source,
        'adaptive_denoise': adaptive,
        'interpolation': interpolation_settings(s),
    }
    if scene_defaults and any('scene' in event for event in events):
        compatibility['scene_defaults'] = scene_defaults
        if readiness:
            compatibility['scene_readiness'] = readiness
    if branch:
        compatibility['branch'] = signature(branch)
    if visual_references is not None and visual_references.activations:
        compatibility['redux'] = signature(visual_references.metadata())
    if a.resume:
        if not out.is_dir():
            p.error(f'Resume directory does not exist: {out}')
    else:
        out.mkdir(parents=True, exist_ok=False)
    checkpoint = Checkpoint(out)
    interpolated = out / f'interpolated_{outfps}fps.mp4'
    modulated = out / 'modulated.mp4'
    with run_lock(out):
        if a.modulate and modulated.exists():
            p.error(f'{modulated} already exists; use modulate_video.py for a separate export')
        # A pre-19.3 checkpoint must finish with the blend that made its prefix.
        guarded = True
        if a.resume:
            saved = json.loads(checkpoint.manifest.read_bytes())['compatibility']
            guarded = 'feedback_algorithm' in saved
        # Preserve the detector that made an existing prefix. A missing marker
        # on resume means native resolution, even for a cut inside a search.
        grid_from = None
        if readiness:
            if a.resume:
                grid_from = saved.get('scene_grid_1024_from')
            else:
                grid_from = branch.get('scene_grid_1024_from', keep) if branch else 0
            if grid_from is not None:
                if type(grid_from) is not int or not 0 <= grid_from < n:
                    raise ValueError('Invalid scene analysis boundary')
                compatibility['scene_grid_1024_from'] = grid_from
        if guarded:
            compatibility['feedback_algorithm'] = 'guarded-v1'
        if a.resume:
            original, _ = checkpoint.load(compatibility, allow_legacy_interpolation=True)
            if signature(json.loads((out / 'plan.json').read_text(encoding='utf-8'))) != compatibility['plan']:
                raise ValueError('Archived plan checksum mismatch')
            if signature(json.loads((out / 'workflow.json').read_text(encoding='utf-8'))) != compatibility['workflow']:
                raise ValueError('Archived workflow checksum mismatch')
            # Hosted continuations transfer run_config.json but omit the separate board copy.
            config_path = out / 'run_config.json'
            if checkpoint.inputs is None and resolution is not None:
                raise ValueError('Incompatible resume configuration: historical checkpoints require omitted resolution')
            if checkpoint.inputs is not None or config_path.exists():
                if not config_path.is_file():
                    raise ValueError('Missing archived run_config.json for checkpoint recovery')
                archived_config = json.loads(config_path.read_text(encoding='utf-8-sig'))
                if not isinstance(archived_config, dict) or not isinstance(archived_config.get('storyboard'), dict):
                    raise ValueError('Invalid archived storyboard in run_config.json')
                archived_board = archived_config['storyboard']
                if interpolation_settings(archived_board) != compatibility['interpolation']:
                    raise ValueError('Incompatible resume configuration: interpolation changed')
                if parse_resolution(archived_board) != resolution:
                    raise ValueError('Incompatible resume configuration: resolution changed')
            if resolution is not None and original.size != resolution[:2]:
                raise ValueError('Incompatible resume configuration: effective resolution mismatch')
            if checkpoint.inputs is not None:
                requested = list(resolution) if resolution is not None else None
                if checkpoint.inputs['resolution'] != requested:
                    raise ValueError('Incompatible resume configuration: resolution changed')
            if path.is_file():
                starter_bytes = path.read_bytes()
                if (checkpoint.inputs is not None and
                        hashlib.sha256(starter_bytes).hexdigest() != checkpoint.inputs['source_sha256']):
                    raise ValueError('Incompatible resume configuration: local starter bytes changed')
                current_starter = fit_starter(io.BytesIO(starter_bytes), resolution)
                if current_starter.size != original.size or current_starter.tobytes() != original.tobytes():
                    raise ValueError('Incompatible resume configuration: local starter pixels changed')
            elif checkpoint.inputs is not None and checkpoint.inputs['local']:
                raise ValueError('Incompatible resume configuration: local starter is missing')
            if branch:
                checkpoint.check_prefix(branch['hashes'])
            start = checkpoint.validate(n, recover=True)
            print(f'Resuming with {start}/{n} verified generated frames', flush=True)
        else:
            shutil.copyfile(a.storyboard, out / 'storyboard.json')
            write_json(out / 'run_config.json', dict(storyboard=s, image_override=a.image, workflow=a.workflow, output=str(out)))
            write_json(out / 'plan.json', plan)
            write_json(out / 'workflow.json', w)
            local = path.is_file()
            starter_bytes = path.read_bytes() if local else view(
                path.name, path.parent.as_posix() if path.parent != pathlib.Path('.') else ''
            )
            original = fit_starter(io.BytesIO(starter_bytes), resolution)
            inputs = {
                'source_sha256': hashlib.sha256(starter_bytes).hexdigest(),
                'local': local,
                'resolution': list(resolution) if resolution is not None else None,
                'effective_size': list(original.size),
            }
            if visual_references is not None:
                visual_references.save(write_json)
            # The benchmark timing wrapper forwards positional arguments only.
            checkpoint.initialize(compatibility, original, inputs)
            start = 0
            if branch:
                checkpoint.import_prefix(a.branch_request.parent, branch['hashes'])
                start = keep
                print(f'Replaying {start} preserved source frames. First new frame #{start}.', flush=True)
        size = original.size
        im = checkpoint_image(checkpoint, start - 1, original)
        reference = original
        for index in range(start - 1, -1, -1):
            event = plan[index].get('color_reference')
            if event:
                if event == 'current':
                    reference = checkpoint_image(checkpoint, index - 1, original)
                break
        selector = (AdaptiveHolds(plan, held, checkpoint, start, fps, clip=clip, grid_from=grid_from)
                    if adaptive_holds else None)
        reference_uploads = {}
        hold_camera = None
        for i in range(start, n):
            v = selector.cue(i) if selector is not None else plan[i]
            if 'color_reference' in v:
                reference=(im if v['color_reference']=='current' else original).copy()
                snapshot = out / f'color_reference_{i:06d}.png'
                if not snapshot.exists():
                    staged = out / f'.reference-{uuid.uuid4().hex}.png'
                    reference.save(staged)
                    publish(staged, snapshot)
                print(f'Color reference: {v["color_reference"]} at {i/fps:.2f}s',flush=True)
            if i in held:
                anchor = held[i]
                if hold_camera is None:
                    from precision_feedback import HeldCamera
                    hold_camera = HeldCamera(checkpoint_image(checkpoint, anchor, original))
                    # A resumed hold rebuilds the camera map, never the saved pixels.
                    for j in range(max(1, anchor + 1), i):
                        hold_camera.advance(plan[j])
                if i > 0:
                    hold_camera.advance(v)
                print(f'Frame {i+1}/{n}: {i/fps:.2f}s held', flush=True)
                im = hold_camera.frame()
                checkpoint.write_frame(i, im)
                if probe is not None and i in probe.frames:
                    probe.save(i, dict(v, hold_anchor=anchor),
                               dict(camera=im, corrected=im, reference=reference))
                continue
            hold_camera = None
            z=v['zoom']; width,height=size
            # Inverse affine transform: pan is camera displacement in source-image axes.
            # Reflected padding covers exposed boundaries for rotation and pan.
            tiled=Image.new('RGB',(width*3,height*3))
            for x in range(3):
                for y in range(3):
                    tile=im if x==1 else ImageOps.mirror(im); tile=tile if y==1 else ImageOps.flip(tile); tiled.paste(tile,(x*width,y*height))
            angle=math.radians(v['rotation']); c=math.cos(angle)/z; sn=math.sin(angle)/z
            transform_args = (size,Image.Transform.AFFINE,(c,sn,1.5*width-c*width/2-sn*height/2+v['pan_x']*width,-sn,c,1.5*height+sn*width/2-c*height/2+v['pan_y']*height),Image.Resampling.BICUBIC)
            luminance = v.get('luminance_coherence', 0)
            if luminance:
                import precision_feedback
                transformed = precision_feedback.camera(tiled, *transform_args)
                flux_input = precision_feedback.rgb(transformed)
            else:
                transformed = tiled.transform(*transform_args)
                flux_input = transformed
            if selector is not None and i in selector.evolving:
                import precision_feedback
                reinforced = selector.reinforce(i, transformed)
                flux_input = precision_feedback.rgb(reinforced)
                transformed = reinforced if luminance else flux_input
            if 'pre_flux_color' in v:
                flux_input = feedback_color(flux_input, v['pre_flux_color'])
            if flux_input.size != size:
                raise ValueError(f'Feedback image size {flux_input.size} does not match effective resolution {size}')
            flux_input = flux_canvas(flux_input)
            g=copy.deepcopy(w); g['56:57']['inputs']['image']=upload(flux_input); g['56:51']['inputs']['text']=v['prompt']; g['56:52']['inputs'].update({k:v[k] for k in ('seed','denoise','steps','cfg','sampler_name','scheduler')}); g['9']['inputs']['filename_prefix']='recursive_flux/frame'
            if 'redux_reference' in v:
                digest = v['redux_reference']['sha256']
                if digest not in reference_uploads:
                    reference_uploads[digest] = upload(read_image(visual_references.assets[digest]))
                add_branch(g, reference_uploads[digest], v['reference_strength'])
            pid=post('/prompt',{'prompt':g})['prompt_id']; print(f'Frame {i+1}/{n}: {i/fps:.2f}s denoise={v["denoise"]}',flush=True)
            deadline=time.monotonic()+3600
            while time.monotonic()<deadline:
                h=json.loads(req('/history/'+pid)).get(pid)
                if h:
                    if h.get('status',{}).get('status_str')=='error': raise RuntimeError(str(h['status']))
                    images=h.get('outputs',{}).get('9',{}).get('images',[])
                    if images: break
                    if h.get('status',{}).get('completed'): raise RuntimeError('No output image')
                time.sleep(2)
            else: raise TimeoutError(pid)
            r=images[0]; raw=view(r['filename'],r.get('subfolder',''),r.get('type','output'))
            generated = generated_image(raw, flux_input.size)
            capture = probe is not None and i in probe.frames
            stages = {'upload': flux_input, 'raw': generated} if capture else None
            if generated.size != size:
                generated = generated.crop((0, 4, size[0], size[1] + 4))
            blend, coherence = v['feedback_blend'], v['color_coherence']
            options = {'stages': stages} if capture else {}
            if not guarded:
                options['guarded'] = False
            if luminance:
                im = precision_feedback.stabilize(generated, transformed, reference,
                                                  blend, coherence, luminance, **options)
            else:
                im = stabilize(generated, transformed, reference, blend, coherence, **options)
            checkpoint.write_frame(i, im)
            if selector is not None:
                selector.observe(i)
            if capture:
                stages.update(camera=transformed, generated=generated, corrected=im, reference=reference)
                probe.save(i, dict(v, feedback_algorithm='guarded-v1' if guarded else 'linear'), stages)
        if clip is not None:
            write_json(out / 'scene-timing.json', clip.timings())
        preview = out / 'preview.mp4'
        if shutil.which('ffmpeg') and not preview.exists():
            staged = out / f'.preview-{uuid.uuid4().hex}.mp4'
            rate = Fraction(str(fps))
            # Preserve FFmpeg's historical parsing for unrestricted local boards.
            rate_arg = str(rate) if max(rate.numerator, rate.denominator) <= 1_001_000 else str(fps)
            subprocess.run(['ffmpeg','-n','-hide_banner','-loglevel','error','-framerate',rate_arg,'-i',str(out/'frame_%06d.png'),'-vf',f'fps={outfps}','-c:v','libx264','-pix_fmt','yuv420p',str(staged)],check=True)
            publish(staged, preview)
        if enabled and (not a.modulate or not interpolated.is_file()):
            print('Starting RIFE interpolation...', flush=True)
            fixed_output = ['--video-name', interpolated.name] if a.modulate else []
            subprocess.run([sys.executable, str(interp_script), str(out.resolve()),
                            *interp_args, *fixed_output], check=True)
        if a.modulate:
            snapshot = out / f'modulation-storyboard-{signature(s)}.json'
            if not snapshot.exists():
                write_json(snapshot, s)
            elif signature(json.loads(snapshot.read_text(encoding='utf-8'))) != signature(s):
                raise ValueError(f'Modulation storyboard snapshot checksum mismatch: {snapshot}')
            modulator = pathlib.Path(__file__).resolve().with_name('modulate_video.py')
            audio = ['--audio', str(a.audio)] if a.audio else []
            subprocess.run([sys.executable, str(modulator), str(interpolated if enabled else preview),
                            '--config', str(snapshot), '--output', str(modulated), *audio], check=True)
        print('Done:',out)
if __name__=='__main__': main()
