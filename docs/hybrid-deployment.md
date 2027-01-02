# Set up Modal animation for this repository

Follow this guide if you operate the GitHub workflows. If someone has already provisioned the workspace, ask them for the **full hybrid release ID** and go to [client setup](hybrid-models.md#modal-setup).

These manual workflows are restricted to this repository's owner on `main`. The [candidate trial](hybrid-readiness.md#265-candidate-validation) used a pre-existing model volume. A new workspace also requires the initial transfer. Each operation can incur compute and storage charges. Check your account limit first. The workflows never start another paid attempt automatically.

## Prepare the workspace once

1. Sign into the correct [Modal workspace](https://modal.com/docs/guide/environments). If the environment is missing, run `modal environment create visualizer-dev` from a signed-in terminal.
2. In GitHub **Settings → Environments**, create or select `modal-dev`. Restrict it to `main`. Set `MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET` as environment secrets for the target workspace. If these are already set up for v1, check that they are still valid. Never put tokens in workflow inputs.
3. Review [the model terms](hybrid-models.md#sources-and-terms). Only the LTX checkpoint, Gemma encoder and spatial upscaler go to Modal. The pinned exports are public. This path passes no Hugging Face token to the worker. Discovery and CPU ranking stay local.

## Run the workflows

Open **Actions**, choose the workflow, then **Run workflow** on `main`. Choose `hybrid`, paste the full 40-character SHA of the reviewed main commit and confirm the relevant limits. Run one step at a time and check its summary before continuing.

| Workflow | Selection and effect | Limits |
| --- | --- | --- |
| **Provision model weights** | Create the app and persistent volume. Reuse an existing volume with matching receipt and sizes. Otherwise fetch the pinned files directly from Hugging Face and verify each SHA-256. | At most one CPU sandbox, 15 minutes and 40 GB of model data. |
| **Deploy Engine** | Leave target at `candidate`. Build the image and rehearse on CPU with read-only weights. Save the release ID from the summary. No default changes. | 19-minute build step and one CPU sandbox for up to six minutes. |
| **Render with released engine** | Enter the full candidate ID. Generate one standalone four-second shot using the public wolf portrait and opening description. This checks animation without discovery. | One network-isolated L40S for at most 900 seconds. Storage and transfer are extra. |

The render summary names a private Modal volume, `visualizer-ltx-preview-RUN_ID`. Download `preview.mp4` from that volume in the Modal dashboard. The volume also retains the pinned release record, frames and receipts. Check the volume before authorizing another run if a workflow disconnects. The workflow publishes no video to GitHub.

For a complete film, [select the tested release locally](hybrid-models.md#modal-setup) and use `./visualizer produce`. Personal storyboards and keyframe choices stay in your project. Only shot inputs go to Modal.

## Promote or restore a release

After reviewing the preview, a separate **Deploy Engine** run with target `promote:FULL_RELEASE_ID` rehearses that exact image again, then sets the hybrid default. Substitute the previous release ID to roll back. Before the first promotion, use an explicit ID for every preview. After promotion, a render target of `default` resolves once before the GPU starts.

The `visualizer-ltx-releases` volume stores deployments by digest. A record includes the commit, build context hash, image, worker and template hashes, exact model inventory and volume name. The release image contains its own preview code and public inputs, so an older release uses its original preview even after the source changes. Retain its image, record and weights for as long as you need it.

Select `legacy` in all three workflows for [v1](modal.md). Its registry, model volumes, default, render pins and rollback targets stay separate.
