#!/usr/bin/env python3
"""Scrive sito/llms-full.txt: llms.txt seguito dal testo intero delle pagine principali, in markdown.

llms.txt è l'indice per gli assistenti IA; llms-full.txt dà loro anche il testo delle pagine, senza
farle aprire una per una (2/12/2026, #7083). Il testo viene solo dalle pagine di sito/: lo script
non scrive frasi sue. Va rilanciato dopo ogni modifica di una pagina dell'elenco, prima del commit:

  python3 strumenti/llms_full.py           riscrive sito/llms-full.txt
  python3 strumenti/llms_full.py --prova   esce con 1 se sito/llms-full.txt non è aggiornato

Solo libreria standard.
"""
from __future__ import annotations

import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

SITO = Path(__file__).resolve().parent.parent / "sito"
DOMINIO = "https://arturo.stellakamikaze.org"
# Le pagine principali, nell'ordine della sitemap. /feedback/ è un modulo, senza testo da leggere.
PAGINE = ("index.html", "inizia/index.html", "roadmap/index.html", "privacy/index.html", "en/index.html")
SALTA = {"script", "style", "svg", "noscript", "template", "button", "nav", "footer", "form", "dialog", "canvas"}
VUOTI = {"br", "img", "hr", "input", "meta", "link", "wbr", "source", "col", "area", "base", "embed", "track"}
BLOCCHI = {"p", "div", "section", "article", "header", "main", "aside", "figure", "figcaption", "ul", "ol",
           "dl", "dt", "dd", "blockquote", "details", "summary", "table", "thead", "tbody", "tr", "small"}


class Testo(HTMLParser):
    """Testo visibile di una pagina in markdown: titoli, paragrafi, elenchi, codice e link assoluti."""

    def __init__(self, base: str):
        super().__init__(convert_charrefs=True)
        self.base = base
        self.pila: list[tuple[str, bool, str]] = []  # (tag, nascosto, classe)
        self.righe: list[str] = []
        self.riga = ""
        self.link: list[str | None] = []
        self.pre = False
        self.dopo_span = False

    def nascosto(self) -> bool:
        return any(n for _, n, _ in self.pila)

    def a_capo(self, vuota: bool = True) -> None:
        r = self.riga.strip() if not self.pre else self.riga
        if r:
            self.righe.append(r)
        if vuota and self.righe and self.righe[-1] != "":
            self.righe.append("")
        self.riga = ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in VUOTI:
            if tag == "br" and not self.nascosto():
                self.a_capo(vuota=False)
            return
        via = (tag in SALTA or a.get("aria-hidden") == "true" or "hidden" in a
               or "sr-salta" in (a.get("class") or ""))
        self.pila.append((tag, via, a.get("class") or ""))
        if self.nascosto():
            return
        if re.fullmatch(r"h[1-6]", tag):
            self.a_capo()
            self.riga = "#" * int(tag[1]) + " "
        elif tag == "li":
            self.a_capo(vuota=False)
            self.riga = "- "
        elif tag == "pre":
            self.a_capo()
            self.righe.append("```")
            self.pre = True
        elif tag == "code" and not self.pre:
            self.riga += "`"
        elif tag in ("strong", "b") and not self.pre:
            self.riga += "**"
        elif tag == "span":
            self.dopo_span = True
        elif tag == "a":
            href = a.get("href") or ""
            if href and not href.startswith(("mailto:", "javascript:")):
                href = urljoin(self.base, href)
            self.link.append(href or None)
            self.riga += "[" if href else ""
        elif tag in BLOCCHI:
            self.a_capo()

    def handle_endtag(self, tag):
        if tag in VUOTI:
            return
        # Chiude fino al tag giusto: l'HTML delle pagine è ben formato, ma un tag lasciato aperto non deve bloccare.
        while self.pila:
            t, _, classe = self.pila[-1]
            era = self.nascosto()
            self.pila.pop()
            if t == tag:
                break
        else:
            return
        if era:
            return
        if re.fullmatch(r"h[1-6]", tag):
            self.a_capo()
        elif tag == "li":
            self.a_capo(vuota=False)
        elif tag == "pre":
            self.a_capo(vuota=False)
            self.righe.append("```")
            self.righe.append("")
            self.pre = False
        elif tag == "code" and not self.pre:
            self.riga += "`"
        elif tag in ("strong", "b") and not self.pre:
            self.riga += "**"
        elif tag == "span" and self.pre and classe.split()[:1] == ["t"]:
            self.a_capo(vuota=False)  # una battuta della sessione d'esempio per riga
        elif tag == "span" and ("passo__n" in classe or "via__boa" in classe):
            self.riga += ". "
        elif tag == "span":
            self.dopo_span = True
        elif tag in ("td", "th"):
            self.riga += " | "
        elif tag == "a":
            href = self.link.pop() if self.link else None
            if href:
                self.riga += f"]({href})"
        elif tag in BLOCCHI:
            self.a_capo()

    def handle_data(self, data):
        if self.nascosto():
            return
        if self.pre:
            self.riga += data
            if "\n" in self.riga:
                *piene, self.riga = self.riga.split("\n")
                self.righe.extend(piene)
            return
        # Un'etichetta in <span> attaccata alla frase dopo ("Il lavoro che torna" + "Dalla trascrizione...").
        if self.dopo_span and data[:1].isupper() and self.riga[-1:].isalpha():
            self.riga += ". "
        self.dopo_span = False
        self.riga += re.sub(r"\s+", " ", data)

    def markdown(self) -> str:
        self.a_capo()
        testo = "\n".join(self.righe)
        testo = re.sub(r"\*\*\s*\*\*", "", testo)
        testo = re.sub(r"\n{3,}", "\n\n", testo)
        return testo.strip() + "\n"


def pagina(percorso: str) -> str:
    sorgente = (SITO / percorso).read_text(encoding="utf-8")
    url = DOMINIO + "/" + percorso.removesuffix("index.html")
    titolo = re.search(r"<title>(.*?)</title>", sorgente, re.S).group(1).strip()
    corpo = re.search(r"<body[^>]*>(.*)</body>", sorgente, re.S).group(1)
    p = Testo(url)
    p.feed(corpo)
    p.close()
    return f"# Pagina: {titolo}\n\nURL: {url}\n\n{p.markdown()}"


def tutto() -> str:
    indice = (SITO / "llms.txt").read_text(encoding="utf-8").rstrip() + "\n"
    parti = [indice] + [pagina(p) for p in PAGINE]
    return "\n---\n\n".join(parti)


def main() -> int:
    uscita = SITO / "llms-full.txt"
    nuovo = tutto()
    if "--prova" in sys.argv:
        vecchio = uscita.read_text(encoding="utf-8") if uscita.exists() else ""
        if vecchio != nuovo:
            print("sito/llms-full.txt non è aggiornato: lancia python3 strumenti/llms_full.py", file=sys.stderr)
            return 1
        print("sito/llms-full.txt aggiornato")
        return 0
    uscita.write_text(nuovo, encoding="utf-8")
    print(f"scritto sito/llms-full.txt: {len(nuovo.split())} parole da llms.txt e {len(PAGINE)} pagine")
    return 0


if __name__ == "__main__":
    sys.exit(main())
