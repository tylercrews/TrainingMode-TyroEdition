# Widescreen 16:9 Recovery Pan (Slippi Gecko codes)

Slippi's own **Optional: Widescreen 16:9** code, with a camera that moves toward whoever's offstage or up high and looks ahead of them, so you see more of the side they're on without the whole stage getting tiny.

There are three, which only differ in how much more they show all the time:

| Code | On the stage |
| --- | --- |
| [Recovery Pan (0%)](widescreen-recovery-pan-0.txt) | The same as Slippi's widescreen |
| [Recovery Pan (10%)](widescreen-recovery-pan-10.txt) | 10% more in every direction |
| [Recovery Pan (20%)](widescreen-recovery-pan-20.txt) | 20% more |

They work on all six tournament legal stages. Anywhere else the camera is the game's own, at that percent.

- **On the stage** it's exactly where the game's camera is. Jumps from the ground don't change that.
- **Offstage**, it moves over until you can see 60 units ahead of whoever's out there, so the blast zone on that side comes into view as they get near it. It starts at the ledge and gets all the way there by 30 units out.
- **Under the stage**, it moves down with them, and looks 35 units further down. It starts a little early for someone falling fast.
- **Up high**, it moves up to keep whoever's there in view, from 70 units over the ledge and all the way by 110, or from lower down for anyone hit hard upward. The top blast zone comes into view as they get near it. Star KOs and respawn platforms don't count.
- **It only zooms out when everyone wouldn't fit**, up to 60% more, or 120% if it takes that to have both players in view.
- **It moves as smoothly as the game's own camera**, and goes back as soon as they're back on the stage.
- It's for anyone who's out there, you or your opponent, and keeps whoever's on the stage in view.

[Recovery Zoom](../widescreen-recovery-zoom/README.md) is the other way to do this: it zooms out until the blast zones by them are in view, which shows most of the stage.

Over 12 of my matches, two on each stage, with someone off the side, the 0% ones compare like this. The game's camera is simulated from the replays, so it's close but not exact:

| | The game's camera | Recovery Zoom | Recovery Pan |
| --- | --- | --- | --- |
| Whoever's offstage is off the screen | 26% of the time | 5.5% | 1.9% |
| How much more it usually shows | none | 96% | 16% |

It's visual only and your opponent doesn't need it.

## Install

1. In Slippi Launcher → Settings → Netplay → Manage Gecko Codes, switch off **Optional: Widescreen 16:9** and any **Widescreen 16:9 Zoomed Out**, **Recovery Zoom** or other **Recovery Pan** code. This replaces them. They hook the same places, so only one would run.
2. Click Add, paste the whole text file, its `$` title line included, and click Add again.
3. In Dolphin's Graphics settings, set Aspect Ratio to **Force 16:9**, and leave Dolphin's own Widescreen Hack off.
4. Restart the game.
5. When the code changes, the version after its name goes up, like **v2**. To update, add the new one and remove the old one.

## Is it safe online?

It can't make the two games disagree, for [the same reasons as the Zoomed Out codes](../widescreen-zoomed-out/README.md#are-they-safe-online): it only changes the copy of the camera the game draws with. It also reads the stage and where the fighters are, but writes nothing the match uses. The view's movement is in the code's own memory and only moves when a frame is drawn, which Slippi's rollback doesn't do for the frames it replays. Onett's cars go by where that camera is, so on every stage but the six legal ones it's exactly where the game puts it, from the first frame.

It shows you a bit more than your opponent sees, as widescreen does, so ask before using it in a tournament.

## How it works

- **Widescreen** is Slippi's code by Dan Salvato, mirrorbender, Achilles1515 and UnclePunch, unchanged, and [onett-range.S](../widescreen-zoomed-out/onett-range.S) is the Zoomed Out codes'.
- **The camera** ([overlay.c](overlay.c)) hooks `8002A74C`, where theirs does. It takes the box around everyone, longer in front of whoever's out there, and works out how far to slide the drawn camera, without turning it, to have that box in view. How far out they are says how much of the way there it goes.
- **It moves smoothly** because the box, that amount and the result each follow like a spring that never overshoots. It stays gentle for `CALM` frames after a KO or a respawn, when a player's suddenly somewhere else.

## Rebuild the text code

With devkitPPC installed and `DEVKITPPC` set, from the repository root:

```sh
python -I scripts/build_widescreen_zoomed_out_gecko.py
```

`PAN_CODES` in the script lists the percents. How far ahead it looks (`SEE_SIDE`, `SEE_DOWN`, `SEE_UP`) and the rest are at the top of `overlay.c`.

## Tests

[tests/test_widescreen_recovery_pan_gecko.py](../../tests/test_widescreen_recovery_pan_gecko.py) runs each one over the game's own match camera in a PowerPC emulator, with each legal stage's camera numbers and blast zones from the disc, and checks that:

- With everyone on the stage, by the ledges too, it's exactly the game's camera, and it's back there within a second of a recovery.
- Whoever's off the side is in view with the player on the stage, and so is their side's blast zone once they're near it, but never the other side's.
- Whoever's by the top blast zone is in view, and so is it.
- It moves gradually through a recovery, dips past the ledge over and over, launches and KOs.
- Drawing writes only to the drawing cameras and its own memory, and any other stage gets the game's own camera at once.

```sh
python tests/test_widescreen_recovery_pan_gecko.py -v
```

## Known limits

- **Untested in Dolphin and on Slippi.** It passes the emulator tests, but hasn't been run in the real game yet.
- **Hits straight up** from a close camera can put someone's head past the top of the screen for up to a sixth of a second. Keeping up with that would jolt the camera.
- **Fountain of Dreams'** top blast zone is far enough up that it can stay just out of view.
- **Backgrounds.** A stage's background could end before the edge of the screen when it's moved over a lot.
- Nana recovering on her own doesn't count, only Popo.
