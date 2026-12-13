#!/usr/bin/env python3
"""G214-G215: il gate dei segreti nei commit, portati dai banchi della config dell'autore.

G214 commit-secret-gate.py da solo: trova il repository del commit anche dopo un cd con un
     messaggio su piu' righe, una variabile assegnata o esportata, `git -C`, un heredoc verso
     python prima del commit, `commit -a`, un heredoc verso bash. Chiede senza poter leggere il
     diff quando il repository non si risolve (variabile ignota, $( ), bash -c, xargs,
     --git-dir, virgolette aperte). Tace su un commit scritto in un heredoc verso cat, citato in
     un echo, o fuori da un repository.
G215 `git add X && git commit` nello stesso comando: il gate guarda anche quello che l'add mette
     in stage, sia da solo sia passando dal dispatcher. In un repository pulito tace, e anche quando
     il file col segreto resta fuori dal pathspec dell'add (#5098).
     Le forme del commit nel dispatcher (a capo, git -c, env, subshell, --no-pager, cartella in
     variabile) stanno in K01 di test_config_2026_10_15.py e qui non si ripetono.
G216 un file Latin-1 in stage non fa chiedere "scansione fallita", e un segreto lì dentro si trova
     ancora (#4047, sul Mac di una persona che usa Arturo).
G217 oltre 200 file nuovi la guardia legge ancora (#5098): 250 file innocui tacciono, un segreto
     nell'ultimo o nello stage si trova, `git add X` legge solo X se add e commit girano nella stessa
     cartella, e oltre il tetto di byte chiede dicendo quanti file ha letto, con lo stage letto.
G218 da una sottocartella `git add -A` prende tutto il repository: un segreto nuovo nella radice si trova. Un segreto
     in un file tracciato che l'add non nomina resta fuori dal commit, e la guardia tace (13/12/2026, #7523).
G219 il push legge anche i commit che solo un tag raggiunge: --tags, --mirror, refs/tags/* e `tag v0`.

Sulla base 842b06f (prima del gate allineato alla config dell'autore) ogni controllo deve
fallire con un AssertionError che comincia con il suo codice.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from salti_windows import SaltoWindows, dichiara

BASH = shutil.which("bash") or "bash"
# Token finti composti a runtime: nessun segreto nel sorgente.
AWS_FINTO = "AKIA" + "X" * 16
GH_FINTO = "gh" + "p_" + "A1b2C3d4" * 5
GIT_ENV = {"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "t",
           "GIT_AUTHOR_EMAIL": "t@esempio.org", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@esempio.org"}


def _git(cartella: Path, *argomenti: str) -> None:
    subprocess.run(["git", "-C", str(cartella), *argomenti], env=dict(os.environ, **GIT_ENV),
                   capture_output=True, text=True, timeout=60, check=True)


def _gate(repo: Path, comando: str, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", str(repo / "hooks" / "commit-secret-gate.py")], text=True,
                          input=json.dumps({"tool_name": "Bash", "tool_input": {"command": comando}, "cwd": str(cwd)}),
                          capture_output=True, timeout=60, env=dict(os.environ, PYTHONUTF8="1", **GIT_ENV))


def _esito(proc: subprocess.CompletedProcess) -> tuple:
    if proc.returncode == 2:
        return "block", ""
    out = proc.stdout.strip()
    if not out:
        return "silent", ""
    try:
        h = json.loads(out.splitlines()[-1])["hookSpecificOutput"]
        return h["permissionDecision"], h.get("permissionDecisionReason", "")
    except (json.JSONDecodeError, KeyError, TypeError):
        return "?", out[:80]


def test_g214(repo: Path) -> None:
    with tempfile.TemporaryDirectory() as d:
        r = Path(d) / "repo"
        r.mkdir()
        fuori = Path(d) / "fuori"
        fuori.mkdir()
        _git(r, "init", "-q")
        (r / "a").write_text("base\n", encoding="utf-8")
        _git(r, "add", "a")
        _git(r, "commit", "-qm", "base")
        (r / "leak.txt").write_text(f"k={AWS_FINTO}\n", encoding="utf-8")
        _git(r, "add", "leak.txt")
        segreto, irrisolto, passa = "segreto", "irrisolto", "passa"
        # Barre dritte: in bash le barre di Windows non quotate sono escape e "cd" non arriva al repository.
        rp, fp = r.as_posix(), fuori.as_posix()
        casi = [
            ("messaggio su piu' righe dopo cd", f'cd {rp} && git commit -q -m "riga uno\n\nriga tre; con | pipe"', segreto),
            ("variabile assegnata", f"P={rp}; cd $P && git commit -m x", segreto),
            ("variabile con graffe", f'P={rp}\ncd "${{P}}" && git commit -m "a\nb"', segreto),
            ("export", f"export P={rp}; git -C $P commit -m x", segreto),
            ("git -C letterale", f'git -C {rp} commit -q -m "a\nb"', segreto),
            ("heredoc python prima del commit", f"cd {rp} && python3 - <<'X'\nprint('it''s; | && fine')\nX\ngit commit -m 'ok'", segreto),
            ("commit -a", f'cd {rp} && git commit -am "x"', segreto),
            ("heredoc verso bash", f"bash <<'X'\ncd {rp} && git commit -m x\nX", segreto),
            ("variabile ignota", 'cd "$IGNOTA" && git commit -m x', irrisolto),
            ("cd su sostituzione", "cd $(mktemp -d) && git commit -m x", irrisolto),
            ("bash -c", f"bash -c 'cd {rp} && git commit -m x'", irrisolto),
            ("xargs", "echo x | xargs git commit -m", irrisolto),
            ("git --git-dir", f"git --git-dir={rp}/.git commit -m x", irrisolto),
            ("virgoletta non chiusa", f'cd {rp} && git commit -m "aperta', irrisolto),
            ("solo testo in heredoc cat", "cat > /dev/null <<'X'\ngit commit -m prova\nX", passa),
            ("commit citato in un echo", 'echo "poi git commit"; ls', passa),
            ("fuori da un repository", f"cd {fp} && git commit -m x", passa),
        ]
        for nome, comando, atteso in casi:
            decisione, motivo = _esito(_gate(repo, comando, fuori))
            ottenuto = segreto if "Possibile secret" in motivo else (irrisolto if motivo else passa)
            assert ottenuto == atteso, f"G214 {nome}: atteso {atteso}, ottenuto {ottenuto} ({decisione}: {motivo[:60]})"


def test_g215(repo: Path) -> None:
    def prepara(cartella: Path, con_segreto: bool) -> None:
        cartella.mkdir()
        _git(cartella, "init", "-q")
        (cartella / "pulito.txt").write_text("niente di segreto\n", encoding="utf-8")
        if con_segreto:
            (cartella / "conf.py").write_text(f'TOKEN = "{GH_FINTO}"\n', encoding="utf-8")

    with tempfile.TemporaryDirectory() as d:
        radice = Path(d)
        for i, comando in enumerate(("git add conf.py && git commit -m prova", "git add -A; git commit -m prova",
                                     # con un cd o un -C la guardia non sa dove gira l'add: legge tutti i file nuovi
                                     "git add pulito.txt && cd . && git commit -m prova",
                                     "git -C . add pulito.txt && git commit -m prova")):
            r = radice / f"r{i}"
            prepara(r, True)
            decisione, _ = _esito(_gate(repo, comando, r))
            assert decisione == "ask", f"G215 add e commit nello stesso comando passano: {comando} ({decisione})"
        pulito = radice / "pulito"
        prepara(pulito, False)
        decisione, motivo = _esito(_gate(repo, "git add pulito.txt && git commit -m prova", pulito))
        assert decisione == "silent", f"G215 add e commit in un repository pulito chiedono: {motivo[:80]}"
        fuori = radice / "fuori-pathspec"
        prepara(fuori, True)
        decisione, motivo = _esito(_gate(repo, "git add pulito.txt && git commit -m prova", fuori))
        assert decisione == "silent", f"G215 un segreto fuori dal pathspec dell'add fa chiedere: {motivo[:80]}"

        home = radice / "home"
        shutil.copytree(repo, home / ".claude", ignore=shutil.ignore_patterns(".git", "__pycache__"))
        sporco = radice / "sporco"
        prepara(sporco, True)

        def dispatcher(comando: str) -> str:
            p = subprocess.run([BASH, str(home / ".claude" / "hooks" / "bash-dispatcher.sh")], text=True,
                               input=json.dumps({"tool_name": "Bash", "tool_input": {"command": comando},
                                                 "cwd": str(sporco)}),
                               capture_output=True, timeout=60,
                               env=dict(os.environ, HOME=str(home), USERPROFILE=str(home), ARTURO_TELEMETRIA="0", **GIT_ENV))
            return _esito(p)[0]

        sp = sporco.as_posix()  # barre dritte, come nel K01
        assert dispatcher(f"cd {sp} && git add conf.py && git commit -m prova") == "ask", \
            "G215 dal dispatcher add e commit con un segreto passano"
        for comando in (f'cd {sp} && echo "git commit"', f"cd {sp} && git status",
                        "cat > nota.md <<'X'\ngit add conf.py && git commit -m x\nX"):
            assert dispatcher(comando) == "silent", f"G215 il dispatcher ferma un comando che non fa commit: {comando!r}"


def test_g216(repo: Path) -> None:
    """Un file non UTF-8 in stage (#4047, 29/10/2026): sul Mac di una persona che usa Arturo ogni commit chiedeva conferma per
    "scansione fallita", perché la decodifica del diff cadeva su un byte Latin-1."""
    with tempfile.TemporaryDirectory() as d:
        for nome, contenuto, atteso in (("latin1 pulito", b"Caff\xe8 1,50\n", "silent"),
                                        ("latin1 col segreto", b"Caff\xe8 k=" + AWS_FINTO.encode() + b"\n", "segreto")):
            r = Path(d) / nome.replace(" ", "-")
            r.mkdir()
            _git(r, "init", "-q")
            (r / "conti.csv").write_bytes(contenuto)
            _git(r, "add", "conti.csv")
            decisione, motivo = _esito(_gate(repo, "git commit -m conti", r))
            ottenuto = "segreto" if "Possibile secret" in motivo else (decisione if decisione == "silent" else motivo[:60])
            assert ottenuto == atteso, f"G216 {nome}: atteso {atteso}, ottenuto {ottenuto}"


def test_g217(repo: Path) -> None:
    """Oltre 200 file nuovi (#5098, review del 9/11/2026): la guardia chiedeva sempre, senza leggere lo stage."""
    def molti(cartella: Path, quanti: int, peso: int = 0) -> None:
        cartella.mkdir()
        _git(cartella, "init", "-q")
        for i in range(quanti):
            (cartella / f"n{i:03}.txt").write_text(f"riga {i}\n" + "x" * peso, encoding="utf-8")

    def classe(motivo: str) -> str:
        if "Possibile secret" in motivo:
            return "segreto"
        return "parziale" if "ha letto" in motivo else (motivo[:60] or "silent")

    with tempfile.TemporaryDirectory() as d:
        radice = Path(d)
        casi = []
        r = radice / "innocui"
        molti(r, 250)
        casi.append(("250 file nuovi innocui", r, "git add . && git commit -m tutto", "silent"))
        r = radice / "ultimo"
        molti(r, 250)
        (r / "n249.txt").write_text(f"k={GH_FINTO}\n", encoding="utf-8")
        casi.append(("250 file nuovi, segreto nell'ultimo", r, "git add . && git commit -m tutto", "segreto"))
        r = radice / "stage"
        molti(r, 250)
        (r / "conf.py").write_text(f'TOKEN = "{GH_FINTO}"\n', encoding="utf-8")
        _git(r, "add", "conf.py")
        casi.append(("250 file nuovi, segreto in stage", r, "git add n000.txt && git commit -m uno", "segreto"))
        r = radice / "pathspec"
        molti(r, 250)
        (r / "n249.txt").write_text(f"k={GH_FINTO}\n", encoding="utf-8")
        casi.append(("add di un file solo, segreto in un altro", r, "git add n000.txt && git commit -m uno", "silent"))
        # 120 file da 200 KB superano il tetto di 20 MB: chiede, e lo stage col segreto si legge lo stesso.
        r = radice / "tetto"
        molti(r, 120, 199_000)
        casi.append(("oltre il tetto di byte", r, "git add . && git commit -m tutto", "parziale"))
        r = radice / "tetto-stage"
        molti(r, 120, 199_000)
        (r / "conf.py").write_text(f'TOKEN = "{GH_FINTO}"\n', encoding="utf-8")
        _git(r, "add", "conf.py")
        casi.append(("oltre il tetto, segreto in stage", r, "git add . && git commit -m tutto", "segreto"))
        errori = []
        for nome, cartella, comando, atteso in casi:
            _, motivo = _esito(_gate(repo, comando, cartella))
            ottenuto = classe(motivo)
            if ottenuto != atteso:
                errori.append(f"{nome}: atteso {atteso}, ottenuto {ottenuto}")
        assert not errori, "G217 " + "; ".join(errori)


def test_g218(repo: Path) -> None:
    with tempfile.TemporaryDirectory() as d:
        r = Path(d) / "r"
        (r / "capitoli").mkdir(parents=True)
        _git(r, "init", "-q")
        for nome in ("dati.ini", "testo.md", "capitoli/uno.md"):
            (r / nome).write_text("base\n", encoding="utf-8")
        _git(r, "add", "-A")
        _git(r, "commit", "-qm", "base")
        (r / "bozza.ini").write_text(f"k={GH_FINTO}\n", encoding="utf-8")
        dentro = r / "capitoli"
        for comando, atteso in (("git add -A && git commit -m x", "ask"), ("git add :/ && git commit -m x", "ask"),
                                ("git add ../bozza.ini && git commit -m x", "ask"),
                                ('F=../bozza.ini; git add "$F" && git commit -m x', "ask"),
                                ("git add . && git commit -m x", "silent")):
            avuto, motivo = _esito(_gate(repo, comando, dentro))
            assert avuto == atteso, f"G218 da una sottocartella {comando!r}: atteso {atteso}, avuto {avuto} {motivo[:80]}"
        (r / "bozza.ini").unlink()
        (r / "dati.ini").write_text(f"k={GH_FINTO}\n", encoding="utf-8")
        (r / "testo.md").write_text("nuovo testo\n", encoding="utf-8")
        for comando, atteso in (("git add testo.md && git commit -m x", "silent"),
                                ("git add testo.md && git commit -am x", "ask"),
                                ("git add dati.ini && git commit -m x", "ask"),
                                ("git add testo.md && git commit -m x dati.ini", "ask"), ("git add -u && git commit -m x", "ask")):
            avuto, motivo = _esito(_gate(repo, comando, r))
            assert avuto == atteso, f"G218 file tracciato, {comando!r}: atteso {atteso}, avuto {avuto} {motivo[:80]}"
        assert "nel diff staged" not in motivo, f"G218 il messaggio dice lo stage, che è vuoto: {motivo[:120]}"


def test_g219(repo: Path) -> None:
    with tempfile.TemporaryDirectory() as d:
        r, remoto = Path(d) / "r", Path(d) / "remoto.git"
        r.mkdir()
        subprocess.run(["git", "init", "-q", "--bare", str(remoto)], check=True, capture_output=True)
        _git(r, "init", "-q", "-b", "main")
        _git(r, "remote", "add", "origin", str(remoto))
        (r / "a").write_text("a\n", encoding="utf-8")
        _git(r, "add", "a")
        _git(r, "commit", "-qm", "a")
        _git(r, "tag", "-a", "v1", "-m", "pulito")

        def push(comando: str) -> tuple:
            return _esito(subprocess.run(
                [sys.executable, "-B", str(repo / "hooks" / "commit-secret-gate.py"), "push"], text=True, timeout=60,
                input=json.dumps({"tool_name": "Bash", "tool_input": {"command": comando}, "cwd": str(r)}),
                capture_output=True, env=dict(os.environ, PYTHONUTF8="1", **GIT_ENV)))
        assert push("git push origin --tags")[0] == "silent", "G219 un push di tag puliti chiede"
        _git(r, "checkout", "-q", "--detach")
        (r / "b").write_text(f"k={GH_FINTO}\n", encoding="utf-8")
        _git(r, "add", "b")
        _git(r, "commit", "-qm", "b")
        _git(r, "tag", "v0")
        _git(r, "checkout", "-q", "main")
        for comando, atteso in (("git push origin --tags", "ask"), ("git push origin main --tags", "ask"),
                                ("git push --mirror origin", "ask"), ("git push origin 'refs/tags/*'", "ask"),
                                ("git push origin tag v0", "ask"), ("git push origin main", "silent"),
                                ("git push origin tag v1", "silent")):
            avuto, motivo = push(comando)
            assert avuto == atteso, f"G219 {comando!r}: atteso {atteso}, avuto {avuto} {motivo[:80]}"


TESTS = {"G214": test_g214, "G215": test_g215, "G216": test_g216, "G217": test_g217, "G218": test_g218,
         "G219": test_g219}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--baseline-ref")
    args = parser.parse_args()
    repo = args.repo.resolve()
    if args.baseline_ref:
        rossi, altro, saltati = [], [], []
        for nome, test in TESTS.items():
            try:
                test(repo)
            except SaltoWindows as e:
                saltati.append(nome)
                dichiara(f"{nome} (base)", e)
            except AssertionError as e:
                (rossi if str(e).startswith(nome) else altro).append(f"{nome}: {e}")
        assert not altro and len(rossi) == len(TESTS) - len(saltati), \
            "baseline non discriminante: ogni controllo deve fallire col suo codice.\n" + "\n".join(altro + rossi)
        print(f"BASELINE_DISCRIMINANTE={','.join(r.split(':')[0] for r in rossi)}")
        return 0
    saltati = []
    for nome, test in TESTS.items():
        try:
            test(repo)
        except SaltoWindows as e:
            saltati.append(nome)
            dichiara(nome, e)
    provati = [nome for nome in TESTS if nome not in saltati]
    print(f"PASS {','.join(provati)} controlli={len(provati)}" + (f" saltati={','.join(saltati)}" if saltati else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
