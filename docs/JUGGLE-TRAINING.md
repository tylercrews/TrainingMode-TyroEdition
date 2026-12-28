# Juggle Training

Select **General Tech → Juggle Training** (the last event), or find it in All Events. The CPU falls from the top of the screen and mixes up how it tries to get down, and you keep hitting it back up. One CPU falls at a time, as many as you want, with the timer counting up. Source: [src/juggle.c](../src/juggle.c).

## How a juggle goes

1. The CPU appears near the top of the screen, off to one side of you, already falling and able to act.
2. You hit it. Its percent builds up as you go, and it DIs.
3. When its hitstun ends, it picks a new way to come down.
4. It's over when one of these happens:

| End | When |
| --- | --- |
| KO | It dies off the side or the top |
| Landed | It lands, **platforms too**, and can act again. You can still hit it in its landing lag |
| Got the Ledge | It grabs the ledge |
| Below Stage | It's off the side and under the stage's level |

A second later the next one falls. You stay where you are. If you die, you both start over and that one doesn't count.

## How it comes down

It never looks at what you're pressing. Each time it can act, it picks a whole plan and goes through with it, so you're reacting to a mixup instead of a CPU that reads you.

- **What it does:** an aerial (any of its five), an air dodge (in place, to the side or diagonally down), a double jump, or nothing. After a double jump or an aerial that ends in the air, it picks again. It only gets its double jump back by landing. Jigglypuff and Kirby have more of them.
- **When:** half the time it's timed to reach you, so an aerial's first hitbox is out just above you, however slow the move is. Otherwise it's partway down, or within a few frames of leaving hitstun.
- **Fast fall:** right away, partway down, or never.
- **Drift:** toward you, away from you, straight down, or over a platform.

It can't air dodge out of tumble, so it wiggles out first, like you'd have to. It always techs in place. It doesn't use specials, so if you knock it far enough off the side it isn't coming back.

## Settings

All of them are saved.

| Setting | Choices |
| --- | --- |
| CPU Percent Min and Max | 0% to 255%, 0% and 60% to start. Each new CPU's percent is a random one between them. Set both the same for one percent |
| Start Distance | **Random**, Near (up to 15 away) or Far (40 to 65 away) |
| Aerials, Do Nothing, Air Dodge, Double Jump | On or Off: what it can pick from. With all of them off, it does nothing |
| Fast Fall | **Mix**, Always or Never |
| CPU DI | **Random**, None, Toward You or Away |

**Reset Stats** clears the counts and the timer. **Change Characters/Stage** changes both characters and the stage with one restart. Platforms make a big difference to how it gets down, so try a few stages.

## What it shows

| Row | Is |
| --- | --- |
| Hits | How many times you've hit this one. A move that hits several times counts once, and so does a throw |
| Damage | How much you've done to this one |
| Hits/Attempt | Your average, over the ones that are done |
| Best | Your most hits in one juggle |
| KOs | How many you KO'd, out of how many fell |

When one ends, two OSDs say how it went, and stay up until you hit the next one:

| OSD | Says |
| --- | --- |
| Juggle | How many hits you got, like **3 Hits**, and how it ended. A KO is green |
| Got Down With | What the CPU did after your last hit, like **Down Air**, with a note if it double jumped or fast fell too |

Your moves never go stale here, and your percent goes back to 0% with each new CPU.

## Checked, and not checked

`python tests/test_juggle.py` runs the event with the CPU as the game's own fighter: its falls, jumps, aerials, air dodges, landings, hitstun and techs are the game's code, from the buttons the event presses. It checks that all 26 characters get down on Final Destination and Battlefield, and that their aerials are out in time.

To check in Dolphin:

- [ ] **The CPU appears** cleanly near the top, without flashing its respawn platform or being invincible.
- [ ] **The camera** follows it up there without zooming out too far.
- [ ] **Whether it's fun:** the start height, the wait between CPUs, and how often it picks each option.
- [ ] **Every hit counts once**, projectiles and throws included.
- [ ] **Yoshi's Story, Fountain of Dreams and Pokémon Stadium**: it lands on slopes, moving platforms and transformations, and those count as down.
- [ ] **Jigglypuff, Kirby, Peach and Yoshi** as the CPU, whose jumps are different.
- [ ] **The text** fits, and isn't in the way.
