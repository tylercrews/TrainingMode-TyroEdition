# Off the top: star KO or screen KO

**It's random.** Every time someone dies off the top, the game rolls 1 to 100. On 16 or less they fly into the screen (a
screen KO), and otherwise they drift off into the background (a star KO). That's **16% screen KOs and 84% star KOs**,
about 1 in 6.

Nothing you do changes the odds: not the move, the knockback, the percent, the DI, the character or the stage.

My own Slippi replays agree: 615 of 3,694 deaths off the top were screen KOs, or 16.6%.

## When it doesn't roll

- **With the free camera on**, it's always a star KO. That's Training Mode's free camera and Special Melee's Camera Mode.
- **Multi-Man Melee's enemies** do neither. They blow up at the top, the way everyone does at the sides.

## The screen KO is faster

| | Stock gone | Respawn starts |
| --- | --- | --- |
| Side or bottom | right away | 60 frames |
| Screen KO | 94 frames | 129 frames |
| Star KO | 131 frames | 176 frames |

- **A star KO keeps you out 47 frames longer** than a screen KO, and 116 longer than dying off the side. That's
  extra time for the other player to get set up.
- **On the last stock**, the match ends when the stock is gone. A star KO drags that out for 2.2
  seconds, and a screen KO for 1.6.
- A screen KO is 1 frame of waiting, 50 of flying at the screen, 3 stuck to it, 40 sliding down and 35 more until the
  respawn. A star KO is 1, then 130 of drifting back, then 45.

## Going over the top without dying

The top blast zone only kills you if you're moving up from knockback at more than 2.4 a frame. A hit starts you at 0.03
times its knockback, so that's about what 80 knockback starts at. If you jump over the top, or the hit has slowed down
enough by the time you get there, you live. The sides and bottom always kill you.

There are a few exceptions, which die there at any speed: standing on something up there, being frozen, and Jigglypuff's
shield break.

## Where it is in the game

`ftCo_800D3158` checks the blast zones and rolls (`HSD_Randi(100) + 1`). The 16 is `PlCo.dat`'s common data 0x520, and
the times are 0x500 to 0x50C and 0x524 to 0x534. Star KOs are the state `DeadUpStar` (4) and screen KOs are `DeadUpFall`
(6), then `DeadUpFallHitCamera` (7).

## How it was measured

`python scripts/crowd_and_star_kos.py` reads the numbers from the ISO and runs the game's own check on all 100 rolls, and
`tests/test_crowd_and_star_kos.py` keeps checking it. The replays' count is by state, over 2,507 of them, and the times
in them match the table.
