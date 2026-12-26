#!/usr/bin/env python3
"""PR01-PR07: le proposte di todo (bin/todo_proposte.py, #7364, segnalazione n. 153).

PR01 una proposta non è un todo: lo diventa con `accetta`, con campi e nota. PR02 un no non torna, nemmeno con parole un
po' diverse, e una cosa già aperta non si propone. PR03 tre no di fila spengono il genere, un sì in mezzo azzera il
conto, `generi --riapri` lo riaccende, "altro" non si spegne. PR04 senza risposta esce dopo 30 giorni e non conta come
un no; oltre 10 in attesa non se ne aggiungono. PR05 le proposte seguono un progetto rinominato. PR06 con una fonte
esterna la proposta resta in Arturo e il sì scrive il todo là; se la fonte non risponde resta in attesa. PR07 righe
rotte e doppie di un merge non cambiano niente, e due macchine con lo stesso numero ne hanno due diversi.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

OGGI = dt.date.today().isoformat()


class Casa:
    def __init__(self, repo: Path, base: Path):
        self.repo, self.home = repo, base / "home"
        self.dati = self.home / ".claude" / "data" / "todo"
        self.file = self.dati / "proposte.jsonl"
        self.dati.mkdir(parents=True)

    def arturo(self, *argomenti: str, rc: int = 0, oggi: str = OGGI, ingresso: str = "") -> str:
        env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home), ARTURO_OGGI=oggi,
                   PYTHONIOENCODING="utf-8", ARTURO_TELEMETRIA="0")
        for k in ("ARTURO_TODO", "ARTURO_HOME", "CLAUDE_CONFIG_DIR"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, str(self.repo / "bin" / "arturo"), *argomenti], cwd=str(self.home), env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60, input=ingresso.encode("utf-8"))
        testo = r.stdout.decode("utf-8")
        assert r.returncode == rc, f"arturo {' '.join(argomenti)}: uscita {r.returncode}, attesa {rc}: {testo}"
        return testo

    def todo(self, *argomenti: str, **altro) -> str:
        return self.arturo("todo", *argomenti, **altro)

    def proponi(self, titolo: str, genere: str = "miglioria", **altro) -> str:
        return self.todo("proponi", titolo, "--genere", genere, "--progetto", "libro", **altro)

    def attesa(self, **altro) -> list:
        return [p["id"] for p in json.loads(self.todo("proposte", "--json", **altro))["proposte"]]

    def aperti(self) -> dict:
        return {t["id"]: t for g in json.loads(self.todo("--json"))["gruppi"] for t in g["todo"]}


def pr01(c: Casa) -> None:
    c.todo("proponi", "--genere", "controllo", "--progetto", "libro", "--priorita", "alta", "--note", "dal capitolo tre",
           "--stdin", ingresso="Rileggere le $(note) dell'editor")
    assert not c.aperti(), "PR01 una proposta è già un todo"
    assert "Una proposta aspetta" in c.todo(), "PR01 la lista dei todo non dice che c'è una proposta"
    assert "P1 è il todo #1" in c.todo("accetta", "P1"), "PR01 accetta non dice il numero"
    t = c.aperti()[1]
    assert (t["titolo"], t["priorita"], t["chi"], t["progetto"]) == ("Rileggere le $(note) dell'editor", "alta", "io", "libro"), \
        f"PR01 campi persi: {t}"
    assert "dal capitolo tre" in c.todo("mostra", "1") and c.attesa() == [], "PR01 nota persa o proposta ancora in attesa"
    c.todo("accetta", "P1", rc=2)
    c.proponi("Cambiare la copertina", genere="fantasia", rc=2)


def pr02(c: Casa) -> None:
    c.proponi("Rifare l'indice del libro")
    c.proponi("Rifare indice del libro", rc=4)
    c.todo("rifiuta", "1", "--motivo", "non serve")
    assert "ha già detto no" in c.proponi("Rifare l'indice libro", genere="documento", rc=5), "PR02 il no torna"
    c.todo("aggiungi", "Mandare la bozza all'editor", "--progetto", "libro")
    assert "#1" in c.proponi("Mandare la bozza all'editor", rc=4), "PR02 propone un todo già aperto"


def pr03(c: Casa) -> None:
    nomi = ["Colorare grafico", "Tradurre prefazione", "Stampare locandina", "Registrare podcast", "Montare trailer"]
    for n in nomi[:4]:
        c.proponi(n)
    c.todo("rifiuta", "P1,P2")
    c.todo("accetta", "P3")
    assert "Tre no di fila" not in c.todo("rifiuta", "P4"), "PR03 un sì in mezzo non azzera il conto"
    for n in ("Disegnare mappa", "Comprare inchiostro"):
        c.proponi(n)
    assert "Tre no di fila" in c.todo("rifiuta", "tutte"), "PR03 tre no di fila non spengono il genere"
    assert "3 no di fila" in c.proponi(nomi[4], rc=5), "PR03 il motivo non esce"
    assert "spento" in c.todo("generi"), "PR03 generi non lo dice"
    c.proponi(nomi[4], genere="ricerca")
    c.todo("generi", "--riapri", "miglioria")
    c.proponi("Aggiornare la bibliografia")
    for n in ("Primo esempio", "Secondo capitolo", "Terza figura"):
        c.proponi(n, genere="altro")
    c.todo("rifiuta", "tutte")
    c.proponi("Quarta tabella", genere="altro")


def pr04(c: Casa) -> None:
    dopo = (dt.date.today() + dt.timedelta(days=31)).isoformat()
    parole = "alfa bravo carlo delta eco foxtrot golfo hotel india giulietta".split()
    for p in parole:
        c.proponi(f"{p}{p} {p}")
    assert "senza risposta" in c.proponi("kilo kilokilo", rc=5), "PR04 l'undicesima passa"
    assert len(c.attesa()) == 10 and c.attesa(oggi=dopo) == [], "PR04 dopo 30 giorni restano in attesa"
    c.proponi("kilo kilokilo", oggi=dopo)
    assert "no di fila" not in c.todo("generi"), "PR04 una proposta senza risposta conta come un no"


def pr05(c: Casa) -> None:
    c.todo("aggiungi", "Mandare la bozza", "--progetto", "libro")
    c.proponi("Rifare la copertina")
    c.arturo("progetti", "rinomina", "libro", "romanzo")
    voci = json.loads(c.todo("proposte", "--progetto", "romanzo", "--json"))["proposte"]
    assert [p["id"] for p in voci] == [1], f"PR05 la proposta non segue la rinomina: {voci}"


def pr06(c: Casa) -> None:
    fonte, diario = c.home / "fonte.py", c.home / "diario.txt"
    fonte.write_text("import sys\nopen(r'%s', 'a', encoding='utf-8').write('|'.join(sys.argv[1:]) + '\\n')\n"
                     "print('#77 scritto')\n" % diario, encoding="utf-8")
    (c.home / ".claude" / "arturo").mkdir()
    local = c.home / ".claude" / "arturo" / "fonte-task.local"
    local.write_text(f'comando = "{Path(sys.executable).as_posix()}" "{fonte.as_posix()}"\n', encoding="utf-8")
    c.todo("proponi", "Rifare la copertina", "--genere", "miglioria", "--progetto", "libro", "--note", "in blu")
    assert not diario.exists(), "PR06 la proposta è già nella fonte"
    assert "#77" in c.todo("accetta", "P1"), "PR06 il numero della fonte non torna"
    righe = diario.read_text(encoding="utf-8").splitlines()
    assert righe[0].startswith("aggiungi|Rifare la copertina|--progetto|libro") and righe[1] == "nota|77|in blu", f"PR06 {righe}"
    fonte.write_text("raise SystemExit(3)\n", encoding="utf-8")
    c.proponi("Tradurre la prefazione")
    c.todo("accetta", "P2", rc=2)
    assert c.attesa() == [2], "PR06 con la fonte giù la proposta si perde"


def pr07(c: Casa) -> None:
    c.proponi("Rifare la copertina")
    riga = c.file.read_text(encoding="utf-8")
    altra = dict(json.loads(riga), ev="b" * 32, todo="c" * 32, ts="2099-01-01T00:00:00+00:00")
    altra["dati"] = dict(altra["dati"], titolo="Tradurre la prefazione")
    c.file.write_text(riga + "non è json\n" + riga + '{"v": 1}\n' + json.dumps(altra) + "\n", encoding="utf-8")
    assert c.attesa() == [1, 2], f"PR07 numeri dopo un merge: {c.attesa()}"
    c.todo("rifiuta", "P2")
    assert c.attesa() == [1], "PR07 il no va alla proposta sbagliata, o l'orologio avanti lo copre"


TESTS = {"PR01": pr01, "PR02": pr02, "PR03": pr03, "PR04": pr04, "PR05": pr05, "PR06": pr06, "PR07": pr07}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--baseline-ref")
    args = parser.parse_args()
    falliti = []
    for nome, prova in TESTS.items():
        with tempfile.TemporaryDirectory() as tmp:
            try:
                prova(Casa(args.repo.resolve(), Path(tmp)))
            except Exception as e:  # ogni guasto è un rosso col suo nome
                falliti.append(nome)
                if not args.baseline_ref:
                    print(f"FAIL {nome}: {type(e).__name__}: {e}")
    if args.baseline_ref:
        assert falliti == list(TESTS), f"baseline non discriminante: falliscono solo {falliti}"
        print(f"BASELINE_DISCRIMINANTE={','.join(falliti)}")
        return 0
    print(f"{'FAIL' if falliti else 'PASS'} controlli={len(TESTS)} rossi={len(falliti)}")
    return 1 if falliti else 0


if __name__ == "__main__":
    raise SystemExit(main())
