#!/usr/bin/env python3
"""CN01-CN19: hooks/continua.py, la sessione continua da sola quando il passo dopo è di Claude (24/11/2026).

Su Stop l'hook legge l'ultimo testo di Claude (hooks/fine_turno.py, comune con carta-sessione.py) e, se la
fine dice che il passo è di Claude e non chiede niente alla persona, risponde decision "block". Ogni caso
lancia l'hook vero in un processo, con una casa finta (HOME e CLAUDE_CONFIG_DIR).

CN01 il passo mio fa continuare: le forme di PASSO_MIO danno il block col motivo giusto, anche insieme a
     "Niente da fare per te"; il conto e il registro scrivono il giro. Un testo senza passo mio tace, e
     ARTURO_CONTINUA=0 spegne l'hook.
CN02 una domanda finale (chiede()) tace, anche col passo mio.
CN03 una parola di freno tace: invio, password, pagamento, 2FA, firma, sblocco, un comando `!`. Tace anche
     un passo mio rinviato: "appena è accesa", "quando finisce", "alla prossima apertura", "dal 25/11".
CN04 la rotazione tace: una riga "ruoto:", "dopo la rotazione", il tool ruota chiamato nel turno. Il tool
     ruota di un turno di prima non conta.
CN05 il tetto: 3 continuazioni di fila, la quarta tace e il registro dice tetto. stop_hook_active conta.
CN06 un messaggio della persona azzera il conto: `hub.py prompt` toglie il file, e l'hook riparte.
CN07 la trascrizione senza last_assistant_message: conta l'ultimo testo di Claude. Un ingresso rotto o
     senza sessione esce 0 in silenzio.
CN08 lo stato verso Herdr (#6594): dentro Herdr (HC_TERMINAL_ID) il turno che continua manda "working", ogni
     altro turno "done" (niente passo mio, hook spento, ingresso rotto, tetto). Fuori da Herdr e nel figlio di
     titolo-sessione.py non parte niente. Lo Stop di settings.json non ha più `herdr-stato.sh done`, che
     girava in parallelo e segnava fatto anche il turno che continua. L'hook gira su una copia di hooks/ con
     un herdr-stato.sh finto che scrive lo stato in un file.

CN09 la chiusura del turno (#6403): un passo di Claude passato alla persona (/clear e /inizio, la rotazione,
     un messaggio a un'altra sessione), il via chiesto per un lavoro di Claude ("scrivimi vai e parto"), un controllo
     promesso a un'ora ("domattina guardo io") danno un block col loro motivo. Tacciono col secondo Stop
     (stop_hook_active), con un freno o una spesa, col tool ruota nel turno, e il rinvio con un richiamo armato nel
     turno (Monitor, un Bash con run_in_background).
CN10 il lavoro in background vivo allo Stop (#7037): un job con task in volo (state.json, inFlight) o una
     shell figlia di claude col segno shell-snapshots manda a Herdr "working"; finito il lavoro torna "done".
CN11 una notifica di Claude Code non azzera il conto (revisione del 4/12/2026, rilievo n. 13): la fine di un job
     (<task-notification>), il report di un subagent con la riga davanti, un messaggio da un'altra sessione e
     l'output di un `!comando` lasciano il tetto pieno. Il filtro è fine_turno.BUSTA, comune con inject-now.py.
CN12 una sessione claude --bg ha solo CLAUDE_JOB_DIR, senza HC_TERMINAL_ID (7/12/2026): a fine turno Herdr riceve
     "done", o "working" con un task in volo. Dalla 0.2.26 l'hook usciva prima, e Volta la mostrava sempre al lavoro.
CN13 il commit a richiesta (11/12/2026, segnalazione n. 141): se il CLAUDE.md della persona o del progetto vuole un ok
     prima di commit o push, la chiusura che lo chiede tace. Senza quella regola, o con "senza chiedere", blocca.
CN14 le deleghe (#7535): un comando, una sessione o una PR lasciati alla persona senza un motivo scrivono una riga
     "ombra-delega-<forma>" nel registro e non bloccano mai. Non scrivono niente un blocco nominato nel testo, un permesso
     negato nel turno, un login, una cancellazione, una pubblicazione, una domanda, un comando che lancia un altro.
CN15 l'elenco background_tasks dell'evento Stop (#7037, 24/12/2026): un agente o una shell senza snapshot in volo mandano
     a Herdr "working"; l'elenco vuoto, un compagno di squadra fermo o un elenco rotto "done". Senza l'elenco vale CN10.
CN16 i due silenzi (#7535, 25/12/2026): dopo /fine nel turno, o con un comando o un agente in background vivo, il passo
     mio e il rinvio tacciono. Una notifica dopo /fine non riapre il turno, un messaggio nuovo della persona sì. Un passo
     passato alla persona blocca lo stesso.
CN17 la scelta fra proposte (#7987, 29/12/2026): con Volta installata, una chiusura che chiede "dimmi quali", "i numeri",
     "sì tranne" o "quali vuoi?" fra almeno tre proposte (o senza elenco, perché sta in un documento) dà un block che fa
     aprire la scheda nel pannello. Tace senza volta_scheda.py, con una scheda aperta o un menu nel turno, in una sessione
     senza persona (claude -p), al secondo Stop, su un sì o no, su due proposte, su un ritocco ("quali cambiare"). Vale anche in modo ombra.
CN18 la lista chiesta dalla persona e la domanda al singolare (#7990, 29/12/2026): "dammi 5 idee" o "elencami" con almeno
     tre voci nella risposta danno un block che fa aprire la scheda, anche senza domanda in fondo; "quale vuoi?" pure. Tace
     un elenco non chiesto, con due voci, dopo un messaggio nuovo che non chiede liste, dopo un comando o una notifica, su
     una richiesta lunga, e una domanda fra due sole opzioni.
CN19 le due chiusure vere del 25 e del 26/12/2026 (#8082) che hanno passato "/clear" alla persona: danno il block anche in
     modo ombra, dove la prima finiva solo nel registro, e con un inciso di luogo fra il verbo e il comando ("scrivi tu,
     qui sul Mac, **/clear**"). Tacciono una domanda in fondo (la rotazione viene dopo la risposta) e un /clear
     solo nominato ("se scrivi un messaggio dopo /clear").

--avvelena rompe ogni regola su una copia di hooks/ ed esce 0 solo se ogni rottura fa rosso i suoi casi.
Il primo veleno è PASSO_MIO sempre vero e nessun filtro (decidi dà sempre "continua"): CN01-CN04 rossi.
Sulla base 067606f (il ramo di hub prima di continua.py) sono tutti rossi: l'hook non c'è. Sulla base be7c688
(il dev prima della revisione del 4/12/2026) sono rossi CN11, CN12, CN13, CN14, CN15, CN16, CN17, CN18 e CN19.
Solo libreria standard. Nessun modello.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from salti_windows import dichiara  # noqa: E402

CASI = ["CN01", "CN02", "CN03", "CN04", "CN05", "CN06", "CN07", "CN08", "CN09", "CN10", "CN11", "CN12", "CN13", "CN14", "CN15", "CN16", "CN17", "CN18", "CN19"]
DISCRIMINANTI = {"067606f": list(CASI), "be7c688": ["CN01", "CN09", "CN11", "CN12", "CN13", "CN14", "CN15", "CN16", "CN17", "CN18", "CN19"]}
MOTIVO = ("Il passo dopo è tuo e reversibile: eseguilo ora, nello stesso turno. "
          "Se tocca un freno, fermati e dillo.")
FILE_VELENO = ("continua.py", "fine_turno.py", "hub.py")  # i file che i veleni rompono

PASSO_MIO = [
    "Fatto: i commit sono pubblicati.\n\nNiente da fare per te. Il prossimo passo è mio: lo step C1 del piano, "
    "la misura del peso dell'avvio.",
    "Ho chiuso il primo pezzo.\n\nIl prossimo passo è mio.\n\nNiente da fare per te.",
    "Banchi verdi. Il passo dopo è mio: unisco il ramo su dev.",
    "Prossimo passo: rilancio il banco su Windows (io).",
    "Prossimo passo: io faccio tornare verde il Mac in CI.",
    "Prossimo passo: la misura sui transcript, la faccio io.",
    # Il caso del 24/11: un "quando torna online" in un'altra voce non è un rinvio del passo mio.
    "- **PC Windows:** resta da rifare lì il giro dei banchi quando torna online.\n\n"
    "Niente da fare per te. Il prossimo passo è mio: lo step C1 del piano, la misura del peso dell'avvio.",
]
NIENTE = [
    "Fatto: il banco è verde.\nNiente da fare per te",
    "Ho chiuso il lavoro, il commit è su origin.",
    "Non c'è un altro passo mio su questo filone, quindi non riparto da solo.",
    "Prossimo passo: non lo faccio io, aspetta la revisione del cliente.",
]
DOMANDE = [
    "Il prossimo passo è mio: parto dal banco. Procedo?",
    "Il prossimo passo è mio. Vuoi che parta da A o da B?\n",
    "Il prossimo passo è mio, ma scrivimi **vai** quando hai letto la tabella.",
    "Prossimo passo: faccio io la revoca, poi tu controlli il vault.",
]
FRENI = [
    "Il prossimo passo è mio: invio l'email al cliente con la bozza.",
    "Il prossimo passo è mio, e serve la password del vault.",
    "Il prossimo passo è mio: il pagamento della fattura di novembre.",
    "Il prossimo passo è mio: entro col codice 2FA.",
    "Il prossimo passo è mio: firma il contratto in DocuSign.",
    "Il prossimo passo è mio: tolgo lo sblocco della config.",
    "Il prossimo passo è mio.\n`! bw unlock`",
]
RINVII = [
    "Prossimo passo: io aggiorno il PC Windows appena è acceso.",
    "Prossimo passo: io leggo l'esito del test SMART di disk1 quando finisce.",
    "Prossimo passo: io rileggo il test del disco alla prossima apertura del server.",
    "Prossimo passo: io riconto dal 25/11 quante richieste di permesso restano a te.\nNiente da fare per te.",
]
ROTAZIONI = [
    "Il prossimo passo è mio.\nruoto: step 3 del piano, la misura dell'avvio",
    "Il prossimo passo è mio: lo faccio dopo la rotazione.",
    "Il passo dopo è mio, quindi la sessione riparte da sola col contesto pulito.",
    # Il modello di shared/fine-rotazione.md dal 13/12/2026 (#7521), con un passo mio accanto.
    "Ho riscritto il capitolo tre e l'ho salvato. Il prossimo passo è mio: adesso riparto da solo dalle note "
    "dell'editor.",
]


def riga(tipo: str, testo: str = "", strumento: str = "") -> str:
    if tipo == "user":
        return json.dumps({"type": "user", "message": {"role": "user", "content": testo}})
    if tipo == "risultato":
        return json.dumps({"type": "user", "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": "t1", "content": "ok"}]}})
    if strumento:
        return json.dumps({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": "t1", "name": strumento, "input": {}}]}})
    return json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": testo}]}})


class Lab:
    def __init__(self, hooks: Path, casa: Path) -> None:
        self.hooks, self.casa = hooks, casa
        self.orsa = casa / ".claude"
        self.orsa.mkdir(parents=True, exist_ok=True)
        self.env = dict(os.environ)
        for k in ("ARTURO_CONTINUA", "ARTURO_TITOLO_FIGLIO", "ARTURO_HUB_TETTO", "HC_TERMINAL_ID", "CLAUDE_JOB_DIR",
                  "CLAUDE_CODE_ENTRYPOINT"):
            self.env.pop(k, None)
        self.env.update(HOME=str(casa), USERPROFILE=str(casa), CLAUDE_CONFIG_DIR=str(self.orsa),
                        PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
        tabella = casa / "tabella.json"
        tabella.write_text(json.dumps({"prompt": []}), encoding="utf-8")
        self.env["ARTURO_HUB_TABELLA"] = str(tabella)

    def stop(self, sid: str, testo: str | None = None, trascrizione: Path | None = None, attivo: bool = False,
             grezzo: bytes | None = None, extra_env: dict | None = None, cwd: Path | None = None):
        evento = {"hook_event_name": "Stop", "session_id": sid, "stop_hook_active": attivo}
        if testo is not None:
            evento["last_assistant_message"] = testo
        if trascrizione is not None:
            evento["transcript_path"] = str(trascrizione)
        if cwd is not None:
            evento["cwd"] = str(cwd)
        env = dict(self.env, **(extra_env or {}))
        dati = grezzo if grezzo is not None else json.dumps(evento).encode("utf-8")
        return subprocess.run([sys.executable, "-B", str(self.hooks / "continua.py")], input=dati, env=env,
                              capture_output=True, timeout=30)

    def prompt(self, sid: str, testo: str = "vai avanti"):
        evento = {"hook_event_name": "UserPromptSubmit", "session_id": sid, "prompt": testo}
        return subprocess.run([sys.executable, "-B", str(self.hooks / "hub.py"), "prompt"],
                              input=json.dumps(evento).encode("utf-8"), env=self.env, capture_output=True, timeout=60)

    def conto(self, sid: str) -> Path:
        return self.orsa / "cache" / "continua" / sid

    def registro(self) -> list:
        f = self.orsa / "cache" / "continua" / "registro.jsonl"
        if not f.is_file():
            return []
        return [json.loads(r) for r in f.read_text(encoding="utf-8").splitlines() if r.strip()]


def blocca(r) -> bool:
    if r.returncode != 0:
        return False
    try:
        d = json.loads(r.stdout.decode("utf-8") or "{}")
    except ValueError:
        return False
    return d == {"decision": "block", "reason": MOTIVO}


def tace(r) -> bool:
    return r.returncode == 0 and not r.stdout.strip()


def cn01(lab: Lab) -> str | None:
    for i, testo in enumerate(PASSO_MIO):
        r = lab.stop(f"a{i}", testo)
        if not blocca(r):
            return f"CN01 ROSSO: il passo mio non continua: {testo[-60:]!r} -> {r.returncode} {r.stdout[:120]!r}"
    if not lab.conto("a0").is_file() or lab.conto("a0").read_text(encoding="utf-8").strip() != "1":
        return "CN01 ROSSO: il conto della sessione non dice 1 giro"
    if not any(e.get("esito") == "block" and e.get("sid") == "a0" and e.get("giro") == 1 for e in lab.registro()):
        return f"CN01 ROSSO: il block non finisce nel registro: {lab.registro()[:2]}"
    for i, testo in enumerate(NIENTE):
        r = lab.stop(f"n{i}", testo)
        if not tace(r):
            return f"CN01 ROSSO: un testo senza passo mio continua: {testo[-60:]!r}"
        if lab.conto(f"n{i}").exists():
            return "CN01 ROSSO: un testo senza passo mio scrive il conto"
    if not tace(lab.stop("spento", PASSO_MIO[0], extra_env={"ARTURO_CONTINUA": "0"})):
        return "CN01 ROSSO: ARTURO_CONTINUA=0 non spegne l'hook"
    # Il modo ombra (9/12/2026): non blocca, ma il registro conta le volte in cui avrebbe bloccato.
    if not tace(lab.stop("ombra", PASSO_MIO[0], extra_env={"ARTURO_CONTINUA": "ombra"})):
        return "CN01 ROSSO: ARTURO_CONTINUA=ombra blocca il turno"
    if lab.conto("ombra").exists():
        return "CN01 ROSSO: il modo ombra scrive il conto"
    if not any(e.get("esito") == "ombra-block" and e.get("sid") == "ombra" for e in lab.registro()):
        return f"CN01 ROSSO: il modo ombra non registra il block mancato: {lab.registro()[-2:]}"
    return None


def _tutti_zitti(lab: Lab, codice: str, testi: list, prefisso: str) -> str | None:
    for i, testo in enumerate(testi):
        r = lab.stop(f"{prefisso}{i}", testo)
        if not tace(r):
            return f"{codice} ROSSO: continua su {testo[-70:]!r}"
        if lab.conto(f"{prefisso}{i}").exists():
            return f"{codice} ROSSO: scrive il conto su {testo[-70:]!r}"
    return None


def cn02(lab: Lab) -> str | None:
    return _tutti_zitti(lab, "CN02", DOMANDE, "d")


def cn03(lab: Lab) -> str | None:
    return _tutti_zitti(lab, "CN03", FRENI, "f") or _tutti_zitti(lab, "CN03", RINVII, "v")


def cn04(lab: Lab) -> str | None:
    rosso = _tutti_zitti(lab, "CN04", ROTAZIONI, "r")
    if rosso:
        return rosso
    testo = PASSO_MIO[1]
    tr = lab.casa / "ruota.jsonl"
    tr.write_text("\n".join([riga("user", "fai lo step 2"), riga("assistant", strumento="mcp__arturo__ruota"),
                             riga("risultato"), riga("assistant", testo)]) + "\n", encoding="utf-8")
    if not tace(lab.stop("rt1", testo, trascrizione=tr)):
        return "CN04 ROSSO: continua dopo il tool ruota chiamato nello stesso turno"
    vecchio = lab.casa / "ruota-vecchio.jsonl"
    vecchio.write_text("\n".join([riga("user", "fai lo step 1"), riga("assistant", strumento="mcp__arturo__ruota"),
                                  riga("risultato"), riga("assistant", "ruotato"), riga("user", "ora lo step 2"),
                                  riga("assistant", testo)]) + "\n", encoding="utf-8")
    if not blocca(lab.stop("rt2", testo, trascrizione=vecchio)):
        return "CN04 ROSSO: il tool ruota di un turno di prima ferma la continuazione"
    return None


def cn05(lab: Lab) -> str | None:
    testo = PASSO_MIO[0]
    for giro in range(1, 4):
        r = lab.stop("t5", testo, attivo=giro > 1)
        if not blocca(r):
            return f"CN05 ROSSO: il giro {giro} di 3 non continua"
    r = lab.stop("t5", testo, attivo=True)
    if not tace(r):
        return "CN05 ROSSO: la quarta continuazione di fila non si ferma (stop_hook_active non conta?)"
    if lab.conto("t5").read_text(encoding="utf-8").strip() != "3":
        return f"CN05 ROSSO: il conto dice {lab.conto('t5').read_text(encoding='utf-8')!r}, atteso 3"
    if not any(e.get("esito") == "tetto" and e.get("sid") == "t5" for e in lab.registro()):
        return "CN05 ROSSO: il tetto raggiunto non finisce nel registro"
    return None


def cn06(lab: Lab) -> str | None:
    testo = PASSO_MIO[0]
    for _ in range(3):
        lab.stop("p6", testo)
    if not tace(lab.stop("p6", testo)):
        return "CN06 ROSSO: il tetto non si riempie, il caso non prova l'azzeramento"
    lab.stop("altra", testo)
    r = lab.prompt("p6")
    if r.returncode != 0:
        return f"CN06 ROSSO: hub.py prompt esce {r.returncode}: {r.stderr[:200]!r}"
    if lab.conto("p6").exists():
        return "CN06 ROSSO: il messaggio della persona non azzera il conto (hub.py prompt)"
    if not lab.conto("altra").exists():
        return "CN06 ROSSO: il prompt di una sessione azzera il conto di un'altra"
    if not blocca(lab.stop("p6", testo)):
        return "CN06 ROSSO: dopo il messaggio della persona l'hook non riparte"
    return None


# Le notifiche che Claude Code consegna come prompt: nessuna è un messaggio della persona.
NOTIFICHE = [
    "<task-notification>\n<task-id>b1</task-id>\n<status>completed</status>\n</task-notification>",
    "Another Claude session sent a message:\n<agent-message from=\"revisore\">fatto</agent-message>",
    "<cross-session-message from=\"altra\">il push è su dev</cross-session-message>",
    "<bash-stdout>ok</bash-stdout>",
]


def cn11(lab: Lab) -> str | None:
    testo = PASSO_MIO[0]
    for _ in range(3):
        lab.stop("n11", testo)
    if not lab.conto("n11").is_file():
        return "CN11 ROSSO: il conto non si scrive, il caso non prova l'azzeramento"
    for notifica in NOTIFICHE:
        r = lab.prompt("n11", notifica)
        if r.returncode != 0:
            return f"CN11 ROSSO: hub.py prompt esce {r.returncode}: {r.stderr[:200]!r}"
        if not lab.conto("n11").is_file():
            return f"CN11 ROSSO: una notifica azzera il conto: {notifica[:50]!r}"
    if not tace(lab.stop("n11", testo)):
        return "CN11 ROSSO: dopo le notifiche il tetto non ferma il giro"
    lab.prompt("n11", "continua pure")
    if lab.conto("n11").exists():
        return "CN11 ROSSO: dopo le notifiche il messaggio della persona non azzera più"
    return None


def cn07(lab: Lab) -> str | None:
    tr = lab.casa / "t7.jsonl"
    tr.write_text("\n".join([riga("user", "fai il lavoro"), riga("assistant", "Leggo i file."),
                             riga("assistant", strumento="Bash"), riga("risultato"),
                             riga("assistant", PASSO_MIO[1])]) + "\n", encoding="utf-8")
    if not blocca(lab.stop("s7", trascrizione=tr)):
        return "CN07 ROSSO: senza last_assistant_message l'hook non legge la trascrizione"
    tr2 = lab.casa / "t7b.jsonl"
    tr2.write_text("\n".join([riga("user", "fai il lavoro"), riga("assistant", PASSO_MIO[1]),
                              riga("assistant", "Ho chiuso il lavoro, il commit è su origin.")]) + "\n", encoding="utf-8")
    if not tace(lab.stop("s7b", trascrizione=tr2)):
        return "CN07 ROSSO: conta un testo di Claude che non è l'ultimo"
    if not tace(lab.stop("s7c", grezzo=b"non json")):
        return "CN07 ROSSO: un ingresso rotto non esce 0 in silenzio"
    if not tace(lab.stop("", PASSO_MIO[0])):
        return "CN07 ROSSO: senza sessione l'hook continua"
    if not tace(lab.stop("s7d", trascrizione=lab.casa / "manca.jsonl")):
        return "CN07 ROSSO: una trascrizione che manca non esce 0 in silenzio"
    return None


FINTO = "#!/bin/sh\ncat >/dev/null 2>&1\nprintf '%s\\n' \"$1\" >> \"$HERDR_FINTO\"\n"


def cn08(lab: Lab) -> str | None:
    impostazioni = lab.hooks.parent / "settings.json"
    if impostazioni.is_file():
        stop = json.loads(impostazioni.read_text(encoding="utf-8")).get("hooks", {}).get("Stop", [])
        comandi = [h.get("command", "") for m in stop for h in m.get("hooks", [])]
        if any("herdr-stato" in c for c in comandi):
            return "CN08 ROSSO: lo Stop di settings.json ha ancora herdr-stato.sh, che segna fatto anche il turno che continua"
    copia = lab.casa / "hooks"
    shutil.copytree(str(lab.hooks), str(copia), ignore=shutil.ignore_patterns("__pycache__"))
    (copia / "herdr-stato.sh").write_text(FINTO, encoding="utf-8")
    lab.hooks = copia
    stati = lab.casa / "herdr.txt"
    dentro = {"HC_TERMINAL_ID": "t-cn08", "HERDR_FINTO": str(stati)}

    def nuovi_stati(passo) -> tuple:
        prima = stati.read_text(encoding="utf-8").split() if stati.is_file() else []
        r = passo()
        dopo = stati.read_text(encoding="utf-8").split() if stati.is_file() else []
        return r, dopo[len(prima):]

    r, nuovi = nuovi_stati(lambda: lab.stop("h1", PASSO_MIO[0], extra_env=dentro))
    if not blocca(r) or nuovi != ["working"]:
        return f"CN08 ROSSO: il turno che continua manda a Herdr {nuovi}, atteso ['working'] (block: {blocca(r)})"
    for nome, passo in (
            ("niente passo mio", lambda: lab.stop("h2", NIENTE[0], extra_env=dentro)),
            ("hook spento", lambda: lab.stop("h3", PASSO_MIO[0], extra_env=dict(dentro, ARTURO_CONTINUA="0"))),
            ("ingresso rotto", lambda: lab.stop("h4", grezzo=b"non json", extra_env=dentro))):
        r, nuovi = nuovi_stati(passo)
        if not tace(r) or nuovi != ["done"]:
            return f"CN08 ROSSO: {nome}: Herdr riceve {nuovi}, atteso ['done'] (rc {r.returncode})"
    for _ in range(3):
        lab.stop("h5", PASSO_MIO[0], extra_env=dentro)
    r, nuovi = nuovi_stati(lambda: lab.stop("h5", PASSO_MIO[0], extra_env=dentro))
    if not tace(r) or nuovi != ["done"]:
        return f"CN08 ROSSO: al tetto Herdr riceve {nuovi}, atteso ['done']"
    for nome, env in (("fuori da Herdr", {"HERDR_FINTO": str(stati)}),
                      ("nel figlio di titolo-sessione.py", dict(dentro, ARTURO_TITOLO_FIGLIO="1"))):
        r, nuovi = nuovi_stati(lambda: lab.stop("h6", NIENTE[0], extra_env=env))
        if r.returncode != 0 or nuovi:
            return f"CN08 ROSSO: {nome} l'hook manda a Herdr {nuovi}"
    return None


def cn10(lab: Lab) -> str | None:
    """Lavoro in background vivo allo Stop (#7037): Herdr riceve working, non done."""
    copia = lab.casa / "hooks"
    shutil.copytree(str(lab.hooks), str(copia), ignore=shutil.ignore_patterns("__pycache__"))
    (copia / "herdr-stato.sh").write_text(FINTO, encoding="utf-8")
    lab.hooks = copia
    stati = lab.casa / "herdr.txt"
    dentro = {"HC_TERMINAL_ID": "t-cn10", "HERDR_FINTO": str(stati)}

    def ultimo(sid: str, env: dict) -> tuple:
        prima = len(stati.read_text(encoding="utf-8").split()) if stati.is_file() else 0
        r = lab.stop(sid, NIENTE[0], extra_env=env)
        dopo = stati.read_text(encoding="utf-8").split() if stati.is_file() else []
        return r, dopo[prima:]

    # Sessione in background: il conto sta in state.json del job.
    job = lab.casa / "job"
    job.mkdir()
    for volo, atteso in ((1, "working"), (0, "done")):
        (job / "state.json").write_text(json.dumps({"inFlight": {"tasks": volo, "queued": 0}}), encoding="utf-8")
        r, nuovi = ultimo("v1", dict(dentro, CLAUDE_JOB_DIR=str(job)))
        if not tace(r) or nuovi != [atteso]:
            return f"CN10 ROSSO: job con {volo} task in volo: Herdr riceve {nuovi}, atteso ['{atteso}']"
    # Sessione nel terminale: una shell figlia di claude (qui il banco) col segno dello snapshot.
    if os.name != "nt" and shutil.which("ps"):
        sessioni = lab.orsa / "sessions"
        sessioni.mkdir(parents=True, exist_ok=True)
        (sessioni / f"{os.getpid()}.json").write_text("{}", encoding="utf-8")
        shell = subprocess.Popen(["/bin/sh", "-c", "sleep 30; : shell-snapshots/cn10"])
        try:
            r, nuovi = ultimo("v2", dentro)
        finally:
            shell.kill()
            shell.wait()
        if not tace(r) or nuovi != ["working"]:
            return f"CN10 ROSSO: shell in background viva: Herdr riceve {nuovi}, atteso ['working']"
        r, nuovi = ultimo("v3", dentro)
        if nuovi != ["done"]:
            return f"CN10 ROSSO: shell finita: Herdr riceve {nuovi}, atteso ['done']"
    else:
        dichiara("CN10 (shell nel terminale)", "qui manca ps: la shell in background non si legge")
    return None


def cn12(lab: Lab) -> str | None:
    """Sessione claude --bg: solo CLAUDE_JOB_DIR, niente HC_TERMINAL_ID. Lo stato di fine turno parte lo stesso."""
    copia = lab.casa / "hooks"
    shutil.copytree(str(lab.hooks), str(copia), ignore=shutil.ignore_patterns("__pycache__"))
    (copia / "herdr-stato.sh").write_text(FINTO, encoding="utf-8")
    lab.hooks = copia
    stati = lab.casa / "herdr.txt"
    job = lab.casa / "job"
    job.mkdir()
    env = {"CLAUDE_JOB_DIR": str(job), "HERDR_FINTO": str(stati)}
    for volo, atteso in ((0, "done"), (1, "working")):
        (job / "state.json").write_text(json.dumps({"inFlight": {"tasks": volo, "queued": 0}}), encoding="utf-8")
        prima = len(stati.read_text(encoding="utf-8").split()) if stati.is_file() else 0
        r = lab.stop("b1", NIENTE[0], extra_env=env)
        nuovi = (stati.read_text(encoding="utf-8").split() if stati.is_file() else [])[prima:]
        if not tace(r) or nuovi != [atteso]:
            return f"CN12 ROSSO: sessione in background con {volo} task in volo: Herdr riceve {nuovi}, atteso ['{atteso}']"
    return None


def cn15(lab: Lab) -> str | None:
    """L'elenco background_tasks dell'evento Stop dice cosa è in volo, anche senza una shell figlia di claude."""
    copia = lab.casa / "hooks"
    shutil.copytree(str(lab.hooks), str(copia), ignore=shutil.ignore_patterns("__pycache__"))
    (copia / "herdr-stato.sh").write_text(FINTO, encoding="utf-8")
    lab.hooks = copia
    stati = lab.casa / "herdr.txt"
    env = {"HC_TERMINAL_ID": "t-cn15", "HERDR_FINTO": str(stati)}
    agente = {"id": "a1", "type": "subagent", "status": "running", "description": "x", "agent_type": "general-purpose"}
    for nome, lavori, atteso in (
            ("un agente", [agente], "working"),
            ("una shell", [{"id": "b1", "type": "shell", "status": "running", "command": "npm test"}], "working"),
            ("elenco vuoto", [], "done"),
            ("un compagno di squadra", [{"id": "c1", "type": "teammate", "status": "running"}], "done"),
            ("un compagno e un agente", [{"id": "c1", "type": "teammate"}, agente], "working"),
            ("elenco rotto", [None, "x"], "done")):
        evento = {"hook_event_name": "Stop", "session_id": "e1", "last_assistant_message": NIENTE[0], "background_tasks": lavori}
        prima = len(stati.read_text(encoding="utf-8").split()) if stati.is_file() else 0
        r = lab.stop("e1", grezzo=json.dumps(evento).encode("utf-8"), extra_env=env)
        nuovi = (stati.read_text(encoding="utf-8").split() if stati.is_file() else [])[prima:]
        if not tace(r) or nuovi != [atteso]:
            return f"CN15 ROSSO: in volo {nome}: Herdr riceve {nuovi}, atteso ['{atteso}']"
    return None


def cn16(lab: Lab) -> str | None:
    """Il passo mio tace dopo /fine e con un lavoro in background vivo; un passo passato alla persona no."""
    fine = "<command-message>fine</command-message>\n<command-name>/fine</command-name>"
    notifica = "<task-notification><task-id>b1</task-id></task-notification>"
    skill = json.dumps({"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": "t1", "name": "Skill", "input": {"skill": "arturo:fine"}}]}})
    domani = "Lavoro salvato.\n\nDomattina controllo io l'esito del giro notturno."
    passato = "Ho salvato tutto.\n\nProssimo passo: scrivi `/clear`."
    tr = lab.casa / "t16.jsonl"
    for nome, righe, testo, zitto in (
            ("/fine", [riga("user", "vai"), riga("user", fine)], PASSO_MIO[0], True),
            ("/arturo:fine", [riga("user", fine.replace("/fine<", "/arturo:fine<"))], PASSO_MIO[0], True),
            ("la skill fine", [riga("user", "chiudi"), skill], PASSO_MIO[0], True),
            ("/fine e poi una notifica", [riga("user", fine), riga("user", notifica)], PASSO_MIO[0], True),
            ("/fine e un controllo per domani", [riga("user", fine)], domani, True),
            ("/fine del turno prima", [riga("user", fine), riga("user", "ora altro")], PASSO_MIO[0], False),
            ("/fine --rotazione", [riga("user", fine + "\n<command-args>--rotazione</command-args>")], PASSO_MIO[0], False),
            ("/fine nominato", [riga("user", "hai fatto /fine?")], PASSO_MIO[0], False),
            ("/fine e un passo passato", [riga("user", fine)], passato, False)):
        tr.write_text("\n".join(righe + [riga("assistant", testo)]) + "\n", encoding="utf-8")
        if tace(lab.stop("f16", testo, trascrizione=tr)) != zitto:
            return f"CN16 ROSSO: {nome}: atteso {'silenzio' if zitto else 'un block'}"
        lab.prompt("f16")
    agente = {"id": "a1", "type": "subagent", "status": "running"}
    for nome, lavori, testo, zitto in (
            ("un agente vivo", [agente], PASSO_MIO[0], True), ("nessun lavoro", [], PASSO_MIO[0], False),
            ("un compagno fermo", [{"id": "c1", "type": "teammate"}], PASSO_MIO[0], False),
            ("un agente vivo e un passo passato", [agente], passato, False)):
        evento = {"hook_event_name": "Stop", "session_id": "g16", "last_assistant_message": testo, "background_tasks": lavori}
        if tace(lab.stop("g16", grezzo=json.dumps(evento).encode("utf-8"))) != zitto:
            return f"CN16 ROSSO: {nome}: atteso {'silenzio' if zitto else 'un block'}"
        lab.prompt("g16")
    return None


MOTIVI_CHIUSURA = {
    "passato": "La chiusura passa alla persona un passo tuo",
    "via": "La chiusura chiede il via per un lavoro tuo",
    "rinvio": "Prometti un controllo per più tardi",
}
CHIUSURE = [
    ("passato", "Il contesto è al 65%. Per continuare pulito, scrivi **/clear** e poi **/inizio volta**."),
    ("passato", "Salvo con /fine. Dopo, `/clear` e `/inizio volta` aprono una sessione pulita.\n\nNiente da fare per te."),
    ("passato", "Il gate è verde. Fai tu la rotazione quando vuoi."),
    ("passato", "Prossimo passo: scrivi tu all'altra sessione che il push è fatto."),
    ("via", "Ho letto i dieci rilievi.\n\nScrivimi **vai** e parto con la #16."),
    ("via", "Scrivimi **correggi i dieci** e preparo il piano delle correzioni."),
    ("via", "Il ramo è pronto. Parto se mi scrivi ok."),
    ("rinvio", "Prossimo passo: domattina guardo io il registro delle 07:45 e l'esito del test del disco."),
    ("rinvio", "Il backup è armato. Domattina controllo che la copia notturna abbia girato.\n\nNiente da fare per te."),
    ("rinvio", "Il prossimo passo è mio: il controllo del registro, domattina alle 6:30."),
]
CHIUSURE_ZITTE = [
    "Scrivimi **parti Cristicchi** e avvio la sponsorizzata in dark da 330 euro.",
    "Scrivimi **vai** e invio l'email al cliente.",
    "Il prossimo passo è mio, ma scrivimi **vai** quando hai letto la tabella.",
    "La prossima copia parte quando finisce il test del disco: la leggo alla prossima accensione del server.",
    "Il controllo di Search Console è domani.\n\nNiente da fare per te.",
    "Ho tolto la richiesta di /clear e /inizio quando il passo dopo è mio.",
    # La risposta della persona a una sessione che aspetta lei (9/12/2026).
    "Alla domanda di fiducia rispondi sì, poi scrivi alla sessione: \"sì, in coda venerdì alle 18\".",
]


# Le due chiusure vere (#8082), con altri nomi di progetti, macchine e materiali: prima la forma già nota, che in modo
# ombra finiva solo nel registro, poi quella con l'inciso.
CLEAR_VERI = [
    "Prossimo passo: scrivi **/clear** e poi **/inizio archivio** su questo Mac, e preparo le bozze per "
    "chiedere i documenti agli uffici, senza inviarle.",
    "Questa conversazione è quasi piena, quindi la pagina va fatta in una sessione pulita.\n\n"
    "Prossimo passo: scrivi tu, qui sul Mac, **/clear** e poi **/inizio sito**. Da lì costruisco e "
    "pubblico la pagina, aperta solo a te.",
]
CLEAR_VARIANTI = [
    "Il contesto è pieno. Scrivi qui `/clear` e poi `/inizio sito`.",
    "Il contesto è pieno. Adesso digita tu nel terminale /clear, e riparto dal sito.",
]
CLEAR_ZITTI = [
    # Vera, 26/12/2026: la domanda aspetta la persona, e la rotazione viene dopo la risposta.
    "Il riepilogo è salvato sul Mac: per riprendere lì scrivi **/clear** e poi **/inizio sito**.\n\n"
    "Vuoi che cancelli definitivamente i progetti scaricati, circa 700 MB, tenendo le altre cinque cartelle?",
    "Il conto riparte da zero se scrivi un messaggio dopo /clear.\n\nNiente da fare per te.",
    "Quando il passo dopo è mio la rotazione la faccio io, senza chiederti di scrivere /clear.\n\nNiente da fare per te.",
]


def cn19(lab: Lab) -> str | None:
    for modo in ("", "ombra"):
        ambiente = {"ARTURO_CONTINUA": modo} if modo else None
        for i, testo in enumerate(CLEAR_VERI + CLEAR_VARIANTI):
            r = lab.stop(f"v19{modo}{i}", testo, extra_env=ambiente)
            if MOTIVI_CHIUSURA["passato"] not in r.stdout.decode("utf-8"):
                return f"CN19 ROSSO: /clear passato alla persona non dà il block (modo {modo or 'normale'}): {testo[-150:]!r}"
        for i, testo in enumerate(CLEAR_ZITTI):
            if not tace(lab.stop(f"w19{modo}{i}", testo, extra_env=ambiente)):
                return f"CN19 ROSSO: una chiusura giusta dà un block (modo {modo or 'normale'}): {testo[:70]!r}"
    return None


def _trascrizione(lab: Lab, nome: str, testo: str, strumento: dict | None) -> Path:
    righe = [riga("user", "fai il lavoro")]
    if strumento:
        righe += [json.dumps({"type": "assistant", "message": {"content": [dict(type="tool_use", id="t9", **strumento)]}}),
                  riga("risultato")]
    tr = lab.casa / f"{nome}.jsonl"
    tr.write_text("\n".join(righe + [riga("assistant", testo)]) + "\n", encoding="utf-8")
    return tr


def cn09(lab: Lab) -> str | None:
    for i, (forma, testo) in enumerate(CHIUSURE):
        r = lab.stop(f"c9-{i}", testo)
        try:
            d = json.loads(r.stdout.decode("utf-8") or "{}")
        except ValueError:
            d = {}
        if d.get("decision") != "block" or not str(d.get("reason", "")).startswith(MOTIVI_CHIUSURA[forma]):
            return f"CN09 ROSSO: la chiusura {forma} non dà il suo block: {testo[:60]!r} -> {r.stdout[:100]!r}"
        if not tace(lab.stop(f"c9-{i}", testo, attivo=True)):
            return f"CN09 ROSSO: col secondo Stop (stop_hook_active) la chiusura {forma} blocca ancora: {testo[:50]!r}"
    for i, testo in enumerate(CHIUSURE_ZITTE):
        if not tace(lab.stop(f"z9-{i}", testo)):
            return f"CN09 ROSSO: una chiusura giusta dà un block: {testo[:60]!r}"
    rinvio, passato = CHIUSURE[7][1], CHIUSURE[0][1]
    for nome, strumento in (("monitor", {"name": "Monitor", "input": {}}),
                            ("fondo", {"name": "Bash", "input": {"command": "sleep 600; leggi", "run_in_background": True}})):
        if not tace(lab.stop(f"a9-{nome}", rinvio, trascrizione=_trascrizione(lab, nome, rinvio, strumento))):
            return f"CN09 ROSSO: il rinvio con un richiamo armato nel turno ({nome}) dà un block"
    nudo = {"name": "Bash", "input": {"command": "ls"}}
    if tace(lab.stop("a9-nudo", rinvio, trascrizione=_trascrizione(lab, "nudo", rinvio, nudo))):
        return "CN09 ROSSO: un Bash in primo piano vale come richiamo armato"
    ruota = {"name": "mcp__arturo__ruota", "input": {}}
    if not tace(lab.stop("a9-ruota", passato, trascrizione=_trascrizione(lab, "ruota", passato, ruota))):
        return "CN09 ROSSO: /clear e /inizio col tool ruota chiamato nel turno danno un block"
    return None


def cn13(lab: Lab) -> str | None:
    chiusure = ["Banchi verdi. Rispondi ok e faccio commit e push.",
                "Banchi verdi, dammi l'ok per commit e push. Prossimo passo: commit e push, faccio io."]
    progetto = lab.casa / "progetto" / "sotto"
    progetto.mkdir(parents=True)
    vogliono = ["- Commit e push solo dopo il mio ok.", "- Mai un commit senza il mio ok.",
                "- Prima di ogni push chiedi conferma.", "- Senza il mio consenso niente push."]
    liberi = ["", "- Ogni lavoro verificato finisce in commit e push, senza chiedere.",
              "- Per il commit non serve chiedere conferma.", "- Chiedi prima di cancellare. I commit li fai tu."]
    for dove in (lab.orsa, progetto.parent):
        f = dove / "CLAUDE.md"
        for k, regole in ((True, vogliono), (False, liberi)):
            for i, regola in enumerate(regole):
                f.write_text(regola + "\n", encoding="utf-8")
                for j, testo in enumerate(chiusure):
                    zitto = tace(lab.stop(f"k{dove.name.strip('.')}{k}{i}{j}", testo, cwd=progetto))
                    if zitto != k:
                        return f"CN13 ROSSO: con la regola {regola!r} la chiusura {testo[:40]!r} {'tace' if zitto else 'blocca'}"
        f.unlink()
    (lab.orsa / "CLAUDE.md").write_text(vogliono[0] + "\n", encoding="utf-8")
    if tace(lab.stop("k-altro", "Banchi verdi. Il prossimo passo è mio: la misura dell'avvio.", cwd=progetto)):
        return "CN13 ROSSO: la regola sul commit spegne anche un passo che non è un commit"
    return None


DELEGHE = [
    ("comando", "Il modulo è unito e i banchi sono verdi. Corregge tre blocchi dell'app.\n\nProssimo passo: Anna lancia "
                "l'aggiornamento del modulo.\n`! python3 app/dirama.py`"),
    ("comando", "Prossimo passo: tu lanci `open ~/coda/deck.command` dal Terminale. Poi scrivimi **lanciato**."),
    ("comando", "Prossimo passo: apri dal Finder `~/coda/deck.command` con un doppio clic, poi scrivimi **partito**."),
    ("comando", "Scarico i sottotitoli con questo.\n```\n! bash ~/lavoro/scarica.sh\n```\nScrivimi **fatto**."),
    ("sessione", "Il contesto è al 73%: lancia `/fine` per salvare. Poi puoi continuare qui."),
    ("sessione", "Prossimo passo: apri un Terminale e lancia `claude \"/inizio sito\"`. Quella sessione chiude il lavoro."),
    ("sessione", "Prossimo passo: tu chiudi la sessione."),
    ("pr", "Commit pubblicato, banchi verdi.\n\nProssimo passo: tu fai il merge della PR 190 in dev."),
    ("pr", "Prossimo passo: unisci la PR 1 del grafo."),
]
DELEGHE_GIUSTE = [
    "Il controllo dei permessi me l'ha negato. Lancia tu questo comando:\n`! python3 app/dirama.py`",
    "La guardia di Arturo mi ferma qui.\n\nProssimo passo: lancia `! python3 app/sposta.py`.",
    "Prossimo passo: tu lanci `! npx wrangler login` e approvi nel browser.",
    "Prossimo passo: lancia `! sudo bash ~/lavoro/utente.sh`, chiede la password del Mac.",
    "Prossimo passo: lancia `! gh release delete v1 --yes`.",
    "Quando il giro è verde, lancia tu `./deploy.sh --applica`.",
    "La PR 228 mette in linea il server, e aspetta il tuo sì per l'unione.",
    "Prossimo passo: unisci la PR 12 con il tuo sì al rilascio.",
    "Il video pesa due giga.\n`! python3 scarica.py`\nLo scarichi adesso o più tardi?",
    "La sessione nuova parte da sola: lancia `dirama.py` e controlla le macchine.\n\nNiente da fare per te.",
    "Per annullare la modifica, lancia `git revert abc1234`.\n\nNiente da fare per te.",
    "**Incolla qui l'indirizzo `localhost:1`**",
    "Lancia lì lo stesso comando, senza `!`:\n`strumento auth login`",
    "Ho aggiunto il comando `! ls` alla guida.\n\nNiente da fare per te.",
]


def cn14(lab: Lab) -> str | None:
    def deleghe(sid: str) -> list:
        return [e["esito"] for e in lab.registro() if e.get("sid") == sid]

    for i, (forma, testo) in enumerate(DELEGHE):
        for modo in ("", "ombra"):
            sid = f"d14-{i}{modo}"
            if not tace(lab.stop(sid, testo, extra_env={"ARTURO_CONTINUA": modo} if modo else None)):
                return f"CN14 ROSSO: la delega blocca il turno: {testo[:60]!r}"
            if deleghe(sid) != ["ombra-delega-" + forma]:
                return f"CN14 ROSSO: la delega {forma} lascia {deleghe(sid)}: {testo[:60]!r}"
            if lab.conto(sid).exists():
                return "CN14 ROSSO: una delega in ombra scrive il conto"
    for i, testo in enumerate(DELEGHE_GIUSTE):
        if not tace(lab.stop(f"g14-{i}", testo)) or deleghe(f"g14-{i}"):
            return f"CN14 ROSSO: un passo giusto della persona finisce fra le deleghe: {testo[:70]!r}"
    testo = DELEGHE[1][1]
    lab.stop("s14", testo, extra_env={"ARTURO_CONTINUA": "0"})
    lab.stop("a14", testo, attivo=True)
    if deleghe("s14") or deleghe("a14"):
        return "CN14 ROSSO: la delega si registra con l'hook spento o al secondo Stop"

    def rifiuto(esito: str, errore: bool = True) -> str:
        return json.dumps({"type": "user", "message": {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": "t1", "is_error": errore, "content": esito}]}})

    no = "Permission for this action was denied by the Claude Code auto mode classifier. Reason: x"
    for nome, righe, atteso in (
            ("negato", [riga("user", "vai"), rifiuto(no), riga("assistant", testo)], []),
            ("guardia", [riga("user", "vai"), rifiuto("PreToolUse:Bash hook error: Bloccato"), riga("assistant", testo)], []),
            ("prima", [riga("user", "vai"), rifiuto(no), riga("user", "ora altro"), riga("assistant", testo)],
             ["ombra-delega-comando"]),
            ("errore", [riga("user", "vai"), rifiuto("Exit code 1\nssh: Permission denied"), riga("assistant", testo)],
             ["ombra-delega-comando"])):
        tr = lab.casa / f"t14-{nome}.jsonl"
        tr.write_text("\n".join(righe) + "\n", encoding="utf-8")
        lab.stop(f"t14-{nome}", testo, trascrizione=tr)
        if deleghe(f"t14-{nome}") != atteso:
            return f"CN14 ROSSO: trascrizione {nome}: il registro dice {deleghe('t14-' + nome)}, atteso {atteso}"
    return None


TRE = "Ho trovato tre strade.\n\n1. La newsletter\n2. Il gruppo\n3. La fiera\n\n"
DUE = "Ho trovato due strade.\n\n- La newsletter\n- Il gruppo\n\n"
SCELTE = [
    # Il caso che ha fatto nascere la regola (29/12/2026): i quindici canali stavano solo in un documento.
    "Ho scritto il documento coi canali, divisi in tre giri.\n\n- **Newsletter:** il lancio parte da qui.\n"
    "- **Esclusi:** ho lasciato fuori le associazioni.\n- **Festival:** le proposte scadono il 31.\n\n"
    "Pubblico adesso la pagina nel menu del sito e il 7 mando la newsletter di lancio agli iscritti, dopo una prova a te? "
    "Rispondi **sì a tutto**, **solo la pagina**, oppure dimmi quali canali vuoi.",
    "Le quindici proposte stanno nel documento.\n\nDimmi quali vuoi.",
    TRE + "Rispondimi **sì a tutto** o scrivi i numeri che ti interessano.",
    TRE + "Rispondi **sì**, oppure **sì tranne** la terza.",
    TRE + "Quali vuoi che prepari per primi?",
    "| Canale | Quando |\n|---|---|\n| Newsletter | 7 |\n| Gruppo | 11 |\n| Fiera | 18 |\n\nQuali tengo?",
]
SCELTE_ZITTE = [
    TRE + "Parto dalla prima?",
    TRE + "Rispondi **sì a tutti e due**, oppure **solo il primo**.",
    DUE + "Dimmi quali vuoi.",
    TRE + "Dimmi quali da cambiare.",
    TRE + "Ho scelto io quali tenere.\n\nNiente da fare per te.",
    # La domanda sta in mezzo al testo, non nella chiusura.
    "Prima chiedevo: dimmi quali vuoi.\n\n" + TRE + "Le ho fatte tutte e tre. " * 20 + "\n\nNiente da fare per te.",
]


UNA = [
    TRE + "Quale vuoi che approfondisca?",
    TRE + "Quale preferisci?",
    TRE + "Da quale parto: **newsletter**, **gruppo** o **fiera**?",
    TRE + "Quale tengo, **A** (raccomandato), **B** o **C**?",
]
UNA_ZITTE = [
    TRE + "Quale prendo: **newsletter** o **fiera**?",
    TRE + "Quale scegli, newsletter o fiera, e confermi la data?",
    TRE + "Quale delle due preferisci?",
    TRE + "Se il sito chiede un numero di telefono, quale devo mettere?",
    DUE + "Quale preferisci?",
    "Le proposte stanno nel documento.\n\nQuale preferisci?",
]
CHIESTE = ["Dammi 5 idee nuove per la newsletter", "fammi elenco kit attuali", "elencami i canali aperti",
           "ho fatto login. proponimi un po' di immagini", "Quali alternative abbiamo?", "mi fai una lista dei canali?"]
NON_CHIESTE = ["Sistema la newsletter", "fammi vedere le opzioni", "vorrei tenere entrambe le opzioni",
               "la lista dei canali è sbagliata, correggila", "Dammi 5 idee nuove. " + "Contesto lungo. " * 70,
               "<command-name>/inizio</command-name> <command-args>sito -- dammi 5 idee</command-args>",
               "<task-notification>dammi 5 idee</task-notification>"]


def apre_la_scheda(r) -> bool:
    try:
        d = json.loads(r.stdout.decode("utf-8") or "{}")
    except ValueError:
        return False
    return r.returncode == 0 and d.get("decision") == "block" and "volta_scheda.py apri" in str(d.get("reason", ""))


def cn18(lab: Lab) -> str | None:
    def turno(nome: str, testo: str, *righe: dict, **altro):
        tr = lab.casa / f"{nome}.jsonl"
        tr.write_text("\n".join(json.dumps(r) for r in righe) + "\n", encoding="utf-8")
        return lab.stop(nome, testo, trascrizione=tr, **altro)

    def persona(testo: str) -> dict:
        return {"type": "user", "message": {"role": "user", "content": testo}}

    fine = TRE + "Niente da fare per te."
    if not tace(turno("senza18", fine, persona(CHIESTE[0]))):
        return "CN18 ROSSO: senza Volta la lista chiesta dà un block"
    script = lab.casa / ".config" / "herdr-app" / "mods" / "arturo" / "volta_scheda.py"
    script.parent.mkdir(parents=True)
    script.write_text("", encoding="utf-8")
    for i, testo in enumerate(UNA):
        if not apre_la_scheda(lab.stop(f"u18-{i}", testo)):
            return f"CN18 ROSSO: la domanda al singolare non apre la scheda: {testo[-50:]!r}"
    for i, testo in enumerate(UNA_ZITTE):
        if not tace(lab.stop(f"uz18-{i}", testo)):
            return f"CN18 ROSSO: una domanda che non sceglie fra tre apre la scheda: {testo[-50:]!r}"
    for i, chiesto in enumerate(CHIESTE):
        if not apre_la_scheda(turno(f"l18-{i}", fine, persona(chiesto))):
            return f"CN18 ROSSO: la lista chiesta non apre la scheda: {chiesto!r}"
    if not any(e.get("esito") == "lista" and e.get("sid") == "l18-0" for e in lab.registro()):
        return "CN18 ROSSO: la lista chiesta non finisce nel registro"
    for i, chiesto in enumerate(NON_CHIESTE):
        if not tace(turno(f"n18-{i}", fine, persona(chiesto))):
            return f"CN18 ROSSO: una lista non chiesta apre la scheda: {chiesto[:60]!r}"
    apri = {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash", "input": {
        "command": "python3 ~/.config/herdr-app/mods/arturo/volta_scheda.py apri idee.json"}}]}}
    for nome, testo, righe, altro in (
            ("due", DUE + "Niente da fare per te.", [persona(CHIESTE[0])], {}),
            ("dopo", fine, [persona(CHIESTE[0]), persona("Ora sistema il sito")], {}),
            ("aperta", fine, [persona(CHIESTE[0]), apri], {}),
            ("secondo", fine, [persona(CHIESTE[0])], {"attivo": True}),
            ("sdk", fine, [persona(CHIESTE[0])], {"extra_env": {"CLAUDE_CODE_ENTRYPOINT": "sdk-cli"}})):
        if not tace(turno(f"z18-{nome}", testo, *righe, **altro)):
            return f"CN18 ROSSO: la lista chiesta non tace nel caso {nome}"
    if not apre_la_scheda(turno("o18", fine, persona(CHIESTE[0]), extra_env={"ARTURO_CONTINUA": "ombra"})):
        return "CN18 ROSSO: in modo ombra la lista chiesta non apre la scheda"
    return None


def cn17(lab: Lab) -> str | None:
    def scheda(r) -> bool:
        try:
            d = json.loads(r.stdout.decode("utf-8") or "{}")
        except ValueError:
            return False
        motivo = str(d.get("reason", ""))
        guida = motivo.split("leggi ", 1)[-1].split(".md", 1)[0] + ".md"
        return (r.returncode == 0 and d.get("decision") == "block" and "volta_scheda.py apri" in motivo
                and Path(guida).name == "scelta-elenco.md" and Path(guida).is_absolute())

    if not tace(lab.stop("s17-senza", SCELTE[0])):
        return "CN17 ROSSO: senza Volta la scelta dà un block"
    script = lab.casa / ".config" / "herdr-app" / "mods" / "arturo" / "volta_scheda.py"
    script.parent.mkdir(parents=True)
    script.write_text("", encoding="utf-8")
    for i, testo in enumerate(SCELTE):
        r = lab.stop(f"s17-{i}", testo)
        if not scheda(r):
            return f"CN17 ROSSO: la scelta non fa aprire la scheda: {testo[-60:]!r} -> {r.stdout[:100]!r}"
        if not tace(lab.stop(f"s17-{i}", testo, attivo=True)):
            return f"CN17 ROSSO: al secondo Stop la scelta blocca ancora: {testo[-60:]!r}"
    if not any(e.get("esito") == "scelta" and e.get("sid") == "s17-0" for e in lab.registro()):
        return "CN17 ROSSO: la scelta non finisce nel registro"
    for i, testo in enumerate(SCELTE_ZITTE):
        if not tace(lab.stop(f"z17-{i}", testo)):
            return f"CN17 ROSSO: una chiusura giusta fa aprire la scheda: {testo[-60:]!r}"
    if not tace(lab.stop("p17", SCELTE[0], extra_env={"CLAUDE_CODE_ENTRYPOINT": "sdk-cli"})):
        return "CN17 ROSSO: una sessione senza persona (claude -p) riceve il block"
    if not scheda(lab.stop("c17", SCELTE[0], extra_env={"CLAUDE_CODE_ENTRYPOINT": "cli"})):
        return "CN17 ROSSO: in una sessione con la persona la scelta tace"
    if not scheda(lab.stop("o17", SCELTE[0], extra_env={"ARTURO_CONTINUA": "ombra"})):
        return "CN17 ROSSO: in modo ombra la scelta non apre la scheda"
    if not tace(lab.stop("0-17", SCELTE[0], extra_env={"ARTURO_CONTINUA": "0"})):
        return "CN17 ROSSO: ARTURO_CONTINUA=0 non spegne la scelta"
    comando = "python3 ~/.config/herdr-app/mods/arturo/volta_scheda.py "
    for nome, strumento, zitto in (
            ("apri", {"name": "Bash", "input": {"command": comando + "apri canali.json"}}, True),
            ("menu", {"name": "AskUserQuestion", "input": {}}, True),
            # Le righe scelte lette da una scheda di prima, o la scheda tolta: le proposte nuove non sono nel pannello.
            ("nomi", {"name": "Bash", "input": {"command": comando + "nomi canali@1234abcd si=1-3"}}, False),
            ("chiudi", {"name": "Bash", "input": {"command": comando + "chiudi"}}, False),
            ("altro", {"name": "Bash", "input": {"command": "ls"}}, False)):
        r = lab.stop(f"t17-{nome}", SCELTE[0], trascrizione=_trascrizione(lab, f"t17-{nome}", SCELTE[0], strumento))
        if (tace(r) if zitto else scheda(r)) is False:
            return f"CN17 ROSSO: strumento {nome} nel turno: atteso {'silenzio' if zitto else 'il block della scheda'}"
    return None


FUNZIONI = {"CN01": cn01, "CN02": cn02, "CN03": cn03, "CN04": cn04, "CN05": cn05, "CN06": cn06, "CN07": cn07,
            "CN08": cn08, "CN09": cn09, "CN10": cn10, "CN11": cn11, "CN12": cn12, "CN13": cn13, "CN14": cn14,
            "CN15": cn15, "CN16": cn16, "CN17": cn17, "CN18": cn18, "CN19": cn19}


def prova(hooks: Path, solo: "set | None" = None) -> list:
    """Con `solo` (i casi di un veleno) girano solo quelli: ogni caso ha la sua cartella (#7623)."""
    rossi = []
    for codice in [c for c in CASI if solo is None or c in solo]:
        with tempfile.TemporaryDirectory(prefix=f"cn-{codice.lower()}-") as d:
            try:
                r = FUNZIONI[codice](Lab(hooks, Path(d)))
            except Exception as e:  # noqa: BLE001 - un caso che getta è rosso, col suo motivo
                r = f"{codice} ROSSO per eccezione: {type(e).__name__}: {e}"
        if r:
            rossi.append(r)
    return rossi


# (casi che devono diventare rossi, file, testo vecchio, testo nuovo)
VELENI = [
    # PASSO_MIO sempre vero e nessun filtro: l'hook continua su ogni turno, come quello di impeccable.
    ({"CN01", "CN02", "CN03", "CN04"}, "continua.py", 'def decidi(testo: str) -> str:\n',
     'def decidi(testo: str) -> str:\n    return "continua"\n'),
    ({"CN01"}, "continua.py", "def passo_mio(fine: str) -> bool:\n    return any(r.search(fine) for r in PASSO_MIO)",
     "def passo_mio(fine: str) -> bool:\n    return True"),
    ({"CN02"}, "continua.py", '    if chiede(testo):\n        return "domanda"\n', ''),
    ({"CN03"}, "continua.py", '    if any(r.search(fine) for r in FRENO):\n        return "freno"\n', ''),
    ({"CN03"}, "continua.py", '    if RINVIO.search(righe_del_passo(fine)):\n        return "rinvio"\n', ''),
    ({"CN01"}, "continua.py", '    if RINVIO.search(righe_del_passo(fine)):\n', '    if RINVIO.search(fine):\n'),
    ({"CN04"}, "continua.py", '    if RUOTO.search(fine):\n        return "rotazione"\n', ''),
    ({"CN04"}, "continua.py", '    if frenato or decidi(testo) != "continua" or ruota_nel_turno(strumenti):\n',
     '    if frenato or decidi(testo) != "continua":\n'),
    # La chiusura (#6403): ogni forma spenta, il secondo Stop che blocca ancora, spesa e richiamo armato ignorati.
    ({"CN09"}, "continua.py", '    if passati and not ruota_nel_turno(strumenti):\n',
     '    if False:\n'),
    ({"CN09"}, "continua.py", '    if righe_via and not frenato and not SPESA.search(righe_via)', '    if False and righe_via'),
    ({"CN09"}, "continua.py", '    if promessa and not armato_nel_turno(strumenti):\n', '    if False:\n'),
    ({"CN09"}, "continua.py", '        difetto = "niente" if attivo else chiusura(testo, strumenti, frenato, richiesta(str(dati.get("transcript_path") or "")))\n',
     '        difetto = chiusura(testo, strumenti, frenato, richiesta(str(dati.get("transcript_path") or "")))\n'),
    ({"CN09"}, "continua.py", '    if promessa and not armato_nel_turno(strumenti):\n', '    if promessa:\n'),
    ({"CN09"}, "continua.py", '    if righe_via and not frenato and not SPESA.search(righe_via)', '    if righe_via and not frenato'),
    # Il commit a richiesta (segnalazione n. 141): la regola ignorata in ognuno dei due rami, o letta dove non c'è.
    ({"CN13"}, "continua.py", '    if righe_via and not frenato and not SPESA', '    if righe_via and not SPESA'),
    ({"CN13"}, "continua.py", '    if frenato or decidi(testo)', '    if decidi(testo)'),
    ({"CN13"}, "continua.py", ' and (not LIBERO.search(frase) or VIETATO.search(frase))', ''),
    ({"CN13"}, "continua.py", ' and (not LIBERO.search(frase) or VIETATO.search(frase))', ' and not LIBERO.search(frase)'),
    ({"CN09"}, "continua.py", '    if passati and not ruota_nel_turno(strumenti):\n',
     '    if passati:\n'),
    # La risposta della persona a una sessione che aspetta lei (9/12/2026): senza l'eccezione diventa 'passato'.
    ({"CN09"}, "continua.py", '    if (passati == [PASSATO[3]] and RISPOSTA_SUA.search(fine)) or ',
     '    if '),
    # Le deleghe (#7535): ogni silenzio tolto, la misura spenta, il permesso negato di un turno di prima.
    ({"CN14"}, "continua.py", '            if forma != "niente" and not negato_nel_turno(', '            if False and not negato_nel_turno('),
    ({"CN14"}, "continua.py", '            if forma != "niente" and not negato_nel_turno(str(dati.get("transcript_path") or "")):\n',
     '            if forma != "niente":\n'),
    ({"CN14"}, "continua.py", ' or BLOCCO.search(tutto[-CONTESTO_DELEGA:])', ''),
    ({"CN14"}, "continua.py", 'if not PASSO_SUO.search(passo) and not SPESA', 'if not SPESA'),
    ({"CN14"}, "continua.py", '            negato = False\n            continue\n', '            continue\n'),
    ({"CN04"}, "continua.py", '        if prompt_vero(d):\n            visti = []\n', '        if prompt_vero(d):\n            pass\n'),
    ({"CN05"}, "continua.py", '    if giri >= TETTO:\n', '    if False:\n'),
    ({"CN05"}, "continua.py", '    giri = leggi_conto(f)\n', '    giri = 0 if attivo else leggi_conto(f)\n'),
    ({"CN06"}, "hub.py", '    if voce == "prompt":\n        _azzera_continua(dati)\n', ''),
    # La notifica che azzera (rilievo n. 13): hub senza il filtro, o una regex che non prende la riga davanti al tag.
    ({"CN11"}, "hub.py", '        if fine_turno.busta(dati.get("prompt")):\n            return\n', ''),
    ({"CN11"}, "fine_turno.py", 'BUSTA = re.compile(r"\\s*(?:Another Claude session sent a message:\\s*)?<(',
     'BUSTA = re.compile(r"\\s*<('),
    ({"CN07"}, "fine_turno.py",
     '    return str(dati.get("last_assistant_message") or "") or ultimo_testo(str(dati.get("transcript_path") or ""))',
     '    return str(dati.get("last_assistant_message") or "")'),
    ({"CN07"}, "continua.py", "    except Exception:  # noqa: BLE001 - un hook di Stop rotto non deve mai fermare né trattenere la sessione\n        pass\n",
     "    except Exception:\n        raise\n"),
    # Lo stato verso Herdr: sempre done (il difetto di #6594), nessuno stato, anche fuori da Herdr.
    ({"CN08"}, "continua.py", '    herdr("working" if continua or volo else "done")\n', '    herdr("done")\n'),
    ({"CN08"}, "continua.py", '    herdr("working" if continua or volo else "done")\n', ''),
    ({"CN08"}, "continua.py",
     '    if not (os.environ.get("HC_TERMINAL_ID") or os.environ.get("CLAUDE_JOB_DIR")) or os.environ.get("ARTURO_TITOLO_FIGLIO"):\n',
     '    if False:\n'),
    # La sessione in background (7/12/2026): la guardia di prima, che voleva HC_TERMINAL_ID.
    ({"CN12"}, "continua.py",
     '    if not (os.environ.get("HC_TERMINAL_ID") or os.environ.get("CLAUDE_JOB_DIR")) or os.environ.get("ARTURO_TITOLO_FIGLIO"):\n',
     '    if not os.environ.get("HC_TERMINAL_ID") or os.environ.get("ARTURO_TITOLO_FIGLIO"):\n'),
    ({"CN12"}, "continua.py", '    if not (os.environ.get("HC_TERMINAL_ID") or os.environ.get("CLAUDE_JOB_DIR")):\n        return False\n',
     '    if not os.environ.get("HC_TERMINAL_ID"):\n        return False\n'),
    # Il lavoro in background (#7037): ignorato, o letto solo dai figli, o solo dal job.
    ({"CN10"}, "continua.py", "        volo = not continua and in_volo()\n", "        volo = False\n"),
    ({"CN10"}, "continua.py", "                return int(v.get(\"tasks\") or 0) + int(v.get(\"queued\") or 0) > 0\n",
     "                return False\n"),
    ({"CN10"}, "continua.py", '            return any(f not in antenati and "shell-snapshots" in c for f, c in figli.get(pid, []))\n',
     "            return False\n"),
    # L'elenco background_tasks: ignorato, o contato anche il compagno di squadra fermo.
    ({"CN15"}, "continua.py", "    if isinstance(lavori, list):\n", "    if False:\n"),
    ({"CN15"}, "continua.py", ' and v.get("type") != "teammate"', ""),
    ({"CN16"}, "continua.py", '    if esito != "passato" and (', '    if False and ('),
    ({"CN16"}, "continua.py", '    if esito != "passato" and (', '    if ('),
    ({"CN16"}, "continua.py", ' or lavoro_vivo()):\n', '):\n'),
    ({"CN16"}, "continua.py", '            if not busta(testo):\n                chiusa =', '            if True:\n                chiusa ='),
    ({"CN16"}, "continua.py", '                chiusa = bool(FINE_COMANDO.search(testo)) and',
     '                chiusa = chiusa or bool(FINE_COMANDO.search(testo)) and'),
    ({"CN16"}, "continua.py", ' and "--rotazione" not in testo\n', '\n'),
    # La scelta fra proposte (#7987): la regola spenta, e ognuno dei suoi silenzi tolto.
    ({"CN17"}, "continua.py", '    if scelta(testo, strumenti):\n        return "scelta"\n', ''),
    ({"CN17", "CN18"}, "continua.py", '    return (VOLTA_SCHEDA.is_file() and not ', '    return (not '),
    ({"CN17", "CN18"}, "continua.py", ' and not os.environ.get("CLAUDE_CODE_ENTRYPOINT", "").startswith("sdk-")\n', '\n'),
    ({"CN17", "CN18"}, "continua.py", '\n            and not proposte_nel_turno(strumenti))\n', ')\n'),
    ({"CN17"}, "continua.py", ' and re.search(r"\\bapri\\b", str(inp.get("command")))', ''),
    ({"CN17"}, "continua.py", '    if RITOCCO.search(fine):\n        return False\n', ''),
    ({"CN17"}, "continua.py", '        return voci == 0 or voci >= PROPOSTE_MINIME\n', '        return True\n'),
    ({"CN17"}, "continua.py", '        return voci == 0 or voci >= PROPOSTE_MINIME\n', '        return voci >= PROPOSTE_MINIME\n'),
    ({"CN17"}, "continua.py", '[-FINESTRA_SCELTA:]', ''),
    ({"CN17", "CN18", "CN19"}, "continua.py", '"ombra" and esito not in ANCHE_IN_OMBRA:\n', '"ombra":\n'),
    # /clear passato alla persona (#8082): l'ombra che annota e basta, l'inciso di luogo, un testo qualsiasi, la domanda.
    ({"CN19"}, "continua.py", 'ANCHE_IN_OMBRA = ("passato", ', 'ANCHE_IN_OMBRA = ('),
    ({"CN19"}, "continua.py", '(?:tu|ora|adesso|poi))*" + _LUOGO + r"', '(?:tu|ora|adesso|poi))*'),
    ({"CN19"}, "continua.py", '\\b(?:qui|lì|su|sul|sulla|nel|nella|in)\\b[^', '[^'),
    ({"CN19"}, "continua.py", ' or DOMANDA_FINALE.search(fine):\n', ':\n'),
    # La lista chiesta e la domanda al singolare (#7990).
    ({"CN18"}, "continua.py", '    if lista(chiesto, testo, strumenti):\n        return "lista"\n', ''),
    ({"CN18"}, "continua.py", '    return bool(una) and voci >= PROPOSTE_MINIME and not FRA_DUE.match(una.group(0))\n', '    return False\n'),
    ({"CN18"}, "continua.py", ' and not FRA_DUE.match(una.group(0))\n', '\n'),
    ({"CN18"}, "continua.py", '    return bool(una) and voci >= PROPOSTE_MINIME and ', '    return bool(una) and '),
    ({"CN18"}, "continua.py", 'bool(LISTA_CHIESTA.search(chiesto)) and ', ''),
    ({"CN18"}, "continua.py", ' and len(VOCE.findall(str(testo or ""))) >= PROPOSTE_MINIME\n', '\n'),
    ({"CN18"}, "continua.py", 'testo.startswith("<") or ', ''),
    ({"CN18"}, "continua.py", ' or len(testo) > RICHIESTA_CORTA else', ' else'),
]


def avvelena(hooks: Path) -> int:
    testi = {n: (hooks / n).read_text(encoding="utf-8") for n in FILE_VELENO}
    morsi, saltati = 0, []
    for attesi, nome, vecchio, nuovo in VELENI:
        etichetta = ",".join(sorted(attesi))
        if "shell-snapshots" in vecchio and (os.name == "nt" or not shutil.which("ps")):
            # CN10 prova la shell in background solo dove c'è ps: su Windows questo veleno non può mordere.
            # Un veleno che non può mordere non conta come morso (rilievo n. 53): esce come SALTO.
            dichiara(f"veleno {etichetta} ({nome})", "shell in background letta con ps, assente qui")
            saltati.append(etichetta)
            continue
        if testi[nome].count(vecchio) != 1:
            print(f"VELENO {etichetta} NON SI APPLICA in {nome}: {vecchio[:60]!r}")
            continue
        with tempfile.TemporaryDirectory(prefix="cn-veleno-") as d:
            # Tutta la cartella hooks/: hub.py importa nel_processo.py, che importa evento_bash.py.
            copia = Path(d) / "hooks"
            shutil.copytree(str(hooks), str(copia), ignore=shutil.ignore_patterns("__pycache__"))
            (copia / nome).write_text(testi[nome].replace(vecchio, nuovo), encoding="utf-8")
            rossi = {r.split()[0] for r in prova(copia, solo=attesi)}
        mancano = attesi - rossi
        print(f"VELENO {etichetta} ({nome}) " + (f"ROSSO: {sorted(rossi)}" if not mancano else f"NON ATTACCA {sorted(mancano)}"))
        morsi += not mancano
    print(f"veleni rossi {morsi}/{len(VELENI) - len(saltati)}" + (f", saltati {len(saltati)}" if saltati else ""))
    if morsi != len(VELENI) - len(saltati):
        return 1
    print(f"VELENI_ROSSI={','.join(sorted(set().union(*(a for a, _, _, _ in VELENI))))} veleni={len(VELENI)}")
    return 0


def main() -> int:
    for flusso in (sys.stdout, sys.stderr):
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--avvelena", action="store_true")
    parser.add_argument("--baseline-ref")
    a = parser.parse_args()
    hooks = Path(a.repo).resolve() / "hooks"
    if a.avvelena:
        return avvelena(hooks)
    rossi = prova(hooks)
    if a.baseline_ref:
        codici = [r.split()[0] for r in rossi]
        attesi = DISCRIMINANTI.get(a.baseline_ref[:7])
        assert attesi is not None, f"base {a.baseline_ref} senza casi attesi in DISCRIMINANTI"
        assert codici == attesi, f"baseline non discriminante: rossi {codici}, attesi {attesi}"
        print(f"BASELINE_DISCRIMINANTE={','.join(codici)}")
        return 0
    for r in rossi:
        print(r)
    print(f"continua: {len(CASI) - len(rossi)}/{len(CASI)} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
