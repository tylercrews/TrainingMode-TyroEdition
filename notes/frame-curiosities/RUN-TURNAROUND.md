# Turning a run around

**Out of a full run, which way back is fastest depends on what "going the other way" means.** For Fox:

- **Moving the other way soonest: wavedash back.** Fox moves back on frame 4 and is behind where he started on frame
  6. He still faces forward, though, and he's in landing lag through frame 14. A smash turn after it has him dashing
  back on frame 16. By frame 20 he's 26.4 units behind his start, and no other way is behind it at all yet.
- **Facing and dashing the other way soonest: crouch dashback.** Press down, then back on frame 9: that starts a
  smash turn, and he faces back, dashing, on frame 10. The run's slide is still going, though, so he only starts moving back on
  frame 11, and he gets behind his start on frame 21.
- **Run-crouch-dash-turnaround is the crouch dashback made worse.** It faces back 5 frames later, slides 8.7 units
  farther forward, and gets behind its start 13 frames later.
- **Turning the run (TurnRun) is the slowest.** Fox slides forward until frame 18, turns on frame 20 and runs back on
  frame 31.

Frame 1 is the first input out of the run.

## What a run can do

A run can't dash or smash turn. Run's IASA turns the run (TurnRun) with the stick back past PlCo 0x38 (-0.375), and
brakes (RunBrake) with the stick's x under PlCo 0x58 (0.625). Among its other interrupts is a jump, where a wavedash
starts.
RunBrake can't dash either. It turns the run, crouches (Squat) with the stick down, or jumps.

The first state that can dash or smash turn is SquatWait, the held crouch, once Squat's 8 frames end. Every
character's Squat is 8 frames, so a crouch out of a run can act on frame 9: 1 frame of RunBrake, 7 of Squat, then
SquatWait. That's the 8f that Slalom's Crouch Frames OSD shows as its earliest. Dolphin logged it as `SquatWait 1 <
Squat 6 < RunBrake 1`: Squat's entry runs its animation's first frame, so it only counts 6 times.

## Why the crouch dashback beats run-crouch-dash-turnaround

Both crouch the same way. The difference is what comes out of SquatWait.

- **The crouch dashback smash turns.** Back out of SquatWait is a smash turn: it turns on its next frame and dashes
  that frame, with the stick still back.
- **Run-crouch-dash-turnaround dashes forward first, and that dash can't dash back yet.** A dash out of a crouch is a
  smash dash, and a smash dash can't dash back while its frame is at most PlCo 0x44 (4). Its first dashback is on its
  5th count, so the turn comes on frame 14, not 9.
- **The forward dash speeds you back up.** `ftCo_Dash_Enter` sets the speed to the dash's initial speed (Fox's 1.9)
  when you're already moving that way. The crouch had slowed Fox to 1.24, and the dash puts him back at 1.9.
- **A dash back keeps the slide.** When you're still sliding forward, `ftCo_Dash_Enter` adds the dash's 1.9 to the
  slide instead of replacing it. Every bit of forward speed left takes that much off the dash back.
  - Crouch dashback: 1.16 left, so it starts at 0.74 back.
  - Run-crouch-dash-turnaround: 1.50 left, so it starts at 0.40 back.
  - Holding forward through its dash is worse still: 1.18 back by frame 30, against 1.99 for the crouch dashback.

## Why turning the run is slow

- **It slides before it turns.** TurnRun's script pauses its animation (Fox's on its frame 9) until the slide has
  stopped. Only then does it turn, and it plays the rest of its animation before it runs.
- **It slows Fox only 0.12 a frame.** With the stick back, TurnRun speeds you back by the dash's acceleration (Fox's
  0.1 + 0.02) with no friction. That carries straight on through 0, so he's already moving back when he turns. But
  from 2.2 it takes 18 frames to stop.
- **Letting go during it is slower.** With the stick neutral, TurnRun slows by friction instead: 0.08 a frame for
  Fox. He doesn't turn until frame 28.
- **A crouch slows twice as fast as braking.**
  - RunBrake and TurnRun slow by ground friction times PlCo 0x60, which is 1.0: Fox's 0.08.
  - Squat, SquatWait and the smash turn slow by ground friction doubled above walking speed (1.6 for Fox), so 0.16.
  - That's part of why the crouch dashback has only 1.16 of slide left after 9 frames.

## The wavedash back

- **The air dodge throws the run's speed away.** Jump out of the run (Fox's jumpsquat is 3 frames), then air dodge
  back at the shallowest angle on the frame you leave the ground (frame 4). The air dodge replaces the momentum. Fox
  moves 2.67 back on frame 4 and lands sliding back.
- **It doesn't turn you, and it has landing lag.** Fox faces forward through 10 frames of landing lag.
- **Turning after it needs a fresh flick.** After the lag, a smash turn back on frame 15 has him dashing back on 16.
  The stick held back from the air dodge isn't a smash input anymore, so let it go to neutral during the lag and
  flick back again.
- **It's far ahead anyway.** It faces back 6 frames after the crouch dashback does. But when it does, on frame 16,
  Fox is already 17.8 units behind his start. On that frame the crouch dashback is still 8.3 in front of it.

## The numbers

Positions are from where Fox was before frame 1, in Melee units, positive the way he ran. Fox runs at 2.2.

| Technique | Inputs (frame) | Faces back | First moves back | Dashing or running back | Farthest forward | Behind the start | Position on frame 20 | Position on frame 30 | Speed on frame 30 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Crouch dashback | down 1, back 9 | 10 | 11 | 10 | 15.28 | 21 | 1.28 | -18.41 | -1.991 |
| Run-crouch-dash-turnaround | down 1, forward 9, back 14 | 15 | 16 | 15 | 24.00 | 34 | 20.20 | 5.21 | -1.663 |
| Run-crouch-dash-turnaround, forward held | down 1, forward 9, back 14 | 15 | 17 | 15 | 26.86 | after 40 | 25.74 | 15.98 | -1.179 |
| Turn the run (TurnRun), back held | back 1 | 20 | 19 | 31 | 19.08 | 37 | 18.80 | 10.20 | -1.400 |
| Turn the run, let go until it turns | back 1, neutral 2, back once turned | 28 | 28 | 39 | 28.08 | after 40 | 26.40 | 27.36 | -0.360 |
| Wavedash back, then dash back | jump 1, air dodge 4, back 15 | 16 | 4 | 16 | 5.64 | 6 | -26.40 | -48.40 | -2.200 |

### Every character

The first frame each is behind where it started, out of a full run. "after 40" is later than the 40 frames walked.
The crouch dashback turns on frame 9 and dashes back on 10 for everyone, since every Squat is 8 frames.

| Character | Jumpsquat | Crouch dashback | Run-crouch-dash-turnaround | Turn the run (TurnRun), back held | Wavedash back, then dash back |
| --- | --- | --- | --- | --- | --- |
| Mario | 4 | 20 | 34 | after 40 | 6 |
| Fox | 3 | 21 | 34 | 37 | 6 |
| Captain Falcon | 4 | 19 | 30 | 28 | 8 |
| Donkey Kong | 5 | 19 | 32 | after 40 | 8 |
| Kirby | 3 | 17 | 28 | 27 | 5 |
| Bowser | 8 | 22 | 32 | after 40 | 12 |
| Link | 6 | 17 | 27 | 21 | 8 |
| Sheik | 3 | 18 | 32 | 33 | 5 |
| Ness | 4 | 19 | 33 | after 40 | 6 |
| Peach | 5 | 15 | 26 | 21 | 7 |
| Popo | 3 | 22 | 36 | after 40 | 5 |
| Pikachu | 3 | 18 | 30 | after 40 | 5 |
| Samus | 3 | 17 | 33 | 23 | 5 |
| Yoshi | 5 | 21 | 31 | 31 | 8 |
| Jigglypuff | 5 | 15 | 27 | 25 | 7 |
| Mewtwo | 5 | 20 | 32 | 27 | 8 |
| Luigi | 4 | 24 | 38 | 37 | 6 |
| Marth | 4 | 26 | 38 | after 40 | 7 |
| Zelda | 6 | 14 | 24 | 18 | 8 |
| Young Link | 4 | 18 | 30 | 26 | 6 |
| Dr. Mario | 4 | 20 | 34 | after 40 | 6 |
| Falco | 5 | 17 | 31 | 24 | 8 |
| Pichu | 3 | 17 | 29 | after 40 | 5 |
| Mr. Game & Watch | 4 | 20 | 35 | 40 | 6 |
| Ganondorf | 6 | 17 | 29 | 30 | 9 |
| Roy | 5 | 22 | 34 | after 40 | 8 |

The wavedash back wins for everyone, and turning the run never beats the crouch dashback. It comes closest for Link
and Zelda, 4 frames behind. Run-crouch-dash-turnaround is always 10 to 16 frames behind the crouch dashback.

## Not modeled

- **Fox's and Falco's shine.** Their shine's loop can turn around (`ftFx_SpecialLwTurn_Check`, from its IASA), and
  a shine can be jumped out of. A jump-canceled shine out of the run, turned and jumped out of, is another way back.
- **The smash turn's own options.** The crouch dashback's turn checks jumps, grabs, tilts, smashes and jab facing back
  (`ftCo_Turn_IASA`) before its dash. So a grab or attack facing back can come out on frame 10 instead of the dash.
- **Jumping out of TurnRun.** TurnRun's only interrupt is a jump.

## How it was measured

Every number comes from `python -I scripts/run_turnaround.py`. It walks each technique frame by frame in single
precision. It reads the attributes, scripts and animations from `melee.iso`, and the movement code follows the Melee
decomp. Its docstring lists the rules and the functions behind them. `--frames` prints each walk frame by frame, and
`--cast` adds the cast table. The dash, wavedash and friction are `scripts/threat_ranges.py`'s, which the Threat
Range Lines use.

The crouch's frames (RunBrake 1, Squat 6, SquatWait 1) and the forward dash out of SquatWait's first frame match a
Dolphin log of the dashes in Slalom.

### Checking it in game

The rest hasn't been checked in Dolphin yet. In the Training Lab, turn on the Info Display's Position, State Name,
State Frame and Velocity - Self rows, and frame advance out of a full run:

- **Crouch dashback:** RunBrake should slow Fox 0.08, Squat 0.16 down to 1.6 and then 0.08. The dash back should
  start at 0.74 back on frame 10.
- **TurnRun:** it should hold its animation at its frame 9 (from the run's frame 10) until Fox's speed reaches 0
  (frame 19), turn on frame 20 and run on 31. Those three frames are the model's least certain, give or take one.
- **Wavedash back:** the landing lag should end on frame 14, with a smash turn possible on frame 15.
