#!/usr/bin/env python3
"""RW01-RW04: la regola dei comandi nel worktree torna nel contesto (#7254, 5/12/2026).

Una sessione isolata in `.claude/worktrees/` rifiuta i comandi che non sa verificare. La regola la dava solo
/inizio, e si perdeva dopo un compact o una rotazione: circa 1.360 rifiuti in 14 giorni.

RW01 dopo EnterWorktree, hooks/hub.py post mette la regola in additionalContext.
RW02 con un altro strumento (Bash, Edit) né hub post né l'hook da solo portano la regola.
RW03 `regola-worktree.py riga` stampa la regola sotto .claude/worktrees/ e tace fuori.
RW04 settings.json manda EnterWorktree a hub post, e session-start.sh lancia la riga sotto .claude/worktrees/.

Con --avvelena ogni controllo riceve una copia del repository rotta nel punto che sorveglia, e deve fallire col
suo codice (VELENI).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SEGNO = "WORKTREE: questa sessione è isolata"


def _lancia(argv, stdin="", cwd=None):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    env.pop("ARTURO_HUB_TABELLA", None)
    return subprocess.run([sys.executable, *argv], input=stdin, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", cwd=cwd, env=env, timeout=60)


def _hub_post(repo: Path, dati: dict) -> str:
    r = _lancia([str(repo / "hooks" / "hub.py"), "post"], json.dumps(dati))
    try:
        uscita = json.loads(r.stdout or "{}")
    except ValueError:
        return r.stdout
    return str((uscita.get("hookSpecificOutput") or {}).get("additionalContext") or "")


def prova(repo: Path) -> list[str]:
    rossi = []
    contesto = _hub_post(repo, {"tool_name": "EnterWorktree", "tool_input": {"name": "x"},
                                "hook_event_name": "PostToolUse"})
    if SEGNO not in contesto:
        rossi.append(f"RW01 dopo EnterWorktree hub post non porta la regola: {contesto[:200]!r}")

    for dati in ({"tool_name": "Bash", "tool_input": {"command": "ls"}, "hook_event_name": "PostToolUse"},
                 {"tool_name": "Edit", "tool_input": {"file_path": "x.txt"}, "hook_event_name": "PostToolUse"}):
        contesto = _hub_post(repo, dati)
        diretto = _lancia([str(repo / "hooks" / "regola-worktree.py")], json.dumps(dati)).stdout
        if SEGNO in contesto or SEGNO in diretto:
            rossi.append(f"RW02 la regola esce anche dopo {dati['tool_name']}")

    base = Path(tempfile.mkdtemp(prefix="arturo-rw."))
    try:
        dentro = base / "progetto" / ".claude" / "worktrees" / "lavoro"
        fuori = base / "progetto"
        dentro.mkdir(parents=True)
        script = str(repo / "hooks" / "regola-worktree.py")
        r_dentro = _lancia([script, "riga"], cwd=str(dentro))
        r_fuori = _lancia([script, "riga"], cwd=str(fuori))
        if SEGNO not in r_dentro.stdout:
            rossi.append(f"RW03 sotto .claude/worktrees/ la riga manca: {r_dentro.stdout[:200]!r} {r_dentro.stderr[-200:]!r}")
        if r_fuori.stdout.strip():
            rossi.append(f"RW03 fuori dal worktree la riga esce: {r_fuori.stdout[:200]!r}")
    finally:
        shutil.rmtree(base, ignore_errors=True)

    impostazioni = json.loads((repo / "settings.json").read_text(encoding="utf-8"))
    matcher = [g.get("matcher", "") for g in impostazioni["hooks"]["PostToolUse"]
               if any("hub.py post" in h.get("command", "") for h in g.get("hooks", []))]
    if not any("EnterWorktree" in m.split("|") for m in matcher):
        rossi.append(f"RW04 settings.json non manda EnterWorktree a hub post: {matcher}")
    avvio = (repo / "hooks" / "session-start.sh").read_text(encoding="utf-8")
    if "*/.claude/worktrees/*) passo \"$ARTURO_CODICE/hooks/regola-worktree.py\" riga" not in avvio:
        rossi.append("RW04 session-start.sh non lancia la regola sotto .claude/worktrees/")
    return rossi


# (caso, file, giusto, rotto)
VELENI = [
    ("RW01", "hooks/hub.py", '        ("EnterWorktree", None, "hooks/regola-worktree.py", [], 5, None),\n', ""),
    ("RW01", "hooks/regola-worktree.py", 'dati.get("tool_name") != "EnterWorktree"', 'dati.get("tool_name") == "EnterWorktree"'),
    ("RW02", "hooks/regola-worktree.py", 'dati.get("tool_name") != "EnterWorktree"', "False"),
    ("RW03", "hooks/regola-worktree.py", "        if in_worktree(os.getcwd()):\n", "        if True:\n"),
    ("RW03", "hooks/regola-worktree.py", r'r"[/\\]\.claude[/\\]worktrees[/\\][^/\\]+"', 'r"$^"'),
    ("RW04", "settings.json", "|Skill|EnterWorktree\"", "|Skill\""),
    ("RW04", "hooks/session-start.sh", "  */.claude/worktrees/*) passo", "  */.claude/worktree/*) passo"),
]


def avvelena(repo: Path) -> int:
    morsi = []
    for caso, rel, giusto, rotto in VELENI:
        copia = Path(tempfile.mkdtemp(prefix="arturo-rw-veleno."))
        try:
            shutil.copytree(repo / "hooks", copia / "hooks", ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copytree(repo / "bin", copia / "bin", ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copy2(repo / "settings.json", copia / "settings.json")
            f = copia / rel
            testo = f.read_text(encoding="utf-8")
            if giusto not in testo:
                print(f"VELENO {caso} {rel}: il testo giusto non c'è più")
                continue
            f.write_text(testo.replace(giusto, rotto, 1), encoding="utf-8")
            rossi = prova(copia)
            if any(r.startswith(caso) for r in rossi):
                morsi.append(caso)
                print(f"MORDE {caso} {rel}")
            else:
                print(f"NON MORDE {caso} {rel}: {rossi}")
        finally:
            shutil.rmtree(copia, ignore_errors=True)
    print(f"VELENI_ROSSI={','.join(morsi)} veleni={len(VELENI)}")
    return 0 if len(morsi) == len(VELENI) else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--avvelena", action="store_true")
    argomenti = parser.parse_args()
    if argomenti.avvelena:
        return avvelena(Path(argomenti.repo))
    rossi = prova(Path(argomenti.repo))
    for r in rossi:
        print(r)
    print("OK RW01-RW04" if not rossi else f"ROSSI {len(rossi)}")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
