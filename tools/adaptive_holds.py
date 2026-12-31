"""Choose anchors as frames arrive and guide generation or camera-only holds."""
import math

import cv2
import numpy as np

from checkpoint_store import write_json
from storyboard_timing import number
from tools.scene_selection import Search, analysis_image, measure, windows


def schedule(events, plan, fps):
    """Bind each search to the checkpointed plan. No decision needs a future image."""
    requests = []
    durations = []
    prompts = []
    for event in events:
        if 'adaptive_hold' not in event:
            continue
        spec = event['adaptive_hold']
        if not isinstance(spec, dict) or set(spec) - {'elaboration_prompt'} != {'search_seconds', 'hold_seconds'}:
            raise ValueError('adaptive_hold needs search_seconds and hold_seconds')
        prompt = spec.get('elaboration_prompt')
        if 'elaboration_prompt' in spec and (not isinstance(prompt, str) or not prompt.strip()):
            raise ValueError('elaboration_prompt must be nonempty text')
        prompts.append(prompt)
        length = number(spec['search_seconds'], 'search_seconds')
        duration = number(spec['hold_seconds'], 'hold_seconds')
        if not 0 < duration <= length:
            raise ValueError('A positive adaptive hold must fit its search window')
        requests.append((number(event['seconds'], 'adaptive hold start'), length))
        durations.append(duration)

    for window, duration, prompt in zip(windows(requests, plan, fps), durations, prompts):
        first, end = window['first'], window['end']
        count = math.ceil((duration - 1e-9) * fps)
        # The first frame sets the change baseline. A later candidate and
        # at least one camera-only frame must still fit.
        if count < 2 or end - first < 3:
            raise ValueError('Allow at least three search frames and two hold frames')
        plan[first]['adaptive_hold'] = dict(algorithm='first-ready-v1', end=end, frames=count)
        if prompt is not None:
            plan[first]['adaptive_hold'].update(elaboration_prompt=prompt, evolution='settle-v1')


def evolution(plan, anchor, stop, prompt, *, fps=None):
    """Settle, elaborate, then restore the next cue's strength at release."""
    # Normalized time, denoise, feedback blend and camera-aligned anchor weight.
    # The two interior knots are experimental targets, never new user settings.
    initial = plan[anchor]
    release = plan[min(stop, len(plan) - 1)]
    knots = [(0, initial['denoise'], initial['feedback_blend'], 0),
             (.30, .33, .30, .48),
             (.66, .43, .49, .30),
             (1, release['denoise'], release['feedback_blend'], 0)]
    for i in range(anchor + 1, stop):
        t = (i - anchor) / (stop - anchor)
        if fps and stop - anchor > 2 * fps:
            # Keep the approved entry/release lengths. Stretch only the gentle
            # middle of a longer scene rather than slowing the whole curve.
            age, left = (i-anchor)/fps, (stop-i)/fps
            if age <= .6:
                t = age / 2
            elif left <= .68:
                t = 1 - left / 2
            else:
                t = .30 + .36 * (age - .6) / ((stop-anchor)/fps - 1.28)
        j = 0 if t <= .30 else 1 if t <= .66 else 2
        a, b = knots[j:j+2]
        u = (t - a[0]) / (b[0] - a[0])
        weight = u*u*(3 - 2*u)
        denoise, blend, strength = (round(x + weight * (y - x), 6)
                                     for x, y in zip(a[1:], b[1:]))
        cue = plan[i]
        # Respect quieter boards. During release, ease toward the upcoming
        # denoise and blend only. Its prompt, seed and camera stay on their ticks.
        cap = release if j == 2 else cue
        yield dict(frame=i, anchor=anchor, phase=('settle', 'elaborate', 'release')[j],
                   denoise=min(denoise, max(cue['denoise'], cap['denoise'])),
                   feedback_blend=min(blend, max(cue['feedback_blend'], cap['feedback_blend'])),
                   anchor_weight=strength, prompt=prompt if j < 2 else cue['prompt'])


class AdaptiveHolds:
    """Observe verified PNGs once in order, including any prefix recovered on resume."""
    def __init__(self, plan, held, checkpoint, start, fps, *, clip=None, grid_from=0):
        self.grid_from = grid_from
        self.fps = fps
        self.clip = clip
        self.plan = plan
        self.held = held
        self.checkpoint = checkpoint
        self.search = None
        self.decisions = []
        self.evolving = {}
        self.camera = None
        self.log = checkpoint.root / 'adaptive-holds.json'
        for i in range(start):
            self.observe(i, restoring=True)
        if start:
            write_json(self.log, self.decisions)

    def cue(self, i):
        """Return sampler overrides without mutating the checkpointed plan."""
        if i not in self.evolving:
            return self.plan[i]
        return dict(self.plan[i], **self.evolving[i])

    def reinforce(self, i, transformed):
        """Mix the moving anchor into recursive feedback before sending it to FLUX."""
        from checkpoint_store import read_png
        from precision_feedback import HeldCamera, feedback_mix
        spec = self.evolving[i]
        anchor = spec['anchor']
        # Rebuild the camera path once on resume. A long scene then costs
        # one camera step per frame, always resampling the original anchor.
        if self.camera is None or self.camera_anchor != anchor or self.camera_index != i - 1:
            self.camera = HeldCamera(read_png(self.checkpoint.frame(anchor), self.checkpoint.size))
            self.camera_anchor = self.camera_index = anchor
        for j in range(self.camera_index + 1, i + 1):
            self.camera.advance(self.plan[j])
        self.camera_index = i
        return feedback_mix(transformed, self.camera.frame(), spec['anchor_weight'])

    def gray(self, i):
        # Match the offline measurements, including libpng's grayscale rounding.
        data = np.frombuffer(self.checkpoint.frame(i).read_bytes(), np.uint8)
        gray = cv2.imdecode(data, cv2.IMREAD_GRAYSCALE).astype(np.float32)
        # The entire search, including its pre-transition reference, shares a grid.
        # Manual holds and earlier checkpoints retain their native measurements.
        if (self.spec.get('evolution') == 'scene-v1' and self.grid_from is not None
                and self.first >= self.grid_from):
            return analysis_image(gray)
        return gray

    def observe(self, i, restoring=False):
        cue = self.plan[i]
        if 'adaptive_hold' in cue:
            self.first = i
            self.spec = cue['adaptive_hold']
            self.rows = []
            if self.spec.get('opening'):
                self.resolve(i, i, restoring)
                return
            self.readiness = None
            if self.spec.get('readiness'):
                from tools.scene_readiness import CLIP, Readiness
                semantic = self.spec['readiness'] == CLIP
                if semantic and self.clip is None:
                    raise ValueError('This scene requires the local CLIP matcher')
                self.readiness = Readiness(self.spec, i, self.fps, self.checkpoint.frame,
                                           self.clip if semantic else None)
            self.previous = self.gray(i - 1)
            self.search = Search(self.previous)
        if self.search is None:
            return
        image = self.gray(i)
        metrics = measure(image, self.previous, cue)
        # Measure the whole change, but never let settling replace a scheduled
        # destination prompt while its transition prompt is still on screen.
        bridging = i < self.spec.get('destination_frame', 0)
        evidence = self.readiness.check(i) if self.readiness else {}
        row = self.search.observe(dict(cue, frame=i, seconds=i/self.fps, bridging=bridging,
                                       waiting=evidence.get('waiting'), **metrics), image)
        if self.readiness:
            row['readiness'] = evidence
        self.rows.append(row)
        self.previous = image
        if not row['chosen'] and i + 1 < self.spec.get('search_end', self.spec['end']):
            return
        self.resolve(i, self.search.choice, restoring)

    def resolve(self, i, choice, restoring):
        end = self.spec['end']
        stop = min(i + self.spec['frames'], end) if choice is not None else i + 1
        skipped = stop - i - 1
        decision = dict(first=self.first, end=end, choice=choice,
                        skipped=skipped, rows=self.rows)
        if skipped and 'elaboration_prompt' in self.spec:
            prompt = self.spec['elaboration_prompt'] or self.plan[i]['prompt']
            rate = self.fps if self.spec['evolution'] == 'scene-v1' else None
            steps = list(evolution(self.plan, i, stop, prompt, fps=rate))
            self.evolving.update((step['frame'], step) for step in steps)
            decision.update(skipped=0, evolution=steps)
            print(f'Generative stabilization on source #{i} through #{stop-1}, release at #{stop}',
                  flush=True)
        elif skipped:
            self.held.update(dict.fromkeys(range(i + 1, stop), i))
            print(f'Adaptive hold on source #{i} through #{stop-1}, release at #{stop}', flush=True)
        else:
            print(f'No adaptive hold in source frames {self.first}-{end-1}', flush=True)
        self.decisions.append(decision)
        self.previous = self.search = None
        if not restoring:
            write_json(self.log, self.decisions)
