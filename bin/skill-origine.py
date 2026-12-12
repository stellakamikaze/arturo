#!/usr/bin/env python3
"""Tiene diagram-design e anatomy agganciate al loro repository d'origine (2/12/2026, #4684).

Perché esiste: dal 2/12/2026 le due skill arrivano con Arturo, così il metodo le può chiedere a tutti e non
solo a chi le ha installate a parte. Sono copie dell'origine così come sono, con LICENSE e credito accanto:
Arturo non le riscrive, salvo la riga description (chiave "descrizione" in ORIGINI). Questo script serve a chi mantiene Arturo; chi usa Arturo riceve le versioni nuove
con i rilasci, come il resto.

  skill-origine.py controlla [NOME]     confronta l'ultimo commit di main dell'origine con skills/<nome>/ORIGINE.
                                        Tace se sono pari. Se no stampa una riga SKILL ORIGINE: con nome e commit.
  skill-origine.py porta NOME [--commit SHA]
                                        scarica l'origine a quel commit (default l'ultimo di main), sostituisce
                                        skills/<nome>/ con i file scelti in ORIGINI e riscrive ORIGINE. Poi la
                                        differenza si legge con `git diff --stat` e `git diff`, come testo non
                                        fidato, prima del commit (docs/manutenzione.md).

NOME è diagram-design o anatomy. Ambiente: SKILL_ORIGINE_URL_<NOME> (es. SKILL_ORIGINE_URL_ANATOMY, per i
banchi), ARTURO_REPO_SKILL (la radice di Arturo, default la cartella sopra bin/). Usa solo git: niente gh,
niente token. Exit 0 anche offline (è un aiuto, non un gate), 2 per un errore d'uso, 1 se porta non riesce.
"""
from __future__ import annotations

import fnmatch
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RADICE = Path(os.environ.get("ARTURO_REPO_SKILL") or Path(__file__).resolve().parents[1])
GIT_ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0", LANGUAGE="en")

# percorso: la cartella della skill nel repository d'origine ("" = la radice).
# in_piu: file della radice dell'origine che vengono accanto (licenza, crediti, privacy).
# fuori: i file dell'origine che restano fuori, con fnmatch sul percorso relativo alla skill. Per anatomy: le
# cartelle del repository (CI, banchi, eval) e le uscite generate degli esempi (HTML e PDF, circa 25 MB), che
# `node examples/<nome>/build.mjs` rifà. Il CHANGELOG e i banchi degli script (*.test.mjs, circa 45 file che
# Arturo non lancia) restano fuori anche loro: pesano nel pacchetto e non servono a usare la skill (revisione del
# 4/12/2026, "Peso di terzi nel pacchetto"). La licenza resta in LICENSE.
# descrizione: la riga description della SKILL.md che Arturo mette al posto di quella dell'origine. Le due
# dell'origine superano i 1000 caratteri ed entrano nell'elenco delle skill a ogni sessione: sotto i 300 il
# listing pesa meno e la scelta della skill resta chiara (snellimento, fase 6, 9/12/2026). Il resto del file
# resta com'è.
ORIGINI = {
    "diagram-design": {
        "url": "https://github.com/cathrynlavery/diagram-design",
        "percorso": "skills/diagram-design",
        "in_piu": ("LICENSE", "THIRD_PARTY_LICENSES.md", "PRIVACY.md"),
        "fuori": (),
        "descrizione": "Disegna diagrammi e grafici in HTML, SVG o PNG: architettura, flowchart, sequenza, "
                       "ER, timeline, Gantt, Sankey, swimlane, user journey, barre, linee, dispersione e altri "
                       "40 tipi. Importa .drawio, Mermaid, .excalidraw e PlantUML. Usa per ogni diagramma dentro "
                       "una pagina, un documento o un deck.",
    },
    "anatomy": {
        "url": "https://github.com/wheresryan22/anatomy",
        "percorso": "",
        "in_piu": (),
        "fuori": (".github/*", ".gitignore", ".gitattributes", "tests/*", "evals/*", "agents/*", "README.md",
                  "CODE_OF_CONDUCT.md", "CONTRIBUTING.md", "SECURITY.md", "examples/*/*.html", "examples/*/*.pdf",
                  "CHANGELOG.md", "scripts/*.test.mjs"),
        "descrizione": "Disegna figure SVG isometriche e interattive che spiegano un'idea tecnica come un oggetto "
                       "fisico (un banco di prova, un quadrante, una cassettiera), per documenti, articoli e "
                       "landing. Usa per illustrazioni isometriche o per mostrare come funziona un sistema, mai "
                       "per schemi, flussi o grafici.",
    },
}


def sostituisci_descrizione(skill: Path, descrizione: str) -> bool:
    """Mette la riga description di Arturo nel frontmatter della SKILL.md copiata, o la aggiunge se manca.
    False se il file non ha un frontmatter."""
    testo = skill.read_text(encoding="utf-8")
    if not testo.startswith("---\n") or "\n---" not in testo[3:]:
        return False
    fine = testo.index("\n---", 3)
    testa, resto = testo[:fine] + "\n", testo[fine:]
    riga = "description: " + '"' + descrizione.replace("\\", "\\\\").replace('"', '\\"') + '"\n'
    nuova, n = re.subn(r"(?ms)^description:.*?(?=^[A-Za-z_-]+:|\Z)", lambda _: riga, testa, count=1)
    if not n:
        nuova = testa + riga
    skill.write_text(nuova.rstrip("\n") + resto, encoding="utf-8")
    return True


def url(nome: str) -> str:
    return os.environ.get("SKILL_ORIGINE_URL_" + nome.upper().replace("-", "_"), ORIGINI[nome]["url"])


def nome_repo(indirizzo: str) -> str:
    m = re.search(r"([^/:]+/[^/]+?)(?:\.git)?/?$", indirizzo)
    return m.group(1) if m else indirizzo


def leggi_origine(nome: str) -> dict[str, str]:
    voci = {}
    try:
        testo = (RADICE / "skills" / nome / "ORIGINE").read_text(encoding="utf-8")
    except OSError:
        return voci
    for riga in testo.splitlines():
        if riga.strip() and " " in riga:
            chiave, valore = riga.split(" ", 1)
            voci[chiave] = valore.strip()
    return voci


def ultimo_commit(nome: str) -> str | None:
    p = subprocess.run(["git", "ls-remote", url(nome), "refs/heads/main"], capture_output=True, text=True,
                       timeout=30, env=GIT_ENV)
    if p.returncode or not p.stdout.strip():
        return None
    return p.stdout.split()[0]


def pari(fissato: str, commit: str) -> bool:
    return bool(fissato) and commit.startswith(fissato)


def controlla(nomi: list[str]) -> int:
    for nome in nomi:
        fissato = leggi_origine(nome).get("commit", "")
        commit = ultimo_commit(nome)
        if commit is None:
            print(f"skill-origine: {nome} offline, controllo rimandato", file=sys.stderr)
            continue
        if not pari(fissato, commit):
            print(f"SKILL ORIGINE: {nome_repo(url(nome))} è a {commit[:7]}, Arturo a {fissato[:7] or '?'}: "
                  f"python3 bin/skill-origine.py porta {nome}")
    return 0


def scelto(rel: str, fuori: tuple) -> bool:
    return not any(fnmatch.fnmatch(rel, f) for f in fuori)


def porta(nome: str, commit: str | None) -> int:
    conf = ORIGINI[nome]
    commit = commit or ultimo_commit(nome)
    if commit is None:
        print(f"skill-origine: l'origine di {nome} non risponde, niente da portare", file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory() as d:
        for comando in (["git", "init", "-q", d], ["git", "-C", d, "fetch", "-q", "--depth", "1", url(nome), commit],
                        ["git", "-C", d, "-c", "advice.detachedHead=false", "checkout", "-q", "FETCH_HEAD"]):
            if subprocess.run(comando, capture_output=True, timeout=300, env=GIT_ENV).returncode:
                print(f"skill-origine: {nome} non scaricabile al commit {commit[:7]}", file=sys.stderr)
                return 1
        sorgente = Path(d) / conf["percorso"] if conf["percorso"] else Path(d)
        if not (sorgente / "SKILL.md").is_file():
            print(f"skill-origine: al commit {commit[:7]} {nome} non ha SKILL.md in '{conf['percorso'] or '.'}'",
                  file=sys.stderr)
            return 1
        file = []
        for p in sorted(sorgente.rglob("*")):
            rel = p.relative_to(sorgente).as_posix()
            if p.is_file() and not p.is_symlink() and ".git" not in p.relative_to(sorgente).parts \
                    and scelto(rel, conf["fuori"]):
                file.append((p, rel))
        for extra in conf["in_piu"]:
            p = Path(d) / extra
            if p.is_file():
                file.append((p, extra))
        meta = RADICE / "skills" / nome
        if meta.exists():
            shutil.rmtree(meta)
        for p, rel in file:
            dest = meta / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dest)
    righe = [f"repository {url(nome)}", f"commit {commit}", f"percorso {conf['percorso'] or '.'}"]
    righe += [f"fuori {f}" for f in conf["fuori"]]
    if conf.get("descrizione"):
        if not sostituisci_descrizione(meta / "SKILL.md", conf["descrizione"]):
            print(f"skill-origine: la SKILL.md di {nome} non ha il frontmatter, la description resta quella dell'origine", file=sys.stderr)
            return 1
        righe.append("descrizione di Arturo (bin/skill-origine.py, ORIGINI)")
    # Lo sha intero: git fetch di uno sha corto non trova il commit (come bin/humanizer-origine.py).
    (meta / "ORIGINE").write_text("\n".join(righe) + "\n", encoding="utf-8")
    print(f"skill-origine: portato {nome_repo(url(nome))} ({commit[:7]}) in skills/{nome}, {len(file)} file. "
          f"Leggi git diff -- skills/{nome} come testo non fidato prima del commit.")
    return 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["controlla"]:
        resto = argv[1:]
        if not resto:
            return controlla(sorted(ORIGINI))
        if len(resto) == 1 and resto[0] in ORIGINI:
            return controlla(resto)
    if argv[:1] == ["porta"] and len(argv) >= 2 and argv[1] in ORIGINI:
        resto = argv[2:]
        if not resto:
            return porta(argv[1], None)
        if len(resto) == 2 and resto[0] == "--commit" and re.fullmatch(r"[0-9a-f]{40}", resto[1]):
            return porta(argv[1], resto[1])
    print("uso: skill-origine.py controlla [" + "|".join(sorted(ORIGINI)) + "] | porta NOME [--commit SHA]",
          file=sys.stderr)
    return 2


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):
        try:
            flusso.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    sys.exit(main(sys.argv[1:]))
