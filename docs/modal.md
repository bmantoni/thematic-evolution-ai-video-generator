# Running on cloud GPUs with Modal

This guide covers v1. Choose **legacy** in GitHub Actions. For Z-Image and LTX, use [hybrid client setup](hybrid-models.md#modal-setup) or [deploy the hybrid engine](hybrid-deployment.md).

[Back to the README](../README.md) · [Local rendering](../LEGACY.md#running-locally) · [Storyboard settings](../LEGACY.md#storyboard-basics)

Using Ubuntu or WSL 2? Follow the [Linux guide](linux.md#use-modal-from-ubuntu) for native validation, RIFE paths and Linux sign-in. The commands below use Windows PowerShell.

## Render your video

Start here if you have access to the project's `visualizer-dev` workspace. Open `modulated.mp4` if your storyboard has post effects, or `finished.mp4` for the clean export. Modal generates the source frames. Your computer downloads them and creates the video. Keep the laptop awake and the terminal open until verification finishes.

### 1. Set up your laptop

Follow [Check your storyboard and images](rendering.md) first. Keep Docker Desktop running. You also need Python 3.12, FFmpeg and FFprobe on your PATH. For smooth motion with interpolation enabled, [install RIFE with its rife-v4 model](../LEGACY.md#running-locally).

Open PowerShell in the repository folder. Run these commands once to install the client outside your project and media folders.

```powershell
python -m venv "$HOME\.modal-render-env"
& "$HOME\.modal-render-env\Scripts\python.exe" -m pip install "modal==1.7.0" "Pillow==13.0.0" -r requirements.txt
```

If you haven't signed in or your token has expired, run this command and approve the sign-in in your browser. Select the workspace with the engine and models. Keep credentials out of your storyboard and GitHub.

```powershell
& "$HOME\.modal-render-env\Scripts\modal.exe" token new --expires-in 12h
```

### 2. Choose an engine and check the settings

Run these examples from the extracted v1.4.0 folder or the current repository root. The ZIP reads public release metadata from GitHub over HTTPS. A checkout reads the same registry from `origin` with Git. No private media goes to GitHub.

| Mode | What runs on the GPU |
| --- | --- |
| `--modal` | The promoted release when you start the job |
| `--release v1.4.0` | The tested scene engine with CPU CLIP, camera holds and Full HD support |
| `--release v1.3.0` | The previous engine for older storyboards |
| `--release <id>` | The registered image for that full 64-character ID, including a candidate |
| `--dev` | Your current renderer files on the development runtime, including uncommitted changes |

**Updating from v1.3.0?** Use the v1.4.0 client. To keep the previous engine, replace `--modal` with `--release v1.3.0` in both commands below. The original v1.3.0 ZIP checks the default engine before applying your selection and cannot read the new manifest format. The older packaged-example releases cannot render private bundles. Use `--dev` only with trusted source files.

In the same PowerShell window, set these paths for your video. Use a bundle with or without a saved `manifest.json` and a **new** output folder outside the repository. Replace the RIFE path with the one on your computer. You can omit `--rife $rife` when RIFE is on PATH or interpolation is off.

```powershell
$python = "$HOME\.modal-render-env\Scripts\python.exe"
$bundle = 'C:\Private\bundle'
$output = 'C:\Private\video-01'
$rife = 'C:\Tools\rife-ncnn-vulkan\rife-ncnn-vulkan.exe'
& $python -m tools.cloud_render --modal --check --bundle $bundle --output $output --rife $rife
```

Check the printed resolution, duration and frame count. This check fetches release metadata unless you use `--dev`. It never uploads files or starts compute. With the Python environment activated, use `./visualizer render` on Linux or WSL. The short Windows form is `.\visualizer.cmd render --modal --check --bundle $bundle --rife $rife`. Omit `--output` to let a new job choose a unique folder under `~/Videos/Visualizer`. Use the printed folder for retrieval.

 A 30-second storyboard at 4 generated FPS and 24 output FPS with interpolation should show 120 generated frames and 720 video frames.

### 3. Start one paid render

Check your [Modal pricing](https://modal.com/pricing) and account limit first. The command below starts immediately without a prompt and permits one L40S for up to 3,600 seconds including startup. Lower `--modal-max-render-time` to reduce the maximum runtime. Set video length in the storyboard. The runtime limit does not guarantee an exact bill. Storage and downloads may incur additional charges. The command never retries a paid job automatically.

```powershell
& $python -m tools.cloud_render --modal --bundle $bundle --output $output --rife $rife --render --modal-max-render-time 3600
```

Watch for the upload confirmation and frame numbers. After the GPU stops, allow time for the download, local interpolation and encoding. After verification, the CLI automatically applies scheduled post effects to a separate `modulated.mp4`. Keep `effects.json` with `request.json` for retrieval. The source PNGs remain in your output folder.

**Closing PowerShell does not stop the GPU.** If your connection drops, the sandbox can keep running and billing until it finishes or reaches the time limit. Look up the ID from `sandbox.txt` in Modal to check progress or stop it. Wait for completion and retrieve the original job instead of starting another render.

### Find an existing render

Run `./visualizer jobs` in Bash or `.\visualizer.cmd jobs` in PowerShell. This works offline. Each row shows the job ID, local receipt time, target, name, saved state and output path. An entry saying “Video on disk” reports file presence. The download command checks the result.

The CLI reads folders directly under your configured output root. New renders also save a shortcut beside the personal settings, including the output path and bundle name. Keep those files private. For an older render stored elsewhere, supply its parent folder with `--root`. For example, in Bash:

```bash
./visualizer jobs --root "$HOME/Videos/older-renders"
./visualizer status "$HOME/Videos/older-renders/take-01"
```

Pass the folder directly to `status`, `watch` or `download` if you moved a job or switched between Windows and WSL. Keep the entire folder together, especially `request.json`, `sandbox.txt` and any `effects.json`. Use a current Modal login in the original workspace for remote checks and downloads.

[Watch a running job](../LEGACY.md#reconnect-after-closing-the-terminal) to see changes to the number of visible source frames. The client checks every ten seconds. Saved files can lag behind generation. A matching completion report makes a job ready for download. If the network drops, run the same command again. If no worker ID or report is available, inspect the workspace before deciding whether to retry. Local ComfyUI generation runs in your terminal and cannot be reattached this way.

### Retrieve a completed job

If the download or local processing failed, keep the original output folder and `request.json`. Restore the PowerShell variables above if you opened a new terminal. This command retrieves the original result and finishes it locally. It never starts a GPU.

```powershell
& $python -m tools.cloud_render --retrieve --output $output --rife $rife
```

### Continue an interrupted render

Use [`visualizer resume`](../LEGACY.md#resume-an-interrupted-render) if the original worker stopped. A lost connection alone does not mean the worker stopped. If Modal cannot confirm its state, the CLI leaves the job alone.

For a partial render, the CLI reads the saved checkpoint and inputs from private storage before asking to start a worker. These checks can transfer data. The saved frames must form an uninterrupted sequence from frame zero with matching checksums. The original runner, engine, model versions and inputs must still be available. Keep the original checkout even if a newer engine becomes the default.

Each approved continuation has a separate compute cost and can run up to the original maximum runtime. It copies the verified inputs and completed work into a new job. Retain both attempts. The new job may use additional storage. No files are automatically deleted.

If you see **already reserved**, look up the printed continuation ID. The CLI uses a shared Modal dictionary named `visualizer-continuations` and a local `continuation.json` to prevent two launches from the same attempt. If setup or launch failed after reservation, inspect Modal before taking further action. The CLI will not automatically retry an uncertain launch.

**Privacy and storage** — Inputs remain in the workspace Volume `visualizer-private-inputs`. Frames and the download archive remain in `visualizer-proof-outputs-39`. The `id` in your local `request.json` identifies both folders. Anyone with access to those Volumes may see them. There is no automatic deletion.

### Free up Modal storage

Run these commands in PowerShell from the repository. Replace the example ID with one from the storage list. On Linux use `./visualizer` in place of `.\visualizer.cmd`.

```powershell
.\visualizer.cmd storage
.\visualizer.cmd cleanup abc123def456 --dry-run
.\visualizer.cmd cleanup abc123def456
```

`storage` reads the remote input and output folders, including older previews and rehearsals. It counts all copies, including individual frames and their ZIP. `jobs` lists your local folders separately. Neither command starts compute.

Download anything you want to keep first. **Deleting an unfinished job also removes its recovery files.** Only clean up when no uploads, renders, resumes or downloads are in progress. The tool checks for running sandboxes and changes since the preview. It removes one folder at a time, so if your connection drops, check `storage` again before retrying.

The prompt requires the exact phrase shown. Press Enter to cancel. Without an interactive terminal, cleanup only previews. The tool never removes local files, shared weights or entire volumes.

## Automatic scenes on Modal

Use the [same storyboard](storyboards.md#describe-a-scene-and-let-it-evolve) as for local ComfyUI. Use v1.4.0 for scenes. The previous engine and `--dev` do not support them. On Linux or WSL, replace the bundle path with your folder and run this check in a terminal.

```bash
bundle="$HOME/Videos/wolf"
./visualizer render --release v1.4.0 --bundle "$bundle" --check
```

Look for **CPU CLIP**. The check reads the engine's declared capabilities without starting a worker. You don't need CLIP on your laptop for a cloud render. If the check succeeds and you're ready to pay for the run, repeat the command with `--render` in place of `--check`. Keep the same release and set a maximum runtime first. In the PowerShell examples above, replace `--modal` with `--release v1.4.0`.

The worker verifies its model files before starting ComfyUI. When the frames arrive, the terminal shows where the engine settled or skipped an anchor. Look under `scenes` in the output folder's `report.json` for source frame numbers and, when the matcher ran, separate startup, image and prompt times. [Resume](#continue-an-interrupted-render) uses the original engine and rebuilds scene decisions from the saved frames.

## Try a full minute at 1080p

The v1.4.0 engine accepts up to 240 generated frames, 1,440 output frames and 2,073,600 pixels. Use a native starter and set these fields in your storyboard.

```json
{
  "duration": 60,
  "generation_fps": 4,
  "output_fps": 24,
  "resolution": {"width": 1920, "height": 1080}
}
```

Enable interpolation and keep your existing timeline. From the repository in Ubuntu or WSL, with RIFE configured, replace the bundle path below. The second command prompts before paid compute. The example allows up to 140 minutes of GPU time.

```bash
bundle=~/Videos/Visualizer/miles-1080p-60s
./visualizer render --release v1.4.0 --bundle "$bundle" --modal-max-render-time 8400 --check
./visualizer render --release v1.4.0 --bundle "$bundle" --modal-max-render-time 8400
```

## Understand the estimate

Use `./visualizer render --bundle "$bundle" --check` in Bash to see two figures before committing to a paid run.

- **Full render estimate** projects the compute needed for all source frames. It can exceed your limit.
- **At the limit** shows what one worker could cost if it used the entire allowed runtime. Only the runtime is enforced. Your account settings control actual spending.

For example, our 30-second, 1536 × 864 storyboard projects 33 minutes 24 seconds of Modal work and $1.23–$1.36 in compute. A full hour at the configured resources would cost about $2.21–$2.44. A 15-minute limit would stop that same worker early if the projection holds.

The range uses [Modal list prices](https://modal.com/pricing) for one L40S and the [requested through maximum CPU and memory](https://modal.com/docs/guide/sandbox-resources) of 2–4 cores and 16–32 GiB. The CLI uses a rate snapshot from December 22, 2026. Storage, data transfer, discounts, credits and local processing are excluded. Check Modal for actual charges.

Before a run, the CLI uses [historical timings](journal/private-renders.md#how-much-did-higher-resolution-cost-in-time-and-vram), image size and sampling steps. During generation, it uses the latest five frame intervals once available, skipping the slower first frame. The time remaining covers source generation only. Local renders report progress without cloud charges.

## For maintainers

The job saves its image, engine identity, model inventories, bundle digest and plan in `request.json`. Retrieval uses that request even after a promotion. Rendering never promotes a release. The GitHub Actions workflow below runs included examples only.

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

Do this once for the [base inventory](../deploy/models/model-sources.json) and [Redux inventory](../deploy/models/redux-model-sources.json). If both inventories are already verified, skip to deployment.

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
