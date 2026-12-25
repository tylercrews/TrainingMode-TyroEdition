# Boost Grab Overlay

**Boost Grab Overlay** is a global On/Off on the Global Overlays & Gameplay page, in the left column under Run Turnaround. It's Off by default, and saved. The Training Lab has it too, in its global visuals menu. The [Boost Grab Overlay](../slippi-gecko-codes/boost-grab-overlay/README.md) Slippi Gecko code shows the same thing in any match, from the same code ([src/boost_grab.h](../src/boost_grab.h)).

It flashes the character by how their boost grab went, with the same pulse as Run Turnaround's red:

| Color | What happened |
| --- | --- |
| Yellow | Boost grab on the 1st frame, the worst one |
| Green | 2nd frame |
| Cyan | 3rd frame, the best one |
| Red, in a dash attack | Too late: you pressed shield or grab after the window closed |
| Red, in a dash grab | Too early: shield came with or just before A, so you got a regular dash grab |

A boost grab's color lasts the whole grab. The late red starts on the frame you press and lasts until the dash attack ends. The colors match the Boost Grab OSD's.

It's for everyone in the match, CPUs too. The Actionable Yellow>Green overlay shows over it, and it shows over the Invincibility Overlay, the Stoplight and the recovery and smash timing tints.

## Why too early is on the dash grab

Pressing too early never gets you a dash attack to flash, since the game gives you the grab instead:

- **Shield and A on the same frame** of a dash or run is a dash grab (`800D8A38`).
- **Shield, then A up to 3 frames later** starts to shield, then dash grabs out of it (`800D8B9C`).
- **Z** is shield and A in one button, so in a dash or run it's a dash grab by itself.

So the dash grab is what flashes. That means a dash grab you do on purpose with shield and A flashes red too, since the inputs are the same. One with just Z doesn't, unless you also press A on that frame or in the 3 after it, which is what a boost grab with Z looks like when Z comes first. For that it reads the buttons on your controller, since the game counts Z as an A press. A CPU has no controller to read, and neither does the second Ice Climber, so a Z grab of theirs never flashes.

## The window

A dash attack sets a timer to 3 on its first frame (`8008B584`, from `PlCo.dat`'s `0x68`). On each frame after that, its interrupt check (`800D8AE0`) turns it into a dash grab if shield is held and the timer isn't 0, or else takes 1 off. L, R, a light press and Z all count as shield. So there are 3 frames to boost grab on: the first 3 after the frame you press A.

Hitlag holds the timer and the flash. If you press shield during hitlag after the window has closed, it counts as late.
