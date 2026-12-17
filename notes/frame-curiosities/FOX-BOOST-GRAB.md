# Fox: boost grab vs. JC grab

**Fox's boost grab isn't worth learning.** Timed so the grab box comes out on the same frame:

- **JC grab:** reaches about **4.9 units farther** than the best boost grab.
- **Plain dash grab (Z):** still about **1.4 farther** than the boost grab.

Fox's dash attack never moves him faster than he already runs, so there's no speed to carry into the grab. Its slow
first frame also costs him ground. The JC grab wins out of a dash too, by the same margin.

## How a boost grab works

Press A in a run, or in a dash after its first 4 frames, for dash attack. Then hold shield (L, R, a light analog
press or Z) on any of the next 3 frames. The dash attack turns into a dash grab that keeps dash attack's speed and
slides on it (`ftCo_800D8AE0`, dash attack's interrupt; the window is PlCo 0x68 = 3).

- **Shield already held when A goes in:** you get a plain dash grab instead. The run and dash check for a grab before
  dash attack.
- **A in a dash's first 4 frames:** that's forward smash, not dash attack (PlCo 0x44 = 4). Out of a dash, the soonest A
  is the dash's frame 5.

## Why Fox's doesn't boost

- **Dash attack throws away the run's speed.** Fox's dash attack is root motion: every frame its animation sets his
  speed (`ft_80085030`), from the frame A goes in. It moves him 1.585, then 2.140, then 2.147 a frame, then slower.
  Fox runs 2.2 a frame.
- **The grab slides off dash attack's last frame.** The dash grab keeps that speed and loses 0.08 a frame. Shield 1, 2
  or 3 frames after A slides off 1.585, 2.140 or 2.147. That's never as fast as the 2.2 a plain dash grab out of the
  run slides off.
- **It's late.** The dash grab's 12 frames of startup only begin 1 to 3 frames after A.
- **The JC grab is fast and long.**
  - Its standing grab is out on frame 7 instead of 12, so Fox keeps running at full speed longer before he starts to
    slow.
  - Its grab box reaches 12.16 in front of him, against the dash grab's 11.41.
  - All it gives up is jumpsquat's one frame, which takes 0.16 off his speed: friction doubles above walking speed.
- **A whiff ends sooner.** The standing grab is 30 frames long and the dash grab 40. A JC grab timed to come out with
  the boost grab finishes 5 frames sooner.

The best boost grab is shield 2 frames after A (A, nothing, shield). Out of a run it's out on frame 14, 13 frames after
A. Fox has slid 23.2 by then, and the grab box reaches 34.6. Shield 3 after A is barely faster (2.147) and a frame
later. Shield 1 after A is much worse: it slides off dash attack's slow first frame.

## The numbers

Reach is how far ahead of Fox's starting spot the front of his grab box gets, in Melee units. Fox runs 2.2 a frame.
A grab box is out for 2 frames, and the tables give both. Frame 1 is the first input. "Same frame" rows are timed to
come out on the boost grab's frame, so Fox runs the frames before them.

### Out of a full-speed run

| Grab | Inputs (frame) | Grab box out | Speed it slides from | Reach, first frame | Reach, second frame |
| --- | --- | --- | --- | --- | --- |
| Boost grab, shield 1 after A | A 1, shield 2 | 13–14 | 1.585 | 25.77 | 26.31 |
| JC grab, same frame | jump 6, Z 7 | 13–14 | 2.040 | 37.24 | 38.64 |
| Dash grab, same frame | Z 2 | 13–14 | 2.200 | 33.77 | 34.93 |
| Boost grab, shield 2 after A | A 1, shield 3 | 14–15 | 2.140 | 34.58 | 35.68 |
| JC grab, same frame | jump 7, Z 8 | 14–15 | 2.040 | 39.44 | 40.84 |
| Dash grab, same frame | Z 3 | 14–15 | 2.200 | 35.97 | 37.13 |
| Boost grab, shield 3 after A | A 1, shield 4 | 15–16 | 2.147 | 36.81 | 37.91 |
| JC grab, same frame | jump 8, Z 9 | 15–16 | 2.040 | 41.64 | 43.04 |
| Dash grab, same frame | Z 4 | 15–16 | 2.200 | 38.17 | 39.33 |

Each one as soon as it can:

| Grab | Inputs (frame) | Grab box out | Speed it slides from | Reach, first frame | Reach, second frame |
| --- | --- | --- | --- | --- | --- |
| Boost grab, shield 2 after A | A 1, shield 3 | 14–15 | 2.140 | 34.58 | 35.68 |
| JC grab | jump 1, Z 2 | 8–9 | 2.040 | 26.24 | 27.64 |
| Dash grab | Z 1 | 12–13 | 2.200 | 31.57 | 32.73 |

### Out of a dash from standing

Frame 1 is the dash. Fox is at full speed from its frame 4, so this is the run table shifted by the dash's first
frames.

| Grab | Inputs (frame) | Grab box out | Speed it slides from | Reach, first frame | Reach, second frame |
| --- | --- | --- | --- | --- | --- |
| Boost grab, shield 1 after A | dash 1, A 5, shield 6 | 17–18 | 1.585 | 32.13 | 32.67 |
| JC grab, same frame | dash 1, jump 10, Z 11 | 17–18 | 2.040 | 43.60 | 45.00 |
| Dash grab, same frame | dash 1, Z 6 | 17–18 | 2.200 | 40.13 | 41.29 |
| Boost grab, shield 2 after A | dash 1, A 5, shield 7 | 18–19 | 2.140 | 40.94 | 42.04 |
| JC grab, same frame | dash 1, jump 11, Z 12 | 18–19 | 2.040 | 45.80 | 47.20 |
| Dash grab, same frame | dash 1, Z 7 | 18–19 | 2.200 | 42.33 | 43.49 |
| Boost grab, shield 3 after A | dash 1, A 5, shield 8 | 19–20 | 2.147 | 43.17 | 44.27 |
| JC grab, same frame | dash 1, jump 12, Z 13 | 19–20 | 2.040 | 48.00 | 49.40 |
| Dash grab, same frame | dash 1, Z 8 | 19–20 | 2.200 | 44.53 | 45.69 |

Each one as soon as it can:

| Grab | Inputs (frame) | Grab box out | Speed it slides from | Reach, first frame | Reach, second frame |
| --- | --- | --- | --- | --- | --- |
| Boost grab, shield 2 after A | dash 1, A 5, shield 7 | 18–19 | 2.140 | 40.94 | 42.04 |
| JC grab | dash 1, jump 2, Z 3 | 9–10 | 1.740 | 23.84 | 24.94 |
| Dash grab | dash 1, Z 2 | 13–14 | 1.900 | 27.97 | 28.83 |

## How it was measured

Every number comes from `python -I scripts/boost_grab_reach.py`, which walks each try frame by frame in single
precision. It reads the attributes, scripts and animations from `melee.iso`, and the movement code follows the Melee
decomp. Its docstring lists the rules and the functions behind them. `--frames` prints the boost grab's and the
same-frame JC grab's walks frame by frame. The dash and jumpsquat physics are `scripts/threat_ranges.py`'s, which the
Threat Range Lines use.

- **Dash attack:** root motion, which throws away whatever speed Fox had. It runs its first frame on the frame A goes
  in.
- **Dash grab and standing grab:** both keep their speed and lose 0.08 a frame.
- **Grab boxes:** both grabs' boxes are on TopN, so the reach is Fox's position plus each box's forward offset, times
  his 0.96 model scale, plus its radius.
- **Frame counting:** an interrupt-entered grab runs its script a frame late. Its script's "until 6" puts the standing
  grab on frame 7, its known frame, and the dash grab's "until 11" puts it on 12.

### Checking it in game

This hasn't been checked in Dolphin yet. In the Training Lab, turn on the Info Display's Position, State Name, State
Frame and Velocity - Self rows, and frame advance through a boost grab out of a run:

- Dash attack's frames should move 1.585, 2.140 and 2.147.
- The dash grab should start from the last of those and lose 0.08 a frame.
- The dash grab's box should come out on its frame 12.
