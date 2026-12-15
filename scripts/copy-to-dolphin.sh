#!/usr/bin/env bash

# Copies the built ISO to the Dolphin games folder named on the first line of `dolphin_games_folder`
# (gitignored) in the main checkout's root, which every worktree shares. See CLAUDE.md.
# Exit status: 0 copied, or the file says `none`; 1 the copy failed; 2 there's no `dolphin_games_folder` yet.

source "$(dirname "${BASH_SOURCE[0]}")/project-config.sh" || exit 1

main_root="$(dirname "$(git -C "${tyro_project_root}" rev-parse --path-format=absolute --git-common-dir)")"
config="${main_root}/dolphin_games_folder"
if [ ! -f "${config}" ]; then
    echo "No ${config}: ask whether to copy builds to Dolphin (its games folder, or none)." >&2
    exit 2
fi

# Tolerate CRLF, surrounding spaces and the quotes Explorer's "Copy as path" adds.
dest="$(head -n 1 "${config}" | tr -d '\r"' | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
if [ "${dest,,}" = "none" ]; then
    echo "Not copying to Dolphin: dolphin_games_folder says none."
    exit 0
fi
if [ -z "${dest}" ] || [ ! -d "${dest}" ]; then
    echo "Error: Dolphin games folder '${dest}' (from ${config}) doesn't exist." >&2
    exit 1
fi

iso="${tyro_project_root}/${tyro_output_iso}"
if [ ! -f "${iso}" ]; then
    echo "Error: ${iso} hasn't been built." >&2
    exit 1
fi

# Copy beside the target, then rename over it: Dolphin never sees a half-written ISO, a failed copy leaves the
# old one alone, and mv -f replaces a read-only target.
target="${dest}/${tyro_output_iso}"
if cp -f "${iso}" "${target}.part" && mv -f "${target}.part" "${target}"; then
    echo "copied ${tyro_output_iso} to ${dest}"
else
    rm -f "${target}.part"
    echo "Error: couldn't replace ${target}. 'Device or resource busy' means Dolphin is running it:" \
        "stop the game in Dolphin, then run scripts/copy-to-dolphin.sh again." >&2
    exit 1
fi
