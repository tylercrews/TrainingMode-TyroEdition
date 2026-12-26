# Jab Reset Training

Select **General Tech → Jab Reset Training** (the last event), or find it in All Events. You're lying down, the CPU jabs you, and you DI up to get out of the reset instead of being forced to stand up. It says how early or late you pushed. Source: [src/jabreset.c](../src/jabreset.c). The game's rules, and every matchup, are in [the jab reset notes](../notes/JAB-RESETS.md).

## What to do

1. Let go of the stick. The CPU waits until you do, so what you held into the last attempt can't get you up.
2. The CPU jabs after a random wait, about 1 to 2 seconds.
3. **Push up right after it hits you**, while you're both frozen, and hold it.

Against Fox's jab the push has to come on frame 1, 2 or 3 after the hit. Any sooner is a regular getup, and any later does nothing. If you get high enough, you're in the air when the reset ends, and you can act right away.

| D-pad | Does |
| --- | --- |
| Left / Right | Puts the CPU on your other side and starts over |
| Up / Down | Your percent, 1 at a time. Hold it to go faster |

## How you're knocked down

**Knockdown** is in the menu, and it's saved.

- **Lying Down** starts you on the floor, face up or face down, and facing toward the CPU or away. It's a random one of the ways that the CPU's jab can hit.
- **Thunders Combo** is for a CPU Fox when you're Fox or Falco. He shines you, wavedashes in and jabs before you can get up. You can DI the shine and the jab, or tech. The jab lands while you're still bouncing, so pushing up early doesn't get you a getup. It only costs you most of the lift.

## Your percent

For most characters a push gets you out at any percent, so you start at 0%. Fox, Falco and Captain Falcon can be too low for it, since they fall so fast. Then you start 5% over what it takes: 35% for Fox against Fox's jab. In the Thunders Combo the shine's 5% counts too. One push never gets Fox out of Pikachu's or Pichu's jab, so the event says that and starts you at 0%.

## What it shows

| Line | Means |
| --- | --- |
| DI'd up on time, frame 2 of 3 | You pushed up 2 frames after the hit, and 3 is the last one that works |
| DI'd up 1 frame late | You pushed 1 frame after it could work |
| DI'd up 5 frames early | You'd have had to push 5 frames later |
| Rolled 5 frames too early, or Getup attack | The same, but that's what you got |
| Didn't DI up | You never pushed up |

Under that is how it ended:

| Line | Means |
| --- | --- |
| Got out! | You were still in the air when the reset ended |
| Regular getup, before the jab hit | Up got you up, since you weren't hit yet |
| Jab reset | You were forced to stand up |
| Jab reset: a push only works from 30% | You were on time, but your percent is too low |
| Jab reset, but you picked your getup | A harder hit leaves you lying there for a few more frames, and you attacked or rolled in them |

On the right:

| Row | Is |
| --- | --- |
| Up DI | On time, or how many frames early or late |
| Window | How many frames the push works on |
| SDIs | How many times the stick moved you during the freeze |
| Rose | How high that lifted you. One push held is 9 |
| Works From | The percent that one push works from |

## Which CPUs you can pick

Many jabs go right over someone who's lying down, so the menu's CPU list only has the ones that hit your character. On the character select it can't tell. If you pick one there whose jab goes over you, the event says so, and you can change it in the menu. Zelda turns into Sheik, since Zelda's jab is three hits, and Ganondorf into Fox, since his jab does too much damage to reset.

Against Fox, that leaves out Bowser, Captain Falcon, Link, Mewtwo, Peach, Samus and Sheik.

## Checked, and not checked

`python tests/test_jabreset.py` runs the event inside the game's own reset, SDI and getup code, and compares what it says with what the game did, for pushes from 6 frames early to 9 late. In the Thunders Combo, Fox is the game's code too, doing it from the buttons the event presses.

To check in Dolphin:

- [ ] **The CPU's jab hits you** in Lying Down, from both sides, with a few different CPUs. Where they stand comes from hitboxes and hurtboxes worked out outside the game.
- [ ] **The Thunders Combo** connects on Fox and Falco, including when you DI or SDI the shine.
- [ ] **You start in the bounce** cleanly, without sliding or popping up.
- [ ] **Holding the stick into the next attempt** keeps you down until you let go.
- [ ] **Yoshi's Story and Fountain of Dreams**: you both start on level floor.
- [ ] **The text** fits, and isn't in the way.
