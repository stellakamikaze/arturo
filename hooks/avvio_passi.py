#!/usr/bin/env python3
"""Esegue in un solo processo i passi Python dell'avvio (hooks/session-start.sh), al posto di un python3 per passo.

Perché: l'avvio lanciava una dozzina di python3 in fila. Su Windows ognuno costa 0,07-0,3 s solo per partire, e
l'avvio durava 4 s a macchina ferma e 7,7 s in mediana nelle sessioni vere, oltre il tetto di 7,5 s in più di metà
degli avvii (misura del 5/12/2026 sui transcript di un PC Windows). Qui ogni passo gira come `__main__` dal bytecode in
cache, con nel_processo.lancia, come in hooks/hub.py (#6492).

Uso: avvio_passi.py PASSO [PASSO ...], e ogni PASSO è `--passo [OPZIONE ...] [CHIAVE=VALORE ...] FILE [ARG ...]`.
Opzioni del passo, prima delle variabili:
  --stdin        il passo riceve lo stdin di questo processo (il JSON di Claude Code); gli altri uno stdin vuoto,
                 come quando session-start.sh lo aveva già letto;
  --config       l'esito del passo è quello di controlla-config.py: le righe e il codice passano al passo --deriva;
  --deriva       riceve ARTURO_CONFIG_CONTROLLATA e ARTURO_CONFIG_RIGHE se il passo --config è finito con 0 o 1;
  --riserva=T    se il passo non stampa niente, o il suo file manca, stampa T.
Le variabili valgono solo per quel passo. Un file che manca si salta in silenzio, come `[ -f X ] && python3 X`.
Lo stdout di ogni passo esce subito, riga per riga: il tetto di session-start.sh tiene le righe già uscite.
Lo stderr si butta, come il `2>/dev/null` di prima. Un passo che si rompe non ferma gli altri.

Solo libreria standard, Python 3.8 o successivo.
"""
from __future__ import annotations

import os
import sys

QUI = os.path.dirname(os.path.abspath(__file__))
if QUI not in sys.path:
    sys.path.insert(0, QUI)
import nel_processo  # noqa: E402


def leggi_passi(argv):
    """Divide argv in passi. Torna una lista di dict con opzioni, ambiente, file e argomenti."""
    passi, corrente = [], None
    for a in argv:
        if a == "--passo":
            corrente = {"opzioni": set(), "riserva": None, "ambiente": {}, "file": None, "argomenti": []}
            passi.append(corrente)
            continue
        if corrente is None:
            continue
        if corrente["file"] is None:
            if a in ("--stdin", "--config", "--deriva"):
                corrente["opzioni"].add(a[2:])
                continue
            if a.startswith("--riserva="):
                corrente["riserva"] = a[len("--riserva="):]
                continue
            chiave, uguale, valore = a.partition("=")
            if uguale and chiave and chiave.replace("_", "").isalnum() and not chiave[0].isdigit() \
                    and "/" not in chiave and "\\" not in chiave:
                corrente["ambiente"][chiave] = valore
                continue
            corrente["file"] = a
        else:
            corrente["argomenti"].append(a)
    return [p for p in passi if p["file"]]


def scrivi(testo: bytes) -> None:
    if not testo:
        return
    try:
        sys.stdout.buffer.write(testo)
        sys.stdout.buffer.flush()
    except (BrokenPipeError, OSError):
        # Il tetto di session-start.sh ha smesso di leggere: nessuno vede più le righe, ci si ferma.
        raise SystemExit(0)


def main(argv) -> int:
    passi = leggi_passi(argv)
    payload = b""
    if any("stdin" in p["opzioni"] for p in passi) and not sys.stdin.isatty():
        try:
            payload = sys.stdin.buffer.read()
        except OSError:
            payload = b""
    config = None  # (codice, righe) di controlla-config.py
    for p in passi:
        codice, out = 1, b""
        if os.path.isfile(p["file"]):
            ambiente = dict(p["ambiente"])
            if "deriva" in p["opzioni"] and config is not None and config[0] in (0, 1):
                ambiente["ARTURO_CONFIG_CONTROLLATA"] = "1"
                ambiente["ARTURO_CONFIG_RIGHE"] = config[1]
            try:
                codice, out, _err, _scaduto = nel_processo.lancia(
                    p["file"], p["argomenti"], payload if "stdin" in p["opzioni"] else b"", ambiente)
            except Exception:
                codice, out = 1, b""
        elif not p["riserva"]:
            continue
        if "config" in p["opzioni"]:
            # Come CONFIG_RIGHE=$(...) in bash: senza i ritorni a capo finali.
            config = (codice, out.decode("utf-8", "replace").rstrip("\n"))
        if out.strip():
            scrivi(out if out.endswith(b"\n") else out + b"\n")
        elif p["riserva"]:
            scrivi(p["riserva"].encode("utf-8") + b"\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
