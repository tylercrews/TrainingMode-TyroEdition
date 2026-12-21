# Recovery Punish Timing (Beta)

**Recovery Punish Timing (Beta)** is a global On/Off on the Global Overlays & Gameplay page, the left column's last row, under Knockback Trajectory. Edgeguard Training has a row for it too, under CPU Up-B Overlay, and both set the same saved setting. It's Off by default.

It's for learning when you can hit a character out of its recovery without its recovery hitting you back. So far it covers one recovery, Fox's up-B, the move the [Fox Up-B Fuse](../slippi-gecko-codes/fox-up-b-fuse/README.md) Slippi Gecko code shows in any match. Both draw the same thing, from the same code ([src/recovery_punish.h](../src/recovery_punish.h)).

## Fox's up-B

The charge's fire doesn't hit from its first frame to its last: there are frames at the start, and more at the end before he launches, where he's on fire but has no hitbox. While a Fox charges, on the ground or in the air, for its 43 frames:

| Frames | Fox is | The fuse |
|---|---|---|
| 1-20 | **Green**: no hitbox, you can hit him | thin, green |
| 21-33 | **Magenta**: the fire hits, a hitbox every other frame (7 hits) | thick, magenta |
| 34-43 | **Green** again: no hitbox until he launches | thin, green |

On the 44th frame he launches, and it's gone.

- **The tint** colors Fox himself: green while hitting him is safe, magenta while his fire would hit you back. The gaps between the fire's hits are a frame each, too short to time, so it's one magenta window.
- **The fuse** floats over his head and shows the whole charge at once: the three windows side by side, each as long as it lasts, burning down from the left. A bright spark marks where it's burning now, and what's left of each window stays lit in its color. A dark backing shows the whole charge, so the burnt part still reads as a timeline. You can see how close the next window is before it starts, which a countdown can't show: a number that changes every frame is too fast to read, and by the time you react to the tint changing, the 10-frame end window is mostly gone.
- **Colorblind**: green and magenta, not green and red, so red-green colorblindness can still tell them apart. The windows also read without color: the fire's part of the fuse is twice as thick as the rest.
- **Invincible Fox**: while he's invincible or intangible (respawn invincibility, or ledge invincibility left after dropping from the ledge), he can't be hit, so he isn't green. The Invincibility Overlay's and Invincibility Stoplight's colors show instead, if they're on. His fire is still magenta, over them.

It's every Fox in the match, humans' and CPUs'. The fuse draws behind the fighters and items, so it never covers a character, with no depth test, so the stage never hides it. An invisible Fox (Techchase Training's Tech Invisibility) shows nothing. It's read from Fox's animation frame every frame, so hitlag freezes it and a savestate load needs nothing done. Falco's up-B charge has no hitbox at all, so it isn't covered.

An event's own tint for a fighter, like Highlight Dropped Invincibility's red or an escape or grab event's timing color, still shows over it.

## Known limits

- **Untested in Dolphin.** It passes the emulator tests (the Gecko code's, and [tests/test_recovery_punish.py](../tests/test_recovery_punish.py) and `RecoveryPunishTintTests` for Training Mode's), but hasn't been run in the real game yet.
- **The fuse's height** (18 units over his feet) is a guess at clearing the flames; it's `FUSE_LIFT` in [src/recovery_punish.h](../src/recovery_punish.h).
- **Its row's text** on the Global Settings page is smaller than the others', so the whole name fits the column. How much smaller was estimated from the rows that fit, not measured in the game.
- **Turning it on from a pause menu** shows the fuse at once, and the tint once the game runs again.
- **Only Fox's up-B** so far. Other recoveries with startup that can be hit (Sheik's, Samus's and Peach's up-Bs, the Ice Climbers' side-B) are on the README's list of things to investigate.
