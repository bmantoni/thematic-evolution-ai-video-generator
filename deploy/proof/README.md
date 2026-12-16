# Private image review for issue 39

Stage the [eleven reviewed files](../../tools/stage_proof_image.py) as described in the [project README](../../README.md#preparing-the-private-comfyui-image). The source directory here is incomplete as a build context. The staged context includes the committed renderer, seed, graph and exact storyboard. It excludes the Git database, environment files, local outputs, weights and credentials.

## Pinned inputs

- Python 3.12.16 on Debian Bookworm slim, Linux amd64 manifest pinned by digest.
- [ComfyUI source](https://github.com/Comfy-Org/ComfyUI/tree/a277b5bf213e8a44fa34817b7770b54f86ef4cea) matching the development installation. Verify the tarball SHA-256 before extraction. If upstream repackages the archive, review the change before updating the digest.
- [PyTorch 2.14.1 and torchvision 0.29.1](https://pytorch.org/get-started/previous-versions/) with CUDA 13.0 user-space libraries. Driver compatibility must be checked on the target GPU later.
- Pillow 11.3.0 for the renderer and FFmpeg 7.0.2 from the Linux imageio-ffmpeg 0.6.0 wheel. The build checks libx264 using a synthetic frame. Independent ffprobe validation belongs on the retrieval runner. The proof skips modulation, interpolation and upscaling, so their optional renderer tools are omitted.

For a reviewed dependency update, copy the pinned upstream requirements into requirements.in above the local constraints. Resolve from the repository root using uv 0.13.15 and review the complete diff.

```sh
uv pip compile deploy/proof/requirements.in --python-version 3.12.16 --python-platform x86_64-manylinux_2_36 --only-binary :all: --generate-hashes --no-header --no-annotate --no-emit-options -o deploy/proof/requirements.lock
python -B -m unittest tests.test_proof_image
```

## Boundaries

A future authorized CPU build may download public source and pinned wheels. It must use the staged directory as the entire context, record the image identity and stop without a worker invocation. No model token, model Volume, GPU, endpoint or Modal credentials belong in the image. The build has no custom entrypoint and runs only import, encoder, source and renderer checks.

Only a separately approved worker may mount private models under /work/models and launch /opt/proof/launch_comfy.py. The launcher disables browser startup, custom nodes and partner nodes, and binds to 127.0.0.1 on port 8188. The offline flag is not a network firewall. The caller still owns readiness checks, unique output paths, timeouts and shutdown. See [Modal's Dockerfile guidance](https://modal.com/docs/guide/existing-images) before integrating the builder.

## Manual build review

The owner must review the exact main commit, the account-wide token exception and the remaining $5 proof target before authorizing any spend. The workflow cannot enforce a per-build dollar cap. Verify acceptable provider controls before checking the bounds confirmation. Leave it unchecked if the required controls are unavailable. The existing workspace limit applies monthly.

After separate authorization, select **Build private proof image** on main, enter the full reviewed commit SHA, confirm the controls and approve one CPU build. Only a first attempt by the repository owner qualifies. GitHub serializes issue 39 jobs. A fresh manual dispatch is a new authorization. Never retry automatically.

1. A read-only checkout supplies the code. The pinned storyboard is fetched separately and checked against its expected hash. The preparation step verifies HEAD and fingerprints the eleven staged files before installing the isolated client.
2. Only the final step receives MODAL_TOKEN_ID and MODAL_TOKEN_SECRET from modal-dev. It rechecks the dispatch and context, then calls [Image.build](https://modal.com/docs/reference/modal.Image) in an ephemeral visualizer-dev App with no functions. The workflow accepts a cached image. It requests no GPU, registry secret, mounted Volume, server, deployment or named image publication.
3. Record the image ID, context digest, commit and run link. Check Modal activity for completion, charges and absence of inference or GPU workers. This check is required before proceeding to model provisioning.

The Actions job is limited to 20 minutes including setup. The client step is limited to 19 minutes. The Dockerfile bounds its individual commands with GNU timeout. Those limits do not cover all remote queueing, base pulls or image finalization. A killed client does not prove the remote builder stopped. On cancellation, timeout or missing summary, inspect visualizer-dev and stop any remaining build before considering a new authorization. Keep raw logs private.

The runner client is independent of the image dependency lock. To update it, review builder.in and run from the repository root with uv 0.13.15.

```sh
uv pip compile deploy/proof/builder.in --python-version 3.12 --python-platform x86_64-manylinux_2_39 --only-binary :all: --generate-hashes --no-header --no-annotate --no-emit-options -o deploy/proof/builder.lock
```
