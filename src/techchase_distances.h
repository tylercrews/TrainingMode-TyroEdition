#ifndef TM_TECHCHASE_DISTANCES_H
#define TM_TECHCHASE_DISTANCES_H
/* Techchase Distances (T13): where a knocked down fighter can end up, drawn
 * from the moment it lands. A line along the floor from where its left roll
 * stops to where its right one does, with a tick across it (up and down) at
 * each end and where it lies, its in-place option. A tech's ticks are the tech
 * rolls' and tech in place; a missed tech's are the getup rolls' and the getup
 * stand or attack, with its getup attack's hit spheres around it, the first
 * hit bright and the later ones faint, so they show which side hits first, and
 * a ^ (face up) or v (face down) above them, since which way it lies decides
 * that, until it gets up some other way (the stand or a roll). It's all from
 * where the landing's knockback slide stops (TCD_Slide),
 * since the slide carries on through a tech and a getup.
 * techchase_distances_game.c draws it; the table comes from
 * scripts/techchase_distances.py. */

/* A getup attack's hitbox on one frame, in TCD_UNIT fixed point: how far
 * forward of the fighter's feet (facing right) and up, and its radius; its
 * script frame, and its hitbox id with TCD_FAINT for a later hit's. */
typedef struct TCDSphere {
    s16 z, y, r;
    u8 frame, flags;
} TCDSphere;
#define TCD_UNIT 64
#define TCD_ID 7
#define TCD_FAINT 8
/* A character's rolls, as sizes in the way they go (forward is the way it
 * faces), and its getup attacks. */
typedef struct TCDChar {
    float tech[2];     /* PassiveStandF's and PassiveStandB's. */
    float getup[2][2]; /* [face up, face down]: DownFoward's and DownBack's. */
    u16 spheres[2][2]; /* [face up, face down]: its DownAttack's first sphere in TCD_Spheres, and how many. */
    u8 bound_air[2][2]; /* [face up, face down]: the frames DownBound's script calls it airborne, from the first to before the second. */
} TCDChar;
#include "techchase_distances_data.h"

static inline bool TCD_Cast(int kind) { return kind >= 0 && kind <= FTKIND_ROY; }
/* How many frames the fighter's been in its state, 0 on the first. Training
 * Mode's TM.state_frame is in m-ex's addition to FighterData, past the end of
 * vanilla's (0x23EC bytes), so the Gecko code (TCD_VANILLA) counts the
 * animation's frame (state.frame, the state frame Slippi's replays record):
 * in these states both start at 0, go up 1 a frame and stop in hitlag. */
#ifdef TCD_VANILLA
#define TCD_StateFrame(ft) ((int)(ft)->state.frame)
#else
#define TCD_StateFrame(ft) ((ft)->TM.state_frame)
#endif
/* The Down states, DownBoundU to DownSpotD: eight face up, then the same
 * eight face down. */
#define TCD_DOWN_STATES 8
enum { TCD_BOUND, TCD_WAIT, TCD_DAMAGE, TCD_STAND, TCD_ATTACK, TCD_FORWARD, TCD_BACK, TCD_SPOT };
/* Lying there: landed (DownBound), waiting, hit (DownDamage) or jab reset (DownSpot). */
static inline bool TCD_Lying(int state) {
    if (state < ASID_DOWNBOUNDU || state > ASID_DOWNSPOTD) return false;
    int sub = (state - ASID_DOWNBOUNDU) % TCD_DOWN_STATES;
    return sub == TCD_BOUND || sub == TCD_WAIT || sub == TCD_DAMAGE || sub == TCD_SPOT;
}
/* Landed (the missed tech's bounce). */
static inline bool TCD_Bound(int state) { return state == ASID_DOWNBOUNDU || state == ASID_DOWNBOUNDD; }
/* Getting up: the stand, the attack or a roll. */
static inline bool TCD_Getup(int state) { return state >= ASID_DOWNBOUNDU && state <= ASID_DOWNSPOTD && !TCD_Lying(state); }
static inline int TCD_Face(int state) { return state >= ASID_DOWNBOUNDD; }
/* A tech: in place (Passive), or a roll (PassiveStandF, PassiveStandB). */
static inline bool TCD_Tech(int state) { return state >= ASID_PASSIVE && state <= ASID_PASSIVESTANDB; }

/* An enabled floor line's ends, left first, from the live collision, or 0. */
static inline const CollLineDesc *TCD_Line(int i, Vec2 *a, Vec2 *b) {
    CollDataStage *stage = *stc_colldata;
    CollLine *lines = *stc_collline;
    CollVert *verts = *stc_collvert;
    if (!stage || !lines || !verts || i < 0 || i >= stage->line_num) return 0;
    const CollLineDesc *line = lines[i].desc;
    if (!line || !line->is_floor || line->disabled || line->vert_prev < 0 || line->vert_next < 0 ||
        line->vert_prev >= stage->vert_num || line->vert_next >= stage->vert_num || !GrColl_CheckIfLineEnabled(i))
        return 0;
    *a = verts[line->vert_prev].pos_curr;
    *b = verts[line->vert_next].pos_curr;
    if (a->X > b->X) {
        Vec2 swap = *a;
        *a = *b;
        *b = swap;
    }
    return b->X - a->X >= 0.01f ? line : 0;
}
/* The floor line that floor line i (line) goes on into at its end `end` going
 * dir (1 right): its line_next or line_prev, if that's a floor line starting
 * there; or -1, the floor's end. */
static inline int TCD_Next(const CollLineDesc *line, Vec2 end, int dir) {
    int ids[2] = {line->line_next, line->line_prev};
    for (int k = 0; k < 2; ++k) {
        Vec2 a, b;
        if (!TCD_Line(ids[k], &a, &b)) continue;
        Vec2 start = dir > 0 ? a : b;
        float dx = start.X - end.X, dy = start.Y - end.Y;
        if (dx < 0.01f && dx > -0.01f && dy < 0.01f && dy > -0.01f) return ids[k];
    }
    return -1;
}
#define TCD_PATH 16 /* The most points one way's path keeps: its start, the floor's corners, its end. */
/* A roll's path: d along the floor from x on floor line `line` going dir (1
 * right), on into the floor lines it connects to and stopping at the floor's
 * end (EnvironmentCollision_StopAtLedge), as the game moves it along the
 * slopes. Its points go in path: where it starts (on the floor under x), each
 * corner it passes and where it stops; the count is returned, and the floor
 * line it stops on goes in end_line (if given). Off any floor line (no line,
 * or one that's gone), it's flat at y. */
static inline int TCD_Walk(int line, float x, float y, float d, int dir, Vec2 *path, int *end_line) {
    Vec2 a, b;
    const CollLineDesc *desc = TCD_Line(line, &a, &b);
    int n = 0;
    if (end_line) *end_line = line;
    if (!desc) {
        path[n++] = (Vec2){x, y};
        path[n++] = (Vec2){x + dir * d, y};
        return n;
    }
    if (x < a.X) x = a.X;
    if (x > b.X) x = b.X;
    y = a.Y + (b.Y - a.Y) * (x - a.X) / (b.X - a.X);
    path[n++] = (Vec2){x, y};
    while (n < TCD_PATH) {
        Vec2 end = dir > 0 ? b : a;
        float dx = end.X - x, dy = end.Y - y, length = sqrtf(dx * dx + dy * dy);
        if (length >= d) {
            float t = length > 0 ? d / length : 0;
            path[n++] = (Vec2){x + dx * t, y + dy * t};
            break;
        }
        d -= length;
        x = end.X;
        y = end.Y;
        if (length > 0) path[n++] = end; /* Starting on the corner adds none. */
        int next = TCD_Next(desc, end, dir);
        if (next < 0 || !(desc = TCD_Line(next, &a, &b))) break; /* The ledge: it stops there. */
        if (end_line) *end_line = next;
    }
    return n;
}

#define TCD_SLIDE_FRAMES 600 /* More than any slide lasts. */
/* How far the knockback still slides the fighter along the floor after this
 * frame, the way it goes in dir (1 right), as the game's physics (fighter.c)
 * slows it each frame: on the ground, its ground speed (phys 0xF0, which the
 * first frame there takes from the knockback's x) by its ground friction times
 * the floor's (Stage_GetGroundFrictionMultiplier) and ftCommonData's 0x200; on
 * the frames DownBound's script calls it airborne, the knockback by the common
 * decay (kb_frameDecay). It's the same slide whatever the fighter does next: a
 * tech or a getup only adds its own movement to it. */
static inline float TCD_Slide(const FighterData *ft, int *dir) {
    const Vec3 *kb = &ft->phys.kb_vel;
    float ground = ft->phys.self_vel_ground.Y; /* MexTK's name; the decomp's xF0_ground_kb_vel. */
    float speed = sqrtf(kb->X * kb->X + kb->Y * kb->Y);
    float along = speed > 0 ? (kb->X < 0 ? -kb->X : kb->X) / speed : 1; /* The share the ground keeps: its x. */
    bool air = ft->phys.air_state;
    *dir = (ground != 0 ? ground : kb->X) < 0 ? -1 : 1;
    if (!air) speed = ground != 0 ? (ground < 0 ? -ground : ground) : speed * along;
    ftCommonData *common = *stc_ftcommon;
    if (speed <= 0 || !common) return 0;
    float friction = ft->attr.ground_friction * Stage_GetGroundFrictionMultiplier((FighterData *)ft) * common->x200;
    const u8 *bounce = TCD_Chars[ft->kind].bound_air[TCD_Face(ft->state_id)];
    bool bouncing = TCD_Bound(ft->state_id);
    float d = 0;
    for (int k = TCD_StateFrame(ft) + 1, i = 0; i < TCD_SLIDE_FRAMES && speed > 0; ++k, ++i) {
        bool next = bouncing && k >= bounce[0] && k < bounce[1];
        if (air && !next) speed *= along; /* Back on the ground. */
        air = next;
        speed -= air ? common->kb_frameDecay : friction;
        if (speed > 0) d += speed;
    }
    return d;
}


/* Where one fighter's lines go. */
typedef struct TCDAnchor {
    GOBJ *fighter;   /* Whose: another fighter in the slot starts over. */
    unsigned serial; /* The savestate restore serial it was placed under. */
    float x, y;      /* Where its slide stops: from where it lies, or landed for a tech. */
    int line;        /* The floor line there. */
    int state;       /* The state it was in last time, and that state's frame (TCD_StateFrame). */
    int frame;
    signed char facing; /* 1 right. */
    u8 kind, face;      /* Its character, and with down, 0 face up or 1 face down. */
    u8 rolls;           /* With down, whose getup rolls are drawn: 0 face up's, 1 face down's. */
    bool down;          /* A missed tech: the getup's distances and attack; else a tech's. */
    bool live;          /* Placed. */
} TCDAnchor;

/* Placed where the fighter's slide stops, walked along the floor from where it
 * is (stopping where the floor ends, which a slide goes off or a roll stops
 * at). A roll out of the bounce is the face-down one, even face up:
 * ftCo_Down_CheckInput takes the face-up rolls only from DownWaitU, and DownBound
 * checks it as its animation ends, so a roll held through the bounce is
 * DownFowardD or DownBackD. Once it lies there (DownWait), they're its face's. */
static inline void TCD_Place(TCDAnchor *a, const FighterData *ft, bool down) {
    int dir;
    float slide = TCD_Slide(ft, &dir);
    Vec2 path[TCD_PATH];
    int n = TCD_Walk(ft->coll_data.ground_index, ft->phys.pos.X, ft->phys.pos.Y, slide, dir, path, &a->line);
    a->x = path[n - 1].X;
    a->y = path[n - 1].Y;
    a->facing = ft->facing_direction < 0 ? -1 : 1;
    a->kind = ft->kind;
    a->face = down ? TCD_Face(ft->state_id) : 0;
    a->rolls = down && (a->face || TCD_Bound(ft->state_id));
    a->down = down;
    a->live = true;
}
/* Follow one fighter. It's placed from where it lies on every frame it's down
 * (landed, waiting, hit or jab reset: DownDamage and DownSpot can move it),
 * and stays where it was through the getup that follows, which draws the rolls
 * of the roll it's doing once it's rolling. A tech is placed on its first
 * frame (TCD_StateFrame 0), from where it landed, before the roll moves it, and
 * stays there through it; a tech first seen later (turned on mid-roll,
 * a savestate) isn't drawn. Anything else forgets it, so it's gone once the
 * option ends, the fighter's hit out of it or it leaves the ground. The bounce
 * after a missed tech doesn't count as leaving it: the game flags most of
 * DownBound airborne (from its frame 1 to 4 until frame 21), but only the model
 * bounces, and the fighter stays on the floor, sliding along it, so it's still
 * followed. It only reads the fighter as it is, so running it twice in a
 * frame, or while paused, changes nothing. */
static inline bool TCD_Track(TCDAnchor *a, GOBJ *fighter, unsigned serial) {
    FighterData *ft = fighter->userdata;
    if (a->fighter != fighter || a->serial != serial) a->live = false;
    a->fighter = fighter;
    a->serial = serial;
    int state = ft->state_id, frame = TCD_StateFrame(ft), last = a->state, last_frame = a->frame;
    a->state = state;
    a->frame = frame;
    if (!TCD_Cast(ft->kind) || ft->flags.dead || (ft->phys.air_state && !TCD_Bound(state))) return a->live = false;
    if (TCD_Lying(state)) {
        TCD_Place(a, ft, true);
        return true;
    }
    bool same = last == state && frame >= last_frame; /* The same state as last time, not a new one. */
    if (TCD_Getup(state)) {
        a->live = a->live && a->down && (TCD_Lying(last) || same);
        int sub = (state - ASID_DOWNBOUNDU) % TCD_DOWN_STATES;
        if (sub == TCD_FORWARD || sub == TCD_BACK) a->rolls = TCD_Face(state);
        return a->live;
    }
    if (!TCD_Tech(state)) return a->live = false;
    if (a->live && !a->down && same) return true;
    if (frame != 0) return a->live = false;
    TCD_Place(a, ft, false);
    return true;
}
static inline void TCD_Clear(TCDAnchor *a) {
    a->fighter = 0;
    a->live = false;
}

/* How far each way the anchor's rolls go, left then right. */
static inline void TCD_Reach(const TCDAnchor *a, float *left, float *right) {
    const TCDChar *c = &TCD_Chars[a->kind];
    const float *rolls = a->down ? c->getup[a->rolls] : c->tech;
    *right = a->facing > 0 ? rolls[0] : rolls[1];
    *left = a->facing > 0 ? rolls[1] : rolls[0];
}
/* Getting up some other way than the getup attack: the stand or a roll. */
static inline bool TCD_Not_Attack(int state) {
    return TCD_Getup(state) && (state - ASID_DOWNBOUNDU) % TCD_DOWN_STATES != TCD_ATTACK;
}
/* The getup attack's spheres for a missed tech: where they start in
 * TCD_Spheres and how many, or 0. Once it's getting up some other way (the
 * anchor's state, the one it's drawn in), they're gone, and the ^ or v above
 * them with them: they'd only be in the way. */
static inline int TCD_Spheres_Of(const TCDAnchor *a, const TCDSphere **first) {
    if (!a->down || TCD_Not_Attack(a->state)) return 0;
    const u16 *span = TCD_Chars[a->kind].spheres[a->face];
    *first = &TCD_Spheres[span[0]];
    return span[1];
}
/* How high above the feet the getup attack's spheres reach. */
static inline float TCD_Top(const TCDSphere *s, int count) {
    int top = 0;
    for (int i = 0; i < count; ++i)
        if (s[i].y + s[i].r > top) top = s[i].y + s[i].r;
    return (float)top / TCD_UNIT;
}
/* Whether sphere s and the next are one hitbox on consecutive frames, so a
 * capsule joins them. */
static inline bool TCD_Joined(const TCDSphere *s, const TCDSphere *next) {
    return (s->flags & TCD_ID) == (next->flags & TCD_ID) && next->frame == s->frame + 1;
}

#define TCD_TICK 2.5f        /* How far each tick reaches above the line, and below it. */
#define TCD_MARK_GAP 2.f     /* The ^ or v's gap above the getup attack's spheres. */
#define TCD_MARK_WIDTH 2.5f  /* Half its width. */
#define TCD_MARK_HEIGHT 1.75f
/* The anchor's line, ticks and (down) mark as GX_LINES vertex pairs to vertex
 * (if any), in color; the count is returned either way. */
static inline int TCD_Emit(const TCDAnchor *a, void (*vertex)(float x, float y, GXColor color), GXColor color) {
    Vec2 sides[2][TCD_PATH];
    int counts[2], n = 0;
    float reach[2];
    TCD_Reach(a, &reach[0], &reach[1]);
    for (int side = 0; side < 2; ++side) counts[side] = TCD_Walk(a->line, a->x, a->y, reach[side], side ? 1 : -1, sides[side], 0);
    for (int side = 0; side < 2; ++side)
        for (int i = 1; i < counts[side]; ++i, n += 2)
            if (vertex) {
                vertex(sides[side][i - 1].X, sides[side][i - 1].Y, color);
                vertex(sides[side][i].X, sides[side][i].Y, color);
            }
    /* The ticks: each roll's end, and the start (both sides start under x). */
    const Vec2 ticks[3] = {sides[0][counts[0] - 1], sides[0][0], sides[1][counts[1] - 1]};
    for (int i = 0; i < 3; ++i, n += 2)
        if (vertex) {
            vertex(ticks[i].X, ticks[i].Y - TCD_TICK, color);
            vertex(ticks[i].X, ticks[i].Y + TCD_TICK, color);
        }
    const TCDSphere *spheres;
    int count = TCD_Spheres_Of(a, &spheres);
    if (count) {
        float x = a->x, low = a->y + TCD_Top(spheres, count) + TCD_MARK_GAP, high = low + TCD_MARK_HEIGHT;
        float tip = a->face ? low : high, ends = a->face ? high : low; /* ^ face up, v face down. */
        if (vertex) {
            vertex(x - TCD_MARK_WIDTH, ends, color);
            vertex(x, tip, color);
            vertex(x, tip, color);
            vertex(x + TCD_MARK_WIDTH, ends, color);
        }
        n += 4;
    }
    return n;
}
#endif
