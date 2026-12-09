#!/usr/bin/env python3
"""memory-comando.py — PreToolUse(Bash): la lezione della memoria prima che il comando giri (9/12/2026).

memory-firma porta la nota dopo il primo errore; il primo errore lo previene solo chi parla prima.
Una nota porta nel frontmatter il campo `comando:`, una lista di espressioni regolari (Python, senza
distinzione fra maiuscole e minuscole) sul comando Bash. Quando il comando ne contiene una, l'hook
mette nel contesto la regola della nota (campo `regola:`, altrimenti `description`, 220 caratteri),
una volta sola per nota e per sessione, al massimo due note per comando. Non blocca mai.

Costo: gira su ogni Bash, quindi legge solo un indice in cache (cache/melchior-comandi.json). L'indice
si rifà quando manca, quando è più vecchio di RIFAI_DOPO secondi, o quando una nota indicizzata cambia:
una nota nuova con `comando:` entra al giro dopo (al massimo RIFAI_DOPO secondi). Tetto 1 s in hub.py.
Le note in _archive non entrano: la lezione prima del comando vale solo per le vive.
Qualunque guasto esce 0 in silenzio.
"""
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melchior_match as mm  # noqa: E402

CACHE = mm.CLAUDE_DIR / "cache" / "melchior-comandi.json"
STATE_DIR = mm.CLAUDE_DIR / "session-env"
TESTO_LEN = 220
MAX_NOTE = 2
RIFAI_DOPO = 3600
FORMA = 1


def taglia(testo, n):
    testo = " ".join(str(testo).split())
    if len(testo) <= n:
        return testo
    return testo[:n].rsplit(" ", 1)[0] + "…"


def costruisci():
    """[(regex, nome, regola, dove, percorso, mtime)] da tutte le note vive col campo comando:."""
    out = []
    radice = mm.MEMORY_DIR
    if not radice.is_dir():
        return out
    for p in sorted(radice.rglob("*.md")):
        rel = p.relative_to(radice).parts
        if any(x.startswith(("_", ".")) for x in rel):
            continue
        try:
            testo = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if "comando:" not in testo:
            continue
        fm = mm.parse_frontmatter_simple(testo)
        regola = taglia(mm.campo(fm, "regola") or mm.campo(fm, "description") or "", TESTO_LEN)
        for r in mm._lista(mm.campo(fm, "comando")):
            r = str(r).strip()
            try:
                re.compile(r)
            except re.error:
                continue  # un'espressione rotta non ferma le altre
            if len(r) >= 4:
                out.append((r, p.stem, regola, mm.breve(p), str(p), p.stat().st_mtime))
    return out


def indice(adesso=None):
    adesso = adesso or time.time()
    try:
        c = json.loads(CACHE.read_text(encoding="utf-8"))
        if c.get("forma") == FORMA and adesso - c.get("fatto", 0) < RIFAI_DOPO:
            voci = [tuple(v) for v in c["voci"]]
            # una nota indicizzata cambiata o sparita rifà l'indice: costa solo uno stat per nota
            if all(Path(v[4]).is_file() and Path(v[4]).stat().st_mtime == v[5] for v in voci):
                return voci
    except Exception:
        pass
    voci = costruisci()
    try:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_text(json.dumps({"forma": FORMA, "fatto": adesso, "voci": voci}, ensure_ascii=False),
                         encoding="utf-8")
    except OSError:
        pass
    return voci


def main():
    try:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}")
    except Exception:
        return 0
    if payload.get("tool_name") != "Bash" or not mm.memoria_accesa():
        return 0
    comando = str((payload.get("tool_input") or {}).get("command") or "")
    if not comando.strip():
        return 0
    sid = re.sub(r"[^A-Za-z0-9_-]", "", str(payload.get("session_id") or ""))[:64]
    seen_file = STATE_DIR / f"comando-{sid}.seen" if sid else None
    seen = set()
    if seen_file and seen_file.is_file():
        seen = set(seen_file.read_text(encoding="utf-8").split())
    trovate = []
    for r, nome, regola, dove, _p, _m in indice():
        if nome in seen or nome in {t[0] for t in trovate}:
            continue
        if re.search(r, comando, re.I):
            trovate.append((nome, regola, dove))
            if len(trovate) >= MAX_NOTE:
                break
    if not trovate:
        return 0
    righe = ["MEMORIA (prima del comando): questo comando ha già una lezione scritta."]
    righe += [f"- {nome}: {regola} → {dove}" for nome, regola, dove in trovate]
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                             "additionalContext": "\n".join(righe)}}, ensure_ascii=False))
    if seen_file:
        try:
            STATE_DIR.mkdir(parents=True, exist_ok=True)
            with seen_file.open("a", encoding="utf-8") as fh:
                fh.write("".join(f"{t[0]}\n" for t in trovate))
        except OSError:
            pass
        limite = time.time() - 7 * 86400  # session-end conosce solo i retrieve-*.seen
        for f in STATE_DIR.glob("comando-*.seen"):
            try:
                if f.stat().st_mtime < limite:
                    f.unlink()
            except OSError:
                pass
    origine = "sub" if payload.get("agent_id") else "main"
    mm.append_access([f"{t[0]}.md" for t in trovate], "comando", extra=(sid[:8], origine))
    return 0


if __name__ == "__main__":
    for _flusso in (sys.stdout, sys.stderr):
        try:
            _flusso.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
