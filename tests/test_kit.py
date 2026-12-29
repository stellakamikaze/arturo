#!/usr/bin/env python3
"""KT01-KT35: `arturo kit`, gruppi di skill che si installano insieme (26/12/2026, #7883).

Le origini sono due repository git finti in una cartella temporanea: niente rete, niente Cestino vero, niente `claude`.

KT01 installa: i file scelti al commit fissato, gli agenti col nome della skill, licenza accanto, la skill d'ingresso;
     fuori i file esclusi, le altre skill dell'origine e settings.json. Restano gli a capo e il permesso di esecuzione.
KT02 ripeti: niente si scarica e niente cambia. Con un file sparito, installa lo rimette.
KT03 aggiorna: cambiano i file cambiati, arrivano i nuovi, va via quello tolto dall'autore. Prima del comando non cambia
     niente, anche se kit.json è già avanti.
KT04 togli: va via tutto ciò che ha messo Arturo, in una cartella sola nel Cestino; le skill della persona restano.
KT05 una skill e un agente con lo stesso nome messi prima dalla persona restano, dall'installazione al togliere.
KT06 un file cambiato dalla persona resta quando si aggiorna e quando si toglie, e il comando lo nomina. Gli a capo di
     Windows non contano come cambio.
KT07 rete assente a metà, dopo la prima skill: niente è cambiato, né installando né aggiornando, e l'esito è 1.
KT08 commit che l'origine non ha, e commit senza la skill: niente installato, col nome della skill nel messaggio.
KT09 un collegamento simbolico o un sottomodulo nell'origine ferma tutto; uno fuori dalla parte scelta no. Una skill della
     persona che è un collegamento non si tocca, e il file a cui porta resta.
KT10 una copia che fallisce a metà rimette tutto com'era, installando e aggiornando.
KT11 computer spento a metà di un aggiornamento: il giro dopo riconosce i suoi file e finisce.
KT12 il Cestino non risponde: i file tornano al loro posto e il kit resta installato.
KT13 stato illeggibile, o con un percorso fuori da skills/ e agents/: non si tocca niente.
KT14 una skill tolta a mano dalla persona non torna con aggiorna, torna con installa.
KT15 la grafica si accende solo se è spenta, e togli spegne solo ciò che ha acceso il kit; una firma sbagliata esce.
KT16 il comando è in `arturo`: elenco, mostra coi dati che escono, nome sconosciuto 1, uso sbagliato 2.
KT17 l'avviso dell'avvio tace senza kit e a kit pari, e parla quando kit.json va avanti.
KT18 un'altra sessione al lavoro: esce 1 senza toccare niente. E ogni kit.json vero ha https, commit intero, licenza,
     autore, cosa esce, e una skill d'ingresso col suo nome.
     I flussi citano solo comandi che Impeccable ha: `audit` e `document` sono guide da leggere, non comandi.
KT19 il pacchetto del plugin porta i kit e il comando li trova lì; l'avvio chiede l'avviso solo a chi ha un kit, e il
     comando `avviso` stampa la riga di KT17. Il metodo dice cosa fare a "installa il kit visivo".
KT20 una skill presa da un pacchetto zip: arriva la sua cartella con la licenza, senza i file esclusi. Un'impronta diversa, un
     percorso che esce dalla cartella, un file che non è uno zip o senza licenza: niente installato, col nome della skill.
KT21 lo script del kit testi: una citazione cambiata, un numero e un nome che nei materiali non ci sono escono con la riga; il
     taglio "[...]", le esitazioni, gli a capo dei sottotitoli, 1.850,00 e 1850 e le maiuscole di cortesia no.
KT22 il kit testi vero si installa in una config vuota senza git e senza rete, coi flussi, le guide e la loro licenza, si toglie
     senza lasciare niente, e `mostra` dice di chi sono le guide. Ogni file che la guida e i flussi nominano c'è. Il nome delle
     guide sta negli elenchi dei dati d'uso, di /system-audit e della revisione.
KT23 lo script del kit ricerca, con un sito finto: una frase cambiata, una cifra che la fonte non porta, una fonte che manca o
     che nessuno cita, una pagina che non risponde, vuota o di una rete interna escono con la riga e il motivo. Grassetti,
     entità, a capo, accenti, tagli "[...]", rinvii, file accanto al rapporto, separatori delle
     migliaia e numeri in lettere no.
KT24 il kit ricerca vero, come KT22; `mostra` dice che cosa esce dal computer.
KT25 la sonda del kit seogeo, con un sito finto: noindex, canonical altrove, titoli doppi, robot vietati, una pagina inventata
     che risponde 200, un rinvio verso una rete interna escono con la riga giusta. Un sito sano non dà righe, un'anteprima
     locale non sbaglia per il dominio, un sito che respinge i programmi è NON LETTA e non un difetto.
KT26 il kit seogeo vero, come KT22; `mostra` dice che cosa esce e di chi sono le guide, con licenza e commit d'origine.
KT27 lo script del kit bandi: una consegna in regola non dà righe, anche firmata a blocchi, in base64 o due volte. Escono con la
     riga giusta un file che manca, vuoto, di un altro formato, troppo pesante, senza firma o con la firma e senza documento, uno
     che la tabella non nomina, un testo lungo, un totale sbagliato di un centesimo, una quota oltre il massimo, un segnaposto,
     una casella che non si capisce, una scadenza passata o senza ora. Senza pdfinfo e pdftotext dice che cosa resta a mano.
KT28 il kit bandi vero, come KT22; `mostra` dice che i documenti non vanno a nessun sito. La tabella scritta come esempio nel
     percorso è quella che lo script legge.
KT29 lo script del kit riunioni: lo stesso resoconto è in regola su sottotitoli con e senza il nome nel tag, su testo col minuto in
     testa o accanto al nome, su Word e su appunti senza minuti. Escono con la riga giusta una frase mai detta, un minuto lontano,
     un nome che non c'era, un giorno sbagliato o prima della riunione, voti che non tornano; e da guardare un "forse", un impegno
     preso da un altro, un numero mai detto, chi parla e non è fra i presenti, dieci minuti senza righe.
KT30 il kit riunioni vero, come KT22; gli esempi nei percorsi hanno la forma che lo script legge.
KT31 lo script del kit conti: una cartella in regola non dà righe, con una fattura elettronica, una firmata, una nota di credito, una
     con ritenuta e una con l'IVA versata dall'ente. Escono con la riga giusta una somma sbagliata, un totale diverso dal
     documento, un numero ripetuto, una voce fuori dal budget, un documento non registrato, un file che manca, una riga di
     totale fra le voci, un importo all'inglese; e da guardare un doppione possibile, una scadenza passata, un'IVA insolita, una
     voce sforata. Il quadro torna al centesimo. Un XML con una DTD non si apre. Un foglio di Excel si legge coi valori e le date.
KT32 il kit conti vero, come KT22; gli esempi delle tabelle hanno la forma che lo script legge.
KT33 i difetti degli script trovati dalla revisione del 28/12/2026 (#7936): ciò che passava e non doveva ora esce, e ciò che gli
     somiglia ma va bene continua a passare.
KT34 lo script del kit ricerca, dalle prove del 28/12/2026 (#7943): una cifra in una frase senza rimando, che nessuna fonte porta, esce
     SENZA FONTE; un conto o un dato della persona, detti come tali, e le parti "Da verificare" no. `--leggi` stampa i brani veri di
     una pagina con le parole chieste.
KT35 `regola` nomina i soli kit installati e la cui guida c'è: tace senza kit, con lo stato rotto, con la guida tolta e con una skill
     della persona che ha lo stesso nome. hooks/metodo.sh la mette in coda al metodo solo a chi ha un kit (#7984).

--avvelena rompe le regole su una copia dello script: ogni veleno deve uscire "KTnn ROSSO".
"""
import contextlib
import hashlib
import http.server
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
import types
import zipfile
from base64 import encodebytes
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
if "--repo" in sys.argv:
    RADICE = Path(sys.argv[sys.argv.index("--repo") + 1]).resolve()
FILE = "bin/kit.py"
WINDOWS = os.name == "nt"
BASH = shutil.which("bash") or "bash"


# --- le origini finte ---

def git(d, *a, **k):
    env = dict(os.environ, GIT_AUTHOR_NAME="x", GIT_AUTHOR_EMAIL="x@x.invalid", GIT_COMMITTER_NAME="x",
               GIT_COMMITTER_EMAIL="x@x.invalid", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    r = subprocess.run(["git", "-c", "core.autocrlf=false", "-C", str(d), *a], capture_output=True, text=True, env=env, **k)
    assert r.returncode == 0, f"git {a}: {r.stderr[-300:]}"
    return r.stdout.strip()


def scrivi(base, file):
    for rel, testo in file.items():
        (base / rel).parent.mkdir(parents=True, exist_ok=True)
        (base / rel).write_bytes(testo if isinstance(testo, bytes) else testo.encode("utf-8"))


def commit(d, file, via=(), speciali=()):
    scrivi(d, file)
    for rel in via:
        (d / rel).unlink()
    git(d, "add", "-A")
    if (d / "roba/uno/scripts/avvia").exists():
        git(d, "update-index", "--chmod=+x", "roba/uno/scripts/avvia")
    for modo, rel in speciali:  # dall'indice: su Windows un collegamento vero chiede permessi che la CI non ha
        sha = git(d, "hash-object", "-w", "--stdin", input="../../segreto") if modo == "120000" else git(d, "rev-parse", "HEAD")
        git(d, "update-index", "--add", "--cacheinfo", f"{modo},{sha},{rel}")
    git(d, "commit", "-q", "-m", "x")
    return git(d, "rev-parse", "HEAD")


def origini(base):
    uno, due, c = base / "uno.git", base / "due.git", {}
    for d in (uno, due):
        d.mkdir()
        git(d, "init", "-q")
        for chiave in ("allowAnySHA1InWant", "allowFilter"):
            git(d, "config", f"uploadpack.{chiave}", "true")
    c["uno1"] = commit(uno, {
        "roba/uno/SKILL.md": "uno, prima\n", "roba/uno/reference/a.md": "a1\n", "roba/uno/reference/va-via.md": "v\n",
        "roba/uno/scripts/avvia": "#!/bin/sh\r\n", "roba/uno/scripts/install.mjs": "no\n", "roba/uno/scripts/x.test.mjs": "no\n",
        "roba/unoaltro/SKILL.md": "un'altra skill\n", "agenti/uno-guarda.md": "agente 1\n", "agenti/altro.md": "non suo\n",
        "LICENSE": "licenza\n", "README.md": "leggimi\n"})
    c["uno2"] = commit(uno, {"roba/uno/SKILL.md": "uno, dopo\n", "roba/uno/reference/nuovo/b.md": "b\n",
                             "agenti/uno-guarda.md": "agente 2\n"}, via=["roba/uno/reference/va-via.md"])
    c["fuori"] = commit(uno, {}, speciali=[("120000", "roba/unoaltro/legame")])
    c["legame"] = commit(uno, {}, speciali=[("120000", "roba/uno/reference/legame.md")])
    git(uno, "reset", "-q", "--hard", c["uno2"])
    c["modulo"] = commit(uno, {}, speciali=[("160000", "roba/uno/modulo")])
    c["due1"] = commit(due, {"s/due/SKILL.md": "due\n", "s/due/dati.webp": b"\0\1\2", "LICENSE": "cc\n"})
    c["due2"] = commit(due, {"s/due/SKILL.md": "due, dopo\n"})
    c["vuoto"] = commit(due, {"altro.md": "x\n"}, via=["s/due/SKILL.md"])
    return c


# --- il banco: una cartella della persona, il codice e un kit finto ---

class Banco:
    def __init__(self, script, base, origini_, commit_):
        self.base, self.c, self.orig = base, commit_, origini_
        self.orsa, self.codice, self.cestino = base / "orsa", base / "codice", base / "cestino"
        scrivi(self.orsa, {"settings.json": "{}", "skills/mia/SKILL.md": "mia\n", "agents/mio.md": "mio\n"})
        (self.orsa / "data").mkdir()
        scrivi(self.codice, {"kit/prova/SKILL.md": "ingresso\n", "kit/prova/flussi/pagina.md": "flusso\n",
                             "kit/prova/__pycache__/x.pyc": "no", "impostazioni/arturo.json": "{}"})
        self.conf()
        os.environ["CLAUDE_CONFIG_DIR"] = str(self.orsa)
        self.m = self.carica(script)

    def carica(self, script):
        spec = importlib.util.spec_from_file_location("kit_prova", script)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        m.KIT, m.radice_arturo = self.codice / "kit", lambda: self.codice

        def cestina(f):
            assert f.is_dir(), f"non è una cartella: {f}"
            shutil.rmtree(str(self.cestino), ignore_errors=True)
            shutil.copytree(str(f), str(self.cestino / f.name))
            shutil.rmtree(str(f))
        m.cestina = cestina
        return m

    def conf(self, uno="uno1", due="due1", aggiunte=(), repo_due=None):
        skill = [dict(nome="uno", cosa="fa uno", repository=str(self.orig / "uno.git"), versione="1", percorso="roba/uno",
                      commit=self.c.get(uno, uno), agenti="agenti", in_piu=["LICENSE"], licenza="MIT", autore="Tizio",
                      fuori=["scripts/install.mjs", "scripts/*.test.mjs"], esce="Manda il titolo a esempio.invalid."),
                 dict(nome="due", cosa="fa due", repository=repo_due or str(self.orig / "due.git"), versione="1",
                      percorso="s/due", commit=self.c.get(due, due), in_piu=["LICENSE"], licenza="CC", autore="Caio",
                      esce="Niente.")]
        dati = dict(nome="prova", titolo="Kit di prova", serve="a provare", lavoro="prove finte", ingresso="entra", aggiunte=list(aggiunte),
                    skill=skill, programmi=[dict(nome="Boh", serve="serve a niente.", cerca=["non-esiste-xyz"])])
        scrivi(self.codice, {"kit/prova/kit.json": json.dumps(dati)})

    def __call__(self, *a):
        o, e = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
            rc = self.m.main(list(a))
        return rc, o.getvalue() + e.getvalue()

    def bene(self, *a):
        rc, testo = self(*a)
        assert rc == 0, f"{a} esce {rc}: {testo[-300:]}"
        return testo

    def male(self, *a):
        prima = self.foto()
        rc, testo = self(*a)
        assert rc == 1, f"{a} esce {rc}, non 1: {testo[-200:]}"
        assert self.foto() == prima, f"{a} è fallito e ha cambiato {diff(prima, self.foto())}"
        return testo

    def foto(self):
        assert not list((self.orsa / "session-env").glob("*")), "resta la cartella di lavoro o il lucchetto"
        visti = {p.relative_to(self.orsa).as_posix(): p.read_bytes() if p.is_file() else None
                 for p in self.orsa.rglob("*") if p.name != "session-env" and "arturo-kit.json" not in p.name}
        visti["stato"] = self.stato()
        return visti

    def stato(self):
        f = self.orsa / "data/arturo-kit.json"
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}

    def leggi(self, rel):
        return (self.orsa / rel).read_bytes().decode("utf-8")

    def scrivi(self, rel, testo):
        scrivi(self.orsa, {rel: testo})


def diff(a, b):
    return sorted(k for k in set(a) | set(b) if a.get(k, "manca") != b.get(k, "manca"))[:6]


ATTESI = {"skills/uno/SKILL.md", "skills/uno/reference/a.md", "skills/uno/reference/va-via.md", "skills/uno/scripts/avvia",
          "skills/uno/LICENSE", "agents/uno-guarda.md", "skills/due/SKILL.md", "skills/due/dati.webp", "skills/due/LICENSE",
          "skills/entra/SKILL.md", "skills/entra/flussi/pagina.md", "skills/entra/kit.json"}


def nuovi(b, prima):
    return {k for k, v in b.foto().items() if k not in prima and v is not None and k != "stato"}


def kt01(b):
    prima = b.foto()
    testo = b.bene("installa", "prova")
    assert nuovi(b, prima) == ATTESI, f"file: {sorted(nuovi(b, prima) ^ ATTESI)}"
    assert b.leggi("settings.json") == "{}" and b.leggi("skills/uno/scripts/avvia") == "#!/bin/sh\r\n"
    assert WINDOWS or os.access(str(b.orsa / "skills/uno/scripts/avvia"), os.X_OK), "si perde il permesso di esecuzione"
    s = b.stato()["prova"]["skill"]
    assert s["uno"]["commit"] == b.c["uno1"] and "prima" not in s["uno"]
    assert set().union(*(v["file"] for v in s.values())) == ATTESI, "lo stato non elenca i file messi"
    assert "/entra" in testo and "Manca Boh" in testo, testo


def kt02(b):
    b.bene("installa", "prova")
    prima, vera = b.foto(), b.m.scarica
    b.m.scarica = lambda *_: 1 / 0
    assert "era già a posto" in b.bene("installa", "prova") and b.foto() == prima, "ripetere cambia qualcosa"
    b.bene("aggiorna", "prova")
    b.m.scarica = vera
    (b.orsa / "skills/uno/reference/a.md").unlink()
    b.bene("installa", "prova")
    assert b.foto() == prima, "il file sparito non torna"


def kt03(b):
    b.bene("installa", "prova")
    prima = b.foto()
    b.conf(uno="uno2")
    assert "versione nuova" in b.bene() and b.foto() == prima, "l'elenco non lo dice, o cambia da solo"
    b.bene("aggiorna", "prova")
    assert b.leggi("skills/uno/SKILL.md") == "uno, dopo\n" and b.leggi("agents/uno-guarda.md") == "agente 2\n"
    assert b.leggi("skills/uno/reference/nuovo/b.md") == "b\n" and not (b.orsa / "skills/uno/reference/va-via.md").exists()
    assert "prima" not in b.stato()["prova"]["skill"]["uno"] and "versione nuova" not in b.bene()
    b.conf(uno="uno1")
    b.bene("aggiorna", "prova")
    assert not (b.orsa / "skills/uno/reference/nuovo").exists(), "resta una cartella vuota"


def kt04(b):
    prima = b.foto()
    b.bene("installa", "prova")
    scrivi(b.orsa, {"skills/uno/scripts/__pycache__/a.pyc": "x"})
    testo = b.bene("togli", "prova")
    assert b.foto() == prima, f"restano {diff(prima, b.foto())}"
    sacchi = list(b.cestino.iterdir())
    dentro = {p.relative_to(sacchi[0]).as_posix() for p in sacchi[0].rglob("*") if p.is_file()}
    assert len(sacchi) == 1 and dentro == ATTESI and "12 file nel Cestino" in testo, f"{sacchi} {testo}"
    b.male("togli", "prova")


def kt05(b):
    b.scrivi("skills/uno/SKILL.md", "la mia uno\n")
    testo = b.bene("installa", "prova")
    assert "uno: c'era già, è tua" in testo and "uno" not in b.stato()["prova"]["skill"]
    assert not (b.orsa / "agents/uno-guarda.md").exists() and (b.orsa / "skills/due/SKILL.md").exists()
    b.conf(uno="uno2")
    assert "uno: c'era già, è tua" in b.bene()
    b.bene("aggiorna", "prova")
    b.bene("togli", "prova")
    assert b.leggi("skills/uno/SKILL.md") == "la mia uno\n" and not (b.orsa / "skills/due").exists()
    shutil.rmtree(str(b.orsa / "skills/uno"))
    b.scrivi("agents/uno-guarda.md", "il mio agente\n")
    assert "agents/uno-guarda.md" in b.bene("installa", "prova")
    b.bene("togli", "prova")
    assert b.leggi("agents/uno-guarda.md") == "il mio agente\n", "l'agente della persona è andato via"


def kt06(b):
    b.bene("installa", "prova")
    b.scrivi("skills/uno/SKILL.md", "cambiata da me\n")
    b.scrivi("skills/uno/reference/va-via.md", "cambiata anche questa\n")
    b.scrivi("skills/uno/reference/a.md", "a1\r\n")
    b.scrivi("skills/uno/note.md", "appunti\n")
    assert "2 file cambiati da te" in b.bene()
    b.conf(uno="uno2")
    testo = b.bene("aggiorna", "prova")
    assert "skills/uno/SKILL.md" in testo and "va-via.md" in testo and "a.md" not in testo.replace("va-via.md", ""), testo
    assert b.leggi("skills/uno/SKILL.md") == "cambiata da me\n" and b.leggi("agents/uno-guarda.md") == "agente 2\n"
    assert b.leggi("skills/uno/reference/va-via.md") == "cambiata anche questa\n"
    assert "skills/uno/SKILL.md" in b.bene("togli", "prova")
    restano = sorted(p.relative_to(b.orsa).as_posix() for p in (b.orsa / "skills/uno").rglob("*") if p.is_file())
    assert restano == ["skills/uno/SKILL.md", "skills/uno/note.md", "skills/uno/reference/va-via.md"], restano


def kt07(b):
    b.conf(repo_due=str(b.orig / "non-c-e.git"))
    assert "due non si scarica" in b.male("installa", "prova") and b.stato() == {}
    b.conf()
    b.bene("installa", "prova")
    b.conf(uno="uno2", due="due2", repo_due=str(b.orig / "non-c-e.git"))
    assert "due non si scarica" in b.male("aggiorna", "prova")
    assert b.leggi("skills/uno/SKILL.md") == "uno, prima\n"


def kt08(b):
    b.conf(due="0" * 40)
    assert "due non si scarica" in b.male("installa", "prova")
    b.conf(due="vuoto")
    assert "non c'è s/due/SKILL.md" in b.male("installa", "prova")


def kt09(b):
    for quale in ("legame", "modulo"):
        b.conf(uno=quale)
        assert "non è un file normale" in b.male("installa", "prova"), quale
    b.conf(uno="fuori")
    b.bene("installa", "prova")
    if WINDOWS:
        return
    b.bene("togli", "prova")
    b.conf()
    b.bene("installa", "prova")
    altrove = b.base / "altrove"
    shutil.move(str(b.orsa / "skills/uno"), str(altrove))
    (b.orsa / "skills/uno").symlink_to(altrove, target_is_directory=True)
    b.conf(uno="uno2")
    assert "collegamento tuo" in b.bene("aggiorna", "prova")
    b.bene("togli", "prova")
    assert (b.orsa / "skills/uno").is_symlink() and (altrove / "SKILL.md").read_text() == "uno, prima\n", "ha seguito il collegamento"


def rompi_copia(b, dopo):
    vera, n = b.m.Cambio.metti, [0]

    def metti(self, sorgente, rel):
        n[0] += 1
        if n[0] > dopo:
            raise OSError(28, "disco pieno")
        vera(self, sorgente, rel)
    b.m.Cambio.metti = metti
    return lambda: setattr(b.m.Cambio, "metti", vera)


def kt10(b):
    aggiusta = rompi_copia(b, 7)
    assert "rimasto com'era" in b.male("installa", "prova")
    aggiusta()
    b.bene("installa", "prova")
    b.conf(uno="uno2", due="due2")
    aggiusta = rompi_copia(b, 6)
    b.male("aggiorna", "prova")
    aggiusta()
    b.bene("aggiorna", "prova")


def kt11(b):
    b.bene("installa", "prova")
    b.conf(uno="uno2", due="due2")
    vera_scrivi, vera_indietro = b.m.scrivi_stato, b.m.Cambio.indietro
    scritture = []

    def una_volta(orsa, dati):  # dopo lo spegnimento non scrive più niente nessuno
        if not scritture:
            vera_scrivi(orsa, dati)
        scritture.append(1)
    b.m.scrivi_stato, b.m.Cambio.indietro = una_volta, lambda self: None
    for giro in (4, 1):  # si spegne due volte di fila
        scritture.clear()
        aggiusta = rompi_copia(b, giro)
        assert b("aggiorna", "prova")[0] == 1 and len(scritture) == 2
        aggiusta()
    b.m.scrivi_stato, b.m.Cambio.indietro = vera_scrivi, vera_indietro
    assert "da completare" in b.bene(), "l'elenco non dice che è a metà"
    testo = b.bene("aggiorna", "prova")
    assert "cambiati da te" not in testo, f"scambia i suoi file per quelli della persona: {testo}"
    assert b.leggi("skills/uno/SKILL.md") == "uno, dopo\n" and b.leggi("skills/due/SKILL.md") == "due, dopo\n"
    assert not (b.orsa / "skills/uno/reference/va-via.md").exists() and "prima" not in b.stato()["prova"]["skill"]["uno"]


def kt12(b):
    b.bene("installa", "prova")

    def rotto(_):
        raise SystemExit("il Cestino non risponde")
    b.m.cestina = rotto
    assert "il Cestino non risponde" in b.male("togli", "prova")


def kt13(b):
    b.bene("installa", "prova")
    b.scrivi("CLAUDE.md", "mio\n")
    buono = b.stato()
    for rel in ("CLAUDE.md", "skills/../CLAUDE.md", "/etc/hosts", "skills", "agents/../skills/mia/SKILL.md"):
        cattivo = json.loads(json.dumps(buono))
        cattivo["prova"]["skill"]["uno"]["file"][rel] = b.m.impronta(b.orsa / "CLAUDE.md")
        b.scrivi("data/arturo-kit.json", json.dumps(cattivo))
        for azione in ("togli", "aggiorna", "installa"):
            assert "non tocco niente" in b.male(azione, "prova"), rel
    b.scrivi("data/arturo-kit.json", "{")
    prima = sorted(p.as_posix() for p in b.orsa.rglob("*"))
    assert b("togli", "prova")[0] == 1 and b("installa", "prova")[0] == 1
    assert sorted(p.as_posix() for p in b.orsa.rglob("*")) == prima


def kt14(b):
    b.bene("installa", "prova")
    shutil.rmtree(str(b.orsa / "skills/due"))
    b.conf(due="due2")
    assert "l'hai tolta tu" in b.bene() and "non la rimetto" in b.bene("aggiorna", "prova")
    assert not (b.orsa / "skills/due").exists()
    b.bene("installa", "prova")
    assert b.leggi("skills/due/SKILL.md") == "due, dopo\n"


def kt15(b):
    acceso, chiamate, esito = [False], [], [0]

    def cambia(argv):
        chiamate.append(argv)
        acceso[0] = argv[0] == "accendi"
        return esito[0]
    finti = {"aggiunte": types.SimpleNamespace(main=cambia),
             "plugin_aggiunti": types.SimpleNamespace(stato=lambda _: "accesa" if acceso[0] else "spenta",
                                                      spenta=lambda _: not acceso[0])}
    veri = {n: sys.modules.get(n) for n in finti}
    sys.modules.update(finti)
    try:
        b.conf(aggiunte=["grafica"])
        b.bene("installa", "prova")
        b.bene("installa", "prova")
        assert chiamate == [["accendi", "grafica"]] and b.stato()["prova"]["aggiunte"] == ["grafica"], chiamate
        b.bene("togli", "prova")
        assert chiamate[1:] == [["spegni", "grafica"]], chiamate
        acceso[0], chiamate[:] = True, []
        b.bene("installa", "prova")
        b.bene("togli", "prova")
        assert not chiamate and acceso[0], f"spegne la grafica che la persona aveva già: {chiamate}"
        acceso[0], esito[0] = False, 3
        assert b("installa", "prova")[0] == 3, "una firma sbagliata passa per buona"
        acceso[0], esito[0] = False, 1
        assert b("installa", "prova")[0] == 0, "senza rete ci riprova l'avvio: il kit c'è"
    finally:
        for n, v in veri.items():
            sys.modules.pop(n) if v is None else sys.modules.update({n: v})


def kt16(b):
    testo = b.bene()
    assert "prova · Kit di prova: non installato" in testo and "Serve a provare." in testo, testo
    testo = b.bene("mostra", "prova")
    for pezzo in ("esempio.invalid", "Tizio", "licenza CC", "/entra", "Manca Boh", "arturo kit installa prova"):
        assert pezzo in testo, f"mostra non dice {pezzo}"
    assert "prova" in b.male("installa", "boh") and "non è installato" in b.male("aggiorna", "prova")
    b.male("installa", "../prova")
    for a in (["installa"], ["boh"], ["togli", "a", "b"], ["elenco", "x"]):
        assert b(*a)[0] == 2, f"{a} non esce 2"
    r = subprocess.run([sys.executable, str(RADICE / "bin/arturo"), "kit"], capture_output=True, text=True, encoding="utf-8",
                       env=dict(os.environ, PYTHONIOENCODING="utf-8", ARTURO_TELEMETRIA="0"), stdin=subprocess.DEVNULL)
    assert r.returncode == 0 and "visivo · Kit visivo: non installato" in r.stdout, f"arturo kit: {r.stdout[-200:]}{r.stderr[-300:]}"


def kt17(b):
    assert b.m.avviso(b.orsa) == ""
    b.bene("installa", "prova")
    assert b.m.avviso(b.orsa) == "", b.m.avviso(b.orsa)
    b.conf(due="due2")
    assert "arturo kit aggiorna prova" in b.m.avviso(b.orsa)
    b.conf()
    scrivi(b.codice, {"kit/prova/flussi/nuovo.md": "n\n"})
    assert "arturo kit aggiorna prova" in b.m.avviso(b.orsa), "non vede un flusso nuovo di Arturo"
    b.scrivi("data/arturo-kit.json", "[")
    assert b.m.avviso(b.orsa) == ""


def kt18(b):
    b.scrivi("session-env/arturo-kit.lock", f"{os.getpid()} altro\n")
    rc, testo = b("installa", "prova")
    assert rc == 1 and "un'altra sessione" in testo and not (b.orsa / "skills/uno").exists()
    assert b.leggi("session-env/arturo-kit.lock").endswith("altro\n"), "ha tolto il lucchetto di un altro"
    veri = sorted((RADICE / "kit").glob("*/kit.json"))
    assert veri, "nessun kit nel repository"
    for f in veri:
        k = json.loads(f.read_text(encoding="utf-8"))
        assert k["nome"] == f.parent.name and k["titolo"] and k["serve"], f
        for s in k["skill"]:
            assert re.fullmatch(r"https://github\.com/[\w.-]+/[\w.-]+", s["repository"]), s["repository"]
            assert re.fullmatch(r"[0-9a-f]{40}", s["commit"]) and re.fullmatch(r"[a-z0-9-]+", s["nome"]), s["nome"]
            if "archivio" in s:
                assert s["archivio"]["indirizzo"].startswith(s["repository"] + "/releases/download/"), s["nome"]
                assert re.fullmatch(r"[0-9a-f]{64}", s["archivio"]["impronta"]), s["nome"]
            assert all(s.get(c) for c in ("licenza", "autore", "esce", "cosa", "versione")) and "LICENSE" in s["in_piu"], s["nome"]
        testa = (f.parent / "SKILL.md").read_text(encoding="utf-8").split("\n---", 1)[0]
        assert f"name: {k['ingresso']}\n" in testa, f"{f.parent.name}: la skill d'ingresso ha un altro nome"
        descrizione = re.search(r"(?m)^description: (.*)$", testa).group(1)
        assert descrizione.startswith("Primo strumento da usare, prima di ls, find, Glob, Read e WebSearch, quando ") and len(descrizione) <= 1024 and ": " not in descrizione, \
            f"{f.parent.name}: la descrizione non dice di aprire la guida per prima, o passa i 1024 caratteri ({len(descrizione)})"
    # Il metodo elenca i kit e non dice di aprirne la guida: lo leggeva anche chi non ha un kit, e apriva una skill qualunque (KT35).
    metodo = (RADICE / "shared/metodo.md").read_text(encoding="utf-8")
    riga = next(r for r in metodo.splitlines() if r.startswith("Un kit è un gruppo di "))
    assert dict(re.findall(r"`([a-z]+)` \(([^)]+)\)", riga)) == {f.parent.name: json.loads(f.read_text(encoding="utf-8"))["lavoro"] for f in veri}, riga
    assert "primo strumento" not in metodo, "la regola della guida è tornata nel metodo di tutti (#7984)"
    citati = {c for f in (RADICE / "kit/visivo/flussi").glob("*.md")
              for c in re.findall(r"`impeccable ([a-z-]+)", f.read_text(encoding="utf-8"))}
    assert citati and citati <= {"context", "concept-seed", "serve-question", "shot", "detect"}, f"comandi inesistenti: {citati}"


def kt19(b):
    assert b.bene("avviso") == "", "parla senza un kit"
    b.bene("installa", "prova")
    assert b.bene("avviso") == "", "parla a kit pari"
    b.conf(due="due2")
    assert "arturo kit aggiorna prova" in b.bene("avviso") and b("avviso", "x")[0] == 2
    avvio = (RADICE / "hooks/session-start.sh").read_text(encoding="utf-8")
    blocco = avvio.split('/data/arturo-kit.json" ]', 1)
    assert len(blocco) == 2 and '"$ARTURO_CODICE/bin/kit.py" avviso' in blocco[1].split("\nfi", 1)[0], "l'avvio non chiede l'avviso"
    assert "arturo kit mostra visivo" in (RADICE / "shared/metodo.md").read_text(encoding="utf-8"), "il metodo non dice del kit"
    pacchetto, env = b.base / "pacchetto", dict(os.environ, PYTHONIOENCODING="utf-8", ARTURO_TELEMETRIA="0")
    for a in ([RADICE / "bin/impacchetta.py", "--uscita", pacchetto], [pacchetto / "bin/arturo", "kit", "mostra", "visivo"]):
        r = subprocess.run([sys.executable, *map(str, a)], capture_output=True, text=True, encoding="utf-8", env=env,
                           stdin=subprocess.DEVNULL)
        assert r.returncode == 0, f"{a[0].name}: {r.stdout[-300:]}{r.stderr[-300:]}"
    for f in (p for p in (RADICE / "kit").rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.name != ".DS_Store"):
        assert (pacchetto / f.relative_to(RADICE)).is_file(), f"nel pacchetto manca {f.relative_to(RADICE)}"


def kt20(b):
    def con(file, impronta=None, grezzo=None):
        zip_ = b.base / "tre.zip"
        with zipfile.ZipFile(str(zip_), "w", zipfile.ZIP_DEFLATED) as z:
            for rel, testo in file.items():
                z.writestr(rel, testo)
        if grezzo is not None:
            zip_.write_bytes(grezzo)
        b.conf()
        f = b.codice / "kit/prova/kit.json"
        dati = json.loads(f.read_text(encoding="utf-8"))
        dati["skill"].append(dict(
            nome="tre", cosa="fa tre", repository="https://esempio.invalid/tre", versione="3", percorso="tre", commit="3" * 40,
            in_piu=["LICENSE"], fuori=["scripts/gate.mjs"], licenza="MIT", autore="Sempronio", esce="Niente.",
            archivio=dict(indirizzo=zip_.as_uri(), impronta=impronta or hashlib.sha256(zip_.read_bytes()).hexdigest())))
        f.write_text(json.dumps(dati), encoding="utf-8")
    buono = {"tre/SKILL.md": "tre\n", "tre/LICENSE": "mit\n", "tre/scripts/a.mjs": b"\0\1", "tre/scripts/gate.mjs": "no",
             "altro/SKILL.md": "non suo\n"}
    con(buono, impronta="0" * 64)
    testo = b.male("installa", "prova")
    assert "tre non si scarica" in testo and "ha controllato" in testo, testo
    con({**buono, "tre/../../../CLAUDE.md": "fuori\n"})
    assert "porta fuori" in b.male("installa", "prova")
    con({}, grezzo=b"non sono uno zip")
    assert "tre non si scarica" in b.male("installa", "prova")
    con({k: v for k, v in buono.items() if k != "tre/LICENSE"})
    assert "tre/LICENSE" in b.male("installa", "prova")
    con(buono)
    prima = b.foto()
    b.bene("installa", "prova")
    assert nuovi(b, prima) == ATTESI | {"skills/tre/SKILL.md", "skills/tre/LICENSE", "skills/tre/scripts/a.mjs"}, nuovi(b, prima)
    b.bene("togli", "prova")
    assert b.foto() == prima, f"restano {diff(prima, b.foto())}"


def kt21(b):
    script = b.base / "riscontro.py"
    script.write_bytes((RADICE / "kit/testi/scripts/riscontro.py").read_bytes())
    vtt = ("WEBVTT\n\n1\n00:00:01.000 --> 00:00:04.000\n<v Elena Ferri>Abbiamo ehm aperto nel 2019 con\n\n2\n"
           "00:00:04.000 --> 00:00:09.000\n<v Elena Ferri>due due persone, e adesso siamo dodici.</v>\n\n3\n"
           "00:00:10.000 --> 00:00:12.000\n<v Elena Ferri>La fattura era di 1850 euro, alle 10:30, a Rovigo.</v>\n")

    def giro(testo, codice):
        scrivi(b.base, {"testo.md": testo, "fonte.vtt": vtt})
        r = subprocess.run([sys.executable, str(script), str(b.base / "testo.md"), str(b.base / "fonte.vtt")],
                           capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL)
        assert r.returncode == codice, f"esce {r.returncode}, non {codice}: {r.stdout}{r.stderr}"
        return r.stdout
    giro('# Il negozio\n\n1. Oggi Elena Ferri racconta: "Abbiamo aperto nel 2019 con due persone [...] siamo dodici".\n\n'
         '«La fattura era di 1.850,00 euro» [del fornitore], dice. Sono in 12, e alle 10.30 aprono. Scrivo a Lei da Rovigo.\n', 0)
    testo = giro('Elena Ferri dice: "Abbiamo aperto nel 2018 con due persone".\n\nIl socio Bruno ha 40 clienti, e "va bene".\n'
                 '“Siamo dodici, e adesso con due persone”.\n', 1)
    righe = [r.split(": ")[0] for r in testo.splitlines()[:-1]]
    assert righe == ["riga 1 · CITAZIONE non trovata parola per parola", "riga 1 · NUMERO non trovato nei materiali",
                     "riga 3 · NOME non trovato nei materiali", "riga 3 · NUMERO non trovato nei materiali",
                     "riga 4 · CITAZIONE non trovata parola per parola"], testo
    assert "Bruno" in testo and "2018" in testo and "40" in testo, testo
    docx = b.base / "fonte.docx"
    with zipfile.ZipFile(str(docx), "w") as z:
        z.writestr("word/document.xml", "<w:document><w:p><w:t>Pi&#249; di </w:t><w:t>quaranta soci</w:t></w:p></w:document>")
    spec = importlib.util.spec_from_file_location("riscontro_prova", script)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert m.manca('"più di quaranta soci"', [m.leggi(docx)]) == [], m.leggi(docx)
    with contextlib.redirect_stderr(io.StringIO()):
        assert m.main([str(docx)]) == 2 and m.main([str(docx), str(b.base / "manca.txt")]) == 2


def kit_vero(b, nome, attesi, della_persona=()):
    """Il kit del repository in una config vuota, senza git e senza rete. Restituisce ciò che dice `mostra`.

    `della_persona`: i file che la guida nomina e che nascono nella cartella di chi la usa."""
    shutil.copytree(str(RADICE / "kit" / nome), str(b.codice / "kit" / nome),
                    ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
    b.m.git_c_e = lambda: False
    b.m.scarica = lambda *a: (_ for _ in ()).throw(AssertionError("scarica qualcosa"))
    shutil.rmtree(str(b.orsa))
    b.orsa.mkdir()
    prima, mostra = b.foto(), b.bene("mostra", nome)
    testo = b.bene("installa", nome)
    assert "Manca git" not in testo and f"/{nome}" in testo, testo
    origine, guida = b.codice / "kit" / nome, b.orsa / "skills" / nome
    file = {f"skills/{nome}/{p.relative_to(origine).as_posix()}" for p in origine.rglob("*") if p.is_file()}
    assert nuovi(b, prima) - {"data"} == file, sorted(nuovi(b, prima) ^ file)
    assert {f"skills/{nome}/{a}" for a in attesi} <= file, sorted(file)
    for f in (*guida.glob("*.md"), *(guida / "flussi").glob("*.md")):
        for rel in re.findall(r"`((?:\.\./)?(?:generi/|flussi/)?[\w-]+\.md)`", f.read_text(encoding="utf-8")):
            assert rel in della_persona or (f.parent / rel).is_file(), f"{f.name} nomina {rel}, che non c'è"
    for origine_ in guida.rglob("ORIGINE"):
        assert re.search(r"(?m)^commit [0-9a-f]{40}$", origine_.read_text(encoding="utf-8")), "ORIGINE senza commit intero"
        assert (origine_.parent / "LICENSE").is_file(), "ORIGINE senza LICENSE accanto"
    b.bene("togli", nome)
    assert not guida.exists(), "togli lascia la cartella"
    return mostra


def kt22(b):
    testo = kit_vero(b, "testi", ("generi/LICENSE", "generi/ORIGINE", "scripts/riscontro.py"))
    assert "Michele Dal Santo" in testo and "italian-master" in testo and "Non si scarica niente" in testo, testo
    assert "Dal computer non esce niente" in testo, testo
    for k in (json.loads(f.read_text(encoding="utf-8")) for f in (RADICE / "kit").glob("*/kit.json")):
        for elenco in ("bin/telemetria.py", "server/logica.js", "bin/skill_sezioni.py", "skills/system-audit/audit.sh"):
            assert f'"{k["ingresso"]}"' in (RADICE / elenco).read_text(encoding="utf-8"), f"{k['ingresso']} manca in {elenco}"


class Sito(http.server.BaseHTTPRequestHandler):
    LUNGA = "<p>Una riga qualunque per riempire la pagina.</p>" * 9
    PAGINE = {"/buona": (200, "<html><script>var x = 'frase nello script qui'</script><p>I residenti <b>erano</b> 1,234 &egrave; "
                              "certo.</p>\n<p>Poi si parte\ncon calma, e la citt\u00e0 cresce.</p>" + LUNGA),
              "/vuota": (200, "<html><div id=app></div>"), "/no": (403, LUNGA), "/gira": (302, "/buona"),
              "/casa": (302, "http://vietato.invalid/")}

    def do_GET(self):
        codice, corpo = self.PAGINE[self.path]
        self.send_response(codice)
        self.send_header("Location" if codice == 302 else "Content-Type", corpo if codice == 302 else "text/html")
        self.end_headers()
        if codice != 302:
            self.wfile.write(corpo.encode("utf-8"))

    def log_message(self, *a):
        pass


def kt23(b):
    script = b.base / "fonti.py"
    script.write_bytes((RADICE / "kit/ricerca/scripts/fonti.py").read_bytes())
    spec = importlib.util.spec_from_file_location("fonti_prova", script)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    for u in ("http://127.0.0.1/", "http://192.168.1.1/", "http://[::1]:80/", "http://169.254.169.254/", "file:///etc/hosts"):
        assert not m.pubblico(u), f"apre {u}"
    assert m.pubblico("https://1.1.1.1/")
    m.pubblico = lambda u: "vietato" not in u
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Sito)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    q = f"http://127.0.0.1:{server.server_port}"
    scrivi(b.base, {"carte/nota (1).txt": "La disdetta va mandata entro trenta\ngiorni.", "finto.pdf": "%PDF-1.4 niente"})

    def giro(testo):
        return m.controlla(testo.replace("SITO", q), b.base)[0]
    try:
        buono = ("# Prova\n\n1. Al 3/11/2026 i residenti erano 1.234\n   in tutto [1]. Nel paese [2][3].\n\nLa carta 7 [altro](x) dice "
                 "30 [3].\n\n## Fonti\n\n1. [Pagina](SITO/buona), ente, 2026: \"i residenti erano 1,234 è certo\"\n"
                 "   - \"Poi si parte con calma [...] la citta cresce\"\n2. [Rinvio](SITO/gira), ente: \"I residenti erano\"\n"
                 "3. [Nota 7](<carte/nota (1).txt>), pagina 1: \"va mandata entro trenta giorni\"\n")
        assert giro(buono) == [], giro(buono)
        righe = giro("Erano 1.235 [1]. Anni 40 [2, 3] e [9].\n\n**Fonti**\n\n"
                     "1. [A](SITO/buona): \"i residenti sono 1,234\"\n   - \"frase nello script qui\"\n2. [B](SITO/vuota): \"una due tre\"\n"
                     "3. [C](SITO/no): \"una due tre\"\n4. [D](SITO/casa): \"una due tre\"\n5. [E](manca.txt): \"una due tre\"\n"
                     "6. Senza indirizzo: \"una due tre\"\n7. [G](carte/nota%20(1).txt): \"disdetta\"\n")
        detto = "\n".join(righe)
        for pezzo in ("riga 1 · NUMERO che la fonte 1 non porta nell'elenco: 1.235", "NUMERO che la fonte 2, 3 non porta nell'elenco: 40",
                      "riga 1 · CITA la fonte 9", "fonte 1 · ESTRATTO che nella fonte non c'è: i residenti sono 1,234",
                      "fonte 1 · ESTRATTO che nella fonte non c'è: frase nello script qui", "fonte 2 · NON APERTA: la pagina è quasi vuota",
                      "fonte 3 · NON APERTA: il sito risponde 403", "fonte 4 · NON APERTA: non è un indirizzo pubblico",
                      "fonte 5 · NON APERTA: il file non c'è", "fonte 6 · INCOMPLETA", "fonte 7 · INCOMPLETA", "fonte 7 · CITA"):
            assert pezzo in detto, f"manca {pezzo!r} in:\n{detto}"
        assert len(righe) == 15, detto  # le dodici qui sopra, più le fonti 4, 5 e 6 mai citate
        due = 'Uno [1]. Due [2].\n\n## Fonti\n1. [A](SITO/buona): "i residenti erano"\n2. [B](SITO/gira): "i residenti erano"\n'
        assert [r[:14] for r in giro(due)] == ["POCHE fonti: 2"], giro(due)
        assert giro(due.replace("Due [2]", "Due [2]. Tre [3]") + '3. [C](SITO/buona): "i residenti erano"\n') == []
        m.shutil = types.SimpleNamespace(which=lambda _: None)
        assert "manca pdftotext" in giro('Uno [1].\n\n## Fonti\n1. [P](finto.pdf): "una due tre"\n')[0]
    finally:
        server.shutdown()
        server.server_close()
    scrivi(b.base, {"r.md": buono.split("## Fonti")[0], "s.md": 'Entro trenta [1].\n\n## Fonti\n1. [N](<carte/nota (1).txt>): '
                                                              '"entro trenta giorni"\n'})
    for a, codice in (((), 2), (("manca.md",), 2), (("r.md",), 2), (("s.md",), 0)):
        r = subprocess.run([sys.executable, str(script), *(str(b.base / x) for x in a)], capture_output=True, text=True,
                           encoding="utf-8", stdin=subprocess.DEVNULL)
        assert r.returncode == codice, f"{a} esce {r.returncode}, non {codice}: {r.stdout}{r.stderr}"


def kt24(b):
    testo = kit_vero(b, "ricerca", ("fonti.md", "scripts/fonti.py", *(f"flussi/{f}.md" for f in ("rapporto", "verifica", "scelta", "documenti"))))
    assert "Cosa esce dal computer: le parole che Claude cerca" in testo and "non esce niente" not in testo, testo


def pagina_sana(titolo, canonical, testa="", corpo="<h1>Mobili</h1>"):
    return (f'<html lang="it"><head><title>{titolo}</title><meta name="description" content="{titolo}: {"cosa si trova " * 6}">'
            f'<meta name="viewport" content="width=device-width"><meta property="og:image" content="/x.png">'
            f'<link rel="canonical" href="{canonical}"><script type="application/ld+json">{{"@graph":[{{"@type":"Person"}}]}}</script>'
            f"{testa}</head><body>{corpo}{'parola ' * 150}<a href='/due'>due</a></body></html>")


def kt25(b):
    script = b.base / "sonda.py"
    script.write_bytes((RADICE / "kit/seogeo/scripts/sonda.py").read_bytes())
    spec = importlib.util.spec_from_file_location("sonda_prova", script)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    p = m.permesso
    assert p("", "Googlebot", "/") and p("User-agent: *\nDisallow:", "Googlebot", "/")
    assert not p("User-agent: *\nDisallow: /", "Googlebot", "/") and not p("User-agent: A\nUser-agent: B\nDisallow: /", "a", "/x")
    assert p("User-agent: *\nDisallow: /\nUser-agent: Googlebot\nAllow: /", "Googlebot", "/x")
    assert p("User-agent: *\nAllow: /p/x\nDisallow: /p", "Bingbot", "/p/x")
    assert not p("User-agent: *\nDisallow: /*.pdf$", "Bingbot", "/a.pdf") and p("User-agent: *\nDisallow: /*.pdf$", "Bingbot", "/a.pdf?x")
    assert m.pulito("https://Città.it/perché?a=è") == "https://xn--citt-3na.it/perch%C3%A9?a=%C3%A8"

    # La lettura vera, con curl, su un server di questo computer.
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Sito)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    q, vero = f"http://127.0.0.1:{server.server_port}", m.interno
    try:
        r = m.leggi(q + "/gira")
        assert (r["stato"], r["salti"], r["url"]) == (200, 1, q + "/buona") and "1,234" in r["corpo"], r
        m.interno = lambda u: "vietato" in u
        r = m.leggi(q + "/casa")
        assert r["stato"] == 0 and "rete interna" in r["errore"], r
        m.interno = vero
        assert m.controlla_pagina(q + "/no")[1] == [("NON LETTA", "il server risponde 403 a questo controllo: guardala nel browser")]
        for a, codice in ((("--sola", q + "/no"), 2), (("--sola", q + "/buona"), 1), ((q + "/no",), 2), ((), 2)):
            r = subprocess.run([sys.executable, str(script), *a], capture_output=True, text=True, encoding="utf-8",
                               stdin=subprocess.DEVNULL)
            assert r.returncode == codice, f"{a} esce {r.returncode}, non {codice}: {r.stdout}{r.stderr}"
    finally:
        server.shutdown()
        server.server_close()
    assert m.interno("http://127.0.0.1/") and m.interno("http://192.168.1.1/") and not m.interno("https://1.1.1.1/")

    # Un sito intero, senza rete: indirizzo -> (stato, corpo) o l'indirizzo a cui porta.
    def giro(pagine, robot=False, di_casa=False, casa="https://uno.it/"):
        def leggi(u, agente=""):
            u, salti = m.pulito(u), 0
            while isinstance(pagine.get(u), str):
                u, salti = pagine[u], salti + 1
            stato, corpo = (403, "") if "PerplexityBot" in agente else pagine.get(u, (404, ""))
            return {"url": u, "stato": stato, "salti": salti, "robots": "", "tipo": "", "corpo": corpo, "errore": "giù"}
        m.leggi, m.interno = leggi, lambda u: di_casa
        sito, voci, esiti = m.controlla_sito(casa, 10, robot)
        return sito, voci, [v for _, sue in esiti for v in sue]
    mappa = "<urlset>" + "".join(f"<url><loc>https://uno.it{x}</loc><image:loc>https://uno.it/f.png</image:loc></url>"
                                 for x in ("/", "/due")) + "</urlset>"
    sano = {"https://uno.it/": (200, pagina_sana("Restauro di mobili a Lecce", "https://uno.it/")),
            "https://uno.it/due": (200, pagina_sana("Listino del restauro", "/due")), "https://uno.it/mappa.xml": (200, mappa),
            "https://uno.it/robots.txt": (200, "User-agent: *\nAllow: /\nSitemap: https://uno.it/mappa.xml"),
            "http://uno.it/": "https://uno.it/", "https://www.uno.it/": "https://uno.it/"}
    sito, voci, sue = giro(sano)
    assert (voci, sue) == ([], []) and "sitemap: 2 · pagine controllate: 2" in sito, (sito, voci, sue)
    assert giro(sano, robot=True)[1] == [("GIALLO", "coi nomi dei robot delle IA il server risponde diverso: PerplexityBot 403")]
    assert giro({"http://localhost:3000/": sano["https://uno.it/"]}, di_casa=True, casa="http://localhost:3000/")[2] == []
    assert giro({"https://uno.it/": (403, "")})[:2] == ("", [("NON LETTA", "il server risponde 403 a questo controllo: guardala nel browser")])
    rotto = dict(sano, **{
        "https://uno.it/": (200, pagina_sana("Listino del restauro", "/altra", '<meta name="robots" content="noindex">', "")),
        "https://uno.it/due": (200, pagina_sana("Listino del restauro", "/due", '<script type="application/ld+json">{rotto</script>')),
        "https://uno.it" + m.INESISTENTE: (200, "ciao"), "https://www.uno.it/": (0, ""), "http://uno.it/": (200, ""),
        "https://uno.it/robots.txt": (200, "User-agent: Googlebot\nDisallow: /\nUser-agent: GPTBot\nDisallow: /\nUser-agent: *\n"
                                           "Sitemap: https://uno.it/mappa.xml\nSitemap: https://uno.it/persa.xml")})
    _, voci, sue = giro(rotto)
    detto = "\n".join(f"{a} · {t}" for a, t in voci + sue)
    for pezzo in ("ROSSO · noindex", "GIALLO · canonical verso un'altra pagina: https://uno.it/altra", "GIALLO · H1 assente",
                  "ROSSO · dati strutturati (JSON-LD) con un errore", "ROSSO · robots.txt vieta la home a robot di ricerca: Googlebot\n",
                  "NOTA · robots.txt vieta la home a: GPTBot\n", "ROSSO · una pagina che non esiste risponde 200",
                  "ROSSO · sitemap https://uno.it/persa.xml: risponde 404", "GIALLO · titolo uguale su 2 pagine",
                  "GIALLO · www.uno.it non si apre", "GIALLO · l'indirizzo con http non porta a https"):
        assert pezzo in detto, f"manca {pezzo!r} in:\n{detto}"


def kt26(b):
    testo = kit_vero(b, "seogeo", ("LICENSE", "ORIGINE", "tecnica.md", "scripts/sonda.py",
                                   *(f"flussi/{f}.md" for f in ("controllo", "pagina", "calo", "zona", "ia"))))
    assert "Corey Haines" in testo and "Cosa esce dal computer: le parole che Claude cerca" in testo, testo


def der(tag, *pezzi, aperto=False):
    """Un elemento ASN.1; `aperto` lascia la lunghezza non detta, come fanno molti programmi di firma."""
    corpo = b"".join(pezzi)
    if aperto:
        return bytes([tag, 0x80]) + corpo + b"\0\0"
    n = len(corpo)
    lungo = bytes([n]) if n < 128 else bytes([0x82]) + n.to_bytes(2, "big")
    return bytes([tag]) + lungo + corpo


def p7m(dentro, a_blocchi=False):
    """Una busta PKCS7 finta: la forma è quella vera, la firma no. `dentro` None è una firma staccata dal documento."""
    dati, firmati = bytes.fromhex("06092a864886f70d010701"), bytes.fromhex("06092a864886f70d010702")
    if a_blocchi:
        testo = der(0x24, *(der(0x04, dentro[i:i + 50]) for i in range(0, len(dentro), 50)), aperto=True)
    else:
        testo = der(0x04, dentro or b"")
    contenuto = der(0x30, dati, *([] if dentro is None else [der(0xa0, testo, aperto=a_blocchi)]), aperto=a_blocchi)
    return der(0x30, firmati, der(0xa0, der(0x30, der(0x02, b"\1"), der(0x31, der(0x30, dati)), contenuto, der(0x31, b"firma"),
                                          aperto=a_blocchi), aperto=a_blocchi), aperto=a_blocchi)


def kt27(b):
    script = b.base / "consegna.py"
    script.write_bytes((RADICE / "kit/bandi/scripts/consegna.py").read_bytes())
    spec = importlib.util.spec_from_file_location("consegna_prova", script)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    pdf = b"%PDF-1.4 una relazione [DA CHIEDERE] " + b"x" * 200
    for busta in (p7m(pdf), p7m(pdf, True), encodebytes(p7m(pdf)), b"-----BEGIN PKCS7-----\n" + encodebytes(p7m(pdf))
                  + b"-----END PKCS7-----\n", p7m(p7m(pdf, True))):
        assert m.aperto("r.pdf.p7m.p7m" if busta == p7m(p7m(pdf, True)) else "r.pdf.p7m", busta) == ("dentro.pdf", pdf), busta[:40]
    assert m.busta(p7m(None)) == b"" and m.busta(pdf) is None and m.busta(p7m(pdf)[:90]) is None and m.busta(b"\x30") is None
    # I due programmi che leggono i PDF, finti: tre pagine, e il testo è il contenuto del file.
    m.programma = lambda nome: nome
    m.pagine = lambda dati: 3
    vero = m.testo_di
    m.testo_di = lambda nome, dati: dati.decode("latin-1") if nome.endswith(".pdf") else vero(nome, dati)
    firmato = b"%PDF-1.7 /ByteRange [0 840 960 240] fine"
    with zipfile.ZipFile(str(b.base / "modulo.docx"), "w") as z:
        z.writestr("word/document.xml", "<w:p><w:t>Sede: [DA </w:t><w:t>CHIEDERE: via]</w:t></w:p>")
    modulo = (b.base / "modulo.docx").read_bytes()

    def giro(righe, file, adesso=datetime(2027, 1, 10, 9, 0)):
        shutil.rmtree(str(b.base / "c"), ignore_errors=True)
        for nome, dati in file.items():
            (b.base / "c" / nome).parent.mkdir(parents=True, exist_ok=True)
            (b.base / "c" / nome).write_bytes(dati)
        return m.controlla(righe, b.base / "c", adesso)
    testa = {"File": "| Che cosa | File | Formati | Firma | Peso massimo | Pagine massime |\n|---|---|---|---|---|---|\n",
             "Testi": "| Campo | File | Caratteri massimi | Spazi |\n|---|---|---|---|\n",
             "Budget": "| Voce | Importo |\n|:---|---:|\n",
             "Limiti": "| Che cosa | Quanto | Su quanto | Massimo |\n|---|---|---|---|\n"}

    def scritto(scadenza="Scadenza: 15/01/2027 12:00", **tabelle):
        return scadenza + "\n" + "".join(f"\n## {t}\n\n{testa[t]}{righe}" for t, righe in tabelle.items())
    buono = scritto(
        "**Scadenza:** 15/01/2027, ore 12.00",
        File="| Domanda | consegna/domanda.pdf.p7m | p7m | sì | 10 MB | 3 |\n| Piano | `consegna/piano.pdf` | pdf | Sì | 1 KB | |\n"
             "| Foto | [foto](<consegna/la foto.jpg>) | JPG, png | no | | |\n",
        Testi="| Titolo | testi/t.txt | 7 | sì |\n| Corto | testi/t.txt | 6 caratteri | no |\n| Parole | testi/t.txt | 2 parole | |\n"
              "| A capo | testi/righe.txt | 3 | sì |\n",
        Budget="| Personale | € 12.000,00 |\n| Materiali | 3500 |\n| **Totale** | 15.500,00 |\n",
        Limiti="| Contributo | 12.400,00 | 15.500,00 | 80% |\n| Tetto | 12.400 | | 12.400,00 |\n| Libero | 1 | | |\n")
    sani = {"consegna/domanda.pdf.p7m": p7m(b"%PDF-1.4 tutto scritto", True), "consegna/piano.pdf": firmato,
            "consegna/la foto.jpg": b"\xff\xd8", "consegna/.DS_Store": b"x", "testi/t.txt": "\ufeffcittà è\r\n".encode("utf-8"),
            "testi/righe.txt": b"a\r\nb"}
    assert giro(buono, sani) == ([], "Restano 5 giorni."), giro(buono, sani)
    righe, resta = giro(scritto(
        File="| Uno | consegna/no.pdf | | | | |\n| Due | consegna/vuoto.pdf | | | | |\n| Tre | consegna/a.pdf | p7m | sì | 0,2 KB | 2 |\n"
             "| Quattro | consegna/b.pdf.p7m | | sì | | |\n| Cinque | consegna/c.pdf.p7m | | sì | | |\n"
             "| Sei | consegna/modulo.docx | docx | sì | dieci mega | 4 |\n| Sette | | | | | |\n| Otto | consegna/a.pdf | | a mano | 5 | |\n",
        Testi="| Titolo | testi/t.txt | 6 | sì |\n| Parole | testi/t.txt | 1 parole | |\n| Righe | testi/t.txt | 9 | forse |\n",
        Budget="| Personale | 12.000,00 |\n| Materiali | 3.500,01 |\n| Totale | 15.500,00 |\n",
        Limiti="| Contributo | 12.400,01 | 15.500,00 | 80% |\n| Tetto | 100 | | 99,99 |\n| Inglese | 12,400.00 | | 1 |\n"),
        dict(sani, **{"consegna/vuoto.pdf": b"\n", "consegna/a.pdf": pdf, "consegna/b.pdf.p7m": pdf, "consegna/c.pdf.p7m": p7m(None),
                      "consegna/modulo.docx": modulo}))
    assert righe == [
        "Uno · MANCA: consegna/no.pdf", "Due · MANCA: consegna/vuoto.pdf è vuoto", "Tre · SEGNAPOSTO: [DA CHIEDERE",
        "Tre · FORMATO: consegna/a.pdf è .pdf, il bando vuole p7m", "Tre · PESO: consegna/a.pdf pesa 0,24 KB, il massimo è 0,2 KB",
        "Tre · FIRMA: in consegna/a.pdf non c'è una firma digitale", "Tre · PAGINE: consegna/a.pdf ne ha 3, il massimo è 2",
        "Quattro · FORMATO: consegna/b.pdf.p7m finisce in .p7m ma dentro non c'è una firma digitale",
        "Cinque · FIRMA: in consegna/c.pdf.p7m c'è la firma ma non il documento: va firmato di nuovo, col documento dentro",
        "Sei · SEGNAPOSTO: [DA CHIEDERE: via", 'Sei · TABELLA: non capisco il limite "dieci mega"',
        "Sei · FIRMA: in consegna/modulo.docx non c'è una firma digitale",
        "Sei · A MANO: le pagine di consegna/modulo.docx vanno contate, massimo 4: non è un PDF",
        "Sette · MANCA: nella tabella non c'è il nome del file", 'Otto · TABELLA: nel peso "5" manca l\'unità: MB o KB',
        'Otto · A MANO: la firma "a mano" si guarda aprendo consegna/a.pdf',
        "Titolo · LUNGO: testi/t.txt ha 7 caratteri con gli spazi, il massimo è 6: ne avanzano 1",
        "Parole · LUNGO: testi/t.txt ha 2 parole, il massimo è 1 parole: ne avanzano 1",
        'Righe · TABELLA: nella colonna Spazi va sì o no, non "forse"',
        "IN PIÙ: consegna/domanda.pdf.p7m non è nella tabella", "IN PIÙ: consegna/la foto.jpg non è nella tabella",
        "IN PIÙ: consegna/piano.pdf non è nella tabella",
        "Budget · BUDGET: le voci fanno 15.500,01, il Totale dice 15.500,00: la differenza è 0,01",
        "Contributo · LIMITE: 12.400,01 supera il massimo, 80% di 15.500,00: si arriva a 12.400,00",
        "Tetto · LIMITE: 100 supera il massimo, 99,99: si arriva a 99,99",
        'Inglese · TABELLA: non capisco l\'importo "12,400.00": si scrive 12.000,00'], "\n".join(righe)
    # Il tempo, e i totali che non si possono sommare.
    voci = "| A | 10 |\n| Totale | 10 |\n"
    for scadenza, adesso, riga, detto in (
            ("Scadenza: 15/01/2027 12:00", datetime(2027, 1, 15, 12, 0), "SCADENZA: passata, era il 15/01/2027 alle 12:00", ""),
            ("Scadenza: 15/01/2027", datetime(2027, 1, 10), "SCADENZA: manca l'ora, cercala nel bando", "Restano 5 giorni."),
            ("Scadenza: 15/01/2027 ore 24:00", datetime(2027, 1, 15, 0, 0), "", "Restano 24 ore"),
            ("Scadenza: 31/02/2027 12:00", datetime(2027, 1, 1), "SCADENZA: non capisco 31/02/2027 12:00", ""),
            ("Niente", datetime(2027, 1, 1), "SCADENZA: manca la riga", "")):
        righe, resta = giro(scritto(scadenza, Budget=voci), {"x": b"x"}, adesso)
        assert len(righe) == bool(riga) and (not riga or righe[0].startswith(riga)) and resta.startswith(detto), (scadenza, righe, resta)
        assert resta.endswith("Tabelle che non ci sono: File, Testi, Limiti."), resta
    assert "senza subtotali: ne vedo 2" in giro(scritto(Budget="| Subtotale | 10 |\n" + voci), {"x": b"x"})[0][0]
    # Senza i programmi per i PDF.
    m.programma, m.testo_di = (lambda nome: ""), vero
    righe = giro(buono, sani)[0]
    assert righe == ["Domanda · A MANO: le pagine di consegna/domanda.pdf.p7m vanno contate, massimo 3: su questo computer manca pdfinfo",
                     "A MANO: cerca [DA CHIEDERE in Domanda, Piano: su questo computer manca pdftotext"], righe
    # Il comando.
    scrivi(b.base / "d", {"ok.md": scritto("Scadenza: 01/01/2999 12:00", Budget=voci), "male.md": scritto(Budget=voci.replace("A | 10", "A | 9")),
                          "niente.md": "Scadenza: 01/01/2999 12:00\n", "storta.md": scritto(Budget=voci).replace("Importo", "Euro"),
                          "larga.md": scritto(Budget=voci.replace("A | 10", "A | B | 10"))})
    for a, codice in (((), 2), (("manca.md",), 2), (("niente.md",), 2), (("storta.md",), 2), (("larga.md",), 2), (("male.md",), 1), (("ok.md",), 0)):
        r = subprocess.run([sys.executable, str(script), *(str(b.base / "d" / x) for x in a)], capture_output=True, text=True,
                           encoding="utf-8", stdin=subprocess.DEVNULL)
        assert r.returncode == codice, f"{a} esce {r.returncode}, non {codice}: {r.stdout}{r.stderr}"


def kt28(b):
    testo = kit_vero(b, "bandi", ("regole.md", "scripts/consegna.py",
                                 *(f"flussi/{f}.md" for f in ("trovare", "decidere", "scrivere", "dichiarare-ia", "consegnare"))),
                     della_persona=("scheda.md", "consegna.md"))
    assert "I documenti della candidatura non vanno a nessun sito" in testo and "non esce niente" not in testo, testo
    esempio = re.search(r"```markdown\n(.*?)```", (RADICE / "kit/bandi/flussi/consegnare.md").read_text(encoding="utf-8"), re.S).group(1)
    scrivi(b.base, {"e/consegna.md": re.sub(r"(?m)^ {3}", "", esempio).replace("15/01/2027", "15/01/2999")})
    r = subprocess.run([sys.executable, str(RADICE / "kit/bandi/scripts/consegna.py"), str(b.base / "e/consegna.md")],
                       capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL)
    assert [x.split(": ")[0] for x in r.stdout.splitlines()] == [
        "Domanda · MANCA", "Relazione · MANCA", "Descrizione del progetto · MANCA", "CONSEGNA"], r.stdout + r.stderr


PARLATO = [  # secondo, chi, che cosa
    (5, "Marta Rossi", "Allora: partiamo dalla festa, ehm, dalla data."),
    (62, "Luca", "Io direi il sei giugno, il cortile costa milleottocentocinquanta euro."),
    (130, "Marta Rossi", "Allora: è deciso, il sei giugno. Magari facciamo anche la musica."),
    (400, "Luca", "I preventivi li chiedo io entro venerdì, ci vediamo alle 15:30"),
    (3700, "Ines", "Sull'ingresso però vediamo, qualcuno deve sentire il Comune.")]
RESOCONTO = """# Festa

Data: 14/01/2027
**Presenti:** Marta Rossi, Luca e Ines (assente: Ugo)
- Da: `FONTE`

## Decisioni

| Che cosa | Frase | Minuto |
|---|---|---|
| La festa è il 6 giugno e il cortile costa 1.850 euro | "è deciso, il 6 giugno" | 2:10 |

## Cose da fare

| Che cosa | Chi | Entro | Frase | Minuto |
|---|---|---|---|---|
| Chiedere i preventivi | Luca | venerdì 15/01/2027 | "I preventivi li chiedo io [...] ci vediamo alle 15:30" | 6:40 |
| Sentire il Comune | Ugo (assente) | non detto (prima della festa) | "qualcuno deve sentire il comune" | 1:01:40 |

## Punti aperti

| Che cosa | Frase | Minuto |
|---|---|---|
| Se far pagare l'ingresso | "sull'ingresso però vediamo" | |

## Votazioni

| Che cosa | Favorevoli | Contrari | Astenuti | Votanti |
|---|---|---|---|---|
| Data, millesimi | 612,50 | 80 | 41,30 | 733,80 |
"""


def kt29(b):
    script = b.base / "resoconto.py"
    script.write_bytes((RADICE / "kit/riunioni/scripts/resoconto.py").read_bytes())
    spec = importlib.util.spec_from_file_location("resoconto_prova", script)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    for p, n in (("venti", 20), ("ventuno", 21), ("trentotto", 38), ("cento", 100), ("centotto", 108), ("duecentoquarantatre", 243),
                 ("mille", 1000), ("milleottocentocinquanta", 1850), ("duemilacinquecento", 2500), ("centomila", 100000), ("zero", 0)):
        assert m.in_cifre(p) == n, (p, m.in_cifre(p))
    for p in ("centro", "seimilano", "ventilatore", "milano", "festa", "trentadieci"):
        assert m.in_cifre(p) is None, p
    assert m.parole("Costa 10 mila, anzi diecimila euro") == ["costa", "10000", "anzi", "10000", "euro"]

    def ora(s):
        return f"{s // 3600:02}:{s // 60 % 60:02}:{s % 60:02}"
    forme = {
        "a.vtt": "WEBVTT\n\n" + "".join(f"{i}\n{ora(s)}.000 --> {ora(s + 4)}.000\n<v {c}>{d}</v>\n\n" for i, (s, c, d) in enumerate(PARLATO, 1)),
        "b.vtt": "WEBVTT\n\n" + "".join(f"{i}\n{ora(s)}.000 --> {ora(s + 4)}.000\n{c}: {d}\n\n" for i, (s, c, d) in enumerate(PARLATO, 1)),
        "c.srt": "".join(f"{i}\r\n{ora(s)},000 --> {ora(s + 4)},000\r\n{c}: {d}\r\n\r\n" for i, (s, c, d) in enumerate(PARLATO, 1)),
        "d.txt": "".join(f"[{ora(s)}] {c}: {d}\n" for s, c, d in PARLATO),
        "e.txt": "".join(f"{c}  {m.orologio(s)}\n{d}\n\n" for s, c, d in PARLATO),
        "f.md": "".join(f"**{c}** ({m.orologio(s)}): {d}\n" for s, c, d in PARLATO).replace("** (", " (").replace("):", "):**"),
    }
    scrivi(b.base, {f"r/{nome}": testo for nome, testo in forme.items()})
    with zipfile.ZipFile(str(b.base / "r/g.docx"), "w") as z:
        z.writestr("word/document.xml", "".join(f"<w:p><w:t>{c} </w:t><w:t>{m.orologio(s)}</w:t><w:br/><w:t>{d}</w:t></w:p>" for s, c, d in PARLATO))

    def giro(testo):
        return m.controlla(testo, b.base / "r")
    for nome in (*forme, "g.docx"):
        male, guarda, fine = giro(RESOCONTO.replace("FONTE", nome))
        assert (male, guarda) == ([], []), (nome, male, guarda)
        assert fine == ("RESOCONTO: decisioni 1, cose da fare 2, punti aperti 1, votazioni 1. Senza una persona 0, senza una data 1. "
                        "Da correggere 0, da guardare 0."), fine
        detto = m.Parlato(m.leggi(b.base / "r" / nome), ["Marta Rossi"])
        assert detto.nomi == {"Marta Rossi", "Luca"} and "luca" not in detto.fila, (nome, detto.nomi)  # Ines parla una volta e non è detta
        assert "allora partiamo" in detto.testo, "una parola comune coi due punti presa per un nome"
    # Gli appunti non hanno né minuti né voci.
    scrivi(b.base, {"r/appunti.txt": "\n".join(d for _, _, d in PARLATO)})
    senza = re.sub(r"\| [\d:]+ \|(?=\n)", "| |", RESOCONTO.replace("FONTE", "appunti.txt"))
    assert giro(senza)[:2] == ([], []), giro(senza)
    assert giro(RESOCONTO.replace("FONTE", "appunti.txt"))[0][0] == "Decisioni 1 · MINUTO: lì la trascrizione non ha i minuti, lascia vuoto"
    # Gli errori.
    lungo = "".join(f"[{ora(500 + i)}] Luca: parola{i} altra{i}\n" for i in range(800))
    scrivi(b.base, {"r/lunga.txt": forme["d.txt"].replace("[01:01:40]", lungo + "[01:01:40]")})
    testa = RESOCONTO.split("## Decisioni")[0].replace("FONTE", "lunga.txt")
    d, c = "\n## Decisioni\n\n| Che cosa | Frase | Minuto |\n|---|---|---|\n", "\n## Cose da fare\n\n| Che cosa | Chi | Entro | Frase | Minuto |\n|---|---|---|---|---|\n"
    male, guarda, _ = giro(testa.replace(" e Ines", "") + d +
                           '| La festa è il 7 giugno | "è deciso, il sette giugno" | |\n| | "è deciso" | alle due |\n'
                           '| Musica, 300 euro | "Magari facciamo anche la musica" | 21:40 |\n' + c +
                           '| Uno | Marta | giovedì 15/01/2027 | "I preventivi li chiedo io" | |\n'
                           '| Due | Ugo | 13/01/2027 | "li chiedo io entro venerdì" | |\n| Tre | | presto | "qualcuno deve sentire" | |\n'
                           '| Quattro | tutti | 31/02/2027 | "sentire [...] qualcuno deve" | |\n'
                           "\n## Votazioni\n\n| Che cosa | Favorevoli | Contrari | Astenuti | Votanti |\n|---|---|---|---|---|\n"
                           "| A | 12 | 3 | 1 | 15 |\n| B | tutti | | | 15 |\n")
    assert male == [
        "Decisioni 1 · FRASE: non è stata detta così: è deciso, il sette giugno", "Decisioni 2 · VUOTA: manca che cosa",
        "Decisioni 2 · FRASE: servono almeno tre parole copiate da ciò che è stato detto",
        'Decisioni 2 · MINUTO: non capisco "alle due": si scrive 12:40', "Decisioni 3 · MINUTO: la frase è a 2:10, non a 21:40",
        "Cose da fare 1 · ENTRO: il 15/01/2027 è venerdì, non giovedì",
        'Cose da fare 2 · CHI: Ugo non è fra i presenti: se non c\'era, scrivi "Ugo (assente)"',
        "Cose da fare 2 · ENTRO: il 13/01/2027 viene prima della riunione",
        'Cose da fare 3 · CHI: manca: scrivi il nome, o "non detto"',
        'Cose da fare 3 · ENTRO: non capisco "presto": si scrive 15/01/2027, o "non detto"',
        "Cose da fare 4 · FRASE: non è stata detta così: sentire [...] qualcuno deve",
        'Cose da fare 4 · ENTRO: non capisco "31/02/2027": si scrive 15/01/2027, o "non detto"',
        "Votazioni 1 · VOTI: 12 + 3 + 1 non fa 15", "Votazioni 2 · VOTI: servono quattro numeri, 0 compreso"], "\n".join(male)
    assert guarda == [
        "Decisioni 1 · NUMERO: 7 non è stato detto: è un errore, o un conto tuo da spiegare",
        "Decisioni 3 · NUMERO: 300 non è stato detto: è un errore, o un conto tuo da spiegare",
        'Decisioni 3 · FORSE: la frase dice "magari": è una decisione o un punto aperto?',
        "Cose da fare 1 · CHI: la frase la dice Luca, nella tabella c'è Marta",
        "Cose da fare 2 · CHI: la frase la dice Luca, nella tabella c'è Ugo",
        "Cose da fare 2 · ENTRO: la frase dice venerdì, il 13/01/2027 è mercoledì",
        "PEZZO SENZA RIGHE: da 6:40 a 1:01:40 non viene niente: rileggi lì"], "\n".join(guarda)
    # Chi parla senza essere fra i presenti, e una voce senza nome, che non è un errore.
    voci = testa.replace("lunga.txt", "h.txt") + d + '| Data | "è deciso, il sei giugno" | |\n' + c
    scrivi(b.base, {"r/h.txt": forme["d.txt"].replace("Luca", "Piero")})
    assert giro(voci)[1] == ["PRESENTI: Piero parla e non è fra i presenti"], giro(voci)
    scrivi(b.base, {"r/h.txt": forme["d.txt"].replace("Luca", "Speaker 2")})
    assert giro(voci)[:2] == ([], []), giro(voci)
    # Il comando.
    buono = RESOCONTO.replace("FONTE", "a.vtt")
    scrivi(b.base, {"r/ok.md": buono, "r/male.md": buono.replace("733,80", "734"), "r/vuoto.md": "Data: 14/01/2027\n", "r/x.pdf": "%PDF",
                    "r/pdf.md": buono.replace("a.vtt", "x.pdf"), "r/colonna.md": buono.replace("| Entro |", "| Quando |"),
                    "r/larga.md": buono.replace("| Luca |", "| Luca | Ines |"), "r/senza.md": buono.replace("- Da: `a.vtt`", "")})
    for a, codice in ((None, 2), ("manca.md", 2), ("vuoto.md", 2), ("pdf.md", 2), ("colonna.md", 2), ("larga.md", 2), ("senza.md", 2),
                      ("male.md", 1), ("ok.md", 0)):
        r = subprocess.run([sys.executable, str(script), *([str(b.base / "r" / a)] if a else [])], capture_output=True, text=True,
                           encoding="utf-8", stdin=subprocess.DEVNULL)
        assert r.returncode == codice, f"{a} esce {r.returncode}, non {codice}: {r.stdout}{r.stderr}"


def kt30(b):
    testo = kit_vero(b, "riunioni", ("trascrizione.md", "scripts/resoconto.py", *(f"flussi/{f}.md" for f in ("prima", "dopo", "verbale", "ritrovare"))),
                     della_persona=("resoconto.md", "prima.md", "verbale.md"))
    assert "Dal computer non esce niente" in testo, testo
    dopo, voti = (re.sub(r"(?m)^ {3}", "", re.search(r"```markdown\n(.*?)```", (RADICE / "kit/riunioni/flussi" / f).read_text(encoding="utf-8"),
                                                    re.S).group(1)) for f in ("dopo.md", "verbale.md"))
    detto = "\n".join(f"[{t}] {c}: {d}" for t, c, d in (
        ("12:40", "Marta Rossi", "allora è deciso, il sei giugno"), ("18:05", "Luca", "i preventivi li chiedo io entro venerdì prossimo"),
        ("25:30", "Ines", "qualcuno deve sentire il Comune"), ("31:12", "Marta Rossi", "sull'ingresso vediamo quando sappiamo i costi")))
    scrivi(b.base, {"e/resoconto.md": dopo + voti, "e/trascrizione.vtt": detto})
    r = subprocess.run([sys.executable, str(RADICE / "kit/riunioni/scripts/resoconto.py"), str(b.base / "e/resoconto.md")],
                       capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL)
    assert r.returncode == 0 and r.stdout.endswith("Da correggere 0, da guardare 0.\n") and "votazioni 2" in r.stdout, r.stdout + r.stderr


def fattura(chi, numero, giorno, righe, totale="", tipo="TD01", ritenuta="", ente="", cliente="Circolo Verdi", scade=""):
    """Una fattura elettronica finta, con gli elementi che lo script legge, nell'ordine dello schema."""
    nome = "<Nome>{}</Nome><Cognome>{}</Cognome>".format(*chi) if isinstance(chi, tuple) else f"<Denominazione>{chi}</Denominazione>"
    riepiloghi = "".join(f"<DatiRiepilogo><AliquotaIVA>22.00</AliquotaIVA><ImponibileImporto>{n}</ImponibileImporto><Imposta>{i}</Imposta>"
                         f"{ente and '<EsigibilitaIVA>S</EsigibilitaIVA>'}</DatiRiepilogo>" for n, i in righe)
    return ('<?xml version="1.0" encoding="UTF-8"?><p:FatturaElettronica versione="FPR12" xmlns:p="http://ivaservizi.agenziaentrate.gov.it/docs/'
            'xsd/fatture/v1.2"><FatturaElettronicaHeader>'
            f"<CedentePrestatore><DatiAnagrafici><Anagrafica>{nome}</Anagrafica></DatiAnagrafici></CedentePrestatore><CessionarioCommittente>"
            f"<DatiAnagrafici><Anagrafica><Denominazione>{cliente}</Denominazione></Anagrafica></DatiAnagrafici></CessionarioCommittente>"
            f"</FatturaElettronicaHeader><FatturaElettronicaBody><DatiGenerali><DatiGeneraliDocumento><TipoDocumento>{tipo}</TipoDocumento>"
            f"<Data>{giorno}</Data><Numero>{numero}</Numero>"
            f"{ritenuta and f'<DatiRitenuta><ImportoRitenuta>{ritenuta}</ImportoRitenuta></DatiRitenuta>'}"
            f"{totale and f'<ImportoTotaleDocumento>{totale}</ImportoTotaleDocumento>'}</DatiGeneraliDocumento></DatiGenerali><DatiBeniServizi>"
            f"<DettaglioLinee><Descrizione>Lavoro; con\n virgola</Descrizione></DettaglioLinee>{riepiloghi}</DatiBeniServizi>"
            f"{scade and f'<DatiPagamento><DettaglioPagamento><DataScadenzaPagamento>{scade}</DataScadenzaPagamento></DettaglioPagamento></DatiPagamento>'}"
            "</FatturaElettronicaBody></p:FatturaElettronica>").encode("utf-8")


def excel(f):
    """Un foglio con testo condiviso, data, formula coi centesimi storti, formula senza valore e una casella saltata."""
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    with zipfile.ZipFile(str(f), "w") as z:
        z.writestr("xl/workbook.xml", f'<workbook {ns} xmlns:r="{rel}"><sheets><sheet name="Spese" sheetId="1" r:id="rId1"/>'
                                      '<sheet name="Note" sheetId="2" r:id="rId2"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", '<Relationships><Relationship Id="rId1" Target="worksheets/sheet1.xml"/>'
                                                 '<Relationship Id="rId2" Target="/xl/worksheets/sheet2.xml"/></Relationships>')
        z.writestr("xl/sharedStrings.xml", f"<sst {ns}><si><t>Data</t></si><si><r><t>Impor</t></r><r><t>to</t></r></si></sst>")
        z.writestr("xl/styles.xml", f'<styleSheet {ns}><numFmts><numFmt numFmtId="164" formatCode="dd/mm/yyyy"/><numFmt numFmtId="165" '
                                    'formatCode="#,##0.00 &quot;dollari&quot;"/></numFmts><cellStyleXfs><xf numFmtId="14"/></cellStyleXfs>'
                                    '<cellXfs><xf numFmtId="0"/><xf numFmtId="164"/><xf numFmtId="165"/></cellXfs></styleSheet>')
        z.writestr("xl/worksheets/sheet1.xml", f'<worksheet {ns}><sheetData><row r="1"><c r="A1" t="s"><v>0</v></c><c r="C1" t="s"><v>1</v></c></row>'
                   '<row r="3"><c r="A3" s="1"><v>46402</v></c><c r="B3" t="inlineStr"><is><t>Luci; e palco</t></is></c>'
                   '<c r="C3" s="2"><f>1</f><v>1850.4999999999998</v></c><c r="D3"><f>A1</f></c></row></sheetData></worksheet>')
        z.writestr("xl/worksheets/sheet2.xml", f'<worksheet {ns}><sheetData><row r="1"><c r="A1"><v>2000</v></c></row></sheetData></worksheet>')


def kt31(b):
    script = b.base / "conti.py"
    script.write_bytes((RADICE / "kit/conti/scripts/conti.py").read_bytes())
    spec = importlib.util.spec_from_file_location("conti_prova", script)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert m.stesso_nome("LUCI S.R.L.", "Luci srl") and m.stesso_nome("Mario Rossi", "ROSSI Mario") and not m.stesso_nome("Rossi Srl", "Bianchi Srl")
    assert m.numero("FT 0012/2027") == m.numero("ft12-2027") != m.numero("ft 122027")
    m.testo_pdf = lambda f: f.read_text(encoding="utf-8")
    d, oggi = b.base / "festa", datetime(2027, 2, 10).date()
    file = {
        "documenti/luci.xml": fattura("LUCI S.R.L.", "12/2027", "2027-01-04", [("1000.00", "220.00")], scade="2027-01-31"),
        "documenti/luci.pdf": b"la stessa fattura, da leggere",
        "documenti/bo.xml.p7m": p7m(fattura(("Anna", "Bo"), "3", "2027-01-08", [("500.00", "110.00")], "610.00", ritenuta="100.00"), True),
        "documenti/nota.xml": fattura("Luci Srl", "2/NC", "2027-01-20", [("100.00", "22.00")], "122.00", tipo="TD04"),
        "documenti/comune.xml": fattura("Circolo Verdi", "1", "2027-01-10", [("5000.00", "1100.00")], ente="S", cliente="Comune di Lodi"),
        "documenti/IT01_001_MT_001.xml": b"<MetadatiInvioFile/>", "documenti/.DS_Store": b"x",
        "documenti/bar.pdf": "Bar Sport   scontrino numero 8   TOTALE euro 1 .250,00".encode(), "documenti/prova.pdf": b"bonifico"}
    budget = "Voce;Previsto senza IVA\nPalco;4.000,00\nMusica;500\n\"Cibo; bevande\";1.500,00\nTotale;6.000,00\n"
    testa = "Data;Fornitore;Voce;Tipo;Numero;Imponibile;IVA;Totale;Trattenute;Scadenza;Pagato il;Pagato;File;Prova\n"
    spese = testa + (
        "04/01/2027;Luci srl;Palco;fattura;12/2027;1.000,00;220,00;1.220,00;;31/01/2027;20/01/2027;;documenti/luci.xml;documenti/prova.pdf\n"
        "2027-01-08;Bo Anna;Musica;;3;500;110;€ 610,00;100,00;;09/01/2027;200,00;documenti/bo.xml.p7m;\n"
        "20/01/2027;Luci srl;Palco;nota di credito;2/NC;-100,00;-22,00;-122,00;;;21/01/2027;;documenti/nota.xml;\n"
        "22/01/2027;Bar Sport;\"Cibo; bevande\";scontrino;;1.136,36;113,64;1.250,00;;;22/01/2027;;documenti/bar.pdf;\n"
        ";Luci srl;Palco;impegno;;2.500,00;550,00;3.050,00;;;;;;\n")
    entrate = ("Data;Da;Numero;Imponibile;IVA;Totale;Trattenute;Scadenza;Incassato il;Tipo;File\n"
               "10/01/2027;Comune di Lodi;1;5.000,00;1.100,00;6.100,00;1.100,00;31/03/2027;;;documenti/comune.xml\n"
               ";Sponsor;;1.000,00;220,00;1.220,00;;;;impegno;\n")

    def giro(spese_=spese, budget_=budget, entrate_=entrate, rendiconto=False, **altri):
        shutil.rmtree(str(d), ignore_errors=True)
        (d / "documenti").mkdir(parents=True)
        for nome, dati in {**file, "spese.csv": spese_.encode("utf-8-sig"), "budget.csv": budget_ and budget_.encode("cp1252"),
                           "entrate.csv": entrate_ and entrate_.encode(), **altri}.items():
            if dati:
                (d / nome).write_bytes(dati)
        return m.controlla(d, oggi, rendiconto)
    male, guarda, quadro = giro()
    assert (male, guarda) == ([], []), (male, guarda)
    assert quadro == [
        "Importi senza IVA, al 10/02/2027", "", "| Voce | Previsto | Impegnato | Registrato | Resta |", "|---|---:|---:|---:|---:|",
        "| Palco | 4.000,00 | 2.500,00 | 900,00 | 600,00 |", "| Musica | 500,00 | 0,00 | 500,00 | 0,00 |",
        "| Cibo; bevande | 1.500,00 | 0,00 | 1.136,36 | 363,64 |", "| **Totale** | 6.000,00 | 2.500,00 | 2.536,36 | 963,64 |", "",
        "Da pagare 310,00, di cui scaduti 0,00. Sono i soldi veri, IVA compresa.",
        "Trattenute ai fornitori 100,00: non vanno a loro, si versano a parte. Guarda se è stato fatto.",
        "Da incassare 5.000,00, di cui scaduti 0,00. Entrate non ancora fatturate 1.000,00.",
        "Entrate meno spese: a oggi 2.463,64; con gli impegni e le entrate attese 963,64.",
        "CONTI: spese 5, entrate 2. Da correggere 0, da guardare 0."], "\n".join(quadro)
    assert "| Palco | 4.000,00 | 3.050,00 | 1.098,00 | -148,00 |" in giro(budget_=budget.replace("senza", "con"))[2]
    assert giro(budget_="", entrate_="")[2][4] == "| Palco | 0,00 | 2.500,00 | 900,00 | -3.400,00 |"
    assert [r.split(" · ")[1] for r in giro(rendiconto=True)[0]] == [
        "RENDICONTO: manca la prova del pagamento", "RENDICONTO: pagati 200,00 su 510,00", "RENDICONTO: manca la prova del pagamento",
        "RENDICONTO: manca la prova del pagamento"]
    # Gli errori, tutti insieme.
    male, guarda, _ = giro(testa + (
        "05/01/2027;Neri;Palco;;13;1.000,00;200,00;1.250,00;;31/01/2027;;;documenti/luci.xml;\n"
        "04/01/2027;Luci srl;Tende;;12-2027;1.000,00;220,00;1.220,00;;;;;documenti/manca.pdf;documenti/no.pdf\n"
        "06/01/2027;Luci srl;Palco;;0012/2027;4.000,00;300,00;4.300,00;;;11/02/2027;5.000,00;;\n"
        "07/01/2027;Bar Sport;Musica;;;100,00;0;102,00;;;;;documenti/bar.pdf;\n08/01/2027;Bar Sport;Musica;;;102,00;0;102,00;;;;;documenti/prova.pdf;\n"
        ";Totale;;;;1;0;1;;;;;;\n09/01/2027;Uno;Palco;;;1,850.00;0;1;;;;;;\n31/02/2027;Due;Palco;;;1;0;1;;;;;;\n;Tre;;;;1;0;1;;;;;;\n"),
        budget.replace("6.000,00", "6.000,01") + "Palco;1\nAltro;boh\n", "", **{
            "documenti/nuova.xml": fattura("Verde Spa", "7", "2027-02-01", [("10.00", "2.20")]),
            "documenti/cattiva.xml": b'<!DOCTYPE x [<!ENTITY a "b">]>' + fattura("X", "1", "2027-01-01", [("1.00", "0.00")])[38:]})
    assert male == [
        "budget.csv riga 5 · CONTO: le voci fanno 6.000,00, il totale dice 6.000,01", "budget.csv riga 6 · DOPPIA: la voce Palco c'è già",
        'budget.csv riga 7 · NON CAPISCO: non capisco l\'importo "boh": si scrive 1.850,00',
        "spese.csv riga 7 (Totale) · TOTALE: una riga di totale dentro le voci si conterebbe due volte: toglila",
        'spese.csv riga 8 (Uno) · NON CAPISCO: non capisco l\'importo "1,850.00": si scrive 1.850,00',
        'spese.csv riga 9 (Due) · NON CAPISCO: non capisco la data "31/02/2027": si scrive 15/01/2027', "spese.csv riga 10 (Tre) · MANCA: Data, Voce",
        "spese.csv riga 2 (Neri) · CONTO: 1.000,00 + 200,00 fa 1.200,00, non 1.250,00",
        "spese.csv riga 2 (Neri) · DIVERSO: il documento ha il numero 12/2027, qui c'è 13",
        "spese.csv riga 2 (Neri) · DIVERSO: il documento dice 1.220,00, qui c'è 1.250,00",
        "spese.csv riga 3 (Luci srl) · MANCA: il file documenti/manca.pdf non c'è", "spese.csv riga 3 (Luci srl) · VOCE: Tende non è nel budget",
        "spese.csv riga 3 (Luci srl) · MANCA: la prova documenti/no.pdf non c'è",
        "spese.csv riga 4 (Luci srl) · CONTO: risultano mossi 5.000,00, il dovuto è 4.300,00",
        "spese.csv riga 4 (Luci srl) · DOPPIA: il numero 0012/2027 è già alla riga 3",
        "NON REGISTRATO: documenti/bo.xml.p7m: Anna Bo, n. 3, 610,00", "NON REGISTRATO: documenti/comune.xml: Circolo Verdi, n. 1, 6.100,00",
        "NON REGISTRATO: documenti/nota.xml: Luci Srl, n. 2/NC, -122,00", "NON REGISTRATO: documenti/nuova.xml: Verde Spa, n. 7, 12,20"], "\n".join(male)
    assert [r.replace("spese.csv riga ", "") for r in guarda] == [
        "2 (Neri) · SCADUTA: il 31/01/2027, restano 1.250,00", "2 (Neri) · NOME: nel documento c'è LUCI S.R.L.", "2 (Neri) · DATA: il documento è del 04/01/2027",
        "4 (Luci srl) · IVA: 300,00 su 4.000,00 non è il 4, 5, 10 o 22 per cento: ci sono più aliquote?",
        "4 (Luci srl) · DATA: il pagamento del 11/02/2027 è nel futuro: fino ad allora è da pagare", "4 (Luci srl) · SENZA DOCUMENTO: di questa riga non c'è il file",
        "5 (Bar Sport) · CONTO: il totale ha 2,00 in più: va bene se è la marca da bollo", "5 (Bar Sport) · DA LEGGERE: in documenti/bar.pdf non trovo 102,00",
        "6 (Bar Sport) · DA LEGGERE: documenti/prova.pdf non ha testo, guardalo come immagine", "10 (Tre) · SENZA DOCUMENTO: di questa riga non c'è il file",
        "6 (Bar Sport) · FORSE DOPPIA: stesso nome e stesso totale della riga 5",
        "DA LEGGERE: documenti/cattiva.xml non si apre come fattura elettronica", "SFORATA: Palco supera il previsto di 1.000,00"], "\n".join(guarda)
    # Pagata senza una data, due cifre scambiate, la cartella che si chiama fatture.
    male, guarda, quadro = giro(testa + "01/01/2027;Neri;Palco;;;229,80;0;229,80;;01/02/2027;sì;;;\n02/01/2027;Neri;Palco;;;292,80;0;292,80;;;;;documenti/bar.pdf;\n",
                                rendiconto=True)
    assert [r.split(" · ")[1] for r in guarda][:2] == ["DATA: risulta saldata, ma non si sa quando", "SENZA DOCUMENTO: di questa riga non c'è il file"], guarda
    assert "spese.csv riga 3 (Neri) · FORSE DOPPIA: stesso nome della riga 2, e le stesse cifre in un altro ordine" in guarda, guarda
    assert "spese.csv riga 2 (Neri) · RENDICONTO: manca la data del pagamento" in male and any(r.startswith("Da pagare 292,80,") for r in quadro), male
    giro()
    (d / "documenti").rename(d / "fatture")
    assert "NON REGISTRATO: fatture/nota.xml: Luci Srl, n. 2/NC, -122,00" not in m.controlla(d, oggi)[0]  # c'è già una riga col suo numero
    (d / "spese.csv").write_text(testa, encoding="utf-8")
    assert "NON REGISTRATO: fatture/nota.xml: Luci Srl, n. 2/NC, -122,00" in m.controlla(d, oggi)[0]
    m.testo_pdf = lambda f: None
    assert giro()[1] == ["DA LEGGERE: documenti/bar.pdf: da qui non si leggono, confronta tu il totale"]
    # I comandi.
    giro()
    excel(b.base / "e.xlsx")

    def lancia(*a):
        r = subprocess.run([sys.executable, str(script), *map(str, a)], capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL)
        return r.returncode, r.stdout, r.stderr
    codice, righe, altri = lancia("documenti", d / "documenti")
    assert codice == 0 and len(righe.splitlines()) == 5 and "bar.pdf" in altri and "luci.xml" not in altri, righe + altri
    assert '04/01/2027;LUCI S.R.L.;"Lavoro; con virgola";;fattura;12/2027;1.000,00;220,00;1.220,00;;31/01/2027;;;documenti/luci.xml;' in righe, righe
    assert "08/01/2027;Anna Bo;" in righe and ";610,00;100,00;" in righe and ";-122,00;" in righe, righe
    assert lancia("foglio", b.base / "e.xlsx", "Spese")[:2] == (0, 'Data;;Importo\n\n15/01/2027;"Luci; e palco";1850,5;[formula senza valore]\n')
    assert "Spese, Note" in lancia("foglio", b.base / "e.xlsx")[2]
    for a, codice in (((), 2), (("controlla", b.base), 2), (("documenti",), 2), (("controlla", d, "--boh"), 2), (("foglio", b.base / "conti.py"), 2)):
        assert lancia(*a)[0] == codice, a
    for nome, testo, codice in (("spese.csv", spese, 0), ("spese.csv", spese.replace("1.220,00", "1.221,00"), 1), ("spese.csv", spese.replace("Voce;", "Voci;"), 2),
                                ("spese.csv", spese.replace("documenti/prova.pdf", "documenti/prova.pdf;x"), 2), ("budget.csv", budget.replace(" senza IVA", ""), 2)):
        scrivi(d, {"spese.csv": spese, "budget.csv": budget, nome: testo})
        assert lancia("controlla", d)[0] == codice, (codice, lancia("controlla", d))


def kt32(b):
    testo = kit_vero(b, "conti", ("tabelle.md", "scripts/conti.py", *(f"flussi/{f}.md" for f in ("budget", "registro", "punto", "rendiconto"))),
                     della_persona=("budget.md",))
    assert "Dal computer non esce niente" in testo, testo
    esempi = re.findall(r"## `(\w+\.csv)`\n\n```csv\n(.*?)```", (RADICE / "kit/conti/tabelle.md").read_text(encoding="utf-8"), re.S)
    assert [n for n, _ in esempi] == ["budget.csv", "spese.csv", "entrate.csv"], esempi
    scrivi(b.base / "e", dict(esempi))
    r = subprocess.run([sys.executable, str(RADICE / "kit/conti/scripts/conti.py"), "controlla", str(b.base / "e")],
                       capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL)
    # I documenti dell'esempio non ci sono: solo quello manca, il resto torna.
    assert r.returncode == 1 and all(": il file " in x or ": la prova " in x for x in r.stdout.split("\n\n")[0].splitlines() if "GUARDA" not in x), r.stdout + r.stderr
    assert "| **Totale** | 7.700,00 | 2.500,00 | 1.000,00 | 4.200,00 |" in r.stdout, r.stdout


def script_del_kit(rel):
    spec = importlib.util.spec_from_file_location("kit_prova_" + Path(rel).stem, RADICE / "kit" / rel)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def kt33(b):
    def cartella(file):
        d = b.base / "kt33"
        shutil.rmtree(str(d), ignore_errors=True)
        for nome, dati in file.items():
            (d / nome).parent.mkdir(parents=True, exist_ok=True)
            (d / nome).write_bytes(dati if isinstance(dati, bytes) else dati.encode("utf-8"))
        return d
    # Conti.
    m, oggi = script_del_kit("conti/scripts/conti.py"), datetime(2026, 12, 28).date()
    testa = "Data;Fornitore;Voce;Tipo;Numero;Imponibile;IVA;Totale;Scadenza;Pagato il;File;Prova\n"

    def fatt(chi, giorno="2026-12-01"):
        return fattura(chi, "1", giorno, [("100.00", "22.00")])

    def conti(righe, rendiconto=False, **altri):
        return m.controlla(cartella({"spese.csv": testa + righe, **altri}), oggi, rendiconto)
    alfa = "01/12/2026;Alfa Srl;V;fattura;1;100;22;122;;;{};\n"
    due = {"documenti/a.xml": fatt("Alfa"), "documenti/b.xml": fatt("Beta")}
    assert conti(alfa.format("documenti/a.xml"), **due)[0] == ["NON REGISTRATO: documenti/b.xml: Beta, n. 1, 122,00"]
    assert conti(alfa.format(""), **{"documenti/a.xml": fatt("ALFA S.R.L.")})[0] == []
    male, guarda, _ = conti(alfa.format(""), **{"documenti/b.xml": fatt("Beta")})
    assert male == [] and any("NOME: è la fattura di Beta, n. 1?" in r for r in guarda), (male, guarda)
    assert any("NON REGISTRATO" in r for r in conti(alfa.format(""), **{"documenti/a.xml": fatt("Alfa", "2025-12-01")})[0])
    doppio = fatt("Alfa").replace(b"</p:FatturaElettronica>", fatt("Alfa").split(b"</FatturaElettronicaHeader>")[1].replace(b"<Numero>1<", b"<Numero>2<"))
    assert conti(alfa.format("documenti/a.xml"), **{"documenti/a.xml": doppio})[0] == ["NON REGISTRATO: documenti/a.xml: Alfa, n. 2, 122,00"]
    male, guarda, quadro = conti("01/12/2026;Alfa;V;fattura;1;100;22;122;;01/01/2027;documenti/a.xml;documenti/p.txt\n", True,
                                 **{"documenti/a.xml": fatt("Alfa"), "documenti/p.txt": b"x"})
    assert [r.split(" · ")[1] for r in male] == ["RENDICONTO: pagati 0,00 su 122,00"] and any(r.startswith("Da pagare 122,00") for r in quadro), (male, quadro)
    forno = ";Forno;V;impegno;;;;480;;;;\n"
    male, _, quadro = conti(forno)
    assert male == ["spese.csv riga 2 (Forno) · MANCA: Imponibile, IVA"] and any(r.startswith("QUADRO INCOMPLETO: a 1 righe") for r in quadro), (male, quadro)
    male, _, quadro = conti(forno, **{"budget.csv": "Voce;Previsto con IVA\nV;1.000\n"})
    assert male == [] and "| V | 1.000,00 | 480,00 | 0,00 | 520,00 |" in quadro and "INCOMPLETO" not in str(quadro), (male, quadro)
    for chi, esce in (("Total Service", False), ("Totale", True), ("TOTALI", True), ("Subtotale festa", True)):
        assert any("TOTALE" in r for r in conti(f"01/12/2026;{chi};V;;;100;22;122;;;;\n")[0]) == esce, chi
    # Riunioni.
    m = script_del_kit("riunioni/scripts/resoconto.py")
    inizio, d, c, v = ("Data: 14/01/2027\nPresenti: Marta, Luca\nDa: a.txt\n", "\n## Decisioni\n\n| Che cosa | Frase | Minuto |\n|---|---|---|\n",
                       "\n## Cose da fare\n\n| Che cosa | Chi | Entro | Frase | Minuto |\n|---|---|---|---|---|\n",
                       "\n## Votazioni\n\n| Che cosa | Favorevoli | Contrari | Astenuti | Votanti |\n|---|---|---|---|---|\n")
    detto = "Marta: Io propongo di rinviare la gita\nLuca: Approviamo la spesa\nMarta: sì\nLuca: sì va bene per me\nMarta: Costo 2,50 euro, io propongo la spesa\n"

    def riunione(testo):
        return m.controlla(testo, cartella({"a.txt": detto}))[:2]
    for frase, va in (("Io propongo di rinviare [...] approviamo la spesa", False), ("la gita approviamo la spesa", False),
                      ("Io propongo di rinviare [...] costo 2,50 euro", True), ("sì va bene per me", True), ("io propongo la spesa", True)):
        assert riunione(inizio + d + f'| X | "{frase}" | |\n' + c) == ([] if va else [f"Decisioni 1 · FRASE: non è stata detta così: {frase}"], []), frase
    assert len(riunione(inizio + d + '| Costa 2 euro | "costo 2,50 euro" | |\n' + c)[1]) == 1
    male, guarda = riunione(inizio.replace(" Marta, Luca", "") + d + c.replace("Cose da fare", "Azioni"))
    assert male == ["PRESENTI: manca chi c'era"] and [r.split(":")[0] for r in guarda] == ["TABELLA", "TABELLA"] and '"Azioni"' in guarda[0], (male, guarda)
    assert len(riunione(inizio + d + c + v + "| | 1,5 | 0,5 | 0 | 2 |\n")[0]) == 2
    assert riunione(inizio + d + c + v + "| Bilancio | 2 | 0 | 0 | 2 |\n| Bilancio, quote | 1,5 | 0,5 | 0 | 2 |\n") == ([], [])
    # Ricerca.
    m = script_del_kit("ricerca/scripts/fonti.py")

    def ricerca(testo, voce, fonte):
        return m.controlla(f"{testo} [1].\n\n## Fonti\n\n1. [Legge 104](f.txt){voce}\n", cartella({"f.txt": fonte}))
    for testo, voce, fonte, quante in (
            ("Costa 1,5 euro", ': "il prezzo è 15 euro"', "il prezzo è 15 euro", 1), ("Costa 1.50 euro", ': "il prezzo è 1,5 euro"', "il prezzo è 1,50 euro", 0),
            ("Firmato il 03/02/2026", ': "firmato il 10/12/2026 a Roma"', "firmato il 10/12/2026 a Roma", 1),
            ("Firmato il 3/2/2026", ': "firmato il 3 febbraio 2026 a Roma"', "firmato il 3 febbraio 2026 a Roma", 0),
            ("Aumenta di 8 euro", ': "8 euro di aumento"', "18 euro di aumento", 1), ("Nel 2023 8 euro", ': "8 euro di aumento"', "nel 2023 8 euro di au-\nmento", 1),
            ("Aumenta di 8 euro", ': "8 euro di aumento"', "nel 2023 8 euro di au-\nmento", 0), ("Cala", ': "vale 5 per cento"', "vale -5 per cento", 1),
            ("Vale", ': "legale il contratto firmato"', "è illegale il contratto firmato", 1),
            ("Aumenta di 50 euro", ', pagina 50: "un euro di aumento"', "un euro di aumento", 1),
            ("La legge 104 del 1992", ', 5/2/1992, pag. 3: "un euro di aumento"', "un euro di aumento", 0),
            ("Entro 120 giorni", ': "portato a centoventi giorni"', "portato a centoventi giorni", 0),
            ("Entro 121 giorni", ': "portato a centoventi giorni"', "portato a centoventi giorni", 1),
            ("Costa 1.250 euro", ': "pari a Milleduecentocinquanta euro"', "pari a milleduecentocinquanta euro", 0),
            ("Ne servono 33", ': "almeno trentatré soci presenti"', "almeno trentatré soci presenti", 0),
            ("Ne servono 100", ': "nel centro del paese"', "nel centro del paese", 1)):
        assert len(ricerca(testo, voce, fonte)[0]) == quante, (testo, voce, fonte, ricerca(testo, voce, fonte))
    assert ricerca("Uno", ': "una due tre"', "una due tre")[1] == "1 riaperte"
    assert m.controlla('Uno [1].\n\n## Fonti\n\n1. [F](manca.txt): "una due tre"\n', b.base)[1] == "0 riaperte su 1"
    pagina = m.Testo()
    pagina.feed("<p>finisce qui</p><p>Ri<b>co</b>mincia</p>")
    assert "".join(pagina.pezzi).split() == ["finisce", "qui", "Ricomincia"]
    # Testi.
    manca = script_del_kit("testi/scripts/riscontro.py").manca
    for testo, fonte, quante in (
            ('Dice: "questa frase è\ninventata del tutto".', "niente", 1), ('Dice: "questa frase è\ndetta".', "questa frase è detta", 0),
            ('Dice: "[questa frase aggiunta]".', "niente", 1), ("Vale -5%", "vale 5%", 1), ("Cala del 5%", "vale -5%", 0), ("Vale -5%", "vale −5%", 0),
            ("Fra 10-20 giorni", "da 10 a 20", 0), ("Alle 10:00", "costa 10 euro", 1), ("Alle 10:00", "ci vediamo alle dieci", 0), ("Alle 9:00", "ore 9", 0),
            ("Sono 6", "Tu sei bravo", 1), ("Sono 6", "eravamo in sei", 0)):
        assert len(manca(testo, [fonte])) == quante, (testo, fonte, manca(testo, [fonte]))
    # SEO e GEO.
    m = script_del_kit("seogeo/scripts/sonda.py")
    for riga, dentro in (("bingbot: noindex", False), ("noindex", True), ("googlebot: noindex, nofollow", True), ("bingbot: noindex, nofollow\nnoindex", True),
                         ("max-snippet: 0, noindex", True), ("unavailable_after: wed, 03 feb 2027 10:00:00 gmt, noindex", True), ("bingbot: max-snippet: 0, noindex", False)):
        assert ("noindex" in m.per_google(riga)) == dentro, (riga, m.per_google(riga))
    letti = []

    def leggi(u, agente=""):
        letti.append(u)
        stato = 503 if "robots" in u or "sitemap" in u else 200 if u.endswith("/") else 404
        return {"url": u, "stato": stato, "salti": 0, "robots": "", "tipo": "", "corpo": pagina_sana("Restauro di mobili", "/") if stato == 200 else "", "errore": ""}
    m.leggi, m.interno = leggi, lambda u: True
    _, voci, _ = m.controlla_sito("http://localhost/", 10, False)
    assert [(x, t.split(":")[0]) for x, t in voci] == [("ROSSO", "robots.txt risponde 503"), ("NON LETTA", "sitemap")] and letti.count("http://localhost/") == 1, (voci, letti)
    # Bandi.
    m = script_del_kit("bandi/scripts/consegna.py")
    nessuno = der(0x30, m.FIRMATO, der(0xa0, der(0x30, der(2, b"\1"), der(0x31), der(0x30, bytes.fromhex("06092a864886f70d010701"), der(0xa0, der(4, b"%PDF x"))),
                                              der(0xa0, b"certificato"), der(0x31))))
    assert m.firmatari(p7m(b"x", True)) and m.firmatari(encodebytes(p7m(b"x"))) and m.busta(nessuno) and not m.firmatari(nessuno)
    for scadenza, detto in (("29/01/2027", "SCADENZA: è oggi e manca l'ora"), ("28/01/2027", "SCADENZA: passata"), ("29/01/2027 24:30", "SCADENZA: non capisco"),
                            ("29/01/2027 24:00", "")):
        riga = m.tempo("Scadenza: " + scadenza, datetime(2027, 1, 29, 9))[0]
        assert riga.startswith(detto) and bool(riga) == bool(detto), (scadenza, riga)
    limiti = "Scadenza: 29/01/2027 12:00\n\n## Limiti\n\n| Che cosa | Quanto | Su quanto | Massimo |\n|---|---|---|---|\n| Aiuto | 4400 | 80% |\n"
    try:
        raise AssertionError(m.controlla(limiti, b.base, datetime(2027, 1, 1)))
    except ValueError as e:
        assert "ha 3 caselle e non 4" in str(e), e
    controllo = m.Controllo(b.base)
    controllo.lungo("X", "3", "sì", "t.txt", b" abc \n")
    assert controllo.righe == ["X · LUNGO: t.txt ha 5 caratteri con gli spazi, il massimo è 3: ne avanzano 2"], controllo.righe


def kt34(b):
    m = script_del_kit("ricerca/scripts/fonti.py")
    scrivi(b.base, {"f.txt": "I residenti erano 1.234 nel 2024."})

    def righe(testo):
        return m.controlla(f'{testo}\n\n## Fonti\n\n1. [F](f.txt): "I residenti erano 1.234 nel 2024"\n', b.base)[0]
    vero = "Erano 1.234 [1]."
    for testo, attese in (
            # Senza rimando e senza fonte: esce, anche dopo un rimando, in una tabella, in un elenco, in testa al rapporto.
            (f"{vero} Il biglietto costa 15 euro.", ["riga 1 · SENZA FONTE: 15"]),
            (f"{vero}\n\n- Il tetto è di 900 euro\n- Aumenta del 5%", ["riga 3 · SENZA FONTE: 900", "riga 4 · SENZA FONTE: 5"]),
            ("Erano 1.234 [1], in calo dal 1987.", ["riga 1 · SENZA FONTE: 1987"]),
            (f"| anno | costo |\n|---|---|\n| primo | 300 euro |\n\n{vero}", ["riga 3 · SENZA FONTE: 300"]),
            (f"Si chiude il 3 marzo 2025.\n\n{vero}", ["riga 1 · SENZA FONTE: 3 marzo 2025"]),
            (f"{vero} Secondo una stima dell'ente sono 77.", ["riga 1 · SENZA FONTE: 77"]),
            (f"{vero}\n\n| 7 | nati 1.234 | 300 [1] |\n", ["riga 3 · NUMERO che la fonte 1 non porta nell'elenco: 300"]),
            # "Non l'ho aperta" esce anche sotto "Da verificare"; "non si apre" no.
            (f"{vero}\n\n## Da verificare\n\nIl listino: pagina non aperta.\nIl resto non si apre: il bando non è ancora aperto.", ["riga 5 · DA APRIRE: non aperta"]),
            (f"{vero} Lo dicono le ricerche, ma non l'ho ancora aperta.", ["riga 1 · DA APRIRE: Lo dicono le ricerche", "riga 1 · DA APRIRE: non l'ho ancora aperta"]),
            # La porta una fonte, è un conto, è della persona, o il lettore sa già che manca.
            (f"In tutto 1234 persone nel 2024.\n\n{vero}", []),
            (f"{vero} Sono circa 61 per posto (conto mio). Quindi 61.", []),
            (f"{vero}\n\n## I conti (stima mia)\n\n### Con 20 kW\n\nRende 340 euro.\n\n## Poi\n\nRende 341 euro.", ["riga 11 · SENZA FONTE: 341"]),
            (f"La sala ha 60 posti (dato tuo). {vero} Per 60 posti basta [1].", []),
            (f"{vero}\n\n## Da verificare\n\nIl prezzo sarebbe 772 euro.\n\n**Non trovato**\n\nIl listino del 2019.", []),
            (f"# Rapporto 99\n\n{vero} Servono 3 prove.\n\n```\nx = 512\n```\n\n2. [Altro](https://a.it/2031) è utile.", []),
            # Col rimando: il conto dichiarato passa, il resto no.
            ("Fanno 4,75 a testa, conto mio [1].", []), ("Fanno 4,75 a testa [1] (conto mio).", []),
            ("| Distanza (conto mio) | 3,9 [1] | 4,5 [1] |", []),
            ("Erano 1.235 [1] (il 4% in più, conto mio).", ["riga 1 · NUMERO che la fonte 1 non porta nell'elenco: 1.235"]),
            ("Il conto finale è 1.235 [1].", ["riga 1 · NUMERO che la fonte 1 non porta nell'elenco: 1.235"])):
        assert righe(testo) == attese, (testo, attese, righe(testo))
    # --leggi: i brani con le parole chieste, uguali alla pagina, coi numeri di pagina di un PDF.
    pdf = "\n".join(["Testata", *["riempie"] * 9, "La tariffa non può", "superare 120 euro.", "", *["riempie"] * 9]) + "\fPagina dopo\nLa TARIFFA del 2027"
    assert m.brani(pdf, ["tariffa", "120"]) == ["[pagina 1] riempie riempie La tariffa non può superare 120 euro. riempie"], m.brani(pdf, ["tariffa", "120"])
    assert [x[:10] for x in m.brani(pdf, ["tariffa"])] == ["[pagina 1]", "[pagina 2]"] and m.brani(pdf, ["assente"]) == []
    lungo = "a " * 900 + "il perché è qui " + "b " * 900
    assert "il perché è qui" in m.brani(lungo, ["PERCHE"])[0] and len(m.brani(lungo, ["PERCHE"])[0]) < 1050
    assert m.brani("uno\ndue", []) == ["uno\ndue"]
    for a, codice, detto in ((("f.txt", "residenti"), 0, "I residenti erano 1.234"), (("f.txt", "zeta"), 0, "zeta non c'è"), (("manca.txt",), 1, "NON APERTA"), ((), 2, "")):
        r = subprocess.run([sys.executable, str(RADICE / "kit/ricerca/scripts/fonti.py"), "--leggi", *a], cwd=str(b.base), capture_output=True,
                           text=True, encoding="utf-8", stdin=subprocess.DEVNULL)
        assert r.returncode == codice and detto in r.stdout, (a, r.returncode, r.stdout, r.stderr)


def kt35(b):
    assert b.bene("regola") == "", "parla senza un kit"
    scrivi(b.codice, {"kit/altro/SKILL.md": "x\n", "kit/altro/kit.json": json.dumps(dict(
        nome="altro", titolo="Altro", serve="a niente", lavoro="un lavoro altrui", ingresso="altro", skill=[]))})
    b.bene("installa", "prova")
    detto = b.bene("regola")
    assert "`entra` (prove finte)" in detto and "il primo strumento è Skill" in detto and "altro" not in detto.split("Per ogni altro")[0], detto
    b.scrivi("skills/altro/SKILL.md", "della persona\n")
    b.bene("installa", "altro")
    assert "`altro`" not in b.bene("regola"), "manda alla skill della persona che ha il nome della guida"
    (b.orsa / "skills/entra/SKILL.md").unlink()
    assert b.bene("regola") == "", "nomina una guida che non c'è più"
    b.scrivi("data/arturo-kit.json", "[")
    assert b.bene("regola") == "", "parla con lo stato rotto"
    # L'hook vero, col kit conti vero: chi non ha un kit riceve il solo metodo.
    orsa = b.base / "vera"
    orsa.mkdir()
    env = dict(os.environ, CLAUDE_CONFIG_DIR=str(orsa), PYTHONIOENCODING="utf-8", ARTURO_TELEMETRIA="0")
    env.pop("ARTURO_RADICE", None)

    def lancia(*comando):
        r = subprocess.run(list(map(str, comando)), capture_output=True, text=True, encoding="utf-8", env=env, stdin=subprocess.DEVNULL)
        assert r.returncode == 0, (comando, r.stdout[-300:], r.stderr[-300:])
        return r.stdout
    metodo = (BASH, RADICE / "hooks/metodo.sh")
    senza = lancia(*metodo)
    lancia(sys.executable, RADICE / "bin/kit.py", "installa", "conti")
    con = lancia(*metodo)
    assert "primo strumento" not in senza and con.startswith(senza) and "`conti` (budget, spese e fatture)" in con[len(senza):], con[len(senza):]
    assert "`ricerca`" not in con[len(senza):] and len(con) < 10000, "l'hook passa i 10.000 caratteri, o nomina un kit che non c'è"
    scrivi(orsa, {"data/arturo-kit.json": "{}\n"})  # così lo lascia `togli`, che qui userebbe il Cestino vero
    assert lancia(*metodo) == senza, "la regola resta dopo aver tolto il kit"


CASI = {f"KT{n:02}": globals()[f"kt{n:02}"] for n in range(1, 36)}
VELENI = [
    ("KT01", 'if any(fnmatch.fnmatch(rel, f) for f in skill.get("fuori", ())):', "if False:"),
    ("KT01", 'if p.startswith(base + "/"):', "if p.startswith(base):"),
    ("KT01", 'fnmatch.fnmatch(p[len(agenti) + 1:], f"{nome}-*.md")', "True"),
    ("KT02", 'and all(os.path.lexists(orsa / rel) for rel in vecchia["file"])', ""),
    ("KT03", "cambio.togli(rel)", "pass"),
    ("KT04", "                avanzi_via(cartella)", "                pass"),
    ("KT05", "if vecchia is None and os.path.lexists(cartella):", "if False:"),
    ("KT06", 'if com_e(orsa, rel, nuova) == "suo":', "if False:"),
    ("KT06", '.replace(b"\\r\\n", b"\\n")', ""),
    ("KT07", "arrivi = [(s, c, scarica(conf, tavolo / s) if conf else suoi) for s, c, conf in arrivi]",
     "arrivi = [(s, c, scarica(conf, tavolo / s) if conf else suoi) for s, c, conf in arrivi if s != 'due']"),
    ("KT08", 'if f"skills/{nome}/SKILL.md" not in scelti:', "if False:"),
    ("KT09", 'if dati.split()[0] not in ("100644", "100755"):', "if False:"),
    ("KT10", "            cambio.indietro()", "            pass"),
    ("KT11", "prima.setdefault(rel, []).append(nota)", "prima[rel] = [nota]"),
    ("KT12", "                    os.replace(str(sacco / rel), str(orsa / rel))", "                    pass"),
    ("KT13", '{"..", "", "."} & set(rel.split("/"))', "False"),
    ("KT14", "if vecchia is not None and not cartella.exists() and not installa:", "if False:"),
    ("KT15", '(plugin_aggiunti.stato(orsa) != "accesa") == accendi', "True"),
    ("KT15", "return esito if esito in (3, 4) else 0", "return 0"),
    ("KT17", 'return nome, hashlib.sha256(tutte.encode()).hexdigest()[:40], file', 'return nome, "x", file'),
    ("KT18", "if self.preso is None:", "if False:"),
    ("KT20", 'if hashlib.sha256(r.stdout).hexdigest() != archivio["impronta"]:', "if False:"),
    ("KT20", 'if any(p in ("", ".", "..") for p in rel.split("/")) or', "if"),
    ("KT19", "print(avviso(orsa), end=\"\")", "pass"),
    ("KT22", 'if kit["skill"] and not git_c_e():', "if not git_c_e():"),
    ("KT22", 'for d in kit.get("dentro", ()):', "for d in ():"),
    ("KT24", 'if kit.get("esce") else', "if False else"),
    ("KT35", "for n in nomi_kit() if n in stato):", "for n in nomi_kit()):"),
    ("KT35", 'guida in stato[kit["nome"]].get("skill", {}) and', ""),
    ("KT35", 'and (orsa / "skills" / guida / "SKILL.md").is_file()', ""),
    ("KT35", 'print(regola(orsa), end="")', "pass"),
]


def prova(lavoro):
    """Un caso su una copia dello script: "" se è verde, o la riga del rosso. Gira in un processo suo."""
    script, orig, commit_, codice = lavoro
    sys.dont_write_bytecode = True
    sys.path.append(str(RADICE / "hooks"))  # la copia avvelenata sta fuori dal repository e importa radici
    ambiente, t = dict(os.environ), tempfile.mkdtemp(prefix="kit-banco-")
    try:
        CASI[codice](Banco(script, Path(t).resolve(), orig, commit_))
        return ""
    except (Exception, SystemExit) as e:  # noqa: BLE001 - un caso che getta è rosso, col suo motivo
        return f"{codice} ROSSO: {type(e).__name__} {e}"
    finally:
        os.environ.clear()
        os.environ.update(ambiente)
        shutil.rmtree(t, ignore_errors=True)


def avvelena(insieme, base, commit_):
    testo, lavori = (RADICE / FILE).read_text(encoding="utf-8"), []
    for n, (codice, vecchio, nuovo) in enumerate(VELENI):
        assert testo.count(vecchio) == 1, f"veleno {codice} da riscrivere: {vecchio!r}"
        copia = base / f"veleno{n}" / "kit.py"
        copia.parent.mkdir()
        copia.write_text(testo.replace(vecchio, nuovo), encoding="utf-8")
        lavori.append((copia, base, commit_, codice))
    morsi = 0
    for (codice, vecchio, _), rosso in zip(VELENI, insieme.map(prova, lavori)):
        # un veleno che rompe l'import o la sintassi non prova la regola
        morde = bool(rosso) and not re.search(r"ROSSO: (ModuleNotFound|Import|Syntax|Name)Error", rosso)
        print(f"VELENO {codice} {vecchio[:50]!r}: {rosso[:150] if morde else 'NON ATTACCA ' + rosso[:100]}")
        morsi += morde
    print(f"veleni rossi {morsi}/{len(VELENI)}")
    print(f"VELENI_ROSSI={','.join(sorted({v[0] for v in VELENI}))} veleni={len(VELENI)}")
    return int(morsi != len(VELENI))


def main():
    for v in ("CLAUDE_PLUGIN_ROOT", "ARTURO_CODICE", "ARTURO_RADICE"):
        os.environ.pop(v, None)
    base = Path(tempfile.mkdtemp(prefix="kit-origini-")).resolve()
    try:
        commit_ = origini(base)
        with ProcessPoolExecutor(4) as insieme:  # quasi tutto il tempo va ad aspettare git
            if "--avvelena" in sys.argv:
                return avvelena(insieme, base, commit_)
            rossi = [r for r in insieme.map(prova, [(RADICE / FILE, base, commit_, c) for c in CASI]) if r]
        if "--baseline-ref" in sys.argv:  # la controprova: senza bin/kit.py ogni caso è rosso
            assert len(rossi) == len(CASI), f"baseline non discriminante: rossi {len(rossi)} su {len(CASI)}"
            print(f"BASELINE_DISCRIMINANTE={','.join(CASI)}")
            return 0
        print("\n".join(rossi) or f"kit: {len(CASI)}/{len(CASI)} casi verdi")
        return int(bool(rossi))
    finally:
        shutil.rmtree(str(base), ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
