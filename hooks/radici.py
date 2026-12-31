"""Le due radici di Arturo: dove sta il codice e dove stanno i dati della persona (strati F1, #4531).

Col clone le due radici coincidono: tutto sta in ~/.claude. Col plugin il codice sta nella cache dei
plugin e ~/.claude resta l'Orsa, la cartella della persona (docs/strati.md). Uno script che cerca il
proprio codice in ~/.claude/bin o ~/.claude/hooks funziona solo col clone: passa da qui.

  radice_arturo()   la cartella del codice: quella sopra questo file (hooks/..), in tutti e due i layout.
  radice_orsa()     la cartella della persona: CLAUDE_CONFIG_DIR se c'è, altrimenti ~/.claude.
  in_orsa(testo)    un percorso scritto "~/.claude/..." portato nella config in uso, per i file che
                    Claude Code legge senza espandere variabili (allowWrite della sandbox).
  comando_arturo()  "python3 ~/.claude/bin/arturo" col clone, il percorso vero col plugin: per i
                    messaggi che dicono alla persona quale comando lanciare.
  file_locale(nome) una preferenza della persona (*.local): ~/.claude/arturo/<nome>, o il vecchio
                    percorso dato come ripiego finché la persona non l'ha spostata.
  slug_progetto(nome)
                    il nome di un progetto in minuscole e trattini: la regola sola di handoff, todo e schede.
  senza_persona()   la sessione l'ha aperta uno script (claude -p, l'SDK): un avviso che esce una volta sola non
                    si stampa e non si consuma. La stessa regola di SENZA_PERSONA in session-start.sh.
  scrivi_atomico()  un file scritto tutto o niente, con un temporaneo dal nome unico.
  comando_git(), avvia_col_pull(), repository(), senza_controlli()
                    git in una cartella di progetto, senza i programmi che la sua configurazione avvia
                    (revisione di sicurezza del 23/12/2026).
  repo_di_arturo(url)
                    l'indirizzo è il repository pubblico di Arturo, comunque sia scritto.
  prendi_lucchetto(), lascia_lucchetto(), togli_se_uguale(), processo_vivo()
                    il lucchetto fra processi di fine-coda, sync_transito e aggiornamenti: uno solo, qui
                    (revisione del 4/12/2026, rilievi n. 17 e 38).

Da bin/ si importa con sys.path.insert(0, <bin>/../hooks). Solo libreria standard, Python 3.8 o
successivo.
"""
from __future__ import annotations

import contextlib
import json
import os
import re
import stat
import tempfile
import time
import uuid
from pathlib import Path
from typing import Callable, Iterator, NamedTuple, Optional


# La cartella di data/handoffs dove bin/salva-automatico.py mette il lavoro fatto fuori da un progetto (#7504). Non è
# un progetto: bin/contesto.py la nomina all'avvio, bin/progetti.py la salta.
SENZA_PROGETTO = "senza-progetto"

# Le due skill di grafica: nel repository stanno in skills/, col plugin escono in un plugin a parte (#7545). Le leggono
# bin/impacchetta.py, bin/plugin_aggiunti.py, bin/personale.py e hooks/estensione-skill.py.
PLUGIN_GRAFICA = "arturo-grafica"
SKILL_GRAFICA = ("anatomy", "diagram-design")


def slug_progetto(nome) -> str:
    """Il nome di un progetto in minuscole e trattini: "abc-12.34", "Abc 12_34" e "abc-12-34" sono lo stesso
    progetto. Due nomi si confrontano sempre passando di qui: una cartella di handoff o un todo possono portare
    ancora il nome col punto (segnalazione n. 152, #7519)."""
    return re.sub(r"[^a-z0-9]+", "-", str(nome).lower()).strip("-")


def senza_persona() -> bool:
    """Vero se nessuno legge questa sessione: CLAUDE_CODE_ENTRYPOINT è sdk-* (claude -p, l'SDK)."""
    return os.environ.get("CLAUDE_CODE_ENTRYPOINT", "").startswith("sdk-")


# --- Git nelle cartelle di progetto -------------------------------------------------------------------------
# Una cartella ricevuta da fuori (uno zip, un disco condiviso) può portare il suo .git, e la configurazione che sta lì
# dentro nomina programmi: `git status` avvia core.fsmonitor, `git log` avvia gpg.program. La barra, l'avvio e /inizio
# lanciano git da soli, anche in una cartella mai aperta (revisione di sicurezza del 23/12/2026, E3). Gli script bash e
# la barra portano le stesse opzioni scritte a mano.
OPZIONI_GIT = ("-c", "core.fsmonitor=false", "-c", "log.showSignature=false")
_CONTROLLI = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")


# `git status` e `git diff` rileggono i file cambiati e li passano ai filtri clean e process, un altro programma scelto
# dalla configurazione. Un sottomodulo ha la sua: con dirty git guarda solo quale commit indica, e non ci entra.
_LETTURE = {"status": ("--ignore-submodules=dirty",),
            "diff": ("--ignore-submodules=dirty", "--no-ext-diff", "--no-textconv")}


def comando_git(cartella, *argomenti: str) -> list:
    """Il comando git per una cartella di progetto, senza i programmi che la sua configurazione avvia da soli."""
    dove = 0
    while argomenti[dove:dove + 1] == ("-c",):
        dove += 2
    sotto = argomenti[dove] if dove < len(argomenti) else ""
    filtri = _filtri_spenti(cartella) if sotto in _LETTURE else []
    if filtri is None:  # un filtro che non si può spegnere: una domanda che esce sempre con 1, e chi chiama tace
        argomenti, sotto = ("rev-parse", "--verify", "--quiet", "refs/arturo/filtro-non-ammesso"), ""
    elif sotto in _LETTURE:
        argomenti = (*argomenti[:dove + 1], *_LETTURE[sotto], *argomenti[dove + 1:])
    return ["git", *OPZIONI_GIT, *(filtri or ()), "-C", str(cartella), *argomenti]


def chiudi_albero(p) -> None:
    """Chiude il processo e, su Windows, anche i suoi figli: git lancia ssh, e kill() da solo chiude solo git."""
    import subprocess  # noqa: PLC0415 - gli hook che importano radici.py a ogni comando non lo pagano
    if os.name == "nt":
        try:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True, timeout=10, check=False,
                           creationflags=0x08000000)  # CREATE_NO_WINDOW
        except (OSError, subprocess.SubprocessError):
            pass
    try:
        p.kill()
        p.wait(timeout=5)
    except (OSError, subprocess.SubprocessError):
        pass


def esegui(comando, entrata=None, timeout=None, **altro):
    """subprocess.run per un comando che parla con la rete: stesso risultato e stesse eccezioni, ma il limite di tempo
    vale davvero. Su Windows subprocess.run, dopo aver chiuso git, aspetta senza limite la fine delle pipe, che l'ssh
    rimasto vivo tiene aperte (28/12/2026, #7938)."""
    import subprocess  # noqa: PLC0415 - gli hook che importano radici.py a ogni comando non lo pagano
    if entrata is not None:
        altro["stdin"] = subprocess.PIPE
    p = subprocess.Popen(comando, **altro)
    try:
        uscita, errori = p.communicate(entrata, timeout=timeout)
    except BaseException:
        chiudi_albero(p)
        raise
    return subprocess.CompletedProcess(p.args, p.returncode, uscita, errori)


_REPO_ARTURO = re.compile(r"github\.com(?::\d+)?[:/]+stellakamikaze/arturo(?:\.git)?/*$", re.I)


def repo_di_arturo(url) -> bool:
    """Vero se `url` è il repository pubblico di Arturo: https, ssh o scp, con o senza .git, barra in fondo, porta e
    maiuscole. La domanda è una sola per /inizio, /fine e il ramo sync: lì non si spinge niente, e quello che arriva si
    applica solo se è un rilascio firmato. Con tre espressioni diverse una barra in fondo bastava a farlo sembrare il
    repository della persona (#8042)."""
    return bool(_REPO_ARTURO.search(str(url or "").strip()))


def senza_controlli(testo: str) -> str:
    """Il testo senza caratteri di controllo, a capo e tabulazione a parte: il titolo di un commit o il nome di un ramo
    può portare una sequenza che cambia il terminale di chi legge (E7)."""
    return _CONTROLLI.sub("", testo)


# Le chiavi della configurazione locale che avviano un programma durante un pull, coi valori normali che restano.
_AVVIANO = re.compile(r"^(?:filter\..+\.(?:clean|smudge|process)|merge\..+\.driver|remote\..+\.(?:uploadpack|vcs)|"
                      r"core\.(?:hookspath|sshcommand|gitproxy|askpass|alternaterefscommand)|"
                      r"credential\.(?:.+\.)?helper|protocol\.(?:ext\.)?allow)$", re.I)
_PERCORSO_CHIAVE = r"""(?:"[^"`$\\]+"|'[^'`$\\]+'|[\w.~/:@+-]+)"""
_NORMALI = (
    (re.compile(r"filter\.lfs\.(?:clean|smudge|process)"), re.compile(r"git-lfs (?:clean|smudge|filter-process)(?: --skip)?(?: -- %f)?")),
    (re.compile(r"core\.hookspath"), re.compile(r"\.husky(?:/_)?/?")),
    (re.compile(r"core\.sshcommand"), re.compile(rf"ssh(?: -i {_PERCORSO_CHIAVE}| -o IdentitiesOnly=yes)*")),
    (re.compile(r"credential\.(?:.+\.)?helper"),
     re.compile(r"[a-z0-9-]*|!(?:/opt/homebrew/bin/|/usr/local/bin/|/usr/bin/)?gh auth git-credential")),
)
# Le righe del post-merge che installa git-lfs.
_RIGA_LFS = re.compile(r"""\s*(?:#!/bin/sh|#!/usr/bin/env (?:ba)?sh|#(?!!).*|git lfs post-merge "\$@"|"""
                       r"""command -v git-lfs >/dev/null 2>&1 \|\| \{ (?:echo|printf) >&2(?: "[^"`$]*")+; exit \d; \})?\s*""")


def _configurazione(cartella) -> Optional[list]:
    """[(ambito, chiave, valore)] della configurazione di git che vale in `cartella`, o None se non si legge."""
    import subprocess  # noqa: PLC0415 - gli hook che importano radici.py a ogni comando non lo pagano
    try:
        r = subprocess.run(comando_git(cartella, "config", "--includes", "--show-scope", "-z", "--list"),
                           capture_output=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode:
        return None
    pezzi = r.stdout.decode("utf-8", "replace").split("\0")
    return [(ambito, *voce.partition("\n")[::2]) for ambito, voce in zip(pezzi[::2], pezzi[1::2])]


def _normale(chiave: str, valore: str) -> bool:
    return any(c.fullmatch(chiave) and v.fullmatch(valore.strip()) for c, v in _NORMALI)


def _filtri_spenti(cartella) -> Optional[list]:
    """Le opzioni che spengono i filtri scelti dalla cartella, o None se uno ha un nome che `-c` non sa scrivere.
    Restano git-lfs e i filtri della configurazione della persona."""
    voci = _configurazione(cartella)
    if voci is None:
        return None
    nomi = set()
    for ambito, chiave, valore in voci:
        m = re.fullmatch(r"filter\.(.+)\.(?:clean|process)", chiave, re.S)
        if m and ambito in ("local", "worktree") and not _normale(chiave, valore):
            nomi.add(m.group(1))
    if any(not re.fullmatch(r"[\w .+-]+", n) for n in nomi):
        return None
    return [x for n in sorted(nomi) for chiave in ("clean=", "process=", "required=false")
            for x in ("-c", f"filter.{n}.{chiave}")]


def avvia_col_pull(cartella) -> str:
    """Perché un pull automatico in questa cartella avvierebbe un programma scelto da lei, o "" se non lo fa.

    Contano la configurazione locale e gli hook post-merge e reference-transaction dentro .git. git-lfs, husky, la chiave
    ssh di un account e l'accesso di gh sono normali."""
    import subprocess  # noqa: PLC0415 - gli hook che importano radici.py a ogni comando non lo pagano
    try:
        comune = subprocess.run(comando_git(cartella, "rev-parse", "--git-common-dir"), capture_output=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return "git non risponde"
    voci, altrove = _configurazione(cartella), False
    if voci is None or comune.returncode:
        return "la configurazione di git non si legge"
    for ambito, chiave, valore in voci:
        altrove = altrove or chiave == "core.hookspath"
        if ambito in ("local", "worktree") and _AVVIANO.fullmatch(chiave) and not _normale(chiave, valore):
            return f"la sua configurazione di git avvia un programma ({senza_controlli(chiave)})"
    hook = Path(os.path.join(str(cartella), comune.stdout.decode("utf-8", "replace").strip()), "hooks")
    for nome in () if altrove else ("post-merge", "reference-transaction"):
        f = hook / nome
        if f.is_file() and (os.name == "nt" or os.access(str(f), os.X_OK)):
            if not all(_RIGA_LFS.fullmatch(r) for r in f.read_text(encoding="utf-8", errors="replace").splitlines()):
                return f"ha un hook di git che parte col pull ({nome})"
    return ""


def repository(cartella) -> Optional[Path]:
    """La cima del repository di una cartella, letta dal disco senza lanciare git; None fuori da git. Un worktree vale
    il suo repository principale.

    Il file .git di un worktree dice a quale repository appartiene, e lo può scrivere chiunque: vale solo se anche il
    repository nomina quel worktree. Altrimenti una cartella ricevuta si direbbe parte di un progetto fidato."""
    qui = Path(os.path.realpath(str(cartella)))
    cima = next((d for d in (qui, *qui.parents) if (d / ".git").exists()), None)
    if cima is None or (cima / ".git").is_dir():
        return cima
    try:
        detto = (cima / ".git").read_text(encoding="utf-8", errors="replace").partition("gitdir:")[2].strip()
        sua = Path(os.path.realpath(str(cima / detto)))
        ritorno = sua / (sua / "gitdir").read_text(encoding="utf-8", errors="replace").strip()
    except (OSError, ValueError):
        return cima
    if sua.parent.name != "worktrees" or os.path.realpath(str(ritorno)) != os.path.realpath(str(cima / ".git")):
        return cima
    comune = sua.parent.parent
    return comune.parent if comune.name == ".git" else comune


def scrivi_atomico(path, testo: str) -> None:
    """Scrive `testo` in `path`: chi legge trova il file vecchio o quello nuovo, mai mezzo. A capo sempre \\n.

    Il file temporaneo ha un nome unico nella stessa cartella (mkstemp). Fino al 22/11/2026 molti scrittori
    usavano un .tmp dal nome fisso: due sessioni che scrivevano insieme lo stesso file (aggiornamento.json
    all'avvio) si pestavano, e il secondo os.replace falliva in silenzio (revisione del 20/11, bug 19)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporaneo = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(testo)
        os.replace(temporaneo, str(path))
    except BaseException:
        try:
            os.unlink(temporaneo)
        except OSError:
            pass
        raise


# --- Il lucchetto fra processi ------------------------------------------------------------------------------
# Un file creato con O_EXCL (o una cartella, per aggiornamento.lock) che dentro ha il pid di chi lo tiene e un
# segno a caso. Fino al 4/12/2026 fine-coda e sync_transito avevano ognuno la sua copia, e un lucchetto morto si
# toglieva con unlink: due processi che lo vedevano morto insieme lo toglievano tutti e due, e il secondo toglieva
# quello appena preso dal primo (rilievo n. 17). Ora si toglie con togli_se_uguale, che confronta e toglie dentro
# una guardia del sistema (5/12/2026). Lo usa anche todo_store.Lucchetto.

_OCCUPATO = (FileExistsError, PermissionError) if os.name == "nt" else (FileExistsError,)


class Preso(NamedTuple):
    """Un lucchetto preso: il percorso e il segno scritto dentro."""
    file: Path
    segno: str


def _vivo_windows(pid: int) -> bool:
    """Su Windows os.kill(pid, 0) manda un Ctrl+C: lo stato si legge da OpenProcess e GetExitCodeProcess (#6440)."""
    import ctypes
    from ctypes import wintypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    k.OpenProcess.restype = wintypes.HANDLE
    k.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
    k.CloseHandle.argtypes = (wintypes.HANDLE,)
    h = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return ctypes.get_last_error() == 5  # accesso negato: il processo c'è, è di un altro utente
    try:
        codice = wintypes.DWORD()
        if not k.GetExitCodeProcess(h, ctypes.byref(codice)):
            return True
        return codice.value == 259  # STILL_ACTIVE
    finally:
        k.CloseHandle(h)


def processo_vivo(pid) -> bool:
    """Il processo `pid` esiste ancora. Un pid che non è un numero vale come morto."""
    try:
        pid = int(pid)
    except (ValueError, TypeError):
        return False
    if os.name == "nt":
        return _vivo_windows(pid)
    try:
        os.kill(pid, 0)
    except (ProcessLookupError, ValueError, TypeError, OverflowError):
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def leggi_lucchetto(percorso) -> Optional[str]:
    """Il contenuto del lucchetto: il file, o il file `pid` dentro la cartella. None se il lucchetto non c'è."""
    percorso = Path(percorso)
    try:
        if percorso.is_dir():
            try:
                return (percorso / "pid").read_text(encoding="ascii", errors="replace")
            except FileNotFoundError:
                return "" if percorso.is_dir() else None
        return percorso.read_text(encoding="ascii", errors="replace")
    except FileNotFoundError:
        return None


@contextlib.contextmanager
def _guardia(percorso: Path) -> Iterator[None]:
    """Un solo processo alla volta toglie i lucchetti di questa cartella (5/12/2026).

    È un lucchetto del sistema: lo tiene il processo, e se il processo muore il sistema lo lascia. Fuori da
    Windows è flock sulla cartella, che non lascia file. Su Windows è msvcrt.locking su `<lucchetto>.togli`,
    che si cancella all'uscita se nessun altro lo tiene aperto. Se il sistema non lo dà, si va avanti senza."""
    if os.name == "nt":
        import msvcrt
        guardia = percorso.with_name(percorso.name + ".togli")
        try:
            fd = os.open(str(guardia), os.O_RDWR | os.O_CREAT, 0o600)
        except OSError:
            yield
            return
        preso, limite = False, time.time() + 5
        try:
            while not preso:
                try:
                    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                    preso = True
                except OSError:
                    if time.time() > limite:
                        break
                    time.sleep(0.01)
            yield
        finally:
            if preso:
                try:
                    os.lseek(fd, 0, os.SEEK_SET)
                    msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                except OSError:
                    pass
            os.close(fd)
            try:
                os.unlink(str(guardia))  # aperto da un altro: resta, e lo toglie l'ultimo
            except OSError:
                pass
        return
    import fcntl
    try:
        fd = os.open(str(percorso.parent), os.O_RDONLY)
    except OSError:
        yield
        return
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
        except OSError:
            pass
        yield
    finally:
        os.close(fd)  # chiudere lascia il flock


def _togli(percorso: Path) -> None:
    """Toglie il lucchetto: il file, o la cartella coi suoi file."""
    if percorso.is_dir():
        for figlio in percorso.iterdir():
            figlio.unlink()
        percorso.rmdir()
    else:
        percorso.unlink()


def togli_se_uguale(percorso, letto: str, eta_minima: Optional[float] = None) -> bool:
    """Toglie il lucchetto `percorso` solo se dentro c'è ancora `letto`. True se il posto è libero.

    Con `eta_minima` lo toglie solo se, riletto dentro la guardia, ha anche più di quei secondi: uno stat che
    per un attimo dà un'età sbagliata non basta a togliere un lucchetto fresco (RB14).

    Il confronto e la cancellazione stanno dentro la guardia della cartella: due processi non tolgono mai insieme.
    Fino al 5/12/2026 il lucchetto si spostava su un nome unico e si rileggeva lì. Con tre processi il posto
    restava libero mentre il lucchetto di un altro era spostato: un terzo lo prendeva, il lucchetto spostato non
    tornava più al suo posto e si perdeva, e due processi stavano dentro insieme (CZ12, CZ13)."""
    percorso = Path(percorso)
    with _guardia(percorso):
        try:
            ora = leggi_lucchetto(percorso)
        except OSError:
            return False
        if ora is None:
            return True
        if ora != letto:
            return False
        if eta_minima is not None:
            try:
                if time.time() - percorso.stat().st_mtime <= eta_minima:
                    return False
            except FileNotFoundError:
                return True
            except OSError:
                return False
        try:
            _togli(percorso)
        except FileNotFoundError:
            return True
        except OSError:
            return False  # Windows: il file è aperto da un altro, vale come occupato
        return True


def prendi_lucchetto(percorso, vecchio: float, attesa: float = 0.0,
                     avvisa: Optional[Callable[[str], None]] = None) -> Optional[Preso]:
    """Il lucchetto `percorso`, o None se un altro processo vivo lo tiene oltre `attesa` secondi.

    Un lucchetto col pid di un processo morto, o più vecchio di `vecchio` secondi, è di un processo interrotto e
    si toglie con togli_se_uguale. `avvisa(pid)` si chiama una volta, alla prima attesa."""
    percorso = Path(percorso)
    segno = f"{os.getpid()} {uuid.uuid4().hex}\n"
    limite, avvisato = time.time() + attesa, False
    while True:
        try:
            fd = os.open(str(percorso), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except _OCCUPATO:
            pass
        except OSError:
            return None
        else:
            try:
                os.write(fd, segno.encode("ascii"))
            finally:
                os.close(fd)
            return Preso(percorso, segno)
        try:
            letto = leggi_lucchetto(percorso)
            eta = time.time() - percorso.stat().st_mtime
        except FileNotFoundError:
            continue
        except OSError:
            letto, eta = None, 0.0
        pid = ((letto or "").split() or [""])[0]
        if letto is not None and (eta > vecchio or (pid.isdigit() and not processo_vivo(pid))):
            if togli_se_uguale(percorso, letto):
                continue
        if avvisa is not None and not avvisato:
            avvisa(pid)
            avvisato = True
        if time.time() >= limite:
            return None
        time.sleep(0.2)


def lascia_lucchetto(preso: Optional[Preso]) -> None:
    """Toglie il lucchetto solo se è ancora suo: dopo la scadenza un altro processo può averlo preso."""
    if preso is not None:
        togli_se_uguale(preso.file, preso.segno)


def radice_arturo() -> Path:
    """La cartella del codice di Arturo. Si calcola dal file, non dall'ambiente: ARTURO_CODICE e
    CLAUDE_PLUGIN_ROOT possono indicare un'altra copia (un banco, un secondo plugin), il file no."""
    return Path(os.path.realpath(__file__)).parent.parent


def radice_orsa() -> Path:
    """La cartella della persona, la stessa che usa Claude Code."""
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


def _corto(percorso: Path) -> str:
    """Il percorso con ~ al posto della home, come la persona lo scriverebbe. Sempre con le barre
    dritte: su Windows `C:/…` va in PowerShell, in cmd e in Git Bash, `C:\\…` solo nei primi due (#5173)."""
    testo = str(percorso)
    for casa in (str(Path.home()), os.path.realpath(Path.home())):
        if testo == casa or testo.startswith(casa + os.sep):
            return "~" + testo[len(casa):].replace(os.sep, "/")
    return testo.replace(os.sep, "/")


def in_orsa(testo: str) -> str:
    """Il percorso "~/.claude/x" nella config in uso: uguale senza CLAUDE_CONFIG_DIR, "~/altra/x" o "/dove/x" con.
    Un testo che non comincia con ~/.claude resta com'è, quindi rifarlo non cambia niente."""
    if not isinstance(testo, str):
        return testo
    normale = testo.replace("\\", "/")
    if normale != "~/.claude" and not normale.startswith("~/.claude/"):
        return testo
    resto = normale[len("~/.claude"):].lstrip("/")
    return _corto(radice_orsa() / resto if resto else radice_orsa())


def comando_arturo() -> str:
    """Il comando da far lanciare alla persona, col percorso vero di bin/arturo."""
    return "python3 " + _corto(radice_arturo() / "bin" / "arturo")


def file_locale(nome: str, vecchio: Path | None = None) -> Path:
    """Dove sta la preferenza `nome`: ~/.claude/arturo/<nome>. Se lì manca e il vecchio percorso
    esiste, vale il vecchio: le preferenze scritte prima degli strati restano valide."""
    nuovo = radice_orsa() / "arturo" / nome
    if not nuovo.exists() and vecchio is not None and vecchio.exists():
        return vecchio
    return nuovo


# --- la cartella dei progetti: a un livello, oppure dentro le aree (19/12/2026, #7665) -------------------------
#
# La cartella dei progetti (PROJECTS_BASE, di default ~/Documents/ClaudeCode) può tenere i progetti uno accanto
# all'altro, oppure divisi in aree ("lavoro/clienti", "personale"). Le aree le dice l'elenco della persona,
# <cartella della persona>/data/progetti/cartelle.json:
#
#     {"aree": [{"id": "lavoro/clienti"}, {"id": "personale"}],
#      "cartelle": {"sito-rossi": {"area": "lavoro/clienti"},
#                   "deck-rossi": {"area": "lavoro/clienti", "progetto": "rossi", "nome": "deck"}}}
#
# Una cartella dell'elenco sta in <area>/<progetto>, o in <area>/<progetto>/<nome> se il progetto ha più
# cartelle; "progetto" e "nome" valgono la chiave quando mancano. Senza elenco, o con un elenco rotto, tutto
# resta a un livello come prima. Una cartella vale sia al posto nuovo sia al posto vecchio (accanto alle aree):
# un riordino a metà non nasconde nessun progetto. Lo usano bin/contesto.py, bin/progetti.py, bin/diagnosi.py,
# bin/sync-progetti.sh (`python3 radici.py progetti [BASE]`: un percorso per riga), hooks/scheda-terminale.py e
# hooks/block-dangerous.py. Sola lettura.

PROFONDO = 6  # livelli massimi sotto la base: un elenco rotto non manda il giro in tondo


def base_progetti() -> Path:
    """La cartella dei progetti, come la legge /inizio."""
    pb = os.environ.get("PROJECTS_BASE") or str(Path.home() / "Documents" / "ClaudeCode")
    if pb.startswith("~"):
        pb = str(Path.home()) + pb[1:]
    return Path(pb)


def file_elenco() -> Path:
    return radice_orsa() / "data" / "progetti" / "cartelle.json"


_LETTO: dict = {}


def _pezzi_relativi(testo) -> list:
    """I pezzi di un percorso relativo scritto nell'elenco, o [] se esce dalla base o non è un nome."""
    if not isinstance(testo, str):
        return []
    pezzi = [p for p in testo.replace("\\", "/").split("/") if p]
    if not pezzi or any(p in (".", "..") or p.startswith("~") or ":" in p for p in pezzi):
        return []
    return pezzi


def elenco_cartelle() -> dict:
    """{"aree": [(pezzi, ...)], "posti": {nome: (pezzi, ...)}}: le aree e il posto nuovo di ogni cartella,
    relativi alla base. Vuoto se il file manca o è rotto. Si rilegge solo se il file cambia."""
    f = file_elenco()
    try:
        st = f.stat()
        chiave = (str(f), st.st_mtime_ns, st.st_size)
    except OSError:
        return {"aree": [], "posti": {}}
    if _LETTO.get("chiave") == chiave:
        return _LETTO["valore"]
    valore = {"aree": [], "posti": {}}
    try:
        dati = json.loads(f.read_text(encoding="utf-8-sig"))
        aree = []
        for a in dati.get("aree") or []:
            pezzi = _pezzi_relativi(a.get("id") if isinstance(a, dict) else a)
            if pezzi:
                aree.append(tuple(pezzi))
        voci = {}
        for nome, v in (dati.get("cartelle") or {}).items():
            if not isinstance(v, dict) or len(_pezzi_relativi(nome)) != 1:
                continue
            area = tuple(_pezzi_relativi(v.get("area")))
            progetto, proprio = _pezzi_relativi(v.get("progetto") or nome), _pezzi_relativi(v.get("nome") or nome)
            if area in aree and len(progetto) == 1 and len(proprio) == 1:
                voci[nome] = (area, progetto[0], proprio[0])
        gruppi: dict = {}
        for nome, (area, progetto, _n) in voci.items():
            gruppi.setdefault((area, progetto), []).append(nome)
        posti = {}
        for nome, (area, progetto, proprio) in voci.items():
            soli = len(gruppi[(area, progetto)]) == 1
            posti[nome] = (*area, progetto) if soli else (*area, progetto, proprio)
        valore = {"aree": aree, "posti": posti}
    except (OSError, ValueError, AttributeError, TypeError):
        pass
    _LETTO.update(chiave=chiave, valore=valore)
    return valore


def _relativi_contenitori() -> set:
    """I percorsi relativi che tengono progetti e non sono un progetto: le aree coi loro pezzi ("lavoro" di
    "lavoro/clienti") e un progetto con più cartelle. La base è la tupla vuota."""
    e = elenco_cartelle()
    fuori = {()}
    for area in e["aree"]:
        fuori |= {area[:n] for n in range(1, len(area) + 1)}
    for posto in e["posti"].values():
        if any(posto[:n] in e["aree"] and len(posto) == n + 2 for n in range(1, len(posto))):
            fuori.add(posto[:-1])
    return fuori


def _piega_percorso(p: str) -> str:
    return os.path.normcase(os.path.normpath(p))


def _sotto(percorso, pb: Path | None = None):
    """(pezzi, radice): i pezzi di percorso sotto la base, () per la base stessa, e la base con cui tornano
    (com'è scritta, o coi collegamenti sciolti: /var e /private/var sono la stessa cartella). None se sta fuori."""
    pb = base_progetti() if pb is None else Path(pb)
    percorso = Path(percorso)
    coppie = [(percorso, pb)]
    try:
        coppie.append((percorso.resolve(), pb.resolve()))
    except OSError:
        pass
    for p, b in coppie:
        a, r = _piega_percorso(str(p)), _piega_percorso(str(b))
        if a == r:
            return (), b
        if a.startswith(r.rstrip(os.sep) + os.sep):
            # i pezzi com'erano scritti: su un Mac normcase non cambia niente, su Windows piega le maiuscole
            return tuple(Path(os.path.normpath(str(p))).parts[len(Path(os.path.normpath(str(b))).parts):]), b
    return None


def _relativo(percorso, pb: Path | None = None):
    trovato = _sotto(percorso, pb)
    return trovato[0] if trovato else None


def _fra(rel: tuple, insieme: set) -> bool:
    piegati = {tuple(os.path.normcase(x) for x in voce) for voce in insieme}
    return tuple(os.path.normcase(x) for x in rel) in piegati


def e_contenitore(percorso, pb: Path | None = None) -> bool:
    """True per la base, un'area, un pezzo di area e un progetto con più cartelle."""
    rel = _relativo(percorso, pb)
    return rel is not None and _fra(rel, _relativi_contenitori())


def contenitori(pb: Path | None = None) -> list:
    """I contenitori come percorsi, dalla base in giù."""
    pb = base_progetti() if pb is None else Path(pb)
    return [pb.joinpath(*rel) for rel in sorted(_relativi_contenitori())]


def cartella_di(percorso, pb: Path | None = None) -> Path | None:
    """La cartella di progetto che contiene questo percorso (o che è questo percorso): il primo livello sotto
    il contenitore più profondo. None fuori dalla base, e per un contenitore."""
    trovato = _sotto(percorso, pb)
    if not trovato or not trovato[0]:
        return None
    rel, radice = trovato
    contenitori_rel = _relativi_contenitori()
    n = 0
    while n < len(rel) and _fra(rel[:n + 1], contenitori_rel):
        n += 1
    return Path(radice).joinpath(*rel[:n + 1]) if n < len(rel) else None


def nome_noto(cartella, pb: Path | None = None) -> str:
    """Il nome con cui l'elenco conosce questa cartella di progetto: la sua chiave. Dopo un riordino la cartella
    può chiamarsi "deck" dentro "rossi": le schede, gli handoff e i todo la conoscono come "deck-rossi". Fuori
    dall'elenco vale il nome della cartella."""
    cartella = Path(cartella)
    rel = _relativo(cartella, pb)
    if rel:
        piegato = tuple(os.path.normcase(x) for x in rel)
        for nome, posto in elenco_cartelle()["posti"].items():
            if tuple(os.path.normcase(x) for x in posto) == piegato:
                return nome
    return cartella.name


def _e_cartella(p: Path) -> bool:
    try:
        return p.is_dir()
    except OSError:
        return False


def _collegamento(p: Path) -> bool:
    """Un link simbolico, o una giunzione di Windows: lì il link chiede i privilegi di amministratore, e al posto
    vecchio resta una giunzione, che is_symlink() non riconosce (28/12/2026, #7945)."""
    giunzione = getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", None)
    return p.is_symlink() or giunzione is not None and getattr(os.lstat(p), "st_reparse_tag", 0) == giunzione


def _ponte(p: Path, pb: Path) -> bool:
    """Un collegamento lasciato al posto vecchio verso la stessa cartella nel posto nuovo: non è un secondo
    progetto. Un collegamento verso fuori dalla base (un disco esterno) resta un progetto."""
    try:
        if not _collegamento(p):
            return False
        arrivo = p.resolve()
    except OSError:
        return False
    rel = _relativo(arrivo, pb)
    return bool(rel) and len(rel) > 1


def cartelle_progetti(pb: Path | None = None, nascoste: bool = False) -> list:
    """Ogni cartella di progetto presente, in ordine: scende nei contenitori, salta i collegamenti lasciati al
    posto vecchio. Senza `nascoste` salta i nomi con "." davanti; i nomi con "_" li decide chi chiama."""
    pb = base_progetti() if pb is None else Path(pb)
    contenitori_rel = _relativi_contenitori()
    fuori = []

    def giro(cartella: Path, rel: tuple) -> None:
        try:
            voci = sorted(cartella.iterdir())
        except OSError:
            return
        for p in voci:
            if (p.name.startswith(".") and not nascoste) or not _e_cartella(p):
                continue
            sotto = (*rel, p.name)
            if _fra(sotto, contenitori_rel) and len(sotto) < PROFONDO:
                giro(p, sotto)
            elif not _ponte(p, pb):
                fuori.append(p)

    giro(pb, ())
    return fuori


def trova_progetto(nome: str, pb: Path | None = None) -> Path | None:
    """La cartella col nome dell'elenco (posto nuovo, poi vecchio) o col nome che ha sul disco. None se manca,
    e per un contenitore."""
    pb = base_progetti() if pb is None else Path(pb)
    if not nome or len(_pezzi_relativi(nome)) != 1:
        return None
    posto = elenco_cartelle()["posti"].get(nome)
    candidati = ([pb.joinpath(*posto)] if posto else []) + [pb / nome]
    for c in candidati:
        if _e_cartella(c) and not e_contenitore(c, pb):
            return c
    for c in cartelle_progetti(pb, nascoste=True):
        if c.name == nome:
            return c
    return None


if __name__ == "__main__":
    import sys
    if sys.argv[1:2] == ["pull"] and len(sys.argv) == 3:
        _perche = avvia_col_pull(sys.argv[2])  # bin/sync-progetti.sh: una riga col motivo, niente se il pull può partire
        if _perche:
            sys.stdout.buffer.write((_perche + "\n").encode("utf-8"))
    if sys.argv[1:] == ["di-arturo"]:
        # bin/sync-config.sh: l'indirizzo arriva da stdin, perché Git Bash su Windows riscrive gli argomenti con le barre
        print("arturo" if repo_di_arturo(sys.stdin.buffer.read().decode("utf-8", "replace")) else "altro")
    if sys.argv[1:2] == ["progetti"]:
        for _p in cartelle_progetti(Path(sys.argv[2]) if len(sys.argv) > 2 else None):
            print(_p.as_posix())  # barre dritte anche su Windows: le legge bash
    if sys.argv[1:2] == ["stato"] and len(sys.argv) == 3:
        # git status --porcelain per la barra e gli hook bash, quando la configurazione nomina un filtro
        import subprocess
        try:
            sys.exit(subprocess.run(comando_git(sys.argv[2], "status", "--porcelain"), timeout=60,
                                    env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"}).returncode)
        except (OSError, subprocess.SubprocessError):
            sys.exit(1)
