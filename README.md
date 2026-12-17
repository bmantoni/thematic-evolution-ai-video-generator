# Thematic Evolution AI Video Generator

[![Watch the full-length project demo on YouTube](https://i.ytimg.com/vi/X2T_MiwQwBw/hqdefault.jpg)](https://www.youtube.com/watch?v=X2T_MiwQwBw)

An experimental, storyboard-driven renderer for psychedelic visuals, recursive fractal worlds and generative infinite zoom. It combines deterministic camera transforms with FLUX image-to-image generation through a local ComfyUI server. Each processed frame becomes the input to the next iteration.

**Status:** V1.1.0. The current renderer (`chain_flux.py`) supports controlled thematic transitions, zoom, rotation, pan, adaptive denoise, palette control and RIFE interpolation. Checkpoint/resume is implemented. The independent musical modulation stage was user-validated on a five-minute render at 134 BPM.

## Setup

```mermaid
flowchart LR
    board["Storyboard<br/>BPM, timing, prompts"] --> flux_step["Recursive<br/>FLUX generation"]
    starter["Starter image"] --> flux_step
    flux_step --> rife_step["RIFE<br/>interpolation"]
    rife_step -.-> music_step["Musical<br/>modulation"]
    music_step -.-> scale_step["Real-ESRGAN<br/>upscaling"]
```

Each generated frame feeds the next. **Key generation settings** include duration and generation FPS, zoom/pan/rotation, adaptive denoise, feedback blend, color coherence and reference, seed, and sampler.

Dotted arrows mark optional steps. You can modulate the preview MP4 if you skip interpolation, or upscale the interpolated MP4 if you skip modulation.

### 1. Prerequisites

- Python 3.12 (the development environment).
- A working local [ComfyUI](https://github.com/comfyanonymous/ComfyUI) installation with FLUX support and a compatible GPU. Development has used an NVIDIA RTX 5070 Ti Laptop GPU with 12 GB VRAM; performance depends on memory, resolution and offloading.
- [FFmpeg](https://ffmpeg.org/download.html) on PATH for MP4 previews (optional for PNG-only rendering; required for integrated interpolation).
- [RIFE NCNN Vulkan](https://github.com/nihui/rife-ncnn-vulkan/releases) with the rife-v4 model, required only when neural interpolation is enabled (see setup step 3).
- The repository files `chain_flux.py`, `checkpoint_store.py`, `storyboard_timing.py`, `flux-fp16-image-to-image.json`, `requirements.txt` and a storyboard JSON. Keep `interpolate_frames.py` alongside the renderer when using interpolation.

Install the Python dependencies from the repository directory (PowerShell):

```powershell
python -m pip install -r requirements.txt
ffmpeg -version
```

ComfyUI has its own Python/PyTorch environment; these requirements are for the standalone renderer and modulation script. No separate PyTorch installation is required by the renderer.

### 2. Install ComfyUI and the required FLUX.1-dev models

If you are new to ComfyUI, start with the [official installation guide](https://docs.comfy.org/installation). The Windows portable NVIDIA installation was used during development. Launch ComfyUI and open http://127.0.0.1:8188.

**You do not need to build, modify or export a workflow.** This repository already includes the API-format workflow (`flux-fp16-image-to-image.json`) consumed by the Python renderer. The following installation steps only acquire the model weights.

#### Option A â€” Use the ComfyUI template interface

1. Open Templates in the sidebar (or Workflow â†’ Browse Workflow Templates).
2. Search for FLUX.1 Dev. Choose the original FLUX.1-dev template using separate diffusion model, text encoder and VAE files, not FLUX.2, Schnell or an all-in-one FP8 checkpoint. A text-to-image template is sufficient for installing weights.
3. Open the template. ComfyUI checks for missing models. Depending on the frontend version, look for a missing-model dialog or the Issues/Errors panel and its missing-model list.
4. Download the required files listed in the table below. Verify the names: some templates use prequantized diffusion weights or a different T5 variant, which will not match our supplied workflow.
5. ComfyUI Desktop can place downloads in their model folders automatically. With the portable/browser installation, downloads may arrive in your browser's download folder; move them to the corresponding model directories if necessary.
6. Refresh the model list or restart ComfyUI. Optionally run the template once to confirm inference works. You do not need to save/export it.

See [ComfyUI's official template instructions](https://github.com/Comfy-Org/docs/blob/main/interface/features/template.mdx). Template availability and exact UI labels vary by release; use Option B if the template does not offer the exact files.

#### Option B â€” Download models directly (no template needed)

Download the following four files and place them under your ComfyUI installation's model directory. For Windows portable, this normally means `ComfyUI_windows_portable/ComfyUI/models/`.

| Required filename | Destination under ComfyUI | Source |
| --- | --- | --- |
| `flux1-dev.safetensors` | `models/diffusion_models/` (or legacy `models/unet/`) | [FLUX.1-dev](https://huggingface.co/black-forest-labs/FLUX.1-dev) |
| `clip_l.safetensors` | `models/text_encoders/` (or legacy `models/clip/`) | [FLUX text encoders](https://huggingface.co/comfyanonymous/flux_text_encoders) |
| `t5xxl_fp16.safetensors` | `models/text_encoders/` (or legacy `models/clip/`) | [FLUX text encoders](https://huggingface.co/comfyanonymous/flux_text_encoders) |
| `ae.safetensors` | `models/vae/` | [FLUX.1-dev](https://huggingface.co/black-forest-labs/FLUX.1-dev) |

Open Files and versions on the linked model repositories and download the exact filenames. Hugging Face may require sign-in and acceptance of the FLUX.1-dev license. Allow several tens of GB of disk space. Review model licenses before use or distribution. Model weights are not included here.

The supplied workflow uses full FLUX.1-dev weights with runtime `weight_dtype: fp8_e4m3fn` and the FP16 T5 encoder. Do not substitute a prequantized checkpoint merely because the runtime uses FP8. Restart ComfyUI or refresh its model list after copying files. The Python renderer uses the supplied API graph directly; no template or workflow needs to remain open in the UI.

### 3. Install RIFE for neural frame interpolation (optional)

Required when using `interpolation.enabled: true`. Not required for PNG-only generation or the ordinary repeated-frame preview. RIFE is a standalone executable, not a Python package.

Windows setup (the locally tested approach):

1. Download the Windows portable archive from the [rife-ncnn-vulkan releases](https://github.com/nihui/rife-ncnn-vulkan/releases).
2. Extract the entire archive to a permanent directory, for example `C:\Tools\rife-ncnn-vulkan`.
3. Keep the `rife-v4` model directory alongside `rife-ncnn-vulkan.exe`. Do not move the executable away from its model files.
4. Add the directory containing the executable to your Windows user PATH (Edit environment variables for your account â†’ Path â†’ New).
5. Open a new PowerShell window and verify that both RIFE and FFmpeg are available:

```powershell
Get-Command rife-ncnn-vulkan.exe
rife-ncnn-vulkan.exe -h
ffmpeg -version
Test-Path (Join-Path (Split-Path (Get-Command rife-ncnn-vulkan.exe).Source) "rife-v4")
```

The final command should return `True`. RIFE uses Vulkan; a compatible GPU and driver are required. For Linux, use the corresponding release and make its executable available on PATH; the integrated workflow has been validated locally on Windows, not Linux.

The example storyboard below enables interpolation. RIFE generates intermediate frames for 24 FPS playback from the 4 FPS render and retains the original generated PNGs. See [Neural interpolation](#neural-interpolation) for configuration details.

## Usage Instructions

`storyboard_unified_demo.json` is the root starting point. It runs about 30 seconds and uses one timeline for generation and musical modulation. Run these commands from the repository root.

### 1. Choose a starter and generate

Set `start_image` in the storyboard to your image, or pass `--image` for a one-off override. Starter images live in `samples/`. The current demo references the local `samples/eye-closeup-1.png`. If you do not have that image, use the included `samples/fibnacci-brigher-1.png` or an image of your choice. You can also generate a starter in ComfyUI with FLUX text-to-image.

Start ComfyUI at `http://127.0.0.1:8188`, then inspect the plan and render.

```powershell
python chain_flux.py --storyboard storyboard_unified_demo.json --dry-run
python chain_flux.py --storyboard storyboard_unified_demo.json
```

For a fresh checkout without the local demo starter, run `python chain_flux.py --storyboard storyboard_unified_demo.json --image samples/fibnacci-brigher-1.png`.

The demo enables adaptive denoise and RIFE interpolation. It writes generated frames and `unified_music_demo/interpolated_24fps.mp4`. Use a new output directory for another render, or pass `--skip-interpolation` to generate without RIFE.

### 2. Apply musical modulation (optional)

Use the same storyboard and the original interpolated MP4. Replace `master.wav` with your audio master or omit `--audio` to use any audio in the input.

```powershell
python modulate_video.py unified_music_demo/interpolated_24fps.mp4 --config storyboard_unified_demo.json --audio master.wav --output unified_music_demo/modulated_take2.mp4
```

To generate, interpolate, and modulate in one pass, use `python chain_flux.py --storyboard storyboard_unified_demo.json --modulate --audio master.wav` on a new run. For timing, effect configuration, and legacy formats, see [Unified musical storyboard](#unified-musical-storyboard).

### 3. Upscale the finished video (optional)

Upscale the modulated MP4 or use the interpolated MP4 if you skipped modulation. The default 2Ã— upscale preserves frame rate, frame count, and encoded audio. It requires FFmpeg and ffprobe, CUDA-enabled PyTorch, Spandrel, and the Real-ESRGAN x4plus model. ComfyUI's server can be closed.

For Windows portable ComfyUI, set `$comfy` to the installation directory and `$upscaleModel` to your local model file. The official [RealESRGAN_x4plus.pth](https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth) also works.

```powershell
$comfy = "C:/Tools/ComfyUI_windows_portable"
$upscalePython = Join-Path $comfy "python_embeded/python.exe"
$upscaleModel = Join-Path $comfy "ComfyUI/models/upscale_models/RealESRGAN_x4plus.safetensors"
& $upscalePython -B upscale_video.py unified_music_demo/modulated_take2.mp4 --model $upscaleModel
```

The result is `unified_music_demo/modulated_take2_upscaled_2x.mp4`. Use `--output` to choose a different MP4 path, or `--scale 4` for native model scale. The input must have a constant frame rate, a reported frame count, and MP4-compatible audio. Rerun the same command after an interruption to reuse the adjacent `.upscale-work` directory. Full-length upscaling can take hours.

### Two reference productions

| Storyboard | What to watch for |
| --- | --- |
| [Luminous Seed](samples/storyboard_unified_134bpm.json) | The original 134 BPM production uses timed changes in denoise, blending and color coherence. |
| [Miles From Mars](samples/storyboard_miles_from_mars.json) | This two-minute, 130 BPM example starts with ceramic panels, introduces fractal and iridescent forms, then moves into a desert scene. |

For Miles From Mars, install the [Redux models](#optional-redux-visual-references) and put RIFE on PATH. The ceramic starter and both Redux images are included. To try different references, change the two `reference_image` paths relative to the storyboard.

Run from the repository root with your own audio. The original soundtrack and rendered video are excluded.

```powershell
python chain_flux.py --storyboard samples/storyboard_miles_from_mars.json --modulate --dry-run
python chain_flux.py --storyboard samples/storyboard_miles_from_mars.json --modulate --audio "your-track.mp3"
```

The result is `miles_from_mars_sample/modulated.mp4`. The renderer generates 480 frames at 4 FPS and interpolates to 24 FPS. A luminance match of 0.15 helps retain contrast across the sequence. Pre-FLUX pulses land at bars 3 and 7. The fractal reference runs from bar 5 until bar 7, and the bubbles from bar 9 until bar 11. Both are off before the desert transition and bloom at bar 17.

To fit a different track, set `music.bpm` and `music.offset_seconds` for the first downbeat. Adjust `music.modulations[].every_bars` for recurring accents and move the timeline bars for individual transitions. Bar 1 is the downbeat, so bar 5 follows four complete bars. The sample stays 120 seconds long when tempo changes. Use `duration_bars` in place of `duration` to keep a fixed number of bars.

## Unified musical storyboard

`storyboard_unified_demo.json` is a roughly 30-second demo at 134 BPM. It uses a 17-bar musical grid, an evolving crystalline motif, recurring color accents, and a bloom crescendo. The same timeline entry can change the generation settings and trigger an output effect.

```powershell
# Inspect both generation and modulation timing.
python chain_flux.py --storyboard storyboard_unified_demo.json --modulate --dry-run

# Run generation, interpolation, and musical modulation in order.
python chain_flux.py --storyboard storyboard_unified_demo.json --modulate

# Or generate and interpolate first. Use a fresh output directory for a new render.
python chain_flux.py --storyboard storyboard_unified_demo.json

# Iterate on effects using the original unmodulated MP4.
python modulate_video.py unified_music_demo/interpolated_24fps.mp4 --config storyboard_unified_demo.json --output unified_music_demo/modulated_take2.mp4
```

Pass `--audio master.wav` to either modulation command to add audio aligned to video time zero. The full pipeline writes `modulated.mp4` alongside the source MP4. If interpolation is disabled or skipped, it uses the repeated-frame preview. The unified storyboard does not require a separate modulation file, and upscaling remains an optional final command.

### Timing and schema

- Set `"storyboard_version": 2` and define `bpm`, `beats_per_bar` (default 4), and `offset_seconds` (default 0) in `music`. Bar 1, beat 1 is at the offset. Bars and beats start at 1, `beat` defaults to 1, and fractional beats are allowed within the bar.
- Use exactly one of `duration` (seconds) or `duration_bars`. A bar-based duration is a length, so the offset shifts musical events without extending the video. Each timeline entry uses either absolute `seconds` or `bar` with an optional `beat`.
- Generation applies timeline changes at the first generation frame at or after the trigger. Persistent controls last until changed. For equal timestamps, later entries replace earlier values for the same setting. One-shot color references and adaptive denoise retain their existing behavior.
- Effects inside `timeline[].effects` inherit the entry's timestamp and use the existing names, strengths, and beat envelopes. Their onsets round to the nearest output frame, with ties going to the later frame. Generation and output timestamps can differ by a frame on their respective grids. Effects that start outside the input video's duration are skipped.
- Keep recurring `modulations`, `exclude_ranges`, and `bloom_persistence_seconds` under `music`. Exclusion windows are start-inclusive and end-exclusive, and each endpoint can be seconds or a `bar`/`beat` object. They suppress recurring onsets. Manual effects still fire, replace a recurring effect of the same kind at the same time, and add together with other overlapping impulses as before.
- The source video's frame count and FPS determine the duration and rounding during modulation-only runs. Bar-based lengths may round up to a whole generation frame when rendering.

For migration, keep the old generation entries in seconds, copy the music grid and recurring rules into `music`, and move each legacy `music.events` entry into `timeline` with its trigger on the timeline entry and its effect parameters under `effects`. `samples/storyboard_unified_134bpm.json` combines the validated 134 BPM production settings and preserves the original generation times and modulation schedule. To regenerate it with the original look, supply the original local `samples/seed1.png`. You can also use it directly for modulation-only on an existing unmodulated production MP4.

New modulated MP4s record source, config, schedule and external audio fingerprints in their metadata. The modulation command rejects inputs carrying that marker, including renamed outputs. Older exports and files whose metadata has been stripped cannot be identified reliably, so use the original interpolated MP4 as the input. Full pipeline runs also save the exact modulation storyboard alongside the outputs. Changing only post-effects leaves the generation plan and its checkpoint compatibility intact.

## Resume an interrupted render

Repeat the original command with `--resume`, using the same output directory and any original `--workflow`, `--image` and `--server` overrides.

```powershell
python chain_flux.py --storyboard storyboard_unified_demo.json --output unified_music_demo --resume
```

Keep `checkpoint.json`, the hidden `.checkpoint` directory, the archived workflow and plan, `starter.png`, and the generated frames together. V5 verifies the PNGs and their checksums, restores the last frame and active palette, then continues with the original per-frame seed, storyboard settings and effective denoise. Resume checks the workflow, effective plan, timing, adaptive denoise settings, server URL and starter source. The saved starter supplies the pixels on resume, and an available local starter is checked for changes. Use the same models and ComfyUI environment for visual continuity.

To resume an existing checkpoint created before the root cleanup, use that run's archived storyboard and workflow so their original configuration remains available:

```powershell
python chain_flux.py --storyboard old_run/storyboard.json --workflow old_run/workflow.json --output old_run --resume
```

If the last frame has a valid staged PNG, resume publishes it and continues. If the last tracked frame is invalid, resume preserves the damaged artifacts under `.checkpoint` and regenerates that frame. A gap or invalid frame before later outputs stops resume so the dependent frames are preserved. An existing PNG without a checkpoint record also stops resume. Legacy render directories without checkpoints can still be used with standalone interpolation.

### Retry interpolation independently

Run the standalone interpolator against the completed render directory. It uses the saved generation and output rates by default. For custom settings, pass the original `--model`, `--crf` or `--rife` options as needed. If RIFE is unavailable during generation, use `--skip-interpolation` on the renderer and run interpolation later.

```powershell
python interpolate_frames.py unified_music_demo --model rife-v4 --crf 17
```

An interpolation retry uses a new output name when a previous attempt left files. Generated PNGs and prior videos are preserved. Checkpointed runs must have a complete, verified frame sequence before interpolation can begin.

### Verify checkpoint behavior

```powershell
python -B -m unittest -q
```

The automated tests use a deterministic simulated ComfyUI backend to compare interrupted and uninterrupted output. A local postprocessing smoke test used the installed RIFE and FFmpeg and verified 48 frames at 24 FPS from eight synthetic input frames. Live FLUX interruption recovery remains pending.

## Storyboard basics

Timeline events take effect at the first generated frame at or after their timestamp. Ordinary settings persist until changed; transitions are step changes except when adaptive denoise is enabled. `color_reference` is a one-shot event.

| Setting | Meaning |
| --- | --- |
| `duration` | Total length in seconds. Use this for legacy storyboards or as the seconds option in a unified storyboard. |
| `duration_bars` | Total length in bars for a [unified storyboard](#unified-musical-storyboard), calculated from its BPM and beats per bar. Set exactly one of `duration` or `duration_bars`. |
| `generation_fps` | AI-generated frames per second (default 4) |
| `output_fps` | Video output FPS (default 24) |
| `seconds` | Timeline event timestamp |
| `prompt` | Description of desired visual structures |
| `zoom` | Per-frame centered zoom factor, at least 1 (default 1.015) |
| `rotation` | Per-frame rotation in degrees (default 0) |
| `denoise` | Img2img transformation strength, 0â€“1; higher allows more radical reinterpretation |
| `feedback_blend` | Fraction of the new FLUX image incorporated, 0â€“1 (default 1); higher accepts more new information |
| `color_coherence` | Chroma matching strength, 0â€“1 (default 0); higher pulls colors more strongly toward the active reference |
| `luminance_coherence` | Fraction of the active reference's brightness histogram to match per frame (0-1). Positive values enable floating-point feedback. Omit or set to 0 for the original renderer. |
| `color_reference` | `current` captures latest completed frame; `original` restores starter |
| `seed` | Unsigned 64-bit base seed |
| `seed_mode` | `fixed` (default), `increment`, or deterministic per-frame `random` |
| `steps`, `cfg`, `sampler_name`, `scheduler` | ComfyUI sampler controls; defaults inherited from workflow |
| `pan_x` | Persistent horizontal camera displacement per generated frame, as a fraction of source width; negative left, positive right; default 0 |
| `pan_y` | Persistent vertical camera displacement per generated frame, as a fraction of source height; negative up, positive down; default 0 |
| `camera_easing` | Optional top-level ease-in-out duration shared by zoom, pan, and rotation |
| `adaptive_denoise` | Optional top-level nonlinear denoise envelope; disabled uses requested denoise directly |
| `interpolation` | Optional top-level RIFE postprocessing configuration |

The supplied workflow defaults to 20 steps, CFG 1, Euler sampler, simple scheduler and denoise 0.3. Changing generation FPS also changes the number of camera and diffusion iterations per second.

### Tuning guide

#### Creative freedom versus adoption

Denoise controls how radically FLUX can reinterpret the camera-transformed previous frame. Feedback blend controls how much of that proposed reinterpretation is accepted into the recursive sequence.

The blend is a pixel-wise weighted average:

```text
mixed = (1 - feedback_blend) * transformed_previous
        + feedback_blend * generated_new
```

| Feedback blend | Previous image (camera-transformed) | New FLUX image |
| --- | --- | --- |
| 0.00 | 100% | 0% |
| 0.25 | 75% | 25% |
| 0.50 | 50% | 50% |
| 0.75 | 25% | 75% |
| 1.00 | 0% | 100% |

These percentages describe pixel weights, not the fraction of semantic content retained. The new FLUX image is itself conditioned on the transformed previous frame.

| Denoise | Feedback blend | Expected behavior |
| --- | --- | --- |
| Low | Low | Strong continuity; slow accumulation of new detail |
| Low | High | More complete adoption of relatively small changes |
| High | Low | Creative proposals incorporated conservatively; pixel blending may soften incompatible structures |
| High | High | Rapid, potentially radical evolution; increased risk of semantic oscillation |

A tested stable starting point is denoise 0.30, feedback blend 0.50 and color coherence 0.80, with random seed mode and zoom 1.015 at 4 generation FPS. These are qualitative tuning tendencies, not universal stability boundaries.

#### Palette control and consolidation

Color coherence is applied **after** feedback blending. Increasing it pulls the mixed frame's chroma distribution toward the active reference. Even at feedback blend 1.0, palette correction still applies. Reduce coherence to permit greater palette evolution, or use a `color_reference: "current"` event to anchor the palette to the latest completed frame.

For stronger thematic transitions, increase denoise to encourage novel structures, then reduce it to consolidate the emerging concept. Adaptive denoise (described below) automates this decay for requests above its threshold. Sustained high denoise can produce competing interpretations across successive frames; interpolation alone cannot reliably fix that instability.

When tuning, change one control at a time where practical and keep the starter image, seed sequence and other storyboard settings fixed. Inspect generated PNGs as well as interpolated video to distinguish generation instability from interpolation artifacts.

### Camera pan

Example timeline event:

```json
{"seconds": 0, "zoom": 1.015, "rotation": 0, "pan_x": 0, "pan_y": -0.005}
```

This moves the camera upward by 0.5% of source height per generated frame while zooming. Both pan values must be finite fractions between -0.5 and 0.5. Set either pan axis to zero to stop movement on that axis. Positive camera motion moves visible content in the opposite direction.

For zero rotation, the nominal per-axis pan margin that keeps the sampled viewport inside the previous image is (1 - 1/zoom)/2. At zoom 1.015 this is approximately 0.00739 (0.739%). Rotation can reduce the available margin. The upward example has been validated qualitatively.

**Experimental boundary warning:** If pan exceeds the available zoom margin, or if rotation exposes areas outside the previous image, the affine transform uses reflected padding. This is not true outpainting. FLUX may reinterpret the reflected region into convincing new detail, or may introduce mirrored structures, seams or recursive artifacts. Behavior outside the margin is unvalidated; experiment rather than assume it will fail or succeed. Pure pan at zoom 1 also exposes boundaries.

### Maintaining brightness during recursive generation

Add these settings to a timeline entry alongside the prompt. They carry forward until another entry changes them.

```json
{
  "feedback_blend": 0.55,
  "color_coherence": 0.8,
  "luminance_coherence": 0.15
}
```

A positive `luminance_coherence` uses floating-point camera resampling, blending and chroma correction. After rounding to RGB, the renderer moves each pixel's brightness toward the corresponding percentile in the active color reference. The corrected frame feeds the next generation, so even a small value can have a strong cumulative effect. Start at 0.15 and check intended lighting changes. High values can suppress them. This setting shares the existing `color_reference` controls and operates independently of Redux reference images.

Setting the value to zero switches back to the original Pillow path. Existing storyboards keep their original behavior. Changes to effective settings require a new render directory.

### Optional Redux visual references

Redux adds visual conditioning alongside the prompt while the previous camera-transformed frame remains the img2img latent. Standard renders use the original workflow and require no additional models. For Redux, install `sigclip_vision_patch14_384.safetensors` in ComfyUI's `models/clip_vision` and `flux1-redux-dev.safetensors` in `models/style_models`. The renderer uses the same FLUX weights, sampler, and generation controls.

```json
[
  {"bar": 2, "reference_image": "references/iridescent_bubbles.jpg", "reference_strength": 1.5},
  {"bar": 4, "reference_strength": 1.0},
  {"bar": 6, "reference_image": "random"},
  {"bar": 8, "reference_image": null}
]
```

Put these entries in a unified storyboard's `timeline`. Seconds-based storyboards can use `seconds` for the same controls. Paths are local and resolve relative to the storyboard first. The positive `reference_strength` defaults to 1, persists across changes, and uses multiply mode. Set `reference_image` to `null` to disable Redux. Camera motion, adaptive denoise, pre-FLUX pulses, blend, palette coherence, and postprocessing keep their usual behavior.

Populate the repository's `references/` directory with PNG, JPEG, or WebP images to use `random`. Each explicit `random` event draws once from the sorted readable files using the top-level integer `reference_seed` (default 0) and the activation index. A repeated event draws again and can select the same image. Strength changes preserve the selection. This draws independently of FLUX frame seeds. A missing or empty usable library is an error.

The frame plan records reference names, SHA-256 digests, and resolved strength. Render outputs archive the selected images and activation records in `redux_references/`. Resume uses the archived choices even if the live library has changed. The renderer uploads each unique reference once per process and provides stable reference node IDs so ComfyUI can cache vision encoding. Disabling Redux removes its graph branch. Previously generated changes may persist through recursive feedback.

### Pre-FLUX and post-render color pulses

In a unified storyboard, add `"stage": "pre_flux"` to a `hue_pulse` or `saturation_pulse` in a timeline entry or recurring modulation rule. Omit the field, or use `"stage": "post"`, for the usual post-render pulse.

Post-render pulses follow the specified attack and decay, so the color change is more predictable over time. Pre-FLUX pulses can produce less predictable, more persistent changes in color, lighting, or geometry because each generated frame feeds the next.

```json
{"bar": 3, "effects": [
  {"effect": "hue_pulse", "stage": "pre_flux", "strength": 28, "attack_beats": 1, "decay_beats": 4}
]}
```

Pre-FLUX pulses use the nearest **generation** frame for onset. Post effects use the nearest output frame. Exclusions and manual overrides apply within each stage. Generation applies the pulse to the camera-transformed image just before sending it to FLUX. The blend still uses the untinted camera image, and color coherence still uses its configured reference. Both can attenuate the visible effect.

The renderer saves resolved impulses in the frame plan, so an active pulse resumes at the same point. The standalone modulator skips pre-FLUX effects. Changing one requires generation again. After its envelope reaches zero, earlier changes can persist through recursive feedback. In the validated 134 BPM crystalline-seed test, the pulse changed the core color and later radial geometry.

### Camera easing

Add a top-level `camera_easing` object to smooth changes in the per-frame `zoom`, `pan_x`, `pan_y`, and `rotation` rates:

```json
"camera_easing": {"duration_beats": 4}
```

Use exactly one positive duration. `duration_beats` uses the unified storyboard's BPM, and `duration_seconds` works with either storyboard format. The same smooth ease-in-out curve and duration apply to all four settings. A larger change moves faster through the middle of the ramp. Zoom interpolates multiplicatively, while pan and rotation interpolate directly. Tweening zoom to `1` eases to a stop at the current magnification.

The first frame uses its camera settings immediately. Later transitions begin at the first generation frame at or after the event. When a new target arrives before a ramp finishes, it starts from the current eased value. Repeating a target lets its ramp continue. Prompts, palette events, and adaptive denoise follow their usual timing. Omit `camera_easing` for step changes.

The user validated eased zoom, pan, and rotation in an 88-second render at 134 BPM with musical modulation. Try the shorter 16-second demo from the repository root:

```powershell
python chain_flux.py --storyboard samples/storyboard_camera_easing_short.json --dry-run
python chain_flux.py --storyboard samples/storyboard_camera_easing_short.json --image samples/fibnacci-brigher-1.png
```

### Adaptive denoise

```json
"adaptive_denoise": {
  "enabled": true,
  "baseline": 0.3,
  "threshold": 0.65,
  "decay_rate": 6.0,
  "exponent": 2.0,
  "hold_seconds": 0.5
}
```

For requested denoise d, baseline b, threshold c, decay rate k, exponent p, hold h and elapsed seconds t:

    lambda(d) = k * (max(0, d-c)/(1-c))^p
    effective(d,t) = b + (d-b)*exp(-lambda(d)*max(0,t-h))

Use 0 <= b <= c < 1, nonnegative rate and hold, and positive exponent. Requests at or below threshold stay constant. Explicit denoise events restart the envelope; prompt-only events do not. At 4 FPS a 0.5-second hold preserves three peak samples. This is an open-loop heuristic, not measured image feedback. The tested configuration improved semantic continuity while retaining creative detail, but residual oscillation remains and generalization is under investigation.

### Neural interpolation

```json
"interpolation": {"enabled": true, "model": "rife-v4", "crf": 17}
```

Install [rife-ncnn-vulkan](https://github.com/nihui/rife-ncnn-vulkan/releases), with the model directory alongside the executable, and put the executable and FFmpeg on PATH. Set `interpolation.rife` to the executable path if RIFE is not on PATH. Interpolation converts generated frames to output FPS without replacing the original PNGs. RIFE can smooth motion but cannot reliably resolve competing semantic interpretations between source frames.

## Post-render musical modulation

![Timeline showing small impulses every four bars and taller impulses where the eight- and sixteen-bar effects coincide](docs/musical-impulse-timeline.svg)

Bar 1 is the starting point. The first 4-bar impulse lands on bar 5, the first 8-bar impulse joins it on bar 9, and all three coincide on bar 17. The taller marks illustrate overlapping effects.

Run `modulate_video.py` on a finished constant-frame-rate video, typically the MP4 from RIFE. This stage uses the input video's FPS and applies effects independently to each frame. The source video and generated PNGs are preserved.

Install the Python dependencies with `python -m pip install -r requirements.txt`. The modulation stage uses NumPy and OpenCV, and requires FFmpeg with H.264 encoding on PATH. ComfyUI and RIFE are unnecessary once you have the input MP4.

```powershell
# Preview the scheduled events and their output frame numbers.
python modulate_video.py interpolated_24fps.mp4 --config samples/music_modulation_bloom.json --dry-run

# Encode a new video and use a separate audio master.
python modulate_video.py interpolated_24fps.mp4 --config samples/music_modulation_bloom.json --audio master.wav --output final_modulated.mp4

# Run the regression suite. The video integration test uses FFmpeg.
python -B -m unittest -q
```

`--output` defaults to a sibling file named `<input>_modulated.mp4`. The script refuses to replace an existing output. `--audio` supplies the first audio stream from a separate file starting at video time zero. If omitted, the script uses the first audio stream of the input video when present. Audio is encoded to AAC, padded if short, and trimmed to the video duration. `--crf` sets H.264 quality and defaults to 17.

### Modulation configuration

Pass a JSON object directly or under a top-level `music` key. The included `samples/music_modulation_bloom.json` contains the validated 134 BPM settings.

| Parameter | Meaning |
| --- | --- |
| `enabled` | Schedule effects when true (default). With false, the script still encodes video and audio. |
| `bpm` | Positive tempo in beats per minute. |
| `beats_per_bar` | Positive beats per bar, default 4. |
| `offset_seconds` | Time of bar 1, default 0. |
| `exclude_ranges` | Array of `[start, end]` pairs in seconds. Recurring onsets at or after the start and before the end are suppressed. |
| `modulations` | Recurring rules with positive integer `every_bars`. The first onset is that many bars after the offset. |
| `events` | One-off rules with absolute `seconds` or a one-based `bar`. When both are set, `seconds` takes precedence. |
| `effect`, `strength` | Effect name and signed peak adjustment. Hue and rotation use degrees. Saturation, brightness and zoom use fractional adjustments. Zoom clamps to a minimum scale of 1. |
| `attack_beats`, `decay_beats` | Linear rise and cosine decay in beats. Attack defaults to 0 for an immediate peak. Decay defaults to 2 and must be positive. |

Available effects are `hue_pulse`, `saturation_pulse`, `brightness_pulse`, `zoom_pulse`, `rotation_pulse` and `bloom_pulse`. Onsets round to the nearest output frame. Overlapping effects of the same kind add together. A custom event replaces the same recurring effect at the same time and still fires inside an exclusion range.

This example adds a recurring saturation pulse and a custom hue event:

```json
{
  "music": {
    "bpm": 134,
    "beats_per_bar": 4,
    "modulations": [
      {"every_bars": 4, "effect": "saturation_pulse", "strength": 0.35, "decay_beats": 2}
    ],
    "events": [
      {"bar": 81, "effect": "hue_pulse", "strength": -25, "decay_beats": 4}
    ]
  }
}
```

### Bloom crescendo

`bloom_pulse` spreads bright areas into a colored glow. Positive `strength` controls how much glow is blended into the frame. A setting of zero leaves pixels unchanged. The optional `bloom_persistence_seconds` setting is the half-life of the highlight afterimage. It defaults to zero. The crescendo preset uses 0.375 seconds, or nine frames at 24 FPS, so highlights can linger briefly across a cut. The effect is more pronounced on bright highlights against dark surroundings.

The validated `samples/music_modulation_bloom.json` preset combines the baseline 4/8/16-bar color pulses, custom hue events, and the bloom crescendo in one modulation pass. At 134 BPM with four beats per bar, the bloom starts at bar 125 (3:42.09), builds over 16 beats to strength 21 at bar 129 (3:49.25), and rolls off over 16 beats to bar 133 (3:56.42). The afterimage carries only the glow across a cut, so the underlying scene change stays sharp.

This standalone configuration illustrates the crescendo settings. To combine it with other modulations, add the bloom entry to your existing `events` array and set `bloom_persistence_seconds` alongside `bpm`. Use `exclude_ranges` to suppress recurring onsets where they would compete with the build.

```json
{
  "music": {
    "bpm": 134,
    "beats_per_bar": 4,
    "bloom_persistence_seconds": 0.375,
    "events": [
      {"bar": 125, "effect": "bloom_pulse", "strength": 21.0, "attack_beats": 16, "decay_beats": 16}
    ]
  }
}
```

Adjust `bar` for the start, `attack_beats` for when the climax lands, `strength` for its intensity, and `decay_beats` for the fade. Run the included preset on the original interpolated MP4 with the audio master aligned to video time zero.

```powershell
python modulate_video.py interpolated_24fps.mp4 --config samples/music_modulation_bloom.json --audio master.wav --output bloom_crescendo.mp4
```

## How it works

1. Python applies an affine zoom/rotation/pan with reflected padding to the previous processed frame.
2. The transformed image is uploaded to ComfyUI and processed through FLUX img2img using the active storyboard settings.
3. By default, Pillow blends the transformed input and generated output: `mixed = (1 - blend) * transformed + blend * generated`.
4. On the default path, if color coherence is enabled, the mixed image is converted to YCbCr. Each chroma channel is histogram-matched independently toward the active reference using a cumulative-distribution lookup table, interpolated by the coherence strength. Y is left unchanged in YCbCr; RGB conversion and clipping can affect the final colors. This is statistical palette control, not per-pixel color matching or a geometric constraint.
5. The corrected RGB frame is saved and becomes the next iteration's input.

Lower denoise and lower feedback blend generally favor stability. Higher values permit more radical evolution. A stable experimental baseline is denoise 0.30, blend 0.50, coherence 0.80 and random seed mode. Results depend on the starter, prompt, model and other settings; this is not a universal guarantee.

## Internal implementation details

### How Redux changes the ComfyUI workflow

For each frame, [chain_flux.py](chain_flux.py) copies the [base workflow](flux-fp16-image-to-image.json) in memory. When a [Redux reference](#optional-redux-visual-references) is active, [add_branch()](redux_reference.py) adds five nodes to that copy before Python submits it to ComfyUI. The workflow file on disk stays unchanged.

```mermaid
flowchart TD
    A["Camera-transformed frame"] --> B["VAE Encode"]
    B --> K["KSampler"]
    C["Text prompt"] --> D["Text conditioning"]
    D -->|Redux off| K
    D -.-> E["Apply Style Model"]
    F["Load reference image"] -.-> G["CLIP Vision Encode"]
    H["CLIP Vision Loader"] -.-> G
    G -.-> E
    I["Redux Model Loader"] -.-> E
    E -.->|Redux on| K
    K --> J["VAE Decode"]
    J --> L["Generated frame"]
```

The dotted arrows show the optional Redux branch. With Redux on, **Apply Style Model** combines the text and image conditioning and replaces the direct text connection to the sampler. Both paths use the same camera-transformed frame as the latent input and run the sampler once.

## Outputs and limitations

Each run saves `starter.png`, `plan.json`, zero-indexed `frame_000000.png` onward, and `color_reference_XXXXXX.png` snapshots when reference events occur. FFmpeg produces `preview.mp4` if installed. ComfyUI also retains uploaded inputs and its raw generated outputs; monitor disk usage during long runs.

- No zoom-out or arbitrary external palette reference events yet.
- GPU inference is not guaranteed to be bitwise reproducible across environments.
- Repeated generation can accumulate artifacts; high denoise/blend settings may destabilize the scene.

The renderer also saves `storyboard.json`, `workflow.json`, `run_config.json` and checkpoint metadata, and records requested/effective denoise in the plan when adaptive denoise is enabled. Keep experiment storyboards, starter images, plans and representative frames for reproducibility. Do not commit model weights, private images or large render directories. Only publish media you have permission to distribute.

### Troubleshooting

- For a ComfyUI connection or inference error, check the server address, terminal output and required model filenames. After resolving the error, use `--resume` with the same render settings and output directory.
- If RIFE or FFmpeg fails, keep the generated PNGs and retry interpolation separately. For generation without RIFE, pass `--skip-interpolation`.
- If resume reports an incompatible configuration, restore the original settings or start a new output directory. A missing or corrupt frame before later completed frames requires recovering the exact original frame before continuing.
- Musical modulation assumes a constant frame rate and an audio master aligned to video time zero. Review the event schedule with `--dry-run` before encoding.

The release package contains source, setup documentation, the ComfyUI API workflow, and example configurations. Choose a sample starter or supply your own image and audio. Download the required models and tools separately and review their terms before use. The FLUX.1-dev model is distributed under the [FLUX.1-dev Non-Commercial License](https://huggingface.co/black-forest-labs/FLUX.1-dev/blob/main/LICENSE.md). RIFE NCNN Vulkan's source license is [MIT](https://github.com/nihui/rife-ncnn-vulkan/blob/master/LICENSE).

## Roadmap

See the [GitHub issue backlog](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues) for guided setup, starter/palette validation, long-duration validation, expanded storyboard documentation and a visual preset gallery with a conceptual stability map.

## Optional engineering intake

Before a paid trial, run **Engineering intake** on main with an issue number and **Check planner credential availability only** selected. This checks for the environment key without opening a task or reserving a model call. It does not validate the key with the provider.

Open an issue with an **Acceptance criteria** heading and unchecked Markdown checklist items. The repository owner can then apply the `autonomous` label. GitHub Actions creates a task branch and draft PR, updates the tracker and posts a progress link. Intake stops before coding, rendering or deployment.

For recovery, select **Engineering intake** in Actions on main and enter the open issue number. See the [setup and recovery guide](https://github.com/bmantoni/autonomous-engineering/blob/400513592999d3d2ed8d211313ac6117a45a239d/REUSABLE.md).

For optional paid planning, set **AUTONOMY_BUDGET** as a repository Actions variable. Follow the [shared allowance and migration guide](https://github.com/bmantoni/autonomous-engineering/blob/e0f712e5ef54754febc1f0afd4a4d718b6b73fc6/BUDGET.md). Label-driven and manual proposals both reserve one slot. Leave the variable unset for free intake only. The credential-only check is free.

The first shared reservation imports prior ledger entries. Keep the old ledger branches. Inspect `.autonomous/autonomy-budget.json` on `autonomy-budget/ledger` for current usage. The draft tracker shows the balance at its last checkpoint. This caller connects planning and review only. Worker execution, reply interpretation and replanning still need hosted integration.

### Review a proposed plan

Read the proposed milestones in the draft PR. Copy the full commit SHA from the proposal link and verify it is still the draft head. As repository owner, leave one new top-level PR comment using either form below. Replace SHA with the full commit and choose the last milestone you want to approve.

```text
/approve-plan SHA through 3
/revise-plan SHA Include a frame count check before rendering.
```

The issue must remain open, unchanged and labeled `autonomous`. Only a consecutive set of review-only milestones starting at one is eligible. Check the updated progress report for the recorded decision. Both choices keep execution paused. Changes are recorded for a future revision. Neither command authorizes spending, deployment or rendering. See the [review guide](https://github.com/bmantoni/autonomous-engineering/blob/e0f712e5ef54754febc1f0afd4a4d718b6b73fc6/README.md#record-a-plan-decision).

## Offline recursive preview check

With Python 3.11 or newer, Pillow, FFmpeg with libx264 and ffprobe installed, run `python -m unittest discover -s tests -p test_recursive_preview.py -v` from the repository root. Check that the video test ran, as it skips when the executables are missing. The fixture supplies four synthetic generation results, validates feedback and decodes a temporary one-second preview. No ComfyUI server or GPU is needed.

For issue 39 only, the owner can select **Actions â†’ Visualizer local milestones â†’ Run workflow** on main. Leave **preflight** selected for read-only checks without a model request. **Execute** authorizes up to three paid Codex calls from AUTONOMY_BUDGET after those checks. Use it only after spending approval. Check draft 40 for verification receipts. Do not retry a partial run. The workflow stops before remote work.

The [project policy](.engineering/policy.json) defines the authorized draft, readable inputs, permitted output and acceptance checks. The project also owns the offline Dockerfile and check scripts. The reference fixture is for preflight only. A worker chooses its own fixed seed and derives the storyboard from the approved milestone and repository inputs.

## Offline storyboard proof for issue 39

[Draft 40](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/40#issuecomment-7754387882) records the owner's answers. The Modal token covers the account. The owner accepted that exception for planning and approved local preparation. The [execution plan](docs/project-context.md#owner-decisions-on-draft-40) keeps remote operations gated.

With Python 3.12, Pillow, FFmpeg and ffprobe installed, run these commands from the repository root. The first command fetches the draft history without checking it out. Python preserves the exact storyboard bytes on Windows.

```sh
git fetch origin refs/pull/40/head
python -B tools/check_proof.py
```

The check verifies the storyboard and starter hashes before simulating four ComfyUI responses. It decodes the temporary one-second H.264 preview and prints a JSON summary. It does not evaluate FLUX image quality.

After a separate runner approval, the owner can select **Verify offline storyboard proof** on main, enter the full reviewed main SHA and check **Authorize this GitHub runner check only**. Review the log for four recursive inputs, 24 frames at 24 FPS, 1024x576 and both hashes. A skipped job is not a pass. The runner installs dependencies and reads the same pinned JSON with read-only repository access. It has no Modal credentials or publication step.

## Private model provisioning for issue 39

[Provision private proof models](.github/workflows/provision-models.yml) is a manual, separately authorized transfer. A single CPU sandbox in visualizer-dev reads the [four pinned files](.engineering/model-sources.json) directly from Hugging Face. Before downloading it verifies a temporary 32-byte file on the existing private Volume. It checks sizes and hashes while downloading and again from the private Volume. The local installation stays untouched. GitHub receives a small verification receipt. HF_TOKEN stays in Modal.

Review the [transfer limits and recovery procedure](deploy/proof/README.md#model-transfer-review) first. The proposed sandbox limit is 30 minutes. Persistent storage of 34,172,222,116 bytes can incur charges after the sandbox exits. Provisioning does not authorize rendering. If provisioning fails, review the reported failure category and inspect the private Volume before approving another attempt.

## Preparing the private ComfyUI image

The [Linux image definition](deploy/proof/Dockerfile) supports the one-second proof in issue 39. It is separate from the simulated preview. To inspect the build inputs with Git and Python 3.12, start at the reviewed checkout root and choose a new directory.

```sh
git fetch origin refs/pull/40/head
python -B tools/stage_proof_image.py ../proof-context
```

Compare the printed commit with the revision under review. The script takes committed files from HEAD and the hash-checked storyboard from draft 40. It refuses an existing destination. Use only that new directory as the build context. Never send the checkout, your ComfyUI installation or model files to a builder.

Staging does not build the image or contact Modal. See the [image review notes](deploy/proof/README.md) for dependency pins, launch boundaries and outstanding checks.

### Reviewing the CPU-only build

[Build private proof image](.github/workflows/build-proof.yml) is manual. Merging the workflow does not run it. The owner must separately authorize a build after reviewing the [cost and timeout limits](deploy/proof/README.md#manual-build-review). The workflow uses the main-only modal-dev environment and targets visualizer-dev. No model credentials are passed. A successful summary records the image ID, source revision and context hash. It gives no evidence of GPU readiness.

### Reviewing the private render job

[Model provisioning succeeded](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49758938366) for the four pinned FLUX files. To inspect the proposed job locally, run this from the repository root with Python 3.12. The command needs no credentials and makes no network requests.

```sh
python -B tools/private_render.py plan
```

The [manual rehearsal](.github/workflows/rehearse-render.yml) requires separate approval. It starts ComfyUI on CPU in the verified image, checks that the graph nodes and models are discoverable over loopback, and writes a small receipt to separate output storage. The workflow has no GPU mode. See the [private render runbook](deploy/proof/README.md#private-render-rehearsal) for the time limits and evidence to review.

The [GPU proof](.github/workflows/render-proof.yml) requires separate authorization for one L40S. It uses the rehearsed engine at `feedc8f` even if main has moved. See the [dispatch and verification instructions](deploy/proof/README.md#private-gpu-proof). The one-second preview stays on private Modal storage pending review.

For a matched local and Modal performance comparison, see the [20-frame benchmark](deploy/proof/README.md#matched-benchmark). It uses the same pinned engine and storyboard on both systems and reports startup, first frame, subsequent frames and encoding separately.

### Versioned engine releases

After pushing to main, use [Deploy Engine](.github/workflows/deploy-engine.yml) to build and rehearse a reviewed revision. The preselected `candidate` target registers the verified release while keeping the current default. Use its release ID in a separate deployment to promote it. [Render with released engine](.github/workflows/render-engine.yml) pins the default or an explicit release before the four-frame proof starts. For the [four-frame Redux test](deploy/proof/releases.md#test-redux-and-luminance-coherence), use `redux:DIGEST` with the full V2 release ID. Use `pause:DIGEST` with a full release ID to save two verified frames. A retry or checkpoint resume uses the original release. Follow the [deployment and rollback guide](deploy/proof/releases.md) for authorization, limits and retention.

The [Redux preparation guide](deploy/proof/releases.md#prepare-the-optional-redux-inventory) covers the two optional weights and a short Miles From Mars test. Preview its four-frame plan locally with `python -B chain_flux.py --storyboard samples/storyboard_redux_proof.json --dry-run`. This command requires no model transfer or GPU.
