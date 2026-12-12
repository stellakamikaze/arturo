#!/usr/bin/env python3
"""arturo permessi: le regole della modalità auto che la persona dà a Claude, senza script scritti al momento.

  arturo permessi                                   le regole aggiunte dalla persona, numerate
  arturo permessi aggiungi "REGOLA" --parole "FRASE"
                                                    aggiunge REGOLA ad autoMode.allow di settings.json;
                                                    FRASE sono le parole con cui la persona l'ha chiesta
  arturo permessi togli N                           toglie la regola N dell'elenco

Nasce dalla revisione del 10/12/2026 (proposta 7). In modalità auto il classificatore di Claude Code decide se un
comando passa, e la leva è autoMode.allow: una frase in inglese che descrive l'azione e il suo confine. Quando la
persona diceva "fallo tu in autonomia", Claude scriveva ogni volta uno script nuovo che modificava settings.json
(tre volte fra il 21/11 e il 7/12). Qui c'è un modo solo, con copia di prima e controllo del JSON.

Le regole della persona finiscono con il segno FIRMA, la data e le sue parole: l'elenco le distingue da quelle di
Arturo, e il classificatore legge chi l'ha chiesta e quando. Le regole di Arturo non si toccano da qui.
Se autoMode.allow non c'è, nasce con "$defaults" in testa: senza, le regole di base di Claude Code sparirebbero.
Prima di scrivere, la copia di settings.json va in settings.json.prima-di-permessi.
Scrivi la regola in inglese, come le altre: dì l'azione, dove vale e cosa resta fuori (NOT covered: ...).

Solo libreria standard, Python 3.8 o successivo.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import sys
from pathlib import Path
from typing import List, Tuple

sys.path.insert(0, str(Path(os.path.realpath(__file__)).parent.parent / "hooks"))
from radici import radice_orsa, scrivi_atomico  # noqa: E402

FIRMA = "(Rule added by the user with arturo permessi on "
SEGNO = re.compile(r"\s*\(Rule added by the user with arturo permessi on (\d{4}-\d{2}-\d{2}): \"(.*)\"\)$")
MINIMO, MASSIMO = 20, 2000


class Errore(Exception):
    pass


def file_settings() -> Path:
    return radice_orsa() / "settings.json"


def leggi() -> dict:
    f = file_settings()
    if not f.exists():
        return {}
    try:
        dati = json.loads(f.read_text(encoding="utf-8-sig"))  # col BOM di Windows, come Claude Code
    except (OSError, ValueError) as e:
        raise Errore(f"{f} non è JSON valido ({e}): non scrivo niente. Correggilo prima.")
    if not isinstance(dati, dict):
        raise Errore(f"{f} non contiene un oggetto JSON: non scrivo niente.")
    return dati


def regole(dati: dict) -> List[str]:
    auto = dati.get("autoMode")
    allow = auto.get("allow") if isinstance(auto, dict) else None
    return allow if isinstance(allow, list) else []


def della_persona(dati: dict) -> List[Tuple[int, str]]:
    """(indice in allow, testo) delle regole con la firma della persona."""
    return [(i, r) for i, r in enumerate(regole(dati)) if isinstance(r, str) and SEGNO.search(r)]


def scrivi(dati: dict) -> None:
    # Il percorso vero: con settings.json collegamento simbolico, os.replace sul collegamento lo spezzerebbe
    # (come in impostazioni.py e sandbox.py). La copia di prima finisce accanto al file vero.
    f = Path(os.path.realpath(str(file_settings())))
    testo = json.dumps(dati, ensure_ascii=False, indent=2) + "\n"
    json.loads(testo)
    if f.exists():
        shutil.copy2(f, f.with_name("settings.json.prima-di-permessi"))
    scrivi_atomico(f, testo)
    json.loads(f.read_text(encoding="utf-8"))


def elenco() -> int:
    voci = della_persona(leggi())
    if not voci:
        print("Nessuna regola aggiunta da te. Le regole di Arturo restano in autoMode.allow di settings.json.")
        return 0
    for n, (_, r) in enumerate(voci, 1):
        m = SEGNO.search(r)
        print(f"{n}. {r[:m.start()].strip()}")
        print(f"   il {m.group(1)}, con le parole: \"{m.group(2)}\"")
    return 0


def aggiungi(regola: str, parole: str) -> int:
    regola, parole = " ".join(regola.split()), " ".join(parole.split()).replace('"', "'")
    if not MINIMO <= len(regola) <= MASSIMO:
        raise Errore(f"la regola va da {MINIMO} a {MASSIMO} caratteri: dì l'azione, dove vale e cosa resta fuori.")
    if not parole:
        raise Errore("manca --parole: le parole con cui la persona ha chiesto il permesso.")
    dati = leggi()
    auto = dati.setdefault("autoMode", {})
    if not isinstance(auto, dict):
        raise Errore("autoMode in settings.json non è un oggetto: non scrivo niente.")
    allow = auto.get("allow")
    if not isinstance(allow, list):
        allow = auto["allow"] = ["$defaults"]
    # Uguale, o la stessa regola con la firma: una regola che è solo l'inizio di un'altra più lunga è diversa.
    if any(isinstance(r, str) and (r == regola or r.startswith(f"{regola} {FIRMA}")) for r in allow):
        print("Già presente: niente da fare.")
        return 0
    allow.append(f"{regola} {FIRMA}{dt.date.today().isoformat()}: \"{parole}\")")
    scrivi(dati)
    print(f"Aggiunta come regola {len(della_persona(dati))}. Vale dal prossimo comando, in questa sessione e nelle altre.")
    return 0


def togli(n: str) -> int:
    dati = leggi()
    voci = della_persona(dati)
    if not n.isdigit() or not 1 <= int(n) <= len(voci):
        raise Errore(f"il numero va da 1 a {len(voci)}: lancia arturo permessi per l'elenco." if voci
                     else "non ci sono regole tue da togliere.")
    indice, testo = voci[int(n) - 1]
    del dati["autoMode"]["allow"][indice]
    scrivi(dati)
    print(f"Tolta: {testo[:SEGNO.search(testo).start()].strip()[:120]}")
    return 0


def main(argv: List[str]) -> int:
    try:
        if not argv or argv[0] in ("elenco", "stato"):
            return elenco()
        if argv[0] in ("-h", "--help", "aiuto"):
            print(__doc__.split("\n\n")[1])
            return 0
        if argv[0] == "aggiungi" and len(argv) >= 2:
            resto = argv[1:]
            parole = ""
            if "--parole" in resto:
                i = resto.index("--parole")
                parole = resto[i + 1] if i + 1 < len(resto) else ""
                resto = resto[:i] + resto[i + 2:]
            return aggiungi(" ".join(resto), parole)
        if argv[0] == "togli" and len(argv) == 2:
            return togli(argv[1])
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    except Errore as e:
        print(f"Errore: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252 (#7451)
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
