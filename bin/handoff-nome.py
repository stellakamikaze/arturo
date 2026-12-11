#!/usr/bin/env python3
"""Trova un nome libero per l'handoff di /fine (segnalazione n. 122, #7162, 7/12/2026).

Il nome è HANDOFF_<data>_<ora-minuto>.md. Due sessioni dello stesso progetto che lanciano /fine nello stesso minuto
calcolavano lo stesso nome, e la seconda sovrascriveva l'handoff della prima senza avviso. commands/fine.md
(FASE 4) lancia questo script quando il file del minuto di adesso esiste già e non è della sessione: lo script
stampa il primo minuto libero dopo. Il formato resta quello che leggono contesto.py, unisci.py e
index-rigenera.py: niente secondi nel nome.

Uso: python3 bin/handoff-nome.py CARTELLA_HANDOFF   stampa il solo nome del file, senza cartella.
"""
from __future__ import annotations

import sys
from datetime import datetime, timedelta
from pathlib import Path


def libero(cartella: Path, adesso: datetime) -> str:
    quando = adesso.replace(second=0, microsecond=0)
    for _ in range(24 * 60):
        nome = f"HANDOFF_{quando:%Y-%m-%d_%H-%M}.md"
        if not (cartella / nome).exists():
            return nome
        quando += timedelta(minutes=1)
    raise SystemExit("handoff-nome: nessun minuto libero nelle prossime 24 ore")


def main() -> int:
    if len(sys.argv) != 2:
        print("uso: python3 bin/handoff-nome.py CARTELLA_HANDOFF", file=sys.stderr)
        return 2
    print(libero(Path(sys.argv[1]).expanduser(), datetime.now()))
    return 0


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252 (#7451)
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
