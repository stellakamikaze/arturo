#!/usr/bin/env python3
"""La rotazione automatica della sessione (3/11/2026): il fine leggero e la marca di /inizio.

A ogni milestone il modello lancia /fine --rotazione (la coda con --leggero), poi un mod apre /clear e
"/inizio <slug> -- --rotazione <compito>".

RT01 fine-coda --leggero: la retention non gira anche col dry-run pronto, l'esito dice "retention: al
     fine completo" e il segno del fine completo non nasce.
RT02 fine-coda completo: senza handoff (solo sync) niente segno; con l'handoff scrive la data di oggi in
     <cartella dell'handoff>/.ultimo-fine-completo, il segno entra nel commit con l'handoff e l'indice
     non lo elenca.
RT03 arturo contesto libro -- --rotazione scrivere i test: "compito: scrivere i test" e "rotazione: sì".
RT04 arturo contesto libro -- scrivere i test: il compito, e nessuna riga rotazione.
RT05 arturo contesto --stdin con la marca, nella forma di commands/inizio.md: compito e rotazione.
RT06 --rotazione prima di " -- " resta un'opzione sconosciuta: exit 3, nessuna riga rotazione.
RT07 il fine leggero parte a compito chiuso solo a contesto oltre il 50% o dalle 18 (23/11/2026; dal 4/11 partiva
     sempre): l'avviso di hooks/session-start.sh lega /fine --rotazione al CONTEXT WARNING e il tool ruota al
     passo dopo di Claude; il Modo rotazione di /fine (shared/fine-rotazione.md dal 4/12/2026) lega la soglia
     all'avviso, dice che sotto si continua nello stesso contesto, che un'azione senza traccia non lo fa partire
     e che senza rotazione il fine resta fatto; context-monitor avvisa al 20% rimasto (dal 9/12/2026). Revisione del 4/12/2026,
     rilievi n. 20 e 51 e doppione 5: la cifra della soglia non compare nei testi fissi (avvio, tool ruota,
     Modo rotazione, commento della barra, description di /fine), e la description non dice "a ogni passo".
RT08 context-monitor.js tace nei subagenti (review del 7/11/2026, finding 48): con la metrica della
     sessione al 30% una chiamata con agent_id non riceve l'avviso di rotazione e non tocca il file del
     debounce; la sessione principale subito dopo lo riceve.
RT09 una domanda alla persona rimasta aperta dopo ruota (segnalazione n. 65, 10/11/2026): con
     "-- --rotazione <compito> --in-attesa <domanda>" arturo contesto stampa il compito senza la domanda e la
     riga "in attesa: <domanda>", e il Modo rotazione di shared/inizio-casi.md dice di non partire con quella riga.

RT10 `arturo rotazione 40` (bin/rotazione.py, 23/11/2026) scrive la soglia della persona: context-monitor.js avvisa
     al 45% usato, che col default non avvisa, e `arturo rotazione` dice il 40%.
RT11 `arturo rotazione togli` torna all'80%: al 45% usato context-monitor.js tace.
RT12 una soglia fuori scala (90, 20, "tanto") esce 3 e non scrive niente; CLAUDE_CTX_WARN vince sul file.
RT13 chi usava già Arturo (data/setup-fatto) riceve dalla riga di session-start.sh l'avviso della rotazione nuova,
     con la soglia vera, i comandi, il bordo del riquadro dritto e solo caratteri di CP850 (la console di Windows); dopo `arturo rotazione visto` non esce più, e session-start.sh chiama la riga.
RT14 chi installa adesso (senza setup-fatto né novità viste) riceve solo la riga CONTEXT, senza l'avviso, anche
     dopo il primo avvio che scrive novita-viste (#6879, 1/12/2026); chi aveva già le novità viste lo riceve.
RT15 `arturo rotazione` va a capo entro 78 colonne e tiene il comando su una riga sua; a_capo() di disegno.py non
     spezza un percorso lungo né il testo fra virgolette (23/11/2026, le uscite di stato da 220 caratteri).
RT16 il registro del mod rotazione (~/.claude/cache/rotazione-ultimo.txt) trova la casa anche senza HOME: su Windows
     Claude Code parte spesso con il solo USERPROFILE, e registra() taceva (#6492, B6, 23/11/2026). Il mod è
     TypeScript e i banchi non lo eseguono: il caso legge che registra() passa da casa() di parti.ts, e che casa()
     ripiega su USERPROFILE.
RT17 all'avviso del contesto si ruota se resta un passo di Claude, anche con la persona che scrive (#6765, 27/11/2026:
     sei sessioni hanno chiuso con "scrivi /fine" invece di chiamare ruota). Con la sola domanda alla persona la
     sessione resta e ruota dopo la risposta (#7538, 14/12/2026: 25 sessioni nate solo per rifare una domanda). Lo
     dicono la descrizione del tool, il Modo rotazione di /fine, /inizio, la riga CONTEXT e l'avviso di
     context-monitor, dove il "proponi /fine" vale solo se il tool manca.
RT18 context-monitor: dopo il primo avviso tace per 14 strumenti e avvisa al quindicesimo (#7257, 6/12/2026). Con 5
     strumenti fra due avvisi una macchina ne ha ricevuti 3.690 in 14 giorni.
RT19 partenza rapida di /inizio (#6405, 7/12/2026): un comando di avvio rifiutato o interrotto ferma l'avvio, e il
     messaggio scritto dopo il rifiuto è il compito. Sta qui accanto a RT09, l'altro caso in cui /inizio non parte.
RT20 l'avviso parte prima dell'autocompact (9/12/2026): con CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=70 e la finestra da
     300mila Claude Code 2.1.340 compatta a ~196mila (65%), e la rotazione al 70% non scattava più. Il monitor
     avvisa al 60% usato con l'override, e tace senza.
RT22 l'avviso lascia 45mila token prima della compattazione anche senza override (15/12/2026): con 300mila avvisa al
     75% e tace al 70%, con 200mila avvisa al 62% e tace al 55%, con un milione tace al 75%, e una finestra piccola
     (60mila) tace al 25%. Dopo una compattazione l'avviso torna al primo strumento oltre la soglia.
RT23 il contesto di una sessione aperta dalla rotazione (#7608, 16/12/2026) porta interi i todo del compito e
     dell'ultimo handoff, e dei tanti altri solo il titolo dei primi, il conto e il comando. Anche i filoni vecchi
     diventano un conto. Un /inizio della persona li vede tutti.
RT21 il blocco di /inizio per un progetto nuovo (#7542, 14/12/2026) non riscrive un .gitignore che c'è già, lo crea in
     una cartella nuova, e se la cartella non si può creare non scrive niente dove si trova la shell.

bin/contesto.py non ha un'uscita --json: la chiave "rotazione" non ha dove stare, e RT06 sorveglia la
marca scritta nel posto sbagliato.

Sulla base bf394ad (il dev prima della rotazione) sono rossi RT01, RT02, RT03, RT05, RT07, RT08 e RT09; RT04 e RT06
sono invarianti. RT10-RT15 sono rossi anche lì: bin/rotazione.py non c'è. Con --avvelena una copia del repository rotta in un punto alla volta deve far fallire i casi
che lo sorvegliano.
"""
from __future__ import annotations

import argparse
import io
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from inizio_testo import testo_inizio  # noqa: E402

CASI = ["RT01", "RT02", "RT03", "RT04", "RT05", "RT06", "RT07", "RT08", "RT09", "RT10", "RT11", "RT12", "RT13", "RT14", "RT15", "RT16", "RT17", "RT18", "RT19", "RT20", "RT21", "RT22", "RT23"]
DISCRIMINANTI = ["RT01", "RT02", "RT03", "RT05", "RT07", "RT08", "RT09", "RT10", "RT11", "RT12", "RT13", "RT14", "RT15", "RT16", "RT17", "RT18", "RT19", "RT20", "RT21", "RT22", "RT23"]
PERCORSI = ["bin", "hooks/radici.py", "hooks/melchior_match.py", "hooks/controlla-config.py", ".gitignore", "hooks/session-start.sh",
            "commands/fine.md", "commands/inizio.md", "shared/inizio-casi.md", "hooks/context-monitor.js", "hooks/context-monitor.py",
            # dal 21/11/2026 (#6249) la coda carica la guardia dei segreti, e senza si ferma
            "hooks/commit-secret-gate.py", "hooks/heredoc.py", "hooks/forma_comando.py",
            "skills/arturo/hooks/parti.ts", "skills/arturo/hooks/rotazione/register.ts",
            # dal 4/12/2026 (rilievo n. 56) il Modo rotazione di /fine sta in un file suo
            "shared/fine-rotazione.md", "hooks/statusline.js"]
# Una cifra di soglia nei testi fissi della rotazione (rilievo n. 51 e doppione 5 della revisione del 4/12/2026): la
# soglia la dice solo l'avviso, che la legge da bin/rotazione.py.
CIFRA = re.compile(r"\d+\s?%")


def sezione_rotazione(cl: Path) -> str:
    """Il Modo rotazione di /fine: il rimando in commands/fine.md e il corpo in shared/fine-rotazione.md."""
    fine = cl / "commands" / "fine.md"
    testo = fine.read_text(encoding="utf-8") if fine.exists() else ""
    inizio = testo.find("## Modo rotazione")
    sezione = testo[inizio:testo.find("\n## ", inizio + 1)] if inizio >= 0 else ""
    corpo = cl / "shared" / "fine-rotazione.md"
    if corpo.exists():
        sezione += "\n" + corpo.read_text(encoding="utf-8")
    return " ".join(sezione.split())
SEGNO = ".ultimo-fine-completo"
GIT_ENV = {"GIT_AUTHOR_NAME": "Prova", "GIT_AUTHOR_EMAIL": "p@example.com", "GIT_COMMITTER_NAME": "Prova",
           "GIT_COMMITTER_EMAIL": "p@example.com", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull}
VERDE = "# Session Handoff\n## Progetto\n- Nome: libro / Branch: main\n\n## Task Pendenti\nNessun task pendente.\n"
# (casi che devono diventare rossi, file, testo giusto, testo rotto)
VELENI = [
    (["RT01"], "bin/fine-coda.py",
     '        if a.leggero:\n            esiti.append("retention: al fine completo")',
     '        if False:\n            esiti.append("retention: al fine completo")'),
    (["RT02"], "bin/fine-coda.py", 'SEGNO_COMPLETO = ".ultimo-fine-completo"', 'SEGNO_COMPLETO = ".fine-completo"'),
    (["RT03", "RT05"], "bin/contesto.py", "        parole = parole[1:]\n", "        parole = parole[0:]\n"),
    (["RT04"], "bin/contesto.py", "    if rotazione:\n        righe.append(", "    if True:\n        righe.append("),
    (["RT06"], "bin/contesto.py", 'if p != "--tutti"]', 'if p not in ("--tutti", "--rotazione")]'),
    (["RT07"], "hooks/session-start.sh", "solo dopo l'avviso CONTEXT WARNING, che dice la soglia,",
     "a ogni compito chiuso"),
    (["RT07"], "skills/arturo/hooks/rotazione/register.ts", "dopo l'avviso CONTEXT WARNING, che dice la soglia, o dalle 18",
     "a contesto oltre la soglia (50% di default, avviso CONTEXT WARNING) o dalle 18"),
    (["RT07"], "shared/fine-rotazione.md", "anche sotto la soglia, come fine completo", "anche sotto il 50%, come fine completo"),
    (["RT07"], "hooks/statusline.js", "la regola della rotazione (3/10/2026;", "la regola della rotazione al ~50% (3/10/2026;"),
    (["RT07"], "commands/fine.md", "fine leggero a passo chiuso dopo l'avviso", "fine leggero a ogni passo chiuso dopo l'avviso"),
    (["RT07"], "hooks/context-monitor.py", 'avviso_soglia = _numero(os.environ.get("CLAUDE_CTX_WARN")) or soglia_persona() or 20',
     'avviso_soglia = _numero(os.environ.get("CLAUDE_CTX_WARN")) or soglia_persona() or 35'),
    (["RT08"], "hooks/context-monitor.py", '    if data.get("agent_id"):', '    if False:'),
    (["RT09"], "bin/contesto.py", "separa_attesa(compito) if rotazione else", "separa_attesa(compito) if False else"),
    (["RT09"], "shared/inizio-casi.md", "Con la riga `in attesa: <domanda>` non parti", "Con la riga `in attesa: <domanda>` parti"),
    (["RT10"], "hooks/context-monitor.py", " or soglia_persona() or 20", " or 20"),
    (["RT11"], "bin/rotazione.py", "            file_soglia().unlink()\n", "            pass\n"),
    (["RT12"], "bin/rotazione.py", "    return n if MINIMO <= n <= MASSIMO else None", "    return n"),
    (["RT13"], "bin/rotazione.py", "    if argv == [\"visto\"]:\n        scrivi(", "    if argv == [\"visto\"]:\n        print("),
    (["RT13"], "bin/disegno.py", '        fuori.append(MARGINE + "│" + r.ljust(larghezza) + "│")',
     '        fuori.append(MARGINE + "│" + r + "│")'),
    (["RT13"], "bin/disegno.py", 'fuori = [MARGINE + "┌"', 'fuori = [MARGINE + "╭"'),
    (["RT15"], "bin/disegno.py", '.replace(" ", "\\0"), testo)', '.replace(" ", " "), testo)'),
    (["RT15"], "bin/rotazione.py", "        print(a_capo(stato()))", "        print(stato())"),
    (["RT16"], "skills/arturo/hooks/rotazione/register.ts", "    const home = await casa($)\n",
     "    const home = await $.env.get('HOME')\n"),
    (["RT16"], "skills/arturo/hooks/parti.ts", "?? (await $.env.get('USERPROFILE').catch(() => undefined))", ""),
    (["RT17"], "skills/arturo/hooks/rotazione/register.ts", "Se resta solo una domanda alla persona",
     "Anche se resta solo una domanda alla persona ruota: alla persona"),
    (["RT17"], "shared/fine-rotazione.md", "**Con la sola domanda alla persona la sessione resta.**",
     "**Una domanda alla persona viaggia con la rotazione.**"),
    (["RT21"], "shared/inizio-casi.md", "[ -e .gitignore ] || printf", "printf"),
    (["RT21"], "shared/inizio-casi.md", "git init -q -b main &&", "git init -q -b main"),
    (["RT17"], "shared/fine-rotazione.md", "Un messaggio della persona nel turno non ferma la rotazione.",
     "La persona ha scritto durante il turno: niente rotazione."),
    (["RT17"], "hooks/context-monitor.py", '"/inizio alla persona. Solo se il tool manca: ")', '"/inizio alla persona. Altrimenti: ")'),
    (["RT17"], "skills/arturo/hooks/rotazione/register.ts", 'poi "fatto quando" e la prova che', "con la prova che"),
    (["RT17"], "shared/fine-rotazione.md", "<una azione>, fatto quando <la prova che si può rifare>", "<una azione>"),
    (["RT17"], "shared/inizio-casi.md", "prima di dirlo chiuso rifai la prova adesso", "leggi se è già chiuso"),
    (["RT18"], "hooks/context-monitor.py", "DEBOUNCE_CALLS = 15 ", "DEBOUNCE_CALLS = 5 "),
    (["RT23"], "bin/contesto.py", "            aperti = todo_in_breve(aperti, servono, s)\n", ""),
    (["RT23"], "bin/contesto.py", "        if not m or m.group(1) in servono or re.search(", "        if not m or re.search("),
    (["RT23"], "bin/contesto.py", "righe += sezione_filoni(s, ir, rotazione)", "righe += sezione_filoni(s, ir)"),
    (["RT20"], "hooks/context-monitor.py", "max(avviso_soglia, 100 - tetto)", "max(avviso_soglia, avviso_soglia)"),
    (["RT22"], "hooks/context-monitor.py", "MARGINE_TOKEN = 45000 ", "MARGINE_TOKEN = 15000 "),
    (["RT22"], "hooks/context-monitor.py", "        riarma(avvisato_f)\n", ""),
    (["RT20"], "hooks/statusline.js", "            finestra: scalaContesto(", "            finestra_: scalaContesto("),
    (["RT19"], "commands/inizio.md", "Un comando di avvio rifiutato o interrotto ferma l'avvio.",
     "Un comando di avvio rifiutato o interrotto si rilancia."),
    (["RT19"], "commands/inizio.md", "Il messaggio che la persona scrive dopo il rifiuto è il compito",
     "Il messaggio che la persona scrive dopo il rifiuto aspetta la ripartenza"),
    (["RT14"], "hooks/session-start.sh", 'date +%F > "$ORSA_RADICE/arturo/rotazione-avviso-visto"', "true"),
    (["RT14"], "bin/rotazione.py", "if not file_visto().exists() and persona_di_prima():", "if not file_visto().exists():"),
]


class Lab:
    """Una HOME di prova con ~/.claude in git, un remote privato finto e la cartella del progetto libro."""

    def __init__(self, repo: Path, ref: str | None, tmp: Path):
        self.tmp = tmp
        self.home = tmp / "home"
        self.cl = self.home / ".claude"
        self.cl.mkdir(parents=True)
        if ref:
            # hooks/radici.py nasce con gli strati F1 (#4531): una base più vecchia non ce l'ha.
            presenti = [p for p in PERCORSI if subprocess.run(["git", "-C", str(repo), "cat-file", "-e", f"{ref}:{p}"],
                                                             capture_output=True).returncode == 0]
            dati = subprocess.run(["git", "-C", str(repo), "archive", ref, *presenti], capture_output=True,
                                  check=True).stdout
            with tarfile.open(fileobj=io.BytesIO(dati)) as archivio:
                archivio.extractall(self.cl, **({"filter": "data"} if hasattr(tarfile, "data_filter") else {}))
        else:
            for rel in PERCORSI:
                if (repo / rel).is_dir():
                    shutil.copytree(str(repo / rel), str(self.cl / rel),
                                    ignore=shutil.ignore_patterns("__pycache__", "*.local"))
                else:
                    (self.cl / rel).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(str(repo / rel), str(self.cl / rel))
        (self.home / "Documents" / "ClaudeCode" / "libro").mkdir(parents=True)
        finti = tmp / "finti"
        finti.mkdir()
        (finti / "gh").write_text("#!/bin/sh\necho PRIVATE\n", encoding="utf-8")
        (finti / "gh").chmod(0o755)
        (finti / "gh.cmd").write_text("@echo PRIVATE\r\n", encoding="utf-8")
        temp = tmp / "temp"
        temp.mkdir()
        self.ambiente = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home),
                             FINE_CODA_CLAUDE=str(self.cl), PATH=str(finti) + os.pathsep + os.environ.get("PATH", ""),
                             ARTURO_TODO=str(tmp / "eventi.jsonl"), CLAUDE_CODE_SESSION_ID="prova-rt",
                             TMPDIR=str(temp), TEMP=str(temp), TMP=str(temp), ARTURO_TELEMETRIA="0",
                             ARTURO_OGGI="2026-11-03", PYTHONDONTWRITEBYTECODE="1", **GIT_ENV)
        self.ambiente.pop("PROJECTS_BASE", None)
        # Le soglie della macchina (settings.json di chi lancia il banco) non entrano: i casi provano i default.
        for nome in ("CLAUDE_CTX_WARN", "CLAUDE_CTX_CRIT"):
            self.ambiente.pop(nome, None)
        self.remoto = tmp / "privato.git"
        self.git(tmp, "init", "-q", "--bare", "-b", "main", str(self.remoto))
        self.git(self.cl, "init", "-q", "-b", "main")
        self.git(self.cl, "add", "-A")
        self.git(self.cl, "commit", "-q", "-m", "installazione")
        self.git(self.cl, "remote", "add", "origin", str(self.remoto))
        self.git(self.cl, "push", "-q", "origin", "main")

    def git(self, cartella: Path, *a: str) -> str:
        p = subprocess.run(["git", "-C", str(cartella), *a], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env=getattr(self, "ambiente", dict(os.environ, **GIT_ENV)))
        if p.returncode:
            raise RuntimeError(f"git {' '.join(a)}: {p.stderr.strip()}")
        return p.stdout

    def lancia(self, *a: str, entrata: str | None = None) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-B", *a], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", env=self.ambiente, timeout=300, input=entrata, cwd=str(self.home))

    def handoff(self, nome: str = "HANDOFF_2026-11-03_10-00.md") -> Path:
        f = self.cl / "data" / "handoffs" / "libro" / nome
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(VERDE, encoding="utf-8")
        return f

    def coda(self, *a: str) -> subprocess.CompletedProcess:
        return self.lancia(str(self.cl / "bin" / "fine-coda.py"), "--slug", "libro", "--trailer", "Prova: banco", *a)

    def contesto(self, *a: str, entrata: str | None = None) -> subprocess.CompletedProcess:
        return self.lancia(str(self.cl / "bin" / "arturo"), "contesto", *a, entrata=entrata)

    def nel_remoto(self) -> list:
        return self.git(self.remoto, "ls-tree", "-r", "--name-only", "main").split()


def rt01(lab: Lab):
    for g in range(1, 7):
        lab.handoff(f"HANDOFF_2026-10-0{g}_10-00.md")
    lab.git(lab.cl, "add", "-f", "data/handoffs")
    lab.git(lab.cl, "commit", "-q", "-m", "handoff")
    cartella = lab.cl / "data" / "handoffs" / "libro"
    # il dry-run della FASE 6 c'è: senza --leggero il primo handoff uscirebbe
    lab.lancia(str(lab.cl / "bin" / "handoff-retention.py"), "libro", "--radice", str(cartella.parent))
    r = lab.coda("--handoff", str(cartella / "HANDOFF_2026-10-06_10-00.md"), "--leggero")
    resta = (cartella / "HANDOFF_2026-10-01_10-00.md").exists()
    segno = (cartella / SEGNO).exists()
    if r.returncode != 0 or not resta or segno or "retention: al fine completo" not in r.stdout \
            or "retention ok" in r.stdout:
        return (f"rc={r.returncode} l'handoff fuori dal keep resta={resta} segno={segno} "
                f"{(r.stdout + r.stderr).strip()[-200:]!r}")


def rt02(lab: Lab):
    oggi = {date.today().isoformat()}
    solo_sync = lab.coda()
    segni = sorted(p.relative_to(lab.cl).as_posix() for p in lab.cl.rglob(SEGNO))
    if solo_sync.returncode != 0 or segni:
        return f"solo sync: rc={solo_sync.returncode} segni {segni} {solo_sync.stdout.strip()[-160:]!r}"
    r = lab.coda("--handoff", str(lab.handoff()))
    oggi.add(date.today().isoformat())
    f = lab.cl / "data" / "handoffs" / "libro" / SEGNO
    testo = f.read_text(encoding="utf-8") if f.exists() else None
    nel_commit = set(lab.git(lab.cl, "show", "--name-only", "--format=", "HEAD").split())
    attesi = {"data/handoffs/libro/HANDOFF_2026-11-03_10-00.md", f"data/handoffs/libro/{SEGNO}"}
    indice = lab.cl / "data" / "handoffs" / "INDEX.md"
    nell_indice = indice.exists() and SEGNO in indice.read_text(encoding="utf-8")
    if r.returncode != 0 or testo not in {f"{g}\n" for g in oggi} or not attesi <= nel_commit \
            or f"data/handoffs/libro/{SEGNO}" not in lab.nel_remoto() or nell_indice:
        return (f"rc={r.returncode} segno={testo!r} mancano nel commit {sorted(attesi - nel_commit)} "
                f"nell'indice={nell_indice} {(r.stdout + r.stderr).strip()[-200:]!r}")


def rt03(lab: Lab):
    lab.handoff()
    r = lab.contesto("libro", "--", "--rotazione", "scrivere", "i", "test")
    righe = r.stdout.splitlines()
    if r.returncode != 0 or "compito: scrivere i test" not in righe or not any(
            x.startswith("rotazione: sì") for x in righe):
        return f"rc={r.returncode} {r.stdout[:300]!r} {r.stderr[-160:]!r}"


def rt04(lab: Lab):
    lab.handoff()
    r = lab.contesto("libro", "--", "scrivere", "i", "test")
    righe = r.stdout.splitlines()
    if r.returncode != 0 or "compito: scrivere i test" not in righe or any(x.startswith("rotazione:") for x in righe):
        return f"rc={r.returncode} {r.stdout[:300]!r} {r.stderr[-160:]!r}"


def rt05(lab: Lab):
    lab.handoff()
    # commands/inizio.md passa $ARGUMENTS su stdin, fra due righe ARGOMENTI
    r = lab.contesto("--stdin", entrata="libro -- --rotazione scrivere i test\n")
    righe = r.stdout.splitlines()
    if r.returncode != 0 or "PROGETTO libro" not in righe or "compito: scrivere i test" not in righe \
            or not any(x.startswith("rotazione: sì") for x in righe):
        return f"rc={r.returncode} {r.stdout[:300]!r} {r.stderr[-160:]!r}"


def rt06(lab: Lab):
    lab.handoff()
    r = lab.contesto("--stdin", entrata="libro --rotazione scrivere i test\n")
    if r.returncode != 3 or "opzione sconosciuta: --rotazione" not in r.stderr or "rotazione: sì" in r.stdout:
        return f"rc={r.returncode} {r.stdout[:200]!r} {r.stderr[-160:]!r}"


def monitor_contesto(lab: Lab):
    """Il monitor del contesto e la riga della soglia: context-monitor.py dal 23/11/2026 (#6492, B5), prima il .js."""
    py = lab.cl / "hooks" / "context-monitor.py"
    if py.exists():
        return py, 'avviso_soglia = _numero(os.environ.get("CLAUDE_CTX_WARN")) or soglia_persona() or 20'
    return lab.cl / "hooks" / "context-monitor.js", "Number(process.env.CLAUDE_CTX_WARN) || sogliaPersona() || 20;"


def comando_monitor(lab: Lab):
    """Il comando che lancia il monitor, o None se manca l'interprete."""
    monitor, _ = monitor_contesto(lab)
    if monitor.suffix == ".py":
        return [sys.executable, "-B", str(monitor)]
    node = shutil.which("node")
    return [node, str(monitor)] if node else None


def rt07(lab: Lab):
    avvio = lab.cl / "hooks" / "session-start.sh"
    fine = lab.cl / "commands" / "fine.md"
    if not avvio.exists() or not fine.exists():
        return "hooks/session-start.sh o commands/fine.md assente"
    riga = next((x for x in avvio.read_text(encoding="utf-8").splitlines() if "CONTEXT:" in x), "")
    mancano = [f for f in ("solo dopo l'avviso CONTEXT WARNING", "nello stesso contesto",
                           "con la sola domanda alla persona la sessione resta") if f not in riga]
    monitor, soglia = monitor_contesto(lab)
    if not monitor.exists() or soglia not in monitor.read_text(encoding="utf-8"):
        mancano.append(f"{monitor.name} con l'avviso al 20% rimasto")
    sezione = sezione_rotazione(lab.cl)
    mancano += [f for f in ("solo a contesto oltre la soglia della rotazione", "lo dice l'avviso CONTEXT WARNING",
                            "nello stesso contesto", "Un'azione senza traccia",
                            "Il fine leggero resta fatto") if f not in sezione]
    # La soglia sta in un posto solo: nessuna cifra nei testi fissi (rilievo n. 51, doppione 5).
    mod = lab.cl / "skills" / "arturo" / "hooks" / "rotazione" / "register.ts"
    descrizione = " ".join(mod.read_text(encoding="utf-8").split()) if mod.exists() else ""
    descrizione = descrizione[descrizione.find("description:"):descrizione.find("inputSchema")]
    barra = lab.cl / "hooks" / "statusline.js"
    commento = next((x for x in (barra.read_text(encoding="utf-8").splitlines() if barra.exists() else [])
                     if "regola della rotazione" in x), "")
    fine_desc = next((x for x in fine.read_text(encoding="utf-8").splitlines()[:6] if "--rotazione" in x), "")
    for nome, pezzo in (("session-start.sh", riga), ("register.ts", descrizione), ("Modo rotazione", sezione),
                        ("statusline.js", commento), ("description di /fine", fine_desc)):
        if CIFRA.search(pezzo):
            mancano.append(f"{nome} ripete la cifra della soglia: {CIFRA.search(pezzo).group(0)!r}")
    if "a ogni passo chiuso" in fine_desc:
        mancano.append("la description di /fine dice ancora 'a ogni passo chiuso' (rilievo n. 20)")
    if mancano:
        return f"mancano {mancano} · CONTEXT {riga[:160]!r}"


def rt08(lab: Lab):
    import json as _json
    import time as _time
    comando = comando_monitor(lab)
    if comando is None:
        return "node assente: il banco prova context-monitor.js"
    temp = Path(lab.ambiente["TMPDIR"])
    (temp / "claude-ctx-s-rt08.json").write_text(_json.dumps(
        {"timestamp": int(_time.time()), "remaining_percentage": 15, "used_pct": 85}), encoding="utf-8")

    def chiama(dati: dict) -> str:
        return subprocess.run(comando, input=_json.dumps(dati), capture_output=True, text=True,
                              encoding="utf-8", errors="replace", env=lab.ambiente, timeout=30).stdout

    sub = chiama({"session_id": "s-rt08", "agent_id": "a123", "tool_name": "Bash"})
    debounce = (temp / "claude-ctx-s-rt08-warned.json").exists()
    madre = chiama({"session_id": "s-rt08", "tool_name": "Bash"})
    if "CONTEXT" in sub or debounce or "CONTEXT WARNING" not in madre:
        return f"subagente {sub[:120]!r} debounce scritto={debounce} madre {madre[:80]!r}"


def rt09(lab: Lab):
    lab.handoff()
    r = lab.contesto("libro", "--", "--rotazione", "scrivere", "i", "test", "--in-attesa", "Rifaccio", "la", "copertina?")
    righe = r.stdout.splitlines()
    if r.returncode != 0 or "compito: scrivere i test" not in righe or "in attesa: Rifaccio la copertina?" not in righe:
        return f"rc={r.returncode} {r.stdout[:300]!r} {r.stderr[-160:]!r}"
    testo = testo_inizio(lab.cl)
    if "Con la riga `in attesa: <domanda>` non parti" not in " ".join(testo.split()):
        return "commands/inizio.md non dice di fermarsi sulla riga in attesa"


def ambiente_soglia(lab: Lab, **extra) -> dict:
    env = {k: v for k, v in lab.ambiente.items() if k not in ("CLAUDE_CTX_WARN", "CLAUDE_CTX_CRIT", "CLAUDE_CONFIG_DIR",
                                                                "CLAUDE_AUTOCOMPACT_PCT_OVERRIDE")}
    env.update(extra)
    return env


def rotazione(lab: Lab, *a: str, **extra) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", str(lab.cl / "bin" / "arturo"), "rotazione", *a], capture_output=True,
                          text=True, encoding="utf-8", errors="replace", env=ambiente_soglia(lab, **extra), timeout=60,
                          cwd=str(lab.home))


def avvisa_al(lab: Lab, usato: int, finestra: "int | None" = None, sessione: str = "", **extra) -> bool:
    """Se il monitor del contesto avvisa con le metriche di una sessione al `usato`% di contesto."""
    import json as _json
    import time as _time
    temp = Path(lab.ambiente["TMPDIR"])
    sessione = sessione or f"s-soglia-{usato}-{_time.monotonic_ns()}"
    (temp / f"claude-ctx-{sessione}.json").write_text(_json.dumps(
        {"timestamp": int(_time.time()), "remaining_percentage": 100 - usato, "used_pct": usato,
         **({"finestra": finestra} if finestra else {})}), encoding="utf-8")
    r = subprocess.run(comando_monitor(lab), input=_json.dumps({"session_id": sessione}), capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=ambiente_soglia(lab, **extra), timeout=30)
    return "CONTEXT WARNING" in r.stdout


def rt10(lab: Lab):
    if comando_monitor(lab) is None:
        return "node assente: il banco prova context-monitor.js"
    if avvisa_al(lab, 45):
        return "col default il monitor avvisa già al 45%"
    r = rotazione(lab, "40")
    if r.returncode != 0:
        return f"arturo rotazione 40 rc={r.returncode} {(r.stdout + r.stderr).strip()[:160]!r}"
    if not avvisa_al(lab, 45):
        return "con la soglia al 40% il monitor tace al 45% usato"
    if "40%" not in rotazione(lab).stdout:
        return "arturo rotazione non dice la soglia scelta"


def rt11(lab: Lab):
    if comando_monitor(lab) is None:
        return "node assente: il banco prova context-monitor.js"
    rotazione(lab, "40")
    r = rotazione(lab, "togli")
    if r.returncode != 0 or "80%" not in r.stdout:
        return f"togli non torna all'80%: rc={r.returncode} {(r.stdout + r.stderr).strip()[:160]!r}"
    if avvisa_al(lab, 45):
        return "dopo togli il monitor avvisa ancora al 45%"


def rt12(lab: Lab):
    if comando_monitor(lab) is None:
        return "node assente: il banco prova context-monitor.js"
    for sbagliata in ("90", "20", "tanto"):
        r = rotazione(lab, sbagliata)
        if r.returncode != 3:
            return f"la soglia {sbagliata!r} non esce 3: rc={r.returncode} {(r.stdout + r.stderr).strip()[:120]!r}"
    if (lab.cl / "personale" / "rotazione.txt").exists():
        return "una soglia fuori scala ha scritto il file"
    rotazione(lab, "40")
    if "CLAUDE_CTX_WARN" not in rotazione(lab, CLAUDE_CTX_WARN="50").stdout:
        return "lo stato non dice che vince la variabile"
    if avvisa_al(lab, 45, CLAUDE_CTX_WARN="50"):
        return "il file vince su CLAUDE_CTX_WARN"


def rt13(lab: Lab):
    (lab.cl / "data").mkdir(parents=True, exist_ok=True)
    (lab.cl / "data" / "setup-fatto").write_text("", encoding="utf-8")
    rotazione(lab, "60")
    uscita = rotazione(lab, "riga").stdout
    if "contesto oltre il 60%" not in uscita:
        return f"la riga CONTEXT non dice la soglia scelta: {uscita[:200]!r}"
    if "AVVISO DA DARE ALLA PERSONA" not in uscita or "NOVITÀ DI ARTURO" not in uscita:
        return "l'avviso non esce per chi aveva già Arturo"
    if "rotazione visto" not in uscita or "rotazione N" not in uscita:
        return "l'avviso non dice i comandi"
    disegno = [r for r in uscita.splitlines() if r[2:3] in ("┌", "│", "├", "└", "╭", "╰")]
    bordo = {len(r) for r in disegno}
    if len(bordo) != 1:
        return f"le righe del riquadro hanno larghezze diverse: {sorted(bordo)}"
    try:
        "".join(disegno).encode("cp850")
    except UnicodeEncodeError as e:
        return f"il riquadro ha caratteri fuori da CP850, quadratini nella console di Windows: {e.object[e.start:e.end]!r}"
    if rotazione(lab, "visto").returncode != 0:
        return "arturo rotazione visto non esce 0"
    uscita = rotazione(lab, "riga").stdout
    if "AVVISO DA DARE ALLA PERSONA" in uscita or "contesto oltre il 60%" not in uscita:
        return f"dopo visto l'avviso esce ancora o manca la riga CONTEXT: {uscita[:200]!r}"
    avvio = lab.cl / "hooks" / "session-start.sh"
    if 'bin/rotazione.py" riga' not in (avvio.read_text(encoding="utf-8") if avvio.exists() else ""):
        return "session-start.sh non chiama la riga di bin/rotazione.py"


def avvio(lab: Lab) -> subprocess.CompletedProcess:
    env = dict(lab.ambiente, ARTURO_BANCHI_AVVIO="0", ARTURO_PATH_CANDIDATE="", CLAUDE_PROJECT_DIR=str(lab.home))
    env.pop("CLAUDE_CONFIG_DIR", None)
    env.pop("CLAUDE_ENV_FILE", None)
    # Il bash da shutil.which: su Windows "bash" da solo è quello di WSL in System32 (#6383).
    return subprocess.run([shutil.which("bash") or "bash", str(lab.cl / "hooks" / "session-start.sh")], env=env,
                          input="{}", capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=120, cwd=str(lab.home))


def rt14(lab: Lab):
    uscita = rotazione(lab, "riga").stdout
    if "contesto oltre il 80%" not in uscita:
        return f"manca la riga CONTEXT: {uscita[:200]!r}"
    if "AVVISO DA DARE ALLA PERSONA" in uscita:
        return "chi installa adesso riceve l'avviso"
    # #6879 (1/12/2026): il primo avvio scrive novita-viste, che faceva della persona nuova una persona di prima
    # dal secondo avvio. Ora lo stesso avvio segna l'avviso come visto.
    (lab.cl / "NOVITA.md").write_text("# Novità\n\n## 2026-11-23 · La rotazione cambia\n\nTesto.\n", encoding="utf-8")
    primo = avvio(lab)
    if not (lab.cl / "session-env" / "novita-viste").is_file():
        return f"il primo avvio non ha scritto novita-viste: {primo.stderr[-300:]!r}"
    uscita = rotazione(lab, "riga").stdout
    if "AVVISO DA DARE ALLA PERSONA" in uscita:
        return "dal secondo avvio chi installa adesso riceve l'avviso PRIMA/ADESSO"
    # Chi aveva già Arturo (novita-viste di prima) lo riceve ancora: l'avvio non lo segna per lei.
    (lab.cl / "arturo" / "rotazione-avviso-visto").unlink()
    avvio(lab)
    if "AVVISO DA DARE ALLA PERSONA" not in rotazione(lab, "riga").stdout:
        return "chi aveva già le novità viste non riceve più l'avviso"


def rt15(lab: Lab):
    uscita = rotazione(lab, CLAUDE_CTX_WARN="50").stdout
    lunghe = [r for r in uscita.splitlines() if len(r) > 78]
    if lunghe or not any(r.startswith("Per usare arturo rotazione N,") for r in uscita.splitlines()):
        return f"arturo rotazione non va a capo bene: {uscita!r}"
    percorso = "/una/cartella/" + "molto-lunga/" * 8 + "memoria.md"
    codice = ("import sys; sys.path.insert(0, sys.argv[1]); from disegno import a_capo; "
              "print(a_capo(sys.argv[2]))")
    frase = "parola " * 9 + 'e chiede "La mando?" prima di partire. Cosa ricorda e dove: ' + percorso
    r = subprocess.run([sys.executable, "-B", "-c", codice, str(lab.cl / "bin"), frase], capture_output=True,
                       text=True, encoding="utf-8", timeout=60)
    righe = r.stdout.splitlines()
    if percorso not in righe or not any('"La mando?"' in x for x in righe):
        return f"a_capo spezza un percorso o le virgolette: {righe!r} {r.stderr[-200:]!r}"


def rt16(lab: Lab):
    import re as _re
    mod = lab.cl / "skills" / "arturo" / "hooks" / "rotazione" / "register.ts"
    parti = lab.cl / "skills" / "arturo" / "hooks" / "parti.ts"
    if not mod.exists() or not parti.exists():
        return "skills/arturo/hooks/rotazione/register.ts o parti.ts assente"
    testo = mod.read_text(encoding="utf-8")
    corpo = testo[testo.find("async function registra("):]
    corpo = corpo[:corpo.find("\n}\n")]
    if "await casa($)" not in corpo or "$.env.get('HOME')" in corpo:
        return f"registra() non passa da casa(): {corpo[:200]!r}"
    if not _re.search(r"import \{[^}]*\bcasa\b[^}]*\} from '\.\./parti'", testo):
        return "register.ts non importa casa da ../parti"
    p = parti.read_text(encoding="utf-8")
    if "export async function casa(" not in p or "USERPROFILE" not in p[p.find("function casa("):][:300]:
        return "casa() di parti.ts non è esportata o non ripiega su USERPROFILE"


def rt17(lab: Lab):
    import json as _json
    import time as _time
    mancano = []
    mod = lab.cl / "skills" / "arturo" / "hooks" / "rotazione" / "register.ts"
    testo = " ".join(mod.read_text(encoding="utf-8").split()) if mod.exists() else ""
    descrizione = testo[testo.find("description:"):testo.find("inputSchema")]
    for pezzo in ("Se resta solo una domanda alla persona", "ruota dopo la risposta", "--in-attesa",
                  "anche se la persona ha scritto nel turno"):
        if pezzo not in descrizione:
            mancano.append(f"register.ts: la descrizione non dice {pezzo!r}")
    sezione = sezione_rotazione(lab.cl)
    niente = sezione[sezione.find("**Niente rotazione"):][:400]
    for pezzo in ("Un messaggio della persona nel turno non ferma la rotazione", "--in-attesa",
                  "**Con la sola domanda alla persona la sessione resta.**"):
        if pezzo not in sezione:
            mancano.append(f"shared/fine-rotazione.md: manca {pezzo!r}")
    if "ha scritto durante il turno" in niente or "resta solo una domanda" not in niente:
        mancano.append(f"shared/fine-rotazione.md: i casi senza rotazione non tornano {niente[:160]!r}")
    inizio = " ".join(testo_inizio(lab.cl).split())
    if "la sessione resta aperta e ruota dopo la risposta" not in inizio:
        mancano.append("commands/inizio.md: con la sola domanda la sessione non resta aperta")
    # Dal 23/12/2026 il compito passato alla sessione nuova dice anche quando è finito, con una prova da rifare.
    schema = testo[testo.find("compito: {"):testo.find("traccia: {")]
    if '"fatto quando" e la prova' not in schema:
        mancano.append("register.ts: il parametro compito non chiede \"fatto quando\" e la prova")
    for pezzo in ("Prossimo passo: <una azione>, fatto quando <la prova", '"fatto quando" e la prova'):
        if pezzo not in sezione:
            mancano.append(f"shared/fine-rotazione.md: manca {pezzo!r}")
    if "prima di dirlo chiuso rifai la prova adesso" not in inizio:
        mancano.append("shared/inizio-casi.md: in rotazione la prova del compito non si rifà prima di chiudere")
    comando = comando_monitor(lab)
    if comando is None:
        return "node assente: il banco prova context-monitor"
    temp = Path(lab.ambiente["TMPDIR"])
    avvisi = []
    for sessione, rimasto in (("s-rt17-w", 15), ("s-rt17-c", 8)):
        (temp / f"claude-ctx-{sessione}.json").write_text(_json.dumps(
            {"timestamp": int(_time.time()), "remaining_percentage": rimasto, "used_pct": 100 - rimasto}), encoding="utf-8")
        avvisi.append(subprocess.run(comando, input=_json.dumps({"session_id": sessione}), capture_output=True, text=True,
                                     encoding="utf-8", errors="replace", env=lab.ambiente, timeout=30).stdout)
    for a in avvisi:
        if "anche se la persona ha scritto" not in a or "Solo se il tool manca:" not in a or "Altrimenti" in a \
                or "Se resta solo una domanda a lei, non ruotare" not in a:
            mancano.append(f"context-monitor: {a[:200]!r}")
    if mancano:
        return " · ".join(mancano)


def rt21(lab: Lab):
    testo = testo_inizio(lab.cl)
    blocco = next((b for b in re.findall(r"```bash\n(.*?)```", testo, re.S) if 'NOME="nome-del-progetto"' in b), "")
    if not blocco:
        return "commands/inizio.md non ha il blocco del progetto nuovo"
    base, altrove = lab.tmp / "progetti", lab.tmp / "altrove"
    (base / "vecchio").mkdir(parents=True)
    (base / "vecchio" / ".gitignore").write_text("segreti/\n", encoding="utf-8")
    # Su Windows "bash" da solo è quello di WSL in System32, che non vede PROJECTS_BASE: serve quello del PATH.
    bash, detto = shutil.which("bash") or "bash", ""
    for nome in ("vecchio", "nuovo"):
        r = subprocess.run([bash, "-c", blocco.replace("nome-del-progetto", nome)], cwd=lab.tmp, capture_output=True,
                           env={**lab.ambiente, "PROJECTS_BASE": base.as_posix()}, timeout=30)
        detto = r.stderr.decode("utf-8", "replace")[-200:]
    if (base / "vecchio" / ".gitignore").read_text(encoding="utf-8") != "segreti/\n":
        return "il .gitignore che c'era è stato riscritto"
    nuovo = base / "nuovo" / ".gitignore"
    if not nuovo.exists() or ".env" not in nuovo.read_text(encoding="utf-8"):
        return f"il progetto nuovo non ha il .gitignore: {detto!r}"
    # Una base che è un file: mkdir fallisce, e il blocco non deve scrivere nella cartella della shell.
    altrove.mkdir()
    (lab.tmp / "file").write_text("x", encoding="utf-8")
    subprocess.run([bash, "-c", blocco], cwd=altrove, capture_output=True,
                   env={**lab.ambiente, "PROJECTS_BASE": (lab.tmp / "file").as_posix()}, timeout=30)
    if list(altrove.iterdir()):
        return "col progetto non creato il blocco ha scritto nella cartella della shell"


def rt18(lab: Lab):
    """Fra due avvisi passano 15 strumenti (#7257): con 5 erano 3.690 avvisi in 14 giorni su una macchina."""
    import json as _json
    import time as _time
    comando = comando_monitor(lab)
    if comando is None:
        return "node assente: il banco prova context-monitor"
    temp = Path(lab.ambiente["TMPDIR"])
    metriche = temp / "claude-ctx-s-rt18.json"
    usciti = []
    for _ in range(16):
        metriche.write_text(_json.dumps({"timestamp": int(_time.time()), "remaining_percentage": 18, "used_pct": 82}),
                            encoding="utf-8")
        uscita = subprocess.run(comando, input=_json.dumps({"session_id": "s-rt18"}), capture_output=True, text=True,
                                encoding="utf-8", errors="replace", env=lab.ambiente, timeout=30).stdout
        usciti.append("CONTEXT WARNING" in uscita)
    avvisi = [i for i, s in enumerate(usciti) if s]
    if avvisi != [0, 15]:
        return f"avvisi alle chiamate {avvisi}, attesi [0, 15]"


def rt19(lab: Lab):
    inizio = lab.cl / "commands" / "inizio.md"
    testo = " ".join(inizio.read_text(encoding="utf-8").split()) if inizio.exists() else ""
    for frase in ("Un comando di avvio rifiutato o interrotto ferma l'avvio. Non rilanciarlo",
                  "Il messaggio che la persona scrive dopo il rifiuto è il compito"):
        if frase not in testo:
            return f"commands/inizio.md non dice {frase!r}"


def rt20(lab: Lab):
    if comando_monitor(lab) is None:
        return "node assente: il banco prova context-monitor.js"
    if avvisa_al(lab, 60, finestra=300000):
        return "senza override il monitor avvisa già al 60%: il caso non discrimina"
    if not avvisa_al(lab, 60, finestra=300000, CLAUDE_AUTOCOMPACT_PCT_OVERRIDE="70"):
        return "con l'autocompact al 70% di 300mila (~65%) il monitor tace al 60% usato"
    if not avvisa_al(lab, 60, CLAUDE_AUTOCOMPACT_PCT_OVERRIDE="70"):
        return "senza la finestra nelle metriche il monitor non tiene conto dell'override"
    statusline = lab.cl / "hooks" / "statusline.js"
    if "finestra: scalaContesto(" not in (statusline.read_text(encoding="utf-8") if statusline.exists() else ""):
        return "hooks/statusline.js non scrive la finestra nelle metriche"


def rt23(lab: Lab):
    for n in range(1, 31):
        r = lab.lancia(str(lab.cl / "bin" / "arturo"), "todo", "aggiungi", f"Passo{n} della lavorazione{n * 7} numero{n * 13}",
                       "--progetto", "libro", "--chi", "io", "--perche", f"MOTIVO-{n}-FINE", "--forza")
        if r.returncode != 0:
            return f"todo {n}: {r.stdout[-200:]!r} {r.stderr[-200:]!r}"
    for n in range(1, 15):
        lab.handoff(f"HANDOFF_2026-10-{n:02d}_10-00.md").write_text(
            VERDE.replace("- Nome: libro / Branch: main\n", f"- Nome: libro / Branch: main\n- Filone: filone-{n:02d}\n"), encoding="utf-8")
    lab.handoff().write_text(VERDE.replace("Nessun task pendente.", "Resta #28, da riprendere."), encoding="utf-8")
    giro = lab.contesto("libro", "--", "--rotazione", "#25 scrivere i test").stdout
    tutto = lab.contesto("libro", "--", "#25 scrivere i test").stdout
    interi = [n for n in range(1, 31) if f"MOTIVO-{n}-FINE" in giro]
    if interi != [25, 28] or f"Passo1 " not in giro or "e altri 16: python3 " not in giro or "Passo30 " in giro:
        return f"todo in rotazione: interi {interi}, {[x for x in giro.splitlines() if 'altri' in x]}"
    if "filone-14" not in giro or "filone-01" in giro or "più vecchi: grep" not in giro:
        return f"filoni in rotazione: {[x for x in giro.splitlines() if 'filone-' in x or 'vecchi' in x][:14]}"
    if any(f"MOTIVO-{n}-FINE" not in tutto for n in range(1, 31)) or "filone-01" not in tutto:
        return "un /inizio della persona non vede tutti i todo o tutti i filoni"
    return None


def rt22(lab: Lab):
    if comando_monitor(lab) is None:
        return "node assente: il banco prova context-monitor.js"
    for usato, finestra, atteso in ((75, 300000, True), (70, 300000, False), (62, 200000, True), (55, 200000, False),
                                    (75, 1000000, False), (81, 1000000, True), (25, 60000, False)):
        if avvisa_al(lab, usato, finestra=finestra) != atteso:
            return f"al {usato}% di {finestra} token il monitor {'tace' if atteso else 'avvisa'}"
    if not avvisa_al(lab, 82, sessione="s-riarmo"):
        return "il primo avviso della sessione non esce"
    if avvisa_al(lab, 83, sessione="s-riarmo"):
        return "il secondo avviso esce senza aspettare i 15 strumenti"
    avvisa_al(lab, 20, sessione="s-riarmo")
    if not avvisa_al(lab, 82, sessione="s-riarmo"):
        return "dopo una compattazione l'avviso aspetta ancora i 15 strumenti"


PROVE = {"RT01": rt01, "RT02": rt02, "RT03": rt03, "RT04": rt04, "RT05": rt05, "RT06": rt06, "RT07": rt07, "RT08": rt08,
         "RT09": rt09, "RT10": rt10, "RT11": rt11, "RT12": rt12, "RT13": rt13, "RT14": rt14, "RT15": rt15, "RT16": rt16,
         "RT17": rt17, "RT18": rt18, "RT19": rt19, "RT20": rt20, "RT21": rt21, "RT22": rt22, "RT23": rt23}


def prova(repo: Path, ref: str | None, solo: "list | None" = None) -> list:
    """I casi rossi; con solo, solo quei casi (il veleno rifà i casi che sorveglia, non tutti: 1/12/2026)."""
    assert list(PROVE) == CASI, f"casi {list(PROVE)} diversi dall'elenco {CASI}"
    rossi = []
    for codice, fn in PROVE.items():
        if solo is not None and codice not in solo:
            continue
        with tempfile.TemporaryDirectory(prefix="arturo-rt-") as tmp:
            try:
                lab = Lab(repo, ref, Path(tmp))
                esito = fn(lab) if (lab.cl / "bin" / "fine-coda.py").exists() else "bin/fine-coda.py assente"
            except (RuntimeError, OSError, ValueError, subprocess.SubprocessError) as e:
                esito = f"eccezione {e}"
        if esito:
            rossi.append(f"{codice} {esito}")
    return rossi


def avvelena(repo: Path) -> int:
    esiti = []
    for casi, rel, giusto, rotto in VELENI:
        with tempfile.TemporaryDirectory(prefix="arturo-rt-veleno-") as tmp:
            copia = Path(tmp) / "repo"
            for p in PERCORSI:
                if (repo / p).is_dir():
                    shutil.copytree(str(repo / p), str(copia / p), ignore=shutil.ignore_patterns("__pycache__", "*.local"))
                else:
                    (copia / p).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(str(repo / p), str(copia / p))
            testo = (copia / rel).read_text(encoding="utf-8")
            assert testo.count(giusto) == 1, f"veleno {'+'.join(casi)}: il testo da rompere non c'è più in {rel}"
            (copia / rel).write_text(testo.replace(giusto, rotto), encoding="utf-8")
            rossi = prova(copia, None, solo=casi)
            codici = [r.split()[0] for r in rossi]
            mancano = [c for c in casi if c not in codici]
            if mancano:
                print(f"VELENO {'+'.join(casi)} NON ATTACCA: rossi {codici}")
                print("VELENI KO: una copia rotta passa il banco")
                return 1
            for c in casi:
                print(f"VELENO {c} ROSSO: {next(r for r in rossi if r.startswith(c))[:140]}")
                esiti.append(c)
    print(f"VELENI_ROSSI={','.join(esiti)} veleni={len(VELENI)}")
    print("VELENI OK: ogni copia rotta fa rosso il banco col motivo atteso")
    return 0


def main() -> int:
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--baseline-ref")
    parser.add_argument("--avvelena", action="store_true")
    argomenti = parser.parse_args()
    repo = Path(argomenti.repo).resolve()
    if argomenti.avvelena:
        return avvelena(repo)
    rossi = prova(repo, argomenti.baseline_ref)
    if argomenti.baseline_ref:
        for r in rossi:
            print("ROSSO SULLA BASE", r[:200])
        codici = [r.split()[0] for r in rossi]
        assert codici == DISCRIMINANTI, f"baseline non discriminante: rossi {codici}, attesi {DISCRIMINANTI}"
        print(f"BASELINE_DISCRIMINANTE={','.join(codici)}")
        return 0
    for r in rossi:
        print("ROSSO", r)
    print(f"rotazione della sessione: {len(CASI) - len(rossi)}/{len(CASI)} casi verdi")
    print("BANCO ROSSO" if rossi else "BANCO VERDE")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
