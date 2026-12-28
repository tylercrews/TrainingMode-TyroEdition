# Techchase Distances

**Techchase Distances** is a global setting on the Global Overlays & Gameplay page, in the left column under the Threat Lines rows. Instead of On and Off, you pick the color it's drawn in, or Off (the default). Techchase Training has the same setting as a row under CPU Invincibility Overlay: changing either changes both, and it's saved.

When a fighter lands knocked down, it shows where that fighter can end up:

- **A line along the floor**, almost solid, from where its left roll would stop to where its right one would. It follows the floor's slopes, and stops where the floor ends at a ledge or a platform's edge, as the rolls do.
- **Ticks across the line**, up and down, at each option's spot: both ends, and where it lies or landed, its in-place option.
  - After a tech, the ticks are tech left, tech in place and tech right, from where the landing's knockback slide stops, since the slide carries on through the tech (see [the slide](#the-knockback-slide)). They stay there through the roll.
  - After a missed tech, they're the getup rolls left and right, and the getup stand or attack in place, from where it lies once its slide stops. They follow it while it's down (a hit or a jab reset can push it), then stay where it got up from.
- **After a missed tech, its getup attack's hitboxes**, drawn like the hitbox trails: every frame each hitbox is out, joined into capsules, around where it lies. The first hit is bright and the later ones faint, so the bright side is the side that hits first, and when the first hit covers both sides, both are bright. Hitbox Trails See-Thru draws them more translucent, as it does the trails.
- **A ^ (face up) or v (face down)** above the getup attack. Which way a character lies decides which side its getup attack hits first, so this is for learning to read it from the character. The game decides it on the landing frame, from the character's pose (see [which way it lies](#which-way-it-lies)).
- **Once it gets up some other way** (a getup stand or roll, a jab reset's stand included), the getup attack and its ^ or v go away, since they were a little distracting once it can't attack. The line and ticks stay. A getup attack keeps them.

A [Slippi Gecko code](../slippi-gecko-codes/techchase-distances/README.md) draws the same in orange in any match, netplay and replays included. A second one, Opaque Line, draws the line, ticks and mark solid, over the getup attack.

It's drawn for every fighter, humans and CPUs (Nana too), since you can techchase a human, from the landing until the option ends, the fighter's hit out of it or it leaves the ground. A missed tech's bounce doesn't count as leaving it: the game calls most of it airborne, but only the model bounces, and the fighter stays on the floor, so the overlay stays up through it instead of flickering off (see [the bounce](#a-missed-techs-bounce)). It's all behind the fighters and items, so it never covers a character: the line and ticks over the stage, and the hitboxes hidden behind the stage like the hitbox trails. A tech that started before the overlay saw it (turning it on mid-roll, a savestate loaded mid-roll) isn't drawn. A fighter that's invisible (Techchase Training's Tech Invisibility) shows nothing, so the overlay doesn't give away its option.

## The rolls and getup attacks

From `melee.iso` by `scripts/techchase_distances.py` (`--markdown` prints this table), in Melee units. Forward is the way the character faces; the line mirrors them when it faces left. Some characters' rolls are longer one way, and some characters' getup rolls are shorter face down (Pikachu, Pichu). The getup attack's sides are where each hit reaches (a side counts when it reaches at least half as far as the other), and its frames are the move's frames with a hitbox out, by when the getup attack starts.

| Character | Tech roll forward / back | Getup roll face up | Getup roll face down | Getup attack face up | Getup attack face down |
| --- | --- | --- | --- | --- | --- |
| Mario | 44.0 / 44.0 | 38.5 / 38.5 | 38.5 / 38.5 | back, then front (frames 21-22, 25-26) | back, then front (frames 20-21, 26-27) |
| Fox | 38.4 / 38.4 | 33.6 / 33.6 | 33.6 / 33.6 | front, then back (frames 18-20, 25-27) | back, then front (frames 20-21, 26-27) |
| Captain Falcon | 42.7 / 38.8 | 34.0 / 34.0 | 34.0 / 34.0 | both, then both (frames 20-21, 29-30) | back, then front (frames 21-22, 27-28) |
| Donkey Kong | 45.0 / 45.0 | 35.0 / 35.0 | 35.0 / 35.0 | back, then both (frames 7-8, 19-20) | front, then back (frames 20-21, 25-26) |
| Kirby | 32.2 / 32.2 | 27.6 / 27.6 | 27.6 / 27.6 | back, then front (frames 20-21, 25-26) | back, then front, then front (frames 21-22, 25, 27-28) |
| Bowser | 41.3 / 41.4 | 29.0 / 31.0 | 29.0 / 29.0 | both, then front (frames 19-20, 26-27) | front, then back (frames 11-12, 27-28) |
| Link | 48.8 / 48.8 | 42.7 / 42.7 | 42.7 / 43.9 | front, then back (frames 20-21, 29-30) | back, then front (frames 16-17, 25-27) |
| Sheik | 49.0 / 49.0 | 35.0 / 35.0 | 35.0 / 35.0 | front, then both (frames 18-20, 25-27) | back, then front (frames 17-18, 21-22) |
| Ness | 40.0 / 40.0 | 35.0 / 35.0 | 35.0 / 35.0 | back, then front (frames 21-22, 25-26) | back, then front (frames 20-21, 26-27) |
| Peach | 46.0 / 46.0 | 40.2 / 40.2 | 40.2 / 40.2 | back, then front (frames 18-20, 26-28) | front, then back (frames 18-19, 26-27) |
| Ice Climbers | 46.0 / 46.0 | 40.2 / 40.2 | 40.2 / 40.2 | back, then front (frames 7-12, 22-27) | back, then front (frames 20-21, 26-27) |
| Pikachu | 36.0 / 36.0 | 35.1 / 33.3 | 26.1 / 23.9 | back, then front (frames 14-15, 19-20) | front, then back (frames 18-19, 24-25) |
| Samus | 35.2 / 35.2 | 30.8 / 30.8 | 30.8 / 30.8 | both, then both (frames 20-21, 29-30) | back, then front (frames 20-21, 26-28) |
| Yoshi | 42.0 / 42.0 | 37.8 / 37.8 | 36.8 / 36.8 | front, then back (frames 14-15, 20-21) | front, then back (frames 15-16, 26-27) |
| Jigglypuff | 29.7 / 32.9 | 28.2 / 28.2 | 28.5 / 26.0 | back, then front (frames 20-21, 25-26) | back, then front (frames 21-22, 25-27) |
| Mewtwo | 40.0 / 40.0 | 35.0 / 35.0 | 35.0 / 35.0 | both (frames 19-32) | both (frames 21-36) |
| Luigi | 50.0 / 50.0 | 43.8 / 43.8 | 43.8 / 43.8 | back, then front (frames 21-22, 25-26) | back, then front (frames 20-21, 26-27) |
| Marth | 46.1 / 46.1 | 37.7 / 31.1 | 34.9 / 34.6 | back, then front (frames 21-24, 31-32) | front, then back (frames 23-24, 28-29) |
| Zelda | 50.4 / 50.4 | 44.1 / 44.1 | 44.1 / 44.1 | back, then front (frames 18-20, 26-28) | front, then back (frames 18-19, 26-27) |
| Young Link | 38.4 / 38.4 | 33.6 / 33.6 | 33.6 / 34.6 | front, then back (frames 20-21, 29-30) | back, then front (frames 16-17, 25-27) |
| Dr. Mario | 44.0 / 44.0 | 38.5 / 38.5 | 38.5 / 38.5 | back, then front (frames 21-22, 25-26) | back, then front (frames 20-21, 26-27) |
| Falco | 44.0 / 44.0 | 38.5 / 38.5 | 38.5 / 38.5 | front, then back (frames 18-20, 25-27) | back, then front (frames 20-21, 26-27) |
| Pichu | 25.0 / 25.0 | 19.5 / 18.5 | 14.5 / 13.3 | back, then front (frames 14-15, 19-20) | front, then back (frames 18-19, 24-25) |
| Mr. Game & Watch | 30.6 / 30.6 | 30.6 / 30.6 | 30.6 / 30.6 | front, then back (frames 21-22, 34-35) | front, then back (frames 21-22, 33-34) |
| Ganondorf | 47.6 / 43.2 | 37.8 / 37.8 | 37.8 / 37.8 | both, then both (frames 20-21, 29-30) | back, then front (frames 21-22, 27-28) |
| Roy | 43.3 / 43.2 | 35.4 / 29.2 | 32.8 / 32.5 | back, then front (frames 21-24, 31-32) | front, then back (frames 23-24, 28-29) |

## A missed tech's bounce

A missed tech lands in DownBound (26 frames), the bounce, before the fighter lies in DownWait. Slippi replays show the game flagging most of it airborne (`phys.air_state` 1 from its frame 1 to 4, by character and face, until frame 21), but its collision is the ground's on every frame (`ftCo_DownBound_Coll`), so the fighter stays on the floor and slides along it with its landing momentum. It only leaves the floor by sliding off a ledge (Fall) or into a wall (DownReflect).

**Nothing can be done during it, airborne or not.** DownBound's interrupt (`ftCo_DownBound_IASA`) is empty, so the airborne flag gives no air options (no jump, aerial, air dodge or drift: its physics is ground friction). What's pressed during it still counts once it ends:

- **A or B, any time from the landing, is the getup attack** on the frame the bounce ends (`ftCo_80098400`). The landing clears the press counters, and the buffer (PlCo's `0x24C`, 60 frames) is longer than the bounce.
- **The stick (or C-stick) held left or right when it ends rolls straight out of it** (`ftCo_Down_CheckInput`). Otherwise it lies in DownWait, which reads the getup inputs every frame.
- **It can be hit**: DownDamage or a jab reset. DownDamage's airborne frames are a real knock off the floor, so the overlay drops it until it lands again. A hit during a face-up bounce lies face down after (see [which way it lies](#which-way-it-lies)).

A roll straight out of a face-up bounce is the face-down roll: `ftCo_Down_CheckInput` picks the face-up roll (DownFowardU, DownBackU) only from DownWaitU, and from DownBoundU it's DownFowardD or DownBackD. The replays agree: 110 of 122 rolls straight out of a face-up bounce were face-down ones, and the other 12 had the stick pushed first on the frame the bounce ended, which goes through DownWaitU into the face-up roll on that frame. The getup attack and stand do follow the face. For most characters the two rolls are the same length, but not for Bowser, Link, Pikachu, Yoshi, Jigglypuff, Marth, Young Link, Pichu and Roy. So during the bounce the overlay shows the face-down rolls, since that's what a held stick gives; once it lies in DownWait, DownDamage or DownSpot, the rolls for the way it lies; and once a roll starts, that roll's.

## The knockback slide

A knockdown keeps sliding along the floor with the knockback it landed with, and the slide carries on under whatever comes next: the bounce, a tech, a getup roll, stand or attack. The game moves the fighter by its own motion plus the knockback every frame, so a tech roll goes its length from wherever the slide would have taken it. Slippi replays showed teching in place a median 4.9 units from where it landed, and the tech rolls 3.0 (forward) and 4.2 (back) units off their ends, so it's all drawn from where the slide stops:

- On the ground, the game keeps the knockback as a ground speed (`xF0_ground_kb_vel`, MexTK's `phys.self_vel_ground.Y`; on the landing frame, it's the knockback's x), and slows it each frame by the character's ground friction × the floor's (`Stage_GetGroundFrictionMultiplier`, 1 for the Ice Climbers) × PlCo's `0x200` (1.0).
- In the air, the knockback slows by PlCo's `0x204` (0.051) a frame along its direction. DownBound's airborne frames slow it this way though the fighter's on the floor; the generator reads them from each character's DownBoundU and DownBoundD scripts (the airborne event, 0x64), and they match the replays.
- It walks the slide's distance along the floor like the rolls, so a slide off a platform's end is drawn from the end.

From every DownBound frame on a flat floor in the replays, it's within 0.01 units of where the slide stopped on 5464 of 5824 frames; the rest are the first frames of a few bounces and slides that hit a wall, a ledge or another fighter's push. Teching in place is now a median 0 units off (61 of 82 within 0.1), and 30 of 33 back tech rolls and 17 of 30 forward ones end within 0.1 units of their ticks. What it can't know: another fighter pushing it, a wall stopping it (DownReflect) and a slope's share of the airborne part, which it takes as the knockback's x share.

## Which way it lies

It isn't random, and the ^ or v shows it from the landing frame. The game decides it once, on the frame it lands, from the character's pose: `ftCo_80097570` looks at the HipN bone, and a character landing on its back lies face up (DownBoundU) and on its belly face down (DownBoundD) (some characters' bone is the other way round, `x2226_b1`). The pose comes from the tumble or knockback animation it was in as it hit the floor, so you read it from the character: back or belly toward the floor as it lands.

It keeps that face through the bounce, DownWait, the getup stand and the getup attack (the bounce's getup attack, `ftCo_80098400`, and DownWait's both pick DownAttackU when it lies face up). Two things change it:

- **A roll straight out of the bounce** is the face-down roll (above).
- **A hit during a face-up bounce** is DownDamageD, so it lies face down after: `ftCo_8009F184` picks DownDamageU only from DownWaitU. The replays show it 17 times. The overlay's mark and getup attack follow it, since they're read from the state on every frame it's down.

## How it works

- `src/techchase_distances_game.c` draws it from a GObj on `LINES_GX_LINK`, pass `LINES_GX_PASS` (laser_lines.h), made at each match start, so the match camera draws the fighters and items over it. The line and ticks are one `GX_LINES` batch, 3 pixels wide, with no depth test, at alpha 235, almost solid. The spheres are `Develop_DrawSphere`, which depth tests and writes no depth below alpha 255, the first hit at the hitbox trails' current alpha (216, or 96 with See-Thru) and the later ones a little more opaque than the trails' history (100 instead of 84, or 48 instead of 32 with See-Thru), since at the trails' own they were a little too faint.
- `src/techchase_distances.h` follows each fighter (`TCD_Track`). It's placed where the fighter's slide stops (`TCD_Slide`) on every frame of DownBound, DownWait, DownDamage and DownSpot (DownBound's airborne flag is ignored, since it stays on the floor), and kept through the getup that follows (DownStand, DownAttack, DownFoward, DownBack). The getup attack and the mark are drawn from it while the anchor's state isn't DownStand, DownFoward or DownBack (`TCD_Spheres_Of`, `TCD_Not_Attack`). A tech (Passive, PassiveStandF, PassiveStandB) is placed on its first frame (`TM.state_frame` 0), from where it landed before the roll moves it. The roll's physics runs the frame after it lands, since the tech starts in the landing frame's collision.
- `TCD_Slide` runs the game's knockback physics forward from the fighter's state frame until the speed is gone (600 frames at most): the ground friction on the ground, the air decay on DownBound's airborne frames (`bound_air` in the data header) and while it's airborne. `TCD_Place` walks that far along the floor and draws from there.
- The walk (`TCD_Walk`) goes the roll's length along the floor line the fighter's on and the floor lines it connects to (`line_next`/`line_prev`, a floor line that starts where this one ends), as far along each slope as the game moves it, and stops at the floor's end, as `EnvironmentCollision_StopAtLedge` (the rolls' collision) stops it.
- `src/techchase_distances_data.h` is generated: run `python -I scripts/techchase_distances.py` after a change to how it measures. `tests/test_techchase_distances.py` checks the header and this table against the script, and the drawing against the table.
