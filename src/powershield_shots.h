#ifndef TM_POWERSHIELD_SHOTS_H
#define TM_POWERSHIELD_SHOTS_H
/* Powershield Training's other CPUs (T14; docs/POWERSHIELD-TRAINING.md, "Every
 * other projectile"): every character whose projectile a powershield can send
 * back, but Falco and Samus's missiles, which have their own code in
 * powershield.c, the only file that includes this one.
 *
 * shot_types holds what each shot needs and ShotThink drives them all from raw CPU
 * inputs, which the fighters' input proc reads after the think, as Falco's and
 * Samus's are. A cycle is: come within the shot's reach, face you, wait out the
 * fire delay, then B on the ground, or a short hop with B on the way down.
 * Peach's and the Links' down-B pulls an item first, and the delay is between
 * the pull and the throw.
 *
 * delay and rise are the game's own: scripts/cpu_shots.py flies each move with
 * its native code, and tests/test_powershield.py checks this table against it.
 * Change them only by rerunning it. */

enum PSShot {
    SHOT_FOX, SHOT_MARIO, SHOT_DRMARIO, SHOT_LUIGI, SHOT_PIKACHU, SHOT_PICHU, SHOT_NEEDLE, SHOT_CHARGE,
    SHOT_SHADOWBALL, SHOT_ARROW, SHOT_YL_ARROW, SHOT_BOOMERANG, SHOT_YL_BOOMERANG, SHOT_PKFIRE, SHOT_ICE,
    SHOT_CHEF, SHOT_EGG, SHOT_TURNIP, SHOT_BOMB, SHOT_COUNT
};
enum { SHOT_NEUTRAL, SHOT_SIDE, SHOT_UP, SHOT_THROW }; /* B's direction, or a pull and a throw. */
enum { FROM_AIR, FROM_GROUND, FROM_RANDOM };           /* From, as saved. */
typedef struct ShotType {
    u8 move;
    u8 delay;      /* Moves from the aerial B's think to the shot. 0 for one only shot from the ground. */
    u8 flat;       /* It flies flat, so the Height rows pick how high. */
    float rise;    /* The aerial shot over the feet as it comes out. */
    float keep, push; /* The aerial move's fall starts at the speed * keep + push. */
    float aim;     /* How high over the floor an aerial one that isn't flat comes out. */
    u8 range, air_range; /* How near you it's shot from, on the ground and out of a hop. */
} ShotType;
static const ShotType shot_types[SHOT_COUNT] = {
    [SHOT_FOX]          = {SHOT_NEUTRAL,  9, 1,  9.55f, 1,   0,    0,  120, 120},
    [SHOT_MARIO]        = {SHOT_NEUTRAL, 14, 0,  7.53f, 1,   0,    12,  75,  75},
    [SHOT_DRMARIO]      = {SHOT_NEUTRAL, 14, 0,  7.52f, 1,   0,    12,  50,  50},
    [SHOT_LUIGI]        = {SHOT_NEUTRAL, 17, 1,  7.82f, 1,   0,    0,   50,  50},
    [SHOT_PIKACHU]      = {SHOT_NEUTRAL, 17, 0,  2.f,   1,   0,    10,  90,  90},
    [SHOT_PICHU]        = {SHOT_NEUTRAL, 17, 0,  2.f,   1,   0,    10,  90,  90},
    [SHOT_NEEDLE]       = {SHOT_NEUTRAL,  0, 0,  0,     0,   0,    0,  100,   0},
    [SHOT_CHARGE]       = {SHOT_NEUTRAL, 14, 1,  8.81f, 1,   0,    0,   90,  90},
    [SHOT_SHADOWBALL]   = {SHOT_NEUTRAL, 25, 1,  9.99f, .5f, 0,    0,   90,  90},
    [SHOT_ARROW]        = {SHOT_NEUTRAL, 18, 0,  9.99f, 1,   0,    18, 100,  35},
    [SHOT_YL_ARROW]     = {SHOT_NEUTRAL, 18, 0,  7.8f,  1,   0,    16,  80,  30},
    [SHOT_BOOMERANG]    = {SHOT_SIDE,    27, 1, 12.15f, 1,   0,    0,   70,  70},
    [SHOT_YL_BOOMERANG] = {SHOT_SIDE,    27, 1,  9.66f, 1,   0,    0,   60,  60},
    [SHOT_PKFIRE]       = {SHOT_SIDE,    20, 0,  -.08f, 1,   0,    13,  45,  20},
    [SHOT_ICE]          = {SHOT_NEUTRAL, 17, 0,  0,     0,   1.5f, 4,   50,  50},
    [SHOT_CHEF]         = {SHOT_NEUTRAL, 18, 0, 11.14f, 0,   0,    14,  40,  40},
    [SHOT_EGG]          = {SHOT_UP,       0, 0,  0,     0,   0,    0,  110,   0},
    [SHOT_TURNIP]       = {SHOT_THROW,    0, 0,  0,     0,   0,    0,  105,   0},
    [SHOT_BOMB]         = {SHOT_THROW,    0, 0,  0,     0,   0,    0,  105,   0},
};
#define SHOT_SOFT_RANGE 80       /* A soft throw's. */
#define SHOT_NEAREST 20.f       /* A start is at least this far from you. */
#define SHOT_WALK_SLACK 8.f      /* It walks up once you're this far past its reach. */
#define SHOT_WALK 89             /* The stick for a walk: 0.7, under the dash's 0.8 (PlCo 0x3C). */
#define SHOT_TILT 60             /* A tilt: turns it around, or a soft throw. */
#define SHOT_FIRST_SPECIAL 341
#define SHOT_LAND_MARGIN 1.f     /* The feet stay this far over the floor until the shot's out. */
#define SHOT_PLAN_THINKS 60
#define SHOT_HOP_MARGIN 6.f      /* A hop catches a platform this far over its peak. */
/* Where a stored charge is, from fighter_var, and the most of it (full_charge_game.c). */
#define SAMUS_CHARGE 1
#define MEWTWO_CHARGE 2
#define SHEIK_NEEDLES 0
#define CHARGE_FULL 7
#define NEEDLES_FULL 6
/* The states a stored charge holds in until a fresh B lets it go. */
#define SAMUS_CHARGE_HOLD 344
#define MEWTWO_CHARGE_HOLD 342
#define MEWTWO_CHARGE_HOLD_AIR 347
/* The Links' bow states with the string still drawn. */
#define BOW_START 344
#define BOW_LOOP 345
#define BOW_AIR_START 347
#define BOW_AIR_LOOP 348
/* Yoshi's egg (ftYs_DatAttrs, by word): its angle straight up, how far the
 * stick leans it, and its speed, base plus this much for each frame B is held. */
#define EGG_ANGLE 0xF8 / 4
#define EGG_LEAN 0xF0 / 4
#define EGG_LEAN_STICK 0xEC / 4
#define EGG_BASE 0xFC / 4
#define EGG_HELD 0x100 / 4
#define EGG_GRAVITY .08f         /* PlYs.dat's egg, */
#define EGG_FALL 2.5f
#define EGG_START_X -5.3f        /* and where it leaves from: his hand on SpecialHi's frame 17, plus 0x104 and 0x108. */
#define EGG_START_Y 10.f
#define EGG_AT 6.f               /* The height it's aimed at. */
#define EGG_HOLD_MAX 16          /* It leaves 18 frames in. */
/* Peach's pull (ftPe_DatAttrs, by word, each fighter's own copy): 1 in this
 * many is an item, and each item's weight, two words apart: Bob-omb, Mr.
 * Saturn, Beam Sword. */
#define VEG_ITEM_ODDS 0x14 / 4
#define VEG_WEIGHTS 0x18 / 4
#define VEG_NEVER 32767          /* The most HSD_Randi's product holds. */
/* A turnip's look and its damage (itPeachTurnip's item_var), and the faces. */
#define FACE_DOT_EYES 6
#define FACE_STITCH 7
#define DOT_EYES_DAMAGE 12
#define STITCH_DAMAGE 30
#define SWORDS_LEFT 3            /* Thrown Beam Swords lying around at once. */

static struct {
    int type;      /* This cycle's PSShot, or -1 to pick one. */
    int air;       /* It hops for it. */
    int charge;    /* 0 Full, 1 Half, 2 Low. */
    int needles;   /* 1 or NEEDLES_FULL. */
    int soft;      /* A soft throw. */
    int turnip;    /* TMPowershieldTurnip. */
    int wait;      /* Fire delay left, -1 until set. */
    int press;     /* Thinks since an unconfirmed press; 0 for none. */
    int out;       /* The move came out. */
    int held;      /* Thinks in the move. */
    int hold, lean; /* Yoshi: frames to hold B, and the stick. */
    int turned;    /* An aerial turn's tilt is done. */
    int full_hop;
    int walking;
    int dropping;  /* Frames a platform drop's down has been held. */
    float target;  /* An aerial shot's height over the floor. */
} shot;
static void ClearShot(void) {
    memset(&shot, 0, sizeof(shot));
    shot.type = shot.wait = -1;
}
static int Choice(int option, int count) {
    int value = Options_Main[option].val;
    return value < count ? value : HSD_Randi(count); /* Random is the last. */
}
/* The shot a CPU uses, with the Links' and Samus's rows' `pick`. */
static int ShotFor(int kind, int pick) {
    switch (kind) {
    case FTKIND_FOX: return SHOT_FOX;
    case FTKIND_MARIO: return SHOT_MARIO;
    case FTKIND_DRMARIO: return SHOT_DRMARIO;
    case FTKIND_LUIGI: return SHOT_LUIGI;
    case FTKIND_PIKACHU: return SHOT_PIKACHU;
    case FTKIND_PICHU: return SHOT_PICHU;
    case FTKIND_SHEIK: return SHOT_NEEDLE;
    case FTKIND_SAMUS: return SHOT_CHARGE;
    case FTKIND_MEWTWO: return SHOT_SHADOWBALL;
    case FTKIND_LINK:
        return pick == TM_PS_LINK_BOMB ? SHOT_BOMB : pick == TM_PS_LINK_ARROW ? SHOT_ARROW : SHOT_BOOMERANG;
    case FTKIND_YOUNGLINK:
        return pick == TM_PS_LINK_BOMB ? SHOT_BOMB : pick == TM_PS_LINK_ARROW ? SHOT_YL_ARROW : SHOT_YL_BOOMERANG;
    case FTKIND_NESS: return SHOT_PKFIRE;
    case FTKIND_POPO: return SHOT_ICE;
    case FTKIND_GAW: return SHOT_CHEF;
    case FTKIND_YOSHI: return SHOT_EGG;
    case FTKIND_PEACH: return SHOT_TURNIP;
    }
    return -1;
}
static int IsArrow(int type) { return type == SHOT_ARROW || type == SHOT_YL_ARROW; }
/* An arrow drawn past a tap outlasts a hop, so only a Low one is shot from the air. */
static int ShotHops(int type, int charge) { return shot_types[type].delay && !(IsArrow(type) && charge != 2); }
/* How near you a shot is taken from. */
static float ShotReach(int type, int air, int charge, int soft) {
    const ShotType *s = &shot_types[type];
    if (IsArrow(type) && charge) return charge == 1 ? s->range * .6f : s->air_range;
    if (s->move == SHOT_THROW && soft) return SHOT_SOFT_RANGE;
    return air ? s->air_range : s->range;
}
/* How many thinks from now to press B in the air, at height y over the floor
 * and moving v: the one whose shot comes out nearest its target, on the way
 * down, walking the hop's own fall until each press and the move's after it.
 * `fits` is whether any gets its shot out before it lands; if none does, it's
 * the one that comes closest. */
static int PlanPress(FighterData *ft, int type, float y, float v, int *fits) {
    const ShotType *s = &shot_types[type];
    float gravity = ft->attr.gravity, terminal = ft->attr.terminal_velocity, best = 0;
    int press = 0;
    for (int later = 0; later < SHOT_PLAN_THINKS && (later == 0 || y >= SHOT_LAND_MARGIN || v > 0); ++later) {
        float feet = y, speed = v * s->keep + s->push;
        for (int i = 0; i < s->delay; ++i) {
            speed = speed - gravity < -terminal ? -terminal : speed - gravity;
            feet += speed;
        }
        float cost = feet < SHOT_LAND_MARGIN ? 1000 - feet : fabs(feet + s->rise - shot.target) + (speed < 0 ? 0 : 100);
        if (later == 0 || cost < best) {
            best = cost;
            press = later;
        }
        v = v - gravity < -terminal ? -terminal : v - gravity;
        y += v;
    }
    *fits = best < 500;
    return press;
}
/* Whether a shot needs a full hop: a short one lands before it's out. */
static int NeedsFullHop(FighterData *ft, int type) {
    int fits;
    PlanPress(ft, type, 0, ft->attr.hop_v_initial_velocity, &fits);
    return !fits;
}
/* How high its hop gets, with room to land on what's there. */
static float ShotHopReach(FighterData *ft, int full_hop) {
    float v = full_hop ? ft->attr.jump_v_initial_velocity : ft->attr.hop_v_initial_velocity;
    return ft->attr.gravity > 0 ? v * v / (2 * ft->attr.gravity) + SHOT_HOP_MARGIN : 0;
}
/* The nearest of what the rows can pick, for the start. */
static float ShortestReach(FighterData *ft) {
    float best = 1000;
    int links = ft->kind == FTKIND_LINK || ft->kind == FTKIND_YOUNGLINK;
    for (int pick = 0; pick < (links ? TM_PS_LINK_RANDOM : 1); ++pick) {
        if (links && Options_Main[OPT_LINK_SHOT].val != TM_PS_LINK_RANDOM && Options_Main[OPT_LINK_SHOT].val != pick) continue;
        int type = ShotFor(ft->kind, pick);
        for (int i = 0; i < 12; ++i) {
            int charge = i % 3, air = i / 3 % 2, soft = i / 6;
            if ((Options_Main[OPT_CHARGE].val < 3 && Options_Main[OPT_CHARGE].val != charge) ||
                (Options_Main[OPT_FROM].val < FROM_RANDOM && (Options_Main[OPT_FROM].val == FROM_AIR) != air) ||
                (Options_Main[OPT_THROW].val < 2 && Options_Main[OPT_THROW].val != soft)) continue;
            float reach = ShotReach(type, air && ShotHops(type, charge), charge, soft);
            if (reach < best) best = reach;
        }
    }
    return best;
}
/* The CPU's start on the right half (Direction Right): the usual spot, or as
 * far from you as its shot reaches, beside any platform its hop could land on
 * if that's still in reach. */
static float ShotStartX(FighterData *ft) {
    float x = START_X * SideScale(1), you = -START_X * SideScale(-1), reach = ShortestReach(ft), left, right;
    int pick = Options_Main[OPT_LINK_SHOT].val, type = ShotFor(ft->kind, pick == TM_PS_LINK_RANDOM ? TM_PS_LINK_BOOMERANG : pick);
    Vec2 a, b;
    if (you + reach < x) x = you + reach;
    if (Options_Main[OPT_FROM].val == FROM_GROUND || type < 0 || !shot_types[type].delay) return x;
    float hop = ShotHopReach(ft, NeedsFullHop(ft, type)), best = x;
    if (!PlatformOver(x, SPOT_MARGIN, hop, &a, &b)) return x;
    GroundEdges(&left, &right);
    float spots[2] = {a.X - SPOT_MARGIN, b.X + SPOT_MARGIN};
    for (int i = 0; i < 2; ++i) {
        float away = spots[i] - you;
        if (away < SHOT_NEAREST || away > reach + SHOT_WALK_SLACK || spots[i] > right - SPOT_EDGE ||
            PlatformOver(spots[i], 0, hop, 0, 0)) continue;
        if (best == x || fabs(spots[i] - x) < fabs(best - x)) best = spots[i];
    }
    return best;
}
static void PickShot(FighterData *ft) {
    ClearShot();
    shot.type = ShotFor(ft->kind, Choice(OPT_LINK_SHOT, TM_PS_LINK_RANDOM));
    shot.charge = Choice(OPT_CHARGE, 3);
    shot.needles = Choice(OPT_NEEDLES, 2) ? NEEDLES_FULL : 1;
    shot.soft = Choice(OPT_THROW, 2);
    shot.turnip = Choice(OPT_TURNIP, TM_PS_TURNIP_RANDOM);
    shot.air = shot.type >= 0 && ShotHops(shot.type, shot.charge) && Choice(OPT_FROM, FROM_RANDOM) == FROM_AIR;
    if (shot.air) shot.target = shot_types[shot.type].flat ? samus_heights[PickHeight()] : shot_types[shot.type].aim;
}
/* Its boomerang is still out: another throw would be an empty one. */
static int BoomerangOut(FighterData *ft) {
    for (GOBJ *item = (*stc_gobj_lookup)[MATCHPLINK_ITEM]; item; item = item->next) {
        ItemData *it = item->userdata;
        if (it && (it->kind == ITEM_LINKBOOMERANG || it->kind == ITEM_CLINKBOOMERANG) &&
            it->fighter_gobj == ft->fighter) return 1;
    }
    return 0;
}
/* The oldest thrown Beam Sword goes once SWORDS_LEFT are lying around, so
 * they don't fill the stage or the game's item limit. */
static void ClearSwords(FighterData *player, FighterData *ft) {
    GOBJ *oldest = 0;
    int count = 0;
    for (GOBJ *item = (*stc_gobj_lookup)[MATCHPLINK_ITEM]; item; item = item->next) {
        ItemData *it = item->userdata;
        if (!it || it->kind != ITEM_BEAMSWORD || item == player->item_held || item == ft->item_held) continue;
        if (!oldest) oldest = item;
        ++count;
    }
    if (count >= SWORDS_LEFT) Item_Destroy(oldest);
}
/* Peach's next pull: only turnips, or only the item Turnip names. */
static void SetPull(FighterData *ft) {
    if (ft->kind != FTKIND_PEACH) return;
    int *attr = ft->special_attributes;
    int item = shot.turnip == TM_PS_TURNIP_BOBOMB ? 0 : shot.turnip == TM_PS_TURNIP_SWORD ? 2 : -1;
    attr[VEG_ITEM_ODDS] = item < 0 ? VEG_NEVER : 1;
    for (int i = 0; i < 3 && item >= 0; ++i) attr[VEG_WEIGHTS + 2 * i] = i == item;
}
/* The turnip in her hand gets Turnip's face and damage, which its throw reads.
 * Normal keeps the game's pick, but not its dot eyes or stitch. */
static void SetFace(FighterData *ft) {
    ItemData *it = ft->item_held->userdata;
    if (ft->kind != FTKIND_PEACH || it->kind != ITEM_PEACHTURNIP) return;
    int *face = &it->item_var.var2, *damage = &it->item_var.var3, want = *face;
    if (shot.turnip == TM_PS_TURNIP_DOT_EYES) want = FACE_DOT_EYES;
    else if (shot.turnip == TM_PS_TURNIP_STITCH) want = FACE_STITCH;
    else if (want >= FACE_DOT_EYES) want = 0;
    if (want == *face) return;
    *face = want;
    *damage = want == FACE_DOT_EYES ? DOT_EYES_DAMAGE : want == FACE_STITCH ? STITCH_DAMAGE : 2;
    Item_SetFrame(ft->item_held, 0, want);
}
/* How many frames Yoshi holds B, the press included, and how far he leans the
 * stick, for his egg to come down on you, `distance` away. */
static void AimEgg(FighterData *ft, float distance) {
    static const u8 leans[] = {127, 70, 58, 46}; /* From 0.65 on, all the way. */
    const float *attr = ft->special_attributes;
    float best = 1000;
    for (unsigned i = 0; i < countof(leans); ++i) {
        float lean = leans[i] / 127.f / attr[EGG_LEAN_STICK];
        float angle = attr[EGG_ANGLE] - attr[EGG_LEAN] * (lean < 1 ? lean : 1), c = cos(angle), n = sin(angle);
        for (int hold = 1; hold <= EGG_HOLD_MAX; ++hold) {
            float speed = attr[EGG_BASE] + attr[EGG_HELD] * hold, x = EGG_START_X, y = EGG_START_Y, vy = speed * n;
            for (int t = 0; t < 200 && (vy > 0 || y > EGG_AT); ++t) {
                vy = vy - EGG_GRAVITY < -EGG_FALL ? -EGG_FALL : vy - EGG_GRAVITY;
                x += speed * c;
                y += vy;
            }
            float miss = fabs(x - distance);
            if (miss >= best) continue;
            best = miss;
            shot.hold = hold;
            shot.lean = leans[i];
        }
    }
}
/* The stored charge Charge names, or needles: as the move starts, then every
 * think until it's launched and reads 0, since charging, and Full Charge B
 * Moves, raise it. */
static void StoreCharge(FighterData *ft) {
    int *var = (int *)&ft->fighter_var;
    int *charge = shot.type == SHOT_CHARGE ? &var[SAMUS_CHARGE] : shot.type == SHOT_SHADOWBALL ? &var[MEWTWO_CHARGE] :
        shot.type == SHOT_NEEDLE && !shot.held ? &var[SHEIK_NEEDLES] : 0;
    if (!charge || (shot.held && !*charge)) return;
    *charge = shot.type == SHOT_NEEDLE ? shot.needles : shot.charge == 0 ? CHARGE_FULL : shot.charge == 1 ? 3 : 1;
}
/* B, with what the move reads as it starts. */
static void PressShot(FighterData *player, FighterData *ft, int dir) {
    shot.held = 0;
    StoreCharge(ft);
    ft->cpu.held |= PAD_BUTTON_B;
    if (shot_types[shot.type].move == SHOT_SIDE) ft->cpu.lstickX = 127 * dir;
    if (shot_types[shot.type].move == SHOT_UP) {
        ft->cpu.lstickY = 127;
        AimEgg(ft, fabs(player->phys.pos.X - ft->phys.pos.X));
    }
    shot.press = 1;
}
/* The buttons while the move plays. */
static void HoldShot(FighterData *ft, int dir) {
    int state = ft->state_id;
    ++shot.held;
    StoreCharge(ft);
    switch (shot.type) {
    case SHOT_CHARGE:
    case SHOT_SHADOWBALL:
        /* Less than full stops to charge: a fresh B lets it go. */
        if ((shot.type == SHOT_CHARGE ? state == SAMUS_CHARGE_HOLD :
            state == MEWTWO_CHARGE_HOLD || state == MEWTWO_CHARGE_HOLD_AIR) && shot.held & 1)
            ft->cpu.held |= PAD_BUTTON_B;
        break;
    case SHOT_ARROW:
    case SHOT_YL_ARROW: {
        /* The draw so far, of the special attributes' first: B goes on until it's enough. */
        float draw, full = *(float *)ft->special_attributes;
        memcpy(&draw, &ft->state_var.state_var2, sizeof(draw));
        if (shot.charge != 2 && draw < (shot.charge ? full * .5f : full) &&
            (state == BOW_START || state == BOW_LOOP || state == BOW_AIR_START || state == BOW_AIR_LOOP))
            ft->cpu.held |= PAD_BUTTON_B;
        break;
    }
    case SHOT_EGG:
        ft->cpu.lstickX = shot.lean * dir;
        if (shot.held < shot.hold) ft->cpu.held |= PAD_BUTTON_B;
        break;
    }
}
static int ThrowState(int state) { return state >= ASID_LIGHTTHROWF && state <= ASID_HEAVYTHROWLW4; }
static int ShotGroundReady(FighterData *ft) {
    return ft->state_id == ASID_WAIT || OutOfHitstun(ft) ||
        (ft->state_id == ASID_LANDING && ft->TM.state_frame > 4 && ft->TM.state_frame > ft->attr.normal_landing_lag);
}
/* Up to you once you're out of reach, and no nearer. Never off the stage. */
static int WalkUp(FighterData *player, FighterData *ft, int dir) {
    float reach = ShotReach(shot.type, shot.air, shot.charge, shot.soft), left, right;
    float x = ft->phys.pos.X, away = fabs(player->phys.pos.X - x);
    GroundEdges(&left, &right);
    int room = dir < 0 ? x > left + SPOT_EDGE : x < right - SPOT_EDGE;
    shot.walking = room && away > reach + (shot.walking ? 0 : SHOT_WALK_SLACK);
    if (shot.walking) ft->cpu.lstickX = SHOT_WALK * dir;
    return shot.walking;
}
/* One think of a cycle. Returns 1 on the think its shot is done and it can act
 * again, having picked nothing yet for the next. */
static int ShotThink(FighterData *player, FighterData *ft) {
    int state = ft->state_id, airborne = ft->phys.air_state == 1;
    int dir = player->phys.pos.X < ft->phys.pos.X ? -1 : 1;
    if (shot.type < 0) PickShot(ft);
    if (shot.type < 0) return 0;
    const ShotType *s = &shot_types[shot.type];
    if (state >= SHOT_FIRST_SPECIAL || ThrowState(state)) {
        if (shot.press) shot.out = 1;
        shot.press = 0;
        if (shot.out) HoldShot(ft, dir);
        return 0;
    }
    if (shot.dropping) {
        if (airborne || ++shot.dropping > SAMUS_DROP_LIMIT) shot.dropping = 0;
        else ft->cpu.lstickY = -127;
        return 0;
    }
    if (airborne) {
        int fits;
        if (shot.out || !shot.air || !SamusCanShoot(state)) return 0;
        if (shot.press) {
            if (++shot.press > 2) shot.press = 0; /* It didn't take: a think with nothing held, then again. */
            return 0;
        }
        if (PlanPress(ft, shot.type, ft->phys.pos.Y - FloorBelow(ft->phys.pos.X), ft->phys.self_vel.Y, &fits)) return 0;
        if (s->move == SHOT_NEUTRAL && ft->facing_direction * dir < 0 && !shot.turned) {
            shot.turned = 1;
            ft->cpu.lstickX = 80 * dir;
            return 0;
        }
        PressShot(player, ft, dir);
        return 0;
    }
    shot.turned = 0;
    if (state == ASID_KNEEBEND) {
        if (shot.full_hop) ft->cpu.held |= PAD_BUTTON_Y;
        return 0;
    }
    if (state >= ASID_WALKSLOW && state <= ASID_WALKFAST) {
        WalkUp(player, ft, dir);
        return 0;
    }
    if (!ShotGroundReady(ft)) return 0;
    if (shot.out) {
        shot.out = 0;
        /* A pull's cycle goes on to its throw, and a recovery's (its delay's 0) to its shot. */
        if (shot.wait && (s->move != SHOT_THROW || !ft->item_held)) {
            ClearShot();
            return 1;
        }
    }
    if (shot.press) { /* Refused: a think with nothing held, then again. */
        shot.press = 0;
        return 0;
    }
    if (OnPlatform(ft) && !OnPlatform(player)) {
        shot.dropping = 1;
        ft->cpu.lstickY = -127;
        return 0;
    }
    /* Whatever's in its hand is thrown, so another shot's leftover goes too. */
    if (s->move == SHOT_THROW && !ft->item_held) {
        if (shot.turnip == TM_PS_TURNIP_SWORD) ClearSwords(player, ft);
        SetPull(ft);
        ft->cpu.held |= PAD_BUTTON_B;
        ft->cpu.lstickY = -127;
        shot.press = 1;
        return 0;
    }
    if (ft->item_held) SetFace(ft);
    if (WalkUp(player, ft, dir)) return 0;
    if (ft->facing_direction * dir < 0) {
        ft->cpu.lstickX = SHOT_TILT * dir;
        return 0;
    }
    if (s->move == SHOT_SIDE && BoomerangOut(ft)) return 0;
    if (shot.wait < 0) shot.wait = SamusFireDelay();
    if (shot.wait > 0) { --shot.wait; return 0; }
    shot.wait = -1;
    if (shot.air) {
        /* Under a platform its hop would land on, it's shot from the ground. */
        shot.full_hop = NeedsFullHop(ft, shot.type);
        if (PlatformOver(ft->phys.pos.X, 0, ShotHopReach(ft, shot.full_hop), 0, 0)) shot.air = 0;
    }
    if (ft->item_held) {
        /* A with the stick: flicked is the smash throw the C-stick does, tilted
         * the soft one. L too, or a Beam Sword swings instead. */
        ft->cpu.held |= PAD_BUTTON_A | PAD_TRIGGER_L;
        ft->cpu.lstickX = (shot.soft ? SHOT_TILT : 127) * dir;
        shot.press = 1;
    } else if (shot.air) {
        ft->cpu.held |= PAD_BUTTON_Y;
    } else PressShot(player, ft, dir);
    return 0;
}
/* CPU Vulnerability's delay is over: straight to its next shot, with nothing
 * more from an airtime it was hit in. */
static void ShotRecovered(FighterData *ft) {
    PickShot(ft);
    shot.wait = 0;
    shot.out = ft->phys.air_state == 1;
}
#endif
