#!/usr/bin/env python3
"""CT01-CT17: il contatto di chi segnala (10/11/2026) e gli aggiornamenti per email (14/12/2026, #7547).

La persona dà una volta un nome e un'email agli sviluppatori di Arturo, perché la ricontattino sulle sue
segnalazioni. Il contatto parte solo con le segnalazioni del canale arturo, mai con la telemetria. Il server finto
risponde come server/logica.js; il server vero lo provano V62, V63, R18, QC1 e QM1.

CT01 arturo contatto: imposta, mostra, togli e no; il file è leggibile solo dalla persona; chiesto dice se c'è
     una risposta; togli non fa tornare la domanda.
CT02 un'email rotta, un nome troppo lungo o con un a capo non si salvano.
CT03 prepara mette il contatto nella segnalazione pronta e nell'anteprima; invia lo porta al server anche a
     telemetria spenta; la copia locale non lo contiene.
CT04 --senza-contatto: quella segnalazione parte senza.
CT05 un contatto cambiato a mano dopo l'anteprima non parte: niente arriva al server.
CT06 gli eventi della telemetria non portano mai nome né email, mentre la segnalazione sì.
CT07 l'avvio fa la domanda una volta sola; prepara la ripete finché non c'è una risposta, poi tace.
CT08 /setup, /segnala, docs/privacy.md e README raccontano il contatto, e parlano di sviluppatori di Arturo.
CT09 i controlli del client sono quelli del server: regex dell'email e tetti di nome ed email.
CT10 l'avvio chiede degli aggiornamenti una volta sola, anche a chi aveva già risposto sul contatto, col sì o col no;
     senza persona (claude -p) non chiede e non consuma la domanda; dopo una risposta tace.
CT11 il sì agli aggiornamenti porta al server email, nome e consenso 2, col codice nell'header e senza l'id; vale a
     telemetria spenta; non diventa un contatto per le segnalazioni, e il contatto cambiato o rifiutato non lo tocca.
CT12 col server giù il sì resta in sospeso e l'avvio dopo lo rimanda da solo, con lo stesso codice.
CT13 il no toglie subito email e nome dal file, anche col server giù; la cancellazione parte dopo, e alla conferma sparisce
     anche il codice. Un sì mai arrivato si cancella lo stesso.
CT14 togli risponde no a tutte e due le domande e toglie l'iscrizione; un rifiuto del server si dice, con uscita 1.
CT15 ARTURO_TELEMETRIA=log non manda niente; un'email rotta non si salva e non parte.
CT16 arturo lascia dice che l'iscrizione resta, e con --dati-server la toglie; col server giù non dice di averlo fatto.
CT17 i testi raccontano gli aggiornamenti, e la versione del consenso è quella che il server accetta.

Sulla base ogni controllo deve fallire con un AssertionError che comincia con il suo codice. --avvelena: ogni
copia rotta fa rosso il caso suo.
"""
from __future__ import annotations

import argparse
import atexit
import http.server
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from server_locale import ServerLocale  # noqa: E402
from test_sportello_2026_11_04 import Lab  # noqa: E402

NOME, EMAIL = "Persona Prova", "prova@example.com"
NUMERO, CODICE = 9, "0123456789abcdef0123456789abcdef"


class Server:
    """Come server/logica.js: numero, codice e, se c'è, "contatto": "salvato"; agli eventi, accettati."""

    def __init__(self):
        self.richieste = []
        self.guasti = 0  # quante segnalazioni ricevere rispondendo 503: arrivate, ma chi le manda non lo sa (SA11)
        self.iscritti = 200  # la risposta alle rotte degli iscritti: 200, 503 (giù), 400 (rifiuta)
        fuori = self

        class Gestore(http.server.BaseHTTPRequestHandler):
            def do_POST(self):  # noqa: N802
                n = int(self.headers.get("content-length") or 0)
                grezzo = self.rfile.read(n) if n else b""
                try:
                    corpo = json.loads(grezzo or b"{}")
                except ValueError:
                    corpo = {}
                fuori.richieste.append({"percorso": self.path, "corpo": corpo, "grezzo": grezzo.decode("utf-8", "replace"),
                                        "codice": self.headers.get("x-arturo-codice", "")})
                if self.path == "/v1/segnalazioni":
                    dati = {"numero": NUMERO, "email": True, "codice": CODICE}
                    if isinstance(corpo, dict) and corpo.get("contatto"):
                        dati["contatto"] = "salvato"
                    status = 201
                    if fuori.guasti > 0:
                        fuori.guasti -= 1
                        dati, status = {"errore": "guasto"}, 503
                elif self.path.startswith("/v1/iscritti"):
                    status = fuori.iscritti
                    dati = {"iscritto": self.path == "/v1/iscritti"} if status == 200 else {"errore": "prova"}
                else:
                    dati, status = {"accettati": len((corpo or {}).get("eventi") or []), "scartati": 0}, 200
                testo = json.dumps(dati).encode("utf-8")
                self.send_response(status)
                self.send_header("content-type", "application/json")
                self.send_header("content-length", str(len(testo)))
                self.end_headers()
                self.wfile.write(testo)

            def do_GET(self):  # noqa: N802
                self.send_response(404)
                self.send_header("content-length", "0")
                self.end_headers()

            def log_message(self, *_):
                pass

        self.http = ServerLocale(("127.0.0.1", 0), Gestore)
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.http.server_address[1]}"
        atexit.register(self.http.shutdown)

    def segnalazioni(self) -> list:
        return [x["corpo"] for x in self.richieste if x["percorso"] == "/v1/segnalazioni"]


    def iscrizioni(self) -> list:
        return [x for x in self.richieste if x["percorso"].startswith("/v1/iscritti")]


def salva_contatto(lab: Lab, **dati) -> None:
    """Scrive il file come lo scrive arturo contatto: così i casi arrivano al loro controllo anche sulla base."""
    f = lab.claude / "data" / "contatto.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(dati or {"nome": NOME, "email": EMAIL, "data": "2026-11-10", "consenso": 1}), encoding="utf-8")


def test_ct01(repo: Path) -> None:
    lab = Lab(repo)
    r = lab.arturo("contatto", "chiesto")
    assert r.returncode == 3, f"CT01 senza risposta chiesto non esce 3: {r.returncode} {r.stderr!r}"
    r = lab.arturo("contatto", "imposta", "--nome", NOME, "--email", EMAIL)
    assert r.returncode == 0, f"CT01 imposta non salva: {r.returncode} {r.stderr!r}"
    f = lab.claude / "data" / "contatto.json"
    dati = json.loads(f.read_text(encoding="utf-8"))
    assert [dati.get("nome"), dati.get("email"), dati.get("consenso")] == [NOME, EMAIL, 1], f"CT01 il file non è quello atteso: {dati}"
    if os.name != "nt":
        modo = stat.S_IMODE(f.stat().st_mode)
        assert modo == 0o600, f"CT01 il file del contatto è leggibile da altri: {oct(modo)}"
    r = lab.arturo("contatto")
    assert EMAIL in r.stdout and "sviluppatori di Arturo" in r.stdout, f"CT01 mostra non dice il contatto: {r.stdout!r}"
    assert lab.arturo("contatto", "chiesto").returncode == 0, "CT01 con un contatto chiesto non esce 0"
    ferme = [lab.claude / "data" / "segnalazioni" / f"2026-12-23_100000_problema.{x}.json" for x in ("rifiutata", "attesa")]
    ferme[0].parent.mkdir(parents=True, exist_ok=True)
    for ferma in ferme:
        ferma.write_text(json.dumps({"titolo": "x", "contatto": {"nome": "", "email": EMAIL}}), encoding="utf-8")
    lab.arturo("contatto", "togli")
    assert EMAIL not in f.read_text(encoding="utf-8"), "CT01 togli lascia l'email nel file"
    for ferma in ferme:
        assert json.loads(ferma.read_text(encoding="utf-8")) == {"titolo": "x"}, f"CT01 togli lascia l'email in {ferma.name}"
        ferma.unlink()
    assert lab.arturo("contatto", "chiesto").returncode == 0, "CT01 dopo togli la domanda torna"
    altro = Lab(repo)
    altro.arturo("contatto", "no")
    assert altro.arturo("contatto", "chiesto").returncode == 0, "CT01 dopo no la domanda torna"


def test_ct02(repo: Path) -> None:
    lab = Lab(repo)
    for nome, email in [(NOME, "non-una-email"), (NOME, ""), ("x" * 81, EMAIL), ("riga\nnuova", EMAIL),
                        (NOME, "a" * 200 + "@b.it")]:
        r = lab.arturo("contatto", "imposta", "--nome", nome, "--email", email)
        assert r.returncode == 2 and "Errore" in r.stderr, f"CT02 un contatto rotto non è rifiutato: {nome[:12]!r} {email[:20]!r}"
    assert not (lab.claude / "data" / "contatto.json").exists(), "CT02 un contatto rotto resta nel file"
    r = lab.arturo("contatto", "imposta", "--email", EMAIL)
    assert r.returncode == 0, f"CT02 l'email senza nome non si salva: {r.stderr!r}"


def test_ct03(repo: Path) -> None:
    server = Server()
    lab = Lab(repo, server, ARTURO_TELEMETRIA="0")
    salva_contatto(lab)
    r, pronta, percorso = lab.prepara("Non parte.")
    assert pronta.get("contatto") == {"nome": NOME, "email": EMAIL}, f"CT03 la segnalazione pronta non ha il contatto: {pronta}"
    assert "Contatto per gli sviluppatori di Arturo" in r.stdout and EMAIL in r.stdout, \
        f"CT03 l'anteprima non mostra il contatto: {r.stdout[-400:]!r}"
    r = lab.arturo("segnala", "invia", "--canale", "arturo", "--file", percorso)
    assert r.returncode == 0, f"CT03 invia non parte: {r.stderr!r}"
    corpo = (server.segnalazioni() or [{}])[-1]
    assert corpo.get("contatto") == {"nome": NOME, "email": EMAIL}, f"CT03 il contatto non arriva al server: {corpo}"
    assert "installazione" not in corpo, "CT03 il contatto si porta dietro l'id dell'installazione"
    for copia in (lab.claude / "data" / "segnalazioni").glob("*.md"):
        assert EMAIL not in copia.read_text(encoding="utf-8"), "CT03 la copia locale contiene l'email"


def test_ct04(repo: Path) -> None:
    server = Server()
    lab = Lab(repo, server)
    salva_contatto(lab)
    r, pronta, percorso = lab.prepara("Non parte.", "--senza-contatto")
    assert r.returncode == 0, f"CT04 prepara non conosce --senza-contatto: {r.stderr[-200:]!r}"
    assert "contatto" not in pronta and EMAIL not in r.stdout, f"CT04 --senza-contatto lascia il contatto: {pronta}"
    lab.arturo("segnala", "invia", "--canale", "arturo", "--file", percorso)
    assert server.segnalazioni() and "contatto" not in server.segnalazioni()[-1], "CT04 il contatto parte lo stesso"


def test_ct05(repo: Path) -> None:
    server = Server()
    lab = Lab(repo, server)
    salva_contatto(lab)
    _, pronta, percorso = lab.prepara("Non parte.")
    assert "contatto" in pronta, "CT05 la segnalazione pronta non ha il contatto da cambiare"
    pronta["contatto"]["email"] = "altro@example.com"
    Path(percorso).write_text(json.dumps(pronta), encoding="utf-8")
    r = lab.arturo("segnala", "invia", "--canale", "arturo", "--file", percorso)
    assert r.returncode == 2 and not server.segnalazioni(), f"CT05 un contatto cambiato a mano parte: {r.returncode}"


def test_ct06(repo: Path) -> None:
    server = Server()
    lab = Lab(repo, server)
    salva_contatto(lab)
    lab.telemetria("accendi")  # il sì alla domanda di /setup: senza, gli eventi non partono (M29)
    lab.telemetria("registra", "sessione")
    _, _, percorso = lab.prepara("Non parte.")
    lab.arturo("segnala", "invia", "--canale", "arturo", "--file", percorso)
    lab.telemetria("invia")
    eventi = [x["grezzo"] for x in server.richieste if x["percorso"] == "/v1/eventi"]
    assert any(EMAIL in json.dumps(c) for c in server.segnalazioni()), "CT06 la segnalazione non porta il contatto"
    assert eventi, "CT06 la telemetria non ha mandato eventi da controllare"
    assert not any(EMAIL in e or NOME in e for e in eventi), "CT06 gli eventi della telemetria portano il contatto"


def test_ct07(repo: Path) -> None:
    lab = Lab(repo, None, ARTURO_TELEMETRIA="0")
    prima = lab.telemetria("avvio").stdout
    assert "CONTATTO:" in prima and "sviluppatori di Arturo" in prima, f"CT07 l'avvio non fa la domanda: {prima!r}"
    assert "CONTATTO:" not in lab.telemetria("avvio").stdout, "CT07 l'avvio rifà la domanda"
    r, _, _ = lab.prepara("Non parte.")
    assert "CONTATTO:" in r.stdout, "CT07 prepara non ripete la domanda senza risposta"
    lab.arturo("contatto", "no")
    r, _, _ = lab.prepara("Non parte.")
    assert "CONTATTO:" not in r.stdout, "CT07 prepara rifà la domanda dopo il no"


def test_ct08(repo: Path) -> None:
    testi = {nome: (repo / nome).read_text(encoding="utf-8") for nome in
             ("commands/setup.md", "commands/segnala.md", "docs/privacy.md", "README.md")}
    for nome, testo in testi.items():
        assert "arturo contatto" in testo or "contatto" in testo.lower() and nome == "README.md", \
            f"CT08 {nome} non racconta il contatto"
    assert "sviluppatori di Arturo" in testi["docs/privacy.md"] and "contatto" in testi["docs/privacy.md"], \
        "CT08 docs/privacy.md non dice chi vede il contatto"
    assert re.search(r"contatto.{0,400}(12 mesi|ritir)", testi["docs/privacy.md"], re.S | re.I), \
        "CT08 docs/privacy.md non dice quanto resta il contatto"


def test_ct09(repo: Path) -> None:
    logica = (repo / "server" / "logica.js").read_text(encoding="utf-8")
    client = repo / "bin" / "contatto.py"
    assert client.exists() and "validaContatto" in logica, "CT09 manca il controllo del contatto nel client o nel server"
    testo = client.read_text(encoding="utf-8")
    regex = re.search(r'RE_EMAIL = re\.compile\(r"(.+?)"\)', testo)
    assert regex and f"RE_EMAIL = /{regex.group(1)}/" in logica, "CT09 la regex dell'email del client non è quella del server"
    for chiave, costante in (("contattoNome", "NOME_MASSIMO"), ("contattoEmail", "EMAIL_MASSIMO")):
        server = re.search(rf"{chiave}: (\d+)", logica)
        locale = re.search(rf"{costante} = (\d+)", testo)
        assert server and locale and server.group(1) == locale.group(1), f"CT09 il tetto {chiave} non coincide"
    # Le stesse risposte, un indirizzo per volta (23/12/2026, #7775): il client accettava indirizzi che il server scarta.
    buone = ["a@b.it", "anna.rossi+arturo@posta.example.com", "niccolò@caffè.it", "x@xn--caff-8oa.it", "o'neil@a-b.co", "a@1.2.ab"]
    cattive = ["", "a", "a@b", "a@b.c", "<a@b.it>", "a(b)@c.it", 'a"b@c.it', ".a@b.it", "a.@b.it", "a..b@c.it", "a@-b.it",
               "a@b-.it", "a@b..it", "a@b.it.", "a@b.i-t-", "a@b_c.it", "a\u200b@b.it", "a@b\u200b.it", "a\u00ad@b.it", "a@b@c.it",
               "a b@c.it", "a@b.it>", "a" * 65 + "@b.it", "a,b@c.it"]
    codice = ("import json, sys; sys.path.insert(0, sys.argv[1]); import contatto; "
              "print(json.dumps([contatto.email_valida(e) for e in json.loads(sys.argv[2])]))")
    r = subprocess.run([sys.executable, "-c", codice, str(repo / "bin"), json.dumps(buone + cattive)], capture_output=True, text=True, timeout=60)
    attese = [True] * len(buone) + [False] * len(cattive)
    assert r.returncode == 0, f"CT09 il client non controlla come il server: {r.stderr[-200:]}"
    diverse = [e for e, x, y in zip(buone + cattive, json.loads(r.stdout), attese) if x != y]
    assert not diverse, f"CT09 il client giudica male {diverse}"
    if shutil.which("node"):
        js = (f"import({json.dumps((repo / 'server' / 'logica.js').as_uri())}).then(m => "
              "console.log(JSON.stringify(JSON.parse(process.argv[1]).map(e => m.emailValida(e)))))")
        n = subprocess.run(["node", "-e", js, json.dumps(buone + cattive)], capture_output=True, text=True, timeout=60)
        assert n.returncode == 0 and json.loads(n.stdout) == attese, f"CT09 il server risponde diverso: {n.stdout[-300:]}{n.stderr[-200:]}"


DOMANDA = "AGGIORNAMENTI PER EMAIL:"


def file_dati(lab: Lab) -> dict:
    f = lab.claude / "data" / "contatto.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def voce(lab: Lab) -> dict:
    return file_dati(lab).get("aggiornamenti") or {}


def agg(lab: Lab, *argomenti: str, **env):
    return lab.arturo("contatto", "aggiornamenti", *argomenti, **env)


def test_ct10(repo: Path) -> None:
    risposte = {"mai chiesto": None, "col contatto": {"nome": NOME, "email": EMAIL, "data": "2026-11-10", "consenso": 1},
                "col no": {"rifiutato": "2026-11-10", "consenso": 1}, "già avvisato": {"avvisato": "2026-11-10"}}
    for chi, dati in risposte.items():
        lab = Lab(repo, None, ARTURO_TELEMETRIA="0")
        if dati:
            salva_contatto(lab, **dati)
        muto = lab.telemetria("avvio", CLAUDE_CODE_ENTRYPOINT="sdk-cli").stdout
        assert DOMANDA not in muto, f"CT10 {chi}: la domanda esce senza una persona"
        prima = lab.telemetria("avvio", CLAUDE_CODE_ENTRYPOINT="cli").stdout
        assert prima.count(DOMANDA) == 1, f"CT10 {chi}: l'avvio non chiede degli aggiornamenti: {prima!r}"
        assert ("CONTATTO:" in prima) == (chi == "mai chiesto"), f"CT10 {chi}: la domanda sul contatto è sbagliata: {prima!r}"
        assert ("puoi usare la stessa" in prima) == (chi == "col contatto"), f"CT10 {chi}: parla di un'email già data a torto"
        assert DOMANDA not in lab.telemetria("avvio", CLAUDE_CODE_ENTRYPOINT="cli").stdout, f"CT10 {chi}: l'avvio rifà la domanda"
        assert {k: v for k, v in file_dati(lab).items() if k in (dati or {})} == (dati or {}), f"CT10 {chi}: cambia la risposta di prima"
    lab = Lab(repo, None, ARTURO_TELEMETRIA="0")
    assert agg(lab, "chiesto").returncode == 3, "CT10 senza risposta chiesto non esce 3"
    agg(lab, "no")
    assert agg(lab, "chiesto").returncode == 0, "CT10 dopo il no chiesto non esce 0"
    assert DOMANDA not in lab.telemetria("avvio", CLAUDE_CODE_ENTRYPOINT="cli").stdout, "CT10 la domanda torna dopo il no"


def test_ct11(repo: Path) -> None:
    server = Server()
    lab = Lab(repo, server, ARTURO_TELEMETRIA="0")
    r = agg(lab, "si", "--email", EMAIL, "--nome", NOME)
    assert r.returncode == 0 and EMAIL in r.stdout, f"CT11 il sì non passa: {r.stderr[-200:]!r}"
    assert "confermato" in r.stdout and "30 giorni" in r.stdout, f"CT11 il sì non dice della conferma per email: {r.stdout!r}"
    assert len(server.iscrizioni()) == 1, f"CT11 l'iscrizione non arriva una volta: {server.iscrizioni()}"
    x = server.iscrizioni()[0]
    assert x["percorso"] == "/v1/iscritti" and x["corpo"] == {"email": EMAIL, "nome": NOME, "consenso": 2}, \
        f"CT11 al server arriva altro: {x}"
    assert re.fullmatch(r"[0-9a-f]{32}", x["codice"]), f"CT11 il codice non sta nell'header: {x['codice']!r}"
    assert voce(lab).get("server") == "iscritto" and voce(lab).get("codice") == x["codice"], f"CT11 il file: {voce(lab)}"
    if os.name != "nt":
        assert stat.S_IMODE((lab.claude / "data" / "contatto.json").stat().st_mode) == 0o600, "CT11 il codice è leggibile da altri"
    assert lab.arturo("contatto", "chiesto").returncode == 3, "CT11 il sì agli aggiornamenti vale per le segnalazioni"
    _, pronta, _ = lab.prepara("Non parte.")
    assert "contatto" not in pronta, "CT11 l'email degli aggiornamenti parte con le segnalazioni"
    salda = voce(lab)
    lab.arturo("contatto", "imposta", "--email", "altra@example.com")
    assert voce(lab) == salda, "CT11 imposta cambia l'iscrizione"
    lab.arturo("contatto", "no")
    assert voce(lab) == salda and len(server.iscrizioni()) == 1, "CT11 il no alle segnalazioni cambia l'iscrizione"
    altro = Lab(repo, server, ARTURO_TELEMETRIA="0")
    salva_contatto(altro)
    agg(altro, "si")
    assert server.iscrizioni()[-1]["corpo"].get("email") == EMAIL and len(server.iscrizioni()) == 2, \
        "CT11 senza --email non usa quella già data"


def aspetta(condizione) -> bool:
    for _ in range(100):
        if condizione():
            return True
        time.sleep(0.1)
    return False


def test_ct12(repo: Path) -> None:
    server = Server()
    server.iscritti = 503
    lab = Lab(repo, server, ARTURO_TELEMETRIA="0")
    r = agg(lab, "si", "--email", EMAIL)
    assert r.returncode == 0 and "prossima sessione" in r.stdout, f"CT12 col server giù non lo dice: {r.stdout!r} {r.stderr[-200:]!r}"
    assert voce(lab).get("server") == "da-iscrivere", f"CT12 l'iscrizione non resta in sospeso: {voce(lab)}"
    server.iscritti = 200
    lab.telemetria("avvio", CLAUDE_CODE_ENTRYPOINT="cli")
    assert aspetta(lambda: voce(lab).get("server") == "iscritto"), f"CT12 l'avvio non la rimanda: {voce(lab)}"
    assert len({x["codice"] for x in server.iscrizioni()}) == 1, "CT12 il secondo invio ha un codice diverso: sarebbe un doppione"
    quante = len(server.iscrizioni())
    lab.arturo("contatto", "sincronizza")
    assert len(server.iscrizioni()) == quante, "CT12 un'iscrizione già arrivata riparte"


def test_ct13(repo: Path) -> None:
    for arrivata in (True, False):
        server = Server()
        server.iscritti = 200 if arrivata else 503
        lab = Lab(repo, server, ARTURO_TELEMETRIA="0")
        agg(lab, "si", "--email", EMAIL, "--nome", NOME)
        codice = voce(lab).get("codice")
        assert codice, f"CT13 manca il codice per togliersi: {voce(lab)}"
        server.iscritti = 503
        r = agg(lab, "no")
        testo = json.dumps(file_dati(lab))
        assert r.returncode == 0 and EMAIL not in testo and NOME not in testo, f"CT13 il no lascia email o nome nel file: {testo}"
        assert "non sei ancora uscito" in r.stdout and voce(lab).get("codice") == codice, f"CT13 il no non resta in sospeso: {r.stdout!r}"
        server.iscritti = 200
        lab.telemetria("avvio", CLAUDE_CODE_ENTRYPOINT="cli")
        assert aspetta(lambda: "codice" not in voce(lab)), f"CT13 la cancellazione non riparte: {voce(lab)}"
        ultima = server.iscrizioni()[-1]
        assert [ultima["percorso"], ultima["codice"], ultima["corpo"]] == ["/v1/iscritti/togli", codice, {}], f"CT13 {ultima}"
        assert voce(lab).get("stato") == "no", f"CT13 il no non resta: {voce(lab)}"


def test_ct14(repo: Path) -> None:
    server = Server()
    lab = Lab(repo, server, ARTURO_TELEMETRIA="0")
    salva_contatto(lab)
    agg(lab, "si")
    r = lab.arturo("contatto", "togli")
    assert r.returncode == 0 and (server.iscrizioni() or [{}])[-1].get("percorso") == "/v1/iscritti/togli", \
        "CT14 togli lascia la persona iscritta"
    assert EMAIL not in json.dumps(file_dati(lab)), "CT14 togli lascia l'email nel file"
    assert agg(lab, "chiesto").returncode == 0 and lab.arturo("contatto", "chiesto").returncode == 0, "CT14 una domanda torna"
    server.iscritti = 400
    r = agg(lab, "si", "--email", EMAIL)
    assert r.returncode == 1 and "non ha accettato" in r.stdout and "Fatto" not in r.stdout, f"CT14 un rifiuto passa per fatto: {r.stdout!r}"
    r = agg(lab, "no")
    assert r.returncode == 1 and "docs/privacy.md" in r.stdout, f"CT14 la cancellazione rifiutata passa per fatta: {r.stdout!r}"


def test_ct15(repo: Path) -> None:
    server = Server()
    lab = Lab(repo, server, ARTURO_TELEMETRIA="log")
    for email in ("non-una-email", ""):
        r = agg(lab, "si", "--email", email)
        assert r.returncode == 2 and "Niente è stato salvato" in r.stderr and not file_dati(lab), f"CT15 l'email {email!r} si salva"
    r = agg(lab, "si", "--email", EMAIL)
    assert r.returncode == 0 and not server.iscrizioni(), f"CT15 con ARTURO_TELEMETRIA=log parte: {server.iscrizioni()}"
    assert agg(lab, "forse").returncode == 2, "CT15 un comando sconosciuto passa"


def test_ct16(repo: Path) -> None:
    server = Server()
    lab = Lab(repo, server, ARTURO_TELEMETRIA="0")
    prova = lab.dir / "prova_lascia.py"
    prova.write_text(f"import sys\nsys.path.insert(0, {str(repo / 'bin')!r})\nimport lascia\n"
                     "print(lascia.piano([], [], '--dati-server' in sys.argv, lascia.iscritto()))\n"
                     "if '--dati-server' in sys.argv:\n    print('TOLTO', lascia.cancella_dal_server([]))\n", encoding="utf-8")

    def lancia(*argomenti) -> str:
        r = subprocess.run([sys.executable, "-B", str(prova), *argomenti], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env=dict(lab.env, PYTHONIOENCODING="utf-8"), timeout=60)
        return r.stdout + r.stderr

    mai = lancia()
    assert "Sul server restano" in mai and "tua email" not in mai, f"CT16 chi non è iscritto legge di un'email: {mai[-300:]!r}"
    agg(lab, "si", "--email", EMAIL)
    assert "Resta anche la tua email" in lancia(), "CT16 lascia non dice che l'iscrizione resta"
    server.iscritti = 503
    giu = lancia("--dati-server")
    assert "TOLTO False" in giu and "ancora nell'elenco" in giu, f"CT16 col server giù dice di aver finito: {giu[-300:]!r}"
    server.iscritti = 200
    su = lancia("--dati-server")
    assert "tolgo la tua email" in su and "TOLTO True" in su, f"CT16 --dati-server non toglie l'iscrizione: {su[-300:]!r}"
    assert server.iscrizioni()[-1]["percorso"] == "/v1/iscritti/togli", "CT16 la cancellazione non arriva al server"


def test_ct17(repo: Path) -> None:
    for nome in ("commands/setup.md", "docs/privacy.md", "README.md"):
        assert "contatto aggiornamenti no" in (repo / nome).read_text(encoding="utf-8"), f"CT17 {nome} non dice come togliersi"
    privacy = (repo / "docs" / "privacy.md").read_text(encoding="utf-8")
    assert "| Email per gli aggiornamenti |" in privacy, "CT17 la privacy tace sull'elenco"
    # newsletter.py di arturo-admin porta un iscritto nuovo in Ghost solo se la privacy di main nomina tutti e due
    assert "Ghost" in privacy and "Mailgun" in privacy, "CT17 la privacy non dice chi manda gli aggiornamenti"
    assert "copia nascosta" not in privacy, "CT17 la privacy dice ancora che gli aggiornamenti partono da Gmail"
    locale = re.search(r"^CONSENSO_AGGIORNAMENTI = (\d+)", (repo / "bin" / "contatto.py").read_text(encoding="utf-8")
                       if (repo / "bin" / "contatto.py").exists() else "", re.M)
    remoto = re.search(r"CONSENSO_AGGIORNAMENTI = (\d+)", (repo / "server" / "logica.js").read_text(encoding="utf-8"))
    assert locale and remoto and int(locale.group(1)) >= int(remoto.group(1)), "CT17 il server rifiuta il consenso del client"


# Il veleno (caso, file, testo giusto, testo rotto): la copia rotta deve far rosso il suo caso.
VELENI = [
    ("CT03", "bin/segnala.py", '            dati_server["contatto"] = contatto', "            pass"),
    ("CT05", "bin/segnala.py", '        campi["contatto"] = dati["contatto"]', "        pass"),
    ("CT07", "bin/telemetria.py", "            domanda = _contatto.riga_avvio()", '            domanda = ""'),
    ("CT10", "bin/contatto.py", "    if not aggiornamenti() and not isinstance(dati", "    if not chiesto() and not isinstance(dati"),
    ("CT11", "bin/contatto.py", 'for k in ("aggiornamenti", "avvisato_aggiornamenti") if k in dati', "for k in ()"),
    ("CT12", "bin/contatto.py", "            _sincronizza_in_background()\n", "            pass\n"),
    ("CT13", "bin/contatto.py", '            voce.update(codice=prima["codice"], server="da-togliere")', "            pass"),
    ("CT14", "bin/contatto.py", "    esito = aggiornamenti_no()\n    return nome", '    esito = "fatto"\n    return nome'),
    ("CT15", "bin/contatto.py", "    if telemetria.modo_log():", "    if False:"),
    ("CT16", "bin/lascia.py", '        if contatto.aggiornamenti_no() != "fatto":', "        if False:"),
]


def avvelena(repo: Path) -> int:
    esiti = []
    for caso, rel, giusto, rotto in VELENI:
        with tempfile.TemporaryDirectory() as tmp:
            copia = Path(tmp) / "repo"
            shutil.copytree(repo, copia, ignore=shutil.ignore_patterns(".git", "__pycache__", "node_modules"))
            testo = (copia / rel).read_text(encoding="utf-8")
            assert testo.count(giusto) == 1, f"veleno {caso}: il testo da rompere non c'è più in {rel}"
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
            print(f"VELENO {caso} NON ATTACCA ({rel}): il caso resta verde")
            return 1
    print(f"VELENI_ROSSI={','.join(esiti)} veleni={len(VELENI)}")
    return 0 if len(esiti) == len(VELENI) else 1


TESTS = {"CT01": test_ct01, "CT02": test_ct02, "CT03": test_ct03, "CT04": test_ct04, "CT05": test_ct05,
         "CT06": test_ct06, "CT07": test_ct07, "CT08": test_ct08, "CT09": test_ct09, "CT10": test_ct10, "CT11": test_ct11, "CT12": test_ct12,
         "CT13": test_ct13, "CT14": test_ct14, "CT15": test_ct15, "CT16": test_ct16, "CT17": test_ct17}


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
