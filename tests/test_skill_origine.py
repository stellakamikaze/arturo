#!/usr/bin/env python3
"""UP01-UP07: bin/skill-origine.py tiene diagram-design e anatomy agganciate alla loro origine (2/12/2026, #4684).

Lavora su due repository finti che fanno da origine (uno con la skill in una sottocartella, come
cathrynlavery/diagram-design, uno con la skill alla radice, come wheresryan22/anatomy) e su una radice finta di
Arturo con skills/<nome>/ORIGINE.

UP01 origine e ORIGINE pari: controlla tace.
UP02 un commit nuovo sull'origine: controlla stampa la riga SKILL ORIGINE con nome e commit nuovo.
UP03 porta: copia la skill dell'origine, lascia fuori i file esclusi, porta LICENSE accanto, toglie i file
     che l'origine non ha più e riscrive ORIGINE con lo sha intero. Mette la description corta di Arturo al
     posto di quella dell'origine, o la aggiunge se manca. Dopo, controlla tace.
UP04 origine che non risponde: controlla esce 0 e non stampa la riga.
UP05 un uso sbagliato esce 2: un nome che non è delle due skill, --commit con uno sha corto.
UP06 il repository: le due skill hanno LICENSE MIT con l'autore, ORIGINE col commit intero, nessun file escluso,
     e il metodo le chiede senza "se è installata".
UP07 l'audit non avvisa sul peso di una SKILL.md copiata così com'è (ORIGINE con la riga "percorso", come anatomy
     e diagram-design): non la scrive Arturo (rilievo n. 56). Avvisa ancora su una skill sua e su una adattata
     (ORIGINE senza "percorso", come humanizer).

--avvelena fa girare una copia dello script dove controlla non confronta i commit: UP01 deve diventare
rosso, perché la riga compare anche con origine e Arturo pari. Esce 0 se il veleno attacca.
"""
from __future__ import annotations

import argparse
import fnmatch
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

GIT_ENV = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "t",
           "GIT_AUTHOR_EMAIL": "t@esempio.org", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@esempio.org"}
LICENZA = "MIT License\n\nCopyright (c) 2026 Autore\n"


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True,
                          env=dict(os.environ, **GIT_ENV)).stdout.strip()


class Scena:
    def __init__(self, radice: Path) -> None:
        self.radice = radice
        self.arturo = radice / "arturo"
        # diagram-design: la skill sta in skills/diagram-design, LICENSE alla radice dell'origine.
        self.dd = radice / "dd"
        self.pubblica(self.dd, {"LICENSE": LICENZA, "README.md": "repo\n",
                                "skills/diagram-design/SKILL.md": "---\nname: diagram-design\n---\nv1\n",
                                "skills/diagram-design/references/vecchio.md": "vecchio\n"})
        # anatomy: la skill è la radice; tests/ e le pagine generate degli esempi restano fuori.
        self.an = radice / "an"
        self.pubblica(self.an, {"LICENSE": LICENZA, "SKILL.md": "---\nname: anatomy\n---\nv1\n",
                                "kit/iso.mjs": "export {};\n", "tests/prova.mjs": "x\n",
                                "examples/dial/build.mjs": "b\n", "examples/dial/dial.html": "<p>\n"})
        for nome, origine in (("diagram-design", self.dd), ("anatomy", self.an)):
            skill = self.arturo / "skills" / nome
            skill.mkdir(parents=True)
            commit = git(origine, "rev-parse", "HEAD")
            (skill / "ORIGINE").write_text(f"repository {origine}\ncommit {commit}\n", encoding="utf-8")

    def pubblica(self, origine: Path, file: dict, togli: tuple = ()) -> str:
        if not (origine / ".git").exists():
            origine.mkdir()
            git(origine, "init", "-q", "-b", "main")
        for rel, testo in file.items():
            (origine / rel).parent.mkdir(parents=True, exist_ok=True)
            (origine / rel).write_text(testo, encoding="utf-8")
        for rel in togli:
            (origine / rel).unlink()
        git(origine, "add", "-A")
        git(origine, "commit", "-q", "-m", "skill")
        return git(origine, "rev-parse", "HEAD")

    def lancia(self, script: Path, *args: str, offline: bool = False) -> subprocess.CompletedProcess:
        dd = str(self.radice / "non-esiste") if offline else str(self.dd)
        an = str(self.radice / "non-esiste") if offline else str(self.an)
        env = dict(os.environ, **GIT_ENV, SKILL_ORIGINE_URL_DIAGRAM_DESIGN=dd, SKILL_ORIGINE_URL_ANATOMY=an,
                   ARTURO_REPO_SKILL=str(self.arturo))
        return subprocess.run([sys.executable, "-B", str(script), *args], capture_output=True, text=True,
                              encoding="utf-8", env=env, timeout=120)


def up01(s: Scena, script: Path, repo: Path) -> None:
    p = s.lancia(script, "controlla")
    assert p.returncode == 0 and "SKILL ORIGINE" not in p.stdout, f"UP01 con origine e Arturo pari la riga compare: {p.stdout!r}"


def up02(s: Scena, script: Path, repo: Path) -> None:
    nuovo = s.pubblica(s.an, {"SKILL.md": "---\nname: anatomy\n---\nv2\n"})
    p = s.lancia(script, "controlla")
    assert p.returncode == 0 and "SKILL ORIGINE:" in p.stdout and nuovo[:7] in p.stdout and "porta anatomy" in p.stdout, \
        f"UP02 un commit nuovo non si vede: {p.stdout!r} {p.stderr!r}"
    assert "diagram-design" not in p.stdout, f"UP02 diagram-design, pari, compare lo stesso: {p.stdout!r}"


def up03(s: Scena, script: Path, repo: Path) -> None:
    nuovo_dd = s.pubblica(s.dd, {"skills/diagram-design/SKILL.md": "---\nname: diagram-design\n---\nv2\n"},
                          togli=("skills/diagram-design/references/vecchio.md",))
    (s.arturo / "skills" / "diagram-design" / "references").mkdir()
    (s.arturo / "skills" / "diagram-design" / "references" / "vecchio.md").write_text("vecchio\n", encoding="utf-8")
    nuovo_an = s.pubblica(s.an, {"SKILL.md": "---\nname: anatomy\ndescription: Build crafted figures, a very\n"
                                             "  long upstream text.\nlicense: MIT\n---\nv2\n"})
    for nome in ("diagram-design", "anatomy"):
        p = s.lancia(script, "porta", nome)
        assert p.returncode == 0, f"UP03 porta {nome} fallisce: {p.stderr!r}"
    dd, an = s.arturo / "skills" / "diagram-design", s.arturo / "skills" / "anatomy"
    assert (dd / "SKILL.md").read_text(encoding="utf-8").endswith("v2\n") and (dd / "LICENSE").is_file(), \
        "UP03 diagram-design non ha la skill nuova o la licenza accanto"
    assert not (dd / "references" / "vecchio.md").exists(), "UP03 resta un file che l'origine non ha più"
    assert not (dd / "README.md").exists() and not (dd / "skills").exists(), "UP03 entra la radice del repository"
    assert (an / "SKILL.md").read_text(encoding="utf-8").endswith("v2\n") and (an / "LICENSE").is_file() \
        and (an / "kit" / "iso.mjs").is_file() and (an / "examples" / "dial" / "build.mjs").is_file(), \
        "UP03 anatomy non ha i file della skill"
    assert not (an / "tests").exists() and not (an / "examples" / "dial" / "dial.html").exists(), \
        "UP03 entrano i file esclusi (tests, pagine generate)"
    # Fase 6 (9/12/2026): la description dell'origine lascia il posto a quella corta di Arturo, il resto resta.
    for cartella in (dd, an):
        testa = (cartella / "SKILL.md").read_text(encoding="utf-8").split("\n---", 1)[0]
        assert re.search(r'(?m)^description: "Disegna ', testa) and "upstream text" not in testa, \
            f"UP03 la description dell'origine non è sostituita: {testa!r}"
        assert "descrizione di Arturo" in (cartella / "ORIGINE").read_text(encoding="utf-8"), \
            "UP03 ORIGINE non dice che la description è di Arturo"
    assert "license: MIT" in (an / "SKILL.md").read_text(encoding="utf-8"), "UP03 il resto del frontmatter si perde"
    for cartella, commit in ((dd, nuovo_dd), (an, nuovo_an)):
        origine = (cartella / "ORIGINE").read_text(encoding="utf-8")
        assert f"commit {commit}\n" in origine, f"UP03 ORIGINE non segue: {origine!r}"
    assert s.lancia(script, "controlla").stdout == "", "UP03 dopo porta il controllo non tace"


def up04(s: Scena, script: Path, repo: Path) -> None:
    p = s.lancia(script, "controlla", offline=True)
    assert p.returncode == 0 and "SKILL ORIGINE" not in p.stdout, f"UP04 offline: rc={p.returncode} {p.stdout!r}"


def up05(s: Scena, script: Path, repo: Path) -> None:
    commit = git(s.an, "rev-parse", "HEAD")
    for args in (("bogus",), ("porta",), ("porta", "humanizer"), ("controlla", "humanizer"),
                 ("porta", "anatomy", "--commit", commit[:7]), ("porta", "anatomy", "--commit", "non-un-sha")):
        assert s.lancia(script, *args).returncode == 2, f"UP05 uso sbagliato non esce 2: {args}"


def up06(s: Scena, script: Path, repo: Path) -> None:
    testo = (repo / "bin" / "skill-origine.py").read_text(encoding="utf-8")
    origini = {"diagram-design": ("Cathryn Lavery", "cathrynlavery/diagram-design"),
               "anatomy": ("Ryan", "wheresryan22/anatomy")}
    for nome, (autore, fonte) in origini.items():
        skill = repo / "skills" / nome
        licenza = (skill / "LICENSE").read_text(encoding="utf-8")
        assert licenza.startswith("MIT License") and autore in licenza, f"UP06 {nome}: LICENSE non è la MIT di {autore}"
        origine = (skill / "ORIGINE").read_text(encoding="utf-8")
        assert f"repository https://github.com/{fonte}\n" in origine and re.search(r"^commit [0-9a-f]{40}$", origine, re.M), \
            f"UP06 {nome}: ORIGINE non fissa repository e commit intero"
        assert re.search(rf"^name: {re.escape(nome)}$", (skill / "SKILL.md").read_text(encoding="utf-8"), re.M), \
            f"UP06 {nome}: SKILL.md non si chiama {nome}"
        assert f"https://github.com/{fonte}" in testo, f"UP06 {nome}: bin/skill-origine.py non conosce l'origine"
        for riga in re.findall(r"^fuori (.+)$", origine, re.M):
            dentro = [p.relative_to(skill).as_posix() for p in skill.rglob("*") if p.is_file()]
            presi = [d for d in dentro if fnmatch.fnmatch(d, riga)]
            assert not presi, f"UP06 {nome}: file esclusi da ORIGINE ma presenti: {presi[:3]}"
    metodo = (repo / "shared" / "metodo-casi.md").read_text(encoding="utf-8")
    assert "`diagram-design`" in metodo and "`anatomy`" in metodo and "se è installata" not in metodo, \
        "UP06 il metodo non chiede le due skill a chi ha Arturo"
    for lettore in ("shared/regole-interfaccia.md", "agents/ui-ux-consultant.md", "docs/come-e-fatto.md"):
        corpo = (repo / lettore).read_text(encoding="utf-8")
        assert "diagram-design" in corpo and "anatomy" in corpo, f"UP06 {lettore} non cita le due skill"


def up07(s: Scena, script: Path, repo: Path) -> None:
    codice, home = s.radice / "codice", s.radice / "home"
    (codice / "skills" / "system-audit").mkdir(parents=True)
    shutil.copy2(repo / "skills" / "system-audit" / "audit.sh", codice / "skills" / "system-audit" / "audit.sh")
    corpo = "---\nname: x\n---\n" + "parola " * 5000
    origini = {"copiata": "repository https://github.com/esempio/copiata\ncommit " + "a" * 40 + "\npercorso .\n",
               "adattata": "repository https://github.com/esempio/adattata\ncommit " + "b" * 40 + "\nversione 1\n",
               "mia": None}
    for nome, origine in origini.items():
        (codice / "skills" / nome).mkdir()
        (codice / "skills" / nome / "SKILL.md").write_text(corpo, encoding="utf-8")
        if origine:
            (codice / "skills" / nome / "ORIGINE").write_text(origine, encoding="utf-8")
    (home / ".claude").mkdir(parents=True)
    r = subprocess.run([shutil.which("bash") or "bash", str(codice / "skills" / "system-audit" / "audit.sh")],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180,
                       env=dict(os.environ, HOME=str(home), USERPROFILE=str(home)))
    pesi = sorted(re.findall(r"skills/([\w-]+)/SKILL\.md pesa", r.stdout + r.stderr))
    assert pesi == ["adattata", "mia"], f"UP07 l'audit avvisa sul peso di {pesi}, attese adattata e mia"


TESTS = {"UP01": up01, "UP02": up02, "UP03": up03, "UP04": up04, "UP05": up05, "UP06": up06, "UP07": up07}


def prova(script: Path, repo: Path) -> list[str]:
    rossi = []
    for codice, test in TESTS.items():
        radice = Path(tempfile.mkdtemp(prefix="banco-skill-origine."))
        try:
            test(Scena(radice), script, repo)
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
    script = repo / "bin" / "skill-origine.py"
    if a.avvelena:
        copia = Path(tempfile.mkdtemp(prefix="veleno-skill-origine.")) / "skill-origine.py"
        testo = script.read_text(encoding="utf-8")
        avvelenato = testo.replace("        if not pari(fissato, commit):\n", "        if True:\n")
        assert avvelenato != testo, "veleno non applicato: il confronto in controlla è cambiato"
        copia.write_text(avvelenato, encoding="utf-8")
        rossi = prova(copia, repo)
        assert any(r.startswith("UP01") for r in rossi), f"il veleno non attacca UP01: {rossi}"
        print("VELENO UP01 ROSSO: con il confronto tolto la riga compare anche a origine pari")
        return 0
    rossi = prova(script, repo)
    for r in rossi:
        print("ROSSO", r)
    print(f"skill origine: {len(TESTS) - len(rossi)}/{len(TESTS)} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
