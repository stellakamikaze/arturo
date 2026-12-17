#!/usr/bin/env python3
"""Esegue i banchi del gate completo in parallelo (3/11/2026).

Perché esiste: il gate faceva girare 90 banchi, 84 controprove e i veleni uno dopo l'altro, e si fermava
al primo rosso. Il 3/11/2026 su un Mac erano 22 minuti di lavoro, e il rilascio 0.2.0 ha avuto
bisogno di cinque giri, uno per rosso. Qui i lavori girano su N worker e il gate li fa girare tutti:
un giro solo dice ogni rosso.

  esegui_gate.py copia SORGENTE COPIA
      La copia del repository che usano i banchi: .git e i file che git vede (tracciati e nuovi non
      ignorati), come un clone pulito con le modifiche in corso. Con `cp -R` entravano anche cache/ e
      data/ della macchina: il 19/10/2026 una coda di telemetria vecchia ha fatto rosso GS06.

  esegui_gate.py esegui --root R --fixture F [--lavori N] [--rossi] [--toccati] [--rilascio] [--py38 EXE]
                 [--elenchi] [--banchi ...] [--in-fila ...] [--banchi-py38 ...] [--controprove "banco ref [radice]" ...]
                 [--veleni ...]
      Ogni worker ha HOME, TMPDIR, cache e file dei salti suoi, sotto F/w<i>, con la sua copia del
      repository in HOME/.claude. I lavori di un worker girano in fila nella sua copia. Prima i lavori
      più lunghi, coi tempi dell'ultimo giro. I banchi di --in-fila girano dopo, uno alla volta: sotto
      carico danno rossi che da soli passano (T22, SM04: per questo c'è il lucchetto, #4360).
      Con --rossi rifà solo i lavori rossi dell'ultimo giro e stampa PARZIALE: non vale per un rilascio.
      Con --toccati fa girare solo i lavori con una fonte fra i file cambiati (git diff dalla base più i nuovi
      non ignorati) e stampa PARZIALE allo stesso modo. Senza --rilascio i veleni oltre VELENO_PESANTE secondi in
      tests/gate-pesi.json non girano: li rifà il gate del tag (1/12/2026). Con ARTURO_GATE_BASE=<commit> il confronto parte da
      quel commit e non da HEAD: la CI lo usa sul push a dev, dove i cambi sono già in commit (revisione
      del 22/11/2026, A1). Un commit che non esiste ferma il gate: senza base il giro sarebbe vuoto e verde.
      Senza la variabile la base è `git merge-base origin/dev HEAD` (5/12/2026): con HEAD un ramo coi cambi
      già in commit dava un giro vuoto e verde. Senza origin/dev il gate si ferma e chiede la variabile.

  esegui_gate.py base --root R
      Stampa la base di --toccati con la stessa regola: verifica-allineamento.sh la usa per i test del server.
      Esce 1 se un lavoro è rosso, dopo averli fatti girare tutti.
      Con --parte I/N fa girare solo la parte I di N (24/11/2026): la CI divide il gate su più computer
      per sistema. Ogni parte sceglie i suoi lavori con la stessa regola (dividi), così le N parti
      insieme fanno ogni lavoro una volta sola. Il controllo degli elenchi gira solo nella parte 1.

  esegui_gate.py pesi --root R LOG...
      Rifà tests/gate-pesi.json dai log di una run della CI (gh run view <id> --log): per ogni lavoro il
      tempo più alto fra i sistemi. Un peso vecchio sbilancia un poco le parti, ma non toglie lavori.

Controprove in cache (3/11/2026). Una controprova verde dice che il banco è rosso sulla sua base. Finché
il banco, le sue fonti e la base non cambiano, rifarla non dice niente di nuovo: costava 87 lavori a ogni
giro. Dopo una controprova verde l'esecutore salva la sua impronta in arturo-gate-controprove.json; al
giro dopo, con l'impronta uguale, la salta e la riga finale la conta (controprove saltate=N). Con
--rilascio, o ARTURO_GATE_RILASCIO=1, le rifà tutte: il gate del tag gira così (docs/manutenzione.md).

Fonti di un banco: il suo file più i file tracciati nominati nel suo testo come parola intera, o
importati. Se due file tracciati hanno lo stesso nome, vale quello citato con la sua cartella. È la
stessa regola per la cache e per --toccati. L'impronta di una controprova unisce lo sha256 delle fonti,
il commit della base e il modo.

I tempi, i rossi e le impronte stanno nella cartella comune di git (arturo-gate-tempi.json,
arturo-gate-rossi.txt, arturo-gate-controprove.json): restano sulla macchina e valgono per tutti i
worktree. Solo libreria standard, Python 3.8 o successivo.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import queue
import re
import shutil
import stat
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Dict, List, Optional, Set

TETTO = 1800  # un lavoro appeso non deve tenere fermo il gate per sempre
PESI = Path("tests") / "gate-pesi.json"  # i tempi della CI, per dividere i lavori fra le parti
# Con --toccati un veleno che nei pesi supera questi secondi aspetta il rilascio (1/12/2026): quattro veleni
# valevano 44 minuti a ogni push su dev. Il loro banco gira lo stesso; il veleno lo rifà il gate del tag.
VELENO_PESANTE = 240.0  # 120 fino al 17/12/2026, coi pesi vecchi; coi tempi veri di Windows ne restano fuori otto, come prima
RIGA_LAVORO = re.compile(r"(?:^|\s)(?:OK|ROSSO)\s+([\d.]+)s\s+((?:banco|py38|controprova|veleno):\S+)\s*$")
RIGHE_ROSSO = 40
PAROLA = re.compile(r"[\w.\-]+")
IMPORT = re.compile(r"^\s*(?:from|import)\s+([\w.]+)", re.M)
# Le righe di COMANDI in bin/arturo: "note": ("note_finestra", "aiuto..."). Un comando con una funzione non ha modulo.
COMANDO_ARTURO = re.compile(r"""^\s*"([\w-]+)":\s*\("(\w+)",""", re.M)
# Il sottocomando dopo la parola arturo: `arturo note`, `"arturo", "note"`, `"bin" / "arturo"), "note"`.
DOPO_ARTURO = re.compile(r"""\barturo\b["')\]]*[\s,(]*["']?([a-z][\w-]*)""")
STRINGA = re.compile(r"""["']([a-z][\w-]*)["']""")


def _socket(cartella: str, nomi: List[str]) -> List[str]:  # fsmonitor--daemon.ipc: un socket non si copia
    return [n for n in nomi if stat.S_ISSOCK(os.lstat(os.path.join(cartella, n)).st_mode)]


def copia(radice: str, dest: str) -> None:
    git = os.path.join(radice, ".git")
    if os.path.isdir(git):
        shutil.copytree(git, os.path.join(dest, ".git"), symlinks=True, ignore=_socket)
    else:  # worktree: .git è un file che punta alla cartella vera
        os.makedirs(dest, exist_ok=True)
        shutil.copy2(git, os.path.join(dest, ".git"))
    elenco = subprocess.run(["git", "-C", radice, "ls-files", "-z", "-co", "--exclude-standard"],
                            capture_output=True, check=True).stdout.decode("utf-8")
    for rel in filter(None, elenco.split("\0")):
        origine = os.path.join(radice, rel)
        if not os.path.lexists(origine):  # tracciato ma cancellato nel tree
            continue
        d = os.path.join(dest, rel)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copy2(origine, d, follow_symlinks=False)


class Lavoro:
    def __init__(self, tipo: str, banco: str, ref: str = "", modo: str = "") -> None:
        self.tipo, self.banco, self.ref, self.modo = tipo, banco, ref, modo
        self.id = f"{tipo}:{banco}" + (f"@{ref}" if ref else "")
        self.impronta = ""
        self.secondi = 0.0
        self.rosso = False
        self.log = ""

    def comando(self, w: "Worker", root: Path, py38: str) -> List[str]:
        test = str(w.repo / "tests" / self.banco)
        if self.tipo == "py38":
            return [py38, "-B", test, "--repo", str(w.repo)]
        if self.tipo == "veleno":
            return [sys.executable, "-B", test, "--repo", str(w.repo), "--avvelena"]
        if self.tipo == "controprova":
            repo = root if self.modo == "radice" else w.base(root, self.ref)
            return [sys.executable, "-B", test, "--repo", str(repo), "--baseline-ref", self.ref]
        return [sys.executable, "-B", test, "--repo", str(w.repo)]


class Worker:
    def __init__(self, fixture: Path, n: int) -> None:
        self.dir = fixture / f"w{n}"
        self.home = self.dir / "home"
        self.repo = self.home / ".claude"
        self.tmp = self.dir / "tmp"
        self.salti = self.dir / "salti.txt"
        self.basi: Dict[str, Path] = {}

    def prepara(self, root: Path) -> None:
        self.tmp.mkdir(parents=True, exist_ok=True)
        self.salti.write_text("", encoding="utf-8")
        copia(str(root), str(self.repo))

    def base(self, root: Path, ref: str) -> Path:
        if ref not in self.basi:
            d = self.dir / f"baseline-{ref}"
            d.mkdir(parents=True, exist_ok=True)
            archivio = subprocess.Popen(["git", "-C", str(root), "archive", ref], stdout=subprocess.PIPE)
            subprocess.run(["tar", "-x", "-C", str(d)], stdin=archivio.stdout, check=True)
            archivio.stdout.close()  # type: ignore[union-attr]
            if archivio.wait() != 0:
                raise RuntimeError(f"git archive {ref} fallito")
            self.basi[ref] = d
        return self.basi[ref]

    def env(self) -> Dict[str, str]:
        # TEMP e TMP accanto a TMPDIR: su Windows Node, PowerShell e i programmi nativi leggono quelle, e le
        # cartelle dei banchi finivano nella Temp vera (22/11/2026, #6443, GS02).
        e = dict(ambiente_pulito(), HOME=str(self.home), USERPROFILE=str(self.home), TMPDIR=str(self.tmp),
                 TEMP=str(self.tmp), TMP=str(self.tmp), XDG_CACHE_HOME=str(self.dir / "cache"), ARTURO_SALTI=str(self.salti))
        e.update(base_utente())
        return e


# Le variabili che l'avvio di Arturo mette nella sessione di Claude. Un gate lanciato da una sessione con
# Arturo installato come plugin le passava ai banchi: /inizio nella HOME finta vedeva ARTURO_CODICE diverso
# da ~/.claude, si credeva un plugin e dava "COPIA IN ~/.claude" (C04, A05, AF04 rossi, 10/11/2026, #5206).
# ARTURO_GATE_PARTE è della CI: un banco che lancia il gate al suo interno farebbe solo una parte.
# HC_TERMINAL_ID, CLAUDE_JOB_DIR e CLAUDE_CODE_SESSION_ID dicono agli hook quale terminale è della sessione: un banco
# che lancia gli hook veri scriveva lo stato sul terminale di chi lancia il gate, e Volta suonava (11/12/2026).
# CLAUDE_CONFIG_DIR vince sulla HOME finta del worker: un banco scriveva nel profilo vero (13/12/2026, #7523, T06).
VARIABILI_DELLA_SESSIONE = ("ARTURO_CODICE", "CLAUDE_PLUGIN_ROOT", "CLAUDE_ENV_FILE", "ARTURO_GATE_PARTE",
                            "HC_TERMINAL_ID", "CLAUDE_JOB_DIR", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CONFIG_DIR")


def ambiente_pulito() -> Dict[str, str]:
    """L'ambiente di chi lancia il gate, senza le variabili della sessione e senza la cartella bin del codice
    di Arturo nel PATH: ogni banco vede solo la sua copia."""
    codice = os.environ.get("ARTURO_CODICE", "").rstrip("/\\")
    fuori = {k: v for k, v in os.environ.items() if k not in VARIABILI_DELLA_SESSIONE + (HOME_VERA, BASE_TOCCATI)}
    if codice and "PATH" in fuori:
        bins = {os.path.join(codice, "bin"), codice + "/bin"}
        fuori["PATH"] = os.pathsep.join(p for p in fuori["PATH"].split(os.pathsep) if p.rstrip("/\\") not in bins)
    return fuori


_BASI_UTENTE: Dict[str, Dict[str, str]] = {}
# La HOME di chi lancia il gate: tests/verifica-allineamento.sh la esporta prima di spostare HOME nella
# cartella di prova. Serve solo a trovare il sito utente, e ai banchi non arriva.
HOME_VERA = "ARTURO_GATE_HOME_VERA"
# La base di --toccati: la legge solo l'esecutore, e ai banchi non arriva (GS08 la erediterebbe).
BASE_TOCCATI = "ARTURO_GATE_BASE"


def base_utente(interprete: str = sys.executable) -> Dict[str, str]:
    """PYTHONUSERBASE del python3 del gate con la HOME vera, se la cartella c'è. Su un Mac il sito utente sta sotto
    la HOME (~/Library/Python/3.X), e nella HOME finta del worker spariva: con PyYAML installato solo lì il
    controllo iniziale del gate passava e quattro banchi davano "No module named 'yaml'" (22/11/2026, #6426).
    Su Windows il sito utente segue APPDATA, che il gate non sposta. La base è una per tutti i lavori, anche py38:
    il banco py38 di test_script lancia python3 come figlio, e con la base del Python vecchio Z07 era rosso."""
    if interprete not in _BASI_UTENTE:
        base = ""
        vera = ambiente_pulito()
        if os.environ.get(HOME_VERA):
            vera.update(HOME=os.environ[HOME_VERA], USERPROFILE=os.environ.get("ARTURO_USERPROFILE_VERO") or
                        os.environ[HOME_VERA])
        try:
            p = subprocess.run([interprete, "-c", "import site; print(site.getuserbase())"], env=vera,
                               capture_output=True, text=True, timeout=30)
            base = p.stdout.strip() if p.returncode == 0 else ""
        except (OSError, subprocess.SubprocessError):
            pass
        _BASI_UTENTE[interprete] = {"PYTHONUSERBASE": base} if base and os.path.isdir(base) else {}
    return _BASI_UTENTE[interprete]


def esegui_uno(lavoro: Lavoro, w: Worker, root: Path, py38: str, prefisso: str = "") -> None:
    inizio = time.monotonic()
    try:
        p = subprocess.run(lavoro.comando(w, root, py38), env=w.env(), cwd=str(w.dir), capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=TETTO)
        lavoro.log = (p.stdout or "") + (p.stderr or "")
        lavoro.rosso = p.returncode != 0
    except subprocess.TimeoutExpired:
        lavoro.log, lavoro.rosso = f"oltre {TETTO} s: fermato", True
    except Exception as e:  # noqa: BLE001 - un lavoro che non parte è un rosso, non un gate rotto
        lavoro.log, lavoro.rosso = f"non partito: {type(e).__name__} {e}", True
    lavoro.secondi = time.monotonic() - inizio
    esito = "ROSSO" if lavoro.rosso else "OK"
    print(f"{prefisso}{esito:5} {lavoro.secondi:6.1f}s  {lavoro.id}", flush=True)


def cartella_comune(root: Path) -> Path:
    r = subprocess.run(["git", "-C", str(root), "rev-parse", "--git-common-dir"], capture_output=True, text=True)
    comune = Path(r.stdout.strip() or ".git")
    return comune if comune.is_absolute() else (root / comune).resolve()


def leggi_tempi(f: Path) -> Dict[str, float]:
    try:
        dati = json.loads(f.read_text(encoding="utf-8"))
        return {str(k): float(v) for k, v in dati.items()}
    except (OSError, ValueError, AttributeError):
        return {}


def leggi_impronte(f: Path) -> Dict[str, str]:
    try:
        dati = json.loads(f.read_text(encoding="utf-8"))
        return {str(k): str(v) for k, v in dati.items()}
    except (OSError, ValueError, AttributeError):
        return {}


def git_z(root: Path, *args: str) -> List[str]:
    p = subprocess.run(["git", "-C", str(root), *args, "-z"], capture_output=True)
    return [r for r in p.stdout.decode("utf-8", "replace").split("\0") if r] if p.returncode == 0 else []


# Senza ARTURO_GATE_BASE la base è il punto in cui il ramo si stacca da qui (revisione del 4/12/2026, secondo giro).
RAMO_BASE = "origin/dev"


def base_toccati(root: Path) -> str:
    """Il commit da cui --toccati confronta: ARTURO_GATE_BASE, oppure `git merge-base origin/dev HEAD`.

    Fino al 5/12/2026 senza la variabile la base era HEAD: su un ramo coi cambi già in commit il diff era vuoto,
    nessun lavoro girava e il gate diceva verde. Senza la variabile e senza origin/dev il gate si ferma."""
    base = os.environ.get(BASE_TOCCATI, "").strip()
    if not base:
        mb = subprocess.run(["git", "-C", str(root), "merge-base", RAMO_BASE, "HEAD"], capture_output=True,
                            text=True, encoding="utf-8", errors="replace")
        base = mb.stdout.strip() if mb.returncode == 0 else ""
        if not base:
            raise SystemExit(f"FAIL: --toccati senza {BASE_TOCCATI} e senza {RAMO_BASE} in {root}: non so da quale "
                             f"commit partono i tuoi cambi. Lancia con {BASE_TOCCATI}=<commit> ({BASE_TOCCATI}=HEAD "
                             "se i cambi non sono ancora in commit)")
    if subprocess.run(["git", "-C", str(root), "rev-parse", "-q", "--verify", f"{base}^{{commit}}"],
                      capture_output=True).returncode != 0:
        raise SystemExit(f"FAIL: {BASE_TOCCATI}={base} non è un commit di {root}: --toccati non sa cosa è cambiato")
    return base


def cambiati(root: Path, base: str) -> Set[str]:
    """I file cambiati rispetto al commit `base`, coi nuovi non ignorati: path relativi alla radice, con "/"."""
    return set(git_z(root, "diff", base, "--name-only")) | set(git_z(root, "ls-files", "--others",
                                                                       "--exclude-standard"))


ELENCHI = "tests/verifica-allineamento.sh"


def mossi_elenchi(root: Path, base: str) -> str:
    """Le righe cambiate degli elenchi del gate: una controprova con la riga nuova o un'altra base si rifà."""
    p = subprocess.run(["git", "-C", str(root), "diff", "-U0", base, "--", ELENCHI], capture_output=True)
    return "\n".join(r for r in p.stdout.decode("utf-8", "replace").splitlines() if r.startswith(("+", "-")))


class Fonti:
    """Le fonti dei banchi di un repository (regola nel docstring del modulo), coi tracciati letti una volta."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.per_nome: Dict[str, List[str]] = {}
        for rel in git_z(root, "ls-files"):
            self.per_nome.setdefault(rel.rsplit("/", 1)[-1], []).append(rel)
        self.fatte: Dict[str, Set[str]] = {}
        self.commit: Dict[str, str] = {}
        self.testi: Dict[str, str] = {}
        self.dirette: Dict[str, Set[str]] = {}
        self._comandi: Optional[Dict[str, str]] = None

    def testo(self, rel: str) -> str:
        if rel not in self.testi:
            try:
                self.testi[rel] = (self.root / rel).read_text(encoding="utf-8", errors="replace")
            except OSError:
                self.testi[rel] = ""
        return self.testi[rel]

    def risolvi(self, nome: str, da: str) -> List[str]:
        """I file tracciati con quel nome; se sono più d'uno, quelli nella cartella di chi li usa."""
        files = self.per_nome.get(nome, [])
        stessa = [f for f in files if os.path.dirname(f) == os.path.dirname(da)]
        return stessa if len(files) > 1 and stessa else files

    def comandi(self) -> Dict[str, str]:
        """I sottocomandi di bin/arturo che vivono in un modulo: nome -> bin/<modulo>.py (dal dizionario COMANDI)."""
        if self._comandi is None:
            self._comandi = {}
            for nome, modulo in COMANDO_ARTURO.findall(self.testo("bin/arturo")):
                if f"bin/{modulo}.py" in self.per_nome.get(f"{modulo}.py", []):
                    self._comandi[nome] = f"bin/{modulo}.py"
        return self._comandi

    def sottocomandi(self, testo: str) -> Set[str]:
        """I moduli dei sottocomandi che un testo lancia: `arturo note`, `"arturo", "note"` o la sola stringa "note"."""
        nomi = set(DOPO_ARTURO.findall(testo)) | set(STRINGA.findall(testo))
        return {f for n, f in self.comandi().items() if n in nomi}

    def usati(self, rel: str) -> Set[str]:
        """I file tracciati che un file di codice usa direttamente (revisione del 4/12/2026, rilievo n. 33): gli
        import di un .py, anche dentro le funzioni; i .py, i .sh e bin/arturo nominati da uno script .sh di hooks/
        o di bin/; i moduli
        dei sottocomandi di bin/arturo che il file lancia. Un testo (.md, .json) non usa niente."""
        if rel not in self.dirette:
            testo, usati = self.testo(rel), set()
            python = rel.endswith(".py") or ("." not in rel.rsplit("/", 1)[-1] and "python" in testo[:80])
            if python:
                for m in IMPORT.findall(testo):
                    for nome in {m.split(".")[0] + ".py", m.split(".")[-1] + ".py"}:
                        usati.update(self.risolvi(nome, rel))
            elif rel.endswith(".sh") and rel.startswith(("hooks/", "bin/")):
                for parola in set(PAROLA.findall(testo)):
                    if parola.endswith((".py", ".sh")) or parola == "arturo":
                        usati.update(self.risolvi(parola, rel))
            if "bin/arturo" in usati and rel != "bin/arturo":
                usati |= self.sottocomandi(testo)
            usati.discard(rel)
            self.dirette[rel] = usati
        return self.dirette[rel]

    def di(self, banco: str) -> Set[str]:
        rel = f"tests/{banco}"
        if rel not in self.fatte:
            fonti = {rel}
            testo = self.testo(rel)
            parole = set(PAROLA.findall(testo)) | {m.split(".")[-1] + ".py" for m in IMPORT.findall(testo)}
            for nome in parole & self.per_nome.keys():
                files = self.per_nome[nome]
                citati = [f for f in files if f"{os.path.basename(os.path.dirname(f))}/{nome}" in testo]
                fonti.update(citati if len(files) > 1 and citati else files)
            if "bin/arturo" in fonti:
                fonti |= self.sottocomandi(testo)
            # La chiusura: anche i file che le fonti usano, a catena. Prima un cambio a hooks/evento_bash.py non
            # faceva girare i banchi delle guardie, che lo usano attraverso block-dangerous.py (rilievo n. 33).
            coda = sorted(fonti)
            while coda:
                for f in self.usati(coda.pop()) - fonti:
                    fonti.add(f)
                    coda.append(f)
            self.fatte[rel] = fonti
        return self.fatte[rel]

    def impronta(self, x: Lavoro) -> str:
        """sha256 di fonti, commit della base e modo; vuota se la base non si risolve (allora non si salta)."""
        if x.ref not in self.commit:
            p = subprocess.run(["git", "-C", str(self.root), "rev-parse", "--verify", "-q", f"{x.ref}^{{commit}}"],
                               capture_output=True, text=True)
            self.commit[x.ref] = p.stdout.strip() if p.returncode == 0 else ""
        if not self.commit[x.ref]:
            return ""
        h = hashlib.sha256(f"base\0{self.commit[x.ref]}\0modo\0{x.modo}\0".encode("utf-8"))
        for rel in sorted(self.di(x.banco)):
            try:
                dati = hashlib.sha256((self.root / rel).read_bytes()).hexdigest()
            except OSError:
                dati = "assente"
            h.update(f"{rel}\0{dati}\0".encode("utf-8"))
        return h.hexdigest()


# Banchi che girano dentro un altro, col motivo (review del 7/11/2026, finding 94). Un nome che torna in elenco, o
# un file che non c'è più, fa rosso il controllo: l'eccezione non resta scritta dopo la sua ragione.
FUORI_ELENCO = {
    "test_gate_run.sh": "gira dentro Z01 di test_script.py",
    "test_pattern_segreti_allineati.py": "gira dentro G05 di test_guardie_involucri.py, anche col suo veleno",
}
VELENO_FUORI = {
    "test_pattern_segreti_allineati.py": "il veleno lo lancia G05 di test_guardie_involucri.py",
    "test_guardie_involucri.py": "nomina --avvelena solo per lanciare il veleno di test_pattern_segreti_allineati.py",
}
AVVELENA = re.compile(r"""["']--avvelena["']""")
SALTO_STAMPATO = re.compile(r"""print\(\s*f?["'][^"'\n]*\b(?:SALTO|SALTATO|saltato)\b""")


def elenchi_incompleti(root: Path, a: argparse.Namespace) -> List[str]:
    """Le liste del gate contro i file di tests/: un banco nuovo non elencato non girava, e il gate restava verde;
    un banco con --avvelena fuori da VELENI non riprovava mai il suo veleno (finding 94)."""
    cartella = root / "tests"
    su_disco = {f.name for f in cartella.iterdir() if re.fullmatch(r"test.*\.(py|sh)", f.name)}
    elencati = set(a.banchi) | set(a.in_fila)
    errori = [f"{n}: in tests/ ma in nessun elenco del gate (BANCHI o IN_FILA)"
              for n in sorted(su_disco - elencati - set(FUORI_ELENCO))]
    errori += [f"{n}: nelle liste del gate ma non in tests/" for n in sorted(elencati) if not (cartella / n).is_file()]
    # Un banco elencato due volte girava due volte su ogni sistema (24/11/2026: quattro banchi e i loro veleni).
    for nome, lista in (("BANCHI e IN_FILA", list(a.banchi) + list(a.in_fila)), ("VELENI", list(a.veleni)),
                        ("PY38_BANCHI", list(a.banchi_py38))):
        errori += [f"{n}: due volte in {nome}" for n in sorted({x for x in lista if lista.count(x) > 1})]
    controprove = {riga.split()[0] for riga in a.controprove if riga.split()}
    for nome, lista in (("PY38_BANCHI", set(a.banchi_py38)), ("BASELINE", controprove), ("VELENI", set(a.veleni))):
        errori += [f"{n}: in {nome} ma non fra i banchi del gate" for n in sorted(lista - elencati)]
    con_veleno = {n for n in su_disco if n.endswith(".py")
                  and AVVELENA.search((cartella / n).read_text(encoding="utf-8", errors="replace"))}
    errori += [f"{n}: ha --avvelena ma non sta in VELENI" for n in sorted(con_veleno - set(a.veleni) - set(VELENO_FUORI))]
    for eccezioni, dentro in ((FUORI_ELENCO, elencati), (VELENO_FUORI, set(a.veleni))):
        errori += [f"{n}: eccezione del controllo degli elenchi da togliere (il file non c'è o è già in lista)"
                   for n in sorted(eccezioni) if n not in su_disco or n in dentro]
    # Un salto stampato con print non arriva al file dei salti, e la riga finale del gate non lo conta
    # (revisione del 4/12/2026, rilievo n. 53): un salto si dichiara con salti_windows.dichiara().
    for f in sorted(cartella.glob("*.py")):
        if f.name != "salti_windows.py" and SALTO_STAMPATO.search(f.read_text(encoding="utf-8", errors="replace")):
            errori.append(f"{f.name}: un salto stampato con print, che il gate non conta: usa salti_windows.dichiara()")
    return errori


def repo_sopra(cartella: Path) -> Optional[Path]:
    """Il primo repository git che contiene la cartella, cercato come lo cercano le guardie: risalendo il disco fino
    a una .git. Dal 5/12/2026 forma_comando.py rispetta GIT_CEILING_DIRECTORIES (R14 di test_guardie_minori), ma
    i banchi non lo impostano tutti: la cartella fuori da git resta la regola."""
    p = Path(os.path.abspath(str(cartella)))
    try:
        p = p.resolve()
    except OSError:
        pass
    for d in (p, *p.parents):
        if (d / ".git").exists():
            return d
    return None


def fuori_da_git(cartella: Path) -> int:
    """Esce 1 e stampa il repository se la cartella sta dentro un repository git (rilievo n. 52)."""
    sopra = repo_sopra(cartella)
    if sopra is None:
        return 0
    print(sopra)
    return 1


def _sintassi_uno(comando: List[str], nome: str) -> Optional[str]:
    p = subprocess.run(comando, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return None if p.returncode == 0 else f"{nome}: {(p.stdout + p.stderr).strip()[-600:]}"


def sintassi(repo: Path, cartella: Path) -> int:
    """bash -n sui .sh, py_compile sui .py, node --check sui .js e .mjs del repository, in parallelo.
    Gira nel gate completo e con --toccati (rilievo n. 23): prima il push su dev usciva prima di questi controlli.
    Stampa SINTASSI shell=N py=N js=N; esce 1 se un file non si legge, dopo averli provati tutti."""
    from concurrent.futures import ThreadPoolExecutor

    cartella.mkdir(parents=True, exist_ok=True)
    shell = git_z(repo, "ls-files", "-z", "--", "*.sh")
    js = git_z(repo, "ls-files", "-z", "--", "*.js", "*.mjs")
    py = [str(f.relative_to(repo)) for f in repo.glob("**/*.py")]
    if not shell or not js or not py:
        print(f"FAIL: sintassi senza file (shell={len(shell)} py={len(py)} js={len(js)})")
        return 1
    # Il bash del PATH, quello che lancia il gate. Un "bash" senza percorso, su Windows, apre il bash.exe di WSL in
    # System32 prima del PATH (#6455): senza distribuzioni ogni .sh era rosso (gate di rilascio del 5/12/2026).
    bash = shutil.which("bash") or "bash"
    lavori = [([bash, "-n", str(repo / f)], f) for f in shell]
    for f in js:
        if f.endswith(".workflow.js"):
            # Uno script del tool Workflow gira come corpo di una funzione async: "export const meta", await e return
            # stanno al primo livello. node --check lo legge avvolto allo stesso modo.
            testo = (repo / f).read_text(encoding="utf-8", errors="replace").replace("\nexport const meta", "\nconst meta")
            if testo.startswith("export const meta"):
                testo = testo[len("export "):]
            avvolto = cartella / f"workflow-{len(lavori)}.js"
            avvolto.write_text("(async () => {\n" + testo + "\n})()\n", encoding="utf-8")
            lavori.append((["node", "--check", str(avvolto)], f))
        elif f.startswith("shared/volta/mods/"):
            # I mod di Herdr sono moduli ES (import da "gpui-kit" e "herdr"): node li legge come .mjs.
            modulo = cartella / f"herdr-{len(lavori)}.mjs"
            shutil.copy2(repo / f, modulo)
            lavori.append((["node", "--check", str(modulo)], f))
        else:
            lavori.append((["node", "--check", str(repo / f)], f))
    codice = ("import py_compile, sys\nerrori = []\nfor i, f in enumerate(sys.argv[2:]):\n"
              "    try:\n        py_compile.compile(f, cfile=sys.argv[1] + '/%d.pyc' % i, doraise=True)\n"
              "    except py_compile.PyCompileError as e:\n        errori.append(f + ': ' + ' '.join(str(e).split()))\n"
              "print('\\n'.join(errori)); sys.exit(1 if errori else 0)\n")
    for i in range(0, len(py), 200):
        lavori.append(([sys.executable, "-c", codice, str(cartella / f"py{i}"), *[str(repo / f) for f in py[i:i + 200]]],
                       f"py_compile {i // 200 + 1}"))
    with ThreadPoolExecutor(max_workers=max(2, min(8, os.cpu_count() or 2))) as pool:
        errori = [e for e in pool.map(lambda x: _sintassi_uno(*x), lavori) if e]
    for e in errori:
        print(f"=== ROSSO sintassi {e}")
    print(f"SINTASSI shell={len(shell)} py={len(py)} js={len(js)}")
    return 1 if errori else 0


def parte_di(testo: str) -> "tuple[int, int]":
    """'2/4' -> (2, 4). Una parte fuori da 1..N ferma il gate: una parte vuota sarebbe verde."""
    m = re.fullmatch(r"\s*(\d+)\s*/\s*(\d+)\s*", testo or "")
    if not m or not 1 <= int(m.group(1)) <= int(m.group(2)):
        raise SystemExit(f"FAIL: --parte {testo!r}: serve I/N con 1 <= I <= N")
    return int(m.group(1)), int(m.group(2))


def dividi(lavori: List[Lavoro], parte: int, parti: int, pesi: Dict[str, float]) -> List[Lavoro]:
    """I lavori della parte, con la stessa regola in ogni parte: dal più pesante al più leggero (a pari peso
    per id), ognuno va alla parte col carico più basso (a pari carico, la prima). Senza peso, la mediana."""
    noti = sorted(pesi.values())
    mediana = noti[len(noti) // 2] if noti else 1.0
    carico = [0.0] * parti
    mie = set()
    for x in sorted(lavori, key=lambda x: (-pesi.get(x.id, mediana), x.id)):
        i = min(range(parti), key=lambda k: (carico[k], k))
        carico[i] += pesi.get(x.id, mediana)
        if i == parte - 1:
            mie.add(x.id)
    return [x for x in lavori if x.id in mie]


def leggi_pesi(root: Path) -> Dict[str, float]:
    try:
        dati = json.loads((root / PESI).read_text(encoding="utf-8"))
        return {str(k): float(v) for k, v in dati.items()}
    except (OSError, ValueError, AttributeError):
        return {}


def pesi(root: Path, log: List[str]) -> int:
    """tests/gate-pesi.json dai log della CI: per ogni lavoro il tempo più alto fra i sistemi."""
    alti: Dict[str, float] = {}
    for f in log:
        for riga in Path(f).read_text(encoding="utf-8", errors="replace").splitlines():
            m = RIGA_LAVORO.search(riga)
            if m:
                alti[m.group(2)] = max(alti.get(m.group(2), 0.0), float(m.group(1)))
    if not alti:
        print("FAIL: nessuna riga di lavoro nei log (OK  12.3s  banco:...)", file=sys.stderr)
        return 1
    (root / PESI).write_text(json.dumps({k: round(v, 1) for k, v in alti.items()}, indent=1, sort_keys=True) + "\n",
                             encoding="utf-8")
    print(f"PESI: {len(alti)} lavori in {PESI.as_posix()}")
    return 0


def lavori_da(a: argparse.Namespace) -> List[Lavoro]:
    lavori = [Lavoro("banco", b) for b in a.banchi]
    if a.py38:
        lavori += [Lavoro("py38", b) for b in a.banchi_py38]
    for riga in a.controprove:
        parti = riga.split()
        lavori.append(Lavoro("controprova", parti[0], parti[1], parti[2] if len(parti) > 2 else ""))
    lavori += [Lavoro("veleno", b) for b in a.veleni]
    return lavori


def esegui(a: argparse.Namespace) -> int:
    root, fixture = Path(a.root).resolve(), Path(a.fixture)
    stato = cartella_comune(root)
    f_tempi, f_rossi = stato / "arturo-gate-tempi.json", stato / "arturo-gate-rossi.txt"
    f_impronte = stato / "arturo-gate-controprove.json"
    rilascio = a.rilascio or os.environ.get("ARTURO_GATE_RILASCIO") == "1"
    paralleli, in_fila = lavori_da(a), [Lavoro("banco", b) for b in a.in_fila]
    fonti = Fonti(root)
    # I banchi girano nella cartella del gate: dentro un repository git le guardie la credono un progetto, e
    # GC04, GC08, AT03, AT08 e PR03 davano rossi falsi (revisione del 4/12/2026, rilievo n. 52).
    sopra = repo_sopra(fixture)
    if sopra is not None:
        print(f"=== ROSSO cartella del gate dentro un repository git: {fixture} sta in {sopra}. Le guardie la "
              "credono un progetto e i banchi danno rossi falsi: lancia il gate con TMPDIR fuori da ogni repository")
        return 1
    parte, parti = parte_di(a.parte) if a.parte else (1, 1)
    # Il controllo degli elenchi gira anche con --toccati (rilievo n. 23): un banco nuovo fuori elenco
    # arrivava su dev senza che il gate del push lo vedesse. Con --rossi no: rifà solo i lavori.
    incompleti = elenchi_incompleti(root, a) if a.elenchi and parte == 1 and not a.rossi else []
    for riga in incompleti:
        print(f"=== ROSSO elenchi del gate: {riga}")
    if a.rossi:
        prima = set(f_rossi.read_text(encoding="utf-8").split()) if f_rossi.is_file() else set()
        if not prima:
            print("PARZIALE: nessun rosso registrato dall'ultimo giro, niente da rifare")
            return 0
        paralleli = [x for x in paralleli if x.id in prima]
        in_fila = [x for x in in_fila if x.id in prima]
    if a.toccati:
        base = base_toccati(root)
        print(f"BASE DI --toccati: {base}" + ("" if os.environ.get(BASE_TOCCATI, "").strip()
                                              else f" (merge-base con {RAMO_BASE})"), flush=True)
        mossi = cambiati(root, base)
        paralleli = [x for x in paralleli if fonti.di(x.banco) & mossi]
        in_fila = [x for x in in_fila if fonti.di(x.banco) & mossi]
        if not rilascio:
            v_pesi = leggi_pesi(root)
            rimandati = [x for x in paralleli if x.tipo == "veleno" and v_pesi.get(x.id, 0.0) > VELENO_PESANTE]
            if rimandati:
                paralleli = [x for x in paralleli if x not in rimandati]
                print(f"VELENI RIMANDATI AL RILASCIO: {len(rimandati)} oltre {VELENO_PESANTE:.0f}s nei pesi ("
                      + ", ".join(x.banco for x in rimandati) + ")", flush=True)
            # Una controprova dice se il banco sa diventare rosso sulla base: cambia solo col banco, con un modulo di
            # tests/ che importa o con la sua riga negli elenchi. Le altre le rifà il rilascio (12/12/2026, #7503).
            righe = mossi_elenchi(root, base) if ELENCHI in mossi else ""
            ferme = [x for x in paralleli if x.tipo == "controprova" and x.banco not in righe
                     and not {f for f in fonti.di(x.banco) if f.startswith("tests/") and f != ELENCHI} & mossi]
            if ferme:
                paralleli = [x for x in paralleli if x not in ferme]
                print(f"CONTROPROVE RIMANDATE AL RILASCIO: {len(ferme)}, banco e moduli di tests/ non sono cambiati",
                      flush=True)
        if not paralleli and not in_fila:
            print(f"PARZIALE: nessun lavoro ha una fonte fra i {len(mossi)} file cambiati, niente da fare")
            return 1 if incompleti else 0
    if parti > 1:
        p_pesi = leggi_pesi(root)
        paralleli = dividi(paralleli, parte, parti, p_pesi)
        in_fila = dividi(in_fila, parte, parti, p_pesi)
    impronte = leggi_impronte(f_impronte)
    saltate = 0
    for x in [x for x in paralleli if x.tipo == "controprova"]:
        x.impronta = fonti.impronta(x)
        if not rilascio and x.impronta and impronte.get(x.id) == x.impronta:
            paralleli.remove(x)
            saltate += 1
    if saltate:
        print(f"CONTROPROVE IN CACHE: {saltate} saltate, banco, fonti e base come all'ultima verde"
              " (--rilascio le rifà tutte)", flush=True)
    # Su una macchina nuova (la CI) i tempi dell'ultimo giro non ci sono: valgono i pesi del repository (16/12/2026).
    tempi = leggi_tempi(f_tempi)
    attesi = {**leggi_pesi(root), **tempi}
    # Prima i più lunghi: l'ultimo lavoro lungo partito tardi allunga tutto il giro. Senza tempi né pesi,
    # l'ordine delle liste (sort stabile).
    paralleli.sort(key=lambda x: -attesi.get(x.id, 0.0))
    n = max(1, min(a.lavori, len(paralleli) or 1))
    workers = [Worker(fixture, i) for i in range(n)]
    inizio = time.monotonic()
    for w in workers if paralleli or in_fila else []:
        w.prepara(root)
    coda: "queue.Queue[Lavoro]" = queue.Queue()
    for x in paralleli:
        coda.put(x)

    def gira(w: Worker) -> None:
        while True:
            try:
                x = coda.get_nowait()
            except queue.Empty:
                return
            esegui_uno(x, w, root, a.py38)

    fili = [threading.Thread(target=gira, args=(w,)) for w in workers]
    for t in fili:
        t.start()
    for t in fili:
        t.join()
    # Un rosso del giro insieme può venire dal carico degli altri lavori: si ripete una volta, da solo. Un guasto
    # vero cade anche lì; uno passato si nomina, perché un banco che cade sotto carico va corretto o messo IN_FILA.
    instabili = []
    for x in [x for x in paralleli if x.rosso]:
        primo = x.log
        esegui_uno(x, workers[0], root, a.py38, "DA SOLO ")
        if not x.rosso:
            instabili.append(x)
            coda_log = "\n".join(primo.rstrip().splitlines()[-RIGHE_ROSSO:])
            print(f"INSTABILE {x.id}: rosso insieme agli altri, verde da solo\n{coda_log}", flush=True)
    for x in in_fila:
        esegui_uno(x, workers[0], root, a.py38)

    tutti = paralleli + in_fila
    rossi = [x for x in tutti if x.rosso]
    for x in rossi:
        coda_log = "\n".join(x.log.rstrip().splitlines()[-RIGHE_ROSSO:])
        print(f"\n=== ROSSO {x.id} ({x.secondi:.0f}s)\n{coda_log}")
    # Salti di Windows dei worker nel file che il gate conta.
    salti_gate = os.environ.get("ARTURO_SALTI")
    if salti_gate:
        with open(salti_gate, "a", encoding="utf-8") as out:
            for w in workers:
                out.write(w.salti.read_text(encoding="utf-8") if w.salti.is_file() else "")
    tempi.update({x.id: round(x.secondi, 1) for x in tutti})
    for x in tutti:
        if x.tipo != "controprova":
            continue
        if x.rosso or not x.impronta:
            impronte.pop(x.id, None)
        else:
            impronte[x.id] = x.impronta
    parziale = a.rossi or a.toccati
    try:
        f_tempi.write_text(json.dumps(tempi, indent=1, sort_keys=True), encoding="utf-8")
        f_impronte.write_text(json.dumps(impronte, indent=1, sort_keys=True), encoding="utf-8")
        resto = (set(f_rossi.read_text(encoding="utf-8").split()) if parziale and f_rossi.is_file() else set())
        resto = (resto - {x.id for x in tutti}) | {x.id for x in rossi}
        f_rossi.write_text("".join(f"{i}\n" for i in sorted(resto)), encoding="utf-8")
    except OSError as e:
        print(f"NOTA: tempi, impronte e rossi non salvati ({e})")
    conta: Dict[str, int] = {}
    for x in tutti:
        conta[x.tipo] = conta.get(x.tipo, 0) + 1
    riepilogo = " ".join(f"{k}={v}" for k, v in sorted(conta.items()))
    print(f"\nLAVORI: {riepilogo} worker={n} parte={parte}/{parti} rossi={len(rossi)} instabili={len(instabili)} controprove saltate={saltate}"
          f" in {time.monotonic() - inizio:.0f}s"
          + (" PARZIALE (solo i rossi del giro prima: non vale per un rilascio)" if a.rossi else "")
          + (" PARZIALE (solo i lavori dei file cambiati: non vale per un rilascio)" if a.toccati else ""))
    return 1 if rossi or incompleti else 0


def main(argv: Optional[List[str]] = None) -> int:
    # Su Windows l'uscita in una pipe è cp1252: "rifà" arrivava ai banchi come byte non UTF-8.
    for flusso in (sys.stdout, sys.stderr):
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("copia")
    c.add_argument("sorgente")
    c.add_argument("dest")
    e = sub.add_parser("esegui")
    e.add_argument("--root", required=True)
    e.add_argument("--fixture", required=True)
    e.add_argument("--lavori", type=int, default=max(1, min(8, os.cpu_count() or 2)),
                   help="quanti lavori insieme: uno per processore, fino a 8 (fino al 16/12/2026 metà, al massimo 4)")
    e.add_argument("--rossi", action="store_true")
    e.add_argument("--toccati", action="store_true")
    e.add_argument("--rilascio", action="store_true")
    e.add_argument("--py38", default="")
    e.add_argument("--elenchi", action="store_true", help="confronta le liste con i file di tests/ (il gate vero)")
    e.add_argument("--parte", default="", help="I/N: solo la parte I di N")
    for lista in ("--banchi", "--in-fila", "--banchi-py38", "--controprove", "--veleni"):
        e.add_argument(lista, nargs="*", default=[])
    s = sub.add_parser("sintassi")
    s.add_argument("--root", required=True)
    s.add_argument("--cartella", required=True, help="dove scrivere i .pyc e le copie avvolte")
    g = sub.add_parser("fuori-da-git")
    g.add_argument("cartella")
    b = sub.add_parser("base")
    b.add_argument("--root", required=True)
    w = sub.add_parser("pesi")
    w.add_argument("--root", required=True)
    w.add_argument("log", nargs="+")
    a = p.parse_args(argv)
    if a.cmd == "pesi":
        return pesi(Path(a.root).resolve(), a.log)
    if a.cmd == "sintassi":
        return sintassi(Path(a.root).resolve(), Path(a.cartella))
    if a.cmd == "fuori-da-git":
        return fuori_da_git(Path(a.cartella))
    if a.cmd == "base":
        print(base_toccati(Path(a.root).resolve()))
        return 0
    if a.cmd == "copia":
        copia(a.sorgente, a.dest)
        return 0
    return esegui(a)


if __name__ == "__main__":
    sys.exit(main())
