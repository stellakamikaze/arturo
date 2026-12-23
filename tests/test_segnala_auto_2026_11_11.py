#!/usr/bin/env python3
"""SA01-SA11: le segnalazioni partono da sole (11/11/2026).

Decisione di chi mantiene Arturo: la segnalazione parte senza la domanda "La mando?", per tutti, con un
interruttore e un avviso al primo avvio. `arturo segnala manda` prepara e invia in un passo sul canale arturo.
Il server finto risponde come server/logica.js.

SA01 manda parte senza domanda: il server la riceve con l'origine, la riga finale dice numero e ritiro, lo
     stato ricorda l'invio.
SA02 l'interruttore: arturo segnalazioni manuali e ARTURO_SEGNALAZIONI=manuali riportano la domanda (uscita 4,
     anteprima, niente al server); automatiche riaccende.
SA03 il tetto: dopo dieci automatiche in 24 ore torna la domanda; le voci più vecchie di 24 ore non contano.
SA04 la stessa segnalazione non parte due volte in 24 ore, nemmeno se il primo invio si rompe a metà.
SA05 un segreto non parte, e la riga dice perché.
SA06 l'avviso esce una volta sola; prima dell'avviso niente parte da solo; in modo manuale l'avviso non si consuma.
SA07 torna la domanda anche con: telemetria spenta, arturo segnala basta, un altro canale scelto, un nome di
     documento da controllare, un messaggio d'errore intero (--errore, #7523), una password tolta dalla pulizia e il modo log della telemetria
     (23/12/2026). manda rifiuta --tieni.
SA08 con la rete giù la segnalazione va in coda, e la riga lo dice.
SA10 una segnalazione in coda segue le scelte di adesso (#7523): l'automatica resta ferma a telemetria spenta o in
     modo manuale, e quella approvata parte senza il contatto tolto e senza l'id dimenticato.
SA11 il numero casuale dell'invio (#7544, T07): ogni tentativo della stessa segnalazione porta lo stesso, anche quando
     la risposta si perde; una in attesa da prima lo riceve e lo tiene sul disco. Non esce nel nome dei file, nella
     copia o a schermo, e due segnalazioni dello stesso secondo non si sovrascrivono.
SA09 i testi: l'avvio ha la riga dei due modi, /segnala usa manda, privacy, README e NOVITA dicono
     l'interruttore, /proponi resta col sì.

Sulla base ogni controllo deve fallire con un AssertionError che comincia con il suo codice. --avvelena: ogni
copia rotta fa rosso il caso suo.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_sportello_2026_11_04 import Lab  # noqa: E402
from test_contatto_2026_11_10 import Server, NUMERO, salva_contatto  # noqa: E402

TITOLO = "La sessione si ferma"


def lab_con_avviso(repo: Path, server=None, **env) -> Lab:
    """Un laboratorio dove la persona ha già letto l'avviso: il caso comune dopo la prima sessione."""
    lab = Lab(repo, server, **env)
    lab.env.pop("ARTURO_SEGNALAZIONI", None)
    (lab.claude / "session-env").mkdir(parents=True, exist_ok=True)
    (lab.claude / "session-env" / "segnalazioni-annuncio").write_text("2026-11-11", encoding="utf-8")
    return lab


def manda(lab: Lab, testo: str = "Non parte.", *extra: str, **env):
    return lab.arturo("segnala", "manda", "--tipo", "problema", "--titolo", TITOLO,
                      "--file", str(lab.bozza(testo)), *extra, **env)


def stato(lab: Lab) -> dict:
    f = lab.claude / "session-env" / "segnala.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def scrivi_stato(lab: Lab, **campi) -> None:
    f = lab.claude / "session-env" / "segnala.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"versione": 2, "domanda": None, "inviata": None, "canale": None, "pausa": None,
                             "modo": None, "auto": [], **campi}), encoding="utf-8")


def test_sa01(repo: Path) -> None:
    server = Server()
    lab = lab_con_avviso(repo, server)
    r = manda(lab, "Non parte.", "--origine", "avvio")
    assert r.returncode == 0, f"SA01 manda non parte: {r.returncode} {r.stderr[-300:]!r}"
    arrivate = server.segnalazioni()
    assert len(arrivate) == 1 and arrivate[0].get("origine") == "avvio" and "Non parte." in arrivate[0].get("testo", ""), \
        f"SA01 al server non arriva la segnalazione con l'origine: {arrivate}"
    assert r.stdout.startswith(f"Segnalato n. {NUMERO}: ") and f"arturo segnala ritira {NUMERO}" in r.stdout, \
        f"SA01 la riga finale non dice numero e ritiro: {r.stdout!r}"
    assert "La mando?" in r.stdout and "segnalazioni manuali" in r.stdout, "SA01 la riga finale non dice come tornare alla domanda"
    assert "PRONTA:" not in r.stdout, "SA01 manda stampa l'anteprima intera anche quando parte da sola"
    auto = stato(lab).get("auto") or []
    assert len(auto) == 1 and auto[0].get("numero") == NUMERO, f"SA01 lo stato non ricorda l'invio: {auto}"
    assert list((lab.claude / "data" / "segnalazioni").glob("*.md")), "SA01 manca la copia locale"


def test_sa02(repo: Path) -> None:
    server = Server()
    lab = lab_con_avviso(repo, server)
    r = lab.arturo("segnalazioni", "manuali")
    assert r.returncode == 0 and "La mando?" in r.stdout, f"SA02 arturo segnalazioni manuali non c'è: {r.stderr[-200:]!r}"
    assert '"modo": "manuali"' in (lab.claude / "session-env" / "segnala.json").read_text(encoding="utf-8"), \
        "SA02 lo stato non porta la forma che l'avvio cerca col grep"
    r = manda(lab)
    assert r.returncode == 4 and not server.segnalazioni(), f"SA02 in modo manuale manda parte lo stesso: {r.returncode}"
    assert "PRONTA: " in r.stdout and "DOMANDA: " in r.stdout and "segnala invia --canale arturo --file" in r.stdout, \
        f"SA02 in modo manuale mancano anteprima e domanda: {r.stdout[-300:]!r}"
    r = lab.arturo("segnalazioni", "automatiche")
    assert r.returncode == 0 and "ritirarla" in r.stdout, f"SA02 automatiche non riaccende: {r.stdout!r}"
    assert manda(lab).returncode == 0 and len(server.segnalazioni()) == 1, "SA02 dopo automatiche manda non parte"
    r = manda(lab, "Un altro fatto.", ARTURO_SEGNALAZIONI="Manuali")
    assert r.returncode == 4 and len(server.segnalazioni()) == 1, "SA02 la variabile ARTURO_SEGNALAZIONI non riporta la domanda"
    assert lab.arturo("segnalazioni", "boh").returncode == 2, "SA02 un modo sconosciuto non è un errore"


def test_sa03(repo: Path) -> None:
    server = Server()
    lab = lab_con_avviso(repo, server)
    adesso = dt.datetime.now()
    recenti = [{"quando": (adesso - dt.timedelta(hours=1, minutes=i)).isoformat(timespec="seconds"),
                "impronta": f"x{i}", "numero": i + 1} for i in range(10)]
    scrivi_stato(lab, auto=recenti)
    r = manda(lab)
    assert r.returncode == 4 and not server.segnalazioni(), f"SA03 oltre il tetto manda parte lo stesso: {r.returncode}"
    assert "DOMANDA: " in r.stdout and "tetto" in r.stdout, f"SA03 la domanda non dice il tetto: {r.stdout[-300:]!r}"
    vecchie = [dict(v, quando=(adesso - dt.timedelta(hours=25)).isoformat(timespec="seconds")) for v in recenti]
    scrivi_stato(lab, auto=vecchie)
    r = manda(lab)
    assert r.returncode == 0 and len(server.segnalazioni()) == 1, f"SA03 le voci di ieri contano ancora: {r.returncode}"
    assert len(stato(lab).get("auto") or []) == 1, "SA03 le voci di ieri restano nello stato"


def test_sa04(repo: Path) -> None:
    server = Server()
    lab = lab_con_avviso(repo, server)
    assert manda(lab).returncode == 0, "SA04 la prima non parte"
    r = manda(lab)
    assert r.returncode == 0 and len(server.segnalazioni()) == 1, f"SA04 la stessa segnalazione parte due volte: {len(server.segnalazioni())}"
    assert r.stdout.startswith("Già segnalata") and f"n. {NUMERO}" in r.stdout, f"SA04 la riga non dice che è già partita: {r.stdout!r}"
    assert manda(lab, "Un fatto diverso.").returncode == 0 and len(server.segnalazioni()) == 2, "SA04 un fatto diverso non parte"
    # Un manda che si rompe dopo l'invio (la cartella delle copie non si scrive) non fa partire il secondo.
    server = Server()
    lab = lab_con_avviso(repo, server)
    copie = lab.claude / "data" / "segnalazioni"
    copie.parent.mkdir(parents=True, exist_ok=True)
    copie.write_text("", encoding="utf-8")
    assert manda(lab).returncode != 0 and len(server.segnalazioni()) == 1, "SA04 la prova non si rompe dopo l'invio"
    copie.unlink()
    r = manda(lab)
    assert len(server.segnalazioni()) == 1 and r.stdout.startswith("Già segnalata"), \
        f"SA04 dopo un invio rotto la stessa segnalazione riparte: {len(server.segnalazioni())} {r.stdout!r}"


def test_sa05(repo: Path) -> None:
    server = Server()
    lab = lab_con_avviso(repo, server)
    finto = "ghp_" + "a1B2c3D4e5" * 4
    r = manda(lab, f"Il token è {finto}.")
    assert r.returncode == 3 and not server.segnalazioni(), f"SA05 un segreto parte da solo: {r.returncode}"
    assert "segreto" in r.stderr and "Non è partita" in r.stderr and finto not in r.stdout + r.stderr, \
        f"SA05 la riga non dice perché, o stampa il segreto: {r.stderr!r}"


def test_sa06(repo: Path) -> None:
    server = Server()
    lab = Lab(repo, server)
    segno = lab.claude / "session-env" / "segnalazioni-annuncio"
    r = manda(lab)
    assert r.returncode == 4 and not server.segnalazioni(), f"SA06 prima dell'avviso manda parte da solo: {r.returncode}"
    assert "SEGNALAZIONI: " in r.stdout and "segnalazioni manuali" in r.stdout, "SA06 la domanda non porta l'avviso"
    assert segno.exists(), "SA06 dopo l'avviso detto con la domanda il segno manca"
    assert manda(lab, "Un altro fatto.").returncode == 0, "SA06 dopo l'avviso manda non parte"
    altro = Lab(repo, None)
    altro.arturo("segnalazioni", "manuali")
    r = altro.arturo("segnala", "avviso")
    assert r.returncode == 0 and not r.stdout.strip() and not (altro.claude / "session-env" / "segnalazioni-annuncio").exists(), \
        "SA06 in modo manuale l'avviso esce o si consuma"
    altro.arturo("segnalazioni", "automatiche")
    prima = altro.arturo("segnala", "avviso").stdout
    assert prima.startswith("SEGNALAZIONI: ") and "senza chiedere" in prima and "segnalazioni manuali" in prima, \
        f"SA06 l'avviso non dice cosa cambia e come spegnerlo: {prima!r}"
    assert not altro.arturo("segnala", "avviso").stdout.strip(), "SA06 l'avviso esce due volte"


def test_sa07(repo: Path) -> None:
    server = Server()
    for nome, prepara_lab in (
            ("telemetria spenta", lambda l: l.env.update(ARTURO_TELEMETRIA="0")),
            ("modo log", lambda l: l.env.update(ARTURO_TELEMETRIA="log")),
            ("basta", lambda l: l.arturo("segnala", "basta")),
            ("canale gh", lambda l: l.arturo("segnala", "canale", "gh"))):
        lab = lab_con_avviso(repo, server)
        prepara_lab(lab)
        r = manda(lab)
        assert r.returncode == 4 and "DOMANDA: " in r.stdout and not server.segnalazioni(), \
            f"SA07 con {nome} manda parte da solo: {r.returncode} {r.stdout[-200:]!r}"
    lab = lab_con_avviso(repo, server)
    r = manda(lab, "Si rompe aprendo contratto rossi.zip dal menu.")
    assert r.returncode == 4 and "Da controllare" in r.stdout and not server.segnalazioni(), \
        f"SA07 un nome di documento da controllare parte da solo: {r.returncode}"
    r = manda(lab, "Non parte.", "--errore", str(lab.bozza("KeyError: la mostra di Iris", "errore.txt")))
    assert r.returncode == 4 and "messaggio d'errore" in r.stdout and "KeyError" in r.stdout and not server.segnalazioni(), \
        f"SA07 un messaggio d'errore intero parte da solo: {r.returncode}"
    segreta = "Segr" + "eta" + "123"
    r = manda(lab, f"Non parte: la password è {segreta} e non entra.")
    assert r.returncode == 4 and "ha tolto una password" in r.stdout and segreta not in r.stdout and not server.segnalazioni(), \
        f"SA07 una segnalazione da cui la pulizia ha tolto una password parte da sola: {r.returncode} {r.stdout[-200:]!r}"
    r = manda(lab, "Non parte.", "--tieni", "web")
    assert r.returncode == 2 and "Errore: manda non accetta --tieni" in r.stderr and not server.segnalazioni(), \
        f"SA07 manda accetta --tieni o non dice perché lo rifiuta: {r.returncode} {r.stderr[:160]!r}"


def test_sa08(repo: Path) -> None:
    lab = lab_con_avviso(repo, None)
    r = manda(lab)
    assert r.returncode == 0 and r.stdout.startswith("Segnalato, in coda"), f"SA08 con la rete giù la riga non dice la coda: {r.stdout!r} {r.stderr[-200:]!r}"
    assert list((lab.claude / "data" / "segnalazioni").glob("*.attesa.json")), "SA08 la segnalazione non resta in attesa"
    auto = stato(lab).get("auto") or []
    assert len(auto) == 1 and auto[0].get("numero") is None, f"SA08 l'invio in coda non conta per il tetto: {auto}"


def test_sa10(repo: Path) -> None:
    def in_coda(lab: Lab) -> list:
        return [json.loads(f.read_text(encoding="utf-8"))
                for f in sorted((lab.claude / "data" / "segnalazioni").glob("*.attesa.json"))]

    def con_rete(lab: Lab, server: Server) -> None:
        lab.env["ARTURO_TELEMETRIA_URL"] = server.url

    for nome, comando, riaccende in (("la telemetria spenta", ("telemetria", "spegni"), ("telemetria", "accendi")),
                                     ("le segnalazioni a mano", ("segnalazioni", "manuali"), ("segnalazioni", "automatiche"))):
        server, lab = Server(), lab_con_avviso(repo, None)
        salva_contatto(lab)
        r = manda(lab)
        assert r.returncode == 0 and len(in_coda(lab)) == 1, f"SA10 la segnalazione non va in coda: {r.stdout!r} {r.stderr[-200:]!r}"
        lab.arturo(*comando)
        lab.arturo("contatto", "togli")
        con_rete(lab, server)
        lab.arturo("telemetria", "segnalazioni")
        coda = in_coda(lab)
        assert not server.segnalazioni() and len(coda) == 1, f"SA10 con {nome} l'automatica in coda parte: {server.segnalazioni()}"
        assert "contatto" not in coda[0], f"SA10 il contatto tolto resta nella coda: {coda[0]}"
        r = lab.arturo("segnala", "stato")
        assert "ferma su questo computer" in r.stdout, f"SA10 lo stato non dice che è ferma: {r.stdout!r}"
        lab.arturo(*riaccende)
        lab.arturo("telemetria", "segnalazioni")
        arrivate = server.segnalazioni()
        assert len(arrivate) == 1 and not in_coda(lab), f"SA10 col modo automatico di nuovo acceso non parte: {arrivate}"
        assert "contatto" not in arrivate[0] and "automatica" not in arrivate[0], \
            f"SA10 al server arriva il contatto tolto o il segno della coda: {arrivate[0]}"

    # Approvata dalla persona: parte anche a mano, coi dati di adesso.
    server, lab = Server(), lab_con_avviso(repo, None)
    salva_contatto(lab)
    _r, _dati, percorso = lab.prepara("Non parte.", "--pacchetto", "collega")
    lab.arturo("segnala", "invia", "--canale", "arturo", "--file", str(percorso))
    coda = in_coda(lab)
    assert len(coda) == 1 and coda[0].get("installazione") and coda[0].get("contatto"), f"SA10 la coda non ha id e contatto: {coda}"
    tel = lab.claude / "session-env" / "telemetria.json"
    tel.write_text(json.dumps(dict(json.loads(tel.read_text(encoding="utf-8")), id="nuovo-id-dopo-dimentica")), encoding="utf-8")
    # `contatto togli` pulisce già la coda (CT01): qui il file cambia senza passare di lì, e decide l'invio.
    (lab.claude / "data" / "contatto.json").unlink()
    lab.arturo("segnalazioni", "manuali")
    con_rete(lab, server)
    lab.arturo("telemetria", "segnalazioni")
    arrivate = server.segnalazioni()
    assert len(arrivate) == 1, f"SA10 una segnalazione approvata non parte in modo manuale: {arrivate}"
    assert "contatto" not in arrivate[0] and "installazione" not in arrivate[0], \
        f"SA10 parte col contatto tolto o con l'id dimenticato: {arrivate[0]}"


# Due segnalazioni con l'orologio fermo: stesso secondo, stesso tipo.
STESSO_SECONDO = """
import datetime, sys, types
sys.path.insert(0, sys.argv[1])
import segnala
class Fermo(datetime.datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 12, 14, 9, 30, 0, tzinfo=tz)
segnala.dt = types.SimpleNamespace(**{**vars(datetime), "datetime": Fermo})
for pronta in sys.argv[2:]:
    assert segnala.invia({"--canale": "arturo", "--file": pronta}) == 0
"""


def test_sa11(repo: Path) -> None:
    def cartella(lab: Lab) -> Path:
        return lab.claude / "data" / "segnalazioni"

    def in_coda(lab: Lab) -> list:
        return sorted(cartella(lab).glob("*.attesa.json"))

    # La risposta si perde due volte: tre tentativi, un numero solo.
    server = Server()
    server.guasti = 2
    lab = lab_con_avviso(repo, server)
    r = manda(lab)
    coda = in_coda(lab)
    assert r.returncode == 0 and len(coda) == 1, f"SA11 col server guasto non va in coda: {r.stdout!r} {r.stderr[-200:]!r}"
    invio = json.loads(coda[0].read_text(encoding="utf-8")).get("invio")
    assert isinstance(invio, str) and re.fullmatch(r"[0-9a-f]{32}", invio), f"SA11 la coda non tiene il numero dell'invio: {invio!r}"
    nome = coda[0].name.replace(".attesa.json", "")
    pezzo = re.fullmatch(r"\d{4}-\d\d-\d\d_\d{6}_([0-9a-f]{8})_problema", nome)
    assert pezzo and pezzo.group(1) not in invio, f"SA11 il nome del file non ha un pezzo casuale suo: {nome}"
    copia = cartella(lab) / f"{nome}.md"
    assert copia.exists(), "SA11 il file in attesa e la copia non hanno lo stesso nome"
    assert invio not in copia.read_text(encoding="utf-8") + r.stdout + r.stderr, "SA11 il numero dell'invio esce nella copia o a schermo"
    if os.name != "nt":
        assert stat.S_IMODE(coda[0].stat().st_mode) == 0o600, "SA11 il file col numero dell'invio è leggibile da altri"
        assert stat.S_IMODE(copia.stat().st_mode) == 0o600, "SA11 la copia della segnalazione è leggibile da altri"
    lab.arturo("telemetria", "segnalazioni")
    assert len(in_coda(lab)) == 1, "SA11 dopo un altro guasto la coda non la tiene"
    lab.arturo("telemetria", "segnalazioni")
    assert not in_coda(lab) and [x.get("invio") for x in server.segnalazioni()] == [invio] * 3, \
        f"SA11 i tentativi non portano lo stesso numero: {[x.get('invio') for x in server.segnalazioni()]}"
    assert f"n. {NUMERO}" in copia.read_text(encoding="utf-8"), "SA11 la copia non prende il numero della segnalazione"
    assert manda(lab, "Un fatto diverso.").returncode == 0 and server.segnalazioni()[-1].get("invio") not in (None, "", invio), \
        "SA11 una segnalazione diversa parte con lo stesso numero, o senza"

    # Una in attesa da prima di questa versione, o col numero rotto.
    for vecchio in ({}, {"invio": "non-un-numero"}):
        server = Server()
        server.guasti = 1
        lab = lab_con_avviso(repo, server)
        cartella(lab).mkdir(parents=True)
        f = cartella(lab) / "2026-12-01_093000_problema.attesa.json"
        f.write_text(json.dumps({"tipo": "problema", "titolo": TITOLO, "testo": "x", **vecchio}), encoding="utf-8")
        lab.arturo("telemetria", "segnalazioni")
        scritto = json.loads(f.read_text(encoding="utf-8")).get("invio")
        assert isinstance(scritto, str) and re.fullmatch(r"[0-9a-f]{32}", scritto), f"SA11 una in attesa da prima non riceve il numero: {scritto!r}"
        lab.arturo("telemetria", "segnalazioni")
        assert [x.get("invio") for x in server.segnalazioni()] == [scritto] * 2, \
            f"SA11 una in attesa da prima cambia numero fra i tentativi: {server.segnalazioni()}"

    lab = lab_con_avviso(repo, None)
    pronte = []
    for i in (1, 2):
        _r, _dati, percorso = lab.prepara(f"Fatto numero {i}.")
        pronte.append(lab.dir / f"pronta-{i}.json")
        shutil.copyfile(percorso, pronte[-1])
    r = subprocess.run([sys.executable, "-B", "-c", STESSO_SECONDO, str(repo / "bin"), *map(str, pronte)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=lab.env, timeout=60)
    assert r.returncode == 0, f"SA11 le due segnalazioni dello stesso secondo non partono: {r.stderr[-300:]!r}"
    assert len(in_coda(lab)) == 2 and len(list(cartella(lab).glob("*.md"))) == 2, \
        f"SA11 due segnalazioni dello stesso secondo si sovrascrivono: {sorted(x.name for x in cartella(lab).iterdir())}"


def test_sa09(repo: Path) -> None:
    leggi = lambda nome: (repo / nome).read_text(encoding="utf-8")  # noqa: E731
    avvio = leggi("hooks/session-start.sh")
    assert '"modo": "manuali"' in avvio and "ARTURO_SEGNALAZIONI" in avvio and "segnala avviso" in avvio, \
        "SA09 l'avvio non distingue i due modi o non lancia l'avviso"
    assert "SEGNALA:" not in avvio, "SA09 l'avvio stampa ancora la riga SEGNALA (dal 9/12/2026 sta in /segnala)"
    comando = leggi("commands/segnala.md")
    assert "segnala manda --tipo" in comando and "Uscita 4" in comando and "segnalazioni manuali" in comando, \
        "SA09 /segnala non usa manda o non dice l'interruttore"
    assert "parte solo dopo il tuo sì" not in comando, "SA09 /segnala promette ancora il sì per ogni segnalazione"
    assert "manda --tipo" not in leggi("commands/proponi.md") and "mai `manda`" in leggi("commands/proponi.md"), \
        "SA09 /proponi non tiene il sì"
    assert "`manda`" in leggi("shared/fine-completo.md"), "SA09 la FASE 10 di /fine propone ancora invece di mandare"
    for nome in ("docs/privacy.md", "README.md", "NOVITA.md", "commands/setup.md"):
        assert "arturo segnalazioni manuali" in leggi(nome), f"SA09 {nome} non dice come tornare alla domanda"
    assert "Solo dopo il tuo sì | 12 mesi" not in leggi("docs/privacy.md"), "SA09 la privacy promette ancora il sì per ogni segnalazione"
    assert '"segnalazioni": (segnalazioni' in leggi("bin/arturo"), "SA09 arturo non ha il comando segnalazioni"


# Il veleno (caso, file, testo giusto, testo rotto): la copia rotta deve far rosso il suo caso.
VELENI = [
    ("SA02", "bin/segnala.py", '    if stato.get("modo") == "manuali":\n        return "manuali", "hai scelto', '    if False:\n        return "manuali", "hai scelto'),
    ("SA02", "bin/segnala.py", 'if os.environ.get(VARIABILE_MODO, "").strip().lower() == "manuali":', "if False:"),
    ("SA03", "bin/segnala.py", "        elif len(recenti) >= AUTO_AL_GIORNO:", "        elif False:"),
    ("SA03", "bin/segnala.py", "(adesso - _quando(v[\"quando\"])) < dt.timedelta(hours=AUTO_ORE)]", "True]"),
    ("SA04", "bin/segnala.py", '        gia.update(next((v for v in auto if v["impronta"] == impronta), {}))', "        pass"),
    ("SA04", "bin/segnala.py", "        cambia_stato(prenota)\n", "        prenota(leggi_stato())\n"),
    ("SA05", "bin/segnala.py", "    if esito != 0:\n        if esito == 3:", "    if esito not in (0, 3):\n        if esito == 3:"),
    ("SA06", "bin/segnala.py", "        elif not file_annuncio().exists():", "        elif False:"),
    ("SA06", "bin/segnala.py", '    if file_annuncio().exists() or modo_segnalazioni()[0] == "manuali":', "    if file_annuncio().exists():"),
    ("SA07", "bin/segnala.py", "    spenta = telemetria.perche_spenta()\n    if spenta:\n        return \"manuali\"", "    spenta = telemetria.perche_spenta()\n    if False:\n        return \"manuali\""),
    ("SA07", "bin/segnala.py", '    if stato.get("pausa") == "sempre":\n        return "manuali"', '    if False:\n        return "manuali"'),
    ("SA07", "bin/segnala.py", '        if stato.get("canale") not in (None, "arturo"):', "        if False:"),
    ("SA07", "bin/segnala.py", '        elif "\\nDa controllare: " in "\\n" + anteprima.getvalue():', "        elif False:"),
    ("SA07", "bin/segnala.py", '        elif FISSE["credenziali"][1] in tolto:', "        elif False:"),
    ("SA07", "bin/segnala.py", "    if telemetria.modo_log():", "    if False:"),
    ("SA07", "bin/segnala.py", '        elif (dati.get("pacchetto") or {}).get("errore"):', "        elif False:"),
    ("SA07", "bin/segnala.py", '            if any(x == "--tieni" or x.startswith("--tieni=") for x in resto):', "            if False:"),
    ("SA08", "bin/segnala.py", "                                                  for v in _auto_recenti(s, adesso)]))",
     "                                                  for v in []]))"),
    ("SA10", "bin/telemetria.py", "        if dati.get(AUTOMATICA) is True and ferme:", "        if False:"),
    ("SA10", "bin/telemetria.py", '    if "contatto" in nuovi:\n', "    if False:\n"),
    ("SA10", "bin/telemetria.py", 'nuovi["installazione"] != stato.get("id"):', "False:"),
    ("SA10", "bin/telemetria.py", "{k: v for k, v in dati.items() if k != AUTOMATICA})", "dati)"),
    ("SA11", "bin/segnala.py", '"invio": telemetria.nuovo_invio()}', '"invio": ""}'),
    ("SA11", "bin/segnala.py", "_{secrets.token_hex(4)}_{tipo}", "_00000000_{tipo}"),
    ("SA11", "bin/telemetria.py", '    if not (isinstance(nuovi.get("invio"), str) and CODICE.match(nuovi["invio"])):', "    if False:"),
    ("SA11", "bin/telemetria.py", '    if not (isinstance(nuovi.get("invio"), str) and CODICE.match(nuovi["invio"])):', "    if True:"),
    ("SA11", "bin/telemetria.py", "            ts.scrivi_json_atomico(f, dati)\n        if dati.get(AUTOMATICA)", "        if dati.get(AUTOMATICA)"),
]


def avvelena(repo: Path) -> int:
    esiti = []
    for caso, rel, giusto, rotto in VELENI:
        with tempfile.TemporaryDirectory() as tmp:
            copia = Path(tmp) / "repo"
            shutil.copytree(repo, copia, ignore=shutil.ignore_patterns(".git", "__pycache__", "node_modules"))
            testo = (copia / rel).read_text(encoding="utf-8")
            assert testo.count(giusto) == 1, f"veleno {caso}: il testo da rompere non c'è più in {rel}: {giusto[:50]!r}"
            (copia / rel).write_text(testo.replace(giusto, rotto), encoding="utf-8")
            try:
                TESTS[caso](copia)
            except AssertionError as e:
                if str(e).startswith(caso):
                    print(f"VELENO {caso} ROSSO: {str(e)[:120]}")
                    esiti.append(caso)
                    continue
                print(f"VELENO {caso} NON ATTACCA ({rel}): {e}")
                return 1
            print(f"VELENO {caso} NON ATTACCA ({rel}): il caso resta verde con {rotto[:50]!r}")
            return 1
    print(f"VELENI_ROSSI={','.join(esiti)} veleni={len(VELENI)}")
    return 0 if len(esiti) == len(VELENI) else 1


TESTS = {"SA01": test_sa01, "SA02": test_sa02, "SA03": test_sa03, "SA04": test_sa04, "SA05": test_sa05,
         "SA06": test_sa06, "SA07": test_sa07, "SA08": test_sa08, "SA09": test_sa09, "SA10": test_sa10, "SA11": test_sa11}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--baseline-ref")
    parser.add_argument("--avvelena", action="store_true")
    parser.add_argument("casi", nargs="*")
    args = parser.parse_args()
    repo = args.repo.resolve()
    if args.avvelena:
        return avvelena(repo)
    scelti = {k: v for k, v in TESTS.items() if not args.casi or k in args.casi}
    if args.baseline_ref:
        rossi, altro = [], []
        for nome, test in scelti.items():
            try:
                test(repo)
            except AssertionError as e:
                (rossi if str(e).startswith(nome) else altro).append(f"{nome}: {e}")
            except Exception as e:  # noqa: BLE001
                altro.append(f"{nome}: {type(e).__name__} {e}")
        assert not altro and len(rossi) == len(scelti), \
            "baseline non discriminante: ogni controllo deve fallire col suo codice.\n" + "\n".join(altro + rossi)
        print(f"BASELINE_DISCRIMINANTE={','.join(r.split(':')[0] for r in rossi)}")
        return 0
    for test in scelti.values():
        test(repo)
    print(f"PASS {','.join(scelti)} controlli={len(scelti)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
