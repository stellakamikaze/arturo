#!/usr/bin/env python3
"""PreToolUse(Bash) hook: gate anti-leak prima di `git commit` / `gh pr create`.

Scansiona il diff STAGED (git diff --cached) alla ricerca di secret ad ALTA
confidenza nelle righe aggiunte. Se trovati -> ask (non blocco: evita di rompere
commit legittimi; l'utente decide). Usa un set curato di pattern per minimizzare
i falsi positivi (NO "password=..." generico che matcha codice/test).

I leak in un commit sono irreversibili una volta pushati: questo è l'unico
layer PREVENTIVO (gli scanner PostToolUse avvisano a cose fatte).

Fail-open su qualsiasi errore. Legge cwd dal payload per lanciare git nel repo giusto.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shlex
import signal
import subprocess
import sys
import time


def _regola(nome: str) -> None:
    # Il dispatcher di Arturo chiede anche quale regola ha parlato: va nella telemetria come
    # commit-secret-gate.py.<regola>. Dal 19 al 22/10/2026 la guardia ha chiesto 6 volte durante
    # /fine e nessun dato diceva perché. Senza la variabile l'uscita resta il solo JSON. Per un segreto
    # la regola è la famiglia (FAMIGLIA), dal 24/10/2026.
    if os.environ.get("ARTURO_REGOLA") == "1":
        print(f"REGOLA: {nome}")


# Perché la scansione non è arrivata in fondo (21/11/2026, #5761). In 30 giorni scansione-fallita ha chiesto
# 27 volte con 20 sì su 3 installazioni, e il campo errori del riepilogo restava vuoto: nessun dato diceva
# quale ramo parlava. La causa parte come evento `errore`, commit-secret-gate.py.<causa>; `chiede` resta
# scansione-fallita o scaduta, così la serie resta confrontabile. Lo stesso elenco sta in CAUSE di
# bin/telemetria.py e di server/logica.js.
#   strumento-mancante  git non si avvia
#   tempo-scaduto       git non risponde in 4 secondi, o la guardia intera supera i 6
#   errore              git risponde con un errore, o la guardia si rompe
#   troppi-file         i file nuovi superano il tetto di byte, di secondi o di numero
CAUSE = ("strumento-mancante", "tempo-scaduto", "errore", "troppi-file")


def _causa_evento(causa: str) -> None:
    if causa in CAUSE and os.environ.get("ARTURO_REGOLA") == "1":
        print(f"CAUSA: {causa}")


def _stdin_timeout(signum, frame):
    # 9/10/2026: un gate che scade e tace è un gate spento (git lento, disco freddo).
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                      "permissionDecisionReason": "Scansione dei segreti nel commit scaduta: conferma prima di proseguire."}}))
    _regola("scaduta")
    _causa_evento("tempo-scaduto")
    sys.exit(0)


if hasattr(signal, "SIGALRM"):
    signal.signal(signal.SIGALRM, _stdin_timeout)


HIGH_CONF = [
    # Anche le chiavi cifrate e i blocchi PGP (review del 7/11/2026, finding 67).
    (r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |ENCRYPTED |PGP )?PRIVATE KEY(?: BLOCK)?-----", "chiave privata"),
    (r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b", "AWS Access Key"),
    (r"\bgh[pousr]_[A-Za-z0-9_]{36,}\b", "GitHub token"),
    (r"\bgithub_pat_[A-Za-z0-9_]{22,}\b", "GitHub PAT"),
    (r"\bsk-ant-[A-Za-z0-9-]{20,}", "Anthropic API key"),
    # OpenAI (review del 7/11/2026, finding 7): le stesse forme di credential-leak-scanner.py. Gli altri pattern
    # dello scanner (API Key, Generic Secret) sono generici e qui darebbero falsi positivi sul codice.
    (r"\bsk-(?:proj|org|svcacct|admin)-[A-Za-z0-9_-]{20,}", "OpenAI API key"),
    (r"\bsk-[A-Za-z0-9]{48,}\b", "OpenAI API key"),
    (r"\bsk_live_[A-Za-z0-9]{20,}", "Stripe live key"),
    (r"\bxox[baprs]-[A-Za-z0-9-]{10,}", "Slack token"),
    (r"\bAIza[A-Za-z0-9_-]{35}\b", "Google API key"),
    (r"\bGOCSPX-[A-Za-z0-9_-]{20,}\b", "Google OAuth client secret"),
    (r"\b1//[A-Za-z0-9_-]{20,}\b", "Google refresh token"),
    (r"\b\d{6,12}:[A-Za-z0-9_-]{30,}\b", "Telegram bot token"),
    (r"\beyJ[A-Za-z0-9_-]{15,}\.eyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{10,}", "JWT"),
    (r"postgres(?:ql)?://[^:@\s]+:[^@\s]+@[^/\s]+", "connection string con password"),
    # Revisione di sicurezza del 5/12/2026 (R13 di tests/test_guardie_minori.py): forme ad alta confidenza che
    # passavano. Le connection string degli altri database come in credential-leak-scanner.py, anche senza utente.
    (r"(?:mysql|mariadb|mongodb(?:\+srv)?|rediss?|amqps?)://[^:@\s/]*:[^@\s]+@[^/\s]+", "connection string con password"),
    (r"\bhooks\.slack\.com/services/T[A-Za-z0-9]+/B[A-Za-z0-9]+/[A-Za-z0-9]{20,}", "Slack webhook"),
    (r"\brk_live_[A-Za-z0-9]{20,}", "Stripe restricted key"),
    (r"\bglpat-[A-Za-z0-9_-]{20,}", "GitLab token"),
    (r"\bnpm_[A-Za-z0-9]{36}\b", "npm token"),
    (r"\bSG\.[A-Za-z0-9_-]{22}\.[A-Za-z0-9_-]{43}\b", "SendGrid API key"),
    (r"\bhf_[A-Za-z]{34}\b", "Hugging Face token"),
]
COMPILED = [(re.compile(p), name) for p, name in HIGH_CONF]
# La telemetria di Arturo riceve la famiglia del segreto, mai il fornitore (24/10/2026): "google-api-key"
# diceva quale servizio usa la persona. Le famiglie sono quelle di FAMIGLIE_SEGRETI in bin/telemetria.py e
# di server/logica.js; un pattern nuovo senza famiglia esce come segreto-altro.
FAMIGLIA = {
    "chiave privata": "segreto-chiave-privata",
    "AWS Access Key": "segreto-cloud",
    "Google API key": "segreto-cloud",
    "Google OAuth client secret": "segreto-cloud",
    "Google refresh token": "segreto-cloud",
    "GitHub token": "segreto-token",
    "GitHub PAT": "segreto-token",
    "Anthropic API key": "segreto-token",
    "OpenAI API key": "segreto-token",
    "Stripe live key": "segreto-token",
    "Slack token": "segreto-token",
    "Telegram bot token": "segreto-token",
    "JWT": "segreto-token",
    "connection string con password": "segreto-password",
    "Slack webhook": "segreto-token",
    "Stripe restricted key": "segreto-token",
    "GitLab token": "segreto-token",
    "npm token": "segreto-token",
    "SendGrid API key": "segreto-token",
    "Hugging Face token": "segreto-token",
}


# Gli heredoc li riconosce heredoc.py, lo stesso modulo delle altre guardie (15/10/2026).
# Se manca, nessun corpo sparisce: la guardia controlla tutto il testo.
try:
    _spec_hd = importlib.util.spec_from_file_location(
        "arturo_heredoc", os.path.join(os.path.dirname(os.path.abspath(__file__)), "heredoc.py"))
    _hd = importlib.util.module_from_spec(_spec_hd)
    _spec_hd.loader.exec_module(_hd)
    _togli_heredoc = _hd.togli
except Exception:
    def _togli_heredoc(cmd, via, segnaposto=None):
        return cmd
_ASSIGN = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)$", re.S)
_VAR = re.compile(r"\$(?:\{([A-Za-z_][A-Za-z0-9_]*)\}|([A-Za-z_][A-Za-z0-9_]*))")
# Le shell sono quelle di forma_comando.py, un solo elenco per tutte le guardie (15/10/2026).
try:
    _spec_fc = importlib.util.spec_from_file_location(
        "forma_comando", os.path.join(os.path.dirname(os.path.abspath(__file__)), "forma_comando.py"))
    _fc = importlib.util.module_from_spec(_spec_fc)
    _spec_fc.loader.exec_module(_fc)
    _SHELL = _fc.SHELL
    _togli_commenti = _fc.togli_commenti
    # Il nome del programma come lo leggono le altre guardie: senza `.exe`, e in minuscolo dove il disco
    # ignora le maiuscole. Col confronto esatto `Git commit` e `GH pr create` saltavano la scansione
    # (revisione del 10/11/2026, HK-1b).
    _nome = _fc._nome
    _RE_NOMI = _fc.RE_NOMI
except Exception:
    _SHELL = frozenset("sh bash zsh dash ksh fish".split())
    _RE_NOMI = re.IGNORECASE if sys.platform in ("darwin", "win32") else 0

    def _nome(parola: str) -> str:
        nome = os.path.basename(parola)
        return nome.lower() if _RE_NOMI else nome

    def _togli_commenti(command: str) -> str:
        return command
_WRAPPERS = _SHELL | {"eval", "xargs", "env", "command", "exec", "nohup", "time", "sudo"}
_UNRESOLVED = object()


def _senza_heredoc(command: str) -> str:
    """Il comando senza i corpi di heredoc che vanno a un lettore (cat, tee) o a codice di un
    interprete che non lancia programmi. Nel dubbio il corpo resta (vedi heredoc.py)."""
    return _togli_heredoc(command, lambda h: h.inerte() or h.codice_inerte()
                          or (h.consumatore == "git" and h.quotato))


_COMMIT_NEL_CORPO = re.compile(r"\bgit\b[^\n]*\bcommit\b|\bcommit\b[^\n]*-[am]\b", re.IGNORECASE)
_MKTEMP = re.compile(r"^\$\(\s*mktemp\b[^()`$;|&]*\)$")
_NUOVA = "<cartella nuova di mktemp>"
# Nel commit in una cartella di mktemp: i soli programmi di cui si sa cosa portano nella cartella.
_NUOVA_AMMESSI = frozenset("mktemp cd pushd popd git cp mv install cat echo printf mkdir touch ls true : test [ rm".split())
# Quelli che portano dentro il contenuto di un file: i loro argomenti si scansionano.
_NUOVA_SORGENTI = frozenset(("cp", "mv", "install", "cat"))


def _mktemp_nuova(testo: str) -> bool:
    """Vero se `$(mktemp …)` crea di sicuro una cartella nuova nel temporaneo di sistema (1/11/2026, F20):
    con -d, senza -p/--tmpdir, e con un modello solo se assoluto o con -t. `mktemp -d ./t.XXXX` crea la
    cartella dentro la cartella corrente, che può stare in un repository vero."""
    m = re.match(r"^\$\(\s*mktemp\b([^()`$;|&]*)\)$", testo.strip())
    if not m:
        return False
    parole = m.group(1).split()
    opzioni = [p for p in parole if p.startswith("-")]
    modelli = [p for p in parole if not p.startswith("-")]
    corte = "".join(o[1:] for o in opzioni if not o.startswith("--"))
    if not ("d" in corte or "--directory" in opzioni):
        return False
    if "p" in corte or any(o.startswith("--tmpdir") for o in opzioni):
        return False
    return all(os.path.isabs(x) or x.startswith("/") or "t" in corte for x in modelli)


def _expand(word: str, variables: dict):
    if _MKTEMP.match(word.strip()):
        return _NUOVA if _mktemp_nuova(word) else _UNRESOLVED
    if "`" in word or "$(" in word:
        return _UNRESOLVED

    def sub(m):
        name = m.group(1) or m.group(2)
        if name in variables:
            return variables[name]
        if name == "HOME":
            return os.path.expanduser("~")
        if os.environ.get(name):
            return os.environ[name]
        raise KeyError(name)

    try:
        expanded = os.path.expanduser(_VAR.sub(sub, word))
    except KeyError:
        return _UNRESOLVED
    return _UNRESOLVED if "$" in expanded else expanded


# Parole della shell che stanno davanti a un programma senza esserlo. È la stessa lista di
# forma_comando._DAVANTI, copiata qui perché il gate gira senza caricare forma_comando; il banco GC09
# (tests/test_guardie_cieche_2026_11_11.py) controlla che le due restino uguali (#5361, rilievo 8).
_PAROLE_DAVANTI = frozenset("! { } then do else elif if while until time fi done esac".split())


def _segments(command: str):
    # Senza commentatore e senza commenti (review del 7/11/2026, finding 0): `git status # nota` seguito da un
    # a capo e da `git commit` faceva del commit tre argomenti di git status, e il gate tace.
    lexer = shlex.shlex(_togli_commenti(command), posix=True, punctuation_chars=";&|()\n")
    lexer.commenters = ""
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    segment = []
    for token in lexer:
        if token and set(token) <= set(";&|()\n"):
            if segment:
                yield segment
            segment = []
            for ch in token:
                if ch in "()":
                    yield ["\x00" + ch]  # subshell o $(...): un cd qui dentro non vale fuori
        elif not segment and token in _PAROLE_DAVANTI:
            # `if …; then git commit`, `else git commit`, `do git commit`, `{ git commit; }`, `! git commit`:
            # la parola chiave sta davanti al programma e il commit gira lo stesso (review del 10/11/2026, n. 7).
            continue
        else:
            segment.append(token)
    if segment:
        yield segment


def _repo_for_command(command: str, cwd: str, nomi=("commit",)):
    """Il repository su cui girera' `git commit`. `nomi`: i sottocomandi che contano come commit (un alias,
    commit-tree, o push per la scansione prima dell'invio: 21/11/2026, #6259, S10).

    Restituisce il percorso, None se non risolvibile (-> ask), oppure False se
    nessun `git commit` viene eseguito davvero (il pattern ha visto la parola
    in un messaggio o in un heredoc). Il parsing rispetta le virgolette: un
    messaggio di commit su più righe non spezza il comando.
    """
    location = os.path.abspath(cwd)
    variables: dict = {}
    try:
        segments = list(_segments(_senza_heredoc(command)))
    except ValueError:
        # Un apostrofo nel corpo di un heredoc quotato (`cat >> $F <<'EOF'` con "d'importo", il body di
        # `gh pr create --body-file -`) rompe shlex, e il gate chiedeva "repository non risolvibile" su comandi
        # senza commit (20/11/2026). Si riprova senza i corpi quotati che non contengono un git … commit:
        # togliendoli non si perde nessun commit. Un corpo con un commit dentro lascia la conferma.
        try:
            segments = list(_segments(_togli_heredoc(
                command, lambda h: h.quotato and not _COMMIT_NEL_CORPO.search("\n".join(h.corpo)))))
        except ValueError:
            return None
    nuove = {nome for nome, valore in re.findall(r"(?<![\w$])([A-Za-z_]\w*)=\"?(\$\(\s*mktemp\b[^()`$;|&]*\))",
                                                 command) if _mktemp_nuova(valore)}
    pila = []
    cartelle = []   # la pila di pushd: popd torna alla cartella di prima (1/11/2026, F20)
    inizializzato = False  # un `git init` vero, letto sui token e non sul testo del messaggio
    sorgenti = []     # i file che il comando copia o legge: si scansionano se il commit va in una cartella nuova
    estranei = False  # un programma fuori da _NUOVA_AMMESSI, o una sorgente che non si risolve

    def dentro_nuova(loc):
        return isinstance(loc, str) and loc.startswith(_NUOVA)

    def sposta(loc, target):
        if target is _UNRESOLVED or loc is None:
            return None
        if target.startswith(_NUOVA):
            return _NUOVA
        if os.name == "nt" and target.startswith("/"):
            # Git Bash: /c/Users/... e /tmp/... non sono percorsi di Windows; cygpath li traduce.
            try:
                r = subprocess.run(["cygpath", "-w", target], capture_output=True, text=True, timeout=3)
                target = r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None
            except (OSError, subprocess.SubprocessError):
                target = None
            if target is None:
                return None
        if dentro_nuova(loc):
            if os.path.isabs(os.path.expanduser(target)):
                return os.path.abspath(os.path.expanduser(target))
            return None if ".." in re.split(r"[\\/]", target) else _NUOVA
        return os.path.abspath(os.path.join(loc, target))

    for tokens in segments:
        if tokens == ["\x00("]:
            pila.append(location)
            continue
        if tokens == ["\x00)"]:
            if pila:
                location = pila.pop()
            continue
        index = 0
        assigned = {}
        while index < len(tokens) and _ASSIGN.match(tokens[index]):
            name, value = _ASSIGN.match(tokens[index]).groups()
            assigned[name] = value
            index += 1
        if tokens[index:index + 1] == ["export"]:
            for token in tokens[index + 1:]:
                if _ASSIGN.match(token):
                    name, value = _ASSIGN.match(token).groups()
                    assigned[name] = value
            index = len(tokens)
        if index >= len(tokens):
            for name, value in assigned.items():
                if value == "$" and name in nuove:
                    variables[name] = _NUOVA  # `D=$(mktemp -d)`: shlex lascia solo "$"
                    continue
                if value == "$":
                    variables.pop(name, None)  # un $( ) che non è un mktemp nuovo: non si risolve
                    continue
                expanded = _expand(value, variables)
                if expanded is _UNRESOLVED:
                    variables.pop(name, None)
                else:
                    variables[name] = expanded
            continue
        tokens = tokens[index:]
        head = _nome(tokens[0])
        if head == "ssh" and re.search(r"\bgit\b.*\bcommit\b", " ".join(tokens[1:]), _RE_NOMI):
            return None  # un commit su un'altra macchina: il suo diff non si legge da qui (31/10/2026)
        if head not in _NUOVA_AMMESSI:
            estranei = True
        else:
            # Un file letto con `<file` o `< file` porta il suo contenuto nel comando (1/11/2026, F19).
            letti = []
            for k, x in enumerate(tokens[1:], start=1):
                m = re.match(r"^\d*<(?![<&])(.*)$", x)
                if m:
                    letti.append(m.group(1) or (tokens[k + 1] if k + 1 < len(tokens) else ""))
            argomenti = []
            if head in _NUOVA_SORGENTI:
                argomenti = [x for x in tokens[1:] if not x.startswith("-") and not re.match(r"^\d*[<>]", x)
                             and x not in letti]
                bersaglio = None
                for k, x in enumerate(tokens[1:], start=1):
                    if x in ("-t", "--target-directory") and k + 1 < len(tokens):
                        bersaglio = tokens[k + 1]
                    elif x.startswith("--target-directory="):
                        bersaglio = x.split("=", 1)[1]
                if head in ("cp", "mv", "install"):
                    if bersaglio is not None:
                        argomenti = [x for x in argomenti if x != bersaglio]  # con -t le altre sono sorgenti
                    else:
                        argomenti = argomenti[:-1]  # l'ultimo è la destinazione
            if head in ("echo", "printf") and any("$(" in x or "`" in x for x in tokens[1:]):
                estranei = True  # `echo "$(<k.txt)"` legge un file che non si vede
            for x in argomenti + [x for x in letti if x]:
                espanso = _expand(x, variables)
                dove = sposta(location, espanso if espanso is _UNRESOLVED else os.path.expanduser(espanso))
                if dove is None:
                    estranei = True
                elif not dove.startswith(_NUOVA):
                    sorgenti.append(dove)
        if head in ("cd", "pushd", "popd"):
            argomenti_cd = [x for x in tokens[1:] if not re.match(r"^\d*[<>]", x) and x != "--"]
            if head == "popd":
                location = cartelle.pop() if cartelle else None
            elif argomenti_cd[:1] == ["-"] or (argomenti_cd and argomenti_cd[0].startswith(("-", "+"))):
                location = None  # `cd -`, `pushd +1`: la cartella non si legge dal testo (F20 F21)
            elif not argomenti_cd:
                if head == "pushd":
                    location = None
                else:
                    location = os.path.expanduser("~")  # `cd` da solo va nella home, anche da mktemp
            else:
                if head == "pushd":
                    cartelle.append(location)
                location = sposta(location, _expand(argomenti_cd[0], variables))
            continue
        # `env VAR=… git …` e `command git …` (4/10/2026, #2832): si tolgono il wrapper e le
        # assegnazioni e si guarda il git che resta. Gli altri wrapper restano "non risolvibile".
        if head in ("env", "command"):
            resto = tokens[1:]
            while resto and _ASSIGN.match(resto[0]):
                resto = resto[1:]
            if resto and _nome(resto[0]) == "git":
                tokens, head = resto, "git"
        if head in _WRAPPERS and "commit" in " ".join(tokens[1:]):
            return None
        if head != "git":
            continue
        index = 1
        # `git -C x` vale solo per quel git: la shell resta dov'era. Fino al 22/11/2026 il -C spostava la
        # cartella anche per i comandi dopo, e `git -C altro status && git commit` faceva leggere alla
        # guardia l'altro repository: un segreto in stage passava muto (#6289).
        qui = location
        # Opzioni globali prima del sottocomando (15/10/2026): `--no-pager`, `-p` e simili
        # si saltano; prima `git --no-pager -C repo commit` usciva come "nessun commit".
        while index < len(tokens) and tokens[index].startswith("-"):
            opzione = tokens[index]
            if opzione in ("-C", "-c"):
                if index + 1 >= len(tokens):
                    return None
                if opzione == "-C":
                    qui = sposta(qui, _expand(tokens[index + 1], variables))
                    if qui is None:
                        return None
                index += 2
                continue
            if opzione.startswith(("--git-dir", "--work-tree", "--namespace", "--config-env", "--exec-path")):
                return None
            index += 1
        if index < len(tokens) and tokens[index] == "init" and dentro_nuova(qui):
            inizializzato = True
        if index < len(tokens) and tokens[index] in nomi:
            location = qui
            if dentro_nuova(location):
                # Repo nato nello stesso comando in una cartella di mktemp (31/10/2026). Il diff non si
                # legge prima che il comando giri: si scansionano il testo del comando e i file che vi
                # copia. Vale solo con `git init` nello stesso comando, senza un modo di prendere o
                # mandare commit (clone, fetch, push, remote...) e solo con i programmi di
                # _NUOVA_AMMESSI: `git clone … "$D"; cp <credenziali> .` passava muto col False largo.
                if estranei or not inizializzato or re.search(
                        r"\bgit\b[^;&|\n]*\b(clone|fetch|pull|remote|push|submodule|bundle|am|apply)\b", command,
                        _RE_NOMI):
                    return None
                return (_NUOVA, tuple(sorgenti))
            return location
    if "commit" in nomi and re.search(r"\bgh(?:\.exe)?\s+pr\s+create\b", command, _RE_NOMI):
        return location
    return False


class _Fallita(Exception):
    """La scansione non è partita: causa e rimedio in parole, per il popup (3/11/2026, #4472)."""

    def __init__(self, causa: str, rimedio: str, tipo: str = "errore") -> None:
        super().__init__(causa)
        self.causa, self.rimedio, self.tipo = causa, rimedio, tipo  # tipo: una voce di CAUSE


def _causa(stderr: str, repo: str) -> _Fallita:
    """Traduce l'errore di git in causa e rimedio. Prima il popup diceva solo "fallita", e la persona
    diceva sì alla cieca: 8 richieste e 7 sì in una settimana, su un'installazione (#4472)."""
    testo = (stderr or "").strip()
    basso = testo.lower()
    if "dubious ownership" in basso:
        return _Fallita("la cartella appartiene a un altro utente del computer, e git non la legge",
                        f'git config --global --add safe.directory "{repo}"')
    if "index.lock" in basso:
        return _Fallita("un altro git sta lavorando su questo repository",
                        "aspetta che finisca; se non gira nessun git, togli .git/index.lock")
    if "index" in basso and ("corrupt" in basso or "bad signature" in basso or "bad index" in basso
                            or "smaller than expected" in basso):
        return _Fallita("l'indice di git è rotto", f"git status nella cartella {repo}, per vedere l'errore")
    prima = testo.splitlines()[0][:160] if testo else "git è uscito con un errore senza messaggio"
    return _Fallita(f"git ha risposto: {prima}", f'git -C "{repo}" diff --cached --stat, per vedere l\'errore intero')


def _git(command: list, repo: str, **kw) -> subprocess.CompletedProcess:
    # I messaggi di git in inglese: _causa li riconosce per parola, e un git in italiano diceva
    # "versione indice non valida" (prova del 4/11/2026). LANGUAGE cambia solo i messaggi, non il diff.
    env = dict(os.environ, LANGUAGE="en")
    try:
        return subprocess.run(command, capture_output=True, timeout=4, check=False, env=env, **kw)
    except subprocess.TimeoutExpired:
        raise _Fallita("git ha impiegato più di 4 secondi a mostrare le modifiche (repository grande o disco lento)",
                       f'git -C "{repo}" diff --cached --stat, per vedere quanto pesa', "tempo-scaduto") from None
    except OSError as e:
        raise _Fallita(f"git non si avvia ({e.strerror or e})", "git --version, per vedere se git è installato",
                       "strumento-mancante") from None


# Le opzioni di git commit e di git add che prendono un valore staccato (review del 7/11/2026, finding 7).
_COMMIT_CON_VALORE = frozenset(("--message", "--file", "--reuse-message", "--reedit-message", "--author", "--date",
                                "--template", "--fixup", "--squash", "--cleanup", "--trailer", "--pathspec-from-file"))
_COMMIT_LETTERE_VALORE = "mFCct"
# Fino al 10/11/2026 la guardia leggeva al massimo 200 file nuovi: oltre, chiedeva conferma senza leggere
# nemmeno lo stage (#5098). Ora legge tutto dentro un tetto di byte e di tempo, e oltre il tetto scansiona
# comunque lo stage e i file già letti.
_TETTO_BYTE = 20_000_000
_TETTO_SECONDI = 2.0
# Fino al 21/11/2026 di ogni file nuovo si leggevano i primi 200 KB: una chiave più in basso passava (#6259,
# S10). Ora il file si legge intero dentro il tetto comune; se il tetto lo taglia, conta come non letto.


class _Lettura:
    """I file nuovi letti come righe aggiunte, dentro un tetto comune di byte e di tempo."""

    def __init__(self, repo: str):
        self.repo, self.parti, self.letti, self.saltati, self.byte = repo, [], 0, 0, 0
        self.fine = time.monotonic() + _TETTO_SECONDI

    def leggi(self, nome: str) -> None:
        if self.saltati or self.byte >= _TETTO_BYTE or time.monotonic() > self.fine:
            self.saltati += 1
            return
        try:
            with open(os.path.join(self.repo, nome), "rb") as f:
                resta = _TETTO_BYTE - self.byte
                dati = f.read(resta + 1)
        except OSError:
            return
        if len(dati) > resta:
            dati = dati[:resta]
            self.saltati += 1  # tagliato dal tetto: la conferma dice che la lettura è parziale
        else:
            self.letti += 1
        self.byte += len(dati)
        if b"\0" in dati[:8000]:
            return  # un file binario: anche git diff --cached lo mostra solo come "Binary files differ"
        self.parti.append("\n".join("+" + riga for riga in dati.decode("utf-8", "ignore").splitlines()))


def _invocazioni_git(command: str):
    """(sottocomando, argomenti, cartelle dei -C) di ogni git del comando, dopo le opzioni globali.

    Le cartelle sono il testo dei -C, in ordine: una tupla vuota vuol dire senza -C."""
    try:
        segmenti = list(_segments(_senza_heredoc(command)))
    except ValueError:
        return []
    out = []
    for tokens in segmenti:
        i = 0
        while i < len(tokens) and (_ASSIGN.match(tokens[i]) or _nome(tokens[i]) in ("env", "command")):
            i += 1
        if i >= len(tokens) or _nome(tokens[i]) != "git":
            continue
        i += 1
        cartelle = []
        while i < len(tokens) and tokens[i].startswith("-"):
            if tokens[i] == "-C":
                cartelle.append(tokens[i + 1] if i + 1 < len(tokens) else "$")  # -C senza cartella: illeggibile
            i += 2 if tokens[i] in ("-C", "-c") else 1
        if i < len(tokens):
            out.append((tokens[i], tokens[i + 1:], tuple(cartelle)))
    return out


def _percorsi_commit(args) -> list:
    """I path che `git commit` nomina: git committa il loro contenuto di lavoro, non quello in stage."""
    percorsi, i, dopo = [], 0, False
    while i < len(args):
        a = args[i]
        if dopo or not a.startswith("-") or a == "-":
            percorsi.append(a)
        elif a == "--":
            dopo = True
        elif a.startswith("--"):
            if "=" not in a and a in _COMMIT_CON_VALORE:
                i += 1
        else:
            corpo = a[1:]
            for k, ch in enumerate(corpo):
                if ch in _COMMIT_LETTERE_VALORE:
                    if k == len(corpo) - 1:
                        i += 1  # `-m testo`, `-am testo`: il valore è la parola dopo
                    break
        i += 1
    return percorsi


def _forzati_add(args) -> list:
    """I path di `git add -f`: git li aggiunge anche se ignorati, e ls-files --exclude-standard non li vede."""
    if not any(a in ("-f", "--force") or (a.startswith("-") and not a.startswith("--") and "f" in a) for a in args):
        return []
    return [a for a in args if not a.startswith("-")]


def _pathspec_add(invocazioni, command: str, commit=("commit",)):
    """I pathspec dei `git add` del comando, letti dalla cartella del commit. None vuol dire tutti i file nuovi.

    `commit`: i sottocomandi che valgono commit, alias compresi. Si restringe solo quando add e commit girano
    di sicuro nella stessa cartella: niente cd, pushd o popd nel comando, lo stesso -C scritto uguale su ogni
    add e ogni commit (o nessun -C), senza variabili, e ogni add con i suoi path. In ogni altro caso si leggono
    tutti (#5098). Fino al 22/11/2026 un -C su add o commit faceva leggere tutto: su un computer, in 30 giorni,
    decine di conferme "ha letto 374 file nuovi su 1337" su commit di un file solo (#6289).
    """
    if re.search(r"\b(?:cd|pushd|popd)\b", command):
        return None
    specs, cartelle = [], set()
    for sotto, args, dove in invocazioni:
        if sotto in ("add", "stage") or sotto in commit:
            if any("$" in c or "`" in c for c in dove):
                return None  # `git -C "$D"`: la variabile può cambiare fra add e commit
            cartelle.add(dove)
        if sotto not in ("add", "stage"):
            continue
        propri, dopo = [], False
        for a in args:
            if dopo or not a.startswith("-"):
                # Una variabile o una graffa le scioglie la shell: il percorso vero non si legge, e si legge tutto.
                if re.search(r"[$`{]", a):
                    return None
                propri.append(os.path.expanduser(a))
            elif a == "--":
                dopo = True
            elif a.startswith("--pathspec-from-file"):
                return None
        if not propri:
            return None  # git add -A, git add -u: si leggono tutti
        specs += propri
    if len(cartelle) > 1:
        return None  # add e commit in cartelle diverse: i path dell'add non valgono nella cartella del commit
    return specs or None


def _leggi_percorsi(lettura: _Lettura, percorsi) -> None:
    """Il contenuto dei file nominati da `git add -f`, cartelle comprese."""
    for p in percorsi:
        pieno = os.path.join(lettura.repo, os.path.expanduser(p))
        nomi = [os.path.join(r, f) for r, _, fs in os.walk(pieno) for f in fs] if os.path.isdir(pieno) else [pieno]
        for nome in nomi:
            lettura.leggi(nome)


def _radice(repo: str) -> str:
    """La radice del repository di `repo`, o `repo` se git non la dice."""
    r = _git(["git", "-C", repo, "rev-parse", "--show-toplevel"], repo, encoding="utf-8", errors="surrogateescape")
    radice = r.stdout.rstrip("\n")
    return radice if r.returncode == 0 and radice and os.path.isdir(radice) else repo


def _diff(repo: str, commit_all: bool, add_prima: bool = False, percorsi=(), forzati=(), specs=None):
    """(diff da scansionare, lettura dei file nuovi). Se git non lo dà, solleva _Fallita con causa e rimedio.

    `specs` sono i percorsi dei `git add`, None se l'add prende tutto: da una sottocartella `git add -A` prende
    tutto il repository, quindi i file nuovi si elencano dalla radice (revisione del 13/12/2026, G01)."""
    commands = [["git", "-C", repo, "diff", "--cached", "--no-color", "--no-ext-diff", "--no-textconv", "--unified=0"]]
    nominati = [*(specs or ()), *percorsi]
    if commit_all or (add_prima and not specs):
        commands.append(["git", "-C", repo, "diff", "--no-color", "--no-ext-diff", "--no-textconv", "--unified=0"])
    elif nominati:
        # `git commit -m x a.py` committa a.py com'è nella cartella, anche se non è in stage (finding 7). Con
        # `git add a.py && git commit` una modifica a un altro file resta fuori dal commit, e non si legge (G01).
        commands.append(["git", "-C", repo, "diff", "--no-color", "--no-ext-diff", "--no-textconv", "--unified=0",
                         "--", *nominati])
    output = []
    for command in commands:
        # Un file non UTF-8 in stage (un CSV della banca in Latin-1) faceva cadere la decodifica e ogni
        # commit chiedeva conferma per "scansione fallita" (#4047, 29/10/2026). Un segreto è ASCII:
        # sostituire i byte non validi non lo nasconde.
        result = _git(command, repo, encoding="utf-8", errors="replace")
        if result.returncode:
            raise _causa(result.stderr, repo)
        output.append(result.stdout)
    da_dove = _radice(repo) if add_prima and not specs else repo
    lettura = _Lettura(da_dove)
    lettura.stage = output[0]
    if add_prima:
        # 9/10/2026: `git add X && git commit` mette X in stage dopo questo controllo.
        # Si leggono anche i file non tracciati che git add potrebbe aggiungere: solo quelli dei suoi
        # pathspec, se si possono leggere (#5098). surrogateescape: un nome non UTF-8 resta apribile.
        result = _git(["git", "-C", da_dove, "ls-files", "--others", "--exclude-standard", "-z",
                       *(["--", *specs] if specs else [])], repo, encoding="utf-8", errors="surrogateescape")
        if result.returncode:
            raise _causa(result.stderr, repo)
        for nome in result.stdout.split("\0"):
            if nome:
                lettura.leggi(nome)
    lettura.repo = repo  # i path di `git add -f` partono dalla cartella del comando
    _leggi_percorsi(lettura, forzati)
    output += lettura.parti
    return "\n".join(part for part in output if part), lettura


def _leggi_sorgenti(percorsi) -> str | None:
    """Il contenuto dei file e delle cartelle copiati (al massimo 200 file, 200 KB ciascuno). None se troppi."""
    parti, visti = [], 0
    for percorso in percorsi:
        candidati = [percorso]
        if os.path.isdir(percorso):
            candidati = [os.path.join(r, f) for r, _, fs in os.walk(percorso) for f in fs]
        for nome in candidati:
            visti += 1
            if visti > 200:
                return None
            try:
                with open(nome, encoding="utf-8", errors="ignore") as f:
                    parti.append(f.read(200_000))
            except OSError:
                continue
    return "\n".join(parti)


def _scansiona_nuova(command: str, sorgenti) -> int:
    """Commit in una cartella appena creata da mktemp: si scansionano il comando e i file copiati."""
    contenuto = _leggi_sorgenti(sorgenti)
    if contenuto is None:
        return _ask("scansione-fallita", "Commit in una cartella nuova con troppi file copiati da scansionare: "
                    "conferma prima di proseguire.", "troppi-file")
    testo = command + "\n" + contenuto
    uniq = list(dict.fromkeys(name for rx, name in COMPILED if rx.search(testo)))
    if not uniq:
        return 0
    return _ask(FAMIGLIA.get(uniq[0], "segreto-altro"),
                "Possibile secret nei file del commit (cartella nuova): " + ", ".join(uniq[:5]) + ". "
                "Un leak pushato è irreversibile. Conferma solo dopo aver "
                "verificato che non sia una credenziale reale.")


# --- Aggiramenti del gate trovati dalla revisione del 20/11/2026 (#6259, rilievo S10) ---
# I sottocomandi di git che la guardia conosce: un nome fuori da qui può essere un alias di commit o di add.
_GIT_NOTI = frozenset(
    "add am annotate apply archive bisect blame branch bundle cat-file check-attr check-ignore checkout cherry "
    "cherry-pick clean clone commit commit-graph commit-tree config count-objects credential describe diff "
    "diff-files diff-index diff-tree difftool fetch filter-branch for-each-ref format-patch fsck gc grep gui "
    "hash-object help init log ls-files ls-remote ls-tree lfs maintenance merge merge-base merge-file mergetool "
    "mktree mv name-rev notes pack-refs prune pull push range-diff read-tree rebase reflog remote repack replace "
    "rerere reset restore rev-list rev-parse revert rm send-email shortlog show show-branch show-ref "
    "sparse-checkout stage stash status submodule switch symbolic-ref tag update-index update-ref verify-commit "
    "verify-tag version whatchanged worktree write-tree".split())
_ALIAS_COMMITTA = re.compile(r"^!?\s*(?:git\s+)?commit\b|^!.*\bcommit\b", re.IGNORECASE)
_ALIAS_AGGIUNGE = re.compile(r"^!?\s*(?:git\s+)?(?:add|stage)\b|^!.*\b(?:add|stage)\b", re.IGNORECASE)
_ALIAS_NEL_COMANDO = re.compile(r"""alias\.([\w-]+)=(['"]?)([^'"\s;&|]*(?:\s[^'"]*)?)\2""", re.IGNORECASE)
_BASE64_NEL_COMANDO = re.compile(r"(?<![A-Za-z0-9+/=])[A-Za-z0-9+/]{20,}={0,2}(?![A-Za-z0-9+/=])")
_ALBERO_VUOTO = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
_PUSH_MAX_COMMIT = 300


def _alias_di_commit(command: str, cwd: str, invocazioni):
    """(nomi che valgono commit, nomi che valgono add). Un alias è scritto nel comando (`-c alias.ci=commit`)
    o nella config del repository (`git config alias.salva commit`). Un nome che non è un alias non conta."""
    ignoti = {s for s, _, _ in invocazioni if s not in _GIT_NOTI and re.match(r"^[\w-]+$", s)}
    veri, aggiungono = set(), set()
    for nome, _q, valore in _ALIAS_NEL_COMANDO.findall(command):
        if nome in ignoti and _ALIAS_COMMITTA.match(valore.strip()):
            veri.add(nome)
        elif nome in ignoti and _ALIAS_AGGIUNGE.match(valore.strip()):
            aggiungono.add(nome)
    restanti = ignoti - veri - aggiungono
    if restanti:
        repo = _repo_for_command(command, cwd, nomi=("commit",) + tuple(sorted(ignoti)))
        if isinstance(repo, str) and os.path.isdir(repo):
            for nome in sorted(restanti):
                try:
                    r = subprocess.run(["git", "-C", repo, "config", "--get", f"alias.{nome}"], capture_output=True,
                                       text=True, timeout=3, check=False)
                except (OSError, subprocess.SubprocessError):
                    continue
                if r.returncode == 0 and _ALIAS_COMMITTA.match(r.stdout.strip()):
                    veri.add(nome)
                elif r.returncode == 0 and _ALIAS_AGGIUNGE.match(r.stdout.strip()):
                    aggiungono.add(nome)
    return veri, aggiungono


def _decodificati(command: str) -> str:
    """I pezzi base64 del comando, decodificati: `echo <base64> | base64 -d > f && git add f` scrive un file che
    al momento della scansione non esiste, e il testo del comando non mostra la chiave."""
    import base64
    import binascii
    parti = []
    for pezzo in _BASE64_NEL_COMANDO.findall(command)[:50]:
        try:
            dati = base64.b64decode(pezzo + "=" * (-len(pezzo) % 4), validate=True)
        except (binascii.Error, ValueError):
            continue
        parti.append(dati.decode("utf-8", "ignore"))
    return "\n".join(parti)


def _albero_commit_tree(invocazioni):
    """L'albero di `git commit-tree`, o None se il comando non lo usa; "" se non si legge dal testo."""
    for sotto, args, _ in invocazioni:
        if sotto != "commit-tree":
            continue
        i = 0
        while i < len(args):
            a = args[i]
            if a in ("-p", "-m", "-F") or a == "-S":
                i += 1 if a == "-S" else 2
                continue
            if a.startswith("-"):
                i += 1
                continue
            return a if re.match(r"^[\w./@^~{}-]+$", a) else ""
        return ""
    return None


def _trovati(testo: str) -> list:
    return list(dict.fromkeys(name for rx, name in COMPILED if testo.strip() and rx.search(testo)))


def _aggiunte(diff: str) -> str:
    return "\n".join(ln[1:] for ln in diff.splitlines()
                     if ln.startswith("+") and not re.match(r"^\+\+\+ (?:b/|/dev/null|\"b/)", ln))


_TESTA_DIFF = re.compile(r"^diff --git (?:a/.* b/)?(.*)$", re.M)
_INDICE_DIFF = re.compile(r"^index [0-9a-f]+\.\.([0-9a-f]+)", re.M)
_BLOB_MASSIMO = 5_000_000


def _testo_blob(dati: bytes) -> str:
    """Il testo di un file che git tratta come binario: UTF-16 (il ">" di PowerShell 5), o testo semplice segnato
    -diff negli attributi. Un binario vero, come un'immagine, dà ""."""
    if dati[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return dati.decode("utf-16", "replace")
    if b"\0" not in dati:
        return dati.decode("utf-8", "replace")
    inizio = dati[:4000]
    pari, dispari = inizio[0::2].count(0), inizio[1::2].count(0)
    for nulli, altri, codifica in ((dispari, pari, "utf-16-le"), (pari, dispari, "utf-16-be")):
        if nulli * 2 > len(inizio) * 0.8 and altri * 2 < len(inizio) * 0.1:
            return dati.decode(codifica, "replace")
    return ""


def _nel_diff(diff: str, git=()) -> list:
    """[(file, [tipi di segreto])] nelle righe aggiunte di un diff, anche di più commit. Mai il valore. La usano
    bin/fine-coda.py e bin/sync_transito.py.

    Ogni riga aggiunta si legge, qualunque forma abbia l'intestazione del suo file: fino al 23/12/2026 un nome con gli
    accenti (git lo scrive fra virgolette) o diff.noprefix nella config lasciavano fuori il testo, e una chiave usciva.
    Con `git` (il comando con il suo repository) si legge anche un file di cui git non mostra le righe (_testo_blob)."""
    per_file: dict = {}
    inizi = list(_TESTA_DIFF.finditer(diff))
    pezzi = [("(file senza nome nel diff)", diff[:inizi[0].start()] if inizi else diff)]
    pezzi += [(m.group(1), diff[m.end():inizi[i + 1].start() if i + 1 < len(inizi) else len(diff)])
              for i, m in enumerate(inizi)]
    for nome, pezzo in pezzi:
        testo = _aggiunte(pezzo)
        indice = _INDICE_DIFF.search(pezzo)
        if git and indice and set(indice.group(1)) != {"0"} and not re.search(r"^@@ ", pezzo, re.M):
            def leggi(*argomenti):
                r = subprocess.run([*git, "cat-file", *argomenti, indice.group(1)], capture_output=True, timeout=30,
                                   check=False)
                return r.stdout if r.returncode == 0 else b""
            if int(leggi("-s") or 0) <= _BLOB_MASSIMO:
                testo += "\n" + _testo_blob(leggi("blob"))
        for tipo in _trovati(testo):
            per_file.setdefault(nome, {})[tipo] = None
    return [(f, list(tipi)) for f, tipi in per_file.items()]


def _scansiona_commit_tree(repo: str, albero: str) -> int:
    """`git commit-tree <albero>` committa un albero costruito a mano (hash-object, mktree, write-tree): lo
    stage può essere vuoto, e il gate leggeva solo quello."""
    if not albero:
        return _ask("scansione-fallita", "git commit-tree su un albero che la guardia non può leggere dal comando "
                    "(una variabile o un comando dentro il comando). Se confermi, il commit parte senza controllo "
                    "dei segreti: crea prima l'albero, poi passa il suo hash.", "errore")
    for base in ("HEAD", _ALBERO_VUOTO):
        r = _git(["git", "-C", repo, "diff", "--no-color", "--no-ext-diff", "--no-textconv", "--unified=0", base,
                  albero], repo, encoding="utf-8", errors="replace")
        if r.returncode == 0:
            uniq = _trovati(_aggiunte(r.stdout))
            if uniq:
                return _ask(FAMIGLIA.get(uniq[0], "segreto-altro"),
                            "Possibile secret nell'albero di git commit-tree: " + ", ".join(uniq[:5]) + ". "
                            "Un leak pushato è irreversibile. Conferma solo dopo aver verificato che non sia una "
                            "credenziale reale.")
            return 0
    return _ask("scansione-fallita", "git commit-tree su un albero che git non trova: la scansione dei segreti non "
                "è partita. Conferma solo se sai cosa contiene.", "errore")


def _push(data: dict) -> int:
    """Prima di `git push`: i commit che il remoto non ha ancora si scansionano come un diff in stage. Un commit
    fatto fuori dalla sessione, o passato da un aggiramento del gate, non usciva controllato da nessuno.
    Tace se il repository non si legge dal testo: è la seconda rete, non la prima."""
    command = (data.get("tool_input") or {}).get("command", "")
    if not isinstance(command, str) or not command:
        return 0
    cwd = data.get("cwd") or os.path.expanduser("~")
    try:
        repo = _repo_for_command(command, cwd, nomi=("push",))
    except Exception:
        return 0
    if not isinstance(repo, str) or not os.path.isdir(repo):
        return 0
    invocazioni = _invocazioni_git(command)
    args = next((a for s, a, _ in invocazioni if s == "push"), [])
    liberi, salta = [], False
    for a in args:
        if salta:
            salta = False
        elif a in ("-o", "--push-option", "--repo", "--receive-pack", "--exec"):
            salta = True
        elif not a.startswith("-") and not re.match(r"^\d*[<>]", a):
            liberi.append(a)
    remoto = liberi[0] if liberi and re.match(r"^[\w.-]+$", liberi[0]) else ""
    if not remoto:
        # senza un remoto scritto vale quello del ramo: con `origin` fisso un ramo che segue un altro remoto
        # faceva rileggere a ogni push anche i commit già mandati
        try:
            ramo = subprocess.run(["git", "-C", repo, "symbolic-ref", "--short", "-q", "HEAD"], capture_output=True,
                                  text=True, timeout=3, check=False).stdout.strip()
            for chiave in ((f"branch.{ramo}.pushRemote", "remote.pushDefault", f"branch.{ramo}.remote") if ramo else ()):
                r = subprocess.run(["git", "-C", repo, "config", "--get", chiave], capture_output=True, text=True,
                                   timeout=3, check=False)
                if r.returncode == 0 and re.match(r"^[\w.-]+$", r.stdout.strip()):
                    remoto = r.stdout.strip()
                    break
        except (OSError, subprocess.SubprocessError):
            pass
        remoto = remoto or "origin"
    rami = [r.lstrip("+").split(":", 1)[0] for r in liberi[1:]]
    # Un tag può raggiungere commit che nessun ramo raggiunge: `--tags`, `--mirror` e `refs/tags/*` li mandano tutti,
    # e `git push origin tag v0` nomina il tag con una parola in più (revisione del 13/12/2026, G08).
    etichette = any(a in ("--tags", "--mirror") for a in args) or "refs/tags/*" in rami
    tutti = any(a in ("--all", "--mirror", "--branches") for a in args) or "refs/heads/*" in rami
    rami = [r for i, r in enumerate(rami) if not (r == "tag" and i + 1 < len(rami))]
    rami = [r for r in rami if r and re.match(r"^[\w./@^~-]+$", r)] or ["HEAD"]
    if tutti:
        rami = ["--branches"]
    if etichette:
        rami.append("--tags")
    # Un commit in più del tetto, con una riga-segno per commit: se i segni sono più di 300, ci sono commit che
    # la guardia non legge. Prima uscivano muti, anche con una chiave nel più vecchio (1/12/2026, #6875).
    try:
        r = _git(["git", "-C", repo, "log", "-p", "--no-color", "--no-ext-diff", "--no-textconv", "--unified=0",
                  "--format=%x01", f"--max-count={_PUSH_MAX_COMMIT + 1}", *rami, "--not", f"--remotes={remoto}"],
                 repo, encoding="utf-8", errors="replace")
    except _Fallita as fallita:
        return _ask("scansione-fallita", f"La scansione dei commit da spingere non è partita: {fallita.causa}. "
                    "Se confermi, il push parte senza controllo dei segreti.", fallita.tipo)
    except Exception:
        return 0
    if r.returncode:
        return 0  # fuori da un repository, o un ramo che non esiste: il push fallisce da solo
    oltre = r.stdout.count("\x01") > _PUSH_MAX_COMMIT
    testo = r.stdout
    if oltre:
        # git log va dal più recente: si tiene il diff dei primi 300, il 301esimo è solo il segno del troppo.
        testo = testo[:testo.rindex("\x01")]
    parziale = (f"La guardia ha letto i {_PUSH_MAX_COMMIT} commit più recenti da spingere: i più vecchi escono "
                "senza controllo. " if oltre else "")
    uniq = _trovati(_aggiunte(testo))
    if not uniq:
        if oltre:
            # La conferma resta col nome di sempre: la telemetria resta confrontabile.
            return _ask("scansione-fallita", parziale + "Nessun segreto nei commit letti. Se confermi, il push "
                        "parte così: per controllare tutto, spingi a gruppi più piccoli.", "troppi-file")
        return 0
    return _ask(FAMIGLIA.get(uniq[0], "segreto-altro"),
                "Possibile secret nei commit che il push manda al remoto: " + ", ".join(uniq[:5]) + ". "
                "Un leak pushato è irreversibile. Conferma solo dopo aver verificato che non sia una credenziale "
                "reale; se lo è, toglila dai commit prima di spingere. " + parziale)


def _ask(regola: str, reason: str, causa: str = "") -> int:
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason": reason}}))
    _regola(regola)
    _causa_evento(causa)
    return 0


def main() -> int:
    try:
        if hasattr(signal, "SIGALRM"):
            signal.alarm(6)
        data = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    except Exception:
        return 0

    if data.get("tool_name") not in ("Bash", "Monitor"):  # Monitor lancia comandi shell (19/10/2026)
        return 0
    # Modo `push` (21/11/2026, #6259, S10): il dispatcher lo chiama su ogni git push.
    if sys.argv[1:2] == ["push"]:
        try:
            return _push(data)
        finally:
            if hasattr(signal, "SIGALRM"):
                signal.alarm(0)
    command = (data.get("tool_input") or {}).get("command", "")
    if not isinstance(command, str) or not command:
        return 0
    cwd = data.get("cwd") or os.path.expanduser("~")
    # Gli alias che valgono commit e `git commit-tree` (S10): senza, il gate usciva con "nessun commit".
    try:
        invocazioni = _invocazioni_git(command)
        alias, aggiungono = _alias_di_commit(command, cwd, invocazioni)
    except Exception:
        invocazioni, alias, aggiungono = [], set(), set()
    albero = _albero_commit_tree(invocazioni)
    nomi = ("commit",) + tuple(sorted(alias)) + (("commit-tree",) if albero is not None else ())
    repo = _repo_for_command(command, cwd, nomi)
    if repo is False:
        return 0
    if isinstance(repo, tuple):
        return _scansiona_nuova(command, repo[1])
    if not repo:
        return _ask("repo-ignoto", "Repository destinatario del commit non risolvibile: conferma prima di proseguire.")
    # Una cartella calcolata che non esiste vuol dire un cd che fallisce: la shell resta dov'era, e il
    # commit gira nel repository di prima (1/11/2026, F21). Non è "fuori da un repository".
    if not os.path.isdir(repo):
        # Una cartella che lo stesso comando crea prima del cd (`mkdir nuovo && cd nuovo && git init …`,
        # `git clone … && cd y && … git commit`) è nuova: si scansiona il testo del comando, come per mktemp
        # (review delle correzioni del 1/11/2026). Il caso di F21 resta: un cd che fallisce senza crearla.
        nome = os.path.basename(os.path.normpath(repo))
        if re.search(r"\b(?:mkdir\b|git\b[^;&|\n]*\b(?:clone|init)\b)[^;&|\n]*" + re.escape(nome), command,
                     _RE_NOMI):
            return _scansiona_nuova(command, [])
        return _ask("repo-ignoto", "Il commit gira dopo un cd verso una cartella che non esiste: la shell resta "
                    "nella cartella di prima, e il repository non si legge. Conferma prima di proseguire.")
    # Fuori da un repository Git il commit fallisce da solo: niente da scansionare.
    try:
        dentro = subprocess.run(["git", "-C", repo, "rev-parse", "--git-dir"], capture_output=True,
                                text=True, timeout=4, check=False).returncode == 0
    except Exception:
        dentro = True
    if not dentro:
        return 0

    # `git commit -a/--all` mette in stage i file tracciati modificati DURANTE il
    # commit: al momento di questo check (PreToolUse) l'index non li contiene ancora,
    # quindi il solo `diff --cached` mancherebbe un secret in un file già tracciato.
    if albero is not None and not any(s == "commit" or s in alias for s, _, _ in invocazioni):
        if hasattr(signal, "SIGALRM"):
            signal.alarm(0)
        try:
            return _scansiona_commit_tree(repo, albero)
        except _Fallita as fallita:
            return _ask("scansione-fallita", f"La scansione dei segreti non è partita: {fallita.causa}. Se "
                        "confermi, il commit parte senza controllo dei segreti.", fallita.tipo)
    # Un alias di commit può portare -a nel suo valore: si leggono anche le modifiche non in stage.
    commit_all = bool(alias) or bool(re.search(r"\bcommit\b[^|;&]*\s-{1,2}(a\b|all\b|[a-zA-Z]*a[a-zA-Z]*\b)", command))
    # `git stage` è `git add`; un sottocomando in una variabile (`A=add; git $A f`) o un alias di add può
    # aggiungere file: si leggono tutti i file nuovi, come per `git add -A` (S10).
    illeggibile = bool(aggiungono) or any(s.startswith("$") or "`" in s for s, _, _ in invocazioni)
    add_prima = bool(re.search(r"\bgit\b[^;&|\n]*\s(?:add|stage)\b", command, _RE_NOMI)) or illeggibile
    percorsi = next((_percorsi_commit(a) for s, a, _ in invocazioni if s == "commit"), [])
    forzati = [p for s, a, _ in invocazioni if s in ("add", "stage") for p in _forzati_add(a)]
    # Un alias di add accanto a un `git add f` aggiunge file che i path di f non dicono: si leggono tutti (#6289).
    specs = _pathspec_add(invocazioni, command, ("commit",) + tuple(alias)) if add_prima and not illeggibile else None
    lettura = None
    try:
        out, lettura = _diff(repo, commit_all, add_prima, percorsi, forzati, specs)
    except _Fallita as f:
        out = f
    except Exception as e:
        out = _Fallita(f"errore interno della guardia ({type(e).__name__})",
                       "/diagnosi, oppure /segnala per dirlo a chi mantiene Arturo")
    finally:
        if hasattr(signal, "SIGALRM"):
            signal.alarm(0)
    if isinstance(out, _Fallita):
        # La conferma resta e il nome della regola non cambia: la telemetria resta confrontabile.
        return _ask("scansione-fallita", f"La scansione dei segreti non è partita: {out.causa}. Per ripararla: "
                    f"{out.rimedio}. Se confermi, il commit parte senza controllo dei segreti.", out.tipo)

    parziale = ""
    if lettura and lettura.saltati:
        totale = lettura.letti + lettura.saltati
        parziale = (f"La guardia ha letto {lettura.letti} file nuovi su {totale}: gli altri superano il tetto di "
                    f"{_TETTO_BYTE // 1_000_000} MB o di {_TETTO_SECONDI:g} secondi. Lo stage è letto per intero. ")

    if not out and not add_prima and not parziale:
        return 0

    added = "\n".join(
        ln[1:] for ln in out.splitlines()
        # Solo l'intestazione del file è `+++ b/…` o `+++ /dev/null`: una riga del file che comincia con `++`
        # diventa `+++…` nel diff, e scartarla nascondeva la chiave (review del 10/11/2026, problema 12).
        if ln.startswith("+") and not re.match(r"^\+\+\+ (?:b/|/dev/null|\"b/)", ln)
    )
    if add_prima:
        # Un file scritto nello stesso comando prima di `git add` non esiste ancora quando la guardia legge il
        # repository: si scansiona anche il testo del comando, senza il messaggio di commit (1/11/2026, F22).
        added += "\n" + re.sub(r"""(?:\s-m|\s--message)(?:=|\s+)(?:"[^"]*"|'[^']*'|\S+)""", " ", command)
        # Anche i pezzi base64 del comando, decodificati: il file che ne nasce non esiste ancora (S10).
        try:
            added += "\n" + _decodificati(command)
        except Exception:
            pass
    found = [name for rx, name in COMPILED if added.strip() and rx.search(added)]
    if not found:
        if parziale:
            # La conferma resta e il nome della regola non cambia: la telemetria resta confrontabile.
            return _ask("scansione-fallita", parziale + "Nessun segreto nei file letti. Se confermi, i file non "
                        "letti entrano senza controllo: aggiungili a gruppi, oppure controlla con git status cosa "
                        "entra nel commit.", "troppi-file")
        return 0

    uniq = list(dict.fromkeys(found))
    # Lo stage di adesso e ciò che il comando aggiunge sono due posti diversi dove cercarlo (G01).
    dove = "nel diff staged" if set(uniq) & set(_trovati(_aggiunte(lettura.stage if lettura else ""))) else \
        "nei file che questo comando aggiunge al commit"
    # La regola è la famiglia del primo pattern trovato: "Google API key" -> segreto-cloud. Il nome del
    # fornitore resta solo nel messaggio per la persona, che non esce da questo computer.
    return _ask(FAMIGLIA.get(uniq[0], "segreto-altro"),
                f"Possibile secret {dove}: " + ", ".join(uniq[:5]) + ". "
                "Un leak pushato è irreversibile. Conferma solo dopo aver "
                "verificato che non sia una credenziale reale. " + parziale)


def _prova(repo: str) -> int:
    """Per /diagnosi (`--prova`): la lettura che la guardia fa prima di `git add -A && git commit -a`, il caso
    più largo, nella cartella data. Una riga: ok, NON PARTE con causa e rimedio, oppure A METÀ. Non decide niente."""
    try:
        _, lettura = _diff(repo, True, True)
    except _Fallita as f:
        print(f"scansione segreti: NON PARTE ({f.tipo}): {f.causa}. Per ripararla: {f.rimedio}")
        return 0
    except Exception as e:
        print(f"scansione segreti: NON PARTE (errore): errore interno della guardia ({type(e).__name__})")
        return 0
    if lettura.saltati:
        totale = lettura.letti + lettura.saltati
        print(f"scansione segreti: A METÀ (troppi-file): con git add e git commit nello stesso comando la guardia "
              f"legge {lettura.letti} file nuovi su {totale}, poi chiede conferma. Il tetto è di "
              f"{_TETTO_BYTE // 1_000_000} MB o di {_TETTO_SECONDI:g} secondi")
        return 0
    print("scansione segreti: ok")
    return 0


if __name__ == "__main__":
    # Claude Code scrive e legge in UTF-8. Su Windows la pipe è in cp1252 (16/10/2026).
    for _flusso in (sys.stdout, sys.stderr):
        try:
            _flusso.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    if sys.argv[1:2] == ["--prova"]:
        sys.exit(_prova(sys.argv[2] if len(sys.argv) > 2 else os.getcwd()))
    sys.exit(main())
