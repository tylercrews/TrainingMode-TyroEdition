# Jab Reset Training

Select **General Tech → Jab Reset Training**, or find it in All Events. You're lying down, the CPU jabs you, and you DI up to get out of the reset instead of being forced to stand up. It says which frame you pushed on. Source: [src/jabreset.c](../src/jabreset.c). The game's rules, and every matchup, are in [the jab reset notes](../notes/JAB-RESETS.md).

## What to do

1. Let go of the stick, or [hold up](#holding-up-early). The CPU waits while you hold anything else, so what you held into the last attempt can't get you up.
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

## Learning the timing

- **Jab Timer** (saved, Off by default) is a countdown over the CPU's head, for the last 45 frames before the jab hits. A white mark moves right, a frame at a time, into the green, which is every frame a push works on. So you can learn the push by itself, without having to react to the jab too.
- **Game Speed** is 1, 5/6, 2/3, 1/2 or 1/4. It's kept when you change characters, but it isn't saved.

## Holding up early

You can't buffer the whole push, but you can buffer part of it:

- **While you bounce off the floor** (26 frames), the game ignores the stick. If the jab hits you then, up can already be held.
- **Once you're lying still**, up at all is a regular getup, so there's no holding it there.
- **It's worth less.** SDI needs the stick to be new during the freeze, so holding it only gets you the ASDI: 3 up instead of 9. Fox needs 67% to get out of Fox's jab like that, and only 30% with a push.

So if you hold up from the bounce, the event keeps you in the bounce and the CPU jabs anyway. The top says **Up Buffered** while you're holding it, and so does the result. In a real match the jab has to come during the bounce, like Thunders combo's does. If you let go before the jab, it's a normal attempt again.

## What it shows

Your percent is at the top, with what the stick has to do if you're holding it. Under that are two OSDs:

| Up DI | Means |
| --- | --- |
| 1f, 2f or 3f | The frame after the hit that you pushed up on: cyan, then green, then yellow. All of them work |
| Buffered, No SDI | You were already holding up when it hit you |
| 1f Late | You pushed 1 frame after it could work. Red |
| 5f Early | You'd have had to push 5 frames later. Red |
| Rolled or Attacked, 5f Early | The same, but that's what you got |
| None | You never pushed up |

| Result | Means |
| --- | --- |
| Got Out | You were still in the air when the reset ended |
| Got Up, Before the Jab | Up got you up, since you weren't hit yet |
| Reset | You were forced to stand up |
| Reset, Works From 30% | You were on time, but your percent is too low |
| Reset, Picked Getup | A harder hit leaves you lying there for a few more frames, and you attacked or rolled in them |

On the right:

| Row | Is |
| --- | --- |
| Window | How many frames the push works on |
| SDIs | How many times the stick moved you during the freeze |
| Rose | How high that lifted you. One push held is 9 |
| Push Works | The percent that one push works from |
| Hold Works | The percent that holding up from before works from |

## Which CPUs you can pick

Many jabs go right over someone who's lying down, so the menu's CPU list only has the ones that hit your character. On the character select it can't tell. If you pick one there whose jab goes over you, the event says so, and you can change it in the menu. Zelda turns into Sheik, since Zelda's jab is three hits, and Ganondorf into Fox, since his jab does too much damage to reset.

Against Fox, that leaves out Bowser, Captain Falcon, Link, Mewtwo, Peach, Samus and Sheik.

## Checked, and not checked

`python tests/test_jabreset.py` runs the event inside the game's own reset, SDI and getup code, and compares what it says with what the game did, for pushes from 6 frames early to 9 late. In the Thunders Combo, Fox is the game's code too, doing it from the buttons the event presses.

To check in Dolphin:

- [ ] **The CPU's jab hits you** in Lying Down, from both sides, with a few different CPUs. Where they stand comes from hitboxes and hurtboxes worked out outside the game.
- [ ] **The Thunders Combo** connects on Fox and Falco, including when you DI or SDI the shine.
- [ ] **You start in the bounce** cleanly, without sliding or popping up.
- [ ] **Holding the stick into the next attempt** keeps you down until you let go, and holding up stays in the bounce until the jab hits.
- [ ] **The Jab Timer** is over the CPU's head, and its mark gets to the green as the jab hits.
- [ ] **Yoshi's Story and Fountain of Dreams**: you both start on level floor.
- [ ] **The text** fits, and isn't in the way.
