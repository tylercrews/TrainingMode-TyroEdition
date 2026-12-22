# Hop Peak Lines (Slippi Gecko codes)

Standalone versions of the **Hop Peak Lines** from Tyro Edition's Target Practice and Grabs-ercise (its Jump Lines submenu), for vanilla NTSC 1.02 Melee, including Slippi netplay. There's one code for each character. Each one draws its character's lines on the six legal stages while that character is in the match, in any port, a CPU or your opponent included. Enable the ones for the characters you play, or for any you want to see. All 26 can be on at once.

Over the main floor and each platform, a code draws two dashed lines: **sky blue** at a short hop's height, in short dashes close together, and **gray** at a full hop's, in longer dashes farther apart. For most characters, that's the top of the character at the hop's peak, so you can see how high each hop takes you and what it can reach on the platforms above. For **Fox** and **Falco**, it's where the highest laser each hop can shoot flies instead, as in Target Practice: the laser shot at the jump's peak (for Falco's short hop, as near it as a laser gets). A laser shot on the way up or down goes lower. For **Samus**, it's where her highest super missile flies: one that comes out at the hop's peak.

On top of them all, a line of **light red** dots marks the highest a double jump takes you: a full hop off the stage's highest floor, then a double jump at the top of it (for Fox and Falco, a laser at that double jump's peak, and for Samus a super missile). It goes only as far past that floor's ends as you can drift out by then, a full hop's drift and then the double jump's. **Kirby** and **Jigglypuff** get five, one for each of their jumps in the air, each sparser than the one under it and wider by that jump's drift, a V.

They only draw: they read the stage's collision lines and which characters are playing, and never change game state, so they can't cause a desync. Your opponent doesn't need them.

The [Whole Cast Hop Peak Lines](../whole-cast-hop-peak-lines/README.md) code draws the same lines for every character in one code, but only for yours. These draw whenever their character is in the match, whoever plays it, and you add only the ones you want. With both on, a character gets two of each line in the same places.

## Reading the lines

The heights are above the floor you jump from. Everyone but Fox, Falco and Samus has the same heights as the Whole Cast code and Grabs-ercise, the top of the character's highest hurtbox at its highest in the hop, measured from the ISO: [its table](../whole-cast-hop-peak-lines/README.md#reading-the-lines) has everyone's, and [docs/JUMP-LINES.md](../../docs/JUMP-LINES.md#the-heights) how they're measured.

Fox's and Falco's are lasers:

| | Short hop: B on, from | Full hop: B on, from | Laser over the feet | **Sky blue (short hop)** | **Gray (full hop)** |
| --- | --- | --- | --- | --- | --- |
| Fox | frame 2, 10.65 | frame 8, 31.28 | 9.55 | **20.20** | **40.83** |
| Falco | frame 2, 11.44 | frame 14, 51.5 | 9.32 | **20.76** | **60.82** |

"B on" is the airborne frame you press B on for that laser (the first airborne frame is 1), and "from" is how high you are on the frame before it fires, where the shot comes from. A jump off the ground skips gravity on its first frame, so it rises its whole jump speed then, unless you press B on that frame: the laser's physics takes over and applies gravity at once, and the hop peaks lower. That's why B on frame 1 can't reach the line, and why Falco's short hop line is 0.14 under his peak, which only B on frame 1 could shoot from.

| | Full hop's peak | Double jump rises | Laser over the feet | **Light red (highest double jump)** |
| --- | --- | --- | --- | --- |
| Fox | 31.28 | 40.20 | 9.55 | **81.03** |
| Falco | 51.5 | 41.78 | 9.32 | **102.60** |

Samus's are super missiles (T11): her aerial super missile comes out of her cannon, 9.92 over her feet, on its animation's frame 15 and flies flat, and the move falls the way a jump does, so the highest one comes out at the jump's peak.

| | Short hop's peak | Full hop's peak | Its double jump's peak | **Sky blue (short hop)** | **Gray (full hop)** | **Light red (highest double jump)** |
| --- | --- | --- | --- | --- | --- | --- |
| Samus | 22.75 | 34.46 | 60.59 | **32.67** | **44.38** | **70.51** |

A double jump sets its own speed, so it rises the same height wherever you jump, and the highest you can start one is the top of a full hop. These are over the highest floor: Fox's and Falco's are 135.43 and 157.00 on Battlefield, whose top platform is 54.4 up, and Target Practice's highest targets are at this height. Marth's 76.76 is 131.16 there.

- **Kirby and Jigglypuff** jump five times in the air, each lower than the last, and each jump sets its own speed too, so they get five lines of dots: their first jump in the air from a full hop's peak, then each next jump from the peak of the one before. Each line's dots are grouped so you can tell which jump it's for: the first densely dotted, then pairs, threes, fours and fives, sparser each time. Kirby's top out at 62.53, 86.00, 103.32, 117.23 and 127.10, and Jigglypuff's at 56.03, 74.34, 89.86, 102.98 and 113.93.
- **Shades:** like Target Practice's lines, each is darker over the main floor and lighter over the top platform, so you can tell which floor a line belongs to. Over the side platforms they're plain Sky Blue and Gray. The events let you pick the two colors; these codes always use those defaults.
- **Behind the fighters:** fighters and items draw over the lines, as they do over the [Recovery Sweetspots](../recovery-sweetspots/README.md), so the lines don't cover the characters. The stage's background stays behind them.
- **Where they go** (T12): each floor's lines go only as far past its ends as you can drift out by that hop's peak with the stick held, so they show where each hop can actually peak instead of crossing the screen: Fox's short hop 8.16 past each end and his full hop 13.14, Marth's 17.24 and 27.15, Jigglypuff's 21.84 and 32.64. Each starts and ends on a dash, so you can see where it stops.
- **Side platforms' lines that meet** in the middle are drawn as one: on Battlefield, Marth's full hop lines go from one side platform's far end out to the other's, while his short hop lines stop just short of the middle. Dream Land's right platform is 0.1 higher than its left, and its lines are that much higher too, until they meet, halfway between.
- **Flat:** each floor's lines are level at its height. The events' follow Yoshi's Story's ramps and Fountain's lips and stop at walls and under overhangs; these codes' don't (see [Known limits](#known-limits)).
- **Fountain of Dreams:** the side platforms' lines follow them up and down. When a platform sinks into the stage, its lines go until it comes back up.
- **Pokémon Stadium:** while the stage is transformed, its two platforms are gone, and so are their lines.
- **The light red dots** are over the highest floor there is: the top platform, Pokémon Stadium's side platforms (the main floor while it's transformed), or Final Destination's main floor. They go past its ends (past both of Stadium's side platforms) as far as a full hop and then the double jump drift out by their peaks with the stick held, so a double jump at the top of a full hop off its edge can reach the line's end: 29 for Fox, 39.07 for Falco, 49.7 for Marth, 95.1 for Yoshi. Kirby's five go 34.72, 49.51, 62.44, 74.11 and 83.92 past, and Jigglypuff's 57.59, 81.46, 103.18, 123.81 and 142.28. A dot or group marks each end. Light like the top platform's lines, they're the faded version of the [Double Jump Height](../double-jump-height/README.md) code's red.
- **Zelda and Sheik** each have their own code, and its lines show while that one's in the match, so with both on they swap when she transforms. The Ice Climbers' are Popo's.
- Final Destination has only the main floor's two lines and the dots.

## Install

1. Open Slippi Launcher → Settings → Netplay → Manage Gecko Codes → Add.
2. Paste all of a character's text file from the table below into the box, its `$` title line included, and click Add (paste several, one after the other, to add several). The launcher names the code from the `$` line, and says "Invalid Gecko code" without it. The `*` lines become its description, and it's added switched on.
3. Keep Slippi's standard required codes enabled and restart the game.
4. When a code changes, the version after its name goes up, like **v2**, so the same name and version is the same code. To update, add the new one and remove the old one: they hook the same place, so only one of them would run.

| Character | Code | Hook | Replaces |
| --- | --- | --- | --- |
| Fox | [fox-hop-peak-lines.txt](fox-hop-peak-lines.txt) | `8016E740` | `mr r31,r3` |
| Falco | [falco-hop-peak-lines.txt](falco-hop-peak-lines.txt) | `8016E930` | `blr` |
| Mario | [mario-hop-peak-lines.txt](mario-hop-peak-lines.txt) | `801A1138` | `lis r3,-32706` |
| Captain Falcon | [falcon-hop-peak-lines.txt](falcon-hop-peak-lines.txt) | `801A113C` | `stw r0,4(r1)` |
| Donkey Kong | [donkey-kong-hop-peak-lines.txt](donkey-kong-hop-peak-lines.txt) | `801A1140` | `addi r5,r3,-23336` |
| Kirby | [kirby-hop-peak-lines.txt](kirby-hop-peak-lines.txt) | `801A1144` | `lis r3,-32696` |
| Bowser | [bowser-hop-peak-lines.txt](bowser-hop-peak-lines.txt) | `801A1148` | `crclr 4*cr1+eq` |
| Link | [link-hop-peak-lines.txt](link-hop-peak-lines.txt) | `801A114C` | `stwu r1,-32(r1)` |
| Sheik | [sheik-hop-peak-lines.txt](sheik-hop-peak-lines.txt) | `801A1150` | `li r6,0` |
| Ness | [ness-hop-peak-lines.txt](ness-hop-peak-lines.txt) | `801A1154` | `stw r31,28(r1)` |
| Peach | [peach-hop-peak-lines.txt](peach-hop-peak-lines.txt) | `801A1158` | `addi r31,r3,-25840` |
| Ice Climbers | [ice-climbers-hop-peak-lines.txt](ice-climbers-hop-peak-lines.txt) | `801A115C` | `addi r4,r1,8` |
| Pikachu | [pikachu-hop-peak-lines.txt](pikachu-hop-peak-lines.txt) | `801A1160` | `stw r30,24(r1)` |
| Samus | [samus-hop-peak-lines.txt](samus-hop-peak-lines.txt) | `801A1164` | `addi r3,r13,-29816` |
| Yoshi | [yoshi-hop-peak-lines.txt](yoshi-hop-peak-lines.txt) | `801A1168` | `stw r29,20(r1)` |
| Jigglypuff | [jigglypuff-hop-peak-lines.txt](jigglypuff-hop-peak-lines.txt) | `801A116C` | `stw r28,16(r1)` |
| Mewtwo | [mewtwo-hop-peak-lines.txt](mewtwo-hop-peak-lines.txt) | `801A129C` | `li r0,99` |
| Luigi | [luigi-hop-peak-lines.txt](luigi-hop-peak-lines.txt) | `801A12A0` | `stw r0,20(r31)` |
| Marth | [marth-hop-peak-lines.txt](marth-hop-peak-lines.txt) | `801A12A4` | `lwz r0,36(r1)` |
| Zelda | [zelda-hop-peak-lines.txt](zelda-hop-peak-lines.txt) | `801A12A8` | `lwz r31,28(r1)` |
| Young Link | [young-link-hop-peak-lines.txt](young-link-hop-peak-lines.txt) | `801A12AC` | `lwz r30,24(r1)` |
| Dr. Mario | [drmario-hop-peak-lines.txt](drmario-hop-peak-lines.txt) | `801A12B0` | `lwz r29,20(r1)` |
| Pichu | [pichu-hop-peak-lines.txt](pichu-hop-peak-lines.txt) | `801A12B4` | `lwz r28,16(r1)` |
| Mr. Game & Watch | [game-and-watch-hop-peak-lines.txt](game-and-watch-hop-peak-lines.txt) | `801A12B8` | `addi r1,r1,32` |
| Ganondorf | [ganondorf-hop-peak-lines.txt](ganondorf-hop-peak-lines.txt) | `801A12BC` | `mtlr r0` |
| Roy | [roy-hop-peak-lines.txt](roy-hop-peak-lines.txt) | `801A12C0` | `blr` |

On other stages they do nothing. Each hooks its own place, so they can all be on at once, alongside every other code in this folder's parent: the [Recovery Sweetspots](../recovery-sweetspots/README.md) and their [B0XX dots](../up-b-overlay/README.md), the [Side-B Double-Jump Height Indicators](../side-b-dj-height-indicators/README.md) (`8016E8E0` and `8016E8E8`), the [Randall Overlay](../randall-overlay/README.md) (`8016E8C8`), the [Randall Timer Minimap](../randall-timer-minimap/README.md) (`8016E750`), the [Blast Zone Overlay](../blast-zone-overlay/README.md) (`8016E8C0`), the [Double Jump Height](../double-jump-height/README.md) line (`80171AD8`), [Actionable Yellow-Green](../actionable/README.md), the invincibility codes, the [Air Dodge Ledge Lines](../airdodge-ledge-lines/README.md) (`80021A18`), the [Threat Range Lines](../threat-range-lines/README.md) (`802F390C`), the [Whole Cast Hop Peak Lines](../whole-cast-hop-peak-lines/README.md) (`80321900`) and the [Powershield Bubble](../powershield-bubble/README.md) (`80225298`).

## How it works

- **Hooks:** each code replaces one instruction that runs once per match, and creates its own GObj with a GX link 5 draw callback. Fox's and Falco's are in StartMelee: every other unconditional, non-branch instruction in it with no float register live across it is taken by the codes above or by Slippi's own (`8016E748`, `8016E74C` and `8016E904`), and Training Mode's frame counter uses `8016E744`. That left `8016E740` (`mr r31,r3`, just after the prologue) for Fox and the function's last instruction, `8016E930` (`blr`), for Falco. Everyone else's are in InitializePause, which only StartMelee calls (`8016E890`), unconditionally, once per match, after the players load: the 14 instructions before its first call but its first (`mflr r0`, left for a code that runs the function from the next instruction), and the 10 after its last call. They run once each per call, none is a branch but the last `blr`, and none touches a float, so no float register is live across them. Slippi's codes don't touch the function. A code whose instruction is a `blr` (Falco's and Roy's) ends with it, so it returns as the game would. Each hook keeps every register the native code might still need, `r0`, the link register and CR included, then runs the instruction it replaced.
- **Who's playing:** each frame the callback asks the game for each port's active fighter (`Player_GetEntity`, which follows Zelda and Sheik) and draws only if one of them is its character.
- **Floors:** the main floor's height at the middle and its ends are fixed numbers for each stage (Stadium's base layout's ends, which only count while it's transformed). Each platform is a fixed collision line ID. Every frame the code asks the game whether the line is on (`GrColl_CheckIfLineEnabled`, which Stadium's transformations turn off), then reads where its two ends are right now. That's how Fountain's moving platforms are followed, ends and all. A line spanning the middle is the top platform (lighter), and one on one side a side platform. One less than 1 above the main floor is sunk (a hidden Fountain platform sits 0.375 up, inside the stage) and gets no lines.
- **Blast zones:** the game's `Stage_GetBlastzoneLeft` and `Stage_GetBlastzoneRight`, which cut the highest lines. The hop lines stop well inside them.
- **Drawing:** one batch of 2-pixel lines, Training Mode's palette Sky Blue (`78C8FF`) and Gray (`A0A0A0`) at alpha 230, premultiplied, shaded the way `ShadedColor` in [src/laser_lines.h](../../src/laser_lines.h) shades them: 3/5 of each channel over the main floor, halfway to white over the top platform. The data table holds all six colors, and each floor in Draw's frame keeps its shade as an offset into them. Each floor's two lines, at its height plus the hop's, go from its left end less the hop's drift to its right end plus it (the character's numbers, from `D_REACHES`), each kept in Draw's frame with its colors' offset. Then lines of one hop and shade less than 0.5 apart in height (the events' `HOP_MERGE`) that overlap or meet within 0.05 (`HOP_JOIN`) become one, from the leftmost end to the rightmost, halfway between in height, until none do, as the events' `Hop_Merge` does (`Merge` in [hop-peak-lines.inc](hop-peak-lines.inc)). Each is dashed the way the events' are, fitted to its ends (`PeakFit` and `PeakFitted` in [src/peak_dashes.h](../../src/peak_dashes.h), as `Line`, `Fit` and `Fitted`): a short hop's dashes are 3 units long about every 5, and a full hop's 6 about every 12, spaced so a dash starts the line and one ends it. The patterns are in the data table, each a `PeakPattern`: a dash's length, how far apart they start, and a group of them and how far apart those start. Every hop line is at least a platform long, so it always has room for gaps. After the floors, the same batch gets each jump in the air's dots, half a unit long, at the highest floor's height (Draw's frame keeps the highest so far) plus the character's number. Each goes from the leftmost end of the floors as high (within 0.5, the events' `HOP_MERGE`, so both of Stadium's side platforms) less the character's reach for that jump, to the rightmost end plus it, cut to the blast zones (`Span`; each floor in Draw's frame keeps its ends). The dots are `PeakDots`': about every 1.5 for the first jump (as the Double Jump Height line's), and Kirby's and Jigglypuff's next four in groups (2 dots about every 6, 3 every 10, 4 every 15 and 5 every 20, the dots 1.5 apart), fitted the same way (`Span`, then `Fit` and `Fitted`), so a dot or group starts the line and one ends it, in the palette's Red (`FF4646`) made light the way the top platform's lines are: `FFA2A2`. Every highest line is more than two full hops' drift long, so it always has room for gaps and never needs `PeakStretch`. The lines are depth tested without writing depth (`GX_LEQUAL`, through `HSD_StateSetZMode`, which keeps HSD's state cache in sync), as the faint red in Fox's and Falco's up-B ring is ([Recovery Sweetspots](../recovery-sweetspots/README.md)): they're at z = 0, the plane the fighters move in, so anything solid in front of it, fighters, items and the stage's front, hides them, and the background behind doesn't.
- **Numbers:** [scripts/hop_peak_lines.py](../../scripts/hop_peak_lines.py) reads them from a vanilla ISO, the Whole Cast code's (its script's `numbers`). Everyone but Fox, Falco and Samus: the top of the character at each hop's peak ([scripts/jump_tops.py](../../scripts/jump_tops.py), the events' `JumpTops`), and at the peak of a double jump from a full hop's apex (the speed plus the rise after it, since a hop's first frame skips gravity); Kirby's and Jigglypuff's five add each jump's rise from its speed in their special attributes to the apex the next starts from. Fox and Falco: each jump's highest laser, walking the jump from the character's jump speed and gravity for every B press (`laser_heights.peak_laser`: a jump off the ground skips gravity on its first frame unless B comes on it, and gravity comes before the move after that), and the aerial laser's height from the character's skeleton, the same way Target Practice does ([scripts/laser_heights.py](../../scripts/laser_heights.py)); their highest double jump is the full hop's peak, plus the double jump's rise (its speed is the jump speed times `air_jump_v_multiplier`, with gravity from its first frame), plus the laser. Samus: each hop's peak and the highest double jump's, plus her cannon's height over her feet on the frame her aerial super missile spawns, posed from her skeleton ([scripts/samus_missile.py](../../scripts/samus_missile.py)). Each hop's reach past each floor's ends is its drift by its peak with the stick held (the events' `HopReach`, which [scripts/jump_reach.py](../../scripts/jump_reach.py)'s `hop` mirrors). Each jump in the air's reach past the highest floor's ends is a full hop's drift, then each jump's (`JumpReach` and `MultiJumpReach`, from the same script), added up. It also finds each stage's platform lines and main floor height and ends. The Tyro events work the heights and the hops' drift out from the live character instead.

| Stage | Main floor (y at x = 0) | Platform lines |
| --- | --- | --- |
| Fountain of Dreams | 0.0028 | 0, 1, 2 (they move) |
| Pokémon Stadium | 0 | 35, 36 (base layout) |
| Yoshi's Story | 0 | 1, 4, 5 (not Randall's) |
| Dream Land | 0.0088 | 0, 1, 2 |
| Battlefield | 0 | 2, 3, 4 |
| Final Destination | 0 | none |

The sources are the `.asm` files, one per character, which the script writes. Each holds only its character's numbers, the stage table and its hook, and includes the shared drawing code in [hop-peak-lines.inc](hop-peak-lines.inc). This folder sits outside `ASM/`, so the Tyro ISO build doesn't include it.

## Rebuild the text codes

With devkitPPC installed and `DEVKITPPC` set, from the repository root:

```sh
python -I scripts/hop_peak_lines.py melee.iso --write   # only when the numbers change
python -I scripts/build_hop_peak_lines_gecko.py
```

The first rewrites the `.asm` files from the ISO. The second assembles them with `bin/hgecko` into `build/hop-peak-lines.gct`, then writes each character's text file.

## Tests

[tests/test_hop_peak_lines_gecko.py](../../tests/test_hop_peak_lines_gecko.py) runs every text code in a PowerPC emulator, installed together the way the Gecko handler installs them, with each stage's collision lines in memory where the game keeps them. It checks that:

- There's one code for each character, the Ice Climbers' Popo's, each with its own free hook: Fox's and Falco's in StartMelee, everyone else's in InitializePause. Each creates its own GObj, then leaves every register as the instruction it replaced would, and the `blr` ones still return.
- Each legal stage draws two lines per floor at the right heights, colors and shades, each as far past the floor's ends as its hop drifts, side platforms' that meet as one, each in its own hop's dashes fitted to its ends, and the light red dots over its highest floor, as far past its ends as each jump reaches and fitted to them, for every code, worked out by hand for Fox and Marth on Battlefield (Marth's side platforms' full hop lines meeting), Falco on Final Destination and Kirby's V of five grouped lines, depth tested without writing depth. Every line has room for gaps. The hop lines stay well inside the blast zones, whatever they are, and the blast zones cut a highest line only where it would go past them.
- Dream Land's side platforms' lines stay apart for Fox and meet for Jigglypuff's full hop, halfway between in height.
- Stadium's highest lines go past both side platforms, and while it's transformed past the main floor's ends.
- Fountain's lines follow its side platforms (meeting for Jigglypuff when they're level) and go while one is sunk, and a platform whose line is off has none.
- A code draws nothing until its character is in the match, a CPU's or an opponent's counting, and Zelda's and Sheik's swap when she transforms. Nothing on other stages (where it never asks about a line, since the game's check hangs on one the stage doesn't have) or render passes.
- The heights and reaches are the Whole Cast code's, the patterns the events' `PeakShortHop`, `PeakFullHop` and `PeakDots`, the joining the events' `Hop_Merge` (`HOP_MERGE` and `HOP_JOIN`), and the line width, colors, shades and sunk height Target Practice's (its default Sky Blue and Gray in each of its three shades; the event also lets you pick the colors, which the codes don't).
- When `melee.iso` is at the repo root, the `.asm` files match what the script gives, Fox's and Falco's heights are Target Practice's (the highest double jump the ISO's full hop peak plus its double jump and laser, walked frame by frame too), Samus's are her super missile's (by hand too), each hop's reach is `HopReach`'s mirror ([tests/hop_reach.py](../../tests/hop_reach.py)) and each highest one the full hop's plus `JumpReach` (Fox's, Marth's and Kirby's by hand), the platform lines and main floor ends are the stages', and each hook replaces exactly the instruction the vanilla DOL has there. Only StartMelee calls InitializePause, always, after the players load, and the hooks are every instruction before its first call but the first and after its last, none a branch but the final `blr` or a float instruction, with no branch into them. With Slippi Launcher's netplay Dolphin installed, that Slippi's own codes leave the hooks and InitializePause alone.

The game functions are stubbed and the GX writes are recorded, so it checks what the codes ask to draw, not the picture.

```sh
python tests/test_hop_peak_lines_gecko.py -v
```

## Known limits

- **Untested in Dolphin and on Slippi.** They pass the emulator tests, but haven't been run in the real game yet.
- **Flat lines.** The events' hop lines follow each floor's shape, Yoshi's Story's ramps and Fountain's lips, and stop at walls and where something solid is in the way up. These codes' are a simpler version: level at each floor's height, out to its ends plus the drift, so on Yoshi's Story the main floor's lines run level over the ramps. Following the floor takes the events' whole stage search (about 6 KB a code), too much for 26 codes meant to be on at once.
- **Stadium's transformations.** While Stadium is transformed, the main floor's lines and the highest ones go past its base layout's main floor ends, and the codes don't see the transformations' own platforms.
- **The peak, not the whole jump.** A line is how high that hop gets, or the highest laser it can shoot. Lower targets take a laser shot earlier or later in the jump. The dots are the highest double jump; a double jump from lower in the hop tops out lower (the [Double Jump Height](../double-jump-height/README.md) code shows where yours will).
- **The hop's own pose.** The top of a character is measured in its jump's animation, so an aerial during the hop poses it differently, and its top can be higher or lower at the peak. The events' lines have the same limit.
- **One color each.** Two characters' codes draw in the same sky blue, gray and light red.
- **Vanilla only.** The numbers and line IDs are fixed, so a mod that changes the characters' jumps, animations or hurtboxes, Fox's or Falco's laser, or the legal stages' collision, would need them rebuilt.
- **Possible hook conflict.** Another custom code that also injects at one of these hooks would conflict with that character's code.
