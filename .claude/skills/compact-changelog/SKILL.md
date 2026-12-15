---
name: compact-changelog
description: Compacts the README changelog section of the version in progress (TM_VERSION in version.h), and only that section. It merges redundant bullets, cuts repeated and stale detail, keeps and adds the reasons for each change, and rewrites it in the user's voice, using their own prompts from past Claude Code sessions. Use it whenever the user asks to compact, tighten, clean up, dedupe, shorten or make readable the README changelog, feature list, release notes or "the T<N> section", even if they don't say "compact". The end-version skill runs it when a version wraps up before merging to main.
---

# Compact the current version's changelog

During a version, every change adds or edits a changelog bullet, each in its own session and often in parallel
worktrees. No session sees the whole section, so by the end it says the same things several times: a shared
setting described in both events, a Gecko code in its feature's bullet and again in a bullet of its own, one
line style explained in four places. It also picks up interim history no player saw ("instead of how it worked
two days ago") and long mechanics better left to the linked docs. This skill turns it back into something a
player can skim: what's new, why, in the user's words.

CLAUDE.md's "README changelog" rules still apply. This skill is how to follow them when tightening a whole
section at once.

## Scope

Change only the current version's section, from its `### T<N> (<TM_VERSION>)` heading to the next heading.
Leave older versions alone (CLAUDE.md), along with My Settings and BUGS/FEATURES TO INVESTIGATE. Inside the
section, keep the user's own paragraphs after the bullet list (their notes on how the version went) word for
word. They already are the user's voice. `scripts/changelog_section.py` extracts and splices just this section,
so nothing else in the README can move.

## Steps

Use the session's scratchpad for the working files (`$S` below).

1. **Extract** the section:
   `python .claude/skills/compact-changelog/scripts/changelog_section.py extract --out $S/old.md`
2. **Gather the reasons and the voice.**
   - `python .claude/skills/compact-changelog/scripts/extract_prompts.py --out $S/prompts.md` collects what the
     user typed to Claude Code since this version started. It's the best source there is: most changes began
     as a prompt that says why, in the user's own words. Read all of it.
   - The commit subjects since the version bump also carry reasons:
     `git log --no-merges --format=%s <bump commit>..HEAD`.
   - The user's own README writing: "My Settings", the closing notes under each version, the BUGS/FEATURES list,
     and T4 (they organized that one themselves).
3. **Inventory before writing.** In scratch, list every feature in the section. Under each, list its facts and
   every other bullet that repeats one of them. Note the reason, where it came from, and any facts that look
   stale (a default that changed later, a "not tested yet" the user has since tested). Your merges come from
   this list. Rewriting bullet by bullet would keep the same repeats.
4. **Rewrite** the section into `$S/new.md` (see the next sections).
5. **Check**: `python .claude/skills/compact-changelog/scripts/changelog_section.py check $S/old.md $S/new.md`
   lists the bold names and links that disappeared, flags a change to the user's paragraphs, and prints the
   size change. Every item it lists should be something you dropped on purpose (usually a duplicate). If not,
   put it back.
6. **Replace**: `python .claude/skills/compact-changelog/scripts/changelog_section.py replace $S/new.md`, then
   `git diff --stat` should show README.md and nothing else.
7. **Commit** without asking. It's docs only, so it needs no build or tests (CLAUDE.md). Stage only README.md,
   with a message like "compacting the t11 readme changelog". Then tell the user, briefly, what you merged,
   what you dropped, and anything you weren't sure of, so they can push back.

## What to merge and what to cut

- **One bullet per feature.** Merge bullets about the same feature: two bullets on one menu page, or a setting
  plus its menu move plus its Training Lab row. A feature with several parts can be one bullet with sub-bullets.
- **Say a shared fact once, where it lives.** A setting shared by two events is described in the event that
  owns it, and the other event says "(shared with X)". A cross-cutting change, like one line style used by four
  overlays or "draws behind the fighters" added to many, gets a single Globals bullet that names everything it
  covers.
- **Gecko codes.** When a version adds many, one Globals bullet with a sub-bullet (and link) per code reads
  better than repeating "in any match, netplay and replays included" in every feature. Then the feature bullets
  don't repeat it. When there are only a few, a link in the feature's bullet is enough. Pick one way per section.
- **Interim history.** A feature that's new in this version has no "before" for players. Drop "it used to ...
  earlier this version", but keep the reason, reworded as a design reason. For example, "That replaced one set
  of lines that moved to whatever floor was under you, which flickered" becomes "Every floor in reach gets its
  own lines, so they don't flicker as you move over and under platforms." For a feature from an earlier version,
  the "before" is the reason, so keep it. This is CLAUDE.md's "no bugfix bullets for an event that's new in the
  current version", applied to every feature.
- **Detail players don't need.** Bit counts and save word numbers go: link the save map instead. So do
  frame-exact geometry and per-character tables a linked doc already has, and edge cases that behave the way
  anyone would expect. Keep what a player uses: names, defaults, ranges, frame windows, "(saved)", and what
  carries over from an old setting.
- **"(not tested in Dolphin yet)"** comes out only when the user says the version is tested. Otherwise it stays.
- **Keep** every in-game setting name in **bold**, spelled as in the game, and the links to docs, notes and Gecko
  READMEs (once per target is enough).

## Reasons

Every bullet that had a reason keeps it. Tightening never drops a reason (CLAUDE.md). The user asked for this
because the reasons are what make the changelog sound like them. Where the prompts or commits give a reason the
bullet lacks, add it. Don't invent one, and don't force one onto a change that explains itself.

## Voice

The changelog tells a player what changed, so features stay in "you" statements: "you can see where...". The
user's own register, from My Settings and their prompts, is plain, casual and direct, with short sentences and
concrete reasons, sometimes in the first person:

- "I suck at shield drops and I'm working on them now."
- "makes things feel more snappy"
- "because it feels more intuitive"
- "it's too obnoxious"
- "less confusing to me"
- "gray full hop is less attention grabbing and i think the sky blue for jumping compliments really well"

So:

- Reuse their wording for a reason when the prompts have it. It's the closest thing to their voice. A light
  first person is fine where the reason is their own preference ("they still don't feel right to me").
- Keep any line they wrote themselves as it is ("Gotta do something for the falcbros to get into 20XX.").
- Don't add slang they didn't use, made-up anecdotes, or marketing words ("powerful", "seamless", "robust").
- Cut filler: "now", "new" stacked on top of "New", and "so that you can" where "so you can" says it.

## Structure and length

Keep the usual headings: **New events**, **Globals and all events**, **Event changes** (a sub-list per event,
alphabetical) and **Program changes**. Within Globals, put menus and controls first, then overlays, then OSDs,
then the Gecko codes. A bullet should read in a breath or two, usually one to three sentences. A big new event
or feature can have a few sub-bullets. Aim for brevity, but a setting name, a reason or a fact a player needs
matters more than any word count.
