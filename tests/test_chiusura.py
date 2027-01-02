#!/usr/bin/env python3
"""arturo chiusura: /fine in due chiamate, una che prepara e una che chiude (#7750, 22/12/2026).

CH01 la prima chiamata stampa in ordine progetto, git, inventario, validate del codice, todo aperti, handoff, intestazione,
     comando per chiudere e istruzioni. Con soli testi il validate non parte. Un uso sbagliato esce 3.
CH02 le istruzioni portano solo i casi di oggi: il worktree solo in un worktree. Ogni file nominato in bin/chiusura.py
     esiste, ogni shared/fine-*.md si legge da qualche parte, e nessun percorso è di quelli che Read non sa aprire.
CH03 in una cartella che non è ancora un progetto escono anche i todo di "generale", dove finisce "ricordami di…", e la riga
     che dice come mettere i nuovi sotto il progetto giusto (l'ha trovato X08 di test_revisione_ciclo5.py).
CH04 la chiamata che chiude scrive la tabella dei todo aperti del progetto, prima di "In sospeso", e salva. Una tabella
     scritta da Claude resta com'è. Handoff assente 2, uso sbagliato 5.
CH05 dalle 18 la rotazione è un fine completo, una volta al giorno; prima delle 18, o col completo già fatto, è leggera.
CH06 con un'altra sessione che ha toccato la config esce 10, dice chi avvisare e non salva niente; con --avvisati salva.
CH07 col gate rosso esce 1, dice di correggere solo le righe nominate e non salva niente.
CH08 le note da annunciare e la domanda della settimana escono nel fine completo, non nel leggero: lì non le legge nessuno.
CH09 con centinaia di todo e di file l'uscita resta sotto 30.000 caratteri, oltre cui Claude Code la mette in un file, e un
     caso che non ci sta si dà col percorso.
CH10 il testo che entra nel contesto a ogni /fine pesa meno di 9.000 byte, in rotazione meno di 10.000.
CH11 una sessione di prova finisce alla prima chiamata, senza fasi e senza handoff.
CH12 le note che Claude Code ha già scritto sul progetto escono col nome e la descrizione, e la scheda prende solo ciò che
     manca. Con un handoff recente di un altro computer, dove quelle note non arrivano, la scheda prende anche i loro fatti.
     A memoria automatica spenta non escono. Con autoMemoryDirectory escono solo quelle dell'ultimo giorno.
CH13 un percorso che non è un handoff esce 5 e non si tocca, un handoff che non è UTF-8 esce 2 e resta com'era (#8042).

L'uscita breve, i conflitti, la retention, il salvataggio automatico e la seconda config li provano F22, F25, F41, F42, F45,
F48 e F49 di test_fine_inizio.py. Sulla base a16bf087 (il dev prima) il comando non c'è: ogni caso è rosso.
--avvelena rompe una copia per caso.
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PARTI = ["bin", "hooks", "shared", "commands", "scripts"]
SID = "s-mia-0001"
HANDOFF = ("# Session Handoff\n## Progetto\n- Nome: libro / Branch: main / Status: in progress\n- Sessione: " + SID + "\n\n"
           "## Ripartenza\nIl capitolo tre aspetta.\nProssimo passo: rileggo il capitolo.\n\n## In sospeso\n- CODA\n")
TABELLA = ("## Task Pendenti\n\n| ID | Progetto | Priorità | Task | Status | Descrizione | Chi |\n|---|---|---|---|---|---|---|\n"
           "| #1 | libro | alta | SCRITTA-DA-CLAUDE | da fare | Servono le note | {chi} |\n\n")
# La stessa CLI con un'altra ora di inizio della sera: dopo le 18 e prima delle 18 a qualunque ora giri il banco.
A_UN_ORA = ("import sys; sys.path.insert(0, sys.argv[1]); import chiusura; chiusura.ORA_COMPLETO = int(sys.argv[2]); "
            "sys.stdout.reconfigure(encoding='utf-8', errors='replace'); sys.exit(chiusura.main(sys.argv[3:]))")


class Lab:
    def __init__(self, codice: Path):
        self.tmp = Path(tempfile.mkdtemp(prefix="arturo-chiusura-"))
        self.home = self.tmp / "home"
        self.cl = self.home / ".claude"
        self.cl.mkdir(parents=True)
        for parte in PARTI:
            shutil.copytree(codice / parte, self.cl / parte, ignore=shutil.ignore_patterns("__pycache__", "*.local"))
        self.scrivi(self.cl / ".gitignore", "data/correzioni/\n__pycache__/\n")
        self.finti = self.tmp / "finti"
        self.scrivi(self.finti / "gh", "#!/bin/sh\necho PRIVATE\n").chmod(0o755)
        self.scrivi(self.finti / "claude", "#!/bin/sh\necho '[]'\n").chmod(0o755)
        # Il validate vuole un controllo che ci sia ovunque: sui computer di GitHub ruff e pytest non sono installati.
        self.scrivi(self.finti / "ruff", "#!/bin/sh\n[ \"$1\" = --version ] && exit 0\necho 'conta.py: errore di sintassi'\nexit 1\n").chmod(0o755)
        self.sessioni = self.tmp / "cc" / "sessions"
        self.sessioni.mkdir(parents=True)
        self.libro = self.home / "Documents" / "ClaudeCode" / "libro"
        self.libro.mkdir(parents=True)
        self.git(self.libro, "init", "-q", "-b", "main")
        self.git(self.libro, "commit", "-q", "--allow-empty", "-m", "COMMIT-DEL-LIBRO")
        self.trascrizione([])
        self.todo("Rileggere il capitolo", "--progetto", "libro", "--chi", "io", "--priorita", "alta", "--note", "Servono le note")
        self.hdir = self.cl / "data" / "handoffs" / "libro"

    def scrivi(self, f: Path, testo: str) -> Path:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(testo, encoding="utf-8")
        return f

    def trascrizione(self, scritti: list, *altre: dict) -> None:
        """La trascrizione di questa sessione, coi file che ha scritto."""
        righe = [{"type": "user", "timestamp": "2026-12-22T09:00:00.000Z", "cwd": str(self.libro), "message": {"content": "riprendi"}}]
        righe += [{"timestamp": "2026-12-22T09:01:00.000Z", "cwd": str(self.libro), "message": {"content": [
            {"type": "tool_use", "id": f"t{n}", "name": "Write", "input": {"file_path": str(f)}}]}} for n, f in enumerate(scritti)]
        self.scrivi(self.cl / "projects" / "-libro" / f"{SID}.jsonl", "".join(json.dumps(r) + "\n" for r in [*righe, *altre]))

    def env(self) -> dict:
        e = {k: v for k, v in os.environ.items() if not k.startswith(("ARTURO_", "CLAUDE", "GIT_")) and k != "PROJECTS_BASE"}
        e.update(HOME=str(self.home), USERPROFILE=str(self.home), ARTURO_TELEMETRIA="0", PYTHONDONTWRITEBYTECODE="1",
                 PYTHONIOENCODING="utf-8", CLAUDE_CODE_SESSION_ID=SID, FINE_CODA_SESSIONI=str(self.sessioni),
                 ARTURO_CLAUDE=str(self.finti / "claude"),
                 GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="Prova", GIT_COMMITTER_NAME="Prova",
                 GIT_AUTHOR_EMAIL="prova@example.invalid", GIT_COMMITTER_EMAIL="prova@example.invalid",
                 PATH=f"{self.finti}{os.pathsep}{os.environ.get('PATH', '')}")
        return e

    def lancia(self, argv: list, cwd: Path | None = None) -> subprocess.CompletedProcess:
        return subprocess.run(argv, cwd=str(cwd or self.libro), capture_output=True, text=True, encoding="utf-8",
                              errors="replace", env=self.env(), timeout=180)

    def git(self, cartella: Path, *argomenti: str) -> str:
        r = self.lancia(["git", "-C", str(cartella), *argomenti], cwd=self.home)
        assert r.returncode == 0, f"preparazione: git {argomenti}: {r.stderr}"
        return r.stdout.strip()

    def arturo(self, *argomenti: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
        return self.lancia([sys.executable, "-B", str(self.cl / "bin" / "arturo"), *argomenti], cwd)

    def todo(self, titolo: str, *argomenti: str, cwd: Path | None = None) -> None:
        r = self.arturo("todo", "aggiungi", titolo, *argomenti, cwd=cwd)
        assert r.returncode == 0, f"preparazione: todo {titolo}: {r.stdout} {r.stderr}"

    def chiusura(self, codice: str, atteso: int, *argomenti: str, cwd: Path | None = None, sera: int | None = None) -> str:
        r = self.arturo("chiusura", *argomenti, cwd=cwd) if sera is None else \
            self.lancia([sys.executable, "-B", "-c", A_UN_ORA, str(self.cl / "bin"), str(sera), *argomenti], cwd)
        assert r.returncode == atteso, f"{codice} exit {r.returncode}, atteso {atteso}: {r.stdout[-400:]} {r.stderr[-300:]}"
        return r.stdout

    def config(self) -> None:
        """~/.claude diventa un repository con una copia online privata: la coda ci fa commit e push."""
        self.git(self.cl, "init", "-q", "-b", "main")
        self.git(self.cl, "add", "-A")
        self.git(self.cl, "commit", "-q", "-m", "config")
        self.git(self.tmp, "init", "-q", "--bare", "-b", "main", str(self.tmp / "config.git"))
        self.git(self.cl, "remote", "add", "origin", str(self.tmp / "config.git"))
        self.git(self.cl, "push", "-q", "origin", "main")

    def handoff(self, testo: str = HANDOFF) -> Path:
        return self.scrivi(self.hdir / "HANDOFF_2026-12-22_10-00.md", testo)

    def salvato(self, f: Path) -> bool:
        """Il file sta nella copia online della config."""
        return f.relative_to(self.cl).as_posix() in self.git(self.tmp / "config.git", "ls-tree", "-r", "--name-only", "main").splitlines()


def in_ordine(testo: str, pezzi: list) -> list:
    """I pezzi che mancano o che non stanno in quest'ordine."""
    fuori, da = [], 0
    for p in pezzi:
        posto = testo.find(p, da)
        fuori += [p] if posto < 0 else []
        da = max(da, posto)
    return fuori


def test_ch01(lab: Lab) -> None:
    nota = lab.scrivi(lab.libro / "nota.md", "nota\n")
    lab.trascrizione([nota])
    assert "VALIDATE" not in lab.chiusura("CH01", 0, "prepara").split("ISTRUZIONI PER")[0], "CH01 il validate parte per un testo"
    rotto = lab.scrivi(lab.libro / "conta.py", "def conta(:\n")
    lab.trascrizione([nota, rotto])
    out = lab.chiusura("CH01", 0, "prepara")
    fuori = in_ordine(out, ["PROGETTO libro", "GIT", "ramo: main", "COMMIT-DEL-LIBRO", "da salvare:", "nota.md", "INVENTARIO: 2 voci",
                            "VALIDATE DEL CODICE: ROSSO", "conta.py", "TODO APERTI DEL PROGETTO", "Rileggere il capitolo",
                            f"HANDOFF: {lab.hdir}", "INTESTAZIONE", "- Nome: libro / Branch: main", f"- Sessione: {SID}",
                            "PER CHIUDERE: python3 ", "ISTRUZIONI PER QUESTA CHIUSURA", "# /fine completo", "## Chiusura"])
    assert not fuori, f"CH01 l'uscita non ha in ordine {fuori}: {out[:2500]}"
    comando = re.search(r"PER CHIUDERE: python3 \"([^\"]+)\" chiusura chiudi \"([^\"]+)\"\n", out)
    assert comando and Path(comando.group(1)).is_file() and Path(comando.group(2)).parent == lab.hdir, \
        f"CH01 il comando per chiudere non si lancia da un'altra cartella: {comando and comando.groups()}"
    for argomenti in (("prepara", "--boh"), ("prepara", "libro", "saggio"), ("boh",)):
        lab.chiusura("CH01", 3, *argomenti)


def test_ch02(lab: Lab) -> None:
    caso = "# /fine in un worktree"
    out = lab.chiusura("CH02", 0, "prepara")
    assert "# /fine completo" in out, f"CH02 mancano le istruzioni: {out[-400:]}"
    altri = [t for t in (caso, "la sessione senza progetto", "gli handoff in uscita", "la Scoperta da proporre", "la correzione che torna",
                         "# /fine leggero") if t in out]
    assert not altri, f"CH02 una chiusura semplice porta istruzioni che non servono: {altri}"
    copia = lab.home / "copia"
    lab.git(lab.libro, "worktree", "add", "-q", "-b", "prova", str(copia))
    out = lab.chiusura("CH02", 0, "prepara", cwd=copia)
    assert caso in out and "ramo: prova (worktree)" in out and "PROGETTO libro" in out and f"HANDOFF: {lab.hdir}" in out, \
        f"CH02 in un worktree mancano il suo testo o il progetto principale: {out[:600]}"
    assert "$ARTURO_CODICE" not in out, "CH02 le istruzioni hanno un percorso che Read non sa aprire"
    sorgente = (lab.cl / "bin" / "chiusura.py").read_text(encoding="utf-8")
    stampati = set(re.findall(r'"(fine-[a-z-]+\.md)"', sorgente))
    shared = {f.name: f.read_text(encoding="utf-8") for f in (lab.cl / "shared").glob("fine-*.md")}
    assert len(stampati) > 8 and stampati <= set(shared), f"CH02 casi senza file in shared/: {sorted(stampati - set(shared))}"
    orfani = [n for n in shared if n not in stampati and not any(n in t for altro, t in shared.items() if altro != n)]
    assert not orfani, f"CH02 file che nessuna chiusura fa leggere: {orfani}"


def test_ch03(lab: Lab) -> None:
    assert "un todo nuovo va in" not in lab.chiusura("CH03", 0, "prepara"), "CH03 la riga di generale esce anche nel progetto giusto"
    lavoro = lab.home / "Documents" / "Lavoro"
    lavoro.mkdir()
    lab.todo("Chiamare la tipografia", "--chi", "tu", cwd=lavoro)
    out = lab.chiusura("CH03", 0, "prepara", cwd=lavoro)
    assert "PROGETTO lavoro" in out and 'TODO DI "generale"' in out and "Chiamare la tipografia" in out, \
        f"CH03 il todo preso in questa cartella non si vede: {out[:900]}"
    assert "aggiungi --progetto lavoro" in out, f"CH03 i todo nuovi restano fuori dall'handoff: {out[:900]}"
    out = lab.chiusura("CH03", 0, "prepara", "libro", cwd=lab.home)
    assert "aggiungi --progetto libro" in out and "TODO DI" not in out, f"CH03 col nome, da un'altra cartella: {out[:900]}"
    r = lab.arturo("todo", "modifica", "2", "--progetto", "lavoro", cwd=lavoro)
    assert r.returncode == 0 and "Chiamare la tipografia" in lab.chiusura("CH03", 0, "prepara", cwd=lavoro).split("TODO DI")[0], \
        f"CH03 il comando per spostare un todo non funziona: {r.stdout} {r.stderr}"


def test_ch04(lab: Lab) -> None:
    lab.todo("Mandare | la bozza", "--progetto", "libro", "--chi", "tu")
    lab.todo("Scegliere la copertina", "--progetto", "libro", "--chi", "decidi")
    lab.todo("LAVORO-DI-UN-ALTRO", "--progetto", "saggio")
    lab.todo("GIÀ-FATTO", "--progetto", "libro")
    lab.arturo("todo", "fatto", "5").check_returncode()
    lab.chiusura("CH04", 2, "chiudi", str(lab.hdir / "HANDOFF_2026-01-01_10-00.md"))
    for argomenti in (("chiudi",), ("chiudi", "a.md", "b.md"), ("chiudi", "a.md", "--boh"), ("chiudi", "a.md", "--vuota")):
        lab.chiusura("CH04", 5, *argomenti)
    f = lab.handoff()
    lab.config()
    out = lab.chiusura("CH04", 0, "chiudi", str(f))
    testo = f.read_text(encoding="utf-8")
    fuori = in_ordine(testo, ["## Ripartenza", "## Task Pendenti", "| #1 | libro | alta | Rileggere il capitolo | da fare | Servono le note | Claude |",
                              "| #2 | libro | media | Mandare \\| la bozza |", "| Tu: ", "| #3 |", "| Decidi tu |", "## In sospeso\n- CODA"])
    assert not fuori, f"CH04 la tabella dei todo non ha in ordine {fuori}: {testo}"
    assert "LAVORO-DI-UN-ALTRO" not in testo and "GIÀ-FATTO" not in testo, f"CH04 la tabella porta todo chiusi o di altri: {testo}"
    assert lab.salvato(f) and testo == lab.git(lab.cl, "show", f"HEAD:{f.relative_to(lab.cl).as_posix()}") + "\n", \
        f"CH04 l'handoff non è salvato con la tabella: {out[-500:]}"
    f = lab.handoff(HANDOFF.replace("## In sospeso", TABELLA.format(chi="Claude") + "## In sospeso"))
    lab.chiusura("CH04", 0, "chiudi", str(f))
    testo = f.read_text(encoding="utf-8")
    assert "SCRITTA-DA-CLAUDE" in testo and testo.count("## Task Pendenti") == 1, f"CH04 la tabella di Claude cambia: {testo}"


def test_ch05(lab: Lab) -> None:
    prima = lab.chiusura("CH05", 0, "prepara", "--rotazione", sera=24)
    assert "# /fine leggero" in prima and "# /fine completo" not in prima and re.search(r"PER CHIUDERE: .* --leggero\n", prima), \
        f"CH05 prima delle 18 la rotazione non è leggera: {prima[-300:]}"
    assert f"- Rotazione: {dt.date.today().isoformat()}" in prima, "CH05 l'intestazione non dice che è una rotazione"
    sera = lab.chiusura("CH05", 0, "prepara", "--rotazione", sera=0)
    assert "# /fine completo" in sera and "## La rotazione" in sera and "mcp__arturo__ruota" in sera \
        and re.search(r"PER CHIUDERE: .* --rotazione\n", sera), f"CH05 dalle 18 la rotazione non è completa: {sera[-300:]}"
    segno = lab.scrivi(lab.hdir / ".ultimo-fine-completo", dt.date.today().isoformat() + "\n")
    assert "# /fine leggero" in lab.chiusura("CH05", 0, "prepara", "--rotazione", sera=0), "CH05 due fini completi lo stesso giorno"
    segno.write_text("2026-01-01\n", encoding="utf-8")
    assert "# /fine completo" in lab.chiusura("CH05", 0, "prepara", "--rotazione", sera=0), "CH05 il segno di un altro giorno vale oggi"


def test_ch06(lab: Lab) -> None:
    lab.config()
    toccato = lab.cl / "bin" / "index-rigenera.py"
    toccato.write_text(toccato.read_text(encoding="utf-8") + "# modificato\n", encoding="utf-8")
    cwd = str(lab.tmp)
    lab.scrivi(lab.sessioni / f"{os.getpid()}.json", json.dumps({"pid": os.getpid(), "sessionId": "s-altra", "name": "sito", "cwd": cwd}))
    lab.scrivi(lab.sessioni.parent / "projects" / re.sub(r"[/\\:]", "-", cwd) / "s-altra.jsonl", json.dumps({"type": "assistant", "message": {
        "content": [{"type": "tool_use", "name": "Edit", "input": {"file_path": str(toccato)}}]}}) + "\n")
    f = lab.handoff()
    out = lab.chiusura("CH06", 10, "chiudi", str(f))
    assert "AVVISA sito (sessione s-altra)" in out and "--avvisati" in out, f"CH06 non dice chi avvisare: {out}"
    assert not lab.salvato(f), "CH06 la config si salva prima di aver avvisato l'altra sessione"
    lab.chiusura("CH06", 0, "chiudi", str(f), "--avvisati")
    assert lab.salvato(f), "CH06 con --avvisati la config non si salva"


def test_ch07(lab: Lab) -> None:
    lab.config()
    f = lab.handoff(HANDOFF.replace("## In sospeso", TABELLA.format(chi="Qualcuno") + "## In sospeso"))
    out = lab.chiusura("CH07", 1, "chiudi", str(f))
    assert 'Chi "Qualcuno"' in out and "correggi solo le righe nominate" in out and "Niente è stato salvato" in out, \
        f"CH07 il gate rosso non dice cosa correggere: {out}"
    assert not lab.salvato(f), "CH07 un handoff rosso si salva"


def test_ch08(lab: Lab) -> None:
    lab.config()
    r = lab.arturo("memoria", "nota", "--tipo", "feedback", "--nome", "tariffe-dal-listino", "--descrizione", "NOTA-DA-ANNUNCIARE",
                   "--testo", "Le tariffe vengono dal listino.")
    assert r.returncode == 0, f"CH08 preparazione: {r.stdout} {r.stderr}"
    f = lab.handoff()
    for opzione in ("--leggero", "--rotazione"):
        out = lab.chiusura("CH08", 0, "chiudi", str(f), opzione)
        assert "NOTA-DA-ANNUNCIARE" not in out and "DOMANDA DELLA SETTIMANA" not in out, f"CH08 con {opzione} parla a nessuno: {out[-500:]}"
    out = lab.chiusura("CH08", 0, "chiudi", str(f))
    assert "DA METTERE NELLA CHIUSURA" in out and "NOTA-DA-ANNUNCIARE" in out and "DOMANDA DELLA SETTIMANA" in out, \
        f"CH08 il fine completo non annuncia le note o non fa la domanda: {out[-700:]}"
    out = lab.chiusura("CH08", 0, "chiudi", str(f))
    assert "NOTA-DA-ANNUNCIARE" not in out and "DOMANDA DELLA SETTIMANA" not in out, f"CH08 la chiusura dopo si ripete: {out[-500:]}"


def test_ch09(lab: Lab) -> None:
    eventi = lab.cl / "data" / "todo" / "eventi.jsonl"
    modello = json.loads(eventi.read_text(encoding="utf-8").splitlines()[0])
    with open(eventi, "a", encoding="utf-8") as fh:
        for n in range(2, 302):
            dati = {**modello["dati"], "titolo": f"Rileggere il capitolo {n} con le note dell'editor e segnare le parti da rifare"}
            fh.write(json.dumps({**modello, "ev": f"{n:032x}", "todo": f"{n + 9000:032x}", "id": n, "dati": dati}) + "\n")
    file = [lab.scrivi(lab.libro / "capitoli" / f"capitolo-{n:03}-con-un-nome-lungo.md", "testo\n") for n in range(200)]
    lab.trascrizione(file)
    copia = lab.home / "copia"
    lab.git(lab.libro, "worktree", "add", "-q", "-b", "prova", str(copia))
    for n in range(200):
        lab.scrivi(copia / "capitoli" / f"capitolo-{n:03}-con-un-nome-lungo.md", "testo\n")
    out = lab.chiusura("CH09", 0, "prepara", cwd=copia)
    assert len(out) < 30000, f"CH09 l'uscita è di {len(out)} caratteri: Claude Code la mette in un file"
    fuori = in_ordine(out, ["INVENTARIO: 200 voci", "… e altri 160", "TODO APERTI", "arturo todo --progetto libro", "HANDOFF: ", "PER CHIUDERE: ",
                            "# /fine completo", "## Chiusura"])
    assert not fuori, f"CH09 con tanti file e todo manca {fuori}"
    assert "# /fine in un worktree" in out or f"Leggi anche {(lab.cl / 'shared' / 'fine-worktree.md').as_posix()}" in out, \
        "CH09 un caso che non ci sta sparisce senza dirlo"
    r = lab.lancia([sys.executable, "-B", "-c", "import sys; sys.path.insert(0, sys.argv[1]); import chiusura; "
                    "print('\\n'.join(chiusura.istruzioni('PRINCIPALE', ['fine-worktree.md'], 100)))", str(lab.cl / "bin")])
    assert "PRINCIPALE" in r.stdout and "Leggi anche " in r.stdout and "# /fine in un worktree" not in r.stdout, \
        f"CH09 un caso oltre il tetto si stampa lo stesso: {r.stdout[-300:]} {r.stderr[-300:]}"


def test_ch10(lab: Lab) -> None:
    def peso(*nomi: str) -> int:
        return sum(len((lab.cl / n).read_bytes()) for n in nomi)
    assert (lab.cl / "bin" / "chiusura.py").is_file(), "CH10 manca arturo chiusura"
    completo, leggero = peso("commands/fine.md", "shared/fine-completo.md"), peso("commands/fine.md", "shared/fine-rotazione.md")
    assert completo < 9000, f"CH10 /fine pesa {completo} byte: un caso raro va in un file di shared/ che bin/chiusura.py stampa"
    assert leggero < 10000, f"CH10 la rotazione pesa {leggero} byte"


def test_ch11(lab: Lab) -> None:
    lab.trascrizione([], {"type": "custom-title", "customTitle": "prova-chiusura", "sessionId": SID})
    r = lab.lancia([sys.executable, "-B", str(lab.cl / "bin" / "prova.py"), "--segna", SID])
    assert r.returncode == 0, f"CH11 preparazione: {r.stderr}"
    out = lab.chiusura("CH11", 0, "prepara")
    assert "sessione di prova" in out and "niente fasi" in out and "HANDOFF:" not in out and not lab.hdir.exists(), \
        f"CH11 una sessione di prova fa tutte le fasi: {out[:600]}"


def test_ch12(lab: Lab) -> None:
    dove = lab.cl / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(lab.libro.resolve())) / "memory"
    lab.scrivi(dove / "MEMORY.md", "- INDICE\n")
    lab.scrivi(dove / "titolo.md", "---\nname: titolo\ndescription: Il libro si chiama MAREA\nmetadata:\n  type: project\n---\n\nTESTO-DELLA-NOTA\n")
    manca, anche = "metti solo ciò che qui manca", "metti anche i loro fatti"

    def note() -> str:
        out = lab.chiusura("CH12", 0, "prepara")
        assert "INDICE" not in out and "TESTO-DELLA-NOTA" not in out, "CH12 l'indice e il testo sono già in contesto"
        return out.partition("NOTE DI CLAUDE CODE, già salvate")[2].partition("HANDOFF: ")[0]
    qui = HANDOFF.replace(SID, "11111111-2222-3333-4444-555555555555")
    lab.scrivi(lab.cl / "projects" / "-libro" / "11111111-2222-3333-4444-555555555555.jsonl", "{}\n")
    oggi = lab.hdir / f"HANDOFF_{dt.date.today()}_00-01.md"
    lab.scrivi(oggi, qui)
    out = note()
    assert "- titolo: Il libro si chiama MAREA" in out and manca in out and anche not in out, f"CH12 le note non escono: {out!r}"
    assert "creala con --cosa" in out, f"CH12 senza scheda /inizio dalla home non sa dov'è il progetto: {out!r}"
    assert lab.arturo("memoria", "scheda", "libro", "--cosa", "Un romanzo", "--cartella", str(lab.libro)).returncode == 0, "CH12 preparazione"
    assert "creala" not in note(), "CH12 con la scheda già fatta chiede di crearla"
    lab.scrivi(oggi, HANDOFF.replace(SID, "99999999-2222-3333-4444-555555555555"))
    out = note()
    assert anche in out and manca not in out, f"CH12 sull'altro computer i fatti si perdono: {out!r}"
    impostazioni = lab.libro / ".claude" / "settings.local.json"
    lab.scrivi(impostazioni, '{"autoMemoryEnabled": false}')
    assert not note(), "CH12 a memoria automatica spenta la scheda resta senza i fatti"
    mia = lab.home / "note-mie"
    lab.scrivi(mia / "fresca.md", "---\nname: fresca\ndescription: NOTA-DI-OGGI\n---\nx\n")
    os.utime(lab.scrivi(mia / "vecchia.md", "---\nname: vecchia\ndescription: NOTA-VECCHIA\n---\nx\n"), (1, 1))
    lab.scrivi(impostazioni, json.dumps({"autoMemoryDirectory": "~/note-mie"}))
    lab.scrivi(mia / "index.md", "---\nname: index\ndescription: INDICE-A-MANO\n---\nx\n")
    lab.scrivi(mia / "errori" / "sotto.md", "---\nname: sotto\ndescription: NOTA-IN-SOTTOCARTELLA\n---\nx\n")
    lab.scrivi(mia / "progetti" / "progetto-libro.md", "---\nname: progetto-libro\ndescription: SCHEDA-DEL-LIBRO\n---\nx\n")
    out = note()
    assert "NOTA-DI-OGGI" in out and "NOTA-VECCHIA" not in out and "MAREA" not in out, f"CH12 cartella scelta: {out!r}"
    assert "NOTA-IN-SOTTOCARTELLA" in out and "INDICE-A-MANO" not in out and "SCHEDA-DEL-LIBRO" not in out, f"CH12 sottocartelle: {out!r}"
    assert anche in out and manca not in out, f"CH12 una cartella fuori da ~/.claude non viaggia: {out!r}"
    for cartella, viaggia in (("note-mie", False), ("data/memory", True), ("personale/note", True)):
        lab.scrivi(lab.cl / cartella / "fresca.md", "---\nname: fresca\ndescription: NOTA-DI-OGGI\n---\nx\n")
        lab.scrivi(impostazioni, json.dumps({"autoMemoryDirectory": f"~/.claude/{cartella}"}))
        out = note()
        assert "NOTA-DI-OGGI" in out and (manca in out) is viaggia and (anche in out) is not viaggia, \
            f"CH12 ~/.claude/{cartella}, che la coda di /fine {'salva' if viaggia else 'non salva'}: {out!r}"


def test_ch13(lab: Lab) -> None:
    lab.config()
    fuori = [lab.scrivi(lab.libro / "capitolo.md", "il mio capitolo\n"), lab.scrivi(lab.cl / "data" / "handoffs" / "INDEX.md", "indice\n"),
             lab.scrivi(lab.hdir / "foto.bin", "x")]
    fuori[2].write_bytes(bytes(range(256)))
    prima = [f.read_bytes() for f in fuori]
    for f, dati in zip(fuori, prima):
        lab.chiusura("CH13", 5, "chiudi", str(f))
        assert f.read_bytes() == dati, f"CH13 {f.name} non è un handoff e cambia lo stesso"
    f = lab.handoff()
    f.write_bytes(HANDOFF.encode("utf-8") + b"\xff\xfe\n")
    dati = f.read_bytes()
    lab.chiusura("CH13", 2, "chiudi", str(f))
    assert f.read_bytes() == dati, "CH13 un handoff che non si decodifica si riscrive rovinato"


CASI = {"CH01": test_ch01, "CH02": test_ch02, "CH03": test_ch03, "CH04": test_ch04, "CH05": test_ch05, "CH06": test_ch06,
        "CH07": test_ch07, "CH08": test_ch08, "CH09": test_ch09, "CH10": test_ch10, "CH11": test_ch11, "CH12": test_ch12,
        "CH13": test_ch13}
VELENI = (
    ("CH01", "bin/chiusura.py", "*(val.result() if val else [])", "*[]"),
    ("CH02", "bin/chiusura.py", 'casi += ["fine-worktree.md"] if worktree else []', 'casi += ["fine-worktree.md"]'),
    ("CH03", "bin/chiusura.py", "if cx.slug(qui_va) != cx.slug(slug):", "if False:"),
    ("CH04", "bin/chiusura.py", ' and t["stato"] in ts.APERTI]', "]"),
    ("CH05", "bin/chiusura.py", ">= ORA_COMPLETO", ">= 99"),
    ("CH06", "bin/chiusura.py", 'if "--avvisati" not in opzioni:', "if False:"),
    ("CH07", "bin/chiusura.py", '        if codice != 0:\n            stampa([detto, "", "ISTRUZIONI: correggi', '        if False:\n            stampa([detto, "", "ISTRUZIONI: correggi'),
    ("CH08", "bin/chiusura.py", "if completo and codice in", "if codice in"),
    ("CH09", "bin/chiusura.py", "corte = accorcia(righe)", "corte = righe"),
    ("CH10", "shared/fine-completo.md", "## Chiusura", "caso raro\n" * 600 + "## Chiusura"),
    ("CH11", "bin/chiusura.py", 'python("prova.py", "--elimina")\n    if codice == 0:', 'python("prova.py", "--elimina")\n    if codice == 99:'),
    ("CH12", "bin/chiusura.py", "if not viaggia and altro_computer(precedenti):", "if False:"),
    ("CH13", "bin/chiusura.py", 'if f.suffix != ".md" or f.name == "INDEX.md" or not dentro(f, radice):', "if False:"),
)


def prova(codice: str, repo: Path) -> str:
    """"" se il caso è verde, altrimenti il motivo."""
    lab = Lab(repo)
    try:
        CASI[codice](lab)
        return ""
    except AssertionError as e:
        return str(e) or f"{codice} rosso"
    finally:
        shutil.rmtree(lab.tmp, ignore_errors=True)


def tutti(lavori: list) -> list:
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(lambda x: prova(*x), lavori))


def avvelena(repo: Path) -> int:
    assert [v[0] for v in VELENI] == list(CASI), "ogni caso ha il suo veleno"
    with tempfile.TemporaryDirectory(prefix="arturo-veleno-chiusura-") as tmp:
        lavori = []
        for codice, file, vecchio, nuovo in VELENI:
            copia = Path(tmp) / codice
            for parte in PARTI:
                shutil.copytree(repo / parte, copia / parte, ignore=shutil.ignore_patterns("__pycache__", "*.local"))
            testo = (copia / file).read_text(encoding="utf-8")
            assert testo.count(vecchio) == 1, f"veleno {codice}: il punto da rompere non c'è più in {file}"
            (copia / file).write_text(testo.replace(vecchio, nuovo), encoding="utf-8")
            lavori.append((codice, copia))
        esiti = tutti(lavori)
    inerti = [c for (c, _), e in zip(lavori, esiti) if not e.startswith(c)]
    for (c, _), e in zip(lavori, esiti):
        print(f"VELENO {c} ROSSO: {e[:120]!r}")
    assert not inerti, f"veleni che non attaccano: {inerti}"
    print(f"VELENI_ROSSI={','.join(c for c, _ in lavori)} veleni={len(lavori)}")
    return 0


def main() -> int:
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--baseline-ref")
    parser.add_argument("--avvelena", action="store_true")
    args = parser.parse_args()
    repo = args.repo.resolve()
    if args.avvelena:
        return avvelena(repo)
    if args.baseline_ref:
        with tempfile.TemporaryDirectory(prefix="arturo-base-chiusura-") as tmp:
            dati = subprocess.run(["git", "-C", str(repo), "archive", args.baseline_ref, *PARTI], capture_output=True, check=True).stdout
            with tarfile.open(fileobj=io.BytesIO(dati)) as archivio:
                archivio.extractall(tmp, **({"filter": "data"} if hasattr(tarfile, "data_filter") else {}))
            esiti = tutti([(c, Path(tmp)) for c in CASI])
        rossi = [c for c, e in zip(CASI, esiti) if e.startswith(c)]
        assert rossi == list(CASI), f"baseline non discriminante: rossi {rossi}, attesi {list(CASI)}: {esiti}"
        print(f"BASELINE_DISCRIMINANTE={','.join(rossi)}")
        return 0
    rossi = [e for e in tutti([(c, repo) for c in CASI]) if e]
    for e in rossi:
        print("ROSSO", e)
    print(f"/fine in due chiamate: {len(CASI) - len(rossi)}/{len(CASI)} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
