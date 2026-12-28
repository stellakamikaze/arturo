#!/usr/bin/env python3
"""I conti di un progetto: budget, spese, entrate e i documenti che le provano.

  conti.py controlla [CARTELLA] [--rendiconto]   che cosa non torna, e a che punto sono i soldi
  conti.py documenti CARTELLA                    una riga per ogni fattura elettronica, pronta per spese.csv
  conti.py foglio FILE.xlsx [NOME DEL FOGLIO]    un foglio di Excel come testo, coi valori calcolati

La cartella ha spese.csv e, se servono, budget.csv, entrate.csv e documenti/ (o fatture/). La forma è in tabelle.md. Le fatture elettroniche si
leggono anche firmate (.xml, .xml.p7m). Di un PDF si cerca solo se il totale c'è scritto, e serve pdftotext.

Da correggere:
- CONTO           imponibile più IVA non fa il totale, o il Totale del budget non è la somma delle voci
- DIVERSO         la fattura elettronica dice un altro totale o un altro numero
- DOPPIA          lo stesso numero dello stesso fornitore, due volte
- VOCE            una spesa su una voce che nel budget non c'è
- NON REGISTRATO  un documento della cartella che nessuna riga nomina
- MANCA           una casella che serve, o un file nominato che non c'è. Un importo che manca non diventa uno zero: il quadro lo dice
- NON CAPISCO     un importo o una data scritti in un altro modo
Con --rendiconto ogni spesa vuole il documento, la data del pagamento e la sua prova.

GUARDA è una riga da leggere e poi decidere: una spesa senza documento, forse contata due volte, scaduta, con un'IVA insolita, una
voce oltre il previsto. Un pagamento con una data futura resta da pagare. Esce 0 se non c'è niente da correggere, 1 se c'è, 2 per un errore d'uso. Non scrive e non manda niente. Se una
spesa sia ammessa, o deducibile, qui non si sa. Solo libreria standard. Banco: tests/test_kit.py, KT31.
"""
from __future__ import annotations

import base64
import csv
import io
import re
import shutil
import subprocess
import sys
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

SPESE = ("Data", "Fornitore", "Che cosa", "Voce", "Tipo", "Numero", "Imponibile", "IVA", "Totale", "Trattenute", "Scadenza",
         "Pagato il", "Pagato", "File", "Prova")
SERVONO = {"spese": ("Data", "Fornitore", "Voce", "Imponibile", "IVA", "Totale"), "entrate": ("Data", "Da", "Imponibile", "IVA", "Totale")}
IMPORTO = re.compile(r"-?(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d+)?")
ALIQUOTE = (0, 4, 5, 10, 22)
SOCIETA = {"srl", "srls", "spa", "sas", "snc", "scarl", "soc", "coop", "societa", "cooperativa", "ditta", "studio", "di", "e", "the"}
FIRMATO = bytes.fromhex("06092a864886f70d010702")  # il codice che apre una busta PKCS7 con firma
CENTESIMO = Decimal("0.01")


class Uso(Exception):
    pass


# --- importi, date, nomi ---

def importo(casella: str) -> Decimal:
    nudo = re.sub(r"€|\beuro?\b|\s", "", casella, flags=re.I).replace("−", "-")
    if not IMPORTO.fullmatch(nudo):
        raise ValueError(f'non capisco l\'importo "{casella}": si scrive 1.850,00')
    return Decimal(nudo.replace(".", "").replace(",", "."))


def italiano(n: Decimal) -> str:
    return f"{n:,.2f}".translate(str.maketrans(",.", ".,"))


def giorno(casella: str) -> date:
    m = re.fullmatch(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})", casella)
    a = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", casella)
    try:
        return date(*map(int, m.group(3, 2, 1) if m else a.groups()))
    except (AttributeError, ValueError):
        raise ValueError(f'non capisco la data "{casella}": si scrive 15/01/2027') from None


def piana(testo: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", testo.lower()) if not unicodedata.combining(c))


def stesso_nome(a: str, b: str) -> bool:
    """ROSSI S.R.L. è Rossi srl, e Mario Rossi è Rossi Mario."""
    a, b = (set(re.findall(r"\w+", piana(x).replace(".", ""))) - SOCIETA for x in (a, b))
    return bool(a and b) and (a <= b or b <= a)


def di_totale(testo: str) -> bool:
    """Totale, Totali, Subtotale festa. Non Total Service, che è un fornitore."""
    return bool(re.match(r"(sub)?total[ei]\b", piana(testo)))


def numero(n: str) -> str:
    """FT 0012/2027 e ft12-2027 sono lo stesso numero."""
    return "/".join(p.lstrip("0") or "0" for p in re.findall(r"[a-z]+|\d+", piana(n)))


# --- i documenti ---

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
    da, fine, _ = elemento(d, i)
    if not d[i] & 0x20:
        return d[da:fine]
    pezzi = []
    while da < fine:
        pezzi.append(ottetti(d, da))
        da = elemento(d, da)[2]
    return b"".join(pezzi)


def senza_firma(d: bytes) -> bytes:
    """Il documento dentro un .p7m, anche in base64. b"" se non si apre."""
    try:
        if d[:1] != b"\x30":
            d = base64.b64decode(re.sub(rb"-----[^-\n]+-----|\s", b"", d), validate=True)
        i = elemento(d, 0)[0]
        if d[i:i + len(FIRMATO)] != FIRMATO:
            return b""
        i = elemento(d, elemento(d, i + len(FIRMATO))[0])[0]
        for _ in range(2):  # versione, algoritmi
            i = elemento(d, i)[2]
        da = elemento(d, elemento(d, i)[0])[2]
        return ottetti(d, elemento(d, da)[0])
    except (IndexError, ValueError, RecursionError):
        return b""


def fatture(f: Path) -> list:
    """Le fatture dentro un file elettronico, con le colonne di spese.csv. [] se non è una fattura elettronica."""
    dati, nome = f.read_bytes(), f.name.lower()
    while nome.endswith(".p7m"):
        dati, nome = senza_firma(dati), nome[:-4]
    if not nome.endswith(".xml") or b"<!DOCTYPE" in dati or b"<!ENTITY" in dati:  # una fattura non ne ha: un file così non si apre
        return []
    try:
        radice = ET.fromstring(dati)
    except (ET.ParseError, ValueError, LookupError):
        return []
    for e in radice.iter():
        e.tag = e.tag.rpartition("}")[2] if isinstance(e.tag, str) else ""
    if radice.tag != "FatturaElettronica":
        return []

    def parte(chi):
        a = radice.find(f".//{chi}/DatiAnagrafici/Anagrafica")
        return "" if a is None else a.findtext("Denominazione") or f"{a.findtext('Nome', '')} {a.findtext('Cognome', '')}".strip()

    def somma(corpo, dove):
        return sum((Decimal(e.text.strip()) for e in corpo.iterfind(dove)), Decimal(0))
    trovate = []
    for corpo in radice.iterfind("FatturaElettronicaBody"):
        testa = corpo.find("DatiGenerali/DatiGeneraliDocumento")
        try:
            netto, iva = somma(corpo, "DatiBeniServizi/DatiRiepilogo/ImponibileImporto"), somma(corpo, "DatiBeniServizi/DatiRiepilogo/Imposta")
            tenute = somma(testa, "DatiRitenuta/ImportoRitenuta")
            if any(e.text == "S" for e in corpo.iterfind("DatiBeniServizi/DatiRiepilogo/EsigibilitaIVA")):
                tenute += iva  # scissione dei pagamenti: l'IVA la versa chi riceve la fattura
            totale = somma(testa, "ImportoTotaleDocumento") or netto + iva
            giorni = [date.fromisoformat(e.text.strip()[:10]) for e in corpo.iterfind("DatiPagamento/DettaglioPagamento/DataScadenzaPagamento")]
            del_ = date.fromisoformat(testa.findtext("Data", "").strip()[:10])
        except (ArithmeticError, ValueError, TypeError, AttributeError):
            continue
        credito = testa.findtext("TipoDocumento", "").strip() == "TD04"
        segno = -1 if credito and totale > 0 else 1
        trovate.append({"Data": f"{del_:%d/%m/%Y}", "Fornitore": parte("CedentePrestatore"), "Cliente": parte("CessionarioCommittente"),
                        "Che cosa": " ".join((corpo.findtext("DatiBeniServizi/DettaglioLinee/Descrizione") or "").split())[:80],
                        "Tipo": "nota di credito" if credito else "fattura", "Numero": testa.findtext("Numero", "").strip(),
                        "Imponibile": italiano(segno * netto), "IVA": italiano(segno * iva), "Totale": italiano(segno * totale),
                        "Trattenute": italiano(segno * tenute) if tenute else "", "Scadenza": f"{max(giorni):%d/%m/%Y}" if giorni else ""})
    return trovate


def programma(nome: str) -> str:
    return shutil.which(nome) or shutil.which(nome, path="/opt/homebrew/bin:/usr/local/bin") or ""


def testo_pdf(f: Path):
    """Il testo del PDF; None se qui non si può leggere."""
    if not programma("pdftotext"):
        return None
    r = subprocess.run([programma("pdftotext"), "-layout", str(f), "-"], capture_output=True, stdin=subprocess.DEVNULL)
    return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else ""


def nella_cartella(d: Path) -> list:
    return sorted(f for f in d.rglob("*") if f.is_file() and not any(p.startswith((".", "~$")) for p in f.relative_to(d).parts))


# --- le tabelle ---

def tabella(f: Path) -> tuple:
    """(i nomi delle colonne, le righe). Il separatore può essere ; o , o una tabulazione."""
    dati = f.read_bytes()
    try:
        testo = dati.decode("utf-8-sig")
    except UnicodeDecodeError:  # Excel su Windows
        testo = dati.decode("cp1252", "replace")
    prima = testo.lstrip().splitlines()[0] if testo.strip() else ""
    segno = max(";\t,", key=prima.count)
    righe = [[c.strip() for c in r] for r in csv.reader(io.StringIO(testo.lstrip()), delimiter=segno)]
    if not righe:
        raise Uso(f"{f.name} è vuoto")
    lunghe = [i for i, r in enumerate(righe, 1) if len(r) > len(righe[0]) and any(r[len(righe[0]):])]
    if lunghe:
        raise Uso(f"{f.name}, riga {lunghe[0]}: ha più caselle della prima riga. Un testo che contiene {segno!r} va fra virgolette")
    return righe[0], [{**dict.fromkeys(SPESE, ""), **dict(zip(righe[0], r)), "riga": n} for n, r in enumerate(righe[1:], 2) if any(r)]


def movimenti(f: Path, tipo: str, male: list, base: str) -> list:
    """Le righe di spese.csv o entrate.csv con importi e date già letti. Una casella che non si capisce va in `male`."""
    testa, righe = tabella(f)
    mancano = [c for c in SERVONO[tipo] if c not in testa]
    if mancano:
        raise Uso(f"in {f.name} manca la colonna {', '.join(mancano)}")
    buone = []
    for r in righe:
        r["chi"] = r["Fornitore"] if tipo == "spese" else r["Da"]
        r["qui"] = f"{f.name} riga {r['riga']} ({r['chi'] or 'senza nome'}) · "
        r["fatto il"], r["fatto"] = (r["Pagato il"], r["Pagato"]) if tipo == "spese" else (r.get("Incassato il", ""), r.get("Incassato", ""))
        r["impegno"] = piana(r["Tipo"]).startswith(("impegno", "previst", "preventivo"))
        if not (r["Numero"] or r["File"]) and any(di_totale(r[c]) for c in ("chi", "Voce", "Che cosa", "Data")):
            male.append(r["qui"] + "TOTALE: una riga di totale dentro le voci si conterebbe due volte: toglila")
            continue
        # Di un accordo a voce si sa solo il totale: basta, se i conti si fanno con l'IVA.
        inutili = (("Data",) + (("Imponibile", "IVA") if base == "totale" else ())) if r["impegno"] else ()
        vuote = [c for c in SERVONO[tipo] if not r[c] and c not in inutili]
        if vuote:
            male.append(r["qui"] + f"MANCA: {', '.join(vuote)}")
        try:
            r["netto"], r["iva"], r["totale"], r["tenute"] = (importo(r[c] or "0") for c in ("Imponibile", "IVA", "Totale", "Trattenute"))
            r["senza giorno"] = piana(r["fatto il"]) in ("si", "x", "pagato", "pagata", "incassato", "incassata")
            r["del"], r["entro"], r["quando"] = (giorno(r[c]) if r[c] and not (c == "fatto il" and r["senza giorno"]) else None
                                                 for c in ("Data", "Scadenza", "fatto il"))
            r["dovuto"] = r["totale"] - r["tenute"]
            r["mosso"] = importo(r["fatto"]) if r["fatto"] else r["dovuto"] if r["quando"] or r["senza giorno"] else Decimal(0)
        except ValueError as e:
            male.append(r["qui"] + f"NON CAPISCO: {e}")
            continue
        buone.append(r)
    return buone


# --- il controllo ---

def controlla_riga(r: dict, male: list, guarda: list, oggi: date) -> None:
    resto = r["totale"] - r["netto"] - r["iva"]
    if not (r["Imponibile"] and r["IVA"] and r["Totale"]):
        pass  # manca una cifra: non c'è una somma da controllare
    elif resto == 2 and not r["iva"]:
        guarda.append(r["qui"] + "CONTO: il totale ha 2,00 in più: va bene se è la marca da bollo")
    elif resto:
        male.append(r["qui"] + f"CONTO: {italiano(r['netto'])} + {italiano(r['iva'])} fa {italiano(r['netto'] + r['iva'])}, non {italiano(r['totale'])}")
    elif r["netto"] and not any(abs(r["netto"] * a / 100 - r["iva"]) <= 2 * CENTESIMO for a in ALIQUOTE):
        guarda.append(r["qui"] + f"IVA: {italiano(r['iva'])} su {italiano(r['netto'])} non è il 4, 5, 10 o 22 per cento: ci sono più aliquote?")
    if abs(r["mosso"]) > abs(r["dovuto"]):
        male.append(r["qui"] + f"CONTO: risultano mossi {italiano(r['mosso'])}, il dovuto è {italiano(r['dovuto'])}")
    if r["senza giorno"]:
        guarda.append(r["qui"] + "DATA: risulta saldata, ma non si sa quando")
    if r["quando"] and r["quando"] > oggi:
        guarda.append(r["qui"] + f"DATA: il pagamento del {r['quando']:%d/%m/%Y} è nel futuro: fino ad allora è da pagare")
        r["mosso"] = Decimal(0)
    if r["entro"] and r["entro"] < oggi and r["mosso"] != r["dovuto"] and not r["impegno"]:
        guarda.append(r["qui"] + f"SCADUTA: il {r['entro']:%d/%m/%Y}, restano {italiano(r['dovuto'] - r['mosso'])}")


def controlla_documento(r: dict, base: Path, tipo: str, male: list, guarda: list, a_mano: list) -> set:
    """Confronta la riga col suo file. Restituisce i documenti che la riga copre."""
    if not r["File"]:
        if not r["impegno"]:
            guarda.append(r["qui"] + "SENZA DOCUMENTO: di questa riga non c'è il file")
        elif r["mosso"]:
            guarda.append(r["qui"] + "SENZA DOCUMENTO: è un impegno già pagato, serve la fattura o la ricevuta")
        return set()
    f = base / r["File"]
    if not f.is_file():
        male.append(r["qui"] + f"MANCA: il file {r['File']} non c'è")
        return set()
    lette = fatture(f)
    if lette:
        scelta = next((x for x in lette if numero(x["Numero"]) == numero(r["Numero"])), lette[0])
        if r["Numero"] and numero(scelta["Numero"]) != numero(r["Numero"]):
            male.append(r["qui"] + f"DIVERSO: il documento ha il numero {scelta['Numero']}, qui c'è {r['Numero']}")
        if importo(scelta["Totale"]) != r["totale"]:
            male.append(r["qui"] + f"DIVERSO: il documento dice {scelta['Totale']}, qui c'è {italiano(r['totale'])}")
        chi = scelta["Fornitore" if tipo == "spese" else "Cliente"]
        if not stesso_nome(chi, r["chi"]):
            guarda.append(r["qui"] + f"NOME: nel documento c'è {chi}")
        if r["del"] and giorno(scelta["Data"]) != r["del"]:
            guarda.append(r["qui"] + f"DATA: il documento è del {scelta['Data']}")
        if importo(scelta["Trattenute"] or "0") != r["tenute"]:
            guarda.append(r["qui"] + f"TRATTENUTE: nel documento sono {scelta['Trattenute'] or '0,00'}, qui {italiano(r['tenute'])}")
    elif f.suffix.lower() == ".pdf":
        testo = testo_pdf(f)
        if testo is None:
            a_mano.append(r["File"])
        elif len(testo.strip()) < 30:
            guarda.append(r["qui"] + f"DA LEGGERE: {r['File']} non ha testo, guardalo come immagine")
        else:
            scritto, t = re.sub(r"\s", "", testo), italiano(abs(r["totale"]))
            if not any(re.search(rf"(?<![\d.,]){re.escape(x)}(?!\d)", scritto) for x in (t, t.replace(".", ""), t.translate(str.maketrans(",.", ".,")))):
                guarda.append(r["qui"] + f"DA LEGGERE: in {r['File']} non trovo {t}")
    else:
        a_mano.append(r["File"])
    return {f.resolve()}


def doppie(righe: list, male: list, guarda: list) -> None:
    for i, r in enumerate(righe):
        for p in righe[:i]:
            girate = sorted(str(r["totale"])) == sorted(str(p["totale"])) and not (r["File"] and p["File"])
            uguali = r["totale"] == p["totale"] or girate or r["Numero"] and numero(r["Numero"]) == numero(p["Numero"])
            if not uguali or r["impegno"] or p["impegno"] or not stesso_nome(r["chi"], p["chi"]):
                continue
            if r["Numero"] and numero(r["Numero"]) == numero(p["Numero"]) and (r["del"] and p["del"] and r["del"].year == p["del"].year):
                male.append(r["qui"] + f"DOPPIA: il numero {r['Numero']} è già alla riga {p['riga']}")
            elif r["totale"] == p["totale"] and r["totale"] and (not r["Numero"] or not p["Numero"] or r["del"] == p["del"]):
                guarda.append(r["qui"] + f"FORSE DOPPIA: stesso nome e stesso totale della riga {p['riga']}")
            elif r["totale"] != p["totale"]:
                guarda.append(r["qui"] + f"FORSE DOPPIA: stesso nome della riga {p['riga']}, e le stesse cifre in un altro ordine")


def leggi_budget(f: Path, male: list) -> tuple:
    """({voce: previsto}, "netto" o "totale"): la base la dice il nome della colonna."""
    testa, righe = tabella(f)
    basi = [(c, b) for c, b in (("Previsto senza IVA", "netto"), ("Previsto con IVA", "totale")) if c in testa]
    if len(basi) != 1 or "Voce" not in testa:
        raise Uso('budget.csv vuole due colonne: "Voce", e "Previsto senza IVA" oppure "Previsto con IVA"')
    (colonna, base), voci = basi[0], {}
    for r in righe:
        try:
            quanto = importo(r[colonna])
        except ValueError as e:
            male.append(f"budget.csv riga {r['riga']} · NON CAPISCO: {e}")
            continue
        if di_totale(r["Voce"]):
            if quanto != sum(voci.values()):
                male.append(f"budget.csv riga {r['riga']} · CONTO: le voci fanno {italiano(sum(voci.values()))}, il totale dice {italiano(quanto)}")
        elif r["Voce"] in voci:
            male.append(f"budget.csv riga {r['riga']} · DOPPIA: la voce {r['Voce']} c'è già")
        else:
            voci[r["Voce"]] = quanto
    return voci, base


def controlla(d: Path, oggi: date, rendiconto: bool = False) -> tuple:
    """(da correggere, da guardare, il quadro)."""
    if not (d / "spese.csv").is_file():
        raise Uso(f"in {d} non c'è spese.csv: la forma è in tabelle.md")
    male, guarda, a_mano, quadro, coperti = [], [], [], [], set()
    voci, base = leggi_budget(d / "budget.csv", male) if (d / "budget.csv").is_file() else ({}, "netto")
    spese = movimenti(d / "spese.csv", "spese", male, base)
    entrate = movimenti(d / "entrate.csv", "entrate", male, base) if (d / "entrate.csv").is_file() else []
    for tipo, righe in (("spese", spese), ("entrate", entrate)):
        for r in righe:
            controlla_riga(r, male, guarda, oggi)
            coperti |= controlla_documento(r, d, tipo, male, guarda, a_mano)
            if tipo == "spese" and voci and r["Voce"] and r["Voce"] not in voci:
                male.append(r["qui"] + f"VOCE: {r['Voce']} non è nel budget")
            if tipo == "spese" and rendiconto and not r["impegno"]:
                male += [r["qui"] + f"RENDICONTO: manca {che}" for c, che in (
                    ("File", "il documento"), ("Pagato il", "la data del pagamento"), ("Prova", "la prova del pagamento")) if not r[c] or c == "Pagato il" and not r["quando"]]
                if r["quando"] and r["mosso"] != r["dovuto"]:
                    male.append(r["qui"] + f"RENDICONTO: pagati {italiano(r['mosso'])} su {italiano(r['dovuto'])}")
            if r["Prova"]:
                if (d / r["Prova"]).is_file():
                    coperti.add((d / r["Prova"]).resolve())
                else:
                    male.append(r["qui"] + f"MANCA: la prova {r['Prova']} non c'è")
        doppie(righe, male, guarda)

    def registrata(x):
        """La riga di questa fattura: stesso numero, totale e anno, e lo stesso nome. Se il nome è un altro e la riga non ha un file, si guarda."""
        simili = [(r, stesso_nome(x[chi], r["chi"])) for chi, righe in (("Fornitore", spese), ("Cliente", entrate)) for r in righe
                  if r["Numero"] and numero(r["Numero"]) == numero(x["Numero"]) and r["totale"] == importo(x["Totale"])
                  and (not r["del"] or r["del"].year == giorno(x["Data"]).year)]
        dubbia = next((r for r, stesso in simili if not stesso and not r["File"]), None)
        if dubbia and not any(stesso for _, stesso in simili):
            guarda.append(dubbia["qui"] + f"NOME: è la fattura di {x['Fornitore']}, n. {x['Numero']}? Numero e totale sono uguali, il nome no")
        return any(stesso for _, stesso in simili) or dubbia is not None
    radici = {re.sub(r"(\.\w{3,4})+$", "", str(f)).lower() for f in coperti}
    for f in (f for nome in ("documenti", "fatture") if (d / nome).is_dir() for f in nella_cartella(d / nome)):
        if f.resolve() in coperti or re.sub(r"(\.\w{3,4})+$", "", str(f.resolve())).lower() in radici:
            lette = fatture(f)
            if len(lette) < 2:
                continue  # già vista; il PDF di una fattura elettronica già registrata ha lo stesso nome
        else:
            lette = fatture(f)
        if not lette and re.search(r"\.xml(\.p7m)?$", f.name.lower()):
            if re.search(r"_(mt|ns|rc|mc|ne|dt|at|se|ec)_\w+\.xml", f.name.lower()):
                continue  # una ricevuta del sistema che consegna le fatture
            guarda.append(f"DA LEGGERE: {f.relative_to(d).as_posix()} non si apre come fattura elettronica")
        fuori = [x for x in lette if not registrata(x)]
        if fuori or not lette and not f.name.lower().endswith((".xml", ".xml.p7m")):
            detto = "".join(f": {x['Fornitore']}, n. {x['Numero']}, {x['Totale']}" for x in fuori[:1])
            male.append(f"NON REGISTRATO: {f.relative_to(d).as_posix()}{detto}")
    if a_mano:
        guarda.append(f"DA LEGGERE: {', '.join(a_mano[:8])}{' e altri' if len(a_mano) > 8 else ''}: da qui non si leggono, confronta tu il totale")

    # Il quadro: per ogni voce previsto, impegnato, registrato, pagato e ciò che resta.
    nomi = [*voci, *dict.fromkeys(r["Voce"] for r in spese if r["Voce"] not in voci)]
    quadro += [f"Importi {'senza IVA' if base == 'netto' else 'con IVA'}, al {oggi:%d/%m/%Y}", "",
               "| Voce | Previsto | Impegnato | Registrato | Resta |", "|---|---:|---:|---:|---:|"]
    somme = [Decimal(0)] * 4
    for v in nomi:
        mie = [r for r in spese if r["Voce"] == v]
        previsto = voci.get(v, Decimal(0))
        impegnato, registrato = (sum((r[base] for r in mie if r["impegno"] == q), Decimal(0)) for q in (True, False))
        resta = previsto - impegnato - registrato
        somme = [a + b for a, b in zip(somme, (previsto, impegnato, registrato, resta))]
        quadro.append(f"| {v or '(senza voce)'} | " + " | ".join(map(italiano, (previsto, impegnato, registrato, resta))) + " |")
        if v in voci and resta < 0:
            guarda.append(f"SFORATA: {v} supera il previsto di {italiano(-resta)}")
    quadro += ["| **Totale** | " + " | ".join(map(italiano, somme)) + " |", ""]
    colonna = "Imponibile" if base == "netto" else "Totale"
    if ignoti := [r["riga"] for r in spese if not r[colonna]]:
        quadro += [f"QUADRO INCOMPLETO: a {len(ignoti)} righe di spese.csv manca {colonna} (riga {', '.join(map(str, ignoti))}). Resta meno di così.", ""]

    def aperto(righe, scaduto=False):
        return sum((r["dovuto"] - r["mosso"] for r in righe if not r["impegno"] and (not scaduto or r["entro"] and r["entro"] < oggi)), Decimal(0))
    quadro.append(f"Da pagare {italiano(aperto(spese))}, di cui scaduti {italiano(aperto(spese, True))}. Sono i soldi veri, IVA compresa.")
    tenute = sum((r["tenute"] for r in spese if not r["impegno"]), Decimal(0))
    if tenute:
        quadro.append(f"Trattenute ai fornitori {italiano(tenute)}: non vanno a loro, si versano a parte. Guarda se è stato fatto.")
    if entrate:
        dentro, attese = (sum((r[base] for r in entrate if r["impegno"] == q), Decimal(0)) for q in (False, True))
        quadro += [f"Da incassare {italiano(aperto(entrate))}, di cui scaduti {italiano(aperto(entrate, True))}. Entrate non ancora fatturate {italiano(attese)}.",
                   f"Entrate meno spese: a oggi {italiano(dentro - somme[2])}; con gli impegni e le entrate attese {italiano(dentro + attese - somme[1] - somme[2])}."]
    quadro.append(f"CONTI: spese {len(spese)}, entrate {len(entrate)}. Da correggere {len(male)}, da guardare {len(guarda)}.")
    return male, guarda, quadro


# --- Excel ---

def foglio(f: Path, nome: str) -> list:
    """Le righe di un foglio di Excel. Un numero esce all'italiana, una data come 15/01/2027."""
    with zipfile.ZipFile(f) as z:
        def apri(n):
            dati = z.read(n)
            if b"<!DOCTYPE" in dati or b"<!ENTITY" in dati:
                raise Uso(f"{f.name} contiene istruzioni che un foglio normale non ha: non lo apro")
            r = ET.fromstring(dati)
            for e in r.iter():
                e.tag = e.tag.rpartition("}")[2]
            return r
        libro, c_e = apri("xl/workbook.xml"), set(z.namelist())
        legami = {r.get("Id"): r.get("Target") for r in apri("xl/_rels/workbook.xml.rels")}
        fogli = {s.get("name"): next(v for k, v in s.attrib.items() if k.endswith("}id")) for s in libro.iter("sheet")}
        if not nome and len(fogli) > 1:
            raise Uso(f"{f.name} ha più fogli, scrivi quale: {', '.join(fogli)}")
        nome = nome or next(iter(fogli))
        if nome not in fogli:
            raise Uso(f'in {f.name} non c\'è il foglio "{nome}". Ci sono: {", ".join(fogli)}')
        testi = ["".join(t.text or "" for t in s.iter("t")) for s in apri("xl/sharedStrings.xml").iter("si")] if "xl/sharedStrings.xml" in c_e else []
        date_ = set()
        if "xl/styles.xml" in c_e:
            stili = apri("xl/styles.xml")
            nostri = {n.get("numFmtId") for n in stili.iter("numFmt") if re.search(r"[dy]", re.sub(r'"[^"]*"|\[[^\]]*\]|\\.', "", n.get("formatCode", "")).lower())}
            fissi = {str(n) for n in (*range(14, 18), 22)}
            date_ = {str(i) for i, x in enumerate(stili.find("cellXfs")) if x.get("numFmtId") in nostri | fissi}
        inizio = date(1904, 1, 1) if any(p.get("date1904") in ("1", "true") for p in libro.iter("workbookPr")) else date(1899, 12, 30)
        righe, dove = [], legami[fogli[nome]].lstrip("/")
        for riga in apri(dove if dove.startswith("xl/") else f"xl/{dove}").iter("row"):
            caselle = []
            for c in riga.iter("c"):
                colonna = 0
                for lettera in re.match(r"[A-Z]*", c.get("r", "")).group():
                    colonna = colonna * 26 + ord(lettera) - 64
                caselle += [""] * (colonna - 1 - len(caselle))
                v, tipo = c.findtext("v") or "", c.get("t")
                if tipo == "s":
                    v = testi[int(v)] if v else ""
                elif tipo == "inlineStr":
                    v = "".join(t.text or "" for t in c.iter("t"))
                elif not v and c.find("f") is not None:
                    v = "[formula senza valore]"
                elif v and tipo in (None, "n"):
                    if c.get("s") in date_:
                        v = f"{inizio + timedelta(days=int(float(v))):%d/%m/%Y}"
                    else:
                        v = f"{round(Decimal(v), 6).normalize():f}".replace(".", ",")
                caselle.append(" ".join(v.split()))
            righe += [[]] * (int(riga.get("r", len(righe) + 1)) - 1 - len(righe)) + [caselle]
    return righe


def main(argv: list) -> int:
    opzioni, resto = [a for a in argv if a.startswith("-")], [a for a in argv if not a.startswith("-")]
    comando, *resto = resto or [""]
    giusto = {"controlla": len(resto) < 2, "documenti": len(resto) == 1, "foglio": 0 < len(resto) < 3}.get(comando)
    if not giusto or set(opzioni) - ({"--rendiconto"} if comando == "controlla" else set()):
        print(__doc__, file=sys.stderr)
        return 2
    dove = Path(resto[0] if resto else ".").expanduser()
    try:
        if comando == "controlla":
            male, guarda, quadro = controlla(dove, date.today(), bool(opzioni))
            print("\n".join([*male, *(f"GUARDA · {r}" for r in guarda), *([""] if male or guarda else []), *quadro]))
            return int(bool(male))
        scrivi = csv.writer(sys.stdout, delimiter=";", lineterminator="\n")
        if comando == "foglio":
            scrivi.writerows(foglio(dove, resto[1] if len(resto) > 1 else ""))
            return 0
        if not dove.is_dir():
            raise Uso(f"{dove} non è una cartella")
        scrivi.writerow(SPESE)
        altri = []
        for f in nella_cartella(dove):
            lette = fatture(f)
            for x in lette:
                scrivi.writerow([{**x, "File": f"{dove.name}/{f.relative_to(dove).as_posix()}"}.get(c, "") for c in SPESE])
            altri += [] if lette else [f.relative_to(dove).as_posix()]
        if altri:
            print(f"DA LEGGERE TU, non sono fatture elettroniche: {', '.join(altri)}", file=sys.stderr)
        return 0
    except (Uso, OSError, KeyError, StopIteration, ET.ParseError, zipfile.BadZipFile) as e:
        print(f"CONTI: non posso controllare: {e}.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
