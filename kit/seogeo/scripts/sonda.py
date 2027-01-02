#!/usr/bin/env python3
"""Controlla come un sito si presenta ai motori di ricerca, sull'HTML che il server restituisce. Legge soltanto.

  sonda.py https://esempio.it                 il sito: home, robots.txt, sitemap, pagina inesistente, un campione di pagine
  sonda.py https://esempio.it/pagina --sola   una pagina, anche un'anteprima su questo computer (http://localhost:3000/...)
  --pagine N   quante pagine della sitemap leggere (10, al massimo 50)
  --robot      prova anche coi nomi dei robot delle IA: solo su un sito della persona, perché si presenta come loro

Una riga per ogni cosa trovata:
- ROSSO      la pagina non può comparire, o un file che il sito dichiara è rotto
- GIALLO     da giudicare: a volte è voluto
- NOTA       un fatto da sapere, spesso va bene così
- NON LETTA  il server respinge questo controllo (401, 403, 429, 503): non dice niente del sito, si guarda nel browser

Esce 0 se non c'è niente di rosso, 1 se c'è un rosso o una pagina non letta, 2 se la home non si legge o per un errore d'uso.
Non esegue JavaScript, non misura la velocità, non sa in che posizione è il sito. Da un sito pubblico non segue un rinvio
verso una rete interna. Solo libreria standard, più curl. Banco: tests/test_kit.py, KT25.
"""
from __future__ import annotations

import argparse
import ipaddress
import json
import re
import socket
import subprocess
import sys
import zlib
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from urllib.parse import quote, urldefrag, urljoin, urlsplit, urlunsplit

AGENTE = "Mozilla/5.0 (compatible; controllo-sito)"
RICERCA = ("Googlebot", "Bingbot", "OAI-SearchBot", "Claude-SearchBot", "PerplexityBot")
ALTRI = ("ChatGPT-User", "Claude-User", "Perplexity-User", "GPTBot", "ClaudeBot", "Google-Extended")
RESPINTO = (401, 403, 429, 503)
INESISTENTE = "/pagina-che-non-esiste-7f3a"
TETTO = 5 * 1024 * 1024
FATTO_CON = (("/wp-content/", "WordPress"), ("wixstatic.com", "Wix"), ("cdn.shopify.com", "Shopify"),
             ("squarespace.com", "Squarespace"), ("website-files.com", "Webflow"))


def pulito(url: str) -> str:
    """L'indirizzo come lo vuole curl: dominio e percorso con gli accenti diventano ASCII."""
    p = urlsplit(url.strip())
    dove = p.netloc if p.netloc.isascii() else p.netloc.encode("idna").decode()
    return urlunsplit((p.scheme.lower(), dove.lower(), quote(p.path, safe="/%:@!$&'()*+,;=~-._"),
                       quote(p.query, safe="/%:@!$&'()*+,;=~-._?"), ""))


def interno(url: str) -> bool:
    """Vero se l'indirizzo sta su questo computer o in una rete di casa."""
    try:
        trovati = socket.getaddrinfo(urlsplit(url).hostname, None)
        return any(not ipaddress.ip_address(t[4][0].split("%")[0]).is_global for t in trovati)
    except (OSError, UnicodeError, ValueError):
        return False  # non esiste: lo dirà curl


def leggi(url: str, agente: str = AGENTE) -> dict:
    """Una pagina, seguendo i rinvii a mano per contarli. stato 0 = nessuna risposta, e "errore" dice perché."""
    r, di_casa = {"url": url, "stato": 0, "salti": 0, "robots": "", "tipo": "", "corpo": "", "errore": ""}, None
    while True:
        try:
            r["url"] = url = pulito(url)
            if urlsplit(url).scheme not in ("http", "https") or not urlsplit(url).hostname:
                raise ValueError("indirizzo non valido")
            if di_casa is None:
                di_casa = interno(url)
            elif not di_casa and interno(url):
                raise ValueError("rinvia a un indirizzo di una rete interna")
            esito = subprocess.run(
                ["curl", "-qgsSi", "--compressed", "--max-time", "20", "--max-filesize", str(TETTO), "-A", agente,
                 "-H", "Accept: text/html,*/*;q=0.8", "-H", "Accept-Language: it,en;q=0.8", "-w", "\n%{redirect_url}", url],
                capture_output=True, timeout=30, stdin=subprocess.DEVNULL)
        except (OSError, ValueError, subprocess.SubprocessError) as e:
            return dict(r, errore="manca il programma curl" if isinstance(e, FileNotFoundError) else str(e)[:120])
        if esito.returncode:
            return dict(r, errore=esito.stderr.decode("utf-8", "replace").strip()[-120:] or "curl non riuscito")
        dati, _, rinvio = esito.stdout.rpartition(b"\n")
        testa = b""
        while re.match(rb"HTTP/[\d.]+ \d{3}", dati) and (not testa or re.match(rb"HTTP/[\d.]+ (?:1\d\d|200 connection est)", testa, re.I)):
            testa, _, dati = dati.partition(b"\r\n\r\n")
        righe = testa.decode("latin-1").split("\r\n")
        campi = [(k.strip().lower(), v.strip()) for k, _, v in (x.partition(":") for x in righe[1:])]
        stato = int(righe[0].split()[1]) if testa else 0
        if rinvio and stato in (301, 302, 303, 307, 308):
            r["salti"] += 1
            if r["salti"] > 6:
                return dict(r, errore="troppi rinvii")
            url = rinvio.decode("utf-8", "replace")
            continue
        if dati[:2] == b"\x1f\x8b":  # una sitemap .xml.gz
            try:
                dati = zlib.decompressobj(31).decompress(dati, TETTO)
            except zlib.error:
                pass
        r["stato"], r["tipo"] = stato, " ".join(v for k, v in campi if k == "content-type").lower()
        r["robots"] = "\n".join(v for k, v in campi if k == "x-robots-tag")
        r["corpo"] = decodifica(dati, r["tipo"])
        return r


def decodifica(dati: bytes, tipo: str) -> str:
    detto = re.search(rb"charset=[\"']?([\w-]+)", tipo.encode() + b" " + dati[:4096])
    for codifica in ("utf-8-sig", detto.group(1).decode() if detto else "cp1252", "cp1252"):
        try:
            return dati.decode(codifica)
        except (UnicodeDecodeError, LookupError):
            pass
    return dati.decode("utf-8", "replace")


class Pagina(HTMLParser):
    MUTI = {"script", "style", "noscript", "template", "svg"}

    def __init__(self, testo: str):
        super().__init__(convert_charrefs=True)
        self.titolo, self.lingua, self.parole, self.senza_alt = "", "", 0, 0
        self.h1, self.meta, self.link, self.ancore, self.jsonld = [], {}, [], [], []
        self._muto, self._dove, self._ld = "", "", None
        self.feed(testo)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if self._muto:
            return
        if tag in self.MUTI:
            self._muto = tag
            if tag == "script" and "ld+json" in a.get("type", "").lower():
                self._ld = ""
        elif tag == "html":
            self.lingua = a.get("lang", "")
        elif tag == "meta":
            nome = (a.get("name") or a.get("property") or "").lower()
            if nome:
                self.meta[nome] = f"{self.meta[nome]}, {a.get('content', '')}" if nome in self.meta and "bot" in nome \
                    else self.meta.get(nome, a.get("content", "").strip())
        elif tag == "link":
            self.link.append(a)
        elif tag == "a" and a.get("href"):
            self.ancore.append(a["href"])
        elif tag == "img" and "alt" not in a:
            self.senza_alt += 1
        elif tag == "title" and not self.titolo:
            self._dove = "title"
        elif tag == "h1":
            self._dove = "h1"
            self.h1.append("")
        if tag == "img" and self._dove == "h1":
            self.h1[-1] += a.get("alt", "")

    def handle_endtag(self, tag):
        if tag == self._muto:
            self._muto = ""
            if self._ld is not None:
                self.jsonld.append(self._ld)
                self._ld = None
        elif tag == self._dove:
            self._dove = ""

    def handle_data(self, dato):
        if self._ld is not None:
            self._ld += dato
        if self._muto:
            return
        if self._dove == "title":
            self.titolo += dato
            return
        if self._dove == "h1":
            self.h1[-1] += dato
        self.parole += len(dato.split())


def tipi(nodo) -> list:
    if isinstance(nodo, list):
        return [t for n in nodo for t in tipi(n)]
    if not isinstance(nodo, dict):
        return []
    t = nodo.get("@type", [])
    return [str(x) for x in (t if isinstance(t, list) else [t])] + tipi(nodo.get("@graph", []))


def permesso(robots: str, agente: str, percorso: str) -> bool:
    """RFC 9309: il gruppo dell'agente, altrimenti *. Vince la regola più lunga, a pari lunghezza Allow."""
    gruppi, agenti, in_regole = {}, [], False
    for riga in robots.splitlines():
        campo, due_punti, valore = (x.strip() for x in riga.split("#", 1)[0].partition(":"))
        if not due_punti:
            continue
        if campo.lower() == "user-agent":
            if in_regole:
                agenti, in_regole = [], False
            agenti.append(valore.lower())
            gruppi.setdefault(valore.lower(), [])
        elif campo.lower() in ("allow", "disallow"):
            in_regole = True
            for a in agenti:
                if valore:
                    gruppi[a].append((campo.lower() == "allow", valore))
    esito = (0, True)
    for ok, schema in gruppi.get(agente.lower(), gruppi.get("*", [])):
        rx = re.escape(schema).replace(r"\*", ".*")
        if re.match(rx[:-2] + "$" if rx.endswith(r"\$") else rx, percorso):
            esito = max(esito, (len(schema), ok))
    return esito[1]


def norma(url: str) -> tuple:
    p = urlsplit(pulito(urldefrag(url)[0]))
    return p.scheme, p.netloc, p.path.rstrip("/") or "/", p.query


def stesso(a: str, b: str, di_casa: bool) -> bool:
    """La stessa pagina. Di un'anteprima su questo computer conta solo il percorso: il dominio vero arriva dopo."""
    return norma(a)[2:] == norma(b)[2:] if di_casa else norma(a) == norma(b)


def per_google(intestazioni: str) -> str:
    """Le direttive di X-Robots-Tag che valgono per Google: "bingbot: noindex" riguarda solo Bing, "noindex" tutti."""
    sue = []
    for riga in intestazioni.lower().splitlines():
        chi = ""
        for pezzo in riga.split(","):
            m = re.match(r"\s*(?!max-|unavailable_after)([a-z][\w-]*)\s*:(.*)", pezzo)
            chi, pezzo = m.groups() if m else (chi, pezzo)
            sue += [pezzo] if chi in ("", "googlebot") else []
    return ", ".join(sue)


def non_letta(r: dict) -> tuple:
    if r["stato"] in RESPINTO:
        return "NON LETTA", f"il server risponde {r['stato']} a questo controllo: guardala nel browser"
    return "ROSSO", f"risponde {r['stato']}" if r["stato"] else f"non risponde: {r['errore']}"


def controlla_pagina(url: str, r: dict = None) -> tuple:
    """({dati della pagina}, [(livello, testo)]). `r` è la risposta, se è già stata letta."""
    r, voci = r or leggi(url), []
    dati = {"url": r["url"], "stato": r["stato"]}

    def v(livello, testo):
        voci.append((livello, testo))
    if r["stato"] != 200:
        return dati, [non_letta(r)]
    if r["salti"] > 1:
        v("GIALLO", f"{r['salti']} rinvii prima di arrivare: ne basta uno")
    if r["tipo"] and "html" not in r["tipo"]:
        v("NOTA", f"non è una pagina HTML ({r['tipo'].split(';')[0]})")
        return dati, voci
    p, qui = Pagina(r["corpo"]), r["url"]
    titolo, h1 = " ".join(p.titolo.split()), [" ".join(x.split()) for x in p.h1]
    descr = " ".join(p.meta.get("description", "").split())
    direttive = " ".join((p.meta.get("robots", ""), p.meta.get("googlebot", ""), per_google(r["robots"]))).lower()
    dati.update(titolo=titolo, descrizione=descr, parole=p.parole, jsonld=[])
    dati["fatto_con"] = next((nome for segno, nome in FATTO_CON if segno in r["corpo"]), "") or p.meta.get("generator", "")
    dati["link"] = len({norma(u) for u in (urljoin(qui, a) for a in p.ancore if not a.startswith(("mailto:", "tel:", "javascript:")))
                        if urlsplit(u).netloc.lower() == urlsplit(qui).netloc})

    if re.search(r"\b(?:noindex|none)\b", direttive):
        v("ROSSO", "noindex: la pagina chiede di restare fuori dalla ricerca")
    elif re.search(r"\bnosnippet\b|max-snippet:\s*0\b", direttive):
        v("GIALLO", "nosnippet: Google non può mostrarne una frase, e la lascia fuori dalle risposte IA")
    canonici = {urljoin(qui, x["href"]) for x in p.link if x.get("href") and "canonical" in x.get("rel", "").lower().split()}
    if len(canonici) > 1:
        v("ROSSO", f"{len(canonici)} canonical diversi: " + ", ".join(sorted(canonici)))
    elif canonici and not stesso(min(canonici), qui, interno(qui)):
        v("GIALLO", f"canonical verso un'altra pagina: {min(canonici)}")
    elif not canonici:
        v("NOTA", "canonical assente")
    if not titolo:
        v("ROSSO", "titolo assente")
    elif not 15 <= len(titolo) <= 65:
        v("GIALLO", f"titolo di {len(titolo)} caratteri")
    if not descr:
        v("GIALLO", "descrizione assente: Google sceglie una frase da solo")
    elif not 70 <= len(descr) <= 170:
        v("NOTA", f"descrizione di {len(descr)} caratteri")
    if not any(h1):
        v("GIALLO", "H1 senza testo" if h1 else "H1 assente: la pagina non dice il suo argomento in grande")
    elif len(h1) > 1:
        v("NOTA", f"{len(h1)} H1")
    if not p.lingua:
        v("GIALLO", "lingua non dichiarata in <html>")
    if "viewport" not in p.meta:
        v("GIALLO", "viewport assente: sul telefono la pagina si vede rimpicciolita")
    if p.parole < 100:
        v("GIALLO", f"{p.parole} parole nell'HTML del server: poco testo, o testo che arriva con JavaScript")
    if p.senza_alt:
        v("NOTA", f"{p.senza_alt} immagini senza l'attributo alt")
    for blocco in p.jsonld:
        try:
            dati["jsonld"] += tipi(json.loads(blocco))
        except ValueError:
            v("ROSSO", "dati strutturati (JSON-LD) con un errore di sintassi: si ignorano")
    if not p.jsonld:
        v("NOTA", "dati strutturati assenti nell'HTML del server")
    lingue = {urljoin(qui, x["href"]) for x in p.link if x.get("hreflang") and x.get("href")}
    if lingue and not any(stesso(u, qui, interno(qui)) for u in lingue):
        v("GIALLO", "hreflang senza la pagina stessa")
    if "og:image" not in p.meta:
        v("NOTA", "og:image assente: anteprima senza immagine quando si condivide")
    return dati, voci


def sitemap(partenze: list, ospite: str, limite: int) -> tuple:
    """(indirizzi del sito, [(sitemap che non si legge, risposta)], quanti stanno altrove). Legge anche gli indici."""
    coda, viste, trovati, errori, altrove = list(partenze), set(), [], [], 0
    while coda and len(viste) < 12 and len(trovati) < limite:
        s = coda.pop(0)
        if s in viste:
            continue
        viste.add(s)
        r = leggi(s)
        if r["stato"] != 200 or not re.search(r"<(?:urlset|sitemapindex)\b", r["corpo"][:5000]):
            errori.append((s, r))
            continue
        voci = [x.strip().replace("&amp;", "&") for x in
                re.findall(r"<loc>\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</loc>", r["corpo"], re.S)]
        dentro = [u for u in voci if urlsplit(u).netloc.lower() == ospite]
        altrove += len(voci) - len(dentro)
        (coda if re.search(r"<sitemapindex\b", r["corpo"][:5000]) else trovati).extend(dentro)
    return list(dict.fromkeys(trovati)), errori, altrove


def controlla_sito(url: str, quante: int, robot: bool) -> tuple:
    """(riga del sito, [(livello, testo)], [(dati, voci) di ogni pagina]). Riga vuota se la home non si legge."""
    casa = leggi(url)
    if casa["stato"] != 200:
        return "", [non_letta(casa)], []
    p, voci, di_casa = urlsplit(casa["url"]), [], interno(casa["url"])
    radice, ospite = f"{p.scheme}://{p.netloc}", p.netloc

    def v(livello, testo):
        voci.append((livello, testo))
    gemello = ospite[4:] if ospite.startswith("www.") else "www." + ospite
    da_leggere = {"robots": radice + "/robots.txt", "finta": radice + INESISTENTE}
    if not di_casa:
        da_leggere["http"] = f"http://{ospite}/"
        if ospite.startswith("www.") or ospite.count(".") == 1:
            da_leggere["gemello"] = f"{p.scheme}://{gemello}/"
    nomi = [b for b in RICERCA if b not in ("Googlebot", "Bingbot")] if robot else []  # quei due si riconoscono dall'indirizzo IP
    with ThreadPoolExecutor(6) as squadra:
        lette = dict(zip(da_leggere, squadra.map(leggi, da_leggere.values())))
        prove = dict(zip(nomi, squadra.map(lambda b: leggi(radice + "/", f"Mozilla/5.0 (compatible; {b}/1.0)"), nomi)))

    if p.scheme == "http" and not di_casa:
        v("GIALLO", "il sito non usa https: il browser lo segnala come non sicuro")
    elif "http" in lette and lette["http"]["stato"] == 200 and not lette["http"]["url"].startswith("https"):
        v("GIALLO", "l'indirizzo con http non porta a https")
    if "gemello" in lette:
        g = lette["gemello"]
        if not g["stato"]:
            v("GIALLO", f"{gemello} non si apre: chi lo scrive così non trova il sito")
        elif g["stato"] == 200 and urlsplit(g["url"]).netloc == gemello:
            v("GIALLO", f"il sito risponde sia su {ospite} sia su {gemello}: uno dei due deve portare all'altro")

    r, robots = lette["robots"], ""
    if r["stato"] == 200 and not re.match(r"\s*<", r["corpo"]):
        robots = r["corpo"]
    elif r["stato"] in RESPINTO and r["stato"] < 500:  # un 503 qui conta: Google può smettere di passare
        v("NON LETTA", f"robots.txt: il server risponde {r['stato']} a questo controllo")
    elif r["stato"] >= 500 or not r["stato"]:
        v("ROSSO", f"robots.txt {'risponde ' + str(r['stato']) if r['stato'] else 'non risponde'}: finché dura Google può smettere di passare")
    else:
        v("NOTA", "robots.txt assente: i robot possono leggere tutto")
    if vietati := [b for b in RICERCA if not permesso(robots, b, "/")]:
        v("ROSSO" if {"Googlebot", "Bingbot"} & set(vietati) else "GIALLO",
          "robots.txt vieta la home a robot di ricerca: " + ", ".join(vietati))
    if vietati := [b for b in ALTRI if not permesso(robots, b, "/")]:
        v("NOTA", "robots.txt vieta la home a: " + ", ".join(vietati))
    if respinti := [f"{b} {x['stato'] or 'nessuna risposta'}" for b, x in prove.items() if x["stato"] != 200]:
        v("GIALLO", "coi nomi dei robot delle IA il server risponde diverso: " + ", ".join(respinti))
    if lette["finta"]["stato"] == 200:
        v("ROSSO", "una pagina che non esiste risponde 200 invece di 404")

    dichiarate = [urljoin(radice, x) for x in re.findall(r"(?im)^\s*sitemap:\s*(\S+)", robots)]
    pagine, errori, altrove = sitemap(dichiarate or [radice + x for x in ("/sitemap.xml", "/sitemap_index.xml", "/wp-sitemap.xml")],
                                      ospite, max(quante * 20, 200))
    if dichiarate:
        for s, x in errori:
            v("NON LETTA" if x["stato"] in RESPINTO else "ROSSO",
              f"sitemap {s}: " + (f"risponde {x['stato']}" if x["stato"] != 200 else "non è una sitemap"))
    elif pagine:
        v("NOTA", "robots.txt non indica la sitemap, che però c'è")
    elif strane := sorted({str(x["stato"] or "nessuna risposta") for _, x in errori if x["stato"] not in (200, 404, 410)}):
        v("NON LETTA", f"sitemap: agli indirizzi soliti il server risponde {', '.join(strane)}, quindi non so se c'è")
    else:
        v("GIALLO", "sitemap non trovata")
    if altrove:
        v("GIALLO", f"{altrove} indirizzi della sitemap stanno su un altro dominio")

    passo, campione = max(1, len(pagine) // max(1, quante)), {norma(casa["url"]): casa["url"]}
    for u in pagine[::passo][:quante]:
        campione.setdefault(norma(u), u)
    with ThreadPoolExecutor(6) as squadra:
        esiti = [controlla_pagina(casa["url"], casa), *squadra.map(controlla_pagina, list(campione.values())[1:])]
    for campo in ("titolo", "descrizione"):
        gruppi = {}
        for d, _ in esiti:
            if d.get(campo):
                gruppi.setdefault(d[campo], set()).add(norma(d["url"]))
        for valore, dove in gruppi.items():
            if len(dove) > 1:
                v("GIALLO", f"{campo} uguale su {len(dove)} pagine: \"{valore[:60]}\"")
    fatto = esiti[0][0].get("fatto_con")
    return (f"SITO {radice} · indirizzi letti dalla sitemap: {len(pagine)} · pagine controllate: {len(esiti)}"
            + (f" · fatto con {fatto}" if fatto else "")), voci, esiti


def main(argv: list) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url")
    ap.add_argument("--sola", action="store_true")
    ap.add_argument("--pagine", type=int, default=10)
    ap.add_argument("--robot", action="store_true")
    a = ap.parse_args(argv)
    url = a.url if "://" in a.url else "https://" + a.url
    sito, voci, esiti = ("", [], [controlla_pagina(url)]) if a.sola else controlla_sito(url, min(50, max(0, a.pagine)), a.robot)
    if sito:
        print(sito)
    for livello, testo in voci:
        print(f"  {livello} · {testo}")
    for d, sue in esiti:
        print(f"\n{d['url']}")
        if "titolo" in d:
            print(f"  titolo: {d['titolo'] or '-'}\n  descrizione: {d['descrizione'] or '-'}\n  {d['parole']} parole · "
                  f"{d['link']} link interni · dati strutturati: {', '.join(sorted(set(d['jsonld']))) or '-'}")
        for livello, testo in sue:
            print(f"  {livello} · {testo}")
    livelli = [x for x, _ in voci + [y for _, sue in esiti for y in sue]]
    rossi, chiuse = livelli.count("ROSSO"), livelli.count("NON LETTA")
    print(f"\nSONDA: rossi {rossi}, non lette {chiuse}. Non misurati: velocità, posizione su Google, testo messo da JavaScript.")
    if not esiti or (a.sola and esiti[0][0]["stato"] != 200):
        return 2
    return int(bool(rossi or chiuse))


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
