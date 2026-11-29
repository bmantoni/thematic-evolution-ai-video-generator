# Thematic Evolution AI Video Generator

An experimental, storyboard-driven renderer for psychedelic visuals, recursive fractal worlds and generative infinite zoom. It combines deterministic camera transforms with FLUX image-to-image generation through a local ComfyUI server. Each processed frame becomes the input to the next iteration.

**Status:** Pre-V1 development baseline (`chain_flux_v3.py`). Controlled thematic transitions and stable zoom have been demonstrated in local experiments. Neural frame interpolation, checkpoint/resume and longer-duration validation remain planned.

## Setup

### 1. Prerequisites

- Python 3.12 (the development environment).
- A working local [ComfyUI](https://github.com/comfyanonymous/ComfyUI) installation with FLUX support and a compatible GPU. Development has used an NVIDIA RTX 5070 Ti Laptop GPU with 12 GB VRAM; performance depends on memory, resolution and offloading.
- [FFmpeg](https://ffmpeg.org/download.html) on PATH for MP4 previews (optional for PNG-only rendering).
- The repository files `chain_flux_v3.py`, `flux-fp16-image-to-image.json`, `requirements.txt` and a storyboard JSON.

Install the renderer's Python dependency from the repository directory (PowerShell):

```powershell
python -m pip install -r requirements.txt
ffmpeg -version
```

ComfyUI has its own Python/PyTorch environment; these requirements are for the standalone renderer only. No separate PyTorch installation is required by the renderer.

### 2. Install FLUX model files in ComfyUI

The supplied API workflow expects these exact filenames, using the usual ComfyUI model directories:

| File | Directory under ComfyUI |
| --- | --- |
| `flux1-dev.safetensors` | `models/diffusion_models/` (or legacy `models/unet/`) |
| `clip_l.safetensors` | `models/text_encoders/` (or legacy `models/clip/`) |
| `t5xxl_fp16.safetensors` | `models/text_encoders/` (or legacy `models/clip/`) |
| `ae.safetensors` | `models/vae/` |

Obtain the weights from their legitimate distributors, such as the [FLUX.1-dev model repository](https://huggingface.co/black-forest-labs/FLUX.1-dev) and [ComfyUI FLUX text encoders](https://huggingface.co/comfyanonymous/flux_text_encoders). Review the applicable model licenses before use or distribution. Model weights are not included here.

The workflow loads FLUX.1-dev with runtime `weight_dtype: fp8_e4m3fn`, despite the workflow filename containing `fp16`. It uses the FP16 T5 encoder. The Python renderer expects the supplied API graph's node IDs; do not replace it with an arbitrary UI-format workflow.

### 3. Start ComfyUI and choose a starter image

Launch ComfyUI normally and leave it running at `http://127.0.0.1:8188`. For Windows portable installations, use the appropriate NVIDIA launch script. Open the address in a browser to confirm the server is running.

Choose an RGB-compatible starter image. Set `start_image` in the storyboard to its local path, a path relative to the storyboard, or a filename in ComfyUI's input directory. The example below assumes `starter.png` is available. The renderer fits the image to dimensions divisible by 16.

## Quick start

Save the following as `storyboard_flux.json` (or use an existing experiment storyboard):

```json
{
  "start_image": "starter.png",
  "duration": 10,
  "output": "stable_zoom_test",
  "generation_fps": 4,
  "output_fps": 24,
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

Inspect the generation plan, then render:

```powershell
python chain_flux_v3.py --storyboard storyboard_flux.json --dry-run
python chain_flux_v3.py --storyboard storyboard_flux.json
```

The output directory must not already exist. Use a new output name for each experiment, or override it with `--output`. Other options are `--image`, `--workflow` and `--server`. Run `python chain_flux_v3.py --help` for the CLI reference.

A ten-second render at 4 generation FPS produces 40 generated PNG frames. If FFmpeg is available, the script also produces a 24 FPS `preview.mp4` using repeated frames, not neural interpolation.

## Storyboard basics

Timeline events take effect at the first generated frame at or after their timestamp. Ordinary settings persist until changed; transitions are step changes, not ramps. `color_reference` is a one-shot event.

| Setting | Meaning |
| --- | --- |
| `duration` | Total duration in seconds |
| `generation_fps` | AI-generated frames per second (default 4) |
| `output_fps` | Preview FPS (default 24) |
| `seconds` | Timeline event timestamp |
| `prompt` | Description of desired visual structures |
| `zoom` | Per-frame centered zoom factor, at least 1 (default 1.015) |
| `rotation` | Per-frame rotation in degrees (default 0) |
| `denoise` | Img2img transformation strength, 0–1 |
| `feedback_blend` | Fraction of generated image incorporated, 0–1 (default 1) |
| `color_coherence` | Chroma matching strength, 0–1 (default 0) |
| `color_reference` | `current` captures latest completed frame; `original` restores starter |
| `seed` | Unsigned 64-bit base seed |
| `seed_mode` | `fixed` (default), `increment`, or deterministic per-frame `random` |
| `steps`, `cfg`, `sampler_name`, `scheduler` | ComfyUI sampler controls; defaults inherited from workflow |

The supplied workflow defaults to 20 steps, CFG 1, Euler sampler, simple scheduler and denoise 0.3. Changing generation FPS also changes the number of zoom and diffusion iterations per second.

## How it works

1. Python applies a centered affine zoom/rotation with reflected padding to the previous processed frame.
2. The transformed image is uploaded to ComfyUI and processed through FLUX img2img using the active storyboard settings.
3. Pillow blends the transformed input and generated output: `mixed = (1 - blend) * transformed + blend * generated`.
4. If color coherence is enabled, the mixed image is converted to YCbCr. Each chroma channel is histogram-matched independently toward the active reference using a cumulative-distribution lookup table, interpolated by the coherence strength. Y is left unchanged in YCbCr; RGB conversion and clipping can affect the final colors. This is statistical palette control, not per-pixel color matching or a geometric constraint.
5. The corrected RGB frame is saved and becomes the next iteration's input.

Lower denoise and lower feedback blend generally favor stability. Higher values permit more radical evolution. A stable experimental baseline is denoise 0.30, blend 0.50, coherence 0.80 and random seed mode. Results depend on the starter, prompt, model and other settings; this is not a universal guarantee.

## Outputs and limitations

Each run saves `starter.png`, `plan.json`, zero-indexed `frame_000000.png` onward, and `color_reference_XXXXXX.png` snapshots when reference events occur. FFmpeg produces `preview.mp4` if installed. ComfyUI also retains uploaded inputs and its raw generated outputs; monitor disk usage during long runs.

- No neural frame interpolation or resume support yet.
- No zoom-out or arbitrary external palette reference events yet.
- GPU inference is not guaranteed to be bitwise reproducible across environments.
- Repeated generation can accumulate artifacts; high denoise/blend settings may destabilize the scene.

Keep experiment storyboards, starter images, plans and representative frames for reproducibility. Do not commit model weights, private images or large render directories. Only publish media you have permission to distribute.

## Roadmap

See the [GitHub issue backlog](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues) for RIFE interpolation, long-duration validation, checkpoint/resume, expanded storyboard documentation and a visual preset gallery with a conceptual stability map.
