#!/usr/bin/env bash
# Checks a mod for compile errors with Windhawk's own compiler and flags,
# without installing it: ./check.sh [file.wh.cpp]
# The two targets (64 and 32 bits) are compiled at the same time.
set -uo pipefail
file="$(cd "$(dirname "${1:-mac-island-dock-fork.wh.cpp}")" && pwd)/$(basename "${1:-mac-island-dock-fork.wh.cpp}")"
compiler="/c/Program Files/Windhawk/Compiler"
cd "$compiler"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
targets="x86_64-w64-mingw32 i686-w64-mingw32"
for target in $targets; do
    ./bin/clang++.exe -fsyntax-only -x c++ -std=c++23 -target "$target" \
        -DUNICODE -D_UNICODE -DWINVER=0x0A00 -D_WIN32_WINNT=0x0A00 \
        -D_WIN32_IE=0x0A00 -DNTDDI_VERSION=0x0A000008 \
        -D__USE_MINGW_ANSI_STDIO=0 -DWH_MOD -DWH_EDITING -DWIN32_LEAN_AND_MEAN \
        -Iinclude -include windhawk_api.h \
        -Wno-pragma-pack -Wno-pragma-system-header-outside-header \
        "$file" > "$out/$target" 2>&1 &
done
wait
failed=0
for target in $targets; do
    echo "== $target"
    if grep -qE "error" "$out/$target"; then
        grep -E "error" "$out/$target"
        failed=1
    else
        echo "ok"
    fi
done
exit $failed
