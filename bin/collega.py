#!/usr/bin/env python3
"""arturo collega: collega i todo a un database della persona, e lo accende solo dopo un collaudo riuscito (#6982).

Uso: arturo collega                                    dove sono i todo, e la descrizione data in "Nuovo progetto"
     arturo collega chiave NOME                        chiede la chiave e la salva nel portachiavi (in un terminale vero)
     arturo collega prova FONTE [--progetto P]         solo lettura: quanti todo vede, e tre da guardare
     arturo collega collauda FONTE [--progetto P]      scrive un todo di prova, lo cambia, lo ferma e lo chiude
     arturo collega accendi FONTE [--nome Notion]      da qui i todo stanno nel database; vuole il collaudo riuscito
     arturo collega porta [--prova]                    copia nel database i todo aperti di questo computer
     arturo collega spegni                             i todo tornano nell'archivio di questo computer

FONTE è un adattatore (file .py, vedi bin/fonte_ponte.py) oppure --comando "programma argomenti", un programma intero che
risponde ai verbi di docs/fonte-task.md. La guida per la sessione che collega è shared/collega-database.md.

Il collaudo prova i verbi come li usa Arturo, da fuori: ogni scrittura si rilegge con un processo nuovo, e con un
adattatore anche con una copia vuota, così conta solo ciò che sta davvero nel database. Finché non è riuscito `accendi`
rifiuta, e dopo aver acceso rilegge: se la lettura non riesce toglie il file. I todo restano sempre da una parte leggibile.

Exit: 0 fatto · 2 uso sbagliato o rifiuto, niente di acceso · 3 il database non risponde o il collaudo è rosso.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

QUI = Path(os.path.realpath(__file__)).parent
sys.path.insert(0, str(QUI))
import fonte_ponte as fp  # noqa: E402
import todo_store as ts  # noqa: E402

VALE = 7            # giorni: oltre, il collaudo si rifà
ATTESA = 120        # secondi, come `arturo todo`
TIPI = ("tu", "decidi", "io", "fermo")
USO = __doc__.split("\n\n")[1]


class Rifiuto(Exception):
    def __init__(self, testo: str, codice: int = 2):
        super().__init__(testo)
        self.codice = codice


class Passo(Exception):
    """Un passo del collaudo non è riuscito."""


# --- la fonte da provare -----------------------------------------------------------------------------

class Bersaglio:
    """Un adattatore o un programma intero, lanciato come lo lancerebbe `arturo todo`."""

    def __init__(self, valori: dict):
        file, comando = valori.get("fonte"), valori.get("--comando")
        if bool(file) == bool(comando):
            raise Rifiuto(f"serve un adattatore oppure --comando\n\n{USO}")
        self.adattatore = Path(os.path.abspath(os.path.expanduser(file))) if file else None
        if self.adattatore:
            if not self.adattatore.is_file():
                raise Rifiuto(f"non trovo {self.adattatore}")
            self.comando, self.riga = ts.comando_ponte(self.adattatore), f"adattatore = {self.adattatore.as_posix()}"
            contenuto = self.adattatore.read_bytes()
        else:
            self.comando = [os.path.expanduser(p) for p in shlex.split(comando)]
            self.riga = f"comando = {comando}"
            contenuto = comando.encode("utf-8")
            for p in self.comando:  # un programma cambiato dopo il collaudo non è quello provato
                with fp.contextlib.suppress(OSError):
                    contenuto += Path(p).read_bytes() if Path(p).is_file() and Path(p).suffix else b""
        self.impronta = hashlib.sha256(contenuto).hexdigest()

    def lancia(self, *argomenti: str, copia: str | None = None):
        ambiente = {**os.environ, "PYTHONIOENCODING": "utf-8"}
        if copia:
            ambiente["ARTURO_FONTE_COPIA"] = copia
        try:
            r = subprocess.run([*self.comando, *argomenti], capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=ATTESA, env=ambiente)
        except (OSError, subprocess.SubprocessError) as e:
            return 3, "", str(e)
        return r.returncode, r.stdout, r.stderr.strip()

    def leggi(self, *altro: str, copia: str | None = None) -> dict:
        """La vista della fonte, controllata sul contratto. Passo con il motivo se non va."""
        codice, uscita, errore = self.lancia("--json", *altro, copia=copia)
        if codice != 0:
            raise Passo(_ultima(errore) or f"la lettura esce con {codice}")
        self.avvisi = [r.split("Attenzione: ", 1)[1] for r in errore.splitlines() if "Attenzione: " in r]
        try:
            v = json.loads(uscita)
        except ValueError:
            raise Passo("la lettura con --json non è JSON") from None
        gruppi = v.get("gruppi") if isinstance(v, dict) else None
        if not isinstance(gruppi, list):
            raise Passo('nel JSON manca l\'elenco "gruppi"')
        visti = set()
        for g in gruppi:
            if not isinstance(g, dict) or g.get("tipo") not in TIPI or not isinstance(g.get("todo"), list):
                raise Passo(f'un gruppo non ha "tipo" fra {", ".join(TIPI)} e l\'elenco "todo"')
            for t in g["todo"]:
                if not isinstance(t, dict) or type(t.get("id")) is not int or not str(t.get("titolo") or "").strip():
                    raise Passo("un todo non ha un id numerico e un titolo")
                if t["id"] in visti:
                    raise Passo(f"il numero {t['id']} vale per due todo")
                visti.add(t["id"])
        return v


def _ultima(testo: str) -> str:
    righe = [r for r in testo.splitlines() if r.strip() and "Attenzione: " not in r]
    return righe[-1].replace("Errore: ", "", 1)[:300] if righe else ""


def aperti(v: dict) -> dict:
    return {t["id"]: dict(t, tipo=g["tipo"]) for g in v["gruppi"] for t in g["todo"]}


# --- il collaudo ------------------------------------------------------------------------------------------

def collaudo(b: Bersaglio, progetto: str, dillo=print) -> bool:
    """I verbi obbligatori su un todo di prova. True se tutti riescono. Il todo di prova finisce chiuso."""
    segno = uuid.uuid4().hex[:6]
    titolo, nuovo = f"Prova di Arturo {segno}, si può cancellare", f"Prova di Arturo {segno} cambiata, si può cancellare"
    scadenza = (ts.oggi() + dt.timedelta(days=9)).isoformat()
    cartelle = []

    def copia() -> str | None:
        if not b.adattatore:
            return None
        cartelle.append(tempfile.mkdtemp(prefix="arturo-collaudo-"))
        return cartelle[-1]

    mia, numero, passo = copia(), None, "leggere"

    def verbo(*argomenti: str) -> str:
        codice, uscita, errore = b.lancia(*argomenti, copia=mia)
        if codice != 0:
            raise Passo(_ultima(errore) or f"esce con {codice}")
        return uscita

    def rivisto(cercato: str) -> dict | None:
        """Il todo di prova come lo vede chi apre il database adesso: con un adattatore, da una copia vuota."""
        return next((t for t in aperti(b.leggi(copia=copia())).values() if t["titolo"] == cercato), None)

    try:
        prima = aperti(b.leggi("--tutti", copia=mia))
        if {k: t["titolo"] for k, t in aperti(b.leggi(copia=mia)).items()} != {k: t["titolo"] for k, t in prima.items()}:
            raise Passo("due letture di fila danno numeri diversi agli stessi todo")
        dillo(f"  sì  leggere: {len(prima)} todo aperti")

        passo = "aggiungere"
        nuova = ("aggiungi", titolo, "--progetto", progetto, "--chi", "io")
        codice, uscita, errore = b.lancia(*nuova, copia=mia)
        if codice == 4:  # il todo di prova di un collaudo andato male è ancora aperto, e il titolo gli somiglia
            uscita = verbo(*nuova, "--forza")
        elif codice != 0:
            raise Passo(_ultima(errore) or f"esce con {codice}")
        trovato = ts.re.search(r"#(\d+)", uscita)
        if not trovato:
            raise Passo("la risposta non ha il numero del todo nella forma #12")
        numero = trovato.group(1)
        if not rivisto(titolo):
            raise Passo("ha detto di averlo aggiunto, ma rileggendo il database il todo di prova non c'è")
        dillo("  sì  aggiungere un todo di prova, riletto dal database")

        passo = "cambiare"
        verbo("modifica", numero, "--titolo", nuovo, "--scadenza", scadenza)
        t = rivisto(nuovo)
        if not t:
            raise Passo("ha detto di aver cambiato il titolo, ma rileggendo il database è quello di prima")
        ha_scadenza = not b.adattatore or "scadenza" in fp.Fonte(b.adattatore).campi
        if b.adattatore and ha_scadenza and t.get("scadenza") != scadenza:
            raise Passo(f"la scadenza riletta è {t.get('scadenza')}, non {scadenza}")
        dillo("  sì  cambiare titolo" + (" e scadenza, riletti" if ha_scadenza else ", riletto; la scadenza resta su questo computer"))

        passo = "annotare e fermare"
        verbo("nota", numero, "Nota di prova di Arturo")
        verbo("ferma", numero, "motivo di prova")
        dopo = aperti(b.leggi(copia=mia)).get(int(numero))
        if not dopo or dopo["tipo"] != "fermo":
            raise Passo("dopo ferma il todo di prova non è fra i fermi")
        dillo("  sì  annotare e fermare")

        passo = "chiudere"
        verbo("fatto", numero)
        if rivisto(nuovo):
            raise Passo("ha detto di averlo chiuso, ma rileggendo il database è ancora aperto")
        chiusi = b.leggi("--tutti", copia=mia).get("chiusi_todo") or []
        if not any(str(t.get("id")) == numero for t in chiusi if isinstance(t, dict)):
            raise Passo("con --tutti il todo di prova non è fra i chiusi")
        numero = None
        dillo("  sì  chiudere, riletto dal database")

        passo = "rifiutare un numero che non esiste"
        codice = b.lancia("fatto", "999999999", copia=mia)[0]
        if codice != 2:
            raise Passo(f"esce con {codice}, deve uscire con 2")
        dillo("  sì  rifiutare un numero che non esiste")

        passo = "lasciare stare gli altri todo"
        ora = aperti(b.leggi(copia=mia))
        cambiati = [t["titolo"] for k, t in prima.items() if ora.get(k, {}).get("titolo") != t["titolo"]]
        if cambiati:
            raise Passo(f"{len(cambiati)} todo sono diversi da prima: {'; '.join(cambiati[:3])}")
        dillo("  sì  lasciare stare gli altri todo")
        return True
    except (Passo, fp.FonteGiu, fp.Adattatore) as e:
        dillo(f"  NO  {passo}: {e}")
        if passo != "leggere":
            chiuso = numero and b.lancia("fatto", numero, copia=mia)[0] == 0
            dillo(f"      Il todo di prova è \"{titolo}\": " + ("è rimasto chiuso, si può cancellare." if chiuso
                                                              else "guarda nel database se è rimasto, e cancellalo."))
        return False
    finally:
        for c in cartelle:
            shutil.rmtree(c, ignore_errors=True)


def file_esito() -> Path:
    return ts.percorso().with_name("collaudo.json")


# --- i comandi -----------------------------------------------------------------------------------------------

def progetto_di_prova(v: dict, chiesto: str | None) -> str:
    """Un progetto che il database ha già: un nome nuovo in un campo a scelta chiusa verrebbe rifiutato."""
    return chiesto or next((t["progetto"] for t in aperti(v).values() if t.get("progetto")), "generale")


def stato(come_json: bool) -> int:
    import dove_task  # noqa: PLC0415
    d = dove_task.leggi()
    if come_json:
        print(json.dumps(dict(d, file=ts.nome_fonte()), ensure_ascii=False))
        return 0
    if d["fonte"]:
        print(f"I todo stanno in: {d['fonte']} ({ts.nome_fonte()}). Per tornare a questo computer: arturo collega spegni")
        return 0
    print("I todo stanno in: questo computer.")
    if d["scelta"] == "database":
        campi = ", ".join(f"{k}: {v}" for k, v in (d["campi"] or {}).items() if v)
        print(f"Da collegare: {d['strumento'] or 'un database'}\n  descrizione: {d['descrizione']}\n  campi approvati: {campi}")
    return 0


def chiave(nome: str) -> int:
    """La chiave la legge il programma di sistema, dal terminale: non passa da qui, né da un argomento o da un file."""
    if not nome or not all(c.isalnum() or c in "-_" for c in nome):
        raise Rifiuto("il nome della chiave ha solo lettere, cifre e trattini: arturo collega chiave notion")
    if not sys.stdin.isatty():
        raise Rifiuto("la chiave la scrive la persona, in una finestra del terminale: lancia lì questo comando. Mai in chat")
    voce = fp.servizio(nome)
    if os.name == "nt":
        comando = ["cmdkey", f"/generic:{voce}", "/user:arturo", "/pass"]
    elif sys.platform == "darwin":
        comando = ["security", "add-generic-password", "-U", "-a", "arturo", "-s", voce, "-w"]
    else:
        comando = ["secret-tool", "store", "--label", f"Arturo: {nome}", "servizio", voce]
    volte = " Il Mac te la chiede due volte: incollala di nuovo." if sys.platform == "darwin" else ""
    print(f"Incolla la chiave di {nome} e premi Invio. Mentre la incolli non si vede niente: è normale.{volte}")
    try:
        esito = subprocess.run(comando).returncode
    except OSError as e:
        raise Rifiuto(f"il portachiavi non risponde ({e}): su un server usa la variabile {fp.nome_variabile(nome)}") from None
    if esito != 0:
        raise Rifiuto("la chiave non è salvata: riprova")
    print(f"Salvata nel portachiavi: {len(fp.segreto(nome))} caratteri. Puoi chiudere questa finestra.")
    return 0


def prova(b: Bersaglio, valori: dict) -> int:
    cartella = tempfile.mkdtemp(prefix="arturo-collaudo-") if b.adattatore else None
    try:
        v = b.leggi(copia=cartella)
    except Passo as e:
        raise Rifiuto(f"non riesco a leggere: {e}. I todo restano dove sono", 3) from None
    finally:
        if cartella:
            shutil.rmtree(cartella, ignore_errors=True)
    tutti = [t for t in aperti(v).values() if valori.get("--progetto") in (None, t.get("progetto"))]
    if valori.get("--json"):
        print(json.dumps({"aperti": len(tutti), "todo": tutti[:3], "avvisi": b.avvisi}, ensure_ascii=False))
        return 0
    print(f"Letti {len(tutti)} todo aperti. Non ho scritto niente." + (" I primi tre:" if tutti else ""))
    for t in tutti[:3]:
        print(f"  {t['titolo']}\n      progetto: {t.get('progetto') or '-'} · scadenza: {t.get('scadenza') or '-'}"
              f" · stato: {t.get('stato') or '-'}")
    for a in b.avvisi:
        print(f"Attenzione: {a}")
    return 0


def collauda(b: Bersaglio, valori: dict) -> int:
    cartella = tempfile.mkdtemp(prefix="arturo-collaudo-") if b.adattatore else None
    try:
        progetto = progetto_di_prova(b.leggi(copia=cartella), valori.get("--progetto"))
    except Passo:
        progetto = valori.get("--progetto") or "generale"  # il motivo lo dice il primo passo del collaudo
    finally:
        if cartella:
            shutil.rmtree(cartella, ignore_errors=True)
    print(f"Collaudo, con un todo di prova nel progetto {progetto}:")
    riuscito = collaudo(b, progetto)
    ts.scrivi_json_atomico(file_esito(), {"impronta": b.impronta, "riuscito": riuscito,
                                          "quando": dt.datetime.now().astimezone().isoformat(timespec="seconds")})
    print("Collaudo riuscito: si può accendere con arturo collega accendi." if riuscito
          else "Collaudo non riuscito: i todo restano dove sono.")
    return 0 if riuscito else 3


def accendi(b: Bersaglio, valori: dict) -> int:
    if ts.comando_fonte():
        raise Rifiuto(f"c'è già una fonte in {ts.nome_fonte()}: prima arturo collega spegni")
    esito = fp._json(file_esito())
    try:
        giorni = (dt.datetime.now().astimezone() - dt.datetime.fromisoformat(str(esito.get("quando")))).days
    except (ValueError, TypeError):
        giorni = VALE + 1
    if esito.get("riuscito") is not True or esito.get("impronta") != b.impronta or giorni > VALE:
        raise Rifiuto("non c'è un collaudo riuscito di questa versione: lancia prima arturo collega collauda. "
                      "I todo restano dove sono")
    nome = " ".join(ts.pulisci(valori.get("--nome") or (fp.Fonte(b.adattatore).nome if b.adattatore else "")).split())[:40]
    file = ts.fonte_locale()
    file.parent.mkdir(parents=True, exist_ok=True)
    da_parte = None
    if file.exists():  # un file senza comando è della persona: note, o una riga spenta con #
        da_parte = file.with_name(file.name + ".prima")
        shutil.copy2(str(file), str(da_parte))
    file.write_text(f"# Scritto da arturo collega. Per tornare all'archivio di Arturo: arturo collega spegni\n{b.riga}\n"
                    + (f"nome = {nome}\n" if nome else ""), encoding="utf-8")
    # Si rilegge da dove leggono tutti, `arturo todo`: se non riesce, il file se ne va e i todo restano qui.
    try:
        r = subprocess.run([sys.executable, str(QUI / "arturo"), "todo", "--json"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=ATTESA)
        letto = r.returncode == 0 and ts.comando_fonte() == b.comando and "gruppi" in json.loads(r.stdout)
        motivo = _ultima(r.stderr)
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        letto, motivo = False, str(e)
    if not letto:
        if da_parte:
            os.replace(str(da_parte), str(file))
        else:
            file.unlink()
        raise Rifiuto(f"dopo l'accensione la lettura non riesce ({motivo}): ho rimesso tutto com'era, i todo restano qui", 3)
    print(f"Acceso: i todo adesso stanno in {nome or 'il tuo database'}. Letti {len(aperti(json.loads(r.stdout)))} aperti.")
    qui = sum(t["stato"] in ts.APERTI and t["progetto"] != ts.PROGETTO_PERCORSO for t in ts.carica()[0].values())
    if qui and b.adattatore:
        print(f"Su questo computer ce ne sono {qui} aperti, che da ora non si vedono più: arturo collega porta li copia di là.")
    return 0


def porta(valori: dict) -> int:
    comando = ts.comando_fonte()
    if not comando or len(comando) < 3 or Path(comando[1]).name != "fonte_ponte.py":
        raise Rifiuto("serve una fonte accesa con un adattatore: prima arturo collega accendi")
    try:
        r = subprocess.run([*comando, "porta-da-arturo", *(["--prova"] if valori.get("--prova") else [])], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=1800)
        d = json.loads(r.stdout) if r.returncode == 0 else {}
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        raise Rifiuto(f"non riesco a copiare i todo: {e}", 3) from None
    if r.returncode != 0:
        raise Rifiuto(f"la copia si è fermata: {_ultima(r.stderr)}. Quelli già arrivati restano: rilanciando riparte dagli altri", 3)
    if "portati" in d:
        print(f"Copiati {d['portati']} todo, coi loro numeri. L'archivio di questo computer resta com'era: è la copia di prima.")
    else:
        print(f"Da copiare: {d['da_portare']} todo aperti." + "".join(f"\n  {t}" for t in d["titoli"][:10]))
    return 0


def spegni() -> int:
    if not ts.comando_fonte():
        print("I todo sono già su questo computer: niente da spegnere.")
        return 0
    file = ts.fonte_locale()
    os.replace(str(file), str(file.with_name(file.name + ".spento")))
    if ts.comando_fonte():
        raise Rifiuto(f"c'è un'altra fonte in {ts.nome_fonte()}: è scritta a mano, toglila tu", 3)
    print(f"Spento: i todo sono quelli di questo computer. Nel database non è cambiato niente. "
          f"Il collegamento resta in {file.name}.spento.")
    return 0


def main(argv: list) -> int:
    valori, liberi, i = {}, [], 0
    while i < len(argv):
        a = argv[i]
        if a in ("--json", "--prova"):
            valori[a] = True
        elif a in ("--comando", "--progetto", "--nome"):
            i += 1
            if i >= len(argv):
                print(f"Errore: manca il valore di {a}\n\n{USO}", file=sys.stderr)
                return 2
            valori[a] = argv[i]
        else:
            liberi.append(a)
        i += 1
    cosa = liberi.pop(0) if liberi else ""
    if len(liberi) > 1 or any(x.startswith("-") for x in [cosa, *liberi]):
        print(USO, file=sys.stderr)
        return 0 if cosa in ("-h", "--help") else 2
    if liberi:
        valori["fonte"] = liberi[0]
    if valori.get("--progetto"):
        valori["--progetto"] = ts.nome_progetto(valori["--progetto"])
    try:
        if cosa == "":
            return stato(bool(valori.get("--json")))
        if cosa == "chiave":
            return chiave(valori.get("fonte", ""))
        if cosa == "porta":
            return porta(valori)
        if cosa == "spegni":
            return spegni()
        if cosa in ("prova", "collauda", "accendi"):
            return {"prova": prova, "collauda": collauda, "accendi": accendi}[cosa](Bersaglio(valori), valori)
    except Rifiuto as e:
        print(f"Errore: {e}", file=sys.stderr)
        return e.codice
    except (fp.FonteGiu, fp.Adattatore) as e:
        print(f"Errore: {fp.pulito(e)}", file=sys.stderr)
        return 3
    except (OSError, ValueError) as e:
        print(f"Errore: {e}", file=sys.stderr)
        return 2
    print(USO, file=sys.stderr)
    return 2


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
