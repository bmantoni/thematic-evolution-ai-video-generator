"""Trusted resource policy for private renders, independent of storyboard data."""
from dataclasses import dataclass, fields


@dataclass(frozen=True)
class RenderLimits:
    max_pixels: int = 2_073_600
    max_generated_frames: int = 240
    max_output_frames: int = 1440
    max_dimension: int = 4096
    max_source_pixels: int = 16_777_216
    max_source_dimension: int = 8192
    max_image_bytes: int = 16 * 1024 * 1024
    max_bundle_bytes: int = 64 * 1024 * 1024
    max_manifest_bytes: int = 32 * 1024
    max_storyboard_bytes: int = 256 * 1024
    max_references: int = 16
    max_timeline_entries: int = 512
    max_prompt_bytes: int = 4096
    max_steps: int = 50
    max_schedule_steps: int = 1000
    max_generation_fps: int = 30
    max_output_fps: int = 60
    max_duration_seconds: int = 120
    max_json_depth: int = 16
    max_json_nodes: int = 8192

    def __post_init__(self):
        for field in fields(self):
            value = getattr(self, field.name)
            if type(value) is not int or value <= 0:
                raise ValueError(f'{field.name} must be a positive integer')


DEFAULT_LIMITS = RenderLimits()


@dataclass(frozen=True)
class RenderBudget:
    """Approved simulated job limits. All phases share one compute rate."""
    startup_seconds: int
    render_seconds: int
    total_seconds: int
    max_cost_micros: int
    rate_micros_per_second: int
    checkpoint_seconds: int = 1

    def __post_init__(self):
        for field in fields(self):
            value = getattr(self, field.name)
            if type(value) is not int or value <= 0:
                raise ValueError(f'{field.name} must be a positive integer')
        if self.sandbox_seconds <= self.checkpoint_seconds:
            raise ValueError('Insufficient allowance for work and checkpoint preservation')

    @property
    def sandbox_seconds(self):
        return min(self.total_seconds, self.max_cost_micros // self.rate_micros_per_second)
