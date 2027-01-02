#!/usr/bin/env python3
"""I banchi dei file cambiati: quali sono, e il lancio di quelli scelti nell'ambiente del gate.

  banchi.py [--base REF] [--tutti] [FILE ...]       elenca, non lancia niente
  banchi.py --lancia BANCO [BANCO ...] [--veleni] [--lavori N]
  banchi.py --lancia BANCO [BANCO ...] --prima REF

L'elenco usa la stessa regola di `--toccati` (tests/esegui_gate.py, Fonti). Senza FILE legge i cambi del ramo: dal
merge-base con origin/dev, coi file nuovi non ancora in git. Per ogni file stampa i banchi che lo nominano, in testa
quelli che ne parlano di più: di solito il primo è il banco del componente. Ne stampa 12, con --tutti ogni banco,
anche chi ci arriva solo a catena. Accanto: i secondi di tests/gate-pesi.json (il sistema più lento della CI: su un
Mac di solito è meno), `veleno` coi suoi secondi se ha --avvelena, `in fila` se gira da solo. Esce 1 se un file di
codice cambiato non ha nessun banco.

--lancia fa girare i banchi coi lavoratori di tests/esegui_gate.py, in una cartella temporanea fuori da ogni repository:
HOME finta, telemetria spenta, niente variabili della sessione. Quelli in fila girano dopo gli altri, uno alla volta.
--veleni aggiunge i veleni e le controprove dei banchi che li hanno: servono quando cambia il banco. Esce 1 con un rosso.
--prima REF fa girare i banchi di adesso sul codice di REF, per esempio origin/dev: lì il caso nuovo deve essere rosso.
Esce 0 se ogni banco è rosso, 1 se uno è verde, perché allora il caso nuovo non prova niente.
Solo libreria standard, Python 3.8.
"""
from __future__ import annotations

import argparse
import os
import queue
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import List, Set

RADICE = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RADICE / "tests"))
sys.dont_write_bytecode = True
import esegui_gate  # noqa: E402
import pulizia  # noqa: E402

CODICE = (".py", ".sh", ".js", ".mjs", ".ts", ".tsx")
QUANTI = 12
# Le prove che non stanno fra i banchi: il gate le lancia a parte, o da un banco che non nomina il file.
A_PARTE = (("skills/arturo/", "python3 tests/mod_versioni.py --strict"),
           ("server/", "node server/test.mjs && node --no-warnings server/test-sql.mjs"))


def blocco(nome: str) -> str:
    """Una lista di tests/verifica-allineamento.sh, senza i commenti."""
    testo = (RADICE / "tests" / "verifica-allineamento.sh").read_text(encoding="utf-8")
    m = re.search(rf"^{nome}=\((.*?)^\)", testo, re.M | re.S)
    if not m:
        raise SystemExit(f"FAIL: lista {nome} non trovata in tests/verifica-allineamento.sh: la forma è cambiata")
    return "\n".join(r.split("#")[0] for r in m.group(1).splitlines())


def lista(nome: str) -> Set[str]:
    return set(re.findall(r"[\w.\-]+\.(?:py|sh)", blocco(nome)))


def controprove(scelti: List[str]) -> List[esegui_gate.Lavoro]:
    """Le righe "banco ref [radice]" di BASELINE per i banchi scelti."""
    righe = [r.split() for r in re.findall(r'"([^"]+)"', blocco("BASELINE"))]
    return [esegui_gate.Lavoro("controprova", r[0], r[1], r[2] if len(r) > 2 else "") for r in righe if r[0] in scelti]


def elenca(file: List[str], tutti: bool, banchi: Set[str], in_fila: Set[str], veleni: Set[str]) -> int:
    fonti, pesi = esegui_gate.Fonti(RADICE), esegui_gate.leggi_pesi(RADICE)
    if not file:
        print("Nessun file cambiato.")
        return 0
    for f in file:  # un file nuovo non è ancora in git, e la regola cerca solo fra i tracciati
        if f not in fonti.per_nome.setdefault(f.rsplit("/", 1)[-1], []):
            fonti.per_nome[f.rsplit("/", 1)[-1]].append(f)

    def riga(b: str) -> str:
        note = [f"{pesi.get('banco:' + b, 0):.0f}s"]
        note += [f"veleno {pesi.get('veleno:' + b, 0):.0f}s"] if b in veleni else []
        note += ["in fila"] if b in in_fila else []
        return f"  {b}  ({', '.join(note)})"

    scoperti: List[str] = []
    for f in file:
        nome = f.rsplit("/", 1)[-1]

        def parla(b: str) -> int:
            """Quanto un banco parla del file: conta di più se è lui, poi se lo nomina nel docstring, poi le volte."""
            testo = fonti.testo(f"tests/{b}")
            if f == f"tests/{b}":
                return 10 ** 6
            volte = testo.count(nome) + (1 if f in fonti.sottocomandi(testo) else 0)
            return volte + (1000 if nome in "\n".join(testo.splitlines()[:40]) else 0)

        toccano = [b for b in sorted(banchi) if f in fonti.di(b)]
        diretti = sorted((b for b in toccano if parla(b)), key=lambda b: (-parla(b), b))
        catena = [b for b in toccano if b not in diretti]
        print(f"{f}: {len(diretti)} lo nominano, {len(catena)} a catena")
        for b in diretti + catena if tutti else diretti[:QUANTI]:
            print(riga(b))
        if not tutti and len(diretti) > QUANTI:
            print(f"  (+{len(diretti) - QUANTI}: --tutti)")
        altre = [comando for inizio, comando in A_PARTE if f.startswith(inizio)]
        for comando in altre:
            print(f"  a parte: {comando}")
        if not toccano and not altre and f.endswith(CODICE):
            scoperti.append(f)
    for f in scoperti:
        print(f"SENZA BANCO: {f}")
    return 1 if scoperti else 0


class Prima(esegui_gate.Lavoro):
    """Il banco di adesso sul codice di prima."""

    def __init__(self, banco: str, ref: str) -> None:
        super().__init__("prima", banco, ref)

    def comando(self, w: esegui_gate.Worker, root: Path, py38: str) -> List[str]:
        return [sys.executable, "-B", str(w.repo / "tests" / self.banco), "--repo", str(w.base(root, self.ref))]


def lancia(scelti: List[str], con_veleni: bool, quanti: int, prima: str, banchi: Set[str], in_fila: Set[str],
           veleni: Set[str]) -> int:
    ignoti = [b for b in scelti if b not in banchi]
    if ignoti:
        raise SystemExit(f"FAIL: non è in nessun elenco del gate: {', '.join(ignoti)}")
    insieme = [esegui_gate.Lavoro("banco", b) for b in scelti if b not in in_fila]
    if con_veleni:
        insieme += [esegui_gate.Lavoro("veleno", b) for b in scelti if b in veleni] + controprove(scelti)
    dopo = [esegui_gate.Lavoro("banco", b) for b in scelti if b in in_fila]
    if prima:
        insieme, dopo = [], [Prima(b, prima) for b in scelti]
    base = tempfile.gettempdir()
    if esegui_gate.repo_sopra(Path(base)):  # le guardie crederebbero un progetto la cartella dei banchi
        base = "/tmp"
    fixture = Path(tempfile.mkdtemp(prefix="arturo-verify-", dir=base))
    os.environ.update({"ARTURO_TELEMETRIA": "0", "ARTURO_BANCHI_AVVIO": "0", "PYTHONDONTWRITEBYTECODE": "1",
                       esegui_gate.HOME_VERA: os.path.expanduser("~")})
    # Non passa da `esegui_gate.py esegui`: quel comando riscrive i rossi e i tempi dell'ultimo gate, che stanno nella
    # cartella comune di git e servono alle altre sessioni.
    try:
        lavoratori = [esegui_gate.Worker(fixture, i) for i in range(max(1, min(quanti, len(insieme) or 1)))]
        for w in lavoratori:
            w.prepara(RADICE)
        liberi: "queue.Queue[esegui_gate.Worker]" = queue.Queue()
        for w in lavoratori:
            liberi.put(w)

        def uno(x: esegui_gate.Lavoro) -> None:
            w = liberi.get()
            try:
                esegui_gate.esegui_uno(x, w, RADICE, "")
            finally:
                liberi.put(w)

        with ThreadPoolExecutor(max_workers=len(lavoratori)) as gruppo:
            list(gruppo.map(uno, insieme))
        # Un rosso sotto carico si ripete da solo, come fa il gate: un guasto vero cade anche lì.
        for x in [x for x in insieme if x.rosso]:
            esegui_gate.esegui_uno(x, lavoratori[0], RADICE, "", "DA SOLO ")
        for x in dopo:
            esegui_gate.esegui_uno(x, lavoratori[0], RADICE, "")
        for x in insieme + dopo:
            righe = [r for r in x.log.rstrip().splitlines() if r.strip()]
            if x.rosso:
                print(f"\n=== ROSSO {x.id}\n" + "\n".join(righe[-esegui_gate.RIGHE_ROSSO:]))
            else:
                print(f"{x.id}: {righe[-1][:200] if righe else 'nessuna uscita'}")
        salti = [r for w in lavoratori for r in w.salti.read_text(encoding="utf-8").splitlines() if r.strip()]
        rossi = sum(x.rosso for x in insieme + dopo)
        if prima:
            print(f"\nPRIMA {prima} banchi={len(dopo)} rossi={rossi}: "
                  + ("leggi sopra che il rosso sia quello del caso nuovo" if rossi == len(dopo)
                     else "un banco è verde anche sul codice di prima, il caso nuovo non prova niente"))
            return 0 if rossi == len(dopo) else 1
        print(f"\nVERIFY banchi={sum(x.tipo == 'banco' for x in insieme + dopo)} "
              f"veleni={sum(x.tipo == 'veleno' for x in insieme)} "
              f"controprove={sum(x.tipo == 'controprova' for x in insieme)} rossi={rossi} salti={len(salti)}")
        for r in salti:
            print(f"  salto: {r}")
        return 1 if rossi else 0
    finally:
        pulizia.togli(fixture)


def main() -> int:
    p = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    p.add_argument("--base", default="", help="il commit da cui partono i cambi (di serie: merge-base con origin/dev)")
    p.add_argument("--tutti", action="store_true", help="ogni banco, anche a catena")
    p.add_argument("--lancia", action="store_true", help="lancia i banchi nominati")
    p.add_argument("--veleni", action="store_true", help="con --lancia, anche veleni e controprove")
    p.add_argument("--prima", default="", metavar="REF", help="con --lancia, i banchi di adesso sul codice di REF")
    p.add_argument("--lavori", type=int, default=4, help="con --lancia, quanti insieme (di serie 4)")
    p.add_argument("nomi", nargs="*", metavar="FILE|BANCO")
    a = p.parse_args()
    in_fila, veleni = lista("IN_FILA"), lista("VELENI")
    banchi = lista("BANCHI") | in_fila
    if a.lancia:
        if not a.nomi:
            raise SystemExit("FAIL: --lancia vuole almeno un banco")
        return lancia([n.rsplit("/", 1)[-1] for n in a.nomi], a.veleni, a.lavori, a.prima, banchi, in_fila, veleni)
    file = a.nomi or sorted(esegui_gate.cambiati(RADICE, a.base or esegui_gate.base_toccati(RADICE)))
    return elenca(file, a.tutti, banchi, in_fila, veleni)


if __name__ == "__main__":
    sys.exit(main())
