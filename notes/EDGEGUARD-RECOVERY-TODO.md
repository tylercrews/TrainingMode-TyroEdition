# Edgeguard Training: using the recovery research (T14)

The working list for improving Edgeguard Training with what [Recovery Punish Timing](RECOVERY-PUNISH-TODO.md) (when each recovery can be hit) and [Recovery Sweetspots](RECOVERY-SWEETSPOT-TODO.md) (where each one makes it from) worked out. The CPUs' recoveries were built in T6 to T9 on estimates. Now every move can be flown with the game's own code, so their numbers can be checked.

**Nothing here is built yet.** The numbers are from the simulators, not from Dolphin. Distances are the CPU's feet from the ledge, out from the stage and under or over it.

The recoveries are shared ([src/recovery.c](../src/recovery.c)), so sections 1, 2 and 5 also improve the Training Lab's recovering CPUs and Passing Practice's teammate.

## Working through it

1. One piece at a time, in order. Section 1 comes first, since it shows whether each later piece helped.
2. Build it with tests, and compare how often the CPU makes it back before and after.
3. Once every suite passes: build, copy to Dolphin, tick it here, update the docs and changelog, commit, merge into the T-branch and push.
4. Add what needs a look in game to [To check in Dolphin](#to-check-in-dolphin).
5. If a piece needs the user's decision, use the choice under [To decide](#to-decide).

## 1. Test every CPU with the game's own moves

- [ ] **Fly the moves with `scripts/move_sim.py`** in [tests/recovery_sim.py](../tests/recovery_sim.py), which plays the CPUs' real recovery code. Its moves are copied out by hand, and only for Fox, Falco and Luigi, so it had Luigi's Green Missile wrong and has never tried the other 9 CPUs.
- [ ] **Test both ledges.** The tests only use the right one, and Fox does worse there (below).
- [ ] **Match the game's `sqrtf`.** It hands a negative number straight back. The test's gives 0, which hides how bad that same bug is.

## 2. What the CPUs get wrong

- [ ] **Fox, Falco and Sheik aim wrong at the right ledge.** From too far out, the high target's math goes negative, but only on the right, so they up-B down instead of up. It's a missing `fabs`, in `Think_Spacies` (Firefox / Firebird Mid and High) and `Think_Sheik` (Vanish High, which is on by default). Fox with Firefox Mid alone, from Low and Far, dies 33 of 80 times on the right and 6 of 80 on the left.
- [ ] **Firefox and Firebird Low, Mid and High start too late.** They count on 80 for Fox and 70 for Falco. The moves go 81.5 and 60.1, and both fall while they charge. To Ledge already works all that out, so use its math for these too. With Double Jump on:

    | | Low (the default) died | To Ledge died |
    | --- | --- | --- |
    | Fox, from Very High and Medium | 31 of 80 | 0 of 80 |
    | Falco, from High and Medium | 21 of 80 | 0 of 80 |

- [ ] **Luigi's Green Missile** isn't what he thinks it is. With only Green Missile on, 92 of the 140 attempts that used it died once the real one was in the model. With his default options it was 8 of 84.

    | | He counts on | Really |
    | --- | --- | --- |
    | How far, uncharged | 65 | 61 smashed, 46 tilted |
    | How far he drops by the end | about 30 | 54 to 57 |
    | While charging | hovers | keeps falling: charged to frame 40, he ends 75 lower |

    So he should start it higher, barely charge it, and flick the stick for the smashed one, since he's usually already holding toward the stage.
- [ ] **Popo's side-B alone starts too low.** He ends 9 lower than he started, so he only grabs from about 9 under or higher. Unless he's far out, he waits until 11 under, and is forced into it at 16. With Nana it's fine: he rises 80 or more.
- [ ] **Yoshi's last-chance air dodge comes too late.** It's forced at 25 under, but at the angle he picks there it only makes it from about 22 to 25 under. Start it by 20.
- [ ] **Trim two up-Bs** to what they get in the air: Peach's Parasol is allowed from 55 under and makes it from 49.5, and Dr. Mario's from 58 and makes it from 55.
- [ ] **The Recovery Punish Timing row's text** still says it's Fox's up-B charge and that it's greyed out with no Fox. It's every recovery, and it's never greyed out.

## 3. Show every recovery, not just the up-B

- [ ] **Player and CPU Up-B Overlay become Player and CPU Recovery Sweetspots**, with every mark for that character: side-B, double jump, air dodge, grapple and down-B too. Yours in each move's color, the CPU's all in orange. They keep their saved bits, and stop being greyed out for the Ice Climbers, Yoshi, Jigglypuff, Donkey Kong, Bowser, the Links and Ness.

## 4. Practice hitting the windows

- [ ] **Sweetspot**, a new Knockback Height: hitstun ends with the CPU right on one of its own recovery marks, so it recovers right away and you get the same green and magenta windows over and over. It fits in the setting's last free value, so it needs no new memory.
- [ ] **What you hit them out of**: after a hit, a line with the move, the frame and whether it was open, like "Firefox, frame 36: open". A trade or a hit you take says the same. It shows while Recovery Punish Timing is On, so it needs no setting.
- [ ] **Samus hangs on her grapple** for a random time before she reels in. She always reels in after 4 frames, but she can hang for 180 and can be hit the whole time, so you never get to practice it.

## 5. More ways back for the CPUs that are here

The CPUs don't go for these yet. Each one is a new row, except where it says otherwise.

- [ ] **Air dodge to the ledge**, for everyone but Yoshi, who has it. They can't be hit on frames 4 to 29 (Peach's 4 to 19), then they're open. The lowest each makes it from:

    | | Straight in | Halfway up (45 degrees) | Straight up |
    | --- | --- | --- | --- |
    | Marth | 5 under | 26 under | 34 under |
    | Luigi | 7 under | 28 under | 36 under |
    | Dr. Mario | 2 under | 23 under | 31 under |
    | Jigglypuff | 1 under | 22 under | 31 under |
    | Samus | 1 under | 22 under | 30 under |
    | Ice Climbers | level | 20 under | 29 under |
    | Sheik | 4 over | 16 under | 25 under |
    | Captain Falcon | 5 over | 16 under | 25 under |
    | Peach | 11 over | 12 under | 22 under |
    | Falco | 18 over | 3 under | 12 under |
    | Fox | 23 over | 3 over | 6 under |

- [ ] **Double jump right to the ledge** from DJ Sweetspot's line, saving the up-B. Captain Falcon sometimes does. Part of the Double Jump rows, so it needs no new row.
- [ ] **Captain Falcon's Raptor Boost**, from 58 to 71 out and 41 over. It's open for its last 45 frames if it misses.
- [ ] **Samus's grapple from farther out**: it reaches from 69 out, and she never tries past 40. No new row.
- [ ] **Belay from lower**: Nana pulls Popo up about 140, and he never tries from lower than 66 under. No new row.
- [ ] **The Cyclone and Dr. Tornado right to the ledge**, for Luigi (31 to 45 out) and Dr. Mario (17 to 31 out), with no up-B after. How low they can start depends on the mashing. No new rows.

## 6. Pikachu, with a full set of Quick Attacks

**Paused on branch `T14-pikachu`** (worktree `.claude/worktrees/pikachu`, not merged into T14 yet).

Done there: the CPU (`Think_Pikachu` in `src/recovery.c`), his seven rows, their save (extension version 30, `TM_GLOBALS3` in score slot 17, byte 0) and their tests. `test_edgeguard.py`, `test_settings.py`, `test_settings_extension.py` and `test_score_storage.py` pass, and the ISO builds. Not seen in Dolphin.

Left to do before it merges:

1. Run the rest of the suites, `test_css_heap.py` by itself.
2. Docs: slot 17 and the third global word in `SAVE-DATA-MEMORY-MAP.md`, `SCORE-STORAGE-AUDIT.md` and DEVELOPMENT.md ("Second global word" is there to copy from), Pikachu in `EDGEGUARD-NEW-CHARACTERS.md` with the tables `python tests/recovery_sim.py` prints, DEVELOPMENT.md's paragraph on that simulator, and the README changelog.
3. Tick off what's done below, and fix the Skull Bash numbers: no part of it can grab the ledge. It ends in a normal fall, which can, and he can still Quick Attack out of it.
4. Copy the ISO to Dolphin, merge, push, remove the worktree. Don't copy it before the merge: it moves the save to version 30, which T14's builds don't know.

Then, in this order:

1. **Pikachu's up-B overlay**, which has to show more than one ring. The idea, not approved yet: three shapes that stay still. A shaded zone for every spot he can end the first zip and still snap with the second, the one-zip ring he has now, and an outer line for the farthest and lowest he can start and make it with two. Check them against the game's own code before drawing anything (`tests/edgeguard_probe.c`'s `TestPikaFlight` and `scripts/move_sim.py`). They go in Recovery Sweetspots, Up-B Sweetspot, Edgeguard's overlays (`src/upb_guides.h`) and his Gecko code.
2. **Platform edge cancel markers** for his zips and Fox's and Falco's side-B on each stage. Not researched yet. A zip into a floor within 45 degrees of flat keeps going along it, and steeper lands. Platforms are passed through for a zip's first 2 frames. Bytes 1 to 3 of the third global word are free for On/Offs.

The new CPU that matters most: lots of ways to snap to the ledge from different angles, above all going up over it and using the second zip to snap back down. The game allows it from most of where he'd be. Flown with the game's own code, from a standstill, trying every pair of angles 5 degrees apart:

- [ ] **Pikachu himself**: Double Jump, Skull Bash (uncharged, from 59 to 70 out and 39 over) and Quick Attack, with a row for each of these ways to the ledge. He picks one at random from the ones that work from where he is.

    | Quick Attack | What he does | Where it works from |
    | --- | --- | --- |
    | **Over the Ledge** | Zips up past the ledge, then down or in to it | 5 to 100 out at 20 to 30 under, up to 70 out at 50 under, and 45 to 105 out level with the ledge |
    | **Under the Ledge** | Zips to just under or beside it, then snaps from there | 5 to 85 out at 55 under, up to 65 out at 65 under. Higher than that, 30 to 50 under, up to 95 out |
    | **One Zip** | Zips up beside it and falls to it, or zips level or down into it | up to 70 under right by it (5 to 15 out), 50 out at 55 under, 75 out from level |
    | **Two Zips, Then Fall** | The second zip misses on purpose and he falls to it | nearly everywhere: up to 120 out from level, 60 out at 100 under |
    | **To Stage** | Zips past the ledge and lands | not worked out yet |

- [ ] **Vary Over the Ledge's angle.** From 30 under and 30 out he has 9 first angles that work, from 65 degrees up to 105 (a little back out), and each takes 1 to 4 second angles, from straight down to 40 degrees down. A softer stick zips shorter (39.5 instead of 49.5), which adds more.

    | From | First zip, then the second |
    | --- | --- |
    | 20 under, 10 out | straight up, then 80 to 90 down |
    | 30 under, 30 out | 75 up, then 65 to 80 down |
    | 40 under, 50 out | 65 up, then 35 to 60 down |
    | 20 under, 60 out | 45 up, then 60 to 75 down |
    | level, 70 out | 15 up, then 60 to 80 down |

- [ ] **Aim the second zip from where he really is**, so a first zip that's a little off still makes it. He has 8 frames between them.
- [ ] **Pichu**, after him, with the same rows. His zips are 26 to 35 long, and his second only has to be 5 degrees off the first. He gets about as far, since he keeps moving between them.

The game's rules for it, which the CPU has to follow:

- The first zip goes on frame 14, the second on frame 27. Over the Ledge grabs on frames 28 to 31, or 27 at the earliest with a softer stick.
- The second zip has to be more than 38 degrees off the first, and the stick is only read on one frame.
- He only grabs while moving down, so a zip going up never does.
- He only grabs a ledge he faces, and a zip turns him to face the way it goes. So he can't go over the stage and zip back out to the ledge. Straight up or down doesn't turn him.
- Holding down (0.66 or more) refuses the ledge, so he has to let go of down right after the second zip starts.

The stage is a straight wall in these numbers, so each stage's own shape still needs checking.

## 7. New CPUs

Their moves are all measured now. The first three can use a CPU that's already here, and share its saved options.

- [ ] **Ganondorf**, from Captain Falcon: his up-B rises 41.9, and his Falcon Kick drops less.
- [ ] **Roy**, from Marth: his up-B rises 43.8, but only 26.0 turned in.
- [ ] **Mario**, from Dr. Mario: the same tornado, and an up-B that rises 30.3.
- [ ] **Mr. Game & Watch**: an up-B that rises 75.6. The simplest new one, and already asked for.
- [ ] **Zelda and Mewtwo**, from Sheik's Vanish. Neither one's hits like hers does, and Zelda's goes twice as far.
- [ ] **Donkey Kong**, already asked for: 64 to 107 out, held toward the stage.
- [ ] **Link and Young Link**: the grapple, then the up-B.
- [ ] Bowser, Kirby and Ness last. Ness has to steer his thunder into himself.

## 8. Already on the README's list, and fits here

- [ ] **A shine's distance**: a Knockback Distance where the CPU is sent off from the edge as if Fox just shined it, with the hitstun showing. The setting has 2 free values, so it needs no new memory. Knockback Trajectory already draws the path.
- [ ] **Luigi's attempts reset a little early.** Not looked into yet.

## To decide

- **Memory for the new rows.** Sections 1 to 4 and 8 need none. Sections 5 to 7 need a saved bit for each new row, and only 3 are free. 11 unused score slots are free too, and one would give 32 more bits. Until it's decided: claim one when section 5 starts.
- **Which new CPUs matter most.** Pikachu is first. Until the rest is decided: section 7's order, easiest first.

## To check in Dolphin

Nothing yet.

## Where the numbers come from

Measured December 22, 2026, on T14's code:

- **How often they make it** is [tests/recovery_sim.py](../tests/recovery_sim.py) on Battlefield, 80 attempts a spot. Luigi's is 400 attempts over every spot, on Battlefield and Final Destination, with his side-B's path swapped for `move_sim.py`'s.
- **How far and how high moves go** is `python scripts/recovery_spots.py`, and `Sim.fly` in [scripts/move_sim.py](../scripts/move_sim.py) from a standstill. Mashing is 10 presses a second.
- **Air dodges** are [scripts/airdodge_ledge_lines.py](../scripts/airdodge_ledge_lines.py)'s physics at an angle, holding toward the stage once the dodge slows down.
- **Pikachu's zips** are `Sim.fly` too, with every first and second angle put together and checked against the ledge-grab box ([how the game decides a grab](UPB-SWEETSPOT-RESEARCH.md#how-the-game-decides-a-ledge-grab)).
- **What the CPUs count on** is the `#define`s above each `Think_` function in [src/recovery.c](../src/recovery.c). Their heights are from the grab point, 5 to 8 under the ledge, so add that to compare.
