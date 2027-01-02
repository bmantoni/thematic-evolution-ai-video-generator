# Milestone 11 | First GPU render and benchmark

[Development journal](../development-journal.md) · [Current project context](../project-context.md)

## Deployment notes

### Issue 39 - From CPU discovery to a pinned GPU proof

[Run 49765317637](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49765317637) verified ComfyUI discovery and read back a private receipt on the separate output Volume. Modal showed zero live containers and sandboxes afterward.

While the proof was underway, 6ecc2ef added Redux references and luminance feedback. The image still contains feedc8f. This gives us a concrete deployment test. Keep the proof on the rehearsed image, record the orchestration and engine revisions separately and test future promotion and rollback in #59 and #60. The build file list needs to cover the new modules before that promotion.

The milestone 11 offline check ran the original renderer against simulated ComfyUI responses. Four recursive inputs produced a 24-frame preview. FFmpeg on this machine rejected the older vsync option, so the shared decoder uses fps_mode passthrough to count frames without duplication. Only a live run can establish CUDA and FLUX behavior.

### Issue 39 - Measuring the recursive renderer

The first L40S proof succeeded in [one attempt](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49771725567). The 80.4-second render and retrieval step combined provisioning, startup, generation, encoding and retrieval. Dividing that number by four obscures steady-state throughput.

For milestone 11.1, time the same renderer on each machine at the point where a generated frame is safely checkpointed. Keep the first sample separate because it includes model loading. Change only the duration of the original storyboard. Verify an identical digest and the same model inventory before comparing results. The portable installation and image use the same ComfyUI commit and PyTorch 2.14.1.

### 2026-12-16 - Milestone 11.1 benchmark results

[PR #62](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/62) added checkpoint timing. We ran one fresh ComfyUI process per system using engine `feedc8f`, the same verified weights, seed 12345 and 20 Euler steps per generated frame. Both runs decoded 120 H.264 frames at 1024 x 576 and 24 FPS. The [L40S run](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49775510174) used the identical five-second storyboard (SHA-256 `6b6abb8af3a65f290ce4793d19e8c755145ef056eaabb1add565836cec1490b8`).

| Measurement | Laptop RTX 5070 Ti | Modal L40S |
| --- | ---: | ---: |
| ComfyUI startup | 18.3 s | 14.4 s |
| First generated frame | 44.7 s | 55.5 s |
| Median of frames 2 through 20 | 26.4 s | 6.6 s |
| Mean of frames 2 through 20 | 25.9 s | 7.1 s |
| Mean of all 20 frames | 26.8 s | 9.5 s |
| Video encoding | 0.6 s | 1.0 s |
| Renderer runtime | 8 min 58 s | 3 min 13 s |
| Overall runtime | 9 min 16 s | 12 min 19 s |
| Reported Modal compute cost | N/A | $0.12 |

The L40S was about four times faster on the median subsequent frame and 2.79 times faster across the renderer. Checkpoint intervals include polling, feedback and disk writes. The laptop still delivered this short clip sooner. Local timing ran from server launch after weight verification through renderer exit. Cloud timing covered the GitHub job, including setup and independent decoding. The Modal client alone took 11 min 27 s. About 7 min 41 s elapsed between requesting the sandbox and entering worker code, estimated across two clocks. We could not establish the cause. Storage took 2.79 s and retrieval 3.50 s.

#### Longer projects

Multiplying the measured warm mean of 7.13 s by each historical frame count gives the following projections. Local totals include preview encoding. The Modal estimates exclude startup and post-processing. Creative settings differ and neither project was rerun on Modal.

| Project | Generated frames | Historical local runtime | Projected Modal generation |
| --- | ---: | ---: | ---: |
| Miles From Mars | 480 | 3 h 13 min | 57 min |
| Luminous Seed | 1,204 | 7 h 35 min | 2 h 23 min |

The app reported $0.12 for 20 generated frames, or about $0.006 per generated frame. Twelve equivalent five-second runs would cost about $1.44 per finished minute at four generated frames per second. A continuous render can spread startup over more frames. These estimates exclude persistent storage and runner charges. Both servers stopped and Modal showed zero live sandboxes. One sample per system leaves future availability and throughput uncertain.
