#!/usr/bin/env python3
"""DI01-DI09: arturo dichiarazione, il registro di provenienza e i file che escono (11/12/2026, #7124).

DI01 un file scritto con Edit, uno dalla shell, uno da un'altra app: i primi due nel registro, il terzo fuori.
DI02 il registro resta quando il transcript sparisce, e una seconda registrazione non raddoppia le righe.
DI03 un Edit rifiutato non entra. Un file cambiato dopo l'Edit conta come cambiato.
DI04 la bozza chiede alla persona ciò che manca, e non riporta prompt, comandi né nomi di sessioni.
DI05 --committente, --revisione, --fuori e --salva; --salva non riscrive un file che c'è.
DI06 un PNG con Content Credentials: controlla lo dice, pulisci non lo tocca e non fa copie.
DI07 un docx con l'autore: pulisci fa una copia senza autore, l'originale resta uguale, l'immagine C2PA dentro anche.
DI08 un testo con la cartella di casa e .claude dentro: controlla esce 1 e li nomina. Uno pulito: 0.
DI09 argomenti sbagliati escono 2, e bin/arturo ha il comando.

--avvelena toglie una regola per volta da una copia: il caso che la prova deve diventare rosso.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import zipfile
import zlib
from pathlib import Path

C2PA = b"jumb....c2pa.claim"


def png(*pezzi) -> bytes:
    def pezzo(nome, corpo):
        return struct.pack(">I", len(corpo)) + nome + corpo + struct.pack(">I", zlib.crc32(nome + corpo))
    return b"\x89PNG\r\n\x1a\n" + b"".join(pezzo(*p) for p in pezzi) + pezzo(b"IEND", b"")


class Scena:
    def __init__(self, radice: Path, repo: Path) -> None:
        self.repo = repo
        self.home = radice.resolve() / "casa"
        self.config = self.home / ".claude"
        self.transcript = self.config / "projects" / "p" / "sess1.jsonl"
        self.transcript.parent.mkdir(parents=True)
        self.consegna = self.home / "consegna"
        self.consegna.mkdir()

    def lancia(self, *args: str):
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CONFIG_DIR"}
        env.update(HOME=str(self.home), USERPROFILE=str(self.home), PYTHONIOENCODING="utf-8")
        return subprocess.run([sys.executable, "-B", str(self.repo / "bin" / "dichiarazione.py"), *map(str, args)],
                              capture_output=True, text=True, encoding="utf-8", env=env, cwd=str(self.home), timeout=60)

    def file(self, nome: str, ora: float, testo: str = "uno\n") -> Path:
        f = self.consegna / nome
        f.write_text(testo, encoding="utf-8")
        os.utime(f, (ora, ora))
        return f

    def uso(self, strumento: str, ora: float, errore: bool = False, **ti) -> None:
        def riga(tipo, contenuto, t):
            return json.dumps({"type": tipo, "sessionId": "sess1", "cwd": str(self.consegna),
                               "timestamp": dt.datetime.fromtimestamp(t, dt.timezone.utc).isoformat().replace("+00:00", "Z"),
                               "message": {"model": "claude-prova-1", "content": [contenuto]}})
        chiave = f"t{ora}"
        with open(self.transcript, "a", encoding="utf-8") as h:
            h.write(riga("assistant", {"type": "tool_use", "id": chiave, "name": strumento, "input": ti}, ora) + "\n")
            h.write(riga("user", {"type": "tool_result", "tool_use_id": chiave, "is_error": errore}, ora + 1) + "\n")

    def tre(self) -> None:
        t = time.time() - 3600
        a = self.file("a.md", t + 1)
        self.uso("Write", t, file_path=str(a), content="SEGRETO del metodo")
        self.file("b.py", t + 101)
        self.uso("Bash", t + 100, command="genera SEGRETO > b.py")
        self.file("c.png", t + 500)

    def stati(self) -> dict:
        r = self.lancia("prepara", self.consegna, "--json")
        assert r.returncode == 0, f"prepara: {r.returncode} {r.stderr[-400:]}"
        return {v["file"]: v["stato"] for v in json.loads(r.stdout)["file"]}


def di01(s: Scena) -> None:
    s.tre()
    v = s.stati()
    assert v == {"a.md": "registro", "b.py": "registro", "c.png": "fuori"}, f"DI01 {v}"


def di02(s: Scena) -> None:
    s.tre()
    prima = s.stati()
    f = s.config / "data" / "provenienza" / "registro.jsonl"
    righe = f.read_text(encoding="utf-8").splitlines()
    assert len(righe) == 2 and json.loads(righe[0])["modello"] == "claude-prova-1", f"DI02 registro: {righe}"
    assert os.name == "nt" or f.stat().st_mode & 0o777 == 0o600, f"DI02 il registro è leggibile da altri: {oct(f.stat().st_mode)}"
    s.stati()
    assert f.read_text(encoding="utf-8").splitlines() == righe, "DI02 la seconda registrazione raddoppia"
    s.transcript.unlink()
    assert s.stati() == prima, "DI02 senza transcript il registro non basta"


def di03(s: Scena) -> None:
    t = time.time() - 3600
    s.uso("Edit", t, errore=True, file_path=str(s.file("no.md", t + 900)))
    s.uso("Edit", t + 10, file_path=str(s.file("dopo.md", t + 900)))
    v = s.stati()
    assert v == {"no.md": "fuori", "dopo.md": "cambiato"}, f"DI03 {v}"


def di04(s: Scena) -> None:
    s.tre()
    r = s.lancia("prepara", s.consegna)
    for c in ("Committente: [DA CHIEDERE]", "claude-prova-1", "1 fuori registro", "non si tolgono", "risposte della persona"):
        assert c in r.stdout, f"DI04 manca {c!r}: {r.stdout} {r.stderr[-300:]}"
    for c in ("SEGRETO", "sess1", str(s.home), "Bash"):
        assert c not in r.stdout, f"DI04 la bozza riporta {c!r}"


def di05(s: Scena) -> None:
    s.tre()
    fuori = s.home / "d.md"
    args = ("prepara", s.consegna, "--committente", "Rossi", "--revisione", "Letto da Anna.", "--fuori", "Niente.",
            "--salva", fuori)
    r = s.lancia(*args)
    t = fuori.read_text(encoding="utf-8")
    assert r.returncode == 0 and "Rossi" in t and "Letto da Anna." in t and "[DA CHIEDERE]" not in t, f"DI05 {r.stderr} {t}"
    fuori.write_text("mio", encoding="utf-8")
    assert s.lancia(*args).returncode == 1 and fuori.read_text(encoding="utf-8") == "mio", "DI05 riscrive il file"


def di06(s: Scena) -> None:
    f = s.consegna / "x.png"
    f.write_bytes(png((b"caBX", C2PA), (b"tEXt", b"Author\0Anna")))
    prima = f.read_bytes()
    r = s.lancia("controlla", f)
    assert "Content Credentials" in r.stdout and "autore: Anna" in r.stdout, f"DI06 controlla: {r.stdout!r}"
    r = s.lancia("pulisci", f)
    assert r.returncode == 1 and "resta com'è" in r.stderr, f"DI06 pulisci: {r.returncode} {r.stderr!r}"
    assert f.read_bytes() == prima and sorted(os.listdir(s.consegna)) == ["x.png"], "DI06 il file con C2PA è cambiato"
    g = s.consegna / "y.png"
    g.write_bytes(png((b"tEXt", b"Author\0Anna"), (b"tEXt", b"Title\0Prova")))
    r = s.lancia("pulisci", g)
    b = (s.consegna / "y.pulito.png").read_bytes()
    assert r.returncode == 0 and b"Anna" not in b and b"Title" in b, f"DI06 png senza C2PA: {r.stderr!r}"


def di07(s: Scena) -> None:
    f = s.consegna / "x.docx"
    img = png((b"caBX", C2PA))
    with zipfile.ZipFile(f, "w") as z:
        z.writestr("docProps/core.xml", "<cp:p><dc:creator>Anna</dc:creator><cp:lastModifiedBy>Anna</cp:lastModifiedBy>"
                                        "<dc:title>T</dc:title></cp:p>")
        z.writestr("word/document.xml", "<w:p>ciao</w:p>")
        z.writestr("word/media/i.png", img)
    prima = f.read_bytes()
    r = s.lancia("controlla", f)
    assert r.returncode == 1 and "autore: Anna" in r.stdout and "Content Credentials" in r.stdout, f"DI07 {r.stdout!r}"
    r = s.lancia("pulisci", f)
    assert r.returncode == 0 and f.read_bytes() == prima, f"DI07 pulisci: {r.returncode} {r.stderr!r}"
    with zipfile.ZipFile(s.consegna / "x.pulito.docx") as z:
        t = z.read("docProps/core.xml").decode()
        assert "Anna" not in t and "<dc:title>T</dc:title>" in t, f"DI07 {t}"
        assert z.read("word/media/i.png") == img, "DI07 l'immagine con C2PA è cambiata"
    assert s.lancia("pulisci", f).returncode == 1, "DI07 riscrive la copia"


def di08(s: Scena) -> None:
    s.file("x.md", 1.7e9, "vedi " + "/Us" + "ers/anna/.claude/x\n")
    r = s.lancia("controlla", s.consegna / "x.md")
    assert r.returncode == 1 and "casa di anna" in r.stdout and ".claude" in r.stdout, f"DI08 {r.stdout!r}"
    s.file("y.md", 1.7e9, "niente\n")
    assert s.lancia("controlla", s.consegna / "y.md").returncode == 0, "DI08 un testo pulito è rosso"


def di09(s: Scena) -> None:
    for args in ((), ("prepara",), ("boh", "x"), ("pulisci", "a", "b"), ("prepara", str(s.consegna), "--da", "ieri"),
                 ("controlla", "x", "--tutto")):
        assert s.lancia(*args).returncode == 2, f"DI09 {args} deve uscire 2"
    assert '"dichiarazione": ("dichiarazione",' in (s.repo / "bin" / "arturo").read_text(encoding="utf-8"), \
        "DI09 bin/arturo senza il comando"


TESTS = {f"DI{n:02d}": globals()[f"di{n:02d}"] for n in range(1, 10)}
VELENI = [
    ("DI01", "                scritture.append({**c, \"percorso\": k})\n", "                pass\n"),
    ("DI02", "in noti:\n            continue\n        noti.add", "in ():\n            continue\n        noti.add"),
    ("DI03", "if not e[\"errore\"] and", "if"),
    ("DI04", "d['committente'] or DA_CHIEDERE}", "d['committente']}"),
    ("DI05", "open(opz[\"--salva\"], \"x\"", "open(opz[\"--salva\"], \"w\""),
    ("DI06", "    if est == \".png\" and d[\"marcature\"]:", "    if False:"),
    ("DI07", "                        if m:\n                            x =", "                        if False:\n                            x ="),
    ("DI08", "        for m in _CASA.finditer(t):", "        for m in ():"),
]


def prova(repo: Path, solo=None) -> list:
    rossi = []
    for codice, test in TESTS.items():
        if solo and codice != solo:
            continue
        radice = Path(tempfile.mkdtemp(prefix="banco-dichiarazione."))
        try:
            test(Scena(radice, repo))
        except AssertionError as e:
            rossi.append(f"{codice}: {e}")
        finally:
            shutil.rmtree(radice, ignore_errors=True)
    return rossi


def main() -> int:
    for flusso in (sys.stdout, sys.stderr):
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--avvelena", action="store_true")
    a = parser.parse_args()
    repo = a.repo.resolve()
    if a.avvelena:
        for codice, testo, veleno in VELENI:
            finta = Path(tempfile.mkdtemp(prefix="veleno-dichiarazione."))
            try:
                for c in ("hooks", "bin"):
                    shutil.copytree(repo / c, finta / c)
                f = finta / "bin" / "dichiarazione.py"
                t = f.read_text(encoding="utf-8")
                assert t.count(testo) == 1, f"veleno di {codice} non applicato"
                f.write_text(t.replace(testo, veleno), encoding="utf-8")
                rossi = prova(finta, codice)
            finally:
                shutil.rmtree(finta, ignore_errors=True)
            assert rossi, f"il veleno non attacca {codice}"
            print(f"VELENO {codice} ROSSO")
        return 0
    rossi = prova(repo)
    for r in rossi:
        print("ROSSO", r)
    print(f"dichiarazione: {len(TESTS) - len(rossi)}/{len(TESTS)} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    raise SystemExit(main())
