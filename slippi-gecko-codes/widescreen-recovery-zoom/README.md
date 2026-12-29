# Widescreen 16:9 Recovery Zoom (Slippi Gecko codes)

Slippi's own **Optional: Widescreen 16:9** code, zoomed out further while anyone's offstage or up high, so you can see them, the blast zones and the whole recovery without everything being tiny the rest of the time.

There are three, which only differ in how much more they show while everyone's on the stage:

| Code | On the stage |
| --- | --- |
| [Recovery Zoom (0%)](widescreen-recovery-zoom-0.txt) | The same as Slippi's widescreen |
| [Recovery Zoom (10%)](widescreen-recovery-zoom-10.txt) | 10% more in every direction |
| [Recovery Zoom (20%)](widescreen-recovery-zoom.txt) | 20% more |

They work on all six tournament legal stages, each with its own blast zones: Battlefield, Final Destination, Dream Land, Yoshi's Story, Fountain of Dreams and Pokemon Stadium. Anywhere else they stay at their percent.

The [Zoomed Out codes](../widescreen-zoomed-out/README.md) show the same amount more all the time. With Fox at the bottom of Battlefield, for example, 35% cuts him off, and even 65% doesn't show the blast zone under him. These do.

- **On the stage** it stays at its percent. Jumps from the ground don't change that.
- **Offstage**, it opens up until the blast zone on that side and the one at the bottom are both in view. It starts at the ledge and gets all the way there by 40 units out, or 40 under the stage.
- **The bottom one** only counts once you're within 40 units of the ledge's height, so a high recovery doesn't zoom out for nothing.
- **Up high**, it opens up to keep whoever's there in view, from 70 units over the ledge and all the way by 100, or from lower down for anyone hit hard upward. The top blast zone comes into view over the last 90 units under it. Star KOs and respawn platforms don't count.
- **At most**, with any of them, you see 120% more (2.2 times as much), or 180% more for someone by the top. On Fountain of Dreams the bottom blast zone is so far down that it can stay just out of view.
- **It moves smoothly**, out in a little over half a second and back in over about a second and a half. It speeds up and slows down gradually, stays out through a whole recovery instead of switching back and forth, and starts coming back a second and a quarter after nobody needs it. For someone hit upward it starts right away and goes slowly, instead of rushing after them.
- It follows whoever's furthest out, you or your opponent.

[Camera View Tyro Customized Widescreen Zoom](../camera-view-tyro-customized-widescreen-zoom/README.md) shows less than this: just around the ledge, or the bottom corner on their side.

It's visual only and your opponent doesn't need it.

## Install

1. In Slippi Launcher → Settings → Netplay → Manage Gecko Codes, switch off **Optional: Widescreen 16:9** and any **Widescreen 16:9 Zoomed Out** **Camera View Tyro Customized Widescreen Zoom** or other **Recovery Zoom** code. This replaces them. They hook the same places, so only one would run.
2. Click Add, paste the whole text file, its `$` title line included, and click Add again.
3. In Dolphin's Graphics settings, set Aspect Ratio to **Force 16:9**, and leave Dolphin's own Widescreen Hack off.
4. Restart the game.
5. When the code changes, the version after its name goes up, like **v2**. To update, add the new one and remove the old one.

To see the blast zones' lines, add the [blast zone overlay](../blast-zone-overlay/README.md), and the [Recovery Sweetspots](../recovery-sweetspots/README.md) codes for where to recover from.

## Is it safe online?

It can't make the two games disagree, for [the same reasons as the Zoomed Out codes](../widescreen-zoomed-out/README.md#are-they-safe-online): it only changes the copy of the camera the game draws with, and gives Onett's cars what an unmodified game would. It also reads the stage and where the fighters are, but writes nothing the match uses. The zoom's movement is in the code's own memory and only moves when a frame is drawn, which Slippi's rollback doesn't do for the frames it replays.

It shows you a bit more than your opponent sees, as widescreen does, so ask before using it in a tournament.

## How it works

- **Widescreen** is Slippi's code by Dan Salvato, mirrorbender, Achilles1515 and UnclePunch, unchanged, and [onett-range.S](../widescreen-zoomed-out/onett-range.S) is the Zoomed Out codes'.
- **The zoom** ([overlay.c](overlay.c)) hooks `8002A74C`, where theirs does. For each fighter offstage or up high it works out the FOV that would put the blast zones by them just inside the picture from where the game's camera is, and goes that far by how far out they are. Whoever needs the most decides it.
- **It moves smoothly.** What it wants goes up and down with every double jump and dip past the ledge, so it stays as far out as it's had to go in the last 75 frames (`HOLD`), and speeds up and slows down gradually like a spring that never overshoots. For someone hit upward it works out how high the knockback takes them in the next 24 frames (`AHEAD`), so it can start at the hit and go slowly. `SHARE` is how much of that rise it makes room for, since the game's camera follows them up too.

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
- It opens more the further out you are, and never past its most. It starts and stops gradually, and goes out and in just once for a recovery with a double jump and an up-B, or for four dips past the ledge in a row, with everyone in view the whole time.
- Drawing writes only to the drawing cameras and its own zoom, and Onett's cars get the original range.

```sh
python tests/test_widescreen_recovery_zoom_gecko.py -v
```

## Known limits

- **Hits straight up hard enough to KO** can put someone past the top of the screen for about a third of a second on the way, mostly on Fountain of Dreams, whose top blast zone is the farthest from the camera. A zoom fast enough to keep up was jarring.
- **Untested in Dolphin and on Slippi.** It passes the emulator tests, but hasn't been run in the real game yet.
- **Backgrounds.** A stage's background could end before the edge of the screen when it's all the way out.
- Nana recovering on her own doesn't count, only Popo.
