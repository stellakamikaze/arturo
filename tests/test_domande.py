#!/usr/bin/env python3
"""DO01-DO10: il riquadro delle domande rimaste senza risposta, e il nome legato all'installazione (22/12/2026, #7749).

DO01 prima di /setup non c'è niente da chiedere; dopo, le domande aperte sono quelle senza risposta, e una risposta data
     altrove (`arturo contatto`, `arturo telemetria`) le chiude.
DO02 la domanda sui dati d'uso ha il testo del caso della persona: mai risposto, sì dedotto, sì a una promessa di prima. Il
     no ai soli dati nuovi si registra e lascia accesi gli altri; per chi non aveva un sì scritto il no spegne tutto.
DO03 "più tardi" vale 7 giorni; "non mostrarlo più" resta, e ferma anche le domande dell'avvio; `mostra` lo riaccende.
     Nessuna delle due scelte risponde a una domanda.
DO04 chi sei si chiede solo coi dati d'uso accesi e un sì scritto. Il sì porta al server id, email, nome e consenso 3, e non
     vale come contatto né come iscrizione. Il file sta accanto all'id e lo legge solo la persona.
DO05 col server giù il sì resta in sospeso, e l'avvio dopo lo rimanda.
DO06 `persona no`, `contatto togli` e `telemetria spegni` tolgono nome ed email dal file e dal server.
DO07 `telemetria dimentica` cancella anche il nome, e l'id nuovo nasce senza.
DO08 ARTURO_TELEMETRIA=log non manda il nome; un'email rotta non si salva; un comando storto esce con 2.
DO09 `arturo lascia --dati-server` toglie il nome, e se il server non risponde lo dice.
DO10 la privacy e il README raccontano il riquadro e il nome, e il consenso è quello che il server accetta.

Sulla base ogni controllo deve fallire con un AssertionError che comincia con il suo codice. --avvelena: ogni
copia rotta fa rosso il caso suo.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_contatto_2026_11_10 import EMAIL, NOME, Server, aspetta  # noqa: E402
from test_sportello_2026_11_04 import Lab  # noqa: E402

VIVO = {"CLAUDE_CODE_ENTRYPOINT": "cli"}
OGGI = "2026-12-22"


class ServerPersona(Server):
    """Il server di test_contatto, con le rotte del nome: 200 e `collegata`, oppure lo status in `persona`."""

    def __init__(self):
        super().__init__()
        self.persona = 200
        fuori, padre = self, self.http.RequestHandlerClass

        class Gestore(padre):
            def do_POST(self):  # noqa: N802
                if not self.path.startswith("/v1/persona") and self.path != "/v1/dimentica":
                    return padre.do_POST(self)
                corpo = json.loads(self.rfile.read(int(self.headers.get("content-length") or 0)) or b"{}")
                fuori.richieste.append({"percorso": self.path, "corpo": corpo})
                dati = {"eventi": 0, "segnalazioni": 0} if self.path == "/v1/dimentica" else {"collegata": self.path == "/v1/persona"}
                testo = json.dumps(dati).encode("utf-8")
                self.send_response(fuori.persona)
                self.send_header("content-type", "application/json")
                self.send_header("content-length", str(len(testo)))
                self.end_headers()
                self.wfile.write(testo)

        self.http.RequestHandlerClass = Gestore

    def persone(self) -> list:
        return [(x["percorso"], x["corpo"]) for x in self.richieste if x["percorso"].startswith("/v1/persona")]


def lab_dopo_setup(repo: Path, server=None, stato: dict | None = None, **env) -> Lab:
    lab = Lab(repo, server, **{"ARTURO_OGGI": OGGI, **env})
    (lab.claude / "data").mkdir(exist_ok=True)
    (lab.claude / "data" / "setup-fatto").write_text("2026-12-01\n", encoding="utf-8")
    if stato is not None:
        scrivi_stato(lab, stato)
    return lab


def scrivi_stato(lab: Lab, stato: dict) -> None:
    f = lab.claude / "session-env" / "telemetria.json"
    f.parent.mkdir(exist_ok=True)
    f.write_text(json.dumps(stato), encoding="utf-8")


def leggi_stato(lab: Lab) -> dict:
    return json.loads((lab.claude / "session-env" / "telemetria.json").read_text(encoding="utf-8"))


def vista(lab: Lab, caso: str, **env) -> dict:
    r = lab.arturo("domande", "--json", **env)
    assert r.returncode == 0 and r.stdout.startswith("{"), f"{caso} arturo domande --json non risponde: {r.stdout[-200:]!r} {r.stderr[-300:]!r}"
    return json.loads(r.stdout)


def ids(v: dict) -> list:
    return [d["id"] for d in v["domande"]]


def persona(lab: Lab) -> dict:
    f = lab.claude / "session-env" / "persona.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


ACCESI = {"risposta": "2026-12-20 accendi", "promessa_accettata": 14, "id": "1b2c3d4e-aaaa-bbbb-cccc-000000000001"}


def test_do01(repo: Path) -> None:
    nuovo = vista(Lab(repo), "DO01")
    assert nuovo["mostra"] is False and nuovo["domande"] == [], f"DO01 chiede prima di /setup: {nuovo}"
    lab = lab_dopo_setup(repo, stato=ACCESI)
    v = vista(lab, "DO01")
    assert v["mostra"] is True and ids(v) == ["contatto", "aggiornamenti", "persona"], f"DO01 le domande aperte non tornano: {ids(v)}"
    assert all(d["titolo"] and d["testo"] and d["email"] is True for d in v["domande"]), f"DO01 una domanda senza testo: {v}"
    testo = lab.arturo("contatto", "testo").stdout.strip()
    assert v["domande"][0]["testo"] == testo, "DO01 il riquadro non mostra le parole di arturo contatto testo"
    lab.arturo("contatto", "no")
    assert ids(vista(lab, "DO01")) == ["aggiornamenti", "persona"], "DO01 una risposta data altrove non chiude la domanda"
    lab.arturo("contatto", "imposta", "--email", EMAIL)
    assert vista(lab, "DO01")["email"] == EMAIL, "DO01 non propone l'email già data"
    for nome in ("aggiornamenti", "persona"):
        r = lab.arturo("domande", "rispondi", nome, "no")
        assert r.returncode == 0, f"DO01 il no a {nome} non passa: {r.stderr!r}"
    v = vista(lab, "DO01")
    assert v["mostra"] is False and not v["domande"], f"DO01 il riquadro resta senza domande: {v}"


def test_do02(repo: Path) -> None:
    casi = (({"id": ACCESI["id"], "risposta_cercata": True}, "Se dici no, Arturo funziona lo stesso", "spenta"),
            ({"risposta": "2026-12-20 dedotta da data/setup-fatto", "risposta_cercata": True}, "Arturo non manda più dati d'uso", "spenta"),
            ({"risposta": "2026-11-20 accendi", "promessa_accettata": 13}, "solo i dati di prima", "accesa"))
    for stato, frase, dopo_il_no in casi:
        lab = lab_dopo_setup(repo, stato=stato)
        v = vista(lab, "DO02")
        assert ids(v)[0] == "dati" and frase in v["domande"][0]["testo"], f"DO02 il testo non è quello del caso {stato}: {v['domande'][0]}"
        assert v["domande"][0]["email"] is False, "DO02 la domanda sui dati chiede un'email"
        lab.arturo("domande", "rispondi", "dati", "no")
        assert "dati" not in ids(vista(lab, "DO02")), f"DO02 il no ai dati non resta: {leggi_stato(lab)}"
        assert dopo_il_no in lab.arturo("telemetria", "stato").stdout, f"DO02 dopo il no la telemetria non è {dopo_il_no}"
        assert leggi_stato(lab).get("promessa_accettata") != 14, "DO02 un no vale come sì ai dati nuovi"
        lab.arturo("telemetria", "accendi")
        assert leggi_stato(lab).get("promessa_accettata") == 14 and "nuovi_no" not in leggi_stato(lab), "DO02 il sì dopo un no non passa"
    lab = lab_dopo_setup(repo, stato=casi[2][0])
    lab.arturo("domande", "rispondi", "dati", "no")
    avvio = lab.telemetria("avvio", **VIVO).stdout
    assert "Li può mandare?" not in avvio, f"DO02 l'avvio rifà la domanda dopo un no: {avvio[:400]!r}"
    spenti = lab_dopo_setup(repo, stato=dict(casi[0][0]), DO_NOT_TRACK="1")
    assert ids(vista(spenti, "DO02")) == ["contatto", "aggiornamenti"], "DO02 con DO_NOT_TRACK chiede ancora dei dati d'uso"


def test_do03(repo: Path) -> None:
    senza_si = {"risposta": "2026-12-20 dedotta da data/setup-fatto", "risposta_cercata": True}
    lab = lab_dopo_setup(repo, stato=senza_si)
    prima = ids(vista(lab, "DO03"))
    assert lab.arturo("domande", "dopo").returncode == 0, "DO03 più tardi non passa"
    for giorno, atteso in ((OGGI, False), ("2026-12-28", False), ("2026-12-29", True)):
        assert vista(lab, "DO03", ARTURO_OGGI=giorno)["mostra"] is atteso, f"DO03 dopo più tardi, il {giorno} mostra non è {atteso}"
    assert lab.arturo("domande", "mai").returncode == 0, "DO03 non mostrarlo più non passa"
    v = vista(lab, "DO03", ARTURO_OGGI="2028-01-01")
    assert v["mostra"] is False and ids(v) == prima, f"DO03 mai non resta, o risponde al posto della persona: {v}"
    assert leggi_stato(lab)["risposta"] == senza_si["risposta"], "DO03 togliere il riquadro cambia la risposta sui dati"
    avvio = lab.telemetria("avvio", **VIVO).stdout
    assert "Li può mandare?" not in avvio and "CONTATTO:" not in avvio and "AGGIORNAMENTI PER EMAIL:" not in avvio, \
        f"DO03 l'avvio rifà le domande di chi ha tolto il riquadro: {avvio[:400]!r}"
    lab.arturo("domande", "mostra")
    assert vista(lab, "DO03")["mostra"] is True, "DO03 mostra non lo riaccende"
    altro = lab_dopo_setup(repo, stato=senza_si).telemetria("avvio", **VIVO).stdout
    assert "Li può mandare?" in altro and "CONTATTO:" in altro, "DO03 senza la scelta l'avvio non chiede più"


def test_do04(repo: Path) -> None:
    server = ServerPersona()
    fermo = lab_dopo_setup(repo, server, stato={"risposta": "2026-12-20 dedotta da data/setup-fatto", "risposta_cercata": True})
    assert "persona" not in ids(vista(fermo, "DO04")), "DO04 chiede chi sei a chi non ha detto sì ai dati d'uso"
    r = fermo.arturo("persona", "si", "--email", EMAIL)
    assert r.returncode == 2 and not persona(fermo) and not server.persone(), f"DO04 il nome parte senza dati d'uso: {r.stdout!r}"
    lab = lab_dopo_setup(repo, server, stato=ACCESI)
    r = lab.arturo("domande", "rispondi", "persona", "si", "--email", EMAIL, "--nome", NOME)
    assert r.returncode == 0 and "Fatto" in r.stdout, f"DO04 il sì non passa: {r.stdout!r} {r.stderr[-300:]!r}"
    assert server.persone() == [("/v1/persona", {"installazione": ACCESI["id"], "email": EMAIL, "nome": NOME, "consenso": 3})], \
        f"DO04 al server arriva altro: {server.persone()}"
    v = vista(lab, "DO04")
    assert ids(v) == ["contatto", "aggiornamenti"], f"DO04 un sì a chi sei risponde anche ad altro: {ids(v)}"
    f = lab.claude / "session-env" / "persona.json"
    assert os.name == "nt" or stat.S_IMODE(f.stat().st_mode) == 0o600, "DO04 persona.json lo leggono anche altri"
    assert EMAIL in lab.arturo("persona").stdout, "DO04 arturo persona non dice cosa si sa"
    eventi = json.dumps([x["corpo"] for x in server.richieste if x["percorso"] == "/v1/eventi"])
    assert EMAIL not in eventi, "DO04 l'email viaggia con gli eventi"


def test_do05(repo: Path) -> None:
    server = ServerPersona()
    server.persona = 503
    lab = lab_dopo_setup(repo, server, stato=dict(ACCESI, avviso_promessa=14, ultimo_tentativo=9999999999))
    r = lab.arturo("persona", "si", "--email", EMAIL)
    assert r.returncode == 0 and "prossima sessione" in r.stdout and persona(lab).get("server") == "da-mandare", \
        f"DO05 col server giù il sì non resta in sospeso: {r.stdout!r} {persona(lab)}"
    server.persona = 200
    lab.telemetria("avvio", **VIVO)
    assert aspetta(lambda: persona(lab).get("server") == "mandato"), f"DO05 l'avvio non lo rimanda: {persona(lab)}"


def test_do06(repo: Path) -> None:
    for comando in (("persona", "no"), ("contatto", "togli"), ("telemetria", "spegni")):
        server = ServerPersona()
        lab = lab_dopo_setup(repo, server, stato=ACCESI)
        lab.arturo("persona", "si", "--email", EMAIL, "--nome", NOME)
        r = lab.arturo(*comando)
        assert r.returncode == 0, f"DO06 {comando} non riesce: {r.stderr[-300:]!r}"
        testo = json.dumps(persona(lab))
        assert persona(lab).get("stato") == "no" and EMAIL not in testo and NOME not in testo, f"DO06 {comando} lascia il nome nel file: {testo}"
        assert aspetta(lambda: server.persone()[-1] == ("/v1/persona/togli", {"installazione": ACCESI["id"]})), \
            f"DO06 {comando} non lo toglie dal server: {server.persone()}"
        assert aspetta(lambda: "id" not in persona(lab)), f"DO06 {comando}: la cancellazione non si chiude: {persona(lab)}"
    lab = lab_dopo_setup(repo, ServerPersona(), stato=ACCESI)
    lab.arturo("telemetria", "spegni")
    lab.arturo("telemetria", "accendi")
    assert "persona" in ids(vista(lab, "DO06")), "DO06 spegnere la telemetria risponde a una domanda mai fatta"


def test_do07(repo: Path) -> None:
    server = ServerPersona()
    lab = lab_dopo_setup(repo, server, stato=ACCESI)
    lab.arturo("persona", "si", "--email", EMAIL)
    r = lab.arturo("telemetria", "dimentica")
    assert r.returncode == 0 and persona(lab).get("stato") == "no" and EMAIL not in json.dumps(persona(lab)), \
        f"DO07 dimentica lascia il nome: {r.stdout!r} {persona(lab)}"
    quante = len(server.persone())
    lab.telemetria("avvio", **VIVO)
    lab.arturo("persona", "sincronizza")
    assert len(server.persone()) == quante and "persona" not in ids(vista(lab, "DO07")), "DO07 dopo dimentica il nome torna o si richiede"


def test_do08(repo: Path) -> None:
    server = ServerPersona()
    lab = lab_dopo_setup(repo, server, stato=ACCESI, ARTURO_TELEMETRIA="log")
    r = lab.arturo("persona", "si", "--email", EMAIL)
    assert r.returncode == 0 and not server.persone(), f"DO08 con ARTURO_TELEMETRIA=log parte: {server.persone()}"
    lab = lab_dopo_setup(repo, server, stato=ACCESI)
    for storto in (("persona", "si", "--email", "storta"), ("persona", "si"), ("persona", "forse"), ("domande", "forse"),
                   ("domande", "rispondi", "persona"), ("domande", "rispondi", "inventata", "si"),
                   ("domande", "rispondi", "dati", "si", "--email", EMAIL), ("domande", "rispondi", "persona", "no", "--email", EMAIL)):
        assert lab.arturo(*storto).returncode == 2, f"DO08 {storto} passa"
    assert not persona(lab) and not server.persone(), "DO08 un comando storto ha salvato qualcosa"


def test_do09(repo: Path) -> None:
    server = ServerPersona()
    lab = lab_dopo_setup(repo, server, stato=ACCESI)
    lab.arturo("persona", "si", "--email", EMAIL)
    prova = lab.dir / "prova_lascia.py"
    prova.write_text(f"import sys\nsys.path.insert(0, {str(repo / 'bin')!r})\nimport lascia\nprint('TOLTO', lascia.cancella_dal_server([]))\n",
                     encoding="utf-8")

    def lancia() -> str:
        r = subprocess.run([sys.executable, "-B", str(prova)], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           env=dict(lab.env, PYTHONIOENCODING="utf-8"), timeout=60)
        return r.stdout + r.stderr

    server.persona = 503
    giu = lancia()
    assert "TOLTO False" in giu and "ancora sul server" in giu, f"DO09 col server giù dice di aver finito: {giu[-300:]!r}"
    server.persona = 200
    assert "TOLTO True" in lancia() and "id" not in persona(lab), f"DO09 lascia non toglie il nome: {persona(lab)}"


def test_do10(repo: Path) -> None:
    privacy = (repo / "docs" / "privacy.md").read_text(encoding="utf-8")
    for frase in ("arturo persona no", "arturo domande mai", "| Nome legato all'installazione"):
        assert frase in privacy, f"DO10 la privacy non dice: {frase}"
    assert "arturo persona no" in (repo / "README.md").read_text(encoding="utf-8"), "DO10 il README tace sul nome legato all'installazione"
    locale = re.search(r"^CONSENSO = (\d+)", (repo / "bin" / "persona.py").read_text(encoding="utf-8"), re.M)
    remoto = re.search(r"CONSENSO_PERSONA = (\d+)", (repo / "server" / "logica.js").read_text(encoding="utf-8"))
    assert locale and remoto and int(locale.group(1)) >= int(remoto.group(1)), "DO10 il server rifiuta il consenso del client"


# Il veleno (caso, file, testo giusto, testo rotto): la copia rotta deve far rosso il suo caso.
VELENI = [
    ("DO01", "bin/domande.py", "    if not _setup_fatto():\n        return []\n", ""),
    ("DO02", "bin/domande.py", 'no = "nuovi-no" if telemetria.risposta_setup() is not None else "spegni"', 'no = "spegni"'),
    ("DO03", "bin/telemetria.py", "            mai = _contatto.mai_piu()\n", ""),
    ("DO04", "bin/persona.py", "    if not attivabile():\n        return SPENTI, \"\"\n", ""),
    ("DO05", "bin/telemetria.py", "            _persona.riprendi()\n", ""),
    ("DO06", "bin/telemetria.py", "            persona.togli_se_dato()", "            pass"),
    ("DO07", "bin/telemetria.py", "        persona.dimenticata()\n", ""),
    ("DO08", "bin/persona.py", "    if telemetria.modo_log():", "    if False:"),
    ("DO09", "bin/lascia.py", '        if persona.togli() != "fatto":', "        if False:"),
]


def un_veleno(repo: Path, voce: tuple) -> str:
    caso, rel, giusto, rotto = voce
    with tempfile.TemporaryDirectory() as tmp:
        copia = Path(tmp) / "repo"
        shutil.copytree(repo, copia, ignore=shutil.ignore_patterns(".git", ".claude", "__pycache__", "node_modules"))
        testo = (copia / rel).read_text(encoding="utf-8")
        assert testo.count(giusto) == 1, f"veleno {caso}: il testo da rompere non c'è più in {rel}"
        (copia / rel).write_text(testo.replace(giusto, rotto), encoding="utf-8")
        try:
            TESTS[caso](copia)
        except AssertionError as e:
            return f"VELENO {caso} ROSSO: {str(e)[:120]}" if str(e).startswith(caso) else f"VELENO {caso} NON ATTACCA ({rel}): {e}"
        return f"VELENO {caso} NON ATTACCA ({rel}): il caso resta verde"


def avvelena(repo: Path) -> int:
    with ThreadPoolExecutor(4) as gruppo:
        esiti = list(gruppo.map(lambda v: un_veleno(repo, v), VELENI))
    print("\n".join(esiti))
    rossi = [v[0] for v, e in zip(VELENI, esiti) if " ROSSO: " in e]
    print(f"VELENI_ROSSI={','.join(rossi)} veleni={len(VELENI)}")
    return 0 if len(rossi) == len(VELENI) else 1


TESTS = {"DO01": test_do01, "DO02": test_do02, "DO03": test_do03, "DO04": test_do04, "DO05": test_do05, "DO06": test_do06,
         "DO07": test_do07, "DO08": test_do08, "DO09": test_do09, "DO10": test_do10}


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
                altro.append(f"{nome}: verde")
            except AssertionError as e:
                (rossi if str(e).startswith(nome) else altro).append(f"{nome}: {e}")
            except Exception as e:  # noqa: BLE001
                altro.append(f"{nome}: {type(e).__name__} {e}")
        assert not altro, "baseline non discriminante: ogni controllo deve fallire col suo codice.\n" + "\n".join(altro)
        print(f"BASELINE_DISCRIMINANTE={','.join(r.split(':')[0] for r in rossi)}")
        return 0
    for test in scelti.values():
        test(repo)
    print(f"PASS {','.join(scelti)} controlli={len(scelti)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
