# Choose storyboard resolution, timing and holds

For help turning a creative brief into scenes, [author a storyboard with an agent](storyboard-authoring.md). The guide includes an [eight-bar example](examples/wolf-valley-forest.json) and a revision workflow.

The JSON storyboard carries the requested image size. Keep the original starter alongside it so the same inputs can be used locally and in a private bundle. See the [README](../README.md) for local setup and rendering commands.

## Describe a scene and let it evolve

Open the [three-scene wolf storyboard](../samples/storyboard_wolf.json). The [sample guide](../samples/README.md#try-the-wolf) puts the included starter, fractal reference and JSON into one bundle. The board describes a wolf, a cobalt spiral and a crystal cavern. [Enable local destination checks](#check-whether-the-destination-arrived) to help avoid settling on the wolf before the spiral appears. Prefer to set the individual events? Try the [manual wolf timeline](examples/wolf-valley-forest.json) instead.

```json
{
  "seconds": 10,
  "transition_prompt": "The spiral stretches into fluted turquoise arches.",
  "scene": "From inside the cavern, look through one arch. Quartz cliffs frame a pink river winding from the foreground to two distant suns.",
  "elaboration_prompt": "Keep the fluted stone arches and both suns. Ripples carry small amber reflections down the river."
}
```

Use one entry like this per scene in `timeline`. The time marks the **start of the transformation**. In a musical storyboard you can use `bar` and `beat` instead of `seconds`. For an arrival on a particular beat, allow a lead-in. The precise arrival depends on the images.

- **Establish.** A scene at zero starts gently and uses the first generated frame as its anchor.
- **Transform.** Each later scene gives FLUX room to form a new composition. The engine watches up to four seconds for a distinct layout with retained detail and slowing change. If nothing qualifies, generation continues with the scene prompt.
- **Settle and elaborate.** The selected frame helps guide each new image as the camera moves. Describe one thing to keep and one thing to change in the optional `elaboration_prompt`. Omit it to keep using your scene description. Longer scenes give this part more time.
- **Release.** The anchor gradually lets go. Change builds toward the next cue, whose words start at the time you chose.

With your local environment active, keep the `bundle` variable from the sample guide or set it to your own folder. Check the timing. The second command asks before starting generation.

```bash
./visualizer render --local --bundle "$bundle" --check
./visualizer render --local --bundle "$bundle"
```

The example makes 64 FLUX calls in 16 seconds at 4 source FPS. Selection and prompt reuse add no calls. No frames are skipped unless you explicitly ask for a camera-only hold. Check `generation/adaptive-holds.json` in the job folder for choices and phase settings. Resume reconstructs the choices from saved source images.

### Guide a transformation

Write `scene` as a description of the **destination**. If you want the camera to end up inside a spiral, describe a spiral filling the view. Put the eye that leads us there in an optional `transition_prompt`. Use `elaboration_prompt` for motion once the new composition settles.

```json
{
  "bar": 5,
  "transition_prompt": "An amber iris widens. Sapphire filaments curl around its rim.",
  "scene": "A spiral of cobalt glass fills the view, with tiny amber rosettes inside each curl.",
  "elaboration_prompt": "Keep the branching spiral. Teal light runs along its silver edges.",
  "reference_image": "refs/spiral.jpg"
}
```

This cue fits a musical storyboard. For a seconds-based board, replace `"bar": 5` with your start time, such as `"seconds": 5`. Place your reference in the bundle at the path shown, or remove the `reference_image` line and the preceding comma to use words alone.

For a typical four-second scene at four source frames per second, the engine does the following.

| Time from cue | What happens |
| --- | --- |
| Start | The transition prompt starts if supplied. Otherwise the destination starts immediately. The camera begins to push in. |
| 1.5 seconds | The destination fills the prompt. The camera, denoise, blend and optional Redux strength reach their peak. |
| As the image settles | The engine can choose an anchor and begin elaboration. The transition wording cannot win the anchor before the destination gets a turn. |
| 3.5 seconds | The automatic reference clears and the camera returns to its usual speed. |

Shorter cues compress the sequence. With fewer than three source frames, the destination takes priority over the transition prompt. The selector checks change and detail and can also compare the subject with the destination prompt. Review a short take before committing to a long render.

**Keeping precise control**

- Set `denoise` or `feedback_blend` on a scene to replace that part of its automatic ramp. Later edits take over from their own cue. Stabilization still eases the sampler once an anchor is chosen.
- Set a camera control such as `zoom` on the opening or transition for your own camera path. Use `"zoom": 1` for a stationary view. The automatic move adds no rotation.
- On later scenes, a `reference_image` alone fades in and out. Set `reference_strength` explicitly to manage strength and duration yourself. Then use `"reference_image": null` to clear it. Authored strength persists. A reference on the opening or a regular `prompt` still uses the existing manual controls.
- Use a separate cue for an exact hold. A hold on the scene itself takes precedence over automatic transition settings. Keep using hand-timed `prompt` entries when every step needs to land on a specific beat.

### Check whether the destination arrived

For a big change like wolf to spiral, use **CPU CLIP**. A [compatible Modal release](modal.md#automatic-scenes-on-modal) includes it. For local ComfyUI you can install it separately. It compares new source images with the outgoing and destination descriptions. No storyboard changes are needed.

**One-time setup on Linux or WSL.** From the checkout, use a separate Python 3.12 environment. The last command downloads about 156 MB of model files from [the pinned CLIP export](https://huggingface.co/Xenova/clip-vit-base-patch32/tree/6b7c523703ae26e39be4b03774966f8571c7f523) and verifies them.

```bash
python3 -m venv "$HOME/.venvs/visualizer-scenes"
source "$HOME/.venvs/visualizer-scenes/bin/activate"
python -m pip install -r requirements-linux.txt -r requirements-scenes.txt
python -m tools.scene_readiness install
```

**On subsequent runs**, activate that environment and use the usual local commands. Replace the folder with your own.

```bash
source "$HOME/.venvs/visualizer-scenes/bin/activate"
./visualizer render --local --bundle "$HOME/Videos/my-bundle" --check
```

Look for **Local CPU CLIP available**. Rendering reads the installed files locally. It never downloads a model or sends the images to a recognition service. The matcher adds CPU work and no FLUX calls. Native Windows can use the same installer inside a virtual environment with the Windows renderer dependencies and `requirements-scenes.txt` installed. Use that Python for `chain_flux.py`.

**How to interpret a choice**

- The opening keeps its first generated frame. Later scenes get at least 0.75 seconds to develop. The connecting prompt cannot earn an anchor.
- With CLIP available, two consecutive source frames must favor the destination over the outgoing description and improve on the view before the cue. Name the new subject early in `scene`. Put the outgoing subject in `transition_prompt` if you want a connecting image.
- New local scene renders measure visual detail and motion on a grayscale copy up to 1024 pixels on its longest side. This keeps the detector's sense of scale consistent across Low, Medium and High. Your render and the images supplied to CLIP retain their original resolution. The released v1.4.0 engine measures the full image. [Compare choices on a saved render](frame-analysis.md#compare-scene-detection-at-two-scales).
- Texture, composition change and slowing movement still matter. If no frame qualifies within the search, generation continues without anchoring. The next cue stays on time.
- Without the model, or when both descriptions are identical, only timing and visual checks apply. They can still accept a detailed wolf during a spiral cue. Ordinary prompt timelines and explicit holds keep their existing behavior.

The matcher estimates subject similarity. It cannot verify the exact number of suns, natural motion or artistic quality. Preview the take. For a closer look, open `generation/adaptive-holds.json` in the job folder (`adaptive-holds.json` for direct Python runs). Each evaluated row records the reason. When CLIP is active, `readiness` includes the two scores, the gain since the cue and the consecutive match count. Higher similarity indicates a closer match. These scores are not probabilities.

### Palette and brightness

New `scene` cues gently pull each frame toward the colors and brightness of the starter image. The opening uses stronger correction. Later scenes allow the palette to shift. No extra prompts, reference files or generation steps are needed.

| Cue | Color coherence | Luminance coherence |
| --- | ---: | ---: |
| Scene at time zero | 0.58 | 0.16 |
| Scene after time zero | 0.32 | 0.12 |

To change one channel, set just that value on a cue. For example, add `"luminance_coherence": 0` to let a sunset darken freely while retaining palette correction. An explicit value, including zero, carries forward across scenes until you change it. Use `"color_reference": "current"` to follow the preceding frame's palette and brightness instead of the starter. [See the color controls](../README.md#palette-control-and-consolidation).

Plain `prompt` timelines keep their existing settings. Adding only `elaboration_prompt` or enabling `scene_stabilization` leaves them intact. Use a fresh output directory to try the new defaults. Resuming an existing render preserves the original settings.

### Working with existing storyboards

- Keep ordinary `prompt` timelines for their current behavior. Use either `scene` or `prompt` on a cue. You can still set camera movement, seed mode, references and transition strength. An explicit [hold](#hold-a-scene-while-the-camera-moves) takes priority.
- To keep a hand-tuned transition, add `elaboration_prompt` directly to its `prompt`, `reference_image` or `denoise` cue. This keeps the authored sampling settings as the starting point and uses the original short stabilization, up to two seconds from selection. Prompt refinements during an active Redux reference can guide the same transformation.
- To try detection across a conventional board, add `"scene_stabilization": true` at the top. After the opening it watches for prompt changes outside active Redux guidance, a new reference or a sharp denoise increase. Named scenes always use automatic stabilization. A very short gap may leave room only for the transition.
- For precise search and hold lengths use the [manual controls](#let-the-renderer-choose-when-to-hold) in `chain_flux.py`. Only the nested `adaptive_hold` form switches to camera-only motion when its elaboration prompt is omitted.

Use local ComfyUI or [check the selected Modal release](modal.md#automatic-scenes-on-modal). For a separate manifest check, pass `--local` to `./visualizer check`. On native Windows, run `./tools/check-bundle.ps1 -Build` in PowerShell from the checkout root to refresh the Docker validator before checking a scene board. The v1.3.0 engine and `--dev` do not accept scene fields.

## Choose a size

Generate a **16:9** starter at the largest size you expect to render. All three sizes below have a width and height divisible by 16, so they need no padding or cropping. Enter the dimensions in your image generator and use the matching `resolution` field in `board.json`.

| Size | Generate at (width × height) | Best for | Storyboard field |
| --- | --- | --- | --- |
| Low | 1024 × 576 | Short motion and transition tests | `"resolution": {"width": 1024, "height": 576}` |
| Medium | 1536 × 864 | Everyday renders | `"resolution": {"width": 1536, "height": 864}` |
| High | 1792 × 1008 | Detailed renders close to 1080p | `"resolution": {"width": 1792, "height": 1008}` |

**If you only generate one starter, choose High.** Reuse that image for a Low preview by changing only the storyboard dimensions. The renderer downsamples the same composition. Generating a new image at a different size can change the composition even with the same seed.

High is the largest aligned 16:9 size below Full HD. For High output, use v1.4.0 locally or on Modal. The v1.3.0 release accepts a High starter when rendering at Low or Medium.

**Need exactly 1920 × 1080?** Generate at that size and explicitly request it in the storyboard with v1.4.0. The renderer temporarily mirrors four rows above and below the frame for FLUX. If you omit `resolution`, the legacy sizing rule rounds the height down to 1072 and can crop the image.

### How the renderer fits a starter

| Original starter | Requested size | Result |
| --- | --- | --- |
| 1920 × 1080 | 1920 × 1080 | Native Full HD with v1.4.0 |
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

## Hold a scene while the camera moves

Add `hold` to the timeline cue that should establish the shot. This example starts with the starter image, moves slowly into it for two seconds, then asks FLUX to elaborate on that composition. Copy the timeline into a storyboard at least six seconds long.

```json
{
  "timeline": [
    {
      "seconds": 0,
      "hold": {"anchor": "starter", "seconds": 2},
      "zoom": 1.004,
      "feedback_blend": 0.48,
      "seed_mode": "random"
    },
    {
      "seconds": 2,
      "prompt": "Fine gold veins spread across the weathered stone pillars.",
      "denoise": 0.4
    }
  ]
}
```

**Hold a frame generated during the shot.** Add this entry at the time you want to capture. With four source frames per second, frame 50 starts at 12.5 seconds.

```json
{"seconds": 12.5, "hold": {"anchor": "generated", "seconds": 2}}
```

FLUX generates frame 50 normally. The camera moves over that saved frame for frames 51–57. At 14.5 seconds, frame 58 uses the last held view as its input and applies the next camera step. Put a new prompt or denoise cue at 14.5 seconds if you want to direct the release. An anchor in a new render uses that render's own frame. To reuse a favorite image from a previous job exactly, use its source PNG as the starter.

| At 4 source FPS | Anchor | FLUX calls skipped in two seconds |
| --- | --- | ---: |
| `"starter"` at zero | The fitted starter appears immediately | 8 |
| `"generated"` (default) | The frame made at the cue | 7 |

For a still hold, set `zoom` to 1 and `rotation`, `pan_x` and `pan_y` to 0. Camera settings persist. If easing is active, allow a moving camera time to settle. Each view samples the anchor directly, so one held frame never softens the next.

- Hold duration includes the anchor. The cue starts on the first source frame at or after its timestamp. Duration rounds up to whole source frames. Holds must fit the shot, cannot overlap and must skip at least one generation. Unified storyboards may place the cue on a bar and beat.
- The timeline continues through a hold. Prompt changes, seed progression and adaptive denoise timing keep their original schedule. Camera-only frames skip FLUX, pre-FLUX effects, blending and color correction. Interpolation and post effects still run. Use a denoise cue at release to start a new envelope there.
- Use v1.4.0 locally or on Modal. The bundle limits still count all source frames, including held ones. Resolve changes to the hold in a new render directory.

## Let the renderer choose when to hold

**Local experiment with `chain_flux.py`.** Use this when a transformation could land a little earlier or later on each take. If you already know the frame or need an exact beat, use an [explicit hold](#hold-a-scene-while-the-camera-moves). The bundled `visualizer` commands and Modal releases do not yet support `adaptive_hold`.

In a storyboard at least 12 seconds long, add this entry to the timeline or merge its settings into the existing 8-second cue.

```json
{
  "seconds": 8,
  "adaptive_hold": {"search_seconds": 4, "hold_seconds": 2}
}
```

Between 8 and 12 seconds, the renderer watches for a new composition that still has texture and has begun to settle. If one qualifies, it pauses generation once for up to two seconds, including the selected frame. The camera keeps moving. At four source FPS a choice at 10 seconds holds frame 40 through 47, then resumes generation at 48. A later choice gets a shorter hold. If nothing qualifies, generation continues normally.

- End the search at the next cue that must run. The timeline keeps advancing during the hold. Any prompt or reference changes inside it take effect on the next generated frame.
- Leave at least one preceding frame, three frames for the search and two for the hold. Keep the hold duration within the window. Search windows can touch but cannot overlap each other or an explicit hold and its anchor.
- The [selector](frame-analysis.md#decision-rule) measures the image. It cannot tell whether your prompt has been fulfilled. Check the release and next scene as well as the selected frame. To override a choice, replace the search with an explicit hold in a new render.
- This is separate from `adaptive_denoise`, which adjusts the strength of ongoing generation.

From the checkout with the project environment active, replace the paths with your own. The first command checks timing offline. Run the second with ComfyUI running and a new output directory. Both commands leave interpolation for later.

```bash
python chain_flux.py --storyboard /path/to/board.json --skip-interpolation --dry-run
python chain_flux.py --storyboard /path/to/board.json --skip-interpolation --output /path/to/new-take
```

The console reports each hold in zero-based source frames. In the output directory, `adaptive-holds.json` records completed searches, their measurements, the chosen anchor and skipped calls. A choice on the very last frame saves zero calls. Resume with the same command and `--resume`. The renderer rebuilds the search and camera from verified source frames.

### Let the scene keep changing

For the local `chain_flux.py` experiment, add an `elaboration_prompt` inside `adaptive_hold`. Use it when you like the composition and want a little life inside it. Describe what should stay recognizable and one action that belongs in the scene. Merge the following settings into your existing transition cue.

```json
{
  "seconds": 12,
  "adaptive_hold": {
    "search_seconds": 3,
    "hold_seconds": 2,
    "elaboration_prompt": "A river curves under a jagged turquoise crystal arch at sunset. Fine ripples carry a ribbon of gold along the water. The stone walls retain their small mineral clusters."
  }
}
```

The renderer watches for an arrival between 12 and 15 seconds. If it picks a frame at 13 seconds, it spends the next two seconds settling, elaborating and releasing. It keeps the exact selected frame. On subsequent steps it moves that anchor with the camera and mixes it into the previous view before asking FLUX to generate the next image.

The engine lowers denoise and the share of new pixels, then gradually raises them while relaxing the anchor. It uses your elaboration prompt while settling and elaborating. During release it returns to the active timeline prompt and eases toward the strength of the following cue. The next scene's prompt still starts on its own tick. Leave enough time for all three phases. A late choice shortens the available time.

**This manual version generates on every step.** Omit the nested `adaptive_hold.elaboration_prompt` to use the camera-only hold and save calls. If the selector finds nothing, the original timeline runs unchanged. The renderer does not write a prompt for you. The local `adaptive-holds.json` records the selected frame, phases and per-frame settings under `evolution`. Review the resulting clip for softened detail, doubled edges and changes that begin too early.

## Choose a frame rate

`generation_fps` sets the number of source frames each second, including camera-only holds. `output_fps` sets the playback rate when interpolation is enabled. The example generates four images per second and fills in the motion between them for playback at 24 FPS.

At those rates, the [bundle limits](rendering-internals.md#private-preflight-limits) allow 30 seconds on v1.3.0 and 60 seconds on v1.4.0. For a longer storyboard, reduce the frame rates or split the sequence. If you time the storyboard to music, use `duration_bars` instead of `duration`.
