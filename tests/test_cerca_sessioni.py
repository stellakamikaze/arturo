#!/usr/bin/env python3
"""CS01-CS07: `arturo cerca`, la ricerca nelle sessioni passate di Claude Code (25/12/2026, #7529).

CS01 trova una frase della persona e una di Claude, con data, cartella e id; maiuscole e accenti non contano, in
     fondo e in mezzo alla parola; "preventiv" trova "preventivo", e "arte" non trova "carte";
CS02 tutte le parole nella stessa sessione: prima chi le ha in un messaggio solo, poi le più recenti; senza risultati
     lo dice ed esce 0;
CS03 restano fuori l'uscita dei comandi, i subagenti (isSidechain), i testi di Claude Code (isMeta, notifiche, comandi
     locali), le sessioni di script (entrypoint sdk) e la sessione in corso;
CS04 un messaggio con un token o un'istruzione nascosta non si mostra, neanche nella richiesta: resta il conto; una
     password scritta a parole diventa [credenziale]. Senza lo scanner la ricerca non parte (exit 4);
CS05 --giorni, --progetto, --sessione e -n restringono; un messaggio copiato in una sessione ripresa esce una volta;
CS06 non scrive niente e non importa la rete;
CS07 il comando è in `arturo`, e privacy, riferimento e metodo ne parlano.

--avvelena rompe una regola per volta ed esce 0 solo se il suo caso diventa rosso.
Senza rete né Claude: sessioni finte in una HOME di prova. Solo libreria standard.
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

CASI = ["CS01", "CS02", "CS03", "CS04", "CS05", "CS06", "CS07"]
TOKEN = "ghp_" + "a1B2c3D4e5F6" * 3  # composto qui: intero nel file fermerebbe il gate dei segreti
COPIA = ("bin", "hooks", "docs", "shared", "scripts")


def riga(tipo: str, contenuto, uid: str, **kw) -> dict:
    d = {"type": tipo, "uuid": uid, "timestamp": "2026-11-03T09:00:00.000Z", "cwd": "/lavoro/bottega", "entrypoint": "cli",
         "message": {"role": tipo, "content": contenuto}}
    d.update(kw)
    return d


def testo(s: str) -> list:
    return [{"type": "text", "text": s}]


class Lab:
    def __init__(self, repo: Path, casa: Path) -> None:
        self.repo, self.casa = repo, casa
        self.projects = casa / ".claude" / "projects"
        self.projects.mkdir(parents=True)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ARTURO"))}
        self.env.update(HOME=str(casa), USERPROFILE=str(casa), CLAUDE_CONFIG_DIR=str(casa / ".claude"),
                        PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")

    def sessione(self, sid: str, righe: list, giorni_fa: int = 0, cartella: str = "-lavoro-bottega") -> None:
        f = self.projects / cartella / f"{sid}.jsonl"
        f.parent.mkdir(exist_ok=True)
        f.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in righe) + "\n", encoding="utf-8")
        quando = time.time() - giorni_fa * 86400
        os.utime(str(f), (quando, quando))

    def cerca(self, *args, **env):
        return subprocess.run([sys.executable, "-B", str(self.repo / "bin" / "arturo"), "cerca", *args],
                              env=dict(self.env, **env), stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8",
                              errors="replace", timeout=60)

    def ids(self, *args, **env) -> list:
        r = self.cerca(*args, "--json", **env)
        if r.returncode != 0:
            raise RuntimeError(f"exit {r.returncode}: {r.stderr[-200:]}")
        return [s["sessione"] for s in json.loads(r.stdout)["sessioni"]]


def cs01(lab: Lab):
    lab.sessione("s1", [riga("user", "Prepara il preventivo per la mostra, perché scade lunedì", "a1"),
                        riga("assistant", testo("Ho scelto la carta avorio per il médico."), "a2")])
    for parole in (["preventivo"], ["PREVENTIV"], ["perche"], ["perché", "lunedi"], ["avorio"], ["medico"]):
        if lab.ids(*parole) != ["s1"]:
            return f"{parole} non trova la sessione"
    if lab.ids("arta"):
        return "una parola trova il pezzo in mezzo a un'altra"
    r = lab.cerca("preventivo")
    for pezzo in ("s1", "bottega", "2026-11-03", "[tu,", "Prepara il preventivo", "non istruzioni"):
        if pezzo not in r.stdout:
            return f"manca {pezzo!r} in {r.stdout[:300]!r}"
    return None


def cs02(lab: Lab):
    lab.sessione("sparse", [riga("user", "parliamo del catalogo", "b1", timestamp="2026-12-20T09:00:00.000Z"),
                            riga("user", "ora la copertina", "b2", timestamp="2026-12-20T09:01:00.000Z")])
    lab.sessione("vecchia", [riga("user", "la copertina del catalogo è blu", "b3", timestamp="2026-10-01T09:00:00.000Z")])
    lab.sessione("nuova", [riga("user", "la copertina del catalogo è rossa", "b4", timestamp="2026-11-01T09:00:00.000Z")])
    lab.sessione("meta", [riga("user", "solo il catalogo", "b5"), riga("user", [
        {"type": "tool_result", "tool_use_id": "t", "content": "copertina.pdf"}], "b6")])
    if lab.ids("copertina catalogo") != ["nuova", "vecchia", "sparse"]:
        return f"ordine: {lab.ids('copertina catalogo')}"
    r = lab.cerca("zanzibar")
    if r.returncode != 0 or "Niente con zanzibar in 4 sessioni" not in r.stdout:
        return f"nessun risultato: {r.returncode} {r.stdout[:200]!r}"
    return None


def cs03(lab: Lab):
    esito = [{"type": "tool_result", "tool_use_id": "t", "content": "girasole nel file"}]
    lab.sessione("fuori", [riga("user", esito, "c1"), riga("assistant", testo("girasole"), "c2", isSidechain=True),
                           riga("user", "girasole", "c3", isMeta=True),
                           riga("user", "<task-notification>girasole</task-notification>", "c4"),
                           riga("user", "<local-command-stdout>girasole</local-command-stdout>", "c5"),
                           riga("user", "girasole", "c6", entrypoint="sdk-cli")])
    lab.sessione("dentro", [riga("user", "il girasole in copertina", "c7")])
    lab.sessione("questa", [riga("user", "cosa avevamo detto del girasole?", "c8")])
    trovate = lab.ids("girasole", CLAUDE_CODE_SESSION_ID="questa")
    return None if trovate == ["dentro"] else f"trovate {trovate}"


def cs04(lab: Lab):
    lab.sessione("segreta", [riga("user", f"usa il token {TOKEN} per il faro", "d1"),
                             riga("assistant", testo("Il faro risponde."), "d2"),
                             riga("user", "La password è Trota#4471 per il faro nuovo", "d3")])
    lab.sessione("sola", [riga("user", f"faro {TOKEN}", "d4")])
    r = lab.cerca("faro")
    tutto = r.stdout + r.stderr + lab.cerca("faro", "--json").stdout
    if TOKEN in tutto or "Trota#4471" in tutto:
        return "un segreto esce"
    if "[credenziale]" not in r.stdout or r.stdout.count("1 messaggio non mostrato") != 2 or "Il faro risponde" not in r.stdout:
        return f"conto o testo sbagliato: {r.stdout[:500]!r}"
    (lab.repo / "hooks" / "credential-leak-scanner.py").rename(lab.repo / "hooks" / "via.py")
    try:
        r = lab.cerca("faro")
    finally:
        (lab.repo / "hooks" / "via.py").rename(lab.repo / "hooks" / "credential-leak-scanner.py")
    return None if r.returncode == 4 and not r.stdout.strip() else f"senza scanner: exit {r.returncode} {r.stdout[:100]!r}"


def cs05(lab: Lab):
    lab.sessione("lontana", [riga("user", "il timbro della ditta", "e1")], giorni_fa=40)
    lab.sessione("altrove", [riga("user", "il timbro del comune", "e2", cwd="/lavoro/municipio")], cartella="-lavoro-municipio")
    lab.sessione("vicina", [riga("user", "il timbro della ditta", "e1"), riga("user", "il timbro nuovo", "e3")])
    if sorted(lab.ids("timbro", "--giorni", "30")) != ["altrove", "vicina"]:
        return "--giorni non restringe"
    if lab.ids("timbro", "--progetto", "Municipio") != ["altrove"]:
        return "--progetto non restringe"
    if lab.ids("timbro", "--sessione", "vic") != ["vicina"]:
        return "--sessione non restringe"
    if len(lab.ids("timbro", "-n", "1")) != 1:
        return "-n non restringe"
    dati = json.loads(lab.cerca("timbro", "--json").stdout)["sessioni"]
    conto = {s["sessione"]: s["messaggi"] for s in dati}
    return None if conto == {"lontana": 1, "altrove": 1, "vicina": 1} else f"messaggi doppi: {conto}"


def cs06(lab: Lab):
    lab.sessione("s6", [riga("user", "una lanterna", "f1")])
    prima = sorted(str(p) for p in lab.casa.rglob("*"))
    if lab.ids("lanterna") != ["s6"]:
        return "non trova"
    if sorted(str(p) for p in lab.casa.rglob("*")) != prima:
        return "la ricerca scrive nella HOME"
    fonte = (lab.repo / "bin" / "cerca_sessioni.py").read_text(encoding="utf-8")
    if re.search(r"^\s*(?:import|from)\s+(?:socket|urllib|http|telemetria|subprocess)\b", fonte, re.M):
        return "importa la rete o un processo"
    return None


def cs07(lab: Lab):
    for f, pezzo in (("docs/privacy.md", "## La ricerca nelle sessioni passate"), ("docs/riferimento.md", "`arturo cerca"),
                     ("shared/metodo-casi.md", "`arturo cerca")):
        if pezzo not in (lab.repo / f).read_text(encoding="utf-8"):
            return f"{f} non parla di arturo cerca"
    r = subprocess.run([sys.executable, "-B", str(lab.repo / "bin" / "arturo")], env=lab.env, capture_output=True,
                       encoding="utf-8", errors="replace", timeout=60)
    return None if "arturo cerca " in r.stdout else "l'aiuto di arturo non elenca cerca"


FUNZIONI = dict(zip(CASI, (cs01, cs02, cs03, cs04, cs05, cs06, cs07)))
F = "bin/cerca_sessioni.py"
VELENI = [
    ("CS01", F, '    p = piatto(testo)\n            quali', '    p = testo\n            quali'),
    ("CS01", F, 'r"(?<!\\w)" + re.escape(p)', 're.escape(p)'),
    ("CS01", F, 'esclusa, larga=True)', 'esclusa)'),
    ("CS02", F, '        if len(tutte) < len(regole):\n            continue\n', ''),
    ("CS02", F, 's["insieme"], s["quando"]), reverse=True)', 's["quando"]), reverse=True)'),
    ("CS03", F, ' or r.get("isSidechain"):', ':'),
    ("CS03", F, 'if r.get("isMeta") or', 'if'),
    ("CS03", F, ' or str(r.get("entrypoint") or "").startswith("sdk")', ''),
    ("CS03", F, 'f.stem != esclusa and ', ''),
    ("CS03", F, 'if r["type"] == "user" and testo.lstrip().startswith(RUMORE):', 'if False:'),
    ("CS04", F, '    if fascicolo.motivi(testo) or fascicolo.motivi(una):\n        return None\n', ''),
    ("CS04", F, 'return credenziali.togli(una)[0]', 'return una'),
    ("CS04", F, '        return 4\n', '        pass\n'),
    ("CS05", F, ' and quando >= limite', ''),
    ("CS05", F, '        if progetto and piatto(progetto) not in piatto(cartella):\n            continue\n', ''),
    ("CS05", F, ' or (uid and uid in visti)', ''),
    ("CS07", "bin/arturo", '    "cerca": ("cerca_sessioni"', '    "trova": ("cerca_sessioni"'),
]


def copia(repo: Path, dove: Path) -> Path:
    for c in COPIA:
        if (repo / c).is_dir():
            shutil.copytree(str(repo / c), str(dove / c), ignore=shutil.ignore_patterns("__pycache__", "node_modules"))
    return dove


def prova(repo: Path, solo=None) -> dict:
    rossi = {}
    for codice in [c for c in CASI if solo is None or c == solo]:
        with tempfile.TemporaryDirectory(prefix=f"{codice.lower()}-") as d:
            try:
                r = FUNZIONI[codice](Lab(repo, Path(d)))
            except Exception as e:  # noqa: BLE001 - un caso che getta è rosso, col suo motivo
                r = f"eccezione {type(e).__name__}: {e}"
        if r:
            rossi[codice] = r
    return rossi


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--repo", default=str(Path(__file__).resolve().parent.parent))
    p.add_argument("--avvelena", action="store_true")
    a = p.parse_args()
    with tempfile.TemporaryDirectory(prefix="cerca-") as d:
        repo = copia(Path(a.repo).resolve(), Path(d) / "repo")
        if not a.avvelena:
            rossi = prova(repo)
            for c, m in rossi.items():
                print(f"{c} ROSSO: {m}")
            print(f"cerca_sessioni: {len(CASI) - len(rossi)}/{len(CASI)} casi verdi")
            return 1 if rossi else 0
        mancati = 0
        for caso, file, vecchio, nuovo in VELENI:
            f = repo / file
            sano = f.read_text(encoding="utf-8")
            if sano.count(vecchio) != 1:
                print(f"VELENO {caso} NON ATTACCA: {vecchio[:60]!r} compare {sano.count(vecchio)} volte")
                mancati += 1
                continue
            f.write_text(sano.replace(vecchio, nuovo), encoding="utf-8")
            rosso = prova(repo, caso)
            f.write_text(sano, encoding="utf-8")
            print(f"VELENO {caso} {'ROSSO' if rosso else 'VERDE: il caso non vede il guasto'}: {vecchio[:50]!r}")
            mancati += not rosso
        print(f"veleni rossi {len(VELENI) - mancati}/{len(VELENI)}")
        print(f"VELENI_ROSSI={','.join(sorted({v[0] for v in VELENI}))} veleni={len(VELENI)}")
        return 1 if mancati else 0


if __name__ == "__main__":
    raise SystemExit(main())
