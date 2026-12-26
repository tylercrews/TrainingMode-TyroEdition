# Getting out of a jab reset

A weak hit on someone lying down bounces them and forces them to stand up, and you get a free punish. DIing up gets you out. This is how that works, when to push the stick, which jabs and percents it works on, and [the event to practice it](#the-event).

**The table is [jab-resets.xlsx](jab-resets/jab-resets.xlsx)**: every character against everyone's first jab. [jab-resets.json](jab-resets/jab-resets.json) is the same thing for an event to read.

## How it works

- **A hit under 7% on someone who's lying down is a reset.** It's a small bounce that you can't act out of, 12 frames plus the hit's freeze (hitlag). Ganondorf's jab does too much. Everyone else's first jab works. Zelda's is really three hits, on frames 11, 13 and 15, and the table only counts one, so go by it loosely.
- **If you're on the floor when it ends, you're forced to stand up.** That takes 30 frames, and you're only invincible for the first 23, so they get to hit you in the last few.
- **If you're still in the air when it ends, you're free.** You're in an ordinary fall, and can jump, shine or attack right away.

So you want to be high enough that you haven't come down yet. The stick lifts you twice:

| | Lifts you | When |
| --- | --- | --- |
| SDI | 6 | a new push of 0.7 or more, during the freeze |
| ASDI | 3 | the stick (or C-stick) being up when the freeze ends |

## When to push

Counting from the hit on frame 0, against a jab with 4 frames of freeze, like Fox's:

| You push up on | What you get |
| --- | --- |
| before the hit, lying still | a regular getup, or a getup attack with the C-stick |
| before the hit, still bouncing from the knockdown | only the ASDI, 3 up. You can't get up yet, but the push is too old to SDI |
| **frame 1, 2 or 3** | **both, 9 up** |
| frame 4 or later | nothing, since the freeze is over |

- **The window is as long as the freeze, less one**: 2 frames for a 2% jab, 3 for 3 to 5%, 4 for 6%.
- It doesn't matter which of those frames it is. They all give the same height.
- **A quarter circle gets a second SDI**: up, diagonal, up, a frame each.

## What it works on

A push up on time gets out of **686 of the 728** matchups at any percent. The other 42 are all Fox, Falco and Captain Falcon, who fall fast. The percent is before the hit:

| You're Fox, hit by | No DI | Holding up from before | Push on time | Quarter circle |
| --- | --- | --- | --- | --- |
| Fox, Falco, Sheik | 87% | 67% | **30%** | 5% |
| Marth, tipper | 94% | 43% | always | always |
| Marth, not tipper | never | 123% | **37%** | 9% |
| Jigglypuff, Kirby, Ness, Yoshi | never | never | **106%** | 73% |
| Mario, Dr. Mario, Luigi, Captain Falcon, Peach | never | never | always | always |
| Pikachu, Pichu | never | never | never | never |

| You're Falco, hit by | No DI | Holding up from before | Push on time | Quarter circle |
| --- | --- | --- | --- | --- |
| Fox, Falco, Sheik | 58% | 39% | **1%** | always |
| Marth, tipper | 44% | always | always | always |
| Jigglypuff, Kirby, Ness, Yoshi | never | 129% | **75%** | always |
| Pikachu, Pichu | never | never | **146%** | always |

- **Floaty characters often get out without trying.** Jigglypuff gets out of Fox's jab at 15% with no DI at all.
- **Mario's, Falcon's and a few others' jabs have set knockback**, so percent doesn't change them.
- **You're out a frame before Fox is.** You can act on frame 16 and he can on 17. A reset you don't get out of leaves you standing up until 46, or a few frames later if the hit's hitstun is longer than the reset (56 at 80%).

## Not every jab reaches the floor

High jabs go right over someone who's lying still. Captain Falcon's and Samus's miss most of the cast, and Zelda's, Peach's, Mewtwo's and Sheik's miss a lot of it. Bowser's and Link's reach, but only from a narrow range of distances. They do better while you're still bouncing. The last two columns of the table count how many of the four ways of lying (face up or down, facing toward or away) each jab reliably reaches.

## Thunders combo

Fox's shine, wavedash, jab reset, on Fox or Falco who doesn't tech. `python scripts/thunders_combo.py` plays it with the game's own code. Frames count from the shine:

| Frame | |
| --- | --- |
| 0 | the shine hits. Its knockback is set, so percent doesn't matter |
| 6 | Fox jump cancels it |
| 8 | you hit the floor, face up, and bounce until 34 |
| 9 to 19 | his wavedash |
| **20 to 30** | he can start the jab, which hits a frame later. Inside about 12 units at the shine, it reaches |

- **He gets there before you can get up.** The jab lands while you're still bouncing, so holding up early doesn't get you a getup. It only costs you the SDI.
- **SDIing the shine away from him makes it harder.** He has to have started within about 7.5. SDIing in doesn't help you.
- **SDIing the shine up** keeps you in the air until frame 20 (Fox) or 23 (Falco), and he can still reach you after.
- The jab hits you at 5% more than you were at. Fox needs to have been at 25% for a push to work, and Falco always gets out.

## The event

[Jab Reset Training](../docs/JAB-RESET-TRAINING.md) (T14) is built on this.

- **You start lying down, or Fox does the Thunders combo**, for a CPU Fox on Fox or Falco. The CPU jabs after a random wait.
- **Its CPU list only has jabs that reach you**, with half a unit to spare. Fox lying still is never hit by Bowser's, Captain Falcon's, Link's, Mewtwo's, Peach's, Samus's or Sheik's. Fox's and Falco's own jabs only hit him one way: face down and facing them, 10 or 11 apart.
- **Its combo jabs 22 to 26 frames after the shine.** On 27, SDIing the shine away gets Fox out of reach.
- `python scripts/jab_resets.py --event` makes its table, `src/jab_reset_hits.h`.

## How the game does it

- **The reset** is `ftCo_8009F0F0`: states 183 to 185 and 191 to 193 go to DownDamage (185 or 193) if the damage is under PlCo's `0x428`. It always launches, whatever the angle. SmashWiki says the knockback has to be under 80, but this check doesn't look at it.
- **The end** is DownDamage's animation callback. In the air it's Fall. On the floor it's DownStand, or DownWait if there's still hitstun (from 32% for Fox's jab on Fox). That DownWait only lasts the rest of the hitstun, 1 frame at 32% and 10 at 80%: you can attack or roll in it, and otherwise it stands you up like the rest.
- **The stick** is `ftCo_Damage_OnEveryHitlag` (SDI, needs under 4 frames since the push, and the hit makes any older push stale) and `ftCo_Damage_OnExitHitlag` (ASDI, on the stick from the frame before).
- **Lying still**, up is 0.2 or more within 40° of straight up. DownBound, the bounce, doesn't look at the stick for its 26 frames.
- `python scripts/jab_resets.py Fox` prints one character, `--trace FOX FALCO 40` shows one reset by frame, and `--write` makes the table. `tests/test_jab_resets.py` checks all of it.

Not checked: anything in Dolphin, second jabs, slopes and platforms, and stale moves.

Sources: [SmashWiki on locks](https://www.ssbwiki.com/Lock), and [falcolombardi.com](https://falcolombardi.com/mg.html) for the Thunders combo, which also says SDIing the jab up is the way out. The frames and percents here are measured, since neither has them.
