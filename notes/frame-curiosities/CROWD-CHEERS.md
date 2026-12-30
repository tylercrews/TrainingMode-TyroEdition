# What makes the crowd cheer

**Hit someone hard enough and the crowd cheers.** It's only about the hit's knockback: 100 or more gets a cheer, and
130 and 160 get bigger ones. It doesn't matter if the hit kills, and the crowd doesn't care who's winning.

**They chant your name when you're at 100% or more and do one of these:**

- **Hit back.** Land a hit of 130 knockback or more after getting hit yourself, before you're out of hitstun or back in
  from the edge.
- **Land two big hits in under a second.** Both need 100 or more, and one of them 130.

## The cheer

| Knockback | Cheer |
| --- | --- |
| 100 to 130 | short and quiet |
| 130 to 160 | the same one, louder |
| 160 and up | the long one (4.4 seconds) |

For scale, 80 knockback is where a hit starts to send you tumbling. These are the percents the victim has to be at,
before the hit, with a fresh move and no crouch cancel:

| Hit | Fox: 100 | Fox: 130 | Fox: 160 | Marth: 100 | Marth: 130 | Marth: 160 |
| --- | --- | --- | --- | --- | --- | --- |
| Jigglypuff's Rest | 0 | 0 | 0 | 0 | 0 | 0 |
| Marth's forward smash, tipper | 0 | 11 | 35 | 0 | 13 | 39 |
| Captain Falcon's knee | 19 | 37 | 56 | 21 | 41 | 61 |
| Fox's up smash | 24 | 45 | 66 | 27 | 49 | 72 |
| Peach's down smash, strong | 31 | 60 | 90 | 34 | 65 | 97 |
| Fox's up air, second hit | 34 | 61 | 87 | 37 | 66 | 94 |
| Falco's down air | 53 | 80 | 106 | 57 | 86 | 114 |

- **Hits that send straight up count for less.** Launch angles between 75° and 115° only count 80% of their knockback,
  so they need 125, 162.5 and 200. That's in the table already, and it's why Fox's up smash needs a little more than
  Falcon's knee.
- **Throws and projectiles count**, for whoever threw or shot them.
- **A new crowd sound cuts off the last one**, so a second hit starts the cheer over.

## The chant

- **You have to be at 100% or more.** That's your own percent, not theirs.
- **You have to be a person.** They never chant for a CPU, or for Nana.
- **"Before you're back in from the edge" is generous.** The game remembers the hit you took until you're out of hitstun
  and more than 15 units in from the edge. So if you get knocked offstage, it still counts while you recover, while you
  hang on the ledge and while you fight your way back in. Trades count too.
- **The two big hits** have to be within 59 frames of each other. They don't have to be on the same person.
- **There's a 20 second wait** after a chant ends before there can be another, and they won't chant for you twice in a
  row on the same stock. Either someone else gets one first, or you lose a stock.

It starts with a cheer, then your character's name up to 8 times, then the long cheer. For most characters the names
alone are about 12 seconds. After the third name, any of these ends it early:

- You get hit for 130 knockback or more.
- Anyone lands a hit of 160 or more.
- They gasp for you, or you hit back or land two big hits again.

In a VS match a chant is also worth a bonus. The game's own data calls it `AudienceCall`.

## The gasp

The crowd also gasps when someone barely makes it. It's one sound at three volumes.

- **You take a big hit and just hold on.** You got hit for 100 or more, and the first thing you do is land or grab the
  ledge within 15 units of the edge or past it. The harder the hit, the louder the gasp (100, 130 and 160 again).
- **You go helpless below the stage.** That's from an up-B or an air dodge. Up to 10 units under the stage's lowest floor
  is the loudest, up to 30 is quieter and up to 80 is the quietest. Any lower and they don't bother.
- **Three fighters are more than 30 under the stage at once.** Ice Climbers count as two, so they can do it in singles.

"The edge" is the end of the widest floor, platforms included. The 15 units start at these X positions:

| Stage | 15 in from the edge |
| --- | --- |
| Final Destination | 70.6 |
| Battlefield | 53.4 |
| Dream Land | 62.3 |
| Yoshi's Story | 44.5 |
| Pokemon Stadium | 72.8 |
| Fountain of Dreams | 48.4 |

Yoshi's Story's and Stadium's are for how the stage starts. From the code, Randall should stretch Yoshi's Story's edges
and lower its lowest floor while he's out, and Stadium's transformations should change its edges too. I haven't measured
those.

## Where it is in the game

- `ftCo_8008DCE0` (getting hit) tells the crowd about every hit's knockback, and `un_8032233C` picks the sound.
- `un_80321EBC` decides on a chant, and `un_80321A00` runs it.
- The gasps are `un_803224DC` (landing), `un_80322598` (helpless) and `un_80321AF4` (three fighters).
- The numbers are a table in `PlCo.dat` (`gCrowdConfig`), so they could all be changed.

## How it was measured

`python scripts/crowd_and_star_kos.py` reads the thresholds, sounds and stages from the ISO, and
`tests/test_crowd_and_star_kos.py` runs the game's own crowd code through each rule above. The rules for what tells the
crowd about a hit, a landing or a helpless fall come from reading the Melee decomp. The table of percents uses the
[crouch cancel table](CROUCH-CANCEL.md)'s hits. None of it has been checked by ear in Dolphin.
