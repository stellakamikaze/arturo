#!/usr/bin/env python3
"""PV01-PV08: le sessioni di prova, marcate dal nome prova- (#5877, prima /revisione del 17/11/2026).

PV01 un transcript con custom-title prova-… (dopo un altro nome) è di prova: rc 0, anche senza claude agents;
PV02 un nome qualunque, o nessun nome, non è di prova: rc 1; senza id di sessione rc 2;
PV03 --elimina su una prova in background lancia claude rm del suo lavoro, staccato, dopo l'attesa;
PV04 --elimina su una prova interattiva non lancia niente, e su una sessione vera non elimina niente;
PV05 la prima chiamata di /fine comincia da prova.py --elimina, e il metodo dice di nascere con --name prova-;
     il metodo dice che conta solo il nome dato con --name o /rename (#6343);
PV06 prova- solo nel nome che Claude Code inventa (agent-name, e name di claude agents) non è di prova: rc 1,
     e --elimina non lancia niente (#6321: /fine eliminava una sessione vera senza handoff).
PV07 (25/11/2026, #6683) --elimina aspetta claude mentre npm lo reinstalla: fuori dal PATH, il comando manca e
     compare dopo 1,5 s, e claude rm parte lo stesso.
PV08 (13/12/2026, #7523) un titolo prova-di-stampa scelto dalla persona non è di prova: senza --segna rc 1 e niente
     claude rm. Dopo un /clear, che cambia l'id della sessione, basta l'id del lavoro in background.

Senza rete né Claude: una HOME di prova e un claude finto (ARTURO_CLAUDE) che risponde ad agents --json e
scrive su file le chiamate rm. Sulla base 22e5935 (il dev prima) sono tutti rossi. --avvelena: ogni veleno
toglie la riga che il suo caso sorveglia.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fine_testo import testo_fine  # noqa: E402

CASI = ["PV01", "PV02", "PV03", "PV04", "PV05", "PV06", "PV07", "PV08"]
FINTO = """#!/usr/bin/env python3
import json, os, sys
if sys.argv[1:2] == ["agents"]:
    print(open(os.environ["FINTO_AGENTS"]).read())
elif sys.argv[1:2] == ["rm"]:
    open(os.environ["FINTO_RM"], "a").write("rm " + " ".join(sys.argv[2:]) + "\\n")
"""


def esegui(argv, env):
    try:
        p = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, env=env)
        return p.returncode, (p.stdout + p.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return 99, str(e)


def prova(repo: Path, solo: str = "") -> list:
    rossi = []
    script = repo / "bin" / "prova.py"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        orsa = tmp / "casa" / ".claude"
        cartella = orsa / "projects" / "-tmp-prova"
        cartella.mkdir(parents=True)
        nomi = {"11111111-aaaa": ["arturo-vecchio", "prova-5877"], "22222222-bbbb": ["arturo-lavoro"],
                "33333333-cccc": [], "44444444-dddd": ["prova-mb"], "55555555-eeee": ["prova-qui"],
                "77777777-aaaa": ["prova-di-stampa"], "88888888-bbbb": ["prova-ruotata"]}
        inventati = {"66666666-ffff": "prova-risposta", "22222222-bbbb": "prova-lavoro"}
        for sid, lista in nomi.items():
            righe = [json.dumps({"type": "user", "message": {"role": "user", "content": "Rispondi solo: ok"}})]
            righe += [json.dumps({"type": "custom-title", "customTitle": n, "sessionId": sid}) for n in lista]
            (cartella / f"{sid}.jsonl").write_text("\n".join(righe) + "\n", encoding="utf-8")
        for sid, n in inventati.items():  # il nome che Claude Code inventa: agent-name, dopo il custom-title
            with (cartella / f"{sid}.jsonl").open("a", encoding="utf-8") as f:
                f.write(json.dumps({"type": "agent-name", "agentName": n, "sessionId": sid}) + "\n")
        finto = tmp / "claude"
        finto.write_text(FINTO, encoding="utf-8")
        finto.chmod(0o755)
        agents, rm = tmp / "agents.json", tmp / "rm.txt"
        agents.write_text(json.dumps([
            {"id": "ab12cd34", "kind": "background", "sessionId": "44444444-dddd", "name": "prova-mb"},
            {"kind": "interactive", "sessionId": "55555555-eeee", "name": "prova-qui"},
            {"id": "ef56ab78", "kind": "background", "sessionId": "22222222-bbbb", "name": "arturo-lavoro"},
            {"id": "aa99bb00", "kind": "background", "sessionId": "66666666-ffff", "name": "prova-risposta"},
            {"id": "cd78ef90", "kind": "background", "sessionId": "77777777-aaaa", "name": "prova-di-stampa"},
            {"id": "99998888", "kind": "background", "sessionId": "88888888-bbbb", "name": "prova-ruotata"}]))
        env = {**os.environ, "HOME": str(tmp / "casa"), "USERPROFILE": str(tmp / "casa"), "CLAUDE_CONFIG_DIR": str(orsa),
               "ARTURO_CLAUDE": str(finto), "FINTO_AGENTS": str(agents), "FINTO_RM": str(rm),
               "ARTURO_PROVA_ATTESA": "1", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}
        env.pop("CLAUDE_CODE_SESSION_ID", None)

        def lancia(*args):
            return esegui([sys.executable, str(script), *args], env)

        # Chi lancia la prova registra l'id: intero, o corto come lo stampa claude --bg.
        for ident in ("11111111-aaaa", "22222222-bbbb", "44444444", "55555555-eeee", "66666666-ffff", "99998888"):
            lancia("--segna", ident)

        if not solo or solo == "PV01":
            rc, out = lancia("--session", "11111111-aaaa")
            if rc != 0 or "prova-5877" not in out:
                rossi.append(f"PV01 prova marcata: rc {rc} · {out[:160]!r}")
        if not solo or solo == "PV02":
            esiti = [lancia("--session", s)[0] for s in ("22222222-bbbb", "33333333-cccc")] + [lancia()[0]]
            if esiti != [1, 1, 2]:
                rossi.append(f"PV02 non di prova: rc {esiti}")
        if not solo or solo == "PV03":
            rc, out = lancia("--session", "44444444-dddd", "--elimina")
            fatto = ""
            for _ in range(40):
                fatto = rm.read_text(encoding="utf-8") if rm.is_file() else ""
                if fatto:
                    break
                time.sleep(0.25)
            if rc != 0 or "claude rm ab12cd34" not in out or fatto.strip() != "rm ab12cd34":
                rossi.append(f"PV03 rm in background: rc {rc}, rm {fatto!r} · {out[:160]!r}")
        if not solo or solo == "PV04":
            prima = rm.read_text(encoding="utf-8") if rm.is_file() else ""
            rc1, out1 = lancia("--session", "55555555-eeee", "--elimina")
            rc2, out2 = lancia("--session", "22222222-bbbb", "--elimina")
            time.sleep(2)
            dopo = rm.read_text(encoding="utf-8") if rm.is_file() else ""
            if rc1 != 0 or "niente da eliminare" not in out1 or rc2 != 1 or dopo != prima:
                rossi.append(f"PV04 niente rm: rc {rc1}/{rc2}, rm in più {dopo[len(prima):]!r} · {out1[:120]!r}")
        if not solo or solo == "PV05":
            fine = testo_fine(repo)
            casi = repo / "shared" / "metodo-casi.md"
            metodo = casi.read_text(encoding="utf-8") if casi.is_file() else ""
            # Dal 22/12/2026 (#7750) la FASE 0 è una chiamata sola, e prova.py è il primo passo di bin/chiusura.py.
            chiusura = repo / "bin" / "chiusura.py"
            prepara = chiusura.read_text(encoding="utf-8").partition("def prepara(")[2] if chiusura.is_file() else ""
            primo = prepara.partition("python(")[2].partition(")")[0] == '"prova.py", "--elimina"'
            if "arturo chiusura prepara" not in fine or not primo or "niente fasi" not in prepara or "--name prova-" not in metodo \
                    or "prova.py --segna" not in metodo or "/rename" not in metodo:
                rossi.append(f"PV05 testi: chiusura {bool(prepara)}, prova.py per primo {primo}, "
                             f"metodo {'--name prova-' in metodo}, /rename {'/rename' in metodo}")
        if not solo or solo == "PV06":
            prima = rm.read_text(encoding="utf-8") if rm.is_file() else ""
            rc, out = lancia("--session", "66666666-ffff", "--elimina")
            time.sleep(2)
            dopo = rm.read_text(encoding="utf-8") if rm.is_file() else ""
            if rc != 1 or dopo != prima:
                rossi.append(f"PV06 nome inventato: rc {rc}, rm in più {dopo[len(prima):]!r} · {out[:120]!r}")
        if not solo or solo == "PV08":
            prima = rm.read_text(encoding="utf-8") if rm.is_file() else ""
            rc, out = lancia("--session", "77777777-aaaa", "--elimina")
            time.sleep(2)
            dopo = rm.read_text(encoding="utf-8") if rm.is_file() else ""
            rc2, out2 = lancia("--session", "88888888-bbbb")
            rc3, _ = lancia("--segna", "x")
            if rc != 1 or dopo != prima or rc2 != 0 or rc3 != 2:
                rossi.append(f"PV08 titolo della persona: rc {rc}/{rc2}/{rc3}, rm in più {dopo[len(prima):]!r} · "
                             f"{out[:120]!r} · {out2[:120]!r}")
        if not solo or solo == "PV07":
            prima = rm.read_text(encoding="utf-8") if rm.is_file() else ""
            tardi = tmp / "tardi" / "claude"
            tardi.parent.mkdir()
            senza = os.pathsep.join(c for c in os.environ.get("PATH", "").split(os.pathsep)
                                    if c and not (Path(c) / "claude").exists())
            # npm reinstalla claude: il comando manca e torna dopo 1,5 s, mentre --elimina lo cerca.
            copia = subprocess.Popen([sys.executable, "-c", "import shutil, sys, time; time.sleep(1.5); "
                                      "shutil.copy2(sys.argv[1], sys.argv[2])", str(finto), str(tardi)])
            rc, out = esegui([sys.executable, str(script), "--session", "44444444-dddd", "--elimina"],
                             {**env, "ARTURO_CLAUDE": str(tardi), "PATH": senza})
            copia.wait(timeout=30)
            dopo = prima
            for _ in range(40):
                dopo = rm.read_text(encoding="utf-8") if rm.is_file() else ""
                if dopo != prima:
                    break
                time.sleep(0.25)
            if rc != 0 or "claude rm ab12cd34" not in out or dopo[len(prima):].strip() != "rm ab12cd34":
                rossi.append(f"PV07 claude reinstallato da npm: rc {rc}, rm {dopo[len(prima):]!r} · {out[:120]!r}")
    return rossi


VELENI = [
    ("PV01", "bin/prova.py", "                if n:\n                    nome = n", "                if n and not nome:\n                    nome = n"),
    ("PV02", "bin/prova.py", 'MARCATO = re.compile(r"^\\s*prova-", re.I)', 'MARCATO = re.compile(r"^\\s*", re.I)'),
    ("PV03", "bin/prova.py", '        elif elimina_dopo(programma_claude(), lavoro):', '        elif False:'),
    ("PV04", "bin/prova.py", "    if not e_prova(nome):\n", "    if False:\n"),
    ("PV05", "bin/chiusura.py", 'python("prova.py", "--elimina")', 'python("prova.py")'),
    ("PV06", "bin/prova.py", "    nome = nome_da_transcript(file)\n",
     '    nome = str(voce_agents(sid).get("name") or "") or nome_da_transcript(file)\n'),
    ("PV08", "bin/prova.py", "    if not segnata(sid):\n", "    if False:\n"),
    ("PV07", "bin/prova.py", "        if time.monotonic() >= scade:\n            _SENZA_CLAUDE.append(True)\n",
     "        if True:\n            _SENZA_CLAUDE.append(True)\n"),
]


def avvelena(repo: Path) -> int:
    esiti = []
    for caso, rel, giusto, rotto in VELENI:
        with tempfile.TemporaryDirectory() as tmp:
            copia = Path(tmp) / "repo"
            shutil.copytree(repo, copia, ignore=shutil.ignore_patterns(".git", "__pycache__", "node_modules", "tests",
                                                                       "server", "docs"))
            testo = (copia / rel).read_text(encoding="utf-8")
            assert testo.count(giusto) == 1, f"veleno {caso}: il testo da rompere non c'è più in {rel}"
            (copia / rel).write_text(testo.replace(giusto, rotto), encoding="utf-8")
            rossi = prova(copia, solo=caso)
            if not rossi or not rossi[0].startswith(caso):
                print(f"VELENO {caso} NON ATTACCA ({rel}): {rossi[:1]}")
                return 1
            print(f"VELENO {caso} ROSSO: {rossi[0][:120]}")
            esiti.append(caso)
    print(f"VELENI_ROSSI={','.join(esiti)} veleni={len(VELENI)}")
    return 0 if len(esiti) == len(VELENI) else 1


def main() -> int:
    if os.name == "nt":
        print("prova: il claude finto è uno script POSIX, il banco gira su macOS e Linux")
        return 0
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--avvelena", action="store_true")
    parser.add_argument("--baseline-ref")
    a = parser.parse_args()
    repo = Path(a.repo).resolve()
    if a.avvelena:
        return avvelena(repo)
    rossi = prova(repo)
    if a.baseline_ref:
        codici = sorted({r.split()[0] for r in rossi})
        assert codici == CASI, f"baseline non discriminante: rossi {codici}, attesi {CASI}"
        print(f"BASELINE_DISCRIMINANTE={','.join(codici)}")
        return 0
    for r in rossi:
        print("ROSSO", r)
    print(f"prova: {len(CASI) - len({r.split()[0] for r in rossi})}/{len(CASI)} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
