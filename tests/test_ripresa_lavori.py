#!/usr/bin/env python3
"""Un lavoro chiuso senza /fine si ritrova al ritorno (#7504, 12/12/2026).

LS01 arturo contesto --avvio nella home e nella cartella dei progetti nomina gli ultimi lavori senza progetto: al
     massimo 3, degli ultimi 7 giorni, dal più recente, con la cartella e l'ultima richiesta.
LS02 in una cartella che non è un progetto nomina solo i lavori fatti lì.
LS03 dentro un progetto la riga SENZA PROGETTO non esce.
LS04 senza-progetto non è un progetto: arturo progetti e i nomi simili di /inizio la saltano.
LS05 hooks/memory-retrieve.py: "dove eravamo rimasti col preventivo di Rossi?" propone il salvataggio giusto, una
     volta per sessione. La riga non si conta come una nota proposta (bin/telemetria.py).
LS06 senza una frase di ripresa la stessa domanda non cerca negli handoff.
LS07 un testo lungo, un comando e un avviso di sistema non sono domande ad Arturo, anche se portano la frase.
LS08 il salvataggio di questa stessa sessione non si propone: è già nel contesto.
LS09 a memoria spenta non esce niente.
LS10 una parola nel nome del progetto pesa più della stessa parola nel testo di un altro.
LS11 una citazione in fondo a un handoff lungo non basta a proporlo.
LS12 la prenotazione di un nome (.HANDOFF_*.md.lock) resta fuori da git.

Veleno: --avvelena rompe nella copia di prova un punto per caso, ed esce 0 solo se ogni rottura fa rosso il suo caso.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CX, MR = "bin/contesto.py", "hooks/memory-retrieve.py"
# caso -> [(file, testo, testo rotto), ...]: ogni rottura da sola deve fare rosso il caso.
VELENI = {
    "LS01": [(CX, "        if data < limite or len(righe) >= MAX_SENZA_PROGETTO:", "        if data < limite:"),
             (CX, "        if data < limite or len(righe) >= MAX_SENZA_PROGETTO:", "        if len(righe) >= MAX_SENZA_PROGETTO:"),
             (CX, "        return righe_senza_progetto()\n", "        return []\n")],
    "LS02": [(CX, "        return righe_senza_progetto(cwd)\n", "        return righe_senza_progetto()\n"),
             (CX, "        return righe_senza_progetto(cwd)\n", "        return []\n")],
    "LS03": [(CX, "    righe = []\n    limite = (ts.oggi()", "    righe = righe_senza_progetto()\n    limite = (ts.oggi()")],
    "LS04": [(CX, "    return nomi - {SENZA_PROGETTO}", "    return nomi"),
             ("bin/progetti.py", " or d.name == cx.SENZA_PROGETTO", "")],
    "LS05": [(MR, "    lavori = lavori_salvati(prompt, session_id, seen, str(payload.get(\"cwd\") or \"\"))", "    lavori = []"),
             (MR, "        save_seen(state_file, [str(p) for p, _ in lavori])\n", ""),
             (MR, 'f"  → {mm.breve(p)}', 'f"  - {mm.breve(p)}')],
    "LS06": [(MR, " or not RIPRESA.search(prompt):", ":")],
    "LS07": [(MR, "len(prompt) > RIPRESA_MAX or ", ""), (MR, "            or COMANDO_DIGITATO.match(prompt) or not", "            or not"),
             (MR, "RIPRESA_MAX or SYSTEM_ENVELOPE.match(prompt)", "RIPRESA_MAX")],
    "LS08": [(MR, "            continue  # il lavoro di questa sessione", "            pass  # il lavoro di questa sessione")],
    "LS09": [(MR, "    if not mm.memoria_accesa():\n        return\n    raw", "    raw")],
    "LS10": [(MR, "(3 if w in nome else 2 if w in testa else 1)", "(2 if w in testa else 1)")],
    "LS11": [(MR, " or not any(w in testa for w in viste):", ":")],
    "LS12": [(".gitignore", "data/handoffs/**/.HANDOFF_*.lock\n", "")],
}
CASI = list(VELENI)
MARCA = "- Salvato: in automatico"
DOMANDA = "dove eravamo rimasti col preventivo di Rossi?"


class Lab:
    def __init__(self, repo: Path, tmp: Path):
        self.home = Path(os.path.realpath(tmp)) / "home"
        self.cl = self.home / ".claude"
        self.cl.mkdir(parents=True)
        for d in ("bin", "hooks"):
            shutil.copytree(str(repo / d), str(self.cl / d), ignore=shutil.ignore_patterns("__pycache__", "*.local"))
        shutil.copy(str(repo / ".gitignore"), str(self.cl / ".gitignore"))
        self.h = self.cl / "data" / "handoffs"
        self.base = self.home / "Documents" / "ClaudeCode"
        self.progetto = self.base / "mio-libro"
        self.semplice = self.home / "Documents" / "Preventivi"
        for d in (self.h, self.progetto, self.semplice):
            d.mkdir(parents=True)
        subprocess.run(["git", "init", "-q", str(self.progetto)], check=True, capture_output=True, env=self.env())

    def env(self, **extra) -> dict:
        e = {k: v for k, v in os.environ.items() if not k.startswith(("ARTURO_", "CLAUDE")) and k != "PROJECTS_BASE"}
        e.update(HOME=str(self.home), USERPROFILE=str(self.home), ARTURO_TELEMETRIA="0", ARTURO_MEMORIA="1",
                 ARTURO_AGGIORNAMENTI="manuali", PYTHONDONTWRITEBYTECODE="1", GIT_CONFIG_GLOBAL=os.devnull,
                 PROJECTS_BASE=str(self.base), PYTHONIOENCODING="utf-8")
        e.update(extra)
        return e

    def lancia(self, args: list, cwd: Path, dati: str = "", **extra) -> str:
        r = subprocess.run([sys.executable, "-B", *args], cwd=str(cwd), input=dati, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", env=self.env(**extra), timeout=60)
        return r.stdout + (f"\nERRORE {r.stderr[-400:]}" if "Traceback" in r.stderr else "")

    def salvato(self, slug: str, giorni: int, ora: str, richiesta: str, sid: str = "s-vecchia", cartella: str = "",
                coda: str = "") -> Path:
        giorno = dt.date.today() - dt.timedelta(days=giorni)
        f = self.h / slug / f"HANDOFF_{giorno.isoformat()}_{ora}.md"
        f.parent.mkdir(exist_ok=True)
        f.write_text(f"# Session Handoff\n## Progetto\n- Nome: {slug} / Status: salvato in automatico\n- Sessione: {sid}\n"
                     f"{MARCA}\n" + (f"- Cartella: {cartella}\n" if cartella else "") +
                     "## Ripartenza\nProssimo passo: riprendere da qui.\n## Ultime richieste\n"
                     f"1. {richiesta}\n{coda}", encoding="utf-8")
        return f

    def avvio(self, cwd: Path) -> str:
        return self.lancia([str(self.cl / CX), "--avvio"], cwd)

    def chiedi(self, prompt: str, sid: str, **extra) -> str:
        dati = json.dumps({"session_id": sid, "prompt": prompt, "cwd": str(self.home)})
        return self.lancia([str(self.cl / MR)], self.home, dati, **extra)


def prova(lab: Lab) -> list:
    rossi = []

    def serve(caso: str, vero, detto: str) -> None:
        if not vero:
            rossi.append(f"{caso} {detto}")

    lab.salvato("senza-progetto", 9, "10-00", "vecchia lettera alla banca", cartella="~")
    quattro = lab.salvato("senza-progetto", 3, "10-00", "elenco degli invitati alla festa", cartella="~")
    tre = lab.salvato("senza-progetto", 2, "10-00", "scrivi il preventivo per Rossi", cartella="~/Documents/Preventivi")
    due = lab.salvato("senza-progetto", 1, "10-00", "riordina le ricevute di casa", cartella="~")
    uno = lab.salvato("senza-progetto", 0, "00-01", "traduci il menu in inglese", cartella="~")
    for dove in (lab.home, lab.base):
        out = lab.avvio(dove)
        posti = [out.find(p.name) for p in (uno, due, tre)]
        serve("LS01", "SENZA PROGETTO:" in out and -1 not in posti and posti == sorted(posti) and out.count("HANDOFF_") == 3
              and quattro.name not in out and "in ~/Documents/Preventivi" in out and '"scrivi il preventivo per Rossi"' in out,
              f"da {dove.name} l'avvio non nomina i tre lavori più recenti: {out!r}")
    for f in (uno, due, tre):  # i tre più recenti cambiano cartella: resta nei 7 giorni solo quello del 3
        f.rename(f.with_suffix(".via"))
    out = lab.avvio(lab.home)
    serve("LS01", quattro.name in out and out.count("HANDOFF_") == 1, f"oltre 7 giorni un lavoro esce ancora: {out!r}")
    for f in (uno, due, tre):
        f.with_suffix(".via").rename(f)
    out = lab.avvio(lab.semplice)
    serve("LS02", tre.name in out and out.count("HANDOFF_") == 1, f"una cartella semplice non nomina solo il suo: {out!r}")
    altra = lab.home / "Documents" / "Foto"
    altra.mkdir()
    out = lab.avvio(altra)
    serve("LS02", out.strip() == "", f"una cartella senza lavori salvati parla: {out!r}")
    libro = lab.salvato("mio-libro", 0, "00-02", "rileggi il capitolo tre")
    out = lab.avvio(lab.progetto)
    serve("LS03", libro.name in out and "SENZA PROGETTO" not in out, f"dentro un progetto: {out!r}")

    lab.lancia([str(lab.cl / "bin" / "index-rigenera.py"), "--scrivi"], lab.home)
    indice = (lab.h / "INDEX.md").read_text(encoding="utf-8")
    serve("LS04", "senza-progetto/" in indice, f"l'indice non ha la riga che questo caso deve far saltare: {indice!r}")
    out = lab.lancia([str(lab.cl / "bin" / "progetti.py"), "--json"], lab.home)
    serve("LS04", '"mio-libro"' in out and "senza-progetto" not in out, f"arturo progetti: {out[:600]!r}")
    out = lab.lancia([str(lab.cl / CX), "senza-progetti"], lab.home)
    simili = re.search(r"Progetti simili: (.*)", out)
    serve("LS04", simili and "senza-progetto" not in simili.group(1), f"/inizio propone senza-progetto: {out!r}")

    out = lab.chiedi(DOMANDA, "n1")
    riga = next((r for r in out.splitlines() if tre.name in r), "")
    serve("LS05", "LAVORI SALVATI:" in out and "scrivi il preventivo per Rossi" in riga and libro.name not in out,
          f"la domanda di ripresa non trova il salvataggio: {out!r}")
    serve("LS05", riga and not re.match(r"[ \t]+- \S+\.md(?=\s|$)", riga), f"la riga si conta come una nota: {riga!r}")
    out = lab.chiedi(DOMANDA, "n1")
    serve("LS05", "LAVORI SALVATI" not in out, f"lo stesso salvataggio esce due volte nella sessione: {out!r}")
    out = lab.chiedi("quanto costava il preventivo di Rossi?", "n2")
    serve("LS06", "LAVORI SALVATI" not in out, f"senza frase di ripresa: {out!r}")
    for nome, testo in (("testo lungo", DOMANDA + " preventivo Rossi" * 40), ("comando", f"/inizio {DOMANDA}"),
                        ("avviso di sistema", f"<task-notification>{DOMANDA}</task-notification>")):
        out = lab.chiedi(testo, "n3")
        serve("LS07", "LAVORI SALVATI" not in out, f"{nome}: {out!r}")
    out = lab.chiedi("dove eravamo rimasti con le ricevute di casa?", "s-vecchia")
    serve("LS08", "LAVORI SALVATI" not in out, f"propone il salvataggio di questa sessione: {out!r}")
    out = lab.chiedi(DOMANDA, "n4", ARTURO_MEMORIA="0")
    serve("LS09", out.strip() == "", f"a memoria spenta: {out!r}")

    # LS10: "trattoria" nel nome di un progetto, e nella richiesta di un altro più recente
    nome = lab.salvato("trattoria", 4, "09-00", "cambia gli orari della pagina")
    citata = lab.salvato("bolletta", 1, "09-00", "chiedi alla trattoria una copia")
    out = lab.chiedi("a che punto siamo con la trattoria?", "n5")
    serve("LS10", nome.name in out and (citata.name not in out or out.find(nome.name) < out.find(citata.name)),
          f"il progetto col nome giusto non viene per primo: {out!r}")
    fondo = lab.salvato("giardino", 1, "08-00", "pota le rose", coda="## Note\n" + "terra acqua sole\n" * 200 + "idraulico\n")
    out = lab.chiedi("dove eravamo rimasti con l'idraulico?", "n6")
    serve("LS11", fondo.name not in out, f"una citazione in fondo basta a proporlo: {out!r}")

    subprocess.run(["git", "init", "-q", str(lab.cl)], check=True, capture_output=True, env=lab.env())
    segno = "data/handoffs/mio-libro/.HANDOFF_2026-12-12_10-00.md.lock"
    r = subprocess.run(["git", "-C", str(lab.cl), "check-ignore", "-q", segno], capture_output=True, env=lab.env())
    serve("LS12", r.returncode == 0, f"git vede la prenotazione {segno}")
    return rossi


def main() -> int:
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--avvelena", action="store_true")
    argomenti = parser.parse_args()
    if argomenti.avvelena:
        inerti, quanti = [], 0
        for caso, rotture in VELENI.items():
            for n, (dove, vecchio, rotto) in enumerate(rotture, 1):
                quanti += 1
                with tempfile.TemporaryDirectory(prefix="arturo-ls-") as tmp:
                    lab = Lab(argomenti.repo, Path(tmp))
                    sorgente = lab.cl / dove
                    testo = sorgente.read_text(encoding="utf-8")
                    if testo.count(vecchio) != 1:
                        inerti.append(f"{caso}.{n}: il punto da rompere compare {testo.count(vecchio)} volte")
                        continue
                    sorgente.write_text(testo.replace(vecchio, rotto), encoding="utf-8")
                    if not any(r.startswith(caso + " ") for r in prova(lab)):
                        inerti.append(f"{caso}.{n}: la rottura non lo fa rosso")
        assert not inerti, "veleni che non attaccano:\n" + "\n".join(inerti)
        print(f"VELENI_ROSSI={','.join(CASI)} veleni={quanti}")
        return 0
    with tempfile.TemporaryDirectory(prefix="arturo-ls-") as tmp:
        rossi = prova(Lab(argomenti.repo, Path(tmp)))
    for r in rossi:
        print("ROSSO", r)
    caduti = {r.split(" ", 1)[0] for r in rossi}
    print(f"ripresa dei lavori salvati: {len(CASI) - len(caduti)}/{len(CASI)} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
