# Widescreen 16:9 Zoomed Out (Slippi Gecko codes)

Slippi's own **Optional: Widescreen 16:9** code with the camera zoomed out further, so you see more of the stage to the left, right, top and bottom. There are six, for how far you want it. Enable only one:

| Code | You see | Characters look |
| --- | --- | --- |
| [Widescreen 16:9 Zoomed Out (25%)](widescreen-zoomed-out-25.txt) | 25% more in every direction | 20% smaller |
| [Widescreen 16:9 Zoomed Out (35%)](widescreen-zoomed-out.txt) | 35% more in every direction | About 26% smaller |
| [Widescreen 16:9 Zoomed Out (50%)](widescreen-zoomed-out-50.txt) | 50% more in every direction | About 33% smaller |
| [Widescreen 16:9 Zoomed Out (65%)](widescreen-zoomed-out-65.txt) | 65% more in every direction | About 39% smaller |
| [Widescreen 16:9 Zoomed Out (75%)](widescreen-zoomed-out-75.txt) | 75% more in every direction | About 43% smaller |
| [Widescreen 16:9 Zoomed Out (100%)](widescreen-zoomed-out-100.txt) | 100% more in every direction (twice as much) | Half the size |

75% is my favorite right now, for seeing the blast zones better on recoveries and while edgeguarding.

To see the blast zones without zooming out that far all the time, use [Recovery Zoom](../widescreen-recovery-zoom/README.md) instead: it's 0%, 10% or 20%, whichever you pick, until someone's offstage or up high, then opens up further. [Camera View Tyro Customized Widescreen Zoom](../camera-view-tyro-customized-widescreen-zoom/README.md) shows just around the ledge, or the bottom corner on their side.

They work in any match, netplay and replays included.

They're visual only and your opponent doesn't need them. See [Are they safe online?](#are-they-safe-online)

## Install

1. In Slippi Launcher → Settings → Netplay → Manage Gecko Codes, switch off **Optional: Widescreen 16:9**. These codes replace it. (Leaving it on does no harm, since the shared part is the same.)
2. Click Add, paste all of the text file you want from the table above, its `$` title line included, and click Add again. You can add several and switch between them, but have only one on at a time: they hook the same places, so only one would run.
3. In Dolphin's Graphics settings, set Aspect Ratio to **Force 16:9**, as for Slippi's code, and leave Dolphin's own Widescreen Hack off.
4. Restart the game.
5. When a code changes, the version after its name goes up, like **v2**. To update, add the new one and remove the old one.

## Are they safe online?

They can't make the two games disagree, because they only change the camera the game draws with:

- **The game's own camera is untouched.** The game works out its camera (`80452C68`) as part of the match, then copies it into a separate drawing camera when it draws a frame. The zoom goes on that copy. Slippi doesn't draw the frames it replays in a rollback, so nothing in the match can rely on that copy and stay in sync anyway.
- **Offscreen damage doesn't change.** In the original game, being offscreen (in the magnifying glass) hurts you, so a wider view would matter. Slippi Online already replaces that check with one on the stage's camera limits, the same for both players whatever they can see. It does the same for Pokémon Stadium's screen.
- **Onett is covered too.** Onett's cars use the game's random numbers when one passes the edge of the view, so there a different view could desync. These codes give them exactly what an unmodified game would. Slippi's own Widescreen code doesn't.

Slippi ships the widescreen half and says it won't cause desyncs. The zoom is this repo's, and I couldn't find a Slippi rule for or against zooming out. It does show you a bit more than your opponent sees, as widescreen does, so ask before using it in a tournament.

## How it works

- **Widescreen:** Slippi's code by Dan Salvato, mirrorbender, Achilles1515 and UnclePunch, unchanged.
- **Zoom** ([zoom.S](zoom.S)): hooks `8002A74C`, the end of the function that fills in the drawing camera, and multiplies its FOV to match. The percent is exact at the 30° FOV most stages use. Yoshi's Story, the one legal stage that doesn't, uses 20°, so it zooms out slightly less there: 24.1% for 25%, 33.6% for 35%, 47.7% for 50%, 61.6% for 65%, 70.7% for 75%, 93% for 100%. The game's magnifying glasses and name tags use the same camera, so they follow. The pause camera zooms out too.
- **Onett** ([onett-range.S](onett-range.S)): hooks `80030828`, in the function that works out how far the camera sees to each side.

## Rebuild the text codes

With devkitPPC installed and `DEVKITPPC` set, from the repository root:

```sh
python -I scripts/build_widescreen_zoomed_out_gecko.py
```

To zoom out more or less, or add another zoom, change `CODES` in the script first. The names follow it.

## Tests

[tests/test_widescreen_zoomed_out_gecko.py](../../tests/test_widescreen_zoomed_out_gecko.py) runs each code over the game's own camera functions in a PowerPC emulator, and checks that:

- It shows its percent more than Slippi's Widescreen both across and up and down, at 16:9 (exactly at 30°, and close at every other FOV a stage uses).
- Every camera type zooms, and the zoom never builds up from frame to frame.
- Drawing writes only to the drawing cameras, and the game's own camera stays as it was.
- Onett's cars get the original game's range to the bit.
- The widescreen half still matches the installed Slippi Launcher's, and no code in Slippi or here uses its two hooks.

```sh
python tests/test_widescreen_zoomed_out_gecko.py -v
```

## Known limits

- **Not checked everywhere.** All but the 65% have been tried in the real game, but none checked on every stage, or for desyncs in a real online match.
- **Backgrounds.** The view reaches past what Slippi's Widescreen shows, so a stage's background could end before the edge of the screen when the camera is far out. The further the zoom, the likelier that is, and the more the wide angle stretches things near the edges.
