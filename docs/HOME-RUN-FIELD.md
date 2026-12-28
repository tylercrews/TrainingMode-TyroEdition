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
- **The pause menu** has [OSDs](#osds) (Off by default, saved), [Help](#the-parts-of-a-dash) (the D-pad, the parts of a dash, max dash dancing and pivot fsmashes), Retry (the timer starts over; Z while paused does the same) and Exit.

The contest's bat is still on top of the pillar.

## OSDs

**OSDs** in the pause menu is Off, [Max Dash Dance](#max-dash-dance) or [Pivot Fsmash](#pivot-fsmash), one set at a time. Both go in the middle of the screen, where Slalom's are.

### Max Dash Dance

For covering ground with a dash dance: dash forward as long as you can without running, and back as short as you can. Dash, dash back, then dash forward again, and as that last dash starts, both show:

| OSD | Counts | Cyan | Green | Yellow | Red |
| --- | --- | --- | --- | --- | --- |
| **Dash Forward** | How long you dashed before you turned back | Your character's max | 1f off | 2f off | 3f or more off |
| **Dash Back** | How long you dashed back before you turned forward | 1f | 2-3f | 4-6f | 7f or more |

Dash Back's colors are the looser ones, since getting it down to 1f every time is hard.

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

### The parts of a dash

| Frames | What you can do |
| --- | --- |
| 1-4, from standing | Not dash back yet. After a dashback there's no wait: you can on frame 1 |
| From then to your **max** | Dash back on any of them |
| The next one, still holding forward | You run. That ends the dash, and from a run you skid to turn around |
| After it, with the stick let go | You never run. The dash coasts to the end of its animation, slowing down, and you can still dash back until about frame 20 |

So **Max 11f** for Fox isn't where he stops moving. It's the last frame he can dash back on before he'd run. His whole dash is 22 frames, which is what you see if you let go of the stick or don't hold it far enough to run. The whole dash is 18 frames (Mr. Game & Watch) to 31 (Donkey Kong, Link and Young Link).

### Pivot Fsmash

Dash, flick the stick back, and fsmash on the 1 frame you've turned around, before you dash back. Each try shows:

| OSD | Shows | Cyan | Green | Yellow | Red |
| --- | --- | --- | --- | --- | --- |
| **Fsmash Timing** | **Perfect**, or how many frames early or late you pressed it | The pivot frame | 1f late, and it still came out | 2f or more late, and it still came out | It didn't come out |
| **Stick Back** | How many frames you held the flick | 1f, an empty pivot | | | 1f with A, which needs the stick held |

Stick Back is white for anything else, since holding it is fine: it only means you had 1 frame to press fsmash.

**How it works.** This is the same for every character:

- **Frame 0** is the flick. The stick reaches all the way back (0.8) within 2 frames of leaving the middle (0.25), and you start turning around.
- **Frame 1** is the pivot frame. You face the other way, and the game looks for an fsmash first, then for a dash back.

| Pressed on | C-stick | A |
| --- | --- | --- |
| Frame 0 or before | Nothing: "1f Early" | A dash attack the way you were going: "1f Early" |
| **Frame 1** | **Pivot fsmash** | **Pivot fsmash**, if the stick is still back and it was a fast flick |
| After, stick still held | Nothing, you're dashing back: "1f Late" | A dash attack the other way: "1f Late" |
| After, stick let go by frame 1 | An fsmash, only later: "1f Late" | A jab: "1f Late" |

- **Letting go after 1 frame** (an empty pivot) is the easier way with the C-stick. You stay in the turn (10 frames for most characters, 8 for Mr. Game & Watch and 14 for Mewtwo) instead of dashing back, so an fsmash a little late still comes out.
- **The C-stick** only counts on the frame it gets all the way over, so pressing it early and holding it doesn't work. Pressing it the way you were dashing is on time too, but the fsmash faces that way: "Faced Forward".
- **A is stricter.** The stick has to go from the middle to all the way back in a single frame, and still be there on frame 1. A flick that took 2 frames gets you an ftilt ("Flick Too Slow"), and one you let go of a jab ("Stick Let Go"), with the timing right in both.
- **With the bat,** the C-stick throws it, so swing it with A. This one is from the code and isn't tested.

Fsmash Timing reads **No Pivot** when there wasn't one to press fsmash on, with the reason under it:

| Reason | What happened |
| --- | --- |
| **Flick Too Slow** | The stick took 3 frames or more from the middle to all the way back, so the dash kept going |
| **Dash Too Short** | You flicked in the first 4 frames of a dash from standing, which can't turn around yet. The C-stick does an fsmash right away there, so it looks like a pivot fsmash but isn't one |
| **Already Running** | You flicked after the dash turned into a run, so you skidded |

- **What counts as a try:** a C-stick press up to 20 frames from the pivot frame, since it does nothing else in a dash, or an A press up to 5 frames from it, since that's also just a dash attack. Presses with no pivot are up to 5 frames from the flick. In a dash dance, a press goes with the nearest flick.
- What's shown stays up until the next try, so dash dancing in between doesn't clear it.
- The slide isn't shown. It's 0.2 to 2 units depending on the character, and the timing barely changes it.

It comes from the Melee decomp's `ftCo_Dash_IASA`, `ftCo_Turn_IASA` and `ftCo_AttackS4_CheckInput`, and `tests/test_homerun.py` plays these inputs in the game's own code to check what comes out and what the OSDs say.

## The field

Everything here is from the stage's file (`GrHr.usd`), its code (`grhomerun.c` in the Melee decomp, `0x8021C750` on) and `Start.dol`. The stage's scale is 1.

- It's external stage 84 (`GRKINDEXT_HOMERUN`), internal 67.
- **The floor** is collision line 3, flat from x = 28.75 (under the pillar) to 14652.3 in the file. The stage's update adds 20000 to the end, so it really ends at x = 34652.3. The event reads the live line, so its center and right spots follow it.
- **The pillar's** top is at y = 39.8, from x = -47.6 to 54.1, and that's where the game spawns you. The left spot, x = 66.67, is where the contest counts 0 from.
- **On the left** the ground goes on to x = -201.6, with a wall there up to y = 1533, so you can't fall off. The event respawns you 20 units from the edge.
- **On the right** there's nothing past the end. The game's own blast zone is at about y = -190, a long way down, so the event respawns you at -30, or 60 past the end if you're still in the air.

## What the event works around

- **The camera.** The contest follows the Sandbag, so the stage's update (map GObj 10's proc `0x8021D680`, priority 4) takes your camera box out every frame. `FollowPlayer` puts it back at priority 5, before the camera's own update at 18.
- **Dash dancing.** The game frames 99 units ahead of you on this stage and 40 behind, so the camera swung to the other side each time you turned: 49 units back and forth in Fox's max dash dance. `SteadyCamera` frames the same on both sides and follows a point that barely moves while you're within 20 units of it, which makes it 2. In a run you're about 25 units ahead of the center, with 49 showing on each side (64 in widescreen). It runs at priority 18 between your camera update and the camera's, by its GObj's `p_link`.
- **The floor you see** is 160-unit pieces around the camera, at most 64 (map GObj 10's first stage variable). The update adds or drops one a frame at each end, so after a D-pad jump you'd stand on nothing for a few seconds. `BuildFloor` makes the whole set at once, over the range the update would pick. It doesn't rebuild when the pieces are already there.
- **The timer's hours.** Without `timerShowsHours` in the event's match data (the match rules' byte 1, bit `0x02`), the minutes start over at 100.

`tests/test_homerun.py` runs the event against a model of the stage and checks these numbers against the game's files.
