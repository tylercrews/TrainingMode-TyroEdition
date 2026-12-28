# Edge Cancel Training

Select **General Tech → Edge Cancel Training**, or find it in All Events. Land close enough to an edge that you slide off it, and the rest of your landing lag is gone. Dots on the floor by the edge show where to land, and the OSDs say how close you were. The same dots can be [on in any match](#on-in-any-match), as the Edge Cancel Overlay. Source: [src/edgecancel.c](../src/edgecancel.c). The game's rules, and every character's moves, are in [the edge cancel notes](../notes/EDGE-CANCELS.md).

You're alone, as any character on any legal stage. Hazards are off, so Randall isn't there.

## The two modes

**Mode** is in the menu, and it's saved.

- **Reset** has you go for one edge over and over. It has a gold ! over it, and after each try you're put back on its platform, facing it.
- **Free Play** leaves you alone. Every edge has its dots, and any of them counts.

**Target Edge** (saved) is the edge for Reset: the left or right one of the main stage, the left, top or right platform, or **Random**, which gives you another one each time you make it. A stage without that platform uses the main stage, like Final Destination, or Fountain of Dreams while the platform's sunk.

| D-pad (Reset only) | Does |
| --- | --- |
| Left / Right | The next edge that way, which is your new Target Edge. With Random, another edge |
| Up / Down | The same edge again |

In Reset, any aerial or waveland counts as a try once you land it on the edge's floor. Landing somewhere else on the way isn't one, and neither is an ordinary landing that you stand out. Coming down past the edge is a miss, but dropping through the platform or running off it isn't.

## The dots

- **Land on any of the dots at the speed you're going now**, and you slide off the edge they start at. They reach farther the faster you go, and they're only there while you're in the air moving toward that edge.
- **Cyan saves the most frames**, green one less, and yellow the rest.
- **The small dim dots** are how far they'd go at your top drift speed, so there's something to aim for from the ground.
- **The yellow arrow** is up while you're in the air facing the edge, since then you have to hold toward it to slide off. In Free Play it's for the edge of whatever you're over.
- **The gold !** is over Reset's target.

How far they go depends on the move's landing lag. They're for the aerial or air dodge you're in, or your last one, and **Dots:** at the top says which. For aerials it's the lag with an L-cancel. It starts on neutral air.

## On in any match

**Edge Cancel Overlay** (Off / On, saved) is a global setting that draws the same dots outside the event, as Free Play has them: at every edge of the stage and its platforms. It's on the Global Overlays & Gameplay page, in the right column under Powershield Bubble, and in Training Lab's Global Settings, under Global Guide Lines. It's Off to start.

- **Every human player gets theirs**, for the speed they're going and the last aerial or air dodge they did (a neutral air until they do one). CPUs don't.
- **Legal stages only**, and never on Randall, who's too narrow and never still.
- **They're hidden** while you're dead, respawning, in knockback or teching.
- They draw behind the characters. Edge Cancel Training always draws its own, so the setting changes nothing there.

The [Edge Cancel Overlay Gecko code](../slippi-gecko-codes/edge-cancel-overlay/README.md) draws them in vanilla Melee and on Slippi, for every character. Online they're only yours. All three are drawn by [src/edge_cancel_overlay.h](../src/edge_cancel_overlay.h).

## Sliding off or teetering

- **Facing away from the edge**, you always slide off.
- **Facing it**, you slide off if you hold all the way toward it. If you don't, you teeter.
- **Both count.** A teeter ends the lag on the same frame as sliding off, but it stops you on the edge.

## L-canceling too

Trying to L-cancel never hurts an edge cancel. The edge cancel works the same with or without it, and missing the L-cancel even gives you longer to slide, since the lag's longer. You want it anyway, for when you miss the edge.

Just press it before you land. A fresh L or R once you've slid off is an air dodge.

## What it shows

| OSD | Says |
| --- | --- |
| Edge Cancel | **Slid Off** or **Teetered**, in cyan if you saved every frame you could, green for one less and yellow for fewer. In red: **Too Far**, with how many frames early you landed at that speed or that you missed the L-cancel, **Not Moving**, **Past Edge** (you came down past it, Reset only) or **Wrong Edge** (you edge canceled, but not on the target) |
| Saved | How many frames of lag you skipped, out of how many you could have |
| Distance | How far from the edge you landed, and the most it could have been at that speed |

On the right:

| Row | Is |
| --- | --- |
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

`python tests/test_edgecancel.py` lands all 26 characters' aerials with the game's own landing, friction and edge check, right inside and right outside the reach, and on the dots themselves, and compares what the event says with what the game did. It does the same for wavelands, empty landings and Yoshi's Story's slopes. `tests/test_player_overlays.py` checks whose dots the global setting draws and where, and `tests/test_edge_cancel_gecko.py` that the Gecko code draws the same ones as the event.

To check in Dolphin:

- [ ] **The dots** are on the floor, behind your character, big enough to aim for and easy to read in both modes, and the ! and arrow stand out.
- [ ] **The global setting** in a VS match and the Lab: each human's dots, following their speed and last aerial, and none on a stage that isn't legal. Look at whether every edge at once is too much in a real match.
- [ ] **The Gecko code** on Slippi, online and in a replay.
- [ ] **Sliding off slowly by a main stage ledge.** Its floor reaches about 1 past the ledge for someone in the air, so the game can land you again right after you slide off. The event only counts the first landing, but it may cost you the frames you saved.
- [ ] **From a teeter to the ledge**, on a few stages.
- [ ] **Fountain of Dreams**: the dots and your starting place follow the platforms, and a low one gives you the main stage instead.
- [ ] **Yoshi's Story**: the dots by the ledges follow the slopes.
- [ ] **The OSDs** fit, and aren't in the way.
