#!/usr/bin/env python3
"""arturo versioni: la storia degli script che generano i file, e il Cestino per i file di troppo (25/12/2026, #7652).

  arturo versioni salva SCRIPT ["nota"]    conserva lo script com'è, se è cambiato dall'ultima volta
  arturo versioni elenco SCRIPT o FILE     le versioni, col percorso di ogni copia; di un file generato, gli script che
                                           lo nominano
  arturo versioni cestina FILE...          sposta file e cartelle nel Cestino, dopo un sì della persona per tutto il gruppo

Di un deck, un PDF o un'immagine resta un file solo, che si riscrive. La sua storia è quella dello script che lo genera,
che pesa pochi KB. Per tornare indietro si rilancia una versione vecchia dello script.
Il Cestino è quello del sistema: la persona riprende un file da lì. Se il Cestino non si raggiunge, il file resta dov'è.
Archivio: ~/.claude/data/versioni, fuori da git. Solo libreria standard, Python 3.8 o successivo.
Banco: tests/test_versioni.py.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

sys.path.append(str(Path(os.path.realpath(__file__)).parent.parent / "hooks"))
from radici import radice_orsa  # noqa: E402

CASA = Path(os.environ.get("VERSIONI_DIR") or radice_orsa() / "data" / "versioni")
TETTO = 1_000_000


def cartella(f):
    # lo stesso nome accentato arriva in due forme Unicode, da tastiera e dal disco: qui è uno solo
    p = unicodedata.normalize("NFC", str(f))
    return CASA / f"{Path(p).name}-{hashlib.sha256(p.encode()).hexdigest()[:10]}"


def storia(c):
    s = c / "storia.jsonl"
    return [json.loads(r) for r in s.read_text(encoding="utf-8").splitlines()] if s.exists() else []


def salva(f, nota):
    if not f.is_file():
        raise SystemExit(f"non trovo {f}")
    b = f.read_bytes() if f.stat().st_size <= TETTO else b"\0"
    if b"\0" in b:
        raise SystemExit(f"{f.name} non è uno script: si conserva lo script che lo genera, non il file")
    c = cartella(f)
    vs, h = storia(c), hashlib.sha256(b).hexdigest()
    if vs and vs[-1]["impronta"] == h:
        return f"già salvata: versione {len(vs)}"
    # su Windows 0o700 dà la cartella ai soli amministratori: creata da ssh, le sessioni sul PC non ci scrivono (18/12/2026)
    CASA.mkdir(mode=0o777 if sys.platform == "win32" else 0o700, parents=True, exist_ok=True)
    (CASA / ".gitignore").write_text("*\n", encoding="utf-8")
    c.mkdir(exist_ok=True)
    copia = c / f"{len(vs) + 1:04}{f.suffix}"
    copia.write_bytes(b)
    with open(c / "storia.jsonl", "a", encoding="utf-8") as o:
        o.write(json.dumps({"script": str(f), "copia": copia.name, "quando": datetime.now().isoformat(timespec="seconds"),
                            "nota": nota, "impronta": h}, ensure_ascii=False) + "\n")
    return f"salvata: versione {len(vs) + 1}"


def elenco(f):
    c = cartella(f)
    if c.exists():
        return [f"{n}. {v['quando'][:16].replace('T', ' ')} · {v['nota']} · {c / v['copia']}" for n, v in enumerate(storia(c), 1)]
    out = []
    for c in sorted(CASA.glob("*/")):
        vs = storia(c)
        sue = [v for v in vs if f.name in v["nota"] or f.name in (c / v["copia"]).read_text(encoding="utf-8", errors="replace")]
        if sue:
            out.append(f"{sue[-1]['script']} · {len(sue)} versioni, l'ultima il {sue[-1]['quando'][:16].replace('T', ' ')}")
    return out or [f"{f.name}: nessuna versione, e nessuno script salvato lo nomina"]


def cestino_unix(f):
    """Il comando del Cestino: trash su macOS dal 15, il Finder sui macOS prima, gio o trash-put su Linux."""
    if sys.platform == "darwin":
        if os.path.exists("/usr/bin/trash"):
            return ["/usr/bin/trash", str(f)]
        return ["/usr/bin/osascript", "-e", "on run a", "-e", 'tell application "Finder" to delete (POSIX file (item 1 of a) as alias)',
                "-e", "end run", str(f)]
    for nome, resto in (("gio", ["trash"]), ("trash-put", [])):
        if shutil.which(nome):
            return [nome, *resto, "--", str(f)]
    return None


def cestina(f):
    if not os.path.lexists(f):
        raise SystemExit(f"non trovo {f}")
    if f == Path.home() or f in Path.home().parents or (f / ".git").exists():
        raise SystemExit(f"{f} non si cestina: è la tua cartella principale o un repository")
    if sys.platform == "win32":
        cosa = "Directory" if f.is_dir() else "File"
        # nella sessione 0 (ssh, servizi) il Cestino non c'è e Windows cancella davvero: provato il 18/12/2026
        comando = ["powershell", "-NoProfile", "-Command", "if ((Get-Process -Id $PID).SessionId -eq 0) "
                   "{ [Console]::Error.Write('da ssh Windows cancella davvero, serve una sessione aperta sul PC'); exit 3 }; "
                   "Add-Type -AssemblyName Microsoft.VisualBasic; "
                   f"[Microsoft.VisualBasic.FileIO.FileSystem]::Delete{cosa}($env:DA_CESTINARE, 'OnlyErrorDialogs', 'SendToRecycleBin')"]
    else:
        comando = cestino_unix(f)
        if comando is None:
            raise SystemExit(f"{f} non è andato nel Cestino: su questo computer non trovo il comando del Cestino")
    r = subprocess.run(comando, env={**os.environ, "DA_CESTINARE": str(f)}, capture_output=True, text=True)
    if r.returncode or os.path.lexists(f):
        raise SystemExit(f"{f} non è andato nel Cestino: {r.stderr.strip() or 'è ancora lì'}")
    return f"nel Cestino: {f}"


def main(a):
    if len(a) < 2 or a[0] not in ("salva", "elenco", "cestina"):
        print(__doc__, file=sys.stderr)
        return 2
    if a[0] == "salva":
        print(salva(Path(a[1]).expanduser().resolve(), " ".join(a[2:])))
    elif a[0] == "elenco":
        print("\n".join(elenco(Path(a[1]).expanduser().resolve())))
    else:
        rimasti = 0
        for x in a[1:]:
            try:   # abspath e non resolve: di un collegamento si toglie lui, non il file a cui porta
                print(cestina(Path(os.path.abspath(Path(x).expanduser()))))
            except (SystemExit, OSError) as e:
                print(f"RESTA: {e}")
                rimasti += 1
        return int(rimasti > 0)
    return 0


if __name__ == "__main__":
    for uscita in (sys.stdout, sys.stderr):   # su Windows la console è cp1252
        uscita.reconfigure(encoding="utf-8")
    raise SystemExit(main(sys.argv[1:]))
