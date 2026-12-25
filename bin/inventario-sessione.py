#!/usr/bin/env python3
"""inventario-sessione.py: elenca i file prodotti da una sessione Claude Code e propone dove vanno.

Serve a /fine (passo 1): per ogni file dice dove sta, se è in un repository git e un destino
PROPOSTO. Il giudizio finale sul destino lo dà Claude in /fine.

USO
  inventario-sessione.py [--session ID] [--json]
    --session ID   id della sessione (default: $CLAUDE_CODE_SESSION_ID)
    --json         stampa JSON invece della tabella
  Solo per i banchi: --projects DIR (default ~/.claude/projects) e --home DIR (default ~).

FONTI
  - il transcript ~/.claude/projects/*/<ID>.jsonl e i subagent in <ID>/subagents/**/*.jsonl;
  - tool_use Write, Edit, MultiEdit, NotebookEdit (file_path o notebook_path);
  - comandi Bash: > >> &> tee, cp e mv (destinazione), -o --output --out, --pdf <file.pdf>.
    Con cp e mv di una cartella la destinazione è un nome nuovo, o una cartella che c'era già e la
    riceve dentro: lo decide la classe Cartelle, da ciò che la sessione ha fatto prima e dopo;
    Le righe si dividono solo fuori dalle virgolette: una stringa su più righe resta un comando;
  - oggetti creati online con i connettori (un file su Drive, una bozza di email), con gws (documents,
    presentations, spreadsheets, drafts create, files create o copy) o con i tuoi script elencati in
    ~/.claude/arturo/inventario.local: vanno nell'handoff;
  - file in ~/Downloads e ~/Desktop modificati durante la sessione.
  Scarta ~/.claude/** (lo copre il Config Sync di /fine) e /dev/*. Restano in elenco i file di
  ~/.claude/skills/<nome>/: sono gli attrezzi e le istruzioni di una skill, e /fine li deve vedere
  (21/11/2026, #6277). I file assenti finiscono in "spariti". Lo scratchpad e /tmp restano in
  elenco, marcati: si perdono al riavvio.
  La skill in uso è l'ultima skill della persona aperta nella sessione: la scrive
  hooks/estensione-skill.py in ~/.claude/data/correzioni/<ID>.skill.

DESTINI PROPOSTI
  repo (commit) · archivia (documento fuori da un repository: va in una cartella che resta) ·
  resta (binario pesante, col percorso nel CLAUDE.md del progetto) · scarto (temporaneo) ·
  skill (codice temporaneo o fuori da un repository, se la sessione ha usato una skill della persona:
  va nella cartella della skill, con una riga in Attrezzi; anche un file che sta già in una skill)

EXIT
  0 inventario stampato · 2 id di sessione assente o transcript non trovato · 124 oltre il tetto di tempo

TEMPO
  Oltre 120 secondi lo script si interrompe da solo, con exit 124 come timeout(1). Il tetto sta qui
  dentro perché sui Mac senza coreutils `timeout` non esiste (30/10/2026). INVENTARIO_TIMEOUT lo cambia.
"""
import argparse, glob, json, os, re, shlex, subprocess, sys, tempfile, threading
from datetime import datetime
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent / "hooks"))
from radici import comando_git, file_locale, radice_orsa  # noqa: E402

PESANTE = 20 * 1024 * 1024

EST = {
    "codice": {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".sh", ".bash", ".zsh", ".rb", ".go",
               ".rs", ".java", ".c", ".h", ".cpp", ".css", ".scss", ".vue", ".astro", ".html", ".htm",
               ".json", ".jsonl", ".yaml", ".yml", ".toml", ".sql", ".ps1", ".vbs", ".swift", ".php",
               ".lua", ".ipynb", ".svelte", ".plist", ".ini", ".cfg", ".conf"},
    "testo": {".md", ".txt", ".csv", ".tsv", ".log", ".eml", ".ics", ".xml", ".srt", ".vtt", ".rst"},
    "documento": {".pdf", ".docx", ".doc", ".odt", ".pptx", ".ppt", ".key", ".xlsx", ".xls", ".ods",
                  ".pages", ".numbers", ".rtf", ".epub"},
    "immagine": {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".heic", ".tif", ".tiff", ".bmp",
                  ".avif", ".psd", ".ico"},
}

# comandi dove -o non prende un file
NO_O = {"grep", "egrep", "fgrep", "rg", "ag", "ack", "ls", "ps", "set", "bash", "sh", "zsh", "ssh",
        "scp", "sftp", "rsync", "mount", "find", "awk", "gawk", "tar", "git", "unzip", "zip", "pgrep",
        "pkill", "lsof", "top", "shopt", "read", "column", "xargs"}
WRAPPER = {"sudo", "command", "time", "nohup", "exec", "then", "do", "else", "elif", "if", "while",
           "until", "!", "{", "}", "builtin"}
SEPARATORI = {";", "&&", "||", "|", "&", "(", ")", "|&", ";;", ";&"}
REDIR_OUT = {">", ">>", ">|", "&>", "&>>", ">&"}
SUBST = "\x00SUBST\x00"

# --- lettura del transcript -------------------------------------------------------------------

def testo_risultato(c):
    cont = c.get("content")
    if isinstance(cont, list):
        return "\n".join(x.get("text", "") for x in cont if isinstance(x, dict))
    return cont if isinstance(cont, str) else ""

def leggi_jsonl(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        for riga in f:
            try:
                yield json.loads(riga)
            except ValueError:
                continue

def timestamp(r):
    ts = r.get("timestamp")
    if isinstance(ts, str):
        try:
            return datetime.fromisoformat(ts.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None

def primo_timestamp(path):
    for r in leggi_jsonl(path):
        if (t := timestamp(r)):
            return t
    return None

# --- analisi dei comandi Bash -----------------------------------------------------------------

def togli_heredoc(cmd):
    """Toglie i corpi degli heredoc: il loro contenuto non è un comando."""
    righe, out, attesi = cmd.split("\n"), [], []
    for r in righe:
        if attesi:
            tag, tab = attesi[0]
            if (r.lstrip("\t") if tab else r).rstrip() == tag:
                attesi.pop(0)
            continue
        out.append(r)
        for m in re.finditer(r"(?<!<)<<(-?)\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\2", r):
            attesi.append((m.group(3), m.group(1) == "-"))
    return "\n".join(out)

def togli_sostituzioni(s):
    """Sostituisce $(...) e `...` con un segnaposto: il loro output non si conosce."""
    out, i = [], 0
    while i < len(s):
        if s.startswith("$(", i):
            prof, j = 1, i + 2
            while j < len(s) and prof:
                prof += {"(": 1, ")": -1}.get(s[j], 0)
                j += 1
            out.append(SUBST); i = j
        elif s[i] == "`":
            j = s.find("`", i + 1)
            j = len(s) if j < 0 else j + 1
            out.append(SUBST); i = j
        else:
            out.append(s[i]); i += 1
    return "".join(out)

def espandi(tok, var, home):
    if tok.startswith("~/") or tok == "~":
        tok = home + tok[1:]
    def sost(m):
        nome = m.group(1) or m.group(2)
        return var.get(nome, m.group(0))
    tok = re.sub(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}|\$([A-Za-z_][A-Za-z0-9_]*)", sost, tok)
    if "$" in tok or "`" in tok or SUBST in tok or any(ch in tok for ch in "*?["):
        return None
    return tok

RE_DISCO_GIT_BASH = re.compile(r"^/([A-Za-z])(?=/|$)")
_TMP_GIT_BASH = []


def tmp_git_bash():
    """La cartella Windows che Git Bash monta come /tmp: la chiede a cygpath una volta sola."""
    if not _TMP_GIT_BASH:
        try:
            out = subprocess.run(["cygpath", "-w", "/tmp"], capture_output=True, text=True, timeout=5).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            out = ""
        _TMP_GIT_BASH.append(out or os.environ.get("TEMP") or tempfile.gettempdir())
    return _TMP_GIT_BASH[0]


def da_git_bash(p, windows=os.name == "nt"):
    """Su Windows i comandi Bash girano in Git Bash: /c/Users/x è C:/Users/x e /tmp/x sta nella cartella
    temporanea. Senza questa lettura il percorso diventava \\c\\Users\\x, assente, e il file scritto finiva fra
    gli spariti (revisione del 10/11/2026, FIN-1)."""
    if not windows or not p.startswith("/") or p.startswith("//"):
        return p
    m = RE_DISCO_GIT_BASH.match(p)
    if m:
        return m.group(1).upper() + ":" + (p[2:] or "/")
    if p == "/tmp" or p.startswith("/tmp/"):
        return tmp_git_bash() + p[4:]
    return p


def assoluto(p, cwd):
    if not p:
        return None
    p = da_git_bash(p)
    if not os.path.isabs(p):
        if not cwd:
            return None
        p = os.path.join(cwd, p)
    return os.path.normpath(p)

def righe_comando(testo):
    """Divide sui \\n fuori dalle virgolette e toglie i commenti #.
    Le righe dentro una stringa su più righe non sono comandi."""
    righe, cur, q, i, n, inizio = [], [], None, 0, len(testo), 0
    while i < n:
        ch = testo[i]
        if q == "'":
            if ch == "'":
                q = None
        elif q == '"':
            if ch == "\\" and i + 1 < n:
                cur.append(ch); i += 1; ch = testo[i]
            elif ch == '"':
                q = None
        elif ch == "\\" and i + 1 < n:
            cur.append(ch); i += 1; ch = testo[i]
        elif ch in "'\"":
            q = ch
        elif ch == "#" and (not cur or cur[-1] in " \t;&|()"):
            j = testo.find("\n", i)                   # commento fino a fine riga
            i = n if j < 0 else j
            continue
        elif ch == "\n":
            righe.append("".join(cur)); cur = []; i += 1; inizio = i
            continue
        cur.append(ch); i += 1
    if q:                                             # virgoletta mai chiusa: righe come prima
        return righe + testo[inizio:].split("\n")
    return righe + ["".join(cur)]

def comandi_semplici(riga):
    lex = shlex.shlex(riga, posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    toks = list(lex)
    cmd = []
    for t in toks:
        if t in SEPARATORI:
            if cmd:
                yield cmd
            cmd = []
        else:
            cmd.append(t)
    if cmd:
        yield cmd

class Cartelle:
    """Le cartelle che la sessione ha visto esistere, nell'ordine dei comandi. `mv a/x b` finisce in b/x se b
    c'era già, e in b se il nome è nuovo: a fine sessione b esiste in tutti e due i casi, e il disco da solo
    non lo dice (#7502, segnalazione n. 151)."""

    def __init__(self, home):
        self.viste = {home, *cartelle_lavoro(home), *radici_temporanee()}
        self.incerte = {}      # destinazione presa per nuova -> dove starebbe la copia se c'era già
        self.smentite = {}     # le incerte che un comando dopo ha smentito

    def vista(self, d):
        if d:
            self.viste.add(d)

    def esisteva(self, d):
        return any(sotto(v, d) for v in self.viste)

    def tolta(self, p):
        """rm o mv di p: p non c'è più, la cartella che lo conteneva sì."""
        for d, dentro in list(self.incerte.items()):
            if sotto(p, dentro):
                self.smentite[d] = self.incerte.pop(d)
        self.viste = {v for v in self.viste if not sotto(v, p)}
        self.vista(os.path.dirname(p))

    def arrivo(self, nome, opzioni, sorgente, d):
        """Dove finisce una sorgente sola copiata o spostata in d, che a fine sessione è una cartella."""
        dentro = os.path.join(d, os.path.basename(sorgente))
        ricorsivo = nome == "mv" or any(
            o in ("--recursive", "--archive") or re.match(r"-[A-Za-z]*[rRa]", o) for o in opzioni)
        # Un file non crea una cartella: se d è una cartella, c'era già.
        if os.path.lexists(dentro) or not ricorsivo or self.esisteva(d):
            return dentro
        if nome == "cp" and os.path.exists(sorgente):
            cartella = os.path.isdir(sorgente)
        else:                  # la sorgente non c'è più: si guarda la sessione, poi il nome
            cartella = (self.esisteva(sorgente) or os.path.basename(d) == os.path.basename(sorgente)
                        or not os.path.splitext(sorgente)[1])
        if not cartella:
            return dentro
        self.incerte[d] = dentro
        return d


def analizza_bash(comando, cwd, home, var=None, cartelle=None):
    """Ritorna (scritture, spostati, non_risolti). scritture: lista (path, fonte).
    cartelle: la memoria dei comandi di prima, la stessa per tutta la trascrizione."""
    cartelle = cartelle or Cartelle(home)
    cartelle.vista(cwd)
    var = dict(var or {})
    var.setdefault("HOME", home)
    if os.environ.get("TMPDIR"):
        var.setdefault("TMPDIR", os.environ["TMPDIR"].rstrip("/"))
    scritte, spostati, irrisolti = [], [], 0
    testo = togli_heredoc(comando).replace("\\\n", " ")
    testo = re.sub(r"\(\(.*?\)\)", " ", testo)          # aritmetica (( a > b ))
    testo = re.sub(r"\[\[.*?\]\]", " true ", testo)      # test [[ a > b ]]
    testo = togli_sostituzioni(testo)
    for riga in righe_comando(testo):
        try:
            semplici = list(comandi_semplici(riga))
        except ValueError:
            irrisolti += 1
            continue
        for toks in semplici:
            parole, redir, i = [], [], 0
            while i < len(toks):
                t = toks[i]
                if t in REDIR_OUT or t in {"<", "<<", "<<<", "<>"}:
                    if parole and parole[-1].isdigit() and t != "&>":
                        parole.pop()
                    nxt = toks[i + 1] if i + 1 < len(toks) else None
                    if t in REDIR_OUT and nxt is not None and not (t == ">&" and (nxt.isdigit() or nxt == "-")):
                        redir.append(nxt)
                    i += 2
                    continue
                parole.append(t); i += 1
            for r in redir:
                p = espandi(r, var, home)
                if p is None:
                    irrisolti += 1
                elif (a := assoluto(p, cwd)):
                    scritte.append((a, "Bash >"))
                    cartelle.vista(os.path.dirname(a))
            # assegnazioni e wrapper in testa
            while parole and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", parole[0]):
                if len(parole) == 1 or all(re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", w) for w in parole):
                    for w in parole:
                        k, v = w.split("=", 1)
                        e = espandi(v, var, home) if v else ""
                        if e is None:
                            var.pop(k, None)
                        else:
                            var[k] = e
                    parole = []
                    break
                parole.pop(0)
            while parole and parole[0] in WRAPPER:
                parole.pop(0)
            if parole and parole[0] == "export":
                for w in parole[1:]:
                    if "=" in w:
                        k, v = w.split("=", 1)
                        e = espandi(v, var, home)
                        if e is None:
                            var.pop(k, None)
                        else:
                            var[k] = e
                continue
            if parole and parole[0] == "env":
                parole = parole[1:]
                while parole and (parole[0].startswith("-") or "=" in parole[0]):
                    parole.pop(0)
            # timeout/gtimeout/nice con le loro opzioni e la durata: il comando vero viene dopo
            while parole and os.path.basename(parole[0]) in ("timeout", "gtimeout", "nice"):
                parole.pop(0)
                while parole and (parole[0].startswith("-") or re.fullmatch(r"[0-9.]+[smhd]?", parole[0])):
                    parole.pop(0)
            if not parole:
                continue
            nome = os.path.basename(parole[0])
            args = parole[1:]
            if nome == "cd":
                dest = args[0] if args and args[0] != "-" else home
                e = espandi(dest, var, home)
                cwd = assoluto(e, cwd) if e else None
                cartelle.vista(cwd)
                continue
            if nome in ("mkdir", "rm", "rmdir"):
                for a in args:
                    e = None if a.startswith("-") else espandi(a, var, home)
                    if e and (x := assoluto(e, cwd)):
                        (cartelle.vista if nome == "mkdir" else cartelle.tolta)(x)
                continue
            if nome in ("cp", "mv"):
                destdir, posiz, opzioni, fine_opz, j = None, [], [], False, 0
                while j < len(args):
                    a = args[j]
                    if not fine_opz and a == "--":
                        fine_opz = True
                    elif not fine_opz and a in ("-t", "--target-directory"):
                        destdir = args[j + 1] if j + 1 < len(args) else None; j += 1
                    elif not fine_opz and a.startswith("--target-directory="):
                        destdir = a.split("=", 1)[1]
                    elif not fine_opz and a.startswith("-") and a != "-":
                        opzioni.append(a)
                    else:
                        posiz.append(a)
                    j += 1
                if destdir is None:
                    if len(posiz) < 2:
                        continue
                    destdir, sorgenti = posiz[-1], posiz[:-1]
                    unico = len(sorgenti) == 1
                else:
                    sorgenti, unico = posiz, False
                d = espandi(destdir, var, home)
                d = assoluto(d, cwd) if d else None
                if not d:
                    irrisolti += 1
                    continue
                for s in sorgenti:
                    sp = espandi(s, var, home)
                    sa = assoluto(sp, cwd) if sp else None
                    if unico and not os.path.isdir(d) and not destdir.endswith("/"):
                        target = d
                    elif sp and sp.endswith("/."):    # cp -R a/. b: il contenuto di a, dentro b
                        target = d
                    elif unico and sa and os.path.isdir(d):
                        target = cartelle.arrivo(nome, opzioni, sa, d)
                    elif sa:
                        target = os.path.join(d, os.path.basename(sa.rstrip("/")))
                    else:
                        irrisolti += 1
                        continue
                    scritte.append((target, f"Bash {nome}"))
                    if nome == "mv" and sa:
                        spostati.append((sa, target))
                        cartelle.tolta(sa)
                    cartelle.vista(d if os.path.isdir(d) else os.path.dirname(target))
                continue
            if nome == "tee":
                for a in args:
                    if a.startswith("-"):
                        continue
                    p = espandi(a, var, home)
                    if p is None:
                        irrisolti += 1
                    elif (x := assoluto(p, cwd)):
                        scritte.append((x, "Bash tee"))
                        cartelle.vista(os.path.dirname(x))
                continue
            if nome in NO_O:
                continue
            j = 0
            while j < len(args):
                a, val = args[j], None
                if a in ("-o", "--output", "--out") and j + 1 < len(args):
                    val = args[j + 1]; j += 1
                elif a.startswith("--output=") or a.startswith("--out="):
                    val = a.split("=", 1)[1]
                # --pdf vale solo con un file .pdf: altrove può essere un flag senza valore
                elif a == "--pdf" and j + 1 < len(args) and args[j + 1].lower().endswith(".pdf"):
                    val = args[j + 1]; j += 1
                elif a.startswith("--pdf=") and a.lower().endswith(".pdf"):
                    val = a.split("=", 1)[1]
                j += 1
                if val is None or val in ("", "-") or val.startswith("-"):
                    continue
                p = espandi(val, var, home)
                if p is None:
                    irrisolti += 1
                elif (x := assoluto(p, cwd)):
                    scritte.append((x, "Bash -o"))
                    cartelle.vista(os.path.dirname(x))
    return scritte, spostati, irrisolti

# --- oggetti creati online -----------------------------------------------------------------

# Connettori che creano qualcosa fuori dal computer: il nome del tool finisce così.
CONNETTORI = {"Google_Drive__create_file": "file su Drive", "Google_Drive__copy_file": "file su Drive",
              "Gmail__create_draft": "bozza di email"}
RE_ID_JSON = re.compile(r"[\"'](?:id|fileId|draftId|documentId|presentationId|spreadsheetId)[\"']\s*:\s*"
                        r"[\"']([A-Za-z0-9_-]{8,})[\"']")
RE_ID_URL = re.compile(r"(?:docs|drive)\.google\.com/(?:document|presentation|spreadsheets|file|drive/folders)"
                       r"(?:/u/\d+)?/(?:d/)?([A-Za-z0-9_-]{20,})")
# Comandi Bash che creano qualcosa online: la CLI di Google Workspace (gws, docs/onboarding-gws.md).
CREA_BASH = [
    (re.compile(r"\bdocuments\s+create\b"), "Google Doc"),
    (re.compile(r"\bpresentations\s+create\b"), "presentazione Google"),
    (re.compile(r"\bspreadsheets\s+create\b"), "foglio Google"),
    (re.compile(r"\bdrafts\s+create\b"), "bozza di email"),
    (re.compile(r"\bfiles\s+(?:create|copy)\b"), "file su Drive"),
]


def crea_locali():
    """I tuoi script che creano qualcosa online, da ~/.claude/arturo/inventario.local (o dal vecchio
    hooks/inventario.local): righe `<tipo> = <regex>`, la regex
    cercata nel comando Bash (per esempio `Google Doc = duplica_modello\\.py`). # per i commenti; una regex che
    non si compila si salta. Il file si legge come dati."""
    try:
        locale = file_locale("inventario.local", radice_orsa() / "hooks" / "inventario.local")
        with open(locale, encoding="utf-8") as fh:
            testo = fh.read()
    except (OSError, ValueError):
        return []
    out = []
    for riga in testo.splitlines():
        if riga.lstrip().startswith("#") or " = " not in riga:
            continue
        tipo, regex = (x.strip() for x in riga.split(" = ", 1))
        try:
            out.append((re.compile(regex), tipo))
        except re.error:
            continue
    return out


def tipo_bash(cmd, locali):
    if "gws" in cmd:
        for rx, tipo in CREA_BASH:
            if rx.search(cmd):
                return tipo
    for rx, tipo in locali:
        if rx.search(cmd):
            return tipo
    return None


def id_online(risultato, comando=""):
    """Il primo id nel risultato che non sta già nel comando (il modello copiato, la cartella padre)."""
    trovati = RE_ID_JSON.findall(risultato) + RE_ID_URL.findall(risultato)
    if not trovati:
        trovati = re.findall(r"(?<![A-Za-z0-9-])(r-?\d{8,})(?!\d)", risultato)  # id di una bozza Gmail
    return next((i for i in trovati if i not in comando), None)


# --- classificazione --------------------------------------------------------------------------

def sotto(path, radice):
    barre = "/\\" if os.sep == "\\" else "/"  # su Windows i path hanno la barra rovescia
    if os.sep == "\\":  # e maiuscole e minuscole valgono uguale
        path, radice = os.path.normcase(path), os.path.normcase(radice)
    radice = radice.rstrip(barre)
    return path == radice or any(path.startswith(radice + b) for b in barre)

def radici_temporanee():
    """/tmp e simili, più la cartella temporanea del sistema: su Windows è %TEMP%, fuori da /tmp."""
    out = ["/tmp", "/private/tmp", "/var/folders", "/private/var/folders"]
    for v in (tempfile.gettempdir(), os.environ.get("TEMP"), os.environ.get("TMP"), os.environ.get("TMPDIR")):
        if v and os.path.normpath(v) not in out:
            out.append(os.path.normpath(v))
    return out

def volatile(path, home=None):
    """Vero per i path dentro /tmp e simili: si perdono al riavvio. Una HOME che sta lì dentro non lo
    è (i banchi), e nemmeno la cartella temporanea stessa o una che la contiene: stessa regola di
    _temporaneo() in hooks/block-dangerous.py. Su Windows %TEMP% sta dentro la HOME, e resta volatile."""
    if any(sotto(r, path) for r in radici_temporanee()):
        return False
    for r in radici_temporanee():
        if sotto(path, r):
            if home and sotto(home, r) and sotto(path, home):
                continue
            return True
    return False

def scratchpad(path):
    """Lo scratchpad di Claude Code: /tmp/claude-<uid>/… sul Mac, %TEMP%\\claude\\… su Windows."""
    for r in radici_temporanee():
        if sotto(path, r):
            primo = re.split(r"[/\\]", path[len(r.rstrip("/\\")):].lstrip("/\\"))[0]
            if re.fullmatch(r"claude(-\d+)?", primo):
                return True
    return False

def tipo_file(path, byte):
    if os.path.isdir(path):
        return "cartella"
    if byte is not None and byte > PESANTE:
        return "binario pesante"
    ext = os.path.splitext(path)[1].lower()
    for t, s in EST.items():
        if ext in s:
            return t
    return "altro"

def repo_di(path, cache):
    d = path if os.path.isdir(path) else os.path.dirname(path)
    visti = []
    # Ci si ferma alla radice: "/", oppure "C:\" su Windows, dove dirname rende la stessa cartella.
    while d and os.path.dirname(d) != d:
        if d in cache:
            r = cache[d]; break
        visti.append(d)
        if os.path.exists(os.path.join(d, ".git")):
            r = d; break
        d = os.path.dirname(d)
    else:
        r = None
    for v in visti:
        cache[v] = r
    return r

def stato_git(repo, paths):
    """Ritorna {path: pulito|modificato|non tracciato|ignorato}."""
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    # git risponde a barre dritte: su Windows relpath le dà rovesce, e un file in commit in una
    # sottocartella risultava "ignorato" (16/10/2026)
    rel = [os.path.relpath(p, repo).replace(os.sep, "/") for p in paths]
    def git(*a):
        p = subprocess.run(comando_git(repo, *a, "--", *rel), capture_output=True, env=env)
        return p.stdout.decode("utf-8", "replace") if p.returncode == 0 else None
    ls = git("ls-files", "-z")
    st = git("status", "--porcelain=v1", "-z", "--untracked-files=all")
    if ls is None or st is None:
        return {p: "sconosciuto" for p in paths}
    tracciati = {x for x in ls.split("\0") if x}
    stati, voci, k = {}, st.split("\0"), 0
    while k < len(voci):
        v = voci[k]
        if len(v) > 3:
            stati[v[3:]] = v[:2]
            if v[0] in "RC":
                k += 1                      # la voce dopo è il nome vecchio
        k += 1
    out = {}
    for p, r in zip(paths, rel):
        if os.path.isdir(p):
            dentro = [s for s in stati if s == r or s.startswith(r.rstrip("/") + "/")]
            if any(stati[s] == "??" for s in dentro):
                out[p] = "non tracciato"
            elif dentro:
                out[p] = "modificato"
            elif any(t.startswith(r.rstrip("/") + "/") for t in tracciati):
                out[p] = "pulito"
            else:
                out[p] = "ignorato"
        elif r in tracciati:
            out[p] = "modificato" if r in stati else "pulito"
        else:
            out[p] = "non tracciato" if stati.get(r) == "??" else "ignorato"
    return out

def cartelle_lavoro(home):
    """Download, Scrivania e la cartella dei progetti (PROJECTS_BASE, come /inizio)."""
    base = os.environ.get("PROJECTS_BASE") or os.path.join(home, "Documents", "ClaudeCode")
    if base.startswith("~"):
        base = home + base[1:]
    return [os.path.join(home, "Downloads"), os.path.join(home, "Desktop"), os.path.normpath(base)]


NOME_SKILL = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")  # come bin/correzioni.py


def skill_in_uso(sid, radice):
    """L'ultima skill della persona aperta nella sessione, o "". La scrive hooks/estensione-skill.py."""
    try:
        with open(os.path.join(radice, "data", "correzioni", f"{sid}.skill"), encoding="utf-8") as fh:
            nome = fh.read().strip()
    except (OSError, UnicodeDecodeError):
        return ""
    return nome if NOME_SKILL.match(nome) else ""


def skill_del_file(path, claude_dirs):
    """Il nome della skill se il path sta dentro <~/.claude>/skills/<nome>/, altrimenti ""."""
    for c in claude_dirs:
        radice = os.path.join(c, "skills")
        if sotto(path, radice):
            pezzi = [x for x in re.split(r"[/\\]", path[len(radice):]) if x]
            if len(pezzi) > 1:
                return pezzi[0]
    return ""


def proponi(f, home, skill=""):
    p, tipo = f["path"], f["tipo"]
    lavoro = any(sotto(p, d) for d in cartelle_lavoro(home))
    if f.get("nella_skill"):
        return "skill", (f"sta già nella cartella della skill {f['nella_skill']}: la salva la chiusura "
                         "della config; se è un attrezzo, controlla la sua riga in Attrezzi")
    if f["repo"] and f["git"] not in ("ignorato", "sconosciuto"):
        if f["git"] == "pulito":
            return "repo", "già committato nel repo"
        return "repo", "dentro un repo git: va committato per pathspec"
    if tipo == "binario pesante":
        return "resta", "oltre 20 MB: resta dov'è, col path nel CLAUDE.md del progetto"
    if skill and tipo == "codice" and (f["volatile"] or not f["repo"]):
        return "skill", (f"riusabile: cartella della skill {skill}, con una riga in Attrezzi; "
                         "se serve solo oggi, scarto")
    if f["volatile"]:
        if tipo in ("documento", "immagine"):
            return "archivia", "si perde al riavvio: se è un documento che serve, spostalo in una cartella che resta"
        return "scarto", "file temporaneo che si perde al riavvio"
    if tipo in ("documento", "immagine", "testo", "cartella"):
        if lavoro:
            return "archivia", "documento fuori da un repository: va nella cartella del progetto o in una che tieni"
        return "resta", "documento fuori dalle cartelle di lavoro: resta dov'è, l'handoff dice dove"
    if tipo == "codice":
        return "scarto", "codice fuori da un repo: portalo in un repo o scartalo"
    return "resta", "tipo non riconosciuto: decide il modello"

def dimensione(path):
    try:
        if os.path.isdir(path):
            tot, n = 0, 0
            for radice, _, files in os.walk(path):
                for x in files:
                    n += 1
                    if n > 5000:
                        return tot
                    try:
                        tot += os.lstat(os.path.join(radice, x)).st_size
                    except OSError:
                        pass
            return tot
        return os.path.getsize(path)
    except OSError:
        return None

def umano(n):
    if n is None:
        return "-"
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024 or u == "GB":
            return f"{n:.0f} {u}" if u == "B" else f"{n:.1f} {u}".replace(".", ",")
        n /= 1024

# --- raccolta ---------------------------------------------------------------------------------

def trova_transcript(sid, projects):
    principali = sorted(glob.glob(os.path.join(projects, "*", f"{sid}.jsonl")))
    sub = []
    for cart in glob.glob(os.path.join(projects, "*", sid, "subagents")):
        sub += glob.glob(os.path.join(cart, "**", "*.jsonl"), recursive=True)
    return principali, sorted(sub)

def raccogli(sid, projects, home, orsa=None):
    principali, sub = trova_transcript(sid, projects)
    if not principali:
        return None
    inizio = min((t for t in (primo_timestamp(p) for p in principali) if t), default=None)
    ultimo = inizio
    file, spostati, online, irrisolti = {}, {}, [], 0
    locali = crea_locali()

    def aggiungi(path, fonte, agente):
        f = file.setdefault(path, {"fonti": set(), "agenti": set(), "operazioni": 0})
        f["fonti"].add(fonte); f["agenti"].add(agente); f["operazioni"] += 1

    for tr in principali + sub:
        agente = "sessione" if tr in principali else "subagent"
        attesi = {}                                   # tool_use_id -> tipo dell'oggetto online
        cartelle = Cartelle(home)
        for r in leggi_jsonl(tr):
            t = timestamp(r)
            if t and (ultimo is None or t > ultimo):
                ultimo = t
            m = r.get("message")
            if not isinstance(m, dict) or not isinstance(m.get("content"), list):
                continue
            for c in m["content"]:
                if not isinstance(c, dict):
                    continue
                if c.get("type") == "tool_use":
                    nome, inp = c.get("name", ""), c.get("input") or {}
                    if nome in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
                        p = inp.get("file_path") or inp.get("notebook_path")
                        if isinstance(p, str) and (a := assoluto(p, r.get("cwd"))):
                            aggiungi(a, nome, agente)
                            cartelle.vista(os.path.dirname(a))
                    elif nome == "Bash":
                        cmd = inp.get("command") or ""
                        sc, sp, ir = analizza_bash(cmd, r.get("cwd"), home, cartelle=cartelle)
                        irrisolti += ir
                        for p, fonte in sc:
                            aggiungi(p, fonte, agente)
                        for s, d in sp:
                            spostati[s] = d
                        t = tipo_bash(cmd, locali)
                        if t:
                            attesi[c.get("id")] = (t, cmd)
                    else:
                        for chiave, t in CONNETTORI.items():
                            if nome.endswith(chiave):
                                attesi[c.get("id")] = (t, json.dumps(inp, ensure_ascii=False))
                elif c.get("type") == "tool_result" and c.get("tool_use_id") in attesi:
                    t, cmd = attesi.pop(c["tool_use_id"])
                    online.append({"tipo": t, "id": id_online(testo_risultato(c), cmd), "agente": agente})
        # Un comando dopo ha tolto la copia da dentro la cartella: la cartella c'era già.
        for d, dentro in cartelle.smentite.items():
            if d in file:
                vecchio = file.pop(d)
                f = file.setdefault(dentro, {"fonti": set(), "agenti": set(), "operazioni": 0})
                f["fonti"] |= vecchio["fonti"]; f["agenti"] |= vecchio["agenti"]
                f["operazioni"] += vecchio["operazioni"]
            for s in [s for s, dest in spostati.items() if dest == d]:
                spostati[s] = dentro

    # Downloads e Desktop tra l'avvio e l'ultimo record (più 10 minuti): una sessione
    # vecchia non raccoglie i download dei giorni dopo
    if inizio:
        soglia, tetto = inizio.timestamp(), ultimo.timestamp() + 600
        for nome_d in ("Downloads", "Desktop"):
            radice = os.path.join(home, nome_d)
            base = radice.count(os.sep)
            for d, sottocart, files in os.walk(radice):
                sottocart[:] = [s for s in sottocart if not s.startswith(".")
                                and not s.endswith((".app", ".photoslibrary", ".bundle"))]
                if d.count(os.sep) - base >= 2:
                    sottocart[:] = []
                for x in files:
                    if x.startswith(".") or x.endswith((".crdownload", ".part", ".download")):
                        continue
                    p = os.path.join(d, x)
                    try:
                        st = os.stat(p)
                    except OSError:
                        continue
                    if soglia < max(st.st_mtime, getattr(st, "st_birthtime", 0)) <= tetto:
                        aggiungi(p, nome_d, "disco")

    # filtro, esistenza, classificazione
    claude_dirs = {os.path.join(home, ".claude")}
    try:
        claude_dirs.add(os.path.realpath(os.path.join(home, ".claude")))
    except OSError:
        pass
    esclusi = {"~/.claude": 0, "/dev": 0}
    vivi, spariti = [], []
    for p in sorted(file):
        info = file[p]
        reale = os.path.realpath(p)
        nella_skill = skill_del_file(p, claude_dirs) or skill_del_file(reale, claude_dirs)
        if not nella_skill and any(sotto(p, c) or sotto(reale, c) for c in claude_dirs):
            esclusi["~/.claude"] += 1; continue
        if sotto(p, "/dev"):
            esclusi["/dev"] += 1; continue
        base = {"path": p, "fonti": sorted(info["fonti"]), "agenti": sorted(info["agenti"]),
                "operazioni": info["operazioni"]}
        if not os.path.exists(p):
            nota = f"spostato con mv in {spostati[p]}" if p in spostati else "non esiste più"
            spariti.append({**base, "esiste": False, "nota": nota, "volatile": volatile(p, home)})
            continue
        vivi.append({**base, "esiste": True, "nella_skill": nella_skill})

    # sorgenti di mv mai scritte nella sessione: compaiono solo tra gli spariti
    for src, dest in sorted(spostati.items()):
        if src in file or os.path.exists(src) or any(sotto(src, c) for c in claude_dirs) or sotto(src, "/dev"):
            continue
        spariti.append({"path": src, "fonti": ["Bash mv"], "agenti": [], "operazioni": 1, "esiste": False,
                        "nota": f"spostato con mv in {dest}", "volatile": volatile(src, home)})

    cache, per_repo = {}, {}
    for f in vivi:
        f["byte"] = dimensione(f["path"])
        f["tipo"] = tipo_file(f["path"], f["byte"])
        f["repo"] = repo_di(f["path"], cache)
        f["volatile"] = volatile(f["path"], home)
        f["scratchpad"] = scratchpad(f["path"])
        if f["repo"]:
            per_repo.setdefault(f["repo"], []).append(f["path"])
    stati = {}
    for repo, paths in per_repo.items():
        stati.update(stato_git(repo, paths))
    skill = skill_in_uso(sid, orsa or os.path.join(home, ".claude"))
    for f in vivi:
        f["git"] = stati.get(f["path"])
        f["destino"], f["motivo"] = proponi(f, home, skill)
        if f["volatile"]:
            f["nota"] = ("scratchpad" if f["scratchpad"] else "/tmp") + ": si perde al riavvio, destino da decidere"

    for o in online:
        if o["tipo"] == "bozza di email":
            o["destino"], o["motivo"] = "resta", "bozza da mandare: l'handoff dice se è partita o scartata"
        else:
            o["destino"], o["motivo"] = "resta", "creato online: l'handoff dice dove sta"

    return {"sessione": sid, "inizio": inizio.isoformat() if inizio else None, "skill": skill,
            "transcript": principali, "subagent": len(sub), "file": vivi, "online": online,
            "spariti": spariti, "esclusi": esclusi, "non_risolti": irrisolti}

# --- uscita -----------------------------------------------------------------------------------

def stampa(inv, home):
    corto = lambda p: "~" + p[len(home):] if sotto(p, home) else p
    print(f"INVENTARIO SESSIONE {inv['sessione']}")
    print(f"avvio {inv['inizio'] or '?'} · {len(inv['transcript'])} transcript · {inv['subagent']} subagent")
    if inv.get("skill"):
        print(f"skill in uso: {inv['skill']} (uno script riusabile va nella sua cartella)")
    stabili = [f for f in inv["file"] if not f["volatile"]]
    volatili = [f for f in inv["file"] if f["volatile"]]
    def tabella(titolo, righe):
        print(f"\n{titolo} ({len(righe)})")
        if not righe:
            print("  nessuno")
            return
        print(f"  {'DESTINO':<16} {'TIPO':<16} {'DIM':>9}  {'GIT':<14} PATH")
        for f in righe:
            print(f"  {f['destino']:<16} {f['tipo']:<16} {umano(f['byte']):>9}  {(f['git'] or '-'):<14} {corto(f['path'])}")
            print(f"  {'':<16} perché: {f['motivo']} · fonti: {', '.join(f['fonti'])}")
    tabella("FILE", stabili)
    tabella("SCRATCHPAD E /tmp: si perdono al riavvio, destino da decidere", volatili)
    print(f"\nCREATI ONLINE ({len(inv['online'])})")
    if not inv["online"]:
        print("  nessuno")
    for o in inv["online"]:
        print(f"  {o['destino']:<16} {o['tipo']:<16} {o['id'] or '-'}  ({o['motivo']})")
    print(f"\nSPARITI ({len(inv['spariti'])})")
    if not inv["spariti"]:
        print("  nessuno")
    for s in inv["spariti"]:
        print(f"  {corto(s['path'])}  ({s['nota']}{', era in /tmp' if s['volatile'] else ''})")
    e = inv["esclusi"]
    print(f"\nESCLUSI: {e['~/.claude']} in ~/.claude, {e['/dev']} in /dev · path non risolti nei comandi Bash: {inv['non_risolti']}")

TEMPO_MAX = 120  # secondi


def guardiano():
    """Il tetto di tempo interno: un Timer daemon che chiude il processo con 124. Gira anche su Windows,
    dove `timeout` è un altro comando. os._exit perché sys.exit da un thread non ferma il principale."""
    try:
        secondi = float(os.environ.get("INVENTARIO_TIMEOUT") or TEMPO_MAX)
    except ValueError:
        secondi = TEMPO_MAX

    def scade():
        print(f"inventario-sessione: oltre {secondi:g} s, interrotto", file=sys.stderr, flush=True)
        os._exit(124)
    t = threading.Timer(secondi, scade)
    t.daemon = True
    t.start()


def main():
    guardiano()
    ap = argparse.ArgumentParser(description="Inventario dei file prodotti da una sessione Claude Code.")
    ap.add_argument("--session", default=os.environ.get("CLAUDE_CODE_SESSION_ID"))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--projects", help=argparse.SUPPRESS)
    ap.add_argument("--home", help=argparse.SUPPRESS)
    a = ap.parse_args()
    home = os.path.normpath(a.home or os.path.expanduser("~"))
    # Con CLAUDE_CONFIG_DIR le trascrizioni stanno lì (revisione del 4/12/2026, rilievo n. 35): --home resta per i banchi.
    projects = a.projects or (os.path.join(home, ".claude", "projects") if a.home else str(radice_orsa() / "projects"))
    if not a.session:
        print("INVENTARIO: manca l'id di sessione: passa --session o imposta CLAUDE_CODE_SESSION_ID", file=sys.stderr)
        return 2
    # La cartella della persona: quella di --home nei banchi, altrimenti la stessa di bin/correzioni.py.
    orsa = os.path.join(home, ".claude") if a.home else str(os.environ.get("ARTURO_RADICE") or radice_orsa())
    inv = raccogli(a.session, projects, home, orsa)
    if inv is None:
        print(f"INVENTARIO: transcript non trovato per la sessione {a.session} in {projects}", file=sys.stderr)
        return 2
    if a.json:
        json.dump(inv, sys.stdout, ensure_ascii=False, indent=2)
        print()
    else:
        stampa(inv, home)
    return 0

if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252, Claude legge UTF-8
        try:
            flusso.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    sys.exit(main())
