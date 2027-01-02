#!/usr/bin/env python3
"""Lo stato verso Herdr quando Claude chiede un permesso (#7037, causa B, 9/12/2026).

PermissionRequest segna "blocked": Claude aspetta il sì della persona. Dopo il sì nessun evento arriva fino a
PostToolUse, cioè fino alla fine del comando. Un comando lungo approvato a mano restava "Ti aspetta" in Volta
per tutta la sua durata. Questo hook segna "blocked" come prima, poi lascia un sorvegliante staccato:
- se la trascrizione dice che lo strumento del permesso è partito (riga "call-started", che Claude Code scrive
  dopo il sì), manda "working" ed esce;
- se il processo claude della sessione apre una shell nuova col comando del permesso, fa lo stesso: serve ai
  subagent e alle versioni di Claude Code che non scrivono "call-started";
- se la trascrizione ha il risultato dello strumento senza la partenza (un no), esce senza mandare niente: lo
  stato dopo lo manda PostToolUse o lo Stop;
- esce anche quando claude muore o dopo TETTO_S.
Le altre righe non dicono niente del permesso. Fino al 24/12/2026 ogni crescita del file valeva un no, e la riga
"call-started" stessa faceva uscire il sorvegliante: "Ti aspetta" restava per tutto il comando approvato.
Fuori da Herdr, in un figlio di titolo-sessione e su Windows (niente ps) fa solo ciò che faceva prima.
Solo libreria standard.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from radici import radice_orsa  # noqa: E402

PASSO_S = 0.5
PASSO_LENTO_S = 2.0  # dopo SVELTO_S: chi non risponde subito può metterci mezz'ora, e ps costa
SVELTO_S = 60
CODA = 256 * 1024  # byte prima del permesso, letti una volta: dicono quali strumenti c'erano già
TETTO_S = 30 * 60
ANTENATI = 6


def stato(parola: str, ingresso: str, da: int = 0) -> None:
    """Lancia herdr-stato.sh accanto a questo file. `da` è il PID da cui cercare il tty fra gli antenati."""
    script = os.path.join(os.path.dirname(os.path.realpath(__file__)), "herdr-stato.sh")
    sh = shutil.which("sh")
    if not sh or not os.path.isfile(script):
        return
    env = dict(os.environ)
    if da > 1:
        env["HERDR_STATO_DA"] = str(da)
    try:
        subprocess.run([sh, script, parola], input=ingresso, text=True, encoding="utf-8", env=env, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=3)
    except (OSError, subprocess.SubprocessError):
        pass


def processi() -> tuple[dict, dict]:
    """padre[pid] e figli[pid] = [(pid, comando)] da ps. Vuoti se ps non risponde."""
    try:
        uscita = subprocess.run(["ps", "-A", "-o", "pid=,ppid=,command="], stdin=subprocess.DEVNULL,
                                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=2).stdout
    except (OSError, subprocess.SubprocessError):
        return {}, {}
    padre, figli = {}, {}
    for r in uscita.splitlines():
        p = r.split(None, 2)
        if len(p) >= 2 and p[0].isdigit() and p[1].isdigit():
            padre[int(p[0])] = int(p[1])
            figli.setdefault(int(p[1]), []).append((int(p[0]), p[2] if len(p) > 2 else ""))
    return padre, figli


def claude_di(pid: int, padre: dict) -> int:
    """Il processo claude della sessione: il primo antenato con <radice>/sessions/<pid>.json. 0 se manca."""
    sessioni = Path(str(radice_orsa())) / "sessions"
    for _ in range(ANTENATI):
        if pid <= 1:
            return 0
        if (sessioni / f"{pid}.json").is_file():
            return pid
        pid = padre.get(pid, 0)
    return 0


def richiesta(ingresso: str) -> dict:
    try:
        d = json.loads(ingresso)
    except ValueError:
        return {}
    return d if isinstance(d, dict) else {}


def comando_di(chiesto: dict) -> str:
    entrata = chiesto.get("tool_input")
    return str(entrata.get("command") or "") if isinstance(entrata, dict) else ""


def impronta(testo: str) -> str:
    """Il testo senza virgolette, spazi e barre inverse: nella riga di ps il comando sta dentro eval '...'."""
    return re.sub(r"[^A-Za-z0-9_./=-]", "", testo)


def shell(figli: dict, claude: int, comando: str) -> set:
    """Le shell figlie di claude che eseguono `comando`. Si confronta l'inizio, fino al primo a capo o carattere
    non ASCII, che ps riscrive. Una shell con un altro comando è di un subagent o di un lavoro in background."""
    if not comando:
        return set()
    segno = impronta(re.match(r"[ -~]*", comando.strip()).group())[:200]
    trovate = set()
    for f, c in figli.get(claude, []):
        # Senza lo snapshot (una shell che Claude Code non sa fotografare) serve un segno abbastanza lungo.
        if ("shell-snapshots" in c or (" -c " in c and len(segno) >= 8)) and segno in impronta(c):
            trovate.add(f)
    return trovate


def misura(percorso: str) -> int:
    try:
        return os.path.getsize(percorso) if percorso else -1
    except OSError:
        return -1


def trascrizione_di(chiesto: dict) -> str:
    """Il file con le righe dello strumento: per un subagent è il suo, non quello della sessione."""
    f = str(chiesto.get("transcript_path") or "")
    agente = re.sub(r"[^\w-]", "", str(chiesto.get("agent_id") or ""))
    if f.endswith(".jsonl") and agente:
        suo = os.path.join(f[:-len(".jsonl")], "subagents", f"agent-{agente}.jsonl")
        if os.path.isfile(suo):
            return suo
    return f


class Righe:
    """Le righe nuove della trascrizione, lette un pezzo per volta. PermissionRequest non dà l'id dello strumento:
    lo si ricava dalle righe con lo stesso nome e lo stesso ingresso."""

    def __init__(self, percorso: str, misura0: int, chiesto: dict) -> None:
        self.percorso, self.misura0 = percorso, misura0
        self.chiesto = (chiesto.get("tool_name"), chiesto.get("tool_input"))
        self.da = max(0, misura0 - CODA)
        self.visti, self.miei, self.vecchi = set(), set(), set()  # id: ingresso noto, uguale al permesso, di prima
        self.partiti, self.chiusi = set(), set()  # id: call-started e tool_result arrivati dopo il permesso
        self.turno_finito = False

    def esito(self) -> str:
        """"working", "trascrizione" o "" se le righe non dicono ancora niente del permesso."""
        lungo = misura(self.percorso)
        if lungo < 0 and self.misura0 < 0:
            return ""  # il file non c'era e non c'è: restano le shell
        if lungo < max(self.da, self.misura0):
            return "trascrizione"  # il file è sparito o riscritto: gli id non valgono più
        if lungo > self.da:
            try:
                with open(self.percorso, "rb") as f:
                    f.seek(self.da)
                    dati = f.read()
            except OSError:
                return "trascrizione"
            for r in dati[:dati.rfind(b"\n") + 1].splitlines(True):  # l'ultima riga può essere scritta a metà
                self.riga(r, self.da >= self.misura0)
                self.da += len(r)
        miei = self.miei - self.vecchi
        if miei - self.partiti - self.chiusi:
            return ""  # lo stesso comando chiesto due volte insieme: uno aspetta ancora la persona
        if miei & self.partiti:
            # Un comando già finito vale "working" se Claude lavora ancora: non dopo il "done" dello Stop, e non
            # sopra il "blocked" di un altro strumento dello stesso messaggio, che aspetta a sua volta un sì.
            altri = self.visti - self.vecchi - self.partiti - self.chiusi
            return "trascrizione" if miei & self.chiusi and (self.turno_finito or altri) else "working"
        # Un risultato di uno strumento mai visto vale come il suo, come prima.
        return "trascrizione" if self.chiusi - (self.visti - self.miei) - self.vecchi else ""

    def uguale(self, chi, nome, entrata) -> None:
        self.visti.add(chi)
        if (nome, entrata) == self.chiesto:
            self.miei.add(chi)

    def riga(self, grezza: bytes, nuova: bool) -> None:
        if not any(t in grezza for t in (b"call-started", b'"assistant"', b'"user"')):
            return
        try:
            d = json.loads(grezza)
        except ValueError:
            return
        if not isinstance(d, dict):
            return
        if d.get("type") == "call-started":
            chi = str(d.get("toolUseId"))
            self.uguale(chi, d.get("name"), d.get("input"))
            (self.partiti if nuova else self.vecchi).add(chi)
            return
        messaggio = d.get("message")
        if d.get("type") not in ("assistant", "user") or not isinstance(messaggio, dict):
            return
        contenuto = messaggio.get("content")
        blocchi = [b for b in contenuto if isinstance(b, dict)] if isinstance(contenuto, list) else []
        if d["type"] == "assistant":
            for b in blocchi:
                if b.get("type") == "tool_use":
                    self.uguale(str(b.get("id")), b.get("name"), b.get("input"))
            if self.chiusi and messaggio.get("stop_reason") not in (None, "tool_use"):
                self.turno_finito = True
            return
        risultati = {str(b.get("tool_use_id")) for b in blocchi if b.get("type") == "tool_result"}
        if nuova:
            self.chiusi |= risultati
        else:
            # Un messaggio nuovo prima del permesso: gli strumenti di prima non aspettano più nessuno.
            self.vecchi |= risultati or self.visti


def vivo(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def sorveglia(claude: int, prima: set, trascrizione: str, misura0: int, ingresso: str,
              tetto: float = TETTO_S, passo: float = PASSO_S) -> str:
    """Il ciclo del sorvegliante. Rende l'esito: "working", "trascrizione", "morto" o "tetto"."""
    chiesto = richiesta(ingresso)
    comando, righe = comando_di(chiesto), Righe(trascrizione, misura0, chiesto)
    inizio = time.monotonic()
    while time.monotonic() - inizio < tetto:
        time.sleep(passo if time.monotonic() - inizio < SVELTO_S else max(passo, PASSO_LENTO_S))
        if not vivo(claude):
            return "morto"
        esito = righe.esito()
        if not esito and comando and shell(processi()[1], claude, comando) - prima:
            esito = "working"
        if esito == "working":
            stato("working", ingresso, claude)
        if esito:
            return esito
    return "tetto"


def main() -> int:
    ingresso = sys.stdin.buffer.read().decode("utf-8", "replace") if not sys.stdin.isatty() else ""
    if len(sys.argv) > 1 and sys.argv[1] == "--sorveglia":
        try:
            claude, trascrizione, misura0 = int(sys.argv[2]), sys.argv[3], int(sys.argv[4])
            prima = {int(x) for x in sys.argv[5].split(",") if x}
        except (IndexError, ValueError):
            return 0
        sorveglia(claude, prima, trascrizione, misura0, ingresso)
        return 0
    # La misura viene prima di tutto: un sì rapido può scrivere la partenza mentre herdr-stato.sh gira ancora.
    chiesto = richiesta(ingresso)
    trascrizione = trascrizione_di(chiesto)
    misura0 = misura(trascrizione)
    stato("blocked", ingresso)
    if not (os.environ.get("HC_TERMINAL_ID") or os.environ.get("CLAUDE_JOB_DIR")):
        return 0
    if os.environ.get("ARTURO_TITOLO_FIGLIO") or os.name == "nt" or not shutil.which("ps"):
        return 0
    padre, figli = processi()
    claude = claude_di(os.getppid(), padre)
    if not claude:
        return 0
    prima = ",".join(str(f) for f in sorted(shell(figli, claude, comando_di(chiesto))))
    argomenti = [sys.executable, os.path.realpath(__file__), "--sorveglia", str(claude), trascrizione,
                 str(misura0), prima]
    try:
        p = subprocess.Popen(argomenti, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, text=True, encoding="utf-8", start_new_session=True)
        p.stdin.write(ingresso)
        p.stdin.close()
    except (OSError, ValueError):
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
