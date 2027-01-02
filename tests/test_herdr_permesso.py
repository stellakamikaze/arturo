#!/usr/bin/env python3
"""HP01-HP05: hooks/herdr-permesso.py, lo stato verso Herdr dopo un permesso accettato (#7037, causa B, 9/12/2026).

Dopo il sì a un permesso nessun evento arrivava fino a PostToolUse: un comando lungo approvato a mano restava
"Ti aspetta" in Volta per tutta la sua durata. Ogni caso lancia un finto claude (un processo Python con il suo
<CLAUDE_CONFIG_DIR>/sessions/<pid>.json), che lancia l'hook vero come figlio e poi fa ciò che fa claude dopo
la risposta della persona. herdr-stato.sh è finto: scrive lo stato e HERDR_STATO_DA in un file.

HP01 permesso accettato: la shell del comando (shell-snapshots) parte e Herdr riceve blocked, poi working, con
     HERDR_STATO_DA uguale al PID di claude. L'hook esce in meno di 2 s.
HP02 permesso negato: la trascrizione riceve il risultato e il sorvegliante esce senza mandare working, anche se
     poi parte una shell con lo stesso comando. È anche il caso di una versione che non scrive "call-started".
HP03 una shell già viva prima del permesso (comando in background) non conta come comando approvato.
HP04 fuori da Herdr (senza HC_TERMINAL_ID né CLAUDE_JOB_DIR) e nel figlio di titolo-sessione: solo blocked.
HP05 settings.json lancia herdr-permesso.py su PermissionRequest al posto di herdr-stato.sh blocked.

Dal 24/12/2026 le righe della trascrizione (il falso "Ti aspetta" dopo il sì):
HP06 la riga "call-started" del permesso, fra altre righe e senza shell: working. Vale anche per uno strumento
     senza comando (Edit).
HP07 righe che non dicono niente del permesso (allegati, testo): resta blocked, e la shell che parte dopo conta.
HP08 "call-started" e risultato di un altro strumento dello stesso messaggio: né working né uscita. Poi parte il
     suo: working.
HP09 lo stesso comando due volte. Chiesto insieme: working solo quando sono partiti tutti e due. Già eseguito
     prima del permesso, o rimasto senza risposta in un turno di prima: non conta.
HP10 "call-started" scritta a metà quando il sorvegliante legge: working quando la riga è intera.
HP11 un subagent: vale la sua trascrizione, non quella della sessione, che intanto cresce. Il suo comando parte:
     working. Il suo comando negato: niente.
HP12 una shell senza shell-snapshots col comando del permesso conta; una shell con un altro comando no.
HP13 il comando è già finito alla prima lettura: working se Claude lavora ancora (un errore, poi un testo lungo),
     niente se il turno è chiuso o se un altro strumento aspetta il suo permesso.
HP14 una trascrizione di 20 MB: si leggono la coda e le righe nuove, mai tutto il file.

Sulla base senza herdr-permesso.py sono rossi tutti. Solo libreria standard, solo macOS e Linux (serve ps).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from salti_windows import dichiara  # noqa: E402

CASI = [f"HP{n:02d}" for n in range(1, 15)]
REPO = Path(__file__).resolve().parents[1]

FINTO = "#!/bin/sh\ncat >/dev/null 2>&1\nprintf '%s %s\\n' \"$1\" \"${HERDR_STATO_DA:-}\" >> \"$HERDR_FINTO\"\n"

# Il finto claude. argv: hook, ingresso di PermissionRequest, passi. Scrive il suo sessions/<pid>.json, fa i passi
# fino a "permesso", che lancia l'hook come figlio, poi gli altri: cosa fa claude dopo la risposta della persona.
CLAUDE = r'''
import json, os, subprocess, sys, time
hook, ingresso, passi = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
sessioni = os.path.join(os.environ["CLAUDE_CONFIG_DIR"], "sessions")
os.makedirs(sessioni, exist_ok=True)
open(os.path.join(sessioni, f"{os.getpid()}.json"), "w").write("{}")
figlie = []
for cosa, *resto in passi:
    if cosa == "permesso":
        time.sleep(0.3)
        t0 = time.monotonic()
        subprocess.run([sys.executable, hook], input=ingresso, text=True, timeout=10)
        print(f"DURATA {time.monotonic() - t0:.2f}", flush=True)
    elif cosa == "dormi":
        time.sleep(resto[0])
    elif cosa == "attendi":  # un "working" atteso: su un computer carico il sorvegliante può tardare
        fine = time.monotonic() + 10
        while time.monotonic() < fine and "working" not in open(os.environ["HERDR_FINTO"]).read():
            time.sleep(0.1)
        time.sleep(0.6)
    elif cosa == "shell":
        figlie.append(subprocess.Popen(["sh", "-c", resto[0]]))
    elif cosa == "stati":
        f = os.environ["HERDR_FINTO"]
        print("STATI", *[r.split()[0] for r in open(f)], flush=True)
    else:
        with open(cosa, "a") as f:
            f.write(resto[0])
for f in figlie:
    f.kill()
'''

COMANDO = "python3 attesa.py 'due parole' && echo fatto"
CHIESTO = {"command": COMANDO, "description": "prova"}
ISTANTANEA = "sleep 20; true # source shell-snapshots/snapshot-zsh && eval "
SHELL = ["shell", ISTANTANEA + "'python3 attesa.py '\\''due parole'\\'' && echo fatto'"]
PERMESSO, PAUSA, ARRIVA = ["permesso"], ["dormi", 1.3], ["attendi"]


def riga(d: dict) -> str:
    return json.dumps(d) + "\n"


def partito(chi: str, entrata: dict = CHIESTO, nome: str = "Bash") -> str:
    return riga({"type": "call-started", "toolUseId": chi, "name": nome, "input": entrata})


def uso(chi: str, entrata: dict = CHIESTO, nome: str = "Bash") -> str:
    return riga({"type": "assistant", "message": {"stop_reason": "tool_use", "content": [
        {"type": "tool_use", "id": chi, "name": nome, "input": entrata}]}})


def risultato(chi: str) -> str:
    return riga({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": chi, "content": "x"}]}})


def testo(parole: str, fine: "str | None" = None) -> str:
    return riga({"type": "assistant", "message": {"stop_reason": fine, "content": [{"type": "text", "text": parole}]}})


def persona(parole: str) -> str:
    return riga({"type": "user", "message": {"content": parole}})


ALLEGATO = riga({"type": "attachment", "attachment": {}})
# Il corpo di una richiesta ripete strumenti e risultati già visti: non è una riga del turno.
CORPO = riga({"type": "api-request-blob", "message": {"content": [{"type": "tool_result", "tool_use_id": "t1"}]}})


def lancia(hooks: Path, passi, env_extra: "dict | None" = None, chiesto: "dict | None" = None) -> tuple:
    """Rende (stati ricevuti da Herdr, uscita del finto claude, HERDR_STATO_DA, PID del finto claude). `passi` riceve
    il percorso della trascrizione e quello della trascrizione del subagent a1."""
    with tempfile.TemporaryDirectory(prefix="hp-") as t:
        casa = Path(t)
        stati, trascrizione = casa / "herdr.txt", casa / "s1.jsonl"
        agente = casa / "s1" / "subagents" / "agent-a1.jsonl"
        agente.parent.mkdir(parents=True)
        trascrizione.write_text(riga({"type": "assistant"}), encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if k not in ("HC_TERMINAL_ID", "CLAUDE_JOB_DIR", "ARTURO_TITOLO_FIGLIO")}
        env.update({"CLAUDE_CONFIG_DIR": str(casa / "orsa"), "HERDR_FINTO": str(stati)},
                   **({"HC_TERMINAL_ID": "t-hp"} if env_extra is None else env_extra))
        ingresso = dict({"session_id": "s1", "transcript_path": str(trascrizione), "hook_event_name": "PermissionRequest",
                         "tool_name": "Bash", "tool_input": CHIESTO}, **(chiesto or {}))
        p = subprocess.Popen([sys.executable, "-c", CLAUDE, str(hooks / "herdr-permesso.py"), json.dumps(ingresso),
                              json.dumps(passi(str(trascrizione), str(agente)))],
                             env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        uscita, _ = p.communicate(timeout=60)
        time.sleep(1.0)  # il sorvegliante si accorge che claude è morto al passo dopo
        righe = [r.split() for r in stati.read_text(encoding="utf-8").splitlines()] if stati.is_file() else []
        return [r[0] for r in righe], uscita, [r[1:] for r in righe], p.pid


SI, NO = ["blocked", "working"], ["blocked"]
MODIFICA = {"file_path": "/x/b.txt", "old_string": "uno", "new_string": "due", "replace_all": False}
ALTRO = {"command": "ls /x"}
# (caso, nome, passi(t trascrizione, a trascrizione del subagent), stati attesi, ingresso in più)
SCENE = [
    ("HP02", "permesso negato", lambda t, a: [PERMESSO, PAUSA, [t, uso("t1") + risultato("t1")], PAUSA, SHELL, PAUSA], NO, None),
    ("HP03", "shell già viva", lambda t, a: [SHELL, PERMESSO, PAUSA, PAUSA], NO, None),
    ("HP06", "call-started fra altre righe", lambda t, a: [
        PERMESSO, PAUSA, [t, ALLEGATO + partito("t1") + CORPO + uso("t1") + ALLEGATO], ARRIVA], SI, None),
    ("HP06", "call-started di un Edit", lambda t, a: [PERMESSO, PAUSA, [t, partito("t1", MODIFICA, "Edit")], ARRIVA], SI,
     {"tool_name": "Edit", "tool_input": MODIFICA}),
    ("HP07", "righe d'altro", lambda t, a: [PERMESSO, PAUSA, [t, ALLEGATO + testo("ora provo") + uso("t1") + CORPO], PAUSA], NO, None),
    ("HP07", "righe d'altro, poi la shell", lambda t, a: [PERMESSO, PAUSA, [t, ALLEGATO + uso("t1")], PAUSA, SHELL, ARRIVA], SI, None),
    ("HP08", "un altro strumento", lambda t, a: [
        [t, uso("t0", ALTRO)], PERMESSO, PAUSA, [t, partito("t0", ALTRO) + uso("t1") + risultato("t0")], PAUSA], NO, None),
    ("HP08", "un altro strumento, poi il suo", lambda t, a: [
        [t, uso("t0", ALTRO)], PERMESSO, PAUSA, [t, partito("t0", ALTRO) + uso("t1") + risultato("t0")], PAUSA,
        [t, partito("t1")], ARRIVA], SI, None),
    ("HP09", "due uguali, ne parte uno", lambda t, a: [
        [t, uso("t1") + uso("t2")], PERMESSO, PAUSA, [t, partito("t1")], PAUSA], NO, None),
    ("HP09", "due uguali, partono tutti e due", lambda t, a: [
        [t, uso("t1") + uso("t2")], PERMESSO, PAUSA, [t, partito("t1") + risultato("t1")], PAUSA, [t, partito("t2")], ARRIVA], SI, None),
    ("HP09", "uno uguale già eseguito", lambda t, a: [
        [t, partito("t0") + uso("t0") + risultato("t0")], PERMESSO, PAUSA, [t, ALLEGATO], PAUSA], NO, None),
    ("HP09", "uno uguale rimasto senza risposta", lambda t, a: [
        [t, uso("t0") + persona("riprendi")], PERMESSO, PAUSA, [t, partito("t1") + uso("t1")], ARRIVA], SI, None),
    ("HP10", "riga a metà", lambda t, a: [PERMESSO, PAUSA, [t, ALLEGATO + partito("t1")[:60]], PAUSA, ["stati"],
                                          [t, partito("t1")[60:]], ARRIVA], SI, None),
    ("HP11", "subagent, il comando parte", lambda t, a: [
        [a, uso("a1")], PERMESSO, PAUSA, [t, risultato("t9") + partito("t8", ALTRO)], PAUSA, SHELL, ARRIVA], SI, {"agent_id": "a1"}),
    ("HP11", "subagent, comando negato", lambda t, a: [
        [a, uso("a1")], PERMESSO, PAUSA, [a, risultato("a1")], PAUSA, SHELL, PAUSA], NO, {"agent_id": "a1"}),
    ("HP12", "shell senza snapshot", lambda t, a: [PERMESSO, PAUSA, ["shell", "sleep 20; true && eval '" + "python3 attesa.py "
                                                   "'\\''due parole'\\'' && echo fatto'"], ARRIVA], SI, None),
    ("HP12", "shell di un altro comando", lambda t, a: [PERMESSO, PAUSA, ["shell", ISTANTANEA + "'npm test'"], PAUSA], NO, None),
    ("HP13", "comando fallito, Claude scrive ancora", lambda t, a: [
        PERMESSO, PAUSA, [t, partito("t1") + uso("t1") + risultato("t1") + testo("Un faro")], ARRIVA], SI, None),
    ("HP13", "turno già chiuso", lambda t, a: [
        PERMESSO, PAUSA, [t, partito("t1") + uso("t1") + risultato("t1") + testo("fatto", "end_turn")], PAUSA], NO, None),
    ("HP13", "un altro permesso in attesa", lambda t, a: [
        PERMESSO, PAUSA, [t, partito("t1") + uso("t1") + uso("t2", ALTRO) + risultato("t1")], PAUSA], NO, None),
]


def hp01(hooks: Path) -> "str | None":
    stati, uscita, da, pid = lancia(hooks, lambda t, a: [PERMESSO, PAUSA, SHELL, ARRIVA])
    durata = next((float(r.split()[1]) for r in uscita.splitlines() if r.startswith("DURATA")), 99.0)
    if stati != SI:
        return f"HP01 ROSSO: permesso accettato, Herdr riceve {stati}, atteso {SI}"
    if da[1] != [str(pid)]:
        return f"HP01 ROSSO: working con HERDR_STATO_DA {da[1]}, atteso {pid}"
    return f"HP01 ROSSO: l'hook dura {durata} s, deve uscire subito" if durata >= 2 else None


def hp04(hooks: Path) -> "str | None":
    for nome, env in (("fuori da Herdr", {}), ("figlio di titolo-sessione", {"HC_TERMINAL_ID": "t", "ARTURO_TITOLO_FIGLIO": "1"})):
        stati = lancia(hooks, lambda t, a: [PERMESSO, PAUSA, SHELL, PAUSA], env)[0]
        if stati != NO:
            return f"HP04 ROSSO: {nome}, Herdr riceve {stati}, atteso {NO}"
    return None


def hp05(repo: Path) -> "str | None":
    comandi = [h.get("command", "") for m in json.loads((repo / "settings.json").read_text(encoding="utf-8"))
               .get("hooks", {}).get("PermissionRequest", []) for h in m.get("hooks", [])]
    if not any("herdr-permesso.py" in c for c in comandi) or any("herdr-stato.sh" in c for c in comandi):
        return f"HP05 ROSSO: PermissionRequest lancia {comandi}, atteso herdr-permesso.py"
    return None


def hp14(hooks: Path) -> "str | None":
    """Conta i byte letti dalla trascrizione, nel processo del banco."""
    spec = importlib.util.spec_from_file_location("herdr_permesso_hp14", hooks / "herdr-permesso.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    if not hasattr(modulo, "Righe"):
        return "HP14 ROSSO: il sorvegliante non legge le righe della trascrizione"
    with tempfile.TemporaryDirectory(prefix="hp-") as t:
        f = Path(t) / "s1.jsonl"
        f.write_text(testo("x" * 1000) * (20 * 1024), encoding="utf-8")
        misura0, letti = f.stat().st_size, []

        class Aperto:
            def __init__(self, percorso, modo):
                self.f = open(percorso, modo)

            def __enter__(self):
                return self

            def __exit__(self, *_):
                self.f.close()

            def seek(self, n):
                self.f.seek(n)

            def read(self):
                dati = self.f.read()
                letti.append(len(dati))
                return dati

        modulo.open = Aperto
        righe = modulo.Righe(str(f), misura0, {"tool_name": "Bash", "tool_input": CHIESTO})
        esiti = [righe.esito() for _ in range(5)]
        with f.open("a", encoding="utf-8") as h:
            h.write(ALLEGATO)
        esiti.append(righe.esito())
        with f.open("a", encoding="utf-8") as h:
            h.write(partito("t1"))
        esiti.append(righe.esito())
        if esiti != [""] * 6 + ["working"]:
            return f"HP14 ROSSO: esiti {esiti}"
        # Una volta la coda, poi solo le due righe nuove.
        if len(letti) != 3 or sum(letti) > 256 * 1024 + 1000:
            return f"HP14 ROSSO: {len(letti)} letture per {sum(letti)} byte su un file di {misura0}"
    return None


def scena(hooks: Path, voce: tuple) -> "str | None":
    caso, nome, passi, attesi, chiesto = voce
    stati, uscita, _, _ = lancia(hooks, passi, None, chiesto)
    if stati != attesi:
        return f"{caso} ROSSO: {nome}, Herdr riceve {stati}, atteso {attesi}"
    prima = next((r.split()[1:] for r in uscita.splitlines() if r.startswith("STATI")), NO)
    return None if prima == NO else f"{caso} ROSSO: {nome}, prima della fine Herdr ha già {prima}"


def prova(repo: Path) -> list:
    hooks = repo / "hooks"
    if not (hooks / "herdr-permesso.py").is_file():
        return [f"{c} ROSSO: hooks/herdr-permesso.py non c'è" for c in CASI]
    with tempfile.TemporaryDirectory(prefix="hp-") as t:
        copia = Path(t) / "hooks"
        shutil.copytree(str(hooks), str(copia), ignore=shutil.ignore_patterns("__pycache__"))
        (copia / "herdr-stato.sh").write_text(FINTO, encoding="utf-8")
        # Ogni scena passa quasi tutto il tempo a dormire: a gruppi costano come una.
        with ThreadPoolExecutor(max_workers=6) as gruppo:
            lavori = [gruppo.submit(f, copia) for f in (hp01, hp04, hp14)] + [gruppo.submit(hp05, repo)]
            lavori += [gruppo.submit(scena, copia, v) for v in SCENE]
            return sorted(r for r in (x.result() for x in lavori) if r)


def main() -> int:
    if os.name == "nt" or not shutil.which("ps"):
        for caso in CASI:
            dichiara(caso, "serve ps (macOS o Linux)")
        return 0
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=str(REPO))
    rossi = prova(Path(parser.parse_args().repo).resolve())
    for r in rossi:
        print(r)
    print(f"herdr_permesso: {len(CASI) - len({r.split()[0] for r in rossi})}/{len(CASI)} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
