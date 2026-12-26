#!/usr/bin/env python3
"""VE01-VE07: `arturo versioni`, le versioni degli script che generano i file e il Cestino (25/12/2026, #7652).

VE01 ogni versione salvata è una copia identica, nell'ordine, con la nota; uno script uguale non ne aggiunge; l'archivio
     ha un .gitignore che lo tiene fuori da git.
VE02 un file generato (binario, o oltre il tetto) si rifiuta con una frase, e non entra nell'archivio.
VE03 un nome accentato nelle due forme Unicode ha una storia sola; due script omonimi ne hanno due.
VE04 `elenco` di un file generato dà lo script che lo nomina, nella nota o nel testo; di uno sconosciuto lo dice.
VE05 `cestina`: file, cartella e collegamento vanno, il file a cui porta resta; repository e file assente si rifiutano,
     gli altri del gruppo vanno avanti e l'esito è 1. Su Windows, da ssh, si ferma: lì il Cestino cancella davvero.
VE06 senza un comando del Cestino, o se il comando fallisce, il file resta dov'è e lo dice; su Linux vale gio o trash-put,
     su un macOS senza trash il Finder.
VE07 il comando è in `arturo`, e la chiusura elenca gli scarti ancora sul disco, anche degli handoff prima.

--avvelena rompe ogni regola su una copia dello script: ogni veleno deve uscire "VEnn ROSSO". Nessun file va nel Cestino vero.
"""
import contextlib
import importlib.util
import io
import os
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
if "--repo" in sys.argv:
    RADICE = Path(sys.argv[sys.argv.index("--repo") + 1]).resolve()
FILE = "bin/versioni.py"


def carica(p):
    spec = importlib.util.spec_from_file_location(p.stem.replace("-", "_") + "_prova", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def frase(f, *a):
    """La frase con cui `f` si ferma; vuota se non si ferma."""
    try:
        f(*a)
    except SystemExit as e:
        return str(e)
    return ""


def copie(m, f):
    c = m.cartella(f)
    return [(v["nota"], (c / v["copia"]).read_bytes()) for v in m.storia(c)]


def ve01(m, d):
    f = d / "build.py"
    for n, testo in enumerate(("uno", "due à", "uno"), 1):
        f.write_text(testo, encoding="utf-8")
        assert m.salva(f, f"giro {n}") == f"salvata: versione {n}"
        assert m.salva(f, "uguale") == f"già salvata: versione {n}", "aggiunta una versione uguale"
    assert copie(m, f) == [("giro 1", b"uno"), ("giro 2", "due à".encode()), ("giro 3", b"uno")]
    assert (m.CASA / ".gitignore").read_text(encoding="utf-8").strip() == "*", "l'archivio entra in git"
    assert len(m.elenco(f)) == 3 and Path(m.elenco(f)[1].split(" · ")[-1]).read_text(encoding="utf-8") == "due à"


def ve02(m, d):
    (d / "deck.key").write_bytes(b"PK\0\0")
    (d / "dati.py").write_text("x" * (m.TETTO + 1), encoding="utf-8")
    for nome in ("deck.key", "dati.py"):
        assert "non è uno script" in frase(m.salva, d / nome, ""), nome
    assert "non trovo" in frase(m.salva, d / "manca.py", "") and not m.CASA.exists()


def ve03(m, d):
    f = d / unicodedata.normalize("NFC", "Città.py")
    f.write_text("a", encoding="utf-8")
    m.salva(f, "")
    assert len(copie(m, d / unicodedata.normalize("NFD", f.name))) == 1, "due storie per lo stesso nome accentato"
    (d / "altro").mkdir()
    (d / "altro" / f.name).write_text("b", encoding="utf-8")
    assert m.salva(d / "altro" / f.name, "") == "salvata: versione 1", "due script omonimi in una storia sola"


def ve04(m, d):
    for nome, testo, nota in (("a.py", "esporta('Deck Mart.pdf')", ""), ("b.py", "print()", "python3 b.py Loghi.png")):
        (d / nome).write_text(testo, encoding="utf-8")
        m.salva(d / nome, nota)
    for cerca, atteso in (("Deck Mart.pdf", "a.py"), ("Loghi.png", "b.py")):
        (r,) = m.elenco(d / cerca)
        assert r.startswith(str(d / atteso)), (cerca, r)
    assert "nessuno script" in m.elenco(d / "mai.pdf")[0]


def ve05(m, d):
    via = d.parent / "cestino"
    via.mkdir()

    def cestino(comando, env, **_):
        f = Path(env["DA_CESTINARE"])
        f.rename(via / f.name)
        return subprocess.CompletedProcess(comando, 0, "", "")
    (d / "vecchie").mkdir()
    (d / "vecchie" / "deck.prima.key").write_bytes(b"PK\0")
    (d / "vero.pdf").write_bytes(b"%PDF")
    try:
        (d / "legame.pdf").symlink_to(d / "vero.pdf")
    except OSError:   # Windows senza il permesso dei collegamenti: gli altri controlli restano
        (d / "legame.pdf").write_bytes(b"%PDF")
    (d / "repo" / ".git").mkdir(parents=True)
    vero, m.cestino_unix = m.subprocess, lambda f: ["cestino-finto", str(f)]
    m.subprocess = type("Finto", (), {"run": staticmethod(cestino)})
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            esito = m.main(["cestina", *(str(d / n) for n in ("assente", "vecchie", "legame.pdf", "repo"))])
    finally:
        m.subprocess = vero
    assert {f.name for f in d.iterdir()} == {"vero.pdf", "repo"}, sorted(f.name for f in d.iterdir())
    assert esito == 1, "un file rimasto non fa uscire 1"
    visti, piattaforma = [], sys.platform
    m.subprocess = type("Finto", (), {"run": staticmethod(lambda c, **_: visti.append(c[-1]) or subprocess.CompletedProcess(c, 3, "", "da ssh"))})
    try:
        sys.platform = "win32"
        assert "da ssh" in frase(m.cestina, d / "vero.pdf") and (d / "vero.pdf").exists()
    finally:
        sys.platform, m.subprocess = piattaforma, vero
    assert visti[0].index("SessionId -eq 0") < visti[0].index("exit 3") < visti[0].index("::Delete"), "su Windows cancella anche da ssh"


def ve06(m, d):
    f = d / "prova.pdf"
    f.write_bytes(b"%PDF")
    if sys.platform != "win32":
        vero = m.cestino_unix
        m.cestino_unix = lambda _f: None
        assert "non trovo il comando" in frase(m.cestina, f) and f.exists(), "senza comando non si ferma"
        m.cestino_unix = lambda _f: [sys.executable, "-c", "raise SystemExit(1)"]
        assert "non è andato nel Cestino" in frase(m.cestina, f) and f.exists(), "un comando fallito passa per fatto"
        m.cestino_unix = lambda _f: [sys.executable, "-c", "pass"]
        assert "è ancora lì" in frase(m.cestina, f), "un comando che non fa niente passa per fatto"
        m.cestino_unix = vero
    piattaforma, trova, c_e, vero = sys.platform, m.shutil.which, m.os.path.exists, m.subprocess
    try:
        # Windows, imitato ovunque: PowerShell che fallisce, o che dice sì e lascia il file, non passa per fatto.
        sys.platform = "win32"
        for esito, atteso in ((1, "non è andato nel Cestino"), (0, "è ancora lì")):
            m.subprocess = type("Finto", (), {"run": staticmethod(lambda c, esito=esito, **_: subprocess.CompletedProcess(c, esito, "", ""))})
            assert atteso in frase(m.cestina, f) and f.exists(), f"Windows, uscita {esito}: passa per fatto"
        m.subprocess = vero
        sys.platform = "linux"
        for ha, atteso in (({"gio", "trash-put"}, ["gio", "trash", "--", "x"]), ({"trash-put"}, ["trash-put", "--", "x"]), (set(), None)):
            m.shutil.which = lambda n, ha=ha: n if n in ha else None
            assert m.cestino_unix("x") == atteso, (ha, m.cestino_unix("x"))
        sys.platform = "darwin"
        m.os.path.exists = lambda _p: False
        assert m.cestino_unix("x")[0].endswith("osascript") and m.cestino_unix("x")[-1] == "x"
    finally:
        sys.platform, m.shutil.which, m.os.path.exists, m.subprocess = piattaforma, trova, c_e, vero


def ve07(m, d):
    r = subprocess.run([sys.executable, "-B", str(RADICE / "bin" / "arturo")], capture_output=True, encoding="utf-8",
                       env={**os.environ, "PYTHONIOENCODING": "utf-8"}, timeout=60)
    assert "arturo versioni " in r.stdout, "l'aiuto di arturo non elenca versioni"
    fine = (RADICE / "shared" / "fine-completo.md").read_text(encoding="utf-8")
    assert "- Cestino, aspetta il sì: <percorso>" in fine, "/fine non scrive la riga che la chiusura cerca"
    sys.path.insert(0, str(RADICE / "bin"))
    import chiusura
    for nome in ("vecchia.pdf", "prova con spazio.png"):
        (d / nome).write_bytes(b"x")
    (d / "HANDOFF_2026-12-01_10-00.md").write_text(f"- Cestino, aspetta il sì: {d / 'vecchia.pdf'}\n", encoding="utf-8")
    nuovo = d / "HANDOFF_2026-12-02_10-00.md"
    nuovo.write_text(f"- Cestino, aspetta il sì: `{d / 'prova con spazio.png'}`\n- Cestino, aspetta il sì: {d / 'assente'}\n"
                     f"- copia: {d}\n", encoding="utf-8")
    presi = chiusura.da_cestinare(nuovo)
    assert presi == [str(d / "prova con spazio.png"), str(d / "vecchia.pdf")], presi


CASI = {"VE01": ve01, "VE02": ve02, "VE03": ve03, "VE04": ve04, "VE05": ve05, "VE06": ve06, "VE07": ve07}
VELENI = [
    ("VE01", 'vs[-1]["impronta"] == h', "False"),
    ("VE01", '(CASA / ".gitignore").write_text("*\\n", encoding="utf-8")', "pass"),
    ("VE02", 'if b"\\0" in b:', "if False:"),
    ("VE02", 'if f.stat().st_size <= TETTO else b"\\0"', ""),
    ("VE03", 'unicodedata.normalize("NFC", str(f))', "str(f)"),
    ("VE03", "hashlib.sha256(p.encode())", "hashlib.sha256(Path(p).name.encode())"),
    ("VE04", 'f.name in v["nota"] or ', ""),
    ("VE05", ' or (f / ".git").exists()', ""),
    ("VE05", "Path(os.path.abspath(Path(x).expanduser()))", "Path(x).resolve()"),
    ("VE05", "return int(rimasti > 0)", "return 0"),
    ("VE05", "if ((Get-Process -Id $PID).SessionId -eq 0) ", "if ($false) "),
    ("VE06", "    if r.returncode or os.path.lexists(f):", "    if False:"),
    ("VE06", '(("gio", ["trash"]), ("trash-put", []))', '(("gio", ["trash"]),)'),
]


def prova(script, solo=None):
    rossi = []
    for codice, caso in CASI.items():
        if solo and codice != solo:
            continue
        with tempfile.TemporaryDirectory(prefix="versioni-banco-") as t:
            os.environ["VERSIONI_DIR"] = str(Path(t) / "archivio")
            (Path(t) / "lavoro").mkdir()
            try:
                caso(carica(script), (Path(t) / "lavoro").resolve())
            except (Exception, SystemExit) as e:  # noqa: BLE001 - un caso che getta è rosso, col suo motivo
                rossi.append(f"{codice} ROSSO: {type(e).__name__} {e}")
    return rossi


def avvelena():
    testo, morsi = (RADICE / FILE).read_text(encoding="utf-8"), 0
    sys.path.append(str(RADICE / "hooks"))  # la copia avvelenata sta fuori dal repository e importa radici
    for codice, vecchio, nuovo in VELENI:
        assert testo.count(vecchio) == 1, f"veleno {codice} da riscrivere: {vecchio!r}"
        with tempfile.TemporaryDirectory(prefix="versioni-veleno-") as t:
            copia = Path(t) / "versioni.py"
            copia.write_text(testo.replace(vecchio, nuovo), encoding="utf-8")
            rossi = prova(copia, codice)
        print(f"VELENO {codice} {vecchio[:50]!r}: {rossi[0][:150] if rossi else 'NON ATTACCA'}")
        morsi += bool(rossi)
    print(f"veleni rossi {morsi}/{len(VELENI)}")
    print(f"VELENI_ROSSI={','.join(sorted({v[0] for v in VELENI}))} veleni={len(VELENI)}")
    return int(morsi != len(VELENI))


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    if "--avvelena" in sys.argv:
        raise SystemExit(avvelena())
    esiti = prova(RADICE / FILE)
    print("\n".join(esiti) or f"versioni: {len(CASI)}/{len(CASI)} casi verdi")
    raise SystemExit(bool(esiti))
