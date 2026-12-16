# Deploy and select a visualizer engine

A push to main makes a revision available to review. It starts no build or render. These workflows are for the private four-frame proof in `visualizer-dev`. The original rehearsal, GPU proof and benchmark keep their historical image. The release workflow packages the new Redux and precision modules. Rendering a Redux storyboard with additional weights is a separate validation task in #60.

## Promote an engine

1. Copy the full SHA of reviewed main. Confirm the protected `modal-dev` environment, remaining budget, and existing private model and output Volumes. See the [cost and authorization controls](README.md#manual-build-review). Keep the limits confirmation unchecked if the controls are insufficient.
2. Open **Actions → Deploy Engine → Run workflow** on main. Enter that SHA and choose a target from the table below. Confirm the CPU work and promotion only when authorized.
3. Read the summary and save the 64-character release ID. Check Modal for a stopped sandbox and review usage. A passing rehearsal confirms the files, loopback server, nodes, model menus, read-only mount and receipt. GPU compatibility and creative behavior require a separate render.

| Target | Effect |
| --- | --- |
| `build` | Stage committed files from the exact reviewed SHA, build or reuse the CPU image, rehearse it and promote on success. |
| `baseline` | Rehearse and select the original `feedc8f` image without rebuilding. This can initialize the registry. |
| Full release ID | Rehearse a retained image and restore it as default. No source change or rebuild is required. |

A build has a 19-minute step limit. The single CPU sandbox has a six-minute limit. The first successful promotion creates the data-only `engine-releases` branch, including the [baseline manifest](baseline.json) reconstructed from [the original build](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49689641364). The release ID hashes the manifest, which records the engine commit, image, context digest, file digests including the dependency lock, and the compatible model Volume and receipt. The four weights are reused read-only.

The branch contains only `registry.json`. Restrict writes to trusted automation and protect it against deletion and force pushes. The metadata jobs require permission to fast-forward that branch. They receive no Modal secrets. Compute jobs use read-only repository access. A single Git commit adds the verified release and changes the default. A failed build, missing receipt or competing update stops promotion. Review the current branch and any candidate image before a new dispatch. Never force the pointer forward to resolve a conflict.

## Start or continue a render

Open **Actions → Render with released engine** on reviewed main. Enter the full workflow SHA and one target. Each dispatch requires new owner approval for one L40S under the [existing limits](README.md#private-gpu-proof). Use the numeric Actions run ID for continuations.

| Target | Effect |
| --- | --- |
| `default` | Select the current release when the pin job runs. A queued request has no reservation. |
| Full release ID | Select that retained release without changing the default. |
| `retry:12345` | Start fresh with the exact binding of released render 12345. |
| `resume:12345` | Restore the sealed checkpoint from released render 12345 with its original binding. |

Before compute, the pin job records the root run, release digest, storyboard digest and model inventory digest. The worker and decoder receive the selected manifest directly. Later milestones must carry the original run ID and reuse its binding. A continuation never selects a replacement default. Keep the same storyboard, graph, starter, model inventory and checkpoint format compatible across workflow changes. A missing or incompatible pin stops execution.

The renderer writes locally. On renderer exit, including handled failures after initialization, the worker copies approved checkpoint files to the private output Volume under `issue-39-<run-id>/checkpoint/`. It writes `binding.json` last with file hashes. A hard stop can leave no usable snapshot. A resume verifies the binding and hashes, restores into a fresh directory and invokes the engine's native resume checks. A partial or corrupted checkpoint can require an explicitly authorized retry. No earlier output is replaced. Pre-registry proof runs do not have bindings.

Retain the branch history, images, read-only model Volume, pinned draft data and output directories while any render can resume or any release might be restored. A manifest cannot recreate a deleted image. Obtain owner approval before cleanup. If the branch disappears unexpectedly, restore it from a trusted copy before deploying again. No automated deletion, publication or paid retry is configured.
