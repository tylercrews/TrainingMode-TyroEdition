# Knockback Trajectory (Slippi Gecko code)

A standalone Slippi Gecko code for vanilla NTSC 1.02 Melee, including Slippi netplay and replays, for every character: [knockback-trajectory.txt](knockback-trajectory.txt) (**Knockback Trajectory**). It's Training Mode's [Knockback Trajectory](../../docs/KNOCKBACK-TRAJECTORY.md) global setting: when a hit launches a fighter, where its knockback carries it after its DI, so you can learn what your DI does and where a launched opponent will be.

It only reads the game and draws, so it can't cause a desync. Your opponent doesn't need it.

## What it draws

For every fighter (yours and your opponents', CPUs and Nana included, as in Training Mode), from the frame a hit's hitlag ends until the knockback runs out, a line from the fighter's feet:

- **Magenta** while it can't act: the hitstun it's still in.
- **Red** from the frame it can act on, for where the knockback keeps carrying it if it doesn't act.
- **An X** where a tumbling fighter would land in a knockdown, unless it techs. A hit too weak to tumble only lands, with no X.
- **A little circle around a ledge** it would grab on the way, instead of the X, if it isn't holding down ([when a launched fighter can grab](../../docs/KNOCKBACK-TRAJECTORY.md#grabbing-a-ledge)).
- **Bounces** off walls and ceilings a tumbling fighter hits hard enough, as the game does, and the end at a blast zone.

It starts after hitlag because that's when the game reads the DI ([how DI works](../../docs/KNOCKBACK-TRAJECTORY.md#how-di-works)). It's all behind the fighters and items, so it never covers a character. A fighter that's invisible shows nothing.

## Install

1. Open Slippi Launcher → Settings → Netplay → Manage Gecko Codes → Add.
2. Paste all of [knockback-trajectory.txt](knockback-trajectory.txt) into the box, its `$` title line included, and click Add. The launcher names the code from the `$` line, and says "Invalid Gecko code" without it. The `*` lines become its description, and it's added switched on.
3. Keep Slippi's standard required codes enabled and restart the game.
4. When the code changes, the version after its name goes up, like **v2**, so the same name and version is the same code. To update, add the new one and remove the old one: they hook the same place, so only one of them would run.

It hooks `8002785C`, outside StartMelee, so it can run alongside every other code in this folder's parent.

## How it works

- **Hook:** `8002785C`, the first instruction (`mflr r0`) of Audio_LoadStageAndCharAudio. Only StartMelee calls it (`8016E870`), once per match, right after Techchase Distances' hook. The other codes have taken StartMelee's own instructions, so this one wraps a function it calls: it runs the whole original from `80027860`, then sets the match up, and returns to StartMelee, whose next call sets the registers it reads first, so the return value goes unused.
- **Per match:** one GObj with a draw on GX link 4, and nothing else: no process and no memory of its own.
- **Drawing:** on the match camera's first pass (pass 0) of GX link 4, which it draws before the fighters (link 5) and items (6). For each port's fighter and Nana (`8003418C`) that's launched, [src/kb_trajectory.h](../../src/kb_trajectory.h), which Training Mode uses too, runs the game's frames forward from the fighter as it is: gravity, the air's friction and the knockback's slowdown, with PlCo's knockback constants, testing each frame's move with the game's own line check (`80051EC8`, mpCheckMultiple) against the stage's floors, walls and ceilings, and, once the fighter would be in its tumble or a fall, looking for a ledge with the game's own search (`80044164` and `800443C4`) on a copy of its collision data. The line is one batch of lines, 3 pixels wide at alpha 220 with no depth test, so the stage never hides it, as Training Mode draws it.
- **Rollback:** it keeps nothing between frames, so Slippi's rollback, which replays frames without drawing them, needs nothing done: each drawn frame works the flight out from that frame.

The C2 payload is position independent, with a one-time relocation of its data pointers, like the Air Dodge Ledge Lines'. Only a C2 code type is used, since Slippi's bootloader doesn't run Gecko conditionals. It's 5.9 KB. The draw uses about 4 KB of stack at the deepest, most of it the path ([notes/STACK-MEMORY.md](../../notes/STACK-MEMORY.md)).

## Rebuild the text code

With devkitPPC installed, from the repository root:

```sh
python scripts/build_knockback_trajectory_gecko.py
```

It writes `knockback-trajectory.txt` and `.gct`. Compiler scratch files stay under `build/knockback-trajectory-gecko`. The colors are `STUN_COLOR` and `FREE_COLOR` in [overlay.c](overlay.c), Training Mode's palette Magenta and Red: change them and rebuild for others.

## Tests

[tests/test_knockback_trajectory_gecko.py](../../tests/test_knockback_trajectory_gecko.py) runs the built code in a PowerPC emulator, with the fighters, the common data and the blast zones laid out in memory and stand-ins for the line check and the ledge search. It checks:

- Match start runs the original function with its argument first, then makes the GObj and its GX link 4 draw, relocates once, preserves the registers it must, and stops if the GObj can't be had. No other code in the folder uses the hook, and its width, alpha and colors are Training Mode's.
- That it draws exactly what Training Mode's Knockback Trajectory does, with each fighter copied byte for byte from Training Mode's own test of it: a tumble in the air, a knockdown under an X, a hit that only lands, bounces off walls and ceilings and a wall it can't bounce off twice, a circle around a ledge (and none when it can't grab it), a blast zone, every port and Nana, and nothing in hitlag, on the ground, or for an invisible or dead fighter.
- It draws only on pass 0, asks for every port and subfighter, and checks the whole stage's lines.
- It reads nothing past the end of vanilla's fighter data (`0x23EC` bytes).
- When `melee.iso` is at the repo root, that the hook is `mflr r0`, only StartMelee calls it, and what follows ignores what it returns, and the game functions match the map and MexTK's.

[tests/test_kb_trajectory.py](../../tests/test_kb_trajectory.py) checks the same overlay in Training Mode, against a model of the game's frames.

## Known limits

- **Magenta and red only.** Gecko codes can't read Training Mode's settings, so there's no color option: rebuild it with other colors for them.
- **Everyone's, yours too.** As in Training Mode, every launched fighter gets a line.
- **No input after hitstun**, the collision box as it is now, and no line for ground slides, as in [Training Mode](../../docs/KNOCKBACK-TRAJECTORY.md#known-limits).
