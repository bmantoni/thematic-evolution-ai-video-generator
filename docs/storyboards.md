# Portable storyboard sizing and timing

The JSON storyboard carries the requested image size. Keep the original starter alongside it so the same inputs can be used locally and in a private bundle. See the [README](../README.md) for local setup and rendering commands.

## Choose a size

Omit `resolution` to retain the existing behavior. The renderer converts the starter to RGB, rounds width and height down independently to multiples of 16 and uses a centered Lanczos fit. Slight cropping is possible. Existing boards, including the packaged Redux proof, need no resolution field. Its one-second duration at four generated frames per second still requests four recursive frames.

For explicit sizing, add a top-level object with positive integer `width` and `height` in pixels. Both must be divisible by 16. The original starter must have exactly the requested aspect ratio, including a local `--image` override. Explicit sizes are never rounded, stretched or cropped. A mismatch fails when the image is checked. A settings-only dry run cannot establish image compatibility.

| Original starter | Requested size | Result |
| --- | --- | --- |
| 1536 × 864 | 1024 × 576 | Lanczos downsampling |
| 1536 × 864 | 1536 × 864 | Native RGB pixels |
| 1536 × 864 | 1024 × 768 | Rejected aspect ratio |
| 1536 × 864 | 1024 × 575 | Rejected alignment |
| 1024 × 576 | 1536 × 864 | Requires explicit upscaling permission |

To allow enlargement, use `"resolution": {"width": 1536, "height": 864, "allow_upscale": true}`. The optional boolean defaults to `false`. The renderer warns because Lanczos enlargement cannot restore missing detail and may soften fine texture. Prefer a native starter for a detail comparison.

The effective size applies to every recursive generation. Resume with the same inputs and requested size. A checkpoint with incompatible sizing must be rejected. Start a separate job when changing resolution. Older engine releases may lack this feature, so select a compatible engine before relying on the field.

## Prepare a matched pair

This minimal `board.json` follows the offline private-input fixture. Supply the two image files described in [private render preparation](rendering.md). For a creative render, retain the actual timeline, prompts, seed choices and generation settings in both variants.

```json
{
  "start_image": "starter.png",
  "resolution": {"width": 1024, "height": 576},
  "duration": 30,
  "generation_fps": 4,
  "output_fps": 24,
  "interpolation": {"enabled": true, "model": "rife-v4", "crf": 17},
  "timeline": [
    {"seconds": 0, "reference_image": "refs/one.png"}
  ]
}
```

For the second board change only `resolution` to `{"width": 1536, "height": 864}`. Use the same native 1536 × 864 starter bytes and identical reference bytes. Each board needs its own digest and manifest. Do not resize the source file between runs.

## Count frames before budgeting

`generation_fps` controls recursive work. `output_fps` controls playback sampling. After resolving storyboard timing, private preflight rounds duration times generation FPS up to a whole generated frame. Interpolation uses the duration of that generated sequence, which can exceed the requested duration by less than one generation interval. Its frame count is the nearest integer to generated frames times output FPS divided by generation FPS, with ties to even. Preflight also checks the preview count with half-frame ties rounded up.

The example requests 30 × 4 = 120 generated frames and 120 × 24 ÷ 4 = 720 finished frames. At 24 FPS the result lasts exactly 30 seconds. Interpolation adds playback frames without adding recursive generations. Enabling it requires at least two generated frames and an output rate higher than the generation rate. Private validation accepts `rife-v4` and integer CRF values from 0 through 51. The offline tests simulate interpolation. Actual interpolation requires the corresponding runtime and model.

For boards using musical timing, keep the existing version 2 timing conventions. Specify exactly one of `duration` and `duration_bars`. Check the resolved counts against the [private resource limits](rendering.md#private-preflight-limits) even when the requested duration appears short.
