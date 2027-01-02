#!/usr/bin/env python3
"""Controlla una consegna prima dell'invio: file, testi, conti e tempo che resta.

  consegna.py consegna.md

Legge "Scadenza: 15/01/2027 12:00" e le tabelle sotto i titoli File, Testi, Budget e Limiti, nella forma scritta in
flussi/consegnare.md. Una casella vuota vuol dire nessun limite. I file si cercano a partire dalla cartella di consegna.md.

Una riga per ogni cosa da guardare:
- SCADENZA   passata, assente, o senza l'ora: il giorno stesso, senza l'ora, non si sa
- MANCA      il file non c'è, o è vuoto
- FORMATO    l'estensione non è fra quelle ammesse, o il contenuto non è ciò che l'estensione dice
- PESO       oltre il massimo. Un MB vale un milione di byte: è la misura più stretta fra le due in uso
- FIRMA      chiesta, e nel file non c'è. Si cerca un firmatario nel .p7m, e il posto di una firma nel PDF: se è valida, di chi è, o
             se quel posto è ancora vuoto, qui non si sa
- PAGINE     oltre il massimo
- IN PIÙ     un file nella cartella consegna/ che la tabella non nomina
- LUNGO      un testo oltre i caratteri, o le parole se la casella dice "300 parole". Un a capo conta uno, quello in fondo al file no
- BUDGET     la somma delle voci non fa il Totale
- LIMITE     una quota oltre la percentuale, o oltre l'importo se Massimo è scritto senza %
- SEGNAPOSTO un [DA CHIEDERE rimasto in un file che si riesce a leggere
- TABELLA    una casella che non si capisce: quel controllo non è stato fatto
- A MANO     qui non si può controllare, e la riga dice perché

Esce 0 se è tutto a posto, 1 se c'è qualcosa da guardare, 2 per un errore d'uso. Non scrive e non manda niente. Solo libreria
standard; per i PDF servono pdfinfo e pdftotext, che arrivano insieme. Banco: tests/test_kit.py, KT27.
"""
from __future__ import annotations

import base64
import html
import io
import re
import shutil
import subprocess
import sys
import unicodedata
import zipfile
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

COLONNE = {"File": ("Che cosa", "File", "Formati", "Firma", "Peso massimo", "Pagine massime"),
           "Testi": ("Campo", "File", "Caratteri massimi", "Spazi"),
           "Budget": ("Voce", "Importo"),
           "Limiti": ("Che cosa", "Quanto", "Su quanto", "Massimo")}
SCADENZA = re.compile(r"(?mi)^[*\s]*scadenza[*\s]*:[*\s]*(\d{1,2})/(\d{1,2})/(\d{4})(?:\D{1,8}(\d{1,2})[:.](\d{2}))?")
SEGNAPOSTO = re.compile(r"\[\s*DA\s+CHIEDERE[^\]\n]{0,60}", re.I)
IMPORTO = re.compile(r"-?(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d+)?")
MISURE = {"kb": 10**3, "mb": 10**6, "gb": 10**9}
FIRMA_PDF = re.compile(rb"/ByteRange\s*\[\s*\d+\s+\d+\s+\d+\s+\d+")
FIRMATO = bytes.fromhex("06092a864886f70d010702")  # il codice che apre una busta PKCS7 con firma
OFFICE = ("docx", "xlsx", "pptx", "odt", "ods", "odp")
PIANI = ("txt", "md", "csv")


# --- Leggere consegna.md --------------------------------------------------------------------------------------

def tabella(testo: str, titolo: str) -> list:
    """Le righe della tabella sotto un titolo, come {colonna: casella}. Lista vuota se il titolo non c'è."""
    m = re.search(rf"(?mi)^#{{1,6}}[ \t]+{titolo}[ \t]*$", testo)
    if not m:
        return []
    corpo = re.split(r"(?m)^#{1,6}[ \t]", testo[m.end():])[0]
    righe = [[c.strip().strip("*`").strip() for c in re.split(r"(?<!\\)\|", re.sub(r"^\||\|$", "", r.strip()))]
             for r in corpo.splitlines() if r.strip().startswith("|")]
    if len(righe) < 2 or not all(re.fullmatch(r":?-+:?", c) for c in righe[1]):
        raise ValueError(f'sotto il titolo "{titolo}" manca una tabella')
    testa = [c.casefold() for c in righe[0]]
    for colonna in COLONNE[titolo]:
        if colonna.casefold() not in testa:
            raise ValueError(f'nella tabella {titolo} manca la colonna "{colonna}"')
    voci = []
    for r in filter(any, righe[2:]):
        if len(r) != len(testa):  # una casella in meno sposta le altre, e un limite sparisce senza dirlo
            raise ValueError(f'nella tabella {titolo} la riga "{r[0]}" ha {len(r)} caselle e non {len(testa)}: quelle vuote si scrivono')
        caselle = dict(zip(testa, r))
        voci.append({c: caselle[c.casefold()] for c in COLONNE[titolo]})
    return voci


def importo(casella: str) -> Decimal:
    nudo = re.sub(r"€|\beuro?\b|\s", "", casella, flags=re.I).replace("−", "-")
    if not IMPORTO.fullmatch(nudo):
        raise ValueError(f'non capisco l\'importo "{casella}": si scrive 12.000,00')
    return Decimal(nudo.replace(".", "").replace(",", "."))


def misura(casella: str, unita: str) -> tuple:
    """(numero, unità scritta) da "10 MB", "3.000", "300 parole"."""
    m = re.fullmatch(rf"({IMPORTO.pattern})\s*({unita})?", casella.strip(), re.I)
    if not m:
        raise ValueError(f'non capisco il limite "{casella}"')
    return importo(m.group(1)), (m.group(2) or "").lower()


def italiano(n: Decimal) -> str:
    return f"{n:,.2f}".translate(str.maketrans(",.", ".,"))


# --- Guardare dentro un file ----------------------------------------------------------------------------------

def programma(nome: str) -> str:
    return shutil.which(nome) or shutil.which(nome, path="/opt/homebrew/bin:/usr/local/bin") or ""


def elemento(d: bytes, i: int) -> tuple:
    """(dove comincia il contenuto, dove finisce, dove comincia l'elemento dopo) di un elemento ASN.1."""
    lungo, i = d[i + 1], i + 2
    if lungo == 0x80:  # lunghezza non detta: finisce con due zeri
        da = i
        while d[i:i + 2] != b"\0\0":
            i = elemento(d, i)[2]
        return da, i, i + 2
    if lungo & 0x80:
        n = lungo & 0x7f
        lungo, i = int.from_bytes(d[i:i + n], "big"), i + n
    if i + lungo > len(d):
        raise ValueError("tagliato")
    return i, i + lungo, i + lungo


def ottetti(d: bytes, i: int) -> bytes:
    """Il contenuto di una stringa di byte, anche spezzata in blocchi."""
    da, fine, _ = elemento(d, i)
    if not d[i] & 0x20:
        return d[da:fine]
    pezzi = []
    while da < fine:
        pezzi.append(ottetti(d, da))
        da = elemento(d, da)[2]
    return b"".join(pezzi)


def firmatari(d: bytes) -> bool:
    """Vero se in un .p7m che si apre c'è almeno un firmatario. Una busta coi soli certificati si apre lo stesso."""
    if d[:1] != b"\x30":
        d = base64.b64decode(re.sub(rb"-----[^-\n]+-----|\s", b"", d))
    i = elemento(d, elemento(d, 0)[0] + len(FIRMATO))[0]
    i, fine, _ = elemento(d, i)
    for _ in range(3):  # versione, algoritmi, contenuto
        i = elemento(d, i)[2]
    while i < fine:  # poi certificati e revoche, se ci sono, e in fondo i firmatari
        da, a, dopo = elemento(d, i)
        if d[i] == 0x31:
            return a > da
        i = dopo
    return False


def busta(d: bytes):
    """Il documento dentro un .p7m; b"" se c'è la firma senza documento, None se non è un file firmato."""
    if d[:1] != b"\x30":
        try:
            d = base64.b64decode(re.sub(rb"-----[^-\n]+-----|\s", b"", d), validate=True)
        except ValueError:
            return None
    try:
        i = elemento(d, 0)[0]
        if d[i:i + len(FIRMATO)] != FIRMATO:
            return None
        i = elemento(d, elemento(d, i + len(FIRMATO))[0])[0]  # la parte [0], e dentro i dati firmati
        for _ in range(2):  # versione, algoritmi
            i = elemento(d, i)[2]
        da, fine, _ = elemento(d, i)
        da = elemento(d, da)[2]  # il tipo del contenuto
        return ottetti(d, elemento(d, da)[0]) if da < fine else b""
    except (IndexError, ValueError, RecursionError):
        return None


def tipo(nome: str) -> str:
    return Path(nome).suffix.lower().lstrip(".")


def aperto(nome: str, dati: bytes) -> tuple:
    """(nome, contenuto) senza le firme intorno: relazione.pdf.p7m diventa relazione.pdf."""
    while tipo(nome) == "p7m":
        dati, nome = busta(dati) or b"", nome[:-4]
    return ("dentro.pdf" if dati[:5] == b"%PDF-" else nome), dati


def testo_di(nome: str, dati: bytes):
    """Il testo da cercare, o None se il file non si legge da qui."""
    if tipo(nome) in PIANI:
        return dati.decode("utf-8-sig", "replace")
    if tipo(nome) in OFFICE:
        try:
            with zipfile.ZipFile(io.BytesIO(dati)) as z:
                return "\n".join(html.unescape(re.sub(r"<[^>]+>", "", z.read(n).decode("utf-8", "replace")))
                                 for n in z.namelist() if n.endswith(".xml"))
        except (zipfile.BadZipFile, RuntimeError, NotImplementedError):
            return None
    if tipo(nome) == "pdf" and programma("pdftotext"):
        r = subprocess.run([programma("pdftotext"), "-enc", "UTF-8", "-", "-"], input=dati, capture_output=True, timeout=60)
        return None if r.returncode else r.stdout.decode("utf-8", "replace")
    return None


def pagine(dati: bytes) -> int:
    r = subprocess.run([programma("pdfinfo"), "-"], input=dati, capture_output=True, timeout=60)
    trovate = re.search(rb"(?m)^Pages:\s+(\d+)", r.stdout)
    return int(trovate.group(1)) if trovate else 0


# --- I controlli ----------------------------------------------------------------------------------------------

class Controllo:
    def __init__(self, base: Path):
        self.base, self.righe, self.visti, self.muti = base, [], set(), []

    def dice(self, chi: str, che: str, cosa: str):
        self.righe.append(f"{chi} · {che}: {cosa}")

    def prova(self, chi: str, controllo, *a):
        """Un controllo solo: se una casella non si capisce lo dice, e gli altri continuano."""
        try:
            controllo(chi, *a)
        except ValueError as e:
            self.dice(chi, "TABELLA", str(e))

    def prendi(self, chi: str, casella: str):
        """(nome, contenuto) del file di una riga, o None se non c'è niente da guardare."""
        legame = re.fullmatch(r"\[[^\]]*\]\(<?(.+?)>?\)", casella)
        nome = legame.group(1) if legame else casella
        if not nome:
            return self.dice(chi, "MANCA", "nella tabella non c'è il nome del file")
        file = self.base / Path(nome).expanduser()
        try:
            if not file.is_file():
                return self.dice(chi, "MANCA", f"{nome} è una cartella" if file.is_dir() else nome)
            nota, dati = file.stat(), file.read_bytes()
        except OSError as e:
            return self.dice(chi, "MANCA", f"{nome} non si legge ({type(e).__name__})")
        nuovo = (nota.st_dev, nota.st_ino) not in self.visti
        self.visti.add((nota.st_dev, nota.st_ino))
        if not dati.strip():
            return self.dice(chi, "MANCA", f"{nome} è vuoto")
        if nuovo:
            self.segnaposti(chi, *aperto(nome, dati))
        return nome, dati

    def segnaposti(self, chi: str, nome: str, dati: bytes):
        testo = testo_di(nome, dati)
        self.muti += [chi] if testo is None and dati and tipo(nome) == "pdf" else []
        for rimasto in dict.fromkeys(" ".join(s.split()) for s in SEGNAPOSTO.findall(testo or "")):
            self.dice(chi, "SEGNAPOSTO", rimasto)

    def file(self, voce: dict):
        chi, preso = voce["Che cosa"] or voce["File"], None
        preso = self.prendi(chi, voce["File"])
        if preso:
            for controllo, casella in ((self.formato, "Formati"), (self.peso, "Peso massimo"), (self.firma, "Firma"),
                                       (self.quante_pagine, "Pagine massime")):
                self.prova(chi, controllo, voce[casella], *preso)

    def formato(self, chi, casella, nome, dati):
        ammessi = [f.lower().lstrip(".") for f in re.findall(r"\.?\w+", casella) if f.lower() not in ("o", "e", "oppure")]
        if ammessi and tipo(nome) not in ammessi:
            self.dice(chi, "FORMATO", f"{nome} è .{tipo(nome)}, il bando vuole {', '.join(ammessi)}")
        vero = {"pdf": b"%PDF-" in dati[:1024], "p7m": tipo(nome) != "p7m" or busta(dati) is not None}
        vero.update(dict.fromkeys(OFFICE + ("zip",), dati[:2] == b"PK"))
        if not vero.get(tipo(nome), True):
            dentro = "una firma digitale" if tipo(nome) == "p7m" else f"un {tipo(nome)}"
            self.dice(chi, "FORMATO", f"{nome} finisce in .{tipo(nome)} ma dentro non c'è {dentro}")

    def peso(self, chi, casella, nome, dati):
        if casella:
            n, unita = misura(casella, "[kmg]b")
            if not unita:
                raise ValueError(f'nel peso "{casella}" manca l\'unità: MB o KB')
            if len(dati) > n * MISURE[unita]:
                self.dice(chi, "PESO", f"{nome} pesa {italiano(Decimal(len(dati)) / MISURE[unita])} {unita.upper()}, "
                                       f"il massimo è {casella}")

    def firma(self, chi, casella, nome, dati):
        detto = casella.casefold()
        if detto in ("", "no", "-"):
            return
        if not re.match(r"s[iì]\b|digitale\b", detto):
            return self.dice(chi, "A MANO", f'la firma "{casella}" si guarda aprendo {nome}')
        if tipo(nome) == "p7m":
            if busta(dati) == b"":
                self.dice(chi, "FIRMA", f"in {nome} c'è la firma ma non il documento: va firmato di nuovo, col documento dentro")
            elif busta(dati) and not firmatari(dati):
                self.dice(chi, "FIRMA", f"in {nome} c'è la busta ma nessuno l'ha firmata")
        elif tipo(nome) != "pdf" or not FIRMA_PDF.search(dati):
            self.dice(chi, "FIRMA", f"in {nome} non c'è una firma digitale")

    def quante_pagine(self, chi, casella, nome, dati):
        if not casella:
            return
        massimo, (dentro, dati) = misura(casella, "pagin[ae]|pag\\.?")[0], aperto(nome, dati)
        if tipo(dentro) != "pdf" or not programma("pdfinfo"):
            perche = "su questo computer manca pdfinfo" if tipo(dentro) == "pdf" else "non è un PDF"
            return self.dice(chi, "A MANO", f"le pagine di {nome} vanno contate, massimo {casella}: {perche}")
        quante = pagine(dati)
        if not quante:
            self.dice(chi, "A MANO", f"{nome} non si apre: guarda se è rovinato o chiede una password, e conta le pagine")
        elif quante > massimo:
            self.dice(chi, "PAGINE", f"{nome} ne ha {quante}, il massimo è {casella}")

    def testo(self, voce: dict):
        chi = voce["Campo"] or voce["File"]
        preso = self.prendi(chi, voce["File"])
        if preso and voce["Caratteri massimi"]:
            self.prova(chi, self.lungo, voce["Caratteri massimi"], voce["Spazi"], *preso)

    def lungo(self, chi, casella, spazi, nome, dati):
        massimo, unita = misura(casella, "caratteri|battute|parole")
        if tipo(nome) not in PIANI:
            return self.dice(chi, "A MANO", f"la lunghezza di {nome} si conta nel programma che lo apre, massimo {casella}")
        testo = unicodedata.normalize("NFC", dati.decode("utf-8-sig", "replace").replace("\r\n", "\n")).rstrip("\n")
        if spazi and not re.match(r"s[iì]\b|no\b|con\b|senza\b", spazi, re.I):
            raise ValueError(f'nella colonna Spazi va sì o no, non "{spazi}"')
        senza = bool(re.match("no|senza", spazi, re.I))
        quanti = len(testo.split()) if unita == "parole" else len(re.sub(r"\s", "", testo) if senza else testo)
        if quanti > massimo:
            come = "parole" if unita == "parole" else "caratteri senza spazi" if senza else "caratteri con gli spazi"
            self.dice(chi, "LUNGO", f"{nome} ha {quanti} {come}, il massimo è {casella}: ne avanzano {quanti - int(massimo)}")

    def budget(self, chi, voci: list):
        totali = [v for v in voci if re.match(r"(sub)?totale\b", v["Voce"], re.I)]
        if len(totali) != 1:
            raise ValueError(f"serve una riga Totale sola, senza subtotali: ne vedo {len(totali)}")
        somma = sum((importo(v["Importo"]) for v in voci if v is not totali[0]), Decimal(0))
        totale = importo(totali[0]["Importo"])
        if somma != totale:
            self.dice(chi, "BUDGET", f"le voci fanno {italiano(somma)}, il Totale dice {italiano(totale)}: "
                                     f"la differenza è {italiano(abs(somma - totale))}")

    def limite(self, chi, quanto, su, massimo):
        if not massimo:
            return
        n = importo(quanto)
        tetto = importo(massimo.replace("%", ""))
        if "%" in massimo:
            tetto = importo(su) * tetto / 100
        if n > tetto:
            quota = f" di {su}" if "%" in massimo else ""
            self.dice(chi, "LIMITE", f"{quanto} supera il massimo, {massimo}{quota}: si arriva a {italiano(tetto)}")

    def in_piu(self):
        cartella = self.base / "consegna"
        for f in sorted(cartella.rglob("*")) if cartella.is_dir() else ():
            if f.is_file() and not f.name.startswith(".") and f.name not in ("Thumbs.db", "desktop.ini"):
                nota = f.stat()
                if (nota.st_dev, nota.st_ino) not in self.visti:
                    self.righe.append(f"IN PIÙ: {f.relative_to(self.base).as_posix()} non è nella tabella")


def tempo(testo: str, adesso: datetime) -> tuple:
    """(riga da guardare o "", quanto resta detto a parole)."""
    m = SCADENZA.search(testo)
    if not m:
        return 'SCADENZA: manca la riga "Scadenza: giorno/mese/anno ora"', ""
    giorno, mese, anno, ora, minuto = (int(x or 0) for x in m.groups())
    try:
        if ora > 24 or minuto > 59 or ora == 24 and minuto:
            raise ValueError
        fine = datetime(anno, mese, giorno) + timedelta(hours=ora, minutes=minuto)  # le 24:00 sono la fine del giorno
    except ValueError:
        return f"SCADENZA: non capisco {m.group().split(':', 1)[1].strip()}", ""
    if m.group(4) is None and fine <= adesso < fine + timedelta(days=1):
        return "SCADENZA: è oggi e manca l'ora, cercala adesso nel bando", ""
    if fine <= adesso:
        return f"SCADENZA: passata, era il {fine:%d/%m/%Y alle %H:%M}", ""
    ore = int((fine - adesso).total_seconds() // 3600)
    resta = f"Restano {ore // 24} giorni." if ore >= 48 else (
        f"Restano {ore} ore: invia appena puoi, il tempo che avanza serve per gli imprevisti." if ore > 1 else
        "Resta meno di due ore: invia adesso.")
    return ("" if m.group(4) else "SCADENZA: manca l'ora, cercala nel bando"), resta


def controlla(testo: str, base: Path, adesso: datetime) -> tuple:
    """(righe da guardare, quanto resta e quali tabelle mancano)."""
    tabelle = {titolo: tabella(testo, titolo) for titolo in COLONNE}
    if not any(tabelle.values()):
        raise ValueError("mancano le tabelle File, Testi, Budget e Limiti: la forma è in flussi/consegnare.md")
    c = Controllo(base)
    riga, resta = tempo(testo, adesso)
    c.righe += [riga] if riga else []
    for voce in tabelle["File"]:
        c.file(voce)
    for voce in tabelle["Testi"]:
        c.testo(voce)
    c.in_piu()
    if tabelle["Budget"]:
        c.prova("Budget", c.budget, tabelle["Budget"])
    for voce in tabelle["Limiti"]:
        c.prova(voce["Che cosa"] or "Limiti", c.limite, voce["Quanto"], voce["Su quanto"], voce["Massimo"])
    c.segnaposti("consegna.md", "consegna.md", testo.encode("utf-8"))
    if c.muti:
        perche = "il PDF non si apre" if programma("pdftotext") else "su questo computer manca pdftotext"
        c.righe.append(f"A MANO: cerca [DA CHIEDERE in {', '.join(c.muti)}: {perche}")
    assenti = [titolo for titolo, voci in tabelle.items() if not voci]
    return c.righe, " ".join(filter(None, (resta, f"Tabelle che non ci sono: {', '.join(assenti)}." if assenti else "")))


def main(argv: list) -> int:
    if len(argv) != 1 or argv[0] in ("-h", "--help"):
        print(__doc__, file=sys.stderr)
        return 2
    file = Path(argv[0]).expanduser()
    try:
        righe, resta = controlla(file.read_text(encoding="utf-8-sig"), file.resolve().parent, datetime.now())
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        print(f"CONSEGNA: {e}.", file=sys.stderr)
        return 2
    esito = f"da guardare {len(righe)}." if righe else "file, testi e conti a posto."
    print("\n".join(righe + [f"CONSEGNA: {esito} {resta}".rstrip()]))
    return int(bool(righe))


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
