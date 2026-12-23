#!/usr/bin/env python3
"""AV01-AV13: gli avvisi firmati di chi mantiene Arturo (bin/avvisi.py, 21/12/2026, #7712).

Un'email non prova chi l'ha scritta: vale un avviso firmato con la chiave dei rilasci, letto dal repository.
Chiavi e copia del plugin sono quelle di test_fiducia_2026_11_05.py. Il repository è una cartella locale (file://).

AV01 un avviso firmato: verificato, col testo e coi comandi, uscita 0.
AV02 firmato da un'altra chiave: uscita 3, e il suo testo non esce.
AV03 un tag senza firma: uscita 3, e il suo testo non esce.
AV04 un avviso vecchio ripubblicato con un altro numero: uscita 3.
AV05 un numero mai pubblicato, e un repository che non risponde: uscita 1, "non provato".
AV06 un avviso scaduto non vale, anche se la firma è buona.
AV07 un comando fuori elenco, anche firmato: l'avviso è fuori forma e il comando non esce.
AV08 con un allarme acceso, un avviso che combacia per versione e motivo dice RIGUARDA QUESTO ALLARME.
AV09 stesso allarme, altro motivo o altra versione: l'avviso non lo riguarda, i comandi non escono e l'allarme resta.
AV10 leggere un avviso non cambia lo stato dell'allarme.
AV11 l'avvio con un allarme acceso manda ad `arturo avvisi`, e il metodo dice che un'email non basta.
AV12 `firma` rifiuta un numero già usato, un comando fuori elenco, una durata oltre 90 giorni, una chiave d'altri.
AV13 (23/12/2026) venticinque avvisi senza firma coi numeri più alti non nascondono quello vero, e non riempiono l'uscita.

--avvelena rompe una regola alla volta su una copia: ogni veleno deve far rosso il suo caso.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_fiducia_2026_11_05 as fd  # noqa: E402

OGGI = dt.datetime.now(dt.timezone.utc).date()
COMANDO = "claude plugin update arturo@arturo --scope user"
MOTIVO = "Claude Code ha installato 328ad08ad983, non lo sha verificato 9751c9b0a76a"


def avviso(numero: int, **altro) -> dict:
    return {"formato": "arturo-avviso/1", "numero": numero, "data": OGGI.isoformat(),
            "scade": (OGGI + dt.timedelta(days=30)).isoformat(), "titolo": f"Titolo {numero}",
            "testo": f"TESTO-{numero}: perché è un falso allarme.", "comandi": [COMANDO], **altro}


class Lab:
    def __init__(self, repo: Path, tmp: Path) -> None:
        self.repo, self.tmp = repo, tmp
        self.privata, firmatari = fd.chiave(tmp, "rilasci")
        self.altra, _ = fd.chiave(tmp, "altra")
        self.copia = fd.copia_plugin(repo, tmp / "cache", "0.2.43", firmatari, self.privata)
        self.orsa = tmp / "orsa"
        (self.orsa / "arturo").mkdir(parents=True)
        shutil.copy2(str(firmatari), str(self.orsa / "arturo" / "rilasci.allowed_signers"))
        self.origine = tmp / "origine"
        (self.origine / "firme").mkdir(parents=True)
        shutil.copy2(str(firmatari), str(self.origine / "firme" / "rilasci.allowed_signers"))
        fd.git(self.origine, "init", "-q")
        # `firma` crea commit e tag con l'identità della config: sulla CI non ce n'è una.
        fd.git(self.origine, "config", "user.name", "prova")
        fd.git(self.origine, "config", "user.email", "prova@arturo")
        fd.git(self.origine, "commit", "-q", "--allow-empty", "-m", "base")
        self.indirizzo(self.origine.as_uri())

    def indirizzo(self, url: str) -> None:
        catalogo = self.tmp / "catalogo" / ".claude-plugin"
        catalogo.mkdir(parents=True, exist_ok=True)
        (catalogo / "marketplace.json").write_text(json.dumps({"plugins": [
            {"name": "arturo", "source": {"source": "url", "url": url}}]}), encoding="utf-8")
        (self.orsa / "plugins").mkdir(exist_ok=True)
        (self.orsa / "plugins" / "known_marketplaces.json").write_text(
            json.dumps({"arturo": {"installLocation": str(catalogo.parent)}}), encoding="utf-8")

    def arturo(self, *argomenti, script: str = "avvisi.py"):
        return fd.esegui([sys.executable, "-B", self.copia / "bin" / script, *argomenti], env=fd.ambiente(self.orsa))

    def firma(self, dati: dict, chiave: Path = None):
        f = self.tmp / "avviso.json"
        f.write_text(json.dumps(dati, ensure_ascii=False), encoding="utf-8")
        return self.arturo("firma", f, "--chiave", chiave or self.privata, "--repo", self.origine)

    def tag_grezzo(self, tag: str, dati: dict, chiave: Path = None) -> None:
        """Un tag fatto senza `avvisi.py firma`, che lo rifiuterebbe; senza chiave è annotato e non firmato."""
        f = self.tmp / "grezzo.json"
        f.write_text(json.dumps(dati, ensure_ascii=False) + "\n", encoding="utf-8")
        modo = ["-c", "gpg.format=ssh", "-c", f"user.signingkey={chiave}", "tag", "-s"] if chiave else ["tag", "-a"]
        r = fd.git(self.origine, *modo, "-F", f, tag, "HEAD")
        assert r.returncode == 0, f"il banco non crea {tag}: {r.stderr}"

    def file_stato(self) -> Path:
        return self.orsa / "session-env" / "aggiornamento.json"

    def allarme(self, versione: str = "0.2.43", motivo: str = MOTIVO) -> None:
        self.file_stato().parent.mkdir(exist_ok=True)
        adesso = dt.datetime.now().timestamp()
        self.file_stato().write_text(json.dumps({
            "stato": "bloccato", "plugin": True, "compromesso": True, "chiusura": True, "versione": versione,
            "motivo": motivo, "controllato": adesso, "riuscito": adesso}), encoding="utf-8")


def detto(r) -> str:
    return f"rc {r.returncode}, {(r.stdout + r.stderr).strip()[-300:]!r}"


def av01(lab: Lab) -> None:
    firmato = lab.firma(avviso(1))
    assert firmato.returncode == 0 and "FIRMATO, non pubblicato" in firmato.stdout, f"firma: {detto(firmato)}"
    for r in (lab.arturo("1"), lab.arturo()):
        assert r.returncode == 0 and "AVVISO VERIFICATO n. 1" in r.stdout and "TESTO-1: perché è" in r.stdout \
            and COMANDO in r.stdout, detto(r)


def av02(lab: Lab) -> None:
    lab.tag_grezzo("avviso-1", avviso(1), lab.altra)
    for r in (lab.arturo("1"), lab.arturo()):
        assert r.returncode == 3 and "SENZA FIRMA VALIDA" in r.stderr and "TESTO-1" not in r.stdout + r.stderr, detto(r)


def av03(lab: Lab) -> None:
    lab.tag_grezzo("avviso-1", avviso(1))
    r = lab.arturo("1")
    assert r.returncode == 3 and "SENZA FIRMA VALIDA" in r.stderr and "TESTO-1" not in r.stdout + r.stderr, detto(r)


def av04(lab: Lab) -> None:
    lab.firma(avviso(1))
    fd.git(lab.origine, "update-ref", "refs/tags/avviso-2", "refs/tags/avviso-1")
    r = lab.arturo("2")
    assert r.returncode == 3 and "TESTO-1" not in r.stdout, detto(r)


def av05(lab: Lab) -> None:
    lab.firma(avviso(1))
    r = lab.arturo("7")
    assert r.returncode == 1 and "NESSUN AVVISO n. 7" in r.stderr and "provato" in r.stderr, detto(r)
    lab.indirizzo((lab.tmp / "non-esiste").as_uri())
    r = lab.arturo("1")
    assert r.returncode == 1 and "AVVISI NON LETTI" in r.stderr and "non provato" in r.stderr, detto(r)


def av06(lab: Lab) -> None:
    passato = {"data": (OGGI - dt.timedelta(days=40)).isoformat(), "scade": (OGGI - dt.timedelta(days=1)).isoformat()}
    lab.firma(avviso(1, **passato))
    r = lab.arturo("1")
    assert r.returncode == 1 and "NON IN CORSO" in r.stderr and "TESTO-1" not in r.stdout, detto(r)
    r = lab.arturo()
    assert r.returncode == 0 and "Nessun avviso in corso" in r.stdout, detto(r)


def av07(lab: Lab) -> None:
    cattivi = ["echo ciao", COMANDO + "; echo ciao", COMANDO + "\n", "claude plugin install altro@arturo"]
    for n, comando in enumerate(cattivi, 1):
        lab.tag_grezzo(f"avviso-{n}", avviso(n, comandi=[comando]), lab.privata)
        r = lab.arturo(str(n))
        assert r.returncode == 2 and "FUORI FORMA" in r.stderr and not r.stdout.strip(), f"{comando!r}: {detto(r)}"


def av08(lab: Lab) -> None:
    lab.allarme()
    lab.firma(avviso(1, allarme={"versioni": ["0.2.42", "0.2.43"], "motivi": ["sha non verificato", "non lo sha verificato"]}))
    for r in (lab.arturo("1"), lab.arturo()):
        assert r.returncode == 0 and "RIGUARDA QUESTO ALLARME: versione 0.2.43" in r.stdout and COMANDO in r.stdout, detto(r)


def av09(lab: Lab) -> None:
    lab.firma(avviso(1, allarme={"versioni": ["0.2.43"], "motivi": ["non lo sha verificato"]}))
    lab.firma(avviso(2))
    vero = "la firma del MANIFEST non è della chiave dei rilasci di Arturo"
    for versione, motivo in (("0.2.43", vero), ("0.2.45", MOTIVO)):
        lab.allarme(versione, motivo)
        r = lab.arturo("1")
        assert "NON RIGUARDA L'ALLARME" in r.stdout and COMANDO not in r.stdout, f"{versione}: {detto(r)}"
        r = lab.arturo()
        assert "l'allarme resta valido" in r.stdout and COMANDO not in r.stdout and "TESTO" not in r.stdout, \
            f"{versione}, elenco: {detto(r)}"


def av10(lab: Lab) -> None:
    lab.allarme()
    prima = lab.file_stato().read_bytes()
    lab.firma(avviso(1, allarme={"versioni": ["0.2.43"], "motivi": ["non lo sha verificato"]}))
    r = lab.arturo("1")
    assert "RIGUARDA QUESTO ALLARME" in r.stdout and lab.file_stato().read_bytes() == prima, f"stato cambiato: {detto(r)}"


def av11(lab: Lab) -> None:
    lab.allarme()
    r = lab.arturo("stato", script="aggiornamenti.py")
    assert "possibile compromissione" in r.stdout and "arturo avvisi" in r.stdout, detto(r)
    metodo = (lab.repo / "shared" / "metodo.md").read_text(encoding="utf-8")
    assert "`arturo avvisi N`" in metodo and "non prova chi l'ha scritto" in metodo, "il metodo non parla degli avvisi"


def av12(lab: Lab) -> None:
    lab.firma(avviso(1))
    lontano = (OGGI + dt.timedelta(days=91)).isoformat()
    for nome, r in (("numero usato", lab.firma(avviso(1))), ("comando", lab.firma(avviso(2, comandi=["echo ciao"]))),
                    ("durata", lab.firma(avviso(3, scade=lontano))), ("chiave d'altri", lab.firma(avviso(4), lab.altra))):
        assert r.returncode in (2, 3) and "FIRMATO" not in r.stdout, f"{nome}: {detto(r)}"
    tag = fd.git(lab.origine, "tag", "-l", "avviso-*").stdout.split()
    assert tag == ["avviso-1"], f"restano i tag {tag}"


def av13(lab: Lab) -> None:
    lab.firma(avviso(1))
    for numero in range(1001, 1026):
        lab.tag_grezzo(f"avviso-{numero}", avviso(numero))
    r = lab.arturo()
    assert "AVVISO VERIFICATO n. 1" in r.stdout and "TESTO-10" not in r.stdout + r.stderr, detto(r)
    righe = [x for x in r.stderr.splitlines() if x.startswith("AVVISO n.")]
    assert r.returncode == 3 and len(righe) == 3 and "ALTRI 22 AVVISI" in r.stderr, f"{len(righe)} righe, {detto(r)}"


TESTS = {"AV01": av01, "AV02": av02, "AV03": av03, "AV04": av04, "AV05": av05, "AV06": av06, "AV07": av07,
         "AV08": av08, "AV09": av09, "AV10": av10, "AV11": av11, "AV12": av12, "AV13": av13}

# (caso che deve diventare rosso, file, testo giusto, testo rotto)
VELENI = [
    ("AV02", "bin/avvisi.py", "    if motivo:\n        return (3", "    if False:\n        return (3"),
    ("AV03", "bin/avvisi.py", "return (3 if compromesso else 4)", "return (4 if compromesso else 3)"),
    ("AV04", "bin/aggiornamenti.py", "if not dentro or dentro.group(1) != tag:", "if not dentro:"),
    ("AV05", "bin/avvisi.py", "if numero and numero not in numeri:", "if False:"),
    ("AV06", "bin/avvisi.py", "<= oggi() <= giorno(dati[\"scade\"])", "<= oggi()"),
    ("AV07", "bin/avvisi.py", "COMANDI_AMMESSI.fullmatch(comando)", "COMANDI_AMMESSI.match(comando)"),
    ("AV08", "bin/avvisi.py", "for m in allarme[\"motivi\"]))", "for m in allarme[\"motivi\"][:1]))"),
    ("AV09", "bin/avvisi.py", "str(stato.get(\"versione\") or \"\") in allarme[\"versioni\"]", "True"),
    ("AV09", "bin/avvisi.py", "any(m.strip() in str(stato.get(\"motivo\") or \"\") for m in allarme[\"motivi\"])", "True"),
    ("AV10", "bin/avvisi.py", "    if riguarda(dati, stato):\n",
     "    if riguarda(dati, stato):\n        ag.segna_aggiornato(ag.radice())\n"),
    ("AV11", "shared/metodo.md", "`arturo avvisi N`", "l'email"),
    ("AV13", "bin/avvisi.py", "else numeri[-TETTO:]", "else numeri[-ULTIMI:]"),
    ("AV12", "bin/avvisi.py", "    if rc or riletto != dati:", "    if False:"),
]


def prova(repo: Path, solo: str = "") -> list:
    rossi = []
    for nome, caso in TESTS.items():
        if solo and nome != solo:
            continue
        with tempfile.TemporaryDirectory(prefix="arturo-av.") as tmp:
            try:
                caso(Lab(repo, Path(tmp).resolve()))
            except AssertionError as errore:
                rossi.append(f"{nome} {errore}")
    return rossi


def avvelena(repo: Path) -> int:
    for caso, rel, giusto, rotto in VELENI:
        with tempfile.TemporaryDirectory(prefix="arturo-av-veleno.") as tmp:
            copia = Path(tmp) / "repo"
            for c in ("bin", "hooks", "firme", "shared"):
                shutil.copytree(str(repo / c), str(copia / c), ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            testo = (copia / rel).read_text(encoding="utf-8")
            assert testo.count(giusto) == 1, f"veleno {caso}: il testo da rompere non c'è più in {rel}: {giusto!r}"
            (copia / rel).write_text(testo.replace(giusto, rotto), encoding="utf-8")
            rossi = prova(copia, solo=caso)
            if not rossi:
                print(f"VELENO {caso} NON ATTACCA: {giusto!r}")
                return 1
            print(f"VELENO {caso} ROSSO: {rossi[0][:160]}")
    print(f"VELENI_ROSSI={','.join(v[0] for v in VELENI)} veleni={len(VELENI)}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--baseline-ref", help="controprova: sulla base senza bin/avvisi.py ogni caso è rosso")
    parser.add_argument("--avvelena", action="store_true")
    a = parser.parse_args()
    repo = a.repo.resolve()
    if a.avvelena:
        return avvelena(repo)
    rossi = prova(repo)
    codici = [r.split()[0] for r in rossi]
    if a.baseline_ref:
        assert codici == list(TESTS), f"baseline non discriminante: rossi {codici}, attesi {list(TESTS)}"
        print(f"BASELINE_DISCRIMINANTE={','.join(codici)}")
        return 0
    for r in rossi:
        print("ROSSO", r)
    if not rossi:
        print(f"PASS {','.join(TESTS)} controlli={len(TESTS)}")
    return 1 if rossi else 0


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252: i messaggi hanno gli accenti
        try:
            flusso.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    raise SystemExit(main())
