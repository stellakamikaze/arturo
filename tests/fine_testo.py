"""Il testo di /fine per i banchi: commands/fine.md e, dopo, le fasi di shared/fine-completo.md (#7608).

Dal 22/12/2026 (#7750) i passi senza giudizio li fa bin/chiusura.py, in due chiamate: un controllo su uno di quei passi
guarda lo script (sorgente_chiusura) o lo lancia (blocco_prepara, blocco_sync), uno su una scelta di Claude guarda il testo.
Su un commit di prima lo script non c'è, e il controllo è rosso col suo codice."""
import re
from pathlib import Path

SYNC_VECCHIO = "## FASE 9 · Config Sync"


def testo_fine(repo) -> str:
    return "\n".join(f.read_text(encoding="utf-8") for f in (
        Path(repo) / "commands" / "fine.md", Path(repo) / "shared" / "fine-completo.md") if f.exists())


def piatto_fine(repo) -> str:
    """Il testo su una riga sola: una frase si cerca anche se va a capo."""
    return " ".join(testo_fine(repo).split())


def sezione_fine(repo, titolo: str) -> str:
    """Il corpo della sezione "## <titolo>…" su una riga sola, o ""."""
    m = re.search(rf"(?ms)^## {re.escape(titolo)}[^\n]*\n(.*?)(?=^## (?!Progetto|Ripartenza|Decisioni|Vicoli|File e|In sospeso|Idee)|\Z)",
                  testo_fine(repo))
    return " ".join(m.group(1).split()) if m else ""


def sorgente_chiusura(repo, codice: str) -> str:
    """Il codice di bin/chiusura.py."""
    f = Path(repo) / "bin" / "chiusura.py"
    assert f.is_file(), f"{codice} /fine non ha bin/chiusura.py, che fa i passi senza giudizio"
    return f.read_text(encoding="utf-8")


def blocco_prepara(repo, codice: str) -> str:
    """Il comando della FASE 0 di /fine, come lo lancia Claude."""
    m = re.search(r"(?s)## FASE 0.*?```bash\n(.*?)```", testo_fine(repo))
    assert m and "arturo chiusura prepara" in m.group(1), f"{codice} la FASE 0 di /fine non lancia arturo chiusura prepara"
    return m.group(1)


def blocco_sync(repo, codice: str) -> str:
    """Il comando che salva la config a fine sessione. Prima del 22/12/2026 era il blocco della FASE 9 di /fine."""
    if (Path(repo) / "bin" / "chiusura.py").exists():
        return "python3 ~/.claude/bin/arturo chiusura chiudi --vuota"
    dopo = testo_fine(repo).partition(SYNC_VECCHIO)[2]
    assert dopo, f"{codice} manca la FASE 9 · Config Sync di /fine"
    return re.findall(r"```bash\n(.*?)```", dopo, re.S)[0]


def testo_caso(repo, nome: str, codice: str) -> str:
    """Un file di shared/ che bin/chiusura.py stampa solo nel suo caso."""
    assert f'"{nome}"' in sorgente_chiusura(repo, codice), f"{codice} bin/chiusura.py non stampa shared/{nome}"
    f = Path(repo) / "shared" / nome
    assert f.is_file(), f"{codice} manca shared/{nome}"
    return f.read_text(encoding="utf-8")
