# Running on cloud GPUs with Modal

[Back to the README](../README.md) · [Local rendering](../README.md#running-locally) · [Storyboard settings](../README.md#storyboard-basics)

**Already have a released engine?** [Run a packaged preview](#run-a-packaged-preview). You only need GitHub access as the repository owner and access to the private output Volume.

**Bringing your own storyboard?** [Prepare your own bundle](#prepare-your-own-bundle). You can test it locally with Docker today. The live workflow currently renders packaged examples only. To generate your own video now, use [the local engine](../README.md#render-a-unified-storyboard-locally).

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

The cloud engine image is built on Modal. The local Docker image below is only for validating personal inputs.

1. Open **Actions → Deploy Engine → Run workflow** on `main`. Supply the full reviewed main SHA and review the [build limits](../deploy/proof/README.md#manual-build-review).
2. For an existing installation, choose `candidate` to test an update while keeping the current default. To initialize a registry in the configured workspace, see [baseline and build options](../deploy/proof/releases.md#register-or-promote-an-engine).
3. Confirm the selected action and run the CPU rehearsal. Check the summary for a passing rehearsal and save the 64-character release ID. The rehearsal can create the private output Volume. To promote a candidate, dispatch **Deploy Engine** separately with its release ID as the target.

### Inspect the engine build context

Optional for maintainers. From a committed checkout with Python, stage the [allowlisted image files](../deploy/proof/Dockerfile) into a fresh directory outside the repository.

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

## Prepare your own bundle

This Windows rehearsal requires PowerShell and Docker Desktop with Linux containers. You can do it before setting up Modal. It uses simulated storage and makes no network requests during validation.

1. [Assemble a private bundle](rendering.md#assemble-a-private-bundle) outside the checkout. Put the storyboard, starter, optional references and `manifest.json` in one folder. The manifest names the files and records their hashes. Choose [resolution in the storyboard](../README.md#optional-storyboard-resolution).
2. From the repository root, [build the local validator image](rendering.md#prepare-the-validator-once) tagged `private-uploader:local`. The first build needs access to the base image and Pillow. Keep your bundle outside the build context.
3. Load the [PowerShell function](rendering.md#simulate-an-upload-with-docker-desktop) once per session and run it with your folder.

```powershell
Invoke-UploadCheck 'C:\Private\bundle'
```

A successful check means the bundle passed validation, selection and repeat upload in memory. The simulated storage disappears on exit. No remote job ID is created. Do not enter a local path, storyboard or credentials in a GitHub workflow.

Live custom rendering still needs a private transfer to durable storage and a hosted worker connected to the owner dispatch. Track progress in [the rendering roadmap](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/69). For offline development, see [transfer and retrieval examples](rendering.md#optional-python-transfer-session) and [bounded worker tests](rendering.md#bounded-private-render-rehearsal).
