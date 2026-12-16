#!/usr/bin/env python3
"""NF01-NF07: arturo note, il lato di Claude delle note sulla finestra di Volta (bin/note_finestra.py).

Fino al 4/12/2026 il comando (578 righe, chiude e scarta todo) non aveva un banco (revisione del 4/12/2026,
rilievo n. 34). Ogni caso gira su una HOME finta, con le note scritte come le scrive il mod e i todo nel loro
archivio (ARTURO_TODO).

NF01 elenco: una nota versione 1 (senza filo né numero) e una versione 2 aperte prendono i numeri 1 e 2 in ordine
     di nascita; la chiusa non compare, con --tutte sì e senza numero. La versione 1 si legge col suo testo nel filo.
NF02 prendi per numero: la nota passa a "presa" e il suo todo va in corso.
NF03 rispondi per numero: una voce di Claude in coda al filo, e una nota sul todo collegato.
NF04 risolvi: la nota si chiude col riassunto nel filo e il todo collegato si chiude; un secondo risolvi sulla
     stessa nota esce 2 con "è già risolta" e non tocca il file.
NF05 scarta: la nota si chiude col motivo e il todo collegato è scartato con lo stesso motivo.
NF06 un numero che due note aperte hanno in due progetti diversi è ambiguo: prendi esce 2, nomina i progetti e
     non tocca le note. Col nome della cartella la stessa nota si prende.
NF07 la rilettura: se il file cambia fra lettura e scrittura (il mod ha appena aggiunto una voce), la risposta di
     Claude si rifà sulla versione nuova, e nessuna delle due voci si perde.

NF08 una nota nata su un altro computer porta un numero di todo che qui è di un'altra cosa: quella non si tocca, e si
     chiude il todo di questo computer che nomina la nota; se non c'è, la nota si chiude con un avviso. Il titolo vale
     solo sul todo col numero della nota (#7598, 16/12/2026).
Sulla base 1b4a7b0 (il dev prima di bin/note_finestra.py) il comando non c'è, e ogni caso è rosso col suo codice.
Con --avvelena nove copie rotte di note_finestra.py, ognuna rossa nel caso che la sorveglia.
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
from typing import Callable, Dict, List, Optional

CASI = ["NF01", "NF02", "NF03", "NF04", "NF05", "NF06", "NF07", "NF08"]
VELENI = [
    (["NF01"], '        if n["stato"] in APERTE:\n            per_progetto', '        if True:\n            per_progetto'),
    (["NF01"], '[{"chi": PERSONA_DI_SERIE, "quando": d.get("quando"), "testo": d["testo"]}]', "[]"),
    (["NF02"], '            todo_msg = sul_todo(n, ["inizia"])\n', "            todo_msg = None\n"),
    (["NF03"], '    return {**n, "filo": [*n["filo"], voce(chi, testo)]}\n', '    return {**n}\n'),
    (["NF04"], '    if n["stato"] not in APERTE:\n        raise ErroreNota(f"la nota {n[\'id\']} è già {n[\'stato\']}")\n'
               '    v = voce', '    v = voce'),
    (["NF05"], '["scarta", testo or "Nota scartata dalla finestra"]', '["fatto"]'),
    (["NF06"], "        if len(stesse) == 1:\n", "        if stesse:\n"),
    (["NF07"], "        if ora != letto:\n", "        if False:\n"),
    (["NF08"], "    numero = numero_del_todo(n)\n", "    numero = n[\"todo\"]\n"),
]


def nota(quando: str, testo: str, progetto: Optional[str], **altro) -> dict:
    """Una nota versione 2 come la scrive il mod."""
    return {"versione": 2, "quando": quando, "testo": testo, "progetto": progetto, "tipo": "correggere",
            "punto": {"x": 100, "y": 80}, "finestra": {"larghezza": 1200, "altezza": 800}, "stato": "aperta",
            "numero": None, "filo": [{"chi": "tu", "quando": quando, "testo": testo}], **altro}


class Lab:
    def __init__(self, repo: Path, ref: Optional[str], tmp: Path) -> None:
        self.tmp, self.home = tmp, tmp / "home"
        self.cl = self.home / ".claude"
        self.cl.mkdir(parents=True)
        # Sulla base la controprova passa la base estratta come --repo: la copia è la stessa.
        shutil.copytree(str(repo / "bin"), str(self.cl / "bin"), ignore=shutil.ignore_patterns("__pycache__", "*.local"))
        (self.cl / "hooks").mkdir()
        shutil.copy2(str(repo / "hooks" / "radici.py"), str(self.cl / "hooks" / "radici.py"))
        self.note = self.cl / "data" / "note-finestra"

    def env(self) -> Dict[str, str]:
        e = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home), ARTURO_TODO=str(self.tmp / "eventi.jsonl"),
                 ARTURO_TELEMETRIA="0", PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
        for k in ("CLAUDE_CONFIG_DIR", "ARTURO_CODICE", "CLAUDE_PLUGIN_ROOT"):
            e.pop(k, None)
        return e

    def arturo(self, *argv: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-B", str(self.cl / "bin" / "arturo"), *argv], capture_output=True,
                              text=True, encoding="utf-8", errors="replace", env=self.env(), timeout=120,
                              cwd=str(self.home))

    def scrivi(self, ident: str, dati: dict) -> Path:
        f = self.note / ident / "nota.json"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(dati, ensure_ascii=False, indent=2), encoding="utf-8")
        return f

    def leggi(self, ident: str) -> dict:
        return json.loads((self.note / ident / "nota.json").read_text(encoding="utf-8"))

    def todo_nuovo(self, titolo: str, *altro: str) -> int:
        r = self.arturo("todo", "aggiungi", titolo, "--progetto", "volta", *altro)
        assert r.returncode == 0, f"todo aggiungi: {r.stdout}{r.stderr}"
        return int(r.stdout.split("#")[1].split(":")[0])

    def todo(self, numero: int) -> dict:
        r = self.arturo("todo", "--json", "--tutti")
        dati = json.loads(r.stdout)
        tutti = [t for g in dati.get("gruppi", []) for t in g.get("todo", [])] + dati.get("chiusi_todo", [])
        return next((t for t in tutti if t.get("id") == numero), {})


def elenco(lab: Lab, *argv: str) -> List[tuple]:
    r = lab.arturo("note", "elenco", "--json", *argv)
    try:
        return [(n["id"], n["numero"], n["stato"]) for n in json.loads(r.stdout)["note"]]
    except (ValueError, KeyError, TypeError):
        return [("uscita", r.returncode, (r.stdout + r.stderr)[-200:])]


def nf01(lab: Lab) -> Optional[str]:
    lab.scrivi("2026-11-10_07-00-00", {"quando": "2026-11-10T07:00:00.000Z", "testo": "nota vecchia",
                                       "punto": {"x": 1, "y": 2}, "finestra": {"larghezza": 10, "altezza": 10}})
    lab.scrivi("2026-11-11_07-00-00", nota("2026-11-11T07:00:00.000Z", "nota nuova", None))
    lab.scrivi("2026-11-09_07-00-00", nota("2026-11-09T07:00:00.000Z", "nota chiusa", None, stato="risolta"))
    aperte = elenco(lab)
    tutte = elenco(lab, "--tutte")
    attese = [("2026-11-10_07-00-00", 1, "aperta"), ("2026-11-11_07-00-00", 2, "aperta")]
    if aperte != attese or tutte != attese + [("2026-11-09_07-00-00", None, "risolta")]:
        return f"NF01 elenco: aperte {aperte}, con --tutte {tutte}"
    r = lab.arturo("note", "mostra", "1")
    if r.returncode != 0 or "Tu: nota vecchia" not in r.stdout:
        return f"NF01 la nota versione 1 non ha il testo nel filo: rc {r.returncode} {(r.stdout + r.stderr)[-300:]!r}"
    return None


def _una_col_todo(lab: Lab, testo: str = "il bottone è storto") -> tuple:
    ident = "2026-11-12_07-00-00"
    numero = lab.todo_nuovo(f"Nota sulla finestra: {testo}", "--note", f"Tipo: correggere. Per partire: arturo note mostra {ident}")
    lab.scrivi(ident, nota("2026-11-12T07:00:00.000Z", testo, "volta", todo=numero))
    return ident, numero


def nf02(lab: Lab) -> Optional[str]:
    ident, numero = _una_col_todo(lab)
    r = lab.arturo("note", "prendi", "1")
    stato, todo = lab.leggi(ident).get("stato"), lab.todo(numero).get("stato")
    if r.returncode != 0 or stato != "presa" or todo != "in corso":
        return f"NF02 prendi: rc {r.returncode}, nota {stato}, todo {todo} {(r.stdout + r.stderr)[-200:]!r}"
    return None


def nf03(lab: Lab) -> Optional[str]:
    ident, numero = _una_col_todo(lab)
    r = lab.arturo("note", "rispondi", "1", "lo raddrizzo adesso")
    filo = lab.leggi(ident).get("filo") or []
    ultima = filo[-1] if filo else {}
    note = lab.todo(numero).get("note") or []
    if r.returncode != 0 or len(filo) != 2 or ultima.get("chi") != "claude" or ultima.get("testo") != "lo raddrizzo adesso" \
            or not any("lo raddrizzo adesso" in x for x in note):
        return f"NF03 rispondi: rc {r.returncode}, filo {filo}, note del todo {note}"
    return None


def nf04(lab: Lab) -> Optional[str]:
    ident, numero = _una_col_todo(lab)
    r = lab.arturo("note", "risolvi", ident, "raddrizzato il bottone")
    n = lab.leggi(ident)
    todo = lab.todo(numero).get("stato")
    if r.returncode != 0 or n.get("stato") != "risolta" or n.get("riassunto") != "raddrizzato il bottone" \
            or (n.get("filo") or [{}])[-1].get("testo") != "raddrizzato il bottone" or todo != "fatto":
        return f"NF04 risolvi: rc {r.returncode}, nota {n.get('stato')} {n.get('riassunto')}, todo {todo}"
    prima = (lab.note / ident / "nota.json").read_text(encoding="utf-8")
    di_nuovo = lab.arturo("note", "risolvi", ident, "ancora")
    dopo = (lab.note / ident / "nota.json").read_text(encoding="utf-8")
    if di_nuovo.returncode != 2 or "è già risolta" not in di_nuovo.stderr or dopo != prima:
        return f"NF04 una nota già chiusa si richiude: rc {di_nuovo.returncode} {di_nuovo.stderr[-200:]!r}"
    return None


def nf05(lab: Lab) -> Optional[str]:
    ident, numero = _una_col_todo(lab)
    r = lab.arturo("note", "scarta", "1", "va bene così")
    n = lab.leggi(ident)
    t = lab.todo(numero)
    if r.returncode != 0 or n.get("stato") != "scartata" or n.get("motivo") != "va bene così" \
            or t.get("stato") != "scartato" or t.get("motivo") != "va bene così":
        return f"NF05 scarta: rc {r.returncode}, nota {n.get('stato')} {n.get('motivo')}, todo {t.get('stato')} {t.get('motivo')}"
    return None


def nf06(lab: Lab) -> Optional[str]:
    lab.scrivi("2026-11-13_07-00-00", nota("2026-11-13T07:00:00.000Z", "uno", "libro", numero=1))
    lab.scrivi("2026-11-14_07-00-00", nota("2026-11-14T07:00:00.000Z", "due", "volta", numero=1))
    r = lab.arturo("note", "prendi", "1")
    stati = [lab.leggi(i).get("stato") for i in ("2026-11-13_07-00-00", "2026-11-14_07-00-00")]
    if r.returncode != 2 or "più note aperte hanno il numero 1" not in r.stderr or "libro" not in r.stderr \
            or stati != ["aperta", "aperta"]:
        return f"NF06 numero ambiguo: rc {r.returncode} {r.stderr[-200:]!r}, stati {stati}"
    r = lab.arturo("note", "prendi", "2026-11-14_07-00-00")
    if r.returncode != 0 or lab.leggi("2026-11-14_07-00-00").get("stato") != "presa":
        return f"NF06 col nome della cartella la nota non si prende: rc {r.returncode} {r.stderr[-200:]!r}"
    return None


# NF07 gira dentro un processo: fra la lettura e la scrittura il mod aggiunge una voce al filo.
RILETTURA = """
import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import note_finestra as nf
vero = nf._sostituisci
giri = []
def col_mod(file, letto, nuovo):
    if not giri:
        dati = json.loads(file.read_text(encoding="utf-8"))
        dati["filo"].append({"chi": "tu", "quando": "2026-11-15T07:01:00.000Z", "testo": "VOCE-DEL-MOD"})
        file.write_text(json.dumps(dati), encoding="utf-8")
    giri.append(1)
    return vero(file, letto, nuovo)
nf._sostituisci = col_mod
sys.exit(nf.main(["rispondi", "2026-11-15_07-00-00", "RISPOSTA-DI-CLAUDE"]))
"""


def nf07(lab: Lab) -> Optional[str]:
    ident = "2026-11-15_07-00-00"
    lab.scrivi(ident, nota("2026-11-15T07:00:00.000Z", "prima voce", None))
    r = subprocess.run([sys.executable, "-B", "-c", RILETTURA, str(lab.cl / "bin")], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=lab.env(), timeout=120, cwd=str(lab.home))
    try:
        testi = [v.get("testo") for v in lab.leggi(ident).get("filo") or []]
    except (OSError, ValueError):
        testi = []
    if r.returncode != 0 or testi != ["prima voce", "VOCE-DEL-MOD", "RISPOSTA-DI-CLAUDE"]:
        return f"NF07 una scrittura del mod fra lettura e scrittura si perde: rc {r.returncode}, filo {testi} " \
               f"{r.stderr[-200:]!r}"
    return None


def nf08(lab: Lab) -> Optional[str]:
    fornitore = lab.todo_nuovo("Pagare il fornitore")
    stato = lambda numero: lab.todo(numero).get("stato")  # noqa: E731
    sola, qui, vecchia = "2026-11-15_07-00-00", "2026-11-16_07-00-00", "2026-11-17_07-00-00"
    lab.scrivi(sola, nota("2026-11-15T07:00:00.000Z", "correggere il bottone", "volta", todo=fornitore))
    r = lab.arturo("note", "risolvi", sola, "corretto il bottone")
    if r.returncode != 0 or lab.leggi(sola).get("stato") != "risolta" or stato(fornitore) != "da fare" \
            or "Attenzione" not in r.stdout:
        return f"NF08 nota senza todo qui: rc {r.returncode}, fornitore {stato(fornitore)} {(r.stdout + r.stderr)[-200:]!r}"
    # Un id che comincia come quello della nota è di un'altra nota.
    altra = lab.todo_nuovo("Nota sulla finestra: altra", "--note", f"Per partire: arturo note mostra {qui}-2")
    giusto = lab.todo_nuovo("Nota sulla finestra: il margine è storto", "--note", f"Per partire: arturo note mostra {qui}")
    lab.scrivi(qui, nota("2026-11-16T07:00:00.000Z", "il margine è storto", "volta", todo=fornitore))
    r = lab.arturo("note", "risolvi", qui, "raddrizzato il margine")
    visto = [stato(x) for x in (fornitore, altra, giusto)]
    if r.returncode != 0 or visto != ["da fare", "da fare", "fatto"] or f"#{giusto}" not in r.stdout:
        return f"NF08 nota con un altro numero qui: rc {r.returncode}, stati {visto} {(r.stdout + r.stderr)[-200:]!r}"
    testo = "il titolo della finestra " + "è troppo lungo " * 9
    col_titolo = lab.todo_nuovo("Nota sulla finestra: " + testo[:100].rsplit(" ", 1)[0] + "…")
    lab.scrivi(vecchia, nota("2026-11-17T07:00:00.000Z", testo.strip(), "volta", todo=col_titolo))
    r = lab.arturo("note", "risolvi", vecchia, "accorciato")
    if r.returncode != 0 or stato(col_titolo) != "fatto":
        return f"NF08 todo riconosciuto dal titolo: rc {r.returncode}, {stato(col_titolo)} {(r.stdout + r.stderr)[-200:]!r}"
    return None


PROVE: Dict[str, Callable[[Lab], Optional[str]]] = {
    "NF01": nf01, "NF02": nf02, "NF03": nf03, "NF04": nf04, "NF05": nf05, "NF06": nf06, "NF07": nf07, "NF08": nf08}


def prova(repo: Path, ref: Optional[str], solo: Optional[List[str]] = None) -> List[str]:
    rossi = []
    for codice in solo or CASI:
        with tempfile.TemporaryDirectory(prefix="arturo-nf-") as tmp:
            try:
                esito = PROVE[codice](Lab(repo, ref, Path(tmp)))
            except Exception as e:  # noqa: BLE001 - un caso che non parte è rosso col suo codice
                esito = f"{codice} non parte: {type(e).__name__} {e}"
            if esito:
                rossi.append(esito)
    return rossi


def avvelena(repo: Path) -> int:
    vero = (repo / "bin" / "note_finestra.py").read_text(encoding="utf-8")
    inerti = []
    for attesi, giusta, rotta in VELENI:
        if vero.count(giusta) != 1:
            inerti.append(f"{attesi}: la riga {giusta.strip()[:60]!r} non c'è più, aggiorna VELENI")
            continue
        with tempfile.TemporaryDirectory(prefix="arturo-nf-veleno-") as tmp:
            copia = Path(tmp) / "repo"
            (copia / "hooks").mkdir(parents=True)
            shutil.copytree(str(repo / "bin"), str(copia / "bin"), ignore=shutil.ignore_patterns("__pycache__", "*.local"))
            shutil.copy2(str(repo / "hooks" / "radici.py"), str(copia / "hooks" / "radici.py"))
            (copia / "bin" / "note_finestra.py").write_text(vero.replace(giusta, rotta), encoding="utf-8")
            rossi = {r.split()[0] for r in prova(copia, None, attesi)}
        mancano = sorted(set(attesi) - rossi)
        print(f"VELENO {','.join(attesi)} " + (f"NON ATTACCA {mancano}" if mancano else "ROSSO"))
        if mancano:
            inerti.append(f"{attesi}: verde con {rotta.strip()[:60]!r}")
    for x in inerti:
        print("VELENO INERTE", x)
    return 1 if inerti else 0


def main() -> int:
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--baseline-ref")
    parser.add_argument("--avvelena", action="store_true")
    a = parser.parse_args()
    repo = Path(a.repo).resolve()
    if a.avvelena:
        return avvelena(repo)
    rossi = prova(repo, a.baseline_ref)
    if a.baseline_ref:
        codici = [r.split()[0] for r in rossi]
        assert codici == CASI, "baseline non discriminante: ogni caso deve essere rosso col suo codice.\n" + "\n".join(rossi)
        print(f"BASELINE_DISCRIMINANTE={','.join(codici)}")
        return 0
    for r in rossi:
        print("ROSSO", r)
    print(f"arturo note: {len(CASI) - len(rossi)}/{len(CASI)} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
