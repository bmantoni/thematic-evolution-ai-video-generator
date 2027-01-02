# Milestone 12 | Pinning the engine

[Development journal](../development-journal.md) · [Current project context](../project-context.md)

## Deployment notes

### Issue 59 - Keep deployment independent from a running render

A change to main can arrive between frames or while a checkpoint is paused. We gave each release an identity derived from its manifest and recorded each render's selection before requesting GPU time. The registry uses one ordinary Git push for the release and default. The job with repository write access has no Modal credentials.

The reconstructed baseline context matched the original build digest. A temporary Git remote rejected a competing promotion after a render recorded its binding. An offline fixture interrupted generation after two checkpoints, promoted a different default and restored the original binding to finish the remaining two frames. This tests the handoff locally. Live deployment and rollback remain to be verified.
