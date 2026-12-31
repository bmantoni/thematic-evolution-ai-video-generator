# Plan an experimental hybrid sequence

Start with one image, a sequence of destinations and an action worth watching after each arrival. The private *Porcelain Passage* study uses an approved opening, explores the inside of a bloom, emerges into a cavern and travels toward the horizon. This experiment targets a 32-second piece. The general planner has no subject-specific rules.

## Author the timing

In this experiment each time marks **arrival**. The preceding four seconds carry the transformation. Leave additional time between arrivals for motion inside the scene. A cue at zero supplies the opening description. Use seconds, or supply a musical clock and one-based bars. The lab currently accepts four-second boundaries at 24 fps. Off-grid cues produce an error so a musical landmark never silently moves.

Save an experimental board like this as `board.json`.

```json
{
  "duration": 16,
  "timeline": [
    {"seconds": 0, "scene": "A blue shell on wet sand."},
    {
      "seconds": 4,
      "scene": "A vaulted interior lined with pearl.",
      "transition_prompt": "Move into the curling seam as the shell unfolds.",
      "elaboration_prompt": "Light ripples over the ribs."
    },
    {
      "seconds": 12,
      "scene": "A sunlit coast seen from a cave.",
      "transition_prompt": "The opening widens to reveal the horizon.",
      "elaboration_prompt": "Gentle waves draw the sand back."
    }
  ]
}
```

From the repository root in the development environment, run the following command with an unused output path.

```bash
python -m tools.hybrid_storyboard board.json plan.json
```

Read the plan to check the action and timing. Each shot covers its start frame up to, but excluding, its end frame. A single elaboration prompt can also be a list of successive actions. The last one repeats if needed.

## Turn the plan into a render study

The planner runs locally without model calls. The lab adapter supplies a separate mapping of shot boundary frames to selected image paths, optional ordered intermediate images and existing take folders. A destination is required for each transformation. The [offline selection study](keyframe-planning.md) can help choose candidate images. Artist-selected anchors remain authoritative.

The LTX package builder takes the tested external ComfyUI graphs and prepares a private folder for each new shot. It uses the same guides in both passes, reflecting eight rows at the top and bottom of native 1792 × 1008 images. A shot without an end guide can continue from its decoded endpoint. Keep all 97 generated frames for inspection and play only the first 96 to avoid overlapping boundaries.

This is a research interface. The normal render CLI and deployment do not consume these experimental plans. The private runner, graph templates, model weights and generated media stay outside the repository.

## Compare camera timing offline

Use these research tools on a **silent, constant-frame-rate** render. Pick the passages where you want to redistribute motion. Each passage keeps both endpoints, and the rest of the film keeps its timing. Any musical cue inside a passage may move. Split the passage at a cue that has to stay fixed.

Run these commands from the repository root with Python, NumPy, OpenCV, Pillow and FFmpeg on the path. Supply the path to a local rife-ncnn-vulkan executable with the rife-v4.6 model directory beside it. Use a fresh output directory on a drive with room for temporary PNG frames.

```bash
python -m tools.motion_study film.mp4 study --window 10.5 16 --window 23 28 --rife /path/to/rife-ncnn-vulkan
python -m tools.motion_comparison film.mp4 study
```

Open `study/compare.mp4` to see both cuts with a moving playhead or `study/eased.mp4` for the full-size result. Omit `--rife` from the first command for an analysis-only `plan.json`. Rendering uses local interpolation, and the comparison reads a new measurement of the encoded result.

The chart shows motion away from the center in source pixels per frame. Dots flag frames where fewer than 35% of sampled points could be tracked reliably in both directions. A moving subject or changing geometry can look like camera motion. Use this on continuous zooms and inspect the footage at normal speed.

The planner redistributes time according to the distance traveled along a smoothed motion curve. Raising `--softness` above its default 0.68 seconds spreads changes over more time. Slowing down a reveal can also make blur or a disappearing foreground more obvious. Use new guide images when the artwork itself needs to change.
