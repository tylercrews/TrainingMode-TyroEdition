# Ledgechase Training

General Tech #17 uses selectable human and CPU fighters. It starts on Final
Destination, skipping stage selection, and **Change Stage** restarts it on any of
the six legal ones until you leave the event. Each attempt brings the CPU to the selected ledge
using the chosen entry method. The player starts grounded on
stage, facing the CPU. Both damage values use the native percent HUD.

The event saves these choices (what it might get next is in [the working list](../notes/LEDGECHASE-TODO.md)):

| Setting | Choices | Default |
| --- | --- | --- |
| Ledge Option Chances | Seventeen presets and session-only percentage edits | All Normal Options |
| Ledge Options | On/Off rows for each CPU: 12 for Jigglypuff, Fox and Falco, 9 for Marth, 2 for everyone else | [Each row's](../notes/LEDGECHASE-TODO.md#ledge-options) |
| Ledge Side | Left, Right, Swap on Success, Random | Left |
| CPU 100% | Off / On; sets exactly 0% / 100% | Off |
| Player Percent | 0%, 25%, 50%, 75%, 100%, 125%, 150% | 0% |
| Player Distance | Edge, Close, Mid, Far, Safe, Side Platform | Close |
| CPU Invincibility Overlay | Off, Red, Blue, Yellow, Green, Cyan, Magenta, Lavender | Lavender |
| CPU Action (Grounded) | Training Lab ground counter actions, without Play Slots or Random Advanced | None |
| CPU Action (Jumping) | Five aerials, Neutral B (Repeat), Up B, Side B Toward/Away, Down B, Random | None |
| Ledge Setup / Get to Ledge | Spawn on Ledge, Fall to Ledge, Jump to Ledge | Jump to Ledge |
| Ledge Setup / Ledge Hop Height | Low (Auto), Medium (Auto), Original | Low (Auto) |
| Ledge Setup / Double Laser Height | Random, Both Low, First Mid, First High | Random |
| Ledge Setup / Max Refreshes | 1, 2, 3, 4, 5, 7, 10, No Limit | 3 |
| Recovery Punish Timing | Off / On, the same global setting as [Recovery Punish Timing](RECOVERY-PUNISH-TIMING.md) | Off |

Ledge Setup also has a session-only **Hop Drop Adjustment**, from -12 to +12
stage units. Positive drops deeper; negative raises the attack arc.

Fall to Ledge starts 24 units above the lip, outside the stage, and uses
native falling/collision to grab it. Jump to Ledge starts below the lip at a
character-dependent depth and requests one native aerial jump. Standard jumps
aim about 5 units above the lip; animation-driven jumps use a 16-unit starting
depth. Jump depth remains bounded to 12..70 units. Both steer
gently toward an outside holding position and wait for the actual catch and
hang states. The ledge-option clock begins only after every active CPU body
finishes grabbing; approach time does not consume the punish window. A failed
approach retries after a landing/death or a 240-frame timeout. Spawn on Ledge
retains the original direct placement. Recovery-move entry is a future-work
comment in the source, with no menu placeholder or special-move script.

Native ledge-option selection switches to the slow variants at **100%**.
The CPU percent toggle sets this value exactly. Player-distance steps are
4, 12, 24, 40 and 80 stage units inward from the ledge. Safe places the player
near center stage with a generous margin from ledge attacks; exact spacing
and hurtbox coverage still need live roster verification. **Side Platform** puts
you in the middle of the one by the CPU's ledge, wherever Fountain's is at the time.
Final Destination has none, so it's Close there.

With **Recovery Punish Timing** On, hitting the CPU shows what you hit it out of,
the frame of it you hit on (1 is the first after hanging), and how many frames it
had been vulnerable, like `Ledge Roll / Frame 20: open for 8`. A recovery move
shows what it does in Edgeguard Training instead: its own frame, and whether it was
open, you beat its hit, or you traded (`src/recovery_readout.h`).

| Preset | Getup | Jump | Roll | Attack | Hop | Dash |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All Normal Options | 25 | 25 | 25 | 25 | 0 | 0 |
| Getup Only | 100 | 0 | 0 | 0 | 0 | 0 |
| Jump Only | 0 | 100 | 0 | 0 | 0 | 0 |
| Roll Only | 0 | 0 | 100 | 0 | 0 | 0 |
| Attack Only | 0 | 0 | 0 | 100 | 0 | 0 |
| Tyro setting | 60 | 10 | 15 | 15 | 0 | 0 |
| Getup / Roll | 50 | 0 | 50 | 0 | 0 | 0 |
| Ledge Hop Only | 0 | 0 | 0 | 0 | 100 | 0 |
| Ledge Dash Only | 0 | 0 | 0 | 0 | 0 | 100 |
| Regular Four + Hop | 20 | 20 | 20 | 20 | 20 | 0 |
| Regular Four + Dash | 20 | 20 | 20 | 20 | 0 | 20 |
| All Six Even | 1/6 | 1/6 | 1/6 | 1/6 | 1/6 | 1/6 |
| Dash 75 / Jump 25 | 0 | 25 | 0 | 0 | 0 | 75 |
| Hop / Dash | 0 | 0 | 0 | 0 | 50 | 50 |
| Dash 50 / Others 10 | 10 | 10 | 10 | 10 | 10 | 50 |

A sixteenth, **Character Options Only**, is 100% Character Options, which is 0
in every other preset. It picks evenly among the CPU's own **Ledge Options**
rows that are On. Each does a ledge option with its own attack, in place of
CPU Action (Jumping). With none On, the CPU uses the other six chances, or the normal four options evenly if those are all 0.

The seventeenth, **Planking**, is the same with only the rows that end back on
the ledge, like Jigglypuff's refreshes, until the CPU is out of Max Refreshes.

Most rows are a ledge hop with an attack, and **Ledge Hop Aerials** picks one of a
character's own (`LedgeHopAerials`) each time. A ledgedash row (Fox's and Falco's
shine, Marth's grab and forward air) brings its own action for after the landing,
in place of CPU Action (Grounded). The others are in `LedgeRoutes`
(`src/ledge_hop.h`): an optional jump, one move, then back to the ledge
(`ReturnToLedge`) or onto the stage, with the jump and the press each on a frame
picked from a few. Jigglypuff's Retreating Forward Air also drifts out toward the blast
zone after it hits (`RunRetreat`), only as far as she can and still fall back onto the
ledge without another jump. A delayed ledge hop jumps once more over the stage before its
aerial. A side platform row double jumps up to the platform by the ledge, holding in
from the jump, then stays there or drops through with an aerial or a laser. The
CPU checks its jump against the platform first (`LedgePlatform_Lands`), so on a stage
where it can't land there it never picks one. [The working list](../notes/LEDGECHASE-TODO.md#ledge-options) has every row.

Changing an individual percentage rebalances the remaining choices to 100%.
Only the selected preset is saved. Ledge Hop Chance and Ledge Dash Chance now
participate in the same rebalance, and so does Character Options Chance if
the CPU has any. The seven original presets retain
their distributions and identities. All Six Even samples each option with
exactly 1/6 probability; its integer rows display 17/17/17/17/16/16. Editing
any chance switches to the displayed whole-percent distribution for this
session. Reselect the preset to restore exact equality.

Ledge Hop releases with an outward input, fastfalls to its selected low-hop
depth, double jumps, then drifts in to where its attack reaches you and
fastfalls onto stage. More than 9 units under the ledge it only drifts in as
far as the stage's side, since some slope in under the ledge. Original
height or None aerial action keeps the immediate double jump. It uses each character's native
aerial jump, including animation-driven and multijump characters. It is
separate from Jump Chance, which still selects the built-in ledge jump.

Ledge Dash jumps and air dodges on the frames and at the angle of one of the
character's own `LedgeDashes` (`src/ledge_hop.h`), up to six each, picked every
time it lets go. The soonest lands on frame 6 for Fox and 31 for Peach, with
invincibility through 29 ([the whole cast](../notes/LEDGECHASE-TODO.md#ledgedashes)).
`tests/test_ledgechase_sim.py` flies every one from both ledges of the six legal
stages. A CPU that can't jump on its frame falls back to the older rule, an
inward/down air dodge once it's clear of the edge. None of it has been checked in
Dolphin yet. See [the mechanics investigation](LEDGEDASH-MECHANICS.md).

Seventy percent of attempts choose the first legal ledge-action frame. The
remaining attempts spread their delay through the available ledge protection
and at most five vulnerable frames. Normal getup respects the native neutral
stick-release latch, so its first legal input can be later than the other
button-driven options. Manual release also respects that latch. The event supplies processed CPU inputs to native IASA; it
does not replace ledge animations or shorten their recovery.
The supplied inputs also refresh Melee's cached special-move classifications,
so grounded Down B reaches the native special check instead of only crouching.
See the native [input counter update](https://github.com/doldecomp/melee/blob/master/src/melee/ft/fighter.c).

With CPU Action (Jumping) set to None, ledge jumps fastfall on the first native-eligible descending frame. The
selected CPU action follows the ledge option when normal native action checks
allow it. The action catalogue and input sequences are shared with Training Lab, including
specials, tilts, aerials, hops, wavedashes, directional rolls and dashes. Random
uses Training Lab's ground random-action pool and chooses once per attempt.
Each followup runs once, finishing its complete input sequence before releasing
its inputs. Ledge-jump fastfall ends when the grounded followup begins, so it
does not interfere with a subsequent hop, aerial or wavedash. None leaves the CPU idle after its ledge option.
A 30-frame punish window follows completion of that action. Hits or
grabs start a 15-frame retry delay; deaths and an attempt timeout also retry.
Swap on Success changes sides only after a successful hit or grab. D-pad Left
retries without counting success. Exit flushes pending preferences.

CPU Action (Jumping) is independent of CPU Action (Grounded). It
borrows the aerial/special input commands from Training Lab without issuing
another jump. The native ledge jump must finish both uninterruptible stages
before attacking. A ledge hop's aerial starts when the frames left before it
lands are the move's startup plus 3 to 12 more, picked each attempt, as long
as its first hit would be over the stage's edge (`src/ledge_hop.h`). The hit
frames come from the ISO (`scripts/ledge_aerials.py`). An aerial still going
as it lands is L-cancelled. Ganondorf's jump never gets over the ledge, so he
lands without one. Ness, Yoshi, Peach and Mewtwo double jump cancel: their
jumps are animations that speed up, and an aerial cancels one at the speed it
has, so theirs goes on the first frame that still gets them onto the stage.
Moves that aren't aerials wait until rising, at least one unit inside the
edge and four above it, with the ECB bottom above the floor.
Ordinary aerials and directional specials are requested once per attempt.
Jigglypuff's Back Air from a ledge hop is a refresh instead of a landing: she
jumps turned away from the stage, hits back over it, and goes back to the ledge
with Sing, another jump, or both (`RunRefresh`, `src/ledge_hop.h`). Ledge Hop
Height and Hop Drop Adjustment don't change it. Any CPU that takes the ledge
back picks a new ledge option, and the attempt goes on until you hit it or it
gets on stage. Once it's taken the ledge back **Max Refreshes** times, it only
picks options that come onto the stage: one of its other Ledge Options that are
On, or one of the normal four.
Random chooses one attack per active CPU body at reset. Ledge Dash and the
other ledge options ignore this setting. Fox's and Falco's ledge hop lasers
have their own timing, described below.

Low/Medium attack hops fastfall **before** the aerial jump. For ordinary jumps,
the controller predicts vertical rise from native jump velocity and gravity;
multijump fighters use their first aerial-jump velocity. The low target apex,
measured at the fighter origin above ledge height, is 22 units for Down Air, 16 for Forward Air, 10 for Up Air, and 14 for other
choices. Medium adds 12 units. Hop Drop Adjustment subtracts from that target,
bounded to 8..40 units. Jump depth is bounded at 70 units below the lip.

Ness/Yoshi/Peach/Mewtwo have animation-driven jumps rather than that ballistic
trajectory. Their initial extra drops are conservatively 4/6/2/4 units,
halved for Medium and bounded to 0..12 after manual adjustment. These are
starting tuning profiles, not measured optimal attack heights. The input
waits until the target depth, requests the native jump, and lets native jump
entry clear fastfall. No position or velocity is edited during the drop.

Neutral B pulses repeatedly while airborne. For Fox/Falco, the controller
feeds their native blaster repeat window, watches the first loop restart into
the second, then releases B to avoid requesting a third loop. Fastfall is
delayed until both lasers are out.

From a ledge hop both lasers are timed from the jump. As it lets go, the CPU
tries every frame to jump, press B and fastfall on, using its own gravity,
jump and fall speeds and the laser's delay, loop and height
(`src/laser_lines.h`), and keeps the pair that comes closest to **Double Laser
Height**. The heights are over the stage, and Hop Drop Adjustment lowers both:

| Double Laser Height | First laser | Second |
| --- | ---: | ---: |
| Both Low | 8 | 8 |
| First Mid | 17 | 8 |
| First High | 26 | 8 |

Random picks one each attempt. Ledge Hop Height doesn't change them. The
second is always low, since he's falling by then. For Falco double-laser
practice, choose **Ledge Hop Only** and **Neutral B (Repeat)**. Other
characters' repeated Neutral B follows their own native charge/loop/cancel
rules. Specials can alter drift or recovery substantially.

The CPU overlay shares the global invincibility detector and render-time
composition. Its local color overrides the global CPU protection tint,
including Off. Human global colors remain active. The same event-local
palette is available in Techchase Training. Scene cleanup detaches the menu
option pointer before the event module unloads.

`tests/test_ledgechase.py` covers production event logic as PowerPC code;
`tests/test_ledgechase_sim.py` flies the ledge hops with the game's own code,
from both ledges of the six legal stages (`tests/ledgechase_sim.py`);
`tests/test_ledgechase_catalogue.py` checks the actual relocated shared DAT's
General Tech #17 entry, selectable CPU, fixed stage and native HUD contract.
The score-storage and extension tests cover all original scores, the new
fixed score slot and migration from the earlier T4 settings extension.
Ledgechase never saved a score in its slot (50), so since T11 it has none:
`TYEX` version 26 uses slot 50 for settings ([the save map](../notes/SAVE-DATA-MEMORY-MAP.md)).

The 20-byte settings extension is version 10. Byte 19 stores the expanded preset
in bits 0..3 and the aerial selector in bits 4..7. The earlier preset bits remain
untouched. Versions 2..8 migrate their original seven preset choices and start
aerial attacks at None; version 8's Powershield settings are preserved. The
ground action selector still uses six bits in byte 15, retaining the earlier
action migrations. Byte 14 bits 6..7 save entry; byte 15 bits 6..7 save hop
height. Versions 1..9 default these newly claimed fields to Jump to Ledge and
Low (Auto), preserving version 9's fourteen presets and aerial selection.
Existing version 10 saves retain their selected entry method.
Resetting damage clears pending
damage rather than copying the starting percent into it, preventing a second
application of damage on the next native update.
