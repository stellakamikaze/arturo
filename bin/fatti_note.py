"""I fatti di una nota che si possono controllare da soli (25/12/2026, #7530). Lo usa `arturo memoria igiene`.

Una nota diventava vecchia solo per età. Qui si guardano i fatti che cambiano e che questo computer sa dire:
- un percorso scritto fra apici inversi, da solo o dentro un comando, che non esiste più;
- un comando `arturo X` che non c'è più;
- un todo che la nota dice aperto e che è chiuso.
Il resto (una scelta, una data, un prezzo) non si controlla da qui: per quello c'è la persona.

Il controllo non cambia le note. Tace nel dubbio: un percorso con un segnaposto o un asterisco, una riga che parla di un
altro computer o che dice già che il file non c'è più, un disco non montato.

Solo libreria standard, Python 3.8 o successivo. Banco: tests/test_fatti_note.py.
"""
from __future__ import annotations

import glob
import os
import re
from pathlib import Path

APICI = re.compile(r"(?<!`)`([^`\n]{3,300})`(?!`)")
PERCORSO = re.compile(r"(?:^|(?<=[\s\"'=(]))(~/[^\s\"'`,;()|&]+|/[^\s\"'`,;()|&]+/[^\s\"'`,;()|&]+)")
SEGNAPOSTO = re.compile(r"[<>*?$\[\]{}…%]|\.\.\.|AAAA|YYYY|XXX|/path/|/percorso/|\bNOME\b|\bSLUG\b|\bID\b", re.I)
# La riga dice già che il file non c'è, o ne racconta la storia.
STORIA = re.compile(r"\b(?:tolt[oaie]|rimoss[oaie]|cancellat[oaie]|eliminat[oaie]|spostat[oaie]|archiviat[oaie]|dismess[oaie]|sostituit[oaie]"
                    r"|rinominat[oaie]|spent[oaie]|sparit[oaie]|scartat[oaie]|superat[oaie]|assente|mancava|(?:era|erano|prima|ex|vecchi[oaie]?|fino\s+al"
                    r"|non\s+(?:esiste|esistono|c'è|ci\s+sono|usare|serve|creare|scrivere))|al\s+posto\s+di|removed|deleted|moved|no\s+longer)\b", re.I)
# La riga parla di un altro computer: il percorso si controlla là.
ALTROVE = re.compile(r"\bssh\b|\bscp\b|\brsync\b|\bdocker\b|\bcontainer\b|\bserver\b|\bVPS\b|\bNAS\b|\bWindows\b|\bWSL\b|\bRaspberry\b"
                     r"|\bMac\s?(?:Book|mini)\b|\biMac\b|\b(?:altro|altra)\s+(?:computer|macchina|mac|pc)\b|\w@[\w.-]+", re.I)
APERTO = re.compile(r"\b(?:da\s+fare|in\s+corso|in\s+attesa|aspetta(?:no)?|apert[oaie]|manca(?:no)?|resta(?:no)?|pending)\b", re.I)
CHIUSO = re.compile(r"\b(?:chius[oaie]|fatt[oaie]|scartat[oaie]|conclus[oaie])\b", re.I)
# Solo "todo #N": un "#12" da solo è quasi sempre una PR o una segnalazione.
TODO = re.compile(r"\b(?:todo|task|compito)\s+(?:n\.\s*)?#(\d{1,6})\b", re.I)
ARTURO = re.compile(r"^arturo\s+([a-z]+)\b")


def righe_vive(testo: str):
    """(numero, riga) fuori dai blocchi di codice e dalle sezioni che raccontano la storia."""
    codice = storia = False
    for n, r in enumerate(testo.splitlines(), 1):
        if r.lstrip().startswith("```"):
            codice = not codice
            continue
        if not codice and r.startswith("#"):
            storia = bool(re.search(r"\b(?:storia|cronologia|archivio|superat|history)\w*", r, re.I))
        if not codice and not storia:
            yield n, r


def percorsi(riga: str) -> list:
    fuori = []
    for m in APICI.finditer(riga):
        for p in PERCORSO.finditer(m.group(1)):
            v = re.sub(r"(?::\d+(?:-\d+)?)+$", "", p.group(1)).rstrip(".:,!")
            if not SEGNAPOSTO.search(v) and v not in fuori:
                fuori.append(v)
    return fuori


def sparito(v: str, casa: Path) -> bool:
    """Vero solo se il percorso sta nella cartella della persona e la sua cartella di primo livello esiste: fuori da lì
    può essere un disco staccato, un altro computer o un indirizzo di un sito."""
    p = Path(str(casa) + v[1:]) if v.startswith("~/") else Path(v)
    try:
        dentro = p.relative_to(casa)
        if not dentro.parts or not (casa / dentro.parts[0]).exists():
            return False
        if os.path.lexists(str(p)):
            return False
        # Un nome con uno spazio ("Application Support") nella nota si legge a metà: non è sparito.
        return not (p.parent.is_dir() and any(n.startswith(p.name + " ") for n in os.listdir(str(p.parent))))
    except (ValueError, OSError):
        return False


def forse(v: str, casa: Path) -> str:
    """Dove può essere finito un percorso sparito: lo stesso nome fino a due cartelle più in basso, se è uno solo."""
    p = Path(str(casa) + v[1:]) if v.startswith("~/") else Path(v)
    while not p.parent.is_dir():  # manca anche la cartella: si cerca quella, e il resto si riattacca
        p = p.parent
    if p.parent == casa:
        return ""
    trovati = [t for forma in ("*/", "*/*/") for t in p.parent.glob(forma + glob.escape(p.name))][:2]
    if len(trovati) != 1:
        return ""
    resto = str(Path(str(casa) + v[1:]) if v.startswith("~/") else Path(v))[len(str(p)):]
    nuovo = Path(str(trovati[0]) + resto)
    return "~/" + nuovo.relative_to(casa).as_posix() if nuovo.exists() else ""


def fatti(testo: str, casa: Path, comandi=(), chiusi=()) -> list:
    """[(riga, tipo, cosa)] dei fatti non più veri di una nota: tipo è "percorso", "comando" o "todo"."""
    trovati, visti = [], set()
    for n, r in righe_vive(testo):
        # Fuori dagli apici: "prima" o "vecchio" nel nome di un file non dicono niente.
        if not STORIA.search(APICI.sub(" ", r)):
            if not ALTROVE.search(r):
                for v in percorsi(r):
                    if v not in visti and sparito(v, casa):
                        visti.add(v)
                        trovati.append((n, "percorso", v))
            for m in APICI.finditer(r):
                c = ARTURO.match(m.group(1))
                if comandi and c and c.group(1) not in comandi and c.group(0) not in visti:
                    visti.add(c.group(0))
                    trovati.append((n, "comando", c.group(0)))
        if chiusi and APERTO.search(r) and not CHIUSO.search(r):
            for m in TODO.finditer(r):
                if m.group(1) in chiusi and "#" + m.group(1) not in visti:
                    visti.add("#" + m.group(1))
                    trovati.append((n, "todo", "#" + m.group(1)))
    return trovati


def origine(testo: str) -> str:
    """L'id della sessione che ha scritto la nota, se Claude Code l'ha segnato nel frontmatter."""
    m = re.search(r"^\s*originSessionId:\s*[\"']?([0-9a-f-]{8,40})", testo[:3000], re.M)
    return m.group(1) if m else ""
