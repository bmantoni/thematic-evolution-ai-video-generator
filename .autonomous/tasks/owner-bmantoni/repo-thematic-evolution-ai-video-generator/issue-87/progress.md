# bmantoni/thematic-evolution-ai-video-generator #87

**READY_FOR_REVIEW** · Revision 17 · 2026-12-20T11:09:02.704568+00:00

Branch task/issue-87 · PR 88

Latest activity — verify

Next — Review the completed draft.

Review correction 7885481155 · PASSED · verification/4-50616943861-pass1.json

Autonomy budget — 42 of 50 calls remaining · Planning 1 · Steering 0 · Replanning 0 · Execution 4 · Review 3 · Expires 2026-12-29 17:00 UTC (at checkpoint)

## Milestones

| # | Work | Criterion | Status | Evidence |
| --- | --- | --- | --- | --- |
| 1 | Version private-capable releases and verify the staged image inventory | 1 | VERIFIED | verify — PASSED · verification/1-50542491930.json |
| 2 | Preserve historical release identities and packaged dispatch behavior | 2 | VERIFIED | fail — FAILED · verification/2-50542491930.json · verify — PASSED · verification/2-50614611255.json |
| 3 | Create immutable private root bindings from validated bundle snapshots | 3 | VERIFIED | verify — PASSED · verification/3-50614611255.json |
| 4 | Verify independent bundles and fail-closed continuation across default changes | 4 | VERIFIED | verify — PASSED · verification/4-50614611255.json |

<details><summary>Milestone 1 details</summary>

Depends on none.

Check: Check the exact staged inventory and Docker COPY coverage using simulated Git reads. Reject missing, extra or inconsistent files, hashes, context digests, versions and capability declarations before accepting a candidate.

Risk: The historical inventory derives from staging.RENDERER. Extending it without freezing existing file sets would invalidate released engines.

Review: review

Scope: tools/stage_proof_image.py, deploy/proof/Dockerfile, tools/engine_registry.py, tools/engine_release.py, tests/test_proof_image.py, tests/test_engine_releases.py

Evidence: tools/stage_proof_image.py, deploy/proof/Dockerfile, tools/engine_registry.py, tools/engine_release.py

Questions: none

Capabilities: edit, test

</details>

<details><summary>Milestone 2 details</summary>

Depends on 1.

Check: Compare original release digests and pins across baseline, pre-Redux, pre-resolution and current unversioned inventories. Exercise default selection, rollback, packaged targets, explicit Redux selection, pause, resume and retry. Reject private dispatch on every legacy format.

Risk: Adding inferred fields to historical records changes content-addressed identities. Relaxed selector handling could bypass existing Redux and continuation restrictions.

Review: review

Scope: tools/engine_registry.py, tools/engine_release.py, tests/test_engine_releases.py

Evidence: tools/engine_registry.py, tools/engine_release.py, tests/test_engine_releases.py

Questions: none

Capabilities: edit, test

</details>

<details><summary>Milestone 3 details</summary>

Depends on 1, 2.

Check: Validate synthetic bundles through validate_bundle. Compare canonical pins covering release digest, manifest and payload hashes, both model inventories, all RenderPlan fields and trusted RenderLimits. Check serialized public records for private names, paths, prompts and bytes.

Risk: RenderInputs includes private filenames and output paths. Serializing the snapshot directly would disclose them. Mutable nested values could also change a stored pin.

Review: review

Scope: tools/engine_registry.py, tests/test_engine_releases.py

Evidence: render_inputs.py, render_validation.py, render_settings.py, tools/engine_registry.py

Questions: none

Capabilities: edit, test

</details>

<details><summary>Milestone 4 details</summary>

Depends on 2, 3.

Check: Bind two synthetic bundles to one engine, change the simulated default and continue each original root. Mutate each binding category, swap roots and try unsupported releases. Assert zero compute calls and unchanged registry state on rejection. Run configured offline checks and retain regression guards.

Risk: Comparing only the immediately preceding pin could allow a substituted root. The real Git concurrency regression requires a separate Git-equipped environment.

Review: review

Scope: tools/engine_registry.py, tests/test_engine_releases.py, tests/test_proof_image.py

Evidence: tests/test_engine_releases.py, tests/test_proof_image.py, tools/engine_registry.py, .engineering/verification.json

Questions: none

Capabilities: edit, test

</details>

<details><summary>Request and acceptance criteria</summary>

## Original request

Milestone 8 · Version engine releases and pin private render jobs  Part of #69, criterion 4. Continue from merged #72 and #86 with a fresh AE plan. A creator should be able to use different private bundles on one released engine. A continuation must keep the original engine and inputs even if the default release changes.  ## Acceptance criteria  - [ ] Version the release contract and explicitly identify releases capable of private jobs. Stage and copy the required renderer and validation modules into the image. Verify the exact file inventory and reject missing or inconsistent inputs. - [ ] Preserve existing release identities, file sets, default selection, packaged render targets, Redux selectors and historical run pins. Reject private jobs on releases lacking the capability. - [ ] Bind each root run immutably to its release digest, creative manifest and payload hashes, model inventories, effective dimensions, generation and output timing, frame counts and resource limits. Use the existing validation contract. Keep private content, filenames and storage locations out of public records. - [ ] Exercise two distinct synthetic bundles on one release, a default change during a run, and continuation with unchanged bindings. Reject a changed binding, mismatched root or unsupported release before any compute. Cover staging, legacy compatibility and rejection paths with offline tests.  ## Scope and handoff  Limit edits to `tools/stage_proof_image.py`, `deploy/proof/Dockerfile`, `tools/engine_registry.py`, `tools/engine_release.py`, `tests/test_engine_releases.py` and `tests/test_proof_image.py`. Keep existing regression coverage. Use simulated services and synthetic test data. Inspect the existing release and input formats before choosing the design.  This task covers the offline contract and binding logic only. Leave Volume staging and cleanup, live worker integration, workflow changes and GPU comparisons for later milestones. Do not deploy, access private data, publish to the live registry, promote a release or merge. Submit the plan on a new draft PR for owner review before implementation.

## Acceptance criteria

1. Version the release contract and explicitly identify releases capable of private jobs. Stage and copy the required renderer and validation modules into the image. Verify the exact file inventory and reject missing or inconsistent inputs.
2. Preserve existing release identities, file sets, default selection, packaged render targets, Redux selectors and historical run pins. Reject private jobs on releases lacking the capability.
3. Bind each root run immutably to its release digest, creative manifest and payload hashes, model inventories, effective dimensions, generation and output timing, frame counts and resource limits. Use the existing validation contract. Keep private content, filenames and storage locations out of public records.
4. Exercise two distinct synthetic bundles on one release, a default change during a run, and continuation with unchanged bindings. Reject a changed binding, mismatched root or unsupported release before any compute. Cover staging, legacy compatibility and rejection paths with offline tests.

</details>

## Decisions

- Comment 7875091033 · Review proposed plan from run 50530779873. What should change? — Approved milestones 1–4 at c52532e97935f7ef2a8681d45fa9d96533fb3f64
- Comment 7885173393 · Owner feedback — resume
