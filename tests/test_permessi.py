#!/usr/bin/env python3
"""PM01-PM06: arturo permessi scrive le regole della modalità auto della persona (revisione del 10/12/2026,
proposta 7). Ogni caso gira in una config finta (CLAUDE_CONFIG_DIR in una cartella temporanea).

PM01 aggiungi su settings.json senza autoMode: allow nasce con "$defaults" in testa e la regola firmata.
PM02 aggiungi due volte la stessa regola: una sola voce.
PM03 le regole che c'erano (di Arturo) restano, nello stesso ordine; c'è la copia di prima.
PM04 elenco mostra solo le regole della persona, con le parole; togli 1 la toglie e lascia le altre.
PM05 settings.json rotto: esce 1 e il file resta identico.
PM06 senza --parole o con una regola troppo corta: esce 1 e non scrive.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REGOLA = "Running npm run deploy in the user's own site projects after the build passes: allow."


def lancia(repo: Path, config: Path, *argomenti: str) -> subprocess.CompletedProcess:
    env = dict(os.environ, CLAUDE_CONFIG_DIR=str(config), PYTHONIOENCODING="utf-8")
    return subprocess.run([sys.executable, str(repo / "bin" / "permessi.py"), *argomenti],
                          capture_output=True, text=True, encoding="utf-8", env=env)


def config_con(dati) -> Path:
    c = Path(tempfile.mkdtemp(prefix="pm-"))
    if dati is not None:
        (c / "settings.json").write_text(dati if isinstance(dati, str) else json.dumps(dati), encoding="utf-8")
    return c


def allow(c: Path) -> list:
    return json.loads((c / "settings.json").read_text(encoding="utf-8"))["autoMode"]["allow"]


def test_pm01(repo: Path) -> None:
    c = config_con({"permissions": {"allow": []}})
    r = lancia(repo, c, "aggiungi", REGOLA, "--parole", "fallo tu in autonomia")
    assert r.returncode == 0, f"PM01 aggiungi esce {r.returncode}: {r.stderr}"
    a = allow(c)
    assert a[0] == "$defaults", f"PM01 allow senza $defaults in testa: {a}"
    assert len(a) == 2 and a[1].startswith(REGOLA) and "fallo tu in autonomia" in a[1], f"PM01 regola: {a}"


def test_pm02(repo: Path) -> None:
    c = config_con({})
    for _ in range(2):
        lancia(repo, c, "aggiungi", REGOLA, "--parole", "sì")
    assert sum(r.startswith(REGOLA) for r in allow(c)) == 1, f"PM02 regola doppia: {allow(c)}"


def test_pm03(repo: Path) -> None:
    c = config_con({"autoMode": {"allow": ["$defaults", "Arturo rule one: allow."]}, "env": {"A": "1"}})
    lancia(repo, c, "aggiungi", REGOLA, "--parole", "sì")
    a = allow(c)
    assert a[:2] == ["$defaults", "Arturo rule one: allow."], f"PM03 regole di prima cambiate: {a}"
    assert json.loads((c / "settings.json").read_text(encoding="utf-8"))["env"] == {"A": "1"}, "PM03 env perso"
    assert (c / "settings.json.prima-di-permessi").exists(), "PM03 manca la copia di prima"


def test_pm04(repo: Path) -> None:
    c = config_con({"autoMode": {"allow": ["$defaults", "Arturo rule one: allow."]}})
    lancia(repo, c, "aggiungi", REGOLA, "--parole", "prima")
    lancia(repo, c, "aggiungi", "Running make publish in the user's own repositories: allow.", "--parole", "seconda")
    r = lancia(repo, c, "elenco")
    assert "1. " + REGOLA in r.stdout and "seconda" in r.stdout and "Arturo rule one" not in r.stdout, \
        f"PM04 elenco: {r.stdout!r}"
    r = lancia(repo, c, "togli", "1")
    a = allow(c)
    assert r.returncode == 0 and not any(x.startswith(REGOLA) for x in a), f"PM04 togli 1: {a}"
    assert "Arturo rule one: allow." in a and any("make publish" in x for x in a), f"PM04 togli ha tolto altro: {a}"


def test_pm05(repo: Path) -> None:
    rotto = '{"autoMode": {"allow": ['
    c = config_con(rotto)
    r = lancia(repo, c, "aggiungi", REGOLA, "--parole", "sì")
    assert r.returncode == 1, f"PM05 su JSON rotto esce {r.returncode}"
    assert (c / "settings.json").read_text(encoding="utf-8") == rotto, "PM05 il file rotto è cambiato"


def test_pm06(repo: Path) -> None:
    c = config_con({})
    r1 = lancia(repo, c, "aggiungi", REGOLA)
    r2 = lancia(repo, c, "aggiungi", "allow", "--parole", "sì")
    assert r1.returncode == 1 and r2.returncode == 1, f"PM06 esce {r1.returncode} e {r2.returncode}"
    assert json.loads((c / "settings.json").read_text(encoding="utf-8")) == {}, "PM06 ha scritto"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, default=Path(__file__).resolve().parent.parent)
    ap.add_argument("--baseline-ref", help="controprova: sulla base senza bin/permessi.py ogni caso è rosso")
    a = ap.parse_args()
    repo = a.repo.resolve()
    rossi = []
    casi = sorted((k, v) for k, v in globals().items() if k.startswith("test_pm"))
    for nome, f in casi:
        try:
            f(repo)
            print(f"PASS {nome[5:].upper()}")
        except Exception as e:  # noqa: BLE001
            rossi.append(nome[5:].upper())
            print(f"FAIL {nome[5:].upper()} {e}")
    if a.baseline_ref:
        assert len(rossi) == len(casi), f"baseline non discriminante: rossi {rossi} su {len(casi)} casi"
        print(f"BASELINE_DISCRIMINANTE={','.join(rossi)}")
        return 0
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
