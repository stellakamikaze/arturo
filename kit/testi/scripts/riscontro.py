#!/usr/bin/env python3
"""Confronta un testo coi materiali da cui nasce: citazioni, numeri e nomi che nei materiali non ci sono.

  riscontro.py TESTO MATERIALE [MATERIALE...]

Legge testo semplice, Markdown, sottotitoli (.srt, .vtt) e Word (.docx). Una riga per ogni cosa non trovata, col numero di
riga del testo. Esce 0 se trova tutto, 1 se qualcosa manca, 2 per un errore d'uso.

- CITAZIONE: tre parole o più fra virgolette, uguali parola per parola. Non contano maiuscole, punteggiatura, accenti,
  esitazioni ("ehm") e una parola ripetuta di seguito. "[...]" divide la citazione in pezzi, che nei materiali devono
  stare nello stesso ordine; ciò che sta fra parentesi quadre è aggiunto da chi scrive e non si cerca.
- NUMERO: ogni numero in cifre. 1.850,00 e 1850 sono lo stesso, e nei materiali vale anche scritto in lettere fino a venti. "-5%" vuole
  il meno anche nei materiali, e "10:00" vuole un'ora. "Sei" vale 6 solo dove si capisce che è un numero: "in sei", "le sei sedie".
- NOME: una parola con la maiuscola a metà frase.

Dice solo che cosa non trova: il senso, e chi ha detto che cosa, li controlla chi legge. Solo libreria standard.
Banco: tests/test_kit.py, KT21.
"""
from __future__ import annotations

import html
import re
import sys
import unicodedata
import zipfile
from pathlib import Path

VIRGOLETTE = re.compile(r'"((?:[^"\n]|\n(?![ \t]*\n))+)"|«([^»]+)»|“([^”]+)”')
NUMERO = re.compile(r"(?<![\w.,])[-−]?\d+(?:[.,:]\d+)*")
ORA = re.compile(r"\b(\d{1,2})[:.]00\b|\b(?:ore|(?:d?al)?le|verso le)\s+(\w+)\b(?![.,:]\d)")
SEI = re.compile(r" (?:in|di|da|le|i|gli|per|con|fra|tra|ogni|alle|altri|altre|sono|erano|siamo|eravamo|abbiamo|ho|servono|circa|cinque) sei ")
PAROLA = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*")
CORTESIA = {"lei", "la", "le", "suo", "sua", "suoi", "sue", "voi", "vi", "ve", "vostro", "vostra", "vostri", "vostre"}
ESITAZIONI = {"ehm", "eh", "mh", "mmh", "uhm", "um", "uh"}
IN_LETTERE = ("zero uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici "
              "diciassette diciotto diciannove venti").split()


def leggi(f: Path) -> str:
    if f.suffix.lower() == ".docx":
        with zipfile.ZipFile(f) as z:
            xml = z.read("word/document.xml").decode("utf-8")
        return html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"</w:p>|<w:(?:br|tab)\b[^>]*>", "\n", xml)))
    testo = f.read_text(encoding="utf-8-sig", errors="replace")
    if f.suffix.lower() in (".srt", ".vtt"):  # via tempi e numeri di battuta: una frase può stare a cavallo di due battute
        testo = re.sub(r"(?m)^\d+[ \t]*\r?\n(?=[\d:.,]+ --> )|^[\d:.,]+ --> .*$|^WEBVTT.*$", "", testo)
        voci = set(re.findall(r"<v(?:\.\S+)? ([^>]+)>", testo))  # chi parla va in fondo: in mezzo spezzerebbe le citazioni
        testo = re.sub(r"</?[a-z][^>]*>", "", testo) + "\n" + "\n".join(sorted(voci))
    return testo


def piana(parola: str) -> str:
    scomposta = unicodedata.normalize("NFD", parola.lower())
    return "".join(c for c in scomposta if not unicodedata.combining(c))


def parole(testo: str) -> list:
    """Le parole nella forma che si confronta: senza accenti, esitazioni e ripetizioni di seguito."""
    fila = []
    for p in re.findall(r"(?<!\w)-(?=\d)\w+|\w+", piana(NUMERO.sub(lambda n: valore(n.group()), testo))):
        if p not in ESITAZIONI and (not fila or fila[-1] != p):
            fila.append(p)
    return fila


def valore(numero: str) -> str:
    """1.850,00 -> 1850 · 2,50 -> 2.5 · 10:30 e 10.30 sono la stessa ora."""
    numero = numero.replace(":", ".").replace("−", "-")
    if numero.count(",") > 1:
        return numero
    intero, _, decimali = numero.partition(",")
    if not decimali and not re.fullmatch(r"-?\d{1,3}(\.\d{3})+", intero):  # 2.5 all'inglese, o una data come 3.11.2026
        return intero.rstrip("0").rstrip(".") if intero.count(".") == 1 else intero
    decimali = decimali.rstrip("0")
    return intero.replace(".", "") + (f".{decimali}" if decimali else "")


def citazione_c_e(citazione: str, fonti: list) -> bool:
    pezzi = [" ".join(parole(re.sub(r"\[[^\]]*\]", " ", p))) for p in re.split(r"\[?(?:\.\.\.|…)\]?", citazione)]
    if not any(pezzi):  # solo parole aggiunte da chi scrive: non è una citazione
        return False
    for fonte in fonti:
        da = 0
        for pezzo in filter(None, pezzi):
            trovato = fonte.find(f" {pezzo} ", da)
            if trovato < 0:
                break
            da = trovato + len(pezzo) + 1
        else:
            return True
    return False


def manca(testo: str, materiali: list) -> list:
    fonti = [f" {' '.join(parole(m))} " for m in materiali]
    note = {p for f in fonti for p in f.split()}
    cifre = {valore(n) for m in materiali for n in NUMERO.findall(m)} | {
        str(n) for n, p in enumerate(IN_LETTERE) if p in note and (p != "sei" or any(map(SEI.search, fonti)))}
    cifre |= {c.lstrip("-") for c in cifre}  # "un calo del 5%" viene da "-5%"; il contrario va guardato
    ore = {a or (str(IN_LETTERE.index(b)) if b in IN_LETTERE else b) for m in materiali for a, b in ORA.findall(piana(m))}
    righe, visti = [], set()

    def segna(dove: int, tipo: str, cosa: str) -> None:
        if (tipo, cosa) not in visti:
            visti.add((tipo, cosa))
            righe.append((testo.count("\n", 0, dove) + 1, tipo, cosa))

    for c in VIRGOLETTE.finditer(testo):
        dentro = next(g for g in c.groups() if g)
        if len(parole(dentro)) >= 3 and not citazione_c_e(dentro, fonti):
            segna(c.start(), "CITAZIONE", dentro)
    for n in NUMERO.finditer(testo):
        prima = testo[testo.rfind("\n", 0, n.start()) + 1:n.start()]
        elenco = not prima.strip(" #>*") and re.match(r"[.)]\s", testo[n.end():])  # "1. " in testa alla riga
        tonda = re.fullmatch(r"(\d{1,2}):00", n.group())
        if not elenco and (tonda.group(1).lstrip("0") or "0" if tonda else valore(n.group())) not in ({o.lstrip("0") or "0" for o in ore} if tonda else cifre):
            segna(n.start(), "NUMERO", n.group())
    for p in PAROLA.finditer(testo):
        prima = testo[max(0, p.start() - 40):p.start()].rstrip(" \t*_([")
        a_capo = not prima or prima[-1] in "\n.!?:#>|-…\"«“"
        if p.group()[0].isupper() and len(p.group()) > 1 and not a_capo and not set(parole(p.group())) <= note | CORTESIA:
            segna(p.start(), "NOME", p.group())
    return sorted(righe)


def main(argv: list) -> int:
    if len(argv) < 2 or argv[0] in ("-h", "--help"):
        print(__doc__, file=sys.stderr)
        return 2
    try:
        testo, *materiali = [leggi(Path(a).expanduser()) for a in argv]
    except (OSError, KeyError, zipfile.BadZipFile) as e:
        print(f"RISCONTRO: non riesco a leggere un file ({e}).", file=sys.stderr)
        return 2
    righe = manca(testo, materiali)
    for riga, tipo, cosa in righe:
        print(f"riga {riga} · {tipo} non trovato nei materiali: {cosa}" if tipo != "CITAZIONE" else
              f"riga {riga} · CITAZIONE non trovata parola per parola: {cosa}")
    print(f"RISCONTRO: da guardare {len(righe)}." if righe else "RISCONTRO: citazioni, numeri e nomi stanno nei materiali.")
    return int(bool(righe))


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
