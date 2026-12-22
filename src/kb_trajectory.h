#ifndef TM_KB_TRAJECTORY_H
#define TM_KB_TRAJECTORY_H
/* Knockback Trajectory (T13): where a launched fighter's knockback carries it,
 * as a line from the fighter to where the knockback runs out, worked out again
 * every frame from where the fighter is and how fast it's going. The line is
 * the path of the fighter's ECB bottom, the point that lands. Its first part,
 * magenta, is the knockback it can't act out of (hitstun); the rest, red, is
 * where the knockback keeps carrying it if it doesn't act once it can. If the
 * line meets a floor while the fighter tumbles, that's a knockdown (unless it
 * techs), and an X marks the spot. If the fighter would grab a ledge on the
 * way, the line ends there and a little circle goes around the ledge instead.
 *
 * Everything here is static inline and uses no Training Mode globals: Training
 * Mode's Knockback Trajectory (kb_trajectory_game.c) and the standalone Slippi
 * Gecko code (slippi-gecko-codes/knockback-trajectory) both include it. It
 * reads only vanilla's fighter data, and calls only sqrtf,
 * GrColl_RaycastMultiple (mpCheckMultiple), GrColl_SearchLedgeLeft and Right,
 * GrColl_GetGroundLineEndLeft and Right, Fighter_GetCurrentAnimLength and
 * Fighter_GetSubcharGObj, which the Gecko code defines as their addresses.
 *
 * How DI works (ftCo_Damage.c). A hit doesn't launch a fighter straight away:
 * hitlag freezes both fighters first, and nothing about the launch is read
 * when the hit connects. During hitlag, each fresh push of the control stick
 * at least PlCo 0x4B0 (0.7) out, within PlCo 0x4B4 (4) frames of moving it,
 * nudges the fighter PlCo 0x4B8 (6) units times the stick (SDI,
 * ftCo_Damage_OnEveryHitlag). On the frame hitlag ends
 * (ftCo_Damage_OnExitHitlag), three things happen, all from the sticks as
 * they're held on that frame:
 * - ASDI: the fighter moves PlCo 0x4BC (3) units times the C-stick if it's
 *   pushed (ftCo_800DF608), else times the control stick if that's at least
 *   0.7 out.
 * - DI (ftCo_8008E5A4): the knockback's direction turns toward the side the
 *   control stick is held, by PlCo 0x1A8 (18) degrees times the square of how
 *   far the stick reaches across the launch (the cross product of the stick
 *   and the launch, over the launch's length, squared, with the cross
 *   product's sign). Straight across, all the way out, turns it the full 18
 *   degrees; all the way out at 45 degrees to the launch, half that; along the
 *   launch, toward it or away, not at all. DI never changes how fast the
 *   fighter is launched, only which way.
 * - Holding L or R scales the knockback by PlCo 0x1AC, 1.0 in vanilla, so it
 *   does nothing.
 * So what matters is the stick on hitlag's last frame, not the one when the
 * hit lands, and once hitlag is over the game has already turned the
 * knockback. That's when the line starts: it reads the knockback and position
 * the DI and ASDI left (phys.kb_vel, phys.pos), and doesn't read the sticks.
 * During hitlag there's no line.
 *
 * The flight, frame by frame, as the game runs it with no input (fighter.c's
 * Fighter_procUpdate and the damage states' physics):
 * - Gravity pulls the fighter's own speed down by attr.gravity, to at most
 *   attr.terminal_velocity (ft_80084EEC in hitstun, ft_80084DB0 after it,
 *   which only adds a fast fall the stick would ask for), and its own sideways
 *   speed slows by attr.aerial_friction (8007CE94).
 * - The knockback slows by PlCo 0x204 (kb_frameDecay, 0.051) along its own
 *   direction, and once it's slower than that it's gone: there the line ends.
 * - The fighter moves by both.
 * - Hitstun counts down in the animation proc (ftCo_8008F744), before the
 *   IASA reads the stick, so a fighter with hitstun h left can act on frame
 *   ceil(h) from now. The moves of the frames before that are magenta.
 *
 * Landing and bouncing (each frame's move tested with the game's line check,
 * mpCheckMultiple, from the live ECB's points: the bottom against floors going
 * down, the top against ceilings going up, the leading side against walls):
 * - A tumbling fighter (DamageFly, DamageFall and FlyReflect: knockback of 80
 *   or more, which DamageFly needs, or a throw that forces it) that meets a
 *   floor techs if it pressed, else bounces into DownBound: a knockdown
 *   (ftCo_80090184, ftCo_80090984). The X goes there.
 * - One that isn't tumbling only lands: the damage states knock down only at
 *   PlCo 0x1E0 (5.0) of knockback speed (ftCo_Damage_Coll), and nothing under
 *   80 knockback launches faster than 2.4. The line ends on the floor, with
 *   no X.
 * - In DamageFly and FlyReflect, hitting a wall or ceiling with the knockback
 *   going into it faster than PlCo 0x1B0 (1.0) bounces off it (FlyReflect,
 *   ftCo_800C17CC): the fighter's speed and knockback together, mirrored
 *   across the surface, times PlCo 0x1BC (0.8), become its knockback, and its
 *   own speed stops. It doesn't bounce off the same kind of surface twice in a
 *   row (the damage state's byte 0x19, hit_env_kind). The line follows the
 *   bounce. Anything else that meets a wall or ceiling stops against it, and
 *   the line ends there (unless it slides down a wall into a ledge grab).
 * - Past a blast zone it's KO'd, and the line ends at the blast zone.
 *
 * Grabbing a ledge. The damage states never look for one (ftCo_Damage_Coll,
 * ftCo_DamageFly_Coll, ftCo_FlyReflect_Coll), in hitstun or not. DamageFall
 * and Fall do, and the game goes to them by itself, in the animation proc:
 * - DamageFlyRoll as soon as hitstun is over (ftCo_DamageFlyRoll_Anim).
 * - The others once hitstun is over and their animation has ended too
 *   (ftCo_DamageFly_Anim, which FlyReflect's calls, and ftCo_Damage_Anim). A
 *   DamageFly animation is 29 to 60 frames, DamageFlyTop's 60 to 84, so after
 *   a light hit that can be well after hitstun.
 * From that frame it doesn't bounce off walls either, and each frame that
 * moves down (never level or up) looks for a ledge on the side it faces with
 * the grab box, swept over the move: the game's own search (mpColl_80044164
 * and mpColl_800443C4), run on a copy of the fighter's collision data. A
 * fighter keeps the facing it was launched with, and a bounce turns it the way
 * it flies off. The ledge has to be free (ft_80082E3C), and the timer since its
 * last ledge grab run out (ledge_cooldown). Holding the stick down refuses the
 * grab (ftCliffCommon_80081298), so the circle, like the rest, is for no input.
 * A fighter stopped by a wall keeps falling along it, and can still grab the
 * ledge over it, so that's followed too, but only drawn if it grabs.
 *
 * The ECB is taken as it is now for the whole flight; the game reshapes it
 * from the animation every frame, so a landing far ahead can be a little off,
 * and gets closer as it comes. */

#define KBT_FRAMES 300 /* Frames followed at most: knockback K lasts about 0.59 K frames. */
#define KBT_X 3.f      /* Half the X's width, and the circle's radius. */
#define KBT_CIRCLE 12  /* The circle's sides. */

/* The damage state's byte that says which surface the fighter last bounced
 * off (the decomp's mv.co.damage.x19, ftCo_Surface). */
enum { KBT_SURFACE_NONE, KBT_SURFACE_LEFT_WALL, KBT_SURFACE_RIGHT_WALL, KBT_SURFACE_CEILING };

typedef struct KBTPath {
    Vec2 points[KBT_FRAMES + 1]; /* The ECB bottom now, then after each frame's move. */
    int count;                   /* Points. */
    int stun;                    /* Moves it can't act out of: segment i, points[i] to points[i + 1], is frame i + 1's. */
    bool knockdown;              /* It ends on a floor while tumbling: an X at the last point. */
    bool ledge;                  /* It ends grabbing a ledge: a circle around it, at ledge_at. */
    Vec2 ledge_at;
} KBTPath;

/* The states the line is drawn in: the damage states, tumble and the bounces,
 * and Fall, which a damage animation that ends before its knockback does goes
 * to (ftCo_Damage_Anim), still carried by it. The damage animations end only
 * once hitstun has, so Fall and DamageFall have none left. */
static inline bool KBT_Launched(int state) {
    return (state >= ASID_DAMAGEHI1 && state <= ASID_DAMAGEFLYROLL) || state == ASID_DAMAGEFALL ||
           state == ASID_FLYREFLECTWALL || state == ASID_FLYREFLECTCEIL ||
           (state >= ASID_FALL && state <= ASID_FALLAERIALB);
}
/* The ones that tumble, whose landing is a knockdown. */
static inline bool KBT_Tumbles(int state) {
    return (state >= ASID_DAMAGEFLYHI && state <= ASID_DAMAGEFLYROLL) || state == ASID_DAMAGEFALL ||
           state == ASID_FLYREFLECTWALL || state == ASID_FLYREFLECTCEIL;
}
/* The ones that bounce off walls and ceilings (DamageFly_Coll, FlyReflect_Coll). */
static inline bool KBT_Bounces(int state) {
    return (state >= ASID_DAMAGEFLYHI && state <= ASID_DAMAGEFLYROLL) || state == ASID_FLYREFLECTWALL ||
           state == ASID_FLYREFLECTCEIL;
}
/* The ones whose state variables are the damage state's (FtDamage). */
static inline bool KBT_Damage(int state) {
    return (state >= ASID_DAMAGEHI1 && state <= ASID_DAMAGEFLYROLL) || state == ASID_FLYREFLECTWALL ||
           state == ASID_FLYREFLECTCEIL;
}

/* Frames from now until the fighter can act out of hitstun (0 if it already can). */
static inline int KBT_Hitstun(const FighterData *ft) {
    if (!ft->flags.hitstun || !KBT_Damage(ft->state_id)) return 0;
    float left = ((const FtDamage *)&ft->state_var)->hitstun;
    if (left <= 0) return 0;
    int frames = (int)left;
    return frames < left ? frames + 1 : frames;
}

/* The first frame from now it looks for ledges on, from when it can act: the
 * one it goes to DamageFall or Fall on, if it isn't there already. */
static inline int KBT_LedgeFrame(const FighterData *ft, int act) {
    if (!KBT_Damage(ft->state_id)) return 1;
    if (act < 1) act = 1;
    if (ft->state_id == ASID_DAMAGEFLYROLL) return act;
    if (!(ft->state.rate > 0)) return KBT_FRAMES + 1;
    float left = (Fighter_GetCurrentAnimLength(ft->fighter) - ft->state.frame) / ft->state.rate;
    if (left > KBT_FRAMES) return KBT_FRAMES + 1;
    int frames = (int)left;
    if (frames < left) ++frames;
    return frames > act ? frames : act;
}

/* How long the animation of a bounce off a wall is (WallDamage), by the
 * fighter's kind, which the game only has once it's bounced. One off a ceiling
 * is 8 at most, and hitstun outlasts it. */
#define KBT_CEILING_FRAMES 8
static inline int KBT_WallFrames(unsigned kind) {
    static const u8 frames[] = {40, 40, 50, 50, 30, 50, 40, 40, 40, 42, 40, 40, 30, 50, /* Mario to Samus. */
                                50, 30, 31, 40, 50, 42, 40, 40, 40, 30, 40, 50, 50}; /* Yoshi to Roy. */
    return kind < sizeof(frames) ? frames[kind] : 40;
}

/* Whether another fighter hangs from the ledge at `at`, facing the same way. */
static inline bool KBT_LedgeTaken(const FighterData *ft, bool right, Vec3 at) {
    for (int i = 0; i < 12; ++i) {
        GOBJ *gobj = Fighter_GetSubcharGObj(i >> 1, i & 1);
        const FighterData *other = gobj ? gobj->userdata : 0;
        if (!other || other == ft || !other->flags.x221d_8 || (other->facing_direction > 0) != right) continue;
        Vec3 held;
        if (right) GrColl_GetGroundLineEndLeft(other->state_var.state_var1, &held);
        else GrColl_GetGroundLineEndRight(other->state_var.state_var1, &held);
        if (held.X == at.X && held.Y == at.Y) return true;
    }
    return false;
}

/* The ledge it grabs moving down from `from` to `to`, facing right or left, into at. */
static inline bool KBT_Ledge(const FighterData *ft, Vec2 from, Vec2 to, bool right, Vec2 *at) {
    CollData coll = ft->coll_data;
    coll.topN_Curr.X = to.X, coll.topN_Curr.Y = to.Y;
    coll.topN_CurrCorrect.X = from.X, coll.topN_CurrCorrect.Y = from.Y; /* 0x10, the decomp's prev_pos. */
    int line;
    Vec3 end;
    if (right) {
        if (!GrColl_SearchLedgeLeft(&coll, &line)) return false;
        GrColl_GetGroundLineEndLeft(line, &end);
    } else {
        if (!GrColl_SearchLedgeRight(&coll, &line)) return false;
        GrColl_GetGroundLineEndRight(line, &end);
    }
    if (KBT_LedgeTaken(ft, right, end)) return false;
    *at = (Vec2){end.X, end.Y};
    return true;
}

/* Where the ECB point at `from` first meets a line of the kinds in `checks`
 * moving by d this frame, as the share t of the move it gets through, or 0. */
static inline bool KBT_Cast(Vec2 from, Vec2 d, float length, int checks, float *t, Vec3 *normal) {
    Vec3 at;
    if (!GrColl_RaycastMultiple(from.X, from.Y, from.X + d.X, from.Y + d.Y, &at, 0, 0, normal, checks, -1, -1))
        return false;
    float dx = at.X - from.X, dy = at.Y - from.Y;
    *t = sqrtf(dx * dx + dy * dy) / length;
    if (*t > 1) *t = 1;
    return true;
}

/* How far into the move from p by d it crosses a blast zone (0 to 1), or 2 if it doesn't. */
static inline float KBT_BlastZone(Vec2 p, Vec2 d) {
    float t = 2, edge[4] = {stc_stage->blastzoneLeft, stc_stage->blastzoneRight, stc_stage->blastzoneBottom,
                            stc_stage->blastzoneTop};
    float from[4] = {p.X, p.X, p.Y, p.Y}, by[4] = {d.X, d.X, d.Y, d.Y};
    for (int i = 0; i < 4; ++i) {
        float to = from[i] + by[i];
        bool out = i == 0 || i == 2 ? to < edge[i] : to > edge[i];
        if (out && by[i] != 0) {
            float at = (edge[i] - from[i]) / by[i];
            if (at < 0) at = 0;
            if (at < t) t = at;
        }
    }
    return t;
}

/* A launched fighter's flight, into path. False, and nothing to draw, for a
 * fighter that isn't flying with knockback after hitlag. */
static inline bool KBT_Plan(const FighterData *ft, KBTPath *path) {
    path->count = path->stun = 0;
    path->knockdown = path->ledge = false;
    int state = ft->state_id;
    if (ft->flags.dead || !ft->phys.air_state || !KBT_Launched(state)) return false;
    if (ft->flags.freeze || ft->flags.hitlag || ft->dmg.hitlag_frames > 0) return false; /* Before the DI. */
    ftCommonData *common = *stc_ftcommon;
    if (!common || (!ft->phys.kb_vel.X && !ft->phys.kb_vel.Y)) return false;
    const CollData *coll = &ft->coll_data;
    Vec2 bottom = coll->ecbCurr_bot, top = coll->ecbCurr_top, left = coll->ecbCurr_left, right = coll->ecbCurr_right;
    Vec2 p = {ft->phys.pos.X, ft->phys.pos.Y};
    float vx = ft->phys.self_vel.X, vy = ft->phys.self_vel.Y;
    float kx = ft->phys.kb_vel.X, ky = ft->phys.kb_vel.Y;
    float gravity = ft->attr.gravity, fall = ft->attr.terminal_velocity, friction = ft->attr.aerial_friction;
    float decay = common->kb_frameDecay, bounce = common->x1b0, keep = common->kb_bounceDecay;
    if (friction < 0) friction = -friction;
    bool tumbles = KBT_Tumbles(state), bounces = KBT_Bounces(state);
    int surface = KBT_Damage(state) ? ((const FtDamage *)&ft->state_var)->hit_env_kind : KBT_SURFACE_NONE;
    int act = KBT_Hitstun(ft); /* The frame it can act on. */
    path->stun = act > 1 ? act - 1 : 0;
    int grab = KBT_LedgeFrame(ft, act), cooldown = ft->ledge_cooldown;
    bool faces_right = ft->facing_direction > 0;
    int stopped = 0; /* The points up to the wall it's sliding down, or 0. */
    path->points[path->count++] = (Vec2){p.X + bottom.X, p.Y + bottom.Y};
    for (int frame = 1; frame <= KBT_FRAMES; ++frame) {
        /* Its own speed: gravity, and the air's friction sideways. */
        vy -= gravity;
        if (vy < -fall) vy = -fall;
        if ((vx < 0 ? -vx : vx) <= friction) vx = 0;
        else vx += vx > 0 ? -friction : friction;
        /* The knockback slows along its own direction, and ends once it's under the decay. */
        float speed = sqrtf(kx * kx + ky * ky);
        if (speed <= 0 || speed < decay) break;
        kx -= decay * kx / speed;
        ky -= decay * ky / speed;
        Vec2 d = {vx + kx, vy + ky}, from = p;
        if (stopped) {
            if (d.Y >= 0) break;
            d.X = 0;
        }
        float length = sqrtf(d.X * d.X + d.Y * d.Y);
        if (length <= 0) { /* Still: the frame's point stays, so each segment is its frame's. */
            Vec2 still = path->points[path->count - 1];
            path->points[path->count++] = still;
            continue;
        }
        /* The first surface the ECB meets on the way. */
        float t = 2, at;
        int hit = KBT_SURFACE_NONE;
        bool floor = false;
        Vec3 normal = {0, 0, 0}, n;
        if (d.Y < 0 && KBT_Cast((Vec2){p.X + bottom.X, p.Y + bottom.Y}, d, length, LINECHECK_FLOOR, &at, &n) && at < t)
            t = at, floor = true, normal = n;
        if (d.Y > 0 && KBT_Cast((Vec2){p.X + top.X, p.Y + top.Y}, d, length, LINECHECK_CEILING, &at, &n) && at < t)
            t = at, floor = false, hit = KBT_SURFACE_CEILING, normal = n;
        if (d.X != 0) {
            Vec2 side = d.X < 0 ? left : right;
            if (KBT_Cast((Vec2){p.X + side.X, p.Y + side.Y}, d, length, LINECHECK_WALLS, &at, &n) && at < t)
                t = at, floor = false, normal = n,
                hit = d.X < 0 ? KBT_SURFACE_LEFT_WALL : KBT_SURFACE_RIGHT_WALL;
        }
        float out = KBT_BlastZone(p, d);
        bool ko = out <= 1 && out < t;
        if (ko) t = out;
        if (t > 1) t = 1;
        p.X += d.X * t;
        p.Y += d.Y * t;
        path->points[path->count++] = (Vec2){p.X + bottom.X, p.Y + bottom.Y};
        if (ko) break;
        if (floor) {
            path->knockdown = tumbles;
            break;
        }
        if (frame >= grab && frame >= cooldown && p.Y < from.Y &&
            KBT_Ledge(ft, from, p, faces_right, &path->ledge_at)) {
            path->ledge = true;
            break;
        }
        if (hit == KBT_SURFACE_NONE) continue;
        bool into = hit == KBT_SURFACE_CEILING ? ky > bounce : hit == KBT_SURFACE_LEFT_WALL ? kx < -bounce : kx > bounce;
        if (!bounces || frame >= grab || !into || surface == hit) { /* It stops against it. */
            if (hit == KBT_SURFACE_CEILING) break;
            stopped = path->count;
            continue;
        }
        /* FlyReflect: its whole speed mirrored across the surface, slowed. */
        float sx = vx + kx, sy = vy + ky, f = (normal.X * sx + normal.Y * sy) * -2.f;
        kx = (sx + normal.X * f) * keep;
        ky = (sy + normal.Y * f) * keep;
        vx = vy = 0;
        surface = hit;
        faces_right = kx >= 0;
        grab = frame + 1 + (hit == KBT_SURFACE_CEILING ? KBT_CEILING_FRAMES : KBT_WallFrames(ft->kind));
        if (grab < act) grab = act;
    }
    if (stopped && !path->ledge) path->count = stopped, path->knockdown = false;
    return path->count >= 2;
}

/* The path's vertices for GX_LINES, through vertex (which may be 0 to only
 * count them), and how many: each frame's move in stun_color while it can't
 * act, then in free_color, and the X, or the circle around the ledge, in the
 * color of the last move. */
static inline int KBT_Emit(const KBTPath *path, void (*vertex)(float x, float y, GXColor color), GXColor stun_color,
                           GXColor free_color) {
    int count = 0;
    for (int i = 0; i + 1 < path->count; ++i) {
        GXColor color = i < path->stun ? stun_color : free_color;
        if (vertex) {
            vertex(path->points[i].X, path->points[i].Y, color);
            vertex(path->points[i + 1].X, path->points[i + 1].Y, color);
        }
        count += 2;
    }
    if (path->knockdown && path->count >= 2) {
        GXColor color = path->count - 2 < path->stun ? stun_color : free_color;
        Vec2 at = path->points[path->count - 1];
        if (vertex) {
            vertex(at.X - KBT_X, at.Y - KBT_X, color);
            vertex(at.X + KBT_X, at.Y + KBT_X, color);
            vertex(at.X - KBT_X, at.Y + KBT_X, color);
            vertex(at.X + KBT_X, at.Y - KBT_X, color);
        }
        count += 4;
    }
    if (path->ledge && path->count >= 2) {
        GXColor color = path->count - 2 < path->stun ? stun_color : free_color;
        float x = KBT_X, y = 0;
        for (int i = 0; vertex && i < KBT_CIRCLE; ++i) { /* Turned 30 degrees a side. */
            float next_x = x * .8660254f - y * .5f, next_y = x * .5f + y * .8660254f;
            vertex(path->ledge_at.X + x, path->ledge_at.Y + y, color);
            vertex(path->ledge_at.X + next_x, path->ledge_at.Y + next_y, color);
            x = next_x, y = next_y;
        }
        count += 2 * KBT_CIRCLE;
    }
    return count;
}

#endif
