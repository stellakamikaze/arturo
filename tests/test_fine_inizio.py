#!/usr/bin/env python3
"""F01-F12: il ciclo di sessione di /fine e /inizio sopra l'archivio dei todo (15/10/2026).

F01 bin/handoff-gate.sh: la sezione "## Task Pendenti" c'è sempre, ogni riga ha l'ID di un todo
aperto dell'archivio, Chi è una categoria dei todo o la sua forma per la persona ("Claude",
"Decidi tu", "Tu: <cosa serve>", dal 20/10/2026), niente segnaposti del modello mai compilati.
F02 il gate legge le categorie di Chi da bin/todo_store.py: non ne tiene una copia.
F03 bin/handoff-retention.py tiene gli ultimi 5 per filone, in ordine di nome e non di data del
file, stampa vicoli ciechi e task senza ID dei file in uscita; solo con --applica li sposta nel
cestino dello store, dove restano 30 giorni (segnalazione n. 26).
F04 bin/index-rigenera.py: una riga per filone, prossimo passo dalla Ripartenza, archivio oltre
30 giorni, nessun link morto, scrittura atomica, nessun elenco di cartelle personali.
F05 bin/inventario-sessione.py: dalla trascrizione i file della sessione con un destino proposto
(repo, archivia, resta, scarto), le bozze create online, ~/.claude escluso.
F06 arturo contesto: git, ripartenza, todo per chi agisce, chiusi, scadenze in una chiamata;
NON TROVATO con i nomi simili; --tutti e il compito dopo " -- " restano fuori dal nome.
F07 bin/sync-progetti.sh: pull di ogni progetto con stash, conflitti e credenziali riportati.
F08 /fine usa inventario, gate, retention e indice; il modello della tabella passa il gate;
niente find|tail|rm; nessun blocco legge una variabile di un altro blocco; nessun file shared/fine-*.md
nomina uno strumento della config dell'autore.
F09 /fine rilanciato nella stessa sessione riscrive lo stesso handoff.
F10 /inizio prende il contesto con arturo contesto e con --tutti lancia sync-progetti.
F11 l'inventario su Windows (16/10/2026): un file in commit in una sottocartella o in un worktree
va nel repo e non risulta ignorato; lo scratchpad nella cartella temporanea del sistema (su
Windows %TEMP%, che sta dentro la HOME) è volatile e riconosciuto come scratchpad; il JSON esce
in UTF-8 anche se la pipe è in cp1252.
F12 il Config Sync di /fine non pubblica una skill nuova della persona su un remote pubblico: la
nomina e Claude chiede. Verso un remote privato la salva (16/10/2026).
F13 in un worktree (segnalazione n. 11, 22/10/2026): i blocchi che girano dentro il worktree, cioè
/fine fino al commit e /inizio FASE 4, non usano "$HOME" né $(...), che la guardia di Claude Code
rifiuta; /fine esce dal worktree prima del merge sul tree principale.
F14 gli altri comandi che possono girare in un worktree scrivono ~/.claude, non "$HOME/.claude" (#3802).
F15 un progetto che la persona toglie dal sync degli handoff con una riga sua nel .gitignore resta
fuori (segnalazione n. 12, 23/10/2026).
F16 in un worktree (segnalazione n. 13, 26/10/2026): /fine riporta nel tree principale i file ignorati
prima di `git worktree remove`, che li cancella senza avviso; /inizio dice che cicli e variabili
vanno in uno script.
F17 con Arturo come origin un archivio già tracciato esce dal tracciamento (segnalazione n. 14,
26/10/2026): dopo retention e sync git non ha più modifiche non salvate.
F18 /inizio e /aggiorna escludono gli archivi della persona (handoff, todo, memoria) come
bin/aggiorna-applica.sh: un handoff tracciato e modificato non ferma il pull (#4021, 27/10/2026).
F19 un ramo di worktree non riportato (segnalazione n. 20, 27/10/2026): arturo contesto lo elenca coi
commit e il worktree finché non è unito; /inizio lo mette in cima, /fine controlla il merge. Un ramo
riportato con un cherry-pick non compare, e /fine lo controlla con lo stesso git cherry (#4175).
F20 il blocco di /inizio per un progetto nuovo espande la tilde di PROJECTS_BASE (segnalazione n. 19).
F21 arturo contesto trova "mio_progetto" anche scritto come slug (segnalazione n. 21).
F22 /fine a sessione vuota (proposta n. 29, #4190): senza file, modifiche, todo e commit la prima chiamata dice
SESSIONE VUOTA e il comando della sola coda; con un file scritto no. Ogni file shared/ che /fine fa leggere esiste.
F23 i todo di Claude fermi (proposta n. 52, #4769): arturo contesto elenca i todo "io", da fare o in
corso, senza un passo da più di 3 giorni. Una nota non è un passo; restano fuori i fermi, chi aspetta un
altro todo aperto, gli altri progetti e chi agisce "tu". /inizio li dice anche con un compito e in rotazione.
F24 la terza sessione aperta (proposta n. 54, #4771): /inizio conta le sessioni di ListAgents e avvisa da
2 in su, tranne in rotazione; arturo contesto stampa la riga quota: solo con dati validi e non azzerati.
F25 la sessione senza progetto che continua (proposta n. 23, #4071): /fine non la chiude con l'uscita
breve, scrive un handoff breve con lo slug del lavoro e non della cartella corrente, e crea la cartella
solo dopo un sì. arturo contesto ritrova quello slug dal solo handoff, con cartella: nessuna.
F26 un rebase già a metà in un progetto (review del 7/11/2026, finding 24): sync-progetti non lo annulla,
non fa stash e lascia il file risolto a mano com'è; lo dice con ERRORE e rc 1.
F27 un compito col trattino dopo il nome (review del 7/11/2026, finding 33): "libro - capitolo tre" e
"libro togli il flag --force" caricano il progetto col compito; un'opzione in testa o subito dopo il nome
("--boh libro", "libro --boh") resta sconosciuta, exit 3.
F28 la scheda del progetto (M3 del piano della memoria, 14/11/2026, #5672): /fine la scrive con arturo
memoria scheda, arturo contesto la rilegge dalla home anche per un progetto fuori dalla base, senza
voci ripetute e con le righe scritte a mano; a memoria spenta niente scheda; un segreto non entra.
F29 note salvate e annunciate (M5, 15/11/2026, #5672): la FASE 8 salva con arturo memoria nota senza
chiedere, la chiusura annuncia con ricordate --annuncia e "togli N" archivia; una nota salvata in un giro
di rotazione si annuncia nella chiusura dopo; il gate accetta l'idea "→ memoria" con la nota salvata e
la rifiuta dopo "togli"; l'igiene settimanale sta nel fine completo.
F30 il riporto differito (#4007, 19/11/2026): da una sessione fissata al worktree la guardia rifiuta
ogni git sul tree principale. shared/fine-worktree.md segna il ramo con arturo riporto segna, in
data/riporti.json e mai con git config, che la guardia rifiuta (segnalazione n. 97, 25/11/2026), e non usa
mai git -C; arturo contesto mostra il ramo "chiuso da /fine", anche col segno vecchio in git config; un commit
dopo il segno lo rende vecchio; /inizio lo riporta da solo dal tree principale; il segno sparisce con
git branch -d.
F31 il lavoro che torna ha la sua prova e i suoi attrezzi (20/11/2026): /creaskill fa la quinta domanda
("come capisci che è venuto bene?") e la skill nasce con "Finito quando" e "Attrezzi"; il metodo dice di
chiudere con quella lista e di salvare script e modelli nella skill; la FASE 8 di /fine manda la correzione
di un lavoro nella skill della persona, non in memoria, e non tocca le skill di Arturo.
F32 la correzione porta la skill e la skill corretta non esce (21/11/2026, #6277): la FASE 8 legge
"[skill: <nome>]" dall'elenco delle correzioni; verso un remote non privato la coda lascia fuori dal commit
anche una skill della persona già tracciata e modificata, e la nomina in SKILL TUE NON SALVATE; una skill
di Arturo modificata passa; verso un remote privato passano tutte e due.
F33 gli attrezzi hanno un destino (21/11/2026, #6277): se la sessione ha usato una skill della persona
(data/correzioni/<sessione>.skill), l'inventario propone il destino "skill" per il codice temporaneo o
fuori da un repository; un file dentro ~/.claude/skills/<nome>/ non è più escluso; la FASE 2 di /fine
ha la riga del destino nuovo.
F34 le skill che la persona ha già (21/11/2026, #6277): /creaskill col nome di una skill sua legge lo stato
da bin/skill_sezioni.py, fa solo la domanda 5 e aggiunge le sezioni dopo il sì; una skill di Arturo resta
ARTURO, anche col clone; in /system-audit il controllo dà solo WARN.
F35 un controllo rosso fa rifare solo il pezzo bocciato (22/11/2026, #6319): il metodo dice di rifare
solo quel pezzo e di scrivere prima il confine; il gate dell'handoff di /fine fa correggere solo le righe
che nomina; la bozza di /setup cambia solo la parte corretta.
F36 sync-progetti porta le correzioni della copia di Federico (revisione del 22/11/2026, passo 2): un progetto
già allineato non passa da stash e pop, un HEAD staccato è un errore e resta com'era.
F37 la chiusura di /fine è fatta di frasi complete: cosa è salvato, cosa resta e a chi tocca, come si riprende, con
un esempio senza termini interni; un passo fallito si dice sempre (13/12/2026, #7521). Prima era un blocco tecnico
di cinque righe. Rotazione, /inizio e stile Conciso non chiedono più righe da registro coi punti in mezzo.
F38 un todo o un handoff che rimanda a un elenco ne porta le voci, una per riga: nelle note del todo o in
Decisioni (segnalazione n. 92, #6168, 27/11/2026). Il todo lasciato a metà riceve cosa è fatto e cosa resta.
F39 l'avvio senza /inizio (segnalazione n. 70, #5599, 27/11/2026): hooks/session-start.sh lancia arturo contesto
--avvio, che nomina l'handoff degli ultimi 7 giorni del progetto della cartella, anche da un suo worktree, e i todo
di Claude fermi da più di 3 giorni. Tace con un handoff vecchio e senza fermi, nella home e nella base dei progetti.
F40 i commit dopo l'ultimo handoff contano dall'ora dell'handoff (INI-1, revisione del 10/11/2026): con la sola
data git prendeva l'ora di adesso e la sera perdeva i commit del giorno; un commit di prima dell'handoff resta fuori.
F41 l'uscita breve vale anche dentro un progetto (FIN-4, revisione del 10/11/2026): la quarta condizione chiedeva
`cartella: nessuna` e dentro un progetto non valeva mai, ora basta che la sessione non abbia fatto commit.
F42 il controllo dei marcatori di /fine non scatta su un titolo Markdown sottolineato con ======= (FIN-5): un
conflitto vero ha <<<<<<< e >>>>>>> insieme e ferma ancora il commit.
F43 revisione del 4/12/2026, rilievi n. 19 e 20: in rotazione /inizio non carica prompt-master, come dice la skill;
la description di /fine lega --rotazione all'avviso del contesto e non dice più "a ogni passo chiuso", e così
README e il commento del mod.
F44 revisione del 4/12/2026, rilievo n. 56: il Modo rotazione sta in shared/fine-rotazione.md, che /fine fa leggere
solo con --rotazione, e commands/fine.md resta sotto il tetto di 30 KB dell'audit. Dal 22/12/2026 (#7750) il testo giusto,
completo o leggero, lo stampa arturo chiusura prepara.
F45 revisione del 4/12/2026, rilievo n. 27 e doppione 4: /fine fa suo un salvataggio automatico solo se è di questa
sessione, o della sessione chiusa prima di questa nello stesso progetto. Uno scritto a sessione aperta, di un
altro progetto o senza la trascrizione di questa sessione si legge e basta. La regola sta solo in
bin/fine-assorbi.py, che la prima chiamata di /fine lancia. Dal 12/12/2026 (#7504) con --verso lo
spostamento lo fa lo script: riesce a una sessione sola e non sovrascrive un handoff che esiste.
F46 revisione del 4/12/2026, rilievo n. 35: con CLAUDE_CONFIG_DIR bin/inventario-sessione.py cerca la trascrizione
nella cartella di Claude Code, non in ~/.claude/projects.
F47 revisione del 4/12/2026, mossa 5: il testo di /fine resta sotto i 9.000 byte (erano 20.000 prima di #7750). Le parti lette in un
caso solo stanno in shared/ e bin/chiusura.py le stampa solo in quel caso: la sessione senza progetto
(fine-senza-progetto.md), la Scoperta da proporre (fine-scoperta.md), le uscite della coda (fine-coda-casi.md).
I casi rari dei todo stanno in fine-handoff.md, che la FASE 3 nomina. Nessuna di queste parti resta
copiata in commands/fine.md.
F48 segnalazioni n. 122 e 132 (#7162, #7230, 7/12/2026): due /fine nello stesso minuto non scelgono lo stesso
handoff, perché bin/handoff-nome.py salta al minuto libero; un /fine rilanciato riprende il suo. /fine fa leggere
con Read l'handoff che esiste già prima di riscriverlo. Dal 12/12/2026 (#7504) il nome si prenota: vale anche
nei minuti in cui il file non è ancora scritto.
F49 segnalazione n. 136 (#7378, 9/12/2026): con CLAUDE_CONFIG_DIR la prima chiamata di /fine mette l'handoff
in <config>/data/handoffs/<slug>, dove fine-coda.py trova l'handoff della sessione e handoff-retention.py lavora;
in ~/.claude non nasce niente.
F50 revisione del 12/12/2026 (#7503): la rotazione riscrive l'handoff di oggi solo se è di questa sessione, o dello
stesso filone e scritto prima che questa si aprisse. Nel dubbio ne nasce uno nuovo: lo decide bin/fine-assorbi.py
--rotazione. Prima bastava la data, e il secondo filone del giorno cancellava decisioni e vicoli ciechi del primo.
F51 revisione del 12/12/2026 (#7503): la retention tiene sempre l'ultimo handoff non automatico di ogni filone.
F52 revisione del 13/12/2026 (#7523, S01 e S02): /inizio senza nome, lo slug di /fine e arturo todo danno lo stesso
    progetto da una sottocartella senza git; due cartelle omonime non si scambiano la ripartenza; un progetto nuovo
    si apre col suo titolo.
F53 un todo già fatto non si ripresenta (segnalazione n. 126, #7533, 15/12/2026): /inizio chiude solo con una prova
    certa; con una prova parziale il todo resta con "Forse già fatto", e senza la fonte non si chiude niente.
F54 un progetto col punto nel nome (segnalazione n. 152, #7519): "abc-12.34" e "abc-12-34" sono lo stesso
progetto per handoff, todo, riga di stato e scheda; /fine e il salvataggio automatico scrivono nella cartella
che c'è già, e la rinomina porta via anche quella.
F55 cp e mv di una cartella (segnalazione n. 151, #7502): verso un nome nuovo l'inventario elenca quel nome, verso
una cartella che c'era già cerca la copia dentro, anche se un comando dopo l'ha tolta.
F56 un giro della rotazione carica solo commands/fine.md e shared/fine-rotazione.md, sotto i 10 KB (#7608 e #7750: erano
32), e quel testo con bin/chiusura.py basta da solo: inventario, commit, todo, tabella, gate, memoria, coda e ruota. Il modello
dell'handoff che porta passa il gate.
F57 segnalazione n. 159 (#7661, 19/12/2026): dopo la rotazione lo schermo è pulito e la persona crede perse le
richieste di prima. /inizio in rotazione dice in una frase quali sono fatte e quali restano, senza percorsi.
F59 una modifica al CLAUDE.md costa un sì solo (#7934, 29/12/2026): /setup, /inizio, /fine e /diagnosi fanno un Edit
solo, e fuori dalla bozza di /setup il sì è la finestra di conferma. In /fine la trappola va nel CLAUDE.md del progetto
solo se a chiudere è la persona.

Dal 3/11/2026 (#4190) /fine tiene in shared/ i blocchi di un caso solo: il modello dell'handoff
(shared/fine-handoff.md) e il passo del worktree (shared/fine-worktree.md). Dal 22/12/2026 (#7750) i passi senza
giudizio li fa bin/chiusura.py: i controlli su quei passi guardano o lanciano lo script (tests/fine_testo.py).

Sulla base cbd8305 ogni controllo deve fallire con un AssertionError che comincia con il suo codice.
Lì F15 e F17 falliscono perché manca la FASE 9 di /fine: la loro controprova vera è sulla base prima
del loro commit. Su 5e82705^ F17 è rosso perché dopo il sync restano un INDEX.md cambiato e un
handoff cancellato e non salvati (provato il 27/10/2026, #3987).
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
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import igiene  # noqa: E402  i nomi della config dell'autore, solo come impronte (#3505)

from leggi_testi import testo_aggiorna, testo_readme  # noqa: E402
from fine_testo import (blocco_prepara, blocco_sync, piatto_fine, sezione_fine, sorgente_chiusura,  # noqa: E402
                        testo_caso, testo_fine)
from inizio_testo import sezione_inizio, testo_inizio  # noqa: E402

# Su Windows "bash" per nome è quello di WSL: si prende il bash del PATH (Git Bash).
BASH = shutil.which("bash") or "bash"

GIT_ENV = {
    "GIT_AUTHOR_NAME": "prova", "GIT_AUTHOR_EMAIL": "prova@example.invalid",
    "GIT_COMMITTER_NAME": "prova", "GIT_COMMITTER_EMAIL": "prova@example.invalid",
    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0",
}
OGGI = "2026-10-15"
DA_FUORI = {"HOME", "ARGUMENTS", "PROJECTS_BASE", "PWD", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CONFIG_DIR"}


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def serve(repo: Path, relativo: str, codice: str) -> Path:
    p = repo / relativo
    assert p.is_file(), f"{codice} manca {relativo}"
    return p


def con_condiviso(repo: Path, testo: str, nome: str, codice: str) -> str:
    """Il testo di /fine più shared/<nome>, se il testo lo fa leggere (#4190). Il file citato deve esistere."""
    if f"shared/{nome}" not in testo:
        return testo
    return testo + "\n" + read(serve(repo, f"shared/{nome}", codice))


def prepara_fine(lab: "Lab", cartella: Path, *argomenti: str, codice: str, **env) -> str:
    """L'uscita di `arturo chiusura prepara` in una sessione s-mia che ha solo parlato: la trascrizione non ha file."""
    trascrizione = lab.home / ".claude" / "projects" / "-prova" / "s-mia.jsonl"
    if not trascrizione.exists():
        trascrizione.parent.mkdir(parents=True, exist_ok=True)
        trascrizione.write_text(json.dumps({"type": "user", "timestamp": "2026-10-15T09:00:00.000Z", "cwd": str(cartella),
                                            "message": {"content": "riprendi"}}) + "\n", encoding="utf-8")
    r = lab.run([sys.executable, "-B", str(lab.repo / "bin" / "arturo"), "chiusura", "prepara", *argomenti], cwd=cartella,
                CLAUDE_CODE_SESSION_ID="s-mia", **env)
    assert r.returncode == 0 and "ISTRUZIONI PER QUESTA CHIUSURA" in r.stdout, \
        f"{codice} arturo chiusura prepara: exit {r.returncode} {r.stdout[-300:]!r} {r.stderr[-300:]!r}"
    return r.stdout


class Lab:
    """Una HOME finta con il suo archivio dei todo e la cartella dei progetti."""

    def __init__(self, repo: Path, tmp: Path):
        self.repo, self.tmp = repo, tmp
        self.home = tmp / "home"
        self.progetti = self.home / "Documents" / "ClaudeCode"
        self.handoffs = self.home / ".claude" / "data" / "handoffs"
        self.progetti.mkdir(parents=True)
        self.handoffs.mkdir(parents=True)
        self.todo_file = tmp / "eventi.jsonl"

    def env(self, **altro) -> dict:
        e = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home), ARTURO_TODO=str(self.todo_file), ARTURO_OGGI=OGGI,
                 ARTURO_TELEMETRIA="0", PYTHONDONTWRITEBYTECODE="1", **GIT_ENV)
        e.pop("PROJECTS_BASE", None)
        e.pop("CLAUDE_CODE_SESSION_ID", None)
        e.pop("CLAUDE_CONFIG_DIR", None)  # i file di data/ (riporti.json) restano nella HOME finta
        e.pop("ARTURO_RADICE", None)
        e.update(altro)
        return e

    def run(self, argv: list, cwd: Path | None = None, **env) -> subprocess.CompletedProcess:
        return subprocess.run(argv, cwd=str(cwd or self.home), env=self.env(**env), capture_output=True,
                              text=True, encoding="utf-8", timeout=120)

    def arturo(self, *argomenti: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
        return self.run([sys.executable, "-B", str(self.repo / "bin" / "arturo"), *argomenti], cwd=cwd)

    def todo(self, *argomenti: str) -> None:
        r = self.arturo("todo", *argomenti)
        assert r.returncode == 0, f"preparazione: arturo todo {argomenti}: {r.stderr}"

    def git(self, cartella: Path, *argomenti: str) -> str:
        r = self.run(["git", "-C", str(cartella), *argomenti])
        assert r.returncode == 0, f"preparazione: git {argomenti}: {r.stderr}"
        return r.stdout


def con_lab(repo: Path, prova) -> None:
    with tempfile.TemporaryDirectory(prefix="arturo-fine-") as tmp:
        prova(Lab(repo, Path(tmp)))


# --- F01 e F02: il gate ---------------------------------------------------------------------------

TESTA = ("| ID | Progetto | Priorità | Task | Status | Descrizione | Chi |\n"
         "|----|----------|----------|------|--------|-------------|-----|\n")


def riga(id_: str, chi: str, task: str = "Rileggere il capitolo", desc: str = "Servono le note dell'editor") -> str:
    return f"| {id_} | libro | alta | {task} | da fare | {desc} | {chi} |\n"


def handoff(sezione: str, extra: str = "") -> str:
    return f"# Session Handoff\n\n## Progetto\n- Nome: libro\n\n{sezione}\n## In sospeso\n- niente\n{extra}"


def gate(lab: Lab, testo: str | None) -> tuple:
    f = lab.tmp / "handoff.md"
    if testo is not None:
        f.write_text(testo, encoding="utf-8")
    elif f.exists():
        f.unlink()
    r = lab.run([BASH, str(lab.repo / "bin" / "handoff-gate.sh"), str(f)])
    rosse = [x for x in r.stdout.splitlines() if x.startswith("GATE HANDOFF: rosso:")]
    return r.returncode, r.stdout + r.stderr, len(rosse)


def prepara_todo(lab: Lab) -> None:
    lab.todo("aggiungi", "Rileggere il capitolo", "--progetto", "libro", "--chi", "io")     # 1
    lab.todo("aggiungi", "Mandare la bozza", "--progetto", "libro", "--chi", "tu")          # 2
    lab.todo("aggiungi", "Scegliere la copertina", "--progetto", "libro", "--chi", "decidi")  # 3
    lab.todo("aggiungi", "Vecchia cosa", "--progetto", "libro")                             # 4
    lab.todo("fatto", "4")


CASI_GATE = [
    # (nome, testo o None per il file assente, exit, marcatore, righe rosse)
    ("sezione assente", handoff(""), 1, "manca la sezione \"## Task Pendenti\"", 1),
    ("sezione con la sola intestazione", handoff("## Task Pendenti\n\n" + TESTA), 1, "non ha righe", 1),
    ("titolo minuscolo", handoff("## Task pendenti\n\n" + TESTA + riga("#1", "io")), 1,
     "il titolo deve essere esatto", 1),
    ("titolo quasi uguale accanto a quello esatto",
     handoff("## Task Pendenti\n\n" + TESTA + riga("#1", "io") + "\n## Task Pendenti (3)\nNessun task pendente.\n"),
     1, "\"## Task Pendenti (3)\"", 1),
    ("frase senza sezione", handoff("Nessun task pendente: il lavoro è chiuso.\n"), 1, "manca la sezione", 1),
    ("ID vuoto", handoff("## Task Pendenti\n\n" + TESTA + riga("", "io")), 1, "ID \"\" non è un #numero", 1),
    ("ID senza cancelletto", handoff("## Task Pendenti\n\n" + TESTA + riga("1", "io")), 1, "ID \"1\" non è", 1),
    ("ID di un todo che non esiste", handoff("## Task Pendenti\n\n" + TESTA + riga("#99", "io")), 1,
     "#99 non esiste", 1),
    ("ID di un todo chiuso", handoff("## Task Pendenti\n\n" + TESTA + riga("#4", "io")), 1, "#4 è già chiuso", 1),
    # 20/10/2026: /fine scrive Chi come la config dell'autore, in forma neutra ("Claude", "Decidi tu",
    # "Tu: <cosa serve>"). "Claude" da solo è entrato fra le forme ammesse: il caso fuori lista è un altro nome.
    ("Chi fuori lista", handoff("## Task Pendenti\n\n" + TESTA + riga("#1", "Qualcuno")), 1, "Chi \"Qualcuno\"", 1),
    ("Chi \"Tu:\" senza cosa serve", handoff("## Task Pendenti\n\n" + TESTA + riga("#2", "Tu:")), 1, "Chi \"Tu:\"", 1),
    ("Chi \"claude\" minuscolo", handoff("## Task Pendenti\n\n" + TESTA + riga("#1", "claude")), 1, "Chi \"claude\"", 1),
    ("Chi vuoto", handoff("## Task Pendenti\n\n" + TESTA + riga("#1", "")), 1, "Chi \"\"", 1),
    ("colonna Chi non ultima",
     handoff("## Task Pendenti\n\n| ID | Chi | Task |\n|---|---|---|\n| #1 | io | Rileggere |\n"), 1,
     "l'ultima colonna della tabella non è \"Chi\"", 1),
    ("colonna ID assente",
     handoff("## Task Pendenti\n\n| Task | Chi |\n|---|---|\n| Rileggere | io |\n"), 1, "non ha la colonna ID", 1),
    ("descrizione del modello mai compilata",
     handoff("## Task Pendenti\n\n" + TESTA + riga("#1", "io", desc="cosa resta")), 1, "segnaposto", 1),
    ("task del modello mai compilato",
     handoff("## Task Pendenti\n\n" + TESTA + riga("#1", "io", task="[task]")), 1, "segnaposto", 1),
    ("due difetti, due righe rosse",
     handoff("## Task Pendenti\n\n" + TESTA + riga("#99", "io") + riga("#2", "forse")), 1, "GATE HANDOFF: rosso", 2),
    ("file assente", None, 2, "file assente", 0),
    ("verde con le tre categorie",
     handoff("## Task Pendenti\n\n" + TESTA + riga("#1", "io") + riga("#2", "tu") + riga("#3", "decidi")),
     0, "GATE HANDOFF: verde", 0),
    ("verde con le forme per la persona",
     handoff("## Task Pendenti\n\n" + TESTA + riga("#1", "Claude") + riga("#2", "Tu: invio a terzi")
             + riga("#3", "Decidi tu")), 0, "GATE HANDOFF: verde", 0),
    ("verde senza task", handoff("## Task Pendenti\nNessun task pendente.\n"), 0, "GATE HANDOFF: verde", 0),
    ("verde con un task che parla di segnaposti",
     handoff("## Task Pendenti\n\n" + TESTA + riga("#1", "io", desc="Togliere i TODO rimasti nel capitolo due")),
     0, "GATE HANDOFF: verde", 0),
    ("verde con una tabella senza ID fuori dalla sezione",
     handoff("## Task Pendenti\n\n" + TESTA + riga("#1", "io"), "\n## Riferimenti\n| a | b |\n|---|---|\n| x | y |\n"),
     0, "GATE HANDOFF: verde", 0),
]


def test_f01(repo: Path) -> None:
    script = serve(repo, "bin/handoff-gate.sh", "F01")
    # Segnalazione n. 117 (#6942): un heredoc chiede alla shell un file temporaneo, che nel sandbox di Claude
    # Code non nasce, e il gate esce 2 alla FASE 5 di /fine. Il codice Python passa con -c.
    eredoc = [r for r in read(script).splitlines() if re.search(r"<<-?\s*['\"]?[A-Za-z_]", r)]
    assert not eredoc, f"F01 handoff-gate.sh usa un heredoc, che nel sandbox non trova il file temporaneo: {eredoc}"

    def prova(lab: Lab) -> None:
        prepara_todo(lab)
        for nome, testo, rc, marcatore, rosse in CASI_GATE:
            codice, uscita, n = gate(lab, testo)
            assert codice == rc and marcatore in uscita and n == rosse, \
                f"F01 caso \"{nome}\": exit {codice} (atteso {rc}), righe rosse {n} (attese {rosse}): {uscita[-400:]!r}"
        r = lab.run([BASH, str(repo / "bin" / "handoff-gate.sh")])
        assert r.returncode == 2 and "uso:" in r.stderr, f"F01 senza argomento: {r.returncode} {r.stderr!r}"
        print(f"  F01 casi={len(CASI_GATE) + 1}")
    con_lab(repo, prova)


def test_f02(repo: Path) -> None:
    serve(repo, "bin/handoff-gate.sh", "F02")

    def prova(lab: Lab) -> None:
        copia = lab.tmp / "arturo"
        shutil.copytree(str(repo / "bin"), str(copia / "bin"))
        (copia / "hooks").mkdir(exist_ok=True)
        if (repo / "hooks" / "radici.py").exists():  # strati F1: una base vecchia non ce l'ha
            shutil.copy2(str(repo / "hooks" / "radici.py"), str(copia / "hooks" / "radici.py"))
        store = copia / "bin" / "todo_store.py"
        testo = read(store)
        assert 'CHI = ("tu", "decidi", "io")' in testo, "F02 preparazione: CHI di todo_store è cambiato"
        store.write_text(testo.replace('CHI = ("tu", "decidi", "io")', 'CHI = ("tu", "decidi", "io", "altro")'),
                         encoding="utf-8")
        prepara_todo(lab)
        f = lab.tmp / "h.md"
        f.write_text(handoff("## Task Pendenti\n\n" + TESTA + riga("#1", "altro")), encoding="utf-8")
        vera = lab.run([BASH, str(repo / "bin" / "handoff-gate.sh"), str(f)])
        nuova = lab.run([BASH, str(copia / "bin" / "handoff-gate.sh"), str(f)])
        assert vera.returncode == 1, f"F02 il gate vero accetta un Chi che l'archivio non conosce: {vera.stdout!r}"
        assert nuova.returncode == 0, \
            f"F02 il gate tiene una sua copia delle categorie: con CHI cambiato in todo_store resta rosso: {nuova.stdout!r}"
    con_lab(repo, prova)


# --- F03 e F04: retention e indice ----------------------------------------------------------------

def documento(nome: str, filone: str = "", ripartenza: str = "", prossimi: str = "", vicolo: str = "",
              task: str = "", status: str = "in progress") -> str:
    f = f"- Filone: {filone}\n" if filone else ""
    r = f"## Ripartenza\nTesto.\nProssimo passo: {ripartenza}\n\n" if ripartenza else ""
    p = f"## Prossimi passi\n1. [ ] {prossimi}\n\n" if prossimi else ""
    v = f"## Vicoli ciechi\n- {vicolo}\n\n" if vicolo else ""
    t = task or "## Task Pendenti\nNessun task pendente.\n"
    return f"# Session Handoff\n\n## Progetto\n- Nome: {nome} / Branch: main / Status: {status}\n{f}\n{r}{v}{p}{t}"


def scrivi(radice: Path, file: dict) -> None:
    for rel, testo in file.items():
        (radice / rel).parent.mkdir(parents=True, exist_ok=True)
        (radice / rel).write_text(testo, encoding="utf-8")


def test_f03(repo: Path) -> None:
    script = serve(repo, "bin/handoff-retention.py", "F03")
    task = ("## Task Pendenti\n\n" + TESTA + "| #12 | libro | alta | TASK-CON-ID | da fare | d | io |\n"
            "| — | libro | media | TASK-SENZA-ID | da fare | d | tu |\n")
    with tempfile.TemporaryDirectory(prefix="arturo-retention-") as tmp:
        radice = Path(tmp)
        date = ["2026-09-01_10-00", "2026-09-05_10-00", "2026-09-10_10-00", "2026-09-15_10-00",
                "2026-09-20_10-00", "2026-09-25_10-00"]
        file = {f"libro/HANDOFF_{d}.md": documento("libro", vicolo="VICOLO-USCENTE" if i == 0 else "",
                                                   task=task if i == 0 else "")
                for i, d in enumerate(date)}
        file.update({f"libro/HANDOFF_2026-08-0{i}_10-00.md": documento("libro", filone="Copertina") for i in (1, 2)})
        file["libro/note.txt"] = "non è un handoff"
        scrivi(radice, file)
        adesso = time.time()  # date dei file al contrario: l'ordine deve venire dal nome
        for i, f in enumerate(sorted((radice / "libro").glob("HANDOFF_*.md"))):
            os.utime(str(f), (adesso - i * 3600, adesso - i * 3600))

        # Riscritto dopo l'ultimo, come fa /fine --rotazione: il più vecchio per nome resta, esce il secondo (#7760).
        primo = radice / "libro" / f"HANDOFF_{date[0]}.md"
        testo = primo.read_text(encoding="utf-8")
        primo.write_text(testo.replace("# Session Handoff", "# Session Handoff - 2026-09-26 09:00", 1), encoding="utf-8")
        r = subprocess.run([sys.executable, "-B", str(script), "libro", "--radice", str(radice), "--elenco", str(radice / "e.txt")],
                           capture_output=True, text=True, encoding="utf-8", timeout=60)
        assert f"IN USCITA libro/HANDOFF_{date[1]}" in r.stdout and f"IN USCITA libro/HANDOFF_{date[0]}" not in r.stdout, \
            f"F03 esce l'handoff appena riscritto: {r.stdout}"
        primo.write_text(testo, encoding="utf-8")

        # L'elenco del dry-run è per sessione: --applica sposta solo ciò che il dry-run ha mostrato.
        temp = Path(tmp) / ".tmp"
        temp.mkdir()
        ambiente = {**os.environ, "CLAUDE_CODE_SESSION_ID": "prova-f03", "TMPDIR": str(temp), "TEMP": str(temp),
                    "TMP": str(temp)}

        def lancia(*a: str) -> subprocess.CompletedProcess:
            return subprocess.run([sys.executable, "-B", str(script), *a, "--radice", str(radice)],
                                  capture_output=True, text=True, encoding="utf-8", timeout=60, env=ambiente)
        assert lancia("nessuno").returncode == 2 and lancia("../libro").returncode == 2, "F03 slug assente non è exit 2"
        prima = sorted(p.name for p in (radice / "libro").iterdir())
        r = lancia("libro")
        assert r.returncode == 0 and sorted(p.name for p in (radice / "libro").iterdir()) == prima, \
            f"F03 senza --applica ha cancellato qualcosa: {r.stdout}"
        uscenti = [x.split()[3] for x in r.stdout.splitlines() if x.startswith("=== IN USCITA")]
        assert uscenti == [f"libro/HANDOFF_{date[0]}.md"], f"F03 in uscita {uscenti}: il filone Copertina conta a parte"
        assert "VICOLO-USCENTE" in r.stdout and "TASK-SENZA-ID" in r.stdout and "TASK-CON-ID" not in r.stdout, \
            f"F03 il triage del file in uscita: {r.stdout}"
        # Nel cestino da prima: uno da 31 giorni esce, uno da 29 resta (segnalazione n. 26).
        cestino = radice / ".cestino" / "libro"
        # Anche il cestino di un progetto che non passa più da /fine si svuota (#4264).
        fermo = radice / ".cestino" / "fermo"
        scrivi(radice, {".cestino/libro/HANDOFF_2026-07-01_10-00.md": "vecchio\n",
                        ".cestino/libro/HANDOFF_2026-07-02_10-00.md": "recente\n",
                        ".cestino/fermo/HANDOFF_2026-06-01_10-00.md": "vecchio\n",
                        ".cestino/fermo/HANDOFF_2026-06-02_10-00.md": "recente\n"})
        for cartella in (cestino, fermo):
            for nome, giorni in ((sorted(p.name for p in cartella.iterdir())[0], 31),
                                 (sorted(p.name for p in cartella.iterdir())[1], 29)):
                os.utime(str(cartella / nome), (adesso - giorni * 86400, adesso - giorni * 86400))
        # Riscritto fra il dry-run e --applica, senza toccare il titolo: resta (#7760).
        os.utime(str(primo), (time.time() + 60, time.time() + 60))
        r = lancia("libro", "--applica")
        assert primo.exists() and "riscritto dopo il dry-run" in r.stdout, f"F03 esce un testo che nessuno ha letto: {r.stdout}"
        os.utime(str(primo), (adesso - 3600, adesso - 3600))
        lancia("libro")
        r = lancia("libro", "--applica")
        assert r.returncode == 0 and not (radice / "libro" / f"HANDOFF_{date[0]}.md").exists(), \
            f"F03 --applica non toglie il file in uscita: {r.stdout} {r.stderr}"
        assert (cestino / f"HANDOFF_{date[0]}.md").is_file(), \
            f"F03 l'handoff tolto non è nel cestino dello store, non si recupera: {r.stdout}"
        assert not (cestino / "HANDOFF_2026-07-01_10-00.md").exists() and (cestino / "HANDOFF_2026-07-02_10-00.md").exists(), \
            "F03 il cestino non tiene i 30 giorni"
        assert not (fermo / "HANDOFF_2026-06-01_10-00.md").exists() and (fermo / "HANDOFF_2026-06-02_10-00.md").exists(), \
            f"F03 il cestino di un progetto fermo non si svuota: {r.stdout}"
        assert "Per riportarne uno: sposta il file da" in r.stdout, f"F03 non dice come riportare un handoff: {r.stdout}"
        assert len(list((radice / "libro").glob("HANDOFF_*.md"))) == 7 and (radice / "libro" / "note.txt").exists(), \
            "F03 --applica ha tolto più del file in uscita"

        # Segnalazione n. 135: il dry-run gira nella sandbox ($TMPDIR = /tmp/claude-<uid>), la coda di /fine
        # fuori. --applica trova l'elenco anche lì.
        if hasattr(os, "getuid"):
            sandbox = Path("/tmp") / f"claude-{os.getuid()}"
            creata = not sandbox.exists()
            sandbox.mkdir(exist_ok=True)
            sessione = f"prova-f03-sandbox-{os.getpid()}"
            scrivi(radice, {"libro/HANDOFF_2026-09-30_10-00.md": documento("libro")})
            try:
                ambiente.update({"CLAUDE_CODE_SESSION_ID": sessione, "TMPDIR": str(sandbox)})
                r = lancia("libro")
                assert r.returncode == 0 and (sandbox / f"retention-libro-{sessione}.txt").is_file(), \
                    f"F03 il dry-run non scrive l'elenco nella cartella temporanea della sandbox: {r.stdout} {r.stderr}"
                ambiente["TMPDIR"] = str(temp)
                r = lancia("libro", "--applica")
                assert r.returncode == 0 and not (radice / "libro" / f"HANDOFF_{date[1]}.md").exists(), \
                    f"F03 --applica fuori dalla sandbox non trova l'elenco del dry-run fatto dentro: {r.stdout}"
                assert not (sandbox / f"retention-libro-{sessione}.txt").exists(), \
                    "F03 l'elenco della sandbox resta dopo --applica: il giro dopo lo riuserebbe"
            finally:
                (sandbox / f"retention-libro-{sessione}.txt").unlink(missing_ok=True)
                if creata:
                    sandbox.rmdir()


INDEX = """# Indice

| Progetto | Ultimo handoff | Data | Stato | Prossimo passo |
|---|---|---|---|---|
| alfa (etichetta tenuta) | [HANDOFF_2026-09-25_10-00.md](alfa/HANDOFF_2026-09-25_10-00.md) | 2026-09-25 | STATO-INDEX-ALFA | DA-INDEX-ALFA |
| alfa (sessione prima) | [HANDOFF_2026-09-20_10-00.md](alfa/HANDOFF_2026-09-20_10-00.md) | 2026-09-20 | superato | RIGA-SUPERATA |
| beta | [HANDOFF_2026-09-26_10-00.md](beta/HANDOFF_2026-09-26_10-00.md) | 2026-09-26 | x | VECCHIO-BETA |
| gamma (dismesso) | [HANDOFF_2026-09-29_10-00.md](gamma/HANDOFF_2026-09-29_10-00.md) | 2026-09-29 | DISMESSO-GAMMA | — |
"""


def test_f04(repo: Path) -> None:
    script = serve(repo, "bin/index-rigenera.py", "F04")
    testo = read(script)
    # Dal 30/10/2026 le cartelle contenitore vengono da hooks/index-contenitori.local della persona (#4291):
    # nel codice non resta un elenco di cartelle personali.
    assert not re.search(r"CONTENITORI\s*=\s*\{", testo) and "index-contenitori.local" in testo if "CONTENITORI" in testo \
        else True, "F04 index-rigenera tiene un elenco di cartelle personali"
    with tempfile.TemporaryDirectory(prefix="arturo-index-") as tmp:
        radice = Path(tmp)
        scrivi(radice, {
            "libro/HANDOFF_2026-10-01_10-00.md": documento("libro", filone="Copertina", ripartenza="PP-COPERTINA"),
            "libro/HANDOFF_2026-10-02_10-00.md": documento("libro", ripartenza="PP-LIBRO"),
            "libro/HANDOFF_2026-09-30_10-00.md": documento("libro", ripartenza="PP-LIBRO-VECCHIO"),
            "alfa/HANDOFF_2026-09-20_10-00.md": documento("alfa"),
            "alfa/HANDOFF_2026-09-25_10-00.md": documento("alfa", prossimi="DA-PROSSIMI-ALFA"),
            "beta/HANDOFF_2026-09-26_10-00.md": documento("beta", ripartenza="PP-BETA"),
            "delta/HANDOFF_2026-09-27_10-00.md": documento("delta", prossimi="DA-PROSSIMI-DELTA"),
            "lungo/HANDOFF_2026-09-28_10-00.md": documento("lungo", ripartenza="a | b " + "parola " * 80),
            "soglia30/HANDOFF_2026-09-15_10-00.md": documento("soglia30", ripartenza="PP-30"),
            "soglia31/HANDOFF_2026-09-14_10-00.md": documento("soglia31", ripartenza="PP-31"),
            "INDEX.md": INDEX,
        })

        def lancia(*a: str) -> subprocess.CompletedProcess:
            return subprocess.run([sys.executable, "-B", str(script), "--radice", str(radice), "--oggi", OGGI, *a],
                                  capture_output=True, text=True, encoding="utf-8", timeout=60)
        assert lancia().returncode == 2, "F04 senza --dry-run/--out/--scrivi non è exit 2"
        try:  # un nome vecchio del progetto come link alla cartella vera (su Windows può mancare il permesso)
            os.symlink("beta", str(radice / "beta-vecchio"), target_is_directory=True)
            con_link = True
        except (OSError, NotImplementedError):
            con_link = False
        prima = read(radice / "INDEX.md")
        r = lancia("--dry-run")
        assert r.returncode == 0 and read(radice / "INDEX.md") == prima, f"F04 --dry-run: {r.returncode} {r.stderr}"
        attive, _, archivio = r.stdout.partition("## Archivio")

        def righe(testo: str, m: str) -> list:
            return [x for x in testo.splitlines() if x.startswith("|") and m in x]
        morti = [d for d in re.findall(r"\]\(([^)\s]+)\)", r.stdout) if not (radice / d).exists()]
        assert not morti, f"F04 link verso file assenti: {morti}"
        for x in r.stdout.splitlines():
            if x.startswith("|"):
                assert len(re.split(r"(?<!\\)\|", x.strip())) - 2 == 5, f"F04 riga senza cinque colonne: {x[:80]}"
        assert righe(attive, "PP-COPERTINA") and righe(attive, "PP-LIBRO") and not righe(r.stdout, "PP-LIBRO-VECCHIO"), \
            "F04 il filone Copertina e il progetto libro non hanno una riga ciascuno"
        assert righe(attive, "PP-BETA") and not righe(attive, "VECCHIO-BETA"), "F04 la Ripartenza non vince sull'INDEX"
        assert not con_link or len(righe(r.stdout, "PP-BETA")) == 1, "F04 la cartella link conta due volte i suoi handoff"
        alfa = righe(attive, "alfa/HANDOFF_2026-09-25")
        assert alfa and "DA-INDEX-ALFA" in alfa[0] and "STATO-INDEX-ALFA" in alfa[0], f"F04 alfa: {alfa}"
        assert not righe(r.stdout, "RIGA-SUPERATA") and righe(attive, "DA-PROSSIMI-DELTA"), "F04 superate o Prossimi passi"
        gamma = righe(r.stdout, "DISMESSO-GAMMA")
        assert gamma and "](gamma/" not in gamma[0], f"F04 la riga senza file ha perso il testo o tiene il link: {gamma}"
        assert righe(attive, "PP-30") and righe(archivio, "PP-31") and not righe(attive, "PP-31"), "F04 soglia 30 giorni"
        lungo = righe(attive, "lungo/HANDOFF")
        assert lungo and re.split(r"(?<!\\)\|", lungo[0].strip())[-2].strip().endswith("…"), "F04 prossimo passo non tagliato"
        r = lancia("--scrivi")
        assert r.returncode == 0 and "PP-BETA" in read(radice / "INDEX.md"), f"F04 --scrivi: {r.stderr}"
        assert not [p for p in radice.iterdir() if p.name.endswith(".tmp")], "F04 file temporanei rimasti"
        vuota = radice / "vuota"
        vuota.mkdir()
        r = subprocess.run([sys.executable, "-B", str(script), "--radice", str(vuota), "--dry-run"],
                           capture_output=True, text=True, encoding="utf-8", timeout=60)
        assert r.returncode == 1, f"F04 senza handoff né INDEX genera lo stesso un indice: {r.returncode}"


# --- F05: inventario ----------------------------------------------------------------------------

def test_f05(repo: Path) -> None:
    script = serve(repo, "bin/inventario-sessione.py", "F05")
    testo = read(script)
    # Dal 30/10/2026 l'inventario riconosce i comandi della CLI gws (#4291): il nome della CLI va bene, i nomi
    # degli account dell'autore (gws- e il nome) e i suoi destini no.
    for parola in ("gws-", "drive-personale"):
        assert parola not in testo, f"F05 inventario con un destino o un account personale: {parola}"
    assert not igiene.trova(testo, igiene.FINE), "F05 inventario con uno strumento della config dell'autore"

    def prova(lab: Lab) -> None:
        progetto = lab.progetti / "libro"
        progetto.mkdir()
        lab.git(progetto, "init", "-q")
        (progetto / "capitolo.md").write_text("uno\n", encoding="utf-8")
        (lab.home / "Desktop").mkdir()
        sciolto = lab.home / "Desktop" / "note.txt"
        sciolto.write_text("appunti\n", encoding="utf-8")
        fuori = lab.home / "codice.py"
        fuori.write_text("print(1)\n", encoding="utf-8")
        cfg = lab.home / ".claude" / "settings.json"
        cfg.write_text("{}\n", encoding="utf-8")
        sid = "sessione-di-prova"
        cartella = lab.home / ".claude" / "projects" / "libro"
        cartella.mkdir(parents=True)
        ts = "2026-10-15T09:00:00.000Z"

        def uso(i: str, nome: str, inp: dict) -> dict:
            return {"timestamp": ts, "cwd": str(progetto), "message": {"content": [
                {"type": "tool_use", "id": i, "name": nome, "input": inp}]}}
        righe = [
            uso("t1", "Write", {"file_path": str(progetto / "capitolo.md")}),
            uso("t2", "Write", {"file_path": str(sciolto)}),
            uso("t3", "Edit", {"file_path": str(cfg)}),
            uso("t4", "Bash", {"command": f"echo x > {fuori.as_posix()}"}),  # barre dritte, come in Git Bash
            uso("t5", "Bash", {"command": "cp capitolo.md /tmp/arturo-prova-sparito.md"}),
            uso("t6", "mcp__connettore__Gmail__create_draft", {"to": "a@example.invalid"}),
            {"timestamp": ts, "message": {"content": [{"type": "tool_result", "tool_use_id": "t6",
                                                       "content": '{"id": "bozza0000prova"}'}]}},
        ]
        (cartella / f"{sid}.jsonl").write_text("\n".join(json.dumps(x) for x in righe) + "\n", encoding="utf-8")
        r = lab.run([sys.executable, "-B", str(script), "--json", "--session", sid,
                     "--projects", str(lab.home / ".claude" / "projects"), "--home", str(lab.home)])
        assert r.returncode == 0, f"F05 exit {r.returncode}: {r.stderr}"
        inv = json.loads(r.stdout)
        destini = {Path(f["path"]).name: f["destino"] for f in inv["file"]}
        assert destini.get("capitolo.md") == "repo", f"F05 il file del progetto non va nel repo: {destini}"
        assert destini.get("note.txt") == "archivia", f"F05 il documento sulla Scrivania non va archiviato: {destini}"
        assert destini.get("codice.py") == "scarto", f"F05 codice fuori da un repository: {destini}"
        assert "settings.json" not in destini and inv["esclusi"]["~/.claude"] == 1, f"F05 ~/.claude non escluso: {inv['esclusi']}"
        assert any(s["path"].endswith("arturo-prova-sparito.md") for s in inv["spariti"]), "F05 un file assente non è fra gli spariti"
        assert [(o["tipo"], o["id"]) for o in inv["online"]] == [("bozza di email", "bozza0000prova")], \
            f"F05 la bozza creata online manca: {inv['online']}"
        r = lab.run([sys.executable, "-B", str(script), "--session", "nessuna",
                     "--projects", str(lab.home / ".claude" / "projects"), "--home", str(lab.home)])
        assert r.returncode == 2, f"F05 trascrizione assente non è exit 2: {r.returncode}"
    con_lab(repo, prova)


def test_f11(repo: Path) -> None:
    script = serve(repo, "bin/inventario-sessione.py", "F11")

    def prova(lab: Lab) -> None:
        progetto = lab.progetti / "città"
        (progetto / "capitoli").mkdir(parents=True)
        lab.git(progetto, "init", "-q")
        (progetto / "capitoli" / "uno.md").write_text("uno\n", encoding="utf-8")
        lab.git(progetto, "add", "-A")
        lab.git(progetto, "commit", "-q", "-m", "primo")
        albero = progetto / ".claude" / "worktrees" / "prova"
        lab.git(progetto, "worktree", "add", "-q", "-b", "wt-prova", str(albero))
        (albero / "capitoli" / "uno.md").write_text("uno, rivisto\n", encoding="utf-8")
        # Lo scratchpad come lo crea Claude Code: <temp>/claude-<uid>/… sul Mac, %TEMP%\claude\… su Windows
        base = Path(tempfile.gettempdir()) / "claude" / f"arturo-banco-{os.getpid()}"
        appunto = base / "sessione" / "scratchpad" / "prova.py"
        appunto.parent.mkdir(parents=True)
        appunto.write_text("print(1)\n", encoding="utf-8")
        try:
            sid = "sessione-windows"
            cartella = lab.home / ".claude" / "projects" / "citta"
            cartella.mkdir(parents=True)
            righe = [{"timestamp": "2026-10-16T09:00:00.000Z", "cwd": str(progetto), "message": {"content": [
                {"type": "tool_use", "id": f"t{i}", "name": "Write", "input": {"file_path": str(p)}}]}}
                for i, p in enumerate((progetto / "capitoli" / "uno.md", albero / "capitoli" / "uno.md", appunto))]
            (cartella / f"{sid}.jsonl").write_text("\n".join(json.dumps(x) for x in righe) + "\n", encoding="utf-8")
            r = subprocess.run([sys.executable, "-B", str(script), "--json", "--session", sid,
                                "--projects", str(lab.home / ".claude" / "projects"), "--home", str(lab.home)],
                               cwd=str(lab.home), env=lab.env(PYTHONIOENCODING="cp1252", PYTHONUTF8="0"),
                               capture_output=True, timeout=120)
            assert r.returncode == 0, f"F11 exit {r.returncode}: {r.stderr.decode('utf-8', 'replace')}"
            try:
                inv = json.loads(r.stdout.decode("utf-8"))
            except (UnicodeDecodeError, ValueError) as e:
                raise AssertionError(f"F11 il JSON non è UTF-8 con la pipe in cp1252: {e}")
            per_path = {os.path.normcase(f["path"]): f for f in inv["file"]}
            for p, git in ((progetto / "capitoli" / "uno.md", "pulito"), (albero / "capitoli" / "uno.md", "modificato")):
                f = per_path.get(os.path.normcase(str(p)))
                assert f and f["git"] == git and f["destino"] == "repo", \
                    f"F11 file in commit in una sottocartella non va nel repo ({p.parent.parent.name}): {f}"
            f = per_path.get(os.path.normcase(str(appunto)))
            assert f and f["volatile"] and f["scratchpad"], f"F11 lo scratchpad non è riconosciuto: {f}"
        finally:
            shutil.rmtree(base, ignore_errors=True)
    con_lab(repo, prova)


def test_f12(repo: Path) -> None:
    serve(repo, "commands/fine.md", "F12")
    blocco = blocco_sync(repo, "F12")

    def sync(visibilita: str) -> tuple:
        with tempfile.TemporaryDirectory(prefix="arturo-f12-") as tmp:
            lab = Lab(repo, Path(tmp))
            config = lab.home / ".claude"
            shutil.copytree(str(repo), str(config), ignore=shutil.ignore_patterns(".git", "__pycache__", "worktrees"),
                            dirs_exist_ok=True)
            remoto = Path(tmp) / "config.git"
            lab.git(Path(tmp), "init", "-q", "--bare", "-b", "main", str(remoto))
            lab.git(config, "init", "-q", "-b", "main")
            lab.git(config, "add", "-A")
            lab.git(config, "commit", "-q", "-m", "config")
            lab.git(config, "remote", "add", "origin", str(remoto))
            lab.git(config, "push", "-q", "origin", "main")
            (config / "skills" / "lettera-cliente").mkdir()
            (config / "skills" / "lettera-cliente" / "SKILL.md").write_text("Scrivi alla signora Rossi.\n", encoding="utf-8")
            finti = Path(tmp) / "finti"
            finti.mkdir()
            (finti / "gh").write_text(f"#!/bin/sh\necho {visibilita}\n", encoding="utf-8")
            (finti / "gh").chmod(0o755)
            r = lab.run([BASH, "-c", blocco], cwd=lab.home, PATH=f"{finti}{os.pathsep}{os.environ.get('PATH', '')}")
            nel_remoto = lab.run(["git", "-C", str(remoto), "ls-tree", "-r", "--name-only", "main"]).stdout
            return r.stdout + r.stderr, "skills/lettera-cliente/SKILL.md" in nel_remoto

    uscita, pubblicata = sync("PUBLIC")
    assert not pubblicata, f"F12 /fine pubblica una skill della persona su un remote pubblico: {uscita[-400:]}"
    assert "SKILL TUE NON SALVATE" in uscita and "lettera-cliente" in uscita, \
        f"F12 /fine non dice quali skill non ha salvato: {uscita[-400:]}"
    uscita, pubblicata = sync("PRIVATE")
    assert pubblicata, f"F12 /fine non salva la skill verso un remote privato: {uscita[-400:]}"


def test_f15(repo: Path) -> None:
    """Un progetto che la persona toglie dal sync con una riga sua nel .gitignore resta fuori (segnalazione n. 12)."""
    serve(repo, "commands/fine.md", "F15")
    blocco = blocco_sync(repo, "F15")
    with tempfile.TemporaryDirectory(prefix="arturo-f15-") as tmp:
        lab = Lab(repo, Path(tmp))
        config = lab.home / ".claude"
        shutil.copytree(str(repo), str(config), ignore=shutil.ignore_patterns(".git", "__pycache__", "worktrees"),
                        dirs_exist_ok=True)
        # 23/10/2026, da una persona che usa Arturo: un progetto riservato esce dal sync con una riga nel .gitignore della sua config.
        with open(config / ".gitignore", "a", encoding="utf-8") as f:
            f.write("\n# progetto riservato\ndata/handoffs/riservato/\n")
        remoto = Path(tmp) / "config.git"
        lab.git(Path(tmp), "init", "-q", "--bare", "-b", "main", str(remoto))
        lab.git(config, "init", "-q", "-b", "main")
        lab.git(config, "add", "-A")
        lab.git(config, "commit", "-q", "-m", "config")
        lab.git(config, "remote", "add", "origin", str(remoto))
        lab.git(config, "push", "-q", "origin", "main")
        for nome in ("aperto", "riservato"):
            (config / "data" / "handoffs" / nome).mkdir(parents=True, exist_ok=True)
            (config / "data" / "handoffs" / nome / "HANDOFF_2026-10-23_10-00.md").write_text("# h\n", encoding="utf-8")
        finti = Path(tmp) / "finti"
        finti.mkdir()
        (finti / "gh").write_text("#!/bin/sh\necho PRIVATE\n", encoding="utf-8")
        (finti / "gh").chmod(0o755)
        r = lab.run([BASH, "-c", blocco], cwd=lab.home, PATH=f"{finti}{os.pathsep}{os.environ.get('PATH', '')}")
        nel_remoto = lab.run(["git", "-C", str(remoto), "ls-tree", "-r", "--name-only", "main"]).stdout
        uscita = (r.stdout + r.stderr)[-400:]
        assert "data/handoffs/aperto/HANDOFF_2026-10-23_10-00.md" in nel_remoto, \
            f"F15 /fine non salva più gli handoff verso un remote privato: {uscita}"
        assert "data/handoffs/riservato/" not in nel_remoto, \
            f"F15 /fine pubblica gli handoff di un progetto che la persona ha escluso dal sync: {uscita}"


# --- F06: arturo contesto -----------------------------------------------------------------------

def test_f06(repo: Path) -> None:
    serve(repo, "bin/contesto.py", "F06")

    def prova(lab: Lab) -> None:
        progetto = lab.progetti / "Il Libro"
        progetto.mkdir()
        lab.git(progetto, "init", "-q")
        (progetto / "a.md").write_text("a\n", encoding="utf-8")
        lab.git(progetto, "add", "a.md")
        lab.git(progetto, "commit", "-qm", "Primo capitolo scritto")
        scrivi(lab.handoffs, {
            "il-libro/HANDOFF_2026-10-14_10-00.md": documento("il-libro", ripartenza="RIPARTI-DALLA-BOZZA"),
            "il-libro/HANDOFF_2026-09-01_10-00.md": documento("il-libro", ripartenza="VECCHIO-PASSO"),
        })
        lab.todo("aggiungi", "Rileggere il capitolo", "--progetto", "il-libro", "--chi", "io")
        lab.todo("aggiungi", "Mandare la bozza", "--progetto", "il-libro", "--chi", "tu", "--scadenza", "2026-10-16")
        lab.todo("aggiungi", "Firmare il contratto", "--progetto", "generale", "--chi", "tu", "--scadenza", "2026-10-13")
        lab.todo("aggiungi", "Lavoro di un altro progetto", "--progetto", "altro", "--chi", "io")
        lab.todo("aggiungi", "Chiuso adesso", "--progetto", "il-libro")
        lab.todo("fatto", "5")
        r = lab.arturo("contesto", "Il Libro --tutti -- rileggere il capitolo due", cwd=lab.home)
        out = r.stdout
        assert r.returncode == 0, f"F06 exit {r.returncode}: {r.stderr} {out}"
        assert "PROGETTO il-libro" in out and f"cartella: {progetto.resolve()}" in out, f"F06 progetto o cartella: {out[:300]}"
        assert "Primo capitolo scritto" in out and "RIPARTI-DALLA-BOZZA" in out and "VECCHIO-PASSO" not in out, \
            f"F06 git o ripartenza degli ultimi 14 giorni: {out}"
        assert re.search(r"TOCCA A TE\n\s+#2 Mandare la bozza", out) and re.search(r"FACCIO IO\n\s+#1 Rileggere", out), \
            f"F06 i todo del progetto non sono divisi per chi agisce: {out}"
        assert "Lavoro di un altro progetto" not in out, "F06 mostra i todo di un altro progetto"
        assert re.search(r"CHIUSI.*\n\s+#5 Chiuso adesso", out), f"F06 i todo chiusi dopo l'ultimo handoff: {out}"
        scadenze = out[out.index("SCADENZE"):] if "SCADENZE" in out else ""
        assert "Firmare il contratto" in scadenze and "scaduto da 2 g" in scadenze, f"F06 scadenze anche di generale: {out}"
        assert "DA DOVE PARTIRE" in out, "F06 manca il todo da cui ripartire"
        r = lab.arturo("contesto", "il librr", cwd=lab.home)
        assert r.returncode == 2 and "NON TROVATO" in r.stdout and "Il Libro" in r.stdout, \
            f"F06 un refuso non dà NON TROVATO con i nomi simili: {r.returncode} {r.stdout}"
        r = lab.arturo("contesto", cwd=lab.progetti)
        assert r.returncode == 2 and "contiene i progetti" in r.stdout, f"F06 la cartella dei progetti presa per un progetto: {r.stdout}"
        r = lab.arturo("contesto", cwd=progetto)
        assert r.returncode == 0 and "PROGETTO il-libro" in r.stdout, f"F06 senza nome non usa la cartella: {r.stdout}"
        r = lab.arturo("contesto", "libro", "--boh", cwd=lab.home)
        assert r.returncode == 3, f"F06 un'opzione sconosciuta non è exit 3: {r.returncode}"
        # Una frase senza nome di progetto è il compito (segnalazione n. 39), anche oltre i 255 byte di un
        # nome di file, che fino a Python 3.13 fa sollevare OSError a is_dir() (segnalazione n. 42).
        frase = "oggi ho scaricato molti documenti, riordinameli"
        r = lab.arturo("contesto", frase, cwd=lab.progetti)
        assert r.returncode == 2 and f"compito: {frase}" in r.stdout and "Il Libro" in r.stdout, \
            f"F06 una frase senza progetto non resta il compito: {r.returncode} {r.stdout}"
        lunga = " ".join(["riscrivi il messaggio per il cliente con un tono più caldo"] * 8)
        r = lab.arturo("contesto", lunga, cwd=lab.progetti)
        assert r.returncode == 2 and "Traceback" not in r.stderr and f"compito: {lunga}" in r.stdout, \
            f"F06 un testo lungo rompe /inizio: {r.returncode} {r.stderr[-300:]}"
        r = lab.arturo("contesto", "rileggi bene il capitolo", cwd=progetto)
        assert r.returncode == 0 and "PROGETTO il-libro" in r.stdout and "compito: rileggi bene il capitolo" in r.stdout, \
            f"F06 una frase dalla cartella del progetto non lavora lì: {r.stdout[:300]}"
        # La riga NOME di una frase che è tutta compito non chiede di ripetere col nome giusto (#4481).
        assert "ripeti /inizio col nome giusto" not in r.stdout, \
            f"F06 una frase senza progetto chiede di ripetere /inizio col nome: {r.stdout[:300]}"
    con_lab(repo, prova)


# --- F07: sync-progetti -------------------------------------------------------------------------

def test_f07(repo: Path) -> None:
    script = serve(repo, "bin/sync-progetti.sh", "F07")

    def prova(lab: Lab) -> None:
        conti = [0]

        def prepara(nome: str) -> tuple:
            radice = lab.tmp / nome
            nudo, monte = lab.tmp / f"nudo-{nome}", lab.tmp / f"monte-{nome}"
            radice.mkdir()
            lab.git(lab.tmp, "init", "-q", "--bare", "-b", "main", str(nudo))
            lab.git(lab.tmp, "clone", "-q", str(nudo), str(monte))
            lab.git(monte, "checkout", "-q", "-B", "main")
            (monte / "nota.md").write_text("riga uno\nriga due\n", encoding="utf-8")
            (monte / "altro.md").write_text("altro file\n", encoding="utf-8")
            lab.git(monte, "add", "-A")
            lab.git(monte, "commit", "-qm", "base")
            lab.git(monte, "push", "-q", "origin", "main")
            lab.git(lab.tmp, "clone", "-q", str(nudo), str(radice / "repo"))
            return radice, monte

        def avanza(monte: Path, file: str, testo: str) -> None:
            (monte / file).write_text(testo + "\n", encoding="utf-8")
            lab.git(monte, "commit", "-qam", "avanti")
            lab.git(monte, "push", "-q", "origin", "main")

        def lancia(radice: Path, copia: Path | None = None) -> subprocess.CompletedProcess:
            conti[0] += 1
            return lab.run([BASH, str(copia or script), str(radice)])

        radice, _ = prepara("a")
        r = lancia(radice)
        assert r.returncode == 0 and "Già aggiornato" in r.stdout, f"F07 allineato: {r.returncode} {r.stdout}"
        radice, monte = prepara("b")
        avanza(monte, "nota.md", "cambiata a monte")
        r = lancia(radice)
        assert r.returncode == 0 and "Aggiornato: 1 commit" in r.stdout, f"F07 remoto avanti: {r.stdout}"
        radice, monte = prepara("c")
        avanza(monte, "nota.md", "cambiata a monte")
        (radice / "repo" / "altro.md").write_text("modificato in locale\n", encoding="utf-8")
        r = lancia(radice)
        assert r.returncode == 0 and "Stash ripristinato" in r.stdout and \
            "modificato in locale" in read(radice / "repo" / "altro.md"), f"F07 stash pulito: {r.stdout}"
        radice, monte = prepara("d")
        avanza(monte, "nota.md", "riscritta a monte")
        (radice / "repo" / "nota.md").write_text("riscritta in locale\n", encoding="utf-8")
        r = lancia(radice)
        assert r.returncode == 1 and "stash pop con conflitti" in r.stdout, f"F07 il conflitto dello stash: {r.stdout}"
        # /inizio --tutti legge le righe ERRORE: il conflitto dello stash ne porta una col progetto (INI-6).
        assert "ERRORE: repo - stash pop con conflitti" in r.stdout, f"F07 il conflitto dello stash non ha la riga ERRORE: {r.stdout}"
        # controprova: senza l'ultima riga di controllo lo stesso caso esce 0
        senza = lab.tmp / "senza-controllo.sh"
        senza.write_text(read(script).replace('[ "$ERRORS" -eq 0 ] || exit 1\n', ""), encoding="utf-8")
        assert read(senza) != read(script), "F07 la controprova non entra nella copia"
        radice, monte = prepara("d2")
        avanza(monte, "nota.md", "riscritta a monte")
        (radice / "repo" / "nota.md").write_text("riscritta in locale\n", encoding="utf-8")
        assert lancia(radice, senza).returncode == 0, "F07 l'exit 1 non viene dal controllo finale"
        locale = lab.tmp / "e"
        (locale / "repo").mkdir(parents=True)
        lab.git(locale / "repo", "init", "-q")
        (locale / "repo" / "nota.md").write_text("solo locale\n", encoding="utf-8")
        lab.git(locale / "repo", "add", "-A")
        lab.git(locale / "repo", "commit", "-qm", "base")
        (locale / "repo" / "nota.md").write_text("in corso\n", encoding="utf-8")
        (locale / "non-un-repo").mkdir()
        r = lancia(locale)
        assert r.returncode == 0 and "nessun remoto" in r.stdout and "ERRORE" not in r.stdout \
            and "in corso" in read(locale / "repo" / "nota.md") and "non-un-repo" not in r.stdout, \
            f"F07 repository locale o cartella senza git: {r.stdout}"
        r = lab.run([BASH, str(script)], PROJECTS_BASE="~/Documents/ClaudeCode")
        # La cartella di prova per nome: su Windows bash la stampa come /tmp/..., non come C:\...
        assert r.returncode == 0 and f"{lab.tmp.name}/home/Documents/ClaudeCode" in r.stdout, \
            f"F07 PROJECTS_BASE con la tilde: {r.stdout} {r.stderr}"
        classifica = lab.tmp / "classifica.sh"
        corpo = re.search(r'    case "\$PULL_OUT" in.*?\n    esac\n', read(script), re.S)
        assert corpo, "F07 manca la lettura della causa del pull fallito"
        classifica.write_text("name=prova\n" + corpo.group(0), encoding="utf-8")
        cred = lab.run([BASH, str(classifica)], PULL_OUT="fatal: could not read Username for 'https://example.invalid'")
        conf = lab.run([BASH, str(classifica)], PULL_OUT="error: could not apply 3f2a1b9... CONFLICT in nota.md")
        assert "gh auth setup-git" in cred.stdout and "conflitto con modifiche locali" in conf.stdout, \
            f"F07 credenziali e conflitto confusi: {cred.stdout!r} {conf.stdout!r}"
        assert "Documents/ClaudeCode}" in read(script), "F07 la cartella dei progetti non viene da PROJECTS_BASE"
    con_lab(repo, prova)


# --- F08-F10: i comandi -------------------------------------------------------------------------

def blocchi(testo: str) -> list:
    return re.findall(r"```bash\n(.*?)```", testo, re.S)


def variabili_orfane(script: str) -> list:
    assegnate = set(re.findall(r"\b([A-Z_][A-Z0-9_]*)=", script))
    assegnate.update(re.findall(r"\bfor\s+([A-Z_][A-Z0-9_]*)\s+in\b", script))
    lette = set(re.findall(r"\$\{?([A-Z_][A-Z0-9_]*)", script))
    return sorted(lette - assegnate - DA_FUORI)


def test_f08(repo: Path) -> None:
    fine = testo_fine(repo)
    # Dal 22/12/2026 (#7750) li lancia bin/chiusura.py, in due chiamate (tests/test_chiusura.py).
    chiusura = sorgente_chiusura(repo, "F08")
    for pezzo in ("inventario-sessione.py", "handoff-gate.sh", "handoff-retention.py", "fine-coda.py"):
        assert f'"{pezzo}"' in chiusura, f"F08 /fine non usa {pezzo}"
    assert "arturo chiusura prepara" in blocco_prepara(repo, "F08") and "`PER CHIUDERE`" in fine, \
        "F08 /fine non fa lanciare le due chiamate"
    # dal 30/10/2026 retention con --applica e indice li lancia la coda (#4291)
    coda = read(repo / "bin" / "fine-coda.py")
    assert '"index-rigenera.py"), "--scrivi"' in coda, "F08 la coda di /fine non rigenera l'indice"
    assert "tail -n +6" not in fine, "F08 /fine cancella ancora gli handoff con find | tail | rm"
    # Dal 3/11/2026 il modello dell'handoff sta in shared/fine-handoff.md, che la FASE 4 fa leggere (#4190);
    # dal 5/12/2026 anche le regole dei todo, coi valori di Chi.
    fine = con_condiviso(repo, fine, "fine-handoff.md", "F08")
    assert "`tu`, `decidi` o `io`" in fine, "F08 /fine non dice i valori di Chi"
    # Gli strumenti della config dell'autore: solo le impronte, in tests/igiene.py (#3505).
    assert not igiene.trova(fine, igiene.FINE), "F08 /fine nomina uno strumento della config dell'autore"
    # Le impronte valgono per ogni pezzo di /fine in shared/, non solo per fine-handoff.md (revisione del 3/11, #4577).
    for pezzo in sorted((repo / "shared").glob("fine-*.md")):
        assert not igiene.trova(read(pezzo), igiene.FINE), \
            f"F08 shared/{pezzo.name} nomina uno strumento della config dell'autore"
    orfane = [f"blocco {n}: ${v}" for n, b in enumerate(blocchi(fine), 1) for v in variabili_orfane(b)]
    assert not orfane, "F08 blocchi di /fine che leggono una variabile nata in un altro blocco: " + "; ".join(orfane)
    modello = re.search(r"## Task Pendenti\n.*?\n(\| ID .*?)\n\n", fine, re.S)
    assert modello, "F08 il modello dell'handoff non ha la tabella con la colonna ID"

    def prova(lab: Lab) -> None:
        for n in range(1, 10):
            lab.todo("aggiungi", f"Todo numero {n}", "--progetto", "libro")
        f = lab.tmp / "dal-modello.md"
        f.write_text(handoff("## Task Pendenti\n\n" + modello.group(1) + "\n"), encoding="utf-8")
        r = lab.run([BASH, str(repo / "bin" / "handoff-gate.sh"), str(f)])
        assert r.returncode == 0, f"F08 la tabella del modello di /fine non passa il gate: {r.stdout}"
    con_lab(repo, prova)


def test_f09(repo: Path) -> None:
    codice = blocco_prepara(repo, "F09")
    # Dal 12/12/2026 (#7504) l'id della sessione lo legge bin/handoff-nome.py, non più il blocco.
    assert '"handoff-nome.py", "--prenota"' in sorgente_chiusura(repo, "F09"), \
        "F09 /fine rilanciato crea un secondo handoff della stessa sessione"

    def prova(lab: Lab) -> None:
        for cartella in ("bin", "hooks", "shared"):
            shutil.copytree(repo / cartella, lab.home / ".claude" / cartella, ignore=shutil.ignore_patterns("__pycache__"))
        progetto = lab.progetti / "Il Libro"
        progetto.mkdir()
        lab.git(progetto, "init", "-q")
        r = lab.run([BASH, "-c", codice], cwd=progetto, CLAUDE_CODE_SESSION_ID="sess-1")
        m = re.search(r"HANDOFF: (.+)", r.stdout)
        assert r.returncode == 0 and m and Path(m.group(1)).parent == lab.handoffs / "il-libro", f"F09 percorso: {r.stdout} {r.stderr}"
        vecchio = Path(m.group(1)).parent / "HANDOFF_2026-10-14_09-00.md"
        vecchio.write_text("# x\n## Progetto\n- Sessione: sess-1\n", encoding="utf-8")
        r = lab.run([BASH, "-c", codice], cwd=progetto, CLAUDE_CODE_SESSION_ID="sess-1")
        assert f"HANDOFF: {vecchio}" in r.stdout, f"F09 il secondo /fine non ritrova l'handoff della sessione: {r.stdout}"
        r = lab.run([BASH, "-c", codice], cwd=progetto, CLAUDE_CODE_SESSION_ID="sess-2")
        assert f"HANDOFF: {vecchio}" not in r.stdout, "F09 una sessione nuova riscrive l'handoff di un'altra"
    con_lab(repo, prova)


def test_f10(repo: Path) -> None:
    inizio = read(repo / "commands" / "inizio.md")
    # Dal 22/12/2026 (#7750) l'avvio è una chiamata sola, arturo avvio: sync, --tutti, contesto, pull e il resto.
    fase0 = sezione_inizio(repo, "FASE 0")
    # Dal 30/10/2026 gli argomenti passano su stdin (#4291): "$ARGUMENTS" nella riga di comando eseguiva un $(...)
    # scritto nel compito.
    assert "arturo avvio --stdin <<'ARGOMENTI'" in fase0, "F10 /inizio non fa l'avvio in una chiamata, su stdin"
    # Un altro comando sulla riga dell'heredoc ("<<'ARGOMENTI'; echo") lo rifiuta la guardia del worktree (#6505).
    assert any(r.rstrip().endswith("<<'ARGOMENTI'") for r in fase0.splitlines() if "arturo avvio --stdin" in r), \
        "F10 la riga dell'heredoc di /inizio ha un altro comando dopo: nel worktree la guardia la rifiuta"
    assert "[--tutti]" in inizio.split("---", 2)[1], "F10 l'aiuto di /inizio non mostra --tutti"
    codice = blocchi(fase0)[0]

    def prova(lab: Lab) -> None:
        for parte in ("bin", "hooks", "shared"):
            shutil.copytree(str(repo / parte), str(lab.home / ".claude" / parte), dirs_exist_ok=True)
        progetto = lab.progetti / "libro"
        progetto.mkdir()
        lab.git(progetto, "init", "-q")
        lab.todo("aggiungi", "Rileggere il capitolo", "--progetto", "libro", "--chi", "io")
        # Claude Code sostituisce $ARGUMENTS nel testo del comando prima che il modello lo legga.
        r = lab.run([BASH, "-c", codice.replace("$ARGUMENTS", "libro --tutti")], cwd=lab.home)
        assert "PROGETTO libro" in r.stdout and "#1 Rileggere il capitolo" in r.stdout and r.returncode == 0, \
            f"F10 il blocco della FASE 0 non stampa il contesto: {r.stdout} {r.stderr}"
        assert "TUTTI I PROGETTI" in r.stdout and "=== Progetti in" in r.stdout, \
            f"F10 /inizio --tutti non aggiorna i progetti: {r.stdout}"
        trappola = lab.home / "ESEGUITO"
        compito = f'libro -- prova "virgolette" $(touch {trappola.as_posix()}) `touch {trappola.as_posix()}` # fine'
        r = lab.run([BASH, "-c", codice.replace("$ARGUMENTS", compito)], cwd=lab.home)
        assert not trappola.exists() and "PROGETTO libro" in r.stdout and "compito: prova" in r.stdout, \
            f"F10 il compito di /inizio passa dalla shell: {r.stdout[-300:]} {r.stderr[-200:]}"
    con_lab(repo, prova)


def test_f13(repo: Path) -> None:
    fine = testo_fine(repo)
    inizio = read(repo / "commands" / "inizio.md")
    assert all(t in inizio for t in ("## FASE 0", "## FASE 1")), "F13 /inizio non ha le fasi che girano dentro un worktree"
    passo = testo_caso(repo, "fine-worktree.md", "F13")
    dentro = blocchi(fine) + blocchi(passo) + blocchi(inizio)
    rifiutati = [b.strip().splitlines()[0] for b in dentro if '"$HOME' in b or "$(" in b]
    assert dentro and not rifiutati, f"F13 blocchi che in un worktree la guardia di Claude Code rifiuta: {rifiutati}"
    assert "ExitWorktree" in passo and passo.index("ExitWorktree") < passo.index("merge --ff-only"), \
        "F13 /fine fa il merge sul tree principale da dentro il worktree, dove git fuori è vietato"


def test_f14(repo: Path) -> None:
    """Gli altri comandi che possono girare in un worktree scrivono ~/.claude, non "$HOME/.claude" (#3802)."""
    rifiutati = []
    for nome in ("diagnosi", "segnala", "aggiorna", "novita", "setup", "creaskill", "inizio"):  # gli ultimi due dal 23/10 (#3826)
        if not (repo / "commands" / f"{nome}.md").exists():
            continue  # una base vecchia può non avere ancora il comando (/creaskill nasce il 16/10)
        for b in blocchi(testo_inizio(repo) if nome == "inizio" else read(repo / "commands" / f"{nome}.md")):
            if b.startswith('B="$HOME/.claude-backup'):
                continue  # l'installazione gira nel Terminale, ed è uguale a README e landing (LT06)
            rifiutati += [f"{nome}: {r.strip()}" for r in b.splitlines()
                          if ('"$HOME/.claude' in r or '"$HOME"/.claude' in r) and "alias arturo=" not in r]
    assert not rifiutati, f"F14 percorsi che in un worktree la guardia di Claude Code rifiuta: {rifiutati[:5]}"


def test_f16(repo: Path) -> None:
    """In un worktree (segnalazione n. 13, 26/10/2026): /fine riporta nel tree principale i file ignorati
    prima di `git worktree remove`, che li cancella senza avviso; /inizio dice che cicli e variabili
    vanno in uno script, perché la guardia di Claude Code li rifiuta."""
    passo = testo_caso(repo, "fine-worktree.md", "F16")
    comando = re.search(r"`(git status --short --ignored)`", passo)
    assert comando and "worktree remove" in passo and passo.index(comando.group(1)) < passo.index("worktree remove"), \
        "F16 /fine rimuove il worktree senza aver guardato i file ignorati, che la rimozione cancella"
    voce = sezione_inizio(repo, "Altra sessione sul progetto")
    assert "**Worktree.**" in voce, "F16 /inizio non ha la voce del worktree"
    assert "script" in voce and "cicli" in voce, \
        "F16 /inizio non dice che nel worktree cicli e variabili vanno in uno script"

    def prova(lab: Lab) -> None:
        progetto = lab.progetti / "tavole"
        progetto.mkdir()
        lab.git(progetto, "init", "-q", "-b", "main")
        (progetto / ".gitignore").write_text("lavoro/\n", encoding="utf-8")
        lab.git(progetto, "add", "-A")
        lab.git(progetto, "commit", "-q", "-m", "primo")
        albero = progetto / ".claude" / "worktrees" / "prova"
        lab.git(progetto, "worktree", "add", "-q", "-b", "wt-prova", str(albero))
        (albero / "lavoro").mkdir()
        (albero / "lavoro" / "tavola.pdf").write_text("pdf\n", encoding="utf-8")
        r = lab.run(comando.group(1).split(), cwd=albero)
        assert r.returncode == 0 and "!! lavoro/" in r.stdout, \
            f"F16 il comando di /fine non mostra i file ignorati del worktree: {r.stdout} {r.stderr}"
    con_lab(repo, prova)


def test_f17(repo: Path) -> None:
    """Con Arturo come origin un archivio già tracciato esce dal tracciamento (segnalazione n. 14, 26/10/2026):
    la retention ne toglie un handoff e riscrive INDEX.md, e dopo il sync git non ha più modifiche non
    salvate. I file restano su disco come la persona li ha lasciati."""
    serve(repo, "commands/fine.md", "F17")
    blocco = blocco_sync(repo, "F17")
    with tempfile.TemporaryDirectory(prefix="arturo-f17-") as tmp:
        lab = Lab(repo, Path(tmp))
        config = lab.home / ".claude"
        shutil.copytree(str(repo), str(config), ignore=shutil.ignore_patterns(".git", "__pycache__", "worktrees"),
                        dirs_exist_ok=True)
        cartella = config / "data" / "handoffs"
        vecchio = cartella / "libro" / "HANDOFF_2026-10-01_10-00.md"
        vecchio.parent.mkdir(parents=True, exist_ok=True)
        vecchio.write_text("# vecchio\n", encoding="utf-8")
        (cartella / "INDEX.md").write_text("# Indice\n- libro 1/10\n", encoding="utf-8")
        lab.git(config, "init", "-q", "-b", "main")
        lab.git(config, "add", "-A")
        lab.git(config, "add", "data/handoffs")
        lab.git(config, "commit", "-q", "-m", "config")
        # Il blocco riconosce Arturo dall'indirizzo: con Arturo come origin non fa fetch né push.
        lab.git(config, "remote", "add", "origin", "https://github.com/stellakamikaze/arturo.git")
        vecchio.unlink()
        (cartella / "INDEX.md").write_text("# Indice\n- libro 26/10\n", encoding="utf-8")
        finti = Path(tmp) / "finti"
        finti.mkdir()
        (finti / "gh").write_text("#!/bin/sh\necho PUBLIC\n", encoding="utf-8")
        (finti / "gh").chmod(0o755)
        r = lab.run([BASH, "-c", blocco], cwd=lab.home, PATH=f"{finti}{os.pathsep}{os.environ.get('PATH', '')}")
        uscita = (r.stdout + r.stderr)[-400:]
        sporchi = lab.run(["git", "-C", str(config), "status", "--porcelain", "--untracked-files=no"]).stdout
        assert not sporchi.strip(), f"F17 dopo il sync restano modifiche non salvate negli archivi: {sporchi} {uscita}"
        tracciati = lab.run(["git", "-C", str(config), "ls-files", "--", "data/handoffs"]).stdout
        assert not tracciati.strip(), f"F17 gli handoff restano tracciati con Arturo come origin: {tracciati} {uscita}"
        assert not vecchio.exists() and "26/10" in read(cartella / "INDEX.md"), \
            f"F17 il sync ha cambiato gli archivi su disco: {uscita}"


def test_f18(repo: Path) -> None:
    """/inizio e /aggiorna escludono gli archivi della persona come bin/aggiorna-applica.sh (#4021, 27/10/2026):
    un handoff tracciato e modificato non ferma il pull di /inizio e non compare fra le modifiche di /aggiorna."""
    escluso = "':(exclude)data/handoffs' ':(exclude)data/todo' ':(exclude)data/memory'"
    applica = read(repo / "bin" / "aggiorna-applica.sh")
    assert all(f"':(exclude){p}'" in applica for p in ("data/handoffs", "data/todo", "data/memory")), \
        "F18 aggiorna-applica.sh ha cambiato gli archivi esclusi"
    inizio = read(repo / "bin" / "sync-config.sh")  # dal 2/12/2026 il sync di /inizio sta lì (INI-4)
    aggiorna = testo_aggiorna(repo)
    riga_inizio = next(r for r in inizio.splitlines() if "MODIFICATI=$(git -C" in r)
    riga_aggiorna = next(r for r in aggiorna.splitlines() if r.startswith("git status --short"))
    assert escluso in riga_inizio, "F18 /inizio si ferma su un archivio della persona modificato"
    assert escluso in riga_aggiorna, "F18 /aggiorna elenca gli archivi della persona fra le modifiche"


def test_f19(repo: Path) -> None:
    """Un ramo di worktree che /fine non ha riportato (segnalazione n. 20, 27/10/2026): arturo contesto lo
    mostra col numero dei commit e il worktree, /inizio lo mette in cima, /fine controlla il merge prima
    dell'handoff."""
    serve(repo, "bin/contesto.py", "F19")

    def prova(lab: Lab) -> None:
        progetto = lab.progetti / "Il Libro"
        progetto.mkdir()
        lab.git(progetto, "init", "-q", "-b", "main")
        (progetto / "a.md").write_text("a\n", encoding="utf-8")
        lab.git(progetto, "add", "a.md")
        lab.git(progetto, "commit", "-qm", "Primo capitolo")
        copia = lab.home / "copia-della-sessione"
        lab.git(progetto, "worktree", "add", "-q", "-b", "il-libro-20261027-0935", str(copia))
        for n in (1, 2):
            (copia / f"c{n}.md").write_text(f"{n}\n", encoding="utf-8")
            lab.git(copia, "add", f"c{n}.md")
            lab.git(copia, "commit", "-qm", f"Capitolo {n} nel worktree")
        r = lab.arturo("contesto", "Il Libro", cwd=lab.home)
        out = r.stdout
        assert r.returncode == 0, f"F19 exit {r.returncode}: {r.stderr} {out}"
        assert re.search(r"RAMI CON COMMIT CHE NON SONO SU main: 1\n\s+il-libro-20261027-0935 · 2 commit · ultimo \S+ "
                         r"· worktree \S*copia-della-sessione", out), f"F19 il ramo del worktree non riportato è muto: {out}"
        # Gli stessi commit portati con cherry-pick: il ramo non è unito, ma non manca niente. Prima un
        # commit su main: un cherry-pick sullo stesso padre e nello stesso secondo rifà lo stesso commit,
        # e il ramo risulta unito (rosso intermittente del gate, 29/10/2026).
        (progetto / "indice.md").write_text("indice\n", encoding="utf-8")
        lab.git(progetto, "add", "indice.md")
        lab.git(progetto, "commit", "-qm", "Indice")
        for n in (1, 2):
            lab.git(progetto, "cherry-pick", f"il-libro-20261027-0935~{2 - n}")
        out = lab.arturo("contesto", "Il Libro", cwd=lab.home).stdout
        assert "RAMI CON COMMIT" not in out, f"F19 un ramo coi commit già riportati in altra forma resta in elenco: {out}"
        # Il controllo di /fine dice lo stesso: branch --no-merged elenca ancora il ramo, git cherry no.
        assert "il-libro-20261027-0935" in lab.git(progetto, "branch", "--no-merged"), \
            "preparazione: il ramo riportato con cherry-pick risulta già unito"
        piu = [c for c in lab.git(progetto, "cherry", "HEAD", "il-libro-20261027-0935").splitlines() if c.startswith("+")]
        assert not piu, f"F19 git cherry segna commit mancanti su un ramo riportato con cherry-pick: {piu}"
    con_lab(repo, prova)
    fine = testo_caso(repo, "fine-worktree.md", "F19")
    assert "--abort" in sezione_inizio(repo, "Rami non riportati"), "F19 /inizio non dice cosa fare di un ramo non riportato"
    assert "merge --no-edit" in fine, "F19 /fine non prova il merge quando il fast-forward non basta"
    assert re.search(r"cherry (HEAD|<branch principale>)\s+<branch>", fine) and "righe con `+`" in fine, \
        "F19 /fine controlla il ramo con branch --no-merged e non con git cherry, come arturo contesto"


def test_f20(repo: Path) -> None:
    """Il blocco di /inizio che crea un progetto nuovo espande la tilde di PROJECTS_BASE (segnalazione n. 19,
    27/10/2026): con PROJECTS_BASE="~/Progetti" nasceva una cartella chiamata ~ dentro quella corrente."""
    inizio = testo_inizio(repo)
    blocchi = [b for b in re.findall(r"```bash\n(.*?)```", inizio, re.DOTALL) if 'mkdir -p "$BASE/$NOME"' in b]
    assert blocchi, "F20 /inizio non ha il blocco che crea un progetto nuovo"
    blocco = blocchi[0]

    def prova(lab: Lab) -> None:
        script = lab.home / "nuovo.sh"
        script.write_text(blocco.replace("nome-del-progetto", "quaderno"), encoding="utf-8")
        r = lab.run([BASH, str(script)], PROJECTS_BASE="~/Progetti")
        assert r.returncode == 0, f"F20 il blocco esce con {r.returncode}: {r.stderr}"
        assert (lab.home / "Progetti" / "quaderno" / ".git").is_dir(), \
            f"F20 il progetto non nasce in ~/Progetti: {sorted(str(x) for x in lab.home.rglob('quaderno'))}"
        assert not any(x.name == "~" for x in lab.home.rglob("~")), "F20 nasce una cartella chiamata ~"
    con_lab(repo, prova)


def test_f21(repo: Path) -> None:
    """arturo contesto trova la cartella "mio_progetto" anche col nome scritto come slug, "mio-progetto",
    che è la forma di INDEX e handoff (segnalazione n. 21, 27/10/2026)."""
    serve(repo, "bin/contesto.py", "F21")

    def prova(lab: Lab) -> None:
        progetto = lab.progetti / "mio_progetto"
        progetto.mkdir()
        lab.git(progetto, "init", "-q")
        for nome in ("mio-progetto", "mio_progetto"):
            r = lab.arturo("contesto", nome, cwd=lab.home)
            assert r.returncode == 0 and f"cartella: {progetto.resolve()}" in r.stdout, \
                f"F21 {nome} non trova la cartella col trattino basso: {r.returncode} {r.stdout[:300]}"
    con_lab(repo, prova)


def test_f22(repo: Path) -> None:
    """/fine a sessione vuota esce dopo la FASE 1 con la sola coda (proposta n. 29, #4190), e ogni file
    shared/ che /fine fa leggere esiste: un rimando a un file assente toglierebbe un passo senza avviso."""
    fine = testo_fine(repo)
    regola = sorgente_chiusura(repo, "F22")
    for pezzo in ("SESSIONE VUOTA?", "non ha todo nuovi né punti", "non ha aperto un lavoro che riprende nei giorni dopo",
                  "chiusura chiudi --vuota", "Non c\\'era niente da salvare"):
        assert pezzo in regola, f"F22 l'uscita breve non dice {pezzo!r}"
    citati = sorted(set(re.findall(r"~/\.claude/shared/([A-Za-z0-9_.-]+\.md)", fine)))
    citati = sorted({*citati, *re.findall(r'"(fine-[a-z-]+\.md)"', regola)})
    assert {"fine-handoff.md", "fine-worktree.md"} <= set(citati), f"F22 /fine non fa leggere i suoi file shared/: {citati}"
    mancanti = [n for n in citati if not (repo / "shared" / n).is_file()]
    assert not mancanti, f"F22 /fine fa leggere file shared/ che non esistono: {mancanti}"

    def prova(lab: Lab) -> None:
        assert "SESSIONE VUOTA?" in prepara_fine(lab, lab.home, codice="F22"), "F22 una sessione vuota nella home fa tutte le fasi"
        (lab.home / "nota.md").write_text("nota\n", encoding="utf-8")
        with open(lab.home / ".claude" / "projects" / "-prova" / "s-mia.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"timestamp": "2026-10-15T09:01:00.000Z", "cwd": str(lab.home), "message": {"content": [
                {"type": "tool_use", "id": "t1", "name": "Write", "input": {"file_path": str(lab.home / "nota.md")}}]}}) + "\n")
        assert "SESSIONE VUOTA?" not in prepara_fine(lab, lab.home, codice="F22"), "F22 una sessione che ha scritto un file esce subito"
    con_lab(repo, prova)


def test_f23(repo: Path) -> None:
    """I todo di Claude fermi da più di 3 giorni tornano in vista (proposta n. 52, #4769, 4/11/2026)."""
    inizio = testo_inizio(repo)
    for sezione in ("## Con un compito", "## Modo rotazione"):
        assert sezione in inizio, f"F23 /inizio non ha la sezione {sezione!r}"
        corpo = inizio[inizio.index(sezione):].split("\n## ", 1)[0]
        assert "FACCIO IO FERMI" in corpo, f"F23 {sezione!r} di /inizio non dice i todo di Claude fermi"
    import datetime as dt
    oggi = dt.date.today()

    def prova(lab: Lab) -> None:
        progetto = lab.progetti / "libro"
        progetto.mkdir()
        lab.todo("aggiungi", "Vecchio lavoro mio", "--progetto", "libro", "--chi", "io")           # 1 fermo
        lab.todo("aggiungi", "Lavoro con una nota", "--progetto", "libro", "--chi", "io")          # 2 fermo
        lab.todo("aggiungi", "Lavoro toccato oggi", "--progetto", "libro", "--chi", "io")          # 3 mosso
        lab.todo("aggiungi", "Prova a banco della persona", "--progetto", "libro", "--chi", "tu")  # 4 tu
        lab.todo("aggiungi", "Messo in fermo", "--progetto", "libro", "--chi", "io")               # 5 fermo apposta
        lab.todo("aggiungi", "Lavoro di ieri l'altro", "--progetto", "libro", "--chi", "io")       # 6 sotto soglia
        lab.todo("aggiungi", "Aspetta la prova", "--progetto", "libro", "--chi", "io", "--dopo", "4")  # 7 aspetta
        lab.todo("aggiungi", "Lavoro di un altro progetto", "--progetto", "altro", "--chi", "io")  # 8 altro
        lab.todo("aggiungi", "In corso da tanto", "--progetto", "libro", "--chi", "io")            # 9 in corso
        # Ogni evento scritto finora si sposta indietro: 10 giorni, il #6 solo 2. Poi i passi di oggi.
        eventi = []
        for r in lab.todo_file.read_text(encoding="utf-8").splitlines():
            e = json.loads(r)
            giorni = 2 if e.get("id") == 6 else 10
            e["ts"] = (dt.datetime.combine(oggi - dt.timedelta(days=giorni), dt.time(9))
                       .replace(tzinfo=dt.timezone.utc).isoformat())
            eventi.append(json.dumps(e, ensure_ascii=False))
        lab.todo_file.write_text("\n".join(eventi) + "\n", encoding="utf-8")
        lab.todo("nota", "2", "ci ho pensato, niente di fatto")
        lab.todo("modifica", "3", "--priorita", "alta")
        lab.todo("ferma", "5", "aspetta il preventivo")
        lab.todo("inizia", "9")
        r = lab.run([sys.executable, "-B", str(lab.repo / "bin" / "arturo"), "contesto", "libro"],
                    cwd=lab.home, ARTURO_OGGI=oggi.isoformat())
        out = r.stdout
        assert r.returncode == 0, f"F23 exit {r.returncode}: {r.stderr} {out[:300]}"
        assert "FACCIO IO FERMI DA PIÙ DI 3 GIORNI" in out, f"F23 il contesto non elenca i todo di Claude fermi: {out}"
        blocco = out[out.index("FACCIO IO FERMI"):].split("\n\n", 1)[0]
        for atteso in ("#1 Vecchio lavoro mio · fermo da 10 g", "#2 Lavoro con una nota · fermo da 10 g"):
            assert atteso in blocco, f"F23 manca {atteso!r} fra i fermi (una nota non è un passo): {blocco}"
        fuori = [n for n in ("#3 ", "#4 ", "#5 ", "#6 ", "#7 ", "#8 ", "#9 ") if n in blocco]
        assert not fuori, f"F23 fra i fermi ci sono todo mossi, di altri, in fermo o sotto soglia: {fuori} {blocco}"
        assert "(2)" in blocco.splitlines()[0], f"F23 il conteggio dei fermi è sbagliato: {blocco}"
    con_lab(repo, prova)


def test_f24(repo: Path) -> None:
    """Avviso alla terza sessione aperta, con la quota vista dalla barra (proposta n. 54, #4771, 4/11/2026)."""
    # Dal 22/12/2026 (#7750) il conto delle sessioni e la frase li fa arturo avvio: li prova AV04 di
    # test_avvio.py. Qui restano la riga della quota e il silenzio in rotazione.
    serve(repo, "bin/avvio.py", "F24")
    rotazione = sezione_inizio(repo, "Modo rotazione")
    assert "terza sessione" in rotazione, "F24 il modo rotazione non dice che l'avviso della terza sessione tace"
    import datetime as dt
    adesso = dt.datetime.now().timestamp()
    futuro, passato = int(adesso + 3600), int(adesso - 3600)
    ora = dt.datetime.fromtimestamp(futuro).strftime("%H:%M")
    giorno = dt.datetime.fromtimestamp(futuro).strftime("%d/%m %H:%M")
    casi = [
        ("fresca", {"cinque_ore": {"pct": 62, "resets": futuro}, "settimana": {"pct": 40, "resets": futuro}},
         f"quota: 5 ore al 62%, si azzera {ora} · settimana al 40%, si azzera {giorno}"),
        ("5 ore azzerate", {"cinque_ore": {"pct": 90, "resets": passato}, "settimana": {"pct": 40, "resets": futuro}},
         f"quota: settimana al 40%, si azzera {giorno}"),
        ("5 ore assenti", {"cinque_ore": None, "settimana": {"pct": 55, "resets": futuro}},
         f"quota: settimana al 55%, si azzera {giorno}"),
        ("valori finti", {"cinque_ore": {"pct": True, "resets": futuro}, "settimana": {"pct": "40", "resets": futuro}}, None),
        ("senza orario", {"cinque_ore": {"pct": 30}}, None),
        ("rotto", "{non è json", None),
        ("assente", ..., None),
    ]

    def prova(lab: Lab) -> None:
        (lab.progetti / "libro").mkdir()
        cartella = lab.home / ".claude" / "cache" / "statusline"
        cartella.mkdir(parents=True)
        for nome, dati, atteso in casi:
            file = cartella / "quota.json"
            if dati is ...:
                file.unlink(missing_ok=True)
            else:
                file.write_text(dati if isinstance(dati, str) else json.dumps(dati), encoding="utf-8")
            r = lab.run([sys.executable, "-B", str(lab.repo / "bin" / "arturo"), "contesto", "libro"],
                        cwd=lab.home, CLAUDE_CONFIG_DIR=str(lab.home / ".claude"))
            assert r.returncode == 0, f"F24 ({nome}) exit {r.returncode}: {r.stderr} {r.stdout[:300]}"
            righe = [x for x in r.stdout.splitlines() if x.startswith("quota:")]
            if atteso is None:
                assert not righe, f"F24 ({nome}) una quota non valida non deve stampare la riga: {righe}"
            else:
                assert righe == [atteso], f"F24 ({nome}) riga della quota sbagliata: {righe}, attesa {atteso!r}"
    con_lab(repo, prova)


def test_f25(repo: Path) -> None:
    """La sessione senza progetto che continua lascia un handoff breve che /inizio ritrova (proposta n. 23,
    #4071, 4/11/2026). Prima lo slug usciva dalla cartella corrente, cioè la home o la cartella dei progetti,
    e l'uscita breve poteva saltare l'handoff."""
    assert "non ha aperto un lavoro che riprende nei giorni dopo" in sorgente_chiusura(repo, "F25"), \
        "F25 l'uscita breve chiude anche una sessione senza progetto che continua"
    regola = testo_caso(repo, "fine-senza-progetto.md", "F25")
    for pezzo in ("Se il lavoro riprende nei giorni dopo", "non dalla cartella corrente", "arturo chiusura prepara <nome>",
                  "Cartella: nessuna", "## File e materiali", "--progetto <slug>", "/inizio <slug>", "dopo un sì",
                  "arturo contesto <nome>"):
        assert pezzo in regola, f"F25 la regola della sessione senza progetto non nomina {pezzo!r}"
    serve(repo, "bin/contesto.py", "F25")

    def prova(lab: Lab) -> None:
        # Dalla home, senza nome: niente handoff e la regola a video. Col nome del lavoro: l'handoff e l'uscita di
        # quelli vecchi stanno sotto quel nome, non sotto la cartella corrente.
        out = prepara_fine(lab, lab.home, codice="F25")
        assert "PROGETTO nessuno" in out and "\nHANDOFF: " not in out and "# /fine: la sessione senza progetto" in out, \
            f"F25 dalla home /fine sceglie da sé un progetto: {out[:400]}"
        cartella = lab.handoffs / "preventivo-cucina"
        scrivi(lab.handoffs, {f"preventivo-cucina/HANDOFF_2026-10-0{g}_18-00.md": documento("preventivo-cucina") for g in range(1, 7)})
        out = prepara_fine(lab, lab.home, "preventivo-cucina", codice="F25")
        assert f"HANDOFF: {cartella}" in out and "=== IN USCITA" in out and "HANDOFF_2026-10-01_18-00.md" in out, \
            f"F25 l'handoff o la retention prendono lo slug dalla cartella corrente: {out[:900]}"
        shutil.rmtree(cartella)
        scrivi(lab.handoffs, {"preventivo-cucina/HANDOFF_2026-11-04_18-00.md":
                              documento("preventivo-cucina", ripartenza="chiedere il secondo preventivo")})
        r = lab.arturo("contesto", "preventivo-cucina", cwd=lab.home)
        assert r.returncode == 0 and "cartella: nessuna" in r.stdout, \
            f"F25 arturo contesto non ritrova il lavoro senza cartella dal suo handoff: {r.returncode} {r.stdout[:300]}"
        assert "chiedere il secondo preventivo" in r.stdout, f"F25 arturo contesto non stampa la ripartenza: {r.stdout[:400]}"
    con_lab(repo, prova)


def test_f26(repo: Path) -> None:
    script = serve(repo, "bin/sync-progetti.sh", "F26")

    def prova(lab: Lab) -> None:
        radice = lab.tmp / "progetti"
        nudo, monte, locale = lab.tmp / "nudo.git", lab.tmp / "monte", radice / "libro"
        radice.mkdir()
        lab.git(lab.tmp, "init", "-q", "--bare", "-b", "main", str(nudo))
        lab.git(lab.tmp, "clone", "-q", str(nudo), str(monte))
        lab.git(monte, "checkout", "-q", "-B", "main")
        (monte / "f.md").write_text("base\n", encoding="utf-8")
        lab.git(monte, "add", "-A")
        lab.git(monte, "commit", "-qm", "base")
        lab.git(monte, "push", "-q", "origin", "main")
        lab.git(lab.tmp, "clone", "-q", str(nudo), str(locale))
        (monte / "f.md").write_text("remoto\n", encoding="utf-8")
        lab.git(monte, "commit", "-qam", "remoto")
        lab.git(monte, "push", "-q", "origin", "main")
        (locale / "f.md").write_text("locale\n", encoding="utf-8")
        lab.git(locale, "commit", "-qam", "l1")
        r = lab.run(["git", "-C", str(locale), "pull", "-q", "--rebase", "origin", "main"])
        meta = Path(lab.git(locale, "rev-parse", "--git-path", "rebase-merge").strip())
        meta = meta if meta.is_absolute() else locale / meta
        assert r.returncode != 0 and meta.is_dir(), f"preparazione: il rebase non si ferma in conflitto: {r.stderr}"
        (locale / "f.md").write_text("RISOLTO A MANO\n", encoding="utf-8")
        lab.git(locale, "add", "f.md")
        r = lab.run([BASH, str(script), str(radice)])
        testo = read(locale / "f.md")
        stash = lab.git(locale, "stash", "list").strip()
        assert meta.is_dir(), f"F26 sync-progetti annulla un rebase già a metà: {r.stdout[-300:]}"
        assert testo == "RISOLTO A MANO\n" and not stash, f"F26 il file risolto a mano è cambiato: {testo!r} stash {stash!r}"
        assert r.returncode == 1 and "operazione git a metà" in r.stdout, \
            f"F26 il rebase a metà non è detto come errore: {r.returncode} {r.stdout[-300:]}"
    con_lab(repo, prova)


def test_f27(repo: Path) -> None:
    serve(repo, "bin/contesto.py", "F27")

    def prova(lab: Lab) -> None:
        progetto = lab.progetti / "libro"
        progetto.mkdir()
        lab.git(progetto, "init", "-q")
        for testo, compito in (("libro - capitolo tre", "capitolo tre"),
                               ("libro togli il flag --force dallo script", "togli il flag --force dallo script")):
            r = lab.arturo("contesto", testo, cwd=lab.home)
            assert r.returncode == 0 and "PROGETTO libro" in r.stdout and f"compito: {compito}" in r.stdout, \
                f"F27 un trattino nel compito ferma /inizio: {testo!r} -> {r.returncode} {r.stderr.strip()} {r.stdout[:200]}"
        for testo in ("--boh libro", "libro --boh"):
            r = lab.arturo("contesto", testo, cwd=lab.home)
            assert r.returncode == 3 and "opzione sconosciuta" in r.stderr, \
                f"F27 un'opzione sconosciuta non è exit 3: {testo!r} -> {r.returncode} {r.stderr.strip()}"
    con_lab(repo, prova)



def test_f28(repo: Path) -> None:
    """La scheda del progetto (M3 del piano della memoria, 14/11/2026, #5672): /fine la scrive con arturo
    memoria scheda, /inizio la rilegge con arturo contesto anche aperto dalla home, per un progetto fuori
    dalla base dei progetti. Una seconda scrittura non ripete le voci e tiene le righe scritte a mano.
    Memoria spenta: niente scheda, né scritta né stampata. Un segreto non entra."""
    memoria = sezione_fine(repo, "FASE 4 · Memoria")
    for pezzo in ("arturo memoria scheda <slug>", "--cosa", "--decisione", "--errore", "Exit 4", "Senza chiedere"):
        assert pezzo in memoria, f"F28 la memoria di /fine non nomina {pezzo!r}"
    assert "**Memoria applicata**" in sezione_fine(repo, "Chiusura"), "F28 la chiusura di /fine tace la scheda scritta"
    leggero = " ".join(read(serve(repo, "shared/fine-rotazione.md", "F28")).split())
    assert "arturo memoria scheda <slug>" in leggero and "o se manca" in leggero, \
        "F28 il fine leggero salta la scheda anche quando il progetto non ce l'ha"
    inizio = testo_inizio(repo)
    assert "SCHEDA DEL PROGETTO" in inizio, "F28 /inizio non dice di leggere la scheda del progetto"
    serve(repo, "bin/memoria.py", "F28")

    def prova(lab: Lab) -> None:
        cartella = lab.home / "lavori" / "libro"
        cartella.mkdir(parents=True)
        scheda = lab.home / ".claude" / "data" / "memory" / "progetti" / "progetto-libro.md"

        def arturo(*argomenti: str, cwd: Path, **altro) -> subprocess.CompletedProcess:
            e = lab.env(**altro)
            if "ARTURO_MEMORIA" not in altro:
                e.pop("ARTURO_MEMORIA", None)  # vale il default: accesa
            return subprocess.run([sys.executable, "-B", str(lab.repo / "bin" / "arturo"), *argomenti], cwd=str(cwd),
                                  env=e, capture_output=True, text=True, encoding="utf-8", timeout=120)

        r = arturo("memoria", "scheda", "libro", "--decisione", "Il titolo resta Il Libro", cwd=cartella)
        assert r.returncode == 3 and not scheda.exists(), \
            f"F28 la prima scheda senza --cosa: exit {r.returncode} {r.stdout} {r.stderr}"
        r = arturo("memoria", "scheda", "libro", "--cosa", "Il romanzo sul tram 9", "--cartella", str(cartella),
                   "--decisione", "Il titolo resta Il Libro", "--errore", "NON mandare bozze senza note: causa rifiuto",
                   cwd=cartella)
        assert r.returncode == 0 and "scheda creata" in r.stdout and scheda.is_file(), \
            f"F28 /fine non crea la scheda: exit {r.returncode} {r.stdout} {r.stderr}"
        testo = read(scheda)
        for pezzo in ("name: progetto-libro", "type: project", "cartella: ~/lavori/libro", "## Decisioni chiuse",
                      "- Il titolo resta Il Libro", "## Errori da non ripetere"):
            assert pezzo in testo, f"F28 la scheda nuova non ha {pezzo!r}: {testo}"
        scheda.write_text(testo.replace("- Il titolo resta Il Libro", "- Il titolo resta Il Libro\n- SCRITTA-A-MANO"),
                          encoding="utf-8")
        r = arturo("memoria", "scheda", "libro", "--decisione", "il titolo resta il libro",
                   "--decisione", "Tre parti, non quattro", cwd=cartella)
        testo = read(scheda)
        assert r.returncode == 0 and testo.count("itolo resta") == 1 and "- Tre parti, non quattro" in testo \
            and "- SCRITTA-A-MANO" in testo, f"F28 la seconda scrittura ripete voci o perde righe: {r.stdout} {testo}"
        r = arturo("contesto", "libro", cwd=lab.home)
        out = r.stdout
        assert r.returncode == 0 and f"cartella: {cartella.resolve()}" in out, \
            f"F28 /inizio dalla home non trova la cartella scritta nella scheda: exit {r.returncode} {out[:400]}"
        assert "SCHEDA DEL PROGETTO" in out and "Tre parti, non quattro" in out and "NON mandare bozze" in out, \
            f"F28 /inizio non rilegge la scheda: {out[:600]}"
        # Segnalazione n. 116 (#6941): la scheda romanzo scrive la cartella manoscritto, fuori dalla base e
        # senza git. Il progetto si chiama come la scheda: handoff e todo stanno sotto romanzo.
        manoscritto = lab.home / "lavori" / "manoscritto"
        manoscritto.mkdir(parents=True)
        (scheda.parent / "progetto-romanzo.md").write_text(
            "---\nname: progetto-romanzo\ntype: project\ncartella: ~/lavori/manoscritto\n---\n\nIl romanzo.\n",
            encoding="utf-8")
        scrivi(lab.handoffs, {"romanzo/HANDOFF_2026-10-01_10-00.md": documento("romanzo", ripartenza="PP-ROMANZO")})
        lab.todo("aggiungi", "Rileggere il manoscritto", "--progetto", "romanzo", "--chi", "tu")
        r = arturo("contesto", "romanzo", cwd=lab.home)
        out = r.stdout
        assert r.returncode == 0 and out.startswith("PROGETTO romanzo\n") and f"cartella: {manoscritto.resolve()}" in out, \
            f"F28 il progetto trovato dalla scheda non usa lo slug della scheda: exit {r.returncode} {out[:300]}"
        assert "PP-ROMANZO" in out and "Rileggere il manoscritto" in out, \
            f"F28 col progetto trovato dalla scheda /inizio perde handoff o todo: {out[:1200]}"
        # Seconda parte (#6944): dalla cartella manoscritto anche l'apertura, arturo todo e lo slug di /fine
        # danno romanzo, non manoscritto.
        r = arturo("contesto", "--avvio", cwd=manoscritto, ARTURO_OGGI="2026-10-02")
        assert "progetto romanzo" in r.stdout and "PP-ROMANZO" in r.stdout, \
            f"F28 l'apertura nella cartella della scheda non usa lo slug della scheda: {r.stdout[:400]} {r.stderr[-400:]}"
        for argomenti in (("contesto", "--slug"), ("todo", "progetto")):
            r = arturo(*argomenti, cwd=manoscritto)
            assert r.stdout.strip() == "romanzo", \
                f"F28 {' '.join(argomenti)} nella cartella della scheda: {r.stdout!r} {r.stderr[-400:]}"
        r = arturo("todo", "--progetto", ".", cwd=manoscritto)
        assert "Rileggere il manoscritto" in r.stdout, f"F28 arturo todo --progetto . perde i todo: {r.stdout[:400]}"
        r = arturo("contesto", "libro", cwd=lab.home, ARTURO_MEMORIA="0")
        assert "SCHEDA DEL PROGETTO" not in r.stdout, f"F28 a memoria spenta /inizio stampa la scheda: {r.stdout[:300]}"
        prima = read(scheda)
        r = arturo("memoria", "scheda", "libro", "--errore", "altro", cwd=cartella, ARTURO_MEMORIA="0")
        assert r.returncode == 4 and read(scheda) == prima, f"F28 a memoria spenta la scheda si scrive: {r.returncode}"
        r = arturo("memoria", "scheda", "libro", "--errore", "token ghp_" + "a" * 36, cwd=cartella)
        assert r.returncode == 5 and read(scheda) == prima, f"F28 un segreto entra nella scheda: {r.returncode}"
    con_lab(repo, prova)


def test_f29(repo: Path) -> None:
    """Note salvate e annunciate (M5 del piano della memoria, 15/11/2026, #5672)."""
    fase8 = sezione_fine(repo, "FASE 4 · Memoria")
    for pezzo in ("arturo memoria nota --tipo", "La salvi senza chiedere", "6: la nota c'è già"):
        assert pezzo in fase8, f"F29 la memoria di /fine non dice {pezzo!r}"
    assert "<<'NOTA'" not in fase8 and '--testo "' in fase8, "F29 la nota torna a un heredoc, che chiede il permesso (#7589)"
    chiusura_py = sorgente_chiusura(repo, "F29")
    igiene_in = chiusura_py.find('"memoria", "igiene", "--se-dovuta"')
    assert -1 < chiusura_py.find("if not completo:\n        return") < igiene_in, "F29 l'igiene della memoria parte anche nel fine leggero"
    aggiorna = (repo / "commands" / "aggiorna.md").read_text(encoding="utf-8")
    assert "plugin --verifica\n```" in aggiorna, "F29 /aggiorna accoda altro alla verifica, che resta nel sandbox (#7591)"
    chiusura = sezione_fine(repo, "Chiusura")
    for pezzo in ("togli N", "arturo memoria togli N"):
        assert pezzo in chiusura, f"F29 la Chiusura di /fine non dice {pezzo!r}"
    # L'annuncio lo stampa la chiamata che chiude, solo nel fine completo (tests/test_chiusura.py, CH08).
    assert "if completo and codice in" in chiusura_py and '"memoria", "ricordate", "--annuncia"' in chiusura_py, \
        "F29 la chiusura non annuncia le note, o le annuncia nel giro che ruota"
    leggero = " ".join(read(serve(repo, "shared/fine-rotazione.md", "F29")).split())
    assert "le annuncia la prima chiusura che la persona legge" in leggero, "F29 il fine leggero annuncia le note a nessuno"
    serve(repo, "bin/memoria.py", "F29")

    def prova(lab: Lab) -> None:
        def arturo(*argomenti: str) -> subprocess.CompletedProcess:
            e = lab.env()
            e.pop("ARTURO_MEMORIA", None)
            return subprocess.run([sys.executable, "-B", str(lab.repo / "bin" / "arturo"), *argomenti],
                                  cwd=str(lab.home), env=e, capture_output=True, text=True, encoding="utf-8",
                                  timeout=120)

        def gate_idee(slug: str) -> list:
            codice = ("import sys; sys.path.insert(0, sys.argv[1]); import handoff_profilo as h; "
                      "print('\\n'.join(h.idee_senza_nota(sys.argv[2], h.cartelle_memoria())))")
            testo = f"# Handoff\n## Idee\n- le tariffe vanno lette dal listino → memoria [[{slug}]]\n"
            e = lab.env()
            e.pop("ARTURO_MEMORIA", None)
            # Su Windows il figlio scrive in cp1252 senza PYTHONIOENCODING, e la lettura in UTF-8 dà None (#6383).
            e["PYTHONIOENCODING"] = "utf-8"
            r = subprocess.run([sys.executable, "-B", "-c", codice, str(lab.repo / "bin"), testo], env=e,
                               capture_output=True, text=True, encoding="utf-8", timeout=60)
            assert r.returncode == 0, f"F29 il gate delle idee non gira: {r.stderr[-300:]}"
            return [x for x in r.stdout.splitlines() if x.strip()]

        mem = lab.home / ".claude" / "data" / "memory"
        # Giro di rotazione: la nota si salva, l'annuncio non parte.
        r = arturo("memoria", "nota", "--tipo", "feedback", "--nome", "tariffe-dal-listino", "--descrizione",
                   "le tariffe si leggono dal listino", "--testo", "Le tariffe vengono dal listino dell'anno.")
        assert r.returncode == 0 and (mem / "feedback" / "tariffe-dal-listino.md").is_file(), \
            f"F29 la FASE 8 non salva la nota senza chiedere: {r.stdout} {r.stderr}"
        assert not gate_idee("tariffe-dal-listino"), "F29 il gate non accetta un'idea con la nota salvata in sessione"
        # La chiusura che la persona legge: annuncia anche la nota del giro prima.
        arturo("memoria", "nota", "--tipo", "reference", "--nome", "cartella-del-libro", "--descrizione",
               "dove sta la cartella del libro", "--testo", "La cartella è ~/lavori/libro.")
        r = arturo("memoria", "ricordate", "--annuncia")
        assert r.returncode == 0 and "1. le tariffe si leggono dal listino" in r.stdout \
            and "2. dove sta la cartella del libro" in r.stdout, f"F29 la chiusura non annuncia le note: {r.stdout}"
        r = arturo("memoria", "togli", "1")
        assert r.returncode == 0 and (mem / "_archive" / "feedback" / "tariffe-dal-listino.md").is_file() \
            and not (mem / "feedback" / "tariffe-dal-listino.md").exists(), f"F29 togli 1 non archivia: {r.stdout}"
        assert gate_idee("tariffe-dal-listino"), "F29 il gate accetta un'idea la cui nota è stata tolta"
        r = arturo("memoria", "ricordate", "--annuncia")
        assert r.returncode == 3, f"F29 la chiusura dopo ripete l'annuncio: {r.stdout}"
    con_lab(repo, prova)


def test_f30(repo: Path) -> None:
    """Il riporto differito (#4007, 19/11/2026): una sessione che non può uscire dal worktree segna il
    ramo da dentro, e /inizio lo riporta dal tree principale."""
    inizio = testo_inizio(repo)
    passo = testo_caso(repo, "fine-worktree.md", "F30")
    assert "## Riporto differito" in passo, "F30 /fine non dice cosa fare se la sessione non può uscire dal worktree"
    assert "arturo riporto segna <branch>" in passo, "F30 /fine non segna il ramo chiuso da dentro il worktree"
    assert "git config branch" not in passo, \
        "F30 /fine segna il ramo con git config, che la guardia del worktree rifiuta (segnalazione n. 97)"
    assert "git -C" not in passo, "F30 /fine usa git -C, che una sessione nel worktree si vede rifiutare"
    assert passo.index("riporto segna") < passo.index("ExitWorktree") < passo.index("merge --ff-only"), \
        "F30 /fine segna il ramo dopo l'uscita: se l'uscita fallisce, il ramo resta senza segno"
    # Segnalazione n. 139 (9/12/2026): in background, dopo l'uscita Claude Code rifiuta Edit e Write nel
    # tree principale. Le righe del CLAUDE.md vanno nel commit prima dell'uscita, i file si copiano con cp.
    assert "sessione in background" in passo and "prima di uscire" in passo and "con `cp`" in passo, \
        "F30 /fine non dice che in background, fuori dal worktree, Edit e Write sono rifiutati (segnalazione n. 139)"
    assert "chiuso da /fine, da riportare" in inizio and "lo riporti tu" in inizio, \
        "F30 /inizio non riporta da solo il ramo chiuso da /fine"

    def prova(lab: Lab) -> None:
        progetto = lab.progetti / "tavole"
        progetto.mkdir()
        lab.git(progetto, "init", "-q", "-b", "main")
        (progetto / "a.md").write_text("a\n", encoding="utf-8")
        lab.git(progetto, "add", "a.md")
        lab.git(progetto, "commit", "-qm", "primo")
        ramo = "tavole-20261119-1800"
        albero = progetto / ".claude" / "worktrees" / ramo
        lab.git(progetto, "worktree", "add", "-q", "-b", ramo, str(albero))
        (albero / "b.md").write_text("b\n", encoding="utf-8")
        lab.git(albero, "add", "b.md")
        lab.git(albero, "commit", "-qm", "tavola nel worktree")
        out = lab.arturo("contesto", "tavole", cwd=lab.home).stdout
        assert f"{ramo} · 1 commit" in out and "chiuso da /fine" not in out, \
            f"F30 un ramo senza segno risulta chiuso da /fine: {out}"
        # Il segno vecchio in git config (fino al 25/11/2026) si legge ancora.
        lab.git(albero, "config", f"branch.{ramo}.arturo-riporta", "2026-11-19")
        out = lab.arturo("contesto", "tavole", cwd=lab.home).stdout
        assert f"{ramo} · 1 commit" in out and "chiuso da /fine il 2026-11-19" in out, \
            f"F30 arturo contesto non legge più il segno vecchio in git config: {out}"
        lab.git(albero, "config", "--unset", f"branch.{ramo}.arturo-riporta")
        # Il segno e il controllo si fanno da dentro il worktree, senza scrivere niente in git.
        config_prima = (progetto / ".git" / "config").read_text(encoding="utf-8")
        r = lab.arturo("riporto", "segna", ramo, cwd=albero)
        assert r.returncode == 0 and "Segnato" in r.stdout, f"F30 arturo riporto segna non segna: {r.stdout}{r.stderr}"
        assert (progetto / ".git" / "config").read_text(encoding="utf-8") == config_prima, \
            "F30 arturo riporto segna scrive nella config del repository"
        segni = json.loads((lab.home / ".claude" / "data" / "riporti.json").read_text(encoding="utf-8"))
        assert [list(v) for v in segni.values()] == [[ramo]], f"F30 il segno non sta in data/riporti.json: {segni}"
        r = lab.arturo("riporto", "segna", "non-esiste", cwd=albero)
        assert r.returncode == 2, f"F30 arturo riporto segna accetta un ramo che non esiste: {r.stdout}"
        piu = [c for c in lab.git(albero, "cherry", "main", ramo).splitlines() if c.startswith("+")]
        assert len(piu) == 1, f"F30 git cherry dal worktree non vede il commit da riportare: {piu}"
        out = lab.arturo("contesto", "tavole", cwd=lab.home).stdout
        assert re.search(rf"{re.escape(ramo)} · 1 commit · ultimo \S+ · worktree \S+ · chiuso da /fine il {OGGI}, "
                         r"da riportare", out), f"F30 arturo contesto non mostra il ramo chiuso da /fine: {out}"
        assert f"{ramo} · chiuso da /fine il {OGGI}" in lab.arturo("riporto", "elenco", cwd=progetto).stdout, \
            "F30 arturo riporto elenco dal tree principale non vede il segno fatto dal worktree"
        # Un commit dopo il segno lo rende vecchio: il ramo non è più quello chiuso da /fine.
        (albero / "d.md").write_text("d\n", encoding="utf-8")
        lab.git(albero, "add", "d.md")
        lab.git(albero, "commit", "-qm", "dopo il segno")
        out = lab.arturo("contesto", "tavole", cwd=lab.home).stdout
        assert f"{ramo} · 2 commit" in out and "chiuso da /fine" not in out, \
            f"F30 un commit dopo il segno lascia il ramo chiuso da /fine: {out}"
        assert lab.arturo("riporto", "segna", ramo, cwd=albero).returncode == 0
        # Un ramo senza segno che viene prima in ordine alfabetico: il ramo chiuso resta in cima, perché
        # l'elenco si taglia a 15 righe (32 rami in un repository vero, 19/11/2026).
        lab.git(progetto, "checkout", "-q", "-b", "aaa-prova")
        (progetto / "c.md").write_text("c\n", encoding="utf-8")
        lab.git(progetto, "add", "c.md")
        lab.git(progetto, "commit", "-qm", "prova")
        lab.git(progetto, "checkout", "-q", "main")
        out = lab.arturo("contesto", "tavole", cwd=lab.home).stdout
        elenco = out[out.index("RAMI CON COMMIT"):].splitlines()
        assert len(elenco) > 2 and "chiuso da /fine" in elenco[1] and "aaa-prova" in elenco[2], \
            f"F30 il ramo chiuso da /fine non sta in cima all'elenco, che si taglia: {elenco[:3]}"
        lab.git(progetto, "branch", "-D", "aaa-prova")
        # Il riporto di /inizio dal tree principale: merge, rimozione, branch -d, e il segno sparisce.
        lab.git(progetto, "merge", "--ff-only", ramo)
        lab.git(progetto, "worktree", "remove", str(albero))
        lab.git(progetto, "branch", "-d", ramo)
        assert "Nessun ramo segnato" in lab.arturo("riporto", "elenco", cwd=progetto).stdout, \
            "F30 il segno resta valido dopo git branch -d"
        out = lab.arturo("contesto", "tavole", cwd=lab.home).stdout
        assert "RAMI CON COMMIT" not in out, f"F30 il ramo riportato resta in elenco: {out}"
        # Un ramo nuovo con lo stesso nome, col suo commit, non eredita il segno; il segna dopo toglie
        # quello vecchio.
        lab.git(progetto, "checkout", "-q", "-b", ramo)
        (progetto / "e.md").write_text("e\n", encoding="utf-8")
        lab.git(progetto, "add", "e.md")
        lab.git(progetto, "commit", "-qm", "ramo nuovo")
        lab.git(progetto, "checkout", "-q", "main")
        assert "Nessun ramo segnato" in lab.arturo("riporto", "elenco", cwd=progetto).stdout, \
            "F30 un ramo nuovo con lo stesso nome risulta chiuso da /fine"
        out = lab.arturo("contesto", "tavole", cwd=lab.home).stdout
        assert f"{ramo} · 1 commit" in out and "chiuso da /fine" not in out, \
            f"F30 contesto mostra chiuso da /fine un ramo nuovo con lo stesso nome: {out}"
        lab.git(progetto, "branch", "altro")
        assert lab.arturo("riporto", "segna", "altro", cwd=progetto).returncode == 0
        segni = json.loads((lab.home / ".claude" / "data" / "riporti.json").read_text(encoding="utf-8"))
        assert [list(v) for v in segni.values()] == [["altro"]], f"F30 il segna non toglie i segni vecchi: {segni}"
    con_lab(repo, prova)


def test_f31(repo: Path) -> None:
    """Prova e attrezzi per ogni lavoro che torna, e la correzione nella skill (20/11/2026)."""
    assert (repo / "commands" / "creaskill.md").is_file(), "F31 manca commands/creaskill.md"  # base vecchia
    crea = read(repo / "commands" / "creaskill.md")
    for pezzo in ("Cinque domande", "Come capisci che è venuto bene?", "Ti fermi quando lo sai fare da solo",
                  "## Finito quando", "## Attrezzi", "non consegna finché una riga dice no"):
        assert pezzo in crea, f"F31 /creaskill non dice {pezzo!r}"
    assert "uattro domande" not in crea + testo_readme(repo), "F31 restano le quattro domande di /creaskill"
    assert (repo / "shared" / "metodo-casi.md").is_file(), "F31 manca shared/metodo-casi.md"  # base vecchia
    metodo = read(repo / "shared" / "metodo-casi.md")
    verificato = metodo[metodo.index("## Skill e attrezzi"):metodo.index("## Errori e correzioni")]
    for pezzo in ('"Finito quando"', '"Attrezzi"', "Prima di costruirne uno, guarda lì", "/creaskill"):
        assert pezzo in verificato, f"F31 il metodo non dice {pezzo!r}"
    fase8 = sezione_fine(repo, "FASE 4 · Memoria")
    for pezzo in ("~/.claude/skills/<nome>/", "e non in memoria", "scrivila dopo il sì",
                  "Una skill di Arturo non si tocca", "/segnala"):
        assert pezzo in fase8, f"F31 la memoria di /fine non dice {pezzo!r}"


def test_f32(repo: Path) -> None:
    """La skill della correzione nella FASE 8, e la skill modificata che resta fuori da un remote non privato."""
    memoria = sezione_fine(repo, "FASE 4 · Memoria")
    for pezzo in ("[skill: <nome>]", "mentre quella skill era in uso"):
        assert pezzo in memoria, f"F32 la memoria di /fine non dice {pezzo!r}"
    casi = read(serve(repo, "shared/fine-coda-casi.md", "F32"))
    assert "già salvate" in casi and "modificato" in casi, "F32 fine-coda-casi.md non parla delle skill modificate"
    blocco = blocco_sync(repo, "F32")
    assert (repo / "skills" / "todo" / "SKILL.md").is_file(), "F32 manca skills/todo/SKILL.md"

    def sync(visibilita: str) -> tuple:
        with tempfile.TemporaryDirectory(prefix="arturo-f32-") as tmp:
            lab = Lab(repo, Path(tmp))
            config = lab.home / ".claude"
            shutil.copytree(str(repo), str(config), ignore=shutil.ignore_patterns(".git", "__pycache__", "worktrees"),
                            dirs_exist_ok=True)
            (config / "skills" / "lettera-cliente").mkdir()
            (config / "skills" / "lettera-cliente" / "SKILL.md").write_text("Scrivi la lettera.\n", encoding="utf-8")
            remoto = Path(tmp) / "config.git"
            lab.git(Path(tmp), "init", "-q", "--bare", "-b", "main", str(remoto))
            lab.git(config, "init", "-q", "-b", "main")
            lab.git(config, "add", "-A")
            lab.git(config, "commit", "-q", "-m", "config")
            lab.git(config, "remote", "add", "origin", str(remoto))
            lab.git(config, "push", "-q", "origin", "main")
            # La sessione scrive una correzione nella skill della persona e tocca una skill di Arturo.
            with open(config / "skills" / "lettera-cliente" / "SKILL.md", "a", encoding="utf-8") as fh:
                fh.write("Il saluto alla signora Rossi è Gentile.\n")
            with open(config / "skills" / "todo" / "SKILL.md", "a", encoding="utf-8") as fh:
                fh.write("\nRIGA-DI-ARTURO\n")
            finti = Path(tmp) / "finti"
            finti.mkdir()
            (finti / "gh").write_text(f"#!/bin/sh\necho {visibilita}\n", encoding="utf-8")
            (finti / "gh").chmod(0o755)
            r = lab.run([BASH, "-c", blocco], cwd=lab.home, PATH=f"{finti}{os.pathsep}{os.environ.get('PATH', '')}")
            mostra = lambda percorso: lab.run(["git", "-C", str(remoto), "show", f"main:{percorso}"]).stdout
            return (r.stdout + r.stderr, "signora Rossi" in mostra("skills/lettera-cliente/SKILL.md"),
                    "RIGA-DI-ARTURO" in mostra("skills/todo/SKILL.md"))

    uscita, persona, arturo = sync("PUBLIC")
    assert not persona, f"F32 /fine pubblica la skill modificata della persona su un remote pubblico: {uscita[-400:]}"
    assert "SKILL TUE NON SALVATE" in uscita and "skills/lettera-cliente/" in uscita, \
        f"F32 /fine non dice quale skill modificata non ha salvato: {uscita[-400:]}"
    riga = next(x for x in uscita.splitlines() if "SKILL TUE NON SALVATE" in x)
    assert arturo and "skills/todo/" not in riga, \
        f"F32 una skill di Arturo modificata resta fuori dal commit o risulta della persona: {uscita[-400:]}"
    uscita, persona, arturo = sync("PRIVATE")
    assert persona and arturo and "SKILL TUE NON SALVATE" not in uscita, \
        f"F32 /fine non salva le skill modificate verso un remote privato: {uscita[-400:]}"


def test_f33(repo: Path) -> None:
    """Il destino "skill": lo script riusabile di una sessione che ha usato una skill della persona."""
    serve(repo, "commands/fine.md", "F33")
    destini = sezione_fine(repo, "FASE 1")
    for pezzo in ("- **skill**:", "~/.claude/skills/<nome>/", "## Attrezzi"):
        assert pezzo in destini, f"F33 il destino dei file di /fine non dice {pezzo!r}"
    script = serve(repo, "bin/inventario-sessione.py", "F33")

    def prova(lab: Lab) -> None:
        progetto = lab.progetti / "libro"
        progetto.mkdir()
        lab.git(progetto, "init", "-q")
        (progetto / "impagina.py").write_text("print(1)\n", encoding="utf-8")
        fuori = lab.home / "conta-battute.py"
        fuori.write_text("print(2)\n", encoding="utf-8")
        skill = lab.home / ".claude" / "skills" / "lettera-cliente"
        skill.mkdir(parents=True)
        (skill / "modello.py").write_text("print(3)\n", encoding="utf-8")
        (lab.home / ".claude" / "settings.json").write_text("{}\n", encoding="utf-8")
        # Lo scratchpad come lo crea Claude Code (F11): un file che si perde al riavvio.
        base = Path(tempfile.gettempdir()) / "claude" / f"arturo-banco-f33-{os.getpid()}"
        base.mkdir(parents=True)
        (base / "estrai.py").write_text("print(4)\n", encoding="utf-8")
        (base / "appunti.md").write_text("note\n", encoding="utf-8")
        try:
            sid = "sessione-attrezzi"
            cartella = lab.home / ".claude" / "projects" / "libro"
            cartella.mkdir(parents=True)
            scritti = (progetto / "impagina.py", fuori, skill / "modello.py", lab.home / ".claude" / "settings.json",
                       base / "estrai.py", base / "appunti.md")
            righe = [{"timestamp": "2026-11-21T09:00:00.000Z", "cwd": str(progetto), "message": {"content": [
                {"type": "tool_use", "id": f"t{i}", "name": "Write", "input": {"file_path": str(p)}}]}}
                for i, p in enumerate(scritti)]
            (cartella / f"{sid}.jsonl").write_text("\n".join(json.dumps(x) for x in righe) + "\n", encoding="utf-8")
            segno = lab.home / ".claude" / "data" / "correzioni" / f"{sid}.skill"
            segno.parent.mkdir(parents=True)

            def inventario(*altro: str):
                r = lab.run([sys.executable, "-B", str(script), *altro, "--session", sid,
                             "--projects", str(lab.home / ".claude" / "projects"), "--home", str(lab.home)])
                assert r.returncode == 0, f"F33 exit {r.returncode}: {r.stderr}"
                return r.stdout

            def destini() -> tuple:
                inv = json.loads(inventario("--json"))
                return inv, {Path(f["path"]).name: (f["destino"], f["motivo"]) for f in inv["file"]}

            # Senza una skill in uso niente cambia, ma un file dentro una skill non è più escluso.
            inv, d = destini()
            assert not inv.get("skill") and d["conta-battute.py"][0] == "scarto" and d["estrai.py"][0] == "scarto", \
                f"F33 senza skill in uso il codice sciolto non è scarto: {d}"
            assert d.get("modello.py", ("",))[0] == "skill" and "lettera-cliente" in d["modello.py"][1], \
                f"F33 l'inventario esclude o non riconosce un file nella cartella di una skill: {d}"
            assert "settings.json" not in d and inv["esclusi"]["~/.claude"] == 1, \
                f"F33 il resto di ~/.claude non è più escluso: {inv['esclusi']}"
            # Con la skill in uso lo script temporaneo e quello fuori da un repository vanno nella skill.
            segno.write_text("lettera-cliente\n", encoding="utf-8")
            inv, d = destini()
            assert inv.get("skill") == "lettera-cliente", f"F33 l'inventario non legge la skill in uso: {inv.get('skill')!r}"
            for nome in ("conta-battute.py", "estrai.py"):
                assert d[nome][0] == "skill" and "cartella della skill lettera-cliente" in d[nome][1] \
                    and "Attrezzi" in d[nome][1], f"F33 {nome} non va nella cartella della skill: {d[nome]}"
            assert d["impagina.py"][0] == "repo", f"F33 il codice del progetto lascia il repo: {d['impagina.py']}"
            assert d["appunti.md"][0] == "scarto", f"F33 un appunto temporaneo va nella skill: {d['appunti.md']}"
            assert "skill in uso: lettera-cliente" in inventario(), "F33 la tabella non nomina la skill in uso"
            # Un nome che non è il nome di una skill non entra nel motivo stampato.
            segno.write_text("../../etc\n", encoding="utf-8")
            inv, d = destini()
            assert not inv.get("skill") and d["estrai.py"][0] == "scarto", f"F33 un nome di skill non valido passa: {inv.get('skill')!r}"
        finally:
            shutil.rmtree(base, ignore_errors=True)
    con_lab(repo, prova)


def test_f34(repo: Path) -> None:
    """/creaskill su una skill che c'è già: lo stato della skill, e solo la domanda 5 dopo il sì."""
    crea = read(serve(repo, "commands/creaskill.md", "F34"))
    assert "## Se la skill c'è già" in crea and "## Passo 1" in crea, "F34 /creaskill non ha la sezione per la skill che c'è già"
    gia = crea[crea.index("## Se la skill c'è già"):crea.index("## Passo 1")]
    for pezzo in ("bin/skill_sezioni.py\" stato", "`ASSENTE`", "`ARTURO`", "`COMPLETA`", "`MANCA|<sezioni>`",
                  "fai solo la domanda 5", "non toccare il resto del file", "dopo il sì"):
        assert pezzo in gia, f"F34 /creaskill, skill che c'è già, non dice {pezzo!r}"
    assert gia.index("dopo il sì") > gia.index("fai solo la domanda 5"), "F34 la scrittura viene prima della domanda"
    script = serve(repo, "bin/skill_sezioni.py", "F34")
    audit = read(serve(repo, "skills/system-audit/audit.sh", "F34"))
    assert "skill_sezioni.py" in audit, "F34 /system-audit non controlla le skill della persona"
    blocco = audit[audit.index("skill_sezioni.py"):audit.index('echo "=== System Audit ==="')]
    assert "warning " in blocco and not re.search(r"(?m)^\s*ko ", blocco), \
        "F34 una skill senza le sezioni nuove dà un FAIL: una skill vecchia funziona"

    with tempfile.TemporaryDirectory(prefix="arturo-f34-") as tmp:
        orsa = Path(tmp) / "casa" / ".claude"

        def skill(nome: str, corpo: str) -> None:
            (orsa / "skills" / nome).mkdir(parents=True, exist_ok=True)
            (orsa / "skills" / nome / "SKILL.md").write_text(
                f"---\nname: {nome}\ndescription: prova\n---\n# Prova\n\n{corpo}", encoding="utf-8")

        skill("lettera-vecchia", "## Che cosa deve uscire\n\nUna lettera.\n")
        skill("senza-attrezzi", "## Finito quando\n\n- La data c'è?\n")
        skill("lista-vuota", "## Finito quando\n\n## Attrezzi\n")
        skill("conti-nuovi", "## Finito quando\n\n- Il totale torna?\n\n## Attrezzi\n\nNasce vuota.\n")
        env = {**os.environ, "HOME": str(orsa.parent), "USERPROFILE": str(orsa.parent), "CLAUDE_CONFIG_DIR": str(orsa),
               "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}

        def stato(nome: str) -> str:
            r = subprocess.run([sys.executable, str(script), "stato", nome], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", env=env, timeout=60)
            assert r.returncode == 0, f"F34 stato {nome}: exit {r.returncode}: {r.stderr[-300:]}"
            return r.stdout.strip()

        attesi = {"lettera-vecchia": "MANCA|Finito quando, Attrezzi", "senza-attrezzi": "MANCA|Attrezzi",
                  "lista-vuota": "MANCA|Finito quando", "conti-nuovi": "COMPLETA", "skill-che-non-esiste": "ASSENTE",
                  "todo": "ARTURO", "fine": "ARTURO", "../fuori": "ASSENTE"}
        avuti = {nome: stato(nome) for nome in attesi}
        assert avuti == attesi, f"F34 lo stato delle skill è sbagliato: {avuti}"
        # Col clone le skill di Arturo stanno nella cartella della persona: decide l'elenco dei nomi.
        r = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv[1]); import skill_sezioni as s; "
                            "from pathlib import Path; p = Path(sys.argv[2]); "
                            "print(s.stato('todo', p, p), s.stato('fine', p, p), s.conto(p, p)['skill'])",
                            str(script.parent), str(repo)], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env=env, timeout=60)
        assert r.stdout.strip() == "ARTURO ARTURO []", \
            f"F34 col clone una skill di Arturo passa per una skill della persona: {r.stdout!r} {r.stderr[-300:]!r}"


def test_f35(repo: Path) -> None:
    """Un controllo rosso fa rifare solo il pezzo bocciato, con un confine scritto (22/11/2026, #6319)."""
    assert (repo / "shared" / "metodo-casi.md").is_file(), "F35 manca shared/metodo-casi.md"  # base vecchia
    metodo = read(repo / "shared" / "metodo-casi.md")
    errori = metodo[metodo.index("## Errori e correzioni"):metodo.index("## Codice e test")]
    for pezzo in ("rifai solo quel pezzo", "scrivi il confine", "l'atteso contro l'ottenuto",
                  "i file che puoi toccare", "I pezzi verdi restano come sono"):
        assert pezzo in errori, f"F35 il metodo non dice {pezzo!r}"
    assert "correggi solo le righe nominate" in sorgente_chiusura(repo, "F35") \
        and "correggi solo quello e rilancialo" in sezione_fine(repo, "FASE 5"), \
        "F35 il gate dell'handoff fa riscrivere l'handoff intero"
    assert (repo / "shared" / "setup-ritratto.md").is_file(), "F35 manca shared/setup-ritratto.md"
    ritratto = read(repo / "shared" / "setup-ritratto.md")
    assert "Ogni correzione rifà la bozza" not in ritratto and "cambia solo la parte che la persona nomina" in ritratto \
        and "riscrivi solo le righe che corregge" in ritratto, "F35 una correzione di /setup rifà la bozza intera"


def test_f36(repo: Path) -> None:
    script = serve(repo, "bin/sync-progetti.sh", "F36")

    def prova(lab: Lab) -> None:
        radice = lab.tmp / "progetti"
        nudo, monte = lab.tmp / "nudo.git", lab.tmp / "monte"
        radice.mkdir()
        lab.git(lab.tmp, "init", "-q", "--bare", "-b", "main", str(nudo))
        lab.git(lab.tmp, "clone", "-q", str(nudo), str(monte))
        lab.git(monte, "checkout", "-q", "-B", "main")
        (monte / "f.md").write_text("base\n", encoding="utf-8")
        lab.git(monte, "add", "-A")
        lab.git(monte, "commit", "-qm", "base")
        lab.git(monte, "push", "-q", "origin", "main")
        allineato, staccato = radice / "allineato", radice / "staccato"
        for d in (allineato, staccato):
            lab.git(lab.tmp, "clone", "-q", str(nudo), str(d))
            (d / "f.md").write_text("al lavoro\n", encoding="utf-8")
            os.utime(d / "f.md", (946684800, 946684800))
        lab.git(staccato, "checkout", "-q", "--detach")
        r = lab.run([BASH, str(script), str(radice)])
        for d in (allineato, staccato):
            assert read(d / "f.md") == "al lavoro\n" and not lab.git(d, "stash", "list").strip(), \
                f"F36 {d.name}: il file al lavoro è cambiato o è rimasto uno stash"
        assert int((allineato / "f.md").stat().st_mtime) == 946684800, \
            f"F36 un progetto già allineato passa da stash e pop: {r.stdout[-300:]}"
        assert r.returncode == 1 and "staccato ha HEAD staccato" in r.stdout, \
            f"F36 un HEAD staccato non è detto come errore: {r.returncode} {r.stdout[-300:]}"
    con_lab(repo, prova)


def test_f37(repo: Path) -> None:
    parti = testo_fine(repo).split("## Chiusura", 1)
    assert len(parti) == 2, "F37 /fine non ha la sezione Chiusura"
    chiusura = parti[1].split("\n## ", 1)[0]
    assert "```" not in chiusura, "F37 la chiusura di /fine ha ancora un blocco tecnico"
    for pezzo in ("frasi complete", "cosa è salvato e dove", "cosa resta da fare e a chi tocca", "come si riprende"):
        assert pezzo in " ".join(chiusura.split()), f"F37 la chiusura di /fine non chiede {pezzo!r}"
    esempio = " ".join(r[2:] for r in chiusura.splitlines() if r.startswith("> "))
    assert esempio, "F37 la chiusura di /fine non ha un esempio da seguire"
    for pezzo in ("Ho salvato", "Resta da", "Per riprendere scrivi `/inizio"):
        assert pezzo in esempio, f"F37 l'esempio di chiusura non dice {pezzo!r}"
    gergo = re.findall(r"·|\b(?:commit|handoff|gate|validate|retention|push|sync|config)\b", esempio, re.I)
    assert not gergo, f"F37 l'esempio di chiusura usa termini interni: {gergo}"
    assert "Un passo saltato o fallito si dice sempre" in " ".join(chiusura.split()), \
        "F37 la chiusura di /fine può tacere un passo fallito"
    # Gli altri modelli che la persona legge: nessuno torna al registro coi punti in mezzo.
    for nome, vecchio in (("commands/fine.md", "chiuso · sessione vuota"), ("shared/fine-rotazione.md", "ruoto: step"),
                          ("commands/inizio.md", "Ripreso <progetto> ·"),
                          ("output-styles/conciso.md", "ogni aggiornamento\n  sta in una riga")):
        assert vecchio not in read(repo / nome), f"F37 {nome} chiede ancora lo stile da registro: {vecchio!r}"


def test_f38(repo: Path) -> None:
    todo = " ".join(read(repo / "skills" / "todo" / "SKILL.md").split())
    for pezzo in ("Un todo che rimanda a un elenco", "porta le voci nelle note, una per riga",
                  "segnalazione n. 92", "Un todo lasciato a metà riceve con `nota ID` cosa è fatto e cosa resta"):
        assert pezzo in todo, f"F38 la skill todo non fa scrivere le voci di un elenco: manca {pezzo}"
    modello = " ".join(read(repo / "shared" / "fine-handoff.md").split())
    for pezzo in ("**Un elenco si scrive per intero**", "le voci stanno nelle note del todo o in Decisioni",
                  "segnalazione n. 92"):
        assert pezzo in modello, f"F38 il modello dell'handoff non fa scrivere le voci di un elenco: manca {pezzo}"


def test_f39(repo: Path) -> None:
    """L'avvio senza /inizio nomina l'handoff recente e i todo di Claude fermi (segnalazione n. 70, #5599)."""
    avvio = read(repo / "hooks" / "session-start.sh")
    assert 'bin/contesto.py" --avvio' in avvio, "F39 hooks/session-start.sh non lancia arturo contesto --avvio"
    import datetime as dt
    oggi = dt.date.today()

    def prova(lab: Lab) -> None:
        progetto = lab.progetti / "libro"
        progetto.mkdir()
        lab.git(progetto, "init", "-q")
        lab.git(progetto, "commit", "-q", "--allow-empty", "-m", "primo")
        worktree = progetto / ".claude" / "worktrees" / "libro-prova"
        lab.git(progetto, "worktree", "add", "-q", "-b", "prova", str(worktree))
        h = lab.handoffs / "libro"
        h.mkdir()
        nome = f"HANDOFF_{oggi.isoformat()}_09-30.md"
        (h / nome).write_text("# Session Handoff\n\n## Ripartenza\nIl capitolo due è riletto.\n"
                              "Prossimo passo: Claude rilegge il capitolo tre.\n", encoding="utf-8")
        lab.todo("aggiungi", "Vecchio lavoro mio", "--progetto", "libro", "--chi", "io")   # 1 fermo
        lab.todo("aggiungi", "Lavoro della persona", "--progetto", "libro", "--chi", "tu")  # 2 tu
        eventi = []
        for r in lab.todo_file.read_text(encoding="utf-8").splitlines():
            e = json.loads(r)
            e["ts"] = (dt.datetime.combine(oggi - dt.timedelta(days=6), dt.time(9))
                       .replace(tzinfo=dt.timezone.utc).isoformat())
            eventi.append(json.dumps(e, ensure_ascii=False))
        lab.todo_file.write_text("\n".join(eventi) + "\n", encoding="utf-8")

        def avvio(cwd: Path, giorno: dt.date = oggi) -> str:
            r = lab.run([sys.executable, "-B", str(lab.repo / "bin" / "contesto.py"), "--avvio"], cwd=cwd,
                        ARTURO_OGGI=giorno.isoformat())
            assert r.returncode == 0, f"F39 exit {r.returncode}: {r.stderr}"
            return r.stdout

        for cwd in (progetto, worktree):
            out = avvio(cwd)
            assert "PROGETTO: questa cartella è il progetto libro, con un handoff di oggi alle 09:30" in out, \
                f"F39 da {cwd.name} l'avvio non nomina l'handoff di oggi: {out!r}"
            assert nome in out and "Claude rilegge il capitolo tre" in out, f"F39 manca percorso o prossimo passo: {out!r}"
            assert "TODO FERMI: 1 todo di Claude del progetto libro" in out and "#1 Vecchio lavoro mio (6 g)" in out, \
                f"F39 da {cwd.name} l'avvio non nomina il todo di Claude fermo: {out!r}"
            assert "#2 " not in out, f"F39 un todo della persona è finito fra i fermi di Claude: {out!r}"
        dopo = avvio(progetto, oggi + dt.timedelta(days=8))
        assert "PROGETTO:" not in dopo, f"F39 un handoff di 8 giorni fa conta ancora come recente: {dopo!r}"
        lab.todo("fatto", "1")
        assert avvio(progetto, oggi + dt.timedelta(days=8)) == "", "F39 senza handoff recente e senza fermi l'avvio parla"
        for fuori in (lab.home, lab.progetti):
            assert avvio(fuori) == "", f"F39 l'avvio parla da {fuori}, che non è un progetto"
    con_lab(repo, prova)


def test_f40(repo: Path) -> None:
    """I commit dopo l'ultimo handoff contano dall'ora dell'handoff, non dall'ora di adesso (INI-1)."""
    serve(repo, "bin/contesto.py", "F40")

    def prova(lab: Lab) -> None:
        progetto = lab.progetti / "libro"
        progetto.mkdir()
        lab.git(progetto, "init", "-q")
        # L'handoff è delle 10:00. Un commit alle 00:30 sta prima, uno alle 23:59 dopo: con la sola data git
        # prende l'ora di adesso e il secondo resta fuori per quasi tutto il giorno.
        for ora, titolo in (("00:30", "COMMIT-PRIMA"), ("10:30", "COMMIT-DOPO"), ("23:59", "COMMIT-SERA")):
            data = f"2026-10-29T{ora}:00"
            r = lab.run(["git", "-C", str(progetto), "commit", "-q", "--allow-empty", "-m", titolo],
                        GIT_AUTHOR_DATE=data, GIT_COMMITTER_DATE=data)
            assert r.returncode == 0, f"preparazione: commit {titolo}: {r.stderr}"
        scrivi(lab.handoffs, {"libro/HANDOFF_2026-10-29_10-00.md": documento("libro", ripartenza="PP-LIBRO")})
        r = lab.arturo("contesto", "libro", cwd=lab.home)
        out = r.stdout
        assert r.returncode == 0, f"F40 exit {r.returncode}: {r.stderr} {out[:300]}"
        assert "commit dopo l'ultimo handoff (2026-10-29 10:00): 2" in out, \
            f"F40 il conteggio non parte dall'ora dell'handoff: {out[out.find('GIT'):][:400]}"
        assert "COMMIT-DOPO" in out and "COMMIT-SERA" in out and "COMMIT-PRIMA" not in out, \
            f"F40 commit sbagliati dopo l'handoff: {out[out.find('GIT'):][:400]}"
    con_lab(repo, prova)


def test_f41(repo: Path) -> None:
    """L'uscita breve a sessione vuota vale anche dentro un progetto senza commit della sessione (FIN-4)."""
    serve(repo, "bin/chiusura.py", "F41")

    def prova(lab: Lab) -> None:
        progetto = lab.progetti / "libro"
        progetto.mkdir()
        lab.git(progetto, "init", "-q", "-b", "main")
        r = lab.run(["git", "-C", str(progetto), "commit", "-q", "--allow-empty", "-m", "primo"], GIT_COMMITTER_DATE="2026-10-01T09:00:00")
        assert r.returncode == 0, f"preparazione: {r.stderr}"
        scrivi(lab.handoffs, {"libro/HANDOFF_2026-10-02_10-00.md": documento("libro")})
        assert "SESSIONE VUOTA?" in prepara_fine(lab, progetto, codice="F41"), "F41 dentro un progetto l'uscita breve non vale mai"
        lab.git(progetto, "commit", "-q", "--allow-empty", "-m", "capitolo due")
        assert "SESSIONE VUOTA?" not in prepara_fine(lab, progetto, codice="F41"), \
            "F41 l'uscita breve vale anche con un commit dopo l'ultimo handoff"
        (progetto / "bozza.md").write_text("bozza\n", encoding="utf-8")
        lab.run(["git", "-C", str(progetto), "reset", "-q", "HEAD~1"])
        assert "SESSIONE VUOTA?" not in prepara_fine(lab, progetto, codice="F41"), "F41 l'uscita breve lascia fuori un file da salvare"
    con_lab(repo, prova)


def test_f42(repo: Path) -> None:
    """Il controllo dei marcatori di conflitto di /fine (FIN-5): un titolo sottolineato passa, un conflitto no."""
    serve(repo, "bin/chiusura.py", "F42")

    def prova(lab: Lab) -> None:
        progetto = lab.progetti / "libro"
        progetto.mkdir()
        lab.git(progetto, "init", "-q")
        (progetto / "capitolo.md").write_text("Capitolo uno\n=======\n\nIl testo.\n", encoding="utf-8")
        out = prepara_fine(lab, progetto, codice="F42")
        assert "capitolo.md" in out and "MARCATORI" not in out, f"F42 un titolo sottolineato con ======= ferma il commit: {out[:600]!r}"
        (progetto / "nota.txt").write_text("<<<<<<< HEAD\na\n=======\nb\n>>>>>>> altro\n", encoding="utf-8")
        lab.git(progetto, "add", "nota.txt")
        out = prepara_fine(lab, progetto, codice="F42")
        assert "MARCATORI DI CONFLITTO in nota.txt: risolvi prima del commit" in out, f"F42 un conflitto vero non ferma il commit: {out[:600]!r}"
    con_lab(repo, prova)


def test_f43(repo: Path) -> None:
    """Rotazione: niente prompt-master in /inizio, description di /fine giusta (rilievi n. 19 e 20)."""
    inizio = " ".join(testo_inizio(repo).split())
    assert "## Modo rotazione" in inizio, "F43 /inizio non ha il Modo rotazione"
    rotazione = inizio[inizio.index("## Modo rotazione"):].split(" ## ", 1)[0]
    assert "`prompt-master` in rotazione non si carica" in rotazione, \
        "F43 il Modo rotazione di /inizio carica ancora prompt-master"
    assert "si carica come in ogni sessione nuova" not in rotazione, \
        "F43 il Modo rotazione di /inizio carica ancora prompt-master come in ogni sessione"
    skill = " ".join(read(repo / "skills" / "prompt-master" / "SKILL.md").split())
    assert "La rotazione automatica non passa dal brief" in skill, "F43 la skill prompt-master non esclude la rotazione"
    fine = testo_fine(repo)
    descrizione = fine.split("\n---", 1)[0]
    assert "a ogni passo chiuso" not in descrizione and "dopo l'avviso CONTEXT WARNING" in descrizione, \
        f"F43 la description di /fine non lega --rotazione all'avviso del contesto: {descrizione!r}"
    readme = " ".join(testo_readme(repo).split())
    assert "`skills/arturo/hooks/rotazione/`" in readme, "F43 il README non descrive il mod rotazione"
    voce = readme[readme.index("`skills/arturo/hooks/rotazione/`"):][:900]
    assert "soglia della rotazione" in voce and "Il salvataggio invece parte a ogni compito finito" not in voce, \
        "F43 il README dice ancora che la rotazione parte a ogni compito chiuso"
    mod = read(repo / "skills" / "arturo" / "hooks" / "register.tsx")
    assert "da soli a ogni passo chiuso" not in mod, "F43 il commento del mod dice ancora 'a ogni passo chiuso'"


def test_f44(repo: Path) -> None:
    """Il Modo rotazione fuori da commands/fine.md, letto solo con --rotazione (rilievo n. 56)."""
    fine = testo_fine(repo)
    peso = len(fine.encode("utf-8"))
    assert peso < 30000, f"F44 commands/fine.md pesa {peso} byte, oltre il tetto di 30 KB dell'audit"
    assert "Aggiungi `--rotazione`" in fine, "F44 /fine non dice di passare --rotazione alla prima chiamata"
    assert "**Fasi del fine leggero:**" not in fine, "F44 commands/fine.md tiene ancora una copia del Modo rotazione"
    corpo = read(serve(repo, "shared/fine-rotazione.md", "F44"))
    for pezzo in ("**Fasi del fine leggero:**", "**Poi la rotazione.**", "mcp__arturo__ruota", "aggiornamenti riapri"):
        assert pezzo in corpo, f"F44 shared/fine-rotazione.md non dice {pezzo!r}"

    def prova(lab: Lab) -> None:
        progetto = lab.progetti / "libro"
        progetto.mkdir()
        # Il fine completo di oggi c'è già: dalle 18 la rotazione resta leggera (tests/test_chiusura.py, CH05).
        scrivi(lab.handoffs, {"libro/.ultimo-fine-completo": time.strftime("%Y-%m-%d")})
        for argomenti, atteso, vietato in (((), "# /fine completo", "# /fine leggero"), (("--rotazione",), "# /fine leggero", "# /fine completo")):
            out = prepara_fine(lab, progetto, *argomenti, codice="F44")
            assert f"\n{atteso}" in out and f"\n{vietato}" not in out, f"F44 con {argomenti} /fine non stampa solo {atteso!r}: {out[-300:]!r}"
    con_lab(repo, prova)


def test_f45(repo: Path) -> None:
    """Il salvataggio automatico di un'altra sessione non diventa l'handoff di questa (rilievo n. 27)."""
    codice = blocco_prepara(repo, "F45")
    chiusura = sorgente_chiusura(repo, "F45")
    assert '"fine-assorbi.py", "--handoff"' in chiusura and '"--verso", str(f)' in chiusura, \
        "F45 l'handoff non lo assorbe bin/fine-assorbi.py, in un passo solo (#7504)"
    assert "Quel file resta com'è" in chiusura, "F45 /fine non distingue il salvataggio suo da quello di un'altra sessione"
    script = serve(repo, "bin/fine-assorbi.py", "F45")
    import time as _time

    def prova(lab: Lab) -> None:
        cl = lab.home / ".claude"
        for cartella in ("bin", "hooks", "shared"):
            shutil.copytree(repo / cartella, cl / cartella, ignore=shutil.ignore_patterns("__pycache__"))
        hdir = lab.handoffs / "libro"
        hdir.mkdir()
        progetto = lab.progetti / "libro"
        progetto.mkdir()
        lab.git(progetto, "init", "-q")
        trascrizioni = cl / "projects" / "-libro"
        trascrizioni.mkdir(parents=True)
        ora = _time.time()

        def sessione(sid: str, inizio: float) -> None:
            iso = _time.strftime("%Y-%m-%dT%H:%M:%S.000Z", _time.gmtime(inizio))
            (trascrizioni / f"{sid}.jsonl").write_text(
                json.dumps({"type": "user", "timestamp": iso, "message": {"content": "riprendi"}}) + "\n",
                encoding="utf-8")

        def automatico(nome: str, sid: str, quando: float, progetto: str = "libro") -> Path:
            f = hdir / nome
            f.write_text(f"# Session Handoff\n## Progetto\n- Nome: {progetto} / Status: salvato in automatico\n"
                         f"- Sessione: {sid}\n- Salvato: in automatico\n## Ripartenza\nx\n", encoding="utf-8")
            os.utime(f, (quando, quando))
            return f

        def decide(f: Path, sid: str) -> subprocess.CompletedProcess:
            return lab.run([sys.executable, "-B", str(script), "--handoff", str(f), "--slug", "libro",
                            "--sessione", sid, "--projects", str(cl / "projects")])

        sessione("s-mia", ora - 600)
        casi = [("della sessione chiusa prima", automatico("HANDOFF_2026-12-01_09-00.md", "s-prima", ora - 3600), "s-mia", 0),
                ("della stessa sessione", automatico("HANDOFF_2026-12-01_09-01.md", "s-mia", ora - 60), "s-mia", 0),
                ("scritto a sessione aperta", automatico("HANDOFF_2026-12-01_09-02.md", "s-altra", ora - 60), "s-mia", 1),
                ("di un altro progetto", automatico("HANDOFF_2026-12-01_09-03.md", "s-prima", ora - 3600, "saggio"),
                 "s-mia", 1),
                ("senza trascrizione", automatico("HANDOFF_2026-12-01_09-04.md", "s-prima", ora - 3600), "s-ignota", 1)]
        for nome, f, sid, atteso in casi:
            r = decide(f, sid)
            parola = "ASSORBI:" if atteso == 0 else "SOLO LETTURA:"
            assert r.returncode == atteso and r.stdout.startswith(parola), \
                f"F45 salvataggio {nome}: rc {r.returncode}, atteso {atteso}: {r.stdout!r} {r.stderr[-200:]!r}"
        normale = hdir / "HANDOFF_2026-12-01_08-00.md"
        normale.write_text("# Session Handoff\n- Sessione: s-prima\n", encoding="utf-8")
        assert decide(normale, "s-mia").returncode == 2, "F45 un handoff scritto da /fine risulta un salvataggio"

        # --verso (#7504): lo spostamento riesce a una sessione sola, e il file porta l'id nuovo e quello vecchio.
        def sposta(f: Path, sid: str, verso: Path) -> subprocess.CompletedProcess:
            return lab.run([sys.executable, "-B", str(script), "--handoff", str(f), "--slug", "libro", "--sessione", sid,
                            "--projects", str(cl / "projects"), "--verso", str(verso)])
        sessione("s-due", ora - 500)
        conteso = automatico("HANDOFF_2026-12-01_09-10.md", "s-prima", ora - 3600)
        mio, suo = hdir / "HANDOFF_2026-12-01_09-20.md", hdir / "HANDOFF_2026-12-01_09-21.md"
        r = sposta(conteso, "s-mia", mio)
        assert r.returncode == 0 and r.stdout.startswith("ASSORBITO:") and mio.exists() and not conteso.exists(), \
            f"F45 --verso non sposta il salvataggio: rc {r.returncode} {r.stdout!r} {r.stderr[-200:]!r}"
        righe = mio.read_text(encoding="utf-8").splitlines()
        assert "- Sessione: s-mia" in righe and "- Assorbito da /fine, era della sessione s-prima" in righe \
            and "- Sessione: s-prima" not in righe and "- Salvato: in automatico" in righe, \
            f"F45 il salvataggio assorbito non dice di chi è e di chi era: {righe!r}"
        r = sposta(conteso, "s-due", suo)
        assert r.returncode != 0 and "ASSORBITO:" not in r.stdout and not suo.exists(), \
            f"F45 due sessioni assorbono lo stesso salvataggio: {r.stdout!r}"
        pieno = automatico("HANDOFF_2026-12-01_09-11.md", "s-prima", ora - 3600)
        prima = mio.read_text(encoding="utf-8")
        r = sposta(pieno, "s-mia", mio)
        assert r.returncode == 1 and pieno.exists() and mio.read_text(encoding="utf-8") == prima, \
            f"F45 --verso sovrascrive un handoff che esiste: {r.stdout!r}"
        for f in hdir.glob("HANDOFF_*.md"):
            f.unlink()
        # Il blocco di /fine: l'ultimo salvataggio è di una sessione parallela, quindi solo lettura.
        automatico("HANDOFF_2026-12-01_09-05.md", "s-altra", ora - 60)
        r = lab.run([BASH, "-c", codice], cwd=progetto, CLAUDE_CODE_SESSION_ID="s-mia")
        assert "SOLO LETTURA:" in r.stdout and "Quel file resta com'è" in r.stdout and "ASSORBI" not in r.stdout, \
            f"F45 il blocco di /fine propone di assorbire il salvataggio di un'altra sessione: {r.stdout!r} {r.stderr!r}"
        automatico("HANDOFF_2026-12-01_09-06.md", "s-mia", ora - 60)
        r = lab.run([BASH, "-c", codice], cwd=progetto, CLAUDE_CODE_SESSION_ID="s-mia")
        assert "HANDOFF:" in r.stdout and "HANDOFF_2026-12-01_09-06.md" in r.stdout, \
            f"F45 il blocco di /fine non ritrova il salvataggio della sessione: {r.stdout!r}"
        # Il blocco con un salvataggio da assorbire: il file della riga HANDOFF: è già il salvataggio.
        for f in hdir.iterdir():
            f.unlink()
        vecchio = automatico("HANDOFF_2026-12-01_09-07.md", "s-prima", ora - 3600)
        r = lab.run([BASH, "-c", codice], cwd=progetto, CLAUDE_CODE_SESSION_ID="s-mia")
        rimasti = list(hdir.glob("HANDOFF_*.md"))
        assert "ASSORBITO:" in r.stdout and not vecchio.exists() and len(rimasti) == 1 \
            and rimasti[0].name in r.stdout.partition("\nHANDOFF: ")[2].partition("\n")[0], \
            f"F45 il blocco di /fine non assorbe il salvataggio della sessione di prima: {r.stdout!r} {r.stderr[-300:]!r}"
    con_lab(repo, prova)


def test_f46(repo: Path) -> None:
    """Con CLAUDE_CONFIG_DIR l'inventario trova la trascrizione lì (rilievo n. 35)."""
    script = serve(repo, "bin/inventario-sessione.py", "F46")
    with tempfile.TemporaryDirectory() as d:
        casa, config = Path(d) / "casa", Path(d) / "config"
        cartella = config / "projects" / "p"
        cartella.mkdir(parents=True)
        casa.mkdir()
        riga = {"timestamp": "2026-12-04T09:00:00.000Z", "cwd": str(casa), "message": {"content": [
            {"type": "tool_use", "id": "t1", "name": "Write", "input": {"file_path": str(casa / "nota.txt")}}]}}
        (cartella / "s-config.jsonl").write_text(json.dumps(riga) + "\n", encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if k not in ("ARTURO_RADICE", "CLAUDE_CODE_SESSION_ID")}
        env.update(HOME=str(casa), USERPROFILE=str(casa), CLAUDE_CONFIG_DIR=str(config))
        r = subprocess.run([sys.executable, "-B", str(script), "--session", "s-config", "--json"], cwd=str(casa),
                           capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=60)
        assert r.returncode == 0, f"F46 con CLAUDE_CONFIG_DIR l'inventario non trova la trascrizione: {r.stderr!r}"


def test_f47(repo: Path) -> None:
    """/fine sotto i 20 KB, con le parti di un caso solo in shared/ (revisione del 4/12/2026, mossa 5)."""
    fine = testo_fine(repo)
    peso = len(fine.encode("utf-8"))
    assert peso < 9000, f"F47 il testo di /fine pesa {peso} byte, oltre i 9.000: un caso raro lo stampa bin/chiusura.py"
    script = sorgente_chiusura(repo, "F47")
    # Ogni parte spostata: il file che la tiene, il punto di /fine o di bin/chiusura.py che la fa leggere, un pezzo del corpo
    # che non deve più stare in fine.md, e i pezzi che il file deve dire.
    parti = (
        ("fine-senza-progetto.md", 'casi.append("fine-senza-progetto.md")',
         "Scegli un nome di due o tre parole", ("arturo chiusura prepara <nome>", "Cartella: nessuna", "dopo un sì")),
        ("fine-scoperta.md", 'casi.append("fine-scoperta.md")',
         "scoperta rispondi <ID> si", ("riga `Forma:`", "/creaskill", "scoperta rispondi <ID> no")),
        ("fine-coda-casi.md", 'testo_di("fine-coda-casi.md")', "**rc=8**",
         ("**rc=1**", "**rc=4**", "**rc=5**", "**rc=6**", "**rc=3**", "**rc=7**", "**rc=8**", "**rc=9**",
          "Operation not permitted")),
        ("fine-handoff.md", "Gli altri casi: `~/.claude/shared/fine-handoff.md`", "Lavoraci",
         ("## Le regole dei todo", "`tu`, `decidi` o `io`", "parole sue", "--titolo-atteso", "--dopo ID")),
    )
    for nome, rimando, vecchio, pezzi in parti:
        corpo = read(serve(repo, f"shared/{nome}", "F47"))
        assert rimando in script or rimando in fine, f"F47 /fine non fa leggere shared/{nome} nel suo caso: manca {rimando!r}"
        assert vecchio not in fine, f"F47 commands/fine.md tiene ancora una copia di shared/{nome}: {vecchio!r}"
        for pezzo in pezzi:
            assert pezzo in corpo, f"F47 shared/{nome} non dice {pezzo!r}"


def test_f48(repo: Path) -> None:
    """Due /fine nello stesso minuto non scrivono lo stesso handoff (segnalazione n. 122, #7162)."""
    codice = blocco_prepara(repo, "F48")
    chiusura = sorgente_chiusura(repo, "F48")
    assert '"handoff-nome.py", "--prenota"' in chiusura, "F48 /fine calcola il nome dell'handoff senza guardare i file che ci sono"
    assert "leggilo con Read, poi riscrivilo" in chiusura, "F48 /fine non fa leggere l'handoff che esiste già prima del Write (#7230)"
    serve(repo, "bin/handoff-nome.py", "F48")

    def prova(lab: Lab) -> None:
        cl = lab.home / ".claude"
        for cartella in ("bin", "hooks", "shared"):
            shutil.copytree(repo / cartella, cl / cartella, ignore=shutil.ignore_patterns("__pycache__"))
        hdir = lab.handoffs / "libro"
        hdir.mkdir()
        progetto = lab.progetti / "libro"
        progetto.mkdir()
        lab.git(progetto, "init", "-q")
        adesso = time.time()
        altri = [hdir / time.strftime("HANDOFF_%Y-%m-%d_%H-%M.md", time.localtime(adesso + 60 * m)) for m in range(3)]
        for f in altri:
            f.write_text("# Session Handoff\n- Sessione: s-altra\n## Ripartenza\nprima\n", encoding="utf-8")
        r = lab.run([BASH, "-c", codice], cwd=progetto, CLAUDE_CODE_SESSION_ID="s-mia")
        m = re.search(r"HANDOFF: (.+)", r.stdout)
        assert m, f"F48 il blocco di /fine non stampa l'handoff: {r.stdout!r} {r.stderr[-300:]!r}"
        scelto = Path(m.group(1))
        assert os.path.samefile(scelto.parent, hdir) and re.fullmatch(r"HANDOFF_\d{4}-\d{2}-\d{2}_\d{2}-\d{2}\.md", scelto.name), \
            f"F48 nome dell'handoff fuori formato: {scelto}"
        assert scelto.name not in {f.name for f in altri} and not scelto.exists(), \
            f"F48 /fine sceglie l'handoff di un'altra sessione dello stesso minuto: {scelto.name}"
        mio = hdir / "HANDOFF_2026-12-01_09-00.md"
        mio.write_text("# Session Handoff\n- Sessione: s-mia\n", encoding="utf-8")
        r = lab.run([BASH, "-c", codice], cwd=progetto, CLAUDE_CODE_SESSION_ID="s-mia")
        m = re.search(r"HANDOFF: (.+)", r.stdout)
        assert m and Path(m.group(1)).exists() and os.path.samefile(m.group(1), mio) and "leggilo con Read" in r.stdout, \
            f"F48 un /fine rilanciato non riprende il suo handoff: {r.stdout!r}"

        # La prenotazione (#7504): il file nasce minuti dopo il nome, e fino ad allora il minuto risultava libero.
        vuota = lab.handoffs / "saggio"
        vuota.mkdir()

        def prenota(sid: str) -> str:
            r = lab.run([sys.executable, "-B", str(cl / "bin" / "handoff-nome.py"), "--prenota", str(vuota),
                         "--sessione", sid])
            assert r.returncode == 0 and r.stdout.strip(), f"F48 --prenota non dà un nome: {r.stdout!r} {r.stderr[-300:]!r}"
            return r.stdout.strip()
        uno, due = prenota("s-uno"), prenota("s-due")
        assert uno != due, f"F48 due sessioni prenotano lo stesso handoff, non ancora scritto: {uno}"
        assert prenota("s-uno") == uno, "F48 la stessa sessione non riprende il nome che si è prenotata"
        segni = sorted(p.name for p in vuota.iterdir())
        assert segni == sorted(f".{n}.lock" for n in (uno, due)), f"F48 prenotazioni inattese: {segni}"
        # Un /fine mai finito non tiene il nome per sempre, e un handoff scritto libera il suo segno.
        ieri = time.time() - 25 * 3600
        os.utime(vuota / f".{uno}.lock", (ieri, ieri))
        (vuota / due).write_text("# Session Handoff\n- Sessione: s-due\n", encoding="utf-8")
        tre = prenota("s-tre")
        assert tre != due and not (vuota / f".{due}.lock").exists(), f"F48 il segno di un handoff già scritto resta: {tre}"
        if (vuota / f".{uno}.lock").exists():  # lo stesso minuto, ripreso da s-tre
            assert (vuota / f".{uno}.lock").read_text(encoding="utf-8").strip() == "s-tre", \
                "F48 una prenotazione di ieri tiene ancora il nome"
    con_lab(repo, prova)


def test_f49(repo: Path) -> None:
    """Con CLAUDE_CONFIG_DIR l'handoff nasce nella config attiva, dove fine-coda e retention lo cercano (n. 136)."""
    serve(repo, "bin/chiusura.py", "F49")

    def prova(lab: Lab) -> None:
        config = lab.tmp / "altra config"
        progetto = lab.progetti / "libro"
        progetto.mkdir()
        lab.git(progetto, "init", "-q")
        out = prepara_fine(lab, progetto, codice="F49", CLAUDE_CONFIG_DIR=str(config))
        m = re.search(r"HANDOFF: (.+)", out)
        assert m, f"F49 /fine non stampa l'handoff: {out[:600]!r}"
        stampato = m.group(1).strip()
        hdir = config / "data" / "handoffs" / "libro"
        assert hdir.is_dir() and os.path.samefile(Path(stampato).parent, hdir), \
            f"F49 con CLAUDE_CONFIG_DIR l'handoff nasce fuori dalla config attiva: {stampato}"
        Path(stampato).write_text("# Session Handoff\n- Sessione: s-mia\n## Ripartenza\nprima\n", encoding="utf-8")
        # fine-coda trova l'handoff della sessione nella stessa config: la funzione che usa senza --handoff.
        sonda = ("import importlib.util, sys\n"
                 f"s = importlib.util.spec_from_file_location('fc', {str(repo / 'bin' / 'fine-coda.py')!r})\n"
                 "m = importlib.util.module_from_spec(s); s.loader.exec_module(m)\n"
                 "print('TROVATO', m.handoff_della_sessione())\n")
        r = lab.run([sys.executable, "-B", "-c", sonda], CLAUDE_CODE_SESSION_ID="s-mia", CLAUDE_CONFIG_DIR=str(config))
        trovato = re.search(r"TROVATO (.+)", r.stdout)
        assert trovato and trovato.group(1).strip() != "None" and os.path.samefile(trovato.group(1).strip(), stampato), \
            f"F49 fine-coda non trova l'handoff della sessione: {r.stdout!r} {r.stderr[-300:]!r}"
        r = lab.run([sys.executable, "-B", str(repo / "bin" / "handoff-retention.py"), "libro"],
                    CLAUDE_CONFIG_DIR=str(config))
        assert r.returncode == 0 and "RETENTION libro" in r.stdout and "FILONE" in r.stdout, \
            f"F49 la retention non lavora nella config attiva: {r.stdout!r} {r.stderr[-300:]!r}"
        assert not (lab.handoffs / "libro").exists(), "F49 l'handoff finisce anche in ~/.claude"
    con_lab(repo, prova)


def test_f50(repo: Path) -> None:
    """La rotazione riscrive solo l'handoff di oggi del suo filo, mai quello di un altro filone (#7503)."""
    corpo = read(serve(repo, "shared/fine-rotazione.md", "F50"))
    voce = " ".join(corpo[corpo.index("**Un handoff per giornata"):].split("\n- **", 1)[0].split())
    assert "nel file della riga `HANDOFF:`" in voce and '"fine-assorbi.py", "--rotazione"' in sorgente_chiusura(repo, "F50") \
        and '`--filone "<nome>"` in rotazione' in piatto_fine(repo), \
        f"F50 la rotazione sceglie ancora a occhio l'handoff da riscrivere: {voce!r}"
    script = serve(repo, "bin/fine-assorbi.py", "F50")
    import time as _time

    def prova(lab: Lab) -> None:
        hdir = lab.handoffs / "libro"
        hdir.mkdir()
        trascrizioni = lab.home / ".claude" / "projects" / "-libro"
        trascrizioni.mkdir(parents=True)
        ora, oggi = _time.time(), _time.strftime("%Y-%m-%d")
        iso = _time.strftime("%Y-%m-%dT%H:%M:%S.000Z", _time.gmtime(ora - 600))
        (trascrizioni / "s-mia.jsonl").write_text(
            json.dumps({"type": "user", "timestamp": iso, "message": {"content": "riprendi"}}) + "\n", encoding="utf-8")

        def rotazione(ora_nome: str, sid: str, quando: float, filone: str = "", giorno: str = oggi) -> Path:
            f = hdir / f"HANDOFF_{giorno}_{ora_nome}.md"
            f.write_text("# Session Handoff\n## Progetto\n- Nome: libro / Status: in progress\n"
                         + (f"- Filone: {filone}\n" if filone else "")
                         + f"- Sessione: {sid}\n- Rotazione: {giorno}\n## Ripartenza\nx\n", encoding="utf-8")
            os.utime(f, (quando, quando))
            return f

        def decide(sid: str = "s-mia", filone: str = "") -> str:
            r = lab.run([sys.executable, "-B", str(script), "--rotazione", "--slug", "libro", "--filone", filone,
                         "--sessione", sid, "--cartella", str(hdir), "--projects", str(trascrizioni.parent)])
            assert r.returncode == 0, f"F50 rc {r.returncode}: {r.stdout!r} {r.stderr[-300:]!r}"
            return r.stdout.strip()

        assert decide(filone="Copertina").startswith("NUOVO"), "F50 senza handoff di oggi"
        copertina = rotazione("09-00", "s-prima", ora - 3600, "Copertina")
        rotazione("09-30", "s-terza", ora - 3000, "Indice dei nomi")
        rotazione("08-00", "s-ieri", ora - 90000, "Stampa", "2026-01-01")
        assert decide(filone="libro/copertina") == f"RISCRIVI: {copertina}", \
            f"F50 lo stesso filone scritto in altro modo: {decide(filone='libro/copertina')!r}"
        for filone, perche in (("Note dell'editor", "un filone diverso"), ("", "nessun filone, e quelli di oggi lo hanno"),
                               ("Stampa", "la rotazione di un altro giorno")):
            assert decide(filone=filone).startswith("NUOVO"), f"F50 {perche}: riscrive {decide(filone=filone)!r}"
        # Lo stesso filone in una sessione parallela: l'handoff nato mentre questa era aperta non è suo.
        rotazione("10-00", "s-parallela", ora - 60, "Copertina")
        assert decide(filone="Copertina").startswith("NUOVO"), "F50 riscrive l'handoff di una sessione parallela"
        mio = rotazione("10-05", "s-mia", ora - 30, "Copertina")
        assert decide(filone="Copertina") == f"RISCRIVI: {mio}", "F50 non ritrova l'handoff di questa sessione"
        assert decide(sid="s-ignota", filone="Copertina").startswith("NUOVO"), "F50 senza trascrizione riscrive"
        mio.unlink()
        senza = rotazione("11-00", "s-prima", ora - 3600)
        assert decide() == f"RISCRIVI: {senza}", "F50 un progetto senza filoni non riusa il suo handoff di oggi"
    con_lab(repo, prova)


def test_f51(repo: Path) -> None:
    """I salvataggi automatici non spingono fuori l'ultimo handoff scritto con /fine (#7503)."""
    script = serve(repo, "bin/handoff-retention.py", "F51")
    with tempfile.TemporaryDirectory(prefix="arturo-retention-") as tmp:
        radice = Path(tmp)
        auto = documento("libro").replace("Status: in progress\n", "Status: x\n- Salvato: in automatico\n", 1)
        assert "- Salvato: in automatico" in auto.splitlines(), "F51 il documento di prova non ha la marca"
        file = {f"libro/HANDOFF_2026-12-{g:02d}_10-00.md": documento("libro", vicolo="VICOLO") for g in (1, 2)}
        file.update({f"libro/HANDOFF_2026-12-{g:02d}_10-00.md": auto for g in range(3, 9)})
        scrivi(radice, file)
        r = subprocess.run([sys.executable, "-B", str(script), "libro", "--radice", str(radice), "--elenco",
                            str(radice / "elenco.txt")], capture_output=True, text=True, encoding="utf-8", timeout=60)
        escono = [x.split()[3] for x in r.stdout.splitlines() if x.startswith("=== IN USCITA")]
        assert escono == ["libro/HANDOFF_2026-12-03_10-00.md", "libro/HANDOFF_2026-12-01_10-00.md"], \
            f"F51 in uscita {escono}: l'ultimo handoff di /fine è quello del 2/12 {r.stderr[-200:]!r}"
        assert "8 file, tengo 6, escono 2" in r.stdout, f"F51 il conto: {r.stdout[:200]!r}"


def test_f52(repo: Path) -> None:
    """Un progetto solo per cartella (#7523, S01, S02 e P07)."""
    testo = read(serve(repo, "bin/contesto.py", "F52"))
    assert "def progetto_di(" in testo, "F52 non c'è la regola sola del progetto della cartella"

    def prova(lab: Lab) -> None:
        def arturo(*argomenti: str, cwd: Path) -> str:
            e = lab.env()
            e.pop("ARTURO_MEMORIA", None)
            r = subprocess.run([sys.executable, "-B", str(lab.repo / "bin" / "arturo"), *argomenti], cwd=str(cwd), env=e,
                               capture_output=True, text=True, encoding="utf-8", timeout=120)
            return r.stdout.strip()

        def tutti(cwd: Path) -> list:
            return [arturo("contesto", cwd=cwd).splitlines()[0], arturo("contesto", "--slug", cwd=cwd),
                    arturo("todo", "progetto", cwd=cwd)]

        cartelle = {}
        for nome in ("libro", "rivista"):
            cartelle[nome] = lab.progetti / nome / "bozze"
            cartelle[nome].mkdir(parents=True)
        scrivi(lab.handoffs, {"libro/HANDOFF_2026-10-01_10-00.md": documento("libro", ripartenza="PP-LIBRO")})
        arturo("todo", "aggiungi", "Correggere il capitolo", cwd=cartelle["libro"])
        for nome, cwd in cartelle.items():
            visti = tutti(cwd)
            assert visti == [f"PROGETTO {nome}", nome, nome], f"F52 da {nome}/bozze: {visti}"
        assert "PP-LIBRO" in arturo("contesto", cwd=cartelle["libro"]), "F52 da libro/bozze manca la ripartenza"
        altro = arturo("contesto", cwd=cartelle["rivista"])
        assert "PP-LIBRO" not in altro and "Correggere il capitolo" not in altro, f"F52 la rivista legge il libro: {altro[:400]}"

        # Fuori dalla base: la scheda nomina una cartella, l'omonima di un altro lavoro non è quel progetto.
        schede = lab.home / ".claude" / "data" / "memory" / "progetti"
        schede.mkdir(parents=True)
        for nome in ("mostra", "fiera"):
            (lab.home / "lavori" / nome / "testi" / "sala uno").mkdir(parents=True)
        (schede / "progetto-testi.md").write_text(
            "---\nname: progetto-testi\ntype: project\ncartella: ~/lavori/mostra/testi\n---\n\nI testi.\n", encoding="utf-8")
        visti = tutti(lab.home / "lavori" / "mostra" / "testi" / "sala uno")
        assert visti == ["PROGETTO testi", "testi", "testi"], f"F52 sotto la cartella della scheda: {visti}"
        visti = arturo("contesto", "--slug", cwd=lab.home / "lavori" / "fiera" / "testi")
        assert visti == "fiera-testi", f"F52 una cartella omonima prende il progetto di un'altra: {visti!r}"

        # Un progetto che vive solo nella scheda o in un todo si apre col nome che la persona scrive.
        arturo("progetti", "nuovo", "La casa sul lago", "--cosa", "Un romanzo", cwd=lab.home)
        (schede / "progetto-ponte.md").write_text(
            "---\nname: progetto-ponte\ntype: project\ntitolo: Il ponte di ferro\n---\n\nUn saggio.\n", encoding="utf-8")
        arturo("todo", "aggiungi", "Rileggere il programma", "--progetto", "festival", cwd=lab.home)
        for scritto, atteso, compito in (
                ("La casa sul lago", "la-casa-sul-lago", ""),
                ("Il ponte di ferro rivedi la scaletta", "ponte", "rivedi la scaletta"),
                ("festival prepara il programma di sabato", "festival", "prepara il programma di sabato")):
            righe = arturo("contesto", scritto, cwd=lab.home).splitlines()
            assert righe[0] == f"PROGETTO {atteso}", f"F52 /inizio {scritto}: {righe[:2]}"
            assert not compito or f"compito: {compito}" in righe, f"F52 il compito di {scritto!r}: {righe[:6]}"
    con_lab(repo, prova)


def test_f53(repo: Path) -> None:
    """/inizio cerca la prova che un todo sia già fatto, e chiude solo con una prova certa (#7533)."""
    inizio = sezione_inizio(repo, "FASE 1")
    assert "**È già fatto?**" in inizio, "F53 /inizio presenta i todo senza cercare se sono già fatti"
    punto = inizio[inizio.index("**È già fatto?**"):]
    punto = " ".join(punto[:punto.index("\n2. ")].split())
    certa, _, resto = punto.partition("**Prova parziale**")
    parziale, _, manca = resto.partition("**Fonte che manca**")
    for parte, testo, pezzi in (
            ("prova certa", certa, ("Il numero del todo citato nel commit non basta", "La sola data nuova non basta",
                                    "nello stesso thread", "Una bozza non è un invio", "todo fatto ID --stdin")),
            ("prova parziale", parziale, ("il todo resta aperto", "Forse già fatto: <la prova>", "**5 fatto**")),
            ("fonte che manca", manca, ("nessuna chiusura",))):
        for pezzo in pezzi:
            assert pezzo in testo, f"F53 {parte}: manca {pezzo!r}"
    assert "todo fatto" not in parziale + manca, "F53 /inizio chiude un todo senza una prova certa"
    risposta = read(repo / "shared" / "inizio-risposta.md")
    assert '"5 fatto"' in risposta and "arturo todo fatto ID`: lo dice la persona" in risposta, \
        "F53 la risposta \"5 fatto\" non chiude il todo"


def test_f54(repo: Path) -> None:
    """Un progetto col punto nel nome è uno solo, in lettura e in scrittura (segnalazione n. 152, #7519)."""
    testo = read(serve(repo, "bin/contesto.py", "F54"))
    assert "def cartella_handoff(" in testo, "F54 non c'è la regola sola della cartella degli handoff"

    def prova(lab: Lab) -> None:
        def arturo(*argomenti: str, cwd: Path = lab.home) -> str:
            e = lab.env()
            e.pop("ARTURO_MEMORIA", None)
            r = subprocess.run([sys.executable, "-B", str(lab.repo / "bin" / "arturo"), *argomenti], cwd=str(cwd), env=e,
                               capture_output=True, text=True, encoding="utf-8", timeout=120)
            return (r.stdout + r.stderr).strip()

        cartella = lab.progetti / "abc-12.34"
        cartella.mkdir(parents=True)
        scrivi(lab.handoffs, {"abc-12.34/HANDOFF_2026-10-01_10-00.md": documento("abc-12.34", ripartenza="PP-PUNTO")})
        arturo("todo", "aggiungi", "Misurare la sala", "--progetto", "abc-12.34", "--chi", "tu")
        arturo("todo", "stato", "Misure da rifare", "--progetto", "abc-12.34")
        # Le righe scritte prima della correzione hanno il punto: si rileggono sotto lo stesso progetto.
        archivi = [f for f in (lab.todo_file, lab.todo_file.with_name("progetti.jsonl")) if f.is_file()]
        assert len(archivi) == 2, f"F54 gli archivi dei todo: {archivi}"
        for f in archivi:
            f.write_text(read(f).replace('"abc-12-34"', '"abc-12.34"'), encoding="utf-8")
            assert '"abc-12.34"' in read(f), f"F54 {f.name} non ha la riga col nome vecchio"

        for scritto, cwd in (("abc-12.34", lab.home), ("abc-12-34", lab.home), ("", cartella)):
            out = arturo("contesto", *([scritto] if scritto else []), cwd=cwd)
            assert out.startswith("PROGETTO abc-12-34\n") and "PP-PUNTO" in out and "Misurare la sala" in out, \
                f"F54 /inizio {scritto or 'dalla cartella'} perde handoff o todo: {out[:900]}"
        for nome in ("abc-12.34", "abc-12-34"):
            assert "Misurare la sala" in arturo("todo", "--progetto", nome), f"F54 arturo todo --progetto {nome} è vuoto"
            assert "Misure da rifare" in arturo("todo", "stato", "--progetto", nome), f"F54 la riga di stato di {nome}"

        # /fine chiede la cartella a --slug: quella che c'è, non una gemella. Senza handoff resta lo slug.
        visto = arturo("contesto", "--slug", cwd=cartella)
        assert visto == "abc-12.34", f"F54 /fine scriverebbe in una cartella nuova: {visto!r}"
        (lab.progetti / "xyz-9.8").mkdir()
        visto = arturo("contesto", "--slug", cwd=lab.progetti / "xyz-9.8")
        assert visto == "xyz-9-8", f"F54 lo slug di un progetto nuovo: {visto!r}"

        # Un /fine di prima ha già aperto la gemella: si leggono tutte e due, e la ripartenza è la più recente.
        scrivi(lab.handoffs, {"abc-12-34/HANDOFF_2026-10-03_10-00.md": documento("abc-12-34", ripartenza="PP-GEMELLA")})
        out = arturo("contesto", "abc-12.34")
        assert "PP-GEMELLA" in out and "HANDOFF_2026-10-01_10-00.md" in out, f"F54 con due cartelle ne legge una: {out[:900]}"

        # La scheda che nomina la cartella col punto, con un altro nome.
        schede = lab.home / ".claude" / "data" / "memory" / "progetti"
        schede.mkdir(parents=True, exist_ok=True)
        (lab.home / "lavori" / "def-5.6").mkdir(parents=True)
        (schede / "progetto-teatro.md").write_text(
            "---\nname: progetto-teatro\ntype: project\ncartella: ~/lavori/def-5.6\n---\n\nIl teatro.\n", encoding="utf-8")
        out = arturo("contesto", "def-5.6")
        assert out.startswith("PROGETTO teatro\n"), f"F54 la cartella col punto non porta alla sua scheda: {out[:300]}"

        # La rinomina porta via tutte e due le cartelle.
        cartella.rmdir()
        out = arturo("progetti", "rinomina", "abc-12.34", "sala")
        restano = sorted(p.name for p in lab.handoffs.iterdir() if p.is_dir() and p.name.startswith("abc"))
        arrivati = sorted(p.name for p in (lab.handoffs / "sala").glob("HANDOFF_*.md"))
        assert not restano and len(arrivati) == 2, f"F54 la rinomina lascia {restano}, porta {arrivati}: {out[-500:]}"
        assert "Misurare la sala" in arturo("todo", "--progetto", "sala"), "F54 la rinomina perde il todo"
    con_lab(repo, prova)


def test_f56(repo: Path) -> None:
    """Il fine leggero in un testo solo (#7608)."""
    fine = read(serve(repo, "commands/fine.md", "F56"))
    leggero = read(serve(repo, "shared/fine-rotazione.md", "F56"))
    caricati = {"commands/fine.md", "shared/fine-rotazione.md"}
    peso = sum(len(read(repo / f).encode("utf-8")) for f in caricati)
    assert peso < 10000, f"F56 un giro della rotazione carica {peso} byte, oltre i 10000"
    assert "## FASE 1" not in fine, "F56 lo smistatore di /fine porta ancora le fasi"
    # Dal 22/12/2026 (#7750) una parte la fa bin/chiusura.py: il resto lo dice il testo del fine leggero.
    script = sorgente_chiusura(repo, "F56")
    for pezzo in ('"inventario-sessione.py"', '"--mode", "quick"', '"todo", "--progetto", slug', '"fine-assorbi.py", "--rotazione"',
                  '"handoff-nome.py", "--prenota"', '"handoff-gate.sh"', "Nessun task pendente", '"fine-coda.py", "--avvisi"',
                  '" --leggero"', '"fine-coda-casi.md"', '"fine-worktree.md"', '"fine-senza-progetto.md"', 'testo_di("fine-rotazione.md")'):
        assert pezzo in script, f"F56 bin/chiusura.py non fa più {pezzo!r}"
    for pezzo in ("Ogni file dell'INVENTARIO", "VALIDATE", "git show --stat", "`.env`", "arturo todo aggiungi", "`HANDOFF:`",
                  "arturo memoria scheda", "arturo memoria nota", "`PER CHIUDERE`", "mcp__arturo__ruota"):
        assert pezzo in " ".join(leggero.split()), f"F56 il fine leggero non dice {pezzo!r}"
    assert "fine-handoff.md" not in leggero, "F56 il fine leggero fa ancora leggere il modello lungo"
    modello = leggero.split("```markdown\n", 1)[1].split("```", 1)[0]
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / ".claude" / "data" / "handoffs" / "libro" / "HANDOFF_2026-12-16_10-00.md"  # altrove si rifiuta (#8042)
        f.parent.mkdir(parents=True)
        testo = modello.replace("<le righe di INTESTAZIONE>", "- Nome: libro / Branch: main / Status: in progress")
        f.write_text(re.sub(r"<[^>\n]*>", "compilato", testo), encoding="utf-8")
        # Una casa vuota: il profilo della persona (colonne sue) non entra nella prova.
        casa = {k: x for k, x in os.environ.items() if k != "CLAUDE_CONFIG_DIR"}
        casa.update(HOME=tmp, USERPROFILE=tmp, ARTURO_TODO=str(Path(tmp) / "eventi.jsonl"), ARTURO_TELEMETRIA="0")
        subprocess.run([sys.executable, "-B", str(repo / "bin" / "arturo"), "todo", "aggiungi", "Rileggere il capitolo tre",
                        "--progetto", "libro", "--chi", "io"], env=casa, capture_output=True, check=True)
        r = subprocess.run([sys.executable, "-B", str(repo / "bin" / "arturo"), "chiusura", "chiudi", str(f), "--leggero"], env=casa,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        scritto = f.read_text(encoding="utf-8")
        assert "| #1 | libro | media | Rileggere il capitolo tre |" in scritto, f"F56 la chiusura non aggiunge la tabella dei todo: {scritto[-400:]!r}"
        assert "GATE HANDOFF: rosso" not in r.stdout and "rc della coda:" in r.stdout, \
            f"F56 il modello del fine leggero non passa il gate: {r.stdout[-400:]!r} {r.stderr[-200:]!r}"


def test_f55(repo: Path) -> None:
    """cp e mv di una cartella: il nome nuovo è il suo posto, la cartella che c'era la riceve dentro (#7502)."""
    script = serve(repo, "bin/inventario-sessione.py", "F55")

    def prova(lab: Lab) -> None:
        base = lab.progetti / "sala"
        base.mkdir(parents=True)
        cartella = lab.home / ".claude" / "projects" / "sala"
        cartella.mkdir(parents=True)

        # Ogni caso: comandi (eseguiti davvero), percorsi attesi fra i vivi, fra gli spariti, preparazione.
        casi = {
            "mv-nuova": (["mkdir -p dest", "mv orig/sotto dest/sotto"], {"dest/sotto"}, {"orig/sotto"}),
            "cp-nuova": (["cp -Rp orig/sotto build"], {"build"}, set()),
            "cp-rifatta": (["mkdir build", "rm -rf build && cp -R orig/sotto build"], {"build"}, set()),
            "cp-contenuto": (["mkdir build", "cp -R orig/sotto/. build"], {"build"}, set()),
            "mv-esistente": (["mv orig/sotto gia"], {"gia/sotto"}, {"orig/sotto"}),
            "mkdir-e-tolta": (["mkdir fuori", "cp -R orig/sotto fuori", "rm -rf fuori/sotto"], set(), {"fuori/sotto"}),
            "esistente-e-tolta": (["cp -R orig/sotto gia", "rm -rf gia/sotto"], set(), {"gia/sotto"}),
            "esistente-e-spostata": (["mv orig/sotto gia", "mv gia/sotto altrove"], {"altrove"},
                                     {"orig/sotto", "gia/sotto"}),
            "file-e-tolto": (["cp orig/LEGGIMI gia", "rm gia/LEGGIMI"], set(), {"gia/LEGGIMI"}),
        }
        for nome, (comandi, vivi, spariti) in casi.items():
            qui = base / nome
            (qui / "orig" / "sotto").mkdir(parents=True)
            (qui / "gia").mkdir()
            (qui / "orig" / "sotto" / "a.txt").write_text("a\n", encoding="utf-8")
            (qui / "orig" / "LEGGIMI").write_text("b\n", encoding="utf-8")
            righe = []
            for i, c in enumerate(comandi):
                r = lab.run([BASH, "-c", c], cwd=qui)
                assert r.returncode == 0, f"F55 {nome}: {c!r} non gira: {r.stderr}"
                righe.append({"timestamp": f"2026-12-15T09:00:0{i}.000Z", "cwd": str(qui), "message": {"content": [
                    {"type": "tool_use", "id": f"t{i}", "name": "Bash", "input": {"command": c}}]}})
            (cartella / f"s-{nome}.jsonl").write_text("\n".join(json.dumps(x) for x in righe) + "\n", encoding="utf-8")
            r = lab.run([sys.executable, "-B", str(script), "--json", "--session", f"s-{nome}",
                         "--projects", str(lab.home / ".claude" / "projects"), "--home", str(lab.home)])
            assert r.returncode == 0, f"F55 {nome}: exit {r.returncode}: {r.stderr}"
            inv = json.loads(r.stdout)
            visti = [{Path(os.path.relpath(f["path"], qui)).as_posix() for f in inv[k]} for k in ("file", "spariti")]
            assert visti == [vivi, spariti], f"F55 {nome}: vivi e spariti {visti}, attesi {[vivi, spariti]}"
            note = {Path(os.path.relpath(f["path"], qui)).as_posix(): f["nota"] for f in inv["spariti"]}
            if "orig/sotto" in note:
                arrivo = "dest/sotto" if nome == "mv-nuova" else "gia/sotto"
                assert note["orig/sotto"].endswith(str(Path(arrivo))), f"F55 {nome}: la nota dice {note}"
    con_lab(repo, prova)


def test_f57(repo: Path) -> None:
    inizio = testo_inizio(repo)
    assert "## Modo rotazione" in inizio, "F57 /inizio non ha il Modo rotazione"
    rotazione = " ".join(inizio[inizio.index("## Modo rotazione"):].split("\n## ", 1)[0].split())
    for pezzo in ("le sue richieste di prima non sono perse", "segnalazione n. 159", "Una frase sola",
                  "quali sono fatte e quali restano", "Non scrivere il percorso di un file"):
        assert pezzo in rotazione, f"F57 dopo la rotazione /inizio non dice che fine hanno fatto le richieste: manca {pezzo!r}"


def test_f58(repo: Path) -> None:
    # "Riprendiamo" al primo messaggio fa aprire /inizio (#7643). A metà lavoro, o su un testo, no.
    inject = repo / "hooks" / "inject-now.py"

    def avviso(frase: str, righe: str = "") -> bool:
        with tempfile.TemporaryDirectory() as d:
            t = Path(d) / "t.jsonl"
            t.write_text(righe, encoding="utf-8")
            r = subprocess.run([sys.executable, str(inject)], capture_output=True, text=True, encoding="utf-8", timeout=120,
                               input=json.dumps({"prompt": frase, "transcript_path": str(t), "session_id": "f58", "cwd": d}))
            return "APERTURA:" in r.stdout
    for frase in ("riprendiamo", "Da dove ripartiamo?", "continuiamo col festival", "dove eravamo rimasti?"):
        assert avviso(frase), f"F58 al primo messaggio {frase!r} non apre /inizio"
    assert not avviso("riprendiamo", '{"type":"assistant"}\n'), "F58 a metà lavoro \"riprendiamo\" apre /inizio"
    for frase in ("riprendiamo la frase 'il mare' e accorciala", "scrivi una lista", "/inizio festival"):
        assert not avviso(frase), f"F58 {frase!r} apre /inizio"


def test_f59(repo: Path) -> None:
    """Una modifica al CLAUDE.md è una sola e costa un sì solo (#7934)."""
    def testo(nome: str) -> str:
        return " ".join(read(serve(repo, nome, "F59")).split())
    finestra = "non chiederlo prima in chat"
    for nome, pezzi in (
            ("shared/setup-secondo-tempo.md", ("in una modifica sola e mai dalla shell", "un Edit solo", "ne vedrà una")),
            ("shared/inizio-risposta.md", ("con un Edit solo", finestra)),
            ("shared/fine-completo.md", ("Se a chiudere è la persona, una trappola va anche nel suo `CLAUDE.md`", "con un Edit solo")),
            ("shared/fine-opzionali.md", ("con un Edit solo e mai dalla shell", finestra, "Se a chiudere non è la persona")),
            ("shared/fine-retention.md", ("con un Edit solo", "Se a chiudere non è la persona va nella scheda")),
            ("commands/diagnosi.md", ("con un Edit solo, mai dalla shell", finestra, "il `CLAUDE.md` si corregge una volta sola"))):
        corpo = testo(nome)
        for pezzo in pezzi:
            assert pezzo in corpo, f"F59 {nome}: manca {pezzo!r}"
    assert "l'unica che chiede il sì" not in testo("shared/fine-completo.md"), "F59 /fine dice che chiede un sì solo per il CLAUDE.md personale"


TESTS = {"F01": test_f01, "F02": test_f02, "F03": test_f03, "F04": test_f04, "F05": test_f05,
         "F06": test_f06, "F07": test_f07, "F08": test_f08, "F09": test_f09, "F10": test_f10,
         "F11": test_f11, "F12": test_f12, "F13": test_f13, "F14": test_f14, "F15": test_f15,
         "F16": test_f16, "F17": test_f17, "F18": test_f18,
         "F19": test_f19, "F20": test_f20, "F21": test_f21, "F22": test_f22, "F23": test_f23,
         "F24": test_f24, "F25": test_f25, "F26": test_f26, "F27": test_f27, "F28": test_f28,
         "F29": test_f29, "F30": test_f30, "F31": test_f31, "F32": test_f32,
         "F33": test_f33, "F34": test_f34, "F35": test_f35, "F36": test_f36, "F37": test_f37,
         "F38": test_f38, "F39": test_f39, "F40": test_f40, "F41": test_f41, "F42": test_f42,
         "F43": test_f43, "F44": test_f44, "F45": test_f45, "F46": test_f46,
         "F47": test_f47, "F48": test_f48, "F49": test_f49, "F50": test_f50, "F51": test_f51,
         "F52": test_f52, "F53": test_f53, "F54": test_f54, "F55": test_f55, "F56": test_f56,
         "F57": test_f57, "F58": test_f58, "F59": test_f59}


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
