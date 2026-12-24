#ifndef TM_POWERSHIELD_OSD_H
#define TM_POWERSHIELD_OSD_H
enum { TM_LASER_HIT, TM_LASER_SHIELD, TM_LASER_POWERSHIELD };
enum { TM_PS_SUCCESS, TM_PS_REFLECT_ACTIVE, TM_PS_REFLECT_ENDED, TM_PS_NO_HARD_PRESS, TM_PS_NO_SHIELD };
/* Native types are declared by events.h/MEX before including this header. */
/* The event's contact callback: fighter, kind, shield frame, reason, and for
 * an accepted reflection the hit's damage (0 for the other kinds). */
void Powershield_SetObserver(void (*contact)(FighterData *, int, int, int, int),
    void (*timing)(FighterData *, int, int), void (*clear)(void));
void Powershield_Contact(ItemData *item, FighterData *fighter, int kind, int damage);
void Powershield_Clear(void);
void Powershield_SceneChange(void);
void EventTiming_Observe(FighterData *fighter, int phase, int next, int damage);
int Powershield_CommonState(FighterData *fighter, int state);
/* Every projectile Powershield Training's CPUs shoot (T14), and nothing else. */
static inline int Powershield_IsShot(int kind) {
    switch (kind) {
    case ITEM_BOBOMB: case ITEM_BEAMSWORD: case ITEM_MARIOFIRE: case ITEM_DRMARIOPILL: case ITEM_FOXLASER:
    case ITEM_FALCOLASER: case ITEM_LINKBOMB: case ITEM_CLINKBOMB: case ITEM_LINKBOOMERANG:
    case ITEM_CLINKBOOMERANG: case ITEM_LINKARROW: case ITEM_CLINKARROW: case ITEM_NESSPKFIRE:
    case ITEM_SHEIKNEEDLETHROWN: case ITEM_YOSHIEGGTHROWN:
    case ITEM_89: case ITEM_90: case ITEM_91: case ITEM_92: /* Pikachu's and Pichu's jolts, on the ground and in the air. */
    case ITEM_SAMUSCHARGESHOT: case ITEM_SAMUSMISSILE: case ITEM_PEACHTURNIP: case ITEM_LUIGIFIRE:
    case ITEM_ICECLIMBERICE: case ITEM_MEWTWOSHADOWBALL: case ITEM_GAWSAUSAGE:
        return 1;
    }
    return 0;
}
#endif
