# Camera View Tyro Customized Widescreen Zoom (Slippi Gecko codes)

Slippi's own **Optional: Widescreen 16:9** code, with a camera that opens up for recoveries: around the ledge while someone's on it, out to the bottom corner when they're further off, and to the top when someone's knocked up high. The rest of the time it's the game's own camera.

There are three, which only differ in how much more they show all the time:

| Code | On the stage |
| --- | --- |
| [Camera View Tyro Customized Widescreen Zoom (0%)](camera-view-tyro-customized-widescreen-zoom-0.txt) | The same as Slippi's widescreen |
| [Camera View Tyro Customized Widescreen Zoom (10%)](camera-view-tyro-customized-widescreen-zoom-10.txt) | 10% more in every direction |
| [Camera View Tyro Customized Widescreen Zoom (20%)](camera-view-tyro-customized-widescreen-zoom-20.txt) | 20% more |

They work on all six tournament legal stages. Anywhere else the camera is the game's own, at that percent.

- **On the ledge**, or just off it, the stage stays level. Its floor is held about as high on the screen as it was before anyone left the stage, and the view zooms out around it, so what opens up is mostly the space over the stage. That way you don't lose track of whoever's on the stage when someone goes to the ledge and gets back up. To the side you see a little past where that character can double jump back to the ledge from, which is where [Recovery Sweetspots](../recovery-sweetspots/README.md) draws the line. It holds still while they hold the ledge.
- **A close fight by the ledge** isn't backed away from. When the camera's zoomed in on the two of you and someone ends up on the ledge, it only zooms out a bit at first. If someone's still off after three quarters of a second it eases out the rest of the way over the next two seconds, and it goes sooner when someone's hit off hard or gets further from the ledge.
- **The stage over the ledge** is in view too once it's opened up, past the top platform, or as high as Battlefield's on Stadium and Final Destination.
- **Further off the stage**, or deep under the ledge, it opens up until the bottom corner of the blast zone on their side is in view, and no further. Only that moves the floor up the screen. Someone who's off the side but high up doesn't open up the bottom.
- **Up high**, it follows them up from 70 units over the ledge, or from lower down for anyone hit hard upward, and opens up to the top blast zone once they're near it. The bottom of the view stays by the bottom of the stage. Star KOs and respawn platforms don't count.
- **It faces the stage straight on** for all of those, and backs up instead of widening the lens. Offstage, the game's own camera comes in close and turns up to 20° to the side, which twists the picture and puts the blast zone at a slant.
- **On the stage** it's exactly the game's camera, which zooms out as the players get farther apart. Jumps from the ground don't change that.
- Everyone stays in view, you or your opponent, and it zooms around where the game's camera already is, so it only moves over when it has to.

Over 12 of my matches, two on each stage, it slides around a bit less than the game's own camera does (6.6 units a second to 7.8), and someone who's offstage is off the screen 1% of the time instead of 26%. Over 12 newer ones, the floor is 10% of the screen's height higher while someone's on the ledge than once they're back on the stage. It was 38% in v1. In 75 close fights that went to the ledge and no further, it usually zooms out about 1.5x and rarely over 2.1x. In v2 that was 2x and 3.1x.

It's visual only and your opponent doesn't need it.

## Install

1. In Slippi Launcher → Settings → Netplay → Manage Gecko Codes, switch off **Optional: Widescreen 16:9** and any **Widescreen 16:9 Zoomed Out**, **Recovery Zoom**, **Recovery Pan**, **Tyro Custom Zoom** (this one's old name) or other **Camera View Tyro Customized Widescreen Zoom** code. This replaces them. They hook the same places, so only one would run.
2. Click Add, paste the whole text file, its `$` title line included, and click Add again.
3. In Dolphin's Graphics settings, set Aspect Ratio to **Force 16:9**, and leave Dolphin's own Widescreen Hack off.
4. Restart the game.
5. When the code changes, the version after its name goes up, like **v2**. To update, add the new one and remove the old one.

To see it in a replay, switch on **Optional: Widescreen 16:9** in the playback Dolphin's own Gecko codes too. The replay has this code in it, but playback starts it after the match's camera is made, so the picture's stretched without that.

## Is it safe online?

It can't make the two games disagree, for [the same reasons as the Zoomed Out codes](../widescreen-zoomed-out/README.md#are-they-safe-online): it only changes the copy of the camera the game draws with. It also reads the stage and where the fighters are, but writes nothing the match uses. The view's movement is in the code's own memory and only moves when a frame is drawn, which Slippi's rollback doesn't do for the frames it replays. Onett's cars go by where that camera is, so on every stage but the six legal ones it's exactly where the game puts it, from the first frame.

It shows you a bit more than your opponent sees, as widescreen does, so ask before using it in a tournament.

## How it works

- **Widescreen** is Slippi's code by Dan Salvato, mirrorbender, Achilles1515 and UnclePunch, unchanged, and [onett-range.S](../widescreen-zoomed-out/onett-range.S) is the Zoomed Out codes'.
- **The camera** ([overlay.c](overlay.c)) hooks `8002A74C`, where theirs does. It makes a box of what has to be in view, for whoever's on the ledge, offstage or up high, with everyone in it, and works out the least it has to back up to fit it, through the game's own lens, and the least it has to move over. It looks straight ahead and slightly down (`TILT`), whichever way the game's camera is turned. Both go from the game's own camera to that and back like springs that never overshoot.
- **Fountain of Dreams** draws its reflection through the same camera first, so that draw doesn't move anything.

## Rebuild the text code

With devkitPPC installed and `DEVKITPPC` set, from the repository root:

```sh
python -I scripts/build_widescreen_zoomed_out_gecko.py
```

`CUSTOM_CODES` in the script lists the percents. How much it shows around the ledge (`LEDGE_VIEW`), how much at first (`CLOSE_GROW`, `CLOSE_VIEW`) and when it opens up from that (`OPEN_WAIT`, `OPEN_TIME`, `OPEN_FROM`, `OPEN_FULL`, `OPEN_HIT`, `OPEN_AHEAD`), how high on the screen the floor stays (`FLOOR_LOW`, `FLOOR_HIGH`, and `FLOOR_FAR` for further off), how far off or down the corner starts to show (`FAR_FROM`, `FAR_FULL`, `DEEP_FROM`, `DEEP_FULL`), where the bottom stays for someone up high (`UNDER_STAGE`) and how fast it goes (`PULL`, `PULL_OUT`, `PULL_IN`) are at the top of `overlay.c`.

## Tests

[tests/test_camera_view_tyro_customized_widescreen_zoom_gecko.py](../../tests/test_camera_view_tyro_customized_widescreen_zoom_gecko.py) runs each one over the game's own match camera in a PowerPC emulator, with each legal stage's camera numbers and blast zones from the disc, and checks that:

- With everyone on the stage, it's exactly the game's camera.
- For anyone on the ledge or offstage, the stage shows from its floor to its top platform, and the camera faces it straight on, with a lens no wider than on the stage.
- On either ledge, whoever's holding it is over the percents, for characters from the lowest double jump line to the highest, and the view holds still.
- The floor stays level on the screen from the stage to the ledge and back, and never moves quickly.
- A quick trip to the ledge from a close fight stays close, and staying there opens up the whole view, gradually.
- Further off, the bottom corner on their side is in view and hardly anything past it, and up high the top is, with the stage over the percents.
- Everyone's in view, and it moves gradually through a recovery, dips past the ledge over and over, launches and KOs.
- Drawing writes only to the drawing cameras and its own memory, and any other stage gets the game's own camera at once.

```sh
python tests/test_camera_view_tyro_customized_widescreen_zoom_gecko.py -v
```

I also played it over replays of my matches in Slippi's playback Dolphin, on all six stages.

## Known limits

- **v3 hasn't been played live yet**, only in playback. v2 has.
- **Around the ledge** the percents can cover the double jump line, since the floor stays low on the screen.
- **Hits straight up**, as hard as they get and from a close camera, can put someone's head past the top of the screen for up to a quarter of a second. Keeping up with that would jolt the camera.
- **Dream Land's background** ends before the blast zones do, so there's some black past it when someone's up at the top or all the way out to the side.
- **Yoshi's Story** is small enough that the top and one side can show the other side's blast zone too.
- Nana recovering on her own doesn't count, only Popo.
