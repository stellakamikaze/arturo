#!/usr/bin/env python3
"""T01-T24: l'archivio dei todo e la CLI `arturo todo` (3/10/2026).

T01 aggiungi, lista, fatto. T02 la ricostruzione dal registro non cambia se una
riga arriva due volte da un merge. T03 una riga rotta si salta e il resto si
legge, anche un crea senza titolo o con un id che non è un numero di todo. T04
gli accenti restano accenti. T05 scadenze, date in italiano e `oggi`. T06 un
todo che aspetta un altro. T07 lo schema di --json, che leggono pannello e web.
T08 otto processi che scrivono insieme non perdono eventi ne' doppiano id. T09
FERMO viene dallo stato, non da chi agisce. T10 i todo partono con /fine solo
verso un remote privato. T11 /inizio, /fine e la skill usano l'archivio. T12 due
macchine con lo stesso id: il piu' recente cambia numero e gli eventi seguono.
T13 un valore fuori lista o un progetto vuoto si rifiuta e non scrive niente, e
ogni errore di comando è in italiano.

Ciclo 1.5, i prerequisiti comuni di pannello e pagina web:
T14 ripristina rimette stato e motivo esatti, anche senza virgolette, inizia
porta in corso. T15 il segno annullo resta negli eventi di stato e modifica e si
vede nella storia. T16 deciso scrive nota e passaggio a io in una sola write,
solo da decidi e mai su un todo chiuso. T17 la versione degli eventi e quella
delle viste sono separate, anche nel JSON della CLI. T18 il contratto:
CHIAVI_TODO, scadenza_testo e la descrizione dei gruppi. T19 Lucchetto pubblico
e scrivi_json_atomico; un .lock in cancellazione che risponde PermissionError a stat() vale come occupato
(#6622, Windows con Python 3.8). T21 COMANDI fa
aiuto, smistamento e messaggio di errore. T22 un .lock non parte mai con /fine.
T23 tabella degli stati e conteggi per progetto stanno nel store. T24 /aggiorna
mostra il codice di bin/ e dei mod, /diagnosi legge l'archivio. T25 da_dove sceglie il todo
da cui ripartire con una regola fissa e il motivo in parole: persona prima, poi chi sblocca,
scaduti, scadenza vicina. Fermi e attese restano fuori. T26 la vista porta il blocco progetti:
parola di stato, riga scritta o calcolata, catena dei "dopo" e todo da cui partire (#3887).
T27 una scadenza gg/mm senza anno vale la data più vicina (review del 7/11/2026, finding 32): dal 3/10
"15/1" è il gennaio che viene, "1/10" resta due giorni fa; la conferma dice la data. Rosso su 0b083f5.
T29 la lista si legge anche nella console di Windows (23/11/2026): ogni gruppo apre con una riga titolo
"── TOCCA A TE · 2 ───", i titoli stanno in colonna, uno scaduto ha "!" davanti alla scadenza, todo progetti ha
la barra dei chiusi; tutto sta in CP850. Veleni a mano: titolo() senza "── ", ljust(colonna) tolto, "! " tolto.
Sulla base b8eff39 ogni controllo deve fallire.
T30 fuori da git il progetto è la cartella della base dei progetti, o una cartella con i suoi handoff;
stato --togli toglie la riga sbagliata (#5845).
T31 un todo quasi uguale a uno aperto non nasce: uscita 4, --forza lo scrive (#7358). T32 scadi scarta i todo
di Claude fermi da 30 giorni (#7358). T36 un passo di un computer con l'orologio avanti non copre quelli scritti
dopo, e un passo che non vale non si conferma (revisione del 13/12/2026, M11, #7523).
"""
from __future__ import annotations

import argparse
import datetime as dt
import importlib.machinery
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from leggi_testi import testo_readme  # noqa: E402
from fine_testo import blocco_sync, testo_fine  # noqa: E402

BASH = shutil.which("bash") or "bash"
OGGI = "2026-10-03"  # un sabato
GIT_ENV = {
    "GIT_AUTHOR_NAME": "prova", "GIT_AUTHOR_EMAIL": "prova@example.invalid",
    "GIT_COMMITTER_NAME": "prova", "GIT_COMMITTER_EMAIL": "prova@example.invalid",
    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
}
_CARICATI = []


def modulo(repo: Path, nome: str):
    """Carica bin/<nome> del repo da provare come modulo nuovo (niente cache tra repo diversi)."""
    file = repo / "bin" / nome
    if not file.is_file():
        raise FileNotFoundError(file)
    bin_dir = str(repo / "bin")
    sys.path.insert(0, bin_dir)
    vecchio_store = sys.modules.pop("todo_store", None)
    try:
        caricatore = importlib.machinery.SourceFileLoader(f"prova_{len(_CARICATI)}_{file.stem}", str(file))
        spec = importlib.util.spec_from_loader(caricatore.name, caricatore)
        m = importlib.util.module_from_spec(spec)
        caricatore.exec_module(m)
    finally:
        sys.path.remove(bin_dir)
        sys.modules.pop("todo_store", None)
        if vecchio_store is not None:
            sys.modules["todo_store"] = vecchio_store
    _CARICATI.append(m)
    return m


def store(repo: Path):
    return modulo(repo, "todo_store.py")


def chiavi_todo(repo: Path) -> set:
    """Le chiavi del contratto si leggono dal store: e' l'unico punto in cui stanno (P6)."""
    return set(store(repo).CHIAVI_TODO)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


class Casa:
    """Una HOME di prova con la CLI del repo da provare."""

    def __init__(self, repo: Path, base: Path):
        self.repo = repo
        self.home = base / "home"
        self.home.mkdir()
        self.registro = self.home / ".claude" / "data" / "todo" / "eventi.jsonl"

    def cli(self, *argomenti: str, ok: bool = True, ingresso: str = "") -> subprocess.CompletedProcess:
        env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home), ARTURO_OGGI=OGGI,
                   PYTHONIOENCODING="utf-8")
        env.pop("ARTURO_TODO", None)
        r = subprocess.run([sys.executable, str(self.repo / "bin" / "arturo"), "todo", *argomenti],
                           cwd=str(self.home), env=env, capture_output=True, timeout=60, input=ingresso.encode("utf-8"))
        r.stdout, r.stderr = r.stdout.decode("utf-8"), r.stderr.decode("utf-8")
        if ok:
            assert r.returncode == 0, f"arturo todo {' '.join(argomenti)}: rc={r.returncode} {r.stderr.strip()}"
        return r

    def json(self, *argomenti: str) -> dict:
        return json.loads(self.cli(*argomenti, "--json").stdout)

    def aperti(self) -> dict:
        return {t["id"]: t for g in self.json()["gruppi"] for t in g["todo"]}


def con_casa(repo: Path, prova) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        prova(Casa(repo, Path(tmp)))


def test_t01(repo: Path) -> None:
    def prova(c: Casa) -> None:
        assert "Nessun todo" in c.cli().stdout, "T01 la lista vuota non lo dice"
        r = c.cli("aggiungi", "Mandare il preventivo", "--progetto", "libro", "--chi", "tu")
        assert "#1" in r.stdout, f"T01 il numero non torna alla persona: {r.stdout!r}"
        testo = c.cli().stdout
        assert "TOCCA A TE" in testo and "Mandare il preventivo" in testo, f"T01 lista: {testo!r}"
        c.cli("fatto", "1")
        v = c.json()
        assert not c.aperti() and v["chiusi"] == 1, f"T01 fatto non chiude: {v}"
    con_casa(repo, prova)


def test_t02(repo: Path) -> None:
    def prova(c: Casa) -> None:
        c.cli("aggiungi", "Uno", "--progetto", "p")
        c.cli("nota", "1", "prima nota")
        c.cli("modifica", "1", "--priorita", "alta")
        prima = c.json("mostra", "1")
        righe = read(c.registro)
        c.registro.write_text(righe + righe, encoding="utf-8")  # il merge che porta tutto due volte
        dopo = c.json("mostra", "1")
        assert prima == dopo, f"T02 la ricostruzione cambia con righe doppie:\n{prima}\n{dopo}"
        assert c.json()["avvisi"] == [], "T02 righe doppie trattate come errori"
        # Righe senza ev: due righe diverse restano due, la stessa riga ripetuta conta una volta.
        tre = '{"v":1,"ts":"2026-10-03T11:00:00+00:00","todo":"A3","tipo":"crea","id":3,"dati":{"titolo":"Tre senza ev"}}\n'
        quattro = '{"v":1,"ts":"2026-10-03T11:00:01+00:00","todo":"A4","tipo":"crea","id":4,"dati":{"titolo":"Quattro senza ev"}}\n'
        with open(c.registro, "a", encoding="utf-8") as f:
            f.write(tre + quattro + tre)
        titoli = sorted(t["titolo"] for t in c.aperti().values())
        assert titoli == ["Quattro senza ev", "Tre senza ev", "Uno"], f"T02 una riga senza ev sparisce: {titoli}"
        assert c.json()["avvisi"] == [], f"T02 avvisi con righe senza ev: {c.json()['avvisi']}"
    con_casa(repo, prova)


def test_t03(repo: Path) -> None:
    def prova(c: Casa) -> None:
        c.cli("aggiungi", "Prima", "--progetto", "p")
        with open(c.registro, "a", encoding="utf-8") as f:
            f.write('{"rotta": \n')
        c.cli("aggiungi", "Dopo la riga rotta", "--progetto", "p")
        r = c.cli()
        assert "Prima" in r.stdout and "Dopo la riga rotta" in r.stdout, f"T03 lista: {r.stdout!r}"
        assert "illeggibile" in r.stderr, f"T03 la riga rotta non viene segnalata: {r.stderr!r}"
        # JSON valido con la forma sbagliata: dati non dizionario, todo non stringa.
        with open(c.registro, "a", encoding="utf-8") as f:
            f.write('{"v":1,"ts":"2026-10-03T11:00:00+00:00","ev":"z1","todo":"Y","tipo":"crea","id":5,"dati":"rotto"}\n')
            f.write('{"v":1,"ts":"2026-10-03T11:00:01+00:00","ev":"z2","todo":["a"],"tipo":"crea","id":6,"dati":{}}\n')
            # Un campo con un valore che la lettura non sa usare: data non valida, chi fuori lista.
            f.write('{"v":1,"ts":"2026-10-03T11:00:02+00:00","ev":"z3","todo":"W","tipo":"crea","id":7,"dati":{"titolo":"x","scadenza":"boh"}}\n')
            f.write('{"v":1,"ts":"2026-10-03T11:00:03+00:00","ev":"z4","todo":"K","tipo":"crea","id":8,"dati":{"titolo":"x","chi":"boh"}}\n')
            # Un crea senza nome o con un id che non e' un numero di todo: nella lista sarebbe una riga vuota,
            # e true prenderebbe il posto di #1 (per Python true == 1).
            f.write('{"v":1,"ts":"2000-01-01T00:00:00+00:00","ev":"z5","todo":"B","tipo":"crea","id":true,"dati":{"titolo":"booleano"}}\n')
            f.write('{"v":1,"ts":"2026-10-03T11:00:05+00:00","ev":"z6","todo":"N","tipo":"crea","id":9,"dati":null}\n')
            f.write('{"v":1,"ts":"2026-10-03T11:00:06+00:00","ev":"z7","todo":"E","tipo":"crea","id":10,"dati":{"titolo":""}}\n')
            f.write('{"v":1,"ts":"2026-10-03T11:00:07+00:00","ev":"z8","todo":"S","tipo":"crea","id":11,"dati":{"titolo":"  "}}\n')
            f.write('{"v":1,"ts":"2026-10-03T11:00:08+00:00","ev":"z9","todo":"M","tipo":"crea","id":-4,"dati":{"titolo":"meno"}}\n')
        r = c.cli("--json", ok=False)
        assert r.returncode == 0, f"T03 una riga con la forma sbagliata ferma l'archivio: {r.stderr.strip()}"
        v = json.loads(r.stdout)
        titoli = sorted(t["titolo"] for g in v["gruppi"] for t in g["todo"])
        assert titoli == ["Dopo la riga rotta", "Prima"], f"T03 una riga con la forma sbagliata rompe l'archivio: {titoli}"
        assert len([a for a in v["avvisi"] if "illeggibile" in a]) == 10, f"T03 avvisi delle righe rotte: {v['avvisi']}"
        numeri = {t["titolo"]: t["id"] for g in v["gruppi"] for t in g["todo"]}
        assert numeri == {"Prima": 1, "Dopo la riga rotta": 2}, f"T03 un id non valido cambia i numeri: {numeri}"
        assert not [a for a in v["avvisi"] if "esisteva già" in a], f"T03 un id booleano conta come #1: {v['avvisi']}"
    con_casa(repo, prova)


def test_t04(repo: Path) -> None:
    def prova(c: Casa) -> None:
        titolo = "Perché è già lì: città, più avanti — «Ciò»"  # dato di prova UTF-8: le virgolette basse restano
        c.cli("aggiungi", titolo, "--progetto", "p", "--quando", "più avanti")
        assert c.aperti()[1]["titolo"] == titolo, "T04 il titolo con gli accenti cambia"
        assert c.aperti()[1]["quando"] == "più avanti", "T04 il quando con l'accento cambia"
        assert titolo.encode("utf-8") in c.registro.read_bytes(), "T04 il registro non è utf-8"
        assert titolo in c.cli().stdout, "T04 la lista stampa male gli accenti"
    con_casa(repo, prova)


def test_t05(repo: Path) -> None:
    def prova(c: Casa) -> None:
        c.cli("aggiungi", "Scaduto", "--progetto", "p", "--scadenza", "1/10")
        c.cli("aggiungi", "Domani", "--progetto", "p", "--scadenza", "domani")
        c.cli("aggiungi", "Venerdì", "--progetto", "p", "--scadenza", "venerdì")
        c.cli("aggiungi", "Senza data", "--progetto", "p")
        a = c.aperti()
        assert (a[1]["scadenza"], a[1]["giorni"]) == ("2026-10-01", -2), f"T05 gg/mm: {a[1]}"
        assert a[2]["scadenza"] == "2026-10-04", f"T05 domani: {a[2]}"
        assert a[3]["scadenza"] == "2026-10-09", f"T05 venerdì da sabato: {a[3]}"
        ordine = [t["id"] for t in c.json()["gruppi"][0]["todo"]]
        assert ordine[0] == 1, f"T05 lo scaduto non sta in cima: {ordine}"
        assert "scaduto da 2 g" in c.cli().stdout, "T05 la lista non dice da quanto è scaduto"
        oggi = [t["id"] for t in c.json("oggi")["todo"]]
        assert oggi == [1, 2], f"T05 oggi --giorni 3 deve dare scaduto e domani: {oggi}"
    con_casa(repo, prova)


def test_t06(repo: Path) -> None:
    def prova(c: Casa) -> None:
        c.cli("aggiungi", "Prova della bozza", "--progetto", "p", "--chi", "decidi")
        c.cli("aggiungi", "Rilascio su main", "--progetto", "p", "--chi", "io")
        c.cli("dopo", "2", "1")
        assert c.aperti()[2]["attende"] == [1], f"T06 #2 non aspetta #1: {c.aperti()[2]}"
        assert "aspetta #1" in c.cli().stdout, "T06 la lista non mostra l'attesa"
        c.cli("fatto", "1")
        t = c.aperti()[2]
        assert t["dopo"] == [1] and t["attende"] == [], f"T06 chiuso #1, #2 aspetta ancora: {t}"
    con_casa(repo, prova)


def test_t07(repo: Path) -> None:
    def prova(c: Casa) -> None:
        c.cli("aggiungi", "Uno", "--progetto", "p", "--perche", "firma")
        v = c.json()
        assert {"versione", "oggi", "progetto", "gruppi", "chiusi", "avvisi"} <= set(v), f"T07 chiavi: {set(v)}"
        assert [g["tipo"] for g in v["gruppi"]] == ["tu", "decidi", "io", "fermo"], "T07 ordine dei gruppi"
        t = v["gruppi"][0]["todo"][0]
        chiavi = chiavi_todo(repo)
        assert set(t) == chiavi, f"T07 chiavi del todo: {sorted(set(t) ^ chiavi)}"
        assert "uid" not in json.dumps(v), "T07 l'uid interno esce nel contratto"
    con_casa(repo, prova)


def test_t08(repo: Path) -> None:
    def prova(c: Casa) -> None:
        c.cli("aggiungi", "Todo comune", "--progetto", "p")

        def crea(n: int) -> subprocess.CompletedProcess:
            return c.cli("aggiungi", f"processo {n}", "--progetto", "p", ok=False)

        def annota(n: int) -> subprocess.CompletedProcess:
            return c.cli("nota", "1", f"nota {n}", ok=False)  # fuori da Windows le note non passano dal lucchetto
        with ThreadPoolExecutor(max_workers=12) as pool:
            fatti = list(pool.map(crea, range(24)))
        with ThreadPoolExecutor(max_workers=16) as pool:
            fatti += list(pool.map(annota, range(64)))
        cadute = [r for r in fatti if r.returncode != 0]
        # L'errore del primo processo caduto entra nel messaggio: senza, il gate diceva solo quante (#6622).
        assert not cadute, (f"T08 {len(cadute)} scritture in parallelo fallite, la prima: "
                            f"{' '.join(cadute[0].args[3:])}: {cadute[0].stderr.strip()[-600:]}" if cadute else "")
        righe = [r for r in read(c.registro).splitlines() if r.strip()]
        assert len(righe) == 89, f"T08 eventi persi o spezzati: {len(righe)} righe su 89"
        for r in righe:
            json.loads(r)
        aperti = c.aperti()
        assert sorted(aperti) == list(range(1, 26)), f"T08 id doppi o mancanti: {sorted(aperti)}"
        assert len(aperti[1]["note"]) == 64, f"T08 note perse: {len(aperti[1]['note'])} su 64"
        assert c.json()["avvisi"] == [], f"T08 avvisi: {c.json()['avvisi']}"
    con_casa(repo, prova)


def test_t09(repo: Path) -> None:
    def prova(c: Casa) -> None:
        c.cli("aggiungi", "Login Google", "--progetto", "p", "--chi", "io")
        c.cli("ferma", "1", "aspetta le credenziali")
        v = c.json()
        assert [t["id"] for t in v["gruppi"][3]["todo"]] == [1], f"T09 ferma non porta in FERMO: {v['gruppi']}"
        assert not v["gruppi"][2]["todo"], "T09 un todo fermo resta in FACCIO IO"
        assert "aspetta le credenziali" in c.cli().stdout, "T09 il motivo non si vede"
        c.cli("riprendi", "1")
        assert c.aperti()[1]["gruppo"] == "io", "T09 riprendi non torna a chi agisce"
    con_casa(repo, prova)


def _sync(repo: Path, base: Path, visibilita: str, lucchetto: bool = False) -> str:
    """Esegue il Config Sync di /fine con un `gh` finto. Torna i file nel commit di sync."""
    home = base / visibilita / "home"
    cfg = home / ".claude"
    shutil.copytree(repo, cfg, ignore=shutil.ignore_patterns(".git", "*.pyc", "__pycache__"))
    env = dict(os.environ, HOME=str(home), USERPROFILE=str(home), **GIT_ENV)
    finto = base / visibilita / "bin"
    finto.mkdir()
    (finto / "gh").write_text(f"#!/bin/sh\necho {visibilita}\n", encoding="utf-8")
    (finto / "gh").chmod(0o755)
    env["PATH"] = f"{finto}{os.pathsep}{env['PATH']}"
    remoto = base / visibilita / "remoto.git"

    def git(*a: str, cwd: Path = cfg) -> str:
        # 120 s: su Windows un commit della copia dura 5 s a macchina ferma e oltre 30 sotto il gate (31/10/2026)
        r = subprocess.run(["git", *a], cwd=str(cwd), env=env, capture_output=True, text=True, timeout=120)
        assert r.returncode == 0, f"git {a}: {r.stderr}"
        return r.stdout
    git("init", "-q", "--bare", str(remoto), cwd=base)
    git("init", "-q", "-b", "main")
    git("add", "-A")
    git("commit", "-qm", "base")
    git("remote", "add", "origin", str(remoto))
    git("push", "-q", "origin", "main")
    (cfg / "data" / "todo").mkdir(parents=True)
    (cfg / "data" / "todo" / "eventi.jsonl").write_text('{"tipo":"crea"}\n', encoding="utf-8")
    if lucchetto:  # un processo di arturo todo in corso, o interrotto, mentre gira /fine
        (cfg / "data" / "todo" / "eventi.jsonl.lock").write_text("", encoding="utf-8")
    (cfg / "commands" / "nota-locale.md").write_text("modifica\n", encoding="utf-8")
    # il segno del sync è un file già tracciato: dal 21/11/2026 (#6249, A3) un file nuovo delle cartelle di
    # Arturo esce solo verso un remote privato
    with open(cfg / "commands" / "fine.md", "a", encoding="utf-8") as f:
        f.write("\nmodifica\n")
    script = blocco_sync(repo, "T10")  # dal 22/12/2026 (#7750) arturo chiusura chiudi
    r = subprocess.run([BASH, "-c", script], cwd=str(home), env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, f"T10 sync {visibilita}: {r.stderr}"
    return git("show", "--name-only", "--format=", "HEAD")


def test_t10(repo: Path) -> None:
    assert "data/todo/" in read(repo / ".gitignore").splitlines(), "T10 data/todo non è in .gitignore"
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        pubblico = _sync(repo, base, "PUBLIC")
        assert "commands/fine.md" in pubblico, f"T10 il sync pubblico non ha committato niente: {pubblico!r}"
        assert "commands/nota-locale.md" not in pubblico, "T10 un comando nuovo della persona parte verso un remote pubblico"
        assert "data/todo" not in pubblico, "T10 i todo partono verso un remote pubblico"
        privato = _sync(repo, base, "PRIVATE")
        assert "data/todo/eventi.jsonl" in privato, f"T10 i todo non viaggiano col remote privato: {privato!r}"
        assert "commands/nota-locale.md" in privato, f"T10 il comando nuovo non viaggia col remote privato: {privato!r}"


def test_t11(repo: Path) -> None:
    fine = testo_fine(repo)
    inizio = read(repo / "commands" / "inizio.md")
    assert "arturo todo aggiungi" in fine or "$TODO aggiungi" in fine, "T11 /fine non scrive i todo"
    assert "bin/arturo" in fine and "bin/arturo" in inizio, "T11 /fine e /inizio non usano la CLI"
    assert "TaskCreate" not in inizio.replace("Non creare task di sessione (`TaskCreate`)", ""), \
        "T11 /inizio ricrea i task con TaskCreate invece di leggere l'archivio"
    skill = read(repo / "skills" / "todo" / "SKILL.md")
    assert "ricordami" in skill and "python3 ~/.claude/bin/arturo todo" in skill, "T11 skill todo"
    readme = testo_readme(repo)
    assert "bin/arturo" in readme, "T11 il README non racconta la CLI"
    vere = len([d for d in (repo / "skills").iterdir() if (d / "SKILL.md").is_file()])
    scritti = re.findall(r"\*\*(\d+) skill\*\*", readme) + re.findall(r"^skills/\s+(\d+) skill", readme, re.M)
    assert len(scritti) == 2 and set(scritti) == {str(vere)}, \
        f"T11 il README dice {scritti} skill, nel repository ce ne sono {vere}"
    albero = [r for r in readme.splitlines() if re.match(r"bin/\S*\s{2,}", r)]
    assert len(albero) == 1 and re.fullmatch(r"bin/\s+La CLI arturo e i suoi moduli", albero[0]), \
        f"T11 nell'albero del README bin/ va descritto una volta, come cartella: {albero}"


def test_t12(repo: Path) -> None:
    def prova(c: Casa) -> None:
        c.cli("aggiungi", "Su questa macchina", "--progetto", "p")
        altra = {"v": 1, "ts": "2099-01-01T00:00:00.000000+00:00", "ev": "e" * 32, "todo": "a" * 32,
                 "tipo": "crea", "id": 1, "dati": {"titolo": "Dall'altra macchina", "progetto": "p"}}
        nota = {"v": 1, "ts": "2099-01-01T00:00:01.000000+00:00", "ev": "f" * 32, "todo": "a" * 32,
                "tipo": "nota", "dati": {"testo": "nota dell'altra"}}
        with open(c.registro, "a", encoding="utf-8") as f:
            f.write(json.dumps(altra) + "\n" + json.dumps(nota) + "\n")
        a = c.aperti()
        assert a[1]["titolo"] == "Su questa macchina", f"T12 il todo più vecchio perde il numero: {a}"
        assert a[2]["titolo"] == "Dall'altra macchina" and a[2]["note"] == ["nota dell'altra"], f"T12: {a}"
        assert any("ora è #2" in x for x in c.json()["avvisi"]), "T12 il cambio di numero non viene detto"
    con_casa(repo, prova)


def test_t13(repo: Path) -> None:
    def prova(c: Casa) -> None:
        c.cli("aggiungi", "Uno", "--progetto", "p")
        prima = c.registro.read_bytes()
        for argomenti in (("modifica", "1", "--chi", "boh"), ("aggiungi", "Due", "--priorita", "urgente"),
                          ("aggiungi", "Tre", "--scadenza", "31/02"), ("fatto", "9"),
                          ("aggiungi", "Quattro", "--progetto", ""), ("modifica", "1", "--progetto", " "),
                          ("xyz",), ("ripristina", "1", "fatto", "--annullo"), ("mostra",)):
            r = c.cli(*argomenti, ok=False)
            assert r.returncode == 2 and r.stderr.startswith("Errore:"), f"T13 {argomenti}: rc={r.returncode} {r.stderr!r}"
            # Un comando sbagliato si spiega in italiano: niente "usage:" o "error:" di argparse.
            assert not re.search(r"usage:|error:|invalid choice|unrecognized|required", r.stderr), \
                f"T13 {argomenti}: messaggio in inglese: {r.stderr!r}"
        assert "progetto non può essere vuoto" in c.cli("aggiungi", "Cinque", "--progetto", "", ok=False).stderr, \
            "T13 un progetto vuoto"
        assert '"xyz"' in c.cli("xyz", ok=False).stderr, "T13 il comando sconosciuto non viene nominato"
        assert "tu, decidi, io" in c.cli("modifica", "1", "--chi", "boh", ok=False).stderr, "T13 i valori ammessi"
        assert c.registro.read_bytes() == prima, "T13 un comando rifiutato ha scritto nel registro"
    con_casa(repo, prova)


def test_t14(repo: Path) -> None:
    def prova(c: Casa) -> None:
        c.cli("aggiungi", "Uno", "--progetto", "p", "--chi", "io")
        c.cli("inizia", "1")
        assert c.aperti()[1]["stato"] == "in corso", f"T14 inizia non porta in corso: {c.aperti()[1]}"
        c.cli("ferma", "1", "aspetta la firma")
        c.cli("fatto", "1")
        assert not c.aperti(), "T14 fatto non chiude"
        c.cli("ripristina", "1", "fermo", "aspetta la firma")
        t = c.aperti()[1]
        assert (t["stato"], t["motivo"], t["gruppo"]) == ("fermo", "aspetta la firma", "fermo"), \
            f"T14 ripristina perde stato o motivo: {t}"
        c.cli("ripristina", "1", "in corso")
        t = c.aperti()[1]
        assert (t["stato"], t["motivo"], t["gruppo"]) == ("in corso", None, "io"), f"T14 ripristina in corso: {t}"
        # Uno stato di due parole senza virgolette, e da-fare come in-corso.
        for argomenti, atteso in ((("da", "fare"), ("da fare", None)), (("in", "corso", "di", "nuovo"), ("in corso", "di nuovo")),
                                  (("da-fare",), ("da fare", None)), (("fermo", "aspetta", "Rossi"), ("fermo", "aspetta Rossi"))):
            c.cli("ripristina", "1", *argomenti)
            t = c.aperti()[1]
            assert (t["stato"], t["motivo"]) == atteso, f"T14 ripristina 1 {' '.join(argomenti)}: {t}"
        prima = c.registro.read_bytes()
        r = c.cli("ripristina", "1", "boh", ok=False)
        assert r.returncode == 2 and "Valori ammessi" in r.stderr, f"T14 stato non valido: {r.stderr!r}"
        assert c.registro.read_bytes() == prima, "T14 un ripristina rifiutato ha scritto"
    con_casa(repo, prova)


def test_t15(repo: Path) -> None:
    def prova(c: Casa) -> None:
        c.cli("aggiungi", "Uno", "--progetto", "p", "--chi", "io")
        c.cli("fatto", "1")
        c.cli("ripristina", "1", "da fare")
        c.cli("modifica", "1", "--chi", "tu", "--annullo")
        c.cli("scarta", "1", "annullato dalla pagina", "--annullo")
        c.cli("riprendi", "1")
        eventi = [json.loads(r) for r in read(c.registro).splitlines() if r.strip()]
        segni = [(e["tipo"], e["dati"].get("annullo")) for e in eventi]
        assert segni == [("crea", None), ("stato", None), ("stato", True), ("modifica", True),
                         ("stato", True), ("stato", None)], f"T15 il segno annullo nel registro: {segni}"
        storia = c.json("mostra", "1")["storia"]
        assert [s["dati"].get("annullo", False) for s in storia] == [False, False, True, True, True, False], \
            f"T15 la storia di --json perde il segno: {storia}"
        testo = c.cli("mostra", "1").stdout
        assert testo.count("(annullo)") == 3, f"T15 mostra non segna gli annulli: {testo!r}"
        r = c.cli("nota", "1", "x", ok=False)
        assert r.returncode == 0, "T15 una nota normale si rompe"
    con_casa(repo, prova)


def test_t16(repo: Path) -> None:
    def prova(c: Casa) -> None:
        c.cli("aggiungi", "Scegliere il piano", "--progetto", "p", "--chi", "decidi")
        c.cli("aggiungi", "Tocca a me", "--progetto", "p", "--chi", "tu")
        prima = c.registro.read_bytes()
        r = c.cli("deciso", "2", "piano B", ok=False)
        assert r.returncode == 2 and r.stderr.startswith("Errore:") and "decidi" in r.stderr, \
            f"T16 deciso su un todo che non aspetta una scelta: rc={r.returncode} {r.stderr!r}"
        assert c.registro.read_bytes() == prima, "T16 un deciso rifiutato ha scritto"
        c.cli("deciso", "1", "piano B")
        t = c.aperti()[1]
        assert (t["chi"], t["gruppo"], t["note"]) == ("io", "io", ["Deciso: piano B"]), f"T16 deciso: {t}"
        nuove = c.registro.read_bytes()[len(prima):].decode("utf-8").splitlines()
        assert [json.loads(x)["tipo"] for x in nuove] == ["nota", "modifica"], f"T16 eventi: {nuove}"
        # Un todo chiuso non riceve decisioni: il suo chi=decidi resta, e nessuno ci lavora.
        c.cli("aggiungi", "Chiuso", "--progetto", "p", "--chi", "decidi")
        c.cli("fatto", "3")
        prima = c.registro.read_bytes()
        r = c.cli("deciso", "3", "piano C", ok=False)
        assert r.returncode == 2 and "chiuso" in r.stderr, f"T16 deciso su un todo chiuso: rc={r.returncode} {r.stderr!r}"
        assert c.registro.read_bytes() == prima, "T16 un deciso su un todo chiuso ha scritto"
        # Un todo FERMO accetta la decisione e resta FERMO.
        c.cli("aggiungi", "Fermo", "--progetto", "p", "--chi", "decidi")
        c.cli("ferma", "4", "aspetta il cliente")
        r = c.cli("deciso", "4", "piano D")
        t = c.aperti()[4]
        assert (t["stato"], t["chi"], t["gruppo"]) == ("fermo", "io", "fermo"), f"T16 deciso su un todo FERMO: {t}"
        assert "FERMO" in r.stdout and "ora lo fa Claude" not in r.stdout, f"T16 la conferma su FERMO: {r.stdout!r}"
    con_casa(repo, prova)
    # Una sola write: chi legge a meta' non vede la nota senza il passaggio a io.
    ts = store(repo)
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp) / "eventi.jsonl"
        ts.aggiungi({"titolo": "Scegliere", "chi": "decidi"}, file)
        scritture, del_registro = [], set()
        vera, apri = os.write, os.open

        # Contano solo le write nel registro: su Windows anche il lucchetto (eventi.jsonl.lock) scrive il suo
        # segno con os.write, e T16 ne vedeva due (#6455).
        def apre(percorso, *a, **k):
            fd = apri(percorso, *a, **k)
            if os.path.normcase(str(percorso)) == os.path.normcase(str(file)):
                del_registro.add(fd)
            return fd

        def conta(fd, dati):
            if fd in del_registro:
                scritture.append(dati)
            return vera(fd, dati)

        chiudi = os.close

        def chiude(fd):  # un numero di fd chiuso torna libero per il lucchetto
            del_registro.discard(fd)
            return chiudi(fd)
        os.write, os.open, os.close = conta, apre, chiude
        try:
            ts.deciso(1, "piano B", file)
        finally:
            os.write, os.open, os.close = vera, apri, chiudi
        assert len(scritture) == 1 and scritture[0].count(b"\n") == 2, \
            f"T16 deciso non scrive in una sola write: {len(scritture)} write"


def test_t17(repo: Path) -> None:
    ts = store(repo)
    assert (ts.VERSIONE_EVENTI, ts.VERSIONE_VISTA) == (1, 1), "T17 le due versioni devono valere 1"
    assert not hasattr(ts, "VERSIONE"), "T17 resta una VERSIONE unica per eventi e viste"
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp) / "eventi.jsonl"
        # Eventi a una versione nuova: la vista resta alla sua, e viceversa.
        ts.VERSIONE_EVENTI = 7
        try:
            ts.aggiungi({"titolo": "Uno"}, file)
            todo, avvisi = ts.carica(file)
            vista_eventi_nuovi = ts.vista(todo, avvisi)["versione"]
        finally:
            ts.VERSIONE_EVENTI = 1
        assert json.loads(read(file).splitlines()[0])["v"] == 7, "T17 gli eventi non usano VERSIONE_EVENTI"
        assert vista_eventi_nuovi == 1, "T17 la vista segue la versione degli eventi"
        ts.VERSIONE_VISTA = 5
        try:
            ts.registra(1, "nota", {"testo": "x"}, file)
            vista_nuova = ts.vista(*ts.carica(file))["versione"]
        finally:
            ts.VERSIONE_VISTA = 1
        assert json.loads(read(file).splitlines()[1])["v"] == 1, "T17 gli eventi seguono la versione della vista"
        assert vista_nuova == 5, "T17 la vista non usa VERSIONE_VISTA"

    def prova(c: Casa) -> None:
        c.cli("aggiungi", "Uno", "--progetto", "p", "--scadenza", "oggi")
        for argomenti in ((), ("oggi",), ("progetti",)):
            assert c.json(*argomenti)["versione"] == 1, f"T17 versione di {argomenti or 'lista'}"
    con_casa(repo, prova)

    # Le due costanti valgono 1: solo cambiandole si vede quale legge la CLI.
    cli = modulo(repo, "arturo")
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp) / "eventi.jsonl"
        cli.ts.aggiungi({"titolo": "Uno", "scadenza": "oggi"}, file)

        def versioni() -> dict:
            fuori = {}
            for argomenti in (("lista",), ("oggi",), ("progetti",)):
                testo = io.StringIO()
                with redirect_stdout(testo):
                    assert cli.main(["todo", *argomenti, "--json"]) == 0, f"T17 {argomenti} non riesce"
                fuori[argomenti[0]] = json.loads(testo.getvalue())["versione"]
            return fuori
        # La CLI gira in questo processo, con la HOME vera: una fonte esterna della persona
        # (~/.claude/bin/fonte-task.local) prenderebbe il posto dell'archivio di prova.
        with mock.patch.dict(os.environ, {"ARTURO_TODO": str(file), "ARTURO_OGGI": OGGI}), \
                mock.patch.object(cli.ts, "comando_fonte", lambda file=None: None):
            for eventi, vista in ((7, 1), (1, 5)):
                with mock.patch.object(cli.ts, "VERSIONE_EVENTI", eventi), mock.patch.object(cli.ts, "VERSIONE_VISTA", vista):
                    lette = versioni()
                assert lette == {"lista": vista, "oggi": vista, "progetti": vista}, \
                    f"T17 con VERSIONE_EVENTI={eventi} e VERSIONE_VISTA={vista} la CLI scrive {lette}"


def test_t18(repo: Path) -> None:
    ts = store(repo)
    assert isinstance(ts.CHIAVI_TODO, tuple) and "scadenza_testo" in ts.CHIAVI_TODO, "T18 CHIAVI_TODO"
    src = read(Path(__file__))
    assert not re.search(r"^CHIAVI\w*\s*=", src, re.M), "T18 il banco tiene una sua copia delle chiavi"

    def prova(c: Casa) -> None:
        for titolo, scadenza in (("Oggi", "oggi"), ("Domani", "domani"), ("Tra cinque", "2026-10-08"),
                                 ("Ieri", "2026-10-02"), ("Due giorni fa", "2026-10-01"), ("Mai", "")):
            c.cli("aggiungi", titolo, "--progetto", "p", "--scadenza", scadenza)
        v = c.json()
        testi = {t["titolo"]: t["scadenza_testo"] for g in v["gruppi"] for t in g["todo"]}
        atteso = {"Oggi": "scade oggi", "Domani": "scade domani", "Tra cinque": "scade tra 5 g",
                  "Ieri": "scaduto ieri", "Due giorni fa": "scaduto da 2 g", "Mai": None}
        assert testi == atteso, f"T18 scadenza_testo: {testi}"
        for t in (t for g in v["gruppi"] for t in g["todo"]):
            assert set(t) == set(ts.CHIAVI_TODO), f"T18 chiavi: {sorted(set(t) ^ set(ts.CHIAVI_TODO))}"
        descrizioni = {g["tipo"]: g["descrizione"] for g in v["gruppi"]}
        assert descrizioni == {"tu": "Lo fai tu.", "decidi": "Serve una tua scelta, poi lavora Claude.",
                               "io": "Lo fa Claude.", "fermo": "Aspetta qualcosa o qualcuno."}, \
            f"T18 descrizione dei gruppi: {descrizioni}"
        lista = c.cli().stdout
        for testo in atteso.values():
            assert testo is None or testo in lista, f"T18 la lista non usa scadenza_testo: manca {testo!r}"
    con_casa(repo, prova)
    cli = read(repo / "bin" / "arturo")
    assert "def quando_scade" not in cli and "scadenza_testo" in cli, "T18 la CLI ha un suo testo della scadenza"


def test_t19(repo: Path) -> None:
    ts = store(repo)
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        file = base / "stato.json"
        entrato = threading.Event()

        def secondo() -> None:
            with ts.Lucchetto(file):
                entrato.set()
        with ts.Lucchetto(file):
            assert (base / "stato.json.lock").exists(), "T19 il lucchetto non crea il suo .lock"
            altro = threading.Thread(target=secondo)
            altro.start()
            time.sleep(0.3)
            assert not entrato.is_set(), "T19 il lucchetto lascia entrare un secondo processo"
        altro.join(5)
        assert entrato.is_set() and not (base / "stato.json.lock").exists(), "T19 il lucchetto non si libera"

        ts.scrivi_json_atomico(file, {"voce": "Bozza", "città": "è"})
        assert json.loads(read(file)) == {"voce": "Bozza", "città": "è"}, "T19 scrivi_json_atomico"
        prima = read(file)
        # La scrittura fallisce dopo la serializzazione, nel passo che mette il file al suo posto:
        # una versione che scrive direttamente su stato.json qui lo ha gia' rovinato.
        for passo in ("fsync", "replace"):
            def guasto(*_a, **_k):
                raise OSError(f"guasto di prova in os.{passo}")
            with mock.patch.object(ts.os, passo, guasto):
                try:
                    ts.scrivi_json_atomico(file, {"voce": "nuova"})
                except OSError:
                    pass
                else:
                    raise AssertionError(f"T19 un guasto in os.{passo} non dà errore: la scrittura non passa da lì")
            assert read(file) == prima, f"T19 un guasto in os.{passo} rovina il file di prima"
            assert sorted(x.name for x in base.iterdir()) == ["stato.json"], \
                f"T19 restano file temporanei dopo un guasto in os.{passo}: {sorted(x.name for x in base.iterdir())}"
        # Il lucchetto accetta anche un percorso scritto come stringa, come scrivi_json_atomico.
        try:
            lucchetto = ts.Lucchetto(str(file))
        except (AttributeError, TypeError) as errore:
            raise AssertionError(f"T19 il lucchetto non accetta un percorso stringa: {errore}")
        with lucchetto:
            assert (base / "stato.json.lock").exists(), "T19 il lucchetto con una stringa non crea il .lock"
        assert not (base / "stato.json.lock").exists(), "T19 il lucchetto con una stringa non si libera"
        # Su Windows con Python 3.8 un .lock appena cancellato da un altro processo risponde PermissionError
        # anche a stat(): vale come occupato, e al giro dopo il lucchetto si prende (#6622). Qui lo si
        # simula: il .lock di un altro sparisce mentre stat() risponde "accesso negato".
        lock = base / "stato.json.lock"
        lock.write_text("altro-processo", encoding="ascii")
        vero_stat = Path.stat
        colpi = []

        def stat_in_cancellazione(self, *a, **k):
            if self.name == lock.name and not colpi:
                colpi.append(str(self))
                lock.unlink()
                raise PermissionError(13, "Access is denied", str(self))
            return vero_stat(self, *a, **k)
        with mock.patch.object(ts, "_IN_CANCELLAZIONE", (PermissionError,), create=True), \
                mock.patch.object(Path, "stat", stat_in_cancellazione):
            try:
                with ts.Lucchetto(file):
                    assert lock.exists(), "T19 dopo il .lock in cancellazione il lucchetto non crea il suo"
            except PermissionError as errore:
                raise AssertionError(f"T19 un .lock in cancellazione fa cadere il lucchetto: {errore}")
        assert colpi, "T19 la prova del .lock in cancellazione non passa da stat()"
        assert not lock.exists(), "T19 il lucchetto preso dopo il .lock in cancellazione non si libera"


def test_t21(repo: Path) -> None:
    cli = modulo(repo, "arturo")
    assert isinstance(cli.COMANDI, dict) and list(cli.COMANDI)[:1] == ["todo"], f"T21 COMANDI: {cli.COMANDI}"
    funzione, aiuto = cli.COMANDI["todo"]
    assert callable(funzione) and isinstance(aiuto, str) and aiuto, "T21 la voce todo di COMANDI"
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, HOME=tmp, USERPROFILE=tmp, PYTHONIOENCODING="utf-8")
        r = subprocess.run([sys.executable, str(repo / "bin" / "arturo")], env=env, capture_output=True,
                           encoding="utf-8", timeout=60)
        assert r.returncode == 0 and aiuto in r.stdout, f"T21 l'aiuto non nasce da COMANDI: {r.stdout!r}"
        r = subprocess.run([sys.executable, str(repo / "bin" / "arturo"), "boh"], env=env, capture_output=True,
                           encoding="utf-8", timeout=60)
        assert r.returncode == 2 and '"arturo todo"' in r.stderr, f"T21 comando sconosciuto: {r.stderr!r}"
    # Una riga in piu' in COMANDI basta: aiuto, smistamento ed errore la vedono da soli.
    cli.COMANDI["prova"] = (lambda argv: 7 if argv == ["x"] else 1, "una riga di prova")
    assert cli.main(["prova", "x"]) == 7, "T21 lo smistamento non legge COMANDI"
    assert "una riga di prova" in cli.uso() and "arturo prova" in cli.uso(), "T21 l'aiuto non legge COMANDI"
    assert '"arturo prova"' in cli.sconosciuto("boh"), "T21 il messaggio di errore non legge COMANDI"


def test_t22(repo: Path) -> None:
    assert "data/todo/*.lock" in read(repo / ".gitignore").splitlines(), "T22 il .lock non è in .gitignore"
    with tempfile.TemporaryDirectory() as tmp:
        privato = _sync(repo, Path(tmp), "PRIVATE", lucchetto=True)
    assert "data/todo/eventi.jsonl" in privato.splitlines(), f"T22 i todo non viaggiano: {privato!r}"
    assert not [r for r in privato.splitlines() if r.endswith(".lock")], f"T22 /fine committa un .lock: {privato!r}"


def test_t23(repo: Path) -> None:
    ts = store(repo)
    assert ts.AZIONI_STATO["inizia"][0] == "in corso" and ts.AZIONI_STATO["riprendi"][0] == "da fare", \
        f"T23 AZIONI_STATO: {getattr(ts, 'AZIONI_STATO', None)}"
    cli = read(repo / "bin" / "arturo")
    assert "ts.AZIONI_STATO" in cli and "ts.progetti(" in cli and "conti.setdefault" not in cli, \
        "T23 la CLI tiene una sua tabella degli stati o un suo conteggio"

    def prova(c: Casa) -> None:
        c.cli("aggiungi", "Scaduto", "--progetto", "a", "--scadenza", "1/10")
        c.cli("aggiungi", "Fermo", "--progetto", "a")
        c.cli("ferma", "2", "attesa")
        c.cli("aggiungi", "Chiuso", "--progetto", "b")
        c.cli("fatto", "3")
        conti = c.json("progetti")["progetti"]
        assert conti == {"a": {"aperti": 2, "scaduti": 1, "fermi": 1, "chiusi": 0},
                         "b": {"aperti": 0, "scaduti": 0, "fermi": 0, "chiusi": 1}}, f"T23 progetti: {conti}"
        os.environ["ARTURO_OGGI"] = OGGI
        try:
            assert ts.progetti(ts.carica(c.registro)[0]) == conti, "T23 ts.progetti e la CLI non coincidono"
        finally:
            os.environ.pop("ARTURO_OGGI", None)
    con_casa(repo, prova)


def test_t24(repo: Path) -> None:
    # Il diff di /aggiorna si prova lanciandolo (test_pannello.py, U10): qui conta che mostri la CLI
    # e gli script delle skill, anche di una skill che la copia locale non ha ancora.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        from test_pannello import diff_di_aggiorna
    finally:
        sys.path.pop(0)
    visti = diff_di_aggiorna(repo)
    assert "bash" in visti, "T24 bash mancante: il diff di /aggiorna non si prova"
    for shell, file in visti.items():
        for parte in ("bin/arturo", "skills/todo/scripts/vecchio.py", "skills/nuova/scripts/nuovo.sh"):
            assert parte in file, f"T24 con {shell} il diff di /aggiorna non mostra {parte}: {sorted(file)}"
    diagnosi = read(repo / "commands" / "diagnosi.md")
    assert "arturo todo --json" in diagnosi and "avvisi" in diagnosi, "T24 /diagnosi non legge l'archivio dei todo"
    skill = read(repo / "skills" / "todo" / "SKILL.md")
    for verbo in ("ripristina ID STATO", "inizia ID", "deciso ID"):
        assert verbo in skill, f"T24 la skill todo non documenta {verbo}"


def test_t25(repo: Path) -> None:
    def prova(c: Casa) -> None:
        st = store(repo)
        vecchio = os.environ.get("ARTURO_OGGI")
        os.environ["ARTURO_OGGI"] = OGGI
        try:
            def scelta():
                todo, _ = st.carica(c.registro)
                return st.da_dove(todo)
            c.home.joinpath(".claude", "data", "todo").mkdir(parents=True)
            c.registro.touch()
            assert scelta() is None, "T25 senza todo da_dove non torna None"
            c.cli("aggiungi", "Impaginare l'indice", "--chi", "io", "--priorita", "alta")       # 1
            assert scelta() == {"id": 1, "motivo": "Priorità alta"}, f"T25 solo Claude: {scelta()}"
            c.cli("aggiungi", "Rinnovare il dominio", "--chi", "tu", "--priorita", "bassa")    # 2
            assert scelta()["id"] == 2, f"T25 la persona non viene prima di Claude: {scelta()}"
            c.cli("aggiungi", "Mandare il preventivo", "--chi", "tu", "--scadenza", "2026-10-01")  # 3
            assert scelta() == {"id": 3, "motivo": "Scaduto da 2 g"}, f"T25 lo scaduto: {scelta()}"
            c.cli("aggiungi", "Scegliere il titolo", "--chi", "decidi")                       # 4
            c.cli("aggiungi", "Montare la puntata", "--chi", "io")                            # 5
            c.cli("dopo", "5", "4")
            assert scelta() == {"id": 4, "motivo": "Sblocca #5"}, f"T25 chi sblocca: {scelta()}"
            c.cli("ferma", "4", "aspetta il cliente")
            c.cli("ferma", "3", "aspetta il comune")
            c.cli("fatto", "2")
            # 4 fermo, 3 fermo, 2 chiuso, 5 aspetta 4: resta Claude con l'1
            assert scelta()["id"] == 1, f"T25 fermi, chiusi o attese scelti: {scelta()}"
        finally:
            if vecchio is None:
                os.environ.pop("ARTURO_OGGI", None)
            else:
                os.environ["ARTURO_OGGI"] = vecchio
    con_casa(repo, prova)


def test_t26(repo: Path) -> None:
    def prova(c: Casa) -> None:
        c.cli("aggiungi", "Consegnare il capitolo", "--progetto", "libro", "--chi", "tu", "--scadenza", "1/10")  # 1
        c.cli("aggiungi", "Scrivere la home", "--progetto", "sito", "--chi", "io")                               # 2
        c.cli("aggiungi", "Pubblicare la home", "--progetto", "sito", "--chi", "io")                             # 3
        c.cli("aggiungi", "Provare la home", "--progetto", "sito", "--chi", "io")                                # 4
        c.cli("dopo", "4", "3")
        c.cli("dopo", "3", "2")
        c.cli("aggiungi", "Chiamare l'idraulico", "--progetto", "casa")                                          # 5
        c.cli("ferma", "5", "aspetta il preventivo")
        c.cli("aggiungi", "Scegliere la sigla", "--progetto", "radio", "--chi", "decidi")                        # 6
        c.cli("aggiungi", "Archiviato", "--progetto", "vecchio")                                                 # 7
        c.cli("fatto", "7")
        c.cli("stato", "--progetto", "sito", "La home è scritta a metà")
        v = c.json()
        ps = v.get("progetti")
        assert isinstance(ps, list), f"T26 la vista non porta il blocco progetti: {sorted(v)}"
        nomi = [p["nome"] for p in ps]
        assert nomi == ["libro", "radio", "casa", "sito"], f"T26 ordine o progetti chiusi: {nomi}"
        per = {p["nome"]: p for p in ps}
        assert [per[n]["parola"] for n in nomi] == ["a rischio", "chiede te", "fermo", "va"], \
            f"T26 parole: {[(n, per[n]['parola']) for n in nomi]}"
        assert per["sito"]["catena"] == [2, 3, 4], f"T26 catena: {per['sito']['catena']}"
        assert per["libro"]["catena"] == [], f"T26 un todo slegato entra nella catena: {per['libro']['catena']}"
        assert per["sito"]["riga"] == "La home è scritta a metà" and per["sito"]["calcolato"] is False, \
            f"T26 la riga scritta: {per['sito']}"
        assert per["libro"]["calcolato"] is True and "1 scaduto" in per["libro"]["riga"], \
            f"T26 la riga calcolata: {per['libro']}"
        assert per["sito"]["da_dove"] == {"id": 2, "motivo": "Sblocca #3"}, f"T26 da dove: {per['sito']['da_dove']}"
        assert per["casa"]["da_dove"] is None, f"T26 un progetto tutto fermo ha un da dove: {per['casa']['da_dove']}"
        solo = c.json("--progetto", "sito")["progetti"]
        assert [p["nome"] for p in solo] == ["sito"], f"T26 --progetto non filtra i progetti: {solo}"
        assert "uid" not in json.dumps(ps), "T26 l'uid interno esce nel blocco progetti"
    con_casa(repo, prova)


def test_t27(repo: Path) -> None:
    def prova(c: Casa) -> None:
        r = c.cli("aggiungi", "Pagare il bollo", "--progetto", "p", "--scadenza", "15/1")
        c.cli("aggiungi", "Scaduto ieri l'altro", "--progetto", "p", "--scadenza", "1/10")
        a = c.aperti()
        assert a[1]["scadenza"] == "2027-01-15", f"T27 15/1 dal 3/10 finisce nel passato: {a[1]}"
        assert a[2]["scadenza"] == "2026-10-01", f"T27 1/10 dal 3/10 non resta due giorni fa: {a[2]}"
        assert "2027-01-15" in r.stdout, f"T27 la conferma non dice la scadenza: {r.stdout!r}"
    con_casa(repo, prova)


def test_t28(repo: Path) -> None:
    """Lotto L10 (9/11/2026): `arturo todo --help` dà l'aiuto; una HOME che è un repository git non diventa un
    progetto, neanche dentro ~/.claude o in una sua cartella non git."""
    def prova(c: Casa) -> None:
        r = c.cli("--help", ok=False)
        assert r.returncode == 0 and "Comandi dei todo" in r.stdout, f"T28 --help: rc={r.returncode} {r.stderr.strip()[:80]}"
        subprocess.run(["git", "init", "-q", str(c.home)], check=True, capture_output=True)
        note = c.home / "Documents" / "note"
        note.mkdir(parents=True)
        env = dict(os.environ, HOME=str(c.home), USERPROFILE=str(c.home), ARTURO_OGGI=OGGI, PYTHONIOENCODING="utf-8")
        subprocess.run([sys.executable, str(c.repo / "bin" / "arturo"), "todo", "aggiungi", "Una cosa dalle note"],
                       cwd=str(note), env=env, capture_output=True, timeout=60, check=True)
        progetti = {t["progetto"] for t in c.aperti().values()}
        assert progetti == {"generale"}, f"T28 una HOME git diventa un progetto: {progetti}"
    con_casa(repo, prova)


def test_t29(repo: Path) -> None:
    def prova(c: Casa) -> None:
        c.cli("aggiungi", "Mandare il preventivo", "--progetto", "libro", "--chi", "tu", "--scadenza", "1/10")
        c.cli("aggiungi", "Firmare", "--progetto", "libro", "--chi", "tu", "--scadenza", "10/10")
        c.cli("aggiungi", "Rileggere la bozza lunga", "--progetto", "sito", "--chi", "io")
        testo = c.cli().stdout.replace("\r\n", "\n")  # su Windows print scrive \r\n, e $ di re.M non lo salta
        try:
            testo.encode("cp850")
        except UnicodeEncodeError as e:
            raise AssertionError(f"T29 carattere fuori da CP850 nella lista: {e.object[e.start:e.end]!r}")
        assert re.search(r"^── TOCCA A TE · 2 ─{3,}$", testo, re.M), f"T29 manca la riga titolo: {testo!r}"
        righe = [r for r in testo.splitlines() if re.match(r"\s+#[12] ", r)]
        inizi = {r.index("libro") for r in righe}
        assert len(righe) == 2 and len(inizi) == 1, f"T29 i dettagli non stanno in colonna: {righe!r}"
        scaduto = next(r for r in righe if "preventivo" in r)
        assert "! scaduto da 2 g" in scaduto, f"T29 lo scaduto non ha il segno: {scaduto!r}"
        c.cli("fatto", "2")
        progetti = c.cli("progetti").stdout
        assert "── PROGETTI" in progetti and re.search(r"libro\s+█{5}░{5}", progetti), \
            f"T29 todo progetti senza titolo o barra: {progetti!r}"
        progetti.encode("cp850")
    con_casa(repo, prova)


def test_t30(repo: Path) -> None:
    """#5845 (segnalazione n. 83): in una cartella di progetto senza git, `todo stato` e `aggiungi` vanno sul
    progetto della cartella, come lo slug dell'handoff di /fine. Una cartella della base dei progetti vale anche
    da una sua sottocartella; fuori dalla base vale una cartella che ha già i suoi handoff. Download e la base
    stessa restano "generale". `stato --togli` toglie la riga sbagliata rimasta su un progetto."""
    def prova(c: Casa) -> None:
        base = c.home / "Documents" / "ClaudeCode"
        libro = base / "Il Libro" / "capitoli"
        altrove = c.home / "Scrivania" / "mostra"
        scarico = c.home / "Downloads"
        for d in (libro, altrove, scarico, c.home / ".claude" / "data" / "handoffs" / "mostra"):
            d.mkdir(parents=True)
        env = dict(os.environ, HOME=str(c.home), USERPROFILE=str(c.home), ARTURO_OGGI=OGGI, PYTHONIOENCODING="utf-8",
                   GIT_CEILING_DIRECTORIES=str(c.home.parent))
        env.pop("ARTURO_TODO", None)
        env.pop("PROJECTS_BASE", None)

        def todo(cwd: Path, *argomenti: str) -> str:
            r = subprocess.run([sys.executable, str(c.repo / "bin" / "arturo"), "todo", *argomenti], cwd=str(cwd),
                               env=env, capture_output=True, timeout=60)
            assert r.returncode == 0, f"T30 arturo todo {' '.join(argomenti)} in {cwd.name}: {r.stderr.decode()[:200]}"
            return r.stdout.decode("utf-8").strip()

        attesi = {libro.parent: "il-libro", libro: "il-libro", altrove: "mostra", scarico: "generale",
                  base: "generale"}
        for cartella, atteso in attesi.items():
            assert todo(cartella, "progetto") == atteso, f"T30 progetto di {cartella.name}: atteso {atteso}"
        todo(libro, "stato", "Capitolo tre in revisione")
        letto = json.loads(todo(libro.parent, "stato", "--json"))
        assert letto["progetto"] == "il-libro" and letto["riga"] == "Capitolo tre in revisione", f"T30 stato: {letto}"
        todo(scarico, "stato", "Frase finita sul progetto sbagliato")
        assert "Tolta" in todo(libro, "stato", "--togli", "--progetto", "generale")
        assert json.loads(todo(scarico, "stato", "--json"))["riga"] is None, "T30 --togli non toglie la riga"
        assert "nessuna riga" in todo(scarico, "stato", "--togli"), "T30 --togli su un progetto senza riga"
        assert json.loads(todo(libro, "stato", "--json"))["riga"] == "Capitolo tre in revisione", \
            "T30 --togli su generale ha toccato il-libro"
    con_casa(repo, prova)


def test_t31(repo: Path) -> None:
    """Freno ai todo generati (8/12/2026, #7358): un todo quasi uguale a uno aperto dello stesso progetto non nasce.
    La CLI esce 4 e dice il numero di quello aperto; --forza lo scrive. Frena anche un'impronta nuova di /monitor
    (#7364). Non frenano: un altro progetto, un todo chiuso, un numero diverso nel titolo e la pagina web."""
    def prova(c: Casa) -> None:
        c.cli("aggiungi", "Correggere il gate di rilascio su Windows", "--progetto", "arturo", "--chi", "io")  # 1
        r = c.cli("aggiungi", "Correggere su Windows il gate di rilascio", "--progetto", "arturo", ok=False)
        assert r.returncode == 4 and "#1" in r.stderr, f"T31 il doppione non esce 4 col numero: {r.returncode} {r.stderr!r}"
        assert list(c.aperti()) == [1], f"T31 il doppione è scritto lo stesso: {list(c.aperti())}"
        c.cli("aggiungi", "Correggere su Windows il gate di rilascio", "--progetto", "sito")                 # 2
        c.cli("aggiungi", "Correggere su Windows il gate di rilascio", "--progetto", "arturo", "--forza")   # 3
        # Dal #7364 frena anche l'impronta nuova di /monitor: la stessa cosa da un'altra email.
        r = c.cli("aggiungi", "Correggere il gate di rilascio, Windows", "--progetto", "arturo",
                  "--chiave", "0123abcd", ok=False)
        assert r.returncode == 4 and "#1" in r.stderr, f"T31 l'impronta nuova non frena: {r.returncode} {r.stderr!r}"
        c.cli("aggiungi", "Leggere la segnalazione n. 91", "--progetto", "arturo")                         # 4
        c.cli("aggiungi", "Leggere la segnalazione n. 92", "--progetto", "arturo")                         # 5
        c.cli("aggiungi", "Web 1", "--progetto", "arturo")                                                 # 6
        c.cli("aggiungi", "Cli 1", "--progetto", "arturo")                                                 # 7
        assert sorted(c.aperti()) == list(range(1, 8)), f"T31 un todo lecito è frenato: {sorted(c.aperti())}"
        for n in ("1", "3"):
            c.cli("fatto", n)
        c.cli("aggiungi", "Correggere il gate di rilascio su Windows", "--progetto", "arturo")              # 8
        assert 8 in c.aperti(), "T31 un todo chiuso frena ancora"
    con_casa(repo, prova)
    web = read(repo / "bin" / "arturo_web.py")
    assert re.search(r"ts\.aggiungi\(campi, forza=True\)", web), "T31 la pagina web non scrive con forza"


def test_t32(repo: Path) -> None:
    """Scadenza (8/12/2026, #7358): `todo scadi` scarta i todo di Claude senza un passo da più di 30 giorni, col
    motivo "scaduto". Restano i todo della persona, i fermi e i recenti. --prova non scrive. Con una fonte esterna
    la CLI non inoltra scadi. /inizio lo lancia."""
    st = store(repo)
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp) / "eventi.jsonl"
        with mock.patch.dict(os.environ, {"ARTURO_OGGI": "2026-12-08"}):
            with mock.patch.object(st, "_adesso", lambda: "2026-09-01T10:00:00+00:00"):
                st.aggiungi({"titolo": "Riscrivere la sonda", "progetto": "a", "chi": "io"}, file)        # 1 scade
                st.aggiungi({"titolo": "Rinnovare il dominio", "progetto": "a", "chi": "tu"}, file)       # 2 persona
                st.aggiungi({"titolo": "Provare il banco", "progetto": "b", "chi": "io"}, file)           # 3 fermo
                st.registra(3, "stato", {"stato": "fermo", "motivo": "aspetta il Mac"}, file)
                st.aggiungi({"titolo": "Pulire le cartelle", "progetto": "b", "chi": "io"}, file)         # 4 scade
            with mock.patch.object(st, "_adesso", lambda: "2026-11-20T10:00:00+00:00"):
                st.aggiungi({"titolo": "Portare il pannello", "progetto": "a", "chi": "io"}, file)       # 5 recente
            prima = file.read_bytes()
            vecchi = st.scadi(file, prova=True)
            assert [(t["id"], g) for t, g in vecchi] == [(1, 98), (4, 98)], f"T32 candidati: {vecchi}"
            assert file.read_bytes() == prima, "T32 --prova ha scritto"
            st.scadi(file)
            todo = {t["id"]: t for t in st.carica(file)[0].values()}
            assert {n for n, t in todo.items() if t["stato"] == "scartato"} == {1, 4}, \
                f"T32 scartati: {[(n, t['stato']) for n, t in todo.items()]}"
            assert todo[1]["motivo"] == "scaduto: fermo da 98 giorni", f"T32 motivo: {todo[1]['motivo']!r}"
            assert st.scadi(file) == [], "T32 il secondo giro scade ancora"
    # Revisione del 12/12/2026 (#7503): un todo con la data davanti non è fermo, e "più avanti" ha una soglia più
    # lunga. Dopo la data il conto riparte da lì. La riga dice titolo e progetto di ciò che esce.
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp) / "eventi.jsonl"
        with mock.patch.dict(os.environ, {"ARTURO_OGGI": "2026-12-08", "ARTURO_TODO": str(file)}):
            for quando, campi in (
                    ("2026-09-01", {"titolo": "Mandare il banco a gennaio", "scadenza": "2027-01-10"}),       # 1 futura
                    ("2026-09-01", {"titolo": "Chiudere il giro di oggi", "scadenza": "2026-12-08"}),         # 2 oggi
                    ("2026-09-01", {"titolo": "Rinnovare la firma", "scadenza": "2026-12-01"}),               # 3 da 7 g
                    ("2026-09-01", {"titolo": "Pulire i registri", "scadenza": "2026-10-01"}),                # 4 scade
                    ("2026-10-20", {"titolo": "Disegnare la mappa", "quando": "più avanti"}),                 # 5 da 49 g
                    ("2026-08-01", {"titolo": "Tradurre il manuale", "quando": "più avanti"})):               # 6 scade
                with mock.patch.object(st, "_adesso", lambda quando=quando: f"{quando}T10:00:00+00:00"):
                    st.aggiungi({"progetto": "altro", "chi": "io", **campi}, file)
            assert [t["id"] for t, _ in st.scadi(file, prova=True)] == [4, 6], \
                f"T32 scadenza e più avanti: {[(t['id'], t['titolo']) for t, _ in st.scadi(file, prova=True)]}"
            uscita = io.StringIO()
            cli = modulo(repo, "arturo")
            with mock.patch.object(cli.ts, "comando_fonte", lambda file=None: None), redirect_stdout(uscita):
                assert cli.todo(["scadi"]) == 0, "T32 scadi"
            for pezzo in ("#4", "Pulire i registri", "Tradurre il manuale", "altro", "arturo todo riprendi ID"):
                assert pezzo in uscita.getvalue(), f"T32 la riga di scadi non dice {pezzo!r}: {uscita.getvalue()!r}"
    cli = modulo(repo, "arturo")
    esterna = [sys.executable, "-c", "raise SystemExit(9)"]
    with mock.patch.object(cli.ts, "comando_fonte", lambda file=None: esterna), redirect_stdout(io.StringIO()):
        assert cli.todo(["scadi"]) == 0, "T32 scadi inoltrato alla fonte esterna"
    assert 'arturo("todo", "scadi")' in read(repo / "bin" / "avvio.py"), "T32 l'avvio di /inizio non lancia scadi"


def test_t33(repo: Path) -> None:
    """Un filo, un todo e chi apre chiude (#7364). Un'impronta già aperta lascia la nota "di nuovo il …", una
    sola al giorno, e non crea niente. `chiudi --chiave` chiude il todo aperto con quell'impronta; un secondo
    chiudi non trova niente e non sbaglia. Un'impronta su un todo chiuso non lo tocca."""
    st = store(repo)
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp) / "eventi.jsonl"
        with mock.patch.dict(os.environ, {"ARTURO_OGGI": "2026-12-09"}):
            st.aggiungi({"titolo": "CI rossa su main", "progetto": "a", "chi": "io"}, file, chiave="0123abcd")
            for _ in range(2):
                try:
                    st.aggiungi({"titolo": "CI rossa su main, di nuovo", "progetto": "a"}, file, chiave="0123abcd")
                    raise AssertionError("T33 la chiave ripetuta crea un todo")
                except st.GiaPresente as doppio:
                    assert doppio.todo["id"] == 1, f"T33 GiaPresente su un altro todo: {doppio.todo['id']}"
            todo = {t["id"]: t for t in st.carica(file)[0].values()}
            assert list(todo) == [1], f"T33 todo creati: {list(todo)}"
            assert [n["testo"] for n in todo[1]["note"]] == ["di nuovo il 9/12/2026"], \
                f"T33 note sul todo aperto: {todo[1]['note']}"
            assert todo[1]["mosso"] == todo[1]["creato"], "T33 la nota sposta il todo"
            chiuso = st.chiudi_chiave("0123abcd", "CI di nuovo verde", file)
            assert chiuso and chiuso["stato"] == "fatto" and chiuso["motivo"] == "CI di nuovo verde", \
                f"T33 chiudi --chiave: {chiuso}"
            assert st.chiudi_chiave("0123abcd", "", file) is None, "T33 il secondo chiudi trova ancora un todo"
            with mock.patch.dict(os.environ, {"ARTURO_OGGI": "2026-12-10"}):
                try:
                    st.aggiungi({"titolo": "CI rossa su main", "progetto": "a"}, file, chiave="0123abcd")
                except st.GiaPresente:
                    pass
            assert len(st.carica(file)[0][chiuso["uid"]]["note"]) == 1, "T33 nota scritta su un todo chiuso"

    def prova(c: Casa) -> None:
        c.cli("aggiungi", "Bando scaduto", "--progetto", "a", "--chiave", "89abcdef")
        r = c.cli("chiudi", "--chiave", "89abcdef", "--motivo", "bando chiuso")
        assert "Chiuso #1" in r.stdout and not c.aperti(), f"T33 CLI chiudi: {r.stdout!r}"
        assert "Nessun todo aperto" in c.cli("chiudi", "--chiave", "89abcdef").stdout, "T33 CLI secondo chiudi"
    con_casa(repo, prova)


def test_t34(repo: Path) -> None:
    """Decisioni in blocco e tetto della settimana (#7364). `decisioni` dà i todo della persona scaduti, fermi da
    45 giorni o da decidere, scaduti prima; `decidi` li toglie dal menu per 30 giorni (tieni, scarta, rimanda).
    `settimana` sposta in "più avanti" i più fermi oltre il tetto, senza toccare "oggi" e le scadenze vicine, e
    senza muovere il todo: resta nel menu delle decisioni. Con una fonte esterna la CLI non inoltra settimana."""
    st = store(repo)
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp) / "eventi.jsonl"
        with mock.patch.dict(os.environ, {"ARTURO_OGGI": "2026-12-08"}):
            def nuovo(titolo, nato="2026-09-01T10:00:00+00:00", **campi):
                with mock.patch.object(st, "_adesso", lambda: nato):
                    st.aggiungi(dict({"titolo": titolo, "progetto": "p", "chi": "tu"}, **campi), file, forza=True)
            nuovo("Rinnovare il dominio", scadenza="2026-11-01")                         # 1 scaduto
            nuovo("Leggere il contratto")                                               # 2 fermo
            nuovo("Riscrivere la sonda", chi="io")                                      # 3 di Claude
            nuovo("Decidere il nome", nato="2026-12-01T10:00:00+00:00")               # 4 verbo
            nuovo("Mandare la fattura", nato="2026-12-01T10:00:00+00:00")             # 5 recente
            nuovo("Il logo", chi="decidi", nato="2026-12-01T10:00:00+00:00")          # 6 decidi
            nuovo("Pagare l'F24", scadenza="2026-12-10")                                # 7 scadenza vicina
            nuovo("Chiamare il notaio", quando="oggi")                                  # 8 oggi
            todo = st.carica(file)[0]
            ordine = [(t["id"], m) for m, _, t in st.decisioni(todo)]
            assert ordine == [(1, "scaduto"), (2, "fermo"), (7, "fermo"), (8, "fermo"), (4, "decisione"), (6, "decisione")], \
                f"T34 menu delle decisioni: {ordine}"
            assert [t["id"] for _, _, t in st.decisioni(todo, 2)] == [1, 2], "T34 --n non taglia"
            st.decidi(2, "tieni", "", file)
            st.decidi(4, "rimanda", "dopo le feste", file)
            st.decidi(6, "scarta", "", file)
            todo = {t["id"]: t for t in st.carica(file)[0].values()}
            assert [t["id"] for _, _, t in st.decisioni(todo)] == [1, 7, 8], "T34 decidi non toglie dal menu"
            assert todo[4]["quando"] == "più avanti" and todo[6]["stato"] == "scartato", "T34 rimanda o scarta"
            assert todo[2]["note"][-1]["testo"] == "Decisione: tieni", f"T34 nota di tieni: {todo[2]['note']}"
            prima = file.read_bytes()
            giu, totale, fissi = st.settimana(file, tetto=1, prova=True)
            assert file.read_bytes() == prima, "T34 settimana --prova ha scritto"
            assert ([t["id"] for _, t in giu], totale, fissi) == ([1, 2], 5, 2), \
                f"T34 oltre il tetto: {[t['id'] for _, t in giu]} {totale} {fissi}"
            st.settimana(file, tetto=1)
            todo = {t["id"]: t for t in st.carica(file)[0].values()}
            assert [n for n, t in todo.items() if t["quando"] == "più avanti"] == [1, 2, 4], "T34 settimana"
            assert todo[1]["mosso"] == todo[1]["creato"], "T34 il tetto muove il todo: esce dal menu"
            assert st.settimana(file, tetto=1)[0] == [], "T34 il secondo giro sposta ancora"
    cli = modulo(repo, "arturo")
    esterna = [sys.executable, "-c", "raise SystemExit(9)"]
    with mock.patch.object(cli.ts, "comando_fonte", lambda file=None: esterna), redirect_stdout(io.StringIO()):
        assert cli.todo(["settimana"]) == 0, "T34 settimana inoltrato alla fonte esterna"


def test_t35(repo: Path) -> None:
    """Tetto dei 3 todo nuovi per /fine, nel gate (#7364): rosso se più di 3 todo della tabella sono nati dopo
    l'handoff precedente della cartella; verde con 3, e verde se i 4 erano nati prima di quell'handoff."""
    st = store(repo)
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        (base / "home").mkdir()
        cartella = base / "handoffs"
        cartella.mkdir()
        file = base / "eventi.jsonl"
        for n in range(4):
            st.aggiungi({"titolo": f"Passo {n} del lavoro", "progetto": "p", "chi": "io"}, file, forza=True)
        tabella = "\n".join(f"| #{n} | Passo {n - 1} | Riprendere dal file | Claude |" for n in range(1, 5))
        testo = f"# Handoff\n\n## Task Pendenti\n\n| ID | Task | Descrizione | Chi |\n|---|---|---|---|\n{tabella}\n"
        precedente = cartella / "HANDOFF_2026-12-08_10-00.md"
        precedente.write_text("# prima\n", encoding="utf-8")
        questo = cartella / "HANDOFF_2026-12-08_20-00.md"
        env = dict(os.environ, HOME=str(base / "home"), USERPROFILE=str(base / "home"), ARTURO_TODO=str(file),
                   PYTHONIOENCODING="utf-8")

        def gate(righe: int, precedente_dopo: bool) -> subprocess.CompletedProcess:
            questo.write_text(testo if righe == 4 else "\n".join(testo.splitlines()[:-(4 - righe)]) + "\n",
                              encoding="utf-8")
            adesso = time.time()
            os.utime(precedente, (adesso, adesso + 5 if precedente_dopo else adesso - 3600))
            os.utime(questo, (adesso, adesso + 10))
            return subprocess.run([BASH, str(repo / "bin" / "handoff-gate.sh"), str(questo)], env=env,
                                  capture_output=True, text=True, encoding="utf-8", timeout=60)
        r = gate(4, False)
        assert r.returncode == 1 and "4 todo nuovi" in r.stdout, f"T35 4 todo nuovi passano: {r.stdout!r}"
        r = gate(3, False)
        assert r.returncode == 0, f"T35 3 todo nuovi sono rossi: {r.stdout!r}"
        r = gate(4, True)
        assert r.returncode == 0, f"T35 todo nati prima dell'handoff precedente contano: {r.stdout!r}"


def test_t36(repo: Path) -> None:
    """L'orologio avanti di cinque minuti (M11, #7523): prima "Chiuso #1" usciva e il todo restava in corso."""
    st = store(repo)
    avanti = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=5)).isoformat(timespec="microseconds")
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp) / "eventi.jsonl"
        st.aggiungi({"titolo": "Mandare le bozze", "progetto": "libro", "chi": "io"}, file)
        with mock.patch.object(st, "_adesso", lambda: avanti):
            st.registra(1, "stato", {"stato": "in corso"}, file)
            st.scrivi_stato("libro", "Scritta con l'orologio avanti", file)
        st.registra(1, "stato", {"stato": "fatto"}, file)
        letto = st.per_id(st.carica(file)[0], 1)["stato"]
        assert letto == "fatto", f"T36 il passo scritto dopo non vale: {letto}"
        st.scrivi_stato("libro", "Scritta dopo", file)
        assert st.stati(file)["libro"]["riga"] == "Scritta dopo", f"T36 riga di stato: {st.stati(file)}"
        st.togli_stato("libro", file)
        assert "libro" not in st.stati(file), "T36 la riga tolta si rilegge"
        # Un passo che resta coperto da uno più avanti non si conferma.
        with mock.patch.object(st, "evento_su", lambda t, tipo, dati: st._evento(tipo, t["uid"], dati)):
            try:
                st.registra(1, "stato", {"stato": "da fare"}, file)
            except st.ErroreTodo as e:
                assert "non è cambiato" in str(e), f"T36 il motivo: {e}"
            else:
                raise AssertionError("T36 un passo coperto viene confermato")


def test_t37(repo: Path) -> None:
    """--stdin: un testo che arriva da fuori non passa dalla riga di comando (revisione di sicurezza del 23/12/2026, E4)."""
    difficile = 'Rispondere a "Preventivo" $(id) `id` l\'ultimo'

    def prova(c: Casa) -> None:
        c.cli("aggiungi", "--progetto", "libro", "--chi", "io", "--stdin", ingresso=difficile + "\n")
        assert c.aperti()[1]["titolo"] == difficile, f"T37 il titolo da stdin cambia: {c.aperti()}"
        c.cli("aggiungi", "--progetto", "libro", "--stdin", ingresso="-20% sul preventivo")
        assert c.aperti()[2]["titolo"] == "-20% sul preventivo", f"T37 un titolo col trattino: {c.aperti()}"
        r = c.cli("fatto", "1", "--stdin", ingresso="Un altro titolo", ok=False)
        assert r.returncode == 2 and 1 in c.aperti(), f"T37 un titolo atteso diverso non ferma: {r.returncode} {r.stderr}"
        for verbo in ("nota", "ferma"):
            c.cli(verbo, "1", "--stdin", ingresso="aspetta $(id)")
        detto = c.cli("mostra", "1").stdout
        assert detto.count("aspetta $(id)") >= 2, f"T37 nota e motivo da stdin: {detto}"
        c.cli("fatto", "1", "--stdin", ingresso=difficile + "\n")
        assert 1 not in c.aperti(), "T37 fatto col titolo atteso da stdin non chiude"
        c.cli("scarta", "2", "--stdin", ingresso="non serve")
        for argv, testo in ((("aggiungi", "--stdin"), ""), (("oggi", "--stdin"), "x")):
            assert c.cli(*argv, ingresso=testo, ok=False).returncode == 2, f"T37 {argv} con {testo!r} passa"

    con_casa(repo, prova)
    inizio = read(repo / "commands" / "inizio.md")
    assert "--stdin <<'TITOLO'" in inizio and '--titolo-atteso="titolo"' not in inizio, \
        "T37 /inizio fa scrivere un titolo dell'archivio fra virgolette doppie"


TESTS = {
    "T01": test_t01, "T02": test_t02, "T03": test_t03, "T04": test_t04, "T05": test_t05,
    "T06": test_t06, "T07": test_t07, "T08": test_t08, "T09": test_t09, "T10": test_t10,
    "T11": test_t11, "T12": test_t12, "T13": test_t13, "T14": test_t14, "T15": test_t15,
    "T16": test_t16, "T17": test_t17, "T18": test_t18, "T19": test_t19,
    "T21": test_t21, "T22": test_t22, "T23": test_t23, "T24": test_t24, "T25": test_t25,
    "T26": test_t26, "T27": test_t27, "T28": test_t28, "T29": test_t29, "T30": test_t30,
    "T31": test_t31, "T32": test_t32, "T33": test_t33, "T34": test_t34, "T35": test_t35,
    "T36": test_t36, "T37": test_t37,
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--baseline-ref")
    args = parser.parse_args()
    repo = args.repo.resolve()
    if args.baseline_ref:
        failed = []
        for name, test in TESTS.items():
            try:
                test(repo)
            except (AssertionError, OSError, ValueError, IndexError, KeyError, ImportError, AttributeError,
                    json.JSONDecodeError, subprocess.SubprocessError):
                failed.append(name)
        assert failed == list(TESTS), f"baseline non discriminante: falliscono solo {failed} su {list(TESTS)}"
        print(f"BASELINE_DISCRIMINANTE={','.join(failed)}")
        return 0
    for test in TESTS.values():
        test(repo)
    print(f"PASS {','.join(TESTS)} controlli={len(TESTS)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
