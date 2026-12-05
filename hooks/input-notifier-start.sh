#!/bin/bash
# Notifica audio one-shot quando Claude attende input (cross-platform)
# macOS: afplay, Windows/Git Bash: PowerShell beep, Linux: noop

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

exit 0
