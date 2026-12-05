#!/usr/bin/env python3
"""La regola dei comandi in una sessione isolata nel worktree, rimessa nel contesto quando serve (#7254, 5/12/2026).

Perché: una sessione isolata in `.claude/worktrees/` rifiuta i comandi che non sa verificare ("too complex to
verify", "names git", "points git at"). La regola la dava solo /inizio, e si perdeva dopo un compact o una
rotazione: in 14 giorni, sulle tre macchine di chi mantiene Arturo, circa 1.360 rifiuti di questo tipo.

Due usi:
- `regola-worktree.py riga`: dall'avvio (hooks/session-start.sh, anche dopo un compact). Stampa la regola se la
  cartella corrente sta sotto `.claude/worktrees/`, altrimenti tace;
- senza argomenti: PostToolUse dentro hooks/hub.py post. Dopo EnterWorktree mette la regola in additionalContext;
  con ogni altro strumento tace.

Solo libreria standard, Python 3.8 o successivo.
"""
from __future__ import annotations

import json
import os
import re
import sys

REGOLA = (
    "WORKTREE: questa sessione è isolata in un worktree, e la guardia rifiuta i comandi che non sa verificare. "
    "Non mettere un altro comando sulla riga di un heredoc, né la parola git dentro un heredoc. "
    "Niente cicli con git, niente `git -C` verso un'altra cartella, niente variabili di shell al posto di un "
    "percorso, niente codice in linea con `python3 -` o `-c`. "
    "Scrivi lo script con Write e lancialo con `python3 <percorso assoluto>`, un git per chiamata, "
    "il corpo di una PR con `gh pr create --body-file`."
)

SOTTO_WORKTREE = re.compile(r"[/\\]\.claude[/\\]worktrees[/\\][^/\\]+")


def in_worktree(cartella: str) -> bool:
    return bool(SOTTO_WORKTREE.search(cartella or ""))


def main(argv) -> int:
    # Su Windows, lanciato da solo, lo stdout di una pipe è cp1252 e "è" uscirebbe storpiata.
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except (ValueError, OSError):
            pass
    if argv[:1] == ["riga"]:
        if in_worktree(os.getcwd()):
            print(REGOLA)
        return 0
    try:
        dati = json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}")
    except ValueError:
        return 0
    if not isinstance(dati, dict) or dati.get("tool_name") != "EnterWorktree":
        return 0
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": REGOLA}},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
