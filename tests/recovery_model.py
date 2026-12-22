"""src/recovery_punish.h's tables and fuses, modeled for the tests.

MOVES and STATES are parsed from the header, so a new row is tested without a change here:
test_recovery_punish.py checks each against the disc's scripts and against Training Mode's drawing, and
test_recovery_punish_gecko.py against the Gecko code's.
"""
from pathlib import Path
import re

from test_fox_up_b_fuse_gecko import (BACKING, CYAN, FIRE_COLOR, FIRE_HALF, GREEN, INV_COLOR, LIFT, MAGENTA, PAD,
                                      SAFE_COLOR, SAFE_HALF, SPARK, SPARK_H, SPARK_W, UNIT, expected_invincibility)

ROOT = Path(__file__).resolve().parents[1]
HEADER = (ROOT / "src/recovery_punish.h").read_text(encoding="utf-8")
SAFE, HIT, INVULNERABLE = range(3)
WHAT = {"RECOVERY_SAFE": SAFE, "RECOVERY_HIT": HIT, "RECOVERY_INVULNERABLE": INVULNERABLE}
GAP = int(re.search(r"#define RECOVERY_GAP (\d+)", HEADER)[1])
MAX_WINDOWS = int(re.search(r"#define RECOVERY_WINDOWS (\d+)", HEADER)[1])


def fighter_kinds():
    text = (ROOT / "MexTK/include/fighter.h").read_text(encoding="utf-8", errors="replace")
    names = re.findall(r"^\s*(FTKIND_\w+),", text, re.M)
    assert names[:2] == ["FTKIND_MARIO", "FTKIND_FOX"]
    return {name: i for i, name in enumerate(names)}


def between(start, end):
    at = HEADER.index(start)
    return re.sub(r"/\*.*?\*/", "", HEADER[at:HEADER.index(end, at)], flags=re.S)


KINDS = fighter_kinds()
# {name: (frames, [(start, end, what)])}
MOVES = {name: (int(frames), [(int(a), int(b), WHAT[w]) for a, b, w in re.findall(r"\{(\d+), (\d+), (\w+)\}", rest)])
         for name, frames, rest in re.findall(r"\[(MOVE_\w+)\] = \{(\d+), \{(.*?)\}\},",
                                              between("recovery_moves[] = {", "\n};"), re.S)}
ROWS = re.findall(r"\{(\d+), (FTKIND_\w+), (MOVE_\w+), (\d+)(?:, (\d+), (\d+))?\}", between("recovery_states[] = {", "\n};"))
# [(state, fighter kind, move name, the move's frame it starts on)]
PLAYABLE = range(KINDS["FTKIND_ROY"] + 1)  # Nana included.
STATES = [(int(state), KINDS[kind], move, int(start)) for state, kind, move, start, *_ in ROWS if kind != "FTKIND_ANY"]
# A row for anyone (FTKIND_ANY) is everyone's without a row of their own before it.
for state, kind, move, start, *_ in ROWS:
    if kind == "FTKIND_ANY":
        own = {k for s, k, *_ in STATES if s == int(state)}
        STATES += [(int(state), k, move, int(start)) for k in PLAYABLE if k not in own]
assert all(kind != "FTKIND_ANY" for i, (state, kind, *_) in enumerate(ROWS) if any(row[0] == state for row in ROWS[i + 1:]))
AIR_DODGE = int(re.search(r"#define AIR_DODGE_STATE (\d+)", HEADER)[1])
# {(state, fighter kind): (what its code counts down from, which of the move's variables)}
TIMERS = {(int(state), KINDS[kind]): (int(timer), int(var)) for state, kind, _, _, timer, var in ROWS if timer}
assert between("recovery_states[] = {", "\n};").count("MOVE_") == len(ROWS)
# The grapples' hang, which no state has a row for: Recovery_Now goes to it from latched.
HANG = "MOVE_GRAPPLE_HANG"
assert MOVES and STATES and {row[2] for row in STATES} | {HANG} == set(MOVES)
# {(the latched state, fighter kind): where its chain item is in the fighter}
CHAINS = {(361, KINDS["FTKIND_LINK"]): 0x2238, (361, KINDS["FTKIND_YOUNGLINK"]): 0x2238,
          (358, KINDS["FTKIND_SAMUS"]): 0x223C}
SWINGING, PULLING, HANGING = 6, 7, 8  # The chain's states.
LONG = int(re.search(r"#define FUSE_LONG (\d+)", HEADER)[1])


def unit(frames):
    """How wide a frame is: a long move's fuse is a third of the size."""
    return UNIT / 3 if frames > LONG else UNIT


def state_frames(state, kind, name, start):
    """The move's frames this state shows: up to the state after it, or the move's end. A move with no
    set end (0 frames) is on its frame 0 with a hitbox out and on 1 without."""
    if not MOVES[name][0]:
        return range(2)
    if (state, kind) in TIMERS:
        return range(start, start + TIMERS[state, kind][0])
    later = [at for _, k, move, at in STATES if (k, move) == (kind, name) and at > start]
    return range(start, min(later, default=MOVES[name][0]))


def segments(frames, windows):
    """The move end to end, the safe parts included: [(start, end, what)]."""
    out, at = [], 0
    for start, end, what in windows:
        if start > at:
            out.append((at, start, SAFE))
        out.append((start, end, what))
        at = end
    return out + ([(at, frames, SAFE)] if at < frames else [])


def what_at(windows, frame):
    return next((what for start, end, what in windows if start <= frame < end), SAFE)


def tint(windows, frame, invulnerable=False):
    what = what_at(windows, frame)
    return MAGENTA if what == HIT else CYAN if invulnerable or what == INVULNERABLE else GREEN


def expected_move(x, y, z, frames, windows, frame):
    """A move's fuse as quads: the backing, what's left of each segment, the spark."""
    size = unit(frames)
    left, cy, parts = x - frames * size / 2, y + LIFT, segments(frames, windows)
    half = {SAFE: SAFE_HALF, HIT: FIRE_HALF, INVULNERABLE: SAFE_HALF}
    color = {SAFE: SAFE_COLOR, HIT: FIRE_COLOR, INVULNERABLE: INV_COLOR}
    quads = [(left + a * size - (PAD if i == 0 else 0), cy - half[what] - PAD,
              left + b * size + (PAD if i == len(parts) - 1 else 0), cy + half[what] + PAD, BACKING)
             for i, (a, b, what) in enumerate(parts)]
    quads += [(left + max(a, frame) * size, cy - half[what], left + b * size, cy + half[what], color[what])
              for a, b, what in parts if frame < b]
    spark = left + frame * size
    quads.append((spark - SPARK_W, cy - SPARK_H, spark + SPARK_W, cy + SPARK_H, SPARK))
    return [[(x0, y0, z, c), (x1, y0, z, c), (x1, y1, z, c), (x0, y1, z, c)] for x0, y0, x1, y1, c in quads]


def windows_of(hits, invulnerable):
    """The table's windows for the frames a move hits on and those it's invulnerable on: hits with
    short gaps are one window, and hitting back wins."""
    hits = sorted(hits)
    for a, b in zip(hits, hits[1:]):
        if b - a - 1 < GAP:
            hits += range(a + 1, b)
    hits, out = set(hits), []
    for frame in sorted(hits | set(invulnerable)):
        what = HIT if frame in hits else INVULNERABLE
        if out and out[-1][1] == frame and out[-1][2] == what:
            out[-1][1] += 1
        else:
            out.append([frame, frame + 1, what])
    return [tuple(window) for window in out]
