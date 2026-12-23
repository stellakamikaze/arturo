#!/usr/bin/env python3
"""PreToolUse(Bash) hook: gate sulle operazioni DATI irreversibili.

Copre i buchi NON gestiti da block-dangerous.py (che già fa rm/config/segreti/
docker-volume-rm) ne' da comms/exfil. Bersaglio: gli errori classici sui dati —
DB sovrascritto, sync nella direzione sbagliata, dismissione stack senza dump
verificato.

Tutto CHIEDE CONFERMA (permissionDecision:"ask", exit 0) — non blocca duro:
queste operazioni hanno usi legittimi, ma sono punti di non-ritorno sui DATI e
meritano uno speed-bump prima dell'esecuzione (stessa filosofia di block-dangerous
per rm su tree protetti).

Casi coperti:
- SQL distruttivo: DROP TABLE/DATABASE/SCHEMA, TRUNCATE, DELETE FROM senza WHERE, e dal 4/12/2026
  FLUSHALL/FLUSHDB di redis e dropDatabase di mongo (solo se c'è un client DB nel comando:
  mysql/psql/sqlite3/mariadb/mongo/redis-cli...). Anche senza client: `dropdb` e `mysqladmin drop`.
  Un WHERE dentro una stringa SQL tra apici ('WHERE') non conta come clausola.
- docker compose down -v / --volumes, anche con opzioni prima di down (-f, -p)
  e nella forma docker-compose (cancella i volumi = i dati dei container)
- rsync --delete verso una destinazione REMOTA (host:path) = può cancellare
  dati sul server se la direzione è sbagliata; dal 17/10/2026 (#3506) anche verso
  una cartella LOCALE (un disco di backup, i Documenti): cancella lì tutto quello
  che la sorgente non ha. Un dry-run (-n, --dry-run) non chiede.
- dal 12/12/2026 (#7503): rclone purge, delete, sync e move, la cancellazione di un file di Drive con gws, e
  osascript che svuota il Cestino. Con --dry-run o --backup-dir non chiede
- dal 23/12/2026 con gws anche la posta cancellata senza cestino, un calendario svuotato o cancellato e un elenco di
  attività intero (GWS_SENZA_RITORNO)
- redirezione/overwrite di un file DB (> *.db / *.sqlite / *.sql.gz)
- su Windows (revisione del 10/11/2026, HK-5): `robocopy` con /MIR o /PURGE, che cancella nella
  destinazione quello che la sorgente non ha (salvo /L, che elenca e basta), e `reg delete`.

Ogni caso si giudica due volte: sul comando com'è scritto e coi nomi dei programmi sciolti (nomi_sciolti di
forma_comando.py, 21/11/2026, #6202), perché per bash `rs"y"nc` è rsync. Con un client del database anche l'SQL
si legge senza virgolette (sciolto): `'DR''OP TABLE t'` è DROP TABLE.

Fail-open su parsing. Solo libreria standard, più heredoc.py e forma_comando.py della stessa cartella se ci sono.
"""
import importlib.util
import json
import os
import re
import signal
import sys


def _stdin_timeout(signum, frame):
    sys.exit(0)


if hasattr(signal, "SIGALRM"):
    signal.signal(signal.SIGALRM, _stdin_timeout)


DB_CLIENT_RE = re.compile(
    r"\b(mysql|mariadb|psql|postgres|sqlite3?|mongo(sh)?|clickhouse-client|"
    r"redis-cli|docker\s+exec|docker\s+compose\s+exec)\b",
    re.IGNORECASE,
)

# --- SQL distruttivo (richiede un client DB nel comando per evitare falsi
#     positivi su testo/markdown) ---
SQL_DESTRUCTIVE = [
    (r"\bDROP\s+(TABLE|DATABASE|SCHEMA)\b", "DROP di tabella/database"),
    (r"\bTRUNCATE\s+(TABLE\s+)?\w", "TRUNCATE (svuota la tabella)"),
    # Revisione del 4/12/2026, parti mai lette: redis e mongo erano fra i client, ma i loro comandi che svuotano
    # tutto passavano muti.
    (r"\bFLUSH(ALL|DB)\b", "FLUSHALL/FLUSHDB di redis (svuota il database)"),
    (r"\bdropDatabase\s*\(", "dropDatabase di mongo"),
]
# I programmi che cancellano un database intero senza SQL (4/12/2026): `dropdb` di PostgreSQL e
# `mysqladmin drop`. Non serve un client nel comando: il programma è il client.
DROP_PROGRAMMA_RE = re.compile(r"(?:^|[^\w.-])(?:dropdb\b|mysqladmin\b[^|&;\n]*\sdrop\b)", re.IGNORECASE)
# DELETE FROM ... senza WHERE (cancella tutte le righe)
DELETE_FROM_RE = re.compile(r"\bDELETE\s+FROM\s+[`\"']?\w[\w.`\"']*", re.IGNORECASE)


def _delete_without_where(cmd: str) -> bool:
    """True se uno statement DELETE FROM non ha una clausola WHERE vera.

    Lo statement arriva fino al primo ';'. Le stringhe SQL tra apici singoli
    si tolgono prima di cercare WHERE: `RETURNING 'WHERE'` non è una clausola.
    """
    for match in DELETE_FROM_RE.finditer(cmd):
        statement = cmd[match.end():].split(";", 1)[0]
        statement = re.sub(r"'[^']*'", "", statement)
        if not re.search(r"\bWHERE\b", statement, re.IGNORECASE):
            return True
    return False


DOCKER_DOWN_VOL_RE = re.compile(
    r"\bdocker(?:\s+compose|-compose)\b[^|&;]*\sdown\b[^|&;]*(?:\s-v\b|\s--volumes\b)", re.IGNORECASE
)

# rsync --delete verso destinazione remota (host:path). Il ':' con un host prima
# indica una dest remota; --delete può cancellare file sul lato remoto.
RSYNC_DELETE_REMOTE_RE = re.compile(
    r"\brsync\b[^|&;\n]*--delete\b[^|&;\n]*\s[\w.-]+@?[\w.-]+:", re.IGNORECASE
)
# 15/10/2026: rsync --delete citato in un heredoc che nessuno esegue, o in un dry-run,
# non chiede. Il flag si cerca fuori dalle virgolette, così `-e "ssh -n"` non vale.
RSYNC_DRY_RUN_RE = re.compile(
    r"\s(?:-(?!-)[A-Za-z]*n[A-Za-z]*|--dry-run)(?=\s|$)"
)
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


# I nomi scritti a pezzi li scioglie forma_comando.py, il lettore delle guardie (21/11/2026, #6202): per bash
# `rs"y"nc`, `'sqlite3'` e `docker "compose"` sono rsync, sqlite3 e docker compose, e con un client del database
# `'DR''OP TABLE t'` è DROP TABLE. Se manca, il testo resta com'è.
try:
    _spec_fc = importlib.util.spec_from_file_location(
        "forma_comando", os.path.join(os.path.dirname(os.path.abspath(__file__)), "forma_comando.py"))
    _fc = importlib.util.module_from_spec(_spec_fc)
    _spec_fc.loader.exec_module(_fc)
    _sciolto = _fc.sciolto
    _nomi_sciolti = _fc.nomi_sciolti
    _programmi = _fc.programmi
except Exception:
    _programmi = None

    def _sciolto(cmd):
        return cmd

    def _nomi_sciolti(cmd, nomi):
        return cmd
# Le parole che i controlli qui sotto cercano fuori dall'SQL: programmi e loro sottocomandi. Solo queste si
# sciolgono, così `--desc "rs\"y\"nc --delete"` resta testo: fra le doppie quel rsync non parte.
NOMI_DATI = frozenset((
    "rsync", "robocopy", "reg", "delete", "docker", "docker-compose", "compose", "down", "exec",
    "mysql", "mariadb", "psql", "postgres", "sqlite", "sqlite3", "mongo", "mongosh", "clickhouse-client",
    "redis-cli", "dropdb", "mysqladmin", "rclone", "gws", "osascript",
))


def _senza_testo(cmd: str) -> str:
    """Il comando senza i corpi di heredoc che vanno a un lettore (cat, tee) o a codice di un
    interprete che non lancia programmi. Nel dubbio il corpo resta (vedi heredoc.py)."""
    return _togli_heredoc(cmd, lambda h: h.inerte() or h.codice_inerte()).replace("\\\n", " ")


# Ogni rsync con --delete (anche --del, --delete-after, --delete-excluded), verso dove che sia.
RSYNC_DELETE_RE = re.compile(r"\brsync\b[^|&;\n]*--del(?:ete)?\b", re.IGNORECASE)


def _rsync_delete_reale(cmd: str) -> str:
    """"remota" o "locale" per il primo rsync --delete che non è un dry-run, "" se non ce n'è."""
    testo = _senza_testo(cmd)
    for m in RSYNC_DELETE_RE.finditer(testo):
        fine = re.search(r"[|&;\n]", testo[m.start():])
        segmento = testo[m.start(): m.start() + fine.start()] if fine else testo[m.start():]
        if not RSYNC_DRY_RUN_RE.search(re.sub(r"\"[^\"]*\"|'[^']*'", " ", segmento)):
            return "remota" if RSYNC_DELETE_REMOTE_RE.search(segmento) else "locale"
    return ""

# Overwrite di un file DB via redirezione (> master.db). Non >> (append).
DB_FILE_OVERWRITE_RE = re.compile(
    # 8/9/2026: `.sql` tolto. Un `.sql` è uno script (`cat > /tmp/query.sql <<SQL`), non un
    # database: sovrascriverlo non perde dati. `.db`, `.sqlite`, `.sql.gz` (backup compresso)
    # e `.dump` restano.
    r"(?<!>)>\s*[^>\s|&;]*\.(?:db|sqlite3?|sql\.gz|dump)\b", re.IGNORECASE
)


# robocopy e reg su Windows (HK-5). Le opzioni di robocopy ignorano le maiuscole, e in Git Bash si scrivono
# anche con due barre (`//MIR`), perché la shell prende `/MIR` per un percorso.
ROBOCOPY_RE = re.compile(r"(?:^|[^\w.-])robocopy\b[^|&;\n]*", re.IGNORECASE)
ROBOCOPY_CANCELLA_RE = re.compile(r"\s[\"']?/+(?:MIR|PURGE)(?![\w:])", re.IGNORECASE)
ROBOCOPY_ELENCA_RE = re.compile(r"\s[\"']?/+L(?![\w:])", re.IGNORECASE)
REG_DELETE_RE = re.compile(r"(?:^|[^\w.-])reg\s+delete\b", re.IGNORECASE)


def _drop_programma(cmd: str) -> bool:
    """True se il comando lancia `dropdb` o `mysqladmin … drop`. Con forma_comando.py contano solo i programmi
    lanciati: `echo dropdb` è testo. Senza, decide la regex."""
    testo = _senza_testo(cmd)
    if not DROP_PROGRAMMA_RE.search(testo):
        return False
    if _programmi is None:
        return True
    try:
        for nome, args in _programmi(testo):
            nome = nome.lower()
            if nome == "dropdb" or (nome == "mysqladmin" and any(a.lower() == "drop" for a in args)):
                return True
        return False
    except Exception:
        return True


# 12/12/2026 (#7503): cancellare nel cloud e svuotare il Cestino. I nomi di regola sono quelli che c'erano: uno nuovo
# va anche in server/logica.js.
RCLONE_CANCELLA = frozenset(("purge", "delete", "deletefile", "sync", "move", "moveto", "bisync"))
RCLONE_ALTRI = frozenset((
    "about", "authorize", "backend", "cat", "check", "checksum", "cleanup", "completion", "config", "copy", "copyto",
    "copyurl", "cryptcheck", "cryptdecode", "dedupe", "hashsum", "help", "link", "listremotes", "ls", "lsd", "lsf",
    "lsjson", "lsl", "md5sum", "mkdir", "mount", "ncdu", "nfsmount", "obscure", "rc", "rcat", "rcd", "rmdir", "rmdirs",
    "selfupdate", "serve", "settier", "sha1sum", "size", "test", "touch", "tree", "version"))
# 23/12/2026: con gws spariscono senza cestino. Bozze, celle di un foglio (hanno la cronologia) ed eventi (30 giorni nel
# cestino del calendario) restano muti: si recuperano o si rifanno.
_POSTA = "cancella email per sempre, senza passare dal cestino. Per poterci ripensare si usa `trash` al posto di `delete`"
GWS_SENZA_RITORNO = {
    ("gmail", "users", "messages", "delete"): _POSTA, ("gmail", "users", "messages", "batchDelete"): _POSTA,
    ("gmail", "users", "threads", "delete"): _POSTA,
    ("calendar", "calendars", "clear"): "toglie tutti gli eventi dal calendario, e non tornano",
    ("calendar", "calendars", "delete"): "cancella un calendario intero coi suoi eventi, e non torna",
    ("tasks", "tasklists", "delete"): "cancella un elenco di Google Tasks con tutte le attività, e non torna"}


def _parole_gws(args: list) -> list:
    """Servizio, risorse e metodo di un comando gws: le parole prima dei valori delle opzioni."""
    parole, salta = [], False
    for a in args:
        if salta or a.startswith("-"):
            salta = not salta and "=" not in a and a != "--dry-run"
            continue
        parole.append(a)
    return parole


CESTINO_RE = re.compile(r"\bempty\s+(?:the\s+)?trash\b", re.IGNORECASE)
CLOUD_RE = re.compile(r"\b(?:rclone|gws|osascript)\b", re.IGNORECASE)


def _cancella_nel_cloud(cmd: str) -> str:
    """Il motivo se il comando cancella in un cloud senza copia, o svuota il Cestino. "" se no."""
    if _programmi is None or not CLOUD_RE.search(cmd):
        return ""
    for nome, args in _programmi(_senza_testo(cmd)):
        nome = nome.lower()
        if nome == "rclone":
            azione = next((a for a in args if a in RCLONE_CANCELLA or a in RCLONE_ALTRI), "")
            prova = any(a in ("--dry-run", "--interactive") or a.startswith("--backup-dir") or
                        re.match(r"^-[a-zA-Z]*[ni][a-zA-Z]*$", a) for a in args)
            if azione in RCLONE_CANCELLA and not prova:
                return (f"rclone {azione} cancella file, anche nel cloud, e spesso senza Cestino. Prova prima con "
                        "--dry-run, che elenca cosa farebbe, o aggiungi --backup-dir, che tiene una copia di ciò che "
                        "toglie. Conferma solo se la sorgente e la destinazione sono giuste.")
        elif nome == "gws":
            parole = [a for a in args if not a.startswith("-")][:3]
            if parole[:2] == ["drive", "files"] and parole[2:] in (["delete"], ["emptyTrash"]) and \
                    "--dry-run" not in args:
                cosa = "svuota il cestino di Google Drive" if parole[2] == "emptyTrash" else \
                    "cancella un file di Google Drive senza passare dal cestino"
                return (f"Il comando {cosa}: non torna più. Per toglierlo con la possibilità di ripensarci usa "
                        "`gws drive files update` con \"trashed\": true. Conferma solo se vuoi davvero cancellarlo.")
            cosa = GWS_SENZA_RITORNO.get(tuple(_parole_gws(args)))
            if cosa and "--dry-run" not in args:
                return f"Il comando {cosa}. Se hai un dubbio scegli No: non si tocca niente."
        elif nome == "osascript" and CESTINO_RE.search(cmd):
            return ("Il comando svuota il Cestino del Mac: i file che ci sono dentro non tornano più. Conferma solo se "
                    "l'hai chiesto tu.")
    return ""


def _robocopy_cancella(cmd: str) -> bool:
    """True se un robocopy del comando ha /MIR o /PURGE e non /L."""
    for m in ROBOCOPY_RE.finditer(_senza_testo(cmd)):
        segmento = m.group(0)
        if ROBOCOPY_CANCELLA_RE.search(segmento) and not ROBOCOPY_ELENCA_RE.search(segmento):
            return True
    return False


def _ask(regola: str, reason: str) -> int:
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": reason,
        }
    }))
    # Il dispatcher di Arturo chiede anche quale regola ha parlato: va nella telemetria come
    # data-guard.py.<regola>, così si vede quale chiede a vuoto (21/11/2026, #5762). Solo il nome
    # della regola, mai il comando né il database. Senza la variabile l'uscita resta il solo JSON.
    if os.environ.get("ARTURO_REGOLA") == "1":
        print(f"REGOLA: {regola}")
    return 0


def main() -> int:
    try:
        if hasattr(signal, "SIGALRM"):
            signal.alarm(8)
        data = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        if hasattr(signal, "SIGALRM"):
            signal.alarm(0)
    except Exception:
        return 0

    if data.get("tool_name") not in ("Bash", "Monitor"):  # Monitor lancia comandi shell (19/10/2026)
        return 0
    cmd = (data.get("tool_input") or {}).get("command", "")
    if not isinstance(cmd, str) or not cmd:
        return 0

    # Prima il comando com'è scritto, poi coi nomi di NOMI_DATI sciolti. La seconda lettura può solo aggiungere
    # una conferma, mai toglierla.
    for cmd in dict.fromkeys((cmd, _nomi_sciolti(cmd, NOMI_DATI))):
        # SQL distruttivo solo se c'è un client DB (riduce falsi positivi)
        # Con un client nel comando l'SQL si legge anche senza virgolette: `'DR''OP TABLE t'` è DROP TABLE.
        if DB_CLIENT_RE.search(cmd):
            for pattern, why in SQL_DESTRUCTIVE:
                if re.search(pattern, cmd, re.IGNORECASE) or re.search(pattern, _sciolto(cmd), re.IGNORECASE):
                    return _ask("sql-distruttivo",
                        f"Operazione SQL distruttiva ({why}). Irreversibile sui dati: "
                        "conferma solo se hai un dump/backup verificato e stai agendo "
                        "sul database giusto."
                    )
            if _delete_without_where(cmd) or _delete_without_where(_sciolto(cmd)):
                return _ask("delete-senza-where",
                    "DELETE FROM senza clausola WHERE: cancella TUTTE le righe. "
                    "Conferma solo se è voluto (e c'è un backup)."
                )

        if _drop_programma(cmd):
            return _ask("sql-distruttivo",
                "Cancellazione di un database intero (dropdb o mysqladmin drop). Irreversibile sui dati: "
                "conferma solo se hai un dump/backup verificato e stai agendo sul database giusto."
            )

        if DOCKER_DOWN_VOL_RE.search(cmd):
            return _ask("docker-volumi",
                "`docker compose down -v` rimuove i VOLUMI = i dati persistenti dei "
                "container. Prima di dismettere uno stack, verifica di avere un "
                "dump/export. Conferma solo se i dati sono già salvati."
            )

        dove = _rsync_delete_reale(cmd)
        if dove == "remota":
            return _ask("rsync-remota",
                "rsync --delete verso una destinazione REMOTA: se la direzione è "
                "sbagliata (local->master) può cancellare dati sul server. "
                "Verifica sorgente/destinazione e fai un pull/backup prima."
            )
        if dove == "locale":
            return _ask("rsync-locale",
                "rsync --delete verso una cartella di questo computer: cancella lì ogni file che la "
                "sorgente non ha, senza cestino. Se la direzione è sbagliata perdi il lavoro. Prova prima "
                "con -n (dry-run) e controlla sorgente e destinazione."
            )

        try:
            cloud = _cancella_nel_cloud(cmd)
        except Exception:
            cloud = ""
        if cloud:
            return _ask("rsync-remota", cloud)

        if _robocopy_cancella(cmd):
            return _ask("robocopy",
                "robocopy con /MIR o /PURGE: cancella nella destinazione ogni file che la sorgente non ha, "
                "senza cestino. Se la direzione è sbagliata perdi il lavoro. Prova prima con /L, che elenca "
                "cosa farebbe, e controlla sorgente e destinazione."
            )

        if REG_DELETE_RE.search(_senza_testo(cmd)):
            return _ask("reg-delete",
                "reg delete cancella una chiave o un valore del registro di Windows, senza cestino. Prima "
                "salva la chiave con `reg export <chiave> copia.reg`, così la rimetti con `reg import`. "
                "Conferma solo se sai cosa cancella."
            )

        if DB_FILE_OVERWRITE_RE.search(cmd):
            return _ask("db-sovrascritto",
                "Sovrascrittura di un file di database via redirezione (>). "
                "Se è un master, i dati precedenti vanno persi. Conferma solo se "
                "è voluto; usa >> per appendere o fai una copia prima."
            )
    return 0


if __name__ == "__main__":
    # Claude Code scrive e legge in UTF-8. Su Windows la pipe è in cp1252 (16/10/2026).
    for _flusso in (sys.stdout, sys.stderr):
        try:
            _flusso.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    sys.exit(main())
