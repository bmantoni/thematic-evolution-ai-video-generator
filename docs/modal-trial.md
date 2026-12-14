# Modal trial for issue #33

[Draft #34](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/34) tracks the [six milestones](../.autonomous/tasks/owner-bmantoni/repo-thematic-evolution-ai-video-generator/issue-33/progress.md). Only the first is verified. This plan describes proposed controls for the remaining work.

## Evidence and handoffs

1. The pull request job has read-only access and no Modal credentials. It exercises four simulated generation steps with seed 12345, no RIFE or modulation. [The hosted run](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49420104627) decoded one second of 1024×576 H.264 at 24 FPS. The fixture stays in temporary storage.
2. Build a pinned Linux image remotely after review. Start with the local ComfyUI revision a277b5bf213e8a44fa34817b7770b54f86ef4cea, verify its origin and pin compatible Python, PyTorch, CUDA and FFmpeg dependencies. Record the image identity and build logs independently.
3. Mount a dedicated model volume in visualizer-dev. Review the authorized source and checksums for flux1-dev, clip_l, t5xxl_fp16 and ae before transfer. Verify the four files, CUDA device, loopback ComfyUI and workflow node availability. Record actual weight loading during inference.
4. Execute chain_flux.py with samples/modal_smoke.json on local worker scratch space. Record four successful ComfyUI jobs, generated frame checksums, engine revision and timing. No public endpoint.
5. Copy the finished preview and manifest to a new job-specific output Volume path, commit writes, then return only the job identifier and path. Download through authenticated tooling. Compare SHA-256 with the worker manifest and run verify_smoke.py independently.
6. Review a sanitized allowlist of the MP4, storyboard, manifest and logs before upload. Proposed limits are 10 MiB for the MP4, 12 MiB total and three days of artifact retention. Review output cleanup separately. Never publish model files, secrets or private material.

## Proposed execution controls

Keep deployment separate from pull request jobs. Use explicit owner dispatch on trusted main with scoped environment credentials and an approved revision. Separate unprivileged code generation from privileged execution. Never accept a deployment command, budget or credential from issue text or a generated patch.

Before any remote operation record the authorized action, GPU type and cost ceiling, timeout, model source and storage destination. Enforce one active job and no automatic paid retries. Require an independent remote timeout even if the Actions run is canceled. Persist the job identifier before waiting. Reconcile interrupted work against Modal before another submission. Pause if any bound or authorization is absent.

The next handoff is local packaging and a reviewable build definition. No remote deployment, transfer or paid execution is authorized by this plan.
