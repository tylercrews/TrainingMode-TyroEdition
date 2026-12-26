# Edge Cancel Training

Select **General Tech → Edge Cancel Training**, or find it in All Events. Land close enough to an edge that you slide off it, and the rest of your landing lag is gone. A thick line on the floor by the edge shows where to land, and the text says how close you were. The same lines can be [on in any match](#on-in-any-match), as the Edge Cancel Overlay. Source: [src/edgecancel.c](../src/edgecancel.c). The game's rules, and every character's moves, are in [the edge cancel notes](../notes/EDGE-CANCELS.md).

You're alone, as any character on any legal stage. Hazards are off, so Randall isn't there.

## The two modes

**Mode** is in the menu, and it's saved.

- **Reset** picks a platform and side for you, and puts you on it facing the edge. After each try you're put back: on another edge if you made it, or the same one if you missed. The main stage's two ledges are in it too. Final Destination has only those.
- **Free Play** leaves you alone. Every edge has its lines, and any of them counts.

| D-pad (Reset only) | Does |
| --- | --- |
| Left | The same edge again |
| Right | Another edge |

In Reset, any aerial or waveland counts as a try once you land it on the edge's floor. Landing somewhere else on the way isn't one, and neither is an ordinary landing that you stand out. Coming down past the edge is a miss, but dropping through the platform or running off it isn't.

## The lines

- **The thick line is where to land at the speed you're going now**: anywhere on it, and you slide off the edge it starts at. It grows and shrinks with your speed while you're in the air, and it's only there while you're moving toward that edge.
- **Green saves the most frames, yellow the fewest.** Each step is one more frame of sliding before you go over.
- **The thin line** under it is how far it goes at your top drift speed, so there's something to aim for from the ground.
- **The yellow arrow** is up while you're in the air facing the edge, since then you have to hold toward it to slide off.
- **The white post** marks the edge Reset picked.

How long they are depends on the move's landing lag. They're for the aerial or air dodge you're in, or your last one, and **Lines:** at the top says which. For aerials it's the lag with an L-cancel. It starts on neutral air.

## On in any match

**Edge Cancel Overlay** (Off / On, saved) is a global setting that draws the same lines outside the event, as Free Play has them: at every edge of the stage and its platforms. It's on the Global Overlays & Gameplay page, in the right column under Powershield Bubble, and in Training Lab's Global Settings, under Global Guide Lines. It's Off to start.

- **Every human player gets theirs**, for the speed they're going and the last aerial or air dodge they did (a neutral air until they do one). CPUs don't.
- **Legal stages only**, and never on Randall, who's too narrow and never still.
- **They're hidden** while you're dead, respawning, in knockback or teching.
- They draw behind the characters. Edge Cancel Training always draws its own, so the setting changes nothing there.

The [Edge Cancel Overlay Gecko code](../slippi-gecko-codes/edge-cancel-overlay/README.md) draws them in vanilla Melee and on Slippi, for every character. Online they're only yours. All three are drawn by [src/edge_cancel_overlay.h](../src/edge_cancel_overlay.h).

## Sliding off or teetering

- **Facing away from the edge**, you always slide off.
- **Facing it**, you slide off if you hold all the way toward it. If you don't, you teeter.
- **Both count.** A teeter ends the lag on the same frame as sliding off, but it stops you on the edge.

## What it shows

| Line | Means |
| --- | --- |
| Edge canceled: saved 5 of 5 frames | You slid off. It's green if you saved as many as that landing can, and yellow if not |
| Teetered: saved 5 of 5 frames | The same, but you stopped on the edge |
| 1.3 too far from the edge, 1 frame early | You landed 1.3 short of the thick line. At your speed, one more frame in the air would have made it |
| You weren't moving toward the edge | You landed with no speed, so there was nothing to slide with |
| 2.3 past the edge | You came down past it (Reset only) |
| Wrong edge | You edge canceled, but not on the one it picked |

The line under it says how far from the edge you landed, that you missed the L-cancel, or how to slide off instead of teetering. On the right:

| Row | Is |
| --- | --- |
| Landed | How far from the edge you landed |
| Reach | The farthest you could have been at that speed |
| L-Cancel | Whether you got it, for aerials |
| Ledge | How many frames after landing you grabbed the ledge |
| Made | How many you've made, out of your tries |

Free Play says nothing about landings more than 25 from the edge, or ordinary ones that weren't close.

## From a teeter to the ledge

A teeter on the main stage can get you to the ledge fast, because you can turn around on the edge without moving. It's in the event's **Help** too:

1. Teeter, facing the ledge.
2. **Tap back** to turn around.
3. **Jump** on the next frame.
4. **Air dodge** out and a little down (about 20° under level) as you leave the ground. You slide right off, facing the stage.
5. **Fast fall** as soon as you're falling, and you grab the ledge.

Done perfectly, that's 9 to 15 frames from the teeter on Battlefield:

| Frames | Characters |
| --- | --- |
| 9 | Pichu |
| 10 | Fox, Kirby, Pikachu, Samus |
| 11 | Ice Climbers, Sheik, Yoshi |
| 12 | Captain Falcon, Falco, Ness |
| 13 | Donkey Kong, Dr. Mario, Jigglypuff, Luigi, Mario, Marth, Mewtwo, Mr. Game & Watch, Roy, Young Link, Zelda |
| 14 | Link, Peach |
| 15 | Bowser, Ganondorf |

`python scripts/edge_cancel_landings.py ledge` measures it. After a landing by a main stage ledge, the event gives you extra time to go for it, and says how many frames it took. The count starts at the landing, not the teeter.

**Turning around and shielding doesn't drop you off.** It was tried with Marth on all six legal stages, plus about a thousand random tries, and the shield never slipped off the edge.

## Checked, and not checked

`python tests/test_edgecancel.py` lands all 26 characters' aerials with the game's own landing, friction and edge check, right inside and right outside the thick line, and compares what the event says with what the game did. It does the same for wavelands, empty landings and Yoshi's Story's slopes. `tests/test_player_overlays.py` checks whose lines the global setting draws and where, and `tests/test_edge_cancel_gecko.py` that the Gecko code draws the same ones as the event.

To check in Dolphin:

- [ ] **The lines** are on the floor, behind your character, and easy to read in both modes.
- [ ] **The global setting** in a VS match and the Lab: each human's lines, following their speed and last aerial, and none on a stage that isn't legal. Look at whether every edge at once is too much in a real match.
- [ ] **The Gecko code** on Slippi, online and in a replay.
- [ ] **Sliding off slowly by a main stage ledge.** Its floor reaches about 1 past the ledge for someone in the air, so the game can land you again right after you slide off. The event only counts the first landing, but it may cost you the frames you saved.
- [ ] **From a teeter to the ledge**, on a few stages.
- [ ] **Fountain of Dreams**: the lines and your starting place follow the platforms, and a low one isn't picked.
- [ ] **Yoshi's Story**: the lines by the ledges follow the slopes.
- [ ] **The text** fits, and isn't in the way.
