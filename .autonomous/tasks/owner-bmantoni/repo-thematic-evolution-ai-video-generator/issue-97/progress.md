# bmantoni/thematic-evolution-ai-video-generator #97

**READY_FOR_REVIEW** · Revision 10 · 2026-12-20T21:57:16.761944+00:00

Branch task/issue-97 · PR 98

Latest activity — verify

Next — Review the completed draft.

Autonomy budget — 26 of 50 calls remaining · Planning 3 · Steering 1 · Replanning 0 · Execution 13 · Review 7 · Expires 2026-12-29 17:00 UTC (at checkpoint)

## Milestones

| # | Work | Criterion | Status | Evidence |
| --- | --- | --- | --- | --- |
| 1 | Validate stored inputs before starting the render worker | 1 | VERIFIED | verify — PASSED · verification/1-50683934137.json |
| 2 | Resume only matching jobs with their original engine | 2 | VERIFIED | verify — PASSED · verification/2-50683934137.json |
| 3 | Verify packaged renders and document the private handoff | 3 | VERIFIED | verify — PASSED · verification/3-50683934137.json |

<details><summary>Milestone 1 details</summary>

Depends on none.

Check: Use synthetic bundles in simulated storage on Linux CPU. Confirm the mock worker receives the validated bytes, plan and release pins exactly once. Missing, altered, extra or incompatible inputs must produce zero worker calls. Check that errors reveal no private content or paths.

Risk: Reopening mutable storage after validation could send different inputs to the worker. Passing raw validation errors through public logs could expose private filenames or storyboard content.

Review: review

Scope: tools/private_render.py, tools/private_inputs.py, tools/engine_registry.py, tests/test_private_render.py

Evidence: tools/private_inputs.py, render_inputs.py, tools/engine_registry.py, tests/test_private_inputs.py

Questions: none

Capabilities: inspect, edit, test

</details>

<details><summary>Milestone 2 details</summary>

Depends on 1.

Check: Resume a synthetic checkpoint after changing the default release. Verify the original root, validated inputs, settings, release and both model inventory pins reach the mock worker. Reject missing or corrupt checkpoints, changed pins and wrong roots before any worker call.

Risk: Using the current default could change the render midway. Checking checkpoint files without checking their job binding could mix frames from another render. The packaged proof helper assumes four frames.

Review: review

Scope: tools/private_render.py, tools/engine_registry.py, checkpoint_store.py, tests/test_private_render.py, tests/test_engine_releases.py, tests/test_checkpoint_resume.py

Evidence: tools/engine_registry.py, tests/test_engine_releases.py, deploy/proof/render_job.py, checkpoint_store.py

Questions: none

Capabilities: inspect, edit, test

</details>

<details><summary>Milestone 3 details</summary>

Depends on 1, 2.

Check: Run the existing sources, timing, regression and editable-tests checks in the configured offline Linux environment. Verify packaged selection and checkpoint behavior remain intact. Document the validated worker inputs, resume checks and Step 11 handoff. Record only verified outcomes.

Risk: Sharing private validation code could introduce new dependencies or change packaged renders. Documentation that implies live execution could lead the owner to expect GPU or video checks that remain outside this step.

Review: review

Scope: tests/test_private_render.py, tests/test_engine_releases.py, README.md, docs/project-context.md, docs/development-journal.md

Evidence: .engineering/verification.json, tests/test_private_render.py, docs/project-context.md, AGENTS.md

Questions: none

Capabilities: inspect, edit, test

</details>

<details><summary>Request and acceptance criteria</summary>

## Original request

Step 10 · Validate a private render job on CPU before GPU startup and resume  Part of #69, following #88 and #93. As the single owner, I want an invalid or changed bundle to stop before I pay for GPU time. If I resume a job, I want the same inputs and engine even if the default release has changed.  ## Acceptance criteria  - [ ] On Linux CPU, independently validate the selected stored snapshot and prepare the job for the render worker. A valid synthetic bundle reaches the simulated GPU boundary with the validated inputs. Missing, altered or incompatible inputs stop before GPU allocation. - [ ] Resume only from a matching checkpoint using the original job settings, release and model pins. Show a successful resume and a mismatched resume that stops before compute. - [ ] Reuse the existing validator, simulated storage and release selection where possible. Keep packaged renders working. Cover the above with offline tests and briefly document how the next step uses the result.  Use synthetic data and mocked infrastructure. No live uploads, Modal calls, GPU work, deployment or new dispatch workflow. Execution limits and video checks belong to Step 11. Keep private inputs out of public logs.

## Acceptance criteria

1. On Linux CPU, independently validate the selected stored snapshot and prepare the job for the render worker. A valid synthetic bundle reaches the simulated GPU boundary with the validated inputs. Missing, altered or incompatible inputs stop before GPU allocation.
2. Resume only from a matching checkpoint using the original job settings, release and model pins. Show a successful resume and a mismatched resume that stops before compute.
3. Reuse the existing validator, simulated storage and release selection where possible. Keep packaged renders working. Cover the above with offline tests and briefly document how the next step uses the result.

</details>

## Decisions

- Comment 7895134802 · Review proposed plan from run 50682600594. What should change? — Approved milestones 1–3 at 3cc3fefcb5dfc1020464c5c7f77c39dcce843614
