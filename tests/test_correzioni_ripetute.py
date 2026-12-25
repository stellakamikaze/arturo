#!/usr/bin/env python3
"""CR01-CR08: la correzione che torna con parole diverse (bin/correzioni_ripetute.py, 12/12/2026, #7508).

Il confronto delle parole non vede la stessa regola detta in modi diversi: su 75 correzioni vere non è mai
scattato. Ora /fine fa leggere l'elenco a Claude, che raggruppa per senso; il codice controlla sigle, sessioni e
limiti. Il raggruppamento lo fa un modello e qui non si prova: l'esito sul modello vero sta in NOVITA.md. Le
correzioni sono inventate.

CR01 ripetute stampa tutte le correzioni di tre sessioni con la sigla, anche senza una parola in comune; in due
     sessioni tace con exit 3.
CR02 l'elenco già letto non torna (exit 3) finché non arriva una correzione nuova.
CR03 regola con tre sigle di tre sessioni stampa la proposta con le frasi come prova e scrive lo stato, senza le
     frasi della persona.
CR04 tre sigle di due sessioni non bastano (exit 4), una sigla inventata è un errore (exit 2): niente stato.
CR05 una regola proposta non torna: le sue correzioni escono dall'elenco, la regola resta scritta come già
     proposta, e nemmeno /inizio la ripropone (bin/spazi.py).
CR06 una proposta per sessione e due in sette giorni; con le proposte spente l'elenco tace.
CR07 la regola va nella skill della persona quando la maggior parte delle correzioni è nata lì, altrimenti nel
     CLAUDE.md; risposta scrive il sì e il no.
CR08 /fine lancia ripetute fuori dalla rotazione e legge shared/fine-correzioni.md, che dice come raggruppare.

Con --avvelena ogni controllo riceve una copia rotta nel punto che sorveglia e deve fallire col motivo atteso.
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
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fine_testo import sorgente_chiusura  # noqa: E402

# La stessa regola ("prova tu, non darmi il comando") detta con parole diverse, e due correzioni che non c'entrano.
UGUALI = ("Il riavvio del server lo lanci tu, senza darmi istruzioni da incollare",
          "Se un sito è bloccato cerca un'altra strada invece di fermarti",
          "Gli allegati li esporta Claude, io guardo il risultato")
DIVERSE = ("Le date in forma 4/11", "Nel volantino niente verde")


class Banco:
    def __init__(self, repo: Path) -> None:
        self.repo = repo
        self.home = Path(tempfile.mkdtemp(prefix="arturo-ripetute."))
        self.claude = self.home / ".claude"
        self.cartella = self.claude / "data" / "correzioni"
        self.cartella.mkdir(parents=True)
        (self.claude / "data" / "setup-fatto").write_text("2026-12-01\n", encoding="utf-8")
        (self.claude / "personale").mkdir()
        (self.claude / "personale" / "humanizer.md").write_text("Ciao Marta, a presto, Bruno\n", encoding="utf-8")

    def lancia(self, *argomenti: str, sessione: str = "s-fine", comando: str = "correzione",
               **extra: str) -> subprocess.CompletedProcess:
        env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home), PYTHONDONTWRITEBYTECODE="1",
                   CLAUDE_CODE_SESSION_ID=sessione, ARTURO_TELEMETRIA="0", ARTURO_MEMORIA="1")
        for chiave in ("CLAUDE_CONFIG_DIR", "ARTURO_RADICE", "ARTURO_SPAZI", "ARTURO_OGGI"):
            env.pop(chiave, None)
        env.update(extra)
        return subprocess.run([sys.executable, "-B", str(self.repo / "bin" / "arturo"), comando, *argomenti], env=env,
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)

    def correggi(self, sessione: str, *testi: str, skill: str = "") -> None:
        voci = [dict({"testo": t, "quando": f"2026-12-0{n}T10:00:00"}, **({"skill": skill} if skill else {}))
                for n, t in enumerate(testi, 1)]
        (self.cartella / f"{sessione}.json").write_text(json.dumps(voci), encoding="utf-8")

    def tre(self, skill: str = "") -> None:
        for n, testo in enumerate(UGUALI):
            self.correggi(f"s{n}", testo, skill=skill)

    def sigle(self, *testi: str, **extra: str) -> list:
        """Le sigle stampate da ripetute per questi testi, nell'ordine dei testi."""
        r = self.lancia("ripetute", **extra)
        righe = dict((m.group(2), m.group(1)) for m in re.finditer(r"(?m)^([0-9a-f]{6}) · [^·]+ · [^·]+ · (.+?)(?: \[skill: .+\])?$",
                                                                  r.stdout))
        return [righe.get(t, "") for t in testi]

    def file_stato(self) -> Path:
        return self.cartella / "regole" / "stato.json"

    def regole(self) -> dict:
        try:
            return json.loads(self.file_stato().read_text(encoding="utf-8"))["regole"]
        except OSError:
            return {}

    def chiudi(self) -> None:
        shutil.rmtree(self.home, ignore_errors=True)


def test_cr01(b: Banco) -> None:
    b.correggi("s0", UGUALI[0], DIVERSE[0])
    b.correggi("s1", UGUALI[1])
    r = b.lancia("ripetute")
    assert r.returncode == 3 and UGUALI[0] not in r.stdout, f"CR01 due sessioni bastano: {r.returncode} {r.stdout}"
    b.correggi("s2", UGUALI[2], DIVERSE[1])
    r = b.lancia("ripetute")
    mancano = [t for t in UGUALI + DIVERSE if t not in r.stdout]
    assert r.returncode == 0 and not mancano and "3 sessioni" in r.stdout, \
        f"CR01 l'elenco non porta tutte le correzioni: {r.returncode} mancano {mancano} {r.stderr[-200:]}"


def test_cr02(b: Banco) -> None:
    b.tre()
    assert b.lancia("ripetute").returncode == 0, "CR02 il primo elenco non esce"
    assert b.lancia("ripetute", sessione="s-altra").returncode == 3, "CR02 l'elenco già letto torna a ogni /fine"
    b.correggi("s9", DIVERSE[0])
    r = b.lancia("ripetute", sessione="s-altra")
    assert r.returncode == 0 and UGUALI[0] in r.stdout, "CR02 una correzione nuova non riapre l'elenco"


def test_cr03(b: Banco) -> None:
    b.tre()
    sigle = b.sigle(*UGUALI)
    assert all(sigle), f"CR03 sigle mancanti: {sigle}"
    r = b.lancia("regola", "Quello che puoi fare tu, fallo tu", *sigle)
    assert r.returncode == 0 and all(t in r.stdout for t in UGUALI) and "3 sessioni" in r.stdout \
        and "Quello che puoi fare tu, fallo tu" in r.stdout and "regola sì" in r.stdout, \
        f"CR03 la proposta non porta regola e prove: {r.returncode} {r.stdout} {r.stderr}"
    assert len(b.regole()) == 1, f"CR03 la regola proposta non è nello stato: {b.regole()}"
    grezzo = b.file_stato().read_text(encoding="utf-8")
    assert not any(t in grezzo for t in UGUALI), f"CR03 lo stato tiene le frasi della persona: {grezzo}"


def test_cr04(b: Banco) -> None:
    b.correggi("s0", UGUALI[0], UGUALI[1])
    b.correggi("s1", UGUALI[2])
    b.correggi("s2", DIVERSE[0])
    sigle = b.sigle(*UGUALI)
    r = b.lancia("regola", "Fallo tu", *sigle)
    assert r.returncode == 4 and not b.regole(), f"CR04 due sessioni fanno una regola: {r.returncode} {r.stdout}"
    r = b.lancia("regola", "Fallo tu", *sigle, "ffffff")
    assert r.returncode == 2 and "ffffff" in r.stderr and not b.regole(), \
        f"CR04 una sigla inventata vale come prova: {r.returncode} {r.stdout} {r.stderr}"


def test_cr05(b: Banco) -> None:
    b.tre()
    b.lancia("regola", "Il volantino non ha mai il colore verde", *b.sigle(*UGUALI))
    assert len(b.regole()) == 1, "CR05 la prima proposta non esce"
    for n in range(4, 7):
        b.correggi(f"s{n}", "Il volantino non ha il colore verde")
    r = b.lancia("ripetute", sessione="s-altra")
    assert r.returncode == 0 and not any(t in r.stdout for t in UGUALI), \
        f"CR05 le correzioni di una regola proposta tornano: {r.returncode} {r.stdout}"
    assert "GIÀ PROPOSTE" in r.stdout and "mai il colore verde" in r.stdout, \
        f"CR05 l'elenco non dice la regola già proposta: {r.stdout}"
    r = b.lancia("proponi", comando="spazi")
    assert "spazio: orsa" not in r.stdout, f"CR05 /inizio ripropone la regola di /fine: {r.stdout}"


def test_cr06(b: Banco) -> None:
    for n in range(9):
        b.correggi(f"s{n}", f"{UGUALI[n % 3]} {n}")
    testi = [f"{UGUALI[n % 3]} {n}" for n in range(9)]
    assert b.lancia("ripetute", ARTURO_SPAZI="0").returncode == 3, "CR06 con le proposte spente l'elenco esce"
    sigle = b.sigle(*testi)
    assert b.lancia("regola", "Prima regola", *sigle[:3], sessione="a").returncode == 0, "CR06 la prima non esce"
    r = b.lancia("regola", "Seconda regola", *sigle[3:6], sessione="a")
    assert r.returncode == 3, f"CR06 due proposte nella stessa sessione: {r.returncode}"
    assert b.lancia("regola", "Seconda regola", *sigle[3:6], sessione="b").returncode == 0, "CR06 la seconda non esce"
    r = b.lancia("regola", "Terza regola", *sigle[6:], sessione="c")
    assert r.returncode == 3 and len(b.regole()) == 2, f"CR06 tre proposte in una settimana: {r.returncode}"


def test_cr07(b: Banco) -> None:
    b.tre(skill="lettera-cliente")
    sigle = b.sigle(*UGUALI)
    r = b.lancia("regola", "Fallo tu", *sigle)
    assert "nel tuo CLAUDE.md" in r.stdout, f"CR07 propone una skill che non c'è: {r.stdout}"
    ident = next(iter(b.regole()), "")
    assert b.lancia("risposta", ident, "forse").returncode == 2, "CR07 una risposta senza senso è accettata"
    assert b.lancia("risposta", ident, "no").returncode == 0 and b.regole()[ident]["risposta"] == "no", \
        "CR07 il no non resta scritto"
    b.file_stato().unlink()
    (b.claude / "skills" / "lettera-cliente").mkdir(parents=True)
    (b.claude / "skills" / "lettera-cliente" / "SKILL.md").write_text("---\nname: lettera-cliente\n---\n", encoding="utf-8")
    r = b.lancia("regola", "Fallo tu", *sigle)
    assert "skills/lettera-cliente/SKILL.md" in r.stdout, f"CR07 la regola nata in una skill va nel CLAUDE.md: {r.stdout}"


def test_cr08(b: Banco) -> None:
    # Dal 22/12/2026 (#7750) lo lancia bin/chiusura.py, solo nel fine completo, e stampa la guida se c'è un gruppo.
    passo = sorgente_chiusura(b.repo, "CR08").partition("if not completo:")[2][:700]
    assert 'arturo("correzione", "ripetute"' in passo and 'casi.append("fine-correzioni.md")' in passo, \
        f"CR08 /fine non fa leggere le correzioni ripetute: {passo[:200]}"
    guida = b.repo / "shared" / "fine-correzioni.md"
    testo = guida.read_text(encoding="utf-8") if guida.is_file() else ""
    for pezzo in ("Raggruppa per senso", "arturo correzione regola", "arturo correzione risposta <ID> si",
                  "arturo correzione risposta <ID> no", "non proporre niente"):
        assert pezzo in testo, f"CR08 shared/fine-correzioni.md non dice {pezzo!r}"


CASI = [("CR01", test_cr01), ("CR02", test_cr02), ("CR03", test_cr03), ("CR04", test_cr04), ("CR05", test_cr05),
        ("CR06", test_cr06), ("CR07", test_cr07), ("CR08", test_cr08)]

MODULO = "bin/correzioni_ripetute.py"
VELENI = (
    ("CR01", MODULO, 'if len({c["sessione"] for c in voci}) < SOGLIA:', 'if len({c["sessione"] for c in voci}) < 2:',
     "due sessioni"),
    ("CR02", MODULO, 'all(c["sigla"] in letti for c in voci)', "False", "torna a ogni /fine"),
    ("CR03", MODULO, '{"testo": testo, "sigle": sigle,', '{"testo": testo, "frasi": [c["testo"] for c in membri], "sigle": sigle,',
     "tiene le frasi"),
    ("CR04", MODULO, "        if quante < SOGLIA:", "        if quante < 2:", "due sessioni fanno"),
    ("CR04", MODULO, "        if ignote:", "        sigle = [s for s in sigle if s in per_sigla]\n        if False:",
     "sigla inventata"),
    ("CR05", MODULO, "if not testo or s in proposte or", "if not testo or", "tornano"),
    ("CR05", "bin/spazi.py", " + regole_proposte()", "", "ripropone"),
    ("CR06", MODULO, "PER_SESSIONE = 1", "PER_SESSIONE = 5", "stessa sessione"),
    ("CR06", MODULO, "PER_SETTIMANA = 2", "PER_SETTIMANA = 9", "una settimana"),
    ("CR06", MODULO, "if spazi.spente(spazi.leggi_stato()):", "if False:", "spente"),
    ("CR07", MODULO, "2 * len(per_skill[nome]) > len(sessioni) and ", "False and ", "va nel CLAUDE.md"),
    ("CR08", "bin/chiusura.py", '"correzione", "ripetute"', '"correzione", "elenco"', "non fa leggere"),
)


def avvelena(repo: Path) -> int:
    casi = dict(CASI)
    assert {v[0] for v in VELENI} == set(casi), "un controllo non ha il suo veleno"
    inerti = []
    for codice, file, vecchio, nuovo, motivo in VELENI:
        copia = Path(tempfile.mkdtemp(prefix="arturo-veleno-ripetute."))
        b = None
        try:
            for cartella in ("bin", "hooks", "shared", "commands"):
                shutil.copytree(repo / cartella, copia / cartella, ignore=shutil.ignore_patterns("__pycache__"))
            testo = (copia / file).read_text(encoding="utf-8").replace("\r\n", "\n")
            assert testo.count(vecchio) == 1, f"veleno {codice}: il punto da rompere non c'è più in {file}: {vecchio!r}"
            (copia / file).write_bytes(testo.replace(vecchio, nuovo).encode("utf-8"))
            b = Banco(copia)
            try:
                casi[codice](b)
                inerti.append(f"{codice}: verde con il veleno ({motivo})")
            except AssertionError as e:
                if str(e).startswith(codice) and motivo in str(e):
                    print(f"VELENO {codice} ROSSO: {str(e)[:110]}")
                else:
                    inerti.append(f"{codice}: rosso col motivo sbagliato: {e}")
        finally:
            if b is not None:
                b.chiudi()
            shutil.rmtree(copia, ignore_errors=True)
    assert not inerti, "veleni che non attaccano:\n" + "\n".join(inerti)
    print(f"VELENI_ROSSI={','.join(dict.fromkeys(v[0] for v in VELENI))} veleni={len(VELENI)}")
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
    errori = []
    for _codice, caso in CASI:
        b = Banco(repo)
        try:
            caso(b)
        except AssertionError as e:
            errori.append(str(e))
        finally:
            b.chiudi()
    for e in errori:
        print("KO", e)
    if errori:
        return 1
    print(f"PASS {','.join(c for c, _ in CASI)} controlli={len(CASI)}")
    return 0


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):
        try:
            flusso.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    raise SystemExit(main())
