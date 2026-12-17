# bmantoni/thematic-evolution-ai-video-generator #39

**BLOCKED** · Revision 25 · 2026-12-16T00:18:49.125736+00:00

Branch task/issue-39 · PR 40

Latest activity — steer_restore

Next — Review the requested change. Execution remains blocked.

Attention — Review the requested changes on the draft.

Autonomy budget — 25 of 30 calls remaining · Planning 1 · Steering 1 · Replanning 0 · Execution 3 · Expires 2026-12-22 17:00 UTC (at checkpoint)

## Original request

Prove a one-second recursive FLUX storyboard render on Modal from GitHub Actions  Parent #24. Proving task for bmantoni/autonomous-engineering#17. Keep the implementation in the visualizer. Use the existing engine, repository seed1.png and a fixed seed. No interpolation, modulation, public endpoint or production hosting.  ## Acceptance criteria - [ ] Verify the one-second 1024x576 storyboard locally and on a GitHub runner with four recursive generation steps and a 24 FPS H.264 preview. - [ ] Prepare a pinned headless ComfyUI image and verify a remote Modal image build separately from GPU startup. - [ ] Verify CUDA, ComfyUI readiness and four required model files in visualizer-dev, then complete a real four-frame FLUX render. - [ ] Commit job-specific output separately from model weights, retrieve the MP4 via authenticated Volume access and verify decoding, 24 frames, FPS, dimensions and duration. - [ ] Publish bounded review artifacts with storyboard, manifest, sanitized logs and cleanup instructions. Link each result in the draft and tracker for owner review.  ## Authorization Intake, one owner-authorized planning invocation and local preparation only. Require explicit owner authorization for paid workers, model transfer, remote build, deployment and GPU execution. Enforce timeouts, spend bounds, one active job, no automatic paid retries and no privileged execution of untrusted PR code. Never publish credentials or weights.

## Acceptance criteria

1. Verify the one-second 1024x576 storyboard locally and on a GitHub runner with four recursive generation steps and a 24 FPS H.264 preview.
2. Prepare a pinned headless ComfyUI image and verify a remote Modal image build separately from GPU startup.
3. Verify CUDA, ComfyUI readiness and four required model files in visualizer-dev, then complete a real four-frame FLUX render.
4. Commit job-specific output separately from model weights, retrieve the MP4 via authenticated Volume access and verify decoding, 24 frames, FPS, dimensions and duration.
5. Publish bounded review artifacts with storyboard, manifest, sanitized logs and cleanup instructions. Link each result in the draft and tracker for owner review.

## Milestones

| # | Work | Criterion | Status | Evidence |
| --- | --- | --- | --- | --- |
| 1 | Confirm repository inputs and recursive renderer behavior — Depends on none. Check: Inspect AGENTS.md, chain_flux.py, storyboard_timing.py, the supplied FLUX workflow and tests at the specified base. Locate tracked seed1.png and confirm seed handling, recursion, timing and preview encoding options. Risk: The supplied listing does not establish the seed image path or exact renderer options. Resolve missing inputs before proceeding. Review: review | 1 | VERIFIED | verify — PASSED · verification/1-49540815652.json |
| 2 | Prepare the one-second proof storyboard — Depends on 1. Check: Derive a dedicated storyboard from storyboard_unified_demo.json using the repository seed1.png, a recorded fixed seed, 1024x576 dimensions, one second and four generation steps. Disable interpolation and omit modulation. Risk: Inherited demo timing, seed overrides or optional stages could change the proof. Review: review | 1 | VERIFIED | verify — PASSED · verification/2-49540815652.json |
| 3 | Verify local timing, recursion and preview encoding — Depends on 2. Check: Run the chain_flux.py dry run and focused tests with controlled frame fixtures. Check four sequential generation inputs, six preview frames per generated frame and a decodable 24 FPS H.264 preview with 24 frames at 1024x576. Risk: A dry run alone cannot prove encoding or real FLUX inference. Label fixture evidence explicitly. Review: review | 1 | VERIFIED | verify — PASSED · verification/3-49540815652.json |
| 4 | Resolve owner limits and remote execution prerequisites — Depends on 1. Check: Obtain owner decisions on spending ceiling, worker and build timeouts, permitted GPU class, visualizer-dev access, model licensing and sources, trusted revision, artifact limits and review destinations. Record separate authorization requirements. Risk: Costs, credentials, available GPU capacity, existing Volumes and owner limits are unspecified. Planning authorization permits no remote execution. Review: clarify | 3 | PLANNED |  |
| 5 | Prepare guarded GitHub Actions orchestration in the visualizer — Depends on 3, 4. Check: Review a manual workflow with trusted revision checks, minimal permissions, owner gates, one active job, bounded timeouts and costs, and zero automatic paid retries. Test rejection of untrusted PR code and missing approvals locally. Risk: Workflow reruns, queued jobs or privileged checkout of untrusted code could expose credentials or duplicate charges. Review: review | 1 | PLANNED |  |
| 6 | Verify the storyboard on an authorized GitHub runner — Depends on 5. Check: After owner authorization for runner use and any charges, execute the local proof checks on the trusted revision. Compare storyboard and starter hashes, four recursive fixture steps and decoded preview properties with local evidence. Risk: Runner billing and installed FFmpeg capabilities are unknown. Fixture checks cannot substitute for the GPU render. Review: spend | 1 | PLANNED |  |
| 7 | Prepare a pinned headless ComfyUI image definition — Depends on 1. Check: Pin the base image, ComfyUI revision, compatible CUDA and PyTorch stack, renderer dependencies and FFmpeg. Review the build context against requirements.txt and the FLUX graph. Exclude credentials, weights and public listeners. Risk: The README describes separate renderer and ComfyUI environments. Compatible Linux GPU dependency versions remain unverified. Review: review | 2 | PLANNED |  |
| 8 | Verify the remote Modal image build independently — Depends on 4, 6, 7. Check: Obtain explicit owner approval for the remote build and its cost bound. Run a build-only Actions stage, record the image identity and sanitized build result, and verify that no GPU worker or inference process started. Risk: A combined build and invocation could allocate GPU capacity prematurely. Modal build controls require confirmation. Review: spend | 2 | PLANNED |  |
| 9 | Verify or provision the four required model files — Depends on 4, 8. Check: With explicit owner approval for remote access, transfer and associated costs, inspect the private model Volume in visualizer-dev. Verify flux1-dev.safetensors, clip_l.safetensors, t5xxl_fp16.safetensors and ae.safetensors against approved sources and integrity records. Risk: Gated licenses, absent integrity records, incorrect variants or large transfers could block inference or exceed budget. Review: spend | 3 | PLANNED |  |
| 10 | Authorize and configure the private Modal render job — Depends on 8, 9. Check: Require explicit owner deployment approval. Verify the trusted image, private ComfyUI binding, separate model and output Volumes, unique job directory, single-worker limit, timeout, spend controls and disabled retries. Confirm no public endpoint or production hosting. Risk: Deployment behavior and enforceable Modal limits are unconfirmed. Fail closed if the approved bounds cannot be enforced. Review: deployment | 3 | PLANNED |  |
| 11 | Verify GPU readiness and execute four recursive FLUX steps — Depends on 10. Check: Obtain explicit GPU and paid-worker approval. From Actions start one bounded job in visualizer-dev. Check CUDA, ComfyUI readiness and discovery of all four models before running chain_flux.py. Record four successful generations and predecessor input hashes. Risk: GPU memory exhaustion, startup delays, missing nodes or broken feedback could prevent a genuine recursive render. Stop on failure without paid retries. Review: spend | 3 | PLANNED |  |
| 12 | Commit isolated render output and provenance — Depends on 11. Check: Commit the job-specific MP4 and manifest to the separate output Volume within the authorized run. Record revision, image identity, storyboard hash, fixed seed, generated frame hashes and MP4 checksum. Verify persistence and exclude model files. Risk: Uncommitted Volume writes, reused checkpoint directories or shared output paths could produce missing or stale evidence. Review: review | 4 | PLANNED |  |
| 13 | Retrieve and independently decode the authenticated MP4 — Depends on 12. Check: Use authorized authenticated Volume access from Actions to retrieve only the job MP4 and manifest. Match the checksum, fully decode with FFmpeg and verify H.264, 24 decoded frames, 24 FPS, 1024x576 and one-second duration with ffprobe. Risk: Metadata alone can conceal corruption, incorrect frame counts or incomplete output. Additional paid access requires owner approval. Review: review | 4 | PLANNED |  |
| 14 | Prepare bounded review artifacts and cleanup instructions — Depends on 6, 8, 13. Check: Assemble the verified MP4, storyboard, manifest, sanitized stage logs and cleanup instructions. Enforce approved size and retention limits. Inspect the archive for credentials, weights and unrelated files. Document worker shutdown and job-specific output removal. Risk: Logs and manifests can expose secrets or private paths. Cleanup must preserve shared models and unrelated jobs. Review: review | 5 | PLANNED |  |
| 15 | Publish authorized evidence and update the draft and tracker — Depends on 14. Check: Obtain owner authorization for publication and confirm the draft and tracker destinations. Publish bounded review artifacts and link each local, runner, build, GPU, retrieval and decode result in both destinations. Verify reviewer access and document failures. Risk: The draft location and publication permissions are unspecified. Expiring artifacts or inaccessible links could prevent owner review. Review: clarify | 5 | PLANNED |  |

## Planning answers

Execution scope unchanged.

- Is the Hugging Face secret named huggingface in visualizer-dev with the key HF_TOKEN? Please share only its setup status. **yes**
- Is the visualizer-dev Modal environment ready with a dedicated service user restricted to it? **no**
- Are MODAL_TOKEN_ID and MODAL_TOKEN_SECRET configured in the main-only modal-dev GitHub environment? **yes**
- Should we proceed with local workflow preparation under these limits, keeping downloads, remote builds, deployment, GPU use and publication subject to separate approval? **yes**

## Decisions

- Comment 7731398097 · Review proposed plan from run 49504434152. What should change? — Approved milestones 1–3 at 56911353760a7021958191eaffd54ac1d579b707
- Comment 7754200902 · Planning question 7754118548 — revise
- Comment 7754200902 · Reviewed correction — Answers restored. Revision review still required.
