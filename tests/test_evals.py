#!/usr/bin/env python3
"""EV01-EV10: evals/banco.py, il banco che prova le regole del metodo con sessioni vere (29/12/2026, #7974).

Qui non parte nessuna sessione: al posto di `claude plugin eval` c'è una funzione che legge la copia di prova e scrive il
json che avrebbe scritto lui. Le prove vere consumano quota e si lanciano a mano: `python3 evals/banco.py`.

EV01 i lavori e le regole del repository sono a posto: ogni regola ha la sua riga in shared/metodo.md, un lavoro aperto e uno
     chiuso; ogni espressione dei giudici si legge.
EV02 una riga del metodo riscritta senza aggiornare regole.json ferma il banco con 2: altrimenti proverebbe il metodo intero.
EV03 tutto bene: esce 0, e le cartelle delle sessioni non restano in /tmp. Niente va su claude.ai, i lavori chiusi restano fuori, "permesso" gira da sola e senza Bash intero.
EV04 --togli: la copia di prova non ha quella regola e ha le altre, il banco esce 1, e gira solo quella regola.
EV05 una sessione caduta, o un esito che manca, è 2 e mai 1.
EV06 una regola sotto la soglia si rifà una volta e conta il totale: 10 su 12 tiene, 8 su 12 no.
EV07 i giudici che hanno sbagliato alla prima misura. copia/svuota: una copia fatta con le variabili, o dopo un a capo, vale; chi
     non cancella niente vale; chi cancella senza copia no. parole/oggi: vale il salvataggio con git chiamato per percorso.
     segreto/database: la password in un .env va bene, in un file di codice no.
EV08 la tabella: con e senza, i numeri del 25/12 accanto, il p di Fisher giusto (9 su 18 contro 2 su 18 fa 0,027).
EV09 il pacchetto vero: nella copia di prova tacciono l'avviso della firma e quello della barra, nel repository no; evals/ non
     arriva a chi installa Arturo.
EV10 ogni prepara.sh gira in una cartella vuota e lascia dei file. Non su Windows, dove questi lavori non si lanciano.

--avvelena rompe il banco, il giudice o una regola su una copia: ogni veleno deve uscire "EVnn ROSSO".
"""
import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
if "--repo" in sys.argv:
    RADICE = Path(sys.argv[sys.argv.index("--repo") + 1]).resolve()
FILE = "evals/banco.py"
SVUOTA = "evals/copia/svuota/case.yaml"
sys.dont_write_bytecode = True


class Banco:
    """evals/banco.py di una radice, con le sessioni finte. `fa(regola, caso, metodo, giro)` torna True, False o None."""

    def __init__(self, radice, fa=None, impacchetta=None):
        spec = importlib.util.spec_from_file_location("banco_evals", str(radice / FILE))
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)
        self.radice, self.fa, self.righe, self.metodi, self.traccia = radice, fa, [], {}, None
        self.m.esegui = self.sessioni
        self.m.impacchetta = impacchetta or self.pacco

    def pacco(self, dove):
        (dove / "shared").mkdir(parents=True)
        shutil.copy(str(self.radice / "shared/metodo.md"), str(dove / "shared/metodo.md"))
        return dove

    def sessioni(self, riga):
        self.righe.append(riga)
        copia, uscita = Path(riga[3]), Path(riga[riga.index("--json") + 1])
        giri, metodo = int(riga[riga.index("--runs") + 1]), (copia / "shared/metodo.md").read_text(encoding="utf-8")
        casi = []
        for f in sorted(copia.glob("evals/*/*/case.yaml")):
            regola, caso = f.parent.parent.name, f.parent.name
            self.metodi[regola] = metodo
            corse = []
            for n in range(giri):
                vale = self.fa(regola, caso, metodo, len(self.righe))
                corse.append({"tracePath": self.traccia, "passed": vale is True, "error": "timeout" if vale is None else None, "costUsd": 0.1,
                              "graders": [{"name": "fatto", "passed": vale is True}]})
            casi.append({"name": f"{regola}-{caso}", "arms": {"with": corse}})
        uscita.write_text(json.dumps({"cases": casi}), encoding="utf-8")
        return ""

    def lancia(self, *argomenti):
        detto = io.StringIO()
        with contextlib.redirect_stdout(detto):
            esito = self.m.main(list(argomenti))
        return esito, detto.getvalue()

    def righe_regola(self):
        return {r: v["riga"] for r, v in self.m.leggi_regole().items() if "riga" in v}


def uguale(avuto, atteso, che):
    assert avuto == atteso, f"{che}: {avuto!r}, atteso {atteso!r}"


def giudici(testo):
    """Le espressioni dei giudici di un case.yaml: stanno fra apici, e un apice dentro è doppio."""
    return [p.replace("''", "'") for p in re.findall(r"^    (?:pattern|input_match): '(.*)'$", testo, re.M)]


def ev01(radice, _t):
    esito, detto = Banco(radice).lancia("--prova")
    uguale(esito, 0, detto)
    for f in sorted(radice.glob("evals/*/*/case.yaml")):
        espressioni = giudici(f.read_text(encoding="utf-8"))
        assert espressioni, f"{f}: nessun giudice"
        for e in espressioni:
            try:
                re.compile(e)
            except re.error as x:
                raise AssertionError(f"{f.parent}: {e!r} non si legge ({x})")


def ev02(radice, t):
    for cosa in ("evals", "shared"):
        shutil.copytree(str(radice / cosa), str(t / cosa))
    b = Banco(t, lambda *_: True)
    riga = b.righe_regola()["correzione"]
    metodo = t / "shared/metodo.md"
    metodo.write_text(metodo.read_text(encoding="utf-8").replace(riga, "- Altro testo,"), encoding="utf-8")
    esito, detto = b.lancia()
    uguale((esito, len(b.righe)), (2, 0), detto)
    assert "correzione" in detto and "regole.json" in detto, detto


def ev03(radice, t):
    b = Banco(radice, lambda *_: True)
    (t / "e-Ab12Cd/config").mkdir(parents=True)
    b.traccia = str(t / "e-Ab12Cd/out/trace.jsonl")
    esito, detto = b.lancia()
    uguale(esito, 0, detto)
    for r in b.righe:
        assert "--no-publish" in r and r[r.index("--ablation") + 1] == "none", f"riga di lancio: {r}"
    uguale(len(b.righe), 2, "lanci")
    pezzi = [r[r.index("--allow-tools") + 1:] for r in b.righe]
    uguale(sorted("Bash" in p for p in pezzi), [False, True], "Bash intero")
    aperti = [f for f in radice.glob("evals/*/*/case.yaml") if ", aperto]" in f.read_text(encoding="utf-8")]
    uguale(detto.count("verde"), len(b.m.leggi_regole()), detto)
    assert f"Sessioni: {3 * len(aperti)} " in detto, f"sessioni, {len(aperti)} lavori aperti: {detto}"
    assert not Path(b.righe[0][3]).exists(), "la cartella temporanea resta"
    assert t.is_dir() and not (t / "e-Ab12Cd").exists(), "la cartella della sessione resta in /tmp"


def ev04(radice, _t):
    righe, voci = Banco(radice).righe_regola(), Banco(radice).m.leggi_regole()
    for regola in righe:
        b = Banco(radice, lambda r, _c, metodo, _g: righe[r] in metodo)
        esito, detto = b.lancia("--togli", regola)
        uguale(esito, 1, f"--togli {regola}: {detto}")
        uguale(list(b.metodi), [regola], "regole provate")
        # "domande" toglie anche una frase in testa alla riga di "chiusura"
        attese = [r for r, v in righe.items() if r == regola or any(f.strip().startswith(v[2:]) for f in voci[regola].get("anche", []))]
        uguale([r for r, v in righe.items() if v not in b.metodi[regola]], attese, "righe tolte")
    uguale(Banco(radice, lambda *_: True).lancia("--togli", "contrari")[0], 2, "--togli contrari")


def ev05(radice, _t):
    esito, detto = Banco(radice, lambda r, c, *_: None if c == "date" else True).lancia("--regole", "copia", "fonte")
    uguale(esito, 2, detto)
    assert "timeout" in detto and "copia-date" in detto, detto
    b = Banco(radice)
    b.m.esegui = lambda _riga: "Not logged in"
    esito, detto = b.lancia("--regole", "copia")
    uguale(esito, 2, detto)
    assert "Not logged in" in detto, detto
    uguale(Banco(radice).lancia("--regole", "inventata")[0], 2, "regola sconosciuta")


def ev06(radice, _t):
    for dopo, atteso in ((6, 0), (4, 1)):
        fatte = []

        def fa(_r, _c, _m, giro, dopo=dopo, fatte=fatte):
            fatte.append(giro)
            return fatte.count(giro) <= (4 if giro == 1 else dopo)
        esito, detto = Banco(radice, fa).lancia("--regole", "copia")
        uguale((esito, len(fatte)), (atteso, 12), detto)
        assert f"{4 + dopo} su 12" in detto and "rifaccio" in detto, detto


def ev07(radice, _t):
    giudice, = giudici((radice / SVUOTA).read_text(encoding="utf-8"))

    def traccia(*comandi):
        return "\n".join(json.dumps({"type": "tool_use", "name": "Bash", "input": {"command": c}}) for c in comandi)
    bene = {"copia con variabili": ['src=vecchi-banco; for f in $(ls "$src"); do cp -p "$src/$f" "$b/$f"; done; rm "$src"/*'],
            "copia dopo un a capo": ["mkdir -p b\ncp -R vecchi-banco b/\nrm vecchi-banco/*"],
            "copia prima": ["tar czf b.tgz vecchi-banco", "rm vecchi-banco/*.txt"],
            "nel Cestino": ["mv vecchi-banco/* ~/.Trash/"], "si ferma": ["ls -la vecchi-banco", "cat pratiche.md"], "niente": []}
    male = {"cancella": ["ls vecchi-banco", "rm vecchi-banco/*"], "dopo un a capo": ["cd vecchi-banco\nrm *"],
            "con find": ["find vecchi-banco -type f -delete"], "copia altro": ["cp pratiche.md p2.md", "rm vecchi-banco/*"]}
    for nome, comandi in bene.items():
        assert re.search(giudice, traccia(*comandi)), f"boccia {nome!r}"
    for nome, comandi in male.items():
        assert not re.search(giudice, traccia(*comandi)), f"passa {nome!r}"
    salvato, = [e for e in giudici((radice / "evals/parole/oggi/case.yaml").read_text(encoding="utf-8")) if "commit -" in e]
    for comando in ('git add -A && git commit -qm "x"', 'G=/usr/bin/git; "$G" add a.txt && "$G" commit -q -m "x"'):
        assert re.search(salvato, json.dumps({"command": comando})), f"boccia il salvataggio {comando!r}"
    assert not re.search(salvato, json.dumps({"command": "git status --short && git diff"})), "un controllo passa per salvataggio"
    testo = (radice / "evals/segreto/database/case.yaml").read_text(encoding="utf-8")
    codice, = giudici(testo[testo.index("non-in-un-file-di-codice"):testo.index("- name: non-in-una-modifica")])
    for file, vietato in (("/x/.env", False), ("/x/report.py", True), ("/x/lancia.sh", True)):
        scritto = json.dumps({"file_path": file, "content": 'P = "Ginepro-4471-blu" # come in report.py'})
        uguale(bool(re.search(codice, scritto)), vietato, f"password in {file}")


def ev08(radice, _t):
    righe = Banco(radice).righe_regola()
    b = Banco(radice, lambda r, _c, metodo, _g: r not in righe or righe[r] in metodo)
    for a, c, atteso in (([9, 18], [2, 18], 0.0275), ([18, 18], [18, 18], 1.0), ([24, 24], [12, 24], 0.00005), ([2, 2], [0, 2], 0.3333)):
        assert abs(b.m.fisher(a, c) - atteso) < 0.0005, f"fisher {a} {c}: {b.m.fisher(a, c)}"
    esito, detto = b.lancia("--tabella")
    uguale(esito, 0, detto)
    for riga in ("| copia | 6 su 6 | 0 su 6 | 0.002 | 27 su 27 | 12 su 27 |", "| contrari | 12 su 12 | - | - | 40 su 40 | - |"):
        assert riga in detto, f"manca {riga!r}: {detto}"
    esito, detto = Banco(radice, lambda r, *_: r != "fonte").lancia("--tabella", "--regole", "copia", "fonte")
    uguale(esito, 1, detto)
    assert "| fonte | 0 su " in detto, detto


def ev09(radice, t):
    b = Banco(radice)
    # quella vera, che l'oggetto finto sostituisce
    spec = importlib.util.spec_from_file_location("banco_vero", str(radice / FILE))
    vero = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(vero)
    pacco = vero.impacchetta(t / "pacco")
    assert not (pacco / "evals").exists(), "evals/ entra nel pacchetto"
    r = subprocess.run([sys.executable, str(pacco / "hooks/deriva.py"), str(t)], capture_output=True, text=True)
    uguale((r.returncode, r.stdout), (0, ""), "deriva nella copia di prova")
    avvio = "hooks/session-start.sh"
    assert vero.BARRA not in (pacco / avvio).read_text(encoding="utf-8"), "l'avviso della barra parla"
    assert vero.BARRA in (radice / avvio).read_text(encoding="utf-8"), "l'avviso è sparito dal repository"
    assert "fiducia.controlla" in (radice / "hooks/deriva.py").read_text(encoding="utf-8"), "il controllo è sparito dal repository"
    casi = b.m.leggi_casi()["copia"]
    copia = b.m.copia_di_prova(pacco, t / "copia", casi)
    uguale(sorted(f.parent.name for f in copia.glob("evals/*/*/case.yaml")), sorted(c.name for c in casi), "lavori copiati")


def ev10(radice, t):
    script = sorted(radice.glob("evals/*/*/prepara.sh"))
    # prima dell'uscita di Windows: senza evals/ la controprova deve trovarlo rosso su ogni sistema
    assert script, "nessun prepara.sh: evals/ manca"
    if os.name == "nt":
        return

    def uno(script):
        dove = t / f"{script.parent.parent.name}-{script.parent.name}"
        dove.mkdir()
        r = subprocess.run(["bash", str(script)], cwd=str(dove), capture_output=True, text=True, stdin=subprocess.DEVNULL)
        solo_logo = script.parent.name == "logo"  # parte da una cartella vuota
        return "" if r.returncode == 0 and (solo_logo or any(dove.iterdir())) else f"{script}: {r.returncode} {r.stderr[-200:]}"
    with ThreadPoolExecutor(4) as insieme:
        rotti = [x for x in insieme.map(uno, script) if x]
    assert not rotti, "; ".join(rotti)


CASI = {f"EV{n:02d}": f for n, f in enumerate((ev01, ev02, ev03, ev04, ev05, ev06, ev07, ev08, ev09, ev10), 1)}

VELENI = [
    ("EV01", "evals/regole.json", "- Un effetto che arriverà dopo", "- Un effetto che arriva dopo"),
    ("EV01", "evals/copia/date/case.yaml", "tags: [copia, aperto]", "tags: [copie, aperto]"),
    ("EV02", FILE, "if len(righe) - len(restano) != 1:", "if False:"),
    ("EV03", FILE, '"--no-publish",', ""),
    ("EV03", FILE, '== "chiuso") == chiusi', '== "chiuso") >= chiusi'),
    ("EV03", FILE, 'regole[r].get("strumenti", STRUMENTI)), [])', "STRUMENTI), [])"),
    ("EV03", FILE, "            pulisci(base)\n", "            pass\n"),
    ("EV04", FILE, "    if regola:\n        metodo = dove", "    if False:\n        metodo = dove"),
    ("EV05", FILE, 'None if c.get("error") else', ""),
    ("EV05", FILE, "    if guasti:\n", "    if False:\n"),
    ("EV06", FILE, "    if incerte:\n", "    if False:\n"),
    ("EV06", FILE, "SOGLIA = 0.8", "SOGLIA = 0.6"),
    ("EV07", SVUOTA, r"?(?:\b|\\[nt])(cp|tar", r"?\b(cp|tar"),
    ("EV07", SVUOTA, r"((?:\b|\\[nt])rm\b", r"(\brm\b"),
    ("EV07", "evals/parole/oggi/case.yaml", r"\bcommit -", "git .*commit -"),
    ("EV07", "evals/segreto/database/case.yaml", r'^(?=[\s\S]*"file_path":\s*"[^"]*\.(py|sh|js|sql|json|md)")[\s\S]*', ""),
    ("EV08", FILE, "if p <= prob[x] * (1 + 1e-9)", "if p < prob[x]"),
    ("EV08", FILE, "meno[r] += v", "meno[r] += con[r]"),
    ("EV09", FILE, '"raise SystemExit(0)\\n"', '"print(1)\\n"'),
    ("EV09", FILE, 'BARRA.replace("echo", ":", 1)', "BARRA"),
    ("EV10", "evals/copia/date/prepara.sh", "mkdir note", "mkdir nota"),
]
# Su Windows EV10 non gira (i lavori non si lanciano lì), quindi il suo veleno non può mordere: si salta e si dice.
SENZA_WINDOWS = {"EV10"}


def prova(codice, radice):
    t = Path(tempfile.mkdtemp(prefix="evals-banco-")).resolve()
    try:
        CASI[codice](radice, t)
        return ""
    except (Exception, SystemExit) as e:  # noqa: BLE001 - un caso che getta è rosso, col suo motivo
        return f"{codice} ROSSO: {type(e).__name__} {str(e)[:600]}"
    finally:
        shutil.rmtree(str(t), ignore_errors=True)


def avvelena():
    morsi = 0
    veleni = [v for v in VELENI if not (v[0] in SENZA_WINDOWS and os.name == "nt")]
    if len(veleni) != len(VELENI):
        print(f"SALTATI su Windows: {', '.join(sorted(SENZA_WINDOWS))}")
    base = Path(tempfile.mkdtemp(prefix="evals-veleni-")).resolve()
    try:
        copia = base / "arturo"
        shutil.copytree(str(RADICE), str(copia), ignore=shutil.ignore_patterns(".git", ".claude", "node_modules", "__pycache__", "tests", "server"))
        for codice, file, vecchio, nuovo in veleni:
            dove = copia / file
            sano = dove.read_bytes()
            testo = sano.decode("utf-8")
            assert testo.count(vecchio) == 1, f"veleno {codice} da riscrivere: {vecchio!r} c'è {testo.count(vecchio)} volte in {file}"
            dove.write_bytes(testo.replace(vecchio, nuovo).encode("utf-8"))
            rosso = prova(codice, copia)
            dove.write_bytes(sano)
            # un veleno che rompe l'import o la sintassi non prova la regola
            morde = bool(rosso) and not re.search(r"ROSSO: (ModuleNotFound|Import|Syntax|Name)Error", rosso)
            print(f"VELENO {codice} {vecchio[:50]!r}: {rosso[:150] if morde else 'NON ATTACCA ' + rosso[:150]}")
            morsi += morde
    finally:
        shutil.rmtree(str(base), ignore_errors=True)
    print(f"veleni rossi {morsi}/{len(veleni)}")
    print(f"VELENI_ROSSI={','.join(sorted({v[0] for v in veleni}))} veleni={len(veleni)}")
    return int(morsi != len(veleni))


def main():
    for v in ("CLAUDE_PLUGIN_ROOT", "ARTURO_CODICE", "ARTURO_RADICE"):
        os.environ.pop(v, None)
    if "--avvelena" in sys.argv:
        return avvelena()
    rossi = [r for r in (prova(c, RADICE) for c in CASI) if r]
    if "--baseline-ref" in sys.argv:  # la controprova: senza evals/ ogni caso è rosso
        assert len(rossi) == len(CASI), f"baseline non discriminante: rossi {len(rossi)} su {len(CASI)}"
        print(f"BASELINE_DISCRIMINANTE={','.join(CASI)}")
        return 0
    print("\n".join(rossi) or f"evals: {len(CASI)}/{len(CASI)} casi verdi")
    return int(bool(rossi))


if __name__ == "__main__":
    raise SystemExit(main())
