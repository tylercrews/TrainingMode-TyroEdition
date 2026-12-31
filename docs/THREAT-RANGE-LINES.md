# Threat Range Lines

**Threat Range Lines** are three global settings on the Global Overlays & Gameplay page, in the left column under Invincibility Stoplight, one for each whose lines they draw:

- **Threat Lines (You)** draws yours: the human player on the lowest port, or online the local player. Seeing only your own range shows how you want to approach.
- **Threat Lines (Team)** (T13) draws your teammates': everyone else on your team in a teams match, humans and CPUs. Outside a teams match there are none.
- **Threat Lines (Opps)** draws everyone else's: the CPUs you're practicing against, and any other human who isn't on your team. Seeing their ranges is for footsies. With no human player at all, everyone's an opponent.

With all three On, every fighter gets them. Lines for more than one fighter are hard to tell apart where they cross, which is why the settings split them by whose they are. Until T13 there were only (You), for every human player, and (Opps), for the CPUs, so in doubles your teammate's lines showed with yours, and a second human's counted as yours. All three are also in the Training Lab's Global Settings, at the end. They're Off by default and saved, and the Lab and the page change the same settings.

**Each line has its own On/Off** too (T13), on the **Line Colors & Threat Lines** page, beside its [color](#line-colors): Threat Dash, Threat Short Hop, Threat Full Hop, Threat Wavedash, Threat Wavedash Drift (T14) and Threat Drop-Through. They're On by default and saved, and they apply to everyone's lines, so turning the dash off, say, shows the wavedash it covers. They're not in the Lab.

[Slippi Gecko codes](../slippi-gecko-codes/threat-range-lines/README.md) draw the same lines in vanilla Melee, netplay and replays: one for your character (online, only yours), one for your teammates', one for your opponents' (everyone else's) and one for every character, each with every line or with one line on its own.

They draw colored lines on the floors around a fighter, as far as its burst movement reaches on each. Every line has a black outline, so it shows whatever its color, on a bright stage like Dream Land or a dark one like Battlefield. The colors here are the defaults: each line takes its color from the [line colors](#line-colors) on the Line Colors & Threat Lines page, which the Hop Peak Lines and Double Jump Height share:

| Line | Color | Where |
| --- | --- | --- |
| Dash | Teal | The floor it's standing on |
| Short hop out of a dash | Sky Blue | Every floor it can land on |
| Full hop out of a dash | Gray | Every floor it can land on |
| Wavedash in place, at the shallowest angle | Lavender | Just under the floor it's standing on |
| Wavedash drift: how far that wavedash keeps sliding once it can act (T14) | Yellow, fainter | The same, on from the wavedash's end |
| Drop through the platform it's standing on | Blue | The floors below that platform |

In a run they switch to what the fighter can do out of the run, from where it is, at the speed it's running (see [In a run](#in-a-run)):

| Line | Color | Where |
| --- | --- | --- |
| Short hop | Sky Blue | Every floor it can land on |
| Wavedash at the shallowest angle | Lavender | Just under the floor it's running on |
| Wavedash drift | Yellow, fainter | The same, past both of the wavedash's ends |

A run had a third line, a short or full hop and a double jump, in red. It wasn't needed in a run, so it's commented out in `ThreatLines_PlanRun`, with its model and the table's double jump columns kept below in case it comes back.

In a dash the dash line's back half follows the fighter and its front half only reaches where the dash ends, while the rest follow the fighter the same way, showing what it can do out of the dash at the speed it's going (see [In a dash](#in-a-dash)), so a jump late in a dash still lands inside them:

| Line | Color | Where |
| --- | --- | --- |
| Dash: behind the fighter, and ahead to where the dash ends | Teal | The floor it's dashing on |
| Short hop | Sky Blue | Every floor it can land on |
| Full hop | Gray | Every floor it can land on |
| Wavedash at the shallowest angle | Lavender | Just under the floor it's dashing on |
| Wavedash drift | Yellow, fainter | The same, past both of the wavedash's ends |

Each hop's line is a range, from its shortest landing (fast falling on the first frame it can, holding back) to its farthest (no fast fall, holding forward), so it shows where that hop can come down. It has a short tick down where it starts and a taller tick up where it ends, so where the ranges overlap you can still see where each one starts and stops. The dash, the drop and the wavedash in place start at the fighter and have only the end tick. Each line is mirrored behind the fighter, since a burst the other way covers the same ground. On each floor the farthest-reaching line is drawn first, so the shorter ones sit on top, and the ticks over every line. The dash line and its ticks are drawn last, over every fighter's other lines and ticks, so it always shows. The wavedash line sits just under its floor (0.75 units, about 4.5 pixels on Battlefield) and under the other lines, so it doesn't compete with the dash line for the same spot. The wavedash drift is on that same level, under the wavedash line, and see-through enough to stand back from the rest (alpha 170 of 255, where the others are 230).

Every port's main fighter can get them (not Nana: the Ice Climbers get Popo's), in every match, on every stage. Dead fighters, fighters on the revival platform and players who aren't in don't. Zelda's and Sheik's swap when they transform.

## Which floors

Every enabled floor line of the stage counts, read live from the game's collision each frame, so moving platforms and Pokémon Stadium's transformations are followed. A floor is one or more connected floor lines (each line's previous and next line); a wall between two floor lines splits them.

- **The floor the fighter stands on** gets the dash, a wavedash in place and the hops landing back on it.
- **Every other floor** gets the hops that can land on it: one as high as the fighter's floor shows the same ranges, one above shows them only if the hop gets that high, and one below shows how far the hop drifts on the longer fall.
- **The floors below a platform the fighter stands on** get the drop: crouching through it and drifting forward with no fast fall, out to where it lands.

A hop can't pass down through a platform in Melee (only a drop from crouching or shielding skips the platform it's on), so a floor doesn't show a line where a higher floor in between would catch the fighter first: one that's above the lower floor and below the hop's peak. That's why the main floor under a platform shows its hop lines only past the platform's edges, and a full hop that gets above the top platform skips the main floor under that too. The drop isn't caught by the platform it leaves, only by floors below it. The ranges are where the fighter can land on that floor's height. They don't follow a sloped floor's height along the way, which is a small difference on the legal stages.

## Where they go

- **On the ground** they're where the fighter stands, and move with it.
- **In the air nothing moves**: they stay where the fighter left the ground until it lands.
- **Landing** keeps them where they were through the landing lag, and puts them where the fighter stands once it can act again. That shows how far across them a wavedash or waveland slides. A wavedash usually lands on the frame it leaves the ground, so the lines never see it in the air, only jumpsquat and then the landing. Landing lag is:
  - **Landing** (a jump's) until its frame reaches the character's normal landing lag (`normal_landing_lag`), when `ftCo_Landing_IASA` takes actions.
  - **LandingFallSpecial** (a wavedash's, a waveland's or a special fall's) the same way if it allows actions (`state_var1`). A wavedash's doesn't, so it holds them to its end, when it becomes Wait.
  - **LandingAir** (an aerial's, L-canceled or not, and Mr. Game & Watch's own three, states 350 to 352) all the way through, since it takes no actions.
- **A dash** keeps the end of the dash line in front where the dash will take the fighter, its length past where the dash started, and the front half runs from the fighter to it, so it shrinks as the fighter goes, and once it's past the end there's no front half left, tick and all. The back half follows the fighter, whole, since it can dash back from wherever it is. The hops and the wavedash follow the fighter, in front only, each frame what it can do if it presses jump on the next one at the speed it has. A dash back is a new dash, and so is a dash again the same way (a foxtrot), which starts the Dash state's frames over (`state.frame`, kept in the anchor's `frame`): its front half is whole again from where the fighter is.
- **A run** (Run, RunDirect, RunBrake and TurnRun) switches to the run lines the moment it starts, and they follow the fighter: each frame they're what it can do if it presses jump on the next one, from where it is at the speed it has. In front only, the way it's moving (the way it faces if it's stopped), so TurnRun's lines point back the old way until its speed turns around. They shrink as RunBrake slows down.
- **Jumpsquat out of a dash or run** keeps holding them, and a jump or wavedash out of it keeps them too: the following lines where it pressed jump, which is where they're measured from, the dash line's back half with them. A dash's front half still starts at the fighter through jumpsquat.
- **Knockback and teching** (hitstun, tumble, the screw attack's spin, and every tech) hide them, and they stay hidden through the air after it until the fighter is on the ground again.
- **Anything else on the ground** (Wait, a turn, a crouch, a shield, a dash attack, or a landing that can act) puts whole lines where it stands again.

A fighter starting in the air (off the revival platform, after a savestate load, or with the setting just turned on) gets them once it's on the ground, and one starting in landing lag or a dash, where it stands. A savestate load places them again from where the fighter is. The ledge counts as the air: the lines stay where the fighter last stood.

## The distances

Every distance starts from standing still. The dash and the takeoff are [scripts/threat_ranges.py](../scripts/threat_ranges.py)'s, which walks the game's own movement code frame by frame in single precision, with each character's attributes and animations from the ISO. The flights are flown at run time by the same code the script's `fly()` mirrors, with the fighter's own attributes and a small per-character table for the rest.

- **The dash** is how far the initial dash goes before it would become a run, holding forward: the longest a dash dance's leg can be. A dash's first frame doesn't move (the initial speed comes in after that frame's movement), and holding forward it becomes Run on the frame the Dash script sets command variable 0, so it moves for one frame less than that.
- **The hops** come out of a dash, as early as gives the most momentum. Jumping on a later dash frame leaves the ground faster, until the speed stops growing: either it reaches the character's jump speed limit (`jump_h_max_velocity`), or the dash has reached its top speed. Each hop uses the **earliest dash frame that leaves the ground at the fastest speed any dash frame gives**. That's the dash's **second frame** for everyone but Captain Falcon (fourth) and Ganondorf (third). The second frame is the earliest there is: on the first frame, Wait's inputs are read with the jump checked before the dash, so pressing both is a standing jump, not one out of a dash. Jumpsquat then slides with ground friction (doubled above walking speed), and the hop leaves the ground at that speed times the ground-to-air multiplier plus the stick's push, held to the limit.
- **The flight** skips its first airborne frame's physics, as the game does. Each frame after, the stick is held forward (the farthest) or back (the shortest), with the game's drift. The farthest never fast falls. The shortest fast falls on the first frame it can, the frame after it starts falling. When JumpF ends and Fall starts, the speed is held to the character's air speed limit. No Peach float.
- **The wavedash in place** is a jump from standing, with no momentum, and an air dodge at the shallowest angle: the run's wavedash (see [In a run](#in-a-run)) at speed 0. Back goes as far as forward, so it's mirrored like the dash, out to where the fighter can act. It's how far you can wavedash without dashing first; Fox's goes 21.0, about as far as his dash.
- **The wavedash drift** (T14) starts there and ends where the slide stops by itself. A wavedash can act after its landing's 10 frames, but the fighter still has speed left, and Wait slows it down exactly as the landing did: ground friction, doubled above walking speed (`ft_80084F3C`). So do shielding, crouching, turning and jumpsquat, so a jump, a shield or a smash attack out of a wavedash starts from wherever along the yellow line it's pressed, and jumping carries what speed is left into the air. The less traction, the longer it is: Luigi slides 57.3 more units over 65 frames and the Ice Climbers 32.7 over 42, against Fox's 10.1 over 17 and Peach's 1.9 over 7. A move with its own ground speed or friction, like a dash, a grab or many attacks, ends it differently.
- **The drop** is Pass, from crouching on a platform: it starts falling at PlCo's drop speed (0.5 units a frame), with physics from its first frame, drifting forward with no fast fall.
- **Landing** is the frame the bottom of the fighter's collision box (ECB) comes down onto the floor's height. For the first 9 frames in the air the box's bottom is held at the feet. After that the flights use the bottom's average height above the feet over JumpF (from its 10th airborne frame to its end), and over Fall once it starts, from the table, instead of posing the box every frame. On the floor the fighter left, that lands within one frame of the full per-frame model (1.5 units at most, and exactly for most characters), which the tests check for every character.
- **Behind** is the mirror of in front. A hop drifting back can land behind where it started (Peach, Jigglypuff, Zelda, Luigi and many full hops): its range starts at the fighter.

Everything is in Melee units, measured from where the fighter stood to the landing point. The hops are their ranges (shortest–farthest), on the floor the fighter left and on a floor 27.2 above and below (Battlefield's side platforms). A — is a floor the line can't reach. WD is the wavedash in place, out to its end each way, and WD drift is where its slide stops, with how many frames that takes from when it can act. The drop is from a platform to a floor 27.2 below:

| Character | Dash | Jump on dash frame | SH | FH | WD | WD drift | SH up 27.2 | FH up 27.2 | Drop down 27.2 | SH down 27.2 | FH down 27.2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Mario | 13.5 (10 frames) | 2 | 27.9–45.9 | 29.4–63.5 | 22.7 | 35.0 (21 frames) | — | 30.0–48.7 | 0.0–12.0 | 30.5–60.1 | 23.1–77.3 |
| Fox | 21.8 (11 frames) | 2 | 22.4–37.6 | 22.2–53.4 | 21.0 | 31.1 (17 frames) | — | 23.6–42.5 | 0.0–8.5 | 23.5–49.3 | 16.2–61.4 |
| Captain Falcon | 32.1 (15 frames) | 4 | 44.4–74.3 | 49.8–96.4 | 20.5 | 25.3 (12 frames) | — | 49.0–84.1 | 0.0–10.3 | 48.6–87.5 | 47.2–106.5 |
| Donkey Kong | 22.4 (15 frames) | 2 | 31.8–48.1 | 38.6–71.1 | 20.5 | 27.1 (14 frames) | — | 37.5–58.1 | 0.0–7.6 | 36.8–61.1 | 36.4–82.1 |
| Kirby | 15.4 (12 frames) | 2 | 19.8–43.6 | 13.5–53.7 | 20.5 | 25.3 (12 frames) | — | — | 0.0–12.5 | 12.0–56.8 | 2.6–67.0 |
| Bowser | 16.2 (13 frames) | 2 | 15.1–29.1 | 7.5–45.1 | 22.7 | 32.6 (18 frames) | — | 14.0–33.9 | 0.0–10.0 | 11.8–40.3 | 0.0–57.1 |
| Link | 14.3 (12 frames) | 2 | 17.7–41.0 | 10.5–59.2 | 18.6 | 22.0 (9 frames) | — | 16.4–45.2 | 0.0–13.2 | 15.0–54.2 | 1.5–72.2 |
| Sheik | 10.8 (7 frames) | 2 | 20.7–40.9 | 14.4–49.7 | 20.5 | 27.1 (14 frames) | — | 20.0–40.1 | 0.0–11.1 | 16.0–50.5 | 8.0–60.1 |
| Ness | 16.8 (13 frames) | 2 | 18.5–39.0 | 3.8–61.3 | 22.7 | 33.3 (19 frames) | — | 14.5–46.5 | 0.0–12.8 | 12.1–53.0 | 0.0–75.3 |
| Peach | 18.2 (15 frames) | 2 | 3.6–49.7 | 0.0–69.5 | 18.3 | 20.2 (7 frames) | — | 2.5–47.5 | 0.0–18.3 | 0.0–70.6 | 0.0–90.4 |
| Ice Climbers (Popo) | 16.8 (13 frames) | 2 | 23.7–35.0 | 18.8–54.6 | 25.5 | 58.2 (42 frames) | — | 25.0–42.0 | 0.0–11.2 | 24.6–46.9 | 9.0–66.5 |
| Pikachu | 21.6 (13 frames) | 2 | 33.7–59.9 | 37.5–80.5 | 19.7 | 25.3 (12 frames) | — | 35.8–64.3 | 0.0–10.2 | 37.5–78.0 | 34.3–93.3 |
| Samus | 11.3 (8 frames) | 2 | 31.4–63.3 | 30.0–75.8 | 22.7 | 35.0 (21 frames) | — | 31.4–58.8 | 0.0–11.4 | 29.7–80.2 | 24.0–93.6 |
| Yoshi | 19.0 (13 frames) | 2 | 29.1–58.0 | 27.4–77.2 | 22.7 | 36.1 (22 frames) | — | 29.4–59.2 | 0.0–11.1 | 28.7–74.8 | 21.4–95.2 |
| Jigglypuff | 12.5 (12 frames) | 2 | 0.0–50.2 | 0.0–74.5 | 19.4 | 22.4 (9 frames) | — | — | 0.0–31.2 | 0.0–79.9 | 0.0–102.9 |
| Mewtwo | 23.8 (18 frames) | 2 | 25.8–50.4 | 19.3–80.4 | 24.9 | 51.9 (36 frames) | — | 25.6–57.6 | 0.0–13.8 | 24.3–72.0 | 6.3–103.2 |
| Luigi | 12.1 (10 frames) | 2 | 8.9–35.6 | 0.0–57.3 | 26.6 | 83.9 (65 frames) | — | 0.0–45.8 | 0.0–11.6 | 0.0–47.1 | 0.0–68.9 |
| Marth | 24.6 (15 frames) | 2 | 20.3–48.5 | 9.2–68.0 | 22.8 | 41.5 (26 frames) | — | 17.7–55.4 | 0.0–12.1 | 16.5–60.8 | 0.0–78.8 |
| Zelda | 15.4 (15 frames) | 2 | 4.6–47.5 | 0.0–63.6 | 18.3 | 20.2 (7 frames) | — | 4.6–42.7 | 0.0–15.8 | 0.0–66.5 | 0.0–81.7 |
| Young Link | 17.8 (12 frames) | 2 | 18.0–41.5 | 5.0–61.7 | 20.5 | 27.1 (14 frames) | — | 15.5–47.7 | 0.0–13.2 | 11.9–53.7 | 0.0–74.7 |
| Dr. Mario | 13.5 (10 frames) | 2 | 28.2–45.9 | 30.2–64.1 | 22.7 | 35.0 (21 frames) | — | 30.4–48.7 | 0.0–11.9 | 31.1–60.5 | 24.5–78.5 |
| Falco | 15.8 (11 frames) | 2 | 27.1–44.9 | 19.3–69.5 | 20.8 | 29.6 (16 frames) | — | 25.7–62.9 | 0.0–9.6 | 28.6–54.8 | 12.7–77.0 |
| Pichu | 20.6 (13 frames) | 2 | 32.6–58.4 | 35.8–78.6 | 18.6 | 22.0 (9 frames) | — | 34.6–61.3 | 0.0–10.2 | 36.1–76.1 | 31.0–91.3 |
| Mr. Game & Watch | 10.5 (8 frames) | 2 | 26.3–43.9 | 26.3–64.9 | 22.7 | 35.0 (21 frames) | — | 27.9–44.9 | 0.0–11.5 | 27.9–60.9 | 17.6–80.9 |
| Ganondorf | 18.9 (15 frames) | 3 | 22.0–41.1 | 19.0–48.9 | 21.6 | 28.5 (15 frames) | — | 22.1–37.2 | 0.0–10.1 | 16.8–51.2 | 11.4–59.0 |
| Roy | 22.3 (15 frames) | 2 | 20.1–39.4 | 17.3–58.2 | 22.7 | 36.1 (22 frames) | — | 20.4–44.6 | 0.0–10.3 | 19.8–51.7 | 9.3–68.1 |

The table in [src/threat_lines.h](../src/threat_lines.h) (`ThreatChars`, by internal kind) is the script's output: each character's dash, the takeoff's position and speed, the ECB bottoms and JumpF's length, and JumpAerialF's ECB bottom and length. Rerun `python -I scripts/threat_ranges.py` (the C table) and `--markdown` (this table) after changing the model.

What isn't modeled: the slide after a hop's or a drop's landing (about 4 more units for Fox), an aerial's pose moving the ECB and the landing by a frame (about 1 unit), Peach's float, a hop that passes under a platform and comes down past its edge, and a jump with momentum other than a dash's or a run's. A dash backward from standing takes a turn frame first, which changes when, not how far.

### In a run

The run lines are flown at run time from the fighter's ground speed (`phys.self_vel_ground`) the frame it's drawn, with the same flight code, and each is a range from as far back as it can land (holding back) to as far forward (holding forward). Both ends are measured from where it pressed jump, so the back end can be behind the fighter, and every run line has its start tick at the back end.

- **Jumpsquat** slides with ground friction, doubled above walking speed (`ft_80084F3C`), for the character's jumpsquat frames, from the run's speed.
- **The short hop** leaves the ground at that speed times the ground-to-air multiplier plus the stick's push forward or back, held to the jump speed limit (`ftCo_800CB110`), then drifts with the stick. Its back end is the farther back of fast falling on the first frame it can and never fast falling: a run's momentum can carry a hop held back forward for a while, and then floating longer goes farther forward.
- **The double jump** (not drawn: see above) comes out of a short hop or a full hop on whichever frame gets farthest, forward or back, before that hop would land on the floor. It replaces the speed with the stick times `air_jump_h_multiplier`, rises at the full hop's speed times `air_jump_v_multiplier`, has physics from its first frame, and holds the ECB's bottom at the feet for 9 frames again (`ftCo_JumpAerial_Enter_Basic`). It never fast falls: after it, the fighter moves the way the stick holds all the way down, so floating longer always goes farther. Its path from where it starts is the same whichever frame it starts on, so it's flown once and tried from every frame of both hops. JumpAerialF's average ECB bottom (from its 10th frame) and length are in the table; JumpB and JumpAerialB use JumpF's and JumpAerialF's. **No double jump line** for Kirby and Jigglypuff (several jumps), or Ness, Peach, Yoshi and Mewtwo (their double jumps rise by their animation, not the common physics): their table rows have a double jump length of 0.
- **The wavedash** is the shallowest one a controller gives outside the dead zone, the stick at (75, −23) of 80, 17.1° below level. The air dodge comes on the frame it leaves the ground, replaces the speed with PlCo's air dodge speed (3.1) at that angle, decays a frame (0.9) and lands that same frame. The landing's speed is held to the ground speed limit, and it slides with friction through the landing's 10 frames (PlCo 0x344), to where the fighter can act. Forward and back, on the floor it's running on only. From standing it's the same at speed 0 (`ThreatLines_Plan`), mirrored like the dash.
- **Its drift** (T14) goes on from both ends, forward past the wavedash forward's and back past the wavedash back's, to where each slide stops. The air dodge replaces the speed, so the drift is as long as a wavedash in place's, however fast the fighter runs; only where it starts moves.

Out of a run at full speed (`dashrun_terminal_velocity`, units a frame), from where jump is pressed: negative is behind, and a — is a floor the line can't reach.

| Character | Run speed | SH | DJ | WD | SH up 27.2 | DJ up 27.2 | SH down 27.2 | DJ down 27.2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Mario | 1.50 | -18.2–45.9 | -76.7–104.8 | -17.9–27.5 | — | -62.1–90.0 | -31.9–60.1 | -91.3–119.4 |
| Fox | 2.20 | 2.9–38.4 | -42.0–87.4 | -15.4–26.7 | — | -32.8–75.4 | -5.4–50.1 | -49.4–95.5 |
| Captain Falcon | 2.30 | -10.8–69.8 | -78.9–139.8 | -12.9–28.1 | — | -66.5–127.5 | -22.0–83.0 | -88.9–149.9 |
| Donkey Kong | 1.60 | -19.4–48.1 | -90.4–119.1 | -14.7–26.4 | — | -77.4–106.1 | -32.4–61.1 | -101.4–130.1 |
| Kirby | 1.40 | -23.7–43.6 | — | -17.3–23.8 | — | — | -37.0–56.8 | — |
| Bowser | 1.50 | -13.8–32.2 | -65.4–83.8 | -15.1–30.4 | — | -53.4–71.8 | -25.0–43.4 | -76.6–95.0 |
| Link | 1.30 | -24.7–41.0 | -81.7–98.2 | -13.5–23.7 | — | -67.7–84.1 | -37.7–54.2 | -94.7–111.2 |
| Sheik | 1.80 | -17.7–41.2 | -68.5–92.0 | -16.1–25.0 | — | -58.1–81.6 | -27.3–50.8 | -78.9–102.4 |
| Ness | 1.40 | -24.1–39.4 | — | -18.3–27.1 | — | — | -38.1–53.4 | — |
| Peach | 1.30 | -38.0–49.9 | — | -14.5–22.1 | — | — | -58.9–70.8 | — |
| Ice Climbers (Popo) | 1.40 | -5.6–35.0 | -63.2–92.6 | -21.7–29.3 | — | -51.3–80.7 | -17.5–46.9 | -75.1–104.5 |
| Pikachu | 1.80 | -12.9–59.9 | -67.3–120.5 | -15.4–24.0 | — | -54.5–102.8 | -24.8–78.0 | -80.0–133.2 |
| Samus | 1.40 | -38.0–61.9 | -102.1–126.0 | -19.3–26.2 | — | -84.3–108.2 | -54.9–78.8 | -119.0–142.9 |
| Yoshi | 1.60 | -31.8–59.1 | — | -16.5–29.0 | — | — | -48.6–75.9 | — |
| Jigglypuff | 1.10 | -40.4–48.7 | — | -16.4–22.5 | — | — | -70.1–78.4 | — |
| Mewtwo | 1.40 | -26.9–50.4 | — | -19.1–30.7 | — | — | -48.5–72.0 | — |
| Luigi | 1.34 | -17.5–35.7 | -84.4–102.7 | -21.7–31.5 | — | -72.9–91.1 | -29.1–47.3 | -96.0–114.2 |
| Marth | 1.80 | -17.3–49.3 | -81.3–113.8 | -16.6–29.0 | — | -68.7–101.2 | -29.0–61.5 | -92.1–124.6 |
| Zelda | 1.10 | -39.9–47.5 | -102.6–110.2 | -15.3–21.3 | — | -81.7–89.3 | -58.9–66.5 | -120.6–128.2 |
| Young Link | 1.60 | -20.9–40.8 | -81.9–102.0 | -15.7–25.4 | — | -67.9–88.0 | -32.9–53.0 | -94.9–115.0 |
| Dr. Mario | 1.50 | -18.7–45.9 | -79.9–107.3 | -17.9–27.5 | — | -64.6–91.9 | -33.1–60.5 | -95.2–122.6 |
| Falco | 1.50 | -5.7–43.6 | -65.7–106.7 | -14.9–26.7 | — | -58.2–99.2 | -13.1–53.5 | -73.1–114.2 |
| Pichu | 1.72 | -15.5–56.0 | -69.9–115.4 | -14.7–22.6 | — | -57.2–98.2 | -27.4–72.9 | -82.7–128.2 |
| Mr. Game & Watch | 1.50 | -19.1–43.9 | -88.1–112.8 | -17.9–27.5 | — | -68.1–92.8 | -36.1–60.9 | -104.1–128.8 |
| Ganondorf | 1.35 | -20.3–39.7 | -58.8–78.3 | -16.4–26.9 | — | -47.1–66.6 | -30.4–49.9 | -69.8–89.2 |
| Roy | 1.61 | -14.6–40.1 | -67.7–95.0 | -16.4–29.1 | — | -55.1–81.3 | -25.4–52.4 | -78.5–105.8 |

Searching every frame of both hops for the double jump was the costly part: in the tests, a running fighter's lines took about 120,000 to 200,000 instructions a frame. Without it they take about 21,000 to 30,000, the cheapest of all (standing takes about 38,000 to 52,000), and six running at once take about 133,000 (a frame is about 8 million cycles). The search skips a start that can't get above the floor or can't beat the best landing so far.

### In a dash

A dash's short hop and wavedash are the run's, flown the same way from the dash's ground speed the frame it's drawn, and it has a full hop too: the same as the short hop but rising at the full hop's speed, with its back end the farther back of fast falling and floating. Each frame they're a jump pressed on the next dash frame. That's the jump the standing lines use too, which comes out of a dash, only from the speed the dash has reached instead of the frame the table picks. On the dash's first frame they reach exactly as far as the standing lines for everyone but Captain Falcon and Ganondorf, whose standing lines jump on the dash's fourth and third frames: theirs start about 10 and 3 units shorter and grow as the dash speeds up. The tests check every dash frame, for every character, against the script's full model of a jump on the next frame: each hop's front end lands within 1.5 units of it.

A dash can start while the fighter is still sliding the other way (out of a wavedash back, say): the speed is then negative, and the jumps start from it the same way. The dash's own line is the standing one, its back half from the fighter and its front half from the fighter to where the dash ends, which starts behind where the dash started while the fighter still slides back. A dashing fighter's lines take about 46,000 to 68,000 instructions a frame in the tests.

## Drawing

`StageOverlay_GX` (the stage camera's GX link 5 callback, render pass 2) draws them after Blast Zone Overlay and Randall Overlay, from [src/threat_lines.h](../src/threat_lines.h):

- **`ThreatLines_Track`** places each port's lines every frame (`threat_anchors`, by port, with `Fighter_GetSubcharGObj(ply, 0)`), from the fighter's state: where it stands and the floor line it's on (`coll_data.ground_index`), `ThreatLines_LandingLag` for the landings, `ThreatLines_Stunned` for knockback and teching, and the anchor's `dir` (the way the dash or the run goes), `dash_x` and `eaten` (where the dash started, and how far past it the fighter is, less than 0 while it slides back), `dashing` and `frame` (still on the ground in that dash, and its Dash frame, so a later dash the same way, after a jump or as a foxtrot, starts over), `dash` (a dash's lines, from `ThreatLines_Dash`), and `run` (a run's, from `ThreatLines_Follow`) and `speed`. It only reads the fighter as it is, so drawing twice in a frame, or while paused, changes nothing.
- **`ThreatLines_Plan(a, ft, plan, lines)`** plans only the lines in `lines` (`THREAT_LINE_BIT` of each `ThreatLine`, from the six lines' rows, `ThreatLines_Shown`): it flies only the flights they need, the drop's only when it's On and the fighter stands on a platform, and leaves the others' ranges at zero, so a line that's Off is never drawn and changes none of the others. It reads the stage's floor lines (`stc_colldata`, `stc_collline` and `stc_collvert`, skipping walls, disabled lines and those `GrColl_CheckIfLineEnabled` turns off, up to 32 a fighter), finds each one's floor (`ThreatLines_Chain`) and height, and flies the five flights (each hop's farthest and shortest, and the drop) to every height at once (`ThreatLines_Fly`), which gives each floor's ranges and each hop's peak. In a run, `ThreatLines_PlanRun` flies the run's short hop forward and back (`ThreatLines_RunLaunch`), searches the double jump once for each different floor height (`ThreatLines_DoubleJump`) and works out the wavedash and its drift (`ThreatLines_Wavedash`) instead.
- **Two `GX_LINES` batches per fighter, and its dash line last**, with no depth test (`ThreatLines_Emit`, one `ThreatLayer` at a time): the outline, 6 pixels wide (`THREAT_OUTLINE_WIDTH`), then every line but the dash over it, 3 pixels wide. Once every fighter's are drawn, each one's dash line gets a batch of its own, the last port first, so it shows over every fighter's other lines and ticks: the last fighter planned keeps its plan, and the others plan their floors again without the flights (`ThreatLines_PlanDash`). The outline is the same pieces in black at the line's own alpha (`ThreatLines_Outline`), each a quarter unit longer at both ends along it (`THREAT_OUTLINE_REACH`, about 1.5 pixels on Battlefield), so it goes round the lines' ends and the ticks' tips as well as their sides (`ThreatLines_Piece`). All of a fighter's outline, its dash line's too, is drawn before its lines, so where lines overlap no black shows between them. Each batch, the same way: floor by floor, the wavedash's drift and then the wavedash first (both 0.75 units below their floor, `THREAT_WD_BELOW`, ticks and all) and then the rest from the farthest-reaching (`ThreatLines_Rank`), each side left then right, cut to the floor's ends and around the floors that catch them first (`ThreatLines_Stretch`, `ThreatLines_Catches`), then all their ticks the same way: 3 units up at an end that wasn't cut, and 1.5 down at a hop's start. Then the dash line from the fighter both ways, a dash's front half from `eaten` past `dash_x` to the dash's end, and its ticks. A run's or dash's lines are only on the side it's going, each with its start tick, but the drift, which is past both of the wavedash's ends (`drift_lo` and `drift_hi` behind) and has no start tick, since the wavedash's own tick is there. With no callback it only counts the vertices, for `GXBegin`, and a fighter with none gets no batch. Each line is in the color the caller passes for it, premultiplied at alpha 230 (`THREAT_LINE_ALPHA`), or 170 for the drift (`THREAT_DRIFT_ALPHA`): Training Mode's `ThreatLines_Colors` reads each line's line color once a frame (`TM_SETTING_LINE_COLOR`, the OSD palette's color of that number plus one), and the Gecko codes pass the defaults (`ThreatColors`): Teal, Sky Blue, Gray, Blue, Red, Lavender and Yellow.
- **`ThreatLines_Draw(who, shown)`** draws the ports whose `ThreatWho` is in `who` (a bit each for You, Team and Opps, `ThreatLines_Whose`), and forgets the lines of a port it doesn't draw. Unless all three are On, it finds you (`ThreatLines_You`: the first port whose `Fighter_GetSlotType` is 0, a human, so it asks only up to there), and only when Team and Opps differ does it ask `Match_CheckIfTeams` and each port's `Fighter_GetTeam`. `ThreatLines_Who(port, you, teams, team, your_team)` in the header decides: you, a teammate (another port on your team in a teams match), or an opponent (anyone else, everyone when there's no you). Training Mode has no online local port, so online it's the same lowest human, which the [Gecko codes](../slippi-gecko-codes/threat-range-lines/README.md) replace with Slippi's local port. They include the same header, so the table, the flights, the placement, whose lines and the vertices are the same code.
- **Starting over:** another fighter in the slot (`GOBJ` changed), a different savestate restore serial (`event_vars->get_restore_serial`), a dead or reviving fighter, knockback or a tech, every Threat Lines row or every line Off, a port that isn't drawn and a scene change all forget where the lines were.

## Saved setting

Threat Lines (Opps) is `TM_FLAG_THREAT_LINES` (field 11, index 18), logical row 41 (`TM_GLOBAL_THREAT_LINES_ROW`), and Threat Lines (You) `TM_FLAG_THREAT_LINES_YOU` (index 19), logical row 42 (`TM_GLOBAL_THREAT_LINES_YOU_ROW`). Opponents was Threat Lines (All) until it was split from You, with the same bit. They're bits 0 and 1 of the **global flags word**, score slot 19 (`0x1ABC`), which `TYEX` version 28 claims the way version 27 claimed the event name colors: every migration to 28 and every new record zeroes it, and only a version 28 record owns it, so older records read Off. (You) took bit 1 with no version bump, since every record that owns the word has it zeroed. See the [save map](../notes/SAVE-DATA-MEMORY-MAP.md#global-flags-word-0x1abc0x1abf).

The global flags word has one bit left, so the T13 rows went in byte 2 of the **second global word** (score slot 18, `0x1AB8`), which only a version 29 record owns, with no version bump since every record that owns it has it zeroed ([save map](../notes/SAVE-DATA-MEMORY-MAP.md#second-global-word-0x1ab80x1abb)):

| Bits | Setting | Flag (field 11) | Logical row | Stored |
| --- | --- | --- | --- | --- |
| 0 | Threat Dash | `TM_FLAG_THREAT_DASH` (27) | 54 | Set when Off |
| 1 | Threat Short Hop | `TM_FLAG_THREAT_SHORT_HOP` (28) | 55 | Set when Off |
| 2 | Threat Full Hop | `TM_FLAG_THREAT_FULL_HOP` (29) | 56 | Set when Off |
| 3 | Threat Wavedash | `TM_FLAG_THREAT_WAVEDASH` (30) | 57 | Set when Off |
| 4 | Threat Drop-Through | `TM_FLAG_THREAT_DROP` (31) | 58 | Set when Off |
| 5 | Threat Lines (Team) | `TM_FLAG_THREAT_LINES_TEAM` (26) | 53 | Set when On |

The lines are stored inverted so the word's zeros, and a record too old to own it, draw every line. They're all `TM_EXTENSION_FLAG`s, so their rows are ordinary native On/Off rows (`TMSettings_NativeFlag`), and the native exit save writes them back.

The second global word was full by T14, so Threat Wavedash Drift (`TM_FLAG_THREAT_DRIFT`, 43, logical row 64) is in **score slot 14** (`0x1AA8`), byte 1 bit 4, set when Off, beside its line color (below). Powershield Training's shot rows had claimed that byte as part of their number but never used it, so it's 0 in every version 33 record and needed no version bump; `TM_PS_SHOTS` is the slot's last two bytes now ([save map](../notes/SAVE-DATA-MEMORY-MAP.md#powershield-trainings-shot-rows-0x1aa80x1aab)).

## Line colors

The **Line Colors & Threat Lines** page (the third, T13) has the line colors down its left column: **Double Jump Lines**, **Full Hop Lines**, **Short Hop Lines**, **Dash Lines**, **Wavedash Lines**, **Wavedash Drift Lines** (T14), **Drop-Through Lines** and **Air Dodge Lines** (T14), each written in its color. Beside each, in the right column, is its Threat Range Line's On/Off, so a line's color and whether it's drawn read across one row; the double jump and the air dodge have no Threat Range Line, so the double jump has [Double Jump Height (You)](JUMP-LINES.md#double-jump-height-you-in-any-match) (T14) beside it, and the air dodge a blank. Until T13 the colors were a legend in the Global Overlays & Gameplay page's bottom-right corner, at 0.9 times the size to fit the narrower right column; on the left they're the usual size. A steps a color row through the OSD palette's 15 colors (White to Lavender, with no Off) and B steps back; the color rows have no On/Off box. Each color is that line's everywhere Training Mode draws it, so the lines read the same in every overlay and event, and how they're drawn tells where they are:

| Line | Default | Solid, on the floors | Dashed, a hop's peak in the air | Dotted, a double jump's peak |
| --- | --- | --- | --- | --- |
| Double Jump | Red | | | [Double Jump Height](JUMP-LINES.md) |
| Full Hop | Gray | Threat Range Lines' full hop | [Hop Peak Lines](JUMP-LINES.md)' full hop, long dashes far apart | |
| Short Hop | Sky Blue | Threat Range Lines' short hop | Hop Peak Lines' short hop, short dashes close together | |
| Dash | Teal | Threat Range Lines' dash | | |
| Wavedash | Lavender | Threat Range Lines' wavedash | | |
| Wavedash Drift | Yellow | Threat Range Lines' wavedash drift, fainter | | |
| Drop-Through | Blue | Threat Range Lines' platform drop | | |
| Air Dodge | Green | | | |

The air dodge's (T14) is [Recovery Sweetspots](RECOVERY-SWEETSPOTS.md#the-air-dodge-lines-color)' dashed line off each ledge, which isn't a hop's peak: it's how low you can air dodge from and still grab. It's the [sixth global word](../notes/SAVE-DATA-MEMORY-MAP.md#sixth-global-word-0x1a9c0x1a9f)'s byte 0 bits 0-3, 0 for Auto (its default, the shade that goes with your other marks) or a color, and logical row 68.

These defaults are from T11, picked so the lines don't grab too much attention: the full hop's gray stands back, the short hop's sky blue goes well with it, the drop's blue goes with the short hop's, and the dash's teal and the wavedash's lavender are easy to see without pulling the eye. Before, the dash was cyan, the short hop orange, the full hop teal, the wavedash magenta and the drop green.

The full hop's and short hop's rows are the same settings as Target Practice's Hop Peak Lines colors (`TM_TARGETS_FH_COLOR`, `TM_TARGETS_SH_COLOR`), which Grabs-ercise's Jump Lines share, so picking one in an event changes the row here too. The other four are new (T11): the global flags word's byte 1 low nibble (double jump), byte 1 high nibble (dash), byte 2 low nibble (wavedash) and byte 2 high nibble (drop-through), each stored as its distance from its default, so the word's zeros read as the defaults, with no version bump. The setting is `TM_SETTING_LINE_COLOR` (field 60), indexed by `TMLine`, its value the color less one (`TM_COLOR_WHITE` + the value), and the rows are logical rows 43 to 48 (`TM_GLOBAL_LINE_COLOR_ROW` + the line), which the native exit save leaves alone. The wavedash drift's (T14) is score slot 14's byte 1 bits 0-3, stored the same way from Yellow, and logical row 63 (`TM_GLOBAL_DRIFT_COLOR_ROW`), shown between the wavedash's and the drop's. The Gecko codes can't read the save, so they always draw the defaults.

## Tests

`tests/test_threat_lines.py` builds `tests/threat_lines_probe.c`, which includes the production `src/stage_overlay_game.c`, and runs it in Unicorn with the fighters (their attributes from `melee.iso`), the stage's collision, PlCo's drop speed, the settings and the restore serial as fixtures, recording the GX FIFO. Its `Mirror` replays the header's plan and lines in Python with the script's `fly()` and `run_reach()` (a run's and a dash's), and every draw is checked against it vertex by vertex, its outline batch included (each piece black and a quarter unit longer at both ends, 6 pixels wide, just before the lines):

- the header's table against the script, this page's table against the script, every character's flights against the script's bit for bit, the flights' ECB shortcut within 1.5 units of the full model, and every character's plan and lines on the floor, a side platform and the top platform;
- the dash, the wavedash in place and its drift (against the script's) and each hop's range with its ticks on a flat floor, the longest first, a line over a join between floor lines, hops up onto the platforms they reach, a platform's drop and hops down only past the platforms, the drop only from a platform and not caught by the one it leaves, connected lines sharing a floor, walls, disabled, switched-off and zero-length lines skipped, a slope, the 32-line limit, a stood line the stage no longer has, and the drop speed read from PlCo;
- nothing moving in the air, starting in the air, knockback and teching hiding them until the ground, dead, asleep and reviving fighters, a savestate load, another fighter in the slot, kinds outside the table, several ports and never Nana, render passes other than 2, drawing twice, turning the settings off and on, and a scene change;
- You only the human on the lowest port (asking slot types only up to there), Opps everyone else, another human too, Team everyone else on your team in a teams match (a human teammate too) and nobody outside one, everyone an opponent with no human, all three On everyone without asking who's human or on which team, the teams asked only when Team and Opps differ, and switching between them;
- each line's row leaving out only that line, for a standing fighter, a dash and a run, each line alone, a line that's Off not planned (no flights, no ranges, no ceilings), and every line Off drawing nothing and forgetting where they were;
- a wavedash and a waveland sliding across the lines until they can act, each landing's lag, Mr. Game & Watch's own landings, starting in landing lag, a dash's line following it behind and ending ahead where the dash does while its short hop, full hop and wavedash follow ahead with their ticks, every fighter's dash line drawn after every fighter's other lines and ticks, the wavedash and its drift just under their floor and under the rest, the drift fainter, going on from the wavedash's end and past both ends in a run or dash, a dash to the left, a dash back (still sliding the old way too), a dash again the same way and a dash out of a turn starting over, a jump out of a dash keeping where it pressed jump, every character's dash plan and lines against the mirror (at top speed, to the left, and still sliding back), and each hop's front end within 1.5 units of the full model on every dash frame;
- a run switching to its lines and following the fighter, only ahead with a start tick on each, to the left, RunBrake and TurnRun going the way the speed does, a jump or wavedash out of a run keeping where it pressed jump, starting in a run, no double jump line in a run for anyone (and the table still giving the six special double jumps no length), every character's run plan and lines against the mirror, the run flights (both hops) against the script's bit for bit across speeds, negative too, and heights, the run's short hop within 1.5 units of the full model, and six runners fitting in 1.5 million instructions.

It also checks that each line is drawn in its line color, the defaults and picked ones.

`tests/test_threat_range_lines_gecko.py` runs the 28 Gecko codes, and checks each draws the same vertices as this overlay, with the same rows On, through the same moves (see [their README](../slippi-gecko-codes/threat-range-lines/README.md#tests)). `tests/test_settings_extension.py` and `tests/test_score_storage.py` cover the save, the line colors' nibbles and their sharing with Target Practice's colors included, the second global word's byte 2 (the lines stored as Off, Team as On, an old record reading the defaults) and the wavedash drift's byte in score slot 14, and `tests/test_settings.py` the editor rows: Team between You and Opps, and on the Line Colors & Threat Lines page each color's name in its color, A and B stepping through the colors, each line's On/Off beside its color, and the native exit save leaving the colors alone and writing the On/Offs back.

## Checking in Dolphin

- On Battlefield: that Fox's dash ends at the teal end, a short hop out of a dash's second frame lands inside the sky blue range (at its far end drifting forward, at its start fast falling and holding back), and a full hop onto a side platform lands inside the gray range there.
- That standing on a side platform shows the blue drop on the main floor below, and the hop lines on the main floor only past the platforms' edges, and the lines no longer flicker moving above and below the platforms.
- On a stage with moving platforms (Yoshi's Story's cloud, Pokémon Stadium's transformations): the lines follow the floors.
- That the lines stay put through a jump and come with you once you can act after landing, that a wavedash and a waveland slide across them, and an aerial's landing lag too.
- That getting hit or teching hides them until you're on the ground again.
- That the teal dash line shows over every other line and tick, a second fighter's too, and the lavender wavedash line sits just under it instead of on it.
- That standing still shows the lavender wavedash in place both ways, just under the teal dash line, and a wavedash in place at the shallowest angle lands at its end.
- That a fainter yellow line goes on from the lavender one's end, at the same height and under every other line, and that a wavedash with nothing pressed after it stops at its tick: a long way past for Luigi and the Ice Climbers, hardly any for Peach. That it reads as yellow, and as fainter than the rest, on a bright stage and a dark one. In a run or dash, that it's past both ends of the lavender line.
- That in a dash the teal line's back half moves with you and its front half shrinks from you to where the dash ends, while the sky blue, gray and lavender lines move ahead of you: a short hop, full hop or wavedash late in the dash lands inside them. That a dash dance starts them over each way, a foxtrot gives a whole front half again with each dash, and the lines come back where you stand when you stop.
- That a run switches to the sky blue and lavender run lines as soon as it starts, with no red double jump line, and they move with you: a short hop out of the run lands inside the sky blue range (forward at its front, held back at its back), and a wavedash forward and back at the shallowest angle near the lavender ends. That they shrink in RunBrake, point the old way in TurnRun until you turn around, and stay where you pressed jump through the jump or wavedash.
- That the black outline goes round every line, its ends and the ticks' tips, with no black between overlapping lines, and that each line stands out on Dream Land's bright background as well as Battlefield's dark one.
- The Line Colors & Threat Lines page (R twice from Global OSDs): each color row's name in its color at the usual size, A and B stepping through the colors with no On/Off box showing, and the lines drawn in the picked colors in a match, the drop's and the wavedash drift's too. That the Short Hop and Full Hop rows change Target Practice's and Grabs-ercise's hop color rows, and theirs change these. That each line's On/Off sits beside its color, and turning one Off leaves only that line out, for every fighter, in a stand, a dash and a run, and is saved.
- Peach's or Jigglypuff's ranges that start at the fighter (those can land behind).
- The Ice Climbers (only Popo's), Zelda turning into Sheik, a KO and the revival platform, and a Training Lab savestate.
- That turning each on in the Lab and on the Global Overlays & Gameplay page changes the same setting, and that they're saved.
- Threat Lines (You) and (Opps) in the Training Lab: yours alone, the CPU's alone, and both.
- In a VS mode teams match (two humans or a human and CPUs): (You) only yours, (Team) only your teammates', (Opps) only the other team's. In a free-for-all with two humans, (You) is the lower port's and (Opps) the other's.
- The Gecko codes in a Slippi match: You online only for you, Opponents only for the other player, All for both, Teammates for your partner in doubles, and a one-line code drawing only its line.
