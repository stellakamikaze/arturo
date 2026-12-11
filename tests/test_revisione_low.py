#!/usr/bin/env python3
"""Finding LOW della revisione del 13/9/2026: L01, L03, L04; L05 dalla revisione del 10/11/2026.

L02 non si applica piu' (/ui potato). Sulla base ee10fc6 ogni finding deve
fallire per conto suo.
"""
from __future__ import annotations

import argparse
import datetime
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BASH = shutil.which("bash")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def riga(testo: str, frammento: str) -> str:
    return next((row for row in testo.splitlines() if frammento in row), "")


def test_l01(repo: Path) -> None:
    readme = read(repo / "README.md")
    gh = riga(readme, "gh → gh-destructive-guard.py")
    assert "blocco" in gh, f"L01 il diagramma dice solo ask per una guardia che blocca: {gh.strip()!r}"
    commit = riga(readme, "commit-secret-gate.py     │")
    assert commit.rstrip().endswith("ask"), f"L01 il diagramma non dice l'esito del gate segreti: {commit.strip()!r}"
    statusline = riga(readme, "- `statusline.js`")
    if "branch" not in read(repo / "hooks" / "statusline.js"):
        assert "branch" not in statusline, "L01 il README promette il branch nella statusline, che non lo legge"


# Due entry con la stessa data: il segnalibro deve distinguerle dal titolo.
NOVITA_FIXTURE = """# Novita

## 2026-09-13 — Quarta

testo

## 2026-09-13 — Terza

testo

## 2026-09-02 — Seconda

testo

## 2026-08-17 — Prima

testo
"""


def avviso_novita(repo: Path, viste: str | None, vecchia: str | None, ricordata: str | None = None) -> str:
    with tempfile.TemporaryDirectory(prefix="arturo-l03-") as tmp:
        if ricordata is not None:
            (Path(tmp) / "home" / ".claude" / "session-env").mkdir(parents=True)
            (Path(tmp) / "home" / ".claude" / "session-env" / "novita-ricordata").write_text(ricordata, encoding="utf-8")
        home = Path(tmp) / "home"
        config = home / ".claude"
        (config / "hooks").mkdir(parents=True)
        (config / "session-env").mkdir(exist_ok=True)
        shutil.copy(repo / "hooks" / "session-start.sh", config / "hooks" / "session-start.sh")
        (config / "NOVITA.md").write_text(NOVITA_FIXTURE, encoding="utf-8")
        if viste is not None:
            (config / "session-env" / "novita-viste").write_text(viste, encoding="utf-8")
        if vecchia is not None:
            (config / "session-env" / "novita-vista").write_text(vecchia, encoding="utf-8")
        # Le basi prima del 20/10/2026 rinominavano via osascript la finestra in primo piano del Terminale
        # vero ("Claude: arturo-l03-..."): un osascript finto in testa al PATH tiene il banco nella sandbox.
        finti = Path(tmp) / "bin"
        finti.mkdir()
        (finti / "osascript").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        (finti / "osascript").chmod(0o755)
        env = {"HOME": str(home), "USERPROFILE": str(home),
               "PATH": f"{finti}{os.pathsep}{os.environ.get('PATH', '')}"}
        result = subprocess.run([BASH, str(config / "hooks" / "session-start.sh")], cwd=tmp, text=True,
                                capture_output=True, env=env, timeout=30, check=False)
        return next((row for row in result.stdout.splitlines() if row.startswith("NOVITA")), "")


def test_l03(repo: Path) -> None:
    got = avviso_novita(repo, "2026-09-13 — Terza\n", None)
    assert "3 aggiornamenti" in got, f'L03 vista solo "Terza": "Quarta" (stessa data), "Seconda" e "Prima" restano da leggere, avviso={got!r}'
    got = avviso_novita(repo, "2026-09-13 — Quarta\n2026-09-13 — Terza\n2026-09-02 — Seconda\n2026-08-17 — Prima\n", None)
    assert got == "", f"L03 controllo: tutte viste, nessun avviso atteso, avviso={got!r}"
    got = avviso_novita(repo, None, "2026-09-02")
    assert "2 aggiornamenti" in got, f"L03 il vecchio segnalibro deve valere come viste fino a quella data, avviso={got!r}"
    # 5/12/2026: la riga esce una volta a settimana, non a ogni avvio.
    settimana = datetime.date.today().strftime("%G-W%V")
    got = avviso_novita(repo, "2026-09-13 — Terza\n", None, settimana + "\n")
    assert got == "", f"L03 già ricordata questa settimana, nessun avviso atteso, avviso={got!r}"
    got = avviso_novita(repo, "2026-09-13 — Terza\n", None, "2020-W01\n")
    assert "3 aggiornamenti" in got, f"L03 ricordata una settimana fa, l'avviso torna, avviso={got!r}"
    novita = read(repo / "commands" / "novita.md")
    assert '>> "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/session-env/novita-viste"' in novita, "L03 /novita non segna le entry una per una"
    assert "novità AAAA-MM-GG — Titolo" in novita, "L03 /novita non passa allo sparring l'intestazione dell'entry"
    assert "novità AAAA-MM-GG — Titolo" in read(repo / "commands" / "sparring.md"), "L03 /sparring non sa partire da un'entry precisa"


def test_l04(repo: Path) -> None:
    license_file = repo / "LICENSE"
    assert license_file.is_file(), "L04 manca il file LICENSE di Arturo"
    text = read(license_file)
    assert text.startswith("MIT License") and "Federico Nejrotti" in text, "L04 LICENSE non e' la MIT intestata all'autore"
    readme = read(repo / "README.md")
    sezione = readme[readme.find("## Licenza"):]
    assert "MIT" in sezione and "LICENSE" in sezione, "L04 il README non rimanda alla licenza"


def test_l05(repo: Path) -> None:
    """ALT-1: /novita segna come vista l'intestazione com'è, anche con $, backtick e virgolette."""
    novita = read(repo / "commands" / "novita.md")
    blocchi = novita.split("```bash\n")[1:]
    blocco = next((b.split("```")[0] for b in blocchi if "novita-viste" in b and "Segnata come vista" in b), "")
    assert "AAAA-MM-GG — Titolo" in blocco, "L05 /novita non ha più il blocco che segna l'entry vista"
    titolo = '2026-12-01 — Il "prezzo" di $HOME e `date` costa 5$'
    blocco = blocco.replace("AAAA-MM-GG — Titolo", titolo, 1)
    with tempfile.TemporaryDirectory(prefix="arturo-l05-") as tmp:
        home = Path(tmp) / "home"
        home.mkdir()
        env = {"HOME": str(home), "USERPROFILE": str(home), "PATH": os.environ.get("PATH", "")}
        r = subprocess.run([BASH, "-c", blocco], cwd=tmp, text=True, capture_output=True, env=env,
                           timeout=30, check=False)
        viste = home / ".claude" / "session-env" / "novita-viste"
        got = viste.read_text(encoding="utf-8") if viste.is_file() else ""
    assert got == titolo + "\n", f"L05 /novita segna un titolo diverso da quello raccontato: {got!r} {r.stderr!r}"


TESTS = {"L01": test_l01, "L03": test_l03, "L04": test_l04, "L05": test_l05}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--baseline-ref")
    args = parser.parse_args()
    repo = args.repo.resolve()
    if args.baseline_ref:
        failed = []
        for name, test in TESTS.items():
            try:
                test(repo)
            except AssertionError:
                failed.append(name)
        assert failed == list(TESTS), f"baseline non discriminante: falliscono solo {failed} su {list(TESTS)}"
        print(f"BASELINE_DISCRIMINANTE={','.join(failed)}")
        return 0
    for test in TESTS.values():
        test(repo)
    print(f"PASS {','.join(TESTS)} finding={len(TESTS)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
