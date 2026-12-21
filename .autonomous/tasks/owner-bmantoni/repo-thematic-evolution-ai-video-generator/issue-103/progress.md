# bmantoni/thematic-evolution-ai-video-generator #103

**PLANNING** · Revision 1 · 2026-12-21T09:37:44.977744+00:00

Branch task/issue-103 · PR pending

Latest activity — create

Next — Open a draft PR and attach its number.

## Original request

Step 12 · Let the owner dispatch a private render on a released engine  Part of #69, following #100. As the sole owner I want to select a previously uploaded private bundle, choose a released engine and start or resume a bounded render without rebuilding the engine or putting media or credentials in GitHub.  Trace the existing Render with released engine workflow, its Python entry points and the Step 9–11 handoffs. Reuse working authorization, release selection, validation and limits. Briefly identify any missing connection between simulated storage or workers and the eventual hosted path. Keep the user-facing inputs minimal.  ## Acceptance criteria  - [ ] Accept a private job selection only from an authorized owner dispatch on reviewed main with explicit limits and approval. Reject invalid requests before provisioning. Preserve the packaged render options. - [ ] Connect a fresh request and a resume to the validated private job, original release and remaining allowance. Require verified video completion for success. Keep private data out of public workflow inputs, logs and receipts. - [ ] Demonstrate the dispatch path offline using synthetic inputs and simulated provider calls, including denial and failure without automatic retries. Clearly identify what still needs live validation.  Plan the complete path. Separate changes allowed by the current verification policy from any protected workflow or environment setup that needs owner handoff. Do not weaken policy. Step 13 will cover the full user walkthrough.  This task authorizes planning and, after plan approval, offline implementation and tests. No live uploads, Modal calls, GPU use, deployment, promotion, spending on infrastructure or merges.

## Acceptance criteria

1. Accept a private job selection only from an authorized owner dispatch on reviewed main with explicit limits and approval. Reject invalid requests before provisioning. Preserve the packaged render options.
2. Connect a fresh request and a resume to the validated private job, original release and remaining allowance. Require verified video completion for success. Keep private data out of public workflow inputs, logs and receipts.
3. Demonstrate the dispatch path offline using synthetic inputs and simulated provider calls, including denial and failure without automatic retries. Clearly identify what still needs live validation.

## Milestones

| # | Work | Criterion | Status | Evidence |
| --- | --- | --- | --- | --- |

## Decisions
