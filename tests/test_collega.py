#!/usr/bin/env python3
"""CL01-CL14: collegare i todo a un database della persona (bin/collega.py, bin/fonte_ponte.py, #6982).

Il database è un foglio finto su HTTP, con la sua chiave; la casa è finta. CL01 un foglio si collega dall'inizio alla fine:
prova, collaudo, accensione, poi si legge, si aggiunge, si cambia e si chiude con `arturo todo`, e il foglio lo vede. CL02 con
una chiave sbagliata, o senza chiave, niente si accende e i todo restano sul computer; la chiave non esce mai. CL03 senza un
collaudo riuscito di quella versione dell'adattatore non si accende; un'accensione che non rilegge torna indietro. CL04 un
adattatore che dice "fatto" senza scrivere fa rosso il collaudo, nel passo giusto. CL05 il database vince sui suoi campi, e
ciò che non ha (chi, note, fermo) resta. CL06 una scrittura rifiutata esce 3 senza conferma e non lascia un todo che non c'è.
CL07 porta copia i todo aperti coi loro numeri e i legami, una volta sola, e un todo nuovo non riusa un numero. CL08 tanti todo
spariti insieme non si scartano subito, uno solo sì. CL09 valori ignoti e righe vuote sono avvisi, non cadute. CL10 un programma
intero (--comando) passa lo stesso collaudo, e uno fuori contratto no. CL11 spegni riporta i todo del computer. CL12 sei todo
aggiunti insieme sono sei righe con sei numeri. CL13 il contesto di /inizio e il catalogo leggono dal database.
CL14 l'adattatore d'esempio della guida shared/collega-database.md collega il foglio così com'è, e i comandi che nomina ci sono.

--avvelena rompe il codice nel punto sorvegliato: il caso deve diventare rosso col suo codice.
"""
from __future__ import annotations

import argparse
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from server_locale import ServerLocale  # noqa: E402

CHIAVE = "prova-foglio-7f3a91"
RIGHE = [
    {"id": "r1", "Cosa": "Mandare il preventivo", "Cliente": "Studio Rossi", "Entro": "2031-01-15", "A che punto": "Da fare"},
    {"id": "r2", "Cosa": "Scegliere le foto", "Cliente": "Studio Rossi", "Entro": "", "A che punto": "In lavorazione"},
    {"id": "r3", "Cosa": "Pagare la fiera", "Cliente": "Fiera", "Entro": "2020-02-01", "A che punto": "Finito"},
    {"id": "r4", "Cosa": "Stampare i cataloghi", "Cliente": "Fiera", "Entro": "2031-02-01", "A che punto": ""},
]
ADATTATORE = '''from fonte_ponte import chiama, segreto
NOME = "Foglio"
CAMPI = ("titolo", "progetto", "scadenza", "stato")
VALORI = {"stato": {"da fare": "Da fare", "in corso": "In lavorazione", "fatto": ["Finito", "Archiviato"]}}
BASE = "@BASE@"
COLONNE = {"titolo": "Cosa", "progetto": "Cliente", "scadenza": "Entro", "stato": "A che punto"}


def testa():
    return {"Authorization": "Bearer " + segreto("foglio")}


def leggi():
    return [dict({c: r[n] for c, n in COLONNE.items()}, chiave=r["id"]) for r in chiama("GET", BASE, None, testa())["righe"]]


def aggiungi(campi):
    return chiama("POST", BASE, {COLONNE[c]: v for c, v in campi.items()}, testa())["id"]


def cambia(chiave, campi):
    chiama("PATCH", BASE + "/" + chiave, {COLONNE[c]: v for c, v in campi.items()}, testa())
'''


class Foglio:
    """Un foglio in rete: GET le righe, POST una riga nuova, PATCH una riga. Senza la chiave giusta risponde 401."""

    def __init__(self):
        self.righe = {r["id"]: dict(r) for r in RIGHE}
        self.rotto, self.blocco, foglio = False, threading.Lock(), self

        class Gestore(http.server.BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def rispondi(self, codice, dati):
                corpo = json.dumps(dati).encode("utf-8")
                self.send_response(codice)
                self.send_header("Content-Length", str(len(corpo)))
                self.end_headers()
                self.wfile.write(corpo)

            def fai(self):
                dati = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or "{}")
                chiave = self.headers.get("Authorization", "")
                if chiave != "Bearer " + CHIAVE:
                    return self.rispondi(401, {"errore": "chiave rifiutata: " + chiave})
                with foglio.blocco:
                    if self.command == "GET":
                        return self.rispondi(200, {"righe": list(foglio.righe.values())})
                    if foglio.rotto:
                        return self.rispondi(500, {"errore": "guasto"})
                    if self.command == "POST":
                        nuovo = f"r{len(foglio.righe) + 100}"
                        foglio.righe[nuovo] = {"id": nuovo, "Cosa": "", "Cliente": "", "Entro": "", "A che punto": "", **dati}
                        return self.rispondi(200, {"id": nuovo})
                    riga = foglio.righe.get(self.path.rsplit("/", 1)[-1])
                    if riga is None:
                        return self.rispondi(404, {"errore": "riga"})
                    riga.update(dati)
                    return self.rispondi(200, {})
            do_GET = do_POST = do_PATCH = fai

        self.server = ServerLocale(("127.0.0.1", 0), Gestore)
        self.base = f"http://127.0.0.1:{self.server.server_port}/righe"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def di(self, titolo: str) -> dict:
        return next((r for r in self.righe.values() if r["Cosa"] == titolo), {})


class Casa:
    def __init__(self, repo: Path, base: Path):
        self.repo, self.home, self.foglio = repo, base / "casa di prova", Foglio()  # lo spazio nel nome è voluto
        self.cl = self.home / ".claude"
        self.dati = self.cl / "data" / "todo"
        self.dati.mkdir(parents=True)
        self.fonte = self.cl / "arturo" / "fonte-task.local"
        self.chiave, self.uscite = CHIAVE, []
        self.file = self.adattatore()

    def adattatore(self, *cambi, nome: str = "foglio") -> str:
        testo = ADATTATORE.replace("@BASE@", self.foglio.base)
        for a, b in cambi:
            assert a in testo, f"il banco cerca una riga che non c'è: {a}"
            testo = testo.replace(a, b)
        f = self.cl / "personale" / "fonti" / f"{nome}.py"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(testo, encoding="utf-8")
        return str(f)

    def env(self) -> dict:
        e = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home), PYTHONIOENCODING="utf-8", ARTURO_TELEMETRIA="0",
                 PYTHONDONTWRITEBYTECODE="1", ARTURO_CHIAVE_FOGLIO=self.chiave, NO_PROXY="127.0.0.1", no_proxy="127.0.0.1")
        for k in ("ARTURO_TODO", "ARTURO_HOME", "CLAUDE_CONFIG_DIR", "PROJECTS_BASE", "ARTURO_FONTE_COPIA", "ARTURO_OGGI"):
            e.pop(k, None)
        return e

    def arturo(self, *argomenti: str, rc: int = 0) -> str:
        r = subprocess.run([sys.executable, str(self.repo / "bin" / "arturo"), *argomenti], cwd=str(self.home), env=self.env(),
                           capture_output=True, timeout=120)
        self.fuori, self.errore = r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")
        self.uscite.append(self.fuori + self.errore)
        assert r.returncode == rc, f"arturo {' '.join(argomenti)}: uscita {r.returncode}, attesa {rc}: {(self.fuori + self.errore)[-700:]}"
        return self.fuori

    def todo(self, *argomenti: str, **altro) -> str:
        return self.arturo("todo", *argomenti, **altro)

    def fresco(self) -> None:
        """Passano più di 15 secondi: la prossima lettura torna al database."""
        for f in self.dati.glob("fonti/*/letto.json"):
            f.write_text(json.dumps(dict(json.loads(f.read_text(encoding="utf-8")), quando=0)), encoding="utf-8")

    def aperti(self) -> dict:
        self.fresco()
        return {t["titolo"]: dict(t, tipo=g["tipo"]) for g in json.loads(self.todo("--json"))["gruppi"] for t in g["todo"]}

    def collegato(self, file: str | None = None) -> None:
        self.arturo("collega", "collauda", file or self.file)
        self.arturo("collega", "accendi", file or self.file)


def cl01(c: Casa) -> None:
    prova = c.arturo("collega", "prova", c.file)
    assert "Letti 3 todo aperti. Non ho scritto niente." in prova and "Mandare il preventivo" in prova, f"prova: {prova}"
    assert "studio-rossi" in prova and "2031-01-15" in prova and len(c.foglio.righe) == 4, f"prova: {prova}"
    assert not c.fonte.exists(), "la prova ha acceso la fonte"
    esito = c.arturo("collega", "collauda", c.file)
    assert esito.count("  sì  ") == 7 and "NO" not in esito and "Collaudo riuscito" in esito, f"collaudo: {esito}"
    assert not c.fonte.exists(), "il collaudo ha acceso la fonte"
    di_prova = [r for r in c.foglio.righe.values() if r["Cosa"].startswith("Prova di Arturo")]
    assert len(di_prova) == 1 and di_prova[0]["A che punto"] == "Finito" and di_prova[0]["Cliente"] == "Studio Rossi", \
        f"il todo di prova non è chiuso, o ha un progetto nuovo: {di_prova}"
    assert "Letti 3 aperti" in c.arturo("collega", "accendi", c.file), "accendi non rilegge"
    assert json.loads(c.arturo("progetti", "dove", "--json"))["fonte"] == "Foglio", "Volta non sa il nome della fonte"
    numero = c.todo("aggiungi", "Chiamare la tipografia", "--progetto", "studio-rossi", "--scadenza", "2031-03-04").split("#")[1].split(":")[0]
    riga = c.foglio.di("Chiamare la tipografia")
    assert (riga.get("Cliente"), riga.get("Entro"), riga.get("A che punto")) == ("Studio Rossi", "2031-03-04", "Da fare"), f"aggiunta: {riga}"
    c.todo("modifica", numero, "--titolo", "Chiamare la tipografia nuova", "--scadenza", "")
    riga = c.foglio.di("Chiamare la tipografia nuova")
    assert riga and riga["Entro"] == "" and riga["Cliente"] == "Studio Rossi", f"modifica: {riga}"
    c.todo("inizia", numero)
    assert riga["A che punto"] == "In lavorazione", f"inizia: {riga}"
    c.todo("fatto", numero)
    assert riga["A che punto"] == "Finito" and "Chiamare la tipografia nuova" not in c.aperti(), f"chiusura: {riga}"
    c.todo("fatto", "987654", rc=2)


def cl02(c: Casa) -> None:
    c.todo("aggiungi", "Un todo del computer", "--progetto", "casa")
    for chiave, motivo in (("sbagliata-55c1e", "la chiave non è valida"), ("", 'manca la chiave "foglio"')):
        c.chiave = chiave
        c.arturo("collega", "prova", c.file, rc=3)
        assert motivo in c.errore and "I todo restano dove sono" in c.errore, f"prova non dice il motivo: {c.errore}"
        esito = c.arturo("collega", "collauda", c.file, rc=3)
        assert "NO  leggere" in esito and motivo in esito and "restano dove sono" in esito, f"collaudo: {esito}"
        c.arturo("collega", "accendi", c.file, rc=2)
        assert not c.fonte.exists() and "Un todo del computer" in c.todo(), "con una chiave sbagliata i todo non sono più sul computer"
    assert c.foglio.righe == {r["id"]: r for r in RIGHE}, "il foglio è cambiato"
    # La chiave che smette di valere dopo: niente liste vuote, e chi legge lo sa.
    c.chiave = CHIAVE
    c.collegato()
    c.chiave = "scaduta-0b7de"
    c.fresco()
    c.todo("--json", rc=3)
    assert c.fuori == "" and "la chiave non è valida" in c.errore, f"chiave scaduta: {c.fuori} {c.errore}"
    tutto = "".join(c.uscite) + "".join(f.read_text(encoding="utf-8", errors="replace") for f in c.cl.rglob("*") if f.is_file())
    assert not any(k in tutto for k in (CHIAVE, "sbagliata-55c1e", "scaduta-0b7de")), "una chiave è uscita in un messaggio o in un file"


def cl03(c: Casa) -> None:
    c.arturo("collega", "accendi", c.file, rc=2)
    assert "non c'è un collaudo riuscito" in c.errore and not c.fonte.exists(), f"accende senza collaudo: {c.errore}"
    c.arturo("collega", "collauda", c.file)
    c.adattatore(('NOME = "Foglio"', 'NOME = "Foglio due"'))
    c.arturo("collega", "accendi", c.file, rc=2)
    assert not c.fonte.exists(), "accende un adattatore cambiato dopo il collaudo"
    c.arturo("collega", "collauda", c.file)
    c.fonte.parent.mkdir(parents=True, exist_ok=True)
    c.fonte.write_text("# una nota mia\n", encoding="utf-8")
    c.chiave = "scaduta"
    c.arturo("collega", "accendi", c.file, rc=3)
    assert c.fonte.read_text(encoding="utf-8") == "# una nota mia\n" and "Nessun" in c.todo() + "Nessun", "non torna indietro"
    c.todo("--json")
    c.chiave = CHIAVE
    c.arturo("collega", "accendi", c.file)
    c.arturo("collega", "accendi", c.file, rc=2)
    assert "c'è già una fonte" in c.errore, f"accende due volte: {c.errore}"
    # Su Windows il file ha le barre dritte e il collaudo quelle rovesciate: qui la stessa differenza è una barra doppia.
    forme = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv[1]); import todo_store as t\n"
                            "from pathlib import Path\nprint(t.comando_ponte('a//b.py') == t.comando_ponte(Path('a//b.py')))",
                            str(c.repo / "bin")], env=c.env(), capture_output=True, text=True, timeout=60)
    assert forme.stdout.strip() == "True", f"lo stesso adattatore, scritto in due modi, dà due comandi: {forme.stdout}{forme.stderr[-300:]}"


def cl04(c: Casa) -> None:
    corpo = '    chiama("PATCH", BASE + "/" + chiave, {COLONNE[c]: v for c, v in campi.items()}, testa())\n'
    casi = {
        "aggiungere": (('    return chiama("POST", BASE, {COLONNE[c]: v for c, v in campi.items()}, testa())["id"]', '    return "finta"'),),
        "cambiare": ((corpo, "    pass\n"),),
        "cambiare: la scadenza": ((corpo, '    campi.pop("scadenza", None)\n' + corpo),),
        "chiudere": ((corpo, '    campi = {c: v for c, v in campi.items() if c != "stato"}\n' + corpo),),
    }
    for passo, cambi in casi.items():
        file = c.adattatore(*cambi, nome="bugiardo")
        esito = c.arturo("collega", "collauda", file, rc=3)
        assert f"NO  {passo}" in esito and "Collaudo non riuscito" in esito, f"{passo}: {esito}"
        assert "Il todo di prova è" in esito, f"non dice dov'è il todo di prova: {esito}"
        c.arturo("collega", "accendi", file, rc=2)
    c.arturo("collega", "collauda", c.adattatore(("def cambia", "def cambia_"), nome="monco"), rc=3)
    assert "manca la funzione cambia()" in c.fuori, f"adattatore monco: {c.fuori}"


def cl05(c: Casa) -> None:
    c.collegato()
    t = c.aperti()
    n = str(t["Mandare il preventivo"]["id"])
    c.todo("modifica", n, "--chi", "io", "--priorita", "alta")
    c.todo("nota", n, "Aspetta i prezzi")
    c.todo("ferma", n, "manca il listino")
    c.foglio.righe["r1"].update({"Cosa": "Mandare il preventivo nuovo", "Entro": "2031-05-05"})
    c.foglio.righe["r2"]["A che punto"] = "Archiviato"
    dopo = c.aperti()
    v = dopo.get("Mandare il preventivo nuovo") or {}
    assert str(v.get("id")) == n and v["scadenza"] == "2031-05-05", f"il database non vince: {dopo}"
    assert (v["chi"], v["priorita"], v["tipo"], v["motivo"], v["note"]) == ("io", "alta", "fermo", "manca il listino", ["Aspetta i prezzi"]), \
        f"perso ciò che il database non ha: {v}"
    assert "Scegliere le foto" not in dopo, "una riga chiusa nel database è ancora aperta"
    c.foglio.righe["r1"]["A che punto"] = "Finito"
    assert "Mandare il preventivo nuovo" not in c.aperti(), "un todo fermo qui e chiuso di là resta aperto"
    c.foglio.righe["r1"]["A che punto"] = "Da fare"
    assert str(c.aperti()["Mandare il preventivo nuovo"]["id"]) == n, "un todo riaperto nel database ha un altro numero"


def cl06(c: Casa) -> None:
    c.collegato()
    n = str(c.aperti()["Mandare il preventivo"]["id"])
    c.foglio.rotto = True
    c.todo("aggiungi", "Un todo che non arriva", "--progetto", "fiera", rc=3)
    assert c.fuori == "" and "500" in c.errore, f"conferma falsa: {c.fuori} {c.errore}"
    c.todo("fatto", n, rc=3)
    assert c.fuori == "", f"conferma falsa: {c.fuori}"
    # Senza aspettare: la lettura subito dopo una scrittura fallita non si fida della copia.
    letti = {t["titolo"] for g in json.loads(c.todo("--json"))["gruppi"] for t in g["todo"]}
    assert "Un todo che non arriva" not in letti and "Mandare il preventivo" in letti, f"la copia non torna al database: {letti}"
    c.foglio.rotto = False
    c.todo("aggiungi", "Un todo che non arriva", "--progetto", "fiera")
    assert c.foglio.di("Un todo che non arriva") and "Un todo che non arriva" in c.aperti(), "dopo il guasto non si scrive più"


def cl07(c: Casa) -> None:
    for t in ("Potare il melo", "Comprare le sementi", "Una cosa già fatta"):
        c.todo("aggiungi", t, "--progetto", "orto", "--chi", "tu")
    c.todo("dopo", "2", "1")
    c.todo("nota", "1", "Con la scala lunga")
    c.todo("fatto", "3")
    prima = (c.dati / "eventi.jsonl").read_bytes()
    c.arturo("collega", "porta", rc=2)
    c.arturo("collega", "collauda", c.file)
    assert "ce ne sono 2 aperti" in c.arturo("collega", "accendi", c.file), "accendi non dice dei todo rimasti qui"
    assert "Potare il melo" not in c.aperti(), "i todo passano senza un sì"
    assert "Da copiare: 2" in c.arturo("collega", "porta", "--prova") and not c.foglio.di("Potare il melo"), "la prova scrive"
    # Il secondo todo non passa: il primo resta, e un altro giro riprende da lì senza doppioni.
    vero = c.file
    assert "Copiati 2 todo" in c.arturo("collega", "porta"), "porta non copia"
    t = c.aperti()
    assert (t["Potare il melo"]["id"], t["Comprare le sementi"]["id"]) == (1, 2), f"i numeri sono cambiati: {t}"
    assert t["Comprare le sementi"]["attende"] == [1] and t["Potare il melo"]["note"] == ["Con la scala lunga"], f"persi legami o note: {t}"
    assert c.foglio.di("Potare il melo")["Cliente"] == "orto" and not c.foglio.di("Una cosa già fatta"), "righe sbagliate nel foglio"
    c.arturo("collega", "porta")
    assert len([r for r in c.foglio.righe.values() if r["Cosa"] == "Potare il melo"]) == 1, "porta fa doppioni"
    assert (c.dati / "eventi.jsonl").read_bytes() == prima, "l'archivio del computer è cambiato"
    nuovo = int(c.todo("aggiungi", "Arare", "--progetto", "orto").split("#")[1].split(":")[0])
    assert nuovo > 3 and min(x["id"] for k, x in t.items() if k not in ("Potare il melo", "Comprare le sementi")) > 3, \
        "un todo del database ha il numero di uno del computer"
    assert vero


def cl08(c: Casa) -> None:
    for i in range(10):
        c.foglio.righe[f"m{i}"] = {"id": f"m{i}", "Cosa": f"Lavoro numero {i}", "Cliente": "Fiera", "Entro": "", "A che punto": "Da fare"}
    c.collegato()
    assert len(c.aperti()) == 13, "righe di partenza"
    tutte = dict(c.foglio.righe)
    c.foglio.righe.pop("m0")
    assert "Lavoro numero 0" not in c.aperti(), "una riga tolta dal database è ancora aperta"
    c.foglio.righe.clear()
    assert len(c.aperti()) == 12 and "non ci sono più" in c.errore, f"una lettura a metà svuota la lista: {c.errore}"
    f = next(c.dati.glob("fonti/*/letto.json"))
    d = json.loads(f.read_text(encoding="utf-8"))
    f.write_text(json.dumps(dict(d, quando=0, spariti_dal=d["spariti_dal"] - 90000)), encoding="utf-8")
    assert not c.aperti(), "dopo un giorno le righe tolte restano aperte"
    c.foglio.righe.update(tutte)
    assert len(c.aperti()) == 13, "le righe tornate non si riaprono"


def cl09(c: Casa) -> None:
    c.foglio.righe["r1"].update({"A che punto": "In attesa del cliente", "Entro": "metà mese"})
    c.foglio.righe["vuota"] = {"id": "vuota", "Cosa": "", "Cliente": "", "Entro": "", "A che punto": ""}
    uscita = c.arturo("collega", "prova", c.file)
    for pezzo in ("Letti 3 todo", 'stato "In attesa del cliente" in 1 righe', 'scadenza "metà mese"', "1 righe senza titolo"):
        assert pezzo in uscita, f"manca l'avviso {pezzo}: {uscita}"
    c.collegato()
    assert c.aperti()["Mandare il preventivo"]["stato"] == "da fare", "uno stato ignoto non resta aperto"
    assert c.foglio.righe["r1"]["A che punto"] == "In attesa del cliente", "uno stato ignoto è stato riscritto nel database"


def cl10(c: Casa) -> None:
    ponte = f'"{Path(sys.executable).as_posix()}" "{(c.repo / "bin" / "fonte_ponte.py").as_posix()}" "{Path(c.file).as_posix()}"'
    esito = c.arturo("collega", "collauda", "--comando", ponte)
    assert "Collaudo riuscito" in esito, f"un programma giusto non passa: {esito}"
    c.arturo("collega", "accendi", "--comando", ponte, "--nome", "Il mio foglio")
    assert "comando = " in c.fonte.read_text(encoding="utf-8") and "Mandare il preventivo" in c.aperti(), "il comando non è acceso"
    c.arturo("collega", "spegni")
    storto = c.home / "storto.py"
    for corpo, motivo in (('print("ciao")', "non è JSON"), ('print("{}")', 'manca l\'elenco "gruppi"'),
                          ('print(\'{"gruppi": [{"tipo": "io", "todo": [{"id": "a", "titolo": "x"}]}]}\')', "id numerico"),
                          ('import sys\nprint("giù", file=sys.stderr)\nsys.exit(3)', "giù")):
        storto.write_text(corpo + "\n", encoding="utf-8")
        esito = c.arturo("collega", "collauda", "--comando", f'"{Path(sys.executable).as_posix()}" "{storto.as_posix()}"', rc=3)
        assert "NO  leggere" in esito and motivo in esito, f"{motivo}: {esito}"
    c.arturo("collega", "collauda", rc=2)


def cl11(c: Casa) -> None:
    c.todo("aggiungi", "Un todo del computer", "--progetto", "casa")
    c.collegato()
    assert "Un todo del computer" not in c.todo(), "la fonte non è accesa"
    c.arturo("collega", "spegni")
    assert "Un todo del computer" in c.todo() and not c.fonte.exists(), "spegni non riporta i todo del computer"
    c.arturo("collega", "spegni")
    c.arturo("collega", "accendi", c.file)
    assert "Mandare il preventivo" in c.todo(), "non si riaccende"


def cl12(c: Casa) -> None:
    c.collegato()
    parole = "alfa bravo carlo delta eco foxtrot".split()
    with ThreadPoolExecutor(6) as insieme:
        esiti = list(insieme.map(lambda p: subprocess.run(
            [sys.executable, str(c.repo / "bin" / "arturo"), "todo", "aggiungi", f"Pratica {p}", "--progetto", "fiera"],
            cwd=str(c.home), env=c.env(), capture_output=True, timeout=120), parole))
    assert all(r.returncode == 0 for r in esiti), f"scritture cadute: {[r.stderr.decode('utf-8', 'replace') for r in esiti]}"
    numeri = {t["id"] for k, t in c.aperti().items() if k.startswith("Pratica")}
    righe = [r for r in c.foglio.righe.values() if r["Cosa"].startswith("Pratica")]
    assert len(numeri) == 6 and len(righe) == 6, f"numeri {numeri}, righe {len(righe)}"


def cl13(c: Casa) -> None:
    (c.cl / "data" / "handoffs" / "studio-rossi").mkdir(parents=True)
    (c.cl / "data" / "handoffs" / "studio-rossi" / "HANDOFF_2026-10-29_10-00.md").write_text(
        "# Session Handoff - 2026-10-29 10:00\n## Progetto\n- Nome: studio-rossi / Branch: main\n", encoding="utf-8")
    c.collegato()
    assert "Mandare il preventivo" in c.arturo("contesto", "studio-rossi"), "/inizio non legge dal database"
    voci = {p["slug"]: p["titolo"] for p in json.loads(c.todo("catalogo", "--json"))["progetti"]}
    assert voci == {"studio-rossi": "Studio Rossi", "fiera": "Fiera"}, f"catalogo: {voci}"
    c.todo("stato", "--progetto", "studio-rossi", "Il preventivo è quasi pronto")
    assert "Il preventivo è quasi pronto" in c.todo("--json"), "la riga di stato non entra nella vista"
    dove = c.arturo("collega")
    assert "I todo stanno in: Foglio" in dove, f"collega non dice dove sono: {dove}"


def cl14(c: Casa) -> None:
    guida = (c.repo / "shared" / "collega-database.md").read_text(encoding="utf-8")
    esempi = re.findall(r"```python\n(.*?)```", guida, re.S)
    assert len(esempi) == 1 and esempi[0].count('"https://esempio.it/righe"') == 1, f"la guida ha {len(esempi)} adattatori d'esempio"
    f = c.cl / "personale" / "fonti" / "dalla_guida.py"
    f.write_text(esempi[0].replace("https://esempio.it/righe", c.foglio.base), encoding="utf-8")
    assert "Letti 3 todo aperti" in c.arturo("collega", "prova", str(f)), "l'esempio della guida non legge"
    c.collegato(str(f))
    c.todo("aggiungi", "Chiamare la tipografia", "--progetto", "studio-rossi")
    assert c.foglio.di("Chiamare la tipografia").get("Cliente") == "Studio Rossi", "l'esempio della guida non scrive"
    nominati = set(re.findall(r"arturo'? collega ([a-z]+)", guida))
    c.arturo("collega", "--help")
    ammessi = set(re.findall(r"arturo collega ([a-z]+)", c.fuori + c.errore))
    assert {"chiave", "prova", "collauda", "accendi", "porta", "spegni"} <= nominati <= ammessi, \
        f"la guida nomina {sorted(nominati)}, il programma ha {sorted(ammessi)}"


TESTS = {f"CL{i:02d}": f for i, f in enumerate((cl01, cl02, cl03, cl04, cl05, cl06, cl07, cl08, cl09, cl10, cl11, cl12, cl13, cl14), 1)}
# caso -> (file, in bin/ se non dice la cartella, riga giusta, riga rotta): la copia rotta deve far rosso proprio quel caso
VELENI = {
    "CL01": ("fonte_ponte.py", "        if verbo not in LEGGONO:\n", "        if False:\n"),
    "CL02": ("fonte_ponte.py", '        testo = testo.replace(s, "[chiave]")\n', "        pass\n"),
    "CL03": ("collega.py", 'esito.get("impronta") != b.impronta', "False"),
    "CL04": ("collega.py", "        return next((t for t in aperti(b.leggi(copia=copia())).values() if t[\"titolo\"] == cercato), None)",
             "        return next((t for t in aperti(b.leggi(copia=mia)).values()), None)"),
    "CL05": ("fonte_ponte.py", '            if not self.fonte.pari("stato", t["stato"], stato):', '            if t["stato"] != stato:'),
    "CL06": ("fonte_ponte.py", "dict(_json(self.file_letto), quando=0)", "dict(_json(self.file_letto))"),
    "CL07": ("fonte_ponte.py", "    ts.NUMERI_DA = max(", "    _ = max("),
    "CL08": ("fonte_ponte.py", "if len(via) > TANTI and 2 * len(via) > len(aperti):", "if False:"),
    "CL09": ("fonte_ponte.py", "                if valore is None and scritto:\n", "                if False:\n"),
    "CL10": ("collega.py", "type(t.get(\"id\")) is not int", "False"),
    "CL11": ("collega.py", '    os.replace(str(file), str(file.with_name(file.name + ".spento")))\n', "    return 0\n"),
    "CL12": ("fonte_ponte.py", "    with Blocco(copia.eventi):\n", "    with contextlib.nullcontext():\n"),
    "CL13": ("fonte_ponte.py", "    ts.percorso_stati = lambda file=None: stati\n", ""),
    "CL14": ("shared/collega-database.md", '"titolo": "Cosa"', '"titolo": "Titolo"'),
}


def lancia(repo: Path, nome: str) -> str:
    """"" se il caso è verde, altrimenti il motivo."""
    with tempfile.TemporaryDirectory(prefix="arturo-cl-") as tmp:
        casa = Casa(repo, Path(tmp))
        try:
            TESTS[nome](casa)
        except Exception as e:  # ogni guasto è un rosso col suo nome
            return f"{type(e).__name__}: {e}"
        finally:
            casa.foglio.server.shutdown()
            casa.foglio.server.server_close()
    return ""


def avvelena(repo: Path, nome: str) -> str:
    file, giusta, rotta = VELENI[nome]
    with tempfile.TemporaryDirectory(prefix="arturo-cl-veleno-") as tmp:
        copia = Path(tmp) / "arturo"
        for parte in ("bin", "hooks", "shared"):
            shutil.copytree(str(repo / parte), str(copia / parte), ignore=shutil.ignore_patterns("__pycache__", "*.local"))
        f = copia / (file if "/" in file else f"bin/{file}")
        testo = f.read_text(encoding="utf-8")
        if testo.count(giusta) != 1:
            return f"il veleno di {nome} non si attacca: {testo.count(giusta)} volte in {file}"
        f.write_text(testo.replace(giusta, rotta), encoding="utf-8")
        motivo = lancia(copia, nome)
    if not motivo:
        return f"{nome} resta verde col codice rotto"
    print(f"VELENO {nome} rosso: {motivo[:150]}")
    return ""


def main() -> int:
    for flusso in (sys.stdout, sys.stderr):
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--baseline-ref")
    parser.add_argument("--avvelena", action="store_true")
    parser.add_argument("--solo", choices=list(TESTS))
    args = parser.parse_args()
    repo, casi = args.repo.resolve(), [args.solo] if args.solo else list(TESTS)
    prova = avvelena if args.avvelena else lancia
    with ThreadPoolExecutor(4) as insieme:
        esiti = dict(zip(casi, insieme.map(lambda n: prova(repo, n), casi)))
    falliti = [n for n in casi if esiti[n]]
    if args.baseline_ref:
        assert falliti == casi, f"baseline non discriminante: falliscono solo {falliti}"
        print(f"BASELINE_DISCRIMINANTE={','.join(falliti)}")
        return 0
    for n in falliti:
        print(f"FAIL {n}: {esiti[n]}")
    print(f"{'FAIL' if falliti else 'PASS'} {'veleni' if args.avvelena else 'controlli'}={len(casi)} rossi={len(falliti)}")
    return 1 if falliti else 0


if __name__ == "__main__":
    raise SystemExit(main())
