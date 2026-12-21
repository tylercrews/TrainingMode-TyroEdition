"""Execute the production Slalom event's Free Practice and Run-Crouch-Dash-Turn OSDs."""
import importlib.util
from pathlib import Path
import struct
import subprocess
import unittest
import test_settings as fixtures
from test_lowlaser import load_probe
from test_techchase import plco_common

ROOT = Path(__file__).resolve().parents[1]
COUNTDOWN, COUNTUP = 2, 3  # MATCH_TIMER_COUNTDOWN, MATCH_TIMER_COUNTUP
ONE_MINUTE = 3600  # Frames in a timed run.
FLAG, FLAG_WRITES, TIMER, SECONDS, MS, ROW_DISABLED, RETRIES, RETRY_END, SAVES, ENDED, STORED, PLAYED, \
    GOLD, WHITE, FREE_PRACTICE_IS_ACTION, RESET_IS_ACTION, OSDS, OSD_WRITES, OSDS_IS_TOGGLE, OSDS_VAL, \
    OSDS_VAL_PREV, CROUCH, DASHBACK, CROUCH_COLOR, DASHBACK_COLOR, CROUCH_HIDDEN, DASHBACK_HIDDEN, \
    CROUCH_X, DASHBACK_X, OSD_Y, OSD_SCALE = range(31)
ROWS = ('Retry', 'Enable Free Practice', 'Run-Crouch-Dash-Turn OSDs', 'Reset Event Settings', 'Exit')
RETRY, FREE_PRACTICE, OSDS_ROW, RESET, EXIT = range(5)
# The OSDs' result colors, osd_style.c's OSD_TimingColorFor: the earliest, then each frame later.
CYAN, GREEN, YELLOW, RED = 0x00FFFFFF, 0x8DFF6EFF, 0xFFF000FF, 0xFFA2BAFF
WHITE_RGBA = 0xFFFFFFFF
WAIT, TURN, DASH, RUN, RUNBRAKE, SQUAT, SQUATWAIT = 14, 18, 20, 21, 23, 39, 40  # ASID_*
# FighterData: state_id, then TM's state_frame, state_prev[6] and state_prev_frames[6].
STATE_ID, TM_FRAME, TM_PREV, TM_PREV_FRAMES = 0x10, 0x23F8, 0x23FC, 0x2408
# Start.dol's functions (GTME01.map): Squat's, SquatWait's, Dash's, Run's and RunBrake's IASAs,
# Dash_CheckInput (ftCo_Dash_CheckInput, "Interrupt_TurnOrDash") and the two states it enters, the
# smash turn (ftCo_Turn_Enter_Smash, "AS_018_Turn") and the dash (ftCo_Dash_Enter, "AS_020_Dash"),
# the crouch and brake checks (ftCo_800D5FB0 and ftCo_RunBrake_CheckInput), RunBrake's other two,
# the jump (fn_800CAF78) and the turn (fn_800C9CEC), and where TM counts a state's frames.
SQUAT_IASA, SQUATWAIT_IASA, DASH_IASA = (0x800D60B8, 0x184), (0x800D6474, 0x110), (0x800CA230, 0x30C)
RUN_IASA, RUNBRAKE_IASA = (0x800CA830, 0x12C), (0x800CADB0, 0x68)
DASH_CHECK_INPUT, SMASH_TURN, DASH_ENTER, TM_COUNT_HOOK = 0x800CA094, 0x800C9C74, 0x800CA120, 0x8006AB78
SQUAT_CHECK, RUNBRAKE_CHECK, JUMP_CHECK, TURNRUN_CHECK = 0x800D5FB0, 0x800CABC4, 0x800CAF78, 0x800C9CEC


class NativeFighter:
    """A fighter's frames in the game's order, from the decomp and Start.dol. Fighter_procAnim
    advances the animation (ftAnim_8006EBA4) and runs the Anim callback, then TM counts the frame
    (IncFrameCounts.asm, at 0x8006AB78); Fighter_procInput then runs the IASA. ActionStateChange
    shifts TM's history and starts the new state's count at 0 (ShiftStates.asm), and its own
    animation at frame 0. A press is a fresh smash input that frame."""
    SQUAT_LENGTH = 8  # Every character's Squat animation.
    NO_DASHBACK = 4.0  # PlCo 0x44: a smash dash at or before this frame can't dash back.
    REDASH = 20.0  # PlCo 0x4C: after this, a forward smash dashes again.
    DASH_LENGTH = 31  # The longest dash animation; the shortest is 18.
    RUNBRAKE_LENGTH = 30  # Every character's max_run_brake_frames, if its animation lasts.

    def __init__(self):
        self.state, self.count, self.anim, self.smash = WAIT, 0, 0, 0
        self.prev = [(0, 0)] * 6

    def enter(self, state, smash=0):
        self.prev = [(self.state, self.count)] + self.prev[:5]
        self.state, self.count, self.anim, self.smash = state, 0, 0, smash

    def animate(self):
        self.anim += 1
        if self.state == SQUAT and self.anim >= self.SQUAT_LENGTH:
            self.enter(SQUATWAIT)  # ftCo_Squat_Anim: SquatWait, with no advance of its own.
        elif self.state == DASH and self.anim >= self.DASH_LENGTH or \
                self.state == RUNBRAKE and self.anim >= self.RUNBRAKE_LENGTH:
            self.enter(WAIT)  # ftCo_Dash_Anim and ftCo_RunBrake_Anim: ft_8008A2BC.
        self.count += 1

    def iasa(self, press):
        if self.state == WAIT:  # Interrupt_Squat, or a dash out of Wait.
            if press == 'crouch': self.enter(SQUAT)
            elif press == 'dash': self.enter(DASH, smash=1)
        elif self.state == SQUATWAIT:  # ftCo_Dash_CheckInput: back is a smash turn.
            if press == 'dash': self.enter(DASH, smash=1)
            elif press == 'back': self.enter(TURN)
        elif self.state == RUN:  # ftCo_RunBrake_CheckInput: down takes the stick's x under 0.625.
            if press in ('crouch', 'brake'): self.enter(RUNBRAKE)
        elif self.state == RUNBRAKE:  # Interrupt_Squat; it has no dash.
            if press == 'crouch': self.enter(SQUAT)
        elif self.state == DASH:  # It has no crouch, so down does nothing until it ends.
            if self.smash and self.anim <= self.NO_DASHBACK: return  # Grabs, smashes and rolls only.
            if press == 'back': self.enter(TURN)
            elif press == 'run': self.enter(RUN)
            elif press == 'dash' and self.anim > self.REDASH: self.enter(DASH, smash=1)
        elif self.state == TURN and self.count == 1 and press == 'back':
            self.enter(DASH)  # The smash turn turns, and the held stick dashes (ftCo_Turn_IASA).
        # Squat checks no dash (ftCo_Squat_IASA), so a press there does nothing.


_dol = []


def dol_word(address):
    """A word of Start.dol's code where the game loads it."""
    if not _dol: _dol.append((ROOT / 'build/Start.dol').read_bytes())
    dol = _dol[0]
    offsets, addresses, sizes = (struct.unpack_from('>18I', dol, at) for at in (0, 0x48, 0x90))
    for offset, start, size in zip(offsets, addresses, sizes):
        if size and start <= address < start + size:
            return struct.unpack_from('>I', dol, offset + address - start)[0]
    raise AssertionError(f'{address:x} is not in Start.dol')


def calls(function, end=None):
    """Every bl target in a Start.dol function, or in its code before `end`."""
    start, size = function
    targets = []
    for at in range(start, end or start + size, 4):
        word = dol_word(at)
        if word >> 26 == 18 and word & 3 == 1:
            offset = word & 0x03FFFFFC
            targets.append((at + offset - (0x04000000 if offset & 0x02000000 else 0)) & 0xFFFFFFFF)
    return targets


def find(function, word):
    """Where an instruction is in a Start.dol function."""
    start, size = function
    return next(at for at in range(start, start + size, 4) if dol_word(at) == word)


def build():
    subprocess.run([
        'C:/devkitPro/devkitPPC/bin/powerpc-eabi-gcc.exe', '-O2', '-w',
        '-ffreestanding', '-fno-builtin', '-msdata=none', '-mcpu=750', '-nostdlib',
        '-Wl,-Ttext=0x101000,-e,TestSlalomLoaded,--unresolved-symbols=ignore-all',
        'tests/slalom_probe.c', '-o', 'build/slalom-probe.elf'
    ], cwd=ROOT, check=True)


class SlalomFreePracticeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): build()

    def start(self, free_practice=0, best=0, osds=0):
        self.m = fixtures.Machine()
        load_probe(self.m, 'slalom-probe.elf', 'TestSlalomLoaded')
        self.m.call('TestSlalomInit', free_practice | osds << 1, best)

    def info(self, *keys):
        signed = lambda value: value - (1 << 32) if value >> 31 else value  # -1 is "never called".
        return tuple(signed(self.m.call('TestSlalomInfo', key)) for key in keys)
    def row(self, name): return self.m.call('TestSlalomRow', name)
    def select(self, name): self.m.call('TestSlalomSelect', self.row(name))
    def think(self, frames=1, seconds=60): self.m.call('TestSlalomThink', frames, seconds)
    def string(self, address):
        return bytes(self.m.cpu.mem_read(address, 32)).split(b'\0', 1)[0].decode()
    def label(self): return self.string(self.m.call('TestSlalomLabel'))
    def restart(self):
        """What a retry does: the event starts again from the saved settings."""
        self.m.call('TestSlalomInit', self.info(FLAG)[0] | self.info(OSDS)[0] << 1, 0)

    def test_menu_rows_are_retry_free_practice_osds_reset_and_exit(self):
        self.start()
        self.assertEqual(self.row(5), len(ROWS))
        self.assertEqual([self.string(self.m.call('TestSlalomName', self.row(i))) for i in range(len(ROWS))],
                         list(ROWS))
        self.assertEqual(self.info(FREE_PRACTICE_IS_ACTION, RESET_IS_ACTION), (1, 1))

    def test_a_timed_run_keeps_the_countdown_and_ends_at_one_minute(self):
        self.start(best=3)
        self.think(1, 60)
        self.assertEqual(self.info(TIMER, SECONDS, ROW_DISABLED), (COUNTDOWN, 60, 0))
        self.assertEqual((self.label(), self.info(WHITE)), ('Best: %d', (1,)))
        self.m.call('TestSlalomPoles', 5)
        self.think(ONE_MINUTE - 1, 1)
        self.assertEqual(self.info(ENDED, STORED), (0, -1))
        self.think(ONE_MINUTE, 0)
        self.assertEqual(self.info(ENDED, STORED), (1, 5))  # A new best is saved.
        self.assertNotEqual(self.info(PLAYED), (-1,))
        self.assertEqual(self.info(FLAG_WRITES), (0,))  # A timed run never touches the setting.

    def test_a_timed_run_with_no_best_shows_no_label(self):
        self.start()
        self.think()
        self.assertEqual(self.label(), '')

    def test_free_practice_counts_up_from_zero_with_no_time_limit(self):
        self.start(free_practice=1, best=3)
        self.assertEqual(self.info(TIMER, ROW_DISABLED), (COUNTUP, 1))
        self.think(1, 60)  # The challenge's countdown was loaded with the match.
        self.assertEqual(self.info(SECONDS, MS), (0, 0))
        self.think(2, 5)  # Zeroed once: the clock then counts up on its own.
        self.assertEqual(self.info(SECONDS), (5,))
        self.assertEqual((self.label(), self.info(GOLD)), ('Free Practice', (1,)))
        self.m.call('TestSlalomPoles', 30)
        for frames in (ONE_MINUTE, ONE_MINUTE * 10):
            self.think(frames, frames // 60)
        self.assertEqual(self.info(ENDED, STORED, PLAYED), (0, -1, -1))  # No end and no score.
        self.assertEqual(self.info(FLAG_WRITES), (0,))

    def test_enabling_free_practice_saves_it_and_restarts_into_it(self):
        self.start()
        self.select(FREE_PRACTICE)
        self.assertEqual(self.info(FLAG, FLAG_WRITES, SAVES, RETRIES, RETRY_END), (1, 1, 1, 1, 1))
        self.assertEqual(self.info(TIMER), (COUNTDOWN,))  # The restart does the switch.
        self.restart()
        self.assertEqual(self.info(TIMER, ROW_DISABLED), (COUNTUP, 1))
        self.restart()  # Every retry after keeps it.
        self.assertEqual(self.info(TIMER, ROW_DISABLED), (COUNTUP, 1))

    def test_reset_event_settings_goes_back_to_timed_runs(self):
        self.start(free_practice=1)
        self.select(RESET)
        self.assertEqual(self.info(FLAG, SAVES, RETRIES, RETRY_END), (0, 1, 1, 1))
        self.restart()
        self.assertEqual(self.info(TIMER, ROW_DISABLED), (COUNTDOWN, 0))
        self.think(1, 60)
        self.assertEqual(self.info(SECONDS), (60,))

    def test_retry_and_exit_save_first(self):
        self.start()
        self.select(RETRY)
        self.assertEqual(self.info(SAVES, RETRIES, RETRY_END), (1, 1, 1))
        self.start()
        self.select(EXIT)
        self.assertEqual(self.info(SAVES, RETRIES, RETRY_END), (1, 1, 0))
        self.assertEqual(self.info(FLAG_WRITES), (0,))



class RunCrouchDashTurnTests(unittest.TestCase):
    """Crouch Frames and Dashback Frames, from the fighter's state history, stepped the way the
    game steps it. The think runs either after the IASA or between the animation pass and the
    IASA (its priority is the IASA's, 3), and the results are the same."""

    @classmethod
    def setUpClass(cls): build()

    def setUp(self):
        self.m = fixtures.Machine()
        load_probe(self.m, 'slalom-probe.elf', 'TestSlalomLoaded')
        self.m.call('TestSlalomInit', 2, 0)  # The OSDs On.
        self.ft = self.m.call('TestSlalomFighter')
        self.m.cpu.mem_write(self.m.symbols['common'] + 0x44, struct.pack('>f', NativeFighter.NO_DASHBACK))
        self.fighter = NativeFighter()

    def info(self, *keys):
        signed = lambda value: value - (1 << 32) if value >> 31 else value
        return tuple(signed(self.m.call('TestSlalomInfo', key)) for key in keys)

    def think(self):
        f, mem = self.fighter, self.m.cpu
        mem.mem_write(self.ft + STATE_ID, struct.pack('>I', f.state))
        mem.mem_write(self.ft + TM_FRAME, struct.pack('>h', f.count))
        mem.mem_write(self.ft + TM_PREV, struct.pack('>6H', *(s for s, _ in f.prev)))
        mem.mem_write(self.ft + TM_PREV_FRAMES, struct.pack('>6H', *(n for _, n in f.prev)))
        self.m.call('TestSlalomThink', 1, 60)

    def frame(self, policy=lambda f: None, before_iasa=False):
        """A frame, with the press the policy picks for the IASA, after the animation pass."""
        self.fighter.animate()
        if before_iasa: self.think()
        self.fighter.iasa(policy(self.fighter))
        if not before_iasa: self.think()

    def play(self, policy, frames, before_iasa=False):
        for _ in range(frames):
            self.frame(policy, before_iasa)

    def results(self):
        crouch, crouch_color, dashback, dashback_color = self.info(CROUCH, CROUCH_COLOR, DASHBACK, DASHBACK_COLOR)
        return crouch, crouch_color & 0xFFFFFFFF, dashback, dashback_color & 0xFFFFFFFF

    @staticmethod
    def crouch_dash_turn(crouch_late=0, dash_late=0, then='back'):
        """Crouch, dash forward crouch_late frames after the first frame it could, then press
        `then` dash_late frames after the first frame a dashback could happen."""
        def policy(f):
            if f.state == WAIT: return 'crouch'
            if f.state == SQUATWAIT and f.count > crouch_late: return 'dash'
            if f.state == DASH and f.smash and f.anim > f.NO_DASHBACK + dash_late: return then
            if f.state == TURN: return 'back'
        return policy

    def test_mashing_gets_the_earliest_crouch_dash_and_dashback_8_and_5_frames_cyan(self):
        # A press every frame: Squat ignores the dash and the dash's first 4 frames the dashback.
        for before_iasa in (False, True):
            with self.subTest(before_iasa=before_iasa):
                self.setUp()
                def mash(f):
                    if f.state == WAIT: return 'crouch'
                    return {SQUAT: 'dash', SQUATWAIT: 'dash', DASH: 'back', TURN: 'back'}.get(f.state)
                self.play(mash, 30, before_iasa)
                self.assertEqual(self.results(), (8, CYAN, 5, CYAN))

    def test_each_frame_later_is_green_then_yellow_then_red(self):
        colors = (CYAN, GREEN, YELLOW, RED, RED)
        for before_iasa in (False, True):
            for late in range(5):
                with self.subTest(before_iasa=before_iasa, late=late):
                    self.setUp()
                    self.play(self.crouch_dash_turn(late, late), 40, before_iasa)
                    self.assertEqual(self.results(), (8 + late, colors[late], 5 + late, colors[late]))

    def test_the_dashback_clears_when_the_next_crouch_dash_starts_and_shows_after_its_turn(self):
        self.play(self.crouch_dash_turn(1, 2), 40)
        self.assertEqual(self.results(), (9, GREEN, 7, YELLOW))
        self.fighter.enter(WAIT)
        policy = self.crouch_dash_turn(0, 0)
        while self.fighter.state != DASH: self.frame(policy)
        self.assertEqual(self.results(), (8, CYAN, -1, WHITE_RGBA))  # Only the new crouch so far.
        self.play(policy, 10)
        self.assertEqual(self.results(), (8, CYAN, 5, CYAN))

    def test_running_on_or_dashing_forward_again_shows_no_dashback(self):
        # Neither ends the dash in a dash back, so neither registers or fails.
        for then in ('run', 'dash'):
            with self.subTest(then=then):
                self.setUp()
                self.play(self.crouch_dash_turn(0, 20, then), 60)
                self.assertEqual(self.fighter.state, RUN if then == 'run' else DASH)
                self.assertEqual(self.results(), (8, CYAN, -1, WHITE_RGBA))
                self.play(lambda f: 'back' if f.state in (DASH, TURN) else None, 5)  # Later dashbacks don't count.
                self.assertEqual(self.info(DASHBACK), (-1,))

    def test_a_dash_not_out_of_a_crouch_shows_nothing(self):
        self.play(lambda f: {WAIT: 'dash', DASH: 'back', TURN: 'back'}.get(f.state), 20)
        self.assertEqual(self.results(), (-1, WHITE_RGBA, -1, WHITE_RGBA))

    def test_a_dash_back_out_of_a_crouch_is_a_smash_turn_and_shows_neither(self):
        policy = lambda f: 'crouch' if f.state == WAIT else 'back'
        while self.fighter.state != DASH: self.frame(policy)
        self.assertEqual([state for state, _ in self.fighter.prev[:2]], [TURN, SQUATWAIT])
        self.play(policy, 20)  # Dash dancing on from it.
        self.assertEqual(self.results(), (-1, WHITE_RGBA, -1, WHITE_RGBA))

    def start_running(self, frames=20):
        """A full run, out of a dash."""
        self.play(lambda f: {WAIT: 'dash', DASH: 'run'}.get(f.state), frames)
        self.assertEqual(self.fighter.state, RUN)

    def test_a_crouch_out_of_a_run_counts_from_its_runbrake_9_frames_at_the_earliest(self):
        # RunBrake's first frame crouches, Squat ignores the dash, and SquatWait's first dashes.
        for before_iasa in (False, True):
            with self.subTest(before_iasa=before_iasa):
                self.setUp()
                self.start_running()
                mash = lambda f: {RUN: 'crouch', RUNBRAKE: 'crouch', SQUAT: 'dash', SQUATWAIT: 'dash',
                                  DASH: 'back', TURN: 'back'}.get(f.state)
                while self.fighter.state != DASH: self.frame(mash, before_iasa)
                self.assertEqual(self.fighter.prev[:3], [(SQUATWAIT, 1), (SQUAT, 7), (RUNBRAKE, 1)])
                self.play(mash, 10, before_iasa)
                self.assertEqual(self.results(), (9, CYAN, 5, CYAN))

    def test_a_slow_brake_or_a_late_dash_out_of_a_run_is_later(self):
        # A stick that takes frames to get down brakes before it crouches, and those frames count.
        colors = (CYAN, GREEN, YELLOW, RED, RED)
        for late in range(5):
            for brake in (True, False):
                with self.subTest(late=late, brake=brake):
                    self.setUp()
                    self.start_running()
                    def policy(f):
                        if f.state == RUN: return 'brake' if brake else 'crouch'
                        if f.state == RUNBRAKE: return 'crouch' if not brake or f.count > late else 'brake'
                        if f.state == SQUATWAIT and (brake or f.count > late): return 'dash'
                    self.play(policy, 30)
                    self.assertEqual(self.results()[:2], (9 + late, colors[late]))

    def test_down_in_a_dash_crouches_only_once_the_dash_ends(self):
        # A dash has no crouch check, so the crouch starts in the Wait it ends in, from Squat.
        def policy(f):
            if f.state == WAIT: return 'dash' if not f.prev[0][0] else 'crouch'
            if f.state == DASH: return 'crouch' if f.smash else None
            if f.state == SQUATWAIT: return 'dash'
        self.play(policy, NativeFighter.DASH_LENGTH + 12)
        self.assertEqual([state for state, _ in self.fighter.prev[:4]], [SQUATWAIT, SQUAT, WAIT, DASH])
        self.assertEqual(self.results()[:2], (8, CYAN))

    def test_a_brake_that_ends_standing_is_not_a_crouch(self):
        # The stick never got down far enough to crouch: RunBrake ends in Wait, which dashes.
        self.start_running()
        self.play(lambda f: {RUN: 'brake', WAIT: 'dash'}.get(f.state), NativeFighter.RUNBRAKE_LENGTH + 4)
        self.assertEqual([state for state, _ in self.fighter.prev[:2]], [WAIT, RUNBRAKE])
        self.assertEqual(self.results()[:2], (-1, WHITE_RGBA))

    def test_the_dashback_comes_from_plcos_no_dashback_frame(self):
        self.m.cpu.mem_write(self.m.symbols['common'] + 0x44, struct.pack('>f', 6.0))
        self.fighter.NO_DASHBACK = 6.0
        self.play(self.crouch_dash_turn(0, 1), 40)
        self.assertEqual(self.results(), (8, CYAN, 8, GREEN))

    def test_a_restore_is_not_a_transition(self):
        policy = self.crouch_dash_turn(0, 0)
        while self.fighter.state != DASH: self.frame(policy)
        self.m.call('TestSlalomRestore')
        self.fighter.enter(TURN)  # A savestate restored mid-turn.
        self.think()
        self.assertEqual(self.info(DASHBACK), (-1,))

    def test_osds_are_hidden_when_off_or_paused(self):
        self.play(self.crouch_dash_turn(), 40)
        self.assertEqual(self.info(CROUCH_HIDDEN, DASHBACK_HIDDEN), (0, 0))
        self.m.call('TestSlalomPause', 1)
        self.m.call('TestSlalomThink', 1, 60)
        self.assertEqual(self.info(CROUCH_HIDDEN, DASHBACK_HIDDEN), (1, 1))
        self.m.call('TestSlalomPause', 0)
        self.m.call('TestSlalomChange', self.m.call('TestSlalomRow', OSDS_ROW), 0)
        self.m.call('TestSlalomThink', 1, 60)
        self.assertEqual(self.info(CROUCH_HIDDEN, DASHBACK_HIDDEN, OSDS, OSD_WRITES), (1, 1, 0, 1))
        self.assertEqual(self.results(), (8, CYAN, 5, CYAN))  # Kept for when they're back On.

    def test_the_osds_sit_in_low_lasers_middle_spots_a_little_farther_apart(self):
        # Low Laser's pair is at 255 and 385, 100 down at .45 scale.
        self.assertEqual(self.info(CROUCH_X, DASHBACK_X, OSD_Y, OSD_SCALE), (235, 405, 100, 45))

    def test_the_colors_are_the_osd_timing_colors(self):
        body = (ROOT / 'src/osd_style.c').read_text(encoding='utf-8').split('uint32_t OSD_TimingColorFor', 1)[1]
        body = body.split('\n}', 1)[0]
        for color in (CYAN, GREEN, YELLOW, RED):
            self.assertIn(f'0x{color:08X}', body)


class RunCrouchDashTurnSettingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): build()

    def start(self, saved):
        self.m = fixtures.Machine()
        load_probe(self.m, 'slalom-probe.elf', 'TestSlalomLoaded')
        self.m.call('TestSlalomInit', saved, 0)

    def info(self, *keys): return tuple(self.m.call('TestSlalomInfo', key) for key in keys)

    def test_it_defaults_off_loads_the_saved_choice_and_saves_a_change(self):
        self.start(0)
        self.assertEqual(self.info(OSDS_IS_TOGGLE, OSDS_VAL, OSDS_VAL_PREV, CROUCH_HIDDEN), (1, 0, 0, 1))
        self.m.call('TestSlalomThink', 1, 60)
        self.assertEqual(self.info(CROUCH_HIDDEN, DASHBACK_HIDDEN), (1, 1))
        self.m.call('TestSlalomChange', self.m.call('TestSlalomRow', OSDS_ROW), 1)
        self.assertEqual(self.info(OSDS, OSD_WRITES, FLAG_WRITES), (1, 1, 0))
        self.start(2)
        self.assertEqual(self.info(OSDS_VAL, OSDS_VAL_PREV), (1, 1))
        self.m.call('TestSlalomThink', 1, 60)
        self.assertEqual(self.info(CROUCH_HIDDEN, DASHBACK_HIDDEN, CROUCH, DASHBACK), (0, 0, 0xFFFFFFFF, 0xFFFFFFFF))

    def test_reset_event_settings_turns_it_off_too(self):
        self.start(3)  # Free Practice and the OSDs.
        self.m.call('TestSlalomSelect', self.m.call('TestSlalomRow', RESET))
        self.assertEqual(self.info(FLAG, OSDS, RETRIES), (0, 0, 1))


class NativeTimingTests(unittest.TestCase):
    """What the OSDs' earliest frames rest on, read from melee.iso and Start.dol."""

    def test_every_characters_squat_is_eight_frames(self):
        spec = importlib.util.spec_from_file_location('airdodge_ledge_lines', ROOT / 'scripts/airdodge_ledge_lines.py')
        iso_data = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(iso_data)
        with (ROOT / 'melee.iso').open('rb') as iso:
            for kind, name, file in iso_data.CHARACTERS:
                body, roots = iso_data.archive(iso_data.read_file(iso, file + '.dat'))
                ft = next(at for n, at in roots.items() if n.startswith('ftData'))
                action = iso_data.u32(body, ft + 0x0C) + 30 * 0x18  # Common action 30, Squat.
                self.assertIn(b'_Squat_figatree', body[iso_data.u32(body, action):].split(b'\0', 1)[0])
                start, size = iso_data.u32(body, action + 4), iso_data.u32(body, action + 8)
                anim, anim_roots = iso_data.archive(iso_data.read_file(iso, file + 'AJ.dat')[start:start + size])
                tree = next(at for n, at in anim_roots.items() if n.endswith('_Squat_figatree'))
                with self.subTest(name=name):
                    self.assertEqual(struct.unpack_from('>f', anim, tree + 8)[0], NativeFighter.SQUAT_LENGTH)

    def test_plcos_dash_windows(self):
        common = plco_common()
        f = lambda at: struct.unpack_from('>f', common, at)[0]
        self.assertEqual((f(0x3C), struct.unpack_from('>i', common, 0x40)[0]), (0.800000011920929, 2))  # A smash: 0.8 in 2f.
        self.assertEqual((f(0x44), f(0x4C)), (NativeFighter.NO_DASHBACK, NativeFighter.REDASH))

    def test_only_squatwait_can_dash_out_of_a_crouch(self):
        # Squat's IASA neither checks for a dash nor enters one or a smash turn itself.
        self.assertFalse({DASH_CHECK_INPUT, SMASH_TURN, DASH_ENTER} & set(calls(SQUAT_IASA)))
        self.assertIn(DASH_CHECK_INPUT, calls(SQUATWAIT_IASA))
        self.assertEqual(calls((DASH_CHECK_INPUT, 0x8C)), [SMASH_TURN, DASH_ENTER])

    def test_down_out_of_a_run_brakes_then_crouches_and_neither_can_dash(self):
        # Run's IASA brakes but doesn't crouch; RunBrake's only jumps, turns back or crouches; a
        # dash's IASA has no crouch, and none of them enter a dash out of the crouch.
        run, brake, dash = set(calls(RUN_IASA)), calls(RUNBRAKE_IASA), set(calls(DASH_IASA))
        self.assertIn(RUNBRAKE_CHECK, run)
        self.assertFalse({SQUAT_CHECK, DASH_CHECK_INPUT, DASH_ENTER} & run)
        self.assertEqual(brake, [JUMP_CHECK, TURNRUN_CHECK, SQUAT_CHECK])
        self.assertNotIn(SQUAT_CHECK, dash)

    def test_plcos_brake_and_crouch_thresholds(self):
        common = plco_common()
        f = lambda at: struct.unpack_from('>f', common, at)[0]
        self.assertEqual((f(0x58), f(0x90)), (0.625, 0.6875))  # RunBrake's |x| and Squat's -y.

    def test_a_smash_dash_checks_no_dashback_through_plcos_0x44(self):
        # ftCo_Dash_IASA: lwz r0,0x2344(r3) (the smash flag), then lfs f1,0x894(r31) (the frame)
        # against lfs f0,0x44(r3). That branch, up to where the frame is checked against 0x4C,
        # can't smash turn or dash; Dash_CheckInput, inlined, comes after it.
        words = [dol_word(DASH_IASA[0] + 4 * i) for i in range(16)]
        for word in (0x80032344, 0xC03F0894, 0xC0030044):
            self.assertIn(word, words)
        gate_end = find(DASH_IASA, 0xC003004C)  # lfs f0,0x4C(r3)
        self.assertFalse({SMASH_TURN, DASH_ENTER} & set(calls(DASH_IASA, gate_end)))
        self.assertIn(SMASH_TURN, calls(DASH_IASA))

    def test_tm_counts_a_frame_after_the_anim_callback_and_before_the_iasa(self):
        self.assertEqual(dol_word(TM_COUNT_HOOK - 0x18), 0x819F21A0)  # lwz r12,0x21A0(r31): the Anim callback,
        self.assertEqual(dol_word(TM_COUNT_HOOK - 4), 0x4E800021)  # blrl, just before the hook.
        asm = ROOT / 'ASM/training-mode/Onscreen Display/Additional Playerblock Variables/StatesAndTimers/IncFrameCounts.asm'
        self.assertIn('# To be inserted at 8006ab78', asm.read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
