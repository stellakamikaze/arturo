"""Il testo di un comando o di una pagina divisi in più file, letto intero dai banchi.

/aggiorna sta in commands/aggiorna.md (plugin, firme) e in shared/aggiorna-clone.md (la copia in ~/.claude) dal
12/12/2026 (#7503). Un banco che gira sul codice di prima trova solo il primo file, e legge quello.
Il catalogo del README sta in docs/riferimento.md dallo stesso giorno.
"""
from __future__ import annotations

from pathlib import Path


def testo_aggiorna(repo: Path) -> str:
    """Le due parti di /aggiorna, una dopo l'altra, nell'ordine in cui Claude le legge."""
    parti = (repo / "commands" / "aggiorna.md", repo / "shared" / "aggiorna-clone.md")
    return "\n".join(p.read_text(encoding="utf-8") for p in parti if p.is_file())


def testo_readme(repo: Path) -> str:
    """Il README e il suo catalogo tecnico, uno dopo l'altro."""
    parti = (repo / "README.md", repo / "docs" / "riferimento.md")
    return "\n".join(p.read_text(encoding="utf-8") for p in parti if p.is_file())


def testo_setup(repo: Path) -> str:
    """I due tempi di /setup, uno dopo l'altro (16/12/2026, #7546). Prima c'era un file solo."""
    parti = (repo / "commands" / "setup.md", repo / "shared" / "setup-secondo-tempo.md")
    return "\n".join(p.read_text(encoding="utf-8") for p in parti if p.is_file())
