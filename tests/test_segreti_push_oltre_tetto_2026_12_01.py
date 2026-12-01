#!/usr/bin/env python3
"""PT01-PT05: prima di `git push`, la guardia dei segreti non tace sui commit oltre il tetto (1/12/2026, #6875).

Il modo push di hooks/commit-secret-gate.py legge i commit che il remoto non ha ancora, al massimo 300
(_PUSH_MAX_COMMIT). Prima di questa correzione i commit oltre il tetto uscivano senza controllo e senza una
parola: una chiave nel commit più vecchio di 301 passava muta. Ora la guardia chiede, con la causa
troppi-file, e dice quanti commit ha letto.

PT01 301 commit da spingere, la chiave nel più vecchio (fuori dai 300 letti): chiede.
PT02 301 commit puliti: chiede con la causa troppi-file e dice che ne ha letti 300.
PT03 300 commit puliti: muto (invariante: il tetto pieno non chiede).
PT04 5 commit, la chiave nell'ultimo: chiede per il segreto (invariante).
PT05 301 commit, la chiave nel più recente: chiede per il segreto e dice anche dei commit non letti.

La guardia gira da sola, senza dispatcher, col JSON del PreToolUse su stdin. Sulla base df8298c (dev prima
della correzione) sono rossi PT01, PT02 e PT05.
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

RADICE = Path(__file__).resolve().parent.parent
GIT = shutil.which("git") or "git"
# Una chiave finta, composta qui: scritta intera farebbe scattare il gate su questo stesso file.
CHIAVE = "AKIA" + "QWERTYUIOPASDFGH"
ENV_GIT = dict(os.environ, GIT_AUTHOR_NAME="banco", GIT_AUTHOR_EMAIL="banco@example.invalid",
               GIT_COMMITTER_NAME="banco", GIT_COMMITTER_EMAIL="banco@example.invalid",
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
# I casi rossi sulla base df8298c: gli altri due sono invarianti.
DISCRIMINANTI = ["PT01", "PT02", "PT05"]


def _git(cartella: Path, *argomenti: str) -> str:
    r = subprocess.run([GIT, "-C", str(cartella), *argomenti], capture_output=True, text=True, env=ENV_GIT)
    if r.returncode:
        raise RuntimeError(f"git {' '.join(argomenti)}: {r.stderr.strip()}")
    return r.stdout


def _vuoti(repo: Path, quanti: int) -> None:
    """`quanti` commit vuoti in coda, con commit-tree: un `git commit` per volta costa troppo su Windows."""
    albero = _git(repo, "rev-parse", "HEAD^{tree}").strip()
    padre = _git(repo, "rev-parse", "HEAD").strip()
    for i in range(quanti):
        padre = _git(repo, "commit-tree", albero, "-p", padre, "-m", f"vuoto {i}").strip()
    _git(repo, "update-ref", "refs/heads/main", padre)


def _con_file(repo: Path, nome: str, testo: str) -> None:
    (repo / nome).write_text(testo, encoding="utf-8")
    _git(repo, "add", nome)
    _git(repo, "commit", "-q", "-m", f"aggiunge {nome}")


def repository(radice: Path, nome: str, prima: int, chiave: str, dopo: int) -> Path:
    """Un repository con un remoto già allineato al primo commit, poi `prima` commit vuoti, il commit del file
    (con la chiave se `chiave` è "sì") e `dopo` commit vuoti, tutti da spingere."""
    remoto = radice / f"{nome}.git"
    _git(radice, "init", "-q", "--bare", str(remoto))
    repo = radice / nome
    _git(radice, "init", "-q", "-b", "main", str(repo))
    _con_file(repo, "LEGGIMI.txt", "inizio\n")
    _git(repo, "remote", "add", "origin", str(remoto))
    _git(repo, "push", "-q", "-u", "origin", "main")
    _vuoti(repo, prima)
    testo = f"aws_access_key_id = {CHIAVE}\n" if chiave == "sì" else "niente di segreto\n"
    _con_file(repo, "nota.txt", testo)
    _vuoti(repo, dopo)
    return repo


def decidi(guardia: Path, repo: Path) -> tuple[str, str, str]:
    """(decisione, motivo, causa) della guardia in modo push su `git push` dal repository."""
    ev = {"tool_name": "Bash", "tool_input": {"command": "git push"}, "cwd": str(repo)}
    r = subprocess.run([sys.executable, str(guardia), "push"], input=json.dumps(ev), capture_output=True,
                       text=True, encoding="utf-8", env=dict(os.environ, ARTURO_REGOLA="1"), timeout=60)
    righe = r.stdout.strip().splitlines()
    causa = next((x[len("CAUSA: "):] for x in righe if x.startswith("CAUSA: ")), "")
    if not righe or not righe[0].startswith("{"):
        return "muto", "", causa
    dati = json.loads(righe[0])["hookSpecificOutput"]
    return dati["permissionDecision"], dati.get("permissionDecisionReason", ""), causa


def prova(guardia: Path) -> list[str]:
    rossi = []
    with tempfile.TemporaryDirectory() as t:
        radice = Path(t)
        # PT01: la chiave nel più vecchio dei 301, fuori dai 300 che la guardia legge.
        d, motivo, _ = decidi(guardia, repository(radice, "pt01", 0, "sì", 300))
        if d != "ask":
            rossi.append(f"PT01 chiave nel commit 301 da spingere: atteso ask, ottenuto {d}")
        # PT02: 301 commit puliti.
        d, motivo, causa = decidi(guardia, repository(radice, "pt02", 0, "no", 300))
        if d != "ask" or causa != "troppi-file" or "300" not in motivo:
            rossi.append(f"PT02 301 commit puliti: atteso ask troppi-file con 300 nel testo, "
                         f"ottenuto {d} causa={causa!r} motivo={motivo[:120]!r}")
        # PT03: 300 commit puliti, il tetto pieno.
        d, motivo, _ = decidi(guardia, repository(radice, "pt03", 0, "no", 299))
        if d != "muto":
            rossi.append(f"PT03 300 commit puliti: atteso muto, ottenuto {d}: {motivo[:120]!r}")
        # PT04: pochi commit, la chiave nell'ultimo.
        d, motivo, _ = decidi(guardia, repository(radice, "pt04", 4, "sì", 0))
        if d != "ask" or CHIAVE in motivo or "AWS" not in motivo:
            rossi.append(f"PT04 chiave in 5 commit: atteso ask per AWS, ottenuto {d}: {motivo[:120]!r}")
        # PT05: 301 commit, la chiave nel più recente: il segreto e i commit non letti, nella stessa conferma.
        d, motivo, _ = decidi(guardia, repository(radice, "pt05", 300, "sì", 0))
        if d != "ask" or "AWS" not in motivo or "300" not in motivo:
            rossi.append(f"PT05 chiave nel più recente di 301: atteso ask con AWS e 300 nel testo, "
                         f"ottenuto {d}: {motivo[:160]!r}")
    return rossi


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=str(RADICE),
                        help="l'albero con hooks/ (il gate passa la casa finta o la copia della base)")
    parser.add_argument("--baseline-ref", help="la base della controprova: la sceglie --repo")
    parser.add_argument("--guardia", help="la guardia da provare, al posto di <repo>/hooks/commit-secret-gate.py")
    args = parser.parse_args()
    guardia = Path(args.guardia) if args.guardia else Path(args.repo) / "hooks" / "commit-secret-gate.py"
    if not guardia.is_file():
        print(f"ROSSO PT00 la guardia non c'è: {guardia}")
        return 1
    rossi = prova(guardia)
    if args.baseline_ref:
        # Controprova: sulla base devono cadere proprio i casi che la correzione ripara.
        codici = sorted(r.split()[0] for r in rossi)
        if codici == DISCRIMINANTI:
            print(f"controprova su {args.baseline_ref}: rossi {', '.join(codici)}, come atteso")
            return 0
        print(f"ROSSO baseline non discriminante: rossi {codici}, attesi {DISCRIMINANTI}")
        return 1
    for r in rossi:
        print("ROSSO", r)
    print(f"PT01-PT05: {5 - len(rossi)}/5 verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
