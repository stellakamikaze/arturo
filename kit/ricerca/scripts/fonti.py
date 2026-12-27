#!/usr/bin/env python3
"""Riapre le fonti di un rapporto e controlla che dicano ciò che il rapporto dice.

  fonti.py RAPPORTO.md

Nel testo ogni fatto porta il numero della sua fonte: [1], [2][5], [1, 3]. In fondo, sotto un titolo "Fonti", un elenco:

  1. [Titolo](https://indirizzo), chi pubblica, data: "frase copiata dalla fonte"
     - "un'altra frase della stessa fonte"
  2. [Contratto](carte/contratto.pdf), pagina 4: "frase copiata"

Un estratto per riga, nella lingua della fonte; "[...]" segna un taglio. L'indirizzo è una pagina web o un file accanto al
rapporto: testo, HTML, Word (.docx) e PDF, che vuole il programma pdftotext.

Una riga per ogni cosa da guardare:
- CITA       un numero di fonte che nell'elenco non c'è, o una fonte che il testo non usa mai
- INCOMPLETA una fonte senza indirizzo o senza un estratto di almeno tre parole
- NON APERTA la pagina non risponde, è vuota o vuole il browser: il motivo è sulla riga
- ESTRATTO   la frase nella fonte non c'è. Non contano maiuscole, accenti, spazi e punteggiatura
- NUMERO     una cifra del testo che la sua fonte, per come è scritta nell'elenco, non porta. 30 e trenta sono lo stesso

Esce 0 se è tutto a posto, 1 se c'è qualcosa da guardare, 2 per un errore d'uso. Non scrive niente. Ogni sito vede una visita
alla sua pagina; gli indirizzi di casa o di una rete interna non si aprono. Il senso lo controlla chi legge: una frase vera
può non reggere il fatto. Solo libreria standard, più curl. Banco: tests/test_kit.py, KT23.
"""
from __future__ import annotations

import html
import io
import ipaddress
import re
import shutil
import socket
import subprocess
import sys
import unicodedata
import zipfile
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

TETTO = 20 * 1024 * 1024
TITOLO_FONTI = re.compile(r"(?mi)^(?:#{1,6}[ \t]+|\*\*)fonti\b.*$")
RIMANDO = re.compile(r"\[\d+(?:\s*,\s*\d+)*\](?!\()")
INDIRIZZO = re.compile(r"\]\((<[^>\n]+>|(?:[^()\s]|\([^()\s]*\))+)\)|(https?://[^\s)>\"]+)")
ESTRATTO = re.compile(r'"(.+)"|“(.+)”|«(.+)»')
NUMERO = re.compile(r"\d+(?:[.,]\d+)*")
# Dove comincia una frase: dopo un punto, una riga vuota, o in testa a una voce d'elenco, un titolo, una riga di tabella.
STACCO = re.compile(r"[.!?]\s+(?=[^\W\d_a-z])|\n[ \t]*\n|\n(?=[ \t]*(?:[-*+#|>]|\d+[.)]\s))")
GIORNO = re.compile(r"\b\d{1,2}[/.]\d{1,2}[/.](?=\d{4}\b)")
IN_LETTERE = {p: str(n) for n, p in enumerate(
    "zero uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici diciassette "
    "diciotto diciannove venti".split())}
IN_LETTERE.update(trenta="30", quaranta="40", cinquanta="50", sessanta="60", settanta="70", ottanta="80", novanta="90",
                  cento="100")


class NonAperta(Exception):
    pass


class Testo(HTMLParser):
    """Il testo che si legge in una pagina."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.pezzi, self.muto = [], ""

    def handle_starttag(self, tag, attrs):
        if not self.muto and tag in ("script", "style", "template"):
            self.muto = tag

    def handle_endtag(self, tag):
        if tag == self.muto:
            self.muto = ""

    def handle_data(self, dato):
        if not self.muto:
            self.pezzi.append(dato)


def piana(testo: str) -> str:
    """Solo lettere e cifre, senza accenti: così un a capo, un trattino di fine riga o un grassetto non contano."""
    return "".join(c for c in unicodedata.normalize("NFKD", testo).casefold() if c.isalnum())


def cifre(testo: str) -> set:
    """I numeri senza separatori: 1.850, 1,850 e 1850,00 sono lo stesso. Di una data scritta in cifre conta l'anno."""
    return {re.sub(r"\D", "", re.sub(r"[.,]00?$", "", n)) for n in NUMERO.findall(GIORNO.sub("", testo))}


# --- Aprire una fonte -----------------------------------------------------------------------------------------

def pubblico(indirizzo: str) -> bool:
    """Vero se l'indirizzo porta fuori: un rapporto non deve far bussare al router o a un servizio di casa."""
    parti = urlsplit(indirizzo)
    if parti.scheme not in ("http", "https") or not parti.hostname:
        return False
    try:
        trovati = socket.getaddrinfo(parti.hostname, None)
    except (OSError, UnicodeError):
        raise NonAperta("il sito non esiste, o manca la rete")
    return all(ipaddress.ip_address(t[4][0].split("%")[0]).is_global for t in trovati)


def scarica(indirizzo: str) -> tuple:
    """(contenuto, tipo). Con curl: il Python di python.org su Mac nasce senza certificati."""
    for _ in range(6):  # i rinvii si seguono a mano, per guardare dove portano
        if not pubblico(indirizzo):
            raise NonAperta("non è un indirizzo pubblico")
        r = subprocess.run(["curl", "-qgsS", "--compressed", "--max-time", "20", "--max-filesize", str(TETTO),
                            "-A", "Mozilla/5.0 (compatible; controllo-fonti)", "-H", "Accept-Language: it,en;q=0.8",
                            "-w", "\n%{http_code}\t%{redirect_url}\t%{content_type}", indirizzo],
                           capture_output=True, timeout=30, stdin=subprocess.DEVNULL)
        corpo, _, coda = r.stdout.rpartition(b"\n")
        codice, rinvio, tipo = (coda.decode("utf-8", "replace").split("\t") + ["", ""])[:3]
        if r.returncode:
            raise NonAperta(r.stderr.decode("utf-8", "replace").strip()[-120:] or "curl non riuscito")
        if not rinvio:
            if codice != "200":
                raise NonAperta(f"il sito risponde {codice}")
            return corpo, tipo
        indirizzo = urljoin(indirizzo, rinvio)
    raise NonAperta("troppi rinvii")


def decodifica(corpo: bytes, tipo: str) -> str:
    detto = re.search(rb"charset=[\"']?([\w-]+)", tipo.encode() + b" " + corpo[:4096])
    for codifica in ("utf-8-sig", detto.group(1).decode() if detto else "cp1252", "cp1252"):
        try:
            return corpo.decode(codifica)
        except (UnicodeDecodeError, LookupError):
            pass
    return corpo.decode("utf-8", "replace")


def testo_di(corpo: bytes, tipo: str) -> str:
    if corpo[:5] == b"%PDF-":
        if not shutil.which("pdftotext"):
            raise NonAperta("è un PDF e su questo computer manca pdftotext: guardalo tu")
        r = subprocess.run(["pdftotext", "-enc", "UTF-8", "-", "-"], input=corpo, capture_output=True, timeout=60)
        testo = r.stdout.decode("utf-8", "replace")
        if not testo.strip():
            raise NonAperta("è un PDF senza testo, forse scansionato: guardalo tu")
        return testo
    if corpo[:4] == b"PK\x03\x04":
        with zipfile.ZipFile(io.BytesIO(corpo)) as z:
            if "word/document.xml" not in z.namelist():
                raise NonAperta("non è un formato che so leggere: guardalo tu")
            return html.unescape(re.sub(r"<[^>]+>", "", z.read("word/document.xml").decode("utf-8")))
    testo = decodifica(corpo, tipo)
    if "html" in tipo or re.match(r"\s*(?:<\?xml[^>]*>\s*)?<(?:!doctype html|html)\b", testo, re.I):
        pagina = Testo()
        pagina.feed(testo)
        pagina.close()
        return "".join(pagina.pezzi)
    return testo


def apri(indirizzo: str, base: Path) -> str:
    """Il testo della fonte nella forma che si confronta."""
    try:
        if re.match(r"https?://", indirizzo, re.I):
            corpo, tipo = scarica(indirizzo)
            testo = piana(testo_di(corpo, tipo))
            if len(testo) < 200 and "html" in tipo:
                raise NonAperta("la pagina è quasi vuota senza browser: guardala lì")
            return testo
        file = base / Path(unquote(indirizzo.split("#")[0])).expanduser()
        return piana(testo_di(file.read_bytes(), "text/html" if file.suffix.lower() in (".html", ".htm") else ""))
    except FileNotFoundError as e:
        raise NonAperta("manca il programma curl" if e.filename == "curl" else "il file non c'è")
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, subprocess.SubprocessError) as e:
        raise NonAperta(f"non si legge ({type(e).__name__})")


# --- Il rapporto ----------------------------------------------------------------------------------------------

def leggi_fonti(elenco: str) -> dict:
    """{numero: {"dove", "estratti", "cifre"}} dall'elenco in fondo al rapporto."""
    fonti = {}
    for blocco in re.split(r"(?m)^(?=[ \t]{0,3}(?:\d+[.)]|\[\d+\])[ \t])", elenco)[1:]:
        numero, corpo = re.match(r"\s*\[?(\d+)[.)\]]+\s*(.*)", blocco, re.S).groups()
        corpo = re.split(r"(?m)^#{1,6} ", corpo)[0]
        dove = INDIRIZZO.search(corpo)
        righe = [ESTRATTO.search(INDIRIZZO.sub("]", riga)) for riga in corpo.splitlines()]
        fonti[int(numero)] = {
            "dove": (dove.group(1) or dove.group(2)).strip("<>") if dove else "",
            "estratti": [next(g for g in m.groups() if g) for m in righe if m],
            "cifre": cifre(INDIRIZZO.sub(" ", corpo)) | {
                IN_LETTERE[p] for p in re.findall(r"\w+", corpo.lower()) if p in IN_LETTERE}}
    return fonti


def frasi(testo: str):
    """(riga, frase, numeri delle fonti) per ogni rimando: la frase va dal punto, o dal rimando di prima, fin lì."""
    da = 0
    for g in re.finditer(rf"{RIMANDO.pattern}(?:\s*{RIMANDO.pattern})*", testo):
        frase = STACCO.split(testo[da:g.start()].rstrip(" .!?"))[-1]
        yield (testo.count("\n", 0, g.start()) + 1, re.sub(r"^\s*\d+[.)]\s", "", frase),
               [int(x) for x in re.findall(r"\d+", g.group())])
        da = g.end()


def ha(testo: str, estratto: str) -> bool:
    da = 0
    for pezzo in filter(None, map(piana, re.split(r"\[?(?:\.\.\.|…)\]?", estratto))):
        trovato = testo.find(pezzo, da)
        if trovato < 0:
            return False
        da = trovato + len(pezzo)
    return True


def controlla(rapporto: str, base: Path) -> tuple:
    """(righe da guardare, quante fonti)."""
    titoli = list(TITOLO_FONTI.finditer(rapporto))
    if not titoli:
        raise ValueError('nel rapporto manca l\'elenco sotto il titolo "Fonti"')
    testo, fonti = rapporto[:titoli[-1].start()], leggi_fonti(rapporto[titoli[-1].end():])
    if not fonti:
        raise ValueError('sotto il titolo "Fonti" manca un elenco numerato')
    righe, usate = [], set()
    for n, frase, numeri in frasi(testo):
        usate.update(numeri)
        assenti = [x for x in numeri if x not in fonti]
        righe += [f"riga {n} · CITA la fonte {x}, che nell'elenco non c'è" for x in assenti]
        if not assenti:
            fuori = sorted(cifre(frase) - set().union(*(fonti[x]["cifre"] for x in numeri)))
            mostra = [v for v in NUMERO.findall(GIORNO.sub("", frase)) if cifre(v) & set(fuori)]
            righe += [f"riga {n} · NUMERO che la fonte {', '.join(map(str, numeri))} non porta nell'elenco: {v}" for v in mostra]

    def prova(voce):
        try:
            return apri(voce["dove"], base) if voce["dove"] else None
        except NonAperta as e:
            return e
    with ThreadPoolExecutor(8) as squadra:
        aperte = dict(zip(fonti, squadra.map(prova, fonti.values())))
    for x, voce in sorted(fonti.items()):
        if x not in usate:
            righe.append(f"fonte {x} · CITA: nel testo non compare mai")
        buoni = [e for e in voce["estratti"] if len(re.findall(r"\w+", e)) >= 3]
        if not voce["dove"] or not buoni:
            righe.append(f"fonte {x} · INCOMPLETA: manca {'un estratto di almeno tre parole' if voce['dove'] else 'l’indirizzo'}")
        if isinstance(aperte[x], NonAperta):
            righe.append(f"fonte {x} · NON APERTA: {aperte[x]} · {voce['dove']}")
        elif aperte[x] is not None:
            righe += [f"fonte {x} · ESTRATTO che nella fonte non c'è: {e}" for e in buoni if not ha(aperte[x], e)]
    return righe, len(fonti)


def main(argv: list) -> int:
    if len(argv) != 1 or argv[0] in ("-h", "--help"):
        print(__doc__, file=sys.stderr)
        return 2
    file = Path(argv[0]).expanduser()
    try:
        righe, quante = controlla(file.read_text(encoding="utf-8-sig"), file.resolve().parent)
    except (OSError, ValueError) as e:
        print(f"FONTI: {e}.", file=sys.stderr)
        return 2
    print("\n".join(righe + [f"FONTI: {quante} riaperte, da guardare {len(righe)}." if righe else
                             f"FONTI: {quante} riaperte, estratti e numeri tornano."]))
    return int(bool(righe))


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
