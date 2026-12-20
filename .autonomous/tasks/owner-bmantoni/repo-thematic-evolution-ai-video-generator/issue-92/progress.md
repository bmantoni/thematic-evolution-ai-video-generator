# bmantoni/thematic-evolution-ai-video-generator #92

**PLANNING** · Revision 1 · 2026-12-20T12:41:50.554495+00:00

Branch task/issue-92 · PR pending

Latest activity — create

Next — Open a draft PR and attach its number.

## Original request

Step 9 · Transfer private render inputs and retrieve results from Windows  Part of [visualizer #69](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/69), following #88. As the owner, I want to prepare private storyboard files on my Windows laptop, upload them without publishing them to GitHub, and retrieve results without rebuilding the engine.  ## Scope  Implement and document the transfer commands against simulated storage and synthetic files. Use the existing manifest format in `docs/rendering.md` and review `render_inputs.py` and `tools/private_render.py` before choosing an implementation. The current validator requires Linux directory access. The owner is open to Docker Desktop with Linux containers on Windows. Recommend the simplest way to reuse the Linux validator without duplicating it. A PowerShell command that runs a container is acceptable. Native Windows execution without Docker is optional. Account for Windows links and junctions at the host boundary. Keep credentials out of validation and expose only the selected input directory read-only. Retain independent Linux validation before compute in step 10.  ## Acceptance criteria  - [ ] Demonstrate a Windows-compatible path from an owner-selected bundle to verified upload bytes. Reject unsafe paths, links or junctions, missing or undeclared payloads and hash mismatches. Never transmit files outside the chosen bundle. - [ ] Use separate private input and output storage. Identify an immutable input snapshot by its digest. Write the manifest last. An interruption must leave no selectable partial bundle. Repeating an identical upload must not overwrite a completed bundle. - [ ] Retrieve only a selected job into a fresh destination. Reject path escapes, unexpected overwrites and incomplete or changed data. Preserve the original private files and public receipts. - [ ] Preview cleanup by default. Require explicit confirmation tied to the exact selection. Fail safely if the selection changes. Prove that unrelated jobs, shared inputs and sanitized receipts survive. - [ ] Document the Windows commands and required private storage permissions. Add offline regression coverage in `tests/test_private_inputs.py` for `tools/private_inputs.py`. Run the existing offline Linux suite. Provide a separate owner-run Windows smoke check for anything hosted verification cannot exercise. Keep private filenames, content, credentials and storage locations out of public reports.  The owner authorizes AE planning under the existing repository budget. Stop for plan review before implementation. No live storage access, uploads, deletion, GPU work, deployment, promotion or merging. Keep CPU preflight and worker recovery in step 10. Record the PR and verified outcome on #69.

## Acceptance criteria

1. Demonstrate a Windows-compatible path from an owner-selected bundle to verified upload bytes. Reject unsafe paths, links or junctions, missing or undeclared payloads and hash mismatches. Never transmit files outside the chosen bundle.
2. Use separate private input and output storage. Identify an immutable input snapshot by its digest. Write the manifest last. An interruption must leave no selectable partial bundle. Repeating an identical upload must not overwrite a completed bundle.
3. Retrieve only a selected job into a fresh destination. Reject path escapes, unexpected overwrites and incomplete or changed data. Preserve the original private files and public receipts.
4. Preview cleanup by default. Require explicit confirmation tied to the exact selection. Fail safely if the selection changes. Prove that unrelated jobs, shared inputs and sanitized receipts survive.
5. Document the Windows commands and required private storage permissions. Add offline regression coverage in `tests/test_private_inputs.py` for `tools/private_inputs.py`. Run the existing offline Linux suite. Provide a separate owner-run Windows smoke check for anything hosted verification cannot exercise. Keep private filenames, content, credentials and storage locations out of public reports.

## Milestones

| # | Work | Criterion | Status | Evidence |
| --- | --- | --- | --- | --- |

## Decisions
