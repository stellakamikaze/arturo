#!/usr/bin/env python3
"""Le guardie della persona: una regola sua che si vede in un comando, in un file o in una risposta (#7526, 17/12/2026).

Perché esiste: una regola nel CLAUDE.md è un suggerimento, e a volte la stessa correzione torna dopo il sì. Se la
regola si riconosce da un testo ("le date in forma 4/11", "mai il file originale"), un controllo la fa rispettare.
Riscritto da hookify di Anthropic (claude-plugins-official, licenza Apache-2.0, docs/crediti.md): stessa idea, un file
solo, e ogni guardia nasce come avviso.

Le guardie stanno in <config>/personale/guardie.json e le scrive solo `arturo guardia` (bin/guardie_persona.py). Ognuna
ha un nome, la regola, dove guarda, l'espressione che cerca, l'eccezione facoltativa e l'azione:
  comando    il comando Bash, prima che giri        avvisa: Claude legge la regola    blocca: il comando non parte
  file       il percorso di un file da scrivere     come sopra
  testo      il testo nuovo di un file              come sopra
  prompt     il messaggio della persona             avvisa soltanto: un messaggio suo non si ferma mai
  risposta   l'ultimo testo del turno (continua.py) avvisa: una riga alla persona     blocca: Claude la corregge, una volta

Non è una protezione: se il file è rotto, se un'espressione non si legge o se il tempo finisce, il lavoro va avanti. I
pericoli li fermano le guardie di Arturo. Il comando `arturo guardia` non si ferma mai, altrimenti una guardia sbagliata
impedirebbe di togliersi. Ogni scatto lascia nome, ora e azione in cache/guardie-persona/registro.jsonl, mai il testo.

Gira in hub.py (voci `pre` e `prompt`). Solo libreria standard, Python 3.8+. Banco: tests/test_guardia_persona.py.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from radici import radice_orsa  # noqa: E402

DOVE = ("comando", "file", "testo", "prompt", "risposta")
AZIONI = ("avvisa", "blocca")
TETTO_TESTO = 20_000        # battute lette: un'espressione lenta su un file enorme terrebbe fermo il lavoro
REGISTRO_TETTO = 100_000
SCRIVONO = {"Edit", "MultiEdit", "Write", "NotebookEdit"}
# Solo il comando intero: con un ;, un & o un | accanto la guardia guarda tutto.
COMANDO_SUO = re.compile(r"^\s*(?:python3?\s+)?[\"']?[^\s;&|\"'`()]*\barturo[\"']?\s+guardia\b[^;&|`$\n]*$")


def file_guardie() -> Path:
    return Path(str(radice_orsa())) / "personale" / "guardie.json"


def file_registro() -> Path:
    return Path(str(radice_orsa())) / "cache" / "guardie-persona" / "registro.jsonl"


def valida(g) -> bool:
    if not isinstance(g, dict) or g.get("dove") not in DOVE or g.get("azione") not in AZIONI:
        return False
    if not all(isinstance(g.get(k), str) and g[k].strip() for k in ("nome", "regola", "cerca")):
        return False
    try:
        re.compile(g["cerca"])
        re.compile(str(g.get("salvo") or ""))
    except re.error:
        return False
    return True


def leggi() -> list:
    """Le guardie che si possono usare; una riga rotta non ferma le altre."""
    try:
        dati = json.loads(file_guardie().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    voci = dati.get("guardie") if isinstance(dati, dict) else None
    return [g for g in voci if valida(g)] if isinstance(voci, list) else []


def scatta(g: dict, testo: str) -> bool:
    testo = str(testo or "")[:TETTO_TESTO]
    modo = re.IGNORECASE | re.MULTILINE
    if not re.search(g["cerca"], testo, modo):
        return False
    return not (g.get("salvo") and re.search(g["salvo"], testo, modo))


def campi(dati: dict) -> dict:
    """Cosa guardare in un evento: {dove: testo}."""
    evento, strumento = dati.get("hook_event_name"), str(dati.get("tool_name") or "")
    if evento == "UserPromptSubmit":
        return {"prompt": str(dati.get("prompt") or "")}
    inp = dati.get("tool_input")
    if evento != "PreToolUse" or not isinstance(inp, dict):
        return {}
    if strumento == "Bash":
        comando = str(inp.get("command") or "")
        return {} if COMANDO_SUO.match(comando) else {"comando": comando}
    if strumento in SCRIVONO:
        pezzi = [inp.get(k) for k in ("content", "new_string", "new_source")]
        modifiche = inp.get("edits")
        pezzi += [m.get("new_string") for m in modifiche if isinstance(m, dict)] if isinstance(modifiche, list) else []
        percorso = str(inp.get("file_path") or inp.get("notebook_path") or "").replace("\\", "/")
        return {"file": percorso, "testo": "\n".join(p for p in pezzi if isinstance(p, str))}
    return {}


def scattate(visti: dict) -> list:
    return [g for g in leggi() if g["dove"] in visti and scatta(g, visti[g["dove"]])]


def registra(guardie: list, sessione) -> None:
    try:
        f = file_registro()
        f.parent.mkdir(parents=True, exist_ok=True)
        if f.is_file() and f.stat().st_size > REGISTRO_TETTO:
            os.replace(str(f), str(f) + ".1")
        with f.open("a", encoding="utf-8") as h:
            for g in guardie:
                h.write(json.dumps({"quando": time.strftime("%Y-%m-%dT%H:%M:%S"), "nome": g["nome"], "dove": g["dove"],
                                    "azione": g["azione"], "sid": str(sessione or "")[:64]}, ensure_ascii=False) + "\n")
    except OSError:
        pass


def frase(g: dict) -> str:
    return f"GUARDIA DELLA PERSONA \"{g['nome']}\": {g['regola']}"


def fine_turno(testo: str, sessione) -> tuple:
    """(motivo del block, messaggio alla persona) per la risposta che chiude il turno. La chiama continua.py."""
    prese = scattate({"risposta": testo})
    if not prese:
        return "", ""
    registra(prese, sessione)
    ferme = [frase(g) for g in prese if g["azione"] == "blocca"]
    if ferme:
        return "\n".join(ferme) + "\nLa tua risposta non la rispetta: riscrivila giusta, senza parlare della guardia.", ""
    return "", "\n".join(f"Guardia \"{g['nome']}\": la risposta non rispetta la tua regola. {g['regola']}" for g in prese)


def main() -> None:
    dati = json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}")
    if not isinstance(dati, dict):
        return
    evento = dati.get("hook_event_name")
    prese = scattate(campi(dati))
    if not prese:
        return
    registra(prese, dati.get("session_id"))
    uscita = {"hookEventName": evento}
    ferme = [g for g in prese if g["azione"] == "blocca" and evento == "PreToolUse"]
    if ferme:
        uscita["permissionDecision"] = "deny"
        uscita["permissionDecisionReason"] = "\n".join(frase(g) for g in ferme) + (
            "\nLa persona ha chiesto di fermarti qui: rispetta la regola e riprova. Non aggirarla con un altro strumento.")
    else:
        uscita["additionalContext"] = "\n".join(frase(g) for g in prese) + (
            "\nÈ un avviso, niente è stato fermato: " + ("tieni conto della regola nella risposta."
                                                        if evento == "UserPromptSubmit" else
                                                        "se il passo non rispetta la regola, correggilo subito."))
    sys.stdout.write(json.dumps({"hookSpecificOutput": uscita}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001 - una regola di stile rotta non ferma il lavoro
        pass
