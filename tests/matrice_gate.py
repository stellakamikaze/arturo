#!/usr/bin/env python3
"""La matrice del gate in CI: quali sistemi e quante parti per sistema (1/12/2026).

Perché esiste: al push su dev il gate girava in una parte sola per sistema. Windows durava fino a 50 minuti, e
il Mac a volte non partiva: GitHub non trovava un computer Mac libero ("job not acquired") e dopo 15 minuti
annullava il lavoro. Qui la regola:
  - rilascio (tag v*, a mano, o un push senza il commit di prima): i tre sistemi, 4 parti ciascuno;
  - push su dev: Linux in una parte, Windows in 2 parti, il Mac in una parte solo se il push tocca un file
    del Mac (uno script .sh, il workflow, o un file di codice che nomina macOS, Darwin, launchctl, osascript...).
    Il gate del rilascio prova sempre il Mac: la firma lo aspetta (docs/manutenzione.md).

  matrice_gate.py --evento E --tipo T --prima SHA [--root R]
      Stampa una riga JSON {"include": [{"os": ..., "parte": "I/N"}, ...]} per strategy.matrix, e su stderr
      il motivo della scelta del Mac. Stessa regola di "Modo del gate" in .github/workflows/gate.yml: push su
      un ramo col commit di prima = toccati, il resto = rilascio. Solo libreria standard, Python 3.8.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import List, Tuple

LINUX, MAC, WINDOWS = "ubuntu-latest", "macos-latest", "windows-latest"
PARTI_RILASCIO = 4
PARTI_PUSH = {LINUX: 1, WINDOWS: 2, MAC: 1}
# Un file di codice che nomina una di queste parole ha un ramo o una differenza solo del Mac. I testi (.md,
# .json) non cambiano il comportamento sul Mac: nominano macOS spesso, e avrebbero tenuto il Mac in 31 push su 40.
PAROLE_MAC = re.compile(r"darwin|macos|mac os|osascript|launchctl|launchagent|pbcopy|pbpaste|sw_vers|"
                        r"bash 3|bash32|\bBSD\b|\.plist", re.I)
CODICE = (".py", ".js", ".mjs", ".ts", ".swift")


def di_codice(f: str) -> bool:
    nome = f.rsplit("/", 1)[-1]
    return f.endswith(CODICE) or (f.startswith(("bin/", "hooks/")) and "." not in nome)


def cambiati(root: Path, prima: str) -> List[str]:
    p = subprocess.run(["git", "-C", str(root), "diff", "--name-only", "-z", prima, "HEAD"], capture_output=True)
    if p.returncode != 0:
        raise SystemExit(f"FAIL: git diff {prima} HEAD: {p.stderr.decode('utf-8', 'replace').strip()}")
    return [f for f in p.stdout.decode("utf-8", "replace").split("\0") if f]


def tocca_mac(root: Path, files: List[str]) -> Tuple[bool, str]:
    for f in files:
        if f.endswith(".sh") or f.startswith(".github/"):
            return True, f"{f} (script o workflow)"
        if not di_codice(f):
            continue
        try:
            testo = (root / f).read_text(encoding="utf-8", errors="replace")
        except OSError:  # cancellato nel push: conta il nome
            testo = ""
        trovato = PAROLE_MAC.search(f) or PAROLE_MAC.search(testo)
        if trovato:
            return True, f"{f} (nomina {trovato.group(0)!r})"
    return False, f"nessuno dei {len(files)} file cambiati riguarda il Mac"


def matrice(root: Path, evento: str, tipo: str, prima: str) -> Tuple[dict, str]:
    toccati = evento == "push" and tipo == "branch" and bool(prima.strip("0")) and subprocess.run(
        ["git", "-C", str(root), "cat-file", "-e", f"{prima}^{{commit}}"], capture_output=True).returncode == 0
    if not toccati:
        voci = [{"os": s, "parte": f"{i}/{PARTI_RILASCIO}"} for s in (LINUX, MAC, WINDOWS)
                for i in range(1, PARTI_RILASCIO + 1)]
        return {"include": voci}, "rilascio: i tre sistemi in 4 parti"
    mac, motivo = tocca_mac(root, cambiati(root, prima))
    voci = []
    for s in (LINUX, MAC, WINDOWS):
        if s == MAC and not mac:
            continue
        n = PARTI_PUSH[s]
        voci += [{"os": s, "parte": f"{i}/{n}"} for i in range(1, n + 1)]
    return {"include": voci}, ("Mac nel giro: " if mac else "Mac saltato: ") + motivo


def main(argv: "List[str] | None" = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--evento", required=True)
    p.add_argument("--tipo", default="")
    p.add_argument("--prima", default="")
    p.add_argument("--root", default=".")
    a = p.parse_args(argv)
    dati, motivo = matrice(Path(a.root).resolve(), a.evento, a.tipo, a.prima)
    print(json.dumps(dati, separators=(",", ":")))
    print(motivo, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
