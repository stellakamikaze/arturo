#!/usr/bin/env python3
"""Il salvataggio automatico di una sessione chiusa senza /fine (bin/salva-automatico.py, M4 della memoria, 15/11/2026).

SV01 chiusura con /fine (un handoff con la riga "- Sessione: <id>", senza la marca): nessun file nuovo.
SV02 chiusura senza /fine: un handoff col nome solito, la marca "- Salvato: in automatico", la riga della
     sessione, l'ultima richiesta, il file scritto e il lavoro aperto della sessione; il gate dell'handoff è verde.
SV03 transcript vuoto (solo /inizio, messaggi meta e /clear): nessun file.
SV04 secondo giro della stessa sessione: riscrive il suo handoff, nessun doppione.
SV05 una richiesta con un segreto non entra nell'handoff.
SV06 una sessione headless (entrypoint sdk-cli) non lascia niente.
SV07 da un worktree in .claude/worktrees/<nome> lo slug è quello del repository, non del worktree.
SV08 hooks/session-end.sh lancia il salvataggio.
SV09 arturo contesto (/inizio) dice "L'ultima volta non hai chiuso con /fine" e riporta le ultime richieste.
SV20 l'ultima risposta di Arturo entra nell'handoff con testa e coda, su una riga sola, e /inizio la riporta. Non
     entrano un subagent, un errore dell'API, un messaggio messo dal programma, né una risposta con un segreto (#7504).
SV21 fuori da un progetto (home, cartella dei progetti, cartella semplice) il lavoro va in senza-progetto, con la riga
     "- Cartella:"; una sessione senza file e senza una richiesta di quattro parole non lascia niente; restano gli
     ultimi 30 e gli altri stanno nel cestino; un handoff di /fine lì dentro non si tocca (#7504).
SV22 l'automatico assorbito da un /fine rimasto a metà non si riscrive: il lavoro di prima resta (#7504).
SV23 un minuto prenotato da un /fine in corso (bin/handoff-nome.py) non lo prende il salvataggio automatico (#7504).
SV10 a memoria spenta (ARTURO_MEMORIA=0) nessun file.
SV11 dalla home vale l'ultimo /inizio <nome> che porta a un progetto con handoff.
SV12 una scheda che ha la cartella fra i suoi alias decide lo slug: gli handoff vanno nella cartella del progetto,
     non in una seconda col nome della cartella di lavoro (18/11/2026).
SV13 le correzioni della sessione (arturo correzione) entrano nell'handoff nella sezione "## Correzioni", con la
     skill in uso; una correzione con un segreto non entra; /inizio le riporta; il gate resta verde (21/11/2026, #6277).
SV14 tre salvataggi insieme della stessa sessione, dopo un /fine a metà: un handoff automatico solo. Il 16/11 un
     congedo da Volta ne ha scritti tre uguali alle 12:46, 12:47 e 12:48, uno per minuto libero (#5784).
SV16 revisione del 4/12/2026, rilievo n. 26: dentro la cartella di un progetto, con /inizio <altro progetto noto>,
     l'handoff va nel progetto di /inizio; un /inizio verso un nome senza handoff non sposta niente.
SV15 un /fine --rotazione (tool Skill) che poi scrive fase1.sh e coda.sh in ~/.claude/jobs/<id>/tmp e chiama ruota:
     nessun handoff automatico. Un file del progetto scritto dopo il /fine entra, gli script del job no. Il 27/11
     alle 11:28 quei due script hanno fatto salvare da solo la sessione 6de74ba6 (#6759).

Veleno: --avvelena rompe bin/salva-automatico.py (o il punto sorvegliato) nella copia di prova, un punto per caso,
ed esce 0 solo se ogni rottura fa rosso il suo caso (VELENI del gate).
SV17 revisione del 12/12/2026 (#7503): coi nomi del plugin (/arturo:inizio, /arturo:fine, /arturo:clear) una
     sessione senza richieste non lascia niente, come coi nomi corti.
SV18 un /fine arrivato in fondo alla coda senza handoff (uscita breve a sessione vuota) non lascia un salvataggio.
     Lo lascia se il /fine è stato interrotto, se la sessione ha scritto un file o se dopo il /fine c'è lavoro.
SV19 con sei salvataggi automatici dopo, arturo contesto mostra ancora l'ultimo handoff di /fine e lo dà da leggere.
SV24 revisione del 13/12/2026 (#7523, S02): "/inizio casa verde controlla il preventivo" si salva in casa-verde,
     il progetto che /inizio ha aperto, e non in casa.
SV25 un progetto che ha solo un todo, senza handoff, riceve il suo salvataggio (P07); una sottocartella senza git
     di un progetto vale il progetto.
SV27 revisione del 13/12/2026 (#7523, P02): di /setup non si copia né una risposta della persona né il ritratto, anche
     se la sessione si chiude a metà; una sessione col solo /setup non lascia niente; il lavoro venuto prima, dopo la
     fine di /setup o dopo un altro comando entra.
     Dal 23/12/2026 nemmeno un todo scritto durante /setup, e un comando in mezzo, come /concetti, non chiude /setup.
SV33 (revisione del 23/12/2026) un todo passa dallo stesso controllo di una richiesta: niente segreti, una riga sola. Una
     password scritta a parole non entra né dalla richiesta né dalla risposta, e l'handoff lo legge solo la persona.
SV28 un file comparso in Download durante la sessione, che la sessione non ha toccato, non è un suo materiale; un file
     scritto lì dalla sessione sì.
SV29 revisione del 13/12/2026 (#7523, M14): un /fine che prenota il minuto mentre il salvataggio lo sta scrivendo
     riceve un altro nome, e il salvataggio non lascia la sua prenotazione.
SV26 il progetto che la persona dà alla sessione dopo /inizio (cache/scheda) vince sul testo di /inizio.
SV30 "/inizio casa-verde controlla il preventivo" senza altri messaggi si salva: il compito è una richiesta
     (#7598, 16/12/2026). Vale anche dopo " -- " e dopo un /fine a metà; il nome solo e la marca della
     rotazione senza compito no.
SV34 (segnalazione n. 177, 2/1/2027) il riassunto di una compattazione a sessione ferma, dopo un /fine riuscito, non è
     lavoro nuovo; un /fine citato nel riassunto non nasconde il lavoro vero.
SV31 una sessione interrotta senza l'evento di chiusura (computer spento di colpo) si salva all'avvio dopo, con
     --orfane e con hooks/session-start.sh: l'handoff porta l'ora e la cartella della trascrizione (#7598, 16/12/2026).
SV32 --orfane lascia stare la sessione corrente, una viva, una già giudicata (anche se il suo automatico è passato a
     un'altra sessione), una venuta prima del primo giro e una a memoria spenta; un pid passato a un altro
     programma non vale come sessione viva; senza la cartella delle sessioni vive non salva niente.
"""
from __future__ import annotations

import argparse
import functools
import json
import os
import shutil
import subprocess
import sys
import contextlib
import tempfile
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rossi_veleno import fino_al_rosso  # noqa: E402

# Il bash del PATH: un "bash" senza percorso, su Windows, apre il bash.exe di WSL in System32 (#6455).
BASH_VERO = shutil.which("bash") or "bash"

CASI = ["SV01", "SV02", "SV03", "SV04", "SV05", "SV06", "SV07", "SV08", "SV09", "SV10", "SV11", "SV12", "SV13", "SV14",
        "SV15", "SV16", "SV17", "SV18", "SV19", "SV20", "SV21", "SV22", "SV23", "SV24", "SV25", "SV26",
        "SV27", "SV28", "SV29", "SV30", "SV31", "SV32", "SV33", "SV34"]
SA = "bin/salva-automatico.py"
# caso -> (file, testo, testo rotto)
VELENI = {
    "SV01": (SA, "        if not dopo_fine[0] and not dopo_fine[1]:", "        if False:"),
    "SV02": (SA, "             f\"- Sessione: {sid}\", MARCA]", "             f\"- Sessione: {sid}\"]"),
    "SV03": (SA, "    if not richieste_vere and not file:", "    if False:"),
    "SV04": (SA, "    if gia is not None:  # l'handoff automatico della stessa sessione", "    if False:"),
    "SV05": (SA, "            if scanner.trova(una):", "            if False:"),
    "SV06": (SA, "    if letto[\"headless\"]:", "    if False:"),
    "SV07": ("bin/contesto.py", "        return slug_cartella(repo[-1]), repo[-1], True", "        return slug_cartella(repo[0]), repo[0], True"),
    "SV08": ("hooks/session-end.sh", "nohup python3 \"$ARTURO_CODICE/bin/salva-automatico.py\"",
             "true \"$ARTURO_CODICE/bin/salva-automatico.py\""),
    "SV09": ("bin/contesto.py", "        if n == 0 and SALVATO_AUTO in testo.splitlines():", "        if False:"),
    "SV10": (SA, "and not mm.memoria_accesa()\n", "and False\n"),
    "SV11": (SA, "            return s, certo\n", "            return \"\", False\n"),
    "SV24": (SA, "contesto.progetto_scritto(m.group(1))", "contesto.progetto_scritto(m.group(1).split()[0])"),
    "SV25": ("bin/contesto.py", "                            or s in nomi_senza_cartella())", "                            or False)"),
    "SV26": (SA, "        if dalla_scheda and fonte != \"inizio\":", "        if False:"),
    "SV30": (SA, "        return (resto + \" \" + dopo).strip()\n", "        return \"\"\n"),
    "SV31": ("hooks/session-start.sh", "\"$ARTURO_CODICE/bin/salva-automatico.py\" --orfane", "\"$ARTURO_CODICE/bin/salva-automatico.py\" --help"),
    "SV32": (SA, "        if sid in vive or giudicata(sid, ora):", "        if sid in vive:"),
    "SV12": ("bin/contesto.py", "    return (slug_scheda((p,)) if p else \"\") or nome", "    return nome"),
    "SV16": (SA, "    if scelto:\n", "    if scelto and not cartella:\n"),
    "SV13": (SA, "                    correzioni_della_sessione(sid, scanner), dopo,", "                    [], dopo,"),
    "SV20": (SA, "        risposta = (not in_setup and testo_risposta(r)) or risposta\n", ""),
    "SV27": (SA, "            in_setup = comando == \"setup\"\n", "            in_setup = False\n"),
    "SV33": (SA, "    aperti = [sicura(a, scanner, \"voce\") for a in letto[\"aperti\"]]\n", "    aperti = letto[\"aperti\"]\n"),
    "SV34": (SA, "        if r.get(\"isCompactSummary\"):\n", "        if False:\n"),
    "SV28": (SA, "        if f.get(\"fonti\") and set(f[\"fonti\"]) <= SOLO_VISTI:", "        if False:"),
    "SV21": (SA, "        s = slug_fine or SENZA_PROGETTO\n",
             "        print(\"NIENTE: la sessione non sta in un progetto\")\n        return 0\n"),
    "SV22": (SA, "        if riga in righe_h and not any(r.startswith(ASSORBITO) for r in righe_h):", "        if riga in righe_h:"),
    "SV23": (SA, "            if nomi is not None and not _prenota(nomi, p):", "            if False:"),
    "SV29": (SA, "            if nomi is not None and not _prenota(nomi, p):",
             "            if nomi is not None and nomi.prenotato(p):"),
    "SV14": (SA, "    with chiave_sessione(sid):\n        segna(sid)\n        return", "    with contextlib.nullcontext():\n        segna(sid)\n        return"),
    "SV17": (SA, "        if nome.replace(\"/arturo:\", \"/\", 1) in COMANDI_MUTI:", "        if nome in COMANDI_MUTI:"),
    "SV18": (SA, "        if letto[\"fine_completa\"] and not file and not any(lavoro_dopo_fine(letto)):", "        if False:"),
    "SV19": ("bin/contesto.py", "    if vero and vero not in mostrati:", "    if False:"),
    "SV15": (SA, "vero[len(job):].split(os.sep)[1:2] == [\"tmp\"]:", "False:"),
}
MARCA_SV = "- Salvato: in automatico"
SEGRETO = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"


def utente(testo: str, meta: bool = False) -> dict:
    r = {"type": "user", "entrypoint": "cli", "sessionId": "", "message": {"role": "user", "content": testo}}
    if meta:
        r["isMeta"] = True
    return r


def uso(nome: str, inp: dict, tid: str) -> dict:
    return {"type": "assistant", "entrypoint": "cli",
            "message": {"role": "assistant", "content": [{"type": "tool_use", "id": tid, "name": nome, "input": inp}]}}


def risultato(tid: str, testo: str) -> dict:
    return {"type": "user", "entrypoint": "cli", "toolUseResult": {},
            "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": tid, "content": testo}]}}


@contextlib.contextmanager
def cartella_prova():
    """Una cartella temporanea che alla fine riprova a cancellarsi per dieci secondi: su Windows un processo che
    l'hook ha lasciato andare lavora ancora lì e la tiene aperta (WinError 32, sonda sul runner, #6455)."""
    tmp = tempfile.mkdtemp(prefix="arturo-sv-")
    try:
        yield tmp
    finally:
        for _ in range(20):
            shutil.rmtree(tmp, ignore_errors=True)
            if not os.path.exists(tmp):
                break
            time.sleep(0.5)


class Lab:
    def __init__(self, repo: Path, tmp: Path):
        self.tmp, self.home = tmp, tmp / "home"
        self.cl = self.home / ".claude"
        self.cl.mkdir(parents=True)
        ignora = shutil.ignore_patterns("__pycache__", "*.local")
        for d in ("bin", "hooks"):
            shutil.copytree(str(repo / d), str(self.cl / d), ignore=ignora)
        self.h = self.cl / "data" / "handoffs"
        self.h.mkdir(parents=True)
        self.projects = self.cl / "projects" / "-prova"
        self.projects.mkdir(parents=True)
        self.base = self.home / "Documents" / "ClaudeCode"
        self.progetto = self.base / "Mio Libro"
        self.progetto.mkdir(parents=True)
        self.git("init", "-q", "-b", "main")
        (self.progetto / "capitolo.md").write_text("uno\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("-c", "user.name=prova", "-c", "user.email=prova@example.invalid", "commit", "-q", "-m", "primo")

    def git(self, *a: str) -> None:
        subprocess.run(["git", "-C", str(self.progetto), *a], check=True, capture_output=True, env=self.env())

    def env(self, **extra) -> dict:
        e = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home), ARTURO_TELEMETRIA="0",
                 PYTHONDONTWRITEBYTECODE="1", ARTURO_MEMORIA="1", ARTURO_AGGIORNAMENTI="manuali",
                 ARTURO_TODO=str(self.cl / "data" / "todo" / "eventi.jsonl"), GIT_CONFIG_GLOBAL=os.devnull)
        for k in ("PROJECTS_BASE", "CLAUDE_CONFIG_DIR", "CLAUDE_CODE_SESSION_ID", "ARTURO_RADICE"):
            e.pop(k, None)
        e.update(extra)
        return e

    def transcript(self, sid: str, record: list) -> Path:
        p = self.projects / f"{sid}.jsonl"
        with open(p, "w", encoding="utf-8") as f:
            for r in record:
                r = dict(r)
                r["sessionId"] = sid
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        return p

    def salva(self, sid: str, cwd: Path, **env) -> subprocess.CompletedProcess:
        dati = {"session_id": sid, "transcript_path": str(self.projects / f"{sid}.jsonl"), "cwd": str(cwd),
                "reason": "prompt_input_exit"}
        return subprocess.run([sys.executable, "-B", str(self.cl / SA)], input=json.dumps(dati), capture_output=True,
                              text=True, encoding="utf-8", errors="replace", env=self.env(**env), timeout=120,
                              cwd=str(cwd))

    def salva_insieme(self, sid: str, cwd: Path, quanti: int) -> list:
        """Lancia quanti salvataggi della stessa sessione nello stesso istante, come i congedi doppi di Volta."""
        dati = json.dumps({"session_id": sid, "transcript_path": str(self.projects / f"{sid}.jsonl"),
                           "cwd": str(cwd), "reason": "prompt_input_exit"})
        processi = [subprocess.Popen([sys.executable, "-B", str(self.cl / SA)], stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
                                     errors="replace", env=self.env(), cwd=str(cwd)) for _ in range(quanti)]
        uscite = []
        for pr in processi:
            pr.stdin.write(dati)
            pr.stdin.close()
        for pr in processi:
            pr.wait(timeout=120)
            uscite.append((pr.stdout.read().strip(), pr.stderr.read().strip()[-200:]))
            pr.stdout.close()
            pr.stderr.close()
        return uscite

    def handoff(self, slug: str = "mio-libro") -> list:
        return sorted((self.h / slug).glob("HANDOFF_*.md")) if (self.h / slug).is_dir() else []

    def tutti(self) -> list:
        return sorted(self.h.glob("*/HANDOFF_*.md"))


def lavoro(lab: Lab, scritto: Path) -> list:
    return [utente("<command-message>inizio</command-message>\n<command-name>/inizio</command-name>\n"
                   "<command-args>mio libro</command-args>"),
            utente("# Inizio sessione\nistruzioni lunghe", meta=True),
            utente("Riscrivi il capitolo due con la scena del tram"),
            uso("Write", {"file_path": str(scritto), "content": "due\n"}, "t1"),
            risultato("t1", "ok"),
            uso("TaskCreate", {"subject": "Rileggere la scena del tram"}, "t2"),
            risultato("t2", "Task #1 created successfully: Rileggere la scena del tram"),
            uso("TaskCreate", {"subject": "Sistemare il titolo"}, "t3"),
            risultato("t3", "Task #2 created successfully: Sistemare il titolo"),
            uso("TaskUpdate", {"taskId": "2", "status": "completed"}, "t4"),
            risultato("t4", "ok"),
            utente("Adesso aggiungi il dialogo alla fermata ULTIMA-RICHIESTA"),
            utente("<command-name>/clear</command-name>")]


# scrivi_nuovo vero, e un /fine che prenota un attimo prima del collegamento.
PRENOTA_INSIEME = """import datetime as dt, importlib.util, os, sys
from pathlib import Path
def carica(nome):
    spec = importlib.util.spec_from_file_location(nome.replace("-", "_"), str(Path(sys.argv[1]) / (nome + ".py")))
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    return m
sys.path.insert(0, sys.argv[1])
auto, nomi = carica("salva-automatico"), carica("handoff-nome")
d, ora, presi, collega = Path(sys.argv[2]), dt.datetime(2026, 12, 1, 10, 30), [], os.link
def in_mezzo(*a, **k):
    if not presi:
        presi.append(nomi.prenota(d, ora, "s-fine-insieme"))
    return collega(*a, **k)
os.link = in_mezzo
scritto = auto.scrivi_nuovo(d, ora, "lavoro automatico").name
print(scritto, presi[0], *sorted(p.name for p in d.glob(".*")))
"""


def prova(lab: Lab, solo: "str | None" = None) -> list:
    return fino_al_rosso(functools.partial(casi, lab), solo)


def casi(lab: Lab, rossi: list) -> None:
    scritto = lab.progetto / "capitolo-due.md"
    scritto.write_text("due\n", encoding="utf-8")

    # SV01: la sessione ha fatto /fine
    d = lab.h / "mio-libro"
    d.mkdir(parents=True, exist_ok=True)
    fine = d / "HANDOFF_2026-11-01_10-00.md"
    fine.write_text("# Session Handoff\n## Progetto\n- Nome: mio-libro / Status: in progress\n- Sessione: s-fine\n"
                    "## Ripartenza\nProssimo passo: X\n## Task Pendenti\nNessun task pendente\n", encoding="utf-8")
    lab.transcript("s-fine", lavoro(lab, scritto))
    r = lab.salva("s-fine", lab.progetto)
    if lab.handoff() != [fine] or not r.stdout.startswith("NIENTE"):
        rossi.append(f"SV01 con /fine: {[p.name for p in lab.handoff()]} {r.stdout.strip()!r} {r.stderr.strip()[-200:]!r}")

    # SV02: senza /fine
    lab.transcript("s-auto", lavoro(lab, scritto))
    r = lab.salva("s-auto", lab.progetto)
    nuovi = [p for p in lab.handoff() if p != fine]
    testo = nuovi[0].read_text(encoding="utf-8") if len(nuovi) == 1 else ""
    gate = subprocess.run([BASH_VERO, str(lab.cl / "bin" / "handoff-gate.sh"), str(nuovi[0])], capture_output=True,
                          text=True, env=lab.env(), timeout=60) if nuovi else None
    attesi = ["- Salvato: in automatico", "- Sessione: s-auto", "ULTIMA-RICHIESTA", str(scritto),
              "Rileggere la scena del tram", "## Task Pendenti", "Branch: main"]
    if len(nuovi) != 1 or any(a not in testo.splitlines() and a not in testo for a in attesi) \
            or "- Salvato: in automatico" not in testo.splitlines() or "Sistemare il titolo" in testo \
            or not gate or gate.returncode != 0:
        rossi.append(f"SV02 senza /fine: {[p.name for p in nuovi]} mancano={[a for a in attesi if a not in testo]} "
                     f"gate={gate.returncode if gate else None} {(gate.stdout + gate.stderr).strip()[-200:] if gate else ''!r} "
                     f"{r.stdout.strip()!r} {r.stderr.strip()[-300:]!r}")

    # SV09: /inizio lo mostra (prima di SV04, che riscrive lo stesso file)
    c = subprocess.run([sys.executable, "-B", str(lab.cl / "bin" / "contesto.py"), "mio-libro"], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", env=lab.env(), timeout=60, cwd=str(lab.home))
    if "L'ultima volta non hai chiuso con /fine" not in c.stdout or "ULTIMA-RICHIESTA" not in c.stdout \
            or "Rileggere la scena del tram" not in c.stdout:
        rossi.append(f"SV09 /inizio: rc={c.returncode} {c.stdout[-600:]!r} {c.stderr[-200:]!r}")

    # SV04: secondo giro
    r = lab.salva("s-auto", lab.progetto)
    if [p for p in lab.handoff() if p != fine] != nuovi or not nuovi:
        rossi.append(f"SV04 secondo giro: {[p.name for p in lab.handoff()]} {r.stdout.strip()!r}")

    # SV03: transcript vuoto
    prima = lab.tutti()
    lab.transcript("s-vuota", [utente("<command-name>/inizio</command-name>\n<command-args>mio libro</command-args>"),
                               utente("istruzioni", meta=True), utente("<command-name>/clear</command-name>")])
    r = lab.salva("s-vuota", lab.progetto)
    if lab.tutti() != prima:
        rossi.append(f"SV03 vuoto: {[p.name for p in lab.tutti()]} {r.stdout.strip()!r}")

    # SV05: segreto in una richiesta
    lab.transcript("s-segreto", [utente(f"usa questo token {SEGRETO} per il push"), utente("poi fai il commit")])
    r = lab.salva("s-segreto", lab.progetto)
    con = [p for p in lab.tutti() if "- Sessione: s-segreto" in p.read_text(encoding="utf-8")]
    if len(con) != 1 or SEGRETO in con[0].read_text(encoding="utf-8") or "poi fai il commit" not in con[0].read_text(encoding="utf-8"):
        rossi.append(f"SV05 segreto: {[p.name for p in con]} {r.stdout.strip()!r} {r.stderr.strip()[-200:]!r}")

    # SV06: headless
    prima = lab.tutti()
    rec = [dict(utente("riassumi il capitolo"), entrypoint="sdk-cli")]
    lab.transcript("s-headless", rec)
    r = lab.salva("s-headless", lab.progetto)
    if lab.tutti() != prima:
        rossi.append(f"SV06 headless: {r.stdout.strip()!r}")

    # SV10: memoria spenta
    lab.transcript("s-spenta", [utente("scrivi la quarta di copertina")])
    r = lab.salva("s-spenta", lab.progetto, ARTURO_MEMORIA="0")
    if lab.tutti() != prima:
        rossi.append(f"SV10 memoria spenta: {r.stdout.strip()!r}")

    # SV07: worktree
    wt = lab.progetto / ".claude" / "worktrees" / "ramo-prova"
    lab.git("worktree", "add", "-q", "-b", "ramo-prova", str(wt))
    lab.transcript("s-wt", [utente("lavora sul ramo")])
    r = lab.salva("s-wt", wt)
    sbagliati = list(lab.h.glob("ramo-prova/HANDOFF_*.md"))
    giusti = [p for p in lab.handoff() if "- Sessione: s-wt" in p.read_text(encoding="utf-8")]
    if sbagliati or len(giusti) != 1:
        rossi.append(f"SV07 worktree: sbagliati={[str(p) for p in sbagliati]} giusti={len(giusti)} {r.stdout.strip()!r}")

    # SV11: dalla home, con /inizio mio-libro
    lab.transcript("s-home", [utente("<command-name>/inizio</command-name>\n<command-args>mio-libro</command-args>"),
                              utente("dimmi dove eravamo rimasti")])
    r = lab.salva("s-home", lab.home)
    if len([p for p in lab.handoff() if "- Sessione: s-home" in p.read_text(encoding="utf-8")]) != 1:
        rossi.append(f"SV11 dalla home: {r.stdout.strip()!r} {r.stderr.strip()[-200:]!r}")

    # SV16: dentro la cartella di un progetto vale l'ultimo /inizio verso un altro progetto noto (rilievo n. 26)
    (lab.h / "saggio").mkdir(parents=True, exist_ok=True)
    lab.transcript("s-altro", [utente("<command-name>/inizio</command-name>\n<command-args>saggio</command-args>"),
                               utente("scrivi l'introduzione del saggio")])
    r = lab.salva("s-altro", lab.progetto)
    nel_saggio = [p for p in lab.handoff("saggio") if "- Sessione: s-altro" in p.read_text(encoding="utf-8")]
    nel_libro = [p for p in lab.handoff() if "- Sessione: s-altro" in p.read_text(encoding="utf-8")]
    if len(nel_saggio) != 1 or nel_libro:
        rossi.append(f"SV16 /inizio verso un altro progetto: saggio={len(nel_saggio)} cartella={len(nel_libro)} "
                     f"{r.stdout.strip()!r} {r.stderr.strip()[-200:]!r}")
    lab.transcript("s-ignoto", [utente("<command-name>/inizio</command-name>\n<command-args>sconosciuto</command-args>"),
                                utente("scrivi la scaletta")])
    r = lab.salva("s-ignoto", lab.progetto)
    if len([p for p in lab.handoff() if "- Sessione: s-ignoto" in p.read_text(encoding="utf-8")]) != 1:
        rossi.append(f"SV16 /inizio verso un nome senza handoff sposta l'handoff: {r.stdout.strip()!r}")

    # SV12: la scheda con la cartella fra gli alias decide lo slug
    schede = lab.cl / "data" / "memory" / "progetti"
    schede.mkdir(parents=True, exist_ok=True)
    scheda = schede / "progetto-romanzo.md"
    scheda.write_text("---\nname: progetto-romanzo\ndescription: il romanzo\nalias: [mio-libro]\n---\ncorpo\n",
                      encoding="utf-8")
    lab.transcript("s-alias", [utente("rileggi il capitolo quattro")])
    r = lab.salva("s-alias", lab.progetto)
    nel_progetto = [p for p in lab.handoff("romanzo") if "- Sessione: s-alias" in p.read_text(encoding="utf-8")]
    if len(nel_progetto) != 1 or any("- Sessione: s-alias" in p.read_text(encoding="utf-8") for p in lab.handoff()):
        rossi.append(f"SV12 slug dalla scheda: {r.stdout.strip()!r} {r.stderr.strip()[-200:]!r}")
    scheda.unlink()

    # SV13: le correzioni della sessione
    correzioni = lab.cl / "data" / "correzioni"
    correzioni.mkdir(parents=True, exist_ok=True)
    (correzioni / "s-corretta.json").write_text(json.dumps([
        {"testo": "Il saluto è Gentile, mai Egregio", "quando": "2026-11-21T10:00:00", "skill": "lettera-cliente"},
        {"testo": f"il token è {SEGRETO}", "quando": "2026-11-21T10:01:00"},
        {"testo": "Le date per esteso", "quando": "2026-11-21T10:02:00", "skill": "../fuori"}]), encoding="utf-8")
    lab.transcript("s-corretta", [utente("scrivi la lettera alla signora Rossi")])
    r = lab.salva("s-corretta", lab.progetto)
    con = [p for p in lab.handoff() if "- Sessione: s-corretta" in p.read_text(encoding="utf-8")]
    testo = con[0].read_text(encoding="utf-8") if len(con) == 1 else ""
    gate = subprocess.run([BASH_VERO, str(lab.cl / "bin" / "handoff-gate.sh"), str(con[0])], capture_output=True,
                          text=True, env=lab.env(), timeout=60) if con else None
    c = subprocess.run([sys.executable, "-B", str(lab.cl / "bin" / "contesto.py"), "mio-libro"], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", env=lab.env(), timeout=60, cwd=str(lab.home))
    righe = testo.splitlines()
    if "## Correzioni" not in righe or "1. Il saluto è Gentile, mai Egregio [skill: lettera-cliente]" not in righe \
            or "3. Le date per esteso" not in righe or SEGRETO in testo or "fuori" in testo \
            or not gate or gate.returncode != 0 or "Il saluto è Gentile" not in c.stdout:
        rossi.append(f"SV13 correzioni: {testo[-500:]!r} gate={gate.returncode if gate else None} "
                     f"{r.stdout.strip()!r} {r.stderr.strip()[-200:]!r} inizio={c.stdout[-300:]!r}")
    senza = [p for p in lab.tutti() if "- Sessione: s-segreto" in p.read_text(encoding="utf-8")]
    if senza and "## Correzioni" in senza[0].read_text(encoding="utf-8"):
        rossi.append("SV13 correzioni: la sezione esce anche per una sessione senza correzioni")

    # SV14: tre giri insieme della stessa sessione, con un /fine a metà e lavoro dopo
    fine_meta = d / "HANDOFF_2026-11-02_09-55.md"
    fine_meta.write_text("# Session Handoff\n## Progetto\n- Nome: mio-libro / Status: in progress\n- Sessione: s-tre\n"
                         "## Ripartenza\nProssimo passo: X\n## Task Pendenti\nNessun task pendente\n", encoding="utf-8")
    lab.transcript("s-tre", [utente("Riscrivi il capitolo due"),
                             utente("<command-name>/fine</command-name>\n<command-args></command-args>"),
                             utente("Poi aggiungi la nota sul tram DOPO-IL-FINE")])
    uscite = lab.salva_insieme("s-tre", lab.progetto, 3)
    automatici = [p for p in lab.tutti() if p != fine_meta and "- Sessione: s-tre" in p.read_text(encoding="utf-8")]
    if len(automatici) != 1 or "DOPO-IL-FINE" not in automatici[0].read_text(encoding="utf-8"):
        rossi.append(f"SV14 tre giri insieme: {[p.name for p in automatici]} {uscite!r}")

    # SV15: /fine --rotazione, poi gli script nella tmp del job e ruota
    tmp_job = lab.cl / "jobs" / "8020c563" / "tmp"
    tmp_job.mkdir(parents=True, exist_ok=True)
    coda_rot = [uso("Skill", {"skill": "fine", "args": "--rotazione"}, "r1"), risultato("r1", "ok"),
                uso("Write", {"file_path": str(tmp_job / "fase1.sh"), "content": "true\n"}, "r2"), risultato("r2", "ok"),
                uso("Write", {"file_path": str(tmp_job / "coda.sh"), "content": "true\n"}, "r3"), risultato("r3", "ok"),
                uso("mcp__arturo__ruota", {"progetto": "mio-libro", "compito": "X", "traccia": ""}, "r4"),
                risultato("r4", "ok")]
    for sid, extra in (("s-rot", []), ("s-rot-lavoro", [uso("Write", {"file_path": str(scritto)}, "r5")])):
        (d / f"HANDOFF_2026-11-03_09-0{len(extra)}.md").write_text(
            "# Session Handoff\n## Progetto\n- Nome: mio-libro / Status: in progress\n"
            f"- Sessione: {sid}\n## Ripartenza\nProssimo passo: X\n## Task Pendenti\nNessun task pendente\n",
            encoding="utf-8")
        lab.transcript(sid, [utente("Riscrivi il capitolo due")] + coda_rot + extra)
    r = lab.salva("s-rot", lab.progetto)
    auto = [p for p in lab.tutti() if "- Sessione: s-rot\n" in p.read_text(encoding="utf-8")
            and MARCA_SV in p.read_text(encoding="utf-8")]
    r2 = lab.salva("s-rot-lavoro", lab.progetto)
    auto2 = [p for p in lab.tutti() if "- Sessione: s-rot-lavoro" in p.read_text(encoding="utf-8")
             and MARCA_SV in p.read_text(encoding="utf-8")]
    testo2 = auto2[0].read_text(encoding="utf-8") if len(auto2) == 1 else ""
    if auto or not r.stdout.startswith("NIENTE") or str(scritto) not in testo2 or "fase1.sh" in testo2 \
            or "coda.sh" in testo2:
        rossi.append(f"SV15 tmp del job: auto={[p.name for p in auto]} {r.stdout.strip()!r} {r2.stdout.strip()!r} "
                     f"{testo2[-400:]!r}")

    # SV17: i nomi del plugin
    def comando(nome: str, args: str = "") -> dict:
        return utente(f"<command-name>{nome}</command-name>\n<command-args>{args}</command-args>")

    prima = lab.tutti()
    lab.transcript("s-plugin", [comando("/arturo:inizio", "mio libro"), utente("istruzioni", meta=True),
                                comando("/arturo:fine"), comando("/arturo:clear")])
    r = lab.salva("s-plugin", lab.progetto)
    if lab.tutti() != prima or not r.stdout.startswith("NIENTE"):
        rossi.append(f"SV17 nomi del plugin: {r.stdout.strip()!r} {r.stderr.strip()[-200:]!r}")

    # SV18: l'uscita breve di /fine, e i tre casi in cui il lavoro si salva lo stesso
    def coda_di_fine(testo: str) -> list:
        return [uso("Bash", {"command": 'python3 ~/.claude/bin/fine-coda.py; echo "rc=$?"'}, "c1"),
                risultato("c1", testo)]

    buona = coda_di_fine("handoff: nessuno\ncoda: config: niente da committare\nrc=0")
    apre = [comando("/inizio", "mio-libro"), utente("A che punto è il capitolo tre del libro?")]
    for sid, record, salva in (
            ("s-breve", apre + [comando("/fine")] + buona, False),
            ("s-interrotta", apre + [comando("/fine"), utente("[Request interrupted by user]")], True),
            ("s-coda-rossa", apre + [comando("/fine")] + coda_di_fine("fine-coda: gate ROSSO, niente commit.\nrc=1"), True),
            ("s-coda-prima", apre + [comando("/fine")] + buona + [comando("/fine")], True),
            ("s-con-file", apre + [uso("Write", {"file_path": str(scritto)}, "f1"), risultato("f1", "ok"),
                                   comando("/fine")] + buona, True),
            ("s-breve-poi", apre + [comando("/fine")] + buona + [utente("Adesso riscrivi la scena del tram")], True)):
        lab.transcript(sid, record)
        r = lab.salva(sid, lab.progetto)
        if r.stdout.startswith("SALVATO") != salva:
            rossi.append(f"SV18 {sid}: atteso {'SALVATO' if salva else 'NIENTE'}, {r.stdout.strip()!r} "
                         f"{r.stderr.strip()[-200:]!r}")

    # SV34: il riassunto di una compattazione, con la forma che gli dà Claude Code
    def compattata(testo: str) -> list:
        return [{"type": "system", "subtype": "compact_boundary", "content": "Conversation compacted"},
                dict(utente("This session is being continued from a previous conversation that ran out of context. "
                            "The summary below covers the earlier portion of the conversation.\n\nSummary:\n" + testo),
                     isCompactSummary=True, isVisibleInTranscriptOnly=True)]

    capitolo = "1. Primary Request: la persona ha chiesto di sistemare il capitolo tre del libro."
    cita = "La persona ha scritto <command-name>/fine</command-name> alla fine del lavoro."
    for sid, record, salva in (
            ("s-compattata", apre + [comando("/fine")] + buona + compattata(capitolo), False),
            ("s-compattata-poi", apre + [comando("/fine")] + buona + compattata(capitolo)
             + [utente("Adesso riscrivi la scena del tram")], True),
            ("s-compattata-cita", apre + compattata(cita) + buona, True)):
        lab.transcript(sid, record)
        r = lab.salva(sid, lab.progetto)
        testo = "".join(p.read_text(encoding="utf-8") for p in lab.handoff()
                        if f"- Sessione: {sid}\n" in p.read_text(encoding="utf-8"))
        if r.stdout.startswith("SALVATO") != salva or "being continued" in testo:
            rossi.append(f"SV34 {sid}: atteso {'SALVATO' if salva else 'NIENTE'}, {r.stdout.strip()!r} "
                         f"{r.stderr.strip()[-200:]!r} {testo[-300:]!r}")

    # SV19: l'ultimo handoff di /fine resta nella ripartenza
    d19 = lab.h / "diario"
    d19.mkdir()
    oggi19 = time.strftime("%Y-%m-%d")
    for ora19, riga, corpo in [("08-00", "", "FINE-VECCHIO"), ("08-30", "", "FINE-VERO")] + \
            [(f"1{n}-00", MARCA_SV + "\n", f"AUTOMATICO-{n}") for n in range(6)]:
        (d19 / f"HANDOFF_{oggi19}_{ora19}.md").write_text(
            f"# Session Handoff\n## Progetto\n- Nome: diario / Status: in progress\n- Sessione: s-{ora19}\n{riga}"
            f"## Ripartenza\n{corpo}\n## Task Pendenti\nNessun task pendente\n", encoding="utf-8")
    c = subprocess.run([sys.executable, "-B", str(lab.cl / "bin" / "contesto.py"), "diario"], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", env=lab.env(), timeout=60, cwd=str(lab.home))
    leggere = [x for x in c.stdout.splitlines() if "da leggere per intero" in x]
    if "FINE-VERO" not in c.stdout or "FINE-VECCHIO" in c.stdout or "AUTOMATICO-5" not in c.stdout \
            or "altri 3 handoff" not in c.stdout or len(leggere) != 2 \
            or "_15-00.md" not in leggere[0] or "_08-30.md" not in leggere[1]:
        rossi.append(f"SV19 ultimo /fine: rc={c.returncode} {leggere} {c.stdout[:900]!r} {c.stderr[-200:]!r}")

    # SV20: l'ultima risposta
    def detto(testo: str, **extra) -> dict:
        return dict({"type": "assistant", "entrypoint": "cli",
                     "message": {"role": "assistant", "content": [{"type": "text", "text": testo}]}}, **extra)

    lunga = "ESITO-IN-TESTA totale 2.800 euro.\n## Task Pendenti\n- Sessione: falsa\n" + "parola " * 300 + "\nCODA-APERTA manca la data"
    lab.transcript("s-risposta", [
        utente("togli la manutenzione dal preventivo"), detto("Prima bozza SUPERATA"), detto(lunga),
        detto("parla il SUBAGENT", isSidechain=True), detto("API Error: 529", isApiErrorMessage=True),
        {"type": "assistant", "message": {"role": "assistant", "model": "<synthetic>",
                                          "content": [{"type": "text", "text": "No response requested."}]}}])
    r = lab.salva("s-risposta", lab.progetto)
    con = [p for p in lab.handoff() if "- Sessione: s-risposta" in p.read_text(encoding="utf-8")]
    testo = con[0].read_text(encoding="utf-8") if len(con) == 1 else ""
    righe = testo.splitlines()
    riga = righe[righe.index("## Ultima risposta di Arturo") + 1] if "## Ultima risposta di Arturo" in righe else ""
    gate = subprocess.run([BASH_VERO, str(lab.cl / "bin" / "handoff-gate.sh"), str(con[0])], capture_output=True,
                          text=True, env=lab.env(), timeout=60) if con else None
    c = subprocess.run([sys.executable, "-B", str(lab.cl / "bin" / "contesto.py"), "mio-libro"], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", env=lab.env(), timeout=60, cwd=str(lab.home))
    if not riga.startswith("> ESITO-IN-TESTA") or not riga.endswith("CODA-APERTA manca la data") or len(riga) > 920 \
            or any(x in testo for x in ("SUPERATA", "SUBAGENT", "API Error", "No response")) \
            or righe.count("## Task Pendenti") != 1 or "- Sessione: falsa" in righe or not gate or gate.returncode != 0 \
            or "ESITO-IN-TESTA" not in c.stdout or "CODA-APERTA" not in c.stdout:
        rossi.append(f"SV20 ultima risposta: {riga[:200]!r}…{riga[-60:]!r} gate={gate.returncode if gate else None} "
                     f"{r.stdout.strip()!r} {r.stderr.strip()[-300:]!r} inizio={c.stdout[-300:]!r}")
    lab.transcript("s-risposta-segreta", [utente("dammi il token nuovo"), detto(f"Eccolo: {SEGRETO}")])
    lab.salva("s-risposta-segreta", lab.progetto)
    con = [p for p in lab.handoff() if "- Sessione: s-risposta-segreta" in p.read_text(encoding="utf-8")]
    if len(con) != 1 or SEGRETO in con[0].read_text(encoding="utf-8") \
            or "risposta non copiata" not in con[0].read_text(encoding="utf-8"):
        rossi.append(f"SV20 ultima risposta con un segreto: {[p.name for p in con]}")

    # SV21: fuori da un progetto
    semplice = lab.home / "Documents" / "Preventivi"
    semplice.mkdir(parents=True, exist_ok=True)
    for sid, dove, cartella in (("s-semplice", semplice, "~/Documents/Preventivi"), ("s-casa", lab.home, "~"),
                                ("s-base", lab.base, "~/Documents/ClaudeCode")):
        lab.transcript(sid, [utente("scrivi il preventivo per Rossi")])
        r = lab.salva(sid, dove)
        con = [p for p in lab.handoff("senza-progetto") if f"- Sessione: {sid}" in p.read_text(encoding="utf-8")]
        if len(con) != 1 or f"- Cartella: {cartella}" not in con[0].read_text(encoding="utf-8").splitlines():
            rossi.append(f"SV21 fuori da un progetto, {cartella}: {[p.name for p in con]} {r.stdout.strip()!r} "
                         f"{r.stderr.strip()[-200:]!r}")
    prima = lab.tutti()
    lab.transcript("s-ciao", [utente("ciao, grazie mille")])
    r = lab.salva("s-ciao", semplice)
    if lab.tutti() != prima:
        rossi.append(f"SV21 un saluto fuori da un progetto lascia un handoff: {r.stdout.strip()!r}")
    senza = lab.h / "senza-progetto"
    senza.mkdir(exist_ok=True)  # col veleno SV21 il salvataggio non l'ha creata
    di_fine = senza / "HANDOFF_2026-01-01_00-00.md"
    di_fine.write_text("# Session Handoff\n- Sessione: s-vecchia\n", encoding="utf-8")
    for n in range(32):
        (senza / f"HANDOFF_2026-02-01_10-{n:02d}.md").write_text(f"# Session Handoff\n- Sessione: v{n}\n{MARCA_SV}\n",
                                                                 encoding="utf-8")
    lab.transcript("s-trentuno", [utente("scrivi la lettera al condominio")])
    lab.salva("s-trentuno", semplice)
    restano = [p for p in lab.handoff("senza-progetto") if MARCA_SV in p.read_text(encoding="utf-8").splitlines()]
    cestinati = list((lab.h / ".cestino" / "senza-progetto").glob("HANDOFF_*.md"))
    if len(restano) != 30 or len(cestinati) != 6 or not di_fine.exists() \
            or (senza / "HANDOFF_2026-02-01_10-05.md").exists():
        rossi.append(f"SV21 fuori da un progetto restano {len(restano)} automatici, {len(cestinati)} nel cestino, "
                     f"handoff di /fine {'tenuto' if di_fine.exists() else 'tolto'}")

    # SV22: l'automatico assorbito da un /fine a metà
    assorbito = d / "HANDOFF_2026-11-04_09-00.md"
    assorbito.write_text(f"# Session Handoff\n## Progetto\n- Nome: mio-libro / Status: salvato in automatico\n"
                         f"- Sessione: s-meta\n{MARCA_SV}\n- Assorbito da /fine, era della sessione s-prima\n"
                         "## Ripartenza\nLAVORO-DI-PRIMA\n", encoding="utf-8")
    lab.transcript("s-meta", [utente("aggiungi il capitolo nove al libro")])
    r = lab.salva("s-meta", lab.progetto)
    con = [p for p in lab.handoff() if "- Sessione: s-meta" in p.read_text(encoding="utf-8")]
    if len(con) != 2 or "LAVORO-DI-PRIMA" not in assorbito.read_text(encoding="utf-8"):
        rossi.append(f"SV22 l'automatico assorbito si riscrive: {[p.name for p in con]} {r.stdout.strip()!r}")

    # SV23: i minuti prenotati da un /fine in corso
    adesso = time.time()
    tenuti = [time.strftime("HANDOFF_%Y-%m-%d_%H-%M.md", time.localtime(adesso + 60 * m)) for m in range(40)]
    for nome in tenuti:
        (d / f".{nome}.lock").write_text("s-un-altra\n", encoding="utf-8")
    lab.transcript("s-prenotata", [utente("rivedi il capitolo dieci del libro")])
    r = lab.salva("s-prenotata", lab.progetto)
    con = [p for p in lab.handoff() if "- Sessione: s-prenotata" in p.read_text(encoding="utf-8")]
    if len(con) != 1 or con[0].name in tenuti:
        rossi.append(f"SV23 il salvataggio prende un minuto prenotato: {[p.name for p in con]} {r.stdout.strip()!r}")
    for nome in tenuti:
        (d / f".{nome}.lock").unlink(missing_ok=True)  # il veleno li consuma

    # SV24, SV25 e SV26: il progetto della sessione è quello che /inizio ha aperto
    def di(sid: str) -> list:
        return [p.parent.name for p in lab.tutti() if f"- Sessione: {sid}" in p.read_text(encoding="utf-8")]

    for nome in ("casa", "casa-verde"):
        (lab.base / nome).mkdir()
        (lab.h / nome).mkdir()
    lab.transcript("s-verde", [comando("/arturo:inizio", "casa verde controlla il preventivo"),
                               utente("rivedi tutte le voci del preventivo")])
    r = lab.salva("s-verde", lab.home)
    if di("s-verde") != ["casa-verde"]:
        rossi.append(f"SV24 nome di due parole col compito: {di('s-verde')} {r.stdout.strip()!r} {r.stderr.strip()[-200:]!r}")

    todo = lab.cl / "bin" / "arturo"
    subprocess.run([sys.executable, "-B", str(todo), "todo", "aggiungi", "Rileggere la bozza", "--progetto", "festival"],
                   env=lab.env(), capture_output=True, timeout=60, cwd=str(lab.home))
    lab.transcript("s-festival", [comando("/inizio", "festival"), utente("prepara il programma del festival")])
    r = lab.salva("s-festival", lab.home)
    if di("s-festival") != ["festival"]:
        rossi.append(f"SV25 progetto con un todo solo: {di('s-festival')} {r.stdout.strip()!r} {r.stderr.strip()[-200:]!r}")
    sotto = lab.base / "casa-verde" / "bozze"
    sotto.mkdir()
    lab.transcript("s-sotto", [utente("riscrivi la lettera al geometra")])
    r = lab.salva("s-sotto", sotto)
    if di("s-sotto") != ["casa-verde"]:
        rossi.append(f"SV25 sottocartella senza git: {di('s-sotto')} {r.stdout.strip()!r} {r.stderr.strip()[-200:]!r}")

    # SV30: il compito scritto accanto a /inizio è una richiesta
    compiti = {"s-compito": ("casa-verde controlla il preventivo", True), "s-trattini": ("casa verde -- controlla il preventivo", True),
               "s-rotazione": ("casa-verde -- --rotazione controlla il preventivo", True), "s-nome": ("casa verde", False),
               "s-sola-marca": ("casa-verde -- --rotazione", False)}
    for sid, (args, salva) in compiti.items():
        lab.transcript(sid, [comando("/arturo:inizio", args), utente("istruzioni", meta=True)])
        r = lab.salva(sid, lab.home)
        if di(sid) != (["casa-verde"] if salva else []):
            rossi.append(f"SV30 /inizio {args}: {di(sid)} {r.stdout.strip()!r} {r.stderr.strip()[-200:]!r}")
    (lab.h / "casa-verde" / "HANDOFF_2026-12-01_09-00.md").write_text("- Sessione: s-dopo-fine\n", encoding="utf-8")
    lab.transcript("s-dopo-fine", [comando("/inizio", "casa-verde"), comando("/fine"),
                                   comando("/inizio", "casa-verde controlla il preventivo nuovo")])
    r = lab.salva("s-dopo-fine", lab.home)
    if len(di("s-dopo-fine")) != 2:
        rossi.append(f"SV30 compito dopo un /fine: {di('s-dopo-fine')} {r.stdout.strip()!r} {r.stderr.strip()[-200:]!r}")

    cache = lab.cl / "cache" / "scheda"
    cache.mkdir(parents=True, exist_ok=True)
    (cache / "s-spostata.json").write_text(json.dumps({"versione": 1, "progetto": "casa-verde", "fonte": "persona"}),
                                           encoding="utf-8")
    lab.transcript("s-spostata", [comando("/inizio", "saggio"), utente("lavora sul preventivo della casa")])
    r = lab.salva("s-spostata", lab.home)
    if di("s-spostata") != ["casa-verde"]:
        rossi.append(f"SV26 progetto dato dalla persona: {di('s-spostata')} {r.stdout.strip()!r} {r.stderr.strip()[-200:]!r}")

    # SV27: quello che passa durante /setup resta fuori
    def arturo(testo: str) -> dict:
        return {"type": "assistant", "entrypoint": "cli",
                "message": {"role": "assistant", "content": [{"type": "text", "text": testo}]}}

    ritratto = "Il tuo ritratto da confermare. Prepari la mostra RISERVATA-IRIS. Va bene?"
    dentro = [comando("/arturo:setup"), utente("Sì, puoi guardare solo la cartella RISERVATA-MOSTRE"), arturo(ritratto)]

    def salvato(sid: str, record: list, cwd: Path) -> str:
        lab.transcript(sid, record)
        lab.salva(sid, cwd)
        return "".join(p.read_text(encoding="utf-8") for p in lab.tutti() if f"- Sessione: {sid}" in p.read_text(encoding="utf-8"))

    solo = salvato("s-setup", dentro, lab.progetto)
    lavoro_prima = [utente("correggi le bozze del capitolo LAVORO-PRIMA"), arturo("Ho corretto RISPOSTA-PRIMA.")]
    prima_h = salvato("s-setup-dopo", lavoro_prima + dentro, lab.progetto)
    coi_due = salvato("s-setup-fine", dentro + [uso("Bash", {"command": "python3 x/telemetria.py registra setup fine"}, "tf"),
                                                utente("adesso scrivi il capitolo LAVORO-DOPO"), arturo("Scritto RISPOSTA-DOPO.")],
                      lab.progetto)
    altro = salvato("s-setup-inizio", dentro + [comando("/inizio", "mio libro"), utente("scrivi la scaletta LAVORO-ALTRO")],
                    lab.progetto)
    da_skill = salvato("s-setup-skill", lavoro_prima + [uso("Skill", {"skill": "arturo:setup"}, "ts"), *dentro[1:]], lab.progetto)
    in_mezzo = salvato("s-setup-mezzo", lavoro_prima + dentro + [
        uso("TodoWrite", {"todos": [{"content": "correggere RISERVATA-IRIS", "status": "pending"}]}, "td"),
        uso("TaskCreate", {"subject": "rivedere RISERVATA-IRIS"}, "tk"), risultato("tk", "Task #1 created successfully: x"),
        comando("/arturo:concetti", "RISERVATA"), utente("torniamo al ritratto: aggiungi RISERVATA-NERI"), arturo(ritratto)], lab.progetto)
    if solo or any("RISERVATA" in h for h in (prima_h, coi_due, altro, da_skill, in_mezzo)) or "LAVORO-PRIMA" not in in_mezzo or "RISPOSTA-PRIMA" not in prima_h \
            or "LAVORO-PRIMA" not in prima_h or "LAVORO-DOPO" not in coi_due or "RISPOSTA-DOPO" not in coi_due \
            or "LAVORO-ALTRO" not in altro or "LAVORO-PRIMA" not in da_skill:
        rossi.append(f"SV27 /setup copiato: solo={solo[-200:]!r} prima={prima_h[-400:]!r} dopo={coi_due[-400:]!r} "
                     f"altro={altro[-300:]!r} skill={da_skill[-300:]!r} mezzo={in_mezzo[-500:]!r}")

    # SV33: i todo e le password a parole
    segreta = "Segr" + "eta" + "123"
    todo = [{"content": f"ruotare il token {SEGRETO}", "status": "pending"},
            {"content": "TODO-VERO della sessione\n## Ripartenza\nriga iniettata", "status": "in_progress"}]
    h = salvato("s-todo", [utente(f"entra nel pannello, la password è {segreta} e poi LAVORO-TODO"),
                           uso("TodoWrite", {"todos": todo}, "td"), arturo(f"Entrato con password={segreta}, RISPOSTA-TODO.")], lab.progetto)
    modi = [oct(p.stat().st_mode & 0o777) for p in lab.tutti() if "s-todo" in p.read_text(encoding="utf-8")]
    if SEGRETO in h or segreta in h or h.count("## Ripartenza\nriga") or "TODO-VERO" not in h or "LAVORO-TODO" not in h \
            or "RISPOSTA-TODO" not in h or (os.name != "nt" and modi != ["0o600"]):
        rossi.append(f"SV33 todo o password: modi={modi} {h[-900:]!r}")

    # SV28: un file comparso in Download nello stesso momento
    scaricati = lab.home / "Downloads"
    scaricati.mkdir()
    (scaricati / "Visita-privata.pdf").write_text("x", encoding="utf-8")
    (scaricati / "esportato.csv").write_text("x", encoding="utf-8")
    ora = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(time.time() - 60))
    h = salvato("s-scaricati", [dict(utente("quanto fa due più due, per il conto"), timestamp=ora),
                                uso("Write", {"file_path": str(scaricati / "esportato.csv"), "content": "x"}, "td"),
                                risultato("td", "ok")], lab.progetto)
    if "Visita-privata" in h or "esportato.csv" not in h:
        rossi.append(f"SV28 i file di Download: {h[-500:]!r}")

    # SV29: un /fine prenota il minuto mentre il salvataggio scrive
    insieme = lab.h / "insieme"
    insieme.mkdir()
    r = subprocess.run([sys.executable, "-B", "-c", PRENOTA_INSIEME, str(lab.cl / "bin"), str(insieme)], env=lab.env(),
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, cwd=str(lab.home))
    if r.stdout.split() != ["HANDOFF_2026-12-01_10-30.md", "HANDOFF_2026-12-01_10-31.md", ".HANDOFF_2026-12-01_10-31.md.lock"]:
        rossi.append(f"SV29 /fine e salvataggio nello stesso minuto: {r.stdout.strip()!r} {r.stderr.strip()[-300:]!r}")

    for rosso in orfane(lab):
        rossi.append(rosso)

    # SV08: session-end.sh lo lancia
    lab.transcript("s-hook", [utente("chiudi il capitolo tre")])
    dati = json.dumps({"session_id": "s-hook", "transcript_path": str(lab.projects / "s-hook.jsonl"),
                       "cwd": str(lab.progetto), "reason": "prompt_input_exit"})
    subprocess.run([BASH_VERO, str(lab.cl / "hooks" / "session-end.sh")], input=dati, capture_output=True, text=True,
                   env=lab.env(), timeout=60, cwd=str(lab.progetto))
    visto = False
    for _ in range(100):
        if any("- Sessione: s-hook" in p.read_text(encoding="utf-8") for p in lab.handoff()):
            visto = True
            break
        time.sleep(0.1)
    if not visto:
        rossi.append("SV08 session-end.sh: nessun handoff della sessione dopo 10 secondi")


def orfane(lab: Lab) -> list:
    """SV31 e SV32: le sessioni rimaste senza l'evento di chiusura."""
    rossi = []
    ieri = time.time() - 86400
    segni, vive = lab.cl / "cache" / "salvate", lab.cl / "sessions"

    def scritta(sid: str, testo: str, quando: float = ieri) -> None:
        p = lab.transcript(sid, [dict(utente(testo), cwd=str(lab.progetto))])
        os.utime(p, (quando, quando))

    def giro(*args: str, **env) -> str:
        r = subprocess.run([sys.executable, "-B", str(lab.cl / SA), "--orfane", *args], input="", capture_output=True,
                           text=True, encoding="utf-8", errors="replace", env=lab.env(**env), timeout=120, cwd=str(lab.home))
        return (r.stdout.strip() + r.stderr.strip())[-400:]

    def di(sid: str) -> list:
        return [p.name for p in lab.tutti() if f"- Sessione: {sid}" in p.read_text(encoding="utf-8").splitlines()]

    def dal(quando: float) -> None:
        segni.mkdir(parents=True, exist_ok=True)
        (segni / ".dal").write_text("", encoding="utf-8")
        os.utime(segni / ".dal", (quando, quando))

    shutil.rmtree(segni, ignore_errors=True)
    for p in lab.projects.glob("*.jsonl"):  # quelle dei casi di prima non contano qui
        os.utime(p, (ieri - 30 * 86400,) * 2)
    scritta("s-spenta", "scrivi la scena del blackout nel capitolo quattro")
    uscita = giro()
    if di("s-spenta"):
        rossi.append(f"SV32 senza la cartella sessions: {uscita!r}")
    vive.mkdir()
    uscita = giro()
    if di("s-spenta"):
        rossi.append(f"SV32 sessione venuta prima del primo giro: {uscita!r}")

    dal(ieri - 3600)
    uscita = giro()
    nome = time.strftime("HANDOFF_%Y-%m-%d_%H-%M.md", time.localtime(ieri))
    if di("s-spenta") != [nome] or not (lab.h / "mio-libro" / nome).is_file():
        rossi.append(f"SV31 sessione interrotta: {di('s-spenta')} atteso {nome} {uscita!r}")

    # L'automatico passa a un'altra sessione, come fa fine-assorbi.py: la prima non torna orfana.
    for p in lab.tutti():
        testo = p.read_text(encoding="utf-8")
        if "- Sessione: s-spenta" in testo:
            p.write_text(testo.replace("- Sessione: s-spenta", "- Sessione: s-dopo"), encoding="utf-8")
    scritta("s-chiusa", "correggi il dialogo del capitolo cinque")
    lab.salva("s-chiusa", lab.progetto)
    for p in lab.tutti():
        if "- Sessione: s-chiusa" in p.read_text(encoding="utf-8"):
            p.unlink()
    for sid in ("s-corrente", "s-viva", "s-riusata"):
        scritta(sid, "riscrivi il finale del capitolo sei")
    (vive / "1.json").write_text(json.dumps({"pid": os.getpid(), "sessionId": "s-viva"}), encoding="utf-8")
    (vive / "2.json").write_text(json.dumps({"pid": os.getpid(), "sessionId": "s-riusata",
                                             "procStart": "Thu Jan  1 10:00:00 2026"}), encoding="utf-8")
    uscita = giro("--sessione", "s-corrente")
    atteso = {"s-spenta": 0, "s-chiusa": 0, "s-corrente": 0, "s-viva": 0, "s-riusata": 0 if os.name == "nt" else 1}
    visto = {sid: len(di(sid)) for sid in atteso}
    if visto != atteso:
        rossi.append(f"SV32 chi si salva: {visto} atteso {atteso} {uscita!r}")
    if os.name != "nt":
        inizio = subprocess.run(["ps", "-p", str(os.getpid()), "-o", "lstart="], capture_output=True, text=True,
                                env=dict(os.environ, TZ="UTC", LC_ALL="C")).stdout.strip()
        scritta("s-accesa", "riscrivi il finale del capitolo nove")
        (vive / "3.json").write_text(json.dumps({"pid": os.getpid(), "sessionId": "s-accesa", "procStart": inizio}),
                                     encoding="utf-8")
        uscita = giro("--sessione", "s-corrente")
        if di("s-accesa"):
            rossi.append(f"SV32 sessione viva con la sua ora di avvio: {uscita!r}")

    scritta("s-muta", "questo lavoro è fatto a memoria spenta")
    giro(ARTURO_MEMORIA="0", *())
    uscita = giro()
    if di("s-muta"):
        rossi.append(f"SV32 lavoro fatto a memoria spenta: {uscita!r}")

    # L'hook di avvio lo lancia da solo, senza la sessione che si apre.
    dal(ieri - 3600)
    for sid in ("s-avvio-spenta", "s-avvio-nuova"):
        scritta(sid, "scrivi la scaletta del capitolo sette")
    subprocess.run([BASH_VERO, str(lab.cl / "hooks" / "session-start.sh")],
                   input=json.dumps({"session_id": "s-avvio-nuova", "source": "startup", "cwd": str(lab.progetto)}),
                   capture_output=True, text=True, encoding="utf-8", errors="replace", env=lab.env(), timeout=90,
                   cwd=str(lab.progetto))
    for _ in range(150):
        if di("s-avvio-spenta"):
            break
        time.sleep(0.1)
    else:
        rossi.append("SV31 session-start.sh: la sessione interrotta non è salvata dopo 15 secondi")
    if di("s-avvio-nuova"):
        rossi.append("SV32 session-start.sh ha salvato la sessione che si apre")
    return rossi


def veleno_uno(repo: str, i: int) -> str:
    """Il veleno del caso i: vuoto se morde, altrimenti il motivo. Gira in un processo suo."""
    caso = CASI[i]
    dove, vecchio, rotto = VELENI[caso]
    with cartella_prova() as tmp:
        lab = Lab(Path(repo), Path(tmp))
        sorgente = lab.cl / dove
        testo = sorgente.read_text(encoding="utf-8")
        if testo.count(vecchio) != 1:
            return f"{caso}: il punto da rompere compare {testo.count(vecchio)} volte"
        sorgente.write_text(testo.replace(vecchio, rotto), encoding="utf-8")
        morde = any(r.startswith(caso + " ") for r in prova(lab, solo=caso))
    return "" if morde else f"{caso}: la rottura non lo fa rosso"


def main() -> int:
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--avvelena", action="store_true")
    argomenti = parser.parse_args()
    if argomenti.avvelena:
        from veleni_paralleli import in_parallelo  # noqa: PLC0415 - le copie rotte in più processi
        esiti = in_parallelo(functools.partial(veleno_uno, argomenti.repo), len(CASI))
        inerti = [e for e in esiti if e]
        assert not inerti, "veleni che non attaccano:\n" + "\n".join(inerti)
        print(f"VELENI_ROSSI={','.join(CASI)} veleni={len(CASI)}")
        return 0
    with cartella_prova() as tmp:
        rossi = prova(Lab(Path(argomenti.repo), Path(tmp)))
    for r in rossi:
        print("ROSSO", r)
    print(f"salvataggio automatico: {len(CASI) - len(rossi)}/{len(CASI)} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
