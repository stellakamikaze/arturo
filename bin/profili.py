#!/usr/bin/env python3
"""arturo profili: avvisa quando una config di Claude Code usa file di un'altra config (#7120).

  arturo profili controlla [--json]   i collegamenti della config verso fuori, con dove portano
  arturo profili riga                 per session-start.sh: la riga PROFILI, o niente

Nasce il 2/12/2026 dal caso di un tester con due config sullo stesso computer: una personale e una
dell'azienda (CLAUDE_CONFIG_DIR). La config dell'azienda aveva collegamenti simbolici verso il CLAUDE.md e
la cartella personale/ dell'altra: i testi personali entravano nelle sessioni dell'account aziendale.

Il controllo guarda CLAUDE.md, personale/, data/, data/memory/, skills/, commands/, agents/, projects/ e la
memoria nativa di ogni progetto (projects/*/memory). Per ognuno risolve il percorso vero, collegamenti
compresi. Un percorso che esce dalla radice della config si divide in due casi:
- dentro un'altra config di Claude Code: è l'avviso. La riga PROFILI esce all'avvio e controlla esce 1;
- altrove (un repository dove sviluppi una skill, una cartella di note): controlla lo elenca e basta.
Un'altra config è una cartella con projects/ e, accanto, settings.json o history.jsonl. La home non conta:
la config predefinita tiene lì .claude.json, ma la config vera è ~/.claude.

Due config dello stesso committente possono condividere file apposta. Le eccezioni stanno in
<config>/arturo/collegamenti-ammessi.txt: un percorso per riga (anche con ~), # per i commenti. Un bersaglio
dentro un percorso ammesso non dà avviso. Solo libreria standard, Python 3.8 o successivo.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional

sys.path.insert(0, str(Path(os.path.realpath(__file__)).parent.parent / "hooks"))
from radici import _corto, comando_arturo, radice_orsa  # noqa: E402

# Le parti della config dove un collegamento porta testi dentro le sessioni. Le ricorsive si visitano fino a
# PROFONDITA livelli; le puntuali solo loro stesse.
RICORSIVE = ("personale", "data/memory", "skills", "commands", "agents")
PUNTUALI = ("CLAUDE.md", "data", "projects")
PROFONDITA = 6
TETTO_VOCI = 20000  # all'avvio il controllo resta sotto il decimo di secondo anche con una memoria grande
AMMESSI = "collegamenti-ammessi.txt"

USO = __doc__.split("\n\n")[1]


def reale(percorso: str) -> str:
    return os.path.normcase(os.path.realpath(percorso))


def dentro(figlio: str, padre: str) -> bool:
    return figlio == padre or figlio.startswith(padre.rstrip(os.sep) + os.sep)


def config_di(bersaglio: str, radice: str) -> Optional[str]:
    """La radice dell'altra config di Claude Code che contiene `bersaglio`, o None."""
    cartella = bersaglio if os.path.isdir(bersaglio) else os.path.dirname(bersaglio)
    casa = reale(str(Path.home()))
    while True:
        # La home non conta: la config predefinita tiene .claude.json lì, fuori da ~/.claude.
        if cartella not in (radice, casa) and os.path.isdir(os.path.join(cartella, "projects")) and (
                os.path.isfile(os.path.join(cartella, "settings.json"))
                or os.path.isfile(os.path.join(cartella, "history.jsonl"))):
            return cartella
        sopra = os.path.dirname(cartella)
        if sopra == cartella:
            return None
        cartella = sopra


def ammessi(radice: Path) -> List[str]:
    try:
        righe = (radice / "arturo" / AMMESSI).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return []
    fuori = []
    for r in righe:
        r = r.strip()
        if r and not r.startswith("#"):
            fuori.append(reale(os.path.expanduser(r)))
    return fuori


def voci(radice: Path):
    """I percorsi da controllare: le parti puntuali, le ricorsive con tutto quello che contengono."""
    for rel in PUNTUALI:
        yield radice / rel
    progetti = radice / "projects"
    if progetti.is_dir():
        try:
            for p in sorted(progetti.iterdir()):
                yield p / "memory"
        except OSError:
            pass
    contate = 0
    for rel in RICORSIVE:
        base = radice / rel
        yield base
        if not base.is_dir() or base.is_symlink():
            continue
        livello0 = str(base).count(os.sep)
        for cartella, sotto, file in os.walk(str(base)):
            for nome in sotto + file:
                contate += 1
                if contate > TETTO_VOCI:
                    return
                # os.walk non segue i collegamenti: sotto una cartella vera, solo un collegamento porta fuori.
                voce = os.path.join(cartella, nome)
                if os.path.islink(voce):
                    yield Path(voce)
            if str(cartella).count(os.sep) - livello0 >= PROFONDITA:
                sotto[:] = []


def controlla(radice: Optional[Path] = None) -> Dict[str, list]:
    """{"altre_config": [...], "fuori": [...]}: ogni voce è {percorso, bersaglio, config?}."""
    radice = radice or radice_orsa()
    vera = reale(str(radice))
    eccezioni = ammessi(radice)
    altre, fuori, visti = [], [], set()
    for p in voci(radice):
        if not os.path.lexists(str(p)):
            continue
        bersaglio = reale(str(p))
        if dentro(bersaglio, vera):
            continue
        # Un collegamento più in alto (data -> altrove) porta fuori anche tutto ciò che sta sotto: si riporta
        # una volta, alla voce più in alto.
        if any(dentro(str(p), v) for v in visti):
            continue
        visti.add(str(p))
        if any(dentro(bersaglio, a) for a in eccezioni):
            continue
        voce = {"percorso": str(p.relative_to(radice)).replace(os.sep, "/"), "bersaglio": bersaglio}
        altra = config_di(bersaglio, vera)
        if altra:
            voce["config"] = altra
            altre.append(voce)
        else:
            fuori.append(voce)
    return {"altre_config": altre, "fuori": fuori}


def riga(radice: Optional[Path] = None) -> str:
    radice = radice or radice_orsa()
    altre = controlla(radice)["altre_config"]
    if not altre:
        return ""
    prima = altre[0]
    resto = f" (e altri {len(altre) - 1})" if len(altre) > 1 else ""
    return (f"PROFILI: la config {_corto(radice)} usa file di un'altra config di Claude Code: {prima['percorso']} "
            f"porta a {_corto(Path(prima['bersaglio']))}{resto}. Se le due config sono di account diversi (personale "
            f"e azienda), i testi dell'una entrano nelle sessioni dell'altra. Dillo alla persona una volta, all'inizio, "
            f"e mostrale l'elenco con: {comando_arturo()} profili controlla. Il collegamento lo toglie lei, dopo il suo sì.")


def stampa(esito: dict, radice: Path) -> None:
    altre, fuori = esito["altre_config"], esito["fuori"]
    if not altre and not fuori:
        print(f"Nessun collegamento fuori dalla config {_corto(radice)}.")
        return
    if altre:
        print(f"Usano file di un'altra config di Claude Code ({len(altre)}):")
        for v in altre:
            print(f"  {v['percorso']} -> {_corto(Path(v['bersaglio']))}   (config {_corto(Path(v['config']))})")
        print("Se le due config sono di account diversi, i testi dell'una entrano nelle sessioni dell'altra.\n"
              f"Togli il collegamento, oppure, se le config sono dello stesso committente, scrivi il percorso in "
              f"{_corto(radice / 'arturo' / AMMESSI)}.")
    if fuori:
        if altre:
            print()
        print(f"Portano fuori dalla config, non in un'altra config ({len(fuori)}):")
        for v in fuori:
            print(f"  {v['percorso']} -> {_corto(Path(v['bersaglio']))}")


def main(argv: List[str]) -> int:
    for flusso in (sys.stdout, sys.stderr):
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    comando = argv[0] if argv else ""
    if comando == "riga" and len(argv) == 1:
        testo = riga()
        if testo:
            print(testo)
        return 0
    if comando == "controlla" and argv[1:] in ([], ["--json"]):
        radice = radice_orsa()
        esito = controlla(radice)
        if argv[1:]:
            print(json.dumps({"config": str(radice), **esito}, ensure_ascii=False, indent=1))
        else:
            stampa(esito, radice)
        return 1 if esito["altre_config"] else 0
    print(USO, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
