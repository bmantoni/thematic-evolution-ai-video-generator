"""Offline validation of the supported private storyboard profile."""
from dataclasses import dataclass
from fractions import Fraction
import io
import json
import math
from pathlib import Path
import warnings

from PIL import Image

from chain_flux import adaptive_config, camera_easing_seconds, effective_denoise, generation_count
from render_settings import DEFAULT_LIMITS
from storyboard_resolution import fit_starter, parse_resolution
from storyboard_timing import generation_due, hold_frames, is_unified, number, split_storyboard


@dataclass(frozen=True)
class RenderPlan:
    width: int
    height: int
    generation_fps: float
    output_fps: int
    generated_frames: int
    output_frames: int
    duration_seconds: float
    interpolation: bool


BOARD_KEYS = {
    'storyboard_version', 'start_image', 'resolution', 'duration', 'duration_bars',
    'generation_fps', 'output_fps', 'interpolation', 'timeline', 'music',
    'reference_seed', 'adaptive_denoise', 'camera_easing',
}
EVENT_KEYS = {
    'seconds', 'bar', 'beat', 'prompt', 'denoise', 'zoom', 'rotation', 'pan_x',
    'pan_y', 'seed', 'seed_mode', 'color_coherence', 'luminance_coherence',
    'feedback_blend', 'steps', 'cfg', 'sampler_name', 'scheduler',
    'color_reference', 'reference_image', 'reference_strength', 'effects', 'hold',
}


def _object(value, allowed, label):
    if not isinstance(value, dict) or set(value) - allowed:
        raise ValueError(f'Invalid or unsupported {label} settings')
    return value


def _range(value, low, high, label, *, integer=False):
    if integer and type(value) is not int:
        raise ValueError(f'{label} must be an integer')
    try:
        valid = low <= number(value, label) <= high
    except OverflowError:
        valid = False
    if not valid:
        raise ValueError(f'{label} must be between {low} and {high}')
    return value


def _png_structure(data):
    # Pillow can inflate compressed ancillary metadata during Image.open.
    # Reject those chunks before passing untrusted bytes to the decoder.
    if not data.startswith(b'\x89PNG\r\n\x1a\n'):
        raise ValueError('Expected PNG image')
    offset = 8
    chunks = 0
    while offset + 12 <= len(data):
        size = int.from_bytes(data[offset:offset + 4], 'big')
        kind = data[offset + 4:offset + 8]
        chunks += 1
        if chunks > 4096 or kind not in {
                b'IHDR', b'PLTE', b'IDAT', b'IEND', b'tRNS', b'gAMA', b'cHRM',
                b'sRGB', b'pHYs', b'bKGD', b'sBIT', b'tEXt', b'tIME'}:
            raise ValueError('Unsupported PNG metadata or animation')
        if kind != b'IDAT' and size > 65536:
            raise ValueError('Excessive PNG metadata')
        offset += size + 12
        if kind == b'IEND':
            if size or offset != len(data):
                raise ValueError('Invalid PNG ending')
            return
    raise ValueError('Incomplete PNG image')


def _jpeg_structure(data):
    """Walk marker segments and entropy-coded scans through the first EOI."""
    if not data.startswith(b'\xff\xd8'):
        raise ValueError('Expected JPEG image')
    offset = 2
    in_scan = False
    saw_scan = False
    while offset < len(data):
        if in_scan:
            # Scan bytes can contain stuffed FF bytes and restart markers.
            offset = data.find(b'\xff', offset)
            if offset < 0:
                break
        if data[offset] != 0xff:
            raise ValueError('Invalid JPEG marker')
        while offset < len(data) and data[offset] == 0xff:
            offset += 1
        if offset >= len(data):
            break
        marker = data[offset]
        offset += 1
        if in_scan and (marker == 0 or 0xd0 <= marker <= 0xd7):
            continue
        in_scan = False
        if marker == 0xd9:
            if not saw_scan or offset != len(data):
                raise ValueError('Invalid JPEG ending or trailing data')
            return
        if marker == 0x01:
            continue
        if marker < 0xc0 or 0xd0 <= marker <= 0xd8:
            raise ValueError('Invalid JPEG marker')
        if offset + 2 > len(data):
            break
        # Segment lengths include their own two bytes. Metadata may itself
        # contain JPEG thumbnails, so marker searches must skip these bytes.
        size = int.from_bytes(data[offset:offset + 2], 'big')
        if size < 2 or offset + size > len(data):
            raise ValueError('Invalid JPEG segment length')
        offset += size
        if marker == 0xda:
            in_scan = True
            saw_scan = True
    raise ValueError('Incomplete JPEG image')


def validate_image(data, name, limits=DEFAULT_LIMITS):
    """Verify a single still image and force a complete bounded decode."""
    if not isinstance(data, bytes) or not 0 < len(data) <= limits.max_image_bytes:
        raise ValueError('Image byte limit exceeded or empty image')
    suffix = name.lower().rsplit('.', 1)[-1]
    expected = {'png': 'PNG', 'jpg': 'JPEG', 'jpeg': 'JPEG'}.get(suffix)
    if expected is None:
        raise ValueError('Private images must be PNG or JPEG')
    if expected == 'PNG':
        _png_structure(data)
    else:
        _jpeg_structure(data)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data), formats=[expected]) as image:
                width, height = image.size
                if image.format != expected or getattr(image, 'n_frames', 1) != 1:
                    raise ValueError('Expected a single still image matching its extension')
                if (min(width, height) < 1 or max(width, height) > limits.max_source_dimension
                        or width * height > limits.max_source_pixels):
                    raise ValueError('Source image dimensions exceed the resource limit')
                image.verify()
            with Image.open(io.BytesIO(data), formats=[expected]) as image:
                image.load()
                image.convert('RGB').close()
    except (OSError, SyntaxError, OverflowError, Image.DecompressionBombError,
            Image.DecompressionBombWarning) as exc:
        raise ValueError('Invalid or excessive private image') from exc
    return width, height


def _event(event, references, limits):
    for key, bounds in {
            'denoise': (0, 1), 'zoom': (1, 16), 'rotation': (-3600, 3600),
            'pan_x': (-0.5, 0.5), 'pan_y': (-0.5, 0.5), 'color_coherence': (0, 1),
            'luminance_coherence': (0, 1), 'feedback_blend': (0, 1),
            'cfg': (0, 30), 'reference_strength': (0.000001, 10)}.items():
        if key in event:
            _range(event[key], *bounds, key)
    if 'seed' in event:
        _range(event['seed'], 0, 2**64 - 1, 'seed', integer=True)
    if 'steps' in event:
        _range(event['steps'], 1, limits.max_steps, 'steps', integer=True)
    for key, allowed in {
            'seed_mode': ('fixed', 'increment', 'random'),
            'color_reference': ('current', 'original'),
            'sampler_name': ('euler',), 'scheduler': ('simple',)}.items():
        if key in event and event[key] not in allowed:
            raise ValueError(f'Unsupported {key}')
    for key in ('prompt', 'scene', 'elaboration_prompt', 'transition_prompt'):
        if key not in event:
            continue
        prompt = event[key]
        if (not isinstance(prompt, str) or not prompt.strip() or '\x00' in prompt
                or len(prompt.encode('utf-8')) > limits.max_prompt_bytes):
            raise ValueError('Invalid or excessive prompt')
    reference = event.get('reference_image')
    if reference is not None and (
            not isinstance(reference, str) or reference == 'random' or reference not in references):
        raise ValueError('reference_image must name a declared private reference or be null')


def _effective_sampling(events, generated, fps, limits, adaptive, references):
    # Resolve the trusted engine workflow independently of the bundle and cwd.
    workflow_path = Path(__file__).resolve().with_name('flux-fp16-image-to-image.json')
    workflow = json.loads(workflow_path.read_text(encoding='utf-8'))
    trigger_frame = 0
    used = set()
    state = {'reference_image': None,
             'denoise': workflow['56:52']['inputs']['denoise'],
             'steps': workflow['56:52']['inputs']['steps'],
             'prompt': workflow['56:51']['inputs']['text']}
    ordered = sorted(events, key=lambda event: event['seconds'])
    index = 0
    held = hold_frames(events, generated, fps)
    for frame in range(generated):
        while index < len(ordered) and generation_due(ordered[index]['seconds'], frame, fps):
            event = ordered[index]
            if 'denoise' in event:
                trigger_frame = frame
            for key in state:
                if key in event:
                    state[key] = event[key]
            index += 1
        if frame in held:
            continue
        _event(state, references, limits)
        # Like the renderer, use the final selection after all events due on this frame.
        if state['reference_image'] is not None:
            used.add(state['reference_image'])
        denoise = effective_denoise(state['denoise'], (frame - trigger_frame) / fps, adaptive)
        # KSampler builds a longer schedule before selecting the requested tail.
        # Check before division so even a subnormal value fails safely.
        if denoise <= 0 or state['steps'] > limits.max_schedule_steps * denoise:
            raise ValueError(f'Effective denoise exceeds schedule limit at frame {frame}')
    if used != set(references):
        raise ValueError('Every declared reference must be selected on a generated frame')


def _effects(rules, *, recurring=False):
    keys = {'stage', 'effect', 'strength', 'attack_beats', 'decay_beats'}
    if recurring:
        keys.add('every_bars')
    if not isinstance(rules, list) or len(rules) > 8 or (not recurring and not rules):
        raise ValueError('Expected up to eight effect rules')
    for rule in rules:
        _object(rule, keys, 'effect')
        if rule.get('effect') not in ('hue_pulse', 'saturation_pulse', 'brightness_pulse',
                                     'bloom_pulse', 'zoom_pulse', 'rotation_pulse'):
            raise ValueError('Unknown effect')
        _range(rule.get('strength'), -360, 360, 'strength')
        _range(rule.get('attack_beats', 0), 0, 256, 'attack_beats')
        _range(rule.get('decay_beats', 2), 0.000001, 256, 'decay_beats')
    # split_storyboard validates stage, bar interval and musical timing.


def validate_storyboard(board, starter, references, limits=DEFAULT_LIMITS, *, local_scenes=False):
    """Validate bytes from a verified bundle without invoking the renderer or GPU."""
    keys = BOARD_KEYS | {'scene_stabilization'} if local_scenes else BOARD_KEYS
    event_keys = EVENT_KEYS | {'scene', 'elaboration_prompt', 'transition_prompt'} if local_scenes else EVENT_KEYS
    _object(board, keys, 'storyboard')
    if not isinstance(board.get('start_image'), str):
        raise ValueError('A declared start_image is required')
    if len(references) > limits.max_references:
        raise ValueError('Too many references')
    unified = is_unified(board)
    if unified:
        music = _object(board.get('music'), {
            'bpm', 'beats_per_bar', 'offset_seconds', 'enabled', 'bloom_persistence_seconds',
            'modulations', 'exclude_ranges'}, 'music')
        _effects(music.get('modulations', []), recurring=True)
        _range(music.get('bloom_persistence_seconds', 0), 0, 256, 'bloom_persistence_seconds')
        _range(music.get('bpm'), 1, 1000, 'bpm')
        _range(music.get('beats_per_bar', 4), 1, 64, 'beats_per_bar', integer=True)
        _range(music.get('offset_seconds', 0), -limits.max_duration_seconds,
               limits.max_duration_seconds, 'offset_seconds')
        if type(music.get('enabled', True)) is not bool:
            raise ValueError('music.enabled must be boolean')
    elif 'music' in board or 'duration_bars' in board:
        raise ValueError('Musical timing requires storyboard_version 2')
    if ('duration' in board) == ('duration_bars' in board):
        raise ValueError('Specify exactly one duration or duration_bars')
    duration_key = 'duration' if 'duration' in board else 'duration_bars'
    _range(board[duration_key], 0.000001, 1_000_000, duration_key)
    timeline = board.get('timeline', [])
    if not isinstance(timeline, list) or len(timeline) > limits.max_timeline_entries:
        raise ValueError('Invalid or excessive timeline')
    for entry in timeline:
        _object(entry, event_keys, 'timeline entry')
        if not unified and ('seconds' not in entry or {'bar', 'beat'} & entry.keys()):
            raise ValueError('Legacy timeline entries require seconds')
        if 'bar' in entry:
            _range(entry['bar'], 1, 1_000_000, 'bar', integer=True)
        if not set(entry) - {'seconds', 'bar', 'beat'}:
            raise ValueError('Timeline entry requires generation settings')
        if 'effects' in entry:
            if not unified:
                raise ValueError('Effects require storyboard_version 2')
            _effects(entry['effects'])
        _event(entry, references, limits)
    if 'reference_seed' in board:
        _range(board['reference_seed'], 0, 2**64 - 1, 'reference_seed', integer=True)
    if 'adaptive_denoise' in board:
        adaptive = _object(board['adaptive_denoise'], {
            'enabled', 'baseline', 'threshold', 'decay_rate', 'exponent', 'hold_seconds'},
            'adaptive_denoise')
        for key in set(adaptive) - {'enabled'}:
            _range(adaptive[key], 0, 1000, key)
    if 'camera_easing' in board:
        easing = _object(board['camera_easing'], {'duration_seconds', 'duration_beats'},
                         'camera_easing')
        for key, value in easing.items():
            _range(value, 0.000001, 10000, key)
        camera_easing_seconds(board)
    duration, events, _ = split_storyboard(board)
    _range(duration, 0.000001, limits.max_duration_seconds, 'duration')
    for event in events:
        seconds = _range(event['seconds'], 0, duration, 'timeline seconds')
        if seconds >= duration:
            raise ValueError('Timeline event is outside the render duration')
    fps = float(_range(board.get('generation_fps', 4), 1, limits.max_generation_fps,
                       'generation_fps'))
    # FFmpeg's frame-rate parser bounds both terms of the reduced rate.
    # Keep the preflight fraction exactly representable by the image demuxer.
    rate = Fraction(str(fps))
    if max(rate.numerator, rate.denominator) > 1_001_000:
        raise ValueError('generation_fps must reduce to a fraction with both terms at most 1001000')
    output_fps = _range(board.get('output_fps', 24), 1, limits.max_output_fps,
                        'output_fps', integer=True)
    generated = generation_count(fps, duration, board)
    if not 1 <= generated <= limits.max_generated_frames:
        raise ValueError('Generated frame limit exceeded')
    _effective_sampling(events, generated, fps, limits, adaptive_config(board), references)
    # RIFE rounds the duration of the actual generated sequence, which can
    # exceed the requested duration by almost one generation interval.
    exact_output = Fraction(generated * output_fps, 1) / rate
    output_frames = round(exact_output)
    preview_frames = math.floor(exact_output + Fraction(1, 2))
    if preview_frames < 1 or max(output_frames, preview_frames) > limits.max_output_frames:
        raise ValueError('Output frame count outside resource limits')
    interpolation = _object(board.get('interpolation', {}), {'enabled', 'model', 'crf'},
                            'interpolation')
    enabled = interpolation.get('enabled', False)
    if type(enabled) is not bool or interpolation.get('model', 'rife-v4') != 'rife-v4':
        raise ValueError('Unsupported interpolation settings')
    _range(interpolation.get('crf', 17), 0, 51, 'interpolation.crf', integer=True)
    if enabled and output_frames < 1:
        raise ValueError('Output frame count outside resource limits')
    if enabled and (generated < 2 or output_fps <= fps):
        raise ValueError('Interpolation requires two frames and a higher output FPS')
    resolution = parse_resolution(board)
    source_width, source_height = validate_image(starter, board['start_image'], limits)
    if resolution is None:
        width, height = source_width // 16 * 16, source_height // 16 * 16
    else:
        width, height, _ = resolution
    if (min(width, height) < 16 or max(width, height) > limits.max_dimension
            or width * height > limits.max_pixels):
        raise ValueError('Effective resolution exceeds resource limits or is too small')
    # Check policy before allocating any storyboard-selected resize target.
    with fit_starter(io.BytesIO(starter), resolution) as fitted:
        if fitted.size != (width, height):
            raise ValueError('Unexpected effective starter dimensions')
    for name, data in references.items():
        validate_image(data, name, limits)
    count = output_frames if enabled else preview_frames
    return RenderPlan(width, height, fps, output_fps, generated, count,
                      count / output_fps, enabled)
