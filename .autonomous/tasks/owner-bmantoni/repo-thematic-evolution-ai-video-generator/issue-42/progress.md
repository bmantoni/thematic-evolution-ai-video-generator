# bmantoni/thematic-evolution-ai-video-generator #42

**WAITING_FOR_INPUT** · Revision 11 · 2026-12-15T09:36:11.045157+00:00

Branch task/issue-42 · PR 43

Latest activity — ask

Next — Owner review required. No execution or spending authorized.

Attention — Review proposed plan from run 49509161041. What should change?

## Original request

Planning trial: check storyboard readiness before rendering  Exercise automatic planning for bmantoni/autonomous-engineering#41. Propose a lightweight offline preflight that helps a visualizer user catch storyboard mistakes before allocating a GPU. Use existing renderer behavior as the reference. This is a planning-only trial. Stop at owner review. No implementation, deployment or rendering.  ## Acceptance criteria - [ ] Report the expected generation count, playback frame count and duration for a valid storyboard. - [ ] Identify invalid timing or missing local inputs with actionable messages and a nonzero exit. - [ ] Demonstrate compatibility with existing storyboard examples using offline tests without ComfyUI or GPU access.

## Acceptance criteria

1. Report the expected generation count, playback frame count and duration for a valid storyboard.
2. Identify invalid timing or missing local inputs with actionable messages and a nonzero exit.
3. Demonstrate compatibility with existing storyboard examples using offline tests without ComfyUI or GPU access.

## Milestones

| # | Work | Criterion | Status | Evidence |
| --- | --- | --- | --- | --- |
| 1 | Establish renderer timing and offline boundaries — Depends on none. Check: Review chain_flux.py, storyboard_timing.py and existing tests at base 89f80b2. Document timing defaults, rounding, generation counts, playback counts, duration and the current --dry-run execution path. Risk: The README does not establish exact timing formulas or whether dry-run avoids ComfyUI. Review: review | 1 | PLANNED |  |
| 2 | Define the offline preflight interface and scope — Depends on 1. Check: Propose reuse of --dry-run if compatible with existing behavior. Specify storyboard and image override handling, labeled generation and playback counts, duration in seconds and successful exit status. Risk: The existing dry-run contract may require a separate preflight option. Confirm the interface with the owner. Review: clarify | 1 | PLANNED |  |
| 3 | Specify renderer-compatible timing estimates — Depends on 1, 2. Check: Map each reported value to existing renderer calculations. Define expected results for a simple valid storyboard and a fractional timing case, including the applicable playback FPS and frame rounding. Risk: Independent calculations could diverge from renderer behavior at segment boundaries or during interpolation. Review: review | 1 | PLANNED |  |
| 4 | Define invalid timing diagnostics — Depends on 1, 2. Check: Derive invalid timing cases from storyboard_timing.py and chain_flux.py. Specify tests asserting a nonzero exit and messages identifying the offending field, timeline entry where applicable and corrective action. Risk: Assuming undocumented timing restrictions could reject valid legacy storyboards. Review: review | 2 | PLANNED |  |
| 5 | Define local input checks and override precedence — Depends on 1, 2. Check: Trace renderer path resolution for the storyboard, starter image and required workflow. Specify missing-file tests with resolved paths, corrective guidance and nonzero exits. Verify --image supersedes start_image. Risk: The demo starter may be absent on fresh checkouts. Incorrect path resolution could produce false failures. Review: review | 2 | PLANNED |  |
| 6 | Plan compatibility tests against repository examples — Depends on 3, 4, 5. Check: Inventory storyboard examples in tests, docs and samples. Include storyboard_unified_demo.json with samples/fibnacci-brigher-1.png as the documented override. Compare expected summaries with renderer-derived values and assert successful exits. Risk: Additional examples and exact demo counts remain unverified. The README gives only an approximate duration. Review: review | 3 | PLANNED |  |
| 7 | Specify offline isolation and failure regression tests — Depends on 6. Check: Define tests that fail on attempted network access, GPU initialization, rendering or external media execution. Exercise valid examples, invalid timing and missing inputs with ComfyUI unavailable. Assert no render artifacts are created. Risk: Import-time dependencies or startup checks may require separating planning from renderer initialization. Review: review | 3 | PLANNED |  |
| 8 | Submit the preflight proposal for owner review — Depends on 7. Check: Present the proposed interface, renderer references, expected outputs, diagnostic cases, offline test matrix and unresolved decisions. Map each acceptance criterion to its proposed checks and stop before implementation. Risk: Planning alone cannot establish runtime compatibility. Implementation and test execution remain outside this trial. Review: review | 3 | PLANNED |  |

## Decisions
