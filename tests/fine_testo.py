"""Il testo di /fine per i banchi: lo smistatore commands/fine.md e, dopo, le fasi di shared/fine-completo.md (#7608).

Su un commit di prima del 16/12/2026 le fasi stanno ancora in commands/fine.md, e il testo è quello solo."""
from pathlib import Path


def testo_fine(repo) -> str:
    return "\n".join(f.read_text(encoding="utf-8") for f in (
        Path(repo) / "commands" / "fine.md", Path(repo) / "shared" / "fine-completo.md") if f.exists())
