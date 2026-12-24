"""Client-side estimates and progress for one recursive render."""
from collections import deque
import math
import re
import time

from storyboard_timing import generation_due, hold_frames, split_storyboard
from tools.private_render import resources


# USD/second, https://modal.com/pricing, checked 2026-12-22.
# Modal charges at least the requested CPU and RAM and can bill burst usage.
def compute_cost(seconds):
    profile = resources(rehearsal=False)
    if profile['gpu'] != 'L40S':
        return 'price unavailable'
    low, high = [
        seconds * (0.000553 + cores * 0.0000131 + mib / 1024 * 0.00000222)
        for cores, mib in zip(profile['cpu'], profile['memory'])
    ]
    # Round the interval outwards to cents, including for small previews.
    return f'${math.floor(low * 100) / 100:.2f}–${math.ceil(high * 100) / 100:.2f}'


def clock(seconds):
    minutes, seconds = divmod(round(seconds), 60)
    return f'{minutes:02}:{seconds:02}'


def camera_frames(board, count):
    if not any('hold' in e for e in board.get('timeline', [])):
        return {}
    return hold_frames(split_storyboard(board)[1], count, float(board.get('generation_fps', 4)))


def sampling_steps(plan, board, *, start=0):
    # The packaged FLUX workflow uses 20 steps until a timeline override.
    steps = 20
    total = 0
    timeline = split_storyboard(board)[1]
    held = hold_frames(timeline, plan.generated_frames, plan.generation_fps)
    events = iter(sorted(timeline, key=lambda e: e['seconds']))
    event = next(events, None)
    for frame in range(plan.generated_frames):
        while event and generation_due(event['seconds'], frame, plan.generation_fps):
            steps = event.get('steps', steps)
            event = next(events, None)
        if frame >= start and frame not in held:
            total += steps
    return total


def preview(plan, limit, board, *, start=0):
    # See the native and matched 20-step runs in docs/development-journal.md.
    # Allow for startup, the slower first frame and packaging separately.
    interval = 16.2 * plan.width * plan.height / (1536 * 864)
    expected = 60 + sampling_steps(plan, board, start=start) / 20 * interval
    label = 'New ending' if start else 'Full render'
    print(f'Estimated L40S runtime {clock(expected)} (min:sec). '
          f'{label} estimate {compute_cost(expected)}.')
    if limit:
        print(f'Maximum Modal runtime {limit}s. At that limit: {compute_cost(limit)} compute. No automatic retries.')
        if expected > limit:
            print('Warning: the render may stop before all frames finish.')
    print('Compute includes L40S, CPU and RAM. Estimates exclude storage, transfer, discounts and local work.')


def lines(chunks):
    """Modal stdout can split a line or deliver several in one chunk."""
    pending = ''
    for chunk in chunks:
        *complete, pending = (pending + chunk).split('\n')
        for line in complete:
            yield line.rstrip('\r')
    if pending:
        yield pending


class Progress:
    def __init__(self, total, limit=None, *, held=()):
        self.total = total
        self.held = set(held)
        self.last = -1
        self.limit = limit
        self.started = time.monotonic()
        self.samples = deque(maxlen=6)

    def monitor(self, chunks):
        for line in lines(chunks):
            if self.limit:
                match = re.fullmatch(r'Started frame (\d+)/(\d+) at (\d+(?:\.\d+)?)s', line)
            else:
                match = re.match(r'Frame (\d+)/(\d+):', line)
            if match and int(match[2]) == self.total:
                stamp = float(match[3]) if self.limit else time.monotonic() - self.started
                self.frame_started(int(match[1]), stamp)
            elif line not in ('Generation complete.', ''):
                print(line, flush=True)

    def frame_started(self, frame, stamp):
        # Starting frame N confirms only its predecessors. Skip the cold first
        # interval when estimating steady throughput, even if logs arrive late.
        done = frame - 1
        if not self.last < done < self.total:
            return
        self.last = done
        elapsed = time.monotonic() - self.started
        if done in self.held:
            # A camera-only interval cannot predict the next FLUX call.
            self.samples.clear()
            print(f'Camera hold {done}/{self.total} complete | elapsed {clock(elapsed)}', flush=True)
            return
        if done:
            self.samples.append((done, stamp))
        message = f'Generating {done}/{self.total} ({done * 100 // self.total}%) | elapsed {clock(elapsed)}'
        if len(self.samples) < 2 or stamp <= self.samples[0][1]:
            message += ' | measuring frame time'
        else:
            first, start = self.samples[0]
            interval = (stamp - start) / (done - first)
            remaining = interval * (self.total - done - sum(f >= done for f in self.held))
            message += f' | ~{clock(remaining)} left | {interval:.1f}s/frame'
            if self.limit:
                projected = elapsed + remaining
                message += f' | ~{compute_cost(projected)} total compute'
                if projected > self.limit:
                    message += ' | may exceed runtime limit'
        print(message, flush=True)

    def complete(self):
        elapsed = time.monotonic() - self.started
        message = f'Generated {self.total}/{self.total} (100%) | elapsed {clock(elapsed)}'
        if self.limit:
            message += f' | estimated compute {compute_cost(elapsed)}'
        print(message, flush=True)
