# Smash Attack Timing

**Smash Attack Timing** is a global On/Off on the Global Overlays & Gameplay page, under Recovery Punish Timing at the top of the right column. It's Off by default, and saved. The [Smash Attack Timing](../slippi-gecko-codes/smash-attack-timing/README.md) Slippi Gecko code shows the same thing in any match, from the same code ([src/smash_timing.h](../src/smash_timing.h)).

It's for learning when a smash attack hits and how long you have to punish it. It's [Recovery Punish Timing](RECOVERY-PUNISH-TIMING.md)'s tint and fuse, for every character's smash attacks. During one, the character is:

- **Green** while it's safe to hit
- **Magenta** while a hitbox is out that would hit you back
- **Cyan** while it can't be hit, from ledge or respawn invincibility it has left

The fuse over them shows the whole smash and burns down from the left: thick and magenta where it hits, thin and green where it doesn't. **It ends on the first frame they can act**, so the green after the last hit is how long you have.

- **Charging** holds the fuse where it is, since the game holds the animation still. They're green the whole time, and nothing shows when they'll let go. It's 60 frames at most.
- **Ness's yo-yos** hit while they charge, so he's magenta while he holds one.
- **Link's and Young Link's second forward smash** starts a fuse of its own when they press A again. The first one's fuse shows how long they're stuck if they don't, but they can swing again before it ends.
- **Gaps of 3 frames or less** between hits are too short to use, so they're one magenta window, like Peach's down smash.
- **Aiming a forward smash** up or down doesn't change its frames.
- **The Ice Climbers** each get their own fuse.
- Smash attacks with an item, like a beam sword, don't show.

With Recovery Punish Timing on too, each shows its own moves, and its invincibility fuse lines up over the smash's as it does over a recovery's.

## The frames

Frames count as frame data usually does: Fox's up smash hits on frame 7. "Acts" is the first frame they can do something else.

| Character | Forward hits | Acts | Up hits | Acts | Down hits | Acts |
|---|---|---|---|---|---|---|
| Bowser | 29-33 | 66 | 16-21, 30 | 53 | 14-32 | 68 |
| Captain Falcon | 18-21 | 60 | 21-22, 27-28 | 40 | 19-22, 29-32 | 45 |
| Donkey Kong | 22-23 | 55 | 14-16 | 54 | 10-13 | 56 |
| Dr. Mario | 12-16 | 42 | 9-11 | 40 | 5-6, 14-15 | 38 |
| Falco | 12-21 | 40 | 7-15 | 44 | 6-10 | 46 |
| Fox | 12-22 | 40 | 7-17 | 42 | 6-10 | 46 |
| Ganondorf | 20-24 | 60 | 21-29 | 40 | 19-22, 29-32 | 47 |
| Ice Climbers | 13-14 | 47 | 14-18 | 44 | 6-11 | 36 |
| Jigglypuff | 12-20 | 45 | 7-10 | 45 | 9-10 | 48 |
| Kirby | 13-21 | 50 | 13-23 | 50 | 7-22 | 50 |
| Link | 15-18 | 50 | 11-15, 26-28, 41-43 | 52 | 9-11, 21-23 | 42 |
| Link, second forward smash | 10-13 | 50 | | | | |
| Luigi | 12-13 | 42 | 9-11 | 40 | 5-6, 14-15 | 38 |
| Mario | 12-16 | 42 | 9-11 | 40 | 5-6, 14 | 38 |
| Marth | 10-13 | 48 | 13-16 | 46 | 5-7, 20-22 | 62 |
| Mewtwo | 18-19 | 52 | 9-34 | 70 | 20-21 | 38 |
| Mr. Game & Watch | 13-33 | 42 | 24-28 | 40 | 15-19 | 35 |
| Ness | 16-17 | 50 | 12-31 | 49 | 12-31 | 59 |
| Peach | 15-18 | 40 | 13-22 | 45 | 5-22 | 40 |
| Pichu | 16-33 | 50 | 9-11 | 41 | 7-13 | 51 |
| Pikachu | 16-23 | 50 | 8-17 | 41 | 7-25 | 51 |
| Roy | 12-14 | 54 | 15-24 | 46 | 6-8, 23-25 | 72 |
| Samus | 10-13 | 44 | 12-29 | 58 | 6-8, 14-16 | 45 |
| Sheik | 12, 27-29 | 46 | 12-16 | 40 | 5-9, 16-24 | 46 |
| Yoshi | 14-16 | 44 | 11-15 | 40 | 6-8, 21-22 | 50 |
| Young Link | 15-17 | 50 | 11-14, 26-28, 40-44 | 52 | 9-11, 21-23 | 42 |
| Young Link, second forward smash | 10-13 | 40 | | | | |
| Zelda | 16-24 | 40 | 5-15, 24-34 | 51 | 4-7, 13-16 | 32 |

`python scripts/smash_timing.py` reads them from the ISO: the hitboxes and the interrupt (IASA) frame from each smash's script, or the animation's length for one without an interrupt.

## Known limits

- **It hasn't been checked in Dolphin yet.** It passes the emulator tests.
- **The fuse's height**, 18 units over their feet, is Recovery Punish Timing's (`FUSE_LIFT`). Tall characters and up smashes can cover it, since it draws behind them.
- **Partial invincibility** isn't shown, where only one part of the body, like the head, can't be hit.
- **Turning it on from a pause menu** shows the fuse at once, and the tint once the game runs again.
