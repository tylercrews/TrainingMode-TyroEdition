# Edgeguard Training: using the recovery research (T14)

The working list for improving Edgeguard Training with what [Recovery Punish Timing](RECOVERY-PUNISH-TODO.md) (when each recovery can be hit) and [Recovery Sweetspots](RECOVERY-SWEETSPOT-TODO.md) (where each one makes it from) worked out. The CPUs' recoveries were built in T6 to T9 on estimates. Now every move can be flown with the game's own code, so their numbers can be checked.

**All of it is built, but it still needs [a look in Dolphin](#to-check-in-dolphin).** The numbers are from the simulators, not from Dolphin. Distances are the CPU's feet from the ledge, out from the stage and under or over it.

The recoveries are shared ([src/recovery.c](../src/recovery.c)), so sections 1, 2 and 5 also improve the Training Lab's recovering CPUs and Passing Practice's teammate.

## Working through it

1. One piece at a time, in order. Section 1 comes first, since it shows whether each later piece helped.
2. Build it with tests, and compare how often the CPU makes it back before and after.
3. Once every suite passes: build, copy to Dolphin, tick it here, update the docs and changelog, commit, merge into the T-branch and push.
4. Add what needs a look in game to [To check in Dolphin](#to-check-in-dolphin).
5. If a piece needs the user's decision, use the choice under [To decide](#to-decide).

## 1. Test every CPU with the game's own moves

- [x] **Fly the moves with `scripts/move_sim.py`** in [tests/recovery_sim.py](../tests/recovery_sim.py), which plays the CPUs' real recovery code. Every CPU flies in the game's own code now, instead of moves copied out by hand for a few of them, which had Luigi's Green Missile wrong.
- [x] **Test both ledges.** The same attempt has to end the same way at each. All but 9 of 6,720 do, and those make it back at both. They come down to one step of the stick, since the game reads it as `x / 127` to the right and `x / 128` to the left.
- [x] **Match the game's `sqrtf`.** It hands a negative number straight back. The old test's gave 0, which hid how bad that same bug was.

## 2. What the CPUs get wrong

How often each one makes it back with its default options and nobody hitting it. The ones left are nearly all from Very Low or Far, where nothing they have on reaches: with Double Jump on, Fox and Falco make it from everywhere.

| Percent back | Before, right / left ledge | Now, right / left ledge |
| --- | --- | --- |
| Fox | 84.2 / 84.2 | 95.0 / 95.0 |
| Falco | 63.5 / 64.4 | 80.0 / 80.0 |
| Sheik | 83.5 / 83.8 | 90.0 / 90.0 |
| Falcon | 72.7 / 71.9 | 88.3 / 88.3 |
| Marth | 88.5 / 88.3 | 95.0 / 95.0 |
| Yoshi | 93.5 / 93.1 | 100.0 / 100.0 |
| Peach | 85.0 / 85.8 | 100.0 / 100.0 |
| Luigi | 98.8 / 99.6 | 100.0 / 100.0 |
| Dr. Mario | 90.0 / 90.2 | 95.0 / 95.0 |
| Ice Climbers | 89.8 / 89.6 | 90.2 / 90.2 |
| Jigglypuff | 100.0 / 100.0 | 100.0 / 100.0 |
| Samus | 86.2 / 86.2 | 95.0 / 95.0 |
| Pikachu | 100.0 / 100.0 | 100.0 / 100.0 |
| Pichu | | 100.0 / 100.0 |
| Ganondorf | | 82.5 / 82.5 |
| Roy | | 95.0 / 95.0 |
| Mario | | 95.0 / 95.0 |
| Mr. Game & Watch | | 100.0 / 100.0 |
| Zelda | | 100.0 / 100.0 |
| Mewtwo | | 100.0 / 100.0 |
| Donkey Kong | | 100.0 / 100.0 |
| Link | | 95.0 / 95.0 |
| Young Link | | 100.0 / 100.0 |
| Bowser | | 100.0 / 100.0 |
| Kirby | | 100.0 / 100.0 |
| Ness | | 100.0 / 100.0 |

- [x] **Fox, Falco and Sheik aimed wrong at the right ledge.** From too far out, the high target's math went negative, but only on the right, so they up-B'd down instead of up. Now they fly each checked aim in their head first and only go with one that makes it.
- [x] **Firefox and Firebird Low, Mid and High started too late.** They counted on 80 for Fox and 70 for Falco. The moves go 81.5 and 60.1, and both fall while they charge.
- [x] **Luigi's Green Missile** wasn't what he thought it was: 61 flicked and 46 tilted, not 65, dropping 54 to 57 instead of 30, and it keeps falling while it charges. Now he starts it level with the ledge or higher, never charges it, and lets go of the stick for a frame so he can flick it.
- [x] **Popo's side-B alone started too low.** Now he starts it by 12 under his grab point.
- [x] **Yoshi's last-chance air dodge came too late.** Now he flies 13 angles in his head and goes by the last one that makes it. He also plans one on a third of his attempts, since a jump saved for later nearly always got him back first and the row hardly ever showed.
- [x] **Peach's Parasol and Dr. Mario's up-B** started from lower than they reach in the air.
- [x] **The Recovery Punish Timing row's text** still said it was Fox's up-B charge.

Flying them for real showed a few more, fixed too:

- [x] **Every CPU drifted a little slower toward the right ledge**, holding -127 where the game wants -128 for full tilt.
- [x] **The last chance to up-B.** Captain Falcon, Marth, Peach, Dr. Mario and Samus go by a table of how low each up-B makes it from at each distance, and always go before it's too late.
- [x] **Captain Falcon's Drift Back and Fast Fall** only when he can still make it back.
- [x] **Marth's side-B, Yoshi's Egg Toss and Samus's bombs** only with the height to spare for what they drop.
- [x] **Pikachu's first zip** could slip in under a stage's lip, and the second one hit the bottom of it. He doesn't zip that close to the side anymore.
- [x] **Double jumping in from right under the ledge** put them under the stage. They go straight up from there.

## 3. Show every recovery, not just the up-B

- [x] **Player and CPU Up-B Overlay became Player and CPU Recovery Sweetspots**, with every mark for that character: side-B, double jump, air dodge, grapple, down-B and platform edge cancels too. Yours in each move's color, the CPU's all in orange without the dim marks and the X. They kept their saved bits, and aren't greyed out for anyone.

## 4. Practice hitting the windows

- [x] **Sweetspot**, a new Knockback Height: hitstun ends with the CPU right on one of its own recovery marks, so it recovers right away and you get the same green and magenta windows over and over. It took the setting's last free value, so it needed no new memory. [Where each one goes from](EDGEGUARD-KNOCKBACK.md#sweetspot).
- [x] **What you hit them out of**: after a hit, the move, its frame and how it went, like "Firefox Charge" over "Frame 36: open". It shows while Recovery Punish Timing is On, so it needed no setting.

    | You see | What happened |
    | --- | --- |
    | open (green) | You hit it where nothing could hit you back |
    | beat its hit (yellow) | A hitbox was out, but yours won |
    | trade (yellow) | You both got hit |
    | hit you (red) | It hit you, and you missed |
    | armor (yellow), broke its armor (green) | Yoshi's double jump took it, or didn't |

- [x] **Samus hangs on her grapple** for a random time before she reels in: right away one time in 3, and otherwise anywhere up to 150 frames. She used to reel in after 4 every time. The grapple lets go after 180.
- [x] **Pikachu on the character select.** He could only be picked from Change Characters in the pause menu.

## 5. More ways back for the CPUs that are here

The CPUs don't go for these yet. Each one is a new row, except where it says otherwise.

- [x] **Air dodge to the ledge**, for everyone but Yoshi, who has it, Pikachu too. Each has a row, Off until it's turned on, and [does it](EDGEGUARD-NEW-CHARACTERS.md#how-these-recoveries-are-built) on some attempts. They can't be hit on frames 4 to 29 (Peach's 4 to 19), then they're open. The lowest each makes it from:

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

- [x] **Double jump right to the ledge** from DJ Sweetspot's line, saving the up-B, on 1 attempt in 4. Part of the Double Jump rows, so it needs no new row. Pikachu never did before, and the others only by luck.
- [x] **Captain Falcon's Raptor Boost**, from 60 to 70 out and 43 to 80 over. A row of his own, Off until it's turned on. It's open for its last 45 frames if it misses. Sweetspot Knockback Height does it too.
- [x] **Samus's grapple from farther out**: she used to never throw it past 40. This took it to 63, which the chain doesn't really reach: it curves as she falls and runs out sooner. She goes by the game's own chain now, which is up to about 43 out as she falls. No new row. The head doesn't go over the ledge anymore either.
- [x] **Belay from lower**: Nana pulls Popo up 115 to 140, so he goes from up to 106 under, instead of 66. No new row. He also doesn't Squall Hammer anymore from where only a Belay makes it.
- [x] **The Cyclone and Dr. Tornado right to the ledge**, with no up-B after. Luigi already did, from as far as 50 out. Dr. Mario lined up for his up-B the whole time, so he never got there. Now he does, from 4 to 23 under and up to 31 out. No new rows.

## 6. Pikachu, with a full set of Quick Attacks

**The CPU is done** (`Think_Pikachu` in `src/recovery.c`, December 22, 2026): seven rows, saved in score slot 17, which left 24 bits for sections 5 and 7. How he works and how often he makes it is in [the notes](EDGEGUARD-NEW-CHARACTERS.md#pikachu).

**His up-B overlay is done too**: a second line for how far away both zips can sweetspot the ledge from ([how it's worked out](UPB-SWEETSPOT-RESEARCH.md#quick-attacks-second-line-t14)). The ring is only the first zip.

**His zips' platform edge cancels aren't marked** (T14): it took lines all over the platforms, which weren't helpful. Fox's and Falco's side-Bs are, with triangles in the air. [EDGE-CANCELS.md](EDGE-CANCELS.md) has how all of them work.

The new CPU that matters most: lots of ways to snap to the ledge from different angles, above all going up over it and using the second zip to snap back down. The game allows it from most of where he'd be. Flown with the game's own code, from a standstill, trying every pair of angles 5 degrees apart:

- [x] **Pikachu himself**: Double Jump, Skull Bash and Quick Attack, with a row for each of these ways to the ledge. He picks one at random from the ones that work from where he is.

    | Quick Attack | What he does | Where it works from |
    | --- | --- | --- |
    | **Over the Ledge** | Zips up past the ledge, then down or in to it | 5 to 100 out at 20 to 30 under, up to 70 out at 50 under, and 45 to 105 out level with the ledge |
    | **Under the Ledge** | Zips to just under or beside it, then snaps from there | 5 to 85 out at 55 under, up to 65 out at 65 under. Higher than that, 30 to 50 under, up to 95 out |
    | **One Zip** | Zips up beside it and falls to it, or zips level or down into it | up to 70 under right by it (5 to 15 out), 50 out at 55 under, 75 out from level |
    | **Two Zips, Then Fall** | The second zip misses on purpose and he falls to it | nearly everywhere: up to 120 out from level, 60 out at 100 under |
    | **To Stage** | Zips past the ledge and lands | he finds it from everywhere he's sent |

    Skull Bash can't grab the ledge itself, but it ends in a normal fall that can, from 59 to 70 out and 39 over or higher. He can still Quick Attack out of that fall, so he uses it to get closer from far out.

- [x] **Vary Over the Ledge's angle.** From 30 under and 30 out he has 9 first angles that work, from 65 degrees up to 105 (a little back out), and each takes 1 to 4 second angles, from straight down to 40 degrees down. A softer stick zips shorter (39.5 instead of 49.5), which adds more.

    | From | First zip, then the second |
    | --- | --- |
    | 20 under, 10 out | straight up, then 80 to 90 down |
    | 30 under, 30 out | 75 up, then 65 to 80 down |
    | 40 under, 50 out | 65 up, then 35 to 60 down |
    | 20 under, 60 out | 45 up, then 60 to 75 down |
    | level, 70 out | 15 up, then 60 to 80 down |

- [x] **Aim the second zip from where he really is**, so a first zip that's a little off still makes it. He has 8 frames between them.
- [x] **Pichu**, with the same rows, and what's checked for one goes for both, so he needed no new memory ([his numbers](EDGEGUARD-NEW-CHARACTERS.md#pichu)). His zips are 26 to 35 long, and his second only has to be 5 degrees off the first. He gets about as far, since he keeps moving between them.
- [x] **Mistakes that turned up on the way.** Pikachu counted on leftover knockback still pushing him through a zip, but a zip ends it. So he'd pick a way, end up a few units off and have to switch between the zips: with only Over the Ledge on and no double jump, a third of his attempts from High and Near went another way, and now none do. He could still slip in under Final Destination's lip with one zip. He waited for spots he'd be dead by, with Two Zips, Then Fall on (11 of 240 died, now none). And every zip and side-B counted a ledge in the corner of a fast frame's box as a grab, but the game moves 6 at a time and looks after each.

The game's rules for it, which the CPU has to follow:

- The first zip goes on frame 14, the second on frame 27. Over the Ledge grabs on frames 28 to 31, or 27 at the earliest with a softer stick.
- The second zip has to be more than 38 degrees off the first, and the stick is only read on one frame.
- He only grabs while moving down, so a zip going up never does.
- He only grabs a ledge he faces, and a zip turns him to face the way it goes. So he can't go over the stage and zip back out to the ledge. Straight up or down doesn't turn him.
- Holding down (0.66 or more) refuses the ledge, so he has to let go of down right after the second zip starts.

The stage is a straight wall in these numbers, so each stage's own shape still needs checking.

## 7. New CPUs

Their moves are all measured now. The first three can use a CPU that's already here, and share its saved options.

- [x] **Ganondorf**, from Captain Falcon ([his numbers](EDGEGUARD-NEW-CHARACTERS.md#ganondorf)): the same rows under his own moves' names, and he shares Falcon's saved options, so no new memory. Falcon and he also turned around on an up-B right by the ledge, and couldn't grab. Fixed.
- [x] **Roy**, from Marth ([his numbers, and what testing him fixed](EDGEGUARD-NEW-CHARACTERS.md#roy)): the same rows under his own moves' names, sharing Marth's saved options, so no new memory. Peach's Parasol turned her around by the ledge, Marth didn't steer his up-B on the way down, and air dodges didn't count on the knockback that was left. Fixed.
- [x] **Mario**, from Dr. Mario ([his numbers, and what testing him fixed](EDGEGUARD-NEW-CHARACTERS.md#mario)): the same rows, sharing Dr. Mario's saved options, so no new memory. Nobody uses their last up-B anymore where falling would grab the ledge, and Dr. Mario's Cape Stall counts on its real drop.
- [x] **Mr. Game & Watch** ([his numbers, and what testing him fixed](EDGEGUARD-NEW-CHARACTERS.md#mr-game--watch)): Double Jump, Fire Early, Oil Panic Stall and Air Dodge to Ledge, in 4 of the free bits. He makes it from up to 84 under. Everyone only holds in above the ledge when it lands them on the stage now.
- [x] **Zelda and Mewtwo**, from Sheik's Vanish ([their numbers, and what testing them fixed](EDGEGUARD-NEW-CHARACTERS.md#zelda-and-mewtwo)): to Ledge, to Stage, High, Double Jump and Air Dodge to Ledge. Z on the character select picks Zelda instead of Sheik. Sheik goes by the stage's real walls now too, and makes it back a little more.
- [x] **Donkey Kong**, already asked for ([his numbers](EDGEGUARD-NEW-CHARACTERS.md#donkey-kong)): Double Jump, Spinning Kong Early, Headbutt Stall and Air Dodge to Ledge, in 4 of the free bits. Held toward the stage, his up-B makes it from as far as 114 out.
- [x] **Link and Young Link** ([their numbers, and what testing them fixed](EDGEGUARD-NEW-CHARACTERS.md#link-and-young-link)): Double Jump, Grapple, Spin Attack Early and Air Dodge to Ledge, in 4 of the free bits, which they share. Samus doesn't throw her grapple at Battlefield's underside anymore, which it can't hold onto.
- [x] **Bowser** ([his numbers](EDGEGUARD-NEW-CHARACTERS.md#bowser)): Double Jump, Fortress Early, Bowser Bomb to Ledge and Air Dodge to Ledge, in 4 of the free bits. His up-B goes as far as the drift he takes into it, so he flies it in his head.
- [x] **Kirby**, from Jigglypuff ([his numbers](EDGEGUARD-NEW-CHARACTERS.md#kirby)): Jump High, Jump Low, Final Cutter, Final Cutter Early, Aerials and Air Dodge to Ledge, in 6 of the free bits.
- [x] **Ness** last ([his numbers](EDGEGUARD-NEW-CHARACTERS.md#ness)): Double Jump, PK Thunder to Ledge, PK Thunder to Stage and Air Dodge to Ledge, in the last 4 of the free bits. He steers his thunder into himself, and tries the loops in his head first.

## 8. Already on the README's list, and fits here

- [x] **A shine's distance** ([how it works](EDGEGUARD-KNOCKBACK.md#fox-shine)): Fox Shine is a Knockback Distance that sends the CPU off the edge with the real shine's knockback, and Knockback Trajectory has a row in the event, to see the hitstun. It took one of the setting's 2 free values, so no new memory.
- [x] **Luigi's attempts reset a little early.** Looked into, and nothing does it now, so check it in Dolphin before it comes off the README. The reset's the same for everyone: 30 frames after they grab the ledge or can act on the stage. In 960 attempts, with and without every row on, nothing started it while he was still in the air, and he never died. His attempts are some of the longest (180 frames in the middle, against 144 for Fox), and he can't act any sooner after landing. The note is from his first version, which charged Green Missiles that got him killed, and that was rewritten since.
- [x] **Recovery Sweetspots' grapple lines** ([how they work now](RECOVERY-SWEETSPOT-TODO.md#grapples)) were too far out: 69 for Samus, who makes it from 58. They slant in with the side of the stage now, and the part that doesn't work on Battlefield is dim. The Slippi codes have them too.

## To decide

- **Memory for the new rows: decided.** Sections 1 to 4 and 8 need none. Sections 5 to 7 need a saved bit for each new row, and the user approved the memory for them. They use the 24 bits left in Pikachu's word (score slot 17) first, which needs no version bump, and another free score slot only if those run out. The air dodge rows took 11 of those 24 bits, one for each CPU but Yoshi and Pikachu (his has a bit in his own byte), Raptor Boost one more, Mr. Game & Watch's rows 4 and Zelda's and Mewtwo's 10. That's 26, so score slot 16 is in use now too (save version 31). Donkey Kong's 4, the Links' 4, Bowser's 4, Kirby's 6 and Ness's 4 fill it. Only its first byte (8 bits) is left, which isn't part of the rows' number.
- **Which new CPUs matter most: done.** All of section 7 is in, in its order.
- **How you start with Fox Shine: decided.** You start in the waveland out of the shine, with the CPU already as far along as it would be by then ([how it works](EDGEGUARD-KNOCKBACK.md#fox-shine)).

## To check in Dolphin

- **Pikachu**: each Up B row on its own, on both ledges. Does he go the way it says, and does the second zip grab instead of going past the ledge? He should let go of down right as it starts.
- **Pichu**: the same as Pikachu. Do both zips come out when they're only a little apart, and does he grab with his smaller box?
- **Pikachu's Skull Bash** from Far: does it get him in, and does he Quick Attack out of it in time?
- **Every CPU at both ledges**, with the default options and no hits: do they make it back about as often as the table in section 2, and does the left look like the right?
- **Fox, Falco and Sheik**: does each checked up-B row still look like its name (Low onto the ledge, Mid and High over it)?
- **Luigi's Green Missile**: does he flick it (it leaves right away and goes far)?
- **Yoshi's Air Dodge to Ledge**: he goes for it on about a third of his attempts, with his jump still unused. Does the fall after it grab?
- **Samus's bombs**: they launch her in the game, which the tests can't do. Does she still make it back after them?
- **What you hit them out of**, with Recovery Punish Timing On: does the frame match the fuse, and is "open" there when he was green?
- **Air Dodge to Ledge**, on a few CPUs: does the tap get them out of tumble, and does the fall after the dodge grab? Does it come up often enough, or too often?
- **Double jumps right to the ledge**: do they grab, and is it mixed in about right with the up-Bs?
- **Captain Falcon's Raptor Boost**, with its row on, from High or Very High and Medium: does it fall right to the ledge?
- **Ganondorf**: does he make it back about as often as you'd expect, and does his Gerudo Dragon (Off to start) fall right to the ledge from High or Very High and Near?
- **Roy**: does his Blazer get tilted in from farther out, and does he make it about as often as Marth?
- **Mario**: does his tornado fall right to the ledge like Dr. Mario's?
- **Mr. Game & Watch**: does Fire go to the ledge about half the time and the stage the rest? Does Oil Panic stop his fall, and does he still have the height for Fire after it?
- **Zelda and Mewtwo**: do they come back right at the ledge with to Ledge, and does each row look like its name? Does Mewtwo wait for his jump to finish before he teleports? Does Z on the character select give you Zelda?
- **Donkey Kong**: does he come back down to the ledge when he starts from under it? With Spinning Kong Early on, does he land on the stage? Does Headbutt stop his fall, and does he still have the height for the up-B after it?
- **Link and Young Link**: does the grapple latch every time, on Battlefield too? When they reel in, do they grab the ledge or hop up the wall, and do they make it after the hop? Does the hop look about 32 high?
- **Bowser**: does his Fortress get him back from far out when he's drifting in, and does he grab as he falls? With Bowser Bomb to Ledge on, does it drop past the edge and grab every time, and never land on the stage?
- **Kirby**: do his jumps come out one after another, and does he save them and go under the ledge about 3 times in 10? Does Final Cutter grab as he drops, right by the ledge too? With Final Cutter Early on, does he land on the stage?
- **Ness**: does his thunder come back around and hit him every time, and does he fly to the ledge or the stage, not into its side? Does he come in at different angles? Does he finish his double jump first?
- **Fox Shine**: do you start in a waveland that slides to the ledge and stops on the stage, from each Player Position? Can you act right when its landing lag's over? Does the CPU go off the edge like it does after a real shine, with a heavy character and a light one? With Knockback Trajectory On, is it magenta for as long as the CPU's stuck?
- **Right by the ledge**, on a few CPUs: do they fall and grab it, and still up-B when you're holding it?
- **Peach's Parasol** from under the ledge and close in: does she keep facing the stage and grab?
- **Samus's, Link's and Young Link's grapples**, and on Battlefield: do they latch every time? The chain should run out before it looks like it would.
- **Luigi's resets**: do they still feel early? If so, what was he doing when it reset?
- **The Belay from low down**: does Nana pull Popo all the way up, and does she get stuck on the stage if he's under it?
- **Sweetspot Knockback Height**, on a few CPUs: does it go the moment hitstun ends, and make the ledge when you leave it alone? With Pichu and Sheik, does the reset hitch? With the Ice Climbers, is Nana close enough for the Belay?
- **Samus's grapple**: does she hang for a different time each time, and does she make it from the hop up the wall when the reel ends in one? It should after a long hang.
- **Player and CPU Recovery Sweetspots** both On: can you still tell yours from the CPU's, or is it too much at once?
- **Speed**: does anything slow down with a few recovering CPUs in the Training Lab? Sheik, Zelda and Mewtwo fly up to 6 up-Bs in their heads on a frame, and Yoshi up to 13 air dodges.
- **The save**: his rows after a restart, and that everything else is as it was. The first save moves it to version 31, which older builds can't read.

## Where the numbers come from

Measured December 22, 2026, on T14's code:

- **How often they make it** is `python tests/recovery_sim.py --cpus`, which flies every CPU with the game's own code: the six legal stages, both ledges, 4 attempts from each Knockback Height and Distance, 960 attempts each.
- **How far and how high moves go** is `python scripts/recovery_spots.py`, and `Sim.fly` in [scripts/move_sim.py](../scripts/move_sim.py) from a standstill. Mashing is 10 presses a second.
- **Air dodges** are [scripts/airdodge_ledge_lines.py](../scripts/airdodge_ledge_lines.py)'s physics at an angle, holding toward the stage once the dodge slows down.
- **Pikachu's zips** are `Sim.fly` too, with every first and second angle put together and checked against the ledge-grab box ([how the game decides a grab](UPB-SWEETSPOT-RESEARCH.md#how-the-game-decides-a-ledge-grab)).
- **What the CPUs count on** is the `#define`s above each `Think_` function in [src/recovery.c](../src/recovery.c). Their heights are from the grab point, 5 to 8 under the ledge, so add that to compare.
