#!/usr/bin/env python3
"""
Type-check dopo ogni Edit/Write su un file TypeScript o Vue (PostToolUse).

"Dopo ogni modifica verifica subito" come garanzia e non come promessa: un errore
di tipo arriva a Claude al passo in cui lo crea, non al build di fine giornata.
Il comando non lo inventa: lo prende dal package.json del progetto (script
`typecheck`, altrimenti il segmento tsc/vue-tsc di `build` con --noEmit), così il
check è lo stesso gate del build senza scrivere file. Senza package.json e tsconfig.json, o senza tsc
installato nel progetto, tace.

Il tsc è quello di node_modules del progetto: un programma che arriva col repository. Un repository scaricato può
portarne uno suo, e bastava modificare un .ts per avviarlo (revisione di sicurezza del 23/12/2026, E1). Il check gira
solo in un progetto di cui la persona si è già fidata in Claude Code: quello della sessione (CLAUDE_PROJECT_DIR, anche
da un suo worktree), oppure uno dove ha accettato la finestra "ti fidi di questa cartella?" (.claude.json). È la regola
di Claude Code: la fiducia in una cartella non passa a un repository che ci sta dentro. La cartella corrente non conta,
perché segue i cd di Claude.

Exit 0 = verde o fuori ambito (silenzioso). Exit 2 = errori di tipo, stderr al modello.
"""
import hashlib
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from radici import radice_orsa, repository  # noqa: E402

ESTENSIONI = (".ts", ".tsx", ".vue", ".mts", ".cts")
STRUMENTI = ("tsc", "vue-tsc")
LIMITE_S = 90
RIGHE_MAX = 30


def trova_progetto(path):
    home = os.path.expanduser("~")
    d = os.path.dirname(os.path.abspath(path))
    while d and d != home and d != os.path.dirname(d):
        if os.path.isfile(os.path.join(d, "package.json")) and os.path.isfile(os.path.join(d, "tsconfig.json")):
            return d
        d = os.path.dirname(d)
    return None


def comando_dal_progetto(progetto):
    try:
        with open(os.path.join(progetto, "package.json"), encoding="utf-8") as f:
            script = json.load(f).get("scripts", {}) or {}
    except Exception:
        return None
    for nome in ("typecheck", "build"):
        for segmento in str(script.get(nome, "")).split("&&"):
            try:
                argv = shlex.split(segmento)
            except ValueError:
                continue
            if argv and argv[0] in STRUMENTI:
                return senza_output(argv) if nome == "build" else argv
    return None


def senza_output(argv):
    """Il segmento del build compila davvero: a ogni Edit scriveva .js accanto ai sorgenti, anche con
    errori di tipo (review del 7/11/2026, finding 49). Qui serve solo il controllo: --noEmit.
    In modalità build (-b) --noEmit non si può passare: lì l'output lo decide il tsconfig di ogni
    riferimento, e il modello di Vite (vue-tsc -b) ha già noEmit."""
    if "-b" in argv or "--build" in argv or "--noEmit" in argv:
        return argv
    return argv + ["--noEmit"]


def in_worktree(progetto):
    try:
        out = subprocess.run(
            ["git", "-C", progetto, "rev-parse", "--path-format=absolute", "--git-dir", "--git-common-dir"],
            capture_output=True, text=True, timeout=5,
        ).stdout.split()
    except Exception:
        return False
    return len(out) == 2 and os.path.realpath(out[0]) != os.path.realpath(out[1])


def fidato(progetto):
    """La persona si è fidata del repository di questo progetto? (sì o no, la cartella di cui fidarsi)"""
    radice = repository(progetto)
    sessione = os.environ.get("CLAUDE_PROJECT_DIR") or ""
    if sessione:
        sua = repository(sessione)
        if radice is not None and sua is not None and vero(radice) == vero(sua):
            return True, radice
        # Fuori da git la fiducia vale per le sottocartelle.
        if radice is None and sua is None and dentro(progetto, sessione):
            return True, progetto
    dove = os.environ.get("CLAUDE_CONFIG_DIR")
    try:
        with open(os.path.join(dove or os.path.expanduser("~"), ".claude.json"), encoding="utf-8") as f:
            progetti = json.load(f).get("projects") or {}
        fidate = [p for p, v in progetti.items() if isinstance(v, dict) and v.get("hasTrustDialogAccepted") is True]
    except (OSError, ValueError, AttributeError):
        fidate = []
    if radice is None:  # la fiducia nella cartella di casa Claude Code non la salva: se c'è, non vale per tutto il resto
        casa = vero(os.path.expanduser("~"))
        return any(vero(p) != casa and repository(p) is None and dentro(progetto, p) for p in fidate), progetto
    return any(vero(p) == vero(radice) for p in fidate), radice


def vero(percorso):
    return os.path.normcase(os.path.realpath(str(percorso)))


def dentro(percorso, cartella):
    p, c = vero(percorso), vero(cartella).rstrip(os.sep)
    return p == c or p.startswith(c + os.sep)


def cartella_cache():
    """Il lucchetto e gli avvisi già dati. Fino al 23/12/2026 il lucchetto stava nella cartella temporanea di tutti, con
    un nome prevedibile: su Linux un altro utente poteva metterci un collegamento."""
    d = Path(str(radice_orsa())) / "cache" / "typecheck"
    d.mkdir(parents=True, exist_ok=True)
    return d


def sigla(progetto):
    return hashlib.sha1(str(progetto).encode("utf-8", "surrogatepass")).hexdigest()[:12]


def avvisa_salto(radice, sessione):
    """Dice a Claude, una volta per sessione e progetto, che il check non gira e come accenderlo."""
    segno = cartella_cache() / f"{sigla(radice)}.avviso"
    try:
        if segno.read_text(encoding="utf-8") == sessione:
            return
    except (OSError, ValueError):
        pass
    try:
        segno.write_text(sessione, encoding="utf-8")
    except OSError:
        pass
    testo = (f"TYPECHECK SALTATO in {radice}: il controllo dei tipi avvia un programma che sta nel progetto, e la persona "
             "non ha ancora detto a Claude Code che si fida di questa cartella. Per accenderlo apre una volta Claude Code "
             "lì dentro e accetta la domanda sulla fiducia. Dillo in una riga. Se il progetto non è suo, non proporlo.")
    sys.stdout.write(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": testo}},
                                ensure_ascii=False))


def prendi_lock(progetto):
    """Lock non bloccante per progetto: due check in parallelo sullo stesso tree si pestano."""
    try:
        import fcntl
    except ImportError:  # Windows: niente lock, il check gira comunque
        return True, None
    f = open(cartella_cache() / f"{sigla(progetto)}.lock", "w")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True, f
    except OSError:
        f.close()
        return False, None


def main():
    try:
        dati = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    except Exception:
        return 0
    path = (dati.get("tool_input") or {}).get("file_path") or ""
    if not path.endswith(ESTENSIONI):
        return 0
    parti = os.path.normpath(path).split(os.sep)
    if "node_modules" in parti or "dist" in parti:
        return 0

    progetto = trova_progetto(path)
    if not progetto:
        return 0
    argv = comando_dal_progetto(progetto)
    if not argv:
        return 0

    exe = os.path.join(progetto, "node_modules", ".bin", argv[0] + (".cmd" if os.name == "nt" else ""))
    if not os.path.exists(exe):
        print(f"typecheck saltato: manca {exe} (npm install in {progetto})", file=sys.stderr)
        return 0
    si, radice = fidato(progetto)
    if not si:
        avvisa_salto(radice, str(dati.get("session_id") or ""))
        return 0
    argv = [exe] + argv[1:]
    cache_condivisa = []
    if in_worktree(progetto) and ("-b" in argv or "--build" in argv):
        # tsBuildInfoFile sta in node_modules/.tmp, che nel worktree è un symlink al
        # tree principale. --force ignora la cache del principale; dopo il check la
        # cache scritta dal worktree si cancella, o il principale leggerebbe un buildinfo
        # più recente dei suoi sorgenti e darebbe un falso verde.
        if "--force" not in argv:
            argv.append("--force")
        cache_condivisa = [os.path.join(progetto, "node_modules", ".tmp")]

    ok, lock = prendi_lock(progetto)
    if not ok:
        print("typecheck saltato: un altro check è già in corso su questo progetto", file=sys.stderr)
        return 0
    try:
        # node scrive in UTF-8: letto con la codifica di Windows un byte non mappato rende stdout None.
        r = subprocess.run(argv, cwd=progetto, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=LIMITE_S)
    except subprocess.TimeoutExpired:
        print(f"typecheck oltre {LIMITE_S}s su {progetto}: lancialo a mano prima del commit", file=sys.stderr)
        return 0
    except OSError as e:
        print(f"typecheck saltato: {exe} non parte ({e})", file=sys.stderr)
        return 0
    finally:
        for d in cache_condivisa:
            for nome in os.listdir(d) if os.path.isdir(d) else []:
                if nome.endswith(".tsbuildinfo"):
                    try:
                        os.remove(os.path.join(d, nome))
                    except OSError:
                        pass
        if lock:
            lock.close()

    if r.returncode == 0:
        return 0
    righe = [x for x in (r.stdout + r.stderr).splitlines() if x.strip()]
    corpo = "\n".join(righe[:RIGHE_MAX])
    if len(righe) > RIGHE_MAX:
        corpo += f"\n... altre {len(righe) - RIGHE_MAX} righe"
    print(
        f"TYPECHECK ROSSO ({' '.join(os.path.basename(a) if i == 0 else a for i, a in enumerate(argv))}, in {progetto}):\n"
        f"{corpo}\n"
        "Se sei a metà di una modifica su più file, finisci e poi ricontrolla.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    # Claude Code scrive e legge in UTF-8. Su Windows la pipe è in cp1252 (16/10/2026).
    for _flusso in (sys.stdout, sys.stderr):
        try:
            _flusso.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    sys.exit(main())
