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


def split_storyboard(storyboard):
    """Return duration, generation timeline, and modulation settings."""
    if not isinstance(storyboard, dict):
        raise ValueError('Storyboard must be an object')
    if not is_unified(storyboard):
        return float(storyboard['duration']), storyboard.get('timeline', []), None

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
    return duration, generation, modulation


def generation_due(event_seconds, frame, fps):
    # Keep the legacy tolerance for equivalent floating-point boundaries.
    return event_seconds <= frame / fps + 1e-9


def output_frame(seconds, fps):
    return math.floor(seconds * fps + .5)
