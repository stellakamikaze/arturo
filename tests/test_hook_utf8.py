#!/usr/bin/env python3
"""U01-U09: gli hook leggono e scrivono in UTF-8 anche su Windows (16/10/2026).

Su Windows la pipe di un processo Python è in cp1252. Claude Code scrive il JSON in UTF-8: le
lettere accentate arrivavano storpiate e un byte che cp1252 non conosce (0x9D, dentro «”») faceva
fallire la lettura. Il banco simula quella pipe su ogni sistema con PYTHONIOENCODING=cp1252.

U01 nessun hook Python legge stdin come testo: tutti decodificano sys.stdin.buffer in UTF-8.
    Vale per hooks/*.py e per gli script di bin/ che settings.json lancia come hook.
U02 block-dangerous chiede conferma per un rm ricorsivo anche se il comando contiene «”».
U03 emoji_remover vede l'emoji nuova in un file di codice.
U04 memory-write-scanner vede i caratteri invisibili in una nota di memoria.
U05 memory-retrieve trova una nota con le parole accentate del messaggio.
U06 il dispatcher passa alle guardie il comando intero: un rm con «”» e un invio con \"→\"
chiedono conferma.
U07 nessun hook si rompe all'avvio con un input minimo, e forma_comando riconosce \"git status\" come git puro.
U08 ogni hook .sh di settings.json che lancia python3 esporta PYTHONIOENCODING=utf-8 prima del primo python3
    (5/11/2026: la riga DERIVA di session-start arrivava a Claude in cp1252).
U09 gli script di bin/ che stampano scrivono in UTF-8 (11/12/2026, #7451, segnalazione n. 142: prova.py usciva con
    un carattere illeggibile). Il banco lancia prova.py con la pipe in cp1252 e guarda che ogni altro script che
    si lancia da solo riconfiguri l'uscita.

U01, U07, U08 e U09 giudicano solo i file di Arturo. Sul computer della persona tests/banchi-avvio.sh mette in
ARTURO_FILE_ARTURO l'elenco dei file di Arturo, e un hook che la persona ha scritto per sé resta fuori
(20/11/2026, #5383: U08 rosso su un hooks/notifica-focus.sh personale). Senza la variabile, nel gate,
ogni file conta.

Sulla base b0ec3ac ogni controllo deve fallire con un AssertionError che comincia con il suo codice.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import voci_hook  # noqa: E402  matcher anche dalla TABELLA di hub

# Su Windows "bash" per nome è quello di WSL: si prende il bash del PATH (Git Bash).
BASH = shutil.which("bash") or "bash"
VIRGOLETTA = '”'  # in UTF-8 è E2 80 9D: 0x9D non esiste in cp1252


def ambiente(casa: Path, **extra: str) -> dict:
    env = dict(os.environ)
    for k in ("PYTHONUTF8", "PYTHONIOENCODING", "ARTURO_MEMORIA",
              "HC_TERMINAL_ID", "CLAUDE_JOB_DIR", "CLAUDE_CODE_SESSION_ID"):  # lo stato andrebbe sul terminale vero
        env.pop(k, None)
    env.update(HOME=str(casa), USERPROFILE=str(casa), PYTHONDONTWRITEBYTECODE="1",
               PYTHONIOENCODING="cp1252", PYTHONUTF8="0", **extra)
    return env


def hook(repo: Path, nome: str, dati: dict, casa: Path, **extra: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", str(repo / "hooks" / nome)],
                          input=json.dumps(dati, ensure_ascii=False).encode("utf-8"),
                          capture_output=True, cwd=str(casa), env=ambiente(casa, **extra), timeout=30)


def testo(b: bytes) -> str:
    return b.decode("utf-8", errors="replace")


def di_arturo(percorso: str) -> bool:
    """Vero se il file (percorso con /, dentro la config) è di Arturo. Senza ARTURO_FILE_ARTURO ogni file lo è."""
    elenco = os.environ.get("ARTURO_FILE_ARTURO")
    if not elenco:
        return True
    try:
        nomi = set(Path(elenco).read_text(encoding="utf-8").splitlines())
    except OSError:
        return True
    return percorso in nomi


def script_hook_bin(repo: Path) -> list:
    """Gli script Python di bin/ che settings.json lancia come hook, anche passando da un .sh."""
    comandi = json.dumps(json.loads((repo / "settings.json").read_text(encoding="utf-8")).get("hooks", {}))
    nomi = set(re.findall(r"bin/([\w.-]+\.py)", comandi))
    nomi.update(f[4:] for f in voci_hook.file_lanciati(repo) if f.startswith("bin/") and f.endswith(".py"))
    for sh in re.findall(r"bin/([\w.-]+\.sh)", comandi):
        if (repo / "bin" / sh).is_file():
            nomi.update(re.findall(r"bin/([\w.-]+\.py)", (repo / "bin" / sh).read_text(encoding="utf-8")))
    return [repo / "bin" / n for n in sorted(nomi) if (repo / "bin" / n).is_file() and di_arturo(f"bin/{n}")]


def test_u01(repo: Path) -> None:
    lettura = re.compile(r"json\.load\(\s*sys\.stdin\s*\)|sys\.stdin\.read\(")
    rotti = []
    hook_bin = script_hook_bin(repo)
    assert any(f.name == "telemetria.py" for f in hook_bin), \
        f"U01 il banco non trova più gli hook di bin/ in settings.json: {[f.name for f in hook_bin]}"
    for f in [h for h in sorted((repo / "hooks").glob("*.py")) if di_arturo(f"hooks/{h.name}")] + hook_bin:
        for n, riga in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if lettura.search(riga.split("#", 1)[0]):
                rotti.append(f"{f.name}:{n}")
    assert not rotti, f"U01 hook che leggono stdin come testo (cp1252 su Windows): {', '.join(rotti)}"


def test_u02(repo: Path) -> None:
    with tempfile.TemporaryDirectory() as d:
        casa = Path(d)
        comando = f"rm -rf ~/Documents  # pulizia {VIRGOLETTA}vecchia{VIRGOLETTA}"
        r = hook(repo, "block-dangerous.py", {"tool_name": "Bash", "tool_input": {"command": comando}, "cwd": d}, casa)
        assert r.returncode == 2 or '"ask"' in testo(r.stdout), \
            f'U02 rm ricorsivo con «”» passa senza conferma: rc={r.returncode} stdout={testo(r.stdout)[-300:]!r}'


def test_u03(repo: Path) -> None:
    with tempfile.TemporaryDirectory() as d:
        casa = Path(d)
        f = casa / "a.py"
        f.write_text("x = 1\n", encoding="utf-8")
        dati = {"tool_name": "Write", "tool_input": {"file_path": str(f), "content": f"x = 1  # {VIRGOLETTA}fatto \U0001F680\n"}}
        r = hook(repo, "emoji_remover.py", dati, casa)
        assert r.returncode == 2, f"U03 emoji nuova non vista: rc={r.returncode} stderr={testo(r.stderr)[-300:]!r}"


def test_u04(repo: Path) -> None:
    with tempfile.TemporaryDirectory() as d:
        casa = Path(d)
        nota = casa / ".claude" / "projects" / "prova" / "memory" / "nota.md"
        nota.parent.mkdir(parents=True)
        nota.write_text("", encoding="utf-8")
        contenuto = f"---\nname: nota\n---\nRicorda la città​ e la società {VIRGOLETTA}\n"
        r = hook(repo, "memory-write-scanner.py", {"tool_name": "Write", "tool_input": {"file_path": str(nota), "content": contenuto}}, casa)
        assert "invisibili" in testo(r.stdout), f"U04 caratteri invisibili non visti: rc={r.returncode} stdout={testo(r.stdout)[-300:]!r}"


def test_u05(repo: Path) -> None:
    with tempfile.TemporaryDirectory() as d:
        casa = Path(d)
        cartella = casa / ".claude" / "projects" / "prova" / "memory"
        cartella.mkdir(parents=True)
        (cartella / "fattura-societa.md").write_text(
            "---\nname: fattura-societa\ndescription: perché la società paga la città\n"
            "triggers: società, città, perché\ntype: reference\n---\nLa società paga la città.\n", encoding="utf-8")
        dati = {"prompt": "la società paga la città perché?", "session_id": "u05"}
        r = hook(repo, "memory-retrieve.py", dati, casa, ARTURO_MEMORIA="1")
        assert "fattura-societa" in testo(r.stdout), \
            f"U05 nota con parole accentate non richiamata: rc={r.returncode} stdout={testo(r.stdout)[-300:]!r} stderr={testo(r.stderr)[-300:]!r}"


def dispatcher(casa: Path, comando: str) -> str:
    env = ambiente(casa, COMMS_REDUCED="avvelenata")
    r = subprocess.run([BASH, str(casa / ".claude" / "hooks" / "bash-dispatcher.sh")],
                       input=json.dumps({"tool_name": "Bash", "tool_input": {"command": comando}, "cwd": str(casa)},
                                        ensure_ascii=False).encode("utf-8"),
                       capture_output=True, env=env, timeout=30)
    if r.returncode == 2:
        return "block"
    uscita = testo(r.stdout)
    return "ask" if '"ask"' in uscita else "silent" if not uscita.strip() else uscita


def test_u06(repo: Path) -> None:
    with tempfile.TemporaryDirectory() as d:
        casa = Path(d) / "casa"
        shutil.copytree(repo, casa / ".claude", ignore=shutil.ignore_patterns(".git", "__pycache__", "worktrees"))
        esito = dispatcher(casa, f"rm -rf ~/Documents  # {VIRGOLETTA}vecchia{VIRGOLETTA}")
        assert esito in ("block", "ask"), f'U06 rm con «”» dal dispatcher passa senza conferma: {esito!r}'
        esito = dispatcher(casa, f"echo \"nota {VIRGOLETTA} → fine\" | sendmail a@esempio.org")
        assert esito == "ask", f'U06 invio con "→" e «”» dal dispatcher: {esito!r}'


def test_u07(repo: Path) -> None:
    # Il 16/10/2026 il blocco UTF-8 è finito prima di `import sys` in forma_comando.py: NameError a ogni
    # avvio, e il dispatcher perdeva il ramo memoria e lo skip git-puro. Nessun banco lo vedeva.
    with tempfile.TemporaryDirectory() as d:
        casa = Path(d)
        rotti = []
        for f in sorted((repo / "hooks").glob("*.py")):
            argv = [sys.executable, "-B", str(f)] + (["ramo-memoria"] if f.name == "forma_comando.py" else [])
            if not di_arturo(f"hooks/{f.name}") or f.name in ("deriva.py", "controlla-config.py", "heredoc.py", "scheda-terminale.py"):
                continue  # i primi tre non leggono il JSON di un hook; la scheda scrive sul terminale vero (test_scheda)
            dati = {"tool_name": "Bash", "tool_input": {"command": f"echo {VIRGOLETTA}"}, "prompt": "ciao", "cwd": d}
            r = subprocess.run(argv, input=json.dumps(dati, ensure_ascii=False).encode("utf-8"), capture_output=True,
                               cwd=d, env=ambiente(casa), timeout=30)
            if b"Traceback" in r.stderr:
                rotti.append(f"{f.name}: {testo(r.stderr).strip().splitlines()[-1]}")
        r = subprocess.run([sys.executable, "-B", str(repo / "hooks" / "forma_comando.py"), "git-puro", "git status"],
                           capture_output=True, env=ambiente(casa), timeout=30)
        if r.returncode != 0:
            rotti.append(f'forma_comando.py git-puro "git status": rc={r.returncode} {testo(r.stderr)[-200:]}')
        assert not rotti, "U07 hook che si rompono all'avvio: " + "; ".join(rotti)


def test_u08(repo: Path) -> None:
    # Il 5/11/2026 su Windows la riga DERIVA di session-start arrivava a Claude con "pu\xf2": deriva.py
    # scriveva in cp1252 nella pipe dell'hook. Il rimedio sta nel .sh, così copre ogni python3 che lancia.
    comandi = json.dumps(json.loads((repo / "settings.json").read_text(encoding="utf-8")).get("hooks", {}))
    nomi = sorted(set(re.findall(r"hooks/([\w.-]+\.sh)", comandi)))
    assert "session-start.sh" in nomi, f"U08 il banco non trova più gli hook .sh in settings.json: {nomi}"
    rotti = []
    for n in nomi:
        f = repo / "hooks" / n
        if not f.is_file() or not di_arturo(f"hooks/{n}"):
            continue
        righe = [r.split("#", 1)[0] for r in f.read_text(encoding="utf-8").splitlines()]
        primo = next((i for i, r in enumerate(righe) if re.search(r"\bpython3\b", r)), None)
        if primo is None:
            continue
        export = next((i for i, r in enumerate(righe) if re.match(r"\s*export\s+PYTHONIOENCODING=utf-8\b", r)), None)
        if export is None or export > primo:
            rotti.append(f"{n}:{primo + 1}")
    assert not rotti, f"U08 hook .sh che lanciano python3 senza PYTHONIOENCODING=utf-8 (cp1252 su Windows): {', '.join(rotti)}"


def test_u09(repo: Path) -> None:
    with tempfile.TemporaryDirectory() as d:
        casa = Path(d)
        cartella = casa / ".claude" / "projects" / "-tmp"
        cartella.mkdir(parents=True)
        (cartella / "u09u09u0-aaaa.jsonl").write_text("{}\n", encoding="utf-8")
        script = repo / "bin" / "prova.py"
        if script.is_file() and di_arturo("bin/prova.py"):
            r = subprocess.run([sys.executable, "-B", str(script), "--session", "u09u09u0-aaaa",
                                "--projects", str(cartella.parent)],
                               capture_output=True, cwd=d, env=ambiente(casa), timeout=30)
            assert "prova: no · nome dato" in testo(r.stdout), \
                f"U09 prova.py scrive in cp1252: rc={r.returncode} stdout={r.stdout!r} stderr={testo(r.stderr)[-300:]!r}"
    rotti = []
    for f in sorted((repo / "bin").glob("*.py")):
        sorgente = f.read_text(encoding="utf-8")
        if not di_arturo(f"bin/{f.name}") or "print(" not in sorgente or 'if __name__ == "__main__":' not in sorgente:
            continue
        if not re.search(r"\.reconfigure\(\s*encoding=", sorgente):
            rotti.append(f.name)
    assert not rotti, f"U09 script di bin/ che stampano in cp1252 su Windows: {', '.join(rotti)}"


TESTS = {"U01": test_u01, "U02": test_u02, "U03": test_u03, "U04": test_u04, "U05": test_u05, "U06": test_u06,
         "U07": test_u07, "U08": test_u08, "U09": test_u09}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--baseline-ref")
    args = parser.parse_args()
    repo = args.repo.resolve()
    if args.baseline_ref:
        rossi, altro = [], []
        for nome, test in TESTS.items():
            try:
                test(repo)
            except AssertionError as e:
                (rossi if str(e).startswith(nome) else altro).append(f"{nome}: {e}")
        assert not altro and len(rossi) == len(TESTS), \
            "baseline non discriminante: ogni controllo deve fallire col suo codice.\n" + "\n".join(altro + rossi)
        print(f"BASELINE_DISCRIMINANTE={','.join(r.split(':')[0] for r in rossi)}")
        return 0
    for test in TESTS.values():
        test(repo)
    print(f"PASS {','.join(TESTS)} controlli={len(TESTS)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
