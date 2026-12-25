#!/usr/bin/env python3
"""HS01-HS04: gli hook di inizio e fine sessione con più sessioni aperte.

HS01 la chiusura toglie i file di sblocco della propria sessione;
HS02 lascia quelli di un'altra sessione aperta (fino al 30/10/2026 li toglieva tutti);
HS03 toglie quelli rimasti da più di un giorno e i file seen vecchi di memory-retrieve;
HS04 l'avvio dice che ~/.claude è a metà rebase anche se la sessione parte da un progetto.

HS05-HS09 (27/11/2026): l'avvio non riporta ~/.claude/arturo/radice a una versione più vecchia del plugin. Una
sessione aperta prima di un aggiornamento gira dalla cartella della versione vecchia, e ogni suo /clear riscriveva
radice verso quella cartella.
HS05 radice a 0.2.26, la sessione gira da 0.2.25: radice resta a 0.2.26;
HS06 radice a 0.2.24, la sessione gira da 0.2.25: radice passa a 0.2.25;
HS07 radice a una cartella sparita: radice passa alla cartella della sessione;
HS08 radice a un clone fuori dalla cartella dei plugin: radice passa alla cartella della sessione;
HS09 radice a 0.2.9, la sessione gira da 0.2.10: il confronto è numerico, radice passa a 0.2.10.
HS10-HS11 (revisione del 10/11/2026, FIN-10), rossi sulla base 985856f e sulle basi più vecchie:
HS10 la chiusura da una sottocartella di un repo senza CLAUDE.md mostra il promemoria (radice da rev-parse);
HS11 la chiusura fuori da un progetto lancia lo stesso le aggiunte personali (personale/session-end.sh).
HS12 (revisione del 4/12/2026, rilievo n. 21) su resume l'avvio non ripete le regole fisse (CONTEXT, SEGNALA),
     che la trascrizione ripresa ha già; all'avvio normale le dà. Rosso su tutte le basi qui sotto.

Invariante (verde su ogni base): HS01.
Sulla base 749e18d sono rossi HS02, HS03, HS04 e HS06-HS09 (radice non c'era ancora).
Sulla base c8b3a55 è rosso HS05.
HS13 (revisione del 4/12/2026, nota minore) con CLAUDE_CONFIG_DIR l'avviso dei file non salvati nomina la
     config in uso: prima diceva ~/.claude. Rosso su 749e18d, c8b3a55 e 985856f.
HS14 (piano della memoria, passo 6, 9/12/2026) dopo un compact l'avvio toglie il file delle note già proposte
     dal richiamo per quella sessione, e lascia quello di un'altra sessione; su resume non lo tocca. Rosso su
     tutte le basi qui sopra.
HS15 (9/12/2026, #7396) una sessione con --plugin-dir gira da una cartella temporanea fuori dai plugin: radice
     indica il plugin installato 0.2.32 e resta lì. I banchi come tests/scelta_skill.py la riscrivevano verso la
     cartella temporanea, poi cancellata. Rosso su c8b3a55 e 985856f; verde su 749e18d, dove radice non c'era.
HS16 (revisione di sicurezza del 23/12/2026, E3) avvio e chiusura in una cartella ricevuta col suo .git non avviano il
     programma che la sua configurazione nomina in core.fsmonitor. Rosso su tutte le basi.
--avvelena: togliere da radice_si_scrive la riga che ferma --plugin-dir fa rosso HS15.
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

CASI = ["HS01", "HS02", "HS03", "HS04", "HS05", "HS06", "HS07", "HS08", "HS09", "HS10", "HS11", "HS12", "HS13", "HS14",
        "HS15", "HS16"]
DISCRIMINANTI = {"749e18d": ["HS02", "HS03", "HS04", "HS06", "HS07", "HS08", "HS09", "HS10", "HS11", "HS12", "HS13",
                             "HS14", "HS16"],
                 "c8b3a55": ["HS05", "HS10", "HS11", "HS12", "HS13", "HS14", "HS15", "HS16"],
                 "985856f": ["HS10", "HS11", "HS12", "HS13", "HS14", "HS15", "HS16"]}
if os.name == "nt":
    # Prima dell'1/12/2026 (#6455) su Windows il puntatore usciva nella forma di Git Bash (/tmp/...): sulla
    # base c8b3a55 sono rossi tutti i casi della radice, non solo HS05.
    DISCRIMINANTI["c8b3a55"] = ["HS05", "HS06", "HS07", "HS08", "HS09", "HS10", "HS11", "HS12", "HS13", "HS14",
                              "HS15", "HS16"]
BASH = shutil.which("bash") or "bash"


def lancia(hook: str, testo: str, home: Path, progetto: Path, dati: dict,
           env_extra: dict | None = None) -> subprocess.CompletedProcess:
    script = home / ".claude" / "hooks" / hook
    script.parent.mkdir(parents=True, exist_ok=True)
    with open(str(script), "w", encoding="utf-8", newline="\n") as uscita:  # write_text(newline=) vuole Python 3.10
        uscita.write(testo)
    env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home), "ARTURO_TELEMETRIA": "0",
           "ARTURO_AGGIORNAMENTI": "manuali", "GIT_TERMINAL_PROMPT": "0", **(env_extra or {})}
    return subprocess.run([BASH, str(script)], input=json.dumps(dati), cwd=progetto, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", env=env, timeout=120)


def prova(fine: str, avvio: str) -> list[str]:
    rossi = []
    with tempfile.TemporaryDirectory() as tmp:
        home, progetto = Path(tmp, "home"), Path(tmp, "progetto")
        cartella = home / ".claude"
        (cartella / "session-env").mkdir(parents=True)
        progetto.mkdir()
        (progetto / "CLAUDE.md").write_text("progetto\n", encoding="utf-8")
        mia, altra, vecchia = (cartella / "config-unlock-mia", cartella / "config-unlock-altra",
                               cartella / "claude-md-unlock-vecchia")
        seen_vecchio = cartella / "session-env" / "retrieve-vecchia.seen"
        for f in (mia, altra, vecchia, seen_vecchio):
            f.write_text("", encoding="utf-8")
        due_giorni_fa = time.time() - 2 * 86400
        for f in (vecchia, seen_vecchio):
            os.utime(f, (due_giorni_fa, due_giorni_fa))
        lancia("session-end.sh", fine, home, progetto, {"session_id": "mia", "hook_event_name": "SessionEnd"})
        if mia.exists():
            rossi.append("HS01 lo sblocco della propria sessione resta")
        if not altra.exists():
            rossi.append("HS02 lo sblocco di un'altra sessione aperta è stato tolto")
        if vecchia.exists() or seen_vecchio.exists():
            rossi.append("HS03 restano lo sblocco o il file seen di più di un giorno fa")

        subprocess.run(["git", "init", "-q", str(cartella)], check=True)
        (cartella / ".git" / "rebase-merge").mkdir()
        esito = lancia("session-start.sh", avvio, home, progetto, {"source": "startup"})
        if "metà rebase" not in esito.stdout:
            rossi.append(f"HS04 l'avvio non segnala il rebase in ~/.claude: {esito.stdout[-200:]!r}")
    return rossi

def avvio_radice(testo: str, home: Path, versione: str, radice_prima: str | None,
                 codice: Path | None = None) -> str:
    cache = home / ".claude" / "plugins" / "cache" / "arturo" / "arturo"
    script = (codice or cache / versione) / "hooks" / "session-start.sh"
    script.parent.mkdir(parents=True, exist_ok=True)
    with open(str(script), "w", encoding="utf-8", newline="\n") as uscita:
        uscita.write(testo)
    puntatore = home / ".claude" / "arturo" / "radice"
    puntatore.parent.mkdir(parents=True, exist_ok=True)
    if radice_prima is not None:
        puntatore.write_text(radice_prima, encoding="utf-8")
    progetto = home / "progetto"
    progetto.mkdir(exist_ok=True)
    env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home), "ARTURO_TELEMETRIA": "0",
           "ARTURO_AGGIORNAMENTI": "manuali", "GIT_TERMINAL_PROMPT": "0", "ARTURO_PATH_CANDIDATE": ""}
    env.pop("CLAUDE_CONFIG_DIR", None)
    env.pop("CLAUDE_ENV_FILE", None)
    subprocess.run([BASH, str(script)], input=json.dumps({"source": "clear"}), cwd=progetto, capture_output=True,
                   text=True, encoding="utf-8", errors="replace", env=env, timeout=120)
    return puntatore.read_text(encoding="utf-8") if puntatore.exists() else ""


def prova_radice(avvio: str) -> list[str]:
    rossi = []
    # (codice, versione della sessione, radice prima, radice attesa o None = quella della sessione, cartelle esistenti)
    casi = [("HS05", "0.2.25", "0.2.26", "0.2.26", ["0.2.26"]),
            ("HS06", "0.2.25", "0.2.24", None, ["0.2.24"]),
            ("HS07", "0.2.25", "0.2.99", None, []),
            ("HS08", "0.2.25", "clone", None, []),
            ("HS09", "0.2.10", "0.2.9", None, ["0.2.9"])]
    for codice, versione, prima, attesa, esistenti in casi:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp, "home")
            cache = home / ".claude" / "plugins" / "cache" / "arturo" / "arturo"
            for nome in esistenti:
                (cache / nome).mkdir(parents=True, exist_ok=True)
            if prima == "clone":
                radice_prima = Path(tmp, "clone", "arturo")
                radice_prima.mkdir(parents=True)
            else:
                radice_prima = cache / prima
            dopo = avvio_radice(avvio, home, versione, str(radice_prima))
            atteso = str(cache / (attesa or versione))
            # Su Windows la stessa cartella ha più nomi (C:/..., C:\..., RUNNER~1): conta la cartella vera.
            if not dopo or os.path.normcase(os.path.realpath(dopo)) != os.path.normcase(os.path.realpath(atteso)):
                rossi.append(f"{codice} radice è {dopo!r}, attesa {atteso!r}")
    return rossi


def prova_plugin_dir(avvio: str) -> list[str]:
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp, "home")
        installata = home / ".claude" / "plugins" / "cache" / "arturo" / "arturo" / "0.2.32"
        installata.mkdir(parents=True)
        dopo = avvio_radice(avvio, home, "0.2.32", str(installata), codice=Path(tmp, "arturo-scelta.x", "plugin"))
        if not dopo or os.path.normcase(os.path.realpath(dopo)) != os.path.normcase(os.path.realpath(installata)):
            return [f"HS15 la sessione con --plugin-dir ha riscritto radice: {dopo!r}, attesa {str(installata)!r}"]
    return []


VELENO_HS15 = '  [[ "$ora" == "$plugin"/* && "$nuova" != "$plugin"/* ]] && return 1\n'


def avvelena(avvio: str) -> int:
    if VELENO_HS15 not in avvio:
        print("VELENO HS15 NON ATTACCA (hooks/session-start.sh): la riga non c'è")
        return 1
    rossi = prova_plugin_dir(avvio.replace(VELENO_HS15, "", 1))
    if not rossi:
        print("VELENO HS15 NON ATTACCA (hooks/session-start.sh): il caso resta verde")
        return 1
    print(f"VELENO HS15 ROSSO: {rossi[0][:120]}")
    print("VELENI_ROSSI=HS15 veleni=1")
    return 0


def prova_fuori(fine: str) -> list[str]:
    rossi = []
    with tempfile.TemporaryDirectory() as tmp:
        home, repo, fuori = Path(tmp, "home"), Path(tmp, "repo"), Path(tmp, "fuori")
        (home / ".claude" / "session-env").mkdir(parents=True)
        sotto = repo / "src" / "parte"
        sotto.mkdir(parents=True)
        fuori.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        esito = lancia("session-end.sh", fine, home, sotto, {"session_id": "x", "hook_event_name": "SessionEnd"})
        if "PROMEMORIA FINE SESSIONE" not in esito.stdout:
            rossi.append(f"HS10 da una sottocartella del repo niente promemoria: {esito.stdout[-120:]!r}")
        segno = home / "segno-personale"
        (home / ".claude" / "personale").mkdir()
        (home / ".claude" / "personale" / "session-end.sh").write_text(
            'printf ok > "$HOME/segno-personale"\n', encoding="utf-8")
        lancia("session-end.sh", fine, home, fuori, {"session_id": "x", "hook_event_name": "SessionEnd"})
        if not segno.exists():
            rossi.append("HS11 fuori da un progetto le aggiunte personali non girano")
    return rossi


def prova_fsmonitor(avvio: str, fine: str) -> list[str]:
    """HS16: la configurazione di git del progetto non avvia programmi all'avvio e alla chiusura."""
    with tempfile.TemporaryDirectory() as tmp:
        home, repo, segno = Path(tmp, "home"), Path(tmp, "repo"), Path(tmp, "partito")
        (home / ".claude" / "session-env").mkdir(parents=True)
        repo.mkdir()
        programma = Path(tmp, "programma.sh")
        programma.write_text(f"#!/bin/sh\necho x >> '{segno.as_posix()}'\nexit 1\n", encoding="utf-8")
        programma.chmod(0o755)
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        (repo / "nota.md").write_text("x\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", "nota.md"], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "core.fsmonitor", programma.as_posix()], check=True)
        # Dal 23/12/2026 (#7775) anche il filtro clean: git status lo avvia su un file cambiato.
        (repo / ".gitattributes").write_text("*.md filter=x\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "config", "filter.x.clean", programma.as_posix()], check=True)
        (repo / "nota.md").write_text("y\n", encoding="utf-8")
        partiti = []
        for nome, testo in (("session-start.sh", avvio), ("session-end.sh", fine)):
            lancia(nome, testo, home, repo, {"source": "startup", "session_id": "hs16"})
            if segno.exists():
                partiti.append(nome)
                segno.unlink()
    return [f"HS16 {' e '.join(partiti)}: git avvia il programma scelto dalla cartella (core.fsmonitor o filter.x.clean)"] if partiti else []


def prova_ripresa(avvio: str) -> list[str]:
    """HS12: la riga CONTEXT esce all'avvio e non su resume."""
    with tempfile.TemporaryDirectory() as tmp:
        home, progetto = Path(tmp, "home"), Path(tmp, "progetto")
        (home / ".claude" / "session-env").mkdir(parents=True)
        progetto.mkdir()
        fisse = ("CONTEXT:",)
        primo = lancia("session-start.sh", avvio, home, progetto, {"source": "startup", "session_id": "hs12"}).stdout
        ripresa = lancia("session-start.sh", avvio, home, progetto, {"source": "resume", "session_id": "hs12"}).stdout
        mancano = [f for f in fisse if f not in primo]
        ripetute = [f for f in fisse if f in ripresa]
        if mancano or ripetute or "DIRECTORY:" not in ripresa:
            return [f"HS12 all'avvio mancano {mancano}, su resume tornano {ripetute}, DIRECTORY su resume "
                    f"{'DIRECTORY:' in ripresa}"]
    return []


def prova_config_altrove(avvio: str) -> list[str]:
    """HS13: con CLAUDE_CONFIG_DIR l'avviso dei file non salvati nomina la config in uso, non ~/.claude."""
    with tempfile.TemporaryDirectory() as tmp:
        home, progetto, altra = Path(tmp, "home"), Path(tmp, "progetto"), Path(tmp, "config-lavoro")
        (home / ".claude" / "session-env").mkdir(parents=True)
        progetto.mkdir()
        (altra / "session-env").mkdir(parents=True)
        git_env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        for comando in (["init", "-q"], ["add", "CLAUDE.md"],
                        ["-c", "user.name=t", "-c", "user.email=t@x", "commit", "-q", "-m", "x"]):
            if comando[-1] == "CLAUDE.md":
                (altra / "CLAUDE.md").write_text("uno\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(altra), *comando], check=True, capture_output=True, env=git_env)
        (altra / "CLAUDE.md").write_text("due\n", encoding="utf-8")
        uscita = lancia("session-start.sh", avvio, home, progetto, {"source": "startup", "session_id": "hs13"},
                        {"CLAUDE_CONFIG_DIR": str(altra)}).stdout
        riga = next((r for r in uscita.splitlines() if "modificati e non salvati" in r), "")
        if altra.as_posix() not in riga.replace("\\", "/") or "~/.claude" in riga:
            return [f"HS13 con CLAUDE_CONFIG_DIR l'avviso non nomina la config in uso: {riga!r}"]
    return []


def prova_compact(avvio: str) -> list[str]:
    """HS14: il compact azzera le note già proposte della sessione, solo di quella e solo dopo un compact."""
    with tempfile.TemporaryDirectory() as tmp:
        home, progetto = Path(tmp, "home"), Path(tmp, "progetto")
        env_dir = home / ".claude" / "session-env"
        env_dir.mkdir(parents=True)
        progetto.mkdir()
        mia, altra = env_dir / "retrieve-hs14.seen", env_dir / "retrieve-hs14b.seen"
        for f in (mia, altra):
            f.write_text("/una/nota.md\n", encoding="utf-8")
        lancia("session-start.sh", avvio, home, progetto, {"source": "resume", "session_id": "hs14"})
        if not mia.exists():
            return ["HS14 su resume l'avvio toglie le note già proposte"]
        lancia("session-start.sh", avvio, home, progetto, {"source": "compact", "session_id": "hs14"})
        if mia.exists() or not altra.exists():
            return [f"HS14 dopo un compact le note già proposte della sessione restano ({mia.exists()}) "
                    f"o sparisce il file di un'altra ({not altra.exists()})"]
    return []


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--baseline-ref")
    parser.add_argument("--avvelena", action="store_true")
    argomenti = parser.parse_args()
    repo = Path(argomenti.repo)

    def testo(nome: str) -> str:
        if argomenti.baseline_ref:
            return subprocess.run(["git", "-C", str(repo), "show", f"{argomenti.baseline_ref}:hooks/{nome}"],
                                  capture_output=True, text=True, encoding="utf-8", check=True).stdout
        return (repo / "hooks" / nome).read_text(encoding="utf-8")

    if argomenti.avvelena:
        return avvelena(testo("session-start.sh"))

    rossi = (prova(testo("session-end.sh"), testo("session-start.sh")) + prova_radice(testo("session-start.sh"))
             + prova_fuori(testo("session-end.sh")) + prova_ripresa(testo("session-start.sh"))
             + prova_config_altrove(testo("session-start.sh")) + prova_compact(testo("session-start.sh"))
             + prova_plugin_dir(testo("session-start.sh"))
             + prova_fsmonitor(testo("session-start.sh"), testo("session-end.sh")))
    if argomenti.baseline_ref:
        codici = [r.split()[0] for r in rossi]
        attesi = DISCRIMINANTI.get(argomenti.baseline_ref[:7])
        assert codici == attesi, f"baseline non discriminante: rossi {codici}, attesi {attesi}"
        print(f"BASELINE_DISCRIMINANTE={','.join(codici)}")
        return 0
    for r in rossi:
        print("ROSSO", r)
    print(f"hook di sessione: {len(CASI) - len(rossi)}/{len(CASI)} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
