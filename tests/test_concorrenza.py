#!/usr/bin/env python3
"""CZ01-CZ13: la concorrenza in bin/, dalla revisione di Arturo del 4/12/2026 (rilievi n. 17, 31, 38-42).

Ogni caso lancia processi veri insieme. Un ritardo messo in mezzo al codice (dopo la lettura, prima della
scrittura) apre la finestra della corsa sempre allo stesso modo: sulla base il caso è rosso a ogni giro.

CZ01 bin/fine-coda.py: quattro code vedono lo stesso lucchetto morto. Una sola alla volta tiene il lucchetto,
     e alla fine l'hanno avuto tutte (rilievo n. 17, lucchetto unico in hooks/radici.py).
CZ02 bin/sync_transito.py: due giri vedono lo stesso lucchetto morto. Un solo giro lo prende (rilievo n. 17).
CZ03 bin/aggiornamenti.py: due chiusure vedono lo stesso aggiornamento.lock orfano. Una sola applica, l'altra
     esce "occupato" (rilievo n. 38).
CZ04 bin/memoria.py: quattro /fine aggiungono insieme una decisione alla stessa scheda: restano tutte e quattro
     (rilievo n. 39).
CZ05 bin/memoria.py: quattro note salvate insieme hanno tutte la loro voce in ricordate.json; con un registro
     rotto la nota si ferma con uscita 2 e il registro resta com'era (rilievo n. 39).
CZ06 bin/scoperta.py: quattro confronti insieme lasciano in manuali.jsonl le righe di tutte e quattro le
     sessioni; quattro risposte insieme a quattro proposte diverse restano tutte (rilievo n. 41).
CZ07 bin/personale.py hook-precedenti --applica: un settings.json con un evento o una chiave della forma
     sbagliata ferma tutto prima di copiare i file, con uscita 2 (rilievo n. 42).
CZ08 bin/todo_store.py e bin/contesto.py: un todo chiuso o creato alle 00:30 ora italiana è di quel giorno,
     non del giorno prima in UTC (rilievo n. 40). Su Windows TZ non vale: salta.
CZ09 bin/unisci.py: un'unione che si ferma dopo le scritture rimette i todo del perdente e non cancella il todo
     chiuso intanto da un'altra sessione (rilievo n. 31).
CZ10 bin/rotazione.py, intervista.py, spazi.py, storico.py, fascicolo.py, nome.py: due scritture insieme dello
     stesso file non usano lo stesso temporaneo (radici.scrivi_atomico, "cosa togliere" del referto).
CZ11 bin/personale.py hook-precedenti --applica: un disco pieno a metà della scrittura lascia settings.json
     com'era (rilievo n. 42).
CZ12 hooks/radici.togli_se_uguale e bin/todo_store.Lucchetto con tre processi (5/12/2026): B toglie un lucchetto
     che ha letto morto, ma intanto A ne ha preso uno nuovo; mentre B lavora, D prova a prendere il posto. Il
     lucchetto di A resta al suo posto, e D non entra. Prima B spostava il lucchetto di A su un altro nome: D
     prendeva il posto libero, il lucchetto di A non tornava più e A e D stavano dentro insieme. Il caso gira
     in un processo solo, con le mosse di A e D messe dentro le letture di B.
CZ13 hooks/radici.py togli_se_uguale su un lucchetto vivo, con un contenuto letto prima che non c'è più: il lucchetto
     non resta mai assente, quindi un terzo processo non lo crea nel frattempo, e il lucchetto vivo resta com'era.
     Senza un processo: il terzo che crea il lucchetto entra dentro os.rename, sempre allo stesso punto. Prima
     togli_se_uguale spostava il lucchetto e poi lo rileggeva: in quella finestra due code lo tenevano insieme
     (CZ01 rosso sul gate macOS del 5/12/2026, una volta su molte).

Sulla base be7c688 sono rossi tutti e tredici.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI))
from salti_windows import attesi_senza_salti, dichiara  # noqa: E402

CASI = ["CZ01", "CZ02", "CZ03", "CZ04", "CZ05", "CZ06", "CZ07", "CZ08", "CZ09", "CZ10", "CZ11", "CZ12", "CZ13"]


# --- attrezzi -----------------------------------------------------------------------------------------------

def env_di(home: Path, **extra) -> dict:
    e = dict(os.environ, HOME=str(home), USERPROFILE=str(home), ARTURO_TELEMETRIA="0", PYTHONDONTWRITEBYTECODE="1",
             ARTURO_AGGIORNAMENTI="manuali", ARTURO_MEMORIA="1",
             ARTURO_TODO=str(home / ".claude" / "data" / "todo" / "eventi.jsonl"))
    for k in ("CLAUDE_CONFIG_DIR", "ARTURO_RADICE", "FINE_CODA_CLAUDE", "SYNC_TRANSITO_CLAUDE", "ARTURO_DA_TAG",
              "CLAUDE_CODE_SESSION_ID", "PROJECTS_BASE", "ARTURO_CODICE", "CLAUDE_PLUGIN_ROOT"):
        e.pop(k, None)
    e.update(extra)
    return e


def casa(tmp: Path, nome: str) -> Path:
    home = tmp / nome
    (home / ".claude" / "session-env").mkdir(parents=True)
    return home


def pid_morto() -> int:
    p = subprocess.Popen([sys.executable, "-c", "pass"])
    p.wait()
    return p.pid


def insieme(repo: Path, caso: str, home: Path, n: int, extra: dict | None = None, **env) -> list:
    """Lancia `n` lavoratori di `caso` che partono nello stesso istante. Torna i loro esiti."""
    via = time.time() + 2.5
    processi = []
    for i in range(n):
        argomenti = json.dumps({"repo": str(repo), "caso": caso, "i": i, "via": via, "home": str(home),
                                **(extra or {})})
        processi.append(subprocess.Popen([sys.executable, "-B", str(Path(__file__).resolve()), "--lavoro", argomenti],
                                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                         encoding="utf-8", errors="replace", env=env_di(home, **env)))
    esiti = []
    for p in processi:
        out, err = p.communicate(timeout=120)
        esiti.append((p.returncode, out, err))
    return esiti


def registro(home: Path) -> Path:
    return home / "concorrenza.log"


def contemporanei(home: Path) -> tuple:
    """(massimo di lavoratori dentro insieme, quanti sono entrati) dal registro delle entrate e delle uscite."""
    dentro = massimo = entrati = 0
    f = registro(home)
    for riga in (f.read_text(encoding="utf-8").splitlines() if f.exists() else []):
        if riga.startswith("dentro"):
            dentro += 1
            entrati += 1
            massimo = max(massimo, dentro)
        elif riga.startswith("fuori"):
            dentro -= 1
    return massimo, entrati


def breve(esiti: list) -> str:
    return "; ".join(f"rc {rc} {(out + err).strip()[-160:]!r}" for rc, out, err in esiti)


def lancia(cmd: list, env: dict, cwd: Path | None = None, timeout: int = 120):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env,
                          cwd=str(cwd) if cwd else None, timeout=timeout)


# --- i lavoratori: girano in un processo loro, col codice di --repo -----------------------------------------

def modulo(repo: Path, rel: str, nome: str):
    spec = importlib.util.spec_from_file_location(nome, str(repo / rel))
    m = importlib.util.module_from_spec(spec)
    sys.modules[nome] = m
    spec.loader.exec_module(m)
    return m


def dopo(funzione, secondi: float):
    """La funzione, con una pausa dopo la sua risposta: chi ha letto decide tardi."""
    def lenta(*a, **k):
        risposta = funzione(*a, **k)
        time.sleep(secondi)
        return risposta
    return lenta


def scrivi_registro(home: Path, riga: str) -> None:
    fd = os.open(str(registro(home)), os.O_WRONLY | os.O_CREAT | os.O_APPEND)
    try:
        os.write(fd, (riga + "\n").encode("ascii"))
    finally:
        os.close(fd)


def tieni(home: Path, secondi: float = 0.8) -> None:
    scrivi_registro(home, f"dentro {os.getpid()}")
    time.sleep(secondi)
    scrivi_registro(home, f"fuori {os.getpid()}")


def aspetta(via: float) -> None:
    time.sleep(max(0.0, via - time.time()))


def lavoro(a: dict) -> int:
    repo, caso, i, home = Path(a["repo"]), a["caso"], a["i"], Path(a["home"])
    ritardo = 0.3 + 0.25 * i  # ognuno decide in un momento suo: la corsa si ripete uguale a ogni giro
    if caso == "fine-coda":
        fc = modulo(repo, "bin/fine-coda.py", "fine_coda_prova")
        fc.viva = dopo(fc.viva, ritardo)
        radici = sys.modules.get("radici")
        if radici is not None and hasattr(radici, "processo_vivo"):
            radici.processo_vivo = dopo(radici.processo_vivo, ritardo)
        aspetta(a["via"])
        preso = fc.prendi_lucchetto()
        if preso is None:
            print("NIENTE")
            return 0
        tieni(home)
        fc.lascia_lucchetto(preso)
        return 0
    if caso == "sync":
        st = modulo(repo, "bin/sync_transito.py", "sync_transito_prova")
        if hasattr(st, "viva"):
            st.viva = dopo(st.viva, ritardo)
        radici = sys.modules.get("radici")
        if radici is not None and hasattr(radici, "processo_vivo"):
            radici.processo_vivo = dopo(radici.processo_vivo, ritardo)
        aspetta(a["via"])
        preso = st.prendi_lucchetto()
        if preso is None:
            print("NIENTE")
            return 0
        tieni(home)
        st.lascia_lucchetto(preso)
        return 0
    if caso == "aggiornamento":
        ag = modulo(repo, "bin/aggiornamenti.py", "aggiornamenti_prova")
        ag._lucchetto_orfano = dopo(ag._lucchetto_orfano, ritardo)
        aspetta(a["via"])
        rc = ag.cmd_applica(home / ".claude", fare=lambda _r: tieni(home) or 0, occupato=8)
        print(f"RC {rc}")
        return 0
    if caso == "scheda":
        me = modulo(repo, "bin/memoria.py", "memoria_prova")
        me.aggiorna_scheda = dopo(me.aggiorna_scheda, ritardo)
        aspetta(a["via"])
        return me.main(["scheda", "libro", "--decisione", f"Decisione numero {i}"])
    if caso == "nota":
        me = modulo(repo, "bin/memoria.py", "memoria_prova")
        me.leggi_registro = dopo(me.leggi_registro, ritardo)
        aspetta(a["via"])
        return me.main(["nota", "--tipo", "feedback", "--nome", f"nota-numero-{i}", "--descrizione",
                        f"La nota numero {i}", "--testo", f"Il testo della nota numero {i}."])
    if caso == "confronta":
        sc = modulo(repo, "bin/scoperta.py", "scoperta_prova")
        originale = sc._righe

        def righe(percorso):
            fuori = list(originale(percorso))
            if Path(percorso).name == "manuali.jsonl":
                time.sleep(ritardo)
            return iter(fuori)
        sc._righe = righe
        aspetta(a["via"])
        print(f"RIGHE {sc.confronta(a['sessioni'][i])}")
        return 0
    if caso == "rispondi":
        sc = modulo(repo, "bin/scoperta.py", "scoperta_prova")
        sc.leggi_proposte = dopo(sc.leggi_proposte, ritardo)
        aspetta(a["via"])
        return sc.rispondi(f"proposta{i}", "no")
    if caso == "temporaneo":
        # Ognuno scrive una volta, 0.1 s dopo l'altro; os.replace aspetta 0.3 s. Con un temporaneo dal nome fisso
        # il primo sposta anche il temporaneo del secondo, e il replace del secondo non trova più niente.
        cosa = a["modulo"]
        m = modulo(repo, f"bin/{cosa}.py", f"{cosa}_prova")
        os.replace = _replace_lento(os.replace)
        aspetta(a["via"] + 0.1 * i)
        try:
            if cosa == "rotazione":
                m.scrivi(home / ".claude" / "arturo" / "rotazione.txt", f"scrittura {i}\n")
            elif cosa == "fascicolo":
                m.scrivi(home / "fascicolo" / "indice.md", f"scrittura {i}\n")
            elif cosa == "nome":
                m.main(["Pippo"])
            elif cosa == "storico":
                m.scrivi_indice({"lavori": [], "scrittura": i})
            else:
                m.scrivi_stato({"scrittura": i})
        except OSError as e:
            print(f"ERRORE {type(e).__name__}: {e}")
            return 1
        return 0
    if caso == "disco-pieno":
        pe = modulo(repo, "bin/personale.py", "personale_prova")
        apri = io.open

        class Pieno:
            """Un file in scrittura che a metà del settings.json risponde "disco pieno"."""

            def __init__(self, f):
                self._f = f

            def write(self, testo):
                if '"hooks"' in testo:
                    self._f.write(testo[: len(testo) // 2])
                    self._f.flush()
                    raise OSError(28, "No space left on device")
                return self._f.write(testo)

            def __enter__(self):
                return self

            def __exit__(self, *x):
                return self._f.__exit__(*x)

            def __getattr__(self, nome):
                return getattr(self._f, nome)

        def apri_pieno(file, mode="r", *x, **k):
            f = apri(file, mode, *x, **k)
            return Pieno(f) if "w" in mode and "b" not in mode else f
        io.open = apri_pieno
        try:
            rc = pe.main(["hook-precedenti", "--applica"])
        except OSError as e:
            print(f"ERRORE {e}")
            return 1
        return rc
    raise SystemExit(f"lavoro sconosciuto: {caso}")


def _replace_lento(originale):
    def lento(*a, **k):
        time.sleep(0.3)
        return originale(*a, **k)
    return lento


# --- i casi -------------------------------------------------------------------------------------------------

def cz01(repo: Path, tmp: Path) -> list:
    home = casa(tmp, "h01")
    lucchetto = home / ".claude" / "session-env" / "fine-coda.lock"
    lucchetto.write_text(f"{pid_morto()}\n", encoding="ascii")
    esiti = insieme(repo, "fine-coda", home, 4, FINE_CODA_CLAUDE=str(home / ".claude"), FINE_CODA_ATTESA="30")
    massimo, entrati = contemporanei(home)
    if massimo != 1 or entrati != 4 or any(rc != 0 for rc, _, _ in esiti):
        return [f"CZ01 coda di /fine: {massimo} insieme col lucchetto, {entrati} su 4 entrate. {breve(esiti)}"]
    for rel in ("bin/fine-coda.py", "bin/sync_transito.py"):
        if "O_EXCL" in (repo / rel).read_text(encoding="utf-8"):
            return [f"CZ01 {rel} ha ancora un lucchetto suo: il lucchetto è uno solo, in hooks/radici.py"]
    if lucchetto.exists() or any(home.glob(".claude/session-env/fine-coda.lock.*")):
        return [f"CZ01 a code finite restano lucchetti: {sorted(p.name for p in (home / '.claude' / 'session-env').iterdir())}"]
    return []


def cz02(repo: Path, tmp: Path) -> list:
    home = casa(tmp, "h02")
    (home / ".claude" / ".git-sync").mkdir()
    (home / ".claude" / ".git-sync" / "lock").write_text(f"{pid_morto()}\n", encoding="ascii")
    esiti = insieme(repo, "sync", home, 2, SYNC_TRANSITO_CLAUDE=str(home / ".claude"))
    massimo, entrati = contemporanei(home)
    if massimo != 1 or entrati != 1 or any(rc != 0 for rc, _, _ in esiti):
        return [f"CZ02 giri del sync: {massimo} insieme col lucchetto, {entrati} entrati (atteso 1). {breve(esiti)}"]
    return []


def cz03(repo: Path, tmp: Path) -> list:
    if os.name == "nt":  # su Windows il lucchetto dell'aggiornamento ha solo la scadenza, senza il pid
        dichiara("CZ03", "su Windows il lucchetto dell'aggiornamento ha solo la scadenza, senza il pid")
        return []
    home = casa(tmp, "h03")
    blocco = home / ".claude" / "session-env" / "aggiornamento.lock"
    blocco.mkdir()
    (blocco / "pid").write_text(str(pid_morto()), encoding="utf-8")
    esiti = insieme(repo, "aggiornamento", home, 2)
    massimo, entrati = contemporanei(home)
    uscite = sorted(out.strip().splitlines()[-1] if out.strip() else "?" for _, out, _ in esiti)
    if massimo != 1 or entrati != 1 or uscite != ["RC 0", "RC 8"]:
        return [f"CZ03 aggiornamento: {massimo} insieme, {entrati} applicati, uscite {uscite}. {breve(esiti)}"]
    return []


def cz04(repo: Path, tmp: Path) -> list:
    home = casa(tmp, "h04")
    r = lancia([sys.executable, "-B", str(repo / "bin" / "memoria.py"), "scheda", "libro", "--cosa", "Un libro di prova"],
               env_di(home))
    if r.returncode != 0:
        return [f"CZ04 la scheda non nasce: rc {r.returncode} {r.stderr[-200:]!r}"]
    esiti = insieme(repo, "scheda", home, 4)
    scheda = home / ".claude" / "data" / "memory" / "progetti" / "progetto-libro.md"
    testo = scheda.read_text(encoding="utf-8") if scheda.exists() else ""
    mancano = [i for i in range(4) if f"Decisione numero {i}" not in testo]
    if mancano or any(rc != 0 for rc, _, _ in esiti):
        return [f"CZ04 decisioni perse nella scheda: {mancano}. {breve(esiti)}"]
    return []


def cz05(repo: Path, tmp: Path) -> list:
    rossi = []
    home = casa(tmp, "h05")
    esiti = insieme(repo, "nota", home, 4)
    f = home / ".claude" / "data" / "memoria" / "ricordate.json"
    try:
        voci = [v.get("nome") for v in json.loads(f.read_text(encoding="utf-8"))["voci"]]
    except (OSError, ValueError, KeyError) as e:
        voci = [f"illeggibile: {e}"]
    if sorted(voci) != [f"nota-numero-{i}" for i in range(4)] or any(rc != 0 for rc, _, _ in esiti):
        rossi.append(f"CZ05 voci perse in ricordate.json: {voci}. {breve(esiti)}")
    f.write_text("{rotto", encoding="utf-8")
    r = lancia([sys.executable, "-B", str(repo / "bin" / "memoria.py"), "nota", "--tipo", "feedback", "--nome",
                "nota-col-registro-rotto", "--descrizione", "Una nota", "--testo", "Il testo."], env_di(home))
    if r.returncode != 2 or f.read_text(encoding="utf-8") != "{rotto":
        rossi.append(f"CZ05 con ricordate.json rotto la nota esce {r.returncode} (attesa 2) e il registro diventa "
                     f"{f.read_text(encoding='utf-8')[:80]!r}")
    return rossi


def cz06(repo: Path, tmp: Path) -> list:
    rossi = []
    home = casa(tmp, "h06")
    cartella = home / ".claude" / "data" / "scoperta"
    lavori = home / "Documents" / "lavori"
    lavori.mkdir(parents=True)
    sessioni = [f"sessione-prova-{i:04d}" for i in range(4)]
    for i, s in enumerate(sessioni):
        f = lavori / f"capitolo-{i}.md"
        vecchio = f"# Capitolo {i}\n\nPrima stesura.\n"
        sha = hashlib.sha256(vecchio.encode("utf-8")).hexdigest()
        (cartella / "copie" / sha[:2]).mkdir(parents=True, exist_ok=True)
        (cartella / "copie" / sha[:2] / sha).write_text(vecchio, encoding="utf-8")
        (cartella / "impronte").mkdir(parents=True, exist_ok=True)
        (cartella / "impronte" / f"{s}.json").write_text(
            json.dumps({"ora": "2026-12-04T09:00:00", "file": {str(f): sha}}), encoding="utf-8")
        f.write_bytes(f"# Capitolo {i}\n\nSeconda stesura, a mano.\n".encode("utf-8"))
    esiti = insieme(repo, "confronta", home, 4, {"sessioni": sessioni})
    manuali = cartella / "manuali.jsonl"
    righe = [json.loads(x) for x in manuali.read_text(encoding="utf-8").splitlines()] if manuali.exists() else []
    if sorted({r.get("sessione") for r in righe}) != sessioni or any(rc != 0 for rc, _, _ in esiti):
        rossi.append(f"CZ06 manuali.jsonl ha le righe di {sorted({r.get('sessione') for r in righe})}, "
                     f"attese 4 sessioni. {breve(esiti)}")
    proposte = {f"proposta{i}": {"stato": "proposta", "quando": "2026-12-04T09:00:00", "sessione": sessioni[i],
                                 "descrizione": f"proposta {i}"} for i in range(4)}
    (cartella / "proposte.json").write_text(json.dumps(proposte), encoding="utf-8")
    esiti = insieme(repo, "rispondi", home, 4)
    dopo_ = json.loads((cartella / "proposte.json").read_text(encoding="utf-8"))
    stati = {k: v.get("stato") for k, v in dopo_.items()}
    if any(s != "rifiutata" for s in stati.values()) or any(rc != 0 for rc, _, _ in esiti):
        rossi.append(f"CZ06 risposte perse in proposte.json: {stati}. {breve(esiti)}")
    return rossi


def _personale(tmp: Path, nome: str, attuali: dict, vecchie: dict) -> Path:
    home = casa(tmp, nome)
    (home / ".claude" / "settings.json").write_text(json.dumps(attuali, indent=2) + "\n", encoding="utf-8")
    copia = home / ".claude-backup-2026-01-01"
    (copia / "hooks").mkdir(parents=True)
    (copia / "settings.json").write_text(json.dumps(vecchie), encoding="utf-8")
    (copia / "hooks" / "mio.sh").write_text("#!/bin/bash\nexit 0\n", encoding="utf-8")
    return home


VECCHIE = {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "bash ~/.claude/hooks/mio.sh"}]}]},
           "env": {"MIA_VARIABILE": "1"}}


def cz07(repo: Path, tmp: Path) -> list:
    rossi = []
    for nome, attuali in (("h07a", {"hooks": {"Stop": None}}), ("h07b", {"hooks": {}, "env": None})):
        home = _personale(tmp, nome, attuali, VECCHIE)
        prima = (home / ".claude" / "settings.json").read_text(encoding="utf-8")
        r = lancia([sys.executable, "-B", str(repo / "bin" / "personale.py"), "hook-precedenti", "--applica"],
                   env_di(home))
        copiato = (home / ".claude" / "hooks" / "mio.sh").exists()
        cambiato = (home / ".claude" / "settings.json").read_text(encoding="utf-8") != prima
        if r.returncode != 2 or copiato or cambiato or "Traceback" in r.stderr:
            rossi.append(f"CZ07 settings.json con {json.dumps(attuali)}: rc {r.returncode} (attesa 2), file copiato "
                         f"{copiato}, settings cambiato {cambiato}, {r.stderr.strip()[-160:]!r}")
    return rossi


def cz08(repo: Path, tmp: Path) -> list:
    if os.name == "nt" or not hasattr(time, "tzset"):
        dichiara("CZ08", "su Windows la variabile TZ non cambia l'ora locale di Python")
        return []
    codice = r'''
import json, sys
sys.path.insert(0, sys.argv[1] + "/bin")
import todo_store as ts, contesto as cx
t = {"uid": "u1", "id": 1, "titolo": "Rileggere", "progetto": "libro", "chi": "io", "stato": "da fare", "dopo": [],
     "creato": "2026-12-03T23:30:00+00:00", "mosso": None}
fermi = ts.fermi_da({"u1": t}, "libro", 10)
v = {"gruppi": [], "chiusi_todo": [{"id": 2, "titolo": "Spedire", "stato": "fatto", "chiuso": "2026-12-03T23:30:00+00:00"}]}
print(json.dumps({"fermi": len(fermi), "righe": cx.sezione_esterna(v, "libro", "2026-12-04")}))
'''
    home = casa(tmp, "h08")
    r = lancia([sys.executable, "-B", "-c", codice, str(repo)], env_di(home, TZ="Europe/Rome", ARTURO_OGGI="2026-12-14"))
    try:
        d = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return [f"CZ08 il controllo non gira: rc {r.returncode} {r.stderr[-300:]!r}"]
    righe = "\n".join(d["righe"])
    if d["fermi"] != 0 or "Spedire · fatto il 2026-12-04" not in righe:
        return [f"CZ08 date dei todo in UTC: fermi {d['fermi']} (atteso 0, creato da 10 giorni), righe {righe!r}"]
    return []


FONTE = r'''import json, os, subprocess, sys
a = sys.argv[1:]
if "--prova" in a:
    print(json.dumps({"task": 1, "riassunto": "1 task"}))
    sys.exit(0)
# L'unione vera: intanto un'altra sessione chiude un todo nell'archivio di Arturo, poi la fonte cade.
# CLAUDE_CONFIG_DIR vuota: senza fonte-task.local il comando scrive nell'archivio locale (ARTURO_TODO).
vuota = os.path.join(os.path.dirname(os.path.abspath(__file__)), "senza-fonte")
os.makedirs(vuota, exist_ok=True)
subprocess.run([sys.executable, "-B", os.environ["CZ09_ARTURO"], "todo", "fatto", os.environ["CZ09_ID"]], check=True,
               capture_output=True, env=dict(os.environ, CLAUDE_CONFIG_DIR=vuota))
print("Errore: lo strumento non risponde", file=sys.stderr)
sys.exit(3)
'''


def cz09(repo: Path, tmp: Path) -> list:
    home = casa(tmp, "h09")
    cl = home / ".claude"
    for d in ("bin", "hooks"):
        shutil.copytree(str(repo / d), str(cl / d), ignore=shutil.ignore_patterns("__pycache__", "*.local"))
    (home / "Documents" / "ClaudeCode").mkdir(parents=True)
    env = env_di(home, ARTURO_OGGI="2026-12-04")
    arturo = [sys.executable, "-B", str(cl / "bin" / "arturo")]
    for titolo, progetto in (("Lavoro del perdente", "uno-a"), ("Lavoro del vincitore", "uno-b"),
                             ("Lavoro di un'altra sessione", "terzo")):
        r = lancia(arturo + ["todo", "aggiungi", titolo, "--progetto", progetto], env, cwd=home)
        if r.returncode != 0:
            return [f"CZ09 todo non creato: {r.stderr[-200:]!r}"]

    def todo() -> dict:
        r = lancia([sys.executable, "-B", "-c", "import json, sys; sys.path.insert(0, sys.argv[1]); import todo_store as ts;"
                    "print(json.dumps([t for t in ts.carica()[0].values()]))", str(cl / "bin")], env)
        return {t["titolo"]: t for t in json.loads(r.stdout)}
    altro = todo()["Lavoro di un'altra sessione"]
    (home / "fonte.py").write_text(FONTE, encoding="utf-8")
    (cl / "arturo").mkdir(exist_ok=True)
    (cl / "arturo" / "fonte-task.local").write_text(f'comando = "{sys.executable}" "{home / "fonte.py"}"\n',
                                                    encoding="utf-8")
    r = lancia(arturo + ["progetti", "unisci", "uno-a", "uno-b", "--json"],
               dict(env, CZ09_ARTURO=str(cl / "bin" / "arturo"), CZ09_ID=str(altro["id"])), cwd=home)
    (cl / "arturo" / "fonte-task.local").unlink()
    dopo_ = todo()
    perdente = dopo_["Lavoro del perdente"]["progetto"]
    chiuso = dopo_["Lavoro di un'altra sessione"]["stato"]
    if r.returncode == 0 or perdente != "uno-a" or chiuso != "fatto":
        return [f"CZ09 unione fermata dalla fonte: rc {r.returncode}, il todo del perdente sta in {perdente!r} "
                f"(atteso uno-a), il todo chiuso dall'altra sessione è {chiuso!r} (atteso fatto). {r.stderr[-200:]!r}"]
    return []


def cz10(repo: Path, tmp: Path) -> list:
    rossi = []
    for cosa in ("rotazione", "intervista", "spazi", "storico", "fascicolo", "nome"):
        home = casa(tmp, f"h10-{cosa}")
        esiti = insieme(repo, "temporaneo", home, 2, {"modulo": cosa})
        errori = [out.strip() for rc, out, _ in esiti if rc != 0]
        if errori:
            rossi.append(f"CZ10 {cosa}: due scritture insieme si pestano sul temporaneo: {errori} {breve(esiti)}")
    return rossi


def cz11(repo: Path, tmp: Path) -> list:
    home = _personale(tmp, "h11", {"hooks": {}}, VECCHIE)
    f = home / ".claude" / "settings.json"
    prima = f.read_text(encoding="utf-8")
    esiti = insieme(repo, "disco-pieno", home, 1, ARTURO_RADICE=str(home / ".claude"))
    if f.read_text(encoding="utf-8") != prima:
        return [f"CZ11 un disco pieno a metà lascia settings.json così: {f.read_text(encoding='utf-8')[:120]!r}. "
                f"{breve(esiti)}"]
    return []


def _prova_a_prendere(percorso: Path, segno: str) -> None:
    """D: prende il lucchetto solo se il posto è libero (O_EXCL), come fanno i lucchetti veri."""
    try:
        fd = os.open(str(percorso), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except OSError:
        return
    os.write(fd, segno.encode("ascii"))
    os.close(fd)


def cz12(repo: Path, tmp: Path) -> list:
    rossi = []
    radici = modulo(repo, "hooks/radici.py", "radici")
    # radici.togli_se_uguale: B ha letto "morto", A tiene ora "A-vivo". D prova a entrare mentre B rilegge.
    cartella = tmp / "r"
    cartella.mkdir()
    percorso = cartella / "coda.lock"
    percorso.write_text("A-vivo\n", encoding="ascii")
    originale = radici.leggi_lucchetto

    def leggi_con_d(p):
        _prova_a_prendere(percorso, "D\n")
        return originale(p)
    radici.leggi_lucchetto = leggi_con_d
    try:
        tolto = radici.togli_se_uguale(percorso, "morto\n")
    finally:
        radici.leggi_lucchetto = originale
    resti = sorted(p.name for p in cartella.iterdir())
    ora = percorso.read_text(encoding="ascii") if percorso.exists() else None
    if tolto or ora != "A-vivo\n" or resti != ["coda.lock"]:
        rossi.append(f"CZ12 togli_se_uguale perde il lucchetto vivo di A: tolto={tolto}, nel posto {ora!r}, file {resti}")
    # todo_store.Lucchetto: B vede vecchio il lucchetto morto; prima che lo tolga, A ne prende uno nuovo.
    ts = modulo(repo, "bin/todo_store.py", "todo_store")
    archivio = tmp / "t" / "eventi.jsonl"
    archivio.parent.mkdir()
    blocco = ts.Lucchetto(archivio)
    blocco.file.write_text("morto", encoding="ascii")
    vecchio = time.time() - 60
    os.utime(str(blocco.file), (vecchio, vecchio))
    chiamate = []

    def vecchio_con_a_e_d(p):
        chiamate.append(p.name)
        if len(chiamate) == 1:
            blocco.file.unlink()          # C toglie il lucchetto morto
            blocco.file.write_text("A-vivo", encoding="ascii")  # e A prende il posto
            return True                   # B l'aveva visto vecchio
        _prova_a_prendere(blocco.file, "D")
        return False
    blocco._vecchio = vecchio_con_a_e_d
    blocco._togli_se_vecchio("B-segno")
    resti = sorted(p.name for p in archivio.parent.iterdir())
    ora = blocco.file.read_text(encoding="ascii") if blocco.file.exists() else None
    if ora != "A-vivo" or resti != ["eventi.jsonl.lock"]:
        rossi.append(f"CZ12 todo_store.Lucchetto perde il lucchetto vivo di A: nel posto {ora!r}, file {resti}")
    return rossi
def cz13(repo: Path, tmp: Path) -> list:
    rd = modulo(repo, "hooks/radici.py", "radici_cz13")
    lucchetto = tmp / "fine-coda.lock"
    vivo = f"{os.getpid()} vivo\n"
    lucchetto.write_text(vivo, encoding="ascii")
    intrusi = []
    rename_vero = os.rename

    def rename_con_intruso(da, a):
        rename_vero(da, a)
        if str(da) == str(lucchetto):  # il lucchetto è assente: il terzo processo prova a crearlo adesso
            try:
                fd = os.open(str(lucchetto), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except OSError:
                return
            os.write(fd, b"99999 intruso\n")
            os.close(fd)
            intrusi.append("intruso")

    os.rename = rename_con_intruso
    try:
        tolto = rd.togli_se_uguale(lucchetto, "12345 morto\n")
    finally:
        os.rename = rename_vero
    ora = lucchetto.read_text(encoding="ascii") if lucchetto.exists() else None
    resti = sorted(f.name for f in tmp.iterdir() if f.name != "fine-coda.lock")
    if tolto or intrusi or ora != vivo or resti:
        return [f"CZ13 togli_se_uguale su un lucchetto vivo: tolto={tolto}, entrati nel frattempo={intrusi}, "
                f"lucchetto ora {ora!r} (era {vivo!r}), file lasciati {resti}"]
    return []


FUNZIONI = {"CZ01": cz01, "CZ02": cz02, "CZ03": cz03, "CZ04": cz04, "CZ05": cz05, "CZ06": cz06, "CZ07": cz07,
            "CZ08": cz08, "CZ09": cz09, "CZ10": cz10, "CZ11": cz11, "CZ12": cz12, "CZ13": cz13}


def prova(repo: Path, solo: list | None = None) -> list:
    rossi = []
    for codice in solo or CASI:
        with tempfile.TemporaryDirectory(prefix="arturo-cz-") as t:
            try:
                rossi += FUNZIONI[codice](repo, Path(t))
            except Exception as e:  # noqa: BLE001 - un caso che cade è rosso col suo codice
                rossi.append(f"{codice} {type(e).__name__}: {e}")
    return rossi


def main() -> int:
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=str(QUI.parent))
    parser.add_argument("--baseline-ref")
    parser.add_argument("--solo", nargs="*")
    parser.add_argument("--lavoro")
    argomenti = parser.parse_args()
    if argomenti.lavoro:
        return lavoro(json.loads(argomenti.lavoro))
    rossi = prova(Path(argomenti.repo).resolve(), argomenti.solo)
    if argomenti.baseline_ref:
        codici = sorted({r.split()[0] for r in rossi})
        attesi = attesi_senza_salti(CASI)
        assert codici == attesi, f"baseline non discriminante: rossi {codici}, attesi {attesi}\n" + "\n".join(rossi)
        print(f"BASELINE_DISCRIMINANTE={','.join(codici)}")
        return 0
    for r in rossi:
        print("ROSSO", r)
    fatti = argomenti.solo or CASI
    print(f"concorrenza in bin/: {len(fatti) - len({r.split()[0] for r in rossi})}/{len(fatti)} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
