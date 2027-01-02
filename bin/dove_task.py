#!/usr/bin/env python3
"""arturo progetti dove: dove la persona tiene i suoi task, una scelta sola per tutti i progetti.

Uso: arturo progetti dove [--json]
     arturo progetti dove computer [--descrizione "…"] [--json]
     arturo progetti dove database --descrizione "…" --campi '{"titolo": "Nome", …}' [--strumento Notion] [--json]

La chiede Volta al primo "Nuovo progetto" (#6982, 26/12/2026) e poi mostra una riga sola. Qui la scelta si legge e si
scrive, in ~/.claude/data/todo/dove.json, accanto ai todo.
  - fonte: il nome della fonte esterna già collegata (docs/fonte-task.md), dalla riga `nome = …` di fonte-task.local;
    senza quella riga "il tuo database". Con una fonte collegata la scelta è già fatta: scrivere esce 2.
  - scelta: "computer", "database" o null se la persona non ha ancora risposto.
  - "database" ricorda la descrizione e i campi che la persona ha approvato su un esempio inventato. A collegarlo è
    `arturo collega` (#6982): finché non c'è una fonte, i task restano nell'archivio di Arturo.
  - una descrizione con dentro una password o una chiave non si salva: il file entra nelle copie di ~/.claude.

Uscita --json: {versione, fonte, scelta, strumento, descrizione, campi, quando}. Un rifiuto: {fatto: false, rifiuto, codice}.
Volta guarda se questo file c'è per fare la domanda.
Exit: 0 · 2 rifiuto, niente scritto · 3 uso sbagliato.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
from pathlib import Path

QUI = Path(os.path.realpath(__file__)).parent
sys.path.insert(0, str(QUI))
import todo_store as ts  # noqa: E402

VERSIONE = 1
SCELTE = ("computer", "database")
PARTI = ("titolo", "progetto", "scadenza", "stato")
DESCRIZIONE_MAX = 1500
CAMPO_MAX = 60
USO = "uso: arturo progetti dove [computer|database] [--descrizione …] [--campi JSON] [--strumento …] [--json]"


def percorso() -> Path:
    return ts.percorso().with_name("dove.json")


def fonte():
    """Il nome della fonte esterna collegata, o None se i task stanno nell'archivio di Arturo."""
    return (ts.nome_detto_fonte() or "il tuo database") if ts.comando_fonte() else None


def leggi() -> dict:
    """La scelta salvata, più la fonte vera. Un file che manca o è rotto vale come nessuna scelta."""
    try:
        d = json.loads(percorso().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    d = d if isinstance(d, dict) and d.get("scelta") in SCELTE else {}
    campi = d.get("campi") if isinstance(d.get("campi"), dict) else None
    return {"versione": VERSIONE, "fonte": fonte(), "scelta": d.get("scelta"), "strumento": str(d.get("strumento") or ""),
            "descrizione": str(d.get("descrizione") or ""), "campi": campi, "quando": str(d.get("quando") or "")}


def rifiuta(codice: int, testo: str, come_json: bool) -> int:
    if come_json:
        print(json.dumps({"fatto": False, "rifiuto": testo, "codice": codice}, ensure_ascii=False))
    print(f"Errore: {testo}", file=sys.stderr)
    return codice


def campi_validi(testo: str):
    """I campi approvati, ripuliti: {parte: nome o None}. None se il JSON non è un oggetto o manca il titolo."""
    try:
        d = json.loads(testo)
    except ValueError:
        return None
    if not isinstance(d, dict):
        return None
    campi = {p: (" ".join(ts.pulisci(d[p]).split())[:CAMPO_MAX] or None) if isinstance(d.get(p), str) else None for p in PARTI}
    return campi if campi["titolo"] else None


def scrivi(scelta: str, valori: dict, come_json: bool) -> int:
    di = fonte()
    if di:
        return rifiuta(2, f"i task stanno già in {di}: per cambiare, togli {ts.nome_fonte()}", come_json)
    descrizione = ts.pulisci(valori.get("--descrizione", "")).strip()
    strumento = " ".join(ts.pulisci(valori.get("--strumento", "")).split())[:CAMPO_MAX]
    if len(descrizione) > DESCRIZIONE_MAX:
        return rifiuta(3, f"la descrizione è lunga più di {DESCRIZIONE_MAX} caratteri", come_json)
    campi = None
    if scelta == "database":
        campi = campi_validi(valori.get("--campi", ""))
        if not descrizione or not campi:
            return rifiuta(3, "un database vuole --descrizione e --campi, col campo del titolo", come_json)
    import segnala  # noqa: PLC0415
    if segnala.segreti_trovati("\n".join([descrizione, strumento, *[v for v in (campi or {}).values() if v]])):
        return rifiuta(2, "nella descrizione sembra esserci una password o una chiave: toglila e riprova", come_json)
    dati = {"versione": VERSIONE, "scelta": scelta, "strumento": strumento, "descrizione": descrizione, "campi": campi,
            "quando": dt.datetime.now().astimezone().isoformat(timespec="seconds")}
    f = percorso()
    try:
        with ts.Lucchetto(f):
            ts.scrivi_json_atomico(f, dati)
    except (OSError, ts.ErroreTodo) as e:
        return rifiuta(2, f"la scelta non è salvata: {e}", come_json)
    letto = leggi()
    if letto["scelta"] != scelta or letto["descrizione"] != descrizione or letto["campi"] != campi:
        return rifiuta(2, "la scelta non si rilegge dal file", come_json)
    mostra(letto, come_json)
    return 0


def mostra(d: dict, come_json: bool) -> None:
    if come_json:
        print(json.dumps(d, ensure_ascii=False))
    elif d["fonte"]:
        print(f"I task vanno in: {d['fonte']}")
    else:
        poi = f" ({d['strumento'] or 'il database'} descritto, non ancora collegato)" if d["scelta"] == "database" else ""
        print("I task vanno in: questo computer" + poi + ("" if d["scelta"] else ", di serie: nessuno ha ancora scelto"))


def main(argv: list) -> int:
    come_json, scelta, valori = False, None, {}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--json":
            come_json = True
        elif a in ("--descrizione", "--campi", "--strumento"):
            i += 1
            if i >= len(argv):
                return rifiuta(3, USO, come_json)
            valori[a] = argv[i]
        elif scelta is None and a in SCELTE:
            scelta = a
        else:
            return rifiuta(3, USO, come_json or "--json" in argv)
        i += 1
    if scelta is None:
        if valori:
            return rifiuta(3, USO, come_json)
        mostra(leggi(), come_json)
        return 0
    return scrivi(scelta, valori, come_json)


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
