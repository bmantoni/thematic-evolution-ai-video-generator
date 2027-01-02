# Hybrid models and dependencies

For the usual setup, install **discovery** in local ComfyUI and **ranking** in the Python environment that runs the CLI. The Modal worker holds the animation models. Only install those on your own machine if you want to animate locally. Planning and cost previews need no weights.

## Check an installation

Run these commands in Bash from the project root. Activate the [Linux or WSL environment](linux.md#install-once) first. The first command lists the files and disk space for each stage. The next two check installed files. Replace the example path with the actual ComfyUI models directory.

```bash
./visualizer models
./visualizer models discovery --check /path/to/ComfyUI/models
./visualizer models ranking --check
```

If ComfyUI runs on Windows, use a WSL path such as `/mnt/c/ComfyUI/models`. Ranking checks the active Python environment by default. If you use two environments, activate the one where you installed CLIP or supply its `share/visualizer/clip-b32-v1` directory after `--check`.

The check reads the files, compares their SHA-256 values and exits with a nonzero status for missing or mismatched files. It never starts ComfyUI, downloads, repairs or contacts Modal. Reading tens of GB can take a few minutes. Normal previews skip this scan.

## Client dependencies

For a **single v2 client** with local ranking and Modal support, run the following in the activated Python 3.12 environment. The first line installs the Python dependencies. The second downloads the CPU matcher. GPU dependencies belong in ComfyUI's own environment.

```bash
python -m pip install -r requirements-hybrid.txt
python -m tools.scene_readiness install
```

For separate clients, start with [the Linux requirements](../requirements-linux.txt) in each. Add [the ranking requirements](../requirements-scenes.txt) and install the CPU matcher only where you rank. Add the Modal SDK version in [the combined requirements](../requirements-hybrid.txt) only where you submit shots. Install FFmpeg and FFprobe for assembly. Follow the [CLI guide](hybrid-cli.md#choose-your-setup) for provider setup.

## Discovery

### Install ComfyUI

If you already use ComfyUI, keep that installation. The tested version is [0.46.0](https://github.com/Comfy-Org/ComfyUI/tree/a277b5bf213e8a44fa34817b7770b54f86ef4cea). Otherwise, choose one path.

- **Linux or WSL with GPU access.** Follow the [ComfyUI manual installation guide](https://docs.comfy.org/installation/manual_install) for the PyTorch build that matches your GPU. Use a separate terminal and Python environment for ComfyUI. The commands below download the tested revision. Stop after activating the environment, install PyTorch as directed, then run the second block.
- **Windows with the CLI in WSL.** Download and extract [ComfyUI Portable](https://docs.comfy.org/installation/comfyui_portable_windows). Skip both Linux blocks. Put the models under the extracted `ComfyUI/models/` and use the launcher for your GPU, such as `run_nvidia_gpu.bat`. Use a short Windows project folder and [collect in Windows, then rank in WSL](hybrid-cli.md#find-and-review-the-next-destination).

Run once in Bash for a **new Linux installation**.

```bash
git clone https://github.com/Comfy-Org/ComfyUI.git "$HOME/ComfyUI"
cd "$HOME/ComfyUI"
git checkout --detach a277b5bf213e8a44fa34817b7770b54f86ef4cea
python3 -m venv .venv
source .venv/bin/activate
```

After installing PyTorch, run the first line once. Start the server with the second line after downloading the files below. In future sessions, return to this folder and activate its environment before starting the server.

```bash
python -m pip install -r requirements.txt
python main.py --listen 127.0.0.1 --port 8188
```

Leave ComfyUI running. Open [the local interface](http://127.0.0.1:8188) to confirm it starts. Return to your **visualizer terminal** for the CLI commands. The engine sends the workflow to ComfyUI automatically.

### Download the discovery files

Use Z-Image **Base** in ComfyUI. Download each linked file into the indicated folder under `ComfyUI/models/` and restart ComfyUI. The three files occupy 20.69 GB on disk. This is separate from GPU memory.

| File in ComfyUI | Purpose |
| --- | --- |
| [diffusion_models/z_image_bf16.safetensors](https://huggingface.co/Comfy-Org/Z-Image/blob/94d47a468ec820d29a5dc09d4642539d76d49542/split_files/diffusion_models/z_image_bf16.safetensors) | Generate candidate stills from the previous image and prompt. |
| [text_encoders/qwen_3_4b.safetensors](https://huggingface.co/Comfy-Org/Z-Image/blob/94d47a468ec820d29a5dc09d4642539d76d49542/split_files/text_encoders/qwen_3_4b.safetensors) | Encode the text prompt. |
| [vae/ae.safetensors](https://huggingface.co/Comfy-Org/Z-Image/blob/94d47a468ec820d29a5dc09d4642539d76d49542/split_files/vae/ae.safetensors) | Convert pixels to and from the model's latent representation. |

The CPU matcher adds about 156 MB for two [CLIP encoders and a tokenizer](https://huggingface.co/Xenova/clip-vit-base-patch32/tree/6b7c523703ae26e39be4b03774966f8571c7f523). It scores candidates against the intended scene.

**Optional image references.** The public wolf storyboard needs no extra nodes. For a secondary reference, the tested [Untwisting RoPE extension](https://github.com/BigStationW/ComfyUi-Untwisting-RoPE/tree/99e4c57d515c62d31c233edc9a85d2cc78ac52b9) provides both RFInversion and UntwistingRoPE without additional weights. Check that extension with `./visualizer models reference --check /path/to/ComfyUI/custom_nodes/ComfyUi-Untwisting-RoPE`. This compares the pinned Python sources, license and package metadata with normalized line endings. It does not inspect other files or prove that the nodes loaded.

## Modal setup

Skip this section for local animation. To submit shots from Linux or WSL, use the **same terminal and Python environment** that will run `./visualizer`. Create a [Modal account](https://modal.com/), set a spending limit and [sign in](https://modal.com/docs/reference/cli/token). The combined client requirements include the Modal SDK.

```bash
modal token new --expires-in 12h
modal environment list
```

Complete the browser sign-in for the workspace containing the animation resources. Renew the token the same way when needed. Never put credentials in a storyboard or commit them.

**New workspace?** An administrator can create the [environment](https://modal.com/docs/guide/environments) once with `modal environment create visualizer-dev`. An empty environment still needs the `visualizer-custom` app, a verified LTX volume and a compatible ComfyUI image. The current GitHub provisioning workflow sets up v1 only. [Hybrid provisioning is in progress](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/157). Until then, use an existing hybrid workspace or local animation.

**Ready workspace.** Ask the operator for the tested image ID. Replace the placeholder below and change the environment name if needed. Run these exports in each new terminal.

```bash
export MODAL_ENVIRONMENT=visualizer-dev
export VISUALIZER_LTX_IMAGE=im-YOUR-IMAGE-ID
./visualizer produce samples/porcelain-passage.json --through 4
```

The last line previews cost offline. It cannot validate your credentials or the remote installation. [Explicitly authorize a shot](../README.md#animate-one-shot-on-modal) only when ready.

## Animation

[Modal animation](hybrid-cli.md#start-only-the-shots-you-chose) currently requires an existing hybrid workspace. The v1 provisioning workflow installs a different set of models. For **optional local animation**, use the following files under `ComfyUI/models/` and run `./visualizer models animation --check /path/to/ComfyUI/models`. The three files occupy 39.98 GB on disk.

| File in ComfyUI | Purpose |
| --- | --- |
| [checkpoints/ltx-2.3-22b-distilled-fp8.safetensors](https://huggingface.co/Lightricks/LTX-2.3-fp8/blob/91eda216f820e5ecb3d17dc9fe3b7cdaf56b587d/ltx-2.3-22b-distilled-fp8.safetensors) | Animate the shot from image guides. |
| [text_encoders/gemma_3_12B_it_fp4_mixed.safetensors](https://huggingface.co/Comfy-Org/ltx-2/blob/ccde4ba417d7900669fd56dd292a883cee11ff37/split_files/text_encoders/gemma_3_12B_it_fp4_mixed.safetensors) | Encode motion prompts. |
| [latent_upscale_models/ltx-2.3-spatial-upscaler-x2-1.1.safetensors](https://huggingface.co/Lightricks/LTX-2.3/blob/c1521179de480464f366a98a9d9b2acc4cc097b9/ltx-2.3-spatial-upscaler-x2-1.1.safetensors) | Increase spatial resolution before refinement. |

**Optional finishing.** For [interpolated edits](hybrid-cli.md#finish-a-whole-film-automatically), use RIFE 4.6. Run `./visualizer models finishing --check /path/to/rife-ncnn-vulkan` on the folder containing `rife-v4.6/`. This checks the two model files against the observed [20221029 Windows package](https://github.com/nihui/rife-ncnn-vulkan/releases/tag/20221029). Executables vary by platform and are outside this check.

## Sources and terms

The [versioned inventory](../tools/hybrid/models.json) records sources, revisions, sizes and checksums. A match establishes file identity. Keep download receipts separately when the origin of a particular copy matters.

### Running the engine

- **Stills.** [Z-Image](https://huggingface.co/Tongyi-MAI/Z-Image), [Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B) and the [Comfy-Org export](https://huggingface.co/Comfy-Org/Z-Image/tree/94d47a468ec820d29a5dc09d4642539d76d49542) list Apache 2.0. The [CLIP export](https://huggingface.co/Xenova/clip-vit-base-patch32) and [reference extension](https://github.com/BigStationW/ComfyUi-Untwisting-RoPE/blob/99e4c57d515c62d31c233edc9a85d2cc78ac52b9/LICENSE) list MIT.
- **Shared autoencoder.** The installed 335,304,388-byte VAE matches the pinned Z-Image export and the `ae.safetensors` entry in [Black Forest Labs' pinned metadata](https://huggingface.co/api/models/black-forest-labs/FLUX.1-schnell/revision/169573f54945f633efbe126a40a5676b4228363c?blobs=true) for [Apache-2.0 FLUX.1 Schnell](https://huggingface.co/black-forest-labs/FLUX.1-schnell). The v1 inventory has the same digest. The original local download source is unknown. For a fresh installation, use the pinned Z-Image file above. It preserves the tested bytes without requiring a Dev checkpoint.
- **Animation.** The [checkpoint](https://huggingface.co/Lightricks/LTX-2.3-fp8) and [upscaler](https://huggingface.co/Lightricks/LTX-2.3) point to the [LTX-2 Community License](https://github.com/Lightricks/LTX-2/blob/main/LICENSE-2). Check the use restrictions in Attachment A. Section 2 requires entities with annual revenue of at least USD 10 million to obtain a paid license. Review the [Gemma terms](https://ai.google.dev/gemma/terms) for the encoder as well.

### Distributing a release

Ship the source, public examples and inventory. Leave third-party weights, extensions, binaries and environments out of the ZIP. Before bundling any of them, verify the rights for each exact export and include applicable licenses, attribution, notices and source obligations. See the [Apache 2.0 conditions](https://www.apache.org/licenses/LICENSE-2.0), [tested ComfyUI build](https://github.com/Comfy-Org/ComfyUI/blob/a277b5bf213e8a44fa34817b7770b54f86ef4cea/LICENSE), [FFmpeg build considerations](https://ffmpeg.org/legal.html) and [RIFE executable license](https://github.com/nihui/rife-ncnn-vulkan/blob/master/LICENSE). We have not confirmed separate redistribution or hosting rights for the RIFE weights.

### Offering a hosted service

A private render does not establish permission to offer a service to customers. [LTX section 3](https://github.com/Lightricks/LTX-2/blob/main/LICENSE-2) covers remote access and includes enforceable downstream use restrictions and notices. [Gemma section 3.1](https://ai.google.dev/gemma/terms) covers distribution, including hosted services. Resolve the [mixed-precision Gemma export](https://huggingface.co/Comfy-Org/ltx-2) terms with its publisher before redistribution or hosting. Its community-license label and linked code license give different signals. Review the exact deployment, customer terms and remaining software and weight rights before launch.
