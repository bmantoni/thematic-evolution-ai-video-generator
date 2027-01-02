# Milestone 16 | One storyboard for two targets

[Development journal](../development-journal.md) · [Current project context](../project-context.md)

## Milestone 16 (#110) - One storyboard for both targets

Manual splitting of the approved render risked losing feedback pulses or post effects. The CLI now passes the complete validated storyboard to the renderer and reuses the existing stage scheduler when finishing locally. Local mode skips Git and Modal entirely. The Windows launcher only forwards arguments.

Both dry runs accepted the same bundle. The 120 planned frame records matched the original local plan and all eight post effects matched the approved export schedule. Applying the effects to a copy of the previous clean video reproduced the decoded pixels of all 720 frames. A simulated ComfyUI smoke test exercised local generation and both exports. No new model inference or live release deployment was performed.
