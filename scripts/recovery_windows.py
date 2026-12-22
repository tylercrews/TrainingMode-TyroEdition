"""Print when each recovery move can be hit, hits back, or can't be hit, from a vanilla Melee ISO.

For every action state the game gives a character (the state tables by character at 0x803C12E0),
this walks its subaction script against its animation's length and gives three kinds of window:

- hit: a hitbox is out (command 11 creates one, 15 clears one and 16 clears them all). A grab box
  (the catch element) is "grab", and one with no damage, like Raptor Boost's, which only checks for
  someone to punch, or Sing's, is "touch"
- invulnerable: the script makes the whole body invincible or intangible (command 26,
  ftColl_8007B62C, or command 27, ftColl_8007B0C0, every hurtbox), or, as "part", only some
  hurtboxes (command 28, ftColl_8007B128)
- everything else can be hit

Frames are the animation's (the fighter's 0x894, what an overlay reads): an event at script frame F
is in effect from animation frame F. A move's first state runs its first animation frame as it
starts (ftAnim_8006EBA4), so there F is the move's frame too: Fox's shine reads 1 and his nair 4.

What a script can't show, since the move's code does it: Yoshi's double jump armor (dmg.armor1),
the teleports' intangibility while they travel (ftColl_8007B62C in ftZd/ftSk/ftMt_SpecialHi), how
long a state lasts when its code ends it, and hitboxes that belong to an item. Those are in
notes/RECOVERY-PUNISH-TODO.md.

Usage: python -I scripts/recovery_windows.py [path/to/melee.iso] [Pl?? ...] [--all]
       Prints every special that could be a recovery (up-B and side-B, and the others in EXTRA), the
       air dodge and the aerial jumps, for the whole cast or the characters named. --all adds the
       states with no window at all.
"""
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fighter_move_data as f  # noqa: E402

# Internal kinds (FTKIND), their DATs and names. Popo and Nana are apart.
CAST = [('Mr', 'Mario'), ('Fx', 'Fox'), ('Ca', 'Captain Falcon'), ('Dk', 'Donkey Kong'), ('Kb', 'Kirby'),
        ('Kp', 'Bowser'), ('Lk', 'Link'), ('Sk', 'Sheik'), ('Ns', 'Ness'), ('Pe', 'Peach'), ('Pp', 'Popo'),
        ('Nn', 'Nana'), ('Pk', 'Pikachu'), ('Ss', 'Samus'), ('Ys', 'Yoshi'), ('Pr', 'Jigglypuff'),
        ('Mt', 'Mewtwo'), ('Lg', 'Luigi'), ('Ms', 'Marth'), ('Zd', 'Zelda'), ('Cl', 'Young Link'),
        ('Dr', 'Dr. Mario'), ('Fc', 'Falco'), ('Pc', 'Pichu'), ('Gw', 'Mr. Game & Watch'), ('Gn', 'Ganondorf'),
        ('Fe', 'Roy')]
STATE_TABLES = 0x803C12E0   # A table of special states per character, 0x20 bytes each, from state 341.
FIRST_SPECIAL = 341
COMMON_TABLE = 0x803C2800   # The states before those, which everyone has, the same size each.
# Words per command from 10 up (ftAction_803C0870).
WORDS = [5, 5, 1, 1, 1, 1, 1, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 3, 1, 1, 1, 7, 4, 1, 1, 1, 1,
         1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 3, 3, 2, 1, 4]
CATCH = 8  # HitElement_Catch: a grab box.
COMMON = ['JumpAerialF', 'JumpAerialB', 'EscapeAir']
# Specials other than up-Bs and side-Bs that recover: Rollout, the down-Bs that rise or travel.
EXTRA = {'Pr': ['SpecialN'], 'Mr': ['SpecialLw', 'SpecialAirLw'], 'Dr': ['SpecialLw', 'SpecialAirLw'],
         'Lg': ['SpecialLw', 'SpecialAirLw'], 'Ca': ['SpecialLw', 'SpecialAirLw'],
         'Gn': ['SpecialLw', 'SpecialAirLw'], 'Ss': ['AirCatch'], 'Lk': ['AirCatch'], 'Cl': ['AirCatch']}


def read_dol(iso):
    iso.seek(0x420)
    at = struct.unpack('>I', iso.read(4))[0]
    iso.seek(at)
    header = iso.read(0x100)
    offsets, addresses, sizes = (struct.unpack_from('>18I', header, o) for o in (0, 0x48, 0x90))
    iso.seek(at)
    dol = iso.read(max(o + s for o, s in zip(offsets, sizes)))
    sections = [(o, a, s) for o, a, s in zip(offsets, addresses, sizes) if s]

    def word(address):
        for offset, start, size in sections:
            if start <= address < start + size:
                return struct.unpack_from('>I', dol, offset + address - start)[0]
        raise KeyError(hex(address))
    return word


def spans(frames):
    """Sorted frames as (first, last) runs."""
    out = []
    for n in sorted(frames):
        if out and out[-1][1] == n - 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return [tuple(s) for s in out]


def walk(body, p, length):
    """The script's windows over animation frames 0 to length - 1. ftAction_80073240 takes a frame off its timer
    before it runs frame 0, so a plain wait (1) lands a frame early until the first wait to a frame (2)."""
    frame, loops, calls, early = 0.0, [], [], 1
    boxes, whole, capsules, parts, iasa = {}, 0, 0, {}, None
    out = {'hit': set(), 'grab': set(), 'touch': set(), 'inv': set(), 'part': set(), 'flags': []}

    def advance(to):
        nonlocal frame
        for n in range(int(frame), min(int(to), length)):
            for kind in boxes.values():
                out[kind].add(n)
            if whole or capsules:
                out['inv'].add(n)
            elif any(parts.values()):
                out['part'].add(n)
        frame = to

    for _ in range(5000):
        if frame >= length:
            break
        word = f.u32(body, p)
        op, low = word >> 26, word & 0x3FFFFFF
        if op == 0:
            break
        if op == 1:
            advance(max(frame + low - early, frame))
            early = 0 if low else early
        elif op == 2:
            advance(max(frame, low))
            early = 0
        elif op == 3:
            loops.append([low, p + 4])
        elif op == 4:
            loops[-1][0] -= 1
            if loops[-1][0] > 0:
                p = loops[-1][1]
                continue
            loops.pop()
        elif op == 5:
            calls.append(p + 8)
            p = f.u32(body, p + 4)
            continue
        elif op == 6:
            p = calls.pop()
            continue
        elif op == 7:
            p = f.u32(body, p + 4)
            continue
        elif op == 11:
            element = (f.u32(body, p + 16) >> 18) & 31
            boxes[(word >> 23) & 7] = 'grab' if element == CATCH else 'hit' if word & 0x3FF else 'touch'
        elif op == 15:
            boxes.pop(low, None)
        elif op == 16:
            boxes.clear()
        elif op == 19:  # A flag for the move's code: (frame, which, value).
            out['flags'].append((int(frame), (word >> 24) & 3, word & 0xFFFFFF))
        elif op == 23 and iasa is None:
            iasa = int(frame)
        elif op == 26:
            whole = low
        elif op == 27:
            capsules, parts = low, {}
        elif op == 28:
            parts[(word >> 18) & 0xFF] = word & 0x3FFFF
        p += 4 * (WORDS[op - 10] if op >= 10 else 1)
    else:
        raise ValueError('the script runs on')
    advance(length)
    out['iasa'] = iasa
    return out


class Fighter:
    def __init__(self, iso, word, kind):
        self.kind, (self.prefix, self.name) = kind, CAST[kind]
        self.archive = f.read_file(iso, f'Pl{self.prefix}.dat')
        body, roots = f.archive(self.archive)
        aj = f.read_file(iso, f'Pl{self.prefix}AJ.dat')
        self.body, self.aj = body, aj
        ft = next(off for name, off in roots.items() if name.startswith('ftData'))
        table, self.actions = f.u32(body, ft + 0x0C), []
        for i in range(700):
            at = table + i * 0x18
            if at + 0x18 > len(body):
                break
            name_at, offset, size, script = (f.u32(body, at + o) for o in (0, 4, 8, 12))
            name = ''
            if 0 < name_at < len(body):
                text = body[name_at:name_at + 80].split(b'\0', 1)[0].decode('ascii', 'replace')
                name = text.split('ACTION_')[-1].replace('_figatree', '')
            self.actions.append((name, (offset, size), script))
        self.states = {}
        at = word(STATE_TABLES + 4 * kind)
        ends = sorted(word(STATE_TABLES + 4 * k) for k in range(33))
        end = min((e for e in ends if e > at), default=at + 0x20 * 60)
        for i in range(min((end - at) // 0x20, 80)):
            action = struct.unpack('>i', struct.pack('>I', word(at + 0x20 * i)))[0]
            if not -1 <= action < len(self.actions):
                break
            self.states[FIRST_SPECIAL + i] = action

    @staticmethod
    def common(word, state):
        """The action of a state everyone has."""
        assert state < FIRST_SPECIAL
        return word(COMMON_TABLE + 0x20 * state)

    def length(self, action):
        """The action's animation length in frames, 0 for one with no animation of its own."""
        name, (offset, size), _ = self.actions[action]
        data = self.aj[offset:offset + size]
        if not name or len(data) < 0x20 or f.u32(data, 0) != size:
            return 0
        anim, roots = f.archive(data)
        tree = next((o for n, o in roots.items() if n.endswith('figatree')), None)
        return int(f.f32(anim, tree + 8)) if tree is not None else 0

    def windows(self, action):
        script, length = self.actions[action][2], self.length(action)
        return walk(self.body, script, length) if script and length else None

    def attribute(self, offset, read=f.u32):
        """One of the character's special attributes, an integer or with f.f32 a float."""
        ft = next(off for name, off in f.archive(self.archive)[1].items() if name.startswith('ftData'))
        return read(self.body, f.u32(self.body, ft + 4) + offset)

    def article(self, index):
        ft = next(off for name, off in f.archive(self.archive)[1].items() if name.startswith('ftData'))
        return f.u32(self.body, f.u32(self.body, ft + 0x48) + 4 * index)

    def item_life(self, index):
        """The item's first special attribute, how long an illusion's hitbox state lasts."""
        return f.f32(self.body, f.u32(self.body, self.article(index) + 4))

    def item_hits(self, index, state=0, frames=None):
        """The frames the character's index-th item has a hitbox out, from the item's own script. Items
        share the fighter's waits and hitbox commands, but creating one is 6 words. frames is when its
        code ends the state, for a script that leaves its hitbox out."""
        article = self.article(index)
        p = f.u32(self.body, f.u32(self.body, article + 0x0C) + 0x10 * state + 0x0C)
        frame, boxes, out = 0, set(), set()
        for _ in range(200):
            word = f.u32(self.body, p)
            op, low = word >> 26, word & 0x3FFFFFF
            if op in (1, 2):
                to = frame + low if op == 1 else max(frame, low)
                out |= set(range(frame, to)) if boxes else set()
                frame = to
            elif op == 11:
                boxes.add((word >> 23) & 7)
            elif op == 15:
                boxes.discard(low)
            elif op == 16:
                boxes.clear()
            elif op == 7:
                p = f.u32(self.body, p + 4)
                continue
            elif op == 0:
                assert frames or not boxes, 'every hitbox cleared'
                return out | set(range(frame, frames)) if boxes else out
            elif op not in (13, 17):
                raise ValueError(f'item command {op}')
            p += 24 if op == 11 else 4
        raise ValueError('the script runs on')

    def wanted(self, name):
        extra = EXTRA.get(self.prefix, [])
        return name.startswith(('SpecialHi', 'SpecialAirHi', 'SpecialS', 'SpecialAirS')) or \
            any(name.startswith(e) for e in extra)


def text(w):
    parts = []
    for key, label in (('hit', 'hit'), ('grab', 'grab'), ('touch', 'touch'), ('inv', 'invulnerable'), ('part', 'part')):
        if w[key]:
            parts.append(label + ' ' + ', '.join(str(a) if a == b else f'{a}-{b}' for a, b in spans(w[key])))
    if w['iasa'] is not None:
        parts.append(f'IASA {w["iasa"]}')
    return '; '.join(parts)


def report(fighter, everything):
    print(f'{fighter.name} (kind {fighter.kind}, Pl{fighter.prefix}.dat)')
    rows = [('', i) for i, a in enumerate(fighter.actions) if a[0] in COMMON]
    rows += [(state, action) for state, action in fighter.states.items()
             if action >= 0 and fighter.wanted(fighter.actions[action][0])]
    for state, action in rows:
        name, length = fighter.actions[action][0], fighter.length(action)
        w = fighter.windows(action)
        line = text(w) if w else ''
        if line or everything:
            print(f'  {state or "":>4} {name:<24} {length:>3} frames: {line or "nothing"}')


def main():
    args = [a for a in sys.argv[1:] if a != '--all']
    path = args.pop(0) if args and args[0].lower().endswith('.iso') else 'melee.iso'
    with open(path, 'rb') as iso:
        word = read_dol(iso)
        for kind, (prefix, _) in enumerate(CAST):
            if not args or prefix in args or 'Pl' + prefix in args:
                report(Fighter(iso, word, kind), '--all' in sys.argv)


if __name__ == '__main__':
    main()
