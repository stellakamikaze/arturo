#!/usr/bin/env python3
"""Riavvia una sessione in background di Claude Code dopo un aggiornamento di Arturo (#7650, 18/12/2026).

  riavvia-sessione.py controlla ID SESSIONE   una riga JSON: {"puo": bool, "pronto": bool}. `puo` dice se il job ID
                                              esiste, è in background e tiene proprio SESSIONE; `pronto` se un
                                              rilascio firmato aspetta una chiusura vera
  riavvia-sessione.py avvia ID SESSIONE       lancia `esegui` staccato e torna subito
  riavvia-sessione.py esegui ID SESSIONE      installa il rilascio pronto, poi `claude respawn ID`

Lo lancia il mod (skills/arturo/hooks/rotazione), mai la persona. Il compito da riprendere sta nel file di
file_compito(): senza quel file, o col file vuoto, il riavvio è annullato.

Perché un processo staccato: `claude respawn` lanciato dalla sessione su se stessa la ferma e muore con lei,
quindi la sessione non riparte (provato su Claude Code 2.1.352). Le variabili CLAUDE* della sessione si tolgono,
salvo CLAUDE_CONFIG_DIR. Su Windows il riavvio non è provato: `puo` è falso e resta la riapertura a mano.
Solo libreria standard, Python 3.8 o successivo.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import List, Optional

sys.path.insert(0, str(Path(os.path.realpath(__file__)).parent))
import aggiornamenti  # noqa: E402

NOME = re.compile(r"^[A-Za-z0-9][\w-]*$")
ATTESA_VIVA = float(os.environ.get("ARTURO_RIAVVIO_ATTESA", "15"))


def file_compito(ident: str) -> Path:
    return aggiornamenti.radice() / "cache" / f"rotazione-riavvio-{ident}.json"


def ambiente() -> dict:
    tolte = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE") or k == "CLAUDE_CONFIG_DIR"}
    return tolte


def claude(*argomenti: str, timeout: int = 60) -> subprocess.CompletedProcess:
    comando = [aggiornamenti.programma_claude(), *argomenti]
    try:
        return subprocess.run(comando, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=timeout, stdin=subprocess.DEVNULL, env=ambiente())
    except (OSError, subprocess.SubprocessError) as errore:
        return subprocess.CompletedProcess(comando, 1, "", str(errore))


def voce(ident: str) -> Optional[dict]:
    """La riga del job in `claude agents --json`, solo se è una sessione in background viva."""
    try:
        voci = json.loads(claude("agents", "--json").stdout)
    except ValueError:
        return None
    for v in voci if isinstance(voci, list) else []:
        if isinstance(v, dict) and v.get("id") == ident and v.get("kind") == "background" and v.get("pid"):
            return v
    return None


def puo(ident: str, sessione: str) -> bool:
    """CLAUDE_JOB_DIR passa anche a un `claude` lanciato dentro la sessione: senza il confronto con l'id della
    conversazione, quel figlio riavvierebbe la sessione che l'ha lanciato."""
    v = voce(ident)
    return bool(v) and v.get("sessionId") == sessione


def rilascio_pronto() -> bool:
    r = aggiornamenti.radice()
    stato = aggiornamenti.leggi(aggiornamenti.file_stato(r))
    return stato.get("stato") == "pronto" and bool(stato.get("versione")) and not aggiornamenti.manuali(r)


def registra(riga: str) -> None:
    try:
        f = aggiornamenti.radice() / "session-env" / "riavvio-sessione.log"
        f.parent.mkdir(parents=True, exist_ok=True)
        prima = f.read_text(encoding="utf-8").splitlines()[-40:] if f.exists() else []
        f.write_text("\n".join([*prima, f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {riga}"]) + "\n", encoding="utf-8")
    except OSError:
        pass


def installa() -> None:
    """Il rilascio pronto si installa prima del riavvio: la sessione torna in due secondi, e l'installazione della
    chiusura finirebbe dopo. ARTURO_ATTESA_MAX=0: qui nessun processo sta per chiudersi, non c'è da aspettare."""
    comando = [sys.executable, str(Path(os.path.realpath(aggiornamenti.__file__))), "applica"]
    if not aggiornamenti.modo_plugin():
        comando.append("--avvio")
    try:
        p = subprocess.run(comando, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=150,
                           stdin=subprocess.DEVNULL, env=dict(ambiente(), ARTURO_ATTESA_MAX="0", ARTURO_STACCATO="1"))
        registra(f"installazione prima del riavvio: rc={p.returncode}")
    except (OSError, subprocess.SubprocessError) as errore:
        registra(f"installazione prima del riavvio: {str(errore)[:160]}")


def annullato(ident: str) -> bool:
    try:
        return not file_compito(ident).read_text(encoding="utf-8").strip()
    except OSError:
        return True


def esegui(ident: str, sessione: str) -> int:
    if rilascio_pronto():
        installa()
    vecchia = voce(ident)
    # La persona può aver scritto, o fatto /clear a mano, mentre il rilascio si installava.
    if annullato(ident) or not vecchia or vecchia.get("sessionId") != sessione:
        registra(f"{ident}: riavvio annullato")
        return 1
    for giro in (1, 2):
        p = claude("respawn", ident)
        registra(f"{ident}: respawn {giro} rc={p.returncode} {(p.stdout + p.stderr).strip()[:160]}")
        limite = time.monotonic() + ATTESA_VIVA
        while time.monotonic() < limite:
            nuova = voce(ident)
            if nuova and nuova.get("pid") != vecchia.get("pid"):
                registra(f"{ident}: riavviata")
                return 0
            time.sleep(1)
    registra(f"{ident}: NON RIPARTITA, si riapre con `claude respawn {ident}`")
    return 1


def avvia(ident: str, sessione: str) -> int:
    opzioni = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL,
               "cwd": str(Path.home()), "env": ambiente(), "start_new_session": True}
    try:
        subprocess.Popen([sys.executable, os.path.realpath(__file__), "esegui", ident, sessione], **opzioni)
    except OSError as errore:
        print(str(errore), file=sys.stderr)
        return 1
    return 0


def main(argv: List[str]) -> int:
    if len(argv) != 3 or argv[0] not in ("controlla", "avvia", "esegui") or not all(NOME.match(a) for a in argv[1:]):
        print(__doc__)
        return 2
    modo, ident, sessione = argv
    if modo == "controlla":
        si = os.name != "nt" and puo(ident, sessione)
        print(json.dumps({"puo": si, "pronto": si and rilascio_pronto()}))
        return 0
    if os.name == "nt":
        return 1
    return avvia(ident, sessione) if modo == "avvia" else esegui(ident, sessione)


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main(sys.argv[1:]))
