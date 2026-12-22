"""arturo persona: il nome e l'email legati a questa installazione di Arturo (22/12/2026, #7749).

Chi mantiene Arturo vede un'installazione che smette di aggiornarsi, ma non sa a chi scrivere: l'id è casuale. Con un sì
della persona, dopo aver letto TESTO, nome ed email vanno sul server accanto all'id. È un sì suo: quello per le
segnalazioni e quello per gli aggiornamenti (bin/contatto.py) non valgono qui, e questo non vale per loro.

Vale solo con i dati d'uso accesi e un sì scritto: senza eventi non c'è niente da collegare. `arturo telemetria spegni` e
`arturo contatto togli` tolgono anche questo, e `arturo telemetria dimentica` lo cancella dal server con gli eventi.

Il file è ~/.claude/session-env/persona.json, leggibile solo dalla persona (0600). Sta accanto all'id, e come l'id resta
su questo computer: data/ può viaggiare fra le macchine della persona, che hanno id diversi.

    arturo persona                            cosa sa chi mantiene Arturo di questa installazione
    arturo persona si --email E [--nome N]    collega nome ed email; senza email vale quella già data
    arturo persona no                         li toglie, anche dal server: la domanda non torna
    arturo persona testo                      il testo della domanda, da far leggere alla persona
    arturo persona chiesto                    esce 0 se la domanda ha già una risposta, 3 se no
    arturo persona sincronizza                rimanda al server quello che era rimasto in sospeso

Solo libreria standard, Python 3.8 o successivo.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(os.path.realpath(__file__)).parent))
import contatto  # noqa: E402
import telemetria  # noqa: E402
import todo_store as ts  # noqa: E402

# La versione del testo che la persona ha letto. Parte da 3: 1 sono le segnalazioni, 2 gli aggiornamenti, e il server
# rifiuta un numero più basso.
CONSENSO = 3
TESTO = ("Vuoi dire a chi mantiene Arturo chi sei? Nome ed email restano collegati a questa installazione, così può "
         "scriverti se Arturo smette di aggiornarsi o si rompe. Vedrà anche che i dati d'uso di questa installazione sono "
         "tuoi. Puoi toglierli quando vuoi. Se dici no, non cambia niente.")
IN_SOSPESO = ("da-mandare", "da-togliere")
SPENTI = "i dati d'uso sono spenti o aspettano ancora un tuo sì, quindi non c'è niente da collegare"

AIUTO = "arturo persona: il nome e l'email legati a questa installazione.\n\n" + "\n".join(
    riga for riga in (__doc__ or "").splitlines() if riga.startswith("    arturo persona"))


def file_persona() -> Path:
    return telemetria.file_stato().with_name("persona.json")


def leggi() -> dict:
    """La risposta, {} se non c'è: stato (si, no), data, consenso; col sì nome, email e id; server dice a che punto è:
    da-mandare, mandato, da-togliere, rifiutato."""
    try:
        voce = json.loads(file_persona().read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        return {}
    return voce if isinstance(voce, dict) and voce.get("stato") in ("si", "no") else {}


def _cambia(cambia) -> None:
    percorso = file_persona()
    with ts.Lucchetto(percorso):
        ts.scrivi_json_atomico(percorso, cambia(leggi()))
    try:
        os.chmod(percorso, 0o600)
    except OSError:
        pass


def attivabile() -> bool:
    """Vero se c'è qualcosa da collegare: dati d'uso accesi, con un sì scritto della persona."""
    return not telemetria.perche_spenta() and telemetria.risposta_setup() is not None


def imposta(nome: str = "", email: str = "") -> tuple:
    """(errore, esito dell'invio). Senza email vale quella che la persona ha già dato per un'altra cosa."""
    if not attivabile():
        return SPENTI, ""
    email = (email or "").strip()
    if not email:
        noto = contatto.contatto() or contatto.aggiornamenti()
        email, nome = str(noto.get("email") or ""), nome or str(noto.get("nome") or "")
    nome = (nome or "").strip()
    errore = contatto.errore_contatto(nome, email)
    if errore:
        return errore, ""
    voce = {"stato": "si", "data": ts.oggi().isoformat(), "consenso": CONSENSO, "nome": nome, "email": email,
            "id": telemetria.installazione(), "server": "da-mandare"}
    _cambia(lambda _: voce)
    return "", sincronizza()


def _segna_no() -> None:
    """Nome ed email escono subito dal file. L'id resta finché il server conferma la cancellazione."""
    def esci(prima: dict) -> dict:
        voce = {"stato": "no", "data": ts.oggi().isoformat(), "consenso": CONSENSO}
        if prima.get("id"):
            voce.update(id=prima["id"], server="da-togliere")
        return voce

    _cambia(esci)


def togli() -> str:
    _segna_no()
    return sincronizza()


def togli_se_dato() -> None:
    """Per `telemetria spegni`: senza dati d'uso il nome non serve più. Non aspetta la rete, e non risponde al posto della
    persona se la domanda non l'ha ancora avuta."""
    if leggi().get("stato") == "si":
        _segna_no()
        sincronizza_in_background()


def dimenticata() -> None:
    """`telemetria dimentica` ha già cancellato nome ed email dal server insieme all'id: qui resta solo il no."""
    if leggi().get("id"):
        _cambia(lambda _: {"stato": "no", "data": ts.oggi().isoformat(), "consenso": CONSENSO})


def sincronizza() -> str:
    """Porta al server la risposta che non gli è ancora arrivata. Torna "fatto", "sospeso" o "rifiutato"."""
    if leggi().get("server") not in IN_SOSPESO:
        return "fatto"
    if telemetria.modo_log():  # ARTURO_TELEMETRIA=log promette che non parte niente
        return "sospeso"
    # Un invio alla volta: un sì partito prima non deve arrivare dopo la cancellazione.
    with telemetria._UnInvio("persona-invio") as preso:
        for _ in range(3 if preso else 0):
            voce = leggi()
            if voce.get("server") not in IN_SOSPESO:
                break
            entra = voce["server"] == "da-mandare"
            corpo = {"installazione": voce.get("id")}
            if entra:
                corpo.update({k: voce.get(k) for k in ("email", "nome", "consenso")})
            status, risposta = telemetria.posta_json("/v1/persona" if entra else "/v1/persona/togli", corpo, timeout=10)
            if status == 400:
                nuova = dict(voce, server="rifiutato")
            elif status != 200 or risposta.get("collegata") is not entra:  # rete giù, server pieno o di una versione prima
                return "sospeso"
            elif entra:
                nuova = dict(voce, server="mandato")
            else:
                nuova = {k: v for k, v in voce.items() if k not in ("id", "server")}
            # Se nel frattempo la persona ha cambiato risposta vale la sua, e il giro dopo la manda.
            _cambia(lambda dati: nuova if dati == voce else dati)
    server = leggi().get("server")
    return "sospeso" if server in IN_SOSPESO else "rifiutato" if server == "rifiutato" else "fatto"


def sincronizza_in_background() -> None:
    opzioni = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if os.name == "nt":
        opzioni["creationflags"] = 0x08000000 | 0x00000200  # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP, come in telemetria
    else:
        opzioni["start_new_session"] = True
    try:
        subprocess.Popen([sys.executable, os.path.realpath(__file__), "sincronizza"], **opzioni)
    except OSError:
        pass


def riprendi() -> None:
    """All'avvio: quello che il server non ha ancora saputo riparte in background."""
    if leggi().get("server") in IN_SOSPESO:
        sincronizza_in_background()


def descrizione() -> str:
    voce = leggi()
    server = voce.get("server")
    if not voce:
        return "Chi mantiene Arturo non sa di chi è questa installazione: non hai ancora risposto."
    if voce["stato"] == "no":
        return "Chi mantiene Arturo non ha un nome per questa installazione." + (
            " Dal server non è ancora stato tolto: ci riprovo da solo alla prossima sessione." if server == "da-togliere" else
            f" {contatto.NON_TOLTO}" if server == "rifiutato" else "")
    return f"Chi mantiene Arturo sa che questa installazione è di {contatto._descrivi(voce)}." + {
        "da-mandare": " Al server non è ancora arrivato: riparte da solo alla prossima sessione.",
        "rifiutato": " Il server però non l'ha accettato: ridallo con arturo persona si --email.",
    }.get(server, "") + " Per toglierlo: arturo persona no"


def main(argv: list) -> int:
    if argv and argv[0] in ("-h", "--help", "aiuto", "help"):
        print(AIUTO)
        return 0
    comando, resto = (argv[0], argv[1:]) if argv else ("mostra", [])
    if comando == "si":
        opz = contatto._opzioni(resto, AIUTO)
        if opz is None:
            return 2
        errore, esito = imposta(opz.get("--nome", ""), opz.get("--email", ""))
        if errore:
            print(f"Errore: {errore}. Niente è stato salvato.", file=sys.stderr)
            return 2
        print(("Fatto. " if esito == "fatto" else "") + descrizione())
        return 1 if esito == "rifiutato" else 0
    if not resto:
        if comando == "mostra":
            print(descrizione())
            return 0
        if comando == "no":
            esito = togli()
            print("Va bene: questa installazione resta senza nome, e la domanda non torna." if esito == "fatto" else descrizione())
            return 1 if esito == "rifiutato" else 0
        if comando == "testo":
            print(TESTO)
            return 0
        if comando == "chiesto":
            return 0 if leggi() else 3
        if comando == "sincronizza":
            sincronizza()
            print(descrizione())
            return 0
    print(f"Errore: comando sconosciuto: \"{' '.join(argv)}\"\n\n{AIUTO}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252 (#7451)
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
