# Running on cloud GPUs with Modal

[Back to the README](../README.md) · [Local rendering](../README.md#running-locally) · [Storyboard settings](../README.md#storyboard-basics)

## Render your video

Start here if you have access to the project's `visualizer-dev` workspace. You'll get `finished.mp4` in the output folder you choose. Modal generates the source frames. Your computer downloads them and creates the video. Keep the laptop awake and the terminal open until verification finishes.

### 1. Set up your laptop

Follow [Check your storyboard and images](rendering.md) first. Keep Docker Desktop running. You also need Python 3.12, FFmpeg and FFprobe on your PATH. For smooth motion with interpolation enabled, [install RIFE with its rife-v4 model](../README.md#running-locally).

Open PowerShell in the repository folder. Run these commands once to install the client outside your project and media folders.

```powershell
python -m venv "$HOME\.modal-render-env"
& "$HOME\.modal-render-env\Scripts\python.exe" -m pip install "modal==1.7.0" "Pillow==13.0.0"
```

If you haven't signed in or your token has expired, run this command and approve the sign-in in your browser. Select the workspace with the engine and models. Keep credentials out of your storyboard and GitHub.

```powershell
& "$HOME\.modal-render-env\Scripts\modal.exe" token new --expires-in 12h
```

### 2. Choose your folders and check the settings

In the same PowerShell window, set these paths for your video. Use an existing bundle containing `manifest.json` and a **new** output folder outside the repository. Replace the RIFE path with the one on your computer. You can omit `--rife $rife` when RIFE is on PATH or interpolation is off.

```powershell
$python = "$HOME\.modal-render-env\Scripts\python.exe"
$bundle = 'C:\Private\bundle'
$output = 'C:\Private\video-01'
$rife = 'C:\Tools\rife-ncnn-vulkan\rife-ncnn-vulkan.exe'
& $python -m tools.cloud_render --bundle $bundle --output $output --rife $rife
```

Check the printed resolution, duration and frame count. This check runs locally. A 30-second storyboard at 4 generated FPS and 24 output FPS with interpolation should show 120 generated frames and 720 video frames.

### 3. Start one paid render

Check your [Modal pricing](https://modal.com/pricing) and account limit first. The command below permits one L40S for up to 3,600 seconds including startup. Lower `--seconds` to shorten the limit. It limits time, not your exact bill. Storage and downloads may incur additional charges. The command never retries a paid job automatically.

```powershell
& $python -m tools.cloud_render --bundle $bundle --output $output --rife $rife --render --seconds 3600
```

Watch for the upload confirmation and frame numbers. After the GPU stops, allow time for the download, local interpolation and encoding. Open `finished.mp4` after the terminal reports the verified frame count. The source PNGs remain in your output folder.

### Retrieve a completed job

If the download or local processing failed, keep the original output folder and `request.json`. Restore the PowerShell variables above if you opened a new terminal. This command retrieves the original result and finishes it locally. It never starts a GPU.

```powershell
& $python -m tools.cloud_render --retrieve --output $output --rife $rife
```

If generation itself stopped, check the sandbox in Modal before deciding whether to start another paid job. This command cannot resume partially generated work. A new render requires a new output folder.

**Privacy and storage** — Inputs remain in the workspace Volume `visualizer-private-inputs`. Frames and the download archive remain in `visualizer-proof-outputs-39`. The `id` in your local `request.json` identifies both folders. Anyone with access to those Volumes may see them. There is no automatic deletion.

## For maintainers

The command uses the existing Redux image and a snapshot of the renderer from your checkout. Run it from a trusted checkout. It leaves the default release unchanged. The GitHub Actions workflow below runs included examples only.

## Configure GitHub and Modal

These workflows are configured for `bmantoni/thematic-evolution-ai-video-generator` and its owner. A fork needs its own reviewed owner checks, image and storage configuration. The transfer and baseline release reference existing image IDs in this workspace. Creating empty resources in another workspace alone will not bootstrap it.

1. In Modal, select the workspace with the engine images. Create or select the `visualizer-dev` environment. Check the spending limit and private storage access before provisioning.
2. Accept the terms for [FLUX.1-dev](https://huggingface.co/black-forest-labs/FLUX.1-dev) and [FLUX.1 Redux](https://huggingface.co/black-forest-labs/FLUX.1-Redux-dev). Give a Hugging Face read token access to both repositories.
3. In GitHub repository settings, create or select the `modal-dev` environment. Restrict deployment to `main`. Configure the credentials below. Keep values out of source files, workflow inputs and logs.

| Where | Name | Purpose |
| --- | --- | --- |
| GitHub environment `modal-dev` | `MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET` | Store the two parts of the Modal API token as separate environment secrets. GitHub runs the Modal client. |
| Modal environment `visualizer-dev` | Secret named `huggingface` containing `HF_TOKEN` | Allows the transfer workers to read gated weights directly. |
| GitHub workflow environment variable | `MODAL_ENVIRONMENT` | Already set to `visualizer-dev` in the workflows. No laptop environment variable is needed. |

GitHub Actions must be able to run the pinned actions and write release metadata to the `engine-releases` branch. Keep branch writes restricted to trusted automation. See [release registration](../deploy/proof/releases.md#register-or-promote-an-engine).

## Provision model weights

Do this once for the [base inventory](../.engineering/model-sources.json) and [Redux inventory](../.engineering/redux-model-sources.json). If both inventories are already verified, skip to deployment.

1. In `visualizer-dev`, create the dedicated private v2 Volume `visualizer-proof-models-39` if absent. Leave it empty. The transfer can create the separate Redux Volume.
2. In GitHub, copy the full commit SHA of the reviewed tip of `main`. Open **Actions → Provision model weights → Run workflow** on `main`. Enter that SHA and confirm access, cost limits and the transfer after reviewing them.
3. Two CPU workers download six files (about 35 GB) directly from Hugging Face. Check both verification receipts and confirm the workers stopped. Matching files are reused. For interrupted transfers, follow [model transfer recovery](../deploy/proof/README.md#model-transfer-review).

## Deploy an engine

The cloud engine image is built on Modal. The [local Docker checker](rendering.md) runs separately on your laptop.

1. Open **Actions → Deploy Engine → Run workflow** on `main`. Supply the full reviewed main SHA and review the [build limits](../deploy/proof/README.md#manual-build-review).
2. For an existing installation, choose `candidate` to test an update while keeping the current default. To initialize a registry in the configured workspace, see [baseline and build options](../deploy/proof/releases.md#register-or-promote-an-engine).
3. Confirm the selected action and run the CPU rehearsal. Check the summary for a passing rehearsal and save the 64-character release ID. The rehearsal can create the private output Volume. To promote a candidate, dispatch **Deploy Engine** separately with its release ID as the target.

### Inspect the engine build context

Optional for maintainers. Open a terminal at the repository root with Python installed. Run this command to copy the [files used to build the engine](../deploy/proof/Dockerfile) into a new folder beside the repository.

```sh
python -B tools/stage_proof_image.py ../proof-context
```

Compare the printed commit with the revision under review. This stages both packaged storyboards and their assets offline. It does not deploy the engine.

## Run a packaged preview

1. Open **Actions → Render with released engine → Run workflow** on `main`. Enter the full current reviewed main SHA. This selects the workflow code. The **target** separately selects the engine and packaged example.
2. Choose `default` for the standard preview, a full release ID to pin a particular engine, or `redux:DIGEST` for the ceramic example with a compatible release. Replace `DIGEST` with its full release ID. See [pause, resume and retry targets](../deploy/proof/releases.md#start-or-continue-a-render).
3. Confirm the bounds and approve one render only when ready to spend. The packaged run uses one L40S for at most 900 seconds including startup and shutdown. There is no automatic retry. Storage can continue to incur charges after compute stops.
4. Check the Actions summary for a successful decode. In Modal, open **Volumes → visualizer-proof-outputs-39** in `visualizer-dev`. Download `issue-39-<run-id>/preview.mp4` using the numeric GitHub Actions run ID. A completed preview is one second at 24 FPS. GitHub does not publish the video as an artifact.

If a run fails, check the sandbox has stopped before starting another. See [render limits and output checks](../deploy/proof/README.md#private-gpu-proof).
