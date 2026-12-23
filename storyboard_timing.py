"""Shared musical clock and routing for legacy and unified storyboards."""
from dataclasses import dataclass
import math


def number(value, label):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f'{label} must be a finite number')
    return value


@dataclass(frozen=True)
class MusicalClock:
    bpm: float
    beats_per_bar: int
    offset: float

    @classmethod
    def from_config(cls, music, *, strict=False):
        if not isinstance(music, dict):
            raise ValueError('music must be an object')
        try:
            bpm, meter, offset = music['bpm'], music.get('beats_per_bar', 4), music.get('offset_seconds', 0)
            if strict:
                bpm = number(bpm, 'bpm')
                offset = number(offset, 'offset_seconds')
                if type(meter) is not int:
                    raise ValueError('beats_per_bar must be an integer')
            clock = cls(float(bpm), int(meter), float(offset))
        except (KeyError, TypeError, OverflowError) as exc:
            raise ValueError('Invalid musical grid') from exc
        if not math.isfinite(clock.bpm) or clock.bpm <= 0 or clock.beats_per_bar <= 0 or not math.isfinite(clock.offset):
            raise ValueError('Invalid musical grid')
        return clock

    @property
    def beat_seconds(self):
        return 60 / self.bpm

    def seconds_at(self, trigger):
        if 'seconds' in trigger:
            if 'bar' in trigger or 'beat' in trigger:
                raise ValueError('Specify seconds or bar/beat, not both')
            return number(trigger['seconds'], 'seconds')
        bar, beat = trigger.get('bar'), number(trigger.get('beat', 1), 'beat')
        if type(bar) is not int or bar < 1:
            raise ValueError('bar must be a one-based integer (or specify seconds)')
        if not 1 <= beat < self.beats_per_bar + 1:
            raise ValueError('beat must be within the current bar, starting at 1')
        return self.offset + ((bar - 1) * self.beats_per_bar + (beat - 1)) * self.beat_seconds

    def recurring_seconds(self, elapsed_bars):
        return self.offset + elapsed_bars * self.beats_per_bar * self.beat_seconds


def is_unified(storyboard):
    if 'storyboard_version' not in storyboard:
        return False
    if type(storyboard['storyboard_version']) is not int or storyboard['storyboard_version'] != 2:
        raise ValueError('Unsupported storyboard_version; expected 2')
    return True


FEEDBACK_COLOR_EFFECTS = ('hue_pulse', 'saturation_pulse')


def modulation_for_stage(config, stage):
    """Separate feedback and post-render scheduling before resolving overlaps."""
    return dict(config, **{
        key: [rule for rule in config.get(key, []) if rule.get('stage', 'post') == stage]
        for key in ('modulations', 'events')
    })


def validate_modulation_stage(rule):
    stage = rule.get('stage', 'post')
    if stage not in ('post', 'pre_flux'):
        raise ValueError('Effect stage must be post or pre_flux')
    if stage == 'pre_flux' and rule.get('effect') not in FEEDBACK_COLOR_EFFECTS:
        raise ValueError('pre_flux only supports hue_pulse and saturation_pulse')


def uses_scenes(board):
    return board.get('scene_stabilization', False) is not False or any(
        isinstance(e, dict) and ('scene' in e or 'elaboration_prompt' in e or 'transition_prompt' in e)
        for e in board.get('timeline', []))


# Opening and spiral arrival in the approved Crystal Valley take. Later
# scenes need room to change palette while retaining a link to the starter.
OPENING_COHERENCE = {'color_coherence': .58, 'luminance_coherence': .16}
TRANSITION_COHERENCE = {'color_coherence': .32, 'luminance_coherence': .12}


SCENE_DEFAULTS = 'readiness-v1'


def scene_events(board, events, duration, *, scene_defaults=SCENE_DEFAULTS):
    """Expand artist-facing scene descriptions on the existing storyboard clock."""
    if not uses_scenes(board):
        return events
    if type(board.get('scene_stabilization', False)) is not bool:
        raise ValueError('scene_stabilization must be boolean')
    ordered = sorted(events, key=lambda e: e['seconds'])
    result = []
    # Preserve authored controls. Supply a transition and a quieter tail only
    # for shorthand scenes, stopping each default at its first explicit edit.
    seeded = False
    authored = set()
    for index, event in enumerate(ordered):
        cue = event.copy()
        result.append(cue)
        seeded |= 'seed_mode' in cue
        authored.update(event)
        if 'transition_prompt' in cue and ('scene' not in cue or cue['seconds'] == 0):
            raise ValueError('Use transition_prompt with a scene after the opening')
        if not {'scene', 'elaboration_prompt'} & cue.keys():
            continue
        at = number(cue['seconds'], 'scene start')
        if not 0 <= at < duration:
            raise ValueError('Scene must begin within the render')
        for key in ('scene', 'elaboration_prompt', 'transition_prompt'):
            if key in cue and (not isinstance(cue[key], str) or not cue[key].strip()):
                raise ValueError(f'{key} must be nonempty text')
        if 'scene' not in cue:
            if not {'prompt', 'reference_image', 'denoise'} & cue.keys():
                raise ValueError('Pair elaboration_prompt with a scene or transition cue')
            continue
        if 'prompt' in cue:
            raise ValueError('Choose either scene or prompt on one cue')
        cue['prompt'] = cue['scene']
        if not seeded:
            cue['seed_mode'] = 'random'
            seeded = True
        opening = at == 0
        if scene_defaults is not None:
            # Only user-written keys persist as overrides. Keep explicit zero
            # and let the two channels be controlled independently.
            coherence = OPENING_COHERENCE if opening else TRANSITION_COHERENCE
            for key, value in coherence.items():
                if key not in authored:
                    cue[key] = value
        if (not opening and scene_defaults in ('choreography-v1', SCENE_DEFAULTS)
                and not {'hold', 'adaptive_hold'} & cue.keys()):
            from tools.scene_lifecycle import transition
            fps = number(board.get('generation_fps', 4), 'generation_fps')
            if fps <= 0:
                raise ValueError('generation_fps must be positive')
            result.extend(transition(cue, authored, ordered[index+1:], duration, fps))
            continue
        # Keep the original curve for holds and pre-choreography checkpoints.
        defaults = ((0, .36, .62),) if opening else (
            (0, .78, .92), (1, .72, .88), (1.5, .65, .82), (2, .57, .75), (3, .54, .73))
        for delay, denoise, blend in defaults:
            when = at + delay
            if when >= duration:
                break
            settings = dict(denoise=denoise, feedback_blend=blend)
            for other in ordered[index:]:
                if other['seconds'] > when:
                    break
                if other is not event and {'scene', 'prompt', 'hold', 'adaptive_hold',
                                            'reference_image', 'elaboration_prompt'} & other.keys():
                    settings.clear()
                    break
                for key in ('denoise', 'feedback_blend'):
                    if key in other:
                        settings.pop(key, None)
            if not settings:
                break
            if delay:
                result.append(dict(seconds=when, **settings))
            else:
                cue.update(settings)
    return sorted(result, key=lambda e: e['seconds'])


def split_storyboard(storyboard, *, scene_defaults=SCENE_DEFAULTS):
    """Return duration, generation timeline, and modulation settings."""
    if not isinstance(storyboard, dict):
        raise ValueError('Storyboard must be an object')
    if not is_unified(storyboard):
        duration = float(storyboard['duration'])
        events = scene_events(storyboard, storyboard.get('timeline', []), duration,
                              scene_defaults=scene_defaults)
        return duration, events, None

    music = storyboard.get('music')
    clock = MusicalClock.from_config(music, strict=True)
    if 'events' in music:
        raise ValueError('In a unified storyboard, put manual effects in timeline[].effects')
    if ('duration' in storyboard) == ('duration_bars' in storyboard):
        raise ValueError('Specify exactly one of duration (seconds) or duration_bars')
    if 'duration_bars' in storyboard:
        bars = number(storyboard['duration_bars'], 'duration_bars')
        duration = bars * clock.beats_per_bar * clock.beat_seconds
    else:
        duration = number(storyboard['duration'], 'duration')
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError('Duration must be positive and finite')

    recurring = music.get('modulations', [])
    if not isinstance(recurring, list):
        raise ValueError('music.modulations must be an array')
    for rule in recurring:
        if not isinstance(rule, dict) or type(rule.get('every_bars')) is not int or rule['every_bars'] <= 0:
            raise ValueError('Each recurring effect requires a positive integer every_bars')
        validate_modulation_stage(rule)
    exclusions = music.get('exclude_ranges', [])
    if not isinstance(exclusions, list):
        raise ValueError('music.exclude_ranges must be an array')
    modulation = dict(music, events=[], exclude_ranges=[])
    for bounds in exclusions:
        if not isinstance(bounds, list) or len(bounds) != 2:
            raise ValueError('Each exclusion must have a start and end')
        start, end = (clock.seconds_at(v) if isinstance(v, dict) else number(v, 'exclusion endpoint')
                      for v in bounds)
        if start >= end:
            raise ValueError('Exclusion end must be after its start')
        modulation['exclude_ranges'].append([start, end])

    generation = []
    timeline = storyboard.get('timeline', [])
    if not isinstance(timeline, list):
        raise ValueError('timeline must be an array')
    for entry in timeline:
        if not isinstance(entry, dict):
            raise ValueError('Timeline entries must be objects')
        seconds = clock.seconds_at(entry)
        settings = {key: value for key, value in entry.items()
                    if key not in ('bar', 'beat', 'seconds', 'effects')}
        if settings:
            generation.append(dict(settings, seconds=seconds))
        effects = entry.get('effects', [])
        if not isinstance(effects, list):
            raise ValueError('Timeline effects must be an array')
        for effect in effects:
            if not isinstance(effect, dict) or {'seconds', 'bar', 'beat'} & effect.keys():
                raise ValueError('Each effect must be an object using its timeline entry time')
            validate_modulation_stage(effect)
            modulation['events'].append(dict(effect, seconds=seconds))
    events = scene_events(storyboard, generation, duration, scene_defaults=scene_defaults)
    return duration, events, modulation


def generation_due(event_seconds, frame, fps):
    # Keep the legacy tolerance for equivalent floating-point boundaries.
    return event_seconds <= frame / fps + 1e-9


def hold_frames(events, count, fps):
    """Map each skipped source index to its anchor. -1 means the starter."""
    held = {}
    available = 0
    for event in sorted((e for e in events if 'hold' in e), key=lambda e: e['seconds']):
        spec = event['hold']
        if not isinstance(spec, dict) or set(spec) - {'seconds', 'anchor'}:
            raise ValueError('hold must contain seconds and an optional anchor')
        duration = number(spec.get('seconds'), 'hold.seconds')
        mode = spec.get('anchor', 'generated')
        if duration <= 0 or mode not in ('starter', 'generated'):
            raise ValueError('Use positive hold.seconds and a starter or generated anchor')
        seconds = number(event['seconds'], 'hold start')
        if seconds < 0 or (mode == 'starter' and seconds != 0):
            raise ValueError('A starter hold must begin at zero, and holds cannot start before zero')
        if seconds > count / fps or duration > count / fps + 1e-9:
            raise ValueError('A hold must fit within the source frames')
        first = max(0, math.ceil((seconds - 1e-9) * fps))
        if first >= count or first < available:
            raise ValueError('Overlapping hold or hold outside the source frames')
        # Start on the same source tick that fires the event. The end is exclusive.
        end = first + max(1, math.ceil((duration - 1e-9) * fps))
        if end > count:
            raise ValueError('A hold must fit within the source frames')
        anchor = -1 if mode == 'starter' else first
        if anchor + 1 >= end:
            raise ValueError('A generated hold must include at least one frame after its anchor')
        for i in range(anchor + 1, end):
            held[i] = anchor
        available = end
    return held


def output_frame(seconds, fps):
    return math.floor(seconds * fps + .5)
