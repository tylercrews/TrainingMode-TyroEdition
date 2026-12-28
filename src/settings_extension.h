#ifndef TM_SETTINGS_EXTENSION_H
#define TM_SETTINGS_EXTENSION_H
#include "settings.h"

/* Event scores keep slots 0..27, though since T11 only the seven events that
 * save a high score own one (Events_ScoreIndex; notes/SCORE-STORAGE-AUDIT.md).
 * Slots 28..50 are the TYEX record: 28..49 since version 1, and slot 50,
 * Ledgechase's until T11 (it never saved a score there), since version 26.
 * Slots 20..27, right below the record, are the event name colors since
 * version 27 (T11), which no event's score ever used either, slot 19,
 * right below those, is a word of global flags since version 28 (T11), slot
 * 18, below that, a second global word since version 29 (T11), slot 17,
 * below that, a third since version 30 (T14), and slot 16, below that, a fourth
 * since version 31 (T14). Slots 7..9, on their own among the scores, are
 * Ledgechase's rows since version 32 (T14), slot 14 Powershield Training's shot
 * rows since version 33 (T14), slot 12 a fifth global word since version 34
 * (T14), and slot 11, right below it, a sixth since version 35 (T14). */
#define TM_EVENT_SCORE_OFFSET 0x1A70
#define TM_EVENT_LEGACY_SCORE_SLOTS 28
#define TM_EVENT_UNDERFIRE_SCORE_SLOT 4
#define TM_EVENT_NATIVE_SCORE_SLOTS 51
#define TM_EXTENSION_OFFSET 0x1AE0
#define TM_EXTENSION_REGION_END (TM_EVENT_SCORE_OFFSET + TM_EVENT_NATIVE_SCORE_SLOTS * 4)
#define TM_EXTENSION_SIZE 92
#define TM_EXTENSION_REGION_SIZE (TM_EXTENSION_REGION_END - TM_EXTENSION_OFFSET)
#define TM_EXTENSION_VERSION 35
/* The event name colors (TM_SETTING_EVENT_COLOR_SLOT): one nibble per color
 * slot, low nibble first, in the 32 bytes just before the record. A record of
 * version 27 or later owns them, and every migration to 27 and every new record
 * zeroes them, so they read as Default. The codec reaches them through the
 * record's address, so the 32 bytes before any record it's given must be
 * these: the card's, or the private fallback's (settings_game.c). Reset
 * Records keeps them with the record. Since T13 the nibbles of slots 51..63
 * are the favorites' bits (TM_EVENT_FAVORITE_FIRST_BIT), one per slot, and
 * the last one says Favorites is the page shown. */
#define TM_EVENT_COLOR_FIRST_SLOT 20
#define TM_EVENT_COLOR_SIZE 32
#define TM_EVENT_COLOR_OFFSET (TM_EVENT_SCORE_OFFSET + TM_EVENT_COLOR_FIRST_SLOT * 4)
typedef char TMExtension_ColorsBelowRecord[(TM_EVENT_COLOR_OFFSET + TM_EVENT_COLOR_SIZE == TM_EXTENSION_OFFSET &&
    TM_EVENT_COLOR_FIRST_SLOT + TM_EVENT_COLOR_SIZE / 4 == TM_EVENT_LEGACY_SCORE_SLOTS && TM_EVENT_COLOR_COUNT == 16) ? 1 : -1];
/* Each slot's color, then its favorite's bit, then the shown bit, in the 256. */
typedef char TMExtension_FavoritesAboveColors[(TM_EVENT_FAVORITE_FIRST_BIT == TM_EVENT_COLOR_SLOTS * 4 &&
    TM_EVENT_FAVORITE_FIRST_BIT + TM_EVENT_FAVORITES_SHOWN + 1 == TM_EVENT_COLOR_SIZE * 8) ? 1 : -1];
/* The global flags word (T11): score slot 19, the 4 bytes just before the
 * event name colors, which no event's score ever used. A record of version 28
 * or later owns it, and every migration to 28 and every new record zeroes it,
 * so each flag reads Off. The codec reaches it through the record's address
 * too, so the 36 bytes before any record it's given must be these and the
 * colors. Reset Records keeps it with the record. */
#define TM_GLOBALS_SLOT 19
#define TM_GLOBALS_SIZE 4
#define TM_GLOBALS_OFFSET (TM_EVENT_SCORE_OFFSET + TM_GLOBALS_SLOT * 4)
typedef char TMExtension_GlobalsBelowColors[(TM_GLOBALS_OFFSET + TM_GLOBALS_SIZE == TM_EVENT_COLOR_OFFSET &&
    TM_GLOBALS_SLOT + 1 == TM_EVENT_COLOR_FIRST_SLOT) ? 1 : -1];
/* The second global word (T11), for settings with no room left in the record
 * or the global flags: score slot 18, the 4 bytes just before the global
 * flags, which no event's score ever used. A record of version 29 or later
 * owns it, and every migration to 29 and every new record zeroes it, so each
 * setting in it reads as its default. The codec reaches it through the
 * record's address too, so the 40 bytes before any record it's given must be
 * these, the global flags and the colors. Reset Records keeps it with the
 * record. */
#define TM_GLOBALS2_SLOT 18
#define TM_GLOBALS2_SIZE 4
#define TM_GLOBALS2_OFFSET (TM_EVENT_SCORE_OFFSET + TM_GLOBALS2_SLOT * 4)
typedef char TMExtension_Globals2BelowGlobals[(TM_GLOBALS2_OFFSET + TM_GLOBALS2_SIZE == TM_GLOBALS_OFFSET &&
    TM_GLOBALS2_SLOT + 1 == TM_GLOBALS_SLOT) ? 1 : -1];
/* The third global word (T14), for settings with no room left in the other two:
 * score slot 17, the 4 bytes just before the second, which no event's score
 * ever used. A record of version 30 or later owns it, and every migration to 30
 * and every new record zeroes it, so each setting in it reads as its default.
 * The codec reaches it through the record's address too, so the 44 bytes before
 * any record it's given must be these, the other two words and the colors. Reset
 * Records keeps it with the record. */
#define TM_GLOBALS3_SLOT 17
#define TM_GLOBALS3_SIZE 4
#define TM_GLOBALS3_OFFSET (TM_EVENT_SCORE_OFFSET + TM_GLOBALS3_SLOT * 4)
typedef char TMExtension_Globals3BelowGlobals2[(TM_GLOBALS3_OFFSET + TM_GLOBALS3_SIZE == TM_GLOBALS2_OFFSET &&
    TM_GLOBALS3_SLOT + 1 == TM_GLOBALS2_SLOT) ? 1 : -1];
/* The fourth global word (T14): score slot 16, the 4 bytes just before the
 * third, the same way from version 31 on, so the codec needs the 48 bytes before
 * any record it's given. */
#define TM_GLOBALS4_SLOT 16
#define TM_GLOBALS4_SIZE 4
#define TM_GLOBALS4_OFFSET (TM_EVENT_SCORE_OFFSET + TM_GLOBALS4_SLOT * 4)
typedef char TMExtension_Globals4BelowGlobals3[(TM_GLOBALS4_OFFSET + TM_GLOBALS4_SIZE == TM_GLOBALS3_OFFSET &&
    TM_GLOBALS4_SLOT + 1 == TM_GLOBALS3_SLOT) ? 1 : -1];
/* Ledgechase's Ledge Options rows (T14): score slots 7..9, 12 bytes no event's
 * score ever used, from version 32 on. They aren't next to the global words (slots
 * 10..15 are between, some of them scores), so the codec needs the 84 bytes before
 * any record it's given, and never touches the ones between. */
#define TM_LEDGE_ROWS_SLOT 7
#define TM_LEDGE_ROWS_SIZE 12
#define TM_LEDGE_ROWS_OFFSET (TM_EVENT_SCORE_OFFSET + TM_LEDGE_ROWS_SLOT * 4)
typedef char TMExtension_LedgeRowsBelowGlobals4[(TM_LEDGE_ROWS_OFFSET + TM_LEDGE_ROWS_SIZE <= TM_GLOBALS4_OFFSET &&
    TM_EXTENSION_OFFSET - TM_LEDGE_ROWS_OFFSET == 84) ? 1 : -1];
/* Powershield Training's shot rows (T14): score slot 14, between Ledgechase's rows
 * and the global words, which no event's score ever used, from version 33 on. */
#define TM_PS_SHOTS_SLOT 14
#define TM_PS_SHOTS_SIZE 4
#define TM_PS_SHOTS_OFFSET (TM_EVENT_SCORE_OFFSET + TM_PS_SHOTS_SLOT * 4)
typedef char TMExtension_PSShotsAboveLedgeRows[(TM_PS_SHOTS_OFFSET >= TM_LEDGE_ROWS_OFFSET + TM_LEDGE_ROWS_SIZE &&
    TM_PS_SHOTS_OFFSET + TM_PS_SHOTS_SIZE <= TM_GLOBALS4_OFFSET) ? 1 : -1];
/* The fifth global word (T14), for settings with no room left anywhere else: score
 * slot 12, right below SDI Training's score, which no event's score ever used, from
 * version 34 on. */
#define TM_GLOBALS5_SLOT 12
#define TM_GLOBALS5_SIZE 4
#define TM_GLOBALS5_OFFSET (TM_EVENT_SCORE_OFFSET + TM_GLOBALS5_SLOT * 4)
typedef char TMExtension_Globals5AboveLedgeRows[(TM_GLOBALS5_OFFSET >= TM_LEDGE_ROWS_OFFSET + TM_LEDGE_ROWS_SIZE &&
    TM_GLOBALS5_OFFSET + TM_GLOBALS5_SIZE <= TM_PS_SHOTS_OFFSET) ? 1 : -1];
/* The sixth global word (T14): score slot 11, right below the fifth, which no event's
 * score ever used, from version 35 on. */
#define TM_GLOBALS6_SLOT 11
#define TM_GLOBALS6_SIZE 4
#define TM_GLOBALS6_OFFSET (TM_EVENT_SCORE_OFFSET + TM_GLOBALS6_SLOT * 4)
typedef char TMExtension_Globals6BelowGlobals5[(TM_GLOBALS6_OFFSET >= TM_LEDGE_ROWS_OFFSET + TM_LEDGE_ROWS_SIZE &&
    TM_GLOBALS6_OFFSET + TM_GLOBALS6_SIZE == TM_GLOBALS5_OFFSET) ? 1 : -1];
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
