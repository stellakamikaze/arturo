"""arturo domande: le domande di Arturo rimaste senza risposta, per il riquadro sopra il prompt (22/12/2026, #7749).

Le domande sono quattro, ognuna col suo sì: i dati d'uso (bin/telemetria.py), il contatto per le segnalazioni e gli
aggiornamenti per email (bin/contatto.py), chi sei (bin/persona.py). Qui si decide solo quali sono aperte e si passa la
risposta al modulo giusto. I testi vengono da lì: il riquadro (skills/arturo/hooks/domande) mostra le parole intere.

Il riquadro ha tre scelte. Rispondi. Più tardi: torna dopo GIORNI giorni. Non mostrarlo più: resta scritto in
~/.claude/data/domande.json, vale per sempre e dopo gli aggiornamenti, e spegne anche le stesse domande fatte
all'avvio. Chiudere o tacere non è mai una risposta.

Chi non ha ancora fatto /setup non vede niente: le domande gliele fa /setup.

    arturo domande                         quali aspettano una risposta
    arturo domande --json                  le stesse, per il riquadro
    arturo domande rispondi ID si|no [--email E] [--nome N]
    arturo domande dopo                    più tardi: il riquadro torna fra 7 giorni
    arturo domande mai                     non mostrarlo più
    arturo domande mostra                  lo riaccende

Solo libreria standard, Python 3.8 o successivo.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(os.path.realpath(__file__)).parent))
import persona  # noqa: E402
import contatto  # noqa: E402
import telemetria  # noqa: E402
import todo_store as ts  # noqa: E402
from radici import radice_orsa  # noqa: E402

GIORNI = 7
TITOLI = {"dati": "I dati d'uso", "contatto": "Un contatto per le segnalazioni", "aggiornamenti": "Gli aggiornamenti per email",
          "persona": "Chi sei"}
CON_EMAIL = ("contatto", "aggiornamenti", "persona")

AIUTO = "arturo domande: le domande di Arturo che aspettano una risposta.\n\n" + "\n".join(
    riga for riga in (__doc__ or "").splitlines() if riga.startswith("    arturo domande"))


def _dopo() -> bool:
    """Vero se la persona ha detto "più tardi" da meno di GIORNI giorni. Una data storta o nel futuro non conta."""
    try:
        passati = (ts.oggi() - date.fromisoformat(contatto.scelta_domande().get("dopo") or "")).days
    except (TypeError, ValueError):
        return False
    return 0 <= passati < GIORNI


def _setup_fatto() -> bool:
    """Vero se la persona è passata dalla FASE 0 di /setup, dove le domande arrivano per la prima volta."""
    if isinstance(telemetria.leggi_stato().get("risposta"), str):
        return True
    orsa = radice_orsa()
    try:
        return (orsa / "data" / "setup-fatto").is_file() or bool(
            (orsa / "session-env" / "setup-fase").read_text(encoding="utf-8").strip())
    except (OSError, UnicodeDecodeError):
        return False


def testo_dati() -> str:
    """Il testo della domanda sui dati d'uso, "" se non c'è niente da chiedere."""
    stato = telemetria.leggi_stato()
    if telemetria.perche_spenta(stato):
        return ""
    if telemetria.senza_si(stato.get("risposta")):
        return telemetria.DOMANDA_SENZA_SI
    if telemetria.risposta_setup(stato) is None:
        return telemetria.DOMANDA_INTERA
    return "" if telemetria.accettata("attiva", stato) or telemetria.nuovi_rifiutati(stato) else telemetria.DOMANDA_RIQUADRO


def aperte() -> list:
    """Le domande senza risposta, nell'ordine in cui si fanno: [(id, testo)]."""
    if not _setup_fatto():
        return []
    voci = [("dati", testo_dati())]
    voci.append(("contatto", "" if contatto.chiesto() else contatto.TESTO))
    voci.append(("aggiornamenti", "" if contatto.aggiornamenti() else contatto.TESTO_AGGIORNAMENTI))
    voci.append(("persona", persona.TESTO if persona.attivabile() and not persona.leggi() else ""))
    return [(nome, testo) for nome, testo in voci if testo]


def vista() -> dict:
    """Quello che legge il riquadro. `email` e `nome` sono quelli già dati per un'altra domanda, da proporre e non da usare
    senza chiedere."""
    noto = contatto.contatto() or contatto.aggiornamenti() or persona.leggi()
    voci = aperte()
    return {"versione": 1, "mostra": bool(voci) and not contatto.mai_piu() and not _dopo(),
            "email": str(noto.get("email") or ""), "nome": str(noto.get("nome") or ""),
            "domande": [{"id": nome, "titolo": TITOLI[nome], "testo": testo, "email": nome in CON_EMAIL} for nome, testo in voci]}


def rispondi(nome: str, si: bool, opz: list) -> int:
    if nome == "dati":
        if opz:
            print("Errore: la domanda sui dati d'uso non vuole né nome né email.", file=sys.stderr)
            return 2
        # Un no ai due dati nuovi lascia quelli di prima. Per chi non ha un sì scritto il no li spegne tutti.
        no = "nuovi-no" if telemetria.risposta_setup() is not None else "spegni"
        return telemetria.main(["accendi" if si else no])
    if nome == "contatto":
        return contatto.main(["imposta", *opz] if si else ["no"])
    if nome == "aggiornamenti":
        return contatto.main(["aggiornamenti", "si", *opz] if si else ["aggiornamenti", "no"])
    return persona.main(["si", *opz] if si else ["no"])


def main(argv: list) -> int:
    if argv and argv[0] in ("-h", "--help", "aiuto", "help"):
        print(AIUTO)
        return 0
    if argv == ["--json"]:
        print(json.dumps(vista(), ensure_ascii=False))
        return 0
    if not argv:
        voci = aperte()
        print("Nessuna domanda aspetta una risposta." if not voci else "\n\n".join(
            f"{nome} · {TITOLI[nome]}\n{testo}" for nome, testo in voci))
        if contatto.mai_piu():
            print("\nIl riquadro è spento. Per riaccenderlo: arturo domande mostra")
        return 0
    if argv[0] == "rispondi" and len(argv) >= 3 and argv[1] in TITOLI and argv[2] in ("si", "no"):
        if argv[2] == "no" and len(argv) > 3:
            print("Errore: con un no non serve altro.", file=sys.stderr)
            return 2
        return rispondi(argv[1], argv[2] == "si", argv[3:])
    if argv == ["dopo"]:
        contatto.segna_scelta({"dopo": ts.oggi().isoformat()})
        print(f"Va bene, più tardi: il riquadro torna fra {GIORNI} giorni.")
        return 0
    if argv == ["mai"]:
        contatto.segna_scelta({"mai": ts.oggi().isoformat()})
        print("Va bene, non lo mostro più. Le domande restano senza risposta, e nessun dato in più parte. Se cambi idea: arturo domande mostra")
        return 0
    if argv == ["mostra"]:
        contatto.segna_scelta({})
        print("Il riquadro torna alla prossima sessione, se c'è una domanda aperta.")
        return 0
    print(f"Errore: comando sconosciuto: \"{' '.join(argv)}\"\n\n{AIUTO}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252 (#7451)
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
