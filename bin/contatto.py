"""arturo contatto: il nome e l'email che la persona dà agli sviluppatori di Arturo (10/11/2026).

Servono a due cose, con due sì separati: il sì a una non vale mai per l'altra.

Le segnalazioni: per chiederle un dettaglio o dirle che il problema è risolto. Nome ed email sono facoltativi e li dà
la persona, una volta, dopo aver letto TESTO. Partono solo con le segnalazioni del canale arturo (bin/segnala.py).

Gli aggiornamenti (14/12/2026, #7547): l'email di chi vuole sapere cosa cambia in Arturo, dopo aver letto
TESTO_AGGIORNAMENTI. Va in un elenco suo sul server, senza l'id dell'installazione, e ci resta finché la persona si
toglie. Il codice che serve a togliersi lo crea questo computer: un invio ripetuto non fa doppioni, e ci si toglie anche
se la risposta del server si è persa. Se il server non risponde, l'iscrizione o la cancellazione resta in sospeso e
riparte alla sessione dopo.

Nessuno dei due parte con la telemetria. Da telemetria qui si prende solo la chiamata al server, al momento dell'invio.

Il file è ~/.claude/data/contatto.json, leggibile solo dalla persona (0600), accanto alle ricevute delle
segnalazioni: la reinstallazione riporta data/ intera.

    arturo contatto                                  il contatto salvato, o che non c'è
    arturo contatto imposta --email E [--nome N]     lo salva (l'email è obbligatoria, il nome no)
    arturo contatto togli                            lo cancella da questo computer, e ti toglie dagli aggiornamenti e
                                                     dal nome legato all'installazione (arturo persona)
    arturo contatto no                               niente contatto per le segnalazioni: la domanda non torna
    arturo contatto testo                            il testo della domanda, da far leggere alla persona
    arturo contatto chiesto                          esce 0 se la domanda ha già una risposta, 3 se no
    arturo contatto aggiornamenti                    dice se ricevi per email gli aggiornamenti di Arturo
    arturo contatto aggiornamenti si [--email E] [--nome N]  ti iscrive; senza email vale quella già data
    arturo contatto aggiornamenti no                 ti toglie, anche dal server: la domanda non torna
    arturo contatto aggiornamenti testo              il testo della domanda, da far leggere alla persona
    arturo contatto aggiornamenti chiesto            esce 0 se la domanda ha già una risposta, 3 se no
    arturo contatto sincronizza                      rimanda al server quello che era rimasto in sospeso

Solo libreria standard, Python 3.8 o successivo.
"""
from __future__ import annotations

import json
import os
import re
import secrets
import subprocess
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(os.path.realpath(__file__)).parent))
import todo_store as ts  # noqa: E402
sys.path.append(str(Path(os.path.realpath(__file__)).parent.parent / "hooks"))
from radici import comando_arturo, radice_orsa, senza_persona  # noqa: E402

# La versione del testo che la persona ha letto. Se il testo cambia in ciò che promette, sale di uno.
CONSENSO = 1
TESTO = ("Vuoi lasciare agli sviluppatori di Arturo un nome e un'email? Ci servono per contattarti quando mandi "
         "una segnalazione, per chiederti un dettaglio o dirti che il problema è risolto. Partono solo con le "
         "segnalazioni, mai con i dati d'uso. Puoi cambiarli o toglierli quando vuoi con `arturo contatto`.")
# Il sì agli aggiornamenti. Parte da 2 perché il server rifiuta l'1, che è quello delle segnalazioni.
CONSENSO_AGGIORNAMENTI = 2
TESTO_AGGIORNAMENTI = ("Vuoi ricevere per email gli aggiornamenti di Arturo? Gli sviluppatori di Arturo ti scrivono quando "
                       "cambia qualcosa che ti conviene sapere. Il tuo indirizzo va in un elenco sul loro server, separato "
                       "dai dati d'uso, e lo usano solo per questo. Ci resta finché ti togli, e ogni email dice come fare. "
                       "Se dici di no non cambia niente, e non te lo chiedo più.")
IN_SOSPESO = ("da-iscrivere", "da-togliere")
# Gli stessi controlli del server (server/logica.js, validaContatto): quello che passa qui, lì si salva.
RE_EMAIL = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
RE_CONTROLLO = re.compile(r"[\x00-\x1f\x7f]")
# emailValida del server: i segni che un indirizzo vero non porta. Senza, qui passava un indirizzo che il server scarta.
RE_NOME_FUORI = re.compile("[<>()[\\]\\\\,;:\"`\x00-\x1f\x7f-\x9f\xad\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]"
                           r"|^\.|\.\Z|\.\.")
NOME_MASSIMO = 80
EMAIL_MASSIMO = 200

AIUTO = "arturo contatto: il nome e l'email per gli sviluppatori di Arturo.\n\n" + "\n".join(
    riga for riga in (__doc__ or "").splitlines() if riga.startswith("    arturo contatto"))


def file_contatto() -> Path:
    return radice_orsa() / "data" / "contatto.json"


def _leggi() -> dict:
    """Un file assente o rotto vale {}: la domanda torna, niente parte."""
    try:
        grezzo = json.loads(file_contatto().read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        return {}
    return grezzo if isinstance(grezzo, dict) else {}


def email_valida(email: str) -> bool:
    """La stessa risposta di emailValida in server/logica.js (banco CT09). Le lettere accentate valgono, anche nel dominio."""
    if not RE_EMAIL.match(email):
        return False
    nome, dominio = email.split("@")
    if len(nome) > 64 or RE_NOME_FUORI.search(nome):
        return False
    # \p{L} e \p{N} del server: il modulo re di Python non li ha.
    tipi = [["-" if c == "-" else unicodedata.category(c)[0] for c in pezzo] for pezzo in dominio.split(".")]
    if any(not t or not set(t) <= set("LMN-") for t in tipi):
        return False
    return all(t[0] in "LN" and t[-1] in "LMN" for t in tipi[:-1]) and len(tipi[-1]) > 1 and "-" not in tipi[-1][-2:]


def errore_contatto(nome: str, email: str) -> str:
    """Il motivo per cui il contatto non vale, o "" se vale."""
    if not email or len(email) > EMAIL_MASSIMO or not email_valida(email):
        return "l'email non sembra un indirizzo valido"
    if len(nome) > NOME_MASSIMO:
        return f"il nome supera {NOME_MASSIMO} caratteri"
    if RE_CONTROLLO.search(nome):
        return "il nome contiene un a capo o un carattere di controllo"
    return ""


def contatto():
    """{"nome", "email"} se la persona l'ha dato e vale, altrimenti None."""
    dati = _leggi()
    nome = dati.get("nome").strip() if isinstance(dati.get("nome"), str) else ""
    email = dati.get("email").strip() if isinstance(dati.get("email"), str) else ""
    if errore_contatto(nome, email):
        return None
    return {"nome": nome, "email": email}


def chiesto() -> bool:
    """Vero se la persona ha risposto alla domanda, col sì (un contatto) o col no."""
    dati = _leggi()
    return contatto() is not None or isinstance(dati.get("rifiutato"), str)


def _cambia(cambia) -> None:
    """Legge, cambia e scrive nello stesso lucchetto: l'invio in background e un comando non si cancellano a vicenda."""
    percorso = file_contatto()
    with ts.Lucchetto(percorso):
        ts.scrivi_json_atomico(percorso, cambia(_leggi()))
    try:
        os.chmod(percorso, 0o600)
    except OSError:
        pass


def _con_aggiornamenti(dati: dict, nuovi: dict) -> dict:
    """La parte delle segnalazioni è nuova, quella degli aggiornamenti resta com'era: sono due risposte diverse."""
    return dict(nuovi, **{k: dati[k] for k in ("aggiornamenti", "avvisato_aggiornamenti") if k in dati})


def imposta(nome: str, email: str) -> str:
    nome, email = (nome or "").strip(), (email or "").strip()
    errore = errore_contatto(nome, email)
    if errore:
        return errore
    nuovi = {"nome": nome, "email": email, "data": ts.oggi().isoformat(), "consenso": CONSENSO}
    _cambia(lambda dati: _con_aggiornamenti(dati, nuovi))
    return ""


def togli() -> str:
    """Nome ed email se ne vanno dal file, e la persona esce anche dagli aggiornamenti: l'esito di aggiornamenti_no.
    Restano le sole date del no, così le domande non tornano. Dal 22/12/2026 (#7749) se ne va anche il nome legato
    all'installazione, se c'era: di quello conta l'esito quando gli aggiornamenti sono a posto."""
    import persona  # noqa: PLC0415 - persona importa questo modulo
    rifiuta()
    nome = persona.togli() if persona.leggi().get("id") else "fatto"
    esito = aggiornamenti_no()
    return nome if esito == "fatto" else esito


def rifiuta() -> None:
    nuovi = {"rifiutato": ts.oggi().isoformat(), "consenso": CONSENSO}
    _cambia(lambda dati: _con_aggiornamenti(dati, nuovi))
    import telemetria  # noqa: PLC0415 - telemetria importa questo modulo
    telemetria.togli_dalle_segnalazioni("contatto")


# --- il riquadro delle domande (22/12/2026, #7749): la scelta sta qui perché la legge anche riga_avvio ---

def file_domande() -> Path:
    return radice_orsa() / "data" / "domande.json"


def scelta_domande() -> dict:
    """{"dopo": giorno} o {"mai": giorno}, come li scrive `arturo domande`. {} se il file manca o è rotto."""
    try:
        dati = json.loads(file_domande().read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        return {}
    return dati if isinstance(dati, dict) else {}


def segna_scelta(dati: dict) -> None:
    with ts.Lucchetto(file_domande()):
        ts.scrivi_json_atomico(file_domande(), dati)


def mai_piu() -> bool:
    """La persona ha tolto il riquadro per sempre: non le si rifanno le stesse domande nemmeno all'avvio."""
    return isinstance(scelta_domande().get("mai"), str)


# --- gli aggiornamenti per email (14/12/2026, #7547) ------------------------------------------------

def aggiornamenti() -> dict:
    """La risposta sugli aggiornamenti, {} se non c'è: stato (si, no), data, consenso; col sì nome, email, codice; server
    dice a che punto è l'elenco: da-iscrivere, iscritto, da-togliere, rifiutato."""
    voce = _leggi().get("aggiornamenti")
    return voce if isinstance(voce, dict) and voce.get("stato") in ("si", "no") else {}


def aggiornamenti_si(nome: str = "", email: str = "") -> tuple:
    """(errore, esito dell'invio). Senza email vale il contatto delle segnalazioni, poi l'iscrizione che c'è già."""
    email = (email or "").strip()
    if not email:
        noto = contatto() or aggiornamenti()
        email, nome = str(noto.get("email") or ""), nome or str(noto.get("nome") or "")
    nome = (nome or "").strip()
    errore = errore_contatto(nome, email)
    if errore:
        return errore, ""

    def iscrivi(dati: dict) -> dict:
        prima = dati.get("aggiornamenti") if isinstance(dati.get("aggiornamenti"), dict) else {}
        # Lo stesso codice di prima, se c'è: sul server la riga cambia indirizzo invece di diventare due.
        return dict(dati, aggiornamenti={
            "stato": "si", "data": ts.oggi().isoformat(), "consenso": CONSENSO_AGGIORNAMENTI, "nome": nome, "email": email,
            "codice": prima.get("codice") or secrets.token_hex(16), "server": "da-iscrivere"})

    _cambia(iscrivi)
    return "", sincronizza()


def aggiornamenti_no() -> str:
    """Nome ed email escono subito dal file. Il codice resta finché il server conferma la cancellazione."""
    def esci(dati: dict) -> dict:
        prima = dati.get("aggiornamenti") if isinstance(dati.get("aggiornamenti"), dict) else {}
        voce = {"stato": "no", "data": ts.oggi().isoformat(), "consenso": CONSENSO_AGGIORNAMENTI}
        if prima.get("codice"):
            voce.update(codice=prima["codice"], server="da-togliere")
        return dict(dati, aggiornamenti=voce)

    _cambia(esci)
    return sincronizza()


def sincronizza() -> str:
    """Porta al server la risposta che non gli è ancora arrivata. Torna "fatto", "sospeso" o "rifiutato"."""
    if aggiornamenti().get("server") not in IN_SOSPESO:
        return "fatto"
    import telemetria  # noqa: PLC0415 - solo per la chiamata: url() tiene i banchi lontani dal server vero
    if telemetria.modo_log():  # ARTURO_TELEMETRIA=log promette che non parte niente
        return "sospeso"
    # Un invio alla volta: un'iscrizione partita prima non deve arrivare dopo la cancellazione.
    with telemetria._UnInvio("iscritti-invio") as preso:
        for _ in range(3 if preso else 0):
            voce = aggiornamenti()
            if voce.get("server") not in IN_SOSPESO:
                break
            entra = voce["server"] == "da-iscrivere"
            corpo = {k: voce.get(k) for k in ("email", "nome", "consenso")} if entra else {}
            status, risposta = telemetria.chiedi_json("/v1/iscritti" if entra else "/v1/iscritti/togli", "POST", corpo,
                                                      {"x-arturo-codice": str(voce.get("codice") or "")}, timeout=10)
            if status == 400:
                nuova = dict(voce, server="rifiutato")
            elif status != 200 or risposta.get("iscritto") is not entra:  # rete giù, server pieno o di una versione prima
                return "sospeso"
            elif entra:
                nuova = dict(voce, server="iscritto")
            else:
                nuova = {k: v for k, v in voce.items() if k not in ("codice", "server")}
            # Se nel frattempo la persona ha cambiato risposta vale la sua, e il giro dopo la manda.
            _cambia(lambda dati: dict(dati, aggiornamenti=nuova) if dati.get("aggiornamenti") == voce else dati)
    server = aggiornamenti().get("server")
    return "sospeso" if server in IN_SOSPESO else "rifiutato" if server == "rifiutato" else "fatto"


def _sincronizza_in_background() -> None:
    opzioni = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if os.name == "nt":
        opzioni["creationflags"] = 0x08000000 | 0x00000200  # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP, come in telemetria
    else:
        opzioni["start_new_session"] = True
    subprocess.Popen([sys.executable, os.path.realpath(__file__), "sincronizza"], **opzioni)


def riga_domanda() -> str:
    """La riga per Claude quando la domanda non ha ancora risposta: avvio e /segnala la stampano."""
    return ("CONTATTO: la persona non ha ancora detto se vuole lasciare un nome e un'email agli sviluppatori di Arturo. "
            f"Chiediglielo una volta, con queste parole: \"{TESTO}\" Con un sì: arturo contatto imposta --nome "
            "\"<nome>\" --email \"<email>\". Con un no: arturo contatto no.")


def riga_domanda_aggiornamenti() -> str:
    comando = f"{comando_arturo()} contatto aggiornamenti"
    usa = (" Per le segnalazioni ha già dato un'email: dille che puoi usare la stessa, e in quel caso lascia fuori --email e "
           "--nome.") if contatto() else ""
    return ("AGGIORNAMENTI PER EMAIL: la persona non ha ancora detto se li vuole. Chiediglielo una volta, con queste parole: "
            f"\"{TESTO_AGGIORNAMENTI}\" Con un sì: {comando} si --email \"<email>\" --nome \"<nome>\" (il nome è "
            f"facoltativo).{usa} Con un no: {comando} no. È una domanda diversa da quella sul contatto per le "
            "segnalazioni: un sì a una non vale per l'altra.")


def riga_avvio() -> str:
    """Le due domande, una volta sola ciascuna per installazione: la riga di avvio non torna, anche se la persona non
    risponde. Le ripete /setup, e /segnala quella sul contatto. Quella sugli aggiornamenti arriva anche a chi aveva già
    risposto all'altra. Prima, quello che il server non ha ancora saputo riparte in background."""
    if senza_persona():
        return ""
    dati = _leggi()
    if aggiornamenti().get("server") in IN_SOSPESO:
        try:
            _sincronizza_in_background()
        except OSError:
            pass
    righe, segni = [], {}
    if mai_piu():
        return ""
    if not chiesto() and not isinstance(dati.get("avvisato"), str):
        righe.append(riga_domanda())
        segni["avvisato"] = ts.oggi().isoformat()
    if not aggiornamenti() and not isinstance(dati.get("avvisato_aggiornamenti"), str):
        righe.append(riga_domanda_aggiornamenti())
        segni["avvisato_aggiornamenti"] = ts.oggi().isoformat()
    if not righe:
        return ""
    try:
        _cambia(lambda adesso: dict(adesso, **segni))
    except OSError:
        return ""
    return "\n".join(righe)


def _descrivi(c) -> str:
    if not c:
        return ""
    return f"{c['nome']} <{c['email']}>" if c["nome"] else c["email"]


def stato_aggiornamenti() -> str:
    voce = aggiornamenti()
    server = voce.get("server")
    if not voce:
        return "Aggiornamenti per email: non hai ancora risposto, quindi non ne ricevi."
    if voce["stato"] == "no":
        return "Aggiornamenti per email: no." + (
            " Dal server non sei ancora uscito: ci riprovo da solo alla prossima sessione." if server == "da-togliere" else
            f" {NON_TOLTO}" if server == "rifiutato" else "")
    return f"Aggiornamenti per email: sì, a {_descrivi(voce)}." + {
        "da-iscrivere": " L'iscrizione non è ancora arrivata al server: riparte da sola alla prossima sessione.",
        # Il server non dice a chi ha il codice se la conferma c'è: chiunque può iscrivere l'indirizzo di un altro (#7780).
        "iscritto": " Il primo arriva dopo che hai confermato, dal link in un'email che ricevi di solito entro un giorno e che vale 30 giorni.",
        "rifiutato": " Il server però non ha accettato l'indirizzo: ridallo con arturo contatto aggiornamenti si --email.",
    }.get(server, "") + " Per toglierti: arturo contatto aggiornamenti no"


NON_TOLTO = "Il server non ha accettato la cancellazione: scrivi all'indirizzo che trovi in testa a https://github.com/stellakamikaze/arturo/blob/main/docs/privacy.md e ti tolgono a mano."


def _opzioni(resto: list, aiuto: str = ""):
    """{"--nome", "--email"} da una riga di comando, o None dopo aver detto cosa non va."""
    opz, i = {}, 0
    while i < len(resto):
        chiave = resto[i]
        if "=" in chiave and chiave.split("=", 1)[0] in ("--nome", "--email"):
            k, v = chiave.split("=", 1)
            opz[k] = v
            i += 1
        elif chiave in ("--nome", "--email") and i + 1 < len(resto):
            opz[chiave] = resto[i + 1]
            i += 2
        else:
            print(f"Errore: opzione sconosciuta o senza valore: \"{chiave}\"\n\n{aiuto or AIUTO}", file=sys.stderr)
            return None
    return opz


def main_aggiornamenti(comando: str, resto: list):
    """I sottocomandi di `arturo contatto aggiornamenti`. None se il comando non esiste."""
    if comando == "si":
        opz = _opzioni(resto)
        if opz is None:
            return 2
        errore, esito = aggiornamenti_si(opz.get("--nome", ""), opz.get("--email", ""))
        if errore:
            print(f"Errore: {errore}. Niente è stato salvato.", file=sys.stderr)
            return 2
        print(("Fatto. " if esito == "fatto" else "") + stato_aggiornamenti())
        return 1 if esito == "rifiutato" else 0
    if resto:
        return None
    if comando == "mostra":
        print(stato_aggiornamenti())
        return 0
    if comando == "no":
        esito = aggiornamenti_no()
        print("Va bene: niente aggiornamenti per email, e la domanda non torna."
              if esito == "fatto" else stato_aggiornamenti())
        return 1 if esito == "rifiutato" else 0
    if comando == "testo":
        print(TESTO_AGGIORNAMENTI)
        return 0
    if comando == "chiesto":
        return 0 if aggiornamenti() else 3
    return None


def main(argv: list) -> int:
    if argv and argv[0] in ("-h", "--help", "aiuto", "help"):
        print(AIUTO)
        return 0
    comando, resto = (argv[0], argv[1:]) if argv else ("mostra", [])
    if comando == "mostra" and not resto:
        c = contatto()
        if c:
            print(f"Contatto per gli sviluppatori di Arturo: {_descrivi(c)}\n"
                  "Parte solo con le segnalazioni. Si toglie con: arturo contatto togli")
        elif isinstance(_leggi().get("rifiutato"), str):
            print("Nessun contatto: hai scelto di non lasciarlo. Le segnalazioni partono senza.")
        else:
            print("Nessun contatto salvato. Le segnalazioni partono senza.")
        print(stato_aggiornamenti())
        return 0
    if comando == "imposta":
        opz = _opzioni(resto)
        if opz is None:
            return 2
        errore = imposta(opz.get("--nome", ""), opz.get("--email", ""))
        if errore:
            print(f"Errore: {errore}. Niente è stato salvato.", file=sys.stderr)
            return 2
        print(f"Salvato: {_descrivi(contatto())}. Parte con le prossime segnalazioni, "
              "e gli sviluppatori di Arturo lo usano solo per risponderti.")
        return 0
    if comando == "togli" and not resto:
        esito = togli()
        print("Contatto tolto da questo computer. Le segnalazioni già partite lo tengono sul server: "
              "si cancella col ritiro della segnalazione (arturo segnala ritira N).\n" + stato_aggiornamenti())
        import persona  # noqa: PLC0415
        if persona.leggi():
            print(persona.descrizione())
        return 1 if esito == "rifiutato" else 0
    if comando == "no" and not resto:
        rifiuta()
        print("Va bene: nessun contatto per le segnalazioni, e la domanda non torna. Se cambi idea: arturo contatto imposta.")
        return 0
    if comando == "testo" and not resto:
        print(TESTO)
        return 0
    if comando == "chiesto" and not resto:
        return 0 if chiesto() else 3
    if comando == "aggiornamenti":
        uscita = main_aggiornamenti(resto[0] if resto else "mostra", resto[1:])
        if uscita is not None:
            return uscita
    if comando == "sincronizza" and not resto:
        sincronizza()
        print(stato_aggiornamenti())
        return 0
    print(f"Errore: comando sconosciuto: \"{' '.join(argv)}\"\n\n{AIUTO}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252 (#7451)
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
