"""Shared compute estimate using the resource profile of the selected worker."""
import math


# USD/second, https://modal.com/pricing, checked 2026-12-22.
# Modal charges at least the requested CPU and RAM and can bill burst usage.
def compute_cost(seconds, profile):
    if profile['gpu'] != 'L40S':
        return 'price unavailable'
    low, high = [
        seconds * (0.000553 + cores * 0.0000131 + mib / 1024 * 0.00000222)
        for cores, mib in zip(profile['cpu'], profile['memory'])
    ]
    # Round the interval outwards to cents, including for small previews.
    return f'${math.floor(low * 100) / 100:.2f}–${math.ceil(high * 100) / 100:.2f}'
