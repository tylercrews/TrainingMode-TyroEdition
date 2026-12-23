#ifndef TM_EDGEGUARD_SWEETSPOT_H
#define TM_EDGEGUARD_SWEETSPOT_H
/* Edgeguard's Sweetspot Knockback Height (T14): hitstun ends with the CPU on one
 * of its own recovery marks, the lowest spot a checked recovery still makes the
 * ledge from, and it goes on its first free frame. The windows to hit it in are
 * the same every time, so you can practice them over and over.
 *
 * Sweet_Choose picks the spot as the attempt starts, with the same checks the
 * CPUs use to decide when to go (recovery.c), from how fast it'll be falling and
 * what's left of the knockback. Sweet_Think then goes. After that, or if it
 * doesn't work from there after all, the CPU's own code takes over. */

enum sweet_move { SWEET_NONE, SWEET_UPB, SWEET_SIDEB, SWEET_JUMP, SWEET_BELAY, SWEET_BELAY_ALONE, SWEET_RAPTOR };

static int sweet_move; // this attempt's, until it goes
static int sweet_wait; // frames left to go in, before it's left to the CPU
static float sweet_percent; // a hit before it goes calls it off

#define SWEET_WAIT 4
#define SWEET_ROW_TRIES 2 // outs to look for a spot at, at the row's Distance, the last by its near end
#define SWEET_NEAR_END 3.f
#define SWEET_TRIES (SWEET_ROW_TRIES + KB_DISTANCE_RANGES - KB_DISTANCE_CLOSE - 1) // then the others'
#define SWEET_LOWEST -78.f // under the ledge
#define SWEET_HIGHEST 30.f
#define SWEET_STEP 3.f
#define SWEET_ZIP_STEP 6.f  // Quick Attack takes a lot longer to check
#define SWEET_BLAST_MARGIN 22.f
#define SWEET_JUMP_BAND 10.f // over the double jump's line
#define SWEET_SPARE 3.f     // it has to make it from this much farther out too

/* Its double jump's line (recovery_spots.h). */
static const RecoverySpot *SweetJumpLine(FighterData *ft) {
    for (int i = Recovery_First[ft->kind]; i < Recovery_First[ft->kind + 1]; ++i)
        if (Recovery_Spots[i].move == SPOT_DOUBLE_JUMP)
            return &Recovery_Spots[i];
    return 0;
}

/* Whether Popo has a Nana to throw him, once her hitstun's over too. */
static bool SweetNana(FighterData *popo) {
    GOBJ *nana = Fighter_GetSubcharGObj(popo->ply, 1);
    FighterData *nn = nana ? nana->userdata : 0;
    return nn && !nn->flags.dead && !nn->flags.sleep;
}

/* The checked recoveries that go to the ledge, or its double jump if none do. */
static int SweetMoves(FighterData *ft, u32 opt_flags, u8 *moves) {
    int n = 0;
    switch (ft->kind) {
        case FTKIND_FOX:
        case FTKIND_FALCO:
            if (SpacieUpBChecked(opt_flags))
                moves[n++] = SWEET_UPB;
            if (OptEnabled(OPT_SPACIES_SIDEB_INSTANT) || OptEnabled(OPT_SPACIES_SIDEB_SWEETSPOT) || OptEnabled(OPT_SPACIES_SIDEB_TO_LEDGE))
                moves[n++] = SWEET_SIDEB;
            break;
        case FTKIND_SHEIK:
        case FTKIND_ZELDA:
        case FTKIND_MEWTWO:
            if (VanishAims(ft->kind, opt_flags))
                moves[n++] = SWEET_UPB;
            break;
        case FTKIND_FALCON:
        case FTKIND_GANONDORF:
            if (OptEnabled(OPT_FALCON_UPB))
                moves[n++] = SWEET_UPB;
            if (OptEnabled(OPT_FALCON_SIDEB))
                moves[n++] = SWEET_RAPTOR;
            break;
        case FTKIND_PEACH:
            if (OptEnabled(OPT_PEACH_PARASOL))
                moves[n++] = SWEET_UPB;
            break;
        case FTKIND_SAMUS:
            if (OptEnabled(OPT_SAMUS_SCREW))
                moves[n++] = SWEET_UPB;
            break;
        case FTKIND_KIRBY:
            if (OptEnabled(OPT_KIRBY_CUTTER))
                moves[n++] = SWEET_UPB;
            break;
        case FTKIND_NESS:
            if (OptEnabled(OPT_NESS_LEDGE) || OptEnabled(OPT_NESS_STAGE))
                moves[n++] = SWEET_UPB;
            break;
        case FTKIND_POPO:
            if (OptEnabled(OPT_ICS_BELAY))
                moves[n++] = SweetNana(ft) ? SWEET_BELAY : SWEET_BELAY_ALONE;
            break;
        case FTKIND_MARTH:
        case FTKIND_ROY: // These always up special when it's all that's left.
        case FTKIND_DRMARIO:
        case FTKIND_MARIO:
        case FTKIND_LUIGI:
        case FTKIND_PIKACHU:
        case FTKIND_PICHU:
        case FTKIND_GAW:
        case FTKIND_DK:
        case FTKIND_LINK:
        case FTKIND_YOUNGLINK:
        case FTKIND_BOWSER:
            moves[n++] = SWEET_UPB;
            break;
    }
    if (n == 0)
        moves[n++] = SWEET_JUMP;
    return n;
}

/* Pikachu's checked ways to the ledge, or the stage if that's all there is. */
static u32 SweetPikaWays(u32 opt_flags) {
    u32 on = (opt_flags >> OPT_PIKACHU_OVER) & PK_WAYS_ALL;
    return on & PK_WAYS_TO_LEDGE ? on & PK_WAYS_TO_LEDGE : on ? on : PK_WAYS_TO_LEDGE;
}

static int SweetLuigiPlan(u32 opt_flags) {
    return OptEnabled(OPT_LUIGI_UPB_SWEETSPOT) ? LG_PLAN_SWEETSPOT : LG_PLAN_UPB;
}

/* Whether this move, started here, makes it. */
static bool SweetWorks(FighterData *ft, u32 opt_flags, const SpacieGeo *g, int move) {
    SpacieGeo s = Settled(g);
    switch (move) {
        case SWEET_UPB:
            switch (ft->kind) {
                case FTKIND_FOX:
                case FTKIND_FALCO:
                    return SpacieShotsPressed(ft, opt_flags, g) != 0;
                case FTKIND_SHEIK:
                case FTKIND_ZELDA:
                case FTKIND_MEWTWO:
                    return VanishesPressed(ft, opt_flags, g) != 0;
                case FTKIND_PIKACHU:
                case FTKIND_PICHU:
                    return PikaScanFrom(ft, g, g->out, g->h, g->kbx, g->kby, SweetPikaWays(opt_flags));
                case FTKIND_LUIGI: {
                    LuigiPlan p = LuigiMakePlan(ft, g, SweetLuigiPlan(opt_flags));
                    if (p.kind == LG_PLAN_UPB) // Its own top is random.
                        p.hi = LG_UPB_TOP_MAX - LG_UPB_RISE;
                    return s.h >= p.lo && s.h <= p.hi && s.out >= p.out_lo && s.out <= p.out_hi;
                }
            }
            s.h -= SWEET_SPARE;
            return UpBReaches(ft, opt_flags, &s);
        case SWEET_SIDEB: {
            int frame;
            float dash_h;
            int result = SimulateSideB(ft, g, false, &frame, &dash_h);
            return SIDEB_GRAB_STARTUP <= result && result <= SIDEB_GRAB_ENDLAG;
        }
        case SWEET_BELAY: {
            float under = -s.h - IC_GRAB_Y;
            return under > IC_BELAY_DEEP && under < IC_BELAY_REACH - 5.f && s.out > IC_BELAY_DEEP_OUT + IC_GRAB_X && s.out < 38.f;
        }
        case SWEET_RAPTOR:
            return FalconSideBReaches(ft, g);
        case SWEET_BELAY_ALONE:
            return s.out > 2.f && s.out < IC_BELAY_SOLO_OUT && -s.h > IC_SQUALL_SOLO_LATEST && -s.h < IC_BELAY_SOLO_REACH;
        case SWEET_JUMP: {
            const RecoverySpot *line = SweetJumpLine(ft);
            float over = s.h - line->y0 * SPOT_TENTH;
            return over >= 0.f && over < SWEET_JUMP_BAND && s.out < line->x1 * SPOT_TENTH - 2.f;
        }
    }
    return false;
}

/* The first free frame. */
static void SweetPress(FighterData *ft, u32 opt_flags, const SpacieGeo *g, int move) {
    if (move == SWEET_JUMP) {
        JumpHome(ft, g);
        return;
    }
    if (move == SWEET_SIDEB) {
        sp_plan = (SpaciePlan) { .kind = SP_PLAN_INSTANT };
        SpacieSideB(ft, g);
        return;
    }
    if (move == SWEET_RAPTOR) {
        Press(ft, PAD_BUTTON_B);
        SetStick(ft, g->dir, 0.f);
        return;
    }
    Press(ft, PAD_BUTTON_B);
    SetStick(ft, 0.f, 1.f);
    switch (ft->kind) {
        case FTKIND_FOX:
        case FTKIND_FALCO:
            sp_plan = (SpaciePlan) { .kind = SP_PLAN_UPB };
            break;
        case FTKIND_DRMARIO:
        case FTKIND_MARIO:
            dr_tilt_in = DrTiltIn(ft, g);
            break;
        case FTKIND_DK:
            dk_to_ledge = true;
            break;
        case FTKIND_LINK:
        case FTKIND_YOUNGLINK:
            lk_to_ledge = true;
            break;
        case FTKIND_BOWSER:
            kp_to_ledge = true;
            break;
        case FTKIND_KIRBY:
            kb_to_ledge = true;
            break;
        case FTKIND_GAW: {
            SpacieGeo lower = *g;
            lower.h -= SWEET_SPARE;
            gw_tilt_in = !FireReaches(gw_reach, &lower); // Tilted in, it can end up over the stage.
            gw_to_ledge = true;
            break;
        }
        case FTKIND_LUIGI:
            lg_plan = LuigiMakePlan(ft, g, SweetLuigiPlan(opt_flags));
            break;
        case FTKIND_PIKACHU:
        case FTKIND_PICHU: {
            PikaRun start;
            PikaPlan plan;
            if (PikaStart(ft, g, g->out, g->h, g->kbx, g->kby, &start)
                && PikaScan(ft, &start, SweetPikaWays(opt_flags), false, &plan))
                PikaGo(ft, &plan);
            else
                PikaGoAnyway(ft, g);
            break;
        }
    }
}

/* The knockback and angle that end hitstun on a mark, and its move. False if no
 * spot turned up. */
static bool Sweet_Choose(FighterData *ft, u32 opt_flags, int side_idx, int spot, float *distance, float *mag, float *angle) {
    u8 moves[2];
    int count = SweetMoves(ft, opt_flags, moves);
    float dir = side_idx ? -1.f : 1.f, start = *distance;
    float rate = (*stc_ftcommon)->x154, decay = (*stc_ftcommon)->kb_frameDecay;
    float speed_of = (*stc_ftcommon)->force_applied_to_kb_mag_multiplier;
    Vec2 ledge = ledge_positions[side_idx];

    // SpacieGetGeo and the checks read these. Reset_CPU sets them all after this.
    ft->facing_direction = dir;
    ft->flags.is_fastfall = 0;
    ft->phys.pos.X = ledge.X - dir;
    ft->phys.self_vel.X = 0.f;
    edge_walls_dir = 0.f;
    SpacieGeo g = SpacieGetGeo(ft);

    sweet_wait = SWEET_WAIT;
    if (spot == KB_DISTANCE_RANDOM)
        spot = KB_DISTANCE_CLOSE + HSD_Randi(KB_DISTANCE_RANGES - KB_DISTANCE_CLOSE);
    for (int i = 0; i < SWEET_TRIES; ++i) {
        sweet_move = moves[HSD_Randi(count)];
        if (i >= SWEET_ROW_TRIES) // None there: the next Distance in, or from Close, Far.
            spot = spot > KB_DISTANCE_CLOSE ? spot - 1 : KB_DISTANCE_FAR;
        KBRange outs = Knockback_Distances[spot];
        if (i == SWEET_ROW_TRIES - 1) // It doesn't go as far as the first look, but might make it here.
            outs.max = outs.min + SWEET_NEAR_END;
        // Luigi's and Kirby's go straight up, and a Belay and a double jump don't go far.
        if (ft->kind == FTKIND_LUIGI && sweet_move == SWEET_UPB)
            outs = (KBRange) { g.reach - ft->coll_data.cliffgrab_width + 3.f, g.reach - 4.f };
        else if (ft->kind == FTKIND_KIRBY && sweet_move == SWEET_UPB)
            outs = (KBRange) { 8.f, 18.f };
        else if (sweet_move == SWEET_BELAY)
            outs = (KBRange) { IC_BELAY_DEEP_OUT + IC_GRAB_X + 2.f, 30.f };
        else if (sweet_move == SWEET_RAPTOR)
            outs = (KBRange) { CF_SIDEB_OUT_MIN(ft) + 2.f, CF_SIDEB_OUT_MAX(ft) - 2.f };
        else if (sweet_move == SWEET_BELAY_ALONE)
            outs = (KBRange) { 3.f, IC_BELAY_SOLO_OUT - 1.f };
        else if (sweet_move == SWEET_JUMP)
            outs.max = fmin(outs.max, SweetJumpLine(ft)->x1 * SPOT_TENTH - 8.f), outs.min = fmin(outs.min, outs.max - 10.f);
        float out = SpacieRand(outs.min, outs.max);

        float wanted = out;
        float highest = sweet_move == SWEET_RAPTOR ? CF_SIDEB_LOWEST(ft) + 3.f * SWEET_STEP : SWEET_HIGHEST;
        bool zips = sweet_move == SWEET_UPB && (ft->kind == FTKIND_PIKACHU || ft->kind == FTKIND_PICHU);
        float step = zips ? SWEET_ZIP_STEP : SWEET_STEP;
        for (float h = SWEET_LOWEST + SpacieRand(0.f, step); h < highest; h += step) {
            if (ledge.Y + h < Stage_GetBlastzoneBottom() + SWEET_BLAST_MARGIN)
                continue;
            *distance = start;
            SolveLaunch(ft, out + start, ledge.Y + h, mag, angle);
            if (!LaunchClearsStage(ft, start, *mag, *angle)) {
                *distance = -LAUNCH_OFF_LEDGE;
                SolveLaunch(ft, out + *distance, ledge.Y + h, mag, angle);
            }
            // As it is when hitstun ends.
            int frames = rate * *mag;
            float speed = fmax(*mag * speed_of - decay * frames, 0.f), rad = *angle * M_1DEGREE;
            g.out = out;
            g.h = h;
            g.vx = 0.f;
            g.vy = -fmin(ft->attr.gravity * frames, ft->attr.terminal_velocity);
            g.kbx = -speed * cos(rad);
            g.kby = speed * sin(rad);
            if (sweet_move == SWEET_RAPTOR) // From where the knockback leaves him, next height.
                out += wanted - Settled(&g).out;
            // And the frame after, in case it's one late, from a little farther out.
            SpacieGeo next = FallAhead(ft, &g, 1, -1000.f);
            if (sweet_move == SWEET_JUMP || (sweet_move == SWEET_UPB && ft->kind != FTKIND_LUIGI))
                next.out += SWEET_SPARE;
            if (SweetWorks(ft, opt_flags, &g, sweet_move) && SweetWorks(ft, opt_flags, &next, sweet_move))
                return true;
        }
    }
    sweet_move = SWEET_NONE;
    return false;
}

/* Goes, on the first free frame it works from. Whether it's done this frame's
 * inputs, instead of Recovery_Think. */
static bool Sweet_Think(GOBJ *cpu, u32 opt_flags) {
    FighterData *ft = cpu->userdata;
    if (ft->dmg.percent > sweet_percent)
        sweet_move = SWEET_NONE;
    if (sweet_move == SWEET_NONE || ft->flags.hitlag || !IsAirActionable(cpu))
        return false;
    ft->cpu.ai = 15; // noact, as Recovery_Think does
    ft->input.timer_LR = 0;
    ft->cpu.held = 0;
    ft->cpu.lstickX = ft->cpu.lstickY = 0;
    ft->cpu.cstickX = ft->cpu.cstickY = 0;
    SpacieGeo g = SpacieGetGeo(ft);
    int move = sweet_move;
    // Fox and Falco aim at the end of the charge, at any angle that works by then.
    // Falling any farther first only makes it harder.
    bool go = move == SWEET_UPB && (ft->kind == FTKIND_FOX || ft->kind == FTKIND_FALCO);
    if (go || ((move != SWEET_BELAY || NanaCanHelp(ft)) && SweetWorks(ft, opt_flags, &g, move))) {
        SweetPress(ft, opt_flags, &g, move);
        sweet_move = SWEET_NONE;
        return true;
    }
    if (--sweet_wait <= 0) {
        sweet_move = SWEET_NONE;
        return false;
    }
    SteerHome(ft, &g);
    return true;
}

#endif
