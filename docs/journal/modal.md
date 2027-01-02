# First Modal deployment

[Development journal](../development-journal.md) · [Current project context](../project-context.md)

## Deployment notes

### Direct sourcing for issue 39

The owner confirmed license acceptance and reported configuring a Hugging Face secret in Modal. Pinning both upstream revisions lets us reproduce the verified local inventory without a laptop upload. The steering test asks about the secret name and environment without requesting its value. Matching local hashes does not establish remote access.

### Planning reply corrections

Issue #39, run 49680833740. The owner confirmed the Hugging Face setup, both GitHub secrets and local preparation. The Modal key has account-wide access. The writer lost the four answers when recording revise. The correction preserves that history and records yes, no, yes, yes. No remote execution was approved.

### Issue 39 runner preparation

Revision 25 restored the four answers without another paid interpretation. The owner accepted the account-wide Modal key for now. The runner check needs no such key. Keep the historical negative answer about a restricted user visible.

Using main 3148f56 and draft 0795e0a as data, the local fixture verified seed 12345, four recursive inputs and six repeats each. FFmpeg decoded 24 H.264 frames at 24 FPS, 1024x576 over one second. Both hashes matched tools/check_proof.py. All 40 tests passed with a shorter Windows temporary path. The new runner workflow and real inference remain untested remotely.

### Issue 39 Linux runtime preparation

[Runner check](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49683204963) on 4491ce6 matched both local SHA-256 values and every simulated preview property. For the real proof, matched the development machine's ComfyUI revision and PyTorch pair. Verified the upstream archive hash, its requirements and all ten built-in graph nodes locally. The Linux amd64 resolver selected 106 packages. An offline hash-required resolution reproduced the package set. The staged renderer produced four dry-run entries without the local ComfyUI tree or weights.

No Docker or Podman runtime was available here. The Linux build, encoder smoke test, Modal driver compatibility and actual inference still need verification.

### Issue 39 build workflow preparation

After #52 merged, the Modal 1.7.0 API review identified Image.build as the build-only operation. The CLI image build publishes a name, which this proof does not need. The client and image dependencies have separate hash locks. Offline resolution selected 29 client packages. Tests exercise approval failures, changed files, a simulated successful image identity and a simulated failure with no application retry. No Modal build ran.

The Dockerfile API has no overall build timeout parameter. Bound the individual commands and the runner, then reconcile provider activity on interruption. The monthly spending limit cannot establish a per-run ceiling.

### Issue 39 CPU image and transfer preparation

The build on feedc8f returned im-EouecHAZtLWCcWvbNoapQX. Its context hash matched local staging. The app finished with zero live containers or sandboxes. Modal displayed $0.00 for the image build at inspection time.

The transfer uses one sandbox and a dedicated v2 Volume. Background commits can persist partial writes, so a directory listing alone cannot prove readiness. Tests with synthetic bytes exercise readback corruption, incomplete storage, safe reuse, credential stripping on redirects, interruption and receipt mismatch. The live transfer remains untested.

### Issue 39 first provisioning attempt

[Run 49755702350](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49755702350) ended with RuntimeError on the runner and ValueError in Modal. The app stopped with zero live sandboxes and containers. The new Volume showed no files. No receipt was verified. The original logging suppressed the failing check along with the sensitive exception text. Fixed exit categories distinguish failures without exposing credentials or signed URLs. Token whitespace and empty expected directories are covered by regression tests. The original cause remains unconfirmed.

### Issue 39 mount check

[Attempt two](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49756989333) returned Invalid Volume mount before the first HTTP request. The old guard combined a symbolic link and a missing or non-directory path into the same error. The dashboard showed an empty v2 Volume and a stopped app with no live workers. The exact mount layout remains unknown. The replacement checks a fresh random file on the named Volume before allowing downloads. Verification on Modal requires another authorized attempt.

## 2026-12-16 - Moving 34 GB of FLUX weights with a short Python job

[Issue 39](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/39) reached a useful milestone. After the owner enabled gated access on Hugging Face, [the fourth attempt](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49758938366) verified all four files in a private Modal Volume. We moved 34,172,222,116 bytes without sending the weights through the laptop or GitHub Actions. GitHub read back a 1.1 KiB receipt.

### Where the Python ran

The [Actions workflow](../../.github/workflows/provision-models.yml) ran [provision_models.py](../../tools/provision_models.py) on a GitHub-hosted Ubuntu runner. The runner checked the owner approval and exact main commit. The Modal SDK picked up the Modal credentials from the step environment and handled the gRPC calls. We could describe the job in Python, wait for it to finish and check its exit status.

The interesting line was `Sandbox.create()`. We passed the [download worker's source](../../deploy/proof/download_models.py) to Python inside the [image we had already built](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49689641364), along with the pinned inventory and a mount check. That let us change the downloader between attempts without rebuilding the image or deploying a service. Only the CPU sandbox received the Hugging Face token. It streamed the files directly into the Volume. The sandbox stopped and the weights stayed available for a future GPU job.

### What we still had to get right

Our first mount check rejected the sandbox path without telling us whether the intended storage was reachable. We replaced it with a concrete test. The runner wrote 32 random bytes through the Volume API and sent their SHA-256 digest to the sandbox. Before requesting a single model byte, the sandbox had to read the same bytes through its filesystem mount. The runner removed the probe afterward.

That check passed on [attempt three](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49758033494), which exposed a separate Hugging Face permission problem. Fixed error categories let us distinguish the two failures without logging tokens or signed URLs. On success the worker checked sizes and hashes during download, synced the Volume, reread every file and wrote `verified.json` last. The runner compared the persisted receipt with the [approved inventory](https://github.com/bmantoni/thematic-evolution-ai-video-generator/blob/71516d90fda93b1bd6209003096361351f14cbf1/.engineering/model-sources.json). A partial download could survive a failed sandbox, so the presence of files alone was never enough.

### What Modal saved us compared with AWS

Starting from scratch on AWS, we would likely have used Terraform to define an ECS cluster and a [standalone Fargate task](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/standalone-tasks.html). Fargate would manage the hosts. We would still have wired up the task definition, image access, IAM roles, secret injection, logs, [subnets, security groups and outbound internet access](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/fargate-task-networking.html). To give a later GPU job the same filesystem view, we could have added [EFS](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/efs-volumes.html) and configured its mounts and access rules.

Lambda was another option. The largest file alone was 23.8 GB, more than twice the [10,240 MB temporary storage limit](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html). We would have needed to stream it to persistent storage such as S3 or mount a filesystem, then design how the renderer would read it. Existing AWS infrastructure could narrow that gap. We could also have used the AWS SDK directly.

With Modal, once the image, Secret and Volume existed, we attached all three and set the resource limits in one SDK call. We spent our engineering time on permissions, integrity and recovery. Modal showed one sandbox created, zero live workers afterward and $0.02 in app usage at inspection time. Persistent storage is separate. We did not benchmark AWS costs or engineering hours.
