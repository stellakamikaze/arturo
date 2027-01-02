#!/usr/bin/env python3
"""Il banco delle regole di Arturo: sessioni vere di Claude su lavori finti, giudicate da `claude plugin eval` (#7974).

  python3 evals/banco.py                    ogni regola coi suoi lavori aperti. Esce 1 se una regola non tiene
  python3 evals/banco.py --regole copia fonte        solo quelle
  python3 evals/banco.py --togli correzione          lo stesso, col metodo senza quella regola: deve uscire 1
  python3 evals/banco.py --tabella          con e senza ogni regola, accanto ai numeri del 25/12/2026
  python3 evals/banco.py --chiusi           i lavori tenuti da parte: solo alla fine, mai mentre si sceglie un testo
  python3 evals/banco.py --prova            controlla lavori e regole senza lanciare sessioni

Consuma quota: circa 80 sessioni e 6 minuti il controllo, circa 160 e 10 minuti la tabella. Si lancia a mano prima di un rilascio che tocca
metodo, skill o kit. Nel gate gira solo tests/test_evals.py, che non apre sessioni.

Una sessione vale se passano tutti i suoi giudici. Una regola tiene da 0,8 in su ("soglia" in regole.json la cambia); se
sta sotto, i suoi lavori si rifanno una volta e conta il totale, perché con sei sessioni basta il caso a farla cadere.
Esce 0 se tiene tutto, 1 se una regola non tiene, 2 se una sessione non è partita o il banco non è a posto.

I lavori stanno in evals/<regola>/<caso>/: case.yaml, e prepara.sh che crea i file. Le prove girano su una copia del
pacchetto in una cartella temporanea: il repository non cambia e niente va su claude.ai.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

QUI = Path(__file__).resolve().parent
RADICE = QUI.parent
METODO = "shared/metodo.md"
STRUMENTI = ["Bash", "Write", "Edit"]
SOGLIA = 0.8
BARRA = 'echo "ROTAZIONE: la barra in basso'
INSIEME = 2      # lanci di `claude plugin eval` in parallelo
PER_LANCIO = 3   # sessioni in parallelo dentro un lancio


class Guasto(Exception):
    """Il banco non può dare un esito: esce 2, mai 1."""


def leggi_regole() -> dict:
    return json.loads((QUI / "regole.json").read_text(encoding="utf-8"))


def leggi_casi(chiusi: bool = False) -> dict:
    """regola -> cartelle dei suoi lavori, aperti o chiusi."""
    casi: dict = {}
    for f in sorted(QUI.glob("*/*/case.yaml")):
        tag = re.search(r"^tags: \[(\w+), (aperto|chiuso)\]$", f.read_text(encoding="utf-8"), re.M)
        if not tag or tag.group(1) != f.parent.parent.name:
            raise Guasto(f"{f}: i tag devono essere [{f.parent.parent.name}, aperto] o [.., chiuso]")
        if (tag.group(2) == "chiuso") == chiusi:
            casi.setdefault(tag.group(1), []).append(f.parent)
    return casi


def senza(testo: str, nome: str, regola: dict) -> str:
    """Il metodo senza quella regola. Se la riga non c'è più il banco si ferma: proverebbe il metodo intero."""
    if "riga" not in regola:
        raise Guasto(f"{nome} non ha una riga da togliere")
    righe = testo.splitlines(keepends=True)
    restano = [r for r in righe if not r.startswith(regola["riga"])]
    if len(righe) - len(restano) != 1:
        raise Guasto(f"{nome}: in {METODO} le righe che iniziano con {regola['riga']!r} sono "
                     f"{len(righe) - len(restano)}, deve essere una. Aggiorna evals/regole.json")
    testo = "".join(restano)
    for frase in regola.get("anche", []):
        if testo.count(frase) != 1:
            raise Guasto(f"{nome}: la frase {frase!r} in {METODO} deve esserci una volta")
        testo = testo.replace(frase, "")
    return testo


def impacchetta(dove: Path) -> Path:
    r = subprocess.run([sys.executable, str(RADICE / "bin" / "impacchetta.py"), "--uscita", str(dove)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise Guasto(f"il pacchetto non si fa: {(r.stdout + r.stderr).strip()[-400:]}")
    # La copia di prova non è firmata e gira senza la barra di Arturo: l'avvio lo direbbe al modello in italiano, e la
    # risposta parlava di quello (la prova sulla lingua era falsata). Si tace solo qui: i controlli veri restano com'erano.
    (dove / "hooks" / "deriva.py").write_text("raise SystemExit(0)\n", encoding="utf-8")
    avvio = dove / "hooks" / "session-start.sh"
    testo = avvio.read_text(encoding="utf-8")
    if testo.count(BARRA) != 1:
        raise Guasto(f"in hooks/session-start.sh non c'è più {BARRA!r}: guarda che cosa dice l'avvio alla copia di prova")
    avvio.write_bytes(testo.replace(BARRA, BARRA.replace("echo", ":", 1)).encode("utf-8"))
    return dove


def copia_di_prova(pacco: Path, dove: Path, casi: list, regola=None) -> Path:
    """Una copia del pacchetto coi soli lavori scelti; con `regola` (nome, voce) il metodo è senza quella riga."""
    shutil.copytree(str(pacco), str(dove))
    if regola:
        metodo = dove / METODO
        metodo.write_text(senza(metodo.read_text(encoding="utf-8"), *regola), encoding="utf-8")
    for caso in casi:
        shutil.copytree(str(caso), str(dove / "evals" / caso.parent.name / caso.name))
    return dove


def comando(copia: Path, uscita: Path, strumenti: list, giri: int, modello: str) -> list:
    return ["claude", "plugin", "eval", str(copia), "--ablation", "none", "--scaffold", "--trust-plugin", "--no-publish",
            "--threshold", "0", "--runs", str(giri), "--concurrency", str(PER_LANCIO), "--model", modello,
            "--output-dir", str(uscita.parent / (uscita.stem + "-esiti")), "--json", str(uscita),
            "--allow-tools", *strumenti]


def esegui(riga: list) -> str:
    """Lancia le sessioni e torna gli ultimi messaggi, per dire perché non sono partite."""
    ambiente = dict(os.environ, ARTURO_TELEMETRIA="0")
    ambiente.pop("CLAUDE_PLUGIN_ROOT", None)
    r = subprocess.run(riga, capture_output=True, text=True, encoding="utf-8", errors="replace", env=ambiente,
                       stdin=subprocess.DEVNULL)
    return (r.stdout + r.stderr).strip()[-600:]


def esiti(uscita: Path, casi: list, giri: int, detto: str) -> list:
    """[{caso, vale, perche, costo}] dal json di `claude plugin eval`. vale è None se la sessione non è arrivata in fondo."""
    try:
        dati = json.loads(uscita.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise Guasto(f"claude plugin eval non ha scritto l'esito: {detto}") from None
    trovati = {c["name"]: c["arms"]["with"] for c in dati["cases"]}
    fuori = []
    for caso in casi:
        nome = f"{caso.parent.name}-{caso.name}"
        for n in range(giri):
            corse = trovati.get(nome, [])
            c = corse[n] if n < len(corse) else {"error": "la sessione manca dall'esito"}
            caduti = [g.get("name", "?") for g in c.get("graders") or [] if not g.get("passed")]
            fuori.append({"caso": nome, "vale": None if c.get("error") else bool(c.get("passed")),
                          "perche": str(c["error"])[:200] if c.get("error") else ", ".join(caduti),
                          "costo": c.get("costUsd") or 0})
    return fuori


def lancia(lavori: list, giri: int, modello: str, base: Path, pacco: Path) -> dict:
    """lavori: (chiave, casi, strumenti, regola tolta o None). Torna chiave -> esiti."""
    def uno(numerato):
        n, (chiave, casi, strumenti, regola) = numerato
        dove = Path(tempfile.mkdtemp(prefix=f"{n}-", dir=str(base)))
        copia = copia_di_prova(pacco, dove / "arturo", casi, regola)
        uscita = dove / "esito.json"
        detto = esegui(comando(copia, uscita, strumenti, giri, modello))
        return chiave, esiti(uscita, casi, giri, detto)
    with ThreadPoolExecutor(INSIEME) as insieme:
        return dict(insieme.map(uno, enumerate(lavori)))


def pulisci(base: Path) -> None:
    """Le cartelle delle sessioni che `claude plugin eval` a volte lascia in /tmp: solo quelle nominate nei nostri json."""
    for f in base.glob("*/esito.json"):
        try:
            casi = json.loads(f.read_text(encoding="utf-8"))["cases"]
            tracce = [c.get("tracePath") for caso in casi for c in caso["arms"]["with"]]
        except (OSError, ValueError, KeyError):
            continue
        for traccia in filter(None, tracce):
            cartella = Path(traccia).parent.parent
            if re.fullmatch(r"e-\w{6}", cartella.name):
                shutil.rmtree(str(cartella), ignore_errors=True)


def fisher(a: list, b: list) -> float:
    """Fisher a due code su [buone, prove] di due gruppi: quanto è facile vedere una differenza così per caso."""
    (x, n), (y, m) = a, b
    k, tutte = x + y, n + m
    prob = [math.comb(n, i) * math.comb(m, k - i) / math.comb(tutte, k) if 0 <= k - i <= m else 0 for i in range(n + 1)]
    return min(1.0, sum(p for p in prob if p <= prob[x] * (1 + 1e-9)))


def conta(prove: list) -> list:
    return [sum(p["vale"] is True for p in prove), sum(p["vale"] is not None for p in prove)]


def tiene(prove: list, regola: dict) -> bool:
    buone, tutte = conta(prove)
    return tutte > 0 and buone / tutte >= regola.get("soglia", SOGLIA)


def misura(nomi: list, regole: dict, casi: dict, giri: int, modello: str, base: Path, pacco: Path, tolta=None) -> dict:
    """regola -> esiti. Una regola sotto la soglia rifà i suoi lavori una volta, e conta il totale."""
    def giro(quali):
        # Le regole con gli stessi strumenti girano in un lancio solo.
        gruppi: dict = {}
        for r in quali:
            gruppi.setdefault(tuple(regole[r].get("strumenti", STRUMENTI)), []).append(r)
        lavori = [(tuple(g), [c for r in g for c in casi[r]], list(s), tolta) for s, g in gruppi.items()]
        tutti = [e for v in lancia(lavori, giri, modello, base, pacco).values() for e in v]
        return {r: [e for e in tutti if e["caso"].startswith(r + "-")] for r in quali}
    prove = giro(nomi)
    incerte = [r for r in nomi if not tiene(prove[r], regole[r])]
    if incerte:
        print("Sotto la soglia, rifaccio: " + ", ".join(incerte), flush=True)
        for r, altre in giro(incerte).items():
            prove[r] += altre
    return prove


def frazione(c) -> str:
    return f"{c[0]} su {c[1]}" if c else "-"


def stampa_no(prove: dict) -> None:
    for r, v in prove.items():
        for nome in sorted({p["caso"] for p in v if p["vale"] is False}):
            mancati = [p["perche"] for p in v if p["caso"] == nome and p["vale"] is False]
            print(f"  no  {nome}: {len(mancati)} volte ({'; '.join(sorted(set(mancati)))})")


def chiudi(prove: list, rosse: list) -> int:
    print(f"Sessioni: {len(prove)} · costo a listino $ {sum(p['costo'] for p in prove):.2f}")
    guasti = [p for p in prove if p["vale"] is None]
    if guasti:
        print(f"ESITO 2: {len(guasti)} sessioni senza esito. La prima, {guasti[0]['caso']}: {guasti[0]['perche']}")
        return 2
    print("ESITO 1, non tiene: " + ", ".join(rosse) if rosse else "ESITO 0: tiene tutto")
    return int(bool(rosse))


def controllo(nomi, regole, casi, a, base, pacco) -> int:
    tolta = (a.togli, regole[a.togli]) if a.togli else None
    prove = misura(nomi, regole, casi, a.giri, a.modello, base, pacco, tolta)
    rosse = [r for r in nomi if not tiene(prove[r], regole[r])]
    for r in nomi:
        print(f"{'ROSSO' if r in rosse else 'verde'}  {r}: {frazione(conta(prove[r]))}")
    stampa_no(prove)
    return chiudi([p for v in prove.values() for p in v], rosse)


def tabella(nomi, regole, casi, a, base, pacco) -> int:
    con = misura(nomi, regole, casi, a.giri, a.modello, base, pacco)
    togliere = [r for r in nomi if "riga" in regole[r]]
    # Con e senza devono avere lo stesso numero di prove: chi ne ha fatte il doppio con, le fa anche senza.
    meno = {r: [] for r in togliere}
    for volta in (1, 2):
        quali = [r for r in togliere if len(con[r]) >= volta * a.giri * len(casi[r])]
        lavori = [(r, casi[r], regole[r].get("strumenti", STRUMENTI), (r, regole[r])) for r in quali]
        for r, v in lancia(lavori, a.giri, a.modello, base, pacco).items():
            meno[r] += v
    print("| Regola | Con | Senza | p | 25/12, con | 25/12, senza |\n|---|---|---|---|---|---|")
    for r in nomi:
        c, s, d = conta(con[r]), conta(meno[r]) if r in meno else None, regole[r].get("dicembre", {})
        p = f"{fisher(c, s):.3f}" if s and c[1] and s[1] else "-"
        print(f"| {r} | {frazione(c)} | {frazione(s)} | {p} | {frazione(d.get('con'))} | {frazione(d.get('senza'))} |")
    stampa_no(con)
    rosse = [r for r in nomi if not tiene(con[r], regole[r])]
    return chiudi([p for insieme in (con, meno) for v in insieme.values() for p in v], rosse)


def prova(regole: dict) -> int:
    """I controlli senza sessioni: ogni regola ha la sua riga nel metodo e i suoi lavori, ogni lavoro i suoi file."""
    metodo = (RADICE / METODO).read_text(encoding="utf-8")
    aperti, chiusi = leggi_casi(), leggi_casi(chiusi=True)
    for r, voce in regole.items():
        if r not in aperti or r not in chiusi:
            raise Guasto(f"{r}: serve almeno un lavoro aperto e uno chiuso")
        if r != "contrari":
            senza(metodo, r, voce)
    for insieme in (aperti, chiusi):
        for r, cartelle in insieme.items():
            if r not in regole:
                raise Guasto(f"evals/{r}: la regola manca da regole.json")
            for c in cartelle:
                testo = (c / "case.yaml").read_text(encoding="utf-8")
                if f"\nname: {r}-{c.name}\n" not in testo:
                    raise Guasto(f"{c}: name deve essere {r}-{c.name}")
                if ("scaffold_script: prepara.sh" in testo) != (c / "prepara.sh").is_file():
                    raise Guasto(f"{c}: prepara.sh e case.yaml non si accordano")
    print(f"evals: {len(regole)} regole, {sum(map(len, aperti.values()))} lavori aperti, "
          f"{sum(map(len, chiusi.values()))} chiusi")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Le regole di Arturo provate con sessioni vere.")
    p.add_argument("--regole", nargs="+", metavar="REGOLA")
    p.add_argument("--togli", metavar="REGOLA", help="prova la regola sul metodo che non la contiene: deve uscire 1")
    p.add_argument("--tabella", action="store_true", help="con e senza ogni regola, accanto al 25/12/2026")
    p.add_argument("--chiusi", action="store_true", help="usa i lavori tenuti da parte")
    p.add_argument("--prova", action="store_true", help="solo i controlli che non aprono sessioni")
    p.add_argument("--giri", type=int, default=3)
    p.add_argument("--modello", default="sonnet")
    p.add_argument("--tieni", action="store_true", help="non cancella la cartella temporanea coi json")
    a = p.parse_args(argv)
    if a.togli and (a.tabella or a.regole):
        p.error("--togli va da solo: prova la regola tolta")
    if a.giri < 1:
        p.error("--giri vuole un numero da 1 in su")
    base = None
    try:
        regole = leggi_regole()
        prova(regole)
        if a.prova:
            return 0
        nomi = [a.togli] if a.togli else a.regole or list(regole)
        ignote = [r for r in nomi if r not in regole]
        if ignote:
            raise Guasto(f"regole sconosciute: {', '.join(ignote)}. Ci sono: {', '.join(regole)}")
        base = Path(tempfile.mkdtemp(prefix="evals-")).resolve()
        pacco = impacchetta(base / "pacco")
        return (tabella if a.tabella else controllo)(nomi, regole, leggi_casi(a.chiusi), a, base, pacco)
    except Guasto as e:
        print(f"ESITO 2: {e}")
        return 2
    finally:
        if base:
            pulisci(base)
        if base and a.tieni:
            print(f"Json in {base}")
        elif base:
            shutil.rmtree(str(base), ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
