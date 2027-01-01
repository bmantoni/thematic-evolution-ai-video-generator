"""Hybrid planning and rendering. New generation always requires explicit execution."""
import argparse
import json
import os
from pathlib import Path
import shutil
from zipfile import BadZipFile

from tools import reference_replay
from tools.hybrid_storyboard import FPS, SPAN, STRIDE, boundary
from tools.hybrid_story import PRODUCTION_VERSION, compile_story, fields, image
from tools.reference_replay import digest, read


def bind(plan, bundle, pin, folder):
    """Explicitly associate the artist's story with a known historical production."""
    m, assets, _ = reference_replay.verify(bundle, pin)
    if m['frame_count'] > plan['frames'] or [m['width'], m['height']] != plan['resolution']:
        raise ValueError('The story must cover the archive and match its resolution')
    source = read(assets['records/board.json'])
    prior = read(assets['records/plan.json'])
    cues = [(s['arrival'], s['prompt']) for s in plan['scenes'] if s['arrival'] <= m['frame_count']]
    recorded = [(boundary(s['seconds']), s['scene']) for s in source['timeline']]
    if cues != recorded:
        raise ValueError('Arrival times or scene prompts differ from the archived story')
    if plan['starter']['sha256'] != m['files']['records/discovery/1/starter.png']:
        raise ValueError('Starter differs from the archived production')
    for scene in plan['scenes']:
        if scene['arrival'] > m['frame_count']:
            break
        if 'reference' in scene and scene['reference']['sha256'] not in m['files'].values():
            raise ValueError('Reference image missing from archive')
    prefix = plan['shots'][:len(m['shots'])]
    for shot, old in zip(prefix, prior['shots'], strict=True):
        if any(shot[key] != old[key] for key in ('start', 'end', 'action', 'scene')):
            raise ValueError(f"Shot at {shot['start']} differs from the archive")
    return dict(path=Path(os.path.relpath(bundle, folder)).as_posix(), sha256=pin,
                intents=[s['intent'] for s in prefix])


def manual_choices(pairs, story, plan):
    choices = {}
    for pair in pairs:
        frame, sep, path = pair.partition('=')
        if not sep or not frame.isdecimal():
            raise ValueError('Use --guide FRAME=IMAGE')
        index = int(frame)
        if index > plan['frames'] or index % STRIDE or str(index) in choices:
            raise ValueError('Use unique in-range guide frames divisible by eight')
        choices[str(index)] = image(path, story.parent)
    return choices


def resolve(plan, decisions, folder):
    """Annotate each shot with usable cached inputs or the work still required."""
    fields(decisions, {'version', 'cache', 'guides', 'handoff', 'prefix'}, 'production')
    if decisions.get('version') not in (1, 2, PRODUCTION_VERSION):
        raise ValueError('Unsupported production record')
    plan['director'] = decisions['version']
    cache = decisions.get('cache')
    if 'prefix' in decisions and 'handoff' not in decisions:
        raise ValueError('An approved prefix needs an actual shot handoff')
    overrides = decisions['guides']
    if not isinstance(overrides, dict):
        raise ValueError('Production guides must be a frame-to-image mapping')
    for frame, choice in overrides.items():
        if not frame.isdecimal() or int(frame) % STRIDE or int(frame) > plan['frames']:
            raise ValueError(f'Invalid guide frame {frame}')
        if digest(folder / choice['path']) != choice['sha256']:
            raise ValueError(f'Guide at frame {frame} changed. Review and save it again.')
    if 'handoff' in decisions:
        from tools.hybrid_handoff import load
        if cache or '0' in overrides:
            raise ValueError('Use either a handoff, a cache or an opening guide')
        _, _, plan['handoff'] = load(decisions['handoff'], folder, tuple(plan['resolution']))
        film = plan['handoff'].get('film_sha256')
        if film and 'prefix' in decisions and decisions['prefix']['sha256'] != film:
            raise ValueError('Use the finished film that matches this glide handoff')
    cached = []
    if cache is not None:
        path = folder / cache['path'] / 'manifest.json'
        if digest(path) != cache['sha256']:
            raise ValueError('The bound production manifest has changed')
        m = read(path)
        cached = m['shots']
        if not cached or len(cached) != len(cache['intents']):
            raise ValueError('Incomplete cache binding')
    valid = True
    for i, shot in enumerate(plan['shots']):
        a, b = shot['start'], shot['end']
        manual = {str(int(f)-a): dict(v, origin='manual') for f, v in overrides.items()
                  if a <= int(f) <= b}
        shot['guides'] = manual.copy()
        if not valid:
            reason = 'previous shot needs generation'
        elif i >= len(cached):
            reason = 'no cached take'
        elif shot['intent'] != cache['intents'][i]:
            reason = 'story or source changed'
        else:
            saved = cached[i]
            guides = {k: dict(path=v, sha256=m['files'][v], origin='cache')
                      for k, v in saved['guides'].items()}
            if any(v['sha256'] != guides.get(k, {}).get('sha256') for k, v in manual.items()):
                reason = 'guide choice changed'
            else:
                shot.update(status='cached', take=saved['source'], guides={**guides, **manual},
                            workflow=m['files'][saved['workflow']])
                continue
        valid = False
        needs = []
        if not i and '0' not in manual and 'handoff' not in plan:
            needs.append('establish opening from starter')
        if incoming_destination(plan, shot) and str(SPAN) not in manual:
            needs.append('choose destination')
        needs.append('animate')
        shot.update(status='pending', reason=reason, needs=needs)
    plan['cached'] = sum(s['status'] == 'cached' for s in plan['shots'])
    plan['pending'] = len(plan['shots']) - plan['cached']
    return plan


def incoming_destination(plan, shot):
    return shot['action'] == 'transform' and shot['end'] == plan['scenes'][shot['cue']]['arrival']


def show(plan, detailed):
    print(f"{plan['name']} | {plan['frames']/FPS:g}s | {plan['cached']} cached, "
          f"{plan['pending']} need generation")
    if 'handoff' in plan:
        h = plan['handoff']
        print('Verified starting frame.', 'Project the first still.' if h['projected'] else
              'Keep the original view.', h['reason'])
    if 'collected' in plan:
        print(f"Collected {plan['collected']} candidates locally. Use discover --rank with the same count.")
    if 'discovery' in plan:
        d = plan['discovery']
        print('Automatic:', *d['automatic'], '| Current:', *d['selected'])
        if d['stop']:
            print(f"Visit {d['stop']['candidate']}, then rediscover at {d['stop']['resume']/FPS:g}s "
                  f"for the original {d['end']/FPS:g}s arrival.")
        elif d['suggested_stop']:
            idea = d['suggested_stop']
            print(f"Optional stop at candidate {idea['candidate']}.", idea['reason'])
            print(f"Try review with --stop-at {idea['candidate']}." if idea['fits'] else
                  'This needs more time. No cue moved.')
        offset = d['prefix_frames']
        if offset:
            print('Film keyframes:', ', '.join(f'{(offset+int(f))/FPS:g}s = {i}' for f,i in d['guides'].items()))
        print('Chapter keyframes:' if offset else 'Keyframes:',
              ', '.join(f'{int(frame)/FPS:g}s = {i}' for frame, i in d['guides'].items()))
        if not d['stop'] and not d['scores'][d['selected'][-1]]['ready']:
            print('Low confidence: check the destination before animating.')
    for shot in plan['shots']:
        label = shot.get('take') or ', '.join(shot['needs'])
        if shot.get('reason') in ('story or source changed', 'guide choice changed'):
            label += ' (' + shot['reason'] + ')'
        print(f"{shot['start']/FPS:5g}-{shot['end']/FPS:3g}s  {shot['behavior']:16} "
              f"{shot['status']:7}  {label}")
        if detailed:
            scene = plan['scenes'][shot['cue']]
            if 'direction' not in shot:
                print('   ', shot['scene'])
            if 'direction' in shot:
                print('    Direction -', shot['direction'])
                if 'guide_reason' in shot:
                    print('    Guides -', shot['guide_reason'], 'Middle strength', shot['middle_strength'])
            elif 'camera' in scene:
                print('    Camera -', scene['camera'])
            if 'direction' not in shot and shot['action'] == 'elaborate' and 'elaboration' in scene:
                print('    Action -', scene['elaboration'])
            for k, guide in shot['guides'].items():
                print(f"    Frame {shot['start']+int(k)}  {guide['origin']}  {guide['path']}")
    if plan['pending']:
        print('Pending shots still need work. No animation is submitted.')


def main(command):
    parser = argparse.ArgumentParser(prog=f'visualizer {command}', description=__doc__)
    parser.add_argument('story', type=Path, help='Storyboard JSON or saved .visualizer/cut-…json with --assemble')
    parser.add_argument('--production', type=Path, help='Saved choices, default STORY.production.json')
    if command in ('render', 'produce'):
        from tools.hybrid_run import options
        options(parser)
        if command == 'produce':
            parser.epilog = ('Preview Modal animation costs offline by default. Discover stills locally. '
                             'Use --modal --review --execute --max-new-shots N for bounded production.')
            parser.add_argument('--review', action='store_true',
                                help='Pause for a saved selection before animating each new transition')
            parser.add_argument('--candidates', type=int, choices=range(3, 7), default=6,
                                help='Local stills per new discovery, default 6')
        parser.add_argument('--output', type=Path, help='New directory for the verified cut')
        parser.add_argument('--ffmpeg', default='ffmpeg', help='FFmpeg executable matching the reference')
        parser.add_argument('--through', type=float, help='Stop at this storyboard second, excluding an attached prefix')
    else:
        parser.add_argument('--json', action='store_true', help='Print the resolved shot plan')
    if command in ('discover', 'review'):
        parser.add_argument('--vary', action='append', default=[], metavar='SECOND=SEED',
                            help='Follow a rendered variation for later discovery or review')
        parser.add_argument('--after', type=float, help='Discover or review from a completed shot at this second')
        view = parser.add_mutually_exclusive_group()
        view.add_argument('--browser', action='store_true', help='Open local keyframe review')
        view.add_argument('--serve', action='store_true', help='Print a local review URL without opening it')
    if command == 'review':
        choice = parser.add_mutually_exclusive_group()
        choice.add_argument('--select', help='Save ordered candidate numbers, e.g. 2,4,6 (destination last), or auto to accept')
        choice.add_argument('--stop-at', type=int, metavar='N',
                            help='Visit candidate N, elaborate one shot, then resume toward the original cue')
        choice.add_argument('--restore', action='store_true', help='Restore automatic guides')
    if command == 'discover':
        mode = parser.add_mutually_exclusive_group()
        mode.add_argument('--generate', action='store_true', help='Use local ComfyUI for missing candidates')
        mode.add_argument('--collect', action='store_true', help='Generate local stills only, rank on another host')
        mode.add_argument('--rank', action='store_true', help='Rank existing local candidates with CPU CLIP')
        parser.add_argument('--port', type=int, default=8188, help='Local ComfyUI port')
        parser.add_argument('--candidates', type=int, choices=range(3, 7), default=6)
        parser.add_argument('--bind-cache', type=Path, help='Explicitly adopt a verified 24.1 production')
        parser.add_argument('--sha256', help='Expected manifest digest for --bind-cache')
        parser.add_argument('--prefix', type=Path, help='Approved silent film ending at --from-shot')
        parser.add_argument('--from-shot', type=Path, help='Start a fresh chapter from a local LTX run directory')
        parser.add_argument('--no-projection', action='store_true', help='Use the exact endpoint for discovery')
        parser.add_argument('--guide', action='append', default=[], metavar='FRAME=IMAGE',
                            help='Pin an absolute frame to a story-relative guide image')
    args = parser.parse_args()
    try:
        story = args.story.resolve()
        if command == 'render' and story.parent.name == '.visualizer' and story.name.startswith('cut-'):
            from tools.hybrid_assembly import replay_cut
            return replay_cut(story, args)
        record = (args.production or story.with_suffix('.production.json')).resolve()
        state = dict(version=PRODUCTION_VERSION, guides={})
        if record.exists():
            state = read(record)
        elif args.production and command != 'discover':
            raise ValueError(f'Missing production record: {record}')
        plan = compile_story(read(story), story.parent, version=state['version'])
        save = False
        if command == 'discover':
            if (args.sha256 is None) != (args.bind_cache is None) or args.sha256 == '':
                raise ValueError('Supply --bind-cache and --sha256 together')
            if args.prefix and not args.from_shot:
                raise ValueError('--prefix requires --from-shot')
            if args.no_projection and not args.from_shot:
                raise ValueError('--no-projection requires --from-shot')
            save = bool(args.bind_cache or args.guide or args.from_shot)
            if save and record.exists():
                raise ValueError('Keep existing choices. Use --production with a new filename.')
            if args.from_shot:
                from tools.hybrid_handoff import bind as bind_shot
                state['handoff'] = bind_shot(args.from_shot, record.parent, not args.no_projection)
            if args.prefix:
                from tools.hybrid_run import prefix_metadata
                state['prefix'] = dict(prefix_metadata(args.prefix),
                                       path=Path(os.path.relpath(args.prefix, record.parent)).as_posix())
            if args.bind_cache:
                state['cache'] = bind(plan, args.bind_cache.resolve(), args.sha256, record.parent)
            state['guides'] = manual_choices(args.guide, story, plan) if save else state['guides']
            if save:
                for guide in state['guides'].values():
                    guide['path'] = Path(os.path.relpath(story.parent / guide['path'], record.parent)).as_posix()
            if not record.exists() and (args.generate or args.collect or args.rank):
                save = True
        resolve(plan, state, record.parent)
        if command == 'produce':
            from tools.hybrid_run import run
            return run(plan, state, story, record, args, coordinate=True)
        if save:
            with record.open('x', encoding='utf-8') as fp:
                json.dump(state, fp, indent=2)
        if getattr(args, 'json', False) and (getattr(args, 'browser', False) or getattr(args, 'serve', False)):
            raise ValueError('Choose JSON or interactive review')
        from tools.keyframe_choices import apply
        apply(plan, state, story, record, args)
        from tools.hybrid_director import direct
        direct(plan)
        if command != 'render' and args.json:
            print(json.dumps(plan, indent=2))
            return
        if command == 'render':
            if args.local or args.modal or args.resume or args.assemble:
                from tools.hybrid_run import run
                return run(plan, state, story, record, args)
            if args.execute or args.vary or args.max_new_shots is not None:
                raise ValueError('Choose --local or --modal to preview new work first')
        show(plan, command == 'review')
        if command != 'render':
            return
        end = plan['frames'] if args.through is None else boundary(args.through)
        cache = state.get('cache')
        if not cache:
            raise ValueError('No cache is bound. Use discover with --bind-cache and --sha256 first.')
        cached_end = len(cache['intents']) * SPAN
        if end > plan['frames'] or end != cached_end:
            raise ValueError(f'Only the complete archived cut can be rendered. Use --through {cached_end/FPS:g} '
                             'on a story that includes the entire opening.')
        if any(s['status'] != 'cached' for s in plan['shots'] if s['start'] < end):
            raise ValueError('Some requested shots have changed. No output or model calls.')
        output = args.output or story.with_suffix('.render')
        encoder = shutil.which(args.ffmpeg)
        if not encoder:
            raise ValueError(f'Cannot find encoder: {args.ffmpeg}')
        reference_replay.replay(record.parent / cache['path'], output, cache['sha256'],
                                encoder=str(Path(encoder).absolute()))
        print('Finished:', output / 'finished.mp4')
    except (ValueError, OSError, KeyError, TypeError, OverflowError, RuntimeError,
            BadZipFile, ImportError) as error:
        parser.error(str(error))
