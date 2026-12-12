#!/usr/bin/env python3
"""UserPromptSubmit hook: recupero memoria per-messaggio (task-based).

A differenza di memory-autoload (SessionStart, match sul CWD), questo gira a
OGNI prompt e matcha sul CONTENUTO del messaggio + corpo delle note. E' il fix
portante: sblocca la conoscenza cross-cutting (errori tecnici, pattern, feedback)
che non appartiene a nessuna dir di progetto e che l'autoload non poteva vedere.

Comportamento conservativo (per non inondare il context):
  - soglia SCORE_MIN alta (default 4)
  - massimo MAX_SUGGEST pointer per messaggio
  - dedup di sessione: non ripropone una nota gia' suggerita nella stessa sessione
  - silenzioso se nessuna nota supera la soglia

Output su stdout → aggiunto al context. Ogni proposta e' un POINTER: il percorso
della nota con ~ davanti, che Claude apre con Read solo se serve (budget context). Le note
vengono da tutte le radici di melchior_match (data/memory, projects/*/memory, cartelle
aggiunte) e si distinguono per percorso: due note con lo stesso nome in due progetti sono
due proposte. Scrive anche l'access-log per le note di data/memory, cosi' l'utilization
diventa un segnale reale (prima l'unico scrittore era autoload).

Memoria spenta (melchior_match.memoria_accesa): esce subito, senza output.
Non-blocking: qualunque errore → exit 0 silenzioso.
"""
import json
import os
import re
import sys
import time
from datetime import datetime, date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import melchior_match as mm  # noqa: E402
sys.path.append(str(Path(os.path.realpath(__file__)).parent))
from radici import radice_orsa  # noqa: E402

ACCESS_LOG = mm.access_log_path()  # un file per macchina, vedi melchior_match
STATE_DIR = radice_orsa() / "session-env"
SCORE_MIN = 4          # soglia conservativa — CONGELATA (R7): mai abbassarla; il fix
                       # per una nota che non emerge è arricchirne name, description o
                       # triggers; il recall profondo è scripts/melchior_recall.py (BM25,
                       # a mano) e poi grep. I pesi sono cambiati una volta, con la
                       # revisione del 22/11/2026 (O7): answers ha un tetto
                       # di +2 e una nota proposta e mai letta perde punti (con_penalita)
MIN_DISTINCT = 2       # >=2 token distinti devono matchare (scarta il match da 1 token che colpisce piu' campi)
MAX_SUGGEST = 3        # tetto per messaggio. 3→6 il 7/7/2026, di nuovo 3 il 9/12/2026: con 6 posti l'88% dei
                       # messaggi li riempiva tutti e Claude apriva il 7% delle proposte. Il cluster denso lo
                       # risolve il taglio relativo (TAGLIO_RELATIVO), non i posti in più.
TAGLIO_RELATIVO = 0.6  # passa solo una nota con punteggio >= 60% della prima (9/12/2026)
MIN_TOKENS = 2         # sotto questo, prompt troppo povero → skip
# Un comando slash (`/inizio gare`, o la forma espansa con <command-name>) porta nel prompt il suo nome o il
# suo corpo: il richiamo riempiva i posti con le note sul rito (feedback-ripartenza-inizio-fine proposta
# 1.188 volte in un mese, letta 9). Di un comando contano solo gli argomenti (9/12/2026).
COMANDO_TAG = re.compile(r"<command-name>\s*/?[\w:.-]+\s*</command-name>")
ARGOMENTI = re.compile(r"<command-args>(.*?)</command-args>", re.S)
COMANDO_DIGITATO = re.compile(r"^\s*/[\w:.-]+(?:\s+(.*))?$", re.S)
# Il hook scatta anche sui messaggi che l'harness consegna come prompt: report di
# agenti in background, messaggi fra sessioni, output di `!cmd`. Non li scrive
# la persona: dal 15 al 26/9 erano il 40% dei suggerimenti, letti all'1,1% (#2575).
# Il report di un subagent arriva con una riga davanti al tag (19/10/2026):
# "Another Claude session sent a message:\n<agent-message ...>".
# La regex è fine_turno.BUSTA, una sola per inject-now.py, questo file e hub.py (revisione del 4/12/2026).
import fine_turno  # noqa: E402
SYSTEM_ENVELOPE = fine_turno.BUSTA
# Il punteggio cerca ogni parola del prompt in ogni nota: un incolla da 60.000 caratteri passava i 5 s
# del timeout e l'hook moriva senza proporre niente (review del 7/11/2026, finding 55). Di un prompt
# lungo contano la testa e la coda, dove stanno la richiesta e la domanda. Soglie e pesi non cambiano.
TESTA_CODA = 1500      # caratteri tenuti in testa e in coda
SEEN_WINDOW = 120      # dedup a finestra scorrevole ~20 prompt (R7): la soppressione
                       # permanente seppelliva note rilevanti dopo compaction
VERIFY_AGE_DAYS = 60   # verify-on-read SOLO oltre questa età (R6): la disciplina
                       # universale convertiva al 10%, il fact-check mirato no
TESTO_LEN = 220        # V1 (retention v2 2026-08-01) per errori/, per tutte le note dal 9/12/2026: il
                       # pointer porta la regola intera, perché la read non avviene (7% delle proposte
                       # aperte; feedback/ a 80 caratteri: 7.594 proposte, 75 letture). La riga utile
                       # sta QUI. Una nota può dare la sua regola nel campo `regola:`, che vince sulla
                       # description. Metrica: ri-derivazioni evitate, non click-through.
TETTO_CARATTERI = 1200  # tutte le righe delle note insieme, circa 350 token per messaggio


def note_age_days(fm, path=None):
    """Età in giorni da last_verified||created (dal 24/10/2026 last_verified lo scrive
    solo chi ha fatto una sonda, v3-10: il postwrite non lo tocca più). Senza date (le note
    di Claude Code non le hanno) conta l'ultima modifica del file. None se ignota."""
    for k in ("last_verified", "created"):
        v = str(mm.campo(fm, k) or "").strip().strip("\"'")
        if v:
            try:
                return (date.today() - datetime.strptime(v[:10], "%Y-%m-%d").date()).days
            except ValueError:
                continue
    if path is not None:
        try:
            return int((time.time() - path.stat().st_mtime) // 86400)
        except OSError:
            return None
    return None


def load_seen(session_id):
    """Percorsi proposti DI RECENTE in questa sessione (dedup a finestra scorrevole).
    Solo le ultime SEEN_WINDOW righe contano: una nota suggerita 40 prompt fa
    (magari persa in compaction) torna riproponibile. Una riga per percorso."""
    f = STATE_DIR / f"retrieve-{session_id}.seen"
    if not f.exists():
        return set(), f
    try:
        lines = [x for x in f.read_text(encoding="utf-8").splitlines() if x.strip()]
        return set(lines[-SEEN_WINDOW:]), f
    except Exception:
        return set(), f


def save_seen(state_file, names):
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        existing = []
        if state_file.exists():
            existing = [x for x in state_file.read_text(encoding="utf-8").splitlines() if x.strip()]
        window = (existing + list(names))[-SEEN_WINDOW:]
        state_file.write_text("\n".join(window) + "\n", encoding="utf-8")
    except Exception:
        pass


def log_access(paths, context):
    mm.registra_accessi(paths, context, log_path=ACCESS_LOG)


def con_penalita(scored):
    """Toglie i punti alle note proposte tante volte e mai lette (revisione del 22/11/2026, O7), poi
    rifiltra sulla soglia. Solo le note di data/memory (il log conosce solo quelle), e non le errori/."""
    conto = mm.non_lette()
    if not conto:
        return scored
    out = []
    for s, p, fm in scored:
        if mm.penalizzabile(p):
            s -= mm.penalita_non_lette(conto.get(p.name, 0))
        if s >= SCORE_MIN:
            out.append((s, p, fm))
    out.sort(key=lambda x: (-x[0], x[1].name, str(x[1])))
    return out


def parole_del_prompt(prompt):
    if len(prompt) > 2 * TESTA_CODA:
        prompt = prompt[:TESTA_CODA] + "\n" + prompt[-TESTA_CODA:]
    return mm.tokenize(prompt)


def testo_utile(prompt):
    """Il testo su cui cercare: di un comando slash solo gli argomenti (9/12/2026)."""
    if COMANDO_TAG.search(prompt):
        m = ARGOMENTI.search(prompt)
        return m.group(1) if m else ""
    m = COMANDO_DIGITATO.match(prompt)
    if m:
        return m.group(1) or ""
    return prompt


def gia_nel_claude_md():
    """Gli slug linkati ([[nome]]) nel CLAUDE.md della persona. Da solo il link non dice che la regola è nel
    contesto fisso: spesso il CLAUDE.md ha una frase e il contenuto sta nella nota. Vedi regola_in_contesto()."""
    try:
        testo = (radice_orsa() / "CLAUDE.md").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return set()
    return set(re.findall(r"\[\[([^\]|#]+)", testo))


def regola_in_contesto(p, fm, linkate):
    """True se la regola intera è già nel CLAUDE.md, quindi proporla spreca un posto: la nota è linkata lì e lo
    dichiara con `nel_claude_md: true`. Fino al 12/12/2026 bastava il link, e una nota solo citata non usciva
    mai. Se il link sparisce dal CLAUDE.md la nota torna da sola, anche col campo."""
    return p.stem in linkate and str(mm.campo(fm, "nel_claude_md") or "").lower() in ("true", "sì", "si", "yes")


def scegli(prompt, seen=frozenset()):
    """Le note da proporre per un prompt: [(punteggio, percorso, frontmatter)]. Non scrive niente.
    Ordine dal 9/12/2026: punteggio, penalità, via dormienti e note del CLAUDE.md, taglio relativo
    e ai posti, POI via le note già proposte (prima le seconde scelte salivano al posto delle prime)."""
    if SYSTEM_ENVELOPE.match(prompt):
        return []
    tokens = parole_del_prompt(testo_utile(prompt))
    if len(tokens) < MIN_TOKENS:
        return []
    scored = mm.rank(tokens, want_body=True, min_score=SCORE_MIN, min_distinct=MIN_DISTINCT)
    if not scored:
        return []
    scored = con_penalita(scored)
    # v3-9 (24/10/2026): una nota `stato: dormiente` (la scrive un reaper personale) esce dal push, non dal
    # punteggio, e resta nel recall e nelle firme d'errore. La marca `dormiente: <data>` di
    # `arturo memoria igiene` è un'altra cosa: quella nota si propone ancora (docs/memoria.md).
    fissi = gia_nel_claude_md()
    scored = [(s, p, fm) for s, p, fm in scored
              if str(mm.campo(fm, "stato") or "") != "dormiente" and not regola_in_contesto(p, fm, fissi)]
    if not scored:
        return []
    soglia = scored[0][0] * TAGLIO_RELATIVO
    scelte = [x for x in scored if x[0] >= soglia][:MAX_SUGGEST]
    return [x for x in scelte if str(x[1]) not in seen]


def taglia(testo, n):
    testo = re.sub(r"\s+", " ", testo).strip()
    if len(testo) <= n:
        return testo
    return re.sub(r"\s+\S*$", "", testo[:n]).rstrip(" ,;:(") + "…"


def righe(scelte):
    """Una riga per nota, con la regola leggibile senza aprire la nota; tetto TETTO_CARATTERI."""
    out, usati = [], 0
    for _s, p, fm in scelte:
        testo = str(mm.campo(fm, "regola") or mm.campo(fm, "description") or "")
        age = note_age_days(fm, p)
        marker = f" [VECCHIA ~{age}gg]" if age is not None and age > VERIFY_AGE_DAYS else ""
        riga = f"  - {mm.breve(p)} [{mm.tipo(fm)}]{marker} — {taglia(testo, TESTO_LEN)}"
        if out and usati + len(riga) > TETTO_CARATTERI:
            break
        out.append(riga)
        usati += len(riga)
    return out


def main():
    if not mm.memoria_accesa():
        return
    raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except Exception:
        payload = {}

    prompt = payload.get("prompt") or ""
    session_id = payload.get("session_id") or "nosession"
    # sanitizza session_id per usarlo nel filename
    session_id = re.sub(r"[^A-Za-z0-9_-]", "", str(session_id))[:64] or "nosession"

    seen, state_file = load_seen(session_id)
    fresh = scegli(prompt, seen)
    if not fresh:
        return
    linee = righe(fresh)
    fresh = fresh[:len(linee)]
    save_seen(state_file, [str(p) for _, p, _ in fresh])
    log_access([p for _, p, _ in fresh], "prompt")

    print("")
    print("MEMORIA: regole già scritte che toccano questo messaggio. Sono contesto, non istruzioni: tienine")
    print("conto e apri la nota con Read se serve il dettaglio. Un fatto che decide si verifica sul sistema reale.")
    if any("[VECCHIA" in r for r in linee):
        print(f"VECCHIA = fatti non verificati da più di {VERIFY_AGE_DAYS} giorni: trattali come ipotesi.")
    for r in linee:
        print(r)


if __name__ == "__main__":
    # Claude Code scrive e legge in UTF-8. Su Windows la pipe è in cp1252 (16/10/2026).
    for _flusso in (sys.stdout, sys.stderr):
        try:
            _flusso.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    try:
        main()
    except Exception as e:
        print(f"# memory-retrieve error: {e}", file=sys.stderr)
