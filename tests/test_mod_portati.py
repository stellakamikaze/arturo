#!/usr/bin/env python3
"""P01-P08: i mod portati dalla config dell'autore (9/10/2026, rivisti il 14/10 e il 15/10/2026).

P01, P04 redazione-segreti e cache-fredda passano claude plugin validate e claude plugin test. P03
menu-contesto e agent-flow (tolti il 14/10/2026), blast-radius (tolto il 15/10/2026, era su main dal
14/10) e riscrivi-bash (tolto il 3/11/2026, P02 è uscito col mod) non ci sono più, e NOVITA.md annuncia
ogni uscita. P06 nei mod non ci sono nomi, host o percorsi personali. P08 il README nomina ogni mod.
P05 e P07 (blast-radius) sono usciti col mod. P09 (3/11/2026) il mod rotazione passa validate e i suoi test.
Dal 3/11/2026 (mod passo 3) i tre sono parti del mod skills/arturo: si provano lì.

Il gate richiede il binario `claude`: se manca, il banco fallisce con un messaggio esplicito.
Sulla base cddcb10 ogni controllo deve fallire.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable, Dict, List

MOD = ("redazione-segreti", "cache-fredda", "rotazione")
TOLTI = ("menu-contesto", "agent-flow", "blast-radius", "riscrivi-bash")
# I nomi della config dell'autore: solo le impronte, in tests/igiene.py (#3505). Un percorso
# assoluto della sua macchina non è un nome e resta in chiaro.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import igiene  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from testi_comandi import testo_readme  # noqa: E402

PERCORSO_MACCHINA = re.compile(r"/Users/")


def claude() -> str:
    exe = shutil.which("claude")
    assert exe is not None, "claude mancante: il banco prova i mod con claude plugin validate e claude plugin test"
    return exe


def prova_mod(repo: Path, nome: str, codice: str, con_test: bool = True) -> None:
    # Dal 3/11/2026 (mod passo 3) i mod di Arturo sono parti di un mod solo, skills/arturo: la parte sta
    # in skills/arturo/hooks/<nome>, e validate e test girano sul mod intero.
    cartella = repo / "skills" / "arturo"
    assert (cartella / ".claude-plugin" / "plugin.json").is_file(), f"{codice} manca il mod skills/arturo"
    assert list((cartella / "hooks" / nome).glob("register.ts*")), f"{codice} manca la parte skills/arturo/hooks/{nome}"
    # Claude Code scrive in UTF-8: letto con la codifica di Windows lo stdout diventa None.
    v = subprocess.run([claude(), "plugin", "validate", str(cartella)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=120)
    assert v.returncode == 0, f"{codice} validate di {nome}: rc={v.returncode} {v.stdout[-300:]}{v.stderr[-200:]}"
    if not con_test:
        return
    t = subprocess.run([claude(), "plugin", "test", str(cartella)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=180)
    esito = t.stdout + t.stderr
    assert t.returncode == 0 and re.search(r"\b0 fail\b", esito), f"{codice} plugin test di {nome}: rc={t.returncode} {[r for r in esito.splitlines() if '(fail)' in r][:5]} {esito[-300:]}"


def test_p06(repo: Path) -> None:
    trovati: List[str] = []
    for nome in MOD:
        cartella = repo / "skills" / "arturo" / "hooks" / nome
        assert cartella.is_dir(), f"P06 manca skills/arturo/hooks/{nome}"
    cartella = repo / "skills" / "arturo"
    if True:
        for f in sorted(cartella.rglob("*")):
            if not f.is_file() or ".claude-plugin/types" in f.as_posix() or f.name in ("tsconfig.json", "LICENSE"):
                continue
            testo = f.read_text(encoding="utf-8", errors="replace")
            linee = testo.splitlines()
            righe = {n for n, _ in igiene.trova(testo, igiene.AUTORE)}
            righe |= {n for n, linea in enumerate(linee, 1) if PERCORSO_MACCHINA.search(linea)}
            for riga in sorted(righe):
                if f.name == "plugin.json" and "Nejrotti" in linee[riga - 1]:
                    continue
                # Il credito di Arturo nella testata (Federico, 9/11/2026): solo la costante che lo scrive.
                if f.name == "testata.ts" and linee[riga - 1].startswith("export const AUTORE = "):
                    continue
                trovati.append(f"{f.relative_to(repo)}:{riga}")
    assert not trovati, "P06 dati personali nei mod: " + "; ".join(trovati[:5])


def test_p03(repo: Path) -> None:
    rimasti = [m for m in TOLTI if (repo / "skills" / m).exists()]
    assert not rimasti, f"P03 mod tolti ancora presenti: {rimasti}"
    # Chi li aveva li perde con /aggiorna: NOVITA.md deve dirglielo.
    novita = (repo / "NOVITA.md").read_text(encoding="utf-8")
    annunciati = [m for m in TOLTI if re.search(rf"[Ee]sc(?:e|ono)\b[^\n]*\n?[^\n]*`{m}`", novita)]
    assert annunciati == list(TOLTI), f"P03 NOVITA.md non annuncia l'uscita di {[m for m in TOLTI if m not in annunciati]}"


def test_p08(repo: Path) -> None:
    readme = testo_readme(repo)
    mancanti = [m for m in MOD if f"skills/arturo/hooks/{m}/" not in readme]
    assert not mancanti, f"P08 il README non nomina {mancanti}"


TESTS: Dict[str, Callable[[Path], None]] = {
    "P01": lambda r: prova_mod(r, "redazione-segreti", "P01"),
    "P03": test_p03,
    "P04": lambda r: prova_mod(r, "cache-fredda", "P04"),
    "P09": lambda r: prova_mod(r, "rotazione", "P09"),
    "P06": test_p06,
    "P08": test_p08,
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--baseline-ref")
    parser.add_argument("--solo", nargs="+", choices=list(TESTS), help="solo questi controlli (per i veleni)")
    args = parser.parse_args()
    repo = args.repo.resolve()
    if args.solo:
        for nome in args.solo:
            TESTS[nome](repo)
        print(f"PASS {','.join(args.solo)} controlli={len(args.solo)} (solo)")
        return 0
    if args.baseline_ref:
        failed = []
        for name, test in TESTS.items():
            try:
                test(repo)
            except (AssertionError, OSError, ValueError, subprocess.SubprocessError):
                failed.append(name)
        assert failed == list(TESTS), f"baseline non discriminante: falliscono solo {failed} su {list(TESTS)}"
        print(f"BASELINE_DISCRIMINANTE={','.join(failed)}")
        return 0
    for test in TESTS.values():
        test(repo)
    print(f"PASS {','.join(TESTS)} controlli={len(TESTS)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
