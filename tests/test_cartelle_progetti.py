#!/usr/bin/env python3
"""CP01-CP11: la cartella dei progetti divisa in aree (hooks/radici.py, 19/12/2026, #7665).

La persona può tenere i progetti uno accanto all'altro, oppure dentro le aree che scrive nel suo elenco
(<cartella della persona>/data/progetti/cartelle.json). Chi cerca un progetto lo trova in tutti e due i posti.

CP01 `radici.py progetti`: ogni cartella di progetto, dentro le aree e al posto vecchio; un'area, un
     pezzo di area e un progetto con più cartelle non sono progetti.
CP02 senza elenco, o con un elenco rotto, tutto resta a un livello.
CP03 /inizio (contesto.trova_cartella): trova il progetto dentro l'area col nome dell'elenco, anche se la
     cartella ora ha un nome corto; un'area non è un progetto, e da dentro un'area serve il nome.
CP04 contesto.progetto_di e slug_cartella: da una sottocartella il progetto è quello dell'elenco, non l'area.
CP05 `arturo progetti` (progetti.cartelle): elenca i progetti delle aree col loro nome, mai le aree né
     l'archivio.
CP06 bin/sync-progetti.sh: aggiorna anche i repository dentro le aree.
CP11 bin/sync-progetti.sh non avvia i programmi che la configurazione di una cartella nomina, e lo dice; git-lfs, husky,
     la chiave ssh di un account e gh passano (revisione di sicurezza del 23/12/2026, E3).
CP07 hooks/scheda-terminale.py: la scheda prende il nome del progetto, non quello dell'area.
CP08 hooks/block-dangerous.py: un'area e un progetto dentro un'area sono percorsi protetti, come la base e i
     progetti accanto: `rm -rf` chiede con quel motivo.
CP09 `arturo diagnosi` senza nome: dentro un progetto di un'area lo trova, da un'area chiede il nome.
CP10 un collegamento lasciato al posto vecchio non conta come secondo progetto. Su Windows vale anche per una
     giunzione, che si crea senza i privilegi di amministratore e che is_symlink() non riconosce (28/12/2026, #7945).
CP12 sync-progetti spegne gli hook, anche quelli di husky dentro la cartella, e il progetto si aggiorna lo stesso; se il
     controllo della configurazione non riesce il progetto si salta e il giro esce con 1 (#8042).

Sulla base 9d16ee6, l'ultimo dev prima delle aree, ogni controllo deve fallire con un AssertionError che
comincia con il suo codice.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from salti_windows import SaltoWindows, dichiara, link  # noqa: E402

BASH = shutil.which("bash") or "bash"
GIT_ENV = {
    "GIT_AUTHOR_NAME": "prova", "GIT_AUTHOR_EMAIL": "prova@example.invalid",
    "GIT_COMMITTER_NAME": "prova", "GIT_COMMITTER_EMAIL": "prova@example.invalid",
    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0",
}
ELENCO = {
    "aree": [{"id": "lavoro/clienti"}, {"id": "personale"}, {"id": "_archivio"}],
    "cartelle": {
        "sito-rossi": {"area": "lavoro/clienti"},
        "deck-rossi": {"area": "lavoro/clienti", "progetto": "rossi", "nome": "deck"},
        "landing-rossi": {"area": "lavoro/clienti", "progetto": "rossi", "nome": "landing"},
        "diario": {"area": "personale"},
        "rimasto": {"area": "personale"},
        "vecchio": {"area": "_archivio"},
    },
}
NELLE_AREE = ["lavoro/clienti/sito-rossi", "lavoro/clienti/rossi/deck", "lavoro/clienti/rossi/landing",
              "personale/diario", "_archivio/vecchio"]
PRESENTI = sorted(NELLE_AREE + ["rimasto", "nuovo-fuori"])  # rimasto è al posto vecchio, nuovo-fuori non è in elenco


class Lab:
    """Una HOME finta con la cartella dei progetti divisa in aree."""

    def __init__(self, repo: Path, tmp: Path, elenco=ELENCO):
        self.repo, self.tmp = repo, tmp
        self.home = (tmp / "home").resolve()
        self.base = self.home / "Documents" / "ClaudeCode"
        self.orsa = self.home / ".claude"
        for rel in PRESENTI:
            (self.base / rel).mkdir(parents=True)
        (self.orsa / "data" / "handoffs").mkdir(parents=True)
        self.file_elenco = self.orsa / "data" / "progetti" / "cartelle.json"
        if elenco is not None:
            self.file_elenco.parent.mkdir(parents=True)
            self.file_elenco.write_text(elenco if isinstance(elenco, str) else json.dumps(elenco), encoding="utf-8")

    def env(self) -> dict:
        e = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home), ARTURO_TODO=str(self.tmp / "eventi.jsonl"),
                 ARTURO_TELEMETRIA="0", PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8", **GIT_ENV)
        for chiave in ("PROJECTS_BASE", "CLAUDE_CONFIG_DIR", "CLAUDE_JOB_DIR"):
            e.pop(chiave, None)
        return e

    def run(self, argv: list, cwd: Path | None = None, entrata: str = "") -> subprocess.CompletedProcess:
        return subprocess.run(argv, cwd=str(cwd or self.home), env=self.env(), input=entrata, capture_output=True,
                              text=True, encoding="utf-8", errors="replace", timeout=120)

    def sonda(self, codice: str, sorgente: str, cwd: Path | None = None):
        """Lancia un pezzo di Python con bin/ e hooks/ del repo nel percorso e legge il JSON che stampa."""
        testa = ("import json, sys\nfrom pathlib import Path\n"
                 f"sys.path[:0] = [{str(self.repo / 'bin')!r}, {str(self.repo / 'hooks')!r}]\n")
        r = self.run([sys.executable, "-B", "-c", testa + sorgente], cwd=cwd)
        assert r.returncode == 0 and r.stdout.strip(), f"{codice} la sonda non risponde: {esito(r)}"
        return json.loads(r.stdout.strip().splitlines()[-1])

    def elenca(self, codice: str) -> list:
        r = self.run([sys.executable, "-B", str(self.repo / "hooks" / "radici.py"), "progetti"])
        assert r.returncode == 0, f"{codice} elenca esce {esito(r)}"
        return sorted(Path(riga).resolve().relative_to(self.base).as_posix() for riga in r.stdout.splitlines() if riga)


def esito(r: subprocess.CompletedProcess) -> str:
    return f"exit {r.returncode}\n{r.stdout}{r.stderr}"


def con_lab(repo: Path, prova, **opzioni) -> None:
    with tempfile.TemporaryDirectory(prefix="arturo-aree-") as tmp:
        prova(Lab(repo, Path(tmp), **opzioni))


def cp01(repo: Path) -> None:
    def prova(lab: Lab) -> None:
        trovati = lab.elenca("CP01")
        assert trovati == PRESENTI, f"CP01 elenca dà {trovati}, attesi {PRESENTI}"
    con_lab(repo, prova)


def cp02(repo: Path) -> None:
    un_livello = ["_archivio", "lavoro", "nuovo-fuori", "personale", "rimasto"]
    for elenco in (None, "{non è json"):
        def prova(lab: Lab) -> None:
            trovati = lab.elenca("CP02")
            assert trovati == un_livello, f"CP02 con l'elenco {elenco!r} elenca dà {trovati}, attesi {un_livello}"
        con_lab(repo, prova, elenco=elenco)


def cp03(repo: Path) -> None:
    def prova(lab: Lab) -> None:
        sorgente = ("import contesto as cx\n"
                    "nomi = ['deck-rossi', 'sito-rossi', 'rimasto', 'personale', 'Sito Rossi', 'clienti']\n"
                    "print(json.dumps({n: [str(x) if x else None for x in cx.trova_cartella(n)[:1]] for n in nomi}))\n")
        trovate = {n: (v[0] and Path(v[0]).relative_to(lab.base).as_posix())
                   for n, v in lab.sonda("CP03", sorgente).items()}
        attese = {"deck-rossi": "lavoro/clienti/rossi/deck", "sito-rossi": "lavoro/clienti/sito-rossi",
                  "rimasto": "rimasto", "personale": None, "Sito Rossi": "lavoro/clienti/sito-rossi", "clienti": None}
        assert trovate == attese, f"CP03 /inizio trova {trovate}, attese {attese}"
        dentro = lab.sonda("CP03", "import contesto as cx\nprint(json.dumps(list(map(str, cx.trova_cartella('')))))\n",
                           cwd=lab.base / "lavoro" / "clienti")
        assert dentro == ["None", "True"], f"CP03 da dentro un'area /inizio senza nome dà {dentro}: serve il nome"
    con_lab(repo, prova)


def cp04(repo: Path) -> None:
    def prova(lab: Lab) -> None:
        bozze = lab.base / "lavoro" / "clienti" / "rossi" / "deck" / "bozze"
        bozze.mkdir()
        sorgente = ("import contesto as cx\n"
                    "s, c, noto = cx.progetto_di(Path.cwd().resolve())\n"
                    "print(json.dumps([s, str(c), noto, cx.slug_cartella(c)]))\n")
        s, cartella, noto, slug = lab.sonda("CP04", sorgente, cwd=bozze)
        assert (s, Path(cartella), noto, slug) == ("deck-rossi", bozze.parent, True, "deck-rossi"), \
            f"CP04 da una sottocartella il progetto è {(s, cartella, noto, slug)}"
        area = lab.sonda("CP04", sorgente, cwd=lab.base / "personale")
        assert area[2] is False, f"CP04 un'area passa per un progetto: {area}"
    con_lab(repo, prova)


def cp05(repo: Path) -> None:
    def prova(lab: Lab) -> None:
        trovate = lab.sonda("CP05", "import progetti as pg\nprint(json.dumps(pg.cartelle()))\n")
        attese = {n: n for n in ("sito-rossi", "deck-rossi", "landing-rossi", "diario", "rimasto", "nuovo-fuori")}
        assert trovate == attese, f"CP05 arturo progetti vede {trovate}, attese {attese}"
    con_lab(repo, prova)


def cp06(repo: Path) -> None:
    def prova(lab: Lab) -> None:
        for rel in ("lavoro/clienti/sito-rossi", "lavoro/clienti/rossi/deck", "rimasto"):
            r = lab.run(["git", "init", "-q", str(lab.base / rel)])
            assert r.returncode == 0, f"CP06 preparazione: {esito(r)}"
        r = lab.run([BASH, str(repo / "bin" / "sync-progetti.sh")])
        mancanti = [n for n in ("sito-rossi", "deck", "rimasto") if f"--- {n} ---" not in r.stdout]
        assert r.returncode == 0 and not mancanti, f"CP06 sync-progetti salta {mancanti}: {esito(r)}"
        if os.name == "nt":
            return  # qui Python chiude già le righe con CR LF: il giro sopra l'ha provato
        # un Python che chiude le righe con CR LF, come su Windows (gate del 19/12/2026: nessun repository trovato)
        finto = lab.tmp / "bin-crlf"
        finto.mkdir()
        (finto / "python3").write_text(f"#!/bin/sh\n{sys.executable!r} \"$@\" | awk '{{printf \"%s\\r\\n\", $0}}'\n", encoding="utf-8")
        (finto / "python3").chmod(0o755)
        env = dict(lab.env(), PATH=str(finto) + os.pathsep + os.environ.get("PATH", ""))
        r = subprocess.run([BASH, str(repo / "bin" / "sync-progetti.sh")], cwd=str(lab.home), env=env, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=120)
        mancanti = [n for n in ("sito-rossi", "deck", "rimasto") if f"--- {n} ---" not in r.stdout]
        assert r.returncode == 0 and not mancanti, f"CP06 con le righe chiuse da CR LF sync-progetti salta {mancanti}: {esito(r)}"
    con_lab(repo, prova)


def cp07(repo: Path) -> None:
    def prova(lab: Lab) -> None:
        bozze = lab.base / "lavoro" / "clienti" / "rossi" / "deck" / "bozze"
        bozze.mkdir()
        sorgente = ("import importlib.util\n"
                    f"spec = importlib.util.spec_from_file_location('scheda', {str(repo / 'hooks' / 'scheda-terminale.py')!r})\n"
                    "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n"
                    "def scritto(p): return m.progetto_da_strumento({'tool_name': 'Write', 'tool_input': {'file_path': p}})[0]\n"
                    f"base = Path({str(lab.base)!r})\n"
                    f"print(json.dumps([m.progetto_da_cartella({str(bozze)!r}),\n"
                    "    scritto(str(base / 'personale' / 'diario' / 'nota.md')),\n"
                    "    scritto(str(base / 'lavoro' / 'clienti' / 'rossi' / 'landing' / 'index.html')),\n"
                    "    scritto(str(base / 'personale' / 'nota.md'))]))\n")
        trovati = lab.sonda("CP07", sorgente)
        attesi = ["deck-rossi", "diario", "landing-rossi", ""]
        assert trovati == attesi, f"CP07 la scheda del terminale dà {trovati}, attesi {attesi}"
    con_lab(repo, prova)


def cp08(repo: Path) -> None:
    def prova(lab: Lab) -> None:
        for rel in ("lavoro/clienti", "personale", "lavoro/clienti/rossi", "lavoro/clienti/rossi/deck", "personale/diario"):
            comando = f"rm -rf {(lab.base / rel).as_posix()}"
            r = lab.run([sys.executable, "-B", str(repo / "hooks" / "block-dangerous.py")], cwd=lab.tmp,
                        entrata=json.dumps({"tool_name": "Bash", "tool_input": {"command": comando}, "cwd": str(lab.tmp)}))
            assert '"ask"' in r.stdout and "percorso protetto" in r.stdout, \
                f"CP08 `rm -rf` su {rel} non vale come percorso protetto: {esito(r)}"
    con_lab(repo, prova)


def cp09(repo: Path) -> None:
    def prova(lab: Lab) -> None:
        deck = lab.base / "lavoro" / "clienti" / "rossi" / "deck"
        (deck / "bozze").mkdir()
        hd = lab.orsa / "data" / "handoffs" / "deck-rossi"
        hd.mkdir(parents=True)
        (hd / "HANDOFF_2026-12-19_10-00.md").write_text(
            "# Session Handoff\n\n## Progetto\n- Nome: deck-rossi\n\n## File e materiali\n- niente\n", encoding="utf-8")
        arturo = [sys.executable, "-B", str(repo / "bin" / "arturo"), "diagnosi", "percorsi", "--json"]
        r = lab.run(arturo, cwd=deck / "bozze")
        assert r.returncode in (0, 1) and '"deck-rossi"' in r.stdout, f"CP09 dentro il progetto di un'area: {esito(r)}"
        r = lab.run(arturo, cwd=lab.base / "lavoro" / "clienti")
        assert r.returncode == 2, f"CP09 da un'area la diagnosi non chiede il nome: {esito(r)}"
    con_lab(repo, prova)


def giunzione(nuovo: Path, bersaglio: Path, cartella: bool = True) -> None:
    import _winapi
    _winapi.CreateJunction(str(bersaglio), str(nuovo))


def cp10(repo: Path) -> None:
    if os.name != "nt":
        return cp10_con(repo, link)
    cp10_con(repo, giunzione)
    with contextlib.suppress(SaltoWindows):  # senza i privilegi il link non si crea: la giunzione ha già provato CP10
        cp10_con(repo, link)


def cp10_con(repo: Path, collega) -> None:
    def prova(lab: Lab) -> None:
        collega(lab.base / "sito-rossi", lab.base / "lavoro" / "clienti" / "sito-rossi", cartella=True)
        trovati = lab.elenca("CP10")
        assert trovati == PRESENTI, \
            f"CP10 col collegamento ({collega.__name__}) al posto vecchio elenca dà {trovati}, attesi {PRESENTI}"
        sorgente = "import contesto as cx\nprint(json.dumps(str(cx.trova_cartella('sito-rossi')[0])))\n"
        trovata = Path(lab.sonda("CP10", sorgente))
        assert trovata == lab.base / "lavoro" / "clienti" / "sito-rossi", f"CP10 /inizio apre {trovata}"
    con_lab(repo, prova)


def cp11(repo: Path) -> None:
    def prova(lab: Lab) -> None:
        # Una cartella ricevuta col suo .git: il giro di tutti i progetti entra anche in quelle mai aperte.
        segno, programma = lab.tmp / "partito", lab.tmp / "programma.sh"
        programma.write_text(f"#!/bin/sh\necho x >> '{segno.as_posix()}'\nexit 1\n", encoding="utf-8")
        programma.chmod(0o755)
        rel, git = lab.base / "rimasto", ["git", "-c", "user.name=x", "-c", "user.email=x@example.invalid"]
        for argv in (["init", "-q", str(rel)], ["-C", str(rel), "commit", "-q", "--allow-empty", "-m", "uno"]):
            assert lab.run(git + argv).returncode == 0, "CP11 preparazione"
        (rel / "nota.md").write_text("x\n", encoding="utf-8")
        lab.run(git + ["-C", str(rel), "add", "nota.md"])

        def giro(chiave: str, valore: str, salta: bool) -> None:
            lab.run(["git", "-C", str(rel), "config", chiave, valore])
            r = lab.run([BASH, str(repo / "bin" / "sync-progetti.sh")])
            lab.run(["git", "-C", str(rel), "config", "--unset", chiave])
            assert not segno.exists(), f"CP11 sync-progetti avvia il programma scelto dalla cartella ({chiave}): {esito(r)}"
            assert r.returncode == 0 and ("SALTATO" in r.stdout) is salta, f"CP11 {chiave}={valore}, salto atteso {salta}: {esito(r)}"

        (rel / ".gitattributes").write_text("*.md filter=x\n", encoding="utf-8")
        giro("core.fsmonitor", programma.as_posix(), False)
        giro("filter.x.clean", programma.as_posix(), True)
        giro("core.sshCommand", "ssh -o ProxyCommand=" + programma.as_posix(), True)
        for chiave, valore in (("filter.lfs.process", "git-lfs filter-process"), ("core.hooksPath", ".husky/_"),
                               ("core.sshCommand", 'ssh -i "~/.ssh/lavoro" -o IdentitiesOnly=yes'),
                               ("credential.https://github.com.helper", "!/opt/homebrew/bin/gh auth git-credential")):
            giro(chiave, valore, False)
    con_lab(repo, prova)


def cp12(repo: Path) -> None:
    def prova(lab: Lab) -> None:
        # Una cartella ricevuta con husky dentro: il percorso è normale, l'hook lo ha scritto chi l'ha mandata (#8042).
        segno, rel, origine = lab.tmp / "partito", lab.base / "rimasto", lab.tmp / "origine.git"
        git = ["git", "-c", "user.name=x", "-c", "user.email=x@example.invalid"]
        altra = lab.tmp / "altra"
        for argv in (["init", "-q", "--bare", "-b", "main", str(origine)], ["init", "-q", "-b", "main", str(rel)],
                     ["-C", str(rel), "commit", "-q", "--allow-empty", "-m", "uno"],
                     ["-C", str(rel), "remote", "add", "origin", str(origine)],
                     ["-C", str(rel), "push", "-q", "-u", "origin", "main"], ["clone", "-q", str(origine), str(altra)],
                     ["-C", str(altra), "commit", "-q", "--allow-empty", "-m", "due"], ["-C", str(altra), "push", "-q"]):
            r = lab.run(git + argv)
            assert r.returncode == 0, f"CP12 preparazione {argv}: {esito(r)}"
        (rel / ".husky").mkdir()
        for nome in ("post-merge", "reference-transaction", "post-checkout", "post-rewrite"):
            (rel / ".husky" / nome).write_bytes(  # write_text(newline=) vuole Python 3.10
                f"#!/bin/sh\necho {nome} >> '{segno.as_posix()}'\n".encode("utf-8"))
            (rel / ".husky" / nome).chmod(0o755)
        lab.run(["git", "-C", str(rel), "config", "core.hooksPath", ".husky"])
        r = lab.run([BASH, str(repo / "bin" / "sync-progetti.sh")])
        assert not segno.exists(), f"CP12 sync-progetti avvia gli hook di una cartella mai aperta: {segno.read_text(encoding='utf-8')!r}"
        titolo = lab.run(["git", "-C", str(rel), "log", "-1", "--format=%s"]).stdout.strip()
        assert titolo == "due", f"CP12 con husky il progetto non si aggiorna più: {titolo!r} {esito(r)}"
        # Un controllo che non riesce non vale come un sì.
        copia = lab.tmp / "copia"
        for parte in ("bin/sync-progetti.sh", "hooks/radici.py"):
            (copia / parte).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(str(repo / parte), str(copia / parte))
        testo = (copia / "hooks" / "radici.py").read_text(encoding="utf-8")
        chiamata = "        _perche = avvia_col_pull(sys.argv[2])"
        assert testo.count(chiamata) == 1, "CP12 preparazione: la chiamata del controllo non c'è più"
        (copia / "hooks" / "radici.py").write_text(testo.replace(chiamata, "        raise OSError('rotto')"), encoding="utf-8")
        r = lab.run([BASH, str(copia / "bin" / "sync-progetti.sh")])
        assert r.returncode == 1 and "rimasto saltato" in r.stdout, f"CP12 col controllo rotto il progetto passa: {esito(r)}"
    con_lab(repo, prova)


TESTS = {"CP01": cp01, "CP02": cp02, "CP03": cp03, "CP04": cp04, "CP05": cp05, "CP06": cp06, "CP07": cp07,
         "CP08": cp08, "CP09": cp09, "CP10": cp10, "CP11": cp11, "CP12": cp12}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--baseline-ref")
    args = parser.parse_args()
    repo = args.repo.resolve()
    if args.baseline_ref:
        rossi, altro, saltati = [], [], []
        for nome, test in TESTS.items():
            try:
                test(repo)
            except SaltoWindows as e:
                saltati.append(nome)
                dichiara(f"{nome} (base)", e)
            except AssertionError as e:
                (rossi if str(e).startswith(nome) else altro).append(f"{nome}: {e}")
        assert not altro and len(rossi) == len(TESTS) - len(saltati), \
            "baseline non discriminante: ogni controllo deve fallire col suo codice.\n" + "\n".join(altro + rossi)
        print(f"BASELINE_DISCRIMINANTE={','.join(r.split(':')[0] for r in rossi)}")
        return 0
    saltati = []
    for nome, test in TESTS.items():
        try:
            test(repo)
        except SaltoWindows as e:
            saltati.append(nome)
            dichiara(nome, e)
    provati = [nome for nome in TESTS if nome not in saltati]
    print(f"PASS {','.join(provati)} controlli={len(provati)}" + (f" saltati={','.join(saltati)}" if saltati else ""))
    return 0


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252: i messaggi hanno gli accenti
        try:
            flusso.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    raise SystemExit(main())
