# Check a private storyboard bundle

Use this guide to check your storyboard and images on a Windows laptop before a future cloud render. The files stay on your laptop. The upload is simulated in memory and does not start a render. For a live packaged preview, see [Running on Modal](modal.md#run-a-packaged-preview).

## Windows transfers with simulated storage

**Where to type:** Open PowerShell in the repository folder containing `chain_flux.py`. Start Docker Desktop in Linux container mode. Copy each PowerShell command below into that terminal and press Enter. [The script](../tools/check-bundle.ps1) is already in the repository. You do not need to save a script, start Python, install ComfyUI or enter credentials.

### Prepare the validator once

Run this once and repeat when the validator code changes. The first build downloads the Python base image and Pillow. It copies only the required public files into the build.

```powershell
.\tools\check-bundle.ps1 -Build
```

A successful build prints an image ID starting with `sha256:`. The script remembers the image by its name, `private-uploader:local`. You can close PowerShell between runs.

### Assemble a private bundle

In File Explorer, create a new private folder **outside** the repository, such as `C:\Private\bundle`. Use an ordinary local NTFS folder outside OneDrive. Put only the storyboard, starter image and any reference images inside it. This is an example folder layout, not a command.

```text
C:\Private\bundle\
  board.json
  starter.png
  refs\
    one.png
```

- Save the storyboard as `board.json` in UTF-8. You can start with [this example storyboard](storyboards.md#prepare-a-matched-pair). Paste the JSON into the file using a text editor.
- Set `start_image` to the starter's filename, such as `starter.png`. For a reference, use a relative path with forward slashes such as `refs/one.png` in `reference_image`. If there are no references, omit the `refs` folder.
- Keep the folder unchanged while checking it. Leave `manifest.json` out on the first run. The script creates it from the storyboard and exact file contents.

### Simulate an upload with Docker Desktop

**New bundle:** In the same repository folder, run this command. Replace the quoted example path with your folder. Keep the quotes, especially if the path contains spaces.

```powershell
.\tools\check-bundle.ps1 -Bundle 'C:\Private\bundle' -CreateManifest
```

The script checks the files, writes a new `manifest.json` and tests the upload. It refuses to replace an existing manifest.

**Existing bundle:** If you already have a manifest, use this command instead. It checks the saved hashes without modifying your files.

```powershell
.\tools\check-bundle.ps1 -Bundle 'C:\Private\bundle'
```

**Success looks like this** in the terminal. This line is output.

```text
Simulated upload, selection and repeat passed. No remote upload or render.
```

**You're done.** No files are sent to Modal. The remaining sections are for troubleshooting and development.

## Troubleshooting

| Symptom | What to do |
| --- | --- |
| Script not found | In PowerShell, open the folder that contains both `tools` and `chain_flux.py`. |
| Docker cannot find the image or engine | Start Docker Desktop with Linux containers and run the build command again. |
| Manifest already exists | Omit `-CreateManifest` to verify the existing bundle. |
| Storyboard or image changed | Copy the updated files into a new folder without the old manifest and use `-CreateManifest`. Even whitespace changes the storyboard hash. |
| Validation fails | Check filenames and [limits](#private-preflight-limits). Remove extra files such as thumbnail caches. Ensure each declared reference is used by a generated frame. |
| Link check fails | Use regular copies on a local NTFS drive. The script checks links and junctions before mounting the folder read-only. It requires Windows `fsutil` to verify file link counts. |

## Bundle format reference

1. Save the storyboard as UTF-8 JSON at the bundle root. Use `"start_image": "starter.png"` and the actual native starter. Use real PNG or JPEG images with matching file extensions. Each JPEG must end at its first image end marker. Concatenated images and trailing payloads are rejected.
2. Declare each distinct timeline `reference_image` once in the manifest. Every declared reference must be selected for at least one generated frame. A selection after the last frame or one replaced or cleared before the frame is generated does not count. For a one-second board at 4 FPS the last generated frame is at 0.75 seconds. Use `[]` for a board without references and omit the unused `refs` directory. A null reference clears a reference selection.
3. Use simple relative names with forward slashes. Each component starts with an ASCII letter or digit and may contain letters, digits, dots, underscores and hyphens. Avoid trailing dots. The maximum is four components, 96 characters per component and 240 characters overall. Absolute paths, traversal, links, duplicate names, extra directories and undeclared files are rejected. Remove incidental files such as thumbnail caches before validation.
4. The manifest generator calculates SHA-256 over the exact bytes of each payload after all edits. The inventory contains the board, starter and references. Exclude `manifest.json` itself. Use lowercase 64-character hexadecimal digests. JSON keys must be unique and numbers finite.

## Private preflight limits

These defaults come from `render_settings.RenderLimits`. They apply to the private validation API. Trusted policy can change independently of the storyboard.

| Resource | Maximum |
| --- | ---: |
| Effective image | 1,327,104 pixels, 4096 per side |
| Source image | 16,777,216 pixels, 8192 per side, 16 MiB each |
| Complete bundle | 64 MiB |
| Manifest / storyboard | 32 KiB / 256 KiB |
| References / timeline entries | 16 / 512 |
| Effective sampler schedule | At most 1,000 steps before trimming. Effective denoise must stay positive and at least the requested steps divided by 1,000 on every generated frame, including after adaptive decay. |
| Prompt / sampling steps | 4096 UTF-8 bytes / 50 steps per generated frame, including inherited workflow defaults |
| Duration | 120 seconds |
| Generation / output FPS | 30 / 60 |
| Generated / output frames | 120 / 720 |
| JSON depth / nodes | 16 / 8192 |

Preflight and generation round the decimal product of FPS and duration up once. At 1.1 FPS for 100 seconds this produces exactly 110 frames. For musical lengths the count uses bars, beats per bar and BPM directly. Three four-beat bars at 150 BPM produce 24 frames at 5 FPS. On resume, a historical plan can retain its earlier rounding if the reconstructed plan and archived checkpoint still match. A new render always uses the exact calculation.

Private preflight accepts fractional `generation_fps` values whose reduced decimal fraction has a numerator and denominator no larger than 1,001,000. For example, `2.4` becomes `12/5`. The renderer passes that exact rate to FFmpeg so preview timing matches preflight. Excess precision such as `4.000000001` is rejected for private inputs. Local boards outside this bound retain their previous FFmpeg parsing behavior. Preview frame counts round half frames upward, while interpolation uses nearest-even rounding.

All limits apply simultaneously. At 4 generated FPS and 24 output FPS, 30 seconds already reaches both frame caps. A 31-second board at those rates is rejected. Native 1536 × 864 reaches the pixel ceiling exactly. Storyboards cannot raise the policy. Unsupported settings, arbitrary workflow graphs, custom interpolation model names, external file references and executable bundle contents are outside this interface. Local renderer options are not automatically valid private storyboard fields.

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

New local checkpoints pin the storyboard interpolation flag, model and CRF, using defaults of disabled, `rife-v4` and 17. Recovery compares these settings with the archived storyboard before repairing frames. `--skip-interpolation` defers execution without changing the storyboard identity. Older manifests without interpolation metadata use the archived storyboard when available. Historical version 1 checkpoints without either record cannot establish the original interpolation settings.

Preview encoding rounds a half-frame upward. Interpolation uses nearest-even rounding and requires at least two generated frames and a higher output rate. A preview-only board can produce one output frame from a half-frame interval.

The future dispatcher should freeze the release digest, model inventories, manifest and payload hashes, effective dimensions, timing and policy for the entire job, including continuations. Require a matching checkpoint and original pins on recovery. Preserve existing packaged targets and older releases. Do not silently switch to a newer release or retry a paid attempt.

Retain inputs and outputs separately until the owner explicitly deletes them. A live cleanup adapter must preserve the simulator's preview and exact versioned confirmation guarantees for the selected private output job. Keep non-sensitive execution receipts indefinitely, separate from media. Exclude raw paths, prompts, private links and credentials from public evidence. Provide authenticated review access privately. Storage retention incurs costs beyond GPU runtime.

## Proposed L40S comparison

Use one L40S at a time and the same native 1536 × 864 starter, references, release, model inventories, prompts, seeds, sampling, camera and interpolation settings. Change only the storyboard resolution. Compare the 1024 × 576 Lanczos baseline with native 1536 × 864. Both use 120 recursive frames and 720 finished frames over 30 seconds at 24 FPS. Review successive generations for emerging fine detail and complexity, including whether extra detail persists or degrades during feedback.

The [historical benchmark](../deploy/proof/README.md#matched-benchmark) recorded a 55.5-second first L40S frame and a 7.1-second mean for subsequent frames at 1024 × 576 with 20 steps. The [development journal](development-journal.md) records the measured timings. Extrapolating gives 55.5 + 119 × 7.1 ≈ 900 seconds of generation. Native resolution has 2.25 times as many pixels. Assuming proportional generation time gives roughly 2026 seconds. Memory pressure, attention cost, Redux, model loading and real interpolation could change these estimates substantially.

For planning only, use the historical proof profile's approximate $0.61 per 900 seconds of compute. Allow an illustrative additional five minutes per run for startup, encoding, interpolation and shutdown. Recheck current rates, model requirements and available GPU memory before seeking approval.

| Proposed run | Estimated generation | Estimated compute including overhead | Recommended total worker timeout | Proposed compute ceiling |
| --- | ---: | ---: | ---: | ---: |
| Baseline | 15 min | $0.81 | 30 min | $1.25 |
| Native | 34 min | $1.58 | 60 min | $2.50 |

The provisional combined estimate is about $2.39 with a proposed $3.75 compute ceiling. Storage and GitHub charges are additional. These planning bounds exceed the existing proof sandbox's 900-second lifetime. They do not alter any workflow limits or grant spending authority. Enforce the approved time and spending bounds before dispatch, including shutdown and any continuation. Stop on failure, memory exhaustion or a reached bound. No automatic paid retries.

Record startup, generation and total elapsed time separately, generation seconds per generated frame, peak GPU memory if available, actual billed cost and cost per generated frame. Decode each result and check dimensions on every frame, 720 frames, 24 FPS, timestamps and 30-second duration. Compare native-to-baseline runtime and cost ratios and document missing measurements. Give the owner private review links for both outputs.
