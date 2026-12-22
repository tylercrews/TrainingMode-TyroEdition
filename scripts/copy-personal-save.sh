#!/usr/bin/env bash

# Copies my Tyro save file to this checkout's root as Tyro-Personal-TMTE-Save-File-<date>.gci and deletes the older
# dated copies there, so the repo holds the settings I play with as of the latest version. The end-version skill runs
# it and commits the copy. The save's path is on the first line of `personal_save_file.txt` (gitignored) in the main
# checkout's root, which every worktree shares. See the end-version skill.
# Exit status: 0 copied, or the file says `none`; 1 the copy failed; 2 there's no `personal_save_file.txt` yet.

source "$(dirname "${BASH_SOURCE[0]}")/project-config.sh" || exit 1

main_root="$(dirname "$(git -C "${tyro_project_root}" rev-parse --path-format=absolute --git-common-dir)")"
config="${main_root}/personal_save_file.txt"
if [ ! -f "${config}" ]; then
    echo "No ${config}: ask where the save file is (or none)." >&2
    exit 2
fi

# Tolerate CRLF, surrounding spaces and the quotes Explorer's "Copy as path" adds.
save="$(head -n 1 "${config}" | tr -d '\r"' | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
if [ "${save,,}" = "none" ]; then
    echo "Not copying the save: personal_save_file.txt says none."
    exit 0
fi
if [ -z "${save}" ] || [ ! -f "${save}" ]; then
    echo "Error: save file '${save}' (from ${config}) doesn't exist." >&2
    exit 1
fi

# A GCI is a 64-byte header, starting with the game ID, then whole 8 KiB blocks. Checking both catches a path to
# another game's save, like vanilla Melee's GALE or Community Edition's GTME, and a file cut short.
size="$(wc -c < "${save}")"
if [ "$(head -c 6 "${save}")" != "${tyro_game_id}" ]; then
    echo "Error: ${save} isn't a ${tyro_game_id} save (its header starts '$(head -c 6 "${save}")')." >&2
    exit 1
fi
if [ "${size}" -le 64 ] || [ $(( (size - 64) % 8192 )) -ne 0 ]; then
    echo "Error: ${save} is ${size} bytes, not a 64-byte header and whole 8 KiB blocks." >&2
    exit 1
fi

name="Tyro-Personal-TMTE-Save-File-$(date +%F).gci"
target="${tyro_project_root}/${name}"
if ! cp -f "${save}" "${target}" || ! cmp -s "${save}" "${target}"; then
    echo "Error: couldn't copy ${save} to ${target}." >&2
    exit 1
fi
echo "copied ${save} to ${name}"

for old in "${tyro_project_root}"/Tyro-Personal-TMTE-Save-File-*.gci; do
    if [ -f "${old}" ] && [ "${old}" != "${target}" ]; then
        rm -f "${old}" && echo "deleted the older copy $(basename "${old}")"
    fi
done
