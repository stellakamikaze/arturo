#!/usr/bin/env python3
"""arturo browser: quale profilo di Chrome usa quale account, per non agire in quello sbagliato.

  arturo browser                      la mappa: profilo, dominio dell'account, quando l'hai detto
  arturo browser ricorda "PROFILO" --dominio lavoro.it [--per "FOGLI E DRIVE"] [--device ID]
                                      scrive una riga; con lo stesso PROFILO la sostituisce
  arturo browser togli N              toglie la riga N
  arturo browser dimentica            cancella tutta la mappa

Nasce dalla segnalazione n. 75 (#5692): con tre Chrome collegati, Claude apriva un foglio di lavoro nel profilo
sbagliato. La mappa nasce solo dal sì della persona. Tiene il nome del profilo e il dominio dell'account, mai
l'indirizzo intero: un testo con la chiocciola è rifiutato. Sta in data/browser/mappa.json della config in uso,
fuori da git e dalla telemetria. Il deviceId è solo un suggerimento: Claude controlla l'account a ogni uso.

Solo libreria standard, Python 3.8 o successivo.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
from pathlib import Path
from typing import Dict, List

sys.path.insert(0, str(Path(os.path.realpath(__file__)).parent.parent / "hooks"))
from radici import radice_orsa, scrivi_atomico  # noqa: E402

DOMINIO = re.compile(r"^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")
OPZIONI = ("--dominio", "--per", "--device")
MASSIMO = 80


class Errore(Exception):
    pass


def file_mappa() -> Path:
    return radice_orsa() / "data" / "browser" / "mappa.json"


def leggi() -> List[Dict[str, str]]:
    f = file_mappa()
    if not f.exists():
        return []
    try:
        voci = json.loads(f.read_text(encoding="utf-8"))["profili"]
        if not isinstance(voci, list) or not all(isinstance(v, dict) and v.get("profilo") and v.get("dominio") for v in voci):
            raise ValueError("righe senza profilo o dominio")
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise Errore(f"{f} non si legge ({e}): non scrivo niente. \"arturo browser dimentica\" la cancella.")
    return voci


def scrivi(voci: List[Dict[str, str]]) -> None:
    f = file_mappa()
    f.parent.mkdir(parents=True, exist_ok=True)
    # Col plugin la config è un repository della persona, col suo .gitignore: la cartella si esclude da sola.
    ignora = f.parent / ".gitignore"
    if not ignora.exists():
        ignora.write_text("# La mappa dei profili di Chrome resta su questo computer.\n*\n", encoding="utf-8")
    scrivi_atomico(f, json.dumps({"profili": voci}, ensure_ascii=False, indent=2) + "\n")
    try:
        os.chmod(f, 0o600)
    except OSError:
        pass  # su Windows i permessi Unix non ci sono


def elenco() -> int:
    voci = leggi()
    if not voci:
        print("Nessun profilo di Chrome ricordato.")
        return 0
    for n, v in enumerate(voci, 1):
        print(f"{n}. {v['profilo']}: account {v['dominio']}" + (f", per {v['per']}" if v.get("per") else "")
              + f" (detto il {v.get('data', '?')}" + (f", deviceId {v['device']}" if v.get("device") else "") + ")")
    print("Controlla l'account collegato prima di agire: la mappa dice dove cominciare.")
    return 0


def ricorda(argv: List[str]) -> int:
    opzioni: Dict[str, str] = {}
    nomi: List[str] = []
    i = 0
    while i < len(argv):
        if argv[i] in OPZIONI:
            if i + 1 >= len(argv) or argv[i + 1].startswith("--"):
                raise Errore(f"manca il valore di {argv[i]}.")
            opzioni[argv[i][2:]] = " ".join(argv[i + 1].split())
            i += 2
        elif argv[i].startswith("--"):
            raise Errore(f"opzione sconosciuta: {argv[i]}")
        else:
            nomi.append(argv[i])
            i += 1
    profilo = " ".join(" ".join(nomi).split())
    if any("@" in x for x in [profilo, *opzioni.values()]):
        raise Errore("un indirizzo intero non entra nella mappa: scrivi solo il dominio, la parte dopo la chiocciola.")
    if not profilo:
        raise Errore("manca il nome del profilo di Chrome.")
    if any(len(x) > MASSIMO for x in [profilo, *opzioni.values()]):
        raise Errore(f"un testo supera i {MASSIMO} caratteri.")
    dominio = opzioni.get("dominio", "").lower()
    if not DOMINIO.match(dominio):
        raise Errore("--dominio vuole il dominio dell'account, per esempio lavoro.it o gmail.com.")
    voce = {"profilo": profilo, "dominio": dominio, "data": dt.date.today().isoformat()}
    voce.update({k: opzioni[k] for k in ("per", "device") if opzioni.get(k)})
    voci = leggi()
    posto = next((n for n, v in enumerate(voci) if v["profilo"].casefold() == profilo.casefold()), None)
    if posto is None:
        voci.append(voce)
    else:
        voci[posto] = voce
    scrivi(voci)
    print(f"Ricordato: {profilo}, account {dominio}.")
    return 0


def togli(numero: str) -> int:
    voci = leggi()
    if not numero.isdigit() or not 1 <= int(numero) <= len(voci):
        raise Errore(f"non c'è una riga {numero}: ce ne sono {len(voci)}.")
    v = voci.pop(int(numero) - 1)
    scrivi(voci)
    print(f"Tolto: {v['profilo']}.")
    return 0


def main(argv: List[str]) -> int:
    try:
        if not argv or argv[0] in ("elenco", "stato"):
            return elenco()
        if argv[0] in ("-h", "--help", "aiuto"):
            print(__doc__.split("\n\n")[1])
            return 0
        if argv[0] == "ricorda":
            return ricorda(argv[1:])
        if argv[0] == "togli" and len(argv) == 2:
            return togli(argv[1])
        if argv[0] == "dimentica" and len(argv) == 1:
            if file_mappa().exists():
                file_mappa().unlink()
            print("La mappa dei profili è vuota.")
            return 0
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
