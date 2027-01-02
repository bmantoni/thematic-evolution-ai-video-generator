# Milestone 10 | CPU rehearsal

[Development journal](../development-journal.md) · [Current project context](../project-context.md)

## Deployment notes

### Issue 39 private render preparation

[Journal PR #57](https://github.com/bmantoni/thematic-evolution-ai-video-generator/pull/57) recorded the verified transfer. The next question is whether the exact image can see those files in the right ComfyUI menus and persist a result without writing to the model Volume. A CPU rehearsal can answer that before we allocate an L40S. The rehearsal runs the private server without submitting a prompt.

The image was built before the Miles From Mars renderer updates. Pin the seven original inputs and record both the image identity and orchestration revision. The offline checks verified the source hashes, CLI flags, SDK signatures and failure paths. The rehearsal, GPU readiness and actual rendering still require live verification.
