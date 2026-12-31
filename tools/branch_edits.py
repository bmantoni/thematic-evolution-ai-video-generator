"""Revise generation cues on the parent clock and check the kept source frames."""
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path

from storyboard_timing import MusicalClock, is_unified
from tools.scene_lifecycle import source_frame


def add_arguments(parser):
    parser.add_argument('--scene', help='New destination for the next scene after the cut')
    parser.add_argument('--transition-prompt', help='New transition into that scene')
    parser.add_argument('--elaboration-prompt', help='New action after that scene settles')
    parser.add_argument('--storyboard', type=Path, help='Edited copy of the original board.json')


def edits_requested(args):
    prompts = {key: getattr(args, key) for key in ('scene', 'transition_prompt', 'elaboration_prompt')
               if getattr(args, key) is not None}
    if prompts and args.storyboard:
        raise ValueError('Choose either scene options or an edited --storyboard.')
    if any(not text.strip() for text in prompts.values()):
        raise ValueError('Supply nonempty text for each prompt.')
    return prompts


def earlier(frame, why):
    hint = (f'Try --after-frame {frame-1} or earlier.' if frame else
            'This changes the opening. Start a fresh render.')
    raise ValueError(f'{why} affects kept frame #{frame}. {hint}')


def changed_keys(old, new):
    return sorted(k for k in old.keys() | new.keys()
                  if k not in old or k not in new or old[k] != new[k])


def edit_board(board, fps, keep, path, prompts):
    timeline = board.get('timeline', [])
    clock = MusicalClock.from_config(board['music']) if is_unified(board) else None
    frames = [source_frame(clock.seconds_at(cue) if clock else cue['seconds'], fps)
              for cue in timeline]
    if path:
        try:
            revised = json.loads(path.expanduser().read_bytes())
        except (OSError, ValueError) as exc:
            raise ValueError(f'Cannot read the edited storyboard {path}: {exc}') from exc
        if not isinstance(revised, dict) or not isinstance(revised.get('timeline'), list):
            raise ValueError('Supply a complete storyboard with a timeline.')
        changed = set(changed_keys(board, revised)) - {'timeline'}
        if changed:
            raise ValueError('Keep the original top-level settings. Changed: ' + ', '.join(sorted(changed)))
        if len(revised['timeline']) != len(timeline):
            raise ValueError('Keep the existing timeline entries and edit their settings in place.')
    else:
        revised = deepcopy(board)
        scenes = sorted((frames[i], i) for i, cue in enumerate(timeline) if 'scene' in cue)
        index = next((i for frame, i in scenes if frame >= keep), None)
        if index is None:
            if scenes and scenes[-1][0]:
                earlier(scenes[-1][0], 'No later scene remains. Editing the last scene')
            raise ValueError('No future scene. For a manual prompt, edit a copy with --storyboard.')
        target = revised['timeline'][index]
        target.update(prompts)
        if 'scene' in prompts:
            for key in ('transition_prompt', 'elaboration_prompt'):
                if key in target and key not in prompts:
                    print(f"Keeping {key.replace('_', ' ')}: {target[key]}")

    changes = []
    for frame, old, new in zip(frames, timeline, revised['timeline'], strict=True):
        if not isinstance(new, dict):
            raise ValueError('Each timeline entry must be an object.')
        fields = changed_keys(old, new)
        if not fields:
            continue
        if {'seconds', 'bar', 'beat', 'effects'} & set(fields):
            raise ValueError(f'Keep the original timing and effects on the cue at frame #{frame}.')
        if {'seed', 'seed_mode'} & set(fields):
            raise ValueError('Keep storyboard seeds unchanged. Use --seed to vary the ending.')
        if 'reference_image' in fields:
            raise ValueError('Keep the original reference images. You can change reference_strength.')
        changes.append(dict(frame=frame, fields=fields))
    if not changes:
        raise ValueError('No changes found. Edit a future cue or omit the edit options.')
    changes.sort(key=lambda c: c['frame'])
    return revised, changes


def check_kept_frames(parent, cues, keep):
    """A release can ease toward the next denoise/blend *before* its cue."""
    original = parent.cues
    direct = next((i for i in range(keep) if original[i] != cues[i]), keep)
    # Even if the edited cue itself lies before the cut, suggest a cut that
    # includes the full lead-in instead of asking for a second correction.
    if any('adaptive_hold' in cue for cue in original[:direct]):
        check_release(parent, cues, direct)
    if direct < keep:
        fields = changed_keys(original[direct], cues[direct])
        earlier(direct, 'Changing ' + ', '.join(fields))


def check_release(parent, cues, keep):
    from tools.adaptive_holds import evolution
    original = parent.cues
    if not any(old['denoise'] != new['denoise'] or old['feedback_blend'] != new['feedback_blend']
               for old, new in zip(original[keep:], cues[keep:], strict=True)):
        return
    if parent.report['request'].get('mode') == 'local':
        log = parent.folder / 'generation/adaptive-holds.json'
        anchors = {row['first']: row['choice'] for row in json.loads(log.read_bytes())}
    else:
        rows = parent.report.get('scenes', {}).get('anchors', [])
        anchors = {row['first']: row['anchor'] for row in rows}
    for first, cue in enumerate(original[:keep]):
        spec = cue.get('adaptive_hold')
        if not spec or 'elaboration_prompt' not in spec:
            continue
        if first not in anchors:
            raise ValueError(f'Missing scene decisions for frame #{first}. Use the complete original job.')
        anchor = anchors[first]
        if anchor is None or anchor >= keep:
            continue
        stop = min(anchor + spec['frames'], spec['end'])
        fps = parent.plan.generation_fps if spec['evolution'] == 'scene-v1' else None
        prompt = spec['elaboration_prompt'] or original[anchor]['prompt']
        before = evolution(original, anchor, stop, prompt, fps=fps)
        after = evolution(cues, anchor, stop, prompt, fps=fps)
        for old, new in zip(before, after, strict=True):
            if old['frame'] >= keep:
                break
            if old != new:
                earlier(old['frame'], 'Easing into the new ' + ', '.join(changed_keys(old, new)))


def revise(parent, keep, path, prompts):
    from render_validation import validate_storyboard
    from tools import cloud_render, frame_analysis
    from tools.private_inputs import _staged_bundle

    board, changes = edit_board(parent.board, parent.plan.generation_fps, keep, path, prompts)
    files = dict(parent.data.payloads)
    index = json.loads(parent.data.manifest)
    # Give the artist a precise setting error before general bundle validation.
    validate_storyboard(board, files[index['starter']],
                        {key: files[key] for key in index['references']}, local_scenes=True)
    files['board.json'] = json.dumps(board, indent=2, ensure_ascii=False).encode()
    with _staged_bundle(files) as folder:
        data, plan, _, post, _ = cloud_render.prepare(folder, local_scenes=True)
        if plan != parent.plan:
            raise ValueError('Keep the original resolution, duration and frame rates.')
        cues = frame_analysis.dry_run(folder / 'board.json', parent.report['request'])
    # A previous branch may already have replaced the storyboard's seed sequence.
    for old, new in zip(parent.cues, cues, strict=True):
        new['seed'] = old['seed']
    check_kept_frames(parent, cues, keep)
    if changes[0]['frame'] < keep:
        earlier(changes[0]['frame'], 'Editing that cue')
    if cues == parent.cues:
        raise ValueError('The edit does not change any generated settings. Check for another override.')
    for change in changes:
        frame = change['frame']
        print(f"Change at #{frame} ({frame/plan.generation_fps:.3f}s): {', '.join(change['fields'])}")
    return replace(parent, board=board, data=data, post=post, cues=cues, changes=changes)
