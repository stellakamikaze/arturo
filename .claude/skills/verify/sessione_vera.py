#!/usr/bin/env python3
"""Una sessione vera di Claude Code con l'Arturo di questo ramo, e cosa è successo dentro.

  sessione_vera.py "RICHIESTA" [--modello haiku] [--turni 6] [--strumenti Bash,Read,Skill] [--permetti REGOLA ...]
              [--cartella DIR] [--tieni]

Genera il plugin dal ramo (bin/impacchetta.py) e apre `claude -p` con quello, senza le impostazioni della persona, come
fa tests/scelta_skill.py: il plugin installato e gli hook della sua config restano fuori. Il login è quello vero, quindi
la sessione costa quota. Gira in una cartella vuota, o in --cartella, con telemetria e memoria spente e senza server MCP.
Stampa skill e strumenti chiamati, gli hook per evento col loro esito, i rifiuti dei permessi e l'ultima risposta.
Esce 1 se la sessione fallisce o se un hook esce con un codice diverso da 0 e 2 (2 è una guardia che ferma).
--tieni lascia il plugin e gli eventi (uscita.jsonl), e ne stampa la cartella. Solo libreria standard, Python 3.8.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Dict, List

RADICE = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RADICE / "tests"))
sys.dont_write_bytecode = True
import esegui_gate  # noqa: E402
import pulizia  # noqa: E402
import scelta_skill  # noqa: E402

TETTO = 600


def eventi(uscita: str) -> List[Dict]:
    letti = []
    for riga in uscita.splitlines():
        try:
            letti.append(json.loads(riga))
        except ValueError:
            continue
    return [e for e in letti if isinstance(e, dict)]


def racconta(visti: List[Dict]) -> int:
    """Stampa cosa è successo; restituisce quanti hook sono usciti male."""
    strumenti = [p for e in visti if e.get("type") == "assistant" for p in (e.get("message") or {}).get("content") or []
                 if isinstance(p, dict) and p.get("type") == "tool_use"]
    for p in strumenti:
        print(f"strumento: {p.get('name')} {json.dumps(p.get('input'), ensure_ascii=False)[:200]}")
    conta: Counter = Counter()
    male = 0
    for e in visti:
        # "cancelled" è un hook in sfondo che la fine della sessione ha chiuso: non è un errore dell'hook.
        if e.get("subtype") != "hook_response" or e.get("outcome") == "cancelled":
            continue
        codice = e.get("exit_code")
        conta[(e.get("hook_name"), codice)] += 1
        if codice not in (0, 2):
            male += 1
            print(f"HOOK ROSSO {e.get('hook_name')} exit {codice}: {(e.get('stderr') or e.get('stdout') or '')[-400:]}")
        elif codice == 2 or '"permissionDecision"' in (e.get("stdout") or ""):
            print(f"guardia {e.get('hook_name')}: {(e.get('stdout') or e.get('stderr') or '').strip()[:400]}")
    print("hook: " + (", ".join(f"{nome} x{n} exit {codice}" for (nome, codice), n in conta.items()) or "nessuno"))
    return male


def main() -> int:
    p = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    p.add_argument("richiesta")
    p.add_argument("--modello", default="haiku")
    p.add_argument("--turni", type=int, default=6)
    p.add_argument("--strumenti", default="Bash,Read,Skill", help="gli unici strumenti della sessione")
    p.add_argument("--permetti", nargs="*", default=[], help='regole di permesso, es. "Bash(git status:*)"')
    p.add_argument("--cartella", type=Path, help="la cartella di lavoro (di serie: una nuova, vuota)")
    p.add_argument("--tieni", action="store_true")
    a = p.parse_args()
    claude = shutil.which("claude")
    if not claude:
        raise SystemExit("FAIL: claude non è nel PATH")
    base = Path(tempfile.mkdtemp(prefix="arturo-sessione-"))
    lavoro = (a.cartella or base / "lavoro").resolve()
    lavoro.mkdir(parents=True, exist_ok=True)
    try:
        plugin = scelta_skill.impacchetta(base)
        comando = [claude, "-p", a.richiesta, "--model", a.modello, "--max-turns", str(a.turni), "--tools", a.strumenti,
                   "--setting-sources", "project,local", "--plugin-dir", str(plugin), "--strict-mcp-config",
                   "--no-session-persistence", "--include-hook-events", "--output-format", "stream-json", "--verbose"]
        if a.permetti:
            comando += ["--allowedTools", *a.permetti]
        # Le variabili della sessione che lancia (ARTURO_CODICE, l'id, il terminale) porterebbero al codice installato.
        env = esegui_gate.ambiente_pulito()
        if os.environ.get("CLAUDE_CONFIG_DIR"):  # lì sta il login
            env["CLAUDE_CONFIG_DIR"] = os.environ["CLAUDE_CONFIG_DIR"]
        env.update(ARTURO_TELEMETRIA="0", ARTURO_MEMORIA="0", ARTURO_AGGIORNAMENTI="manuali", ARTURO_BANCHI_AVVIO="0")
        try:
            r = subprocess.run(comando, cwd=str(lavoro), env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=TETTO)
        except subprocess.TimeoutExpired:
            print(f"FAIL: oltre {TETTO} secondi")
            return 1
        (base / "uscita.jsonl").write_text(r.stdout, encoding="utf-8")
        visti = eventi(r.stdout)
        male = racconta(visti)
        fine = next((e for e in reversed(visti) if e.get("type") == "result"), {})
        for n in fine.get("permission_denials") or []:
            print(f"permesso negato: {n.get('tool_name')} {json.dumps(n.get('tool_input'), ensure_ascii=False)[:200]}")
        print(f"risposta: {str(fine.get('result') or '').strip()[:1500]}")
        buona = r.returncode == 0 and fine.get("subtype") == "success"
        if not buona:
            print(f"FAIL: claude esce {r.returncode}, esito {fine.get('subtype')}: {r.stderr[-600:]}")
        print(f"SESSIONE {'verde' if buona and not male else 'rossa'} · {a.modello} · hook rossi={male}")
        return 0 if buona and not male else 1
    finally:
        progetto = scelta_skill.cartella_progetto(lavoro)
        for vuota in (progetto / "memory", progetto):
            try:
                vuota.rmdir()  # solo se è vuota
            except OSError:
                pass
        if a.tieni:
            print(f"cartella: {base}")
        else:
            pulizia.togli(base)


if __name__ == "__main__":
    sys.exit(main())
