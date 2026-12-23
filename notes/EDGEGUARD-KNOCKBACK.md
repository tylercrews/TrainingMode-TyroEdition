# Edgeguard Knockback Height and Distance

**Status (November 3, 2026, T9):** implemented in [src/edgeguard.c](../src/edgeguard.c) (`ChooseLaunch`, `SolveLaunch`, `LaunchClearsStage`, `LoadKnockback`) and [src/edgeguard.h](../src/edgeguard.h) (the two tables). [tests/test_edgeguard.py](../tests/test_edgeguard.py) runs the production code for all 13 CPUs on every spot and replays each launch frame by frame, but **it hasn't been watched in Dolphin yet**.

## The settings

Hit Strength said how hard the CPU was hit, so you had to learn where each choice ended up, and the answer changed with the CPU. These two rows say where it ends up. Both name the spot where the CPU can act again when hitstun ends: its feet relative to the ledge.

| Knockback Height | Feet relative to the ledge |
| --- | --- |
| Very High | 51 to 61 above |
| High | 23 to 33 above |
| Level | 5 below to 5 above |
| Low | 23 to 33 below |
| Very Low | 51 to 61 below |

| Knockback Distance | Out from the ledge |
| --- | --- |
| Close | 20 to 30 |
| Near | 40 to 50 |
| Medium | 60 to 70 |
| Far | 80 to 90 |
| Fox Shine (T14) | 40 to 67, by weight: see [below](#fox-shine) |

The first four make 20 spots from two short rows. **Random** on either row picks one of that row's choices each reset (never Custom, Sweetspot or Fox Shine), so one axis can stay fixed while the other varies, without choosing specific combinations. Each attempt also lands somewhere random inside the spot's ranges.

**Custom** is on Knockback Height. It uses the Customize Knockback submenu (the old Customize Hit Strength: knockback, angle and percent ranges) and greys out Knockback Distance, which it doesn't use. Changing a custom value selects Custom, as before.

**Sweetspot** (T14) is on Knockback Height too: see [below](#sweetspot).

The default, Low and Near, is the spot closest to the old default, Normal. The CPU's percent is 50-80 on every spot, Normal's range.

## How a spot becomes a launch

A fixed table can't do this. Over 45 frames of hitstun, Fox falls about 65 farther than Jigglypuff (gravity 0.23 and top speed 2.8 against 0.064 and 1.3), so the same knockback ends in very different places. Side-B Sweetspot gets away with one table because it only launches Fox and Falco.

So `SolveLaunch` works it out for the CPU, stage and launch spot at each reset. From [`Fighter_procUpdate`](https://github.com/doldecomp/melee/blob/master/src/melee/ft/fighter.c), with the CPU launched straight from a standstill:

- Hitstun lasts `floor(0.4 * knockback)` frames.
- Knockback speed starts at `0.03 * knockback` and drops 0.051 a frame along its angle, so after N frames it has carried the CPU `N * 0.03 * knockback - 0.051 * N * (N + 1) / 2`.
- The CPU's own fall adds on top, by its gravity up to its top speed, with no air drift in hitstun.

For each length of hitstun, the fall says where the knockback must carry the CPU, which gives one distance, one angle and one knockback. The right length is the first one that knockback doesn't outlast. Hitstun is a whole number of frames, so the CPU can end up to 1.8 from the exact spot, well inside the spot's own ±5.

The numbers come from the game (`force_applied_to_kb_mag_multiplier`, `x154`, `kb_frameDecay`, `attr.gravity`, `attr.terminal_velocity`). Launches start at y = 0, so the spot is measured from the ledge's real height: Yoshi's Story and Fountain of Dreams end in the same place as everywhere else.

**The CPU's DI does nothing here.** The game applies DI in `ftCo_Damage_OnExitHitlag`, a `post_hitlag_cb` that only real hits set (`ftCo_Damage.c`). `Reset_CPU` writes `kb_vel` directly and changing state clears the callback, so the launch angle is exactly what's written. `DIIn` still runs in hitlag and has no effect on this launch. A real hit from the player later is DI'd as usual.

## Launching off the ledge

The CPU normally launches from 15 inland, or from the player's spot on At Ledge (5 inland). Some spots can't be reached from there. The CPU would have to go nearly flat or downward, which would hit the stage, and landing in hitstun is a knockdown.

`LaunchClearsStage` replays the part of the launch over the stage. If the feet get within 1 of the ground, the launch starts 2 off the ledge instead, where a flat or downward angle is safe. The angle can go as low as -63 degrees on the floatiest CPUs at Very Low, Close.

Which spots need it (from 15 inland, with C, N, M and F for the distances):

| CPU | Launches off the ledge on |
| --- | --- |
| Fox, Falco | Very Low C N |
| Captain Falcon | Low C, Very Low C N M |
| Marth, Yoshi | Low C N M, Very Low all |
| Sheik | Low C N, Very Low all |
| Zelda, Peach, Luigi, Dr. Mario, Ice Climbers, Samus | Low all, Very Low all |
| Jigglypuff | Level C, Low all, Very Low all |

Floaty CPUs need it most because they barely fall during hitstun, so the only way to end low is to be sent there. It reads as a spike off the ledge, away from the player's bair. The launch is already hand-placed, so nothing depends on the bair reaching the CPU.

## Fox Shine

A Knockback Distance (T14) that knocks the CPU off the edge the way Fox's shine does, instead of to a spot, so you can practice punishing exactly that. It has its own height, so Knockback Height is greyed out while it's on. Custom still wins if that's what Knockback Height was on.

- **The knockback** is the game's own function (`Fighter_KnockbackCalculate`) with the shine's hitbox from `PlFx.dat`: straight out (angle 0), with a set knockback of 80. A set knockback goes by weight and not percent, so each CPU is sent the same way every time.
- **The start** is 2 off the ledge, level with the stage, as if the shine hit it right at the edge.
- **Tumble:** it only tumbles at 85 weight and under. Everyone from Marth up goes into regular hitstun instead (`LaunchState`), so they can do anything as soon as it's over, air dodge included, without tapping out of tumble first. That's the same as in a match, and it's why those are the characters you can waveshine.
- **Where it picks up:** in the waveland out of the shine, since that's the edgeguard to practice. You start on the ground in the air dodge's landing, with its whole 10 frames of lag to go, sliding at the ledge and facing it. The CPU's already been flying for 6 frames (`SHINE_WAVELAND_FRAMES`), the fastest Fox can do it: the shine can jump on its 4th frame, his jumpsquat is 3, and the air dodge lands on the frame it starts. That puts the CPU 14 to 18 out and 1 to 5 under when the attempt starts, with 22 to 30 frames of hitstun left (`FlyKnockback`).
- **The slide** starts at your Player Position, as fast as an air dodge can land unless that would slide you off. Then it's as fast as a steeper one, so you stop 2 from the edge at the latest (`WavelandSpeed`). From Close that's most of the way there.
- **Which player:** everyone starts in the waveland, with their own friction, but the timing's always Fox's.

| CPU | Hitstun | Where it ends: out, and under the ledge |
| --- | --- | --- |
| Donkey Kong, Bowser | 28 | 40, 35 to 36 |
| Captain Falcon, Ganondorf, Link | 29 | 43 to 44, 42 to 50 |
| Yoshi, Samus | 29 | 43, 26 to 37 |
| Mario, Dr. Mario, Luigi, Ness | 30 | 45 to 48, 29 to 37 |
| Sheik, Marth, Zelda, Peach, Ice Climbers | 31 | 49 to 50, 31 to 48 |
| Fox, Falco | 32 to 33 | 54 to 56, 72 to 74 |
| Roy, Young Link, Mewtwo, Pikachu | 32 | 51 to 54, 35 to 48 |
| Kirby | 34 | 58, 36 |
| Mr. Game & Watch, Jigglypuff | 35 | 64, 30 to 45 |
| Pichu | 36 | 67, 53 |

Flown in the game's own code with the default rows, everyone but Falco makes it back every time. Falco's Firebird doesn't reach from there, so he only makes it with Double Jump On, and then he always does.

**Seeing the hitstun:** Knockback Trajectory has a row under Customize Knockback now. It's the global one, so it's the same setting as on the Global Overlays & Gameplay page.

## Sweetspot

Hitstun ends with the CPU on one of its own recovery marks, the lowest spot one of its checked recoveries still makes the ledge from, and it goes on its first free frame. So it's always the same few windows, and you don't wait for it to fall to them. The code is [src/edgeguard_sweetspot.h](../src/edgeguard_sweetspot.h).

- **The spot.** `Sweet_Choose` picks a checked move and a distance from Knockback Distance's range, then goes up from 78 under the ledge in steps of 3 (6 for Pikachu and Pichu, who take the longest to work out). At each height it works out the launch (`SolveLaunch`), and from that how fast the CPU will be falling and what's left of the knockback as hitstun ends. The first height the move works from is the one, by the same checks the CPU recovers with (`recovery.c`). It has to work a frame later and 3 farther out too, so it isn't a spot that only works on paper.
- **Knockback Distance** still counts. It looks anywhere in the range first, then at the range's near end, since some only make it from there (Sheik at Far, up to about 86 out). If nothing makes it from there either, it tries the other distances, nearer ones first. Luigi's up-B goes straight up, and a Belay and most double jumps don't go far, so those have their own.
- **What it goes with.** Fox and Falco: an up-B row (Low, Mid or High) or a side-B row. Sheik, Zelda, Mewtwo, Falcon, Ganondorf, Peach, Samus, Kirby and Ness (with either PK Thunder row): the up-B, and Falcon's Raptor Boost or Ganondorf's Gerudo Dragon with its row on. Marth, Roy, Mario, Dr. Mario, Luigi, Pikachu, Pichu, Mr. Game & Watch, Donkey Kong, Link, Young Link and Bowser: the up-B, always, since it's what they have left. The Ice Climbers: Belay, from 75 or so under with Nana or close without her. Everyone else, and anyone with none of those checked: the double jump. No air dodges, since you can't air dodge out of tumble.
- **After that** it's the CPU's own code, like any other attempt. A hit before it goes calls it off, and it recovers as usual.

| CPU | Close: feet under the ledge | The farthest it goes from |
| --- | --- | --- |
| Fox | 58 to 75 | 88 out, 28 to 44 under |
| Falco | 51 to 62 | 69 out, 10 to 24 under |
| Sheik | 47 to 71 | 84 out, 28 to 31 over |
| Captain Falcon | 43 to 45 | 69 out, 30 to 33 under |
| His Raptor Boost | 28 to 29 over, from 54 to 59 out | the same |
| Ganondorf | 49 to 52 | 69 out, 17 to 29 under |
| His Gerudo Dragon | 39 to 41 over, from 49 to 53 out | the same |
| Marth | 52 to 55 | 42 out, 20 under |
| Roy | 34 to 54 | 49 out, 24 under |
| Yoshi (double jump) | 59 to 63 | 62 out |
| Peach | 27 to 31 | 48 out, 15 to 25 under |
| Luigi | 43 to 48, from 5 to 8 out | the same |
| Dr. Mario | 36 to 46 | 30 out |
| Mario | 33 to 40 | 29 out |
| Mr. Game & Watch | 57 to 74 | 49 out, 13 to 33 under |
| Zelda | 52 to 68 | 89 out, 21 to 25 under |
| Mewtwo | 58 to 62 | 89 out, 1 to 4 under |
| Donkey Kong | 32 | 88 out, 13 to 16 under |
| Link | 51 to 52 | 50 out, 12 to 15 under |
| Young Link | 51 to 52 | 68 out, level |
| Bowser | 34 to 38 | 67 out, 32 over |
| Kirby | 45 to 47, from 9 to 17 out | the same |
| Ness | 54 to 60 | 86 out, level to 3 over |
| Ice Climbers, with Nana | 75 to 77, from 20 to 29 out | the same |
| Ice Climbers, no Nana | 21 to 25, from 3 to 10 out | the same |
| Jigglypuff (double jump) | 26 to 30 | 25 out |
| Samus | 34 to 44 | 47 out, 7 under |
| Pikachu | 48 to 61 | 89 out, 18 to 37 under |
| Pichu | 35 to 51 | 89 out, 13 to 30 under |

With the default rows, on the six legal stages at both ledges, it found a spot in all 4,992 attempts flown in the game's own code, went within a frame, and made it back in 4,990. Pikachu and Pichu were flown again once Pichu was in, and made it in all 768, and so did Ganondorf in all 192. Marth and Roy were flown again once Roy was in, and Dr. Mario and Mario once Mario was, and each pair made it in all 768. Mr. Game & Watch, Zelda, Mewtwo, Donkey Kong, Link, Young Link, Bowser, Kirby, Ness and Sheik (flown again) each made it in all 384. Working out the spot takes the reset's frame up to about 3.5 million instructions (Sheik), and usually under 1.5 million. The most is 6.2 million, for Pichu with only Up B Under the Ledge on.

## Saves

No version bump. Sweetspot is the height field's last value (7), and Fox Shine is the distance field's 6. Knockback Height took over Hit Strength's field (word 60 bits 0-2), and Knockback Distance uses word 68's spare bits 29-31, stored plus 1. Those bits are 0 in every older record, so 0 means the height field still holds Hit Strength, and `LoadKnockback` converts it. The first save writes both new values.

| Old Hit Strength | Height, Distance | Why |
| --- | --- | --- |
| Weak | Low, Close | ended 9 to 40 out, 28 to 41 under (Fox) |
| Normal | Low, Near | 28 to 64 out, 21 to 40 under |
| Hard | High, Medium | 37 to 118 out, 7 under to 87 over |
| Shallow | Very Low, Far | 57 to 109 out, 44 to 89 under |
| Custom | Custom | the custom values never moved |

## Testing in Dolphin

- [ ] Each Height with Fox and with Jigglypuff at Near: does the CPU act at about the same height on both?
- [ ] Each Distance at Level: Close should be just off the ledge, Far around the end of a full Fox side-B.
- [ ] Very Low on Jigglypuff, Samus and Peach: the launch off the ledge shouldn't catch the wall under the ledge. Try stages with different undersides (Dream Land, Yoshi's Story, Pokemon Stadium).
- [ ] Yoshi's Story and Fountain of Dreams: Level still ends at the ledge.
- [ ] Player Position At Ledge: launches start at your spot and still end on the chosen spot.
- [ ] Random on one row only: the other axis stays put.
- [ ] Custom greys out Distance, editing a custom value selects Custom, and leaving Custom restores Distance.
- [ ] Old saves: each old Hit Strength comes back as the table says, then stays on what you pick.
