#!/usr/bin/env python3
"""HP01-HP05: hooks/herdr-permesso.py, lo stato verso Herdr dopo un permesso accettato (#7037, causa B, 9/12/2026).

Dopo il sì a un permesso nessun evento arrivava fino a PostToolUse: un comando lungo approvato a mano restava
"Ti aspetta" in Volta per tutta la sua durata. Ogni caso lancia un finto claude (un processo Python con il suo
<CLAUDE_CONFIG_DIR>/sessions/<pid>.json), che lancia l'hook vero come figlio e poi fa ciò che fa claude dopo
la risposta della persona. herdr-stato.sh è finto: scrive lo stato e HERDR_STATO_DA in un file.

HP01 permesso accettato: la shell del comando (shell-snapshots) parte e Herdr riceve blocked, poi working, con
     HERDR_STATO_DA uguale al PID di claude. L'hook esce in meno di 2 s.
HP02 permesso negato: la trascrizione cresce e il sorvegliante esce senza mandare working, anche se poi parte
     una shell.
HP03 una shell già viva prima del permesso (comando in background) non conta come comando approvato.
HP04 fuori da Herdr (senza HC_TERMINAL_ID né CLAUDE_JOB_DIR) e nel figlio di titolo-sessione: solo blocked.
HP05 settings.json lancia herdr-permesso.py su PermissionRequest al posto di herdr-stato.sh blocked.

Sulla base senza herdr-permesso.py sono rossi tutti. Solo libreria standard, solo macOS e Linux (serve ps).
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from salti_windows import dichiara  # noqa: E402

CASI = ["HP01", "HP02", "HP03", "HP04", "HP05"]
REPO = Path(__file__).resolve().parents[1]

FINTO = "#!/bin/sh\ncat >/dev/null 2>&1\nprintf '%s %s\\n' \"$1\" \"${HERDR_STATO_DA:-}\" >> \"$HERDR_FINTO\"\n"

# Il finto claude. argv: hook, trascrizione, modo. Scrive il suo sessions/<pid>.json, lancia l'hook come
# figlio con l'ingresso di PermissionRequest, poi fa ciò che chiede il modo.
CLAUDE = r'''
import json, os, subprocess, sys, time
hook, trascrizione, modo = sys.argv[1], sys.argv[2], sys.argv[3]
sessioni = os.path.join(os.environ["CLAUDE_CONFIG_DIR"], "sessions")
os.makedirs(sessioni, exist_ok=True)
open(os.path.join(sessioni, f"{os.getpid()}.json"), "w").write("{}")
SHELL = ["sh", "-c", "sleep 4; true # shell-snapshots/snapshot-zsh"]
vecchia = subprocess.Popen(SHELL) if modo == "preesistente" else None
time.sleep(0.3)
ingresso = json.dumps({"session_id": "s1", "transcript_path": trascrizione, "hook_event_name": "PermissionRequest"})
t0 = time.monotonic()
subprocess.run([sys.executable, hook], input=ingresso, text=True, timeout=10)
print(f"DURATA {time.monotonic() - t0:.2f}", flush=True)
time.sleep(1.2)
if modo == "nega":
    open(trascrizione, "a").write('{"type":"user","tool_result":"rifiutato"}\n')
    time.sleep(1.2)
    figlia = subprocess.Popen(SHELL)
elif modo in ("accetta", "fuori"):
    figlia = subprocess.Popen(SHELL)
time.sleep(2.0)
'''


def lancia(casa: Path, modo: str, env_extra: dict) -> tuple[str, list[list[str]], int]:
    """Rende (uscita del finto claude, righe dello stato finto, PID del finto claude)."""
    stati = casa / "herdr.txt"
    if stati.exists():
        stati.unlink()
    trascrizione = casa / "trascrizione.jsonl"
    trascrizione.write_text('{"type":"assistant"}\n', encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if k not in ("HC_TERMINAL_ID", "CLAUDE_JOB_DIR", "ARTURO_TITOLO_FIGLIO")}
    env.update({"CLAUDE_CONFIG_DIR": str(casa / "orsa"), "HERDR_FINTO": str(stati)}, **env_extra)
    p = subprocess.Popen([sys.executable, "-c", CLAUDE, str(casa / "hooks" / "herdr-permesso.py"), str(trascrizione), modo],
                         env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    uscita, _ = p.communicate(timeout=30)
    time.sleep(1.0)  # il sorvegliante si accorge che claude è morto al passo dopo
    righe = [r.split() for r in stati.read_text(encoding="utf-8").splitlines()] if stati.is_file() else []
    return uscita, righe, p.pid


def prova(hooks: Path) -> list[str]:
    rossi = []
    if not (hooks / "herdr-permesso.py").is_file():
        return [f"{c} ROSSO: hooks/herdr-permesso.py non c'è" for c in CASI]
    with tempfile.TemporaryDirectory() as t:
        casa = Path(t)
        shutil.copytree(str(hooks), str(casa / "hooks"), ignore=shutil.ignore_patterns("__pycache__"))
        (casa / "hooks" / "herdr-stato.sh").write_text(FINTO, encoding="utf-8")
        dentro = {"HC_TERMINAL_ID": "t-hp"}

        uscita, righe, pid = lancia(casa, "accetta", dentro)
        durata = next((float(r.split()[1]) for r in uscita.splitlines() if r.startswith("DURATA")), 99.0)
        stati = [r[0] for r in righe]
        if stati != ["blocked", "working"]:
            rossi.append(f"HP01 ROSSO: permesso accettato, Herdr riceve {stati}, atteso ['blocked', 'working']")
        elif righe[1][1:] != [str(pid)]:
            rossi.append(f"HP01 ROSSO: working con HERDR_STATO_DA {righe[1][1:]}, atteso {pid}")
        elif durata >= 2:
            rossi.append(f"HP01 ROSSO: l'hook dura {durata} s, deve uscire subito")

        _, righe, _ = lancia(casa, "nega", dentro)
        if [r[0] for r in righe] != ["blocked"]:
            rossi.append(f"HP02 ROSSO: permesso negato, Herdr riceve {[r[0] for r in righe]}, atteso ['blocked']")

        _, righe, _ = lancia(casa, "preesistente", dentro)
        if [r[0] for r in righe] != ["blocked"]:
            rossi.append(f"HP03 ROSSO: shell già viva, Herdr riceve {[r[0] for r in righe]}, atteso ['blocked']")

        for nome, env in (("fuori da Herdr", {}), ("figlio di titolo-sessione", dict(dentro, ARTURO_TITOLO_FIGLIO="1"))):
            _, righe, _ = lancia(casa, "fuori", env)
            if [r[0] for r in righe] != ["blocked"]:
                rossi.append(f"HP04 ROSSO: {nome}, Herdr riceve {[r[0] for r in righe]}, atteso ['blocked']")
                break

    impostazioni = hooks.parent / "settings.json"
    comandi = [h.get("command", "") for m in json.loads(impostazioni.read_text(encoding="utf-8"))
               .get("hooks", {}).get("PermissionRequest", []) for h in m.get("hooks", [])]
    if not any("herdr-permesso.py" in c for c in comandi) or any("herdr-stato.sh" in c for c in comandi):
        rossi.append(f"HP05 ROSSO: PermissionRequest lancia {comandi}, atteso herdr-permesso.py")
    return rossi


def main() -> int:
    if os.name == "nt" or not shutil.which("ps"):
        for caso in CASI:
            dichiara(caso, "serve ps (macOS o Linux)")
        return 0
    rossi = prova(REPO / "hooks")
    for r in rossi:
        print(r)
    print(f"herdr_permesso: {len(CASI) - len(rossi)}/{len(CASI)} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
