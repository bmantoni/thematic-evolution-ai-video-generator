# Engineering automation trials

[Development journal](../development-journal.md) · [Current project context](../project-context.md)

## December 14, 2026 · Reusable intake

For [issue #25](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/25), Actions created revision 1 but received 403 opening the draft. Codex opened [draft #26](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/26) through the connector. [Recovery](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49260950121) attached it at revision 2 and posted one comment. [Repeat intake](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49261087289) left the head and comment unchanged. No renderer, model or deployment ran.

## December 15, 2026 · Plan review

The automatic [planning run](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49509161041) reused a draft after the owner moved PLAN_BUDGET to repository scope. The shared ledger retained one reservation after cleanup. In an offline compatibility check, the review parser matched all 15 milestones in [draft #40](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/40). The fourth milestone asks for owner input, so only the first three can be approved together. No live decision or render was made.

## December 15, 2026 · Shared model allowance

Offline migration of the issue 42 planning record retained one reservation at its original expiry. Offline replay also recovered revision 19 of the Modal draft and selected the static inventory as its next approved check. The updated caller and review workflow use a common controller snapshot. No live model request or render was made.

## 2026-12-15 · Testing feedback before GPU use

Four different fixture colors made both feedback order and frame repetition measurable. The local renderer fed each generated result into the next request and encoded six copies per color at 1024×576 and 24 FPS. This establishes the offline timing and recursion path only. The draft remains paused pending hosted validation and separate paid approval.

### Separating the fixture from the task

Moved the policy, offline checks and build definition into this repository. The original fixture used seed 12345 at 120 BPM. Replaying with seed 90210 and 134 BPM passed all three checks, including the recursive input comparisons and decoded preview. The alternate values exercised the verifier without a model call. The hosted run remains unverified.

## 2026-12-15 · Ask the owner on the draft

The first three live milestones ended at revision 22. The next question needs
separate answers about model use, service access, environment secrets and
local planning. This repository defines those questions. The reusable framework
authenticates replies and records planning answers. Live validation is pending.

## December 15, 2026 · From manual approval to optional standing planning

[Draft #40](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/40) received a 15-milestone proposal after manual authorization. The updated caller can use an expiring allowance for subsequent owner-labeled issues. Cross-issue limits were tested locally in the framework. Live automatic planning remains unverified.

## December 17, 2026 · Adopting the standard AE workflows

[Increment 8.1](https://github.com/bmantoni/autonomous-engineering/issues/73) prepares the project for #69 without prescribing its milestones. The installer recognized both existing callers at fb7552e, recorded them and upgraded them together to 4d0adda. Trusted checks validate timing and release compatibility without the desktop dependencies. The project also declares a separately approved local rehearsal. It accepts no private files and reserves no provider spend. Live rendering retains its existing owner-only workflow.

The project adapters reproduced the public fixture with four simulated steps and 24 decoded H.264 frames at 1024×576. The verifier rejected a changed report. All 122 local tests passed with a shorter Windows temporary path and permission for the local Git concurrency test. The lightweight checks also passed without site packages. Hosted execution, artifact transfer, model behavior and live GPU results are still unverified for this adoption. No label was applied.

### December 19 follow-up · Offline test diagnostics

The second automated correction for issue #69 failed in a new interpolation test. Its temporary executable was incompatible with the offline sandbox. The original receipt did not capture the exception type. The trusted test runner now reports a bounded exception category and the test line when available. A local fixture verifies that paths and assertion data stay out of the public report.

### December 19 follow-up - Offline packaging and Windows adoption

Review of #72 caught two integration gaps outside the worker's editable paths. The offline image needs the resolution helper and video decoder. Importing the decoder no longer loads deployment code. A smoke test stages just the image inputs so the surrounding checkout cannot mask missing files. The local adoption test now separates Linux-only verification from portable checks. The trusted runner still rejects any skipped test.

## 2026-12-18 | Issue #69 owner review

Engineering intake run 18 turned the owner label into a 15-milestone draft on PR #72. Review run 43 reserved a steering slot but stopped before inference because the credential was unavailable. The controller saved an unanswered clarification. The paired AE upgrade passed drift checks. We replaced an early numbered-list shortcut with a budgeted retry through the normal model. This allows partial answers and prose without imposing a format. Live recovery remains pending. No render or implementation was started.

## 2026-12-18 | Detailed design feedback on PR #72

Run 44 recovered answers 1 through 3 via the interpreter. Run 45 rejected a 2,264-character reply before spending a slot. The adoption upgrade to AE 65ae590 allows the owner to retry that original reply under the new limit. The implementation and GPU comparison still require separate decisions.

## 2026-12-18 | Planning from recorded answers

Run 46 preserved the complete owner reply and linked it to questions 4 through 6. The old review process immediately asked for cost limits and future receipts. AE 8336ccd can reconsider the project checkout together with both replies, propose estimates and identify human handoffs. The installer upgraded both standard callers. The task draft remains separate from this integration change.

### 2026-12-18 · Recovering the second worker

Run 48 published resolution handling, then stopped when the input-validation worker flagged an implementation choice. All three configured checks passed but the suite missed the new resolution tests. Adoption now includes an additional project check for editable test modules. Recovery must keep milestone 1 and recheck the approved draft before spending another slot.

### 2026-12-18 · Exercise the actual codec in the sandbox

Run 49 published input validation and checkpoint recovery, then stopped at the editable suite. The proposed decode test would skip without FFmpeg. The old receipt could not identify other errors. We now provide both tools and require the tests to run. Diagnostics report categories and test identifiers while excluding assertion text and subtest inputs.

### 2026-12-18 · Review the public preview separately

Run 50 completed milestones 4 and 5 on draft #72 with offline codec coverage at both sizes. The next decision concerns the public one-second preview. It uses simulated inference, accepts no private files, retains a JSON report and has a zero provider budget. Adoption now lets AE ask that specific question without repeating the workers.

### 2026-12-19 · Integration gaps found before merge

Independent inspection found the missing resolution helper in the engine package and an operation runner pinned before checkpoint recovery support. The old controller failed at event 20. The updated controller replayed all 32 events on draft #72. The new adoption also enables an owner-dispatched source review and a separate pinned public preview before merge. Neither hosted workflow has been dispatched for this change.

## Removing the remaining AE integration

We removed the trial task records, policies and agent-specific checks so a future adoption can start fresh. Git history retains the experiment. The preview fixture now lives with the tests. Provisioning and rendering still use both model inventories, now in `deploy/models/`. We kept the Redux path inside the image because published releases identify files by path and hash.


## Retiring the autonomous-engineering trial workflows

We removed Engineering intake, Review engineering plans and Project operation from the visualizer after pausing AE development. The last workflow ran a simulated preview for AE drafts. The offline preview and policy checks are still available locally. The three independent Modal workflows remain unchanged, including Render with released engine for checking a release candidate. The shared concurrency group keeps those operations serialized.

The installation record and caller pins remain in Git history. This cleanup leaves model inventories, historical task evidence, credentials, release bindings and private Modal data untouched.
