#ifndef TM_SETTINGS_EXTENSION_H
#define TM_SETTINGS_EXTENSION_H
#include "settings.h"

/* Event scores keep slots 0..27, though since T11 only the seven events that
 * save a high score own one (Events_ScoreIndex; notes/SCORE-STORAGE-AUDIT.md).
 * Slots 28..50 are the TYEX record: 28..49 since version 1, and slot 50,
 * Ledgechase's until T11 (it never saved a score there), since version 26. */
#define TM_EVENT_SCORE_OFFSET 0x1A70
#define TM_EVENT_LEGACY_SCORE_SLOTS 28
#define TM_EVENT_UNDERFIRE_SCORE_SLOT 4
#define TM_EVENT_NATIVE_SCORE_SLOTS 51
#define TM_EXTENSION_OFFSET 0x1AE0
#define TM_EXTENSION_REGION_END (TM_EVENT_SCORE_OFFSET + TM_EVENT_NATIVE_SCORE_SLOTS * 4)
#define TM_EXTENSION_SIZE 92
#define TM_EXTENSION_REGION_SIZE (TM_EXTENSION_REGION_END - TM_EXTENSION_OFFSET)
#define TM_EXTENSION_VERSION 26
#define TM_EXTENSION_COSTUMES 6 /* Most costumes any character has (Falcon, Kirby, Yoshi). */
#define TM_EXTENSION_LEGACY_SIZE 12
typedef char TMExtension_FitsSpareScores[(TM_EXTENSION_SIZE <= TM_EXTENSION_REGION_SIZE) ? 1 : -1];
enum { TM_EXTENSION_ABSENT, TM_EXTENSION_READY, TM_EXTENSION_REPAIRED, TM_EXTENSION_UNSUPPORTED,
       TM_EXTENSION_MIGRATED };
void TMExtension_Init(uint8_t *record);
int TMExtension_Prepare(uint8_t *record);
uint32_t TMExtension_Read(const uint8_t *record, unsigned field, unsigned index);
int TMExtension_Write(uint8_t *record, unsigned field, unsigned index, uint32_t value);
#endif
