#!/usr/bin/env python3
"""PR01-PR09: arturo profili avvisa quando una config di Claude Code usa file di un'altra config (2/12/2026, #7120).

Ogni caso costruisce una HOME finta con la config predefinita (~/.claude, con projects/ e settings.json, e
~/.claude.json nella home come la crea Claude Code) e una seconda config "azienda" puntata da CLAUDE_CONFIG_DIR.

PR01 config pulita: controlla esce 0 e dice che non ci sono collegamenti, riga tace.
PR02 il caso vero: CLAUDE.md e personale/ dell'azienda portano alla config personale. riga esce e nomina il
     collegamento, controlla esce 1 e li elenca tutti e due nel JSON.
PR03 un collegamento verso un repository dove si sviluppa una skill: niente riga, controlla lo elenca fra quelli
     che portano fuori e esce 0. Anche un file della home stessa non conta come config (~/.claude.json sta lì).
PR04 un percorso in arturo/collegamenti-ammessi.txt, scritto con ~, toglie l'avviso.
PR05 un collegamento in fondo a skills/ e uno su data/ intera: tutti e due trovati, data/memory non due volte.
PR06 controlla con argomenti sbagliati esce 2.
PR07 il repository: session-start.sh chiama profili.py riga e bin/arturo ha il comando profili.
PR08 (25/12/2026, #7821) la vecchia CLAUDE_CONFIG_DIR rimasta dopo il passaggio a ~/.claude: riga dice quale
     cartella è in uso e dove sta la variabile (file di avvio del terminale o env dei settings), senza il testo
     della riga, e una volta sola. Una sessione senza persona non consuma la volta.
PR09 la stessa riga tace con un profilo, senza Arturo in ~/.claude, e se la variabile indica ~/.claude.

--avvelena fa girare una copia dello script dove nessuna cartella è riconosciuta come config: PR02 deve
diventare rosso. Esce 0 se il veleno attacca.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from salti_windows import SaltoWindows, dichiara, link  # noqa: E402


class Scena:
    def __init__(self, radice: Path, script: Path) -> None:
        self.script = script
        self.home = radice / "home"
        self.personale = self.home / ".claude"
        self.azienda = self.home / ".claude-azienda"
        for config in (self.personale, self.azienda):
            (config / "projects").mkdir(parents=True)
            (config / "personale").mkdir()
            (config / "skills").mkdir()
            (config / "data" / "memory").mkdir(parents=True)
            (config / "settings.json").write_text("{}\n", encoding="utf-8")
            (config / "CLAUDE.md").write_text("# istruzioni\n", encoding="utf-8")
        (self.personale / "personale" / "diario.md").write_text("privato\n", encoding="utf-8")
        (self.azienda / ".claude.json").write_text("{}\n", encoding="utf-8")
        (self.home / ".claude.json").write_text("{}\n", encoding="utf-8")

    def lancia(self, *args: str, **altre: str) -> subprocess.CompletedProcess:
        env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CONFIG_DIR", "CLAUDE_CODE_ENTRYPOINT")}
        env.update(HOME=str(self.home), USERPROFILE=str(self.home), CLAUDE_CONFIG_DIR=str(self.azienda),
                   PYTHONIOENCODING="utf-8")
        env.update(altre)
        return subprocess.run([sys.executable, "-B", str(self.script), *args], capture_output=True, text=True,
                              encoding="utf-8", env=env, timeout=60)

    def collega(self, rel: str, bersaglio: Path) -> None:
        nuovo = self.azienda / rel
        if nuovo.is_dir() and not nuovo.is_symlink():
            shutil.rmtree(nuovo)
        elif nuovo.exists():
            nuovo.unlink()
        nuovo.parent.mkdir(parents=True, exist_ok=True)
        link(nuovo, bersaglio, cartella=bersaglio.is_dir())


def pr01(s: Scena, repo: Path) -> None:
    r = s.lancia("controlla")
    assert r.returncode == 0 and "Nessun collegamento" in r.stdout, f"PR01 config pulita: {r.returncode} {r.stdout!r}"
    r = s.lancia("riga")
    assert r.returncode == 0 and not r.stdout.strip(), f"PR01 riga su config pulita: {r.stdout!r}"


def pr02(s: Scena, repo: Path) -> None:
    s.collega("CLAUDE.md", s.personale / "CLAUDE.md")
    s.collega("personale", s.personale / "personale")
    r = s.lancia("riga")
    assert r.returncode == 0 and r.stdout.startswith("PROFILI:") and "CLAUDE.md" in r.stdout \
        and "altri 1" in r.stdout, f"PR02 riga: {r.stdout!r} {r.stderr[-300:]}"
    r = s.lancia("controlla", "--json")
    assert r.returncode == 1, f"PR02 controlla deve uscire 1: {r.returncode} {r.stdout!r}"
    esito = json.loads(r.stdout)
    percorsi = sorted(v["percorso"] for v in esito["altre_config"])
    assert percorsi == ["CLAUDE.md", "personale"], f"PR02 elenco: {percorsi}"
    assert all(os.path.samefile(v["config"], s.personale) for v in esito["altre_config"]), f"PR02 config: {esito}"


def pr03(s: Scena, repo: Path) -> None:
    sviluppo = s.home / "src" / "mia-skill"
    sviluppo.mkdir(parents=True)
    (sviluppo / "SKILL.md").write_text("---\nname: mia\n---\n", encoding="utf-8")
    s.collega("skills/mia-skill", sviluppo)
    (s.home / "note.md").write_text("note\n", encoding="utf-8")
    s.collega("commands/note.md", s.home / "note.md")
    r = s.lancia("riga")
    assert not r.stdout.strip(), f"PR03 un repository di sviluppo non è un'altra config: {r.stdout!r}"
    r = s.lancia("controlla", "--json")
    esito = json.loads(r.stdout)
    assert r.returncode == 0 and not esito["altre_config"], f"PR03 controlla: {r.returncode} {esito}"
    assert sorted(v["percorso"] for v in esito["fuori"]) == ["commands/note.md", "skills/mia-skill"], \
        f"PR03 fuori: {esito['fuori']}"


def pr04(s: Scena, repo: Path) -> None:
    s.collega("CLAUDE.md", s.personale / "CLAUDE.md")
    (s.azienda / "arturo").mkdir()
    (s.azienda / "arturo" / "collegamenti-ammessi.txt").write_text(
        "# stesso committente\n~/.claude/CLAUDE.md\n", encoding="utf-8")
    r = s.lancia("riga")
    assert not r.stdout.strip(), f"PR04 il percorso ammesso dà ancora la riga: {r.stdout!r}"
    r = s.lancia("controlla")
    assert r.returncode == 0, f"PR04 controlla: {r.returncode} {r.stdout!r}"


def pr05(s: Scena, repo: Path) -> None:
    (s.personale / "skills" / "posta").mkdir()
    s.collega("skills/lavoro/sotto/posta", s.personale / "skills" / "posta")
    s.collega("data", s.personale / "data")
    r = s.lancia("controlla", "--json")
    esito = json.loads(r.stdout)
    percorsi = sorted(v["percorso"] for v in esito["altre_config"])
    assert percorsi == ["data", "skills/lavoro/sotto/posta"], f"PR05 elenco: {percorsi}"


def pr06(s: Scena, repo: Path) -> None:
    for args in ((), ("controlla", "--tutto"), ("boh",)):
        r = s.lancia(*args)
        assert r.returncode == 2, f"PR06 {args} deve uscire 2: {r.returncode}"


def pr07(s: Scena, repo: Path) -> None:
    avvio = (repo / "hooks" / "session-start.sh").read_text(encoding="utf-8")
    assert '"$ARTURO_CODICE/bin/profili.py" riga' in avvio, "PR07 session-start.sh non chiama profili.py riga"
    assert '"profili": ("profili",' in (repo / "bin" / "arturo").read_text(encoding="utf-8"), \
        "PR07 bin/arturo senza il comando profili"


def passata(s: Scena) -> None:
    """Arturo è anche in ~/.claude: la persona ci è passata."""
    (s.personale / "data" / "setup-fatto").write_text("2026-12-24\n", encoding="utf-8")


def pr08(s: Scena, repo: Path) -> None:
    passata(s)
    (s.home / ".zshrc").write_text(
        "# export CLAUDE_CONFIG_DIR=~/.claude-prima\nunset CLAUDE_CONFIG_DIR\nexport CHIAVE=segretissima "
        "CLAUDE_CONFIG_DIR=~/.claude-azienda\n", encoding="utf-8")
    pesce = s.home / ".config" / "fish"
    pesce.mkdir(parents=True)
    (pesce / "config.fish").write_text("set -gx CLAUDE_CONFIG_DIR ~/.claude-azienda\n", encoding="utf-8")
    (s.personale / "settings.json").write_text(
        json.dumps({"env": {"CLAUDE_CONFIG_DIR": str(s.azienda)}}), encoding="utf-8")
    r = s.lancia("riga", CLAUDE_CODE_ENTRYPOINT="sdk-cli")
    assert r.returncode == 0 and not r.stdout.strip(), f"PR08 l'avviso esce dove nessuno lo legge: {r.stdout!r}"
    r = s.lancia("riga")
    assert r.returncode == 0 and r.stdout.startswith("CONFIG VECCHIA:") and "~/.claude-azienda" in r.stdout, \
        f"PR08 la config vecchia resta in uso e l'avvio non lo dice: {r.stdout!r} {r.stderr[-300:]}"
    for posto in ("~/.zshrc alla riga 3", "~/.config/fish/config.fish alla riga 1", "~/.claude/settings.json alla voce env"):
        assert posto in r.stdout, f"PR08 manca dove sta la variabile, {posto}: {r.stdout!r}"
    assert "alla riga 1;" not in r.stdout.split("config.fish")[0] and "alla riga 2" not in r.stdout, \
        f"PR08 un commento o un unset contano come variabile: {r.stdout!r}"
    assert "segretissima" not in r.stdout, f"PR08 l'avviso porta il testo del file: {r.stdout!r}"
    r = s.lancia("riga")
    assert not r.stdout.strip(), f"PR08 l'avviso torna a ogni avvio: {r.stdout!r}"


def pr09(s: Scena, repo: Path) -> None:
    r = s.lancia("riga")
    assert not r.stdout.strip(), f"PR09 senza Arturo in ~/.claude non c'è stato un passaggio: {r.stdout!r}"
    passata(s)
    r = s.lancia("riga", CLAUDE_CONFIG_DIR=str(s.personale))
    assert not r.stdout.strip(), f"PR09 la variabile indica già ~/.claude: {r.stdout!r}"
    (s.azienda / "arturo").mkdir()
    (s.azienda / "arturo" / "profilo.json").write_text('{"committente": "Azienda"}', encoding="utf-8")
    r = s.lancia("riga")
    assert not r.stdout.strip(), f"PR09 due config tenute apposta, con un profilo: {r.stdout!r}"


TESTS = {"PR01": pr01, "PR02": pr02, "PR03": pr03, "PR04": pr04, "PR05": pr05, "PR06": pr06, "PR07": pr07,
         "PR08": pr08, "PR09": pr09}


def prova(script: Path, repo: Path) -> list:
    rossi = []
    for codice, test in TESTS.items():
        radice = Path(tempfile.mkdtemp(prefix="banco-profili."))
        try:
            test(Scena(radice, script), repo)
        except SaltoWindows as e:
            dichiara(codice, e)
        except AssertionError as e:
            rossi.append(str(e))
        finally:
            shutil.rmtree(radice, ignore_errors=True)
    return rossi


def main() -> int:
    for flusso in (sys.stdout, sys.stderr):
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--avvelena", action="store_true")
    a = parser.parse_args()
    repo = a.repo.resolve()
    script = repo / "bin" / "profili.py"
    if a.avvelena:
        # La copia sta in bin/ di una radice finta, accanto a hooks/: profili.py importa radici.py da lì.
        finta = Path(tempfile.mkdtemp(prefix="veleno-profili."))
        try:
            (finta / "bin").mkdir()
            shutil.copytree(repo / "hooks", finta / "hooks")
            testo = script.read_text(encoding="utf-8")
            avvelenato = testo.replace("            return cartella\n", "            return None  # veleno\n")
            assert avvelenato != testo, "veleno non applicato: il ritorno di config_di è cambiato"
            (finta / "bin" / "profili.py").write_text(avvelenato, encoding="utf-8")
            rossi = prova(finta / "bin" / "profili.py", repo)
        finally:
            shutil.rmtree(finta, ignore_errors=True)
        assert any(r.startswith("PR02") for r in rossi), f"il veleno non attacca PR02: {rossi}"
        print("VELENO PR02 ROSSO: senza il riconoscimento delle config il collegamento all'altra config tace")
        return 0
    rossi = prova(script, repo)
    for r in rossi:
        print("ROSSO", r)
    print(f"profili: {len(TESTS) - len(rossi)}/{len(TESTS)} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
