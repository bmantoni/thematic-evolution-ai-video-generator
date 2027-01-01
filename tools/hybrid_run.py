"""Plan a bounded chapter, collect earlier work, or explicitly submit new shots."""
import json
from pathlib import Path
import shutil
import tempfile

from tools import hybrid_takes as takes
from tools.hybrid_discovery import endpoint, save_json
from tools.hybrid_story import signature
from tools.hybrid_storyboard import boundary, FPS, SPAN
from tools.reference_replay import read, digest
from tools.compute_estimate import compute_cost
from tools.shot_backend import RESOURCES, TIMEOUT


def options(parser):
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--local', action='store_true', help='Use local ComfyUI for animation (advanced)')
    mode.add_argument('--modal', action='store_true', help='Use Modal LTX for animation. Discovery stays local')
    mode.add_argument('--resume', action='store_true', help='Reconnect and retrieve only, never submit')
    mode.add_argument('--assemble', action='store_true', help='Assemble verified takes offline')
    parser.add_argument('--execute', action='store_true', help='Permit new jobs on the chosen provider')
    parser.add_argument('--max-new-shots', type=int, help='Maximum new jobs for this command')
    parser.add_argument('--port', type=int, default=8188)
    parser.add_argument('--vary', action='append', default=[], metavar='SECOND=SEED',
                        help='Try another seed for the shot starting at this chapter second')


def variations(values, start, end):
    result = {}
    for value in values:
        second, _, raw = value.partition('=')
        frame = boundary(float(second))
        seed = int(raw)
        if not start <= frame < end or frame in result or not 0 <= seed < 2**64:
            raise ValueError('Use one seed per pending shot, e.g. --vary 4=27')
        result[frame] = seed
    return result


def opening(plan, state, story, record, temp):
    if plan['cached']:
        if plan['cached'] != len(state['cache']['intents']):
            raise ValueError('The reference changed. Bind a matching opening or use a new chapter.')
        data = endpoint(state, record.parent, plan['cached']-1, tuple(plan['resolution']), padded=True)
        path = temp/'opening.png'
        path.write_bytes(data)
        return path
    if 'cache' in state:
        raise ValueError('Changed cached opening. Use a separate production record.')
    if 'handoff' in state:
        path = record.parent/state['handoff']['path']/'frame_096.png'
        if digest(path) != plan['handoff']['endpoint']:
            raise ValueError('Changed handoff')
        return path
    guide = plan['shots'][0]['guides'].get('0')
    return record.parent/guide['path'] if guide else story.parent/plan['starter']['path']


def prefix_metadata(path):
    from tools.finish_film import inspect_video, check_times
    info = inspect_video(path)
    check_times(info, FPS, len(info))
    import cv2
    video = cv2.VideoCapture(str(path))
    size = tuple(int(video.get(field)) for field in (cv2.CAP_PROP_FRAME_WIDTH, cv2.CAP_PROP_FRAME_HEIGHT))
    video.release()
    if len(info) % SPAN or size != (1792, 1008):
        raise ValueError('Prefix must be a 1792 x 1008 hybrid film of complete shots')
    return dict(frames=len(info), sha256=digest(path))


def preview(plan, state, record, source, end, seeds):
    folder = record.parent
    rows = []
    current = takes.fingerprint(source)
    for i, shot in enumerate(plan['shots'][:end//SPAN]):
        if shot['status'] == 'cached':
            continue
        seed = seeds.get(shot['start'])
        guides = [takes.fingerprint(p) for p in takes.inputs(shot, folder)]
        item = dict(index=i, frame=shot['start'], seed=seed, guides=guides, action='dependent')
        missing = [x for x in shot['needs'] if x not in ('animate','establish opening from starter')]
        if missing:
            item.update(action='blocked', reason=', '.join(missing))
            current = None
        elif current:
            key = takes.identify(shot, seed, current, guides)
            action, last = takes.inspect(folder/'.visualizer'/key)
            item.update(action=action, key=key)
            current = takes.fingerprint(last) if last else None
        rows.append(item)
    return rows


def display(rows, provider, offset):
    for r in rows:
        t = (r['frame']+offset)//FPS
        print(f"{t:3d}–{t+4}s  {r['action']}  {r.get('reason',r.get('key','')[:12])}")
    count = sum(r['action'] in ('new','dependent') for r in rows)
    print(f'Up to {count} new four-second shot(s). Dependent shots are rechecked after each endpoint.')
    if provider == 'modal' and count:
        print(f'Estimated L40S compute {compute_cost(135*count, RESOURCES)} at 135 seconds per shot. '
              f'At the {TIMEOUT}s cutoff per shot: {compute_cost(TIMEOUT*count, RESOURCES)} total. '
              'Storage and transfer extra.')
    return count


def run(plan, state, story, record, args, *, coordinate=False):
    if plan['resolution'] != [1792,1008]:
        raise ValueError('The LTX research workflows require 1792 x 1008')
    provider = 'modal' if args.modal else 'local' if args.local else None
    if args.execute and (not provider or not args.max_new_shots or args.max_new_shots < 1):
        raise ValueError('Choose --local or --modal and set a positive --max-new-shots for --execute')
    if args.max_new_shots is not None and not args.execute:
        raise ValueError('--max-new-shots requires --execute')
    end = plan['frames'] if args.through is None else boundary(args.through)
    start = plan['cached'] * SPAN
    if not start < end <= plan['frames']:
        raise ValueError('Choose a chapter end after the cached opening and within the film')
    prefix = state.get('prefix')
    if prefix:
        movie = record.parent/prefix['path']
        if digest(movie) != prefix['sha256']:
            raise ValueError('Changed approved film')
    offset = prefix['frames'] if prefix else 0
    seeds = variations(args.vary, start, end)
    with tempfile.TemporaryDirectory() as tmp:
        first = opening(plan, state, story, record, Path(tmp))
        coordinator = None
        active = args.execute or args.resume or args.assemble
        if coordinate:
            from tools.hybrid_coordinator import Coordinator
            coordinator = Coordinator(plan, state, story, record, args, end)
            if coordinator.searches and not (args.resume or args.assemble):
                print(f'{len(coordinator.searches)} unpinned transition(s). '
                      f'Up to {args.candidates} local stills per discovery. Saved picks are reused.')
        if start or offset:
            print(f'Reuse approved opening through {(start+offset)//FPS}s.')
        if coordinator and active:
            # Resolve each take just in time. Later inputs cannot be known yet.
            rows = [dict(index=i, seed=seeds.get(i*SPAN), action='dependent')
                    for i in range(start//SPAN, end//SPAN)]
            count = min(args.max_new_shots or 0, len(rows))
        else:
            rows = (coordinator.preview(first, end, seeds) if coordinator else
                    preview(plan, state, record, first, end, seeds))
            # Default only the estimate. Submissions always require a named provider.
            count = display(rows, provider or 'modal', offset)
        if not active:
            if any(r['action'] == 'blocked' for r in rows):
                print('Resolve missing guides or shorten with --through before starting.')
            print('Preview only. No provider requests.')
            return
        if args.execute and not coordinator:
            if any(r['action'] == 'blocked' for r in rows):
                raise ValueError('Resolve missing guides, or use --through to stop before them.')
            if any(r['action'] not in ('new','dependent','reuse') for r in rows):
                raise ValueError('There is unfinished work. Use --resume before new submissions.')
            if count > args.max_new_shots:
                raise ValueError('New shots exceed this command’s allowance. Shorten with --through.')
        output = args.output
        if output and output.exists():
            raise ValueError('Use a fresh --output folder or omit it to keep takes only.')
        if args.assemble and not output:
            raise ValueError('Supply --output for assembly.')
        if output and not shutil.which(args.ffmpeg):
            raise ValueError('Missing FFmpeg')
        if not record.exists():
            with record.open('x') as f:
                json.dump(state,f)
        archive = record.parent/'.visualizer'
        archive.mkdir(exist_ok=True)
        selected = []
        source = first
        remaining = count if args.execute else 0
        for row in rows:
            i, seed = row['index'], row['seed']
            if coordinator:
                plan = coordinator.advance(i, source, bool(remaining))
                if plan is None:
                    if args.assemble:
                        raise ValueError('Missing discovery. No generation requested.')
                    print(f'Stopped before discovery at {i*SPAN/FPS:g}s. No new jobs allowed.')
                    return
                shot = plan['shots'][i]
                missing = [n for n in shot['needs'] if n not in ('animate', 'establish opening from starter')]
                if missing:
                    raise ValueError('Stopped at ' + ', '.join(missing))
                row['guides'] = [takes.fingerprint(p) for p in takes.inputs(shot, record.parent)]
            else:
                shot = plan['shots'][i]
            if row['action']=='blocked':
                raise ValueError('Stopped at ' + row['reason'])
            before = takes.fingerprint(source)
            key = takes.identify(shot, seed, before, row['guides'])
            folder = archive/key
            action, last = takes.inspect(folder)
            print(f'Shot {i+1} · {key[:12]} · {action}', flush=True)
            if action == 'new':
                if row['action'] == 'reuse':
                    raise ValueError('An approved take disappeared during this run. Preview again.')
                if not args.execute or not remaining:
                    if args.assemble:
                        raise ValueError('Missing takes. No generation requested.')
                    print('Stopped before new work. Preview the remaining shots.')
                    return
                if coordinator and coordinator.needs_review(shot):
                    return
                paths = [source, *takes.inputs(shot, record.parent)]
                job = takes.prepare(folder,shot,i,seed,paths,provider,before,row['guides'])
                remaining -= 1
                last = takes.execute(folder,job,args.port,reconnect=False)
            elif action != 'reuse':
                if not args.resume:
                    raise ValueError('Shot already reserved. Use --resume.')
                last = takes.execute(folder,read(folder/'job.json'),args.port,reconnect=True)
            source = last
            selected.append(key)
            snapshot = dict(version=1, through=shot['end'], takes=selected, production=state,
                            shots=plan['shots'][:i+1], record=record.name)
            revision = signature(snapshot)
            target = archive/('cut-'+revision+'.json')
            if not target.exists():
                save_json(target,snapshot)
            print(f'Verified through {(shot["end"]+offset)/FPS:g}s. Endpoint in {last.parent}', flush=True)
        print('Saved cut', target)
        if output:
            from tools.hybrid_assembly import assemble
            assemble(snapshot, record.parent, output, shutil.which(args.ffmpeg))
