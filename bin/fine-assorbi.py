#!/usr/bin/env python3
"""Decide se /fine può fare suo un salvataggio automatico (revisione del 4/12/2026, rilievo n. 27).

Quando una sessione si chiude senza /fine, bin/salva-automatico.py scrive un handoff con la marca
"- Salvato: in automatico". Il /fine dopo lo leggeva e lo rinominava sempre come handoff suo. Con più sessioni
sullo stesso progetto quel salvataggio era spesso di un'altra sessione ancora aperta, o di un altro progetto: il
punto di ripresa di quel lavoro finiva dentro un filone diverso. È l'unica copia della regola: commands/fine.md
(FASE 4) lancia questo script, e nessun altro testo la ripete (Cosa togliere, doppione 4).

Il salvataggio diventa l'handoff di questa sessione (ASSORBI, uscita 0) solo se:
  1. è di questa stessa sessione (la riga "- Sessione:" è l'id di questa), per esempio dopo una ripresa;
  2. oppure è del progetto di questo /fine (la riga "- Nome:") ed è stato scritto prima dell'inizio di questa
     sessione: è la sessione chiusa prima di questa, e questa la continua.
In ogni altro caso (un altro progetto, un salvataggio scritto mentre questa sessione era già aperta, nessuna
trascrizione di questa sessione per saperlo) esce 1 con SOLO LETTURA: /fine lo legge e scrive un handoff nuovo.
Un file senza la marca o illeggibile esce 2.

Con --verso FILE lo spostamento lo fa lui, e la riga comincia con ASSORBITO (#7504, 12/12/2026). Prima lo faceva
Claude con un mv, minuti dopo: due sessioni leggevano tutte e due ASSORBI per lo stesso salvataggio. Ora chi arriva
secondo non trova più il file ed esce 1. Il file spostato prende l'id di questa sessione e la riga "- Assorbito da
/fine, era della sessione <id>": con quella bin/salva-automatico.py non lo riscrive se il /fine resta a metà.

Con --rotazione decide quale handoff di oggi riscrive il fine leggero (shared/fine-rotazione.md). Stampa
"RISCRIVI: <file>" o "NUOVO: <motivo>", sempre con uscita 0. Riscrive quello con "- Rotazione: <oggi>" che è di
questa sessione; oppure dello stesso filone (la chiave di index-rigenera.py, uguale anche se il nome è scritto in
altro modo) e scritto prima che questa sessione si aprisse. Nel dubbio NUOVO: due file si uniscono, uno riscritto
è perso (#7503, 12/12/2026: prima bastava la data, e il secondo filone del giorno cancellava il primo).

Uso: python3 bin/fine-assorbi.py --handoff FILE --slug SLUG [--verso FILE] [--sessione ID] [--projects DIR]
     python3 bin/fine-assorbi.py --rotazione --slug SLUG [--filone NOME] [--cartella DIR] [--sessione ID]
"""
from __future__ import annotations

import argparse
import glob
import importlib.util
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent / "hooks"))
from radici import radice_orsa, scrivi_atomico, slug_progetto  # noqa: E402

MARCA = "- Salvato: in automatico"
ASSORBITO = "- Assorbito da /fine"  # la stessa riga di bin/salva-automatico.py


def campo(testo: str, nome: str) -> str:
    """Il valore della riga "- <nome>: valore" dell'handoff, fino al primo " / "."""
    m = re.search(rf"(?m)^- {re.escape(nome)}:[ \t]*(.*?)[ \t]*$", testo)
    return m.group(1).split(" / ", 1)[0].strip() if m else ""


def inizio_sessione(sid: str, projects: str) -> float | None:
    """L'ora del primo record con un timestamp nella trascrizione della sessione, in secondi epoch."""
    for percorso in sorted(glob.glob(os.path.join(projects, "*", f"{glob.escape(sid)}.jsonl"))):
        try:
            with open(percorso, encoding="utf-8", errors="replace") as righe:
                for riga in righe:
                    try:
                        ts = json.loads(riga).get("timestamp")
                    except (ValueError, AttributeError):
                        continue
                    if isinstance(ts, str) and ts:
                        try:
                            return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
                        except ValueError:
                            continue
        except OSError:
            continue
    return None


def decidi(handoff: Path, slug: str, sid: str, projects: str) -> tuple:
    """(uscita, riga): 0 ASSORBI, 1 SOLO LETTURA, 2 non è un salvataggio automatico."""
    try:
        testo = handoff.read_text(encoding="utf-8", errors="replace")
        scritto = handoff.stat().st_mtime
    except OSError:
        return 2, f"NON LEGGIBILE: {handoff}"
    if MARCA not in testo.splitlines():
        return 2, f"NON AUTOMATICO: {handoff}"
    sua = campo(testo, "Sessione")
    if sid and sua == sid:
        return 0, f"ASSORBI: {handoff} (salvataggio di questa sessione)"
    nome = campo(testo, "Nome")
    if nome and slug and slug_progetto(nome) != slug_progetto(slug):
        return 1, f"SOLO LETTURA: {handoff} (è del progetto {nome}, non di {slug})"
    inizio = inizio_sessione(sid, projects) if sid else None
    if inizio is None:
        return 1, f"SOLO LETTURA: {handoff} (senza la trascrizione di questa sessione non so se è di un'altra)"
    if scritto >= inizio:
        return 1, f"SOLO LETTURA: {handoff} (scritto mentre questa sessione era aperta: è di un'altra sessione)"
    return 0, f"ASSORBI: {handoff} (la sessione chiusa prima di questa, senza /fine)"


def sposta(handoff: Path, verso: Path, sid: str) -> tuple:
    """(uscita, riga): porta il salvataggio nell'handoff di questa sessione. os.rename riesce a una sessione sola."""
    if verso.exists():
        return 1, f"SOLO LETTURA: {handoff} ({verso.name} esiste già)"
    try:
        os.rename(str(handoff), str(verso))
    except FileNotFoundError:
        return 1, f"SOLO LETTURA: {handoff} (non c'è più: l'ha preso un'altra sessione)"
    except OSError as e:
        return 1, f"SOLO LETTURA: {handoff} (non si sposta: {e.strerror or e})"
    testo = verso.read_text(encoding="utf-8", errors="replace")
    era = campo(testo, "Sessione") or "ignota"
    if sid:
        testo = re.sub(r"(?m)^- Sessione:.*$", lambda _: f"- Sessione: {sid}", testo, count=1)
    if not re.search(rf"(?m)^{re.escape(ASSORBITO)}", testo):
        testo = testo.replace(MARCA, f"{MARCA}\n{ASSORBITO}, era della sessione {era}", 1)
    scrivi_atomico(verso, testo)
    return 0, f"ASSORBITO: {verso} (era {handoff.name}, la sessione chiusa prima di questa, senza /fine)"


def rotazione(cartella: Path, slug: str, filone: str, sid: str, projects: str) -> str:
    """La riga per il fine leggero: RISCRIVI col file del filo di questa sessione, o NUOVO col motivo."""
    spec = importlib.util.spec_from_file_location("index_rigenera", str(Path(__file__).with_name("index-rigenera.py")))
    ir = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ir)
    oggi = []
    for f in sorted(cartella.glob("HANDOFF_*.md"), key=lambda p: p.name, reverse=True):
        try:
            testo, scritto = f.read_text(encoding="utf-8", errors="replace"), f.stat().st_mtime
        except OSError:
            continue
        if campo(testo, "Rotazione") == datetime.now().strftime("%Y-%m-%d"):
            oggi.append((f, testo, scritto))
    for f, testo, _ in oggi:
        if sid and campo(testo, "Sessione") == sid:
            return f"RISCRIVI: {f}"
    chiave = ir.chiave(slug, f"## Progetto\n- Filone: {filone}\n" if filone else "")
    stessi = [x for x in oggi if ir.chiave(slug, x[1]) == chiave]
    if not stessi:
        return f"NUOVO: nessuna rotazione di oggi per {chiave}"
    f, _, scritto = stessi[0]
    inizio = inizio_sessione(sid, projects) if sid else None
    if inizio is None:
        return f"NUOVO: senza la trascrizione di questa sessione non so se {f.name} è di un'altra"
    if scritto >= inizio:
        return f"NUOVO: {f.name} è di un'altra sessione, scritto mentre questa era aperta"
    return f"RISCRIVI: {f}"


def main(argv: list) -> int:
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    cosa = ap.add_mutually_exclusive_group(required=True)
    cosa.add_argument("--handoff")
    cosa.add_argument("--rotazione", action="store_true")
    ap.add_argument("--filone", default="")
    ap.add_argument("--cartella", default="")
    ap.add_argument("--slug", default="")
    ap.add_argument("--verso", default="")
    ap.add_argument("--sessione", default=os.environ.get("CLAUDE_CODE_SESSION_ID", ""))
    ap.add_argument("--projects", default="")
    a = ap.parse_args(argv)
    projects = a.projects or str(radice_orsa() / "projects")
    if a.rotazione:
        slug = a.slug.strip()
        cartella = Path(a.cartella) if a.cartella else radice_orsa() / "data" / "handoffs" / slug
        print(rotazione(cartella, slug, a.filone.strip(), a.sessione.strip(), projects))
        return 0
    uscita, riga = decidi(Path(a.handoff), a.slug.strip(), a.sessione.strip(), projects)
    if uscita == 0 and a.verso:
        uscita, riga = sposta(Path(a.handoff), Path(a.verso), a.sessione.strip())
    print(riga)
    return uscita


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
