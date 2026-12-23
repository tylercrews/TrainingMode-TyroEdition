// Include this file in your event source and call Recovery_Think. Easy!
//
// You can set opt_flags manually, or use RecoveryMenuOptFlags with the given menus.

#include "../MexTK/mex.h"
#include "events.h"
#include "airdodge_ledge.h"

static void Think_Spacies(GOBJ *cpu, u32 opt_flags);
static void Think_Sheik(GOBJ *cpu, u32 opt_flags);
static void Think_Falcon(GOBJ *cpu, u32 opt_flags);
static void Think_Marth(GOBJ *cpu, u32 opt_flags);
static void Think_Yoshi(GOBJ *cpu, u32 opt_flags);
static void Think_Peach(GOBJ *cpu, u32 opt_flags);
static void Think_Luigi(GOBJ *cpu, u32 opt_flags);
static void Think_DrMario(GOBJ *cpu, u32 opt_flags);
static void Think_IceClimbers(GOBJ *cpu, u32 opt_flags);
static void Think_Puff(GOBJ *cpu, u32 opt_flags);
static void Think_Samus(GOBJ *cpu, u32 opt_flags);
static void Think_Pikachu(GOBJ *cpu, u32 opt_flags);
static void Think_GameWatch(GOBJ *cpu, u32 opt_flags);
static void Think_DK(GOBJ *cpu, u32 opt_flags);
static void Think_Link(GOBJ *cpu, u32 opt_flags);
static void Think_Bowser(GOBJ *cpu, u32 opt_flags);
static void Think_Kirby(GOBJ *cpu, u32 opt_flags);
static void Think_Ness(GOBJ *cpu, u32 opt_flags);
static void Think_Vanish(GOBJ *cpu, u32 opt_flags);
static void PikaReset(void);
static bool RecoveryAssignsInputs(int kind);
static bool AirDodgeHome(GOBJ *cpu, u32 opt_flags);
static bool JumpToLedge(GOBJ *cpu, u32 opt_flags);
static void Press(FighterData *ft, int buttons);
static void SetStick(FighterData *ft, float x, float y);

typedef void (*ThinkFn)(GOBJ *, u32);
static ThinkFn ThinkFnLookup[] = {
    Think_DrMario, // MARIO
    Think_Spacies, // FOX
    Think_Falcon, // FALCON
    Think_DK, // DK
    Think_Kirby, // KIRBY
    Think_Bowser, // BOWSER
    Think_Link, // LINK
    Think_Sheik, // SHEIK
    Think_Ness, // NESS
    Think_Peach, // PEACH
    Think_IceClimbers, // POPO
    0, // NANA (follows Popo with the game's own AI)
    Think_Pikachu, // PIKACHU
    Think_Samus, // SAMUS
    Think_Yoshi, // YOSHI
    Think_Puff, // JIGGLYPUFF
    Think_Vanish, // MEWTWO
    Think_Luigi, // LUIGI
    Think_Marth, // MARTH
    Think_Vanish, // ZELDA
    Think_Link, // YOUNGLINK
    Think_DrMario, // DRMARIO
    Think_Spacies, // FALCO
    Think_Pikachu, // PICHU
    Think_GameWatch, // GAW
    Think_Falcon, // GANONDORF
    Think_Marth, // ROY
};

static Vec2 ledge_positions[2];

static void GetLedgePositions(Vec2 coords_out[2]) {
    static char ledge_ids[34][2] = {
        { 0xFF, 0xFF }, { 0xFF, 0xFF }, { 0x03, 0x07 }, { 0x33, 0x36 },
        { 0x03, 0x0D }, { 0x29, 0x45 }, { 0x05, 0x11 }, { 0x09, 0x1A },
        { 0x02, 0x06 }, { 0x15, 0x17 }, { 0x00, 0x00 }, { 0x43, 0x4C },
        { 0x00, 0x00 }, { 0x00, 0x00 }, { 0x0E, 0x0D }, { 0x00, 0x00 },
        { 0x00, 0x05 }, { 0x1E, 0x2E }, { 0x0C, 0x0E }, { 0x02, 0x04 },
        { 0x03, 0x05 }, { 0x00, 0x00 }, { 0x06, 0x12 }, { 0x00, 0x00 },
        { 0xD7, 0xE2 }, { 0x00, 0x00 }, { 0x00, 0x00 }, { 0x00, 0x00 },
        { 0x03, 0x05 }, { 0x03, 0x0B }, { 0x06, 0x10 }, { 0x00, 0x05 },
        { 0x00, 0x02 }, { 0x01, 0x01 },
    };

    int stage_id = Stage_GetExternalID();
    char left_id = ledge_ids[stage_id][0];
    char right_id = ledge_ids[stage_id][1];

    Vec3 pos;
    Stage_GetLeftOfLineCoordinates(left_id, &pos);
    coords_out[0] = (Vec2) { pos.X, pos.Y };
    Stage_GetRightOfLineCoordinates(right_id, &pos);
    coords_out[1] = (Vec2) { pos.X, pos.Y };
}

static void DIIn(FighterData *cpu_data) {
    bool right = cpu_data->phys.pos.X > 0.f;

    cpu_data->cpu.lstickX = right ? -90 : 90;
    cpu_data->cpu.lstickY = 90;

    // Spoof last input as current input to prevent SDI
    cpu_data->input.lstick.X = right ? -0.7f : 0.7f;
    cpu_data->input.lstick.Y = 0.7f;
}

#define OptEnabled(opt) (((opt_flags) & (1u << (opt))) != 0)

#define CMN_FALL_MIN_DISTANCE 20.0f

static void RecoveryThink(GOBJ *cpu, u32 opt_flags) {
    if (ledge_positions[0].X == 0.0f)
        GetLedgePositions(ledge_positions);
        
    FighterData *cpu_data = cpu->userdata;
    cpu_data->cpu.ai = 15; // noact

    // The newer recoveries set every button and stick themselves each frame,
    // so a press lasts exactly the frames that ask for it (mashing needs that).
    if (RecoveryAssignsInputs(cpu_data->kind)) {
        cpu_data->cpu.held = 0;
        cpu_data->cpu.lstickX = cpu_data->cpu.lstickY = 0;
        cpu_data->cpu.cstickX = cpu_data->cpu.cstickY = 0;
    }

    // Common thinking -----------------------
    
    float x = cpu_data->phys.pos.X;
    int state = cpu_data->state_id;
    
    // wall tech
    cpu_data->input.timer_LR = 0;
    
    // if falling on stage, don't do anything
    if (
        (ASID_FALL <= state && state <= ASID_FALLAERIALB)
        || (ASID_JUMPF <= state && state <= ASID_JUMPAERIALB)
    ) {
        float lx = ledge_positions[0].X;
        float rx = ledge_positions[1].X;
        
        // if withing stage, at greater than CMN_FALL_MIN_DISTANCE units from ledge, just drop down.
        if (lx + CMN_FALL_MIN_DISTANCE <= x && x <= rx - CMN_FALL_MIN_DISTANCE) {
            cpu_data->cpu.lstickX = 0;
            cpu_data->cpu.lstickY = 0;
            return;
        
        // if within stage, but not greater than CMN_FALL_MIN_DISTANCE units from ledge, drift inwards.
        } else if (lx <= x && x <= rx) {
            cpu_data->cpu.lstickX = -127 * sign(x);
            cpu_data->cpu.lstickY = 0;
            return;
        } 
    }
    
    // normal getup
    if (state == ASID_CLIFFWAIT && cpu_data->TM.state_frame & 2) {
        cpu_data->cpu.lstickX = -127 * sign(x);
        cpu_data->cpu.lstickY = 0;
        return;
    }
    
    // angel platform
    if (state == ASID_REBIRTHWAIT) {
        cpu_data->cpu.lstickX = 0;
        cpu_data->cpu.lstickY = -127;
        return;
    }
    
    // Character specific thinking ------------
    
    ThinkFn think_fn = ThinkFnLookup[cpu_data->kind];
    if (think_fn) {
        if (!AirDodgeHome(cpu, opt_flags) && !JumpToLedge(cpu, opt_flags))
            think_fn(cpu, opt_flags);
    } else {
        cpu_data->cpu.ai = 0;
    }
}

// The game reads a CPU's stick as x / 127 to the right and up, but x / 128 to the
// left and down, so -127 isn't full tilt there: he'd drift slower to the right ledge.
static s8 FullTilt(s8 axis) { return axis == -127 ? -128 : axis; }

void Recovery_Think(GOBJ *cpu, u32 opt_flags) {
    FighterData *ft = cpu->userdata;
    RecoveryThink(cpu, opt_flags);
    ft->cpu.lstickX = FullTilt(ft->cpu.lstickX);
    ft->cpu.lstickY = FullTilt(ft->cpu.lstickY);
}

/* Edgeguard saves the Firefox, Double Jump, Fast Fall and Instant rows in their
 * pre-T9 bits (Instant has the old Illusion row's bit 4, Fast Fall bit 5), the
 * other side-B rows in a second mask, and Firefox To Ledge on its own. */
enum options_spacies {
    OPT_SPACIES_FF_LOW,
    OPT_SPACIES_FF_MID,
    OPT_SPACIES_FF_HIGH,
    OPT_SPACIES_FF_LEDGE,
    OPT_SPACIES_JUMP,
    OPT_SPACIES_FASTFALL,
    OPT_SPACIES_SIDEB_INSTANT,
    OPT_SPACIES_SIDEB_SWEETSPOT,
    OPT_SPACIES_SIDEB_TO_LEDGE,
    OPT_SPACIES_SIDEB_TO_STAGE,
    OPT_SPACIES_SIDEB_TO_PLAT,
    OPT_SPACIES_SIDEB_SHORTEN,
    OPT_SPACIES_AIRDODGE,

    OPT_SPACIES_COUNT
};

enum options_sheik {
    OPT_SHEIK_UPB_LEDGE,
    OPT_SHEIK_UPB_STAGE,
    OPT_SHEIK_UPB_HIGH,
    OPT_SHEIK_JUMP,
    OPT_SHEIK_FAIR,
    OPT_SHEIK_AMSAH_TECH,
    OPT_SHEIK_AIRDODGE,

    OPT_SHEIK_COUNT
};

enum options_falcon {
    OPT_FALCON_UPB,
    OPT_FALCON_DRIFT_BACK,
    OPT_FALCON_JUMP,
    OPT_FALCON_FASTFALL,
    OPT_FALCON_DOWNB,
    OPT_FALCON_AIRDODGE,
    OPT_FALCON_SIDEB,

    OPT_FALCON_COUNT
};

enum options_marth {
    OPT_MARTH_UPB_EARLY,
    OPT_MARTH_JUMP,
    OPT_MARTH_SIDEB,
    OPT_MARTH_FAIR,
    OPT_MARTH_AIRDODGE,

    OPT_MARTH_COUNT
};

// Row order is the saved bit order (Edgeguard's TM_EG_RECOVERY_* masks).

enum options_yoshi {
    OPT_YOSHI_JUMP_HIGH,
    OPT_YOSHI_JUMP_LOW,
    OPT_YOSHI_AIRDODGE_LEDGE,
    OPT_YOSHI_AIRDODGE_STAGE,
    OPT_YOSHI_EGG,

    OPT_YOSHI_COUNT
};

enum options_peach {
    OPT_PEACH_FLOAT_STAGE,
    OPT_PEACH_FLOAT_LOW,
    OPT_PEACH_PARASOL,
    OPT_PEACH_BOMBER,
    OPT_PEACH_FLOAT_AERIALS,
    OPT_PEACH_AIRDODGE,

    OPT_PEACH_COUNT
};

enum options_luigi {
    OPT_LUIGI_JUMP,
    OPT_LUIGI_CYCLONE,
    OPT_LUIGI_MISSILE,
    OPT_LUIGI_UPB_EARLY,
    OPT_LUIGI_UPB_SWEETSPOT,
    OPT_LUIGI_BACKFLIP,
    OPT_LUIGI_FAST_MASH,
    OPT_LUIGI_AIRDODGE,

    OPT_LUIGI_COUNT
};

enum options_drmario {
    OPT_DRMARIO_JUMP,
    OPT_DRMARIO_TORNADO,
    OPT_DRMARIO_CAPE,
    OPT_DRMARIO_UPB_EARLY,
    OPT_DRMARIO_FAST_MASH,
    OPT_DRMARIO_AIRDODGE,

    OPT_DRMARIO_COUNT
};

enum options_iceclimbers {
    OPT_ICS_BELAY,
    OPT_ICS_SQUALL,
    OPT_ICS_FAST_MASH,
    OPT_ICS_AIRDODGE,

    OPT_ICS_COUNT
};

enum options_puff {
    OPT_PUFF_JUMP_HIGH,
    OPT_PUFF_JUMP_LOW,
    OPT_PUFF_POUND,
    OPT_PUFF_AERIALS,
    OPT_PUFF_AIRDODGE,

    OPT_PUFF_COUNT
};

enum options_samus {
    OPT_SAMUS_JUMP,
    OPT_SAMUS_BOMBS,
    OPT_SAMUS_GRAPPLE,
    OPT_SAMUS_SCREW,
    OPT_SAMUS_SCREW_HIGH,
    OPT_SAMUS_AIRDODGE,

    OPT_SAMUS_COUNT
};

enum options_pikachu {
    OPT_PIKACHU_JUMP,
    OPT_PIKACHU_BASH,
    // the ways to Quick Attack, in enum pika_way's order
    OPT_PIKACHU_OVER,
    OPT_PIKACHU_UNDER,
    OPT_PIKACHU_ONE,
    OPT_PIKACHU_FALL,
    OPT_PIKACHU_STAGE,
    OPT_PIKACHU_AIRDODGE,

    OPT_PIKACHU_COUNT
};

enum options_gamewatch {
    OPT_GAW_JUMP,
    OPT_GAW_FIRE_EARLY,
    OPT_GAW_PANIC,
    OPT_GAW_AIRDODGE,

    OPT_GAW_COUNT
};

enum options_dk {
    OPT_DK_JUMP,
    OPT_DK_SPIN_EARLY,
    OPT_DK_HEADBUTT,
    OPT_DK_AIRDODGE,

    OPT_DK_COUNT
};

enum options_link {
    OPT_LINK_JUMP,
    OPT_LINK_GRAPPLE,
    OPT_LINK_SPIN_EARLY,
    OPT_LINK_AIRDODGE,

    OPT_LINK_COUNT
};

enum options_bowser {
    OPT_BOWSER_JUMP,
    OPT_BOWSER_FORTRESS_EARLY,
    OPT_BOWSER_BOMB,
    OPT_BOWSER_AIRDODGE,

    OPT_BOWSER_COUNT
};

enum options_kirby {
    OPT_KIRBY_JUMP_HIGH,
    OPT_KIRBY_JUMP_LOW,
    OPT_KIRBY_CUTTER,
    OPT_KIRBY_CUTTER_EARLY,
    OPT_KIRBY_AERIALS,
    OPT_KIRBY_AIRDODGE,

    OPT_KIRBY_COUNT
};

enum options_ness {
    OPT_NESS_JUMP,
    OPT_NESS_LEDGE,
    OPT_NESS_STAGE,
    OPT_NESS_AIRDODGE,

    OPT_NESS_COUNT
};

// Zelda's and Mewtwo's. The first three are Sheik's (VanishAims).
enum options_vanish {
    OPT_VANISH_LEDGE,
    OPT_VANISH_STAGE,
    OPT_VANISH_HIGH,
    OPT_VANISH_JUMP,
    OPT_VANISH_AIRDODGE,

    OPT_VANISH_COUNT
};
typedef char vanish_rows[(OPT_VANISH_LEDGE == OPT_SHEIK_UPB_LEDGE && OPT_VANISH_STAGE == OPT_SHEIK_UPB_STAGE
    && OPT_VANISH_HIGH == OPT_SHEIK_UPB_HIGH) ? 1 : -1];
 
// Fox -------------------------------------------------

static EventOption RecOptions_Fox[] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Firefox Low",
        .desc = {"Allow Fox to aim his up special at the ledge",
                 "from anywhere in range. Up close, it flies",
                 "past the ledge."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Firefox Mid",
        .desc = {"Allow Fox to aim his up special to the stage."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Firefox High",
        .desc = {"Allow Fox to aim his up special high."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Firefox To Ledge",
        .desc = {"Allow Fox to up special at the ledge as soon",
                 "as he can, from wherever he is. With Double",
                 "Jump on, he sometimes jumps first."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Double Jump",
        .desc = {"Allow Fox to double jump.",
                 "The Illusion rows jump on their own."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Fast Fall",
        .desc = {"Allow Fox to fast fall."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Illusion Instant",
        .desc = {"Allow Fox to side special as soon as",
                 "hitstun ends, without jumping."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Illusion Ledge Sweetspot",
        .desc = {"Allow Fox to jump up and side special",
                 "right into the ledge, grabbing it the moment",
                 "the dash ends."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Illusion To Ledge",
        .desc = {"Allow Fox to jump up and side special",
                 "short of the ledge, then drift into it,",
                 "lingering at the edge for a few frames."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Illusion To Main Stage",
        .desc = {"Allow Fox to jump up and side special right",
                 "above the ledge, onto the main stage and",
                 "through you if you're near the ledge."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Illusion To Side Plat",
        .desc = {"Allow Fox to jump high and side special onto",
                 "the side platform. Without one, like on Final",
                 "Destination, he goes to the stage instead."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Illusion Shortest Shorten",
        .desc = {"Allow Fox to jump up close to the ledge and",
                 "side special with the earliest shorten,",
                 "grabbing the ledge out of it."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Air Dodge to Ledge",
        .desc = {"Allow Fox to air dodge to the",
                 "ledge on some attempts, straight in from",
                 "level with it or up from under it."},
    },
};
static EventMenu RecMenu_Fox = {
    .name = "Fox Recovery",
    .option_num = sizeof(RecOptions_Fox) / sizeof(EventOption),
    .options = RecOptions_Fox,
};

// Falco -------------------------------------------------

static EventOption RecOptions_Falco[] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Firebird Low",
        .desc = {"Allow Falco to aim his up special at the ledge",
                 "from anywhere in range. Up close, it flies",
                 "past the ledge."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Firebird Mid",
        .desc = {"Allow Falco to aim his up special to the stage."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Firebird High",
        .desc = {"Allow Falco to aim his up special high."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Firebird To Ledge",
        .desc = {"Allow Falco to up special at the ledge as soon",
                 "as he can, from wherever he is. With Double",
                 "Jump on, he sometimes jumps first."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Double Jump",
        .desc = {"Allow Falco to double jump.",
                 "The Phantasm rows jump on their own."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Fast Fall",
        .desc = {"Allow Falco to fast fall."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Phantasm Instant",
        .desc = {"Allow Falco to side special as soon as",
                 "hitstun ends, without jumping."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Phantasm Ledge Sweetspot",
        .desc = {"Allow Falco to jump up and side special",
                 "right into the ledge, grabbing it the moment",
                 "the dash ends."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Phantasm To Ledge",
        .desc = {"Allow Falco to jump up and side special",
                 "short of the ledge, then drift into it,",
                 "lingering at the edge for a few frames."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Phantasm To Main Stage",
        .desc = {"Allow Falco to jump up and side special right",
                 "above the ledge, onto the main stage and",
                 "through you if you're near the ledge."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Phantasm To Side Plat",
        .desc = {"Allow Falco to jump high and side special onto",
                 "the side platform. Without one, like on Final",
                 "Destination, he goes to the stage instead."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Phantasm Shortest Shorten",
        .desc = {"Allow Falco to jump up close to the ledge and",
                 "side special with the earliest shorten,",
                 "grabbing the ledge out of it."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Air Dodge to Ledge",
        .desc = {"Allow Falco to air dodge to the",
                 "ledge on some attempts, straight in from",
                 "level with it or up from under it."},
    },
};
static EventMenu RecMenu_Falco = {
    .name = "Falco Recovery",
    .option_num = sizeof(RecOptions_Falco) / sizeof(EventOption),
    .options = RecOptions_Falco,
};

// Sheik -------------------------------------------------

static EventOption RecOptions_Sheik[] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Vanish to Ledge",
        .desc = {"Allow Sheik to vanish to ledge and the",
                 "tip of the stage."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Vanish to Stage",
        .desc = {"Allow Sheik to vanish deep into stage."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Vanish High",
        .desc = {"Allow Sheik to vanish above the ledge",
                 "and to platforms."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Double Jump",
        .desc = {"Allow Sheik to double jump."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Fair",
        .desc = {"Allow Sheik to fair the player."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Amsah Tech",
        .desc = {"Allow Sheik to Amsah Tech."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Air Dodge to Ledge",
        .desc = {"Allow Sheik to air dodge to the",
                 "ledge on some attempts, straight in from",
                 "level with it or up from under it."},
    },
};

static EventMenu RecMenu_Sheik = {
    .name = "Sheik Recovery",
    .option_num = sizeof(RecOptions_Sheik) / sizeof(EventOption),
    .options = RecOptions_Sheik,
};

// Captain Falcon --------------------------------------

static EventOption RecOptions_Falcon[] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Falcon Dive",
        .desc = {"Allow Falcon to Up B."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Drift Back",
        .desc = {"Allow Falcon to drift backwards."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Double Jump",
        .desc = {"Allow Falcon to double jump."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Fast Fall",
        .desc = {"Allow Falcon to fast fall."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Falcon Kick",
        .desc = {"Allow Falcon to Down B."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Air Dodge to Ledge",
        .desc = {"Allow Captain Falcon to air dodge to the",
                 "ledge on some attempts, straight in from",
                 "level with it or up from under it."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Raptor Boost",
        .desc = {"Allow Falcon to side special to the",
                 "ledge, from high up and about 60 to 70",
                 "out. A miss leaves him helpless."},
    },
};

static EventMenu RecMenu_Falcon = {
    .name = "Falcon Recovery",
    .option_num = sizeof(RecOptions_Falcon) / sizeof(EventOption),
    .options = RecOptions_Falcon,
};

// Ganondorf -------------------------------------------

// Captain Falcon's rows with his moves' names, and what's saved of them.
static EventOption RecOptions_Ganondorf[] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Dark Dive",
        .desc = {"Allow Ganondorf to Up B."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Drift Back",
        .desc = {"Allow Ganondorf to drift backwards."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Double Jump",
        .desc = {"Allow Ganondorf to double jump."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Fast Fall",
        .desc = {"Allow Ganondorf to fast fall."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Wizard's Foot",
        .desc = {"Allow Ganondorf to Down B."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Air Dodge to Ledge",
        .desc = {"Allow Ganondorf to air dodge to the",
                 "ledge on some attempts, straight in from",
                 "level with it or up from under it."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Gerudo Dragon",
        .desc = {"Allow Ganondorf to side special to the",
                 "ledge, from high up and about 54 to 64",
                 "out. A miss leaves him helpless."},
    },
};
typedef char ganondorf_rows[(countof(RecOptions_Ganondorf) == countof(RecOptions_Falcon)) ? 1 : -1];

static EventMenu RecMenu_Ganondorf = {
    .name = "Ganondorf Recovery",
    .option_num = sizeof(RecOptions_Ganondorf) / sizeof(EventOption),
    .options = RecOptions_Ganondorf,
};

// Marth --------------------------------------

static EventOption RecOptions_Marth[] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Dolphin Slash Early",
        .desc = {"Allow Marth to Up B above the ledge."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Double Jump",
        .desc = {"Allow Marth to double jump."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Dancing Blade",
        .desc = {"Allow Marth to use SideB to recover and",
                "delay his timing."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Fair",
        .desc = {"Allow Marth to fair the player."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Air Dodge to Ledge",
        .desc = {"Allow Marth to air dodge to the",
                 "ledge on some attempts, straight in from",
                 "level with it or up from under it."},
    },
};

static EventMenu RecMenu_Marth = {
    .name = "Marth Recovery",
    .option_num = sizeof(RecOptions_Marth) / sizeof(EventOption),
    .options = RecOptions_Marth,
};

// Roy ------------------------------------------

// Marth's rows with his moves' names, and what's saved of them.
static EventOption RecOptions_Roy[] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Blazer Early",
        .desc = {"Allow Roy to Up B above the ledge."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Double Jump",
        .desc = {"Allow Roy to double jump."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Double-Edge Dance",
        .desc = {"Allow Roy to use SideB to recover and",
                 "delay his timing."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Fair",
        .desc = {"Allow Roy to fair the player."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Air Dodge to Ledge",
        .desc = {"Allow Roy to air dodge to the",
                 "ledge on some attempts, straight in from",
                 "level with it or up from under it."},
    },
};
typedef char roy_rows[(countof(RecOptions_Roy) == countof(RecOptions_Marth)) ? 1 : -1];

static EventMenu RecMenu_Roy = {
    .name = "Roy Recovery",
    .option_num = sizeof(RecOptions_Roy) / sizeof(EventOption),
    .options = RecOptions_Roy,
};

// Yoshi --------------------------------------

static EventOption RecOptions_Yoshi[] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Jump High",
        .desc = {"Allow Yoshi to double jump at or above",
                 "ledge height and drift onto the stage."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Jump Low",
        .desc = {"Allow Yoshi to save the double jump",
                 "until below the ledge."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Air Dodge to Ledge",
        .desc = {"Allow Yoshi to air dodge up to the ledge",
                 "after the double jump."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Air Dodge to Stage",
        .desc = {"Allow Yoshi to air dodge onto the stage."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Egg Toss",
        .desc = {"Allow Yoshi to throw eggs at the player",
                 "while recovering high."},
    },
};

static EventMenu RecMenu_Yoshi = {
    .name = "Yoshi Recovery",
    .option_num = sizeof(RecOptions_Yoshi) / sizeof(EventOption),
    .options = RecOptions_Yoshi,
};

// Peach --------------------------------------

static EventOption RecOptions_Peach[] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Float to Stage",
        .desc = {"Allow Peach to double jump, float at the",
                 "top and drift onto the stage."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Float Low",
        .desc = {"Allow Peach to float near ledge height."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Parasol",
        .desc = {"Allow Peach to up special to the ledge."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Peach Bomber",
        .desc = {"Allow Peach to side special toward the",
                 "stage."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Float Aerials",
        .desc = {"Allow Peach to attack the player while",
                 "floating."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Air Dodge to Ledge",
        .desc = {"Allow Peach to air dodge to the",
                 "ledge on some attempts, straight in from",
                 "level with it or up from under it."},
    },
};

static EventMenu RecMenu_Peach = {
    .name = "Peach Recovery",
    .option_num = sizeof(RecOptions_Peach) / sizeof(EventOption),
    .options = RecOptions_Peach,
};

// Luigi --------------------------------------

static EventOption RecOptions_Luigi[] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Double Jump",
        .desc = {"Allow Luigi to double jump."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Cyclone",
        .desc = {"Allow Luigi to mash down special for",
                 "height and distance before he up specials.",
                 "It lifts once each attempt."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Green Missile",
        .desc = {"Allow Luigi to side special toward the",
                 "stage. It misfires 1 time in 8, as in",
                 "the game."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Up B Early",
        .desc = {"Allow Luigi to up special onto the stage",
                 "from above the ledge."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Up B Sweetspot",
        .desc = {"Allow Luigi to line up by the ledge and up",
                 "special from so low that its top only just",
                 "reaches the ledge."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Backflip Jump Sweetspot",
        .desc = {"Allow Luigi to double jump backward, drift",
                 "back in and grab the ledge on the way down,",
                 "with no up special."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Fast Mashing",
        .desc = {"Mash B about 20 times a second instead",
                 "of about 15, for more Cyclone height."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Air Dodge to Ledge",
        .desc = {"Allow Luigi to air dodge to the",
                 "ledge on some attempts, straight in from",
                 "level with it or up from under it."},
    },
};

static EventMenu RecMenu_Luigi = {
    .name = "Luigi Recovery",
    .option_num = sizeof(RecOptions_Luigi) / sizeof(EventOption),
    .options = RecOptions_Luigi,
};

// Dr. Mario ----------------------------------

static EventOption RecOptions_DrMario[] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Double Jump",
        .desc = {"Allow Dr. Mario to double jump."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Dr. Tornado",
        .desc = {"Allow Dr. Mario to mash down special for",
                 "height. Only the first one each airtime",
                 "lifts."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Cape Stall",
        .desc = {"Allow Dr. Mario to side special to stall",
                 "and change the timing."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Up B Early",
        .desc = {"Allow Dr. Mario to up special onto the",
                 "stage from above the ledge."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Fast Mashing",
        .desc = {"Mash B about 15 times a second instead",
                 "of about 10."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Air Dodge to Ledge",
        .desc = {"Allow Dr. Mario to air dodge to the",
                 "ledge on some attempts, straight in from",
                 "level with it or up from under it."},
    },
};

static EventMenu RecMenu_DrMario = {
    .name = "Dr. Mario Recovery",
    .option_num = sizeof(RecOptions_DrMario) / sizeof(EventOption),
    .options = RecOptions_DrMario,
};

// Mario ----------------------------------------

// Dr. Mario's rows, and what's saved of them.
static EventOption RecOptions_Mario[] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Double Jump",
        .desc = {"Allow Mario to double jump."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Mario Tornado",
        .desc = {"Allow Mario to mash down special for",
                 "height. Only the first one each airtime",
                 "lifts."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Cape Stall",
        .desc = {"Allow Mario to side special to stall",
                 "and change the timing."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Up B Early",
        .desc = {"Allow Mario to up special onto the",
                 "stage from above the ledge."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Fast Mashing",
        .desc = {"Mash B about 15 times a second instead",
                 "of about 10."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Air Dodge to Ledge",
        .desc = {"Allow Mario to air dodge to the",
                 "ledge on some attempts, straight in from",
                 "level with it or up from under it."},
    },
};
typedef char mario_rows[(countof(RecOptions_Mario) == countof(RecOptions_DrMario)) ? 1 : -1];

static EventMenu RecMenu_Mario = {
    .name = "Mario Recovery",
    .option_num = sizeof(RecOptions_Mario) / sizeof(EventOption),
    .options = RecOptions_Mario,
};

// Ice Climbers -------------------------------

static EventOption RecOptions_IceClimbers[] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Belay",
        .desc = {"Allow the Ice Climbers to up special when",
                 "Nana is close enough to help."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Squall Hammer",
        .desc = {"Allow the Ice Climbers to mash side",
                 "special for height and distance."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Fast Mashing",
        .desc = {"Mash B about 15 times a second instead",
                 "of about 10. Squall Hammer can't lift",
                 "more than once every 7 frames."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Air Dodge to Ledge",
        .desc = {"Allow the Ice Climbers to air dodge to the",
                 "ledge on some attempts, straight in from",
                 "level with it or up from under it."},
    },
};

static EventMenu RecMenu_IceClimbers = {
    .name = "Ice Climbers Recovery",
    .option_num = sizeof(RecOptions_IceClimbers) / sizeof(EventOption),
    .options = RecOptions_IceClimbers,
};

// Jigglypuff ---------------------------------

static EventOption RecOptions_Puff[] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Jump High",
        .desc = {"Allow Jigglypuff to jump above the ledge",
                 "and drift onto the stage."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Jump Low",
        .desc = {"Allow Jigglypuff to save jumps and stay",
                 "near ledge height."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Pound",
        .desc = {"Allow Jigglypuff to side special toward",
                 "the stage."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Aerials",
        .desc = {"Allow Jigglypuff to attack the player",
                 "when they get close."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Air Dodge to Ledge",
        .desc = {"Allow Jigglypuff to air dodge to the",
                 "ledge on some attempts, straight in from",
                 "level with it or up from under it."},
    },
};

static EventMenu RecMenu_Puff = {
    .name = "Jigglypuff Recovery",
    .option_num = sizeof(RecOptions_Puff) / sizeof(EventOption),
    .options = RecOptions_Puff,
};

// Samus --------------------------------------

static EventOption RecOptions_Samus[] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Double Jump",
        .desc = {"Allow Samus to double jump."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Bomb Jumps",
        .desc = {"Allow Samus to lay bombs to stall and",
                 "drift toward the stage."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Grapple",
        .desc = {"Allow Samus to tether to the ledge. A",
                 "miss leaves Samus helpless, so it's",
                 "only used from where it reaches."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Screw Attack",
        .desc = {"Allow Samus to up special to the ledge."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Screw Attack High",
        .desc = {"Allow Samus to up special onto the stage",
                 "from near ledge height."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Air Dodge to Ledge",
        .desc = {"Allow Samus to air dodge to the",
                 "ledge on some attempts, straight in from",
                 "level with it or up from under it."},
    },
};

static EventMenu RecMenu_Samus = {
    .name = "Samus Recovery",
    .option_num = sizeof(RecOptions_Samus) / sizeof(EventOption),
    .options = RecOptions_Samus,
};

// Pikachu ---------------------------------------------

static EventOption RecOptions_Pikachu[] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Double Jump",
        .desc = {"Allow the CPU to double jump."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Skull Bash",
        .desc = {"Allow the CPU to side special to get closer",
                 "from far out, then up special."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Up B Over the Ledge",
        .desc = {"Allow the CPU to zip up past the ledge, then",
                 "use the second zip to snap down to it.",
                 "The angles are different every time."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Up B Under the Ledge",
        .desc = {"Allow the CPU to zip to beside or just under",
                 "the ledge, then use the second zip to snap",
                 "to it."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Up B One Zip",
        .desc = {"Allow the CPU to go to the ledge with only",
                 "the first zip of his up special."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Up B Two Zips, Then Fall",
        .desc = {"Allow the CPU to end the second zip next to",
                 "the ledge and fall to it."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Up B To Stage",
        .desc = {"Allow the CPU to up special onto the stage",
                 "or a side platform."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Air Dodge to Ledge",
        .desc = {"Allow the CPU to air dodge to the",
                 "ledge on some attempts, straight in from",
                 "level with it or up from under it."},
    },
};

static EventMenu RecMenu_Pikachu = {
    .name = "Pikachu Recovery",
    .option_num = sizeof(RecOptions_Pikachu) / sizeof(EventOption),
    .options = RecOptions_Pikachu,
};

// Pichu has the same moves, so he shares Pikachu's rows, and what's saved of them.
static EventMenu RecMenu_Pichu = {
    .name = "Pichu Recovery",
    .option_num = sizeof(RecOptions_Pikachu) / sizeof(EventOption),
    .options = RecOptions_Pikachu,
};

// Mr. Game & Watch -----------------------------

static EventOption RecOptions_GameWatch[] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Double Jump",
        .desc = {"Allow Mr. Game & Watch to double jump."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Fire Early",
        .desc = {"Allow Mr. Game & Watch to up special onto",
                 "the stage from above the ledge."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Oil Panic Stall",
        .desc = {"Allow Mr. Game & Watch to down special to",
                 "stop his fall and change the timing."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Air Dodge to Ledge",
        .desc = {"Allow Mr. Game & Watch to air dodge to the",
                 "ledge on some attempts, straight in from",
                 "level with it or up from under it."},
    },
};

static EventMenu RecMenu_GameWatch = {
    .name = "Mr. Game & Watch Recovery",
    .option_num = sizeof(RecOptions_GameWatch) / sizeof(EventOption),
    .options = RecOptions_GameWatch,
};

// Donkey Kong ---------------------------------------

static EventOption RecOptions_DK[] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Double Jump",
        .desc = {"Allow Donkey Kong to double jump."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Spinning Kong Early",
        .desc = {"Allow Donkey Kong to up special onto the",
                 "stage from above the ledge."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Headbutt Stall",
        .desc = {"Allow Donkey Kong to side special to stop",
                 "his fall and change the timing."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Air Dodge to Ledge",
        .desc = {"Allow Donkey Kong to air dodge to the",
                 "ledge on some attempts, straight in from",
                 "level with it or up from under it."},
    },
};

static EventMenu RecMenu_DK = {
    .name = "Donkey Kong Recovery",
    .option_num = sizeof(RecOptions_DK) / sizeof(EventOption),
    .options = RecOptions_DK,
};

// Link and Young Link --------------------------------

static EventOption RecOptions_Link[] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Double Jump",
        .desc = {"Allow the CPU to double jump."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Grapple",
        .desc = {"Allow the CPU to tether to the ledge. A",
                 "miss leaves him helpless, so it's only",
                 "used from where it reaches."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Spin Attack Early",
        .desc = {"Allow the CPU to up special onto the",
                 "stage from above the ledge."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Air Dodge to Ledge",
        .desc = {"Allow the CPU to air dodge to the",
                 "ledge on some attempts, straight in from",
                 "level with it or up from under it."},
    },
};

static EventMenu RecMenu_Link = {
    .name = "Link Recovery",
    .option_num = sizeof(RecOptions_Link) / sizeof(EventOption),
    .options = RecOptions_Link,
};

// Young Link has the same moves, so he shares Link's rows, and what's saved of them.
static EventMenu RecMenu_YoungLink = {
    .name = "Young Link Recovery",
    .option_num = sizeof(RecOptions_Link) / sizeof(EventOption),
    .options = RecOptions_Link,
};

// Bowser --------------------------------

static EventOption RecOptions_Bowser[] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Double Jump",
        .desc = {"Allow the CPU to double jump."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Fortress Early",
        .desc = {"Allow the CPU to up special onto the",
                 "stage from above the ledge."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Bowser Bomb to Ledge",
        .desc = {"Allow the CPU to down special from right",
                 "outside the ledge. It hangs in the air,",
                 "then drops straight to the ledge."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Air Dodge to Ledge",
        .desc = {"Allow the CPU to air dodge to the",
                 "ledge on some attempts, straight in from",
                 "level with it or up from under it."},
    },
};

static EventMenu RecMenu_Bowser = {
    .name = "Bowser Recovery",
    .option_num = sizeof(RecOptions_Bowser) / sizeof(EventOption),
    .options = RecOptions_Bowser,
};

// Kirby ---------------------------------

static EventOption RecOptions_Kirby[] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Jump High",
        .desc = {"Allow Kirby to jump above the ledge",
                 "and drift onto the stage."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Jump Low",
        .desc = {"Allow Kirby to save jumps and stay",
                 "near ledge height."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Final Cutter",
        .desc = {"Allow Kirby to up special to the ledge",
                 "from under it, sometimes with jumps",
                 "still left."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Final Cutter Early",
        .desc = {"Allow Kirby to up special onto the",
                 "stage from above the ledge."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Aerials",
        .desc = {"Allow Kirby to attack the player",
                 "when they get close."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Air Dodge to Ledge",
        .desc = {"Allow Kirby to air dodge to the",
                 "ledge on some attempts, straight in from",
                 "level with it or up from under it."},
    },
};

static EventMenu RecMenu_Kirby = {
    .name = "Kirby Recovery",
    .option_num = sizeof(RecOptions_Kirby) / sizeof(EventOption),
    .options = RecOptions_Kirby,
};

// Ness ----------------------------------

static EventOption RecOptions_Ness[] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Double Jump",
        .desc = {"Allow the CPU to double jump."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "PK Thunder to Ledge",
        .desc = {"Allow Ness to hit himself with PK",
                 "Thunder and fly to the ledge."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "PK Thunder to Stage",
        .desc = {"Allow Ness to hit himself with PK",
                 "Thunder and fly onto the stage."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Air Dodge to Ledge",
        .desc = {"Allow the CPU to air dodge to the",
                 "ledge on some attempts, straight in from",
                 "level with it or up from under it."},
    },
};

static EventMenu RecMenu_Ness = {
    .name = "Ness Recovery",
    .option_num = sizeof(RecOptions_Ness) / sizeof(EventOption),
    .options = RecOptions_Ness,
};

// Zelda ---------------------------------------------

static EventOption RecOptions_Zelda[] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Farore's to Ledge",
        .desc = {"Allow Zelda to Farore's Wind to the",
                 "ledge and the tip of the stage."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Farore's to Stage",
        .desc = {"Allow Zelda to Farore's Wind deep",
                 "into stage."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Farore's High",
        .desc = {"Allow Zelda to Farore's Wind above",
                 "the ledge and to platforms."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Double Jump",
        .desc = {"Allow Zelda to double jump."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Air Dodge to Ledge",
        .desc = {"Allow Zelda to air dodge to the",
                 "ledge on some attempts, straight in from",
                 "level with it or up from under it."},
    },
};

static EventMenu RecMenu_Zelda = {
    .name = "Zelda Recovery",
    .option_num = sizeof(RecOptions_Zelda) / sizeof(EventOption),
    .options = RecOptions_Zelda,
};

// Mewtwo --------------------------------------------

static EventOption RecOptions_Mewtwo[] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Teleport to Ledge",
        .desc = {"Allow Mewtwo to Teleport to the",
                 "ledge and the tip of the stage."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Teleport to Stage",
        .desc = {"Allow Mewtwo to Teleport deep",
                 "into stage."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Teleport High",
        .desc = {"Allow Mewtwo to Teleport above",
                 "the ledge and to platforms."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Double Jump",
        .desc = {"Allow Mewtwo to double jump."},
        .val = 1,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Air Dodge to Ledge",
        .desc = {"Allow Mewtwo to air dodge to the",
                 "ledge on some attempts, straight in from",
                 "level with it or up from under it."},
    },
};

static EventMenu RecMenu_Mewtwo = {
    .name = "Mewtwo Recovery",
    .option_num = sizeof(RecOptions_Mewtwo) / sizeof(EventOption),
    .options = RecOptions_Mewtwo,
};

EventMenu *RecoveryMenus[] = {
    &RecMenu_Mario,
    &RecMenu_Fox,
    &RecMenu_Falcon,
    &RecMenu_DK,
    &RecMenu_Kirby,
    &RecMenu_Bowser,
    &RecMenu_Link,
    &RecMenu_Sheik,
    &RecMenu_Ness,
    &RecMenu_Peach,
    &RecMenu_IceClimbers, // POPO
    0, // NANA
    &RecMenu_Pikachu,
    &RecMenu_Samus,
    &RecMenu_Yoshi,
    &RecMenu_Puff,
    &RecMenu_Mewtwo,
    &RecMenu_Luigi,
    &RecMenu_Marth,
    &RecMenu_Zelda,
    &RecMenu_YoungLink,
    &RecMenu_DrMario,
    &RecMenu_Falco,
    &RecMenu_Pichu,
    &RecMenu_GameWatch,
    &RecMenu_Ganondorf,
    &RecMenu_Roy,
};

// Helper FNs ---------------------------------------------

u32 RecoveryMenuOptFlags(GOBJ *cpu) {
    FighterData *cpu_data = cpu->userdata;
    EventMenu *menu = RecoveryMenus[cpu_data->kind];
    if (menu == 0)
        return 0;

    u32 opt_flags = 0;
    for (u32 opt = 0; opt < (u32)menu->option_num; ++opt)
        opt_flags |= (u32)menu->options[opt].val << opt;
    return opt_flags;
}

static inline float Progress(float n, float a, float b) { return (n - a) / (b - a); }
static inline bool Within(float a, float b, float tolerance) { return fabs(b - a) < tolerance; }

static int HitstunEnded(GOBJ *fighter) {
    FighterData *data = fighter->userdata;
    float hitstun;
    memcpy(&hitstun, &data->state_var.state_var1, sizeof(float));
    return hitstun == 0.0;
}

static int InHitstunAnim(int state) {
    return ASID_DAMAGEHI1 <= state && state <= ASID_DAMAGEFLYROLL;
}

static bool IsAirActionable(GOBJ *fighter) {
    FighterData *data = fighter->userdata;
    
    // ensure airborne
    if (data->phys.air_state == 0)
        return false;

    int state = data->state_id;

    if (InHitstunAnim(state)) {
        if (HitstunEnded(fighter))
            return true;
        
        FtDamage *dmg = (FtDamage *)&data->state_var;
        if (dmg->is_meteor && dmg->meteor_lockout == 0)
            return true;
    }
    
    if (state == ASID_PASSIVEWALL && data->TM.state_frame > 5)
        return true;
        
    if (state == ASID_PASSIVEWALLJUMP)
        return true;
        
    if (ASID_ATTACKAIRN <= state && state <= ASID_ATTACKAIRLW && data->flags.past_iasa)
        return true;

    return (ASID_JUMPF <= state && state <= ASID_FALLAERIALB)
        || state == ASID_DAMAGEFALL;
}

static float Vec2_Distance(Vec2 *a, Vec2 *b) {
    float dx = a->X - b->X;
    float dy = a->Y - b->Y;
    return sqrtf(dx*dx + dy*dy);
}

static float Vec2_Length(Vec2 *a) {
    float x = a->X;
    float y = a->Y;
    return sqrtf(x*x + y*y);
}

static void PhysStep(FighterData *data, Vec2 *pos, Vec2 *vel) {
    float gravity = data->phys.air_state == 0 ? 0.f : data->attr.gravity;
    float min_y_vel = data->flags.is_fastfall ?
        -data->attr.fastfall_velocity
        : -data->attr.terminal_velocity;
        
    pos->X += vel->X;
    pos->Y += vel->Y;
    vel->Y -= gravity;
    vel->Y = fmax(vel->Y, min_y_vel);
}

static Vec2 SimulatePhys(FighterData *data, int future) {
    Vec2 pos = { data->phys.pos.X, data->phys.pos.Y };
    Vec2 vel = { data->phys.self_vel.X, data->phys.self_vel.Y };
    for (int i = 0; i < future; ++i)
        PhysStep(data, &pos, &vel);
    
    return pos;
}

static bool SimulatePhys_CanReachPoint(FighterData *data, Vec2 target) {
    if (data->phys.air_state == 0) return false; 

    Vec2 pos = { data->phys.pos.X, data->phys.pos.Y };
    Vec2 vel = { data->phys.self_vel.X, data->phys.self_vel.Y };
    
    float dir = sign(target.X - pos.X);
    if (sign(vel.X) != dir)
        return false;
    
    while (target.Y < pos.Y || vel.Y >= 0.f)
        PhysStep(data, &pos, &vel);
        
    return dir != sign(target.X - pos.X);
}

static float ProjectedDistance(FighterData *a, FighterData *b, int future) {
    Vec2 a_future = SimulatePhys(a, future);
    Vec2 b_future = SimulatePhys(b, future);
    return Vec2_Distance(&a_future, &b_future);
}

// Spacies ------------------------------------------------

#define SP_UPB_CHANCE 12
#define SP_JUMP_CHANCE_BELOW_LEDGE 4
#define SP_JUMP_CHANCE_ABOVE_LEDGE 30
#define SP_FASTFALL_CHANCE 8

#define SP_SWEETSPOT_OFFSET_X 16
#define SP_SWEETSPOT_OFFSET_Y 5

// Side-B (Illusion / Phantasm). From the decompiled move (ftfoxspecials.c) and
// the NTSC 1.02 special attributes, which Fox and Falco share but for the dash:
// - Startup: Y speed 0, X speed divided by 1.5 (0x28), then 0.05 (0x2C) slower
//   a frame. No fall for 15 frames (0x24), then 1/60 (0x30) a frame. Fox's
//   runs 19 physics frames (a 1/6 drop), Falco's 15 (none).
// - Dash: three steps of 78/4 (Fox) or 60/4 (Falco) times the model scale, at
//   a fixed height. A fresh B on its first two frames ends it before the first
//   step (see sweetspot.c).
// - Endlag: 2.0 (0x3C) forward, 0.07 (0x40) slower a frame. No fall for 5
//   frames (0x44), then 0.08 (0x48) a frame. Then special fall.
// - The grab box (mpcoll.c) spans cliffgrab_y_offset +/- half of cliffgrab_height
//   above the feet (8.5 to 17.5) and reaches cliffgrab_width past the front of
//   the ECB, whose bottom must still be outside the ledge and under it. Holding
//   down refuses the grab (ftCliffCommon_80081298).
// - The game only looks for a ledge on a frame the fighter moved down (mpcoll.c).
//   The dash and the endlag's first five frames are level, so the dash never
//   grabs: the earliest grab out of one is the endlag's sixth frame. And all
//   three steps always run: one that reaches the box keeps going, into the wall
//   if the ECB's front point finds one, and under the stage if it doesn't.
#define SP_FOX_STARTUP_FRAMES 19
#define SP_FALCO_STARTUP_FRAMES 15
#define SP_ENDLAG_FRAMES 40
#define SP_ATTR(ft, offset) (((float *)(ft)->special_attributes)[(offset) / sizeof(float)])

#define ASID_SPECIALAIRS 0x15F // the dash

// The ECB's front point in the dash, posed from the ISO's skeletons and
// SpecialAirS: how high over the feet and how far ahead of them. It's what meets
// the wall, and at that height Battlefield's wall is only 6 tall.
#define SP_FOX_DASH_ECB_Y 5.5f
#define SP_FOX_DASH_ECB_FRONT 3.f
#define SP_FALCO_DASH_ECB_Y 6.05f
#define SP_FALCO_DASH_ECB_FRONT 3.8f
// The game wants the feet outside the ledge to grab it. A wall that stops them
// closer than this doesn't count: it slopes inward, and the fall slides them
// under. With no wall, a dash ending this close is under the ledge before it
// can grab it.
#define SP_WALL_MARGIN 0.5f
#define SP_LIP_MARGIN 2.f

// The endlag's first grab can come on frame 6. A sweetspot grabs right there or
// a frame later. To Ledge's endlag drifts in for longer: 9 to 14 frames where it
// aims, and never fewer than 8 when it side-Bs.
#define SP_LINGER_FEWEST 8
#define SP_LINGER_AIM_MIN 9
#define SP_LINGER_AIM_MAX 14
#define SP_ENDLAG_FIRST_GRAB 6

// Ledge Sweetspot's dash height. High enough for the front point to find the
// wall on every legal stage, or, from the band's low end, for the simulation to
// see the dash stop short of a wall that isn't there.
#define SP_SWEETSPOT_LO -13.5f
#define SP_SWEETSPOT_HI -6.5f

enum spacie_plan {
    SP_PLAN_NONE,        // not chosen yet this attempt
    SP_PLAN_UPB,         // the up special logic, also used with nothing checked
    SP_PLAN_FF_LEDGE,    // Firefox To Ledge, and the last resort: a side-B from
                         // too low only goes under the stage
    // one per side-B row, in row order
    SP_PLAN_INSTANT,
    SP_PLAN_SWEETSPOT,
    SP_PLAN_TO_LEDGE,
    SP_PLAN_TO_STAGE,
    SP_PLAN_TO_PLAT,
    SP_PLAN_SHORTEN,
};

typedef struct SpaciePlan {
    int kind;
    float lo, hi;    // side-B with the feet this high above the ledge (for
                     // To Main Stage, the height of the dash itself)
    float aim;       // and this far outside it when the dash starts
    float jump_at;   // double jump on the way down past this height
    bool shorten;    // B again on the dash's first frame
    bool jump_first; // Firefox To Ledge: double jump before the up special,
    int jump_wait;   // and let it rise this many frames
} SpaciePlan;

static SpaciePlan sp_plan = { SP_PLAN_NONE };

// Positions are relative to the CPU's ledge: `out` is how far outside it
// (negative over the stage), `h` how far above it. X speeds are toward the stage.
typedef struct SpacieGeo {
    Vec2 ledge;
    float dir;            // 1 when the stage is to the right
    float out, h;
    float vx, vy;         // own speed
    float kbx, kby;       // knockback still carrying the CPU
    float reach;          // how far past the feet the ledge-grab box reaches
    bool has_plat;
    float plat_h;         // the side platform's height
    float plat_near;      // and the outs of its ends
    float plat_far;
} SpacieGeo;

enum sideb_result {
    SIDEB_NOTHING = -1,
    SIDEB_MISS,
    SIDEB_GRAB, // only from SideBStep; the simulation names the part
    SIDEB_GRAB_STARTUP,
    SIDEB_GRAB_DASH,
    SIDEB_GRAB_ENDLAG,
    SIDEB_LAND_STAGE,
    SIDEB_LAND_PLAT,
};

typedef struct SideBSim {
    const SpacieGeo *g;
    float out, h, kbx, kby;
    float box_lo, box_hi, bottom, decay;
    float front, reach; // the ECB's front point, and the grab box's
    bool no_grab;
    float stop; // the wall: it can't get closer than this. -1: none, under the lip
} SideBSim;

static bool OneIn(int n) { return HSD_Randi(n) == 0; }
static float SpacieRand(float lo, float hi) { return lo + (hi - lo) * HSD_Randf(); }

static int SpacieStartupFrames(FighterData *ft) {
    return ft->kind == FTKIND_FOX ? SP_FOX_STARTUP_FRAMES : SP_FALCO_STARTUP_FRAMES;
}

static float SpacieDashStep(FighterData *ft) {
    float step = (ft->kind == FTKIND_FOX ? 78.f : 60.f) / 4.f;
    return step * ft->attr.model_scaling * ft->scale.Y;
}

static float SpacieSlow(float speed, float by) {
    return speed > 0.f ? fmax(speed - by, 0.f) : fmin(speed + by, 0.f);
}

// How far the startup carries the CPU toward the stage from X speed vx.
static float SpacieStartupDrift(FighterData *ft, float vx) {
    float drift = 0.f;
    vx /= SP_ATTR(ft, 0x28);
    for (int i = SpacieStartupFrames(ft); i > 0; --i) {
        vx = SpacieSlow(vx, SP_ATTR(ft, 0x2C));
        drift += vx;
    }
    return drift;
}

// How far the endlag carries the CPU in its first `frames` frames.
static float SpacieEndlagDrift(FighterData *ft, int frames) {
    float speed = SP_ATTR(ft, 0x3C), drift = 0.f;
    while (frames-- > 0 && (speed -= SP_ATTR(ft, 0x40)) > 0.f)
        drift += speed;
    return drift;
}

// Endlag frames until the CPU has fallen `drop`.
static int SpacieEndlagFallFrames(FighterData *ft, float drop) {
    float vy = 0.f, fallen = 0.f;
    int delay = SP_ATTR(ft, 0x44), n = 0;
    while (fallen < drop && n < SP_ENDLAG_FRAMES) {
        if (delay > 0)
            --delay;
        else
            vy += SP_ATTR(ft, 0x48);
        fallen += vy;
        ++n;
    }
    return n;
}

// The double jump's rise, and how many frames it rises for. Gravity applies
// on its first frame (ftCo_JumpAerial_Enter_Basic).
static float SpacieJumpRise(FighterData *ft, int *frames) {
    float speed = ft->attr.jump_v_initial_velocity * ft->attr.air_jump_v_multiplier;
    float rise = 0.f;
    int n = 0;
    while ((speed -= ft->attr.gravity) > 0.f && n < 120) {
        rise += speed;
        ++n;
    }
    *frames = n;
    return rise;
}

// Frames for the feet to fall from h to `to`, from Y speed vy.
static int SpacieFallFrames(FighterData *ft, float h, float vy, float to) {
    int n = 0;
    while (h > to && n < 300) {
        vy = fmax(vy - ft->attr.gravity, -ft->attr.terminal_velocity);
        h += vy;
        ++n;
    }
    return n;
}

// The one-way platform on this ledge's half of the stage nearest the ledge,
// like Battlefield's side platforms. Live vertices, so it follows Fountain of
// Dreams' platforms; Final Destination has none.
static void SpacieFindPlatform(SpacieGeo *g) {
    g->has_plat = false;
    CollDataStage *stage = *stc_colldata;
    CollLine *lines = *stc_collline;
    CollVert *verts = *stc_collvert;
    if (!stage || !lines || !verts)
        return;
    for (int i = 0; i < stage->line_num; ++i) {
        CollLineDesc *line = lines[i].desc;
        // native MapLine.lo_flags LINE_FLAG_PLATFORM is 0x0100
        if (!line || !line->is_floor || line->disabled || !(((u8 *)line)[0xE] & 1)
            || !GrColl_CheckIfLineEnabled(i)
            || line->vert_prev < 0 || line->vert_next < 0
            || line->vert_prev >= stage->vert_num || line->vert_next >= stage->vert_num)
            continue;
        Vec2 a = verts[line->vert_prev].pos_curr;
        Vec2 b = verts[line->vert_next].pos_curr;
        float out_a = (g->ledge.X - a.X) * g->dir;
        float out_b = (g->ledge.X - b.X) * g->dir;
        float near = fmax(out_a, out_b), far = fmin(out_a, out_b);
        float h = (a.Y + b.Y) * 0.5f - g->ledge.Y;
        bool this_half = (a.X + b.X) * 0.5f * g->dir < -10.f;
        if (!this_half || near - far < 10.f || h < 5.f || h > 80.f)
            continue;
        if (!g->has_plat || near > g->plat_near) {
            g->has_plat = true;
            g->plat_h = h;
            g->plat_near = near;
            g->plat_far = far;
        }
    }
}

static SpacieGeo SpacieGetGeo(FighterData *ft) {
    SpacieGeo g;
    float x = ft->phys.pos.X;
    g.dir = x > 0.f ? -1.f : 1.f;
    g.ledge = ledge_positions[x > 0.f];
    g.out = (g.ledge.X - x) * g.dir;
    g.h = ft->phys.pos.Y - g.ledge.Y;
    g.vx = ft->phys.self_vel.X * g.dir;
    g.vy = ft->phys.self_vel.Y;
    g.kbx = ft->phys.kb_vel.X * g.dir;
    g.kby = ft->phys.kb_vel.Y;
    CollData *coll = &ft->coll_data;
    float front = g.dir > 0.f ? coll->ecbCurr_right.X : -coll->ecbCurr_left.X;
    g.reach = front + coll->cliffgrab_width;
    SpacieFindPlatform(&g);
    return g;
}

// How far inland of the ledge the side of the stage is at height `depth` (under
// the ledge, so negative). Walls and undersides both count: under Battlefield's
// lip that's far inland, and a dash there goes under the stage.
static float SpacieWallInset(const SpacieGeo *g, float depth) {
    CollDataStage *stage = *stc_colldata;
    CollLine *lines = *stc_collline;
    CollVert *verts = *stc_collvert;
    if (!stage || !lines || !verts)
        return 0.f;
    float inset = 1000.f;
    for (int i = 0; i < stage->line_num; ++i) {
        CollLineDesc *line = lines[i].desc;
        // skip one-way platforms, as SpacieFindPlatform finds them
        if (!line || line->is_floor || line->disabled || (((u8 *)line)[0xE] & 1)
            || !GrColl_CheckIfLineEnabled(i)
            || line->vert_prev < 0 || line->vert_next < 0
            || line->vert_prev >= stage->vert_num || line->vert_next >= stage->vert_num)
            continue;
        Vec2 a = verts[line->vert_prev].pos_curr;
        Vec2 b = verts[line->vert_next].pos_curr;
        float ya = a.Y - g->ledge.Y, yb = b.Y - g->ledge.Y;
        if (fmin(ya, yb) > depth || fmax(ya, yb) < depth)
            continue;
        float t = ya == yb ? 0.f : (depth - ya) / (yb - ya);
        float in = (a.X + (b.X - a.X) * t - g->ledge.X) * g->dir;
        if (in > -5.f && in < inset)
            inset = in;
    }
    return inset;
}

static void SpacieKnockbackStep(float *kbx, float *kby, float decay) {
    float kb = sqrtf(*kbx * *kbx + *kby * *kby);
    if (kb <= decay) {
        *kbx = *kby = 0.f;
    } else {
        *kbx -= decay * *kbx / kb;
        *kby -= decay * *kby / kb;
    }
}

// Whether a frame down from out0 and h0 has the ledge in its box, going the way
// the game does: at most 6 at a time, looking for the ledge after each. A corner
// of the whole frame's box isn't enough.
static bool SweepGrabs(const SideBSim *s, float out0, float h0) {
    float x = s->out - out0, y = s->h - h0;
    int steps = fmax(fabs(x), fabs(y)) / 6.f + 1.f;
    x /= steps;
    y /= steps;
    for (float out = out0, h = h0; steps > 0; --steps, out += x, h += y) {
        if (fmin(out, out + x) <= s->reach && h + y + s->box_lo <= 0.f && 0.f <= h + s->box_hi
            && h + y + s->bottom < 0.f)
            return true;
    }
    return false;
}

// Move one frame by (vx, vy) plus the knockback left, which decays like the
// game's, and say what the frame ended in.
static int SideBStep(SideBSim *s, float vx, float vy) {
    float out0 = s->out, h0 = s->h;
    SpacieKnockbackStep(&s->kbx, &s->kby, s->decay);
    s->out = fmax(s->out - vx - s->kbx, s->stop);
    s->h += vy + s->kby;

    // Only a frame that moved down can grab. The box covers that frame's sweep,
    // so a fast step can't skip the ledge.
    if (!s->no_grab && s->h < h0 && s->out > 0.f && fmin(s->out, out0) <= s->reach
        && fmin(s->h, h0) + s->box_lo <= 0.f && 0.f <= fmax(s->h, h0) + s->box_hi
        && s->h + s->bottom < 0.f && SweepGrabs(s, out0, h0))
        return SIDEB_GRAB;

    const SpacieGeo *g = s->g;
    if (g->has_plat && h0 + s->bottom >= g->plat_h && s->h + s->bottom < g->plat_h
        && g->plat_far <= s->out && s->out <= g->plat_near)
        return SIDEB_LAND_PLAT;

    // Inside the ledge and under it: onto the stage from above, or into the wall.
    if (s->out <= 0.f && s->h + s->bottom < 0.f)
        return h0 + s->bottom >= 0.f ? SIDEB_LAND_STAGE : SIDEB_MISS;
    // No wall here, so nothing stops it going under the stage.
    if (s->stop == -1.f && s->out < SP_LIP_MARGIN && s->h + s->bottom < 0.f)
        return SIDEB_MISS;
    return SIDEB_NOTHING;
}

// The side of the stage, read once an attempt.
#define EDGE_WALL_COUNT 32
#define EDGE_WALL_STEP 3.f
static float edge_walls[EDGE_WALL_COUNT];
static float edge_walls_dir; // the side they were read on, 0 for none

// How far inland of the ledge the side of the stage is at `h`, under it.
static float EdgeWall(const SpacieGeo *g, float h) {
    if (edge_walls_dir != g->dir) {
        edge_walls_dir = g->dir;
        for (int i = 0; i < EDGE_WALL_COUNT; ++i)
            edge_walls[i] = SpacieWallInset(g, -i * EDGE_WALL_STEP - 0.5f);
    }
    float at = fclamp((-h - 0.5f) / EDGE_WALL_STEP, 0.f, EDGE_WALL_COUNT - 1.001f);
    int i = at;
    return edge_walls[i] + (edge_walls[i + 1] - edge_walls[i]) * (at - i);
}

// How close a frame's move can get. The side of the stage stops the ECB's front
// point, `side_y` over the feet, and the corner at the ledge its lower edge,
// which slopes from there down to its bottom.
static void EdgeStop(SideBSim *s, float in, float up, float side_y) {
    float tip = s->h + side_y, feet = s->h + s->bottom;
    s->stop = -1000.f;
    if (feet >= 0.f && feet + up < 0.f && s->out - in * feet / -up <= 0.f) {
        // The feet are on the stage first.
    } else if (tip + up < 0.f) {
        s->stop = s->front - EdgeWall(s->g, tip + up);
    } else if (feet + up < 0.f) {
        s->stop = s->front * (feet + up) / (s->bottom - side_y);
    } else if (feet < 0.f) {
        // Going up past it: into the side first, or over it?
        if (s->out - in * -feet / up < 0.f || (tip < 0.f && s->out - in * -tip / up < s->front))
            s->stop = s->front;
    }
}

// The stick for a direction. One close to an axis is on it, and one a little farther
// off it is only as close as the deadzone lets it be, so its length isn't quite 1.
#define STICK_TILT_MIN 0.29f

static float StickAxis(float axis) {
    if (fabs(axis) < STICK_TILT_MIN * 0.5f)
        return 0.f;
    return fabs(axis) < STICK_TILT_MIN ? (axis < 0.f ? -STICK_TILT_MIN : STICK_TILT_MIN) : axis;
}

static Vec2 StickToward(float x, float y) {
    Vec2 v = { x, y };
    if (Vec2_Length(&v) < 0.01f)
        return (Vec2) { 0.f, 1.f };
    Vec2_Normalize(&v);
    return (Vec2) { StickAxis(v.X), StickAxis(v.Y) };
}

static s8 StickByte(float axis) { return (s8)(fclamp(axis, -1.f, 1.f) * (axis < 0.f ? 128.f : 127.f)); }
// What the game reads of it.
static float StickRead(float axis) { return StickByte(axis) / (axis < 0.f ? 128.f : 127.f); }

// Flying a move in his head. The grab box counts as this much smaller all around.
#define FLY_GRAB_MARGIN 0.75f

typedef struct EcbShape { float front, bottom, side_y; } EcbShape; // scripts/fighter_ecb_pose.py

static void FlyShape(SideBSim *s, FighterData *ft, EcbShape ecb) {
    s->front = ecb.front;
    s->bottom = ecb.bottom;
    s->reach = ecb.front + ft->coll_data.cliffgrab_width - FLY_GRAB_MARGIN;
}

static SideBSim FlyFrom(FighterData *ft, const SpacieGeo *g, float out, float h, EcbShape ecb) {
    CollData *coll = &ft->coll_data;
    float half = coll->cliffgrab_height * 0.5f - FLY_GRAB_MARGIN;
    SideBSim s = {
        .g = g, .out = out, .h = h,
        .box_lo = coll->cliffgrab_y_offset - half, .box_hi = coll->cliffgrab_y_offset + half,
    };
    FlyShape(&s, ft, ecb);
    return s;
}

static int FlyStep(SideBSim *s, float vx, float vy, EcbShape ecb) {
    EdgeStop(s, vx, vy, ecb.side_y);
    return SideBStep(s, vx, vy);
}

// The fall after a move, holding in at up to `max`. `frames` ends it early.
static int FlyFall(FighterData *ft, SideBSim *s, float *vx, float *vy, float max, int frames, EcbShape ecb) {
    float accel = ft->attr.aerial_drift_stick_mult + ft->attr.aerial_drift_base;
    int result = SIDEB_NOTHING;
    while (frames-- > 0 && result == SIDEB_NOTHING) {
        if (*vy <= 0.f && s->h + s->box_hi <= 0.f)
            return SIDEB_MISS;
        *vy = fmax(*vy - ft->attr.gravity, -ft->attr.terminal_velocity);
        *vx = *vx > max ? fmax(*vx - ft->attr.aerial_friction, max) : fmin(*vx + accel, max);
        result = FlyStep(s, *vx, *vy, ecb);
    }
    return result;
}

// Where he'll be in this many frames, falling and drifting in, but no closer
// than `lineup` out once he's under the ledge.
static SpacieGeo FallAhead(FighterData *ft, const SpacieGeo *g, int frames, float lineup) {
    SpacieGeo later = *g;
    float max = ft->attr.aerial_drift_max;
    float accel = ft->attr.aerial_drift_stick_mult + ft->attr.aerial_drift_base;
    float lowest = ft->flags.is_fastfall ? -ft->attr.fastfall_velocity : -ft->attr.terminal_velocity;
    while (frames-- > 0) {
        later.vy = fmax(later.vy - ft->attr.gravity, lowest);
        later.vx = fmin(later.vx + accel, fmax(later.vx, max));
        SpacieKnockbackStep(&later.kbx, &later.kby, (*stc_ftcommon)->kb_frameDecay);
        later.out -= later.vx + later.kbx;
        later.h += later.vy + later.kby;
        if (later.h < 0.f && later.out < lineup) {
            later.out = fmin(lineup, later.out + later.vx + later.kbx);
            later.vx = 0.f;
        }
    }
    return later;
}

// When to go for a move that only makes it from some places.
#define GO_LAST_FRAMES 3 // now, if it won't work this many frames on
#define GO_LOOKS 4       // when it doesn't work now, look 10, 20, 30 and 40 frames on

static u32 UpBReaches(FighterData *ft, u32 opt_flags, const SpacieGeo *g);

enum go { GO_WAIT, GO_NOW, GO_NEVER }; // never: not from anywhere he'll fall to
typedef u32 (*WorksFn)(FighterData *ft, u32 opt_flags, const SpacieGeo *g);

static int go_wait; // it works in this many frames, so just fall until then
static int go_look; // how far ahead he's looked without finding one, a step a frame

// Whether the CPU's still alive there, with a little room for a move to start.
#define GO_BLAST_ROOM 6.f
static bool AboveBlast(const SpacieGeo *g, float h) {
    return g->ledge.Y + h > Stage_GetBlastzoneBottom() + GO_BLAST_ROOM;
}

// One in `chance` a frame while it works, and always at the last moment. With no
// chance, only then.
static int GoTiming(FighterData *ft, u32 opt_flags, const SpacieGeo *g, WorksFn works, int chance, float lineup) {
    if (go_wait > 0) {
        --go_wait;
        return GO_WAIT;
    }
    if (works(ft, opt_flags, g)) {
        go_look = 0;
        if (chance && OneIn(chance))
            return GO_NOW;
        SpacieGeo soon = FallAhead(ft, g, GO_LAST_FRAMES, lineup);
        if (AboveBlast(g, soon.h) && works(ft, opt_flags, &soon))
            return GO_WAIT;
        // It can work again from lower.
        for (int look = 1; look <= GO_LOOKS; ++look) {
            soon = FallAhead(ft, g, look * 10, lineup);
            if (!AboveBlast(g, soon.h))
                break;
            if (works(ft, opt_flags, &soon)) {
                go_wait = look * 10 - GO_LAST_FRAMES;
                return GO_WAIT;
            }
        }
        return GO_NOW;
    }
    // A look a frame, since flying a move takes a while. A table's are all at once.
    do {
        if (++go_look > GO_LOOKS) {
            go_look = 0;
            return GO_NEVER;
        }
        SpacieGeo later = FallAhead(ft, g, go_look * 10, lineup);
        if (AboveBlast(g, later.h) && works(ft, opt_flags, &later)) {
            go_wait = go_look * 10 - GO_LAST_FRAMES;
            go_look = 0;
        }
    } while (works == UpBReaches && go_look);
    return GO_WAIT;
}

// An air dodge along the stick: escapeair_vel (PlCo 0x338), less a tenth every
// frame until its gravity frame, then a fall. It can land the whole time, but only
// the helpless fall after it can grab.
#define DODGE_SPEED 3.1f
#define DODGE_SLOW 0.9f
#define DODGE_ANGLES 13 // 10 degrees each, from 30 down to straight up
static const EcbShape dodge_ecb = { 2.f, 2.5f, 5.f };
static const EcbShape dodge_ecb_ness = { 2.2f, 0.8f, 2.4f }; // He curls up, so the wall meets him lower.

static Vec2 DodgeAim(int i) {
    float angle = (i * 10.f - 30.f) * M_PI / 180.f;
    return StickToward(cos(angle), sin(angle));
}

static int FlyDodge(FighterData *ft, const SpacieGeo *g, Vec2 aim) {
    AirDodgeFrames frames;
    if (!AirDodge_GetFrames(ft->kind, &frames))
        return SIDEB_MISS;
    EcbShape ecb = ft->kind == FTKIND_NESS ? dodge_ecb_ness : dodge_ecb;
    SideBSim s = FlyFrom(ft, g, g->out, g->h, ecb);
    s.no_grab = true;
    s.kbx = g->kbx; // The dodge keeps what's left of it.
    s.kby = g->kby;
    s.decay = (*stc_ftcommon)->kb_frameDecay;
    Vec2_Normalize(&aim);
    float vx = DODGE_SPEED * aim.X, vy = DODGE_SPEED * aim.Y;
    int result;
    for (int i = 0; i < frames.gravity; ++i) {
        vx *= DODGE_SLOW;
        vy *= DODGE_SLOW;
        if ((result = FlyStep(&s, vx, vy, ecb)) != SIDEB_NOTHING)
            return result;
    }
    result = FlyFall(ft, &s, &vx, &vy, ft->attr.aerial_drift_max, frames.end - frames.gravity, ecb);
    if (result != SIDEB_NOTHING)
        return result;
    s.no_grab = ft->facing_direction * g->dir < 0.f;
    result = FlyFall(ft, &s, &vx, &vy, ft->attr.aerial_drift_max, 200, ecb);
    return result == SIDEB_NOTHING ? SIDEB_MISS : result;
}

// Bowser's Whirling Fortress: its own rise and fall for 50 frames, then a helpless
// one. He grabs facing either way. It's held in the whole way for the stage, and like
// WaitStick for the ledge. He carries so much drift that slowing down for it early can
// leave him short, so once he's low he holds in until it's in reach.
#define KP_FORTRESS_FRAMES 50
#define KP_HOLD_H 8.f
#define KP_HOLD_OUT 17.f
static float WaitIn(FighterData *ft, float out, float vx);
static float FortressIn(FighterData *ft, float out, float h, float vx) {
    return h < KP_HOLD_H && out > KP_HOLD_OUT ? 1.f : WaitIn(ft, out, vx);
}

static const EcbShape kp_ecb = { 2.f, 1.4f, 4.f }; // his front at its shortest
static int FlyFortress(FighterData *ft, const SpacieGeo *g, bool to_ledge) {
    SideBSim s = FlyFrom(ft, g, g->out, g->h, kp_ecb);
    s.kbx = g->kbx;
    s.kby = g->kby;
    s.decay = (*stc_ftcommon)->kb_frameDecay;
    float vx = g->vx, vy = SP_ATTR(ft, 0x54);
    float accel = SP_ATTR(ft, 0x6C), max = SP_ATTR(ft, 0x64);
    float gravity = SP_ATTR(ft, 0x58), lowest = -SP_ATTR(ft, 0x5C);
    for (int i = 0; vy > 0.f || s.h + s.box_hi > 0.f; ++i) {
        if (i == KP_FORTRESS_FRAMES) {
            accel = ft->attr.aerial_drift_stick_mult + ft->attr.aerial_drift_base;
            max = ft->attr.aerial_drift_max;
            gravity = ft->attr.gravity;
            lowest = -ft->attr.terminal_velocity;
        }
        float in = to_ledge ? FortressIn(ft, s.out, s.h, vx) : 1.f;
        if (in < 0.f)
            vx = fmax(vx - accel, -max);
        else if (in == 0.f || vx > max)
            vx = SpacieSlow(vx, ft->attr.aerial_friction);
        else if (i > 0)
            vx = fmin(vx + accel, max);
        vy = fmax(vy - gravity, lowest);
        int result = FlyStep(&s, vx, vy, kp_ecb);
        if (result != SIDEB_NOTHING)
            return result;
    }
    return SIDEB_MISS;
}

// His Bowser Bomb hangs for 31 frames, slowing down, then drops 7.5 a frame, and
// only grabs a ledge he faces, once he's dropping. He tucks his legs up while he
// hangs, so he can drift in over the ledge and land.
#define KP_BOMB_FRAMES 31
#define KP_BOMB_TUCK 8
static const EcbShape kp_tuck_ecb = { 4.4f, 14.f, 17.5f };
static const EcbShape kp_drop_ecb = { 3.f, 6.4f, 10.f }; // a unit short, since he passes it so fast
#define KP_BOMB_NEAR 1.5f // of the ledge: any closer and he can land
static bool BombGrabs(FighterData *ft, const SpacieGeo *g) {
    if (ft->facing_direction * g->dir <= 0.f)
        return false;
    SideBSim s = FlyFrom(ft, g, g->out, g->h, kp_ecb);
    s.kbx = g->kbx;
    s.kby = g->kby;
    s.decay = (*stc_ftcommon)->kb_frameDecay;
    s.no_grab = true;
    float vx = g->vx * SP_ATTR(ft, 0x80), vy = g->vy * SP_ATTR(ft, 0x84);
    for (int i = 0; i < 2 * KP_BOMB_FRAMES; ++i) {
        EcbShape ecb = i < KP_BOMB_TUCK ? kp_ecb : i < KP_BOMB_FRAMES ? kp_tuck_ecb : kp_drop_ecb;
        FlyShape(&s, ft, ecb);
        vy = fmax(vy - SP_ATTR(ft, 0x8C), -SP_ATTR(ft, 0x90));
        vx = SpacieSlow(vx, SP_ATTR(ft, 0x88));
        if (i >= KP_BOMB_FRAMES) {
            vy = SP_ATTR(ft, 0x94);
            vx = 0.f;
            s.no_grab = false;
        }
        int result = FlyStep(&s, vx, vy, ecb);
        if (s.out < KP_BOMB_NEAR)
            return false;
        if (result != SIDEB_NOTHING)
            return result == SIDEB_GRAB;
    }
    return false;
}

// The angles that work from here, a bit each: to the ledge, or to land.
static u32 Dodges(FighterData *ft, const SpacieGeo *g, bool to_ledge) {
    u32 works = 0;
    for (int i = 0; i < DODGE_ANGLES; ++i) {
        int result = FlyDodge(ft, g, DodgeAim(i));
        if (to_ledge ? result == SIDEB_GRAB : result == SIDEB_LAND_STAGE || result == SIDEB_LAND_PLAT)
            works |= 1 << i;
    }
    return works;
}

// Whether this attempt goes for the ledge with an air dodge, jump or not. With no
// attempts of its own it would hardly ever happen, since a jump saved for later
// gets most of them back.
#define DODGE_PLAN_CHANCE 3
static int dodge_plan = -1; // -1 until it's chosen
static int ledge_jump = -1; // JumpToLedge's, the same
static int ledge_jumping;
static bool dr_home;        // this Dr. Tornado goes right to the ledge

static bool DodgePlanned(void) {
    if (dodge_plan < 0)
        dodge_plan = OneIn(DODGE_PLAN_CHANCE);
    return dodge_plan;
}

// Air dodge with any of the angles that work, one in `chance` a frame, or now if
// `last` and it won't work soon. Whether he did.
#define DODGE_FAR 60.f
#define DODGE_LOW -45.f

// The angles that work, once it's time to go.
static u32 DodgeTime(FighterData *ft, const SpacieGeo *g, bool to_ledge, int chance, bool last) {
    if (g->out > DODGE_FAR || g->h < DODGE_LOW || g->out < 0.f)
        return 0;
    bool now = OneIn(chance);
    if (!now && !last)
        return 0;
    u32 works = Dodges(ft, g, to_ledge);
    if (works && !now) {
        SpacieGeo soon = FallAhead(ft, g, GO_LAST_FRAMES, 10.f);
        if (Dodges(ft, &soon, to_ledge))
            return 0;
    }
    return works;
}

static bool DodgeThink(FighterData *ft, const SpacieGeo *g, bool to_ledge, int chance, bool last) {
    u32 works = DodgeTime(ft, g, to_ledge, chance, last);
    if (!works)
        return false;
    int angle;
    do angle = HSD_Randi(DODGE_ANGLES); while (!(works & 1 << angle));
    Vec2 aim = DodgeAim(angle);
    Press(ft, PAD_TRIGGER_R);
    SetStick(ft, aim.X * g->dir, aim.Y);
    return true;
}

static void SteerHome(FighterData *ft, const SpacieGeo *g);

static bool DodgeState(int state) {
    return state == ASID_ESCAPEAIR || (ASID_FALLSPECIAL <= state && state <= ASID_FALLSPECIALB);
}

// In the dodge and the fall after it: in, as FlyDodge has it, until the ledge is
// over his grab box.
static void DodgeSteer(FighterData *ft, const SpacieGeo *g) {
    if (g->h + ft->coll_data.cliffgrab_y_offset + ft->coll_data.cliffgrab_height * 0.5f > 0.f)
        SetStick(ft, g->dir, 0.f);
    else
        SteerHome(ft, g);
}

// Everyone's Air Dodge to Ledge row but Yoshi's, whose own code has it. He goes
// after his double jump, or taps out of tumble first, since he can't air dodge in it.
#define DODGE_HOME_CHANCE 8
#define DODGE_TAP_FRAMES 2 // the stick let go of, then tapped in
static bool dodging;
static int dodge_tap; // frames left of tapping out

static int DodgeRow(int kind) {
    switch (kind) {
        case FTKIND_FOX:
        case FTKIND_FALCO: return OPT_SPACIES_AIRDODGE;
        case FTKIND_SHEIK: return OPT_SHEIK_AIRDODGE;
        case FTKIND_FALCON:
        case FTKIND_GANONDORF: return OPT_FALCON_AIRDODGE;
        case FTKIND_MARTH:
        case FTKIND_ROY: return OPT_MARTH_AIRDODGE;
        case FTKIND_PEACH: return OPT_PEACH_AIRDODGE;
        case FTKIND_LUIGI: return OPT_LUIGI_AIRDODGE;
        case FTKIND_MARIO:
        case FTKIND_DRMARIO: return OPT_DRMARIO_AIRDODGE;
        case FTKIND_POPO: return OPT_ICS_AIRDODGE;
        case FTKIND_JIGGLYPUFF: return OPT_PUFF_AIRDODGE;
        case FTKIND_SAMUS: return OPT_SAMUS_AIRDODGE;
        case FTKIND_PIKACHU:
        case FTKIND_PICHU: return OPT_PIKACHU_AIRDODGE;
        case FTKIND_GAW: return OPT_GAW_AIRDODGE;
        case FTKIND_DK: return OPT_DK_AIRDODGE;
        case FTKIND_LINK:
        case FTKIND_YOUNGLINK: return OPT_LINK_AIRDODGE;
        case FTKIND_BOWSER: return OPT_BOWSER_AIRDODGE;
        case FTKIND_KIRBY: return OPT_KIRBY_AIRDODGE;
        case FTKIND_NESS: return OPT_NESS_AIRDODGE;
        case FTKIND_ZELDA:
        case FTKIND_MEWTWO: return OPT_VANISH_AIRDODGE;
    }
    return -1;
}

static void ClearInputs(FighterData *ft) {
    ft->cpu.held = 0;
    ft->cpu.lstickX = ft->cpu.lstickY = 0;
    ft->cpu.cstickX = ft->cpu.cstickY = 0;
}

// Whether he's doing it, instead of the rest of his recovery.
static bool AirDodgeHome(GOBJ *cpu, u32 opt_flags) {
    FighterData *ft = cpu->userdata;
    int state = ft->state_id, row = DodgeRow(ft->kind);
    if (row < 0)
        return false;
    if (ft->flags.hitlag || ft->phys.air_state == 0) {
        dodge_plan = -1;
        dodge_tap = 0;
        dodging = false;
        return false;
    }
    if (!OptEnabled(row))
        return false;

    SpacieGeo g = SpacieGetGeo(ft);
    if (dodging && DodgeState(state)) {
        ClearInputs(ft);
        DodgeSteer(ft, &g);
        return true;
    }
    dodging = false;
    if (!IsAirActionable(cpu) || !DodgePlanned())
        return false;

    if (state == ASID_DAMAGEFALL || InHitstunAnim(state)) {
        SpacieGeo out = FallAhead(ft, &g, DODGE_TAP_FRAMES + 1, 10.f);
        if (dodge_tap == 0 && DodgeTime(ft, &out, true, DODGE_HOME_CHANCE, true))
            dodge_tap = DODGE_TAP_FRAMES;
        if (dodge_tap == 0)
            return false;
        ClearInputs(ft);
        if (--dodge_tap == 0)
            SetStick(ft, g.dir, 0.f);
        return true;
    }
    dodge_tap = 0;
    int held = ft->cpu.held;
    ft->cpu.held = 0;
    dodging = DodgeThink(ft, &g, true, DODGE_HOME_CHANCE, true);
    if (!dodging)
        ft->cpu.held = held;
    return dodging;
}

// Where a side-B started this frame ends: a ledge grab (in the startup, dash
// or endlag, with the endlag frame), a landing, or a miss, and the height the
// dash runs at. `shorten` presses B again on the dash's first frame. The press
// takes effect this frame: Event_Think runs before Fighter_procInput.
static int SimulateSideB(FighterData *ft, const SpacieGeo *g, bool shorten, int *frame, float *dash_h) {
    CollData *coll = &ft->coll_data;
    SideBSim s = {
        .g = g, .out = g->out, .h = g->h, .kbx = g->kbx, .kby = g->kby,
        .box_lo = coll->cliffgrab_y_offset - coll->cliffgrab_height * 0.5f,
        .box_hi = coll->cliffgrab_y_offset + coll->cliffgrab_height * 0.5f,
        .bottom = coll->ecbCurr_bot.Y,
        .decay = (*stc_ftcommon)->kb_frameDecay,
        .reach = g->reach,
        .stop = -1000.f,
    };
    float terminal = ft->attr.terminal_velocity;
    int result;
    *frame = 0;
    *dash_h = g->h;

    float vx = g->vx / SP_ATTR(ft, 0x28), vy = 0.f;
    int delay = SP_ATTR(ft, 0x24);
    for (int i = SpacieStartupFrames(ft); i > 0; --i) {
        if (delay > 0)
            --delay;
        else
            vy = fmax(vy - SP_ATTR(ft, 0x30), -terminal);
        vx = SpacieSlow(vx, SP_ATTR(ft, 0x2C));
        if ((result = SideBStep(&s, vx, vy)) != SIDEB_NOTHING)
            return result == SIDEB_GRAB ? SIDEB_GRAB_STARTUP : result;
    }

    *dash_h = s.h;

    // The wall at the height of the ECB's front point. Over the ledge there's
    // no wall to meet.
    bool fox = ft->kind == FTKIND_FOX;
    float tip = s.h + (fox ? SP_FOX_DASH_ECB_Y : SP_FALCO_DASH_ECB_Y);
    if (tip < 0.f)
        s.stop = (fox ? SP_FOX_DASH_ECB_FRONT : SP_FALCO_DASH_ECB_FRONT) - SpacieWallInset(g, tip);
    if (tip < 0.f && s.stop < SP_WALL_MARGIN)
        s.stop = -1.f;

    // A frame before the steps, or only that frame when shortened.
    float step = SpacieDashStep(ft);
    for (int i = 0; i <= (shorten ? 0 : 3); ++i) {
        if ((result = SideBStep(&s, i ? step : 0.f, 0.f)) != SIDEB_NOTHING)
            return result == SIDEB_GRAB ? SIDEB_GRAB_DASH : result;
    }

    vx = SP_ATTR(ft, 0x3C);
    vy = 0.f;
    delay = SP_ATTR(ft, 0x44);
    for (int i = 1; i <= SP_ENDLAG_FRAMES; ++i) {
        if (delay > 0)
            --delay;
        else
            vy = fmax(vy - SP_ATTR(ft, 0x48), -terminal);
        vx = SpacieSlow(vx, SP_ATTR(ft, 0x40));
        if ((result = SideBStep(&s, vx, vy)) != SIDEB_NOTHING) {
            *frame = i;
            return result == SIDEB_GRAB ? SIDEB_GRAB_ENDLAG : result;
        }
    }
    return SIDEB_MISS;
}

// Whether a side-B started this frame ends the way the plan wants.
static bool SpacieSideBWorks(FighterData *ft, const SpacieGeo *g, const SpaciePlan *p) {
    int frame;
    float dash_h;
    int result = SimulateSideB(ft, g, p->shorten, &frame, &dash_h);
    switch (p->kind) {
        case SP_PLAN_SWEETSPOT: return result == SIDEB_GRAB_ENDLAG && frame < SP_LINGER_FEWEST;
        case SP_PLAN_TO_LEDGE: return result == SIDEB_GRAB_ENDLAG && frame >= SP_LINGER_FEWEST;
        case SP_PLAN_SHORTEN: return result == SIDEB_GRAB_ENDLAG;
        case SP_PLAN_TO_STAGE:
            return result == SIDEB_LAND_STAGE && p->lo <= dash_h && dash_h <= p->hi;
        case SP_PLAN_TO_PLAT: return result == SIDEB_LAND_PLAT;
    }
    return false;
}

// Out at the dash's start for a side-B started from here, past where the
// knockback left will still carry the CPU.
static float SpacieDashStartOut(FighterData *ft, const SpacieGeo *g) {
    float kb = sqrtf(g->kbx * g->kbx + g->kby * g->kby);
    float carry = g->kbx * kb / (2.f * (*stc_ftcommon)->kb_frameDecay);
    return g->out - SpacieStartupDrift(ft, g->vx) - carry;
}

// The height the knockback left will still add.
static float SpacieCarryUp(const SpacieGeo *g) {
    if (g->kby <= 0.f)
        return 0.f;
    float kb = sqrtf(g->kbx * g->kbx + g->kby * g->kby);
    return g->kby * kb / (2.f * (*stc_ftcommon)->kb_frameDecay);
}

// How far the CPU drifts in `frames` frames holding one way from X speed v
// that way (ftCommon_CalcSelfAccel_DriftFrom).
static float SpacieDriftReach(FighterData *ft, float v, int frames) {
    float accel = ft->attr.aerial_drift_stick_mult + ft->attr.aerial_drift_base;
    float max = ft->attr.aerial_drift_max, drift = 0.f;
    while (frames-- > 0) {
        v = v + accel > max ? fmax(v - ft->attr.aerial_friction, max) : v + accel;
        drift += v;
    }
    return drift;
}

// Whether the CPU can still drift to the plan's aim by its last pass through
// the height band, saving the double jump for as late as it still reaches.
static bool SpacieCanReach(FighterData *ft, const SpacieGeo *g, const SpaciePlan *p) {
    if (p->kind == SP_PLAN_INSTANT)
        return true;
    bool can_jump = ft->jump.jumps_used < ft->attr.max_jumps;
    int rise_frames;
    float rise = SpacieJumpRise(ft, &rise_frames);
    float latest_jump = p->lo - rise + 3.f;
    float vy = g->vy + g->kby;
    // The top of a rise already underway; jumping there goes highest.
    float peak = g->h + SpacieCarryUp(g) + (vy > 0.f ? vy * vy / (2.f * ft->attr.gravity) : 0.f);
    int frames;
    if (can_jump) {
        if (peak + rise < p->lo)
            return false;
        frames = SpacieFallFrames(ft, g->h, vy, latest_jump) + rise_frames;
    } else if (g->h >= p->lo) {
        frames = SpacieFallFrames(ft, g->h, vy, p->lo);
    } else {
        if (peak < p->lo)
            return false;
        frames = vy / ft->attr.gravity;
    }
    float need = SpacieDashStartOut(ft, g) - p->aim; // > 0: must drift in
    return fabs(need) <= SpacieDriftReach(ft, need > 0.f ? g->vx : -g->vx, frames) + 3.f;
}

// Of a plan's aims (each with or without the earliest shorten), a random one
// the CPU can reach, or else the nearest.
static void SpaciePickAim(FighterData *ft, const SpacieGeo *g, SpaciePlan *p,
                          const float *aims, const bool *shortens, int n) {
    float here = SpacieDashStartOut(ft, g);
    int first = HSD_Randi(n), nearest = 0;
    for (int i = 0; i < n; ++i) {
        int k = (first + i) % n;
        p->aim = aims[k];
        p->shorten = shortens[k];
        if (SpacieCanReach(ft, g, p))
            return;
        if (fabs(aims[i] - here) < fabs(aims[nearest] - here))
            nearest = i;
    }
    p->aim = aims[nearest];
    p->shorten = shortens[nearest];
}

// Where and how high each plan side-Bs from, a little different every attempt.
static SpaciePlan SpacieMakePlan(FighterData *ft, const SpacieGeo *g, int kind) {
    SpaciePlan p = { .kind = kind };
    float step = SpacieDashStep(ft);
    float dash = 3.f * step;
    int rise_frames;
    float rise = SpacieJumpRise(ft, &rise_frames);
    switch (kind) {
        case SP_PLAN_SWEETSPOT: {
            // One, two or three steps from where the endlag's first grab has
            // the ledge in the box. A wall stops the steps left over.
            float first_grab = SpacieEndlagDrift(ft, SP_ENDLAG_FIRST_GRAB);
            p.lo = SP_SWEETSPOT_LO;
            p.hi = SP_SWEETSPOT_HI;
            float inside = first_grab + SpacieRand(SP_LIP_MARGIN + 1.f, g->reach - 3.f);
            float aims[] = { step + inside, 2.f * step + inside, dash + inside };
            bool shortens[] = { false, false, false };
            SpaciePickAim(ft, g, &p, aims, shortens, countof(aims));
            break;
        }
        case SP_PLAN_TO_LEDGE: {
            // The dash (whole, or shortened at once when close) ends short of
            // the ledge, and the endlag drifts in for a few frames.
            int linger = SP_LINGER_AIM_MIN + HSD_Randi(SP_LINGER_AIM_MAX - SP_LINGER_AIM_MIN + 1);
            float endlag = g->reach + SpacieEndlagDrift(ft, linger);
            p.lo = -13.5f;
            p.hi = -9.f;
            float aims[] = { dash + endlag, endlag };
            bool shortens[] = { false, true };
            SpaciePickAim(ft, g, &p, aims, shortens, countof(aims));
            break;
        }
        case SP_PLAN_SHORTEN:
            // Close enough that the endlag alone reaches the ledge.
            p.lo = -15.f;
            p.hi = -6.f;
            p.aim = g->reach + SpacieRand(3.f, 8.f);
            p.shorten = true;
            break;
        case SP_PLAN_TO_STAGE: {
            // The dash runs right above the ledge, from near where the CPU is.
            // It can start a little past a full dash: the endlag carries it
            // the rest of the way.
            float here = SpacieDashStartOut(ft, g) + SpacieRand(-8.f, 8.f);
            p.lo = 1.f;
            p.hi = 5.f;
            p.aim = fclamp(here, 4.f, dash + 6.f);
            // Through a player standing near the ledge, when it can get there.
            FighterData *hmn = Fighter_GetGObj(0)->userdata;
            float hmn_out = (g->ledge.X - hmn->phys.pos.X) * g->dir;
            if (hmn->phys.air_state == 0 && hmn_out <= 0.f && hmn_out > 10.f - dash) {
                SpaciePlan through = p;
                through.aim = fclamp(here, fmax(4.f, hmn_out + 6.f), hmn_out + dash - 6.f);
                if (SpacieCanReach(ft, g, &through))
                    p.aim = through.aim;
            }
            break;
        }
        case SP_PLAN_TO_PLAT: {
            // Land in the platform's middle from the band's middle: the endlag
            // drifts on until the fall reaches the platform.
            p.lo = g->plat_h + 3.f;
            p.hi = g->plat_h + 9.f;
            float drop = (p.lo + p.hi) * 0.5f - g->plat_h + ft->coll_data.ecbCurr_bot.Y;
            float drift = SpacieEndlagDrift(ft, SpacieEndlagFallFrames(ft, drop));
            p.aim = (g->plat_near + g->plat_far) * 0.5f + drift + dash;
            break;
        }
    }
    p.jump_at = SpacieRand(p.lo - rise + 4.f, p.lo - 6.f);
    return p;
}

static bool SpacieUpBChecked(u32 opt_flags) {
    return OptEnabled(OPT_SPACIES_FF_LOW) || OptEnabled(OPT_SPACIES_FF_MID)
        || OptEnabled(OPT_SPACIES_FF_HIGH);
}

// With Double Jump on, half the attempts jump first, and however they get a jump,
// they up special at a random point in its rise. It's what varies the angle.
static SpaciePlan SpacieFirefoxPlan(FighterData *ft, u32 opt_flags) {
    int rise_frames;
    SpacieJumpRise(ft, &rise_frames);
    return (SpaciePlan) {
        .kind = SP_PLAN_FF_LEDGE,
        .jump_first = OptEnabled(OPT_SPACIES_JUMP) && HSD_Randi(2) == 0,
        .jump_wait = rise_frames / 3 + HSD_Randi(rise_frames - rise_frames / 3),
    };
}

// When the checked side-B rows can't make it and no Firefox row is checked:
// the first side-B that still can, or Firefox To Ledge.
static SpaciePlan SpacieBestEffortPlan(FighterData *ft, u32 opt_flags, const SpacieGeo *g) {
    static const u8 order[] = { SP_PLAN_SWEETSPOT, SP_PLAN_TO_STAGE, SP_PLAN_SHORTEN, SP_PLAN_TO_LEDGE };
    for (u32 i = 0; i < countof(order); ++i) {
        SpaciePlan p = SpacieMakePlan(ft, g, order[i]);
        if (SpacieCanReach(ft, g, &p))
            return p;
    }
    return SpacieFirefoxPlan(ft, opt_flags);
}

// Each attempt picks one checked side-B row the CPU can still reach, or the
// up special logic as one more choice when a Firefox row is checked.
static void SpacieChoosePlan(FighterData *ft, u32 opt_flags, const SpacieGeo *g) {
    SpaciePlan choices[OPT_SPACIES_COUNT];
    int n = 0;
    bool any_sideb = false;
    for (int opt = OPT_SPACIES_SIDEB_INSTANT; opt <= OPT_SPACIES_SIDEB_SHORTEN; ++opt) {
        if (!OptEnabled(opt))
            continue;
        any_sideb = true;
        int kind = SP_PLAN_INSTANT + opt - OPT_SPACIES_SIDEB_INSTANT;
        if (kind == SP_PLAN_TO_PLAT && !g->has_plat)
            kind = SP_PLAN_TO_STAGE;
        SpaciePlan plan = SpacieMakePlan(ft, g, kind);
        if (SpacieCanReach(ft, g, &plan))
            choices[n++] = plan;
    }
    if (OptEnabled(OPT_SPACIES_FF_LEDGE))
        choices[n++] = SpacieFirefoxPlan(ft, opt_flags);
    if (SpacieUpBChecked(opt_flags) || (n == 0 && !any_sideb))
        choices[n++] = (SpaciePlan) { .kind = SP_PLAN_UPB };
    if (n == 0)
        choices[n++] = SpacieBestEffortPlan(ft, opt_flags, g);
    sp_plan = choices[HSD_Randi(n)];
}

static void SpacieFallBack(FighterData *ft, u32 opt_flags, const SpacieGeo *g) {
    sp_plan = OptEnabled(OPT_SPACIES_FF_LEDGE) ? SpacieFirefoxPlan(ft, opt_flags)
        : SpacieUpBChecked(opt_flags) ? (SpaciePlan) { .kind = SP_PLAN_UPB }
        : SpacieBestEffortPlan(ft, opt_flags, g);
}

static void SpacieSideB(FighterData *ft, const SpacieGeo *g) {
    SetStick(ft, g->dir, 0.f);
    Press(ft, PAD_BUTTON_B);
}

// One actionable frame of a side-B plan: side-B once the simulation agrees,
// else drift toward the aim and double jump to get back up to the band.
// False when the plan fell through to another this frame.
static bool SpacieSideBThink(FighterData *ft, u32 opt_flags, const SpacieGeo *g) {
    SpaciePlan *p = &sp_plan;
    if (p->kind == SP_PLAN_INSTANT) {
        SpacieSideB(ft, g);
        return true;
    }
    // Knockback left lifts the CPU through the startup, so To Main Stage goes
    // by where the dash will run, not by where the press is.
    bool in_band = p->kind == SP_PLAN_TO_STAGE || (p->lo <= g->h && g->h <= p->hi);
    if (in_band && SpacieSideBWorks(ft, g, p)) {
        SpacieSideB(ft, g);
        return true;
    }

    bool can_jump = ft->jump.jumps_used < ft->attr.max_jumps;
    bool rising = g->vy + g->kby > 0.f;
    int rise_frames;
    float rise = SpacieJumpRise(ft, &rise_frames);
    float off = SpacieDashStartOut(ft, g) - p->aim; // > 0: too far out
    float stick_x = off > 2.f ? g->dir : off < -2.f ? -g->dir : 0.f;

    if (g->h < p->lo && !rising) {
        if (!can_jump || g->h + rise + SpacieCarryUp(g) < p->lo) {
            SpacieFallBack(ft, opt_flags, g);
            return false;
        }
        // Jump at the planned height if the rise is time enough to drift the
        // rest of the way, or at the last height it still reaches the band.
        bool drift_in_time = fabs(off) <= ft->attr.aerial_drift_max * rise_frames * 0.8f;
        if (g->h <= p->lo - rise + 4.f || (g->h <= p->jump_at && drift_in_time)) {
            Press(ft, PAD_BUTTON_Y);
            SetStick(ft, fclamp(off / 8.f, -1.f, 1.f) * g->dir, 0.f);
            return true;
        }
    }
    if (can_jump && !SpacieCanReach(ft, g, p)) {
        SpacieFallBack(ft, opt_flags, g);
        return false;
    }

    float stick_y = 0.f;
    if (
        OptEnabled(OPT_SPACIES_FASTFALL)
        && !ft->flags.is_fastfall
        && g->vy < 0.f
        && g->h > p->hi + 15.f
    )
        stick_y = -1.f;
    SetStick(ft, stick_x, stick_y);
    return true;
}

// Firefox To Ledge: up special as soon as a shot can get there, from wherever
// the CPU is, so it comes in from a different angle every attempt. The travel is
// a fixed distance (0x68 frames at 0x74, slowing 0x78 a frame from frame 0x70),
// and only a frame that moved down can grab, so there are two shots:
// - From over the grab spot, straight at it. It's angled down, so it grabs on
//   the way, in either direction, however far it had left to go.
// - From under it, a rise can't grab, and at the ledge it'd carry on over it. So
//   it aims straight over the ledge, as far as the travel goes, and falls in. The
//   fall (SpecialHiFall) grabs in either direction, and can drift.
// The charge first: no fall for 0x54 frames, then 0x60 a frame, and X speed
// divided by 0x58 then 0x5C slower a frame, with no drift.
#define SP_FF_CHARGE_FRAMES 42
// Where a shot goes for: the middle of the box, and out from the wall.
#define SP_FF_OUT 9.f
#define SP_FF_H -13.f
// The smallest stick past the deadzone, on either axis. A shot is dead on an axis
// or about 16 degrees off it, and nothing in between.
#define SP_FF_TILT_MIN 0.29f
#define SP_FF_SLOPE_MIN 0.3f // the same limit, as drop over run
// Jumping first from higher than this would only make it wait longer.
#define SP_FF_JUMP_MAX_H 30.f

static float SpacieFirefoxTravel(FighterData *ft) {
    float speed = SP_ATTR(ft, 0x74), travel = 0.f;
    int slow_from = SP_ATTR(ft, 0x70), frames = SP_ATTR(ft, 0x68);
    for (int i = 1; i <= frames; ++i) {
        if (i >= slow_from)
            speed -= SP_ATTR(ft, 0x78);
        travel += speed;
    }
    return travel;
}

// Where a Firefox pressed now launches from.
static void SpacieChargeEnd(FighterData *ft, const SpacieGeo *g, float *out, float *h) {
    float vx = g->vx / SP_ATTR(ft, 0x58), vy = 0.f, kbx = g->kbx, kby = g->kby;
    int delay = SP_ATTR(ft, 0x54);
    *out = g->out;
    *h = g->h;
    for (int i = SP_FF_CHARGE_FRAMES; i > 0; --i) {
        if (delay > 0)
            --delay;
        else
            vy = fmax(vy - SP_ATTR(ft, 0x60), -ft->attr.terminal_velocity);
        vx = SpacieSlow(vx, SP_ATTR(ft, 0x5C));
        SpacieKnockbackStep(&kbx, &kby, (*stc_ftcommon)->kb_frameDecay);
        *out -= vx + kbx;
        *h += vy + kby;
    }
}

// Whether a shot from here can come down into the box. The shallowest one it can
// aim still has to reach the box before it reaches the wall.
static bool SpacieFirefoxGoesDown(FighterData *ft, const SpacieGeo *g) {
    float run = g->out - SP_FF_OUT, drop = g->h - SP_FF_H;
    if (run <= 0.f || drop < 2.f)
        return false;
    CollData *coll = &ft->coll_data;
    float box_hi = coll->cliffgrab_y_offset + coll->cliffgrab_height * 0.5f;
    return drop >= run * SP_FF_SLOPE_MIN
        || g->h - (g->out - g->reach) * SP_FF_SLOPE_MIN >= 1.f - box_hi;
}

// One actionable frame: up special if the grab spot's in range, double jumping
// first on the attempts that do, or when it's out of range and falling only makes
// it farther.
static void SpacieFirefoxThink(FighterData *ft, const SpacieGeo *g) {
    float out, h;
    SpacieChargeEnd(ft, g, &out, &h);
    float dx = out - SP_FF_OUT, dy = SP_FF_H - h, travel = SpacieFirefoxTravel(ft);
    bool in_range = dx * dx + dy * dy <= travel * travel;
    bool rising = g->vy + g->kby > 0.f;
    bool can_jump = ft->jump.jumps_used < ft->attr.max_jumps;
    bool jumping = (ft->state_id == ASID_JUMPAERIALF || ft->state_id == ASID_JUMPAERIALB)
        && ft->TM.state_frame < sp_plan.jump_wait;
    bool over_stage = g->out < 0.f && g->h > 0.f;
    // Nearly over the spot, a shot down is dead straight, so it has to be in reach.
    bool passes_box = dy < 0.f && out > g->reach - 1.f
        && fabs(dx) < sqrtf(dx * dx + dy * dy) * SP_FF_TILT_MIN * 0.5f;

    if (sp_plan.jump_first && can_jump && g->h < SP_FF_JUMP_MAX_H) {
        Press(ft, PAD_BUTTON_Y);
        SetStick(ft, g->dir, 0.f);
    } else if (jumping || over_stage || passes_box) {
        SetStick(ft, g->dir, 0.f);
    } else if (in_range) {
        Press(ft, PAD_BUTTON_B);
        SetStick(ft, 0.f, 1.f);
    } else if (rising || h > SP_FF_H) {
        SetStick(ft, g->dir, 0.f);
    } else if (can_jump) {
        Press(ft, PAD_BUTTON_Y);
        SetStick(ft, g->dir, 0.f);
    } else {
        Press(ft, PAD_BUTTON_B);
        SetStick(ft, 0.f, 1.f);
    }
}

// The charge: hold the angle, read on its last frame.
static void SpacieFirefoxAim(FighterData *ft) {
    SpacieGeo g = SpacieGetGeo(ft);
    float run = g.out - SP_FF_OUT, travel = SpacieFirefoxTravel(ft);
    bool down = SpacieFirefoxGoesDown(ft, &g);
    float to_h = SP_FF_H;
    // Straight over the ledge, as high as the travel goes.
    if (!down && fabs(run) < travel)
        to_h = fmax(g.h + sqrtf(travel * travel - run * run), SP_FF_H);
    Vec2 aim = { run * g.dir, to_h - g.h };
    if (Vec2_Length(&aim) < 0.01f)
        return;
    Vec2_Normalize(&aim);

    // Close to straight, a tilt carries it a long way sideways. Going down that's
    // fine, and going up only if it still ends off the stage.
    if (fabs(aim.X) < SP_FF_TILT_MIN) {
        bool tilt = down ? fabs(aim.X) >= SP_FF_TILT_MIN * 0.5f
            : g.out - travel * SP_FF_TILT_MIN >= SP_LIP_MARGIN;
        aim.X = !tilt ? 0.f : aim.X < 0.f ? -SP_FF_TILT_MIN : SP_FF_TILT_MIN;
    }
    if (fabs(aim.Y) < SP_FF_TILT_MIN)
        aim.Y = down ? -SP_FF_TILT_MIN : SP_FF_TILT_MIN;
    SetStick(ft, aim.X, aim.Y);
}

// Firefox Low, Mid and High fly each shot in their heads, and only go when one
// makes it back. Low is aimed at the ledge, High as far over it as the travel
// goes, and Mid halfway between. From up close a shot flies on past the ledge.
#define SP_SHOTS 3
#define SP_SHOT_OUT 16.f
#define SP_SHOT_H -5.f
static const EcbShape sp_shot_ecb = { 4.f, 2.5f, 5.f };
static const EcbShape sp_shot_fall_ecb = { 2.f, 0.7f, 3.5f };

// Where a row's shot goes from here, with X toward the stage.
static Vec2 SpacieShotAim(FighterData *ft, float out, float h, int row) {
    // Never away from the stage: he'd face away from the ledge, and couldn't grab it.
    float run = fmax(out - SP_SHOT_OUT, 0.f), travel = SpacieFirefoxTravel(ft), to_h = SP_SHOT_H;
    if (row > 0 && run < travel) {
        float high_h = fmax(h + sqrtf(travel * travel - run * run), SP_SHOT_H);
        to_h = row == 1 ? (SP_SHOT_H + high_h) * 0.5f : high_h;
    }
    return StickToward(run, to_h - h);
}

// Whether a shot from here ends on the ledge, the stage or a platform, drifting
// in as he falls after it.
static bool SpacieShotWorks(FighterData *ft, const SpacieGeo *g, float out, float h, Vec2 aim) {
    SideBSim s = FlyFrom(ft, g, out, h, sp_shot_ecb);
    Vec2_Normalize(&aim);
    float speed = SP_ATTR(ft, 0x74);
    int slow_from = SP_ATTR(ft, 0x70), frames = SP_ATTR(ft, 0x68), result;
    for (int i = 1; i <= frames; ++i) {
        if (i >= slow_from)
            speed -= SP_ATTR(ft, 0x78);
        if ((result = FlyStep(&s, speed * aim.X, speed * aim.Y, sp_shot_ecb)) != SIDEB_NOTHING)
            return result != SIDEB_MISS;
    }
    FlyShape(&s, ft, sp_shot_fall_ecb);
    s.no_grab = aim.X <= 0.f && ft->facing_direction * g->dir < 0.f;
    float vx = speed * aim.X, vy = speed * aim.Y;
    result = FlyFall(ft, &s, &vx, &vy, ft->attr.aerial_drift_max, 200, sp_shot_fall_ecb);
    return result != SIDEB_MISS && result != SIDEB_NOTHING;
}

// Which checked rows' shots work from here, a bit each.
static u32 SpacieShots(FighterData *ft, u32 opt_flags, const SpacieGeo *g, float out, float h) {
    u32 works = 0;
    for (int row = 0; row < SP_SHOTS; ++row)
        if (OptEnabled(OPT_SPACIES_FF_LOW + row) && SpacieShotWorks(ft, g, out, h, SpacieShotAim(ft, out, h, row)))
            works |= 1 << row;
    return works;
}

// And for one pressed here, which charges first.
static u32 SpacieShotsPressed(FighterData *ft, u32 opt_flags, const SpacieGeo *g) {
    float out, h;
    SpacieChargeEnd(ft, g, &out, &h);
    if (h + g->ledge.Y < Stage_GetBlastzoneBottom() + 2.f)
        return 0;
    return SpacieShots(ft, opt_flags, g, out, h);
}

// The end of the charge, when the angle's read: one of the checked rows that works
// from here. If none does, the angle nearest the ledge that does, and if none do,
// the lowest row's.
#define SP_SHOT_AIM_FRAME 38
#define SP_SHOT_SCAN_STEPS 30 // 6 degrees each, from straight up to straight down

static void SpacieShotHold(FighterData *ft, u32 opt_flags, const SpacieGeo *g) {
    if (ft->TM.state_frame < SP_SHOT_AIM_FRAME)
        return;
    u32 rows = SpacieShots(ft, opt_flags, g, g->out, g->h);
    int row = 0;
    if (rows)
        do row = HSD_Randi(SP_SHOTS); while (!(rows & 1 << row));
    Vec2 aim = SpacieShotAim(ft, g->out, g->h, row);
    if (!rows) {
        Vec2 best = aim;
        float closest = -2.f;
        for (int i = 0; i <= SP_SHOT_SCAN_STEPS; ++i) {
            float angle = M_PI * i / SP_SHOT_SCAN_STEPS;
            Vec2 at = StickToward(sin(angle), cos(angle));
            float dot = at.X * aim.X + at.Y * aim.Y;
            if (dot > closest && SpacieShotWorks(ft, g, g->out, g->h, at)) {
                closest = dot;
                best = at;
            }
        }
        aim = best;
    }
    SetStick(ft, aim.X * g->dir, aim.Y);
}

// One actionable frame: a jump at some point if it's on, and the up special at
// some point while it works. The last chance for either is always taken. False to
// drift in and fall.
static bool SpacieShotThink(
    FighterData *ft, u32 opt_flags, const SpacieGeo *g, bool can_jump, int jump_chance, bool can_fall
) {
    bool jump = can_jump && OneIn(jump_chance);
    bool needed = g->h < SP_SHOT_H, upb = false;
    if (!jump && !can_fall && g->vy <= 1.5f) {
        int go = GoTiming(ft, opt_flags, g, SpacieShotsPressed, SP_UPB_CHANCE, -1000.f);
        upb = go == GO_NOW;
        if (go == GO_NEVER) {
            // Jump, or go anyway once he's low.
            jump = needed = can_jump;
            upb = !can_jump && g->h < 0.f && SpacieUpBChecked(opt_flags);
        }
    }
    if (jump) {
        Press(ft, PAD_BUTTON_Y);
        SetStick(ft, needed ? g->dir : (float)(HSD_Randi(3) - 1), 0.f);
        go_wait = 0;
    } else if (upb) {
        Press(ft, PAD_BUTTON_B);
        SetStick(ft, 0.f, 1.f);
    }
    return jump || upb;
}

static void Think_Spacies(GOBJ *cpu, u32 opt_flags) {
    FighterData *cpu_data = cpu->userdata;

    Vec2 pos = { cpu_data->phys.pos.X, cpu_data->phys.pos.Y };
    Vec2 vel = { cpu_data->phys.self_vel.X, cpu_data->phys.self_vel.Y };
    int state = cpu_data->state_id;
    float dir = pos.X > 0.f ? -1.f : 1.f;
    bool can_jump = cpu_data->jump.jumps_used < 2 && OptEnabled(OPT_SPACIES_JUMP);
    
    Vec2 target_ledge = ledge_positions[pos.X > 0.f];
    Vec2 target_ledgegrab = {
        .X = target_ledge.X - SP_SWEETSPOT_OFFSET_X*dir,
        .Y = target_ledge.Y - SP_SWEETSPOT_OFFSET_Y,
    };

    int dj_chance;
    if (cpu_data->phys.pos.Y > target_ledge.Y) {
        dj_chance = SP_JUMP_CHANCE_ABOVE_LEDGE;
    } else {
        dj_chance = SP_JUMP_CHANCE_BELOW_LEDGE;
    }
    
    // Once the ledge is over his grab box, he can't fall to it.
    float box_hi = cpu_data->coll_data.cliffgrab_y_offset + cpu_data->coll_data.cliffgrab_height * 0.5f;
    bool can_fall_to_ledge = pos.Y + box_hi > target_ledge.Y
        && (fabs(target_ledgegrab.X) > fabs(pos.X) || SimulatePhys_CanReachPoint(cpu_data, target_ledgegrab));

    // A new plan every attempt (each starts in hitlag) and after landing.
    if (cpu_data->flags.hitlag || cpu_data->phys.air_state == 0) {
        sp_plan.kind = SP_PLAN_NONE;
        go_wait = go_look = 0;
        edge_walls_dir = 0.f;
    }

    // HITSTUN
    if (cpu_data->flags.hitlag) {
        DIIn(cpu_data);

    // ACTIONABLE
    } else if (IsAirActionable(cpu)) {
        SpacieGeo geo = SpacieGetGeo(cpu_data);
        if (sp_plan.kind == SP_PLAN_NONE)
            SpacieChoosePlan(cpu_data, opt_flags, &geo);
        bool sideb = sp_plan.kind >= SP_PLAN_INSTANT && SpacieSideBThink(cpu_data, opt_flags, &geo);
        // A plan that fell through to another side-B starts it right away.
        if (!sideb && sp_plan.kind >= SP_PLAN_INSTANT)
            sideb = SpacieSideBThink(cpu_data, opt_flags, &geo);

        // SIDE-B PLANS
        if (sideb) {

        // FIREFOX TO LEDGE
        } else if (sp_plan.kind == SP_PLAN_FF_LEDGE) {
            SpacieFirefoxThink(cpu_data, &geo);

        // FIREFOX LOW, MID AND HIGH
        } else if (SpacieShotThink(cpu_data, opt_flags, &geo, can_jump, dj_chance, can_fall_to_ledge)) {

        // FASTFALL
        } else if (
            OptEnabled(OPT_SPACIES_FASTFALL)
            && !cpu_data->flags.is_fastfall
            && vel.Y < 0.f
            && HSD_Randi(SP_FASTFALL_CHANCE) == 0
        ) {
            cpu_data->cpu.lstickY = -127;
            
        // WAIT
        } else {
            // drift towards stage
            cpu_data->cpu.lstickX = 127 * dir;
        }

    // ILLUSION DASH: the earliest shorten
    } else if (state == ASID_SPECIALAIRS) {
        if (sp_plan.kind >= SP_PLAN_INSTANT && sp_plan.shorten)
            Press(cpu_data, PAD_BUTTON_B);

    // FIREFOX TO LEDGE STARTUP
    } else if (0x161 <= state && state <= 0x162 && sp_plan.kind == SP_PLAN_FF_LEDGE) {
        SpacieFirefoxAim(cpu_data);

    // FIREFOX STARTUP
    } else if (0x161 <= state && state <= 0x162) {
        SpacieGeo geo = SpacieGetGeo(cpu_data);
        SpacieShotHold(cpu_data, opt_flags, &geo);

    // INACTIONABLE WITH DRIFT
    } else if (
        // if in firefox ending states
        (0x162 <= state && state <= 0x167)
        
        // or special fall
        || (ASID_FALLSPECIAL <= state && state <= ASID_FALLSPECIALB)
    ) {
        // drift towards stage, but after a Firefox To Ledge stay over the box to
        // fall through it, going by where it'd stop: a flat shot ends fast
        SpacieGeo geo = SpacieGetGeo(cpu_data);
        float accel = cpu_data->attr.aerial_drift_stick_mult + cpu_data->attr.aerial_drift_base;
        float stops = geo.out - geo.vx * fabs(geo.vx) / (2.f * accel);
        if (sp_plan.kind != SP_PLAN_FF_LEDGE || stops > SP_FF_OUT + 2.f)
            cpu_data->cpu.lstickX = 127 * dir;
        else if (geo.out > 0.f && stops < SP_FF_OUT - 4.f)
            cpu_data->cpu.lstickX = -127 * dir;
    }
}

// Sheik ------------------------------------------------

#define SK_UPB_POOF_NOT_ON_LEDGE_CHANCE 10
#define SK_UPB_POOF_ON_LEDGE_CHANCE 5
#define SK_FAIR_SIZE 18

#define SK_JUMP_CHANCE_FAR_BELOW_LEDGE 4
#define SK_JUMP_CHANCE_BELOW_LEDGE 30
#define SK_JUMP_CHANCE_ABOVE_LEDGE 120
#define SK_FAIR_CHANCE 5
#define SK_AMSAH_TECH_CHANCE 1

#define SK_SWEETSPOT_OFFSET_X 15
#define SK_SWEETSPOT_OFFSET_Y 5

// There is a frame between inputting the DI for the amsah tech
// and inputting the tech direction. We need to make sure that
// we tech the same as we DI, so we set this flag to prevent the CPU
// from DIing in as usual in that frame.
static bool amsah_teching = false;

// Vanishing: Sheik's Vanish, Zelda's Farore's Wind and Mewtwo's Teleport. Sheik rises
// up to 30 as it starts, steering, and the other two fall slowly. Then they're gone,
// 40, 62 to 84 or 40 to 50 along the stick (Sheik's is always held all the way). They
// come back hardly slowing, fall without steering, and end up helpless. A frame that
// moves down can grab.
typedef struct VanishMove {
    u8 kind;
    u8 frames;     // of its start, and the stick's read at the end of the last
    u8 end_frames; // once it's back, before it can steer
    u8 attr;       // where its special attributes are: how many frames it's gone
    s16 state;     // starting up, in the air
    float under;   // how far under the ledge its feet are when it's in the middle of the box
    EcbShape ecb;
} VanishMove;
#define VN_FRAMES(ft, v) (*(int *)((u8 *)(ft)->special_attributes + (v)->attr))
#define VN_SLOWER_X(v) ((v)->attr - 0x10) // Zelda and Mewtwo divide their speed by these,
#define VN_SLOWER_Y(v) ((v)->attr - 0xC)  // and it's Sheik's rise
#define VN_GRAVITY(v) ((v)->attr - 0x8)
#define VN_TERMINAL(v) ((v)->attr - 0x4)
#define VN_SPEED_TILT(v) ((v)->attr + 0xC) // all the way, on top of the next one
#define VN_SPEED(v) ((v)->attr + 0x10)
#define VN_DRIFT(v) ((v)->attr + 0x14)     // the most it drifts once it's back
#define VN_CARRY(v) ((v)->attr + 0x1C)     // how much of its speed it comes back with
#define VN_HANG_FRAMES 8 // back, before it falls
#define VN_TILT_MIN 0.55f
#define VN_TIP_DEEP 25.f // landing any farther in isn't going to the ledge
#define VN_SHORT_OUT 14.f
#define VN_LIP 1.f
#define VN_SPARE 0.75f // it has to work from this much lower too

static const VanishMove Vanish_Moves[] = {
    { FTKIND_SHEIK, 35, 39, 0x38, 358, 13.f, { 2.2f, 3.f, 7.f } },
    { FTKIND_ZELDA, 33, 61, 0x48, 352, 10.f, { 2.f, 2.5f, 6.5f } },
    { FTKIND_MEWTWO, 7, 15, 0x50, 356, 14.f, { 2.f, 1.7f, 6.5f } },
};

static const VanishMove *VanishOf(int kind) {
    for (int i = 0; i < countof(Vanish_Moves); ++i)
        if (Vanish_Moves[i].kind == kind)
            return &Vanish_Moves[i];
    return 0;
}

enum vanish_aim {
    VN_AIM_LEDGE,  // into the wall under the ledge, or to end right by it
    VN_AIM_TIP,    // just over the tip of the stage
    VN_AIM_SHORT,  // up beside it, to fall back to the ledge (Zelda and Mewtwo)
    VN_AIM_ABOVE,  // straight over the ledge, as high as it goes
    VN_AIM_HIGH,   // up and in
    VN_AIM_INLAND, // toward the middle of the stage
    VN_AIM_COUNT,
};
#define VN_AIMS_TO_LEDGE (1 << VN_AIM_LEDGE | 1 << VN_AIM_TIP | 1 << VN_AIM_SHORT)

// The checked rows' aims, a bit each. All three have these rows first, in this order.
static u32 VanishAims(int kind, u32 opt_flags) {
    u32 aims = 0;
    if (OptEnabled(OPT_SHEIK_UPB_LEDGE))
        aims |= VN_AIMS_TO_LEDGE;
    if (OptEnabled(OPT_SHEIK_UPB_HIGH))
        aims |= 1 << VN_AIM_ABOVE | 1 << VN_AIM_HIGH;
    if (OptEnabled(OPT_SHEIK_UPB_STAGE))
        aims |= 1 << VN_AIM_INLAND;
    return kind == FTKIND_SHEIK ? aims & ~(1 << VN_AIM_SHORT) : aims;
}

// How fast it goes for this stick.
static float VanishSpeed(FighterData *ft, const VanishMove *v, Vec2 stick) {
    return SP_ATTR(ft, VN_SPEED_TILT(v)) * fmin(Vec2_Length(&stick), 1.f) + SP_ATTR(ft, VN_SPEED(v));
}

// The stick for an aim from here, with X toward the stage.
static Vec2 VanishAim(FighterData *ft, const VanishMove *v, const SpacieGeo *g, int aim) {
    float out = g->out, h = g->h;
    Vec2 to = { out, -h };
    float travel = (SP_ATTR(ft, VN_SPEED_TILT(v)) + SP_ATTR(ft, VN_SPEED(v))) * VN_FRAMES(ft, v);
    switch (aim) {
        case VN_AIM_LEDGE:
            to.Y -= v->under;
            break;
        case VN_AIM_TIP:
            to.Y -= h >= 0.f ? 2.f : h >= -10.f ? 4.f : h >= -28.f ? 3.f : 2.5f;
            break;
        case VN_AIM_SHORT:
            to.X = fmax(out - VN_SHORT_OUT, 0.f);
            to.Y = sqrtf(fmax(travel * travel - to.X * to.X, 0.f));
            break;
        case VN_AIM_ABOVE:
            to.Y = sqrtf(fmax(travel * travel - out * out, 0.f));
            break;
        case VN_AIM_HIGH:
            to = (Vec2) { 1.f, 1.f };
            break;
        case VN_AIM_INLAND:
            to.X += fabs(g->ledge.X);
            break;
    }
    Vec2 stick = StickToward(to.X, to.Y);
    if (aim == VN_AIM_LEDGE && v->kind != FTKIND_SHEIK) {
        // Tilted so it ends there, instead of going on past it.
        to.X = fmax(out - v->ecb.front - 4.f, 0.f);
        float tilt = (Vec2_Length(&to) / VN_FRAMES(ft, v) - SP_ATTR(ft, VN_SPEED(v))) / SP_ATTR(ft, VN_SPEED_TILT(v));
        if (tilt < 1.f && to.X > 0.f) {
            stick = StickToward(to.X, to.Y);
            tilt = fmax(tilt, VN_TILT_MIN);
            stick = (Vec2) { StickAxis(stick.X * tilt), StickAxis(stick.Y * tilt) };
        }
    }
    return (Vec2) { StickRead(stick.X * g->dir) * g->dir, StickRead(stick.Y) };
}

// Whether the wall it met going from `h0` to `h` ends it, instead of letting it slide
// along: going within 45 degrees of straight into it. `lip` is how far the wall comes
// out over that. Under a lip, that's nearly any way up.
static bool VanishStops(const SpacieGeo *g, float h0, float h, float vx, float vy, float *lip) {
    float up = h - h0;
    if (up < 1.f) { // hardly climbing: the wall around there
        h0 = h - EDGE_WALL_STEP * 0.5f;
        up = EDGE_WALL_STEP;
    }
    *lip = EdgeWall(g, h0) - EdgeWall(g, h0 + up);
    Vec2 wall = { *lip, up };
    return vx * wall.Y + vy * wall.X > sqrtf(0.5f * (vx * vx + vy * vy)) * Vec2_Length(&wall);
}

// Whether vanishing `lower` than here with an aim's stick from here ends on the ledge,
// the stage or a platform.
static bool VanishEnds(FighterData *ft, const VanishMove *v, const SpacieGeo *g, int aim, float lower) {
    Vec2 stick = VanishAim(ft, v, g, aim);
    float speed = VanishSpeed(ft, v, stick);
    SideBSim s = FlyFrom(ft, g, g->out, g->h - lower, v->ecb);
    s.kbx = g->kbx; // It keeps what's left of it.
    s.kby = g->kby;
    s.decay = (*stc_ftcommon)->kb_frameDecay;
    Vec2_Normalize(&stick);
    float vx = speed * stick.X, vy = speed * stick.Y;
    int result = SIDEB_NOTHING;
    s.no_grab = stick.X < 0.f || (stick.X == 0.f && ft->facing_direction * g->dir < 0.f);
    for (int i = VN_FRAMES(ft, v); i > 0 && result == SIDEB_NOTHING; --i) {
        float to = s.out - vx - s.kbx, side = s.h + v->ecb.side_y, lip;
        result = FlyStep(&s, vx, vy, v->ecb);
        if (s.out > to + 0.01f && VanishStops(g, side, s.h + v->ecb.side_y, vx, vy, &lip)) {
            if (lip > VN_LIP)
                return false; // stuck under it
            break;
        }
    }
    vx *= SP_ATTR(ft, VN_CARRY(v));
    vy *= SP_ATTR(ft, VN_CARRY(v));
    float max = ft->attr.aerial_drift_max * SP_ATTR(ft, VN_DRIFT(v));
    for (int i = 0; i < v->end_frames && result == SIDEB_NOTHING; ++i) {
        if (i < VN_HANG_FRAMES) {
            vy *= 0.9f;
            vx = SpacieSlow(vx, ft->attr.aerial_friction);
        } else {
            vy = fmax(vy - ft->attr.gravity, -ft->attr.terminal_velocity);
            vx = fclamp(vx, -max, max);
        }
        result = FlyStep(&s, vx, vy, v->ecb);
    }
    if (result == SIDEB_NOTHING)
        result = FlyFall(ft, &s, &vx, &vy, ft->attr.aerial_drift_max, 200, v->ecb);
    if (v->kind != FTKIND_SHEIK && VN_AIMS_TO_LEDGE & 1 << aim && result == SIDEB_LAND_STAGE && s.out < -VN_TIP_DEEP)
        return false;
    return result != SIDEB_MISS && result != SIDEB_NOTHING;
}

static bool VanishWorks(FighterData *ft, const VanishMove *v, const SpacieGeo *g, int aim) {
    return VanishEnds(ft, v, g, aim, 0.f) && VanishEnds(ft, v, g, aim, VN_SPARE);
}

// Which of `aims` work from here, a bit each.
static u32 Vanishes(FighterData *ft, const VanishMove *v, const SpacieGeo *g, u32 aims) {
    u32 works = 0;
    for (int i = 0; i < VN_AIM_COUNT; ++i)
        if (aims & 1 << i && VanishWorks(ft, v, g, i))
            works |= 1 << i;
    return works;
}

// Whether Sheik steers in as she rises, instead of back out from under the stage.
static bool SheikRisesIn(const SpacieGeo *g) { return g->h > 0.f || g->out > SK_SWEETSPOT_OFFSET_X; }

// A frame of its start. Only Sheik steers, once the stick's off the up B's press.
static void VanishStartStep(FighterData *ft, const VanishMove *v, SpacieGeo *g, bool pressed) {
    float accel = ft->attr.aerial_drift_stick_mult + ft->attr.aerial_drift_base, max = ft->attr.aerial_drift_max;
    SpacieKnockbackStep(&g->kbx, &g->kby, (*stc_ftcommon)->kb_frameDecay);
    g->vy = fmax(g->vy - SP_ATTR(ft, VN_GRAVITY(v)), -SP_ATTR(ft, VN_TERMINAL(v)));
    g->vx = v->kind == FTKIND_SHEIK && !pressed ? fclamp(g->vx + (SheikRisesIn(g) ? accel : -accel), -max, max)
        : SpacieSlow(g->vx, ft->attr.aerial_friction);
    g->out -= g->vx + g->kbx;
    g->h += g->vy + g->kby;
}

// Whether one started here works, with any of the checked rows' aims.
static u32 VanishesPressed(FighterData *ft, u32 opt_flags, const SpacieGeo *g) {
    const VanishMove *v = VanishOf(ft->kind);
    SpacieGeo end = *g;
    if (v->kind == FTKIND_SHEIK) {
        end.vy = SP_ATTR(ft, VN_SLOWER_Y(v));
    } else {
        end.vx /= SP_ATTR(ft, VN_SLOWER_X(v));
        end.vy /= SP_ATTR(ft, VN_SLOWER_Y(v));
    }
    for (int i = 0; i < v->frames; ++i)
        VanishStartStep(ft, v, &end, i == 0);
    if (!AboveBlast(g, end.h))
        return 0;
    u32 aims = VanishAims(v->kind, opt_flags);
    for (int i = 0; i < VN_AIM_COUNT; ++i)
        if (aims & 1 << i && VanishWorks(ft, v, &end, i))
            return true;
    return false;
}

// The start's last frame, when the stick's read: one of the checked rows' that works
// from where it leaves. If none does, any that does, and if none do, at the ledge. The aim.
static int VanishGo(FighterData *ft, const VanishMove *v, u32 opt_flags, const SpacieGeo *now) {
    SpacieGeo g = *now;
    VanishStartStep(ft, v, &g, false);
    u32 aims = Vanishes(ft, v, &g, VanishAims(v->kind, opt_flags));
    if (!aims)
        aims = Vanishes(ft, v, &g, VanishAims(v->kind, -1));
    if (!aims)
        aims = 1 << VN_AIM_LEDGE;
    int aim;
    do aim = HSD_Randi(VN_AIM_COUNT); while (!(aims & 1 << aim));
    Vec2 stick = VanishAim(ft, v, &g, aim);
    SetStick(ft, stick.X * g.dir, stick.Y);
    return aim;
}

static void Think_Sheik(GOBJ *cpu, u32 opt_flags) {
    GOBJ *hmn = Fighter_GetGObj(0);
    FighterData *hmn_data = hmn->userdata;
    FighterData *cpu_data = cpu->userdata;

    Vec2 pos = { cpu_data->phys.pos.X, cpu_data->phys.pos.Y };
    Vec2 vel = { cpu_data->phys.self_vel.X, cpu_data->phys.self_vel.Y };
    int state = cpu_data->state_id;
    float dir = pos.X > 0.f ? -1.f : 1.f;
    bool can_jump = cpu_data->jump.jumps_used < 2 && OptEnabled(OPT_SHEIK_JUMP);
    bool hmn_on_ledge = hmn_data->state_id == ASID_CLIFFWAIT;
    
    Vec2 target_ledge = ledge_positions[pos.X > 0.f];
    Vec2 target_ledgegrab = {
        .X = target_ledge.X - SK_SWEETSPOT_OFFSET_X*dir,
        .Y = target_ledge.Y - SK_SWEETSPOT_OFFSET_Y,
    };
    
    Vec2 vec_to_ledgegrab = {
        .X = target_ledgegrab.X - pos.X,
        .Y = target_ledgegrab.Y - pos.Y,
    };
    if (cpu_data->flags.hitlag || cpu_data->phys.air_state == 0) {
        go_wait = go_look = 0;
        edge_walls_dir = 0.f;
    }
    SpacieGeo geo = SpacieGetGeo(cpu_data);
    int go = GO_WAIT;
    if (IsAirActionable(cpu) && !cpu_data->flags.hitlag && vel.Y < 1.f && VanishAims(FTKIND_SHEIK, opt_flags)) {
        int chance = can_jump ? 0
            : hmn_on_ledge ? SK_UPB_POOF_ON_LEDGE_CHANCE
            : vec_to_ledgegrab.Y > 10.f ? SK_UPB_POOF_NOT_ON_LEDGE_CHANCE : 0;
        go = GoTiming(cpu_data, opt_flags, &geo, VanishesPressed, chance, SK_SWEETSPOT_OFFSET_X);
    }

    int dj_chance;
    if (cpu_data->phys.pos.Y > target_ledge.Y - 10.f) {
        dj_chance = SK_JUMP_CHANCE_ABOVE_LEDGE;
    } else if (cpu_data->phys.pos.Y > target_ledge.Y - 50.f) {
        dj_chance = SK_JUMP_CHANCE_BELOW_LEDGE;
    } else {
        dj_chance = SK_JUMP_CHANCE_FAR_BELOW_LEDGE;
    }
    
    if (!cpu_data->flags.hitstun)
        amsah_teching = false;
    
    // AMSAH TECH
    if (
        OptEnabled(OPT_SHEIK_AMSAH_TECH)
        && InHitstunAnim(state)
        && cpu_data->TM.state_prev[0] == ASID_LANDINGFALLSPECIAL
        && cpu_data->flags.hitlag
        && cpu_data->dmg.hitlag_frames == 1.f
        && HSD_Randi(SK_AMSAH_TECH_CHANCE) == 0
    ) {
        cpu_data->cpu.held |= PAD_TRIGGER_R;
        cpu_data->cpu.lstickX = 80 * -(int)cpu_data->dmg.hit_log.direction;
        cpu_data->cpu.lstickY = -80;
        cpu_data->cpu.cstickY = -127;
        amsah_teching = true;

    // HITSTUN
    } else if (cpu_data->flags.hitlag && !amsah_teching) {
        DIIn(cpu_data);
    } else if (cpu_data->flags.hitstun && amsah_teching) {
        cpu_data->cpu.lstickX = pos.X < hmn_data->phys.pos.X ? -80 : 80;
        cpu_data->cpu.lstickY = -80;
        
    // ACTIONABLE
    } else if (IsAirActionable(cpu)) {
        // JUMP
        if (
            can_jump
            && (
                // the last chance, or an up special can't make it without one
                go == GO_NOW || (go == GO_NEVER && geo.h < 0.f)

                // otherwise, random chance to jump
                || HSD_Randi(dj_chance) == 0
            )
        ) {
            cpu_data->cpu.held |= PAD_BUTTON_Y;
            cpu_data->cpu.lstickX = 127 * dir;
            
        // FAIR
        } else if (
            OptEnabled(OPT_SHEIK_FAIR)
            && !cpu_data->flags.is_fastfall
            && pos.X * dir < hmn_data->phys.pos.X * dir
            && hmn_data->hurt.intang_frames.ledge < 5
            && ProjectedDistance(hmn_data, cpu_data, 6) < SK_FAIR_SIZE
        ) {
            cpu_data->cpu.held |= PAD_BUTTON_A;
            cpu_data->cpu.lstickX = 127 * dir;
            
        // UP B
        } else if (
            !can_jump && (go == GO_NOW || (go == GO_NEVER && geo.h < -SK_SWEETSPOT_OFFSET_Y))
        ) {
            cpu_data->cpu.lstickY = 127;
            cpu_data->cpu.held |= PAD_BUTTON_B;
        
        // WAIT 
        } else {
            if (pos.X * dir < target_ledgegrab.X * dir)
                cpu_data->cpu.lstickX = 127 * dir;
            else
                cpu_data->cpu.lstickX = -127 * dir;
        }
    // VANISH STARTUP
    } else if (state == Vanish_Moves[0].state) {
        // choose poof direction
        if (cpu_data->TM.state_frame == Vanish_Moves[0].frames - 1) {
            VanishGo(cpu_data, &Vanish_Moves[0], opt_flags, &geo);
        } else {
            cpu_data->cpu.lstickX = SheikRisesIn(&geo) ? 127 * dir : -127 * dir;
        }

    // SPECIAL FALL
    } else if (ASID_FALLSPECIAL <= state && state <= ASID_FALLSPECIALB) {
        // drift towards stage
        cpu_data->cpu.lstickX = 127 * dir;
    }
}

// How low an up special can start ---------------------------------------------
//
// The lowest each one makes the ledge from, by how far out it starts, from a
// standstill and flown with the game's own code on all six legal stages (the worst
// of them, and 2 to 5 less than the limit). Steered by SteerHome, so not under the
// stage. Some also have one for the stick held in as it starts, which goes farther
// and lower.

typedef struct UpBReach { u8 out, under; } UpBReach; // up to 255 out, which ends it
#define UPB_LINEUP 10.f // how far out a CPU waits to use one

static const UpBReach cf_reach[] = { {6, 20}, {8, 56}, {65, 56}, {70, 44}, {75, 38}, {80, 35}, {85, 32}, {90, 23}, {255, 0} };
static const UpBReach gn_reach[] = { {6, 20}, {8, 61}, {50, 61}, {55, 58}, {60, 49}, {65, 41}, {70, 35}, {75, 29}, {80, 27}, {85, 13}, {255, 0} };
static const UpBReach ms_reach[] = { {1, 29}, {2, 47}, {5, 57}, {8, 63}, {9, 64}, {10, 71}, {22, 71}, {25, 66}, {28, 58}, {30, 50}, {33, 34}, {36, 12}, {255, 0} };
static const UpBReach ms_reach_in[] = { {2, 13}, {6, 21}, {10, 34}, {14, 43}, {20, 52}, {24, 56}, {25, 57}, {26, 65}, {39, 65}, {42, 60}, {45, 51}, {48, 38}, {51, 18}, {255, 0} };
static const UpBReach fe_reach[] = { {1, 13}, {2, 25}, {5, 41}, {8, 50}, {10, 55}, {11, 56}, {12, 63}, {25, 63}, {28, 57}, {31, 50}, {35, 38}, {38, 23}, {41, 7}, {255, 0} };
static const UpBReach fe_reach_most[] = { {4, 9}, {8, 15}, {14, 23}, {20, 31}, {26, 37}, {33, 43}, {34, 44}, {35, 51}, {48, 51}, {51, 45}, {55, 33}, {58, 23}, {60, 13}, {255, 0} };
static const UpBReach fe_reach_in[] = { {5, 7}, {8, 11}, {14, 17}, {20, 25}, {26, 29}, {34, 35}, {38, 37}, {39, 38}, {40, 45}, {53, 45}, {56, 39}, {60, 27}, {64, 11}, {255, 0} };
static const UpBReach dr_reach[] = { {2, 11}, {5, 23}, {8, 31}, {12, 38}, {17, 43}, {18, 53}, {32, 53}, {35, 46}, {40, 29}, {43, 15}, {45, 7}, {255, 0} };
static const UpBReach dr_reach_in[] = { {4, 11}, {8, 18}, {14, 25}, {20, 31}, {26, 37}, {27, 37}, {28, 45}, {43, 45}, {44, 43}, {45, 23}, {48, 11}, {255, 0} };
static const UpBReach mr_reach[] = { {2, 7}, {5, 17}, {8, 25}, {12, 33}, {17, 39}, {18, 47}, {33, 47}, {36, 35}, {40, 19}, {43, 5}, {255, 0} };
static const UpBReach mr_reach_in[] = { {4, 7}, {8, 13}, {14, 19}, {20, 25}, {27, 31}, {28, 41}, {42, 41}, {43, 39}, {44, 23}, {47, 7}, {255, 0} };
static const UpBReach gw_reach[] = { {0, 70}, {4, 70}, {6, 80}, {10, 80}, {12, 84}, {27, 84}, {30, 72}, {34, 64}, {40, 52}, {46, 42}, {50, 35}, {56, 25}, {60, 18}, {66, 8}, {70, 1}, {255, 0} };
static const UpBReach gw_reach_in[] = { {0, 43}, {4, 49}, {10, 61}, {12, 62}, {29, 62}, {30, 69}, {37, 73}, {38, 83}, {47, 83}, {48, 43}, {50, 40}, {56, 25}, {60, 17}, {66, 6}, {68, 3}, {255, 0} };
static const UpBReach dk_reach[] = { {0, 42}, {72, 42}, {78, 41}, {81, 39}, {84, 36}, {90, 34}, {93, 28}, {96, 23}, {99, 20}, {102, 15}, {105, 12}, {108, 9}, {111, 5}, {114, 2}, {255, 0} };
static const UpBReach lk_reach[] = { {0, 65}, {36, 65}, {39, 64}, {42, 61}, {45, 56}, {48, 49}, {51, 43}, {54, 32}, {57, 22}, {60, 16}, {63, 7}, {66, 1}, {255, 0} };
static const UpBReach cl_reach[] = { {0, 65}, {39, 65}, {42, 64}, {45, 63}, {48, 61}, {51, 58}, {54, 54}, {57, 50}, {60, 44}, {63, 39}, {66, 32}, {69, 24}, {72, 16}, {75, 11}, {78, 5}, {80, 1}, {255, 0} };
static const UpBReach kb_reach[] = { {0, 55}, {25, 55}, {26, 53}, {28, 38}, {29, 13}, {255, 0} };
static const UpBReach ns_reach[] = { {4, 75}, {25, 75}, {28, 71}, {34, 68}, {49, 68}, {52, 65}, {58, 65}, {61, 62}, {64, 59}, {70, 56}, {73, 53}, {76, 50}, {79, 47}, {82, 44}, {85, 38}, {88, 35}, {91, 29}, {94, 20}, {97, 14}, {100, 0}, {255, 0} };
static const UpBReach ns_reach_stage[] = { {4, 15}, {6, 18}, {8, 21}, {10, 33}, {12, 39}, {14, 39}, {20, 42}, {26, 45}, {50, 45}, {54, 42}, {58, 39}, {62, 36}, {66, 27}, {70, 24}, {74, 21}, {78, 12}, {82, 3}, {255, 0} };
static const UpBReach pe_reach[] = { {2, 41}, {5, 47}, {12, 47}, {16, 44}, {20, 44}, {25, 38}, {30, 38}, {35, 35}, {40, 32}, {45, 32}, {50, 29}, {55, 26}, {255, 0} };
static const UpBReach ss_reach[] = { {0, 56}, {25, 56}, {30, 53}, {35, 47}, {40, 38}, {45, 29}, {50, 23}, {55, 14}, {255, 0} };

// How far under the ledge one can start from this far out, or -1000 from nowhere.
static float ReachUnder(const UpBReach *r, float out) {
    if (out < r->out)
        return -1000.f;
    while (r[1].out <= out)
        ++r;
    if (r[1].out == 255)
        return out <= r->out + 1.f ? r->under : -1000.f;
    float t = (out - r->out) / (float)(r[1].out - r->out);
    return r->under + t * ((float)r[1].under - r->under);
}

static bool ReachesFrom(const UpBReach *r, float out, float h) { return -h <= ReachUnder(r, out); }

static SpacieGeo Settled(const SpacieGeo *g);

// Mr. Game & Watch's either way, and Kirby's, from where the knockback that's left takes him.
static bool FireReaches(const UpBReach *r, const SpacieGeo *g) {
    SpacieGeo s = Settled(g);
    return ReachesFrom(r, s.out, s.h);
}

// Donkey Kong's Spinning Kong and the Links' Spin Attack. One keeps some of the drift
// it starts with and speeds up to its own from there, so drifting in takes it farther.
// Donkey Kong keeps up to 0.85, and the Links half.
#define DK_SPIN_KEEPS(ft) SP_ATTR(ft, 0x54)
#define DK_SPIN_SPEED(ft) SP_ATTR(ft, 0x58)
#define DK_SPIN_ACCEL(ft) SP_ATTR(ft, 0x60)
#define LK_SPIN_KEEPS(ft) SP_ATTR(ft, 0x34)
#define LK_SPIN_SPEED(ft) (ft->attr.aerial_drift_max * SP_ATTR(ft, 0x3C))
#define LK_SPIN_ACCEL(ft) (ft->attr.aerial_drift_stick_mult * SP_ATTR(ft, 0x38))
static bool SpinReaches(FighterData *ft, const UpBReach *r, const SpacieGeo *g) {
    SpacieGeo s = Settled(g);
    bool dk = ft->kind == FTKIND_DK;
    float vx = dk ? fclamp(g->vx, -DK_SPIN_KEEPS(ft), DK_SPIN_KEEPS(ft)) : g->vx * LK_SPIN_KEEPS(ft);
    float max = dk ? DK_SPIN_SPEED(ft) : LK_SPIN_SPEED(ft), accel = dk ? DK_SPIN_ACCEL(ft) : LK_SPIN_ACCEL(ft);
    float farther = (max * max - (max - vx) * (max - vx)) / (2.f * accel);
    return ReachesFrom(r, fmax(s.out - farther, fmin(s.out, UPB_LINEUP)), s.h);
}

// Marth's and Roy's up special. They can tilt it before this frame, and turn around on it.
#define MT_UPB_TURN(ft) ((ft)->kind == FTKIND_ROY ? 9 : 5)
#define MT_UPB_CARRY 0.65f // of his drift, as it starts
#define MT_STATE_UPB 0x170

// By how far in it's tilted: 1 is all the way.
static const struct { u8 kind; float curl; const UpBReach *reach; } Slash_Curls[] = {
    { FTKIND_MARTH, 0.f, ms_reach },
    { FTKIND_MARTH, 1.f, ms_reach_in },
    { FTKIND_ROY, 0.f, fe_reach },
    { FTKIND_ROY, 0.7f, fe_reach_most },
    { FTKIND_ROY, 1.f, fe_reach_in },
};

// Where one going now leaves from: what he's drifting carries on until then, slower.
// The tables are from a standstill.
static float SlashOut(FighterData *ft, const SpacieGeo *g) {
    int left = MT_UPB_TURN(ft);
    return g->out - g->vx * (ft->state_id == MT_STATE_UPB ? left - 1 - ft->TM.state_frame : MT_UPB_CARRY * left);
}

// Ness's, by where he'll be when his thunder hits him. He keeps drifting while he
// steers, but slows to a stop, and he sinks.
#define NS_SINKS 17.f
static bool ThunderReaches(FighterData *ft, u32 opt_flags, const SpacieGeo *g) {
    SpacieGeo s = Settled(g);
    s.out -= g->vx * fabs(g->vx) / (2.f * ft->attr.aerial_friction);
    return AboveBlast(g, s.h - NS_SINKS)
        && ((OptEnabled(OPT_NESS_LEDGE) && ReachesFrom(ns_reach, s.out, s.h))
            || (OptEnabled(OPT_NESS_STAGE) && ReachesFrom(ns_reach_stage, s.out, s.h)));
}

static u32 UpBReaches(FighterData *ft, u32 opt_flags, const SpacieGeo *g) {
    switch (ft->kind) {
        case FTKIND_FALCON: return ReachesFrom(cf_reach, g->out, g->h);
        case FTKIND_GANONDORF: return ReachesFrom(gn_reach, g->out, g->h);
        case FTKIND_MARTH:
        case FTKIND_ROY:
            for (int i = 0; i < countof(Slash_Curls); ++i)
                if (Slash_Curls[i].kind == ft->kind && ReachesFrom(Slash_Curls[i].reach, SlashOut(ft, g), g->h))
                    return true;
            return false;
        case FTKIND_DRMARIO: return ReachesFrom(dr_reach, g->out, g->h) || ReachesFrom(dr_reach_in, g->out, g->h);
        case FTKIND_MARIO: return ReachesFrom(mr_reach, g->out, g->h) || ReachesFrom(mr_reach_in, g->out, g->h);
        case FTKIND_PEACH: return ReachesFrom(pe_reach, g->out, g->h);
        case FTKIND_GAW: return FireReaches(gw_reach, g) || FireReaches(gw_reach_in, g);
        case FTKIND_DK: return SpinReaches(ft, dk_reach, g);
        case FTKIND_LINK: return SpinReaches(ft, lk_reach, g);
        case FTKIND_YOUNGLINK: return SpinReaches(ft, cl_reach, g);
        case FTKIND_BOWSER: return FlyFortress(ft, g, true) > SIDEB_MISS;
        case FTKIND_KIRBY: return FireReaches(kb_reach, g);
        case FTKIND_NESS: return ThunderReaches(ft, opt_flags, g);
        case FTKIND_SAMUS: return ReachesFrom(ss_reach, g->out, g->h);
    }
    return false;
}

// An actionable frame's last call for the up special: whether it, or a jump first,
// has to go now. It's also true once it's too low for one, and still falling.

// Whether just falling from here grabs the ledge, so there's no last call. Not
// while you're on it.
static bool FallsToLedge(FighterData *ft, const SpacieGeo *g) {
    int hmn_state = ((FighterData *)Fighter_GetGObj(0)->userdata)->state_id;
    float top = ft->coll_data.cliffgrab_y_offset + ft->coll_data.cliffgrab_height * 0.5f;
    return !(ASID_CLIFFCATCH <= hmn_state && hmn_state <= ASID_CLIFFJUMPQUICK2)
        && ft->facing_direction * g->dir > 0.f && g->out > 0.f && g->h + top > 0.f
        && fmax(g->out, Settled(g).out) < g->reach - 3.f;
}

static bool UpBCall(FighterData *ft, u32 opt_flags, const SpacieGeo *g, WorksFn works, int chance) {
    if (ft->flags.hitlag || ft->phys.air_state == 0) {
        go_wait = go_look = 0;
        edge_walls_dir = 0.f;
        return false;
    }
    if (g->vy + g->kby > 1.f)
        return false;
    if (FallsToLedge(ft, g)) {
        go_wait = go_look = 0;
        return false;
    }
    int go = GoTiming(ft, opt_flags, g, works, chance, UPB_LINEUP);
    return go == GO_NOW || (go == GO_NEVER && g->h < 0.f);
}

static bool UpBLastCall(FighterData *ft, u32 opt_flags, const SpacieGeo *g) {
    return UpBCall(ft, opt_flags, g, UpBReaches, 0);
}

// Just outside the ledge. It goes by where he'd stop, since some hardly slow down
// on their own.
static float WaitIn(FighterData *ft, float out, float vx) { // 1 in, -1 out
    float accel = ft->attr.aerial_drift_stick_mult + ft->attr.aerial_drift_base;
    float stops = out - vx * fabs(vx) / (2.f * accel);
    return stops > 11.f ? 1.f : stops < 8.f ? -1.f : 0.f;
}
static float WaitStick(FighterData *ft, const SpacieGeo *g) { return g->dir * WaitIn(ft, g->out, g->vx); }

// Whether holding in from here lands on the stage. Coming down any closer to its edge
// can end in under its lip instead of at the ledge.
#define LAND_SPARE 4.f
static bool LandsIn(FighterData *ft, const SpacieGeo *g) {
    return g->h > 0.f && SpacieDriftReach(ft, g->vx, SpacieFallFrames(ft, g->h, g->vy, 0.f)) >= g->out + LAND_SPARE;
}

// In, but not under the stage: wait just outside the ledge until he's over it.
static float HomeStick(FighterData *ft, const SpacieGeo *g) { return LandsIn(ft, g) ? g->dir : WaitStick(ft, g); }

static void SteerHome(FighterData *ft, const SpacieGeo *g) { SetStick(ft, HomeStick(ft, g), 0.f); }

// The same by where he is, for a move with its own speed.
static void SteerMove(FighterData *ft, const SpacieGeo *g) {
    SetStick(ft, g->h > 0.f || g->out > 13.f ? g->dir : g->out < 8.f ? -g->dir : 0.f, 0.f);
}

// For an up special's first frames: holding away turns its fighter around, and then
// they come down facing out and can't grab the ledge.
static void DontTurn(FighterData *ft, const SpacieGeo *g) {
    if (ft->cpu.lstickX * g->dir < 0.f)
        ft->cpu.lstickX = 0;
}

// A double jump leaves as fast as the stick's held, so from close it goes straight up.
static void JumpHome(FighterData *ft, const SpacieGeo *g) {
    Press(ft, PAD_BUTTON_Y);
    SetStick(ft, g->out > 25.f ? g->dir : 0.f, 0.f);
}

// Where the knockback left will take it. The tables are from a standstill.
static SpacieGeo Settled(const SpacieGeo *g) {
    SpacieGeo s = *g;
    float carry = sqrtf(g->kbx * g->kbx + g->kby * g->kby) / (2.f * (*stc_ftcommon)->kb_frameDecay);
    s.out -= g->kbx * carry;
    s.h += g->kby * carry;
    s.kbx = s.kby = 0.f;
    return s;
}

// Part of the Double Jump rows: on one attempt in LEDGE_JUMP_CHANCE the jump's
// saved for the lowest it still grabs the ledge from at its peak (DJ Sweetspot's
// line), or a little over that, and drifts right to it. The up-B's still there if
// it misses. A jump in the air doesn't turn, so only facing the ledge.
#define LEDGE_JUMP_CHANCE 4
#define LEDGE_JUMP_LOWEST 2.f // over the line
#define LEDGE_JUMP_HIGHEST 9.f
#define LEDGE_JUMP_SPARE 3.f
#define LEDGE_JUMP_PRESS 3    // frames to wait for the jump to come out
#define LEDGE_JUMP_DROPS 12
static float ledge_jump_over;

// The rows it's part of, and how far the jump rises to its peak and drifts by the
// frame after: DJSweetspot_Jumps' (dj_sweetspot.h), which tests/test_edgeguard.py checks.
typedef struct LedgeJump { u8 kind, row; float rise, drift; } LedgeJump;
static const LedgeJump Ledge_Jumps[] = {
    { FTKIND_FOX, OPT_SPACIES_JUMP, 40.204f, 16.69f },
    { FTKIND_FALCO, OPT_SPACIES_JUMP, 41.778f, 19.34f },
    { FTKIND_SHEIK, OPT_SHEIK_JUMP, 38.f, 21.2f },
    { FTKIND_FALCON, OPT_FALCON_JUMP, 28.56f, 24.34f },
    { FTKIND_GANONDORF, OPT_FALCON_JUMP, 22.23f, 16.7f },
    { FTKIND_MARTH, OPT_MARTH_JUMP, 25.188f, 23.45f },
    { FTKIND_ROY, OPT_MARTH_JUMP, 21.82f, 19.85f },
    { FTKIND_LUIGI, OPT_LUIGI_JUMP, 32.736f, 24.07f },
    { FTKIND_DRMARIO, OPT_DRMARIO_JUMP, 26.7f, 22.5f },
    { FTKIND_MARIO, OPT_DRMARIO_JUMP, 26.7f, 21.532f },
    { FTKIND_SAMUS, OPT_SAMUS_JUMP, 26.124f, 25.81f },
    { FTKIND_PIKACHU, OPT_PIKACHU_JUMP, 29.44f, 20.4f },
    { FTKIND_PICHU, OPT_PIKACHU_JUMP, 29.44f, 20.4f },
    { FTKIND_GAW, OPT_GAW_JUMP, 26.7f, 24.95f },
    { FTKIND_DK, OPT_DK_JUMP, 28.968f, 25.f },
    { FTKIND_LINK, OPT_LINK_JUMP, 20.9f, 21.f },
    { FTKIND_YOUNGLINK, OPT_LINK_JUMP, 23.012f, 21.f },
    { FTKIND_BOWSER, OPT_BOWSER_JUMP, 28.77f, 18.05f },
    { FTKIND_NESS, OPT_NESS_JUMP, 47.8994f, 46.6632f },
    { FTKIND_ZELDA, OPT_VANISH_JUMP, 21.444f, 23.748f },
    { FTKIND_MEWTWO, OPT_VANISH_JUMP, 59.0319f, 52.05f },
};

static const LedgeJump *LedgeJumpOf(int kind) {
    for (int i = 0; i < countof(Ledge_Jumps); ++i)
        if (Ledge_Jumps[i].kind == kind)
            return &Ledge_Jumps[i];
    return 0;
}

// Not this attempt, or not any more. When to go was counted from frames ago.
static bool NoLedgeJump(void) {
    ledge_jump = ledge_jumping = 0;
    go_wait = go_look = 0;
    return false;
}

static bool JumpToLedge(GOBJ *cpu, u32 opt_flags) {
    FighterData *ft = cpu->userdata;
    const LedgeJump *jump = LedgeJumpOf(ft->kind);
    int state = ft->state_id;
    if (!jump)
        return false;
    if (ft->flags.hitlag || ft->phys.air_state == 0) {
        ledge_jump = -1;
        ledge_jumping = 0;
        return false;
    }
    if (!OptEnabled(jump->row) || ledge_jump == 0)
        return false;

    SpacieGeo g = SpacieGetGeo(ft);
    float top = ft->coll_data.cliffgrab_y_offset + ft->coll_data.cliffgrab_height * 0.5f;
    if (ledge_jumping) {
        bool out = ASID_JUMPAERIALF <= state && state <= ASID_JUMPAERIALB;
        if (out)
            ledge_jumping = LEDGE_JUMP_PRESS;
        // Until it's fallen past the ledge, or never came out. Mewtwo's drops first.
        if (out ? g.vy <= 0.f && g.h + top < 0.f && ft->TM.state_frame > LEDGE_JUMP_DROPS : --ledge_jumping <= 0)
            return NoLedgeJump();
        ClearInputs(ft);
        if (!out)
            Press(ft, PAD_BUTTON_Y);
        SteerHome(ft, &g);
        return true;
    }

    if (!IsAirActionable(cpu))
        return false;
    if (ledge_jump < 0) {
        ledge_jump = OneIn(LEDGE_JUMP_CHANCE);
        ledge_jump_over = SpacieRand(LEDGE_JUMP_LOWEST, LEDGE_JUMP_HIGHEST);
        if (!ledge_jump)
            return false;
    }
    if (ft->jump.jumps_used >= ft->attr.max_jumps || ft->facing_direction * g.dir <= 0.f)
        return NoLedgeJump();

    float line = ledge_jump_over - jump->rise - top;
    SpacieGeo s = Settled(&g);
    int frames = SpacieFallFrames(ft, s.h, s.vy, line);
    SpacieGeo then = FallAhead(ft, &s, frames, 11.f);
    if (s.h < line - 3.f || then.out > g.reach + jump->drift - LEDGE_JUMP_SPARE)
        return NoLedgeJump(); // too low already, or too far
    ClearInputs(ft);
    SteerHome(ft, &g);
    if (frames <= 1) {
        Press(ft, PAD_BUTTON_Y);
        ledge_jumping = LEDGE_JUMP_PRESS;
    }
    return true;
}

// Falcon ------------------------------------------------
//
// Ganondorf too: the same moves with his own numbers.

#define CF_SWEETSPOT_OFFSET_X 13
#define CF_SWEETSPOT_OFFSET_Y 8
#define CF_JUMP_HEIGHT 40

#define CF_UPB_CHANCE_FAR 17
#define CF_UPB_CHANCE_WITH_JUMP 50
#define CF_UPB_CHANCE_CLOSE 100
#define CF_UPB_DRIFT_CHANGE_CHANCE 20
#define CF_FALL_DRIFT_CHANGE_CHANCE 40
#define CF_UPB_STARTUP 14
#define CF_DOWNB_CHANCE 3
#define CF_JUMP_CHANCE_BELOW_LEDGE 20
#define CF_JUMP_CHANCE_ABOVE_LEDGE 40 
#define CF_JUMP_CHANCE_TO_LEDGE 8 
#define CF_FASTFALL_CHANCE 15
#define CF_SIDEB_CHANCE 2 // he falls past where it works in a few frames

// A Raptor Boost (or Gerudo Dragon) from here ends in a fall right to the ledge.
// Farther in it lands on the stage, and lower or farther out it doesn't make it.
#define CF_SIDEB_OUT_MIN(ft) ((ft)->kind == FTKIND_GANONDORF ? 54.f : 60.f)
#define CF_SIDEB_OUT_MAX(ft) (CF_SIDEB_OUT_MIN(ft) + 10.f)
#define CF_SIDEB_LOWEST(ft) ((ft)->kind == FTKIND_GANONDORF ? 50.f : 43.f)
#define CF_SIDEB_HIGHEST 80.f

#define CF_DRIFT_DURATION_LENGTH_CONST 5
#define CF_DRIFT_DURATION_LENGTH_RNG 30

static int drift_back_timer = 0;

// Whether he still gets over the ledge if he turns back in now.
static bool FalconGetsBack(FighterData *ft, const SpacieGeo *g, bool fastfall) {
    int frames = fastfall ? (int)(fmax(g->h, 0.f) / ft->attr.fastfall_velocity)
        : SpacieFallFrames(ft, g->h, fmin(g->vy, 0.f), 0.f);
    return SpacieDriftReach(ft, g->vx, frames) >= g->out - 4.f;
}

static bool FalconSideBReaches(FighterData *ft, const SpacieGeo *g) {
    SpacieGeo s = Settled(g);
    return s.out > CF_SIDEB_OUT_MIN(ft) && s.out < CF_SIDEB_OUT_MAX(ft) && s.h > CF_SIDEB_LOWEST(ft) && s.h < CF_SIDEB_HIGHEST;
}

static void Think_Falcon(GOBJ *cpu, u32 opt_flags) {
    FighterData *cpu_data = cpu->userdata;

    Vec2 pos = { cpu_data->phys.pos.X, cpu_data->phys.pos.Y };
    Vec2 vel = { cpu_data->phys.self_vel.X, cpu_data->phys.self_vel.Y };
    int state = cpu_data->state_id;
    float dir = pos.X > 0.f ? -1.f : 1.f;
    
    Vec2 target_ledge = ledge_positions[pos.X > 0.f];
    Vec2 target_ledgegrab = {
        .X = target_ledge.X - CF_SWEETSPOT_OFFSET_X*dir,
        .Y = target_ledge.Y - CF_SWEETSPOT_OFFSET_Y,
    };
    
    Vec2 vec_to_ledgegrab = {
        .X = target_ledgegrab.X - pos.X,
        .Y = target_ledgegrab.Y - pos.Y,
    };
    Vec2 vec_to_ledge = {
        .X = target_ledge.X - pos.X,
        .Y = target_ledge.Y - pos.Y,
    };
    bool past_ledge = fabs(pos.X) < fabs(target_ledgegrab.X);
    bool can_jump = cpu_data->jump.jumps_used < 2 && OptEnabled(OPT_FALCON_JUMP);
    
    int dj_chance;
    if (Within(vec_to_ledge.Y, CF_JUMP_HEIGHT - 5.f, 10.f) && vec_to_ledge.X * dir < 50.f) {
        dj_chance = CF_JUMP_CHANCE_TO_LEDGE;
    } else if (cpu_data->phys.pos.Y > target_ledge.Y - 10.f) {
        dj_chance = CF_JUMP_CHANCE_ABOVE_LEDGE;
    } else {
        dj_chance = CF_JUMP_CHANCE_BELOW_LEDGE;
    }
    
    bool can_fall_to_ledge = SimulatePhys_CanReachPoint(cpu_data, target_ledgegrab);
    int upb_chance;
    if (can_fall_to_ledge) {
        upb_chance = CF_UPB_CHANCE_CLOSE;
    } else if (can_jump) {
        upb_chance = CF_UPB_CHANCE_WITH_JUMP;
    } else {
        upb_chance = CF_UPB_CHANCE_FAR;
    }
    
    SpacieGeo geo = SpacieGetGeo(cpu_data);
    bool last_call = UpBLastCall(cpu_data, opt_flags, &geo) && IsAirActionable(cpu);
    bool in_drift_back_zone = FalconGetsBack(cpu_data, &geo, cpu_data->flags.is_fastfall) && (past_ledge
        || (
            vec_to_ledgegrab.Y < -30.f
            && (
                // rising drift
                (vel.Y > 1.f && -vec_to_ledgegrab.Y / 1.5f > fabs(vec_to_ledgegrab.X))
                
                // falling drift
                || (vel.Y <= 1.f && -vec_to_ledgegrab.Y / 3.f > fabs(vec_to_ledgegrab.X))
            )
        ));
        
    // HITSTUN
    if (cpu_data->flags.hitlag) {
        DIIn(cpu_data);
        
    // STOP DRIFT BACK
    } else if (!in_drift_back_zone && drift_back_timer) {
        drift_back_timer = 0;
        cpu_data->cpu.lstickX = 0;
    
    // DRIFT BACK
    } else if (drift_back_timer) {
        drift_back_timer--;
        if (drift_back_timer)
            cpu_data->cpu.lstickX = -127 * dir;
        else
            // frame with no drift - this allows faster drift change
            cpu_data->cpu.lstickX = 0;
            
    } else if (IsAirActionable(cpu)) {
        // RAPTOR BOOST right to the ledge
        if (OptEnabled(OPT_FALCON_SIDEB) && FalconSideBReaches(cpu_data, &geo) && OneIn(CF_SIDEB_CHANCE)) {
            Press(cpu_data, PAD_BUTTON_B);
            SetStick(cpu_data, geo.dir, 0.f);

        // JUMP
        } else if (
            OptEnabled(OPT_FALCON_JUMP)
            && can_jump
            && (
                // force jump if at end of range
                last_call
                
                // otherwise, random chance to jump
                || HSD_Randi(dj_chance) == 0
            )
        ) {
            cpu_data->cpu.held |= PAD_BUTTON_Y;
            float jump_dir;
            if (Within(vec_to_ledge.Y, CF_JUMP_HEIGHT - 5.f, 10.f) && vec_to_ledge.X * dir < 50.f)
                jump_dir = sign(vec_to_ledgegrab.X);
            else if (last_call)
                jump_dir = geo.out > 25.f ? dir : 0.f;
            else
                jump_dir = HSD_Randf() * 2.f - 1.f;
            cpu_data->cpu.lstickX = 127 * jump_dir;
            
        // UPB
        } else if (
            OptEnabled(OPT_FALCON_UPB) 
            && (
                // random change to upb
                (
                    vel.Y <= 1.f
                    && !past_ledge
                    && UpBReaches(cpu_data, opt_flags, &geo)
                    && HSD_Randi(upb_chance) == 0
                )
                // force upb if at end of range
                || (last_call && !can_jump)
            )
        ) {
            cpu_data->cpu.lstickY = 127;
            cpu_data->cpu.held |= PAD_BUTTON_B;
            
        // FALCON KICK
        } else if (
            OptEnabled(OPT_FALCON_DOWNB)
            && pos.Y > 60.f
            && vel.Y < 0.f
            && fabs(vec_to_ledge.X) > 50.f
            && cpu_data->jump.jumps_used == 2  
            && HSD_Randi(CF_DOWNB_CHANCE) == 0
        ) {
            cpu_data->cpu.lstickY = -127;
            cpu_data->cpu.held |= PAD_BUTTON_B;
            
        // DRIFT BACK
        } else if (
            OptEnabled(OPT_FALCON_DRIFT_BACK)
            && in_drift_back_zone
            && vec_to_ledgegrab.Y < 0.f
            && HSD_Randi(CF_FALL_DRIFT_CHANGE_CHANCE) == 0
        ) {
            drift_back_timer = HSD_Randi(CF_DRIFT_DURATION_LENGTH_RNG) + CF_DRIFT_DURATION_LENGTH_CONST;
            // frame with no drift - this allows faster drift change
            cpu_data->cpu.lstickX = 0;
        } else {
            SteerHome(cpu_data, &geo);
        }
        
    // UPB DRIFT
    } else if (state == 0x162) {
        if (
            OptEnabled(OPT_FALCON_DRIFT_BACK)
            && vec_to_ledgegrab.Y < 0.f
            && cpu_data->TM.state_frame > 14
            && in_drift_back_zone
            && HSD_Randi(CF_UPB_DRIFT_CHANGE_CHANCE) == 0
        ) {
            drift_back_timer = HSD_Randi(20) + 5;
            // frame with no drift - this allows faster drift change
            cpu_data->cpu.lstickX = 0;
        } else {
            SteerMove(cpu_data, &geo);
            if (cpu_data->TM.state_frame <= CF_UPB_STARTUP)
                DontTurn(cpu_data, &geo);
        }
    } else if (ASID_FALLSPECIAL <= state && state <= ASID_FALLSPECIALB) {
        // FASTFALL
        if (
            OptEnabled(OPT_FALCON_FASTFALL)
            && !cpu_data->flags.is_fastfall
            && vel.Y < 0.f
            && FalconGetsBack(cpu_data, &geo, true)
            && HSD_Randi(CF_FASTFALL_CHANCE) == 0
        ) {
            cpu_data->cpu.lstickY = -127;
        } else {
            SteerMove(cpu_data, &geo);
        }
    }
}

// Marth ------------------------------------------------
//
// Roy too: the same moves with his own numbers.

#define MT_SWEETSPOT_OFFSET_X 12
#define MT_SWEETSPOT_OFFSET_Y 8
#define MT_JUMP_HEIGHT(ft) ((ft)->kind == FTKIND_ROY ? 33.f : 36.f)
#define MT_JUMP_DISTANCE 30
#define MT_UPB_STRAIGHT_HEIGHT(ft) ((ft)->kind == FTKIND_ROY ? 53.f : 60.f)
#define MT_UPB_CURLED_DISTANCE 25
#define MT_CURL_VARY_SPARE 10.f
#define MT_SIDEB_CARRY 20.f // frames' worth of his drift
#define MT_SIDEB_DROP(ft) ((ft)->kind == FTKIND_ROY ? 37.f : 28.f)
#define MT_FAIR_SIZE 25

#define MT_JUMP_CHANCE 5
#define MT_UPB_EARLY_CHANCE 30
#define MT_SIDEB_DELAY_CHANCE 10
#define MT_FAIR_CHANCE 3

static void Think_Marth(GOBJ *cpu, u32 opt_flags) {
    GOBJ *hmn = Fighter_GetGObj(0);
    FighterData *hmn_data = hmn->userdata;
    FighterData *cpu_data = cpu->userdata;
    
    Vec2 pos = { cpu_data->phys.pos.X, cpu_data->phys.pos.Y };
    Vec2 vel = { cpu_data->phys.self_vel.X, cpu_data->phys.self_vel.Y };
    float dir = pos.X > 0.f ? -1.f : 1.f;
    int state = cpu_data->state_id;
    
    Vec2 target_ledge = ledge_positions[pos.X > 0.f];
    Vec2 target_ledgegrab = {
        .X = target_ledge.X - MT_SWEETSPOT_OFFSET_X*dir,
        .Y = target_ledge.Y - MT_SWEETSPOT_OFFSET_Y,
    };
    
    Vec2 vec_to_ledgegrab = {
        .X = target_ledgegrab.X - pos.X,
        .Y = target_ledgegrab.Y - pos.Y,
    };
    
    bool past_ledgegrab = fabs(pos.X) < fabs(target_ledgegrab.X);
    bool can_jump = cpu_data->jump.jumps_used < 2 && OptEnabled(OPT_MARTH_JUMP);
    SpacieGeo geo = SpacieGetGeo(cpu_data);
    SpacieGeo after_sideb = geo; // at worst: only the first one each airtime lifts him
    after_sideb.out -= geo.vx * MT_SIDEB_CARRY;
    after_sideb.h -= MT_SIDEB_DROP(cpu_data);
    bool last_call = UpBLastCall(cpu_data, opt_flags, &geo) && IsAirActionable(cpu);

    if (cpu_data->flags.hitlag) {
        DIIn(cpu_data);
    } else if (IsAirActionable(cpu)) {
        // SIDE B FAR
        if (
            OptEnabled(OPT_MARTH_SIDEB)
            && !last_call
            && (geo.h > MT_SIDEB_DROP(cpu_data) || can_jump || UpBReaches(cpu_data, opt_flags, &after_sideb))
            && fabs(vec_to_ledgegrab.X) > 60.f
            && !past_ledgegrab
            && vel.Y < -0.5f
            && fabs(vel.X) > 0.8f
        ) {
            cpu_data->cpu.held |= PAD_BUTTON_B;
            cpu_data->cpu.lstickX = 127 * dir;
            
        // SIDE B WAIT
        } else if (
            OptEnabled(OPT_MARTH_SIDEB)
            && !last_call
            && vel.Y < 0.0f
            && vec_to_ledgegrab.Y > 10.f 
            && vec_to_ledgegrab.Y < 35.f 
            && UpBReaches(cpu_data, opt_flags, &after_sideb)
            && HSD_Randi(MT_SIDEB_DELAY_CHANCE) == 0
        ) {
            cpu_data->cpu.held |= PAD_BUTTON_B;
            cpu_data->cpu.lstickX = 127 * dir;
            
        // JUMP
        } else if (
            // random chance
            (
                MT_JUMP_HEIGHT(cpu_data) - 5.f < vec_to_ledgegrab.Y
                && vec_to_ledgegrab.Y < MT_JUMP_HEIGHT(cpu_data)
                && can_jump
                && fabs(vec_to_ledgegrab.X) < MT_JUMP_DISTANCE
                && HSD_Randi(MT_JUMP_CHANCE) == 0
            )
            
            // force jump if can't upb
            || (last_call && can_jump)
        ) {
            cpu_data->cpu.held |= PAD_BUTTON_Y;
            if (past_ledgegrab)
                cpu_data->cpu.lstickX = -127 * dir;
            else if (vec_to_ledgegrab.X * dir < MT_UPB_CURLED_DISTANCE)
                cpu_data->cpu.lstickX = 0;
            else
                cpu_data->cpu.lstickX = 127 * dir;
        
        // FAIR
        } else if (
            OptEnabled(OPT_MARTH_FAIR)
            && !cpu_data->flags.is_fastfall
            && pos.X * dir < hmn_data->phys.pos.X * dir
            && hmn_data->hurt.intang_frames.ledge < 4
            && ProjectedDistance(hmn_data, cpu_data, 5) < MT_FAIR_SIZE
            && target_ledge.Y - SimulatePhys(cpu_data, 30).Y < MT_UPB_STRAIGHT_HEIGHT(cpu_data)
            && HSD_Randi(MT_FAIR_CHANCE) == 0
        ) {
            cpu_data->cpu.held |= PAD_BUTTON_A;
            cpu_data->cpu.lstickX = 127 * dir;
            
        // UP B
        } else if (
            // random chance
            (
                OptEnabled(OPT_MARTH_UPB_EARLY)
                && vec_to_ledgegrab.Y > 35.f
                && UpBReaches(cpu_data, opt_flags, &geo)
                && !can_jump
                && vel.Y < 1.f
                && HSD_Randi(MT_UPB_EARLY_CHANCE) == 0
            )
        
            // force upb
            || (last_call && !can_jump)
        ) {
            cpu_data->cpu.held |= PAD_BUTTON_B;
            cpu_data->cpu.lstickY = 127;
            
        // WAIT
        } else {
            if (pos.X * dir + 10.f < target_ledgegrab.X * dir)
                cpu_data->cpu.lstickX = 127 * dir;
            else
                cpu_data->cpu.lstickX = -127 * dir;
        }
    
    // DOLPHIN SLASH
    } else if (state == MT_STATE_UPB) {
        // choose curl
        if (cpu_data->TM.state_frame == 3) {
            float curl; // -1 = full curl backwards, 1 = full curl forwards
            
            // How much lower each could have started. Any of them that's fine, and
            // otherwise the best one.
            float best = -MT_CURL_VARY_SPARE;
            int fine = 0;
            curl = geo.out > MT_UPB_CURLED_DISTANCE ? 1.f : -1.f;
            for (int i = 0; i < countof(Slash_Curls); ++i) {
                if (Slash_Curls[i].kind != cpu_data->kind)
                    continue;
                float spare = ReachUnder(Slash_Curls[i].reach, SlashOut(cpu_data, &geo)) + geo.h;
                if (spare > MT_CURL_VARY_SPARE ? HSD_Randi(++fine) == 0 : fine == 0 && spare > best)
                    curl = Slash_Curls[i].curl;
                best = fmax(best, spare);
            }
            if (fine > 1 && curl == 1.f)
                curl = HSD_Randf() * 0.3f + 0.7f;
            
            // curl starts from the opposite diagonal notch
            if (curl < 0.f)
                curl /= 2.f;
            
            float ang = curl * M_PI / 2.f;
            cpu_data->cpu.lstickX = (127.f * sin(ang)) * dir;
            cpu_data->cpu.lstickY = 127.f * cos(ang);
        }
        
        else if (cpu_data->TM.state_frame == MT_UPB_TURN(cpu_data)) {
            cpu_data->cpu.lstickX = 127.f * dir;
        }

        // coming down
        else if (cpu_data->TM.state_frame > MT_UPB_TURN(cpu_data)) {
            SteerHome(cpu_data, &geo);
        }

    } else if (ASID_ATTACKAIRN <= state && state <= ASID_ATTACKAIRLW) {
        cpu_data->cpu.lstickX = 127 * sign(vec_to_ledgegrab.X);

    } else if (ASID_FALLSPECIAL <= state && state <= ASID_FALLSPECIALB) {
        SteerHome(cpu_data, &geo);
    }
}

// Newer recoveries ---------------------------------------------------------
//
// Yoshi, Peach, Luigi, Dr. Mario, the Ice Climbers, Jigglypuff, Samus, Pikachu,
// Mr. Game & Watch, Zelda, Mewtwo, Donkey Kong, the Links, Bowser, Kirby and Ness. They set every button and stick themselves each frame (Recovery_Think
// clears them first). Heights of animated moves come from each move's TransN
// root motion in the ISO's PlXxAJ.dat (the game moves the fighter by that
// bone's change every frame); the rest follow the decompiled move code and
// each fighter's attributes. See notes/EDGEGUARD-NEW-CHARACTERS.md.

// Mashing: one fresh B press every this many frames, give or take one.
#define MASH_INTERVAL 6      // about 10 presses a second
#define MASH_INTERVAL_FAST 4 // about 15, a very fast masher

typedef struct RecoveryInfo {
    Vec2 pos, vel;
    float dir;      // 1 when the stage is to the right
    Vec2 ledge;     // the ledge on the CPU's side
    Vec2 to_ledge;  // ledge - pos
    Vec2 to_grab;   // ledge grab point - pos
    float out;      // how far outside the grab point (negative under or over the stage)
    bool can_jump;
    bool tumble;    // knocked into tumble: no air dodge or float
} RecoveryInfo;

enum luigi_plan {
    LG_PLAN_NONE,      // not chosen yet this attempt
    LG_PLAN_UPB,       // up special to about the ledge, also what the others fall to
    LG_PLAN_EARLY,     // up special from above the ledge
    LG_PLAN_SWEETSPOT, // up special whose top only just reaches the ledge
    LG_PLAN_BACKFLIP,  // double jump back, drift in, grab on the way down
};

typedef struct LuigiPlan {
    int kind;
    float lo, hi;         // up special (or backflip) with the feet this high
    float out_lo, out_hi; // and this far outside the ledge
    float last;           // up special from wherever at this height
    float jump_at;        // a double jump that's needed waits for this height
    bool cyclone;         // Cyclone on the way even with no need of one
    bool missile;         // Green Missile when it's a long way
} LuigiPlan;

static int mash_timer = 0;
static bool lg_flick;
static LuigiPlan lg_plan = { LG_PLAN_NONE };
static bool pe_float_after_jump = false;
static int pr_high = -1; // Jigglypuff's and Kirby's plan this attempt: 1 high, 0 low, -1 undecided
static int kb_cutter = -1; // whether Kirby saves his jumps and goes under the ledge for Final Cutter, or -1 undecided
static int vn_skips = -1; // Zelda and Mewtwo's: vanishes with its double jump unused, or -1 undecided
static bool vn_to_ledge;  // this one comes back down to the ledge, not the stage

static bool RecoveryAssignsInputs(int kind) {
    // The spacies' side-B shorten needs a fresh B press mid-move.
    return kind == FTKIND_FOX || kind == FTKIND_FALCO
        || kind == FTKIND_YOSHI || kind == FTKIND_PEACH || kind == FTKIND_LUIGI
        || kind == FTKIND_DRMARIO || kind == FTKIND_MARIO || kind == FTKIND_POPO || kind == FTKIND_JIGGLYPUFF
        || kind == FTKIND_SAMUS || kind == FTKIND_PIKACHU || kind == FTKIND_PICHU || kind == FTKIND_GAW
        || kind == FTKIND_ZELDA || kind == FTKIND_MEWTWO || kind == FTKIND_DK
        || kind == FTKIND_LINK || kind == FTKIND_YOUNGLINK || kind == FTKIND_BOWSER
        || kind == FTKIND_KIRBY || kind == FTKIND_NESS;
}

// Every attempt starts in hitlag; forget the last one's plans.
static void ResetRecoveryPlans(void) {
    mash_timer = 0;
    lg_flick = false;
    lg_plan.kind = LG_PLAN_NONE;
    pe_float_after_jump = false;
    pr_high = -1;
    kb_cutter = -1;
    vn_skips = -1;
    dodge_plan = -1;
    ledge_jump = -1;
    ledge_jumping = 0;
    dr_home = false;
    PikaReset();
}

static RecoveryInfo GetRecoveryInfo(FighterData *ft, float grab_x, float grab_y) {
    RecoveryInfo r;
    r.pos = (Vec2) { ft->phys.pos.X, ft->phys.pos.Y };
    r.vel = (Vec2) { ft->phys.self_vel.X, ft->phys.self_vel.Y };
    r.dir = r.pos.X > 0.f ? -1.f : 1.f;
    r.ledge = ledge_positions[r.pos.X > 0.f];
    r.to_ledge = (Vec2) { r.ledge.X - r.pos.X, r.ledge.Y - r.pos.Y };
    r.to_grab = (Vec2) { r.to_ledge.X - grab_x * r.dir, r.to_ledge.Y - grab_y };
    r.out = r.to_grab.X * r.dir;
    r.can_jump = ft->jump.jumps_used < ft->attr.max_jumps;
    r.tumble = ft->state_id == ASID_DAMAGEFALL || InHitstunAnim(ft->state_id);
    return r;
}


// A fresh press. The game only acts on presses, so a button already down
// last frame is let go for a frame first; asking every frame then presses
// every other frame until the game takes it.
static void Press(FighterData *ft, int buttons) {
    ft->cpu.held |= buttons & ~ft->input.held;
}

static void SetStick(FighterData *ft, float x, float y) {
    ft->cpu.lstickX = StickByte(x);
    ft->cpu.lstickY = StickByte(y);
}

// Above the grab point, drift onto the stage. Below it, line up `lineup`
// units outside the grab point (where the up special starts) rather than
// drifting under the stage.
static void DriftHome(FighterData *ft, RecoveryInfo *r, float lineup) {
    float x = 0.f;
    if (r->to_grab.Y < 0.f || r->out > lineup + 3.f)
        x = r->dir;
    else if (r->out < lineup - 3.f)
        x = -r->dir;
    SetStick(ft, x, 0.f);
}

// One fresh B press every `interval` frames, give or take one, and never on two
// frames in a row: a person mashing, not a turbo button.
static bool MashEvery(int interval) {
    if (mash_timer > 0) {
        --mash_timer;
        return false;
    }
    mash_timer = interval - 2 + HSD_Randi(3);
    return true;
}

static bool MashB(bool fast) {
    return MashEvery(fast ? MASH_INTERVAL_FAST : MASH_INTERVAL);
}

// The player is close enough to hit with an aerial a few frames from now.
static bool PlayerInReach(FighterData *ft, float size, int frames) {
    FighterData *hmn = Fighter_GetGObj(0)->userdata;
    return hmn->hurt.intang_frames.ledge < 4 && ProjectedDistance(hmn, ft, frames) < size;
}

// Yoshi ----------------------------------------------------------------

#define YS_GRAB_X 14.f
#define YS_GRAB_Y 8.f
// The double jump's root motion dips for 8 frames, then rises 52.5 by frame
// 52, the highest in the game.
#define YS_JUMP_PEAK_FRAME 52
#define YS_JUMP_LATEST 38.f      // never wait lower than this under the grab point
#define YS_JUMP_RISE 52.f
#define YS_EGG_DROP 86.f         // how far he falls during an Egg Toss

#define YS_JUMP_HIGH_CHANCE 15
#define YS_JUMP_LOW_CHANCE 20
#define YS_AIRDODGE_LEDGE_CHANCE 6
#define YS_AIRDODGE_STAGE_CHANCE 8
#define YS_EGG_CHANCE 45

static void Think_Yoshi(GOBJ *cpu, u32 opt_flags) {
    FighterData *ft = cpu->userdata;
    RecoveryInfo r = GetRecoveryInfo(ft, YS_GRAB_X, YS_GRAB_Y);
    SpacieGeo g = SpacieGetGeo(ft);
    int state = ft->state_id;
    bool high = OptEnabled(OPT_YOSHI_JUMP_HIGH);
    bool low = OptEnabled(OPT_YOSHI_JUMP_LOW);
    // The double jump keeps rising until frame 52; a dodge or an attack
    // would cut it short.
    bool rising = (state == ASID_JUMPAERIALF || state == ASID_JUMPAERIALB)
        && ft->TM.state_frame < YS_JUMP_PEAK_FRAME;

    if (ft->flags.hitlag) {
        ResetRecoveryPlans();
        DIIn(ft);

    } else if (IsAirActionable(cpu)) {
        // AIR DODGE TO LEDGE: the dodge can't grab, the helpless fall after it can
        if (
            OptEnabled(OPT_YOSHI_AIRDODGE_LEDGE) && !r.tumble && g.h < -YS_GRAB_Y
            && (DodgePlanned() || (!rising && !r.can_jump))
            && DodgeThink(ft, &g, true, YS_AIRDODGE_LEDGE_CHANCE, true)
        ) {

        // JUMP
        } else if (
            r.can_jump && r.vel.Y < 0.5f
            && (
                r.to_grab.Y > YS_JUMP_LATEST
                || (high && r.to_grab.Y > -30.f && r.to_grab.Y < 10.f && r.out > 10.f && OneIn(YS_JUMP_HIGH_CHANCE))
                || (low && r.to_grab.Y >= 10.f && OneIn(YS_JUMP_LOW_CHANCE))
                || (!high && !low && r.to_grab.Y > 20.f)
            )
        ) {
            JumpHome(ft, &g);

        // EGG TOSS with the height to spare for it, and a jump for after
        } else if (
            OptEnabled(OPT_YOSHI_EGG) && !rising && g.h - YS_EGG_DROP + (r.can_jump ? YS_JUMP_RISE : 0.f) > -YS_GRAB_Y
            && PlayerInReach(ft, 70.f, 10) && OneIn(YS_EGG_CHANCE)
        ) {
            Press(ft, PAD_BUTTON_B);
            SetStick(ft, 0.f, 1.f);

        // AIR DODGE TO STAGE
        } else if (
            OptEnabled(OPT_YOSHI_AIRDODGE_STAGE) && !r.tumble && !rising
            && DodgeThink(ft, &g, false, YS_AIRDODGE_STAGE_CHANCE, false)
        ) {

        // WAIT
        } else {
            SteerHome(ft, &g);
        }

    } else if (DodgeState(state)) {
        DodgeSteer(ft, &g);
    } else {
        SteerHome(ft, &g);
    }
}

// Peach ----------------------------------------------------------------

#define PE_GRAB_X 12.f
#define PE_GRAB_Y 8.f
// The double jump dips for 8 frames, then rises 33.2 by frame 50; holding
// jump floats at its top (the game only checks from frame 30). The parasol
// rises 36.8 by frame 33 and can only grab on the way down.
#define PE_JUMP_PEAK_FRAME 50
#define PE_JUMP_LATEST 33.f

#define PE_FLOAT_STAGE_CHANCE 18
#define PE_FLOAT_LOW_CHANCE 6
#define PE_PARASOL_CHANCE 6
#define PE_BOMBER_CHANCE 20
#define PE_FLOAT_AERIAL_CHANCE 3

#define PE_STATE_FLOAT 341
#define PE_STATE_PARASOL 363
#define PE_PARASOL_TURN 5 // the frame the stick can turn her around

static void Think_Peach(GOBJ *cpu, u32 opt_flags) {
    FighterData *ft = cpu->userdata;
    RecoveryInfo r = GetRecoveryInfo(ft, PE_GRAB_X, PE_GRAB_Y);
    SpacieGeo g = SpacieGetGeo(ft);
    int state = ft->state_id;
    bool has_float = ft->fighter_var.ft_var1 != 0; // fp+222C, cleared once she floats
    bool jumping = state == ASID_JUMPAERIALF || state == ASID_JUMPAERIALB;
    bool rising = jumping && ft->TM.state_frame < PE_JUMP_PEAK_FRAME;
    // Over the stage and above the ledge: stop floating and land.
    bool over_stage = r.to_ledge.X * r.dir < -10.f && r.to_ledge.Y < 0.f;
    bool parasol_range = OptEnabled(OPT_PEACH_PARASOL)
        && r.to_grab.Y > 2.f && r.out < 20.f && UpBReaches(ft, opt_flags, &g);
    bool parasol_late = UpBLastCall(ft, opt_flags, &g) && (IsAirActionable(cpu) || state == PE_STATE_FLOAT);
    if (OptEnabled(OPT_PEACH_PARASOL) && parasol_late)
        parasol_range = true;

    if (ft->flags.hitlag) {
        ResetRecoveryPlans();
        DIIn(ft);

    // FLOATING: holding jump keeps it going for up to 150 frames
    } else if (state == PE_STATE_FLOAT) {
        if (
            OptEnabled(OPT_PEACH_FLOAT_AERIALS) && PlayerInReach(ft, 22.f, 5)
            && OneIn(PE_FLOAT_AERIAL_CHANCE)
        ) {
            FighterData *hmn = Fighter_GetGObj(0)->userdata;
            ft->cpu.held |= PAD_BUTTON_Y;
            Press(ft, PAD_BUTTON_A);
            SetStick(ft, sign(hmn->phys.pos.X - r.pos.X), 0.f);
        } else if (parasol_range && (OneIn(PE_PARASOL_CHANCE) || parasol_late)) {
            Press(ft, PAD_BUTTON_B);
            SetStick(ft, 0.f, 1.f);
        } else if (over_stage) {
            SetStick(ft, r.dir, 0.f);
        } else {
            ft->cpu.held |= PAD_BUTTON_Y;
            SteerHome(ft, &g);
        }

    } else if (IsAirActionable(cpu)) {
        // DOUBLE JUMPING: let it rise, holding jump to float at the top.
        // Down and jump, or the parasol, would cut it short.
        if (jumping && (pe_float_after_jump || rising)) {
            if (pe_float_after_jump)
                ft->cpu.held |= PAD_BUTTON_Y;
            SteerHome(ft, &g);

        // DOUBLE JUMP
        } else if (
            r.can_jump && r.vel.Y < 0.5f
            && (
                parasol_late || r.to_grab.Y > PE_JUMP_LATEST
                || (OptEnabled(OPT_PEACH_FLOAT_STAGE) && r.to_grab.Y > -15.f && r.out > 15.f && OneIn(PE_FLOAT_STAGE_CHANCE))
            )
        ) {
            JumpHome(ft, &g);
            pe_float_after_jump = OptEnabled(OPT_PEACH_FLOAT_STAGE) && has_float;

        // FLOAT LOW: down and jump floats on the spot
        } else if (
            OptEnabled(OPT_PEACH_FLOAT_LOW) && has_float && !r.tumble && r.vel.Y < 0.f
            && r.to_grab.Y > -18.f && r.to_grab.Y < 12.f && r.out > 8.f
            && OneIn(PE_FLOAT_LOW_CHANCE)
        ) {
            ft->cpu.held |= PAD_BUTTON_Y; // held, not pressed, with the stick down
            SetStick(ft, 0.f, -1.f);

        // PARASOL
        } else if (
            parasol_range && r.vel.Y < 0.5f && (!r.can_jump || r.to_grab.Y < 25.f)
            && (OneIn(PE_PARASOL_CHANCE) || parasol_late)
        ) {
            Press(ft, PAD_BUTTON_B);
            SetStick(ft, 0.f, 1.f);

        // PEACH BOMBER
        } else if (
            OptEnabled(OPT_PEACH_BOMBER) && r.out > 45.f
            && r.to_ledge.Y > -35.f && r.to_ledge.Y < 15.f && OneIn(PE_BOMBER_CHANCE)
        ) {
            Press(ft, PAD_BUTTON_B);
            SetStick(ft, r.dir, 0.f);

        // WAIT
        } else {
            SteerHome(ft, &g);
        }

    } else {
        // parasol, bomber, float fall and helpless: steer home
        SteerHome(ft, &g);
        if (state == PE_STATE_PARASOL && ft->TM.state_frame <= PE_PARASOL_TURN)
            DontTurn(ft, &g);
    }
}

// Luigi ----------------------------------------------------------------

// The up special's real rise: it falls for the 8 frames before the root motion
// counts, then rises at 0.95 of it, straight up, 41.8 by frame 26. It comes
// back down from there, and that's when it can grab (facing the ledge), so its
// top should be right at the box or fall into it.
#define LG_UPB_RISE 41.8f
#define LG_UPB_TOP_MAX 8.f // the plain up special's highest top over the ledge
// The stick past which the game reverses the up special, and short of where it
// tilts it. Held after the press, so Luigi ends facing the ledge.
#define LG_UPB_FACE_STICK 0.5f
// The Cyclone starts falling (0.7 down), and B only counts on frames 6 to 44
// (cmd var 2), at +0.8 up to 1.4 a press. Against 0.069 gravity that's a net
// +8 height at 10 presses a second, +25 at 15 and +33 at 20. It's out of control
// until frame 80. Starting one replaces his Y speed, so it's only for the way down.
#define LG_MASH_INTERVAL 4      // about 15 presses a second
#define LG_MASH_INTERVAL_FAST 3 // about 20
// A double jump counts as a backflip when the stick is 0.125 away from where he
// faces (ftCo_JumpAerial_Enter_Basic). Past that and the 0.28 deadzone, but no
// more: this is also how fast he leaves the stage.
#define LG_BACKFLIP_STICK 0.4f
// The Green Missile goes about 61 if the stick's flicked, or 46 if he's already
// holding in, and he ends up 54 to 57 lower. He keeps falling while he charges it,
// so a charge costs more than it gets him, and it's for high enough to up special
// after it.
#define LG_MISSILE_MIN_OUT 25.f
#define LG_MISSILE_MIN_H 0.f
// How much farther out than the box an up special can start for each unit its
// top is over the bottom of the box: it can't drift until it's falling.
#define LG_UPB_DRIFT_PER_RISE 0.25f

#define LG_STATE_MISSILE_START 349
#define LG_STATE_MISSILE_HOLD 350
#define LG_STATE_UPB_GROUND 355
#define LG_STATE_UPB 356
#define LG_STATE_CYCLONE 358

// Only a Cyclone touching down refreshes its lift (ftLuigi_SpecialAirLw_AirToGround).
// A real Luigi does that on the stage. A recovering CPU never does, and nothing
// else clears the flag: not his load, not his death, and fighter data isn't
// zeroed when it's allocated, so he can start the match with whatever the last
// fighter left there, and a savestate only brings that back. Every attempt, and
// every landing, is treated as having done it.
static void Recovery_RefreshCyclone(FighterData *ft) {
    if (ft->kind == FTKIND_LUIGI)
        ft->fighter_var.ft_var1 = 0; // fp+222C, set when a Cyclone ends its lift
}

static void LuigiUpB(FighterData *ft) {
    Press(ft, PAD_BUTTON_B);
    SetStick(ft, 0.f, 1.f);
}

// Hold between two outs, going by where he'd stop: letting go of the stick
// barely slows Luigi in the air.
static void LuigiSteer(FighterData *ft, const SpacieGeo *g, float lo, float hi) {
    float accel = ft->attr.aerial_drift_stick_mult + ft->attr.aerial_drift_base;
    float out = g->out - g->vx * fabs(g->vx) / (2.f * accel);
    SetStick(ft, out > hi ? g->dir : out < lo ? -g->dir : 0.f, 0.f);
}

// How far in a backflip from here gets by the time it's fallen back to the box:
// the whole of the jump, not just its rise. Luigi floats, and that's most of it.
static float LuigiBackflipReach(FighterData *ft, const SpacieGeo *g, float highest) {
    CollData *coll = &ft->coll_data;
    int rise_frames;
    float peak = fmin(g->h, highest) + SpacieJumpRise(ft, &rise_frames);
    float box_lo = coll->cliffgrab_y_offset - coll->cliffgrab_height * 0.5f;
    int fall_frames = SpacieFallFrames(ft, peak, 0.f, -box_lo);
    float back = -LG_BACKFLIP_STICK * ft->attr.air_jump_h_multiplier;
    return SpacieDriftReach(ft, back, rise_frames + fall_frames);
}

// A fall through the box grabs the ledge, so a plan that finishes from under it
// waits just outside the box until it's past, then lines up.
static void LuigiWait(FighterData *ft, const SpacieGeo *g, const LuigiPlan *p, float box_hi) {
    bool from_under = p->kind == LG_PLAN_SWEETSPOT || p->kind == LG_PLAN_BACKFLIP;
    if (from_under && g->h > -box_hi - 2.f && g->out > p->out_lo)
        LuigiSteer(ft, g, g->reach + 2.f, g->reach + 6.f);
    else
        LuigiSteer(ft, g, p->out_lo + 1.f, p->out_hi - 1.f);
}

static LuigiPlan LuigiMakePlan(FighterData *ft, const SpacieGeo *g, int kind) {
    CollData *coll = &ft->coll_data;
    float box_lo = coll->cliffgrab_y_offset - coll->cliffgrab_height * 0.5f;
    float box_hi = coll->cliffgrab_y_offset + coll->cliffgrab_height * 0.5f;
    LuigiPlan p = {
        .kind = kind,
        .out_lo = g->reach - coll->cliffgrab_width + 1.f,
        .out_hi = g->reach - 1.f,
        .last = 3.f - box_hi - LG_UPB_RISE,
        .jump_at = SpacieRand(-15.f, 5.f),
        .cyclone = HSD_Randi(3) != 0,
        .missile = HSD_Randi(2) == 0,
    };
    switch (kind) {
        case LG_PLAN_UPB:
            p.lo = -box_lo - LG_UPB_RISE;
            p.hi = SpacieRand(2.f - box_lo, LG_UPB_TOP_MAX) - LG_UPB_RISE;
            break;
        case LG_PLAN_EARLY:
            p.lo = -8.f;
            p.hi = 12.f;
            p.out_hi = g->reach - 2.f;
            break;
        case LG_PLAN_SWEETSPOT:
            p.lo = p.last;
            p.hi = -box_lo - LG_UPB_RISE;
            p.out_hi = g->reach - 2.f;
            p.cyclone = false; // only if it's needed: this one wants to be low
            break;
        case LG_PLAN_BACKFLIP: {
            // From low enough that the top of the jump is around the box.
            int rise_frames;
            float rise = SpacieJumpRise(ft, &rise_frames);
            p.lo = 2.f - box_hi - rise;
            p.hi = 6.f - rise;
            p.cyclone = false;
            break;
        }
    }
    return p;
}

// Each attempt picks one checked way to finish, or the plain up special with
// none checked. A backflip that won't reach the ledge falls to the up special.
static void LuigiChoosePlan(FighterData *ft, u32 opt_flags, const SpacieGeo *g) {
    int kinds[3], n = 0;
    if (OptEnabled(OPT_LUIGI_UPB_EARLY))
        kinds[n++] = LG_PLAN_EARLY;
    if (OptEnabled(OPT_LUIGI_UPB_SWEETSPOT))
        kinds[n++] = LG_PLAN_SWEETSPOT;
    // Falls and jumps only grab the ledge they face, and a jump doesn't turn him.
    if (OptEnabled(OPT_LUIGI_BACKFLIP) && ft->jump.jumps_used < ft->attr.max_jumps
        && ft->facing_direction == g->dir)
        kinds[n++] = LG_PLAN_BACKFLIP;
    lg_plan = LuigiMakePlan(ft, g, n ? kinds[HSD_Randi(n)] : LG_PLAN_UPB);
}

// One actionable frame: get over the spot the plan finishes from, with the
// moves it needs, and finish.
static void LuigiThink(FighterData *ft, u32 opt_flags, const SpacieGeo *g) {
    if (lg_plan.kind == LG_PLAN_NONE)
        LuigiChoosePlan(ft, opt_flags, g);
    LuigiPlan *p = &lg_plan;
    CollData *coll = &ft->coll_data;
    bool airjump = ft->jump.jumps_used < ft->attr.max_jumps;
    bool backflip = p->kind == LG_PLAN_BACKFLIP;
    bool rising = g->vy + g->kby > 0.f;
    float box_hi = coll->cliffgrab_y_offset + coll->cliffgrab_height * 0.5f;
    float h = g->h + SpacieCarryUp(g); // where the knockback left will take it
    if (backflip && airjump)
        p->out_hi = g->reach - 2.f + LuigiBackflipReach(ft, g, p->hi);

    // The backflip's jump is spent: fall into the box, or up special if it's gone.
    if (backflip && !airjump) {
        if (g->h >= -box_hi - 2.f) {
            LuigiSteer(ft, g, p->out_lo, g->reach - 3.f);
            return;
        }
        *p = LuigiMakePlan(ft, g, LG_PLAN_UPB);
        backflip = false;
    }

    // Stage in drift reach before it falls past the ledge: just land.
    if (p->kind == LG_PLAN_UPB && h > 2.f
        && SpacieDriftReach(ft, g->vx, SpacieFallFrames(ft, g->h, g->vy, 0.f)) >= g->out + 4.f) {
        SetStick(ft, g->dir, 0.f);
        return;
    }

    // Whether drifting alone gets over the spot by the time it's fallen to the
    // lowest it can finish from. Higher up, the fall from the top adds some.
    float box_lo = coll->cliffgrab_y_offset - coll->cliffgrab_height * 0.5f;
    float out_hi = p->out_hi;
    if (p->kind == LG_PLAN_UPB)
        out_hi += fmax(h + LG_UPB_RISE + box_lo, 0.f) * LG_UPB_DRIFT_PER_RISE;
    int frames = h > p->lo ? SpacieFallFrames(ft, g->h, g->vy, p->lo) : 0;
    bool short_of_it = g->out - out_hi > SpacieDriftReach(ft, g->vx, frames);
    bool too_low = h < p->lo;
    // A backflip row that fell through can still use the jump it saved.
    bool jump = (OptEnabled(OPT_LUIGI_JUMP) || OptEnabled(OPT_LUIGI_BACKFLIP)) && airjump && !backflip;
    bool cyclone = OptEnabled(OPT_LUIGI_CYCLONE) && ft->fighter_var.ft_var1 == 0;

    // GREEN MISSILE across a long gap, from high enough to up special after it:
    // some attempts, and whenever it's all that's left
    if (
        OptEnabled(OPT_LUIGI_MISSILE) && (p->missile || (!jump && !cyclone)) && short_of_it && !rising
        && g->out > LG_MISSILE_MIN_OUT && g->h > LG_MISSILE_MIN_H && g->h < 38.f
    ) {
        // Let go of the stick for a frame, so it's flicked.
        lg_flick = !lg_flick;
        if (!lg_flick) {
            Press(ft, PAD_BUTTON_B);
            SetStick(ft, g->dir, 0.f);
        }

    // CYCLONE on the way down, needed or not: it's what the row is for. Before
    // the double jump, since its end has no drift: that's height better spent
    // with the jump still to come.
    } else if (
        cyclone && !rising && g->h < 6.f
        && (too_low || short_of_it || (p->cyclone && g->h < -6.f))
    ) {
        Press(ft, PAD_BUTTON_B);
        SetStick(ft, 0.f, -1.f);
        mash_timer = 0;

    // JUMP when it's needed, toward the stage
    } else if (jump && !rising && (too_low || (short_of_it && g->h < p->jump_at))) {
        JumpHome(ft, g);

    // BACKFLIP: the stick behind him makes it one
    } else if (backflip && !rising && g->h <= p->hi && g->out <= p->out_hi && g->out >= p->out_lo) {
        Press(ft, PAD_BUTTON_Y);
        SetStick(ft, -LG_BACKFLIP_STICK * ft->facing_direction, 0.f);

    // A backflip that's out of reach
    } else if (backflip && (too_low || short_of_it)) {
        *p = LuigiMakePlan(ft, g, LG_PLAN_UPB);
        LuigiSteer(ft, g, p->out_lo, p->out_hi);

    // UP SPECIAL from the spot, or from wherever at the last moment
    } else if (
        !backflip && !rising && h <= p->hi
        && ((g->out >= p->out_lo && g->out <= out_hi) || h < p->last)
    ) {
        LuigiUpB(ft);

    // WAIT
    } else {
        LuigiWait(ft, g, p, box_hi);
    }
}

static void Think_Luigi(GOBJ *cpu, u32 opt_flags) {
    FighterData *ft = cpu->userdata;
    SpacieGeo g = SpacieGetGeo(ft);
    int state = ft->state_id;

    if (ft->flags.hitlag) {
        ResetRecoveryPlans();
        DIIn(ft);

    // GREEN MISSILE STARTUP: with B let go, it launches as soon as it can
    } else if (state == LG_STATE_MISSILE_START || state == LG_STATE_MISSILE_HOLD) {
        SetStick(ft, g.dir, 0.f);

    // CYCLONE: mash in the window that counts, steering for the ledge or the stage
    } else if (state == LG_STATE_CYCLONE) {
        if (ft->ftcmd_var.flag2 && MashEvery(OptEnabled(OPT_LUIGI_FAST_MASH) ? LG_MASH_INTERVAL_FAST : LG_MASH_INTERVAL))
            Press(ft, PAD_BUTTON_B);
        if (g.h > 0.f)
            SetStick(ft, g.dir, 0.f);
        else
            LuigiSteer(ft, &g, g.reach - ft->coll_data.cliffgrab_width + 2.f, g.reach - 2.f);

    // UP SPECIAL: end facing the ledge
    } else if (state == LG_STATE_UPB || state == LG_STATE_UPB_GROUND) {
        SetStick(ft, g.dir * LG_UPB_FACE_STICK, 0.f);

    } else if (IsAirActionable(cpu)) {
        LuigiThink(ft, opt_flags, &g);

    // Helpless, or the end of a Green Missile: over the stage if it's there,
    // and otherwise into the box without going under it.
    } else if (g.h > 0.f) {
        SetStick(ft, g.dir, 0.f);
    } else {
        LuigiSteer(ft, &g, g.reach - ft->coll_data.cliffgrab_width + 2.f, g.reach - 2.f);
    }
}

// Dr. Mario ------------------------------------------------------------
//
// Mario too: the same moves, with a lower up special.

#define DR_GRAB_X 12.f
#define DR_GRAB_Y 8.f
// The up special rises 40.4 (Mario's 30.3) and moves 17.5 forward by frame 24, or less high and
// farther with the stick held in as it starts. He lines up this far out for it.
#define DR_UPB_FORWARD 15.f
#define DR_UPB_AIM_FRAMES 8
#define DR_CAPE_DROP(ft) ((ft)->kind == FTKIND_MARIO ? 10.f : 27.f)
#define DR_CAPE_CARRY 16.f // frames' worth of his drift
// A tornado mashed 10 times a second can end 12 lower than it started.
#define DR_TORNADO_SAFE 15.f

#define DR_JUMP_CHANCE 25
#define DR_TORNADO_CHANCE 10
#define DR_HOME_CHANCE 5
#define DR_CAPE_CHANCE 30
#define DR_UPB_CHANCE 6
#define DR_UPB_EARLY_CHANCE 20

#define DR_STATE_UPB 348
#define DR_STATE_TORNADO 350

// A tornado from here, mashed the whole way, falls right to the ledge after it.
// It carries him in 17, and farther the higher he starts, for the longer fall.
#define DR_HOME_LOWEST -23.f
#define DR_HOME_LOWEST_FAST -29.f
#define DR_HOME_HIGHEST -4.f
#define DR_HOME_OUT 26.f // from the lowest
#define DR_HOME_OUT_PER_H 0.25f

static bool dr_tilt_in; // this up special's held in as it starts

// Tilted in, it goes farther and not as high, so only when it has to be.
static bool DrTiltIn(FighterData *ft, const SpacieGeo *g) {
    return g->out > 20.f && !ReachesFrom(ft->kind == FTKIND_MARIO ? mr_reach : dr_reach, g->out, g->h);
}

static bool DrTornadoReaches(const SpacieGeo *g, bool fast) {
    SpacieGeo s = Settled(g);
    float lowest = fast ? DR_HOME_LOWEST_FAST : DR_HOME_LOWEST;
    return s.h > lowest && s.h < DR_HOME_HIGHEST && s.out > 4.f
        && s.out < DR_HOME_OUT + (s.h - lowest) * DR_HOME_OUT_PER_H;
}

static void Think_DrMario(GOBJ *cpu, u32 opt_flags) {
    FighterData *ft = cpu->userdata;
    RecoveryInfo r = GetRecoveryInfo(ft, DR_GRAB_X, DR_GRAB_Y);
    SpacieGeo g = SpacieGetGeo(ft);
    int state = ft->state_id;
    bool tornado_lifts = ft->fighter_var.ft_var3 == 0; // fp+2234, set when a tornado ends its lift
    bool cape_lifts = ft->fighter_var.ft_var4 == 0;    // fp+2238, set by the first cape each airtime
    bool jump = OptEnabled(OPT_DRMARIO_JUMP) && r.can_jump;
    SpacieGeo capes = g, sinks = g; // where he is after each, at worst
    capes.h -= DR_CAPE_DROP(ft);
    capes.out -= g.vx * DR_CAPE_CARRY;
    sinks.h -= DR_TORNADO_SAFE;
    bool last_call = UpBLastCall(ft, opt_flags, &g) && IsAirActionable(cpu);
    bool reaches = UpBReaches(ft, opt_flags, &g);

    if (ft->flags.hitlag) {
        ResetRecoveryPlans();
        DIIn(ft);

    // UP B
    } else if (state == DR_STATE_UPB && ft->TM.state_frame <= DR_UPB_AIM_FRAMES) {
        SetStick(ft, dr_tilt_in ? r.dir : 0.f, 0.f);

    // DR. TORNADO: mash for lift
    } else if (state == DR_STATE_TORNADO) {
        if (dr_home)
            SteerHome(ft, &g);
        else
            DriftHome(ft, &r, DR_UPB_FORWARD);
        if (MashB(OptEnabled(OPT_DRMARIO_FAST_MASH)))
            Press(ft, PAD_BUTTON_B);

    } else if (IsAirActionable(cpu)) {
        // DR. TORNADO right to the ledge
        if (
            OptEnabled(OPT_DRMARIO_TORNADO) && tornado_lifts && r.vel.Y < 0.f
            && DrTornadoReaches(&g, OptEnabled(OPT_DRMARIO_FAST_MASH)) && OneIn(DR_HOME_CHANCE)
        ) {
            Press(ft, PAD_BUTTON_B);
            SetStick(ft, 0.f, -1.f);
            mash_timer = 1;
            dr_home = true;

        // JUMP
        } else if (
            jump && r.vel.Y < 0.5f
            && (
                last_call
                || (r.to_grab.Y > 5.f && OneIn(DR_JUMP_CHANCE))
                || (r.out > 70.f && r.to_grab.Y > -20.f && OneIn(DR_JUMP_CHANCE))
            )
        ) {
            JumpHome(ft, &g);

        // CAPE STALL: the first cape each airtime stops the fall for a moment
        } else if (
            OptEnabled(OPT_DRMARIO_CAPE) && cape_lifts && r.vel.Y < 0.f && r.out > 10.f
            && r.to_grab.Y > -10.f && !last_call && UpBReaches(ft, opt_flags, &capes) && OneIn(DR_CAPE_CHANCE)
        ) {
            Press(ft, PAD_BUTTON_B);
            SetStick(ft, r.dir, 0.f);

        // DR. TORNADO while the first one this airtime still lifts
        } else if (
            OptEnabled(OPT_DRMARIO_TORNADO) && tornado_lifts && !jump && r.vel.Y < 0.f
            && (
                (r.to_grab.Y > 12.f && UpBReaches(ft, opt_flags, &sinks) && OneIn(DR_TORNADO_CHANCE))
                || (last_call && !reaches) // the up special alone doesn't make it
            )
        ) {
            Press(ft, PAD_BUTTON_B);
            SetStick(ft, 0.f, -1.f);
            mash_timer = 1;

        // UP B to the ledge
        } else if (
            !jump && r.vel.Y < 0.f && r.to_grab.Y > 0.f
            && ((reaches && r.to_grab.Y > 12.f && OneIn(DR_UPB_CHANCE)) || last_call)
        ) {
            Press(ft, PAD_BUTTON_B);
            SetStick(ft, 0.f, 1.f);
            dr_tilt_in = DrTiltIn(ft, &g);

        // UP B EARLY onto the stage
        } else if (
            OptEnabled(OPT_DRMARIO_UPB_EARLY) && r.to_grab.Y > -20.f && r.to_grab.Y <= 0.f
            && r.out < 25.f && OneIn(DR_UPB_EARLY_CHANCE)
        ) {
            Press(ft, PAD_BUTTON_B);
            SetStick(ft, 0.f, 1.f);
            dr_tilt_in = true;

        // WAIT
        } else if (dr_home) {
            SteerHome(ft, &g);
        } else {
            DriftHome(ft, &r, DR_UPB_FORWARD);
        }

    } else {
        DriftHome(ft, &r, DR_UPB_FORWARD);
    }
}

// Mr. Game & Watch -----------------------------------------------------
//
// His up special, Fire, rises 75.6 and moves 9 forward, or 66 and 37 with the stick
// held in as it starts. Holding away then turns him around, and he only grabs once
// he's coming down. Judgment does nothing for him: the game clears the flag that
// would stop his fall before it's read.

#define GW_GRAB_X 14.f
#define GW_GRAB_Y 8.f
#define GW_UPB_AIM_FRAMES 8
// Oil Panic stops his fall, but it's 49 frames with no steering.
#define GW_PANIC_DROP 45.f
#define GW_PANIC_CARRY 25.f // frames' worth of his drift

#define GW_JUMP_CHANCE 25
#define GW_FIRE_CHANCE 20
#define GW_FIRE_EARLY_CHANCE 20
#define GW_FIRE_LEDGE_CHANCE 2 // that he comes back down to the ledge, not the stage
#define GW_PANIC_CHANCE 30

#define GW_STATE_UPB 374
#define GW_STATE_PANIC 378

static bool gw_tilt_in; // this Fire's held in as it starts
static bool gw_to_ledge;

// Either way that makes it, and straight up if neither does.
static bool FireTiltIn(const SpacieGeo *g) {
    return FireReaches(gw_reach_in, g) && (!FireReaches(gw_reach, g) || OneIn(2));
}

static void Fire(FighterData *ft, bool tilt_in, bool to_ledge) {
    Press(ft, PAD_BUTTON_B);
    SetStick(ft, 0.f, 1.f);
    gw_tilt_in = tilt_in;
    gw_to_ledge = to_ledge;
}

static void Think_GameWatch(GOBJ *cpu, u32 opt_flags) {
    FighterData *ft = cpu->userdata;
    RecoveryInfo r = GetRecoveryInfo(ft, GW_GRAB_X, GW_GRAB_Y);
    SpacieGeo g = SpacieGetGeo(ft);
    int state = ft->state_id;
    bool jump = OptEnabled(OPT_GAW_JUMP) && r.can_jump;
    SpacieGeo panics = g; // where he is after one
    panics.h -= GW_PANIC_DROP;
    panics.out -= g.vx * GW_PANIC_CARRY;
    bool last_call = UpBLastCall(ft, opt_flags, &g) && IsAirActionable(cpu);

    if (ft->flags.hitlag) {
        ResetRecoveryPlans();
        DIIn(ft);

    // FIRE
    } else if (state == GW_STATE_UPB && ft->TM.state_frame <= GW_UPB_AIM_FRAMES) {
        SetStick(ft, gw_tilt_in ? r.dir : 0.f, 0.f);

    // OIL PANIC: the stick only turns him around
    } else if (state == GW_STATE_PANIC) {
        SetStick(ft, 0.f, 0.f);

    } else if (IsAirActionable(cpu)) {
        // JUMP
        if (
            jump && r.vel.Y < 0.5f
            && (
                last_call
                || (r.to_grab.Y > 5.f && OneIn(GW_JUMP_CHANCE))
                || (r.out > 70.f && r.to_grab.Y > -20.f && OneIn(GW_JUMP_CHANCE))
            )
        ) {
            JumpHome(ft, &g);

        // OIL PANIC STALL
        } else if (
            OptEnabled(OPT_GAW_PANIC) && r.vel.Y < 0.f && r.out > 10.f && !last_call
            && UpBReaches(ft, opt_flags, &panics) && OneIn(GW_PANIC_CHANCE)
        ) {
            Press(ft, PAD_BUTTON_B);
            SetStick(ft, 0.f, -1.f);

        // FIRE from under the ledge, back down to it or onto the stage
        } else if (
            !jump && r.vel.Y < 0.f && r.to_grab.Y > 0.f
            && ((UpBReaches(ft, opt_flags, &g) && r.to_grab.Y > 12.f && OneIn(GW_FIRE_CHANCE)) || last_call)
        ) {
            Fire(ft, FireTiltIn(&g), OneIn(GW_FIRE_LEDGE_CHANCE));

        // FIRE EARLY onto the stage
        } else if (
            OptEnabled(OPT_GAW_FIRE_EARLY) && r.to_grab.Y > -30.f && r.to_grab.Y <= 0.f
            && r.out < 30.f && OneIn(GW_FIRE_EARLY_CHANCE)
        ) {
            Fire(ft, true, false);

        // WAIT
        } else {
            SteerHome(ft, &g);
        }

    } else if (state == GW_STATE_UPB || (ASID_FALLSPECIAL <= state && state <= ASID_FALLSPECIALB)) {
        SetStick(ft, gw_to_ledge ? WaitStick(ft, &g) : HomeStick(ft, &g), 0.f);
    } else {
        SteerHome(ft, &g);
    }
}

// Donkey Kong ----------------------------------------------------------
//
// His up special, Spinning Kong, only rises 25, but it takes 53 frames to and goes
// as far as 100 in by the time he's done. He grabs once he's coming down, whichever
// way he faces, or lands on the stage still spinning.

#define DK_GRAB_X 15.f
#define DK_GRAB_Y 15.f
// The Headbutt stops his fall, but it's 58 frames with no steering.
#define DK_BUTT_DROP 45.f
#define DK_BUTT_CARRY 11.f // frames' worth of his drift

#define DK_JUMP_CHANCE 25
#define DK_SPIN_CHANCE 20
#define DK_SPIN_EARLY_CHANCE 20
#define DK_SPIN_LEDGE_CHANCE 2 // that he comes back down to the ledge, not the stage
#define DK_BUTT_CHANCE 30

#define DK_STATE_HEADBUTT 380
#define DK_STATE_UPB 382

static bool dk_to_ledge;

static void Spin(FighterData *ft, bool to_ledge) {
    Press(ft, PAD_BUTTON_B);
    SetStick(ft, 0.f, 1.f);
    dk_to_ledge = to_ledge;
}

static void Think_DK(GOBJ *cpu, u32 opt_flags) {
    FighterData *ft = cpu->userdata;
    RecoveryInfo r = GetRecoveryInfo(ft, DK_GRAB_X, DK_GRAB_Y);
    SpacieGeo g = SpacieGetGeo(ft);
    int state = ft->state_id;
    bool jump = OptEnabled(OPT_DK_JUMP) && r.can_jump;
    SpacieGeo butts = g; // where he is after one
    butts.h -= DK_BUTT_DROP;
    butts.out -= g.vx * DK_BUTT_CARRY;
    bool last_call = UpBLastCall(ft, opt_flags, &g) && IsAirActionable(cpu);

    if (ft->flags.hitlag) {
        ResetRecoveryPlans();
        DIIn(ft);

    // HEADBUTT: no steering
    } else if (state == DK_STATE_HEADBUTT) {
        SetStick(ft, 0.f, 0.f);

    } else if (IsAirActionable(cpu)) {
        // JUMP
        if (
            jump && r.vel.Y < 0.5f
            && (
                last_call
                || (r.to_grab.Y > 5.f && OneIn(DK_JUMP_CHANCE))
                || (r.out > 70.f && r.to_grab.Y > -20.f && OneIn(DK_JUMP_CHANCE))
            )
        ) {
            JumpHome(ft, &g);

        // HEADBUTT STALL
        } else if (
            OptEnabled(OPT_DK_HEADBUTT) && r.vel.Y < 0.f && r.out > 10.f && !last_call
            && UpBReaches(ft, opt_flags, &butts) && OneIn(DK_BUTT_CHANCE)
        ) {
            Press(ft, PAD_BUTTON_B);
            SetStick(ft, r.dir, 0.f);

        // SPINNING KONG back down to the ledge, or onto the stage
        } else if (
            !jump && r.vel.Y < 0.f
            && (last_call || (UpBReaches(ft, opt_flags, &g) && r.to_grab.Y > 0.f && OneIn(DK_SPIN_CHANCE)))
        ) {
            Spin(ft, OneIn(DK_SPIN_LEDGE_CHANCE));

        // SPINNING KONG EARLY onto the stage
        } else if (
            OptEnabled(OPT_DK_SPIN_EARLY) && r.vel.Y < 0.f && 0.f < g.h && g.h < 40.f
            && r.out < 70.f && OneIn(DK_SPIN_EARLY_CHANCE)
        ) {
            Spin(ft, false);

        // WAIT
        } else {
            SteerHome(ft, &g);
        }

    } else if (state == DK_STATE_UPB || (ASID_FALLSPECIAL <= state && state <= ASID_FALLSPECIALB)) {
        SetStick(ft, dk_to_ledge ? WaitStick(ft, &g) : HomeStick(ft, &g), 0.f);
    } else {
        SteerHome(ft, &g);
    }
}

// Zelda and Mewtwo -----------------------------------------------------
//
// They vanish as Sheik does (Vanish_Moves), but without steering as it starts. Zelda
// falls 19 in those 34 frames. Mewtwo's gone in 8, after hardly falling at all.

#define VN_JUMP_CHANCE 25
#define VN_SKIP_CHANCE 3 // attempts that vanish without the double jump, if they can
#define VN_UPB_CHANCE(ft) ((ft)->kind == FTKIND_MEWTWO ? 12 : 30)
#define VN_EARLY_H(ft) ((ft)->kind == FTKIND_MEWTWO ? 60.f : 25.f) // any higher, they fall first

static void Think_Vanish(GOBJ *cpu, u32 opt_flags) {
    FighterData *ft = cpu->userdata;
    const VanishMove *v = VanishOf(ft->kind);
    SpacieGeo g = SpacieGetGeo(ft);
    int state = ft->state_id;
    bool jump = OptEnabled(OPT_VANISH_JUMP) && ft->jump.jumps_used < ft->attr.max_jumps;
    if (vn_skips < 0)
        vn_skips = OneIn(VN_SKIP_CHANCE);
    bool early = (!jump || vn_skips) && g.h < VN_EARLY_H(ft);
    // Mewtwo's double jump drops 8 before it rises 58.
    bool jumping = ft->kind == FTKIND_MEWTWO && ASID_JUMPAERIALF <= state && state <= ASID_JUMPAERIALB;
    if (jumping)
        go_wait = go_look = 0;
    bool over = ft->flags.hitlag || ft->phys.air_state == 0; // UpBCall forgets the last attempt then
    bool go = (over || (!jumping && IsAirActionable(cpu)))
        && UpBCall(ft, opt_flags, &g, VanishesPressed, early ? VN_UPB_CHANCE(ft) : 0);
    if (go && jump && vn_skips)
        jump = !VanishesPressed(ft, opt_flags, &g);

    if (ft->flags.hitlag) {
        ResetRecoveryPlans();
        DIIn(ft);

    // VANISHING: the stick's only read as they go
    } else if (state == v->state) {
        if (ft->TM.state_frame >= v->frames - 1)
            vn_to_ledge = VN_AIMS_TO_LEDGE >> VanishGo(ft, v, opt_flags, &g) & 1;

    } else if (IsAirActionable(cpu)) {
        // JUMP
        if (
            jump && g.vy < 0.5f
            && (go || (!vn_skips && (g.h < -v->under || g.out > 80.f) && OneIn(VN_JUMP_CHANCE)))
        ) {
            JumpHome(ft, &g);

        // VANISH
        } else if (!jump && go && VanishAims(v->kind, opt_flags)) {
            Press(ft, PAD_BUTTON_B);
            SetStick(ft, 0.f, 1.f);

        // WAIT
        } else {
            SteerHome(ft, &g);
        }

    } else if (ASID_FALLSPECIAL <= state && state <= ASID_FALLSPECIALB) {
        SetStick(ft, vn_to_ledge ? WaitStick(ft, &g) : HomeStick(ft, &g), 0.f);
    } else {
        SteerHome(ft, &g);
    }
}

// Ice Climbers ---------------------------------------------------------
//
// Popo is the CPU here; Nana follows him with the game's own AI. Squall
// Hammer and Belay both end helpless, so it's one or the other.

#define IC_GRAB_X 10.f
#define IC_GRAB_Y 6.f
#define IC_JUMP_LATEST 30.f      // the double jump rises about 35
// Belay checks for Nana within 60 on its fifth frame; ask for a little less.
#define IC_BELAY_NANA_RANGE 45.f
// Nana's thrown up and pulls Popo after her: 115 to 140 up in all, less what he
// falls while he winds up. Low down it's the blast zone that he has to go before.
#define IC_BELAY_REACH 100.f
#define IC_BELAY_DROP 28.f
#define IC_BELAY_OUT 38.f
#define IC_BELAY_OUT_LAST 65.f // he keeps drifting in on the way up
// He drifts up to 1 a frame at the stage on the way, and mustn't end up under it.
#define IC_BELAY_DEEP 45.f
#define IC_BELAY_DEEP_OUT 6.f
// Alone, from right beside the ledge: 1.8 up against 0.1 gravity, about 16.
#define IC_BELAY_SOLO_REACH 28.f
#define IC_BELAY_SOLO_OUT 11.f
// Squall Hammer with Nana lifts 45 even at 7 presses a second. Alone it ends lower
// than it started, and only grabs from 16 to 25 under or higher.
#define IC_SQUALL_SOLO_LATEST 12.f
#define IC_SQUALL_LIFT 40.f

#define IC_JUMP_CHANCE 20
#define IC_BELAY_CHANCE 6
#define IC_SQUALL_CHANCE 10

#define IC_STATE_SQUALL_FIRST 345
#define IC_STATE_SQUALL_LAST 346

static bool NanaCanHelp(FighterData *popo) {
    GOBJ *nana = Fighter_GetSubcharGObj(popo->ply, 1);
    if (!nana)
        return false;
    FighterData *nn = nana->userdata;
    float dx = nn->phys.pos.X - popo->phys.pos.X;
    float dy = nn->phys.pos.Y - popo->phys.pos.Y;
    return !nn->flags.dead && !nn->flags.sleep && !nn->flags.hitlag && !nn->flags.hitstun
        && dx * dx + dy * dy < IC_BELAY_NANA_RANGE * IC_BELAY_NANA_RANGE;
}

static void Think_IceClimbers(GOBJ *cpu, u32 opt_flags) {
    FighterData *ft = cpu->userdata;
    RecoveryInfo r = GetRecoveryInfo(ft, IC_GRAB_X, IC_GRAB_Y);
    SpacieGeo g = SpacieGetGeo(ft);
    int state = ft->state_id;
    bool nana = NanaCanHelp(ft);
    bool belay = OptEnabled(OPT_ICS_BELAY);
    bool squall = OptEnabled(OPT_ICS_SQUALL);
    bool belay_last = r.to_grab.Y > IC_BELAY_REACH - 15.f || r.pos.Y < Stage_GetBlastzoneBottom() + IC_BELAY_DROP;

    if (ft->flags.hitlag) {
        ResetRecoveryPlans();
        DIIn(ft);

    // SQUALL HAMMER: mash for lift
    } else if (IC_STATE_SQUALL_FIRST <= state && state <= IC_STATE_SQUALL_LAST) {
        if (MashB(OptEnabled(OPT_ICS_FAST_MASH)))
            Press(ft, PAD_BUTTON_B);
        SetStick(ft, r.dir, 0.f);

    } else if (IsAirActionable(cpu)) {
        // JUMP
        if (
            r.can_jump && r.vel.Y < 0.5f
            && (
                r.to_grab.Y > IC_JUMP_LATEST
                || (r.to_grab.Y > 5.f && OneIn(IC_JUMP_CHANCE))
                || (r.out > 60.f && r.to_grab.Y > -20.f && OneIn(IC_JUMP_CHANCE))
            )
        ) {
            JumpHome(ft, &g);

        // BELAY while Nana is close
        } else if (
            belay && nana && !r.can_jump && r.vel.Y < 0.5f && r.out < (belay_last ? IC_BELAY_OUT_LAST : IC_BELAY_OUT)
            && r.to_grab.Y > 5.f && r.to_grab.Y < IC_BELAY_REACH
            && (r.to_grab.Y < IC_BELAY_DEEP || r.out > IC_BELAY_DEEP_OUT)
            && (OneIn(IC_BELAY_CHANCE) || belay_last)
        ) {
            Press(ft, PAD_BUTTON_B);
            SetStick(ft, 0.f, 1.f);

        // SOLO BELAY: little height, but more than Squall Hammer's alone
        } else if (
            belay && !nana && !r.can_jump && r.vel.Y < 0.f && g.out < IC_BELAY_SOLO_OUT
            && -g.h < IC_BELAY_SOLO_REACH && -g.h > (squall ? IC_SQUALL_SOLO_LATEST + 1.f : 9.f)
        ) {
            Press(ft, PAD_BUTTON_B);
            SetStick(ft, 0.f, 1.f);

        // SQUALL HAMMER across a gap, or for height when Belay can't help
        } else if (
            squall && !r.can_jump && r.vel.Y < 0.5f && r.to_grab.Y > -20.f
            && (
                (r.out > 35.f && (!nana || !belay || r.to_grab.Y < IC_SQUALL_LIFT) && OneIn(IC_SQUALL_CHANCE))
                || (r.to_grab.Y > 5.f && (!nana || !belay) && (OneIn(IC_SQUALL_CHANCE) || -g.h > IC_SQUALL_SOLO_LATEST))
                || r.to_grab.Y > IC_BELAY_REACH - 10.f || (belay_last && r.out > IC_BELAY_OUT_LAST)
            )
        ) {
            Press(ft, PAD_BUTTON_B);
            SetStick(ft, r.dir, 0.f);
            mash_timer = 1;

        // WAIT
        } else {
            SteerHome(ft, &g);
        }

    } else {
        SteerHome(ft, &g);
    }
}

// Jigglypuff -----------------------------------------------------------
//
// Five midair jumps (each one at least 28 frames after the last), the
// fastest air drift in the game, and Pound to cover distance. Each attempt
// picks a height to hold: above the ledge to drift onto the stage, or level
// with the ledge to grab it.

#define PR_GRAB_X 10.f
#define PR_GRAB_Y 5.f
#define PR_HIGH_ABOVE 25.f
#define PR_AERIAL_SIZE 20.f

#define PR_JUMP_CHANCE 6
#define PR_POUND_CHANCE 25
#define PR_AERIAL_CHANCE 3

#define PR_STATE_JUMP_FIRST 341
#define PR_STATE_JUMP_LAST 345
#define PR_STATE_POUND 364

// Whether to jump high this attempt, picked once.
static bool JumpsHigh(bool high, bool low) {
    if (pr_high < 0)
        pr_high = high && (!low || HSD_Randi(2));
    return pr_high;
}

// Back air at a player behind, forward or neutral air in front.
static bool AerialAtPlayer(FighterData *ft, const RecoveryInfo *r) {
    FighterData *hmn = Fighter_GetGObj(0)->userdata;
    float facing = ft->facing_direction;
    if (!PlayerInReach(ft, PR_AERIAL_SIZE, 6) || !OneIn(PR_AERIAL_CHANCE))
        return false;
    Press(ft, PAD_BUTTON_A);
    if ((hmn->phys.pos.X - r->pos.X) * facing < 0.f)
        SetStick(ft, -facing, 0.f);
    else if (OneIn(2))
        SetStick(ft, facing, 0.f);
    return true;
}

static void Think_Puff(GOBJ *cpu, u32 opt_flags) {
    FighterData *ft = cpu->userdata;
    RecoveryInfo r = GetRecoveryInfo(ft, PR_GRAB_X, PR_GRAB_Y);
    int state = ft->state_id;
    bool actionable = IsAirActionable(cpu)
        || (PR_STATE_JUMP_FIRST <= state && state <= PR_STATE_JUMP_LAST);

    bool high = JumpsHigh(OptEnabled(OPT_PUFF_JUMP_HIGH), OptEnabled(OPT_PUFF_JUMP_LOW));
    float hold_y = high ? r.ledge.Y + PR_HIGH_ABOVE : r.ledge.Y - PR_GRAB_Y;

    if (ft->flags.hitlag) {
        ResetRecoveryPlans();
        DIIn(ft);

    // POUND: the angle, up to 20 degrees up, is read on frame 12
    } else if (state == PR_STATE_POUND) {
        SetStick(ft, r.dir, 0.5f);

    } else if (actionable) {
        // AERIAL
        if (OptEnabled(OPT_PUFF_AERIALS) && AerialAtPlayer(ft, &r)) {

        // JUMP back up to the planned height
        } else if (
            r.can_jump && r.vel.Y < -0.3f && r.pos.Y < hold_y
            && (OneIn(PR_JUMP_CHANCE) || r.to_grab.Y > 15.f)
        ) {
            Press(ft, PAD_BUTTON_Y);
            SetStick(ft, r.dir, 0.f);

        // POUND across a gap
        } else if (
            OptEnabled(OPT_PUFF_POUND) && r.out > 25.f
            && r.to_ledge.Y > -40.f && r.to_ledge.Y < 15.f && OneIn(PR_POUND_CHANCE)
        ) {
            Press(ft, PAD_BUTTON_B);
            SetStick(ft, r.dir, 0.5f);

        // WAIT
        } else {
            DriftHome(ft, &r, 0.f);
        }

    } else {
        DriftHome(ft, &r, 0.f);
    }
}

// Grapples: Samus's and the Links' ---------------------------------------
//
// The head leaves the hand some frames after the press and flies level, at its own
// speed and as fast as they were going, until the chain runs out, and only latches
// onto a wall: a ceiling, like the underside Battlefield has from 6 under the ledge,
// just turns it down. A miss is helpless, so it's flown in their head first, every
// frame. Too close and the hand's already past the wall, which cancels it.
//
// The chain isn't straight: each link's pulled along behind the one ahead of it, so
// as they fall it curves down from the head to the hand and takes more links than the
// distance does, 44 to go 36 for Samus. ChainReaches is the game's own loop
// (it_802B9328 and it_802A4BFC, as in scripts/recovery_spots.py's Chain).
//
// Reeling in, they end up a hand under where it hit, or more: the longer they've hung,
// the farther the hand is over their head. That's the ledge if it's in their grab box,
// which is 5 taller and 5 higher for this, and otherwise a hop up the wall, which is
// often the ledge too, and they can act after it.
typedef struct Tether {
    u8 kind;
    u8 frames;               // from the press to the throw
    u16 state, latched;
    u8 links;                // that they count on: a few under what it has
    bool taut;               // always a whole length apart
    Vec2 throw, hand;        // where it leaves from, and where the hand is after that
    float speed, length;     // the head's, and a link's
    float head;              // how far ahead it reaches
    float min_x;
    float min_depth, max_depth;
} Tether;
static const Tether Tethers[] = {
    { FTKIND_SAMUS, 7, 357, 358, 42, true, { 7.62f, 9.15f }, { 9.f, 8.35f }, 1.95f, 1.f, 1.5f, 13.f, 2.f, 11.f },
    { FTKIND_LINK, 10, 360, 361, 20, false, { 15.73f, 10.48f }, { 14.66f, 10.f }, 4.05f, 1.8f, 1.f, 21.f, 2.f, 14.f },
    { FTKIND_YOUNGLINK, 10, 360, 361, 13, false, { 11.94f, 7.9f }, { 11.09f, 7.85f }, 4.05f, 1.8f, 1.f, 17.f, 2.f, 14.f },
};
#define CHAIN_MAX 42
#define GRAPPLE_SPARE 1.5f     // the head has to make it this much farther
#define GRAPPLE_ARM_BACK 30    // Samus pulls her arm back from here
#define GRAPPLE_WALL_SPARE 1.f // it's a wall this far over and under where it hits, too
#define GRAPPLE_SLOW_FRAMES 20 // they only fall at a fifth of their gravity for these
#define TETHER_DRIFT_OUT 20.f  // they drift in after it from farther out than this
#define GRAPPLE_CHANCE 6
// Once latched, A reels them in. They can hang for 180 frames before the grapple
// lets go, open to be hit the whole time, so one in REEL_NOW_CHANCE they reel
// in right away, and otherwise somewhere in the first HANG_MAX frames.
#define REEL_FRAME 4
#define REEL_NOW_CHANCE 3
#define HANG_MAX 150
static int tether_hang = -1; // this grapple's, in frames since it latched, -1 until it does

static const Tether *TetherOf(int kind) {
    for (int i = 0; i < countof(Tethers); ++i)
        if (Tethers[i].kind == kind)
            return &Tethers[i];
    return 0;
}

// Whether the side of the stage is a wall at `h`, under the ledge, not a ceiling.
static bool WallAt(const SpacieGeo *g, float h) {
    CollDataStage *stage = *stc_colldata;
    CollLine *lines = *stc_collline;
    CollVert *verts = *stc_collvert;
    if (!stage || !lines || !verts)
        return false;
    float inset = 1000.f;
    bool wall = false;
    for (int i = 0; i < stage->line_num; ++i) {
        CollLineDesc *line = lines[i].desc;
        if (!line || line->is_floor || line->disabled || (((u8 *)line)[0xE] & 1)
            || !GrColl_CheckIfLineEnabled(i)
            || line->vert_prev < 0 || line->vert_next < 0
            || line->vert_prev >= stage->vert_num || line->vert_next >= stage->vert_num)
            continue;
        Vec2 a = verts[line->vert_prev].pos_curr;
        Vec2 b = verts[line->vert_next].pos_curr;
        float ya = a.Y - g->ledge.Y, yb = b.Y - g->ledge.Y;
        if (ya == yb || fmin(ya, yb) > h || fmax(ya, yb) < h)
            continue;
        float at = (a.X + (b.X - a.X) * (h - ya) / (yb - ya) - g->ledge.X) * g->dir;
        if (at < inset) {
            inset = at;
            wall = !line->is_ceil;
        }
    }
    return wall;
}

static void LinkFollow(const Tether *t, Vec2 ahead, Vec2 *at, bool taut) {
    float x = at->X - ahead.X, y = at->Y - ahead.Y;
    float apart = sqrtf(x * x + y * y);
    if (apart > t->length || (taut && apart > 0.f)) {
        at->X = ahead.X + x * t->length / apart;
        at->Y = ahead.Y + y * t->length / apart;
    }
}

// A frame of the chain, once the head's moved: whether it still reaches the hand.
static bool ChainReaches(const Tether *t, Vec2 *links, int *out, Vec2 head, Vec2 hand) {
    for (int i = 0; i < *out; ++i) {
        LinkFollow(t, head, &links[i], t->taut);
        head = links[i];
    }
    while (*out < t->links) {
        Vec2 *link = &links[*out];
        float x = hand.X - head.X, y = hand.Y - head.Y;
        *link = hand;
        if (x * x + y * y <= t->length * t->length) {
            *out += !t->taut;
            return true;
        }
        LinkFollow(t, head, link, true);
        head = *link;
        ++*out;
    }
    return false;
}

// Whether one thrown now latches on.
static u32 TetherLatches(FighterData *ft, u32 opt_flags, const SpacieGeo *g) {
    const Tether *t = TetherOf(ft->kind);
    float out = g->out, h = g->h, vx = g->vx, vy = g->vy, kbx = g->kbx, kby = g->kby;
    float accel = ft->attr.aerial_drift_stick_mult + ft->attr.aerial_drift_base;
    float wall = 0.f, speed = 0.f;
    static Vec2 links[CHAIN_MAX];
    Vec2 head = { 0.f, 0.f };
    int count = 0;
    if (ft->flags.used_tether || ft->facing_direction * g->dir <= 0.f)
        return false;
    for (int i = 0; i < GRAPPLE_ARM_BACK; ++i) {
        if (i == t->frames)
            speed = t->speed + vx + kbx;
        float gravity = ft->attr.gravity;
        if (i < GRAPPLE_SLOW_FRAMES && vy + kby < 0.f)
            gravity *= 0.2f;
        vy = fmax(vy - gravity, -ft->attr.terminal_velocity);
        vx = out > TETHER_DRIFT_OUT ? fmin(vx + accel, ft->attr.aerial_drift_max) : SpacieSlow(vx, ft->attr.aerial_friction);
        SpacieKnockbackStep(&kbx, &kby, (*stc_ftcommon)->kb_frameDecay);
        out -= vx + kbx;
        h += vy + kby;
        if (i < t->frames)
            continue;
        if (i == t->frames) {
            head = (Vec2) { out - t->throw.X, h + t->throw.Y };
            if (speed <= 0.f || out < t->min_x || -head.Y < t->min_depth || -head.Y > t->max_depth
                || !WallAt(g, head.Y - GRAPPLE_WALL_SPARE) || !WallAt(g, head.Y + GRAPPLE_WALL_SPARE))
                return false;
            // where the wall stops it
            wall = t->head - EdgeWall(g, head.Y) - GRAPPLE_SPARE;
        }
        const Vec2 *hand = i == t->frames ? &t->throw : &t->hand;
        head.X = fmax(head.X - speed, wall);
        if (!ChainReaches(t, links, &count, head, (Vec2) { out - hand->X, h + hand->Y }))
            return false;
        if (head.X == wall)
            return true;
    }
    return false;
}

// Whether to go with one now, to a ledge in front of them. Without a jump, always by
// the last chance there is.
static bool TetherNow(FighterData *ft, u32 opt_flags, const SpacieGeo *g, bool jump) {
    if (g->vy + g->kby >= 0.f || !TetherLatches(ft, opt_flags, g))
        return false;
    if (OneIn(GRAPPLE_CHANCE))
        return true;
    SpacieGeo soon = FallAhead(ft, g, 1, UPB_LINEUP);
    return !jump && !TetherLatches(ft, opt_flags, &soon);
}

// In the grapple's own states: whether that's all there is to do this frame.
static bool TetherThink(FighterData *ft, const Tether *t, const SpacieGeo *g) {
    int state = ft->state_id;
    if (state == t->latched) {
        // press A to reel in; the reel ends on the ledge or in a hop up the wall
        if (tether_hang < 0)
            tether_hang = OneIn(REEL_NOW_CHANCE) ? REEL_FRAME : REEL_FRAME + HSD_Randi(HANG_MAX - REEL_FRAME);
        // every other frame, since only a new press counts
        int late = ft->TM.state_frame - tether_hang;
        if (late >= 0 && !(late & 1))
            Press(ft, PAD_BUTTON_A);
        return true;
    }
    if (state == t->state) {
        // drifting in after it, the head gets farther before the chain runs out
        SetStick(ft, g->out > TETHER_DRIFT_OUT ? g->dir : 0.f, 0.f);
        tether_hang = -1;
        return true;
    }
    return false;
}

// Link and Young Link --------------------------------------------------
//
// Their up special, Spin Attack, rises 47 in 41 frames but only comes in at 0.6 a
// frame (Young Link's 0.8), so the grapple's what gets them back from far out. It
// grabs facing either way, once it's coming down.

#define LK_GRAB_X 13.f
#define LK_GRAB_Y 15.f
#define LK_JUMP_CHANCE 25
#define LK_SPIN_CHANCE 20
#define LK_SPIN_EARLY_CHANCE 20
#define LK_SPIN_LEDGE_CHANCE 2 // that he comes back down to the ledge, not the stage
#define LK_STATE_UPB 357

static bool lk_to_ledge;

static void Think_Link(GOBJ *cpu, u32 opt_flags) {
    FighterData *ft = cpu->userdata;
    RecoveryInfo r = GetRecoveryInfo(ft, LK_GRAB_X, LK_GRAB_Y);
    SpacieGeo g = SpacieGetGeo(ft);
    int state = ft->state_id;
    bool jump = OptEnabled(OPT_LINK_JUMP) && r.can_jump;
    const Tether *grapple = TetherOf(ft->kind);
    bool last_call = UpBLastCall(ft, opt_flags, &g) && IsAirActionable(cpu);

    if (ft->flags.hitlag) {
        ResetRecoveryPlans();
        DIIn(ft);

    } else if (IsAirActionable(cpu)) {
        // GRAPPLE
        if (OptEnabled(OPT_LINK_GRAPPLE) && TetherNow(ft, opt_flags, &g, jump)) {
            Press(ft, PAD_TRIGGER_Z);

        // JUMP
        } else if (
            jump && r.vel.Y < 0.5f
            && (
                last_call
                || (r.to_grab.Y > 5.f && OneIn(LK_JUMP_CHANCE))
                || (r.out > 50.f && r.to_grab.Y > -20.f && OneIn(LK_JUMP_CHANCE))
            )
        ) {
            JumpHome(ft, &g);

        // SPIN ATTACK back down to the ledge, or onto the stage
        } else if (
            !jump && r.vel.Y < 0.f
            && (last_call || (UpBReaches(ft, opt_flags, &g) && r.to_grab.Y > 0.f && OneIn(LK_SPIN_CHANCE)))
        ) {
            Press(ft, PAD_BUTTON_B);
            SetStick(ft, 0.f, 1.f);
            lk_to_ledge = OneIn(LK_SPIN_LEDGE_CHANCE);

        // SPIN ATTACK EARLY onto the stage
        } else if (
            OptEnabled(OPT_LINK_SPIN_EARLY) && r.vel.Y < 0.f && 0.f < g.h && g.h < 30.f
            && r.out < 35.f && OneIn(LK_SPIN_EARLY_CHANCE)
        ) {
            Press(ft, PAD_BUTTON_B);
            SetStick(ft, 0.f, 1.f);
            lk_to_ledge = false;

        // WAIT
        } else {
            SteerHome(ft, &g);
        }

    } else if (TetherThink(ft, grapple, &g)) {
        return;
    } else if (state == LK_STATE_UPB || (ASID_FALLSPECIAL <= state && state <= ASID_FALLSPECIALB)) {
        SetStick(ft, lk_to_ledge ? WaitStick(ft, &g) : HomeStick(ft, &g), 0.f);
    } else {
        SteerHome(ft, &g);
    }
}

// Kirby ----------------------------------------------------------------
//
// Five jumps in the air like Jigglypuff's, which rise 24, 24, 18, 14 and 10 and
// drift 10 to 15 each. Then Final Cutter: 22 frames where he doesn't fall, up 45.5
// by frame 40, and down 4 a frame until he lands or grabs a ledge he faces. It only
// drifts 0.32 a frame until he drops, so it's for close in.

#define KB_GRAB_X 10.f
#define KB_GRAB_Y 8.f
#define KB_HIGH_ABOVE 25.f
#define KB_JUMP_CHANCE 6
#define KB_CUTTER_PLAN 3    // on one attempt in 3 he goes under for it with his jumps left
#define KB_CUTTER_UNDER 13.f // the highest he does from
#define KB_CUTTER_CHANCE 15
#define KB_CUTTER_NEAR 15.f // where he lines up, past where he'd grab the ledge as he falls
#define KB_CUTTER_FAR 20.f
#define KB_CUTTER_EARLY_CHANCE 25
#define KB_CUTTER_IN 12.f // out: from this close it lands on the stage, held in
#define KB_STATE_JUMP_FIRST 341
#define KB_STATE_JUMP_LAST 345
#define KB_STATE_CUTTER 389
#define KB_STATE_CUTTER_DROP 391

static bool kb_to_ledge; // This one comes back down to the ledge, not the stage.

static void Cutter(FighterData *ft, bool to_ledge) {
    Press(ft, PAD_BUTTON_B);
    SetStick(ft, 0.f, 1.f);
    kb_to_ledge = to_ledge;
}

static void Think_Kirby(GOBJ *cpu, u32 opt_flags) {
    FighterData *ft = cpu->userdata;
    RecoveryInfo r = GetRecoveryInfo(ft, KB_GRAB_X, KB_GRAB_Y);
    SpacieGeo g = SpacieGetGeo(ft);
    int state = ft->state_id;
    bool actionable = IsAirActionable(cpu)
        || (KB_STATE_JUMP_FIRST <= state && state <= KB_STATE_JUMP_LAST);
    bool high = JumpsHigh(OptEnabled(OPT_KIRBY_JUMP_HIGH), OptEnabled(OPT_KIRBY_JUMP_LOW));
    float hold_h = high ? KB_HIGH_ABOVE : -KB_GRAB_Y;
    bool cutter = OptEnabled(OPT_KIRBY_CUTTER);
    bool last_call = cutter && UpBLastCall(ft, opt_flags, &g) && actionable;
    if (kb_cutter < 0) // Always with neither jump row on.
        kb_cutter = cutter && ((!OptEnabled(OPT_KIRBY_JUMP_HIGH) && !OptEnabled(OPT_KIRBY_JUMP_LOW)) || OneIn(KB_CUTTER_PLAN));
    bool going_under = kb_cutter > 0 && UpBReaches(ft, opt_flags, &g);

    if (ft->flags.hitlag) {
        ResetRecoveryPlans();
        DIIn(ft);

    } else if (actionable) {
        // AERIAL
        if (OptEnabled(OPT_KIRBY_AERIALS) && AerialAtPlayer(ft, &r)) {

        // FINAL CUTTER to the ledge from under it
        } else if (
            r.vel.Y < 0.f
            && (
                (last_call && (going_under || !r.can_jump))
                || (going_under && g.h < -KB_CUTTER_UNDER && OneIn(KB_CUTTER_CHANCE))
            )
        ) {
            Cutter(ft, true);

        // FINAL CUTTER EARLY onto the stage
        } else if (
            OptEnabled(OPT_KIRBY_CUTTER_EARLY) && r.vel.Y < 0.f && 0.f < g.h && g.h < 40.f
            && g.out < KB_CUTTER_IN && OneIn(KB_CUTTER_EARLY_CHANCE)
        ) {
            Cutter(ft, false);

        // JUMP back up to the planned height
        } else if (
            r.can_jump && !going_under && r.vel.Y < -0.3f && g.h < hold_h
            && (last_call || OneIn(KB_JUMP_CHANCE) || r.to_grab.Y > 15.f)
        ) {
            Press(ft, PAD_BUTTON_Y);
            SetStick(ft, r.dir, 0.f);

        // DOWN UNDER THE LEDGE
        } else if (going_under) {
            SetStick(ft, g.out > KB_CUTTER_FAR ? g.dir : g.out < KB_CUTTER_NEAR ? -g.dir : 0.f, 0.f);

        // WAIT
        } else {
            DriftHome(ft, &r, 0.f);
        }

    } else if (KB_STATE_CUTTER <= state && state <= KB_STATE_CUTTER_DROP) {
        SpacieGeo s = Settled(&g);
        float x = kb_to_ledge ? WaitStick(ft, &s) : g.dir;
        if (state == KB_STATE_CUTTER && x * g.dir < 0.f)
            x = 0.f; // Holding away turns him around while it starts.
        SetStick(ft, x, 0.f);
    } else {
        DriftHome(ft, &r, 0.f);
    }
}

// Ness -----------------------------------------------------------------
//
// PK Thunder: 20 frames, then a thunder leaves his hand going up at 2 a frame, and he
// steers it, up to 6 degrees a frame, so its circle is 38 across. When it comes back
// to him he flies 88 straight away from it, whichever way that is, dropping a little
// on the way. He hardly falls while he steers. So he flies both in his head: which
// ways take him home from where it'll hit him, then which loop hits him that way. He
// always circles it out away from the stage and back under him.

#define NS_GRAB_X 14.f
#define NS_GRAB_Y 15.f
#define NS_JUMP_CHANCE 25
#define NS_JUMP_RISE 40 // His double jump rises with its animation.
#define NS_THUNDER_CHANCE 25
#define NS_LEDGE_CHANCE 2
#define NS_STATE_START 362
#define NS_STATE_STEER 363
#define NS_STATE_LAUNCH 365
#define NS_THUNDER(ft) (*(GOBJ **)&(ft)->fighter_var.ft_var7)
#define NS_THUNDER_LAST(ip) ((Vec3 *)((u8 *)(ip) + 0xDEC)) // where it was a frame ago, which is what hits him

#define NS_THUNDER_SPEED 2.f
#define NS_THUNDER_SPACE 4.f // kept from the stage
#define NS_TURN_COS 0.994522f
#define NS_TURN_SIN 0.104528f
#define NS_MIDDLE 5.f // over his feet, where it hits him if it's this close
#define NS_HIT_X 8.33333f
#define NS_HIT_Y 12.33333f
#define NS_FALL_DELAY(ft) (*(int *)((u8 *)(ft) + 0x234C))
#define NS_FALL_ACCEL(ft) SP_ATTR(ft, 0x50)
#define NS_LAUNCH_SPEED(ft) SP_ATTR(ft, 0x54)
#define NS_LAUNCH_SLOW(ft) SP_ATTR(ft, 0x5C)
#define NS_LAUNCH_FRAMES 70
#define NS_LAUNCH_FALLS 9 // from this frame
#define NS_THUNDER_FRAMES 100
#define NS_WALL_SPACE 1.f
static const EcbShape ns_ecb = { 2.f, 0.4f, 2.2f };

// Both of them, from the ledge: in is toward the stage.
typedef struct ThunderRun {
    float in, h, last_in, last_h;
    Vec2 way;
    float out, y, vx, vy, kbx, kby;
    int delay;
    bool left; // It has to leave him before it can hit him.
} ThunderRun;

static struct {
    Vec2 way;            // to fly, X toward the stage
    int turns, straight; // the loop: this many more frames turning, this many not, then turning again
    int step, rank, found;
    float close;
    bool ledge_first, to_ledge;
} ns_plan;

static void NessFloats(FighterData *ft, ThunderRun *t) {
    if (t->delay > 0)
        --t->delay;
    else
        t->vy = fmax(t->vy - NS_FALL_ACCEL(ft), -ft->attr.terminal_velocity);
    t->vx = SpacieSlow(t->vx, ft->attr.aerial_friction);
    SpacieKnockbackStep(&t->kbx, &t->kby, (*stc_ftcommon)->kb_frameDecay);
    t->out -= t->vx + t->kbx;
    t->y += t->vy + t->kby;
}

// Whether this loop comes back and hits him, and where they are then.
static bool ThunderHits(FighterData *ft, const SpacieGeo *g, ThunderRun *t, int turns, int straight, int frames) {
    for (int i = 0; i < frames; ++i) {
        NessFloats(ft, t);
        if (i < turns || i >= turns + straight)
            t->way = (Vec2) { t->way.X * NS_TURN_COS - t->way.Y * NS_TURN_SIN, t->way.Y * NS_TURN_COS + t->way.X * NS_TURN_SIN };
        t->last_in = t->in;
        t->last_h = t->h;
        t->in += t->way.X * NS_THUNDER_SPEED;
        t->h += t->way.Y * NS_THUNDER_SPEED;
        if (t->h < NS_THUNDER_SPACE && t->in > EdgeWall(g, fmin(t->h, 0.f)) - NS_THUNDER_SPACE)
            return false;
        if (!AboveBlast(g, t->y))
            return false;
        bool close = fabs(-t->out - t->last_in) < NS_HIT_X && fabs(t->y + NS_MIDDLE - t->last_h) < NS_HIT_Y;
        if (!t->left)
            t->left = !close;
        else if (close)
            return true;
    }
    return false;
}

static ThunderRun ThunderNow(FighterData *ft, const SpacieGeo *g, ItemData *ip) {
    Vec3 *last = NS_THUNDER_LAST(ip);
    float speed = 1.f / NS_THUNDER_SPEED;
    return (ThunderRun) {
        .in = (ip->pos.X - g->ledge.X) * g->dir, .h = ip->pos.Y - g->ledge.Y,
        .last_in = (last->X - g->ledge.X) * g->dir, .last_h = last->Y - g->ledge.Y,
        .way = { ip->self_vel.X * g->dir * speed, ip->self_vel.Y * speed },
        .out = g->out, .y = g->h, .vx = g->vx, .vy = g->vy, .kbx = g->kbx, .kby = g->kby,
        .delay = NS_FALL_DELAY(ft), .left = *(int *)&ft->state_var.state_var1 != 1,
    };
}

// PK Thunder 2 from here, along `way`, and the helpless fall after it.
static int FlyLaunch(FighterData *ft, const SpacieGeo *g, float out, float h, Vec2 way, bool to_ledge) {
    SideBSim s = FlyFrom(ft, g, out, h, ns_ecb);
    float speed = NS_LAUNCH_SPEED(ft), fall = 0.f, vx = 0.f, vy = 0.f;
    s.no_grab = way.X < 0.f; // He faces the way he goes.
    for (int i = 0; i < NS_LAUNCH_FRAMES; ++i) {
        if (speed > NS_LAUNCH_SLOW(ft))
            speed -= NS_LAUNCH_SLOW(ft);
        if (i >= NS_LAUNCH_FALLS)
            fall -= NS_FALL_ACCEL(ft);
        vx = speed * way.X;
        int result = FlyStep(&s, vx, speed * way.Y + fall, ns_ecb);
        if (result != SIDEB_NOTHING)
            return result;
        if (s.out <= s.stop + NS_WALL_SPACE)
            return SIDEB_MISS; // The side of the stage bounces him off, or turns him along it.
    }
    vy = fall;
    SpacieGeo falls = *g;
    falls.out = s.out;
    falls.h = s.h;
    falls.vx = vx;
    falls.vy = vy;
    if (!to_ledge && !LandsIn(ft, &falls))
        return SIDEB_MISS;
    float accel = ft->attr.aerial_drift_stick_mult + ft->attr.aerial_drift_base, max = ft->attr.aerial_drift_max;
    while (s.h + s.box_hi > 0.f || vy > 0.f) {
        float in = to_ledge ? WaitIn(ft, s.out, vx) : 1.f;
        if (in == 0.f)
            vx = SpacieSlow(vx, ft->attr.aerial_friction);
        else
            vx = in > 0.f ? fmin(vx + accel, max) : fmax(vx - accel, -max);
        vy = fmax(vy - ft->attr.gravity, -ft->attr.terminal_velocity);
        int result = FlyStep(&s, vx, vy, ns_ecb);
        if (result != SIDEB_NOTHING)
            return result;
    }
    return SIDEB_MISS;
}

// Which way he flies from a hit.
static Vec2 HitWay(const ThunderRun *t) {
    Vec2 away = { -t->out - t->last_in, t->y + NS_MIDDLE - t->last_h };
    Vec2_Normalize(&away);
    return away;
}

static Vec2 Turned(Vec2 way, float cosine, float sine) {
    return (Vec2) { way.X * cosine - way.Y * sine, way.Y * cosine + way.X * sine };
}

// Whether that launch gets there, and still does a few degrees off either way: 2, 1 or 0.
#define NS_OFF_COS 0.99756f // 4 degrees
#define NS_OFF_SIN 0.06976f
static int LaunchWorks(FighterData *ft, const SpacieGeo *g, const ThunderRun *t, Vec2 way, bool to_ledge) {
    for (int i = 0; i < 3; ++i) {
        Vec2 aim = i == 0 ? way : Turned(way, NS_OFF_COS, i == 1 ? NS_OFF_SIN : -NS_OFF_SIN);
        int result = FlyLaunch(ft, g, t->out, t->y, aim, to_ledge);
        if (to_ledge ? result != SIDEB_GRAB : result < SIDEB_LAND_STAGE)
            return i > 0;
    }
    return 2;
}

// Trying loops, with a few each frame while the thunder turns, since they all turn for
// longer than that first. He takes one of the best at random: one that goes where he
// picked, then one to the other place, each only if its row's on.
#define NS_LOOP_TURNS 15
#define NS_LOOP_STEP 3
#define NS_LOOP_LOOKS 12 // frames of them, up to 48 turning
#define NS_LOOP_STRAIGHT 15
#define NS_OVER 20.f // He drops about this much on the way.
enum loop_rank { LOOP_NONE, LOOP_HITS, LOOP_OTHER, LOOP_PICKED, LOOP_OTHER_SURE, LOOP_PICKED_SURE };

static void TryLoops(FighterData *ft, u32 opt_flags, const SpacieGeo *g, const ThunderRun *now) {
    int turns = NS_LOOP_TURNS + ns_plan.step * NS_LOOP_STEP - ns_plan.step;
    for (int straight = 0; straight <= NS_LOOP_STRAIGHT; ++straight) {
        ThunderRun t = *now;
        if (!ThunderHits(ft, g, &t, turns, straight, NS_THUNDER_FRAMES))
            continue;
        Vec2 way = HitWay(&t);
        int rank = way.X > 0.f && way.Y > 0.f ? LOOP_HITS : LOOP_NONE;
        bool to_ledge = ns_plan.ledge_first;
        for (int i = 0; i < 2 && rank < LOOP_PICKED && ns_plan.rank < (i ? LOOP_PICKED_SURE : LOOP_PICKED_SURE + 1); ++i) {
            bool ledge = i ? !ns_plan.ledge_first : ns_plan.ledge_first;
            int works = OptEnabled(ledge ? OPT_NESS_LEDGE : OPT_NESS_STAGE) ? LaunchWorks(ft, g, &t, way, ledge) : 0;
            int got = works == 2 ? (i ? LOOP_OTHER_SURE : LOOP_PICKED_SURE) : works ? (i ? LOOP_OTHER : LOOP_PICKED) : LOOP_NONE;
            if (got > rank) {
                rank = got;
                to_ledge = ledge;
            }
        }
        if (rank == LOOP_NONE || rank < ns_plan.rank)
            continue;
        if (rank > ns_plan.rank)
            ns_plan.found = 0;
        ns_plan.rank = rank;
        // None that works so far: the one that goes closest to over the ledge.
        Vec2 over = { t.out, NS_OVER - t.y };
        Vec2_Normalize(&over);
        float close = way.X * over.X + way.Y * over.Y;
        ++ns_plan.found;
        if (rank == LOOP_HITS ? ns_plan.found == 1 || close > ns_plan.close : OneIn(ns_plan.found)) {
            ns_plan.close = close;
            ns_plan.way = way;
            ns_plan.turns = turns;
            ns_plan.straight = straight;
            ns_plan.to_ledge = to_ledge;
        }
    }
}

// Keep the loop he took on its way, in case something's moved him since.
#define NS_LOOP_CLOSE 0.9994f // 2 degrees
static void FixLoop(FighterData *ft, const SpacieGeo *g, const ThunderRun *now) {
    int turns = ns_plan.turns, straight = ns_plan.straight;
    float best = -2.f;
    for (int i = 0; i < 9; ++i) {
        ThunderRun t = *now;
        int by_turns = turns + (i % 3 == 2 ? -1 : i % 3), by_straight = straight + (i / 3 == 2 ? -1 : i / 3);
        if (by_turns < 0 || by_straight < 0 || !ThunderHits(ft, g, &t, by_turns, by_straight, NS_THUNDER_FRAMES))
            continue;
        Vec2 way = HitWay(&t);
        float same = way.X * ns_plan.way.X + way.Y * ns_plan.way.Y;
        if (same <= best)
            continue;
        best = same;
        ns_plan.turns = by_turns;
        ns_plan.straight = by_straight;
        if (i == 0 && same > NS_LOOP_CLOSE)
            return;
    }
}

static void SteerThunder(FighterData *ft, u32 opt_flags, const SpacieGeo *g) {
    GOBJ *thunder = NS_THUNDER(ft);
    SetStick(ft, 0.f, 0.f);
    if (!thunder)
        return;
    ThunderRun t = ThunderNow(ft, g, thunder->userdata);
    bool turning = true;
    if (ns_plan.step == 0)
        ns_plan.ledge_first = OptEnabled(OPT_NESS_LEDGE) && (!OptEnabled(OPT_NESS_STAGE) || OneIn(NS_LEDGE_CHANCE));
    if (ns_plan.step < NS_LOOP_LOOKS)
        TryLoops(ft, opt_flags, g, &t);
    else if (ns_plan.rank != LOOP_NONE)
        FixLoop(ft, g, &t);
    ++ns_plan.step;
    if (ns_plan.turns > 0)
        --ns_plan.turns;
    else if (ns_plan.step > NS_LOOP_LOOKS && ns_plan.straight > 0) {
        --ns_plan.straight;
        turning = false;
    }
    if (turning) // Square to the way it's going turns it the most.
        SetStick(ft, -t.way.Y * g->dir, t.way.X);
}

static void Think_Ness(GOBJ *cpu, u32 opt_flags) {
    FighterData *ft = cpu->userdata;
    RecoveryInfo r = GetRecoveryInfo(ft, NS_GRAB_X, NS_GRAB_Y);
    SpacieGeo g = SpacieGetGeo(ft);
    int state = ft->state_id;
    bool jump = OptEnabled(OPT_NESS_JUMP) && r.can_jump;
    bool rising = ASID_JUMPAERIALF <= state && state <= ASID_JUMPAERIALB && ft->TM.state_frame < NS_JUMP_RISE;
    if (rising)
        go_wait = go_look = 0;
    bool last_call = !rising && UpBLastCall(ft, opt_flags, &g) && IsAirActionable(cpu);

    if (ft->flags.hitlag) {
        ResetRecoveryPlans();
        DIIn(ft);

    // PK THUNDER
    } else if (state == NS_STATE_START) {
        ns_plan.step = ns_plan.rank = ns_plan.turns = ns_plan.straight = 0;
        SetStick(ft, 0.f, 0.f);
    } else if (state == NS_STATE_STEER) {
        SteerThunder(ft, opt_flags, &g);
    } else if (state == NS_STATE_LAUNCH) {
        SetStick(ft, 0.f, 0.f);

    } else if (IsAirActionable(cpu)) {
        // JUMP
        if (
            jump && r.vel.Y < 0.5f
            && (
                last_call
                || (r.to_grab.Y > 5.f && OneIn(NS_JUMP_CHANCE))
                || (r.out > 60.f && r.to_grab.Y > -20.f && OneIn(NS_JUMP_CHANCE))
            )
        ) {
            JumpHome(ft, &g);

        // PK THUNDER
        } else if (
            !jump && !rising && r.vel.Y < 0.f && (OptEnabled(OPT_NESS_LEDGE) || OptEnabled(OPT_NESS_STAGE))
            && (last_call || (r.to_grab.Y > 0.f && OneIn(NS_THUNDER_CHANCE) && UpBReaches(ft, opt_flags, &g)))
        ) {
            Press(ft, PAD_BUTTON_B);
            SetStick(ft, 0.f, 1.f);

        // WAIT
        } else {
            SteerHome(ft, &g);
        }

    } else if (ASID_FALLSPECIAL <= state && state <= ASID_FALLSPECIALB) {
        SetStick(ft, ns_plan.to_ledge ? WaitStick(ft, &g) : HomeStick(ft, &g), 0.f);
    } else {
        SteerHome(ft, &g);
    }
}

// Bowser ---------------------------------------------------------------
//
// Whirling Fortress rises 31 in 35 frames and falls slowly until frame 50. He keeps
// all the drift he starts it with and only speeds up 0.02 a frame, up to 1.6, so how
// far it goes is mostly that: 39 across from a standstill, back to where he started,
// and 87 at his full drift. So it's flown in his head (FlyFortress).

#define KP_GRAB_X 15.f
#define KP_GRAB_Y 13.f
#define KP_JUMP_CHANCE 25
#define KP_FORTRESS_CHANCE 20
#define KP_FORTRESS_EARLY_CHANCE 20
#define KP_FORTRESS_LEDGE_CHANCE 2 // that he comes back down to the ledge, not the stage
#define KP_BOMB_CHANCE 12
#define KP_STATE_UPB 360
#define KP_STATE_BOMB 362

static bool kp_to_ledge;
static float FortressStick(FighterData *ft, const SpacieGeo *g) {
    if (!kp_to_ledge && LandsIn(ft, g))
        return g->dir;
    return g->dir * FortressIn(ft, g->out, g->h, g->vx);
}

static void Fortress(FighterData *ft, bool to_ledge) {
    Press(ft, PAD_BUTTON_B);
    SetStick(ft, 0.f, 1.f);
    kp_to_ledge = to_ledge;
}

static void Think_Bowser(GOBJ *cpu, u32 opt_flags) {
    FighterData *ft = cpu->userdata;
    RecoveryInfo r = GetRecoveryInfo(ft, KP_GRAB_X, KP_GRAB_Y);
    SpacieGeo g = SpacieGetGeo(ft);
    int state = ft->state_id;
    bool jump = OptEnabled(OPT_BOWSER_JUMP) && r.can_jump;
    bool last_call = UpBLastCall(ft, opt_flags, &g) && IsAirActionable(cpu);

    if (ft->flags.hitlag) {
        ResetRecoveryPlans();
        DIIn(ft);

    // BOWSER BOMB: no steering
    } else if (state == KP_STATE_BOMB) {
        SetStick(ft, 0.f, 0.f);

    } else if (IsAirActionable(cpu)) {
        // BOWSER BOMB TO LEDGE
        if (OptEnabled(OPT_BOWSER_BOMB) && r.vel.Y < 0.f && BombGrabs(ft, &g) && OneIn(KP_BOMB_CHANCE)) {
            Press(ft, PAD_BUTTON_B);
            SetStick(ft, 0.f, -1.f);

        // JUMP
        } else if (
            jump && r.vel.Y < 0.5f
            && (
                last_call
                || (r.to_grab.Y > 5.f && OneIn(KP_JUMP_CHANCE))
                || (r.out > 50.f && r.to_grab.Y > -20.f && OneIn(KP_JUMP_CHANCE))
            )
        ) {
            JumpHome(ft, &g);

        // WHIRLING FORTRESS back down to the ledge, or onto the stage
        } else if (
            !jump && r.vel.Y < 0.f
            && (last_call || (r.to_grab.Y > 0.f && OneIn(KP_FORTRESS_CHANCE) && UpBReaches(ft, opt_flags, &g)))
        ) {
            Fortress(ft, OneIn(KP_FORTRESS_LEDGE_CHANCE));

        // WHIRLING FORTRESS EARLY onto the stage
        } else if (
            OptEnabled(OPT_BOWSER_FORTRESS_EARLY) && r.vel.Y < 0.f && 0.f < g.h && g.h < 40.f
            && OneIn(KP_FORTRESS_EARLY_CHANCE) && FlyFortress(ft, &g, false) >= SIDEB_LAND_STAGE
        ) {
            Fortress(ft, false);

        // WAIT
        } else {
            SteerHome(ft, &g);
        }

    } else if (state == KP_STATE_UPB || (ASID_FALLSPECIAL <= state && state <= ASID_FALLSPECIALB)) {
        SetStick(ft, FortressStick(ft, &g), 0.f);
    } else {
        SteerHome(ft, &g);
    }
}

// Samus ----------------------------------------------------------------

#define SS_GRAB_X 14.f
#define SS_GRAB_Y 8.f
// A bomb stalls her, but if it doesn't launch her she's this much lower after it.
#define SS_BOMB_DROP 38.f
#define SS_JUMP_RISE 25.f
#define SS_JUMP_CHANCE 30
#define SS_BOMB_CHANCE 8
#define SS_SCREW_CHANCE 10
#define SS_SCREW_HIGH_CHANCE 25

#define SS_STATE_BOMB_JUMP 342
#define SS_STATE_SCREW 354
#define SS_STATE_BOMB 356

static void Think_Samus(GOBJ *cpu, u32 opt_flags) {
    FighterData *ft = cpu->userdata;
    RecoveryInfo r = GetRecoveryInfo(ft, SS_GRAB_X, SS_GRAB_Y);
    SpacieGeo g = SpacieGetGeo(ft);
    int state = ft->state_id;
    bool jump = OptEnabled(OPT_SAMUS_JUMP) && r.can_jump;
    // A bomb that goes off on Samus launches her up, still actionable.
    bool actionable = IsAirActionable(cpu) || state == SS_STATE_BOMB_JUMP;
    bool last_call = UpBLastCall(ft, opt_flags, &g) && actionable;
    // Where a bomb that never hits her leaves her, with a jump to make up for it.
    SpacieGeo bombed = g;
    bombed.h += (jump ? SS_JUMP_RISE : 0.f) - SS_BOMB_DROP;
    const Tether *grapple = TetherOf(FTKIND_SAMUS);

    if (ft->flags.hitlag) {
        ResetRecoveryPlans();
        DIIn(ft);

    // LAYING A BOMB: the drift is fast. Travel when far away; when close,
    // stay over the bomb so it launches her.
    } else if (state == SS_STATE_BOMB) {
        SetStick(ft, r.out > 50.f ? r.dir : 0.f, 0.f);

    } else if (actionable) {
        // JUMP
        if (
            jump && r.vel.Y < 0.5f
            && (last_call || (r.to_grab.Y > 5.f && OneIn(SS_JUMP_CHANCE)))
        ) {
            JumpHome(ft, &g);

        // GRAPPLE
        } else if (OptEnabled(OPT_SAMUS_GRAPPLE) && TetherNow(ft, opt_flags, &g, jump)) {
            Press(ft, PAD_TRIGGER_Z);

        // BOMBS to stall and drift in
        } else if (
            OptEnabled(OPT_SAMUS_BOMBS) && r.out > 30.f && !last_call
            && (g.h > SS_BOMB_DROP || UpBReaches(ft, opt_flags, &bombed))
            && r.vel.Y < 0.3f && OneIn(SS_BOMB_CHANCE)
        ) {
            Press(ft, PAD_BUTTON_B);
            SetStick(ft, 0.f, -1.f);

        // SCREW ATTACK to the ledge
        } else if (
            OptEnabled(OPT_SAMUS_SCREW) && !jump && r.vel.Y < 0.f && r.to_grab.Y > 0.f
            && (
                (r.out < 25.f && UpBReaches(ft, opt_flags, &g) && OneIn(SS_SCREW_CHANCE))
                || last_call
            )
        ) {
            Press(ft, PAD_BUTTON_B);
            SetStick(ft, 0.f, 1.f);

        // SCREW ATTACK onto the stage
        } else if (
            OptEnabled(OPT_SAMUS_SCREW_HIGH) && r.to_grab.Y > -20.f && r.to_grab.Y <= 0.f
            && r.out < 20.f && OneIn(SS_SCREW_HIGH_CHANCE)
        ) {
            Press(ft, PAD_BUTTON_B);
            SetStick(ft, 0.f, 1.f);

        // WAIT
        } else {
            SteerHome(ft, &g);
        }

    } else if (!TetherThink(ft, grapple, &g)) {
        // Screw attack and helpless falls. Back turns the screw attack around, and
        // she only grabs a ledge she faces.
        float x = HomeStick(ft, &g);
        SetStick(ft, state == SS_STATE_SCREW && x == -g.dir ? 0.f : x, 0.f);
    }
}



// Pikachu --------------------------------------------------------------
//
// Pichu too: his Agility is the same move with its own numbers, which are read
// from his attributes, like Pikachu's.
//
// Quick Attack is two zips, each straight along the stick: up to 49.5 long,
// then up to 44.5 (Pichu's 35 each). He can't steer between them or for 50
// frames after, so where one ends is known before it starts. Every frame he
// flies each first angle in his head, with a second zip aimed at the ledge from
// where that one ends, and goes with one of those that make it. The rows are ways
// to get there:
// - Over the Ledge: the second zip snaps down to it, from above it.
// - Under the Ledge: the second zip snaps to it from beside or below it.
// - One Zip: no second one. He grabs in the first or falls to the ledge.
// - Two Zips, Then Fall: the second one stops short and he falls to it.
// - To Stage: any that lands.
// The rules (ftPk_SpecialHi): the first leaves on frame 14 and the second on
// frame 27 (Pichu's 30), only if the stick's more than 38 degrees (Pichu's 5) off
// the first's. A zip turns him to face the way it goes, unless it's straight up
// or down, and only a frame that moves down, toward a ledge he faces, with the
// stick not held down, can grab. A wall within 45 degrees of head on ends the zip
// there.
//
// Skull Bash can't grab, but it ends in a normal fall, so it's for crossing
// from far out, with a Quick Attack after it.

#define PK_STATE_BASH_FIRST 348
#define PK_STATE_BASH_LAST 352
#define PK_STATE_GROUND_FIRST 353
#define PK_STATE_GROUND_LAST 355
#define PK_STATE_STARTUP 356
#define PK_STATE_ZIP 357
#define PK_STATE_END 358

#define PK_STARTUP_FRAMES 13 // he leaves on the next one
#define PK_PAUSE_FRAMES 8    // the second zip leaves on the next one
#define PK_FALL_FRAMES 42    // falling, still in the up special, then helpless
#define PK_STICK_DEADZONE 0.28f
#define PK_REFUSE_LEDGE 0.66f // PlCo.dat's 0x480: the stick this far down

// The ECB: in the startup, the zips and the helpless fall from their animations
// (scripts/fighter_ecb_pose.py), and in the ending from its attributes.
#define PK_ZIP_ECB_FRONT(ft) ((ft)->kind == FTKIND_PICHU ? 2.f : 2.5f)
#define PK_ZIP_ECB_BOTTOM(ft) ((ft)->kind == FTKIND_PICHU ? 2.2f : 2.5f)
#define PK_ZIP_ECB_SIDE_Y 4.5f
#define PK_END_ECB_FRONT(ft) SP_ATTR(ft, 0xF0)
#define PK_END_ECB_BOTTOM 0.f
#define PK_GRAB_MARGIN 0.75f // the grab box counts as this much smaller all around

// The first zip's angles: straight down to a little back out, above the stage.
#define PK_SCAN_FROM -90.f
#define PK_SCAN_TO 130.f
#define PK_SCAN_STEP 6.f
#define PK_OVER_HEIGHT 6.f   // a second zip from higher is Over the Ledge, and Under from lower
#define PK_ANGLE_MARGIN 2.f // the second zip is at least this much farther off than it has to be

// Skull Bash, uncharged, from the press to the fall after it.
#define PK_BASH_SMASH 59.f // how far in, with the stick tapped
#define PK_BASH_TILT 45.f  // and held
#define PK_BASH_DROP(ft) ((ft)->kind == FTKIND_PICHU ? 59.f : 57.f)
#define PK_BASH_STARTUP_FRAMES 17
#define PK_BASH_MIN_OUT 70.f

#define PK_GO_CHANCE 14     // a frame, once this attempt's way works
#define PK_JUMP_CHANCE 20
#define PK_BASH_CHANCE 10
#define PK_SECOND_SPARE 2.f // for rounding
#define PK_LAST_FRAMES 4    // go now if it won't work this many frames on

enum pika_way {
    PK_WAY_NONE = -1,
    // in row order, from OPT_PIKACHU_OVER
    PK_WAY_OVER,
    PK_WAY_UNDER,
    PK_WAY_ONE,
    PK_WAY_FALL,
    PK_WAY_STAGE,
    PK_WAY_COUNT,
};
#define PK_WAY(way) (1u << (way))
#define PK_WAYS_ALL (PK_WAY(PK_WAY_COUNT) - 1)
#define PK_WAYS_TO_LEDGE (PK_WAYS_ALL & ~PK_WAY(PK_WAY_STAGE))
#define PK_WAYS_SNAP (PK_WAY(PK_WAY_OVER) | PK_WAY(PK_WAY_UNDER))
#define PK_WAYS_TWO (PK_WAYS_ALL & ~PK_WAY(PK_WAY_ONE))

typedef struct PikaAim { s8 x, y; } PikaAim; // the stick, with x toward the stage

typedef struct PikaPlan {
    int way;
    bool two;            // whether there's a second zip
    PikaAim first, second;
    float to_out, to_h;  // where the second one's aimed
} PikaPlan;

// A Quick Attack in his head: where he is, relative to the ledge, and moving.
typedef struct PikaRun {
    SideBSim s;
    float vx, vy;   // vx is toward the stage
    bool faces;     // whether he faces the stage
    bool hit_wall;  // this frame
    bool scraped;   // whether this zip ran into the stage's side, under the ledge
    float side;     // how high the ECB's front point is
    float clear_h;  // over this, there's nothing to land on or grab
    float kb_slow_x, kb_slow_y; // knockback's decay a frame, until it's gone
    int kb_frames;
} PikaRun;

static int pk_way = PK_WAY_NONE; // this attempt's
static PikaPlan pk_plan;
static float pk_lineup;          // how far outside the ledge he falls
static bool pk_early_jump, pk_bash;
static int pk_hope;              // it works this many frames from now, so don't check until then
static int pk_look;              // how far ahead he's looked without finding one, a step a frame
static int pk_bash_windup;

#define PK_ATTR_INT(ft, offset) (*(int *)((u8 *)(ft)->special_attributes + (offset)))

static void PikaReset(void) {
    pk_way = PK_WAY_NONE;
    pk_plan = (PikaPlan) { .way = PK_WAY_NONE };
    pk_early_jump = pk_bash = false;
    pk_bash_windup = pk_hope = pk_look = 0;
    edge_walls_dir = 0.f;
}

static float PikaAxis(int raw) {
    float axis = raw / (raw > 0 ? 127.f : 128.f); // as the game reads a CPU's
    return fabs(axis) <= PK_STICK_DEADZONE ? 0.f : axis;
}

static PikaAim PikaAimAt(float x, float y, float tilt) {
    float length = sqrtf(x * x + y * y);
    if (length < 0.01f)
        return (PikaAim) { 0, 127 };
    tilt *= 127.f / length;
    return (PikaAim) { (s8)(x * tilt), (s8)(y * tilt) };
}

static void PikaHold(FighterData *ft, const SpacieGeo *g, PikaAim aim) {
    ft->cpu.lstickX = aim.x * (int)g->dir;
    ft->cpu.lstickY = aim.y;
}

static void PikaShape(PikaRun *r, FighterData *ft, bool ending) {
    float front = ending ? PK_END_ECB_FRONT(ft) : PK_ZIP_ECB_FRONT(ft);
    r->s.front = front;
    r->s.reach = front + ft->coll_data.cliffgrab_width - PK_GRAB_MARGIN;
    r->s.bottom = ending ? PK_END_ECB_BOTTOM : PK_ZIP_ECB_BOTTOM(ft);
    r->side = ending ? SP_ATTR(ft, 0xF4) : PK_ZIP_ECB_SIDE_Y;
}

// One frame of it, with the stick this far up.
static int PikaStep(PikaRun *r, float stick_y) {
    SideBSim *s = &r->s;
    // Clear of the ledge and the stage, nothing can happen. Most frames are.
    float out = s->out, h = s->h;
    float room_x = fmax(r->vx + s->kbx, 0.f) + s->reach + 1.f, room_y = fmax(-r->vy - s->kby, 0.f) + 1.f;
    r->hit_wall = false;
    if (out > room_x || h > r->clear_h + room_y) {
        if (r->kb_frames > 0) {
            --r->kb_frames;
            s->kbx -= r->kb_slow_x;
            s->kby -= r->kb_slow_y;
        } else {
            s->kbx = s->kby = 0.f;
        }
        s->out = out - r->vx - s->kbx;
        s->h = h + r->vy + s->kby;
        return SIDEB_NOTHING;
    }
    --r->kb_frames;
    float in = r->vx + s->kbx;
    EdgeStop(s, in, r->vy + s->kby, r->side);
    r->hit_wall = s->out - in < s->stop;
    r->scraped |= r->hit_wall && s->h < 0.f;
    s->no_grab = !r->faces || stick_y <= -PK_REFUSE_LEDGE || fmax(out - in, s->stop) < PK_GRAB_MARGIN;
    return SideBStep(s, r->vx, r->vy);
}

// The rest of a pause: hardly moving, and slowing down.
static int PikaPause(FighterData *ft, PikaRun *r, int frames, float stick_y) {
    int result = SIDEB_NOTHING;
    while (frames-- > 0 && result == SIDEB_NOTHING) {
        r->vx = SpacieSlow(r->vx, ft->attr.aerial_friction);
        r->vy -= r->vy / 9.f;
        result = PikaStep(r, stick_y);
    }
    return result;
}

// A zip and the pause after it. The stick's at `aim` as it leaves, then at `then_y`.
static int PikaZip(FighterData *ft, PikaRun *r, PikaAim aim, bool second, float then_y) {
    float x = PikaAxis(aim.x), y = PikaAxis(aim.y);
    float tilt = sqrtf(x * x + y * y);
    if (tilt <= SP_ATTR(ft, 0x8C)) {
        x = 0.f;
        y = tilt = 1.f;
    }
    float speed = SP_ATTR(ft, 0x90) * fmin(tilt, 0.999f) + SP_ATTR(ft, 0x94);
    if (second)
        speed *= SP_ATTR(ft, 0x98);
    r->vx = speed * x / tilt;
    r->vy = speed * y / tilt;
    if (x != 0.f)
        r->faces = x > 0.f;

    r->scraped = false;
    // A zip ends any knockback he had left.
    r->s.kbx = r->s.kby = 0.f;
    r->kb_frames = 0;

    PikaShape(r, ft, false);
    for (int i = 0; i < PK_ATTR_INT(ft, 0x60); ++i) {
        int result = PikaStep(r, i ? then_y : y);
        if (result != SIDEB_NOTHING)
            return result;
        if (r->hit_wall && r->vx > fabs(r->vy))
            break;
    }
    // The ending's ECB reaches lower, so just over the stage he's on it.
    float feet = r->s.h + r->s.bottom;
    PikaShape(r, ft, true);
    if (r->s.out <= 0.f && feet >= 0.f && r->s.h + r->s.bottom < 0.f)
        return SIDEB_LAND_STAGE;
    r->vx *= SP_ATTR(ft, 0xA4);
    r->vy *= SP_ATTR(ft, 0xA4);
    return PikaPause(ft, r, PK_PAUSE_FRAMES, then_y);
}

// Which way to hold while helpless: to just outside the ledge.
static float PikaSteer(float out, float h) {
    if (out <= 0.f && h >= 0.f)
        return 1.f;
    return out > 8.f ? 1.f : out < 4.f ? -1.f : 0.f;
}

// The fall after a zip's pause, until he lands, grabs or is too low to.
static int PikaFall(FighterData *ft, PikaRun *r) {
    float capped = ft->attr.aerial_drift_max * SP_ATTR(ft, 0x9C);
    float max = ft->attr.aerial_drift_max * SP_ATTR(ft, 0xAC);
    float accel = ft->attr.aerial_drift_stick_mult + ft->attr.aerial_drift_base;
    float gravity = ft->attr.gravity, terminal = ft->attr.terminal_velocity;
    if (r->kb_frames <= 0) {
        // Too far out to ever get there, or in over the stage to stay.
        float frames = fmax(r->s.h + r->s.box_hi, 0.f) / terminal + 2.f * terminal / gravity;
        float drift = capped * frames;
        if (r->s.out - drift > r->s.reach)
            return SIDEB_MISS;
        if (r->s.out + drift < 0.f && r->s.h > 0.f)
            return SIDEB_LAND_STAGE;
    }
    for (int i = 0; i < 200; ++i) {
        if (r->s.h + r->s.box_hi < 0.f && r->vy <= 0.f)
            break;
        // Eight frames at once while there's nothing near.
        if (i <= PK_FALL_FRAMES - 8 && r->kb_frames <= 0 && r->s.h > r->clear_h + 8.f * terminal
            && (r->vy == -terminal || r->vy - 8.f * gravity >= -terminal)) {
            r->vx = fclamp(r->vx, -capped, capped);
            r->s.kbx = r->s.kby = 0.f;
            r->s.out -= 8.f * r->vx;
            if (r->vy == -terminal) {
                r->s.h -= 8.f * terminal;
            } else {
                r->s.h += 8.f * r->vy - 36.f * gravity;
                r->vy -= 8.f * gravity;
            }
            i += 7;
            continue;
        }
        r->vy = fmax(r->vy - gravity, -terminal);
        if (i < PK_FALL_FRAMES) {
            r->vx = fclamp(r->vx, -capped, capped);
        } else {
            if (i == PK_FALL_FRAMES)
                PikaShape(r, ft, false);
            float steer = PikaSteer(r->s.out, r->s.h);
            float slowed = SpacieSlow(r->vx, ft->attr.aerial_friction);
            if (steer == 0.f)
                r->vx = slowed;
            else if (r->vx * steer > max)
                r->vx = slowed;
            else
                r->vx = steer * fmin(r->vx * steer + accel, max);
        }
        int result = PikaStep(r, 0.f);
        if (result != SIDEB_NOTHING)
            return result;
    }
    return SIDEB_MISS;
}

// The second zip from here, and which way that turns out to be. The fall after
// it only gets flown for ways that need it.
static int PikaSecond(FighterData *ft, const PikaRun *from, PikaAim aim, u32 ways) {
    // A first zip this close to the side can slip in under a stage's lip instead,
    // and then the second one hits the bottom of it.
    if (from->s.out < 6.f && from->s.h < 0.f && from->s.h > -20.f)
        return PK_WAY_NONE;
    PikaRun r = *from;
    bool over = r.s.h > PK_OVER_HEIGHT;
    int result = PikaZip(ft, &r, aim, true, 0.f);
    if (result == SIDEB_GRAB)
        return over ? PK_WAY_OVER : PK_WAY_UNDER;
    if (result == SIDEB_NOTHING && (ways & ~PK_WAYS_SNAP)) {
        result = PikaFall(ft, &r);
        if (result == SIDEB_GRAB)
            return PK_WAY_FALL;
    }
    return result == SIDEB_LAND_STAGE || result == SIDEB_LAND_PLAT ? PK_WAY_STAGE : PK_WAY_NONE;
}

static float PikaTilt(void) { return OneIn(3) ? SpacieRand(0.6f, 1.f) : 1.f; }

// Aim a second zip from here for one of `ways`.
static void PikaAimSecond(FighterData *ft, const PikaRun *r, u32 ways, PikaPlan *p) {
    u32 way;
    do way = PK_WAY(HSD_Randi(PK_WAY_COUNT)); while (!(ways & way));
    float out = r->s.out, h = r->s.h, tilt = PikaTilt();
    if (way & PK_WAYS_SNAP) {
        // Anywhere in the grab box.
        p->to_out = SpacieRand(2.f, 10.f);
        p->to_h = SpacieRand(0.25f - r->s.box_hi, -1.25f - r->s.box_lo);
    } else if (way == PK_WAY(PK_WAY_STAGE)) {
        p->to_out = SpacieRand(-30.f, -5.f);
        p->to_h = SpacieRand(0.f, 15.f);
    } else {
        // So the zip and the drift after it end up over the grab box, higher or lower.
        // He keeps some of its speed (0xA4), Pichu a lot more.
        float frames = PK_ATTR_INT(ft, 0x60) + 6.f * SP_ATTR(ft, 0xA4);
        float speed = (SP_ATTR(ft, 0x90) * tilt + SP_ATTR(ft, 0x94)) * SP_ATTR(ft, 0x98);
        float reach = speed * SpacieRand(frames + 0.9f, frames + 3.4f);
        float in = fclamp((out - 6.f) / reach, -1.f, 1.f);
        float up = sqrtf(1.f - in * in);
        p->to_out = out - in * reach;
        p->to_h = h + (OneIn(3) ? -up : up) * reach;
    }
    p->second = PikaAimAt(out - p->to_out, p->to_h - h, tilt);
}

// Whether the game takes `p`'s second zip: far enough off the first, and tilted enough.
static bool PikaTakesSecond(FighterData *ft, const PikaPlan *p) {
    float ax = PikaAxis(p->first.x), ay = PikaAxis(p->first.y);
    float bx = PikaAxis(p->second.x), by = PikaAxis(p->second.y);
    float a = sqrtf(ax * ax + ay * ay), b = sqrtf(bx * bx + by * by);
    float apart = (PK_ATTR_INT(ft, 0xA8) + PK_ANGLE_MARGIN) * (M_PI / 180.f);
    return b > SP_ATTR(ft, 0x8C) && ax * bx + ay * by < cos(apart) * a * b;
}

static void PikaKnockback(PikaRun *r, float kbx, float kby) {
    float kb = sqrtf(kbx * kbx + kby * kby), decay = r->s.decay;
    r->s.kbx = kbx;
    r->s.kby = kby;
    r->kb_frames = 0;
    if (kb > decay) {
        r->kb_slow_x = decay * kbx / kb;
        r->kb_slow_y = decay * kby / kb;
        r->kb_frames = kb / decay;
    }
}

// The startup from here. False if something ends it.
static bool PikaStart(FighterData *ft, const SpacieGeo *g, float out, float h, float kbx, float kby, PikaRun *r) {
    CollData *coll = &ft->coll_data;
    *r = (PikaRun) {
        .s = {
            .g = g, .out = out, .h = h,
            .box_lo = coll->cliffgrab_y_offset - coll->cliffgrab_height * 0.5f + PK_GRAB_MARGIN,
            .box_hi = coll->cliffgrab_y_offset + coll->cliffgrab_height * 0.5f - PK_GRAB_MARGIN,
            .decay = (*stc_ftcommon)->kb_frameDecay,
        },
        .faces = ft->facing_direction * g->dir > 0.f,
        .clear_h = g->has_plat ? fmax(g->plat_h, 0.f) : 0.f,
    };
    PikaKnockback(r, kbx, kby);
    PikaShape(r, ft, false);
    for (int i = 0; i < PK_STARTUP_FRAMES; ++i) {
        if (i >= PK_ATTR_INT(ft, 0x5C))
            r->vy -= SP_ATTR(ft, 0x64);
        if (PikaStep(r, 0.f) != SIDEB_NOTHING)
            return false;
    }
    return true;
}

// Whether a second zip could get from here to where he grabs, coasting after it
// and all.
static bool PikaSecondReaches(FighterData *ft, const PikaRun *r) {
    float speed = (SP_ATTR(ft, 0x90) + SP_ATTR(ft, 0x94)) * SP_ATTR(ft, 0x98);
    float most = speed * (PK_ATTR_INT(ft, 0x60) + PK_PAUSE_FRAMES * SP_ATTR(ft, 0xA4)) + PK_SECOND_SPARE;
    float x = fmax(r->s.out - r->s.reach, 0.f);
    float y = fmax(fmax(r->s.h + r->s.box_lo, -r->s.h - r->s.box_hi), 0.f);
    return x * x + y * y < most * most;
}

// Every first angle from the end of the startup, for the ones that turn out to be
// one of `ways`. Picks one at random, or stops at the first with `any`.
static bool PikaScan(FighterData *ft, const PikaRun *start, u32 ways, bool any, PikaPlan *plan) {
    int found = 0;
    PikaAim last = { 0, 0 };
    for (float angle = PK_SCAN_FROM + SpacieRand(0.f, PK_SCAN_STEP); angle < PK_SCAN_TO; angle += PK_SCAN_STEP) {
        float rad = angle * (M_PI / 180.f);
        PikaPlan p = { .first = PikaAimAt(cos(rad), sin(rad), PikaTilt()) };
        // Near an axis the deadzone makes them all the same angle.
        float x = PikaAxis(p.first.x), y = PikaAxis(p.first.y);
        if ((x == 0.f && PikaAxis(last.x) == 0.f && last.y) || (y == 0.f && PikaAxis(last.y) == 0.f && last.x))
            continue;
        last = p.first;

        PikaRun r = *start;
        int result = PikaZip(ft, &r, p.first, false, 0.f);
        // Under a lip that slopes in, he slides along it and under the stage.
        if (r.scraped && result == SIDEB_NOTHING)
            continue;
        // One zip
        PikaRun fall = r;
        int one = result != SIDEB_NOTHING || !(ways & ~PK_WAYS_SNAP) ? result : PikaFall(ft, &fall);
        p.way = one == SIDEB_GRAB ? PK_WAY_ONE
            : one == SIDEB_LAND_STAGE || one == SIDEB_LAND_PLAT ? PK_WAY_STAGE : PK_WAY_NONE;
        if (p.way != PK_WAY_NONE && (ways & PK_WAY(p.way)) && HSD_Randi(++found) == 0)
            *plan = p;
        // And two
        u32 two = ways & PK_WAYS_TWO & ~PK_WAY(r.s.h > PK_OVER_HEIGHT ? PK_WAY_UNDER : PK_WAY_OVER);
        if (!PikaSecondReaches(ft, &r))
            two &= ~PK_WAYS_SNAP;
        if (result == SIDEB_NOTHING && two) {
            p.two = true;
            for (int i = 0; i < 2; ++i) {
                PikaAimSecond(ft, &r, two, &p);
                if (!PikaTakesSecond(ft, &p))
                    continue;
                p.way = PikaSecond(ft, &r, p.second, two);
                if (p.way != PK_WAY_NONE && (ways & PK_WAY(p.way)) && HSD_Randi(++found) == 0)
                    *plan = p;
            }
        }
        if (any && found)
            break;
    }
    return found > 0;
}

static bool PikaScanFrom(FighterData *ft, const SpacieGeo *g, float out, float h, float kbx, float kby, u32 ways) {
    PikaRun start;
    PikaPlan plan;
    return PikaStart(ft, g, out, h, kbx, kby, &start) && PikaScan(ft, &start, ways, true, &plan);
}

static float PikaDriftX(const SpacieGeo *g) {
    float lineup = pk_way == PK_WAY_STAGE && g->h > 0.f ? -20.f : pk_lineup;
    return g->out > lineup + 3.f ? 1.f : g->out < lineup - 3.f ? -1.f : 0.f;
}

// Whether any of `ways` works after falling this many more frames.
static bool PikaWorksLater(FighterData *ft, const SpacieGeo *g, u32 ways, int frames) {
    float out = g->out, h = g->h, vx = g->vx, vy = g->vy, kbx = g->kbx, kby = g->kby;
    float accel = ft->attr.aerial_drift_stick_mult + ft->attr.aerial_drift_base;
    float steer = PikaDriftX(g), decay = (*stc_ftcommon)->kb_frameDecay;
    while (frames-- > 0) {
        vy = fmax(vy - ft->attr.gravity, -ft->attr.terminal_velocity);
        if (steer != 0.f)
            vx = steer * fmin(vx * steer + accel, ft->attr.aerial_drift_max);
        SpacieKnockbackStep(&kbx, &kby, decay);
        out -= vx + kbx;
        h += vy + kby;
    }
    return AboveBlast(g, h) && PikaScanFrom(ft, g, out, h, kbx, kby, ways);
}

// Whether a Quick Attack makes it from where a Skull Bash would end.
static bool PikaBashWorks(FighterData *ft, const SpacieGeo *g, u32 ways, float in) {
    float vx = g->vx / SP_ATTR(ft, 0x30);
    for (int i = 0; i < PK_BASH_STARTUP_FRAMES; ++i) {
        vx = SpacieSlow(vx, SP_ATTR(ft, 0x34));
        in += vx;
    }
    float kb = sqrtf(g->kbx * g->kbx + g->kby * g->kby);
    in += g->kbx * kb / (2.f * (*stc_ftcommon)->kb_frameDecay);
    float out = g->out - in, h = g->h + SpacieCarryUp(g) - PK_BASH_DROP(ft);
    return out > 10.f && AboveBlast(g, h) && PikaScanFrom(ft, g, out, h, 0.f, 0.f, ways);
}

static void PikaGo(FighterData *ft, const PikaPlan *plan) {
    pk_plan = *plan;
    Press(ft, PAD_BUTTON_B);
    SetStick(ft, 0.f, 1.f);
}

// The two zips' first aim when nothing makes it: at the ledge.
static void PikaGoAnyway(FighterData *ft, const SpacieGeo *g) {
    PikaPlan p = { .way = PK_WAY_FALL, .two = true, .to_out = 5.f, .to_h = 20.f };
    p.first = PikaAimAt(g->out - 25.f, 20.f - g->h, 1.f);
    p.second = PikaAimAt(g->out - 5.f, 20.f - g->h, 1.f);
    PikaGo(ft, &p);
}

static void PikaThink(FighterData *ft, u32 opt_flags, const SpacieGeo *g) {
    u32 on = (opt_flags >> OPT_PIKACHU_OVER) & PK_WAYS_ALL;
    if (!on)
        on = PK_WAYS_TO_LEDGE; // nothing checked
    if (pk_way == PK_WAY_NONE || !(on & PK_WAY(pk_way))) {
        do pk_way = HSD_Randi(PK_WAY_COUNT); while (!(on & PK_WAY(pk_way)));
        pk_lineup = SpacieRand(12.f, 45.f);
        pk_early_jump = OneIn(2);
        pk_bash = OneIn(2);
    }
    bool jump = OptEnabled(OPT_PIKACHU_JUMP) && ft->jump.jumps_used < ft->attr.max_jumps;
    bool bash = OptEnabled(OPT_PIKACHU_BASH);
    float drift = PikaDriftX(g) * g->dir;

    // SKULL BASH, once the stick has been let go of long enough to tap it
    if (pk_bash_windup > 0) {
        if (--pk_bash_windup > 0) {
            SetStick(ft, 0.f, 0.f);
        } else {
            Press(ft, PAD_BUTTON_B);
            SetStick(ft, g->dir, 0.f);
        }
        return;
    }
    if (
        bash && pk_bash && g->out > PK_BASH_MIN_OUT && OneIn(PK_BASH_CHANCE)
        && PikaBashWorks(ft, g, on, PK_BASH_SMASH)
    ) {
        pk_bash = false;
        pk_bash_windup = 3;
        SetStick(ft, 0.f, 0.f);
        return;
    }

    // DOUBLE JUMP sooner than he has to
    if (jump && pk_early_jump && g->vy < 0.f && g->h < 20.f && OneIn(PK_JUMP_CHANCE)) {
        Press(ft, PAD_BUTTON_Y);
        SetStick(ft, drift, 0.f);
        return;
    }

    PikaRun start;
    PikaPlan plan;
    bool can_start = PikaStart(ft, g, g->out, g->h, g->kbx, g->kby, &start);
    // This attempt's way, at some point while it works
    if (can_start && PikaScan(ft, &start, PK_WAY(pk_way), false, &plan)) {
        if (OneIn(PK_GO_CHANCE) || !PikaWorksLater(ft, g, PK_WAY(pk_way), PK_LAST_FRAMES)) {
            PikaGo(ft, &plan);
            return;
        }
    } else if (g->vy <= 0.f) {
        bool works = false, none = false;
        if (pk_hope > 0)
            --pk_hope;
        if (pk_hope > 0) {
            // it'll work soon
        } else if (pk_look == 0) {
            if (PikaWorksLater(ft, g, on, PK_LAST_FRAMES))
                pk_hope = PK_LAST_FRAMES - 1;
            else if (can_start && PikaScan(ft, &start, on, false, &plan))
                works = true;
            else
                pk_look = 1;
        } else if (pk_look <= 2) {
            // 10 and 20 frames on, then 30 and 40
            for (int frames = pk_look * 20 - 10; !pk_hope && frames <= pk_look * 20; frames += 10) {
                if (PikaWorksLater(ft, g, on, frames))
                    pk_hope = frames - PK_LAST_FRAMES;
            }
            pk_look = pk_hope ? 0 : pk_look + 1;
        } else {
            none = true;
            pk_look = 0;
        }
        if (works || none) {
            // Another way's last frames, or none's left: anything that helps.
            if (jump) {
                Press(ft, PAD_BUTTON_Y);
                SetStick(ft, drift, 0.f);
                return;
            }
            if (works || (can_start && PikaScan(ft, &start, PK_WAYS_ALL, false, &plan))) {
                PikaGo(ft, &plan);
                return;
            }
            if (bash && PikaBashWorks(ft, g, PK_WAYS_ALL, PK_BASH_SMASH)) {
                pk_bash_windup = 3;
                SetStick(ft, 0.f, 0.f);
                return;
            }
            if (g->h < 0.f) {
                PikaGoAnyway(ft, g);
                return;
            }
        }
    }
    SetStick(ft, drift, 0.f);
}

// Between the zips: aim the second one again from where he really is, and use it
// if it turns out he needs it.
static void PikaPauseThink(FighterData *ft, const SpacieGeo *g) {
    PikaRun r;
    PikaStart(ft, g, g->out, g->h, g->kbx, g->kby, &r);
    r.s.out = g->out;
    r.s.h = g->h;
    PikaKnockback(&r, g->kbx, g->kby);
    r.vx = g->vx;
    r.vy = g->vy;
    PikaShape(&r, ft, true);
    if (PikaPause(ft, &r, PK_PAUSE_FRAMES + 1 - ft->TM.state_frame, 0.f) != SIDEB_NOTHING)
        return;

    if (pk_plan.two) {
        PikaPlan p = pk_plan;
        p.second = PikaAimAt(r.s.out - p.to_out, p.to_h - r.s.h, 1.f);
        if (PikaTakesSecond(ft, &p) && PikaSecond(ft, &r, p.second, PK_WAYS_ALL) == p.way)
            pk_plan = p;
        if (PikaTakesSecond(ft, &pk_plan) && PikaSecond(ft, &r, pk_plan.second, PK_WAYS_ALL) == pk_plan.way)
            return;
    } else {
        PikaRun fall = r;
        int result = PikaFall(ft, &fall);
        if (result == SIDEB_GRAB || (result != SIDEB_MISS && pk_plan.way == PK_WAY_STAGE))
            return;
    }
    // It won't make it like this. Try others, for the same way first.
    for (int i = 0; i < 6; ++i) {
        PikaPlan p = pk_plan;
        p.two = true;
        u32 ways = i < 3 && pk_plan.two ? PK_WAY(pk_plan.way) : PK_WAYS_TWO;
        PikaAimSecond(ft, &r, ways, &p);
        if (!PikaTakesSecond(ft, &p))
            continue;
        p.way = PikaSecond(ft, &r, p.second, PK_WAYS_ALL);
        if (p.way != PK_WAY_NONE) {
            pk_plan = p;
            return;
        }
    }
}

static void Think_Pikachu(GOBJ *cpu, u32 opt_flags) {
    FighterData *ft = cpu->userdata;
    int state = ft->state_id;
    SpacieGeo g = SpacieGetGeo(ft);
    // ftPk_SpecialHi's: whether the second zip's gone, and whether the frame
    // that reads the stick for it has passed.
    bool second = ft->state_var.state_var3 != 0;
    bool passed = ft->ftcmd_var.flag0 != 0;

    // Hit, that is: a zip that hits someone goes on after its own hitlag.
    if (ft->flags.hitlag && !(PK_STATE_BASH_FIRST <= state && state <= PK_STATE_END)) {
        ResetRecoveryPlans();
        DIIn(ft);

    } else if (state == PK_STATE_STARTUP) {
        PikaHold(ft, &g, pk_plan.first);

    // The second zip's aim, held through the first one and the pause. Nothing
    // held means no second one.
    } else if ((state == PK_STATE_ZIP || (state == PK_STATE_END && !passed)) && !second) {
        if (state == PK_STATE_END)
            PikaPauseThink(ft, &g);
        PikaHold(ft, &g, pk_plan.two ? pk_plan.second : (PikaAim) { 0, 0 });

    // After it, let go of down so he can grab.
    } else if (state == PK_STATE_ZIP || state == PK_STATE_END) {
        SetStick(ft, g.dir, 0.f);

    } else if (PK_STATE_BASH_FIRST <= state && state <= PK_STATE_BASH_LAST) {
        SetStick(ft, g.dir, 0.f);

    } else if (PK_STATE_GROUND_FIRST <= state && state <= PK_STATE_GROUND_LAST) {
        // landed in a zip: leave the stick alone

    } else if (IsAirActionable(cpu)) {
        PikaThink(ft, opt_flags, &g);

    } else {
        SetStick(ft, PikaSteer(g.out, g.h) * g.dir, 0.f);
    }
}
