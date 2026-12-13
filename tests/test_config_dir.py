#!/usr/bin/env python3
"""CD01-CD04: nessun percorso nuovo della config scritto fisso in ~/.claude nel codice che gira (revisione del
10/12/2026, proposta 5).

Sei segnalazioni (n. 111, 123, 124, 125, 136, 138) avevano la stessa causa: uno script cercava la config in
~/.claude e ignorava CLAUDE_CONFIG_DIR, la cartella della config scelta dalla persona. Si correggevano una alla
volta. Questo banco le trova tutte nel codice: hooks/, bin/, skills/, tools/ e scripts/, nei file .py, .sh, .js,
.mjs, .ts e .tsx. Fuori: tests/, i commenti e le docstring di Python.

Una riga conta come percorso fisso se costruisce la radice dalla cartella di casa:
  Python   Path.home() / ".claude", expanduser("~/.claude..."), os.path.join(<casa>, ".claude"), anche con _casa()
  shell    $HOME/.claude, ${HOME}/.claude
  node     path.join(os.homedir(), '.claude')
  mod      `${home}/.claude/...`, con la casa di casa() in skills/arturo/hooks/parti.ts (dal 12/12/2026: la
           revisione pre-rilascio della 0.2.33 ne ha trovate 6 che il banco non vedeva, nei file .ts e .tsx)
Passa se la stessa riga nomina la variabile o una radice già risolta: CLAUDE_CONFIG_DIR, ARTURO_RADICE,
ARTURO_CODICE, ORSA_RADICE. È la forma `os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude"`.

Le righe già presenti il 10/12/2026 stanno in tests/config-dir-eccezioni.txt, una per riga: file, tab, testo
della riga senza spazi in testa. Ognuna ha un motivo dopo il secondo tab: "da correggere" o perché è giusta
(per esempio la cartella di Claude Code, non la config).
  CD01 una riga fissa nuova, fuori dall'elenco, fa rosso: va corretta o, se è giusta, entra con il motivo.
  CD02 ogni voce dell'elenco ha un motivo.
  CD04 nei blocchi bash di commands/, skills/ e shared/ i file della persona (personale/, data/, session-env/,
       cache/) non stanno in ~/.claude fisso: /voce non trovava la voce già salvata (segnalazioni n. 147 e 148).
  CD03 una voce che non trova più la sua riga si stampa come AVVISO: è stata corretta e va tolta dall'elenco.

  python3 tests/test_config_dir.py --repo .
  python3 tests/test_config_dir.py --repo . --elenco     stampa le righe fisse trovate, nel formato dell'elenco

Solo libreria standard, Python 3.8 o successivo.
"""
from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path
from typing import Dict, List, Set, Tuple

CARTELLE = ("hooks", "bin", "skills", "tools", "scripts")
ESTENSIONI = {".py", ".sh", ".js", ".mjs", ".ts", ".tsx"}
ELENCO = Path("tests") / "config-dir-eccezioni.txt"

FISSI = {
    ".py": [re.compile(r"home\(\)\s*/\s*['\"]\.claude\b"),
            re.compile(r"expanduser\(\s*['\"]~/\.claude\b"),
            re.compile(r"path\.join\((?:_casa\(\)\s*,\s*['\"]\.claude\b|[^)]*(?:expanduser\(\s*['\"]~['\"]\s*\)|home\(\)|['\"]HOME['\"]\]?\)?)\s*,\s*['\"]\.claude\b)")],
    ".sh": [re.compile(r"\$\{?HOME\}?/\.claude\b")],
    ".js": [re.compile(r"homedir\(\)\s*,\s*['\"]\.claude\b"), re.compile(r"\$\{?HOME\}?/\.claude\b"),
            re.compile(r"\$\{(?:home|dir|casa)\}/\.claude(?![\w-])")],
}
FISSI[".mjs"] = FISSI[".ts"] = FISSI[".tsx"] = FISSI[".js"]
RISOLTA = re.compile(r"CLAUDE_CONFIG_DIR|ARTURO_RADICE|ARTURO_CODICE|ORSA_RADICE")


def righe_docstring(testo: str) -> Set[int]:
    """I numeri delle righe dentro le docstring di un file Python (vuoto se non si legge)."""
    try:
        albero = ast.parse(testo)
    except (SyntaxError, ValueError):
        return set()
    dentro: Set[int] = set()
    for nodo in ast.walk(albero):
        if isinstance(nodo, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and nodo.body:
            primo = nodo.body[0]
            if isinstance(primo, ast.Expr) and isinstance(getattr(primo, "value", None), ast.Constant) \
                    and isinstance(primo.value.value, str):
                dentro.update(range(primo.lineno, (getattr(primo, "end_lineno", None) or primo.lineno) + 1))
    return dentro


def commento(riga: str, est: str) -> bool:
    s = riga.lstrip()
    return s.startswith("#") if est in (".py", ".sh") else s.startswith(("//", "*", "/*"))


def trova(repo: Path) -> List[Tuple[str, int, str]]:
    trovati = []
    for cartella in CARTELLE:
        base = repo / cartella
        if not base.is_dir():
            continue
        for f in sorted(base.rglob("*")):
            if f.suffix not in ESTENSIONI or not f.is_file():
                continue
            rel = f.relative_to(repo).as_posix()
            if "/tests/" in "/" + rel or "/node_modules/" in "/" + rel or f.name.startswith("test_"):
                continue
            try:
                testo = f.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            doc = righe_docstring(testo) if f.suffix == ".py" else set()
            for n, riga in enumerate(testo.splitlines(), 1):
                if n in doc or commento(riga, f.suffix) or RISOLTA.search(riga):
                    continue
                if any(p.search(riga) for p in FISSI[f.suffix]):
                    trovati.append((rel, n, riga.strip()))
    return trovati


DATI = re.compile(r"(?:~|\$HOME|\$\{HOME\})/\.claude/(?:personale|data|session-env|cache)\b")


def trova_nei_testi(repo: Path) -> List[Tuple[str, int, str]]:
    """Le righe dei blocchi bash che cercano un file della persona in ~/.claude fisso."""
    trovati = []
    for cartella in ("commands", "skills", "shared"):
        for f in sorted((repo / cartella).rglob("*.md")):
            rel = f.relative_to(repo).as_posix()
            if "/node_modules/" in rel or "/tests/" in rel:
                continue
            blocco = None
            for n, riga in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                recinto = re.match(r"\s*```(\w*)", riga)
                if recinto:
                    blocco = recinto.group(1) or "testo" if blocco is None else None
                elif blocco in ("bash", "sh") and not riga.lstrip().startswith("#") and DATI.search(riga):
                    trovati.append((rel, n, riga.strip()))
    return trovati


def leggi_elenco(repo: Path) -> Dict[Tuple[str, str], str]:
    voci: Dict[Tuple[str, str], str] = {}
    f = repo / ELENCO
    if not f.exists():
        return voci
    for riga in f.read_text(encoding="utf-8").splitlines():
        if not riga.strip() or riga.startswith("#"):
            continue
        parti = riga.split("\t")
        voci[(parti[0], parti[1] if len(parti) > 1 else "")] = parti[2].strip() if len(parti) > 2 else ""
    return voci


def main() -> int:
    ap = argparse.ArgumentParser(description="CD01-CD03: percorsi ~/.claude fissi nel codice")
    ap.add_argument("--repo", type=Path, default=Path("."))
    ap.add_argument("--elenco", action="store_true", help="stampa le righe fisse nel formato dell'elenco")
    ap.add_argument("--baseline-ref", help="controprova: sulla base senza elenco CD01 deve essere rosso")
    a = ap.parse_args()
    repo = a.repo.resolve()
    trovati = trova(repo)
    if a.baseline_ref:
        nuovi = [t for t in trovati if (t[0], t[2]) not in leggi_elenco(repo)]
        assert nuovi, f"baseline non discriminante: su {a.baseline_ref} CD01 non trova righe fisse fuori elenco"
        print(f"BASELINE_DISCRIMINANTE=CD01 ({len(nuovi)} righe)")
        return 0
    if a.elenco:
        for rel, _, testo in trovati:
            print(f"{rel}\t{testo}\tda correggere")
        return 0
    voci = leggi_elenco(repo)
    rossi = []
    nuovi = [(rel, n, t) for rel, n, t in trovati if (rel, t) not in voci]
    for rel, n, t in nuovi:
        rossi.append(f"CD01 {rel}:{n} cerca la config in ~/.claude e ignora CLAUDE_CONFIG_DIR: {t[:120]}")
    for (rel, t), motivo in voci.items():
        if not motivo:
            rossi.append(f"CD02 voce senza motivo in {ELENCO.as_posix()}: {rel} {t[:80]}")
    for rel, n, t in trova_nei_testi(repo):
        rossi.append(f"CD04 {rel}:{n} legge un file della persona in ~/.claude e ignora CLAUDE_CONFIG_DIR: {t[:120]}")
    presenti = {(rel, t) for rel, _, t in trovati}
    for (rel, t) in voci:
        if (rel, t) not in presenti:
            print(f"AVVISO CD03 {rel}: la riga non c'è più, togli la voce dall'elenco: {t[:80]}")
    for r in rossi:
        print(f"FAIL {r}")
    if rossi:
        print("Rimedio: leggi la radice con os.environ.get(\"CLAUDE_CONFIG_DIR\") or Path.home() / \".claude\" "
              "(shell: ${CLAUDE_CONFIG_DIR:-$HOME/.claude}); se la riga è giusta, mettila nell'elenco col motivo.")
        return 1
    print(f"PASS CD01-CD04: {len(trovati)} righe fisse, tutte nell'elenco ({len(voci)} voci)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
