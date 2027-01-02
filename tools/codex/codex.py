#!/usr/bin/env python3
"""Le guardie di Arturo dentro Codex (prototipo, #7703, 21/12/2026).

Codex lancia gli hook con quasi la stessa forma di Claude Code, ma con tre differenze che spengono le guardie:
- `permissionDecision: "ask"` non esiste: Codex segna l'hook come fallito ed esegue lo stesso il comando;
- una modifica ai file arriva come `apply_patch`, col testo della patch in `tool_input.command`: le guardie che
  leggono `file_path` e `content` non vedono niente;
- un "allow" senza `updatedInput` e i campi `continue`, `stopReason` e `suppressOutput` fanno fallire PreToolUse.

Nel repository sta in tools/codex/, e non entra nel plugin di Claude Code. bin/impacchetta_codex.py lo mette in
hooks/, accanto a hub.py, nel solo plugin per Codex: gira da lì.

Questo file sta fra Codex e hub.py. Traduce l'evento, lancia hub.py com'è e ritraduce la risposta. Le guardie non
cambiano. Uso, da hooks.json del plugin: codex.py pre|permesso|post|prompt|avvio

La conferma. Un ask diventa un deny che dice al modello di fermarsi e chiedere. Il sì lo legge la voce `prompt` dal
messaggio che la persona scrive: il modello non lo può dare da solo. Regole:
- in attesa sta una sola azione per volta, l'ultima bloccata in questo turno: un sì non ne copre due;
- il sì vale per quello stesso comando, identico, fino al messaggio dopo e per DURATA secondi. Non si consuma al primo
  uso, perché Codex rilancia lo stesso comando quando la sandbox lo ferma e la persona lo autorizza;
- un messaggio che non è un sì chiaro cancella l'attesa;
- per uscire dalla sandbox Codex chiede il suo permesso prima di PreToolUse (visto su 0.179.0). La voce `permesso`
  passa quindi dalle stesse guardie: ferma e chiede in chat, e dopo il sì risponde lei a Codex, così il sì è uno
  solo. Se le guardie non hanno niente da dire Arturo tace, e la finestra di Codex compare;
- un'azione che nomina la cartella delle conferme è sempre bloccata.
Cosa legge Codex (scelta del 21/12/2026). Quello che Codex legge arriva a OpenAI. Della cartella ~/.claude legge da solo
il lavoro: todo, handoff e scheda del progetto aperto. Tutto il resto (CLAUDE.md, memoria, handoff di altri progetti)
vuole il sì della persona, con la stessa conferma qui sopra. Il progetto aperto è quello della cartella, o quello che
`arturo contesto --stdin` ha appena trovato. Gli hook che aggiungono memoria da soli non entrano nel plugin
(bin/impacchetta_codex.py, MEMORIA). La regola legge il testo del comando: un percorso costruito apposta a pezzi le
sfugge, quindi vale contro la distrazione, non contro un modello che vuole aggirarla.
Un guasto qui dentro blocca (codice 2): mai un via libera implicito.

Limiti noti: Codex non passa dagli hook per la ricerca web, e un comando già avviato che riceve altro testo
(write_stdin) non ripassa di qui.
"""
from __future__ import annotations

import glob
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

QUI = Path(__file__).resolve().parent
RADICE = QUI.parent
sys.path.insert(0, str(QUI))
from radici import radice_orsa, scrivi_atomico  # noqa: E402

CONFERME = "arturo-conferme-codex"
DURATA = 600
TETTO_HUB = 32
# Un sì e niente altro di sostanza. "Sì ma prima...", "sì, però non..." non autorizzano.
SI = re.compile(r"\s*(?:s[iì]|ok(?:ay)?|va bene|confermo|procedi|yes)(?:[\s,.!]+(?:s[iì]|ok|va bene|confermo|procedi|"
                r"fallo|vai|pure|grazie|yes))*[\s.!]*", re.I)
FILE_PATCH = re.compile(r"^\*\*\* (Add|Update|Delete) File: (.+?)\s*$")
SPOSTA = re.compile(r"^\*\*\* Move to: (.+?)\s*$")


# --- La patch ------------------------------------------------------------------------------------------------

def leggi_patch(testo: str) -> list[dict]:
    """I file toccati: {azione, file, verso, pezzi: [(vecchio, nuovo)]}. Vuoto se non è una patch leggibile."""
    voci: list[dict] = []
    vecchio: list[str] = []
    nuovo: list[str] = []

    def chiudi() -> None:
        if voci and (vecchio or nuovo):
            voci[-1]["pezzi"].append(("\n".join(vecchio), "\n".join(nuovo)))
        vecchio.clear()
        nuovo.clear()

    for riga in testo.splitlines():
        m = FILE_PATCH.match(riga)
        if m:
            chiudi()
            voci.append({"azione": m.group(1), "file": m.group(2), "verso": "", "pezzi": []})
            continue
        m = SPOSTA.match(riga)
        if m and voci:
            voci[-1]["verso"] = m.group(1)
            continue
        if riga.startswith("@@") or riga.startswith("*** "):
            chiudi()
        elif riga.startswith("+"):
            nuovo.append(riga[1:])
        elif riga.startswith("-"):
            vecchio.append(riga[1:])
        elif voci:
            vecchio.append(riga[1:])
            nuovo.append(riga[1:])
    chiudi()
    return voci


def eventi(dati: dict) -> list[dict]:
    """L'evento di Codex negli eventi che le guardie conoscono: uno per file di una patch, altrimenti lui stesso."""
    if dati.get("tool_name") != "apply_patch":
        return [dati]
    voci = leggi_patch(str((dati.get("tool_input") or {}).get("command") or ""))
    if not voci:
        raise ValueError("la patch non si legge")
    cwd = str(dati.get("cwd") or os.getcwd())
    fuori = []

    def aggiungi(strumento: str, ingresso: dict) -> None:
        fuori.append(dict(dati, tool_name=strumento, tool_input=ingresso))

    for v in voci:
        file = os.path.join(cwd, os.path.expanduser(v["file"]))
        nuovo = "\n".join(n for _, n in v["pezzi"])
        if v["azione"] == "Add":
            aggiungi("Write", {"file_path": file, "content": nuovo + "\n"})
        elif v["azione"] == "Delete":
            # Le guardie sui file conoscono scritture, quella dei comandi le cancellazioni: servono tutte e due.
            aggiungi("Write", {"file_path": file, "content": ""})
            aggiungi("Bash", {"command": "rm " + shlex.quote(file)})
        else:
            aggiungi("MultiEdit", {"file_path": file, "edits": [
                {"old_string": a, "new_string": b} for a, b in v["pezzi"]]})
        if v["verso"]:
            aggiungi("Write", {"file_path": os.path.join(cwd, os.path.expanduser(v["verso"])), "content": nuovo + "\n"})
    return fuori


# --- hub.py --------------------------------------------------------------------------------------------------

def hub(voce: str, dati: dict) -> dict:
    """La risposta di hub.py: {decisione, motivo, contesto, messaggio, blocca}. Un guasto nella voce `pre` è un deny."""
    try:
        r = subprocess.run([sys.executable, str(QUI / "hub.py"), voce], input=json.dumps(dati).encode("utf-8"),
                           capture_output=True, timeout=TETTO_HUB, cwd=dati.get("cwd") or None)
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"decisione": "deny", "motivo": "le guardie non hanno risposto (%s)" % type(e).__name__}
    if r.returncode == 2:
        return {"decisione": "deny", "motivo": r.stderr.decode("utf-8", "replace").strip()}
    testo = r.stdout.decode("utf-8", "replace").strip()
    if r.returncode != 0:
        return {"decisione": "deny", "motivo": "le guardie si sono rotte (codice %d)" % r.returncode}
    if not testo:
        return {}
    try:
        d = json.loads(testo)
    except ValueError:
        return {"decisione": "deny", "motivo": "la risposta delle guardie non si legge"}
    h = d.get("hookSpecificOutput") or {}
    return {"decisione": h.get("permissionDecision"), "motivo": h.get("permissionDecisionReason") or "",
            "contesto": h.get("additionalContext") or "", "messaggio": d.get("systemMessage") or "",
            "blocca": d.get("reason") or "" if d.get("decision") == "block" else None}


def hub_tutti(voce: str, dati: dict) -> list[dict]:
    lista = eventi(dati)
    with ThreadPoolExecutor(max_workers=4) as gruppo:
        return list(gruppo.map(lambda e: hub(voce, e), lista))


# --- Le conferme ---------------------------------------------------------------------------------------------

def file_conferme(dati: dict) -> Path:
    sessione = re.sub(r"[^A-Za-z0-9_-]", "", str(dati.get("session_id") or "")) or "senza-sessione"
    return Path(radice_orsa()) / "session-env" / CONFERME / (sessione + ".json")


def leggi_conferma(dati: dict) -> dict:
    try:
        d = json.loads(file_conferme(dati).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def impronta(dati: dict) -> str:
    """La stessa azione, identica, nella stessa cartella."""
    ingresso = dati.get("tool_input") or {}
    if dati.get("tool_name") in ("Bash", "apply_patch") and isinstance(ingresso, dict):
        ingresso = ingresso.get("command")
    grezzo = json.dumps([dati.get("tool_name"), dati.get("cwd"), ingresso], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(grezzo.encode("utf-8")).hexdigest()


def fresca(voce) -> bool:
    return isinstance(voce, dict) and time.time() - float(voce.get("quando") or 0) < DURATA


def approvata_adesso(dati: dict) -> bool:
    voce = leggi_conferma(dati).get("approvata")
    return fresca(voce) and voce.get("impronta") == impronta(dati)


def chiedi(dati: dict, motivo: str) -> str:
    """Il testo del deny che prende il posto della conferma, oppure "" se la persona ha già detto sì."""
    questa, c = impronta(dati), leggi_conferma(dati)
    attesa = c.get("attesa")
    if approvata_adesso(dati):
        return ""
    if fresca(attesa) and attesa.get("impronta") != questa:
        return ("Arturo ha fermato anche questa azione: %s\nUn'altra azione aspetta già il sì della persona. Chiedi "
                "prima di quella, e di questa dopo la risposta." % motivo)
    c["attesa"] = {"impronta": questa, "quando": time.time()}
    scrivi_atomico(file_conferme(dati), json.dumps(c))
    return ("Arturo ha fermato questa azione, che vuole il sì della persona: %s\nNon cercare un'altra via per farla. "
            "Chiudi il turno: di' alla persona in parole semplici cosa succede e cosa può perdere, e chiedile di "
            "rispondere sì o no. Se risponde sì, rilancia la stessa azione identica." % motivo)


def leggi_risposta(dati: dict) -> str:
    """Il messaggio della persona: un sì apre l'azione in attesa, qualunque altra cosa la cancella. Il sì di prima
    finisce in ogni caso: valeva fino a questo messaggio."""
    c = leggi_conferma(dati)
    if not c:
        return ""
    attesa = c.get("attesa")
    if fresca(attesa) and SI.fullmatch(str(dati.get("prompt") or "")):
        scrivi_atomico(file_conferme(dati), json.dumps({"approvata": dict(attesa, quando=time.time())}))
        return ("ARTURO: la persona ha detto sì all'azione che era in attesa. Rilancia ora quella stessa azione, "
                "identica. Il sì non vale per altre azioni.")
    file_conferme(dati).unlink(missing_ok=True)
    return "ARTURO: l'azione in attesa non è confermata. Non rilanciarla." if fresca(attesa) else ""


# --- Cosa legge Codex ----------------------------------------------------------------------------------------

SCRIPT_LIBERI = {"handoff-nome.py", "handoff-gate.sh", "identita-git.sh"}
SCRIPT = re.compile(r"/bin/(arturo\b(?!-)|[\w.-]+)[ \t]*([^;|&\n]*)")
RICORSIVO = re.compile(r"\b[ef]?grep\s+(?:-\S+\s+)*-(?:-recursive|\w*[rR])|\brg\b|\bfind\b.*(?:-exec|xargs)|"
                       r"\b(?:tar|zip|rsync|ditto|cp)\b", re.S)
CONTESTO = re.compile(r"/bin/arturo\s+contesto\s+--stdin\b")
SLUG_DA_ARTURO = re.compile(r"SLUG=\$\(python3 \S*/bin/arturo contesto --slug")


def file_progetti(dati: dict) -> Path:
    f = file_conferme(dati)
    return f.with_name(f.stem + "-progetti.json")


def progetti_aperti(dati: dict) -> set:
    try:
        aperti = set(json.loads(file_progetti(dati).read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError):
        aperti = set()
    try:
        r = subprocess.run([sys.executable, str(RADICE / "bin" / "arturo"), "contesto", "--slug"], cwd=dati.get("cwd") or None,
                           capture_output=True, timeout=10)
        slug = r.stdout.decode("utf-8", "replace").strip()
        if r.returncode == 0 and re.fullmatch(r"[a-z0-9-]+", slug):
            aperti.add(slug)
    except (OSError, subprocess.TimeoutExpired):
        pass
    return aperti


def segna_progetto(dati: dict) -> None:
    """Dopo `arturo contesto --stdin` il progetto trovato è aperto per questa sessione."""
    comando = str((dati.get("tool_input") or {}).get("command") or "")
    if dati.get("tool_name") != "Bash" or not CONTESTO.search(re.sub(r"[\"'\\]", "", comando)):
        return
    risposta = dati.get("tool_response")
    testo = risposta if isinstance(risposta, str) else "\n".join(testi(risposta))
    m = re.search(r"^PROGETTO ([a-z0-9-]+)\s*$", testo, re.M)
    if m:
        f = file_progetti(dati)
        try:
            prima = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            prima = []
        scrivi_atomico(f, json.dumps(sorted(set(prima) | {m.group(1)})))


def testi(valore) -> list:
    if isinstance(valore, str):
        return [valore]
    if isinstance(valore, dict):
        valore = list(valore.values())
    return [t for v in valore for t in testi(v)] if isinstance(valore, list) else []


WINDOWS = os.name == "nt"


def barre(p: str) -> str:
    r"""Su Windows lo stesso file si scrive C:\\x, C:/x o /c/x (Git Bash): qui diventa C:/x. Altrove resta com'è."""
    return re.sub(r"^/([A-Za-z])(?=/|$)", r"\1:", p.replace("\\", "/")) if WINDOWS else p


def reale(p: str) -> str:
    return barre(os.path.realpath(barre(p)))


def dentro(percorso: str, cartella: str) -> bool:
    # Il disco del Mac non distingue le maiuscole: ~/.CLAUDE è ~/.claude.
    p, c = barre(percorso).lower(), barre(cartella).lower().rstrip("/")
    return p == c or p.startswith(c + "/")


def letture_da_chiedere(dati: dict) -> list:
    """Che cosa, fra ciò che l'azione nomina, sta in ~/.claude e non è il lavoro del progetto aperto."""
    if dati.get("tool_name") == "apply_patch":  # scrive: la guardano le guardie sui file
        return []
    casa = os.environ.get("HOME") or os.path.expanduser("~")
    cwd = reale(str(dati.get("cwd") or os.getcwd()))
    orsa = reale(str(radice_orsa()))
    orse = {orsa, reale(os.path.join(casa, ".claude"))}
    aperti: list = []

    def libero(p: str) -> bool:
        for o in orse:
            if not dentro(p, o):
                continue
            rel = p[len(o):].strip("/").lower()
            if dentro(rel, "data/todo"):
                return True
            if not aperti:
                aperti.append(progetti_aperti(dati))
            return any(dentro(rel, "data/handoffs/" + s) or rel == "data/memory/progetti/progetto-%s.md" % s
                       for s in aperti[0])
        return True

    trovati = [] if libero(cwd) else [cwd]
    for testo in testi(dati.get("tool_input")):
        # Fra virgolette una barra rovesciata di Windows resta un percorso: si volta invece di toglierla.
        piano = re.sub(r"[\"'\\]", "", barre(testo.replace("\\\n", " ")))
        ricorsivo = dati.get("tool_name") == "Bash" and RICORSIVO.search(piano)
        slug_vero = SLUG_DA_ARTURO.search(piano)
        piano = re.sub(r"\$\{CLAUDE_CONFIG_DIR(?::-[^}]*)?\}|\$CLAUDE_CONFIG_DIR\b", lambda _: orsa, piano)
        piano = re.sub(r"\$\{HOME\}|\$HOME\b", lambda _: barre(casa), piano)
        piano = re.sub(r"\$\{ARTURO_CODICE\}|\$ARTURO_CODICE\b", lambda _: barre(str(RADICE)), piano)
        for m in SCRIPT.finditer(piano):
            if not dentro(piano[:m.start()].split()[-1] if piano[:m.start()].split() else "", str(RADICE)):
                continue
            nome, resto = m.group(1), m.group(2).split()
            lecito = nome in SCRIPT_LIBERI or nome == "arturo" and resto and (
                resto[0] == "todo" or resto[0] == "contesto" and not {"--json", "--anteprima", "--avvio"} & set(resto))
            if not lecito:
                trovati.append("bin/%s %s" % (nome, resto[0] if resto else ""))
        # Un percorso relativo vale dalla cartella della sessione e da ogni cartella in cui il comando entra.
        basi = [cwd]
        for m in re.finditer(r"(?:^|[\s;&|(])(?:cd|pushd)(?:[ \t]+([^\s;&|)]+))?", piano):
            basi.append(reale(os.path.join(basi[-1], barre(os.path.expanduser(m.group(1) or "~")))))
        trovati += [x for x in basi if ricorsivo and any(dentro(o, x) for o in orse)]
        for parola in re.findall(r"[^\s;|&<>()=,`]+", piano):
            if "/" not in parola and not parola.startswith(("~", ".")) and not re.search(r"[*?\[]", parola):
                continue
            if "$" in parola:
                if slug_vero and re.search(r"/data/handoffs/\$\{?SLUG\}?(/|$)", parola):
                    continue
                if ".claude" not in parola.lower() and not any(dentro(parola, o) for o in orse):
                    continue
            interi = [os.path.join(x, barre(os.path.expanduser(parola))) for x in basi]
            for p in [y for x in interi for y in (glob.glob(x)[:200] if re.search(r"[*?\[]", x) else []) or [x]]:
                vero = reale(p)
                # "/.claude/...": il resto di un percorso composto in uno script, come Path.home() / ".claude".
                if not libero(vero) or parola.lower().startswith("/.claude") or (
                        ricorsivo and any(dentro(o, vero) for o in orse)):
                    trovati.append(p)
    return list(dict.fromkeys(trovati))


# --- Le voci -------------------------------------------------------------------------------------------------

def specifico(evento: str, **campi) -> dict:
    return {"hookSpecificOutput": dict({"hookEventName": evento}, **{k: v for k, v in campi.items() if v})}


def giudica(dati: dict) -> "tuple[str, str]":
    """(motivo del blocco o "", contesto per il modello). Uguale per PreToolUse e per PermissionRequest."""
    if CONFERME in json.dumps(dati.get("tool_input"), ensure_ascii=False):
        return "Arturo: la cartella delle conferme la scrive solo Arturo, quando la persona dice sì.", ""
    risposte = hub_tutti("pre", dati)
    negati = [r["motivo"] for r in risposte if r.get("decisione") == "deny"]
    chiesti = [r["motivo"] for r in risposte if r.get("decisione") == "ask"]
    contesto = "\n\n".join(r["contesto"] for r in risposte if r.get("contesto"))
    if negati:
        return "Arturo ha bloccato questa azione: " + "\n".join(negati), contesto
    letture = letture_da_chiedere(dati)
    if letture:
        chiesti.append("questa azione può leggere istruzioni personali, memoria o altri progetti (%s). Quello che Codex "
                       "legge arriva a OpenAI." % ", ".join(letture[:5]))
    return (chiedi(dati, "\n".join(dict.fromkeys(chiesti))) if chiesti else ""), contesto


def pre(dati: dict) -> dict:
    motivo, contesto = giudica(dati)
    if motivo:
        return specifico("PreToolUse", permissionDecision="deny", permissionDecisionReason=motivo)
    comando = (dati.get("tool_input") or {}).get("command")
    if dati.get("tool_name") == "Bash" and isinstance(comando, str) and "ARTURO_CODICE" in comando:
        # Codex non ha CLAUDE_ENV_FILE: la variabile che le skill usano per trovare il codice arriva da qui.
        nuovo = "export ARTURO_CODICE=%s; %s" % (shlex.quote(str(RADICE)), comando)
        return specifico("PreToolUse", permissionDecision="allow", updatedInput={"command": nuovo},
                         additionalContext=contesto)
    return specifico("PreToolUse", additionalContext=contesto) if contesto else {}


def permesso(dati: dict) -> dict:
    motivo, _ = giudica(dict(dati, hook_event_name="PreToolUse"))
    if motivo:
        return specifico("PermissionRequest", decision={"behavior": "deny", "message": motivo})
    return specifico("PermissionRequest", decision={"behavior": "allow"}) if approvata_adesso(dati) else {}


def post(dati: dict) -> dict:
    segna_progetto(dati)
    risposte = hub_tutti("post", dati)
    fuori: dict = {}
    contesto = "\n\n".join(r["contesto"] for r in risposte if r.get("contesto"))
    if contesto:
        fuori = specifico("PostToolUse", additionalContext=contesto)
    blocchi = [r["blocca"] for r in risposte if r.get("blocca") is not None]
    blocchi += [r["motivo"] for r in risposte if r.get("decisione") == "deny"]
    if blocchi:
        fuori.update(decision="block", reason="\n".join(b for b in blocchi if b) or "Arturo: rileggi questo risultato.")
    messaggi = [r["messaggio"] for r in risposte if r.get("messaggio")]
    if messaggi:
        fuori["systemMessage"] = "\n".join(messaggi)
    return fuori


def prompt(dati: dict) -> dict:
    risposta = leggi_risposta(dati)
    r = hub("prompt", dati)
    if r.get("decisione") == "deny":
        return {"decision": "block", "reason": r["motivo"]}
    contesto = "\n\n".join(t for t in (risposta, r.get("contesto")) if t)
    return specifico("UserPromptSubmit", additionalContext=contesto) if contesto else {}


def avvio(dati: dict) -> dict:
    if dati.get("source") == "resume":
        return {}
    pezzi = [(RADICE / "shared" / f).read_text(encoding="utf-8") for f in ("codex.md", "metodo.md")]
    testo = "\n\n".join(pezzi).replace("$ARTURO_CODICE", str(RADICE))
    return specifico("SessionStart", additionalContext=testo)


VOCI = {"pre": pre, "permesso": permesso, "post": post, "prompt": prompt, "avvio": avvio}


def main(argv: list[str]) -> int:
    voce = argv[1] if len(argv) > 1 else ""
    if voce not in VOCI:
        sys.stderr.write("uso: codex.py pre|permesso|post|prompt|avvio\n")
        return 2
    try:
        dati = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        if not isinstance(dati, dict) or not dati:
            raise ValueError("evento vuoto")
        fuori = VOCI[voce](dati)
    except Exception as e:  # noqa: BLE001 - un guasto non deve mai diventare un via libera
        sys.stderr.write("Arturo non è riuscito a controllare questa azione (%s: %s), quindi non parte. Dillo alla "
                         "persona.\n" % (type(e).__name__, str(e)[:200]))
        return 2 if voce in ("pre", "permesso") else 1
    if fuori:
        sys.stdout.write(json.dumps(fuori, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv))
