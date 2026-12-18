#!/usr/bin/env python3
"""Banco di bin/riavvia-sessione.py (#7650), con un `claude` finto che tiene i job in un file.

RS01 controlla: vero solo se il job è in background, vivo, e tiene proprio quella conversazione
RS02 esegui riavvia e vede il processo nuovo
RS03 compito vuoto o assente: nessun respawn
RS04 la conversazione è cambiata (un /clear a mano): nessun respawn
RS05 la sessione non riparte al primo giro: un secondo tentativo, poi basta
RS06 avvia torna subito e toglie le variabili CLAUDE* della sessione
RS07 un rilascio pronto si installa prima del riavvio, e con gli aggiornamenti a mano no
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "bin" / "riavvia-sessione.py"
FINTO = '''#!/usr/bin/env python3
import json, os, sys
d = os.path.dirname(os.path.abspath(__file__))
s = json.load(open(d + "/stato.json"))
open(d + "/chiamate", "a").write(" ".join(sys.argv[1:]) + "\\n")
open(d + "/env", "w").write("\\n".join(k for k in os.environ if k.startswith("CLAUDE")))
if sys.argv[1:] == ["agents", "--json"]:
    print(json.dumps(s["voci"]))
elif sys.argv[1] == "respawn":
    s["giri"] = s.get("giri", 0) + 1
    if s["giri"] >= s.get("riparte_al", 1):
        s["voci"][0]["pid"] = 222
    json.dump(s, open(d + "/stato.json", "w"))
'''


class Lab:
    def __init__(self, tmp: Path, **stato):
        self.bin, self.cl = tmp / "bin", tmp / "cl"
        self.bin.mkdir()
        (self.cl / "cache").mkdir(parents=True)
        (self.cl / "session-env").mkdir()
        voce = {"id": "job1", "kind": "background", "pid": 111, "sessionId": "s1"}
        voce.update(stato.pop("voce", {}))
        (self.bin / "stato.json").write_text(json.dumps({"voci": [voce], **stato}), encoding="utf-8")
        (self.bin / "claude").write_text(FINTO, encoding="utf-8")
        (self.bin / "claude").chmod(0o755)
        self.compito('{"progetto": "arturo"}')

    def compito(self, testo: str) -> None:
        (self.cl / "cache" / "rotazione-riavvio-job1.json").write_text(testo, encoding="utf-8")

    def lancia(self, *a: str) -> subprocess.CompletedProcess:
        env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ARTURO"))}
        env.update(CLAUDE_CONFIG_DIR=str(self.cl), CLAUDE_JOB_DIR="/x/job1", CLAUDECODE="1", ARTURO_RIAVVIO_ATTESA="1",
                   ARTURO_CLAUDE=str(self.bin / "claude"), PATH=f"{self.bin}{os.pathsep}{env.get('PATH', '')}")
        return subprocess.run([sys.executable, str(SCRIPT), *a], capture_output=True, text=True, env=env, timeout=60)

    def respawn(self) -> int:
        f = self.bin / "chiamate"
        return f.read_text(encoding="utf-8").count("respawn job1") if f.exists() else 0

    def log(self) -> str:
        f = self.cl / "session-env" / "riavvio-sessione.log"
        return f.read_text(encoding="utf-8") if f.exists() else ""


def con(fn, **stato):
    with tempfile.TemporaryDirectory(prefix="arturo-rs-") as tmp:
        fn(Lab(Path(tmp), **stato))


def rs01():
    def puo(lab, sessione="s1"):
        return json.loads(lab.lancia("controlla", "job1", sessione).stdout)["puo"]

    def giusto(lab):
        assert puo(lab), "RS01 la sessione giusta è rifiutata"
        assert not puo(lab, "s2"), "RS01 passa una conversazione di un altro"
    con(giusto)

    def sbagliato(lab):
        assert not puo(lab), "RS01 passa un job non in background o morto"
    con(sbagliato, voce={"kind": "interactive"})
    con(sbagliato, voce={"pid": None})


def rs02():
    def prova(lab):
        r = lab.lancia("esegui", "job1", "s1")
        assert r.returncode == 0 and lab.respawn() == 1, f"RS02 rc={r.returncode} respawn={lab.respawn()} {r.stderr}"
        assert "riavviata" in lab.log(), f"RS02 {lab.log()}"
    con(prova)


def rs03():
    def vuoto(lab):
        lab.compito("")
        assert lab.lancia("esegui", "job1", "s1").returncode == 1 and lab.respawn() == 0, "RS03 riavvia col compito vuoto"
        (lab.cl / "cache" / "rotazione-riavvio-job1.json").unlink()
        assert lab.lancia("esegui", "job1", "s1").returncode == 1 and lab.respawn() == 0, "RS03 riavvia senza compito"
    con(vuoto)


def rs04():
    def prova(lab):
        assert lab.lancia("esegui", "job1", "s1").returncode == 1 and lab.respawn() == 0, "RS04 riavvia dopo un /clear"
    con(prova, voce={"sessionId": "s9"})


def rs05():
    def secondo(lab):
        assert lab.lancia("esegui", "job1", "s1").returncode == 0 and lab.respawn() == 2, f"RS05 {lab.log()}"
    con(secondo, riparte_al=2)

    def mai(lab):
        assert lab.lancia("esegui", "job1", "s1").returncode == 1 and lab.respawn() == 2, f"RS05 {lab.log()}"
        assert "NON RIPARTITA" in lab.log(), "RS05 il registro tace"
    con(mai, riparte_al=9)


def rs06():
    def prova(lab):
        t = time.monotonic()
        assert lab.lancia("avvia", "job1", "s1").returncode == 0, "RS06 avvia fallisce"
        assert time.monotonic() - t < 5, "RS06 avvia aspetta"
        limite = time.monotonic() + 15
        while "riavviata" not in lab.log() and time.monotonic() < limite:
            time.sleep(0.2)
        assert "riavviata" in lab.log(), f"RS06 {lab.log()}"
        nomi = (lab.bin / "env").read_text(encoding="utf-8").split()
        assert nomi == ["CLAUDE_CONFIG_DIR"], f"RS06 restano {nomi}"
    con(prova)


def rs07():
    def prova(lab):
        (lab.cl / "session-env" / "aggiornamento.json").write_text('{"stato": "pronto", "versione": "v9"}', encoding="utf-8")
        assert json.loads(lab.lancia("controlla", "job1", "s1").stdout)["pronto"], "RS07 il rilascio pronto non si vede"
        assert lab.lancia("esegui", "job1", "s1").returncode == 0, f"RS07 {lab.log()}"
        righe = lab.log()
        assert -1 < righe.find("installazione prima") < righe.find("respawn 1"), f"RS07 ordine: {righe}"
        (lab.cl / "data").mkdir()
        (lab.cl / "data" / "aggiornamenti.json").write_text('{"modo": "manuali"}', encoding="utf-8")
        assert not json.loads(lab.lancia("controlla", "job1", "s1").stdout)["pronto"], "RS07 a mano: il rilascio si installa"
    con(prova)


def main() -> int:
    if os.name == "nt":
        print("riavvio da sola: spento su Windows, niente da provare\nBANCO VERDE")
        return 0
    rossi = 0
    for fn in (rs01, rs02, rs03, rs04, rs05, rs06, rs07):
        try:
            fn()
        except (AssertionError, ValueError, OSError, subprocess.SubprocessError) as e:
            rossi += 1
            print("ROSSO", fn.__name__.upper(), e)
    print(f"riavvio da sola: {7 - rossi}/7 casi verdi")
    print("BANCO ROSSO" if rossi else "BANCO VERDE")
    return 1 if rossi else 0


def test_banco():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())
