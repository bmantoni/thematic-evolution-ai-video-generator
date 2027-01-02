# Milestone 13 | Side-by-side releases

[Development journal](../development-journal.md) · [Current project context](../project-context.md)

## Deployment notes

### Issue 60 - Separate the Redux weights from the base release

The first registry entry reused the rehearsed image. When preparing the next engine, we found that both local optional model files matched the public Hugging Face file metadata byte for byte by size and SHA-256. Together they add 985,568,872 bytes. A separate digest-named Volume lets us retain the existing 34,172,222,116 verified bytes and avoids changing the base receipt. The gated Redux file comes first so a denied request stops before the larger vision encoder download.

We condensed the Miles From Mars reference changes into four frames and held seed and luminance coherence constant. An offline test used simulated ComfyUI responses to check the two reference activations, their strengths, deactivation and the 24-frame video. Model access, real conditioning and visual fidelity still require live verification.

### Issue 60 - Test a candidate without changing the default

[The Redux transfer](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/49928496838) verified 985,568,872 bytes on a dedicated Volume. The previous deployment workflow promoted every successful build. A candidate can now enter the registry independently, leaving existing and new default renders on V1 until an explicit promotion.

A local CPU-only run of the pinned ComfyUI revision discovered all 15 graph nodes and six filenames using temporary placeholder files in two directories. This tested the loader menus and extra search path without loading weights. The remote worker checks receipts, read-only access and sizes against the provisioned Volumes. Only a subsequent GPU render can verify conditioning and visual quality.

## Milestone 13.3 — Testing a release switch mid-render

The existing resume path required an interruption. A controlled stop after the second durable write lets us exercise that path without racing a cancellation. The runner reads the sealed files back from private storage and compares both frame hashes after resume. A separate default render exercises the new image on the same board.

Offline, the registered engines ran against a simulated ComfyUI endpoint with their pinned source files and storyboard. V1 resumed from two frames and V2 started fresh. Both previews decoded successfully. Registry tests also verified that rolling back preserves V2 bindings. Live GPU continuity and creative Redux validation need separate evidence.

[Live continuation](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/50011355825) retained the V1 image after V2 promotion and preserved both checkpoint hashes. The [fresh default V2 render](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/50011987462) matched all four V1 frames and the complete MP4 byte for byte. V2 stayed live by owner choice. Rollback was tested offline.

## Milestone 13.4 — Measuring luminance correction

Comparing successive recursive frames mixes camera motion, conditioning and feedback. We can isolate the luminance pass by processing the same generated pixels twice on CPU and feeding only the intended result forward. An offline simulation with the registered V2 source, ceramic starter and two JPEGs verified the four submitted graphs and decoded 24 video frames. The correction reduced grayscale distribution distance on all four simulated frames. Live model behavior and artistic quality still need separate evaluation.

[The live Redux test](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/50014256631) verified both references and reduced mean grayscale distribution distance by 5.12% relative to the same generated images with correction disabled. The first frame stayed unchanged. The owner accepted the preview and closed #60.
