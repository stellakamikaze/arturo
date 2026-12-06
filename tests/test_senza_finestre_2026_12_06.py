#!/usr/bin/env python3
"""FW02 (6/12/2026): su Windows ogni figlio di bin/aggiornamenti.py parte con CREATE_NO_WINDOW.

Il controllo orario di Volta gira con pythonw e chiama "aggiornamenti.py applica". Il figlio
"claude plugin marketplace update" è un programma da console: senza il flag Windows gli apriva
una finestra di Terminal, una volta all'ora, sullo schermo della persona.

Il test carica il modulo e intercetta _winapi.CreateProcess: legge i flag veri che Windows riceve.
Fuori da Windows esce con 0 e lo dice.
"""
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

CREATE_NO_WINDOW = 0x08000000
DETACHED_PROCESS = 0x00000008


def main() -> int:
    if os.name != "nt":
        print("SALTATO: solo Windows")
        return 0
    import _winapi

    percorso = Path(__file__).resolve().parent.parent / "bin" / "aggiornamenti.py"
    spec = importlib.util.spec_from_file_location("aggiornamenti_fw02", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)

    visti = []
    vero = _winapi.CreateProcess

    def spia(*args):
        visti.append(args[5])
        return vero(*args)

    _winapi.CreateProcess = spia
    try:
        subprocess.run(["cmd", "/c", "exit"], capture_output=True, timeout=30)
        subprocess.run(["cmd", "/c", "exit"], capture_output=True, timeout=30, creationflags=DETACHED_PROCESS)
    finally:
        _winapi.CreateProcess = vero

    errori = []
    if len(visti) != 2:
        errori.append(f"attesi 2 processi, visti {len(visti)}")
    for i, flag in enumerate(visti):
        if not flag & CREATE_NO_WINDOW:
            errori.append(f"figlio {i}: manca CREATE_NO_WINDOW (flag {flag:#x})")
        if flag & DETACHED_PROCESS:
            errori.append(f"figlio {i}: DETACHED_PROCESS resta (flag {flag:#x})")
    for e in errori:
        print("FALLITO FW02:", e)
    if not errori:
        print("OK FW02: ogni figlio di aggiornamenti.py parte senza finestra")
    return 1 if errori else 0


if __name__ == "__main__":
    sys.exit(main())
