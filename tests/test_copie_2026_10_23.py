#!/usr/bin/env python3
"""CP01-CP06: i testi scritti in più posti dicono la stessa cosa (#3852, 23/10/2026).

La revisione di fine sessione del 23/10 ha trovato due copie rimaste indietro: la cancellazione dei
dati di un'installazione aveva tre righe in docs/manutenzione.md e una sola in server/README.md.
La lista del ripristino aveva cinque copie scritte a mano, e quelle della landing le vedeva solo il gate
della landing. Dal 9/11/2026 erano tre: README, guida e llms.txt della landing; dal 19/11/2026 sono due, README e guida.

CP01 la cancellazione di un'installazione ha le stesse istruzioni DELETE in docs/manutenzione.md e
     in server/README.md, e tocca eventi, segnalazioni e contatori.
CP02 dal 22/11/2026 Arturo si installa come plugin (revisione D2, passo 5b): il README e commands/setup.md non
     hanno più il blocco del clone col ciclo del ripristino (B="$HOME/.claude-backup…", for x in …). Fino al
     22/11 CP02 voleva le stesse voci nelle copie del README e della guida; la guida della landing la sorveglia
     test_inizia.py del suo ramo. Se il repository ha il ramo della landing (origin/landing-v2 o landing-v2),
     sito/installa.sh non sposta tutta ~/.claude (mv "$dest") e il suo FIRMA_SBAGLIATA è la stessa espressione
     di bin/aggiornamenti.py: i due dicono "possibile compromissione" sugli stessi errori di verify-tag.
     ARTURO_LANDING_DIR legge la landing da una cartella (un worktree) invece che dal ramo. Con --avvelena un
     README col blocco del clone, una landing finta col vecchio mv "$dest", con un FIRMA_SBAGLIATA diverso o
     senza devono far fallire CP02 col suo motivo.
CP03 nessun testo di Arturo chiama anonimi i dati d'uso (26/10/2026): l'id è casuale, ma chi mantiene
     Arturo può sapere chi c'è dietro (docs/privacy.md). Restano le frasi che lo negano ("non sono
     anonimi") e NOVITA.md, che racconta anche la storia. I file si leggono dal disco, non da git:
     nel gate la base è una cartella esportata, senza .git. Restano fuori le cartelle locali o
     generate (data/, cache/, node_modules/, i worktree).
CP04 gli archivi della persona che non fermano l'aggiornamento (data/handoffs, data/todo,
     data/memory, segnalazione n. 14) sono gli stessi in bin/aggiorna-applica.sh, hooks/session-start.sh,
     README.md, nel ciclo di /fine che li toglie dal tracciamento (27/10/2026, #3987; dal 30/10 in
     bin/fine-coda.py, #4291) e nei controlli
     delle modifiche di /inizio e /aggiorna (#4079), e nello stato di bin/aggiornamenti.py (#4767). La fonte è ARCHIVI_PERSONALI di aggiorna-applica.sh:
     un archivio nuovo si aggiunge lì, e questo controllo dice tutte le copie da allineare.
CP05 lo slug di un progetto è lo stesso in ogni copia (#4263, 30/10/2026): in Python la regola sola è
     slug_progetto di hooks/radici.py (#7519), e con lei la funzione di hooks/statusline.js e le righe tr | sed di commands/*.md
     danno gli stessi slug su un elenco di nomi. Solo nomi ASCII: con le lettere accentate tr e sed
     dipendono dalla lingua del sistema.
CP06 i due filtri dei segreti fuori dalla guardia, bin/segnala.py e hooks/memory-write-scanner.py,
     trovano una chiave in chiaro, non la vedono nel base64 di un'immagine in linea e lasciano passare
     una chiave pubblica di Stripe (#4263): fino al 30/10 lo scanner della memoria guardava anche le
     immagini.

Sulla base f4ae0aa ogni controllo deve fallire con un AssertionError che comincia con il suo codice.
"""
from __future__ import annotations

import argparse
import html
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from importlib.machinery import SourceFileLoader
from pathlib import Path

CICLO = re.compile(r"for x in (.*?); do", re.S)
DELETE = re.compile(r"DELETE FROM (\w+) WHERE (.+?) = '")
RAMI_LANDING = ("origin/landing-v2", "landing-v2")
INSTALLATORE = "sito/installa.sh"
# Spostare tutta la config: la sorgente di mv è la cartella intera, non un file dentro.
FIRMA_PY = re.compile(r'^FIRMA_SBAGLIATA = re\.compile\(r"([^"]+)"', re.M)
FIRMA_SH = re.compile(r"^FIRMA_SBAGLIATA='([^']+)'", re.M)
SPOSTA_TUTTO = re.compile(r'\bmv\s+(?:-\w+\s+)*(?:"\$dest"|\$dest|"\$HOME/\.claude"|"\$\{HOME\}/\.claude"|~/\.claude)(?=\s)')


def voci(testo: str):
    """Le voci del primo ciclo `for x in …; do` che nomina CLAUDE.md, o None se non c'è."""
    for m in CICLO.finditer(html.unescape(testo)):
        parole = m.group(1).replace("\\\n", " ").split()
        if "CLAUDE.md" in parole:
            return parole
    return None


def cancellazioni(testo: str) -> set:
    return {(tabella, re.sub(r"\s+", " ", condizione)) for tabella, condizione in DELETE.findall(testo)}


def test_cp01(repo: Path) -> None:
    copie = {}
    for percorso in ("docs/manutenzione.md", "server/README.md"):
        f = repo / percorso
        assert f.is_file(), f"CP01 manca {percorso}"
        copie[percorso] = cancellazioni(f.read_text(encoding="utf-8"))
    a, b = copie.values()
    assert a == b, f"CP01 le due procedure di cancellazione differiscono: {sorted(a ^ b)}"
    tabelle = {tabella for tabella, _ in a}
    assert tabelle >= {"eventi", "segnalazioni", "contatori"}, \
        f"CP01 la cancellazione non tocca tutto: {sorted(tabelle)}"


def dal_ramo(repo: Path, percorso: str):
    cartella = os.environ.get("ARTURO_LANDING_DIR")
    if cartella:  # un worktree della landing, prima che il ramo abbia il file nuovo
        f = Path(cartella) / percorso
        assert f.is_file(), f"CP02 ARTURO_LANDING_DIR senza {percorso}: {cartella}"
        return f.read_text(encoding="utf-8"), f"{Path(cartella).name}/{percorso}"
    if not (repo / ".git").exists():
        return None, None
    for ramo in RAMI_LANDING:
        r = subprocess.run(["git", "-C", str(repo), "show", f"{ramo}:{percorso}"], capture_output=True, text=True,
                           encoding="utf-8", check=False)
        if r.returncode == 0:
            return r.stdout, f"{ramo}:{percorso}"
    return None, None


def test_cp02(repo: Path) -> None:
    setup = (repo / "commands" / "setup.md").read_text(encoding="utf-8")
    assert "arturo#a-mano" in setup and voci(setup) is None, \
        "CP02 commands/setup.md ha una sua copia del blocco a mano invece del rimando alla guida"
    readme = (repo / "README.md").read_text(encoding="utf-8")
    assert voci(readme) is None and not BLOCCO.search(readme), \
        "CP02 README.md ha ancora il blocco del clone col ripristino: dal 22/11/2026 si installa il plugin"
    testo, nome = dal_ramo(repo, INSTALLATORE)
    if testo is None:
        print("NOTA CP02: ramo della landing assente, controllati solo README e /setup")
        return
    codice = "\n".join(r for r in testo.splitlines() if not r.lstrip().startswith("#"))
    spostato = SPOSTA_TUTTO.search(codice)
    assert not spostato, (f"CP02 {nome}: l'installatore sposta ancora tutta ~/.claude "
                          f"({spostato.group(0)!r})")
    py = FIRMA_PY.search((repo / "bin" / "aggiornamenti.py").read_text(encoding="utf-8"))
    sh = FIRMA_SH.search(testo)
    assert py, "CP02 bin/aggiornamenti.py senza FIRMA_SBAGLIATA = re.compile(r\"...\")"
    assert sh and sh.group(1) == py.group(1), (
        f"CP02 {nome}: FIRMA_SBAGLIATA {sh.group(1) if sh else 'assente'!r} diverso da bin/aggiornamenti.py "
        f"{py.group(1)!r}")


# Cartelle locali o generate, che git non porta: data/ e cache/ della persona, dipendenze.
FUORI = {".git", "data", "cache", "node_modules", "__pycache__", "session-env", "worktrees", ".claude"}
NEGA = re.compile(r"non (sono )?(dati )?anonim|non anonim", re.I)


def test_cp03(repo: Path) -> None:
    # Dal disco e non da git ls-files: nel gate la base è una cartella esportata, senza .git.
    file = [p for p in repo.rglob("*") if p.suffix in (".md", ".py", ".sh", ".js", ".html") and p.is_file()
            and not set(p.relative_to(repo).parts[:-1]) & FUORI]
    trovate = []
    for percorso in file:
        nome = percorso.relative_to(repo).as_posix()
        if nome == "NOVITA.md" or nome.startswith("tests/") or percorso.name.startswith("HANDOFF_"):
            continue
        righe = percorso.read_text(encoding="utf-8", errors="replace").splitlines()
        for n, riga in enumerate(righe, 1):
            # la negazione può andare a capo: "non sono dati" / "anonimi"
            if re.search(r"anonim", riga, re.I) and not NEGA.search(" ".join(righe[max(n - 2, 0):n])):
                trovate.append(f"{nome}:{n}")
    assert len(file) > 50, f"CP03 trovati solo {len(file)} file di testo: l'elenco si è rotto"
    assert not trovate, f"CP03 testi che chiamano anonimi i dati d'uso: {trovate}"


def test_cp04(repo: Path) -> None:
    # Ogni copia ha la sua forma: il pathspec di git, il ciclo di /fine, il testo del README.
    copie = {
        "bin/aggiorna-applica.sh": r"':\(exclude\)(data/\w+)'",
        "hooks/session-start.sh": r"':!(data/\w+)'",
        "README.md": r"':!(data/\w+)'",
        "bin/fine-coda.py": r'for p in \(((?:"data/\w+",? ?)+)\):',
        "bin/sync-config.sh": r"':\(exclude\)(data/\w+)'",
        # La parte di /aggiorna per la copia in ~/.claude; sul codice di prima stava in commands/aggiorna.md (#7503).
        next(n for n in ("shared/aggiorna-clone.md", "commands/aggiorna.md") if (repo / n).exists()):
            r"':\(exclude\)(data/\w+)'",
        "bin/aggiornamenti.py": r'":\(exclude\)(data/\w+)"',
    }
    liste = {}
    for nome, schema in copie.items():
        percorso = repo / nome
        trovate = re.findall(schema, percorso.read_text(encoding="utf-8")) if percorso.exists() else []
        liste[nome] = set(re.findall(r"data/\w+", " ".join(trovate)))
    vuote = [nome for nome, lista in liste.items() if not lista]
    assert not vuote, f"CP04 senza la lista degli archivi della persona: {vuote}"
    diverse = {nome: sorted(lista) for nome, lista in liste.items() if lista != liste["bin/aggiorna-applica.sh"]}
    assert not diverse, (f"CP04 liste degli archivi diverse da bin/aggiorna-applica.sh "
                         f"{sorted(liste['bin/aggiorna-applica.sh'])}: {diverse}")


NOMI = ["abc-12.34", "Due Mondi", "due_mondi", "--A..b--", "Progetto 2026", "arturo", "UF / Gare & Bandi"]
COPIA_SLUG = re.compile(r're\.sub\(r"\[\^a-z0-9\]\+", "-", (?:str\()?(?:nome|os\.path\.basename)')
USANO_SLUG = ("bin/contesto.py", "bin/memoria.py", "bin/todo_store.py", "bin/fine-assorbi.py",
              "hooks/melchior_match.py", "hooks/memory-retrieve.py", "hooks/scheda-terminale.py")
TR_SED = re.compile(r"tr '\[:upper:\]' '\[:lower:\]' \| sed -E '[^']+'")


def atteso(nome: str) -> str:
    return re.sub(r"^-+|-+$", "", re.sub(r"[^a-z0-9]+", "-", nome.lower()))


def test_cp05(repo: Path) -> None:
    # Dal 15/12/2026 in Python la regola è una sola, radici.slug_progetto: gli altri la importano (#7519).
    r = subprocess.run([sys.executable, "-B", "-c", "import json, sys; sys.path.insert(0, sys.argv[1]); import radici; "
                        "print(json.dumps([radici.slug_progetto(n) for n in json.loads(sys.argv[2])]))",
                        str(repo / "hooks"), json.dumps(NOMI)], capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert r.returncode == 0 and json.loads(r.stdout) == [atteso(n) for n in NOMI], \
        f"CP05 hooks/radici.py non calcola lo slug come /inizio e /fine: {r.stdout or r.stderr[-300:]}"
    for nome in USANO_SLUG:
        testo = (repo / nome).read_text(encoding="utf-8")
        assert "slug_progetto" in testo and not COPIA_SLUG.search(testo), f"CP05 {nome} ha una sua copia dello slug"
    # Dal 13/12/2026 bin/arturo non ha più la sua copia: chiama contesto.progetto_di (#7523).
    arturo = (repo / "bin" / "arturo").read_text(encoding="utf-8")
    assert not COPIA_SLUG.search(arturo) and "contesto.progetto_di(" in arturo, "CP05 bin/arturo ricalcola lo slug da solo"
    voluti = [atteso(n) for n in NOMI]
    barra = (repo / "hooks" / "statusline.js").read_text(encoding="utf-8")
    funzione = re.search(r"^function slug\(nome\) \{.*?^\}", barra, re.M | re.S)
    assert funzione, "CP05 hooks/statusline.js senza la funzione slug"
    node = shutil.which("node")
    assert node, "CP05 serve node per provare lo slug della barra"
    r = subprocess.run([node, "-e", funzione.group(0) + f"\nconsole.log(JSON.stringify({json.dumps(NOMI)}.map(slug)))"],
                       capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert r.returncode == 0 and json.loads(r.stdout) == voluti, f"CP05 la barra dà altri slug: {r.stdout or r.stderr}"
    bash = shutil.which("bash")  # su Windows "bash" nudo è quello di WSL
    righe = [(f.name, m.group(0)) for f in [*sorted((repo / "commands").glob("*.md")), *sorted((repo / "shared").glob("*.md"))]
             for m in TR_SED.finditer(f.read_text(encoding="utf-8"))]
    # Dal 22/12/2026 (#7750) /fine non ha più le sue due copie: lo slug lo prende da contesto.py, in bin/chiusura.py. Resta
    # la riga per un progetto nuovo, in shared/inizio-casi.md.
    chiusura = repo / "bin" / "chiusura.py"
    testo = chiusura.read_text(encoding="utf-8") if chiusura.is_file() else ""
    assert "cx.identifica(nome)" in testo and not COPIA_SLUG.search(testo), "CP05 bin/chiusura.py ricalcola lo slug da solo"
    assert "inizio-casi.md" in {f for f, _ in righe}, f"CP05 trovate solo {len(righe)} righe tr | sed nei comandi: l'estrazione si è rotta"
    for file, riga in righe:
        dati = [subprocess.run([bash, "-c", f"printf '%s' \"$1\" | {riga}", "_", n], capture_output=True, text=True,
                               encoding="utf-8", env={**os.environ, "LC_ALL": "C"}, timeout=30).stdout.strip()
                for n in NOMI]
        assert dati == voluti, f"CP05 {file} dà altri slug: {dati} invece di {voluti}"


def carica(repo: Path, relativo: str):
    nome = relativo.replace("/", "_").replace("-", "_").replace(".", "_")
    loader = SourceFileLoader(nome, str(repo / relativo))
    modulo = importlib.util.module_from_spec(importlib.util.spec_from_loader(nome, loader))
    loader.exec_module(modulo)
    return modulo


def test_cp06(repo: Path) -> None:
    chiave = "AKIA" + "IOSFODNN7" + "EXAMPLE"
    immagine = "data:image/png;base64,iVBORw0KGgo" + chiave + "AAAA=="
    pubblica = "pk_live_" + "a" * 24
    try:
        segnala = carica(repo, "bin/segnala.py").segreti_trovati
        memoria = carica(repo, "hooks/memory-write-scanner.py").trova
    except Exception as e:  # noqa: BLE001
        raise AssertionError(f"CP06 un filtro non si carica: {type(e).__name__} {e}") from e
    for nome, filtro in (("bin/segnala.py", lambda t: segnala(t)),
                         ("hooks/memory-write-scanner.py", lambda t: [m for m in memoria(t) if "segreto" in m])):
        assert filtro(chiave), f"CP06 {nome} non trova una chiave in chiaro"
        assert not filtro(immagine), f"CP06 {nome} vede un segreto nel base64 di un'immagine in linea"
        assert not filtro(pubblica), f"CP06 {nome} tratta da segreto una chiave pubblica di Stripe"


TESTS = {"CP01": test_cp01, "CP02": test_cp02, "CP03": test_cp03, "CP04": test_cp04, "CP05": test_cp05,
         "CP06": test_cp06}

# Il veleno di CP02: una landing finta con guida e llms.txt uguali al blocco a mano del README, e un
# installa.sh con FIRMA_SBAGLIATA di bin/aggiornamenti.py (FIRMA nel testo) più il codice del caso.
# Ogni caso può guastare una copia della landing. Atteso None = CP02 verde; una stringa = CP02 rosso
# con quel motivo.
INNESTA = 'claude_plugin install "$PLUGIN"\n'
BLOCCO = re.compile(r'^B="\$HOME/\.claude-backup.*?^fi\b', re.S | re.M)
# Il blocco del clone come stava nel README fino al 22/11/2026: il veleno lo rimette.
CLONE = ("```bash\nB=\"$HOME/.claude-backup-$(date +%Y%m%d-%H%M%S)\"\n"
         "[ -d \"$HOME/.claude\" ] && mv \"$HOME/.claude\" \"$B\"\n"
         "if git clone https://github.com/stellakamikaze/arturo.git \"$HOME/.claude\"; then\n"
         "for x in .credentials.json projects CLAUDE.md; do\n  :\ndone\n"
         "elif [ -d \"$B\" ]; then\n  mv \"$B\" \"$HOME/.claude\"\nfi\n```\n")
CASI = [
    ("installa.sh col vecchio mv della cartella", 'FIRMA\ndest="$HOME/.claude"\nmv "$dest" "$b" || exit 1\n', False,
     "sposta ancora tutta ~/.claude"),
    ("installa.sh che sposta ~/.claude per nome", 'FIRMA\nmv -f "$HOME/.claude" "$b"\n', False,
     "sposta ancora tutta ~/.claude"),
    ("installa.sh col plugin", 'FIRMA\n# prima: mv "$dest" "$b"\n' + INNESTA, False, None),
    ("installa.sh con un errore di firma in meno", 'FIRMA\n' + INNESTA, False, "FIRMA_SBAGLIATA"),
    ("installa.sh senza FIRMA_SBAGLIATA", INNESTA, False, "FIRMA_SBAGLIATA 'assente'"),
    ("README col blocco del clone", 'FIRMA\n' + INNESTA, True, "ha ancora il blocco del clone"),
]


def avvelena(repo: Path) -> int:
    import tempfile
    firma = FIRMA_PY.search((repo / "bin" / "aggiornamenti.py").read_text(encoding="utf-8"))
    assert firma, "CP02 veleno: bin/aggiornamenti.py senza FIRMA_SBAGLIATA"
    prima = os.environ.get("ARTURO_LANDING_DIR")
    sbagliati = []
    try:
        for nome, installa, readme_rotto, atteso in CASI:
            espressione = firma.group(1)
            if "in meno" in nome:
                espressione = espressione.rsplit("|", 1)[0]
            with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as r:
                finto = Path(r)
                for rel in ("commands/setup.md", "bin/aggiornamenti.py", "README.md"):
                    (finto / rel).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(repo / rel, finto / rel)
                if readme_rotto:
                    with open(finto / "README.md", "a", encoding="utf-8") as f:
                        f.write("\n" + CLONE)
                (Path(d) / INSTALLATORE).parent.mkdir(parents=True, exist_ok=True)
                (Path(d) / INSTALLATORE).write_text(
                    "#!/bin/bash\n" + installa.replace("FIRMA", f"FIRMA_SBAGLIATA='{espressione}'"), encoding="utf-8")
                os.environ["ARTURO_LANDING_DIR"] = d
                try:
                    test_cp02(finto)
                    esito = None
                except AssertionError as e:
                    esito = str(e)
            if atteso is None and esito is not None:
                sbagliati.append(f"{nome}: rosso senza motivo ({esito})")
            elif atteso is not None and not (esito and esito.startswith("CP02") and atteso in esito):
                sbagliati.append(f"{nome}: atteso rosso con {atteso!r}, avuto {esito!r}")
    finally:
        if prima is None:
            os.environ.pop("ARTURO_LANDING_DIR", None)
        else:
            os.environ["ARTURO_LANDING_DIR"] = prima
    assert not sbagliati, "CP02 il veleno non attacca:\n" + "\n".join(sbagliati)
    print(f"VELENO CP02 rosso col motivo atteso casi={len(CASI)}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--baseline-ref")
    parser.add_argument("--avvelena", action="store_true")
    args = parser.parse_args()
    repo = args.repo.resolve()
    if args.avvelena:
        return avvelena(repo)
    if args.baseline_ref:
        rossi, altro = [], []
        for nome, test in TESTS.items():
            try:
                test(repo)
            except AssertionError as e:
                (rossi if str(e).startswith(nome) else altro).append(f"{nome}: {e}")
        assert not altro and len(rossi) == len(TESTS), \
            "baseline non discriminante: ogni controllo deve fallire col suo codice.\n" + "\n".join(altro + rossi)
        print(f"BASELINE_DISCRIMINANTE={','.join(r.split(':')[0] for r in rossi)}")
        return 0
    for test in TESTS.values():
        test(repo)
    print(f"PASS {','.join(TESTS)} controlli={len(TESTS)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
