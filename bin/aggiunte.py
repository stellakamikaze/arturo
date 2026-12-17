#!/usr/bin/env python3
"""arturo aggiunte: permessi e skill che servono solo a chi fa certi lavori, a gruppi (#7545).

  arturo aggiunte                    l'elenco: a chi serve ogni gruppo, cosa cambia, se è acceso o spento
  arturo aggiunte accendi NOME...    accende uno o più gruppi, col nome o col numero dell'elenco
  arturo aggiunte spegni NOME...     li spegne
  arturo aggiunte base               li spegne tutti
  arturo aggiunte base --se-nuova    lo stesso, ma solo se Arturo qui non ha ancora scritto niente: la usa /setup

Spegnere un gruppo toglie delle regole che consentono (autoMode.allow), e quei passi tornano al controllo di Claude
Code. Le guardie, le regole di blocco e le richieste di conferma non si toccano mai, accesi o spenti.

Il gruppo grafica non ha regole: è un plugin a parte, che si installa e si toglie (bin/plugin_aggiunti.py).

La scelta sta in ~/.claude/data/arturo-aggiunte.json, {"spente": [...]}. Senza il file i gruppi sono tutti accesi: chi
usava già Arturo non perde niente con l'aggiornamento. Le regole le scrive e le toglie `arturo impostazioni`, che
chiede qui quali lasciare fuori (bin/impostazioni.py, calcola). Una regola uguale scritta dalla persona resta sua.

Una regola si riconosce da come comincia, non dal posto che ha in settings.json: il banco AG01 controlla che ogni
inizio ne trovi una e una sola.

Solo libreria standard, Python 3.8 o successivo.
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import re
import sys
from pathlib import Path

sys.path.append(str(Path(os.path.realpath(__file__)).parent.parent / "hooks"))
from radici import radice_orsa, scrivi_atomico  # noqa: E402

GRUPPI = {
    "sviluppo": {
        "serve": "a chi scrive codice, siti o app",
        "cambia": "Claude pubblica un tuo sito, chiude le issue, unisce le pull request che ha aperto lui e lancia le "
                  "sue prove, con meno domande",
        "regole": (
            "Test-bench work inside the session scratchpad",
            "Copying a hook or ~/.claude/settings.json into the session scratchpad",
            "Deploying the user's own website or app",
            "In the user's own repositories, `git checkout -- <paths>`",
            "Closing, reopening, labelling or commenting on an issue or PR",
            "Merging a pull request with `gh pr merge <n>`",
        ),
    },
    "server": {
        "serve": "a chi ha un server suo, o più computer da amministrare",
        "cambia": "Claude entra nelle tue macchine con ssh, aggiorna i container e legge la diagnostica di Windows, con "
                  "meno domande",
        "regole": (
            "ssh and scp to the user's own machines",
            "On the user's own machines (Key internal services in the environment)",
            "Read-only system diagnostics on the user's own Windows machine",
        ),
    },
    "grafica": {
        "serve": "a chi mette diagrammi e figure in pagine, documenti o presentazioni",
        "cambia": "arrivano due skill, diagram-design per schemi e grafici e anatomy per le figure isometriche. È un "
                  "plugin a parte, circa 8 MB",
        "regole": (),
        "plugin": True,
    },
}


class Errore(Exception):
    """Un messaggio per la persona."""


def file_scelta(orsa: Path) -> Path:
    return orsa / "data" / "arturo-aggiunte.json"


def _note(nomi) -> list:
    """I soli gruppi che questa versione conosce, nell'ordine di GRUPPI."""
    return [g for g in GRUPPI if isinstance(nomi, list) and g in nomi]


def spente(orsa: Path, blocco: dict) -> list:
    """I gruppi spenti. Con un file che non si legge vale l'ultima scelta applicata, scritta nel blocco: un file rotto
    non deve riaccendere permessi né fermare le regole di blocco nuove."""
    try:
        dati = json.loads(file_scelta(orsa).read_text(encoding="utf-8-sig"))
        if isinstance(dati, dict) and isinstance(dati.get("spente"), list):
            return _note(dati["spente"])
    except FileNotFoundError:
        return []
    except (OSError, ValueError):
        pass
    return _note(blocco.get("spente"))


def con_regole(nomi) -> list:
    return [g for g in _note(nomi) if GRUPPI[g]["regole"]]


def di_gruppo(regola, nomi) -> bool:
    inizi = tuple(i for g in _note(nomi) for i in GRUPPI[g]["regole"])
    return isinstance(regola, str) and bool(inizi) and regola.startswith(inizi)


def _allow(settings: dict) -> list:
    auto = settings.get("autoMode")
    voci = auto.get("allow") if isinstance(auto, dict) else None
    return voci if isinstance(voci, list) else []


def regole(settings: dict, nomi) -> list:
    """Le regole dei gruppi `nomi` che ci sono in questi settings."""
    return [r for r in _allow(settings) if di_gruppo(r, nomi)]


def senza(settings: dict, via: list) -> dict:
    """I settings senza le regole `via` in autoMode.allow. Il resto non cambia."""
    if not any(r in via for r in _allow(settings)):
        return settings
    return dict(settings, autoMode=dict(settings["autoMode"], allow=[r for r in _allow(settings) if r not in via]))


def filtra(settings: dict, nomi) -> dict:
    """I settings senza le regole dei gruppi `nomi`."""
    return senza(settings, regole(settings, nomi))


# --- il comando ---

def _scegli(parole: list) -> list:
    nomi = list(GRUPPI)
    if parole in (["tutte"], ["tutti"]):
        return nomi
    scelti = []
    for parola in re.split(r"[\s,]+", " ".join(parole).strip().lower()):
        if parola.isdigit() and 1 <= int(parola) <= len(nomi):
            parola = nomi[int(parola) - 1]
        if parola not in GRUPPI:
            raise Errore(f"non c'è un'aggiunta \"{parola}\". Sono: "
                         + ", ".join(f"{i} {n}" for i, n in enumerate(nomi, 1)) + ", oppure tutte.")
        scelti.append(parola)
    return [n for n in nomi if n in scelti]


def elenco(imp, orsa: Path, clone: bool) -> int:
    blocco = {} if clone else imp._leggi(orsa / "data" / "arturo-impostazioni.lock")
    fuori = [] if clone else spente(orsa, blocco)
    print("Le aggiunte di Arturo: permessi e skill in più, per chi fa certi lavori.")
    for i, (nome, g) in enumerate(GRUPPI.items(), 1):
        stato = _plugin().stato(orsa) if g.get("plugin") and not clone else "spenta" if nome in fuori else "accesa"
        print(f"\n{i}. {nome}: {stato}\n"
              f"   Serve {g['serve']}.\n"
              f"   Da accesa: {g['cambia']}.")
    print("\nCon sviluppo o server spenti, quei passi li valuta il controllo di Claude Code, che può fermarsi a chiederti. "
          "Le protezioni di Arturo restano le stesse.")
    if clone:
        print("Qui Arturo è un clone in ~/.claude: le aggiunte sono tutte accese, e si scelgono solo col plugin.")
        return 0
    print("Si cambia con: arturo aggiunte accendi NOME, arturo aggiunte spegni NOME.")
    if isinstance(blocco.get("frammento"), dict) and con_regole(blocco.get("spente")) != con_regole(fuori):
        print("DA APPLICARE: l'ultima scelta non è ancora nelle impostazioni. Lancia: arturo impostazioni applica")
    return 0


def nuova(imp, orsa: Path) -> bool:
    """Vero se qui Arturo non ha ancora scritto niente e la persona non ha ancora scelto."""
    if any((orsa / "data" / n).exists() for n in ("arturo-impostazioni.lock", "arturo-aggiunte.json", "setup-fatto")):
        return False
    # Un settings.json arrivato da un altro computer ha già i permessi di Arturo: anche quella persona lo usava già.
    frammento = imp.locale(imp._leggi(imp.CODICE / "impostazioni" / "arturo.json"))
    return not imp.con_arturo_dentro(imp._leggi(orsa / "settings.json"), frammento)


def _plugin():
    sys.path.insert(0, str(Path(os.path.realpath(__file__)).parent))
    import plugin_aggiunti  # noqa: PLC0415 - legge questo modulo
    return plugin_aggiunti


def _cambia_plugin(orsa: Path, nomi: list, accendi: bool) -> int:
    """Installa o toglie il plugin dei gruppi che ne hanno uno. La scelta è già scritta: se adesso non riesce (senza
    rete, o dentro la sandbox, che non lascia scrivere la cartella dei plugin) la finisce l'avvio dopo."""
    if not any(GRUPPI[g].get("plugin") for g in nomi):
        return 0
    modulo = _plugin()
    rc = []
    occupato = modulo.agg.cmd_applica(
        orsa, occupato=modulo.agg.OCCUPATO, fare=lambda _r: rc.append((modulo.metti if accendi else modulo.togli)(orsa)) or 0)
    if rc == [0]:
        return 0
    if occupato == modulo.agg.OCCUPATO:
        print("GRAFICA: Arturo si sta aggiornando da un'altra sessione.", file=sys.stderr)
    if rc not in ([3], [4]):
        if accendi:
            modulo.da_rifare(orsa)
        print("GRAFICA: la scelta è segnata, e la finisce da solo l'avvio alla prossima apertura di Claude Code.",
              file=sys.stderr)
    return (rc or [1])[0]


def _applica(imp) -> tuple:
    """(esito, uscita, errori) di `arturo impostazioni applica`."""
    uscita, errori = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(uscita), contextlib.redirect_stderr(errori):
        esito = imp.main(["applica"])
    return esito, uscita.getvalue(), errori.getvalue()


def cambia(imp, orsa: Path, nomi: list, accendi: bool) -> int:
    blocco = imp._leggi(orsa / "data" / "arturo-impostazioni.lock")
    prima = spente(orsa, blocco)
    dopo = [g for g in GRUPPI if (g in prima and not (accendi and g in nomi)) or (not accendi and g in nomi)]
    file = file_scelta(orsa)
    com_era = file.read_bytes() if file.exists() else None
    scrivi_atomico(file, json.dumps({"spente": dopo}, ensure_ascii=False) + "\n")
    elencate, stato = ", ".join(nomi), "accese" if accendi else "spente"
    if not con_regole(nomi):
        print(f"AGGIUNTE: {stato} {elencate}.")
        return _cambia_plugin(orsa, nomi, accendi)
    if not isinstance(blocco.get("frammento"), dict):
        print(f"AGGIUNTE: {stato} {elencate}. I permessi di Arturo non sono ancora nelle impostazioni: li scrive /setup, "
              "con questa scelta.")
        return _cambia_plugin(orsa, nomi, accendi)
    esito, uscita, errori = _applica(imp)
    if esito not in (0, imp.DA_DECIDERE):
        if com_era is None:
            file.unlink()
        else:
            scrivi_atomico(file, com_era.decode("utf-8", "replace"))
        print(f"{errori.strip()}\nAGGIUNTE: la scelta è rimasta quella di prima.", file=sys.stderr)
        return 1
    for riga in (uscita + errori).splitlines():
        if riga.startswith(("TENUTA:", "DA DECIDERE:")):
            print(riga)
    print(f"AGGIUNTE: {stato} {elencate}. Le protezioni non cambiano.")
    ora = regole(imp._leggi(orsa / "settings.json"), nomi)
    if not accendi and ora:
        print(f"Regole rimaste di questi gruppi: {len(ora)}. C'erano già prima di Arturo, o le hai messe tu.")
    attese = regole(imp._leggi(imp.CODICE / "impostazioni" / "arturo.json"), nomi)
    mancano = [r for r in attese if r not in ora]
    if accendi and mancano:
        print(f"Regole che mancano: {len(mancano)}. Le avevi tolte tu da settings.json: per rimetterle spegni il gruppo "
              "e riaccendilo.")
    return _cambia_plugin(orsa, nomi, accendi)


def main(argv: list) -> int:
    if argv and argv[0] in ("-h", "--help", "aiuto"):
        print(__doc__)
        return 0
    azione, resto = (argv[0], argv[1:]) if argv else ("elenco", [])
    if azione not in ("elenco", "stato", "accendi", "spegni", "base") or (azione in ("accendi", "spegni") and not resto) \
            or (azione == "base" and resto not in ([], ["--se-nuova"])):
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    sys.path.insert(0, str(Path(os.path.realpath(__file__)).parent))
    import impostazioni as imp  # noqa: PLC0415 - impostazioni legge questo modulo
    orsa = radice_orsa()
    clone = not (imp.CODICE / "impostazioni" / "arturo.json").exists()
    try:
        if azione in ("elenco", "stato"):
            return elenco(imp, orsa, clone)
        nomi = list(GRUPPI) if azione == "base" else _scegli(resto)
        if clone:
            print("AGGIUNTE: Arturo è installato come clone in ~/.claude, e settings.json è il suo: le aggiunte restano "
                  "tutte accese. Si scelgono dopo il passaggio al plugin (arturo migra).")
            return 0 if azione == "base" else 1
        if resto == ["--se-nuova"] and not nuova(imp, orsa):
            print("AGGIUNTE: Arturo qui c'è già: la scelta resta com'è.")
            return 0
        return cambia(imp, orsa, nomi, azione == "accendi")
    except (Errore, OSError, ValueError) as e:
        print(f"AGGIUNTE: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252 (#7451)
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
