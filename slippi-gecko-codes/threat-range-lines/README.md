# Threat Range Lines (Slippi Gecko codes)

Standalone Slippi Gecko codes for vanilla NTSC 1.02 Melee, including Slippi netplay and replays, for every character. They draw lines on the floors around a character showing how far it can move in one burst: a dash, a short or full hop out of a dash, a wavedash in place (and how far that keeps sliding), or a drop through the platform it's standing on, in a dash a short hop, full hop or wavedash out of the dash, and in a run a short hop or wavedash out of the run.

There's a code for each whose lines it draws:

- [threat-range-lines-you.txt](threat-range-lines-you.txt) (**Threat Range Lines (You)**): your character's lines. Online, only yours; offline, the human player's on the lowest port. Seeing only your own range shows how you want to approach.
- [threat-range-lines-teammates.txt](threat-range-lines-teammates.txt) (**Threat Range Lines (Teammates)**): your teammates' lines, everyone else on your team in a teams match, for doubles. Outside a teams match it draws nothing.
- [threat-range-lines-opponents.txt](threat-range-lines-opponents.txt) (**Threat Range Lines (Opponents)**): everyone else's lines: everyone's but yours and your teammates'. Seeing your opponent's range is for footsies.
- [threat-range-lines-all.txt](threat-range-lines-all.txt) (**Threat Range Lines (All)**): every character's lines, online too. Lines for several characters are hard to tell apart where they cross, which is why the others split them.

Each of those also has a code for each line on its own, if you only want one: `-dash` (teal), `-short-hop` (sky blue), `-full-hop` (gray), `-wavedash` (lavender), `-wavedash-drift` (yellow) and `-drop` (blue), like [threat-range-lines-you-dash.txt](threat-range-lines-you-dash.txt) (**Threat Range Lines (You, Dash)**) or [threat-range-lines-opponents-wavedash.txt](threat-range-lines-opponents-wavedash.txt) (**Threat Range Lines (Opponents, Wavedash)**). That's 28 codes:

| Whose | Every line | Dash | Short hop | Full hop | Wavedash | Wavedash drift | Drop |
| --- | --- | --- | --- | --- | --- | --- | --- |
| You | [you](threat-range-lines-you.txt) | [you-dash](threat-range-lines-you-dash.txt) | [you-short-hop](threat-range-lines-you-short-hop.txt) | [you-full-hop](threat-range-lines-you-full-hop.txt) | [you-wavedash](threat-range-lines-you-wavedash.txt) | [you-wavedash-drift](threat-range-lines-you-wavedash-drift.txt) | [you-drop](threat-range-lines-you-drop.txt) |
| Teammates | [teammates](threat-range-lines-teammates.txt) | [teammates-dash](threat-range-lines-teammates-dash.txt) | [teammates-short-hop](threat-range-lines-teammates-short-hop.txt) | [teammates-full-hop](threat-range-lines-teammates-full-hop.txt) | [teammates-wavedash](threat-range-lines-teammates-wavedash.txt) | [teammates-wavedash-drift](threat-range-lines-teammates-wavedash-drift.txt) | [teammates-drop](threat-range-lines-teammates-drop.txt) |
| Opponents | [opponents](threat-range-lines-opponents.txt) | [opponents-dash](threat-range-lines-opponents-dash.txt) | [opponents-short-hop](threat-range-lines-opponents-short-hop.txt) | [opponents-full-hop](threat-range-lines-opponents-full-hop.txt) | [opponents-wavedash](threat-range-lines-opponents-wavedash.txt) | [opponents-wavedash-drift](threat-range-lines-opponents-wavedash-drift.txt) | [opponents-drop](threat-range-lines-opponents-drop.txt) |
| All | [all](threat-range-lines-all.txt) | [all-dash](threat-range-lines-all-dash.txt) | [all-short-hop](threat-range-lines-all-short-hop.txt) | [all-full-hop](threat-range-lines-all-full-hop.txt) | [all-wavedash](threat-range-lines-all-wavedash.txt) | [all-wavedash-drift](threat-range-lines-all-wavedash-drift.txt) | [all-drop](threat-range-lines-all-drop.txt) |

They're Training Mode's **Threat Lines (You)**, **(Team)** and **(Opps)** global settings (All is all three On), and its Line Colors & Threat Lines page's line On/Offs, built from the same [src/threat_lines.h](../../src/threat_lines.h), so they draw the same lines. [docs/THREAT-RANGE-LINES.md](../../docs/THREAT-RANGE-LINES.md) has how the ranges are worked out and every character's.

They only read the game and draw, so they can't cause a desync. Your opponent doesn't need them.

## What they draw

- **Teal:** the dash, on the floor the character stands on, as far as the initial dash goes before it would become a run.
- **Sky blue:** a short hop out of a dash, on every floor it can land on.
- **Gray:** a full hop out of a dash, on every floor it can land on.
- **Lavender:** a wavedash in place (no dash first) at the shallowest angle, just under the floor the character stands on, out to where it can act.
- **Yellow, fainter:** the wavedash drift, on from the lavender line's end to where the wavedash stops sliding by itself. A jump, shield or smash attack out of a wavedash starts from wherever along it you press it. Luigi slides 57 more units and the Ice Climbers 33, while most of the cast slides 13 or less.
- **Blue:** a drop through the platform the character stands on, drifting forward, on the floors below it.

In a dash the teal line's back half follows the character, and its front half runs from the character to where the dash ends, shrinking as it goes. The others switch to what the character can do out of the dash at its speed, in front of it only, so a jump late in the dash still lands inside them: sky blue a short hop, gray a full hop and lavender a wavedash, with yellow past both of its ends, as in a run below.

In a run they switch to what the character can do out of the run at its speed, in front of it only:

- **Sky blue:** a short hop, on every floor it can land on.
- **Lavender:** a wavedash at the shallowest angle, just under the floor it's running on.
- **Yellow, fainter:** the wavedash drift, past both of the lavender line's ends.

These are Training Mode's default line colors, which its Global Settings let you change. The codes can't read those, so they always use the defaults. They're the same colors as the [Hop Peak Lines](../hop-peak-lines/README.md) (sky blue short hop, gray full hop), so a hop's line on the floor matches its peak line in the air.

Each (in a dash too) runs from as far back as it can land (holding back) to as far forward, measured from where it would press jump, so it can start behind the character, with the short tick down at the back end.

Each hop's line runs from its shortest landing (fast falling on the first frame it can, holding back) to its farthest (no fast fall, holding forward), with a short tick down where it starts and a taller tick up where it ends, so where ranges overlap you can still see where each starts and stops. The dash, the drop and the wavedash in place start at the character. Every line is mirrored behind it, and on each floor the farthest-reaching one is drawn first, so the shorter ones sit on top. The teal dash line is drawn last, over every character's other lines and ticks, so it always shows. The lavender wavedash line sits just under its floor and under the other lines, so it doesn't fight the dash line for the same spot, and the yellow drift line is on the same level under it. Standing, the hops leave the dash on its earliest frame with the most speed: dash frame 2, or 4 for Captain Falcon and 3 for Ganondorf. They're 3 pixels wide, and nothing hides them.

The floors are the stage's own, read live, moving platforms included. A hop can't fall through a platform in Melee, so the floor under one shows its hop lines only past the platform's edges.

On the ground the lines are where the character stands. In the air they don't move, and after it lands they wait until it can act again, so a wavedash slides across them. A dash's teal line keeps its back half whole behind the character, since it can dash back from wherever it is, and its front half shrinks up to where the dash ends; a dash again the same way (a foxtrot) makes it whole again. Its other lines follow the character. A run's lines follow the character. A jump or wavedash out of a dash or run keeps the lines where it pressed jump. Getting hit or teching hides them until the character is on the ground again.

Ice Climbers' lines are Popo's. Nana, the bosses and other characters outside the cast get none, and so does a character that's KO'd or on the revival platform.

## Install

1. Open Slippi Launcher → Settings → Netplay → Manage Gecko Codes → Add.
2. Paste all of **one** code's text file (above) into the box, its `$` title line included, and click Add. The launcher names the code from the `$` line, and says "Invalid Gecko code" without it. The `*` lines become its description, and it's added switched on.
3. Keep Slippi's standard required codes enabled and restart the game.
4. When a code changes, the version after its name goes up, like **v2**, so the same name and version is the same code. To update, add the new one and remove the old one: they hook the same place, so only one of them would run.

**Enable only one** Threat Range Lines code: they all hook the same place, so you can't add a one-line code to another one. A Gecko hook that runs once a match is hard to find, and there aren't enough free ones for a code per line. Any one of them can run alongside every other code in this folder's parent, since none of them hooks InitHUD: [Actionable Yellow-Green](../actionable/README.md), the [Invincibility Overlay](../invincibility-overlay/README.md) and [Stoplight](../invincibility-stoplight/README.md), the [Hitbox Trails](../hitbox-trails/README.md), the [Randall Overlay](../randall-overlay/README.md) and [Timer Minimap](../randall-timer-minimap/README.md), the [Blast Zone Overlay](../blast-zone-overlay/README.md), the [Side-B Double-Jump Height Indicators](../side-b-dj-height-indicators/README.md), the [Double Jump Height](../double-jump-height/README.md) line, the [Hop Peak Lines](../hop-peak-lines/README.md) (each character's and the [whole cast](../whole-cast-hop-peak-lines/README.md)), the [Recovery Sweetspots](../recovery-sweetspots/README.md) and their [B0XX dots](../up-b-overlay/README.md), the [Air Dodge Ledge Lines](../airdodge-ledge-lines/README.md) and the [Powershield Bubble](../powershield-bubble/README.md).

## How they work

- **Hook:** `802F390C`, the first instruction (`mflr r0`) of InitHUD. Only StartMelee calls it (`8016E8BC`), unconditionally, once per match, after the stage, camera and players are set up, and no other code here or in Slippi's own set touches it. Each code runs the whole original from `802F3910`, then forgets the last match's lines and creates one GObj for the match with a GX link 5 draw, and returns to StartMelee, which doesn't use the return value.
- **Drawing:** on the match camera's second pass, for each port's main fighter (Fighter_GetSubcharGObj, `8003418C`, never Nana) that's shown, two batches of `GX_LINES`: the lines' black outline, 6 pixels wide and a little longer at each end, then the lines but the dash, 3 pixels wide. Each is floor by floor, the wavedash's drift and the wavedash first (0.75 units below their floor) and then the lines from the farthest-reaching, then their ticks, or none when there's nothing to draw. After every fighter's, each one's dash line gets a batch of its own on top, the last port first: the last fighter planned keeps its plan, and the rest work out their floors again. "You" online is the local port only: Slippi's in-game scene (major 8, minor 2) with its online data buffer (`R13 - 0x49E4`), whose first byte is the local port. Offline, it's the lowest port PlayerBlock_LoadSlotType (`8003241C`) gives 0, a human. A teammate is another port on your team, its player block's team byte (`80453080 + port * E90 + 47`), in a teams match (`8046DB70`, MatchInfo + 24D0), and an opponent is anyone else, everyone with no human. The You code shows yours, the Teammates code your teammates', the Opponents code your opponents', and the All code every port. A one-line code plans and draws only its line.
- **Floors:** the stage's collision through the game's own pointers, each enabled floor line (Line_CheckIfEnabled, `80054ED8`), so the codes follow moving platforms and Pokémon Stadium's transformations.
- **Placing them:** `ThreatLines_Track` in the shared header, from the fighter's state and the floor line it stands on: landing lag (Landing, LandingFallSpecial and LandingAir until they can act), a dash, run or jumpsquat out of them, and knockback and techs. A port that stops being shown, another fighter in the slot, a KO and a new match all start its lines over.
- **The ranges:** each frame the header flies each hop's farthest and shortest flight and the drop to every floor's height, with the character's own attributes and a small table from [scripts/threat_ranges.py](../../scripts/threat_ranges.py), which steps through each character's dash and takeoff with its attributes from the vanilla ISO. In a run it flies the run's short hop from the character's ground speed and works out the wavedash, with PlCo's friction and air dodge values. In a dash it flies the short and full hop from the dash's ground speed the same way, and works out the wavedash.

The C2 payload is position independent, with a one-time relocation of its data pointers, like the Air Dodge Ledge Lines'. It keeps each port's line position in its own data between frames, and works out each frame's floors on the stack. Only a C2 code type is used, since Slippi's bootloader doesn't run Gecko conditionals.

## Rebuild the text codes

With devkitPPC installed, from the repository root:

```sh
python scripts/build_threat_range_lines_gecko.py
```

It writes the 28 codes' `.txt` and `.gct`: the Teammates codes built with `-DTEAMMATES`, the Opponents codes with `-DOPPONENTS` and the All codes with `-DALL`, and each one-line code with `-DLINES=THREAT_LINE_BIT(THREAT_DASH)` and so on. Compiler scratch files stay under `build/threat-range-lines-<code>-gecko`.

## Tests

[tests/test_threat_range_lines_gecko.py](../../tests/test_threat_range_lines_gecko.py) runs the 28 built codes in a PowerPC emulator, with the game functions stubbed, and the fighters, their teams, a Battlefield-like stage's collision and PlCo's data laid out in memory. Each draw is checked against [tests/test_threat_lines.py](../../tests/test_threat_lines.py)'s replay of the header. It checks:

- Match start runs the original InitHUD first, then creates the GObj and its draw, relocates once, preserves the registers it must, and skips the draw if the GObj can't be made. The codes use the same hook, and no other code in the folder uses InitHUD.
- Every character's lines on the floor and on a platform, on every floor, with their ticks and colors; the drop at PlCo's speed; switched-off and disabled lines skipped; nothing moving in the air; starting in the air; landing on a platform; knockback and teching hiding them until the ground; a wavedash sliding across them until it can act; a dash's line following it behind and ending ahead where the dash does, starting over with a foxtrot, while its short hop, full hop and wavedash follow; each fighter's dash line drawn after every fighter's other lines; and a run's short hop and wavedash following the character, right and left, with no double jump line.
- The You code: not a CPU, offline only the lowest human, and online only the local player. The Teammates code: everyone else on your team in a teams match, a human teammate too, online the local player's team, and nobody outside a teams match. The Opponents code: everyone else, another human too, online everyone but the local player, and everyone with no human. The All code: every fighter, online too, without asking who's human.
- Each one-line code drawing only its line, for each of You, Teammates, Opponents and All.
- Nothing for Nana, characters outside the table, KO'd or reviving fighters, other render passes, or no fighters, and starting over for another fighter in the slot, a port that stops being shown and a new match.
- **The same as Training Mode:** with devkitPPC, each code and Training Mode's stage overlay ([tests/threat_lines_probe.c](../../tests/threat_lines_probe.c)), with the same rows On and in teams matches for Teammates, go through the same moves, a human Fox and a CPU Peach jumping onto platforms, landing, falling to the floor, getting hit, then dashing, running and wavedashing, and draw the same vertices.
- With Slippi Launcher's netplay Dolphin installed, that Slippi's own codes leave InitHUD alone; with `melee.iso` at the repo root, that the hook is InitHUD's `mflr r0`, only StartMelee calls it, and the game functions match the map.

The renderer is stubbed, so it checks what the codes ask the game to draw, not the picture. The drawing tests need `melee.iso` for the characters' attributes.

```sh
python tests/test_threat_range_lines_gecko.py -v
```

## Known limits

- **Untested in Dolphin and on Slippi.** They pass the emulator tests, but haven't been run in the real game yet.
- **Rollback.** The lines follow the frames the game draws, so after a rollback a jump's lines can start from where you were a frame or so before you really left the ground.
- **Burst movement from standing, a dash or a run only:** not a jump with other momentum, Peach's float, a hop that passes under a platform and comes down past its edge, or the slide after a hop's landing (see the doc). A run's or dash's back hops use the forward animations' collision boxes.
- **Vanilla characters.** The distances are vanilla 1.02's. A mod that changes a character's attributes or scripts won't match.
- **Possible hook conflict.** Another custom code that injects at `802F390C` would conflict.
