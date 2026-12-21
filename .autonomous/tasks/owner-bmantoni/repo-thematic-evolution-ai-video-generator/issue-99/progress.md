# bmantoni/thematic-evolution-ai-video-generator #99

**PLANNING** · Revision 1 · 2026-12-21T08:48:23.671901+00:00

Branch task/issue-99 · PR pending

Latest activity — create

Next — Open a draft PR and attach its number.

## Original request

Step 11 · Bound private renders, measure performance and verify the finished video  Part of #69, following #98. As the owner, I want a private render to stay within the limits I approve and to know how long it took and whether the video is complete before I judge it visually.  Build on the Linux CPU handoff in tools/private_render.py and docs/project-context.md. Keep this step offline. Use a simulated worker, synthetic media and the existing FFmpeg tools. No live Modal or GPU work, credentials, deployment, or dispatch workflow. The estimates in docs/rendering.md are examples only.  ## Acceptance criteria  - [ ] Use the validated inputs and original job settings for fresh and resumed work. Enforce caller-supplied time and compute spending limits across the job, including continuations. Stop at the limit or on failure without automatic retries. Demonstrate this with simulated time and costs. - [ ] Report startup, generation, total runtime and seconds per generated frame. Include peak GPU memory and billed cost when available. Distinguish unavailable measurements from estimates. Keep private content out of public results. - [ ] Independently decode the resulting video and compare dimensions, frame count, frame rate, timestamps and duration with the validated plan. Demonstrate success and rejection of incomplete or incorrect output using small synthetic videos. Preserve existing packaged renders.  Use the existing offline checks. Document how the later owner-only dispatch will use this and which measurements still need live validation.

## Acceptance criteria

1. Use the validated inputs and original job settings for fresh and resumed work. Enforce caller-supplied time and compute spending limits across the job, including continuations. Stop at the limit or on failure without automatic retries. Demonstrate this with simulated time and costs.
2. Report startup, generation, total runtime and seconds per generated frame. Include peak GPU memory and billed cost when available. Distinguish unavailable measurements from estimates. Keep private content out of public results.
3. Independently decode the resulting video and compare dimensions, frame count, frame rate, timestamps and duration with the validated plan. Demonstrate success and rejection of incomplete or incorrect output using small synthetic videos. Preserve existing packaged renders.

## Milestones

| # | Work | Criterion | Status | Evidence |
| --- | --- | --- | --- | --- |

## Decisions
