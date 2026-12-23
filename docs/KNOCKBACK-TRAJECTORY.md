# Knockback Trajectory

**Knockback Trajectory** is a global On/Off on the Global Overlays & Gameplay page, in the left column under Techchase Distances. It's Off by default, and saved. Edgeguard Training has a row for it too, under Customize Knockback, and both set the same thing.

When a hit launches a fighter, it draws where the knockback carries that fighter, from the frame hitlag ends to where the knockback runs out:

- **Magenta** while the fighter can't act: the frames of hitstun it's still in. This is the knockback it's stuck with whatever it does.
- **Red** from the frame it can act on, for where the knockback keeps carrying it if it doesn't act. Acting (an aerial, a jump, an air dodge) changes the flight, so once it acts the line goes away.
- **An X** where a tumbling fighter would land in a knockdown, unless it techs. A fighter tumbles when the hit's knockback is strong enough (80 or more), or when a throw makes it tumble. A hit too weak for that only lands, so its line ends on the floor with no X.
- **A little circle around a ledge** the fighter would grab on the way. The line ends where it is when it grabs, and there's no X. See [Grabbing a ledge](#grabbing-a-ledge) for when that is.
- **Bounces.** A tumbling fighter that hits a wall or a ceiling hard enough bounces off it, as the game does, and the line follows the bounce. It doesn't bounce off the same kind of surface twice in a row, so a second wall stops it there.
- **Blast zones.** The line ends where it crosses one, where the fighter is KO'd.

It's drawn for every fighter, humans and CPUs (Nana too), from the fighter's feet (the bottom of its collision box, the point that lands). It's behind the fighters and items, so it never covers a character, with no depth test, so the stage never hides it. An invisible fighter (Techchase Training's Tech Invisibility) shows nothing. The line is worked out again every frame from where the fighter is and how fast it's going, so after a bounce, a hit or a savestate load it's right again on the next frame.

A [Slippi Gecko code](../slippi-gecko-codes/knockback-trajectory/README.md) draws the same in any match, netplay and replays included.

## How DI works

DI isn't read when the hit connects. Hitlag freezes both fighters first, and the game reads the sticks on the frame hitlag ends:

- **DI** (directional influence) turns the knockback's direction toward the side you hold the control stick, by up to 18 degrees. How much depends on how far across the launch the stick reaches, squared: all the way out straight across turns it the full 18 degrees, all the way out at 45 degrees to the launch half that, halfway out straight across a quarter, and along the launch, toward it or away from it, not at all. DI only changes the knockback's direction, never its speed.
- **ASDI** (automatic smash DI) moves you 3 units in the direction of the C-stick if it's pushed, or else of the control stick if it's at least 70% of the way out. It moves where you are, not where you're going.
- **SDI** (smash DI) moves you 6 units in the direction of each new control stick push during hitlag, for a push at least 70% of the way out within 4 frames of moving it. You can do it again and again through the whole hitlag.
- Holding L or R does nothing in vanilla Melee: the game scales the knockback by a setting that's 1.0.

So what counts is the stick on hitlag's last frame. By the time the line shows up, the game has already turned the knockback and moved you, so the line never reads a stick, and it's right for any DI, a human's or a CPU's. During hitlag there's no line, since the DI isn't in yet.

## Grabbing a ledge

A fighter that's just been launched can't grab a ledge, even once hitstun is over. It can once the game puts it in its tumble (or in a normal fall, after a hit too weak to tumble):

- That happens when hitstun is over **and** its launch animation has ended. The launch animation is 29 or 30 frames for most characters, 39 or 40 for Peach, Zelda and Bowser, and 60 for Kirby and Jigglypuff. Launched nearly straight up, it's 60, or 84 for Kirby and Jigglypuff. So a light hit that sends a fighter past the ledge often won't let it grab, though its line goes right by.
- The spinning launch (DamageFlyRoll) is the exception: only hitstun has to be over.
- After a bounce off a wall it's that animation instead, 30 to 50 frames.

From then on, it grabs the first ledge inside its grab box if it's **moving down** and **facing the ledge**. A launch doesn't turn a fighter around, so one hit from the stage side usually faces the stage, and a bounce turns it the way it flies off. A ledge that someone's already hanging from can't be grabbed, and neither can one right after letting go of a ledge, so there's no circle for those. **Holding down** also refuses the grab: the circle is for a fighter that isn't.

A fighter that's stopped by the wall under a ledge keeps falling along it and can still grab, so the line follows it down if it does.

The circle can come and go as the flight changes, like when someone lets go of the ledge, since it's worked out again every frame.

## Known limits

- **No input after hitstun.** The red part is the flight if the fighter does nothing. It doesn't fast fall, drift or act, and the ledge circle is for a fighter that isn't holding down.
- **Only as far as the knockback goes.** The line ends where the knockback runs out, so a ledge it would reach after that has no circle yet.
- **The collision box as it is now.** The game reshapes it from the animation every frame, so a landing or a ledge grab far ahead can be a little off, and it gets closer as it comes.
- **Ground slides.** A hit that keeps a fighter on the ground slides it along the floor, and there's no line for that. The line starts once the fighter is in the air.
- **Platforms.** A tumbling fighter lands on a platform like any floor, which is right unless something drops it through.
- **No wind, no moving stage parts** beyond where the stage's lines are on the frame it's drawn.
