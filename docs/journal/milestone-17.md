# Milestone 17 | Rehearsing the V3 candidate

[Development journal](../development-journal.md) · [Current project context](../project-context.md)

## Milestone 17 (#111) - V3 candidate registered

[Deploy Engine run 4](https://github.com/bmantoni/thematic-evolution-ai-video-generator/actions/runs/51044588862) built and rehearsed the candidate from reviewed main `5958471b6314712b6b744e5865d77cf4b4b82201`. The published context digest matched the locally staged files. Registry commit `2c642300fa41e9b2f7b11be66a020b00e71bacea` added release `fa68b1f974611f53514bca054d20e5697b3698b84ed1b1c69e83570cedcd39c9` while retaining the V2 default, both previous releases and all four earlier render pins.

The CLI resolved that explicit release for the unified 30-second storyboard and validated 120 source frames, 720 output frames and eight finishing effects. The following live trial used the explicit release ID on one L40S without retries. Generation and packaging took 1,781.291 seconds compared with 1,942.109 in the approved development run. Timing varies across runs. All 120 source PNGs matched byte for byte. The CLI applied eight post effects automatically. FFmpeg decoded both 1536 x 864 exports at 24 FPS and matched all 720 frames and timestamps in each to the corresponding approved export. V2 remains default pending promotion approval.

The rehearsal used GitHub environment credentials. Private uploads from the CLI require an independent, current Modal login on the laptop. Keep V2 as default until the owner reviews the candidate video. To restore V2 after promotion, use Deploy Engine with its retained release ID `73d0df78abdc273eac37ab8c1f7f732741bf76d219761f6e8fcbc970569f0720` and a reviewed main commit.
