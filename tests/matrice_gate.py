#!/usr/bin/env python3
"""La matrice del gate in CI: quali sistemi e quante parti per sistema (1/12/2026).

Perché esiste: al push su dev il gate girava in una parte sola per sistema. Windows durava fino a 50 minuti, e
il Mac a volte non partiva: GitHub non trovava un computer Mac libero ("job not acquired") e dopo 15 minuti
annullava il lavoro. Qui la regola:
  - rilascio (tag v*, a mano, o un push senza il commit di prima): i tre sistemi, 4 parti ciascuno;
  - push su dev: Linux in 2 parti, Windows in 3, il Mac in una solo se il push tocca un file
    del Mac (uno script .sh, il workflow, o un file di codice che nomina macOS, Darwin, launchctl, osascript...).
    Il gate del rilascio prova sempre il Mac: la firma lo aspetta (docs/manutenzione.md);
  - tag v* con --gia-verde (12/12/2026, #7503): il commit ha già una run "gate rilascio" verde, la matrice è vuota.
    Prima ogni rilascio rifaceva il giro completo sullo stesso commit, circa 4,6 ore di macchina;
  - di notte (schedule, revisione del 4/12/2026, rilievo n. 54): Linux in 4 parti con l'ultima versione di Claude
    Code, se è diversa da quella fissata nel workflow. Ogni voce porta la versione in "claude". Con la stessa
    versione la matrice è vuota e il gate non parte.

  matrice_gate.py --evento E --tipo T --prima SHA [--root R]
      Stampa una riga JSON {"include": [{"os": ..., "parte": "I/N"}, ...]} per strategy.matrix, e su stderr
      il motivo della scelta del Mac. Stessa regola di "Modo del gate" in .github/workflows/gate.yml: push su
      un ramo col commit di prima = toccati, il resto = rilascio. Di notte servono --claude-fissata e --claude-ultima.

  matrice_gate.py --solo-base --prima SHA --verdi FILE [--root R]
      Stampa la base di --toccati per un push su dev (rilievo n. 24): il commit più recente di FILE (uno sha per
      riga, dal più nuovo: le run verdi del gate su dev) che sta nella storia di HEAD. Senza, il commit di prima.
      Prima la base era sempre il push di prima: un push annullato da quello dopo (cancel-in-progress) lasciava i
      suoi file senza gate.
Solo libreria standard, Python 3.8.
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
# Dal 16/12/2026. Il Mac resta in una parte: GitHub ne dà pochi insieme, e una parte in coda da troppo si annulla.
PARTI_PUSH = {LINUX: 2, WINDOWS: 3, MAC: 1}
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


def base_verde(root: Path, prima: str, verdi: List[str]) -> str:
    """La run verde più recente nella storia di HEAD; senza, il commit di prima."""
    for sha in verdi:
        if re.fullmatch(r"[0-9a-f]{7,40}", sha) and subprocess.run(
                ["git", "-C", str(root), "merge-base", "--is-ancestor", sha, "HEAD"], capture_output=True).returncode == 0:
            return sha
    return prima


def notte(fissata: str, ultima: str) -> Tuple[dict, str]:
    if not ultima or ultima == fissata:
        return {"include": []}, f"notte: l'ultima Claude Code ({ultima or '?'}) è quella fissata, niente da provare"
    voci = [{"os": LINUX, "parte": f"{i}/{PARTI_RILASCIO}", "claude": ultima} for i in range(1, PARTI_RILASCIO + 1)]
    return {"include": voci}, f"notte: Claude Code {ultima} al posto di {fissata}, Linux in 4 parti"


def matrice(root: Path, evento: str, tipo: str, prima: str, gia_verde: str = "") -> Tuple[dict, str]:
    if gia_verde and evento == "push" and tipo == "tag":
        return {"include": []}, f"tag: il commit ha già il gate rilascio verde, run {gia_verde}"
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
    p.add_argument("--evento", default="")
    p.add_argument("--solo-base", action="store_true")
    p.add_argument("--verdi", default="", help="file con gli sha delle run verdi, dal più nuovo")
    p.add_argument("--claude-fissata", default="")
    p.add_argument("--claude-ultima", default="")
    p.add_argument("--gia-verde", default="", help="run \"gate rilascio\" verde sullo stesso commit")
    p.add_argument("--tipo", default="")
    p.add_argument("--prima", default="")
    p.add_argument("--root", default=".")
    a = p.parse_args(argv)
    root = Path(a.root).resolve()
    if a.solo_base:
        try:
            verdi = Path(a.verdi).read_text(encoding="utf-8").split() if a.verdi else []
        except OSError:
            verdi = []
        base = base_verde(root, a.prima, verdi)
        print(base)
        print(f"base di --toccati: {base or 'nessuna'}" + (" (run verde)" if base != a.prima else " (push di prima)"),
              file=sys.stderr)
        return 0
    if not a.evento:
        p.error("serve --evento, o --solo-base")
    if a.evento == "schedule":
        dati, motivo = notte(a.claude_fissata, a.claude_ultima)
    else:
        dati, motivo = matrice(root, a.evento, a.tipo, a.prima, a.gia_verde)
    print(json.dumps(dati, separators=(",", ":")))
    print(motivo, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
