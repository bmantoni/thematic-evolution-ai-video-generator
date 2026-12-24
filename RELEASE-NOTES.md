# Thematic Evolution AI Video Generator v1.4.0

## Direct a sequence of scenes

Describe where a shot should go with `scene`. Add a `transition_prompt` to guide the change and an `elaboration_prompt` to keep details moving once the scene arrives. Use seconds or musical cues. The engine looks for a good moment to settle and eases back into motion before the next transformation. You can also hold a specific frame while the camera moves.

- **Run the same storyboard locally or on Modal.** The v1.4.0 Modal engine includes CPU CLIP to help check that a new subject has arrived. [Local CLIP](https://github.com/bmantoni/thematic-evolution-ai-video-generator/blob/v1.4.0/docs/storyboards.md#check-whether-the-destination-arrived) is optional. Recursive renders can diverge across devices even with identical seeds.
- **Render up to a minute at Full HD.** Explicit 1920 × 1080 output is supported. At four source frames and 24 output frames per second, a minute uses the full 240 source and 1,440 output frame allowances. Start with a short preview.
- **Manage long jobs.** Save defaults, check the estimated compute cost and set a maximum Modal runtime. Track progress, reconnect, resume supported interrupted jobs and clean up completed remote files.
- **Use Linux or WSL 2.** The same CLI also has a Windows launcher.

## Try the three-scene example

Extract the attached ZIP into a new folder. From that folder in Bash on Linux or WSL with Python 3.12, run the following commands. The dry run prints the plan without uploading files, starting ComfyUI or using a GPU.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-linux.txt
python chain_flux.py --storyboard docs/examples/crystal-scenes.json --dry-run
```

[Set up the CLI](https://github.com/bmantoni/thematic-evolution-ai-video-generator/blob/v1.4.0/docs/linux.md) · [Author a storyboard](https://github.com/bmantoni/thematic-evolution-ai-video-generator/blob/v1.4.0/docs/storyboard-authoring.md) · [Render on Modal](https://github.com/bmantoni/thematic-evolution-ai-video-generator/blob/v1.4.0/docs/modal.md)

## Updating from v1.3.0

**Upgrade the client before using the new Modal default.** The original v1.3.0 ZIP cannot read the new default engine manifest. Use this client with `--release v1.3.0` for the previous engine or `--release v1.4.0` to pin the new one. Keep your existing media, job folders and original checkout for older local resumes. Rebuild the Windows bundle checker if you use it. The ZIP contains no credentials, model weights or private renders.

## Verification

The registered engine passed the CPU rehearsal and a 16-second L40S scene render. All 64 source frames were verified and the final MP4 decoded to 384 frames. The image was built from [9fb4952](https://github.com/bmantoni/thematic-evolution-ai-video-generator/commit/9fb4952f68903429c79d93d5f7b87b5e6a7d1de2). The application tag adds the version mapping and documentation. The packaging check compares the 28 engine files against the registered image and runs the test suite and sample plan from the archive.

[Full changes since v1.3.0](https://github.com/bmantoni/thematic-evolution-ai-video-generator/compare/v1.3.0...v1.4.0)
