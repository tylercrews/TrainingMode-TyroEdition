#ifndef TM_OSD_CONTEXT_H
#define TM_OSD_CONTEXT_H
#include <stdint.h>
/* Runtime side table: no fighter-layout, recording-format or save changes. */
typedef struct TMOSDContext {
    uint32_t frame, seen;
    int state, attack, airborne, shine, shield, victim;
    unsigned state_hl, previous_hl, air_hl, shine_hl, shield_hl, victim_hl, recovery_hl;
    int cancelled;
} TMOSDContext;
void TMOSDContext_Step(TMOSDContext *ctx, uint32_t frame, int state, int attack,
    int airborne, int shine, int shield, int victim, int hitlag, int dead);
unsigned TMOSDContext_Hitlag(const TMOSDContext *ctx, unsigned category);
/* Return the native opportunity count and anchor/source indexes; 0 = no result. */
int TMOSD_WaitFrames(const uint16_t *states, const uint16_t *frames, unsigned count,
    unsigned normal_lag, int *anchor, int *source);
enum { TM_SHINE_PENDING, TM_SHINE_JUMP, TM_SHINE_DOUBLE_TURN, TM_SHINE_FAIL };
typedef struct TMShineEpisode {
    uint32_t frame, seen;
    int state;
    unsigned hitlag, opportunity, first_turn, turns, done;
    uint32_t prepared_frame;
    int prepared, prepared_state, waiting_turn;
    unsigned jump_opportunity; // Airborne loops with no remaining jump do not advance it.
    unsigned elapsed, released; // Fifteen unfrozen opportunities; delayed failure also survives B release.
} TMShineEpisode;
void TMShine_Tick(TMShineEpisode *shine, uint32_t frame, int state, int hitlag, int dead);
void TMShine_Before(TMShineEpisode *shine, uint32_t frame, int state, int frozen, int jump_available);
int TMShine_After(TMShineEpisode *shine, uint32_t frame, int state, int frozen);
/* Act OoAttack: one grounded attack, throw, ledge attack or missed grab, then its
 * actionable recovery. States are already normalized by ActionCues_CommonState. */
#define TM_ATTACK_WINDOW 13
typedef struct TMAttackEpisode {
    int state, active;
    unsigned instance, hitlag, opportunity;
    uint32_t prepared_frame;
    int prepared, prepared_state;
    unsigned prepared_instance;
} TMAttackEpisode;
int TMAttack_Tracked(int state);
/* Catch or CatchDash: a grab whose IASA is empty, so it acts only from the Wait
 * its animation ends in. One that catches moves on to CatchPull and reports nothing. */
int TMAttack_Grab(int state);
/* Wait, crouch and Act OoWait's buffered walk/turn/squat: not yet an action. */
int TMAttack_Idle(int state);
void TMAttack_Tick(TMAttackEpisode *attack, int state, unsigned instance, int hitlag, int dead);
void TMAttack_Before(TMAttackEpisode *attack, uint32_t frame, int state, unsigned instance,
    int actionable, int frozen);
/* Return the 1-based actionable frame of the action just taken; 0 = none. */
unsigned TMAttack_After(TMAttackEpisode *attack, uint32_t frame, int state, unsigned instance, int frozen);
/* Act OoShield: unfrozen IASA calls from the first one after shieldstun, or from
 * the jump if the shield wasn't hit, through shield, its release, jumpsquat and the
 * jump, to the attack taken out of it. */
enum { TM_OOS_PENDING, TM_OOS_ACTION, TM_OOS_NONE };
/* TMShieldEpisode.active: 0, or where frame 1 is. FROM_JUMP: every update in
 * shield is frame 1, so the update whose IASA jumps (or attacks) is 1f and holding
 * shield, however long, isn't counted. */
enum { TM_OOS_AFTER_STUN = 1, TM_OOS_FROM_JUMP };
typedef struct TMShieldEpisode {
    int active;
    unsigned opportunity;
    uint32_t counted; /* Frame + 1 of the last counted update. */
    int prepared, prepared_state;
    unsigned jump;  /* The opportunity whose IASA entered KneeBend; 0 = no jump yet. */
    unsigned squat; /* Jumpsquat: updates from that one to the first airborne one. */
} TMShieldEpisode;
/* Shield (GuardOn, Guard, GuardOff, GuardReflect, not shieldstun), KneeBend, the
 * first jump and a fall: not yet the action. */
int TMShield_Route(int state);
void TMShield_Start(TMShieldEpisode *shield, int mode);
/* TM_OOS_NONE: left the route outside an IASA call (hit, shield release ended in Wait).
 * A new shieldstun ends the attempt quietly, since its end starts the next one. */
int TMShield_Before(TMShieldEpisode *shield, uint32_t frame, int state, int frozen);
/* action: the new state is an attack this OSD names. TM_OOS_ACTION: its frame is
 * shield->opportunity, taken in prepared_state's IASA. TM_OOS_NONE: some other
 * action, or TM_NO_ACTION_FRAMES updates still in shield after a hit, shows "--".
 * Once you jump there's no limit: an aerial late in the fall still counts. */
int TMShield_After(TMShieldEpisode *shield, uint32_t frame, int state, int action, int frozen);
/* Act Oo OSDs other than Jump Out Of Shine, which reports FAIL: an attempt with
 * no result after this many unfrozen updates shows a blank "--" result, so a
 * stable layout never keeps showing an older attempt's frame. */
#define TM_NO_ACTION_FRAMES 20
typedef struct TMNoAction {
    int pending, elapsed;
    const char *label; /* Source row (Act OoWait/OoAttack); 0 = two-row result. */
} TMNoAction;
/* delay: updates before the first actionable one, e.g. normal landing lag. */
void TMNoAction_Start(TMNoAction *wait, int delay, const char *label);
void TMNoAction_Result(TMNoAction *wait);
/* Advance one update; return 1 once, when the attempt runs out. */
int TMNoAction_Tick(TMNoAction *wait, int frozen, int dead);
#endif
