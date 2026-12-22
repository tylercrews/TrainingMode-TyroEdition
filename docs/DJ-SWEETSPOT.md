# DJ Sweetspot (You)

**DJ Sweetspot (You)** (T13, Off / On, saved) draws a dotted line under every ledge: where to double jump from to grab the ledge right at the jump's peak, as low as your character can be and still grab it, so it doesn't stick its head up over the ledge. Each line goes out from the ledge only as far as your double jump can drift back to it. Every human player's character gets their own.

It's one setting with three rows, which all turn it on and off:

- **DJ Sweetspot (You)** on the Global Overlays & Gameplay page, in the right column under Up-B Overlay (You).
- **Double Jump Sweetspot** in Ledgedash Training, under Hitbox Trails. Reset Event Settings leaves it as it is.
- **Double Jump Sweetspot** in Under Fire, under Remove Fleshy Pillars.

It works in any match on any stage, not just in those events.

## Reading the line

- Put your feet on the line, face the ledge and double jump, holding toward the ledge. You grab the ledge on the first frame after the jump's peak.
- Under the line, the jump runs out before you get there and you fall away. Over it, you still grab, but only after your character rises higher over the ledge than it had to.
- The line goes from the ledge out as far as you can start and still reach the ledge by the peak, with the stick held toward the ledge from the jump's first frame. From further out you can't get there in time.
- You have to face the ledge, and hold the stick less than 0.66 down, as for any ledge grab.
- Kirby's and Jigglypuff's line is for their next jump in the air, so it moves up as they jump (each of their jumps rises less), and its dots thin out the way their Hop Peak Lines' highest double jump dots do.
- It's dotted like the Hop Peak Lines' highest double jump, in the Double Jump Lines color (Line Colors & Threat Lines page, red unless you pick another) lightened. It's drawn behind the characters.

Two players on one character share a line, as they share Hop Peak Lines (You). Zelda's and Sheik's swap as they transform.

## Each character's

How far a double jump rises to its peak, the top of the ledge-grab box over the feet, and their sum, how far under the ledge the line is. Then the double jump's drift through the frame after its peak, the box's reach past the character, and their sum, how far out from the ledge the line goes. From `python -I scripts/dj_sweetspot.py melee.iso --markdown`:

| Character | Rise | Box top | Under the ledge | Drift | Box reach | Out from the ledge |
| --- | --- | --- | --- | --- | --- | --- |
| Mario | 26.70 | 20.00 | **46.70** | 21.53 | 12.00 | **33.53** |
| Fox | 40.20 | 17.50 | **57.70** | 16.69 | 11.00 | **27.69** |
| Captain Falcon | 28.56 | 22.50 | **51.06** | 24.34 | 9.00 | **33.34** |
| Donkey Kong | 28.97 | 20.00 | **48.97** | 25.00 | 15.00 | **40.00** |
| Kirby | 24.00 | 12.50 | **36.50** | 15.42 | 10.00 | **25.42** |
| Bowser | 28.77 | 18.00 | **46.77** | 18.05 | 13.00 | **31.05** |
| Link | 20.90 | 21.00 | **41.90** | 20.00 | 11.00 | **31.00** |
| Sheik | 38.00 | 20.50 | **58.50** | 21.20 | 11.00 | **32.20** |
| Ness | 47.90 | 17.00 | **64.90** | 46.66 | 12.00 | **58.66** |
| Peach | 33.22 | 20.50 | **53.72** | 57.01 | 10.00 | **67.01** |
| Ice Climbers (Popo) | 32.50 | 18.00 | **50.50** | 19.80 | 12.00 | **31.80** |
| Pikachu | 29.44 | 16.00 | **45.44** | 20.40 | 9.00 | **29.40** |
| Samus | 26.12 | 14.50 | **40.62** | 25.81 | 10.00 | **35.81** |
| Yoshi | 52.50 | 15.50 | **68.00** | 64.80 | 13.00 | **77.80** |
| Jigglypuff | 20.45 | 14.50 | **34.95** | 26.03 | 9.00 | **35.03** |
| Mewtwo | 59.03 | 20.00 | **79.03** | 52.05 | 11.00 | **63.05** |
| Luigi | 32.74 | 20.00 | **52.74** | 24.07 | 12.00 | **36.07** |
| Marth | 25.19 | 22.50 | **47.69** | 23.45 | 12.00 | **35.45** |
| Zelda | 21.44 | 15.50 | **36.94** | 23.75 | 11.00 | **34.75** |
| Young Link | 23.01 | 20.00 | **43.01** | 21.00 | 11.00 | **32.00** |
| Dr. Mario | 26.70 | 20.00 | **46.70** | 22.50 | 12.00 | **34.50** |
| Falco | 41.78 | 17.50 | **59.28** | 19.34 | 11.00 | **30.34** |
| Pichu | 29.44 | 9.00 | **38.44** | 20.40 | 9.00 | **29.40** |
| Mr. Game & Watch | 26.70 | 20.00 | **46.70** | 24.95 | 12.00 | **36.95** |
| Ganondorf | 22.23 | 22.50 | **44.73** | 15.92 | 9.00 | **24.92** |
| Roy | 21.82 | 22.50 | **44.32** | 19.85 | 12.00 | **31.85** |

Nana's are Popo's. Kirby's and Jigglypuff's are their first jump in the air; their later ones rise as much or less (Kirby 24, 17.85, 14.44 and 10.40, Jigglypuff 18.96, 16.15, 13.78 and 11.59) and drift less. Ness, Peach, Yoshi and Mewtwo rise with their double jump's animation, and Peach's and Yoshi's drift far, so their lines are long. The box's height comes from the line's ledge line at its lowest: on Yoshi's Story, where the floor slopes down to the ledges, that's the ledge itself.

## The rule

From the decomp (`mpColl_80046904`, `mpColl_80044164` and `mpColl_800443C4`):

1. The game looks for a ledge only on a frame you move down, so a double jump can't grab one while it's still rising. Its first chance is the first frame after its peak.
2. That frame's ledge-grab box sweeps from last frame's position to this one: its top is the higher of the two (the peak) plus `cliffgrab_y_offset` plus half of `cliffgrab_height`. The jump grabs there if that reaches the ledge line, so the lowest start is the ledge line's lowest point, less the box's top, less the jump's rise.
3. The box's far side reaches `cliffgrab_width` past the side of your ECB toward the ledge, from where that frame leaves you. So with the stick held toward the ledge from the jump's first frame you can start the jump's drift through that frame, plus `cliffgrab_width`, out from the ledge. The ECB isn't counted, so the line stops a little short of the furthest you could be, as the air dodge ledge lines do.
4. You have to face the ledge, with the stick less than 0.66 down.

Every jump in the air grabs this way: everyone's JumpAerialF and B (`ftCo_JumpAerial_Coll`, `ft_800835B0`), the animated ones included, and Kirby's and Jigglypuff's five (`ft_80082F28`).

## The ledges

The ledges come from the stage's live collision each frame, so it works on any stage: each end of a floor whose line has the ledge flag, as the game's grab takes them (the ledge line within 5 of the floor's end), and that can be reached:

- Not where another floor is just outside the end, within 5 over or under it (Ledge_Find's test in `src/ledgedash.c`), as where Pokémon Stadium's base floor meets the main one.
- Not where the stage is solid just outside and under the end (`hop_reach.h`'s inside test): where the base floor runs into Rock's rock, and where the rock's top steps up. The rock's top's left end is a ledge you can grab, so it gets a line in Rock.
- Not Yoshi's Story's Randall, which circles the stage, as it gets no Hop Peak Lines.

That's both ledges of every legal stage and of Brinstar (Under Fire's stage), each Stadium form's two, and Rock's rock's one more. The tests check them against the stages in `melee.iso`.

## Code

- `src/dj_sweetspot.h`: the jumps' table (`DJSweetspot_Jumps`, `DJSweetspot_MultiJumps`), the ledge search (`DJSweetspot_Ledges`), the line under each (`DJSweetspot_Span`) and the drawing (`DJSweetspot_Draw`, with `jump_lines.h`'s `JumpLines_DrawSpans`).
- `scripts/dj_sweetspot.py` measures the table from the ISO, moving each jump as `scripts/jump_reach.py` does.
- `src/player_overlays_game.c` draws it for each human player, beside Hop Peak Lines (You) and Up-B Overlay (You), behind the fighters (`LINES_GX_LINK`'s `LINES_GX_PASS`).
- `TM_FLAG_DJ_SWEETSPOT` saves it in the global flags word's byte 3 bit 7 ([the save map](../notes/SAVE-DATA-MEMORY-MAP.md#global-flags-word-0x1abc0x1abf)).
- Tests: `tests/test_dj_sweetspot.py` (the table against the ISO, the ledges of every legal stage, each Stadium form and Brinstar, the lines and their dots), `tests/test_player_overlays.py` (whose lines draw and when), `tests/test_settings.py` and `tests/test_settings_extension.py` (the row and the bit), `tests/test_event_trails.py` (Ledgedash's row) and `tests/test_under_fire.py` (Under Fire's).

## Checking it in Dolphin

- Fox on Final Destination: double jump toward the ledge with your feet on the line. He should grab the ledge at the jump's peak with his head under it. A little lower and he should miss; a little higher and he grabs after rising over it.
- Start at the line's far end, holding toward the ledge: he should still just reach it.
- Kirby and Jigglypuff: the line should move up after each jump in the air.
- Under Fire on Brinstar, and Ledgedash on several stages, Pokémon Stadium's forms (Rock's rock's top) and a stage that isn't legal.
- The frame rate with it on for several players.
