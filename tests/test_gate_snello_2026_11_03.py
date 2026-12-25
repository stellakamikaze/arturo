#!/usr/bin/env python3
"""GS01-GS26: il gate snello (3/11/2026), cioè tests/esegui_gate.py che fa girare i lavori del gate in parallelo.

GS01 un lavoro rosso non ferma gli altri: due rossi in liste diverse (un banco e una controprova) escono
     tutti e due nel rapporto, i verdi girano lo stesso e l'esecutore esce 1.
GS02 due worker hanno HOME e TMPDIR diversi: un lavoro che scrive nella sua HOME non si vede dall'altro.
     TEMP e TMP valgono come TMPDIR: su Windows Node, PowerShell e i programmi nativi leggono quelle, e le
     cartelle dei banchi restavano nella Temp vera (9.055 voci su un PC Windows il 22/11/2026, #6443).
GS03 l'ordine segue i tempi dell'ultimo giro (prima i lunghi); senza tempi segue le liste.
GS04 --rossi rifà solo i rossi del giro prima e stampa PARZIALE.
GS05 una controprova verde, al giro dopo con banco, fonti e base uguali, si salta e la riga finale la
     conta; una controprova rossa non entra in cache e si rifà (controprove in cache, 3/11/2026).
GS06 una controprova si rifà se cambia il banco, o un file che il banco importa (le sue fonti).
GS07 --rilascio, e ARTURO_GATE_RILASCIO=1, rifanno tutte le controprove anche in cache.
GS08 --toccati fa girare solo i lavori con una fonte fra i file cambiati e stampa PARZIALE.
GS09 --elenchi (il gate vero): un test_*.py in tests/ fuori dagli elenchi, un banco due volte, uno con --avvelena fuori da
     VELENI e un nome in lista senza file fanno rosso col nome; con gli elenchi completi esce 0 (review del
     7/11/2026, finding 94).
GS10 un banco non eredita ARTURO_CODICE né la cartella bin del codice nel PATH dalla sessione che lancia il
     gate: con Arturo installato come plugin /inizio nella HOME finta si credeva un plugin (10/11/2026, #5206).
     Neppure il terminale della sessione: gli hook di prova facevano suonare Volta (11/12/2026).
GS11 un banco vede i pacchetti del sito utente di chi lancia il gate, anche nella HOME finta: su un Mac il sito
     utente sta sotto la HOME, e PyYAML installato solo lì dava quattro banchi rossi (22/11/2026, #6426). La base
     viene dalla HOME vera che verifica-allineamento.sh passa in ARTURO_GATE_HOME_VERA, e quella variabile non
     arriva al banco. Dove il sito utente non segue la HOME (Windows: APPDATA) il caso è un SALTO.
GS12 con ARTURO_GATE_BASE=<commit> --toccati confronta da quel commit: un cambio già in commit fa girare il suo
     banco, come serve alla CI sul push a dev (revisione del 22/11/2026, A1). Una base che non esiste ferma il
     gate con FAIL, e la variabile non arriva ai banchi.
GS13 .github/workflows/gate.yml fa girare il gate solo nel repository pubblico, in sola lettura e senza segreti:
     --toccati con ARTURO_GATE_BASE sul push a dev, --rilascio sul tag e a mano. Il nome della run dice il modo
     ("gate rilascio"), perché la firma del rilascio lo cerca. Azioni fissate a un commit. Sistemi e parti
     (ARTURO_GATE_PARTE) li sceglie il job scelta con tests/matrice_gate.py (1/12/2026). Dal 4/12/2026
     (rilievi n. 24 e 54): la base di --toccati è l'ultima run verde (matrice_gate.py --solo-base, coi soli
     permessi actions: read nel job scelta), Claude Code e PyYAML hanno una versione fissata, e ogni notte un giro
     "gate notturno" prova l'ultima Claude Code. setup-bun non c'è più.

GS14 --parte I/N (24/11/2026): le N parti insieme fanno ogni lavoro una volta sola, anche quelli di --in-fila,
     e due lanci della stessa parte scelgono gli stessi lavori. Una parte fuori da 1..N ferma il gate.
GS15 le parti seguono tests/gate-pesi.json: il lavoro pesante sta da solo nella sua parte. Il controllo degli
     elenchi gira solo nella parte 1: nelle altre un elenco incompleto non fa rosso due volte.
GS16 con --toccati un veleno oltre VELENO_PESANTE secondi nei pesi aspetta il rilascio, e la riga lo dice; il
     suo banco e i veleni leggeri girano. Con --rilascio gira anche il veleno pesante (1/12/2026).
GS17 --toccati segue le fonti a catena (revisione del 4/12/2026, rilievo n. 33): un modulo importato da un
     modulo che il banco nomina, un .py nominato da uno script .sh di hooks/, e il modulo di un sottocomando di
     bin/arturo che il banco lancia ("note" porta a bin/note_finestra.py). Un banco che non li usa non gira.
GS18 la cartella del gate dentro un repository git ferma il gate prima dei lavori (rilievo n. 52): le guardie la
     credevano un progetto e GC04, GC08, AT03, AT08 e PR03 davano rossi falsi. `fuori-da-git` esce 1 e dice il
     repository; fuori da ogni repository esce 0.
GS19 con --toccati il controllo degli elenchi gira lo stesso (rilievo n. 23): un banco nuovo fuori elenco fa rosso
     anche senza file cambiati. Con --rossi non gira.
GS20 `sintassi` prova bash -n, py_compile e node --check su tutti i file del repository (rilievo n. 23): un file
     rotto per tipo esce col suo nome e il codice 1; i file buoni, anche uno script del tool Workflow, escono 0.
GS21 tests/verifica-allineamento.sh sceglie la cartella delle prove con `fuori-da-git` prima di crearla, e con
     --toccati lancia sintassi, i test del server e audit.sh --strict prima dell'uscita PARZIALE (rilievi n. 52 e
     23). Con --toccati prende la base da `esegui_gate.py base` prima del lucchetto, e i test del server la usano.
GS22 un banco che stampa un salto con print invece di salti_windows.dichiara() fa rosso il controllo degli
     elenchi (rilievo n. 53): quel salto non arrivava alla riga finale del gate.
GS23 senza ARTURO_GATE_BASE --toccati parte dal merge-base con origin/dev (5/12/2026): un cambio già in commit
     sul ramo fa girare il suo banco, e la riga BASE lo dice. Senza origin/dev il gate si ferma e chiede la
     variabile, senza far girare niente. Con HEAD come base il giro era vuoto e verde.
GS24 con --toccati una controprova gira solo se è cambiato il banco, un modulo di tests/ che importa o la sua riga
     in verifica-allineamento.sh: un cambio al codice provato la lascia al rilascio, e la riga lo dice. Il banco
     gira lo stesso. Con --rilascio la controprova torna (12/12/2026, #7503).
GS25 un lavoro rosso nel giro insieme si ripete da solo: se passa esce come INSTABILE, col suo errore, e il gate è
     verde; un rosso vero resta rosso (GS01). Su una macchina senza tempi l'ordine segue tests/gate-pesi.json, e i
     lavori insieme sono uno per processore, fino a 8 (16/12/2026: sul Mac di GitHub erano uno, 65 minuti).
GS26 .claude/skills/verify/banchi.py, lo script della skill verify (25/12/2026, #7822): per un file cambiato elenca il
     banco che lo nomina e dice SENZA BANCO, con uscita 1, per un file di codice che nessun banco prova. --lancia fa
     girare i banchi (con --veleni anche veleni e controprove) con una HOME finta e senza le variabili della sessione, esce 1 con un rosso e ne mostra il
     motivo, non tocca i rossi registrati dall'ultimo gate e rifiuta un banco che non sta negli elenchi. --prima REF
     prova il banco di adesso sul codice di REF: esce 0 se lì è rosso, 1 se è verde.

Ogni caso gira su un repository finto con banchi finti, così misura l'esecutore e non i banchi veri.
Con --avvelena girano tre esecutori rotti. Uno ignora il codice d'uscita dei lavori: GS01 e GS04 devono
essere rossi. Uno salta sempre le controprove: rossi GS05, GS06 e GS07. Uno non le salta mai: rosso GS05.
Uno non confronta gli elenchi: rosso GS09. Uno dà a ogni parte tutti i lavori: rossi GS14 e GS15. Uno ignora
i pesi: rosso GS15. Uno confronta gli elenchi in ogni parte: rosso GS15. Uno passa ai banchi l'ambiente intero: rosso GS10. Uno non passa
la base del sito utente: rosso GS11. Uno confronta sempre da HEAD: rosso GS12. Uno non rimanda mai i veleni
pesanti: rosso GS16. Uno li rimanda anche al rilascio: rosso GS16. Uno che rifà sempre le controprove, uno che
non guarda gli elenchi: rosso GS24. Uno senza catena delle fonti, uno senza
sottocomandi: rosso GS17. Uno che non guarda la cartella: rosso GS18. Due che saltano gli elenchi con --toccati:
rosso GS19. Uno che non legge l'esito della sintassi: rosso GS20. Uno che non cerca i salti stampati: rosso GS22.
Uno che senza la variabile confronta da HEAD: rosso GS23. Quattro copie rotte di verifica-allineamento.sh: rosso GS21.
Quattro copie rotte di banchi.py: rosso GS26.

Sulla base 177852f ogni controllo deve fallire con un AssertionError che comincia con il suo codice.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml
from typing import Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
from salti_windows import dichiara  # noqa: E402

GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@example.invalid", "GIT_CONFIG_GLOBAL": os.devnull}
BANCHI = {
    "ok_a.py": "print('PASS a')\n",
    "ok_b.py": "print('PASS b')\n",
    "rosso.py": "import sys\nprint('ROTTO-X')\nsys.exit(1)\n",
    "rosso2.py": "import sys\nprint('ROTTO-Y')\nsys.exit(1)\n",
    "casa.py": (
        "import json, os, sys, time\nfrom pathlib import Path\n"
        "nome = Path(sys.argv[0]).stem\nhome = Path(os.environ['HOME'])\n"
        "(home / f'segno-{nome}').write_text('x')\ntime.sleep(1.5)\n"
        "altri = sorted(p.name for p in home.glob('segno-*') if p.name != f'segno-{nome}')\n"
        "Path(os.environ['GS_OUT'], nome + '.json').write_text(json.dumps("
        "{'home': str(home), 'tmp': os.environ['TMPDIR'], 'temp': os.environ.get('TEMP'), "
        "'tmp2': os.environ.get('TMP'), 'altri': altri}))\n"),
}
BANCHI["casa2.py"] = BANCHI["casa.py"]
BANCHI["ambiente.py"] = (
    "import json, os\nfrom pathlib import Path\n"
    "Path(os.environ['GS_OUT'], 'ambiente.json').write_text(json.dumps("
    "{'codice': os.environ.get('ARTURO_CODICE'), 'path': os.environ.get('PATH', ''), "
    "'terminale': [k for k in ('HC_TERMINAL_ID', 'CLAUDE_JOB_DIR', 'CLAUDE_CODE_SESSION_ID') if k in os.environ], "
    "'config': os.environ.get('CLAUDE_CONFIG_DIR')}))\n")
BANCHI["sito.py"] = (
    "import json, os\nfrom pathlib import Path\n"
    "try:\n    import gs11_modulo  # noqa: F401\n    visto = True\nexcept ImportError:\n    visto = False\n"
    "Path(os.environ['GS_OUT'], 'sito.json').write_text(json.dumps("
    "{'visto': visto, 'base': os.environ.get('PYTHONUSERBASE'), 'vera': os.environ.get('ARTURO_GATE_HOME_VERA')}))\n")
BANCHI["instabile.py"] = (
    "import os, sys\nfrom pathlib import Path\nsegno = Path(os.environ['GS_OUT'], 'gia')\n"
    "if segno.exists():\n    print('PASS')\n    sys.exit(0)\n"
    "segno.write_text('x')\nprint('ROTTO-CARICO')\nsys.exit(1)\n")
BANCHI["aiuto.py"] = "VALORE = 1\n"
BANCHI["usa_aiuto.py"] = "import aiuto\nprint('PASS', aiuto.VALORE)\n"
SALTO = "        if not rilascio and x.impronta and impronte.get(x.id) == x.impronta:\n"
VELENI = (
    (("GS25",), "    for x in [x for x in paralleli if x.rosso]:\n", "    for x in []:\n"),
    (("GS25",), "{**leggi_pesi(root), **tempi}", "tempi"),
    (("GS25",), "max(1, min(8, os.cpu_count() or 2))", "max(1, min(4, (os.cpu_count() or 2) // 2))"),
    (("GS01", "GS04"), "        lavoro.rosso = p.returncode != 0\n", "        lavoro.rosso = False\n"),
    (("GS05", "GS06", "GS07"), SALTO, "        if True:\n"),
    (("GS05",), SALTO, "        if False:\n"),
    (("GS09",), "    incompleti = elenchi_incompleti(root, a) if a.elenchi", "    incompleti = [] if a.elenchi"),
    (("GS10",), "        e = dict(ambiente_pulito(), HOME=", "        e = dict(os.environ, HOME="),
    (("GS11",), "        e.update(base_utente())\n", "        pass\n"),
    (("GS12",), '    base = os.environ.get(BASE_TOCCATI, "").strip()\n', '    base = "HEAD"\n'),
    (("GS23",), '        base = mb.stdout.strip() if mb.returncode == 0 else ""\n', '        base = "HEAD"\n'),
    (("GS14", "GS15"), "        if i == parte - 1:\n", "        if True:\n"),
    (("GS15",), "        carico[i] += pesi.get(x.id, mediana)\n", "        carico[i] += 1.0\n"),
    (("GS15",), "if a.elenchi and parte == 1 and not", "if a.elenchi and not"),
    (("GS16",), 'x.tipo == "veleno" and v_pesi.get(x.id, 0.0) > VELENO_PESANTE]', "False]"),
    (("GS16",), "        if not rilascio:\n            v_pesi", "        if True:\n            v_pesi"),
    (("GS24",), "            if ferme:\n", "            if False:\n"),
    (("GS24",), "if x.tipo == \"controprova\" and x.banco not in righe\n", "if x.tipo == \"controprova\"\n"),
    (("GS17",), "            coda = sorted(fonti)\n", "            coda = []\n"),
    (("GS17",), "        return {f for n, f in self.comandi().items() if n in nomi}\n", "        return set()\n"),
    (("GS18",), "    sopra = repo_sopra(fixture)\n    if sopra is not None:\n",
     "    sopra = repo_sopra(fixture)\n    if False:\n"),
    (("GS19",), "and parte == 1 and not a.rossi else []", "and parte == 1 and not (a.rossi or a.toccati) else []"),
    (("GS19",), "            return 1 if incompleti else 0\n", "            return 0\n"),
    (("GS20",), "    return None if p.returncode == 0 else", "    return None if True else"),
    (("GS22",), '        if f.name != "salti_windows.py" and SALTO_STAMPATO.search(',
     '        if False and SALTO_STAMPATO.search('),
)
# Veleni su verifica-allineamento.sh: GS21 lo legge accanto all'esecutore.
VELENI_SCRIPT = (
    (("GS21",), 'if ! sopra=$(python3 -B "$ROOT/tests/esegui_gate.py" fuori-da-git "$BASE_PROVE"); then',
     'if ! sopra=$(true); then'),
    (("GS21",), '    python3 -B "$ROOT/tests/esegui_gate.py" sintassi --root "$REPO" --cartella "$FIXTURE/sintassi" || ESITO=1\n',
     '    true\n'),
    (("GS21",), '    bash "$REPO/skills/system-audit/audit.sh" --strict || { echo', '    true || { echo'),
    (("GS21",), 'ARTURO_GATE_BASE=$(python3 -B "$ROOT/tests/esegui_gate.py" base --root "$ROOT") || exit 2',
     'ARTURO_GATE_BASE=HEAD'),
)

# Veleni su .claude/skills/verify/banchi.py: GS26 lo legge dalla radice dell'esecutore.
VERIFY = Path(".claude") / "skills" / "verify" / "banchi.py"
VELENI_VERIFY = (
    (("GS26",), "        return 1 if rossi else 0\n", "        return 0\n"),
    (("GS26",), "    return 1 if scoperti else 0\n", "    return 0\n"),
    (("GS26",), "    if ignoti:\n", "    if False:\n"),
    (("GS26",), "str(w.base(root, self.ref))]", "str(w.repo)]"),
)


class Salto(Exception):
    """Un caso che su questa piattaforma non ha cosa provare: SALTO nel gate, rosso nella controprova."""


class Lab:
    def __init__(self, base: Path, esecutore: Path) -> None:
        self.root = base / "repo"
        (self.root / "tests").mkdir(parents=True)
        (self.root / "tests" / "esegui_gate.py").write_bytes(esecutore.read_bytes())
        for nome, testo in BANCHI.items():
            (self.root / "tests" / nome).write_text(testo, encoding="utf-8")
        env = dict(os.environ, **GIT_ENV)
        # origin/dev sul primo commit, come in un clone: senza ARTURO_GATE_BASE --toccati parte da lì (GS23).
        for c in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "finto"],
                  ["update-ref", "refs/remotes/origin/dev", "HEAD"]):
            subprocess.run(["git", "-C", str(self.root), *c], env=env, check=True, capture_output=True)
        self.base = base
        self.giro = 0

    def esegui(self, *argomenti: str, env: Optional[Dict[str, str]] = None) -> subprocess.CompletedProcess:
        self.giro += 1
        fixture = self.base / f"fixture{self.giro}"
        return subprocess.run([sys.executable, "-B", str(self.root / "tests" / "esegui_gate.py"), "esegui",
                               "--root", str(self.root), "--fixture", str(fixture), *argomenti],
                              capture_output=True, text=True, encoding="utf-8", timeout=300,
                              env=dict(self._ambiente(), **(env or {})))

    @staticmethod
    def _ambiente() -> Dict[str, str]:
        # Il gate del rilascio gira con ARTURO_GATE_RILASCIO=1 e il banco lo ereditava: GS05, che prova il salto
        # delle controprove in cache, diventava rosso proprio nel gate del tag (4/11/2026). Lo decide ogni caso.
        # Lo stesso per ARTURO_GATE_BASE della CI: GS08 e GS12 la decidono da soli.
        return {k: v for k, v in os.environ.items() if k not in ("ARTURO_GATE_RILASCIO", "ARTURO_GATE_BASE")}

    def tempi(self) -> Path:
        return self.root / ".git" / "arturo-gate-tempi.json"

    def scrivi(self, nome: str, testo: str) -> None:
        (self.root / "tests" / nome).write_text(testo, encoding="utf-8")

    def commit(self, messaggio: str, ramo: bool = False) -> str:
        """Un commit. Di norma origin/dev lo segue, come dopo un push; con `ramo` resta indietro (GS23)."""
        env = dict(os.environ, **GIT_ENV)
        passi = [["add", "-A"], ["commit", "-q", "-m", messaggio]]
        if not ramo:
            passi.append(["update-ref", "refs/remotes/origin/dev", "HEAD"])
        for c in passi:
            subprocess.run(["git", "-C", str(self.root), *c], env=env, check=True, capture_output=True)
        return subprocess.run(["git", "-C", str(self.root), "rev-parse", "HEAD"], capture_output=True, text=True,
                              check=True).stdout.strip()


def esecutore_di(repo: Path, codice: str) -> Path:
    f = repo / "tests" / "esegui_gate.py"
    assert f.is_file(), f"{codice} manca tests/esegui_gate.py"
    return f


def ordine(uscita: str) -> List[str]:
    return [r.split()[-1] for r in uscita.splitlines() if r.startswith(("OK ", "ROSSO "))]


def test_gs01(esecutore: Path) -> None:
    with tempfile.TemporaryDirectory() as t:
        lab = Lab(Path(t), esecutore)
        r = lab.esegui("--lavori", "2", "--banchi", "ok_a.py", "rosso.py", "--controprove", "rosso2.py HEAD",
                       "--veleni", "ok_b.py")
        out = r.stdout + r.stderr
        assert r.returncode == 1, f"GS01 con due rossi l'esecutore esce {r.returncode}: {out[-400:]}"
        for atteso in ("=== ROSSO banco:rosso.py", "ROTTO-X", "=== ROSSO controprova:rosso2.py@HEAD", "ROTTO-Y"):
            assert atteso in out, f"GS01 il rapporto non dice {atteso!r}: {out[-600:]}"
        fatti = ordine(out)
        assert "banco:ok_a.py" in fatti and "veleno:ok_b.py" in fatti, f"GS01 dopo un rosso i verdi non girano: {fatti}"


def test_gs02(esecutore: Path) -> None:
    with tempfile.TemporaryDirectory() as t:
        lab = Lab(Path(t), esecutore)
        uscite = Path(t) / "uscite"
        uscite.mkdir()
        r = lab.esegui("--lavori", "2", "--banchi", "casa.py", "casa2.py", env={"GS_OUT": str(uscite)})
        assert r.returncode == 0, f"GS02 l'esecutore esce {r.returncode}: {(r.stdout + r.stderr)[-400:]}"
        a, b = (json.loads((uscite / f"{n}.json").read_text(encoding="utf-8")) for n in ("casa", "casa2"))
        assert a["home"] != b["home"] and a["tmp"] != b["tmp"], f"GS02 i due worker condividono HOME o TMPDIR: {a} {b}"
        assert not a["altri"] and not b["altri"], f"GS02 un worker vede i file dell'altro: {a['altri']} {b['altri']}"
        for x in (a, b):
            assert x["temp"] == x["tmp"] and x["tmp2"] == x["tmp"], f"GS02 TEMP o TMP diversi da TMPDIR: {x}"


def test_gs03(esecutore: Path) -> None:
    with tempfile.TemporaryDirectory() as t:
        lab = Lab(Path(t), esecutore)
        r = lab.esegui("--lavori", "1", "--banchi", "ok_a.py", "ok_b.py")
        assert ordine(r.stdout) == ["banco:ok_a.py", "banco:ok_b.py"], f"GS03 senza tempi non segue le liste: {r.stdout!r}"
        lab.tempi().write_text(json.dumps({"banco:ok_a.py": 1, "banco:ok_b.py": 50}), encoding="utf-8")
        r = lab.esegui("--lavori", "1", "--banchi", "ok_a.py", "ok_b.py")
        assert ordine(r.stdout) == ["banco:ok_b.py", "banco:ok_a.py"], f"GS03 il lavoro lungo non parte per primo: {r.stdout!r}"


def test_gs04(esecutore: Path) -> None:
    with tempfile.TemporaryDirectory() as t:
        lab = Lab(Path(t), esecutore)
        liste = ("--lavori", "2", "--banchi", "ok_a.py", "rosso.py", "--controprove", "rosso2.py HEAD")
        lab.esegui(*liste)
        r = lab.esegui("--rossi", *liste)
        fatti = ordine(r.stdout)
        assert sorted(fatti) == ["banco:rosso.py", "controprova:rosso2.py@HEAD"], f"GS04 --rossi non rifà solo i rossi: {fatti}"
        assert "PARZIALE" in r.stdout and r.returncode == 1, f"GS04 --rossi non dice PARZIALE o non esce 1: {r.returncode} {r.stdout[-300:]!r}"


def saltate(uscita: str) -> int:
    for riga in uscita.splitlines():
        if riga.startswith("LAVORI:") and "controprove saltate=" in riga:
            return int(riga.split("controprove saltate=")[1].split()[0])
    return -1


def test_gs05(esecutore: Path) -> None:
    with tempfile.TemporaryDirectory() as t:
        lab = Lab(Path(t), esecutore)
        liste = ("--lavori", "2", "--controprove", "ok_a.py HEAD", "rosso2.py HEAD")
        r = lab.esegui(*liste)
        assert "controprova:ok_a.py@HEAD" in ordine(r.stdout), f"GS05 al primo giro la controprova non gira: {r.stdout!r}"
        r = lab.esegui(*liste)
        fatti = ordine(r.stdout)
        assert "controprova:ok_a.py@HEAD" not in fatti and saltate(r.stdout) == 1, \
            f"GS05 con banco e base uguali la controprova verde non si salta: {fatti} {r.stdout[-300:]!r}"
        assert "controprova:rosso2.py@HEAD" in fatti, f"GS05 una controprova rossa è finita in cache: {fatti}"


def test_gs06(esecutore: Path) -> None:
    with tempfile.TemporaryDirectory() as t:
        lab = Lab(Path(t), esecutore)
        liste = ("--lavori", "2", "--controprove", "ok_a.py HEAD", "usa_aiuto.py HEAD")
        lab.esegui(*liste)
        lab.scrivi("ok_a.py", "print('PASS a, cambiato')\n")
        lab.scrivi("aiuto.py", "VALORE = 2\n")
        r = lab.esegui(*liste)
        fatti = sorted(ordine(r.stdout))
        assert fatti == ["controprova:ok_a.py@HEAD", "controprova:usa_aiuto.py@HEAD"] and saltate(r.stdout) == 0, \
            f"GS06 con banco o fonte cambiati la controprova non si rifà: {fatti} {r.stdout[-300:]!r}"


def test_gs07(esecutore: Path) -> None:
    with tempfile.TemporaryDirectory() as t:
        lab = Lab(Path(t), esecutore)
        liste = ("--lavori", "1", "--controprove", "ok_a.py HEAD", "ok_b.py HEAD")
        lab.esegui(*liste)
        for argomenti, env in ((("--rilascio",), None), ((), {"ARTURO_GATE_RILASCIO": "1"})):
            r = lab.esegui(*argomenti, *liste, env=env)
            fatti = sorted(ordine(r.stdout))
            assert fatti == ["controprova:ok_a.py@HEAD", "controprova:ok_b.py@HEAD"] and saltate(r.stdout) == 0, \
                f"GS07 al rilascio ({argomenti or env}) non girano tutte le controprove: {fatti} {r.stdout[-300:]!r}"


def test_gs08(esecutore: Path) -> None:
    with tempfile.TemporaryDirectory() as t:
        lab = Lab(Path(t), esecutore)
        liste = ("--lavori", "2", "--banchi", "ok_a.py", "ok_b.py", "usa_aiuto.py", "--veleni", "ok_a.py")
        r = lab.esegui("--toccati", *liste)
        assert ordine(r.stdout) == [] and "PARZIALE" in r.stdout and r.returncode == 0, \
            f"GS08 senza file cambiati --toccati fa girare qualcosa: {r.returncode} {r.stdout[-300:]!r}"
        lab.scrivi("aiuto.py", "VALORE = 3\n")
        r = lab.esegui("--toccati", *liste)
        fatti = ordine(r.stdout)
        assert fatti == ["banco:usa_aiuto.py"] and "PARZIALE" in r.stdout, \
            f"GS08 --toccati non tiene solo i lavori del file cambiato: {fatti} {r.stdout[-300:]!r}"




def test_gs09(esecutore: Path) -> None:
    with tempfile.TemporaryDirectory() as t:
        lab = Lab(Path(t), esecutore)
        # Le eccezioni scritte nell'esecutore valgono per file veri: qui ci sono, finti.
        for nome in ("test_gate_run.sh", "test_pattern_segreti_allineati.py", "test_guardie_involucri.py"):
            lab.scrivi(nome, "print('PASS')\n")
        lab.scrivi("test_elencato.py", "print('PASS')\n")
        lab.scrivi("test_nuovo.py", "print('PASS')\n")
        lab.scrivi("test_veleno.py", "import sys\nprint('PASS')\nsys.exit(0 if '--avvelena' in sys.argv else 0)\n")
        base = ["--elenchi", "--banchi", "test_elencato.py", "test_veleno.py", "test_guardie_involucri.py"]
        rosso = lab.esegui(*base, "test_sparito.py", "--veleni", "test_veleno.py", "test_veleno.py")
        tutto = lab.esegui(*base, "test_nuovo.py", "--veleni", "test_veleno.py")
        attesi = ("test_nuovo.py: in tests/ ma in nessun elenco", "test_veleno.py: due volte in VELENI",
                  "test_sparito.py: nelle liste del gate ma non in tests/")
        senza_veleno = lab.esegui(*base, "test_nuovo.py")
        assert "test_veleno.py: ha --avvelena ma non sta in VELENI" in senza_veleno.stdout, \
            f"GS09 un banco con --avvelena fuori da VELENI non si vede: {senza_veleno.stdout[-300:]!r}"
        mancano = [x for x in attesi if x not in rosso.stdout]
        assert rosso.returncode == 1 and not mancano, f"GS09 elenchi incompleti non visti: rc {rosso.returncode}, " \
            f"mancano {mancano}, {rosso.stdout[-300:]!r}"
        assert tutto.returncode == 0 and "elenchi del gate" not in tutto.stdout, \
            f"GS09 elenchi completi danno rosso: rc {tutto.returncode}, {tutto.stdout[-300:]!r}"


def test_gs10(esecutore: Path) -> None:
    with tempfile.TemporaryDirectory() as t:
        lab = Lab(Path(t), esecutore)
        uscite = Path(t) / "uscite"
        uscite.mkdir()
        codice = str(Path(t) / "plugin" / "arturo")
        r = lab.esegui("--banchi", "ambiente.py", env={"GS_OUT": str(uscite), "ARTURO_CODICE": codice,
                                                       "HC_TERMINAL_ID": "t-gs10", "CLAUDE_JOB_DIR": t, "CLAUDE_CODE_SESSION_ID": "gs10",
                                                       "CLAUDE_CONFIG_DIR": str(Path(t) / "studio"),
                                                       "PATH": os.pathsep.join([codice + "/bin", os.environ["PATH"]])})
        assert r.returncode == 0, f"GS10 l'esecutore esce {r.returncode}: {(r.stdout + r.stderr)[-400:]}"
        visto = json.loads((uscite / "ambiente.json").read_text(encoding="utf-8"))
        assert visto["codice"] is None and codice + "/bin" not in visto["path"].split(os.pathsep), \
            f"GS10 il banco eredita ARTURO_CODICE o la sua cartella bin dalla sessione che lancia il gate: {visto}"
        assert not visto["terminale"], \
            f"GS10 il banco eredita il terminale della sessione, gli hook di prova ci scrivono: {visto['terminale']}"
        assert visto["config"] is None, f"GS10 il banco eredita la seconda config e ci scrive i dati di prova: {visto['config']}"
    gate = (esecutore.resolve().parent / "verifica-allineamento.sh").read_text(encoding="utf-8")
    assert 0 <= gate.find("\nunset CLAUDE_CONFIG_DIR\n") < gate.find("gate_lucchetto_prendi "), \
        "GS10 verifica-allineamento.sh tiene la seconda config di chi lancia il gate"


def test_gs11(esecutore: Path) -> None:
    with tempfile.TemporaryDirectory() as t:
        casa = Path(t) / "casa-vera"
        casa.mkdir()
        vera = {k: v for k, v in os.environ.items() if k not in ("PYTHONUSERBASE", "PYTHONNOUSERSITE")}
        vera.update(HOME=str(casa), USERPROFILE=str(casa))
        sito = subprocess.run([sys.executable, "-c", "import site; print(site.getusersitepackages())"], env=vera,
                              capture_output=True, text=True, timeout=30).stdout.strip()
        if not sito or casa.resolve() not in Path(sito).resolve().parents:
            raise Salto(f"qui il sito utente non segue la HOME ({sito}): la HOME finta non lo nasconde")
        Path(sito).mkdir(parents=True)
        (Path(sito) / "gs11_modulo.py").write_text("VALORE = 1\n", encoding="utf-8")
        lab = Lab(Path(t), esecutore)
        uscite = Path(t) / "uscite"
        uscite.mkdir()
        # Come nel gate vero: verifica-allineamento.sh ha già spostato HOME nella cartella di prova e passa la HOME
        # vera in ARTURO_GATE_HOME_VERA. PYTHONUSERBASE vuoto vale come assente: conta la base presa da quella.
        finta = Path(t) / "casa-finta"
        finta.mkdir()
        r = lab.esegui("--banchi", "sito.py", env=dict(GS_OUT=str(uscite), HOME=str(finta), USERPROFILE=str(finta),
                                                       ARTURO_GATE_HOME_VERA=str(casa), PYTHONUSERBASE=""))
        assert r.returncode == 0, f"GS11 l'esecutore esce {r.returncode}: {(r.stdout + r.stderr)[-400:]}"
        visto = json.loads((uscite / "sito.json").read_text(encoding="utf-8"))
        assert visto["visto"], f"GS11 nella HOME finta il banco non vede il sito utente di chi lancia il gate: {visto}"
        assert not visto["vera"], f"GS11 la HOME vera arriva al banco: {visto}"


def test_gs12(esecutore: Path) -> None:
    with tempfile.TemporaryDirectory() as t:
        lab = Lab(Path(t), esecutore)
        prima = subprocess.run(["git", "-C", str(lab.root), "rev-parse", "HEAD"], capture_output=True, text=True,
                               check=True).stdout.strip()
        lab.scrivi("aiuto.py", "VALORE = 4\n")
        lab.scrivi("ambiente.py", BANCHI["ambiente.py"].replace("'path'", "'base': os.environ.get('ARTURO_GATE_BASE'), 'path'"))
        lab.commit("cambio in commit")
        uscita = Path(t) / "uscita"
        uscita.mkdir()
        liste = ("--lavori", "1", "--banchi", "ok_a.py", "usa_aiuto.py", "ambiente.py")
        r = lab.esegui("--toccati", *liste, env={"ARTURO_GATE_BASE": prima, "GS_OUT": str(uscita)})
        fatti = sorted(ordine(r.stdout))
        assert fatti == ["banco:ambiente.py", "banco:usa_aiuto.py"] and "PARZIALE" in r.stdout, \
            f"GS12 con ARTURO_GATE_BASE i cambi già in commit non fanno girare il loro banco: {fatti} {r.stdout[-300:]!r}"
        visto = json.loads((uscita / "ambiente.json").read_text(encoding="utf-8"))
        assert visto.get("base") is None, f"GS12 ARTURO_GATE_BASE arriva al banco: {visto.get('base')}"
        r = lab.esegui("--toccati", *liste, env={"ARTURO_GATE_BASE": "0" * 40, "GS_OUT": str(uscita)})
        assert r.returncode != 0 and "FAIL" in (r.stdout + r.stderr) and not ordine(r.stdout), \
            f"GS12 una base che non esiste non ferma il gate: {r.returncode} {(r.stdout + r.stderr)[-300:]!r}"


def test_gs13(esecutore: Path) -> None:
    f = esecutore.resolve().parents[1] / ".github" / "workflows" / "gate.yml"
    assert f.is_file(), "GS13 manca .github/workflows/gate.yml: il gate gira solo sul Mac di chi rilascia"
    testo = f.read_text(encoding="utf-8")
    dati = yaml.safe_load(testo)
    quando = dati.get("on", dati.get(True)) or {}
    push = quando.get("push") or {}
    assert push.get("branches") == ["dev"] and push.get("tags") == ["v*"] and "workflow_dispatch" in quando \
        and "pull_request" not in quando, f"GS13 non parte sul push a dev, sul tag v* e a mano: {quando}"
    notte = [x.get("cron") for x in quando.get("schedule") or []]
    assert len(notte) == 1 and "gate notturno" in str(dati.get("run-name")), \
        f"GS13 manca il giro notturno con l'ultima Claude Code, col suo nome: {notte} {dati.get('run-name')}"
    assert dati.get("permissions") == {"contents": "read"} and "secrets." not in testo, \
        "GS13 il workflow non è in sola lettura o usa un segreto"
    # Sul tag la run si chiama "gate tag": può avere la matrice vuota, e la firma non la deve scambiare per una prova.
    assert "'gate tag' || 'gate rilascio'" in str(dati.get("run-name")), \
        f"GS13 la run del tag si chiama come quella che la firma cerca: {dati.get('run-name')}"
    assert "gate rilascio" in str(dati.get("run-name")) and "gate toccati" in str(dati.get("run-name")), \
        f"GS13 il nome della run non dice il modo: {dati.get('run-name')}"
    lavoro = (dati.get("jobs") or {}).get("gate") or {}
    pubblico = "github.repository == 'stellakamikaze/arturo'"
    # Di notte, con l'ultima Claude Code uguale a quella fissata, la matrice è vuota e il gate non parte.
    assert lavoro.get("if") == pubblico + " && needs.scelta.outputs.matrice != '{\"include\":[]}'", \
        f"GS13 il gate parte anche fuori dal repository pubblico, o con la matrice vuota: {lavoro.get('if')}"
    strategia = lavoro.get("strategy") or {}
    scelta = (dati.get("jobs") or {}).get("scelta") or {}
    passi_scelta = "\n".join(p.get("run", "") for p in scelta.get("steps") or [])
    # Sistemi e parti li sceglie tests/matrice_gate.py (1/12/2026): la sua regola la prova test_matrice_gate.
    assert strategia.get("fail-fast") is False and lavoro.get("needs") == "scelta" \
        and strategia.get("matrix") == "${{ fromJSON(needs.scelta.outputs.matrice) }}" \
        and scelta.get("if") == pubblico and "python3 tests/matrice_gate.py" in passi_scelta \
        and "ARTURO_GATE_PARTE: ${{ matrix.parte }}" in testo, \
        f"GS13 la matrice non viene da tests/matrice_gate.py, o la parte non arriva al gate: {strategia}"
    passi = lavoro.get("steps") or []
    # Di notte si prova l'ultimo tag, non la testa di main (12/12/2026).
    presa = next((p.get("with") or {} for p in passi if "checkout" in p.get("uses", "")), {})
    assert presa.get("ref") == "${{ needs.scelta.outputs.rif }}" and "git describe --tags" in passi_scelta \
        and "--gia-verde" in passi_scelta, f"GS13 la notte non prova l'ultimo tag: {presa}"
    azioni = [p["uses"] for p in passi if "uses" in p]
    assert azioni and all(len(a.split("@")[1].split()[0]) == 40 for a in azioni), f"GS13 azioni non fissate a un commit: {azioni}"
    comandi = "\n".join(p.get("run", "") for p in passi)
    # La base di --toccati è l'ultima run verde (rilievo n. 24): il job scelta legge le run con actions: read, solo lui.
    assert scelta.get("permissions") == {"contents": "read", "actions": "read"} \
        and "--solo-base" in passi_scelta and "status=success" in passi_scelta \
        and "PRIMA: ${{ needs.scelta.outputs.base }}" in testo, \
        f"GS13 la base di --toccati non è l'ultima run verde: {scelta.get('permissions')} {passi_scelta[-400:]}"
    # Versioni fissate (rilievo n. 54); l'ultima Claude Code solo di notte, dalla matrice.
    ambiente = dati.get("env") or {}
    fissata = str(ambiente.get("CLAUDE_CODE_FISSATA", ""))
    assert re.fullmatch(r"\d+\.\d+\.\d+", fissata) and re.fullmatch(r"\d+\.\d+\.\d+", str(ambiente.get("PYYAML_FISSATA", ""))) \
        and '"pyyaml==$PYYAML_FISSATA"' in comandi and '"@anthropic-ai/claude-code@$CLAUDE_CODE"' in comandi \
        and "${{ matrix.claude || env.CLAUDE_CODE_FISSATA }}" in testo and "--claude-ultima" in passi_scelta, \
        f"GS13 Claude Code o PyYAML senza versione fissata, o la notte non prova l'ultima: {ambiente}"
    # profilo-pulito.yml fa girare lo stesso banco: alzata una sola delle due, il push e il rilascio provano due
    # Claude Code diversi (#7493).
    pulito = f.with_name("profilo-pulito.yml")
    altra = str((yaml.safe_load(pulito.read_text(encoding="utf-8")).get("env") or {}).get("CLAUDE_CODE_FISSATA", ""))
    assert altra == fissata, f"GS13 CLAUDE_CODE_FISSATA diversa: gate.yml {fissata!r}, profilo-pulito.yml {altra!r}"
    assert "setup-bun" not in " ".join(azioni), "GS13 setup-bun è tornato: nessun banco usa bun"
    assert "ARTURO_GATE_BASE=$PRIMA" in comandi and "MODO=--toccati" in comandi and "MODO=--rilascio" in comandi \
        and 'bash tests/verifica-allineamento.sh "$MODO"' in comandi, f"GS13 il modo del gate non segue l'evento: {comandi[-600:]}"
    assert "core.autocrlf false" in comandi, "GS13 su Windows il checkout converte gli a capo e bash non legge gli script"


def test_gs14(esecutore: Path) -> None:
    with tempfile.TemporaryDirectory() as t:
        lab = Lab(Path(t), esecutore)
        liste = ("--lavori", "2", "--banchi", "ok_a.py", "ok_b.py", "rosso.py", "usa_aiuto.py",
                 "--in-fila", "casa.py", "casa2.py", "--controprove", "rosso2.py HEAD", "--veleni", "ok_a.py")
        tutti = sorted(ordine(lab.esegui(*liste).stdout))
        parti = [ordine(lab.esegui("--parte", f"{i}/3", *liste).stdout) for i in (1, 2, 3)]
        unione = sorted(x for p in parti for x in p)
        assert len(tutti) == 8 and unione == tutti, f"GS14 le parti non fanno ogni lavoro una volta sola: {parti} contro {tutti}"
        assert all(parti), f"GS14 una parte è vuota con 8 lavori e 3 parti: {parti}"
        di_nuovo = ordine(lab.esegui("--parte", "2/3", *liste).stdout)
        assert sorted(di_nuovo) == sorted(parti[1]), f"GS14 la parte 2 cambia lavori fra due lanci: {parti[1]} {di_nuovo}"
        fuori = lab.esegui("--parte", "4/3", *liste)
        assert fuori.returncode != 0 and not ordine(fuori.stdout), \
            f"GS14 la parte 4/3 non ferma il gate: rc {fuori.returncode} {fuori.stdout[-200:]!r}"


def test_gs15(esecutore: Path) -> None:
    with tempfile.TemporaryDirectory() as t:
        lab = Lab(Path(t), esecutore)
        pesi = {"banco:ok_a.py": 100, "banco:ok_b.py": 10, "banco:usa_aiuto.py": 10, "banco:aiuto.py": 10}
        (lab.root / "tests" / "gate-pesi.json").write_text(json.dumps(pesi), encoding="utf-8")
        liste = ("--banchi", "ok_a.py", "ok_b.py", "usa_aiuto.py", "aiuto.py")
        parti = [sorted(ordine(lab.esegui("--parte", f"{i}/2", *liste).stdout)) for i in (1, 2)]
        assert ["banco:ok_a.py"] in parti, f"GS15 il lavoro pesante non sta da solo nella sua parte: {parti}"
        for nome in ("test_gate_run.sh", "test_pattern_segreti_allineati.py", "test_guardie_involucri.py"):
            lab.scrivi(nome, "print('PASS')\n")
        lab.scrivi("test_nuovo.py", "print('PASS')\n")
        esiti = [lab.esegui("--elenchi", "--parte", f"{i}/2", *liste, "test_guardie_involucri.py") for i in (1, 2)]
        visti = ["test_nuovo.py: in tests/ ma in nessun elenco" in r.stdout for r in esiti]
        assert visti == [True, False] and esiti[1].returncode == 0, \
            f"GS15 il controllo degli elenchi non gira solo nella parte 1: {visti}, rc parte 2 {esiti[1].returncode}"


def test_gs16(esecutore: Path) -> None:
    with tempfile.TemporaryDirectory() as t:
        lab = Lab(Path(t), esecutore)
        pesi = {"veleno:ok_a.py": 500, "veleno:ok_b.py": 5, "banco:ok_a.py": 500}
        (lab.root / "tests" / "gate-pesi.json").write_text(json.dumps(pesi), encoding="utf-8")
        lab.scrivi("ok_a.py", "print('PASS a2')\n")
        lab.scrivi("ok_b.py", "print('PASS b2')\n")
        liste = ("--banchi", "ok_a.py", "--veleni", "ok_a.py", "ok_b.py")
        r = lab.esegui("--toccati", *liste)
        fatti = sorted(ordine(r.stdout))
        assert r.returncode == 0 and fatti == ["banco:ok_a.py", "veleno:ok_b.py"] \
            and "VELENI RIMANDATI AL RILASCIO: 1" in r.stdout, \
            f"GS16 --toccati non rimanda solo il veleno pesante: rc {r.returncode} {fatti} {r.stdout[-300:]!r}"
        r = lab.esegui("--toccati", "--rilascio", *liste)
        fatti = sorted(ordine(r.stdout))
        assert r.returncode == 0 and fatti == ["banco:ok_a.py", "veleno:ok_a.py", "veleno:ok_b.py"], \
            f"GS16 al rilascio il veleno pesante non gira: rc {r.returncode} {fatti} {r.stdout[-300:]!r}"


def _lab_catena(lab: "Lab") -> None:
    """Il repository finto di GS17: catena di import, uno script .sh e bin/arturo con un sottocomando."""
    file = {
        "hooks/primo.py": "import secondo\n",
        "hooks/secondo.py": "VALORE = 1\n",
        "hooks/avvio.sh": '#!/bin/bash\npython3 "$(dirname "$0")/terzo.py"\n',
        "hooks/terzo.py": "VALORE = 1\n",
        "bin/arturo": ('#!/usr/bin/env python3\nimport importlib\nCOMANDI = {\n'
                       '    "note": ("note_finestra", "le note"),\n    "nome": ("nome", "il nome"),\n}\n'),
        "bin/note_finestra.py": "VALORE = 1\n",
        "bin/nome.py": "VALORE = 1\n",
        "tests/usa_catena.py": "# usa hooks/primo.py\nprint('PASS')\n",
        "tests/usa_avvio.py": "# lancia hooks/avvio.sh\nprint('PASS')\n",
        "tests/usa_note.py": "# lancia bin/arturo note elenco\nARGOMENTI = ['note', 'elenco']\nprint('PASS')\n",
    }
    for rel, testo in file.items():
        (lab.root / rel).parent.mkdir(parents=True, exist_ok=True)
        (lab.root / rel).write_text(testo, encoding="utf-8")
    lab.commit("catena")


def test_gs17(esecutore: Path) -> None:
    with tempfile.TemporaryDirectory() as t:
        lab = Lab(Path(t), esecutore)
        _lab_catena(lab)
        liste = ("--lavori", "1", "--banchi", "usa_catena.py", "usa_avvio.py", "usa_note.py", "ok_a.py")
        visti = {}
        for rel in ("hooks/secondo.py", "hooks/terzo.py", "bin/note_finestra.py", "bin/nome.py"):
            f = lab.root / rel
            f.write_text("VALORE = 2\n", encoding="utf-8")
            visti[rel] = sorted(ordine(lab.esegui("--toccati", *liste).stdout))
            f.write_text("VALORE = 1\n", encoding="utf-8")
        attesi = {"hooks/secondo.py": ["banco:usa_catena.py"], "hooks/terzo.py": ["banco:usa_avvio.py"],
                  "bin/note_finestra.py": ["banco:usa_note.py"], "bin/nome.py": []}
        assert visti == attesi, f"GS17 --toccati non segue le fonti a catena: {visti}, attesi {attesi}"


def _dentro_git(p: Path) -> bool:
    p = p.resolve()
    return any((d / ".git").exists() for d in (p, *p.parents))


def test_gs18(esecutore: Path) -> None:
    with tempfile.TemporaryDirectory() as t:
        if _dentro_git(Path(t)):
            raise Salto(f"la cartella temporanea {t} sta già dentro un repository git")
        lab = Lab(Path(t), esecutore)
        progetto = Path(t) / "progetto"
        (progetto / ".git").mkdir(parents=True)
        lab.giro += 1
        r = subprocess.run([sys.executable, "-B", str(lab.root / "tests" / "esegui_gate.py"), "esegui", "--root",
                            str(lab.root), "--fixture", str(progetto / "fx"), "--banchi", "ok_a.py"],
                           capture_output=True, text=True, encoding="utf-8", timeout=300, env=lab._ambiente())
        assert r.returncode == 1 and "dentro un repository git" in r.stdout and not ordine(r.stdout), \
            f"GS18 la cartella del gate dentro un repository git non ferma il gate: rc {r.returncode} {r.stdout[-300:]!r}"
        fuori = lab.esegui("--banchi", "ok_a.py")
        assert fuori.returncode == 0 and ordine(fuori.stdout) == ["banco:ok_a.py"], \
            f"GS18 fuori da ogni repository il gate non gira: rc {fuori.returncode} {fuori.stdout[-300:]!r}"
        prova = [subprocess.run([sys.executable, "-B", str(esecutore), "fuori-da-git", str(c)], capture_output=True,
                                text=True, encoding="utf-8", timeout=60) for c in (progetto / "a" / "b", Path(t))]
        esiti = [(p.returncode, p.stdout.strip()) for p in prova]
        assert esiti == [(1, str(progetto.resolve())), (0, "")], f"GS18 fuori-da-git non dice il repository: {esiti}"


def test_gs19(esecutore: Path) -> None:
    with tempfile.TemporaryDirectory() as t:
        lab = Lab(Path(t), esecutore)
        for nome in ("test_gate_run.sh", "test_pattern_segreti_allineati.py", "test_guardie_involucri.py"):
            lab.scrivi(nome, "print('PASS')\n")
        lab.commit("eccezioni")
        lab.scrivi("test_nuovo.py", "print('PASS')\n")
        liste = ("--elenchi", "--banchi", "ok_a.py", "test_guardie_involucri.py")
        r = lab.esegui("--toccati", *liste)
        assert r.returncode == 1 and "test_nuovo.py: in tests/ ma in nessun elenco" in r.stdout, \
            f"GS19 con --toccati un banco fuori elenco non fa rosso: rc {r.returncode} {r.stdout[-300:]!r}"
        r = lab.esegui("--toccati", *liste, "test_nuovo.py")
        assert r.returncode == 0 and "elenchi del gate" not in r.stdout, \
            f"GS19 con --toccati elenchi completi danno rosso: rc {r.returncode} {r.stdout[-300:]!r}"


def test_gs20(esecutore: Path) -> None:
    buoni = {
        "a.sh": "#!/bin/bash\necho ok\n",
        "b.py": "VALORE = 1\n",
        "c.js": "const a = 1;\n",
        "d.mjs": "export const b = 2;\n",
        "e.workflow.js": "export const meta = {name: 'x'}\nconst r = await Promise.resolve(1)\nreturn r\n",
    }
    rotti = {"a.sh": "if then\n", "b.py": "def (:\n", "c.js": "const = ;\n"}
    with tempfile.TemporaryDirectory() as t:
        lab = Lab(Path(t), esecutore)
        for nome, testo in buoni.items():
            (lab.root / nome).write_text(testo, encoding="utf-8")
        lab.commit("sintassi")

        def sintassi() -> subprocess.CompletedProcess:
            lab.giro += 1
            return subprocess.run([sys.executable, "-B", str(esecutore), "sintassi", "--root", str(lab.root),
                                   "--cartella", str(Path(t) / f"sintassi{lab.giro}")], capture_output=True, text=True,
                                  encoding="utf-8", timeout=300)
        r = sintassi()
        assert r.returncode == 0 and "SINTASSI shell=1" in r.stdout and " js=3" in r.stdout, \
            f"GS20 file buoni danno rosso: rc {r.returncode} {(r.stdout + r.stderr)[-400:]!r}"
        for nome, testo in rotti.items():
            (lab.root / nome).write_text(testo, encoding="utf-8")
            r = sintassi()
            (lab.root / nome).write_text(buoni[nome], encoding="utf-8")
            righe = [x for x in r.stdout.splitlines() if x.startswith("=== ROSSO sintassi") and nome in x]
            assert r.returncode == 1 and righe, \
                f"GS20 {nome} rotto non fa rosso col suo nome: rc {r.returncode} {(r.stdout + r.stderr)[-400:]!r}"


def test_gs21(esecutore: Path) -> None:
    f = esecutore.resolve().parent / "verifica-allineamento.sh"
    assert f.is_file(), "GS21 manca tests/verifica-allineamento.sh"
    testo = f.read_text(encoding="utf-8")
    guardia = testo.find('if ! sopra=$(python3 -B "$ROOT/tests/esegui_gate.py" fuori-da-git "$BASE_PROVE"); then')
    cartella = testo.find('FIXTURE=$(mktemp -d "$BASE_PROVE/')
    assert 0 <= guardia < cartella, "GS21 la cartella delle prove non passa da fuori-da-git prima di nascere"
    uscita = testo.find('echo "PARZIALE ($PARZIALE_MODO)')
    blocco = testo[testo.rfind('if [[ -n "$PARZIALE_MODO" ]]; then', 0, uscita):uscita]
    assert uscita > 0 and 'esegui_gate.py" sintassi --root "$REPO"' in blocco and "|| ESITO=1" in blocco \
        and "server_test" in blocco, "GS21 con --toccati sintassi e server non girano prima dell'uscita PARZIALE"
    assert 'bash "$REPO/skills/system-audit/audit.sh" --strict || {' in blocco, \
        "GS21 con --toccati audit.sh --strict non gira prima dell'uscita PARZIALE (rilievo n. 23)"
    base = testo.find('ARTURO_GATE_BASE=$(python3 -B "$ROOT/tests/esegui_gate.py" base --root "$ROOT") || exit 2')
    assert 0 <= base < testo.find("gate_lucchetto_prendi ") and '--name-only "$ARTURO_GATE_BASE" -- server/' in blocco, \
        "GS21 con --toccati la base non viene da esegui_gate.py base, o i test del server non la usano"


def test_gs22(esecutore: Path) -> None:
    with tempfile.TemporaryDirectory() as t:
        lab = Lab(Path(t), esecutore)
        for nome in ("test_gate_run.sh", "test_pattern_segreti_allineati.py", "test_guardie_involucri.py"):
            lab.scrivi(nome, "print('PASS')\n")
        # La riga stampata si compone qui: scritta intera, il controllo la troverebbe in questo file.
        lab.scrivi("test_stampa.py", "print('SAL" + "TO XX01: qui non si prova')\n")
        lab.scrivi("test_dichiara.py", "def dichiara(*a):\n    pass\ndichiara('XX02', 'qui non si prova')\n")
        liste = ("--elenchi", "--banchi", "test_stampa.py", "test_dichiara.py", "test_guardie_involucri.py")
        r = lab.esegui(*liste)
        assert r.returncode == 1 and "test_stampa.py: un salto stampato con print" in r.stdout \
            and "test_dichiara.py: un salto" not in r.stdout, \
            f"GS22 un salto stampato con print non fa rosso gli elenchi: rc {r.returncode} {r.stdout[-300:]!r}"


def test_gs23(esecutore: Path) -> None:
    with tempfile.TemporaryDirectory() as t:
        lab = Lab(Path(t), esecutore)
        lab.scrivi("aiuto.py", "VALORE = 5\n")
        lab.commit("cambio già in commit sul ramo", ramo=True)
        liste = ("--lavori", "1", "--banchi", "ok_a.py", "usa_aiuto.py")
        r = lab.esegui("--toccati", *liste)
        fatti = sorted(ordine(r.stdout))
        assert r.returncode == 0 and fatti == ["banco:usa_aiuto.py"] and "merge-base con origin/dev" in r.stdout, \
            f"GS23 senza ARTURO_GATE_BASE un cambio già in commit non fa girare il suo banco: {fatti} {r.stdout[-300:]!r}"
        subprocess.run(["git", "-C", str(lab.root), "update-ref", "-d", "refs/remotes/origin/dev"], check=True,
                       capture_output=True)
        r = lab.esegui("--toccati", *liste)
        assert r.returncode != 0 and "ARTURO_GATE_BASE" in r.stderr and not ordine(r.stdout), \
            f"GS23 senza origin/dev e senza ARTURO_GATE_BASE il gate non si ferma: {r.returncode} {(r.stdout + r.stderr)[-300:]!r}"


def test_gs24(esecutore: Path) -> None:
    with tempfile.TemporaryDirectory() as t:
        lab = Lab(Path(t), esecutore)
        (lab.root / "hooks").mkdir()
        (lab.root / "hooks" / "provato.py").write_text("VALORE = 1\n", encoding="utf-8")
        lab.scrivi("usa_aiuto.py", BANCHI["usa_aiuto.py"] + "# prova hooks/provato.py\n")
        elenco = lab.root / "tests" / "verifica-allineamento.sh"
        elenco.write_text('CONTROPROVE=(\n  "ok_a.py HEAD"\n)\n', encoding="utf-8")
        lab.commit("codice provato")
        liste = ("--lavori", "1", "--banchi", "usa_aiuto.py", "--controprove", "usa_aiuto.py HEAD")
        contro, banco = "controprova:usa_aiuto.py@HEAD", "banco:usa_aiuto.py"

        def giro(f: Path, testo: str, *altro: str) -> "tuple[List[str], str]":
            prima = f.read_text(encoding="utf-8")
            f.write_text(testo, encoding="utf-8")
            # La cache delle controprove di GS05 non deve decidere questo caso.
            (lab.root / ".git" / "arturo-gate-controprove.json").unlink() \
                if (lab.root / ".git" / "arturo-gate-controprove.json").exists() else None
            r = lab.esegui("--toccati", *altro, *liste)
            f.write_text(prima, encoding="utf-8")
            return sorted(ordine(r.stdout)), r.stdout
        fatti, uscita = giro(lab.root / "hooks" / "provato.py", "VALORE = 2\n")
        assert fatti == [banco] and "CONTROPROVE RIMANDATE AL RILASCIO: 1" in uscita, \
            f"GS24 un cambio al codice provato rifà la controprova, o non lo dice: {fatti} {uscita[-300:]!r}"
        fatti, uscita = giro(lab.root / "hooks" / "provato.py", "VALORE = 2\n", "--rilascio")
        assert fatti == [banco, contro], f"GS24 al rilascio la controprova non torna: {fatti} {uscita[-300:]!r}"
        fatti, uscita = giro(lab.root / "tests" / "aiuto.py", "VALORE = 2\n")
        assert fatti == [banco, contro], f"GS24 cambia un modulo del banco e la controprova non gira: {fatti} {uscita[-300:]!r}"
        lab.scrivi("usa_aiuto.py", BANCHI["usa_aiuto.py"] + "# prova hooks/provato.py e verifica-allineamento.sh\n")
        lab.commit("il banco nomina gli elenchi")
        fatti, uscita = giro(elenco, 'CONTROPROVE=(\n  "ok_a.py HEAD"\n  "usa_aiuto.py HEAD"\n)\n')
        assert fatti == [banco, contro], f"GS24 riga nuova negli elenchi e la controprova non gira: {fatti} {uscita[-300:]!r}"


def test_gs25(esecutore: Path) -> None:
    with tempfile.TemporaryDirectory() as t:
        lab = Lab(Path(t), esecutore)
        r = lab.esegui("--lavori", "2", "--banchi", "instabile.py", "ok_a.py", env={"GS_OUT": t})
        assert r.returncode == 0 and "INSTABILE banco:instabile.py" in r.stdout and "ROTTO-CARICO" in r.stdout \
            and "rossi=0 instabili=1" in r.stdout, f"GS25 un rosso da carico non si ripete da solo: {r.returncode} {r.stdout[-400:]!r}"
        (lab.root / "tests" / "gate-pesi.json").write_text(json.dumps({"banco:ok_b.py": 50}), encoding="utf-8")
        lab.tempi().unlink()
        r = lab.esegui("--lavori", "1", "--banchi", "ok_a.py", "ok_b.py")
        assert ordine(r.stdout) == ["banco:ok_b.py", "banco:ok_a.py"], f"GS25 senza tempi i pesi non contano: {r.stdout!r}"
        # Nove lavori, così il tetto è il numero di processori o 8.
        banchi = ["ok_a.py", "ok_b.py", "usa_aiuto.py"]
        r = lab.esegui("--banchi", *banchi, "--veleni", *banchi, "--in-fila", "aiuto.py", "--py38", sys.executable,
                       "--banchi-py38", *banchi)
        attesi = min(8, os.cpu_count() or 2)
        assert f"worker={attesi} " in r.stdout, f"GS25 i lavori insieme non sono {attesi}: {r.stdout[-300:]!r}"


def test_gs26(esecutore: Path) -> None:
    radice = esecutore.parent.parent
    assert (radice / VERIFY).is_file(), f"GS26 manca {VERIFY.as_posix()}"
    with tempfile.TemporaryDirectory() as t:
        lab = Lab(Path(t), esecutore)
        script = lab.root / VERIFY
        script.parent.mkdir(parents=True)
        script.write_bytes((radice / VERIFY).read_bytes())
        lab.scrivi("pulizia.py", (radice / "tests" / "pulizia.py").read_text(encoding="utf-8"))
        lab.scrivi("verifica-allineamento.sh", "BANCHI=(\n  # il gate\n  usa_aiuto.py\n  ambiente.py\n  rosso.py\n)\n"
                   "IN_FILA=(\n  ok_a.py\n)\nVELENI=(\n  ok_a.py\n)\nBASELINE=(\n  \"ok_a.py HEAD\"\n  \"rosso.py HEAD\"\n)\n")
        lab.commit("verify")
        lab.scrivi("aiuto.py", "VALORE = 2\n")
        lab.scrivi("nuovo.js", "1;\n")

        def verify(*argomenti: str, **env: str) -> subprocess.CompletedProcess:
            return subprocess.run([sys.executable, "-B", str(script), *argomenti], capture_output=True, text=True,
                                  encoding="utf-8", timeout=300, env=dict(lab._ambiente(), PYTHONIOENCODING="utf-8", **env))

        r = verify()
        assert r.returncode == 1 and "SENZA BANCO: tests/nuovo.js" in r.stdout, \
            f"GS26 un file senza banco non fa rosso: {r.returncode} {(r.stdout + r.stderr)[-400:]!r}"
        r = verify("--tutti", "tests/aiuto.py")
        assert r.returncode == 0 and "  usa_aiuto.py  (" in r.stdout and "rosso.py" not in r.stdout, \
            f"GS26 l'elenco non dice il banco del file: {r.returncode} {(r.stdout + r.stderr)[-400:]!r}"
        lab.scrivi("test_novello.py", "print('PASS')\n")
        lab.scrivi("verifica-allineamento.sh", (lab.root / "tests" / "verifica-allineamento.sh").read_text(encoding="utf-8")
                   .replace("  rosso.py\n", "  rosso.py\n  test_novello.py\n"))
        r = verify("tests/test_novello.py")
        assert r.returncode == 0 and "  test_novello.py  (" in r.stdout, \
            f"GS26 un banco nuovo, non ancora in git, esce senza banco: {(r.stdout + r.stderr)[-400:]!r}"
        rossi = lab.root / ".git" / "arturo-gate-rossi.txt"
        rossi.write_text("banco:altro.py\n", encoding="utf-8")
        r = verify("--lancia", "ambiente.py", "ok_a.py", "--veleni", GS_OUT=t, ARTURO_CODICE="/x", CLAUDE_CONFIG_DIR="/y")
        assert r.returncode == 0 and "VERIFY banchi=2 veleni=1 controprove=1 rossi=0" in r.stdout, \
            f"GS26 i banchi scelti non girano: {r.returncode} {(r.stdout + r.stderr)[-400:]!r}"
        visto = json.loads((Path(t) / "ambiente.json").read_text(encoding="utf-8"))
        assert visto["codice"] is None and visto["config"] is None, f"GS26 il banco eredita la sessione: {visto}"
        r = verify("--lancia", "rosso.py", "usa_aiuto.py")
        assert r.returncode == 1 and "ROTTO-X" in r.stdout and "rossi=1" in r.stdout, \
            f"GS26 un banco rosso esce verde o senza motivo: {r.returncode} {(r.stdout + r.stderr)[-400:]!r}"
        assert rossi.read_text(encoding="utf-8") == "banco:altro.py\n", "GS26 i rossi dell'ultimo gate sono cambiati"
        r = verify("--lancia", "ok_b.py")
        assert r.returncode == 1 and "non è in nessun elenco del gate: ok_b.py" in r.stderr, \
            f"GS26 un banco fuori elenco gira: {r.returncode} {(r.stdout + r.stderr)[-400:]!r}"
        lab.scrivi("rosso.py", "import sys\nfrom pathlib import Path\nrepo = Path(sys.argv[sys.argv.index('--repo') + 1])\n"
                   "sys.exit(0 if 'VALORE = 2' in (repo / 'tests' / 'aiuto.py').read_text() else 'NUOVO-Z')\n")
        r = verify("--lancia", "rosso.py")
        assert r.returncode == 0, f"GS26 il caso nuovo è rosso sul codice nuovo: {(r.stdout + r.stderr)[-400:]!r}"
        r = verify("--lancia", "rosso.py", "--prima", "HEAD")
        assert r.returncode == 0 and "NUOVO-Z" in r.stdout and "rossi=1" in r.stdout, \
            f"GS26 --prima non prova il codice di prima: {r.returncode} {(r.stdout + r.stderr)[-400:]!r}"
        r = verify("--lancia", "usa_aiuto.py", "--prima", "HEAD")
        assert r.returncode == 1 and "non prova niente" in r.stdout, \
            f"GS26 --prima accetta un banco verde sul codice di prima: {r.returncode} {(r.stdout + r.stderr)[-400:]!r}"


TESTS = {"GS01": test_gs01, "GS02": test_gs02, "GS03": test_gs03, "GS04": test_gs04, "GS05": test_gs05,
         "GS06": test_gs06, "GS07": test_gs07, "GS08": test_gs08, "GS09": test_gs09, "GS10": test_gs10,
         "GS11": test_gs11, "GS12": test_gs12, "GS13": test_gs13, "GS14": test_gs14, "GS15": test_gs15,
         "GS16": test_gs16, "GS17": test_gs17, "GS18": test_gs18, "GS19": test_gs19, "GS20": test_gs20,
         "GS21": test_gs21, "GS22": test_gs22, "GS23": test_gs23, "GS24": test_gs24, "GS25": test_gs25,
         "GS26": test_gs26}


def avvelena(repo: Path) -> None:
    vero = esecutore_di(repo, "VELENO")
    testo = vero.read_text(encoding="utf-8")
    for codici, giusta, rotta in VELENI:
        assert testo.count(giusta) == 1, f"VELENO la riga {giusta.strip()!r} non c'è più: aggiorna VELENI"
        with tempfile.TemporaryDirectory() as t:
            rotto = Path(t) / "esegui_gate.py"
            rotto.write_text(testo.replace(giusta, rotta), encoding="utf-8")
            for codice in codici:
                try:
                    TESTS[codice](rotto)
                except Salto as s:
                    dichiara(f"veleno {codice}", s)
                    continue
                except AssertionError as e:
                    assert str(e).startswith(codice), f"VELENO {codice} rosso per un altro motivo: {e}"
                    print(f"VELENO {codice} ROSSO ({rotta.strip()}): {str(e)[:120]}")
                    continue
                raise AssertionError(f"VELENO {codice} verde con l'esecutore rotto da {rotta.strip()!r}")
    script = vero.parent / "verifica-allineamento.sh"
    for codici, giusta, rotta in VELENI_SCRIPT:
        testo = script.read_text(encoding="utf-8")
        assert testo.count(giusta) == 1, f"VELENO la riga {giusta.strip()!r} non c'è più: aggiorna VELENI_SCRIPT"
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "verifica-allineamento.sh").write_text(testo.replace(giusta, rotta), encoding="utf-8")
            (Path(t) / "esegui_gate.py").write_bytes(vero.read_bytes())
            for codice in codici:
                try:
                    TESTS[codice](Path(t) / "esegui_gate.py")
                except AssertionError as e:
                    assert str(e).startswith(codice), f"VELENO {codice} rosso per un altro motivo: {e}"
                    print(f"VELENO {codice} ROSSO ({rotta.strip()[:60]}): {str(e)[:120]}")
                    continue
                raise AssertionError(f"VELENO {codice} verde con verifica-allineamento.sh rotto da {rotta.strip()!r}")

    verify = vero.parent.parent / VERIFY
    testo = verify.read_text(encoding="utf-8")
    for codici, giusta, rotta in VELENI_VERIFY:
        assert testo.count(giusta) == 1, f"VELENO la riga {giusta.strip()!r} non c'è più: aggiorna VELENI_VERIFY"
        with tempfile.TemporaryDirectory() as t:
            copia = Path(t)
            (copia / VERIFY).parent.mkdir(parents=True)
            (copia / VERIFY).write_text(testo.replace(giusta, rotta), encoding="utf-8")
            (copia / "tests").mkdir()
            for nome in ("esegui_gate.py", "pulizia.py"):
                (copia / "tests" / nome).write_bytes((vero.parent / nome).read_bytes())
            for codice in codici:
                try:
                    TESTS[codice](copia / "tests" / "esegui_gate.py")
                except AssertionError as e:
                    assert str(e).startswith(codice), f"VELENO {codice} rosso per un altro motivo: {e}"
                    print(f"VELENO {codice} ROSSO ({giusta.strip()[:60]}): {str(e)[:120]}")
                    continue
                raise AssertionError(f"VELENO {codice} verde con banchi.py rotto in {giusta.strip()!r}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--baseline-ref")
    parser.add_argument("--avvelena", action="store_true")
    args = parser.parse_args()
    repo = args.repo.resolve()
    if args.avvelena:
        avvelena(repo)
        return 0
    if args.baseline_ref:
        rossi, altro = [], []
        for nome, test in TESTS.items():
            try:
                test(esecutore_di(repo, nome))
            except Salto:
                rossi.append(f"{nome}: salto")
            except AssertionError as e:
                (rossi if str(e).startswith(nome) else altro).append(f"{nome}: {e}")
            except Exception as e:  # noqa: BLE001
                altro.append(f"{nome}: {type(e).__name__} {e}")
        assert not altro and len(rossi) == len(TESTS), \
            "baseline non discriminante: ogni controllo deve fallire col suo codice.\n" + "\n".join(altro + rossi)
        print(f"BASELINE_DISCRIMINANTE={','.join(r.split(':')[0] for r in rossi)}")
        return 0
    for nome, test in TESTS.items():
        try:
            test(esecutore_di(repo, nome))
        except Salto as s:
            dichiara(nome, s)
    print(f"PASS {','.join(TESTS)} controlli={len(TESTS)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
