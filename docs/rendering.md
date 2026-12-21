# Private render preparation

## Available today

The local renderer supports [portable sizing](storyboards.md). `render_inputs.validate_bundle` validates a data-only private bundle offline and returns an in-memory snapshot and render plan. It creates no output. The [released-engine workflow](../deploy/proof/README.md) continues to use its packaged inputs. The [Windows transfer walkthrough](#windows-transfers-with-simulated-storage) exercises the offline transfer APIs. Live storage and owner dispatch for custom bundles remain future work.

## Windows transfers with simulated storage

For an upload rehearsal you need only PowerShell and Docker Desktop running Linux containers. Start in the project root. Use private, owner-controlled NTFS folders outside synced or shared locations. Keep the tree unchanged during transfer. The checks catch accidental mistakes and assume no competing local writers. The optional full retrieval and cleanup exercise also uses 64-bit Python 3.12 on Windows. Keep one Python session open because each `PrivateStorage` instance holds two independent stores in memory. Exiting loses both stores. Downloaded files remain on disk. No engine rebuild, Modal account, GPU or storage credentials are needed.

### Prepare the validator once

Use a trusted local Docker context without credential or proxy injection. Build a small validator image from the same reviewed source revision as the host tool. This one-time preparation requires access to the Python base image and Pillow package unless already supplied locally. Use a fresh build directory containing only the listed public sources. Never use a bundle, home directory or working tree containing private data as the build context. Rebuild when validator code or dependencies change.

```powershell
$ErrorActionPreference = 'Stop'
$build = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $build | Out-Null
New-Item -ItemType Directory -Path (Join-Path $build 'tools') | Out-Null
Copy-Item -LiteralPath render_inputs.py,render_settings.py,render_validation.py,storyboard_resolution.py,storyboard_timing.py,chain_flux.py,checkpoint_store.py,flux-fp16-image-to-image.json -Destination $build
Copy-Item -LiteralPath tools/private_inputs.py -Destination (Join-Path $build 'tools')
@'
FROM python:3.12-slim
WORKDIR /validator
RUN python -m pip install --no-cache-dir Pillow
COPY . .
ENTRYPOINT ["python","-B","tools/private_inputs.py"]
'@ | docker build -t private-uploader:local -q -f - $build
if ($LASTEXITCODE -ne 0) { throw 'Validator build failed' }
```

Save the resulting local image ID for the optional Python exercise.

### Simulate an upload with Docker Desktop

Prepare a [private bundle](#assemble-a-private-bundle). Its manifest names the storyboard, starter and references, so you only supply one directory. Paste this function into PowerShell once per session. Use the built-in Windows fsutil tool to check that each file has exactly one link. If the check is unavailable, stop and use the Python session below. Check Windows links before the read-only mount because Docker can hide their Windows attributes. The container validates, publishes in memory, selects and repeats the upload. All stored data disappears on exit. No files go to a remote service and no render starts.

```powershell
function Invoke-UploadCheck([string]$Bundle) {
    $ErrorActionPreference = 'Stop'
    if ($Bundle -notmatch '^[A-Za-z]:\\[^,"]+$' -or $Bundle -match '(^|\\)\.\.?(\\|$)') {
        throw 'Choose an absolute local bundle folder'
    }
    function Assert-OrdinaryItem($Item) {
        if ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw 'Links and junctions are unsupported'
        }
        if (!$Item.PSIsContainer) {
            $links = @(& fsutil.exe hardlink list $Item.FullName 2>$null)
            if ($LASTEXITCODE -ne 0 -or $links.Count -ne 1) {
                throw 'Expected one verified file link'
            }
        }
    }
    function Test-BundleTree($Folder) {
        foreach ($item in Get-ChildItem -LiteralPath $Folder -Force) {
            Assert-OrdinaryItem $item
            if ($item.PSIsContainer) { Test-BundleTree $item.FullName }
        }
    }
    $root = Get-Item -LiteralPath $Bundle -Force
    if (!$root.PSIsContainer -or !$root.Parent) { throw 'Choose a bundle folder' }
    for ($dir = $root; $dir; $dir = $dir.Parent) { Assert-OrdinaryItem $dir }
    Test-BundleTree $root.FullName
    docker run --rm --pull=never --network=none --read-only `
        --tmpfs /tmp:rw,noexec,nosuid,nodev,size=96m `
        --mount "type=bind,source=$($root.FullName),target=/bundle,readonly" `
        private-uploader:local simulate-upload
    if ($LASTEXITCODE -ne 0) { throw 'Simulation failed' }
}
Invoke-UploadCheck 'C:\Private\bundle'
```

### Optional Python transfer session

This second route lets you keep simulated storage alive for retrieval and cleanup. Use the image ID (`sha256:` followed by hexadecimal digits) from the build. Use a trusted image and local daemon because both can see selected bytes. The host rejects unsafe components, links and reparse points, including junctions, and captures the selected tree before starting Docker. Only captured names and bytes travel on standard input. There are no host bind mounts. The container runs with networking disabled, no image pull, a read-only root filesystem and temporary scratch space. The host checks the returned digest map against the captured bytes. The validator needs no storage access. Do not pass secrets through the image, Docker configuration or environment. Keep the input directory free of unrelated files because validation must inspect the entire captured inventory before publication.

### Upload and select a snapshot

Prepare the [bundle](#assemble-a-private-bundle) outside the repository. Use a local absolute drive path with ordinary directories throughout. Avoid synced folders, device paths, mapped shares and junctions. In PowerShell start `python -B` and enter the following Python commands at the prompt. Enter paths without surrounding quotes when prompted. Keep the session and all identifiers private.

```python
from pathlib import Path
from tools.private_inputs import PrivateStorage, upload_bundle, select_snapshot, retrieve_job, cleanup_job
storage = PrivateStorage()
image = input('Trusted local validator image ID: ')
source = Path(input('Absolute bundle directory: '))
pin = upload_bundle(source, storage, image=image)
snapshot = select_snapshot(storage, pin, image=image)
assert snapshot.manifest_sha256 == pin
assert upload_bundle(source, storage, image=image) == pin
```

`pin` is the lowercase SHA-256 of the original manifest bytes. Keep it in trusted private job state. Payloads are created conditionally under `snapshots/<pin>/`, checked against the complete payload inventory and committed with `manifest.json` last. An interrupted upload without the marker cannot be selected. Retry unchanged bytes to resume a matching partial upload or reuse a complete snapshot. A conflict fails without replacing stored objects. Changing the manifest produces a different pin. Step 10 must independently validate the pinned inputs on Linux before compute. Laptop validation alone cannot authorize a render.

### Retrieve one synthetic job

The simulator has no worker. In the same Python session create a tiny synthetic result and its trusted inventory pin. In a future integration obtain this pin independently from trusted job state. Never trust an inventory digest supplied only by the output store.

```python
import hashlib, json
job = 'smoke'
prefix = 'jobs/' + job + '/'
data = b'synthetic result'
record = {'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
raw = json.dumps({'version': 1, 'job_id': job, 'files': {'result.txt': record}}).encode('utf-8')
output_pin = hashlib.sha256(raw).hexdigest()
created = storage.outputs.create(prefix + 'result.txt', data)
assert created
created = storage.outputs.create(prefix + 'inventory.json', raw)
assert created
parent = Path(input('Existing absolute private output parent: '))
destination = parent / 'smoke-result'
result = retrieve_job(storage, job, output_pin, destination)
assert (result / 'result.txt').read_bytes() == data
```

Choose an owner-only parent outside the bundle with no links or junctions. The destination must be fresh. Retrieval checks the exact job inventory, relative paths, lengths and SHA-256 values, stages payloads beside the destination and publishes without replacement. The inventory stays in storage. If retrieval fails, investigate privately and choose a fresh destination before retrying. Preserve existing results.

### Preview and confirm cleanup

Run the preview alone first. Inspect the listing only in a private terminal. Each entry includes the object key, version, size and digest. Confirm the store, job, inventory pin and every object before proceeding.

```python
preview = cleanup_job(storage, job, output_pin)
print(preview)
```

Only after deciding to remove that exact simulated output job, run this separate command in the same session.

```python
removed = cleanup_job(storage, job, output_pin, confirm=preview.confirmation)
```

The confirmation binds the store identity and full versioned selection. Changes invalidate it, including replacement with identical bytes at a new version. Stop and review a new preview on failure. Do not automate reconfirmation. Cleanup excludes inputs, other jobs, receipts outside `jobs/` and the downloaded copy. Shared inputs have no authoritative reference index and are ineligible for cleanup.

### Private storage permissions

For any future live adapter, restrict both private stores to the owner and explicitly authorized service identities. Give the uploader read, list and conditional create access to input snapshots, with no overwrite or delete permission. Give the worker read-only access to selected inputs and scoped creation of its own output payloads and inventory. Retrieval and preview need list and read access to the selected output job and its versions. Grant conditional removal only to the separately authorized cleanup identity for that job. Require atomic selection checks before removal. Keep sanitized receipts in a separate retention scope without cleanup access. Keep provider credentials on the trusted storage client outside validation. The in-memory locks and versions demonstrate these semantics locally and do not establish provider guarantees.

### Owner-run Windows smoke check

Hosted Linux checks simulate the Docker subprocess and Windows boundary. They cannot establish actual Windows filesystem behavior, junction rejection or Docker Desktop operation. Use only synthetic data on a local NTFS drive. Prepare a fresh owner-only working directory outside the repository. Install Pillow in the host Python environment for fixture creation only. Start `python -B` from the project root and run the following before the upload example.

```python
from pathlib import Path
from PIL import Image
import hashlib, json
work = Path(input('Existing absolute synthetic working directory: '))
source = work / 'bundle'
source.mkdir()
Image.new('RGB', (64, 32), 'blue').save(source / 'start.png')
board = {'duration': 1, 'start_image': 'start.png', 'timeline': [{'seconds': 0, 'denoise': 0.4}]}
with (source / 'board.json').open('x', encoding='utf-8') as f:
    f.write(json.dumps(board))

hashes = {name: hashlib.sha256((source / name).read_bytes()).hexdigest() for name in ('board.json', 'start.png')}
manifest = {'version': 1, 'storyboard': 'board.json', 'starter': 'start.png', 'references': [], 'sha256': hashes}
with (source / 'manifest.json').open('x', encoding='utf-8') as f:
    f.write(json.dumps(manifest))

```

1. Run the upload and selection example in this session, supplying the synthetic bundle path. Expect successful repeated publication with the same pin. Confirm Docker Desktop used the local Linux image without a host mount.
2. In a second PowerShell window set `$work` to the same synthetic working directory and run `New-Item -ItemType Junction -Path (Join-Path $work 'alias') -Target (Join-Path $work 'bundle')`. In Python try `upload_bundle(work / 'alias', storage, image=image)`. Expect `Private input capture or validation failed`. The alias points to an otherwise valid bundle, so a successful upload indicates a host boundary failure. Repeat with a directory symbolic link where Windows permits it.
3. Run the synthetic retrieval example with the working directory as parent. Repeat `retrieve_job(storage, job, output_pin, destination)` and expect `Private job retrieval failed`. Verify the original downloaded bytes remain unchanged.
4. Preview cleanup, then try `cleanup_job(storage, job, output_pin, confirm='wrong')`. Expect `Private job cleanup failed` and an unchanged preview. Review and confirm the original selection. Check `storage.outputs.inventory(prefix) == {}`, `select_snapshot(storage, pin, image=image).manifest_sha256 == pin` and `(result / 'result.txt').read_bytes() == data`.
5. After the Python exercise, load the PowerShell function and run the following in the second window. The first invocation should pass. The second must stop before Docker with `Expected one verified file link`. Use a fresh synthetic directory for future checks because the extra link stays in place.

```powershell
$bundle = Join-Path $work 'bundle'
Invoke-UploadCheck $bundle
New-Item -ItemType HardLink -Path (Join-Path $work 'extra') -Target (Join-Path $bundle 'start.png') | Out-Null
Invoke-UploadCheck $bundle
```

6. Keep all transcripts private. Report only the platform, check categories and pass or fail. Exclude filenames, paths, object keys, identifiers, hashes, tokens, content, credentials, storage locations and raw diagnostics. No live storage or compute is part of this check.

## Assemble a private bundle

Work outside the repository in a private directory on your laptop. Keep credentials, executable code, model weights and generated outputs outside the bundle. Never attach private media, prompts, manifests or access tokens to public issues, commits or workflow logs.

Create a separate directory for each variant. For the [example storyboard](storyboards.md#prepare-a-matched-pair), use this layout.

```text
baseline/
  manifest.json
  board.json
  starter.png
  refs/
    one.png
```

1. Save the storyboard as UTF-8 JSON at the bundle root. Use `"start_image": "starter.png"` and the actual native starter. Use real PNG or JPEG images with matching file extensions. Each JPEG must end at its first image end marker. Concatenated images and trailing payloads are rejected.
2. Declare each distinct timeline `reference_image` once in the manifest. Every declared reference must be selected for at least one generated frame. A selection after the last frame or one replaced or cleared before the frame is generated does not count. For a one-second board at 4 FPS the last generated frame is at 0.75 seconds. Use `[]` for a board without references and omit the unused `refs` directory. A null reference clears a reference selection.
3. Use simple relative names with forward slashes. Each component starts with an ASCII letter or digit and may contain letters, digits, dots, underscores and hyphens. Avoid trailing dots. The maximum is four components, 96 characters per component and 240 characters overall. Absolute paths, traversal, links, duplicate names, extra directories and undeclared files are rejected. Remove incidental files such as thumbnail caches before validation.
4. Calculate SHA-256 over the exact bytes of each payload after all edits. The inventory contains the board, starter and references. Exclude `manifest.json` itself. Use lowercase 64-character hexadecimal digests. JSON keys must be unique and numbers finite.

The following optional Python example runs from the bundle directory after placing the three payload files. It uses exclusive creation so an existing manifest is preserved. Adjust the filenames together with the board when preparing other bundles.

```python
from hashlib import sha256
import json
from pathlib import Path

board = 'board.json'
starter = 'starter.png'
references = ['refs/one.png']
names = [board, starter, *references]
manifest = {
    'version': 1,
    'storyboard': board,
    'starter': starter,
    'references': references,
    'sha256': {name: sha256(Path(name).read_bytes()).hexdigest() for name in names},
}
with Path('manifest.json').open('x', encoding='utf-8') as target:
    json.dump(manifest, target, indent=2, sort_keys=True)
```

Make a fresh `native/` bundle for the second resolution. Copy the unchanged media and change only the board's resolution before creating its manifest. Preserve both manifests privately. Even whitespace changes alter the board digest.

## Validate locally

Use a Linux environment with no-follow directory access and the project dependencies. From the project root, the following Python example assumes `~/private-renders/baseline` contains the bundle and `~/private-renders` is an existing trusted directory. The output path must be separate from the input tree and must not exist.

```python
from pathlib import Path
from render_inputs import validate_bundle

parent = Path.home() / 'private-renders'
bundle = validate_bundle(parent / 'baseline', parent / 'baseline-output')
plan = bundle.plan
print(plan.width, plan.height, plan.generated_frames, plan.output_frames)
```

The baseline example should report `1024 576 120 720`. For the native bundle use `native` and `native-output` and expect `1536 864 120 720`. Validation checks the inventory, digests, image contents, sizing, timeline and resource bounds before any GPU work. It does not establish GPU capacity or model availability.

Keep `bundle.manifest_sha256` in trusted private job state. Pass the original digest as `expected_manifest_sha256` on subsequent validation. A changed payload fails its hash check and a rewritten manifest fails the original pin. Use the returned snapshot bytes for consumption so later filesystem changes cannot alter validated inputs. A new manifest requires a new job decision.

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

## Private dispatch and hosted handoff

Step 12 rehearses the Python dispatch path offline with synthetic uploads and a simulated worker. The current **Render with released engine** workflow still accepts packaged selections only. The request below describes the offline contract for a future hosted integration. It cannot retrieve a bundle from an earlier upload session.

### Select and approve a private job

Use an opaque reference assigned to the uploaded snapshot. It consists of 32 lowercase hexadecimal characters. Keep its mapping to the original manifest digest in trusted private storage. The reference alone grants no access.

| `target` form | Selection |
| --- | --- |
| `private:<reference>:default` | Pin the current default release during bind. |
| `private:<reference>:<release>` | Select a registered release by its full 64-character lowercase hexadecimal ID. |
| `private:<reference>:resume:<source-run>` | Continue the latest eligible checkpoint using its positive decimal run ID and original release. |

The owner must initiate a new manual dispatch on reviewed `main`. Both actor identities must match the owner, the repository must match, and the run must be on its first attempt. `reviewed_sha` must match the checked-out commit and event SHA. Supply exactly `target`, `reviewed_sha`, `bounds_confirmed` set to `"true"`, `approve_private_render` set to `"true"` and `private_budget`. Packaged approval does not authorize a private job.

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
- **Durable private storage.** Connect the Step 9 upload to an access-controlled reference lookup and immutable snapshot storage. Persist the pending binding between bind and render, plus the private registry, original release, checkpoint evidence, output inventory and cumulative allowance across runs. Consume bindings and update usage atomically so concurrent or stale continuations cannot spend the same allowance twice. The in-memory fixtures last only one session.
- **Hosted worker.** Supply a trusted adapter for the selected released engine, validated Step 10 inputs and verified checkpoint prefix. Enforce Step 11 limits and shutdown at the provider boundary, record actual usage, return the finished video for independent validation and retain the result privately for retrieval. The offline dispatch has no hosted adapter.
- **Live validation.** After separate authorization, demonstrate retrieval of a previous upload across sessions, denial before provisioning, release pinning, checkpoint recovery with reduced allowance, failure without retry, timely shutdown and actual billing within approved bounds. Check public logs and receipts for disclosure, verify private retrieval and decode the delivered video. Owner visual acceptance remains separate. Step 13 covers the full user walkthrough.

## Bounded private render rehearsal

On Linux, pass a trusted `RenderBudget` to `tools.private_render.run_private` to simulate a job with time and cost limits. Without a budget, a new job exercises CPU preflight alone. The simulation reuses the packaged timeout logic and leaves the packaged defaults intact. It does not allocate a GPU or measure a provider bill.

### Follow a job through a resume

The [offline tests](../tests/test_private_render.py) provide working examples with synthetic storage and workers. In a Linux checkout with the test dependencies, FFmpeg and FFprobe, run:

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

## AE and owner handoffs

The owner reported workflow cleanup complete and applied the autonomous label. The standard integration stops at plan review. AE can prepare the plan and, after owner approval, implement scoped changes, offline tests and documentation. The accepted offline work covers sizing, private validation, checkpoint integration and synthetic output checks. This guide describes a proposed hosted path.

The owner must review delivery and access controls, aspect policy, hardware limits, current prices, spending and timeouts before explicitly authorizing either live render. Release promotion, dispatch and publication require separate authority. Keep the issue open through private visual review and owner acceptance of both results.
