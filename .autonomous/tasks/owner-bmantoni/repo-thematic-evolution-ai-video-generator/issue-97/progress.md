# bmantoni/thematic-evolution-ai-video-generator #97

**PLANNING** · Revision 1 · 2026-12-20T21:31:26.035452+00:00

Branch task/issue-97 · PR pending

Latest activity — create

Next — Open a draft PR and attach its number.

## Original request

Step 10 · Validate a private render job on CPU before GPU startup and resume  Part of #69, following #88 and #93. As the single owner, I want an invalid or changed bundle to stop before I pay for GPU time. If I resume a job, I want the same inputs and engine even if the default release has changed.  ## Acceptance criteria  - [ ] On Linux CPU, independently validate the selected stored snapshot and prepare the job for the render worker. A valid synthetic bundle reaches the simulated GPU boundary with the validated inputs. Missing, altered or incompatible inputs stop before GPU allocation. - [ ] Resume only from a matching checkpoint using the original job settings, release and model pins. Show a successful resume and a mismatched resume that stops before compute. - [ ] Reuse the existing validator, simulated storage and release selection where possible. Keep packaged renders working. Cover the above with offline tests and briefly document how the next step uses the result.  Use synthetic data and mocked infrastructure. No live uploads, Modal calls, GPU work, deployment or new dispatch workflow. Execution limits and video checks belong to Step 11. Keep private inputs out of public logs.

## Acceptance criteria

1. On Linux CPU, independently validate the selected stored snapshot and prepare the job for the render worker. A valid synthetic bundle reaches the simulated GPU boundary with the validated inputs. Missing, altered or incompatible inputs stop before GPU allocation.
2. Resume only from a matching checkpoint using the original job settings, release and model pins. Show a successful resume and a mismatched resume that stops before compute.
3. Reuse the existing validator, simulated storage and release selection where possible. Keep packaged renders working. Cover the above with offline tests and briefly document how the next step uses the result.

## Milestones

| # | Work | Criterion | Status | Evidence |
| --- | --- | --- | --- | --- |

## Decisions
