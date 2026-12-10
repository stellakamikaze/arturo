#!/usr/bin/env python3
"""GI01-GI09: git init nella cartella della config chiede conferma (10/12/2026, segnalazione n. 111, #6841).

Su un secondo Mac con Arturo come plugin, Claude ha fatto git init in ~/.claude e ha committato la cartella
intera: sessioni, cronologia, backup di .claude.json. Poi l'ha unita e mandata al repository di sync del
primo Mac. block-dangerous.py ora chiede conferma (regola config-git) a un git init nella config che non è
già un repository.

  GI01  cd ~/.claude && git init: chiede.
  GI02  git -C ~/.claude init: chiede.
  GI03  git init -b main ~/.claude: chiede.
  GI04  git init lanciato dentro la config: chiede.
  GI05  git init "$CLAUDE_CONFIG_DIR" con una config personalizzata: chiede.
  GI06  git init in una cartella di progetto: non chiede (invariante).
  GI07  git init nella config che è già un repository (Arturo come clone, l'Orsa): non chiede (invariante).
  GI08  git status dentro la config: non chiede (invariante).
  GI09  git init in una sottocartella della config: non chiede (invariante).

Invarianti (verdi anche sulla base): GI06-GI09.
Sulla base c83cc05 sono rossi GI01-GI05.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

DISCRIMINANTI = ["GI01", "GI02", "GI03", "GI04", "GI05"]
# (codice, comando, cartella relativa alla home, config personalizzata, config già repository, chiede)
CASI = [
    ("GI01", "cd ~/.claude && git init", ".", False, False, True),
    ("GI02", "git -C ~/.claude init", ".", False, False, True),
    ("GI03", "git init -b main ~/.claude", ".", False, False, True),
    ("GI04", "git init", ".claude", False, False, True),
    ("GI05", 'git init "$CLAUDE_CONFIG_DIR"', ".", True, False, True),
    ("GI06", "cd progetto && git init", ".", False, False, False),
    ("GI07", "cd ~/.claude && git init", ".", False, True, False),
    ("GI08", "git status --short", ".claude", False, False, False),
    ("GI09", "git init ~/.claude/lavoro", ".", False, False, False),
]


def chiede(repo: Path, home: Path, comando: str, cwd: Path, extra: dict) -> tuple[bool, str]:
    env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home), "ARTURO_TELEMETRIA": "0",
           "ARTURO_REGOLA": "1"}
    env.pop("CLAUDE_CONFIG_DIR", None)
    env.update(extra)
    dati = {"tool_name": "Bash", "tool_input": {"command": comando}, "cwd": str(cwd)}
    p = subprocess.run([sys.executable, "-B", str(repo / "hooks" / "block-dangerous.py")], input=json.dumps(dati),
                       capture_output=True, text=True, encoding="utf-8", env=env, timeout=30, check=False)
    uscita = p.stdout + p.stderr
    return '"ask"' in p.stdout and "REGOLA: config-git" in p.stdout, uscita[-300:]


def prova(repo: Path) -> list[str]:
    rossi = []
    for codice, comando, dove, personale, gia_repo, atteso in CASI:
        with tempfile.TemporaryDirectory(prefix="arturo-gi-") as tmp:
            home = Path(tmp).resolve()
            config = home / "altra-config" if personale else home / ".claude"
            config.mkdir(parents=True)
            (home / ".claude").mkdir(exist_ok=True)
            (home / "progetto").mkdir()
            if gia_repo:
                (config / ".git").mkdir()
            extra = {"CLAUDE_CONFIG_DIR": str(config)} if personale else {}
            ottenuto, uscita = chiede(repo, home, comando, home / dove, extra)
            if ottenuto != atteso:
                voluto = "conferma config-git" if atteso else "nessuna conferma config-git"
                rossi.append(f"{codice}: {comando!r} atteso {voluto}, uscita: {uscita!r}")
    return rossi


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--baseline-ref")
    args = parser.parse_args()
    rossi = prova(args.repo.resolve())
    if args.baseline_ref:
        codici = sorted(r.split(":")[0] for r in rossi)
        assert codici == DISCRIMINANTI, \
            f"baseline non discriminante: attesi rossi {DISCRIMINANTI}, ottenuti {codici}\n" + "\n".join(rossi)
        print(f"BASELINE_DISCRIMINANTE={','.join(codici)}")
        return 0
    if rossi:
        print("\n".join(rossi))
        return 1
    print(f"PASS {','.join(c for c, *_ in CASI)} controlli={len(CASI)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
