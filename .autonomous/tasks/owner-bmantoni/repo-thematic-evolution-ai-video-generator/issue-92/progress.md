# bmantoni/thematic-evolution-ai-video-generator #92

**READY_FOR_REVIEW** · Revision 19 · 2026-12-20T21:13:12.490836+00:00

Branch task/issue-92 · PR 93

Latest activity — verify

Next — Review the completed draft.

Review correction 7893999776 · PASSED · verification/5-50678828742-pass1.json

Review correction 7894485323 · PASSED · verification/5-50680229541-pass1.json

Autonomy budget — 31 of 50 calls remaining · Planning 2 · Steering 1 · Replanning 0 · Execution 10 · Review 6 · Expires 2026-12-29 17:00 UTC (at checkpoint)

## Milestones

| # | Work | Criterion | Status | Evidence |
| --- | --- | --- | --- | --- |
| 1 | Validate Windows bundles and capture verified upload bytes | 1 | VERIFIED | verify — PASSED · verification/1-50659875244.json |
| 2 | Publish complete private snapshots without overwriting earlier uploads | 2 | VERIFIED | verify — PASSED · verification/2-50659875244.json |
| 3 | Retrieve one verified job into a fresh directory | 3 | VERIFIED | verify — PASSED · verification/3-50659875244.json |
| 4 | Preview cleanup and protect shared files from deletion | 4 | VERIFIED | fail — CHECK_ERROR · verification/4-50659875244.json · verify — PASSED · verification/4-50673641828.json |
| 5 | Document Windows transfers and verify the offline workflow | 5 | VERIFIED | verify — PASSED · verification/5-50673641828.json |

<details><summary>Milestone 1 details</summary>

Depends on none.

Check: Test synthetic bundles through the existing Linux validator. Simulate Windows reparse points, junctions, hard links, unsafe ancestors, reserved names, missing and extra files, hash failures and source replacement. Confirm only verified bytes and the matching original manifest reach the transfer interface.

Risk: Docker mounts can conceal Windows link semantics. Check host handles and file identity before copying into an isolated snapshot. Fail closed on uncertain containment or changes.

Review: review

Scope: tools/private_inputs.py, tests/test_private_inputs.py

Evidence: render_inputs.py, docs/rendering.md, tests/test_render_inputs.py, .engineering/verification.json

Questions: none

Capabilities: edit, test

</details>

<details><summary>Milestone 2 details</summary>

Depends on 1.

Check: Use distinct simulated input and output stores. Key snapshots by the original manifest SHA-256. Verify persisted payloads before conditional manifest creation. Inject interruptions at each write, conflicting uploads and identical retries. Confirm only complete verified snapshots are selectable.

Risk: A manifest alone cannot establish completeness. Concurrent writers and stale partial data must never replace committed bytes. Simulated storage cannot establish live provider guarantees.

Review: review

Scope: tools/private_inputs.py, tests/test_private_inputs.py

Evidence: render_inputs.py, tools/private_render.py, docs/rendering.md, tests/test_private_render.py

Questions: none

Capabilities: edit, test

</details>

<details><summary>Milestone 3 details</summary>

Depends on 2.

Check: Use synthetic job inventories pinned to a trusted digest. Check the exact job, file set, sizes and hashes before publishing a fresh destination. Test traversal, Windows aliases, links, existing targets, interrupted reads and changed objects. Compare original inputs and public receipts afterward.

Risk: The existing proof retriever assumes packaged inputs and a fixed preview. Keep the simulated output contract explicit and reject untrusted completeness claims or destination races.

Review: review

Scope: tools/private_inputs.py, tests/test_private_inputs.py

Evidence: tools/private_render.py, tests/test_private_render.py, docs/rendering.md, AGENTS.md

Questions: none

Capabilities: edit, test

</details>

<details><summary>Milestone 4 details</summary>

Depends on 2, 3.

Check: Preview the exact private store, selection and inventory by default. Bind confirmation to their digest and versions. Simulate changed selections, concurrent updates, stale confirmations and shared references. Assert zero unintended removals and unchanged unrelated jobs, shared inputs and receipts.

Risk: A fresh listing can become stale before deletion. Require conditional removal in the simulator and refuse input cleanup when references cannot be established. Keep receipts outside cleanup scope.

Review: review

Scope: tools/private_inputs.py, tests/test_private_inputs.py

Evidence: docs/rendering.md, AGENTS.md, tools/private_render.py

Questions: none

Capabilities: edit, test

</details>

<details><summary>Milestone 5 details</summary>

Depends on 1, 2, 3, 4.

Check: Run configured sources, timing, regression and extended editable tests offline within 240 seconds, 2 CPUs, 2 GiB RAM and 512 MiB temporary space. Retain guard tests and the separate Git concurrency case. Check sanitized diagnostics and document an owner-run synthetic Windows smoke check.

Risk: Hosted Linux cannot verify Docker Desktop mounts or actual Windows junction handling. Report that boundary separately. Keep private names, content, locations and credentials out of all public evidence.

Review: review

Scope: tools/private_inputs.py, tests/test_private_inputs.py, README.md, docs/rendering.md, docs/project-context.md, docs/development-journal.md

Evidence: .engineering/verification.json, .engineering/editable_tests.py, docs/project-context.md, AGENTS.md

Questions: none

Capabilities: edit, test

</details>

<details><summary>Request and acceptance criteria</summary>

## Original request

Step 9 · Transfer private render inputs and retrieve results from Windows  Part of [visualizer #69](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/69), following #88. As the owner, I want to prepare private storyboard files on my Windows laptop, upload them without publishing them to GitHub, and retrieve results without rebuilding the engine.  ## Scope  Implement and document the transfer commands against simulated storage and synthetic files. Use the existing manifest format in `docs/rendering.md` and review `render_inputs.py` and `tools/private_render.py` before choosing an implementation. The current validator requires Linux directory access. The owner is open to Docker Desktop with Linux containers on Windows. Recommend the simplest way to reuse the Linux validator without duplicating it. A PowerShell command that runs a container is acceptable. Native Windows execution without Docker is optional. Account for Windows links and junctions at the host boundary. Keep credentials out of validation and expose only the selected input directory read-only. Retain independent Linux validation before compute in step 10.  ## Acceptance criteria  - [ ] Demonstrate a Windows-compatible path from an owner-selected bundle to verified upload bytes. Reject unsafe paths, links or junctions, missing or undeclared payloads and hash mismatches. Never transmit files outside the chosen bundle. - [ ] Use separate private input and output storage. Identify an immutable input snapshot by its digest. Write the manifest last. An interruption must leave no selectable partial bundle. Repeating an identical upload must not overwrite a completed bundle. - [ ] Retrieve only a selected job into a fresh destination. Reject path escapes, unexpected overwrites and incomplete or changed data. Preserve the original private files and public receipts. - [ ] Preview cleanup by default. Require explicit confirmation tied to the exact selection. Fail safely if the selection changes. Prove that unrelated jobs, shared inputs and sanitized receipts survive. - [ ] Document the Windows commands and required private storage permissions. Add offline regression coverage in `tests/test_private_inputs.py` for `tools/private_inputs.py`. Run the existing offline Linux suite. Provide a separate owner-run Windows smoke check for anything hosted verification cannot exercise. Keep private filenames, content, credentials and storage locations out of public reports.  The owner authorizes AE planning under the existing repository budget. Stop for plan review before implementation. No live storage access, uploads, deletion, GPU work, deployment, promotion or merging. Keep CPU preflight and worker recovery in step 10. Record the PR and verified outcome on #69.

## Acceptance criteria

1. Demonstrate a Windows-compatible path from an owner-selected bundle to verified upload bytes. Reject unsafe paths, links or junctions, missing or undeclared payloads and hash mismatches. Never transmit files outside the chosen bundle.
2. Use separate private input and output storage. Identify an immutable input snapshot by its digest. Write the manifest last. An interruption must leave no selectable partial bundle. Repeating an identical upload must not overwrite a completed bundle.
3. Retrieve only a selected job into a fresh destination. Reject path escapes, unexpected overwrites and incomplete or changed data. Preserve the original private files and public receipts.
4. Preview cleanup by default. Require explicit confirmation tied to the exact selection. Fail safely if the selection changes. Prove that unrelated jobs, shared inputs and sanitized receipts survive.
5. Document the Windows commands and required private storage permissions. Add offline regression coverage in `tests/test_private_inputs.py` for `tools/private_inputs.py`. Run the existing offline Linux suite. Provide a separate owner-run Windows smoke check for anything hosted verification cannot exercise. Keep private filenames, content, credentials and storage locations out of public reports.

</details>

## Decisions

- Comment 7891472223 · Owner feedback — clarify
- Comment 7891665585 · Waiting for owner guidance on the draft. — Approved milestones 1–5 at 608ff191073be8f2c9814d6d40647fb3c47f54dc
- Comment 7893640014 · Owner feedback — resume
