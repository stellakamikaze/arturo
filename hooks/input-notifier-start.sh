#!/bin/bash
# Suono e notifica quando Claude attende input (cross-platform)
# Suono: macOS afplay, Windows/Git Bash PowerShell beep. Notifica: macOS osascript, Linux notify-send.

# Dentro Volta (Herdr, HC_TERMINAL_ID) suona già Volta, col suo avviso: un evento, un suono (4/12/2026).
# ARTURO_SUONO_VOLTA=1 rimette il suono anche lì.
if [[ -n "${HC_TERMINAL_ID:-}" && "${ARTURO_SUONO_VOLTA:-0}" != 1 ]]; then
  exit 0
fi

# Detect platform e comando notifica
if [[ "$OSTYPE" == "darwin"* ]]; then
  "${ARTURO_SUONO_CMD:-afplay}" /System/Library/Sounds/Sosumi.aiff 2>/dev/null &
elif [[ "$OSTYPE" == "msys" || "$OSTYPE" == "cygwin" ]]; then
  pwsh -NoProfile -Command "[console]::beep(800,300)" 2>/dev/null || powershell -NoProfile -Command "[console]::beep(800,300)" 2>/dev/null &
fi

# La notifica di sistema (7/12/2026, #7113): il suono non dice quale sessione aspetta, e un permesso in una
# finestra coperta resta lì per ore. Il titolo porta il nome del progetto, il testo cosa aspetta.
# ARTURO_NOTIFICA=0 la spegne; ARTURO_NOTIFICA_CMD sostituisce osascript o notify-send nel banco.
[[ "${ARTURO_NOTIFICA:-1}" == 0 ]] && exit 0
DATI=$(cat 2>/dev/null)
# Il tipo e la cartella dal JSON dello hook. Senza python3 resta solo il suono.
export PYTHONIOENCODING=utf-8  # su Windows la pipe è in cp1252 (U08 di test_hook_utf8)
LETTI=$(printf '%s' "$DATI" | python3 -I -X utf8 -c '
import json, os, sys
try:
    d = json.load(sys.stdin)
except Exception:
    d = {}
tipo = str(d.get("notification_type") or "")
cartella = str(d.get("cwd") or os.getcwd()).replace("\\", "/").rstrip("/")
# Un worktree di Arturo (<progetto>/.claude/worktrees/<nome>) porta il nome del progetto.
if "/.claude/worktrees/" in cartella:
    cartella = cartella.split("/.claude/worktrees/")[0]
nome = cartella.rsplit("/", 1)[-1] or "Claude"
print(tipo)
print(nome)
' 2>/dev/null) || exit 0
TIPO=$(printf '%s\n' "$LETTI" | sed -n 1p)
NOME=$(printf '%s\n' "$LETTI" | sed -n 2p)
case "$TIPO" in
  *permission_prompt) TESTO="Aspetta un tuo permesso" ;;
  idle_prompt) TESTO="Ha finito e aspetta una tua risposta" ;;
  *) TESTO="Aspetta una tua risposta" ;;
esac
TITOLO="Arturo · ${NOME:-Claude}"

if [[ "$OSTYPE" == "darwin"* ]]; then
  # Titolo e testo passano come argomenti, mai dentro lo script: un apice nel nome non lo rompe.
  "${ARTURO_NOTIFICA_CMD:-osascript}" -e 'on run argv' -e 'display notification (item 2 of argv) with title (item 1 of argv)' \
    -e 'end run' "$TITOLO" "$TESTO" >/dev/null 2>&1 &
elif [[ "$OSTYPE" == "linux"* ]] && command -v "${ARTURO_NOTIFICA_CMD:-notify-send}" >/dev/null 2>&1; then
  "${ARTURO_NOTIFICA_CMD:-notify-send}" "$TITOLO" "$TESTO" >/dev/null 2>&1 &
fi

exit 0
