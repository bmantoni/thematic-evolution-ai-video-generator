# Choose a storyboard resolution and frame rate

The JSON storyboard carries the requested image size. Keep the original starter alongside it so the same inputs can be used locally and in a private bundle. See the [README](../README.md) for local setup and rendering commands.

## Choose a size

For the sharpest starting image, use a starter at your intended resolution or larger. Set `resolution` in your storyboard to the width and height in pixels. Match the shape of your starter. Use multiples of 16 for both dimensions or explicitly set 1920 × 1080 with the development engine. If you omit `resolution`, the renderer rounds the starter dimensions down to multiples of 16 and may crop the edges slightly.

| Original starter | Requested size | Result |
| --- | --- | --- |
| 1920 × 1080 | 1920 × 1080 | Native Full HD with the development engine |
| 1536 × 864 | 1024 × 576 | Lanczos downsampling |
| 1536 × 864 | 1536 × 864 | Native RGB pixels |
| 1536 × 864 | 1024 × 768 | Rejected aspect ratio |
| 1536 × 864 | 1024 × 575 | Rejected alignment |
| 1024 × 576 | 1536 × 864 | Requires explicit upscaling permission |

To allow enlargement, use `"resolution": {"width": 1536, "height": 864, "allow_upscale": true}`. The optional boolean defaults to `false`. The renderer warns because Lanczos enlargement cannot restore missing detail and may soften fine texture. Prefer a native starter for a detail comparison.

Keep the same images and resolution when resuming. To change the resolution, start a new job.

## Try a 30-second storyboard

Copy the JSON below into a file named `board.json`. It uses a 16:9 starter named `starter.png` and a reference named `refs/one.png`. See [how to arrange and check the files](rendering.md).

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

To compare two sizes, make a second copy of the folder and change only `resolution` to `{"width": 1536, "height": 864}` in the second storyboard. Start both with the same original 1536 × 864 image and the same reference. Create a separate manifest for each folder after editing.

## Choose a frame rate

`generation_fps` determines how many new images the engine generates each second. `output_fps` sets the playback rate when interpolation is enabled. The example generates four images per second and fills in the motion between them for playback at 24 FPS.

At those rates, 30 seconds reaches the current [bundle limits](rendering-internals.md#private-preflight-limits) of 120 generated images and 720 video frames. For a longer storyboard, reduce the frame rates or split the sequence. If you time the storyboard to music, use `duration_bars` instead of `duration`.
