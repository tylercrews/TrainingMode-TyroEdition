"""Execute the Hop Peak Lines Gecko codes, one for each character, in a PowerPC emulator.

python tests/test_hop_peak_lines_gecko.py -v
Requires Unicorn (the existing build/test-deps install is supported). The
native functions the codes call are stubbed, the stage's collision lines are
laid out in memory where r13 points the game's, and the GX FIFO writes are
recorded, so this checks what the codes ask the GPU to draw, not the picture.
"""
import importlib.util
import os
from pathlib import Path
import re
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "build/test-deps"))
from unicorn import (Uc, UC_ARCH_PPC, UC_MODE_32, UC_MODE_BIG_ENDIAN, UC_HOOK_CODE,
                     UC_HOOK_MEM_WRITE)
from unicorn import ppc_const as reg
from peak_dashes import DOTS, FULL_HOP, HOPS, JUMP_DOTS, SHORT_HOP, fit, fitted

_spec = importlib.util.spec_from_file_location('hop_peak_lines', ROOT / 'scripts/hop_peak_lines.py')
numbers = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(numbers)

FOLDER = numbers.FOLDER
CODES = {name: (kind, hook, original) for name, kind, _, hook, original in numbers.CODES}
TEXT = {code[0]: numbers.text_path(code) for code in numbers.CODES}
KINDS = {kind: name for name, (kind, _, _) in CODES.items()}
FOX, FALCO, KIRBY, SHEIK, POPO, NANA, JIGGLYPUFF, MARTH, ZELDA = 1, 22, 4, 7, 10, 11, 15, 18, 19
START_MELEE = (0x8016E730, 0x8016E934)
INITIALIZE_PAUSE = (0x801A1134, 0x801A12C4)
PAUSE_CALLER = 0x8016E890  # StartMelee's call to InitializePause.
BLR = 0x4E800020
STOP, RETURN, R13, FIFO, SCRATCH = 0x80004000, 0x80004100, 0x804DB6A0, 0xCC008000, 0x80F00000
LINES_AT, DESCS_AT, VERTS_AT = 0x80B00000, 0x80B10000, 0x80B20000
GX_LINES, WIDTH = 0xA8, 12
SKY_BLUE, GRAY = 0x6CB4E6E6, 0x909090E6  # Premultiplied RGBA: Target Practice's default Sky Blue and Gray.
# Each floor's (short hop, full hop) colors, Target Practice's shades of them (ShadedColor): darker
# over the main floor, Sky Blue and Gray over a side platform and lighter over the top platform.
DARK, BASE, LIGHT = (0x406C8AE6, 0x565656E6), (SKY_BLUE, GRAY), (0xA8CCE6E6, 0xBABABAE6)
# The jumps in the air's lines: the Double Jump Lines default, red (FF4646), lightened as over the
# top platform (FFA2A2), premultiplied.
DJ_LIGHT = 0xE69292E6
SUNK = 1.0
MERGE = 0.5  # hop_reach.h's HOP_MERGE: lines and floors this close in height are as high.
JOIN = 0.05  # and HOP_JOIN: lines' ends this close meet.
# External stage ID: line count, the platform lines' live ends (as the game
# starts them), and the main floor at x = 0. From notes/LEGAL-STAGE-PLATFORMS.md;
# Fountain's side platforms where they start (16.125 and 22.125) under its fixed
# top (42.75). Some lines run right to left, as a DAT may store them.
STAGES = {
    2: (8, {0: ((-49.5, 16.125), (-21.0, 16.125)), 1: ((49.5, 22.125), (21.0, 22.125)),
            2: ((-14.25, 42.75), (14.25, 42.75))}, 0.002775),
    3: (66, {35: ((-55.0, 25.0), (-25.0, 25.0)), 36: ((25.0, 25.0), (55.0, 25.0))}, 0.0),
    8: (7, {1: ((-59.5, 23.45), (-28.0, 23.45)), 4: ((15.75, 42.0), (-15.75, 42.0)),
            5: ((28.0, 23.45), (59.5, 23.45))}, 0.0),
    28: (6, {0: ((-61.3929, 30.1421), (-31.7254, 30.1421)), 1: ((31.7036, 30.2425), (63.0745, 30.2425)),
             2: ((-19.0181, 51.4253), (19.0171, 51.4253))}, 0.0088),
    31: (6, {2: ((-57.6, 27.2), (-20.0, 27.2)), 3: ((-18.8, 54.4), (18.8, 54.4)),
             4: ((20.0, 27.2), (57.6, 27.2))}, 0.0),
    32: (3, {}, 0.0),
}
BLAST = {2: (-198.75, 198.75), 3: (-230.0, 230.0), 8: (-175.7, 173.6), 28: (-255.0, 255.0),
         31: (-224.0, 224.0), 32: (-246.0, 246.0)}
# How far out each main floor goes, both ways: its solid floor lines' ends, as the events'
# GroundEdges finds them (Stadium's base layout's).
ENDS = {2: 63.3476, 3: 87.75, 8: 56.0, 28: 77.2713, 31: 68.4, 32: 85.5657}
NATIVES = {
    0x803901F0: 'GObj_Create', 0x8039069C: 'GObj_AddGXLink', 0x80034110: 'Player_GetEntity',
    0x80225194: 'Stage_GetExternalID', 0x80224B50: 'Stage_GetBlastzoneLeft',
    0x80224B38: 'Stage_GetBlastzoneRight', 0x80054ED8: 'GrColl_CheckIfLineEnabled',
    0x8036C244: 'HSD_ClearVtxDesc', 0x80341510: 'GXSetCurrentMtx', 0x8036A288: 'COBJ_GetCurrent',
    0x803695F0: 'COBJ_GetViewingMtx', 0x80341494: 'GXLoadPosMtxImm',
    0x80361A74: 'HSD_StateSetLineWidth', 0x8036199C: 'HSD_SetupRenderMode',
    0x80361BB8: 'HSD_StateSetZMode', 0x8033C414: 'GXSetVtxAttrFmt', 0x8033BF00: 'GXSetVtxDesc',
    0x80361AD8: 'HSD_StateSetCullMode', 0x8033D0DC: 'GXBegin',
}
# The map's names for the natives the codes call that no other code here does, and the hooked
# function.
MAP_NAMES = {0x80224B50: 'StageInfo_BlastzoneLeftLoad_AddtoXAxisOffset',
             0x80224B38: 'StageInfo_BlastzoneRightLoad_AddtoXAxisOffset',
             0x80054ED8: 'Line_CheckIfEnabled(r3=LineID)', INITIALIZE_PAUSE[0]: 'InitializePause',
             START_MELEE[0]: 'StartMelee'}


def gpr(n):
    return getattr(reg, f"UC_PPC_REG_{n}")


def f32(value):
    return struct.unpack(">f", struct.pack(">f", value))[0]


def double_bits(value):
    return struct.unpack(">Q", struct.pack(">d", value))[0]


def code(name):
    """The C2 code's address and instructions, from the distributed text."""
    words = []
    for line in TEXT[name].read_text().splitlines():
        if line and line[0] not in '$*':
            words += [int(word, 16) for word in line.split()]
    assert words[0] >> 24 == 0xC2 and words[1] * 2 == len(words) - 2, 'one C2 code'
    return 0x80000000 | (words[0] & 0x1FFFFFF), words[2:]


def replaced(words):
    """The original instruction: the last one before the return slot and any nop padding."""
    at = len(words) - 2
    while words[at] == 0x60000000:
        at -= 1
    return words[at]


def character_data(name):
    """character_data's numbers, from the code's .asm: the short hop's and the full hop's heights,
    each jump in the air's (HIGHESTS of them), then how far each of those goes past its floor's
    ends: the hops' past each floor's, the jumps in the air's past the highest floor's."""
    text = numbers.asm_path(name).read_text(encoding='utf-8')
    body = re.search(r'\.macro character_data\n(.*?)\.endm', text, re.S)[1]
    values = [f32(float(v)) for v in re.findall(r'^\s*\.float ([-\d.]+)', body, re.M)]
    assert len(values) == 4 + 2 * int(re.search(r'\.set HIGHESTS, (\d+)', text)[1])
    return values


def jumps(name):
    """How many jumps in the air's lines the code draws: 1, or Kirby's and Jigglypuff's 5."""
    return (len(character_data(name)) - 4) // 2


def heights(name):
    """The (short hop, full hop) lines: peak lasers for Fox and Falco, the top of the character
    for everyone else."""
    return tuple(character_data(name)[:2])


def highests(name):
    """Each jump in the air's line: the highest double jump's, or Kirby's and Jigglypuff's five."""
    return character_data(name)[2:2 + jumps(name)]


def hop_reaches(name):
    """How far the (short hop's, full hop's) lines go past each floor's ends: each hop's drift by
    its peak (T12)."""
    return tuple(character_data(name)[2 + jumps(name):4 + jumps(name)])


def reaches(name):
    """How far each jump in the air's line goes past the highest floor's ends: a full hop's drift,
    then each jump's (T12)."""
    return character_data(name)[4 + jumps(name):]


def highest(name):
    """The highest double jump's line (Kirby's and Jigglypuff's first jump in the air)."""
    return highests(name)[0]


def stage_table(name):
    """stage_data's {external ID: ([platform lines], main floor y, (its left end, its right))},
    from the code's .asm."""
    table = {}
    for match in re.finditer(r'^\s*stage (\d+), (0x\w+), (0x\w+), (0x\w+), ([-\d.]+), ([-\d.]+), ([-\d.]+)',
                             numbers.asm_path(name).read_text(encoding='utf-8'), re.M):
        lines = [int(v, 16) for v in match.groups()[1:4] if int(v, 16) != numbers.NO_LINE]
        table[int(match[1])] = (lines, f32(float(match[5])), (f32(float(match[6])), f32(float(match[7]))))
    return table


def branch_target(at, word):
    """Where a b or bc at `at` goes, or None if word isn't one (or is through a register)."""
    if word >> 26 == 18:
        return (at + ((word & 0x3FFFFFC) - (0x4000000 if word & 0x2000000 else 0))) & 0xFFFFFFFF
    if word >> 26 == 16:
        return (at + ((word & 0xFFFC) - (0x10000 if word & 0x8000 else 0))) & 0xFFFFFFFF
    return None


class Machine:
    def __init__(self, names=tuple(CODES)):
        self.cpu = Uc(UC_ARCH_PPC, UC_MODE_32 | UC_MODE_BIG_ENDIAN)
        self.cpu.mem_map(0x80000000, 0x1800000)
        self.cpu.mem_map(0xCC000000, 0x10000)
        self.cpu.reg_write(reg.UC_PPC_REG_MSR, 1 << 13)  # Floating point on.
        self.cpu.reg_write(gpr(1), 0x817F0000)
        self.cpu.reg_write(gpr(13), R13)
        self.allocations, self.gobjs, self.originals = {}, {}, {}
        for i, name in enumerate(names):
            hook, words = code(name)
            assert hook == CODES[name][1]
            self.originals[name] = replaced(words)
            # Install like the code handler: branch in, and the final word back out.
            allocation = 0x81700000 + i * 0x1000
            end = allocation + 4 * (len(words) - 1)
            words[-1] = 0x48000000 | ((hook + 4 - end) & 0x3FFFFFC)
            self.cpu.mem_write(allocation, struct.pack(f">{len(words)}I", *words))
            self.w(hook, 0x48000000 | ((allocation - hook) & 0x3FFFFFC))
            self.allocations[name], self.gobjs[name] = allocation, 0x80E00000 + i * 0x100
        self.w(R13 - 0x51E4, LINES_AT)
        self.w(R13 - 0x51E8, VERTS_AT)
        self.created, self.players, self.enabled = None, {}, set()
        self.calls, self.fifo, self.callbacks = [], [], {}
        self.set_stage(32)
        # Only the game's own addresses, where the stubs are: the codes run unhooked, and fast.
        self.cpu.hook_add(UC_HOOK_CODE, self.native, begin=0x80000000, end=0x80400000)
        self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.write, begin=FIFO, end=FIFO + 3)

    def w(self, address, value, kind="I"):
        self.cpu.mem_write(address, struct.pack(">" + kind, value))

    def set_stage(self, stage, platforms=None):
        """A stage's live lines: STAGES' platforms, or `platforms`, all enabled."""
        self.stage = stage
        count, lines, _ = STAGES.get(stage, (8, {}, 0))
        self.line_count, self.blast = count, BLAST.get(stage, (-200.0, 200.0))
        for line in range(count):
            self.w(LINES_AT + line * 8, 0)
        self.lines = {}
        for line, ends in (lines if platforms is None else platforms).items():
            self.move(line, *ends)
        self.enabled = set(self.lines)

    def move(self, line, a, b):
        """Put a line's ends where they are now (CollVert.pos_curr), as a moving platform does."""
        desc = DESCS_AT + line * 0x10
        self.w(LINES_AT + line * 8, desc)
        self.cpu.mem_write(desc, struct.pack(">hh", 2 * line, 2 * line + 1))
        for vertex, (x, y) in ((2 * line, a), (2 * line + 1, b)):
            self.cpu.mem_write(VERTS_AT + vertex * 0x18 + 8, struct.pack(">2f", x, y))
        self.lines[line] = (a, b)

    def native(self, cpu, address, size, _):
        name = NATIVES.get(address)
        if not name:
            return
        args = tuple(cpu.reg_read(gpr(n)) for n in range(3, 8))
        self.calls.append((name, args))
        # Clobber the volatile registers, cr0 and the volatile floats the way a real call may.
        for n in (0, 4, 5, 6, 7, 8, 9, 10, 11, 12):
            cpu.reg_write(gpr(n), 0xDEAD0000 | n)
        for n in range(14):
            cpu.reg_write(getattr(reg, f"UC_PPC_REG_FPR{n}"), 0x7FF8DEAD00000000 | n)
        cpu.reg_write(reg.UC_PPC_REG_CR0, 0)
        if name == 'GObj_Create':
            cpu.reg_write(gpr(3), self.created)
        elif name == 'Player_GetEntity':
            assert args[0] < 6, 'slot in range'
            cpu.reg_write(gpr(3), self.players.get(args[0], (0, 0))[0])
        elif name == 'Stage_GetExternalID':
            cpu.reg_write(gpr(3), self.stage)
        elif name.startswith('Stage_GetBlastzone'):
            # A single, as the game's getters compute it.
            cpu.reg_write(reg.UC_PPC_REG_FPR1, double_bits(f32(self.blast[name == 'Stage_GetBlastzoneRight'])))
        elif name == 'GrColl_CheckIfLineEnabled':
            # The game's own hangs on a line the stage doesn't have.
            assert 0 <= args[0] < self.line_count, f'line {args[0]} on stage {self.stage}'
            cpu.reg_write(gpr(3), int(args[0] in self.enabled))
        elif name == 'COBJ_GetCurrent':
            cpu.reg_write(gpr(3), 0x80D00000)
        cpu.reg_write(reg.UC_PPC_REG_PC, cpu.reg_read(reg.UC_PPC_REG_LR))

    def write(self, cpu, access, address, size, value, _):
        self.fifo.append((size, value & 0xFFFFFFFF))

    def named(self, name):
        return [args for called, args in self.calls if called == name]

    def add_player(self, slot, kind, userdata=True):
        gobj = 0x80C00000 + slot * 0x100
        data = 0x80C80000 + slot * 0x1000
        self.w(gobj + 0x2C, data if userdata else 0)
        self.w(data + 0x4, kind)
        self.players[slot] = (gobj, kind)

    def registers(self):
        state = {n: self.cpu.reg_read(gpr(n)) for n in range(32) if n not in (2, 13)}
        state['lr'] = self.cpu.reg_read(reg.UC_PPC_REG_LR)
        state['cr'] = self.cpu.reg_read(reg.UC_PPC_REG_CR)
        return state

    def prime(self):
        """Distinct registers, and the link register a blr goes back to."""
        for n in range(32):
            if n not in (1, 2, 13):
                self.cpu.reg_write(gpr(n), 0x80100000 + n * 0x100)
        self.cpu.reg_write(gpr(1), 0x817F0000)
        self.cpu.reg_write(reg.UC_PPC_REG_LR, RETURN)
        self.cpu.reg_write(reg.UC_PPC_REG_CR, 0x24680000)

    def start_match(self, name):
        """Run the hooked instruction. Returns the registers its original instruction alone
        leaves, and where it goes next."""
        self.prime()
        # Each code its own scratch, so no stale translation of another's runs.
        scratch = SCRATCH + 0x100 * list(CODES).index(name)
        self.w(scratch, self.originals[name])
        self.w(scratch + 4, 0x48000000 | ((RETURN - scratch - 4) & 0x3FFFFFC))  # b RETURN
        self.cpu.emu_start(scratch, RETURN)
        wanted = self.registers()
        self.created = self.gobjs[name] if self.created != 0 else 0
        self.prime()
        hook = CODES[name][1]
        self.calls = []
        # A blr goes back to LR; anything else comes back to the next instruction, which may be
        # another code's hook.
        self.cpu.emu_start(hook, RETURN if self.originals[name] == BLR else hook + 4)
        links = self.named('GObj_AddGXLink')
        if links:
            self.callbacks[name] = links[0][1]
        return wanted

    def draw(self, name, pass_number=2):
        saved = {n: 0x81000000 + n for n in range(14, 32)}
        for n, value in saved.items():
            self.cpu.reg_write(gpr(n), value)
        sp = self.cpu.reg_read(gpr(1))
        self.calls, self.fifo = [], []
        self.cpu.reg_write(gpr(3), self.gobjs[name])
        self.cpu.reg_write(gpr(4), pass_number)
        self.cpu.reg_write(reg.UC_PPC_REG_LR, STOP)
        self.cpu.emu_start(self.callbacks[name], STOP)
        assert self.cpu.reg_read(gpr(1)) == sp, 'stack restored'
        for n, value in saved.items():
            assert self.cpu.reg_read(gpr(n)) == value, f'r{n} preserved'

    def drawn(self):
        """The one GXBegin batch's (shape, width, count) and its lines' dashes, each
        (left x, right x, y, color), or None."""
        begins, widths = self.named('GXBegin'), self.named('HSD_StateSetLineWidth')
        if not begins:
            assert self.fifo == []
            return None
        assert len(begins) == len(widths) == 1
        assert all(size == 4 for size, _ in self.fifo)
        words = [value for _, value in self.fifo]
        vertices = [(*struct.unpack(">3f", struct.pack(">3I", *words[i:i + 3])), words[i + 3])
                    for i in range(0, len(words), 4)]
        assert len(vertices) == begins[0][2], 'every vertex in the batch'
        lines = []
        for a, b in zip(vertices[::2], vertices[1::2]):
            assert (a[1], a[3]) == (b[1], b[3]), (a, b)  # Level, one color.
            assert a[2] == b[2] == 0.0
            lines.append((a[0], b[0], a[1], a[3]))
        return (begins[0][0], widths[0][0], begins[0][2]), lines


def groups(pieces):
    """Dashes (left x, right x, y, color) back as lines: each run of them at one y in one
    color as (its dashes, y, color)."""
    out = []
    for s, e, y, color in pieces:
        if out and out[-1][1:] == (y, color):
            out[-1][0].append((s, e))
        else:
            out.append(([(s, e)], y, color))
    return out


def expected(name, stage, lines, enabled, blast):
    """expected_lines' dashes, then expected_tops' dots."""
    return hop_dashes(expected_lines(name, stage, lines, enabled)) + expected_tops(name, stage, lines, enabled, blast)


def top_spans(name, stage, lines, enabled, blast):
    """Each jump in the air's line, (left, right, y): over the highest floor, from the leftmost
    end of the floors as high (within MERGE: both of Stadium's side platforms) out as far as its
    reach to the rightmost one's, cut to the blast zones (T12)."""
    found = floors(name, stage, lines, enabled)
    top = max(y for _, _, y, _ in found)
    high = [f for f in found if f[2] > f32(top - MERGE)]
    x0, x1 = min(f[0] for f in high), max(f[1] for f in high)
    return [(max(f32(x0 - reach), f32(blast[0])), min(f32(x1 + reach), f32(blast[1])), f32(top + height))
            for height, reach in zip(highests(name), reaches(name))]


def expected_tops(name, stage, lines, enabled, blast):
    """top_spans' dots, (start, end, y, color): each in its jump's, fitted to its ends, in light
    red."""
    out = []
    for jump, (left, right, y) in enumerate(top_spans(name, stage, lines, enabled, blast)):
        pattern = JUMP_DOTS[jump]
        out += [(s, e, y, DJ_LIGHT) for s, e in fitted(left, right, pattern, *fit(f32(right - left), pattern))]
    return out


def expected_lines(name, stage, lines, enabled):
    """hop_lines over the code's floors, each in its hop's color in its floor's shade: (left,
    right, y, color, hop)."""
    return [(left, right, y, shade[hop], hop)
            for left, right, y, hop, shade in hop_lines(floors(name, stage, lines, enabled), heights(name),
                                                        hop_reaches(name))]


def hop_lines(found, heights, reaches):
    """Each floor's (x0, x1, y, shade) two lines, the short hop's then the full hop's, at its height
    plus the hop's, from x0 out as far as the hop drifts to x1 out as far (T12): (left, right, y,
    hop, shade). Then src/hop_reach.h's Hop_Merge: lines of one hop and shade less than MERGE apart
    in height that overlap or meet (within JOIN) are one, the first's, from the leftmost end to the
    rightmost, halfway between, until none are."""
    out = [[f32(x0 - reaches[hop]), f32(x1 + reaches[hop]), f32(y + heights[hop]), hop, shade]
           for x0, x1, y, shade in found for hop in (0, 1)]
    merged = True
    while merged:
        merged = False
        i = 0
        while i < len(out):
            j = i + 1
            while j < len(out):
                a, b = out[i], out[j]
                dy = f32(a[2] - b[2])
                if (a[3], a[4]) == (b[3], b[4]) and -MERGE < dy < MERGE and not a[0] > f32(b[1] + JOIN) \
                        and not b[0] > f32(a[1] + JOIN):
                    a[0], a[1], a[2] = min(a[0], b[0]), max(a[1], b[1]), f32(f32(a[2] + b[2]) * 0.5)
                    del out[j]
                    merged = True
                else:
                    j += 1
            i += 1
    return [tuple(line) for line in out]


def hop_dashes(lines):
    """Lines as (left, right, y, color, hop) to their dashes as (start, end, y, color): each in its
    hop's dashes, fitted to its ends (PeakFit, PeakFitted)."""
    return [(s, e, y, color) for left, right, y, color, hop in lines
            for s, e in fitted(left, right, HOPS[hop], *fit(f32(right - left), HOPS[hop]))]


def floors(name, stage, lines, enabled):
    """The code's floors, (x0, x1, y, shade): the main floor between the stage's ends for it, then
    each enabled platform in the code's stage order, between its live ends, unless it's sunk:
    lighter across the middle (the top platform), as they are on a side."""
    platforms, main, (main_x0, main_x1) = stage_table(name)[stage]
    floors = [(main_x0, main_x1, main, DARK)]
    for line in platforms:
        if line not in enabled or line not in lines:
            continue
        (ax, ay), (bx, by) = lines[line]
        y = f32(f32(f32(ay) + f32(by)) * 0.5)
        if y < f32(main + SUNK):
            continue
        side = (ax < 0 and bx < 0) or (ax > 0 and bx > 0)
        floors.append((f32(min(ax, bx)), f32(max(ax, bx)), y, BASE if side else LIGHT))
    return floors


def other_hooks():
    """Every other code's hooks: the other folders' C2 codes and .asm sources, Slippi's own in
    StartMelee, and Training Mode's Better VS Mode Frame Counter (8016E744) in ASM/."""
    taken = {0x8016E748, 0x8016E74C, 0x8016E904, 0x8016E744}
    for text in (ROOT / 'slippi-gecko-codes').glob('*/*.txt'):
        if text.parent == FOLDER:
            continue
        words = [int(word, 16) for line in text.read_text().splitlines()
                 if line and line[0] not in '$*' for word in line.split()]
        at = 0
        while at < len(words):
            assert words[at] >> 24 in (0x04, 0xC2), text.name  # Each is C2 codes and 04 writes.
            taken.add(0x80000000 | (words[at] & 0x1FFFFFF))
            at += 2 + (2 * words[at + 1] if words[at] >> 24 == 0xC2 else 0)
    for asm in (ROOT / 'slippi-gecko-codes').rglob('*.asm'):
        if asm.parent != FOLDER:
            match = re.search(r'inserted at ([0-9a-fA-F]{8})', asm.read_text(encoding='utf-8'))
            if match:
                taken.add(int(match[1], 16))
    return taken


class HookTests(unittest.TestCase):
    def test_one_code_for_each_character(self):
        # Mario to Roy, the Ice Climbers' Popo's, but not Nana, who's never a port's fighter.
        self.assertEqual(sorted(KINDS), [kind for kind in range(27) if kind != NANA])
        self.assertEqual(KINDS[POPO], 'Ice Climbers')
        self.assertEqual(len({path.name for path in TEXT.values()}), len(CODES))
        self.assertEqual(sorted(path.name for path in FOLDER.glob('*.txt')), sorted(p.name for p in TEXT.values()))
        self.assertEqual(sorted(path.name for path in FOLDER.glob('*.asm')),
                         sorted(numbers.asm_path(name).name for name in CODES))

    def test_hooks_are_free_and_each_codes_own(self):
        hooks = [hook for _, hook, _ in CODES.values()]
        self.assertEqual(len(set(hooks)), len(CODES), 'every code can be on at once')
        taken = other_hooks()
        self.assertGreater(len(taken), 35)
        self.assertIn(0x80321900, taken)  # The C codes' hooks count: the Whole Cast code's.
        self.assertFalse(taken & set(hooks))
        for name, (kind, hook, _) in CODES.items():
            with self.subTest(code=name):
                if kind in (FOX, FALCO):
                    self.assertTrue(START_MELEE[0] <= hook < START_MELEE[1], 'inside StartMelee')
                else:
                    # InitializePause, but its first instruction, mflr r0, which a code that runs
                    # the native from the next one could still take.
                    self.assertTrue(INITIALIZE_PAUSE[0] < hook < INITIALIZE_PAUSE[1], 'inside InitializePause')
                self.assertEqual(code(name)[0], hook)

    def test_natives_are_the_maps(self):
        names = {}
        for line in (ROOT / 'GTME01.map').read_text(errors='replace').splitlines():
            parts = line.split(maxsplit=4)
            if len(parts) == 5 and len(parts[0]) == 8:
                names[int(parts[0], 16)] = parts[4]
        for address, name in MAP_NAMES.items():
            self.assertEqual(names.get(address), name)
        sizes = {int(line.split()[0], 16): int(line.split()[1], 16)
                 for line in (ROOT / 'GTME01.map').read_text(errors='replace').splitlines()
                 if line[:8] in ('801a1134', '8016e730')}
        self.assertEqual(sizes, {INITIALIZE_PAUSE[0]: INITIALIZE_PAUSE[1] - INITIALIZE_PAUSE[0],
                                 START_MELEE[0]: START_MELEE[1] - START_MELEE[0]})

    def test_each_code_creates_its_overlay_then_acts_like_the_replaced_instruction(self):
        m = Machine()
        for name in CODES:
            with self.subTest(code=name):
                wanted = m.start_match(name)
                self.assertEqual([args[:3] for args in m.named('GObj_Create')], [(0, 7, 0)])
                (gobj, callback, link, priority, _), = m.named('GObj_AddGXLink')
                self.assertEqual((gobj, link, priority), (m.gobjs[name], 5, 0))
                self.assertTrue(m.allocations[name] <= callback < m.allocations[name] + 0x1000)
                self.assertEqual(m.registers(), wanted)  # r0, LR and CR included.
        self.assertEqual(len(set(m.callbacks.values())), len(CODES))

    def test_the_replaced_instructions_still_do_their_jobs(self):
        originals = Machine().originals
        self.assertEqual(originals['Fox'], 0x7C7F1B78)  # mr r31,r3
        self.assertEqual([name for name, word in originals.items() if word == BLR], ['Falco', 'Roy'])
        self.assertEqual(originals['Link'], 0x9421FFE0)  # stwu r1,-32(r1)
        self.assertEqual(originals['Bowser'], 0x4CC63182)  # crclr 4*cr1+eq, for the varargs call after
        self.assertEqual(originals['Ganondorf'], 0x7C0803A6)  # mtlr r0
        m = Machine(('Fox', 'Link', 'Bowser', 'Ganondorf'))
        wanted = m.start_match('Fox')
        self.assertEqual(m.registers()[31], wanted[31])
        self.assertEqual(wanted[31], 0x80100000 + 3 * 0x100)
        wanted = m.start_match('Link')
        self.assertEqual(m.registers()[1], 0x817F0000 - 32)
        wanted = m.start_match('Bowser')
        self.assertEqual(m.registers()['cr'], 0x24680000 & ~(1 << 25))  # cr1 eq cleared.
        wanted = m.start_match('Ganondorf')
        self.assertEqual(m.registers()['lr'], 0x80100000)  # r0's

    def test_failed_gobj_creation_skips_the_draw_link(self):
        for name in CODES:
            with self.subTest(code=name):
                m = Machine((name,))
                m.created = 0
                wanted = m.start_match(name)
                self.assertEqual(m.named('GObj_AddGXLink'), [])
                self.assertEqual(m.registers(), wanted)

    def test_text_files_name_their_character(self):
        for name, path in TEXT.items():
            with self.subTest(code=name):
                lines = path.read_text(encoding='utf-8').splitlines()
                self.assertRegex(lines[0], rf'^\${re.escape(name)} Hop Peak Lines v\d+ \(Slippi NTSC 1\.02\)$')
                notes = ' '.join(line for line in lines if line.startswith('*'))
                kind = CODES[name][0]
                self.assertEqual('laser' in notes, kind in (FOX, FALCO))
                self.assertEqual('each jump in the air' in notes, kind in (KIRBY, JIGGLYPUFF))


class DrawTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = Machine()
        for name in CODES:
            cls.m.start_match(name)

    def setUp(self):
        self.m.players = {}
        self.m.set_stage(32)

    def assertLines(self, actual, wanted):
        self.assertIsNotNone(actual)
        (shape, width, count), lines = actual
        self.assertEqual((shape, width, count), (GX_LINES, WIDTH, 2 * len(wanted)))
        self.assertEqual(lines, wanted)

    def test_matches_target_practice(self):
        # The event's line drawing is laser_lines.h, which it shares with Low Laser Puff Practice,
        # and its line colors' names are jump_lines.h's, which it shares with Grabs-ercise.
        source = ''.join((ROOT / 'src' / name).read_text() for name in ('targets.c', 'laser_lines.h', 'line_colors.h', 'jump_lines.h'))
        self.assertIn('#define SUNK_PLATFORM 1.f', source)
        self.assertIn('#define PEAK_LINE_WIDTH 12', source)
        # The codes draw the event's default colors, Sky Blue and Gray, at its alpha, premultiplied,
        # in its shades: 3/5 of each channel over the main floor, halfway to white over the top
        # platform, and as they are over the side platforms.
        self.assertIn('#define PEAK_ALPHA 230', source)
        self.assertIn('v = shade == SHADE_DARK ? v * 3 / 5 : shade == SHADE_LIGHT ? v + (255 - v) / 2 : v;', source)
        self.assertIn('rgb[i] = v * PEAK_ALPHA / 255;', source)
        self.assertIn('floors[count++] = (PeakFloor){left, right, ground.Y, SHADE_DARK, x0, x1};', source)
        self.assertIn('side ? SHADE_BASE : SHADE_LIGHT', source)
        # The names start with Lowest Laser Lines' Off, then the colors LineColors lists.
        names = re.findall(r'"([^"]+)"', re.search(r'LineColorText\[TM_TARGETS_LOW_LINE_COUNT\] = \{(.*?)\};', source, re.S)[1])
        self.assertEqual(names[0], 'Off')
        names = names[1:]
        rgbs = re.findall(r'\{(\d+), (\d+), (\d+)\}',
                          re.search(r'LineColors\[TM_TARGETS_COLOR_COUNT\]\[3\] = \{(.*?)\n\};', source, re.S)[1])
        def shaded(name, shade):
            rgb = [int(v) for v in rgbs[names.index(name)]]
            rgb = [v * 3 // 5 if shade is DARK else v + (255 - v) // 2 if shade is LIGHT else v for v in rgb]
            return int.from_bytes(bytes([v * 230 // 255 for v in rgb] + [230]), 'big')
        self.assertEqual((SKY_BLUE, GRAY), (shaded('Sky Blue', BASE), shaded('Gray', BASE)))
        for shade in (DARK, BASE, LIGHT):
            self.assertEqual(shade, (shaded('Sky Blue', shade), shaded('Gray', shade)))
        settings = (ROOT / 'src/settings.h').read_text()
        self.assertIn('#define TM_TARGETS_SH_COLOR_DEFAULT (TM_COLOR_SKY_BLUE - TM_COLOR_WHITE)', settings)
        self.assertIn('#define TM_TARGETS_FH_COLOR_DEFAULT (TM_COLOR_GRAY - TM_COLOR_WHITE)', settings)
        # The jumps in the air's lines: the Double Jump Lines color, red by default, lightened as
        # over the top platform, dotted, over the highest floor (JumpLines_DrawHops).
        self.assertIn('#define TM_LINE_DOUBLE_JUMP_DEFAULT (TM_COLOR_RED - TM_COLOR_WHITE)', settings)
        self.assertEqual(DJ_LIGHT, shaded('Red', LIGHT))
        # T12: only as far past the highest floors' ends as the full hop and then each jump drift,
        # cut to the blast zones, each fitted to its ends.
        self.assertIn('if (floors[f].y > top - HOP_MERGE) {', source)
        self.assertIn('l = x0 - lines->highest_reach[jump];', source)
        self.assertIn('r = x1 + lines->highest_reach[jump];', source)
        self.assertIn('spans[jump] = (JumpSpan){l, r - l, top + lines->highest[jump], jump};', source)
        self.assertIn('JumpLines_DrawSpans(spans, lines->highests, dj_color, SHADE_LIGHT);', source)
        self.assertIn('gaps[i] = PeakFit(l->total, &PeakDots[l->jump], &space[i]);', source)
        self.assertIn('#define HOP_MERGE .5f', (ROOT / 'src/hop_reach.h').read_text())
        self.assertIn('    float out = lines->reach[1];\n    for (int jump = 0; jump < JUMP_LINES_MULTI; ++jump) {\n'
                      '        out += JumpLines_JumpReach(ft->kind, jump);\n        lines->highest_reach[jump] = out;',
                      source)
        # T12: each hop's lines go as far past each floor's ends as it drifts by its peak (HopReach),
        # and those of one hop and shade that meet, as high within HOP_MERGE, are one (Hop_Merge),
        # halfway between.
        self.assertIn('lines->reach[0] = HopReach(ft, ft->attr.hop_v_initial_velocity);', source)
        self.assertIn('lines->reach[1] = HopReach(ft, ft->attr.jump_v_initial_velocity);', source)
        hop_reach = (ROOT / 'src/hop_reach.h').read_text(encoding='utf-8')
        self.assertIn('#define HOP_JOIN .05f', hop_reach)
        self.assertIn('if (a->hop != b->hop || a->shade != b->shade || !Hop_Flat(w, a) || !Hop_Flat(w, b)) continue;',
                      hop_reach)
        self.assertIn('if (!(dy < HOP_MERGE && dy > -HOP_MERGE) || pa[0].X > pb[1].X + HOP_JOIN ||\n'
                      '                    pb[0].X > pa[1].X + HOP_JOIN)', hop_reach)
        self.assertIn('float y = dy ? (pa[0].Y + pb[0].Y) * .5f : pa[0].Y;', hop_reach)
        # Behind fighters and items, as these codes draw them: the events on GX link 4 before them.
        self.assertIn('#define LINES_GX_LINK MATCHGX_4', source)
        self.assertIn('lines->highest[0] = FullHopApex(ft) + lines->dj_rise + blaster->air;', source)
        # Every code lists the same stages, the six legal ones.
        for name in CODES:
            self.assertEqual(stage_table(name), stage_table('Fox'), name)
        self.assertEqual(set(stage_table('Fox')), set(STAGES))
        for stage, (lines, main, (left, right)) in stage_table('Fox').items():
            self.assertEqual(set(lines), set(STAGES[stage][1]), stage)
            self.assertAlmostEqual(main, STAGES[stage][2], places=5)
            self.assertAlmostEqual(left, -ENDS[stage], places=3, msg=stage)
            self.assertAlmostEqual(right, ENDS[stage], places=3, msg=stage)

    def test_the_patterns_are_the_events(self):
        # src/peak_dashes.h's PeakShortHop, PeakFullHop and PeakDots, in the shared drawing's data.
        header = (ROOT / 'src/peak_dashes.h').read_text()
        defines = {name: float(value) for name, value in re.findall(r'#define (PEAK_\w+) ([\d.]+)f', header)}
        value = lambda v: defines[v] if v in defines else float(v.rstrip('f').rstrip('.') or 0)
        def patterns(text):
            return [(value(a), value(b), int(c), value(d))
                    for a, b, c, d in re.findall(r'\{(\w[\w.]*), (\w[\w.]*), (\d), (\w[\w.]*)\}', text)]
        hops = patterns(re.search(r'PeakShortHop = (\{.*?\});', header)[1] + re.search(r'PeakFullHop = (\{.*?\});', header)[1])
        dots = patterns(re.search(r'PeakDots\[PEAK_JUMPS\] = \{(.*?)\n\};', header, re.S)[1])
        inc = [(float(a), float(b), int(c), float(d)) for a, b, c, d in re.findall(
            r'^\s*pattern ([\d.]+), ([\d.]+), (\d+), ([\d.]+)', (FOLDER / 'hop-peak-lines.inc').read_text(), re.M)]
        self.assertEqual(inc, hops + dots)
        self.assertEqual(hops, [(*SHORT_HOP, 1, 0.0), (*FULL_HOP, 1, 0.0)])
        self.assertEqual(dots, [(*p, 1, 0.0)[:4] for p in JUMP_DOTS])
        self.assertEqual(DOTS, (0.5, 1.5))
        # Lines' ends this close meet, as in the events' Hop_Merge.
        self.assertIn('.float 0.05                      # D_JOIN: HOP_JOIN in src/hop_reach.h',
                      (FOLDER / 'hop-peak-lines.inc').read_text())
        self.assertIn('#define HOP_JOIN .05f', (ROOT / 'src/hop_reach.h').read_text(encoding='utf-8'))
        self.assertEqual(JOIN, 0.05)

    def test_the_heights_are_the_whole_cast_codes(self):
        tables = (ROOT / 'slippi-gecko-codes/whole-cast-hop-peak-lines/tables.h').read_text()
        rows = re.findall(r'\{([-\d.]+)f, ([-\d.]+)f, ([-\d.]+)f\},',
                          re.search(r'hop_heights\[HOP_KINDS\]\[3\] = \{(.*?)\n\};', tables, re.S)[1])
        multis = [[f32(float(v)) for v in re.findall(r'([-\d.]+)f', row)] for row in re.findall(
            r'\{(.*?)\}', re.search(r'multi_heights\[2\]\[MULTI_JUMPS\] = \{(.*?)\n\};', tables, re.S)[1])]
        reach = [tuple(f32(float(v)) for v in row) for row in re.findall(r'\{([-\d.]+)f, ([-\d.]+)f, ([-\d.]+)f\},', re.search(
            r'hop_reaches\[HOP_KINDS\]\[3\] = \{(.*?)\n\};', tables, re.S)[1])]
        multi_reach = [[f32(float(v)) for v in re.findall(r'([-\d.]+)f', row)] for row in re.findall(
            r'\{(.*?)\}', re.search(r'multi_reaches\[2\]\[MULTI_JUMPS\] = \{(.*?)\n\};', tables, re.S)[1])]
        self.assertEqual(len(rows), 27)
        self.assertEqual(len(reach), 27)
        for name, (kind, _, _) in CODES.items():
            with self.subTest(code=name):
                short, full, top = (f32(float(v)) for v in rows[kind])
                self.assertEqual(heights(name), (short, full))
                self.assertEqual(highests(name), multis[(KIRBY, JIGGLYPUFF).index(kind)]
                                 if kind in (KIRBY, JIGGLYPUFF) else [top])
                self.assertEqual(hop_reaches(name), reach[kind][:2])
                self.assertEqual(reaches(name), multi_reach[(KIRBY, JIGGLYPUFF).index(kind)]
                                 if kind in (KIRBY, JIGGLYPUFF) else [reach[kind][2]])
        self.assertEqual(highest('Kirby'), f32(float(rows[KIRBY][2])))  # Their first is their double jump's.

    def test_every_legal_stage_draws_each_floors_two_lines(self):
        m = self.m
        counts = {2: 4, 3: 3, 8: 4, 28: 4, 31: 4, 32: 1}
        for name, (kind, _, _) in CODES.items():
            m.players = {}
            m.add_player(1, kind)
            for stage in STAGES:
                with self.subTest(code=name, stage=stage):
                    m.set_stage(stage)
                    m.draw(name)
                    self.assertEqual(sorted(args[0] for args in m.named('GrColl_CheckIfLineEnabled')),
                                     sorted(STAGES[stage][1]))
                    # Depth tested (GX_LEQUAL) without writing depth, as the Up-B Overlay's gap fill is.
                    self.assertEqual([args[:3] for args in m.named('HSD_StateSetZMode')], [(1, 3, 0)])
                    self.assertEqual(len(floors(name, stage, m.lines, m.enabled)), counts[stage])
                    self.assertLines(m.drawn(), expected(name, stage, m.lines, m.enabled, m.blast))
                    # Two lines a floor, but those of two side platforms that meet are one.
                    hops = expected_lines(name, stage, m.lines, m.enabled)
                    self.assertIn(len(hops), range(2 * counts[stage] - 2, 2 * counts[stage] + 1))
                    self.assertEqual(len(groups(m.drawn()[1])), len(hops) + jumps(name))
                    # Every line is long enough to fit: PeakFit's stretch, which the code leaves out,
                    # is never needed. The hops' stay well inside the blast zones, which only cut the
                    # highest ones.
                    for left, right, _, _, hop in hops:
                        self.assertGreater(fit(f32(right - left), HOPS[hop])[0], 0)
                        self.assertTrue(m.blast[0] + 50 < left and right < m.blast[1] - 50)
                    for jump, (left, right, _) in enumerate(top_spans(name, stage, m.lines, m.enabled, m.blast)):
                        self.assertGreater(fit(f32(right - left), JUMP_DOTS[jump])[0], 0)

    def test_fox_on_battlefield_by_hand(self):
        # Fox's short hop rises 2.1 on its first frame (no gravity) and then 8.55, and his
        # full hop 3.68 and then 27.6: B on airborne frames 2 and 8 shoot from those peaks,
        # 10.65 and 31.28, with his aerial laser 9.55 over TopN: 20.20 and 40.83 over each floor.
        # A double jump from the full hop's 31.28 peak rises 40.204 more: its laser flies 81.031
        # over the top platform's 54.4. It goes 29 past the platform's ends (18.8 out): Fox's full
        # hop drifts 13.14 out by its peak, and his double jump 15.86 more. That's 95.6 from end
        # to end: 64 dots, the 63 gaps 95.1 / 63 = 1.5095 apart.
        m = self.m
        m.add_player(3, FOX)
        m.set_stage(31)
        m.draw('Fox')
        (_, _, count), lines = m.drawn()
        self.assertEqual(reaches('Fox'), [29.0])
        self.assertEqual(fit(f32(95.6), DOTS), (63, f32(f32(95.6 - .5) / 63)))
        tops = [(round(s, 3), round(e, 3), 135.431, DJ_LIGHT) for s, e in fitted(-47.8, 47.8, DOTS, 63, f32(95.1 / 63))]
        self.assertEqual(len(tops), 64)
        self.assertEqual((tops[0][:2], tops[1][:2], tops[-1][:2]), ((-47.8, -47.3), (-46.29, -45.79), (47.3, 47.8)))
        # T12: his short hop drifts 8.16 out by its peak and his full hop 13.14, so each floor's
        # lines go that far past its ends: the main floor's (68.4 out) to 76.56 and 81.54, the top
        # platform's (18.8 out) to 26.96 and 31.94, and the side platforms' (20 to 57.6 out) from
        # 11.84 and 6.86, apart in the middle. Each starts and ends on a dash: the main floor's short
        # hop line, 153.12 long, is 31 dashes 3 long, 5.004 apart, and its full hop line, 163.08
        # long, 14 dashes 6 long, 12.083 apart.
        self.assertEqual([round(r, 3) for r in hop_reaches('Fox')], [8.16, 13.14])
        self.assertEqual([(round(d[0][0], 3), round(d[-1][1], 3), round(y, 3), c, len(d)) for d, y, c in groups(lines)], [
            (-76.56, 76.56, 20.197, DARK[0], 31), (-81.54, 81.54, 40.827, DARK[1], 14),  # the main floor, darker
            (-65.76, -11.84, 47.397, BASE[0], 11), (-70.74, -6.86, 68.027, BASE[1], 6),  # the left platform
            (-26.96, 26.96, 74.597, LIGHT[0], 11), (-31.94, 31.94, 95.227, LIGHT[1], 6),  # the top one, lighter
            (11.84, 65.76, 47.397, BASE[0], 11), (6.86, 70.74, 68.027, BASE[1], 6),  # the right one
            (-47.8, 47.8, 135.431, DJ_LIGHT, 64)])  # The highest double jump, over the top one.
        self.assertEqual([(round(l, 3), round(r, 3)) for l, r, _, _ in lines[:2] + lines[31:33]],
                         [(-76.56, -73.56), (-71.556, -68.556), (-81.54, -75.54), (-69.457, -63.457)])
        self.assertEqual([(round(l, 3), round(r, 3), round(y, 3), c) for l, r, y, c in lines[-64:]], tops)
        self.assertEqual(lines, expected('Fox', 31, m.lines, m.enabled, m.blast))
        self.assertEqual(count, 2 * len(lines))

    def test_falco_on_final_destination_by_hand(self):
        # Falco's short hop peaks at 11.58 on airborne frame 12, too soon for any B but the first, which
        # takes away the first frame's skipped gravity: B on frame 2 shoots from 11.44. His full hop's
        # B on frame 14 shoots from its 51.5 peak. His laser is 9.32 up: 20.76 and 60.82. His short
        # hop drifts 9.77 out by its peak and his full hop 20.56, so their lines go that far past the
        # floor's ends (85.5657 out), in the main floor's shade: 39 short dashes and 18 long ones.
        m = self.m
        m.add_player(0, FALCO)
        m.set_stage(32)
        m.draw('Falco')
        (_, _, count), lines = m.drawn()
        self.assertEqual([round(r, 3) for r in hop_reaches('Falco')], [9.77, 20.56])
        hops = hop_dashes(expected_lines('Falco', 32, m.lines, m.enabled))
        self.assertEqual([(round(d[0][0], 3), round(d[-1][1], 3), round(y, 3), c, len(d)) for d, y, c in groups(hops)],
                         [(-95.336, 95.336, 20.76, DARK[0], 39), (-106.126, 106.126, 60.82, DARK[1], 18)])
        # A double jump from the full hop's 51.5 peak rises 41.778, and the laser is 9.32 up: 102.598,
        # over the main floor, the only one. It goes 39.07 past the floor's ends: the full hop drifts
        # 20.56 and the double jump 18.51. 249.2714 long: 167 dots, 166 gaps.
        self.assertEqual(reaches('Falco'), [f32(39.07)])
        end = f32(f32(85.5657) + f32(39.07))
        self.assertEqual(fit(f32(2 * end), DOTS)[0], 166)
        tops = [(s, e, 102.598, DJ_LIGHT) for s, e in fitted(-end, end, DOTS, *fit(f32(2 * end), DOTS))]
        self.assertEqual((len(tops), round(tops[0][0], 3), round(tops[-1][1], 3)), (167, -124.636, 124.636))
        self.assertEqual(count, 2 * len(hops + tops))
        self.assertEqual(lines[:len(hops)], hops)
        self.assertEqual([(round(l, 3), round(r, 3), round(y, 3), c) for l, r, y, c in lines[len(hops):]],
                         [(round(l, 3), round(r, 3), y, c) for l, r, y, c in tops])

    def test_marth_on_battlefield_by_hand(self):
        # The top of Marth at a short hop's peak is 31.11 over the floor, and at a full hop's 52.151.
        # A double jump from the full hop's 35.09 apex takes it 41.67 higher: 76.76, over the top
        # platform's 54.4. It goes 49.7 past the platform's ends (18.8 out): his full hop drifts
        # 27.15 and his double jump 22.55. From -68.5 to 68.5, 137 long: 92 dots, the 91 gaps
        # 136.5 / 91 = 1.5 apart, the pattern's own.
        m = self.m
        m.add_player(2, MARTH)
        m.set_stage(31)
        m.draw('Marth')
        (_, _, count), lines = m.drawn()
        self.assertEqual([round(r, 3) for r in reaches('Marth')], [49.7])
        # T12: his short hop drifts 17.235 and his full hop 27.15, so the side platforms' full hop
        # lines (from 20 out) meet in the middle: one line from -84.75 to 84.75, where the left one's
        # goes. Their short hop lines stop 2.765 either side of the middle, apart.
        self.assertEqual([round(r, 3) for r in hop_reaches('Marth')], [17.235, 27.15])
        self.assertEqual([(round(d[0][0], 3), round(d[-1][1], 3), round(y, 3), c, len(d)) for d, y, c in groups(lines)], [
            (-85.635, 85.635, 31.11, DARK[0], 35), (-95.55, 95.55, 52.151, DARK[1], 16),
            (-74.835, -2.765, 58.31, BASE[0], 15), (-84.75, 84.75, 79.351, BASE[1], 15),
            (-36.035, 36.035, 85.51, LIGHT[0], 15), (-45.95, 45.95, 106.551, LIGHT[1], 8),
            (2.765, 74.835, 58.31, BASE[0], 15),
            (-68.5, 68.5, 131.16, DJ_LIGHT, 92)])
        self.assertEqual([(round(l, 3), round(r, 3), round(y, 3), c) for l, r, y, c in lines[-92:]],
                         [(round(-68.5 + 1.5 * i, 3), round(-68 + 1.5 * i, 3), 131.16, DJ_LIGHT) for i in range(92)])
        self.assertEqual(lines, expected('Marth', 31, m.lines, m.enabled, m.blast))
        self.assertEqual(count, 2 * len(lines))

    def test_kirbys_jumps_in_the_air_on_battlefield_by_hand(self):
        # Over the top platform's 54.4, each of Kirby's five jumps in the air from the last one's
        # apex, the first from a full hop's: 62.53, 86.00, 103.32, 117.23 and 127.10 up.
        m = self.m
        m.add_player(4, KIRBY)
        m.set_stage(31)
        m.draw('Kirby')
        tops = groups(m.drawn()[1])[8:]
        self.assertEqual([(round(y, 3), color) for _, y, color in tops],
                         [(116.926, DJ_LIGHT), (140.398, DJ_LIGHT), (157.719, DJ_LIGHT), (171.63, DJ_LIGHT),
                          (181.498, DJ_LIGHT)])
        # Each goes past the top platform's ends (18.8 out) as far as the full hop (19.92) and then
        # each jump to it drift: 14.796, 14.796, 12.924, 11.676 and 9.804, a V. Each in its jump's
        # dots, fitted: 107.032 long, 72 dots; 136.624, 23 pairs 6.1193 apart; 162.472, 17 threes;
        # 185.824, 13 fours; 205.432, 11 fives.
        self.assertEqual([round(r, 3) for r in reaches('Kirby')], [34.716, 49.512, 62.436, 74.112, 83.916])
        self.assertEqual([(round(dots[0][0], 3), round(dots[-1][1], 3)) for dots, _, _ in tops],
                         [(-53.516, 53.516), (-68.312, 68.312), (-81.236, 81.236), (-92.912, 92.912),
                          (-102.716, 102.716)])
        self.assertEqual([len(dots) for dots, _, _ in tops], [72, 2 * 23, 3 * 17, 4 * 13, 5 * 11])
        self.assertEqual([(round(s, 4), round(e, 4)) for s, e in tops[1][0][:3]],
                         [(-68.312, -67.812), (-66.812, -66.312), (-62.1927, -61.6927)])
        self.assertEqual([(round(s, 3), round(e, 3)) for s, e in tops[4][0][:6]],
                         [(-102.716, -102.216), (-101.216, -100.716), (-99.716, -99.216), (-98.216, -97.716),
                          (-96.716, -96.216), (-82.823, -82.323)])

    def test_each_code_draws_only_for_its_character(self):
        m = self.m
        m.set_stage(31)
        present = (FOX, MARTH, KIRBY, SHEIK, POPO, JIGGLYPUFF)
        for slot, kind in enumerate(present):
            m.add_player(slot, kind)
        for name, (kind, _, _) in CODES.items():
            with self.subTest(code=name):
                m.draw(name)
                if kind in present:
                    self.assertLines(m.drawn(), expected(name, 31, m.lines, m.enabled, m.blast))
                else:
                    self.assertIsNone(m.drawn())
        self.assertNotEqual(heights('Fox'), heights('Falco'))

    def test_zelda_and_sheik_swap_when_she_transforms(self):
        # Player_GetEntity is the port's active fighter: Sheik's until she turns into Zelda.
        m = self.m
        m.set_stage(31)
        m.add_player(0, SHEIK)
        m.draw('Sheik')
        self.assertLines(m.drawn(), expected('Sheik', 31, m.lines, m.enabled, m.blast))
        m.draw('Zelda')
        self.assertIsNone(m.drawn())
        m.add_player(0, ZELDA)
        m.draw('Zelda')
        self.assertLines(m.drawn(), expected('Zelda', 31, m.lines, m.enabled, m.blast))
        m.draw('Sheik')
        self.assertIsNone(m.drawn())

    def test_side_platforms_lines_meet_as_one_only_where_they_reach(self):
        # Dream Land's side platforms are 0.1 apart in height, from 31.7 out. Fox's lines stop well
        # short of the middle, each over its own: the short hop's 8.16 past the platforms' ends.
        m = self.m
        m.add_player(0, FOX)
        m.set_stage(28)
        m.draw('Fox')
        lines = groups(m.drawn()[1])
        left, right = lines[2], lines[4]  # Lines 0 (left) and 1 (right), in the code's order.
        self.assertEqual((round(left[0][-1][1], 3), round(right[0][0][0], 3)), (-23.565, 23.544))
        self.assertAlmostEqual(right[1] - left[1], 30.2425 - 30.1421, places=4)
        # Jigglypuff's full hop drifts 32.64, past the middle: its two lines meet, one from the left
        # platform's end to the right one's, halfway between them in height, in 16 long dashes, where
        # the left one's goes. Her short hop's (21.84) still stop short of the middle.
        m.players = {}
        m.add_player(0, JIGGLYPUFF)
        m.draw('Jigglypuff')
        self.assertLines(m.drawn(), expected('Jigglypuff', 28, m.lines, m.enabled, m.blast))
        lines = groups(m.drawn()[1])
        self.assertEqual(len(lines), 7 + 5)  # Four floors' two less the one merged, and her five jumps.
        dots, y, color = lines[3]
        self.assertEqual((round(dots[0][0], 3), round(dots[-1][1], 3), len(dots), color), (-94.033, 95.715, 16, GRAY))
        self.assertAlmostEqual(y, (30.1421 + 30.2425) / 2 + heights('Jigglypuff')[1], places=4)
        self.assertEqual((round(lines[2][0][-1][1], 3), round(lines[4][0][0][0], 3)), (-9.885, 9.864))

    def test_fountains_lines_follow_its_side_platforms_and_go_while_one_is_sunk(self):
        m = self.m
        m.add_player(0, FOX)
        m.add_player(1, JIGGLYPUFF)
        m.set_stage(2)
        for left, right in ((12.375, 27.375), (27.375, 12.375), (19.875, 16.125), (1.5, 22.125)):
            with self.subTest(left=left, right=right):
                m.move(0, (-49.5, left), (-21.0, left))
                m.move(1, (49.5, right), (21.0, right))
                for name in ('Fox', 'Jigglypuff'):
                    m.draw(name)
                    wanted = expected_lines(name, 2, m.lines, m.enabled)
                    self.assertEqual([w[2] for w in wanted[2:4]], [f32(left + h) for h in heights(name)])
                    self.assertLines(m.drawn(), expected(name, 2, m.lines, m.enabled, m.blast))
                    # The top platform is the highest floor wherever the side ones go.
                    self.assertEqual(groups(m.drawn()[1])[-len(highests(name))][1:],
                                     (f32(42.75 + highest(name)), DJ_LIGHT))
        # Level, the side platforms' lines meet in the middle for Jigglypuff, both hops' as one
        # each (21.84 and 32.64 past their ends, 21 out), but not for Fox.
        m.move(0, (-49.5, 19.875), (-21.0, 19.875))
        m.move(1, (49.5, 19.875), (21.0, 19.875))
        for name, count in (('Fox', 8), ('Jigglypuff', 6)):
            with self.subTest(name=name):
                m.draw(name)
                self.assertLines(m.drawn(), expected(name, 2, m.lines, m.enabled, m.blast))
                self.assertEqual(len(expected_lines(name, 2, m.lines, m.enabled)), count)
        # Hidden, the game leaves a side platform 0.375 up, inside the stage: no lines.
        m.move(1, (49.5, 0.375), (21.0, 0.375))
        m.draw('Fox')
        self.assertLines(m.drawn(), expected('Fox', 2, m.lines, m.enabled, m.blast))
        self.assertEqual(len(groups(m.drawn()[1])), 7)  # Three floors' two, and the highest double jump's.

    def test_a_platform_the_game_turns_off_has_no_lines(self):
        m = self.m
        m.add_player(0, FALCO)
        # Stadium's transformations turn its base platforms off.
        m.set_stage(3)
        m.enabled = set()
        m.draw('Falco')
        self.assertLines(m.drawn(), expected('Falco', 3, m.lines, m.enabled, m.blast))
        self.assertEqual(len(groups(m.drawn()[1])), 3)
        # Its highest double jump comes off the main floor, then, not the platforms that are gone,
        # and goes 39.07 past its ends (87.75 out, its base layout's).
        dots, y, color = groups(m.drawn()[1])[-1]
        self.assertEqual((y, color), (f32(0 + highest('Falco')), DJ_LIGHT))
        self.assertEqual((round(dots[0][0], 3), round(dots[-1][1], 3)), (-126.82, 126.82))
        # With them, it's past both of them, as high as each other: from -55 and 55.
        m.enabled = {35, 36}
        m.draw('Falco')
        self.assertLines(m.drawn(), expected('Falco', 3, m.lines, m.enabled, m.blast))
        dots, y, color = groups(m.drawn()[1])[-1]
        self.assertEqual((y, color), (f32(25 + highest('Falco')), DJ_LIGHT))
        self.assertEqual((round(dots[0][0], 3), round(dots[-1][1], 3)), (-94.07, 94.07))
        # One at a time, on Battlefield: the side platforms' full hop lines meet in the middle (20.56
        # past their ends, 20 out), so five lines and the highest double jump's.
        m.set_stage(31)
        m.enabled = {2, 4}
        m.draw('Falco')
        self.assertLines(m.drawn(), expected('Falco', 31, m.lines, m.enabled, m.blast))
        self.assertEqual(len(groups(m.drawn()[1])), 6)

    def test_only_the_highest_lines_stop_at_the_live_blast_zones(self):
        m = self.m
        m.add_player(0, FOX)
        m.add_player(1, KIRBY)
        m.set_stage(8)
        m.draw('Fox')
        hops = [line for line in m.drawn()[1] if line[3] != DJ_LIGHT]
        # The hop lines stop past the floors' ends, well inside the blast zones, wherever they are.
        m.blast = (-160.25, 190.5)
        m.draw('Fox')
        lines = m.drawn()[1]
        self.assertEqual([line for line in lines if line[3] != DJ_LIGHT], hops)
        self.assertLines(m.drawn(), expected('Fox', 8, m.lines, m.enabled, m.blast))
        # The highest double jump's goes 29 past the top platform's ends (15.75 out).
        dots = [(l, r) for l, r, _, c in lines if c == DJ_LIGHT]
        self.assertEqual((dots[0][0], dots[-1][1]), (-44.75, 44.75))
        # The blast zones only cut those that would go past them: Kirby's three widest, at -70.25.
        m.blast = (-70.25, 190.5)
        m.draw('Kirby')
        self.assertLines(m.drawn(), expected('Kirby', 8, m.lines, m.enabled, m.blast))
        ends = [(round(dots[0][0], 3), round(dots[-1][1], 3)) for dots, _, color in groups(m.drawn()[1])
                if color == DJ_LIGHT]
        self.assertEqual(ends, [(-50.466, 50.466), (-65.262, 65.262), (-70.25, 78.186), (-70.25, 89.862),
                                (-70.25, 99.666)])

    def test_only_while_the_character_is_in_the_match(self):
        m = self.m
        m.set_stage(31)
        m.draw('Falco')
        self.assertIsNone(m.drawn())
        self.assertEqual([args[0] for args in m.named('Player_GetEntity')], list(range(6)))
        self.assertEqual(m.named('Stage_GetExternalID'), [])
        m.add_player(0, FOX)
        m.add_player(2, FALCO, userdata=False)  # still being set up
        m.draw('Falco')
        self.assertIsNone(m.drawn())
        m.add_player(5, FALCO)  # A CPU's or an opponent's counts too.
        m.draw('Falco')
        self.assertLines(m.drawn(), expected('Falco', 31, m.lines, m.enabled, m.blast))

    def test_other_stages_and_render_passes_draw_nothing(self):
        m = self.m
        for name, (kind, _, _) in CODES.items():
            m.players = {}
            m.add_player(0, kind)
            for stage in (0, 1, 4, 22, 24, 33, 255):
                with self.subTest(code=name, stage=stage):
                    m.set_stage(stage)
                    m.draw(name)
                    self.assertIsNone(m.drawn())
                    self.assertEqual(m.named('GrColl_CheckIfLineEnabled'), [])  # It hangs on a bad line.
            m.set_stage(31)
            for pass_number in (0, 1, 3):
                with self.subTest(code=name, pass_number=pass_number):
                    m.draw(name, pass_number)
                    self.assertEqual(m.calls, [])


@unittest.skipUnless((ROOT / "melee.iso").exists(), "needs a vanilla melee.iso at the repo root")
class IsoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.iso = open(ROOT / "melee.iso", "rb")
        cls.iso.seek(0x420)
        at = struct.unpack('>I', cls.iso.read(4))[0]
        cls.iso.seek(at)
        header = cls.iso.read(0x100)
        offsets, addresses, sizes = (struct.unpack_from('>18I', header, o) for o in (0, 0x48, 0x90))
        cls.iso.seek(at)
        cls.dol = cls.iso.read(max(o + s for o, s in zip(offsets, sizes)))
        cls.sections = [(o, a, s) for o, a, s in zip(offsets, addresses, sizes) if s]

    @classmethod
    def tearDownClass(cls):
        cls.iso.close()

    def word(self, address):
        for offset, start, size in self.sections:
            if start <= address < start + size:
                return struct.unpack_from('>I', self.dol, offset + address - start)[0]
        raise KeyError(hex(address))

    def test_the_asm_files_match_the_iso(self):
        table, stage_numbers = numbers.numbers(self.iso)
        for c in numbers.CODES:
            with self.subTest(code=c[0]):
                self.assertEqual(numbers.asm_path(c[0]).read_text(encoding='utf-8'),
                                 numbers.asm(c, table[c[0]], stage_numbers))

    def test_the_heights_are_target_practices(self):
        # The event's Blasters table and the jumps' highest lasers, worked out the same way.
        sys.path.insert(0, str(ROOT / 'scripts'))
        import laser_heights
        for name, by_hand in (('Fox', (20.197, 40.827)), ('Falco', (20.76, 60.82))):
            fighter = laser_heights.Fighter(self.iso, name)
            a, c = fighter.attr, fighter.constants()
            short, full = heights(name)
            self.assertAlmostEqual(short, laser_heights.peak_laser(a, c, a['hop_v'])[0], places=5)
            self.assertAlmostEqual(full, laser_heights.peak_laser(a, c, a['jump_v'])[0], places=5)
            self.assertEqual((round(short, 3), round(full, 3)), by_hand)
        # The highest double jump: from the full hop's apex (its first frame rises the whole speed),
        # the double jump's rise and the laser, as Target Practice's FullHopDoubleJump and the line.
        for name, by_hand in (('Fox', 81.031), ('Falco', 102.598)):
            fighter = laser_heights.Fighter(self.iso, name)
            a, c = fighter.attr, fighter.constants()
            want = (a['jump_v'] + laser_heights.rise(a['jump_v'], a['gravity']) +
                    laser_heights.rise(a['jump_v'] * a['air_jump_mult'], a['gravity']) + c['air'])
            self.assertAlmostEqual(highest(name), want, places=5)
            self.assertAlmostEqual(highest(name), max(laser_heights.hop(a['jump_v'], a['gravity'], a['terminal'])) +
                                   laser_heights.rise(a['jump_v'] * a['air_jump_mult'], a['gravity']) + c['air'],
                                   places=4)
            self.assertEqual(round(highest(name), 3), by_hand)

    def test_samuss_heights_are_her_super_missiles(self):
        # T11: a super missile from each hop's apex, and from the highest double jump's, as
        # src/jump_lines.h works them out. The aerial super missile spawns on its animation's frame 15,
        # at her cannon, 9.9186 over her feet (SAMUS_MISSILE_RISE).
        sys.path.insert(0, str(ROOT / 'scripts'))
        import samus_missile
        n = samus_missile.missile(self.iso)
        self.assertEqual(n['frame'], 15)
        self.assertAlmostEqual(n['cannon'], 9.9186, delta=.00006)
        self.assertIn('#define SAMUS_MISSILE_RISE 9.9186f', (ROOT / 'src/jump_lines.h').read_text())
        short, full = heights('Samus')
        self.assertAlmostEqual(short, n['short'], places=5)
        self.assertAlmostEqual(full, n['full'], places=5)
        self.assertAlmostEqual(highest('Samus'), n['highest'], places=5)
        # By hand: her short hop rises 1.7 and then 25 * 1.7 - 0.066 * 325, to 22.75; her full hop
        # 2.1 and then 31 * 2.1 - 0.066 * 496, to 34.464; her double jump 28 * 1.89 - 0.066 * 406 =
        # 26.124 from there.
        self.assertEqual((round(short, 3), round(full, 3), round(highest('Samus'), 3)), (32.669, 44.383, 70.507))

    def test_the_platform_lines_are_the_legal_stages(self):
        # The same lines Target Practice's FindPlatform picks from, by DAT ID.
        for stage_id, _, platforms, main, left, right in numbers.stage_numbers(self.iso):
            with self.subTest(stage=stage_id):
                self.assertEqual(set(platforms), set(STAGES[stage_id][1]))
                self.assertAlmostEqual(main, STAGES[stage_id][2], places=5)
                self.assertAlmostEqual(left, -ENDS[stage_id], places=3)
                self.assertAlmostEqual(right, ENDS[stage_id], places=3)

    def test_the_reaches_are_the_events(self):
        # JumpLines_Measure's reach, each hop's drift by its peak (HopReach, tests/hop_reach.py's
        # mirror of it), and its highest_reach: the full hop's drift, then each jump in the air's,
        # from jump_lines.h's tables, added up.
        import test_hop_reach
        import test_targets
        for name, (kind, _, _) in CODES.items():
            with self.subTest(code=name):
                for got, wanted in zip(hop_reaches(name), test_hop_reach.reaches(kind)):
                    self.assertAlmostEqual(got, wanted, places=4)
                out, want = f32(test_hop_reach.reaches(kind)[1]), []
                for jump in range(len(highests(name))):
                    out = f32(out + f32(test_targets.jump_reach(kind, jump)))
                    want.append(out)
                self.assertEqual(len(reaches(name)), len(want))
                for got, wanted in zip(reaches(name), want):
                    self.assertAlmostEqual(got, wanted, places=4)
        # By hand: Fox's full hop drifts 13.14 and his double jump 15.86; Marth's 27.15 and 22.55;
        # Kirby's 19.92 and then 14.796 for each of his first two jumps.
        self.assertEqual([round(r, 3) for r in reaches('Fox') + reaches('Marth') + reaches('Kirby')[:2]],
                         [29.0, 49.7, 34.716, 49.512])
        # And their hops: Fox's short hop drifts 8.16 and his full hop 13.14, Marth's 17.235 and 27.15.
        self.assertEqual([round(r, 3) for r in hop_reaches('Fox') + hop_reaches('Marth')], [8.16, 13.14, 17.235, 27.15])

    def test_each_hook_replaces_the_vanilla_instruction(self):
        for name in CODES:
            hook, words = code(name)
            with self.subTest(code=name):
                self.assertEqual(self.word(hook), replaced(words))

    def test_initialize_pause_runs_once_a_match(self):
        # Only StartMelee calls it, after the players load (PlayerBlock_LoadPlayers at 8016E880),
        # and always: no branch in StartMelee jumps over the call.
        callers = []
        for offset, start, size in self.sections[:7]:  # Text sections.
            for i in range(0, size, 4):
                w = struct.unpack_from('>I', self.dol, offset + i)[0]
                if w >> 26 == 18 and w & 3 == 1 and branch_target(start + i, w) == INITIALIZE_PAUSE[0]:
                    callers.append(start + i)
        self.assertEqual(callers, [PAUSE_CALLER])
        self.assertEqual(branch_target(0x8016E880, self.word(0x8016E880)), 0x8016E2BC)
        for at in range(*START_MELEE, 4):
            target = branch_target(at, self.word(at))
            if target is not None and not self.word(at) & 1:
                self.assertFalse(at < PAUSE_CALLER < target, hex(at))

    def test_initialize_pause_hooks_are_its_prologue_and_epilogue(self):
        # Every instruction before its first call and after its last runs once each time: none of
        # them is a branch but the final blr, nothing branches into them, and none of them touches
        # a float, so no float is live across a hook, whose game calls may change them.
        start, end = INITIALIZE_PAUSE
        words = {at: self.word(at) for at in range(start, end, 4)}
        self.assertEqual(words[start], 0x7C0802A6)  # mflr r0, left free.
        self.assertEqual(words[end - 4], BLR)
        calls = [at for at, w in words.items() if w >> 26 == 18 and w & 1]
        outside = [at for at in words if at < calls[0] or at > calls[-1]]
        hooks = sorted(hook for kind, hook, _ in CODES.values() if kind not in (FOX, FALCO))
        self.assertEqual(hooks, [at for at in outside if at != start])
        for at in outside:
            w = words[at]
            to_register = w >> 26 == 19 and (w >> 1 & 0x3FF) in (16, 528)  # bclr, bcctr (not crclr)
            self.assertFalse(w >> 26 in (16, 18) or (to_register and at != end - 4), hex(at))
            self.assertFalse(48 <= w >> 26 <= 55 or w >> 26 in (59, 63), f'float at {at:08X}')
        for at, w in words.items():
            target = branch_target(at, w)
            if target is not None and not w & 1:
                self.assertTrue(calls[0] < target <= calls[-1], hex(at))


SLIPPI_INI = Path(os.environ.get('APPDATA', '')) / 'Slippi Launcher/netplay/Sys/GameSettings/GALE01r2.ini'


@unittest.skipUnless(SLIPPI_INI.is_file(), "needs Slippi Launcher's netplay Dolphin")
class SlippiTests(unittest.TestCase):
    def test_slippis_codes_leave_the_hooks_alone(self):
        writes, words, section = [], [], None
        for line in SLIPPI_INI.read_text(encoding='utf-8', errors='replace').splitlines():
            line = line.strip()
            if line.startswith('['):
                section = line
            elif section == '[Gecko]' and not line.startswith('$'):
                match = re.match(r'([0-9A-Fa-f]{8}) ([0-9A-Fa-f]{8})(\s|$)', line)
                if match:
                    words += [int(match[1], 16), int(match[2], 16)]
        at = 0
        while at < len(words):
            kind, value = words[at] >> 24 & 0xFE, words[at + 1]
            writes.append(0x80000000 | (words[at] & 0x1FFFFFF))
            at += 2 + {0xC2: 2 * value, 0xC0: 2 * value, 0x06: 2 * ((value + 7) // 8)}.get(kind, 0)
        self.assertGreater(len(writes), 200)
        self.assertFalse([w for w in writes if INITIALIZE_PAUSE[0] <= w < INITIALIZE_PAUSE[1]])
        self.assertFalse({hook for _, hook, _ in CODES.values()} & set(writes))


if __name__ == "__main__":
    unittest.main()
