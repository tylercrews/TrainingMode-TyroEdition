"""Execute the production Recovery Punish Timing fuses in a PowerPC emulator.

python tests/test_recovery_punish.py -v
Builds tests/recovery_punish_probe.c, which includes the production src/recovery_punish_game.c (and
src/recovery_punish.h through it), and runs its GX callback with fixture fighters, recording the GX
FIFO writes. The fuses must be the Recovery Punish Timing Gecko code's, vertex for vertex: both include
the same header, and tests/test_fox_up_b_fuse_gecko.py's expected_fuse and expected_invincibility model
them, and tests/recovery_model.py the header's tables, each row of which is also checked against the
disc's scripts. The tint is Cue_Draw's,
which tests/test_settings.py covers (RecoveryPunishTintTests). Needs Unicorn in build/test-deps and
build/Start.dol.
"""
from pathlib import Path
import math
import struct
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "build/test-deps"))
from unicorn import UC_HOOK_MEM_WRITE
from test_score_storage import NativeMachine
import recovery_model as model
from test_fox_up_b_fuse_gecko import expected_fuse, expected_invincibility, FTKIND_FOX, FTKIND_FALCO, HOLD, HOLD_AIR, WAIT

ELF = ROOT / "build/recovery-punish-test.elf"
FIFO, CAMERA_FLAG = 0xCC008000, 0x80031060
(LINKS, LINK, CREATES, LINES_GX_LINK, LINES_GX_PASS, GX_QUADS, FLAG, MAX_VERTICES, OFF_KIND, OFF_STATE,
 OFF_FRAME, OFF_POS, INV_MAX_VERTICES, OFF_LEDGE, OFF_RESPAWN, OFF_RATE,
 OFF_VARS, OFF_ECB, AIR_DODGE, SMASH_FLAG) = range(20)
PRESENT, DEAD, ASLEEP, INVISIBLE = 1, 2, 4, 8
AT = (10.0, 20.0, 0.0)


def build(elf=ELF):
    compiler = Path("C:/devkitPro/devkitPPC/bin/powerpc-eabi-gcc.exe")
    subprocess.run([
        str(compiler) if compiler.exists() else "powerpc-eabi-gcc", "-O2", "-w",
        "-ffreestanding", "-fno-builtin", "-msdata=none", "-mcpu=750", "-nostdlib",
        "-Wl,-Ttext=0x80600000,-e,TestInit,--unresolved-symbols=ignore-all",
        "tests/recovery_punish_probe.c", "-o", str(elf)
    ], cwd=ROOT, check=True)


def bits(value):
    return struct.unpack(">I", struct.pack(">f", value))[0]


def f32(word):
    return struct.unpack(">f", struct.pack(">I", word))[0]


class Machine(NativeMachine):
    def __init__(self):
        super().__init__()
        elf = ELF.read_bytes()
        offset = struct.unpack_from(">I", elf, 0x20)[0]
        stride, count = struct.unpack_from(">HH", elf, 0x2E)
        sections = [struct.unpack_from(">10I", elf, offset + i * stride) for i in range(count)]
        self.symbols = {}
        for _, kind, flags, address, at, size, link, _, _, entry in sections:
            if flags & 2 and size and kind != 8:
                self.cpu.mem_write(address, elf[at:at + size])
            if kind == 2:
                strings = sections[link]
                names = elf[strings[4]:strings[4] + strings[5]]
                for index in range(0, size, entry):
                    name, value, *_ = struct.unpack_from(">IIIBBH", elf, at + index)
                    self.symbols[names[name:].split(b"\0", 1)[0].decode()] = value
        self.cpu.mem_map(0xCC000000, 0x10000)
        self.fifo = []
        self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.write, begin=FIFO, end=FIFO + 3)
        self.camera_flag(0)
        self.fn("TestInit")

    def camera_flag(self, flag):
        """The drawing camera's flag, which 0x80031060 returns: li r3,flag; blr."""
        self.cpu.mem_write(CAMERA_FLAG, struct.pack(">2I", 0x38600000 | flag, 0x4E800020))
        self.cpu.ctl_flush_tb()  # Unicorn would keep running the code it translated before.

    def write(self, uc, access, address, size, value, data):
        self.fifo.append((size, value & 0xFFFFFFFF))

    def fn(self, name, *args):
        return self.call(self.symbols[name], *args, count=20000000)

    def info(self, what):
        return self.fn("TestInfo", what)

    def fighter(self, ply=0, ms=0, kind=FTKIND_FOX, state=HOLD_AIR, frame=0.0, how=PRESENT, at=AT):
        self.fn("TestFighter", ply * 2 + ms, kind, state, how, bits(frame), *(bits(v) for v in at))

    def move(self, state, kind, start, frame, how=PRESENT):
        """The fighter in this state of the table, on this frame of the move."""
        timer, var = model.TIMERS.get((state, kind), (0, 0))
        self.fighter(kind=kind, state=state, frame=35.0 if timer else float(frame - start), how=how)
        if timer:  # The animation is held, and the code counts down.
            self.fn("TestVar", 0, var, timer - (frame - start))

    def timers(self, ledge=0, respawn=0, ply=0, ms=0, rate=1.0):
        self.fn("TestTimers", ply * 2 + ms, ledge, respawn, bits(rate))

    def draw(self, render_pass=None):
        """[(vertex count, shape, size, no_depth, [(x, y, z, rgba)])] of one GX callback."""
        return self.drawn("TestGX", self.info(LINES_GX_PASS) if render_pass is None else render_pass)

    def drawn(self, name, *args):
        self.fifo = []
        self.fn(name, *args)
        stream, batches = list(self.fifo), []
        for i in range(self.fn("TestBegins")):
            count, shape, size, no_depth = (self.fn("TestBegin", i, w) for w in range(4))
            vertices = []
            for _ in range(count):
                (s0, x), (s1, y), (s2, z) = stream[:3]
                rgba = tuple(value for _, value in stream[3:7])
                assert (s0, s1, s2) == (4, 4, 4) and all(s == 1 for s, _ in stream[3:7])
                vertices.append((f32(x), f32(y), f32(z), rgba))
                stream = stream[7:]
            batches.append((count, shape, size, no_depth, vertices))
        assert not stream, "every vertex belongs to a GFX_Start"
        return batches


class RecoveryPunishTimingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build()

    def setUp(self):
        self.m = Machine()

    def assertFuse(self, batch, frame, at=AT):
        """One batch of quads with no depth test: the Gecko code's fuse on this frame."""
        self.assertBatch(batch, expected_fuse(*at, frame), self.m.info(MAX_VERTICES))

    def assertInvincibility(self, batch, left, width, frame=None, at=AT):
        self.assertBatch(batch, expected_invincibility(*at, left, width, frame), self.m.info(INV_MAX_VERTICES))

    def assertBatch(self, batch, quads, most):
        count, shape, size, no_depth, vertices = batch
        want = [vertex for quad in quads for vertex in quad]
        self.assertEqual((count, shape, no_depth), (len(want), self.m.info(GX_QUADS), 1))
        self.assertLessEqual(count, most)
        for got, (x, y, z, color) in zip(vertices, want):
            self.assertEqual(got[3], color)
            for a, b in zip(got[:3], (x, y, z)):
                self.assertAlmostEqual(a, b, places=4)

    def test_the_drawer_is_made_once_a_match_behind_the_fighters(self):
        m = self.m
        self.assertEqual([m.info(w) for w in (CREATES, LINKS, LINK)], [1, 1, m.info(LINES_GX_LINK)])
        self.assertEqual((m.info(LINES_GX_LINK), m.info(LINES_GX_PASS)), (4, 0))  # MATCHGX_4, before the fighters.
        m.fn("TestMatchStart")  # Already made this match.
        self.assertEqual(m.info(CREATES), 1)
        m.fn("TestSceneChange")  # Native cleanup frees it; the next match makes another.
        m.fn("TestMatchStart")
        self.assertEqual([m.info(w) for w in (CREATES, LINKS)], [2, 2])

    def test_it_reads_the_fighter_where_the_game_keeps_it(self):
        # Vanilla's FighterData: the Gecko code reads the same offsets.
        m = self.m
        self.assertEqual([m.info(w) for w in (OFF_KIND, OFF_STATE, OFF_FRAME, OFF_POS)], [4, 0x10, 0x894, 0xB0])
        self.assertEqual([m.info(w) for w in (OFF_LEDGE, OFF_RESPAWN, OFF_RATE, OFF_VARS)],
                         [0x1990, 0x1994, 0x89C, 0x2340])
        self.assertEqual(m.info(FLAG), 37)  # TM_FLAG_RECOVERY_PUNISH, the flag field's index.

    def test_every_frame_of_the_charge_draws_the_gecko_codes_fuse(self):
        for state in (HOLD, HOLD_AIR):
            for frame in range(43):
                with self.subTest(state=state, frame=frame):
                    self.m.fighter(state=state, frame=float(frame))
                    batches = self.m.draw()
                    self.assertEqual(len(batches), 1)
                    self.assertFuse(batches[0], frame)

    def test_every_state_in_the_table_draws_its_moves_fuse(self):
        m, most = self.m, self.m.info(MAX_VERTICES)
        for state, kind, name, start in model.STATES:
            frames, windows = model.MOVES[name]
            for frame in model.state_frames(state, kind, name, start):
                m.move(state, kind, start, frame)
                batches = m.draw()
                self.assertEqual(len(batches), 1 if frames else 0, (name, state, frame))
                if frames:
                    self.assertBatch(batches[0], model.expected_move(*AT, frames, windows, frame), most)

    def test_an_air_dodge_shows_anywhere_and_ends_when_it_lands(self):
        m, falcon, most = self.m, model.KINDS["FTKIND_FALCON"], self.m.info(MAX_VERTICES)
        self.assertEqual(m.info(AIR_DODGE), model.AIR_DODGE)
        frames, windows = model.MOVES["MOVE_AIR_DODGE"]
        self.assertEqual((frames, [tuple(w)[:2] for w in windows]), (50, [(4, 30)]))  # Startup, invincible, endlag.
        for height in (0.0, AT[1], AT[1] + 30):  # Over the stage, a wavedash, and under it.
            m.fn("TestFloor", 1, *(bits(v) for v in (-85.0, 85.0, height)))
            for frame in (0, 3, 4, 29, 30, 49):
                m.fighter(kind=falcon, state=model.AIR_DODGE, frame=float(frame))
                batches = m.draw()
                self.assertEqual((len(batches), m.fn("TestCasts")), (1, 0))
                self.assertBatch(batches[0], model.expected_move(*AT, frames, windows, frame), most)
        m.fighter(kind=falcon, state=43, frame=1.0)  # LandingFallSpecial, the wavedash's landing.
        self.assertEqual(m.draw(), [])

    def test_a_grapple_only_shows_with_no_floor_under_it_until_it_latches(self):
        m, most = self.m, self.m.info(MAX_VERTICES)
        self.assertEqual(m.info(OFF_ECB), 0x780)
        x, y, _ = AT
        # The floor's ends and height, how far up the ECB's bottom is, and whether it shows.
        for x0, x1, height, bottom, shows in (
                (-85.0, 85.0, 0.0, 0.0, False), (-85.0, 85.0, y, 0.0, False),  # Over the stage.
                (-85.0, x - 0.5, 0.0, 0.0, True), (x + 0.5, 85.0, 0.0, 0.0, True),  # Past either edge.
                (-85.0, 85.0, y + 30, 0.0, True), (-85.0, 85.0, y + 5, 0.0, True),  # Under it.
                (-85.0, 85.0, y + 5, 6.0, False),  # Its feet are under it, but what lands isn't.
                (-85.0, 85.0, y - 300, 0.0, False)):
            with self.subTest(x0=x0, x1=x1, height=height, bottom=bottom):
                m.fn("TestFloor", 1, *(bits(v) for v in (x0, x1, height)))
                m.fn("TestECB", 0, bits(bottom))
                m.fighter(kind=model.KINDS["FTKIND_SAMUS"], state=357, frame=12.0)
                self.assertEqual((len(m.draw()), m.fn("TestCasts")), (int(shows), 1))
        m.fn("TestECB", 0, bits(0.0))
        # No other recovery looks for one.
        m.fn("TestFloor", 1, *(bits(v) for v in (-85.0, 85.0, 0.0)))
        m.fighter(frame=25.0)
        self.assertFuse(m.draw()[0], 25)
        self.assertEqual(m.fn("TestCasts"), 0)
        for state, kind, name in ((360, "LINK", "LINKS"), (360, "YOUNGLINK", "LINKS"), (357, "SAMUS", "SAMUS")):
            kind = model.KINDS["FTKIND_" + kind]
            for x0, shows in ((-85.0, False), (AT[0] + 0.5, True)):
                m.fn("TestFloor", 1, *(bits(v) for v in (x0, 85.0, 0.0)))
                m.fighter(kind=kind, state=state, frame=12.0)
                batches = m.draw()
                self.assertEqual((len(batches), m.fn("TestCasts")), (int(shows), 1))
                if shows:
                    self.assertBatch(batches[0], model.expected_move(*AT, *model.MOVES[f"MOVE_{name}_GRAPPLE"], 12), most)
                m.fighter(kind=kind, state=state + 1, frame=12.0)
                m.fn("TestChain", 0, (model.CHAINS[state + 1, kind] - 0x222C) // 4, model.HANGING, bits(100.0))
                self.assertEqual((len(m.draw()), m.fn("TestCasts")), (1, 1))  # Latched, it's on a wall.

    def test_a_latched_grapple_has_a_fuse_only_while_it_hangs(self):
        m, most = self.m, self.m.info(MAX_VERTICES)
        frames, windows = model.MOVES[model.HANG]
        self.assertEqual((frames, windows, model.unit(frames)), (180, [], 0.4 / 3))
        for (state, kind), chain in model.CHAINS.items():
            word = (chain - 0x222C) // 4
            m.fighter(kind=kind, state=state, frame=24.0)  # The animation stops long before the hang does.
            for left in range(180, -1, -1):  # 180 on its first frame, then 0 on its last.
                m.fn("TestChain", 0, word, model.HANGING, bits(float(left)))
                m.timers(ledge=max(left - 170, 0))
                batches = m.draw()
                shown = min(180 - left, 179)
                self.assertBatch(batches[0], model.expected_move(*AT, frames, windows, shown), most)
                self.assertEqual(len(batches), 2 if left > 170 else 1)
                if left > 170:  # At the hang's size, so its end is still over the frame they can be hit on.
                    self.assertBatch(batches[1], expected_invincibility(*AT, left - 170, 30, shown, frames, 0.4 / 3), most)
            for chain_state, left in ((model.SWINGING, 0.0), (model.PULLING, 0.0), (model.PULLING, 90.0)):
                m.fn("TestChain", 0, word, chain_state, bits(left))
                self.assertEqual(m.draw(), [])
            m.fn("TestChain", 0, 7 - word, model.HANGING, bits(90.0))
            self.assertEqual(m.draw(), [])  # No chain where this one keeps it.

    def test_yoshis_double_jump_is_only_his_and_shows_over_the_stage(self):
        m, jump = self.m, model.MOVES["MOVE_YOSHI_DOUBLE_JUMP"]
        self.assertEqual(jump, (70, [(0, 70, model.INVULNERABLE)]))
        m.fn("TestFloor", 1, *(bits(v) for v in (-85.0, 85.0, 0.0)))
        for kind in model.PLAYABLE:
            m.fighter(kind=kind, state=27, frame=11.0)
            batches = m.draw()
            self.assertEqual(len(batches), int(kind == model.KINDS["FTKIND_YOSHI"]))
            if batches:
                self.assertBatch(batches[0], model.expected_move(*AT, *jump, 11), m.info(MAX_VERTICES))
        for state in (25, 26, 28, 65):  # His first jump, the jump back he never uses, and a neutral air out of it.
            m.fighter(kind=model.KINDS["FTKIND_YOSHI"], state=state, frame=11.0)
            self.assertEqual(m.draw(), [])

    def test_a_character_vanished_in_its_move_keeps_its_fuses(self):
        m = self.m
        for state, kind, name, start in model.STATES:
            m.move(state, kind, start, start, PRESENT | INVISIBLE)
            m.timers(ledge=9)
            batches = m.draw()
            self.assertEqual(len(batches), 2 if (state, kind) in model.TIMERS else 0, (name, state))
            if batches:
                self.assertBatch(batches[0], model.expected_move(*AT, *model.MOVES[name], start), m.info(MAX_VERTICES))
            m.timers()

    def test_a_second_zip_goes_back_to_the_zips_part_of_the_fuse(self):
        m, pikachu = self.m, model.KINDS["FTKIND_PIKACHU"]
        frames, windows = model.MOVES["MOVE_PIKACHU_QUICK_ATTACK"]
        for state, start, shown in ((356, 0, 13), (357, 14, 14), (358, 19, 27), (357, 14, 14), (358, 19, 68)):
            m.move(state, pikachu, start, shown)
            self.assertBatch(m.draw()[0], model.expected_move(*AT, frames, windows, shown), m.info(MAX_VERTICES))

    def test_luigis_flight_picks_up_from_his_launch_and_jumps_to_its_end(self):
        m, luigi = self.m, model.KINDS["FTKIND_LUIGI"]
        frames, windows = model.MOVES["MOVE_LUIGI_MISSILE"]
        for state, frame, shown in ((353, 3, 3), (351, 4, 4), (351, 20, 20), (352, 0, 44), (354, 0, 0), (352, 29, 73)):
            m.fighter(kind=luigi, state=state, frame=float(frame))
            self.assertBatch(m.draw()[0], model.expected_move(*AT, frames, windows, shown), m.info(MAX_VERTICES))

    def test_landing_a_falcon_kick_starts_its_own_fuse_at_any_point(self):
        m = self.m
        kick, landing = (model.MOVES["MOVE_FALCON_KICK" + end] for end in ("", "_LANDING"))
        for kind in (model.KINDS["FTKIND_FALCON"], model.KINDS["FTKIND_GANONDORF"]):
            for state, frame, move, shown in ((359, 20, kick, 20), (360, 0, landing, 0), (361, 5, kick, 35),
                                              (360, 1.6, landing, 1), (360, 44.8, landing, 44)):
                m.fighter(kind=kind, state=state, frame=float(frame))
                self.assertBatch(m.draw()[0], model.expected_move(*AT, *move, shown), m.info(MAX_VERTICES))

    def test_a_move_with_no_set_end_has_no_fuse_of_its_own(self):
        m, seen = self.m, 0
        for state, kind, name, _ in model.STATES:
            if model.MOVES[name][0]:
                continue
            seen += 1
            for frame in (0.0, 9.0, 300.0):
                m.fighter(kind=kind, state=state, frame=frame)
                m.timers()
                self.assertEqual(m.draw(), [])
                m.timers(ledge=9)  # The invincibility fuse is centered, as without a move.
                batches = m.draw()
                self.assertEqual(len(batches), 1)
                self.assertInvincibility(batches[0], 9, 30)
            m.timers()
        # Ness's 4, Kirby's 2, Luigi's 4, Jigglypuff's 13, Pikachu's 4, Pichu's 4, Yoshi's 6, the grapples' 3.
        self.assertEqual(seen, 40)

    def test_a_counter_past_its_ends_stays_in_its_state(self):
        m = self.m
        frames, windows = model.MOVES["MOVE_SHEIK_VANISH"]
        for left, frame in ((25, 36), (20, 36), (1, 55), (0, 55), (-3, 55)):
            m.fighter(kind=model.KINDS["FTKIND_SHEIK"], state=359, frame=35.0)
            m.fn("TestVar", 0, 0, left & 0xFFFFFFFF)
            self.assertBatch(m.draw()[0], model.expected_move(*AT, frames, windows, frame), m.info(MAX_VERTICES))

    def test_moves_of_every_shape(self):
        """Windows at the start, at the end, touching, cyan, and none at all."""
        m, most = self.m, self.m.info(MAX_VERTICES)
        pack = lambda w: w[0] << 16 | w[1] << 8 | w[2]
        hit, cyan = model.HIT, model.INVULNERABLE
        m.fighter(state=WAIT)
        for frames, windows in ((20, []), (30, [(0, 30, hit)]), (12, [(0, 4, cyan)]), (50, [(45, 50, hit)]),
                                (85, [(3, 6, hit), (11, 67, hit)]), (40, [(5, 6, hit), (6, 9, cyan), (30, 40, hit)]),
                                (250, [(1, 2, cyan), (100, 110, hit), (200, 249, cyan)])):
            packed = [pack(w) for w in windows] + [0] * (3 - len(windows))
            for frame in range(frames):
                batches = m.drawn("TestMove", frames, frame, *packed, 7)
                self.assertBatch(batches[0], model.expected_move(*AT, frames, windows, frame), most)
                self.assertBatch(batches[1], expected_invincibility(*AT, 7, 30, frame, frames, model.unit(frames)), most)
                for invulnerable in (0, 1):
                    self.assertEqual(m.fn("TestMoveTint", frames, frame, *packed, invulnerable),
                                     model.tint(windows, frame, invulnerable))

    def test_it_follows_fox_and_holds_its_last_frame(self):
        m = self.m
        m.fighter(frame=7.0, at=(-60.5, 3.25, 1.0))
        self.assertFuse(m.draw()[0], 7, at=(-60.5, 3.25, 1.0))
        m.fighter(frame=20.5)  # A rate below 1 lands between frames: the frame it's in.
        self.assertFuse(m.draw()[0], 20)
        m.fighter(frame=43.0)  # The animation's end, the frame it launches on.
        self.assertFuse(m.draw()[0], 42)
        for frame in (-1.0, math.nan):
            m.fighter(frame=frame)
            self.assertEqual(m.draw(), [])

    def test_nothing_for_other_states_characters_or_foxes_it_cant_show(self):
        m = self.m
        mario, shine = model.KINDS["FTKIND_MARIO"], 360
        for kind, state, how in ((FTKIND_FOX, shine, PRESENT), (FTKIND_FOX, WAIT, PRESENT),
                                 (FTKIND_FALCO, shine, PRESENT), (mario, HOLD_AIR, PRESENT),
                                 (FTKIND_FOX, HOLD, PRESENT | DEAD), (FTKIND_FOX, HOLD, PRESENT | ASLEEP),
                                 (FTKIND_FOX, HOLD, PRESENT | INVISIBLE), (FTKIND_FOX, HOLD, 0)):
            with self.subTest(kind=kind, state=state, how=how):
                m.fighter(kind=kind, state=state, how=how, frame=25.0)
                self.assertEqual(m.draw(), [])

    def test_the_specials_that_are_attacks_on_the_ground_only_show_in_the_air(self):
        for name, ground, air in (("MARTH", 349, 358), ("ROY", 349, 358), ("JIGGLYPUFF", 363, 364), ("DK", 379, 380),
                                  ("MARIO", 345, 346), ("DRMARIO", 345, 346), ("KIRBY", 383, 384),
                                  ("FALCON", 349, 351), ("GANONDORF", 349, 351),
                                  # Down-Bs.
                                  ("MARIO", 349, 350), ("DRMARIO", 349, 350), ("LUIGI", 357, 358),
                                  ("FALCON", 357, 359), ("GANONDORF", 357, 359)):
            with self.subTest(name=name, air=air):
                for state, fuses in ((ground, 0), (air, 1)):
                    self.m.fighter(kind=model.KINDS["FTKIND_" + name], state=state, frame=8.0)
                    self.assertEqual(len(self.m.draw()), fuses)

    def test_it_draws_once_a_frame_only_with_the_setting_on(self):
        m = self.m
        m.fighter(frame=25.0)
        for render_pass in (1, 2):
            self.assertEqual(m.draw(render_pass), [])
        m.camera_flag(1)  # The camera's first call for pass 0.
        self.assertEqual(m.draw(), [])
        m.camera_flag(0)
        self.assertEqual(len(m.draw()), 1)
        m.fn("TestOn", 0)
        self.assertEqual(m.draw(), [])

    def test_every_ports_fox_in_port_order(self):
        m = self.m
        m.fighter(ply=0, frame=3.0, at=(0.0, 0.0, 0.0))
        m.fighter(ply=3, state=HOLD, frame=30.0, at=(50.0, 10.0, 0.0))
        m.fighter(ply=5, kind=model.KINDS["FTKIND_MARIO"], frame=30.0)
        batches = m.draw()
        self.assertEqual(len(batches), 2)
        self.assertFuse(batches[0], 3, at=(0.0, 0.0, 0.0))
        self.assertFuse(batches[1], 30, at=(50.0, 10.0, 0.0))

    def test_ledge_invincibility_burns_a_30_frame_fuse_for_any_character(self):
        m = self.m
        for kind in range(33):  # Every fighter kind, Nana's included.
            m.fighter(kind=kind, state=WAIT)
            m.timers(ledge=17)
            batches = m.draw()
            self.assertEqual(len(batches), 1)
            self.assertInvincibility(batches[0], 17, 30)
        for left in range(30, 0, -1):
            m.timers(ledge=left)
            self.assertInvincibility(m.draw()[0], left, 30)
        m.timers()
        self.assertEqual(m.draw(), [])

    def test_respawn_invincibility_crosses_a_full_fuse_and_then_burns_it(self):
        m = self.m
        m.fighter(kind=FTKIND_FALCO, state=WAIT)
        ends, sparks, lit = [], [], []
        for left in range(120, 0, -1):
            m.timers(respawn=left)
            batch, = m.draw()
            self.assertInvincibility(batch, left, 60)
            fuse, spark = batch[4][4:8], batch[4][8:12]
            lit.append(round((fuse[1][0] - fuse[0][0]) / 0.4))
            ends.append(round(fuse[1][0], 3))
            sparks.append(round((spark[0][0] + spark[1][0]) / 2, 3))
        self.assertEqual(lit, [60] * 60 + list(range(60, 0, -1)))  # Full for a pass, then burning away.
        self.assertEqual(set(ends), {22.0})
        self.assertEqual(sparks[:60], sparks[60:])  # The same two passes, left to right.
        self.assertEqual(sparks[:60], sorted(sparks[:60]))

    def test_the_longer_timer_wins_and_a_long_ledge_timer_is_60_wide(self):
        m = self.m
        m.fighter(state=WAIT)
        for ledge, respawn, left, width in ((30, 90, 90, 60), (30, 10, 30, 30), (12, 12, 12, 30), (5, 6, 6, 60),
                                            (14, 0, 14, 30), (31, 0, 31, 60), (90, 0, 90, 60)):
            with self.subTest(ledge=ledge, respawn=respawn):
                m.timers(ledge, respawn)
                self.assertInvincibility(m.draw()[0], left, width)

    def test_during_a_recovery_it_starts_at_the_spark_and_ends_where_he_can_be_hit(self):
        m = self.m
        for start, timers in ((0, dict(ledge=30)), (9, dict(ledge=12)), (0, dict(respawn=100))):
            total = max(timers.values())
            for frame in range(start, 43):
                left = total - (frame - start)
                m.fighter(frame=float(frame))
                m.timers(**{name: max(left, 0) for name in timers})
                batches = m.draw()
                self.assertFuse(batches[0], frame)
                self.assertEqual(len(batches), 2 if left > 0 else 1)
                if left > 0:
                    self.assertInvincibility(batches[1], left, 60, frame)
                if 0 < left <= 60:  # Its end stays over one frame of the move: the first he can be hit on.
                    end = batches[1][4][5][0]
                    self.assertAlmostEqual(end, AT[0] - 43 * 0.2 + (start + total) * 0.4, places=4)
                    # The two sparks are in line, with a gap between them.
                    self.assertAlmostEqual(batches[0][4][-4][0], batches[1][4][-4][0], places=4)
                    self.assertLess(batches[0][4][-2][1], batches[1][4][-4][1])

    def test_a_throws_8_frames_show_nothing_but_a_longer_timer_does(self):
        m = self.m
        for state in (219, 220, 221, 222):
            for rate in (0.5, 0.83, 1.0, 1.37):  # A throw's speed follows the victim's weight.
                for count in range(12):
                    m.fighter(state=state, frame=count * rate)
                    m.timers(respawn=max(8 - count, 0), rate=rate)
                    self.assertEqual(m.draw(), [], (state, rate, count))
                    for left in (100 - count, 9 - count):  # What was left when it started.
                        m.timers(respawn=max(left, 0), rate=rate)
                        batches = m.draw()
                        self.assertEqual(len(batches), int(left > 0), (state, rate, count, left))
                        if left > 0:
                            self.assertInvincibility(batches[0], left, 60)
            m.fighter(state=state, frame=3.0)
            m.timers(ledge=4, respawn=5)  # The ledge's timer isn't the throw's.
            self.assertInvincibility(m.draw()[0], 4, 30)
        for state in (218, 223):
            m.fighter(state=state)
            m.timers(respawn=8)
            self.assertInvincibility(m.draw()[0], 8, 60)

    def test_no_invincibility_fuse_for_a_fighter_it_cant_show_or_with_the_setting_off(self):
        m = self.m
        m.timers(ledge=20, respawn=20)
        for how in (0, PRESENT | DEAD, PRESENT | ASLEEP, PRESENT | INVISIBLE):
            m.fighter(state=WAIT, how=how)
            self.assertEqual(m.draw(), [])
        m.fighter(state=WAIT)
        self.assertEqual(len(m.draw()), 1)
        m.fn("TestOn", 0)
        self.assertEqual(m.draw(), [])

    def test_nana_has_her_own(self):
        m = self.m
        m.fighter(ply=2, kind=10, state=WAIT, at=(0.0, 0.0, 0.0))
        m.fighter(ply=2, ms=1, kind=11, state=WAIT, at=(-30.0, 5.0, 0.0))
        m.timers(respawn=90, ply=2)
        m.timers(ledge=25, ply=2, ms=1)
        batches = m.draw()
        self.assertEqual(len(batches), 2)
        self.assertInvincibility(batches[0], 90, 60, at=(0.0, 0.0, 0.0))
        self.assertInvincibility(batches[1], 25, 30, at=(-30.0, 5.0, 0.0))

    def test_the_ice_climbers_up_b_draws_a_fuse_for_each(self):
        m, popo, nana, most = self.m, (0.0, 0.0, 0.0), (6.0, 4.0, 0.0), self.m.info(MAX_VERTICES)
        # Popo's state and frame in it, then Nana's: winding up, thrown, and Popo pulled up after her.
        for state, frame, hers, her_frame in ((352, 5, 361, 1), (353, 0, 365, 0), (354, 0, 365, 12)):
            m.fighter(ply=1, kind=10, state=state, frame=float(frame), at=popo)
            m.fighter(ply=1, ms=1, kind=11, state=hers, frame=float(her_frame), at=nana)
            batches = m.draw()
            self.assertEqual(len(batches), 2)
            for batch, at, move, shown in (
                    (batches[0], popo, "MOVE_POPO_BELAY", frame + {352: 0, 353: 17, 354: 29}[state]),
                    (batches[1], nana, "MOVE_NANA_BELAY", her_frame + {361: 0, 365: 13}[hers])):
                self.assertBatch(batch, model.expected_move(*at, *model.MOVES[move], shown), most)


class TableTest(unittest.TestCase):
    # What a character's code does while its state counts down: the special attribute with the count,
    # and the item it leaves behind, if that hits. The teleports are intangible (ftColl_8007B62C).
    SHEIK, MEWTWO, ZELDA = (model.KINDS["FTKIND_" + name] for name in ("SHEIK", "MEWTWO", "ZELDA"))
    COUNTS = {SHEIK: 0x38, MEWTWO: 0x50, ZELDA: 0x48}
    ITEMS = {SHEIK: 2}  # it_802B1C60's explosion.
    # Fox's and Falco's travel counts down from a float. Their side-Bs make the illusion (it_8029CEB4)
    # when the script sets flag 2, and it counts its life down from that same frame.
    TRAVEL = {FTKIND_FOX: 0x68, FTKIND_FALCO: 0x68}
    # Pikachu's and Pichu's zips hold their animation on its last frame, 13, keeping whatever hitbox
    # the startup's last frame made (Ft_MF_SkipHit).
    ZIPS = {model.KINDS["FTKIND_PIKACHU"]: 0x60, model.KINDS["FTKIND_PICHU"]: 0x60}
    # Later states whose code advances the animation on entering (ftAnim_8006EBA4): the first frame
    # drawn is 1, so they start a frame before the state before them ends. The teleports' endings and
    # Peach's parasol opening (ftCo_800CEFE0).
    ADVANCED = {(state, kind) for kind, states in ((SHEIK, (357, 360)), (ZELDA, (351, 354)), (MEWTWO, (355, 358)),
                                                   (model.KINDS["FTKIND_PEACH"], (369,))) for state in states}
    # A state its code ends when the script sets a flag: (which, value).
    # Popo's throw ends as Nana pulls him up.
    FLAG_ENDS = {(360, model.KINDS["FTKIND_BOWSER"]): (2, 2),
                 (348, model.KINDS["FTKIND_POPO"]): (1, 1), (353, model.KINDS["FTKIND_POPO"]): (1, 1),
                 (360, model.KINDS["FTKIND_PEACH"]): (3, 1)}
    # A shorter startup that joins its move partway, to end where the longer one does: Peach's side-B
    # on the ground.
    JOINS = {(354, model.KINDS["FTKIND_PEACH"])}
    # A state whose code makes an item that hits as it starts, in either of its states: Peach's
    # explosion (it_802BD158), whose second is for a smashed side-B.
    EXPLOSIONS = {(359, model.KINDS["FTKIND_PEACH"]): 0}
    ILLUSIONS = {FTKIND_FOX: 2, FTKIND_FALCO: 3}
    # Side-Bs whose launch turns into the flight when its script sets flag 0, on the same frame and keeping
    # its hitbox (Ft_MF_SkipHit). From then on it's the flight's script that runs: (the flight, its launches).
    FLIGHTS = {model.KINDS["FTKIND_LUIGI"]: (351, (347, 348, 353, 354)),
               model.KINDS["FTKIND_PIKACHU"]: (350, (347, 352)), model.KINDS["FTKIND_PICHU"]: (350, (347, 352))}
    # Touching someone only starts Falcon's and Ganondorf's punch while flag 0 is on (ftCa_SpecialS_OnDetect).
    DETECTS = {(351, model.KINDS["FTKIND_FALCON"]), (351, model.KINDS["FTKIND_GANONDORF"])}
    # Armor its code sets for the whole state (ftYs_JumpAerial_Enter), from one of his attributes.
    ARMOR = {(27, model.KINDS["FTKIND_YOSHI"]): 0x8}
    # The states of a move with no set end that make its hitbox: Rollout's rolls, which her code turns off
    # under the speed at 0xCC of her attributes, and Yoshi's roll and bounce.
    ROLLS = {(state, model.KINDS["FTKIND_JIGGLYPUFF"]) for state in (350, 358)} | \
            {(state, model.KINDS["FTKIND_YOSHI"]) for state in (357, 362)}

    @staticmethod
    def commands(fighter, action, f):
        """The commands of an action's script, up to its end."""
        at, out = fighter.actions[action][2], []
        while f.u32(fighter.body, at) >> 26:
            out.append(f.u32(fighter.body, at) >> 24 & 0xFC)
            at += f.CMD_LENGTHS.get(out[-1], 4)
        return out

    def test_the_rows_make_sense(self):
        self.assertEqual(len({row[:2] for row in model.STATES}), len(model.STATES))  # One move a state.
        for name, (frames, windows) in model.MOVES.items():
            with self.subTest(move=name):
                self.assertLessEqual(len(windows), model.MAX_WINDOWS)
                self.assertLess(frames, 256)
                if not frames:  # Nothing, or a hit its code turns on and off.
                    self.assertIn(windows, ([], [(0, 1, model.HIT)]))
                    continue
                edges = [0] + [edge for start, end, _ in windows for edge in (start, end)] + [frames]
                self.assertEqual(edges, sorted(edges))
                self.assertTrue(all(start < end for start, end, _ in windows))

    @unittest.skipUnless((ROOT / "melee.iso").is_file(), "melee.iso is not at the repo root")
    def test_the_grapples_hang_is_the_discs(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import recovery_windows as disc
        with open(ROOT / "melee.iso", "rb") as iso:
            word = disc.read_dol(iso)
            for (state, kind), chain in model.CHAINS.items():
                fighter = disc.Fighter(iso, word, kind)
                self.assertEqual(fighter.attribute(0xB8 if chain == 0x2238 else 0xD0), model.MOVES[model.HANG][0])
                self.assertEqual([fighter.actions[fighter.states[s]][0] for s in (state - 1, state)],
                                 ["AirCatch", "AirCatchHit"])

    @unittest.skipUnless((ROOT / "melee.iso").is_file(), "melee.iso is not at the repo root")
    def test_every_move_is_the_discs(self):
        """Its frames and windows, from the animation and the script of each state it runs through."""
        sys.path.insert(0, str(ROOT / "scripts"))
        import recovery_windows as disc
        with open(ROOT / "melee.iso", "rb") as iso:
            word, discs = disc.read_dol(iso), {}
            for _, kind, _, _ in model.STATES:
                if kind not in discs:
                    discs[kind] = disc.Fighter(iso, word, kind)
                    for state in {state for state, *_ in model.STATES if state < disc.FIRST_SPECIAL}:
                        discs[kind].states[state] = disc.Fighter.common(word, state)
        popo, nana = model.KINDS["FTKIND_POPO"], model.KINDS["FTKIND_NANA"]
        self.assertEqual({kind for state, kind, *_ in model.STATES if state == model.AIR_DODGE}, set(model.PLAYABLE))
        for name, (frames, windows) in model.MOVES.items():
            # Nana's file has none of the actions everyone has: she uses Popo's.
            fighters = {**discs, nana: discs[popo]} if name.startswith("MOVE_AIR_DODGE") else discs
            if name.startswith("MOVE_AIR_DODGE"):
                self.assertEqual(discs[nana].length(discs[nana].states[model.AIR_DODGE]), 0)
                self.assertEqual({discs[k].actions[discs[k].states[s]][0] for s, k, move, _ in model.STATES
                                  if move == name and k != nana}, {"EscapeAir"})
            starts = sorted({start for state, kind, move, start in model.STATES
                             if move == name and (state, kind) not in self.JOINS})
            for state, kind, move, start in model.STATES:
                if move == name and (state, kind) in self.JOINS:
                    action = fighters[kind].states[state]
                    self.assertIn(start + fighters[kind].length(action), starts)
                    script = fighters[kind].windows(action)
                    self.assertFalse(script["hit"] | script["grab"] | script["touch"] | script["inv"])
            # Every way through the move, like on the ground and in the air, has to match.
            for kind in {kind for _, kind, move, _ in model.STATES if move == name}:
                parts = [[state for state, k, move, at in model.STATES if (k, move, at) == (kind, name, start)]
                         for start in starts]
                for way in range(max(map(len, parts))):
                    hits, invulnerable, end = set(), set(), 0
                    for start, states in zip(starts, parts):
                        state = states[min(way, len(states) - 1)]
                        if (state, kind) in model.TIMERS and kind in self.TRAVEL:
                            count = fighters[kind].attribute(self.TRAVEL[kind], disc.f.f32)
                            self.assertEqual(model.TIMERS[state, kind], (count, 2))
                            self.assertEqual(start, end)
                            script = fighters[kind].windows(fighters[kind].states[state])
                            hits |= {start + n for n in script["hit"] if n < count}
                            end = start + int(count)
                            continue
                        if (state, kind) in model.TIMERS and kind in self.ZIPS:
                            count = fighters[kind].attribute(self.ZIPS[kind])
                            self.assertEqual(model.TIMERS[state, kind], (count, 1))
                            self.assertEqual(start, end)
                            hits |= set(range(start, start + count)) if start - 1 in hits else set()
                            end = start + count
                            continue
                        if (state, kind) in model.TIMERS:
                            count = fighters[kind].attribute(self.COUNTS[kind])
                            self.assertEqual(model.TIMERS[state, kind][0], count)
                            self.assertEqual(start, end)  # Straight after the state before it.
                            invulnerable |= set(range(start, start + count))
                            if kind in self.ITEMS:
                                hits |= {start + n for n in fighters[kind].item_hits(self.ITEMS[kind])}
                            end = start + count
                            continue
                        first = int((state, kind) in self.ADVANCED)
                        self.assertEqual(start, end - first)
                        action = fighters[kind].states[state]
                        script = fighters[kind].windows(action)
                        flight, launches = self.FLIGHTS.get(kind, (None, ()))
                        if state == flight or state in launches:
                            launch = fighters[kind].windows(fighters[kind].states[launches[0] if state == flight else state])
                            action = fighters[kind].states[flight]
                            script, off = fighters[kind].windows(action), min(launch["hit"])
                            self.assertFalse(script["hit"])
                            self.assertNotIn(0x40, self.commands(fighters[kind], action, disc.f))  # No hitboxes off.
                            self.assertIn((off, 0, 1), launch["flags"])
                            script["hit"] = set(range(off, fighters[kind].length(action)))
                        if (state, kind) in self.DETECTS:
                            on, off = (next(at for at, *flag in script["flags"] if flag == [0, value]) for value in (1, 0))
                            self.assertTrue(set(range(on, off)) <= script["touch"])
                            script["touch"] = set(range(on, off))
                        hits |= {start + n for key in ("hit", "grab", "touch") for n in script[key] if n >= first}
                        if (state, kind) in self.EXPLOSIONS:
                            normal, smash = (fighters[kind].item_hits(self.EXPLOSIONS[state, kind], n) for n in (0, 1))
                            self.assertEqual(normal, smash)
                            hits |= {start + n for n in normal}
                        invulnerable |= {start + n for n in script["inv"] if n >= first}
                        if (state, kind) in self.ARMOR:
                            self.assertEqual(fighters[kind].attribute(self.ARMOR[state, kind], disc.f.f32), 120.0)
                            invulnerable |= set(range(start, start + fighters[kind].length(action)))
                        for at, flag, value in script["flags"]:
                            if kind in self.ILLUSIONS and (flag, value) == (2, 1):
                                item = self.ILLUSIONS[kind]
                                life = int(fighters[kind].item_life(item)) - 1
                                hits |= {start + at + n for n in fighters[kind].item_hits(item, frames=life)}
                        end = start + fighters[kind].length(action)
                        if (state, kind) in self.FLAG_ENDS:
                            end = start + next(at for at, *flag in script["flags"]
                                               if tuple(flag) == self.FLAG_ENDS[state, kind])
                    if windows == [(0, 1, model.HIT)] and not frames:
                        if kind == model.KINDS["FTKIND_JIGGLYPUFF"]:
                            self.assertEqual(fighters[kind].attribute(0xCC, disc.f.f32), 2.0)
                        self.assertEqual((bool(hits), invulnerable), ((state, kind) in self.ROLLS, set()), (name, state))
                        continue
                    if not frames:  # No set end: just nothing in its scripts.
                        self.assertEqual((windows, hits, invulnerable), ([], set(), set()), name)
                        continue
                    with self.subTest(move=name, kind=kind, way=way):
                        self.assertEqual((frames, windows), (end, model.windows_of(hits, invulnerable)))


if __name__ == "__main__":
    unittest.main()
