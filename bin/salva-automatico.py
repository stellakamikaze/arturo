#!/usr/bin/env python3
"""salva-automatico.py: l'handoff minimo di una sessione chiusa senza /fine (M4 del piano della memoria, 15/11/2026).

Lo lancia hooks/session-end.sh alla chiusura, in background e senza modello, col JSON dell'hook su stdin
(session_id, transcript_path, cwd, reason). Se la sessione non ha fatto /fine, legge il transcript e scrive
in ~/.claude/data/handoffs/<slug>/ un handoff col nome solito (HANDOFF_<AAAA-MM-GG>_<HH-MM>.md) e la riga
"- Salvato: in automatico". Il nome solito serve: /inizio, la retention e l'indice lo contano come un handoff
normale, e il primo /fine vero lo riscrive al posto suo (bin/chiusura.py).

Cosa entra: le ultime richieste della persona, l'ultima risposta di Arturo (testa e coda), i file scritti (come
inventario-sessione.py), il lavoro aperto della sessione (TodoWrite, TaskCreate e TaskUpdate), branch e ultimo
commit. Un testo con un possibile segreto o una frase da injection non entra: lo dice lo scanner della memoria
(hooks/memory-write-scanner.py). Fino al 12/12/2026 la risposta mancava, e con lei il risultato del lavoro (#7504).
Quello che la persona e Arturo si dicono durante /setup resta fuori: lì passa il ritratto che la persona non ha ancora
approvato, e docs/privacy.md promette che nessun file lo tiene (#7523, P02). Dei file si elencano solo quelli che la
sessione ha toccato: un file arrivato in Download nello stesso momento non è suo.
La tabella Task Pendenti dice "Nessun task pendente nuovo": il gate dell'handoff resta verde, e i todo veri
restano nell'archivio.

Non scrive niente quando:
  - la sessione ha già il suo handoff di /fine (la riga "- Sessione: <id>" in un handoff non automatico) e
    dopo l'ultimo /fine non ha lavoro: né una richiesta di almeno quattro parole né un file scritto fuori da
    data/ e dal CLAUDE.md della persona. Con quel lavoro scrive un handoff automatico nuovo, accanto a quello
    di /fine, con la riga "- Dopo il /fine: <file>" e solo il lavoro venuto dopo;
  - il transcript non ha né una richiesta scritta dalla persona né un file scritto (il compito accanto a /inizio
    è una richiesta, il nome solo no);
  - /fine è arrivato in fondo alla coda senza scrivere un handoff (uscita breve a sessione vuota), la sessione
    non ha scritto file e dopo non c'è lavoro;
  - la sessione è headless (claude -p: entrypoint sdk-*);
  - la memoria è spenta (ARTURO_MEMORIA=0 o "accesa": false nelle impostazioni);
  - la sessione sta fuori da un progetto e non ha né un file scritto né una richiesta di almeno quattro parole.

Il progetto è quello di /inizio <nome>, letto come lo legge /inizio, o quello della cartella, con la regola di
/inizio e /fine (contesto.progetto_di, #7523). Fuori da un progetto l'handoff va in data/handoffs/senza-progetto/, con la riga "- Cartella: <percorso>".
Restano gli ultimi 30 automatici, gli altri passano nel cestino degli handoff. Fino al 12/12/2026 quel lavoro non
lasciava niente (#7504).
Un secondo giro della stessa sessione riscrive il suo handoff automatico: nessun doppione. Due giri insieme
(un congedo da Volta ne lancia più d'uno) passano uno alla volta, con una chiave per sessione (#5784).

Un computer spento di colpo non manda l'evento di chiusura: all'avvio dopo hooks/session-start.sh lancia --orfane, che
cerca le trascrizioni degli ultimi 7 giorni senza un salvataggio, la più recente prima e al più 5 per avvio, e le salva
con l'ora e la cartella che hanno dentro (#7598, 16/12/2026). Lascia stare le sessioni vive (<radice>/sessions/<pid>.json)
e quelle già giudicate: ogni giro di questo script lascia un segno vuoto in cache/salvate/<id>, così un automatico passato
a un'altra sessione o tolto dalla persona non torna. Il lavoro fatto prima del primo giro, o a memoria spenta, resta fuori.

USO
  salva-automatico.py < json-dell-hook
  salva-automatico.py --orfane [--sessione ID]   la sessione che si sta aprendo, da lasciare stare
  Solo per i banchi: --projects DIR (dove cercare il transcript se il JSON non lo dice).

USCITA
  una riga: "SALVATO: <percorso>" oppure "NIENTE: <motivo>", una per sessione con --orfane. Exit 0 sempre, salvo uso
  sbagliato (2).
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import glob
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

QUI = Path(os.path.realpath(__file__)).parent
sys.path.insert(0, str(QUI))
sys.path.append(str(QUI.parent / "hooks"))
from radici import SENZA_PROGETTO, processo_vivo, radice_orsa  # noqa: E402

MARCA = "- Salvato: in automatico"
# Un automatico che il /fine di un'altra sessione ha fatto suo (bin/fine-assorbi.py): qui non si riscrive.
ASSORBITO = "- Assorbito da /fine"
MAX_RICHIESTE = 5
MAX_RICHIESTA = 240
TESTA_RISPOSTA = 600  # caratteri tenuti dell'ultima risposta: l'esito sta in testa, la domanda aperta in coda
CODA_RISPOSTA = 300
MAX_SENZA_PROGETTO = 30
MAX_FILE = 30
CHIAVE_ATTESA = 60  # secondi che un giro aspetta la chiave della sessione tenuta da un altro giro
CHIAVE_VECCHIA = 300  # una chiave più vecchia l'ha lasciata un giro morto: si toglie
ORFANE_GIORNI = 7  # quanto indietro --orfane cerca le sessioni interrotte
ORFANE_PER_GIRO = 5
MARGINE_CHIUSURA = 30  # secondi: Claude Code può scrivere ancora nella trascrizione mentre si chiude
# I comandi che non dicono cosa stavi facendo.
COMANDI_MUTI = {"/clear", "/fine", "/exit", "/quit", "/compact", "/resume", "/model", "/config", "/status",
                "/cost", "/help", "/login", "/logout", "/doctor", "/memory", "/permissions", "/context"}
TAG_VIA = re.compile(r"<(system-reminder|local-command-caveat|local-command-stdout|local-command-stderr|"
                     r"task-notification|bash-stdout|bash-stderr)>.*?</\1>", re.S)


def carica(nome: str, percorso: Path):
    try:
        spec = importlib.util.spec_from_file_location(nome, str(percorso))
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)
        return modulo
    except Exception:  # noqa: BLE001 - senza il modulo la parte che ne dipende salta
        return None


def git(cartella: Path, *argomenti: str) -> str:
    try:
        r = subprocess.run(["git", "-c", "core.fsmonitor=false", "-C", str(cartella), *argomenti],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15,
                           env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"})
    except (OSError, subprocess.SubprocessError):
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


# --- lettura del transcript ----------------------------------------------------------------------------

def righe(path: Path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for riga in f:
                try:
                    r = json.loads(riga)
                except ValueError:
                    continue
                if isinstance(r, dict):
                    yield r
    except OSError:
        return


def testo_utente(r: dict) -> str:
    """Il testo scritto dalla persona in un record, o "" per tool_result, iniezioni e messaggi meta."""
    if r.get("type") != "user" or r.get("isMeta") or r.get("toolUseResult") is not None:
        return ""
    m = r.get("message")
    if not isinstance(m, dict):
        return ""
    c = m.get("content")
    if isinstance(c, list):
        if any(isinstance(x, dict) and x.get("type") == "tool_result" for x in c):
            return ""
        c = "\n".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
    if not isinstance(c, str):
        return ""
    comando = re.search(r"<command-name>\s*(/?[\w:.-]+)\s*</command-name>", c)
    if comando:
        nome = "/" + comando.group(1).lstrip("/")
        # Col plugin i comandi arrivano come /arturo:fine: senza il prefisso sono gli stessi (#7503).
        if nome.replace("/arturo:", "/", 1) in COMANDI_MUTI:
            return ""
        arg = re.search(r"<command-args>(.*?)</command-args>", c, re.S)
        return f"{nome} {arg.group(1).strip() if arg else ''}".strip()
    c = TAG_VIA.sub("", c).strip()
    if not c or c.startswith("[Request interrupted") or c.startswith("<"):
        return ""
    return c


FINE = re.compile(r"<command-name>\s*/?(?:arturo:)?fine\s*</command-name>|^\s*/(?:arturo:)?fine(?:\s|$)")
SETUP = "/setup"
# Le fonti dell'inventario che dicono solo "era lì in quel momento": senza altro il file non è della sessione.
SOLO_VISTI = {"Downloads", "Desktop"}
SCRIVE = {"Write": "file_path", "Edit": "file_path", "MultiEdit": "file_path", "NotebookEdit": "notebook_path"}
# Dopo un /fine a metà, una risposta corta ("salva", "ok", "grazie") chiude il /fine, non apre lavoro nuovo.
PAROLE_LAVORO = 4


def nome_comando(r: dict) -> str:
    """Il nome del comando scritto dalla persona in questo record, senza barra e senza "arturo:", o ""."""
    m = r.get("message")
    if r.get("type") != "user" or r.get("isMeta") or not isinstance(m, dict):
        return ""
    c = m.get("content")
    if isinstance(c, list):
        c = "\n".join(str(x.get("text") or "") for x in c if isinstance(x, dict) and x.get("type") == "text")
    trovato = re.search(r"<command-name>\s*/?(?:arturo:)?([\w:.-]+)\s*</command-name>", c) if isinstance(c, str) else None
    return trovato.group(1) if trovato else ""


def e_fine(r: dict) -> bool:
    """Vero se il record è un /fine scritto dalla persona (anche /arturo:fine)."""
    if r.get("type") != "user" or r.get("isMeta") or r.get("toolUseResult") is not None:
        return False
    m = r.get("message")
    c = m.get("content") if isinstance(m, dict) else None
    if isinstance(c, list):
        c = "\n".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
    return isinstance(c, str) and bool(FINE.search(c))


def testo_risposta(r: dict) -> str:
    """Il testo che Arturo ha scritto alla persona in un record, o "": un subagent, un errore dell'API e i
    messaggi messi dal programma non sono una risposta."""
    if r.get("type") != "assistant" or r.get("isSidechain") or r.get("isApiErrorMessage"):
        return ""
    m = r.get("message")
    if not isinstance(m, dict) or m.get("model") == "<synthetic>":
        return ""
    c = m.get("content")
    if isinstance(c, list):
        c = "\n".join(str(x.get("text") or "") for x in c if isinstance(x, dict) and x.get("type") == "text")
    return c.strip() if isinstance(c, str) else ""


def leggi_transcript(path: Path) -> dict:
    richieste, todo, task, attesi, headless, sid, risposta = [], {}, {}, {}, False, "", ""
    # Il lavoro dopo l'ultimo /fine: la persona usa /fine anche a metà, come salvataggio, e poi continua.
    fine_visto, richieste_dopo, file_dopo = False, [], []
    # L'ultimo /fine è arrivato in fondo: la sua coda ha stampato la riga "coda: …" (#7503).
    fine_completa, code = False, set()
    in_setup = False  # fra /setup e la sua fine, o il comando dopo, non si copia niente (#7523, P02)
    for r in righe(path):
        if str(r.get("entrypoint", "")).startswith("sdk"):
            headless = True
        sid = sid or str(r.get("sessionId") or "")
        # Il riassunto che Claude Code scrive quando compatta la conversazione ha la forma di un messaggio della
        # persona: dopo /fine sembrava lavoro nuovo, e se citava un /fine ne fingeva uno (segnalazione n. 177, 2/1/2027).
        if r.get("isCompactSummary"):
            continue
        if e_fine(r):
            fine_visto, richieste_dopo, file_dopo, fine_completa, code = True, [], [], False, set()
        comando = nome_comando(r)
        # Un comando in mezzo, come /concetti, non chiude /setup: dopo si torna a parlare del ritratto (23/12/2026).
        if comando in ("setup", "fine", "inizio"):
            in_setup = comando == "setup"
        t = SETUP if comando == "setup" else testo_utente(r)
        if t and (not in_setup or t == SETUP):
            richieste.append(t)
            richieste_dopo.append(t)
        risposta = (not in_setup and testo_risposta(r)) or risposta
        m = r.get("message")
        if not isinstance(m, dict) or not isinstance(m.get("content"), list):
            continue
        for c in m["content"]:
            if not isinstance(c, dict):
                continue
            if c.get("type") == "tool_use":
                nome, inp = c.get("name", ""), c.get("input") or {}
                # La rotazione lancia /fine --rotazione col tool Skill, senza un prompt della persona.
                if nome == "Skill" and isinstance(inp, dict) and str(inp.get("skill", "")).strip() in ("fine", "arturo:fine"):
                    fine_visto, richieste_dopo, file_dopo, fine_completa, code = True, [], [], False, set()
                    continue
                if nome == "Skill" and isinstance(inp, dict) and str(inp.get("skill", "")).strip() in ("setup", "arturo:setup"):
                    in_setup = True
                    continue
                if nome == "Bash" and "registra setup fine" in str(inp.get("command") or ""):
                    in_setup = False  # commands/setup.md lo lancia dopo il riepilogo finale
                if fine_visto and nome == "Bash" and "fine-coda.py" in str(inp.get("command") or ""):
                    code.add(c.get("id"))
                if nome in SCRIVE and isinstance(inp, dict) and isinstance(inp.get(SCRIVE[nome]), str):
                    if inp[SCRIVE[nome]] not in file_dopo:
                        file_dopo.append(inp[SCRIVE[nome]])
                if in_setup and nome in ("TodoWrite", "TaskCreate"):
                    continue
                if nome == "TodoWrite" and isinstance(inp.get("todos"), list):
                    todo = {str(i): (str(x.get("content") or ""), str(x.get("status") or ""))
                            for i, x in enumerate(inp["todos"]) if isinstance(x, dict)}
                elif nome == "TaskCreate":
                    attesi[c.get("id")] = str(inp.get("subject") or inp.get("description") or "")
                elif nome == "TaskUpdate" and inp.get("taskId") is not None:
                    tid = str(inp["taskId"]).lstrip("#")
                    if tid in task and inp.get("status"):
                        task[tid] = (task[tid][0], str(inp["status"]))
            elif c.get("type") == "tool_result" and c.get("tool_use_id") in code | set(attesi):
                cont = c.get("content")
                testo = cont if isinstance(cont, str) else " ".join(
                    x.get("text", "") for x in cont or [] if isinstance(x, dict))
                if c["tool_use_id"] in code:
                    fine_completa = fine_completa or bool(re.search(r"(?m)^coda: ", testo))
                    continue
                titolo = attesi.pop(c["tool_use_id"])
                n = re.search(r"#(\d+)", testo or "")
                if n and titolo:
                    task[n.group(1)] = (titolo, "pending")
    aperti = [f"{t} ({s.replace('_', ' ')})" for t, s in list(todo.values()) + list(task.values())
              if t and s not in ("completed", "deleted")]
    return {"richieste": richieste, "aperti": aperti, "risposta": risposta, "headless": headless, "sid": sid,
            "fine_visto": fine_visto, "fine_completa": fine_completa, "richieste_dopo": richieste_dopo,
            "file_dopo": file_dopo}


def richiesta(r: str) -> str:
    """La richiesta di lavoro dentro un messaggio della persona. Di un /inizio conta il compito scritto dopo il nome,
    separato dalla stessa funzione di /inizio: fino al 16/12/2026 "/inizio casa-verde controlla il preventivo" senza
    altri messaggi non lasciava niente (#7598). Col nome solo torna ""."""
    m = re.match(r"^/(?:[\w-]+:)?inizio(?:\s+(.*))?$", r, re.S)
    if not m:
        return r
    nome, _, dopo = re.sub(r"\s+", " ", f" {m.group(1) or ''} ").partition(" -- ")
    dopo = re.sub(r"^\s*--rotazione\b", "", dopo).strip()
    try:
        import contesto
        resto = contesto.risolvi_nome(contesto.leggi_argomenti([nome])[0])[1] if nome.strip() else ""
        return (resto + " " + dopo).strip()
    except Exception:  # noqa: BLE001 - un nome che non si legge: resta il compito dopo " -- "
        return dopo


def lavoro_dopo_fine(letto: dict) -> tuple:
    """(richieste, file) venuti dopo l'ultimo /fine, senza la coda del /fine stesso: le risposte corte e i
    file che /fine scrive da sé (handoff, memoria, CLAUDE.md della persona, gli script nella cartella tmp del
    job). Vuoti se il lavoro non c'è."""
    orsa = os.path.realpath(radice_orsa())
    propri = (os.path.join(orsa, "data") + os.sep, os.path.join(orsa, "CLAUDE.md"))
    job = os.path.join(orsa, "jobs") + os.sep
    richieste = [r for r in letto["richieste_dopo"]
                 if len(richiesta(r).split()) >= PAROLE_LAVORO]
    file = []
    for f in letto["file_dopo"]:
        vero = os.path.realpath(os.path.expanduser(f))
        if vero == propri[1] or vero.startswith(propri[0]):
            continue
        # ~/.claude/jobs/<id>/tmp: /fine ci scrive fase1.sh e coda.sh prima di ruotare, e non è lavoro (#6759).
        if vero.startswith(job) and vero[len(job):].split(os.sep)[1:2] == ["tmp"]:
            continue
        file.append(f)
    return richieste, file


def file_scritti(sid: str, projects: str, home: str) -> list:
    """I file della sessione, con lo stesso inventario di /fine (bin/inventario-sessione.py), senza quelli visti solo
    in Download o sulla Scrivania: lì /fine chiede alla persona, qui non c'è nessuno che risponda (#7523, P02)."""
    inv = carica("inventario_sessione", QUI / "inventario-sessione.py")
    if inv is None:
        return []
    try:
        dati = inv.raccogli(sid, projects, home)
    except Exception:  # noqa: BLE001 - un inventario che si rompe non ferma il salvataggio
        return []
    out = []
    for f in (dati or {}).get("file", []):
        if f.get("fonti") and set(f["fonti"]) <= SOLO_VISTI:
            continue
        stato = f.get("git") or ("fuori da git" if not f.get("repo") else "")
        out.append(f"{f['path']}" + (f" ({stato})" if stato else ""))
    return out


# --- handoff -----------------------------------------------------------------------------------------------

def handoff_con_sessione(sid: str) -> list:
    """Gli handoff della sessione, dal più recente: (percorso, automatico)."""
    radice = radice_orsa() / "data" / "handoffs"
    riga = f"- Sessione: {sid}"
    fuori = []
    # Un automatico assorbito porta l'id di questa sessione ma il lavoro di quella prima: riscriverlo lo perderebbe.
    for p in sorted(radice.glob("*/HANDOFF_*.md"), key=lambda q: q.name, reverse=True):
        try:
            righe_h = p.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        if riga in righe_h and not any(r.startswith(ASSORBITO) for r in righe_h):
            fuori.append((p, MARCA in righe_h))
    return fuori


def senza_credenziali(testo: str) -> str:
    """Il testo senza le password che lo scanner non riconosce, come "la password è …" (bin/credenziali.py)."""
    modulo = carica("credenziali", QUI / "credenziali.py")
    return modulo.togli(testo)[0] if modulo is not None else testo


def sicura(testo: str, scanner, cosa: str = "richiesta", massimo: int = MAX_RICHIESTA) -> str:
    una = " ".join(testo.split())
    if scanner is not None:
        try:
            if scanner.trova(una):
                return f"({cosa} non copiata: lo scanner della memoria vi ha trovato un possibile segreto o un'istruzione nascosta)"
        except Exception:  # noqa: BLE001
            pass
    una = senza_credenziali(una)
    return una if len(una) <= massimo else una[:massimo - 1].rstrip() + "…"


def risposta_sicura(testo: str, scanner) -> str:
    """L'ultima risposta su una riga, testa e coda, o la frase che dice perché manca. Lo scanner vede il testo
    intero, prima del taglio: un segreto spezzato a metà non si riconosce più."""
    una = " ".join(testo.split())
    if not una:
        return ""
    if scanner is not None:
        try:
            if scanner.trova(testo) or scanner.trova(una):
                return "(risposta non copiata: lo scanner della memoria vi ha trovato un possibile segreto o un'istruzione nascosta)"
        except Exception:  # noqa: BLE001
            pass
    una = senza_credenziali(una)
    if len(una) <= TESTA_RISPOSTA + CODA_RISPOSTA:
        return una
    return f"{una[:TESTA_RISPOSTA].rstrip()} […] {una[-CODA_RISPOSTA:].lstrip()}"


def correzioni_della_sessione(sid: str, scanner) -> list:
    """Le correzioni della sessione (bin/correzioni.py), una riga l'una con la skill se c'è. Finiscono con la
    sessione: senza /fine nessuno decide dove vanno, e l'handoff automatico è l'unico posto che le tiene."""
    if not re.match(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$", sid):
        return []
    modulo = carica("correzioni", QUI / "correzioni.py")
    if modulo is None or not hasattr(modulo, "leggi"):
        return []
    fuori = []
    for voce in modulo.leggi(sid):
        skill = modulo.skill_di(voce) if hasattr(modulo, "skill_di") else ""
        fuori.append(sicura(voce["testo"], scanner) + (f" [skill: {skill}]" if skill else ""))
    return fuori


def componi(s: str, cartella: Path | None, sid: str, quando: dt.datetime, richieste: list, file: list,
            aperti: list, correzioni: list = (), dopo: str = "", risposta: str = "", luogo: str = "") -> str:
    branch = git(cartella, "rev-parse", "--abbrev-ref", "HEAD") if cartella else ""
    commit = git(cartella, "log", "-1", "--format=%h - %s") if cartella else ""
    testa = [f"# Session Handoff - {quando:%Y-%m-%d %H:%M}", "## Progetto",
             f"- Nome: {s}" + (f" / Branch: {branch}" if branch else "") + " / Status: salvato in automatico",
             f"- Sessione: {sid}", MARCA]
    if luogo:
        testa.append(f"- Cartella: {luogo}")
    if dopo:
        testa.append(f"- Dopo il /fine: {dopo}")
    if commit:
        testa.append(f"- Ultimo commit: {commit}")
    ultima = richieste[-1] if richieste else ""
    if dopo:
        corpo = (f"La sessione ha fatto /fine a metà ({dopo}), poi ha continuato e si è chiusa senza un altro /fine. "
                 "Arturo ha salvato da solo il lavoro venuto dopo, senza giudicare: niente decisioni, niente todo nuovi.")
    else:
        corpo = ("La sessione si è chiusa senza /fine. Arturo ha salvato da solo cosa stavi facendo, senza "
                 "giudicare: niente decisioni, niente todo nuovi.")
    if ultima:
        corpo += f" L'ultima richiesta: \"{ultima}\"."
    if file:
        corpo += f" File scritti: {len(file)}."
    # Se cambi questa frase, aggiorna RIGHE_FISSE in bin/doppioni.py: lì la frase non conta come doppione (#6742).
    out = testa + ["## Ripartenza", corpo,
                   "Prossimo passo: riprendere da qui e chiudere con /fine, che completa questo salvataggio."]
    if richieste:
        out += ["## Ultime richieste"] + [f"{n}. {r}" for n, r in enumerate(richieste, 1)]
    if risposta:  # con "> " davanti nessuna riga della risposta passa per un titolo o per un campo dell'handoff
        out += ["## Ultima risposta di Arturo", f"> {risposta}"]
    if file:
        out += ["## File e materiali"] + [f"- {f}" for f in file[:MAX_FILE]]
        if len(file) > MAX_FILE:
            out.append(f"- … e altri {len(file) - MAX_FILE} file")
    if aperti:
        out += ["## Lavoro aperto nella sessione"] + [f"- {a}" for a in aperti]
    if correzioni:
        out += ["## Correzioni",
                "Dette dalla persona nella sessione. Il prossimo /fine (FASE 4) decide dove vanno: nella skill "
                "fra parentesi quadre, nel CLAUDE.md o in memoria."] + [f"{n}. {c}" for n, c in enumerate(correzioni, 1)]
    out += ["## Task Pendenti",
            "Nessun task pendente nuovo: il salvataggio automatico non crea todo. I todo aperti restano "
            "nell'archivio, e il prossimo /fine li riporta qui."]
    return "\n".join(out) + "\n"


def scrivi(percorso: Path, testo: str) -> None:
    percorso.parent.mkdir(parents=True, exist_ok=True)
    tmp = percorso.with_name(f".{percorso.name}.tmp-{os.getpid()}")
    with open(tmp, "w", encoding="utf-8", newline="\n", opener=lambda p, f: os.open(p, f, 0o600)) as f:
        f.write(testo)
    os.replace(str(tmp), str(percorso))


def _prenota(nomi, p: Path) -> bool:
    """Prende il minuto con lo stesso file esclusivo di handoff-nome.py. False se lo tiene un altro."""
    if nomi.prenotato(p):
        return False
    s = nomi.segno(p)
    nomi.togli(s)  # se c'è ancora è scaduto
    try:
        with open(s, "x", encoding="utf-8", newline="\n") as f:
            f.write("salvataggio automatico\n")
    except FileExistsError:
        return False
    except OSError:  # una cartella dove non si prenota: resta la creazione esclusiva del file
        pass
    return True


def scrivi_nuovo(cartella: Path, quando: dt.datetime, testo: str) -> Path:
    """Scrive l'handoff, leggibile solo dalla persona, nel primo minuto libero, da quando in avanti, e torna il percorso.

    Il nome si prende e si scrive in un passo solo: il file intero nasce col collegamento (os.link), che non
    sovrascrive mai. Fino al 22/11/2026 nome_libero guardava se il nome c'era e poi scrivi() faceva os.replace:
    più schede dello stesso progetto chiuse insieme sceglievano lo stesso minuto, e restava un handoff solo
    (revisione del 20/11, bug 17).

    Il minuto si prenota prima, come fa /fine: col solo controllo, un /fine poteva prenotarlo fra il controllo e il
    collegamento, e poi riscriveva questo salvataggio come se fosse il suo (M14, #7523)."""
    cartella.mkdir(parents=True, exist_ok=True)
    nomi = carica("handoff_nome", QUI / "handoff-nome.py")  # i minuti che un /fine in corso si è prenotato
    tmp = cartella / f".handoff-nuovo.tmp-{os.getpid()}"
    with open(tmp, "w", encoding="utf-8", newline="\n", opener=lambda p, f: os.open(p, f, 0o600)) as f:
        f.write(testo)
    try:
        for minuti in range(24 * 60):
            p = cartella / f"HANDOFF_{quando + dt.timedelta(minutes=minuti):%Y-%m-%d_%H-%M}.md"
            if nomi is not None and not _prenota(nomi, p):
                continue
            try:
                os.link(str(tmp), str(p))
                return p
            except FileExistsError:
                continue
            except OSError:  # un disco senza collegamenti: la creazione esclusiva fa lo stesso lavoro
                try:
                    with open(p, "x", encoding="utf-8", newline="\n", opener=lambda p, f: os.open(p, f, 0o600)) as f:
                        f.write(testo)
                    return p
                except FileExistsError:
                    continue
            finally:
                if nomi is not None:
                    nomi.togli(nomi.segno(p))
        raise OSError(f"nessun nome libero in {cartella}")
    finally:
        try:
            tmp.unlink()
        except OSError:
            pass


def progetto_della_scheda(sid: str) -> tuple:
    """(slug, fonte) del progetto nel file della sessione (cache/scheda, hooks/scheda_file.py), se l'ha deciso la
    persona, Volta, il teletrasporto o il risolutore di /inizio. Altrimenti ("", "")."""
    try:
        import contesto
        import scheda_file
        dati = scheda_file.leggi(sid)
        fonte = str(dati.get("fonte") or "")
        if scheda_file.FONTI.get(fonte, 0) >= scheda_file.DECISA:
            s = contesto.slug(str(dati.get("progetto") or ""))
            return (s, fonte) if contesto.esiste(s) else ("", "")
    except Exception:  # noqa: BLE001 - senza il file della sessione restano le richieste e la cartella
        pass
    return "", ""


def inizio_noto(richieste: list) -> tuple:
    """(slug, certo) dell'ultimo /inizio <nome> che porta a un progetto che esiste. Il nome lo separa dal compito
    la stessa funzione di /inizio: fino al 13/12/2026 contava la prima parola, e "/inizio casa verde controlla il
    preventivo" finiva in casa invece che in casa-verde (#7523, S02)."""
    import contesto
    for r in reversed(richieste):
        m = re.match(r"^/(?:[\w-]+:)?inizio\s+(\S.*)", r, re.S)
        s, certo = contesto.progetto_scritto(m.group(1)) if m else ("", False)
        if s:
            return s, certo
    return "", False


def scegli_progetto(cwd: Path, richieste: list, sid: str = "") -> tuple:
    """(slug, cartella) o ("", None).

    Prima il progetto che la persona, Volta o il teletrasporto hanno dato alla sessione dopo /inizio; poi l'ultimo
    /inizio <nome> che porta a un progetto, anche dentro la cartella di un altro progetto: la persona ha detto su
    cosa lavora (revisione del 4/12/2026, rilievo n. 26); poi lo slug che /inizio ha risolto, per un nome scelto
    dall'elenco dei simili o corretto dopo. Senza, decide la cartella con la regola di /inizio e /fine."""
    try:
        import contesto
        dalla_scheda, fonte = progetto_della_scheda(sid)
        scritto, certo = inizio_noto(richieste)
        scelto = scritto if scritto and (certo or not dalla_scheda) else dalla_scheda
        if dalla_scheda and fonte != "inizio":
            scelto = dalla_scheda
        s, cartella, noto = "", None, False
        if not contesto.contenitore(cwd):
            s, cartella, noto = contesto.progetto_di(cwd)
    except Exception:  # noqa: BLE001 - un progetto che non si legge non ferma il salvataggio: va fra i senza-progetto
        return "", None
    if scelto:
        return scelto, (cartella if noto and s == scelto else None)
    return (s, cartella) if s and noto else ("", None)


def breve(p: Path) -> str:
    """Il percorso con ~ al posto della home: vale anche sull'altro computer della persona."""
    try:
        resto = p.relative_to(Path.home().resolve()).as_posix()
    except (OSError, ValueError):
        return p.as_posix()
    return "~" if resto == "." else f"~/{resto}"


def sfoltisci(cartella_h: Path) -> None:
    """Gli automatici senza progetto oltre MAX_SENZA_PROGETTO passano nel cestino degli handoff, lo stesso di
    bin/handoff-retention.py, che dopo 30 giorni lo svuota. Un handoff scritto da /fine non si tocca."""
    auto = []
    for p in sorted(cartella_h.glob("HANDOFF_*.md"), key=lambda q: q.name, reverse=True):
        try:
            if MARCA in p.read_text(encoding="utf-8", errors="replace").splitlines():
                auto.append(p)
        except OSError:
            continue
    cestino = cartella_h.parent / ".cestino" / cartella_h.name
    for p in auto[MAX_SENZA_PROGETTO:]:
        try:
            cestino.mkdir(parents=True, exist_ok=True)
            os.replace(str(p), str(cestino / p.name))
            os.utime(str(cestino / p.name))  # i 30 giorni del cestino contano da oggi
        except OSError:
            continue


@contextlib.contextmanager
def chiave_sessione(sid: str):
    """Un giro alla volta per sessione: la cartella della chiave nasce con os.mkdir, che non riesce a due processi.

    Fino al 27/11/2026 più giri insieme della stessa sessione cercavano tutti l'handoff, non lo trovavano, e
    scrivevano ognuno il suo nel primo minuto libero: il 16/11 tre doppioni alle 12:46, 12:47 e 12:48 (#5784).
    Dopo CHIAVE_ATTESA secondi il giro salva lo stesso: meglio un doppione che un lavoro perso."""
    radice = radice_orsa() / "data" / "handoffs"
    chiave = radice / f".salva-{hashlib.sha256(sid.encode('utf-8')).hexdigest()[:16]}.chiave"
    presa = False
    try:
        radice.mkdir(parents=True, exist_ok=True)
        fine = time.monotonic() + CHIAVE_ATTESA
        while time.monotonic() < fine:
            try:
                os.mkdir(str(chiave))
                presa = True
                break
            except FileExistsError:
                try:
                    if time.time() - chiave.stat().st_mtime > CHIAVE_VECCHIA:
                        os.rmdir(str(chiave))
                        continue
                except OSError:
                    pass
                time.sleep(0.1)
    except OSError:
        pass
    try:
        yield
    finally:
        if presa:
            try:
                os.rmdir(str(chiave))
            except OSError:
                pass


# --- le sessioni interrotte ------------------------------------------------------------------------------

def segna(nome: str) -> None:
    """Il segno vuoto di una sessione giudicata adesso, o ".dal": da quando --orfane guarda. Un file per sessione,
    così due giri insieme non si pestano."""
    try:
        cartella = radice_orsa() / "cache" / "salvate"
        cartella.mkdir(parents=True, exist_ok=True)
        (cartella / nome).touch()
    except OSError:
        pass


def giudicata(sid: str, ora: float) -> bool:
    """La sessione è già passata di qui dopo l'ultima scrittura della sua trascrizione (ora)."""
    try:
        return (radice_orsa() / "cache" / "salvate" / sid).stat().st_mtime + MARGINE_CHIUSURA >= ora
    except OSError:
        return False


def avvii(pid: list) -> dict:
    """{pid: ora di avvio} in UTC, nella forma del campo procStart di Claude Code. Vuoto dove ps non c'è (Windows)."""
    if not pid or os.name == "nt":
        return {}
    try:
        r = subprocess.run(["ps", "-o", "pid=,lstart=", "-p", ",".join(map(str, pid))], capture_output=True, text=True,
                           timeout=15, env={**os.environ, "TZ": "UTC", "LC_ALL": "C"})
    except (OSError, subprocess.SubprocessError):
        return {}
    return {int(p[0]): p[1:] for p in map(str.split, r.stdout.splitlines()) if len(p) == 6 and p[0].isdigit()}


def sessioni_vive(cartella: Path) -> set:
    """Gli id delle sessioni aperte. Dopo uno spegnimento i file <pid>.json restano, e il loro numero può essere di un
    altro programma: se l'ora di avvio si legge da tutte e due le parti ed è diversa, la sessione non è viva."""
    aperte = []
    for f in cartella.glob("*.json"):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            pid, sid = int(d.get("pid") or f.stem), str(d.get("sessionId") or "")
        except (OSError, ValueError, TypeError, AttributeError):
            continue
        if sid and processo_vivo(pid):
            aperte.append((pid, sid, str(d.get("procStart") or "").split()))
    ore = avvii([pid for pid, _, _ in aperte])
    return {sid for pid, sid, detto in aperte if len(detto) != 5 or ore.get(pid, detto) == detto}


def cartella_della_sessione(transcript: Path) -> str:
    """L'ultima cartella di lavoro scritta nella trascrizione."""
    cwd = ""
    for r in righe(transcript):
        cwd = str(r.get("cwd") or "") or cwd
    return cwd


def salva_orfane(projects: str, corrente: str) -> int:
    sessioni, cartella = radice_orsa() / "sessions", radice_orsa() / "cache" / "salvate"
    if not sessioni.is_dir():  # senza, una sessione aperta sembrerebbe interrotta
        print("NIENTE: non so quali sessioni sono aperte")
        return 0
    adesso = time.time()
    try:
        dal = (cartella / ".dal").stat().st_mtime
    except OSError:
        segna(".dal")
        print("NIENTE: primo giro, da adesso in poi")
        return 0
    trovate = []
    for p in glob.glob(os.path.join(projects, "*", "*.jsonl")):
        try:
            ora = os.stat(p).st_mtime
        except OSError:
            continue
        if ora > max(dal, adesso - ORFANE_GIORNI * 86400):
            trovate.append((ora, p))
    vive, salvate = sessioni_vive(sessioni) | {corrente}, 0
    for ora, p in sorted(trovate, reverse=True):
        sid = Path(p).stem
        if sid in vive or giudicata(sid, ora):
            continue
        with chiave_sessione(sid):
            segna(sid)
            salva_sessione(sid, Path(p), {"cwd": cartella_della_sessione(Path(p))},
                           dt.datetime.fromtimestamp(ora))
        salvate += 1
        if salvate == ORFANE_PER_GIRO:
            break
    for segno in cartella.glob("[!.]*"):
        try:
            if segno.stat().st_mtime < adesso - (ORFANE_GIORNI + 1) * 86400:
                segno.unlink()
        except OSError:
            continue
    if not salvate:
        print("NIENTE: nessuna sessione interrotta")
    return 0


def main(argv: list) -> int:
    for flusso in (sys.stdout, sys.stderr):
        try:
            flusso.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--projects", default=str(radice_orsa() / "projects"))
    parser.add_argument("--orfane", action="store_true")
    parser.add_argument("--sessione", default="")
    parser.add_argument("-h", "--help", action="store_true")
    a, resto = parser.parse_known_args(argv)
    if a.help:
        print(__doc__.strip())
        return 0
    if resto:
        print(f"salva-automatico: argomento sconosciuto: {resto[0]}", file=sys.stderr)
        return 2
    mm = carica("melchior_match", QUI.parent / "hooks" / "melchior_match.py")
    spenta = mm is not None and hasattr(mm, "memoria_accesa") and not mm.memoria_accesa()
    if a.orfane and not spenta:
        return salva_orfane(a.projects, a.sessione)
    if spenta:
        segna(".dal")  # il lavoro fatto a memoria spenta non si salva nemmeno dopo, quando torna accesa
        print("NIENTE: memoria spenta")
        return 0
    try:
        dati = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        dati = {}
    if not isinstance(dati, dict):
        dati = {}
    sid = str(dati.get("session_id") or "")
    transcript = Path(str(dati.get("transcript_path") or ""))
    if sid and not transcript.is_file():
        trovati = sorted(glob.glob(os.path.join(a.projects, "*", f"{sid}.jsonl")))
        transcript = Path(trovati[0]) if trovati else transcript
    if not sid or not transcript.is_file():
        print("NIENTE: id di sessione o transcript assente")
        return 0
    with chiave_sessione(sid):
        segna(sid)
        return salva_sessione(sid, transcript, dati)


def salva_sessione(sid: str, transcript: Path, dati: dict, quando: dt.datetime | None = None) -> int:
    """Cerca l'handoff della sessione e scrive il suo automatico: il tratto che gira sotto la chiave. L'ora
    dell'handoff è adesso, o quando la sessione si è interrotta."""
    letto = leggi_transcript(transcript)
    # L'handoff di /fine più recente della sessione, e l'automatico se è venuto dopo. Un /fine a metà non
    # chiude la sessione: fino al 22/11/2026 il lavoro venuto dopo si perdeva (A5, revisione del 20/11).
    gia, dopo, dopo_fine, slug_fine = None, "", None, ""
    for p, automatico in handoff_con_sessione(sid):
        if automatico:
            gia = gia or p
            continue
        dopo_fine = lavoro_dopo_fine(letto) if letto["fine_visto"] else ([], [])
        if not dopo_fine[0] and not dopo_fine[1]:
            print(f"NIENTE: la sessione ha chiuso con /fine ({p.name})")
            return 0
        dopo, slug_fine = p.name, p.parent.name
        break
    if letto["headless"]:
        print("NIENTE: sessione headless")
        return 0
    cwd = Path(str(dati.get("cwd") or os.getcwd())).expanduser()
    try:
        cwd = cwd.resolve()
    except OSError:
        pass
    s, cartella = scegli_progetto(cwd, letto["richieste"], sid)
    fuori_progetto = not s
    if fuori_progetto:  # dopo un /fine a metà il lavoro resta accanto all'handoff che quel /fine ha scritto
        s = slug_fine or SENZA_PROGETTO
    if dopo_fine is not None:
        # Dopo un /fine a metà entra solo il lavoro venuto dopo: il resto sta già nel suo handoff.
        da_salvare, file = dopo_fine
    else:
        progetti = str(transcript.parent.parent)
        file = file_scritti(sid, progetti, str(Path.home()))
        da_salvare = letto["richieste"]
        richieste_vere = [x for x in map(richiesta, da_salvare) if x and x != SETUP]
        if not richieste_vere and not file:
            print("NIENTE: transcript senza richieste e senza file scritti")
            return 0
        # L'uscita breve di /fine a sessione vuota non scrive un handoff: un salvataggio qui direbbe "non hai
        # chiuso con /fine" a chi l'ha fatto. Un /fine interrotto, o con file scritti, si salva (#7503).
        if letto["fine_completa"] and not file and not any(lavoro_dopo_fine(letto)):
            print("NIENTE: la sessione ha chiuso con /fine, senza lavoro da salvare")
            return 0
        if fuori_progetto and not file and not any(len(r.split()) >= PAROLE_LAVORO for r in richieste_vere):
            print("NIENTE: fuori da un progetto, senza file scritti e senza una richiesta di lavoro")
            return 0

    scanner = carica("memory_write_scanner", QUI.parent / "hooks" / "memory-write-scanner.py")
    richieste = ["/setup (quello che vi siete detti lì non è copiato)" if r == SETUP else sicura(r, scanner)
                 for r in da_salvare[-MAX_RICHIESTE:]]
    adesso = (quando or dt.datetime.now()).replace(second=0, microsecond=0)
    try:
        import contesto
        cartella_h = contesto.cartella_handoff(s)  # quella che il progetto ha già, anche "abc-12.34" (#7519)
    except Exception:  # noqa: BLE001 - senza contesto.py il lavoro si salva lo stesso
        cartella_h = radice_orsa() / "data" / "handoffs" / s
    # Anche un todo e il nome di un file sono testo della sessione: passano dallo stesso controllo (23/12/2026).
    aperti = [sicura(a, scanner, "voce") for a in letto["aperti"]]
    file = [sicura(f, scanner, "voce", 4096) for f in file]
    testo = componi(s, cartella, sid, adesso, richieste, file, aperti,
                    correzioni_della_sessione(sid, scanner), dopo,
                    risposta_sicura(letto["risposta"], scanner), breve(cwd) if fuori_progetto else "")
    if gia is not None:  # l'handoff automatico della stessa sessione, a un giro dopo: si riscrive
        percorso = gia
        scrivi(percorso, testo)
    else:
        percorso = scrivi_nuovo(cartella_h, adesso, testo)
        if s == SENZA_PROGETTO:
            sfoltisci(cartella_h)
    if gia is None:  # M7 della memoria: un evento per sessione salvata, non uno per giro della stessa
        telemetria = carica("telemetria", QUI / "telemetria.py")
        if telemetria is not None and hasattr(telemetria, "registra"):
            telemetria.registra("salvataggio", "automatico")
    print(f"SALVATO: {percorso}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
