# Developer reference for custom renders

For commands to run on your laptop, see [Check your storyboard and images](rendering.md).

For live work, the [owner CLI](modal.md#render-your-video) uploads directly to Modal and retrieves generated frames. The separate [GitHub Actions integration](#work-remaining-for-hosted-dispatch) below is a simulation, including resume across GPU attempts.

## Bundle format reference

1. Save the storyboard as UTF-8 JSON at the bundle root. Use `"start_image": "starter.png"` and the actual native starter. Use real PNG or JPEG images with matching file extensions. Each JPEG must end at its first image end marker. Concatenated images and trailing payloads are rejected.
2. Declare each distinct timeline `reference_image` once in the manifest. Every declared reference must be selected for at least one generated frame. A selection after the last frame or one replaced or cleared before the frame is generated does not count. For a one-second board at 4 FPS the last generated frame is at 0.75 seconds. Use `[]` for a board without references and omit the unused `refs` directory. A null reference clears a reference selection.
3. Use simple relative names with forward slashes. Each component starts with an ASCII letter or digit and may contain letters, digits, dots, underscores and hyphens. Avoid trailing dots. The maximum is four components, 96 characters per component and 240 characters overall. Absolute paths, traversal, links, duplicate names, extra directories and undeclared files are rejected. Remove incidental files such as thumbnail caches before validation.
4. The manifest generator calculates SHA-256 over the exact bytes of each payload after all edits. The inventory contains the board, starter and references. Exclude `manifest.json` itself. Use lowercase 64-character hexadecimal digests. JSON keys must be unique and numbers finite.

## Private preflight limits

These defaults come from `render_settings.RenderLimits`. They apply to the private validation API. Trusted policy can change independently of the storyboard.

| Resource | Maximum |
| --- | ---: |
| Effective image | 2,073,600 pixels, 4096 per side |
| Source image | 16,777,216 pixels, 8192 per side, 16 MiB each |
| Complete bundle | 64 MiB |
| Manifest / storyboard | 32 KiB / 256 KiB |
| References / timeline entries | 16 / 512 |
| Effective sampler schedule | At most 1,000 steps before trimming. Effective denoise must stay positive and at least the requested steps divided by 1,000 on every generated frame, including after adaptive decay. |
| Prompt / sampling steps | 4096 UTF-8 bytes / 50 steps per generated frame, including inherited workflow defaults |
| Duration | 120 seconds |
| Generation / output FPS | 30 / 60 |
| Generated / output frames | 240 / 1,440 |
| JSON depth / nodes | 16 / 8192 |

Preflight and generation round the decimal product of FPS and duration up once. At 1.1 FPS for 100 seconds this produces exactly 110 frames. For musical lengths the count uses bars, beats per bar and BPM directly. Three four-beat bars at 150 BPM produce 24 frames at 5 FPS. On resume, a historical plan can retain its earlier rounding if the reconstructed plan and archived checkpoint still match. A new render always uses the exact calculation.

Private preflight accepts fractional `generation_fps` values whose reduced decimal fraction has a numerator and denominator no larger than 1,001,000. For example, `2.4` becomes `12/5`. The renderer passes that exact rate to FFmpeg so preview timing matches preflight. Excess precision such as `4.000000001` is rejected for private inputs. Local boards outside this bound retain their previous FFmpeg parsing behavior. Preview frame counts round half frames upward, while interpolation uses nearest-even rounding.

All limits apply simultaneously. At 4 generated FPS and 24 output FPS v1.4.0 reaches both frame caps at 60 seconds. Modal v1.3.0 limits output to 1,327,104 pixels, 120 generated frames and 720 video frames (30 seconds at these rates). Storyboards cannot raise the policy. Unsupported settings, arbitrary workflow graphs, custom interpolation model names, external file references and executable bundle contents are outside this interface. Local renderer options are not automatically valid private storyboard fields.

## Developer checks

Skip these checks for ordinary bundle preparation. The Python scripts below are already in the repository. Run the commands in the indicated terminal from the repository root.

### Owner-run Windows smoke check

In PowerShell, with the validator image built, Docker Desktop running and Python 3.12 with Pillow installed, run the [synthetic transfer test](../tools/smoke_private_transfer.py).

```powershell
python -B tools/smoke_private_transfer.py
```

It creates a disposable bundle in the Windows temporary directory, checks both the PowerShell and Python upload routes, rejects junctions and hard links, retrieves a synthetic result and tests cleanup in memory. It checks that a wrong confirmation fails and the downloaded copy survives simulated cleanup. The temporary directory is removed on exit. Expect three success messages. No private files or real storage are involved.

### Validate locally

In a Linux shell with project dependencies installed, run the bundle validation tests.

```sh
python -B -m unittest discover -s tests -p test_render_inputs.py
```

For integrations, pass the selected manifest digest as `expected_manifest_sha256` to `render_inputs.validate_bundle`. Consume the validated snapshot bytes directly. A changed manifest requires a new job decision.

### Private storage permissions

For any future live adapter, restrict both private stores to the owner and explicitly authorized service identities. Give the uploader read, list and conditional create access to input snapshots, with no overwrite or delete permission. Give the worker read-only access to selected inputs and scoped creation of its own output payloads and inventory. Retrieval and preview need list and read access to the selected output job and its versions. Grant conditional removal only to the separately authorized cleanup identity for that job. Require atomic selection checks before removal. Keep sanitized receipts in a separate retention scope without cleanup access. Keep provider credentials on the trusted storage client outside validation. The in-memory locks and versions demonstrate these semantics locally and do not establish provider guarantees.

## Starting and resuming a custom render in tests

The tests call `tools.engine_release.main` twice in one Python process. The first call checks the request and chooses an engine. The second starts a simulated worker. A resume keeps the original engine and deducts time already used, even after the default engine changes.

The following fields describe synthetic test events. They are **not available in the GitHub Actions form**. Running the CLI alone cannot start a custom render because it has no storage or worker attached.

### Select and approve a private job

Use an opaque reference assigned to the uploaded snapshot. It consists of 32 lowercase hexadecimal characters. Keep its mapping to the original manifest digest in trusted private storage. The reference alone grants no access.

| `target` form | Selection |
| --- | --- |
| `private:<reference>:default` | Pin the current default release during bind. |
| `private:<reference>:<release>` | Select a registered release by its full 64-character lowercase hexadecimal ID. |
| `private:<reference>:resume:<source-run>` | Continue the latest eligible checkpoint using its positive decimal run ID and original release. |

The test event must represent a new owner request on reviewed `main`. Both actor identities must match the owner, the repository must match, and the run must be on its first attempt. `reviewed_sha` must match the checked-out commit and event SHA. Supply exactly `target`, `reviewed_sha`, `bounds_confirmed` set to `"true"`, `approve_private_render` set to `"true"` and `private_budget`. Packaged approval does not authorize a private job.

`private_budget` is a JSON string containing all six positive integer fields. This synthetic example uses the same limits as the rehearsal below.

```json
{"startup_seconds":6,"render_seconds":10,"total_seconds":12,"max_cost_micros":100,"rate_micros_per_second":3,"checkpoint_seconds":1}
```

The dispatch ceiling is 900 total seconds. Neither startup nor render seconds may exceed the total. Duplicate, missing or extra budget fields are rejected. The simulated rate and ceiling are expressed in micro-units. They provide no evidence of actual provider pricing.

### Bind, render and resume

1. `tools.engine_release.main` authorizes the event and routes private targets to an injected `PrivateDispatch`. Bind resolves the reference, validates the stored snapshot on Linux and checks release and allowance eligibility before worker execution. A missing private context fails closed.
2. Render requires the same run, reviewed commit, request and trusted evidence. It consumes the pending binding and revalidates the pinned selection. A newly promoted default cannot redirect the job. No engine rebuild or promotion is needed.
3. For a continuation, dispatch a new run with the same reference, the latest eligible source run, the original budget and fresh approval. Trusted private state must independently supply the original root and checkpoint inventory digest for that reference and source. Restore only the verified frame prefix. Previous usage reduces the available time and cost. Missing or stale state cannot establish a fresh allowance.
4. Worker acceptance or a checkpoint alone cannot establish dispatch success. The finished video must pass the probe and decode checks below. Stop on failure or exhaustion without automatic retries. Keep snapshot digests, payloads, filenames, checkpoint inventories, storage locations and credentials out of public inputs, logs and receipts.

### Exercise the offline path

Use the Linux test command in [Follow a job through a resume](#follow-a-job-through-a-resume). The dispatch cases in `tests/test_private_render.py` exercise synthetic events, private storage and worker calls. Look for a pinned default after promotion, explicit release selection, rejection before worker invocation when evidence changes, and sanitized completion only after video verification. Missing video, invalid video and exhausted limits must never produce a successful render or an automatic retry. `tests/test_engine_releases.py` covers release authorization and selection alongside the packaged options.

### Work remaining for hosted dispatch

- **Protected workflow and environment.** The owner must arrange reviewed changes to `.github/workflows/render-engine.yml` and the protected render environment. Preserve packaged targets and their approval contract. Pass the exact private request to both Python operations, enforce the existing owner and reviewed-main checks before provisioning, and restrict provider credentials to approved execution. Keep private state out of workflow outputs and artifacts.
- **Durable private storage.** Connect the uploader to an access-controlled reference lookup and immutable snapshot storage. Persist the pending binding between bind and render, plus the private registry, original release, checkpoint evidence, output inventory and cumulative allowance across runs. Consume bindings and update usage atomically so concurrent or stale continuations cannot spend the same allowance twice. The in-memory fixtures last only one session.
- **Hosted worker.** Supply a trusted adapter for the selected released engine, validated inputs and verified checkpoint prefix. Enforce time and cost limits and shutdown at the provider boundary, record actual usage, return the finished video for independent validation and retain the result privately for retrieval. The offline dispatch has no hosted adapter.
- **Live validation.** After separate authorization, demonstrate retrieval of a previous upload across sessions, denial before provisioning, release pinning, checkpoint recovery with reduced allowance, failure without retry, timely shutdown and actual billing within approved bounds. Check public logs and receipts for disclosure, verify private retrieval and decode the delivered video. Owner visual acceptance remains separate.

## Bounded private render rehearsal

On Linux, pass a trusted `RenderBudget` to `tools.private_render.run_private` to simulate a job with time and cost limits. Without a budget, a new job exercises CPU preflight alone. The simulation reuses the packaged timeout logic and leaves the packaged defaults intact. It does not allocate a GPU or measure a provider bill.

### Follow a job through a resume

The [offline tests](../tests/test_private_render.py) provide working examples with synthetic storage and workers. From the repository root in a Linux shell with the test dependencies, FFmpeg and FFprobe, run the following command.

```sh
python -B -m unittest discover -s tests -p test_private_render.py
```

1. **Start.** In `test_pinned_allowance_spans_fresh_and_two_verified_resumes`, the owner supplies `RenderBudget(6, 10, 12, 100, 3)`. This allows six startup seconds, ten render seconds and twelve total seconds, with a cost ceiling of 100 micro-units at three per second. The effective sandbox limit is the smaller of total seconds and the whole seconds the cost ceiling buys.
2. **Charge the attempt.** The worker yields `('startup', 1)` and `('render', 2)` before doing the corresponding work. Each attempt also reserves and charges one checkpoint second by default. Four seconds and 12 micro-units have been used. Keep the returned registry private and retain the same simulated storage.
3. **Resume.** Use a new run ID, `resume:<latest-run>`, the original `expected_root` and a trusted `checkpoint_sha256`. The worker receives the validated bytes and verified checkpoint prefix. Continue at the first unfinished frame. The original budget carries forward with eight total seconds left. A second identical attempt leaves four. The in-memory ledger prevents reuse of a stale allowance within the session. An overrun or worker failure closes the job without automatic retry.
4. **Finish.** For a completed render, pass a trusted local path as `finished_video`. Omit it for checkpoint-only work. FFprobe checks dimensions, frame count, rate, duration and every frame timestamp against the plan. FFmpeg separately decodes and counts frames. Only a successful report with a `video` entry establishes video completion. Visual acceptance still belongs to the owner.

### Read the report

A measured worker returns `completed_frames` including restored frames, plus optional `generation_seconds`, `peak_gpu_memory_bytes` and `billed_cost_micros`. Generation time defaults to the render interval. The sanitized report separates `attempt` and `cumulative` values. Seconds per generated frame excludes restored frames and is unavailable when no new frames were generated. Missing measurements are `None`. Estimated cost uses elapsed time and the configured rate. Keep the registry, payloads, filenames and checkpoint contents private.

Future owner-only dispatch must persist trusted usage across processes, supply approved limits and pricing, enforce real timeouts including shutdown and reconcile provider measurements. The offline worker declares its own intervals, so this rehearsal cannot establish live spending enforcement.

## Proposed Modal delivery and retention

A dedicated private input Volume would let the owner upload data from a laptop without rebuilding or publishing the engine. Use a separate private output Volume to prevent rendered files from entering the verified input inventory. Before adoption, confirm that workspace membership and Volume permissions restrict access to the owner. Keep authentication in the owner's local Modal configuration and protected execution environment.

Recommended organization is `inputs/<opaque-bundle-id>/` on the input Volume and `jobs/<opaque-job-id>/` on the output Volume. Use a fresh ID for every changed bundle or job. Mount inputs read-only where supported, validate the snapshot and keep executable engine code in the selected release. Volume contents can change, so a directory name alone cannot pin a run.

Camera holds retain the full source sequence and skip sampling only. A held step records `hold_anchor` in the plan. A value of −1 selects the fitted starter. Other values identify a generated source frame. Resume reconstructs the cumulative camera transform from the plan and reads that anchor from the verified checkpoint. New checkpoints record `feedback_algorithm` as `guarded-v1`. Earlier checkpoints continue with their original weighted blend when resumed on a compatible engine. Job-level engine pins still apply.

New local checkpoints pin the storyboard interpolation flag, model and CRF, using defaults of disabled, `rife-v4` and 17. Recovery compares these settings with the archived storyboard before repairing frames. `--skip-interpolation` defers execution without changing the storyboard identity. Older manifests without interpolation metadata use the archived storyboard when available. Historical version 1 checkpoints without either record cannot establish the original interpolation settings.

Preview encoding rounds a half-frame upward. Interpolation uses nearest-even rounding and requires at least two generated frames and a higher output rate. A preview-only board can produce one output frame from a half-frame interval.

The future dispatcher should freeze the release digest, model inventories, manifest and payload hashes, effective dimensions, timing and policy for the entire job, including continuations. Require a matching checkpoint and original pins on recovery. Preserve existing packaged targets and older releases. Do not silently switch to a newer release or retry a paid attempt.

Retain inputs and outputs separately until the owner explicitly deletes them. A live cleanup adapter must preserve the simulator's preview and exact versioned confirmation guarantees for the selected private output job. Keep non-sensitive execution receipts indefinitely, separate from media. Exclude raw paths, prompts, private links and credentials from public evidence. Provide authenticated review access privately. Storage retention incurs costs beyond GPU runtime.

## Proposed L40S comparison

Use one L40S at a time and the same native 1536 × 864 starter, references, release, model inventories, prompts, seeds, sampling, camera and interpolation settings. Change only the storyboard resolution. Compare the 1024 × 576 Lanczos baseline with native 1536 × 864. Both use 120 recursive frames and 720 finished frames over 30 seconds at 24 FPS. Review successive generations for emerging fine detail and complexity, including whether extra detail persists or degrades during feedback.

The [historical benchmark](../deploy/proof/README.md#matched-benchmark) recorded a 55.5-second first L40S frame and a 7.1-second mean for subsequent frames at 1024 × 576 with 20 steps. The [benchmark](journal/milestone-11.md#2026-12-16---milestone-111-benchmark-results) records the measured timings. Extrapolating gives 55.5 + 119 × 7.1 ≈ 900 seconds of generation. Native resolution has 2.25 times as many pixels. Assuming proportional generation time gives roughly 2026 seconds. Memory pressure, attention cost, Redux, model loading and real interpolation could change these estimates substantially.

For planning only, use the historical proof profile's approximate $0.61 per 900 seconds of compute. Allow an illustrative additional five minutes per run for startup, encoding, interpolation and shutdown. Recheck current rates, model requirements and available GPU memory before seeking approval.

| Proposed run | Estimated generation | Estimated compute including overhead | Recommended total worker timeout | Proposed compute ceiling |
| --- | ---: | ---: | ---: | ---: |
| Baseline | 15 min | $0.81 | 30 min | $1.25 |
| Native | 34 min | $1.58 | 60 min | $2.50 |

The provisional combined estimate is about $2.39 with a proposed $3.75 compute ceiling. Storage and GitHub charges are additional. These planning bounds exceed the existing proof sandbox's 900-second lifetime. They do not alter any workflow limits or grant spending authority. Enforce the approved time and spending bounds before dispatch, including shutdown and any continuation. Stop on failure, memory exhaustion or a reached bound. No automatic paid retries.

Record startup, generation and total elapsed time separately, generation seconds per generated frame, peak GPU memory if available, actual billed cost and cost per generated frame. Decode each result and check dimensions on every frame, 720 frames, 24 FPS, timestamps and 30-second duration. Compare native-to-baseline runtime and cost ratios and document missing measurements. Give the owner private review links for both outputs.
