# Puts the fork's source on the clipboard, to paste into Windhawk's editor
# (open the mod there, Ctrl+A, Ctrl+V, Ctrl+B). Windhawk no longer ships a
# command-line tool to compile a mod from outside.
#   powershell -ExecutionPolicy Bypass -File deploy.ps1
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$source = Join-Path $here 'mac-island-dock-fork.wh.cpp'
Set-Clipboard -Value ([IO.File]::ReadAllText($source, [Text.Encoding]::UTF8))
"Copiado. No editor do Windhawk: Ctrl+A, Ctrl+V, Ctrl+B."
