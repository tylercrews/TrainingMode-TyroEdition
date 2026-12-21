# Slalom

Select **Minigames → Slalom**. Dash dance around poles on Final Destination: each pole you pass counts, and a timed run lasts one minute and saves your best.

The pause menu contains:

- **Retry:** restart the event. Z while paused does the same.
- **Enable Free Practice:** restart with no time limit, the clock counting up and no high score saved. Saved; retries keep it until Reset Event Settings.
- **Run-Crouch-Dash-Turn OSDs:** defaults **Off**, saved. Shows [Crouch Frames and Dashback Frames](#run-crouch-dash-turn-osds) in the middle of the screen.
- **Reset Event Settings:** turn Free Practice and the OSDs Off and restart in a timed run. Scores and global settings are unchanged.
- **Exit:** return to the Event Select Screen.

## Run-Crouch-Dash-Turn OSDs

These are for turning a full run around: crouch out of the run, dash forward out of the crouch, then dash back. Crouch Frames and Dashback Frames sit in the middle of the screen, where Low Laser Puff Practice has its OSDs, a little farther apart for their longer names. Both are hidden while paused.

- **Crouch Frames:** how long you crouched before you dashed forward out of the crouch. It shows when the dash starts.
- **Dashback Frames:** how long that dash lasted before you dashed back. It clears to `-` when a new dash out of a crouch starts, and shows when you dash back. Running on out of the dash, or dashing forward again, shows nothing. That isn't a fail.

A dash back out of the crouch itself shows neither: that's a smash turn, not a dash. Dashes that don't come out of a crouch show nothing either.

Each result is cyan at the earliest frame the game allows, then green one frame later, yellow two frames later, and red after that. These are the same colors as the global OSDs' timing results.

| OSD | Earliest (cyan) | Green | Yellow | Red |
| --- | --- | --- | --- | --- |
| Crouch Frames | 8f | 9f | 10f | 11f or more |
| Dashback Frames | 5f | 6f | 7f | 8f or more |

### Why 8 frames of crouch, not 1

A crouch is two states: **Squat**, its startup, and then **SquatWait**, holding the crouch. Only SquatWait can dash:

- Squat's IASA ([`ftCo_Squat_IASA`](https://github.com/doldecomp/melee/blob/master/src/melee/ft/kinds/ftCommon/ftCo_Squat.c)) checks specials, attacks, grabs, shield, jumps and platform drops, but no dash. In `Start.dol` it calls neither `ftCo_Dash_CheckInput` (`0x800CA094`) nor the two states that check enters, the smash turn (`0x800C9C74`) and the dash (`0x800CA120`).
- SquatWait's IASA ([`ftCo_SquatWait_IASA`](https://github.com/doldecomp/melee/blob/master/src/melee/ft/kinds/ftCommon/ftCo_SquatWait.c)) calls `ftCo_Dash_CheckInput`. It's a smash input, the stick at 0.8 or more within 2 frames of leaving the center (PlCo `0x3C` and `0x40`). Forward dashes. Back is a smash turn.
- Squat's animation is **8 frames for every character** (common action 30 in each `Pl*AJ.dat`). Squat moves to SquatWait in its Anim callback when the animation ends, and the game runs the Anim callback before the IASA in the same frame. So the earliest dash is on the frame Squat ends: 8 frames of crouch before it.

A smash input during Squat isn't kept for later. Dash_CheckInput only takes one within 2 frames of the stick leaving the center, so the flick has to come as the crouch's startup ends, not during it.

The counts come from Training Mode's state counters (`FighterData.TM`). A state's count starts at 0 on the frame it's entered and goes up once a frame, after the Anim callback and before the IASA. The earliest dash gives Squat 7 and SquatWait 1. A crouch that starts in SquatWait without a Squat (after a down tilt, say) is cyan at 1.

### Why 5 frames of dash before the dashback

A dash out of a crouch is a smash dash (`ftCo_Dash_Enter(gobj, 1)`). While a smash dash's animation frame is at most PlCo `0x44` (4.0), its IASA ([`ftCo_Dash_IASA`](https://github.com/doldecomp/melee/blob/master/src/melee/ft/kinds/ftCommon/ftCo_Dash.c), `0x800CA230`) only checks side-B, item throws, a grab, a forward smash out of the dash, and rolls up to frame 3 (PlCo `0x48`). It doesn't check for a dashback. After that, a back smash input smash turns (Turn), and the held stick dashes the other way on the next frame. The dash's frame at its IASA equals its count, so the earliest dashback is at the dash's 5th count: 5 frames of dash. The event reads PlCo `0x44` from the game, so the cyan frame follows it.

A dash out of a dashback isn't a smash dash (`ftCo_Dash_Enter(gobj, 0)`), so it can dash back again right away. That's why dash dancing has no such wait. Only the first dash out of the crouch does.

## Tests

`tests/test_slalom.py` runs `src/slalom.c` through `tests/slalom_probe.c`. `NativeFighter` models the frame order above, and the OSDs are checked with the event's think run both after the IASA and before it. `NativeTimingTests` reads every character's Squat length from `melee.iso`, PlCo's dash windows, the three IASAs' calls in `Start.dol`, and the instructions around Training Mode's count hook (`0x8006AB78`). `tests/test_settings_extension.py` checks the saved bit. What still needs Dolphin is how it looks: the two labels' spacing at 0.45 scale, and a real run, crouch, dash and turn on a controller.
