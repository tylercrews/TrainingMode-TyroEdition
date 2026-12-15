#! /usr/bin/env bash
# Puts the current version's release patch in Install/, so a download of the repo can patch a vanilla ISO
# without building anything. Run it right after `./build.sh <iso> release`, at the end of a version (the
# end-version skill does both). It first checks that the patch turns the vanilla ISO into that release build.
set -eo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/project-config.sh"
cd "${tyro_project_root}"

iso="${1}"
if [[ -z "${iso}" || ! -f "${iso}" ]]; then
    echo "Usage: $0 <path/to/vanilla/melee.iso>" >&2
    exit 1
fi

release_dir="build/releases/${tyro_release_name}"
patch="${release_dir}/patch.xdelta"
if [[ ! -f "${patch}" || ! -f "${tyro_output_iso}" || "${patch}" -ot "${tyro_output_iso}" ]]; then
    echo "Error: ${tyro_output_iso} isn't a release build. Run ./build.sh ${iso} release first." >&2
    exit 1
fi

if [[ "$(uname)" =~ MSYS|MINGW ]]; then xdelta="bin/xdelta.exe"; else xdelta="xdelta3"; fi
check="build/install-patch-check.iso"
trap 'rm -f "${check}"' EXIT
${xdelta} -dfs "${iso}" "${patch}" "${check}"
if ! cmp -s "${check}" "${tyro_output_iso}"; then
    echo "Error: the patch doesn't turn ${iso} into ${tyro_output_iso}." >&2
    exit 1
fi

cp "${patch}" "${release_dir}/release-config.bat" "${release_dir}/release-config.sh" Install/
echo "Install/ now patches a vanilla ISO into ${tyro_output_iso}"
