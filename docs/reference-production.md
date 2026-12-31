# Replay a cached hybrid production

Use this offline tool to check an archived cut or reconstruct it after moving its media. It reads local files. It never submits a job, executes saved model workflows or downloads weights.

## Verify first

Use Python 3.11 or newer in the checkout. Set the bundle path to the directory containing `manifest.json`. Keep the original manifest digest somewhere separate from the media.

```bash
bundle="$HOME/Videos/reference-24/bundle"
python -m tools.reference_replay "$bundle"
```

Add `--sha256` followed by the saved manifest digest to check that the inventory itself is unchanged. Verification checks the file inventory, source archives, individual frame hashes, shot order, guide bindings and fractional frame coverage. A missing or damaged asset stops the run. Restore it from a known good copy.

## Rebuild both films

Install OpenCV for Python and make FFmpeg with libx264 available on the path. Choose a new output directory.

```bash
python -m tools.reference_replay "$bundle" --output "$HOME/Videos/reference-replay"
```

The tool writes `assembly.mp4` and `finished.mp4`. It compares their SHA-256 digests against the manifest. Encoding and decoding libraries can change the bytes. If either check fails, keep the original, check recorded software versions and investigate the decoded frames. The Windows reference uses OpenCV 5.1.0 and FFmpeg 9.1. GPU access, ComfyUI and RIFE are unnecessary once the cache is complete.

## What is preserved

The first bundle format targets the 1792 × 1008, 24 fps, four-second LTX study. It keeps each shot's workflow, inputs, receipt and source archive. Each archive contains 97 padded PNG frames. Display 0–95, reserve frame 96 as an endpoint, and crop eight rows above and below the image. Saving the extra endpoint lets us check what was passed to a continuation.

The finishing record maps each output frame to a source position. Integer positions use the decoded assembly. Fractional positions use the cached interpolation samples. Preserve both when moving the bundle. The original production had discarded these temporary samples. They were recovered once locally with RIFE 4.6 from the approved revised assembly.

For the reference opening, the authoritative shot list uses the guided wolf transition, the approved bloom, the geode, the **five-guide** cavern, two river shots, valley arrival and closing drift. The older single-tunnel take and alternative easing trial are excluded. The manifest includes provenance for the upstream image work. The tool demonstrates reconstruction from cached outputs. It does not yet generate new stories or guarantee identical fresh model inference. The lab importer remains private because it knows the locations and naming of historical experiments.

Keep all personal assets and the manifest outside source control. See [Milestone 24](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/139) for how this fits into the planned production workflow.
