# Recovery Punish Timing

**Recovery Punish Timing** is a global On/Off on the Global Overlays & Gameplay page, at the top of the right column, over [Smash Attack Timing](SMASH-ATTACK-TIMING.md), which is the same for smash attacks. Edgeguard Training has a row for it too, under CPU Recovery Sweetspots, and so does Ledgechase Training. They all set the same saved setting. It's Off by default. In Edgeguard Training, On also shows what you hit the CPU out of: the move, its frame, and whether it was open, you beat its hit, or you traded. Ledgechase shows that for a recovery move, and for anything else from the ledge, its frame and how long it had been open.

It's for learning when you can hit a character out of its recovery without its recovery hitting you back. It covers [the moves below](#the-moves), the [getups, attacks, rolls and jumps from the ledge](#ledge-options), and every character's ledge and respawn invincibility. The [Recovery Punish Timing](../slippi-gecko-codes/recovery-punish-timing/README.md) Slippi Gecko code shows the same thing in any match, from the same code ([src/recovery_punish.h](../src/recovery_punish.h)), and the [Fox Up-B Fuse](../slippi-gecko-codes/fox-up-b-fuse/README.md) has Fox's part alone.

## The moves

Green is safe to hit, magenta hits you back and cyan can't be hit. Frames count from the move's first, and anything not listed is green.

| Move | Magenta | Cyan | Length |
|---|---|---|---|
| Fox's up-B, charging | 20-32 | | 43 |
| Fox's up-B, launched | 0-29, the whole flight | | 50 |
| Falco's up-B, charging | | | 43 |
| Falco's up-B, launched | 0-21, the whole flight | | 42 |
| Fox's and Falco's up-B, bouncing off a floor | | | 15 |
| Fox's side-B | 22-25 | | 64 |
| Falco's side-B | 18-21 | | 60 |
| Sheik's up-B | 36-49, the explosion where she vanished | 18-35, 50-55 | 95 |
| Zelda's up-B | 10-11 | 33-53 | 115 in the air, 75 on the ground |
| Mewtwo's up-B | | 8-17 | 33 in the air, 47 on the ground |
| Mario's up-B | 3-24 | | 38 |
| Dr. Mario's up-B | 3-21 | | 38 |
| Luigi's up-B | 5-23 | | 40 |
| Marth's up-B | 5-10 | | 40 |
| Roy's up-B | 9-21 | | 49 |
| Samus's up-B | 4-27 in the air, 4-29 on the ground | up to 3 | 48 in the air, 50 on the ground |
| Mr. Game & Watch's up-B | up to 37 | | 40 |
| Bowser's up-B | 5-46 | up to 4, on the ground | 50 in the air, 80 on the ground |
| Donkey Kong's up-B | 2-5 and 11-66 in the air, 3-5 and 19-58 on the ground | | 85 |
| Link's up-B | 8-37 and 46-50 in the air, 8-41 on the ground | | 80 |
| Young Link's up-B | 8-37 and 46-50 in the air, 8-44 on the ground | | 80 |
| Captain Falcon's and Ganondorf's up-B | 13-33, the grab | | 65 |
| Ness's up-B, steering the thunder | | | no set end, so no fuse |
| Ness's up-B, the thunder ending | | | 30 |
| Ness's PK Thunder 2 | 0-35 | | 70 |
| Ness's PK Thunder 2, bouncing off a wall | | | 25 |
| Pikachu's up-B | 13-18, the zip | | 69 |
| Pichu's up-B | | | 72 |
| Kirby's up-B, rising | 23-24, 47-56 | | 58 |
| Kirby's up-B, dropping | | | no set end, so no fuse |
| Kirby's up-B, landing | | | 34 |
| Popo's up-B, with Nana | | | 89 |
| Popo's up-B, alone | | | 60 |
| Nana, in Popo's up-B | 13-55 | 1-12 | 56 |
| Marth's and Roy's side-B in the air, first hit | 6-8 | | 30 |
| Jigglypuff's side-B in the air | 12-27 | | 46 |
| Donkey Kong's side-B in the air | 20-21 | | 60 |
| Mario's and Dr. Mario's side-B in the air | 12-14 | | 36 |
| Kirby's side-B in the air | 7-46 | | 70 |
| Luigi's side-B, charging | | | no set end, so no fuse |
| Luigi's side-B, launch and flight | 4-43 | | 74 |
| Luigi's side-B, landing | | | 41 |
| Ice Climbers' side-B together | 10-18, 23, 28, 35, 42, 52 (34 and 41 on the ground) | | 70 |
| Popo's side-B alone | 12-35, 41, 47, 55 | | 90 |
| Jigglypuff's Rollout | while the roll is fast enough to hit | | no set end, so no fuse |
| Jigglypuff's Rollout, ending | | | 32 |
| Falcon's and Ganondorf's side-B in the air | 18-34 | | 80 |
| Falcon's and Ganondorf's side-B punch in the air | 3-7 | | 45 |
| Pikachu's and Pichu's side-B, charging | | | no set end, so no fuse |
| Pikachu's and Pichu's side-B, launch and flight | 4-39 | | 70 |
| Pikachu's side-B, landing | | | 45 |
| Pichu's side-B, landing | | | 30 |
| Peach's side-B | 32-41 | | 85, or 10 frames less of the startup on the ground |
| Peach's side-B, once it explodes | 0-1 | | 28 |
| Peach's side-B, landing | | | 33 |
| Yoshi's side-B | while he rolls or bounces | | no set end, so no fuse |
| Yoshi's side-B, ending | | | 40 |
| Peach's up-B | 6-29, 50-55 as the parasol opens | 3 | 56, when she can put it down |
| Air dodge | | 4-29 | 50, or 49 for Mario, Dr. Mario, Luigi, Ness and the Ice Climbers |
| Peach's and Zelda's air dodge | | 4-19 | 50 |
| Bowser's air dodge | | 3-29 | 50 |
| Mewtwo's air dodge | | 4-29 | 40 |
| Yoshi's double jump | | the whole jump | 70 |
| Mario's down-B in the air | 8-28, 38-39 | | 80 |
| Dr. Mario's down-B in the air | 8, 14, 21, 28-29, 38-39 | | 80 |
| Luigi's down-B in the air | 6-29, 43 | | 80 |
| Falcon's and Ganondorf's down-B in the air | 15-29 | | 59 |
| Falcon's and Ganondorf's down-B, landing | 0-1 | | 45 (56 for Ganondorf) |
| Samus's grapple, off the stage | 9-27 | | 60 |
| Link's and Young Link's grapple, off the stage | 10-17 | | 60 |
| Latched on, swinging out or being pulled in | | | no set end, so no fuse |
| Latched on, hanging | | | 180 |

- **Fox's and Falco's flight** has a fuse of its own, which starts on the launch, so the charge's fuse still ends right when they launch. It's magenta for the whole flight, then 20 frames of green while it ends.
- **Their side-Bs** hit with the illusion that trails them. It appears 2 frames into the dash and hits for 4, so it's still hitting for the first 2 frames after the dash. A side-B shortened with B jumps ahead to the ending, but the illusion still hits for its 4 frames, so it can hit you for up to 4 frames after the fuse turns green.
- **The teleports** are one fuse from the first frame to the end: starting up, gone, and back. Being gone is cyan. Zelda's and Mewtwo's ends are shorter or longer on the ground, so their fuse changes length when they land in the middle of it.
- **While they're gone** you can't see them, but Training Mode keeps the fuse where they are, so you can learn where they come out and when to hit them. The Gecko code hides it, since online that would show where your opponent is going.
- **Invincible and hitting at once** is magenta. Most of these up-Bs start with a few frames like that (Mario's 3-6, Luigi's 5-8), so they show no cyan.
- **Links' and Donkey Kong's gaps**: in the air, the Links' spin has gaps of 1 to 3 frames in its first part, too short to use, so it's one magenta window up to 37. The 8 frames after it and Donkey Kong's gap after his first hit are real openings, so they're green.
- **Ness** steers the thunder for as long as it lasts, so he's just green, without a fuse. PK Thunder 2 gets one of its own from the frame it hits him. He's invincible for its first 9 frames, but he's hitting too, so they're magenta. The thunder itself can still hit you while he's green.
- **Pikachu and Pichu** can zip a second time, 9 frames into the ending (frame 28 of Pikachu's, 31 of Pichu's). The fuse goes back to the zip and burns from there again, since you can't know whether it's coming. Pichu's up-B never hits, so it's green throughout.
- **Kirby** drops until he lands, so he's green without a fuse on the way down. The wave he lands with is a projectile that flies forward, so his landing is green too, but it can hit you if you're in front of him.
- **The Ice Climbers** each get their own color and fuse. Popo can be hit the whole time. Nana can't be hit from the moment he grabs her until her throw ends, and she's magenta for all of the throw since she hits you too. Her move starts on frame 5 of his. If she isn't close enough to join in, Popo's fuse switches to his shorter move on that frame.
- **Side-Bs that drift or stall** (Marth's to Kirby's, and Falcon's and Ganondorf's) only show in the air. On the ground they're ordinary attacks, so they'd flash all through neutral. Landing in the middle of one ends the fuse. For Marth and Roy it's only the first hit, not the rest of the dance.
- **Luigi's side-B** is green without a fuse while he charges, since that lasts as long as he holds it (90 frames at most). The fuse starts when he launches, and a misfire has the same frames. If he hits something or a wall, it jumps to the ending. If he lands, the landing has its own fuse. **Pikachu's and Pichu's** work the same way.
- **The Ice Climbers' side-B** hits for one frame a swing, and the swings slow down as it goes. The first ones are too close together to use, so they're one magenta window. The later ones are 4 to 9 frames apart, so you'll see green between them. Popo and Nana spin together on the same frames, so their fuses sit on top of each other. It shows on the ground too, because landing in the middle of the spin doesn't stop it.
- **Jigglypuff's Rollout** is green while she charges, turns and bounces off a hit, and magenta while she rolls. When the roll is slow the game turns its hitbox off, so she goes green even though she's still rolling. The color follows the hitbox itself. There's no fuse until the ending, since she decides how long she charges and her speed decides how long she rolls.
- **Falcon's and Ganondorf's side-B** is magenta while running into you would set off the punch. The punch has its own fuse, since it starts whenever they touch you. If they miss, they can be hit for the last 45 frames.
- **Yoshi's side-B** is green from the startup until the egg lands, magenta while it rolls or bounces, and green for a moment when it turns around. There's no fuse until the ending, since he can stop it with B whenever he likes. The ending can be hit for 40 frames, on the ground or in the air.
- **Peach's side-B** is magenta for the first 10 frames of the flight, when touching you sets off the explosion. After that she only explodes on a wall, which can still hit you if you're right there. The explosion has its own fuse, since it starts whenever she touches something, and only hits for 2 frames. The startup is 10 frames shorter on the ground, so the fuse starts with those already burned and the rest is the same.
- **Peach's up-B fuse** covers the rise and the parasol opening, which hits as well, and ends on the first frame she can put the parasol down. The float after it has no fuse. Opening the parasol again on the way down shows the end of the fuse again, since it hits again.
- **Air dodges** show anywhere, on or off the stage: 3 frames of startup you can hit, the invincible part, then the endlag you can hit. Landing ends the air dodge and its fuse, so a wavedash only flashes it for a moment. Otherwise it ends when they fall helpless.
- **Yoshi's double jump** is armor, not invincibility: he still takes damage, and a strong enough hit goes through. It's cyan anyway, since most hits won't stop him. He has it for as long as he's in the jump, so attacking, air dodging or landing ends it and the fuse. It shows over the stage as well as off it, since the armor is there either way.
- **The down-Bs** only show in the air too, for the same reason as those side-Bs. Mario's swings are 2 frames apart, too short to use, so they're one magenta window until the gap before the last hit. Dr. Mario's are 5 to 8 frames apart, so you'll see green between them. Landing in the middle of a tornado ends the fuse.
- **Falcon's and Ganondorf's down-B** hits again as they land, so the landing has its own fuse, whether they land during the kick or after it. Ganondorf's landing plays at 0.8 speed, so his fuse burns slower: its 45 frames take 56.
- **Grapples** only show while there's no floor under the character, at any distance, since over the stage they're ordinary attacks. Platforms and Randall count as floor. A miss ends helpless.
- **Hanging from a grapple** has a time limit: 180 frames (3 seconds), the same for Samus, Link and Young Link. Then the chain lets go and they drop into a tumble. After latching on they swing out until the chain is taut, and the 180 frames start there, so that's when the fuse appears. They're green the whole time, since nothing they have out hits you. Pressing A pulls them in at any point, which ends the fuse: they grab the ledge if it's in reach and free, or hop up if not.
- **The hang's fuse burns at a third of the usual speed**, so its 3 seconds are 24 units wide instead of 72. An invincibility fuse over it shrinks to match, so it still ends over the right point.
- **Samus's extended grapple**, the one from the secret button code, can hang forever: holding L stops its timer, and the fuse with it.
- **Bowser in the air** falls helpless from frame 50, before his animation ends, so his fuse ends there.
- **Sheik's explosion** stays where she vanished instead of following her.

## Ledge options

How long a getup, a getup attack, a roll or a jump from the ledge lasts, with the same colors and fuse: cyan while they can't be hit, magenta while the attack would hit you, and green while you can hit them. The fuse ends on the first frame they can act. It's part of Recovery Punish Timing, so it has no setting of its own, and it's in the Recovery Punish Timing and [Timing Fuses Only](../slippi-gecko-codes/timing-fuses-only/README.md) Gecko codes.

Each one has a quick version, and a slow one from 100% damage. A cell is the first frame they can be hit / the first frame they can act, with the attack's hits between. So Fox's quick getup, 31 / 35, can only be hit on frames 31-34.

| Under 100% | Getup | Attack | Roll | Jump |
|---|---|---|---|---|
| Bowser | 31 / 33 | 35, hits 7-34 / 55 | 34 / 50 | 4 / 38 |
| Captain Falcon | 23 / 33 | 21, hits 24-29 / 55 | 25 / 49 | 12 / 44 |
| Donkey Kong | 31 / 35 | 6, hits 9-16 / 55 | 35 / 50 | 12 / 28 |
| Dr. Mario, Luigi, Mario | 31 / 35 | 21, hits 24-36 / 56 | 28 / 50 | 16 / 39 |
| Falco | 31 / 35 | 22, hits 25-34 / 55 | 35 / 50 | 15 / 58 |
| Fox | 31 / 35 | 22, hits 25-34 / 55 | 35 / 50 | 15 / 52 |
| Ganondorf | 23 / 34 | 21, hits 24-29 / 55 | 25 / 49 | 12 / 44 |
| Ice Climbers | 31 / 35 | 24, hits 27-30 / 55 | 28 / 50 | 16 / 39 |
| Jigglypuff | 31 / 34 | 16, hits 19-23 / 56 | 29 / 50 | 15 / 39 |
| Kirby | 31 / 34 | 16, hits 19-23 / 56 | 29 / 50 | 15 / 38 |
| Link, Young Link | 31 / 33 | 24, hits 27-29 / 56 | 39 / 49 | 16 / 43 |
| Marth, Roy | 31 / 33 | 21, hits 24-27 / 55 | 39 / 49 | 12 / 51 |
| Mewtwo | 31 / 34 | 23, hits 26-30 / 56 | 28 / 50 | 16 / 53 |
| Mr. Game & Watch | 31 / 35 | 40, hits 42-47 / 56 | 28 / 50 | 13 / 38 |
| Ness | 31 / 35 | 21, hits 24-36 / 56 | 28 / 50 | 15 / 38 |
| Peach | 31 / 33 | 7, hits 10-14 / 55 | 40 / 51 | 11 / 39 |
| Pichu, Pikachu | 31 / 33 | 19, hits 22-24 / 54 | 25 / 50 | 16 / 43 |
| Samus | 31 / 33 | 21, hits 24-27 / 55 | 37 / 49 | 12 / 44 |
| Sheik | 31 / 35 | 22, hits 25-34 / 55 | 40 / 50 | 15 / 58 |
| Yoshi | 31 / 34 | 16, hits 19-23 / 56 | 24 / 50 | 14 / 38 |
| Zelda | 31 / 33 | 24, hits 27-30 / 54 | 40 / 51 | 11 / 39 |

| From 100% | Getup | Attack | Roll | Jump |
|---|---|---|---|---|
| Bowser | 56 / 60 | 41, hits 44-48 / 70 | 60 / 80 | 18 / 48 |
| Captain Falcon, Ganondorf | 50 / 59 | 34, hits 37-40 / 69 | 55 / 79 | 19 / 54 |
| Donkey Kong | 56 / 60 | 34, hits 37-49 / 70 | 62 / 80 | 23 / 38 |
| Dr. Mario, Luigi, Mario | 56 / 60 | 37, hits 40-44 / 70 | 57 / 80 | 20 / 49 |
| Falco | 56 / 60 | 54, hits 57-59 / 70 | 63 / 80 | 20 / 58 |
| Fox | 56 / 60 | 54, hits 57-59 / 70 | 63 / 80 | 20 / 52 |
| Ice Climbers | 56 / 60 | 36, hits 39-42 / 70 | 57 / 80 | 20 / 48 |
| Jigglypuff, Kirby | 56 / 60 | 40, hits 43-59 / 70 | 54 / 80 | 18 / 48 |
| Link, Young Link | 56 / 60 | 47, hits 50-55 / 70 | 57 / 80 | 22 / 58 |
| Marth, Roy | 56 / 59 | 35, hits 38-41 / 69 | 57 / 79 | 19 / 58 |
| Mewtwo | 56 / 60 | 47, hits 50-52 / 70 | 75 / 80 | 22 / 68 |
| Mr. Game & Watch | 56 / 60 | 54, hits 55-59 / 70 | 57 / 80 | 18 / 48 |
| Ness | 56 / 60 | 37, hits 39-41 / 70 | 57 / 80 | 19 / 48 |
| Peach | 56 / 60 | 41, hits 44-47 / 70 | 65 / 80 | 21 / 49 |
| Pichu, Pikachu | 56 / 60 | 51, hits 54-59 / 70 | 71 / 80 | 27 / 54 |
| Samus | 56 / 59 | 35, hits 38-40 / 69 | 68 / 79 | 20 / 55 |
| Sheik | 56 / 60 | 54, hits 57-59 / 70 | 72 / 80 | 20 / 58 |
| Yoshi | 56 / 60 | 30, hits 33-37 / 70 | 70 / 80 | 26 / 48 |
| Zelda | 56 / 60 | 31, hits 34-39 / 70 | 65 / 80 | 21 / 49 |

- **A jump** is one fuse for both halves: getting off the ledge, which is cyan, then the rise until they can attack or double jump, which is green. Landing on something first ends it.
- **Dropping from the ledge** has no fuse, since they can act right away.
- **Bowser's quick attack** hits while he still can't be hit, so it's magenta until 34.
- **The ledge's own invincibility** can still be running when they pick one. Its fuse sits above as usual, so if it runs longer than the option's own cyan, like on a fast jump, go by whichever ends last. The tint already does, but the option's fuse shows green there.
- **Going over 100%** in the middle of one changes nothing: the game picks the version when it starts.
- **Edgeguard's and Ledgechase's hit messages** don't use these. Ledgechase already shows which option you hit and how long it had been open.

## Throws

A throw shows a fuse over whoever's throwing, with the same colors: cyan for its 8 invincible frames, magenta while the throw itself would hit you (if you aren't the one being thrown), and green while you can hit them. It ends on the first frame they can act. Unlike the recoveries, it has no color over the character, since throws happen all the time. It used to show nothing, or a sliver of the invincibility. It's part of Recovery Punish Timing, so it has no setting of its own, and it's in both Gecko codes.

**How long a throw lasts goes by the weight of whoever's being thrown, and never their percent.** It takes its frames x their weight / 100, so Fox is stuck in his up throw for 21 frames on Pichu (55) and 45 on Bowser (117). Percent only changes how far they fly and how long they're in hitstun.

Some throws have a set speed and take the same time on everyone: Bowser's up; Falcon's, Ganondorf's, Link's and Young Link's forward, back and up; Fox's and Jigglypuff's forward and down; the Ice Climbers' forward and up; all of Kirby's, Peach's and Sheik's; Mewtwo's, Ness's and Zelda's down; and Pikachu's and Pichu's forward, up and down.

The throws' frames, and the ones they hit on, before the weight:

| Character | Forward | Back | Up | Down |
|---|---|---|---|---|
| Bowser | 60 | 40 | 70, hits 20-51 | 85, hits 47 |
| Captain Falcon, Ganondorf | 40, hits 11-17 | 50, hits 12-19 | 44, hits 11-28 | 40 |
| Donkey Kong | 20 | 40 | 44 | 60 |
| Dr. Mario, Luigi, Mario | 28 | 67 | 40 | 40 |
| Falco, Fox | 34, hits 10 | 39 | 39 | 44 |
| Ice Climbers | 50, hits 24-27 | 40 | 60, hits 25-30 | 50 |
| Jigglypuff | 36, hits 10 | 50 | 42 | 85, hits 10-12, 23-25, 36-38, 49-51, 62 |
| Kirby | 62 | 50 | 80 | 88, hits 56 |
| Link, Young Link | 40, hits 12-15 | 40, hits 11-15 | 50, hits 26 | 50, hits 22-23 |
| Marth, Roy | 32 | 45 | 45 | 43 |
| Mewtwo | 75 | 50 | 70 | 50, hits 15-24 |
| Mr. Game & Watch | 70 | 70 | 70 | 70 |
| Ness | 53 | 53 | 56 | 50, hits 10-29 |
| Peach | 34, hits 14 | 50, hits 20 | 50, hits 20-24 | 65 |
| Pichu, Pikachu | 44, hits 10-25 | 50 | 44, hits 14-19 | 48, hits 12-19 |
| Samus | 42 | 42 | 42 | 42 |
| Sheik | 48, hits 20-23 | 48, hits 15-19 | 58, hits 19-22 | 58, hits 31-35 |
| Yoshi | 40 | 44 | 44 | 44 |
| Zelda | 50 | 50 | 50 | 65, hits 24-25, 30-31, 36-37, 42-43 |

- **Fox's and Falco's lasers** during their throws are items, not part of the throw, so they aren't magenta.
- **Donkey Kong's forward throw** ends with them on his shoulder, when he can move. What he does from there has no fuse.
- **Kirby** is out of sight for a few frames of some of his throws. The fuse stays in Training Mode, and the Gecko codes hide it with him.

## Fox's up-B charge

The charge's fire doesn't hit from its first frame to its last: there are frames at the start, and more at the end before he launches, where he's on fire but has no hitbox. While a Fox charges, on the ground or in the air:

| Frames | Fox is | The fuse |
|---|---|---|
| 1-19 | **Green**: no hitbox, you can hit him | thin, green |
| 20-32 | **Magenta**: the fire hits, a hitbox every other frame (7 hits) | thick, magenta |
| 33-42 | **Green** again: no hitbox until he launches | thin, green |

On frame 43 he launches, and the flight's fuse takes over.

- **The tint** colors Fox himself: green while hitting him is safe, magenta while his fire would hit you back, cyan while he can't be hit. The gaps between the fire's hits are a frame each, too short to time, so it's one magenta window.
- **The fuse** floats over his head and shows the whole charge at once: the three windows side by side, each as long as it lasts, burning down from the left. A bright spark marks where it's burning now, and what's left of each window stays lit in its color. A dark backing shows the whole charge, so the burnt part still reads as a timeline. You can see how close the next window is before it starts, which a countdown can't show: a number that changes every frame is too fast to read, and by the time you react to the tint changing, the 10-frame end window is mostly gone.
- **Colorblind**: green and magenta, not green and red, so red-green colorblindness can still tell them apart. The windows also read without color: the fire's part of the fuse is twice as thick as the rest.
- **Invincible Fox**: while he's invincible or intangible (respawn invincibility, or ledge invincibility left after dropping from the ledge), he can't be hit, so he's cyan instead of green. His fire is still magenta, since it would still hit you. Both show over the Invincibility Overlay's and Invincibility Stoplight's colors, if they're on. His fuse stays green there, since it shows the charge's own windows, and the [invincibility fuse](#the-invincibility-fuse) above it shows when he can be hit again.

It's every Fox in the match, humans' and CPUs'. The fuse draws behind the fighters and items, so it never covers a character, with no depth test, so the stage never hides it. An invisible Fox (Techchase Training's Tech Invisibility) shows nothing. It's read from Fox's animation frame every frame, so hitlag freezes it and a savestate load needs nothing done. Falco's up-B charge has no hitbox at all, so his fuse is green until he launches.

An event's own tint for a fighter, like Highlight Dropped Invincibility's red or an escape or grab event's timing color, still shows over it.

## The invincibility fuse

Every character, Nana included, gets a cyan fuse for the invincibility they have left after grabbing the ledge or respawning. It floats just above where the recovery fuse goes, so using a recovery move partway through doesn't cut either one short.

- **By itself**, it's centered over the character and burns from left to right. The ledge's is 30 frames wide, the whole of its invincibility.
- **The respawn's** is 120 frames, so it burns through a 60-frame fuse twice. The first time, a spark crosses the fuse but it stays full: time is passing, and there's another pass to come. The second time it burns away, and they can be hit when it's gone. It starts when they leave the platform, since nothing counts down while they stand on it.
- **During a recovery**, it starts at the recovery fuse's spark, with the same width a frame, so its end sits right over the point in the move where they can be hit again. On the respawn's first pass, the end isn't that point yet.
- **Other invincibility** on the same two timers shows too, like a walljump's 14 frames. A throw's 8 are part of [the throw's own fuse](#throws).
- **No tint of its own**: without a recovery move only the fuse shows, so the Invincibility Overlay's and Invincibility Stoplight's colors stay visible.

A move's own invincibility, a roll's or a spotdodge's isn't on this fuse. It's read from the game's two timers every frame, so a savestate load needs nothing done. They keep running in hitlag, so the fuse does too.

## Known limits

- **The cyan tint, the invincibility fuse, the teleports, Fox's and Falco's flights and side-Bs, the single-move up-Bs, Peach's, Ness's, Pikachu's, Pichu's, Kirby's, the Ice Climbers', Luigi's, Falcon's, Ganondorf's, Pikachu's, Pichu's, Peach's and Yoshi's side-Bs, Rollout, the drifting and spinning side-Bs, air dodges, Yoshi's double jump, the down-Bs, the grapples and the ledge options (T14) haven't been checked in Dolphin yet.** They pass the emulator tests. The least certain part is the first frame of Sheik's explosion, which comes from the move's code and could be a frame off.
- **The fuse's height** (18 units over his feet) is a guess at clearing the flames; it's `FUSE_LIFT` in [src/recovery_punish.h](../src/recovery_punish.h).
- **Turning it on from a pause menu** shows the fuse at once, and the tint once the game runs again.
- **In Ledgedash with infinite ledge invincibility**, the fuse stays full while you hang there, since the event keeps refilling the timer.
- **Only these moves.** What was left out, and why, is in [notes/RECOVERY-PUNISH-TODO.md](../notes/RECOVERY-PUNISH-TODO.md).
