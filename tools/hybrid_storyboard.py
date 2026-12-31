"""Offline storyboard compiler for the experimental four-second hybrid renderer."""
import argparse
import json
from pathlib import Path

from storyboard_timing import MusicalClock, number

FPS = 24
SPAN = 96
STRIDE = 8


def boundary(seconds):
    frames = number(seconds, 'cue time') * FPS
    if frames < 0 or abs(frames-round(frames)) > 1e-6 or round(frames) % SPAN:
        raise ValueError('This experiment requires cues on four-second boundaries')
    return round(frames)


def text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Each shot needs a nonempty visual direction')
    return value.strip()


def compile_board(board):
    """A scene time is its arrival. The preceding shot transforms into that scene."""
    clock = MusicalClock.from_config(board.get('music', {'bpm': 120}), strict=True)
    duration = boundary(board['duration'])
    cues = board['timeline']
    if not cues or not duration:
        raise ValueError('Supply an opening scene and a positive duration')
    events = {}
    for cue in cues:
        if 'bar' in cue and 'music' not in board:
            raise ValueError('Bar cues need a musical clock')
        when = boundary(clock.seconds_at(cue))
        if (not events and when != 0) or (events and when <= max(events)) or when > duration:
            raise ValueError('Start at zero and give scenes increasing arrival times within the piece')
        text(cue['scene'])
        events[when] = cue

    active = events[0]
    shots = []
    for start in range(0, duration, SPAN):
        end = start + SPAN
        if start in events:
            elapsed = 0
        incoming = events.get(end)
        if incoming:
            intent = incoming.get('transition_prompt', incoming['scene'])
            action = 'transform'
        else:
            intent = active.get('elaboration_prompt', active['scene'])
            if isinstance(intent, list):
                if not intent:
                    raise ValueError('Provide at least one elaboration prompt')
                intent = intent[min(elapsed, len(intent)-1)]
            elapsed += 1
            action = 'elaborate'
        target = incoming or active
        shots.append(dict(start=start, end=end, action=action, scene=target['scene'],
                          direction=text(intent)))
        active = target
    return dict(fps=FPS, frames=duration, shots=shots)


def guide_times(count):
    from tools.keyframe_plan import positions
    return positions(count, SPAN, STRIDE)


def schedule(plan, anchors):
    """Resolve reusable images, guide paths and existing takes separately from intent."""
    scheduled = []
    for shot in plan['shots']:
        key = str(shot['end'])
        entry = anchors.get(key, {})
        if not isinstance(entry, dict) or set(entry) - {'image', 'via', 'reuse'}:
            raise ValueError('Unexpected keyframe entry')
        if shot['action'] == 'transform' and not entry.get('image'):
            raise ValueError(f'Choose a destination for frame {key}')
        via = entry.get('via', [])
        if via and not entry.get('image'):
            raise ValueError('Intermediate guides need a destination')
        if entry.get('image'):
            times = guide_times(len(via)+2)
        else:
            times = [0]
        scheduled.append(dict(shot, guide_frames=times, **entry))
    if set(anchors) - {str(shot['end']) for shot in scheduled}:
        raise ValueError('An anchor is outside the planned shots')
    return scheduled


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('board', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    try:
        result = compile_board(json.loads(args.board.read_bytes()))
        with args.output.open('x') as f:
            json.dump(result, f, indent=2)
    except (OSError, KeyError, ValueError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
