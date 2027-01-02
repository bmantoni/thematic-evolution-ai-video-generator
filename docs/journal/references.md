# Material, color and light

[Development journal](../development-journal.md) · [Current project context](../project-context.md)

## 2026-12-13 — Manual Redux material-conditioning experiments

**User-validated milestone:** the latest iridescent-sphere reference produced a very good result, with glossy ceramic-like bubbles, localized colored highlights following curved surfaces, recognizable golden seed and broadly retained composition. Still-image evidence only; temporal stability is not yet established.

### Workflow and results
Initial stock Redux template used two image references (seed1.png and flat iridescent.jpg), optional prompt and an empty latent. It placed rainbow content behind the bubbles; reducing the second reference strength from 1 to 0.5 reduced the region occupied by iridescence rather than coating the bubbles.

Modified template: seed1.png -> VAE Encode -> SamplerCustomAdvanced latent_image; remove seed image's Redux conditioning branch. Only the material reference goes through SigLIP CLIP Vision Encode -> Apply Style Model -> Basic Guider, with FluxGuidance/text conditioning retained. FLUX.1-dev, Euler/simple, 20 steps, guidance 3.5, fixed seed 832735412007684, 1024x576, strength_type multiply. Visible prompt in original template: "Existing structures are preserved while the material is modified."

| Reference | Denoise | Redux strength | Observed outcome |
|---|---:|---:|---|
| Flat iridescent.jpg | 0.5 | 0.5 | Little visible material change |
| Flat iridescent.jpg | 0.7 | 1.0 | Glossier surfaces, localized rainbow, bubbles merge and seed boundaries soften |
| Flat iridescent.jpg | 0.6 | 1.0 | Better structural retention, limited localized iridescence |
| Flat iridescent.jpg | 0.6 | 1.5 | Similar result, only modest additional influence |
| iridescent_bubbles.jpg | 0.6 | 1.5 | Best result: rounded glossy surfaces and colored specular-like highlights, seed and overall composition retained |

The final comparison changes only the reference image among the visible settings. A reference showing material on curved 3D objects appears more useful than a flat rainbow swatch in this case. This is a hypothesis about material/lighting cues, not proof of independent material transfer: source and reference both contain spheres, and geometry still changes somewhat.


Further experiments and evidence tracking: [issue #22](https://github.com/bmantoni/thematic-evolution-ai-video-generator/issues/22#issuecomment-7670401294).

## Follow-up: geometric motif transfer
User tested fractal_colors_1.jpg (2D blue/orange recursive spiral) against seed1.png using the modified Redux img2img workflow, fixed seed 832735412007684, multiply mode, Euler/simple, 20 steps. At denoise 0.6 / strength 1.5, bubbles became intricate recursive spiral/ornamental structures while broadly retaining scene composition and lighting; at 0.5 / 1.0, influence was much subtler, notably concentric detail in the golden seed. User explicitly liked the result and sees potential for gradual introduction. Both parameters changed, so denoise dependence is not isolated. This broadens the opportunity beyond material transfer to visual motif conditioning. Next: fixed strength 1.5, sweep denoise 0.3–0.6, then short recursive sequence with ramped influence; evaluate accumulation and structural retention. No temporal behavior verified yet.

## 17. 2026-12-13 — Recursive Redux visual references (#23)

The engine augments the existing KSampler workflow with the export's SigLIP and Redux Apply Style Model branch only while a reference is active. The controlled test retained the standard sampler, weight dtype, and prompt conditioning. It did not use the export's alternative guider and sampling configuration. Explicit and seeded random activations are saved in the plan and run metadata, with image bytes archived for resume. Strength-only edits retain the current reference.

The three local branches used the same 512 × 288 crop of seed1, fixed seed 832735412007684, 3 generated FPS, 8 Euler/simple steps, denoise 0.42, zoom 1.008, feedback blend 0.75, and color coherence 0.45. The prompt was “Existing structures are preserved while the material is modified.” Redux strength was 1.5 in multiply mode on frames 1–5. All branches started with pixel-identical frame 0. Redux was off from frame 6 onward. After five active frames the iridescent branch had localized colored specular spots on rounded forms, while the fractal branch developed ring and eye-like motifs. Both still showed the warm seed and clustered forms but departed from the unconditioned branch in shape and placement. The new highlights and motifs were still visible in frame 8, two frames after deactivation. This short run does not establish longer-term geometry or temporal stability.

The nine-frame branches took 62.5 s off, 64.2 s iridescent, and 65.9 s fractal, including startup and preview encoding. Total GPU memory reported immediately after each branch was 10,885, 10,932 and 10,835 MiB respectively. Those were device-wide snapshots, not peak or model-isolated measurements. A separate five-frame live run switched off → iridescent → fractal → iridescent → off and recorded three activations with two archived image assets. The renderer reuses reference uploads by digest within a process. Actual ComfyUI encoding cache hit rates were not measured.

All 37 automated tests passed. Exact storyboards, frame plans, outputs, contact sheet and the 3-second comparison are archived locally in `redux-reference-study`. Artistic playback review is pending. #22 remains open for research.

### Matched benchmark after playback feedback

The user rejected the first recursive Redux comparison, including its unconditioned baseline, because contrast rose too quickly. That baseline used the standard graph, but the quick-test recipe used 512 × 288, 8 sampling steps, denoise 0.42, feedback blend 0.75, and zoom 1.008. It did not reproduce the one-shot manual benchmark.

At the screenshot settings (1024 × 576, 20 Euler/simple steps, denoise 0.60, fixed seed 832735412007684, fractal reference strength 1.5 in multiply mode), the exported graph reproduced the fine ornamentation and the engine graph also produced localized fractal detail. A second six-frame engine test used 1024 × 576, 20 steps, denoise 0.32, blend 0.40, and zoom 1.002. The first frame matched exactly across the two branches. The seed and composition remained recognizable at 1.67 seconds, with finer concentric detail in the Redux branch. The 90th-to-10th percentile grayscale span went from 127 levels to 134 with Redux off and 135 with Redux on. The revised settings were changed together, so this does not isolate the cause of the first run's contrast buildup. Images, comparisons and configs are archived locally under redux-matched-benchmark. The revised test awaits user review.

### Controlled branch from the approved production

Cloned the verified production checkpoint through frame 23 (5.75 seconds), preserving the original starter, active palette reference, and frame history. Both branches used the exact archived workflow and resolved sampler, seed, prompt, camera, blend, and coherence settings. The only generation difference was the fractal reference at strength 1.5 starting on frame 24. All eight newly generated Redux-off frames matched the original production pixel for pixel. Between 6.00 and 7.75 seconds, the active branch developed subtle curled and concentric details around the seed while retaining the broad composition and lighting. The 3-second side-by-side clip and both archived branch plans are in the local redux-production-ab workspace. This test did not evaluate recovery after disabling the reference.

### Denoise window during fractal Redux

Compared two 30-second renders with identical frame plans except for denoise and its recorded requested value on frames 29–57. The control stayed at 0.32 and the comparison used 0.45 only while the fractal reference was active at strength 1.5. Both reused the same 29 production frames and kept the same audio. At 10 seconds the 0.45 variant already had curved curls and a spiral core, while the 0.32 variant kept mostly rounded forms and a radial seed. The spiral geometry remained visible at 25 seconds after reference deactivation and return to 0.32, alongside the retained blue-and-amber palette. The 30-second comparison and its exact plans are saved locally in redux-fractal-30s-denoise045.

The project owner approved keeping Redux after reviewing the 0.45 comparison. Both columns of that comparison had the fractal reference at strength 1.5 from 7.25 through 14.25 seconds. The left column held the lower denoise setting and was not a Redux-off control. Eye-like ring details in that branch could persist after deactivation through the generated image feedback. The separate fully unconditioned checkpoint comparison matched all eight corresponding production frames exactly.

## 2026-12-15 - Recursive brightness and contrast

The original 60-frame Luminous Seed replay matched its archive pixel for pixel before integration. Repeated 8-bit conversion, affine resampling and blending contributed to darkening. Float feedback alone preserved brightness more effectively but left compressed contrast. In isolated 15-second tests at 14 seconds, recursive 15% luma matching gave luma standard deviations of 43.5, 60.1 and 47.8 for Luminous Seed, ceramic and lightning. Single-pass correction measured 19.0, 29.5 and 25.3. Fine textures still simplified.

Integrated the opt-in path and verified 12 camera and feedback comparisons against the isolated implementation, 1,204 unchanged archived frame settings and 40 passing tests, including interrupted resume. Started a separate 480-frame ceramic Miles From Mars validation at 130 BPM with pre-FLUX pulses, two temporary Redux references, easing, adaptive denoise, RIFE and audio modulation. The following entry records playback validation.

## 2026-12-16 - Miles From Mars, second reference production

The project owner approved the finished two-minute render after playback. The ceramic palette carried through the fractal, bubble and desert transitions. The gradual darkening seen in earlier runs was absent. The owner reported sharper forms emerging over time and a close musical response from the combination of pulses and denoise changes. These are observations from this production. The 15-second comparisons above isolate luminance matching more closely.

The run used 130 BPM, four beats per bar, 480 FLUX frames, luminance coherence 0.15 and the ceramic starter. The pre-FLUX pulses at bars 3 and 7 alternated with Redux activations at bars 5 and 9. Turning the references off at bars 7 and 11 allowed the motifs to evolve through feedback. At bar 17 a denoise change and bloom accompanied the move into a desert scene. FFprobe confirmed 2,880 H.264 frames at 1024 by 576 and 24 FPS with 120 seconds of AAC audio.

Keep the Luminous Seed production as the original baseline. Use samples/storyboard_miles_from_mars.json as the second reference and adjust pulse intervals and transition bars to the next track. The sample includes the ceramic starter and both Redux images. Its output folder is distinct from the local validation run and RIFE resolves from PATH. The local audio and rendered media stay outside the repository.
