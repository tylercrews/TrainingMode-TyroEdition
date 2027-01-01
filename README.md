<p align="center"><img src="Logos/Training-Mode-banner.png"  alt=""  width="300"/></p>

# Training Mode - Tyro Edition

Training Mode - Tyro Edition is an augmented version of Aitch's Training Mode - Community Edition, which is an extension of UnclePunch's training modpack for Super Smash Bros. Melee. It corrects what I feel are shortcomings to the program, making improvements based solely on my personal experiences as a frequent user and what I think would be useful for my own practice. I have developed these features with the use of AI and have no plans to recreate any of my work without the use of AI, so for that reason they will not be eligible for merging into the Community Edition and should remain exclusive to this version of the program. Please do not use any work from this repository in part or whole as a contribution to Aitch's TM-CE.

I don't have my own community and I don't intend to spread this mod in a way to compete with community edition, I'm just going to continue making features that I think will be useful for myself.
So if you would like to access Aitch's original repo and discord you can go here. It is a great community and Aitch is an incredible dev:
* To download the regular Community Edition ISO, click [here](https://github.com/AlexanderHarrison/TrainingMode-CommunityEdition/releases/latest).
* Join the Community Edition [discord](https://discord.gg/2Khb8CVP7A) to discuss changes, new features, or ask for assistance.

## Install

You don't need to build anything to play. You need your own vanilla NTSC 1.02 Super Smash Bros. Melee ISO.

1. Download this repo (on GitHub, **Code → Download ZIP**) and unzip it.
2. Open its `Install` folder.
    - **Windows:** drag your ISO onto `DRAG VANILLA MELEE HERE.bat`.
    - **macOS and Linux:** install xdelta (`brew install xdelta`, or `sudo apt install xdelta3`), then run `bash Install/build_linux_and_mac.sh path/to/melee.iso`.
3. That makes `TM-Tyro-<version>.iso` in the `Install` folder. Open it in Dolphin.

The patch in `Install` is updated at the end of each version, so the newest changes in the changelog may not be in it yet. To get those, build the ISO yourself.

## Build

To build the ISO yourself on Windows, macOS or Linux, see [BUILD.md](BUILD.md).

The Slippi Gecko codes aren't part of the ISO and don't need building. Get them from the [slippi-gecko-codes](slippi-gecko-codes) folder, here on GitHub or in your downloaded copy of the repo. Each code's folder has a README with what it does and how to add it in the Slippi Launcher.

## Development
Please read [DEVELOPMENT.md](DEVELOPMENT.md).

The Tyro version and stable game/save identity live in [version.h](version.h). Update `TM_VERSION` for a new release; keep `TM_GAME_ID` stable. Run `./build.sh --version` to see the version, game ID, and output filename.

## My Settings

<img width="740" height="606" alt="tm-te settings fixed order rearranged" src="https://github.com/user-attachments/assets/ea6c4031-5125-4923-9773-09ea5a0e6329" />

So here's what I have turned on as an aspiring fox player:

<img width="747" height="587" alt="tm-te settings pg 1" src="https://github.com/user-attachments/assets/93f3f656-36ba-43ca-abdb-62522e2b907e" /> 

- OSD Display is set to Fixed Grid, which is a display that I came up with where all of the OSDs are permanently in a fixed position at the top so you don't have to figure out which is which when they're popping up, and you can always look to the same place to see the one you're currently working on.
- Page 1, OSDs:
    - **Wavedash - Teal -** still trying to make sure that I'm getting short hops when I wavedash instead of full hops.
    - **Fastfall Timing - Blue -** as a newbie fox this is integral in my shffl practice, just trying to get my short hop nairs to fastfall, especially in eggsercise to see how well I'm fastfalling after hitlag
    - **Fighter Specific Tech - Cyan -** cyan for shine, I split it into two visible OSDs, and then a third for the spaceys (side b shorten) doesn't come up as much so I don't mind that one sharing the shine one as much. But acting out of shine is a must of course
    - **A-Smash Release - Yellow -** There are sometimes where I like JC Upsmash with the cstick and sometimes I like it with A. But I've noticed glowey frames when I put out my upsmashes so I needed to make this OSD to be sure. Going into slow-mo I saw that glow starts on frame 3, but once I made this it turned out I was really doing it more often at frame 5 or frame 4, which was a real eye opener. This is a new change but I think it's going to be a permanent mainstay for me for my run up upsmash practice.
    - **Act OoWait - Magenta -** The Act Out of Wait is crucial because it pairs with the Actionable Yellow -> Green Overlay. The overlay tells you when to go and then the act out of wait tells you how well you did at that. I'm always trying to act faster out of landing (with and without aerials) and out of wavedash back in particular.
    - **Act OoAttack - Red -** I created this one to be similar to Act OoWait, but for attacks. It'll let you see how quickly you start moving again after a smash attack, but the real reason I made it is to see how quickly you start jumping after you upthrow a character. Gotta get that tight, and it pairs extremely well with the overlay to see how well you're doing.
    - **Act OoJump - White -** This one will tell you how quickly you're putting out your aerials, trying to hit those F1 nairs, but this one is a more recent addition for me tbh. I'm not a zumper so I haven't been trying to force the f1 upair tech.
    - **OVERRIDE CPU OSDS OFF -** I don't really care about seeing when the CPUs do their actions, I don't see the use in it and it clutters the screen. So I created this override so that you only see your own actions.

<img width="903" height="742" alt="tm-te settings pg 2" src="https://github.com/user-attachments/assets/e813e7b2-9e2e-433c-8ba0-ef99eb418e0a" />

- Page 2, Overlays:
    - **Hitbox Trails Very Fast -** I think this might be the most useful setting for a new player of anything. Being able to see where moves are hitting at all times gives you a much better idea of spacing, of placing where you're hitting, and visibility into how you're making mistakes. You also notice little quirks of the game better, like when you're running around on FD upsmashing eggs in eggsercise, seeing how much narrower the running upsmash hitbox is compared to standing hitbox, and where it actually hits on the ground is so important. I could not recommend this setting more highly. I made it a global so that you can play friends locally in vs mode and every player slot has their own hitbox trail color.
    - **Missed L Cancel -** tried to make this work like the stock slippi overlay. just a classic.
    - **Run Turnaround -** this one blinks you red when you go into turnaround, I think it's just good to have the negative reinforcement similar to the missed L Cancel to remind yourself that you messed up that dashdance/whatever.
    - **Actionable Yellow>Green -** This was one of my favorite ideas, and I'm really glad I got it working. There's even slippi code in here to add it to netplay if you end up liking it. At the end of any time that you are inactionable the last two frames will be yellow, and then the first two frames you are actionable you turn green. Kind of like a drag race go signal: it's time to MOVE. And it's just a blink so you don't have to deal with the constant green overlay when your character is standing around, I feel like that didn't really help me much. This one helps you get an idea of when you need to start pushing your stick again after wavedashing and L canceling. It doesn't do hitstun though, I feel like that's a slightly different thing that shouldn't be bundled together with this, but I'll probably do that eventually too.
    - **Invincibility Overlay -** I think the biggest problem smash players have is that they can't count to 3. Internalizing how long invincibility lasts when your opponent comes off the angel platform is crucial, knowing how long before they're damageable from roll, from spotdodge, from the ledge, it's important stuff. I'm also trying to learn how yoshi's power armor works so that's baked in here, and it also covers some moves like marth+roy's counter, and ofc it covers actual invincible moves like the startup of Bowser UpB.
    - **Invincibility Stoplight -** I've been working on techchasing a lot lately, and the hardest part is figuring out what frame you need to start your attack/grab to punish the tech option, esp tech in place. There's only a narrow window to punish the vulnerable frames before they are actionable again. So This stoplight gives 4 frames of red and 4 frames of yellow so you can gauge when to start your moves.
    -  **Infinite Shields -** I suck at shield drops and I'm working on them now. Recently a friend was trying to help me out showing me in vs mode, but I'm so slow that it was driving me crazy trying to wait for my shield to regenerate so we could keep practicing. So this fixes that.
    - **Blast Zone Overlay -** Gives a nice clear line where your character is going to blow up. I think it could be useful if the camera ever tilts far enough in that direction for some reason. 
    -  **Randall Overlay -** I created this to mark where Randall is when he's behind the stage on yoshi's. I'm quite bad at knowing the timing so I want to start paying attention to it more. This setting will not work in training mode if you leave the Hazards Off setting in character select (and the timer counts up instead of down in training lab anyway so it's less useful), but it works great in vs mode so that's why I made it a global.
    -  **Randall Timer Minimap -** A friend suggested that instead of just the randall overlay I color the timer to show when randall was visible. Instead I came up with this whole minimap so I can see all the time. Works when there's no randall too so you can always be internalizing where randall is and how they're moving around the map.
    -  **Don't Reset Timers -** When a savestate loads it resets the timer back to whatever time it was on when the savestate was made. That could be helpful if you're trying to time a sequence out, so I wanted it to still be accessible. But I prefer to see how long I have been playing so that I can keep track of how long I'm practicing things, and makes it easy to know when to switch sides so my practice is balanced.
    -  **Disable Dev Debug Menu -** I have noticed there are some really important times where you need to shield before grabbing, like full-run -> crouch -> shield -> grab. Trying to grab with shield and grab more often, but it annoyingly opens that little blue menu over the game. That doesn't need to be there all the time so I made this setting to turn it off so it would stop pulsing on and off while I was practicing in grabs-ercise.

<img width="745" height="611" alt="tm-te settings pg 3" src="https://github.com/user-attachments/assets/6f6c1bb3-7118-4c61-8ace-60afbc2a2920" />

- Page 3, OSD Positions
    - I like a little gap on row 2 in the middle so that event-specific OSDs can go there.
    - I like the wavedash underneath because I can check it easier when I'm scooting around.

My save file, with all of these settings, is in the repo root as `Tyro-Personal-TMTE-Save-File-<date>.gci`, updated at the end of each version. To start from my settings, close Dolphin, back up your own `01-TMTE-SuperSmashBros0110290334.gci` from Dolphin's `GC/USA/Card A` folder, and put mine there with that name in its place.

So hopefully that gives you a better idea of how I practice! 
Right now my favorite events are infinite mode Eggsercise and the Ledgedash training events. But I've done a ton of ledgedashing without much refresh practice, so I put a ton of effort into making the Under Fire event more fun so I could practice ledge refreshes instead of my fake double jump ones and help my edge play.

## BUGS/FEATURES TO INVESTIGATE WORKING IN T15
- slalom crouch on the target spot mode?
- Fox Upthrow Followup Practice: consider whether we need a setting for the # of frames of delay before the CPU does its CPU Behavior (right now it's as soon as it can act)
- Grabsercise add an option to make the cpu be teching and you techchase them in whatever direction they go (only once, then do standing action)
- make it so in grabs-ercise hit mode there's an option for the cpu to attack you out of hitstun.
- v-cancel practice event and overlay
- A new shield setting that isn't Infinite, but not normal either - it should be called something like "Instant Refresh." The shield should still degrade as they normally would both from being attacked and from time held up. (include in the help section for attack on shield whether the shields deteriorate due to time while in hitlag.) And the setting should be a global setting but should let you select a few frame settings for a number of frames Without Being Hit (after being hit by the player, the number of frames after hitlag ends) before the shield recharges back to full. Settings should be like Off, 0f, 15f, 30f, 60f, 90f, 120f, 150f, 180f
- more for [Crouch Cancel Training](docs/CROUCH-CANCEL-TRAINING.md): different locations (platforms, near the ledge, slopes), getup and ledge attacks, Ness's yo-yo smashes, and a setting for what the cpu does after its attack instead of shielding, like a grab or a shine. Maybe an overlay that shows you the hit trajectory better too, so you can see how it gets reduced and why it stops working.
- watched a "where are the 5 gods now" video on youtube where PPMD was talking about unclepunch and how sometimes there aren't the events you want to play. So on stream I asked him what kind of events he'd want. He was signing off for the day so it was a quick thought but they were the following (https://www.twitch.tv/ppmd/clip/StrangeScaryLegTakeNRG-SzxECPd1sGiPar_X):
    - make one for edgetrapping, where someone does like a conventional option from the ledge and you punish it. and then you could have a harder variation where they do a mixup, and you could have it be like a toggle, or you could have it toggle between options
        - this seems like it's covered by my ledgechase training, but maybe I could improve the variations on it.
    - make one where you have to start a combo and then follow up with one to two moves. 
- Powershield Powershielded Laser, past the simple version:
    - movement settings: the CPU walking, dashing or hopping around between lasers instead of standing still, and spacing presets for you
    - saved settings, so Your Side and the other OSD rows stick (Strict Powershield OSD already does)
    - skip the character select and boot straight into the match (needs new scene flow code)
    - let the CPU powershield lasers that come in while it's still letting go of its last shield (a double laser's second shot gets through now)
    - a rally counter: how many times in a row the laser came back, with a session best
    - Change Stage, and Fox as an option for you
- cpu that attacks you on ledgedash practice. it should always default to off/whatever your previously used was, and only be able to change from the menu.
- grabsercise setting to change the leniency for resetting (currently at 30 frames after they become active, maybe let user go all the way down to 0 or up to more)
- need info in the escape ics handoff event about whether you can escape while they have the nana sidetilt and if so how to do it. Maybe add a wobbling mode where they perfectly just pummel side tilt and you can practice mashing and it will show you when you've reached enough inputs to break free
- "smart" DI??
- More Escape ICs Grab handoffs: the down air and forward air regrabs, Popo alone and the cookhold. See [what the rest would take](notes/ESCAPE-EVENTS-RESEARCH.md#what-the-other-handoffs-would-take)
- punish roll event?
- MORE DOUBLES!! WHAT CAN I DO TO PRACTICE DOUBLES
- Gecko codes that match your line colors: the Threat Range Lines, Hop Peak Lines and Double Jump Height Gecko codes run in vanilla Melee, without Training Mode's settings, so they always draw the default colors. A color option for each line in their build scripts, or their color table on its own code line so you can edit its hex, would let them match the colors you picked in Global Settings.
- a doubles event where you try to shoot or get hit by a falco laser to recover
- teams shield pressure practice event?
- sdi practice where you're trying to get out of like falcon nair
- double jump sweet spot event (really good for luigi where you have to do like a reverse double jump in a specific spot)
- new objects in eggsercise. practice hitting in other spots other than on the floor
- set up the Training Lab settings to save now that we have the memory available to use. XX Actually, there are about 100 settings in Training Lab, and so that would take 100 bytes, but we only have 52 remaining. We can either start cannibalizing the event high scores or leave as is. (T11: the high-score audit freed 21 unused slots, 84 bytes, the event name colors took 32 of them and the global flags word 4, leaving 48. See [the save map](notes/SAVE-DATA-MEMORY-MAP.md#free-score-slots).)
- Similar Actionable X>Green for hitstun ending?
- change name of low laser puff practice to frozen puff (low laser?) practice
- Under Fire split high score between left and right side?? Idt you can have 2 ko high scores though. 
- Edgeguard Training Beta Changes:
    - Luigi feels like they reset a little early

- hints section of grabs-ercise where you talk about different ways you can grab like how you can shield grab (L+A) out of crouch instead of waiting out the standup animation to push Z. 
- some kind of overlay that tells you if someone has used their double jump - there's no way to tell this in game though so I feel like this one is almost too cheatery, but theoretically you can keep track of it. maybe would help people keep track of how characters have to jump to move around the stages.
- make recovery punish timers for the tech options too, similar to the ones for recoveries.

## Tyro branch changelog

This section summarizes implemented Tyro-specific changes, newest version first. Keep one concise bullet per major feature within each version, updating that bullet for related adjustments. Changes to an earlier feature may receive a new bullet in a later version. Proposed changes stay in the relevant [OSD investigation](notes/OSD-GLOBAL-SETTINGS-INVESTIGATION.md) or [Training Lab menu investigation](notes/TRAINING-LAB-MENU-INVESTIGATION.md) until implemented.

### T14 (V1.4.1T14) - *2026-12-22*

- **New events**
    - **[Home Run Contest Field Play](docs/HOME-RUN-FIELD.md)** (General Tech): free play on the Home Run Contest's field, so you can practice things like dashing to the right over and over without having to restart a lot.
        - **D-pad left** puts you at the start of the flat part (not on top of the pillar), **right** as far right as you can go before the course ends, and **down** in the center.
        - Running off either end puts you back at the last spot you picked, since the map doesn't handle going out of bounds itself.
        - The timer at the top of the screen counts up forever.
        - The camera stays steady while you dash dance instead of swinging back and forth every time you turn, which was jarring.
        - **Help** has its own menu, with the parts of a dash, max dash dancing and pivot fsmashes.
        - **Player Character** at the top of the start menu switches characters without going back to the character select. It's right on the menu instead of in its own submenu, since there's no CPU or stage to switch.
        - **Show Max Dash Dance** lets the CPU take over your character and do a perfect max dash dance down the field until you turn it off, so you can see what it's supposed to look like: forward until the last frame before they'd run, back for 1 frame, then forward again. A controller on the right shows its stick. That's [simulated for every character](docs/HOME-RUN-FIELD.md#show-max-dash-dance) to be the fastest way to go without running.
        - **[Dash Forward Fuse](docs/HOME-RUN-FIELD.md#dash-forward-fuse)** (saved, Off by default) is a fuse under you for the whole length of your character's dash, so you can see the timing. Cyan is the perfect frame to start dashing back, and the green, yellow and red around it match the Dash Forward OSD.
        - **OSDs** (saved, Off by default) picks which set you want up, like Slalom's:
            - **[Max Dash Dance](docs/HOME-RUN-FIELD.md#max-dash-dance)**: dash, dash back, then dash forward again to see how many frames you dashed each way. Dash Forward is cyan at your character's longest dash before they'd run (Fox's is 11f, Marth's 15f), and Dash Back is cyan at 1f, the shortest there is, with looser colors after that (green to 3f, yellow to 6f).
            - **[Pivot Fsmash](docs/HOME-RUN-FIELD.md#pivot-fsmash)**: whether you hit the 1 frame you can pivot fsmash on, or how early or late you were and what came out instead. It also shows how long you held the stick back, since letting go after 1f gives you extra time with the C-stick.
    - **[Crouch Cancel Training](docs/CROUCH-CANCEL-TRAINING.md)** (General Tech): the CPU hits you with any jab, tilt, smash, dash attack, aerial, special or projectile at the last percent you can crouch cancel it, and you punish before it can shield. It L-cancels every aerial. Moves that hit several times, like drills and rapid jabs, are one row with the last percent you're still standing after the whole thing, except Peach's and Sheik's down smashes, which have one for the first hit and one for the last. It shows the first thing you did after the hit and how many frames it took you, then how early or late the punish was, so you can tell a slow reaction from a slow punish.
        - **Move Selection Table** (saved) lists every hit the CPU's character has, tippers and weak hits included, with the percents they work to against yours: with good DI, with bad DI, and the last one that only knocks you down. You're always spaced so that exact hit connects. The ones that can't be done are grayed out and say why, like a move that goes over your crouch.
        - **Percent** (saved) is Last Standing or Last Knockdown, where you tech and then punish.
        - **D-pad left/right** switches your side, and **up/down** changes your percent so you can see how things work differently for yourself.
        - It proves you got the punish: how many frames you had to spare before the CPU could shield, or how late you were. It also shows whether you were crouching, how far off straight down your stick was, and your C-stick.
    - **[Meteor Cancel Training](docs/METEOR-CANCEL-TRAINING.md)** (General Tech): you're out off the side of the stage, the CPU hits you down with a meteor smash, and you cancel it with a double jump or an up-B and make it back. Only the 19 CPUs that have one can be picked.
        - It shows the frame you jumped or up-B'd on: 1f is cyan, 2f is green and later is yellow. Red is a failure, like how many frames too early you were, which locks you out of it for 40 frames. You can cancel from the 8th frame after the hit's freeze, whatever hits you.
        - The hit's damage and hitlag are at the top, so you know how long you'll be frozen before you have to press.
        - **Game Speed** slows it down like Techchase's, so you can learn the timing.
        - **Move** (saved) picks which of the CPU's meteors hits you, like Donkey Kong's forward air, down air or Headbutt.
        - **D-pad left/right** switches your side, and **up/down** changes your percent, since you fall faster at higher ones. It never changes when you can first cancel.
    - **[Edge Cancel Training](docs/EDGE-CANCEL-TRAINING.md)** (General Tech): land close enough to an edge that you slide off it, which skips the rest of the landing lag. It works for every character's aerials and wavelands. Dots on the floor show where to land at the speed you're going, and a gold ! marks your **Target Edge** (saved), which you go for again and again until you pick another one or set it to Random.
        - The dots reach farther the faster you go, since your speed decides how close you have to be. Cyan ones save the most frames, green one less and yellow the rest.
        - It tells you how many frames you saved, or how far off you were and how many frames early.
        - A teeter counts too, since it kills all of the lag. If you're facing the edge you have to hold toward it to slide off, so an arrow comes up when you are.
        - **Mode** (saved): Reset picks a platform and side and puts you back after each try, and Free Play lets you go anywhere.
        - **Help** has how to turn around from a teeter and air dodge to the ledge, so you can grab it more quickly. That's 9 to 15 frames at best, and the event times yours from the landing.
    - **[Jab Reset Training](docs/JAB-RESET-TRAINING.md)** (General Tech): you're lying down, the CPU jabs you, and you DI up to get out of the reset without a regular getup.
        - It tells you which frame you pushed up on, or how many frames early or late you were. You have to push while the jab has you frozen, which is only frames 1 to 3 for Fox's.
        - **Jab Timer** (saved) counts down to the jab over the CPU's head, so you can learn just the input instead of also having to react.
        - **Game Speed** slows it down like Techchase's.
        - **Holding up early** counts as buffered, and the CPU jabs you anyway. The bounce when you hit the floor ignores the stick, so you can hold up through it, but you only get the ASDI, which needs a higher percent (67% instead of 30% for Fox against Fox).
        - **Knockdown** (saved): start lying down, or have a CPU Fox do Thunders combo on your Fox or Falco, where he shines you down, wavedashes in and jabs.
        - It starts you at a percent where a push works, since Fox, Falco and Captain Falcon can be too low to get out. **D-pad up/down** changes it, and **left/right** switches sides.
        - Only CPUs whose jab hits your character lying down can be picked in the menu, since a lot of jabs go right over.
    - **[Juggle Training](docs/JUGGLE-TRAINING.md)** (General Tech): the CPU falls from the top of the screen and you keep hitting it back up while it mixes up how it gets down. This was one of PPMD's ideas for events he'd want.
        - It comes down with an aerial, an air dodge, a double jump or nothing, with different fast fall timings and drifts. Each one has an On/Off.
        - It picks before it knows what you're doing instead of reacting to you, so its aerials have enough time to start up and come out as it reaches you.
        - You can keep going until it's KO'd, grabs the ledge, goes below the stage, or lands and can act again. Platforms count as landing.
        - It's endless with a timer counting up, and it shows your hits, your average hits per attempt, your best and your KOs.
        - **CPU Percent Min/Max**, **Start Distance** and **CPU DI** are in the menu too, and everything's saved.
    - **[Fox Upthrow Followup Practice](docs/FOX-UPTHROW-FOLLOWUPS.md)** (Character-specific Tech): the CPU stands next to your Fox, you up throw it and go for a followup, and then its percent goes up by one. The next throw is ready soon after the CPU could act, or sooner if it lands or dies.
        - **Start Percent**, **End Percent** and **Repeat** (how many throws at each percent) pick the range, from 0% up to 200% or with no end.
        - **Start at First True Upair** (saved, off to start) skips the early percents where even a perfect up air doesn't have time to land before the CPU can act.
        - **End at Last Followup** (saved) ends the range at the first percent where a perfect full hop, double jump up air can't hit in time anymore, instead of going on forever. That's simulated for [every character](notes/FOX-UPTHROW-FOLLOWUPS.md).
        - **CPU DI** is a set angle, no DI to start, or Random for when you want to challenge yourself. The **DI Display** (saved) shows the angle it'll DI your next throw at the top of the screen, before you grab, in a small see-through half of the stick's gate.
        - **CPU Behavior** (saved) is what the CPU does as soon as it can act: nothing, a jump, an air dodge, any aerial, its down B or its up B.
        - **CPU Platform Tech** (saved) is what the CPU does when it lands on a platform over you: tech in place, left or right, miss the tech, miss it and get up with an attack, or a mix of them all. The throw used to reset as soon as it landed, and now it goes on until the CPU can act again, so you can go up there for the punish.
        - The **Event OSDs** (saved) have the DI and **CPU Actionable** (how many frames you have at this percent before the CPU can act) on top, and a table under them that compares **Your Attempt** to the **Simulated Best Upair**, a [simulated perfect up air](notes/FOX-UPTHROW-FASTEST-UP-AIR.md) for that percent and DI. Its columns are **Jump/Attack** (your jump, or an up tilt, up smash or any other attack on the ground), **Double Jump**, **Upair Start** and **Connected**, and every frame counts from the end of the up throw, so you can follow your progress and see where you're losing time. Your colors go by how far off the best one you were, and Connected is blue before the CPU can act. It's the up air's strong second hit that counts, so if only the first one lands it says Weak. It also tells you if you tried to jump too early, before the throw was over.
        - **Show Best Uair** lets the CPU take over your Fox and show you its perfect up air on each percent, so you can see what you could've tightened up. A controller on the right shows what it's pressing, the same one as the Training Lab's Input Display. [Here it is on Jigglypuff at 24%](notes/fox-uthrow/jigglypuff-24-best-up-air.mp4).
        - **Upthrow Overlay** (saved) tells you when your up throw's over, since not everyone has Actionable Yellow>Green on. Fox is yellow for the last 4 frames and then green when you can act, and a fuse under him burns down to that frame. **Help** has how long the throw lasts: it goes by the weight of who you throw, and never their percent.
        - **Upair Overlay** (saved) tells you when to start your up air. It goes by the jump you did, however late it was, so you're always learning the timing after takeoff: Fox bursts magenta on the first frame that an up air would land its strong hit, and fades the longer you take. A fuse under him burns down to that frame and then through the up air's hits, which is easiest to see while Show Best Uair plays.
        - **Double Jump Height** (saved) is the line where your double jump would peak. It's on to start, and turning it off here hides it in this event even if the global one is on.
        - **Suppress Global OSDs** (saved) hides the global ones during this event.
        - **D-pad down** starts over from the first percent, and **left/right** cycles through the positions. **Holding up and pressing left/right** turns the DI angle, and takes it off Random.
        - The timer and how many followups you've landed are in the bottom left. A hit or a regrab counts.

- **Globals and all events**
    - **Recovery Punish Timing** is out of beta, so its name drops the (Beta), and it grew from Fox's up-B to every character's recoveries ([their frames](docs/RECOVERY-PUNISH-TIMING.md#the-moves)). New:
        - Fox's up-B flight and both his and Falco's side-Bs, plus Falco's up-B, which is green while he charges since his has no fire that hits.
        - Sheik's, Zelda's and Mewtwo's up-Bs, with one fuse from startup through vanishing to the end, so you know when they come back.
        - The up-Bs of Mario, Dr. Mario, Luigi, Marth, Roy, Samus, Mr. Game & Watch, Bowser, Donkey Kong, Link, Young Link, Captain Falcon and Ganondorf. Falcon's and Ganondorf's grab counts as hitting you back.
        - Peach's up-B, until she can put the parasol down. The parasol hits as it opens, so there's a second magenta window at the end.
        - Ness's PK Thunder 2. He's green without a fuse while he steers the thunder, since there's no telling when it ends.
        - Pikachu's and Pichu's up-Bs. The fuse goes back to the zip if they zip again. Pichu's never hits, so it's green the whole way.
        - Kirby's up-B: a fuse for the rise and one for the landing. He's green without one while he drops, since that lasts until he lands.
        - The Ice Climbers' up-B: each has their own fuse. Popo is green the whole time. Nana is cyan while he winds up, then magenta while she's thrown.
        - The side-Bs of Marth, Roy (first hit only), Jigglypuff, Donkey Kong, Mario, Dr. Mario and Kirby, only in the air, since on the ground they're ordinary attacks and would flash all through neutral.
        - Luigi's, Pikachu's and Pichu's side-Bs: green while they charge, then a fuse from the launch, Luigi's misfires included, and one for the landing.
        - The Ice Climbers' side-B, together or Popo alone, with green gaps between the later swings, since those are slow enough to hit them in.
        - Jigglypuff's Rollout: magenta while the roll can hit you. It goes green when she's rolling too slowly to, since the game turns the hitbox off.
        - Captain Falcon's and Ganondorf's side-B in the air: magenta while touching you would set off the punch, and the punch gets a fuse of its own.
        - Peach's side-B: magenta while touching you would set off the explosion, and a fuse of its own once it does.
        - Yoshi's side-B: magenta while the egg rolls or bounces, then a fuse for the ending.
        - Everyone's air dodge, on and off the stage: green for its startup, cyan while it can't be hit, then green for its endlag, since you can punish both ends. Landing ends the fuse with the air dodge, so a wavedash only flashes it.
        - Yoshi's double jump: cyan for as long as he's in it, since that's how long his armor lasts.
        - The down-Bs that recover, in the air: Mario's, Dr. Mario's, Luigi's, Captain Falcon's and Ganondorf's. Falcon's and Ganondorf's landing gets a fuse of its own, since it hits too.
        - Samus's, Link's and Young Link's grapples off the stage, with a fuse for how long they can hang once they latch on. It's not infinite: after 3 seconds they drop into a tumble.
        - Everyone's getups, attacks, rolls and jumps from the ledge ([their frames](docs/RECOVERY-PUNISH-TIMING.md#ledge-options)), so you can see how long each one lasts and when you can hit it: cyan while it can't be hit, magenta while a getup attack hits, then green until they can act. The slow ones from 100% have their own timing.
        - Everyone's throws ([their frames](docs/RECOVERY-PUNISH-TIMING.md#throws)): a fuse from the throw's first frame to the first one they can act on, instead of just the time they're invincible. Cyan while they can't be hit, magenta while the throw itself would hit you, and green while you can hit them. How long most of them last goes by the weight of who's thrown. There's no color over the character, since throws happen all the time.
        - **Invincibility fuse** for every character: a cyan fuse over them burns down the ledge or respawn invincibility they have left. If they use a recovery move partway through, it lines up above that move's fuse, so you can see where in the move they can be hit again. Edgeguard Training's row for it is no longer greyed out without a Fox. Respawn invincibility burns through it twice and stays full the first time, so you can tell there's still more.
        - **Cyan** means they can't be hit: a Fox who's still invincible as he charges his up-B is cyan instead of untinted. Green is still safe to hit, and magenta still hits you back. The [Fox Up-B Fuse](slippi-gecko-codes/fox-up-b-fuse/README.md) Gecko code does the same.
        - **[Recovery Punish Timing](slippi-gecko-codes/recovery-punish-timing/README.md)** is a new Gecko code with all of it, which replaces the Fox Up-B Fuse.
    - **[Smash Attack Timing](docs/SMASH-ATTACK-TIMING.md)** (saved): Recovery Punish Timing's fuse for every character's smash attacks, so you can learn when they hit and how long you have to punish them. They're green while you can hit them and magenta while they'd hit you, and the fuse over them ends on the first frame they can act. Charging holds the fuse. It's a new [Gecko code](slippi-gecko-codes/smash-attack-timing/README.md) too, which works alongside the recovery one.
    - **[Timing Fuses Only](slippi-gecko-codes/timing-fuses-only/README.md)** is a new Gecko code with just the timers for recoveries, ledge options, throws, smash attacks and invincibility, and no color over the character, since all those flashes of color are overwhelming when I'm playing. It replaces Recovery Punish Timing and Smash Attack Timing.
    - **[Fox Upthrow Fuse](slippi-gecko-codes/fox-upthrow-fuse/README.md)** is a new Gecko code: Fox Upthrow Followup Practice's fuse under Fox for his whole up throw, so you know when to jump for the up air on Slippi too. It's yellow for the last 4 frames, and longer on heavier characters.
    - **[Boost Grab Overlay](docs/BOOST-GRAB-OVERLAY.md)** (saved): everyone flashes by which frame they boost grabbed on, so you can see yours without reading an OSD: 1f (the worst one) is yellow, 2f green and 3f cyan. Too late flashes the dash attack red, like Run Turnaround. Too early flashes red too, but on a dash grab, since pressing shield first never gets you the dash attack. It's a new [Gecko code](slippi-gecko-codes/boost-grab-overlay/README.md) too.
    - **[Run Turnaround](slippi-gecko-codes/run-turnaround/README.md)** is a new Gecko code: everyone flashes red while they turn a run around, like the global setting, which didn't have one.
    - **[Translucent Ready GO](slippi-gecko-codes/translucent-ready-go/README.md)** is a new Gecko code that makes the Ready and GO! at the start of a match 50% see-through instead of opaque, so you can see the characters and platforms behind them.
    - **[Powershield Bubble](docs/POWERSHIELD-TRAINING.md#on-everywhere)** (Off or a color, saved) is a global setting now, so you can keep seeing where a powershield would reflect outside the powershield events too. Every human player gets the dotted circle, on any stage. It shares its color with the row in both powershield events, which still start on Gray when the global one is Off.
    - **[Edge Cancel Overlay](docs/EDGE-CANCEL-TRAINING.md#on-in-any-match)** (saved): Edge Cancel Training's dots in any match on the legal stages, so you can keep seeing where to land to slide off an edge outside the event. Every human player gets theirs, for their speed and last aerial, at every edge. It's a new [Gecko code](slippi-gecko-codes/edge-cancel-overlay/README.md) too, one for every character.
    - **[Double Jump Height (You)](docs/JUMP-LINES.md#double-jump-height-you-in-any-match)** (saved): the line where your double jump would peak, in any match, since only Target Practice, Grabs-ercise and the Gecko code had it. It's beside its color on the Line Colors & Threat Lines page.
    - **Global Guide Lines** is a new menu in Training Lab's Global Settings, with the Edge Cancel Overlay, Double Jump Height (You), the three Threat Lines settings, Hop Peak Lines (You) and Recovery Sweetspots. All but the first two were supposed to be in the Lab already, but no menu listed them.
    - **Knockback Trajectory** puts a little circle around a ledge the character would grab on the way, instead of an X, so you can tell when a hit sends them to the ledge. A launched character can only grab one once hitstun and its launch animation are both over, so a lot of lines that go right past a ledge don't get one ([when they can](docs/KNOCKBACK-TRAJECTORY.md#grabbing-a-ledge)). The [Gecko code](slippi-gecko-codes/knockback-trajectory/README.md) does the same.
    - **[Recovery Sweetspots](docs/RECOVERY-SWEETSPOTS.md)** (Off / You / Everyone, saved) replaces **Up-B Overlay (You)**: it shows where to start every recovery from to grab the ledge, not just the up-B, for all 26 characters. Your side-B, double jump (with the dots at the ledge that your Double Jump Height line lines up with), air dodge, grapple and mashed down-B each get their own shape, all in shades of one color, so it's still clear whose is whose with two characters' on. Yours are always blue and your opponents' are red, whatever port you're on, since your own in port 1's red was too glaring.
        - **Everyone** draws whoever's in the match, CPUs too.
        - **Air Dodge Lines** is a new row on the Line Colors & Threat Lines page for picking the air dodge line's color (Auto unless you change it, the shade that goes with your other marks, saved). Edgeguard Training's Player Recovery Sweetspots use it too.
        - The [Gecko codes](slippi-gecko-codes/recovery-sweetspots/README.md) come in two versions, one for whoever's on screen and one for each character, with the same blue for yours and red for opponents'. They replace the Up-B Overlay codes, except for the B0XX ones.
        - Donkey Kong, Bowser, Link, Young Link, Ness and a solo Popo get an up-B mark now, which they never had.
        - Pikachu and Pichu get [a second line](docs/RECOVERY-SWEETSPOTS.md#both-zips) for how far away both zips can sweetspot the ledge from, like the deepest you can recover with a narrow zip up toward it and then one straight up. The ring only shows how far the first zip gets you. It's in Edgeguard Training and Up-B Sweetspot too.
        - Fox and Falco get [triangles for platform edge cancels](docs/RECOVERY-SWEETSPOTS.md#platform-edge-cancels) on the legal stages: start a side-B from inside one to land on the platform and slide off its edge. There's nothing on the platforms themselves, since lines all over them weren't helpful.
        - Fox and Falco also get [the farthest up-B that makes the ledge](docs/RECOVERY-SWEETSPOTS.md#the-farthest-up-b), a dot with an arrow for the angle, since aiming a little up gets you farther than going straight at it. [A line of tiny Xs along the bottom](docs/RECOVERY-SWEETSPOTS.md#where-up-b-kills-you), with big ones filling in under it, is where it's too late to up-B, because you sink into the blast zone as you charge. It's a little higher than where you'd die, since the camera follows your feet down and Xs only that tall came on screen after you'd already pressed. The Gecko codes have all of these too.
        - Fox gets [another arrow just on Yoshi's Story](docs/RECOVERY-SWEETSPOTS.md#from-straight-below-on-yoshis-story), right above the Xs and beside the wall: the angle that rides the wall up to sweetspot the ledge when you've fallen straight down from it, since you can't sweetspot by going straight up on that stage.
        - Mario's, Dr. Mario's, Luigi's, Marth's, Roy's, Peach's, Kirby's and Samus's up-B marks moved, by up to 10 units, in Edgeguard Training and Up-B Sweetspot too. They counted on rise those up-Bs don't get in the air, so some were too low to make it.
    - **Threat Range Lines** have a **[wavedash drift](docs/THREAT-RANGE-LINES.md#the-distances)** line now, since the wavedash one stops where you can act, but slidey characters keep going well past that and whatever they do next carries the slide with it. It's a fainter yellow line from the end of the wavedash's to where you'd stop sliding, right under the other lines. Luigi goes 57 units farther and the Ice Climbers 33, when Fox only goes 10.
        - **Wavedash Drift Lines** (its color) and **Threat Wavedash Drift** (On/Off) are under the wavedash's rows on the Line Colors & Threat Lines page, saved.
        - The [Gecko codes](slippi-gecko-codes/threat-range-lines/README.md) draw it too, with a new one for just the drift. There are 28 now, and still only one can be enabled at a time.
    - **Up-B overlays stay still**: Fox's and Falco's ring doesn't shift with their knockback anymore, in Up-B Sweetspot, Edgeguard Training and Recovery Sweetspots, because it was just too distracting and the knockback never lasts long enough for it to matter.
    - **[Widescreen 16:9 Zoomed Out](slippi-gecko-codes/widescreen-zoomed-out/README.md)** has a 65% Gecko code now, between 50% and 75%, since 50% isn't enough to see the blast zones the way I want.
    - **[Widescreen 16:9 Recovery Zoom](slippi-gecko-codes/widescreen-recovery-zoom/README.md)** has three new Gecko codes: 0%, 10% or 20% zoomed out while everyone's on the stage, and further while anyone's offstage or up by the top, until you can see them and the blast zones by them, on all six legal stages. It zooms out once for a whole recovery and eases back in after, and starts early and goes slowly for someone launched to the ceiling, since switching back and forth and rushing up were jarring. Even 65% cut off Fox at the bottom of Battlefield, and zooming out more all the time makes everyone tiny.
    - **[Camera View Tyro Customized Widescreen Zoom](slippi-gecko-codes/camera-view-tyro-customized-widescreen-zoom/README.md)** has three new Gecko codes (0%, 10% and 20%), since Recovery Zoom zooms out until you see nearly the whole stage. On the ledge it zooms out upward, keeping the floor level on the screen so you don't lose track of whoever's on the stage as someone goes to the ledge and gets back up. When you're fighting close by the ledge it stays in on the two of you at first and eases out, so it doesn't feel like it's being pulled away. Further off or deeper it goes out to the bottom corner of the blast zone and no further. The stage up to its top platform (or where one would be) is in view for those once it has, and the camera faces the stage straight on instead of twisting to the side, which made the blast zones look diagonal. When someone's knocked up high it goes to the top with the bottom staying by the stage. The rest of the time it's the game's own camera.
    - **Slippi replays** with the overlay codes on play back again. They froze or crashed partway, because Slippi saves the codes into the replay after they've pointed their data at where they were in that match. All of the codes that did that have a new version, so paste those again, and [scripts/fix_replays.py](scripts/fix_replays.py) makes fixed copies of old replays.
    - **[Techchase Distances](slippi-gecko-codes/techchase-distances/README.md)** has a second Gecko code to try, Opaque Line, with the line, ticks and ^ or v in solid orange. The getup attack is still see-through, but the line goes over it so it doesn't get tinted.
    - **[Powershield Bubble](slippi-gecko-codes/powershield-bubble/README.md)** has a second Gecko code too, Translucent, with the same circle see-through so it stands out less.
    - **Fixed a rare crash** that could happen in any event, seemingly at random. The game's own interrupts could overwrite where a function returns to, if they came in the middle of certain ones (Act OoWait's was one of them). It showed up while I had the CPU doing hundreds of up airs.

- **Event changes**
    - **Edgeguard Training**
        - **Pikachu and Pichu CPUs** ([how they recover](notes/EDGEGUARD-NEW-CHARACTERS.md#pikachu)), with an On/Off for Double Jump, Skull Bash and each way they can zip to the ledge: over it and back down, from under it, with one zip, or with two and a fall, or onto the stage. They pick a different angle every time, since what makes them hard to edgeguard is all the ways they can snap to it. The two share their options.
        - **Ganondorf, Roy and Mario CPUs**, who recover like Captain Falcon, Marth and Dr. Mario, with their own moves' reach. They have the same options under their own moves' names, and share what you turn on with the one they're like.
        - **Mr. Game & Watch CPU**, who up-Bs from as far as 84 under the ledge and comes down to the ledge or the stage, so you have to watch where he's going. Off to start are Fire Early (from above the ledge, onto the stage), Oil Panic Stall (it stops his fall and throws off your timing) and Air Dodge to Ledge.
        - **Zelda and Mewtwo CPUs**, who vanish to the ledge, onto the stage or high over it, with an On/Off for each, so you practice covering where they come back. You can hit Zelda for the 32 frames before she vanishes, but Mewtwo's gone in 7. They can stop right at the ledge, since how far they go depends on the stick. **Z** on the character select picks Zelda instead of Sheik.
        - **Donkey Kong CPU**, whose up-B hardly rises but comes in from as far as 114 out, so you practice stopping a long, flat recovery that's hitting you most of the way. Off to start are Spinning Kong Early (from above the ledge, onto the stage), Headbutt Stall (it stops his fall and throws off your timing) and Air Dodge to Ledge.
        - **Link and Young Link CPUs**, who tether to the side of the stage from up to 67 and 48 out, hang there for a random time and pull themselves up, so you practice hitting them on the wall or as they hop up it. Up close and from under the ledge they have Spin Attack. Off to start are Spin Attack Early (from above the ledge, onto the stage) and Air Dodge to Ledge. They share their saved options.
        - **Bowser CPU**, whose up-B hits nearly the whole way and goes as far as the drift he takes into it, so knocking him away from the stage early is what stops him. Off to start are Fortress Early (from above the ledge, onto the stage), Bowser Bomb to Ledge (it hangs in the air, then drops straight to the ledge, so you have to time your hit) and Air Dodge to Ledge.
        - **Kirby CPU**, who jumps up to five times like Jigglypuff, high to land on the stage or low to grab the ledge. On about 3 in 10 attempts he saves his jumps and drops under the ledge for Final Cutter instead, so you can't just wait for him to run out of jumps. Off to start are Final Cutter Early (from above the ledge, onto the stage) and Air Dodge to Ledge.
        - **Ness CPU**, who steers PK Thunder around into himself and flies to the ledge or onto the stage, from up to 75 under and about 90 out. He takes a different loop each time, so watch which side the thunder hits him from. He hardly moves for the 50 to 65 frames before it does, and that's when to hit him. PK Thunder to Ledge, PK Thunder to Stage and Double Jump each have an On/Off, and Air Dodge to Ledge is Off to start.
        - **Player** and **CPU Recovery Sweetspots** replace the Up-B Overlay rows: they mark where to start every recovery from, not just the up-B, for every character, so neither is greyed out anymore. Yours are shades of blue and the CPU's shades of red, so you can see where it has to get to. An On from before still counts.
        - **CPUs make it back more often**, and mostly only die from where nothing you have checked reaches, since they were killing themselves before you could edgeguard them. Most of them started their up-B too late or from too far down. This goes for the Training Lab's recovering CPUs too.
            - Fox, Falco and Sheik up-B'd down instead of up when they were far out from the right ledge, and every CPU drifted a little slower toward it. Now both ledges work the same.
            - Sheik goes by the stage's real walls, since she'd get stuck under a lip she thought she'd slide past.
            - Luigi flicks his Green Missile and doesn't charge it, since he falls the whole time he charges and it got him killed.
            - Yoshi's Air Dodge to Ledge happens more, since he hardly ever used it.
            - Captain Falcon only drifts back or fast falls when he can still make it.
            - Captain Falcon's and Peach's up-Bs from close to the ledge don't turn them around anymore, since they couldn't grab the ledge facing away from it.
            - Marth drifts in as his up-B comes down, since he used to just drop, and he counts on how fast he's already moving when he picks when to go.
            - Dr. Mario only Cape Stalls with the height to spare, since it drops him farther than he counted on.
            - CPUs right by the ledge just fall and grab it instead of using their last up-B there, which could put them under the stage. They still up-B if you're on the ledge.
            - Samus hangs on her grapple for a random time before she reels in, since she can be hit the whole time and never gave you the chance.
        - **What you hit them out of**: with Recovery Punish Timing On, a hit shows the move, its frame and whether it was open, like "Firefox Charge, Frame 36: open", so you know if you timed it or got lucky. Trades and hits you take show too.
        - **Air Dodge to Ledge** is a new recovery row (Off to start) for every CPU but Yoshi, who already had it. On some attempts they air dodge straight in to the ledge, or up to it from under, after their double jump or by tapping out of tumble, since people recover like that and you need to practice waiting it out.
        - **More ways straight to the ledge**, since CPUs nearly always finished with an up-B, so that's all you got to practice stopping:
            - With Double Jump on, Fox, Falco, Sheik, Captain Falcon, Ganondorf, Marth, Roy, Luigi, Mario, Dr. Mario, Samus, Mr. Game & Watch, Zelda, Mewtwo, Donkey Kong, Link, Young Link, Bowser, Ness, Pikachu and Pichu sometimes save it for as low as it still grabs the ledge and jump right to it, with their up-B still left.
            - **Raptor Boost** is a new Captain Falcon row (Off to start): he side-Bs to the ledge from high up, about 60 to 70 out. Ganondorf has it too, as Gerudo Dragon, from 54 to 64.
            - Samus doesn't miss her grapple anymore, so it stops killing her. Her chain curves down as she falls, so it runs out sooner than it looks like it should, and now she knows how far it really goes. She doesn't shoot over the ledge either, or at Battlefield's underside, which it can't hold onto.
            - Popo Belays from as low as Nana can still pull him up from, instead of giving up under 66.
            - Mario and Dr. Mario take their tornadoes right to the ledge, instead of always lining up an up-B after it.
        - **Sweetspot** is a new Knockback Height: the CPU comes out of hitstun right where one of its checked recoveries can just make the ledge, and goes right away. That way you can practice hitting the same windows over and over, instead of waiting for it to drift down to where it has to go ([where each one goes from](notes/EDGEGUARD-KNOCKBACK.md#sweetspot)). Knockback Distance still sets how far out.
        - **Fox Shine** is a new Knockback Distance: the CPU gets knocked off the edge as if Fox just shined it, so you can practice punishing that distance in particular. You start in the waveland after the shine, sliding to the ledge, with the CPU already as far out as it would be by then, since you'd never still be in shine at that point. It uses the real shine's knockback, which goes by weight, so every character ends up where it would in a match. Falco only makes it back from there with his Double Jump On.
        - A **Knockback Trajectory** row, the same global setting, so you can see the hitstun: the line is magenta until the CPU can act, then red.

    - **Escape ICs Grab** ([the research](notes/ESCAPE-EVENTS-RESEARCH.md#where-a-regrab-has-to-stand-t14))
        - Three new **Handoffs**, since Down Throw was the only one you could practice getting out of:
            - **Back Throw**: Nana waits behind Popo and regrabs his back throw. It lets go in half the time a down throw does.
            - **Wavedash** ("pitching"): Popo back throws and Nana wavedashes back to grab you coming down. She has to guess your DI, so mixing it up can get you out. If she can't reach your character that way, she does Back Throw's regrab.
            - **Ledge**: they grab you by the ledge, where Nana always throws toward it, so Popo keeps regrabbing until they run out of stage and throw you off.
        - **Down Throw**'s regrabs come from the right spot now. Nana stood on top of Popo, where DIing away could get some characters (like Marth and Mario) out of a perfect regrab, so now she dashes past him and grabs you from in front.
        - Popo regrabs Nana's forward throw too, not just her down throw, so chains last longer.
        - The **Escape DI** arrow covers the new throws, and points up and in on a throw off the ledge.

    - **Ledgechase Training** ([what's next](notes/LEDGECHASE-TODO.md))
        - **Attacks from a ledge hop** are timed like a player's now, so they hit around when the CPU lands next to you, not the same every time, and it L-cancels them. Marth, Roy, Link, Samus and Zelda never attacked from one before, since their jumps barely get over the ledge.
        - **Yoshi, Ness, Peach and Mewtwo double jump cancel** their ledge hop attacks, so they land on the stage with the aerial instead of rising way over it first. Yoshi and Mewtwo also don't fly under the stage and die anymore.
        - Jigglypuff's ledge hop **Back Air** hits toward the stage now instead of away from it, then she goes back to the ledge with Sing, another jump, or both, like a planking Puff.
        - A CPU that takes the ledge back picks another ledge option, until you hit it or it's on stage. It used to hang there until the attempt reset. **Max Refreshes** (saved), in Ledge Setup, is how many times it can before it has to come onto the stage, so it doesn't stall forever.
        - **Ledge Options** (saved): every character has its own list of On/Off options from the ledge now, like Edgeguard's Recovery Options, so you can practice against what each character really does. A new **Character Options Chance** in Ledge Option Chances is how often the CPU picks one, and the **Character Options Only** preset is nothing else. They're each character's ledge hop attacks, plus Jigglypuff's planking, Fox's and Falco's ledgedash shine, up-B stall and side-B onto the stage, and Marth's ledgedash grab and forward air and his side-B and up-B stalls. Everyone else has the ledge hop aerials they'd really use and a stall that takes the ledge back, like Sheik's up-B, or a ledgedash grab.
        - **Side platform options:** Fox and Falco can double jump from the ledge up to the side platform with a neutral air, or drop back through it with an aerial or a low laser, and Jigglypuff can drop through with an aerial. Each only does it on a stage where it really makes it, like Yoshi's.
        - **Jigglypuff's planking**, since it's hard to know how to punish without practicing it: she takes the ledge back with no attack, a forward air or a back air, does a forward air that retreats out toward the blast zone before she falls back to the ledge, Pounds onto the stage, or jumps twice so her aerial comes out late. The new **Planking** preset picks only what goes back to the ledge.
        - **Ledge Dash** isn't experimental anymore: every character has its own timings, picked at random, instead of waiting until it was clear of the ledge. Most come out invincible now, like a real one.
        - Fox's and Falco's **ledge hop double lasers** look more natural, and Falco gets both out now. He used to land before the second one.
        - **Double Laser Height** (saved), in Ledge Setup, is how high they shoot them: Both Low, First Mid, First High or Random.
        - **Change Stage** has all six legal stages, since the ledges and platforms are different on each. It still starts on Final Destination.
        - **Side Platform** is a new Player Distance that starts you on the platform by the CPU's ledge.
        - A **Recovery Punish Timing** row, the same global setting. With it On, hitting the CPU also shows what you hit it out of, on what frame, and how long it had been open, so you know if you could've gone sooner.

    - **Ledgedash Training**
        - Moving off the **Pop Egg in GALINT** Success Criteria turns Enable Eggs back off. Just passing through it in the list used to leave the eggs stuck on. If you'd turned them on yourself, they stay on.

    - **Powershield Training** ([the numbers](docs/POWERSHIELD-TRAINING.md#every-other-projectile))
        - **Every other projectile you can powershield back**, since you run into a lot more than Falco's lasers and Samus's missiles: Fox's laser, Mario's and Luigi's fireballs, Dr. Mario's pills, Pikachu's and Pichu's Thunder Jolts, Sheik's needles, Samus's Charge Shot, Mewtwo's Shadow Ball, the Links' bombs, boomerangs and arrows, Ness's PK Fire, the Ice Climbers' ice, Mr. Game & Watch's Chef, Yoshi's eggs, and Peach's turnips, Bob-ombs and Beam Swords. Pick the CPU on the character select or in **Change Characters**.
        - **A menu for each CPU**, so you only see the rows it uses: **Shot** (the Links and Samus), **From** (a short hop or the ground), **Charge** (Charge Shot, Shadow Ball and arrows), **Needles** (1 or 6), **Turnip** (Normal, Dot Eyes, Stitch, Bob-omb or Beam Sword) and **Throw** (Hard, like the C-stick's, or Soft). They're all saved, and most have a Random.
        - **Approach + Attack** is a new Movement for Falco, for when he's close enough that his laser is real pressure. Once one hits you or your shield, he mixes in a dair, and shines if it connects. A powershield keeps him out.
        - **Powershield Followups** (Off, 4f, 8f or 16f) lets you punish the CPU after you powershield its shot back into it, since CPU Vulnerability only let you see the stun. It's how many frames past the stun your hits and grabs still work, and each hit starts it over so you can combo. It needs CPU Vulnerability on.
        - The CPU starts as close as its shot needs, and walks up or turns around to follow you, since most of them don't reach across the stage like a laser.

    - **Target Practice**
        - **[Samus](docs/TARGET-PRACTICE.md#samus)** is playable, with targets at her own shots' heights instead of the lasers'. **Target Heights (Samus)** (saved) picks Super Missiles, full Charge Shots or Both, and unless it's just missiles her Charge Shot is always charged, so you can practice the heights over and over without having to charge.

    - **Up-B Sweetspot**
        - **Wallriding for Fox and Falco**: ticks beside the stage's wall have the angle to hold from each height to ride it up to the ledge. Fox needs it on Yoshi's Story, since his spot straight below the ledge is under the blast zone. While you charge, the lines and Held / Need go up the wall too. They follow B0XX Angles, and only show where the stage's underside won't stop you.
        - **Pikachu's and Pichu's white line bends** when it takes [both zips](docs/RECOVERY-SWEETSPOTS.md#aiming-both-zips) to reach the ledge. It went straight there, twice as long as a zip, which is the only path that can never work, since the second zip can't go the same way as the first. Now it shows a first zip and a second that really make it. Once the first is out it shows where to aim the second from where you ended up, and Held / Need goes by whichever zip you're aiming.
        - **Help** is its own menu now, with what a wall does to your up-B and how to aim both zips.

- **Program changes**
    - The save record is now version 35, which gives 32 more bytes to settings (mostly the new CPUs' rows, 12 for Ledgechase's and 8 for Powershield Training's), and older saves update on their own. A T13 or earlier build can't read it afterward, so it uses default settings there.
    - **[Crouch cancel table](notes/frame-curiosities/CROUCH-CANCEL.md)**: a [spreadsheet](notes/frame-curiosities/crouch-cancel/crouch-cancel.xlsx) of every hit against every character, so you can see what percent you can crouch cancel it to, and whether it knocks you down or up after that. Strong and weak hitboxes are separate, and each one has straight-down DI next to the worst DI that still crouches. The note has how to crouch cancel and why it stops working.
    - **[Wallriding myth](notes/frame-curiosities/WALLRIDING.md)**: I'd heard that up-B into a wall makes it go farther up. It doesn't, for anyone: you rise exactly as far as the same angle in open air. Teleports even stop short if they hit the wall too head-on.
    - **[What makes the crowd cheer](notes/frame-curiosities/CROWD-CHEERS.md)**: I was curious what sets them off. It's any hit with 100 or more knockback, whether or not it kills. They chant your name if you're at 100% or more and either hit back hard before you've made it back from the edge, or land two big hits in under a second.
    - **[Star KO or screen KO](notes/frame-curiosities/STAR-KO-OR-SCREEN-KO.md)**: I wanted to know what makes you hit the screen when you die off the top instead of drifting off into the background. It's random, 16% of the time, and nothing changes the odds. A star KO keeps you out 47 frames longer.
    - **[Full hop or instant double jump](notes/frame-curiosities/JUMP-SPEED.md)**: I wanted to compare how fast you can reach every height with a full hop and with a double jump on the first frame you can. The double jump is only faster for Fox and Sheik. For everyone else it's the same or slower, and most of them don't get as high. There's a [spreadsheet](notes/frame-curiosities/jump-speed/jump-speed.xlsx) with the best frame to double jump on for every height.
    - **[Fastest up air after Fox's up throw](notes/FOX-UPTHROW-FASTEST-UP-AIR.md)**: a [spreadsheet](notes/fox-uthrow/fastest-up-air.xlsx) of the soonest you could hit every character by percent and DI, and how. It's what Fox Upthrow Followup Practice's Simulated Best Upair comes from.
    - **[Edge cancel table](notes/EDGE-CANCELS.md)**: a [spreadsheet](notes/edge-cancels/edge-cancels.xlsx) of every character's moves, whether they edge cancel and how close to the edge you have to land. Not every move does: every aerial and waveland can, but jabs, tilts, smashes and grabs stop at the edge.
    - **[Jab reset table](notes/JAB-RESETS.md)**: a [spreadsheet](notes/jab-resets/jab-resets.xlsx) of every character against everyone's jab, with the percent that DIing up gets you out of a reset from. A push up works during the jab's freeze, and only Fox, Falco and Captain Falcon can be too low a percent for it.

For T14 I'm using Claude Opus 5.6 on High. I'm really impressed that Claude is running these simulations now. It's doing a great job, and it's honestly unbelievable.

### T13 (V1.4.1T13) - *2026-12-17 - 2026-12-22*

- **Globals and all events**
    - **Favorites** (saved): on the Event Select Screen, hold Z and press up (D-pad or stick) to favorite or unfavorite the highlighted event. A favorite gets the red dot the real game marks a cleared event with, which was always empty in Tyro, and a new **Favorites** page, left of Minigames, lists only your favorites once you have one. An event you unfavorite there stays listed until you turn the page. The tip above R = Help says Z + D-pad = Edit Event.
        - Favorites took the save space held for future events' name colors, so Tyro can have 51 events at most, as many as the real game. There'd never be enough save space for 24 more events anyway, and past 51 new ones can replace the weaker ones or build into them.
    - **Event Select high scores**: Slalom's high score shows now, since it never did, and Under Fire's shows on All Events, where Laser Land Training showed it instead. The high score box used the real game's event order, which swaps a few events, so those rows read another event's score.
    - **Line Colors & Threat Lines** is a new Global Settings page, the third, with each line's color on the left and, for the threat lines, its On/Off beside it on the right. The line colors moved there from the corner of Global Overlays & Gameplay.
    - **Global Overlays & Gameplay**: the new overlays made the left column too long, so Infinite Shields, Full Charge B Moves, Hop Peak Lines (You) and Up-B Overlay (You) moved to the right column.
    - **Black** replaced Purple in every color choice, since Purple was the closest to another color (Lavender) and taking its place costs no save space. Anything saved as Purple is now Black, and older Tyro builds show Black as Purple. A Black row's text on the Global Settings pages is dark gray so you can still read it.
    - The new overlays all draw behind the characters, and are on the Global Overlays & Gameplay page:
        - **Techchase Distances** (saved, pick its color or Off): when a fighter gets knocked down, an almost solid line along the floor from where its left roll would stop to where its right one would, with a tick at each option's spot, so you can learn where to run for each one. It's for any fighter, humans too, so it works for techchasing real players. [The doc](docs/TECHCHASE-DISTANCES.md) lists every character's distances and getup attacks.
            - After a tech, the ticks are tech left, in place and right. After a missed tech, they're the getup rolls and the getup in place. They're all from where the landing's slide stops, since the slide carries on through a tech or getup, and they stay up through a missed tech's bounce so they don't flicker. During the bounce they show the face-down rolls, since that's what a roll held through it gives, and some characters' are shorter.
            - A missed tech also shows where the getup attack hits, the first hit bright and the later ones faint, with a ^ above it when the character is lying face up and a v face down. Which way it lies decides which side its getup attack hits first, so this teaches you to read that from the character. They go away once it stands or rolls instead, since they were a little visually distracting.
            - An invisible fighter (Techchase Training's Tech Invisibility) shows nothing, so it doesn't give away the option.
        - **Knockback Trajectory** (saved): when a hit launches a character, a line along where the knockback carries it, with its DI, the move's knockback and gravity. It's magenta for the knockback it can't act out of, then red for where it keeps going if it doesn't act once it can, with an X where it lands in a knockdown. It's for everyone, humans and CPUs. It follows bounces off walls and ceilings and stops at blast zones. It starts when hitlag ends, since that's when the game reads the DI, not when the hit lands ([how DI works](docs/KNOCKBACK-TRAJECTORY.md#how-di-works), with ASDI and SDI).
        - **Recovery Punish Timing (Beta)** (saved), the "armada shine countdown", for learning when you can hit a character out of its recovery without getting hit back. So far it's Fox's up-B, since the charge's fire only hits in the middle. Any Fox is green while you can hit him (frames 1-20 and 34-43) and magenta while his fire would hit you back (21-33), and a fuse over his head burns through the three windows so you can see the next one coming. It's a fuse because a countdown that changes every frame is too fast to read. The colors, and the fuse being twice as thick for the fire, are so colorblind players can tell the windows apart. An invincible Fox isn't green, since he can't be hit.
        - **DJ Sweetspot (You)** (saved): a dotted line under every ledge for where to double jump from, so you sweetspot the ledge at the jump's peak without sticking your head up over it. Match it with the rings that pop up when you double jump, not your feet, since the rings are what you see. The line is the lowest they can be: lower and you miss the ledge, higher and you rise over it before you grab. It goes as far as you can drift to the ledge from, out from the ledge and in under the stage.
            - A short dotted line at each ledge shows where to aim: bring your Double Jump Height line level with it, then jump.
            - It's in the Double Jump Lines color, for each human player's character, on any stage. Kirby's and Jigglypuff's line moves up after each jump in the air, since each one rises less. [The doc](docs/DJ-SWEETSPOT.md) lists every character's height and reach.
    - **Threat Range Lines**
        - **Each line has its own On/Off** (saved, all On by default): Dash, Short Hop, Full Hop, Wavedash and Drop-Through, so you can leave out whichever ones you don't want, like turning the dash off to see the wavedash it covers.
        - **Threat Lines (Team)** (saved), between (You) and (Opps), is for your teammates in doubles, humans and CPUs, since your teammate's lines showed with yours.
        - **Threat Lines (You)** is only you now: the human player on the lowest port. Another human's lines are (Opps)', or (Team)'s if they're on your team.
    - **Actionable Yellow>Green** covers the crouch now: yellow for the last two frames of Squat, the crouch's startup, and green as SquatWait starts, the first frame you can dash back or smash turn out of a crouch. SquatWait turned out to matter that much.
    - **Slippi Gecko codes** for any match, netplay and replays included:
        - **[Techchase Distances](slippi-gecko-codes/techchase-distances/README.md)**, in orange, so you can keep learning it against real players.
        - **[Knockback Trajectory](slippi-gecko-codes/knockback-trajectory/README.md)**.
        - **[Fox Up-B Fuse](slippi-gecko-codes/fox-up-b-fuse/README.md)**: Recovery Punish Timing (Beta) on any Fox.
        - **[Double Jump Ledge Sweetspot](slippi-gecko-codes/double-jump-ledge-sweetspot/README.md)**: DJ Sweetspot (You), one code for the whole cast. Online it's only for your character.
        - **[Threat Range Lines](slippi-gecko-codes/threat-range-lines/README.md)** follow the new You, Team and Opps rules (online, You is the local player), with a new Teammates code and a code for each line on its own. There are 24, and only one can be enabled at a time.
        - **[Actionable](slippi-gecko-codes/actionable/README.md)** covers the crouch too.
        - **[Widescreen 16:9 Zoomed Out](slippi-gecko-codes/widescreen-zoomed-out/README.md)**: Slippi's own Widescreen 16:9 with the camera zoomed out, since the top and bottom of the screen were hard to see. There are five, to give people options: 25%, 35%, 50%, 75% or 100% more on every side. 75% is my favorite right now, for seeing the blast zones better on recoveries and while edgeguarding. Enable only one. They only change the camera the game draws with, so they can't desync.
- **Event changes**
    - **Edgeguard Training**
        - **Recovery Punish Timing (Beta)** row, under CPU Up-B Overlay, shared with the global one, so you can turn it on while edgeguarding a Fox. It's greyed out when neither character is Fox.
    - **Ledgedash Training** and **Under Fire**
        - **Double Jump Sweetspot** row, shared with the global DJ Sweetspot (You).
    - **Powershield Training** and **Powershield Powershielded Laser**
        - **Act out of Laser** also shows the hitlag and the hitstun or shieldstun you had to wait through before you could act, when the laser hits you or your shield: **2hl+2ss -> 1f** (or **hs**) instead of just 1f. The three add up to the frames since the laser connected, so they line up with a powershield's **5f (1f)**: the gap between its two numbers is the hitlag and shieldstun it skipped.
        - Its colors are more forgiving, to be more encouraging: 1f cyan, 2-3f green, 4-6f yellow and 7f on red, instead of 1f per color.
        - **SQUAT** and a buffered **WALK** are fails now, in pale red like ROLL and DODGE. If you crouch canceled the laser and were still holding down, the crouch right after it used to count as a 1f success.
    - **Slalom**
        - **Free Practice** (saved), the same as Eggs-ercise's: no time limit, the clock counts up and no high score is saved, so you can keep dash dancing around poles as long as you want. Retries keep it until Reset Event Settings goes back to timed runs. The event name is cyan on the event select screen.
        - **Score in the bottom left**: the pole count and your best moved there from the top left, like Eggs-ercise's Bottom Left counter.
        - **OSDs** (saved, Off by default): **Run-Crouch-Dash-Turnaround** or **Crouch Dashback**, two sets of OSDs in the middle of the screen for turning a full run around by crouching out of it. Cyan is the earliest frame the game allows ([why those frames](docs/SLALOM.md#osds)), and Dashback Frames and Crouch Dashback's Crouch Frames have Act out of Laser's more forgiving colors.
            - **Crouch Frames**, in both sets, reads **8cw -> 1f**: crouchwait came on frame 8, and you acted on its first frame. The color is only for how long you waited once you could act. The 8 counts from RunBrake, the run's stop that down puts you in before the crouch, so a slow stick makes it higher. Letting go before crouchwait shows a red **Early Release** and its frame instead.
            - **Run-Crouch-Dash-Turnaround** also has **Dashback Frames**, the total from the end of the crouch until you dash back. The line above each count says what you left the crouch for (like To Dash or To Walk) and what you dashed back from (like From Dash or From Standing), since sometimes I'd walk out of the crouch by accident. The earliest is 4 frames out of a dash and 2 out of a walk. Running on shows no dashback, not a fail.
            - **Crouch Dashback** also has **Dashback**: **Success**, or **Fail** and why (Too Early, Stood Up First, Not a Smash or Let Go of Back), so you can tell what went wrong.
            - [Turning a run around](notes/frame-curiosities/RUN-TURNAROUND.md) compares the ways to do it: the crouch dashback faces back 4 frames sooner than run-crouch-dash-turnaround, walking out of the crouch first is in between, and a wavedash back moves you back soonest.
        - **SquatWait Yellow>Green** (saved, Off by default): the global Actionable Yellow>Green's cue for the crouch alone, even with that setting off, since SquatWait is when every crouch dashback and crouch dash can start.
    - **Techchase Training**
        - **Change Characters/Stage** at the top of the menu, one row instead of the two other events have, to save menu space. It picks your character and the CPU's (X/Y for the costume color) and one of the six legal stages, and A restarts once with all of them. Your tech chance edits, Game Speed and the practice clock carry over; moved fighters and the custom camera reset.
        - **Techchase Distances** row, third in the menu so people can see it, shared with the global one.
        - **Missed Tech Lands** (saved), under Player Side: Face Up, Face Down or Random (the default, which picks again each reset), for which way the CPU lies after a missed tech, since it always landed on the same side. It works for every character and drop height ([how it works](docs/TECHCHASE-SETTINGS.md#missed-tech-lands)). D-pad down cycles through the three without opening the menu, and restarts.
        - **Resets don't wait for you to let go**: the event resets on time whatever you're holding, since holding down or shield after a punish kept it from resetting.
- **Program changes**
    - At the end of each version, the [end-version](.claude/skills/end-version/SKILL.md) skill copies my save file into the repo root as `Tyro-Personal-TMTE-Save-File-<date>.gci`, replacing the last version's, so the repo has the settings I play with ([how to use it](#my-settings)). [scripts/copy-personal-save.sh](scripts/copy-personal-save.sh) reads the save's path from `personal_save_file.txt` (gitignored) and checks it's a Tyro save, so another game's save can't slip in.
    - Debug builds optimize `eventMenu.dat` and the CSS modules like a release does, since T13's new overlays had grown the menu module until the Training Lab's CSS ran out of memory and crashed. The Lab's CSS also writes how much memory it has left to Dolphin's log ([details](DEVELOPMENT.md#memory-at-the-css)).

For T13 I used Claude Opus 5.5 on Extra High until 12/21 and then Claude Opus 5.6 on High. When switching to Opus 5.6 I stopped using the VS Code extension and started using the CLI

### T12 (V1.4.1T12) - *2026-12-15 - 2026-12-17*

- **Globals and all events**
    - **Jump and laser lines only go where you can reach**, for a cleaner overlay. [The doc](docs/JUMP-LINES.md#where-the-lines-go) lists every character's drift.
        - **Hop Peak Lines** (Hop Peak Lines (You), Target Practice and Grabs-ercise) only show where each hop can peak: each floor's lines go only as far past its ends as you can drift by that hop's peak, so the top platform's full hop lines stop where you can actually drift instead of crossing the screen. They follow the floor's shape too, with their own fitted lines for Yoshi's Story's ramps, Fountain of Dreams' lips and each of Pokémon Stadium's transformations, and stop at walls and under overhangs. Each line starts and ends on a dash, so you can see exactly where it stops, and side platforms' lines that meet are drawn as one. The highest double jump's dots go only as far past the highest floor's ends as a full hop and then the double jump drift, so Kirby's and Jigglypuff's five make a V, wider with each jump. Off the legal stages (Grabs-ercise) they're as before.
        - **Double Jump Height** (Target Practice and Grabs-ercise) only goes as far to each side as you can drift by that jump's peak, so it shows where your double jump can actually take you. Once you jump, the held line stays around where you jumped from. Each line starts and ends on a dot.
        - **Lowest Laser Lines** (Target Practice and Low Laser Puff Practice) only span the floor they're for, following Yoshi's Story's ramps and Fountain of Dreams' lips, since that's where you shoot the lowest laser from. Powershield Training's CPU lines still go across, since they mark where the CPU's shots fly.
        - The [Hop Peak Lines](slippi-gecko-codes/whole-cast-hop-peak-lines/README.md) ([per character](slippi-gecko-codes/hop-peak-lines/README.md) too) and [Double Jump Height](slippi-gecko-codes/double-jump-height/README.md) Gecko codes do the same, but their hop lines are flat, without the ramps, lips or walls, a simpler version that keeps the codes small.
    - **Threat Range Lines**, and their Gecko codes:
        - The dash line draws on top of everything, every character's other lines and ticks included, so it always shows. The wavedash line sits just under its floor and under the other lines, so it isn't competing with the dash line for the same space.
        - Standing still shows a lavender wavedash in place, both ways, since you can wavedash in place without dashing first.
        - In a dash, the dash line's back half follows you instead of staying where the dash started, and its front half shrinks from you to where the dash ends, starting over with each foxtrot, so it doesn't lock onto the first dash and vanish all at once.
    - **Act OoShield** shows the frame you input your attack out of shield and names it (`Nair`, `Usmash`, `Shine`, `Up-B` and so on), since it seemed broken and only timed leaving shield after a hit, not the shine or aerial I wanted to see. Its menu rows said **Act OoS Frame**, which was ambiguous.
        - After a hit it counts from the end of shieldstun. With nothing hitting your shield it counts from the frame you jump, so how long you held shield doesn't go into the count. Grabs, rolls, spotdodges, wavedashes, landing, letting go of shield without acting and, after a hit, holding shield 20 frames show `--`.
        - In the air it takes your jumpsquat out and shows it first, after any hitlag, so `4hl->3js->1f` is an aerial or shine on the first frame you could after jumpsquat. It keeps counting as you drift into the fall until you land, so a late aerial still registers.
        - Up-smash and up-B come out of jumpsquat. Shield doesn't take B, so up-B out of shield is a jump, then B with the stick up during jumpsquat (a B on the jump's own frame is lost). Since up-B can come out on any frame of jumpsquat, it keeps counting from the jump into the air instead of taking jumpsquat out like an aerial, so its frames don't go 2f, 3f, then back to 1f.
        - The best frame is cyan, the next green, then yellow, and red after: 2f for up-smash and up-B, and 1f for an aerial after jumpsquat or a powershield's attack straight out of shield.
- **Program changes**
    - Fox's and Falco's [Side-B Double-Jump Height Indicator Gecko codes](slippi-gecko-codes/side-b-dj-height-indicators/README.md) moved from `dj-height-indicator` to `side-b-dj-height-indicators`, with their files renamed to match (like `fox-side-b-dj-height-indicator.txt`), since I was trying to figure out what they were for for a while and the old name read like the Double Jump Height code. The codes are the same, still v1.

For T12 I used Claude Opus 5.5 on Extra High. In this one I started adding rules to add my prompts to the commit messages for posterity. 

### T11 (V1.4.1T11) - *2026-11-23 - 2026-12-14*

- **New events**
    - **Passing Practice Co-op (Beta)** (Doubles): you and a second player on one team pass the enemy CPU back and forth. It hangs in the air until one of you hits it. It's for practicing passes with a real teammate instead of a CPU.
        - Its VS team select keeps both humans on one team and the CPU on the other, and shares the Doubles events' saved teams.
        - **Passes** under the match timer counts the team's passes this volley (a hit by whoever didn't touch it last). One row at the bottom has a session best for each percent mode and **Team Kills** (a KO before the volley ends goes to whoever touched the enemy last), in white so it doesn't look like a controller port's color. Each player's own passes and kills sit under the stock icons, the lower port's on the left, so the scores don't take over the middle of the screen.
        - Settings: the enemy's percent (**Frozen %** or **Rising %**), **Reset If Hitstun Ends** and the distance (shared with Passing Practice CPU Partner), which side the lower port starts on, each player's facing, where the enemy hangs (**Enemy Spot**, **Enemy Height**) and **Friendly Fire** (on by default, like doubles). Either player's D-pad sets their own side (left/right) and facing (down).
    - **Powershield Powershielded Laser** (Character-specific Tech, Falco only): shoot a laser and the CPU powershields it back at you, so you can practice powershielding your own laser coming back. Gotta do something for the falcbros to get into 20XX.
        - You and Marth start across from each other on Final Destination. Falco is your only pick and Marth is locked in as the CPU, and **Change Characters** in the pause menu changes your costume or the CPU (anyone but Ice Climbers and Yoshi).
        - **Your Side** (or D-pad left/right, as in Powershield Training) picks which side you start on.
        - The CPU powershields from any range, even point blank or from on top of it, since it reacts on the frame the laser comes out. It only powershields from standing, so a laser that arrives while it's still letting go of its last shield gets through.
        - It has Powershield Training's **Act out of Laser** and **Powershield** OSDs and **Laser Recovery Cue**, and its **Strict Powershield OSD** and **Powershield Bubble**, which are the same saved settings in both events. Nothing else is saved yet.
- **Globals and all events**
    - **Event name colors** (saved): on the Event Select Screen, hold Z and press left or right (D-pad or stick) to color the highlighted event's name, so you can recognize events in the list at a glance. Pick Default or any of the 15 OSD colors. While Z is held the description box names the color, and a tip above R = Help (Z + D-pad = Event Color) shows how. An event keeps its color on its own page and on All Events.
    - **C-stick on the Event Select Screen**, since it only tilted the screen there before: left and right turn the page, and up and down move the list a whole screen (nine events) with the cursor on the same row, so the next nine come into view. Holding it repeats, and the screen doesn't tilt there anymore.
    - **C-stick and D-pad in event menus** change a number setting by 10 (the control stick still does 1), so a percent like Grabs-ercise's CPU Percent Max doesn't take dozens of presses. The D-pad does it too because it felt more intuitive than the C-stick alone. It stops at the setting's limits, repeats when held, and works in Training Lab's menu too.
    - **Gray** replaces **Gold** in the OSD colors, because Gold was nearly halfway between Yellow and Orange. That's every list of them: Global OSDs, Training Lab, the event name colors and the line colors. Anything saved as Gold is now Gray, and older Tyro builds show Gray as Gold.
    - **Fixed Grid**
        - The bottom row (row 6) moved down below the stage, level with the percents, because it covered characters on zoomed-out stages like Battlefield and Dream Land. It can overlap a percent a little, but fits between them with two players.
        - **Fixed Grid OSD Positions** shows cells as `r1 c1` instead of `R1 C1`, because the capital letters stood out more than the numbers and made it confusing to read.
        - OSDs on **Auto** fill the earliest free cells in the top two rows, around the ones you placed. They used to start after your last placed OSD, which sent one to page 2 even with empty cells left on page 1. A cell placed for an OSD that's off still stays blank, so turning one on or off doesn't move the others.
    - **Global Overlays & Gameplay** keeps each section in one column, counting the column break as the gap between sections, so a section is never split between the columns. The character overlays, Infinite Shields and Full Charge B Moves are on the left, and the stage overlays, Don't Reset Timers and Disable Dev Debug Menu on the right.
    - **Hitbox Trails See-Thru** and **Hitbox Trails Behind** (saved), under Hitbox Trails Very Fast and Instant. See-Thru draws the trail a little under half as opaque, so you can still see the characters through a pile of hitboxes like Fox's drill. Behind draws it behind the fighters and items, so you can see the move itself with its trail around it (an event's own trails still draw over the characters). They're modifiers for whichever trail is on, and they work together. In Training Lab, the global trail rows moved to their own **Hitbox Trails** menu in Global Visuals & Shields.
    - **Threat Range Lines** (saved): **Threat Lines (You)** for human players and **Threat Lines (Opps)** for everyone else, on the Global Overlays & Gameplay page under Invincibility Stoplight and in Training Lab's Global Settings, draw lines on the floors for how far a fighter can move in one burst, so you can see the space each character threatens. They're split because lines for several fighters are hard to tell apart where they cross: yours show how you want to approach, and your opponent's are for footsies. [The doc](docs/THREAT-RANGE-LINES.md) lists every character's ranges.
        - In the line colors: a dash (teal), a short hop and a full hop out of a dash (sky blue and gray, from the dash's earliest frame at full speed) and a drop through your platform (blue), each in front and behind. A hop's line runs from its shortest landing (fast falling right away and holding back) to its farthest, with a short tick down where it starts and a taller one up where it ends, so you can see where overlapping ranges start and stop.
        - Every floor in reach gets its own lines, read live from the stage, so they don't flicker as you move over and under platforms: the dash on yours, the hops on every floor they can land on, and the drop on the floors below your platform. Under a platform, only the parts past its edges show, since a hop can't fall through it.
        - They stay put in the air, and after you land they wait until you can act again, so you can see how far across them a wavedash slides. Getting hit or teching hides them until you're back on the ground.
        - In a dash, the dash line stays where the dash started and eats its front half as you go, keeping the back half since you can still dash back, and it's drawn over the other lines so you can always see it. The hops and a lavender wavedash follow you in front at the dash's speed, since a jump late in the dash lands way past where it started. In a full run they follow you, in front only, with a short hop and a shallowest-angle wavedash out of the run at your speed.
        - Every line has a black outline, so it pops whatever its color, on bright stages like Dream Land and dark ones like Battlefield.
    - **Hop Peak Lines (You)** and **Up-B Overlay (You)** (saved): global settings under the Threat Lines rows (and in Training Lab's Global Settings) that draw Target Practice's Hop Peak Lines and Edgeguard's Player Up-B Overlay for your character in any match on the legal stages, VS mode and the Lab included, so you can see your hop heights and up-B sweetspots outside those events. Each human player gets their own, like their OSDs. In Target Practice, Grabs-ercise and Edgeguard, turning one on shows the event's own.
    - **Line colors** (saved): a legend in the bottom right of the Global Overlays & Gameplay page picks the colors of the **Double Jump**, **Full Hop**, **Short Hop**, **Dash**, **Wavedash** and **Drop-Through Lines**, each written in its color. They're used everywhere those lines are, the Threat Range Lines on the floors and the Hop Peak Lines and Double Jump Height in the air, so a hop's range on the floor and its peak read as one. Full Hop and Short Hop are Target Practice's and Grabs-ercise's **Full Hop Line Color** and **Short Hop Line Color**. The defaults are a gray full hop, since it doesn't grab much attention, with a sky blue short hop that goes well with it and a blue drop-through to match, a teal dash and lavender wavedash that are easy to see without pulling your eye, and a red double jump. A hop color you picked before T11 shows as a different one until you pick it again. Training Lab doesn't have them, and the Gecko codes always draw the defaults.
    - **Line styles**, so lines in the same color still read apart: solid on the floors, dashed at a hop's peak (the full hop's dashes longer and farther apart than the short hop's), densely dotted for a double jump and dash-dotted for the lowest laser. That makes a nice hierarchy: solid is the floor, dashed a jump, dotted a double jump. It's the same everywhere the lines are drawn, the Gecko codes included.
    - **Lines draw behind the fighters**: **Hop Peak Lines** and **Double Jump Height** (Target Practice and Grabs-ercise), **Lowest Laser Lines** (Target Practice and Low Laser Puff Practice) and the hop peak lines Gecko codes now draw behind the fighters and items, still over the stage, because an overlay that isn't on a character shouldn't cover one. The new Hop Peak Lines (You), Up-B Overlay (You), CPU Hop Peak Lines and Powershield Bubble draw behind them too.
    - **Full Charge B Moves** (saved): a global setting under Infinite Shields (and in Training Lab's Global Visuals & Shields) that makes every charge move come out fully charged for everyone, you and the CPUs, so you can use them over and over without charging them first. Charge Shot, Giant Punch, Shadow Ball and Sheik's Needles are always full. Shield Breaker, Flare Blade, Green Missile, Skull Bash, Rollout and both Links' arrows come out full even if you just tap B. PK Flash and Din's Fire still travel while you hold B, but explode full size. Kirby gets the full charge on the moves he copies too.
    - **Missed grabs**: **Act OoAttack** now reports after one, labeled `Grab`, `Running grab` or `Boost grab` (timed like a running grab), and **Actionable Yellow>Green** goes yellow for its last two frames and green when you're back in Wait, since you can't act out of one until its animation ends. Shield and jump-cancel grabs count, a grab that catches someone doesn't, and like a throw it's Act OoAttack, not Act OoWait. The [Actionable Gecko code](slippi-gecko-codes/actionable/README.md) (v2) covers them too, along with grab releases, which the Training Mode overlay has covered since T10.
    - **Boost Grab OSD** reports a missed boost grab too, since a grab that came too late showed nothing: grab (or shield) during a dash attack after the window has closed shows `FAIL` and the frame you pressed it on in red, like Jump Out Of Shine's. Its colors follow which frame boost grabs best, from testing with several characters: 3f is cyan, 2f green and 1f yellow.
    - **Slippi Gecko codes**, for any match, netplay and replays included, so you can keep using these outside Training Mode:
        - [Hitbox Trails](slippi-gecko-codes/hitbox-trails/README.md): Very Fast, or Instant (just the hitboxes that are out, no trail), each also see-through, behind the fighters, or both, eight codes in all; enable only one. They use the same port colors, gray CPUs and damage shades, and Slippi's rollbacks don't double up the trail. Each file name starts with the speed, then `-behind`, then `-translucent`, in case more speeds get added.
        - [Threat Range Lines](slippi-gecko-codes/threat-range-lines/README.md) for yours, your opponents' or everyone's (online, yours is only the local player's).
        - Hop peak lines for the [whole cast](slippi-gecko-codes/whole-cast-hop-peak-lines/README.md) on the legal stages, or [one code per character](slippi-gecko-codes/hop-peak-lines/README.md) like Fox's and Falco's, drawn whenever that character is in the match (a CPU or your opponent included), so you can add just the characters you want or see an opponent's hops. Plus [Double Jump Height](slippi-gecko-codes/double-jump-height/README.md) for the whole cast. They match the events' line styles and top line and draw behind the fighters. The whole cast codes only draw for human players, and online only for you. Fox's and Falco's now shade their lines darker over the main floor and lighter over the top platform, since in one color you couldn't tell which floor a line was for.
        - [Fox and Falco Up-B Overlay All-in-One](slippi-gecko-codes/up-b-overlay/README.md): each character's regular Up-B Overlay code and Landing Line in one, plus Up-B Sweetspot's knockback ring, faint line and fade-out, so there's one code to replace when they change. Only your knockback moves your ring, not a CPU's or your online opponent's, so hitting the other Fox in a ditto doesn't move yours. The B0XX codes still go on separately, alongside them.
        - [Powershield Bubble](slippi-gecko-codes/powershield-bubble/README.md), Powershield Training's bubble in gray, so you can keep seeing where a powershield would reflect. Online it's only yours; offline, every human's.
        - [Air Dodge Ledge Lines](slippi-gecko-codes/airdodge-ledge-lines/README.md) for every character, so you can see whether it's too late to air dodge back to the ledge: off both ledges of each legal stage, a red dotted line for how high your feet have to be when you air dodge to still grab the ledge, and a green one for how high to also fast fall as soon as you can. They're your character's lines (online, only yours), worked out from its live attributes, and the README lists every character's. It isn't in an event yet.
- **Event changes**
    - **Edgeguard Training**
        - The **Player** and **CPU Up-B Overlays** get Up-B Sweetspot's knockback ring and red gap fill for Fox and Falco, so during a launched CPU's hitstun you can see where it can still sweetspot from.
        - New **Half Zoomed Out** choice for **Camera**, between Normal and Zoomed Out, for seeing farther offstage without zooming all the way out to the blast zone. It widens the view half as much as Zoomed Out and always shows halfway down to the bottom blast zone.
    - **Eggs-ercise:** your percent is now the egg's health, so you can see how much damage is left before it breaks and the next egg appears. It counts down as you hit the egg and follows Free Practice's **Egg Damage Threshold**.
    - **Escape ICs Grab**
        - Renamed **Escape ICs Grab (Beta)**, from Escape IC Grab (Beta). It has handoffs now, but they still don't feel right to me, so it stays in beta.
        - New **Handoff** setting (saved). **Down Throw**: Popo down throws as soon as he has you, and Nana, standing on top of him, regrabs you the frame you're released. Then she holds you the way her CPU AI does, pummeling first about half the time, then throwing you up, down, forward or back at random, or toward the ledge if she's close to it. Her down throw hands you back to Popo, and the chain goes on. **None** is the old hold.
        - New **Handoff Precision** (saved), so the Ice Climbers can hand you off like a player instead of frame perfectly every time: **Perfect** (the default), or **Tight**, **Human** and **Sloppy**, which have Popo down throw up to 2, 4 or 8 frames late and each regrab come up to 1, 3 or 5 frames late, at random. A regrab after your regrab window misses, and DI changes how long that window is, so DIing the way Escape DI points makes more of them miss.
        - New **Escape DI** (saved, Off by default): while you're thrown, an arrow on you shows which way to hold the control stick to DI away, so you can learn each throw's DI. It points straight across the throw, away from the Ice Climbers, except on a down throw for Marth, Luigi, Mewtwo, Captain Falcon, Ganondorf and Bowser, which Nicki's data sheet finds harder to regrab DI'd in. It's yellow, green while you hold it, and once the throw lets go it stays green or red for whether you got the DI.
        - With a handoff on, the HUD shows how many times you were regrabbed and how you got out: by mashing, a missed regrab or Nana's throw. **Session Bests** only count None. Once you've mashed enough during a pummel, the Mash count turns green and stops counting, since you get out as the pummel's flinch ends and mashing after that doesn't help.
        - The Handoff row says how to escape the chosen handoff. **Help** has new rows on handoffs, DI (the C-stick does nothing on a throw, since it only adds ASDI as hitlag ends and a throw has none), Handoff Precision, Nana's grab, and getting out of each Ice Climbers regrab: down air, forward air, back throw, Popo alone, the ledge and wobbling. Two more cover which release gets you acting sooner. Popo can't act for 30 frames after you're out either way, so a ground release is even and leaves you every option, which makes it better for almost everyone. Fox and Falco fall fast enough out of an air release to land first: Fox about 10 frames before Popo, and Falco a few.
    - **Grab Punish Practice**
        - New **Mash Out Release** (saved, under CPU Mashing), so you can practice punishing an enemy that pops out into the air, not just one sliding back on the ground. **Ground** is the old release, **Air** has the enemy mash X and Y instead of A and B (or hold up as it gets out, with No Mash) so it pops up and back, and **Random** picks one each attempt. The release countdown follows the air release, including a Fox or Falco that lands before it can act.
        - The next attempt comes the way Grabs-ercise's **Success Criteria: Hit** brings its CPU back, which makes it feel snappier: once the enemy can act after your punish (or after it gets out) it pulses red, and half a second later the next attempt starts, unless your hit or grab keeps a combo going. A knockdown waits until the enemy is lying there, and a KO, a launch off the top or the enemy 40 units past the stage starts the next one at once. It used to wait a second or more.
    - **Grabs-ercise**
        - New **Spotdodge** choice for **Standing CPU**: the CPU spotdodges over and over, starting each one the frame the last ends, so you can practice timing a grab for the end of a spotdodge. The menu lists **Random**, **Stand**, **Spotdodge**, **Shield**, and Random (which timed runs always use) picks one of the three.
        - **CPU Percent** is now a range, **CPU Percent Min** and **CPU Percent Max** (saved, 0% to 256%, default 0% to 120%): each time the CPU appears it's at a random percent between them, so setting both the same gives one percent. Your old setting carries over.
        - **Success Criteria: Hit** gets Training Lab's DI settings (saved). **CPU DI** sets how the CPU DIs your throw and every hit: **Inwards** or **Outwards** (at right angles to the launch), **Random** (one of those or none), **Natural** (any of the 8 directions, never down the first time it appears), **None**, and two new ones for practicing reading which side the CPU comes down on: **Ambiguous Only** DIs just enough to land nearly on top of you, barely behind you, and **Ambiguous Mixup** does that or no DI half the time each. **Smash DI Amount** (0 to 7) and **Smash DI Direction** add Smash DI to each hit (Auto follows CPU DI), and **ASDI** sets its C-stick ASDI.
        - New **CPU Mashing** for Success Criteria: Hit, the same saved setting as Grab Punish's: the CPU mashes out of your grab at Grab Punish's rates, so you have to throw before it breaks free instead of over-pummeling. A CPU that breaks free, or that your grab runs out on, comes back somewhere else when the release ends unless you regrab it, since hits after the release were counting without a throw.
        - In Success Criteria: Hit, once the CPU can act again after your throw, a hit, or its tech or getup, it pulses red like the Missed L Cancel overlay and comes back somewhere else half a second later, because CPUs were hanging in the air too long waiting to land. New **Late Frames OSD** (saved, On by default) shows how many frames late you are under the match timer.
        - In Success Criteria: Hit, a thrown CPU can go 40 units past the stage's sides or below it before it comes back, like a smaller blast zone, instead of 10, because throws that send it past the ledge couldn't be followed up off the stage.
        - New **Jump Lines** submenu with Target Practice's **Hop Peak Lines**, line colors and **Double Jump Height**, now for every character, so you can see how high your short hop, full hop and double jump take you. They're the same saved settings as Target Practice's, so changing or resetting them in one event does both. Each line marks the top of your character at that jump's peak (Fox and Falco keep their laser lines, and Samus's show where a super missile fired at the peak flies). Kirby and Jigglypuff get a line for each of their five air jumps, sparser each time (dots, then pairs, threes, fours and fives), and the jump they used last holds dark beside the next one's line, so they can see where they placed each jump. See [Jump Lines](docs/JUMP-LINES.md).
    - **Ledgegrab Speedrun:** a clock in the bottom left shows how long you've been practicing, not counting the pause menu, like Techchase's. It keeps running through Change Stage.
    - **Passing Practice CPU Partner**
        - Renamed from Passing Practice, so it sits next to Passing Practice Co-op in **All Events (Alphabetized)**.
        - Your teammate goes for more of your passes, because it sometimes stood still when the enemy came into its area. Whose pass it is gets decided when you hit the enemy, so following your pass doesn't call your teammate off, and a weak pass you sent its way that lands in its area is its pass too. It moves again as soon as a plain landing's lag ends, and keeps running toward a far-off pass instead of stopping after every dash.
        - Your teammate attacks off the stage too, because it couldn't use its aerial there: it jumps off for a pass falling past the ledge, even under the stage, and turns around to chase one going past it. It used to walk toward the ledge and sometimes jump off without swinging at a pass falling to the corner, so now it runs until it can just stop at the edge, and swings past the ledge at passes going by and ones it can only nearly reach. It knows when the enemy will catch the ledge, so it hits a pass before then and doesn't jump off for one it can't, instead of jumping with it and falling past the ledge. Afterwards it gets back on the way Edgeguard's CPU recovers, even if that kills it.
        - **Session Best** and **Previous** moved to one row at the bottom of the screen, like Co-op's team row, and are white instead of yellow, so they don't look like a controller port's color. **Hits** stays under the match timer.
    - **Powershield Training** ([details](docs/POWERSHIELD-TRAINING.md))
        - The CPU can be **Samus** as well as Falco, so you can practice powershielding super missiles too: she short hops and fires one on the way down, at a **Missile Height** between the Min and Max you pick. New **Samus Pattern** (saved): **Platform** has her platform cancel, the way Samus players fire faster from under a platform. She hops with a rising missile, lands on a side platform after it's out with no landing lag, drops through and fires another on the way down (fastfalling into a low one on Battlefield and Dream Land). **Random** mixes it with short hops, and Final Destination is short hops only. The research is in [the event's doc](docs/POWERSHIELD-TRAINING.md#the-platform-cancel) and the in-game Help.
        - A character select for the CPU (Falco or Samus) and a stage select for the six legal stages, with **Change Characters** and **Change Stage** in the pause menu to restart without going back through them. Any other stage, which the stage select's Random can pick, restarts on Final Destination, the event's old stage.
        - **Laser Height** is now a range, **Min Laser Height** and **Max Laser Height** (saved; Missile Height for Samus): each shot picks a height between them, so setting both the same gives one height. Your old setting carries over. Random used to never shoot Very Low.
        - New **Laser Pattern** (saved, Falco only): **Short Hop** is the old single laser, and **Hi-Hi-Low**, **High-MedHigh**, **High-Medium** and **High-Low** are Target Practice's full hop combos, so you can practice shielding the low laser after the high ones fly over. **All Combos** mixes the four, and **Random** mixes them with short hops. A full hop under a platform would land on it and lose its last laser, so Falco drifts out first, or short hops when he can't.
        - New **Falco Location** (Ground or Platforms) and **Falco Position** (saved) pick where Falco starts: Far Right, Right (the old spot), Center Right, Center or Center Left on the ground, or the Right, Top or Left platform, mirrored with Direction. Press A on Falco Position to put him back at his spot without moving you. On Platforms you start on the side platform away from him, since his lasers fly flat over the ground, and Approaching and Retreating hop him platform to platform with a laser each hop.
        - **Act out of Laser** (Act out of Missile for Samus) shows a second number after a powershield, **#f (#f)** over **Powershield (s)**: the same action counted from when a regular shield would have let you act. You can act right away after a powershield, but you can't count on always getting one, so you should aim for the regular shieldstun's timing. There's no (0f), since you act on frame 1. Its color follows the (s) number, Lavender if you beat it, unless you turn on the new **Strict Powershield OSD** (saved, Off by default, shared with Powershield Powershielded Laser) to be held to the powershield frame instead.
        - New **CPU Hop Peak Lines** (saved, Off by default): pick a color to draw the CPU's short hop and full hop lines over each floor, where Falco's lasers or Samus's super missiles fly at each hop's peak, and its lowest laser or missile, so you can see the heights its shots come in at. They're in the one color you pick, so they stand apart from your own lines.
        - New **CPU Vulnerability** (saved, Off by default): **On 0f**, **On 4f** and **On 8f** let the CPU's own reflected shots hit it, so you can see how much hitstun a powershielded shot gives before it can shoot again. It stays at 0%, and your attacks still don't make it flinch. Once it can act it waits that many frames. Then Falco shines (so On 0f shows exactly when he can act) and jumps out into his next laser, or if he was hit in the air, fastfalls and shines when he lands. Samus goes back to her missiles.
        - New **Powershield Bubble** (saved, Gray by default, shared with Powershield Powershielded Laser): a dotted circle around where a powershield would reflect if you pressed now, then around the real reflector on its two frames, so you can see what a shot has to touch and know when to press. It's 3/4 of your shield's size, centered on your body, and since a smaller shield has a smaller reflector, it shrinks as your shield takes damage (63% of full at half health). It shows through your shield.
        - New **Angling the Shield** page in the Help, since it's tempting to tilt your shield up at a high laser: the reflector is a bubble on your shield, not your body, and the game blends the tilt in as the shield comes up, so on the two reflect frames it has barely moved and angling doesn't make a powershield easier. The research is in [the event's doc](docs/POWERSHIELD-TRAINING.md#where-the-reflector-is-and-angling-the-shield).
    - **Target Practice**
        - New **Target Size (Single)** and **Target Size (Combo)** (saved), side by side under Free Practice: **Tiny** (the size targets have been), **Small** (three times as wide, so a laser a frame early or late still hits) or **Actual Size** (Break the Targets' size). Singles default to Tiny and SH Double Lasers' pairs and FH Multi Lasers' combos to Small, since a combo's lasers all come from one timing, so being a frame off moves every one of them. Small and Actual Size targets get Break the Targets' three red rings (Tiny keeps two, since thinner rings wouldn't show). Timed runs use Target Size (Single), with a best for each size. See [Target sizes](docs/TARGET-PRACTICE.md#target-sizes).
        - **FH Multi Lasers**' combos now go high, medium high, medium and low, because they were still mostly high. Each shoots its first laser at the full hop's peak. **Hi-Hi-Low** fastfalls after its second laser, so the low one comes out near the ground (Fox 6.78, Falco 4.32 up). **High-MedHigh**'s second laser is halfway between the full hop and short hop lines, and **High-Medium**'s is on the short hop line, with a fastfall. Powershield Training's Falco does the same combos.
        - **Hop Peak Lines** get a faded dotted line on top for the highest double jump laser: a full hop off the stage's highest floor (the top platform, Pokémon Stadium's side platforms or Final Destination's floor) and a double jump at its peak. It's as high as the targets go, so you can see the most you can reach.
        - **Double Jump Height** uses the global Double Jump color, red by default (now the OSD palette's slightly lighter red). Once you double jump, the line it holds until you land is that color darkened, so the jump you used reads apart from a live line.
    - **Training Lab:** new **Ambiguous Only** and **Ambiguous Mixup** choices for **Trajectory DI**, like Grabs-ercise's CPU DI, so you can practice reading which side the CPU comes down on. They account for its ASDI, and Smash DI's Auto follows them.
    - **Up-B Sweetspot**
        - While you have knockback left, Fox's and Falco's whole ring moves back by how far the knockback will still carry you, with the regular ring faded to a faint line so you can still see where it normally is, because knocked down you couldn't sweetspot from as far away as the ring said. The knockback keeps carrying you through the up-B (about 9 units at 1 a frame, 38 at 2) whichever way you aim, so the top half moves too: after a forward smash sends you up and away, you can see how far you can still recover. It follows the knockback exactly as it runs out, and fades out where the stage is in the way, since you can't up-B from there. In hitstun it shows where the ring will be when you can act, and in a meteor smash's hitstun it's hidden, since an up-B cancels that knockback. The live lines during the charge count it too. See [the research notes](notes/UPB-SWEETSPOT-RESEARCH.md#knockback-t11).
        - New **Knockback** and **Knockback Angle** settings, so you can see how much the ring moves for different knockback: you leave the platform with 50 to 200 knockback left, sent down, down and away, away, up and away or up, and the ring shows where it moves to before you leave. New **Start** setting: **Midair** skips the platform, so you practice recovering the moment hitstun ends after getting spiked, each attempt starting already moving with that knockback. They aren't saved, since the save is nearly full, but Change Stage keeps them.
        - Fox's and Falco's ring fills its gaps with a faint translucent red band, as wide as the ticks are long, leaving each straight direction clear, so you can see which parts of the ring you can't angle into the X (or the bar, above level) from: no stick aims at it from there, only straight, at the tick. It draws behind fighters and items (Shy Guys, lasers) but in front of the background, so it doesn't cover who you're edgeguarding.
        - Fox's and Falco's ring goes on past straight up over the stage, to just short of the 45 degree diagonal, so the gap after straight up shows too. It stops about where coming down and back onto the ledge would start to clip the stage's corner. The B0XX dots and Gecko codes follow it.
- **Program changes**
    - Event high scores: the save was full, so every high-score slot was checked for anything that writes it ([the audit](notes/SCORE-STORAGE-AUDIT.md#t11-which-score-slots-are-written)). Only seven events ever save one: Eggs-ercise, Slalom, Shined Blind, Under Fire, Combo Training, SDI Training and Ledgetech Training. They keep their scores. The other 22 slots were always empty, and they now belong to no event, which frees 88 bytes for settings. Nothing changes on the Event Select Screen.
    - The save record is now version 29 (92 bytes), and older saves update on their own. T11's settings fill the record's last spare bits and 11 of the freed slots: eight for the event name colors (4 bits per event, enough for 64, so events added later already have room), one for Grabs-ercise's CPU Percent range and others, and two as words of global flags. That leaves 1 bit in the first global word, 22 in the second and 11 free slots (44 bytes) ([the save map](notes/SAVE-DATA-MEMORY-MAP.md#free-score-slots)). Grabs-ercise's CPU Mashing takes none, since it's Grab Punish's setting and shares its code ([src/grab_mash.h](src/grab_mash.h)).
    - Every [Slippi Gecko code](slippi-gecko-codes)'s name now has a version after it, like **Fox Up-B Overlay All-in-One v1**, so you can tell whether a code you pasted is the latest one, or compare it with an older copy. A code's version goes up only when that code changes, and they all start at v1. The build scripts bump it ([scripts/gecko_versions.py](scripts/gecko_versions.py)), and [a test](tests/test_gecko_versions.py) catches a code that changed without it.
    - After every successful build, Claude copies the ISO to your Dolphin games folder with [scripts/copy-to-dolphin.sh](scripts/copy-to-dolphin.sh), so each change is ready to test without copying it by hand, worktree builds included. The folder's path goes in `dolphin_games_folder` (gitignored) in the repo root. If that file is missing, Claude asks for the path, and `none` turns the copy off so it stops asking. A read-only copy in the folder is still replaced, and a game running in Dolphin keeps the old ISO until you stop it.
    - An [Install](Install) folder with the patcher and the latest version's patch, so you can download the repo and drag your vanilla ISO onto `DRAG VANILLA MELEE HERE.bat` without building anything ([how](#install)). The patcher used to only work from a release zip, and since there wasn't one to download, dropping an ISO on the copy in the source just failed with "Missing release-config.bat". The patch is updated at the end of each version, along with compacting the changelog, by the [end-version](.claude/skills/end-version/SKILL.md) skill.

Whew this one was a doozy. Worked with Claude Opus 5.5 on Extra High thought. I wanted to play with worktrees more in this branch, and it pushed me to make more concurrent changes, especially when they kept turning out successful. I grew the features faster than I could validate they were working correctly and created a tremendous amount of work for myself checking everything at the end. Incredibly successful at rapid iteration, but for sure needed to be fine tuned with passovers. I think the amount of features I was able to produce in this section was amazing though. Probably will be sure to keep updates more narrow from now on though. Other notes - I think having a ton of worktrees open at the same time caused more merge conflicts to work through or something, and seemed to consume tokens way faster. Got much better mileage only working one to three features at a time.

### T10 (V1.4.1T10) - *2026-11-08 to 2026-11-23*

- **New events**
    - **Passing Practice** (Doubles): your CPU teammate passes the enemy CPU to you with an aerial, you hit it back, and your teammate jumps up and passes it again. It's for keeping a pass going with a teammate in doubles.
        - Shares Grab Punish Practice's VS team select and saved teams and characters.
        - **Hits** under the match timer counts your hits in a row until the enemy lands or grabs the ledge, with a session best for each percent mode.
        - Pick your teammate's aerial, the enemy's percent (**Frozen %** or **Rising %**), the distance, and your side and facing (D-pad left/right and down). **Reset If Hitstun Ends** ends the volley when the enemy gets out of hitstun, so every hit has to combo.
        - Your teammate reads where the enemy will fly to pick when to jump, how high, when to aerial and which way to drift, then fast-falls, L-cancels and walks back to its spot.
    - **Escape Samus Up-B** (Character-specific Tech): Samus Screw Attacks you on Battlefield, and you SDI out before her last hit launches you.
        - Start on the ground or in the air (D-pad down), anywhere from on top of her to the edge of her hitbox, at any percent, on either side (D-pad left/right).
        - A big SDI count under the match timer turns green when you escape and red when you're launched. The HUD tracks escapes, hits taken and average SDI inputs. **Goal: Punish** also needs you to hit or grab Samus before she can act after landing.
        - **Help** in the menu explains SDI, ASDI, which way to SDI, and why the C-stick can't SDI.
    - **Escape IC Grab (Beta)** (Character-specific Tech): the Ice Climbers grab you on Final Destination and you mash out. No handoffs yet, so Popo just holds you.
        - Your percent (D-pad up/down) sets how long the grab lasts if you don't mash.
        - A big **Mash** count under the match timer shows the inputs the game counted. The HUD shows how long you were held, your best at that percent and your mash speed, and **Session Bests** lists your fastest escape at every percent.
        - **Actionable Flash** (On by default) flashes you yellow, then green as you get out, like Actionable Yellow>Green.
        - **Help** covers what counts as a mash, how to mash faster, and what gets an air release instead of a ground one. [The research notes](notes/ESCAPE-EVENTS-RESEARCH.md#ice-climbers-handoffs-research-for-a-later-version) cover the handoffs for later.
    - **Grabs-ercise** (Minigames): Eggs-ercise with a CPU to grab. Grab and throw it, and it shows up somewhere else; knock it off the top and the next one shows up at once. Hit it and it holds still for half a second, so a follow-up grab (like nair or shine into grab) counts.
        - The CPU stands or shields, or moves across its floor with real controller inputs: walking, running, traveling dash dance, rolling, or a full or half dash dance in place.
        - A timed minute counts your grabs and saves your best. **Free Practice** takes the clock away and adds movement picks, **Fighter Collision** and **CPU Movement** (**Random**, **Still Only** or **Moving Only**).
        - **Success Criteria: Hit** (Free Practice) counts a grab only once you hit the CPU after the throw, for follow-ups like up throw up air. **Hits** counts the juggle, and when it knocks the CPU down it techs or misses with Techchase's **Tyro setting** chances so you can chase it. **CPU Percent** sets its percent, or a random one from 0% to 120%.
        - **Change Stage** and **Change Characters** in the pause menu restart without the character and stage select.
    - **Target Practice** (Minigames, Fox and Falco): shoot small bullseye targets over the stage with your blaster; the next appears as soon as you hit one. See [the doc](docs/TARGET-PRACTICE.md).
        - Targets range from the lowest laser you can shoot off the floor below up to a full hop double jump laser off the highest platform, small enough that a standing laser passes over the lowest ones.
        - A timed minute counts your targets and saves your best, like Eggs-ercise. **Free Practice** takes the clock away.
        - **SH Double Lasers** (Free Practice, Fox only) makes about half the targets high-low pairs over the floor or a platform, for one short hop double laser with B on any of your first three airborne frames.
        - **FH Multi Lasers** (Free Practice) stacks targets for one full hop: **Hi-Hi-Low**, **High-MedHigh**, **High-Medium**, or **High-Low** (shoot at the peak, keep shooting, and fastfall for the lowest second laser). Pick one combo to drill it, or **All Combos** to mix them into about half the targets. See [the combos](docs/TARGET-PRACTICE.md#fh-multi-laser-combos).
        - **Hop Peak Lines** marks where the highest short hop and full hop lasers fly, off the main floor and each platform. The highest laser takes B on your second airborne frame or later, since B on the first lowers the hop. **Short Hop Line Color** and **Full Hop Line Color** pick from the 15 OSD colors (Orange and Teal by default), darker over the main floor and lighter over the top platform. [Slippi Gecko codes](slippi-gecko-codes/hop-peak-lines/README.md) for Fox and Falco draw the same lines in any match (not tested in Dolphin yet).
        - **Lowest Laser Lines** (Off by default) marks where your lowest laser flies off the main floor and each platform, in any of the 15 OSD colors, shaded like the Hop Peak Lines.
        - **Double Jump Height** draws a red line across the stage where a laser at your double jump's peak would fly. It follows you in the air, then holds once you double jump until you land, and hides while you can't double jump.
        - **Target Pointers** (On by default) draws four short lines around each target so it's easy to spot zoomed out.
        - Six legal stages only. **Change Stage** and **Change Character** restart without the character and stage select, and **Counter Position** is shared with Eggs-ercise and Grabs-ercise.
- **Globals and all events**
    - **Actionable Yellow>Green** now covers grab releases, on the ground and in the air.
    - New **Invincibility Stoplight** (Global Overlays page, under Invincibility Overlay, and the Training Lab's Global Visuals): a fighter's last eight invincible frames are four red, then four yellow, and then they're hittable. It covers ledge, respawn and starman invincibility, and dodges, techs and moves that end their own. It skips counters, Yoshi's armor, invincibility that ends with its action (like a waveland's landing) or that an event keeps renewing, and a move's invincibility during hitlag. It works with or without the Invincibility Overlay, and Actionable Yellow>Green still shows over it. A [Slippi Gecko code](slippi-gecko-codes/invincibility-stoplight/README.md) does the same in any match, alongside the Invincibility Overlay and Actionable Yellow-Green codes (not tested in Dolphin yet).
    - New **Disable Dev Debug Menu** (Global Overlays page, development builds only) stops L/R + Z from opening the debug console, and closes it if it's open.
    - New **Randall Timer Minimap** (Global Overlays page, under Randall Overlay, and the Training Lab's Stage Options): on Yoshi's Story, a red arrow rides a dotted track around the match timer, showing where Randall is and which way it's moving. The timer stands for the stage: the arrow goes behind the numbers while Randall is behind the stage, and out past them while it's out on that side (about 5 seconds behind, then 5 out, every 20-second lap). It follows the real Randall, or where it would be with hazards off, on a timer counting up or down, except in a timed match's last 5 seconds. Don't Reset Timers moves down a row. A [Slippi Gecko code](slippi-gecko-codes/randall-timer-minimap/README.md) draws it in any match (not tested in Dolphin yet). See [the doc](docs/RANDALL-TIMER-MINIMAP.md).
- **Event changes**
    - New **Doubles** page of events, after Character-specific Tech. **Grab Punish Practice** (was 2v1 Grab Punish Practice) moved there.
    - New **All Events (Alphabetized)** page, left of Minigames: every event A to Z, with the same high scores and settings. Pages now wrap around (L on Minigames goes to it, R on Doubles comes back), and each list keeps its own place, with the event select opening on the one you used last.
    - **Grab Punish Practice:** grabbing the enemy yourself during the release counts like a hit there: the countdown stops and shows **Regrab** (an Enemy Hit with Release Hit = Success). A grab after they can act shows **Late Regrab**, and the event waits for your throw before it resets.
    - **Techchase**
        - **Player Distance** has a new **Random** choice, anywhere from Right Next To through Medium.
        - New **Player Side** setting (**Left**, **Right** or **Random**, or D-pad left/right) picks which side of the CPU you start on.
        - New **Getup Attack Only** preset: the CPU always misses the tech and getup attacks.
        - **Spotdodge Punish** is now **CPU Followup Action**: right after its tech the CPU can **Spotdodge**, **Roll Away** or **Roll In** (from stage center), **Shine** (Fox and Falco: it jumps out and wavelands), or pick one at **Random**, then it's intangible again like after a tech.
        - A clock in the bottom left shows how long you've been practicing, not counting the pause menu.
    - **Training Lab**
        - On Fountain of Dreams, **Left/Right Platform Height** (Stage Options) holds a platform at any height the game can stop it at, 12.375 to 27.375 in steps of 0.375, replacing the old presets. **Random** stays, **Hidden** now sinks the platform the way the game does, and the platform and its water column move as soon as you change the row. See [the doc](docs/FOUNTAIN-PLATFORMS.md).
        - On Yoshi's Story, Randall now stays with Hazards Off (the Shy Guys still go). A new **Randall** row at the top of Stage Options (On by default) hides it and its platform without stopping it, so the minimap keeps following it, and it stays in step with the timer through savestates.
        - New **Timer 8m Inf Loop** (Session, Off by default) shows the timer as an 8 minute countdown that starts over at 0:00. Both timers show the same moment, so you can switch any time, and Randall is where an 8 minute match has it. See [the doc](docs/RANDALL-TIMER-MINIMAP.md#in-the-training-lab).
    - **Edgeguard Training**
        - D-pad left/right picks the **Side** ledge and restarts.
        - New **Player Up-B Overlay** and **CPU Up-B Overlay** settings (Off by default) draw your character's and the CPU's up-B sweetspots at both ledges, as Up-B Sweetspot and the Up-B Gecko codes do: the ring or dot to up-B from, and the X where you grab. The CPU's is orange. Each is greyed out for a character with no guide.
    - **Low Laser Puff Practice:** new **Lowest Laser Lines** setting (Off by default): for Fox and Falco, red lines where your lowest laser flies off the main floor and each platform, like Target Practice's.
    - **Side-B Sweetspot:** new **Marth** setting turns off his down tilt, so you can practice shortens onto the stage.
    - **Up-B Sweetspot**
        - The rings for aimed up-Bs leave out the angles no stick can aim (Melee reads anything near straight as exactly straight), with a white tick where holding straight sweetspots. The teleports' and Quick Attack's inner ring follows the least tilt that aims each way.
        - New **B0XX Angles** setting: a dot where each of the B0XX's up-B angles sweetspots, instead of the ring.
        - Each character starts from their own spot, so Donkey Kong and Bowser can sweetspot. [The research notes](notes/UPB-SWEETSPOT-RESEARCH.md#start-spots-t10) list the spots.
        - Aimed up-Bs coming down aim at a white bar where the ledge snaps (4.5 above the X for Fox and Falco), since the game grabs as soon as you're falling with the ledge in reach. The ring, B0XX dots, Held / Need and the live line's color follow it. [The research notes](notes/UPB-SWEETSPOT-RESEARCH.md#coming-down-where-the-ledge-snaps-t10) have the numbers.
        - New **Landing Line** setting (Fox and Falco): a pink line for the lowest you can up-B from and still land on the stage. From above it, aim just over the ledge and you land without touching the stage's side. See [the research notes](notes/UPB-SWEETSPOT-RESEARCH.md#the-landing-line-t10).
        - The [Up-B Gecko codes](slippi-gecko-codes/up-b-overlay/README.md) leave out the same gaps and draw the bar, and Falco's gets his 2/3 ring and ticks. Seven new B0XX codes draw B0XX Angles in any match, and two add-ons draw Fox's and Falco's Landing Line.
- **Program changes**
    - The save record is now version 25 (88 bytes), and older saves update on their own. T10's settings use words 72 to 84 and the last spare bits elsewhere, including the core record's last free bit, and version 24 reuses bits Ledgechase dropped in T4. The 88-byte region is now full, with 20 spare bits inside it. Grabs-ercise's and Target Practice's bests aren't in score slots, so Reset Records doesn't clear them. See [the save map](notes/SAVE-DATA-MEMORY-MAP.md).
    - The settings service checks the save extension only when its bytes change, cutting the Blast Zone and Randall overlays' per-frame reads from about 23,000 instructions to 2,400.
    - Events can ask the global actionable cue how far a fighter is from acting (`event_vars->cue_remaining`).
    - New tests for [Passing Practice](tests/test_passing.py), [Grabs-ercise](tests/test_grabercise.py), [Target Practice](tests/test_targets.py), the escape events ([Samus](tests/test_escapesamus.py), [IC](tests/test_escapeic.py)), [All Events](tests/test_all_events.py), the Lab's [Fountain platforms](tests/test_fountain.py) (against the game's own platform code), its [Randall row and Timer 8m Inf Loop](tests/test_lab_session.py) (against the game's own countdown), and [Edgeguard's Up-B Overlays](tests/test_edgeguard.py) (against the Up-B Gecko codes' shapes). Up-B Sweetspot's guides are in [src/upb_guides.h](src/upb_guides.h), shared with Edgeguard. [scripts/laser_heights.py](scripts/laser_heights.py) measures Fox's and Falco's laser heights from the ISO.
    - New [escape events research notes](notes/ESCAPE-EVENTS-RESEARCH.md), and the [up-B research notes](notes/UPB-SWEETSPOT-RESEARCH.md#the-sticks-dead-zones-and-b0xx-angles-t10) now cover the stick's dead zones and the B0XX's angles.

For T10 I'm working with Claude Opus 5.5 Max and Extra High

### T9 (V1.4.1T9) - 2026-11-02

- **New events**
    - **Ledgegrab Speedrun** (Minigames): reach a ledge from a set starting spot in as few frames as possible. It's for finding and drilling your fastest route to the ledge from anywhere on the stage.
        - Pick the goal ledge, one of eight starts (either ledge, center stage, on or under a platform) and which way you face. The D-pad changes them and restarts right away.
        - A big frame counter, with the time beside it, starts on your first input and stops when you grab the goal ledge. Results are colored by how close they are to your Session Best, kept separately for each start, facing and ledge.
        - Markers show the goal and wrong ledges, the camera frames you and the goal ledge, and **Reset Speed** sets how long a result stays up.
        - Any character, on the six legal stages, with Change Stage in the menu.
    - **2v1 Grab Punish Practice** (General Tech): your CPU teammate grabs the enemy CPU, and you punish the enemy (like with a JC up-smash) before they mash out, without hitting your teammate. It's for learning how much time a teammate's grab gives you in doubles.
        - Uses the VS character select in Teams mode, which remembers your last teams and characters.
        - The HUD counts down the frames left in the grab and then the release, shows each result (**Grab Hit**, **Release Hit**, **Escaped** or **Late Hit**) and tracks how often you hit the enemy and your teammate. The count also shows big under the match timer, and the enemy flashes red once they can act.
        - Set where the grab and you start, the enemy's and teammate's percent (0-200%), how fast the CPU mashes (No Mash to Inhuman), which way your teammate faces, and whether a hit during the release counts. **Mashing Info** in the menu explains how long a grab lasts.
    - **Up-B Sweetspot** (Character-specific Tech, under Side-B Sweetspot): start on an angel platform off the ledge and recover with your up-B, while a frozen Marth tipper waits to punish an overshoot. It's for learning the spacing and angle of your character's up-B sweetspot.
        - Every character with a recovery up-B (not Yoshi or Jigglypuff), on the six legal stages.
        - **Line Guides** mark where you grab the ledge, plus a guide for most up-Bs: a ring at its range for aimed ones like Fox's, with a live line for the angle you're holding, or the best spot to start fixed ones like Marth's.
        - The HUD shows your last attempt, your success rate and, for aimed up-Bs, the angle you're holding next to the angle you need.
        - Marth can hold a forward smash or down-tilt tipper, or be turned off. The camera can zoom out like Edgeguard's.
        - New [Slippi Gecko codes](slippi-gecko-codes/up-b-overlay/README.md) draw the same guides for 17 characters in any match (not tested in Dolphin yet).
- **Globals and all events**
    - **Zelda/Sheik toggle** on every event's character select: the Zelda icon now picks Sheik, and **Z** swaps it to Zelda, for CPUs too. A small hint under the name shows what Z will do, and your choice is remembered.
    - **Fixed Zelda and Sheik:** savestates and event resets (including Under Fire's) now keep each form's own data and the form you're in, and transforming no longer turns them invisible while an overlay that tints fighters is on.
    - **Fixed:** quitting with L+R+A+Start could also run the selected pause menu row or flip a setting.
    - **Invincibility Overlay** gives each teammate their own shade of the team color, so an invincible teammate no longer looks like the other team. Lavender is a little darker. A new [Slippi Gecko code](slippi-gecko-codes/invincibility-overlay/README.md) matches it (not tested in Dolphin yet).
    - **Act Oo OSDs** show `--` when you don't act within 20 frames, instead of leaving an old result up.
- **Event changes**
    - **Side-B Sweetspot:** a new HUD panel shows your last attempt and success rate. New **Success Criteria** can require a ledgedash after the sweetspot, and **Knockback** presets choose where hitstun ends (above, level with or below the ledge, close or far).
    - **Edgeguard Training**
        - Fox and Falco CPUs get six side-B recoveries to practice against one at a time (Instant, Ledge Sweetspot, To Ledge, To Main Stage, To Side Plat, Shortest Shorten), plus Firefox / Firebird To Ledge. See [the spacie side-B notes](notes/EDGEGUARD-SPACIE-SIDE-B.md).
        - Luigi recovers on a plan each attempt, can actually use the Cyclone now, and gets Up B Sweetspot and Backflip Jump Sweetspot options.
        - **Knockback Height** and **Knockback Distance** replace Hit Strength, so you choose where the CPU ends up instead of how hard it's hit. Old settings carry over. See [the knockback notes](notes/EDGEGUARD-KNOCKBACK.md).
    - **Low Laser Puff Practice:** a clock in the bottom left shows how long you've been practicing. Characters other than Fox and Falco now time any aerial B (**B Press Start**), like Samus's missiles.
    - **Eggs-ercise:** **Egg Counter Position** moves the egg count to any corner or under the timer. Free Practice can also spawn **Eggs Under Platforms** and **Eggs In The Air**.
    - **Powershield Training:** rolling or spotdodging out of laser stun now counts as a fail.
    - **Under Fire:** new **Remove Fleshy Pillars** setting clears the two pillars beside the ledges, so your moves pass through them.
- **Program changes**
    - The save record is now version 21 (76 bytes, 12 spare). Saves from older Tyro builds update on their own; an older Tyro build can't read the new record and uses defaults until you're back on T9.
    - Events can now use the VS character select.
    - New scripts for the [Up-B](scripts/build_upb_overlay_gecko.py) and [Invincibility](scripts/build_invincibility_gecko.py) Gecko codes, [Side-B knockback presets](scripts/sweetspot_knockback_presets.py) and [fighter ECBs](scripts/fighter_ecb_pose.py), plus an [Edgeguard recovery simulator](tests/recovery_sim.py) and tests for the Gecko codes, the Zelda/Sheik toggle, savestates and Up-B Sweetspot.
    - New [up-B sweetspot research notes](notes/UPB-SWEETSPOT-RESEARCH.md) for every character.
    - Working copies use LF line endings, `build.sh` no longer fails building Ledgedash and Sweetspot at once, `GFX_Start` has a `no_depth` option, and stage ground lookups moved to [src/stage_points.h](src/stage_points.h).

For T9 I was working with Claude Opus 5.5 Extra High

### T8 (V1.4.1T8) - 2026-10-28

- **Program changes**
    - New [scripts/sweetspot_dj_platforms.py](scripts/sweetspot_dj_platforms.py) reads Fox's and Falco's double jump, side-B and ledge-grab numbers and the legal stages' ledges from a vanilla ISO, and prints where the Double-Jump Height Indicator draws on each legal stage. [scripts/build_side_b_dj_height_gecko.py](scripts/build_side_b_dj_height_gecko.py) rebuilds its Gecko codes.
    - New [scripts/build_blast_zone_gecko.py](scripts/build_blast_zone_gecko.py) rebuilds the Blast Zone Overlay Gecko code, and [tests/test_blast_zone_gecko.py](tests/test_blast_zone_gecko.py) runs it in an emulator.
- **Globals and all events**
    - New **Don't Reset Timers** setting on the Global Overlays & Gameplay page, below Randall Overlay after a blank row (Off by default, saved). Normally, loading a savestate puts the match timer back to where it was when you saved, and events that reset to a savestate, like Edgeguard Training, restart their timer every attempt. With it On, the timer keeps counting through loads and resets, so you can see how long you've been practicing (and, say, switch sides after a few minutes). Off keeps the old behavior for timing something from a savestate. Everything else still rewinds: event logic and Lab recordings follow the savestate as before. It uses the spare bit 7 of `TYEX` byte 8, so the save format doesn't change.
    - New **Blast Zone Overlay** setting on the Global Overlays & Gameplay page, the first stage overlay, above Randall Overlay (Off by default, saved). Randall Overlay and Don't Reset Timers each move down a row. On every stage, it draws a crisp red line exactly on the blast zones, with red fading out for a short distance past them. It reads the blast zones every frame, the same numbers the game checks for KOs. It uses a spare bit of the save record (`TYEX` word 20 bit 23), so the save format doesn't change.
        - New [Slippi Gecko code](slippi-gecko-codes/blast-zone-overlay/README.md) that draws the same line and glow on every stage in any match. It passes emulator tests but hasn't been tested in Dolphin yet.
- **Event-specific changes**
    - **Side-B Sweetspot**
        - New **Double-Jump Height Indicator** setting (Off by default, saved). Under each ledge it draws a short line and an X at ledge height above the line's middle. Double jump before your feet fall below the line, drift to the X, and side-B at the peak to sweetspot. Orange for Fox, sky blue for Falco.
            - **The line** is the lowest your feet can be when you double jump and still sweetspot: the double jump's rise (40.2 for Fox, 41.8 for Falco) plus the top of your ledge-grab box (17.5), so 57.5 under the ledge for Fox and 59.3 for Falco. Double jump from it and the blue guide line peaks level with the white one; from below it you can't make it. Fox's line is 1/6 higher because he drops that much during side-B startup.
            - It's two thirds as wide as the double jump can drift either way by its peak: ±10.6 for Fox (the most is 15.9, in 19 frames) and ±12.3 for Falco (18.5, in 22 frames).
            - **The X** is where a full side-B (the range guide's white **0** dot) just reaches the ledge. It draws on top of the white ledge line.
            - It works with the Line Guides on or off, and works out its numbers from your character's live data. It uses a spare bit of the save record, so the save format doesn't change.
        - New **Change Stage** menu: restart on any of the six tournament-legal stages without going back through the character and stage select, like Eggs-ercise, Low Laser and Training Lab. The current stage is greyed out. All of the event's settings are saved, so they carry over.
        - New [Slippi Gecko codes](slippi-gecko-codes/side-b-dj-height-indicators/README.md), one for Fox and one for Falco, that draw the same line and X on the six legal stages in any match. They don't check who is playing, and both can be on at once. Their README lists where the marks land on each stage. They pass emulator tests but haven't been tested in Dolphin yet.
    - **Edgeguard Training**
        - New **Side** setting (saved), second in the menu under Recovery Options: **Random** (the default, as before), **Left** or **Right**. On Left or Right, every attempt starts at that ledge, and the CPU is always launched off that side. It takes effect on the next reset. It uses 2 spare bits of the save record (`TYEX` word 20 bits 24-25), so the save format doesn't change.
        - New **Change Stage** menu, under Change Characters: restart on any of the six tournament-legal stages without going back through the character and stage select. Your characters and saved settings carry over, including the CPU's recovery options.
        - New **Blast Zone Overlay** toggle, under Customize Hit Strength. It's the same setting as the global one, so turning it on here turns it on everywhere.
        - New **Camera** setting, under Blast Zone Overlay: **Normal** (the default) or **Zoomed Out**, the same zoom as Side-B Sweetspot's Camera setting, to see farther offstage. Here, Zoomed Out also always keeps the bottom blast zone in view, 20 units below the line, so you can see how close both characters are to it (turn on Blast Zone Overlay to see the line). The camera still follows the fighters side to side. Normally the camera only goes down as far as the lowest fighter, so the blast zone stays off-screen until someone is about to die. It's saved separately from Side-B Sweetspot's, in a spare bit of the Edgeguard save word, so the save format doesn't change.

For T8 I was working with Claude Opus 5.5 Extra High
<img width="460" height="365" alt="tm-te t8 example" src="https://github.com/user-attachments/assets/3ea9e6be-db4d-411d-ab7b-06e4c6668c42" />

### T7 (V1.4.1T7) - 2026-10-21

- **Globals and all events**
    - **Wavedash OSD** angle now uses the same colors as the timing OSDs: cyan up to 20.0° (nearly perfect; the shallowest angle you can get is about 16.8°), green from 20.1° to 25.0°, yellow from 25.1° to 30.0°, and white from 30.1° up. Before, it was green from 16.8° to 23.6°, yellow up to 30.5°, and white otherwise. A 1f wavedash no longer turns the whole first row green, so the `Wavedash` title keeps the color you picked for the OSD; the frame count is still colored like the other timing OSDs.
    - **Actionable Yellow>Green** now works on all four ledge options, at both under and over 100%: ledge getup, ledge roll and ledge attack go yellow for the last two frames and green when you're back in Wait. Ledge jump goes yellow at the end of its second (airborne) stage and green on your first actionable frame in the air.
        - The [Slippi Gecko code](slippi-gecko-codes/actionable/README.md) for this overlay is updated to match, so the ledge options also work in Slippi.
    - **Act OoWait** now reports after a ledge getup or a ledge roll, labeled `Ledge getup` or `Ledge roll`.
    - **Act OoAttack** now reports after a ledge attack, labeled `Ledge attack`. Like throws, a ledge attack only counts as Act OoAttack, not Act OoWait.
    - **Invincibility Overlay** now tints CPUs lavender instead of gray, which was hard to see. In Techchase and Ledgechase, the **CPU Invincibility Overlay** choice **Gray** is now **Lavender** (still the default; saved choices carry over). CPU hitbox trails stay gray.
- **Event-specific changes**
    - **Edgeguard Training**
        - New **Player Position** setting (saved) for where you start each attempt: **At Ledge** (5 units in), **Close** (15 units in, the original spot and the default), **Halfway** (halfway from the ledge to the middle of the stage) or **Mid Stage** (the middle). Halfway and Mid Stage scale with the stage's size. The CPU is still launched from its usual spot, except on At Ledge, where it's launched from your spot so your bair still sends it out in front of you. It uses 2 spare bits of the Edgeguard save word, so the save format doesn't change.
        - **Samus** now reels in after her grapple connects. Before, she never pressed A again, so she hung on the wall until she dropped into tumble. She also misses it less: she only grapples when her hand will be just under the ledge and outside the stage wall. Before, she could fire with her hand above the ledge (the grapple flew over the stage) or from so close that the game cancelled it. Aimed this way, the reel should end with her on the ledge. The details are in [the Edgeguard character notes](notes/EDGEGUARD-NEW-CHARACTERS.md#samus).

For T7 I was working with Claude Opus 5.5 Extra High

### T6 (V1.4.1T6) - 2026-10-19

- **Program changes**
    - New reusable character selector module ([src/fighter_swap.h](src/fighter_swap.h)) and menu support for custom rows (extra buttons, colored values, stock icons), so other events can get the same Player/CPU Character rows later. Details are in [the mid-event swap notes](notes/MID-EVENT-CHARACTER-STAGE-SWAP.md#implemented-in-t6-player-and-cpu-character).
    - Global Settings saves version 19 of its extension record. Fixed Grid positions use 14 of the 52 spare bytes, the saved Player/CPU costumes use 2 more and the Edgeguard settings use 16, leaving 20. Older saves update automatically with every OSD on Auto, default costumes and default Edgeguard settings.
    - Reading a saved setting no longer re-checks the fields that can't hold a bad value (like the recovery toggles), so every settings read does less work.
    - The character selector can now limit one slot to a list of characters, for events that only support some CPUs.
    - **BETA, relatively untested -** New CPU recoveries for Yoshi, Peach, Luigi, Dr. Mario, the Ice Climbers, Jigglypuff and Samus ([src/recovery.c](src/recovery.c)). They press buttons the way a person does: fresh presses, and mashing at about 10 presses a second (15 with Fast Mashing). The research, the numbers behind each one and a Dolphin test list are in [the Edgeguard character notes](notes/EDGEGUARD-NEW-CHARACTERS.md); [scripts/fighter_move_data.py](scripts/fighter_move_data.py) reads the move heights and timings from the ISO.
    - New [save data memory map](notes/SAVE-DATA-MEMORY-MAP.md): tables showing every saved byte Tyro uses, what owns it, and what's still free.
    - Global Settings pages now go forward with R and back with L. Previously both went forward.
- **Globals and all events**
    - **Change Stage** (Eggs-ercise, Low Laser Puff Practice, Training Lab) now reloads every file for the new match, like the character change does. The load takes a little longer, but changing the stage after changing characters can't crash.
    - **Fastfall Timing OSD** now has three rows: `Fastfall`, then `input #f` (white), the jump frame where your down input started, then `Nf (Mf)`. N is which frame of the fastfall window you acted on, where 1 is the first frame your y velocity is below 0, so a frame-1 aerial that changes your gravity is already counted. M is the jump frame the fastfall took effect on. `(Mf)` also shows in the Practice Panel layout and stays when a hitlag prefix is added. Fastfalls that don't come from a jump, like walking off a ledge or Kirby/Puff multi-jumps, keep the old two-row display.
    - New **Fixed Grid OSD Positions** page in Global Settings (the third page: R twice or L once from Global OSDs). It lists the same OSDs as Global OSDs and lets you put each one in any cell of a 6-row × 5-column grid, shown as `R1 C1` (row 1, column 1).
        - A steps to the next free cell and B to the previous one, through `Auto`. Two OSDs can never share a cell.
        - A placed OSD always uses its cell, even when other OSDs are turned off, and cells you leave empty stay blank, so you can group OSDs with gaps between them.
        - **JC Shine (Fox/Falco)** has its own row. Its cell stays empty when you're not playing Fox or Falco.
        - **Reset All to Auto** puts every OSD back on Auto. Press A twice; B or moving off the row cancels.
    - **Fixed Grid** now fits six rows: the grid moved up a little and the rows are slightly closer. OSDs on Auto still fill only the top two rows, ten per page, so if you don't place anything the grid looks the same as before, just higher. With cells placed, Auto OSDs start after your last placed OSD in the top two rows, and CPU OSDs start on their own page, labeled **CPU OSDs** instead of tagging every cell. The page label moved between rows 2 and 3.
    - The character select now remembers the Player and CPU **costume colors** across restarts, along with the characters it already remembered. A saved color comes back only with the character it was picked for; restricted events that force a different character still use its default color.
    - Empty `--` Fixed Grid cells use a smaller placeholder that's freed once the OSD shows a result, so the bigger grid doesn't use more of Melee's text memory.
- **Event-specific changes**
    - **Training Lab**
        - New **Player Character** and **CPU Character** rows at the top of the **Session** tab can let you hot swap characters in the middle of a training lab session. Left/Right picks a character in its default color, in my tier list order (Fox, Marth, Jigglypuff, Falco, Peach, Sheik, ...). X/Y cycles that character's costume colors. The name is drawn in the costume's color, with its stock icon next to it. Press A to restart the match with both picks without going back through the character select.
        - Your Lab settings carry over like they do for Change Stage, except the CPU's recovery options (kept only if the CPU stays the same) and Character RNG (kept only if both characters stay the same). Recordings and saved positions are cleared.
        - The two characters can't end up in the same costume: picking the other slot's character skips its color.
        - Picking Zelda as the CPU now gives you Zelda. (The character select still turns a Zelda CPU into Sheik.)
        - A recovering CPU playing Yoshi, Peach, Luigi, Dr. Mario, the Ice Climbers, Jigglypuff or Samus now uses the new Edgeguard recoveries instead of the game's own CPU, and the **Recovery Options** menu works for them.
    - **Edgeguard Training**
        - The event name is now cyan on the event select screen.
        - Settings are saved: Player Percent, Hit Strength, all six Custom Hit Strength values, and the Recovery Options of each CPU (every CPU keeps its own).
        - New **Change Characters** menu with the same Player Character and CPU Character rows as the Training Lab. The player can be anyone; the CPU list only has the characters the event supports.
        - **BETA, very unrefined and mostly untested -** Seven new CPUs: **Yoshi** (double jump high or low, air dodge to the ledge or stage, egg toss), **Peach** (float to the stage or low by the ledge, Parasol, Bomber, float aerials), **Luigi** (mashed Cyclone, Green Missile with the game's own misfires, up B), **Dr. Mario** (mashed Dr. Tornado, Cape stall, up B), the **Ice Climbers** (Belay when Nana is close, mashed Squall Hammer otherwise), **Jigglypuff** (jumps to stay high or low, Pound, aerials at you) and **Samus** (bomb jumps, grapple, Screw Attack). Each has its own Recovery Options. These haven't been tested in Dolphin yet; see [the notes](notes/EDGEGUARD-NEW-CHARACTERS.md#testing-in-dolphin).
        - Ice Climbers: resets no longer switch off Nana's AI, and she now follows Popo instead of you after a reset.
    - **Under Fire - Ledgestall Training**
        - New **Lava Overlay** setting (Off by default, saved). It hides the lava's model and draws a see-through orange overlay at the same height on top of the stage and your character, so you can still see the hand grab through it on the ledge after the lava rises. The lava still rises and hurts exactly as before. It uses a spare bit of the save record, so the save format doesn't change.

For T6 I was working with Claude Opus 5.5 (mostly on Medium, with Extra High use for the character swapping and OSD layout, and Max for attempting to add new characters to Edgeguarding)

### T5 (V1.4.1T5) - 2026-10-18

- **Program changes**
    - Moved the investigation, audit and guide notes from the repo root into [notes/](notes/), and added [a deferred design for custom OSD ordering](notes/ORDERING-GLOBAL-OSDS.md).
    - Added [an investigation of swapping characters or stages mid-event](notes/MID-EVENT-CHARACTER-STAGE-SWAP.md): a quick restart straight back into the event works for any character or stage; an instant in-match swap is only practical for one pair (e.g. Fox↔Falco) using Melee's Zelda/Sheik transform.
- **Globals and all events**
    - Fixed Grid and Practice Panel OSD cells that belong to a CPU now have a small grey **CPU** tag, so a CPU's block of cells (which never updates if the CPU doesn't wavedash, shine, etc.) can't be mistaken for frozen duplicates of your own OSDs. Turning on **Override CPU OSDs Off** still hides them entirely.
    - Every match now starts on OSD page 1. Previously the page chosen in the global OSD menu (or left over from the last match) carried into the next match, which could hide your Wavedash/character-specific cells on a page you weren't looking at.
    - Split the Global Settings menu into two pages, **Global OSDs** and **Global Overlays & Gameplay**, switched with L/R. The OSD page is regrouped (movement/tech, Act Oo*, shield/escape, punish, ledge/items) with the two OVERRIDE rows in the bottom-right corner below a blank line.
    - New Global Settings controls: **A** steps a setting forward, **B** steps it backward, **Start** saves and exits, X/Y still change the OSD display. (Previously Start stepped backward and B exited, and R didn't actually turn the page.)
    - Renamed the **Act OoLag** and **Act OoAirborne** menu entries to **Act OoWait** and **Act OoJump**, matching how they show up in game.
    - Added a **Randall Overlay** (Global Overlays & Gameplay page, and Training Lab > Stage Options on Yoshi's Story). It draws Randall's platform and a cloud outline on top of everything, so you can always see where he is on his track, even while he's behind the stage. The platform line comes from Randall's live collision, so it matches exactly where you can land. It will not work with stage hazards off.
    - Randall Overlay is also available as a standalone **Slippi Gecko code** for netplay/vanilla Melee: see [slippi-gecko-codes/randall-overlay](slippi-gecko-codes/randall-overlay/README.md). It's visual only, so it can't desync.
    - Fixed Global Settings checkboxes keeping the other page's ON/OFF state after an L/R page switch (for example Randall Overlay showing ON next to "Off" until first pressed). Every checkbox is now set from its own setting whenever the page is drawn.
    - The Global Overlays & Gameplay page is grouped into **character overlays**, **character gameplay** (Infinite Shields) and **stage overlays** (Randall Overlay), separated by blank rows.
    - The yellow/green actionable overlay now also covers throws: after your forward/back/up/down throw, you get the yellow warning and green flash at the exact frame the throw animation ends and you can move again (weight-dependent throw speeds included). Character-special throws like DK's cargo carry and Kirby's swallow aren't covered. The Actionable Slippi Gecko code got the same change.
    - New **Act OoAttack** OSD (Global OSDs page next to Act OoWait, and Training Lab > Action Timing OSDs). After a grounded attack (jab, tilts, smashes, dash attack) or a throw, it shows the attack and how many frames after becoming actionable you started your next action: **1f** cyan, **2f** green, **3f** yellow, **4f+** red, with the attack's hitlag in front when it hit (e.g. `4hl->2f`). It counts acting out of IASA and out of the Wait/crouch after the animation ends, including a buffered frame of walk/turn/crouch like Act OoWait does. Every throw is covered, including ones like Fox's up-throw that end in Wait; throws were removed from Act OoWait so they only show up here. Starts Off; its color is saved in the extension save block.
    - OSD colors went from 7 to 15: added **Orange, Pink, Purple, Teal, Lime, Gold, Sky Blue and Lavender** after Magenta, in the Global OSDs page and Training Lab. Existing color choices are unchanged. If you open the save in an older Tyro build, a new color shows as the closest original one (e.g. Teal as Cyan).
    - The angle diagram in the Wavedash OSD and the Wavedash/Ledgedash HUDs is now the bottom half of the octagon, drawn bigger, since a wavedash always points down and the top half never got used.
- **Event-specific changes**
    - **Eggs-ercise**
        - Free Practice's count-up timer now always starts at 0:00, whether you start the event in Free Practice or switch to it from the menu. Switching mid-challenge restarts the match, which also fixes the timer getting stuck on a big **5** if you switched during the final countdown.
        - New **Change Stage** menu (under Retry): restart on any of the six tournament-legal stages without going back through the character and stage select. A timed run starts over; Free Practice stays on with its saved egg settings.
    - **Under Fire - Ledgestall Training**
        - Renamed the **Under Fire** event to **Under Fire - Ledgestall Training** on the event select screen and in its pause menu, so it's clear the event is about refreshing ledge invincibility.
    - **Low Laser Puff Practice** ([details](docs/LOW-LASER-PUFF.md))
        - Every character can play it now, not just Fox and Falco. For characters other than Fox/Falco, the timing readout is named **Neutral-B Start** and times your first aerial neutral-B.
        - It opens the stage select instead of always using FD. Positions are worked out from each stage's own floor and platforms, and they're built for the six legal stages (FD, Battlefield, Dream Land, Yoshi's Story, Fountain of Dreams, Pokémon Stadium).
        - **Puff Position** adds **On Left/Top/Right Plat** and **Under Left/Right Plat**. Platforms a stage doesn't have show as (N/A) and get skipped. Far/Center Left/Right scale to the stage's width (FD keeps its exact old spots), and on Fountain, Puff rides the moving platform.
        - New **Puff Height** setting: **Grounded** (default), **Short Hop**, **Full Hop**, **Short Hop + Double Jump**, **Full Hop + Double Jump**. It lifts Puff above whichever position you picked, using heights worked out from Puff's own jump values.
        - Puff Position and Puff Height are both saved to the memory card.
        - Saved the on/under-platform coordinates for each legal stage as a reference in [notes/LEGAL-STAGE-PLATFORMS.md](notes/LEGAL-STAGE-PLATFORMS.md), with a script to regenerate them from the ISO.
        - New **Change Stage** menu: restart on any of the six legal stages without going back through the character and stage select. Puff Position, Puff Height and the OSD toggles carry over (a platform position the new stage doesn't have uses Center for that match); Puff's percent resets.
    - **Training Lab**
        - New **Change Stage** row in the **Stage/RNG** tab: restart on any of the six legal stages without going back through the character and stage select. Your Lab settings come with you: CPU behavior, DI/SDI, tech and getup chances, counters (including Advanced Counter), shields, percents and locks, camera/HUD/model/collision displays, game speed, Info Display, Hitbox Trails, Custom TDI, Custom OSDs, Action Log, Character RNG and recovery options. Recordings and saved positions are cleared because they belong to the old stage, and the old stage's own options (Stadium transformation, Fountain platform heights) don't carry.
        - New **Reset to Default Settings** in the **Session** and **Exit** tabs: puts every unsaved Lab setting back to how a fresh Lab starts, without leaving the match. Recordings, saved positions and saved preferences (Controls, overlays, OSD colors, Input Display) are kept.

For T5 I was working with Claude Opus 5.5 (mostly on Medium, with Extra High use for some research on character and stage swapping)

### T4 (V1.4.1T4) - 2026-10-15

- **Program changes**
    - Change the game/save ID from `TYRE01` to `TMTE01`, for Training Mode Tyro Edition :3
    - Made use of some unutilized event-storage available on the memory card slot to expand preference storage for events, without cannibalizing any pre-existing memory or event-score slots.
    - Highlighted events with Tyro-specific changes in cyan on the event select screen. The dark cyan ones I haven't put quite as much effort into making improvements.
- **Globals and all events**
    - Added **L + R + A + Start** shortcut to exit any event during gameplay or from menus, with normal cleanup and score saving; analog triggers are supported.
    - Added a global **A-Smash Release** OSD so that you can get timing feedback for how quickly you're able to let go of A when doing a smash attack.
    - Added an octagonal stick-direction diagram beside the angle in the global Wavedash OSD and Wavedash/Ledgedash HUDs. The display makes it much easier to understand what the degree means at a glance.
    - Set up logic so that in-event OSD overrides and overlays can disable the global settings you have so you don't have to exit and go back to the global menu to turn helpful/conflicting osds/overlays on/off. 
    - Made every event that I worked on (except Training Lab) remember settings that you use via the memory card.
    - Fixed the Powershield OSD, which wasn't accurately reading what frame you shielded on and wouldn't tell you if you got a successful powershield.
- **Event-specific changes**
    - **Training Lab** ([details](docs/STADIUM-TRANSFORMATIONS.md))
        - Got the Pokémon Stadium transformation selection working without having to turn Hazards On. Selected stages will go through the transitions to get to them and then stay frozen until you change settings.
    - **Attack on Shield / Reversal** ([details](docs/SHIELD-TRAINING.md))
        - Created an updated menu, adding Techchase distance presets.
        - Attack on Shield: Add a 1–5 shield-hit reaction count, Infinite Shields override, Shield DI In/Out, all five short-hop aerials and Spotdodge Shine.
        - Reversal: Remember the selected attack; add Grab, Run Up JC Grab that tracks the player, and Spotdodge Shine.
    - **Ledgedash** ([mechanics notes](docs/LEDGEDASH-MECHANICS.md))
        - Rename GALINT to **Any GALINT**; added **4 / 7 / 10 GALINT** minimums as alternate success criteria in case you want to be more strict on yourself.
        - Improved the HELP descriptions, detailing input, hand-circle timing and GALINT.
        - Add local Hitbox Trails and replaced my invincibility highlighting with **Highlight Dropped Invincibility** overlay, a red pulse that shows you when you take too long and become tangible again.
    - **Techchase**
        - Creates a new list of nine saved chance presets so you can easily swap around without having to fine tune every single percentage every time.
        - Added a new mode where you can have the CPU drop onto a side or top platform instead of on the ground with you, so you can practice platform techchasing too. Gave a drop height setting too so hopefully any character can take advantage of it.
        - Added a Spotdodge Punish setting that makes the CPU do an instant spotdodge after their tech option so you can practice punishing the spot dodge instead of the actual tech.
        - Add a local CPU Invincibility Overlay color to make it easier to see when they are invincible; overrides the global CPU invincibility overlay.
        - Saves preexisting settings like OSD, reset, invisibility and camera-mode choices, but manual percentages and camera coordinates remain session-only.
    - **Ledgechase** ([mechanics notes](docs/LEDGEDASH-MECHANICS.md))
        - An all new event that lets you choose a cpu opponent to try to fight their options from ledge.
        - Randomizes the CPU between regular get up from ledge, roll up from ledge, ledge jump, ledge attack, and even included experimental ledge hop and LedgeDash options.
        - Has a CPU 100% option so that you can see the slower animations, too
        - Tried to make flexible options for what the CPU does after their ledge option so they'll do hopefully anything you want to do. Doing attacks from ledge and trying to do falco ledgehop double laser are experimental and not finely tuned, especially not across the entire roster. There are separate settings for aerial and grounded actions, so you can have something like a falco mixing you up between ledge hop dair and ledgedash shine.
        - Added a local CPU Invincibility Overlay color so you can see what frame to punish a little easier; overrides the global CPU invincibility overlay.
    - **Powershield** ([details](docs/POWERSHIELD-TRAINING.md))
        - Added Yellow>Green overlay that shows the first frame you are actionable after laser hitstun/shieldstun/powershield.
        - Added OSD to see exactly what frame you Act out of Laser (ignoring shielding late or walking out of laser), as well as the newly corrected Powershield OSD. Also works for shieldstun so you can see how quickly you're wavedashing out of blocking the laser too.
    - **Side-B Sweetspot**
        - Semi-bugfix qol change - Reset the event after landing on stage or platforms following Side-B, instead of you needing to realize the event wasn't going to reset and jump off stage to kill yourself.
        - Created a camera zoom setting so that you can see yourself off the sides of the stage more easily on small stages like Yoshi's, instead of having to gauge where you were through the spyglass.
    - **Low Laser Puff Practice** ([details](docs/LOW-LASER-PUFF.md))
        - An all new Character-specific Tech event for Fox/Falco. Just plants a fixed startup-crouch Puff to practice shooting the lowest of low lasers without the fake-gratification of hitting the puff-crouch-idle (which is a little taller and has an easier timing)
        - Includes neutral laser/fastfall OSDs so you can see what timing you're hitting for the lasers
        - Might end up adding more characters/flavors to this event, but with these OSDs I think it sets up the best kind of groundwork to practice any laser heights.
    - **Under Fire**
        - low key totally overhauled this event to make it actually useful and worth playing and actually do something unique to practice over just ledgedash event.
        - Event now restarts automatically after hits/deaths instead of spitting you back to the event menu.
        - Changed high score from being timer-based to being count-based for how many perfect ledge refreshes you can do, so the "startup" of the event doesn't feel like wasted time.
        - Retains Session Best score that displays on screen through resets and updates/saves your high score when you exit the event.
        - Gave the event a proper menu, with options to turn off local Hitbox Trails so they're not in the way of seeing your model, and a custom overlay to highlight Dropped Invincibility which will override the global character invincibility overlay to make your mistakes more clear.
        - Created a setting to hide move animations, so that when you're trying to refresh with Fox/Falco you can see your character model more clearly instead of the flames.
        - You can now switch from the left side ledge to the right side ledge! It wasn't possible to practice refreshing on both sides in this event before. Works like ledgedash event where you can either change the setting manually or use the Dpad left-right. Also works as a nice shortcut to reset the event faster.
        - Added two event-specific OSDs to show what frame you drop off ledge (telling you if you hit the frame-perfect you need), and show you how close you were to getting a perfect refresh.

For T4 I was working with ChatGPT Sol 6.1 (mostly on High, some Medium and Ultra use)

### T3 (V1.4.1T3) - 2026-10-09

- Remember the selected event and page across sessions, restoring the cursor and scroll position on boot.
- Add numbered Fox/Falco Side-B Sweetspot distance guides that include drift, with a saved Enable Line Guides toggle defaulting to On.
- Extend the Invincibility Overlay to Marth and Roy's active grounded and aerial counter windows.
- Rework the Training Lab menu with eight category tabs, clearer option rows, descriptions and submenu previews, and apply/cancel value pickers; retain parent selections, shortcuts and existing saves.

### T2 (V1.4.1T2) - 2026-10-07

- Add saved Fixed Grid and Practice Panel OSD layouts with reserved feature positions, retained results and manual paging; Fixed Grid shows ten OSDs per page, while Practice Panel includes three previous timing results.
- Add saved OSD title colors and previews in both editors, plus separate CPU and all-OSD overrides in reorganized Global Settings menus.
- Simplify timing OSDs with compact frame counts, smaller arrows, colored hitlag/turnaround context and best-frame-relative colors; extend Act OoWait to landing and direct recovery exits.
- Replace Fox/Falco Act OoShine predictions with confirmed Jump Out Of Shine results, turnaround context and failure detection; give Jump Out Of Shine and JC Shine separate layout slots and histories, with corrected hitlag handling.
- Clarify Wavedash feedback with explicit hop types and duration-based colors, and add explicit L-cancel Success/Missed feedback.
- Fix corrupted, duplicated and overlapping OSD text by correcting native color encoding, row replacement and text sizing, with regression coverage.
- Add global Very Fast and Instant hitbox trails with player/team colors, translucent history, subfighter/projectile support and reliable cleanup across resets, restores and scene changes.
- Add a player-colored Invincibility Overlay for ledge, respawn, dodges, moves and Yoshi's double-jump armor, with reliable protection detection and rendering across respawns.
- Add Actionable Yellow>Green recovery cues and red Missed L Cancel / Run Turnaround diagnostics, with corrected detection and cue priority.
- Add full-health Infinite Shields for main fighters and subfighters.
- Expand Ledgedash with Attack/Dash goals, ledge selection, Protection Highlight, four success criteria and criterion-aware statistics; add configurable ground/platform egg targets and preserve reset behavior and randomized targets through regrabs.
- Save Ledgedash and Eggs-ercise event settings and add Reset Event Settings to both events; also correct Ledgedash's frame-advance button lookup.
- Remember human and CPU character choices across unrestricted events and saved sessions, using local fallbacks for events with required fighters.
- Consolidate saved settings into the existing 44-byte record, preserving scores, OSD choices and colors while saving every Lab overlay condition and migrating earlier Tyro settings.
- Fix memory-card crashes during settings saves and save creation by deferring saves to the initialized card service, guarding native save handling and correcting game-ID relocation.
- Centralize version metadata and give Tyro a separate disc/save identity, save caption, versioned release filenames, cross-platform patchers and matching banner/symbol-map names.
- Make partial builds rebuild modules after version/identity changes and stop ISO updates when a C module fails to compile.

### T1 (v1.4.1 T1) - 2026-09-25

- Add Eggs-ercise hitbox trails and Very Fast / Instant decay options in Eggs-ercise and Training Lab.
- Add Tyro Edition names, version labels and banners, with corrected in-game banner colors.
- Remove the restriction on AI-assisted contributions from the development guidelines.

## Changes From the Original
- New Training Lab Features:
    - Recording:
        - Reworked recording UI. Allows re-saveing existing recordings with different percents or positioning.
        - Savestates now require holding DPad right, preventing accidental savestates.
        - Set chances for slots during random playback.
        - Option to auto-restore state when the CPU performs a counter action.
        - Takeover HMN or CPU playback at any point.
        - Press DPad left/right when browsing savestates to quickly change pages.
        - Savestates can now always be saved. (May cause crashes if you save during special moves).
        - Option for the CPU to counter on hit or recording end during playback.
        - Play a recording slot as a counter action.
        - Resave Positions option will start the recording from a new position, without removing inputs.
        - Prune Positions option will start the recording from a new position, truncating inputs.
        - Re-Record mode will allow your to record over a previously recorded slot using playback takeover.
        - Start Paused option will only start the replay on your first input.
        - Add random additional percent when loading a state.
        - Slot Management menu - delete, copy, and edit slots.
    - CPU Options:
        - Random custom DI option. The CPU will pick a random option from your custom TDI.
        - CPU Shield angling options.
        - Added Wavedash counter actions.
        - Tech animations can be set invisible after they are distinguishable.
        - Added usmash OoS and all specials moves as counter actions.
        - All special moves can be used as counter actions.
        - Neutral jump action, set as the default.
        - SDI and ASDI options.
        - SDI is now set by number of inputs rather than by chance.
        - SDI and mashing are set to none by default.
        - Move CPU option.
        - Choose a port to control the CPU option.
        - CPU will use random TDI after custom TDI ends.
        - Option to reverse Custom TDI if on the other side of the player.
        - Tech lockout option. This prevents the CPU from teching in quick succession.
        - Tech trap option. This prevents the CPU from teching for a short window after being hit.
        - Added dash through and dash back counter actions.
        - Option to force shielded projectiles to always be powershielded.
    - Other Changes:
        - Alter set OSDs with the OSD menu in the lab.
        - Alter character RNG - choose misfire, nana throws, peach pulls and fsmash, and GnW hammer.
        - Added advanced counter actions - manually choose counter actions for each specific hit.
        - Added "Freeze CPU" option to freeze a CPU's hitboxes in place.
        - Set a chance to wait in miss tech.
        - Added shield health option.
        - Added new shortcut system, currently only supporting frame advance (Press Y then A in the menu).
        - Hitboxes are colored by ID and sorted by priority.
        - Game speed option.
        - Color overlays.
        - Lock percents.
        - Hazard toggle.
        - Hide stage model.
        - Item grab range display.
        - Show input and info displays for both HMN and CPU.
        - Mirror recordings.
        - The overlay, taunt, and input display options are saved to the memcard.
        - R can be used as a frame advance button.
        - Stage options to control stadium transformations and FOD platform heights.
        - Custom action state OSDs.
    - Import Menu Changes:
        - Fixed glitches when importing using a port other than port 1.
        - Fixed Sheik/Zelda transformations when loading.
        - Recordings are now filtered by the selected HMN character.
        - Cursor can now wrap.
        - Deleting replays too fast will no longer crash.
- Ledgedash Event Changes:
    - Colours have been updated to be colourblind friendly.
    - The airdodge angle is now consistent with other events.
    - Invincible grab hitboxes show like other hitboxes.
    - Added reset delay option.
    - Camera is now consistent across reset options.
    - HUD now updates and displays every frame.
    - Game speed option.
    - Swap sides on auto reset option.
    - Option to always maintain full ledge invincibility while on the ledge.
    - The GALINT frame is now correct if ledgedashing without refreshing.
    - Will no longer immediately reset on aerial.
    - Option to show current state as an overlay.
    - Sopo is used instead of both climbers.
- New Edgeguard Event:
    - Replaces Armada Shine event.
    - Learn the basics of edgeguarding Fox, Falco, Marth, Sheik, and Falcon!
    - Adjust the options the opponent uses to change the difficulty or practice specific situations.
    - Choose between preset values or manually adjust hit angle, knockback, and damage.
- OSD Changes:
    - Act OoWait OSD will trigger even with intermediate buffered actions such as a frame of walk.
    - Removed Max OSDs and Recommended OSDs options, replacing with a new OSD Position option.
    - Wavedash OSD now shows if it was a short hop or full hop.
    - Removed broken OSDs, rewriting the most important ones.
    - Added new glide toss, aerial out of double jump, special out of jump, and double jump out of jump OSDs.
    - Added new lockout timer OSDs.
    - Added new Fighter-Specific Tech OSDs with:
        - Spacies: Act OoShine and Shorten Frame.
        - Peach: Act OoFloat.
        - Yoshi: Egg Toss angle and strength.
- Bugfixes/Small Changes:
    - **Fixed cpu acting too late out of sakurai angle and other non-knockdown hits (such as fox drill).**
    - Updated to UCF 0.84 (Allows practicing with dashback out of crouch).
    - All trigger-based functionality can now be performed with analog-only triggers.
    - Nametags will now show up in C events.
    - Slow down advanced camera with R.
    - DIDraw will now show for sheik and after throws.
    - System inputs in info display will now work for ports other than port 1.
    - The lab now saves a minor savestate on boot.
    - Act OoHitstun now works after being hit by falco laser.
    - The powershield event has been rewritten and given a new laser height option.
    - Adjustable timing in Amsah tech event.
    - Jump actions no longer make the CPU self-destruct.
    - Various OSDs have been fixed.
    - Lightshield now works in recordings.
    - Added successful counters to the LCancel and Wavedash events.
    - Fix CPU DI on back throws and moves that send backwards.
    - Can now use lightshield L with DPad to adjust percents.
    - CPUs now DI DK cargo throw.
    - Samus homing missiles will target the CPU.
    - Nana will not drop shield when Popo's shield is hit.
    - Added the polling drift fix.
    - Deleting replays too fast will no longer crash.
    - Every character can be used in Amsah Tech training.
    - Removed the maximum distance in Reversal training.
    - Added getup attacks and dash attack to Reversal training.
    - Added option to move to the platform in Reversal training.
    - Infinite shields now applies to nana.
- Work in progress:
    - Reaction Tech Chase Event
    - Improving the savestate format
- Developer Features:
    - Simple and easily reproducible builds on Windows and Linux.
    - Simple to add new events - no need to touch ASM.
    - Fast recompilation on Linux using make.
    - Simplified and performant [tool](https://github.com/AlexanderHarrison/gc_fst) to extract and rebuild ISOs.
 
Shouts out to Lambardi for this gem clowning on my insane amount of settings <3
<img width="1279" height="1071" alt="tm-te hud ui" src="https://github.com/user-attachments/assets/d0ca98b1-ae42-4713-bc4c-1fc6efc2286d" />


