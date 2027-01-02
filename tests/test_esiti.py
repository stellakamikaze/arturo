#!/usr/bin/env python3
"""ES01-ES08: `arturo esito`, com'è finito un lavoro (2/1/2027, #7816).

ES01 segna scrive una scheda; lo stesso lavoro per la stessa persona la aggiorna e non la raddoppia, anche con maiuscole
     e accenti diversi; le cose imparate si sommano; uno stato nuovo senza fonte non tiene la fonte di prima;
ES02 uno stato che non c'è, un lavoro nuovo senza stato, una data storta e un id inventato escono con un errore;
ES03 a memoria spenta non scrive e non stampa niente; un segreto non si scrive (exit 5);
ES04 il messaggio su un lavoro simile porta l'esito: il nome del cliente, o due parole in comune. Le parole che stanno in
     ogni lavoro ("nuovo preventivo") da sole non bastano, e al massimo escono tre righe;
ES05 a parità di somiglianza l'accettato sta prima del rifiutato e del consegnato;
ES06 la stessa scheda torna una volta per sessione, e di nuovo se cambia;
ES07 "hanno accettato il preventivo" invita a scrivere l'esito; la domanda "hanno accettato?" no; un file rotto, uno stdin
     storto e un messaggio enorme tacciono ed escono 0;
ES08 l'hook del messaggio lo chiama, ma non su un comando; `arturo`, /fine, metodo, riferimento e privacy ne parlano.

--avvelena rompe una regola per volta ed esce 0 solo se il suo caso diventa rosso.
Senza rete né Claude: una HOME di prova. Solo libreria standard.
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

CASI = ["ES01", "ES02", "ES03", "ES04", "ES05", "ES06", "ES07", "ES08"]
TOKEN = "ghp_" + "a1B2c3D4e5F6" * 3  # composto qui: intero nel file fermerebbe il gate dei segreti
COPIA = ("bin", "hooks", "docs", "shared", "scripts", "commands")


class Lab:
    def __init__(self, repo: Path, base: Path):
        self.repo, self.casa = repo, base
        self.cl = base / ".claude"
        (self.cl / "data" / "memory").mkdir(parents=True)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ARTURO"))}
        self.env.update(HOME=str(base), USERPROFILE=str(base), PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8",
                        ARTURO_TELEMETRIA="0")

    def esito(self, *a, stdin=""):
        return subprocess.run([sys.executable, "-B", str(self.repo / "bin" / "esiti.py"), *a], env=self.env, input=stdin,
                              capture_output=True, encoding="utf-8", errors="replace", timeout=60)

    def segna(self, *a):
        r = self.esito("segna", *a)
        assert r.returncode == 0, f"segna {a} esce {r.returncode}: {r.stderr[-300:]}"
        return r.stdout

    def blocco(self, prompt, sessione="s-1"):
        r = self.esito("blocco", stdin=json.dumps({"prompt": prompt, "session_id": sessione}))
        assert r.returncode == 0, f"blocco esce {r.returncode}"
        return r.stdout

    def schede(self) -> list:
        return sorted((self.cl / "data" / "memory" / "esiti").glob("*.json"))


def es01(lab: Lab):
    lab.segna("Strategia social", "--per", "Museo Novità", "--stato", "consegnato", "--fonte", "email del 9/12", "--imparato", "uno")
    lab.segna("strategia  SOCIAL", "--per", "museo novita", "--stato", "accettato", "--cifra", "3.000 € + IVA", "--imparato", "due")
    if len(lab.schede()) != 1:
        return f"{len(lab.schede())} schede invece di una"
    e = json.loads(lab.schede()[0].read_text(encoding="utf-8"))
    if e["stato"] != "accettato" or e["cifra"] != "3.000 € + IVA" or e["imparato"] != ["uno", "due"]:
        return f"scheda non aggiornata: {e}"
    if "fonte" in e:
        return "la fonte dell'invio prova ora un'accettazione"
    lab.segna("Strategia social", "--per", "Altro museo", "--stato", "rifiutato")
    return None if len(lab.schede()) == 2 else "un altro cliente ha preso la stessa scheda"


def es02(lab: Lab):
    for a, atteso in ((("X", "--stato", "forse"), 2), (("X",), 2), (("X", "--stato", "finito", "--data", "ieri"), 2),
                      (("X", "--id", "mai-visto", "--stato", "finito"), 3), (("X", "--id", "../fuori", "--stato", "finito"), 2)):
        r = lab.esito("segna", *a)
        if r.returncode != atteso:
            return f"{a} esce {r.returncode}, atteso {atteso}"
    return "ha scritto lo stesso" if lab.schede() else None


def es03(lab: Lab):
    for a in (("Sito", "--imparato", f"token {TOKEN}"), ("Sito", "--imparato", "password del wifi: Gatto2026!"),
              ("Sito", "--cifra", "4111.1111.1111.1111"), ("Sito, la password è Gatto2026!",), ("Sito", "--fonte", "PIN 4821")):
        r = lab.esito("segna", *a, "--stato", "finito")
        if r.returncode != 5 or lab.schede():
            return f"{a}: un segreto esce {r.returncode}, {len(lab.schede())} schede"
    lab.segna("Rassegna in cortile", "--per", "Lanterna", "--stato", "finito")
    lab.env["ARTURO_MEMORIA"] = "0"
    r = lab.esito("segna", "Altro", "--stato", "finito")
    if r.returncode != 4 or len(lab.schede()) != 1:
        return f"a memoria spenta esce {r.returncode} con {len(lab.schede())} schede"
    return "a memoria spenta il messaggio porta un esito" if lab.blocco("un lavoro per Lanterna") else None


def es04(lab: Lab):
    lab.segna("Strategia TikTok", "--per", "Fondazione Aurora", "--stato", "accettato", "--cifra", "3.000 €")
    lab.segna("Preventivo nuovo sito", "--per", "Cliente Bora", "--stato", "consegnato")
    if "3.000 €" not in lab.blocco("un museo di Firenze ci chiede una strategia TikTok", "a"):
        return "due parole in comune non bastano"
    if "TikTok" not in lab.blocco("come era andata con Aurora?", "b"):
        return "il nome del cliente non basta"
    if lab.blocco("preparami un nuovo preventivo per un cliente", "c"):
        return "le parole di ogni lavoro portano un esito che non c'entra"
    if lab.blocco("che tempo fa domani a Torino?", "d"):
        return "un messaggio qualunque porta un esito"
    if lab.blocco("presento il progetto a una fondazione nuova", "f"):
        return "una parola generica nel nome del cliente porta un esito"
    lab.segna("Cinema Ultra", "--per", "Delta", "--stato", "accettato", "--parole", "moda, rassegna, negozio")
    if "Ultra" not in lab.blocco("un marchio di moda vuole una rassegna", "g"):
        return "le parole della scheda non contano"
    for n in "abcde":
        lab.segna(f"Mostra fotografica {n}", "--per", "Galleria Cometa", "--stato", "finito")
    righe = [r for r in lab.blocco("una mostra per Cometa", "e").splitlines() if r.startswith("- ")]
    return None if len(righe) == 3 else f"{len(righe)} righe invece di tre"


def es05(lab: Lab):
    for stato, luogo in (("consegnato", "Uno"), ("rifiutato", "Due"), ("accettato", "Tre")):
        lab.segna("Laboratorio podcast estivo", "--per", luogo, "--stato", stato, "--data", "2026-10-01")
    righe = [r for r in lab.esito("cerca", "laboratorio", "podcast").stdout.splitlines() if r.startswith("- ")]
    ordine = [next(s for s in ("consegnato", "rifiutato", "accettato") if s in r) for r in righe]
    return None if ordine == ["accettato", "rifiutato", "consegnato"] else f"ordine {ordine}"


def es06(lab: Lab):
    lab.segna("Rassegna di cinema", "--per", "Lanterna", "--stato", "consegnato")
    if not lab.blocco("rassegna per Lanterna", "s") or lab.blocco("ancora la rassegna per Lanterna", "s"):
        return "la stessa scheda non esce una volta sola"
    if not lab.blocco("rassegna per Lanterna", "t"):
        return "un'altra sessione non la vede"
    f = lab.schede()[0]
    e = json.loads(f.read_text(encoding="utf-8"))
    e.update(stato="accettato", aggiornato="2099-01-01T00:00:00")
    f.write_text(json.dumps(e), encoding="utf-8")
    return None if "accettato" in lab.blocco("rassegna per Lanterna", "s") else "una scheda cambiata non torna"


def es07(lab: Lab):
    for frase in ("hanno accettato il preventivo a 3.000 euro", "Ha detto di sì, si parte lunedì.", "il bando è stato bocciato",
                  "la lezione è andata bene"):
        if "ESITO:" not in lab.blocco(frase, ""):
            return f"non vede l'esito in {frase!r}"
    for frase in ("hanno accettato il preventivo?", "scrivi un preventivo per la mostra", "ho accettato i termini del sito"):
        if "ESITO:" in lab.blocco(frase, ""):
            return f"vede un esito in {frase!r}"
    lab.segna("Rassegna", "--per", "Lanterna", "--stato", "finito")
    (lab.schede()[0].parent / "rotta.json").write_text("{", encoding="utf-8")
    (lab.schede()[0].parent / "altra.json").write_text('{"lavoro": 3, "stato": "finito"}', encoding="utf-8")
    if "Rassegna" not in lab.blocco("un lavoro per Lanterna", "z"):
        return "una scheda rotta ferma le altre"
    if lab.blocco("Lanterna " * 2000, "y"):
        return "un messaggio enorme porta un esito"
    r = lab.esito("blocco", stdin="non è json")
    return None if r.returncode == 0 and not r.stdout and not r.stderr else f"stdin storto: exit {r.returncode} {r.stderr[:80]}"


def es08(lab: Lab):
    lab.segna("Rassegna di cinema", "--per", "Lanterna", "--stato", "accettato")

    def hook(prompt, sessione):
        return subprocess.run([sys.executable, "-B", str(lab.repo / "hooks" / "inject-now.py")], env=lab.env, capture_output=True,
                              input=json.dumps({"prompt": prompt, "session_id": sessione}), encoding="utf-8", errors="replace", timeout=60)
    r = hook("prepariamo una rassegna per Lanterna", "h1")
    if r.returncode or "ESITI:" not in r.stdout:
        return f"l'hook del messaggio non porta l'esito: {r.returncode} {(r.stdout + r.stderr)[-200:]}"
    comando = "<command-name>/inizio</command-name>\n<command-args>Lanterna</command-args>"
    if "ESITI:" in hook(comando, "h2").stdout or "ESITI:" in hook("/inizio Lanterna", "h3").stdout:
        return "un comando porta gli esiti"
    for f, pezzo in (("bin/chiusura.py", "righe += [\"\", *ESITO]"), ("bin/chiusura.py", "arturo esito segna"),
                     ("shared/metodo-casi.md", "`arturo esito cerca"), ("docs/riferimento.md", "`arturo esito`"),
                     ("docs/privacy.md", "## Com'è finito un lavoro")):
        if pezzo not in (lab.repo / f).read_text(encoding="utf-8"):
            return f"{f} non parla di arturo esito"
    r = subprocess.run([sys.executable, "-B", str(lab.repo / "bin" / "arturo"), "esito", "elenco"], env=lab.env,
                       capture_output=True, encoding="utf-8", errors="replace", timeout=60)
    return None if "Rassegna di cinema" in r.stdout else f"arturo esito elenco: {(r.stdout + r.stderr)[-200:]}"


FUNZIONI = dict(zip(CASI, (es01, es02, es03, es04, es05, es06, es07, es08)))
F = "bin/esiti.py"
VELENI = [
    ("ES01", F, 'f"{piano(una_riga(lavoro))}|{piano(una_riga(per))}"', 'f"{lavoro}|{per}"'),
    ("ES01", F, '        e.pop("fonte", None)', '        pass'),
    ("ES01", F, '(e["imparato"] + [voce])', '[voce]'),
    ("ES02", F, '    if prima is None and not a.stato:', '    if False:'),
    ("ES02", F, '    if a.id and prima is None:', '    if False:'),
    ("ES03", F, '    if sospetti:', '    if False:'),
    ("ES03", F, '[m for m in map(credenziali.perche_no, testi) if m] or ', ''),
    ("ES03", F, '    if not accesa():', '    if False:'),
    ("ES03", F, 'ci_sono) or not accesa():', 'ci_sono):'),
    ("ES04", F, 'sum(0.5 if comune(r) else 1.0', 'sum(1.0'),
    ("ES04", F, ' + 2.0 * bool(per & cercate)', ''),
    ("ES04", F, '[:MASSIMO_RIGHE]', ''),
    ("ES04", F, '{r for r in radici_di(e.get("per") or "") if not comune(r)}', 'radici_di(e.get("per") or "")'),
    ("ES04", F, '"fondaz", ', ''),
    ("ES04", F, 'str(e.get("parole") or ""), ', ''),
    ("ES05", F, '-PESO_STATO[e["stato"]], n', 'n'),
    ("ES06", F, 'if visti.get(e["id"]) != e.get("aggiornato")]', ']'),
    ("ES06", F, 'visti.get(e["id"]) != e.get("aggiornato")', 'e["id"] not in visti'),
    ("ES07", F, 'm.group("fine") != "?"', 'True'),
    ("ES07", F, 'return isinstance(e, dict) and isinstance(e.get("lavoro"), str) and', 'return'),
    ("ES07", F, ' or len(testo) > 8000', ''),
    ("ES08", "hooks/inject-now.py", '        script("bin/esiti.py", ["blocco"], entrata)\n', '        pass\n'),
    ("ES08", "hooks/inject-now.py", '    if not re.search(RE_COMANDO, grezzo):\n        script("bin/esiti.py"', '    if True:\n        script("bin/esiti.py"'),
    ("ES08", "bin/chiusura.py", '    righe += ["", *ESITO]\n', ''),
    ("ES08", "bin/arturo", '    "esito": ("esiti"', '    "finale": ("esiti"'),
]


def copia(repo: Path, dove: Path) -> Path:
    for c in COPIA:
        if (repo / c).is_dir():
            shutil.copytree(str(repo / c), str(dove / c), ignore=shutil.ignore_patterns("__pycache__", "node_modules"))
    return dove


def prova(repo: Path, casi: list, funzioni: dict, lab) -> dict:
    rossi = {}
    for codice in casi:
        with tempfile.TemporaryDirectory(prefix=f"{codice.lower()}-") as d:
            try:
                r = funzioni[codice](lab(repo, Path(d)))
            except Exception as e:  # noqa: BLE001 - un caso che getta è rosso, col suo motivo
                r = f"eccezione {type(e).__name__}: {e}"
        if r:
            rossi[codice] = r
    return rossi


def esegui(radice: str, avvelena: bool, nome: str, casi: list, funzioni: dict, veleni: list, lab) -> int:
    """I casi, o i veleni, su una copia. Lo usa anche tests/test_lavori.py."""
    with tempfile.TemporaryDirectory(prefix=f"{nome}-") as d:
        repo = copia(Path(radice).resolve(), Path(d) / "repo")
        if not avvelena:
            rossi = prova(repo, casi, funzioni, lab)
            for c, m in rossi.items():
                print(f"{c} ROSSO: {m}")
            print(f"{nome}: {len(casi) - len(rossi)}/{len(casi)} casi verdi")
            return 1 if rossi else 0
        mancati = 0
        for caso, file, vecchio, nuovo in veleni:
            f = repo / file
            sano = f.read_text(encoding="utf-8")
            if sano.count(vecchio) != 1:
                print(f"VELENO {caso} NON ATTACCA: {vecchio[:60]!r} compare {sano.count(vecchio)} volte")
                mancati += 1
                continue
            f.write_text(sano.replace(vecchio, nuovo), encoding="utf-8")
            rosso = prova(repo, [caso], funzioni, lab)
            f.write_text(sano, encoding="utf-8")
            print(f"VELENO {caso} {'ROSSO' if rosso else 'VERDE: il caso non vede il guasto'}: {vecchio[:50]!r}")
            mancati += not rosso
        print(f"veleni rossi {len(veleni) - mancati}/{len(veleni)}")
        print(f"VELENI_ROSSI={','.join(sorted({v[0] for v in veleni}))} veleni={len(veleni)}")
        return 1 if mancati else 0


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--repo", default=str(Path(__file__).resolve().parent.parent))
    p.add_argument("--avvelena", action="store_true")
    a = p.parse_args()
    return esegui(a.repo, a.avvelena, "esiti", CASI, FUNZIONI, VELENI, Lab)


if __name__ == "__main__":
    raise SystemExit(main())
