"""I programmi che un comando Bash esegue davvero (9/10/2026).

Una guardia che guarda il testo con una regex e la prima parola del segmento non
vede un programma scritto col path completo (`/bin/rm`), dentro un blocco `{ }`,
dopo `then`/`do` o passato a `bash -c`. Qui si ricava, segmento per segmento, il
programma vero: senza assegnazioni, parole chiave e wrapper davanti, col solo
nome del binario, e rientrando nel testo di `sh -c` ed `eval`.

Qui sta anche il tokenizer comune (`testo_shell`, `segmenti_parole`), che rispetta le
virgolette e toglie i corpi degli heredoc quotati verso non-shell: block-dangerous.py lo
carica da qui. Questo file non carica block-dangerous.py: fino al 15/10/2026 i due file
si caricavano a vicenda.

Usato da block-dangerous.py (rm e find che cancellano), commit-secret-gate.py (le shell e i
commenti), comms-prefilter.py e gh-destructive-guard.py (i segmenti e i programmi), exfil-guard.py e
data-guard.py (i nomi scritti a pezzi, `nomi_sciolti` e `sciolto`), cred-read-internal.py e
protect_claude_md.py dove ci sono, e dal
dispatcher: git puro, ramo memoria e handoff, ramo ~/.claude. Il modo `script-claude` (D1 e D6)
non lo chiama il dispatcher di Arturo: lo usa la config dell'autore, e in Arturo le scritture
sulla config le giudica block-dangerous (review del 7/11/2026, finding 11).
Solo libreria standard.
"""
import functools
import importlib.util
import os
import re
import shlex
import sys


def _ricorda(copia=None):
    """Ricorda il risultato di una funzione pura del testo per tutto il processo (#5347, 22/11/2026).
    block-dangerous rileggeva lo stesso comando 26-42 volte, una per regola: su 100.000 caratteri erano
    secondi. `copia` dà a ogni chiamante una lista sua, perché qualche chiamante la modifica. Un'eccezione
    non si ricorda: la chiamata dopo la rifà."""
    def decora(funzione):
        memoria = {}

        @functools.wraps(funzione)
        def ricordata(*args, **kwargs):
            chiave = (args, tuple(sorted(kwargs.items())))
            try:
                risultato = memoria[chiave]
            except KeyError:
                risultato = funzione(*args, **kwargs)
                if len(memoria) >= 64:
                    memoria.clear()
                memoria[chiave] = risultato
            except TypeError:  # un argomento che non fa da chiave
                return funzione(*args, **kwargs)
            return copia(risultato) if copia else risultato
        return ricordata
    return decora

# La config in uso (CLAUDE_CONFIG_DIR o ~/.claude) la dice radici.py, la stessa delle altre guardie.
_spec_rd = importlib.util.spec_from_file_location(
    "radici", os.path.join(os.path.dirname(os.path.abspath(__file__)), "radici.py"))
_rd = importlib.util.module_from_spec(_spec_rd)
_spec_rd.loader.exec_module(_rd)


def _radice_config() -> str:
    """La config in uso, risolta: CLAUDE_CONFIG_DIR o ~/.claude. D1, D6 e il ramo memoria guardavano solo
    ~/.claude, e con CLAUDE_CONFIG_DIR la config vera restava scoperta (secondo giro della revisione, 6/12/2026)."""
    return os.path.realpath(str(_rd.radice_orsa()))


def _voce_config(reale: str) -> str:
    """Il path come lo legge la persona: ~/.claude/<resto>, oppure la config in uso scritta per intero."""
    radice = _radice_config()
    rel = os.path.relpath(reale, radice)
    testa = "~/.claude" if radice == os.path.realpath(os.path.expanduser("~/.claude")) else radice.replace(os.sep, "/")
    return testa if rel == "." else testa + "/" + rel.replace(os.sep, "/")

# Gli heredoc li riconosce heredoc.py, lo stesso modulo delle altre guardie (15/10/2026).
# Se manca, nessun corpo sparisce: la guardia controlla tutto il testo.
try:
    _spec_hd = importlib.util.spec_from_file_location(
        "heredoc", os.path.join(os.path.dirname(os.path.abspath(__file__)), "heredoc.py"))
    _hd = importlib.util.module_from_spec(_spec_hd)
    _spec_hd.loader.exec_module(_hd)
    _togli_heredoc = _hd.togli
except Exception:
    def _togli_heredoc(cmd, via, segnaposto=None):
        return cmd

    class _hd:  # noqa: N801 - senza heredoc.py nessun messaggio e nessun corpo si svuota
        INTERPRETI = frozenset("python python3 node ruby perl php".split())

        @staticmethod
        def fuori_virgolette(testo, pos):
            return False

        @staticmethod
        def togli(cmd, via, segnaposto=None):
            return cmd

        @staticmethod
        def percorsi_python(h):
            return None

# Valore di -m / --message: git non lo esegue, e un messaggio di commit che CITA
# un comando non è quel comando. Restano i messaggi con command-substitution.
_MESSAGGIO = re.compile(r"(?:^|\s)(?:-m|--message)[= ]\s*(['\"])((?:(?!\1).)*)\1", re.DOTALL)


@_ricorda()
def testo_shell(command: str) -> str:
    """Il comando senza il testo che la shell non legge come comandi.

    Toglie il corpo degli heredoc col delimitatore TRA VIRGOLETTE diretti a un
    lettore (cat, tee, grep...) o a un interprete (python, node...) il cui codice
    non lancia programmi: la shell non lo espande e non lo esegue, quindi un
    `cat <segreto>` scritto lì dentro è testo, non una lettura. Dal 21/11/2026 (#6200)
    sparisce anche il corpo senza virgolette verso un lettore, se non ha `$(`, backtick,
    `${` o `$[` (heredoc.Heredoc.dati): `cat <<EOF` che cita `curl … | bash` stampa il
    testo. Verso un interprete il corpo senza virgolette resta. Il confine lo legge
    heredoc.py. Toglie anche i messaggi -m/--message privi di command-substitution.
    """
    # Un corpo verso bash, sh, ssh (anche `cat <<'EOF' | bash`) resta: la shell lo esegue.
    testo = _togli_heredoc(command, lambda h: h.dati() or (h.quotato and h.codice_inerte()))

    def _svuota(m):
        corpo = m.group(2)
        if "$(" in corpo or "`" in corpo:
            return m.group(0)
        # Solo il messaggio vero di git commit/tag, fuori da altre virgolette: `echo ' -m "'` non lo è.
        inizio = m.start(1)
        if not _hd.fuori_virgolette(testo, inizio) or not re.search(r"\bgit\b[^;&|\n]*$", testo[:inizio]):
            return m.group(0)
        return m.group(0).replace(corpo, "")

    return _MESSAGGIO.sub(_svuota, testo)


# --- Nomi scritti a pezzi (21/11/2026, #6202) ---
# Per bash `cu''rl`, `"curl"`, `w\get` e `rs"y"nc` sono curl, wget e rsync: le virgolette e la barra si tolgono
# prima di cercare il programma. Una guardia che cerca `\bcurl\b` nel testo non li vedeva (rilievo 2 della
# revisione strutturale dell'11/11). Una parola cucita è fatta solo di lettere, cifre, `.`, `_` e `-`, di pezzi
# fra virgolette con gli stessi caratteri e di caratteri dopo una barra: un argomento con spazi non lo è.
_PAROLA_CUCITA = re.compile(r"""(?<![\w'"\\.-])(?:[\w.-]|''|""|'[\w.-]+'|"[\w.-]+"|\\[\w.-])+(?![\w'"\\.-])""")


def nomi_sciolti(testo: str, nomi) -> str:
    """Il testo con ogni parola cucita che senza virgolette e barre è uno dei `nomi` (minuscoli) scritta nuda.
    Il resto non cambia: gli argomenti fra virgolette restano scritti come sono, per chi li legge dopo."""
    def nudo(m):
        parola = m.group(0)
        if not re.search(r"['\"\\]", parola):
            return parola
        senza = re.sub(r"['\"\\]", "", parola)
        return senza if senza.lower() in nomi else parola

    return _PAROLA_CUCITA.sub(nudo, testo)


def sciolto(testo: str) -> str:
    """Il testo senza righe continuate, virgolette e barre, come `_sciolto` del pre-filtro (prefiltro_bash.py): `'DR''OP TABLE t'`
    diventa `DROP TABLE t`. Serve a una seconda lettura che può solo aggiungere conferme, mai toglierle."""
    return re.sub(r"['\"\\]", "", testo.replace("\\\n", ""))


def cerca_dalle_teste(regex, testa, testo: str, confini: str = "\n"):
    """`regex.search(testo)`, con la regex provata solo dalla prima `testa` di ogni tratto (#6363, 22/11/2026).

    Vale per una regex che comincia con `testa` seguita da una corsa che non attraversa i caratteri di
    `confini`: "\\n" per `.*` e `.*?`, "|" per `[^|]*`, "" per `(?s).*`. Due teste che finiscono nello stesso
    tratto senza confini portano la corsa negli stessi punti, e la prima ne vede di più: se la regex non parte
    dalla prima, non parte nemmeno dalle altre. regex.search invece riparte da ogni testa e corre fino in fondo
    al tratto: su 90.000 caratteri di `curl ` ripetuto erano 83 secondi. Il risultato è quello di regex.search,
    gruppi compresi, se la regex non richiama con `\\1` un gruppo della testa. `regex` e `testa` sono regex
    compilate, con gli stessi flag."""
    confine = re.compile("[" + re.escape(confini) + "]") if confini else None
    fine = -1
    for t in testa.finditer(testo):
        if t.end() <= fine:
            continue
        m = regex.match(testo, t.start())
        if m or confine is None:
            return m
        c = confine.search(testo, t.end())
        fine = c.start() if c else len(testo)
    return None


@_ricorda()
def togli_commenti(cmd: str) -> str:
    """Il comando senza i commenti, letti come li legge bash (review del 7/11/2026, finding 0).

    Un `#` apre un commento solo all'inizio di una parola e fuori dalle virgolette: `echo a#b`,
    `${#x}` e `https://x/p#frag` restano parole. Il commento finisce all'a capo, che resta: la
    riga dopo è un comando. shlex.shlex aveva `#` come commentatore di serie, e il commento in coda
    si mangiava anche l'a capo: `ls # elenco` + a capo + `rm -rf ~` diventava un ls con tre argomenti."""
    out, i, n, q = [], 0, len(cmd), None
    while i < n:
        c = cmd[i]
        if q == "'":
            out.append(c)
            q = None if c == "'" else q
            i += 1
        elif c == "\\" and i + 1 < n:
            out.append(cmd[i:i + 2])
            i += 2
        elif q == '"':
            out.append(c)
            q = None if c == '"' else q
            i += 1
        elif c in "'\"":
            q = c
            out.append(c)
            i += 1
        elif c == "#" and (i == 0 or cmd[i - 1] in " \t\r\n;&|()<>"):
            fine = cmd.find("\n", i)
            if fine < 0:
                break
            i = fine
        else:
            out.append(c)
            i += 1
    return "".join(out)


_CORSE = {}
_CORSA_DOPPIE = re.compile(r'[^"\\]+')


def parole(testo: str, punteggiatura: str = "", spazi: str = " \t\r\n") -> list:
    """Le parole che darebbe `shlex.shlex(testo, posix=True, punctuation_chars=punteggiatura)` con
    `whitespace_split=True`, `commenters=""` e `whitespace=spazi`: le stesse, con lo stesso ValueError sulle
    virgolette che non tornano (#5347, 22/11/2026). shlex allunga la parola un carattere alla volta su un
    attributo, e su una parola lunga il costo cresce col quadrato: un `python3 -c` di 94.000 caratteri teneva
    block-dangerous 13 secondi. Qui le corse di caratteri normali si prendono con una regex, in tempo lineare.
    Con whitespace_split le wordchars di shlex non contano: ogni carattere che non è spazio, virgoletta,
    barra rovesciata o punteggiatura allunga la parola. Il banco SP01 la confronta con shlex su stringhe
    casuali (tests/test_parole_veloci_2026_11_22.py)."""
    chiave = (punteggiatura, spazi)
    if chiave not in _CORSE:
        _CORSE[chiave] = (
            re.compile("[^" + re.escape(spazi + "'\"\\" + punteggiatura) + "]+"),
            re.compile("[" + re.escape(punteggiatura) + "]+") if punteggiatura else None,
        )
    corsa, corsa_p = _CORSE[chiave]
    out, i, n = [], 0, len(testo)
    while i < n:
        c = testo[i]
        if c in spazi:
            i += 1
            continue
        if c in punteggiatura:
            # Lo stato 'c' di shlex: la punteggiatura di seguito fa una parola sola (`((`, `;;`).
            fine = corsa_p.match(testo, i).end()
            out.append(testo[i:fine])
            i = fine
            continue
        pezzi, quoted = [], False
        while i < n:
            c = testo[i]
            if c in spazi:
                i += 1
                break
            if c in punteggiatura:
                break
            if c == "'":
                j = testo.find("'", i + 1)
                if j < 0:
                    raise ValueError("No closing quotation")
                pezzi.append(testo[i + 1:j])
                quoted, i = True, j + 1
            elif c == '"':
                quoted, i = True, i + 1
                while True:
                    if i >= n:
                        raise ValueError("No closing quotation")
                    c = testo[i]
                    if c == '"':
                        i += 1
                        break
                    if c == "\\":
                        if i + 1 >= n:
                            raise ValueError("No escaped character")
                        if testo[i + 1] not in '\\"':
                            pezzi.append("\\")
                        pezzi.append(testo[i + 1])
                        i += 2
                        continue
                    fine = _CORSA_DOPPIE.match(testo, i).end()
                    pezzi.append(testo[i:fine])
                    i = fine
            elif c == "\\":
                if i + 1 >= n:
                    raise ValueError("No escaped character")
                pezzi.append(testo[i + 1])
                i += 2
            else:
                fine = corsa.match(testo, i).end()
                pezzi.append(testo[i:fine])
                i = fine
        parola = "".join(pezzi)
        if parola or quoted:
            out.append(parola)
    return out


def lexer(cmd: str):
    """Le parole delle guardie che contano gli operatori (`_cd_certi`) e controllano le virgolette
    (`git_puro`): senza commentatore, sul testo già senza commenti, con `;`, `&`, `|`, `(`, `)` e l'a capo come
    punteggiatura. Sono quelle del vecchio shlex.shlex, lette da `parole` in tempo lineare (#5347). I comandi
    li spezza `_separatori`."""
    return parole(togli_commenti(cmd), ";&|()\n", " \t\r")


# --- Il lettore unico dei separatori (10/11/2026, #5122) ---
# Prima ogni guardia spezzava i comandi a modo suo, e tre modi tagliavano anche dentro le virgolette o
# dentro `2>&1`. Qui c'è una passata sola, con le regole di bash; istruzioni, comandi semplici e parole
# escono tutti da qui.
_SEP_ISTRUZIONE = frozenset((";", "\n", "&&", "||", "&"))
_SEP_PIPE = frozenset(("|", "|&"))


def _separatori_powershell(testo: str):
    """I separatori di PowerShell fuori dalle virgolette: `;`, a capo, `|`, `&&`, `||`. L'escape è il
    backtick; `'...'` non ha escape (`''` è un apice), `"..."` ha il backtick."""
    out, i, n, q = [], 0, len(testo), None
    while i < n:
        c = testo[i]
        if q == "'":
            q = None if c == "'" else q
        elif c == "`" and i + 1 < n:
            i += 2
            continue
        elif q == '"':
            q = None if c == '"' else q
        elif c in "'\"":
            q = c
        elif c in ";\n":
            out.append((i, i + 1, c))
        elif c in "&|" and testo[i + 1:i + 2] == c:
            out.append((i, i + 2, c * 2))
            i += 2
            continue
        elif c == "|":
            out.append((i, i + 1, "|"))
        i += 1
    return out


@_ricorda(list)
def _separatori(testo: str, lingua: str = "bash"):
    """[(inizio, fine, tipo)] di ogni separatore fuori dalle virgolette: `;`, a capo, `&&`, `||`, `&`, `|`,
    `|&`. Le regole sono quelle di bash: backslash, `'...'` letterale, `"..."` col backslash. Non separano
    `>&`, `<&`, `&>`, `&>>`, `>|` e quindi `2>&1`. Con `lingua="powershell"` valgono le regole di PowerShell."""
    if lingua == "powershell":
        return _separatori_powershell(testo)
    out, i, n, q = [], 0, len(testo), None
    while i < n:
        c = testo[i]
        if q == "'":
            q = None if c == "'" else q
        elif c == "\\" and i + 1 < n:
            i += 2
            continue
        elif q == '"':
            q = None if c == '"' else q
        elif c in "'\"":
            q = c
        elif c in ";\n":
            out.append((i, i + 1, c))
        elif c in "&|" and testo[i + 1:i + 2] == c:
            out.append((i, i + 2, c * 2))
            i += 2
            continue
        elif c == "&" and testo[i - 1:i] not in (">", "<") and testo[i + 1:i + 2] != ">":
            out.append((i, i + 1, "&"))
        elif c == "|" and testo[i - 1:i] != ">":
            lungo = testo[i + 1:i + 2] == "&"
            out.append((i, i + 2 if lungo else i + 1, "|&" if lungo else "|"))
            i += 2 if lungo else 1
            continue
        i += 1
    return out


def _gruppi_in_pipe(testo: str):
    """I tratti (inizio, fine) dei gruppi `{ ...; }` e `( ... )` attaccati a una pipe, fuori dalle virgolette.

    `{ curl u; } | bash` manda alla shell tutto quello che il gruppo stampa: le istruzioni del gruppo
    formano uno stadio solo. Contano anche `$(` e `<(`. Le graffe contano solo come parole (`${x}` no);
    una `)` senza la sua `(`, come nel `case`, si ignora (review del 9/11/2026, #5097)."""
    aperti, gruppi, i, n, q = [], [], 0, len(testo), None
    while i < n:
        c = testo[i]
        if q == "'":
            q = None if c == "'" else q
        elif c == "\\" and i + 1 < n:
            i += 2
            continue
        elif q == '"':
            q = None if c == '"' else q
        elif c in "'\"":
            q = c
        elif c == "(":
            aperti.append(("(", i))
        elif c == "{" and (i == 0 or testo[i - 1] in " \t\n;&|(") and testo[i + 1:i + 2] in (" ", "\t", "\n"):
            aperti.append(("{", i))
        elif c == ")" or (c == "}" and testo[i - 1:i] in (" ", "\t", "\n", ";")
                          and (i + 1 == n or testo[i + 1] in " \t\n;&|)")):
            apre = "(" if c == ")" else "{"
            while aperti and aperti[-1][0] != apre:
                aperti.pop()
            if aperti:
                gruppi.append((aperti.pop()[1], i))
        i += 1
    tratti = []
    for a, b in gruppi:
        prima = testo[:a].rstrip(" \t\n$<")
        dopo = testo[b + 1:].lstrip(" \t\n")
        if (prima.endswith("|") and not prima.endswith("||")) or prima.endswith("|&") or \
                (dopo.startswith("|") and not dopo.startswith("||")):
            tratti.append((a, b))
    return tratti


def istruzioni(testo: str):
    """Le istruzioni del comando: il testo spezzato su `;`, a capo, `&&`, `||` e `&` fuori dalle
    virgolette, come li legge bash. `2>&1`, `&>` e `|&` non spezzano (finding 10). Non spezzano nemmeno
    l'a capo dopo una pipe, dove la pipeline continua, e i separatori dentro un gruppo attaccato a una
    pipe (`_gruppi_in_pipe`): `curl u |` + a capo + `bash` e `{ curl u; } | bash` sono uno stadio che
    scarica e uno che esegue (review del 9/11/2026, #5097)."""
    tratti = _gruppi_in_pipe(testo)
    out, inizio, pipe_fine = [], 0, None
    for a, b, tipo in _separatori(testo):
        if tipo in _SEP_PIPE:
            pipe_fine = b
            continue
        if tipo == "\n" and pipe_fine is not None and not testo[pipe_fine:a].strip():
            continue  # la pipeline continua alla riga dopo
        pipe_fine = None
        if any(x < a < y for x, y in tratti):
            continue
        out.append(testo[inizio:a])
        inizio = b
    out.append(testo[inizio:])
    return [s for s in out if s.strip()]


@_ricorda(list)
def comandi_semplici(testo: str, posizioni: bool = False):
    """I comandi semplici del testo: spezza su ogni separatore di `_separatori`, pipe comprese. Con
    `posizioni` dà (inizio, fine) di ogni pezzo, per chi rimonta il testo."""
    pezzi, inizio = [], 0
    for a, b, _ in _separatori(testo):
        pezzi.append((inizio, a))
        inizio = b
    pezzi.append((inizio, len(testo)))
    pezzi = [(a, b) for a, b in pezzi if testo[a:b].strip()]
    return pezzi if posizioni else [testo[a:b] for a, b in pezzi]


@_ricorda()
def _senza_continuazioni(testo: str) -> str:
    """Il testo senza le coppie barra rovesciata + a capo fuori dagli apici: per bash la riga continua, e
    `ls \\` + a capo + `-la` è `ls -la`. Fra apici la coppia resta, come in bash."""
    out, i, n, q = [], 0, len(testo), None
    while i < n:
        c = testo[i]
        if q == "'":
            q = None if c == "'" else q
        elif c == "\\" and i + 1 < n:
            if testo[i + 1] != "\n":
                out.append(testo[i:i + 2])
            i += 2
            continue
        elif q == '"':
            q = None if c == '"' else q
        elif c in "'\"":
            q = c
        out.append(c)
        i += 1
    return "".join(out)


@_ricorda(lambda r: [list(s) for s in r])
def segmenti_parole(cmd: str):
    """Segmenti come liste di parole, rispettando le virgolette.

    Un pattern di grep o uno script sed che contiene `|` o spazi non spezza il
    comando, e `2>&1`, `>&2`, `&>f` restano una parola. I comandi semplici li dà
    `comandi_semplici`; dentro ognuno `(` e `)` aprono un segmento, così `$(rm x)` e
    `(cd a; rm b)` danno il loro. Se le virgolette non tornano, ricade su uno split semplice.
    """
    try:
        segmenti = []
        for pezzo in comandi_semplici(togli_commenti(cmd)):
            corrente = []
            for tok in parole(_senza_continuazioni(pezzo), "()"):
                if tok and set(tok) <= set("()"):
                    if corrente:
                        segmenti.append(corrente)
                    corrente = []
                else:
                    corrente.append(tok)
            if corrente:
                segmenti.append(corrente)
        return segmenti
    except ValueError:
        def parole_o_spazi(seg):
            try:
                return parole(seg)  # come shlex.split
            except ValueError:
                return seg.split()
        return [parole_o_spazi(seg) for seg in re.split(r"[|;&\n]+", togli_commenti(cmd))]


_ASSEGNAZIONE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
# Parole che stanno davanti al programma senza esserlo.
_DAVANTI = frozenset("! { } then do else elif if while until time fi done esac".split())
# Intestazioni che non eseguono niente: `for x in a b`, `case $x in`.
_INTESTAZIONI = frozenset("for case select".split())
# Wrapper che eseguono il comando che segue; le loro opzioni si saltano. timeout ha anche la durata
# (`timeout 30 rm`, `timeout -s KILL 5s cat .env`: review del 7/11/2026, finding 2).
# Su Windows `wsl` lancia nel Linux il comando che segue, anche dopo -e, --exec o `--` (`wsl rm -rf ~/x`:
# revisione del 10/11/2026, HK-5).
# 23/12/2026 (GU-10): i precomandi di zsh (noglob, nocorrect), coproc, arch, busybox e gli altri che lanciano il
# programma scritto dopo. `noglob rm -rf ~/x` dava il programma `noglob`, e nessuna guardia vedeva rm.
_WRAPPER = frozenset("command builtin exec nohup nice env sudo doas caffeinate timeout wsl noglob nocorrect coproc arch "
                     "setsid stdbuf ionice chrt taskset busybox toybox".split())
# Quelli che dopo le opzioni vogliono un valore prima del programma: `chrt 10 rm`, `taskset 0x1 rm`.
_WRAPPER_CON_NUMERO = re.compile(r"^(?:0x)?[0-9a-fA-F,-]*\d[0-9a-fA-F,-]*$")
_TIMEOUT_CON_VALORE = frozenset(("-s", "--signal", "-k", "--kill-after"))
# Le opzioni dei wrapper che prendono un valore: lettere corte e forme lunghe col valore staccato. Senza,
# `sudo -u root rm` dava il programma `root` e `env -u X gh` dava `X` (review del 9/11/2026, #5097).
_WRAPPER_CON_VALORE = {
    "sudo": ("ugChDprtTU", frozenset(("--user", "--group", "--host", "--prompt", "--role", "--type", "--chdir",
                                      "--other-user", "--close-from", "--command-timeout"))),
    "doas": ("uC", frozenset()),
    "env": ("uCPS", frozenset(("--unset", "--chdir", "--split-string"))),
    "exec": ("a", frozenset()),
    "nice": ("n", frozenset(("--adjustment",))),
    "timeout": ("sk", _TIMEOUT_CON_VALORE),
    "wsl": ("du", frozenset(("--distribution", "--user", "--cd", "--shell-type"))),
    "stdbuf": ("ioe", frozenset(("--input", "--output", "--error"))),
    "ionice": ("cnpPu", frozenset(("--class", "--classdata"))),
    "chrt": ("TPD", frozenset(("--sched-runtime", "--sched-period", "--sched-deadline"))),
}
# Programmi che lanciano il comando scritto nei loro argomenti: find con -exec e i lanciatori di pacchetti.
# Il programma esterno resta nell'elenco, e quello dentro si aggiunge (#5097).
_FIND_ESEGUE = frozenset(("-exec", "-execdir", "-ok", "-okdir"))
_LANCIATORI = frozenset(("npx", "pnpx", "bunx"))
_LANCIATORI_CON_VALORE = frozenset(("-p", "--package", "--cache", "--userconfig"))
_DURATA = re.compile(r"^\d+(?:\.\d+)?[smhd]?$")
SHELL = frozenset("sh bash zsh dash ksh fish".split())
# Un gruppo di opzioni corte che contiene c: `-c`, `-lc`, `-ec`, `-xc` (finding 2).
_GRUPPO_C = re.compile(r"^-[a-zA-Z]*c[a-zA-Z]*$")
_SHELL_CON_VALORE = frozenset(("-o", "+o", "-O", "+O", "--rcfile", "--init-file"))
# Le opzioni di xargs che prendono un valore staccato.
_XARGS_CON_VALORE = frozenset(("-I", "-n", "-P", "-L", "-l", "-d", "-E", "-e", "-s", "-a", "--max-args",
                               "--max-procs", "--max-lines", "--delimiter", "--eof", "--max-chars",
                               "--arg-file", "--replace"))


_DISCO_SENZA_MAIUSCOLE = sys.platform in ("darwin", "win32")
# Il flag per le regex che cercano il nome di un programma nel testo del comando (`\bgit\b`, `\bfind\b`):
# dove il disco ignora le maiuscole `Git` e `FIND` sono gli stessi programmi (HK-1b).
RE_NOMI = re.IGNORECASE if _DISCO_SENZA_MAIUSCOLE else 0


def _nome(parola: str) -> str:
    """Il nome del programma senza cartella. Su Windows `rm.exe` è lo stesso programma di `rm`: il
    suffisso si toglie, o ogni confronto col nome lo manca (revisione del 10/11/2026, HK-1). Su Windows
    e su macOS il disco ignora le maiuscole: `RM` e `Git` fanno partire `rm` e `git`, quindi il nome si
    legge in minuscolo (HK-1b). Su Linux `RM` è un altro file e resta com'è."""
    nome = os.path.basename(parola.lstrip("\\"))
    if len(nome) > 4 and nome[-4:].lower() == ".exe":
        nome = nome[:-4]
    return nome.lower() if _DISCO_SENZA_MAIUSCOLE else nome


def _salto(tok: str, corti: str, lunghi=frozenset()) -> int:
    """Quante parole occupa l'opzione `tok`: 2 se prende il valore dalla parola dopo, altrimenti 1.

    Un gruppo corto si legge come getopt: la prima lettera che vuole un valore prende il resto del
    gruppo, o la parola dopo se è l'ultima (`-Eu root`, `-euo pipefail`). Le lunghe di `lunghi` col
    valore staccato occupano due parole, con `=` una (review del 9/11/2026, #5097)."""
    if tok.startswith("--"):
        return 2 if tok in lunghi else 1
    lettere = tok[1:]
    for k, ch in enumerate(lettere):
        if ch in corti:
            return 2 if k == len(lettere) - 1 else 1
    return 1


def codice_shell(args):
    """Il testo che una shell esegue con -c, anche dentro un gruppo (`bash -lc 'x'`), o None.

    Il testo è il primo argomento che non è un'opzione dopo il gruppo. Prima contava solo la parola
    identica a `-c`, e `bash -lc 'rm -rf ~/x'` non si leggeva. Se il gruppo non c'è prima del primo
    argomento libero (lo script), vale ancora la vecchia lettura: un `-c` ovunque, con la parola dopo.
    `o` e `O` prendono un valore anche dentro un gruppo: `bash -euo pipefail -lc 'x'` (#5097)."""
    j = 0
    while j < len(args):
        a = args[j]
        if a == "--" or not a.startswith(("-", "+")):
            break
        if _GRUPPO_C.match(a):
            # i valori di o e O del gruppo vengono dopo, prima del testo: `-ceuo pipefail 'x'`
            k = j + 1 + sum(ch in "oO" for ch in a[1:])
            for b in args[k:]:
                if not b.startswith(("-", "+")):
                    return b
            return None
        j += _salto(a, "oO", _SHELL_CON_VALORE)
    if "-c" in args and args.index("-c") + 1 < len(args):
        return args[args.index("-c") + 1]
    return None


def xargs_resto(args):
    """Gli argomenti di xargs dal programma che lancia in poi."""
    i = 0
    while i < len(args) and args[i].startswith("-") and args[i] != "--":
        i += 2 if args[i] in _XARGS_CON_VALORE else 1
    if i < len(args) and args[i] == "--":
        i += 1
    return args[i:]


# 21/11/2026 (#6259, rilievo S9 della revisione del 20/11): i comandi che git e osascript eseguono dai loro
# argomenti. `git -c alias.x='!rm -rf ~/Documents' x`, `git rebase -x 'rm -rf x'`, `git bisect run`,
# `git submodule foreach` e `osascript -e 'do shell script "rm -rf x"'` passavano: nessuna guardia leggeva il
# testo come un comando.
_GIT_GLOBALI_CON_VALORE = frozenset(("-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path",
                                     "--config-env", "--super-prefix"))
_DO_SHELL_SCRIPT = re.compile(r"""do\s+shell\s+script\s+(?:"((?:\\.|[^"\\])*)"|'([^']*)')""", re.IGNORECASE)


def _comandi_dentro_git(args) -> list:
    """I testi che un `git …` passa a una shell."""
    testi, i = [], 0
    while i < len(args) and args[i].startswith("-"):
        a = args[i]
        valore = None
        if a == "-c" and i + 1 < len(args):
            valore = args[i + 1]
        elif a.startswith("-c") and len(a) > 2 and not a.startswith("--"):
            valore = a[2:]
        if valore and "=" in valore:
            chiave, corpo = valore.split("=", 1)
            if chiave.lower().startswith("alias.") and corpo.lstrip().startswith("!"):
                testi.append(corpo.lstrip()[1:])
        i += 2 if a in _GIT_GLOBALI_CON_VALORE else 1
    if i >= len(args):
        return testi
    sotto, resto = args[i], args[i + 1:]
    if sotto == "rebase":
        for k, a in enumerate(resto):
            if a in ("-x", "--exec") and k + 1 < len(resto):
                testi.append(resto[k + 1])
            elif a.startswith("--exec="):
                testi.append(a.split("=", 1)[1])
            elif a.startswith("-x") and len(a) > 2 and not a.startswith("--"):
                testi.append(a[2:])
    elif sotto == "bisect" and resto[:1] == ["run"] and len(resto) > 1:
        testi.append(" ".join(shlex.quote(x) for x in resto[1:]))
    elif sotto == "submodule" and "foreach" in resto:
        dopo = [x for x in resto[resto.index("foreach") + 1:] if x not in ("--recursive", "-q", "--quiet")]
        if dopo:
            testi.append(" ".join(dopo))
    return testi


def _comandi_dentro_osascript(args) -> list:
    testi = []
    for a in args:
        for m in _DO_SHELL_SCRIPT.finditer(a):
            corpo = m.group(1) if m.group(1) is not None else m.group(2)
            testi.append(re.sub(r"\\(.)", r"\1", corpo))
    return testi


_SCRIPT_CON_VALORE = ("tTBIOEmo", frozenset(("--log-io", "--log-in", "--log-out", "--log-timing", "--timing", "--echo",
                                             "--logging-format", "--output-limit")))
_WATCH_CON_VALORE = ("nq", frozenset(("--interval", "--equexit")))


def _comandi_lanciati(prog, args) -> list:
    """I testi che `watch` e `script` passano a una shell (23/12/2026, GU-10): `watch -n 5 rm -rf x`,
    `script -c 'rm -rf x' log` di Linux, `script -q log rm -rf x` del Mac."""
    corti, lunghi = _WATCH_CON_VALORE if prog == "watch" else _SCRIPT_CON_VALORE
    i, testi = 0, []
    while i < len(args) and args[i].startswith("-") and args[i] != "--":
        a = args[i]
        if prog == "script":
            if a.startswith("--command="):
                testi.append(a.split("=", 1)[1])
            elif (a == "--command" or re.match(r"^-[a-zA-Z]*c$", a)) and i + 1 < len(args):
                testi.append(args[i + 1])
                i += 2
                continue
        i += _salto(a, corti, lunghi)
    if args[i:i + 1] == ["--"]:
        i += 1
    if prog == "watch":
        return [" ".join(args[i:])] if args[i:] else []
    # sul Mac il primo argomento libero è il file, il resto è il comando
    return testi or ([" ".join(shlex.quote(x) for x in args[i + 1:])] if args[i + 1:] else [])


def programmi(cmd: str, profondita: int = 0):
    """Lista di (programma, argomenti) per ogni comando semplice di `cmd`."""
    return [(_nome(t), a) for t, a in comandi(cmd, profondita)]


@_ricorda(lambda r: [(t, list(a)) for t, a in r])
def comandi(cmd: str, profondita: int = 0):
    """Come programmi(), ma col programma scritto come nel comando (path compreso). Il risultato si ricorda
    (#6363): block-dangerous lo chiedeva 24 volte per lo stesso comando, 2 secondi su 90.000 caratteri."""
    out = []
    for toks in segmenti_parole(testo_shell(cmd)):
        i = 0
        while i < len(toks):
            t = toks[i]
            if t in _DAVANTI or _ASSEGNAZIONE.match(t):
                i += 1
            elif _REDIREZIONE.match(t):
                # redirezione in testa (`<file`, `2>`, `>&2`, `&>f`, `$(<file)`): non è un programma
                i += redirezione(toks, i)[0]
            elif _nome(t) in _WRAPPER:
                involucro = _nome(t)
                corti, lunghi = _WRAPPER_CON_VALORE.get(involucro, ("", frozenset()))
                i += 1
                while i < len(toks) and (toks[i].startswith("-") or _ASSEGNAZIONE.match(toks[i])
                                         or _REDIREZIONE.match(toks[i])):
                    if toks[i] == "--":
                        i += 1
                        break
                    if _REDIREZIONE.match(toks[i]):
                        i += redirezione(toks, i)[0]  # `sudo 2>&1 rm`, `exec 3>&1`
                        continue
                    passo = _salto(toks[i], corti, lunghi) if toks[i].startswith("-") else 1
                    if involucro == "arch" and toks[i] in ("-arch", "-e", "-d"):
                        passo = 2  # `arch -arch arm64 rm`: le opzioni di arch sono parole, non gruppi di lettere
                    if involucro == "env" and toks[i] in ("-S", "--split-string") and i + 1 < len(toks) \
                            and profondita < 3:
                        out += comandi(toks[i + 1], profondita + 1)  # `env -S 'gh x'`: la stringa è il comando
                    i += passo
                if involucro == "timeout" and i < len(toks) and _DURATA.match(toks[i]):
                    i += 1
                if involucro in ("chrt", "taskset") and i < len(toks) and _WRAPPER_CON_NUMERO.match(toks[i]):
                    i += 1
            else:
                break
        if i >= len(toks) or toks[i] in _INTESTAZIONI:
            continue
        prog, args = _nome(toks[i]), toks[i + 1:]
        out.append((toks[i], args))
        if profondita < 3:
            codice = codice_shell(args) if prog in SHELL else None
            if codice is not None:
                out += comandi(codice, profondita + 1)
            elif prog == "eval" and args:
                out += comandi(" ".join(args), profondita + 1)
            elif prog == "xargs":
                # `xargs -I{} sh -c 'rm -rf {}'`: il testo della shell gira per ogni riga (finding 2).
                resto = xargs_resto(args)
                if resto and _nome(resto[0]) in SHELL:
                    out += comandi(" ".join(shlex.quote(x) for x in resto), profondita + 1)
            elif prog == "trap" and args and not args[0].startswith("-"):
                out += comandi(args[0], profondita + 1)  # il corpo gira all'uscita o al segnale
            elif prog in ("watch", "script"):
                for testo in _comandi_lanciati(prog, args):
                    out += comandi(testo, profondita + 1)
            elif prog == "git":
                for testo in _comandi_dentro_git(args):
                    out += comandi(testo, profondita + 1)
            elif prog == "osascript":
                for testo in _comandi_dentro_osascript(args):
                    out += comandi(testo, profondita + 1)
            elif prog == "find":
                # `find . -exec gh repo delete {} \;`: le parole fino a `;` o `+` sono un comando (#5097)
                # Il corpo si ferma anche al -exec dopo (#6363): con `find . -exec ` ripetuto ogni -exec rileggeva
                # tutti quelli dopo, a ogni livello, e 1.300 caratteri tenevano block-dangerous oltre 100 secondi.
                # Il -exec dopo ha il suo corpo, letto qui allo stesso livello: i programmi sono gli stessi.
                for k, a in enumerate(args):
                    if a in _FIND_ESEGUE:
                        corpo = []
                        for b in args[k + 1:]:
                            if b in (";", "+") or b in _FIND_ESEGUE:
                                break
                            corpo.append(b)
                        if corpo:
                            out += comandi(" ".join(shlex.quote(x) for x in corpo), profondita + 1)
            elif prog in _LANCIATORI:
                # `npx -y gh x`: il pacchetto è il programma; `npx -c 'x'` esegue il testo come shell (#5097)
                k = 0
                while k < len(args) and args[k].startswith("-"):
                    if args[k] in ("-c", "--call") and k + 1 < len(args):
                        out += comandi(args[k + 1], profondita + 1)
                        k = len(args)
                        break
                    if args[k] == "--":
                        k += 1
                        break
                    k += 2 if args[k] in _LANCIATORI_CON_VALORE else 1
                if k < len(args):
                    out += comandi(" ".join(shlex.quote(x) for x in args[k:]), profondita + 1)
    return out


def _ricorsivo(args) -> bool:
    return any(a == "--recursive" or (a.startswith("-") and not a.startswith("--") and "r" in a.lower()) for a in args)


# Una redirezione come parola intera, ora che `2>&1`, `>&2` e `&>f` arrivano interi (#5122): `>f`, `2>>f`,
# `&>f`, `>|f`, `>&2`, `<f`, `<&3`, `<<EOF`, `<<<x`, `<>f`. Il gruppo 1 è l'operatore, il gruppo 2 il bersaglio,
# vuoto se staccato.
_REDIREZIONE = re.compile(r"^(?:\d*|&)(>\||>&|>>|>|<<<|<<-?|<>|<&|<)(.*)$", re.DOTALL)
_DESCRITTORE = re.compile(r"^(?:\d+-?|-)$")


def redirezione(toks, i):
    """(parole che occupa, file scritto o None) per la redirezione in `toks[i]`, None se non lo è.

    Scrivono un file `>`, `>>`, `>|`, `&>`, `&>>` e `>&` con un bersaglio che non è un descrittore
    (`>&f` vale `&>f`). `2>&1`, `>&2`, `>&-` copiano o chiudono un descrittore e non scrivono niente;
    le letture (`<`, `<&`, `<<`, `<<<`, `<>`) nemmeno. Un operatore staccato prende la parola dopo."""
    m = _REDIREZIONE.match(toks[i])
    if not m:
        return None
    op, bersaglio, passo = m.group(1), m.group(2), 1
    if not bersaglio and i + 1 < len(toks):
        bersaglio, passo = toks[i + 1], 2
    scrive = op in (">", ">>", ">|") or (op == ">&" and not _DESCRITTORE.match(bersaglio))
    return passo, (bersaglio if scrive and bersaglio else None)


_FINE_PAROLA = frozenset(" \t\r\n;&|<>()")


def parola_shell(seg, i):
    """(parola, indice dopo) dalla posizione i: pezzi senza virgolette, '...' letterale e "..." con le
    regole di bash, anche concatenati (`"$HOME"/.claude/x`). Le variabili restano scritte."""
    parti, n = [], len(seg)
    while i < n and seg[i] not in _FINE_PAROLA:
        c = seg[i]
        if c == "'":
            j = seg.find("'", i + 1)
            j = n if j < 0 else j
            parti.append(seg[i + 1:j])
            i = j + 1
        elif c == '"':
            i += 1
            while i < n and seg[i] != '"':
                if seg[i] == "\\" and i + 1 < n and seg[i + 1] in '$`"\\\n':
                    parti.append(seg[i + 1])
                    i += 2
                    continue
                parti.append(seg[i])
                i += 1
            i += 1
        elif c == "\\" and i + 1 < n:
            parti.append(seg[i + 1])
            i += 2
        else:
            parti.append(c)
            i += 1
    return "".join(parti), i


def _redirezioni_tratti(seg):
    """[(tipo, bersaglio, inizio, fine)] di ogni redirezione del testo, letta carattere per carattere fuori
    dalle virgolette: anche attaccata alla parola (`x>>f`), dove shlex vede una parola sola (review del
    10/11/2026, #5261). Il tipo è "scrive" (`>`, `>>`, `>|`, `&>`, `N>`, `<>`, e `>&parola` se la parola non
    è un descrittore), "legge" (`<`) o "processo" (`>(...)`, `<(...)`, senza bersaglio). Heredoc, here-string
    e copie di descrittori (`2>&1`, `>&-`, `<&3`) occupano il loro tratto col tipo None."""
    out, i, n, q = [], 0, len(seg), None
    while i < n:
        c = seg[i]
        if q == "'":
            q = None if c == "'" else q
            i += 1
            continue
        if c == "\\" and i + 1 < n:
            i += 2
            continue
        if q == '"':
            q = None if c == '"' else q
            i += 1
            continue
        if c in "'\"":
            q = c
            i += 1
            continue
        if c not in "<>":
            i += 1
            continue
        # Il descrittore davanti (`2>`, `1<>`) o la `&` di `&>` fanno parte della redirezione, se sono una
        # parola a sé: in `x2>f` il 2 è testo.
        inizio = i
        while inizio > 0 and seg[inizio - 1].isdigit():
            inizio -= 1
        if inizio < i and inizio > 0 and seg[inizio - 1] not in " \t\r\n;&|()":
            inizio = i
        if inizio == i and c == ">" and seg[i - 1:i] == "&" and i >= 1:
            inizio = i - 1
        if seg[i + 1:i + 2] == "(":
            out.append(("processo", "", inizio, i + 2))
            i += 2
            continue
        tipo = "scrive"
        if c == "<":
            if seg[i:i + 3] == "<<<":
                tipo, i = None, i + 3
            elif seg[i:i + 2] == "<<":
                tipo, i = None, i + (3 if seg[i + 2:i + 3] == "-" else 2)
            elif seg[i:i + 2] == "<>":
                i += 2
            elif seg[i:i + 2] == "<&":
                tipo, i = None, i + 2
            else:
                tipo, i = "legge", i + 1
        else:
            i += 1
            if seg[i:i + 1] in (">", "|"):
                i += 1
            elif seg[i:i + 1] == "&":
                i += 1
                tipo = "copia"
        while i < n and seg[i] in " \t":
            i += 1
        parola, i = parola_shell(seg, i)
        if tipo == "copia":
            tipo = None if _DESCRITTORE.match(parola) else "scrive"
        out.append((tipo, parola, inizio, i))
    return out


def redirezioni(seg):
    """[(tipo, bersaglio)] delle redirezioni che toccano un file o un processo: vedi `_redirezioni_tratti`.
    Il bersaglio di uno "scrive" o di un "legge" è vuoto se dopo l'operatore non c'è una parola."""
    return [(t, b) for t, b, _, _ in _redirezioni_tratti(seg) if t]


def redirezioni_che_coprono(seg):
    """[(operatore, bersaglio)] delle redirezioni che riscrivono un file da capo: `>`, `>|`, `&>`, non `>>` né `<>`."""
    out = []
    for tipo, bersaglio, a, b in _redirezioni_tratti(seg):
        if tipo == "scrive" and bersaglio and not re.match(r"(?:\d*|&)(?:>>|<>)", seg[a:b]):
            out.append((seg[a:b], bersaglio))
    return out


def _senza_tratti_redirezione(seg):
    """Il testo con uno spazio al posto di ogni redirezione: restano il programma e i suoi argomenti."""
    out, da = [], 0
    for _, _, a, b in _redirezioni_tratti(seg):
        out.append(seg[da:a])
        out.append(" ")
        da = b
    out.append(seg[da:])
    return "".join(out)


# --- Variabili del comando (19/10/2026) ---
# `SP=/private/tmp/x; python3 $SP/hook.py`: la variabile assegnata nel comando stesso si
# espande, poi quella dell'ambiente. Le stesse regole di block-dangerous.py, copiate qui
# perché questo file non carica block-dangerous.py.
_VAR_RE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(:?[-=])([^}]*)\}|\$\{([A-Za-z_][A-Za-z0-9_]*)\}|\$([A-Za-z_][A-Za-z0-9_]*)")
_ASSEGNAZIONE_CMD_RE = re.compile(r"""(?:^|(?<=[\s;&|(]))([A-Za-z_][A-Za-z0-9_]*)=("([^"]*)"|'([^']*)'|[^\s;&|()]*)""")


def _assegnazioni(command: str) -> dict:
    """Le variabili assegnate nel comando, in ordine (vince l'ultima), col valore grezzo."""
    out = {}
    for m in _ASSEGNAZIONE_CMD_RE.finditer(command):
        grezzo = m.group(3) if m.group(3) is not None else (m.group(4) if m.group(4) is not None else m.group(2))
        out[m.group(1)] = grezzo
    return out


def _espandi_variabili(t: str, assegnate: dict):
    """Espande le variabili: prima quelle assegnate nel comando, poi l'ambiente. None se resta
    qualcosa che non si risolve (`$(...)`, backtick, variabile non definita)."""
    def rep(m):
        name = m.group(1) or m.group(4) or m.group(5)
        if name in assegnate:
            val = os.path.expanduser(assegnate[name]) if assegnate[name].startswith("~") else assegnate[name]
        else:
            val = os.path.expanduser("~") if name == "HOME" else os.environ.get(name)
        if m.group(1):
            if val is None or (val == "" and m.group(2).startswith(":")):
                return m.group(3)
            return val
        return val if val is not None else m.group(0)
    for _ in range(3):  # il default può contenere a sua volta una variabile (${X:-$HOME/..})
        t2 = _VAR_RE.sub(rep, t)
        if t2 == t:
            break
        t = t2
    if "$" in t or "`" in t:
        return None
    return t


# --- Ramo memoria e handoff del dispatcher ---
# Claude Code chiede conferma a ogni scrittura via shell sotto ~/.claude, anche per
# salvare un handoff o una memoria. Il ramo approva da solo SOLO questi comandi:
#   - ogni percorso ~/.claude nominato sta in data/handoffs/ o in projects/<p>/memory/;
#   - ogni redirezione, in scrittura e in lettura, punta lì o a /dev/null. Le redirezioni si leggono
#     dal testo, carattere per carattere: `x>>file` e `1<>file` scrivono come `x >> file`;
#   - ogni file che un programma legge o scrive sta lì: anche le sorgenti di cp, mv e cat, perché
#     `mv ~/.ssh <zona>` distrugge la sorgente e `cat ~/.netrc > <zona>` la copia;
#   - i programmi sono di una lista breve, senza rete, senza cancellazioni, senza shell, scritti come
#     prima parola (niente sudo, env, `!`) e con le sole opzioni di un elenco chiuso;
#   - un `cd` vale solo se la shell lo applica di sicuro: seguito da `&&`, fuori da subshell, gruppi,
#     pipe e background;
#   - nel testo eseguito non compaiono settings, hooks, unlock, CLAUDE.md, credenziali,
#     variabili (tranne HOME), sostituzioni $( ) o percorsi con `..`.
# Settings, hook e file di unlock restano fuori per costruzione: un comando che li nomina,
# anche spezzato dalle virgolette, non riceve mai l'allow e passa dal flusso normale.
# Un allow salta ogni altro controllo, classificatore compreso: nel dubbio il ramo non approva, e il
# comando torna al flusso normale dei permessi (review del 10/11/2026, #5261).
_PROG_MEMORIA = frozenset(
    "mkdir cat printf echo tee cp mv touch ls head tail wc grep sort diff date test [ true cd stat "
    "find basename dirname".split())
# Programmi che non aprono i file che nominano: stampano, calcolano o guardano solo se un file c'è.
_SENZA_FILE_MEMORIA = frozenset("printf echo date test [ true basename dirname".split())
# Elenco chiuso delle opzioni corte, per programma: (lettere ammesse, lettere che prendono un valore). Ogni
# altra opzione, e ogni opzione lunga fuori da _LUNGHE_MEMORIA, toglie l'allow: `sort -o`, `cp -t`,
# `diff --from-file=` scrivono o leggono un file che gli argomenti liberi non mostrano (#5261).
_OPZIONI_MEMORIA = {
    "mkdir": ("pvm", "m"), "cat": ("nbsvetA", ""), "tee": ("ai", ""), "cp": ("pfvnRra", ""),
    "mv": ("fvn", ""), "touch": ("acm", ""), "ls": ("laAhtr1dFGSRp", ""), "head": ("ncq", "nc"),
    "tail": ("ncq", "nc"), "wc": ("lwcm", ""), "sort": ("rnufbdkt", "kt"),
    "grep": ("rRnlLicvHhowEFqsxeABCmf", "eABCmf"), "diff": ("uqrNwbBiU", "U"), "stat": ("fcLx", "fc"),
}
_LUNGHE_MEMORIA = {"grep": ("--include=", "--exclude=", "--exclude-dir=", "--color=")}
_PAROLE_VIETATE = re.compile(
    r"settings|hooks|unlock|\.claude\.json|claude(\.local)?\.md|credential|secret|token|personale",
    re.IGNORECASE)
# La cartella sopra /.claude ha al massimo 255 caratteri: senza tetto ogni barra ripercorreva il resto del token,
# 5,5 secondi su 'a/' * 20000 (secondo giro della revisione, 6/12/2026; caso R16 di tests/test_guardie_minori.py).
_MENZIONE_MEMORIA = re.compile(r"(~|\$HOME|\$\{HOME\}|/[^\s;&|()<>/]{0,255}(?:/[^\s;&|()<>/]{0,255}){0,40}?)/\.claude(?![\w.-])(/[^\s;&|()<>]*)?")


def _menzioni_memoria(piatto: str):
    """I path della config nominati nel comando, assoluti. Una config di CLAUDE_CONFIG_DIR che non si chiama
    .claude conta se è scritta per intero (secondo giro della revisione, 6/12/2026)."""
    trovati = []
    for m in _MENZIONE_MEMORIA.finditer(piatto):
        sopra = _assoluto(m.group(1), "/") if m.group(1).startswith("/") else os.path.expanduser("~")
        trovati.append(None if sopra is None else os.path.join(sopra, ".claude") + (m.group(2) or ""))
    config = os.path.normpath(str(_rd.radice_orsa()))
    if os.path.basename(config) != ".claude":
        for m in re.finditer(_config_scritta(config) + r"(?![\w.-])(/[^\s;&|()<>]*)?", piatto, _CASO):
            trovati.append(config + (m.group(1) or ""))
    return trovati


# Su Windows la config arriva da CLAUDE_CONFIG_DIR con le \, e il comando la scrive con le /
# (C:/Users/...): le due forme valgono uguali, e le lettere maiuscole non contano (gate su windows-latest, 6/12/2026).
_CASO = re.IGNORECASE if os.name == "nt" else 0


def _config_scritta(config: str) -> str:
    """La regex della config scritta per intero, con / o \\ fra le cartelle."""
    return r"[\\/]".join(re.escape(p) for p in re.split(r"[\\/]", config))


def _parti_zona(q: str, radice: str):
    return os.path.relpath(q, radice).split(os.sep)


def _zona(p: str) -> bool:
    """True se il path (assoluto) sta in data/handoffs/ o in projects/<p>/memory/ della config in uso
    (CLAUDE_CONFIG_DIR o ~/.claude: revisione del 4/12/2026, rilievo n. 35). Vale sia sul path scritto sia
    su quello reale: un link simbolico non porta fuori."""
    claude = os.path.normpath(str(_rd.radice_orsa()))

    def dentro(q: str, radice: str) -> bool:
        parti = _parti_zona(q, radice)
        if parti[:2] == ["data", "handoffs"]:
            return True
        return len(parti) >= 3 and parti[0] == "projects" and parti[1] not in ("", ".", "..") and parti[2] == "memory"

    return dentro(os.path.normpath(p), claude) and dentro(os.path.realpath(p), os.path.realpath(claude))


def _radice_zona(p: str) -> bool:
    """True per la cartella della zona stessa (data/handoffs o projects/<p>/memory): spostarla la svuota."""
    config = str(_rd.radice_orsa())
    for q, radice in ((os.path.normpath(p), os.path.normpath(config)), (os.path.realpath(p), os.path.realpath(config))):
        parti = _parti_zona(q, radice)
        if parti == ["data", "handoffs"] or (len(parti) == 3 and parti[0] == "projects" and parti[2] == "memory"):
            return True
    return False


def _assoluto(parola: str, cwd: str):
    home = os.path.expanduser("~")
    t = parola.replace("${HOME}", home).replace("$HOME", home)
    t = os.path.expanduser(t)
    if not os.path.isabs(t):
        if not cwd:
            return None
        t = os.path.join(cwd, t)
    return os.path.normpath(t)


def _senza_redirezioni(toks):
    """(parole senza le redirezioni, bersagli delle redirezioni in scrittura)."""
    parole, bersagli, i = [], [], 0
    while i < len(toks):
        r = redirezione(toks, i)
        if r:
            if r[1]:
                bersagli.append(r[1])
            i += r[0]
            continue
        parole.append(toks[i])
        i += 1
    return parole, bersagli


def _percorsi_memoria(prog: str, args):
    """I file che il programma apre, letti dagli argomenti: tutti devono stare nella zona. None se il
    comando ha un'opzione fuori dall'elenco chiuso di _OPZIONI_MEMORIA: il ramo non approva."""
    if prog in _SENZA_FILE_MEMORIA:
        return []
    if prog == "find":
        # Prima i punti di partenza, poi l'espressione: `find -H dir` e `find -L dir` restano fuori.
        partenze = []
        for x in args:
            if x.startswith("-") or x in ("(", "!"):
                break
            partenze.append(x)
        return partenze or None
    ammesse, con_valore = _OPZIONI_MEMORIA.get(prog, ("", ""))
    liberi, i, solo_file, schema = [], 0, False, prog == "grep"
    while i < len(args):
        x = args[i]
        i += 1
        if solo_file or not x.startswith("-") or x == "-":
            liberi.append(x)
        elif x == "--":
            solo_file = True
        elif x.startswith("--"):
            if not x.startswith(_LUNGHE_MEMORIA.get(prog, ())) or not _LUNGHE_MEMORIA.get(prog):
                return None
        elif prog in ("head", "tail") and re.match(r"^-\d+$", x):
            continue
        else:
            # Un gruppo di opzioni corte: `-rne schema`, `-nf file`, `-A3`. Dopo una lettera con valore
            # il resto del gruppo, o la parola dopo, è il valore.
            for j, lettera in enumerate(x[1:], 1):
                if lettera not in ammesse:
                    return None
                if lettera in con_valore:
                    valore = x[j + 1:]
                    if not valore:
                        if i >= len(args):
                            return None
                        valore = args[i]
                        i += 1
                    if prog == "grep" and lettera in "ef":
                        schema = False
                        if lettera == "f":
                            liberi.append(valore)
                    break
    if schema and liberi:
        liberi = liberi[1:]  # il primo argomento di grep è il pattern
    return liberi


def _tilde_strana(parola: str) -> bool:
    """True per `~-`, `~+`, `~nome`: la shell li espande in una cartella che qui non si conosce."""
    return parola.startswith("~") and parola != "~" and not parola.startswith("~/")


def _cd_applicato(testo: str, pezzi, k: int) -> bool:
    """True se il `cd` del pezzo k vale di sicuro per i comandi dopo: lo segue `&&`, non sta in una pipe,
    e il comando non ha subshell, gruppi, `;`, `||` o `&` in mezzo, dove un cd fallito o isolato lascia la
    shell nella cartella di prima."""
    if "(" in testo or ")" in testo or re.search(r"(^|[\s;&|])[{}]($|[\s;&|])", testo):
        return False
    seps = _separatori(testo)
    for a, b, tipo in seps:
        if tipo not in ("&&", "|") and testo[b:].strip():
            return False
    inizio, fine = pezzi[k]
    prima = [t for a, b, t in seps if b <= inizio]
    dopo = [t for a, b, t in seps if a >= fine]
    if prima and prima[-1] != "&&":
        return False
    return not dopo or dopo[0] == "&&"


def ammesso_ramo_memoria(cmd: str, cwd: str = "") -> bool:
    testo = testo_shell(cmd)
    if any(x in testo for x in ("$(", "`", "<(", ">(", "..")):
        return False
    piatto = re.sub(r"[\"'\\]", "", testo)
    if _PAROLE_VIETATE.search(piatto):
        return False
    if re.search(r"\$(?!HOME\b|\{HOME\})", piatto):
        return False
    # Le graffe si espandono dopo: `tee {a.md,/fuori}` scrive due file e qui se ne leggerebbe uno.
    if "{" in piatto.replace("${HOME}", "") or "}" in piatto.replace("${HOME}", ""):
        return False
    menzioni = _menzioni_memoria(piatto)
    if not menzioni:
        return False
    for percorso in menzioni:
        # La cartella nominata deve essere la config in uso: ~/.claude, o CLAUDE_CONFIG_DIR scritta per intero.
        if percorso is None or not _zona(percorso):
            return False
    testo = togli_commenti(testo)
    corrente = cwd
    pezzi = comandi_semplici(testo, posizioni=True)
    for k, (da, a) in enumerate(pezzi):
        pezzo = testo[da:a]
        # Ogni redirezione punta nella zona (o a /dev/null): chi scrive fuori non riceve l'allow, e
        # nemmeno chi porta dentro la zona un file letto da fuori.
        for tipo, bersaglio in redirezioni(pezzo):
            if tipo == "processo":
                return False
            if bersaglio == "/dev/null":
                continue
            p = _assoluto(bersaglio, corrente) if bersaglio and not _tilde_strana(bersaglio) else None
            if p is None or not _zona(p):
                return False
        for toks in segmenti_parole(_senza_tratti_redirezione(pezzo)):
            # La tilde vale solo in testa (`~/x`): `~-`, `~+`, `~nome` e `a:~/x` portano altrove.
            if any(_tilde_strana(t) for t in toks):
                return False
            trovati = programmi(" ".join(shlex.quote(t) for t in toks)) if toks else []
            if len(trovati) != 1:
                return False
            prog, args = trovati[0]
            # Il programma è la prima parola, scritta col suo nome: niente `!`, `sudo`, `env -C`,
            # `CDPATH=x cd`, che cambiano chi esegue, dove, o se il comando dopo parte.
            if prog not in _PROG_MEMORIA or toks[0] != prog or list(args) != toks[1:]:
                return False
            if prog == "cd":
                if len(args) != 1 or args[0].startswith("-") or not _cd_applicato(testo, pezzi, k):
                    return False
                corrente = _assoluto(args[0], corrente)
                if corrente is None or not _zona(corrente):
                    return False
                continue
            if prog == "find" and any(
                    x.startswith(("-exec", "-ok", "-delete", "-fprint", "-fls", "-files0")) for x in args):
                return False
            percorsi = _percorsi_memoria(prog, args)
            if percorsi is None:
                return False
            for parola in percorsi:
                p = _assoluto(parola, corrente) if parola and "<" not in parola and ">" not in parola else None
                if p is None or not _zona(p):
                    return False
            # mv svuota la sorgente: la cartella della zona stessa non si sposta.
            if prog == "mv" and any(_radice_zona(_assoluto(x, corrente)) for x in percorsi[:-1]):
                return False
    return True


# --- Ramo ~/.claude del dispatcher (9/10/2026) ---
# Il ramo approva da solo i comandi che toccano ~/.claude. Non approva un comando
# che contiene uno di questi programmi in qualunque posizione: decide il classificatore.
_RETE = frozenset(
    "curl wget fetch nc ncat socat telnet ftp sftp ssh scp rsync dig nslookup host gh npm npx "
    "pnpm yarn pip pip3 brew osascript open mail mailx mutt msmtp sendmail gws".split()
)
_INTERPRETI = _hd.INTERPRETI
# Codice inline che esegue programmi o va in rete.
_INLINE_RISCHIO = re.compile(
    r"subprocess|os\.(system|popen|exec|spawn)|pty\.|__import__|urllib|requests|http\.client"
    r"|socket|child_process|execSync|spawnSync|fetch\(")


def ammesso_ramo_claude(cmd: str) -> bool:
    progs = programmi(cmd)
    for prog, args in progs:
        if prog in _RETE or prog in ("eval", "xargs", "rmdir"):
            return False
        if prog == "rm" and _ricorsivo(args):
            return False
        if prog in SHELL:
            liberi = [a for a in args if not a.startswith("-")]
            if codice_shell(args) is not None or "-s" in args or not liberi:
                return False
        if prog == "find" and any(a in ("-delete", "-exec", "-execdir", "-ok", "-okdir") for a in args):
            return False
        if prog in ("awk", "gawk") and any("system(" in a or "getline" in a for a in args):
            return False
    if any(p in _INTERPRETI for p, _ in progs) and _INLINE_RISCHIO.search(cmd):
        return False
    return True


def git_puro(cmd: str) -> bool:
    """Vero se ogni comando eseguito è git o cd (9/10/2026). Le virgolette si leggono come
    le legge bash: un apostrofo dentro le doppie non apre una stringa. Virgolette che non
    tornano: non è git puro."""
    try:
        list(lexer(cmd))
    except ValueError:
        return False
    progs = programmi(cmd)
    if not progs or not all(p in ("git", "cd") for p, _ in progs):
        return False
    # 24/10/2026 (#3575): un git che riscrive file della cartella di lavoro (apply, am, checkout,
    # restore, switch, stash pop e stash apply) non è git puro: il comando passa da D6 invece di
    # uscire prima. _git_riscrive sta più sotto, con le scritture che il comando non nomina.
    return not any(p == "git" and _git_riscrive(args) for p, args in progs)


# --- Script eseguiti da sotto ~/.claude (18/10/2026) ---
# Il ramo .claude approva da solo i comandi sotto ~/.claude, e da quel ramo uno
# script appena scritto lì (anche da un'injection) partiva senza conferma. Ora un
# file sotto ~/.claude si esegue senza chiedere solo se è tracciato in git e
# uguale a HEAD. Lo scratchpad e i progetti restano fuori da questa regola.
_HOME_RE = re.compile(r"\$HOME\b|\$\{HOME\}")
_ESEGUONO_FILE = _INTERPRETI | SHELL | frozenset(("source", "."))
# Opzioni che rendono il primo argomento non un file da eseguire.
_SENZA_FILE = frozenset(("-c", "-m", "-e", "-n", "--check", "-V", "--version", "-h", "--help"))


def _espandi(parola: str, base: str, assegnate=None) -> str:
    # Le variabili assegnate nel comando stesso (`SP=/private/tmp/...; python3 $SP/x.py`) e quelle
    # dell'ambiente si espandono (19/10/2026): la copia di un hook nello scratchpad non è la config.
    # Se una variabile non si risolve, si espande solo HOME e il resto resta col `$`.
    if "$" in parola:
        espansa = _espandi_variabili(parola, assegnate or {})
        parola = espansa if espansa is not None else _HOME_RE.sub(lambda m: os.path.expanduser("~"), parola)
    return os.path.normpath(os.path.join(base, os.path.expanduser(parola)))


def _file_eseguiti(cmd: str, cwd: str, assegnate=None):
    """Path dei file che `cmd` esegue: lo script di un interprete o di una shell,
    il file di `source`, o il programma stesso scritto con un path."""
    base, out = cwd, []
    for tok, args in comandi(cmd):
        nome = _nome(tok)
        if nome == "cd":
            if args and not args[0].startswith("-"):
                base = _espandi(args[0], base, assegnate)
            continue
        if nome in _ESEGUONO_FILE:
            # `python3 - <<EOF` legge il codice da stdin: non c'è un file da eseguire.
            if any(a in _SENZA_FILE or a == "-" for a in args):
                continue
            liberi = [a for a in args if not a.startswith(("-", "<", ">")) and not re.match(r"^\d*[<>]", a)]
            if liberi:
                out.append(_espandi(liberi[0], base, assegnate))
        elif "/" in tok:
            # Un path lanciato direttamente conta solo se è un file eseguibile: il
            # corpo di un heredoc verso cat arriva qui come parole, non come comandi.
            path = _espandi(tok, base, assegnate)
            if os.path.isfile(path) and os.access(path, os.X_OK):
                out.append(path)
    return out


def script_claude_non_tracciati(cmd: str, cwd: str):
    """File sotto ~/.claude che `cmd` esegue e che non sono tracciati in git, o
    sono diversi da HEAD. Un path con variabili non espanse conta come non verificato.
    La config è quella in uso: CLAUDE_CONFIG_DIR o ~/.claude."""
    import subprocess
    radice = _radice_config()
    trovati = []
    for path in _file_eseguiti(cmd, cwd, _assegnazioni(cmd)):
        if "$" in path or "`" in path:
            if ".claude" in path or "CLAUDE_CONFIG_DIR" in path:
                trovati.append(path)
            continue
        reale = os.path.realpath(path)
        if not reale.startswith(radice + os.sep):
            continue
        rel = os.path.relpath(reale, radice)
        if banco(rel.split(os.sep)):
            continue
        try:
            tracciato = subprocess.run(["git", "-C", radice, "ls-files", "--error-unmatch", "--", rel],
                                       capture_output=True, timeout=5).returncode == 0
            pulito = tracciato and subprocess.run(["git", "-C", radice, "diff", "--quiet", "HEAD", "--", rel],
                                                  capture_output=True, timeout=5).returncode == 0
        except Exception:
            pulito = False
        if not pulito:
            trovati.append(_voce_config(reale))
    return trovati


# --- Scritture sulla config (18/10/2026) ---
# La shell riscriveva settings, hook e skill senza conferma. Dal 18/10/2026 una scrittura
# su questi path chiede, ma conta solo la DESTINAZIONE: il falso positivo di prima era un
# `cp` che leggeva settings.json e scriveva altrove.
# pm: il motore dei task e /dafare, spostati lì il 29/10/2026 (#4177, 20/11/2026).
CONFIG_DIR = frozenset(("hooks", "mods", "scripts", "skills", "agents", "commands", "output-styles", "pm"))
CONFIG_FILE = frozenset(("CLAUDE.md", "INSTANCE.md"))
_SETTINGS = re.compile(r"^settings[^/]*\.json$")
# ditto scrive l'ultimo argomento come cp. Il contenuto che ci mette dentro lo conta
# _scritture_indirette (24/10/2026, #3575).
_SCRIVONO_ULTIMO = frozenset("cp install ln rsync ditto".split())
# mv scrive la destinazione e toglie la sorgente: contano tutti i suoi argomenti.
_SCRIVONO_TUTTI = frozenset("mv tee touch truncate chmod chown rm unlink".split())
_SCRITTURA_INLINE = re.compile(
    r"open\([^\n]*?,\s*[rb]?[\x27\x22][wax+]|write_text|write_bytes|os\.(replace|rename)\(|shutil\.(copy|move)"
    r"|writeFileSync|appendFileSync|renameSync|copyFileSync|\.touch\(")
# Un percorso assoluto alla config vale con qualunque cartella sopra, non solo /Users/<nome> del Mac: su Linux
# e WSL la home sta in /home o in /mnt/c/Users (revisione del 4/12/2026, rilievo n. 43). Se è config lo dice e_config.
# La cartella sopra /.claude ha al massimo 255 caratteri: senza tetto ogni barra di un token lungo ripercorreva tutto
# il resto, e D6 lavorava per decine di secondi su un base64 da 160 KB (R15 di tests/test_guardie_minori.py).
_MENZIONE = re.compile(
    r"(?:~|\$HOME|\$\{HOME\}|(?:[A-Za-z]:)?/[^\s\x27\x22();,=:`]{0,255}?)/\.claude/[\w./-]+"
    r"|(?<![\w/.~-])(?:settings[\w.-]*\.json|CLAUDE\.md|INSTANCE\.md"
    r"|(?:hooks|mods|scripts|skills|agents|commands|output-styles|pm)/[\w./-]+)")


def _codice_inline(cmd: str, progs):
    """Il codice che un interprete esegue (corpi degli heredoc, `-c`, `-e`) e gli argomenti
    dell'interprete (19/10/2026). Prima si cercavano i percorsi in tutto il comando: un
    `~/.claude/scripts/gate-run.sh` lanciato accanto a uno script che scrive un file di progetto
    contava come scrittura sulla config. Nel corpo python restano solo le stringhe senza spazi:
    la prosa che uno script scrive in una nota nomina skills/ o settings.json senza scriverci."""
    codici = []

    def raccogli(h) -> bool:
        if h.consumatore in _INTERPRETI:
            righe = _hd.percorsi_python(h)
            codici.append("\n".join(h.corpo if righe is None else righe))
        return False

    _hd.togli(cmd, raccogli)
    interpreti = [(t, a) for t, a in progs if _nome(t) in _INTERPRETI]
    if interpreti and "<<" in cmd and not codici:
        codici.append(cmd)  # heredoc che heredoc.py non legge con certezza: conta tutto il testo
    argomenti = []
    for _, args in interpreti:
        inline = False
        for j, a in enumerate(args):
            if a in ("-c", "-e", "--eval", "-p", "--print") and j + 1 < len(args):
                codici.append(args[j + 1])
                inline = True
        liberi = [a for a in args if not a.startswith(("-", "<")) and not _REDIREZIONE.match(a)]
        # Solo l'interprete che esegue codice inline (`python3 - ARG`, `-c`, stdin): gli argomenti di
        # `python3 ~/.claude/skills/posta/posta.py bozza` accanto a un heredoc non sono destinazioni
        # del codice inline, e lo script stesso lo copre D1 (21/10/2026).
        if inline or "-" in args or not liberi:
            argomenti += liberi
    return codici, argomenti


_BANCO = re.compile(r"^test[_-][\w.-]*\.py$")


def banco(parti) -> bool:
    """Un banco di prova (`hooks/test_*.py`, `tests/*.py`): nessun hook lo carica, eseguirlo vale
    come uno script nello scratchpad. Scriverlo e lanciarlo non chiede (21/10/2026)."""
    return len(parti) == 2 and parti[0] in ("hooks", "tests") and bool(_BANCO.match(parti[1]))


def e_config(path: str) -> bool:
    """Vero se `path` (assoluto) è un file di config sotto la config in uso (CLAUDE_CONFIG_DIR o ~/.claude)."""
    radice = _radice_config()
    reale = os.path.realpath(path)
    if not reale.startswith(radice + os.sep):
        return False
    parti = os.path.relpath(reale, radice).split(os.sep)
    if banco(parti):
        return False
    if parti[0] in CONFIG_DIR:
        return True
    # Il codice dei plugin installati: col plugin di Arturo le guardie stanno lì (3/11/2026).
    if len(parti) > 2 and parti[0] == "plugins" and parti[1] in ("cache", "marketplaces"):
        return True
    return len(parti) == 1 and (parti[0] in CONFIG_FILE or bool(_SETTINGS.match(parti[0])))


# --- Scritture che il comando non nomina (24/10/2026, #3575) ---
# Un archivio estratto, una patch applicata o uno stash ripreso scrivono file che non compaiono
# nel comando: conta la cartella in cui finiscono. `--output FILE` scrive quanto una redirezione.
# cp, mv, ln, install e rsync verso una cartella scrivono la cartella più il nome della sorgente.
# ditto mette dentro la destinazione il contenuto della sorgente, o dell'archivio con -x.
_TAR = frozenset(("tar", "gtar", "bsdtar"))
# Opzioni di patch che prendono un valore staccato: il valore non è il file da correggere.
_PATCH_CON_VALORE = frozenset("-d -o -i -p -D -B -r -z -V -F -Y -g --directory --output --input".split())
_GIT_CON_VALORE = frozenset(("-C", "-c", "--git-dir", "--work-tree", "--namespace"))
# git che riscrive file della cartella di lavoro senza nominarli tutti: git_puro non lo salta.
_GIT_RISCRIVE = frozenset(("apply", "am", "checkout", "restore", "switch"))


def _git_riscrive(args) -> bool:
    """Vero se git esegue apply, am, checkout, restore, switch, stash pop o stash apply."""
    i = 0
    while i < len(args) and args[i].startswith("-"):
        i += 2 if args[i] in _GIT_CON_VALORE else 1
    sotto = args[i] if i < len(args) else ""
    return sotto in _GIT_RISCRIVE or (sotto == "stash" and args[i + 1:i + 2] in (["pop"], ["apply"]))


def _radice_git(cartella: str) -> str:
    """La cartella del repo git che contiene `cartella`: lì scrivono git apply, git am e
    git stash pop. Fuori da un repo, `cartella` stessa. Come git, non sale dentro una cartella di
    GIT_CEILING_DIRECTORIES: oltre quel limite git non trova il repo, e la guardia chiedeva per un repo
    che il comando non tocca (revisione del 4/12/2026, nuovo rilievo del controllo di completezza)."""
    soffitti = {os.path.realpath(s) for s in os.environ.get("GIT_CEILING_DIRECTORIES", "").split(os.pathsep)
                if s and os.path.isabs(s)}
    c = os.path.realpath(cartella)
    while not os.path.exists(os.path.join(c, ".git")):
        if os.path.dirname(c) == c or os.path.dirname(c) in soffitti:
            return cartella
        c = os.path.dirname(c)
    return c


def _scrive_dentro(cartella: str) -> bool:
    """Vero se un file scritto dentro `cartella` può essere config: la cartella è config o sta in
    una cartella di config, oppure è la config in uso o una cartella che la contiene."""
    radice = _radice_config()
    reale = os.path.realpath(cartella)
    return (e_config(reale) or e_config(os.path.join(reale, "x")) or reale == radice
            or radice.startswith(reale.rstrip(os.sep) + os.sep))


def _scritture_indirette(nome, args, liberi, base, assegnate):
    """(candidati, cartelle) che scritture_config non legge dalla destinazione scritta: i candidati
    sono file come (parola, base), le cartelle sono path assoluti in cui il comando scrive."""
    candidati, cartelle = [], []

    def valore(*opzioni):
        # `-C DIR` e `-CDIR` per le opzioni corte, `--directory DIR` e `--directory=DIR` per le lunghe.
        for i, a in enumerate(args):
            for o in opzioni:
                if a == o and i + 1 < len(args):
                    return args[i + 1]
                if o.startswith("--") and a.startswith(o + "="):
                    return a[len(o) + 1:]
                if not o.startswith("--") and not a.startswith("--") and a.startswith(o) and len(a) > len(o):
                    return a[len(o):]
        return None

    def cartella(opzioni):
        v = valore(*opzioni)
        return _espandi(v, base, assegnate) if v else base

    if nome == "git":
        i = 0
        while i < len(args) and args[i].startswith("-"):
            if args[i] == "-C" and i + 1 < len(args):
                base = _espandi(args[i + 1], base, assegnate)
            i += 2 if args[i] in _GIT_CON_VALORE else 1
        sotto, resto = (args[i], args[i + 1:]) if i < len(args) else ("", [])
        lettura = "--apply" not in resto and any(a in ("--check", "--stat", "--numstat", "--summary") for a in resto)
        if (sotto == "apply" and not lettura and "--cached" not in resto) or sotto == "am" or \
                (sotto == "stash" and resto[:1] in (["pop"], ["apply"])):
            cartelle.append(_radice_git(base))
        if sotto == "format-patch" and valore("-o", "--output-directory"):
            cartelle.append(cartella(("-o", "--output-directory")))
    elif nome in _TAR:
        brevi = "".join(a[1:] for a in args if a.startswith("-") and not a.startswith(("--", "-C")))
        if args and not args[0].startswith("-"):
            brevi += args[0]  # forma vecchia: `tar xzf archivio.tgz`
        lunghe = [a.split("=", 1)[0] for a in args if a.startswith("--")]
        if ("x" in brevi or "--extract" in lunghe or "--get" in lunghe) and \
                "O" not in brevi and "--to-stdout" not in lunghe:
            cartelle.append(cartella(("-C", "--directory", "--cd")))
    elif nome == "unzip":
        # -l, -t, -v, -z, -Z elencano o provano, -p stampa: nessun file scritto.
        brevi = "".join(a[1:] for a in args if a.startswith("-") and not a.startswith(("--", "-d")))
        if not any(m in brevi for m in "lptvzZ"):
            cartelle.append(cartella(("-d",)))
    elif nome in ("patch", "gpatch") and not any(a in ("--dry-run", "--check", "-C") for a in args):
        dove = cartella(("-d", "--directory"))
        cartelle.append(dove)
        salta = False
        for a in args:
            if salta:
                salta = False
            elif a in _PATCH_CON_VALORE or re.fullmatch(r"\d*<", a):
                salta = True
            elif not a.startswith("-") and not re.match(r"^\d*[<>]", a):
                candidati.append((a, dove))  # `patch FILE < diff`: il file da correggere
        uscita = valore("-o", "--output")
        if uscita:
            candidati.append((uscita, dove))
    if nome == "ditto":
        # ditto non scrive destinazione/nome come cp: il contenuto della sorgente, o dell'archivio
        # con -x, finisce dentro la destinazione. Conta la cartella intera.
        if len(liberi) >= 2:
            cartelle.append(_espandi(liberi[-1], base, assegnate))
    elif nome in _SCRIVONO_ULTIMO or nome == "mv":
        dest = valore("-t", "--target-directory") if nome != "rsync" else None
        sorgenti = [a for a in liberi if a != dest] if dest else liberi[:-1]
        dest = dest or (liberi[-1] if len(liberi) >= 2 else "")
        if dest and not (nome == "rsync" and re.match(r"^[^/]*:", dest)):
            d = _espandi(dest, base, assegnate)
            if dest.endswith("/") or os.path.isdir(d):
                for s in sorgenti:
                    if s.endswith(("/", "/.")):
                        cartelle.append(d)  # `rsync a/ d`, `cp -R a/. d`: il contenuto di a finisce in d
                    else:
                        t = os.path.join(d, os.path.basename(s))
                        candidati.append((t, base))
                        if os.path.isdir(_espandi(s, base, assegnate)):
                            cartelle.append(t)
    uscita = valore("--output")
    if uscita:
        candidati.append((uscita, base))
    return candidati, cartelle


def scritture_config(cmd: str, cwd: str):
    """Path di config sotto ~/.claude che `cmd` scrive: redirezioni, cp/mv/tee/touch/rm/sed -i,
    git checkout/restore, e codice inline (python, node) con una scrittura che nomina un path.
    Dal 24/10/2026 anche archivi estratti, patch, git apply, git am e stash pop, --output, ditto
    e copie verso una cartella (_scritture_indirette)."""
    assegnate = _assegnazioni(cmd)
    base, basi, candidati, cartelle = cwd, [cwd], [], []
    progs = comandi(cmd)
    for tok, args in progs:
        nome = _nome(tok)
        if nome == "cd":
            if args and not args[0].startswith("-"):
                base = _espandi(args[0], base, assegnate)
                basi.append(base)
            continue
        for i in range(len(args)):
            r = redirezione(args, i)
            if r and r[1]:
                candidati.append((r[1], base))
        liberi = [a for a in args if not a.startswith("-") and not _REDIREZIONE.match(a)]
        # Archivi, patch, stash, --output e copie verso una cartella (24/10/2026, #3575).
        indiretti, dentro = _scritture_indirette(nome, args, liberi, base, assegnate)
        candidati += indiretti
        cartelle += dentro
        if nome in _SCRIVONO_ULTIMO and len(liberi) >= 2:
            # 26/11/2026 (#6732): `rsync a host:dir` scrive sulla macchina remota, non in cwd/host:dir.
            # Per rsync -t è --times, non la cartella di destinazione.
            if not (nome == "rsync" and re.match(r"^[^/]*:", liberi[-1])):
                candidati.append((liberi[-1], base))
            if nome != "rsync" and "-t" in args and args.index("-t") + 1 < len(args):
                candidati.append((args[args.index("-t") + 1], base))
        elif nome in _SCRIVONO_TUTTI:
            candidati += [(a, base) for a in liberi]
        elif nome in ("sed", "gsed", "perl") and any(a == "--in-place" or re.match(r"^-[a-zA-Z]*i", a) for a in args):
            candidati += [(a, base) for a in liberi]
        elif nome == "dd":
            candidati += [(a[3:], base) for a in args if a.startswith("of=")]
        elif nome == "git":
            i, base_git = 0, base
            while i < len(args) and args[i].startswith("-"):
                if args[i] == "-C" and i + 1 < len(args):
                    base_git = _espandi(args[i + 1], base, assegnate)
                    i += 2
                else:
                    i += 1
            if i < len(args) and args[i] in ("checkout", "restore"):
                candidati += [(a, base_git) for a in args[i + 1:] if not a.startswith("-")]
    trovati = []
    codici, argomenti = _codice_inline(cmd, progs)
    if any(_SCRITTURA_INLINE.search(c) for c in codici):
        for c in codici:
            for m in _MENZIONE.finditer(c):
                candidati += [(m.group(0), b) for b in basi]
            config = os.path.normpath(str(_rd.radice_orsa()))
            if os.path.basename(config) != ".claude":
                for m in re.finditer(_config_scritta(config) + r"/[\w./-]+", c, _CASO):
                    candidati += [(m.group(0), b) for b in basi]
        # `python3 - "$F" <<'EOF'` con `open(sys.argv[1], 'w')`: la destinazione è un argomento.
        candidati += [(a, b) for a in argomenti for b in basi]
        # Codice inline che scrive mentre la cartella corrente è dentro la config: un nome
        # di file nudo (`open('x.py', 'w')` dopo `cd ~/.claude/hooks`) non si vede col path.
        for b in basi:
            if e_config(os.path.join(b, "x")):
                trovati.append(_voce_config(os.path.realpath(b)) + "/ (codice inline)")
    for parola, b in candidati:
        parola = parola.strip("\x27\x22")
        if "$" in parola.replace("$HOME", "").replace("${HOME}", ""):
            parola = _espandi_variabili(parola, assegnate) or ""
            if not parola:
                continue
        path = _espandi(parola, b, assegnate)
        if e_config(path):
            rel = _voce_config(os.path.realpath(path))
            if rel not in trovati:
                trovati.append(rel)
    # Le cartelle in cui il comando scrive file che non nomina (24/10/2026, #3575).
    radice_claude = _radice_config()
    for c in cartelle:
        if "$" in c or "`" in c or not _scrive_dentro(c):
            continue
        reale = os.path.realpath(c)
        voce = _voce_config(reale) if (reale + os.sep).startswith(radice_claude + os.sep) else reale
        voce += "/ (file che il comando non nomina)"
        if voce not in trovati:
            trovati.append(voce)
    return trovati


if __name__ == "__main__":
    import json
    import sys
    # Claude Code scrive e legge in UTF-8. Su Windows la pipe è in cp1252 (16/10/2026).
    for _flusso in (sys.stdout, sys.stderr):
        try:
            _flusso.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    # Uso dal dispatcher: python3 forma_comando.py ramo-memoria < payload -> rc 0 se ammesso.
    if len(sys.argv) == 2 and sys.argv[1] == "ramo-memoria":
        try:
            dati = json.loads(sys.stdin.buffer.read().decode("utf-8"))
            comando = (dati.get("tool_input") or {}).get("command") or ""
            sys.exit(0 if comando and ammesso_ramo_memoria(comando, dati.get("cwd") or "") else 1)
        except Exception:
            sys.exit(1)
    # Uso dal dispatcher: forma_comando.py script-claude < payload -> stampa la decisione
    # ask se il comando esegue uno script non tracciato sotto ~/.claude o scrive sulla
    # config, altrimenti niente.
    if len(sys.argv) == 2 and sys.argv[1] == "script-claude":
        dati = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        cmd = (dati.get("tool_input") or {}).get("command") or ""
        cwd = dati.get("cwd") or os.getcwd()
        motivo = None
        trovati = script_claude_non_tracciati(cmd, cwd)
        if trovati:
            motivo = ("esegue uno script sotto ~/.claude non tracciato in git o diverso da HEAD: "
                      + ", ".join(trovati[:3]) + " (D1, 18/10/2026)")
        else:
            scritti = scritture_config(cmd, cwd)
            if scritti:
                motivo = ("scrive sulla config di ~/.claude: " + ", ".join(scritti[:3])
                          + ". Conferma richiesta (D6, 18/10/2026)")
        if motivo:
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                              "permissionDecision": "ask", "permissionDecisionReason": motivo}}))
        sys.exit(0)
    # Uso dal dispatcher: python3 forma_comando.py ramo-claude "<comando>" -> rc 0 se ammesso.
    if len(sys.argv) == 3 and sys.argv[1] == "ramo-claude":
        sys.exit(0 if ammesso_ramo_claude(sys.argv[2]) else 1)
    if len(sys.argv) == 3 and sys.argv[1] == "git-puro":
        sys.exit(0 if git_puro(sys.argv[2]) else 1)
    sys.exit(2)
