# Slalom

Select **Minigames → Slalom**. Dash dance around poles on Final Destination: each pole you pass counts, and a timed run lasts one minute and saves your best. The score is in the bottom left corner, in the same spot as Eggs-ercise's Bottom Left egg counter, with your best (or Free Practice) under it.

The pause menu contains:

- **Retry:** restart the event. Z while paused does the same.
- **Enable Free Practice:** restart with no time limit, the clock counting up and no high score saved. Saved; retries keep it until Reset Event Settings.
- **OSDs:** **Off** (the default), **Run-Crouch-Dash-Turnaround** or **Crouch Dashback**, saved. Each shows [two OSDs](#osds) in the middle of the screen, for two ways of turning a run around. Only one set shows at a time.
- **SquatWait Yellow>Green:** Off (the default) or On, saved. You flash yellow on the last 2 frames of the crouch's startup (Squat) and green on SquatWait's first 2, the first frame a crouch can dash or smash turn out of. It's the global Actionable Yellow>Green's cue for the crouch alone, shown with that setting off; with it on, this row changes nothing, since the global cue covers the crouch too.
- **Reset Event Settings:** turn Free Practice, the OSDs and SquatWait Yellow>Green Off and restart in a timed run. Scores and global settings are unchanged.
- **Exit:** return to the Event Select Screen.

## OSDs

Both sets are for turning a full run around by crouching out of it. They sit in the middle of the screen, where Low Laser Puff Practice has its OSDs, a little farther apart for their longer names, and they're hidden while paused. Changing the row clears what they show.

- **Run-Crouch-Dash-Turnaround:** crouch out of the run, dash forward out of the crouch, then dash back.
  - **Crouch Frames:** how long you waited to move again once crouchwait came, whether you dash or walk ([how it reads](#crouch-frames)). If you let the crouch go and stand first, those frames count too. It shows when you start moving, with what you went into on the line above it: **To Dash**, **To Walk**, or **To Dashback** if you dashed back without moving forward first.
  - **Dashback Frames:** every frame from the end of the crouch until you start to dash back, whatever you did in between. On the line above it is the state you dashed back from: **From Dash**, **From Walk**, **From Standing**, **From Slow Turn** (a turn that wasn't a smash, then dashed), or **From Crouch** (straight back out of the crouch, 0f).
  - Frames spent standing up are after the crouch and before you move, so they count in both.
  - Both clear to `-` when a crouch ends, or when a brake ends without one, so an old count never stays up looking like a new one. Running on before you dash back leaves Dashback Frames at `-`. That isn't a fail.
- **Crouch Dashback:** crouch out of the run, then dash straight back out of the crouch.
  - **Crouch Frames:** how long you waited to dash back once crouchwait came. It shows when the turn starts.
  - **Dashback:** **Success** in green when the dash back comes out, or **Fail** in red with the reason under it (see [below](#why-a-crouch-dashback-fails)).

### Crouch Frames

Both sets' Crouch Frames read the same way:

- **`8cw -> 1f`** when you waited for crouchwait (SquatWait), the first state that can dash or turn. **8cw** is the frame crouchwait started on, and **1f** is the frame you acted on, counting only the frames you could act: 1f is the first. The color goes by that second number alone.
- **`Early Release 5f`**, always red, when you let go of the crouch before crouchwait came, with the frame you let go on. It takes the count's place.

Out of a run, the cw number counts from RunBrake, the run's stop that down puts you in before the crouch, so it's 8 at the earliest. The frames your stick takes to get down push it later (`10cw -> 1f`). From standing it counts from the crouch, and it's always 7.

Letting go means the stick left the crouch (above -0.625, PlCo `0x94`, where SquatWait stands up) during Squat, or a dash input during RunBrake or Squat, which the game drops. It's only an Early Release if you weren't crouching when crouchwait came, so you stood up. Getting back down in time isn't one, and neither is a dash or turn that came out on crouchwait's first frame anyway. In Run-Crouch-Dash-Turnaround it shows as soon as the crouch ends and stays when you move, with To Dash, To Walk or To Dashback above it. In Crouch Dashback it needs the stick heading back, since just standing up isn't a try.

Each frame count is cyan at the earliest frame the game allows, in the global OSDs' timing colors. Run-Crouch-Dash-Turnaround's Crouch Frames has the normal **1f per color**. The two dashback counts have the **more forgiving** colors, 2 frames of green and 3 of yellow, so getting close still looks good ([both schemes](../DEVELOPMENT.md#timing-color-schemes)).

| OSD | Colors | Earliest (cyan) | Green | Yellow | Red |
| --- | --- | --- | --- | --- | --- |
| Run-Crouch-Dash-Turnaround's Crouch Frames | 1f per color | 1f | 2f | 3f | 4f or more |
| Run-Crouch-Dash-Turnaround's Dashback Frames | More forgiving | 4f or less | 5f or 6f | 7f to 9f | 10f or more |
| Crouch Dashback's Crouch Frames | More forgiving | 1f | 2f or 3f | 4f to 6f | 7f or more |

Dashback Frames is colored against the dash forward's earliest dashback, whatever you did, so the routes compare: walking out can dash back at 2f, 1 to stand up and 1 of walk. Crouch Frames is colored against the earliest dash, so walking out is green at best, `8cw -> 2f` out of a run, for the frame it takes to stand up.

Only the set that's on follows you: a dash forward shows nothing on Crouch Dashback. Dashes that don't come out of a crouch show nothing either. That includes a dash where you pressed down: [a dash can't crouch](#down-in-a-dash) until it ends.

Which is faster for turning around? The crouch dashback, by 4 frames, and it carries less of the run's speed forward. Walking out of the crouch before the dash back is in between, 2 frames behind the crouch dashback. See [Turning a run around](../notes/frame-curiosities/RUN-TURNAROUND.md), which also compares turning the run and a wavedash back.

### Why 8 frames of crouch out of a run

Down out of a full run goes through three states: **RunBrake**, the run's stop, then **Squat**, the crouch's startup, and then **SquatWait**, holding the crouch.

- Run's IASA (`0x800CA830`) has no crouch check. It brakes, entering RunBrake, once the stick's x is under PlCo `0x58` (0.625) either way ([`ftCo_RunBrake_CheckInput`](https://github.com/doldecomp/melee/blob/master/src/melee/ft/kinds/ftCommon/ftCo_RunBrake.c)).
- RunBrake's IASA (`0x800CADB0`) checks three things: a jump, a turn back (TurnRun), and a crouch, when the stick's y is under -0.6875 (PlCo `0x90`). It has no dash. With the stick already down, it crouches on its second frame, so RunBrake lasts at least 1 frame. A stick that hasn't got far enough down yet keeps it braking, and those frames count.
- A RunBrake that never crouches ends standing (Wait) when its animation or its 30 frames (`max_run_brake_frames`, the same for every character) run out. A dash from there isn't out of a crouch, so it shows nothing.

Only SquatWait can dash or turn:

- Squat's IASA ([`ftCo_Squat_IASA`](https://github.com/doldecomp/melee/blob/master/src/melee/ft/kinds/ftCommon/ftCo_Squat.c)) checks specials, attacks, grabs, shield, jumps and platform drops, but no dash. In `Start.dol` it calls neither `ftCo_Dash_CheckInput` (`0x800CA094`) nor the two states that check enters, the smash turn (`0x800C9C74`) and the dash (`0x800CA120`).
- SquatWait's IASA ([`ftCo_SquatWait_IASA`](https://github.com/doldecomp/melee/blob/master/src/melee/ft/kinds/ftCommon/ftCo_SquatWait.c)) calls `ftCo_Dash_CheckInput`. It's a smash input: the stick at 0.8 or more (PlCo `0x3C`) on the frame it crossed 0.25 (`0x08`) or the next (`0x40`, 2). Forward dashes. Back is a smash turn, which turns on its next frame and dashes then if the stick is still back that far ([`ftCo_Turn_IASA`](https://github.com/doldecomp/melee/blob/master/src/melee/ft/kinds/ftCommon/ftCo_Turn.c)).
- Squat's animation is **8 frames for every character** (common action 30 in each `Pl*AJ.dat`). Its entry runs the animation's first frame (`ftAnim_8006EBA4`), and it moves to SquatWait in its Anim callback when the animation ends, which the game runs before the IASA in the same frame. So Squat counts 6 frames, and SquatWait can dash on its first.

The counts come from Training Mode's state counters (`FighterData.TM`). A state's count starts at 0 on the frame it's entered and goes up once a frame, after the Anim callback and before the IASA. The earliest dash out of a run gives RunBrake 1, Squat 6 and SquatWait 1: 8. A Dolphin log of the dashes in Slalom showed exactly that, `Dash < SquatWait 1 < Squat 6 < RunBrake 1 < Run 26`. That's `8cw -> 1f`. A crouch out of standing has no RunBrake, so it's `7cw`. A crouch that starts in SquatWait without a Squat (a landing, say) is `1cw`.

A smash input during RunBrake or Squat isn't kept for later. Dash_CheckInput only takes one on the frame the stick crosses 0.25 or the next, so a flick on Squat's last frame still dashes on SquatWait's first, but an earlier one is gone. In that Dolphin log, fast tries that showed nothing on the old OSDs had dropped their dash this way: they stood up (SquatRv) and walked, and only dashed later. That's what Early Release shows now.

### Walking out of the crouch

SquatWait stands up (SquatRv) when the stick leaves the crouch without a smash. SquatRv's IASA (`0x800D6694`) has no dash or turn, but it walks with the stick 0.18 forward (PlCo `0x24`), and Walk's (`0x800C9614`) dashes and smash turns the way SquatWait's does. So a slower push forward, or one a frame after you let go of down, walks. A hard push after standing up walks for 1 frame and then dashes, since the smash still counts on its second frame.

Run-Crouch-Dash-Turnaround used to follow only a dash straight out of SquatWait. An attempt that walked showed nothing and left the last one's counts up, often a perfect 8f. Now it follows you from the crouch through standing, walking, dashing and slow turns until you dash back, run or do something else.

A slow turn is the same state as a smash turn (Turn), and it dashes on the frame it turns around if back was smashed by then ([`ftCo_Turn_IASA`](https://github.com/doldecomp/melee/blob/master/src/melee/ft/kinds/ftCommon/ftCo_Turn.c)). UCF's dashback makes one a smash turn on its first frame, so a turn that dashes that soon counts as a dash back out of the state before it, not From Slow Turn.

### Why a crouch dashback fails

- **Too Early:** you pressed back, or let go of the crouch on the way back, before crouchwait. The game drops it. Pressed back during RunBrake, it turns the run instead (TurnRun).
- **Stood Up First:** the stick left the crouch's zone before it reached 0.8 back. SquatWait stands up (SquatRv) as soon as the stick's y is above -0.625 (PlCo `0x94`), and a stick rolled through the middle on its way back gets there first.
- **Not a Smash:** the stick got 0.8 back, but 2 or more frames after it crossed 0.25, so it wasn't a smash input. A stick that far back is out of the crouch's zone too, so you stood up.
- **Let Go of Back:** the smash turn came out, but the stick wasn't still 0.8 back on its next frame, so it didn't dash.

For Stood Up First and Not a Smash, Crouch Frames shows the frame you stood up on in white (`8cw -> 3f`). Too Early shows Early Release, and Let Go of Back shows the turn's frame in its usual color, since the turn came out. Standing up with the stick not heading back (less than 0.25 back), or doing anything else out of the crouch, shows nothing. UCF's crouch fix only changes where SquatWait stands up, so the reasons follow what happened either way.

### Down in a dash

A dash can't crouch. Dash's IASA (`0x800CA230`) checks grabs, smashes, rolls, shield, taunts, jumps, dashes and turns, and running on, but not a crouch, so holding down in a dash does nothing until the dash's animation ends in Wait (18 to 31 frames, by character). Wait crouches on that frame if down is still held, and the crouch counts from there, `7cw`. A forward smash before then dashes again out of the dash, or out of Wait, with no crouch, so it shows nothing.

### Why 4 frames of dash before the dashback

A dash out of a crouch is a smash dash (`ftCo_Dash_Enter(gobj, 1)`). While a smash dash's animation frame is at most PlCo `0x44` (4.0), its IASA ([`ftCo_Dash_IASA`](https://github.com/doldecomp/melee/blob/master/src/melee/ft/kinds/ftCommon/ftCo_Dash.c), `0x800CA230`) only checks side-B, item throws, a grab, a forward smash out of the dash, and rolls up to frame 3 (PlCo `0x48`). It doesn't check for a dashback. After that, a back smash input smash turns (Turn), and the held stick dashes the other way on the next frame. The dash's entry runs its animation's first frame (`ftAnim_8006EBA4`), as Squat's does, so at its IASA the dash's frame is its count + 1, and the earliest dashback is at the dash's 4th count: 4f. The event reads PlCo `0x44` from the game, so the cyan frame follows it.

A dash out of a dashback isn't a smash dash (`ftCo_Dash_Enter(gobj, 0)`), so it can dash back again right away. That's why dash dancing has no such wait. Only the first dash out of the crouch does.

### How the OSDs follow you

The OSDs follow the player through Training Mode's timing observer (`TM_EventTiming`, the one Powershield Training and Powershield Rally use), so they don't depend on when the event's think runs. The game calls it right before the IASA, once the stick has been read, which is where letting go early is seen, and on each state change, with the state being left and its count. The event lets go of it on Exit and Retry, and a savestate restore drops a crouch in progress. A crouch the restore cut into shows nothing.

## Tests

`tests/test_slalom.py` runs `src/slalom.c` through `tests/slalom_probe.c`. `NativeFighter` steps a fighter in the game's order, with its stick read and its smash window counted the way procInput does, and calls the timing observer where the game does. The OSD tests drive both sets with it: the earliest crouch and dashback, later frames' colors, walking and standing out of the crouch, slow turns with and without UCF's dashback, Early Release and what isn't one, each failure reason, and what shows nothing. `NativeTimingTests` checks the model against the game:

- every character's Squat length, from `melee.iso`;
- PlCo's stick thresholds and dash windows;
- the Squat, SquatWait, Dash, Run and RunBrake IASAs' calls in `Start.dol`;
- where procInput resets the stick's timer;
- the instructions around Training Mode's count hook (`0x8006AB78`) and the observer's hooks before the IASA (`0x8006B7F4`) and on a state change.

`SquatCueSettingTests` checks SquatWait Yellow>Green's row: it loads the saved bit, lends its value to Training Mode's cue and gives it back on Exit and Retry. `tests/test_settings.py` checks that cue with the row lent: Squat and SquatWait's frames show as the global setting shows them, with nothing else cued. `tests/test_settings_extension.py` checks the three saved bits.

What still needs Dolphin:

- how it looks: the OSDs row's long value, squeezed to fit, and the reason line's spacing at 0.45 scale;
- SquatWait Yellow>Green's flash on every crouch, with Actionable Yellow>Green off and on, and that it's gone in other events;
- the cw and Early Release lines, the To and From lines, Success and each Fail reason on a controller, with and without UCF.
