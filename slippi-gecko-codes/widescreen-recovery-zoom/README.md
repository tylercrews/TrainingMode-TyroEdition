# Widescreen 16:9 Recovery Zoom (Slippi Gecko code)

Slippi's own **Optional: Widescreen 16:9** code with the camera zoomed out 35%, and further while anyone's offstage, so you can see the blast zones and the whole recovery without everything being tiny the rest of the time.

[widescreen-recovery-zoom.txt](widescreen-recovery-zoom.txt): **Widescreen 16:9 Recovery Zoom (35%)**

The [Zoomed Out codes](../widescreen-zoomed-out/README.md) show the same amount more all the time. With Fox at the bottom of Battlefield, 35% cuts him off, and even 65% doesn't show the blast zone under him. This one does.

- **On the stage** it's the same as Zoomed Out (35%).
- **Offstage**, it opens up until the blast zone on that side and the one at the bottom are both in view. It starts at the ledge and gets all the way there by 40 units out, or 40 under the stage.
- **The bottom one** only counts once you're within 40 units of the ledge's height, so a high recovery doesn't zoom out for nothing.
- **At most** you see 120% more (2.2 times as much). On Fountain of Dreams the bottom blast zone is so far down that it can stay just out of view.
- **It eases** out and back in over about a second, so it never jumps, even after a KO.
- It follows whoever's furthest out, you or your opponent. Only the six legal stages have it. Anywhere else it stays at 35%.

It's visual only and your opponent doesn't need it.

## Install

1. In Slippi Launcher → Settings → Netplay → Manage Gecko Codes, switch off **Optional: Widescreen 16:9** and any **Widescreen 16:9 Zoomed Out** code. This replaces them. They hook the same places, so only one would run.
2. Click Add, paste the whole text file, its `$` title line included, and click Add again.
3. In Dolphin's Graphics settings, set Aspect Ratio to **Force 16:9**, and leave Dolphin's own Widescreen Hack off.
4. Restart the game.
5. When the code changes, the version after its name goes up, like **v2**. To update, add the new one and remove the old one.

To see the blast zones' lines, add the [blast zone overlay](../blast-zone-overlay/README.md), and the [Recovery Sweetspots](../recovery-sweetspots/README.md) codes for where to recover from.

## Is it safe online?

It can't make the two games disagree, for [the same reasons as the Zoomed Out codes](../widescreen-zoomed-out/README.md#are-they-safe-online): it only changes the copy of the camera the game draws with, and gives Onett's cars what an unmodified game would. It also reads the stage and where the fighters are, but writes nothing the match uses. The zoom's easing is in the code's own memory and only moves when a frame is drawn, which Slippi's rollback doesn't do for the frames it replays.

It shows you a bit more than your opponent sees, as widescreen does, so ask before using it in a tournament.

## How it works

- **Widescreen** is Slippi's code by Dan Salvato, mirrorbender, Achilles1515 and UnclePunch, unchanged, and [onett-range.S](../widescreen-zoomed-out/onett-range.S) is the Zoomed Out codes'.
- **The zoom** ([overlay.c](overlay.c)) hooks `8002A74C`, where theirs does. For each fighter offstage it works out the FOV that would put the two blast zones just inside the picture from where the game's camera is, and goes that far by how far out they are. Whoever needs the most decides it.

## Rebuild the text code

With devkitPPC installed and `DEVKITPPC` set, from the repository root:

```sh
python -I scripts/build_widescreen_zoomed_out_gecko.py
```

`BASE`, `MOST` and the rest are at the top of `overlay.c`.

## Tests

[tests/test_widescreen_recovery_zoom_gecko.py](../../tests/test_widescreen_recovery_zoom_gecko.py) runs it over the game's own match camera in a PowerPC emulator, with each legal stage's camera numbers and blast zones from the disc, and checks that:

- It's 35% while everyone's on the stage, and a deep recovery on either side of any legal stage shows both blast zones and whoever's down there.
- It opens more the further out you are, a little each frame, and never past its most.
- Drawing writes only to the drawing cameras and its own zoom, and Onett's cars get the original range.

```sh
python tests/test_widescreen_recovery_zoom_gecko.py -v
```

## Known limits

- **Untested in Dolphin and on Slippi.** It passes the emulator tests, but hasn't been run in the real game yet.
- **Backgrounds.** A stage's background could end before the edge of the screen when it's all the way out.
- Nana recovering on her own doesn't count, only Popo.
