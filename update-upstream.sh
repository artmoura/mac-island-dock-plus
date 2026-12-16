#!/usr/bin/env bash
# Brings the original mod's newest version into the fork:
#   ./update-upstream.sh        updates
#   ./update-upstream.sh -n     only tells whether there is a new version
# Cuts from the new version what the fork doesn't use (tools/slim.py: the other
# languages, the manual), puts it on the "upstream" branch and merges it into
# the branch you are on. Git applies the fork's changes again by itself; what
# the original changed in the pet, which the fork doesn't have, stays out
# (tools/keep-removed.py); when another change no longer fits, the merge stops
# with the conflicts listed. A merge that fits is compiled (./check.sh) before it
# is committed, and the result goes to the clipboard for Windhawk's editor.
set -euo pipefail
cd "$(dirname "$0")"

mod=mac-island-dock
file=mac-island-dock-fork.wh.cpp
only_check=0
[ "${1:-}" = "-n" ] && only_check=1

branch=$(git symbolic-ref --quiet --short HEAD) || {
    echo "Você não está em um branch." >&2
    exit 1
}
if [ "$branch" = upstream ]; then
    echo "Rode a partir do branch do fork, não do \"upstream\"." >&2
    exit 1
fi

tmp=$(mktemp)
trap 'rm -f "$tmp" "$tmp.slim" "$tmp.crlf"' EXIT
curl -fsSL --retry 3 "https://raw.githubusercontent.com/ramensoftware/windhawk-mods/main/mods/$mod.wh.cpp" -o "$tmp"
latest=$(sed -n 's|^// @version *||p' "$tmp" | head -1 | tr -d '\r')
current=$(git show upstream:"$file" | sed -n 's|^// @version *||p' | head -1 | tr -d '\r')
echo "versão do autor: ${latest:-?}  |  base do fork: ${current:-?}"
if [ -z "$latest" ]; then
    echo "Não achei a versão no arquivo baixado." >&2
    exit 1
fi
if [ "$latest" = "$current" ]; then
    echo "Nada novo."
    exit 0
fi
if [ $only_check = 1 ]; then
    echo "Há versão nova: $latest."
    exit 0
fi

if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
    echo "Há mudanças não registradas no git; registre-as antes." >&2
    exit 1
fi
# A branch that doesn't have the current base in it (the fork from before
# 3.5.0) would conflict everywhere: its changes were made on another source.
if ! git merge-base --is-ancestor upstream HEAD; then
    echo "O branch \"$branch\" não tem a base atual do original ($current)." >&2
    echo "Atualize a partir do branch que foi refeito sobre ela." >&2
    exit 1
fi

if ! python -I tools/slim.py "$tmp" "$tmp.slim"; then
    echo "A versão $latest mudou um trecho que o tools/slim.py corta (acima)." >&2
    echo "Ajuste o script e rode de novo; nada foi alterado." >&2
    exit 1
fi
# The repository keeps LF; the fork keeps CRLF, like Windhawk's editor.
sed 's/\r*$/\r/' "$tmp.slim" > "$tmp.crlf"

git checkout -q upstream
if ! { cp "$tmp.crlf" "$file" && git commit -qam "Upstream mac-island-dock $latest"; }; then
    git checkout -q -- "$file" || true
    git checkout -q "$branch"
    echo "Não consegui registrar a versão $latest no branch \"upstream\"." >&2
    exit 1
fi
git checkout -q "$branch"

if ! git -c merge.conflictStyle=diff3 merge --no-commit --no-ff upstream \
        >/dev/null 2>&1 &&
    ! { [ "$(git diff --name-only --diff-filter=U)" = "$file" ] &&
        python -I tools/keep-removed.py "$file" && git add "$file"; }; then
    echo >&2
    echo "A versão $latest mudou trechos em que o fork mexe:" >&2
    git diff --name-only --diff-filter=U | sed 's/^/  arquivo: /' >&2
    grep -n '^<<<<<<<' "$file" | sed 's/:.*//; s/^/  conflito na linha /' >&2
    echo "Resolva-os, rode ./check.sh e faça o commit (git commit)." >&2
    echo "Para desistir e voltar ao que era: git merge --abort" >&2
    exit 1
fi

echo "Mudanças do fork reaplicadas sobre a $latest. Compilando para conferir..."
if ! ./check.sh "$file"; then
    echo >&2
    echo "A mescla encaixou, mas não compila. Corrija, rode ./check.sh e" >&2
    echo "faça o commit (git commit). Para desistir: git merge --abort" >&2
    exit 1
fi
# -n: the commit's hook would only compile the same source again.
git commit -qn -m "Merge of the original's $latest into the fork"
echo "Versão $latest mesclada e registrada."
if command -v powershell.exe >/dev/null 2>&1; then
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File ./deploy.ps1 || true
fi
