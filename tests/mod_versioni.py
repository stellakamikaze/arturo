#!/usr/bin/env python3
"""Il mod di Arturo sulle versioni di Claude Code: la minima dichiarata, quella fissata e l'ultima (12/12/2026, #7503).

Perché esiste: /setup diceva che il pannello va bene dalla 2.1.287, ma fino alla 2.1.298 il mod intero non si
caricava, e con lui la redazione dei segreti. Nessuna prova girava su una versione vecchia: un'API nuova usata
nel mod alzava il minimo senza che nessuno lo sapesse.

MINIMA è il punto unico: /setup, /diagnosi, la skill todo e docs/riferimento.md dicono la stessa versione, e U11 di
tests/test_pannello.py lo controlla. Per alzarla si cambia qui, poi nei file che U11 nomina.

  mod_versioni.py --minima      Stampa la versione minima.
  mod_versioni.py [--strict]    Prova il mod con il `claude` del PATH: plugin validate, poi plugin test. Con --strict
                                anche gli errori di tipo fanno rosso. Sotto la versione di FACOLTATIVE un test rosso
                                passa solo se l'unica causa è l'evento che manca, e la riga TOLLERATI lo elenca.
Lo lancia .github/workflows/profilo-pulito.yml. Solo libreria standard, Python 3.8.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Tuple

RADICE = Path(__file__).resolve().parent.parent
# La 2.1.299 carica il mod, la 2.1.314 ha anche $.ui.place, che serve alla testata.
MINIMA = "2.1.314"
# Eventi che il mod usa dentro un try: senza, si perde solo quel pezzo. session.info dà il nome della sessione dopo
# una rotazione.
FACOLTATIVE = {"session.info": "2.1.330"}


def numeri(versione: str) -> Tuple[int, ...]:
    return tuple(int(n) for n in versione.split("."))


def rossi(uscita: str, versione: str) -> Tuple[List[str], List[str]]:
    """(rossi veri, tollerati) dalle righe "(fail)" di plugin test, ognuna col suo errore fino al "(fail)" dopo."""
    veri, tollerati = [], []
    attesi = [e for e, da in FACOLTATIVE.items() if numeri(versione) < numeri(da)]
    blocchi = re.split(r"^(?=\(fail\))", uscita, flags=re.M)[1:]
    for b in blocchi:
        nome = b.splitlines()[0]
        (tollerati if any(f'"{e}" is not an event' in b for e in attesi) else veri).append(nome)
    return veri, tollerati


def main() -> int:
    for flusso in (sys.stdout, sys.stderr):
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--minima", action="store_true")
    p.add_argument("--strict", action="store_true")
    a = p.parse_args()
    if a.minima:
        print(MINIMA)
        return 0
    claude = shutil.which("claude")
    if not claude:
        print("FAIL: claude non è nel PATH")
        return 1

    def lancia(*argomenti: str) -> "subprocess.CompletedProcess[str]":
        return subprocess.run([claude, *argomenti], capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=300)

    trovata = re.search(r"\d+\.\d+\.\d+", lancia("--version").stdout)
    if not trovata:
        print("FAIL: claude --version non dice la versione")
        return 1
    versione, mod = trovata.group(0), str(RADICE / "skills" / "arturo")
    v = lancia("plugin", "validate", *(["--strict"] if a.strict else []), mod)
    if v.returncode != 0:
        print(f"FAIL: plugin validate su {versione}\n{(v.stdout + v.stderr)[-3000:]}")
        return 1
    t = lancia("plugin", "test", mod)
    uscita = t.stdout + t.stderr
    veri, tollerati = rossi(uscita, versione)
    conto = re.search(r"^\s*(\d+) pass\b", uscita, re.M)
    if tollerati:
        print(f"TOLLERATI su {versione}, manca {', '.join(FACOLTATIVE)}: {len(tollerati)}")
    # Senza "(fail)" ma con un codice diverso da 0 la suite non è partita: rosso.
    if veri or not conto or int(conto.group(1)) == 0 or (t.returncode != 0 and not tollerati):
        print(f"FAIL: plugin test su {versione}: {len(veri)} rossi\n" + "\n".join(veri) + f"\n{uscita[-2000:]}")
        return 1
    print(f"OK: il mod su Claude Code {versione}, {conto.group(1)} test verdi" + (", validate --strict" if a.strict else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
