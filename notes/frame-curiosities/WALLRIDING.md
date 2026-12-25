# Myth: up-B into a wall goes higher

**MYTH.** Wallriding doesn't extend your up-B. Up-B into a wall and you rise exactly as far as you would at the same
angle in open air. You only lose the sideways part.

| Fox's Firefox, whole up-B | 20° | 30° | 40° | 50° | 60° | 70° |
| --- | --- | --- | --- | --- | --- | --- |
| Rise in open air | 22.2 | 35.5 | 48.1 | 58.2 | 66.9 | 73.5 |
| Rise up a wall | 22.2 | 35.5 | 48.1 | 58.2 | 66.9 | 73.5 |

All 22 characters whose up-B recovers on its own were tried this way, and none of them went any higher.

## Why

- **A wall only pushes you sideways.** The game moves you by your up-B's speed, then moves you out of the wall. That
  only ever changes your x (`mpColl_80044E10` and `mpColl_800454A4`), so the upward part of the move goes through
  untouched.
- **Firefox doesn't know it's on a wall.** Its collision code (`ftFx_SpecialAirHi_Coll`) turns the model when it touches
  one and never changes the speed. It doesn't turn the sideways speed into height.

## What probably started it

This part is a guess. In open air a 45° Firefox ends off to the side, and on a wall it ends right at the ledge. The
wall also lets you up-B from closer in, where the same up-B would otherwise fly right past the ledge. That's more spots
to recover from, just not more height.

## What a wall can do to you

- **End a teleport early.** Sheik, Zelda, Mewtwo and Pikachu stop if they hit a straight wall aimed less than 45° up, and
  Pichu less than 40°. Sheik at 40° rises 30.4 instead of 54.2. From 45° up (Pichu 40°) they slide up it with nothing lost.
  A bump in the side can end one too, like Yoshi's Story's, about 27 under the ledge.
- **Stop you under a lip.** An underside does push you down. Battlefield's cost Fox up to 67.6 of his 81.5.

## What it means for Fox and Falco

Beside a wall, only your height decides the angle: how far out you are doesn't matter. Fox's travel is 81.5 and Falco's
60.1, so he rises `81.5 × sin(angle)`. That matters most on Yoshi's Story, where the spot straight below the ledge is
under the blast zone for Fox, so he has to ride the wall or come in from the side.
[Up-B Sweetspot](../UPB-SWEETSPOT-RESEARCH.md#wallriding-t14) shows the angle to hold at each height.

## How it was measured

With the game's own code, not in Dolphin: `python scripts/wallride.py` runs each up-B and the game's collision on the
stage from the ISO, beside Yoshi's Story's side and again with no stage there. On top of the whole up-Bs, about 1,100 of
Fox's and Falco's travels up the walls of the six legal stages matched open air to within 0.000002. `tests/test_wallride.py` keeps
checking it.
