#!/usr/bin/env python3
"""SB01-SB09: la sandbox di Claude Code, scelta della persona: il plugin non la accende, /setup sì sul Mac
(19/11/2026, #6098; 21/11/2026, #6322).

SB01 il frammento di Arturo non accende la sandbox: settings.json del repo e il frammento del plugin non hanno
     sandbox.enabled, e `arturo sandbox stato` su una casa vuota dice spenta.
SB02 `arturo sandbox accendi` scrive enabled, le credenziali in deny e i comandi esclusi, e lascia com'erano le
     altre chiavi della persona e la voce allowWrite di Arturo.
SB03 `arturo sandbox spegni` toglie solo le voci aggiunte: settings.json torna uguale a prima, anche con una
     voce sandbox che la persona aveva già, e un enabled: false scritto da lei torna false.
SB04 accendi due volte non duplica niente.
SB05 dopo accendi l'unione a tre vie di `arturo impostazioni` (base = frammento, nostro = settings della persona,
     loro = frammento) non va in conflitto e tiene la sandbox accesa.
SB06 accendi lascia la copia settings.json.prima-della-sandbox, uguale al file di prima.
SB07 la FASE 8d di /setup lancia accendi --setup senza domanda; --setup accende e dà la riga per la persona,
     ma lascia spenta la sandbox che la persona ha spento ("spenta da te"); un accendi semplice la riaccende.
SB08 su Windows accendi non scrive niente e dice perché: Claude Code lì non ha la sandbox.
SB09 col plugin accendi esclude i due comandi di /aggiorna e nient'altro di Arturo, e spegni li toglie; per la copia in
     ~/.claude non li scrive. Le voci combaciano coi comandi della skill, e non con un altro script o con altro in coda.

Sulla base f500fc1 ogni controllo deve fallire con un AssertionError che comincia con il suo codice.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PERSONA = {
    "model": "opus",
    "permissions": {"deny": ["Read(./.env)"]},
    "sandbox": {"filesystem": {"allowWrite": ["~/.claude/data", "/tmp/mio"]}},
}


def casa(settings=None) -> Path:
    radice = Path(tempfile.mkdtemp(prefix="arturo-sandbox.")) / ".claude"
    (radice / "data").mkdir(parents=True)
    if settings is not None:
        (radice / "settings.json").write_text(json.dumps(settings, indent=2), encoding="utf-8")
    return radice


def ambiente(radice: Path) -> dict:
    env = dict(os.environ)
    env.update(HOME=str(radice.parent), USERPROFILE=str(radice.parent), CLAUDE_CONFIG_DIR=str(radice),
               ARTURO_RADICE=str(radice), PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8",
               ARTURO_TELEMETRIA="spenta")
    return env


def arturo(repo: Path, radice: Path, codice: str, *argomenti: str) -> subprocess.CompletedProcess:
    assert (repo / "bin" / "sandbox.py").is_file(), f"{codice} manca bin/sandbox.py"
    comando = [sys.executable, str(repo / "bin" / "arturo"), "sandbox", *argomenti]
    if sys.platform == "win32":
        # Su Windows accendi non scrive niente per scelta (#6322, SB08): SB01-SB07 provano le voci di macOS e
        # Linux, quindi qui sandbox.py crede di stare su Linux, come SB08 crede di stare su Windows (#6455).
        script = repo / "bin" / "sandbox.py"
        comando = [sys.executable, "-c",
                   "import importlib.util, sys; "
                   f"spec = importlib.util.spec_from_file_location('sandbox_linux', {str(script)!r}); "
                   "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); "
                   f"sys.platform = 'linux'; sys.exit(m.main({list(argomenti)!r}))"]
    r = subprocess.run(comando, env=ambiente(radice), capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, f"{codice} arturo sandbox {' '.join(argomenti)} esce {r.returncode}: {r.stdout!r} {r.stderr!r}"
    return r


def leggi(radice: Path) -> dict:
    return json.loads((radice / "settings.json").read_text(encoding="utf-8"))


def carica(repo: Path, nome: str, file: str):
    sys.path.insert(0, str(repo / "bin"))
    try:
        spec = importlib.util.spec_from_file_location(nome, repo / "bin" / file)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
    finally:
        sys.path.pop(0)
    return m


def pulisci(radice: Path) -> None:
    shutil.rmtree(radice.parent, ignore_errors=True)


def test_sb01(repo: Path) -> None:
    settings = json.loads((repo / "settings.json").read_text(encoding="utf-8"))
    assert "enabled" not in (settings.get("sandbox") or {}), "SB01 settings.json di Arturo accende la sandbox"
    frammento = carica(repo, "impacchetta_sb01", "impacchetta.py").impostazioni(settings)
    assert "enabled" not in (frammento.get("sandbox") or {}), "SB01 il frammento del plugin accende la sandbox"
    radice = casa()
    try:
        r = arturo(repo, radice, "SB01", "stato")
        assert "spenta" in r.stdout, f"SB01 su una casa vuota lo stato non è spenta: {r.stdout!r}"
    finally:
        pulisci(radice)


def test_sb02(repo: Path) -> None:
    radice = casa(PERSONA)
    try:
        arturo(repo, radice, "SB02", "accendi")
        s = leggi(radice)
        sb = s["sandbox"]
        assert sb.get("enabled") is True, f"SB02 accendi non scrive enabled: {sb!r}"
        negati = {f["path"] for f in sb.get("credentials", {}).get("files", []) if f.get("mode") == "deny"}
        assert {"~/.ssh", "~/.aws"} <= negati, f"SB02 accendi non nega le chiavi SSH e AWS: {negati!r}"
        assert "git push *" in sb.get("excludedCommands", []), "SB02 git push non è escluso: su macOS fallisce in sandbox"
        assert s["model"] == "opus" and s["permissions"] == PERSONA["permissions"], "SB02 accendi cambia altre chiavi"
        scrive = sb["filesystem"]["allowWrite"]
        assert "~/.claude/data" in scrive and "/tmp/mio" in scrive, f"SB02 accendi perde voci di allowWrite: {scrive!r}"
    finally:
        pulisci(radice)


def test_sb03(repo: Path) -> None:
    for prima in (PERSONA, dict(PERSONA, sandbox={"enabled": False, "filesystem": {"allowWrite": ["~/.claude/data"]}})):
        radice = casa(prima)
        try:
            arturo(repo, radice, "SB03", "accendi")
            arturo(repo, radice, "SB03", "spegni")
            assert leggi(radice) == prima, f"SB03 spegni non riporta settings.json com'era: {leggi(radice)!r}"
            assert not (radice / "data" / "arturo-sandbox.json").exists(), "SB03 spegni lascia il registro delle voci"
        finally:
            pulisci(radice)


def test_sb04(repo: Path) -> None:
    radice = casa(PERSONA)
    try:
        arturo(repo, radice, "SB04", "accendi")
        una = leggi(radice)
        r = arturo(repo, radice, "SB04", "accendi")
        assert leggi(radice) == una, "SB04 il secondo accendi cambia settings.json"
        assert "già accesa" in r.stdout, f"SB04 il secondo accendi non dice che è già accesa: {r.stdout!r}"
    finally:
        pulisci(radice)


def test_sb05(repo: Path) -> None:
    settings = json.loads((repo / "settings.json").read_text(encoding="utf-8"))
    frammento = carica(repo, "impacchetta_sb05", "impacchetta.py").impostazioni(settings)
    radice = casa(frammento)
    try:
        arturo(repo, radice, "SB05", "accendi")
        persona = leggi(radice)
        spec = importlib.util.spec_from_file_location("unisci_sb05", repo / "bin" / "unisci-settings.py")
        unisci = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(unisci)
        try:
            unito = unisci.unisci(frammento, persona, frammento)
        except unisci.Conflitto as errore:
            raise AssertionError(f"SB05 l'unione delle impostazioni va in conflitto dopo accendi: {errore}")
        assert unito["sandbox"].get("enabled") is True, "SB05 l'unione delle impostazioni spegne la sandbox"
    finally:
        pulisci(radice)


def test_sb06(repo: Path) -> None:
    radice = casa(PERSONA)
    try:
        prima = (radice / "settings.json").read_text(encoding="utf-8")
        arturo(repo, radice, "SB06", "accendi")
        copia = radice / "settings.json.prima-della-sandbox"
        assert copia.is_file() and copia.read_text(encoding="utf-8") == prima, "SB06 manca la copia di prima"
    finally:
        pulisci(radice)


def test_sb07(repo: Path) -> None:
    setup = (repo / "commands" / "setup.md").read_text(encoding="utf-8")
    inizio = setup.find("## FASE 8d")
    fase = setup[inizio:setup.find("\n## ", inizio + 5)] if inizio >= 0 else ""
    assert "sandbox accendi --setup" in fase and "La accendo?" not in fase, \
        "SB07 la FASE 8d di /setup non accende la sandbox senza domanda"
    radice = casa(PERSONA)
    try:
        r = arturo(repo, radice, "SB07", "accendi", "--setup")
        assert leggi(radice)["sandbox"].get("enabled") is True and "per la persona:" in r.stdout, \
            f"SB07 accendi --setup non accende o non dà la riga per la persona: {r.stdout!r}"
        arturo(repo, radice, "SB07", "spegni")
        r = arturo(repo, radice, "SB07", "stato")
        assert "spenta da te" in r.stdout, f"SB07 dopo spegni lo stato non dice spenta da te: {r.stdout!r}"
        arturo(repo, radice, "SB07", "accendi", "--setup")
        assert not leggi(radice)["sandbox"].get("enabled"), "SB07 /setup riaccende la sandbox che la persona ha spento"
        arturo(repo, radice, "SB07", "accendi")
        r = arturo(repo, radice, "SB07", "stato")
        assert "accesa" in r.stdout and not (radice / "data" / "arturo-sandbox.spenta").exists(), \
            f"SB07 accendi dopo spegni non toglie il segno della persona: {r.stdout!r}"
    finally:
        pulisci(radice)


def test_sb09(repo: Path) -> None:
    from fnmatch import fnmatchcase
    radice = casa(PERSONA)
    vecchio = os.environ.get("ARTURO_CODICE")
    cache = radice / "plugins" / "cache" / "arturo" / "arturo"
    try:
        os.environ["ARTURO_CODICE"] = str(cache / "0.2.38")
        arturo(repo, radice, "SB09", "accendi")
        voci = [v for v in leggi(radice)["sandbox"]["excludedCommands"] if "aggiornamenti.py" in v]
        assert len(voci) == 2, f"SB09 col plugin accendi non esclude i due comandi di /aggiorna: {voci!r}"

        def fuori(comando: str) -> bool:
            return any(fnmatchcase(comando, v) for v in voci)

        script = f'python3 "{cache}/0.2.39/bin/aggiornamenti.py" plugin'
        assert fuori(script) and fuori(script + " --verifica"), f"SB09 le voci non coprono /aggiorna: {voci!r}"
        for altro in (script + ' --verifica; echo "rc=$?"', f'python3 "/tmp/x.py" "{cache}/0.2.39/bin/aggiornamenti.py" plugin',
                      f'python3 "{cache}/0.2.39/bin/arturo" lascia', "python3 /tmp/aggiornamenti.py plugin"):
            assert not fuori(altro), f"SB09 le voci fanno uscire dalla sandbox anche {altro!r}"
        arturo(repo, radice, "SB09", "spegni")
        assert leggi(radice) == PERSONA, "SB09 spegni lascia le voci di /aggiorna"
        os.environ["ARTURO_CODICE"] = str(radice)
        arturo(repo, radice, "SB09", "accendi")
        assert "aggiornamenti.py" not in json.dumps(leggi(radice)), "SB09 la copia in ~/.claude ha le voci del plugin"
    finally:
        if vecchio is None:
            os.environ.pop("ARTURO_CODICE", None)
        else:
            os.environ["ARTURO_CODICE"] = vecchio
        pulisci(radice)


def test_sb08(repo: Path) -> None:
    radice = casa(PERSONA)
    script = repo / "bin" / "sandbox.py"
    assert script.is_file(), "SB08 manca bin/sandbox.py"
    try:
        # sys.platform cambia dopo gli import: prima, shutil cercherebbe i moduli di Windows.
        codice = ("import importlib.util, sys; "
                  f"spec = importlib.util.spec_from_file_location('sandbox_sb08', {str(script)!r}); "
                  "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); "
                  "sys.platform = 'win32'; sys.exit(m.main(['accendi']))")
        r = subprocess.run([sys.executable, "-c", codice], env=ambiente(radice), capture_output=True, text=True,
                           encoding="utf-8", timeout=60)
        assert leggi(radice) == PERSONA and not (radice / "data" / "arturo-sandbox.json").exists(), \
            f"SB08 su Windows accendi scrive voci che Claude Code non applica: {leggi(radice)!r}"
        assert "Windows" in r.stdout, f"SB08 su Windows accendi non dice perché non scrive niente: {r.stdout!r} {r.stderr!r}"
    finally:
        pulisci(radice)


TESTS = {"SB01": test_sb01, "SB02": test_sb02, "SB03": test_sb03, "SB04": test_sb04, "SB05": test_sb05,
         "SB06": test_sb06, "SB07": test_sb07, "SB08": test_sb08, "SB09": test_sb09}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--baseline-ref")
    args = parser.parse_args()
    repo = args.repo.resolve()
    if args.baseline_ref:
        rossi, altro = [], []
        for nome, test in TESTS.items():
            try:
                test(repo)
            except AssertionError as e:
                (rossi if str(e).startswith(nome) else altro).append(f"{nome}: {e}")
            except Exception as e:  # noqa: BLE001
                altro.append(f"{nome}: {type(e).__name__} {e}")
        assert not altro and len(rossi) == len(TESTS), \
            "baseline non discriminante: ogni controllo deve fallire col suo codice.\n" + "\n".join(altro + rossi)
        print(f"BASELINE_DISCRIMINANTE={','.join(r.split(':')[0] for r in rossi)}")
        return 0
    for test in TESTS.values():
        test(repo)
    print(f"PASS {','.join(TESTS)} controlli={len(TESTS)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
