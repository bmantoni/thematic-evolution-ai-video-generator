# Private inputs and the first remote CLI

[Development journal](../development-journal.md) · [Current project context](../project-context.md)

## December 18, 2026 · Issue #69 offline sizing and private bundles

The accepted milestone receipts record `sources`, `timing` and `regression` for milestones 1–4, with `editable-tests` also recorded for milestones 2–4. The work introduced optional storyboard sizing, bounded private input snapshots, recursive size and checkpoint checks, and matched offline render fixtures.

Milestone 4 receipt `223d5949d5dd6aa9ef7e4512bb9c3f6879aeb9eeb12232c9b6a0c698bc025a01` covers `tests/test_offline_inputs.py` and `tests/test_offline_render.py`. The fixtures use a synthetic native starter, reject changed payloads and a rehashed resolution change under the original manifest pin, and exercise both 1024 × 576 and 1536 × 864. They check 120 generation uploads at the selected size and 720 decoded H.264 frames with matching dimensions and timestamps at 24 FPS over 30 seconds. Inference and interpolation are simulated. The offline environment uses Python 3.12 on Linux with Pillow, NumPy, headless OpenCV, FFmpeg/libx264 and FFprobe.

This entry summarizes earlier accepted evidence. The documentation milestone adds no new test run or GPU measurement. The [experiment estimates](../rendering-internals.md#proposed-l40s-comparison) extrapolate from the earlier 20-frame L40S benchmark. Native-resolution throughput, memory fit, interpolation cost and creative quality remain unmeasured.

The owner reported workflow cleanup complete and applied the autonomous label. AE planning hands off for owner review before implementation. The private Volume design and paid experiment bounds still require review and explicit live authorization. No dispatch, promotion or publication is recorded here. Visual acceptance remains pending.

## December 19, 2026 · Issue #69 review convergence and milestones 6–7

[PR #72](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/72) merged at `ab041c4` after three owner-assisted corrections. AE reconstructed each local commit on a separate branch, ran its four verification checks, published the verified edits and used one independent review call. No implementation model call was charged for the handoffs. The follow-up reviews exposed a legacy checkpoint regression, musical duration rounding and a reference selected too late to affect a generated frame. The [last review](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/72#issuecomment-7867821931) confirmed the fixes through milestone 5. No findings needed an owner override.

For milestone 6, the owner authorized the public baseline operation before merge. The [preview](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/50492661739) bound main `0fe3d6e` and draft `f031a4a`. The [operation](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/50492812987) verified input integrity, four recursive steps with simulated inference and a one-second H.264 preview with 24 decoded frames at 1024 × 576. Independent verification recorded [the receipt](https://github.com/bmantoni/thematic-evolution-ai-video-generator/blob/operations/issue-69/check-recursive-preview-candidate-feaf44ac389c6f40c7084ac70348adebb12e4d9de4e1fe9635c8706cfda5f93c/.autonomous/tasks/owner-bmantoni/repo-thematic-evolution-ai-video-generator/issue-69/operations/check-recursive-preview.json) on a separate branch. No private media, GPU, deployment or release promotion was involved.

Milestone 7 compares the remaining proposed work with the verification policy. Of 20 distinct paths in milestones 8–13, five were already listed and 14 more can be proposed as exact paths. The remaining workflow requires an owner-managed change. The [coverage table](https://github.com/bmantoni/thematic-evolution-ai-video-generator/blob/d105bd167b5bf7d9a3e7238071b8196d4101e539/docs/project-context.md#release-and-modal-verification) explains the split. The policy proposal adds no live authority.

The Windows suite passed 176 tests with 14 platform skips. The registry race passed with local Git access to temporary repositories. The extended runner separately passed 44 release, packaging and simulated provider cases with Git removed from the executable search path. The existing Linux-only input tests still cause the strict runner to fail on Windows, as designed. Hosted Linux verification of this expanded policy is pending.

### December 20 follow-up on #69, step 9

[PR #93](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/93) assumes one owner using private local folders without concurrent writers. Windows file identity comparisons across different APIs broke ordinary uploads. We switched to Python filesystem calls and kept checks for reparse points, unexpected changes and overwrite attempts. The Docker image also needed the workflow template and the smoke storyboard needed a generation setting.

The [PowerShell walkthrough](../rendering.md) checks Windows links before a read-only mount. The optional Python session sends captured bytes over stdin. Both passed synthetic Windows and Docker Desktop checks, including junction rejection. The Docker shortcut now checks NTFS link counts before mounting because hard links lack the reparse attribute. Windows symlink creation was unavailable. Retrieval, overwrite protection, preview and confirmed cleanup passed with simulated storage. No live upload or render occurred.

## December 20, 2026 · Recovering a private transfer worker

[PR #93](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/93) verified the first three milestones offline. The fourth worker stopped before verification when AE mistook a function call for a credential. No cleanup edits reached the draft. The standard AE upgrade adds a recovery notice and an owner-controlled retry. The policy accepts the previous main revision `b61fc5f` so AE can authenticate the first three receipts. A recovered checkpoint does not prove cleanup or Windows behavior. Both still require verification.

## December 20, 2026 · Issue #97 private render CPU handoff

The accepted Step 10 milestone 1 and 2 receipts record successful `sources`, `timing`, `regression` and `editable-tests` checks for stored snapshot validation and checkpoint continuation. The synthetic worker receives validated bytes after temporary staging ends. Continuations bind the original job independently of the current default and require a trusted source inventory digest. The packaged renderer retains its existing checkpoint flow. These offline results establish no hosted execution, GPU performance or visual outcome. Step 11 owns execution limits and video checks.

## December 21, 2026 · Shared limits across render attempts

[Step 11](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/100) extended existing timeout handling after the owner pointed out that packaged jobs already had limits. Resetting those limits on each resume would let one job exceed its allowance. The offline worker now carries usage across attempts and excludes restored frames from generation speed. A decoded video check catches errors that a successful worker exit alone would miss.

AE verified the first three milestones with synthetic data. A change to main during the documentation milestone stopped publication, so the documentation returned through the local handoff. Live billing, shutdown and visual quality remain untested.

## December 21, 2026 · Issue #103 offline private dispatch

The accepted Step 12 milestone 1–4 receipts record successful `sources`, `timing`, `regression` and `editable-tests` checks. Synthetic dispatch tests cover owner authorization, default release pinning through a change of default, explicit release selection, independent resume evidence, lost allowance state and rejection of changed or corrupt selections before worker execution. They also exercise sanitized completion, missing or invalid video and exhaustion without automatic retry.

The existing release entry point can bind and render a private request with injected dependencies. A key limitation emerged at the boundary between jobs. The offline context keeps the upload mapping, pending approval binding, registry, checkpoint evidence and allowance state within one session. Separate hosted runs need durable private state and a trusted worker adapter before an earlier upload can be selected or resumed reliably.

These receipts establish offline behavior only. Protected workflow and environment changes, provider integration, real billing and shutdown checks, private delivery and owner visual review remain outstanding. No live render or spending is implied.

## December 21, 2026 · Rendering from a laptop on a Modal L40S

[Draft #108](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/108) connects one owner command to a real GPU. The private checker captured the storyboard and images on the laptop. The client verified the uploaded bytes, mounted the input and model Volumes read-only, and started network-isolated ComfyUI. The existing V2 image supplied the GPU runtime. An allowlisted snapshot supplied the current resolution-aware renderer. This left the default release and packaged GitHub workflow unchanged.

We chose a direct CLI for this first run. The signed-in owner already has the input files and local RIFE installation. GitHub never needs the media or a copy of the owner's Modal token. The workspace retains private inputs and generated frames. Retrieval can repeat without another GPU. Resuming an interrupted GPU generation remains a separate capability.

The one approved native run completed without a retry. We retrieved all 120 source images and checked their hashes. The laptop ran RIFE and encoded H.264. FFprobe checked the resolution, cadence and duration, and FFmpeg decoded all 720 frames at 1536 × 864 and 24 FPS for exactly 30 seconds. The final file was 15,475,700 bytes. The owner rejected the visual result. A matched lower-resolution comparison remains pending.

White speckles appear by source frame 10 (2.5 seconds) and spread into streaks before the first reference at 7.5 seconds. The artifacts are already present before RIFE. Extending the four-frame test preserved the same noise seed across all 120 frames. Repeating the same noise during recursive zoom is the leading hypothesis. The six-second diagnostic changed only the seed schedule over the shared opening. Its 24 planned seeds matched the local luminance run. The client lost connectivity and the sandbox exited with status 137 after starting frame 23. We recovered 22 PNGs from the private volume and finished 5.5 seconds locally (132 decoded frames at 24 FPS). The randomized frames stayed clean at 2.5 and 5.25 seconds where the fixed seed produced severe artifacts. This supports changing seeds for recursive generation. The diagnostic ended before reference conditioning began. No GPU retry ran.

| Measurement | Native run |
| --- | ---: |
| Generation through frame packaging | 32 min 51 s |
| Sandbox request through shutdown | 33 min 14 s |
| Local request file to completed MP4 | About 34 min 19 s |
| Source-frame interval after startup, frames 2–119 | 16.20 s |

The sandbox was limited to 60 minutes. We did not retrieve a final invoice. Elapsed time includes overhead and does not establish billed cost.

### How much did higher resolution cost in time and VRAM?

The native run used 1536 × 864, 20 Euler steps, 4 generated FPS and a 30-second timeline. The two middle quarters used different Redux references. The first and final quarters had no active reference. We timed successive frame starts, including the previous result download from ComfyUI, feedback, checkpointing and submission of the next frame. The first interval was 33.6 seconds.

| Segment | Mean seconds per generated frame |
| --- | ---: |
| No reference, frames 2–30 | 15.13 |
| First Redux reference, frames 31–60 | 17.21 |
| Second Redux reference, frames 61–90 | 17.19 |
| No reference, frames 91–119 | 15.20 |

We sampled device-wide `nvidia-smi` usage 55 times about one second apart in each of two windows on the same L40S. Available device memory was 46,068 MiB. A sampled maximum can miss a brief peak. Allocations include caches and other GPU processes.

| Sample window | VRAM range | Mean VRAM | Mean GPU utilization |
| --- | ---: | ---: | ---: |
| Second reference active | 21.0–25.1 GiB | 22.3 GiB | 79.9% |
| After clearing references | 21.0–22.6 GiB | 21.5 GiB | 77.3% |

The [earlier matched run](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49775510174) used 1024 × 576. Frames 2–20 averaged 25.9 seconds on the laptop and 7.1 seconds on Modal. The laptop reports 12,227 MiB of dedicated VRAM. The new run has 2.25 times the pixels and a different storyboard, engine and feedback settings. The old benchmark did not record peak memory. We cannot isolate resolution cost, predict the laptop's native runtime or infer minimum VRAM from these samples. A controlled comparison would use the same current engine, inputs and timeline at both resolutions.

## 2026-12-21 - Native render with the original creative timing

Compared every generation setting in the first 120 saved local plan entries with the cloud dry run before launch. All matched, including randomized seeds, pre-Flux color pulses and reference hashes. The starter was a new native 1536 x 864 image, so the composition differed. A separately looked-up Modal app lets the sandbox run independently of its log monitor. A disconnected monitor must not trigger another paid job. The interruption path was tested with mocks.

One L40S run took 1,980.3 seconds including startup and shutdown, with no retry. All 120 frame hashes checked out. Local RIFE and FFmpeg produced 720 frames at 24 FPS. Eight post effects were applied in a separate export. Both exports decoded for exactly 30 seconds. Sampled frames stayed coherent through both reference changes. The last 0.46 seconds include the start of the next scene and a strong bloom pulse. The owner approved this result and observed improved detail. More comparisons are needed.
