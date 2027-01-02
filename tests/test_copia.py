#!/usr/bin/env python3
"""CP01-CP12: la copia privata su GitHub per chi ha Arturo come plugin (bin/copia.py, bin/sync_transito.py, #6982).

La casa è finta, gh è uno script e GitHub una cartella: da qui non esce niente. CP01 dall'elenco al primo invio, poi un
/fine: il repository nasce privato, ci arrivano solo memoria, todo, handoff e stato dei progetti, e in ~/.claude non nasce
un .git. CP02 senza il codice dell'elenco, o col codice di un altro nome, niente parte. CP03 una chiave ferma l'accensione
prima che nasca il repository, e dopo ferma il /fine: il valore non esce mai. CP04 un repository nato non privato non
riceve niente. CP05 uno diventato pubblico o interno ferma gli invii e il /fine lo dice; tornato privato, riparte. CP06 con
gh muto non parte niente e il /fine non si ferma; dopo 7 giorni è un blocco. CP07 una HOME tenuta in un altro repository:
la copia va solo nel suo. CP08 un repository che c'è già non si tocca; spenta non invia, riaccesa riprende da lì. CP09 con
~/.claude già repository la copia rifiuta, e --migra senza repository non lascia un .git. CP10 un file oltre i 95 MB resta
fuori, anche se è cresciuto dopo, e il resto parte. CP11 la guida nomina comandi che ci sono, nei commit non c'è l'email
della persona e nell'elenco c'è ogni cartella che esce. CP12 un commit fatto su GitHub non torna sul disco.

--avvelena rompe il codice nel punto sorvegliato: il caso deve diventare rosso.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CHIAVE = "gh" + "p_" + "A1b2C3d4" * 5
EMAIL = "persona@example.com"
ESCONO = {"data/handoffs/libro/HANDOFF_2026-12-20_10-00.md", "data/memory/nota.md", "data/progetti/stati.json", "data/todo/eventi.jsonl"}
HANDOFF = "# Session Handoff\n## Progetto\n- Nome: libro / Branch: main\n\n## Task Pendenti\nNessun task pendente.\n"
RESTANO = ("projects/x/conversazione.jsonl", ".credentials.json", "settings.json", "history.jsonl", "cache/x", "data/logs/x.log",
           "data/memory/.env", "data/memory/secrets/x.md", "data/todo/eventi.jsonl.lock")
GH = r'''#!/bin/bash
# gh finto. BASE/auth: l'uscita di "auth status". BASE/nasce: la visibilità con cui nasce un repository, se non basta --private.
B="@BASE@"
printf '%s\n' "$*" >> "$B/gh.log"
case "$1 $2" in
  "auth status") exit "$(cat "$B/auth")" ;;
  "repo create")
    V=PUBLIC; for a in "$@"; do [ "$a" = --private ] && V=PRIVATE; done
    [ -f "$B/nasce" ] && V="$(cat "$B/nasce")"
    git init -q --bare "$B/github/prova/$3" && printf '%s\n' "$V" > "$B/github/prova/$3.vis"
    echo "https://github.com/prova/$3" ;;
  "repo view")
    [ "$(cat "$B/auth")" = 0 ] || exit 1
    N="${3##*/}"; [ -d "$B/github/prova/$N" ] || exit 1
    cat "$B/github/prova/$N.vis" ;;
  *) exit 1 ;;
esac
'''


class Casa:
    def __init__(self, repo: Path, base: Path):
        self.repo, self.base, self.home = repo, base, base / "casa"
        self.cl = self.home / ".claude"
        for rel in (*ESCONO, *RESTANO):
            self.scrivi(rel, "{}\n" if rel.endswith("json") else HANDOFF if "HANDOFF" in rel else f"finto {rel}\n")
        (base / "github" / "prova").mkdir(parents=True)
        (base / "finti").mkdir()
        (base / "auth").write_text("0\n", encoding="utf-8")
        gh = base / "finti" / "gh"
        gh.write_bytes(GH.replace("@BASE@", base.as_posix()).encode("utf-8"))   # write_text(newline=) vuole Python 3.10
        gh.chmod(0o755)
        config = base / "gitconfig"
        config.write_text(f'[user]\n\tname = Persona\n\temail = {EMAIL}\n[url "{(base / "github").as_uri()}/"]\n'
                          "\tinsteadOf = https://github.com/\n[protocol \"file\"]\n\tallow = always\n", encoding="utf-8")
        self.env = {k: v for k, v in os.environ.items()
                    if not k.startswith(("GIT_", "SYNC_", "ARTURO", "CLAUDE")) and k != "GH_TOKEN"}
        self.env.update(HOME=str(self.home), USERPROFILE=str(self.home), GIT_CONFIG_GLOBAL=str(config),
                        GIT_CONFIG_NOSYSTEM="1", PATH=str(base / "finti") + os.pathsep + os.environ["PATH"],
                        SYNC_TRANSITO_MINUTO="0", ARTURO_TELEMETRIA="0", PYTHONIOENCODING="utf-8")
        self.testo = ""

    def scrivi(self, rel: str, testo: str) -> Path:
        f = self.cl / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(testo.encode("utf-8"))
        return f

    def lancia(self, programma: str, *a: str) -> int:
        p = subprocess.run([sys.executable, "-B", str(self.repo / "bin" / programma), *a], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", env=self.env, cwd=str(self.home), timeout=180)
        self.testo = p.stdout + p.stderr
        assert CHIAVE not in self.testo, "il valore della chiave è uscito"
        return p.returncode

    def copia(self, *a: str) -> int:
        return self.lancia("copia.py", *a)

    def fine(self) -> int:
        return self.lancia("fine-coda.py", "--handoff", str(self.cl / "data/handoffs/libro/HANDOFF_2026-12-20_10-00.md"), "--slug", "libro",
                           "--trailer", "Prova: banco")

    def visto(self, *a: str) -> str:
        assert self.copia("mostra", "--json", *a) == 0, f"mostra non riesce: {self.testo}"
        return json.loads(self.testo)["visto"]

    def accendi(self) -> None:
        assert self.copia("accendi", "--visto", self.visto()) == 0, f"non si accende: {self.testo}"

    def git(self, *a: str) -> str:
        return subprocess.run(["git", *a], capture_output=True, text=True, encoding="utf-8", errors="replace",
                              env=self.env, timeout=60).stdout.strip()

    def github(self, *a: str, nome: str = "arturo-copia") -> str:
        return self.git(f"--git-dir={self.base / 'github' / 'prova' / nome}", *a)

    def arrivati(self) -> set:
        return set(self.github("-c", "core.quotePath=false", "ls-tree", "-r", "--name-only", "sync").splitlines())

    def punta(self) -> str:
        return self.github("rev-parse", "--verify", "-q", "sync")

    def nati(self) -> list:
        return sorted(p.name for p in (self.base / "github" / "prova").iterdir() if p.is_dir())

    def visibile(self, come: str) -> None:
        (self.base / "github" / "prova" / "arturo-copia.vis").write_text(come + "\n", encoding="utf-8")

    def stato(self) -> dict:
        assert self.copia("--json") == 0, self.testo
        return json.loads(self.testo)


def cp01(c: Casa) -> None:
    visto = c.visto()
    assert not (c.cl / ".git-sync").exists() and not c.nati(), "mostra ha scritto qualcosa"
    assert c.copia("accendi", "--visto", visto) == 0, c.testo
    assert "repo create arturo-copia --private" in (c.base / "gh.log").read_text(encoding="utf-8"), "non nasce privato"
    assert c.arrivati() == ESCONO, f"su GitHub: {sorted(c.arrivati() ^ ESCONO)}"
    prima = c.punta()
    c.scrivi("data/memory/perché.md", "nota nuova\n")
    c.scrivi("data/todo/eventi.jsonl", "un todo nuovo\n")
    assert c.fine() in (0, 3), f"il /fine non passa: {c.testo}"
    assert c.punta() != prima and "data/memory/perché.md" in c.arrivati(), f"il /fine non invia: {c.testo}"
    assert c.github("show", "sync:data/todo/eventi.jsonl") == "un todo nuovo", "i todo su GitHub sono vecchi"
    assert not {x for x in c.arrivati() if x in RESTANO} and not (c.cl / ".git").exists(), "è uscito altro, o c'è un .git"
    assert c.stato()["accesa"] and c.stato()["ultimo"], "lo stato non dice accesa"


def cp02(c: Casa) -> None:
    altro = c.visto("--nome", "altro")
    for a in ((), ("--visto", altro), ("--visto", "")):
        assert c.copia("accendi", *a) == 2, f"accendi {a} è passato: {c.testo}"
    assert not c.nati() and not c.stato()["accesa"], "senza il codice è partito qualcosa"
    assert c.copia("accendi", "--nome", "../x", "--visto", altro) == 2 and not c.nati(), "un nome sbagliato passa"


def cp03(c: Casa) -> None:
    nota = c.scrivi("data/memory/nota.md", f"token {CHIAVE}\n")
    assert c.copia("accendi", "--visto", c.visto()) == 7 and "nota.md" in c.testo, f"la chiave non ferma: {c.testo}"
    assert not c.nati() and not c.stato()["accesa"], "il repository è nato con una chiave nelle note"
    assert c.fine() in (0, 3), f"una copia non accesa ferma il /fine: {c.testo}"
    nota.write_text("nota pulita\n", encoding="utf-8")
    c.accendi()
    prima = c.punta()
    c.scrivi("data/todo/eventi.jsonl", f"un todo con {CHIAVE}\n")
    assert c.fine() == 7, f"la chiave nelle righe nuove non ferma il /fine: {c.testo}"
    assert c.punta() == prima and CHIAVE not in c.github("log", "-p", "--all"), "la chiave è arrivata su GitHub"


def cp04(c: Casa) -> None:
    (c.base / "nasce").write_text("PUBLIC\n", encoding="utf-8")
    assert c.copia("accendi", "--visto", c.visto()) == 3 and "privato" in c.testo, f"un repository pubblico passa: {c.testo}"
    assert not c.punta() and not c.stato()["accesa"], "a un repository pubblico è arrivato qualcosa"
    c.fine()
    assert not c.punta(), "il /fine dopo ha inviato a un repository pubblico"


def cp05(c: Casa) -> None:
    c.accendi()
    prima = c.punta()
    for come in ("PUBLIC", "INTERNAL"):
        c.visibile(come)
        c.scrivi("data/memory/nuova.md", f"nota {come}\n")
        assert c.fine() == 6 and come in c.testo, f"{come}: il /fine non lo dice: {c.testo}"
        assert c.punta() == prima, f"{come}: è partito un invio"
        assert come in c.stato()["ferma"], f"{come}: lo stato non dice perché è ferma"
    c.visibile("PRIVATE")
    assert c.fine() in (0, 3) and c.punta() != prima and not c.stato()["ferma"], f"tornato privato non riparte: {c.testo}"


def cp06(c: Casa) -> None:
    c.accendi()
    prima = c.punta()
    (c.base / "auth").write_text("1\n", encoding="utf-8")
    c.scrivi("data/memory/nuova.md", "nota\n")
    assert c.fine() in (0, 3) and c.punta() == prima, f"con gh muto: {c.testo}"
    assert not c.stato()["ferma"], "un giorno senza rete conta come blocco"
    (c.cl / ".git-sync" / "ultimo-push").write_text(f"{time.time() - 8 * 86400}\n", encoding="utf-8")
    assert c.fine() in (0, 3) and "7 giorni" in c.stato()["ferma"], "otto giorni senza invii non si vedono"


def cp07(c: Casa) -> None:
    altrui = c.base / "github" / "prova" / "dotfiles"
    c.git("init", "-q", "--bare", str(altrui))
    altrui.with_name("dotfiles.vis").write_text("PUBLIC\n", encoding="utf-8")
    c.git("init", "-q", str(c.home))
    c.git("-C", str(c.home), "remote", "add", "origin", "https://github.com/prova/dotfiles")
    (c.cl / ".git" / "info").mkdir(parents=True)  # quella monca che lasciava --migra
    c.accendi()
    assert c.arrivati() == ESCONO, f"su GitHub: {sorted(c.arrivati())}"
    assert not c.github("for-each-ref", nome="dotfiles"), "le note sono andate nel repository della HOME"
    assert c.stato()["repository"].endswith("/arturo-copia"), c.testo


def cp08(c: Casa) -> None:
    mio = c.base / "github" / "prova" / "arturo-copia"
    c.git("init", "-q", "--bare", str(mio))
    c.visibile("PRIVATE")
    assert c.copia("accendi", "--visto", c.visto()) == 2 and not c.punta(), f"ha usato un repository che c'era: {c.testo}"
    nome = ("--nome", "copia-due")
    assert c.copia("accendi", *nome, "--visto", c.visto(*nome)) == 0, c.testo
    prima = c.github("rev-parse", "sync", nome="copia-due")
    assert c.copia("spegni") == 0 and not c.stato()["accesa"], c.testo
    c.scrivi("data/memory/nuova.md", "nota\n")
    assert c.fine() in (0, 3) and c.github("rev-parse", "sync", nome="copia-due") == prima, "spenta invia lo stesso"
    c.accendi()
    assert c.github("rev-parse", "sync", nome="copia-due") != prima and c.nati() == ["arturo-copia", "copia-due"], \
        f"riaccesa non riprende: {c.nati()}"


def cp09(c: Casa) -> None:
    assert c.lancia("sync_transito.py", "--migra") == 5 and "arturo copia" in c.testo, f"--migra: {c.testo}"
    assert not (c.cl / ".git").exists() and not (c.cl / ".git-sync").exists(), "--migra ha lasciato un .git"
    c.git("init", "-q", str(c.cl))
    assert c.copia("mostra") == 2 and c.copia("accendi", "--visto", "x") == 2 and not c.nati(), f"copia di un repository: {c.testo}"
    assert not c.stato()["possibile"], "lo stato non dice che la copia non serve"


def cp10(c: Casa) -> None:
    def gonfia(rel: str) -> None:
        with open(str(c.cl / rel), "wb") as f:
            f.truncate(96 * 1024 * 1024)

    gonfia("data/handoffs/libro/video.mov")
    assert c.copia("mostra") == 0 and "video.mov" in c.testo, "l'elenco non nomina il file grosso"
    c.scrivi("data/handoffs/libro/cresce.bin", "piccolo\n")
    c.accendi()
    assert c.arrivati() == ESCONO | {"data/handoffs/libro/cresce.bin"}, f"su GitHub: {sorted(c.arrivati())}"
    gonfia("data/handoffs/libro/cresce.bin")
    c.scrivi("data/memory/nuova.md", "nota\n")
    assert c.fine() in (0, 3) and "data/memory/nuova.md" in c.arrivati(), f"il file grosso ferma gli altri: {c.testo}"
    assert not {"data/handoffs/libro/cresce.bin", "data/handoffs/libro/video.mov"} & c.arrivati(), "un file grosso è partito"
    assert (c.cl / "data/handoffs/libro/cresce.bin").exists(), "il file grosso è sparito dal disco"


def cp11(c: Casa) -> None:
    guida = (c.repo / "shared" / "copia-github.md").read_text(encoding="utf-8")
    c.copia("--help")
    assert set(re.findall(r"`copia ([a-z]+)", guida)) == {"mostra", "spegni"} <= set(re.findall(r"arturo copia ([a-z]+)", c.testo)), \
        "la guida nomina comandi che non ci sono"
    c.copia("mostra")
    ultima = c.testo.strip().splitlines()[-1]
    for rel in ESCONO:
        cartella = rel if rel.endswith("json") else "/".join(rel.split("/")[:2])
        assert f"~/.claude/{cartella}:" in c.testo, f"l'elenco non dice {cartella}"
    assert c.copia(*ultima.split("arturo copia ")[1].split()) == 0, f"il comando stampato non funziona: {ultima} {c.testo}"
    assert EMAIL not in c.github("log", "--all", "--format=%ae %ce %an"), "nei commit c'è l'email della persona"


def cp12(c: Casa) -> None:
    c.accendi()
    altra = c.base / "altra"
    c.git("clone", "-q", "-b", "sync", str(c.base / "github" / "prova" / "arturo-copia"), str(altra))
    (altra / "data/memory/nota.md").write_text("scritta su GitHub\n", encoding="utf-8")
    c.git("-C", str(altra), "commit", "-qam", "da fuori")
    c.git("-C", str(altra), "push", "-q", "origin", "sync")
    prima = c.punta()
    c.scrivi("data/memory/nuova.md", "nota\n")
    assert c.fine() == 6 and "push rifiutato" in c.testo, f"il rifiuto non si vede: {c.testo}"
    assert (c.cl / "data/memory/nota.md").read_text(encoding="utf-8") == "finto data/memory/nota.md\n", "da GitHub è tornato un file"
    assert c.punta() == prima, "il commit fatto su GitHub è sparito"


TESTS = {f"CP{i:02d}": f for i, f in enumerate((cp01, cp02, cp03, cp04, cp05, cp06, cp07, cp08, cp09, cp10, cp11, cp12), 1)}
# caso -> (file, riga giusta, riga rotta): la copia rotta deve far rosso quel caso
VELENI = {
    "CP01": ("bin/sync_transito.py", 'NELLA_COPIA = ("data/todo",)', "NELLA_COPIA = ()"),
    "CP02": ("bin/copia.py", "    if visto != codice_visto(nome):", "    if not visto:"),
    "CP03": ("bin/copia.py", "    if rc:\n        print(\"Copia non accesa", "    if rc == 6:\n        print(\"Copia non accesa"),
    "CP04": ("bin/copia.py", '    if vis != "PRIVATE":', "    if False:"),
    "CP05": ("bin/sync_transito.py", '            return url, False, f"visibilità {vis or \'sconosciuta\'}"\n    return url, True, ""',
             '            pass\n    return url, True, ""'),
    "CP06": ("bin/sync_transito.py", "if secondi_dall_ultimo_push() > MUTA:", "if False:"),
    "CP07": ("bin/sync_transito.py", '    return not (g.is_file() or (g / "HEAD").exists())', "    return not g.exists()"),
    "CP08": ("bin/copia.py", '    if gh("repo", "view", nome, "--json", "name")[0] == 0:', "    if False:"),
    "CP09": ("bin/sync_transito.py", "        return 5\n    if senza_repository():\n", "        return 5\n    if False:\n"),
    "CP10": ("bin/sync_transito.py", "or x in link or grosso(x)):", "or x in link):"),
    "CP11": ("bin/sync_transito.py", '("user.email", "arturo@localhost"), ', ""),
    "CP12": ("bin/sync_transito.py", "    if senza_repository():\n        return push_copia(esiti)\n", ""),
}


def lancia(repo: Path, nome: str) -> str:
    """"" se il caso è verde, altrimenti il motivo."""
    with tempfile.TemporaryDirectory(prefix="arturo-cp-") as tmp:
        try:
            TESTS[nome](Casa(repo, Path(tmp).resolve()))
        except Exception as e:  # ogni guasto è un rosso col suo nome
            return f"{type(e).__name__}: {e}"
    return ""


def avvelena(repo: Path, nome: str) -> str:
    file, giusta, rotta = VELENI[nome]
    with tempfile.TemporaryDirectory(prefix="arturo-cp-veleno-") as tmp:
        copia = Path(tmp) / "arturo"
        for parte in ("bin", "hooks", "shared"):
            shutil.copytree(str(repo / parte), str(copia / parte), ignore=shutil.ignore_patterns("__pycache__", "*.local"))
        (copia / "data").mkdir()
        shutil.copy2(str(repo / "data" / "transito.paths"), str(copia / "data" / "transito.paths"))
        f = copia / file
        testo = f.read_text(encoding="utf-8")
        if testo.count(giusta) != 1:
            return f"il veleno di {nome} non si attacca: {testo.count(giusta)} volte in {file}"
        f.write_text(testo.replace(giusta, rotta), encoding="utf-8")
        motivo = lancia(copia, nome)
    if not motivo:
        return f"{nome} resta verde col codice rotto"
    print(f"VELENO {nome} rosso: {motivo[:150]}")
    return ""


def main() -> int:
    for flusso in (sys.stdout, sys.stderr):
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--baseline-ref")
    parser.add_argument("--avvelena", action="store_true")
    parser.add_argument("--solo", choices=list(TESTS))
    args = parser.parse_args()
    repo, casi = args.repo.resolve(), [args.solo] if args.solo else list(TESTS)
    prova = avvelena if args.avvelena else lancia
    with ThreadPoolExecutor(4) as insieme:
        esiti = dict(zip(casi, insieme.map(lambda n: prova(repo, n), casi)))
    falliti = [n for n in casi if esiti[n]]
    if args.baseline_ref:
        assert falliti == casi, f"baseline non discriminante: falliscono solo {falliti}"
        print(f"BASELINE_DISCRIMINANTE={','.join(falliti)}")
        return 0
    for n in falliti:
        print(f"FAIL {n}: {esiti[n]}")
    print(f"{'FAIL' if falliti else 'PASS'} {'veleni' if args.avvelena else 'controlli'}={len(casi)} rossi={len(falliti)}")
    return 1 if falliti else 0


if __name__ == "__main__":
    raise SystemExit(main())
