#!/usr/bin/env python3
"""AP01-AP03: l'hook di avvio lancia pochi processi, e gli avvisi restano quelli di prima (#7256, 6/12/2026).

Dopo i due lotti di Python l'avvio durava ancora 4,3 secondi su un PC Windows: lì ogni processo costa 30-70 ms,
e hooks/session-start.sh ne lanciava una cinquantina, 14 solo di git. Ora i percorsi di ~/.claude escono da un
solo rev-parse, il file HEAD e i file di una riga si leggono in bash, le tre date da un solo date.

AP01 i git lanciati dall'hook stesso sono al massimo 6 (erano 14);
AP02 cat, sed, grep, tr, wc, head, tail, basename, dirname e date lanciati dall'hook sono al massimo 2;
AP03 gli avvisi restano: HEAD scollegato, file della config modificati contati giusti, rebase a metà nel
     progetto e nella config, commit avanti, righe del file dei comandi scritte una volta sola, compact.
AP04 la cartella dell'hook si ricava anche da un percorso con le barre rovesciate, come arriva su Windows
     (C:\\...\\hooks\\session-start.sh). Senza, il gate di rilascio del 6/12/2026 era rosso su Windows in molti banchi:
     l'avvio prendeva come codice di Arturo la cartella sopra il progetto.

Il conto passa da piccoli involucri sh nel PATH, che scrivono il proprio nome in un registro. La HOME di prova ha
solo l'hook, senza passi Python e senza personale/session-start.sh: ogni riga del registro è un processo
dell'hook. Su Windows AP01 e AP02 si saltano: lì gli involucri sh al posto dei .exe non sono provati.

Invarianti (verdi anche sulla base): AP03 e AP04. Sulla base la riga del case non c'è, e AP04 non ha cosa provare.
Sulla base 2aa044a sono rossi AP01 e AP02.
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
from salti_windows import attesi_senza_salti, dichiara  # noqa: E402

CASI = ["AP01", "AP02", "AP03", "AP04"]
DISCRIMINANTI = ["AP01", "AP02"]
BASH = shutil.which("bash") or "bash"
GIT = shutil.which("git") or "git"
WINDOWS = os.name == "nt"
TETTO_GIT = 6
TETTO_ALTRI = 2
CONTATI = ("cat", "sed", "grep", "tr", "wc", "head", "tail", "basename", "dirname", "date")
TOGLI = ("CLAUDE_ENV_FILE", "ARTURO_CODICE", "CLAUDE_PLUGIN_ROOT", "ARTURO_AVVIO_CORPO", "ARTURO_AVVIO_TETTO_MS",
         "ARTURO_CONFIG_CONTROLLATA", "ARTURO_CONFIG_RIGHE", "ARTURO_RESTANTE", "ARTURO_SEGNALAZIONI",
         "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")


def scrivi(percorso: Path, testo: str) -> None:
    percorso.parent.mkdir(parents=True, exist_ok=True)
    with open(str(percorso), "w", encoding="utf-8", newline="\n") as f:
        f.write(testo)


def git(cartella: Path, *argomenti: str) -> str:
    return subprocess.run([GIT, "-C", str(cartella), *argomenti], check=True, capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout


def repo_con_commit(cartella: Path, file: dict) -> None:
    cartella.mkdir(parents=True, exist_ok=True)
    git(cartella, "init", "-q", "-b", "main")
    git(cartella, "config", "user.email", "prova@example.invalid")
    git(cartella, "config", "user.name", "Prova")
    git(cartella, "config", "commit.gpgsign", "false")
    for nome, testo in file.items():
        scrivi(cartella / nome, testo)
    git(cartella, "add", "-A")
    git(cartella, "commit", "-q", "-m", "primo")


def casa(tmp: Path, repo: Path) -> Path:
    """Una HOME di prova: ~/.claude repository git con origin/main, solo l'hook di avvio (niente passi Python)."""
    home = tmp / "home"
    cartella = home / ".claude"
    repo_con_commit(cartella, {"hooks/session-start.sh": (repo / "hooks" / "session-start.sh").read_text(encoding="utf-8"),
                               "uno.txt": "uno\n", "due.txt": "due\n", "tre.txt": "tre\n"})
    git(cartella, "remote", "add", "origin", "https://example.invalid/altro/config.git")
    git(cartella, "update-ref", "refs/remotes/origin/main", "HEAD")
    (cartella / "session-env").mkdir(parents=True, exist_ok=True)
    (cartella / "data").mkdir(parents=True, exist_ok=True)
    scrivi(cartella / "data" / "setup-fatto", "x\n")
    # Il fetch di 6 ore non parte: l'ultimo riuscito è adesso.
    scrivi(cartella / "session-env" / "ultimo-fetch-riuscito", str(int(time.time())))
    return home


def involucri(tmp: Path, registro: Path) -> Path:
    """Una cartella di involucri: ogni comando contato scrive "PID-del-padre nome" e lancia quello vero."""
    cartella = tmp / "involucri"
    cartella.mkdir()
    for nome in ("git",) + CONTATI:
        vero = shutil.which(nome)
        if not vero:
            continue
        f = cartella / nome
        scrivi(f, f'#!/bin/sh\necho "$PPID {nome}" >> "{registro}"\nexec "{vero}" "$@"\n')
        f.chmod(0o755)
    return cartella


def avvia(home: Path, progetto: Path, dati: dict, involucro: Path | None = None, registro: Path | None = None,
          env_file: Path | None = None):
    env = {k: v for k, v in os.environ.items() if k not in TOGLI}
    env.update({"HOME": str(home), "USERPROFILE": str(home), "ARTURO_TELEMETRIA": "0",
                "ARTURO_AGGIORNAMENTI": "manuali", "GIT_TERMINAL_PROMPT": "0", "ARTURO_BANCHI_AVVIO": "0",
                "PYTHONIOENCODING": "utf-8", "ARTURO_PATH_CANDIDATE": "", "ARTURO_AVVIO_CORPO": "1",
                "TERM_PROGRAM": "prova"})
    if env_file:
        env["CLAUDE_ENV_FILE"] = str(env_file)
    if involucro:
        env["PATH"] = str(involucro) + os.pathsep + env.get("PATH", "")
    if registro and registro.exists():
        registro.unlink()
    p = subprocess.Popen([BASH, str(home / ".claude" / "hooks" / "session-start.sh")], cwd=str(progetto),
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env,
                         text=True, encoding="utf-8", errors="replace")
    uscita, _ = p.communicate(json.dumps(dati), timeout=60)
    return uscita, p.pid


def conta(registro: Path) -> dict:
    conti: dict = {}
    if not registro.exists():
        return conti
    for riga in registro.read_text(encoding="utf-8").splitlines():
        _, _, nome = riga.partition(" ")
        conti[nome] = conti.get(nome, 0) + 1
    return conti


def caso_processi(repo: Path) -> list:
    if WINDOWS:
        dichiara("AP01", "gli involucri sh al posto dei .exe non sono provati su Windows")
        dichiara("AP02", "gli involucri sh al posto dei .exe non sono provati su Windows")
        return []
    rossi = []
    tmp = Path(tempfile.mkdtemp(prefix="arturo-ap-"))
    try:
        home = casa(tmp, repo)
        progetto = tmp / "progetto"
        repo_con_commit(progetto, {"a.txt": "a\n"})
        registro = tmp / "registro.txt"
        involucro = involucri(tmp, registro)
        env_file = tmp / "env.sh"
        scrivi(env_file, "")
        avvia(home, progetto, {"source": "startup", "session_id": "ap-1"}, involucro, registro, env_file)
        conti = conta(registro)
        n_git = conti.get("git", 0)
        if n_git == 0:
            rossi.append(f"AP01 nessun git contato: gli involucri non funzionano ({conti})")
        elif n_git > TETTO_GIT:
            rossi.append(f"AP01 l'hook lancia {n_git} git, il tetto è {TETTO_GIT}")
        altri = {k: v for k, v in conti.items() if k != "git"}
        if sum(altri.values()) > TETTO_ALTRI:
            rossi.append(f"AP02 l'hook lancia {sum(altri.values())} comandi piccoli, il tetto è {TETTO_ALTRI}: {altri}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return rossi


def caso_avvisi(repo: Path) -> list:
    rossi = []
    tmp = Path(tempfile.mkdtemp(prefix="arturo-ap-"))
    try:
        home = casa(tmp, repo)
        config = home / ".claude"
        progetto = tmp / "progetto"
        repo_con_commit(progetto, {"a.txt": "a\n"})
        env_file = tmp / "env.sh"
        scrivi(env_file, "")

        # Config pulita, sul ramo: nessun avviso di config.
        uscita, _ = avvia(home, progetto, {"source": "startup"}, env_file=env_file)
        for segno in ("HEAD scollegato", "modificati e non salvati", "metà rebase", "AVANTI di", "rebase in corso"):
            if segno in uscita:
                rossi.append(f"AP03 avviso {segno!r} su una config pulita: {uscita[-400:]!r}")
        uscita, _ = avvia(home, progetto, {"source": "startup"}, env_file=env_file)
        righe = env_file.read_text(encoding="utf-8")
        for segno in ("arturo-path-completo", "arturo-zsh-come-bash"):
            if righe.count(segno) > 1:
                rossi.append(f"AP03 la riga {segno} entra {righe.count(segno)} volte nel file dei comandi")
        if righe.count("arturo-zsh-come-bash") != 1:
            rossi.append(f"AP03 la riga arturo-zsh-come-bash manca dal file dei comandi: {righe!r}")

        # Due file tracciati modificati, un commit avanti su origin, rebase a metà in progetto e config.
        scrivi(config / "uno.txt", "uno cambiato\n")
        scrivi(config / "due.txt", "due cambiato\n")
        scrivi(config / "nuovo-non-tracciato.txt", "x\n")
        git(config, "commit", "-q", "--allow-empty", "-m", "avanti")
        git(config, "update-ref", "refs/remotes/origin/main", "HEAD~1")
        git_progetto = Path(git(progetto, "rev-parse", "--absolute-git-dir").strip())
        (git_progetto / "rebase-merge").mkdir()
        git_config = Path(git(config, "rev-parse", "--absolute-git-dir").strip())
        (git_config / "rebase-apply").mkdir()
        uscita, _ = avvia(home, progetto, {"source": "compact", "session_id": "ap-2"}, env_file=env_file)
        attesi = {
            "CONFIG: 2 file di ~/.claude modificati": "file modificati contati",
            "GIT: rebase in corso": "rebase nel progetto",
            "CONFIG: ~/.claude è a metà rebase": "rebase nella config",
            "AVANTI di 1 commit": "commit avanti",
            "COMPACT APPENA AVVENUTO": "compact",
        }
        for segno, cosa in attesi.items():
            if segno not in uscita:
                rossi.append(f"AP03 manca l'avviso del {cosa} ({segno!r}): {uscita[-600:]!r}")
        if "HEAD scollegato" in uscita:
            rossi.append("AP03 avviso di HEAD scollegato con la config su un ramo")

        # HEAD scollegato.
        (git_config / "rebase-apply").rmdir()
        git(config, "checkout", "-q", "--detach")
        uscita, _ = avvia(home, progetto, {"source": "startup"}, env_file=env_file)
        if "HEAD scollegato" not in uscita:
            rossi.append(f"AP03 manca l'avviso di HEAD scollegato: {uscita[-400:]!r}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return rossi


def caso_cartella(repo: Path) -> list:
    """La riga del case che ricava la cartella dell'hook, provata con i percorsi di Windows e di macOS.

    Codice e percorsi stanno in uno script, non sulla riga di comando: su Windows la riga di comando di bash
    riscrive le barre rovesciate e i percorsi /c/..., e il caso provava un'altra cosa."""
    riga = next((r for r in (repo / "hooks" / "session-start.sh").read_text(encoding="utf-8").splitlines()
                 if r.startswith('case "${BASH_SOURCE[0]}"')), None)
    if riga is None:
        return []
    codice = riga.replace('"${BASH_SOURCE[0]}"', '"$p"').replace("${BASH_SOURCE[0]%", "${p%")
    attesi = [("C:\\a b\\arturo\\hooks\\session-start.sh", "C:\\a b\\arturo\\hooks"),
              ("/c/a b/arturo/hooks/session-start.sh", "/c/a b/arturo/hooks"),
              ("session-start.sh", "."), ("/session-start.sh", "/")]
    corpo = "".join(f"p='{percorso}'\n{codice}\nprintf '%s\\n' \"${{_qui:-/}}\"\n" for percorso, _ in attesi)
    rossi = []
    with tempfile.TemporaryDirectory() as d:
        script = Path(d) / "cartella.sh"
        script.write_bytes(corpo.encode("utf-8"))
        r = subprocess.run([BASH, str(script)], capture_output=True, text=True, encoding="utf-8")
    uscite = r.stdout.splitlines()
    for i, (percorso, attesa) in enumerate(attesi):
        trovata = uscite[i] if i < len(uscite) else None
        if trovata != attesa:
            rossi.append(f"AP04 da {percorso!r} la cartella dell'hook è {trovata!r}, attesa {attesa!r} {r.stderr[-200:]!r}")
    return rossi


def prova(repo: Path) -> list:
    return caso_processi(repo) + caso_avvisi(repo) + caso_cartella(repo)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--baseline-ref")
    argomenti = parser.parse_args()
    rossi = prova(Path(argomenti.repo))
    if argomenti.baseline_ref:
        codici = sorted({r.split()[0] for r in rossi})
        attesi = attesi_senza_salti(DISCRIMINANTI)
        assert codici == attesi, f"baseline non discriminante: rossi {codici}, attesi {attesi}: {rossi}"
        print(f"BASELINE_DISCRIMINANTE={','.join(codici)}")
        return 0
    for r in rossi:
        print("ROSSO", r)
    codici = {r.split()[0] for r in rossi}
    print(f"processi dell'avvio: {len(CASI) - len(codici)}/{len(CASI)} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
