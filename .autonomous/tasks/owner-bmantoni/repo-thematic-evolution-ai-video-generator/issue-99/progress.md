# bmantoni/thematic-evolution-ai-video-generator #99

**READY_FOR_REVIEW** · Revision 16 · 2026-12-21T09:33:24.553253+00:00

Branch task/issue-99 · PR 100

Latest activity — verify

Next — Review the completed draft.

Autonomy budget — 20 of 50 calls remaining · Planning 4 · Steering 1 · Replanning 1 · Execution 17 · Review 7 · Expires 2026-12-29 17:00 UTC (at checkpoint)

## Milestones

| # | Work | Criterion | Status | Evidence |
| --- | --- | --- | --- | --- |
| 1 | Stop private renders at the approved job limits | 1 | VERIFIED | verify — PASSED · verification/1-50766248031.json |
| 2 | Report measured performance without exposing private content | 2 | VERIFIED | verify — PASSED · verification/2-50766248031.json |
| 3 | Verify the finished video against the validated plan | 3 | VERIFIED | verify — PASSED · verification/3-50766248031.json |
| 4 | Document the bounded render and review process | 2 | VERIFIED | fail — CHECK_ERROR · verification/4-50766248031.json · verify — PASSED · verification/4-50770264213.json |

<details><summary>Milestone 1 details</summary>

Depends on none.

Check: Reuse resources, check_server and render_preview timeouts. Simulate configurable startup, render and total sandbox limits plus compute costs. Verify fresh work and multiple resumes consume one pinned allowance, use validated inputs and verified frames, and stop at either limit or failure without retries.

Risk: Resetting allowances on resume could exceed approved spend. A subprocess timeout longer than the remaining sandbox allowance could interrupt checkpoint preservation. Preserve packaged defaults.

Review: review

Scope: tools/private_render.py, deploy/proof/render_job.py, tools/engine_registry.py, render_settings.py, tests/test_private_render.py, tests/test_proof_image.py

Evidence: tools/private_render.py, deploy/proof/render_job.py, tools/engine_registry.py, tests/test_private_render.py

Questions: none

Capabilities: edit, test

</details>

<details><summary>Milestone 2 details</summary>

Depends on 1.

Check: Use controlled worker measurements to verify startup, generation, total runtime and generation seconds per newly generated frame. Check cumulative usage, zero new frames, optional peak GPU memory and billed cost. Distinguish simulated, estimated and unavailable values. Check public results for private data.

Risk: Counting restored frames would understate generation time per frame. Passing through worker output or exceptions could expose private inputs. Estimated charges could be mistaken for a bill.

Review: review

Scope: tools/private_render.py, tests/test_private_render.py

Evidence: tools/private_render.py, tests/test_private_render.py, docs/rendering.md, docs/project-context.md

Questions: none

Capabilities: edit, test

</details>

<details><summary>Milestone 3 details</summary>

Depends on 1, 2.

Check: Decode small synthetic videos with FFmpeg and FFprobe. Check every frame’s dimensions and timestamp, decoded count, rational frame rate and duration against the plan. Accept matching output and reject truncation, extra frames, wrong sizing or timing, including uneven cadence. Retain packaged proof checks.

Risk: Container metadata can conceal missing frames or uneven playback. Replacing the fixed proof verifier could break packaged renders. Existing outputs must remain untouched.

Review: review

Scope: tools/private_render.py, tools/verify_proof_video.py, tests/test_private_render.py, tests/test_offline_render.py

Evidence: tools/verify_proof_video.py, tests/test_offline_render.py, tests/test_private_render.py, AGENTS.md

Questions: none

Capabilities: edit, test

</details>

<details><summary>Milestone 4 details</summary>

Depends on 1, 2, 3.

Check: Trace a fresh and resumed example through the documented offline interface. Explain trusted limits, cumulative usage, private reporting, video acceptance and later owner-only dispatch. Run sources, timing, regression and editable-tests within the existing offline limits. Record only verified outcomes.

Risk: Treating historical estimates as approved limits or simulated measurements as live evidence could lead the owner to authorize an unsuitable render.

Review: review

Scope: README.md, docs/project-context.md, docs/rendering.md, docs/development-journal.md

Evidence: AGENTS.md, README.md, docs/project-context.md, .engineering/verification.json

Questions: none

Capabilities: edit, test

</details>

<details><summary>Request and acceptance criteria</summary>

## Original request

Step 11 · Bound private renders, measure performance and verify the finished video  Part of #69, following #98. As the owner, I want a private render to stay within the limits I approve and to know how long it took and whether the video is complete before I judge it visually.  Build on the Linux CPU handoff in tools/private_render.py and docs/project-context.md. Keep this step offline. Use a simulated worker, synthetic media and the existing FFmpeg tools. No live Modal or GPU work, credentials, deployment, or dispatch workflow. The estimates in docs/rendering.md are examples only.  ## Acceptance criteria  - [ ] Use the validated inputs and original job settings for fresh and resumed work. Enforce caller-supplied time and compute spending limits across the job, including continuations. Stop at the limit or on failure without automatic retries. Demonstrate this with simulated time and costs. - [ ] Report startup, generation, total runtime and seconds per generated frame. Include peak GPU memory and billed cost when available. Distinguish unavailable measurements from estimates. Keep private content out of public results. - [ ] Independently decode the resulting video and compare dimensions, frame count, frame rate, timestamps and duration with the validated plan. Demonstrate success and rejection of incomplete or incorrect output using small synthetic videos. Preserve existing packaged renders.  Use the existing offline checks. Document how the later owner-only dispatch will use this and which measurements still need live validation.

## Acceptance criteria

1. Use the validated inputs and original job settings for fresh and resumed work. Enforce caller-supplied time and compute spending limits across the job, including continuations. Stop at the limit or on failure without automatic retries. Demonstrate this with simulated time and costs.
2. Report startup, generation, total runtime and seconds per generated frame. Include peak GPU memory and billed cost when available. Distinguish unavailable measurements from estimates. Keep private content out of public results.
3. Independently decode the resulting video and compare dimensions, frame count, frame rate, timestamps and duration with the validated plan. Demonstrate success and rejection of incomplete or incorrect output using small synthetic videos. Preserve existing packaged renders.

</details>

## Decisions

- Comment 7906986869 · Owner feedback — revise
- Comment 7907069795 · Review the revised proposal. Fresh approval required. — Approved milestones 1–4 at 9c7525c321208ef6978d500edd02b3b8b8f11a18
- Comment 7907658633 · Owner feedback — resume
