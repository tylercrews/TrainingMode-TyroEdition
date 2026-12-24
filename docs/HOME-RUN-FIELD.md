# Home Run Contest Field Play

Select **General Tech → Home Run Contest Field Play** (the last event), or find it in All Events. Free play on the Home Run Contest's field, with no CPU: it's for practicing things you do one way over and over, like dashing to the right, without having to restart a lot. Source: [src/homerun.c](../src/homerun.c).

| D-pad | Puts you |
| --- | --- |
| Left | At the start of the flat part, just past the pillar, facing right. You start the event here too |
| Down | In the center, still facing the way you were |
| Right | At the far right end, 10 units before the drop, facing left |

Up is still your taunt. Popo brings Nana along, a few units behind him.

- **Going off either end** puts you back at the last spot you picked. On the right, that's 30 units down after you fall off. On the left there's an invisible wall on the ground behind the pillar, so it's when you get to that. A KO does the same.
- **The timer** counts up at the top of the screen and never runs out. From an hour on it shows the hours. Respawning and the D-pad don't touch it, and it stops while you're paused.
- **The pause menu** has [Max Dash Dance OSDs](#max-dash-dance-osds) (Off by default, saved), Help, Retry (the timer starts over; Z while paused does the same) and Exit.

The contest's bat is still on top of the pillar.

## Max Dash Dance OSDs

For covering ground with a dash dance: dash forward as long as you can without running, and back as short as you can. Dash, dash back, then dash forward again, and as that last dash starts, both show in the middle of the screen, where Slalom's OSDs are:

| OSD | Counts | Cyan | Green | Yellow | Red |
| --- | --- | --- | --- | --- | --- |
| **Dash Forward** | How long you dashed before you turned back | Your character's max | 1f off | 2f off | 3f or more off |
| **Dash Back** | How long you dashed back before you turned forward | 1f | 2f | 3f | 4f or more |

Keep going and they update on every dash forward. The turn between two dashes is 1 frame and isn't in either count. **Max** under Dash Forward is the longest your character can dash:

| Max | Characters |
| --- | --- |
| 18f | Mewtwo |
| 15f | Captain Falcon, Donkey Kong, Ganondorf, Marth, Peach, Roy, Zelda |
| 13f | Bowser, Ice Climbers, Ness, Pichu, Pikachu, Yoshi |
| 12f | Jigglypuff, Kirby, Link, Young Link |
| 11f | Falco, Fox |
| 10f | Dr. Mario, Luigi, Mario |
| 8f | Mr. Game & Watch, Samus |
| 7f | Sheik |

- **The max** is the last frame before you'd run. A dash with the stick held forward runs once its script sets command variable 0, and on that frame the game (`ftCo_Dash_IASA`, `0x800CA230`) still looks for a dashback first. Holding on past it runs, which shows nothing new.
- **Longer than the max** is possible if you let go of the stick before the run, since the dash coasts on. It's colored by how far off it is, the same as a short one.
- **Which way is forward** is the way you dash first. If the dash back is the longer one and within 2 frames of the max, that way is forward from then on, so a little dash the wrong way to start doesn't swap the two.
- **1f back** is the earliest: a dash out of a dashback can turn around on its first frame. Only a dash from standing has to wait (4 frames, PlCo `0x44`).
- Running, standing, jumping or anything else ends the dash dance. What's shown stays up until the next one.

The counts are Training Mode's state counters, from its timing observer, as [Slalom's](SLALOM.md#how-the-osds-follow-you) are.

## The field

Everything here is from the stage's file (`GrHr.usd`), its code (`grhomerun.c` in the Melee decomp, `0x8021C750` on) and `Start.dol`. The stage's scale is 1.

- It's external stage 84 (`GRKINDEXT_HOMERUN`), internal 67.
- **The floor** is collision line 3, flat from x = 28.75 (under the pillar) to 14652.3 in the file. The stage's update adds 20000 to the end, so it really ends at x = 34652.3. The event reads the live line, so its center and right spots follow it.
- **The pillar's** top is at y = 39.8, from x = -47.6 to 54.1, and that's where the game spawns you. The left spot, x = 66.67, is where the contest counts 0 from.
- **On the left** the ground goes on to x = -201.6, with a wall there up to y = 1533, so you can't fall off. The event respawns you 20 units from the edge.
- **On the right** there's nothing past the end. The game's own blast zone is at about y = -190, a long way down, so the event respawns you at -30, or 60 past the end if you're still in the air.

## What the event works around

- **The camera.** The contest follows the Sandbag, so the stage's update (map GObj 10's proc `0x8021D680`, priority 4) takes your camera box out every frame. `FollowPlayer` puts it back at priority 5, before the camera's own update at 18.
- **The floor you see** is 160-unit pieces around the camera, at most 64 (map GObj 10's first stage variable). The update adds or drops one a frame at each end, so after a D-pad jump you'd stand on nothing for a few seconds. `BuildFloor` makes the whole set at once, over the range the update would pick. It doesn't rebuild when the pieces are already there.
- **The timer's hours.** Without `timerShowsHours` in the event's match data (the match rules' byte 1, bit `0x02`), the minutes start over at 100.

`tests/test_homerun.py` runs the event against a model of the stage and checks these numbers against the game's files.
