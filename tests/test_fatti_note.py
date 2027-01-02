#!/usr/bin/env python3
"""FN01-FN05: i fatti non più veri nelle note, dentro `arturo memoria igiene` (25/12/2026, #7530).

FN01 un percorso sparito esce con la riga e la sessione che ha scritto la nota; uno vero no; uno spostato in una
     cartella vicina esce col posto nuovo, e con due posti possibili senza;
FN02 tace nel dubbio: segnaposto, asterischi, un altro computer, una riga che racconta come era prima, una sezione di
     storia, un blocco di codice, un percorso fuori dalla cartella della persona, un nome con uno spazio;
FN03 un comando di Arturo che non c'è esce, uno vero no;
FN04 un todo chiuso che la nota dice aperto esce; un todo aperto, uno che la nota dice chiuso e un numero di GitHub no;
FN05 la nota resta identica, e l'uscita leggibile dice cosa proporre alla persona.

--avvelena rompe una regola per volta ed esce 0 solo se il suo caso diventa rosso. Solo libreria standard.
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

CASI = ["FN01", "FN02", "FN03", "FN04", "FN05"]
COPIA = ("bin", "hooks", "docs", "shared", "scripts")
SESSIONE = "11111111-2222-3333-4444-555555555555"


class Lab:
    def __init__(self, repo: Path, casa: Path) -> None:
        self.repo, self.casa = repo, casa
        self.orsa = casa / ".claude"
        (self.orsa / "data" / "memory" / "reference").mkdir(parents=True)
        (casa / "Lavori").mkdir()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ARTURO"))}
        self.env.update(HOME=str(casa), USERPROFILE=str(casa), CLAUDE_CONFIG_DIR=str(self.orsa), ARTURO_MEMORIA="1",
                        PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")

    def arturo(self, *args) -> str:
        r = subprocess.run([sys.executable, "-B", str(self.repo / "bin" / "arturo"), *args], env=self.env, cwd=str(self.casa),
                           stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace", timeout=60)
        if r.returncode != 0:
            raise RuntimeError(f"{args[:2]}: exit {r.returncode} {r.stderr[-300:]}")
        return r.stdout

    def nota(self, corpo: str) -> Path:
        f = self.orsa / "data" / "memory" / "reference" / "nota-di-prova.md"
        f.write_text("---\nname: nota-di-prova\ndescription: una nota per il banco dei fatti\nmetadata:\n  type: reference\n"
                     f"  originSessionId: {SESSIONE}\n---\n\n{corpo}\n", encoding="utf-8")
        return f

    def fatti(self, corpo: str) -> list:
        self.nota(corpo)
        note = json.loads(self.arturo("memoria", "igiene", "--prova", "--json"))["fatti"]
        return [(f["cosa"], f["forse"], v["sessione"]) for v in note for f in v["fatti"]]


def cs(attesi: list, avuti: list):
    return None if attesi == avuti else f"attesi {attesi}, avuti {avuti}"


def fn01(lab: Lab):
    (lab.casa / "Lavori" / "vero.txt").write_text("x", encoding="utf-8")
    for d in ("clienti/mostra", "a/doppio", "b/doppio"):
        (lab.casa / "Lavori" / d).mkdir(parents=True)
    (lab.casa / "Lavori" / "clienti" / "mostra" / "testo.md").write_text("x", encoding="utf-8")
    return cs([("~/Lavori/sparito.txt", "", SESSIONE), ("~/Lavori/mostra/testo.md", "~/Lavori/clienti/mostra/testo.md", SESSIONE),
               ("~/Lavori/doppio", "", SESSIONE), ("~/Lavori/fai.py", "", SESSIONE)],
              lab.fatti("Il listino è `~/Lavori/sparito.txt`, i prezzi in `~/Lavori/vero.txt:12`.\n"
                        "Il testo è `~/Lavori/mostra/testo.md`.\nLe foto in `~/Lavori/doppio`.\nLancia `python3 ~/Lavori/fai.py --ora`."))


def fn02(lab: Lab):
    (lab.casa / "Lavori" / "Cartella Nuova").mkdir()
    return cs([], lab.fatti(
        "Ogni cliente ha `~/Lavori/<cliente>/scheda.md` e `~/Lavori/*.pdf`.\n"
        "Sul server sta in `~/Lavori/remoto.txt`, e con `ssh casa` si apre `~/Lavori/remoto2.txt`.\n"
        "Il file `~/Lavori/vecchio.txt` è stato tolto a marzo.\nLa cartella `~/Lavori/Cartella Nuova/x`.\n"
        "Il sito ha `/etc/nginx/sito.conf` e `~/DiscoStaccato/a.txt`.\n```\n`~/Lavori/codice.txt`\n```\n"
        "## Storia\nIl listino sta in `~/Lavori/storia.txt`."))


def fn03(lab: Lab):
    return cs([("arturo fantasma", "", SESSIONE)], lab.fatti("Usa `arturo fantasma --tutti`, oppure `arturo memoria stato`."))


def fn04(lab: Lab):
    for titolo in ("chiuso da poco", "ancora vivo", "chiuso e detto"):
        lab.arturo("todo", "aggiungi", titolo, "--progetto", "prova", "--forza")
    lab.arturo("todo", "fatto", "1")
    lab.arturo("todo", "fatto", "3")
    return cs([("#1", "", SESSIONE)], lab.fatti(
        "Il listino aspetta il todo #1.\nLa copertina aspetta il todo #2.\nIl todo #3 è chiuso, resta la stampa.\n"
        "Aspetta la PR #3 del sito."))


def fn05(lab: Lab):
    f = lab.nota("Il listino è `~/Lavori/sparito.txt`.")
    prima = f.read_bytes()
    r = lab.arturo("memoria", "igiene")
    if f.read_bytes() != prima:
        return "l'igiene ha cambiato la nota"
    for pezzo in ("Note con un fatto che non risulta più: 1", "~/Lavori/sparito.txt non esiste", SESSIONE,
                  "tieni, aggiorna, unisci o archivia"):
        if pezzo not in r:
            return f"manca {pezzo!r}: {r[-500:]!r}"
    return None


FUNZIONI = dict(zip(CASI, (fn01, fn02, fn03, fn04, fn05)))
F = "bin/fatti_note.py"
VELENI = [
    ("FN01", F, "v not in visti and sparito(v, casa)", "v not in visti"),
    ("FN01", F, "    if len(trovati) != 1:\n", "    if not trovati:\n"),
    ("FN01", F, '    return m.group(1) if m else ""', '    return ""'),
    ("FN02", F, "if not SEGNAPOSTO.search(v) and v not in fuori:", "if v not in fuori:"),
    ("FN02", F, "            if not ALTROVE.search(r):\n", "            if True:\n"),
    ("FN02", F, '        if not STORIA.search(APICI.sub(" ", r)):\n', "        if True:\n"),
    ("FN02", F, "        if not codice and not storia:\n", "        if not storia:\n"),
    ("FN02", F, "        if not codice and not storia:\n", "        if not codice:\n"),
    ("FN02", F, "or not (casa / dentro.parts[0]).exists()", "or False"),
    ("FN02", F, "any(n.startswith(p.name + \" \")", "any(False"),
    ("FN03", F, "c.group(1) not in comandi and", ""),
    ("FN04", F, "        if chiusi and APERTO.search(r)", "        if False and APERTO.search(r)"),
    ("FN04", F, " and not CHIUSO.search(r):", ":"),
    ("FN04", F, "if m.group(1) in chiusi and", "if"),
    ("FN04", F, r"\b(?:todo|task|compito)\s+(?:n\.\s*)?#", r"#"),
    ("FN05", "bin/memoria.py", '    if e["fatti"]:\n', "    if False:\n"),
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
                r = FUNZIONI[codice](Lab(repo, Path(os.path.realpath(d))))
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
    with tempfile.TemporaryDirectory(prefix="fatti-") as d:
        repo = copia(Path(a.repo).resolve(), Path(d) / "repo")
        if not a.avvelena:
            rossi = prova(repo)
            for c, m in rossi.items():
                print(f"{c} ROSSO: {m}")
            print(f"fatti_note: {len(CASI) - len(rossi)}/{len(CASI)} casi verdi")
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
