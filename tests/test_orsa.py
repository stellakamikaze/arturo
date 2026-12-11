#!/usr/bin/env python3
"""OR01-OR08: arturo orsa mostra in una pagina quello che è della persona (11/12/2026, #5620).

Ogni caso gira in una config finta (HOME e CLAUDE_CONFIG_DIR in una cartella temporanea), col codice del repository
come farebbe il plugin. OR07 copia il codice dentro la config, come fa il clone.

OR01 config vuota: esce 0, ogni parte dice come cominciare e nessuna dice "Non riesco a leggere".
OR02 CLAUDE.md: escono i titoli, non quelli nei blocchi di codice e mai il testo, né nella pagina né nel JSON.
OR03 voce, aggiunte e nome: personale/humanizer.md conta le righe, gli altri file escono per nome.
OR04 skill: quella con lo stesso nome di una di Arturo lo dice, le skill di Arturo non escono.
OR05 automazioni: creata, accettata e senza risposta; una col file tolto a mano non è più attiva, una rifiutata tace.
OR06 una parte rotta (settings.json illeggibile) dice il motivo e le altre restano.
OR07 col clone sono della persona solo le skill che il ramo di Arturo non ha; senza ramo lo dice.
OR08 todo contati per chi agisce; con una fonte esterna il comando non la chiama; un argomento sbagliato esce 2;
     bin/arturo ha il comando.

--avvelena fa girare due copie rotte: una pubblica le righe di CLAUDE.md al posto dei titoli (OR02 rosso), una
senza il riparo per la parte rotta (OR06 rosso). Esce 0 se i veleni attaccano.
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

PRIVATO = "codice cliente 4471"


class Scena:
    def __init__(self, radice: Path, script: Path) -> None:
        self.script = script
        self.home = radice / "home"
        self.config = self.home / ".claude"
        self.config.mkdir(parents=True)

    def scrivi(self, rel: str, testo: str) -> Path:
        f = self.config / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(testo, encoding="utf-8")
        return f

    def ambiente(self) -> dict:
        env = {k: v for k, v in os.environ.items() if not k.startswith(("ARTURO_", "GIT_", "CLAUDE"))}
        env.update(HOME=str(self.home), USERPROFILE=str(self.home), CLAUDE_CONFIG_DIR=str(self.config),
                   PYTHONIOENCODING="utf-8")
        return env

    def lancia(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-B", str(self.script), *args], capture_output=True, text=True,
                              encoding="utf-8", env=self.ambiente(), cwd=str(self.home), timeout=60)

    def pagina(self, codice: str) -> str:
        r = self.lancia()
        assert r.returncode == 0, f"{codice} esce {r.returncode}: {r.stderr[-300:]}"
        # La pagina va a capo a 78 colonne: i controlli guardano il testo, non dove va a capo.
        return " ".join(r.stdout.split())

    def dati(self, codice: str) -> dict:
        r = self.lancia("--json")
        assert r.returncode == 0, f"{codice} --json esce {r.returncode}: {r.stderr[-300:]}"
        return json.loads(r.stdout)


def or01(s: Scena, repo: Path) -> None:
    p = s.pagina("OR01")
    for parola in ("/setup", "/voce", "/creaskill", "/fine", "Nessuno aperto"):
        assert parola in p, f"OR01 manca {parola}: {p}"
    assert "Non riesco" not in p, f"OR01 una parte non si legge: {p}"


def or02(s: Scena, repo: Path) -> None:
    s.scrivi("CLAUDE.md", f"# Istruzioni\n\n## Chi sono\n{PRIVATO}\n```\n## finto\n```\n## Come scrivo\nfrasi corte\n")
    d = s.dati("OR02")
    assert d["regole"].get("titoli") == ["Chi sono", "Come scrivo"], f"OR02 titoli: {d['regole']}"
    p = s.pagina("OR02")
    assert "Chi sono, Come scrivo" in p and "Come scrivo\" sta nel tuo CLAUDE.md" in p, f"OR02 pagina: {p}"
    assert PRIVATO not in p and PRIVATO not in json.dumps(d), "OR02 il testo di CLAUDE.md esce"


def or03(s: Scena, repo: Path) -> None:
    s.scrivi("personale/humanizer.md", "uno\ndue\n")
    s.scrivi("personale/inizio.md", "la mia tabella\n")
    s.scrivi("personale/nome.txt", "Bice\n")
    p = s.pagina("OR03")
    assert "personale/humanizer.md: 2 righe" in p, f"OR03 voce: {p}"
    assert "inizio.md, nome.txt" in p and "Mi chiami Bice" in p, f"OR03 aggiunte: {p}"
    assert "la mia tabella" not in p, "OR03 il testo di un'aggiunta esce"


def or04(s: Scena, repo: Path) -> None:
    for nome in ("preventivo", "todo"):
        s.scrivi(f"skills/{nome}/SKILL.md", f"---\nname: {nome}\n---\n")
    voci = {v["nome"]: v for v in s.dati("OR04")["skill"].get("voci", [])}
    assert sorted(voci) == ["preventivo", "todo"], f"OR04 skill: {voci}"
    assert voci["todo"]["al_posto_di_arturo"] and not voci["preventivo"]["al_posto_di_arturo"], f"OR04: {voci}"


def or05(s: Scena, repo: Path) -> None:
    viva = s.scrivi("skills/report/SKILL.md", "---\nname: report\n---\n").parent
    s.scrivi("data/scoperta/proposte.json", json.dumps({
        "a1": {"stato": "accettata", "creata": str(viva), "descrizione": "il report del lunedì"},
        "a2": {"stato": "accettata", "creata": str(s.config / "skills" / "tolta"), "descrizione": "tolta a mano"},
        "a3": {"stato": "accettata", "descrizione": "da fare"},
        "a4": {"stato": "proposta", "descrizione": "nuova"},
        "a5": {"stato": "rifiutata", "descrizione": "mai più"}}))
    d = s.dati("OR05")["automazioni"]
    assert {k: [v["id"] for v in d[k]] for k in d} == {"attive": ["a1"], "accettate": ["a3"],
                                                      "senza_risposta": ["a4"]}, f"OR05: {d}"
    p = s.pagina("OR05")
    assert "a1: il report del lunedì" in p and "tolta a mano" not in p and "mai più" not in p, f"OR05 pagina: {p}"


def or06(s: Scena, repo: Path) -> None:
    s.scrivi("settings.json", "{rotto")
    s.scrivi("skills/preventivo/SKILL.md", "---\nname: preventivo\n---\n")
    p = s.pagina("OR06")
    assert "Non riesco a leggere questa parte" in p and "settings.json" in p, f"OR06 il motivo manca: {p}"
    assert "1: preventivo" in p, f"OR06 le altre parti non ci sono: {p}"


def or07(s: Scena, repo: Path) -> None:
    for cartella in ("bin", "hooks", "scripts"):
        shutil.copytree(str(repo / cartella), str(s.config / cartella), ignore=shutil.ignore_patterns("__pycache__"))
    s.script = s.config / "bin" / "orsa.py"
    s.scrivi("skills/arturo-sua/SKILL.md", "---\nname: arturo-sua\n---\n")
    s.scrivi("commands/inizio.md", "---\ndescription: x\n---\n")
    p = s.pagina("OR07")
    assert "Non riesco a leggere questa parte" in p, f"OR07 senza il ramo di Arturo non lo dice: {p}"

    def git(*args: str) -> None:
        subprocess.run(["git", "-C", str(s.config), "-c", "user.name=x", "-c", "user.email=x@example.com", "-c",
                        "commit.gpgsign=false", *args], check=True, capture_output=True, env=s.ambiente())
    git("init", "-q")
    git("add", "skills", "commands")
    git("commit", "-q", "--no-verify", "-m", "arturo")
    git("update-ref", "refs/remotes/origin/main", "HEAD")
    s.scrivi("skills/arturo/SKILL.md", "---\nname: arturo\n---\n")
    s.scrivi("skills/mia/SKILL.md", "---\nname: mia\n---\n")
    nomi = [v["nome"] for v in s.dati("OR07")["skill"].get("voci", [])]
    assert nomi == ["arturo", "mia"], f"OR07 skill della persona nel clone: {nomi}"


def or08(s: Scena, repo: Path) -> None:
    for titolo, chi in (("spedire il preventivo", "tu"), ("rileggere la bozza", "io"), ("scegliere il logo", "decidi")):
        r = subprocess.run([sys.executable, "-B", str(repo / "bin" / "arturo"), "todo", "aggiungi", titolo, "--chi", chi,
                            "--progetto", "studio"], capture_output=True, text=True, encoding="utf-8", env=s.ambiente())
        assert r.returncode == 0, f"OR08 aggiungi: {r.stderr}"
    p = s.pagina("OR08")
    assert "3 aperti: 1 da fare tu, 1 da decidere tu, 1 di Claude" in p, f"OR08 todo: {p}"
    segno = s.home / "chiamata"
    fonte = s.home / "fonte.py"
    fonte.write_text(f"open({str(segno)!r}, 'w').close()\n", encoding="utf-8")
    s.scrivi("arturo/fonte-task.local", f"comando = python3 {fonte.as_posix()}\n")
    p = s.pagina("OR08")
    assert "Stanno nel tuo strumento" in p and not segno.exists(), f"OR08 fonte esterna: {p}"
    assert s.lancia("boh").returncode == 2, "OR08 un argomento sbagliato non esce 2"
    r = subprocess.run([sys.executable, "-B", str(repo / "bin" / "arturo"), "orsa", "--json"], capture_output=True,
                       text=True, encoding="utf-8", env=s.ambiente())
    assert r.returncode == 0 and json.loads(r.stdout)["versione"] == 1, f"OR08 bin/arturo orsa: {r.stderr}"


TESTS = {"OR01": or01, "OR02": or02, "OR03": or03, "OR04": or04, "OR05": or05, "OR06": or06, "OR07": or07, "OR08": or08}

# caso che deve diventare rosso -> (testo di bin/orsa.py, testo avvelenato)
VELENI = {
    "OR02": ("    return trovati[2] or trovati[1]\n", "    return testo.splitlines()\n"),
    "OR06": ("        except Exception as e:  # noqa: BLE001 - una parte", "        except KeyError as e:  # una parte"),
}


def prova(script: Path, repo: Path, casi=None) -> list:
    rossi = []
    for codice, test in TESTS.items():
        if casi and codice not in casi:
            continue
        radice = Path(tempfile.mkdtemp(prefix="banco-orsa."))
        try:
            test(Scena(radice, script), repo)
        except Exception as e:  # noqa: BLE001
            rossi.append(str(e) if str(e).startswith(codice) else f"{codice} {type(e).__name__}: {e}")
        finally:
            shutil.rmtree(str(radice), ignore_errors=True)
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
    if a.avvelena:
        for codice, (vero, rotto) in VELENI.items():
            finta = Path(tempfile.mkdtemp(prefix="veleno-orsa."))
            try:
                for cartella in ("bin", "hooks", "scripts"):
                    shutil.copytree(str(repo / cartella), str(finta / cartella))
                script = finta / "bin" / "orsa.py"
                testo = script.read_text(encoding="utf-8")
                assert testo.count(vero) == 1, f"veleno {codice} non applicato: bin/orsa.py è cambiato"
                script.write_text(testo.replace(vero, rotto), encoding="utf-8")
                rossi = prova(script, repo, {codice})
            finally:
                shutil.rmtree(str(finta), ignore_errors=True)
            assert rossi, f"il veleno non attacca {codice}"
            print(f"VELENO {codice} ROSSO")
        return 0
    rossi = prova(repo / "bin" / "orsa.py", repo)
    for r in rossi:
        print("ROSSO", r)
    print(f"orsa: {len(TESTS) - len(rossi)}/{len(TESTS)} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
