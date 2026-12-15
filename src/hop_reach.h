#ifndef TM_HOP_REACH_H
#define TM_HOP_REACH_H
/* Where the Hop Peak Lines go (T12): only where each hop can peak. Each floor's
 * line follows the floor's shape (Yoshi's Story's ramps, Fountain of Dreams'
 * lips, Pokémon Stadium's transformations), raised by the hop's height, and goes
 * past the floor's ends only as far as the fighter drifts out by the hop's peak
 * (HopReach), so the top platform's lines stop a drift past its edges instead of
 * crossing the screen. Nothing is drawn where the hop can't get: inside the
 * stage, or where something solid is in the way up. Each line starts and ends on
 * a dash (Hop_Dashes). Included by jump_lines.h, which uses it on the legal
 * stages only (the others are far bigger); docs/JUMP-LINES.md's "Where the
 * lines go" has the rules, and tests/hop_reach.py mirrors them for the tests.
 *
 * Everything is read from the live collision each draw, so Fountain's platforms
 * and Stadium's transformations are followed. The work (HopLines) is about 6 KB,
 * on the draw's stack (notes/STACK-MEMORY.md); the limits below are twice what
 * any legal stage or Stadium form needs (tests/test_hop_reach.py checks). */
#include "laser_lines.h"
#include "threat_lines.h"

#define HOP_SOLIDS 80     /* Solid lines considered: Stadium's Fire has the most, 37. */
#define HOP_PIECES 64     /* Standable parts of floor lines. */
#define HOP_CHAINS 32     /* Floors: pieces chained end to end. */
#define HOP_LINES 64      /* Both hops' lines over every floor. */
#define HOP_POINTS 320    /* Every floor's and line's points. */
#define HOP_BREAKS 160    /* Where a test's answer can change along one floor. */
#define HOP_TINY .001f
#define HOP_JOIN .05f     /* Floor ends this close meet: Stadium's Fire floor starts .008 from the ledge's. */
#define HOP_ABOVE .1f     /* A floor point is tested this far above itself. */
#define HOP_SHORTEST 2.f  /* A line narrower than this isn't drawn. */
#define HOP_MERGE .5f     /* Flat lines this close in height that overlap are drawn as one. */
#define HOP_RANDALL 0     /* Yoshi's Story's cloud, line 0: it circles the stage, so it gets no lines. */

/* How far a hop drifts out by its peak: standing, the stick held out from the
 * jump's first frame, moved as the game moves a jump (as ThreatLines_Step
 * does): it leaves the ground at jump_h_initial_velocity (the stick's push with
 * no ground speed, held to jump_h_max_velocity, ftCo_800CB110), and its first
 * frame skips gravity and drift; then each frame takes gravity, drifts
 * (ThreatLines_Drift) and moves. Its peak is the last frame it rises. JumpF's
 * end would hold the speed to aerial_drift_max, but no one's still faster than
 * that when it comes before the peak, so that's left out (and with it
 * ThreatChars, for its length; tests/test_hop_reach.py checks). velocity:
 * hop_v_initial_velocity or jump_v_initial_velocity. */
static inline float HopReach(FighterData *ft, float velocity) {
    float vx = ft->attr.jump_h_initial_velocity, vy = velocity;
    if (vx > ft->attr.jump_h_max_velocity) vx = ft->attr.jump_h_max_velocity;
    if (!(vy > 0)) return 0;
    float x = vx;
    for (int k = 2; k < THREAT_FLY_FRAMES; ++k) {
        vy = vy - ft->attr.gravity;
        if (!(vy > 0)) break;
        vx = vx + ThreatLines_Drift(ft, vx, 1);
        x = x + vx;
    }
    return x;
}

typedef struct HopSeg { float x0, y0, x1, y1; } HopSeg; /* Left end first. */
typedef struct HopPiece {
    float x0, y0, x1, y1;
    s16 line;
    u8 platform, used;
} HopPiece;
/* A floor or a line: its points in the pool, its shade (SHADE_DARK over solid
 * ground, SHADE_BASE over platforms, SHADE_LIGHT over the top one), and a line's
 * hop. */
typedef struct HopRun { u16 first, count; u8 shade, hop; } HopRun;
typedef struct HopLines {
    int solids, pieces, floors, lines, points;
    HopSeg solid[HOP_SOLIDS];
    HopPiece piece[HOP_PIECES];
    HopRun floor[HOP_CHAINS], line[HOP_LINES];
    Vec2 point[HOP_POINTS];
} HopLines;

/* Any enabled collision line's ends, left first, read live, and its desc; or 0. */
static inline const CollLineDesc *Hop_Line(int i, Vec2 *a, Vec2 *b) {
    CollDataStage *stage = *stc_colldata;
    CollLine *lines = *stc_collline;
    CollVert *verts = *stc_collvert;
    if (!stage || !lines || !verts || i < 0 || i >= stage->line_num) return 0;
    const CollLineDesc *line = lines[i].desc;
    if (!line || line->disabled || line->vert_prev < 0 || line->vert_next < 0 || line->vert_prev >= stage->vert_num ||
        line->vert_next >= stage->vert_num || !GrColl_CheckIfLineEnabled(i))
        return 0;
    *a = verts[line->vert_prev].pos_curr;
    *b = verts[line->vert_next].pos_curr;
    if (a->X > b->X) {
        Vec2 swap = *a;
        *a = *b;
        *b = swap;
    }
    return line;
}
static inline float Hop_SegY(float x0, float y0, float x1, float y1, float x) {
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0);
}
/* The solid lines that can matter to points from x lo to hi, none lower than
 * y: those with some part over that. One all under it can't be over any of
 * those points, to block one or put one inside, so the tests skip it (most of
 * a stage's underside), which keeps the work small. Into near; returns how
 * many. */
static inline int Hop_Near(const HopLines *w, u8 *near, float lo, float hi, float y) {
    int count = 0;
    for (int i = 0; i < w->solids; ++i) {
        const HopSeg *s = &w->solid[i];
        if (s->x1 >= lo && s->x0 <= hi && (s->y0 > y || s->y1 > y)) near[count++] = i;
    }
    return count;
}
/* Whether (x, y) is inside the stage: an odd number of solid lines over it, of
 * the near ones. */
static inline bool Hop_Inside(const HopLines *w, const u8 *near, int count, float x, float y) {
    bool inside = false;
    for (int i = 0; i < count; ++i) {
        const HopSeg *s = &w->solid[near[i]];
        if (s->x0 <= x && x < s->x1 && Hop_SegY(s->x0, s->y0, s->x1, s->y1, x) > y) inside = !inside;
    }
    return inside;
}
/* Whether a hop from floor height y can peak h over it at x: none of the near
 * solid lines crosses the way up, from HOP_ABOVE over the floor, and the peak
 * isn't inside the stage (Hop_Inside's test, in the same pass). */
static inline bool Hop_Clear(const HopLines *w, const u8 *near, int count, float x, float y, float h) {
    bool inside = false;
    float top = y + h, bottom = y + HOP_ABOVE;
    for (int i = 0; i < count; ++i) {
        const HopSeg *s = &w->solid[near[i]];
        if (!(s->x0 <= x && x < s->x1)) continue;
        float at = Hop_SegY(s->x0, s->y0, s->x1, s->y1, x);
        if (at > top) inside = !inside;
        else if (at > bottom && at < top) return false;
    }
    return !inside;
}
// x into the sorted breaks, if it's strictly between lo and hi.
static inline void Hop_Break(float *breaks, int *count, float x, float lo, float hi) {
    if (!(x > lo && x < hi) || *count >= HOP_BREAKS) return;
    int i = *count;
    for (; i > 0 && breaks[i - 1] > x; --i) breaks[i] = breaks[i - 1];
    breaks[i] = x;
    ++*count;
}
/* Where solid line s crosses the line from (x0, y0) to (x1, y1), raised by up,
 * into the breaks between lo and hi. */
static inline void Hop_Cross(float *breaks, int *count, const HopSeg *s, float x0, float y0, float x1, float y1,
                             float up, float lo, float hi) {
    float l = s->x0 > x0 ? s->x0 : x0, r = s->x1 < x1 ? s->x1 : x1;
    if (!(r > l)) return;
    float dl = Hop_SegY(s->x0, s->y0, s->x1, s->y1, l) - (Hop_SegY(x0, y0, x1, y1, l) + up);
    float dr = Hop_SegY(s->x0, s->y0, s->x1, s->y1, r) - (Hop_SegY(x0, y0, x1, y1, r) + up);
    if ((dl < 0 && dr > 0) || (dl > 0 && dr < 0)) Hop_Break(breaks, count, l + (r - l) * dl / (dl - dr), lo, hi);
}

/* Floor line (a, b)'s standable parts, into the pieces: where the point just
 * above it is outside the stage, which leaves out a floor buried under another
 * (Stadium's base ledges under Grass's slope or Rock's rock). A platform also
 * needs more than SUNK_PLATFORM of air under it: Fountain's sunk ones sit inside
 * the floor's top. The answer can only change where a solid line ends or crosses
 * it. */
static inline void Hop_Pieces(HopLines *w, int line, Vec2 a, Vec2 b, bool platform) {
    float breaks[HOP_BREAKS];
    u8 near[HOP_SOLIDS];
    int count = 0, nears = Hop_Near(w, near, a.X, b.X, (a.Y < b.Y ? a.Y : b.Y) - SUNK_PLATFORM);
    for (int i = 0; i < nears; ++i) {
        const HopSeg *s = &w->solid[near[i]];
        Hop_Break(breaks, &count, s->x0, a.X, b.X);
        Hop_Break(breaks, &count, s->x1, a.X, b.X);
        Hop_Cross(breaks, &count, s, a.X, a.Y, b.X, b.Y, 0, a.X, b.X);
    }
    bool open = false;
    float u = a.X;
    for (int k = 0; k <= count; ++k) {
        float v = k < count ? breaks[k] : b.X;
        if (v - u > HOP_TINY) {
            float m = (u + v) * .5f, y = Hop_SegY(a.X, a.Y, b.X, b.Y, m);
            bool ok = !Hop_Inside(w, near, nears, m, y + HOP_ABOVE) &&
                      !(platform && Hop_Inside(w, near, nears, m, y - SUNK_PLATFORM));
            if (ok && open) {
                HopPiece *p = &w->piece[w->pieces - 1];
                p->x1 = v;
                p->y1 = Hop_SegY(a.X, a.Y, b.X, b.Y, v);
            } else if (ok && w->pieces < HOP_PIECES) {
                w->piece[w->pieces++] = (HopPiece){u, Hop_SegY(a.X, a.Y, b.X, b.Y, u), v,
                                                   Hop_SegY(a.X, a.Y, b.X, b.Y, v), line, platform, 0};
                open = true;
            } else {
                open = false;
            }
        }
        u = v;
    }
}

/* A point onto the end of run r, in the pool, if it's right of the last (a
 * piece shorter than HOP_JOIN can end left of where the one before it did). One
 * in line with the last two replaces the last, so a flat floor of several lines
 * is one segment. */
static inline void Hop_Point(HopLines *w, HopRun *r, float x, float y) {
    if (r->count && !(x > w->point[r->first + r->count - 1].X + HOP_TINY)) return;
    if (r->count >= 2) {
        Vec2 *a = &w->point[r->first + r->count - 2], *b = a + 1;
        float s0 = (b->Y - a->Y) / (b->X - a->X), s1 = (y - b->Y) / (x - b->X);
        if (s0 - s1 < 1e-4f && s1 - s0 < 1e-4f) {
            *b = (Vec2){x, y};
            return;
        }
    }
    if (w->points >= HOP_POINTS) return;
    w->point[w->points++] = (Vec2){x, y};
    ++r->count;
}
// The piece that starts where p ends, unused, or -1.
static inline int Hop_Next(const HopLines *w, const HopPiece *p) {
    for (int i = 0; i < w->pieces; ++i) {
        const HopPiece *q = &w->piece[i];
        if (!q->used && q != p && q->x0 - p->x1 < HOP_JOIN && p->x1 - q->x0 < HOP_JOIN && q->y0 - p->y1 < HOP_JOIN &&
            p->y1 - q->y0 < HOP_JOIN)
            return i;
    }
    return -1;
}
// Whether a piece ends where p starts.
static inline bool Hop_After(const HopLines *w, const HopPiece *p) {
    for (int i = 0; i < w->pieces; ++i) {
        const HopPiece *q = &w->piece[i];
        if (q != p && p->x0 - q->x1 < HOP_JOIN && q->x1 - p->x0 < HOP_JOIN && p->y0 - q->y1 < HOP_JOIN &&
            q->y1 - p->y0 < HOP_JOIN)
            return true;
    }
    return false;
}
/* The pieces joined end to end into floors, each from a piece nothing ends at
 * (then any left over), left to right. A floor is SHADE_DARK where there's more
 * solid ground than platform in it, SHADE_BASE otherwise, and SHADE_LIGHT if it
 * has the top platform (line top, FindPlatform's). */
static inline void Hop_Chain(HopLines *w, int top) {
    for (int pass = 0; pass < 2; ++pass)
        for (int i = 0; i < w->pieces && w->floors < HOP_CHAINS; ++i) {
            HopPiece *p = &w->piece[i];
            if (p->used || (!pass && Hop_After(w, p))) continue;
            HopRun *f = &w->floor[w->floors];
            *f = (HopRun){w->points, 0, SHADE_BASE, 0};
            float solid = 0, platform = 0;
            bool light = false;
            Hop_Point(w, f, p->x0, p->y0);
            for (int at = i; at >= 0; at = Hop_Next(w, p)) {
                p = &w->piece[at];
                p->used = 1;
                Hop_Point(w, f, p->x1, p->y1);
                if (p->platform) platform += p->x1 - p->x0;
                else solid += p->x1 - p->x0;
                if (p->line == top) light = true;
            }
            if (f->count < 2) continue;
            f->shade = light ? SHADE_LIGHT : solid >= platform ? SHADE_DARK : SHADE_BASE;
            ++w->floors;
        }
}
/* Floor points p's height at x, flat past its ends, from the segment that ends
 * at point *at on (start it at 1, and give each x no lower than the last). */
static inline float Hop_At(const Vec2 *p, int n, float x, int *at) {
    if (x <= p[0].X) return p[0].Y;
    while (*at < n && x > p[*at].X) ++*at;
    if (*at >= n) return p[n - 1].Y;
    return Hop_SegY(p[*at - 1].X, p[*at - 1].Y, p[*at].X, p[*at].Y, x);
}
/* Hop `hop`'s lines over floor f: the floor raised h, from reach past its left
 * end to reach past its right, flat out there. A point shows if nothing solid
 * crosses the way up to it from the floor under it (or the end it drifts out
 * from) and it isn't inside the stage. Past an end it shows only up to the
 * first point that doesn't, since the hop can't drift through it. Each run of
 * points that show, at least HOP_SHORTEST wide, is a line. */
static inline void Hop_Raise(HopLines *w, int floor, int hop, float h, float reach) {
    const HopRun *f = &w->floor[floor];
    const Vec2 *p = &w->point[f->first]; /* The pool only grows, so these stay put. */
    int n = f->count;
    float lo = p[0].X - reach, hi = p[n - 1].X + reach, low = p[0].Y, breaks[HOP_BREAKS];
    for (int i = 1; i < n; ++i)
        if (p[i].Y < low) low = p[i].Y;
    u8 near[HOP_SOLIDS];
    int count = 0, nears = Hop_Near(w, near, lo, hi, low);
    for (int i = 0; i < n; ++i) Hop_Break(breaks, &count, p[i].X, lo, hi);
    for (int i = 0; i < nears; ++i) {
        const HopSeg *s = &w->solid[near[i]];
        Hop_Break(breaks, &count, s->x0, lo, hi);
        Hop_Break(breaks, &count, s->x1, lo, hi);
        /* Where it crosses the floor (the way up's start) or the floor raised h,
         * flat past its ends: segment k from point k - 1 to point k, with lo
         * and hi past the ends. */
        for (int k = 0; k <= n; ++k) {
            float x0 = k ? p[k - 1].X : lo, x1 = k < n ? p[k].X : hi;
            if (!(x1 > s->x0 && x0 < s->x1)) continue;
            float y0 = p[k ? k - 1 : 0].Y, y1 = p[k < n ? k : n - 1].Y;
            Hop_Cross(breaks, &count, s, x0, y0, x1, y1, 0, lo, hi);
            Hop_Cross(breaks, &count, s, x0, y0, x1, y1, h, lo, hi);
        }
    }
    /* Each interval's answer, from lo to hi; the floor's own span is from
     * interval first to last. One with no width (a break twice, like a floor's
     * point that's a solid's end too) says nothing: its middle is that break,
     * where a solid starts or stops, so it takes the answer before it. */
    bool clear[HOP_BREAKS + 1];
    int first = -1, last = count, at = 1;
    for (int k = 0; k <= count; ++k) {
        float u = k ? breaks[k - 1] : lo, v = k < count ? breaks[k] : hi, m = (u + v) * .5f;
        clear[k] = k && v - u < HOP_TINY ? clear[k - 1] : Hop_Clear(w, near, nears, m, Hop_At(p, n, m, &at), h);
        if (first < 0 && u >= p[0].X - HOP_TINY) first = k;
        if (v <= p[n - 1].X + HOP_TINY) last = k;
    }
    if (first < 0) first = count;
    int from = 0, to = count;
    for (int k = first - 1; k >= 0; --k)
        if (!clear[k]) {
            from = k + 1;
            break;
        }
    for (int k = last + 1; k <= count; ++k)
        if (!clear[k]) {
            to = k - 1;
            break;
        }
    at = 1;
    for (int k = from; k <= to; ++k) {
        if (!clear[k]) continue;
        int end = k;
        while (end < to && clear[end + 1]) ++end;
        float u = k ? breaks[k - 1] : lo, v = end < count ? breaks[end] : hi;
        k = end;
        if (v - u < HOP_SHORTEST || w->lines >= HOP_LINES) continue;
        HopRun *l = &w->line[w->lines];
        *l = (HopRun){w->points, 0, f->shade, hop};
        Hop_Point(w, l, u, Hop_At(p, n, u, &at) + h);
        for (int i = 0; i < n; ++i)
            if (p[i].X > u && p[i].X < v) Hop_Point(w, l, p[i].X, p[i].Y + h);
        Hop_Point(w, l, v, Hop_At(p, n, v, &at) + h);
        if (l->count >= 2) ++w->lines;
    }
}
/* Flat lines of one hop and shade that overlap or meet, less than HOP_MERGE
 * apart in height (Dream Land's side platforms are 0.1 apart), are drawn as
 * one, halfway between: the side platforms' lines meet in the middle for a
 * character that drifts far, like Jigglypuff. */
static inline bool Hop_Flat(const HopLines *w, const HopRun *l) {
    if (l->count != 2) return false;
    float dy = w->point[l->first].Y - w->point[l->first + 1].Y;
    return dy < HOP_TINY && dy > -HOP_TINY;
}
static inline void Hop_Merge(HopLines *w) {
    for (bool merged = true; merged;) {
        merged = false;
        for (int i = 0; i < w->lines; ++i)
            for (int j = i + 1; j < w->lines; ++j) {
                HopRun *a = &w->line[i], *b = &w->line[j];
                if (a->hop != b->hop || a->shade != b->shade || !Hop_Flat(w, a) || !Hop_Flat(w, b)) continue;
                Vec2 *pa = &w->point[a->first], *pb = &w->point[b->first];
                float dy = pa[0].Y - pb[0].Y;
                if (!(dy < HOP_MERGE && dy > -HOP_MERGE) || pa[0].X > pb[1].X + HOP_JOIN ||
                    pb[0].X > pa[1].X + HOP_JOIN)
                    continue;
                float y = dy ? (pa[0].Y + pb[0].Y) * .5f : pa[0].Y;
                pa[0] = (Vec2){pa[0].X < pb[0].X ? pa[0].X : pb[0].X, y};
                pa[1] = (Vec2){pa[1].X > pb[1].X ? pa[1].X : pb[1].X, y};
                for (int k = j; k + 1 < w->lines; ++k) w->line[k] = w->line[k + 1];
                --w->lines;
                --j;
                merged = true;
            }
    }
}
/* Every floor's lines for `hops` hops, hop i heights[i] up and reaching
 * reaches[i] past each end, from the stage as it is now: the solid lines (every
 * line but a platform, that isn't upright), the floors (every floor line but
 * Randall's, standable parts joined end to end), each floor's lines (SH then FH,
 * floor by floor, left to right), then the flat ones that overlap merged. */
static inline void HopLines_Find(HopLines *w, const float *heights, const float *reaches, int hops) {
    w->solids = w->pieces = w->floors = w->lines = w->points = 0;
    CollDataStage *stage = *stc_colldata;
    int count = stage ? stage->line_num : 0, randall = Stage_GetExternalID() == GRKINDEXT_STORY ? HOP_RANDALL : -1;
    Vec2 a, b;
    for (int pass = 0; pass < 2; ++pass)
        for (int i = 0; i < count; ++i) {
            const CollLineDesc *line = i == randall ? 0 : Hop_Line(i, &a, &b);
            if (!line) continue;
            bool platform = ((const u8 *)line)[0xE] & 1;
            if (!pass && !platform && (((const u8 *)line)[0xD] & 0xF) && b.X - a.X >= HOP_TINY &&
                w->solids < HOP_SOLIDS)
                w->solid[w->solids++] = (HopSeg){a.X, a.Y, b.X, b.Y};
            if (pass && line->is_floor && b.X - a.X >= .01f) Hop_Pieces(w, i, a, b, platform);
        }
    Vec3 at;
    int top;
    if (!FindPlatform(0, &at, &top)) top = -1;
    Hop_Chain(w, top);
    for (int f = 0; f < w->floors; ++f)
        for (int hop = 0; hop < hops; ++hop) Hop_Raise(w, f, hop, heights[hop], reaches[hop]);
    Hop_Merge(w);
}

static inline float Hop_Length(Vec2 a, Vec2 b) {
    float dx = b.X - a.X, dy = b.Y - a.Y;
    return sqrtf(dx * dx + dy * dy);
}
/* Where Hop_Span is along a line: segment seg (from point seg - 1 to point
 * seg), which starts `at` along it and is `length` long. */
typedef struct HopWalk { int seg; float at, length; } HopWalk;
/* The part of the line through points p from s to e along it (s no less than
 * the last call's), each piece's two ends to vertex(x, y, rgba) if there is
 * one: cut at each corner, so it follows the floor. Returns how many vertices. */
static inline __attribute__((always_inline)) int Hop_Span(const Vec2 *p, int n, float s, float e, HopWalk *w, unsigned rgba,
                           void (*vertex)(float x, float y, unsigned rgba)) {
    while (w->seg < n - 1 && w->at + w->length <= s) {
        w->at += w->length;
        ++w->seg;
        w->length = Hop_Length(p[w->seg - 1], p[w->seg]);
    }
    int count = 0;
    float a = w->at, len = w->length;
    for (int i = w->seg;;) {
        float from = s > a ? s : a, to = e < a + len ? e : a + len;
        if (to > from && len > 0) {
            if (vertex) {
                float t0 = (from - a) / len, t1 = (to - a) / len, dx = p[i].X - p[i - 1].X, dy = p[i].Y - p[i - 1].Y;
                vertex(p[i - 1].X + dx * t0, p[i - 1].Y + dy * t0, rgba);
                vertex(p[i - 1].X + dx * t1, p[i - 1].Y + dy * t1, rgba);
            }
            count += 2;
        }
        if (e <= a + len || i >= n - 1) break;
        a += len;
        ++i;
        len = Hop_Length(p[i - 1], p[i]);
    }
    return count;
}
/* The line through points p in pattern's dashes (or groups), fitted along its
 * length (PeakFit), so one starts at its start and one ends at its end, whatever
 * its length; a lone one is stretched over it (PeakStretch). With a dot, a dot
 * that long also goes halfway across each gap (the lowest laser's dash-dots).
 * Each piece's two ends to vertex(x, y, rgba) if there is one; returns how many
 * vertices. */
static inline int Hop_Dashes(const Vec2 *p, int n, const PeakPattern *pattern, float dot, unsigned rgba,
                             void (*vertex)(float x, float y, unsigned rgba)) {
    if (n < 2) return 0;
    float total = 0, space, dash = pattern->dash, apart = pattern->apart;
    for (int i = 1; i < n; ++i) total += Hop_Length(p[i - 1], p[i]);
    int gaps = PeakFit(total, pattern, &space), group = pattern->group, count = 0;
    if (!gaps) {
        PeakStretch(total, pattern, &dash, &apart);
        if (dash >= total) group = 1;
    }
    float unit = dash + (group - 1) * apart, s = 0;
    HopWalk w = {1, 0, Hop_Length(p[0], p[1])};
    for (int d = 0; d <= gaps; ++d, s += space) {
        float x = s;
        for (int i = 0; i < group; ++i, x += apart) count += Hop_Span(p, n, x, x + dash, &w, rgba, vertex);
        if (dot > 0 && d < gaps) {
            float m = s + (unit + space - dot) * .5f;
            count += Hop_Span(p, n, m, m + dot, &w, rgba, vertex);
        }
    }
    return count;
}
/* The lines in one GX_LINES batch, line i in colors[hop] shaded for its floor
 * and in patterns[hop] (with dots, Hop_Dashes'), 2 pixels wide with no depth
 * test, as DrawOverFloors draws: on LINES_GX_LINK's LINES_GX_PASS, behind the
 * fighters. */
static inline void HopLines_Draw(const HopLines *w, const int *colors, const PeakPattern *const *patterns, float dot) {
    int vertices = 0;
    for (int i = 0; i < w->lines; ++i)
        vertices += Hop_Dashes(&w->point[w->line[i].first], w->line[i].count, patterns[w->line[i].hop], dot, 0, 0);
    if (!vertices) return;
    event_vars->GFX_Start(vertices, (GFX_Params){.shape = GX_LINES, .size = PEAK_LINE_WIDTH, .no_depth = true});
    for (int i = 0; i < w->lines; ++i) {
        const HopRun *l = &w->line[i];
        GXColor c = ShadedColor(colors[l->hop], l->shade);
        Hop_Dashes(&w->point[l->first], l->count, patterns[l->hop], dot,
                   (unsigned)c.r << 24 | c.g << 16 | c.b << 8 | c.a, PeakVertex);
    }
}
/* Hop Peak Lines on a legal stage: `hops` hops' lines, hop i heights[i] over
 * each floor and drifting reaches[i] past its ends, in colors[i] and
 * patterns[i] (HopLines_Find, HopLines_Draw). Its own frame, for the ~6 KB of
 * work (notes/STACK-MEMORY.md). */
static __attribute__((noinline, unused)) void HopLines_DrawHops(const float *heights, const float *reaches, int hops,
                                                                const int *colors, const PeakPattern *const *patterns) {
    HopLines lines;
    HopLines_Find(&lines, heights, reaches, hops);
    HopLines_Draw(&lines, colors, patterns, 0);
}
/* Lowest Laser Lines (T12): the lowest shot's line `height` over each floor,
 * only as long as the floor (hop_reach's floors and their lines with no
 * drift past the ends: following Yoshi's Story's ramps and Fountain's lips),
 * dash-dotted (LOW_DASH long every LOW_EVERY, a PEAK_DOT across each gap,
 * fitted to start and end on a dash), in line color `value` shaded for the
 * floor, in one GX_LINES batch drawn as HopLines_Draw draws. Off the legal
 * stages, where hop_reach.h's work doesn't fit, they go across as they did
 * (DrawLowestLines). Like HopLines_DrawHops it has its own frame, so a caller
 * drawing both (Target Practice) holds only one HopLines on the stack at once. */
static const PeakPattern HopLowDashes = {LOW_DASH, LOW_EVERY, 1, 0};
static __attribute__((noinline, unused)) void HopLines_DrawLowest(float height, int value) {
    if (!LegalStage()) {
        DrawLowestLines(height, value);
        return;
    }
    HopLines lines;
    const float none = 0;
    const PeakPattern *patterns[1] = {&HopLowDashes};
    HopLines_Find(&lines, &height, &none, 1);
    HopLines_Draw(&lines, &value, patterns, PEAK_DOT);
}

#endif
