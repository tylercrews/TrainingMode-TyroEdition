#ifndef TM_QUICK_ATTACK_H
#define TM_QUICK_ATTACK_H
/* Quick Attack and Agility with both zips, for Up-B Sweetspot's guides: where each goes, and which first zip leaves the
 * ledge one zip away. docs/RECOVERY-SWEETSPOTS.md#aiming-both-zips
 *
 * - A zip goes along the stick for TravelFrames at a speed from its tilt (the second at 0x98 of that), then coasts for
 *   ZIP_COAST frames from 0xA4 of its speed (ftPk_SpecialAirHiEnd_Phys).
 * - Without another zip, they fall from there: the speed across is cut to 0x9C of their most in the air, and one that went
 *   up rises a little more first. They can only grab as they fall.
 * - The second starts on the frame after that, from wherever the stick is. It doesn't come out with the stick let go, or
 *   unless the stick's more than 0xA8 degrees off where it was for the first (ftPk_SpecialHi_80127064). So two zips never
 *   make one straight line. */
#include "upb_guides.h"

#define ZIP_STATE 357      // Both of them, in the air.
#define ZIP_END_STATE 358  // The coast after each, which the first's turns into the second.
#define ZIP_COAST 8
#define ZIP_FRONT 2.5f      // How far their ECB reaches toward the ledge in a zip, at the most.
#define ZIP_TURN_ROOM 3    // The guide turns at least this much more than it has to, in degrees.
#define ZIP_NEVER 100.f
#define ZIP_ROOMY .6f       // How near the X the guide's pair stops (Zip_Off), if one does,
#define ZIP_SURE .95f      // and at the most.
#define ZIP_CLOSE 2.5f      // Yellow: this many half grab boxes off the ledge.

// A zip's coast, from a position and velocity: where it is `frames` later. With `settle`, where they start to fall after it.
static Vec2 Zip_Glide(FighterData *ft, Vec2 at, Vec2 vel, int frames, bool settle) {
    float slow = ft->attr.aerial_friction, most = ATTR_F(ft, 0x9C) * ft->attr.aerial_drift_max;
    while (frames-- > 0) {
        vel.Y -= vel.Y / 9;
        vel.X = vel.X > slow ? vel.X - slow : vel.X < -slow ? vel.X + slow : 0;
        at.X += vel.X;
        at.Y += vel.Y;
    }
    vel.X = vel.X > most ? most : vel.X < -most ? -most : vel.X;
    while (settle && vel.Y >= 0 && ft->attr.gravity > 0) {
        vel.Y -= ft->attr.gravity;
        at.X += vel.X;
        at.Y += vel.Y;
    }
    return at;
}
static Vec2 Zip_Coast(FighterData *ft, Vec2 at, Vec2 vel, int frames) { return Zip_Glide(ft, at, vel, frames, false); }
// Where a zip from `from` ends: after its coast, or with `settle`, where they start to fall.
static Vec2 Zip_Flies(FighterData *ft, Vec2 from, Vec2 aim, float tilt, bool second, bool settle) {
    float speed = TravelSpeed(ft, tilt) * (second ? ATTR_F(ft, 0x98) : 1), far = speed * TravelFrames(ft), coast = speed * ATTR_F(ft, 0xA4);
    return Zip_Glide(ft, (Vec2) { from.X + aim.X * far, from.Y + aim.Y * far }, (Vec2) { aim.X * coast, aim.Y * coast },
                     ZIP_COAST, settle);
}
// The first zip, when the second follows, and the last one.
static Vec2 Zip_Bend(FighterData *ft, Vec2 from, Vec2 aim, float tilt) { return Zip_Flies(ft, from, aim, tilt, false, false); }
static Vec2 Zip_Stop(FighterData *ft, Vec2 from, Vec2 aim, float tilt, bool second) { return Zip_Flies(ft, from, aim, tilt, second, true); }
// Degrees between two directions.
static float Zip_Turn(Vec2 a, Vec2 b) {
    return atan2(fabs(a.X * b.Y - a.Y * b.X), a.X * b.X + a.Y * b.Y) / M_1DEGREE;
}
static bool Zip_Turns(FighterData *ft, Vec2 first, Vec2 second, float room) {
    return Zip_Turn(first, second) > ATTR_I(ft, 0xA8) + room;
}
// Whether the stick can aim that way: straight, or past the gap beside it.
static bool Zip_CanAim(const Stick *stick, Vec2 aim) {
    float up = atan2(fabs(aim.Y), fabs(aim.X)) / M_1DEGREE;
    return up < .5f || up > 89.5f || (up >= stick->gap_level && up <= 90 - stick->gap_upright);
}
// The two ways the stick can aim on either side of one it can't: straight, and the gap's edge.
static void Zip_Beside(const Stick *stick, Vec2 aim, Vec2 *straight, Vec2 *edge) {
    bool level = fabs(aim.X) > fabs(aim.Y);
    float gap = (level ? stick->gap_level : 90 - stick->gap_upright) * M_1DEGREE, x = cos(gap), y = sin(gap);
    float right = aim.X < 0 ? -1 : 1, up = aim.Y < 0 ? -1 : 1;
    *straight = level ? (Vec2) { right, 0 } : (Vec2) { 0, up };
    *edge = (Vec2) { right * x, up * y };
}

/* The ledge a zip's for: its targets, and how far off the X one can stop and still grab: toward the stage until their ECB
 * is over the ledge, away from it as far as the grab box reaches after a zip, and half its height up or down. */
typedef struct ZipLedge {
    Vec2 target, snap;
    float in, out, half_height, outward;
} ZipLedge;
// How far something is from the X, in those: up to 1 grabs.
static float Zip_Off(const ZipLedge *ledge, Vec2 at) {
    float x = (at.X - ledge->target.X) * ledge->outward, y = fabs(at.Y - ledge->target.Y) / ledge->half_height;
    x = x > 0 ? x / ledge->out : -x / ledge->in;
    return x > y ? x : y;
}

// What a zip aims at from there (AimTarget in upbsweetspot.c).
static Vec2 Zip_Target(const ZipLedge *ledge, Vec2 from) { return from.Y > ledge->snap.Y ? ledge->snap : ledge->target; }

/* Whether a zip on its way down grabs, and where: the first frame its box sweeps over the ledge, before the stage is in the
 * way. Frame by frame, since a zip goes most of a box each. */
static bool Zip_Catches(FighterData *ft, const ZipLedge *ledge, Vec2 from, Vec2 aim, float tilt, bool second, Vec2 *at) {
    float speed = TravelSpeed(ft, tilt) * (second ? ATTR_F(ft, 0x98) : 1), slow = ATTR_F(ft, 0xA4);
    int frames = TravelFrames(ft);
    Vec2 end = { from.X + aim.X * speed * frames, from.Y + aim.Y * speed * frames }, was = from;
    for (int i = 1; i <= frames + ZIP_COAST; i++) {
        *at = i <= frames ? (Vec2) { from.X + aim.X * speed * i, from.Y + aim.Y * speed * i }
                          : Zip_Coast(ft, end, (Vec2) { aim.X * speed * slow, aim.Y * speed * slow }, i - frames);
        float x = (at->X - ledge->target.X) * ledge->outward, x0 = (was.X - ledge->target.X) * ledge->outward;
        if (x < -ledge->in) return false;
        if ((x < x0 ? x : x0) <= ledge->in + ZIP_FRONT && at->Y <= ledge->target.Y + ledge->half_height
            && was.Y >= ledge->target.Y - ledge->half_height) return true;
        was = *at;
    }
    return false;
}

/* How far off the ledge a zip is: up to 1 grabs it. A level or rising one is where it stops (Zip_Off). One on its way down
 * grabs as it passes, so it's how close it passes. `at` is where it grabs, or stops. */
static float Zip_Misses(FighterData *ft, const ZipLedge *ledge, Vec2 from, Vec2 aim, float tilt, bool second, Vec2 *at) {
    *at = Zip_Stop(ft, from, aim, tilt, second);
    if (aim.Y > -0.01f) return Zip_Off(ledge, *at);
    Vec2 to = Zip_Target(ledge, from), past = *at;
    to.X -= from.X;
    to.Y -= from.Y;
    if (Zip_Catches(ft, ledge, from, aim, tilt, second, at)) {
        float side = fabs(to.X * aim.Y - to.Y * aim.X) / ledge->in * 0.5f;
        return side > 0.9f ? 0.9f : side;
    }
    float x = past.X - from.X, y = past.Y - from.Y;
    float along = (to.X * x + to.Y * y) / (x * x + y * y);
    along = along < 0 ? 0 : along > 1 ? 1 : along;
    float miss = Zip_Off(ledge, (Vec2) { from.X + x * along, from.Y + y * along });
    return miss < 1.1f ? 1.1f : miss;
}

static Vec2 Zip_Toward(Vec2 from, Vec2 to) {
    float x = to.X - from.X, y = to.Y - from.Y, length = sqrtf(x * x + y * y);
    return length < 0.01f ? (Vec2) { 0, 0 } : (Vec2) { x / length, y / length };
}

typedef struct ZipAim {
    Vec2 aim, at;  // The way it goes, and where it grabs or stops.
    float miss;
} ZipAim;

/* Whether one zip makes it: straight at the ledge, since less tilt shortens one that's too long, or where the stick can't
 * aim that, one beside it, which is `beside` (its miss is over 1 otherwise). `far` is whether even the most it goes is too
 * short. */
static bool Zip_OneMakesIt(FighterData *ft, const Stick *stick, const ZipLedge *ledge, Vec2 from, bool *far, ZipAim *beside) {
    Vec2 to = Zip_Target(ledge, from), aim = Zip_Toward(from, to), aims[2], at;
    Vec2 end = Zip_Stop(ft, from, aim, 1, false);
    *far = (end.X - to.X) * aim.X + (end.Y - to.Y) * aim.Y < 0 && Zip_Misses(ft, ledge, from, aim, 1, false, &at) > 1;
    beside->miss = ZIP_NEVER;
    if (Zip_CanAim(stick, aim)) return !*far;
    Zip_Beside(stick, aim, &aims[0], &aims[1]);
    for (int i = 0; i < 2; i++) {
        float miss = Zip_Misses(ft, ledge, from, aims[i], 1, false, &at);
        if (miss < beside->miss) *beside = (ZipAim) { aims[i], at, miss };
    }
    return beside->miss <= 1;
}

// A second zip after this first one. ZIP_NEVER if the game won't take it, or it can't grab since they face away.
static float Zip_Try(FighterData *ft, const ZipLedge *ledge, Vec2 from, Vec2 first, float room, Vec2 aim, Vec2 *at) {
    if (!Zip_Turns(ft, first, aim, room)) return ZIP_NEVER;
    if (fabs(aim.X) < 0.01f ? first.X * ledge->outward > -0.01f : aim.X * ledge->outward > 0) return ZIP_NEVER;
    return Zip_Misses(ft, ledge, from, aim, 1, true, at);
}

/* The best second zip after this first one, at full tilt: at the X, or else the nearest of the grab box, and where the stick
 * can't aim that, the ways beside it. None if the first went past the ledge, where the stage is. */
static ZipAim Zip_Second(FighterData *ft, const Stick *stick, const ZipLedge *ledge, Vec2 from, Vec2 first, float room) {
    ZipAim best = { .miss = ZIP_NEVER };
    float x = (from.X - ledge->target.X) * ledge->outward, y = from.Y - ledge->target.Y, high = ledge->half_height * 0.85f, wide = ledge->out * 0.7f;
    if (x < -ledge->in) return best;
    x = x > wide ? wide : x;
    y = y > high ? high : y < -high ? -high : y;
    Vec2 to[2] = { Zip_Target(ledge, from), { ledge->target.X + x * ledge->outward, ledge->target.Y + y } };
    for (int i = 0; i < 4 && best.miss > ZIP_ROOMY; i++) {
        Vec2 aims[2] = { Zip_Toward(from, to[i / 2]) };
        // They drift toward the stage as they stop rising, so the second go at each aims off by what the first missed by.
        if (i % 2) {
            if (aims[0].Y < 0.01f) continue;
            Vec2 stop = Zip_Stop(ft, from, aims[0], 1, true), at = to[i / 2];
            aims[0] = Zip_Toward(from, (Vec2) { at.X * 2 - stop.X, at.Y * 2 - stop.Y });
        }
        bool can = Zip_CanAim(stick, aims[0]);
        if (!can) Zip_Beside(stick, aims[0], &aims[0], &aims[1]);
        for (int j = 0; j < 2 - can; j++) {
            ZipAim zip = { .aim = aims[j] };
            zip.miss = Zip_Try(ft, ledge, from, first, room, zip.aim, &zip.at);
            if (zip.miss < best.miss) best = zip;
        }
    }
    return best;
}

/* The first zip to take from there, of every whole degree the stick can aim: the one whose second zip turns the least, of
 * those that grab the ledge. Any with room to spare, and that still make it a degree off either way, go before the rest. It
 * stays near `first` if that's still one, or it would jump around as you fall. */
static bool Zip_Plan(FighterData *ft, const ZipLedge *ledge, Vec2 from, bool planned, Vec2 *first) {
    static float miss[360], turn[360]; // By the degree from -180.
    Stick stick = GetStick();
    Vec2 was = *first;
    // No farther from the ledge than the second zip goes, and its grab box. Most first zips end farther than that.
    float far = TravelSpeed(ft, 1) * ATTR_F(ft, 0x98) * (TravelFrames(ft) + ATTR_F(ft, 0xA4) * ZIP_COAST)
                + ledge->out + ledge->half_height;
    float best = ZIP_NEVER;
    for (int i = 0; i < 360; i++) {
        int off = i % 90, level = i % 180 < 90 ? off : 90 - off; // From level, 0 to 90.
        miss[i] = ZIP_NEVER;
        if (off && (level < stick.gap_level || level > 90 - stick.gap_upright)) continue;
        Vec2 aim = { cos((i - 180) * M_1DEGREE), sin((i - 180) * M_1DEGREE) };
        Vec2 end = Zip_Bend(ft, from, aim, 1), to = Zip_Target(ledge, end);
        to.X -= end.X;
        to.Y -= end.Y;
        if (to.X * to.X + to.Y * to.Y > far * far) continue;
        ZipAim second = Zip_Second(ft, &stick, ledge, end, aim, ZIP_TURN_ROOM);
        miss[i] = second.miss;
        if (second.miss <= ZIP_SURE) turn[i] = Zip_Turn(aim, second.aim);
    }
    for (int i = 0; i < 360; i++) {
        if (miss[i] > ZIP_SURE) continue;
        Vec2 aim = { cos((i - 180) * M_1DEGREE), sin((i - 180) * M_1DEGREE) };
        // Straight up, down or across, the stick reads exactly that.
        bool tight = miss[i] > ZIP_ROOMY || (i % 90 && (miss[i - 1] > 1 || miss[(i + 1) % 360] > 1));
        float cost = turn[i] / 180 + (tight ? 1 : 0) + (planned && Zip_Turn(aim, was) > 4 ? .5f : 0);
        if (cost >= best) continue;
        best = cost;
        *first = aim;
    }
    return best < ZIP_NEVER;
}
#endif
