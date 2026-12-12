#!/usr/bin/env python3
"""Lo stato verso Herdr quando Claude chiede un permesso (#7037, causa B, 9/12/2026).

PermissionRequest segna "blocked": Claude aspetta il sì della persona. Dopo il sì nessun evento arriva fino a
PostToolUse, cioè fino alla fine del comando. Un comando lungo approvato a mano restava "Ti aspetta" in Volta
per tutta la sua durata. Questo hook segna "blocked" come prima, poi lascia un sorvegliante staccato:
- se il processo claude della sessione apre una shell nuova del tool Bash (il comando approvato parte),
  manda "working" e esce;
- se la trascrizione cresce (un no, o uno strumento breve già finito), esce senza mandare niente: lo stato
  dopo lo manda PostToolUse o lo Stop;
- esce anche quando claude muore o dopo TETTO_S.
Fuori da Herdr, in un figlio di titolo-sessione e su Windows (niente ps) fa solo ciò che faceva prima.
Solo libreria standard.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from radici import radice_orsa  # noqa: E402

PASSO_S = 0.5
TETTO_S = 30 * 60
ANTENATI = 6


def stato(parola: str, ingresso: str, da: int = 0) -> None:
    """Lancia herdr-stato.sh accanto a questo file. `da` è il PID da cui cercare il tty fra gli antenati."""
    script = os.path.join(os.path.dirname(os.path.realpath(__file__)), "herdr-stato.sh")
    sh = shutil.which("sh")
    if not sh or not os.path.isfile(script):
        return
    env = dict(os.environ)
    if da > 1:
        env["HERDR_STATO_DA"] = str(da)
    try:
        subprocess.run([sh, script, parola], input=ingresso, text=True, encoding="utf-8", env=env, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=3)
    except (OSError, subprocess.SubprocessError):
        pass


def processi() -> tuple[dict, dict]:
    """padre[pid] e figli[pid] = [(pid, comando)] da ps. Vuoti se ps non risponde."""
    try:
        uscita = subprocess.run(["ps", "-A", "-o", "pid=,ppid=,command="], stdin=subprocess.DEVNULL,
                                capture_output=True, text=True, timeout=2).stdout
    except (OSError, subprocess.SubprocessError):
        return {}, {}
    padre, figli = {}, {}
    for r in uscita.splitlines():
        p = r.split(None, 2)
        if len(p) >= 2 and p[0].isdigit() and p[1].isdigit():
            padre[int(p[0])] = int(p[1])
            figli.setdefault(int(p[1]), []).append((int(p[0]), p[2] if len(p) > 2 else ""))
    return padre, figli


def claude_di(pid: int, padre: dict) -> int:
    """Il processo claude della sessione: il primo antenato con <radice>/sessions/<pid>.json. 0 se manca."""
    sessioni = Path(str(radice_orsa())) / "sessions"
    for _ in range(ANTENATI):
        if pid <= 1:
            return 0
        if (sessioni / f"{pid}.json").is_file():
            return pid
        pid = padre.get(pid, 0)
    return 0


def shell(figli: dict, claude: int) -> set:
    """Le shell del tool Bash figlie di claude: hanno lo snapshot (shell-snapshots) nel comando."""
    return {f for f, c in figli.get(claude, []) if "shell-snapshots" in c}


def misura(percorso: str) -> int:
    try:
        return os.path.getsize(percorso) if percorso else -1
    except OSError:
        return -1


def sorveglia(claude: int, prima: set, trascrizione: str, misura0: int, ingresso: str,
              tetto: float = TETTO_S, passo: float = PASSO_S) -> str:
    """Il ciclo del sorvegliante. Rende l'esito: "working", "trascrizione", "morto" o "tetto"."""
    fine = time.monotonic() + tetto
    while time.monotonic() < fine:
        time.sleep(passo)
        padre, figli = processi()
        if claude not in padre:
            return "morto"
        if shell(figli, claude) - prima:
            stato("working", ingresso, claude)
            return "working"
        if misura(trascrizione) != misura0:
            return "trascrizione"
    return "tetto"


def main() -> int:
    ingresso = sys.stdin.buffer.read().decode("utf-8", "replace") if not sys.stdin.isatty() else ""
    if len(sys.argv) > 1 and sys.argv[1] == "--sorveglia":
        try:
            claude, trascrizione, misura0 = int(sys.argv[2]), sys.argv[3], int(sys.argv[4])
            prima = {int(x) for x in sys.argv[5].split(",") if x}
        except (IndexError, ValueError):
            return 0
        sorveglia(claude, prima, trascrizione, misura0, ingresso)
        return 0
    stato("blocked", ingresso)
    if not (os.environ.get("HC_TERMINAL_ID") or os.environ.get("CLAUDE_JOB_DIR")):
        return 0
    if os.environ.get("ARTURO_TITOLO_FIGLIO") or os.name == "nt" or not shutil.which("ps"):
        return 0
    padre, figli = processi()
    claude = claude_di(os.getppid(), padre)
    if not claude:
        return 0
    try:
        trascrizione = str(json.loads(ingresso).get("transcript_path") or "")
    except (ValueError, AttributeError):
        trascrizione = ""
    prima = ",".join(str(f) for f in sorted(shell(figli, claude)))
    argomenti = [sys.executable, os.path.realpath(__file__), "--sorveglia", str(claude), trascrizione,
                 str(misura(trascrizione)), prima]
    try:
        p = subprocess.Popen(argomenti, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, text=True, encoding="utf-8", start_new_session=True)
        p.stdin.write(ingresso)
        p.stdin.close()
    except (OSError, ValueError):
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
