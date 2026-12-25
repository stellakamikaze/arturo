"""Il testo di /inizio per i banchi: commands/inizio.md e, dopo, i casi rari di shared/inizio-casi.md (#7750).

Dal 22/12/2026 `arturo avvio` stampa da quel file solo le sezioni dei casi capitati: un controllo su una frase
di un caso raro la cerca nei due file. Su un commit di prima i casi stanno in commands/inizio.md, e il testo è quello
solo. Un controllo su ciò che /inizio porta a ogni avvio legge invece solo commands/inizio.md."""
import re
from pathlib import Path


def testo_inizio(repo) -> str:
    return "\n".join(f.read_text(encoding="utf-8") for f in (
        Path(repo) / "commands" / "inizio.md", Path(repo) / "shared" / "inizio-casi.md") if f.exists())


def sezione_inizio(repo, titolo: str) -> str:
    """Il corpo della sezione "## <titolo>" nel testo di /inizio, o ""."""
    m = re.search(rf"(?ms)^## {re.escape(titolo)}[^\n]*\n(.*?)(?=^## |\Z)", testo_inizio(repo))
    return m.group(1) if m else ""


def blocco_sync(repo) -> str:
    """Il comando che sincronizza la config all'avvio. Dal 22/12/2026 (#7750) lo lancia bin/avvio.py come primo passo (lo
    controlla A14 di test_aggiorna_sicuro.py): i banchi del sync provano quello, senza il resto dell'avvio."""
    if (Path(repo) / "bin" / "avvio.py").exists():
        return "bash ~/.claude/bin/sync-config.sh"
    fase = sezione_inizio(repo, "FASE 0")
    m = re.search(r"```bash\n(.*?)```", fase, re.S)
    assert m, "/inizio non ha un blocco nella FASE 0"
    return m.group(1)
