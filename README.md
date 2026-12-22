# Thematic Evolution AI Video Generator

[![Watch the full-length project demo on YouTube](https://i.ytimg.com/vi/X2T_MiwQwBw/hqdefault.jpg)](https://www.youtube.com/watch?v=X2T_MiwQwBw)

An experimental, storyboard-driven renderer for psychedelic visuals, recursive fractal worlds and generative infinite zoom. It combines deterministic camera transforms with FLUX image-to-image generation through ComfyUI. Each processed frame becomes the input to the next iteration.

The commands below use **Bash on Linux or Ubuntu under WSL 2**. Run them from the repository root. The [v1.3.0 ZIP](https://github.com/bmantoni/thematic-evolution-ai-video-generator/releases/tag/v1.3.0) includes the earlier CLI. Use this checkout for `setup`, interactive confirmation and `--check`.

## Run a checked bundle locally or on Modal

### 1. Set up your computer once

Follow the [Linux and WSL installation guide](docs/linux.md#install-once) and activate your Python environment. Choose where to generate frames.

| Target | What you need | Save your preference |
| --- | --- | --- |
| Your GPU | [Local ComfyUI and models](#running-locally) | `./visualizer setup --target local` |
| Modal GPU | [Modal client and workspace access](docs/linux.md#use-modal-from-ubuntu) | `./visualizer setup --target modal --modal-max-render-time 3600` |

Both targets finish the video on your computer. If you use interpolation, [install RIFE](#3-install-rife-for-neural-frame-interpolation-optional). If the executable is outside your PATH, save its path with `./visualizer setup --rife /path/to/rife-ncnn-vulkan`.

Run `./visualizer setup` without options to check dependencies and see your settings. It saves only options you supply, outside the project. For example, `./visualizer setup --output-root "$HOME/Videos/Renders"` changes where future runs go. Your settings apply across storyboards. You can skip setup if you prefer to pass options on each run.

### 2. Prepare a folder for each video

Create a folder outside the checkout, for example `~/Videos/my-bundle`. Put your [storyboard](docs/storyboards.md#try-a-30-second-storyboard) in `board.json`, add the starter image named by `start_image`, and include any reference images at the paths used in the storyboard.

```text
my-bundle/
  board.json
  starter.png
  refs/
    one.png
```

**Set video length in the storyboard.** Use `"duration": 30` for 30 seconds of playback, or `duration_bars` for a musical length. At 4 generated FPS and 24 output FPS, a 30-second video uses 120 generated frames and plays back 720 frames.

**Limit cloud costs with a maximum runtime.** A 30-second video can take many minutes to generate. Use `--modal-max-render-time 3600` to allow up to 3,600 seconds (one hour) on Modal, including startup. The worker stops when it finishes or reaches the limit. If it reaches the limit first, the video may be incomplete. This limit excludes local rendering, downloads and finishing.

### 3. Preview and render

In the same terminal, set the path to your folder. The first command after that checks the plan. The second asks before starting.

```bash
bundle="$HOME/Videos/my-bundle"
./visualizer render --bundle "$bundle" --check
./visualizer render --bundle "$bundle"
```

Review the target, engine, video length and output folder. For Modal, check the maximum runtime before typing **yes** to upload and start one paid job. Press Enter to cancel. Storage and transfer can cost extra.

The Modal preview compares the **estimated cost of finishing** with **what the worker could cost at your time limit**. If the estimate runs over, the CLI warns you and keeps your limit. [See what the estimate covers](docs/modal.md#understand-the-estimate).

During generation, watch the count of completed source frames. For example, this local run has 60 of 120 frames left at 15 seconds per frame.

```text
Generating 60/120 (50%) | elapsed 16:00 | ~15:00 left | 15.0s/frame
```

Times are minutes and seconds. The estimate updates as frames finish. At 100% the source frames are ready. Wait for local encoding, any storyboard effects and video verification to finish before opening the result.

Each job gets a new folder under `~/Videos/Visualizer` unless you choose another location. Open `finished.mp4` for the clean video or `modulated.mp4` for scheduled post effects.

| For one run | Add to `./visualizer render --bundle "$bundle"` |
| --- | --- |
| Use local ComfyUI | `--local` |
| Use the promoted Modal engine with a 45-minute limit | `--modal --modal-max-render-time 2700` |
| Pin a particular cloud engine | `--release v1.3.0` |
| Choose a new output folder | `--output "$HOME/Videos/take-01"` |

The CLI prepares a manifest in memory. To save a record of the inputs, run `./visualizer check --bundle "$bundle" --create-manifest`. Verify it later with `./visualizer check --bundle "$bundle"`. If a saved manifest exists, the files must still match. Use a fresh folder for edits.

<details>
<summary>Scripts and Windows PowerShell</summary>

Without an interactive terminal, the default command only checks the plan. For automation, `--local --render` starts immediately. **`--modal --render --modal-max-render-time 3600` starts a paid job without prompting.** Supply a runtime limit explicitly for unattended cloud jobs. Older scripts can still use `--seconds`.

On native Windows, [set up Docker validation](docs/rendering.md), activate the Windows Python environment and use `.\visualizer.cmd` with Windows paths.

</details>

For direct control of an individual JSON file, see [the local Python demo](#render-a-unified-storyboard-locally). See [storyboard settings](#storyboard-basics) for resolution, camera movement and Redux references.

## Running on cloud GPUs with Modal

The CLI selects the promoted release by default. Use `--release v1.3.0` to pin this version or `--dev` to try checkout changes. A paid run uploads the files you checked, runs FLUX on an L40S and downloads the generated frames. Your laptop finishes the MP4 with FFmpeg and, if enabled, RIFE. You don't need local ComfyUI or FLUX weights.

### Reconnect after closing the terminal

The original command downloads and finishes the video automatically if you stay connected. Once the worker starts, it can keep running and billing while your laptop is offline. **Keep the output folder.** After a restart, activate your Python environment, return to the checkout and list your jobs.

```bash
./visualizer jobs
```

Copy the ID from the first column. Replace the example below with yours.

```bash
job=abc123def456
./visualizer status "$job"
```

- **Running** — use `./visualizer watch "$job"` for updates. Ctrl+C stops watching and leaves the worker running.
- **Ready to download** — run `./visualizer download "$job"` to verify the source frames and make the video locally. Use this command also if local finishing was interrupted. Avoid running two downloads into the same folder.
- **Video on disk** — open the file in the printed folder.
- **Stopped** — [resume the interrupted render](#resume-an-interrupted-render) to check which frames can be reused.
- **Unknown** — check the original job in Modal before starting anything else.

The `jobs`, `status`, `watch` and `download` commands never launch a worker. You can also use the original output folder in place of an ID. See [finding older jobs](docs/modal.md#find-an-existing-render).

See [Modal setup on Linux](docs/linux.md#use-modal-from-ubuntu), [Windows instructions](docs/modal.md#render-your-video) or [workspace configuration for maintainers](docs/modal.md#configure-github-and-modal).

## Running locally

Use your own GPU and ComfyUI server. No Modal account, GitHub Actions setup or Docker image is required. If your local tools are installed, [skip to generation](#render-a-unified-storyboard-locally).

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
- A complete checkout or extracted release ZIP. Keep the renderer, helper modules, API workflow and sample directories together.

Use the [Linux client environment](docs/linux.md#install-once) for the commands below. ComfyUI runs separately with its own Python and PyTorch installation. To test the client without starting ComfyUI or downloading models, preview the included sample.

```bash
python chain_flux.py --storyboard samples/storyboard_miles_from_mars.json --dry-run --modulate
```

### 2. Install ComfyUI and the six model files

[Install ComfyUI](https://docs.comfy.org/installation) and choose one route below. Install all six files once for the full engine and every bundled storyboard, including Miles From Mars. The weights take about **35.2 GB**. Both routes use the same files.

For direct downloads, sign in to Hugging Face and request access or accept the terms on both [FLUX.1-dev](https://huggingface.co/black-forest-labs/FLUX.1-dev) and [FLUX.1-Redux-dev](https://huggingface.co/black-forest-labs/FLUX.1-Redux-dev). Review the model licenses before use. The release ZIP contains no weights.

#### Option A — Work with templates manually in ComfyUI

1. Start ComfyUI and open [Templates](https://docs.comfy.org/interface/features/template) in the sidebar, or choose **Workflow → Browse Workflow Templates**.
2. Search for **`Redux`** and open **Flux.1 Redux Model** (`flux_redux_model_example`). This template lists all six files in the table below. Use the missing-model prompt to download any you need. If a file is unavailable or requires access, use its direct link below.
3. To create a starter image manually, search for **`Flux.1 Dev`** and open **Flux.1 Dev: Text to Image** (`flux_dev_full_text_to_image`). It shares the four base files. Enter a prompt, run the template and save the image for your storyboard. You can also supply an existing image.
4. Check the filenames and destinations below. If the browser saved files to Downloads, move them into the matching folders. If the templates are missing in your installed version, use Option B.

#### Option B — Run the Python engine with direct downloads

Choose this route if you mainly want to run storyboards. Download each linked file to the indicated folder under **`ComfyUI/models/`**. For Windows portable installations, start at `ComfyUI_windows_portable/ComfyUI/models/`. Create missing folders and keep the filenames unchanged. The links point to the model revisions used by this project.

| Direct Hugging Face download | Folder under `ComfyUI/models/` |
| --- | --- |
| [`flux1-dev.safetensors`](https://huggingface.co/black-forest-labs/FLUX.1-dev/resolve/45d95c497444bbaebe766e1528792fc9158c0c3a/flux1-dev.safetensors?download=true) | `diffusion_models/` |
| [`clip_l.safetensors`](https://huggingface.co/comfyanonymous/flux_text_encoders/resolve/6af2a98e3f615bdfa612fbd85da93d1ed5f69ef5/clip_l.safetensors?download=true) | `text_encoders/` |
| [`t5xxl_fp16.safetensors`](https://huggingface.co/comfyanonymous/flux_text_encoders/resolve/6af2a98e3f615bdfa612fbd85da93d1ed5f69ef5/t5xxl_fp16.safetensors?download=true) | `text_encoders/` |
| [`ae.safetensors`](https://huggingface.co/black-forest-labs/FLUX.1-dev/resolve/45d95c497444bbaebe766e1528792fc9158c0c3a/ae.safetensors?download=true) | `vae/` |
| [`flux1-redux-dev.safetensors`](https://huggingface.co/black-forest-labs/FLUX.1-Redux-dev/resolve/11deb8ffd0f117b9901605b34e2afaf33deb431f/flux1-redux-dev.safetensors?download=true) | `style_models/` |
| [`sigclip_vision_patch14_384.safetensors`](https://huggingface.co/Comfy-Org/sigclip_vision_384/resolve/5421dab31229df19801c8e3af446b5a8bc71a3bc/sigclip_vision_patch14_384.safetensors?download=true) | `clip_vision/` |

Already have models installed? ComfyUI also searches `models/clip/` for the two text encoders and `models/unet/` for the diffusion model. Keep matching files there to avoid duplicate downloads.

The [bundled API workflow](flux-fp16-image-to-image.json) loads the full `flux1-dev.safetensors` with runtime `weight_dtype: fp8_e4m3fn` and the FP16 T5 encoder. An all-in-one FP8 checkpoint or an FP8 T5 file will not match these loader settings.

**After either option**, start or restart ComfyUI and confirm that [the local server](http://127.0.0.1:8188) opens. Keep it running while generating frames. The engine submits its own workflow, so you can close the template without saving or exporting it.

### 3. Install RIFE for neural frame interpolation (optional)

Required when using `interpolation.enabled: true`. Not required for PNG-only generation or the ordinary repeated-frame preview. RIFE is a standalone executable, not a Python package.

Download the [Linux RIFE archive](https://github.com/nihui/rife-ncnn-vulkan/releases) and extract it with the `rife-v4` folder beside the executable. RIFE needs a Vulkan-compatible GPU and driver. In Bash, replace the example directory with your extracted folder.

```bash
export PATH="$HOME/Tools/rife-ncnn-vulkan:$PATH"
command -v rife-ncnn-vulkan
ffmpeg -version
```

Under WSL, you can [use the Windows RIFE executable](docs/linux.md#finish-video-on-the-gpu) if Linux Vulkan only finds a software device. The direct Python commands below use PATH or the storyboard's `interpolation.rife` setting. Only the `visualizer` CLI reads your saved setup defaults.

The example storyboard below enables interpolation. RIFE generates intermediate frames for 24 FPS playback from the 4 FPS render and retains the original generated PNGs. See [Neural interpolation](#neural-interpolation) for configuration details.

## Render a unified storyboard locally

`storyboard_unified_demo.json` is the root starting point. It runs about 30 seconds and uses one timeline for generation and musical modulation. Run these commands from the repository root.

### 1. Choose a starter and generate

Set `start_image` in the storyboard to your image, or pass `--image` for a one-off override. Starter images live in `samples/`. The current demo references the local `samples/eye-closeup-1.png`. If you do not have that image, use the included `samples/fibnacci-brigher-1.png` or an image of your choice. You can also generate a starter in ComfyUI with FLUX text-to-image.

Start ComfyUI at `http://127.0.0.1:8188`, then inspect the plan and render.

```bash
python chain_flux.py --storyboard storyboard_unified_demo.json --dry-run
python chain_flux.py --storyboard storyboard_unified_demo.json
```

For a fresh checkout without the local demo starter, run `python chain_flux.py --storyboard storyboard_unified_demo.json --image samples/fibnacci-brigher-1.png`.

The demo enables adaptive denoise and RIFE interpolation. It writes generated frames and `unified_music_demo/interpolated_24fps.mp4`. Use a new output directory for another render, or pass `--skip-interpolation` to generate without RIFE.

### 2. Apply musical modulation (optional)

Use the same storyboard and the original interpolated MP4. Replace `master.wav` with your audio master or omit `--audio` to use any audio in the input.

```bash
python modulate_video.py unified_music_demo/interpolated_24fps.mp4 --config storyboard_unified_demo.json --audio master.wav --output unified_music_demo/modulated_take2.mp4
```

To generate, interpolate, and modulate in one pass, use `python chain_flux.py --storyboard storyboard_unified_demo.json --modulate --audio master.wav` on a new run. For timing, effect configuration, and legacy formats, see [Unified musical storyboard](#unified-musical-storyboard).

### 3. Upscale the finished video (optional)

Upscale the modulated MP4 or use the interpolated MP4 if you skipped modulation. The default 2× upscale preserves frame rate, frame count, and encoded audio. It requires FFmpeg and ffprobe, CUDA-enabled PyTorch, Spandrel, and the Real-ESRGAN x4plus model. ComfyUI's server can be closed.

Use a Python environment with CUDA-enabled PyTorch and Spandrel. Set the path to your [RealESRGAN_x4plus.pth](https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth) file.

```bash
model="$HOME/ComfyUI/models/upscale_models/RealESRGAN_x4plus.pth"
python -B upscale_video.py unified_music_demo/modulated_take2.mp4 --model "$model"
```

The result is `unified_music_demo/modulated_take2_upscaled_2x.mp4`. Use `--output` to choose a different MP4 path, or `--scale 4` for native model scale. The input must have a constant frame rate, a reported frame count, and MP4-compatible audio. Rerun the same command after an interruption to reuse the adjacent `.upscale-work` directory. Full-length upscaling can take hours.

### Two reference productions

| Storyboard | What to watch for |
| --- | --- |
| [Luminous Seed](samples/storyboard_unified_134bpm.json) | The original 134 BPM production uses timed changes in denoise, blending and color coherence. |
| [Miles From Mars](samples/storyboard_miles_from_mars.json) | This two-minute, 130 BPM example starts with ceramic panels, introduces fractal and iridescent forms, then moves into a desert scene. |

For Miles From Mars, complete [model setup](#2-install-comfyui-and-the-six-model-files) and put RIFE on PATH. The ceramic starter and both Redux images are included. To try different references, change the two `reference_image` paths relative to the storyboard.

Run from the repository root with your own audio. The original soundtrack and rendered video are excluded.

```bash
python chain_flux.py --storyboard samples/storyboard_miles_from_mars.json --modulate --dry-run
python chain_flux.py --storyboard samples/storyboard_miles_from_mars.json --modulate --audio "your-track.mp3"
```

The result is `miles_from_mars_sample/modulated.mp4`. The renderer generates 480 frames at 4 FPS and interpolates to 24 FPS. A luminance match of 0.15 helps retain contrast across the sequence. Pre-FLUX pulses land at bars 3 and 7. The fractal reference runs from bar 5 until bar 7, and the bubbles from bar 9 until bar 11. Both are off before the desert transition and bloom at bar 17.

To fit a different track, set `music.bpm` and `music.offset_seconds` for the first downbeat. Adjust `music.modulations[].every_bars` for recurring accents and move the timeline bars for individual transitions. Bar 1 is the downbeat, so bar 5 follows four complete bars. The sample stays 120 seconds long when tempo changes. Use `duration_bars` in place of `duration` to keep a fixed number of bars.

## Unified musical storyboard

`storyboard_unified_demo.json` is a roughly 30-second demo at 134 BPM. It uses a 17-bar musical grid, an evolving crystalline motif, recurring color accents, and a bloom crescendo. The same timeline entry can change the generation settings and trigger an output effect.

```bash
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

### Using the visualizer CLI

Keep the original output folder and checkout. Run `./visualizer jobs` and replace the example ID below with yours. You can also pass the full output folder path.

```bash
./visualizer resume abc123def456
```

- **Local** — restart ComfyUI first. The renderer checks the saved inputs and continues from the last verified frame in the same folder.
- **Modal still running** — the CLI tells you how to watch the existing worker.
- **Generation finished** — the CLI uses the existing result or the complete set of verified frames. No new worker is needed.
- **Modal stopped partway** — the CLI checks the original inputs, engine and saved frames. Review the frame count and cost before typing **yes**. One new worker gets the original time limit and a separate output folder. Use the new ID for any further recovery.

A new worker incurs an additional charge. Press Enter to cancel. Earlier cloud jobs that saved only PNGs lack the records needed to resume. [More about cloud recovery](docs/modal.md#continue-an-interrupted-render).

### Using the Python renderer directly

For a direct `chain_flux.py` run, repeat the original command with `--resume`, using the same output directory and any original `--workflow`, `--image` and `--server` overrides.

```bash
python chain_flux.py --storyboard storyboard_unified_demo.json --output unified_music_demo --resume
```

Keep `checkpoint.json`, the hidden `.checkpoint` directory, `workflow.json`, `plan.json`, `starter.png` and the generated frames together. Check the `version` in `checkpoint.json` for additional requirements.

- Version 2 runs also require `run_config.json`. If the starter was originally local, retain the exact original file at the same source path. A missing file or changed bytes prevent recovery, even if re-encoding preserved every pixel. Keep the original resolution setting, including whether it was omitted.
- Historical version 1 runs can resume without `run_config.json` when `resolution` is omitted. An available local starter is checked against the saved pixels.

The saved `starter.png` supplies the pixels during recovery. V5 verifies the PNGs and their checksums, restores the last frame and active palette, then continues with the original per-frame seed, storyboard settings and effective denoise. Resume checks the workflow, effective plan, timing, adaptive denoise settings, server URL and starter source. Use the same models and ComfyUI environment for visual continuity.

To resume an existing checkpoint created before the root cleanup, use that run's archived storyboard and workflow so their original configuration remains available:

```bash
python chain_flux.py --storyboard old_run/storyboard.json --workflow old_run/workflow.json --output old_run --resume
```

If the last frame has a valid staged PNG, resume publishes it and continues. If the last tracked frame is invalid, resume preserves the damaged artifacts under `.checkpoint` and regenerates that frame. A gap or invalid frame before later outputs stops resume so the dependent frames are preserved. An existing PNG without a checkpoint record also stops resume. Legacy render directories without checkpoints can still be used with standalone interpolation.

### Retry interpolation independently

Run the standalone interpolator against the completed render directory. It uses the saved generation and output rates by default. For custom settings, pass the original `--model`, `--crf` or `--rife` options as needed. If RIFE is unavailable during generation, use `--skip-interpolation` on the renderer and run interpolation later.

```bash
python interpolate_frames.py unified_music_demo --model rife-v4 --crf 17
```

An interpolation retry uses a new output name when a previous attempt left files. Generated PNGs and prior videos are preserved. Checkpointed runs must have a complete, verified frame sequence before interpolation can begin.

### Verify checkpoint behavior

```bash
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
| `denoise` | Img2img transformation strength, 0–1; higher allows more radical reinterpretation |
| `feedback_blend` | Fraction of the new FLUX image incorporated, 0–1 (default 1); higher accepts more new information |
| `color_coherence` | Chroma matching strength, 0–1 (default 0); higher pulls colors more strongly toward the active reference |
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

### Optional storyboard resolution

Add a top-level `resolution` object alongside `start_image` to choose the starter dimensions in pixels. For example, merge these fields into your existing storyboard.

```json
{
  "start_image": "samples/my-starter.png",
  "resolution": {
    "width": 1024,
    "height": 576,
    "allow_upscale": false
  }
}
```

- **Existing storyboards** can omit `resolution`. The renderer converts the starter to RGB, rounds each dimension down to a multiple of 16 and applies the original centered Lanczos fit. This can crop edges slightly.
- **Explicit sizing** requires positive JSON integers for both dimensions, each divisible by 16. The requested aspect ratio must match the original image exactly, including when using `--image`. Invalid settings and aspect mismatches raise errors. Explicit sizing never rounds or crops.
- **Native and smaller sizes** preserve native RGB pixels or use Lanczos downsampling. A 1536 × 864 starter can use `width` 1536 and `height` 864 unchanged, or the 1024 × 576 example above. Both are 16:9.
- **Larger sizes** require `"allow_upscale": true` inside `resolution`. This optional boolean defaults to `false`. Upscaling uses Lanczos and emits a warning because enlarging the starter cannot recover missing detail.

Use an engine version that supports `resolution`. The renderer keeps the effective dimensions through recursive generation and checks them during checkpoint recovery. Larger images can require more GPU memory and render time. A dry run validates the settings, while aspect ratio and upscaling checks require opening the starter.

See [storyboard sizing and timing](docs/storyboards.md) for a matched pair of examples.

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

Redux adds a visual reference alongside the text prompt. The camera-transformed previous frame still supplies the starting image. The engine loads the vision encoder and style model from [setup step 2](#2-install-comfyui-and-the-six-model-files) only while a reference is active. See [how the workflow changes](#how-redux-changes-the-comfyui-workflow).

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

```bash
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

Install the Python dependencies with `python -m pip install -r requirements-linux.txt`. The modulation stage uses NumPy and OpenCV, and requires FFmpeg with H.264 encoding on PATH. ComfyUI and RIFE are unnecessary once you have the input MP4.

```bash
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

```bash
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

A direct `chain_flux.py` run saves `starter.png`, `plan.json`, zero-indexed `frame_000000.png` onward, and `color_reference_XXXXXX.png` snapshots when reference events occur. FFmpeg produces `preview.mp4` if installed. ComfyUI also retains uploaded inputs and its raw generated outputs; monitor disk usage during long runs.

- No zoom-out or arbitrary external palette reference events yet.
- GPU inference is not guaranteed to be bitwise reproducible across environments.
- Repeated generation can accumulate artifacts; high denoise/blend settings may destabilize the scene.

The renderer also saves `storyboard.json`, `workflow.json`, `run_config.json` and checkpoint metadata, and records requested/effective denoise in the plan when adaptive denoise is enabled. Keep experiment storyboards, starter images, plans and representative frames for reproducibility. Do not commit model weights, private images or large render directories. Only publish media you have permission to distribute.

### Troubleshooting

- For a ComfyUI connection or inference error, check the server address, terminal output and required model filenames. After resolving the error, follow the [resume instructions](#resume-an-interrupted-render) for your command.
- If RIFE or FFmpeg fails, keep the generated PNGs and retry interpolation separately. For generation without RIFE, pass `--skip-interpolation`.
- If resume reports an incompatible configuration, restore the original settings or start a new output directory. A missing or corrupt frame before later completed frames requires recovering the exact original frame before continuing.
- Musical modulation assumes a constant frame rate and an audio master aligned to video time zero. Review the event schedule with `--dry-run` before encoding.

The release package contains source, setup documentation, the ComfyUI API workflow, and example configurations. Choose a sample starter or supply your own image and audio. Download the required models and tools separately and review their terms before use. The FLUX.1-dev model is distributed under the [FLUX.1-dev Non-Commercial License](https://huggingface.co/black-forest-labs/FLUX.1-dev/blob/main/LICENSE.md). RIFE NCNN Vulkan's source license is [MIT](https://github.com/nihui/rife-ncnn-vulkan/blob/master/LICENSE).

## Roadmap

See the [GitHub issue backlog](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues) for guided setup, starter/palette validation, long-duration validation, expanded storyboard documentation and a visual preset gallery with a conceptual stability map.

## Optional engineering intake

The repository owner opens an issue with an **Acceptance criteria** heading and unchecked Markdown checklist items. Applying `autonomous` can immediately spend one planning slot, create a task branch and open a draft PR. Keep private media, credentials and sensitive URLs out of public issues, comments and tracked files.

For a free steering credential check, run **Review engineering plans** on main with **check** selected. See [owner reply recovery](https://github.com/bmantoni/autonomous-engineering/blob/8336ccd0d3cadeb4cdd0ab48f272ce82187903dd/REUSABLE.md#retry-an-owner-reply) for an unchanged owner comment rejected before reservation or recorded as a clarification. The review limit is 10,000 characters per comment.

For a free planning credential check, manually run **Engineering intake** on main with an issue number and **Check planner credential availability only** selected. This tests secret availability without using the provider. The `engineering-planner` environment must allow only main and hold `OPENAI_API_KEY`. Set [AUTONOMY_BUDGET](https://github.com/bmantoni/autonomous-engineering/blob/8336ccd0d3cadeb4cdd0ab48f272ce82187903dd/BUDGET.md) at repository scope. Check reservations on the `autonomy-budget/ledger` branch. Removing the variable disables new reservations.

### Review a proposed plan

Review the proposed files, independent checks and limits. Reply on the draft with a new top-level owner comment. For example, “Let's do the first two milestones” can start paid work immediately. “Pause” and “Yes, continue” control approved work. Free-form answers and lists use the same interpreter. A manual retry consumes one steering slot. Even a partial answer can trigger one additional replanning slot before approval. Use **reconsider** on a paused draft with recorded answers to spend one planning slot directly. Check the recommendations and human handoffs before approving any work. Each worker reserves one slot. Keep the original issue open, unchanged and labeled. Inspect the tracker and ledger after an interruption. Never blindly retry a paid attempt.

The [verification policy](.engineering/verification.json) sets a repository-wide ceiling on file edits. A worker also needs a separate approved task covering those exact files. [Release and Modal coverage](docs/project-context.md#release-and-modal-verification) includes offline packaging, release, private-input and simulated worker tests. The owner manages GitHub workflows separately. Neither a policy change nor a passing test permits deployment, spending or merge.

Before merging release work, run the full suite on a machine with Git, Pillow, NumPy, OpenCV, FFmpeg and FFprobe. The registry concurrency test uses disposable local repositories. It requires a Git executable and runs separately if the offline image lacks one.

```sh
python -B -m unittest discover -s tests -t .
python -B -m unittest tests.test_engine_releases.Releases.test_real_git_concurrent_publish_and_stale_candidate
```

### Project operation for the offline preview

[Project operation](.github/workflows/project-operation.yml) supports `check-recursive-preview`. It uses the public baseline with simulated generation and FFmpeg. An independent runner checks the JSON report. The artifact is retained for seven days. No private inputs, provider credentials or GPU are needed.

For a verified draft at the operation boundary, enter the exact draft SHA in **Project operation** on main. Leave the candidate blank only for a task on main. Follow the [owner preview and approval procedure](https://github.com/bmantoni/autonomous-engineering/blob/f5f0c81feb1672b75f0d781d5e9f65f7807aa50b/OPERATIONS.md). Use parameters `{}` and a Unix expiry within 24 hours. Confirm both revisions, one unit, 120 seconds and zero provider cost before approving the digest. One candidate claim is allowed per issue, operation and revision pair. Inspect the receipt before recovery. [Modal workflows](deploy/proof/releases.md) retain separate approvals.

## Offline recursive preview check

A **proof** is a short, controlled test that checks whether an engine build can run a known storyboard. The offline check uses simulated frames. The private Modal workflow can run four frames on a GPU to verify model loading, generation and output. These checks validate the pipeline. Artistic review still requires playback. You can skip them when rendering your own video.

With Python 3.11 or newer, Pillow, FFmpeg with libx264 and ffprobe installed, run `python -m unittest discover -s tests -p test_recursive_preview.py -v` from the repository root. Check that the video test ran, as it skips when the executables are missing. The fixture supplies four synthetic generation results, validates feedback and decodes a temporary one-second preview. No ComfyUI server or GPU is needed.

Run `python -B tools/check_proof.py` to verify the [baseline storyboard](samples/storyboard_modal_proof.json) from HEAD, starter hashes, simulated prompts and decoded video. A normal checkout contains all required inputs.

## Updating autonomous-engineering

Run `python -m unittest tests.test_ae_adoption` for local integration checks. Only Linux runs the full no-skips verification profile. Other hosts report that subtest as skipped.

The [installation record](.engineering/ae.json) tracks the two [standard callers](https://github.com/bmantoni/autonomous-engineering/blob/4d0adda1e1e11afd77543052e41105e55840e89f/REUSABLE.md). From the trusted AE checkout, run `python -B -m autonomous.adopt check ../project --revision FULL_SHA` with this checkout as the target. Review changes to permissions, pins, budget handling and dependencies. Use `upgrade` with the same arguments, check again and submit both callers and the installation record together. Keep task-specific policy in project files. Use the previous reviewed SHA to roll back.

Review the project operation workflow separately. It uses the local runner path only. Allow the pinned checkout, Codex and setup-node actions and both artifact actions listed in the workflow. Keep Actions PR creation enabled. Preserve the ledger and task branches.

### Review and check a task draft before merging

For an independent source review, use **Review engineering plans** on main and select **code-review**. Supply the task PR number and full draft SHA. The reviewer uses one AUTONOMY_BUDGET slot and posts an advisory comment.

For the public recursive preview, use **Project operation** on main with the tracked issue number, the full draft SHA in `candidate_sha`, `check-recursive-preview`, parameters `{}`, an expiry within 24 hours and approval `preview`. Inspect the main SHA, candidate SHA, one-unit limit, 120-second timeout and zero provider cost. Only the owner may authorize execution by dispatching those exact inputs with the returned digest.

The isolated check uses the public fixture and simulated inference. It retains a small JSON report. It cannot access private inputs, deploy or promote an engine, use a GPU or merge the draft. Leaving the candidate SHA blank selects the existing main-only path.
