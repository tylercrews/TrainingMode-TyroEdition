"""Build the standalone Slippi Threat Range Lines Gecko codes with devkitPPC:
yours (online, only the local player's; offline, the lowest human player's),
your teammates' (everyone else on your team in a teams match), your
opponents' (everyone else) and every fighter's, each with every line and with
each line on its own, from the same source.

Run: python scripts/build_threat_range_lines_gecko.py
No ISO, external Python packages or Training Mode DAT build is required.
The distances and the lines' placement come from src/threat_lines.h, which
Training Mode's Threat Lines (You), (Team) and (Opps) draw with.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_invincibility_gecko import ROOT, build_code  # noqa: E402

SOURCE = ROOT / "slippi-gecko-codes/threat-range-lines"
HOOK = 0x802F390C  # InitHUD, first instruction (mflr r0); only StartMelee calls it. Every code uses it: enable one.
COLORS = "*Teal: dash. Sky blue: short hop. Gray: full hop. Lavender: wavedash. Yellow: its slide. Blue: drop."
TICKS = "*Each hop's line: shortest landing (tick down) to farthest (tick up)."
DASH = "*In a dash, ahead: sky blue short hop, gray full hop, lavender wavedash, yellow its slide."
RUN = "*In a run, ahead: sky blue short hop, lavender wavedash and yellow its slide."
SAME_HOOK = "*Enable only one Threat Range Lines code."
# Whose lines each code draws: its stem's part, its name's, the define, the
# every-line code's description, and whose for the one-line codes'.
WHO = [
    ("you", "You", None,
     "*How far your character can dash, hop, wavedash and drop, on every floor it reaches.", "your character can"),
    ("teammates", "Teammates", "TEAMMATES",
     "*How far your teammates' characters can dash, hop, wavedash and drop, on every floor.",
     "your teammates' characters can"),
    ("opponents", "Opponents", "OPPONENTS",
     "*How far your opponents' characters can dash, hop, wavedash and drop, on every floor.",
     "your opponents' characters can"),
    ("all", "All", "ALL",
     "*How far every character can dash, hop, wavedash and drop, on every floor it reaches.", "every character can"),
]
# Each line's code: its stem's part, its name's, its ThreatLine, and its
# description, given whose (WHO's last).
LINES = [
    ("dash", "Dash", "THREAT_DASH",
     ["*Teal: how far {who} dash before it would become a run.",
      "*In a dash it follows behind, and ahead ends where the dash does."]),
    ("short-hop", "Short Hop", "THREAT_SH",
     ["*Sky blue: where {who} land a short hop out of a dash, on every floor.", TICKS,
      "*In a dash or run: out of it at its speed, ahead."]),
    ("full-hop", "Full Hop", "THREAT_FH",
     ["*Gray: where {who} land a full hop out of a dash, on every floor.", TICKS,
      "*In a dash: out of it at its speed, ahead."]),
    ("wavedash", "Wavedash", "THREAT_WD",
     ["*Lavender: how far {who} wavedash in place, just under the floor.",
      "*In a dash or run: out of it at its speed, ahead."]),
    ("wavedash-drift", "Wavedash Drift", "THREAT_DRIFT",
     ["*Yellow: how far {who} keep sliding past a wavedash's end, just under the floor.",
      "*In a dash or run: past both ends of the wavedash out of it."]),
    ("drop", "Drop", "THREAT_DROP",
     ["*Blue: where {who} land dropping through a platform."]),
]


def codes():
    """Every code: its stem, its title, its description lines and its defines."""
    for who, who_name, who_define, description, can in WHO:
        defines = [who_define] if who_define else []
        yield (f"threat-range-lines-{who}", f"Threat Range Lines ({who_name})",
               [description, COLORS, TICKS, DASH, RUN], defines)
        for line, line_name, threat_line, lines in LINES:
            yield (f"threat-range-lines-{who}-{line}", f"Threat Range Lines ({who_name}, {line_name})",
                   [text.format(who=can) for text in lines], defines + [f"LINES=THREAT_LINE_BIT({threat_line})"])


def build():
    for stem, title, description, defines in codes():
        build_code(SOURCE, ROOT / "build" / f"{stem}-gecko", HOOK,
                   [f"${title} (Slippi NTSC 1.02) [Tyro]", *description, SAME_HOOK], stem, None, defines)


if __name__ == "__main__":
    build()
