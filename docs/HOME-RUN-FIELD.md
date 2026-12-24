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
- **The pause menu** has Help, Retry (the timer starts over; Z while paused does the same) and Exit. Nothing is saved.

The contest's bat is still on top of the pillar.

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
