# Widescreen 16:9 Recovery Zoom (Slippi Gecko codes)

Slippi's own **Optional: Widescreen 16:9** code, with a camera that moves over toward whoever's offstage or up high, so you can see them and the blast zone on their side. It only zooms out as far as it takes to fit everyone too, so you never see the whole stage just to see one side.

There are three, which only differ in how much more they show while everyone's on the stage:

| Code | On the stage |
| --- | --- |
| [Recovery Zoom (0%)](widescreen-recovery-zoom-0.txt) | The same as Slippi's widescreen |
| [Recovery Zoom (10%)](widescreen-recovery-zoom-10.txt) | 10% more in every direction |
| [Recovery Zoom (20%)](widescreen-recovery-zoom.txt) | 20% more |

They work on all six tournament legal stages, each with its own blast zones: Battlefield, Final Destination, Dream Land, Yoshi's Story, Fountain of Dreams and Pokemon Stadium. Anywhere else they stay at their percent.

The [Zoomed Out codes](../widescreen-zoomed-out/README.md) show the same amount more all the time. With Fox at the bottom of Battlefield, for example, 35% cuts him off, and even 65% doesn't show the blast zone under him. These do.

- **On the stage** it stays at its percent. Jumps from the ground don't change that.
- **Offstage**, it moves over until the blast zone on that side is in view, and down until the bottom one is. It starts at the ledge and gets all the way there by 40 units out, or 40 under the stage. The blast zone on the other side stays out of view.
- **The bottom one** only counts once you're within 40 units of the ledge's height, so a high recovery doesn't move it down for nothing.
- **Up high**, it moves up to keep whoever's there in view, from 70 units over the ledge and all the way by 100, or from lower down for anyone hit hard upward. The top blast zone comes into view over the last 90 units under it. Star KOs and respawn platforms don't count.
- **It zooms out only to fit everyone** and those blast zones in one picture, with the 0% code usually not at all or up to 40% more, where it used to be 50% to 170%. Right by the top of Final Destination takes about 60%, and Fountain of Dreams up to about 75%, since its blast zones are the farthest away. With players on opposite sides or right by the top it can be more, up to 120%, and players come before blast zones.
- **It moves smoothly**, over in a little over half a second and back over about a second and a half. It speeds up and slows down gradually, stays there through a whole recovery instead of switching back and forth, and starts coming back a second and a quarter after nobody needs it. For someone hit upward it starts right away and goes slowly, instead of rushing after them.
- It's for anyone who's out there, you or your opponent, and keeps whoever's still on the stage in view.

It's visual only and your opponent doesn't need it.

## Install

1. In Slippi Launcher → Settings → Netplay → Manage Gecko Codes, switch off **Optional: Widescreen 16:9** and any **Widescreen 16:9 Zoomed Out** or other **Recovery Zoom** code. This replaces them. They hook the same places, so only one would run.
2. Click Add, paste the whole text file, its `$` title line included, and click Add again.
3. In Dolphin's Graphics settings, set Aspect Ratio to **Force 16:9**, and leave Dolphin's own Widescreen Hack off.
4. Restart the game.
5. When the code changes, the version after its name goes up, like **v2**. To update, add the new one and remove the old one.

To see the blast zones' lines, add the [blast zone overlay](../blast-zone-overlay/README.md), and the [Recovery Sweetspots](../recovery-sweetspots/README.md) codes for where to recover from.

## Is it safe online?

It can't make the two games disagree, for [the same reasons as the Zoomed Out codes](../widescreen-zoomed-out/README.md#are-they-safe-online): it only changes the copy of the camera the game draws with, and gives Onett's cars what an unmodified game would. It also reads the stage and where the fighters are, but writes nothing the match uses. The view's movement is in the code's own memory and only moves when a frame is drawn, which Slippi's rollback doesn't do for the frames it replays. On any other stage, Onett included, the camera is exactly where the game puts it from the first frame.

It shows you a bit more than your opponent sees, as widescreen does, so ask before using it in a tournament.

## How it works

- **Widescreen** is Slippi's code by Dan Salvato, mirrorbender, Achilles1515 and UnclePunch, unchanged, and [onett-range.S](../widescreen-zoomed-out/onett-range.S) is the Zoomed Out codes'.
- **The zoom** ([overlay.c](overlay.c)) hooks `8002A74C`, where theirs does. It takes the box around everyone and the blast zones by whoever's offstage or up high, by how far out they are. It works out the least zoom that box fits in, then slides the drawn camera sideways and up or down, without turning it, no further than it takes to have the box in view. It first zoomed out around the game's own middle, which had to show the whole stage to reach one blast zone.
- **It moves smoothly.** What it wants goes up and down with every double jump and dip past the ledge, so it stays where it's had to go in the last 75 frames (`BUCKET` times `BUCKETS`), and speeds up and slows down gradually like a spring that never overshoots. For someone hit upward it works out how high the knockback takes them in the next 24 frames (`AHEAD`), so it can start at the hit and go slowly. `SHARE` is how much of that rise it makes room for, since the game's camera follows them up too.

## Rebuild the text code

With devkitPPC installed and `DEVKITPPC` set, from the repository root:

```sh
python -I scripts/build_widescreen_zoomed_out_gecko.py
```

`RECOVERY_CODES` in the script lists the percents. `MOST` and the rest are at the top of `overlay.c`.

## Tests

[tests/test_widescreen_recovery_zoom_gecko.py](../../tests/test_widescreen_recovery_zoom_gecko.py) runs each one over the game's own match camera in a PowerPC emulator, with each legal stage's camera numbers and blast zones from the disc, and checks that:

- It's at its percent while everyone's on the stage or jumping from it, and a deep recovery on either side of any legal stage shows both blast zones and whoever's down there.
- Whoever's by the top blast zone of any legal stage is in view, and so is it, or just about, even when they're hit straight up fast enough to KO. Hit up less than that, they stay in view the whole way with a slower zoom. Star KOs and respawns don't zoom out.
- It shows only the side whoever's out there is on, with much less zoom than before: the blast zone on the other side stays out of view, and so does the bottom one for someone up at the top.
- It shows more of that side the further out you are, and never zooms past its most. It moves gradually, and zooms out and in at most once for a recovery with a double jump and an up-B, or for four dips past the ledge in a row, with everyone in view the whole time.
- Drawing writes only to the drawing cameras and its own memory, and Onett's cars get the original range, even right after a match where the view had moved.

```sh
python tests/test_widescreen_recovery_zoom_gecko.py -v
```

## Known limits

- **Hits straight up hard enough to KO** can put someone past the top of the screen for about a third of a second on the way, mostly on Fountain of Dreams, whose top blast zone is the farthest from the camera. A zoom fast enough to keep up was jarring.
- **Untested in Dolphin and on Slippi.** It passes the emulator tests, but hasn't been run in the real game yet.
- **Backgrounds.** A stage's background could end before the edge of the screen when it's moved over or zoomed out a lot.
- Nana recovering on her own doesn't count, only Popo.
