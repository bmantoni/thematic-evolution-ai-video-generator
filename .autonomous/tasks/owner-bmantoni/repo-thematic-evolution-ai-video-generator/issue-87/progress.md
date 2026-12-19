# bmantoni/thematic-evolution-ai-video-generator #87

**BLOCKED** · Revision 3 · 2026-12-19T19:40:01.547156+00:00

Branch task/issue-87 · PR 88

Latest activity — block

Next — Inspect run and usage. No automatic retry.

Attention — Planning failed or invalid response in run 50530779873

Autonomy budget — 47 of 50 calls remaining · Planning 1 · Steering 0 · Replanning 0 · Execution 0 · Review 2 · Expires 2026-12-29 17:00 UTC (at checkpoint)

## Original request

Milestone 8 · Version engine releases and pin private render jobs  Part of #69, criterion 4. Continue from merged #72 and #86 with a fresh AE plan. A creator should be able to use different private bundles on one released engine. A continuation must keep the original engine and inputs even if the default release changes.  ## Acceptance criteria  - [ ] Version the release contract and explicitly identify releases capable of private jobs. Stage and copy the required renderer and validation modules into the image. Verify the exact file inventory and reject missing or inconsistent inputs. - [ ] Preserve existing release identities, file sets, default selection, packaged render targets, Redux selectors and historical run pins. Reject private jobs on releases lacking the capability. - [ ] Bind each root run immutably to its release digest, creative manifest and payload hashes, model inventories, effective dimensions, generation and output timing, frame counts and resource limits. Use the existing validation contract. Keep private content, filenames and storage locations out of public records. - [ ] Exercise two distinct synthetic bundles on one release, a default change during a run, and continuation with unchanged bindings. Reject a changed binding, mismatched root or unsupported release before any compute. Cover staging, legacy compatibility and rejection paths with offline tests.  ## Scope and handoff  Limit edits to `tools/stage_proof_image.py`, `deploy/proof/Dockerfile`, `tools/engine_registry.py`, `tools/engine_release.py`, `tests/test_engine_releases.py` and `tests/test_proof_image.py`. Keep existing regression coverage. Use simulated services and synthetic test data. Inspect the existing release and input formats before choosing the design.  This task covers the offline contract and binding logic only. Leave Volume staging and cleanup, live worker integration, workflow changes and GPU comparisons for later milestones. Do not deploy, access private data, publish to the live registry, promote a release or merge. Submit the plan on a new draft PR for owner review before implementation.

## Acceptance criteria

1. Version the release contract and explicitly identify releases capable of private jobs. Stage and copy the required renderer and validation modules into the image. Verify the exact file inventory and reject missing or inconsistent inputs.
2. Preserve existing release identities, file sets, default selection, packaged render targets, Redux selectors and historical run pins. Reject private jobs on releases lacking the capability.
3. Bind each root run immutably to its release digest, creative manifest and payload hashes, model inventories, effective dimensions, generation and output timing, frame counts and resource limits. Use the existing validation contract. Keep private content, filenames and storage locations out of public records.
4. Exercise two distinct synthetic bundles on one release, a default change during a run, and continuation with unchanged bindings. Reject a changed binding, mismatched root or unsupported release before any compute. Cover staging, legacy compatibility and rejection paths with offline tests.

## Milestones

| # | Work | Criterion | Status | Evidence |
| --- | --- | --- | --- | --- |

## Decisions
