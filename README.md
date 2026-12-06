# Thematic Evolution AI Video Generator

An experimental, storyboard-driven renderer for psychedelic visuals, recursive fractal worlds and generative infinite zoom. It combines deterministic camera transforms with FLUX image-to-image generation through a local ComfyUI server. Each processed frame becomes the input to the next iteration.

**Status:** V1.0.0. The current renderer (`chain_flux_v5.py`) supports controlled thematic transitions, zoom, rotation, pan, adaptive denoise, palette control and RIFE interpolation. Checkpoint/resume is implemented. The independent musical modulation stage was user-validated on a five-minute render at 134 BPM.

## Setup

### 1. Prerequisites

- Python 3.12 (the development environment).
- A working local [ComfyUI](https://github.com/comfyanonymous/ComfyUI) installation with FLUX support and a compatible GPU. Development has used an NVIDIA RTX 5070 Ti Laptop GPU with 12 GB VRAM; performance depends on memory, resolution and offloading.
- [FFmpeg](https://ffmpeg.org/download.html) on PATH for MP4 previews (optional for PNG-only rendering; required for integrated interpolation).
- [RIFE NCNN Vulkan](https://github.com/nihui/rife-ncnn-vulkan/releases) with the rife-v4 model, required only when neural interpolation is enabled (see setup step 3).
- The repository files `chain_flux_v5.py`, `checkpoint_store.py`, `storyboard_timing.py`, `flux-fp16-image-to-image.json`, `requirements.txt` and a storyboard JSON. Keep `interpolate_frames.py` alongside the renderer when using interpolation.

Install the Python dependencies from the repository directory (PowerShell):

```powershell
python -m pip install -r requirements.txt
ffmpeg -version
```

ComfyUI has its own Python/PyTorch environment; these requirements are for the standalone renderer and modulation script. No separate PyTorch installation is required by the renderer.

### 2. Install ComfyUI and the required FLUX.1-dev models

If you are new to ComfyUI, start with the [official installation guide](https://docs.comfy.org/installation). The Windows portable NVIDIA installation was used during development. Launch ComfyUI and open http://127.0.0.1:8188.

**You do not need to build, modify or export a workflow.** This repository already includes the API-format workflow (`flux-fp16-image-to-image.json`) consumed by the Python renderer. The following installation steps only acquire the model weights.

#### Option A — Use the ComfyUI template interface

1. Open Templates in the sidebar (or Workflow → Browse Workflow Templates).
2. Search for FLUX.1 Dev. Choose the original FLUX.1-dev template using separate diffusion model, text encoder and VAE files, not FLUX.2, Schnell or an all-in-one FP8 checkpoint. A text-to-image template is sufficient for installing weights.
3. Open the template. ComfyUI checks for missing models. Depending on the frontend version, look for a missing-model dialog or the Issues/Errors panel and its missing-model list.
4. Download the required files listed in the table below. Verify the names: some templates use prequantized diffusion weights or a different T5 variant, which will not match our supplied workflow.
5. ComfyUI Desktop can place downloads in their model folders automatically. With the portable/browser installation, downloads may arrive in your browser's download folder; move them to the corresponding model directories if necessary.
6. Refresh the model list or restart ComfyUI. Optionally run the template once to confirm inference works. You do not need to save/export it.

See [ComfyUI's official template instructions](https://github.com/Comfy-Org/docs/blob/main/interface/features/template.mdx). Template availability and exact UI labels vary by release; use Option B if the template does not offer the exact files.

#### Option B — Download models directly (no template needed)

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
4. Add the directory containing the executable to your Windows user PATH (Edit environment variables for your account → Path → New).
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

For a single file that defines both the generative timeline and musical effects, start with the [unified storyboard demo](#unified-musical-storyboard). The separate generation and modulation configs are still supported.

Generate and interpolate with `chain_flux_v5.py`, optionally apply music effects with `modulate_video.py`, then optionally enlarge the finished video with `upscale_video.py`. Each postprocessing step takes an MP4 and writes a separate MP4.

### 1. Create or choose a starter image

Use an existing image of your choice or optionally generate one with a FLUX text-to-image workflow in ComfyUI. Save it as `starter.png` next to your storyboard, or set `start_image` to its local path, a path relative to the storyboard, or a filename in ComfyUI's input directory. The renderer accepts RGB-compatible images and fits them to dimensions divisible by 16.

### 2. Create a storyboard

Start with `storyboard_flux.json`, included in the release package. The complete example is shown below. This example enables RIFE interpolation and adaptive denoise. The adaptive envelope applies when a timeline event requests denoise above `threshold`. The example's initial denoise of 0.3 stays constant.

```json
{
  "start_image": "starter.png",
  "duration": 10,
  "output": "stable_zoom_test",
  "generation_fps": 4,
  "output_fps": 24,
  "interpolation": {
    "enabled": true,
    "model": "rife-v4",
    "crf": 17
  },
  "adaptive_denoise": {
    "enabled": true,
    "baseline": 0.3,
    "threshold": 0.65,
    "decay_rate": 6.0,
    "exponent": 2.0,
    "hold_seconds": 0.5
  },
  "timeline": [
    {
      "seconds": 0,
      "zoom": 1.015,
      "rotation": 0,
      "denoise": 0.3,
      "seed": 12345,
      "seed_mode": "random",
      "color_coherence": 0.8,
      "feedback_blend": 0.5,
      "prompt": "Intricate recursive fractal architecture, precision-machined bronze and silver metallic surfaces, microscopic geometric details, realistic textures, sharp structural edges."
    }
  ]
}
```

For a longer thematic example, use `storyboard_adaptive_benchmark.json` with your own `starter.png`. The starter influences the result.

### 3. Start ComfyUI and render

Launch ComfyUI, confirm that it is running at `http://127.0.0.1:8188`, and leave it open while rendering. From the repository directory, inspect the generation plan and then render.

```powershell
python chain_flux_v5.py --storyboard storyboard_flux.json --dry-run
python chain_flux_v5.py --storyboard storyboard_flux.json
```

A fresh render requires a new output directory. Set its name in the storyboard or pass `--output`. Other options are `--image`, `--workflow` and `--server`. Run `python chain_flux_v5.py --help` for the CLI reference.

The example produces 40 generated PNGs and `stable_zoom_test/interpolated_24fps.mp4`. FFmpeg also creates `preview.mp4` using repeated frames. If you skipped RIFE setup, set `interpolation.enabled` to `false` or pass `--skip-interpolation` to render without RIFE.

### 4. Apply musical modulation (optional)

Once the render is finished, use its interpolated MP4 as input to `modulate_video.py`. Set the tempo and offset in your modulation config to match your track. The included `music_modulation.json` is the validated 134 BPM example.

```powershell
python modulate_video.py stable_zoom_test/interpolated_24fps.mp4 --config music_modulation.json --dry-run
python modulate_video.py stable_zoom_test/interpolated_24fps.mp4 --config music_modulation.json --audio master.wav --output stable_zoom_test/final_modulated.mp4
```

The dry run lists event times and output frame numbers. For the encode, replace `master.wav` with your audio file or omit `--audio` to use audio already in the input video, if present. Modulation writes a separate MP4 and can run with ComfyUI closed. See [Post-render musical modulation](#post-render-musical-modulation) for configuration and effect examples.

### 5. Upscale the finished video (optional)

Use `upscale_video.py` for the last step. Run it on the modulated MP4, or on the interpolated MP4 if you skipped modulation. The default 2× upscale preserves the source frame rate, frame count, and encoded audio. The five-minute production used this step after the bloom modulation to go from 1024 × 576 to 2048 × 1152.

Upscaling requires FFmpeg and ffprobe on PATH, an NVIDIA GPU with CUDA-enabled PyTorch, Spandrel, and the Real-ESRGAN x4plus model file. The generation and modulation commands keep using your regular Python environment. For Windows portable ComfyUI, point the variables below at your installation and put `RealESRGAN_x4plus.safetensors` under `ComfyUI/models/upscale_models`. ComfyUI's server can be closed during this step. You can also use the official [RealESRGAN_x4plus.pth](https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth) by pointing `$upscaleModel` at that file.

```powershell
$comfy = "C:/Tools/ComfyUI_windows_portable"
$upscalePython = Join-Path $comfy "python_embeded/python.exe"
$upscaleModel = Join-Path $comfy "ComfyUI/models/upscale_models/RealESRGAN_x4plus.safetensors"
& $upscalePython -B upscale_video.py stable_zoom_test/final_modulated.mp4 --model $upscaleModel
```

The command creates `stable_zoom_test/final_modulated_upscaled_2x.mp4`. Use `--output` to choose another MP4 path or `--scale 4` for the model's native size. The input must be constant-frame-rate with a reported frame count, and its audio must be compatible with MP4 stream copying. If interrupted, rerun the same command to reuse completed chunks from the adjacent `.upscale-work` directory. Use a new output path for a different input, model, or scale. Full-length upscaling can take hours.

## Unified musical storyboard

`storyboard_unified_demo.json` is a roughly 30-second demo at 134 BPM. It uses a 17-bar musical grid, an evolving crystalline motif, recurring color accents, and a bloom crescendo. The same timeline entry can change the generation settings and trigger an output effect.

```powershell
# Inspect both generation and modulation timing.
python chain_flux_v5.py --storyboard storyboard_unified_demo.json --modulate --dry-run

# Run generation, interpolation, and musical modulation in order.
python chain_flux_v5.py --storyboard storyboard_unified_demo.json --modulate

# Or generate and interpolate first. Use a fresh output directory for a new render.
python chain_flux_v5.py --storyboard storyboard_unified_demo.json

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

For migration, keep the old generation entries in seconds, copy the music grid and recurring rules into `music`, and move each legacy `music.events` entry into `timeline` with its trigger on the timeline entry and its effect parameters under `effects`. `storyboard_unified_134bpm.json` combines the validated 134 BPM production settings and preserves the original generation times and modulation schedule. To regenerate it with the original look, supply the original local `seed1.png`. You can also use it directly for modulation-only on an existing unmodulated production MP4.

New modulated MP4s record source, config, schedule and external audio fingerprints in their metadata. The modulation command rejects inputs carrying that marker, including renamed outputs. Older exports and files whose metadata has been stripped cannot be identified reliably, so use the original interpolated MP4 as the input. Full pipeline runs also save the exact modulation storyboard alongside the outputs. Changing only post-effects leaves the generation plan and its checkpoint compatibility intact.

## Resume an interrupted render

Repeat the original command with `--resume`, using the same output directory and any original `--workflow`, `--image` and `--server` overrides.

```powershell
python chain_flux_v5.py --storyboard storyboard_flux.json --output stable_zoom_test --resume
```

Keep `checkpoint.json`, the hidden `.checkpoint` directory, the archived workflow and plan, `starter.png`, and the generated frames together. V5 verifies the PNGs and their checksums, restores the last frame and active palette, then continues with the original per-frame seed, storyboard settings and effective denoise. Resume checks the workflow, effective plan, timing, adaptive denoise settings, server URL and starter source. The saved starter supplies the pixels on resume, and an available local starter is checked for changes. Use the same models and ComfyUI environment for visual continuity.

If the last frame has a valid staged PNG, resume publishes it and continues. If the last tracked frame is invalid, resume preserves the damaged artifacts under `.checkpoint` and regenerates that frame. A gap or invalid frame before later outputs stops resume so the dependent frames are preserved. An existing PNG without a checkpoint record also stops resume. Legacy render directories without checkpoints can still be used with standalone interpolation.

### Retry interpolation independently

Run the standalone interpolator against the completed render directory. It uses the saved generation and output rates by default. For custom settings, pass the original `--model`, `--crf` or `--rife` options as needed. If RIFE is unavailable during generation, use `--skip-interpolation` on the renderer and run interpolation later.

```powershell
python interpolate_frames.py stable_zoom_test --model rife-v4 --crf 17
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
| `duration` | Total duration in seconds |
| `generation_fps` | AI-generated frames per second (default 4) |
| `output_fps` | Video output FPS (default 24) |
| `seconds` | Timeline event timestamp |
| `prompt` | Description of desired visual structures |
| `zoom` | Per-frame centered zoom factor, at least 1 (default 1.015) |
| `rotation` | Per-frame rotation in degrees (default 0) |
| `denoise` | Img2img transformation strength, 0–1; higher allows more radical reinterpretation |
| `feedback_blend` | Fraction of the new FLUX image incorporated, 0–1 (default 1); higher accepts more new information |
| `color_coherence` | Chroma matching strength, 0–1 (default 0); higher pulls colors more strongly toward the active reference |
| `color_reference` | `current` captures latest completed frame; `original` restores starter |
| `seed` | Unsigned 64-bit base seed |
| `seed_mode` | `fixed` (default), `increment`, or deterministic per-frame `random` |
| `steps`, `cfg`, `sampler_name`, `scheduler` | ComfyUI sampler controls; defaults inherited from workflow |
| `pan_x` | Persistent horizontal camera displacement per generated frame, as a fraction of source width; negative left, positive right; default 0 |
| `pan_y` | Persistent vertical camera displacement per generated frame, as a fraction of source height; negative up, positive down; default 0 |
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
python modulate_video.py interpolated_24fps.mp4 --config music_modulation.json --dry-run

# Encode a new video and use a separate audio master.
python modulate_video.py interpolated_24fps.mp4 --config music_modulation.json --audio master.wav --output final_modulated.mp4

# Run the regression suite. The video integration test uses FFmpeg.
python -B -m unittest -q
```

`--output` defaults to a sibling file named `<input>_modulated.mp4`. The script refuses to replace an existing output. `--audio` supplies the first audio stream from a separate file starting at video time zero. If omitted, the script uses the first audio stream of the input video when present. Audio is encoded to AAC, padded if short, and trimmed to the video duration. `--crf` sets H.264 quality and defaults to 17.

### Modulation configuration

Pass a JSON object directly or under a top-level `music` key. The included `music_modulation.json` contains the validated 134 BPM settings.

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

The validated `music_modulation_bloom.json` preset combines the baseline 4/8/16-bar color pulses, custom hue events, and the bloom crescendo in one modulation pass. At 134 BPM with four beats per bar, the bloom starts at bar 125 (3:42.09), builds over 16 beats to strength 21 at bar 129 (3:49.25), and rolls off over 16 beats to bar 133 (3:56.42). The afterimage carries only the glow across a cut, so the underlying scene change stays sharp.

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
python modulate_video.py interpolated_24fps.mp4 --config music_modulation_bloom.json --audio master.wav --output bloom_crescendo.mp4
```

## How it works

1. Python applies an affine zoom/rotation/pan with reflected padding to the previous processed frame.
2. The transformed image is uploaded to ComfyUI and processed through FLUX img2img using the active storyboard settings.
3. Pillow blends the transformed input and generated output: `mixed = (1 - blend) * transformed + blend * generated`.
4. If color coherence is enabled, the mixed image is converted to YCbCr. Each chroma channel is histogram-matched independently toward the active reference using a cumulative-distribution lookup table, interpolated by the coherence strength. Y is left unchanged in YCbCr; RGB conversion and clipping can affect the final colors. This is statistical palette control, not per-pixel color matching or a geometric constraint.
5. The corrected RGB frame is saved and becomes the next iteration's input.

Lower denoise and lower feedback blend generally favor stability. Higher values permit more radical evolution. A stable experimental baseline is denoise 0.30, blend 0.50, coherence 0.80 and random seed mode. Results depend on the starter, prompt, model and other settings; this is not a universal guarantee.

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

The release package contains source, setup documentation, the ComfyUI API workflow, and example configurations. Supply your own starter image and audio. Download the required models and tools separately and review their terms before use. The FLUX.1-dev model is distributed under the [FLUX.1-dev Non-Commercial License](https://huggingface.co/black-forest-labs/FLUX.1-dev/blob/main/LICENSE.md). RIFE NCNN Vulkan's source license is [MIT](https://github.com/nihui/rife-ncnn-vulkan/blob/master/LICENSE).

## Roadmap

See the [GitHub issue backlog](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues) for guided setup, starter/palette validation, long-duration validation, expanded storyboard documentation and a visual preset gallery with a conceptual stability map.
