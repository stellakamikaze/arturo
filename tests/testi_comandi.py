"""Il testo di un comando diviso in più file, letto intero dai banchi.

/aggiorna sta in commands/aggiorna.md (plugin, firme) e in shared/aggiorna-clone.md (la copia in ~/.claude) dal
12/12/2026 (#7503). Un banco che gira sul codice di prima trova solo il primo file, e legge quello.
"""
from __future__ import annotations

from pathlib import Path


def testo_aggiorna(repo: Path) -> str:
    """Le due parti di /aggiorna, una dopo l'altra, nell'ordine in cui Claude le legge."""
    parti = (repo / "commands" / "aggiorna.md", repo / "shared" / "aggiorna-clone.md")
    return "\n".join(p.read_text(encoding="utf-8") for p in parti if p.is_file())
