# bmantoni/thematic-evolution-ai-video-generator #103

**READY_FOR_REVIEW** · Revision 18 · 2026-12-21T11:10:58.851468+00:00

Branch task/issue-103 · PR 104

Latest activity — verify

Next — Review the completed draft.

Autonomy budget — 12 of 50 calls remaining · Planning 5 · Steering 1 · Replanning 1 · Execution 24 · Review 7 · Expires 2026-12-29 17:00 UTC (at checkpoint)

## Milestones

| # | Work | Criterion | Status | Evidence |
| --- | --- | --- | --- | --- |
| 1 | Accept bounded private selections while preserving packaged renders | 1 | VERIFIED | fail — CHECK_ERROR · verification/1-50779315175.json · verify — PASSED · verification/1-50782251527.json |
| 2 | Start and resume the selected private job | 2 | VERIFIED | verify — PASSED · verification/2-50782251527.json |
| 3 | Enforce remaining limits and verify finished video | 2 | VERIFIED | verify — PASSED · verification/3-50782251527.json |
| 4 | Demonstrate the complete dispatch path offline | 3 | VERIFIED | fail — CHECK_ERROR · verification/4-50782251527.json · verify — PASSED · verification/4-50785858097.json |
| 5 | Document the offline dispatch and hosted handoff | 3 | VERIFIED | verify — PASSED · verification/5-50785858097.json |

<details><summary>Milestone 1 details</summary>

Depends on none.

Check: Exercise engine_release.authorize and both dispatch branches with synthetic events. Preserve owner, reviewed SHA, main, first attempt and explicit approvals. Reject malformed selections and missing limits before provisioning. Retain the existing packaged dispatch matrix.

Risk: The current approval describes four packaged frames. Applying it unchanged to a larger private job could authorize unintended compute.

Review: review

Scope: tools/engine_release.py, tools/engine_registry.py, tests/test_engine_releases.py

Evidence: .github/workflows/render-engine.yml, tools/engine_release.py, tools/engine_registry.py, tests/test_engine_releases.py

Questions: none

Capabilities: edit, test

</details>

<details><summary>Milestone 2 details</summary>

Depends on 1.

Check: Route the private selection through an injected private store and worker. Reuse run_private, staged_snapshot and bind_private. Verify fresh default and explicit releases, then resume after a default change using trusted root and inventory records. Reject mismatches before worker startup.

Risk: Publishing private selection metadata through the packaged registry or workflow outputs could expose bundle identities. A changed default could resume on the wrong engine.

Review: review

Scope: tools/engine_release.py, tools/private_render.py, tools/private_inputs.py, tools/engine_registry.py, tests/test_private_render.py, tests/test_engine_releases.py

Evidence: tools/private_inputs.py, tools/private_render.py, tools/engine_registry.py, docs/project-context.md

Questions: none

Capabilities: edit, test

</details>

<details><summary>Milestone 3 details</summary>

Depends on 2.

Check: Require the existing bounded worker path for dispatch. Exercise fresh and resumed allowance accounting, stale attempts and exhaustion. Reuse verify_video to reject missing or invalid completion. Keep interrupted jobs distinct from success and expose only approved receipt fields.

Risk: The optional unbounded callback bypasses accounting. Resetting the in-memory ledger across dispatches could restore spent allowance. Worker completion alone cannot establish a playable video.

Review: review

Scope: tools/engine_release.py, tools/private_render.py, tests/test_private_render.py, tests/test_engine_releases.py

Evidence: tools/private_render.py, tools/verify_proof_video.py, tests/test_private_render.py, docs/rendering.md

Questions: none

Capabilities: edit, test

</details>

<details><summary>Milestone 4 details</summary>

Depends on 3.

Check: Drive bind and render with synthetic events, simulated storage and provider calls. Prove denial makes zero worker calls, failure makes one with no retry, and verified resume succeeds. Check logs, summaries and outputs for synthetic private markers. Run existing verification checks within policy limits.

Risk: Testing callbacks alone could miss a broken workflow handoff or private information escaping through exceptions. Large video fixtures could exceed the offline suite limits.

Review: review

Scope: tests/test_engine_releases.py, tests/test_private_render.py, tests/test_private_inputs.py

Evidence: tests/test_engine_releases.py, tests/test_private_render.py, tests/test_private_inputs.py, .engineering/verification.json

Questions: none

Capabilities: edit, test

</details>

<details><summary>Milestone 5 details</summary>

Depends on 4.

Check: Update the README, project context and journal per AGENTS.md. Record verified offline outcomes and describe the minimal selection, approval and resume contract. Identify protected workflow edits, durable private storage, hosted worker integration and live checks still outstanding.

Risk: The current simulated stores last one session. Describing them as hosted storage would leave the owner unable to retrieve a previous upload or reliably resume a render.

Review: review

Scope: README.md, docs/project-context.md, docs/development-journal.md, docs/rendering.md

Evidence: AGENTS.md, README.md, docs/project-context.md, docs/rendering.md

Questions: none

Capabilities: edit, test

</details>

<details><summary>Request and acceptance criteria</summary>

## Original request

Step 12 · Let the owner dispatch a private render on a released engine  Part of #69, following #100. As the sole owner I want to select a previously uploaded private bundle, choose a released engine and start or resume a bounded render without rebuilding the engine or putting media or credentials in GitHub.  Trace the existing Render with released engine workflow, its Python entry points and the Step 9–11 handoffs. Reuse working authorization, release selection, validation and limits. Briefly identify any missing connection between simulated storage or workers and the eventual hosted path. Keep the user-facing inputs minimal.  ## Acceptance criteria  - [ ] Accept a private job selection only from an authorized owner dispatch on reviewed main with explicit limits and approval. Reject invalid requests before provisioning. Preserve the packaged render options. - [ ] Connect a fresh request and a resume to the validated private job, original release and remaining allowance. Require verified video completion for success. Keep private data out of public workflow inputs, logs and receipts. - [ ] Demonstrate the dispatch path offline using synthetic inputs and simulated provider calls, including denial and failure without automatic retries. Clearly identify what still needs live validation.  Plan the complete path. Separate changes allowed by the current verification policy from any protected workflow or environment setup that needs owner handoff. Do not weaken policy. Step 13 will cover the full user walkthrough.  This task authorizes planning and, after plan approval, offline implementation and tests. No live uploads, Modal calls, GPU use, deployment, promotion, spending on infrastructure or merges.

## Acceptance criteria

1. Accept a private job selection only from an authorized owner dispatch on reviewed main with explicit limits and approval. Reject invalid requests before provisioning. Preserve the packaged render options.
2. Connect a fresh request and a resume to the validated private job, original release and remaining allowance. Require verified video completion for success. Keep private data out of public workflow inputs, logs and receipts.
3. Demonstrate the dispatch path offline using synthetic inputs and simulated provider calls, including denial and failure without automatic retries. Clearly identify what still needs live validation.

</details>

## Decisions

- Comment 7908933544 · Review proposed plan from run 50771737784. What should change? — Approved milestones 1–5 at 70054a789745c349caafdbb3ff8b8659185525f0
- Comment 7909351167 · Owner feedback — resume
- Comment 7909866044 · Owner feedback — resume
