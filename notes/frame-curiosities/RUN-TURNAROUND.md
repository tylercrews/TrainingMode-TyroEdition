# Turning a run around

**Out of a full run, which way back is fastest depends on what "going the other way" means.** For Fox:

- **Moving the other way soonest: wavedash back.** Fox moves back on frame 4 and is behind where he started on frame
  6. He still faces forward, though, and he's in landing lag through frame 14. A smash turn after it has him dashing
  back on frame 16. By frame 20 he's 26.4 units behind his start, and no other way is behind it at all yet.
- **Facing and dashing the other way soonest: crouch dashback.** Press down, then back on frame 9: that starts a
  smash turn, and he faces back, dashing, on frame 10. The run's slide is still going, though, so he only starts moving back on
  frame 11, and he gets behind his start on frame 21.
- **Walking out of the crouch first is 2 frames behind it.** Let the stick go to the middle on frame 9 and he stands up,
  press forward on 10 and he walks, and flick back on 11 to smash turn: he faces back, dashing, on frame 12 and gets
  behind his start on frame 24. It skips the forward dash's wait, so it's 2 frames ahead of run-crouch-dash-turnaround.
- **Run-crouch-dash-turnaround is the crouch dashback made worse.** It faces back 4 frames later, slides 7.1 units
  farther forward, and gets behind its start 11 frames later.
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
SquatWait. That's the `8cw -> 1f` that Slalom's Crouch Frames OSD shows as its earliest. Dolphin logged it as `SquatWait 1 <
Squat 6 < RunBrake 1`: Squat's entry runs its animation's first frame, so it only counts 6 times.

## Why the crouch dashback beats run-crouch-dash-turnaround

Both crouch the same way. The difference is what comes out of SquatWait.

- **The crouch dashback smash turns.** Back out of SquatWait is a smash turn: it turns on its next frame and dashes
  that frame, with the stick still back.
- **Run-crouch-dash-turnaround dashes forward first, and that dash can't dash back yet.** A dash out of a crouch is a
  smash dash, and a smash dash can't dash back while its frame is at most PlCo 0x44 (4). Its entry runs its first
  frame, as Squat's does, so its frame is its count + 1, and its first dashback is on its 4th count: the turn comes on
  frame 13, not 9.
- **The forward dash speeds you back up.** `ftCo_Dash_Enter` sets the speed to the dash's initial speed (Fox's 1.9)
  when you're already moving that way. The crouch had slowed Fox to 1.24, and the dash puts him back at 1.9.
- **A dash back keeps the slide.** When you're still sliding forward, `ftCo_Dash_Enter` adds the dash's 1.9 to the
  slide instead of replacing it. Every bit of forward speed left takes that much off the dash back.
  - Crouch dashback: 1.16 left, so it starts at 0.74 back.
  - Run-crouch-dash-turnaround: 1.50 left, so it starts at 0.40 back.
  - Holding forward through its dash is worse still: 1.20 back by frame 30, against 1.99 for the crouch dashback.

## Walking out of the crouch

- **SquatWait can't walk, but standing up can.** SquatWait's IASA checks for a smash input (a dash forward, or a smash
  turn back), and without one stands up (SquatRv) once the stick's y is over -0.625 (PlCo 0x94). It has no walk.
  SquatRv can't dash or turn, but it walks with the stick forward at PlCo 0x24 (0.18) or more (`ftCo_SquatRv_IASA`,
  `ftCo_Walk_CheckInput`), and Walk smash turns the way SquatWait does (`ftCo_Walk_IASA`).
- **So it takes a frame to stand up and a frame to walk.** Stand up on frame 9 and walk on 10, then a flick back on 11
  smash turns Fox, and he faces back, dashing, on frame 12. Walk's smash turn has no wait, unlike the forward dash,
  which is why it beats run-crouch-dash-turnaround. Those two frames are why it doesn't beat the crouch dashback.
- **The walk barely speeds you up.** One frame of walk takes Fox from 1.16 to 1.20, where run-crouch-dash-turnaround's
  dash puts him back at 1.9. So his dash back starts at 0.78 back.

### Why the walk only comes out sometimes

It comes down to what SquatWait reads on the frame the stick leaves the crouch.

- **It checks for a smash first.** The stick at 0.8 or more forward on the frame it crossed 0.25, or the next (PlCo
  0x3C, 0x08 and 0x40), dashes forward: the start of a run-crouch-dash-turnaround.
- **Only without one does it stand up**, once the stick's y is over -0.625. After that any forward walks, even a smash,
  since SquatRv can't dash. A fresh smash only walks for 1 frame, though: it still counts on its second frame, and Walk
  can dash.
- **So a quick push from down to forward dashes.** If SquatWait reads the stick in the middle, or forward past 0.25
  for 2 frames before it gets to 0.8, it stands up instead, and the walk follows.
- **The game only reads the stick once a frame.** A push that takes about 2 frames reads as a smash on some tries and
  not on others, depending on where the reads land in it. That's probably the polling inconsistency.

Two ways to walk out every time:

- **Let go, then press forward.** Let go of down and the stick springs to the middle. Once SquatWait reads it there,
  it stands up, and any forward after that walks. Give the middle a frame: let go and push forward faster than that,
  and the game can read down, then forward, which is a smash.
- **Roll through down-forward.** Brake the run with down, then hold down-forward while you crouch, and roll up to
  forward when the crouch ends. Once the stick has been past 0.25 forward for 2 frames, it isn't a smash when it gets to
  0.8, so SquatWait stands up whenever the stick's y gets over -0.625. Down-forward too soon keeps the run going, since
  the run only brakes with the stick under 0.625 forward.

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
| Crouch, walk out, dashback | down 1, neutral 9, forward 10, back 11 | 12 | 13 | 12 | 17.56 | 24 | 7.01 | -12.82 | -2.015 |
| Run-crouch-dash-turnaround | down 1, forward 9, back 13 | 14 | 15 | 14 | 22.42 | 32 | 17.50 | 1.95 | -1.674 |
| Run-crouch-dash-turnaround, forward held | down 1, forward 9, back 13 | 14 | 16 | 14 | 24.66 | 40 | 22.96 | 12.58 | -1.201 |
| Turn the run (TurnRun), back held | back 1 | 20 | 19 | 31 | 19.08 | 37 | 18.80 | 10.20 | -1.400 |
| Turn the run, let go until it turns | back 1, neutral 2, back once turned | 28 | 28 | 39 | 28.08 | after 40 | 26.40 | 27.36 | -0.360 |
| Wavedash back, then dash back | jump 1, air dodge 4, back 15 | 16 | 4 | 16 | 5.64 | 6 | -26.40 | -48.40 | -2.200 |

### Every character

The first frame each is behind where it started, out of a full run. "after 40" is later than the 40 frames walked.
The crouch dashback turns on frame 9 and dashes back on 10 for everyone, since every Squat is 8 frames.

| Character | Jumpsquat | Crouch dashback | Crouch, walk out, dashback | Run-crouch-dash-turnaround | Turn the run (TurnRun), back held | Wavedash back, then dash back |
| --- | --- | --- | --- | --- | --- | --- |
| Mario | 4 | 20 | 23 | 33 | after 40 | 6 |
| Fox | 3 | 21 | 24 | 32 | 37 | 6 |
| Captain Falcon | 4 | 19 | 21 | 29 | 28 | 8 |
| Donkey Kong | 5 | 19 | 22 | 31 | after 40 | 8 |
| Kirby | 3 | 17 | 19 | 27 | 27 | 5 |
| Bowser | 8 | 22 | 24 | 31 | after 40 | 12 |
| Link | 6 | 17 | 19 | 26 | 21 | 8 |
| Sheik | 3 | 18 | 21 | 31 | 33 | 5 |
| Ness | 4 | 19 | 22 | 32 | after 40 | 6 |
| Peach | 5 | 15 | 18 | 24 | 21 | 7 |
| Popo | 3 | 22 | 25 | 35 | after 40 | 5 |
| Pikachu | 3 | 18 | 20 | 29 | after 40 | 5 |
| Samus | 3 | 17 | 20 | 31 | 23 | 5 |
| Yoshi | 5 | 21 | 24 | 29 | 31 | 8 |
| Jigglypuff | 5 | 15 | 17 | 26 | 25 | 7 |
| Mewtwo | 5 | 20 | 23 | 31 | 27 | 8 |
| Luigi | 4 | 24 | 28 | 36 | 37 | 6 |
| Marth | 4 | 26 | 30 | 37 | after 40 | 7 |
| Zelda | 6 | 14 | 16 | 23 | 18 | 8 |
| Young Link | 4 | 18 | 20 | 29 | 26 | 6 |
| Dr. Mario | 4 | 20 | 23 | 33 | after 40 | 6 |
| Falco | 5 | 17 | 20 | 29 | 24 | 8 |
| Pichu | 3 | 17 | 20 | 28 | after 40 | 5 |
| Mr. Game & Watch | 4 | 20 | 23 | 34 | 40 | 6 |
| Ganondorf | 6 | 17 | 19 | 28 | 30 | 9 |
| Roy | 5 | 22 | 25 | 32 | after 40 | 8 |

The wavedash back wins for everyone, and turning the run never beats the crouch dashback. It comes closest for Link
and Zelda, 4 frames behind. Walking out of the crouch is 2 to 4 frames behind the crouch dashback, and
run-crouch-dash-turnaround 8 to 14.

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
Dolphin log of the dashes in Slalom, and frame advance in Dolphin agreed with the dash's wait before its dashback. That
log also had fast tries that stood up (SquatRv) and walked.

### Checking it in game

The rest hasn't been checked in Dolphin yet. In the Training Lab, turn on the Info Display's Position, State Name,
State Frame and Velocity - Self rows, and frame advance out of a full run:

- **Crouch dashback:** RunBrake should slow Fox 0.08, Squat 0.16 down to 1.6 and then 0.08. The dash back should
  start at 0.74 back on frame 10.
- **Walking out:** SquatRv on frame 9, Walk on 10 at 1.20, the smash turn on 11, and the dash back starting at 0.78
  back on 12.
- **TurnRun:** it should hold its animation at its frame 9 (from the run's frame 10) until Fox's speed reaches 0
  (frame 19), turn on frame 20 and run on 31. Those three frames are the model's least certain, give or take one.
- **Wavedash back:** the landing lag should end on frame 14, with a smash turn possible on frame 15.
