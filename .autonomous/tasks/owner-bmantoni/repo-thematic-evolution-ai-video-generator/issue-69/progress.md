# bmantoni/thematic-evolution-ai-video-generator #69

**PLANNING** · Revision 1 · 2026-12-18T08:44:38.648224+00:00

Branch task/issue-69 · PR pending

Latest activity — create

Next — Open a draft PR and attach its number.

## Original request

Milestone 15 — Render a user storyboard and starter image at configurable resolution on Modal  Follow-up to #68 and #60 under #24. Use this real feature as the next end-to-end autonomous-engineering (AE) trial. Start after the workflow cleanup lands. The owner applies the autonomous label when ready for budgeted planning. Record which steps AE performs and where a human handoff is required. The current standard integration stops at plan review.  As a creator I want to run a new storyboard and starter image on a released engine without rebuilding it for each input. I want to try higher resolutions using Modal GPU memory. Prefer a portable storyboard setting where feasible. Review the input delivery method, aspect ratio policy, hardware limits and cost estimate with the owner before live testing.  ## Acceptance criteria - [ ] Provide an owner-dispatched render path for a user-supplied storyboard, starter image and declared references. Document how to supply private inputs without publishing media or credentials. - [ ] Add optional resolution control to the storyboard and engine if needed. Preserve current behavior when omitted. Document sizing, aspect ratio, rounding and compatibility with existing boards. - [ ] Validate file paths, contents, dimensions, frame count and resource bounds before GPU work. Reject unsafe or unsupported inputs clearly. Keep private data separate from executable code. - [ ] Pin the selected release, input hashes, model inventories and effective resolution for the entire job including continuations. Preserve older releases, checkpoints and existing test targets. - [ ] Add offline tests for legacy behavior, changed inputs, invalid settings and a larger resolution. Verify generated and decoded dimensions and timing. - [ ] After explicit owner approval only, compare a baseline and a higher resolution using the same short creative inputs. Record runtime, seconds per frame, peak GPU memory if available, cost, output checks and private review links. Stop at the agreed bounds without automatic paid retries. - [ ] Document operation, limits, AE planning and execution handoffs. Obtain visual acceptance before closing.  No live dispatch, paid worker execution, release promotion or publication is authorized by this issue.

## Acceptance criteria

1. Provide an owner-dispatched render path for a user-supplied storyboard, starter image and declared references. Document how to supply private inputs without publishing media or credentials.
2. Add optional resolution control to the storyboard and engine if needed. Preserve current behavior when omitted. Document sizing, aspect ratio, rounding and compatibility with existing boards.
3. Validate file paths, contents, dimensions, frame count and resource bounds before GPU work. Reject unsafe or unsupported inputs clearly. Keep private data separate from executable code.
4. Pin the selected release, input hashes, model inventories and effective resolution for the entire job including continuations. Preserve older releases, checkpoints and existing test targets.
5. Add offline tests for legacy behavior, changed inputs, invalid settings and a larger resolution. Verify generated and decoded dimensions and timing.
6. After explicit owner approval only, compare a baseline and a higher resolution using the same short creative inputs. Record runtime, seconds per frame, peak GPU memory if available, cost, output checks and private review links. Stop at the agreed bounds without automatic paid retries.
7. Document operation, limits, AE planning and execution handoffs. Obtain visual acceptance before closing.

## Milestones

| # | Work | Criterion | Status | Evidence |
| --- | --- | --- | --- | --- |

## Decisions
