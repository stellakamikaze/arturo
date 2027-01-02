#!/usr/bin/env python3
"""Genera il plugin di Arturo per Codex, un prototipo da provare in locale (#7703, 21/12/2026).

Parte dallo stesso pacchetto di impacchetta.py, così hook, bin e shared sono gli stessi file, e ne cambia l'involucro:

  .agents/plugins/marketplace.json          il catalogo locale (codex plugin marketplace add DIR)
  plugins/arturo/.codex-plugin/plugin.json  nome, versione, descrizione
  plugins/arturo/hooks/hooks.json           cinque voci, tutte su hooks/codex.py (da tools/codex/codex.py)
  plugins/arturo/skills/                    le skill di tools/codex/skills, scritte per Codex

Restano fuori le parti che esistono solo in Claude Code: mod, agenti, workflow, stili e settings.

  python3 bin/impacchetta_codex.py --uscita DIR [--versione v0.2.0]
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE / "bin"))
import impacchetta as base  # noqa: E402

FUORI = (".claude-plugin", "agents", "workflows", "output-styles", "impostazioni", "skills", "hooks/hooks.json")
# Gli hook che mettono da soli nel contesto memoria, correzioni e regole della persona: con Codex arriverebbero a OpenAI
# senza una domanda (scelta del 21/12/2026: Codex legge da solo solo il lavoro). hub.py salta un hook che manca. Fra
# questi c'è guardia_persona.py: le regole di stile scritte dalla persona, non le guardie di sicurezza.
MEMORIA = ("hooks/memory-retrieve.py", "hooks/memory-comando.py", "hooks/memory-firma.py", "hooks/inject-now.py",
           "hooks/guardia_persona.py")
DESCRIZIONE = "Arturo: guardie, metodo e ripartenza fra sessioni, sopra Codex. Prototipo."
SEGNO = ".arturo-codex"


def hooks_json() -> dict:
    def voce(nome: str, tetto: int, matcher: str = "", **altro) -> dict:
        comando = 'python3 "${PLUGIN_ROOT}/hooks/codex.py" ' + nome
        if nome in ("pre", "permesso"):
            # Senza un python3 che parte la guardia non può decidere: il codice 2 ferma l'azione.
            comando += " || { echo 'Arturo non ha potuto controllare questa azione, quindi non parte.' >&2; exit 2; }"
        gruppo = {"hooks": [dict({"type": "command", "command": comando, "timeout": tetto}, **altro)]}
        return dict({"matcher": matcher}, **gruppo) if matcher else gruppo

    return {"description": "Guardie e metodo di Arturo", "hooks": {
        "SessionStart": [voce("avvio", 15, "startup|clear|compact|fork", additionalContextLimit=6000)],
        "UserPromptSubmit": [voce("prompt", 20)],
        "PreToolUse": [voce("pre", 60, "*", statusMessage="Arturo controlla")],
        "PermissionRequest": [voce("permesso", 60)],
        "PostToolUse": [voce("post", 60, "Bash|apply_patch|mcp__.*")],
    }}


def scrivi(f: Path, dati: dict) -> None:
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(dati, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def impacchetta(uscita: Path, versione: str) -> None:
    if uscita.exists() and any(uscita.iterdir()):
        if not (uscita / SEGNO).is_file():
            raise SystemExit(f"{uscita} non è vuota e non è un pacchetto di Arturo per Codex: non la cancello")
        shutil.rmtree(uscita)
    plugin = uscita / "plugins" / base.NOME
    with tempfile.TemporaryDirectory(prefix="arturo-codex.") as t:
        prima = Path(t) / "claude"
        base.impacchetta(prima, versione)
        di_claude = json.loads((prima / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        for nome in MEMORIA:
            (prima / nome).unlink()  # se un nome cambia il pacchetto si ferma, invece di portarlo
        for nome in FUORI:
            f = prima / nome
            shutil.rmtree(f) if f.is_dir() else f.unlink(missing_ok=True)
        plugin.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(prima, plugin, symlinks=True)
    sorgente = RADICE / "tools" / "codex"
    shutil.copytree(sorgente / "skills", plugin / "skills", ignore=base.IGNORA)
    shutil.copy2(sorgente / "codex.py", plugin / "hooks" / "codex.py")
    shutil.copy2(sorgente / "codex.md", plugin / "shared" / "codex.md")
    scrivi(plugin / "hooks" / "hooks.json", hooks_json())
    scrivi(plugin / ".codex-plugin" / "plugin.json", {
        "name": base.NOME, "version": versione.lstrip("v"), "description": DESCRIZIONE,
        "author": di_claude["author"], "homepage": di_claude["homepage"], "license": di_claude["license"],
        "skills": "./skills/", "hooks": "./hooks/hooks.json",
        "interface": {"displayName": "Arturo", "shortDescription": "Guardie, metodo e ripartenza fra sessioni",
                      "category": "Productivity"},
    })
    scrivi(uscita / ".agents" / "plugins" / "marketplace.json", {
        "name": base.NOME, "interface": {"displayName": "Arturo"},
        "plugins": [{"name": base.NOME, "source": {"source": "local", "path": f"./plugins/{base.NOME}"},
                     "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                     "category": "Productivity"}],
    })
    (uscita / SEGNO).write_text(versione + "\n", encoding="utf-8")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--uscita", type=Path, required=True)
    p.add_argument("--versione", default=None)
    a = p.parse_args()
    impacchetta(a.uscita.resolve(), a.versione or base.versione_da_git())
    print(f"plugin per Codex in {a.uscita}")
    return 0


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):  # su Windows l'uscita nasce in cp1252
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
