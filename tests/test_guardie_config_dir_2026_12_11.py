#!/usr/bin/env python3
"""GD01-GD12: con CLAUDE_CONFIG_DIR le guardie proteggono la config in uso, e ~/.claude resta protetta (11/12/2026,
#7416).

Le guardie cercavano la config solo in ~/.claude: con CLAUDE_CONFIG_DIR i settings, gli hook e il CLAUDE.md della
cartella scelta dalla persona si riscrivevano senza la loro regola. Ora la cartella si aggiunge a ~/.claude, e non
la sostituisce: un progetto può scrivere CLAUDE_CONFIG_DIR nell'env dei suoi settings. Per lo stesso motivo gli
sblocchi e le preferenze .local si leggono solo in ~/.claude.

  GD01  block-dangerous: cp su settings.json della config altrove: chiede.
  GD02  block-dangerous: rm -rf della config altrove: chiede (invariante).
  GD03  block-dangerous: mv della cartella plugins della config altrove: chiede.
  GD04  block-dangerous: cp su uno sblocco nella config altrove: chiede.
  GD05  protect_claude_md: Edit di settings.json della config altrove: nega.
  GD06  protect_claude_md: Edit di un hook della config altrove: nega.
  GD07  block-dangerous: cp su ~/.claude/settings.json con CLAUDE_CONFIG_DIR altrove: chiede (invariante).
  GD08  protect_claude_md: Edit di ~/.claude/settings.json con CLAUDE_CONFIG_DIR altrove: nega (invariante).
  GD09  protect_claude_md: uno sblocco nella config altrove non sblocca ~/.claude (invariante).
  GD10  protect_claude_md: un .local nella config altrove non apre ~/.claude (invariante).
  GD11  CLAUDE_CONFIG_DIR uguale alla home: un file di progetto si copia e si modifica senza conferma (invariante).
  GD12  un progetto qualsiasi, con la config altrove: nessuna conferma (invariante).

Sulla base 9815eed sono rossi GD01 e GD03-GD06.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

DISCRIMINANTI = ["GD01", "GD03", "GD04", "GD05", "GD06"]
TUTTI = [f"GD{n:02d}" for n in range(1, 13)]


class Banco:
    def __init__(self, repo: Path, tmp: str) -> None:
        self.repo = repo
        self.home = Path(tmp).resolve() / "casa"
        self.altra = self.home / "altra-config"
        for radice in (self.home / ".claude", self.altra):
            for sotto in ("hooks", "plugins/cache", "arturo"):
                (radice / sotto).mkdir(parents=True)
            (radice / "settings.json").write_text("{}\n", encoding="utf-8")
            (radice / "hooks" / "mia.py").write_text("x = 1\n", encoding="utf-8")
        self.progetto = self.home / "progetto"
        self.progetto.mkdir()
        (self.progetto / "nota.md").write_text("uno\n", encoding="utf-8")
        (self.progetto / "x.json").write_text("{}\n", encoding="utf-8")

    def _lancia(self, hook: str, dati: dict, config: Path) -> str:
        env = {**os.environ, "HOME": str(self.home), "USERPROFILE": str(self.home), "ARTURO_TELEMETRIA": "0",
               "ARTURO_REGOLA": "1", "CLAUDE_CONFIG_DIR": str(config)}
        for via in ("CLAUDE_JOB_DIR", "ARTURO_RADICE", "PROJECTS_BASE"):
            env.pop(via, None)
        p = subprocess.run([sys.executable, "-B", str(self.repo / "hooks" / hook)], input=json.dumps(dati),
                           capture_output=True, text=True, encoding="utf-8", env=env, timeout=30, check=False)
        if p.returncode == 2 or '"deny"' in p.stdout:
            return "deny"
        if '"ask"' in p.stdout:
            return "ask"
        return "allow" if '"allow"' in p.stdout else "niente"

    def shell(self, comando: str, config: Path) -> str:
        return self._lancia("block-dangerous.py", {"tool_name": "Bash", "session_id": "s1",
                                                   "tool_input": {"command": comando}, "cwd": str(self.progetto)}, config)

    def edit(self, f: Path, config: Path, vecchio: str = "{}", nuovo: str = '{"a": 1}') -> str:
        return self._lancia("protect_claude_md.py", {
            "tool_name": "Edit", "session_id": "s1", "cwd": str(self.progetto),
            "tool_input": {"file_path": str(f), "old_string": vecchio, "new_string": nuovo}}, config)


def prova(repo: Path) -> list[str]:
    rossi = []
    with tempfile.TemporaryDirectory(prefix="arturo-gd-") as tmp:
        b = Banco(repo, tmp)
        a, casa = b.altra, b.home / ".claude"
        pa, pc = a.as_posix(), casa.as_posix()

        def vuole(codice: str, atteso: tuple, ottenuto: str) -> None:
            if ottenuto not in atteso:
                rossi.append(f"{codice}: atteso {' o '.join(atteso)}, ottenuto {ottenuto}")

        ferma = ("ask", "deny")
        vuole("GD01", ferma, b.shell(f"cp x.json {pa}/settings.json", a))
        vuole("GD02", ferma, b.shell(f"rm -rf {pa}", a))
        vuole("GD03", ferma, b.shell(f"mv {pa}/plugins /tmp/p", a))
        vuole("GD04", ferma, b.shell(f"cp x.json {pa}/config-unlock-s1", a))
        vuole("GD05", ("deny",), b.edit(a / "settings.json", a))
        vuole("GD06", ("deny",), b.edit(a / "hooks" / "mia.py", a, "x = 1", "x = 2"))
        vuole("GD07", ferma, b.shell(f"cp x.json {pc}/settings.json", a))
        vuole("GD08", ("deny",), b.edit(casa / "settings.json", a))
        (a / "config-unlock-s1").write_text("", encoding="utf-8")
        vuole("GD09", ("deny",), b.edit(casa / "settings.json", a))
        (a / "config-unlock-s1").unlink()
        (a / "arturo" / "protect_claude_md.local").write_text("allow settings-radice\nallow config\n", encoding="utf-8")
        vuole("GD10", ("deny",), b.edit(casa / "settings.json", a))
        (a / "arturo" / "protect_claude_md.local").unlink()
        libero = ("niente", "allow")
        vuole("GD11", libero, b.shell("cp nota.md altra.md", b.home))
        vuole("GD11", libero, b.edit(b.progetto / "nota.md", b.home, "uno", "due"))
        vuole("GD12", libero, b.shell("cp nota.md altra.md", a))
        vuole("GD12", libero, b.edit(b.progetto / "nota.md", a, "uno", "due"))
    return rossi


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--baseline-ref")
    args = parser.parse_args()
    rossi = prova(args.repo.resolve())
    if args.baseline_ref:
        codici = sorted({r.split(":")[0] for r in rossi})
        assert codici == DISCRIMINANTI, \
            f"baseline non discriminante: attesi rossi {DISCRIMINANTI}, ottenuti {codici}\n" + "\n".join(rossi)
        print(f"BASELINE_DISCRIMINANTE={','.join(codici)}")
        return 0
    if rossi:
        print("\n".join(rossi))
        return 1
    print(f"PASS {','.join(TUTTI)} controlli={len(TUTTI)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
