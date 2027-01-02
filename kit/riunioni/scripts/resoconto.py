#!/usr/bin/env python3
"""Controlla il resoconto di una riunione sulla trascrizione, o sugli appunti, da cui nasce.

  resoconto.py RESOCONTO.md

In testa al resoconto stanno le righe "Data: 14/01/2027", "Presenti: Marta Rossi, Luca" e "Da: trascrizione.vtt", col percorso
che parte dalla cartella del resoconto. Poi una tabella per titolo: Decisioni, Cose da fare, Punti aperti, Votazioni. La forma è
in flussi/dopo.md. Legge testo semplice, Markdown, sottotitoli (.vtt, .srt) e Word (.docx).

Da correggere:
- FRASE: ogni riga porta una frase detta, tre parole o più, uguale parola per parola. Non contano maiuscole, punteggiatura,
  accenti, esitazioni e un numero scritto in lettere; "[...]" segna un taglio. È di una persona sola.
- MINUTO: se c'è, la frase sta lì, con uno scarto di un minuto.
- CHI: un presente, un "Nome (assente)", "tutti" o "non detto".
- ENTRO: una data col suo giorno giusto, non prima della riunione, oppure "non detto".
- VOTI: favorevoli, contrari e astenuti fanno i votanti. Mezzo voto c'è solo dove si contano millesimi o quote.

GUARDA è una riga da leggere e poi decidere: una decisione detta con "forse", un impegno preso da un'altra persona, un giorno
diverso da quello della frase, un numero che non si trova, chi parla e non è fra i presenti, un pezzo lungo da cui non viene
niente, una tabella col titolo sbagliato o che manca. Il senso lo controlla chi legge. Esce 0 se non c'è niente da correggere, 1 se c'è, 2 per un errore d'uso.
Solo libreria standard. Banco: tests/test_kit.py, KT29.
"""
from __future__ import annotations

import html
import re
import sys
import unicodedata
import zipfile
from collections import Counter
from datetime import date
from decimal import Decimal
from pathlib import Path

COLONNE = {"Decisioni": ("Che cosa", "Frase", "Minuto"), "Cose da fare": ("Che cosa", "Chi", "Entro", "Frase", "Minuto"),
           "Punti aperti": ("Che cosa", "Frase", "Minuto"),
           "Votazioni": ("Che cosa", "Favorevoli", "Contrari", "Astenuti", "Votanti")}
VUOTO = 1500  # parole di fila, circa dieci minuti di parlato, da cui non viene nessuna riga
TEMPO = r"(?:\d{1,2}:)?\d{1,3}:\d{2}(?:[.,]\d{1,3})?"
BATTUTA = re.compile(rf"({TEMPO})\s+-->\s")
IN_TESTA = re.compile(rf"[\[(]?({TEMPO})[\])]?(?=\s|$)\s*(?:[-–]\s+)?")
IN_CODA = re.compile(rf"[\s,]*[\[(]?({TEMPO})[\])]?$")
VOCE = re.compile(rf"\**([^\W\d_][^:\n*]{{0,40}}?(?:[\[(]{TEMPO}[\])])?)\**:\**(?=\s|$)\s*")
SENZA_NOME = re.compile(r"(speaker|parlante|persona|interlocutore|interlocutrice|voce|sconosciut[oa]|unknown)[\s_]*\d*", re.I)
NUMERO = re.compile(r"(?<![\w.,/])\d+(?:[.,:]\d+)*(?![/\d])")
DATA = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
ESITAZIONI = {"ehm", "eh", "mh", "mmh", "uhm", "um", "uh"}
GIORNI = ("lunedi", "martedi", "mercoledi", "giovedi", "venerdi", "sabato", "domenica")
SCRITTI = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")
NON_NOMI = set("allora quindi dunque ok okay bene perfetto poi ecco insomma cioe pero domanda risposta nota esempio punto primo secondo "
               "terzo conclusione attenzione decisione decisioni".split())  # parole che a inizio riga portano i due punti
FORSE = re.compile(r" (forse|magari|vediamo|vedremo|potremmo|potrebbe|potrebbero|sarebbe|ci penso|ci pensiamo|da vedere) ")
IO = re.compile(r" (io|me ne occupo|mi occupo|ci penso|(?:te|ve|glie)?(?:lo|la|li|le|ne)? ?mando) ")
A_PESO = re.compile(r"millesim|quot[ae]|capitale|azioni|per cento|%", re.I)  # qui un voto può non essere intero
UNITA = {p: n for n, p in enumerate(
    "zero uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici diciassette "
    "diciotto diciannove".split())}
DECINE = {p: n * 10 for n, p in enumerate("venti trenta quaranta cinquanta sessanta settanta ottanta novanta".split(), 2)}


class Uso(Exception):
    pass


# --- parole e numeri ---

def piana(parola: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", parola.lower()) if not unicodedata.combining(c))


def sotto_mille(p: str):
    if not p:
        return 0
    if p in UNITA:
        return UNITA[p]
    for d, n in DECINE.items():
        for radice in (d, d[:-1]):  # ventidue, ventuno
            resto = UNITA.get(p[len(radice):], 0 if p == d else None) if p.startswith(radice) else None
            if resto is not None and resto < 10:
                return n + resto
    m = re.match(r"(due|tre|quattro|cinque|sei|sette|otto|nove)?cento?", p)
    for fine in ((m.end(), m.end() - 1) if m else ()):  # centodue, centotto
        resto = sotto_mille(p[fine:])
        if resto is not None and resto < 100:
            return UNITA.get(m.group(1), 1) * 100 + resto
    return None


def in_cifre(p: str):
    """milleottocentocinquanta -> 1850. None se non è un numero."""
    m = re.fullmatch(r"(?:(mille)|(.+?)mila)(.*)", p)
    if not m:
        return sotto_mille(p) if p else None
    migliaia, resto = 1 if m.group(1) else sotto_mille(m.group(2)), sotto_mille(m.group(3))
    return None if migliaia is None or resto is None else migliaia * 1000 + resto


def valore(numero: str) -> str:
    """1.850,00 -> 1850 · 2,50 -> 2.5 · 10:30 e 10.30 sono la stessa ora."""
    numero = numero.replace(":", ".")
    if numero.count(",") > 1:
        return numero
    intero, _, decimali = numero.partition(",")
    if not decimali and not re.fullmatch(r"\d{1,3}(\.\d{3})+", intero):
        return intero.rstrip("0").rstrip(".") if intero.count(".") == 1 else intero
    decimali = decimali.rstrip("0")
    return intero.replace(".", "") + (f".{decimali}" if decimali else "")


def mila(testo: str) -> str:
    return re.sub(r"\b(\d{1,3}) ?mila\b", r"\1.000", testo)


def parole(testo: str) -> list:
    """Le parole nella forma che si confronta: senza accenti, esitazioni e ripetizioni di seguito, coi numeri in cifre."""
    fila = []
    for p in re.findall(r"\w+", piana(NUMERO.sub(lambda n: valore(n.group()), mila(testo)))):
        n = None if p.isdigit() else in_cifre(p)
        p = p if n is None else str(n)
        if p not in ESITAZIONI and (not fila or fila[-1] != p):
            fila.append(p)
    return fila


def numeri(testo: str) -> set:
    in_lettere = (in_cifre(p) for p in re.findall(r"[a-z]+", piana(mila(testo))))
    return {valore(n) for n in NUMERO.findall(mila(testo))} | {str(n) for n in in_lettere if n is not None}


def stessa(a: str, b: str) -> bool:
    """Marta è Marta Rossi; Marta Rossi non è Marta Bianchi."""
    a, b = set(parole(a)), set(parole(b))
    return bool(a and b) and (a <= b or b <= a)


# --- la trascrizione ---

def leggi(f: Path) -> str:
    if f.suffix.lower() == ".pdf":
        raise Uso(f"{f.name} è un PDF: fanne prima un testo con pdftotext")
    if f.suffix.lower() == ".docx":
        with zipfile.ZipFile(f) as z:
            xml = z.read("word/document.xml").decode("utf-8")
        return html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"</w:p>|<w:(?:br|tab)\b[^>]*>", "\n", xml)))
    testo = f.read_text(encoding="utf-8-sig", errors="replace")
    if f.suffix.lower() in (".vtt", ".srt"):
        testo = re.sub(r"(?m)^\d+[ \t]*\r?\n(?=[\d:.,]+\s+--> )|^WEBVTT.*$", "", testo)
        testo = html.unescape(re.sub(r"</?[a-z][^>]*>", "", re.sub(r"<v(?:\.\S+)? ([^>]+)>", r"\n\1: ", testo)))
    return testo


def secondi(tempo: str) -> int:
    n = 0
    for pezzo in re.split(r"[.,]", tempo)[0].split(":"):
        n = n * 60 + int(pezzo)
    return n


def orologio(s: int) -> str:
    return f"{s // 3600}:{s // 60 % 60:02}:{s % 60:02}" if s >= 3600 else f"{s // 60}:{s % 60:02}"


class Parlato:
    """Le parole dette, e per ognuna chi parla e a che secondo."""

    def __init__(self, testo: str, presenti: list):
        righe, quando = [], None
        for riga in filter(None, map(str.strip, testo.splitlines())):
            m = BATTUTA.match(riga)
            if m:
                quando = secondi(m.group(1))
                continue
            m = IN_TESTA.match(riga)
            if m:
                quando, riga = secondi(m.group(1)), riga[m.end():]
            righe.append((quando, riga))
        # "Marta: ciao" e "Marta  0:12" possono essere un nome o una frase: vale se è un presente, o se torna e non è una parola comune
        etichette = Counter(e for _, r in righe for e in {self.etichetta(r)[0]} if e)
        minuscole = set(re.findall(r"\b[^\W\d_A-Z]\w*", testo))
        nomi = {e for e, n in etichette.items() if any(stessa(e, p) for p in presenti)
                or n > 1 and e[0].isupper() and not {p.lower() for p in e.split()} <= minuscole and piana(e.split()[0]) not in NON_NOMI}
        self.fila, self.chi, self.quando, voce, adesso, detto = [], [], [], "", None, []
        for quando, riga in righe:
            adesso = adesso if quando is None else quando
            nome, resto, tempo = self.etichetta(riga)
            if nome in nomi:
                voce, riga, adesso = nome, resto, adesso if tempo is None else tempo
            elif len(riga.split()) < 5 and any(set(parole(riga)) == set(parole(p)) for p in presenti):
                voce, riga = riga, ""
            detto.append(riga)
            for p in parole(riga):
                if not self.fila or self.fila[-1] != p or self.chi[-1] != voce:
                    self.fila.append(p)
                    self.chi.append(voce)
                    self.quando.append(adesso)
        self.testo, self.nomi, self.numeri = f" {' '.join(self.fila)} ", nomi, numeri("\n".join(detto))

    @staticmethod
    def etichetta(riga: str):
        """(chi parla, il resto della riga, il secondo) se la riga comincia con un nome, o è un nome col minuto."""
        m = VOCE.match(riga)
        if m and len(m.group(1).split()) < 5:
            nome, resto = m.group(1).strip(), riga[m.end():]
            t = IN_CODA.search(nome)
            return (nome[:t.start()].strip(), resto, secondi(t.group(1))) if t else (nome, resto, None)
        m = IN_CODA.search(riga)
        if m and 0 < len(riga[:m.start()].split()) < 5:
            return riga[:m.start()].strip(" *"), "", secondi(m.group(1))
        return "", riga, None

    def trova(self, pezzo: str, da: int, voce: str = ""):
        """(inizio, fine, posizione della prima parola, chi parla) del primo punto in cui una persona sola dice il pezzo."""
        while (inizio := self.testo.find(f" {pezzo} ", da)) >= 0:
            posto = self.testo.count(" ", 0, inizio)
            voci = {v for v in (voce, *self.chi[posto:posto + pezzo.count(" ") + 1]) if v}
            if len(voci) < 2:
                return inizio, inizio + len(pezzo) + 1, posto, "".join(voci)
            da = inizio + 1
        return None

    def dove(self, frase: str) -> list:
        """La posizione della prima parola, per ogni punto in cui la frase è stata detta, tutta dalla stessa persona."""
        pezzi = [" ".join(p) for p in map(parole, re.split(r"\[?(?:\.\.\.|…)\]?", frase)) if p]
        posti, da = [], 0
        while pezzi and (primo := self.trova(pezzi[0], da)):
            punto = primo
            for pezzo in pezzi[1:]:
                punto = punto and self.trova(pezzo, punto[1], punto[3])
            if punto:
                posti.append(primo[2])
            da = primo[0] + 1
        return posti


# --- il resoconto ---

def tabelle(testo: str) -> tuple:
    """({titolo: righe}, i titoli delle tabelle che non conosco)."""
    trovate, ignote, titolo, testa = {}, [], "", None
    for riga in testo.splitlines():
        if riga.startswith("#"):
            titolo, testa = riga.strip("# *").capitalize(), None
        elif titolo in COLONNE and riga.strip().startswith("|"):
            celle = [c.replace("\\|", "|").strip(" *`") for c in re.split(r"(?<!\\)\|", riga.strip().strip("|"))]
            if testa is None:
                testa = celle
                mancano = [c for c in COLONNE[titolo] if c not in testa]
                if mancano:
                    raise Uso(f"nella tabella {titolo} manca la colonna {', '.join(mancano)}")
                trovate.setdefault(titolo, [])
            elif not all(re.fullmatch(r":?-+:?", c) for c in celle):
                if len(celle) != len(testa):
                    raise Uso(f"nella tabella {titolo} una riga ha {len(celle)} caselle e non {len(testa)}: {riga.strip()[:80]}")
                trovate[titolo].append(dict(zip(testa, celle)))
        elif riga.strip().startswith("|") and titolo not in ignote:
            ignote.append(titolo)
    return trovate, ignote


def giorno(testo: str):
    m = DATA.search(testo)
    try:
        return date(int(m.group(3)), int(m.group(2)), int(m.group(1))) if m else None
    except ValueError:
        return None


def persone(testo: str) -> list:
    return [p.strip() for p in re.split(r",|;|/|\be\b|\+", testo) if p.strip()]


def controlla(testo: str, cartella: Path):
    """(da correggere, da guardare, la riga finale)."""
    def campo(nome):
        m = re.search(rf"(?mi)^[* \t-]*{nome}[ \t]*:[* \t]*(.*?)[* \t]*$", testo)
        return m.group(1) if m else ""
    tab, ignote = tabelle(testo)
    if not tab:
        raise Uso("nel resoconto non c'è nessuna tabella: la forma è in flussi/dopo.md")
    fonte = campo("Da").strip("`<>")
    fonte = re.sub(r"^\[[^\]]*\]\(<?(.+?)>?\)$", r"\1", fonte)
    if not fonte:
        raise Uso('manca la riga "Da:" col file della trascrizione o degli appunti')
    presenti, quando = persone(re.sub(r"\([^)]*\)", "", campo("Presenti"))), giorno(campo("Data"))
    detto = Parlato(leggi(cartella / Path(fonte).expanduser()), presenti)
    male, guarda, usate, senza_chi, senza_data = [], [], [], 0, 0
    if not detto.fila:
        raise Uso(f"in {fonte} non c'è testo")
    if quando is None:
        male.append("DATA: manca la data della riunione, o non si capisce: si scrive 14/01/2027")
    if not presenti:
        male.append("PRESENTI: manca chi c'era")
    guarda += [f"PRESENTI: {n} parla e non è fra i presenti" for n in sorted(detto.nomi)
               if presenti and not SENZA_NOME.fullmatch(n) and not any(stessa(n, p) for p in presenti)]
    titoli = ", ".join(COLONNE)
    guarda += [f'TABELLA: quella sotto "{t}" non la controllo: i titoli sono {titoli}' for t in (x or "nessun titolo" for x in ignote)]
    guarda += [f"TABELLA: manca {t}: non c'era niente, o è rimasto fuori?" for t in ("Decisioni", "Cose da fare") if t not in tab]
    for titolo in ("Decisioni", "Cose da fare", "Punti aperti"):
        for i, r in enumerate(tab.get(titolo, ()), 1):
            qui, frase = f"{titolo} {i} · ", r["Frase"].strip('"“”«» ')
            piatta, posti = f" {' '.join(parole(frase))} ", []
            if not r["Che cosa"]:
                male.append(qui + "VUOTA: manca che cosa")
            if len(piatta.split()) < 3:
                male.append(qui + "FRASE: servono almeno tre parole copiate da ciò che è stato detto")
            else:
                posti = detto.dove(frase)
                if not posti:
                    male.append(qui + f"FRASE: non è stata detta così: {frase}")
            tempi = [detto.quando[p] for p in posti if detto.quando[p] is not None]
            if r["Minuto"]:
                if not re.fullmatch(TEMPO, r["Minuto"]):
                    male.append(qui + f'MINUTO: non capisco "{r["Minuto"]}": si scrive 12:40')
                elif posti and not tempi:
                    male.append(qui + "MINUTO: lì la trascrizione non ha i minuti, lascia vuoto")
                elif tempi and min(abs(t - secondi(r["Minuto"])) for t in tempi) > 60:
                    male.append(qui + f"MINUTO: la frase è a {' e '.join(map(orologio, tempi[:3]))}, non a {r['Minuto']}")
                elif tempi:  # detta più volte: vale quella del minuto scritto
                    posti = [min(posti, key=lambda p: abs((detto.quando[p] or 0) - secondi(r["Minuto"])))]
            usate += posti
            for n in NUMERO.findall(mila(DATA.sub("", r["Che cosa"]))):
                if valore(n) not in detto.numeri:
                    guarda.append(qui + f"NUMERO: {n} non è stato detto: è un errore, o un conto tuo da spiegare")
            forse = FORSE.search(piatta)
            if titolo == "Decisioni" and forse:
                guarda.append(qui + f'FORSE: la frase dice "{forse.group(1)}": è una decisione o un punto aperto?')
            if titolo != "Cose da fare":
                continue
            chi = persone(re.sub(r"\(assente\)", "", r["Chi"]))
            if not chi:
                male.append(qui + 'CHI: manca: scrivi il nome, o "non detto"')
            elif r["Chi"].lower().startswith("non detto"):
                senza_chi += 1
            elif r["Chi"].lower() != "tutti":
                fuori = [p for p in persone(r["Chi"]) if "(assente)" not in p and not any(stessa(p, x) for x in presenti)]
                male += [qui + f'CHI: {p} non è fra i presenti: se non c\'era, scrivi "{p} (assente)"' for p in fuori]
                voci = {detto.chi[p] for p in posti}
                if IO.search(piatta) and voci and all(v and not SENZA_NOME.fullmatch(v) and not any(stessa(v, c) for c in chi) for v in voci):
                    guarda.append(qui + f"CHI: la frase la dice {' o '.join(sorted(voci))}, nella tabella c'è {r['Chi']}")
            entro, nominati = giorno(r["Entro"]), [g for g in GIORNI if f" {g} " in piatta]
            if r["Entro"].lower().startswith("non detto"):
                senza_data += 1
            elif entro is None:
                male.append(qui + f'ENTRO: non capisco "{r["Entro"]}": si scrive 15/01/2027, o "non detto"')
            else:
                scritti = [g for g in GIORNI if g in parole(r["Entro"])]
                vero = SCRITTI[entro.weekday()]
                if scritti and scritti != [piana(vero)]:
                    male.append(qui + f"ENTRO: il {entro:%d/%m/%Y} è {vero}, non {SCRITTI[GIORNI.index(scritti[0])]}")
                elif len(nominati) == 1 and nominati != [piana(vero)]:
                    guarda.append(qui + f"ENTRO: la frase dice {SCRITTI[GIORNI.index(nominati[0])]}, il {entro:%d/%m/%Y} è {vero}")
                if quando and entro < quando:
                    male.append(qui + f"ENTRO: il {entro:%d/%m/%Y} viene prima della riunione")
    for i, r in enumerate(tab.get("Votazioni", ()), 1):
        celle = [r[c] for c in COLONNE["Votazioni"][1:]]
        if not all(re.fullmatch(r"\d+(\.\d{3})*(,\d+)?", c) for c in celle):
            male.append(f"Votazioni {i} · VOTI: servono quattro numeri, 0 compreso")
            continue
        if not r["Che cosa"]:
            male.append(f"Votazioni {i} · VUOTA: manca che cosa si è votato")
        if any("," in c for c in celle) and not A_PESO.search(r["Che cosa"]):
            male.append(f"Votazioni {i} · VOTI: mezzo voto non esiste: se sono millesimi o quote, scrivilo in Che cosa")
        *voti, votanti = [Decimal(c.replace(".", "").replace(",", ".")) for c in celle]
        if sum(voti) != votanti:
            male.append(f"Votazioni {i} · VOTI: {' + '.join(celle[:3])} non fa {celle[3]}")
    bordi = [0, *sorted(usate), len(detto.fila)]
    for da, a in zip(bordi, bordi[1:]):
        if a - da >= VUOTO:
            fine = min(a, len(detto.fila) - 1)
            if detto.quando[da] is not None and detto.quando[fine] is not None:
                pezzo = f"da {orologio(detto.quando[da])} a {orologio(detto.quando[fine])}"
            else:
                pezzo = f'da "{" ".join(detto.fila[da:da + 5])}" per {a - da} parole'
            guarda.append(f"PEZZO SENZA RIGHE: {pezzo} non viene niente: rileggi lì")
    conto = ", ".join(f"{t.lower()} {len(tab[t])}" for t in COLONNE if t in tab)
    return male, guarda, (f"RESOCONTO: {conto}. Senza una persona {senza_chi}, senza una data {senza_data}. "
                          f"Da correggere {len(male)}, da guardare {len(guarda)}.")


def main(argv: list) -> int:
    if len(argv) != 1 or argv[0] in ("-h", "--help"):
        print(__doc__, file=sys.stderr)
        return 2
    f = Path(argv[0]).expanduser()
    try:
        male, guarda, fine = controlla(f.read_text(encoding="utf-8-sig"), f.resolve().parent)
    except (Uso, OSError, UnicodeDecodeError, KeyError, zipfile.BadZipFile) as e:
        print(f"RESOCONTO: non posso controllare: {e}.", file=sys.stderr)
        return 2
    print("\n".join([*male, *(f"GUARDA · {r}" for r in guarda), fine]))
    return int(bool(male))


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
