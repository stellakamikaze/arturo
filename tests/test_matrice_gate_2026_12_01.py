#!/usr/bin/env python3
"""MX01-MX10: la matrice del gate in CI, cioè tests/matrice_gate.py (1/12/2026).

Al push su dev il gate girava in una parte per sistema, e il Mac aspettava nella coda di GitHub fino a 15
minuti per poi essere annullato. Ora il job scelta di .github/workflows/gate.yml chiede a matrice_gate.py
quali sistemi e quante parti far girare.

MX01 a mano (workflow_dispatch) e sul tag: i tre sistemi in 4 parti, 12 voci.
MX02 push su dev che tocca solo testi (README.md, un .json): Linux in 2 parti, Windows in 3, niente Mac.
MX03 push che tocca uno script .sh: c'è anche il Mac, in 2 parti.
MX04 push che tocca un file di codice che nomina darwin: c'è il Mac. Un .md che nomina macOS non basta (MX02).
MX05 push col commit di prima che non esiste (storia riscritta, ramo nuovo): 12 voci, come il rilascio.
MX06 l'uscita è una riga JSON sola su stdout, il motivo va su stderr: il workflow la scrive in GITHUB_OUTPUT.
MX07 di notte (schedule) il gate prova l'ultima Claude Code: Linux in 4 parti, ogni voce con "claude" uguale
     all'ultima versione. Se l'ultima è quella fissata, la matrice è vuota (revisione del 4/12/2026, rilievo n. 54).
MX08 --solo-base: la base è la run verde più recente nella storia di HEAD, non uno sha fuori storia; senza run
     verdi resta il commit di prima. Con quella base un push annullato non perde i suoi file: il .sh del
     push annullato tiene il Mac nel giro dopo (rilievo n. 24).
MX09 il README dice quali sistemi provano i banchi (5/12/2026, verso l'apertura pubblica): il paragrafo
     "Sistemi provati" nomina i tre runner di matrice_gate.py e dice che WSL non ha una prova automatica.
MX10 il tag con un "gate rilascio" già verde sullo stesso commit ha la matrice vuota; senza, e a mano, fa il giro
     completo (12/12/2026, #7503).

Ogni caso gira su un repository finto. Sulla base b5b6312 (dev prima della correzione) matrice_gate.py non
c'è, e ogni caso è rosso col suo codice. Con --avvelena tre copie rotte: una tiene sempre il Mac (rossi MX02),
una legge anche i testi (rossi MX02), una divide Windows in una parte sola (rossi MX02, MX03). Una gira di notte
anche con la versione già fissata, una non passa la versione alle voci (rossi MX07). Una prende il primo sha
verde senza guardare la storia (rossi MX08). Una salta il giro anche a mano, una non lo salta mai (rossi MX10).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

RADICE = Path(__file__).resolve().parent.parent
CASI = ["MX01", "MX02", "MX03", "MX04", "MX05", "MX06", "MX07", "MX08", "MX09", "MX10"]
GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@example.invalid", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
VELENI = [
    (["MX02"], "        if s == MAC and not mac:\n", "        if False:\n"),
    (["MX02"], "        if not di_codice(f):\n            continue\n", "        pass\n"),
    (["MX02", "MX03"], "PARTI_PUSH = {LINUX: 2, WINDOWS: 3, MAC: 2}", "PARTI_PUSH = {LINUX: 2, WINDOWS: 1, MAC: 2}"),
    (["MX07"], "    if not ultima or ultima == fissata:\n", "    if not ultima:\n"),
    (["MX07"], '"parte": f"{i}/{PARTI_RILASCIO}", "claude": ultima}', '"parte": f"{i}/{PARTI_RILASCIO}"}'),
    (["MX08"], '["git", "-C", str(root), "merge-base", "--is-ancestor", sha, "HEAD"], capture_output=True).returncode == 0',
     '["git", "-C", str(root), "cat-file", "-e", sha], capture_output=True).returncode == 0'),
    (["MX10"], '    if gia_verde and evento == "push" and tipo == "tag":\n', "    if gia_verde:\n"),
    (["MX10"], '    if gia_verde and evento == "push" and tipo == "tag":\n', "    if False:\n"),
]
RILASCIO = sorted(f"{s} {i}/4" for s in ("ubuntu-latest", "macos-latest", "windows-latest") for i in range(1, 5))
SENZA_MAC = ["ubuntu-latest 1/2", "ubuntu-latest 2/2", "windows-latest 1/3", "windows-latest 2/3", "windows-latest 3/3"]
CON_MAC = sorted(SENZA_MAC + ["macos-latest 1/2", "macos-latest 2/2"])


class Repo:
    def __init__(self, base: Path) -> None:
        self.root = base / "repo"
        self.root.mkdir()
        self.git("init", "-q")
        self.scrivi("README.md", "Arturo\n")
        self.prima = self.commit()

    def git(self, *a: str) -> str:
        return subprocess.run(["git", "-C", str(self.root), *a], env=dict(os.environ, **GIT_ENV),
                              check=True, capture_output=True, text=True).stdout.strip()

    def scrivi(self, rel: str, testo: str) -> None:
        f = self.root / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(testo, encoding="utf-8")

    def commit(self) -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "x")
        return self.git("rev-parse", "HEAD")


def lancia(script: Path, root: Path, *argomenti: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", str(script), "--root", str(root), *argomenti],
                          capture_output=True, text=True, encoding="utf-8", timeout=60)


def voci(r: subprocess.CompletedProcess) -> List[str]:
    try:
        dati = json.loads(r.stdout)
        return sorted(f"{v['os']} {v['parte']}" for v in dati["include"])
    except (ValueError, KeyError, TypeError):
        return [f"uscita non valida: rc {r.returncode} {(r.stdout + r.stderr)[-200:]!r}"]


def push(script: Path, base: Path, file: Dict[str, str]) -> Tuple[List[str], subprocess.CompletedProcess]:
    repo = Repo(base)
    for rel, testo in file.items():
        repo.scrivi(rel, testo)
    repo.commit()
    r = lancia(script, repo.root, "--evento", "push", "--tipo", "branch", "--prima", repo.prima)
    return voci(r), r


def mx01(script: Path, base: Path) -> Optional[str]:
    repo = Repo(base)
    for evento, tipo in (("workflow_dispatch", "branch"), ("push", "tag")):
        trovate = voci(lancia(script, repo.root, "--evento", evento, "--tipo", tipo, "--prima", repo.prima))
        if trovate != RILASCIO:
            return f"{evento}/{tipo} non fa i tre sistemi in 4 parti: {trovate}"
    return None


def mx02(script: Path, base: Path) -> Optional[str]:
    trovate, _ = push(script, base, {"README.md": "Arturo su macOS\n", "data/x.json": '{"os": "darwin"}\n'})
    return None if trovate == SENZA_MAC else f"un push di soli testi non dà Linux in 2 parti e Windows in 3: {trovate}"


def mx03(script: Path, base: Path) -> Optional[str]:
    trovate, _ = push(script, base, {"hooks/avvio.sh": "#!/bin/bash\necho ok\n"})
    return None if trovate == CON_MAC else f"un push con uno .sh non tiene il Mac: {trovate}"


def mx04(script: Path, base: Path) -> Optional[str]:
    trovate, _ = push(script, base, {"bin/apri.py": "import sys\nMAC = sys.platform == 'darwin'\n"})
    return None if trovate == CON_MAC else f"un .py che nomina darwin non tiene il Mac: {trovate}"


def mx05(script: Path, base: Path) -> Optional[str]:
    repo = Repo(base)
    trovate = voci(lancia(script, repo.root, "--evento", "push", "--tipo", "branch", "--prima", "1" * 40))
    return None if trovate == RILASCIO else f"un push senza il commit di prima non fa il giro completo: {trovate}"


def mx06(script: Path, base: Path) -> Optional[str]:
    _, r = push(script, base, {"README.md": "x\n"})
    righe = r.stdout.splitlines()
    if r.returncode != 0 or len(righe) != 1 or "Mac saltato" not in r.stderr:
        return f"l'uscita non è una riga JSON col motivo su stderr: rc {r.returncode} {r.stdout!r} {r.stderr!r}"
    return None


def mx07(script: Path, base: Path) -> Optional[str]:
    repo = Repo(base)

    def notte(ultima: str) -> List[str]:
        r = lancia(script, repo.root, "--evento", "schedule", "--tipo", "branch", "--prima", "",
                   "--claude-fissata", "2.1.337", "--claude-ultima", ultima)
        try:
            return sorted(f"{v['os']} {v['parte']} {v.get('claude')}" for v in json.loads(r.stdout)["include"])
        except (ValueError, KeyError, TypeError):
            return [f"uscita non valida: rc {r.returncode} {(r.stdout + r.stderr)[-200:]!r}"]
    nuova, uguale = notte("2.1.400"), notte("2.1.337")
    attese = [f"ubuntu-latest {i}/4 2.1.400" for i in range(1, 5)]
    if nuova != attese or uguale != []:
        return f"di notte la matrice non segue l'ultima Claude Code: nuova {nuova}, uguale {uguale}"
    return None


def mx08(script: Path, base: Path) -> Optional[str]:
    repo = Repo(base)
    verde = repo.prima
    repo.scrivi("hooks/avvio.sh", "#!/bin/bash\necho ok\n")
    annullato = repo.commit()  # il push annullato da quello dopo: il suo gate non è mai finito
    repo.git("checkout", "-q", "-b", "altro", verde)
    repo.scrivi("altro.txt", "x\n")
    fuori = repo.commit()  # verde su un altro ramo: fuori dalla storia di HEAD
    repo.git("checkout", "-q", "-")
    repo.scrivi("README.md", "Arturo 2\n")
    repo.commit()
    verdi = base / "verdi.txt"

    def scelta(righe: List[str]) -> str:
        verdi.write_text("".join(r + "\n" for r in righe), encoding="utf-8")
        r = lancia(script, repo.root, "--solo-base", "--prima", annullato, "--verdi", str(verdi))
        return r.stdout.strip() if r.returncode == 0 else f"rc {r.returncode} {r.stderr.strip()[-200:]}"
    trovate = (scelta([fuori, verde]), scelta([]))
    if trovate != (verde, annullato):
        return f"--solo-base non sceglie la run verde nella storia: {trovate}, attese {(verde, annullato)}"
    giro = voci(lancia(script, repo.root, "--evento", "push", "--tipo", "branch", "--prima", trovate[0]))
    return None if giro == CON_MAC else f"dalla base verde il .sh del push annullato non tiene il Mac: {giro}"


def mx09(script: Path, base: Path) -> Optional[str]:
    readme = (script.resolve().parent.parent / "README.md").read_text(encoding="utf-8")
    paragrafo = next((r for r in readme.splitlines() if r.startswith("**Sistemi provati.**")), "")
    if not paragrafo:
        return 'il README non ha il paragrafo "**Sistemi provati.**"'
    runner = re.findall(r'^(?:LINUX, MAC, WINDOWS) = "([^"]+)", "([^"]+)", "([^"]+)"', script.read_text(encoding="utf-8"),
                        re.M)
    mancano = [n for n in (runner[0] if runner else ("runner di matrice_gate.py",)) if f"`{n}`" not in paragrafo]
    if mancano or "WSL" not in paragrafo:
        return f"il paragrafo Sistemi provati non nomina {mancano} o non dice di WSL"
    return None


def mx10(script: Path, base: Path) -> Optional[str]:
    repo = Repo(base)

    def giro(evento: str, tipo: str, verde: str) -> List[str]:
        return voci(lancia(script, repo.root, "--evento", evento, "--tipo", tipo, "--prima", "", "--gia-verde", verde))
    trovate = (giro("push", "tag", "123"), giro("push", "tag", ""), giro("workflow_dispatch", "branch", "123"))
    if trovate != ([], RILASCIO, RILASCIO):
        return f"tag verde, tag senza run, a mano: voci {[len(t) for t in trovate]}, attese [0, 12, 12]"
    return None


PROVE = {"MX01": mx01, "MX02": mx02, "MX03": mx03, "MX04": mx04, "MX05": mx05, "MX06": mx06, "MX07": mx07,
         "MX08": mx08, "MX09": mx09, "MX10": mx10}


def prova(script: Path, solo: Optional[List[str]] = None) -> List[str]:
    assert list(PROVE) == CASI, f"casi {list(PROVE)} diversi dall'elenco {CASI}"
    if not script.is_file():  # la base non ha il componente: ogni caso rosso col suo codice
        return [f"{c} manca {script.name}" for c in CASI if solo is None or c in solo]
    rossi = []
    for codice, fn in PROVE.items():
        if solo is not None and codice not in solo:
            continue
        with tempfile.TemporaryDirectory(prefix="arturo-mx-") as t:
            try:
                esito = fn(script, Path(t))
            except (OSError, subprocess.SubprocessError) as e:
                esito = f"eccezione {e}"
        if esito:
            rossi.append(f"{codice} {esito}")
    return rossi


def avvelena(repo: Path) -> int:
    vero = (repo / "tests" / "matrice_gate.py").read_text(encoding="utf-8")
    esiti = []
    for casi, giusto, rotto in VELENI:
        assert vero.count(giusto) == 1, f"veleno {'+'.join(casi)}: il testo da rompere non c'è più"
        with tempfile.TemporaryDirectory(prefix="arturo-mx-veleno-") as t:
            copia = Path(t) / "matrice_gate.py"
            copia.write_text(vero.replace(giusto, rotto), encoding="utf-8")
            rossi = prova(copia, casi)
        codici = [r.split()[0] for r in rossi]
        if codici != casi:
            print(f"VELENO {'+'.join(casi)} NON ATTACCA: rossi {codici}")
            return 1
        for r in rossi:
            print(f"VELENO {r[:140]}")
        esiti += casi
    print(f"VELENI_ROSSI={','.join(esiti)} veleni={len(VELENI)}")
    return 0


def main() -> int:
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=str(RADICE))
    parser.add_argument("--baseline-ref")
    parser.add_argument("--avvelena", action="store_true")
    a = parser.parse_args()
    repo = Path(a.repo).resolve()
    if a.avvelena:
        return avvelena(repo)
    rossi = prova(repo / "tests" / "matrice_gate.py")
    if a.baseline_ref:
        codici = [r.split()[0] for r in rossi]
        if codici == CASI:
            print(f"BASELINE_DISCRIMINANTE={','.join(codici)}")
            return 0
        print(f"ROSSO baseline non discriminante: rossi {codici}, attesi {CASI}")
        return 1
    for r in rossi:
        print("ROSSO", r)
    print(f"MX01-MX10: {len(CASI) - len(rossi)}/{len(CASI)} verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
