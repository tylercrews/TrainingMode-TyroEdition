# Crouch Cancel Training

Select **General Tech → Crouch Cancel Training** (the last event), or find it in All Events. The CPU hits you with one hitbox of one move, spaced so that's the part that connects, or with all of a move that hits several times, at the last percent a crouch cancel holds up against it. Crouch, take the hit, and punish before the CPU can shield. Then it sets up again. Source: [src/crouchcancel.c](../src/crouchcancel.c). How crouch canceling works, and every percent, are in [the crouch cancel note](../notes/frame-curiosities/CROUCH-CANCEL.md).

Pick any two characters and any legal stage. It takes place around the center of the stage, or off to a side when an aerial or a special would land on a platform or run off the edge.

| D-pad | Does |
| --- | --- |
| Left / Right | Puts you on that side |
| Up / Down | Changes your percent by 1 (hold for more), so you can see how the hit changes past its limit |

## An attempt

1. You and the CPU stand as far apart as the hit needs. Yours is the **Percent** setting's, and the CPU's is 0%.
2. The CPU attacks after a random wait, 45 to 110 frames, whether you're crouching or not. It waits for you to be on the ground, and keeps its distance if you move. If there's no level floor for it, or its move would land on a platform or run off the edge, you both start over from where you were set up.
3. It shields on the first frame it can, so a hit or a grab has to land before that. It L-cancels every aerial, so that's right after the landing lag. For an up-B that's after the helpless fall and its landing.
4. The result stays up until the next attack.

Every attempt's move is fresh, so staling never changes a percent, and your shield is full.

## What it shows

At the top is the hit, then your percent and how far that is from the limit, like "64% (Last Standing +2)". Under them:

- **What the hit did:** Stayed standing, Knocked down (teched or not) or Popped up. It says so if you weren't crouching, if you shielded it, or if another part of the move is what hit you. For a move that hits several times it's how the last one left you, with how many landed, like "Stayed standing, 3 hits".
- **The punish:** "Punished: 4 frames to spare" in green is a hit or grab that landed with 4 frames left before the CPU could have a shield up. "Late by 3 frames" in red is one after that, since a late grab still beats a shield. "No punish possible" means the CPU could act before you could. Hitting it in its hop, before the aerial's out, is "You hit it before it attacked".

On the right, as the hitlag ended, which is when DI and the pull to the floor count:

| Row | Is |
| --- | --- |
| Crouching | Whether you were crouching when it hit |
| Stick | How many degrees off straight down it was |
| C-Stick | The same for the C-stick, which does the pull in the stick's place |
| Head Start | How many frames you could act before the CPU could shield |

## The menu

- **Change Characters/Stage:** both characters and the stage at once.
- **Move Selection** (saved): every hit the CPU has, with your character's percents. The one in use is green, and the gray ones aren't ready, with the reason at the bottom. **Good DI** and **Bad DI** are the last percent it leaves you standing at, DIing straight down and with the worst DI that still crouches. **Knockdown** is the last percent it only knocks you down at. Left and right go a page at a time, and holding R scrolls faster. It goes back to the first hit when the CPU is someone else.
- **Percent** (saved): **Last Standing**, the last percent that hit leaves you standing at, or **Last Knockdown**, the last one that only knocks you down, so tech and then punish. Both are with good DI. A hit that never gets that far starts you at 100%, and one that's always past it at 0%.
- **Help** and **Exit.**

## Which hits are ready

Every jab, tilt, smash, dash attack and aerial, including the aerials that hit as they land, and most specials: on the ground or out of a hop, fully charged, and every swing of Dancing Blade and Double-Edge Dance that can be the first to reach you.

The rest are listed, so a saved pick never moves. The specials still to come:

- the ones that need a hit or a grab first: Raptor Boost, Gerudo Dragon, Koopa Klaw, Counter
- the rolling ones, Rollout and Egg Roll
- the ones with something else on the screen: Sheik's chain, PK Thunder on Ness himself, Pikachu's and Pichu's bolt landing on them, and Nana's hits
- the second halves of Quick Attack and Farore's Wind

Then projectiles.

Some can't be done against some characters:

- **It can't reach your crouch.** Marth's up smash tipper goes over a crouching Fox.
- **It always lands before it comes out.** Ganondorf's air Warlock Punch takes 70 frames, longer than he can stay up even with a double jump.
- **Another part of the move always hits you first,** wherever you stand.
- **The move hits you again after this one,** wherever you stand, and it doesn't do it to enough of the cast to be a row of its own (see below).
- Ness's up and down smashes are his yo-yo, which needs its own spacing.

## Moves that hit several times

Drills, rapid jabs, multi-hit smashes and the like are one row, called "all hits". It spaces you where the most of them land, and the percents are for after the whole thing: the last one you're still standing at when it's over.

- **Usually only the first hit is crouch canceled.** The rest find you in hitstun, unless one leaves you on the ground long enough to crouch again. That's why these run out sooner than their hits would one at a time, and some never leave you standing at all.
- **The worst DI is worse here.** It's held through every hit, so it can also carry you into more of the move, or out of it.
- **Peach's down smash and Sheik's down smash have two rows,** for their first and last hits. Sheik's last one is on the other side, behind her, where only it reaches. Every spin of Peach's reaches equally far, so for her last hit you're near the end of her range and the first four spins don't hit you, which can't happen in a real game.
- **A move is only one row if it lands at least twice on half of the characters it reaches.** Otherwise its hits are on their own, like Falcon's neutral air.
- **Rapid jabs** go around once and stop, as they do when you press A just enough to start one.
- **Fire Fox's charge** counts its launch too, if that reaches you.

## How it works

- **The percents** are worked out when the event starts, with the game's own knockback on your character ([src/crouch_cancel.h](../src/crouch_cancel.h)). `tests/test_crouchcancel.py` checks them against all 35,126 cells of the crouch cancel table.
- **Hits that freeze you for 10 frames or more** have percents of their own, since the table's are too high for them. Leaving the ground keeps your feet's collision on the floor for 10 frames, and that much hitlag uses them all up, so the pull down can miss the floor. So far that's Pikachu's forward smash, Pikachu's and Pichu's full Skull Bash, Ganondorf's down air and Roy's full Flare Blade. Ganondorf's down air never just knocks most of the cast down: it goes straight from standing to popped up. Like whole moves, they're worked out ahead of time with the game's own code.
- **The distances** are in [src/crouch_cancel_hits.h](../src/crouch_cancel_hits.h), which `python -I scripts/crouch_cancel_spacing.py --write` makes from `melee.iso`. It poses each attack frame by frame against each character's crouch and finds where that hitbox touches first, on every frame of the crouch's animation. The two of you don't push each other apart until the hit lands.
- **Whole moves' percents** can't be worked out as the event starts, since each hit depends on where the last one left you. [scripts/crouch_cancel_whole.py](../scripts/crouch_cancel_whole.py) runs the game's own damage, landing and crouch code on your character through every hit of the move, at each percent, and they're kept in the same file as the distances.
- **The CPU's shield.** The same script reads each move's first interruptible frame. Jab 1, jab 2 and down tilt (and Mr. Game & Watch's own versions) can't go straight into a shield in Melee, only into things like a crouch, so the CPU crouches for a frame and shields on the next. It holds L from 8 frames before, so it never powershields.
- **Aerials** are done with the buttons a person would press: a jump, the C-stick (or A for a neutral air), a fast fall and an L-cancel. The CPU hops straight up, so the distance is the only thing that changes with your character. The same script tries every frame to start and fast fall on, and picks the timing that lands the hit on the most characters, with the least time between the hit and the landing. It's a short hop unless only a full hop can do it.
- **Specials** are done with the buttons a person would press: usually one B, from the ground if it can be. If a hit can't reach enough characters from there, or only happens in the air, the CPU hops first. It holds B for a full charge, and presses it again for the later swings of a Dancing Blade. The script runs each one in the game's own code, from the first press to the frame it can shield, to know where the CPU is on every frame and how long you have. Fox and Falco aim their up-Bs straight ahead along the ground. Donkey Kong's full Giant Punch is already wound up.
- **Double jumps.** Falcon's air Falcon Punch and the last hits of Mario's, Dr. Mario's and Luigi's air down-Bs only come out in time from one.
- **Judge and Green Missile** always come out as the hit you picked: that number, or a misfire or not. Yours stay random.
- **Skull Bash and Green Missile** stop when they hit you, so you have less time than on a whiff. The CPU can fly off the stage if you dodge one, and then it starts over.
- **Roy's late up-B hit on Battlefield** is the only one where the CPU lands on a platform. It shields from up there, so practice that one on another stage.
- **Mr. Game & Watch's neutral, back and up airs can't be L-cancelled** in Melee, so you get their whole landing lag to punish.
- **Link's and Young Link's down airs** bounce off you, so their landing comes later than it would have. The early hit isn't ready, because the late one always hits you after it.
- **Dash attacks** start from standing, without the dash before them.
- **As the CPU, Popo is alone,** so Nana can't hit you.
