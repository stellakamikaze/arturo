#!/usr/bin/env python3
"""prova: riconosce le sessioni di prova, cioè le sessioni nate da una sonda, da un banco o da una prova dal vivo.

Il marcatore è il nome della sessione: comincia con `prova-` (#5877, prima /revisione del 17/11/2026: sul
MacBook circa 30 sessioni di prova su 143 in 7 giorni, e Volta mandava /fine a una prova).

  claude --bg --name prova-5877 "Rispondi solo: ok"          nasce marcata
  python3 ~/.claude/bin/prova.py                             questa sessione è di prova?
  python3 ~/.claude/bin/prova.py --elimina                   se lo è, claude rm fra 30 secondi

Chi lo legge:
- /fine (FASE 0): una sessione di prova non scrive handoff, todo né memoria, e si elimina da sola;
- Volta (passoCongedo di sessioni.js, stesso prefisso): alla chiusura niente /fine, solo stop e claude rm;
- bin/revisione.py estrai: la salta, e conta quante ne ha saltate.

Conta solo il nome dato a mano: l'ultimo record custom-title del transcript, che scrivono --name e /rename.
Il nome che Claude Code inventa da sé sta in agent-name e nel campo name di `claude agents --json`: una sessione
vera nata in una cartella prova o su un compito "prova…" si chiama prova-… da sola, e /fine la eliminava senza
handoff né memoria (#6321, stesso difetto del B1 di Volta, #6245). `claude agents --json` serve solo a
--elimina, per l'id del lavoro in background. Uscita: 0 di prova, 1 non di prova, 2 id o transcript assenti.
Solo libreria standard.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
sys.path.append(str(Path(os.path.realpath(__file__)).parent.parent / "hooks"))
from radici import radice_orsa  # noqa: E402

PREFISSO = "prova-"
MARCATO = re.compile(r"^\s*prova-", re.I)
try:  # secondi: il turno di /fine finisce prima che claude rm fermi la sessione; il banco lo accorcia
    ATTESA_RM = max(0, min(600, int(os.environ.get("ARTURO_PROVA_ATTESA") or 30)))
except ValueError:
    ATTESA_RM = 30
ATTESA_CLAUDE = 6  # secondi di attesa della CLI mentre npm la reinstalla (#6683, come hooks/titolo-sessione.py)


def e_prova(nome) -> bool:
    return isinstance(nome, str) and bool(MARCATO.match(nome))


def nome_da_record(r) -> str:
    """Il nome dato a mano in un record del transcript (custom-title), o "". agent-name non conta: è il nome
    che Claude Code inventa da sé (#6321)."""
    if isinstance(r, dict) and r.get("type") == "custom-title":
        return str(r.get("customTitle") or "")
    return ""


def nome_da_transcript(file) -> str:
    """L'ultimo nome dato a mano nel transcript: /rename lo cambia, e conta quello di adesso."""
    nome = ""
    try:
        with open(file, encoding="utf-8", errors="replace") as righe:
            for line in righe:
                if '"custom-title"' not in line:
                    continue
                try:
                    n = nome_da_record(json.loads(line))
                except ValueError:
                    continue
                if n:
                    nome = n
    except OSError:
        return ""
    return nome


def _cerca_claude() -> str:
    dato = os.environ.get("ARTURO_CLAUDE") or ""
    scelto = (shutil.which(dato) if dato else None) or shutil.which("claude")
    if scelto:
        return scelto
    for cartella in (Path.home() / ".local" / "bin", radice_orsa() / "local"):
        for nome in (("claude.exe", "claude.cmd") if os.name == "nt" else ("claude",)):
            if (cartella / nome).is_file():
                return str(cartella / nome)
    return ""


_SENZA_CLAUDE = []  # pieno dopo un'attesa andata a vuoto: la seconda chiamata non aspetta di nuovo


def programma_claude(attesa: float = ATTESA_CLAUDE) -> str:
    """La CLI di Claude Code, o "". Se manca, riprova ogni 0,2 s per `attesa` secondi: l'aggiornatore di Claude
    Code la reinstalla con npm e il link manca per 4-5 s, e la sessione di prova restava viva (#6683)."""
    scade = time.monotonic() + (0 if _SENZA_CLAUDE else attesa)
    while True:
        trovato = _cerca_claude()
        if trovato:
            return trovato
        if time.monotonic() >= scade:
            _SENZA_CLAUDE.append(True)
            return ""
        time.sleep(0.2)


def voce_agents(sid: str) -> dict:
    """La riga di `claude agents --json` di questa sessione, o {} (CLI assente, lenta, sessione non elencata)."""
    claude = programma_claude()
    if not claude:
        return {}
    try:
        p = subprocess.run([claude, "agents", "--json"], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=20)
        dati = json.loads(p.stdout or "[]")
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return {}
    elenco = dati if isinstance(dati, list) else (dati.get("sessions") or []) if isinstance(dati, dict) else []
    for s in elenco:
        if isinstance(s, dict) and s.get("sessionId") == sid:
            return s
    return {}


def trova_transcript(sid: str, projects: Path) -> str:
    trovati = glob.glob(os.path.join(str(projects), "*", f"{glob.escape(sid)}.jsonl"))
    return trovati[0] if trovati else ""


def radice_projects() -> Path:
    return radice_orsa() / "projects"


def elimina_dopo(claude: str, lavoro: str) -> bool:
    """claude rm del lavoro in background fra ATTESA_RM secondi, in un processo staccato da questa sessione."""
    if not re.fullmatch(r"[0-9A-Za-z-]{4,64}", lavoro or ""):
        return False
    try:
        if os.name == "nt":
            comando = ["powershell", "-NoProfile", "-Command",
                       f"Start-Sleep -Seconds {ATTESA_RM}; & '{claude}' rm {lavoro}"]
            subprocess.Popen(comando, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             creationflags=0x08000000 | 0x00000200)  # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP: con DETACHED_PROCESS ogni figlio a console apre una finestra (FW01)
        else:
            subprocess.Popen(["sh", "-c", f'sleep {ATTESA_RM}; "$0" rm "$1"', claude, lavoro],
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
    except OSError:
        return False
    return True


def main(argv: list) -> int:
    ap = argparse.ArgumentParser(prog="prova.py", description="Questa sessione è una sessione di prova?")
    ap.add_argument("--session", default=os.environ.get("CLAUDE_CODE_SESSION_ID", ""))
    ap.add_argument("--projects", help="default: ~/.claude/projects")
    ap.add_argument("--elimina", action="store_true", help="se è di prova e in background: claude rm fra poco")
    a = ap.parse_args(argv)
    sid = (a.session or "").strip()
    if not sid:
        print("prova: manca l'id di sessione (CLAUDE_CODE_SESSION_ID o --session)")
        return 2
    file = trova_transcript(sid, Path(a.projects) if a.projects else radice_projects())
    if not file:
        print(f"prova: transcript non trovato per {sid[:8]}")
        return 2
    nome = nome_da_transcript(file)
    if not e_prova(nome):
        print(f"prova: no · nome dato {nome or '(nessuno)'}")
        return 1
    riga = f"prova: sì · nome {nome}"
    if a.elimina:
        voce = voce_agents(sid)
        lavoro = str(voce.get("id") or "") if voce.get("kind") == "background" else ""
        if not lavoro:
            riga += " · interattiva: niente da eliminare, chiudila"
        elif elimina_dopo(programma_claude(), lavoro):
            riga += f" · claude rm {lavoro} fra {ATTESA_RM} secondi"
        else:
            riga += f" · claude rm {lavoro} non è partito: lancialo a mano"
    print(riga)
    return 0


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252 (#7451)
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
