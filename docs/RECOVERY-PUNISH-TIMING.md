# Recovery Punish Timing

**Recovery Punish Timing** is a global On/Off on the Global Overlays & Gameplay page, the left column's last row, under Knockback Trajectory. Edgeguard Training has a row for it too, under CPU Up-B Overlay, and both set the same saved setting. It's Off by default.

It's for learning when you can hit a character out of its recovery without its recovery hitting you back. So far it covers one recovery, Fox's up-B, the move the [Fox Up-B Fuse](../slippi-gecko-codes/fox-up-b-fuse/README.md) Slippi Gecko code shows in any match. Both draw the same thing, from the same code ([src/recovery_punish.h](../src/recovery_punish.h)).

## Fox's up-B

The charge's fire doesn't hit from its first frame to its last: there are frames at the start, and more at the end before he launches, where he's on fire but has no hitbox. While a Fox charges, on the ground or in the air:

| Frames | Fox is | The fuse |
|---|---|---|
| 1-19 | **Green**: no hitbox, you can hit him | thin, green |
| 20-32 | **Magenta**: the fire hits, a hitbox every other frame (7 hits) | thick, magenta |
| 33-42 | **Green** again: no hitbox until he launches | thin, green |

On frame 43 he launches, and it's gone.

- **The tint** colors Fox himself: green while hitting him is safe, magenta while his fire would hit you back, cyan while he can't be hit. The gaps between the fire's hits are a frame each, too short to time, so it's one magenta window.
- **The fuse** floats over his head and shows the whole charge at once: the three windows side by side, each as long as it lasts, burning down from the left. A bright spark marks where it's burning now, and what's left of each window stays lit in its color. A dark backing shows the whole charge, so the burnt part still reads as a timeline. You can see how close the next window is before it starts, which a countdown can't show: a number that changes every frame is too fast to read, and by the time you react to the tint changing, the 10-frame end window is mostly gone.
- **Colorblind**: green and magenta, not green and red, so red-green colorblindness can still tell them apart. The windows also read without color: the fire's part of the fuse is twice as thick as the rest.
- **Invincible Fox**: while he's invincible or intangible (respawn invincibility, or ledge invincibility left after dropping from the ledge), he can't be hit, so he's cyan instead of green. His fire is still magenta, since it would still hit you. Both show over the Invincibility Overlay's and Invincibility Stoplight's colors, if they're on. The fuse stays green there, since it shows the charge's own windows.

It's every Fox in the match, humans' and CPUs'. The fuse draws behind the fighters and items, so it never covers a character, with no depth test, so the stage never hides it. An invisible Fox (Techchase Training's Tech Invisibility) shows nothing. It's read from Fox's animation frame every frame, so hitlag freezes it and a savestate load needs nothing done. Falco's up-B charge has no hitbox at all, so it isn't covered.

An event's own tint for a fighter, like Highlight Dropped Invincibility's red or an escape or grab event's timing color, still shows over it.

## Known limits

- **The cyan tint (T14) hasn't been checked in Dolphin yet.** It passes the emulator tests.
- **The fuse's height** (18 units over his feet) is a guess at clearing the flames; it's `FUSE_LIFT` in [src/recovery_punish.h](../src/recovery_punish.h).
- **Turning it on from a pause menu** shows the fuse at once, and the tint once the game runs again.
- **Only Fox's up-B** so far. The rest of the cast's recoveries, with their frames, are being worked through in [notes/RECOVERY-PUNISH-TODO.md](../notes/RECOVERY-PUNISH-TODO.md).
