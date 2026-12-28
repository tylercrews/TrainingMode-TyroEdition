# Techchase Distances (Slippi Gecko codes)

A standalone Slippi Gecko code for vanilla NTSC 1.02 Melee, including Slippi netplay and replays, for every character: [techchase-distances.txt](techchase-distances.txt) (**Techchase Distances**). It's Training Mode's [Techchase Distances](../../docs/TECHCHASE-DISTANCES.md) global setting, in orange: when a fighter gets knocked down, where each of its tech and getup options ends up, so you can learn where to run to punish each one, against real players too.

There are two, so enable only one:

| Code | The line, its ticks and the ^ or v |
| --- | --- |
| [Techchase Distances](techchase-distances.txt) | Almost solid, with the getup attack drawn over them, as in Training Mode |
| [Techchase Distances Opaque Line](techchase-distances-opaque.txt) | Solid orange, drawn over the getup attack so it doesn't tint them |

The getup attack is just as see-through in both.

It only reads the game and draws, so it can't cause a desync. Your opponent doesn't need it.

## What it draws

In orange, for every fighter (yours and your opponents', CPUs and Nana included, as in Training Mode), from the moment it lands knocked down until its option ends:

- **A line along the floor**, almost solid, from where its left roll would stop to where its right one would. It follows the floor's slopes, and stops where the floor ends at a ledge or a platform's edge, as the rolls do.
- **Ticks across the line**, up and down, at both ends and where it lies or landed, its in-place option.
  - After a tech, the ticks are tech left, tech in place and tech right, from where the landing's knockback slide stops, since the slide carries on through the tech. They stay there through the roll.
  - After a missed tech, they're the getup rolls left and right, and the getup stand or attack in place, from where it lies once its slide stops. During the bounce they're the face-down rolls, since that's the roll the game gives a stick held through it, face up or down. They follow it while it's down (a hit or a jab reset can push it), the bounce included (the game calls it airborne, but the character stays on the floor), then stay where it got up from.
- **After a missed tech, its getup attack's hitboxes**, drawn like the see-through [Hitbox Trails](../hitbox-trails/README.md): every frame each hitbox is out, joined into capsules, around where it lies. The first hit is brighter and the later ones fainter, so the brighter side is the side that hits first, and when the first hit covers both sides, both are bright. They're as see-through as Training Mode draws them with Hitbox Trails See-Thru on, so the stage and the line show through.
- **A ^ (face up) or v (face down)** above the getup attack. Which way a character lies decides which side its getup attack hits first, so this is for learning to read it from the character. The game decides it on the landing frame, from the character's pose ([how](../../docs/TECHCHASE-DISTANCES.md#which-way-it-lies)).
- **Once it gets up some other way** (a getup stand or roll), the getup attack and its ^ or v go away, since they were a little distracting once it can't attack. The line and ticks stay.

It's all behind the fighters and items, so it never covers a character: the line and ticks over the stage, and the hitboxes hidden behind the stage like the hitbox trails. A fighter that's invisible shows nothing. [Training Mode's doc](../../docs/TECHCHASE-DISTANCES.md#the-rolls-and-getup-attacks) lists every character's rolls and getup attacks, which side each hits first, face up and face down.

## Install

1. Open Slippi Launcher → Settings → Netplay → Manage Gecko Codes → Add.
2. Paste all of the code you want's text file into the box, its `$` title line included, and click Add. The launcher names the code from the `$` line, and says "Invalid Gecko code" without it. The `*` lines become its description, and it's added switched on.
3. Keep Slippi's standard required codes enabled and restart the game.
4. When the code changes, the version after its name goes up, like **v2**, so the same name and version is the same code. To update, add the new one and remove the old one: they hook the same place, so only one of them would run. The same goes for switching between the two codes.

It hooks `8026D018`, outside StartMelee, so it can run alongside every other code in this folder's parent.

## How it works

- **Hook:** `8026D018`, the first instruction (`mflr r0`) of Items_InitItemSpawnThinkStruct. Only StartMelee calls it (`8016E86C`), once per match, after the items are set up. The other codes have taken StartMelee's own instructions, so this one wraps a function it calls: it runs the whole original from `8026D01C`, then sets the match up, and returns to StartMelee, which doesn't use the return value.
- **Per match:** one GObj with about 7 KB of `HSD_MemAlloc`'d userdata (the tracking below, freed with the match), a process at priority 22, after the fighters and items, and a draw on GX link 4.
- **Tracking:** [src/techchase_distances.h](../../src/techchase_distances.h)'s `TCD_Track`, which Training Mode uses too, follows each port's fighter and Nana (`8003418C`): placed where its knockback slide stops on every frame it's down, running the game's slide physics forward with the floor's friction (`80084A40`, Stage_GetGroundFrictionMultiplier) and PlCo's knockback constants, kept through the getup that follows, and for a tech placed on its first frame (where it landed, before the roll moves it) and kept through the roll. A state's frames are the animation's (`0x894`), since Training Mode's own count is in m-ex's addition to the fighter's data, which vanilla Melee doesn't have. Training Mode tracks as it draws, but here the process does it once a simulated frame, because Slippi's rollback replays frames without drawing them, often the very landing whose tech it mispredicted, and a tech is only placed on its first frame. Each frame's tracking is kept, 16 frames of it, stamped with the match frame (MatchInfo `0x8046B6A0` + `0x24`), so a replayed frame starts from the tracking of the frame before it, as it did the first time. That holds whether or not Slippi's savestate puts the match heap back, so a rollback ends up drawing what a game without one draws.
- **Drawing:** on the match camera's first pass (pass 0) of GX link 4, which it draws before the fighters (link 5) and items (6). For each fighter tracked on the last frame, still in its slot and not invisible: the line, ticks and mark as one batch of lines, 3 pixels wide at alpha 235 (almost solid, as Training Mode's) with no depth test, so the stage never hides them; then the getup attack's capsules with the game's hitbox renderer (`80008FC8`, Develop mode's hitbox display), the later hits at alpha 48 first (a little more opaque than the See-Thru Hitbox Trails' history, 32) and the first hit at the trails' current alpha (96) over them, as Training Mode draws them with See-Thru on. The Opaque Line code draws the lines at alpha 255, after the capsules. The capsules depth test, so the stage hides what's behind it, and the fighters draw over all of it. The floor comes from the live collision (`Line_CheckIfEnabled`, `80054ED8`), following each floor line into the next and stopping where the floor ends.
- **The table:** [src/techchase_distances_data.h](../../src/techchase_distances_data.h), which [scripts/techchase_distances.py](../../scripts/techchase_distances.py) reads from a vanilla ISO: each character's tech rolls (PassiveStandF and B) and getup rolls (DownFoward and DownBack, face up and down), as the root motion's distance times the model's scale, and its getup attacks' hitboxes (DownAttackU and D), posed on each frame they're out.

The C2 payload is position independent, with a one-time relocation of its data pointers, like the Air Dodge Ledge Lines'. Only a C2 code type is used, since Slippi's bootloader doesn't run Gecko conditionals. It's 15.0 KB, most of it the getup attacks' table.

## Rebuild the text code

With devkitPPC installed, from the repository root:

```sh
python scripts/build_techchase_distances_gecko.py
```

It writes both codes' `.txt` and `.gct`. The Opaque Line one is the same source with `OPAQUE_LINE` defined. Compiler scratch files stay under `build/techchase-distances-gecko`. The color is `COLOR` in [overlay.c](overlay.c), Training Mode's palette Orange: change it and rebuild for another.

## Tests

[tests/test_techchase_distances_gecko.py](../../tests/test_techchase_distances_gecko.py) runs each built code in a PowerPC emulator, with the fighters and the stage's floor lines laid out in memory. It checks (for the Opaque Line code, the same draw with the lines solid and last):

- Match start runs the original function with its argument first, then makes the GObj, its tracking, its process and its GX link 4 draw, relocates once, preserves the registers it must, and stops if the GObj or the memory can't be had. No other code in the folder uses the hook, and its width, color and getup attack alphas are Training Mode's.
- That it draws exactly what Training Mode's Techchase Distances (set to Orange, with Hitbox Trails See-Thru on) does, frame by frame, run through Training Mode's own test of it: tech rolls and tech in place each way, every character's missed tech face up and face down, getup rolls after a hit and a jab reset, the knockback slide of Slippi replays' missed techs and a tech, a roll out of the bounce, a slide off a platform, slopes and ledges, every port and Nana, and nothing for an invisible, dead or airborne fighter, a tech first seen mid-roll, or once the option ends.
- Rollback, with and without the match heap put back: a tech predicted as a missed tech and replayed from the landing, a replay from the middle of a roll (1, 3 and 7 frames back), a slide rolled back to a shorter one, and a getup that came sooner than predicted, each ending up the same as Training Mode's run of the real frames. A paused frame, or a frame tracked twice, changes nothing.
- It draws only on pass 0, and nothing before the first frame tracked, for another fighter in the slot, or for one that's gone.
- It reads nothing past the end of vanilla's fighter data (`0x23EC` bytes).
- When `melee.iso` is at the repo root, that the hook is `mflr r0`, only StartMelee calls it, after the items are set up, and ignores what it returns, and the game functions match the map and MexTK's.

[tests/test_techchase_distances.py](../../tests/test_techchase_distances.py) checks the same overlay in Training Mode, and the table against the ISO.

## Known limits

- **Orange only.** Gecko codes can't read Training Mode's settings, so there's no color option: rebuild it with another `COLOR` for one.
- **Everyone's, yours too.** As in Training Mode, every fighter gets its lines, so in doubles your own and your teammate's show as well as your opponents'.
- **Pushes and walls.** It's drawn from where the knockback slide stops on its own, so a fighter pushing it, or a wall it slides into, moves it somewhere else ([the slide](../../docs/TECHCHASE-DISTANCES.md#the-knockback-slide)).
- **The getup attack's standard pose.** Its hitboxes are the animation's, from where the fighter lies and the way it faces. The real ones are in the same places, since a getup attack doesn't move.
