#!/usr/bin/env python3
"""La fonte dei task fuori da Arturo: bin/fonte-task.local (#4291, F0 L4).

FT01 con bin/fonte-task.local `arturo todo <argomenti>` lancia il programma della fonte con gli stessi
     argomenti e ne restituisce il codice d'uscita (3 = fonte giù).
FT02 senza il file `arturo todo` usa l'archivio di Arturo come prima.
FT03 arturo contesto mostra i todo e i chiusi dalla fonte esterna.
FT04 se la fonte non risponde, arturo contesto mostra i task dell'ultimo handoff con NON VERIFICATO, mai
     "nessuno".
FT05 arturo contesto --stdin legge gli argomenti da stdin e stampa il compito, senza eseguire niente.
FT06 il compito scritto dopo il nome senza " -- " non entra nel nome.
FT07 un nome parziale con un solo candidato forte vale, con l'avviso NOME: interpretato.
FT08 arturo contesto elenca i filoni di tutti gli handoff del progetto.
FT09 arturo sessione --todo con la fonte esterna legge titolo e progetto con "mostra N --json", ripulisce
     il titolo, si ferma se il titolo è cambiato e riduce un progetto fuori forma a uno slug (#3887).
FT10 la fonte si legge da ~/.claude/bin della persona, non accanto al codice: un repo lanciato con una HOME
     di prova non usa il fonte-task.local che sta nel suo bin (5/11/2026: un banco arrivava allo strumento vero della persona).
FT11 una frase che comincia con una parola di una o due lettere ("ti ricordi…") non sceglie il progetto che la
     contiene nel nome: contesto esce 2 e la frase resta il compito (segnalazione n. 64, 10/11/2026).

Sulla base ba61272 (il dev prima di L4) sono rossi tutti i casi tranne FT02, che è l'invariante, e FT10:
lì la fonte non c'era. FT10 è rosso su c0236f7, che leggeva il file accanto al codice.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

CASI = ["FT01", "FT02", "FT03", "FT04", "FT05", "FT06", "FT07", "FT08", "FT09", "FT10", "FT11", "FT12"]
DISCRIMINANTI = ["FT01", "FT03", "FT04", "FT05", "FT06", "FT07", "FT08", "FT09", "FT11", "FT12"]
SU = ('import json, sys\n'
      'open(sys.argv[0] + ".argomenti", "w", encoding="utf-8").write(json.dumps(sys.argv[1:]))\n'
      'if "aggiungi" in sys.argv:\n'
      '    sys.exit(3)\n'
      'print(json.dumps({"gruppi": [{"tipo": "io", "todo": [{"id": 77, "titolo": "TODO-DALLA-FONTE"}]}],\n'
      '                  "chiusi_todo": [{"id": 76, "titolo": "CHIUSO-DALLA-FONTE", "stato": "fatto",\n'
      '                                   "chiuso": "2026-10-30T20:00"}]}))\n')
GIU = 'import sys\nprint("servizio giù", file=sys.stderr)\nsys.exit(3)\n'
# Il 78 ha un progetto fuori forma: sessione.py lo riduce a uno slug, la fonte non sceglie la cartella.
MOSTRA = ('import json, sys\n'
          'if sys.argv[1:3] == ["mostra", "77"]:\n'
          '    print(json.dumps({"id": 77, "titolo": \'Rivedere "la bozza" al 100%\', "progetto": "libro"}))\n'
          'elif sys.argv[1:3] == ["mostra", "78"]:\n'
          '    print(json.dumps({"id": 78, "titolo": "Fuori", "progetto": "../fuori; rm -rf"}))\n'
          'else:\n'
          '    sys.exit(2)\n')
HANDOFF = ("# Session Handoff - 2026-10-29 10:00\n## Progetto\n- Nome: libro / Branch: main\n\n"
           "## Task Pendenti\n| # | ID | Progetto | Priorità | Task | Status | Descrizione | Chi |\n"
           "|---|---|---|---|---|---|---|---|\n"
           "| 1 | #55 | libro | alta | TASK-DALL-HANDOFF | pending | d | Claude |\n")


class Lab:
    def __init__(self, repo: Path, ref: str | None, tmp: Path):
        self.tmp, self.home = tmp, tmp / "home"
        self.cl = self.home / ".claude"
        self.cl.mkdir(parents=True)
        if ref:
            dati = subprocess.run(["git", "-C", str(repo), "archive", ref, "bin"], capture_output=True, check=True).stdout
            with tarfile.open(fileobj=io.BytesIO(dati)) as archivio:
                archivio.extractall(self.cl, **({"filter": "data"} if hasattr(tarfile, "data_filter") else {}))
        else:
            import shutil
            shutil.copytree(str(repo / "bin"), str(self.cl / "bin"), ignore=shutil.ignore_patterns("__pycache__", "*.local"))
            (self.cl / "hooks").mkdir()
            if (repo / "hooks" / "radici.py").exists():  # strati F1: una base vecchia non ce l'ha
                shutil.copy2(str(repo / "hooks" / "radici.py"), str(self.cl / "hooks" / "radici.py"))
        h = self.cl / "data" / "handoffs" / "libro" / "HANDOFF_2026-10-29_10-00.md"
        h.parent.mkdir(parents=True)
        h.write_text(HANDOFF, encoding="utf-8")
        (self.home / "Documents" / "ClaudeCode" / "libro").mkdir(parents=True)
        self.fonte = tmp / "fonte.py"

    def env(self) -> dict:
        e = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home), ARTURO_TODO=str(self.tmp / "eventi.jsonl"),
                 ARTURO_TELEMETRIA="0", PYTHONDONTWRITEBYTECODE="1", ARTURO_OGGI="2026-10-30")
        e.pop("PROJECTS_BASE", None)
        return e

    def locale(self, codice: str | None) -> None:
        f = self.cl / "bin" / "fonte-task.local"
        if codice is None:
            f.unlink(missing_ok=True)
            return
        self.fonte.write_text(codice, encoding="utf-8")
        f.write_text(f"# la mia fonte\ncomando = {Path(sys.executable).as_posix()} {self.fonte.as_posix()}\n", encoding="utf-8")

    def arturo(self, *a: str, entrata: str | None = None, cwd: Path | None = None) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-B", str(self.cl / "bin" / "arturo"), *a], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", env=self.env(), timeout=120, input=entrata,
                              cwd=str(cwd or self.home))


def prova(lab: Lab) -> list:
    rossi = []
    # FT01
    lab.locale(SU)
    r = lab.arturo("todo", "--progetto", "libro", "--json")
    try:
        visti = json.loads(Path(str(lab.fonte) + ".argomenti").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        visti = None
    a = lab.arturo("todo", "aggiungi", "Nuovo task")
    if r.returncode != 0 or "TODO-DALLA-FONTE" not in r.stdout or visti != ["--progetto", "libro", "--json"] \
            or a.returncode != 3:
        rossi.append(f"FT01 instradamento: rc={r.returncode} argomenti={visti} aggiungi rc={a.returncode}")
    # FT02
    lab.locale(None)
    r1 = lab.arturo("todo", "aggiungi", "Rileggere il capitolo", "--progetto", "libro", "--chi", "io")
    r2 = lab.arturo("todo", "--progetto", "libro")
    if r1.returncode != 0 or "Rileggere il capitolo" not in r2.stdout:
        rossi.append(f"FT02 archivio di Arturo: rc={r1.returncode} {r1.stderr.strip()[-120:]!r} {r2.stdout[-120:]!r}")
    # FT03
    lab.locale(SU)
    r = lab.arturo("contesto", "libro")
    if r.returncode != 0 or "TODO-DALLA-FONTE" not in r.stdout or "CHIUSO-DALLA-FONTE" not in r.stdout \
            or "Rileggere il capitolo" in r.stdout:
        rossi.append(f"FT03 contesto dalla fonte: rc={r.returncode} {r.stdout[-300:]!r}")
    # FT04
    lab.locale(GIU)
    r = lab.arturo("contesto", "libro")
    if r.returncode != 0 or "NON VERIFICATO" not in r.stdout or "TASK-DALL-HANDOFF" not in r.stdout \
            or "servizio giù" not in r.stdout:
        rossi.append(f"FT04 fonte giù: rc={r.returncode} {r.stdout[-300:]!r}")
    # FT05
    lab.locale(None)
    trappola = lab.tmp / "ESEGUITO"
    r = lab.arturo("contesto", "--stdin", entrata=f'libro -- rileggere "tutto" $(touch {trappola.as_posix()}) # fine\n')
    if r.returncode != 0 or "PROGETTO libro" not in r.stdout or 'compito: rileggere "tutto"' not in r.stdout \
            or trappola.exists():
        rossi.append(f"FT05 stdin: rc={r.returncode} {r.stdout[:200]!r} {r.stderr[-160:]!r}")
    # FT06 il compito scritto subito dopo il nome, senza " -- ", non fa parte del nome
    r = lab.arturo("contesto", "--stdin", entrata="libro rileggere il terzo capitolo\n")
    if r.returncode != 0 or "PROGETTO libro" not in r.stdout or "compito: rileggere il terzo capitolo" not in r.stdout:
        rossi.append(f"FT06 prefisso: rc={r.returncode} {r.stdout[:200]!r}")
    # FT07 un nome parziale con un solo candidato forte vale, con l'avviso NOME: interpretato
    (lab.home / "Documents" / "ClaudeCode" / "storia-del-mare").mkdir()
    r = lab.arturo("contesto", "--stdin", entrata="storia mare\n")
    if r.returncode != 0 or "PROGETTO storia-del-mare" not in r.stdout or 'NOME: interpretato "storia mare"' not in r.stdout:
        rossi.append(f"FT07 interpretato: rc={r.returncode} {r.stdout[:200]!r}")
    # FT08 i filoni di tutti gli handoff del progetto
    h = lab.cl / "data" / "handoffs" / "libro" / "HANDOFF_2026-09-01_10-00.md"
    h.write_text(HANDOFF.replace("- Nome: libro / Branch: main\n", "- Nome: libro / Branch: main\n- Filone: copertina\n"),
                 encoding="utf-8")
    r = lab.arturo("contesto", "libro")
    if r.returncode != 0 or "FILONI NOTI" not in r.stdout or "copertina · 1 handoff" not in r.stdout:
        rossi.append(f"FT08 filoni noti: rc={r.returncode} {r.stdout[-300:]!r}")
    # FT09 arturo sessione --todo con la fonte esterna: titolo e progetto da "mostra N --json"
    lab.locale(MOSTRA)
    r = lab.arturo("sessione", "--todo", "77", '--titolo-atteso=Rivedere "la bozza" al 100%', "--stampa")
    try:
        prompt = json.loads(r.stdout)["prompt"]
    except (ValueError, KeyError, TypeError):
        prompt = None
    cambiato = lab.arturo("sessione", "--todo", "77", "--titolo-atteso=Un altro titolo", "--stampa")
    fuori = lab.arturo("sessione", "--todo", "78", "--stampa")
    try:
        prompt_fuori = json.loads(fuori.stdout)["prompt"]
    except (ValueError, KeyError, TypeError):
        prompt_fuori = None
    if r.returncode != 0 or prompt != "/inizio libro -- #77 Rivedere la bozza al 100" \
            or cambiato.returncode == 0 or "cambiato" not in cambiato.stderr \
            or prompt_fuori != "/inizio fuori-rm-rf -- #78 Fuori":
        rossi.append(f"FT09 sessione dalla fonte: rc={r.returncode} prompt={prompt!r} {r.stderr.strip()[-160:]!r} "
                     f"cambiato rc={cambiato.returncode} progetto fuori forma: {prompt_fuori!r}")
    # FT10 un fonte-task.local accanto al codice, fuori dalla HOME: Arturo non lo usa
    lab.locale(None)
    altrove = lab.tmp / "altrove"
    import shutil
    shutil.copytree(str(lab.cl / "bin"), str(altrove / "bin"), ignore=shutil.ignore_patterns("__pycache__", "*.local"))
    if (lab.cl / "hooks" / "radici.py").exists():  # strati F1: una base vecchia non ce l'ha
        (altrove / "hooks").mkdir()
        shutil.copy2(str(lab.cl / "hooks" / "radici.py"), str(altrove / "hooks" / "radici.py"))
    spia = lab.tmp / "SPIA"
    fonte = lab.tmp / "fonte_altrove.py"
    fonte.write_text(f"open({str(spia)!r}, 'w').write('x')\nprint('TODO-DALLA-FONTE')\n", encoding="utf-8")
    (altrove / "bin" / "fonte-task.local").write_text(
        f"comando = {Path(sys.executable).as_posix()} {fonte.as_posix()}\n", encoding="utf-8")
    r = subprocess.run([sys.executable, "-B", str(altrove / "bin" / "arturo"), "todo", "--progetto", "libro", "--json"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=lab.env(), timeout=120,
                       cwd=str(lab.home))
    if r.returncode != 0 or spia.exists() or "TODO-DALLA-FONTE" in r.stdout:
        rossi.append(f"FT10 fonte accanto al codice: rc={r.returncode} spia={spia.exists()} {r.stdout[:160]!r}")
    # FT11 "ti" non somiglia a partitura: la frase è il compito (segnalazione n. 64)
    (lab.home / "Documents" / "ClaudeCode" / "partitura").mkdir()
    r = lab.arturo("contesto", "--stdin", entrata="ti ricordi cosa abbiamo deciso\n")
    if r.returncode != 2 or "PROGETTO partitura" in r.stdout or "compito: ti ricordi cosa abbiamo deciso" not in r.stdout:
        rossi.append(f"FT11 parola corta: rc={r.returncode} {r.stdout[:200]!r}")
    # FT12 con la fonte esterna "progetto" risponde Arturo e "--progetto ." arriva tradotto (INI-2)
    lab.locale(SU)
    cartella = lab.home / "Documents" / "ClaudeCode" / "libro"
    spia = Path(str(lab.fonte) + ".argomenti")
    spia.unlink(missing_ok=True)
    p = lab.arturo("todo", "progetto", cwd=cartella)
    chiesta = spia.exists()
    r = lab.arturo("todo", "--progetto", ".", "--json", cwd=cartella)
    try:
        visti = json.loads(spia.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        visti = None
    r2 = lab.arturo("todo", "--progetto=.", cwd=cartella)
    try:
        visti2 = json.loads(spia.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        visti2 = None
    if p.returncode != 0 or p.stdout.strip() != "libro" or chiesta or visti != ["--progetto", "libro", "--json"] \
            or visti2 != ["--progetto=libro"]:
        rossi.append(f"FT12 progetto tradotto: rc={p.returncode} {p.stdout.strip()!r} fonte={chiesta} {visti} {visti2}")
    return rossi


def main() -> int:
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--baseline-ref")
    argomenti = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="arturo-ft-") as tmp:
        rossi = prova(Lab(Path(argomenti.repo), argomenti.baseline_ref, Path(tmp)))
    if argomenti.baseline_ref:
        codici = [r.split()[0] for r in rossi]
        assert codici == DISCRIMINANTI, f"baseline non discriminante: rossi {codici}, attesi {DISCRIMINANTI}"
        print(f"BASELINE_DISCRIMINANTE={','.join(codici)}")
        return 0
    for r in rossi:
        print("ROSSO", r)
    print(f"fonte dei task: {len(CASI) - len(rossi)}/{len(CASI)} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
