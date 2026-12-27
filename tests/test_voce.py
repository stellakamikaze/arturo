#!/usr/bin/env python3
"""VC01-VC12: `arturo voce`, le correzioni ai testi della persona e le regole che ne nascono (26/12/2026, #7701).

Se due correzioni dicono la stessa cosa lo giudica Claude, e qui non si prova. Le persone e i testi sono inventati.

VC01 segna legge da stdin, anche virgolette e più righe, scrive solo in data/voce e non tocca il file della voce; la
     cartella ha un .gitignore; un comando ripetuto subito non aggiunge niente, la stessa correzione un altro giorno sì.
VC02 segna rifiuta (exit 2, niente scritto): testo fra gli argomenti, un campo che manca, prima e dopo uguali o diversi
     solo in una cifra, un testo intero, un tipo sconosciuto.
VC03 leggi stampa solo quel tipo, dalla più recente, con un tetto, e dice "situazioni simili"; oltre 90 giorni una
     correzione non esce e la prossima segna la toglie dal disco. Una riga rotta non ferma niente e resta.
VC04 regola vuole tre correzioni di quel tipo, o di almeno due tipi per "tutti"; la proposta non cambia il file, e lo
     stato non tiene le frasi della persona.
VC05 il sì scrive la regola nella parte giusta e lascia identico il resto, i ritorni a capo di Windows e i testi della
     persona compresi; prima salva una copia. Se il file o una parte mancano, li crea nell'ordine del modello.
VC06 il no non cambia il file, e la stessa proposta o le stesse prove non tornano; una regola già scritta sullo stesso
     argomento esce accanto alla proposta.
VC07 il ciclo intero: tre correzioni, la regola, il sì, la correzione dopo, il ritorno, la riscrittura, e togli che
     riporta il file com'era. Una correzione di prima del sì non prova che la regola non funziona.
VC08 una riga cambiata a mano dalla persona non si tocca.
VC09 misura tiene solo i numeri; stato confronta gli ultimi cinque testi coi cinque prima e segnala il tetto.
VC10 dimentica cancella correzioni e misure e lascia il file della voce; una regola accettata si toglie ancora.
VC11 niente rete e niente telemetria: nessun modulo di rete fra gli import, nessun file fuori dalle tre cartelle.
VC12 i testi portano al comando: humanizer lo legge prima di scrivere, voce-cresce.md e le guide nominano comandi veri.

Con --avvelena ogni controllo riceve una copia rotta nel punto che sorveglia e deve fallire col motivo atteso.
"""
from __future__ import annotations

import argparse
import ast
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SALUTI = (("a un fornitore", "Resto in attesa di un cortese riscontro.", "Fammi sapere."),
          ("a una collega", "Attendo un tuo gentile riscontro.", "Dimmi tu."),
          ("a un cliente", "In attesa di riscontro, porgo cordiali saluti.", "Mi dica lei quando le va bene."))
REGOLA = 'Chiudi con una domanda semplice, mai "riscontro".'
VOCE = """# La mia voce

## I miei testi

### Email
(a un fornitore)
Ciao Bruno, mi mandi il preventivo?

## Le mie regole

- Virgolette: dritte.
- Niente saluti cordiali: chiudo col nome.

## Per tipo di testo

### Email
- Apro con "Ciao" e il nome.

### Post
- Niente emoji.

## Le mie correzioni

- (email) Prima: "Gentile" — Dopo: "Ciao"
"""


class Banco:
    def __init__(self, repo: Path) -> None:
        self.repo = repo
        self.home = Path(tempfile.mkdtemp(prefix="arturo-voce."))
        self.claude = self.home / ".claude"
        self.claude.mkdir()
        self.dati = self.claude / "data" / "voce"
        self.file = self.claude / "personale" / "humanizer.md"

    def lancia(self, *argomenti: str, testo: str = "") -> subprocess.CompletedProcess:
        env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home), PYTHONDONTWRITEBYTECODE="1")
        for chiave in ("CLAUDE_CONFIG_DIR", "ARTURO_RADICE", "VERSIONI_DIR"):
            env.pop(chiave, None)
        r = subprocess.run([sys.executable, "-B", str(self.repo / "bin" / "arturo"), "voce", *argomenti], env=env,
                           input=testo.encode("utf-8"), capture_output=True, timeout=60)
        return subprocess.CompletedProcess(r.args, r.returncode, r.stdout.decode("utf-8", "replace").replace("\r\n", "\n"),
                                           r.stderr.decode("utf-8", "replace").replace("\r\n", "\n"))

    def segna(self, tipo: str, situazione: str, prima: str, dopo: str) -> str:
        """Segna e restituisce la sigla."""
        r = self.lancia("segna", tipo, testo=f"Situazione: {situazione}\nPrima: {prima}\nDopo: {dopo}\n")
        assert r.returncode == 0, f"segna fallisce: {r.stderr}"
        return r.stdout[:6]

    def tre(self, tipo: str = "email") -> list:
        return [self.segna(tipo, *s) for s in SALUTI]

    def correzioni(self) -> list:
        f = self.dati / "correzioni.jsonl"
        return [json.loads(r) for r in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []

    def invecchia(self, sigla: str, giorni: int) -> None:
        voci = self.correzioni()
        for v in voci:
            if v["id"] == sigla:
                v["quando"] = (dt.datetime.now() - dt.timedelta(days=giorni)).isoformat()
        (self.dati / "correzioni.jsonl").write_text("".join(json.dumps(v) + "\n" for v in voci), encoding="utf-8")

    def scrivi_voce(self, testo: str = VOCE) -> None:
        self.file.parent.mkdir(exist_ok=True)
        self.file.write_bytes(testo.encode("utf-8"))

    def voce(self) -> str:
        return self.file.read_bytes().decode("utf-8") if self.file.exists() else ""

    def stato(self) -> str:
        f = self.dati / "stato.json"
        return f.read_text(encoding="utf-8") if f.exists() else ""

    def proponi(self, tipo: str = "email", testo: str = REGOLA, sigle: tuple = ()) -> str:
        """Propone la regola e restituisce il suo ID."""
        r = self.lancia("regola", tipo, testo, *(sigle or self.tre(tipo)))
        assert r.returncode == 0, f"regola fallisce ({r.returncode}): {r.stdout}{r.stderr}"
        return r.stdout.split()[1].strip(",")

    def chiudi(self) -> None:
        shutil.rmtree(self.home, ignore_errors=True)


def vc01(b: Banco) -> None:
    b.scrivi_voce()
    r = b.lancia("segna", "email", testo='Situazione: a un collega\nPrima: L\'ho "visto"\ne letto: $(ls)\nDopo: Visto.\n')
    assert r.returncode == 0, f"VC01 segna fallisce: {r.stderr}"
    (c,) = b.correzioni()
    assert (c["tipo"], c["situazione"], c["prima"], c["dopo"]) == ("email", "a un collega", 'L\'ho "visto"\ne letto: $(ls)', "Visto."), \
        f"VC01 la correzione arriva cambiata: {c}"
    assert b.voce() == VOCE, "VC01 segna tocca il file della voce"
    assert (b.dati / ".gitignore").read_text(encoding="utf-8").splitlines()[-1] == "*", "VC01 data/voce entra in git"
    prima = b.segna("email", *SALUTI[0])
    r = b.lancia("segna", "email", testo=f"Prima: {SALUTI[0][1]}\nDopo: {SALUTI[0][2]}\n")
    assert "già segnata" in r.stdout and len(b.correzioni()) == 2, "VC01 un comando ripetuto conta due volte"
    b.invecchia(prima, 1)
    assert b.segna("email", *SALUTI[0]) != prima and len(b.correzioni()) == 3, "VC01 la stessa correzione un altro giorno non conta"


def vc02(b: Banco) -> None:
    casi = ((("email", "Prima: a Dopo: b"), "Prima: a\nDopo: b", "fra gli argomenti"), (("email",), "Prima: a\n", "Dopo"),
            (("email",), "Prima: Ciao  a tutti\nDopo: Ciao a tutti", "uguali"),
            (("email",), "Prima: Ci vediamo il 5\nDopo: Ci vediamo il 12", "cifra"),
            (("email",), "Prima: a\nDopo: " + "b" * 1001, "frase cambiata"), (("lettera",), "Prima: a\nDopo: b", "tipo"))
    for argomenti, testo, motivo in casi:
        r = b.lancia("segna", *argomenti, testo=testo)
        assert r.returncode == 2 and motivo in r.stderr, f"VC02 passa un caso da rifiutare ({motivo}): {r.stdout}{r.stderr}"
    assert not b.correzioni(), "VC02 un rifiuto scrive lo stesso"


def vc03(b: Banco) -> None:
    prima, seconda, terza = b.tre()
    b.segna("post", "", "Scopri di più!", "Il resto è sul sito.")
    r = b.lancia("leggi", "email")
    assert [x for x in re.findall(r"(?m)^([0-9a-f]{6}) ", r.stdout)] == [terza, seconda, prima], f"VC03 ordine o tipo: {r.stdout}"
    assert "situazioni simili" in r.stdout and "Scopri" not in r.stdout, f"VC03 esce un altro tipo: {r.stdout}"
    b.invecchia(prima, 91)
    with open(b.dati / "correzioni.jsonl", "a", encoding="utf-8") as f:
        f.write("{rotta\n")
    assert prima not in b.lancia("leggi", "email").stdout, "VC03 esce una correzione di 91 giorni"
    b.segna("email", "", "Porgo distinti saluti", "A presto")
    disco = (b.dati / "correzioni.jsonl").read_text(encoding="utf-8")
    assert prima not in disco and "{rotta" in disco, "VC03 la scaduta resta sul disco, o la riga rotta sparisce"
    for n in range(8):
        b.segna("documento", "", f"lungo {'a' * n} " + "x " * 450, f"corto {'b' * n}")
    r = b.lancia("leggi", "documento")
    assert "più vecchie)" in r.stdout and len(r.stdout) < 6000, f"VC03 leggi non ha un tetto: {len(r.stdout)}"


def vc04(b: Banco) -> None:
    b.scrivi_voce()
    sigle = b.tre()
    post = b.segna("post", "", "Resto a disposizione", "Scrivetemi")
    for argomenti, codice in ((("email", REGOLA, *sigle[:2]), 4), (("email", REGOLA, *sigle[:2], sigle[0]), 4),
                              (("email", REGOLA, *sigle[:2], post), 2), (("tutti", REGOLA, *sigle), 4),
                              (("email", REGOLA, *sigle[:2], "abcdef"), 2), (("email", "", *sigle), 2)):
        r = b.lancia("regola", *argomenti)
        assert r.returncode == codice, f"VC04 {argomenti} esce {r.returncode}, atteso {codice}: {r.stdout}{r.stderr}"
    r = b.lancia("regola", "email", REGOLA, *sigle)
    assert r.returncode == 0 and all(s[1] in r.stdout for s in SALUTI), f"VC04 la proposta non mostra le prove: {r.stdout}{r.stderr}"
    assert b.lancia("regola", "tutti", REGOLA, *sigle[:2], post).returncode == 0, "VC04 una regola da due tipi non passa"
    assert b.voce() == VOCE, "VC04 la proposta cambia il file della voce"
    assert "cortese riscontro" not in b.stato(), "VC04 lo stato tiene le frasi della persona"


def vc05(b: Banco) -> None:
    b.scrivi_voce(VOCE.replace("\n", "\r\n"))
    ident = b.proponi()
    r = b.lancia("risposta", ident, "si")
    assert r.returncode == 0, f"VC05 il sì fallisce: {r.stderr}"
    atteso = VOCE.replace('- Apro con "Ciao" e il nome.\n', f'- Apro con "Ciao" e il nome.\n- {REGOLA}\n').replace("\n", "\r\n")
    assert b.voce() == atteso, f"VC05 la regola sta nella parte sbagliata, o il resto è cambiato: {b.voce()!r}"
    copie = [p.read_bytes().decode("utf-8") for p in (b.claude / "data" / "versioni").glob("humanizer.md-*/*.md")]
    assert copie == [VOCE.replace("\n", "\r\n")], f"VC05 manca la copia di prima: {len(copie)}"
    for iniziale, tipo, titoli in (("", "email", ["## Le mie regole", "## Per tipo di testo", "### Email"]),
                                   ("## Le mie correzioni\n\n- (post) x\n", "cv", ["## Per tipo di testo", "### CV e lettere", "## Le mie correzioni"]),
                                   ("# La mia voce\n\n## Per tipo di testo\n### Post\n- x\n", "documento",
                                    ["## Per tipo di testo", "### Post", "### Documenti"])):
        c = Banco(b.repo)
        try:
            if iniziale:
                c.scrivi_voce(iniziale)
            c.lancia("risposta", c.proponi(tipo), "si")
            righe = c.voce().splitlines()
            assert [r for r in righe if r.startswith("##")] == titoli, f"VC05 titoli fuori posto: {righe}"
            assert righe[righe.index(titoli[-1] if tipo != "cv" else titoli[1]) + 1] == f"- {REGOLA}", f"VC05 regola fuori posto: {righe}"
            assert all(r in righe for r in iniziale.splitlines()), f"VC05 persa una riga della persona: {righe}"
            assert c.voce().endswith("\n") and "\n\n\n" not in c.voce(), f"VC05 righe vuote: {c.voce()!r}"
        finally:
            c.chiudi()


def vc06(b: Banco) -> None:
    b.scrivi_voce()
    sigle = b.tre()
    r = b.lancia("regola", "email", "Chiudi con un saluto, mai con riscontro.", *sigle)
    assert "Niente saluti cordiali" in r.stdout and "Niente emoji" not in r.stdout, f"VC06 la regola vicina non esce: {r.stdout}"
    ident = r.stdout.split()[1].strip(",")
    assert b.lancia("risposta", ident, "forse").returncode == 2, "VC06 una risposta che non è sì o no passa"
    assert b.lancia("risposta", ident, "no").returncode == 0 and b.voce() == VOCE, "VC06 il no cambia il file"
    assert b.lancia("regola", "email", "Chiudi con un saluto, mai con riscontro.", *sigle).returncode == 3, "VC06 la proposta rifiutata torna"
    assert b.lancia("regola", "email", "Mai la parola riscontro.", *sigle).returncode == 2, "VC06 le prove di un no tornano con altre parole"
    assert b.lancia("risposta", ident, "si").returncode == 2, "VC06 un no diventa un sì"


def vc07(b: Banco) -> None:
    b.scrivi_voce()
    di_prima = b.segna("email", "", "Con osservanza", "A presto")
    ident = b.proponi()
    b.lancia("risposta", ident, "sì")
    assert f"- {REGOLA}\n" in b.voce(), "VC07 la regola non entra nel file"
    assert SALUTI[0][1] not in b.lancia("leggi", "email").stdout, "VC07 leggi ripete le correzioni che la regola dice già"
    r = b.lancia("segna", "email", testo="Situazione: a un ente\nPrima: In attesa di Vostro riscontro\nDopo: Quando mi rispondete?\n")
    dopo = r.stdout[:6]
    assert ident in r.stdout and REGOLA in r.stdout, f"VC07 segna non mostra la regola che vale lì: {r.stdout}"
    assert b.lancia("torna", ident, di_prima).returncode == 4, "VC07 una correzione di prima del sì fa da prova"
    r = b.lancia("torna", ident, dopo)
    assert r.returncode == 0 and "Quando mi rispondete?" in r.stdout, f"VC07 il ritorno non mostra la prova: {r.stdout}{r.stderr}"
    assert "DA SISTEMARE" in b.lancia("stato").stdout, "VC07 stato non dice che la regola non funziona"
    nuova = "Chiudi con una domanda che finisce col punto interrogativo."
    assert b.lancia("cambia", ident, nuova).returncode == 0, "VC07 cambia fallisce"
    assert f"- {nuova}\n" in b.voce() and REGOLA not in b.voce(), "VC07 la regola non è riscritta"
    assert "DA SISTEMARE" not in b.lancia("stato").stdout, "VC07 la regola riscritta resta da sistemare"
    assert b.lancia("togli", ident).returncode == 0 and b.voce() == VOCE, f"VC07 togli non riporta il file com'era: {b.voce()}"
    assert b.lancia("cambia", ident, "x").returncode == 2, "VC07 una regola tolta si cambia ancora"


def vc08(b: Banco) -> None:
    ident = b.proponi()
    b.lancia("risposta", ident, "si")
    a_mano = b.voce().replace(REGOLA, "Chiudo come mi pare.")
    b.scrivi_voce(a_mano)
    assert b.lancia("cambia", ident, "Altro.").returncode == 2 and b.voce() == a_mano, "VC08 cambia tocca una riga della persona"
    assert "l'ha cambiata la persona" in b.lancia("stato").stdout, "VC08 stato non vede la riga cambiata a mano"
    r = b.lancia("togli", ident)
    assert r.returncode == 0 and b.voce() == a_mano, "VC08 togli tocca una riga della persona"


def vc09(b: Banco) -> None:
    bozza, tenuto = b.home / "bozza.txt", b.home / "tenuto.txt"
    bozza.write_text("Ciao Marta. Ti scrivo per il corso. Resto in attesa.\n", encoding="utf-8")
    tenuto.write_text("Ciao Marta. Ti scrivo per il corso. Dimmi tu.\n", encoding="utf-8")
    r = b.lancia("misura", "email", str(bozza), str(tenuto))
    assert "1 frasi cambiate su 3" in r.stdout, f"VC09 il conto è sbagliato: {r.stdout}{r.stderr}"
    assert "Marta" not in b.stato(), "VC09 lo stato tiene il testo misurato"
    for _ in range(5):
        b.lancia("misura", "email", str(tenuto), str(tenuto))
    assert "email: 0% di frasi cambiate negli ultimi 5 testi, 33% nei 1 prima" in b.lancia("stato").stdout, \
        f"VC09 il confronto è sbagliato: {b.lancia('stato').stdout}"
    dati = json.loads(b.stato())
    dati["regole"] = {f"{n:06x}": {"tipo": "tutti", "testo": f"Regola {n}", "sigle": [], "risposta": "sì", "dal": "2026-12-01"}
                      for n in range(21)}
    (b.dati / "stato.json").write_text(json.dumps(dati), encoding="utf-8")
    assert "il tetto è 20" in b.lancia("stato").stdout, "VC09 stato non segnala il tetto"


def vc10(b: Banco) -> None:
    ident = b.proponi()
    b.lancia("risposta", ident, "si")
    voce = b.voce()
    r = b.lancia("dimentica")
    assert r.returncode == 0 and not b.correzioni(), f"VC10 dimentica lascia le correzioni: {r.stderr}"
    assert b.voce() == voce, "VC10 dimentica tocca il file della voce"
    assert b.lancia("togli", ident).returncode == 0 and REGOLA not in b.voce(), "VC10 la regola non si toglie più"


RETE = {"socket", "urllib", "http", "requests", "ssl", "ftplib", "smtplib", "asyncio", "telemetria", "subprocess"}


def vc11(b: Banco) -> None:
    nomi = set()
    for nodo in ast.walk(ast.parse((b.repo / "bin" / "voce.py").read_text(encoding="utf-8"))):
        if isinstance(nodo, ast.Import):
            nomi |= {a.name.split(".")[0] for a in nodo.names}
        elif isinstance(nodo, ast.ImportFrom):
            nomi.add((nodo.module or "").split(".")[0])
    assert not nomi & RETE, f"VC11 voce.py importa {nomi & RETE}"
    b.lancia("risposta", b.proponi(), "si")
    b.lancia("leggi", "email")
    fuori = {p.relative_to(b.claude).as_posix() for p in b.claude.rglob("*") if p.is_file()}
    fuori = {f for f in fuori if not f.startswith(("data/voce/", "data/versioni/", "personale/humanizer.md"))}
    assert not fuori, f"VC11 il ciclo scrive altrove: {fuori}"


def vc12(b: Banco) -> None:
    def testo(f: str) -> str:
        return (b.repo / f).read_text(encoding="utf-8")
    assert "arturo voce leggi TIPO" in testo("skills/humanizer/SKILL.md"), "VC12 humanizer non rilegge le correzioni"
    assert "arturo voce stato" in testo("skills/revisione/SKILL.md"), "VC12 /revisione non guarda le regole della voce"
    assert "\ndata/voce/\n" in testo(".gitignore"), "VC12 data/voce/ non è in .gitignore"
    veri = set(re.findall(r'"(\w+)": \w+', re.search(r"VERBI = \{(.+?)\}", testo("bin/voce.py"), re.S).group(1)))
    for f in ("skills/humanizer/references/voce-cresce.md", "skills/humanizer/SKILL.md", "skills/revisione/SKILL.md",
              "commands/voce.md", "docs/riferimento.md", "docs/privacy.md"):
        detti = set(re.findall(r"arturo voce ([a-z]+)", testo(f)))
        assert detti <= veri, f"VC12 {f} nomina comandi che non ci sono: {detti - veri}"
    assert {"segna", "regola", "risposta", "torna"} <= set(re.findall(r"arturo voce ([a-z]+)", testo("skills/humanizer/references/voce-cresce.md"))), \
        "VC12 voce-cresce.md non dice come si chiude il ciclo"


CASI = [(f"VC{n:02d}", globals()[f"vc{n:02d}"]) for n in range(1, 13)]
M = "bin/voce.py"
VELENI = (
    ("VC01", M, 'c["quando"] >= poco_fa:', 'False:', "conta due volte"),
    ("VC01", M, "ora = m.group(1).lower()\n", "ora = ''\n", ""),
    ("VC02", M, "if nudo(prima) == nudo(dopo):", "if False:", "cifra"),
    ("VC02", M, "if len(argomenti) > 1:", "if False:", "argomenti"),
    ("VC03", M, 'if c["tipo"] == tipo and c["id"] not in dette]', 'if c["id"] not in dette]', "tipo"),
    ("VC03", M, "        togli_scadute()\n", "", "resta sul disco"),
    ("VC03", M, "if not c or c[", "if c and c[", "sparisce"),
    ("VC04", M, "if len(membri) < SOGLIA:", "if len(membri) < 2:", "atteso 4"),
    ("VC04", M, 'if tipo == "tutti" and len(', 'if False and len(', "atteso 4"),
    ("VC04", M, '"sigle": [c["id"] for c in membri], "risposta": None,\n', '"sigle": [c["id"] for c in membri], "risposta": None, "frasi": [c["prima"] for c in membri],\n', "tiene le frasi"),
    ("VC05", M, 'capo = "\\r\\n" if "\\r\\n" in testo else "\\n"\n    righe = testo.replace("\\r\\n", "\\n").split("\\n") if', 'capo = "\\n"\n    righe = testo.replace("\\r\\n", "\\n").split("\\n") if', "il resto è cambiato"),
    ("VC05", M, "else parte(righe, f\"### {TIPI[tipo]}\", da, a)", "else parte(righe, f\"### {TIPI[tipo]}\")", "parte sbagliata"),
    ("VC05", M, "versioni.salva(f, nota)", "versioni.storia(versioni.cartella(f))", ""),
    ("VC06", M, 'if di_prima.get("risposta") == "no" or di_prima.get("tolta"):', "if False:", "rifiutata"),
    ("VC06", M, "    if gia:\n", "    if False:\n", "altre parole"),
    ("VC07", M, 'if c["quando"] <= str(r.get("dal") or "")]', "if False]", "di prima del sì"),
    ("VC07", M, "chiudi_ritorni(r, \"cambiata\")", "None", "da sistemare"),
    ("VC08", M, 'if righe[i].strip() == f"- {regola}":', 'if righe[i].startswith("- "):', "tocca una riga"),
    ("VC09", M, "cambiate += max(i2 - i1, j2 - j1)", "cambiate += i2 - i1 + j2 - j1", "conto"),
    ("VC09", M, "if len(valide) > TETTO:", "if False:", "tetto"),
    ("VC10", M, "for i, r in stato[\"regole\"].items() if vale(r)}, \"misure\": []}", "for i, r in stato[\"regole\"].items() if False}, \"misure\": []}", "non si toglie"),
    ("VC11", M, "import difflib\n", "import difflib\nimport urllib.request\n", "importa"),
    ("VC12", "skills/humanizer/SKILL.md", "arturo voce leggi TIPO", "arturo voce", "non rilegge"),
    ("VC12", "skills/humanizer/references/voce-cresce.md", "arturo voce togli ID", "arturo voce cancella ID", "non ci sono"),
)


def prova(codice: str, caso, repo: Path) -> str:
    """Il motivo del rosso, o "" se è verde."""
    b = Banco(repo)
    try:
        caso(b)
        return ""
    except AssertionError as e:
        return str(e) if str(e).startswith(codice) else f"{codice} {e}"
    except (OSError, ValueError, IndexError) as e:
        return f"{codice} errore: {e!r}"
    finally:
        b.chiudi()


def avvelena(repo: Path) -> int:
    casi, inerti = dict(CASI), []
    assert {v[0] for v in VELENI} == set(casi), "un controllo non ha il suo veleno"
    for codice, file, vecchio, nuovo, motivo in VELENI:
        copia = Path(tempfile.mkdtemp(prefix="arturo-veleno-voce."))
        try:
            for c in ("bin", "hooks", "commands", "docs"):
                shutil.copytree(repo / c, copia / c, ignore=shutil.ignore_patterns("__pycache__"))
            for c in ("humanizer", "revisione"):
                shutil.copytree(repo / "skills" / c, copia / "skills" / c)
            shutil.copy2(repo / ".gitignore", copia / ".gitignore")
            testo = (copia / file).read_bytes().decode("utf-8").replace("\r\n", "\n")
            assert testo.count(vecchio) >= 1, f"veleno {codice}: il punto da rompere non c'è più in {file}: {vecchio!r}"
            (copia / file).write_bytes(testo.replace(vecchio, nuovo).encode("utf-8"))
            esito = prova(codice, casi[codice], copia)
            if esito and motivo in esito:
                print(f"VELENO {codice} ROSSO: {esito[:110]}")
            else:
                inerti.append(f"{codice}: {'rosso col motivo sbagliato: ' + esito[:200] if esito else 'verde'} con {nuovo[:60]!r}")
        finally:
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
    with ThreadPoolExecutor(4) as gruppo:   # ogni caso ha la sua casa finta
        errori = [e for e in gruppo.map(lambda x: prova(x[0], x[1], repo), CASI) if e]
    if args.baseline_ref:   # la controprova: senza bin/voce.py ogni caso è rosso
        verdi = [c for c, _ in CASI if not any(e.startswith(c) for e in errori)]
        assert not verdi, f"baseline non discriminante: verdi {verdi}"
        print(f"BASELINE_DISCRIMINANTE={','.join(c for c, _ in CASI)}")
        return 0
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
