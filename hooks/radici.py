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
  prendi_lucchetto(), lascia_lucchetto(), togli_se_uguale(), processo_vivo()
                    il lucchetto fra processi di fine-coda, sync_transito e aggiornamenti: uno solo, qui
                    (revisione del 4/12/2026, rilievi n. 17 e 38).

Da bin/ si importa con sys.path.insert(0, <bin>/../hooks). Solo libreria standard, Python 3.8 o
successivo.
"""
from __future__ import annotations

import contextlib
import os
import re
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
