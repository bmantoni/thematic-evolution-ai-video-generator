"""Hybrid planning and rendering. New generation always requires explicit execution."""
import argparse
import json
import os
from pathlib import Path
import shutil
from zipfile import BadZipFile

from tools.hybrid import archive
from tools.hybrid.files import read
from tools.hybrid.records import bind, manual_choices, resolve
from tools.hybrid.story import PRODUCTION_VERSION, compile_story
from tools.hybrid.timing import FPS, SPAN, boundary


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
        from tools.hybrid.production.run import options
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
            from tools.hybrid.production.assembly import replay_cut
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
                from tools.hybrid.handoff import bind as bind_shot
                state['handoff'] = bind_shot(args.from_shot, record.parent, not args.no_projection)
            if args.prefix:
                from tools.hybrid.handoff import prefix_metadata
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
            from tools.hybrid.production.run import run
            return run(plan, state, story, record, args, coordinate=True)
        if save:
            with record.open('x', encoding='utf-8') as fp:
                json.dump(state, fp, indent=2)
        if getattr(args, 'json', False) and (getattr(args, 'browser', False) or getattr(args, 'serve', False)):
            raise ValueError('Choose JSON or interactive review')
        from tools.hybrid.production.review import apply
        apply(plan, state, story, record, args)
        from tools.hybrid.direction import direct
        direct(plan)
        if command != 'render' and args.json:
            print(json.dumps(plan, indent=2))
            return
        if command == 'render':
            if args.local or args.modal or args.resume or args.assemble:
                from tools.hybrid.production.run import run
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
        archive.replay(record.parent / cache['path'], output, cache['sha256'],
                                encoder=str(Path(encoder).absolute()))
        print('Finished:', output / 'finished.mp4')
    except (ValueError, OSError, KeyError, TypeError, OverflowError, RuntimeError,
            BadZipFile, ImportError) as error:
        parser.error(str(error))
