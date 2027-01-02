# Milestone 21 | Branching from an existing frame

[Development journal](../development-journal.md) · [Current project context](../project-context.md)

## Milestone 21.3 · When does an edit really start? (#130)

An artist choosing frame 39 expects everything through that frame to stay intact. In an offline Windows test of the wolf storyboard with synthetic frames and recorded anchor positions, replacing all three prompts at frame 40 worked at that cut. Raising the destination denoise to 0.7 changed the previous scene's release at frame 38. The CLI suggested keeping through 37 and that preview passed. We use the renderer's own easing calculation because the first affected frame depends on the actual anchor and scene length.

The Linux integration test used a simulated ComfyUI server. A scene at bar 6, beat 2 stayed at frame 42 at 120 BPM and 4 source FPS. A second branch changed zoom and sampling steps, inherited the first take's seed variation and kept the post effect. It resumed after the edited copy and parent were taken away. These tests check timing and recovery. The artist still judges the imagery.

## Milestone 21.2 · Replay the opening, generate the ending (#130)

A branch keeps the original clock. Starting a six-second storyboard with frame 39 as a new starter would lose the camera path, color reference, scene selection history and seed indices. Instead, copy the encoded PNGs into an independent job, verify them against the parent's hashes and replay the same state reconstruction used for resume. The new take records its parent, cut, engine, seeds and expected frame settings. The original storyboard and reference files travel with it.

In the synthetic control, a cut during the opening scene's evolution reproduced the remaining frames and the scene decisions with the original seeds. In a second test we interrupted the alternate ending after three new frames. With the parent and input bundle moved away, the child resumed without repeating those three calls. A changed kept frame halted recovery before any further generation.

**Frame 39 reproduction.** The Windows CLI ran the local scene environment against the Linux checkout. The older Windows validator needed rebuilding for scene support. With the downloaded 16-second take and its original bundle, the CLI preserved source frames 0–39 and changed only the seeds for 40–63, using base seed `204039` with the original indices. ComfyUI completed exactly 24 requests in order. Generation took 10m 10s. Replay recovered anchors 0 and 29 and the new ending settled at 48.

The parent PNG hashes still matched the download report. All 64 source PNGs and 384 RIFE PNGs matched the earlier scripted alternate take byte for byte. The MP4 file hashes differed across FFmpeg builds, but the decoded video hashes matched and SSIM was 1.0 across all 384 frames. This is a same-machine reproduction of the alternate ending. It does not imply that identical seeds will give identical frames on different GPUs.

## Milestone 21.1 · Choose the last frame to keep (#130)

The useful question in the wolf experiment was where to stop preserving the first take. The frame study already let us scrub the source images, so its picker now puts the last kept image beside the first one that would change. The copied command uses the source index directly. At 4 FPS, keeping #39 leaves 24 new source frames in the 16-second example.

The preview reads checkpoint records without invoking recovery, which can publish pending files. Local jobs keep their inputs. For downloaded jobs, the original bundle supplies the storyboard and images and the receipt verifies their identity. A synthetic three-scene test exercised the command, both images, keyboard stepping and the final allowed cut without using private footage or a worker.
