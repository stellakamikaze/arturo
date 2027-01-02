"""Gli heredoc di un comando Bash: dove comincia ognuno, chi ne riceve il corpo, cosa contiene.

Le guardie tolgono il corpo degli heredoc che nessuno esegue: block-dangerous (attraverso
forma_comando.py), data-guard, commit-secret-gate, comms-prefilter e il dispatcher. Dal 23/11/2026
lo usa anche un giudice dei permessi fuori dal plugin (PermissionRequest della config personale), con
togli() e INTERPRETI: un cambio di firma qui va provato anche lì. Il testo che una guardia toglie è testo che non controlla: un confine letto male nasconde un comando che la
shell esegue. Per questo qui la regola è una sola.
Un corpo si può togliere solo se tutto è certo:
- l'apertura `<<` sta fuori da virgolette e commenti, e il delimitatore si legge intero;
- la chiusura è la riga identica al delimitatore (con `<<-`, preceduta solo da tab);
- il corpo va a un programma noto, non passa in una pipe, non sta dentro `$( )` o backtick,
  e il file in cui lo si scrive non viene eseguito dopo nello stesso comando.
Nel dubbio il corpo resta, e con lui tutto il resto del comando.

La regola su quale programma basta resta nella guardia, scritta come funzione su un `Heredoc`:
`inerte()` per un lettore come cat, `dati()` per un lettore anche senza virgolette sul delimitatore, `codice_inerte()` per un interprete il cui codice non lancia
programmi, `codice_senza_rete()` per il codice python che in più non usa la rete, `nomi_coperti()` per tenere il corpo
python con le stringhe e senza i nomi. Il corpo python
si legge col tokenizer (`python_senza`, dal 19/10/2026): commenti e stringhe non sono codice, quindi
un `subprocess` o un `mailto:` scritti nel testo che uno script mette in un file non contano.
Solo libreria standard, Python 3.8 o successivo.
"""
from __future__ import annotations

import ast
import io
import os
import re
import sys
import tokenize
import warnings
from typing import Callable, List, NamedTuple, Optional, Tuple, Union

# Programmi che leggono il corpo come dati e non eseguono niente.
# patch non è un lettore: applica il corpo ai file che il diff nomina (review del 10/11/2026, n. 6). git resta
# per `git commit -F -`, ma `git apply` e `git am` sono incerti (vedi togli).
LETTORI = frozenset("cat tee grep rg jq sort head tail wc diff git cut tr uniq less more column".split())
# Interpreti che eseguono il corpo come codice loro, non come shell.
INTERPRETI = frozenset("python python3 node ruby perl php".split())
# Parole che stanno davanti al programma senza esserlo, e involucri che eseguono il comando dopo.
# Di proposito più corta di forma_comando._DAVANTI: qui decide chi consuma un heredoc, e in
# `done <<'EOF'` o `} <<'EOF'` il corpo va al ciclo o al gruppo intero, non a un lettore. Con `done`
# e `}` nella lista il consumatore resta vuoto. Il banco GC09 controlla che resti un sottoinsieme (#5361).
_DAVANTI = frozenset("! { then do else elif if while until time".split())
_INVOLUCRI = frozenset("command builtin exec nohup nice env caffeinate".split())
# Codice di un interprete che lancia programmi: quel corpo resta visibile.
_ESEGUE = re.compile(r"subprocess|os\.system|os\.exec|os\.spawn|os\.popen|pty\.spawn|popen|child_process|"
                     r"\bsystem\s*\(|\bexec\s*\(|\beval\s*\(", re.IGNORECASE)
# Il backtick lancia un comando solo in ruby, perl e php. In python è testo e in node un
# template literal: contarlo ovunque teneva visibile ogni corpo con un `nome` nei commenti,
# e il testo dentro faceva scattare le guardie (18/10/2026, una decina di blocchi a settimana).
_BACKTICK_ESEGUE = frozenset("ruby perl php".split())
# Codice python che arriva a un programma o a una funzione per vie traverse (19/10/2026).
_OFFUSCA = re.compile(r"\bgetattr\b|__import__|\bimportlib\b|__builtins__|\bglobals\s*\(|\bvars\s*\(|"
                      r"\bcompile\s*\(|\bctypes\b|\bcodecs\b|\bpickle\b|\bmarshal\b")
# Nello scheletro python (senza stringhe né commenti) basta il NOME di una funzione che lancia
# un programma: `from os import system as s` poi `s(...)` non ha `system(` (19/10/2026, sonda:
# alias, os.posix_spawn, os.startfile e os.execvp toglievano il corpo e il sendmail passava).
_ESEGUE_NOMI = re.compile(r"\b(?:system|popen\w*|spawn\w*|posix_spawn\w*|exec[lv]\w*|startfile)\b")
# Codice che parla con la rete o apre un altro programma: un invio passa da qui.
_RETE = re.compile(r"\b(smtplib|http|urllib|urllib3|requests|httpx|aiohttp|socket|ssl|webbrowser|ftplib|"
                   r"imaplib|poplib|telnetlib|xmlrpc|paramiko|asyncssh|websocket|websockets|grpc|"
                   r"nodemailer|axios|fetch|net|dgram|tls|https?)\b")
# Una f-string con graffe: nel 3.9 è un token solo, e le espressioni dentro sono codice.
_F_GRAFFE = re.compile(r"^[rRbBuU]*[fFtT][rRbB]*[\x27\x22].*\{", re.S)
_SPAZIO = re.compile(r"\s")
# Le espansioni di un corpo senza virgolette che valutano codice oltre a `$(` e backtick (#6200).
_VALUTA = re.compile(r"\$[{\[]")
_PYTHON = frozenset(("python", "python3"))


def python_senza(testo: str, tieni: Callable[[str], bool]) -> Optional[str]:
    """Il codice python `testo` senza commenti e senza le stringhe per cui `tieni` dice no.

    Una stringa tolta diventa `''`. Le espressioni di una f-string restano: sono codice
    che gira. Il codice che il tokenizer non legge torna None, e chi chiama usa il testo
    intero.
    """
    try:
        token = list(tokenize.generate_tokens(io.StringIO(testo).readline))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return None
    pezzi = []
    for t in token:
        nome = tokenize.tok_name.get(t.type, "")
        if nome == "COMMENT" or nome in ("FSTRING_MIDDLE", "TSTRING_MIDDLE"):
            continue
        if nome == "STRING" and not _F_GRAFFE.match(t.string) and not tieni(t.string):
            pezzi.append("''")
            continue
        pezzi.append(t.string)
    # Lo spazio va solo fra due parole: `os.system(` deve restare `os.system(` per le regex.
    fuori, prima = [], ""
    for pezzo in pezzi:
        if prima and pezzo and (prima[-1].isalnum() or prima[-1] == "_") and \
                (pezzo[0].isalnum() or pezzo[0] in "_\x27\x22"):
            fuori.append(" ")
        fuori.append(pezzo)
        prima = pezzo or prima
    return "".join(fuori)


def senza_prosa(stringa: str) -> bool:
    """Vero per una stringa senza spazi: un percorso, un nome, una modalità come 'w'."""
    return not _SPAZIO.search(stringa)


# Su macOS e Windows il disco ignora le maiuscole: `BASH x.sh` fa partire bash, e `X.SH` è lo stesso file
# di `x.sh`. Lì i nomi dei programmi si leggono in minuscolo e le regex sui nomi ignorano le maiuscole.
# Su Windows `bash.exe` è bash: il suffisso non conta (revisione del 10/11/2026, HK-1 e HK-1b).
_SENZA_MAIUSCOLE = sys.platform in ("darwin", "win32")
_RE_NOMI = re.IGNORECASE if _SENZA_MAIUSCOLE else 0


def _nome(parola: str) -> str:
    """Il nome del programma senza cartella e senza `.exe`, in minuscolo dove il disco ignora le maiuscole.
    Stessa regola di forma_comando._nome: questo modulo non lo importa, perché è lui a importare questo."""
    nome = os.path.basename(parola.lstrip("\\"))
    if len(nome) > 4 and nome[-4:].lower() == ".exe":
        nome = nome[:-4]
    return nome.lower() if _SENZA_MAIUSCOLE else nome


_ESECUTORI = (r"(?:^|[\s;&|(])(?:sudo\s+)?(?:\S*/)?(?:bash|sh|zsh|dash|ksh|fish|source|\.|python3?|node|perl|ruby|php|"
              r"exec|eval|chmod|xargs)(?:\.[eE][xX][eE])?(?=\s)")
_FINE_PAROLA = set(" \t;&|<>()")
_REDIREZIONE = re.compile(r">>?\s*([^\s;&|<>()]+)")


class Heredoc(NamedTuple):
    consumatore: str     # il programma che riceve il corpo, senza percorso; "" se non si sa
    delimitatore: str
    quotato: bool        # 'EOF', "EOF" o \EOF: la shell non espande il corpo
    corpo: List[str]
    certo: bool          # il corpo va solo al consumatore, e nessuno lo esegue dopo

    def espande(self) -> bool:
        """Delimitatore senza virgolette e `$(` o backtick nel corpo: la shell li esegue."""
        testo = "\n".join(self.corpo)
        return not self.quotato and ("$(" in testo or "`" in testo)

    def inerte(self) -> bool:
        """Il corpo va a un lettore (cat, tee, grep...) e nessuno lo esegue."""
        return self.certo and self.consumatore in LETTORI and not self.espande()

    def dati(self) -> bool:
        """Il corpo va a un lettore e la shell non ne esegue niente, anche senza virgolette sul delimitatore
        (21/11/2026, #6200): senza `$(`, backtick, `${` e `$[` la shell sostituisce solo le variabili semplici
        (`$HOME`), che non lanciano programmi. `${X:$Y}`, `${X[$Y]}` e `${X@P}` valutano il valore di una
        variabile come codice: con loro il corpo resta visibile."""
        if self.quotato:
            return self.inerte()
        return self.inerte() and not _VALUTA.search("\n".join(self.corpo))

    def scheletro(self) -> Optional[str]:
        """Il corpo python senza commenti e stringhe (19/10/2026): un `subprocess` o un `mailto:`
        dentro la stringa che uno script sostituisce in un file non lancia niente. None per gli
        altri interpreti e per il codice che il tokenizer non legge."""
        if self.consumatore not in _PYTHON:
            return None
        return python_senza("\n".join(self.corpo), lambda s: False)

    def codice_inerte(self) -> bool:
        """Il corpo è codice di un interprete (python, node...) che non lancia programmi."""
        testo = "\n".join(self.corpo)
        scheletro = self.scheletro()
        return (self.certo and self.consumatore in INTERPRETI and not self.espande()
                and not _ESEGUE.search(testo if scheletro is None else scheletro)
                and not (scheletro is not None and (_OFFUSCA.search(scheletro) or _ESEGUE_NOMI.search(scheletro)))
                and not (self.consumatore in _BACKTICK_ESEGUE and "`" in testo))

    def codice_senza_rete(self) -> bool:
        """Codice python inerte che non usa la rete: non può inviare niente (19/10/2026).
        Solo python, letto col tokenizer: node, perl e ruby restano visibili."""
        scheletro = self.scheletro()
        return scheletro is not None and self.codice_inerte() and not _RETE.search(scheletro)

    def nomi_coperti(self) -> Optional[str]:
        """Il corpo coi nomi del codice coperti da `_`, se è python valido che non lancia programmi; se no None
        (29/12/2026, #7985). Lì `nc` è una variabile, e `nc.values` non è un host. Le stringhe e i commenti
        restano: una shell o un altro script possono eseguirli, e senza virgolette sul delimitatore `$( )` parte
        da lì. Non conta chi riceve il corpo, perché `nc host porta`, due parole di fila, in python è un errore
        di sintassi."""
        testo = "\n".join(self.corpo)
        scheletro = python_senza(testo, lambda s: False)
        if scheletro is None or any(r.search(scheletro) for r in (_ESEGUE, _OFFUSCA, _ESEGUE_NOMI)):
            return None
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                ast.parse(testo)
            righe = testo.split("\n")
            for t in reversed(list(tokenize.generate_tokens(io.StringIO(testo).readline))):
                if t.type == tokenize.NAME:
                    n, (a, b) = t.start[0] - 1, (t.start[1], t.end[1])
                    if righe[n][a:b] != t.string:
                        return None
                    righe[n] = righe[n][:a] + "_" + righe[n][b:]
        except Exception:  # codice che non si legge: resta com'è, e la guardia vede tutto
            return None
        return "\n".join(righe)


class _Apertura(NamedTuple):
    inizio: int          # posizione di `<<` nella riga
    fine: int            # posizione dopo il delimitatore
    delimitatore: str
    quotato: bool
    tab: bool            # `<<-`: la chiusura può avere tab davanti
    segmento: int        # dove comincia il comando semplice che contiene `<<`
    annidato: bool       # dentro `$( )` o backtick


class _Stato:
    def __init__(self) -> None:
        self.apice = False
        self.doppio = False
        self.backtick = False
        self.sostituzioni = 0


def _delimitatore(riga: str, k: int) -> Tuple[str, bool, int]:
    """La parola del delimitatore da k: (delimitatore senza virgolette, quotato, posizione dopo)."""
    parola, quotato = [], False
    while k < len(riga) and riga[k] not in _FINE_PAROLA:
        c = riga[k]
        if c in "'\"":
            fine = riga.find(c, k + 1)
            if fine < 0:
                return "", True, len(riga)
            parola.append(riga[k + 1:fine])
            quotato, k = True, fine + 1
        elif c == "\\" and k + 1 < len(riga):
            parola.append(riga[k + 1])
            quotato, k = True, k + 2
        else:
            parola.append(c)
            k += 1
    return "".join(parola), quotato, k


def _scandisci(riga: str, stato: _Stato) -> Tuple[List[_Apertura], bool]:
    """Le aperture di heredoc della riga, fuori da virgolette e commenti. Vero = riga incerta."""
    aperture: List[_Apertura] = []
    segmento, k, n = 0, 0, len(riga)
    while k < n:
        c = riga[k]
        if stato.apice:
            stato.apice = c != "'"
            k += 1
            continue
        if c == "\\":
            k += 2
            continue
        if stato.doppio:
            if c == '"':
                stato.doppio = False
            elif c == "$" and riga.startswith("$(", k):
                stato.sostituzioni += 1
                k += 1
            elif c == "`":
                stato.backtick = not stato.backtick
            k += 1
            continue
        if c == "'":
            stato.apice = True
        elif c == '"':
            stato.doppio = True
        elif c == "#" and (k == 0 or riga[k - 1] in " \t;&|()"):
            break  # commento: il resto della riga non è comando
        elif c == "`":
            stato.backtick = not stato.backtick
            segmento = k + 1
        elif riga.startswith("$(", k):
            stato.sostituzioni += 1
            segmento = k + 2
            k += 2
            continue
        elif c == ")" and stato.sostituzioni:
            stato.sostituzioni -= 1
        elif c in ";|&({":
            segmento = k + 1
        elif riga.startswith("<<<", k):
            k += 3
            continue
        elif riga.startswith("<<", k):
            j = k + 2
            tab = j < n and riga[j] == "-"
            j += 1 if tab else 0
            while j < n and riga[j] in " \t":
                j += 1
            delim, quotato, dopo = _delimitatore(riga, j)
            if not delim or "$" in delim or "`" in delim:
                return aperture, True
            aperture.append(_Apertura(k, dopo, delim, quotato, tab, segmento,
                                      bool(stato.sostituzioni or stato.backtick)))
            k = dopo
            continue
        k += 1
    if stato.apice or stato.doppio:
        return aperture, bool(aperture)  # un heredoc su una riga con virgolette aperte: incerto
    return aperture, False


def _consumatore(testo: str) -> str:
    parole = [p for p in re.split(r"\s+", testo.strip()) if p]
    while parole and (parole[0] in _DAVANTI or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", parole[0])):
        parole.pop(0)
    while parole and _nome(parole[0]) in _INVOLUCRI:
        parole.pop(0)
        while parole and (parole[0].startswith("-") or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", parole[0])):
            parole.pop(0)
    return _nome(parole[0]) if parole else ""


def _bersagli(testo: str) -> List[str]:
    """I file in cui il comando scrive: redirezioni e argomenti di tee."""
    trovati = [m.group(1) for m in _REDIREZIONE.finditer(testo)]
    parole = testo.split()
    if parole and _nome(parole[0]) == "tee":
        trovati += [p for p in parole[1:] if not p.startswith("-") and not p.startswith("<")]
    return [t.strip("'\"") for t in trovati if t.strip("'\"") not in ("/dev/null", "-", "")]


def _eseguito_dopo(prima: str, dopo: str, resto_riga: str, righe_dopo: List[str]) -> bool:
    """Il file in cui il comando scrive il corpo ricompare più avanti: `cat > x.sh <<'EOF' ... bash x.sh`.

    Il resto della riga di apertura si guarda senza la redirezione stessa.
    """
    bersagli = _bersagli(prima + " " + dopo)
    if not bersagli:
        return False
    resto = _REDIREZIONE.sub(" ", dopo, count=1) + "\n" + resto_riga + "\n" + "\n".join(righe_dopo)
    for b in bersagli:
        for nome in {b, os.path.basename(b)}:
            if not nome:
                continue
            parola = r"(?:\./)?" + re.escape(nome) + r"(?![\w.-])"
            # Dato a un esecutore (`bash x.sh`, `source x`, `python3 x.py`, `chmod +x x`), o lanciato
            # come comando (`./x.sh`). `git add x.sh` o `cat x.sh` non lo eseguono.
            if re.search(_ESECUTORI + r"[^\n;&|]*?(?<![\w./-])" + parola, resto, _RE_NOMI) or \
                    re.search(r"(?:^|[;&|(]|\n)\s*" + parola, resto, _RE_NOMI):
                return True
    return False


# Una riga che chiude un gruppo o un blocco e ne manda l'uscita a un altro programma: `} | bash`, `) | sh`,
# `fi | bash`, `done > >(sh)`. Il corpo di un heredoc scritto dentro il blocco arriva a quel programma.
_BLOCCO_IN_PIPE = re.compile(r"^\s*(?:\}|\)|fi\b|done\b|esac\b)[^\n#]*?(?:\|(?!\|)|>\()", re.M)
_ARGOMENTO_MOBILE = re.compile(_ESECUTORI + r"[^\n;&|]*[*?\[$]", _RE_NOMI)
_COSTRUTTORI = re.compile(r"(?:^|[\s;&|(])(?:\S*/)?(?:g?make|ninja|just|npm|pnpm|yarn|bun)(?=\s|$)", _RE_NOMI)
_FILE_DI_COSTRUZIONE = re.compile(r"(?i)^(?:gnu)?makefile$|\.mk$|^justfile$|^package\.json$|^build\.ninja$")
_MODULO_PYTHON = re.compile(r"(?:^|[\s;&|(])(?:\S*/)?python3?(?:\.\d+)?\s[^\n;&|]*-m\s", _RE_NOMI)


# `for f in a.sh b.sh; do bash "$f"; done` con una lista di parole fisse: la variabile vale solo quelle
# parole, e l'esecutore non riceve un argomento mobile (15/11/2026, #5714). Una lista con un glob, una
# variabile, una sostituzione o virgolette resta mobile.
_FOR_FISSO = re.compile(r"(?<![\w$])for\s+([A-Za-z_]\w*)\s+in\s+([^;\n]*?)\s*(?:;|\n)\s*do\b(.*?)\bdone\b", re.S)
_PAROLA_FISSA = re.compile(r"^[\w./~+@%:,=-]+$")


def _espandi_for_fissi(testo: str) -> str:
    """Il testo con ogni ciclo for su parole fisse sostituito dal suo corpo, una volta per parola."""
    def uno(m: "re.Match[str]") -> str:
        var, lista, corpo = m.group(1), m.group(2).split(), m.group(3)
        if not lista or not all(_PAROLA_FISSA.match(p) for p in lista):
            return m.group(0)
        uso = re.compile(r'"?\$(?:\{' + var + r'\}|' + var + r'(?!\w))"?')
        return "\n".join(uso.sub(lambda _m, p=p: p, corpo) for p in lista)
    return _FOR_FISSO.sub(uno, testo)


def _eseguito_per_altra_via(prima: str, dopo: str, resto_riga: str, righe_dopo: List[str]) -> bool:
    """Il file scritto dall'heredoc può girare senza che il suo nome segua un esecutore (review del 10/11/2026,
    n. 6): un esecutore con un glob o una variabile (`bash /tmp/x.s?`), il nome che ricompare accanto a un
    esecutore qualunque (`cp x.sh y; bash y`), un Makefile seguito da make, un .py seguito da `python -m`."""
    bersagli = _bersagli(prima + " " + dopo)
    if not bersagli:
        return False
    resto = _REDIREZIONE.sub(" ", dopo, count=1) + "\n" + resto_riga + "\n" + "\n".join(righe_dopo)
    esecutore = re.search(_ESECUTORI, resto, _RE_NOMI) is not None
    if esecutore and _ARGOMENTO_MOBILE.search(_espandi_for_fissi(resto)):
        return True
    for b in bersagli:
        nome = os.path.basename(b)
        if not nome:
            continue
        if esecutore and re.search(r"(?<![\w.-])" + re.escape(nome) + r"(?![\w.-])", resto):
            return True
        if _FILE_DI_COSTRUZIONE.search(nome) and _COSTRUTTORI.search(resto):
            return True
        if nome.endswith(".py") and _MODULO_PYTHON.search(resto):
            return True
    return False


def togli(cmd: str, via: Callable[[Heredoc], Union[bool, str, None]], segnaposto: Optional[str] = None) -> str:
    """`cmd` senza il corpo degli heredoc per cui `via` dice sì. Se `via` rende un testo, il testo prende il
    posto del corpo.

    Senza `segnaposto` sparisce anche la riga di chiusura. Con il segnaposto il corpo diventa
    quella sola riga e la chiusura resta: il comando conserva la sua forma. Un heredoc senza
    chiusura, o una riga che non si legge con certezza, lasciano intero tutto il resto.
    """
    righe = cmd.split("\n")
    fuori: List[str] = []
    stato = _Stato()
    i = 0
    while i < len(righe):
        riga = righe[i]
        fuori.append(riga)
        i += 1
        aperture, incerta = _scandisci(riga, stato)
        if incerta or (aperture and riga.rstrip().endswith("\\")):
            fuori.extend(righe[i:])
            break
        for n, ap in enumerate(aperture):
            corpo: List[str] = []
            while i < len(righe) and not (righe[i] == ap.delimitatore or
                                          (ap.tab and righe[i].lstrip("\t") == ap.delimitatore)):
                corpo.append(righe[i])
                i += 1
            if i >= len(righe):  # senza chiusura: la shell legge fino in fondo, la guardia vede tutto
                fuori.extend(corpo)
                break
            chiusura = righe[i]
            i += 1
            prossima = aperture[n + 1].inizio if n + 1 < len(aperture) else len(riga)
            dopo = riga[ap.fine:prossima]
            seguito = righe[i].lstrip() if i < len(righe) else ""
            prima = riga[ap.segmento:ap.inizio]
            certo = not (ap.annidato
                         # una sostituzione di processo sulla riga: `cat <<'F' > >(bash)`, `tee >(sh) <<'F'`
                         or ">(" in riga
                         # il blocco che contiene l'heredoc finisce in una pipe, anche dopo righe vuote
                         or _BLOCCO_IN_PIPE.search("\n".join(righe[i:]))
                         # git apply e git am applicano il corpo ai file
                         or (_consumatore(prima) == "git" and re.search(r"\s(?:apply|am)(?:\s|$)", prima))
                         or _eseguito_per_altra_via(prima, dopo, riga[prossima:], righe[i:])
                         or re.search(r"(^|[^|])\|(?!\|)", dopo)
                         or riga.rstrip().endswith(("|", "&&", "||"))
                         or seguito.startswith(("|", ")", "&&", "||"))
                         or _eseguito_dopo(riga[ap.segmento:ap.inizio], dopo, riga[prossima:], righe[i:]))
            h = Heredoc(_consumatore(riga[ap.segmento:ap.inizio]), ap.delimitatore, ap.quotato, corpo, certo)
            esito = via(h)
            if isinstance(esito, str):
                fuori.extend((esito, chiusura))
            elif esito:
                if segnaposto is not None:
                    fuori.extend((segnaposto, chiusura))
            else:
                fuori.extend(corpo)
                fuori.append(chiusura)
    return "\n".join(fuori)


def percorsi_python(h: Heredoc) -> Optional[List[str]]:
    """Il corpo python con le sole stringhe senza spazi (percorsi, nomi di file, modalità):
    la prosa che uno script scrive in una nota non è una destinazione (19/10/2026)."""
    if h.consumatore not in _PYTHON:
        return None
    testo = python_senza("\n".join(h.corpo), senza_prosa)
    return None if testo is None else testo.split("\n")


def fuori_virgolette(testo: str, pos: int) -> bool:
    """Vero se la posizione `pos` di `testo` sta fuori da apici e doppi apici."""
    apice = doppio = False
    k = 0
    while k < pos:
        c = testo[k]
        if apice:
            apice = c != "'"
        elif c == "\\":
            k += 1
        elif doppio:
            doppio = c != '"'
        elif c == "'":
            apice = True
        elif c == '"':
            doppio = True
        k += 1
    return not apice and not doppio
