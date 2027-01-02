#!/usr/bin/env python3
"""Titolo e colore della scheda del terminale: il progetto della sessione e il suo stato.

Gira come hook asincrono su SessionStart, UserPromptSubmit, PostToolUse, Notification, Stop,
StopFailure e SessionEnd. Legge l'evento da stdin e scrive sul terminale:
  - il titolo, con OSC 0: "LAVORANDO · <progetto>" mentre la sessione lavora, "SBLOCCA · <progetto>" quando
    aspetta la persona (permesso, domanda, errore, idle_prompt), il solo progetto a turno finito.
    Richieste del 28/10/2026 ("SOLO il titolo del progetto") e del 29/10/2026 ("LAVORANDO" invece di "SBLOCCA"
    quando serve attendere altro output). Claude Code manda idle_prompt 60 secondi dopo la fine del turno anche
    mentre un job in background gira (29/10/2026, il gate di Arturo): a Stop e a idle_prompt l'hook legge il
    transcript, e un job lanciato senza la sua notifica di fine vale "LAVORANDO". Regge solo se Claude Code non lo riscrive: in settings.json c'è
    CLAUDE_CODE_DISABLE_TERMINAL_TITLE=1. Su Terminal di Apple il profilo deve avere spenti
    "Nome processo attivo" nella scheda (ShowActiveProcessInTabTitle), altrimenti accoda "— caffeinate ◂ claude";
  - il colore della scheda, dove il terminale lo sa fare: verde attende, giallo al lavoro,
    rosso se il turno si è fermato per un errore (StopFailure), viola a turno finito se la sessione è già
    chiusa con /fine e la persona non ha più scritto (proposta n. 71). Windows Terminal con DECAC,
    iTerm2 con OSC 6. Gli altri terminali ricevono solo il titolo.
Il progetto viene dallo slug che il risolutore di /inizio stampa ("# CONTESTO <slug>" di
contesto-progetto.py e avvio-progetto.py, "PROGETTO <slug>" di arturo contesto): vale la prima riga così in
tutto lo stdout, perché avvio-progetto.py stampa prima il sync della config (#6400). Prima della risoluzione dal testo intero
dopo "/inizio" (una fonte debole: un file scritto la sostituisce, lo slug no). Senza /inizio vale l'ultima cartella di progetto toccata da Edit o Write
(<PROJECTS_BASE>/<progetto>, di default ~/Documents/ClaudeCode; hook, comandi, skill e file di testa della
config = slug_orsa() ("claude-config" di base, arturo/orsa-slug.local), non piani, memoria e cache; l'handoff in data/handoffs/<slug>/ = <slug>), poi la
cartella di lavoro dopo un cd dentro un progetto, poi la radice git o il nome della cartella. Il progetto dato
dalla persona nella finestra di Volta (fonte "persona") non lo cambia un file scritto, come lo slug di /inizio.
Limite noto: dopo un permesso concesso Claude Code non manda eventi finché lo strumento non finisce, quindi
"SBLOCCA" resta per tutta la durata del comando approvato. Stato e progetto stanno in ~/.claude/cache/scheda/<sessione>.json:
SessionEnd toglie il suo file, SessionStart quelli fermi da una settimana (sessioni chiuse male).
Il progetto che la persona sceglie dalla finestra di Volta (volta_sonda.py progetto, #5292) ha fonte "persona":
nessun evento lo riscrive, nemmeno un altro /inizio, e SessionEnd lascia il file, così la sessione fermata
tiene il suo progetto nell'elenco. Si cambia di nuovo dalla finestra; lo toglie la pulizia dopo una settimana ferma.
La barra in basso (hooks/statusline.js) legge il progetto da questo file: il nome resta come lo ha
trovato la scheda, e la barra lo confronta col repository passando dallo slug dai due lati (#4262).
Su Windows un hook non vede la console della scheda: si attacca a quella del processo claude.exe.
Su macOS e Linux l'hook non ha un terminale di controllo (/dev/tty risponde ENXIO): scrive sul tty del
processo claude, trovato risalendo i padri con ps (18/10/2026: sul Mac le schede non cambiavano mai).
Con ARTURO_SCHEDA_USCITA=<file> le sequenze vanno in quel file (banchi), con ARTURO_SCHEDA_DEV=<cartella>
il tty di claude si cerca lì invece che in /dev (banchi). Ogni errore: exit 0.
Solo libreria standard, Python 3.8+.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
import unicodedata
from datetime import datetime
from pathlib import Path
sys.path.append(str(Path(os.path.realpath(__file__)).parent))
from radici import radice_orsa, slug_progetto  # noqa: E402
import radici as cp  # noqa: E402 - la cartella dei progetti e le sue aree
import scheda_file  # noqa: E402
import aspetto_valori as aspetto  # noqa: E402

EVENTI = {"SessionStart": "nuova", "UserPromptSubmit": "lavoro", "PostToolUse": "lavoro",
          "Notification": "attende", "Stop": "fermo", "StopFailure": "problema", "SessionEnd": "fine"}
# Le notifiche che vogliono davvero la persona (il matcher in settings.json filtra già: qui è la seconda rete).
CHIEDONO = {"permission_prompt", "idle_prompt", "elicitation_dialog", "elicitation_url_dialog",
            "agent_needs_input", "worker_permission_prompt", "workflow_permission_prompt"}
# Il titolo è il progetto; lo stato gli va davanti, senza nasconderlo (29/10/2026).
# Una sessione appena aperta, o col turno finito, non ha niente da sbloccare: mostra il progetto.
TITOLO = {"nuova": "{p}", "fermo": "{p}", "attende": "SBLOCCA · {p}", "lavoro": "LAVORANDO · {p}",
          "problema": "SBLOCCA · {p}", "chiusa": "{p}"}
# Gli eventi che passano la mano alla persona: solo questi suonano la campanella.
FERMANO = {"Notification", "StopFailure"}
# tavolozza: verde, giallo, rosso; viola (magenta) per la sessione chiusa con /fine (proposta n. 71, 18/11/2026)
DECAC = {"nuova": 2, "fermo": 2, "attende": 2, "lavoro": 3, "problema": 1, "chiusa": 5}
RGB = {"nuova": (40, 167, 69), "fermo": (40, 167, 69), "attende": (40, 167, 69), "lavoro": (230, 180, 0),
       "problema": (200, 40, 40), "chiusa": (135, 95, 215)}
CHIUSA_GIORNI = 7  # un handoff più vecchio non segna più la sessione come chiusa
INIZIO = re.compile(r"^\s*/inizio\b(.*)$", re.S)
# Il comando deve eseguire il risolutore (un grep che lo nomina non conta), e la sua riga d'intestazione
# c'è solo se ha trovato il progetto. avvio-progetto.py (la FASE 0 di /inizio nella config) stampa prima
# il sync e poi l'intestazione: si cerca la prima riga d'intestazione in tutto lo stdout (#6400, 26/11/2026).
RISOLUTORE = re.compile(r"(?:^|[\s;&|(])(?:\S*(?:contesto|avvio)-progetto\.py|\S*arturo\s+contesto)(?=\s|$|[;&|)])",
                        re.M)
CONTESTO = re.compile(r"^(?:# CONTESTO|PROGETTO) (\w[\w.-]*)\s*$", re.M)
SCRITTURE = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
# Le cartelle della config che sono lavoro sulla config. Piani, memoria automatica, cache e dati di
# sessione li scrive Claude Code mentre lavora su altro: non rinominano la scheda.
CONFIG = {"hooks", "scripts", "skills", "commands", "agents", "mods", "output-styles", "bin", "tests", "shared",
          "personale", "linux"}
VECCHIO = 7 * 24 * 3600  # secondi: una sessione ferma da una settimana non riparte
# I job in background nel transcript: l'avvio sta nel toolUseResult (comando, agente, Monitor a tempo), la fine
# nella <task-notification> che Claude Code accoda, o nel risultato di TaskStop.
AVVIO_JOB = ('"backgroundTaskId"', '"async_launched"', '"timeoutMs"', '"run_in_background"')
FINE_JOB = re.compile(r"<task-id>([\w-]+)</task-id>.*?<status>(\w+)</status>", re.S)
FERMATO = re.compile(r"stopped task: ([\w-]+)")
MASSIMO_JOB = 2 * 3600  # secondi: un job senza notifica di fine oltre questo tempo si dà per perso
# Un server avviato in background (vite, wrangler dev, http.server) non finisce mai e nessuno ne aspetta l'esito:
# non è lavoro in corso. Il 29/10/2026 due sessioni post-studio avevano vite acceso da ore. Anche la pagina di
# impeccable che aspetta la scelta della persona (serve-question) non è lavoro: tocca a lei.
SERVER = re.compile(r"\b(?:vite|next|nuxt|astro)\b(?!\s+build)|\b(?:npm|pnpm|yarn|bun)\s+(?:run\s+)?(?:dev|start|serve|preview)\b"
                    r"|\b(?:wrangler|netlify)\s+dev\b|-m\s+http\.server|\brunserver\b|\b(?:uvicorn|gunicorn|nodemon|live-server"
                    r"|browser-sync|ngrok)\b|\bflask\s+run\b|\b(?:npx|bunx)\s+serve\b|--watch\b|\btail\s+-[fF]\b|--port\b"
                    r"|\bimpeccable\s+(?:component-review\s+serve|serve-question)\b")


def cache_dir() -> Path:
    radice = str(radice_orsa())
    return Path(radice) / "cache" / "scheda"


def leggi(f: Path) -> dict:
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def progetto_da_cartella(cwd: str) -> str:
    """La radice git (il repo principale anche da un worktree), altrimenti la cartella della base dei progetti,
    anche da una sua sottocartella (libro/bozze è il libro, #7523), altrimenti il nome della cartella."""
    for argomenti in (["rev-parse", "--path-format=absolute", "--git-common-dir"], ["rev-parse", "--show-toplevel"]):
        try:
            r = subprocess.run(["git", "-C", cwd, *argomenti], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=3)
        except (OSError, subprocess.SubprocessError):
            break
        uscita = r.stdout.strip()
        if r.returncode == 0 and uscita:
            p = Path(uscita)
            return cp.nome_noto(p.parent if p.name == ".git" else p)
    # Il progetto è il primo livello sotto la base o sotto un'area, col nome che ha nell'elenco (#7665).
    cartella = cp.cartella_di(Path(cwd))
    if cartella is not None and cartella.name[:1] not in "._":
        return cp.nome_noto(cartella)
    return Path(cwd).name or "claude"


def progetto_da_prompt(prompt: str) -> str:
    """Il testo dopo "/inizio" fino a "--": "/inizio due mondi spoleto" dà "due mondi spoleto"."""
    m = INIZIO.match(prompt or "")
    if not m:
        return ""
    parole, trattino = [], False
    for parola in m.group(1).split():
        if parola == "--":
            trattino = True
            break
        if not parola.startswith("-"):
            parole.append(re.sub(r"[^\w.-]", "", parola))
    testo = " ".join(p for p in parole if p)
    if not trattino and testo:
        testo = nome_da_risolutore(testo)
    return testo[:40]


def nome_da_risolutore(testo: str) -> str:
    """Il nome come lo separa arturo contesto: "/inizio arturo sistema la landing" dà "arturo", e una frase
    senza progetto ("oggi ho scaricato molti documenti, riordinameli") non dà nessun nome (2/11/2026,
    #4480). Senza il risolutore vale il testo intero, come prima."""
    try:
        import importlib.util
        percorso = Path(os.path.realpath(__file__)).parent.parent / "bin" / "contesto.py"
        spec = importlib.util.spec_from_file_location("arturo_contesto_scheda", percorso)
        if spec is None or spec.loader is None:
            return testo
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)
        nome = modulo.risolvi_nome(testo)[0]
    except Exception:  # noqa: BLE001 - il titolo della scheda non deve mai rompere l'hook
        return testo
    return nome if isinstance(nome, str) else testo


def progetto_da_strumento(dati: dict) -> tuple:
    """(progetto, fonte) da un PostToolUse: lo slug risolto da /inizio, o la cartella di un file scritto."""
    nome = str(dati.get("tool_name") or "")
    entrata = dati.get("tool_input") if isinstance(dati.get("tool_input"), dict) else {}
    if nome == "Bash":
        risposta = dati.get("tool_response")
        uscita = risposta.get("stdout") if isinstance(risposta, dict) else risposta
        testo = str(uscita or "").replace("\r\n", "\n")
        m = CONTESTO.search(testo) if RISOLUTORE.search(str(entrata.get("command") or "")) else None
        return (m.group(1)[:60], "inizio") if m else ("", "")  # 60: il tetto di docs/scheda-sessione.md
    if nome not in SCRITTURE:
        return "", ""
    percorso = Path(str(entrata.get("file_path") or entrata.get("notebook_path") or "")).expanduser()
    config_dir = Path(os.path.expanduser(os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude"))
    config = dentro(percorso, config_dir)
    if config is not None:
        # L'handoff di /fine (data/handoffs/<slug>/) dice il progetto anche a chi non ha scritto nella sua
        # cartella: la sessione di Spoleto lavorava nel browser e nelle email (14/11/2026).
        if len(config) >= 4 and config[:2] == ("data", "handoffs") and config[2][:1] not in "._":
            slug = slug_progetto(config[2])  # la cartella può chiamarsi abc-12.34 (segnalazione n. 152, #7519)
            if 0 < len(slug) <= 40:
                return slug, "file"
        return (slug_orsa(config_dir), "file") if len(config) == 1 or config[0] in CONFIG else ("", "")
    # La cartella dei progetti come la legge contesto.base_progetti() di Arturo.
    cartella = cp.cartella_di(percorso)
    if cartella is None or dentro(percorso, cartella) in (None, ()):
        return "", ""
    return progetto_in_base(cartella), "file"


def slug_orsa(config_dir: Path) -> str:
    """Lo slug del progetto della config: la prima riga di arturo/orsa-slug.local, se è uno slug valido,
    altrimenti "claude-config". Chi chiama la sua config "orsa" lo scrive lì (1/12/2026)."""
    try:
        for riga in (config_dir / "arturo" / "orsa-slug.local").read_text(encoding="utf-8").splitlines():
            riga = riga.split("#", 1)[0].strip()
            if riga:
                return riga if re.fullmatch(r"[a-z0-9][a-z0-9-]{0,39}", riga) else "claude-config"
    except OSError:
        pass
    return "claude-config"


def progetto_in_base(cartella: Path) -> str:
    """Il progetto di una cartella di progetto della base (cp.cartella_di: accanto alle altre o dentro
    un'area). Una cartella accanto ai progetti che è un worktree (.git è un file) vale il repo principale:
    "arturo-inizio-5465" è arturo, non un progetto nuovo (12/11/2026)."""
    if (cartella / ".git").is_file():
        return progetto_da_cartella(str(cartella))[:40]
    return cp.nome_noto(cartella)[:40]


def istante(testo) -> float:
    """Il timestamp ISO del transcript in secondi, o adesso se manca."""
    try:
        return datetime.fromisoformat(str(testo).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return time.time()


def job_in_corso(transcript: str, adesso: float) -> bool:
    """True se il transcript ha un job in background lanciato e ancora senza la sua notifica di fine."""
    aperti, comandi = {}, {}
    try:
        righe = open(transcript, encoding="utf-8", errors="replace")
    except (OSError, ValueError):
        return False
    with righe:
        for riga in righe:
            if not any(s in riga for s in AVVIO_JOB) and "<task-notification>" not in riga and "stopped task:" not in riga:
                continue
            try:
                d = json.loads(riga)
            except ValueError:
                continue
            if not isinstance(d, dict):
                continue
            contenuto = d.get("message", {}).get("content") if isinstance(d.get("message"), dict) else None
            blocchi = [b for b in contenuto if isinstance(b, dict)] if isinstance(contenuto, list) else []
            for b in blocchi:
                if b.get("type") == "tool_use" and isinstance(b.get("input"), dict):
                    comandi[b.get("id")] = str(b["input"].get("command") or "")
            r = d.get("toolUseResult")
            if isinstance(r, dict):
                quando = istante(d.get("timestamp"))
                if r.get("backgroundTaskId"):
                    comando = "".join(comandi.get(b.get("tool_use_id"), "") for b in blocchi)
                    if not SERVER.search(comando):
                        aperti[str(r["backgroundTaskId"])] = quando + MASSIMO_JOB
                elif r.get("status") == "async_launched" and r.get("agentId"):
                    aperti[str(r["agentId"])] = quando + MASSIMO_JOB
                elif r.get("taskId") and "timeoutMs" in r and not r.get("persistent"):
                    aperti[str(r["taskId"])] = quando + float(r.get("timeoutMs") or 0) / 1000
                for m in FERMATO.finditer(str(r.get("message") or "")):
                    aperti.pop(m.group(1), None)
            if d.get("type") in ("user", "queue-operation"):
                for m in FINE_JOB.finditer(riga):
                    if m.group(2) != "running":
                        aperti.pop(m.group(1), None)
    return any(scade > adesso for scade in aperti.values())


def ultimo_messaggio(transcript: str) -> float:
    """L'istante dell'ultimo messaggio scritto dalla persona, dalla coda del transcript: non i risultati degli
    strumenti, non i promemoria di sistema. 0 se non c'è o non si legge."""
    try:
        with open(transcript, "rb") as t:
            t.seek(0, 2)
            t.seek(max(0, t.tell() - 262144))
            righe = t.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return 0.0
    for riga in reversed(righe):
        if '"type":"user"' not in riga.replace(" ", ""):
            continue
        try:
            voce = json.loads(riga)
        except ValueError:
            continue
        if voce.get("type") != "user" or voce.get("isMeta") or voce.get("isCompactSummary"):
            continue
        contenuto = (voce.get("message") or {}).get("content")
        if isinstance(contenuto, list) and any(isinstance(c, dict) and c.get("type") == "tool_result" for c in contenuto):
            continue
        return istante(voce["timestamp"]) if voce.get("timestamp") else 0.0
    return 0.0


def sessione_chiusa(sessione: str, transcript: str, adesso: float) -> str:
    """Lo slug dell'handoff che /fine ha scritto per questa sessione ("- Sessione: <id>"), se c'è, è degli ultimi
    CHIUSA_GIORNI giorni e la persona non ha più scritto dopo. Altrimenti "". Proposta n. 71 (18/11/2026)."""
    if not re.match(r"^[\w-]{8,64}$", sessione):
        return ""
    riga, migliore, slug = f"- Sessione: {sessione}", 0.0, ""
    try:
        for f in (radice_orsa() / "data" / "handoffs").glob("*/HANDOFF_*.md"):
            try:
                quando = f.stat().st_mtime
                if quando < adesso - CHIUSA_GIORNI * 86400 or quando <= migliore:
                    continue
                if riga in f.read_text(encoding="utf-8", errors="replace").splitlines():
                    migliore, slug = quando, slug_progetto(f.parent.name)
            except OSError:
                continue
    except OSError:
        return ""
    if slug and transcript and ultimo_messaggio(transcript) > migliore:
        return ""  # riaperta: la persona ha scritto dopo il /fine
    return slug


def dentro(percorso: Path, radice: Path):
    """Le parti di percorso sotto radice, o None se sta fuori (Path.is_relative_to è solo dal 3.9)."""
    try:
        return percorso.relative_to(radice).parts
    except ValueError:
        return None


def sequenze(stato: str, progetto: str, campanella: bool = False) -> str:
    # Fuori ogni carattere di controllo (C0, DEL, C1: U+009C chiude un OSC) e di formato (U+202E rovescia il testo).
    pulito = "".join(c for c in progetto if unicodedata.category(c) not in ("Cc", "Cf"))[:40]
    if stato == "fine":
        testo = "\x1b]0;\x07"
        if os.environ.get("TERM_PROGRAM") == "iTerm.app":
            testo += "\x1b]6;1;bg;*;default\x07"
        return testo
    testo = f"\x1b]0;{TITOLO[stato].format(p=pulito)}\x07"
    # I colori scelti dalla persona in personale/aspetto.json vincono su quelli di serie (proposta n. 73).
    try:
        suoi = (aspetto.leggi()[0].get("scheda") or {})
    except Exception:
        suoi = {}
    if os.environ.get("WT_SESSION"):
        return testo + f"\x1b[2;15;{(suoi.get('decac') or {}).get(stato, DECAC[stato])},|"
    if os.environ.get("TERM_PROGRAM") == "iTerm.app":
        r, g, b = (suoi.get("colori") or {}).get(stato, RGB[stato])
        return (testo + f"\x1b]6;1;bg;red;brightness;{r}\x07"
                f"\x1b]6;1;bg;green;brightness;{g}\x07\x1b]6;1;bg;blue;brightness;{b}\x07")
    # Terminal di Apple non colora la scheda, ma segna con una campanella la scheda in secondo
    # piano che riceve un BEL, finché non ci si entra: è il suo "tocca a te" (18/10/2026).
    if campanella and os.environ.get("TERM_PROGRAM") == "Apple_Terminal":
        testo += "\x07"
    return testo


def scrivi_windows(testo: str) -> None:
    """Scrive nella console di claude.exe: quella dell'hook è nascosta e non arriva alla scheda."""
    import ctypes
    import ctypes.wintypes as w

    k = ctypes.WinDLL("kernel32", use_last_error=True)

    class Voce(ctypes.Structure):
        _fields_ = [("dwSize", w.DWORD), ("cntUsage", w.DWORD), ("th32ProcessID", w.DWORD),
                    ("th32DefaultHeapID", ctypes.c_void_p), ("th32ModuleID", w.DWORD), ("cntThreads", w.DWORD),
                    ("th32ParentProcessID", w.DWORD), ("pcPriClassBase", ctypes.c_long), ("dwFlags", w.DWORD),
                    ("szExeFile", ctypes.c_char * 260)]

    k.CreateToolhelp32Snapshot.restype = w.HANDLE
    foto = k.CreateToolhelp32Snapshot(2, 0)
    voce = Voce()
    voce.dwSize = ctypes.sizeof(Voce)
    padri = {}
    ok = k.Process32First(foto, ctypes.byref(voce))
    while ok:
        padri[voce.th32ProcessID] = (voce.th32ParentProcessID, voce.szExeFile.decode(errors="replace").lower())
        ok = k.Process32Next(foto, ctypes.byref(voce))
    k.CloseHandle(foto)
    pid, passi = os.getpid(), 0
    while pid in padri and passi < 40:
        padre, nome = padri[pid]
        if nome == "claude.exe":
            break
        pid, passi = padre, passi + 1
    else:
        return
    if pid not in padri or padri[pid][1] != "claude.exe":
        return
    k.FreeConsole()
    if not k.AttachConsole(pid):
        return
    try:
        k.CreateFileW.restype = w.HANDLE
        h = k.CreateFileW("CONOUT$", 0x40000000 | 0x80000000, 3, None, 3, 0, None)
        if h in (None, w.HANDLE(-1).value):
            return
        scritti = w.DWORD()
        k.WriteConsoleW(h, testo, len(testo), ctypes.byref(scritti), None)
        k.CloseHandle(h)
    finally:
        k.FreeConsole()


def tty_di_claude() -> str:
    """Il tty del processo claude più vicino fra i padri, o "" se non c'è."""
    pid = os.getppid()
    for _ in range(40):
        try:
            r = subprocess.run(["ps", "-o", "ppid=,tty=,comm=", "-p", str(pid)], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=3)
        except (OSError, subprocess.SubprocessError):
            return ""
        parti = r.stdout.split(None, 2)
        if len(parti) < 3:
            return ""
        padre, tty, nome = parti
        # Senza maiuscole: su macOS "Claude" apre lo stesso programma (segnalazione 169, 29/12/2026). L'app desktop
        # si chiama "Claude" anche lei, ma non ha un tty.
        if Path(nome.strip()).name.lower() == "claude" and re.fullmatch(r"(ttys?|pts/)\w+", tty):
            return str(Path(os.environ.get("ARTURO_SCHEDA_DEV") or "/dev") / tty)
        if not padre.isdigit() or int(padre) <= 1:
            return ""
        pid = int(padre)
    return ""


def scrivi(testo: str) -> None:
    uscita = os.environ.get("ARTURO_SCHEDA_USCITA")
    if uscita:
        with open(uscita, "a", encoding="utf-8") as f:
            f.write(testo)
        return
    if os.name == "nt":
        scrivi_windows(testo)
        return
    try:
        with open("/dev/tty", "w", encoding="utf-8") as tty:
            tty.write(testo)
        return
    except OSError:
        pass  # niente terminale di controllo: il caso normale di un hook
    percorso = tty_di_claude()
    if percorso:
        with open(percorso, "w", encoding="utf-8") as tty:
            tty.write(testo)


def pulisci(adesso: float) -> None:
    """Toglie lo stato delle sessioni chiuse male (niente SessionEnd): fermo da più di VECCHIO."""
    for vecchio in [*cache_dir().glob("*.json"), *cache_dir().glob("*.tmp")]:
        try:
            if adesso - vecchio.stat().st_mtime > VECCHIO:
                vecchio.unlink()
        except OSError:
            pass


def main() -> int:
    adesso = time.time()
    dati = json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}")
    evento = str(dati.get("hook_event_name") or "")
    stato = EVENTI.get(evento)
    if not stato or (evento == "Notification" and dati.get("notification_type") not in CHIEDONO):
        return 0
    # Turno finito o sessione ferma da un minuto, ma con un job in background che deve ancora rispondere.
    if evento == "Stop" or dati.get("notification_type") == "idle_prompt":
        if job_in_corso(str(dati.get("transcript_path") or ""), adesso):
            stato = "lavoro"
    # A turno finito, una sessione già chiusa con /fine diventa viola (proposta n. 71).
    if stato == "fermo" and sessione_chiusa(re.sub(r"[^\w-]", "", str(dati.get("session_id") or ""))[:64],
                                            str(dati.get("transcript_path") or ""), adesso):
        stato = "chiusa"
    sessione = re.sub(r"[^\w-]", "", str(dati.get("session_id") or ""))[:64] or "nessuna"
    f = cache_dir() / f"{sessione}.json"
    if dati.get("hook_event_name") == "SessionStart":
        pulisci(adesso)
    salvato = leggi(f)
    # Gli hook asincroni possono arrivare fuori ordine: vale l'evento partito per ultimo.
    if adesso < float(salvato.get("quando") or 0):
        return 0
    # Lo slug risolto da /inizio ("inizio") non lo scavalca un file toccato; il testo scritto dopo /inizio
    # ("prompt") sì, perché può essere un nome che il risolutore non ha trovato.
    persona = salvato.get("fonte") == "persona" and bool(salvato.get("progetto"))
    progetto, fonte = ("", "") if persona else (progetto_da_prompt(str(dati.get("prompt") or "")), "prompt")
    if not progetto and evento == "PostToolUse":
        progetto, fonte = progetto_da_strumento(dati)
        # un progetto già deciso (persona, inizio, volta, teletrasporto) non lo cambia un file scritto: la regola
        # delle fonti sta in scheda_file.py (C1, 22/11/2026)
        if progetto and scheda_file.cede(salvato.get("fonte"), fonte):
            progetto = ""
        # Un cd di Bash dentro un progetto sposta una scheda che conosce solo la cartella: una richiesta
        # libera aperta nella base dei progetti non resta "Senza progetto" mentre lavora in uno (14/11/2026).
        if not progetto and salvato.get("fonte") in (None, "", "cartella"):
            cwd = str(dati.get("cwd") or "")
            cartella = cp.cartella_di(Path(cwd)) if cwd else None
            if cartella is not None:
                progetto, fonte = progetto_in_base(cartella), "cartella"
    if not progetto:
        progetto, fonte = salvato.get("progetto") or "", salvato.get("fonte") or ""
    if not progetto:
        progetto, fonte = progetto_da_cartella(str(dati.get("cwd") or os.getcwd())), "cartella"
    if stato == "fine":
        if not persona:
            try:
                f.unlink()
            except OSError:
                pass
    elif salvato.get("stato") == stato and salvato.get("progetto") == progetto and salvato.get("fonte") == fonte:
        return 0  # niente cambia: è il caso comune di PostToolUse
    else:
        # Un evento partito dopo può aver scritto mentre questo leggeva: si ricontrolla, poi si scrive in
        # un file a parte e si sostituisce, così nessuno legge uno stato scritto a metà.
        if adesso < float(leggi(f).get("quando") or 0):
            return 0
        scheda_file.imposta_progetto(sessione, progetto, fonte, stato=stato, quando=adesso)
    scrivi(sequenze(stato, progetto, campanella=evento in FERMANO and stato != "lavoro"))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
