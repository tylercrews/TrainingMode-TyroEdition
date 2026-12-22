"""Execute the production Slalom event's Free Practice and its OSDs."""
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
    GOLD, WHITE, FREE_PRACTICE_IS_ACTION, RESET_IS_ACTION, OSDS, OSD_WRITES, OSDS_IS_STRING, OSDS_VAL, \
    OSDS_VAL_PREV, CROUCH_FORMAT, DASHBACK_FORMAT, CROUCH_COLOR, DASHBACK_COLOR, CROUCH_HIDDEN, DASHBACK_HIDDEN, \
    CROUCH_X, DASHBACK_X, OSD_Y, OSD_SCALE, _, _, WHY_FORMAT, DASHBACK_LABEL, \
    RCDT_FLAG, CROUCH_DASHBACK_FLAG, OSDS_VALUES, OBSERVING, OBSERVER_SETS = range(40)
# SquatWait Yellow>Green: its saved flag, the flag's writes, set_squat_cue's calls, what TM's cue
# reads (1 the row, 0 nothing), the row's val and val_prev, and whether it's a toggle.
SQUAT_CUE_FLAG, SQUAT_CUE_WRITES, SQUAT_CUE_SETS, SQUAT_CUE_LENT, SQUAT_CUE_VAL, SQUAT_CUE_VAL_PREV, \
    SQUAT_CUE_IS_TOGGLE = range(40, 47)
TO_FORMAT, TO_COLOR, FROM_COLOR = range(50, 53)  # The states' lines (the Dashback one's text is WHY_FORMAT).
ROWS = ('Retry', 'Enable Free Practice', 'OSDs', 'SquatWait Yellow>Green', 'Reset Event Settings', 'Exit')
RETRY, FREE_PRACTICE, OSDS_ROW, SQUAT_CUE_ROW, RESET, EXIT = range(6)
OSDS_OFF, OSDS_RCDT, OSDS_DASHBACK = range(3)  # The OSDs row's values.
# The OSDs' result colors, osd_style.c's OSD_TimingColorFor: the earliest, then each frame later.
CYAN, GREEN, YELLOW, RED = 0x00FFFFFF, 0x8DFF6EFF, 0xFFF000FF, 0xFFA2BAFF
WHITE_RGBA = 0xFFFFFFFF
WAIT, WALK, WALKFAST, TURN, TURNRUN, DASH, RUN, RUNBRAKE, SQUAT, SQUATWAIT, SQUATRV = 14, 15, 17, 18, 19, 20, 21, 23, 39, 40, 41  # ASID_*
# FighterData: facing_direction, state_id, the stick as procInput read it and the frames since
# it crossed 0.25 (timer_lstick_tilt_x), and TM's state_frame.
FACING, STATE_ID, STICK_X, STICK_Y, STICK_TIMER, TM_FRAME = 0x2C, 0x10, 0x620, 0x624, 0x670, 0x23F8
# PlCo (ftCommonData): where the x timer starts (0x08), a smash's reach and window (0x3C, 0x40),
# the turn back out of a run or its brake (0x38), the brake's |x| (0x58), the crouch's y (0x90)
# the stand's (0x94), a walk's x (0x24) and a slow turn's (0x34).
def plco_floats(*at): return tuple(struct.unpack_from('>f', plco_common(), a)[0] for a in at)
TILT, SMASH, WINDOW, TURNRUN_X, BRAKE, SQUAT_Y, STAND_Y = 0.25, 0.8, 2, -0.375, 0.625, 0.6875, 0.625
WALK_X, TURN_X = plco_floats(0x24, 0x34)
# Start.dol's functions (GTME01.map): Squat's, SquatWait's, Dash's, Run's and RunBrake's IASAs,
# Dash_CheckInput (ftCo_Dash_CheckInput, "Interrupt_TurnOrDash") and the two states it enters, the
# smash turn (ftCo_Turn_Enter_Smash, "AS_018_Turn") and the dash (ftCo_Dash_Enter, "AS_020_Dash"),
# the crouch and brake checks (ftCo_800D5FB0 and ftCo_RunBrake_CheckInput), RunBrake's other two,
# the jump (fn_800CAF78) and the turn (fn_800C9CEC), and where TM counts a state's frames.
SQUAT_IASA, SQUATWAIT_IASA, DASH_IASA = (0x800D60B8, 0x184), (0x800D6474, 0x110), (0x800CA230, 0x30C)
RUN_IASA, RUNBRAKE_IASA = (0x800CA830, 0x12C), (0x800CADB0, 0x68)
SQUATRV_IASA, WALK_IASA = (0x800D6694, 0xF0), (0x800C9614, 0x154)
DASH_CHECK_INPUT, SMASH_TURN, DASH_ENTER, TM_COUNT_HOOK = 0x800CA094, 0x800C9C74, 0x800CA120, 0x8006AB78
SQUAT_CHECK, RUNBRAKE_CHECK, JUMP_CHECK, TURNRUN_CHECK = 0x800D5FB0, 0x800CABC4, 0x800CAF78, 0x800C9CEC
# Fighter_procInput's IASA call (PlayerThink_Interrupt): TM's phase 0 hook replaces the callback's
# load, and its phase 1 hook follows the blrl.
IASA_LOAD, IASA_CALL = 0x8006B7F4, 0x8006B808
DOWN, NEUTRAL = (0.0, -1.0), (0.0, 0.0)


class NativeFighter:
    """A fighter's frames in the game's order, from the decomp and Start.dol, with TM's timing
    observer called where the game calls it. Fighter_procAnim advances the animation and runs the
    Anim callback, then TM counts the frame (IncFrameCounts.asm, 0x8006AB78). Fighter_procInput
    reads the stick, whose x timer starts at 0 when it crosses 0.25 and counts while it stays past
    that on the same side, then runs the observer's phase 0 and the IASA. ActionStateChange runs
    phase 2 with the state being left and its count, then starts the new one at 0 (ShiftStates.asm).
    An animation ends when its frame reaches its length, and ftCo_Squat_Enter runs Squat's first
    frame (ftAnim_8006EBA4), as ftCo_Dash_Enter does the dash's, so Squat's 8 end on its 7th count
    and it keeps 6, as Dolphin logged (SquatWait 1 < Squat 6 < RunBrake 1). Here an animation
    starts at 0 and ends a frame sooner, the same. Sticks are absolute: x right of the stage."""
    SQUAT_LENGTH = 8  # Every character's Squat animation.
    NO_DASHBACK = 4.0  # PlCo 0x44: a smash dash at or before this frame (anim + 1 here) can't dash back.
    REDASH = 20.0  # PlCo 0x4C: after this, a forward smash dashes again.
    DASH_LENGTH = 31  # The longest dash animation; the shortest is 18.
    RUNBRAKE_LENGTH = 30  # Every character's max_run_brake_frames, if its animation lasts.
    RUN_FROM_DASH = 12  # Where a dash may run on (its cmd_vars[0]); it varies by character.
    LENGTHS = {DASH: DASH_LENGTH, RUNBRAKE: RUNBRAKE_LENGTH, TURN: 11, SQUATRV: 10, TURNRUN: 30}

    TURN_FRAMES = 5  # standing_turn_frames, which varies: a slow turn turns on the next count.
    UCF = False  # UCF's dashback: a fast slow turn is a smash turn on its 1st count.

    def __init__(self, observe=lambda fighter, phase, next: None):
        self.state, self.count, self.anim, self.smash = WAIT, 0, 0, 0
        self.facing, self.x, self.y, self.timer = 1.0, 0.0, 0.0, 254
        self.prev = []  # The states left, newest first, with their counts.
        self.observe = observe

    def enter(self, state, smash=0):
        self.observe(self, 2, state)
        self.prev = [(self.state, self.count)] + self.prev[:5]
        self.state, self.count, self.anim, self.smash = state, 0, 0, smash
        self.just_turned, self.turned, self.dashes = False, False, bool(smash)  # A Turn's.
        if state == DASH: self.timer = 254

    def ends(self, length): return self.anim + 1 >= length

    def animate(self):
        self.anim += 1
        if self.state == SQUAT and self.ends(self.SQUAT_LENGTH):
            self.enter(SQUATWAIT)  # ftCo_Squat_Anim: SquatWait, with no advance of its own.
        elif self.state in self.LENGTHS and self.ends(self.LENGTHS[self.state]):
            self.enter(WAIT)  # ft_8008A2BC.
        if self.state == TURN and self.anim == (1 if self.smash else self.TURN_FRAMES + 1):
            self.facing = -self.facing  # A smash turn turns on its first frame (ftCo_Turn_Anim).
            self.just_turned = self.turned = True
        self.count += 1

    def read(self, stick):
        """procInput reads the stick and its x timer."""
        x, y = stick
        if abs(x) >= TILT:
            same = abs(self.x) >= TILT and (x > 0) == (self.x > 0)
            self.timer = min(self.timer + 1, 254) if same else 0
        else:
            self.timer = 254
        self.x, self.y = x, y

    def forward(self): return self.x * self.facing
    def smash_input(self): return abs(self.x) >= SMASH and self.timer < WINDOW

    def crouch_frame(self):
        """The crouch's frames so far, as the OSD counts them, from its RunBrake or Squat."""
        chain = (RUNBRAKE, SQUAT, SQUATWAIT)
        if self.state not in chain: return 0
        frames = self.count
        for state, n in self.prev:
            if state not in chain: break
            frames += n
        return frames

    def iasa(self):
        s, forward = self.state, self.forward()
        if s in (WAIT, WALK, WALKFAST):  # Dash_CheckInput, then Interrupt_Squat.
            if self.smash_input(): self.enter(DASH, 1) if forward > 0 else self.enter(TURN, 1)
            elif self.y < -SQUAT_Y: self.enter(SQUAT)
            elif s == WAIT and forward <= TURN_X: self.enter(TURN)
            elif s == WAIT and forward >= WALK_X: self.enter(WALK)
            elif s != WAIT and forward < WALK_X: self.enter(WAIT)
            elif s == WALK and self.count >= 8: self.enter(WALKFAST)  # Faster: another state.
        elif s == SQUATRV:  # Stands up: no dash or turn, but it walks.
            if forward >= WALK_X: self.enter(WALK)
        elif s == RUN:  # TurnRun, then RunBrake.
            if forward <= TURNRUN_X: self.enter(TURNRUN)
            elif abs(self.x) < BRAKE: self.enter(RUNBRAKE)
        elif s == RUNBRAKE:  # A turn back (its cmd_vars[0] taken as set), then a crouch. No dash.
            if forward <= TURNRUN_X: self.enter(TURNRUN)
            elif self.y < -SQUAT_Y: self.enter(SQUAT)
        elif s == SQUATWAIT:  # Dash_CheckInput: forward dashes, back smash turns. Then SquatRv.
            if self.smash_input(): self.enter(DASH, 1) if forward > 0 else self.enter(TURN, 1)
            elif self.y > -STAND_Y: self.enter(SQUATRV)
        elif s == DASH:
            # The game's dash frame is anim + 1: ftCo_Dash_Enter runs its first frame.
            if self.smash and self.anim + 1 <= self.NO_DASHBACK: return  # Grabs, smashes and rolls only.
            if self.smash_input() and forward < 0: self.enter(TURN, 1)
            elif self.smash_input() and self.anim + 1 > self.REDASH: self.enter(DASH, 1)
            elif self.anim >= self.RUN_FROM_DASH and forward >= BRAKE: self.enter(RUN)
        elif s == TURN:  # The dash on the frame it turns, the stick back (ftCo_Turn_IASA).
            after = forward if self.turned else -forward
            if self.UCF and not self.smash and self.count == 1 and after >= SMASH and self.timer < WINDOW:
                self.facing, self.just_turned, self.turned, self.dashes = -self.facing, True, True, True
            if after >= SMASH and self.timer < WINDOW: self.dashes = True
            if self.just_turned and self.dashes and after >= SMASH: self.enter(DASH)
            self.just_turned = False
        # Squat checks no dash or turn (ftCo_Squat_IASA), so a smash input there is dropped.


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
        flag, rcdt, crouch_dashback, squat_cue = self.info(FLAG, RCDT_FLAG, CROUCH_DASHBACK_FLAG, SQUAT_CUE_FLAG)
        self.m.call('TestSlalomInit', flag | rcdt << 1 | crouch_dashback << 2 | squat_cue << 3, 0)

    def test_menu_rows_are_retry_free_practice_osds_squatwait_cue_reset_and_exit(self):
        self.start()
        self.assertEqual(self.row(6), len(ROWS))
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

    def test_the_score_is_in_eggs_ercises_bottom_left_spot(self):
        self.start()
        self.assertEqual(self.info(*range(53, 58)), (50, 408, 50, 423, 0))
        eggs = (ROOT / 'src/eggs.c').read_text(encoding='utf-8')
        self.assertIn('[TM_EGGS_COUNTER_BOTTOM_LEFT] = {50, 408, 0},', eggs)
        self.assertIn('#define COUNTER_LABEL_Y 15\n', eggs)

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


FORWARD = lambda f: (f.facing, 0.0)
BACK = lambda f: (-f.facing, 0.0)
# After a smash turn the fighter faces the other way: the stick still back is forward now.
STILL_BACK = FORWARD


class CrouchOSDTests(unittest.TestCase):
    """Both OSD sets, driven through TM's timing observer by a fighter stepped the way the game
    steps it, then shown by the think."""

    @classmethod
    def setUpClass(cls): build()

    def setUp(self, osds=OSDS_RCDT):
        self.m = fixtures.Machine()
        load_probe(self.m, 'slalom-probe.elf', 'TestSlalomLoaded')
        self.m.call('TestSlalomInit', {OSDS_RCDT: 2, OSDS_DASHBACK: 4}.get(osds, 0), 0)
        self.ft = self.m.call('TestSlalomFighter')
        common = self.m.symbols['common']
        for at, value in ((0x08, TILT), (0x3C, SMASH), (0x44, NativeFighter.NO_DASHBACK), (0x94, STAND_Y)):
            self.m.cpu.mem_write(common + at, struct.pack('>f', value))
        self.m.cpu.mem_write(common + 0x40, struct.pack('>i', WINDOW))
        self.fighter = NativeFighter(self.observe)
        self.m.call('TestSlalomThink', 1, 60)

    def dashback(self): self.setUp(OSDS_DASHBACK)

    def observe(self, f, phase, next):
        mem = self.m.cpu
        mem.mem_write(self.ft + FACING, struct.pack('>f', f.facing))
        mem.mem_write(self.ft + STATE_ID, struct.pack('>I', f.state))
        mem.mem_write(self.ft + STICK_X, struct.pack('>2f', f.x, f.y))
        mem.mem_write(self.ft + STICK_TIMER, bytes([f.timer]))
        mem.mem_write(self.ft + TM_FRAME, struct.pack('>h', f.count))
        self.m.call('TestSlalomTiming', phase, next)

    def info(self, *keys):
        signed = lambda value: value - (1 << 32) if value >> 31 else value
        return tuple(signed(self.m.call('TestSlalomInfo', key)) for key in keys)

    def string(self, address):
        return bytes(self.m.cpu.mem_read(address, 32)).split(b'\0', 1)[0].decode()

    def frame(self, policy):
        """A frame: the animation pass, then the stick the policy holds, phase 0 and the IASA."""
        f = self.fighter
        f.animate()
        f.read(policy(f))
        self.observe(f, 0, 0)
        f.iasa()
        self.m.call('TestSlalomThink', 1, 60)

    def play(self, policy, frames):
        for _ in range(frames): self.frame(policy)

    def until(self, policy, state, limit=90):
        for _ in range(limit):
            self.frame(policy)
            if self.fighter.state == state: return
        self.fail(f'never reached state {state}')

    def shown(self, osd):
        """What an OSD's value line shows, and its color."""
        line, color = self.info(*((CROUCH_FORMAT, CROUCH_COLOR), (DASHBACK_FORMAT, DASHBACK_COLOR))[osd])
        return self.string(line), color & 0xFFFFFFFF

    def results(self): return self.shown(0) + self.shown(1)
    def to(self): return self.string(self.info(TO_FORMAT)[0])
    def lines(self, osd):
        return [self.string(self.m.call('TestSlalomLine', osd, row)) for row in range(3)]
    def why(self): return self.string(self.info(WHY_FORMAT)[0])
    def label(self): return self.string(self.info(DASHBACK_LABEL)[0])

    def start_running(self):
        """A dash, held into a run."""
        self.until(FORWARD, RUN)
        self.play(FORWARD, 10)

    @staticmethod
    def crouch(then, on_frame):
        """Down, then `then` held from the crouch's frame `on_frame`, as the OSD counts them."""
        return lambda f: then(f) if f.state in (SQUAT, SQUATWAIT) and f.crouch_frame() >= on_frame else DOWN

    # Run-Crouch-Dash-Turnaround

    def test_mashing_gets_the_earliest_crouch_dash_and_dashback_7_and_4_frames_cyan(self):
        # From standing: forward from Squat's last frame (its smash carries a frame), back from
        # the dash's 3rd count (the same).
        def mash(f):
            if f.state == DASH and f.smash: return BACK(f) if f.anim >= 3 else FORWARD(f)
            if f.state == TURN: return STILL_BACK(f)
            return self.crouch(FORWARD, 6)(f)
        self.until(mash, TURN)
        self.assertEqual(self.results(), ('7cw -> 1f', CYAN, '4f', CYAN))
        self.assertEqual((self.to(), self.why()), ('To Dash', 'From Dash'))

    def test_a_dashback_the_dash_cant_take_yet_waits_for_its_4th_count(self):
        # Back on the dash's 2nd count is dropped; held there, it's no smash by the 4th.
        seen = set()
        def policy(f):
            seen.add(f.state)
            if f.state == DASH and f.smash: return BACK(f) if f.anim >= 2 else FORWARD(f)
            return self.crouch(FORWARD, 6)(f)
        for _ in range(45): self.frame(policy)
        self.assertIn(DASH, seen)
        self.assertNotIn(TURN, seen)
        self.assertEqual(self.shown(1), ('-', WHITE_RGBA))

    def test_out_of_a_run_it_counts_from_the_brake_8_frames_at_the_earliest(self):
        self.start_running()
        self.until(self.crouch(FORWARD, 7), DASH)
        self.assertEqual(self.fighter.prev[:4], [(SQUATWAIT, 1), (SQUAT, 6), (RUNBRAKE, 1), (RUN, 11)])
        self.assertEqual(self.shown(0), ('8cw -> 1f', CYAN))

    def test_each_frame_later_is_green_then_yellow_then_red(self):
        # 1f per color, unlike the dashbacks.
        colors = (CYAN, GREEN, YELLOW, RED, RED)
        for late in range(5):
            with self.subTest(late=late):
                self.setUp()
                self.until(self.crouch(FORWARD, 7 + late), DASH)
                self.assertEqual(self.shown(0), (f'7cw -> {1 + late}f', colors[late]))

    def test_a_slow_brake_makes_crouchwait_later(self):
        # The stick takes frames to get down: RunBrake, not yet a crouch, until it does. Only the
        # frames you could act on are timed, so it moves the cw number and not the color.
        for late in range(4):
            with self.subTest(late=late):
                self.setUp()
                self.start_running()
                slow = lambda f: (0.3, -0.5) if f.state == RUN or f.state == RUNBRAKE and f.count <= late else \
                    FORWARD(f) if f.state == SQUATWAIT else DOWN
                self.until(slow, DASH)
                self.assertEqual(self.fighter.prev[2], (RUNBRAKE, late + 1))
                self.assertEqual(self.shown(0), (f'{8 + late}cw -> 1f', CYAN))

    def test_a_dash_flicked_during_the_crouch_down_is_early(self):
        # Squat drops it, the stick held forward is no smash by SquatWait, and you stand up.
        for frame in (1, 3, 5):
            with self.subTest(frame=frame):
                self.setUp()
                self.until(self.crouch(FORWARD, frame), SQUATRV)
                self.assertEqual(self.results(), (f'Early Release {frame}f', RED, '-', WHITE_RGBA))
                self.assertEqual(self.to(), '')
                self.frame(FORWARD)
                self.assertEqual((self.fighter.state, self.to()), (WALK, 'To Walk'))
                self.assertEqual(self.shown(0), (f'Early Release {frame}f', RED))

    def test_early_out_of_a_run_counts_the_brake(self):
        self.start_running()
        self.until(self.crouch(FORWARD, 4), SQUATRV)
        self.assertEqual(self.shown(0), ('Early Release 4f', RED))

    def test_letting_go_of_down_during_the_crouch_down_is_early_too(self):
        # No dash input: the stick just went back to the middle before SquatWait, which stands up.
        for frame in range(1, 7):
            with self.subTest(frame=frame):
                self.setUp()
                self.until(self.crouch(lambda f: NEUTRAL, frame), SQUATRV)
                self.assertEqual(self.fighter.prev[0], (SQUATWAIT, 1))
                self.assertEqual(self.shown(0), (f'Early Release {frame}f', RED))
                self.play(FORWARD, 2)  # Walks, then dashes: it stays Early Release.
                self.assertEqual((self.shown(0), self.to()), ((f'Early Release {frame}f', RED), 'To Walk'))
        self.play(FORWARD, 3)
        self.frame(BACK)
        self.assertEqual((self.shown(0)[0], self.why()), ('Early Release 6f', 'From Dash'))  # Dashback Frames still counts.
        self.until(lambda f: NEUTRAL, WAIT)
        self.until(self.crouch(FORWARD, 7), DASH)  # The next crouch replaces it.
        self.assertEqual((self.shown(0), self.to()), (('7cw -> 1f', CYAN), 'To Dash'))

    def test_letting_go_on_crouchwaits_first_frame_isnt_early(self):
        self.until(self.crouch(lambda f: NEUTRAL, 7), SQUATRV)
        self.assertEqual(self.shown(0), ('-', WHITE_RGBA))
        self.frame(FORWARD)
        self.assertEqual(self.shown(0), ('7cw -> 2f', GREEN))

    def test_only_crouching_when_crouchwait_comes_counts_as_waiting(self):
        def held(let_go, then, state, stick=lambda f: NEUTRAL):
            self.setUp()
            self.until(lambda f: stick(f) if f.crouch_frame() in let_go else then(f) if f.state == SQUATWAIT else DOWN, state)
        # Let go and back down in time, or a dash pressed right on crouchwait's first frame.
        for stick in (lambda f: NEUTRAL, FORWARD):
            held((2, 3), lambda f: NEUTRAL, SQUATRV, stick)
            self.frame(FORWARD)
            self.assertEqual(self.shown(0), ('7cw -> 2f', GREEN))
        held((3, 4, 5, 6), FORWARD, DASH)
        self.assertEqual(self.shown(0), ('7cw -> 1f', CYAN))
        # Let go twice: the time that stood you up.
        held((2, 5, 6), lambda f: NEUTRAL, SQUATRV)
        self.assertEqual(self.shown(0), ('Early Release 5f', RED))

    def test_a_flick_while_braking_then_a_held_crouch_isnt_early(self):
        self.start_running()
        self.until(lambda f: (0.0, -0.5), RUNBRAKE)
        self.frame(FORWARD)
        self.assertEqual(self.fighter.state, RUNBRAKE)
        self.until(lambda f: FORWARD(f) if f.state == SQUATWAIT else DOWN, DASH)
        self.assertEqual(self.shown(0), ('9cw -> 1f', CYAN))

    def test_a_flick_on_the_crouch_downs_last_frame_isnt_early(self):
        # Its smash window carries it into SquatWait's first frame, which dashes.
        self.until(self.crouch(FORWARD, 6), DASH)
        self.assertEqual(self.shown(0), ('7cw -> 1f', CYAN))

    def test_dashing_after_an_early_flick_shows_the_dash(self):
        policy = lambda f: FORWARD(f) if f.state in (SQUAT, SQUATWAIT) and f.count == 2 else DOWN
        self.until(policy, DASH)
        self.assertEqual(self.shown(0), ('7cw -> 2f', GREEN))

    def test_the_dashback_clears_when_the_next_crouch_dash_starts_and_shows_after_its_turn(self):
        def policy(f):
            if f.state == DASH and f.smash: return FORWARD(f) if f.anim < 6 else BACK(f)
            return self.crouch(FORWARD, 8)(f)
        self.until(policy, TURN)
        self.assertEqual(self.results(), ('7cw -> 2f', GREEN, '6f', GREEN))
        self.until(lambda f: NEUTRAL, WAIT)
        self.until(policy, DASH)
        self.assertEqual(self.results(), ('7cw -> 2f', GREEN, '-', WHITE_RGBA))  # Only the new crouch so far.

    def test_running_on_or_dashing_forward_again_shows_no_dashback(self):
        for then in (RUN, DASH):
            with self.subTest(then=then):
                self.setUp()
                self.until(self.crouch(FORWARD, 7), DASH)
                if then == RUN: self.until(FORWARD, RUN)
                else:  # Let go, then smash forward again past PlCo's 0x4C.
                    self.play(lambda f: NEUTRAL, 21)
                    self.until(FORWARD, DASH)
                self.assertEqual(self.fighter.prev[0][0], DASH)
                self.assertEqual(self.results(), ('7cw -> 1f', CYAN, '-', WHITE_RGBA))

    def test_a_dash_not_out_of_a_crouch_shows_nothing(self):
        self.until(FORWARD, DASH)
        self.until(lambda f: BACK(f) if f.anim >= 6 else NEUTRAL, TURN)
        self.assertEqual(self.results(), ('-', WHITE_RGBA, '-', WHITE_RGBA))

    def test_a_dash_straight_back_out_of_the_crouch_is_0f_from_crouch(self):
        self.until(lambda f: STILL_BACK(f) if f.state == TURN else self.crouch(BACK, 7)(f), DASH)
        self.assertEqual([state for state, _ in self.fighter.prev[:2]], [TURN, SQUATWAIT])
        self.assertEqual(self.results(), ('7cw -> 1f', CYAN, '0f', CYAN))
        self.assertEqual((self.to(), self.why()), ('To Dashback', 'From Crouch'))

    def stand_up(self):
        """Out of a run, down, then let go on SquatWait's first frame: standing up on the 8th."""
        self.start_running()
        self.until(lambda f: NEUTRAL if f.state == SQUATWAIT else DOWN, SQUATRV)
        self.assertEqual(self.fighter.prev[:3], [(SQUATWAIT, 1), (SQUAT, 6), (RUNBRAKE, 1)])

    def test_walking_out_counts_to_the_walk_and_the_dashback_from_the_crouchs_end(self):
        for walk, dashback, color in ((1, '2f', CYAN), (3, '4f', CYAN), (4, '5f', GREEN), (5, '6f', GREEN),
                                      (6, '7f', YELLOW), (8, '9f', YELLOW), (9, '10f', RED),
                                      (12, '13f', RED)):  # The last walks fast by then, another state.
            with self.subTest(walk=walk):
                self.setUp()
                self.stand_up()
                self.assertEqual(self.results(), ('-', WHITE_RGBA, '-', WHITE_RGBA))  # Standing isn't moving yet.
                half = lambda f: (0.5 * f.facing, 0.0)
                self.frame(half)
                self.assertEqual(self.fighter.state, WALK)
                self.assertEqual(self.results(), ('8cw -> 2f', GREEN, '-', WHITE_RGBA))
                self.play(half, walk - 1)
                self.frame(BACK)
                self.assertEqual(self.fighter.state, TURN)
                self.assertEqual(self.results(), ('8cw -> 2f', GREEN, dashback, color))
                self.assertEqual((self.to(), self.why()), ('To Walk', 'From Walk'))
                self.until(STILL_BACK, DASH)
                self.assertEqual(self.shown(1), (dashback, color))

    def test_a_hard_press_after_standing_up_walks_a_frame_then_dashes(self):
        # SquatRv can't dash, but the walk still can on the smash's second frame.
        self.stand_up()
        self.play(FORWARD, 2)
        self.assertEqual((self.fighter.state, self.fighter.prev[:2]), (DASH, [(WALK, 1), (SQUATRV, 1)]))
        self.assertEqual(self.shown(0), ('8cw -> 2f', GREEN))
        self.play(FORWARD, 3)
        self.frame(BACK)
        self.assertEqual(self.fighter.state, TURN)
        self.assertEqual((self.shown(1), self.why()), (('6f', GREEN), 'From Dash'))
        self.assertEqual(self.to(), 'To Walk')  # What the crouch went to, not the dash after.

    def test_standing_counts_in_the_crouch_until_you_move(self):
        self.stand_up()
        self.play(lambda f: NEUTRAL, 3)
        self.frame(FORWARD)
        self.assertEqual((self.fighter.state, self.shown(0)), (WALK, ('8cw -> 5f', RED)))

    def test_standing_all_the_way_up_then_dashing_forward_and_back(self):
        self.stand_up()
        self.until(lambda f: NEUTRAL, WAIT)
        up = self.fighter.prev[0][1] + 1  # Wait starts in the animation pass, so it counts that frame.
        self.frame(FORWARD)
        self.assertEqual((self.fighter.state, self.shown(0)), (DASH, (f'8cw -> {up + 2}f', RED)))
        self.play(lambda f: NEUTRAL, 4)
        self.frame(BACK)
        self.assertEqual((self.shown(1), self.why()), ((f'{up + 1 + 5}f', RED), 'From Dash'))
        self.assertEqual(self.to(), 'To Dash')

    def test_dashing_back_out_of_standing(self):
        self.stand_up()
        self.until(lambda f: NEUTRAL, WAIT)
        up = self.fighter.prev[0][1] + 1  # Wait starts in the animation pass, so it counts that frame.
        self.frame(BACK)
        self.assertEqual(self.fighter.state, TURN)
        self.assertEqual(self.results(), (f'8cw -> {up + 2}f', RED, f'{up + 1}f', RED))
        self.assertEqual((self.to(), self.why()), ('To Dashback', 'From Standing'))

    def slow_turn(self):
        self.stand_up()
        self.play(lambda f: (0.5 * f.facing, 0.0), 2)
        self.until(lambda f: NEUTRAL, WAIT)
        self.frame(lambda f: (-0.5 * f.facing, 0.0))
        self.assertEqual((self.fighter.state, self.fighter.smash), (TURN, 0))
        self.assertEqual(self.shown(1), ('-', WHITE_RGBA))  # Not a dash yet.
        return sum(n for _, n in self.fighter.prev[:3])  # SquatRv, Walk and Wait.

    def test_a_slow_turn_shows_when_it_dashes(self):
        before = self.slow_turn()
        back = -self.fighter.facing
        self.play(lambda f: (0.5 * back, 0.0), 2)
        self.play(lambda f: NEUTRAL, 1)
        self.until(lambda f: (back, 0.0), DASH)
        self.assertEqual(self.fighter.prev[0], (TURN, NativeFighter.TURN_FRAMES + 1))
        self.assertEqual((self.shown(1)[0], self.why()), (f'{before + 6}f', 'From Slow Turn'))

    def test_a_turn_ucf_makes_a_smash_turn_is_out_of_the_state_before_it(self):
        self.fighter.UCF = True
        before = self.slow_turn()
        back = -self.fighter.facing
        self.frame(lambda f: (back, 0.0))
        self.assertEqual((self.fighter.state, self.fighter.prev[0]), (DASH, (TURN, 1)))
        self.assertEqual((self.shown(1)[0], self.why()), (f'{before}f', 'From Standing'))

    def test_dashing_after_a_slow_turn_ends_is_a_dashback(self):
        self.slow_turn()
        self.until(lambda f: NEUTRAL, WAIT)
        self.assertEqual(self.shown(1), ('-', WHITE_RGBA))
        self.frame(FORWARD)  # The way it faces now.
        self.assertEqual((self.fighter.state, self.why()), (DASH, 'From Standing'))

    def test_only_the_first_dashback_counts(self):
        self.stand_up()
        self.play(FORWARD, 1)
        self.until(lambda f: STILL_BACK(f) if f.state == TURN else BACK(f), DASH)
        self.play(FORWARD, 4)
        self.until(BACK, TURN)
        self.assertEqual((self.results(), self.why()), (('8cw -> 2f', GREEN, '2f', CYAN), 'From Walk'))

    def test_the_next_crouch_never_leaves_an_old_count_up(self):
        def cyan():
            self.setUp()
            self.start_running()
            self.until(self.crouch(FORWARD, 7), DASH)
            self.assertEqual(self.shown(0), ('8cw -> 1f', CYAN))
            self.until(FORWARD, RUN)
            self.play(FORWARD, 5)
        cyan()  # Standing up and walking.
        self.until(lambda f: NEUTRAL if f.state == SQUATWAIT else DOWN, SQUATRV)
        self.assertEqual(self.shown(0), ('-', WHITE_RGBA))
        self.frame(FORWARD)
        self.assertEqual(self.shown(0), ('8cw -> 2f', GREEN))
        cyan()  # A brake that turned the run.
        self.until(lambda f: (0.3, -0.5), RUNBRAKE)
        self.until(BACK, TURNRUN)
        self.assertEqual(self.results(), ('-', WHITE_RGBA, '-', WHITE_RGBA))

    def test_down_in_a_dash_crouches_only_once_the_dash_ends(self):
        # A dash has no crouch check, so the crouch starts in the Wait it ends in, from Squat.
        self.until(FORWARD, DASH)
        self.until(lambda f: DOWN, SQUAT)
        self.assertEqual(self.fighter.prev[:2], [(WAIT, 1), (DASH, NativeFighter.DASH_LENGTH - 2)])
        self.until(self.crouch(FORWARD, 7), DASH)
        self.assertEqual(self.shown(0), ('7cw -> 1f', CYAN))

    def test_a_brake_that_ends_standing_is_not_a_crouch(self):
        self.start_running()
        self.until(lambda f: (0.1, -0.5), WAIT)
        self.play(lambda f: NEUTRAL, 1)
        self.until(FORWARD, DASH)
        self.assertEqual(self.results(), ('-', WHITE_RGBA, '-', WHITE_RGBA))

    def test_the_dashback_comes_from_plcos_no_dashback_frame(self):
        self.m.cpu.mem_write(self.m.symbols['common'] + 0x44, struct.pack('>f', 6.0))
        self.fighter.NO_DASHBACK = 6.0
        def policy(f):
            if f.state == DASH and f.smash: return FORWARD(f) if f.anim < 7 else BACK(f)
            return self.crouch(FORWARD, 7)(f)
        self.until(policy, TURN)
        self.assertEqual(self.shown(1), ('7f', GREEN))

    # Crouch Dashback

    def test_a_crouch_dashback_at_the_earliest_is_7f_cyan_and_success(self):
        self.dashback()
        self.until(self.crouch(BACK, 7), TURN)
        self.assertEqual(self.results(), ('7cw -> 1f', CYAN, '-', WHITE_RGBA))  # Waiting for the turn's dash.
        self.until(STILL_BACK, DASH)
        self.assertEqual(self.fighter.prev[0], (TURN, 1))
        self.assertEqual(self.results(), ('7cw -> 1f', CYAN, 'Success', GREEN))
        self.assertEqual((self.why(), self.label()), ('', 'Dashback'))

    def test_a_back_flick_on_the_crouch_downs_last_frame_carries(self):
        self.dashback()
        self.until(self.crouch(BACK, 6), TURN)
        self.until(STILL_BACK, DASH)
        self.assertEqual(self.results(), ('7cw -> 1f', CYAN, 'Success', GREEN))

    def test_out_of_a_run_the_earliest_is_8f(self):
        self.dashback()
        self.start_running()
        self.until(self.crouch(BACK, 8), TURN)
        self.until(STILL_BACK, DASH)
        self.assertEqual(self.results(), ('8cw -> 1f', CYAN, 'Success', GREEN))

    def test_later_dashbacks_are_more_forgiving_2_green_3_yellow_then_red(self):
        colors = (CYAN, GREEN, GREEN, YELLOW, YELLOW, YELLOW, RED, RED)
        for late in range(8):
            with self.subTest(late=late):
                self.dashback()
                self.until(self.crouch(BACK, 7 + late), TURN)
                self.until(STILL_BACK, DASH)
                self.assertEqual(self.results(), (f'7cw -> {1 + late}f', colors[late], 'Success', GREEN))

    def test_a_back_flick_during_the_crouch_down_fails_too_early(self):
        for frame in (1, 4):
            with self.subTest(frame=frame):
                self.dashback()
                self.until(self.crouch(BACK, frame), SQUATRV)
                self.assertEqual(self.results(), (f'Early Release {frame}f', RED, 'Fail', RED))
                self.assertEqual(self.why(), 'Too Early')

    def test_letting_go_early_on_the_way_back_fails_too_early_but_just_standing_up_shows_nothing(self):
        for stick, shown, why in ((lambda f: (-0.6 * f.facing, 0.0), ('Early Release 4f', RED, 'Fail', RED), 'Too Early'),
                                  (lambda f: NEUTRAL, ('-', WHITE_RGBA, '-', WHITE_RGBA), '')):
            self.dashback()
            self.until(self.crouch(stick, 4), SQUATRV)
            self.assertEqual((self.results(), self.why()), (shown, why))

    def test_a_back_input_while_braking_turns_the_run_and_fails_too_early(self):
        self.dashback()
        self.start_running()
        policy = lambda f: (0.3, -0.5) if f.state == RUN or f.state == RUNBRAKE and f.count < 2 else BACK(f)
        self.until(policy, TURNRUN)
        self.assertEqual(self.results(), ('Early Release 2f', RED, 'Fail', RED))
        self.assertEqual(self.why(), 'Too Early')

    def test_rolling_the_stick_through_the_middle_stands_up_first(self):
        # Out of the crouch's zone before it reached a smash's 0.8: SquatRv.
        self.dashback()
        self.until(self.crouch(lambda f: (-0.6 * f.facing, -0.55), 9), SQUATRV)
        self.assertEqual(self.results(), ('7cw -> 3f', WHITE_RGBA, 'Fail', RED))
        self.assertEqual(self.why(), 'Stood Up First')

    def test_back_too_slowly_is_not_a_smash(self):
        # Past 0.25 two frames before it reached 0.8, still crouched; then all the way back, standing.
        self.dashback()
        path = {8: (-0.5, -0.8), 9: (-0.7, -0.7), 10: (-1.0, 0.0)}
        self.until(lambda f: path.get(f.crouch_frame(), DOWN) if f.state == SQUATWAIT else DOWN, SQUATRV)
        self.assertEqual(self.fighter.timer, 2)
        self.assertEqual(self.results(), ('7cw -> 4f', WHITE_RGBA, 'Fail', RED))
        self.assertEqual(self.why(), 'Not a Smash')

    def test_letting_go_of_back_after_the_turn_doesnt_dash(self):
        self.dashback()
        self.until(self.crouch(BACK, 7), TURN)
        self.until(lambda f: NEUTRAL, WAIT)
        self.assertEqual(self.results(), ('7cw -> 1f', CYAN, 'Fail', RED))
        self.assertEqual(self.why(), 'Let Go of Back')

    def test_just_standing_up_or_dashing_forward_shows_nothing(self):
        self.dashback()
        self.until(self.crouch(lambda f: NEUTRAL, 10), SQUATRV)
        self.until(lambda f: NEUTRAL, WAIT)
        self.until(self.crouch(FORWARD, 7), DASH)
        self.assertEqual(self.results(), ('-', WHITE_RGBA, '-', WHITE_RGBA))

    def test_a_failed_reason_clears_on_success(self):
        self.dashback()
        self.until(self.crouch(BACK, 2), SQUATRV)
        self.until(lambda f: NEUTRAL, WAIT)
        self.until(self.crouch(BACK, 7), TURN)
        self.until(STILL_BACK, DASH)
        self.assertEqual(self.results(), ('7cw -> 1f', CYAN, 'Success', GREEN))
        self.assertEqual(self.why(), '')

    # Both

    def test_a_restore_drops_whats_in_progress(self):
        self.until(self.crouch(FORWARD, 7), DASH)
        self.m.call('TestSlalomClear')
        self.until(lambda f: BACK(f) if f.anim >= 4 else NEUTRAL, TURN)
        self.assertEqual(self.results(), ('7cw -> 1f', CYAN, '-', WHITE_RGBA))

    def test_a_crouch_a_restore_cut_into_isnt_counted(self):
        for state, frame in ((RUNBRAKE, 1), (SQUAT, 3), (SQUATWAIT, 9)):
            with self.subTest(state=state):
                self.setUp()
                self.start_running()
                self.until(lambda f: DOWN, state)
                while self.fighter.crouch_frame() < frame: self.frame(lambda f: DOWN)
                self.m.call('TestSlalomClear')
                self.until(self.crouch(FORWARD, 10), DASH)
                self.assertEqual(self.results(), ('-', WHITE_RGBA, '-', WHITE_RGBA))
                self.until(lambda f: NEUTRAL, WAIT)  # The next one is.
                self.until(self.crouch(FORWARD, 7), DASH)
                self.assertEqual(self.shown(0), ('7cw -> 1f', CYAN))

    def test_only_the_player_is_followed(self):
        self.m.call('TestSlalomTiming', 2, SQUAT)  # The player, standing: a crouch starts.
        self.m.call('TestSlalomOtherTiming', 2, DASH)  # Someone else dashing out of SquatWait.
        self.m.call('TestSlalomThink', 1, 60)
        self.assertEqual(self.results(), ('-', WHITE_RGBA, '-', WHITE_RGBA))

    def test_switching_sets_clears_the_results_and_renames_the_right_osd(self):
        self.until(self.crouch(FORWARD, 7), DASH)
        self.assertEqual((self.shown(0), self.label()), (('7cw -> 1f', CYAN), 'Dashback Frames'))
        self.m.call('TestSlalomChange', self.m.call('TestSlalomRow', OSDS_ROW), OSDS_DASHBACK)
        self.m.call('TestSlalomThink', 1, 60)
        self.assertEqual(self.results(), ('-', WHITE_RGBA, '-', WHITE_RGBA))
        self.assertEqual(self.label(), 'Dashback')

    def test_off_follows_nothing_and_hides_them(self):
        self.until(self.crouch(FORWARD, 7), DASH)
        self.assertEqual(self.info(CROUCH_HIDDEN, DASHBACK_HIDDEN), (0, 0))
        self.m.call('TestSlalomPause', 1)
        self.m.call('TestSlalomThink', 1, 60)
        self.assertEqual(self.info(CROUCH_HIDDEN, DASHBACK_HIDDEN), (1, 1))
        self.m.call('TestSlalomPause', 0)
        self.m.call('TestSlalomChange', self.m.call('TestSlalomRow', OSDS_ROW), OSDS_OFF)
        self.until(lambda f: BACK(f) if f.anim >= 4 else NEUTRAL, TURN)  # Off: the dashback isn't seen.
        self.assertEqual(self.info(CROUCH_HIDDEN, DASHBACK_HIDDEN, RCDT_FLAG, CROUCH_DASHBACK_FLAG), (1, 1, 0, 0))
        self.assertEqual(self.results(), ('-', WHITE_RGBA, '-', WHITE_RGBA))

    def test_the_state_is_on_the_middle_line_and_the_count_on_the_third(self):
        self.play(lambda f: NEUTRAL, 1)
        self.assertEqual((self.lines(0), self.lines(1)), (['Crouch Frames', '', '-'], ['Dashback Frames', '', '-']))
        self.until(self.crouch(FORWARD, 7), DASH)
        self.play(FORWARD, 3)
        self.until(BACK, TURN)
        self.assertEqual(self.lines(0), ['Crouch Frames', 'To Dash', '7cw -> 1f'])
        self.assertEqual(self.lines(1), ['Dashback Frames', 'From Dash', '4f'])
        self.assertEqual(self.info(TO_COLOR, FROM_COLOR), self.info(TO_COLOR, TO_COLOR))
        self.assertEqual(self.info(TO_COLOR)[0] & 0xFFFFFFFF, WHITE_RGBA)

    def test_crouch_dashback_keeps_its_result_on_the_middle_line(self):
        self.until(self.crouch(FORWARD, 4), SQUATRV)
        self.assertEqual(self.lines(0), ['Crouch Frames', '', 'Early Release 4f'])
        self.m.call('TestSlalomChange', self.m.call('TestSlalomRow', OSDS_ROW), OSDS_DASHBACK)
        self.until(lambda f: NEUTRAL, WAIT)
        self.until(self.crouch(BACK, 3), SQUATRV)
        self.assertEqual(self.lines(0), ['Crouch Frames', 'Early Release 3f', ''])
        self.assertEqual(self.lines(1), ['Dashback', 'Fail', 'Too Early'])

    def test_the_osds_sit_in_low_lasers_middle_spots_a_little_farther_apart(self):
        # Low Laser's pair is at 255 and 385, 100 down at .45 scale.
        self.assertEqual(self.info(CROUCH_X, DASHBACK_X, OSD_Y, OSD_SCALE), (235, 405, 100, 45))

    def test_the_colors_are_the_osd_timing_colors(self):
        body = (ROOT / 'src/osd_style.c').read_text(encoding='utf-8').split('uint32_t OSD_TimingColorFor', 1)[1]
        body = body.split('\n}', 1)[0]
        for color in (CYAN, GREEN, YELLOW, RED):
            self.assertIn(f'0x{color:08X}', body)


class OSDSettingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): build()

    def start(self, saved):
        self.m = fixtures.Machine()
        load_probe(self.m, 'slalom-probe.elf', 'TestSlalomLoaded')
        self.m.call('TestSlalomInit', saved, 0)

    def info(self, *keys): return tuple(self.m.call('TestSlalomInfo', key) for key in keys)
    def change(self, value): self.m.call('TestSlalomChange', self.m.call('TestSlalomRow', OSDS_ROW), value)
    def string(self, address): return bytes(self.m.cpu.mem_read(address, 32)).split(b'\0', 1)[0].decode()

    def test_the_row_is_off_or_one_of_the_two_sets(self):
        self.start(0)
        self.assertEqual(self.info(OSDS_IS_STRING, OSDS_VALUES), (1, 3))
        self.assertEqual([self.string(self.m.call('TestSlalomValue', i)) for i in range(3)],
                         ['Off', 'Run-Crouch-Dash-Turnaround', 'Crouch Dashback'])

    def test_it_defaults_off_and_loads_either_saved_choice(self):
        self.start(0)
        self.assertEqual(self.info(OSDS_VAL, OSDS_VAL_PREV), (OSDS_OFF, OSDS_OFF))
        self.m.call('TestSlalomThink', 1, 60)
        self.assertEqual(self.info(CROUCH_HIDDEN, DASHBACK_HIDDEN), (1, 1))
        for saved, value in ((2, OSDS_RCDT), (4, OSDS_DASHBACK), (6, OSDS_RCDT)):  # Both: the first wins.
            with self.subTest(saved=saved):
                self.start(saved)
                self.assertEqual(self.info(OSDS_VAL, OSDS_VAL_PREV), (value, value))
                self.m.call('TestSlalomThink', 1, 60)
                self.assertEqual(self.info(CROUCH_HIDDEN, DASHBACK_HIDDEN), (0, 0))

    def test_a_change_saves_one_flag_on_and_the_other_off(self):
        self.start(0)
        for value, flags in ((OSDS_RCDT, (1, 0)), (OSDS_DASHBACK, (0, 1)), (OSDS_OFF, (0, 0))):
            self.change(value)
            self.assertEqual(self.info(RCDT_FLAG, CROUCH_DASHBACK_FLAG, OSDS, FLAG_WRITES), flags + (value, 0))
        self.assertEqual(self.info(OSD_WRITES), (6,))

    def test_reset_event_settings_turns_it_off_too(self):
        for saved in (3, 5):  # Free Practice and either set.
            with self.subTest(saved=saved):
                self.start(saved)
                self.m.call('TestSlalomSelect', self.m.call('TestSlalomRow', RESET))
                self.assertEqual(self.info(FLAG, RCDT_FLAG, CROUCH_DASHBACK_FLAG, RETRIES), (0, 0, 0, 1))

    def test_it_watches_through_tms_observer_and_lets_go_on_exit_and_retry(self):
        for row in (EXIT, RETRY):
            with self.subTest(row=row):
                self.start(2)
                self.assertEqual(self.info(OBSERVING, OBSERVER_SETS), (1, 1))
                self.m.call('TestSlalomSelect', self.m.call('TestSlalomRow', row))
                self.assertEqual(self.info(OBSERVING, OBSERVER_SETS), (0, 2))


class SquatCueSettingTests(unittest.TestCase):
    """SquatWait Yellow>Green: a saved toggle whose value TM's Actionable Yellow>Green reads."""
    @classmethod
    def setUpClass(cls): build()

    def start(self, saved):
        self.m = fixtures.Machine()
        load_probe(self.m, 'slalom-probe.elf', 'TestSlalomLoaded')
        self.m.call('TestSlalomInit', saved, 0)

    def info(self, *keys): return tuple(self.m.call('TestSlalomInfo', key) for key in keys)
    def row(self, name): return self.m.call('TestSlalomRow', name)

    def test_it_defaults_off_loads_the_saved_flag_and_lends_tm_the_row(self):
        self.start(0)
        self.assertEqual(self.info(SQUAT_CUE_IS_TOGGLE, SQUAT_CUE_VAL, SQUAT_CUE_VAL_PREV), (1, 0, 0))
        self.assertEqual(self.info(SQUAT_CUE_LENT, SQUAT_CUE_SETS), (1, 1))  # Off is lent too.
        self.start(8)
        self.assertEqual(self.info(SQUAT_CUE_VAL, SQUAT_CUE_VAL_PREV, SQUAT_CUE_LENT), (1, 1, 1))
        self.assertEqual(self.info(RCDT_FLAG, CROUCH_DASHBACK_FLAG, OSDS_VAL), (0, 0, OSDS_OFF))

    def test_a_change_saves_the_flag_alone(self):
        self.start(0)
        for value in (1, 0):
            self.m.call('TestSlalomChange', self.row(SQUAT_CUE_ROW), value)
            self.assertEqual(self.info(SQUAT_CUE_FLAG, SQUAT_CUE_VAL, SQUAT_CUE_LENT), (value, value, 1))
        self.assertEqual(self.info(SQUAT_CUE_WRITES, OSD_WRITES, FLAG_WRITES), (2, 0, 0))

    def test_reset_event_settings_turns_it_off(self):
        self.start(1 | 8)  # Free Practice too.
        self.m.call('TestSlalomSelect', self.row(RESET))
        self.assertEqual(self.info(SQUAT_CUE_FLAG, SQUAT_CUE_VAL, FLAG, RETRIES), (0, 0, 0, 1))

    def test_exit_and_retry_give_the_cue_back_to_the_global_setting(self):
        for name in (EXIT, RETRY):
            with self.subTest(row=name):
                self.start(8)
                self.m.call('TestSlalomSelect', self.row(name))
                self.assertEqual(self.info(SQUAT_CUE_LENT, SQUAT_CUE_SETS, SQUAT_CUE_FLAG), (0, 2, 1))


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

    def test_squatrv_walks_but_cant_dash_or_turn_and_a_walk_can(self):
        # ftCo_SquatRv_IASA and ftCo_Walk_IASA (GTME01.map).
        squatrv, walk = set(calls(SQUATRV_IASA)), set(calls(WALK_IASA))
        self.assertFalse({DASH_CHECK_INPUT, SMASH_TURN, DASH_ENTER} & squatrv)
        self.assertIn(DASH_CHECK_INPUT, walk)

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

    def test_plcos_stick_thresholds(self):
        common = plco_common()
        f = lambda at: struct.unpack_from('>f', common, at)[0]
        # The x timer's start, the turn back out of a run, RunBrake's |x|, Squat's -y and SquatRv's.
        self.assertEqual((f(0x08), f(0x38), f(0x58), f(0x90), f(0x94)), (TILT, TURNRUN_X, BRAKE, SQUAT_Y, STAND_Y))

    def test_procinput_resets_the_x_timer_where_the_stick_crosses_plcos_0x08(self):
        # PlayerThink_Interrupt: lfs f1,0x08(r3) against the stick's x (0x620), then the timer
        # (0x670) counts on (+1) or starts over (0).
        words = [dol_word(0x8006B140 + 4 * i) for i in range(4)]
        self.assertEqual(words[1:3], [0xC01F0620, 0xC0230008])
        self.assertEqual([dol_word(at) for at in (0x8006B168, 0x8006B170, 0x8006B1DC)],
                         [0x887F0670, 0x981F0670, 0x981F0670])

    def test_tms_observer_runs_right_before_the_iasa_and_on_each_state_change(self):
        # Phase 0 replaces procInput's load of the IASA (lwz r12,0x219C(r31)), whose blrl follows,
        # after the stick is read; phase 2 is called before ShiftStates shifts the history.
        self.assertEqual((dol_word(IASA_LOAD), dol_word(IASA_CALL)), (0x819F219C, 0x4E800021))
        osd = ROOT / 'ASM/training-mode/Onscreen Display'
        per_frame = (osd / 'Generic Per Frame.asm').read_text(encoding='utf-8')
        self.assertIn('# To be inserted at 8006b7f4', per_frame)
        self.assertIn('li r4, 0\n    rtocbl r12, TM_EventTiming', per_frame)
        shift = (osd / 'Additional Playerblock Variables/StatesAndTimers/ShiftStates.asm').read_text(encoding='utf-8')
        self.assertLess(shift.index('li r4, 2'), shift.index('rtocbl r12, TM_EventTiming'))
        self.assertLess(shift.index('rtocbl r12, TM_EventTiming'), shift.index('ASLoop:'))
        game = (ROOT / 'src/powershield_osd_game.c').read_text(encoding='utf-8')
        self.assertIn('if (event_timing) event_timing(ft, phase, next);', game)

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
