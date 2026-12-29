#!/usr/bin/env python3
"""BR01-BR07: arturo browser, la mappa dei profili Chrome e dei domini degli account (segnalazione n. 75, #5692).

  BR01 ricorda scrive la mappa nella config in uso (CLAUDE_CONFIG_DIR), e l'elenco la mostra.
  BR02 un indirizzo email intero è rifiutato, ovunque sia, e non resta nel file.
  BR03 lo stesso profilo si sostituisce; togli N toglie solo quella riga; dimentica cancella il file.
  BR04 una mappa rotta non si sovrascrive.
  BR05 senza dominio, o con un dominio che non lo è, non si scrive niente.
  BR06 data/browser/ è fuori da git anche nel repository della persona, e il file dei casi del browser dice quando leggere e scrivere la mappa.
  BR07 il file dei casi del browser fa aspettare il login a Claude, senza chiedere una parola alla persona (#7807).

  python3 tests/test_browser.py --repo .

Solo libreria standard, Python 3.8 o successivo.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


class Lab:
    def __init__(self, repo: Path, cartella: Path) -> None:
        self.repo, self.config = repo, cartella / "config"
        self.config.mkdir()
        self.mappa = self.config / "data" / "browser" / "mappa.json"

    def lancia(self, *argomenti: str):
        env = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.config), PYTHONIOENCODING="utf-8")
        return subprocess.run([sys.executable, str(self.repo / "bin" / "arturo"), "browser", *argomenti],
                              capture_output=True, encoding="utf-8", env=env, timeout=60)


def test_br01(lab: Lab) -> None:
    r = lab.lancia("ricorda", "Lavoro", "--dominio", "Esempio.IT", "--per", "fogli e Drive", "--device", "abc-1")
    assert r.returncode == 0, f"BR01 ricorda esce {r.returncode}: {r.stderr}"
    voce = json.loads(lab.mappa.read_text(encoding="utf-8"))["profili"][0]
    assert (voce["profilo"], voce["dominio"], voce["device"]) == ("Lavoro", "esempio.it", "abc-1"), f"BR01 {voce}"
    r = lab.lancia()
    assert "1. Lavoro: account esempio.it, per fogli e Drive" in r.stdout, f"BR01 elenco: {r.stdout!r}"


def test_br02(lab: Lab) -> None:
    for argomenti in (("Lavoro", "--dominio", "anna@esempio.it"), ("anna@esempio.it", "--dominio", "esempio.it"),
                      ("Lavoro", "--dominio", "esempio.it", "--per", "la posta di anna@esempio.it")):
        r = lab.lancia("ricorda", *argomenti)
        assert r.returncode == 1 and "indirizzo intero" in r.stderr, f"BR02 accettato {argomenti}: {r.stdout} {r.stderr}"
        assert "anna" not in r.stdout + r.stderr, "BR02 l'indirizzo esce nell'errore"
    assert not lab.mappa.exists(), "BR02 la mappa è nata lo stesso"


def test_br03(lab: Lab) -> None:
    lab.lancia("ricorda", "Lavoro", "--dominio", "esempio.it")
    lab.lancia("ricorda", "Casa", "--dominio", "gmail.com")
    lab.lancia("ricorda", "lavoro", "--dominio", "altro.it")
    voci = [(v["profilo"], v["dominio"]) for v in json.loads(lab.mappa.read_text(encoding="utf-8"))["profili"]]
    assert voci == [("lavoro", "altro.it"), ("Casa", "gmail.com")], f"BR03 sostituzione: {voci}"
    assert lab.lancia("togli", "9").returncode == 1, "BR03 togli accetta una riga che non c'è"
    lab.lancia("togli", "1")
    voci = [v["profilo"] for v in json.loads(lab.mappa.read_text(encoding="utf-8"))["profili"]]
    assert voci == ["Casa"], f"BR03 togli: {voci}"
    r = lab.lancia("dimentica")
    assert r.returncode == 0 and not lab.mappa.exists(), "BR03 dimentica lascia il file"


def test_br04(lab: Lab) -> None:
    lab.mappa.parent.mkdir(parents=True)
    lab.mappa.write_text("{rotto", encoding="utf-8")
    r = lab.lancia("ricorda", "Lavoro", "--dominio", "esempio.it")
    assert r.returncode == 1 and lab.mappa.read_text(encoding="utf-8") == "{rotto", "BR04 mappa rotta sovrascritta"


def test_br05(lab: Lab) -> None:
    for argomenti in (("Lavoro",), ("Lavoro", "--dominio", "azienda"), ("Lavoro", "--dominio"), ("--dominio", "esempio.it")):
        r = lab.lancia("ricorda", *argomenti)
        assert r.returncode == 1, f"BR05 {argomenti} esce {r.returncode}"
    assert not lab.mappa.exists(), "BR05 la mappa è nata senza dominio"


def test_br06(lab: Lab) -> None:
    ignora = (lab.repo / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "data/browser/" in ignora, "BR06 data/browser/ non è in .gitignore"
    # Col plugin la config è un repository della persona, senza il .gitignore di Arturo.
    subprocess.run(["git", "init", "-q", str(lab.config)], check=True, timeout=60)
    lab.lancia("ricorda", "Lavoro", "--dominio", "esempio.it")
    r = subprocess.run(["git", "status", "--porcelain", "-uall"], cwd=str(lab.config), capture_output=True,
                       encoding="utf-8", timeout=60)
    assert lab.mappa.exists() and "data/browser" not in r.stdout, f"BR06 git vede la mappa: {r.stdout}"
    casi = " ".join((lab.repo / "shared" / "browser-e-macchina.md").read_text(encoding="utf-8").split())
    for pezzo in ("`arturo browser`", "`arturo browser ricorda", "solo dopo il suo sì", "mai l'indirizzo intero", "--device ID"):
        assert pezzo in casi, f"BR06 shared/browser-e-macchina.md non dice {pezzo}"


def test_br07(lab: Lab) -> None:
    casi = (lab.repo / "shared" / "browser-e-macchina.md").read_text(encoding="utf-8")
    voce = " ".join(next((p for p in casi.split("\n\n") if "aspetta il login" in p), "").split())
    assert voce, "BR07 shared/browser-e-macchina.md non dice cosa fare mentre la persona fa il login"
    for pezzo in ("non chiederle di scrivere", "riparti da solo", "`sleep 60`", "`run_in_background`", "`tabs_context_mcp`",
                  "1, 2, 4, 8 e 15 minuti", "Dopo l'ultimo smetti", "un codice 2FA"):
        assert pezzo in voce, f"BR07 la regola del login non dice {pezzo}"


TESTS = {n[5:].upper(): f for n, f in sorted(globals().items()) if n.startswith("test_br")}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, default=Path(__file__).resolve().parent.parent)
    ap.add_argument("--baseline-ref", help="controprova: sulla base senza bin/browser.py ogni caso è rosso")
    a = ap.parse_args()
    rossi = []
    for nome, prova in TESTS.items():
        with tempfile.TemporaryDirectory() as d:
            try:
                prova(Lab(a.repo.resolve(), Path(d)))
                print(f"PASS {nome}")
            except Exception as e:  # noqa: BLE001
                rossi.append(nome)
                print(f"FAIL {nome} {e}")
    if a.baseline_ref:
        assert len(rossi) == len(TESTS), f"baseline non discriminante: rossi {rossi} su {len(TESTS)} casi"
        print(f"BASELINE_DISCRIMINANTE={','.join(rossi)}")
        return 0
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
