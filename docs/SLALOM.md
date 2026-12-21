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

- **Crouch Frames:** how long you crouched before you dashed forward out of the crouch. Out of a run it counts from the run's first frame of braking (RunBrake), so the frames your stick takes to get down count too. It shows when the dash starts.
- **Dashback Frames:** how long that dash lasted before you dashed back. It clears to `-` when a new dash out of a crouch starts, and shows when you dash back. Running on out of the dash, or dashing forward again, shows nothing. That isn't a fail.

A dash back out of the crouch itself shows neither: that's a smash turn, not a dash. Dashes that don't come out of a crouch show nothing either. That includes a dash where you pressed down: [a dash can't crouch](#down-in-a-dash) until it ends.

Each result is cyan at the earliest frame the game allows, then green one frame later, yellow two frames later, and red after that. These are the same colors as the global OSDs' timing results.

| OSD | Earliest (cyan) | Green | Yellow | Red |
| --- | --- | --- | --- | --- |
| Crouch Frames, out of a run | 9f | 10f | 11f | 12f or more |
| Crouch Frames, out of standing | 8f | 9f | 10f | 11f or more |
| Dashback Frames | 5f | 6f | 7f | 8f or more |

### Why 9 frames of crouch out of a run, not 1

Down out of a full run goes through three states: **RunBrake**, the run's stop, then **Squat**, the crouch's startup, and then **SquatWait**, holding the crouch.

- Run's IASA (`0x800CA830`) has no crouch check. It brakes, entering RunBrake, once the stick's x is under PlCo `0x58` (0.625) either way ([`ftCo_RunBrake_CheckInput`](https://github.com/doldecomp/melee/blob/master/src/melee/ft/kinds/ftCommon/ftCo_RunBrake.c)).
- RunBrake's IASA (`0x800CADB0`) checks three things: a jump, a turn back (TurnRun), and a crouch, when the stick's y is under -0.6875 (PlCo `0x90`). It has no dash. With the stick already down, it crouches on its first frame, so RunBrake lasts at least 1 frame. A stick that hasn't got far enough down yet keeps it braking, and those frames count.
- A RunBrake that never crouches ends standing (Wait) when its animation or its 30 frames (`max_run_brake_frames`, the same for every character) run out. A dash from there isn't out of a crouch, so it shows nothing.

So out of a run the earliest dash is 1 frame of RunBrake and 8 of crouch: 9. From standing, the crouch starts at Squat, and it's 8. Either way, only SquatWait can dash:

- Squat's IASA ([`ftCo_Squat_IASA`](https://github.com/doldecomp/melee/blob/master/src/melee/ft/kinds/ftCommon/ftCo_Squat.c)) checks specials, attacks, grabs, shield, jumps and platform drops, but no dash. In `Start.dol` it calls neither `ftCo_Dash_CheckInput` (`0x800CA094`) nor the two states that check enters, the smash turn (`0x800C9C74`) and the dash (`0x800CA120`).
- SquatWait's IASA ([`ftCo_SquatWait_IASA`](https://github.com/doldecomp/melee/blob/master/src/melee/ft/kinds/ftCommon/ftCo_SquatWait.c)) calls `ftCo_Dash_CheckInput`. It's a smash input, the stick at 0.8 or more within 2 frames of leaving the center (PlCo `0x3C` and `0x40`). Forward dashes. Back is a smash turn.
- Squat's animation is **8 frames for every character** (common action 30 in each `Pl*AJ.dat`). Squat moves to SquatWait in its Anim callback when the animation ends, and the game runs the Anim callback before the IASA in the same frame. So the earliest dash is on the frame Squat ends: 8 frames of crouch before it.

A smash input during Squat isn't kept for later. Dash_CheckInput only takes one within 2 frames of the stick leaving the center, so the flick has to come as the crouch's startup ends, not during it.

The counts come from Training Mode's state counters (`FighterData.TM`). A state's count starts at 0 on the frame it's entered and goes up once a frame, after the Anim callback and before the IASA. The earliest dash gives RunBrake 1, Squat 7 and SquatWait 1. A crouch out of standing has no RunBrake, so it's cyan at 8. A crouch that starts in SquatWait without a Squat (after a down tilt, say) is cyan at 1.

### Down in a dash

A dash can't crouch. Dash's IASA (`0x800CA230`) checks grabs, smashes, rolls, shield, taunts, jumps, dashes and turns, and running on, but not a crouch, so holding down in a dash does nothing until the dash's animation ends in Wait (18 to 31 frames, by character). Wait crouches on that frame if down is still held, and the crouch counts from there, cyan at 8. A forward smash before then dashes again out of the dash, or out of Wait, with no crouch, so it shows nothing.

In development builds the event logs each dash's last four states and their counts to the console (L/R+Z shows it), newest first, like `Slalom: Dash < SquatWait 1 < Squat 7 < RunBrake 1 < Run 42`. A dash with nothing on Crouch Frames shows what it came out of there. Dashes out of a turn (dash dancing) aren't logged.

### Why 5 frames of dash before the dashback

A dash out of a crouch is a smash dash (`ftCo_Dash_Enter(gobj, 1)`). While a smash dash's animation frame is at most PlCo `0x44` (4.0), its IASA ([`ftCo_Dash_IASA`](https://github.com/doldecomp/melee/blob/master/src/melee/ft/kinds/ftCommon/ftCo_Dash.c), `0x800CA230`) only checks side-B, item throws, a grab, a forward smash out of the dash, and rolls up to frame 3 (PlCo `0x48`). It doesn't check for a dashback. After that, a back smash input smash turns (Turn), and the held stick dashes the other way on the next frame. The dash's frame at its IASA equals its count, so the earliest dashback is at the dash's 5th count: 5 frames of dash. The event reads PlCo `0x44` from the game, so the cyan frame follows it.

A dash out of a dashback isn't a smash dash (`ftCo_Dash_Enter(gobj, 0)`), so it can dash back again right away. That's why dash dancing has no such wait. Only the first dash out of the crouch does.

## Tests

`tests/test_slalom.py` runs `src/slalom.c` through `tests/slalom_probe.c`. `NativeFighter` models the frame order above, and the OSDs are checked with the event's think run both after the IASA and before it. `NativeTimingTests` reads every character's Squat length from `melee.iso`, PlCo's dash windows and its brake and crouch thresholds, the Squat, SquatWait, Dash, Run and RunBrake IASAs' calls in `Start.dol`, and the instructions around Training Mode's count hook (`0x8006AB78`). `tests/test_settings_extension.py` checks the saved bit. What still needs Dolphin is how it looks: the two labels' spacing at 0.45 scale, and a real run, crouch, dash and turn on a controller, with the console's dash log to confirm the states.
