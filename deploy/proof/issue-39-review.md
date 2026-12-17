# Original one-second render review

[Issue #39](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/39) · [Draft #40](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/40) · [Baseline storyboard](../../samples/storyboard_modal_proof.json) · [V1 manifest](baseline.json)

## Verified steps

| Check | Evidence |
| --- | --- |
| Simulated recursive generation and decoding | [GitHub runner](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49683204963) and local `python -B tools/check_proof.py` |
| Separate CPU image build | [Build](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49689641364) |
| Four pinned weights | [Transfer](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49758938366) |
| Model discovery on CPU | [Rehearsal](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49765317637) |
| CUDA, recursive generation, authenticated retrieval and decode | [GPU run](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49771725567) |
| Performance comparison | [Benchmark](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49775510174) |

The GPU run used seed 12345 with four recursive generation steps. It produced one second of H.264 at 1024×576 and 24 FPS. The [private output directory](https://modal.com/storage/bmantoni/visualizer-dev/volumes/visualizer-proof-outputs-39/issue-39-49771725567) holds preview.mp4, storyboard.json and manifest.json. Verify the preview SHA-256 against `62cbaaa578745eca4578b34e5856b8021786482a3dab7f866163edf0563ddb5b`. The [V2 baseline run](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/50011987462) reproduced that digest.

## Outstanding review and retention

The visual approval for #60 covered a different ceramic storyboard. The original review bundle with sanitized logs and explicit acceptance of the baseline remain outstanding. This index publishes no media, raw logs, credentials or model files. Keep any eventual review artifact within the agreed 25 MiB and seven-day limits.

Preserve the draft and checkpoint history, deployment registry, images and shared model Volumes. Before deleting any output, verify its run ID and dependencies, confirm no resumable job needs it, and obtain explicit approval for that directory. Expiring a review artifact does not remove the private source.
