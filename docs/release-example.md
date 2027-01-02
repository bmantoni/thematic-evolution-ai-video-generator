# Featured production for a release

Choose one film that teaches an artist what this release can do. Use the same title, video and storyboard everywhere a new user starts. Additional experiments belong in the catalog or journal.

## Choose the production

- **Major version.** Start with a new storyboard and starter by default. Record the reason for reusing an image when a comparison across versions is more useful.
- **Minor version.** Extend the existing production when the new sequence demonstrates the feature. Refresh the video and board together if the result changes.
- **Patch.** Keep the example unless the fix changes what users need to do or see.

## Before publishing

1. Get artist approval for the cut and for every file to be published. Use a public viewing link supplied or approved by the artist. Keep masters, private references, discovery folders, credentials, model weights and local production records out of Git and the ZIP.
2. Put an **editable storyboard** in `samples/`, the starter in `samples/starters/` and any required public references at the relative paths the board uses. List the example in [the catalog](../samples/README.md). Describe any differences from the filmed version, including pinned destinations and manual edits.
3. Link the **video at the top of the README** beside the board and starter. Walk through that production in the main instructions. Link the same video and the tagged storyboard from the release notes. Check the video in a signed-out browser. A missing or incorrect video link blocks publication.
4. Extend [the sample tests](../tests/test_samples.py) for the new example. Compile it from just its public inputs. Verify the expected duration, shot count and important cues.
5. Extract the actual release ZIP into a fresh directory. Run the README planning and cost preview commands there. Check paths, required images and all links, then run the offline suite. Record the ZIP hash, command results and tested version in the release issue. Verify any live work on the candidate separately within its approved limits.

## Package a hybrid release

Keep the application tag and the animation release distinct. Add the tested 64-character release ID under the tag in [the hybrid version map](../tools/hybrid/versions.json). The digest identifies a record containing the exact image, worker, templates, model inventory and source commit. The [v1 registry](../deploy/proof/releases.md) stays separate.

From the root of the reviewed checkout, activate the Python 3.12 hybrid environment, sign in to the original Modal workspace and run this Bash command with an empty output directory. Replace the tag for a later release.

```bash
python -m tools.package_release v2.0.0 --output ../releases
```

The packager archives committed files, reads the registered candidate, checks the archived build inputs and runs the offline suite, public storyboard plan, cost preview and legacy dry run from a fresh extraction. It creates no tag or deployment. Record the printed commit and SHA-256 together. If a merge commit becomes the tag target, rebuild from it before attaching the ZIP and include the new checksum in the GitHub release body.

## v2.0 · Porcelain Passage

The new [two-minute story](../samples/porcelain-passage.json) revisits the [v1.4 wolf portrait](../samples/starters/wolf1.png) so the two engines can be compared from a familiar starting point. Expect 30 shots and 2,880 frames. The public story uses a prompt for the opening porcelain texture. The filmed version used a private reference, selected keyframes and a fixed final portrait. The [production history](hybrid-engine.md) explains the difference between making a new render and replaying the approved edit.

Feature the [approved two-minute film](https://youtu.be/X_WO8QgdEOU). The v1 video belongs in the compatibility guide. *The Dreaming Leviathan* remains a separate validation film.
