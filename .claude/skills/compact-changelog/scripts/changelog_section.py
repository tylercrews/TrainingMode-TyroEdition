"""Extract, check or replace the README changelog section of the version in progress.

The version is TM_VERSION in version.h. Its section runs from the `### ...(<TM_VERSION>)...` heading to the next
`### ` or `## ` heading, so older versions and the rest of the README are never touched.

    python changelog_section.py extract [--out FILE]   # print or save the current section
    python changelog_section.py check OLD NEW           # what the rewrite dropped, and the size change
    python changelog_section.py replace NEW              # splice NEW into README.md in place of the section
"""
import argparse
import pathlib
import re
import subprocess
import sys


def repo_root():
    out = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if out.returncode == 0:
        return pathlib.Path(out.stdout.strip())
    here = pathlib.Path.cwd()
    for p in [here, *here.parents]:
        if (p / "version.h").exists():
            return p
    sys.exit("can't find the repo root (no git, no version.h)")


def current_version(root):
    m = re.search(r'#define\s+TM_VERSION\s+"([^"]+)"', (root / "version.h").read_text(encoding="utf-8"))
    if not m:
        sys.exit("no TM_VERSION in version.h")
    return m.group(1)


def read(path):
    # newline="" keeps the file's own line endings; the repo is LF.
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def section_bounds(text, version):
    lines = text.splitlines(keepends=True)
    start = next((i for i, l in enumerate(lines) if l.startswith("### ") and f"({version})" in l), None)
    if start is None:
        sys.exit(f"no '### ... ({version})' heading in README.md")
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith(("### ", "## "))), len(lines))
    return lines, start, end


def bold_terms(text):
    return {t.strip() for t in re.findall(r"\*\*(.+?)\*\*", text)}


def link_targets(text):
    return set(re.findall(r"\]\(([^)\s]+)\)", text))


def prose(text):
    """Paragraph lines outside the bullet list, like the user's own closing notes."""
    keep = []
    for line in text.splitlines():
        s = line.strip()
        if s and not s.startswith(("-", "*", "#", "<")) and not line.startswith((" ", "\t")):
            keep.append(s)
    return keep


def stats(text):
    bullets = sum(1 for l in text.splitlines() if l.lstrip().startswith("- "))
    return len(text.split()), bullets, len(text.splitlines())


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("extract")
    e.add_argument("--out")
    c = sub.add_parser("check")
    c.add_argument("old")
    c.add_argument("new")
    r = sub.add_parser("replace")
    r.add_argument("new")
    args = ap.parse_args()

    root = repo_root()
    readme = root / "README.md"
    version = current_version(root)

    if args.cmd == "extract":
        lines, start, end = section_bounds(read(readme), version)
        section = "".join(lines[start:end])
        if args.out:
            with open(args.out, "w", encoding="utf-8", newline="") as f:
                f.write(section)
            print(f"{version}: README.md lines {start + 1}-{end} -> {args.out}")
        else:
            sys.stdout.write(section)

    elif args.cmd == "check":
        old, new = read(args.old), read(args.new)
        ow, ob, ol = stats(old)
        nw, nb, nl = stats(new)
        print(f"words {ow} -> {nw} ({100 * nw // max(ow, 1)}%), bullets {ob} -> {nb}, lines {ol} -> {nl}")
        problems = 0
        for label, fn in (("bold names", bold_terms), ("links", link_targets)):
            gone = sorted(fn(old) - fn(new))
            if gone:
                print(f"\n{label} in OLD but not NEW (each should be a deliberate drop):")
                for g in gone:
                    print(f"  - {g}")
        missing = [p for p in prose(old) if p not in new]
        if missing:
            problems += 1
            print("\nthe user's own paragraphs changed or went missing (keep them word for word):")
            for p in missing:
                print(f"  - {p[:100]}...")
        if not new.lstrip().startswith("### ") or f"({version})" not in new.splitlines()[0]:
            problems += 1
            print(f"\nNEW should start with the same '### ... ({version})' heading")
        untested = new.count("not tested in Dolphin yet")
        if untested:
            print(f"\n'not tested in Dolphin yet' still appears {untested} times")
        sys.exit(1 if problems else 0)

    elif args.cmd == "replace":
        text = read(readme)
        lines, start, end = section_bounds(text, version)
        new = read(args.new)
        if not new.endswith("\n"):
            new += "\n"
        if end < len(lines) and not new.endswith("\n\n"):
            new += "\n"  # keep a blank line before the next heading
        out = "".join(lines[:start]) + new + "".join(lines[end:])
        with open(readme, "w", encoding="utf-8", newline="") as f:
            f.write(out)
        print(f"replaced {version}'s section (README.md lines {start + 1}-{end})")


if __name__ == "__main__":
    main()
