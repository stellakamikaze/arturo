#!/usr/bin/env python3
"""Il ponte fra `arturo todo` e un database della persona: tutti i verbi di docs/fonte-task.md con tre funzioni (#6982).

Uso: fonte_ponte.py ADATTATORE.py <argomenti di arturo todo>

Lo lancia `arturo todo` quando fonte-task.local ha la riga `adattatore = …`. L'adattatore è un file Python corto, scritto
dalla sessione "Collega il database" (shared/collega-database.md):

    NOME = "Notion"
    CAMPI = ("titolo", "progetto", "scadenza", "stato")   # quelli che il database ha davvero: titolo e stato servono
    VALORI = {"stato": {"da fare": "To do", "in corso": "Doing", "fatto": ["Done", "Archived"]}}
    def leggi():                 # ogni riga: {"chiave": id stabile, "titolo": …, "stato": …, …}
    def aggiungi(campi):         # torna la chiave della riga nuova
    def cambia(chiave, campi):   # solo i campi da cambiare
    def nota(chiave, testo):     # facoltativa: senza, le note restano su questo computer

Come funziona. Accanto all'archivio di Arturo c'è una copia del database nella stessa forma (data/todo/fonti/<nome>/):
dà i numeri ai todo e tiene ciò che il database non ha (chi, note, legami, quando). A ogni chiamata:
  1. legge il database e porta nella copia le differenze: per i campi che il database ha, vince lui;
  2. lancia il verbo di `arturo todo` sulla copia;
  3. scrive nel database quello che il verbo ha cambiato. Solo dopo stampa la conferma.
Se 1 o 3 non riescono esce 3 senza conferma; alla lettura dopo la copia torna uguale al database.

Una riga già chiusa che non era mai stata aperta qui non entra: un database con anni di storia non riempie la lista. Una
riga che sparisce dal database diventa "scartato"; se ne spariscono tante insieme si aspetta un giorno, perché di solito è
una lettura a metà. Le letture entro FRESCA secondi dalla precedente usano la copia.

Exit: quelli di `arturo todo`, più 3 se il database non risponde o l'esito è incerto.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

QUI = Path(os.path.realpath(__file__)).parent
sys.path.insert(0, str(QUI))
import todo_store as ts  # noqa: E402

# L'adattatore scrive "from fonte_ponte import chiama, segreto": deve trovare questo modulo, non una seconda copia.
sys.modules.setdefault("fonte_ponte", sys.modules[__name__])

FRESCA = 15        # secondi: /inizio e il pannello leggono più volte di fila
ATTESA_RETE = 20   # secondi per una chiamata al database
CHIUSI = ("fatto", "scartato")
CAMPI_NOTI = ("titolo", "progetto", "scadenza", "stato", "priorita", "chi")
OBBLIGATORI = ("titolo", "stato")
RIPIEGO = {"in corso": "da fare", "fermo": "da fare", "scartato": "fatto"}  # uno stato che il database non ha
TANTI = 5          # righe sparite insieme: oltre, e se sono più di metà, si aspetta un giorno
LEGGONO = ("lista", "oggi", "progetti", "mostra", "chiavi", "decisioni", "catalogo")
_VISTI = set()     # i segreti letti in questa chiamata: non escono in un messaggio d'errore


class FonteGiu(Exception):
    """Il database non risponde, rifiuta la chiave o ha risposto una cosa che non si capisce: exit 3."""


class Adattatore(Exception):
    """L'adattatore è scritto male: exit 3, il messaggio dice cosa correggere."""


# --- gli aiuti per l'adattatore ---------------------------------------------------------------------

def nome_variabile(nome: str) -> str:
    return "ARTURO_CHIAVE_" + "".join(c if c.isalnum() else "_" for c in nome).upper()


def servizio(nome: str) -> str:
    """Il nome della voce nel portachiavi."""
    return f"arturo-fonte-{nome}"


def _da_windows(nome: str) -> str:
    """Una credenziale generica del Gestore credenziali di Windows."""
    import ctypes
    from ctypes import wintypes

    class Voce(ctypes.Structure):
        _fields_ = [("Flags", wintypes.DWORD), ("Type", wintypes.DWORD), ("TargetName", wintypes.LPWSTR),
                    ("Comment", wintypes.LPWSTR), ("LastWritten", wintypes.FILETIME), ("Quanti", wintypes.DWORD),
                    ("Dati", ctypes.POINTER(ctypes.c_ubyte)), ("Persist", wintypes.DWORD), ("AttrQuanti", wintypes.DWORD),
                    ("Attr", ctypes.c_void_p), ("Alias", wintypes.LPWSTR), ("Utente", wintypes.LPWSTR)]

    api = ctypes.WinDLL("advapi32", use_last_error=True)
    puntatore = ctypes.POINTER(Voce)()
    if not api.CredReadW(servizio(nome), 1, 0, ctypes.byref(puntatore)):
        return ""
    try:
        return bytes(puntatore.contents.Dati[:puntatore.contents.Quanti]).decode("utf-16-le", "replace")
    finally:
        api.CredFree(puntatore)


def segreto(nome: str) -> str:
    """La chiave salvata con `arturo collega chiave NOME`: dal portachiavi del sistema, mai da un file di codice.

    Prima guarda la variabile ARTURO_CHIAVE_<NOME>: serve su un server senza portachiavi, e ai banchi."""
    valore = os.environ.get(nome_variabile(nome), "")
    if not valore:
        try:
            if os.name == "nt":
                valore = _da_windows(nome)
            else:
                comando = (["security", "find-generic-password", "-s", servizio(nome), "-w"] if sys.platform == "darwin"
                           else ["secret-tool", "lookup", "servizio", servizio(nome)])
                r = subprocess.run(comando, capture_output=True, text=True, timeout=20)
                valore = r.stdout.rstrip("\n") if r.returncode == 0 else ""
        except (OSError, subprocess.SubprocessError, ValueError):
            valore = ""
    if not valore:
        raise FonteGiu(f"manca la chiave \"{nome}\": va salvata con arturo collega chiave {nome}")
    _VISTI.add(valore)
    return valore


def chiama(metodo: str, indirizzo: str, dati=None, intestazioni: dict | None = None):
    """Una chiamata HTTP con JSON in andata e in ritorno. Ogni rifiuto è FonteGiu, con un motivo leggibile."""
    corpo = None if dati is None else json.dumps(dati, ensure_ascii=False).encode("utf-8")
    testa = {"Accept": "application/json", "User-Agent": "arturo", **({"Content-Type": "application/json"} if corpo else {}),
             **(intestazioni or {})}
    richiesta = urllib.request.Request(indirizzo, data=corpo, headers=testa, method=metodo)
    try:
        with urllib.request.urlopen(richiesta, timeout=ATTESA_RETE) as r:
            testo = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        spiega = {401: "la chiave non è valida", 403: "la chiave non ha il permesso", 404: "non trova la tabella o la riga",
                  429: "troppe richieste, riprova fra un minuto"}.get(e.code, "ha rifiutato la richiesta")
        with contextlib.suppress(Exception):
            spiega += ": " + " ".join(e.read(400).decode("utf-8", "replace").split())[:200]
        raise FonteGiu(f"risponde {e.code}, {spiega}") from None
    except (OSError, ValueError) as e:
        raise FonteGiu(f"non risponde ({getattr(e, 'reason', None) or e})") from None
    try:
        return json.loads(testo) if testo.strip() else None
    except ValueError:
        raise FonteGiu("ha risposto una pagina che non è JSON: controlla l'indirizzo") from None


# --- l'adattatore ------------------------------------------------------------------------------------

def _piatto(valore) -> str:
    return " ".join(ts.pulisci("" if valore is None else valore).split())


class Fonte:
    """Un adattatore caricato e controllato, con le traduzioni fra i valori del database e quelli di Arturo."""

    def __init__(self, file: Path):
        self.file = file
        spec = importlib.util.spec_from_file_location("adattatore_della_persona", str(file))
        if not file.is_file() or spec is None or spec.loader is None:
            raise Adattatore(f"non trovo l'adattatore {file}")
        self.mod = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(self.mod)
        except FonteGiu:
            raise
        except Exception as e:  # noqa: BLE001 - è codice della persona: un errore qualunque è "non funziona"
            raise Adattatore(f"l'adattatore {file.name} non si carica: {type(e).__name__}: {e}") from None
        self.nome = _piatto(getattr(self.mod, "NOME", "")) or file.stem
        self.campi = tuple(getattr(self.mod, "CAMPI", ()))
        strani = [c for c in self.campi if c not in CAMPI_NOTI] + [f"manca {c}" for c in OBBLIGATORI if c not in self.campi]
        if strani:
            raise Adattatore(f"CAMPI di {file.name}: {', '.join(map(str, strani))}. Ammessi: {', '.join(CAMPI_NOTI)}")
        for funzione in ("leggi", "aggiungi", "cambia"):
            if not callable(getattr(self.mod, funzione, None)):
                raise Adattatore(f"in {file.name} manca la funzione {funzione}()")
        valori = getattr(self.mod, "VALORI", {})
        self.verso, self.da = {}, {}
        for campo, ammessi in (("stato", ts.STATI), ("priorita", ts.PRIORITA), ("chi", ts.CHI)):
            tabella = valori.get(campo, {}) if isinstance(valori, dict) else {}
            if campo in self.campi and not tabella or any(k not in ammessi for k in tabella):
                raise Adattatore(f"VALORI[\"{campo}\"] di {file.name}: una voce per ogni valore, fra {', '.join(ammessi)}")
            elenchi = {k: list(v) if isinstance(v, (list, tuple)) else [v] for k, v in tabella.items()}
            self.verso[campo] = {k: v[0] for k, v in elenchi.items()}
            self.da[campo] = {_piatto(x).casefold(): k for k, v in elenchi.items() for x in v}
        if not {"da fare", "fatto"} <= set(self.verso["stato"]):
            raise Adattatore(f"VALORI[\"stato\"] di {file.name}: servono almeno \"da fare\" e \"fatto\"")
        self.etichette = {}  # slug del progetto -> come lo scrive il database
        self.avvisi = []

    def _prova(self, cosa: str, funzione, *argomenti):
        try:
            return funzione(*argomenti)
        except FonteGiu:
            raise
        except Exception as e:  # noqa: BLE001
            riga = e.__traceback__
            while riga and riga.tb_next:
                riga = riga.tb_next
            raise Adattatore(f"{cosa}() di {self.file.name} cade alla riga {riga.tb_lineno if riga else '?'}: "
                             f"{type(e).__name__}: {e}") from None

    def righe(self) -> dict:
        """{chiave: campi nella forma di Arturo}. Una riga senza titolo si salta, un valore ignoto diventa un avviso."""
        lette = self._prova("leggi", self.mod.leggi)
        if not isinstance(lette, (list, tuple)):
            raise Adattatore(f"leggi() di {self.file.name} deve tornare un elenco, anche vuoto")
        fuori, senza_titolo, ignoti = {}, 0, {}
        for r in lette:
            if not isinstance(r, dict) or not _piatto(r.get("chiave")):
                raise Adattatore(f"leggi() di {self.file.name}: ogni riga è un dizionario con una \"chiave\"")
            chiave = _piatto(r["chiave"])
            if chiave in fuori:
                raise Adattatore(f"leggi() di {self.file.name}: la chiave {chiave} c'è due volte, e deve essere unica")
            if not _piatto(r.get("titolo")):
                senza_titolo += 1
                continue
            v = {"titolo": _piatto(r["titolo"])}
            if "progetto" in self.campi:
                scritto = _piatto(r.get("progetto"))
                v["progetto"] = ts.nome_progetto(scritto) or "generale"
                if scritto:
                    self.etichette.setdefault(v["progetto"], scritto)
            if "scadenza" in self.campi:
                scritto = _piatto(r.get("scadenza"))
                try:
                    v["scadenza"] = ts.data(scritto[:10] if scritto[4:5] == "-" else scritto)
                except ts.ErroreTodo:
                    ignoti.setdefault(f"scadenza \"{scritto}\"", 0)
                    ignoti[f"scadenza \"{scritto}\""] += 1
            for campo in ("stato", "priorita", "chi"):
                if campo not in self.campi:
                    continue
                scritto = _piatto(r.get(campo))
                valore = self.da[campo].get(scritto.casefold())
                if valore is None and scritto:
                    ignoti[f"{campo} \"{scritto}\""] = ignoti.get(f"{campo} \"{scritto}\"", 0) + 1
                if valore or campo == "stato":
                    v[campo] = valore or "da fare"
            fuori[chiave] = v
        if senza_titolo:
            self.avvisi.append(f"{self.nome}: {senza_titolo} righe senza titolo, saltate")
        self.avvisi += [f"{self.nome}: {cosa} in {n} righe non è previsto dall'adattatore" for cosa, n in ignoti.items()]
        return fuori

    def pari(self, campo: str, qui: str, la: str) -> bool:
        """Il valore di Arturo e quello del database dicono la stessa cosa, contando gli stati che il database non ha."""
        if campo == "stato" and qui not in self.verso["stato"]:
            qui = RIPIEGO.get(qui, qui)
            qui = qui if qui in self.verso["stato"] else "da fare"
        return qui == la

    def fuori(self, campo: str, valore: str):
        """Il valore di Arturo come lo scrive il database."""
        if campo == "progetto":
            return self.etichette.get(valore, "" if valore == "generale" else valore)
        if campo in ("stato", "priorita", "chi"):
            tabella = self.verso[campo]
            return tabella[valore] if valore in tabella else tabella.get(RIPIEGO.get(valore, ""), "")
        return valore


# --- la copia ------------------------------------------------------------------------------------------

class Blocco(ts.Lucchetto):
    """Il lucchetto della copia: dentro c'è una chiamata di rete, quindi dura di più e si tiene vivo da solo."""
    ATTESA = 90

    def __enter__(self):
        super().__enter__()
        self.fine = threading.Event()
        threading.Thread(target=self._batti, daemon=True).start()
        return self

    def _batti(self):
        while not self.fine.wait(2):
            with contextlib.suppress(OSError):
                os.utime(str(self.file))

    def __exit__(self, *_):
        self.fine.set()
        super().__exit__(*_)


def _json(file: Path) -> dict:
    try:
        d = json.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


class Copia:
    def __init__(self, fonte: Fonte):
        self.fonte = fonte
        self.archivio = ts.percorso()  # quello di Arturo: resta com'è
        base = os.environ.get("ARTURO_FONTE_COPIA")  # il collaudo lavora su una copia sua, da buttare
        self.cartella = Path(base) if base else self.archivio.with_name("fonti") / fonte.file.stem
        self.eventi = self.cartella / "eventi.jsonl"
        self.file_chiavi = self.cartella / "chiavi.json"
        self.file_letto = self.cartella / "letto.json"
        self.chiavi = {u: str(c) for u, c in _json(self.file_chiavi).items()}

    def fresca(self) -> bool:
        if os.environ.get("ARTURO_FONTE_COPIA"):
            return False
        quando = _json(self.file_letto).get("quando")
        return isinstance(quando, (int, float)) and 0 <= time.time() - quando < FRESCA

    def allinea(self) -> None:
        """Porta nella copia le differenze del database. Per i campi che il database ha, vince lui."""
        righe = self.fonte.righe()
        todo, _ = ts.carica(self.eventi)
        di_chiave = {c: u for u, c in self.chiavi.items()}
        numero = max([ts.NUMERI_DA, *(t["id"] for t in todo.values())])
        eventi = []
        for chiave, v in righe.items():
            t = todo.get(di_chiave.get(chiave, ""))
            stato = v["stato"]
            if t is None:
                if stato in CHIUSI:
                    continue
                numero += 1
                uid = di_chiave.get(chiave) or ts.uuid.uuid4().hex
                self.chiavi[uid] = chiave
                crea = ts._evento("crea", uid, ts.normalizza({k: x for k, x in v.items() if k != "stato"}), id=numero)
                eventi.append(crea)
                if stato != "da fare":
                    eventi.append(dict(ts._evento("stato", uid, {"stato": stato, "motivo": ""}), ts=ts._dopo_di(crea["ts"])))
                continue
            diversi = {k: x for k, x in v.items() if k != "stato" and not self.fonte.pari(k, t[k], x)}
            if diversi:
                eventi.append(ts.evento_su(t, "modifica", ts.normalizza(diversi)))
            if not self.fonte.pari("stato", t["stato"], stato):
                eventi.append(ts.evento_su(t, "stato", {"stato": stato, "motivo": ""}))
        eventi += self._spariti(todo, righe)
        ts.scrivi_json_atomico(self.file_chiavi, self.chiavi)  # prima le chiavi: un todo senza chiave si scarterebbe
        if eventi:
            ts._scrivi_molti(eventi, self.eventi)

    def _spariti(self, todo: dict, righe: dict) -> list:
        nome = self.fonte.nome
        aperti = [t for t in todo.values() if t["stato"] in ts.APERTI]
        mai_arrivati = [t for t in aperti if t["uid"] not in self.chiavi]
        via = [t for t in aperti if t["uid"] in self.chiavi and self.chiavi[t["uid"]] not in righe]
        dal = _json(self.file_letto).get("spariti_dal")
        if len(via) > TANTI and 2 * len(via) > len(aperti):
            dal = dal if isinstance(dal, (int, float)) else time.time()
            if time.time() - dal < 86400:
                self.fonte.avvisi.append(f"{nome}: {len(via)} todo su {len(aperti)} non ci sono più. Se è una lettura a metà "
                                         "tornano da soli, altrimenti domani risultano scartati")
                via = []
        else:
            dal = None
        ts.scrivi_json_atomico(self.file_letto, {"quando": time.time(), "spariti_dal": dal})
        return [ts.evento_su(t, "stato", {"stato": "scartato", "motivo": f"non è arrivato in {nome}"}) for t in mai_arrivati] + \
               [ts.evento_su(t, "stato", {"stato": "scartato", "motivo": f"non è più in {nome}"}) for t in via]

    def _crea(self, uid: str, t: dict) -> None:
        campi = {c: self.fonte.fuori(c, t[c]) for c in self.fonte.campi}
        chiave = _piatto(self.fonte._prova("aggiungi", self.fonte.mod.aggiungi, campi))
        if not chiave:
            raise Adattatore(f"aggiungi() di {self.fonte.file.name} deve tornare la chiave della riga nuova")
        self.chiavi[uid] = chiave
        ts.scrivi_json_atomico(self.file_chiavi, self.chiavi)

    def _annota(self, uid: str, note: list) -> None:
        annota = getattr(self.fonte.mod, "nota", None)
        for n in note if callable(annota) else ():
            self.fonte._prova("nota", annota, self.chiavi[uid], n["testo"])

    def scaduta(self) -> None:
        """La prossima lettura torna al database: dopo una scrittura non riuscita la copia non fa fede."""
        with contextlib.suppress(OSError, ts.ErroreTodo):
            ts.scrivi_json_atomico(self.file_letto, dict(_json(self.file_letto), quando=0))

    def manda(self, prima: dict) -> None:
        """Scrive nel database quello che il verbo ha cambiato nella copia rispetto a `prima`."""
        dopo, _ = ts.carica(self.eventi)
        for uid, t in dopo.items():
            vecchio = prima.get(uid)
            if uid not in self.chiavi:
                if vecchio is not None:
                    continue
                self._crea(uid, t)
            else:
                campi = {c: self.fonte.fuori(c, t[c]) for c in self.fonte.campi
                         if vecchio is None or self.fonte.fuori(c, t[c]) != self.fonte.fuori(c, vecchio[c])}
                if campi:
                    self.fonte._prova("cambia", self.fonte.mod.cambia, self.chiavi[uid], campi)
            self._annota(uid, t["note"][len(vecchio["note"]) if vecchio else 0:])

    def porta(self, prova: bool) -> int:
        """I todo aperti dell'archivio di Arturo nel database, coi loro numeri, note e legami. L'archivio non cambia."""
        di_qui, _ = ts.carica(self.archivio)
        gia, _ = ts.carica(self.eventi)
        nuovi = {u: t for u, t in di_qui.items()
                 if t["stato"] in ts.APERTI and u not in self.chiavi and t["progetto"] != ts.PROGETTO_PERCORSO}
        if prova or not nuovi:
            print(json.dumps({"da_portare": len(nuovi), "titoli": [t["titolo"] for t in nuovi.values()]}, ensure_ascii=False))
            return 0
        occupati = {t["id"] for t in gia.values()}
        fatti = 0
        for uid, t in sorted(nuovi.items(), key=lambda x: x[1]["id"]):
            # Uno alla volta: se la rete cade a metà, quelli arrivati restano e un secondo giro riprende dagli altri.
            eventi = []
            for riga in ts._righe(self.archivio):
                try:
                    e = json.loads(riga)
                except ValueError:
                    continue
                if ts._riga_valida(e) and e["todo"] == uid:
                    eventi.append(e)
            crea = next(e for e in eventi if e["tipo"] == "crea")
            crea["id"] = t["id"] if t["id"] not in occupati else max(occupati) + 1
            occupati.add(crea["id"])
            self._crea(uid, t)  # prima il database: se cade qui, nella copia non resta un todo che non c'è
            ts._scrivi_molti(eventi, self.eventi)
            self._annota(uid, t["note"])
            fatti += 1
        print(json.dumps({"portati": fatti}, ensure_ascii=False))
        return 0


# --- i verbi ---------------------------------------------------------------------------------------------

def _cli():
    """bin/arturo come modulo: gli stessi verbi, sulla copia."""
    from importlib.machinery import SourceFileLoader
    carica = SourceFileLoader("arturo_cli", str(QUI / "arturo"))
    spec = importlib.util.spec_from_loader("arturo_cli", carica)
    modulo = importlib.util.module_from_spec(spec)
    carica.exec_module(modulo)
    return modulo


def catalogo(copia: Copia) -> int:
    aperti = {t["progetto"] for t in ts.carica(copia.eventi)[0].values() if t["stato"] in ts.APERTI}
    etichette = {**_json(copia.cartella / "etichette.json"), **copia.fonte.etichette}
    print(json.dumps({"progetti": [{"slug": s, "titolo": str(etichette.get(s, s))} for s in sorted(aperti) if s != "generale"]},
                     ensure_ascii=False))
    return 0


def esegui(fonte: Fonte, argv: list) -> int:
    copia = Copia(fonte)
    verbo = argv[0] if argv and not argv[0].startswith("-") else "lista"
    ts.NUMERI_DA = max((t["id"] for t in ts.carica(copia.archivio)[0].values()), default=0)
    stati = ts.percorso_stati(copia.archivio)  # le righe di stato dei progetti restano quelle di Arturo
    ts.percorso_stati = lambda file=None: stati
    if verbo in ("stato", "aiuto", "help"):
        ts.comando_fonte = lambda file=None: None
        return _cli().main(["todo", *argv])
    file_etichette = copia.cartella / "etichette.json"
    with Blocco(copia.eventi):
        if not (verbo in LEGGONO and copia.fresca()):
            copia.allinea()
            if fonte.etichette:
                ts.scrivi_json_atomico(file_etichette, fonte.etichette)
        for avviso in fonte.avvisi:
            print(f"Attenzione: {avviso}", file=sys.stderr)
        if verbo == "catalogo":
            return catalogo(copia)
        if verbo == "porta-da-arturo":
            try:
                return copia.porta("--prova" in argv)
            except (FonteGiu, Adattatore):
                copia.scaduta()
                raise
        prima = ts.carica(copia.eventi)[0]
        os.environ["ARTURO_TODO"] = str(copia.eventi)
        ts.comando_fonte = lambda file=None: None
        uscita = io.StringIO()  # la conferma esce solo quando il database ha scritto davvero
        with contextlib.redirect_stdout(uscita):
            codice = _cli().main(["todo", *argv])
        if verbo not in LEGGONO:
            try:
                copia.manda(prima)
            except (FonteGiu, Adattatore):
                copia.scaduta()
                raise
        sys.stdout.write(uscita.getvalue())
        return codice


def pulito(errore) -> str:
    testo = str(errore)
    for s in _VISTI:
        testo = testo.replace(s, "[chiave]")
    return testo


def main(argv: list) -> int:
    if not argv:
        print("uso: fonte_ponte.py ADATTATORE.py <argomenti di arturo todo>", file=sys.stderr)
        return 2
    sys.dont_write_bytecode = True
    file = Path(os.path.expanduser(argv[0]))
    nome = file.stem
    try:
        fonte = Fonte(file)
        nome = fonte.nome
        return esegui(fonte, argv[1:])
    except FonteGiu as e:
        print(f"Errore: {nome} {pulito(e)}" if not str(e).startswith("manca") else f"Errore: {nome}: {pulito(e)}", file=sys.stderr)
    except Adattatore as e:
        print(f"Errore: {pulito(e)}", file=sys.stderr)
    except (ts.ErroreTodo, OSError) as e:
        print(f"Errore: la copia dei task di {nome} non si aggiorna: {pulito(e)}", file=sys.stderr)
    return 3


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
