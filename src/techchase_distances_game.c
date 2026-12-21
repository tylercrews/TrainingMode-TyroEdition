#include "events.h"
#include "laser_lines.h"
#include "trails.h"
#include "techchase_distances.h"

/* Global Techchase Distances (T13, techchase_distances.h): TM_SETTING_TECHCHASE_DISTANCES
 * is Off or the color it's drawn in, and Techchase Training's row is the same
 * setting. Every fighter's, humans' and CPUs' (you can techchase a human), each
 * port's and Nana: from a knockdown's landing until its option ends.
 *
 * Its line and ticks are off the character, and the getup attack's spheres
 * around it, so all of it draws behind the fighters and items, from a GObj on
 * LINES_GX_LINK's LINES_GX_PASS (laser_lines.h), made at each match start.
 * The line and ticks have no depth test, so the stage never hides them; the
 * spheres are drawn like the hitbox trails (Develop_DrawSphere, which depth
 * tests and writes no depth below alpha 255), so the stage hides what's
 * behind it: the first hit at the trails' current frame's alpha, the later
 * ones a little more opaque than their history's (TCD_FAINT_ALPHA), both
 * translucent with Hitbox Trails See-Thru. A fighter that's invisible (Techchase Training's Tech
 * Invisibility) shows nothing, so the overlay doesn't give away its option. */

#define PORTS 6
#define TCD_LINE_WIDTH 18 /* 3 pixels, in sixths. */
#define TCD_LINE_ALPHA 235 /* Almost solid. */
/* The later hits: the trails' history alphas (84, and 32 See-Thru) were a
 * little too faint to read. */
#define TCD_FAINT_ALPHA 100
#define TCD_SEE_THRU_FAINT_ALPHA 48
static TCDAnchor anchors[PORTS][2]; /* By port: its fighter, then Nana. */
static GOBJ *drawer;

static void TCD_Forget(void) {
    for (int ply = 0; ply < PORTS; ++ply)
        for (int ms = 0; ms < 2; ++ms) TCD_Clear(&anchors[ply][ms]);
}
static void TCD_Vertex(float x, float y, GXColor color) { GFX_AddVtx(x, y, 0, color); }
/* One getup attack sphere, or the capsule from it to the next frame's, around
 * the anchor (mirrored by its facing). */
static void TCD_Sphere(const TCDAnchor *a, const TCDSphere *s, const TCDSphere *next, GXColor *diffuse) {
    static GXColor ambient = {0, 0, 0, 0};
    const TCDSphere *to = next ? next : s;
    Vec3 from = {a->x + a->facing * (float)s->z / TCD_UNIT, a->y + (float)s->y / TCD_UNIT, 0};
    Vec3 at = {a->x + a->facing * (float)to->z / TCD_UNIT, a->y + (float)to->y / TCD_UNIT, 0};
    float r = (float)(s->r > to->r ? s->r : to->r) / TCD_UNIT;
    Develop_DrawSphere(r, &from, &at, diffuse, &ambient);
}
/* The getup attack's spheres, each hitbox's frames joined into capsules: the
 * later hits' faint first, then the first hit's bright over them. */
static void TCD_DrawSpheres(const TCDAnchor *a, u32 rgba) {
    const TCDSphere *s;
    int count = TCD_Spheres_Of(a, &s);
    bool see_thru = Settings_Get(TM_SETTING_FLAG, TM_FLAG_TRAILS_TRANSLUCENT);
    for (int pass = 0; pass < 2; ++pass) {
        bool faint = pass == 0;
        u8 alpha = faint ? (see_thru ? TCD_SEE_THRU_FAINT_ALPHA : TCD_FAINT_ALPHA)
                         : (see_thru ? TM_TRAIL_TRANSLUCENT_CURRENT_ALPHA : TM_TRAIL_CURRENT_ALPHA);
        GXColor diffuse = {rgba >> 24, rgba >> 16, rgba >> 8, alpha};
        for (int i = 0; i < count; ++i) {
            if (!(s[i].flags & TCD_FAINT) != !faint) continue;
            bool joined = i + 1 < count && TCD_Joined(&s[i], &s[i + 1]);
            if (joined) TCD_Sphere(a, &s[i], &s[i + 1], &diffuse);
            else if (!(i > 0 && TCD_Joined(&s[i - 1], &s[i]))) TCD_Sphere(a, &s[i], 0, &diffuse);
        }
    }
}
static void TCD_Draw(unsigned value) {
    unsigned serial = event_vars->get_restore_serial();
    u32 rgba = OSD_PaletteColor(value);
    GXColor line = {(rgba >> 24) * TCD_LINE_ALPHA / 255, (rgba >> 16 & 255) * TCD_LINE_ALPHA / 255,
                    (rgba >> 8 & 255) * TCD_LINE_ALPHA / 255, TCD_LINE_ALPHA};
    for (int ply = 0; ply < PORTS; ++ply)
        for (int ms = 0; ms < 2; ++ms) {
            TCDAnchor *a = &anchors[ply][ms];
            GOBJ *fighter = Fighter_GetSubcharGObj(ply, ms);
            FighterData *ft = fighter ? fighter->userdata : 0;
            if (!ft || (ms && ft->kind != FTKIND_NANA)) {
                TCD_Clear(a);
                continue;
            }
            if (!TCD_Track(a, fighter, serial) || ft->flags.invisible) continue;
            int count = TCD_Emit(a, 0, line);
            event_vars->GFX_Start(count, (GFX_Params){.shape = GX_LINES, .size = TCD_LINE_WIDTH, .no_depth = true});
            TCD_Emit(a, TCD_Vertex, line);
            TCD_DrawSpheres(a, rgba);
        }
}
static void TechchaseDistances_GX(GOBJ *gobj, int pass) {
    if (pass != LINES_GX_PASS) return;
    /* Off forgets every fighter, so turning it on waits for the next knockdown. */
    unsigned value = Settings_Get(TM_SETTING_TECHCHASE_DISTANCES, 0);
    if (value && value < TM_COLOR_COUNT) TCD_Draw(value);
    else TCD_Forget();
}
void TechchaseDistances_SceneChange(void) {
    drawer = 0; /* Native scene cleanup owns the old GObj. */
    TCD_Forget();
}
void TechchaseDistances_MatchStart(void) {
    if (drawer) return;
    TCD_Forget();
    drawer = GObj_Create(0, 7, 0);
    if (drawer) GObj_AddGXLink(drawer, TechchaseDistances_GX, LINES_GX_LINK, 0);
}
