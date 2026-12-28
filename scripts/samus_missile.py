"""Print where Samus's super missile and full Charge Shot come out, from the ISO, and her missile lines.

Samus's Hop Peak Lines and Double Jump Height are her super missile's (T11), the way
Fox's and Falco's are their lasers': where one shot at the jump's peak flies.

ftSs_SpecialAirS_Enter (decomp ftsamusspecials.c) puts a smash flick's B in the air
into SpecialAirSSmash, motion state 352, whose action is 306 (the ISO names it
"SpecialAir", after SpecialAirS's 305). Its script's projectile flag (opcode 0x60,
ftAction_80071974: throw_flags_b0) lets the missile callback (ftSs_SpecialS_8012A074,
GTME01.map's GFX_SamusMissleThink) spawn it at part 56's world position, her cannon,
with only x moved (special attribute 0x34). The DOL reads fp->parts[56] straight
(lwz r3,896(r3): 56 parts of 0x10), not through PlCo's parts table, so it's the 56th
joint in the game's order (jump_tops.Fighter.part). The missile flies flat, so that
height over TopN is its height the whole way.

The move's physics is ftCommon_FallBasic, gravity to terminal speed with no change to
the vertical speed on entering (ftSs_SpecialAirSSmash_Phys), so the missile comes out
from wherever the jump has her, and the highest is one from the jump's apex: a hop's
apex (its first frame rises the whole speed, ftCo_Jump_Phys skipping gravity once,
then laser_heights.rise of it) plus the cannon, and a double jump's rise
(laser_heights.rise, gravity from its first frame) plus the cannon, from a full hop's
apex for the highest double jump. src/jump_lines.h works out the same from the live
fighter, with this cannon height (SAMUS_MISSILE_RISE).

It also prints what Powershield Training's platform cancel (T11) plans with
(docs/POWERSHIELD-TRAINING.md, "The platform cancel"): her ECB's bottom over TopN on
each frame of her jump (JumpF), the aerial homing missile (SpecialAirS, action 305) and
the aerial super missile, posed from the ISO as mpColl_LoadECB_JObj boxes ftData + 0x44's
six joints (its parts; Samus has no reserved ones), with the airborne minimum of 0 under
TopN; the homing missile's spawn frame; and PlCo.dat's no-impact landing speed (0x310,
ftCo_800D0EC8), under which AS_DecideLandingOrNoImpactLand (ft_80082B1C) lands the
aerial missile into Wait instead of Landing. src/powershield.c's samus_ecb_* tables are
this output: change them only by rerunning it.

And her full Charge Shot in the air (T14, charge_shot), which Target Practice puts
targets at the height of, next to the super missile. With a full charge
SpecialAirNStart's animation ends in SpecialAirN, whose first animation callback
(ftSs_SpecialAirN_Anim, before the frame's physics) puts the shot at part 51's world
position, ThrowN, read straight like the cannon. So it's posed on SpecialAirN's frame 1,
with TopN where the frame before left it, and it flies flat. None of her specials'
animations blend (ftData + 0x10 has 0 frames for each). Its lowest is with TopN as far
under the floor as her ECB's bottom lets her go on that last frame, SpecialAirN's frame 0:
a landing by then fires the grounded one instead. src/targets.c's SamusShots are these.

Usage: python -I scripts/samus_missile.py [path/to/melee.iso]   (from the repository root)
"""
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fighter_move_data as f  # noqa: E402
import jump_tops  # noqa: E402
import laser_heights  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SAMUS = 13  # FTKIND_SAMUS
CANNON = 56  # The part ftSs_SpecialS_8012A074 spawns the missile at.
SUPER_MISSILE_AIR = 'SpecialAir'  # Action 306, SpecialAirSSmash's.
HOMING_MISSILE_AIR = 'SpecialAirS'  # Action 305, SpecialAirS's.
CHARGE_SHOT_AIR = 'SpecialAirN'  # Action 302, the aerial shot itself.
THROW = 51  # FtPart_ThrowN, which ftSs_SpecialN_801293BC spawns the Charge Shot at.
# Her items, by their place in ftData + 0x48, and the state each is in: a Charge Shot's is
# its charge plus 1 (8 is full), and a missile's 1 for a super missile.
ARTICLES = 0x48
CHARGE_SHOT, SUPER_MISSILE = (1, 8), (2, 1)
CREATE_HITBOX = 0x2C
PROJECTILE_FLAG = 0x60
NO_IMPACT_LAND = 0x310  # PlCo's ftLoadCommonData: ftCo_800D0EC8's speed.
# The event's ECB tables, by action: its jump (a hop from standing still is JumpF) and
# both aerial missiles.
ECB_TABLES = (('JumpF', 'samus_ecb_jump'), (HOMING_MISSILE_AIR, 'samus_ecb_homing'),
              (SUPER_MISSILE_AIR, 'samus_ecb_super'))


def flag_frame(body, script):
    """The frame the script sets the projectile flag, following gotos and subroutines as
    fighter_move_data.script_vars does."""
    frame, p, stack = 0, script, []
    for _ in range(400):
        word = f.u32(body, p)
        op = (word >> 24) & 0xFC
        if op == 0x1C:
            p = f.u32(body, p + 4)
            continue
        if op == 0x14:
            stack.append(p + 8)
            p = f.u32(body, p + 4)
            continue
        if op in (0x00, 0x18):
            if not stack:
                break
            p = stack.pop()
            continue
        if op == 0x04:
            frame += word & 0x3FFFFFF
        elif op == 0x08:
            frame = word & 0x3FFFFFF
        elif op == PROJECTILE_FLAG:
            return frame
        p += f.CMD_LENGTHS.get(op, 4)
    raise SystemExit('no projectile flag in the script')


def ecb_bottoms(ft, move):
    """Her ECB's bottom over TopN on each animation frame of an action, 0 to its last:
    the lowest of ftData + 0x44's six parts, posed (jump_tops.Fighter.world), and 0 at
    least, as mpColl_LoadECB_JObj leaves an airborne ECB."""
    ids = struct.unpack_from('>6h', ft.body, f.u32(ft.body, ft.ftdata + 0x44))
    out = []
    for frame in range(ft.anim(move)[0] + 1):
        world = ft.world(move, frame)
        out.append(max(0., min(world[ft.part_joint[part]][1][3] for part in ids)))
    return out


def platform_cancel(iso):
    """What the platform cancel plans with: the ECB tables by C name, the homing
    missile's spawn frame and the no-impact landing speed."""
    co = f.archive(f.read_file(iso, 'PlCo.dat'))
    ft = jump_tops.Fighter(iso, jump_tops.CAST[SAMUS], SAMUS, co)
    assert ft.anim(HOMING_MISSILE_AIR)[0] == 60, 'not the aerial homing missile'
    body, roots = co
    return {'tables': {name: ecb_bottoms(ft, move) for move, name in ECB_TABLES},
            'homing_frame': flag_frame(ft.body, ft.scripts[HOMING_MISSILE_AIR]),
            'no_impact': f.f32(body, f.u32(body, roots['ftLoadCommonData']) + NO_IMPACT_LAND)}


def apex(v, gravity):
    """A hop's apex above the floor: its first frame rises the whole speed (src/jump_lines.h's
    HopApex)."""
    return v + laser_heights.rise(v, gravity)


def missile(iso):
    """Samus's super missile: the cannon's height over TopN on the frame it spawns, that
    frame, and her lines above the floor (short hop, full hop, highest double jump) and the
    double jump's above where she jumps from, each a missile from the jump's apex, her
    lowest missile (Powershield Training's CPU Hop Peak Lines, T11): the cannon with TopN as
    far under the floor as her ECB's bottom lets her go the frame before it spawns, the last
    landing that would cancel it, and her jump attributes (jump_tops.Fighter's attr)."""
    co = f.archive(f.read_file(iso, 'PlCo.dat'))
    ft = jump_tops.Fighter(iso, jump_tops.CAST[SAMUS], SAMUS, co)
    assert ft.anim(SUPER_MISSILE_AIR)[0] == 50, 'not the aerial super missile'
    frame = flag_frame(ft.body, ft.scripts[SUPER_MISSILE_AIR])
    cannon = ft.part(CANNON, SUPER_MISSILE_AIR, frame)[1][3]
    a = ft.attr
    short, full = apex(a['hop_v'], a['gravity']), apex(a['jump_v'], a['gravity'])
    dj_rise = laser_heights.rise(a['jump_v'] * a['air_jump_mult'], a['gravity'])
    ecb = ecb_bottoms(ft, SUPER_MISSILE_AIR)[frame - 1]
    return {'cannon': cannon, 'frame': frame, 'short_apex': short, 'full_apex': full, 'dj_rise': dj_rise,
            'short': short + cannon, 'full': full + cannon, 'double': dj_rise + cannon,
            'highest': full + dj_rise + cannon, 'ecb_before': ecb, 'lowest': max(cannon - ecb, 0.),
            'attr': a}


def hitbox(ft, item):
    """The radius of the hitbox an item's state starts with: its script's first command, in
    256ths, times the item's scale (itCommonAttr x60)."""
    slot, state = item
    body, article = ft.body, f.u32(ft.body, f.u32(ft.body, ft.ftdata + ARTICLES) + 4 * slot)
    script = f.u32(body, f.u32(body, article + 0xC) + 0x10 * state + 0xC)
    while f.u32(body, script) >> 24 & 0xFC != CREATE_HITBOX:
        script += 4
        assert f.u32(body, script) >> 24 & 0xFC in (0, CREATE_HITBOX), 'not a hitbox'
    return (f.u32(body, script + 4) >> 16) / 256 * f.f32(body, f.u32(body, article) + 0x60)


def charge_shot(iso):
    """Samus's full Charge Shot in the air: its height over TopN, her ECB's bottom the frame
    before it leaves, its lowest over a floor, and its hitbox and a super missile's."""
    co = f.archive(f.read_file(iso, 'PlCo.dat'))
    ft = jump_tops.Fighter(iso, jump_tops.CAST[SAMUS], SAMUS, co)
    rise = ft.part(THROW, CHARGE_SHOT_AIR, 1)[1][3]
    ecb = ecb_bottoms(ft, CHARGE_SHOT_AIR)[0]
    return {'rise': rise, 'ecb_before': ecb, 'lowest': max(rise - ecb, 0.),
            'hitbox': hitbox(ft, CHARGE_SHOT), 'missile_hitbox': hitbox(ft, SUPER_MISSILE)}


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / 'melee.iso')
    with open(path, 'rb') as iso:
        n = missile(iso)
    print(f'Samus\'s aerial super missile spawns on animation frame {n["frame"]}, its cannon '
          f'{n["cannon"]:.4f} over TopN (SAMUS_MISSILE_RISE)')
    print(f'  short hop apex {n["short_apex"]:.4f}: line {n["short"]:.4f}')
    print(f'  full hop apex {n["full_apex"]:.4f}: line {n["full"]:.4f}')
    print(f'  double jump rise {n["dj_rise"]:.4f}: line {n["double"]:.4f} over where she jumps')
    print(f'  highest double jump, from the full hop\'s apex: {n["highest"]:.4f}')
    print(f'  lowest, her ECB\'s bottom {n["ecb_before"]:.4f} over TopN the frame before: line {n["lowest"]:.4f}')
    with open(path, 'rb') as iso:
        shot = charge_shot(iso)
    print(f'Her aerial full Charge Shot leaves {shot["rise"]:.4f} over where TopN was the frame before (SamusShots)')
    print(f'  highest, from the peak of a full hop and double jump: {n["full_apex"] + n["dj_rise"] + shot["rise"]:.4f}')
    print(f'  lowest, her ECB\'s bottom {shot["ecb_before"]:.4f} over TopN then: {shot["lowest"]:.4f}')
    print(f'  hitboxes: {shot["hitbox"]:.4f}, and the super missile\'s {shot["missile_hitbox"]:.4f}')
    with open(path, 'rb') as iso:
        c = platform_cancel(iso)
    print(f'The aerial homing missile spawns on animation frame {c["homing_frame"]}; the aerial missile '
          f'lands into Wait while falling slower than {c["no_impact"]:g} a frame')
    print('Her ECB\'s bottom over TopN, each animation frame (src/powershield.c):')
    for name, values in c['tables'].items():
        rows = [', '.join(f'{v:.3f}f' for v in values[i:i + 10]) for i in range(0, len(values), 10)]
        print(f'static const float {name}[{len(values)}] = {{\n    ' + ',\n    '.join(rows) + ',\n};')


if __name__ == '__main__':
    main()
