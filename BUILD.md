# Build

Just want to play? You don't need to build anything: use the patcher in the `Install` folder (see [Install](README.md#install) in the README).

You need your own vanilla NTSC 1.02 Super Smash Bros. Melee ISO. Copy it into the repo folder as `melee.iso` (ISOs are gitignored). The build leaves it alone and writes the patched game next to it as `TM-Tyro-<version>.iso`, like `TM-Tyro-V1.4.1T11.iso`. Open that in Dolphin like any other game. Run every command from the repo folder.

## Windows

1. Install [devkitPro](https://github.com/devkitPro/installer/releases/latest) with the GameCube package, in its default folder (`C:\devkitPro`).
2. Double-click `windows_setup.bat`. It opens devkitPro's MSYS2 terminal in the repo folder, with the compiler on its path.
3. In that terminal, type `./build.sh melee.iso` and press Enter.

Don't double-click `build.sh`. It isn't a Windows program, so Windows opens it in a text editor (like Notepad++) instead of running it. Run it from the terminal `windows_setup.bat` opens, and not from Git Bash either: to `build.sh`, Git Bash looks like Linux, so it picks the Linux tools and stops with `gc_fst: cannot execute binary file`. The Windows tools, xdelta included, come with the repo.

## macOS

1. Install devkitPro's pacman ([Getting Started](https://devkitpro.org/wiki/Getting_Started)), then the GameCube tools: `sudo dkp-pacman -S gamecube-dev`.
2. Install xdelta with [Homebrew](https://brew.sh): `brew install xdelta`.
3. Open a new terminal, so `DEVKITPPC` is set, and run `./build.sh melee.iso`.

The tools in `bin/` are for Apple Silicon. On an Intel Mac, build [gc_fst](https://github.com/AlexanderHarrison/gc_fst), [hmex](https://github.com/AlexanderHarrison/cdat) and [hgecko](https://github.com/AlexanderHarrison/hgecko) yourself and replace `bin/gc_fst`, `bin/hmex` and `bin/hgecko` with them, since that's what `build.sh` uses there.

## Linux

1. Install devkitPro's pacman ([Getting Started](https://devkitpro.org/wiki/Getting_Started#Unix-like_platforms)), then the GameCube tools: `sudo dkp-pacman -S gamecube-dev` (`sudo pacman -S gamecube-dev` on Arch).
2. Install xdelta3 with your package manager, like `sudo apt install xdelta3`.
3. Open a new terminal, so `DEVKITPPC` is set, and run `./build.sh melee.iso`.

WSL works the same way. If the tools in `bin/` don't run on your system (usually a libc mismatch), build them from the [gc_fst](https://github.com/AlexanderHarrison/gc_fst), [hmex](https://github.com/AlexanderHarrison/cdat) and [hgecko](https://github.com/AlexanderHarrison/hgecko) repos. On NixOS, `nix develop` sets everything up.

## Build options

- `./build.sh melee.iso`: a development build, with the L/R + Z debug console.
- `./build.sh melee.iso release`: an optimized build without the console, from a fresh copy of `melee.iso`. It also packages `TM-Tyro-<version>.zip`, with patchers so other people can patch their own ISO without building anything (on macOS and Linux it needs `zip`).
- `./build.sh melee.iso build/edgeguard.dat`: rebuild just one event's module (any `.dat` in `build/`), which is much faster while you're working on that event.
- `./build.sh --version`: print the version and the output file's name.

If a tool says `$DEVKITPPC environment variable is not set!`, devkitPro's environment isn't loaded yet. Open a new terminal, or on Windows use the one `windows_setup.bat` opens. More detail is in [DEVELOPMENT.md](DEVELOPMENT.md#compilation).
