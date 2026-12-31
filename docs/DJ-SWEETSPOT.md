# DJ Sweetspot (You)

**DJ Sweetspot (You)** (T13, Off / On, saved) draws a dotted line under every ledge: where the rings that pop up at your feet when you double jump show if you grab the ledge right at the jump's peak, as low as they can be and still get you there, so your character doesn't stick its head up over the ledge. Each line goes out from the ledge, and in under the stage, only as far as your double jump can drift to the ledge from. A short dotted line at the ledge, the [mark](#the-mark-at-the-ledge), shows how high that double jump goes, for lining up your Double Jump Height line. Every human player's character gets their own.

It's one setting with three rows, which all turn it on and off:

- **DJ Sweetspot (You)** on the Global Overlays & Gameplay page, in the right column under Recovery Sweetspots.
- **Double Jump Sweetspot** in Ledgedash Training, under Hitbox Trails. Reset Event Settings leaves it as it is.
- **Double Jump Sweetspot** in Under Fire, under Remove Fleshy Pillars.

It works in any match on any stage, not just in those events.

A [Slippi Gecko code](../slippi-gecko-codes/double-jump-ledge-sweetspot/README.md), Double Jump Ledge Sweetspot, draws the same in any match outside Training Mode, netplay and replays included.

## Reading the line

- Face the ledge and double jump so the rings land on the line. You grab the ledge on the first frame after the jump's peak that you fall.
- The rings show once the jump has already moved you, so they're a little over where your feet were as you pressed it: 4.19 for Fox, 2 to 3 for most, 7.59 for Captain Falcon and 6.63 for Ganondorf, whose rings are two frames late. Peach and Yoshi dip as they start, so theirs are under it. Kirby's and Jigglypuff's jumps have no rings: their line is where your feet are as you jump.
- Under the line, the jump runs out before you get there and you fall away. Over it, you still grab, but only after your character rises higher over the ledge than it had to.
- Outside the ledge, the line goes as far as you can start and still reach it by the peak, with the stick held toward the ledge from the jump's first frame. From further out you can't get there in time.
- Under the stage, it goes in as far as you can start and drift out to the ledge, with the stick held away from the stage. You still have to face the stage, since the game only grabs a ledge you're facing. It stops sooner where your character would hit the stage on the way, so it's shorter on stages that go straight down under the ledge: there's none on Yoshi's Story, some on Final Destination, and all of the drift on Battlefield for most of the cast.
- How you got there doesn't matter. A double jump replaces your falling speed, so it rises as far from a fastfall as from a slow drop. A fastfall only makes the line harder to hit: Fox falls 3.4 a frame, so one frame late is 3.4 lower. After dropping from the ledge you also can't grab one for 30 frames, but dropping to the line and jumping back up takes about that long or longer.
- You have to face the ledge, and hold the stick less than 0.66 down, as for any ledge grab.
- Kirby's and Jigglypuff's line is for their next jump in the air, so it moves up as they jump (each of their jumps rises less), and its dots thin out the way their Hop Peak Lines' highest double jump dots do.
- It's dotted like the Hop Peak Lines' highest double jump, in the Double Jump Lines color (Line Colors & Threat Lines page, red unless you pick another) lightened. It's drawn behind the characters.

Two players on one character share a line, as they share Hop Peak Lines (You). Zelda's and Sheik's swap as they transform.

## The mark at the ledge

The short dotted line going out from each ledge is where your [Double Jump Height](JUMP-LINES.md) line is when you're at the right height to jump. That line follows you while you're in the air, so bring it level with the mark and double jump, and you grab the ledge at the jump's peak. Over the mark, you rise higher than you had to; under it, you miss.

- **What it's the height of:** what Double Jump Height shows, the top of your character at the jump's peak, or for Fox and Falco a laser shot there and for Samus a super missile. So without that line on, it's still where the top of your character should get to (but not for those three).
- **How long:** as far out from the ledge as your ledge-grab box reaches, 9 to 15. Your line goes as far as you can drift by the peak, so if it touches the mark you're also close enough to drift to the ledge.
- **Where:** it's a little under the ledge for most: 7.95 for Fox, 8.18 for Falco, 6.02 for Marth, 7.68 for Sheik and 8.65 for Captain Falcon. It's about level with it for Donkey Kong, Kirby and Jigglypuff, and over it for Bowser (2.79), Pichu (4.82) and Yoshi (5.26).
- It's in the same dots and color as the line under the ledge, and moves with Kirby's and Jigglypuff's next jump too.

Double Jump Height is a global setting too, [Double Jump Height (You)](JUMP-LINES.md#double-jump-height-you-in-any-match) (T14), and a [Slippi Gecko code](../slippi-gecko-codes/double-jump-height/README.md).

## Each character's

How far a double jump rises to its peak, the top of the ledge-grab box over the feet and how far up the rings are from where you jumped: the first two less the third is how far under the ledge the line is. Then the double jump's drift through the first frame it can grab, the box's reach past the character and how far over the rings are, which give how far out from the ledge the line goes the same way. The last column is how far in under the stage it goes with nothing in the way. From `python -I scripts/dj_sweetspot.py melee.iso --markdown`:

| Character | Rise | Box top | Rings up | Under the ledge | Drift | Box reach | Rings over | Out from the ledge | In under the stage |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Mario | 26.70 | 20.00 | 2.20 | **44.49** | 21.53 | 12.00 | 0.88 | **32.65** | 20.65 |
| Fox | 40.20 | 17.50 | 4.19 | **53.52** | 16.69 | 11.00 | 0.88 | **26.81** | 15.81 |
| Captain Falcon | 28.56 | 22.50 | 7.59 | **43.47** | 24.34 | 9.00 | 3.06 | **30.28** | 21.28 |
| Donkey Kong | 28.97 | 20.00 | 2.36 | **46.61** | 25.00 | 15.00 | 1.00 | **39.00** | 24.00 |
| Kirby | 24.00 | 12.50 | 0.00 | **36.50** | 16.04 | 10.00 | 0.00 | **26.04** | 12.52 |
| Bowser | 28.77 | 18.00 | 2.67 | **44.10** | 18.05 | 13.00 | 0.89 | **30.16** | 17.16 |
| Link | 20.90 | 21.00 | 2.09 | **39.81** | 21.00 | 11.00 | 1.00 | **31.00** | 20.00 |
| Sheik | 38.00 | 20.50 | 2.96 | **55.54** | 21.20 | 11.00 | 0.96 | **31.24** | 20.24 |
| Ness | 47.90 | 17.00 | 0.00 | **64.90** | 46.66 | 12.00 | 0.86 | **57.80** | 44.00 |
| Peach | 33.22 | 20.50 | -1.50 | **55.22** | 57.01 | 10.00 | 3.11 | **63.90** | 53.90 |
| Ice Climbers (Popo) | 32.50 | 18.00 | 2.50 | **48.00** | 19.80 | 12.00 | 0.88 | **30.92** | 18.92 |
| Pikachu | 29.44 | 16.00 | 2.49 | **42.95** | 20.40 | 9.00 | 0.85 | **28.55** | 19.55 |
| Samus | 26.12 | 14.50 | 1.82 | **38.80** | 25.81 | 10.00 | 0.89 | **34.92** | 24.92 |
| Yoshi | 52.50 | 15.50 | -1.45 | **69.45** | 64.80 | 13.00 | 3.60 | **74.20** | 55.58 |
| Jigglypuff | 20.45 | 14.50 | 0.00 | **34.95** | 26.03 | 9.00 | 0.00 | **35.03** | 21.79 |
| Mewtwo | 59.03 | 20.00 | 0.00 | **79.03** | 52.05 | 11.00 | 0.95 | **62.10** | 51.10 |
| Luigi | 32.74 | 20.00 | 2.09 | **50.64** | 24.07 | 12.00 | 0.89 | **35.18** | 23.18 |
| Marth | 25.19 | 22.50 | 2.03 | **45.66** | 23.45 | 12.00 | 1.00 | **34.46** | 22.46 |
| Zelda | 21.44 | 15.50 | 4.98 | **31.96** | 23.75 | 11.00 | 2.85 | **31.90** | 20.90 |
| Young Link | 23.01 | 20.00 | 2.20 | **40.82** | 21.00 | 11.00 | 1.00 | **31.00** | 20.00 |
| Dr. Mario | 26.70 | 20.00 | 2.20 | **44.49** | 22.50 | 12.00 | 0.90 | **33.60** | 21.60 |
| Falco | 41.78 | 17.50 | 3.68 | **55.59** | 19.34 | 11.00 | 0.92 | **29.42** | 18.42 |
| Pichu | 29.44 | 9.00 | 2.49 | **35.95** | 20.40 | 9.00 | 0.85 | **28.55** | 19.55 |
| Mr. Game & Watch | 26.70 | 20.00 | 2.20 | **44.49** | 24.95 | 12.00 | 0.95 | **36.00** | 24.00 |
| Ganondorf | 22.23 | 22.50 | 6.63 | **38.10** | 16.70 | 9.00 | 2.88 | **22.82** | 13.82 |
| Roy | 21.82 | 22.50 | 2.17 | **42.15** | 19.85 | 12.00 | 1.00 | **30.86** | 18.86 |

Nana's are Popo's. Kirby's and Jigglypuff's are their first jump in the air; their later ones rise as much or less (Kirby 24, 17.85, 14.44 and 10.40, Jigglypuff 18.96, 16.15, 13.78 and 11.59) and drift as much or less. Ness, Peach, Yoshi and Mewtwo rise with their double jump's animation, and Peach's and Yoshi's drift far, so their lines are long. The box's height comes from the line's ledge line at its lowest: on Yoshi's Story, where the floor slopes down to the ledges, that's the ledge itself.

## The rule

From the decomp (`mpColl_80046904`, `mpColl_80044164` and `mpColl_800443C4`):

1. The game looks for a ledge only on a frame you move down, so a double jump can't grab one while it's still rising. Its first chance is the first frame after its peak that moves it down. Link's, Ganondorf's and Kirby's first two jumps come to a stop at the top to within a rounding error, too little to move them, so theirs is one frame later.
2. That frame's ledge-grab box sweeps from last frame's position to this one: its top is the higher of the two (the peak) plus `cliffgrab_y_offset` plus half of `cliffgrab_height`. The jump grabs there if that reaches the ledge line, so the lowest start is the ledge line's lowest point, less the box's top, less the jump's rise.
3. The box's far side reaches `cliffgrab_width` past the side of your ECB toward the ledge, from where that frame leaves you. So with the stick held toward the ledge from the jump's first frame you can start the jump's drift through that frame, plus `cliffgrab_width`, out from the ledge. The ECB isn't counted, so the line stops a little short of the furthest you could be, as the air dodge ledge lines do.
4. You have to face the ledge, with the stick less than 0.66 down.
5. From under the stage, the grab needs you outside the ledge, so you have to have drifted out past it by that frame. Your body can't go through the stage, so the line stops where it would touch it (`DJSweetspot_Inside`): along the jump, the ECB's diamond, at its widest around each point, against every solid line near the ledge. It doesn't count sliding out along a slope, so where the stage slopes you may make it from a little further in than the line goes. Yoshi, Kirby and Jigglypuff turn around if the stick is more than 0.3 away as they jump, so theirs counts on just under that for the first frame.

The rings are graphic effect `0x403`, which the jump's action script spawns on the bone at your feet (`TopN`). It's queued as the script runs and made after that frame moves you (`efAsync_Spawn`, then `Fighter_procCollPos`), as one particle centered there, so it shows where the frame leaves you. For most characters that's the jump's first frame. Captain Falcon's, Ganondorf's, Peach's, Yoshi's and Zelda's scripts wait two frames first, so theirs is the third.

Every jump in the air grabs this way: everyone's JumpAerialF and B (`ftCo_JumpAerial_Coll`, `ft_800835B0`), the animated ones included, and Kirby's and Jigglypuff's five (`ft_80082F28`).

## The ledges

The ledges come from the stage's live collision each frame, so it works on any stage: each end of a floor whose line has the ledge flag, as the game's grab takes them (the ledge line within 5 of the floor's end), and that can be reached:

- Not where another floor is just outside the end, within 5 over or under it (Ledge_Find's test in `src/ledgedash.c`), as where Pokémon Stadium's base floor meets the main one.
- Not where the stage is solid just outside and under the end (`hop_reach.h`'s inside test): where the base floor runs into Rock's rock, and where the rock's top steps up. The rock's top's left end is a ledge you can grab, so it gets a line in Rock.
- Not Yoshi's Story's Randall, which circles the stage, as it gets no Hop Peak Lines.

That's both ledges of every legal stage and of Brinstar (Under Fire's stage), each Stadium form's two, and Rock's rock's one more. The tests check them against the stages in `melee.iso`.

## Code

- `src/dj_sweetspot.h`: the jumps' table (`DJSweetspot_Jumps`, `DJSweetspot_MultiJumps`), each jump's path out from under the stage (`DJSweetspot_Backs`, `DJSweetspot_MultiBacks`) and how far in it can start (`DJSweetspot_Inside`), the ledge search (`DJSweetspot_Ledges`), the line under each (`DJSweetspot_Span`), the mark at it (`DJSweetspot_Mark`) and the drawing (`DJSweetspot_Draw`, with `jump_lines.h`'s `JumpLines_DrawSpans`).
- `scripts/dj_sweetspot.py` measures the tables from the ISO, moving each jump as `scripts/jump_reach.py` does.
- `src/player_overlays_game.c` draws it for each human player, beside Hop Peak Lines (You) and Recovery Sweetspots, behind the fighters (`LINES_GX_LINK`'s `LINES_GX_PASS`).
- `slippi-gecko-codes/double-jump-ledge-sweetspot/overlay.c` draws it in the Gecko code, from the same header.
- `TM_FLAG_DJ_SWEETSPOT` saves it in the global flags word's byte 3 bit 7 ([the save map](../notes/SAVE-DATA-MEMORY-MAP.md#global-flags-word-0x1abc0x1abf)).
- Tests: `tests/test_dj_sweetspot.py` (the tables against the ISO, the ledges of every legal stage, each Stadium form and Brinstar, how far in under each of them every character can start against a frame-by-frame check, the lines, the marks against Double Jump Height's own line, and their dots), `tests/test_player_overlays.py` (whose lines draw and when), `tests/test_settings.py` and `tests/test_settings_extension.py` (the row and the bit), `tests/test_event_trails.py` (Ledgedash's row), `tests/test_under_fire.py` (Under Fire's) and `tests/test_double_jump_ledge_sweetspot_gecko.py` (the Gecko code draws the same).

## Checking it in Dolphin

- Fox on Final Destination: double jump so the rings land on the line. He should grab the ledge at the jump's peak with his head under it. A little lower and he should miss; a little higher and he grabs after rising over it.
- Start at the line's outer end, holding toward the ledge: he should still just reach it.
- Start at its inner end, under the stage and facing it, holding out: he should clear the stage and just get to the ledge. Try it on Final Destination, Battlefield, Dream Land and Fountain of Dreams.
- Captain Falcon's or Ganondorf's rings, which are the latest and the furthest over the start, and Peach's, which are under it.
- Kirby and Jigglypuff: the line should move up after each jump in the air.
- The mark, with a Double Jump Height line to match to it: as Marth, jump as the two are level and he should grab at the peak.
- Under Fire on Brinstar, and Ledgedash on several stages, Pokémon Stadium's forms (Rock's rock's top) and a stage that isn't legal.
- The frame rate with it on for several players.
