"""Collect what the user typed to Claude Code in this repo during the version in progress.

Claude Code keeps each session's transcript in ~/.claude/projects/<repo path with every non-alphanumeric character
turned into '-'>/*.jsonl (worktree sessions get their own folders that start with the same name). This pulls the
user's own messages out of them, oldest first, without tool output, so the reasons they gave for each change, in
their own words, are in one file.

    python extract_prompts.py --out prompts.md [--since YYYY-MM-DD]

--since defaults to the day the current TM_VERSION first appeared in version.h.
"""
import argparse
import datetime
import json
import pathlib
import re
import subprocess
import sys

SKIP_PREFIXES = ("<", "Caveat:", "[Request interrupted")
SKIP_PARTS = ("This session is being continued", "tool_use_id")


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8").stdout.strip()


def version_start(root):
    m = re.search(r'#define\s+TM_VERSION\s+"([^"]+)"', (root / "version.h").read_text(encoding="utf-8"))
    if not m:
        return None
    dates = git("log", "--format=%as", f'-S"{m.group(1)}"', "--", "version.h").splitlines()
    return dates[-1] if dates else None


def transcript_dirs(root):
    slug = re.sub(r"[^A-Za-z0-9]", "-", str(root.resolve())).lower()
    base = pathlib.Path.home() / ".claude" / "projects"
    return [d for d in base.iterdir() if d.is_dir() and d.name.lower().startswith(slug)] if base.exists() else []


def user_texts(entry):
    if entry.get("type") != "user" or entry.get("isMeta") or entry.get("isSidechain"):
        return []
    content = entry.get("message", {}).get("content")
    if isinstance(content, str):
        texts = [content]
    elif isinstance(content, list):
        texts = [b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text"]
    else:
        texts = []
    out = []
    for t in texts:
        t = t.strip()
        if t and not t.startswith(SKIP_PREFIXES) and not any(p in t for p in SKIP_PARTS):
            out.append(t)
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--since")
    args = ap.parse_args()

    root = pathlib.Path(git("rev-parse", "--show-toplevel") or ".")
    since = args.since or version_start(root)
    if not since:
        sys.exit("pass --since YYYY-MM-DD (couldn't find when TM_VERSION changed)")
    since_ts = datetime.datetime.fromisoformat(since).replace(tzinfo=datetime.timezone.utc)

    # Transcripts are filed under the main checkout's path, and a worktree's folder name starts with it.
    common = git("rev-parse", "--path-format=absolute", "--git-common-dir")
    dirs = transcript_dirs(pathlib.Path(common).parent if common else root)
    if not dirs:
        sys.exit("no Claude Code transcripts found for this repo under ~/.claude/projects")

    rows, seen = [], set()
    for d in dirs:
        for f in d.glob("*.jsonl"):
            for line in f.open(encoding="utf-8", errors="replace"):
                try:
                    entry = json.loads(line)
                    ts = datetime.datetime.fromisoformat(entry.get("timestamp", "").replace("Z", "+00:00"))
                except (ValueError, TypeError):
                    continue
                if ts < since_ts:
                    continue
                for t in user_texts(entry):
                    if t not in seen:
                        seen.add(t)
                        rows.append((ts, f.stem[:8], t))
    rows.sort()
    with open(args.out, "w", encoding="utf-8") as w:
        for ts, session, t in rows:
            w.write(f"### {ts:%Y-%m-%d %H:%M} ({session})\n{t}\n\n")
    print(f"{len(rows)} prompts since {since} from {len(dirs)} transcript folder(s) -> {args.out}")


if __name__ == "__main__":
    main()
