#!/usr/bin/env python3
"""Trova un nome libero per l'handoff di /fine (segnalazione n. 122, #7162, 7/12/2026).

Il nome è HANDOFF_<data>_<ora-minuto>.md. Due sessioni dello stesso progetto che lanciano /fine nello stesso minuto
calcolavano lo stesso nome, e la seconda sovrascriveva l'handoff della prima senza avviso. Il formato resta quello
che leggono contesto.py, unisci.py e index-rigenera.py: niente secondi nel nome.

Con --prenota (commands/fine.md, FASE 4) il nome resta della sessione (#7504, 12/12/2026). Il file nasce minuti
dopo, quando Claude lo scrive, e fino ad allora un'altra sessione trovava lo stesso minuto ancora libero. La
prenotazione è un file nascosto accanto, .HANDOFF_<...>.md.lock, creato in modo esclusivo, con dentro l'id della
sessione. Il .lock resta fuori dal ramo sync e da git. Nell'ordine:
  1. un handoff che porta già la riga "- Sessione: <questa>" vale ancora: /fine rilanciato riscrive il suo;
  2. una prenotazione di questa sessione nell'ultima ora vale ancora;
  3. altrimenti il primo minuto senza un handoff e senza la prenotazione di un'altra sessione.
Una prenotazione scade dopo un giorno, o quando il suo handoff esiste.

Uso: python3 bin/handoff-nome.py [--prenota] CARTELLA_HANDOFF [--sessione ID]
     stampa il solo nome del file, senza cartella.
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

SCADENZA = 24 * 3600  # una prenotazione più vecchia l'ha lasciata un /fine mai finito
RIPRESA = 3600  # oltre un'ora il nome prenotato direbbe un'ora sbagliata


def segno(handoff: Path) -> Path:
    """Il file della prenotazione di un handoff."""
    return handoff.with_name(f".{handoff.name}.lock")


def eta(s: Path) -> float | None:
    """I secondi dalla prenotazione, o None se non c'è."""
    try:
        return time.time() - s.stat().st_mtime
    except OSError:
        return None


def prenotato(handoff: Path) -> bool:
    """Vero se una prenotazione non scaduta tiene questo nome."""
    e = eta(segno(handoff))
    return e is not None and e < SCADENZA


def libero(cartella: Path, adesso: datetime) -> str:
    quando = adesso.replace(second=0, microsecond=0)
    for _ in range(24 * 60):
        nome = f"HANDOFF_{quando:%Y-%m-%d_%H-%M}.md"
        if not (cartella / nome).exists() and not prenotato(cartella / nome):
            return nome
        quando += timedelta(minutes=1)
    raise SystemExit("handoff-nome: nessun minuto libero nelle prossime 24 ore")


def togli(s: Path) -> None:
    try:
        s.unlink()
    except OSError:
        pass


def della_sessione(cartella: Path, sid: str) -> str:
    """Il nome dell'handoff più recente che porta già la riga di questa sessione, o ""."""
    for p in sorted(cartella.glob("HANDOFF_*.md"), key=lambda q: q.name, reverse=True) if sid else []:
        try:
            if f"- Sessione: {sid}" in p.read_text(encoding="utf-8", errors="replace").splitlines():
                return p.name
        except OSError:
            continue
    return ""


def prenota(cartella: Path, adesso: datetime, sid: str) -> str:
    gia = della_sessione(cartella, sid)
    if gia:
        return gia
    mia = ""
    for s in sorted(cartella.glob(".HANDOFF_*.md.lock")):
        nome, e = s.name[1:-len(".lock")], eta(s)
        if e is None:
            continue
        if e >= SCADENZA or (cartella / nome).exists():
            togli(s)
            continue
        try:
            di = s.read_text(encoding="utf-8", errors="replace").strip()
        except OSError:
            continue
        if sid and di == sid:
            if e < RIPRESA:
                mia = nome
            else:
                togli(s)
    if mia:
        return mia
    quando = adesso.replace(second=0, microsecond=0)
    for _ in range(24 * 60):
        p = cartella / f"HANDOFF_{quando:%Y-%m-%d_%H-%M}.md"
        quando += timedelta(minutes=1)
        if p.exists():
            continue
        try:
            with open(segno(p), "x", encoding="utf-8", newline="\n") as f:
                f.write(sid + "\n")
        except FileExistsError:
            continue
        except OSError:  # una cartella dove non si scrive: il nome esce lo stesso, senza prenotazione
            return libero(cartella, adesso)
        if p.exists():  # nato fra il controllo e la prenotazione
            togli(segno(p))
            continue
        return p.name
    raise SystemExit("handoff-nome: nessun minuto libero nelle prossime 24 ore")


def main() -> int:
    ap = argparse.ArgumentParser(prog="handoff-nome.py", add_help=True)
    ap.add_argument("cartella")
    ap.add_argument("--prenota", action="store_true")
    ap.add_argument("--sessione", default=os.environ.get("CLAUDE_CODE_SESSION_ID", ""))
    a = ap.parse_args()
    cartella = Path(a.cartella).expanduser()
    print(prenota(cartella, datetime.now(), a.sessione.strip()) if a.prenota else libero(cartella, datetime.now()))
    return 0


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252 (#7451)
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
