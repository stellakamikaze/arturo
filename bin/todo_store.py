"""Archivio dei todo di Arturo: un registro di eventi, una riga JSON per evento.

Il file e' ~/.claude/data/todo/eventi.jsonl (ARTURO_TODO lo sposta, per i test).
Ogni scrittura aggiunge righe in coda (O_APPEND): due viste che scrivono insieme
non si sovrascrivono, e il registro passa tra le macchine con un merge per unione.
Lo stato si ricostruisce rileggendo il registro, e ogni scrittura si conferma solo
dopo averla riletta.

Un todo si riconosce dal suo uid. L'id numerico serve alle persone: se due
macchine creano lo stesso id, il todo piu' recente ne prende uno nuovo e la
lettura lo segnala (vedi _numeri: gli altri todo non cambiano numero). Gli eventi successivi puntano all'uid, quindi restano giusti.

CLI, pannello e vista web leggono da qui: `carica()` e `vista()` sono il contratto.
Le chiavi di un todo esportato stanno in CHIAVI_TODO, e da qui le leggono i banchi.

Due versioni, separate di proposito. VERSIONE_EVENTI e' il campo `v` di ogni riga del
registro. VERSIONE_VISTA e' il campo `versione` del JSON delle viste. Un evento nuovo
(per esempio il segno `annullo`) non cambia il contratto delle viste, e il pannello
che controlla `versione` non si spegne.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
import os
import re
import tempfile
import threading
import time
import uuid
from pathlib import Path
sys.path.append(str(Path(os.path.realpath(__file__)).parent.parent / "hooks"))
from radici import _corto, file_locale, radice_orsa, slug_progetto, togli_se_uguale  # noqa: E402

VERSIONE_EVENTI = 1
VERSIONE_VISTA = 1
STATI = ("da fare", "in corso", "fermo", "fatto", "scartato")
APERTI = ("da fare", "in corso", "fermo")
CHI = ("tu", "decidi", "io")
PRIORITA = ("alta", "media", "bassa")
QUANDO = ("oggi", "settimana", "più avanti")
GRUPPI = (
    ("tu", "TOCCA A TE", "Lo fai tu."),
    ("decidi", "DECIDI TU, POI FACCIO IO", "Serve una tua scelta, poi lavora Claude."),
    ("io", "FACCIO IO", "Lo fa Claude."),
    ("fermo", "FERMO", "Aspetta qualcosa o qualcuno."),
)
CAMPI = ("titolo", "progetto", "scadenza", "chi", "perche", "priorita", "quando")
# Il contratto di un todo esportato (vista, --json). Congelato: una chiave nuova e' un cambio
# di VERSIONE_VISTA, e pannello e pagina web la leggono da qui.
CHIAVI_TODO = ("id", "titolo", "progetto", "scadenza", "scadenza_testo", "giorni", "priorita", "stato",
               "quando", "chi", "perche", "motivo", "gruppo", "dopo", "attende", "note")
# I verbi che cambiano lo stato: verbo -> (stato nuovo, parola per la conferma).
AZIONI_STATO = {
    "fatto": ("fatto", "Chiuso"),
    "riprendi": ("da fare", "Riaperto"),
    "inizia": ("in corso", "Iniziato"),
    "ferma": ("fermo", "Fermato"),
    "scarta": ("scartato", "Scartato"),
}
# Il progetto degli esercizi del percorso a tappe, uscito da Arturo il 16/10/2026. L'archivio è
# append-only, quindi gli esercizi rimasti aperti restano: "Da dove partire" continua a saltarli.
# Lo slug di una cartella ammette solo [a-z0-9-] e non comincia con un trattino, quindi nessun
# repository finisce qui per caso.
PROGETTO_PERCORSO = "_percorso"
DECISO = "Deciso: "
# L'impronta di /monitor (fingerprint.py): 8 cifre esadecimali. Sta nel crea, fuori da `dati`, così una versione
# vecchia di Arturo la ignora e non scarta la riga (giro quotidiano di /monitor, 20/11/2026, #4538).
CHIAVE = re.compile(r"^[0-9a-f]{8}$")
GIORNI = ("lunedi", "martedi", "mercoledi", "giovedi", "venerdi", "sabato", "domenica")


class ErroreTodo(ValueError):
    """Un valore che la persona puo' correggere: il messaggio le dice come."""


class GiaPresente(ErroreTodo):
    """Un todo con la stessa impronta esiste già, aperto o chiuso: niente si scrive, e non nasce un doppione."""

    def __init__(self, t: dict):
        super().__init__(f"già presente: #{t['id']} {t['titolo']}")
        self.todo = t


class Simile(ErroreTodo):
    """Nello stesso progetto c'è un todo aperto quasi uguale: niente si scrive (8/12/2026, freno alla nascita)."""

    def __init__(self, t: dict):
        super().__init__(f"simile a #{t['id']} {t['titolo']}, aperto: aggiungi una nota a quello, o --forza")
        self.todo = t


SOGLIA_SIMILE = 0.6  # parole del titolo in comune sul totale; tarata l'8/12/2026 su 1655 task aperti veri
GIORNI_SCADENZA = 30  # un todo di Claude senza un passo da tanto non è più lavoro
GIORNI_PIU_AVANTI = 90  # la stessa soglia per un todo messo apposta in "più avanti"
NUMERI_DA = 0  # un todo nuovo prende un numero dopo questo: bin/fonte_ponte.py parte dall'ultimo dell'archivio di Arturo
DI_NUOVO = "di nuovo il "  # la nota che una fonte automatica lascia sul suo todo aperto (#7364)
# Le decisioni in blocco (#7364): i todo della persona da decidere arrivano insieme, una volta a settimana.
VERBI_DECISIONE = re.compile(r"^\s*(decidere|valutare|scegliere|provare)\b", re.I)
DECISIONI_FERMO = 45  # giorni senza un passo che fanno di un todo della persona una decisione
DECISIONI_PAUSA = 30  # giorni in cui un todo deciso (nota "Decisione: …") non torna nel menu
DECISIONE = "Decisione: "
RISPOSTE = ("tieni", "scarta", "rimanda")
TETTO_SETTIMANA = 15  # todo della persona al massimo fra oggi e settimana
SETTIMANA_VICINA = 14  # giorni: una scadenza così vicina tiene il todo in settimana


def _parole(titolo: str) -> set:
    return {w for w in re.findall(r"\w+", (titolo or "").lower()) if len(w) > 3 or w.isdigit()}


def simile(a: str, b: str) -> float:
    """Quanto due titoli si somigliano, da 0 a 1: parole in comune sul totale (i numeri contano sempre).

    Serve almeno una parola in comune che non sia un numero: "Web 1" e "Cli 1" non si somigliano."""
    pa, pb = _parole(a), _parole(b)
    if not any(not w.isdigit() for w in pa & pb):
        return 0.0
    return len(pa & pb) / len(pa | pb)


def gemello_aperto(todo: dict, progetto: str, titolo: str):
    """Il todo aperto dello stesso progetto più simile al titolo, se supera SOGLIA_SIMILE; altrimenti None."""
    candidati = [t for t in todo.values() if t["progetto"] == progetto and t["stato"] in APERTI]
    migliore = max(candidati, key=lambda t: simile(titolo, t["titolo"]), default=None)
    return migliore if migliore and simile(titolo, migliore["titolo"]) >= SOGLIA_SIMILE else None


class ErroreCambiato(ErroreTodo):
    """Il todo non e' piu' come lo aspettava chi scrive (un merge, un'altra vista): niente si scrive."""


def percorso() -> Path:
    altro = os.environ.get("ARTURO_TODO")
    if altro:
        return Path(altro)
    return radice_orsa() / "data" / "todo" / "eventi.jsonl"


def oggi() -> dt.date:
    fisso = os.environ.get("ARTURO_OGGI")
    return dt.date.fromisoformat(fisso) if fisso else dt.date.today()


def _adesso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="microseconds")


def giorno_locale(ts) -> dt.date:
    """Il giorno, nell'ora di questo computer, di un istante scritto da _adesso() (in UTC) o da una fonte esterna.

    Fino al 4/12/2026 si prendevano i primi 10 caratteri: un todo chiuso alle 00:30 ora italiana risultava del
    giorno prima, e /inizio lo saltava fra i chiusi dall'ultimo handoff (rilievo n. 40). Una data senza ora vale
    com'è. ValueError se il testo non è una data."""
    testo = str(ts or "").strip()
    try:
        quando = dt.datetime.fromisoformat(testo[:-1] + "+00:00" if testo.endswith("Z") else testo)
    except ValueError:
        return dt.date.fromisoformat(testo[:10])
    return quando.astimezone().date() if quando.tzinfo else quando.date()


# --- valori chiusi e date -----------------------------------------------------

def scelta(valore: str, ammessi: tuple, nome: str) -> str:
    v = valore.strip().lower()
    if v == "piu avanti":
        v = "più avanti"
    if v in ("in-corso", "in_corso"):
        v = "in corso"
    if v in ("da-fare", "da_fare"):
        v = "da fare"
    if v not in ammessi:
        raise ErroreTodo(f"{nome} \"{valore}\" non valido. Valori ammessi: {', '.join(ammessi)}")
    return v


def data(valore: str) -> str:
    """AAAA-MM-GG, gg/mm, gg/mm/aaaa, oggi, domani, un giorno della settimana. Vuoto = nessuna."""
    v = valore.strip().lower()
    if not v:
        return ""
    base = oggi()
    if v == "oggi":
        return base.isoformat()
    if v == "domani":
        return (base + dt.timedelta(days=1)).isoformat()
    senza_accento = v.replace("ì", "i").replace("í", "i")
    if senza_accento in GIORNI:
        avanti = (GIORNI.index(senza_accento) - base.weekday()) % 7 or 7
        return (base + dt.timedelta(days=avanti)).isoformat()
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
            return dt.date.fromisoformat(v).isoformat()
        m = re.fullmatch(r"(\d{1,2})/(\d{1,2})(?:/(\d{2}|\d{4}))?", v)
        if m:
            anno = int(m.group(3)) if m.group(3) else base.year
            if anno < 100:
                anno += 2000
            giorno = dt.date(anno, int(m.group(2)), int(m.group(1)))
            # Senza anno vale la data più vicina fra quest'anno e il prossimo: il 7/11 "15/1" è il gennaio
            # che viene, il 3/10 "1/10" è due giorni fa (review del 7/11/2026, finding 32). Chi vuole
            # un'altra data scrive l'anno.
            if not m.group(3) and giorno < base:
                try:
                    dopo = giorno.replace(year=anno + 1)
                except ValueError:  # 29/2 in un anno che non lo ha
                    dopo = None
                if dopo and (dopo - base) < (base - giorno):
                    giorno = dopo
            return giorno.isoformat()
    except ValueError:
        pass
    raise ErroreTodo(f'data "{valore}" non valida. Scrivi 2026-10-10, 10/10, oggi, domani o un giorno (venerdì)')


# I caratteri di controllo: ESC e gli altri C0, DEL e i C1. Un titolo con "ESC ] 52" scrive negli
# appunti di un terminale, "ESC [ 2J" cancella lo schermo. Tab e a capo diventano uno spazio: un
# titolo è una riga. U+0085 resta: è un separatore di riga che un PDF incollato porta con sé, non
# apre sequenze, e il registro lo scrive come escape JSON (_SEPARATORI).
_SPAZI = re.compile(r"[\t\n\r\x0b\x0c]")
_CONTROLLO = re.compile(r"[\x00-\x1f\x7f-\x84\x86-\x9f]")


def pulisci(testo) -> str:
    """Un testo senza caratteri di controllo: va bene per il registro e per il terminale."""
    return _CONTROLLO.sub("", _SPAZI.sub(" ", str(testo)))


def nome_progetto(testo) -> str:
    """Il progetto di un todo, con la regola di /inizio e /fine: "abc-12.34" è abc-12-34 (segnalazione n. 152, #7519).
    Vale in scrittura e rileggendo le righe vecchie. Un nome senza lettere né cifre latine resta com'è."""
    testo = pulisci(testo).strip()
    return testo if testo == PROGETTO_PERCORSO else slug_progetto(testo) or testo


def normalizza(campi: dict) -> dict:
    """Controlla i campi di un todo. Una stringa vuota svuota il campo."""
    fuori = {}
    for chiave, valore in campi.items():
        if valore is None:
            continue
        if chiave not in CAMPI:
            raise ErroreTodo(f"campo sconosciuto: {chiave}")
        valore = pulisci(valore).strip()
        if chiave == "titolo" and not valore:
            raise ErroreTodo("il titolo non può essere vuoto")
        if chiave == "progetto" and not valore:
            raise ErroreTodo("il progetto non può essere vuoto: usa generale")
        if chiave == "progetto":
            valore = nome_progetto(valore)
        if chiave == "chi":
            valore = scelta(valore, CHI, "chi")
        elif chiave == "priorita":
            valore = scelta(valore, PRIORITA, "priorità")
        elif chiave == "quando":
            valore = scelta(valore, QUANDO, "quando")
        elif chiave == "scadenza":
            valore = data(valore)
        fuori[chiave] = valore
    return fuori


# --- lettura ------------------------------------------------------------------

def _righe(file: Path) -> list:
    if not file.exists():
        return []
    with open(file, "rb") as f:
        testo = f.read().decode("utf-8", errors="replace")
    # Solo "\n" separa le righe. splitlines() spezza anche su U+0085, U+2028 e U+2029, che un
    # titolo incollato da un PDF può contenere: la riga si romperebbe in due pezzi illeggibili.
    return [riga[:-1] if riga.endswith("\r") else riga for riga in testo.split("\n")]


def _riga_valida(e) -> bool:
    """La forma di un evento letto dal registro. Una riga con la forma sbagliata si salta tutta.

    Il registro passa tra le macchine e si unisce con un merge: un valore di tipo sbagliato
    non deve fermare la lettura di tutto l'archivio.
    """
    if not isinstance(e, dict) or not isinstance(e.get("tipo"), str) or not isinstance(e.get("todo"), str):
        return False
    if not isinstance(e.get("ts", ""), str):
        return False
    dati = e.get("dati") or {}
    if not isinstance(dati, dict):
        return False
    for chiave in CAMPI:
        if chiave in dati and not isinstance(dati[chiave], str):
            return False
    for chiave, ammessi in (("chi", CHI), ("priorita", PRIORITA), ("quando", QUANDO)):
        if chiave in dati and dati[chiave] not in ammessi:
            return False
    scadenza = dati.get("scadenza", "")
    if scadenza:
        try:
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", scadenza):
                return False
            dt.date.fromisoformat(scadenza)
        except ValueError:
            return False
    for chiave in ("stato", "motivo", "testo", "aggiungi", "togli"):
        if chiave in dati and not isinstance(dati[chiave], str):
            return False
    if "titolo" in dati and not dati["titolo"].strip():
        return False  # un todo senza nome non si mostra
    if e["tipo"] == "crea":
        numero = e.get("id")
        # type() e non isinstance(): true e' un int per Python, e prenderebbe il posto di #1.
        if not dati.get("titolo") or type(numero) is not int or numero < 1:
            return False
    return isinstance(dati.get("annullo", False), bool)


def carica(file: Path | None = None) -> tuple:
    """Rilegge il registro. Torna (todo per uid, avvisi). Una riga rotta si salta."""
    file = file or percorso()
    eventi, avvisi, visti = [], [], set()
    for numero, riga in enumerate(_righe(file), 1):
        if not riga.strip():
            continue
        try:
            e = json.loads(riga)
            if not _riga_valida(e):
                raise ValueError
        except ValueError:
            avvisi.append(f"riga {numero} del registro illeggibile, saltata")
            continue
        ev = e.get("ev")
        if not isinstance(ev, str) or not ev:
            # Senza ev la riga non ha un nome: si riconosce dal suo testo intero.
            ev = "riga:" + riga.strip()
        if ev in visti:
            continue  # la stessa riga arrivata due volte da un merge
        visti.add(ev)
        eventi.append((str(e.get("ts", "")), numero, e, ev))
    # Prima tutti i crea, poi gli altri eventi, ognuno in ordine di ts. Un evento scritto su una
    # macchina con l'orologio indietro può avere un ts più vecchio del crea del suo todo: resta
    # suo, non si perde.
    eventi.sort(key=lambda x: (x[2]["tipo"] != "crea", x[0], x[1]))
    numeri = _numeri(eventi)

    todo = {}
    for ts, numero, e, ev in eventi:
        uid, tipo, dati = e["todo"], e["tipo"], e.get("dati") or {}
        if tipo == "crea":
            if uid in todo:
                continue
            numero_todo = numeri[uid]
            if numero_todo != e["id"]:
                avvisi.append(f"#{e['id']} esisteva già su un'altra macchina: il todo \"{pulisci(dati['titolo'])}\" "
                              f"ora è #{numero_todo}")
            t = {"id": numero_todo, "id_originale": e["id"], "uid": uid, "titolo": "", "progetto": "generale",
                 "scadenza": "", "chi": "tu", "perche": "", "priorita": "media", "quando": "settimana",
                 "stato": "da fare", "motivo": "", "dopo": [], "note": [], "creato": ts, "aggiornato": ts, "mosso": ts,
                 "chiuso": "", "storia": [], "ev": []}
            chiave = e.get("chiave")
            t["chiavi"] = [chiave] if isinstance(chiave, str) and CHIAVE.match(chiave) else []
            t.update({k: pulisci(v) for k, v in dati.items() if k in CAMPI})
            t["progetto"] = nome_progetto(t["progetto"]) or "generale"  # righe scritte prima che il vuoto fosse rifiutato
            todo[uid] = t
        else:
            t = todo.get(uid)
            if t is None:
                avvisi.append(f"riga {numero}: evento per un todo che non esiste, saltato")
                continue
            if tipo == "modifica":
                t.update({k: pulisci(v) for k, v in dati.items() if k in CAMPI})
                t["progetto"] = nome_progetto(t["progetto"]) or "generale"
            elif tipo == "stato" and dati.get("stato") in STATI:
                t["stato"] = dati["stato"]
                t["motivo"] = pulisci(dati.get("motivo", ""))
                t["chiuso"] = ts if t["stato"] in ("fatto", "scartato") else ""
            elif tipo == "nota" and dati.get("testo"):
                t["note"].append({"ts": ts, "testo": pulisci(dati["testo"])})
            elif tipo == "dopo":
                if dati.get("aggiungi") and dati["aggiungi"] not in t["dopo"]:
                    t["dopo"].append(dati["aggiungi"])
                if dati.get("togli") in t["dopo"]:
                    t["dopo"].remove(dati["togli"])
            t["aggiornato"] = ts
            if tipo != "nota" and dati.get("tetto") is not True:
                # Una nota racconta, non sposta il todo: "fermo da" conta dall'ultimo passo vero (proposta n. 52).
                # Nemmeno il tetto della settimana lo sposta: altrimenti il todo esce dal menu delle decisioni (#7364).
                t["mosso"] = ts
        todo[uid]["storia"].append({"ts": ts, "tipo": tipo, "dati": dati})
        todo[uid]["ev"].append(ev)
    return todo, avvisi


def _numeri(eventi: list) -> dict:
    """Il numero di ogni todo, per uid. `eventi` sono gia' in ordine, crea per primi.

    Ogni todo tiene il numero con cui e' nato. Se due crea hanno lo stesso numero (due macchine
    offline), lo tiene il piu' vecchio. L'altro prende il primo numero libero dopo quelli gia'
    dati che nessun crea usa come numero suo: cosi' nessun todo senza collisione cambia numero,
    e un todo nuovo non sposta i numeri gia' dati.
    """
    originali = {e["id"] for _, _, e, _ in eventi if e["tipo"] == "crea"}
    numeri, usati = {}, set()
    for _, _, e, _ in eventi:
        if e["tipo"] != "crea" or e["todo"] in numeri:
            continue
        n = e["id"]
        if n in usati:
            n = max(usati) + 1
            while n in usati or n in originali:
                n += 1
        usati.add(n)
        numeri[e["todo"]] = n
    return numeri


def rinumerati(todo: dict, numero) -> list:
    """Gli avvisi di rinumerazione che toccano il numero `numero`: chi lo aveva e chi lo ha ora."""
    try:
        n = int(str(numero).lstrip("#"))
    except ValueError:
        return []
    return [f"#{t['id_originale']} esisteva già su un'altra macchina: il todo \"{t['titolo']}\" ora è #{t['id']}"
            for t in sorted(todo.values(), key=lambda x: x["id"])
            if t["id_originale"] != t["id"] and n in (t["id_originale"], t["id"])]


def controlla_atteso(t: dict, atteso) -> None:
    """Ferma una scrittura se il todo non e' come lo aspetta chi scrive.

    `atteso` va da campo a valore: titolo, stato, motivo o un campo di CAMPI. Lo usano l'Annulla di
    pannello e pagina e chi indica un todo con un numero letto prima di un merge.
    """
    for campo, valore in (atteso or {}).items():
        if campo not in CAMPI + ("stato", "motivo"):
            raise ErroreTodo(f"campo atteso sconosciuto: {campo}")
        attuale = t.get(campo) or ""
        if attuale != (valore or ""):
            raise ErroreCambiato(f"il todo #{t['id']} non è più come lo aspettavi: {campo} è \"{attuale}\", "
                                 f'non "{valore}". Non ho cambiato niente: rileggi la lista con arturo todo')


def per_id(todo: dict, numero) -> dict:
    try:
        n = int(str(numero).lstrip("#"))
    except ValueError:
        raise ErroreTodo(f'"{numero}" non è un numero di todo')
    for t in todo.values():
        if t["id"] == n:
            return t
    raise ErroreTodo(f"il todo #{n} non esiste. Vedi la lista con: arturo todo")


# --- scrittura ----------------------------------------------------------------

# Separatori di riga per Unicode che json.dumps lascia crudi con ensure_ascii=False. Nel registro
# vanno come escape JSON: così ogni lettore che spezza le righe come splitlines() le trova intere.
_SEPARATORI = {"\u0085": "\\u0085", "\u2028": "\\u2028", "\u2029": "\\u2029"}


def _riga_json(evento: dict) -> str:
    riga = json.dumps(evento, ensure_ascii=False, separators=(",", ":"))
    for crudo, escape in _SEPARATORI.items():
        riga = riga.replace(crudo, escape)
    return riga


def _finisce_senza_a_capo(file: Path) -> bool:
    """L'ultimo byte del registro non e' un a capo: una scrittura interrotta, o un merge."""
    try:
        with open(file, "rb") as f:
            f.seek(0, os.SEEK_END)
            if f.tell() == 0:
                return False
            f.seek(-1, os.SEEK_END)
            return f.read(1) != b"\n"
    except FileNotFoundError:
        return False


def _scrivi_molti(eventi: list, file: Path) -> None:
    """Piu' eventi in coda, con una write() finche' tutti i byte sono scritti.

    Se l'ultima riga del registro non finisce con un a capo, le righe nuove partono da una riga
    nuova: altrimenti il primo evento si incollerebbe alla riga rotta e andrebbe perso con lei.
    """
    file.parent.mkdir(parents=True, exist_ok=True)
    # Su Windows O_APPEND non è atomico fra processi: Python va in fondo e poi scrive, in due
    # passi, e due note scritte insieme si sovrascrivevano (T08). Lì anche la coda passa dal
    # lucchetto. Altrove O_APPEND basta, e le note non aspettano.
    with (Lucchetto(file) if os.name == "nt" else _Libero()):
        righe = "".join(_riga_json(e) + "\n" for e in eventi)
        if _finisce_senza_a_capo(file):
            righe = "\n" + righe
        dati = righe.encode("utf-8")
        fd = os.open(str(file), os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_BINARY", 0), 0o600)
        try:
            while dati:
                scritti = os.write(fd, dati)
                if scritti <= 0:
                    raise ErroreTodo(f"non riesco a scrivere nel registro {file}: il disco è pieno?")
                dati = dati[scritti:]
        finally:
            os.close(fd)


def _in_vigore(t: dict, evento: dict) -> bool:
    """Il todo riletto e' come lo voleva l'evento: un evento presente ma coperto da uno con l'ora piu' avanti no."""
    tipo, dati = evento["tipo"], evento["dati"]
    if tipo == "stato":
        return t["stato"] == dati["stato"] and t["motivo"] == pulisci(dati.get("motivo", ""))
    if tipo == "modifica":
        return all(t[k] == pulisci(v) for k, v in dati.items() if k in CAMPI)
    if tipo == "dopo":
        return dati["aggiungi"] in t["dopo"] if dati.get("aggiungi") else dati.get("togli") not in t["dopo"]
    return True


def _riletto(file: Path, uid: str, evento: dict) -> dict:
    """Il todo riletto dal registro, solo se l'evento appena scritto c'e' e vale. Mai una conferma falsa.

    Fino al 13/12/2026 bastava la presenza: con un passo di un computer dall'orologio avanti, "Chiuso" usciva
    e il todo restava aperto (M11, #7523). Chi scrive su un todo esistente rilegge dentro il lucchetto."""
    t = carica(file)[0].get(uid)
    if t is None or evento["ev"] not in t["ev"]:
        raise ErroreTodo(f"ho scritto nel registro {file}, ma rileggendolo il passo non c'è. "
                         "Non è registrato: controlla il file con arturo todo e riprova")
    if not _in_vigore(t, evento):
        raise ErroreTodo(f"ho scritto il passo nel registro {file}, ma rileggendolo il todo #{t['id']} non è cambiato: "
                         "un altro passo vale di più. Guarda la sua storia con arturo todo mostra e riprova")
    return t


def _scrivi(evento: dict, file: Path) -> None:
    _scrivi_molti([evento], file)


def scrivi_json_atomico(path, dati) -> None:
    """Scrive `dati` come JSON in `path`: chi legge trova il file vecchio o quello nuovo, mai mezzo.

    Il testo va in un file temporaneo nella stessa cartella, poi os.replace() lo mette al posto
    giusto. Se la scrittura fallisce, il file di prima resta com'era.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    testo = json.dumps(dati, ensure_ascii=False, indent=2) + "\n"
    fd, temporaneo = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(testo)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temporaneo, str(path))
    except BaseException:
        try:
            os.unlink(temporaneo)
        except FileNotFoundError:
            pass
        raise


class Lucchetto:
    """Un file .lock accanto a `file` (Path o stringa): un solo processo alla volta nel blocco `with`.

    L'archivio lo usa per dare id diversi a due todo creati nello stesso istante. Altri moduli
    lo usano per i loro file. Un lucchetto piu' vecchio di 10 secondi e' di un processo interrotto
    e si toglie da solo.

    Dentro il file c'e' un segno di chi lo tiene (pid e un numero a caso). Fino al 22/11/2026 il file era
    vuoto (revisione del 20/11, bug 14): due processi che vedevano lo stesso lucchetto vecchio lo toglievano
    tutti e due, e il secondo toglieva quello appena preso dal primo. In piu' chi usciva cancellava il
    lucchetto anche se nel frattempo era di un altro. Ora un lucchetto vecchio si toglie con
    radici.togli_se_uguale, solo se dentro c'e' ancora il segno letto; all'uscita si cancella solo il proprio.
    """

    # I lucchetti che questo thread tiene gia': chi lo riprende dentro il suo blocco (aggiungi, che
    # poi scrive in coda) non aspetta se stesso.
    _tenuti = threading.local()
    VECCHIO = 10  # secondi: oltre, il lucchetto e' di un processo interrotto
    ATTESA = 10   # secondi: oltre, l'archivio e' occupato

    def __init__(self, file):
        file = Path(file)
        self.file = file.with_name(file.name + ".lock")
        self.dentro = False
        self.segno = ""

    def __enter__(self):
        tenuti = Lucchetto._tenuti.__dict__.setdefault("file", set())
        if str(self.file) in tenuti:
            self.dentro = True
            return self
        self.file.parent.mkdir(parents=True, exist_ok=True)
        segno = f"{os.getpid()}-{uuid.uuid4().hex}"
        limite = time.time() + self.ATTESA
        while True:
            try:
                fd = os.open(str(self.file), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                try:
                    os.write(fd, segno.encode("ascii"))
                finally:
                    os.close(fd)
                self.segno = segno
                tenuti.add(str(self.file))
                return self
            except _OCCUPATO:
                if self._togli_se_vecchio(segno):
                    continue
                if time.time() > limite:
                    raise ErroreTodo(f"archivio occupato da un altro processo: se non ce n'è uno, cancella {self.file}")
                time.sleep(0.02)

    def _vecchio(self, p: Path) -> bool:
        return time.time() - p.stat().st_mtime > self.VECCHIO

    def _togli_se_vecchio(self, segno: str) -> bool:
        """True se il lucchetto non c'e' piu' e conviene riprovare subito.

        Prima si legge il segno e poi l'eta': un lucchetto vecchio al momento dello stat e' vecchio anche al
        momento della lettura. Poi radici.togli_se_uguale lo toglie solo se dentro c'e' ancora quel segno e se,
        riletto dentro la guardia, e' ancora vecchio (RB14).
        Fino al 5/12/2026 il lucchetto si spostava su un nome unico: con tre processi quello spostato si
        perdeva (CZ12).

        Prima di leggere, uno stat: un lucchetto fresco non si apre. Su Windows chi aspetta e apre il file ogni 20 ms
        impedisce a chi lo tiene di cancellarlo all'uscita, e il lucchetto restava fino alla scadenza (T08 rosso sul
        gate di rilascio del 6/12/2026, 25 scritture in parallelo cadute)."""
        try:
            if not self._vecchio(self.file):
                return False
            letto = self.file.read_text(encoding="ascii", errors="replace")
            if not self._vecchio(self.file):
                return False
        except FileNotFoundError:
            return True
        except _IN_CANCELLAZIONE:
            return False  # Windows: il lucchetto e' appena stato cancellato e non e' ancora sparito (#6622)
        return togli_se_uguale(self.file, letto, self.VECCHIO)

    def __exit__(self, *_):
        if self.dentro:
            return
        Lucchetto._tenuti.__dict__.get("file", set()).discard(str(self.file))
        # Solo il proprio, e dentro la stessa guardia di chi toglie i lucchetti vecchi. Su Windows la cancellazione
        # fallisce se un altro processo ha il file aperto in quell'istante: si riprova finché il segno è ancora il
        # nostro, per al massimo 2 secondi, invece di lasciare il lucchetto fino alla scadenza.
        limite = time.time() + 2
        while not togli_se_uguale(self.file, self.segno) and time.time() < limite:
            try:
                if self.file.read_text(encoding="ascii", errors="replace") != self.segno:
                    return
            except FileNotFoundError:
                return
            except OSError:
                pass
            time.sleep(0.01)


# Su Windows un .lock appena cancellato da un altro processo risponde PermissionError finche' il
# sistema non lo toglie davvero: li' vale come occupato. Altrove PermissionError e' un errore vero.
_OCCUPATO = (FileExistsError, PermissionError) if os.name == "nt" else (FileExistsError,)
# Lo stesso .lock in cancellazione risponde PermissionError anche a stat() con Python 3.8, che non ripiega
# sulla lettura della cartella come le versioni nuove: era la scrittura persa di T08 nel gate su Windows
# (#6622, sonda del 24/11/2026: 2 cadute su 60 giri con 3.8, nessuna con 3.12). Li' vale come occupato.
_IN_CANCELLAZIONE = (PermissionError,) if os.name == "nt" else ()


class _Libero:
    """Il posto del lucchetto dove non serve."""

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass


def _evento(tipo: str, uid: str, dati: dict, **altro) -> dict:
    return {"v": VERSIONE_EVENTI, "ts": _adesso(), "ev": uuid.uuid4().hex, "todo": uid, "tipo": tipo, "dati": dati, **altro}


def _dopo_di(ultimo: str) -> str:
    """L'ora di una riga nuova: adesso, o un microsecondo dopo `ultimo` se quello e' gia' avanti.

    Il registro si legge in ordine di ora. Un computer con l'orologio avanti di cinque minuti lasciava un passo
    che copriva tutti quelli scritti dagli altri nei cinque minuti dopo (M11, #7523)."""
    adesso = _adesso()
    if not ultimo or ultimo < adesso:
        return adesso
    try:
        quando = dt.datetime.fromisoformat(ultimo[:-1] + "+00:00" if ultimo.endswith("Z") else ultimo)
        if quando.tzinfo is None:
            quando = quando.replace(tzinfo=dt.timezone.utc)
        avanti = (quando.astimezone(dt.timezone.utc) + dt.timedelta(microseconds=1)).isoformat(timespec="microseconds")
    except (ValueError, OverflowError):
        return adesso
    return max(avanti, adesso)


def evento_su(t: dict, tipo: str, dati: dict) -> dict:
    """Un evento su un todo che esiste: la sua ora viene dopo tutti i passi gia' scritti su quel todo."""
    return dict(_evento(tipo, t["uid"], dati), ts=_dopo_di(max((s["ts"] for s in t["storia"]), default="")))


def aggiungi(campi: dict, file: Path | None = None, dopo: list | None = None, chiave: str | None = None,
             forza: bool = False) -> dict:
    """Un todo nuovo. `dopo` sono i numeri dei todo che deve aspettare: la catena nasce insieme al todo.

    Crea e legami si scrivono in una sola volta, sotto il lucchetto: un numero che non esiste ferma
    tutto prima di scrivere, e nessun todo resta a metà senza i suoi legami.

    `chiave` è l'impronta di /monitor: se un todo l'ha già, anche chiuso o scartato, solleva GiaPresente e non
    crea niente. Così la stessa email letta in due giri non diventa due todo. Se quel todo è aperto, riceve la
    nota "di nuovo il G/M/AAAA", una sola al giorno (#7364).

    Senza `forza`, un todo aperto dello stesso progetto con un titolo quasi uguale (SOGLIA_SIMILE) solleva
    Simile e non scrive: la cosa nuova va come nota su quello (8/12/2026). Vale anche con una `chiave` nuova:
    /monitor non apre un secondo todo per la stessa cosa arrivata da un'altra email (#7364).
    `forza` lo scrive lo stesso, ed è la via della persona che scrive dal pannello o dalla pagina.
    """
    file = file or percorso()
    dati = normalizza(campi)
    if not dati.get("titolo"):
        raise ErroreTodo("il titolo non può essere vuoto")
    if chiave is not None and not CHIAVE.match(chiave):
        raise ErroreTodo(f"chiave {chiave!r}: servono 8 cifre esadecimali minuscole (fingerprint.py)")
    uid = uuid.uuid4().hex
    with Lucchetto(file):
        todo, _ = carica(file)
        doppio = next((t for t in todo.values() if chiave and chiave in t["chiavi"]), None)
        if doppio:
            testo = DI_NUOVO + f"{oggi().day}/{oggi().month}/{oggi().year}"
            if doppio["stato"] in APERTI and all(n["testo"] != testo for n in doppio["note"]):
                # Un filo, un task (#7364): l'evento che torna lascia una traccia su quello aperto, una volta al giorno.
                nota = evento_su(doppio, "nota", {"testo": testo})
                _scrivi(nota, file)
                doppio = _riletto(file, doppio["uid"], nota)
            raise GiaPresente(doppio)
        if not forza:
            gemello = gemello_aperto(todo, dati.get("progetto") or "generale", dati["titolo"])
            if gemello:
                raise Simile(gemello)
        attesi = []
        for n in dopo or []:
            altro = per_id(todo, n)
            if altro["uid"] not in attesi:
                attesi.append(altro["uid"])
        numero = max([NUMERI_DA, *(t["id"] for t in todo.values())]) + 1
        evento = _evento("crea", uid, dati, id=numero, **({"chiave": chiave} if chiave else {}))
        legami = [dict(_evento("dopo", uid, {"aggiungi": u}), ts=evento["ts"]) for u in attesi]
        _scrivi_molti([evento, *legami], file)
    t = _riletto(file, uid, evento)
    if any(u not in t["dopo"] for u in attesi):
        raise ErroreTodo(f"#{t['id']} è scritto, ma rileggendo il registro i legami \"dopo\" non ci sono tutti: "
                         f"controlla con arturo todo mostra {t['id']}")
    return t


def chiavi(todo: dict) -> list:
    """Le impronte di /monitor con il loro todo: la dedup del giro le cerca qui, aperti e chiusi."""
    return sorted(({"chiave": c, "id": t["id"], "stato": t["stato"]} for t in todo.values() for c in t["chiavi"]),
                  key=lambda r: (r["id"], r["chiave"]))


# --- stato dei progetti (3/11/2026, #3888) ---------------------------------------------------------
# Una riga per progetto che dice a che punto è, scritta a fine sessione. Sta in un file suo accanto al
# registro dei todo, non nel registro: una versione vecchia di Arturo su un'altra macchina non conosce
# l'evento e segnalerebbe ogni riga come illeggibile. Anche qui si aggiunge in coda; vale l'ultima riga.

def percorso_stati(file: Path | None = None) -> Path:
    return (file or percorso()).with_name("progetti.jsonl")


def scrivi_stato(progetto: str, riga: str, file: Path | None = None) -> dict:
    progetto, riga = nome_progetto(progetto), " ".join(pulisci(riga).split())
    if not progetto:
        raise ErroreTodo("manca il progetto")
    if not riga:
        raise ErroreTodo("la riga di stato è vuota: scrivi a che punto è il progetto")
    voce = {"v": 1, "progetto": progetto, "riga": riga}
    destino = percorso_stati(file)
    with Lucchetto(destino):
        voce["ts"] = _dopo_di((_ultime_righe(file).get(progetto) or {}).get("ts", ""))
        _scrivi_molti([voce], destino)  # riparte da una riga nuova se l'ultima non ha l'a capo (#7523)
        letto = stati(file).get(progetto)
    if not letto or letto["riga"] != riga or letto["ts"] != voce["ts"]:
        raise ErroreTodo("la riga di stato non si rilegge dal file: niente è cambiato")
    return letto


def togli_stato(progetto: str, file: Path | None = None) -> None:
    """Toglie la riga di stato di un progetto che non esiste più (unito in un altro, #6213).

    Il file si scrive solo in coda: la riga nuova ha `riga` vuota e `tolto`, e vale come le altre per data.
    Un Arturo più vecchio la salta perché è vuota, e lì il progetto sparito resta in elenco."""
    progetto = nome_progetto(progetto)
    if not progetto:
        raise ErroreTodo("manca il progetto")
    voce = {"v": 1, "progetto": progetto, "riga": "", "tolto": True}
    destino = percorso_stati(file)
    with Lucchetto(destino):
        voce["ts"] = _dopo_di((_ultime_righe(file).get(progetto) or {}).get("ts", ""))
        _scrivi_molti([voce], destino)  # riparte da una riga nuova se l'ultima non ha l'a capo (#7523)
        resta = progetto in stati(file)
    if resta:
        raise ErroreTodo("la riga di stato si rilegge ancora dal file: niente è cambiato")


def _ultime_righe(file: Path | None = None) -> dict:
    """L'ultima riga di ogni progetto, anche quella che lo toglie: {progetto: {"riga", "ts", "tolto"}}."""
    ultime = {}
    for riga in _righe(percorso_stati(file)):
        try:
            v = json.loads(riga)
        except ValueError:
            continue
        if not (isinstance(v, dict) and isinstance(v.get("progetto"), str) and isinstance(v.get("riga"), str)
                and isinstance(v.get("ts"), str)):
            continue
        tolto = v.get("tolto") is True
        if not tolto and not v["riga"].strip():
            continue
        nome = nome_progetto(v["progetto"])
        attuale = ultime.get(nome)
        if attuale is None or v["ts"] >= attuale["ts"]:
            ultime[nome] = {"riga": pulisci(v["riga"]), "ts": v["ts"], "tolto": tolto}
    return ultime


def stati(file: Path | None = None) -> dict:
    """L'ultima riga di stato di ogni progetto: {progetto: {"riga", "ts"}}. Una riga rotta si salta.

    Una riga con `tolto` cancella quelle scritte prima per lo stesso progetto (togli_stato)."""
    return {p: {"riga": v["riga"], "ts": v["ts"]} for p, v in _ultime_righe(file).items() if not v["tolto"]}


def registra(numero, tipo: str, dati: dict, file: Path | None = None, atteso: dict | None = None) -> dict:
    """Modifica, stato, nota o dopo su un todo esistente, indicato col suo numero.

    Su stato e modifica, `"annullo": True` nei dati segna l'evento come annullo di un passo
    precedente (un clic sbagliato nel pannello o nella pagina). Il segno resta nella storia:
    chi legge i comportamenti della persona salta questi eventi.

    `atteso` (campo -> valore) ferma la scrittura se il todo non e' piu' come lo aspetta chi scrive.
    Lettura, controllo e scrittura stanno sotto lo stesso lucchetto: prima un passo di un'altra sessione poteva
    entrare fra il controllo e la scrittura, e un Annulla lo copriva (M12, #7523).
    """
    file = file or percorso()
    with Lucchetto(file):
        return _registra(numero, tipo, dati, file, atteso)


def _registra(numero, tipo: str, dati: dict, file: Path, atteso: dict | None) -> dict:
    todo, _ = carica(file)
    t = per_id(todo, numero)
    controlla_atteso(t, atteso)
    dati = dict(dati)
    annullo = bool(dati.pop("annullo", False))
    if annullo and tipo not in ("stato", "modifica"):
        raise ErroreTodo("il segno di annullo vale solo per stato e modifica")
    if tipo == "modifica":
        dati = normalizza(dati)
        if not dati:
            raise ErroreTodo("niente da modificare: indica almeno un campo")
    elif tipo == "stato":
        dati = {"stato": scelta(dati["stato"], STATI, "stato"), "motivo": pulisci(dati.get("motivo", "") or "")}
    elif tipo == "nota":
        dati = {"testo": pulisci(dati.get("testo", "")).strip()}
        if not dati["testo"]:
            raise ErroreTodo("la nota è vuota")
    elif tipo == "dopo":
        altro = per_id(todo, dati.pop("id"))
        if altro["uid"] == t["uid"]:
            raise ErroreTodo("un todo non può aspettare se stesso")
        dati = {("togli" if dati.get("togli") else "aggiungi"): altro["uid"]}
    else:
        raise ErroreTodo(f"tipo di evento sconosciuto: {tipo}")
    if annullo:
        dati["annullo"] = True
    evento = evento_su(t, tipo, dati)
    _scrivi(evento, file)
    return _riletto(file, t["uid"], evento)


def ripristina(numero, stato: str, motivo: str = "", file: Path | None = None, atteso: dict | None = None) -> dict:
    """Rimette stato e motivo esatti di prima. E' l'inverso che usano pannello e pagina web."""
    return registra(numero, "stato", {"stato": stato, "motivo": motivo, "annullo": True}, file, atteso)


def deciso(numero, testo: str, file: Path | None = None, atteso: dict | None = None) -> dict:
    """La persona ha deciso: nota "Deciso: testo" e chi passa a io, in una sola scrittura.

    Un todo chiuso si rifiuta: nessuno ci lavora piu', e il suo chi=decidi resta come segnale.
    Un todo FERMO accetta la decisione e resta FERMO: quando riparte, lo fa Claude.
    """
    file = file or percorso()
    testo = pulisci(testo).strip()
    if not testo:
        raise ErroreTodo("scrivi cosa hai deciso, per esempio: arturo todo deciso 4 \"va bene il piano B\"")
    with Lucchetto(file):  # come registra: il controllo e la scrittura insieme
        todo, _ = carica(file)
        t = per_id(todo, numero)
        controlla_atteso(t, atteso)
        if t["stato"] in ("fatto", "scartato"):
            raise ErroreTodo(f"il todo #{t['id']} è chiuso ({t['stato']}): riaprilo con riprendi prima di "
                             "registrare la decisione")
        if t["chi"] != "decidi":
            raise ErroreTodo(f"il todo #{t['id']} non aspetta una tua decisione: chi è \"{t['chi']}\", non \"decidi\"")
        nota = evento_su(t, "nota", {"testo": DECISO + testo})
        # Lo stesso ts sui due eventi: chi legge la storia riconosce la nota scritta da deciso
        # (l'ordine resta quello delle righe). Una nota scritta a mano ha sempre un ts suo.
        passaggio = dict(_evento("modifica", t["uid"], {"chi": "io"}), ts=nota["ts"])
        _scrivi_molti([nota, passaggio], file)
        return _riletto(file, t["uid"], passaggio)


# --- viste --------------------------------------------------------------------

def gruppo(t: dict):
    """FERMO viene dallo stato. Gli altri gruppi da chi agisce. I chiusi non hanno gruppo."""
    if t["stato"] in ("fatto", "scartato"):
        return None
    if t["stato"] == "fermo":
        return "fermo"
    return t["chi"] if t["chi"] in CHI else "tu"


def giorni(t: dict):
    if not t["scadenza"]:
        return None
    return (dt.date.fromisoformat(t["scadenza"]) - oggi()).days


def scadenza_testo(g):
    """Il testo unico della scadenza per tutte le viste. g = giorni da oggi, None = nessuna."""
    if g is None:
        return None
    if g < 0:
        return "scaduto ieri" if g == -1 else f"scaduto da {-g} g"
    return {0: "scade oggi", 1: "scade domani"}.get(g, f"scade tra {g} g")


def progetti(todo: dict) -> dict:
    """Per ogni progetto: quanti todo aperti, scaduti, fermi e chiusi."""
    conti = {}
    for t in todo.values():
        c = conti.setdefault(t["progetto"], {"aperti": 0, "scaduti": 0, "fermi": 0, "chiusi": 0})
        if gruppo(t) is None:
            c["chiusi"] += 1
            continue
        c["aperti"] += 1
        c["fermi"] += t["stato"] == "fermo"
        g = giorni(t)
        c["scaduti"] += g is not None and g < 0
    return conti


def fermi_da(todo: dict, progetto: str, soglia: int = 3) -> list:
    """I todo di Claude senza un passo da più di `soglia` giorni: [(todo, giorni)], i più vecchi prima.

    Proposta n. 52 (4/11/2026): un compito nuovo passa davanti, e i todo "io" restano aperti per
    giorni senza che una sessione li riprenda. Contano chi agisce "io", stato da fare o in corso, nessun
    movimento (crea, modifica, stato, dopo) da più di `soglia` giorni. Una nota non conta come movimento.
    Restano fuori i fermi, chi aspetta un altro todo aperto e gli esercizi del percorso.
    """
    per_uid = {t["uid"]: t for t in todo.values()}
    fermi = []
    for t in todo.values():
        if (t["progetto"] != progetto or t["progetto"] == PROGETTO_PERCORSO or t["chi"] != "io"
                or t["stato"] not in ("da fare", "in corso")):
            continue
        if any(per_uid[u]["stato"] in APERTI for u in t["dopo"] if u in per_uid):
            continue
        try:
            dal = giorno_locale(t.get("mosso") or t["creato"])
        except ValueError:
            continue  # un ts illeggibile non fa un'età
        g = (oggi() - dal).days
        if g > soglia:
            fermi.append((t, g))
    return sorted(fermi, key=lambda x: (-x[1], x[0]["id"]))


def scadi(file: Path | None = None, giorni: int = GIORNI_SCADENZA, prova: bool = False) -> list:
    """Scarta i todo di Claude senza un passo da più di `giorni` giorni, in ogni progetto: [(todo, giorni)].

    Freno ai todo generati (8/12/2026): un todo "io" fermo da un mese non è più lavoro, ed era il grosso
    dell'arretrato. Contano gli stessi di fermi_da, con due riguardi (#7503, 12/12/2026): con una scadenza i
    giorni partono da lì, se è dopo l'ultimo passo, e un todo con la data davanti non esce mai; in "più avanti"
    la soglia è GIORNI_PIU_AVANTI. Prima un lavoro programmato spariva prima della sua data. Diventano scartati col motivo "scaduto: fermo da N giorni",
    e `riprendi` li riapre. I todo della persona non scadono mai: decide lei. Con `prova` non scrive niente.
    """
    file = file or percorso()
    todo, _ = carica(file)

    def esce(t: dict, fermo: int) -> bool:
        if t["scadenza"]:
            fermo = min(fermo, (oggi() - dt.date.fromisoformat(t["scadenza"])).days)
        return fermo > (max(giorni, GIORNI_PIU_AVANTI) if t["quando"] == "più avanti" else giorni)

    vecchi = sorted((x for p in {t["progetto"] for t in todo.values()} for x in fermi_da(todo, p, giorni) if esce(*x)),
                    key=lambda x: x[0]["id"])
    if prova or not vecchi:
        return vecchi
    with Lucchetto(file):
        todo, _ = carica(file)  # riletto sotto il lucchetto: chi si è mosso nel frattempo resta com'è
        vecchi = [(t, g) for t, g in vecchi if todo.get(t["uid"], {}).get("mosso") == t["mosso"]]
        eventi = [evento_su(todo[t["uid"]], "stato", {"stato": "scartato", "motivo": f"scaduto: fermo da {g} giorni"})
                  for t, g in vecchi]
        if eventi:
            _scrivi_molti(eventi, file)
    return vecchi


def chiudi_chiave(chiave: str, motivo: str = "", file: Path | None = None):
    """Chi apre, chiude (#7364): la fonte automatica chiude il todo aperto con la sua impronta.

    Torna il todo chiuso, oppure None se nessun todo aperto ha quella chiave: la CI tornata verde due
    volte non è un errore. Il motivo resta nello stato, per esempio "CI di nuovo verde"."""
    file = file or percorso()
    if not CHIAVE.match(chiave or ""):
        raise ErroreTodo(f"chiave {chiave!r}: servono 8 cifre esadecimali minuscole (fingerprint.py)")
    with Lucchetto(file):
        todo, _ = carica(file)
        t = next((t for t in todo.values() if chiave in t["chiavi"] and t["stato"] in APERTI), None)
        if t is None:
            return None
        evento = evento_su(t, "stato", {"stato": "fatto", "motivo": pulisci(motivo or "")})
        _scrivi(evento, file)
        return _riletto(file, t["uid"], evento)


def _ultimo_passo(t: dict) -> dt.date:
    """Il giorno dell'ultimo movimento del todo; una nota non conta (come fermi_da)."""
    try:
        return giorno_locale(t.get("mosso") or t["creato"])
    except ValueError:
        return oggi()


def _deciso_il(t: dict):
    """Il giorno dell'ultima risposta del menu delle decisioni (nota "Decisione: …"), None se non c'è."""
    giorni_decisi = []
    for n in t["note"]:
        if n["testo"].startswith(DECISIONE):
            try:
                giorni_decisi.append(giorno_locale(n["ts"]))
            except ValueError:
                continue
    return max(giorni_decisi, default=None)


def decisioni(todo: dict, n: int = 10) -> list:
    """I todo da decidere della persona, nell'ordine del menu settimanale: [(motivo, ultimo passo, todo)].

    Entrano i todo aperti (da fare o in corso: un FERMO è già una scelta) con chi "tu" o "decidi" che hanno
    una scadenza passata, nessun passo da DECISIONI_FERMO giorni, chi "decidi" o un verbo di decisione nel
    titolo. Escono quelli decisi negli ultimi DECISIONI_PAUSA giorni e gli esercizi del percorso.
    Ordine: scadenze passate (la più vecchia prima), poi i più fermi. `n` = 0 li dà tutti."""
    righe = []
    for t in todo.values():
        if (t["stato"] not in ("da fare", "in corso") or t["chi"] not in ("tu", "decidi")
                or t["progetto"] == PROGETTO_PERCORSO):
            continue
        deciso_il = _deciso_il(t)
        if deciso_il and (oggi() - deciso_il).days < DECISIONI_PAUSA:
            continue
        ultimo = _ultimo_passo(t)
        g = giorni(t)
        if g is not None and g < 0:
            motivo = "scaduto"
        elif (oggi() - ultimo).days >= DECISIONI_FERMO:
            motivo = "fermo"
        elif t["chi"] == "decidi" or VERBI_DECISIONE.match(t["titolo"]):
            motivo = "decisione"
        else:
            continue
        righe.append((motivo, ultimo, t))
    righe.sort(key=lambda x: (x[0] != "scaduto", x[2]["scadenza"] if x[0] == "scaduto" else "", x[1], x[2]["id"]))
    return righe[:n] if n else righe


def decidi(numero, risposta: str, motivo: str = "", file: Path | None = None) -> dict:
    """La risposta del menu delle decisioni: tieni, scarta o rimanda di un mese.

    Ogni risposta lascia la nota "Decisione: …", che tiene il todo fuori dal menu per DECISIONI_PAUSA
    giorni. scarta chiude il todo. rimanda lo sposta in "più avanti": esce dalla settimana."""
    file = file or percorso()
    risposta = scelta(risposta, RISPOSTE, "risposta")
    coda = f" ({pulisci(motivo).strip()})" if (motivo or "").strip() else ""
    with Lucchetto(file):  # come registra: il controllo e la scrittura insieme
        todo, _ = carica(file)
        t = per_id(todo, numero)
        if t["stato"] not in APERTI:
            raise ErroreTodo(f"il todo #{t['id']} è chiuso ({t['stato']}): non c'è niente da decidere")
        nota = evento_su(t, "nota", {"testo": f"{DECISIONE}{risposta}{coda}"})
        eventi = [nota]
        if risposta == "scarta":
            eventi.append(dict(_evento("stato", t["uid"], {"stato": "scartato",
                                                           "motivo": "dal menu delle decisioni" + coda}), ts=nota["ts"]))
        elif risposta == "rimanda":
            eventi.append(dict(_evento("modifica", t["uid"], {"quando": "più avanti"}), ts=nota["ts"]))
        _scrivi_molti(eventi, file)
        return _riletto(file, t["uid"], eventi[-1])


def oltre_tetto(todo: dict, tetto: int = TETTO_SETTIMANA) -> tuple:
    """([(ultimo passo, todo)] da spostare in "più avanti", quanti contano, quanti restano fissi).

    Contano i todo aperti della persona (chi tu o decidi, non FERMO) in "oggi" e "settimana". Restano sempre,
    fuori dal tetto, quelli in "oggi" e quelli con una scadenza a meno di SETTIMANA_VICINA giorni, prima o
    dopo. Fra gli altri restano i `tetto` mossi più di recente; scendono i più fermi."""
    attivi = [t for t in todo.values() if t["stato"] in ("da fare", "in corso") and t["chi"] in ("tu", "decidi")
              and t["quando"] in ("oggi", "settimana") and t["progetto"] != PROGETTO_PERCORSO]

    def fisso(t):
        g = giorni(t)
        return t["quando"] == "oggi" or (g is not None and abs(g) <= SETTIMANA_VICINA)

    fissi = [t for t in attivi if fisso(t)]
    mobili = sorted(((_ultimo_passo(t), t) for t in attivi if not fisso(t)),
                    key=lambda x: (x[0], x[1]["id"]), reverse=True)
    giu = sorted(mobili[max(0, tetto):], key=lambda x: (x[0], x[1]["id"]))
    return giu, len(attivi), len(fissi)


def settimana(file: Path | None = None, tetto: int = TETTO_SETTIMANA, prova: bool = False) -> tuple:
    """Tiene la settimana della persona entro `tetto` todo (#7364): i più fermi senza scadenza vicina scendono
    in "più avanti". Nessuno si scarta; `su ID` lo riporta su. Con `prova` non scrive. Torna come oltre_tetto."""
    file = file or percorso()
    todo, _ = carica(file)
    giu, totale, fissi = oltre_tetto(todo, tetto)
    if prova or not giu:
        return giu, totale, fissi
    with Lucchetto(file):
        todo, _ = carica(file)  # riletto sotto il lucchetto: chi si è mosso nel frattempo resta com'è
        giu = [(g, t) for g, t in giu if todo.get(t["uid"], {}).get("mosso") == t["mosso"]]
        eventi = [evento_su(todo[t["uid"]], "modifica", {"quando": "più avanti", "tetto": True}) for _, t in giu]
        if eventi:
            _scrivi_molti(eventi, file)
    return giu, totale, fissi


def da_dove(todo: dict, progetto: str | None = None):
    """Il todo da cui ripartire, con il motivo in parole. None se non c'è niente da fare.

    Una regola fissa, la stessa per ogni vista: prima chi chiede una persona (tu, decidi), poi
    chi sblocca altri todo, poi scaduti, scadenza vicina, priorità alta, segnato per oggi.
    Restano fuori i fermi, chi aspetta un altro todo aperto e gli esercizi del percorso.
    """
    per_uid = {t["uid"]: t for t in todo.values()}
    aspettano = {}
    for t in todo.values():
        if t["stato"] in APERTI:
            for u in t["dopo"]:
                aspettano.setdefault(u, []).append(t["id"])
    candidati = []
    for t in todo.values():
        if t["stato"] not in ("da fare", "in corso") or t["progetto"] == PROGETTO_PERCORSO:
            continue
        if progetto and t["progetto"] != progetto:
            continue
        if any(per_uid[u]["stato"] in APERTI for u in t["dopo"] if u in per_uid):
            continue
        g = giorni(t)
        sblocca = sorted(aspettano.get(t["uid"], []))
        chiave = (0 if gruppo(t) in ("tu", "decidi") else 1, 0 if sblocca else 1,
                  0 if g is not None and g < 0 else 1, g if g is not None else 10 ** 6,
                  PRIORITA.index(t["priorita"]) if t["priorita"] in PRIORITA else 1,
                  0 if t["quando"] == "oggi" else 1, t["id"])
        candidati.append((chiave, t, g, sblocca))
    if not candidati:
        return None
    _, t, g, sblocca = min(candidati, key=lambda x: x[0])
    if sblocca:
        motivo = "Sblocca " + " e ".join(f"#{n}" for n in sblocca[:3])
    elif g is not None and g <= 2:
        testo = scadenza_testo(g)
        motivo = testo[0].upper() + testo[1:]
    elif t["priorita"] == "alta":
        motivo = "Priorità alta"
    elif t["quando"] == "oggi":
        motivo = "Segnato per oggi"
    elif gruppo(t) == "decidi":
        motivo = "Serve una tua scelta, poi lavora Claude"
    elif gruppo(t) == "tu":
        motivo = "Tocca a te"
    else:
        motivo = "È il primo della lista di Claude"
    return {"id": t["id"], "motivo": motivo}


def _ordine(t: dict) -> tuple:
    g = giorni(t)
    return (0 if g is not None and g < 0 else 1, PRIORITA.index(t["priorita"]) if t["priorita"] in PRIORITA else 1,
            g if g is not None else 10 ** 6, t["id"])


def esporta(t: dict, todo: dict) -> dict:
    """Un todo nella forma del contratto JSON: niente uid, id numerici per le dipendenze."""
    per_uid = {x["uid"]: x for x in todo.values()}
    dopo = [per_uid[u] for u in t["dopo"] if u in per_uid]
    g = giorni(t)
    return {
        "id": t["id"], "titolo": t["titolo"], "progetto": t["progetto"], "scadenza": t["scadenza"] or None,
        "scadenza_testo": scadenza_testo(g), "giorni": g, "priorita": t["priorita"], "stato": t["stato"], "quando": t["quando"],
        "chi": t["chi"], "perche": t["perche"] or None, "motivo": t["motivo"] or None,
        "gruppo": gruppo(t), "dopo": [x["id"] for x in dopo],
        "attende": [x["id"] for x in dopo if x["stato"] in APERTI],
        "note": [n["testo"] for n in t["note"]],
    }


# --- la vista dei progetti (5/11/2026, #3887) -------------------------------------------------------
# Il pannello /dafare mostra prima i progetti, poi i todo: con 50 progetti una lista piatta non si legge.
# Ogni progetto aperto ha una parola di stato calcolata dai todo, la riga scritta a fine sessione (o una
# riga di conti, dichiarata come calcolata), la catena dei todo legati da "dopo" e il todo da cui partire.
# Una fonte esterna (docs/fonte-task.md) manda lo stesso blocco con le sue regole.

PAROLE = ("a rischio", "chiede te", "fermo", "va")
STATO_VECCHIO_GG = 7


def parola(aperti: list) -> str:
    """a rischio se c'è uno scaduto, chiede te se un todo non fermo aspetta la persona, fermo se lo sono
    tutti, altrimenti va. La stessa regola della pagina personale di chi mantiene Arturo (indice.py)."""
    if any((g := giorni(t)) is not None and g < 0 for t in aperti):
        return "a rischio"
    if any(gruppo(t) in ("tu", "decidi") for t in aperti):
        return "chiede te"
    if aperti and all(t["stato"] == "fermo" for t in aperti):
        return "fermo"
    return "va"


def catena(aperti: list) -> list:
    """I numeri dei todo aperti legati da "dopo", dal primo passo all'ultimo. Un todo slegato resta fuori.

    Ordine topologico; a pari livello vale l'ordine delle viste. Un giro (A aspetta B, B aspetta A)
    non blocca: i todo del giro finiscono in coda, nell'ordine delle viste."""
    per_uid = {t["uid"]: t for t in aperti}
    prima = {t["uid"]: {u for u in t["dopo"] if u in per_uid} for t in aperti}
    legati = {u for u, ps in prima.items() if ps} | {p for ps in prima.values() for p in ps}
    restano = {u: set(prima[u]) for u in legati}
    fuori = []
    while restano:
        pronti = sorted((per_uid[u] for u, ps in restano.items() if not ps), key=_ordine)
        if not pronti:
            fuori += [t["id"] for t in sorted((per_uid[u] for u in restano), key=_ordine)]
            break
        scelto = pronti[0]
        fuori.append(scelto["id"])
        del restano[scelto["uid"]]
        for ps in restano.values():
            ps.discard(scelto["uid"])
    return fuori


def riga_calcolata(aperti: list) -> str:
    n = len(aperti)
    pezzi = ["1 todo aperto" if n == 1 else f"{n} todo aperti"]
    scaduti = sum((g := giorni(t)) is not None and g < 0 for t in aperti)
    if scaduti:
        pezzi.append("1 scaduto" if scaduti == 1 else f"{scaduti} scaduti")
    tuoi = sum(gruppo(t) in ("tu", "decidi") for t in aperti)
    if tuoi:
        pezzi.append("1 chiede te" if tuoi == 1 else f"{tuoi} chiedono te")
    fermi = sum(t["stato"] == "fermo" for t in aperti)
    if fermi:
        pezzi.append("1 fermo" if fermi == 1 else f"{fermi} fermi")
    return ", ".join(pezzi) + "."


def vista_progetti(todo: dict, righe_stato: dict | None = None, progetto: str | None = None) -> list:
    """I progetti con almeno un todo aperto, dal più urgente: la forma del blocco "progetti" della vista."""
    righe_stato = stati() if righe_stato is None else righe_stato
    per_progetto = {}
    for t in todo.values():
        if progetto and t["progetto"] != progetto:
            continue
        if t["stato"] in APERTI and t["progetto"] != PROGETTO_PERCORSO:
            per_progetto.setdefault(t["progetto"], []).append(t)
    fuori = []
    for nome, aperti in per_progetto.items():
        scritto = righe_stato.get(nome)
        eta = None
        if scritto:
            try:
                eta = (oggi() - giorno_locale(scritto["ts"])).days
            except ValueError:
                eta = None
        partenza = da_dove(todo, progetto=nome)
        fuori.append({
            "nome": nome, "parola": parola(aperti),
            "riga": scritto["riga"] if scritto else riga_calcolata(aperti),
            "calcolato": not scritto, "scritto": scritto["ts"] if scritto else None, "eta_gg": eta,
            "vecchio": eta is not None and eta > STATO_VECCHIO_GG,
            "aperti": len(aperti), "scaduti": sum((g := giorni(t)) is not None and g < 0 for t in aperti),
            "chiedono_te": sum(gruppo(t) in ("tu", "decidi") for t in aperti),
            "fermi": sum(t["stato"] == "fermo" for t in aperti),
            "catena": catena(aperti), "da_dove": partenza,
        })
    return sorted(fuori, key=lambda p: (PAROLE.index(p["parola"]), p["nome"].lower()))


def vista(todo: dict, avvisi: list, progetto: str | None = None, tutti: bool = False) -> dict:
    scelti = [t for t in todo.values() if not progetto or t["progetto"] == progetto]
    gruppi = []
    for tipo, titolo, descrizione in GRUPPI:
        dentro = sorted((t for t in scelti if gruppo(t) == tipo), key=_ordine)
        gruppi.append({"tipo": tipo, "titolo": titolo, "descrizione": descrizione,
                       "todo": [esporta(t, todo) for t in dentro]})
    chiusi = sorted((t for t in scelti if gruppo(t) is None), key=lambda t: t["chiuso"], reverse=True)
    progetti_aperti = vista_progetti(todo, progetto=progetto)
    risultato = {"versione": VERSIONE_VISTA, "oggi": oggi().isoformat(), "progetto": progetto, "gruppi": gruppi,
                 "progetti": progetti_aperti, "chiusi": len(chiusi), "avvisi": avvisi}
    if tutti:
        risultato["chiusi_todo"] = [esporta(t, todo) for t in chiusi]
    return risultato


# --- Fonte esterna dei task (30/10/2026, #4291) ----------------------------------------------------
# Chi tiene i task in un altro strumento scrive in ~/.claude/arturo/fonte-task.local una riga `comando = <programma>
# [argomenti]`. Da lì `arturo todo <argomenti>` lancia quel programma con gli stessi argomenti, senza shell,
# e ne restituisce uscita e codice: 0 fatto, 2 uso sbagliato, 3 fonte giù o esito incerto. Il contratto è
# in docs/fonte-task.md. Il file si legge come dati; i percorsi vanno scritti con le barre dritte.
# Con una riga `adattatore = <file.py>` al suo posto il programma è bin/fonte_ponte.py di Arturo, che risponde a tutti
# i verbi e chiede all'adattatore solo di leggere, aggiungere e cambiare una riga (#6982, `arturo collega`).

def fonte_locale() -> Path:
    """~/.claude/arturo/fonte-task.local della persona, letto dall'Orsa (radice_orsa) e non accanto al codice.

    Il vecchio posto, ~/.claude/bin/fonte-task.local, vale finché il nuovo manca (strati F1, #4531). Chi
    lancia Arturo dal repo (o un banco con la HOME di prova che lancia il repo vero) non trova così la fonte
    vera della persona, che scriverebbe sul suo strumento."""
    return file_locale("fonte-task.local", radice_orsa() / "bin" / "fonte-task.local")


def nome_fonte() -> str:
    """Il file della fonte come la persona lo scriverebbe (~/.claude/arturo/fonte-task.local), per i messaggi."""
    return _corto(fonte_locale())


def _voce_fonte(voce: str, file: Path | None = None) -> str:
    """Il valore di una riga `voce = valore` del file della fonte, o "" se manca."""
    try:
        testo = (file or fonte_locale()).read_text(encoding="utf-8")
    except (OSError, ValueError):
        return ""
    for riga in testo.splitlines():
        if riga.lstrip().startswith("#") or "=" not in riga:
            continue
        chiave, valore = (x.strip() for x in riga.split("=", 1))
        if chiave == voce and valore:
            return valore
    return ""


def comando_ponte(adattatore) -> list:
    """Il comando che fa parlare un adattatore coi verbi di `arturo todo`. Il percorso esce sempre nella stessa forma: su
    Windows fonte-task.local lo scrive con le barre dritte, e `accendi` lo confronta con quello del collaudo."""
    return [sys.executable, str(Path(os.path.realpath(__file__)).with_name("fonte_ponte.py")), str(Path(adattatore))]


def comando_fonte(file: Path | None = None) -> list | None:
    """Il comando della fonte esterna, già diviso, o None se non c'è (vale l'archivio di Arturo)."""
    import shlex
    try:
        parti = shlex.split(_voce_fonte("comando", file))
    except ValueError:
        return None
    if not parti:
        # Il percorso si legge intero, senza shlex: una cartella di casa può avere uno spazio nel nome.
        adattatore = _voce_fonte("adattatore", file)
        return comando_ponte(os.path.expanduser(adattatore)) if adattatore else None
    return [os.path.expanduser(p) for p in parti]


def nome_detto_fonte(file: Path | None = None) -> str:
    """Il nome dello strumento come la persona lo dice ("Notion"), dalla riga facoltativa `nome = …` (#6982)."""
    return " ".join(pulisci(_voce_fonte("nome", file)).split())[:40]
