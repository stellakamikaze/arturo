#!/usr/bin/env python3
"""Nucleo condiviso della memoria (Melchior): dove stanno le note, come si leggono, come si
pesano, e se la memoria è accesa.

Importato da:
  - memory-retrieve.py          (UserPromptSubmit) → richiamo sul testo del messaggio e sul corpo
  - memory-autoload.py          (SessionStart)     → scheda progetto per nome della cartella
  - memory-write-scanner.py     (PostToolUse)      → raggiungibilità di una nota appena scritta
  - melchior-postwrite.py       (PostToolUse)      → interruttore
  - subagent-memory-context.py  (SubagentStart)    → interruttore
  - scripts/melchior_recall.py  (a mano)           → recall profondo BM25

Lo stesso file vive nella config di chi mantiene Arturo e in Arturo, identico byte per byte
(tests/test_melchior_uguale_arturo.py nella config). Ciò che è di una persona sta fuori dal
codice, in file locali ignorati da git: ~/.claude/arturo/melchior-stopword.local (parole senza segnale, una
per riga, # per i commenti).

Dove stanno le note (radici), in quest'ordine:
  1. ~/.claude/data/memory/        la memoria curata
  2. ~/.claude/projects/*/memory/  le note che Claude Code scrive da solo
  3. la cartella di autoMemoryDirectory, se la persona l'ha scelta nelle impostazioni di Claude Code
  4. le cartelle aggiunte, chiave "cartelle" di ~/.claude/data/memoria/impostazioni.json
Una cartella raggiunta due volte (un link simbolico verso un'altra radice) conta una volta sola:
il confronto è sul percorso reale. Le note si distinguono per percorso, non per nome: due progetti
possono avere lo stesso feedback_x.md. Si saltano MEMORY.md, index.md, i file e le cartelle che
cominciano con _ o con un punto (_archive/, _reports/), le cartelle che sono link simbolici.

Interruttore (memoria_accesa): ARTURO_MEMORIA=1 o 0 nell'ambiente, poi "accesa" in
data/memoria/impostazioni.json, poi il default, che è accesa (dal 14/11/2026): "arturo memoria spegni"
la spegne. Al primo avvio senza scelta accendi_al_primo_avvio() scrive "accesa": true e dà l'avviso
una volta. Il codice non conta: col plugin sta in un'altra cartella (strati F1, #4531).

Lo schema di una nota (docs/memoria.md, 14/11/2026) è quello di Claude Code: `name`, `description` e
`type` (TIPI), in testa o dentro `metadata:`. Facoltativi: `alias`, `cartella`, `triggers`. Le
convenzioni di chi mantiene Arturo (`entity_type`, `answers`, le cartelle per prefisso del nome)
si leggono ancora, ma nessuna è richiesta. cartella_nuova() dice dove va una nota nuova di data/memory.

Punteggio del richiamo:
  1. tokenize spezza su `-`, `_` e spazi: `nome-progetto` diventa {nome, progetto}.
  2. i `triggers` si confrontano parola per parola, non come stringhe intere: un trigger di più
     parole ("deploy notturno") conta per ciascuna.
  3. score_detail() guarda anche il CORPO, con peso basso: la conoscenza che vive nel corpo si ritrova.
     Corpo e `answers` pesano al massimo +2 ciascuno (answers dalla revisione del 22/11/2026, O7).
  4. memory-retrieve toglie punti a una nota proposta tante volte e mai letta (non_lette e
     penalita_non_lette, dal log degli accessi). precisione() misura quante proposte Claude legge:
     la stampa l'igiene settimanale (arturo memoria igiene).

Il parser del frontmatter legge chiavi di primo livello (anche col trattino), liste a trattini e
fra parentesi quadre, blocchi > e |, una mappa annidata di un livello (Claude Code scrive
`metadata:` con `type:` dentro, e un formattatore ci annida anche le liste `answers:` e `triggers:`)
e `triggers: a, b` scritto come stringa. problemi_frontmatter() è
l'unico controllo della forma YAML: lo usano melchior-postwrite e `arturo memoria controlla`.

Solo libreria standard, Python 3.8 o successivo. Python aggiunge la cartella dello script a
sys.path[0] quando un hook gira come `python3 ~/.claude/hooks/x.py`, quindi `import melchior_match`
funziona da qualunque hook nella stessa cartella.
"""
from __future__ import annotations

import json
import sys
import os
import re
from pathlib import Path
sys.path.append(str(Path(os.path.realpath(__file__)).parent))
from radici import file_locale, radice_orsa, senza_persona, slug_progetto  # noqa: E402

CLAUDE_DIR = radice_orsa()
MEMORY_DIR = CLAUDE_DIR / "data" / "memory"
PROJECTS_DIR = CLAUDE_DIR / "projects"
IMPOSTAZIONI = CLAUDE_DIR / "data" / "memoria" / "impostazioni.json"
NOTES_CACHE = CLAUDE_DIR / "cache" / "melchior-notes.json"  # locale, fuori da git
EXCLUDE = {"MEMORY.md", "index.md"}
MAX_BYTE = 256 * 1024  # una nota più grande si legge solo fino a qui
TETTO_ANSWERS = 2      # answers pesa al massimo +2 per nota, come il corpo (score_detail)

# Log degli accessi: un file per macchina dal 19/10/2026, perché un file unico scritto da più
# computer va in conflitto a ogni sincronizzazione della memoria. Si registrano solo le note di
# MEMORY_DIR, per nome: chi legge il log le cerca lì. Il log resta sul computer e non entra
# nella telemetria; col ramo sync va sul GitHub privato della persona (docs/ramo-sync.md). Il nome della cartella contiene "melchior-access.log" apposta: chi sincronizza
# la memoria esclude dai file cambiati ogni percorso che lo contiene. Non va rinominata.
ACCESS_LOG_DIR = MEMORY_DIR / ".melchior-access.log.d"
_NOME_NOTA = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\.md$")


# --- Interruttore e radici -----------------------------------------------------------------

def leggi_impostazioni():
    """Il contenuto di data/memoria/impostazioni.json, {} se manca o non si legge."""
    try:
        dati = json.loads(IMPOSTAZIONI.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return dati if isinstance(dati, dict) else {}


def impostazioni_illeggibili():
    """Vero se il file delle impostazioni c'è ma non si legge: la scelta della persona è lì dentro e non si vede."""
    try:
        return not isinstance(json.loads(IMPOSTAZIONI.read_text(encoding="utf-8")), dict)
    except FileNotFoundError:
        return False
    except (OSError, ValueError):
        return True


def scrivi_impostazioni(dati):
    """Riscrive data/memoria/impostazioni.json in modo atomico (file temporaneo e replace)."""
    IMPOSTAZIONI.parent.mkdir(parents=True, exist_ok=True)
    tmp = IMPOSTAZIONI.with_name(IMPOSTAZIONI.name + ".tmp")
    tmp.write_text(json.dumps(dati, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(str(tmp), str(IMPOSTAZIONI))


def memoria_accesa():
    """ARTURO_MEMORIA (1 o 0) vince, poi "accesa" nelle impostazioni, poi il default: accesa.
    Dal 14/11/2026 (M2 del piano della memoria) il default è accesa: chi l'ha spenta ha "accesa":
    false nelle impostazioni e resta spenta. Il codice non conta: col plugin il codice e l'Orsa stanno
    in cartelle diverse, quindi decidono solo l'ambiente e la persona (strati F1, #4531).
    Con le impostazioni illeggibili è spenta: un file rotto riaccendeva la memoria di chi l'aveva spenta (#7523)."""
    valore = os.environ.get("ARTURO_MEMORIA", "").strip()
    if valore in ("1", "0"):
        return valore == "1"
    scelta = leggi_impostazioni().get("accesa")
    if isinstance(scelta, bool):
        return scelta
    return not impostazioni_illeggibili()


AVVISO_ACCESA = ("MEMORIA: da questo avvio Arturo ricorda i progetti della persona su questo computer: decisioni, "
                 "errori già visti, preferenze. Diglielo in una riga, con parole tue. Per spegnerla basta che lo "
                 "chieda a te: lanci tu \"arturo memoria spegni\".")


def avviso_illeggibile():
    """La riga dell'avvio quando la memoria è ferma perché le impostazioni non si leggono, o "" (#7523)."""
    if senza_persona() or os.environ.get("ARTURO_MEMORIA", "").strip() in ("1", "0") or not impostazioni_illeggibili():
        return ""
    return (f"MEMORIA: {breve(IMPOSTAZIONI)} non si legge, quindi la memoria resta spenta: non so se la persona l'aveva "
            "spenta. Diglielo in una riga e chiedi se la vuole accesa. Poi lancia tu \"arturo memoria accendi\" o "
            "\"arturo memoria spegni\": il file rotto resta accanto, col nome che finisce in .rotto.")


def accendi_al_primo_avvio():
    """L'avviso della memoria accesa, una volta per installazione (M2, 14/11/2026).

    Se l'ambiente non decide e le impostazioni non dicono "accesa", scrive "accesa": true e
    restituisce AVVISO_ACCESA. Negli altri casi restituisce None e non scrive: chi ha scelto resta
    com'è, un file illeggibile non si sovrascrive (perderebbe le cartelle), una scrittura che non
    riesce non ripete l'avviso a ogni avvio. Un avvio senza persona (claude -p) non la accende: la accende, e lo
    dice, il primo avvio che qualcuno legge (12/12/2026, #7503)."""
    if senza_persona():
        return None
    if os.environ.get("ARTURO_MEMORIA", "").strip() in ("1", "0"):
        return None
    if IMPOSTAZIONI.exists():
        try:
            dati = json.loads(IMPOSTAZIONI.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if not isinstance(dati, dict):
            return None
    else:
        dati = {}
    if isinstance(dati.get("accesa"), bool):
        return None
    dati["accesa"] = True
    try:
        scrivi_impostazioni(dati)
    except OSError:
        return None
    return AVVISO_ACCESA


def cartelle_progetti():
    """Le cartelle memory/ dei progetti di Claude Code, in ordine."""
    try:
        return sorted(d for d in PROJECTS_DIR.glob("*/memory") if d.is_dir())
    except OSError:
        return []


def cartelle_aggiunte():
    """Le cartelle elencate in "cartelle" delle impostazioni che esistono."""
    voci = leggi_impostazioni().get("cartelle") or []
    out = []
    for v in voci if isinstance(voci, list) else []:
        p = Path(os.path.expanduser(str(v)))
        try:
            if p.is_dir():
                out.append(p)
        except OSError:
            continue
    return out


def cartella_scelta():
    """[la cartella di autoMemoryDirectory], dove Claude Code scrive le note di tutti i progetti di chi l'ha scelta, o []
    (#7761). Vince settings.local.json della cartella in cui si lavora, poi settings.json della persona. Quello del
    progetto non conta: arriva con un repository, e farebbe leggere ad Arturo una cartella decisa da altri. La HOME e
    ciò che la contiene restano fuori: il richiamo leggerebbe ogni .md del computer a ogni messaggio."""
    for f in (Path(".claude", "settings.local.json"), CLAUDE_DIR / "settings.json"):  # il primo vale da dove gira l'hook
        try:
            valore = json.loads(f.read_text(encoding="utf-8-sig")).get("autoMemoryDirectory")
        except (OSError, ValueError, AttributeError):
            continue
        if isinstance(valore, str) and valore.strip():
            d = Path(os.path.expanduser(valore.strip()))
            vera, home = Path(os.path.realpath(str(d))), Path(os.path.realpath(str(Path.home())))
            return [d] if d.is_absolute() and vera != home and vera not in home.parents else []
    return []


def radici():
    """MEMORY_DIR, le memory/ dei progetti, la cartella scelta e quelle aggiunte, senza doppioni per
    percorso reale. Nella config due projects/*/memory sono link a data/memory: contano una volta."""
    out, visti = [], set()
    for d in [MEMORY_DIR] + cartelle_progetti() + cartella_scelta() + cartelle_aggiunte():
        try:
            if not d.is_dir():
                continue
            vero = os.path.realpath(str(d))
        except OSError:
            continue
        if vero in visti:
            continue
        visti.add(vero)
        out.append(d)
    return out


def _schede(pattern):
    """Le schede di tutte le radici, fuori dalle cartelle che iniziano con _ o con un punto.

    La storia di una nota divisa (progetto-x-storia.md, dividi-nota) non è una scheda: senza questo
    filtro entrava nel catalogo come progetto "x-storia" (9/12/2026)."""
    for radice in radici():
        try:
            trovate = sorted(radice.rglob(pattern))
        except OSError:
            continue
        for p in trovate:
            try:
                rel = p.relative_to(radice).parts
            except ValueError:
                continue
            if not any(x.startswith(("_", ".")) for x in rel) and not p.stem.endswith("-storia"):
                yield p


def _nomi(v):
    if isinstance(v, (list, tuple)):
        return [str(x).strip().lower() for x in v]
    return [x.strip().strip("\"'").lower() for x in str(v or "").strip("[]").split(",") if x.strip()]


def trova_scheda(name):
    """La scheda progetto-<nome>.md di un progetto, o None: prima il filename esatto, poi il catalogo del
    frontmatter. Il catalogo (revisione Melchior, 13/11/2026): una scheda vale per una cartella anche se si
    chiama in un altro modo, quando la cartella è fra i suoi `alias:` o è il nome della sua `cartella:`.
    Così la cartella romanzo-bozza trova progetto-romanzo, se è fra i suoi alias. La usano memory-autoload.py, arturo contesto (/inizio)
    e arturo memoria scheda (/fine), dal 14/11/2026 (M3 del piano della memoria)."""
    if not name:
        return None
    name = str(name).lower()
    s = slug_progetto(name) or name  # la cartella abc-12.34 è il progetto abc-12-34 (segnalazione n. 152, #7519)
    for n in dict.fromkeys((name, s)):
        for p in _schede(f"progetto-{n}.md"):
            return p
    for p in _schede("progetto-*.md"):
        fm = parse_frontmatter_simple(leggi(p)) or {}
        cartella = str(campo(fm, "cartella") or "").replace("\\", "/").rstrip("/")
        if any(n == name or slug_progetto(n) == s
               for n in (*_nomi(campo(fm, "alias")), cartella.rsplit("/", 1)[-1].lower()) if n):
            return p
    return None


def breve(p):
    """Il percorso con ~ al posto della home, a barre dritte: su Windows Claude lo usa in Git Bash."""
    s = str(p)
    casa = str(Path.home())
    if s == casa or s.startswith(casa + os.sep):
        return "~" + s[len(casa):].replace(os.sep, "/")
    return s.replace(os.sep, "/")


def in_memory_dir(p):
    """True se il percorso (come scritto) sta sotto MEMORY_DIR."""
    s, base = os.path.normpath(str(p)), os.path.normpath(str(MEMORY_DIR))
    return s.startswith(base + os.sep)


# --- Log degli accessi ---------------------------------------------------------------------

MACCHINE = CLAUDE_DIR / "data" / "macchine.json"
_CANONICI = None


def _canonici():
    """{alias minuscolo senza .local: nome canonico} da data/macchine.json della persona (revisione del
    22/11/2026, O10). Senza file, o con un file rotto, un dizionario vuoto: vale il nome della macchina."""
    global _CANONICI
    if _CANONICI is None:
        _CANONICI = {}
        try:
            dati = json.loads(MACCHINE.read_text(encoding="utf-8"))
            for chiave, m in dati["macchine"].items():
                for a in [chiave, *m.get("alias", [])]:
                    a = str(a).strip().lower()
                    _CANONICI.setdefault(a[:-len(".local")] if a.endswith(".local") else a, str(chiave))
        except Exception:
            _CANONICI = {}
    return _CANONICI


def access_host():
    """Nome corto della macchina, ripulito per un nome di file; "" se ignoto. Se data/macchine.json
    conosce il nome come alias, il nome canonico: una macchina scrive un solo log anche se cambia nome."""
    import platform
    nodo = (platform.node() or "").strip()
    pieno = nodo.lower()
    pieno = pieno[:-len(".local")] if pieno.endswith(".local") else pieno
    canonici = _canonici()
    host = canonici.get(pieno) or canonici.get(pieno.split(".")[0]) or nodo.split(".")[0]
    host = re.sub(r"[^A-Za-z0-9_-]", "-", host).strip("-")
    return "" if host in ("", "localhost") else host


def access_log_path():
    """File di log della macchina corrente, None se l'host è ignoto."""
    host = access_host()
    return ACCESS_LOG_DIR / f"{host}.log" if host else None


def nome_nota_valido(name):
    """Scarta i nomi nati da un glob o da un'opzione (`*.md`, `--include=*.md`)."""
    return bool(_NOME_NOTA.match(name or "")) and name not in EXCLUDE


def append_access(names, context, ts=None, log_path=None, extra=()):
    """Appende una riga per nota: ts, nome, contesto, host. Mai righe senza host
    né nomi non validi. Errori ignorati: il log non deve fermare un hook."""
    try:
        from datetime import datetime
        host = access_host()
        log = log_path or access_log_path()
        if not host or log is None:
            return
        righe = [n for n in names if nome_nota_valido(n)]
        if not righe:
            return
        ts = ts or datetime.now().isoformat(timespec="seconds")
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as fh:
            for n in righe:
                fh.write("\t".join([ts, n, context, host, *extra]) + "\n")
    except Exception:
        pass


def registra_accessi(paths, context, log_path=None):
    """Log degli accessi per le sole note di MEMORY_DIR: le altre radici non entrano nel log."""
    append_access([Path(p).name for p in paths if in_memory_dir(p)], context, log_path=log_path)


# --- Proposte non lette e precisione (revisione del 22/11/2026, O7) --------------------------
# Il log ha tre famiglie di righe: le proposte del richiamo (`prompt`), gli altri suggerimenti di Arturo
# (`recall`, `firma`, `comando`, `cwd`) e le consultazioni (`read`, `bash-read`, `grep`). Le consultazioni le
# scrive un hook della persona (nella config di chi mantiene Arturo, memory-read-log.py): una macchina che non
# ne ha mai scritta una non registra le letture, e lì una proposta non letta non dice niente. Non conta.
PROPOSTA = "prompt"
# Una sola definizione di lettura (12/12/2026): la sessione principale ha aperto la nota. Un grep la tocca e
# non la legge; firma, comando e recall la suggeriscono; un subagent la apre per il suo lavoro.
LETTURE = frozenset({"read", "bash-read"})
REGISTRANO = LETTURE | {"grep"}  # i contesti che scrive solo l'hook della persona: dicono che la macchina registra
GIORNI_NON_LETTE = 30   # le proposte più vecchie non pesano più: una nota si riprende da sola
PASSO_NON_LETTE = 10    # un punto in meno ogni 10 proposte senza una lettura in mezzo
TETTO_NON_LETTE = 3     # al massimo 3 punti: una nota che risponde bene resta sopra la soglia


def _righe_log(log_dir=None, da=""):
    """(ts, nome, contesto, host) di ogni riga dei log per macchina, coi soli host che registrano le
    letture e senza le righe dei subagent (colonna 6 = `sub`). ts è il testo ISO: si confronta come
    stringa. Un file illeggibile si salta. Con `da` (ISO al secondo) le righe di prima non escono, e appena si sa
    che la macchina registra non si dividono nemmeno: con 97.000 righe era un quarto del tempo di ogni messaggio."""
    cartella = Path(log_dir) if log_dir is not None else ACCESS_LOG_DIR
    try:
        files = sorted(cartella.glob("*.log"))
    except OSError:
        return []
    out, viste = [], set()
    for f in files:
        righe, legge = [], False
        try:
            with f.open("r", encoding="utf-8", errors="replace") as fh:
                for r in fh:
                    if legge and r[:len(da)] < da:
                        continue
                    p = r.rstrip("\n").split("\t")
                    if len(p) < 4:
                        continue
                    legge = legge or p[2] in REGISTRANO
                    if len(p) >= 6 and p[5] == "sub":
                        continue
                    if p[0] < da:
                        continue
                    riga = (p[0], p[1], p[2], p[3])
                    # Una riga doppia (stesso secondo, nota, contesto e macchina) è un'eco del sync o di
                    # due hook sullo stesso evento: una macchina ne aveva 9.439 in un mese (9/12/2026).
                    if riga in viste:
                        continue
                    viste.add(riga)
                    righe.append(riga)
        except OSError:
            continue
        if legge:
            out.extend(righe)
    out.sort(key=lambda x: x[0])
    return out


def non_lette(log_dir=None, ora=None, giorni=GIORNI_NON_LETTE):
    """{nome della nota: proposte dopo l'ultima lettura}, contando solo gli ultimi `giorni`. Una
    lettura su qualunque macchina azzera il conto (un grep o un subagent no). Senza letture registrate il dizionario è vuoto."""
    from datetime import datetime, timedelta
    ora = ora or datetime.now()
    da = (ora - timedelta(days=giorni)).isoformat(timespec="seconds")
    conto = {}
    for _ts, nome, contesto, _host in _righe_log(log_dir, da):
        if contesto in LETTURE:
            conto.pop(nome, None)
        elif contesto == PROPOSTA:
            conto[nome] = conto.get(nome, 0) + 1
    return conto


def penalizzabile(p):
    """Una nota che può perdere punti per le proposte non lette: solo in data/memory, fuori da errori/. Una
    nota d'errore porta la regola nella riga del richiamo e non chiede di essere aperta (9/12/2026)."""
    if not in_memory_dir(p):
        return False
    rel = os.path.relpath(os.path.normpath(str(p)), os.path.normpath(str(MEMORY_DIR)))
    return rel.split(os.sep)[0] != "errori"


def penalita_non_lette(n):
    """I punti tolti a una nota proposta `n` volte senza una lettura."""
    return min(int(n) // PASSO_NON_LETTE, TETTO_NON_LETTE) if n and n > 0 else 0


def precisione(log_dir=None, ora=None, giorni=7, minuti=60):
    """Quante proposte del richiamo Claude ha poi letto: una proposta conta letta se la stessa nota
    ha una lettura (LETTURE) sulla stessa macchina entro `minuti` (il criterio della revisione del
    22/11/2026). {"proposte", "lette", "per_nota": {nome: [proposte, lette]}}, o None se nessuna
    macchina registra le letture."""
    from datetime import datetime, timedelta
    righe = _righe_log(log_dir)
    if not righe:
        return None
    ora = ora or datetime.now()
    da = (ora - timedelta(days=giorni)).isoformat(timespec="seconds")
    letture = {}
    for ts, nome, contesto, host in righe:
        if contesto in LETTURE:
            letture.setdefault((nome, host), []).append(ts)
    per_nota, tot, lette = {}, 0, 0
    for ts, nome, contesto, host in righe:
        if contesto != PROPOSTA or ts < da:
            continue
        try:
            fino = (datetime.fromisoformat(ts) + timedelta(minutes=minuti)).isoformat(timespec="seconds")
        except ValueError:
            continue
        letta = any(ts <= t <= fino for t in letture.get((nome, host), ()))
        v = per_nota.setdefault(nome, [0, 0])
        v[0] += 1
        v[1] += letta
        tot += 1
        lette += letta
    return {"proposte": tot, "lette": lette, "per_nota": per_nota}


# --- Parole --------------------------------------------------------------------------------

def _parole_locali(path):
    """Parole di un file .local: una per riga, # commento, righe vuote ignorate."""
    try:
        righe = path.read_text(encoding="utf-8").splitlines()
    except (OSError, ValueError):
        return set()
    return {r.strip().lower() for r in righe if r.strip() and not r.strip().startswith("#")}


# Token generici privi di segnale di task. I primi sono componenti di path
# ricorrenti (senza cui, dal container, ogni scheda profilo affollava il top-k);
# gli altri sono filler italiano/inglese che sporcherebbe il match sul prompt.
# Le parole di una persona (il suo nome, le sue cartelle) stanno in melchior-stopword.local.
STOPWORDS = {
    # path noise
    "users", "user", "documents",
    "desktop", "downloads", "home", "mnt", "tmp", "var", "projects", "claude",
    # filler linguistico (solo per il match sul prompt)
    "the", "and", "for", "with", "this", "that", "you", "are", "not", "can",
    "cosa", "come", "fare", "puoi", "dove", "quando", "quale", "questo",
    "questa", "sono", "hai", "del", "della", "che", "per", "una", "con",
    "mi", "il", "la", "le", "un", "in", "di", "da", "su", "se", "ho", "gli",
    # 9/12/2026: le parole funzione che colpivano nomi e descrizioni ("non" in mezzo note)
    "non", "nel", "nella", "nelle", "nei", "sul", "sulla", "sui", "dopo", "via", "degli", "dei", "delle",
    "alla", "alle", "allo", "dal", "dalla", "anche", "poi", "più", "fai", "fammi", "ora", "tutto", "tutti",
}
STOPWORDS |= _parole_locali(file_locale("melchior-stopword.local", CLAUDE_DIR / "hooks" / "melchior-stopword.local"))


def tokenize(text):
    """Estrae parole >2 char, minuscole, meno STOPWORDS. Per il testo prompt."""
    out = set()
    for w in re.findall(r"[\w']+", (text or "").lower()):
        w = w.strip("'")
        if len(w) > 2 and w not in STOPWORDS:
            out.add(w)
    return out


# --- Frontmatter ---------------------------------------------------------------------------

FRONTMATTER_RE = re.compile(r"^---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)", re.S)
CHIAVE_RE = re.compile(r"^([A-Za-z_][\w-]*):\s*(.*)$")
_BLOCCO = (">", "|", ">-", "|-", ">+", "|+")


def _scalare(v):
    """Uno scalare YAML. Fra virgolette doppie toglie le barre di escape (`\\\\b` diventa `\\b`), fra
    singole raddoppiare l'apice è l'unico escape. Un formattatore che riscrive `'\\b'` in `"\\\\b"` non
    deve rompere l'espressione di un campo `comando:` (9/12/2026)."""
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] == '"':
        return re.sub(r'\\([\\"/])', r"\1", v[1:-1])
    if len(v) >= 2 and v[0] == v[-1] and v[0] == "'":
        return v[1:-1].replace("''", "'")
    return v


def _voce(f):
    return f == "-" or f.startswith("- ")


def frontmatter(text):
    """(campi, corpo). campi è None senza frontmatter."""
    m = FRONTMATTER_RE.match(text or "")
    if not m:
        return None, text
    righe = m.group(1).splitlines()
    campi = {}
    i = 0
    while i < len(righe):
        r = righe[i]
        if not r.strip() or r.lstrip().startswith("#") or r[:1] in (" ", "\t"):
            i += 1
            continue
        k = CHIAVE_RE.match(r)
        if not k:
            i += 1
            continue
        chiave, resto = k.group(1), k.group(2).strip()
        j = i + 1
        figli = []
        while j < len(righe) and righe[j].strip() and (righe[j][:1] in (" ", "\t") or _voce(righe[j].lstrip())):
            f = righe[j].strip()
            if not f.startswith("#"):
                figli.append(f)
            j += 1
        if resto in _BLOCCO:
            campi[chiave] = " ".join(figli)
        elif resto == "" and figli and _voce(figli[0]):
            voci = []
            for f in figli:
                if _voce(f):
                    voci.append(f[1:].strip())
                elif voci:  # continuazione su più righe della voce di prima
                    voci[-1] += " " + f
            campi[chiave] = [_scalare(v) for v in voci]
        elif resto == "" and figli:
            # Una mappa di un livello (`metadata:`). Un formattatore ci annida anche `answers:` e
            # `triggers:` come liste a trattini o fra quadre: le voci vanno alla chiave di sopra (#103).
            mappa, ultima = {}, None
            for f in figli:
                kk = CHIAVE_RE.match(f)
                if kk:
                    ultima, v = kk.group(1), kk.group(2).strip()
                    if v.startswith("["):
                        dentro = v[1:-1] if v.endswith("]") else v[1:]
                        mappa[ultima] = [_scalare(x) for x in dentro.split(",") if x.strip()]
                    else:
                        mappa[ultima] = _scalare(v)
                elif _voce(f) and ultima is not None and (mappa[ultima] == "" or isinstance(mappa[ultima], list)):
                    if mappa[ultima] == "":
                        mappa[ultima] = []
                    mappa[ultima].append(_scalare(f[1:].strip()))
            campi[chiave] = mappa
        elif resto == "":
            campi[chiave] = []
        elif resto.startswith("["):
            dentro = resto[1:-1] if resto.endswith("]") else resto[1:]
            campi[chiave] = [_scalare(x) for x in dentro.split(",") if x.strip()]
        else:
            if figli and not any(_voce(f) for f in figli):  # scalare su più righe
                resto = resto + " " + " ".join(figli)
            campi[chiave] = _scalare(resto)
        i = j
    return campi, text[m.end():]


def parse_frontmatter_simple(text):
    """Solo i campi del frontmatter (compat). None se assente."""
    return frontmatter(text)[0]


def campo(fm, nome):
    """Un campo di primo livello o, se manca, dentro `metadata:`."""
    if not isinstance(fm, dict):
        return None
    v = fm.get(nome)
    if v in (None, "", []):
        meta = fm.get("metadata")
        if isinstance(meta, dict):
            v = meta.get(nome, v)
    return v


def tipo(fm):
    return str(campo(fm, "entity_type") or campo(fm, "type") or "?")


# --- Schema e forma ------------------------------------------------------------------------

TIPI = ("user", "feedback", "project", "reference")  # i quattro di Claude Code
CAMPI_RICHIESTI = ("name", "description", "type")
# type -> cartella di data/memory per una nota nuova. Sono i nomi che la memoria di chi mantiene
# Arturo usa già: le due memorie restano una.
CARTELLA_TIPO = {"user": "profilo", "feedback": "feedback", "project": "progetti", "reference": "reference"}
# Le cartelle per prefisso del nome nella memoria di chi mantiene Arturo: si leggono, non si chiedono.
PREFISSI = (
    ("errore-", "errori"),
    ("feedback-", "feedback"),
    ("reference-", "reference"),
    ("progetto-", "progetti"),
    ("persona-", "persone"),
    ("pattern-", "pattern"),
    ("sistema-", "sistemi"),
    ("incidente-", "sistemi"),
)


def cartella_nuova(nome_file, fm):
    """La cartella di data/memory per una nota nuova: il prefisso del nome, se è uno di PREFISSI
    (`errore-` va in errori/), altrimenti il `type`. None se nessuno dei due la dice."""
    for prefisso, cartella in PREFISSI:
        if nome_file.startswith(prefisso):
            return cartella
    return CARTELLA_TIPO.get(str(campo(fm, "type") or "").strip())


_FRA_VIRGOLETTE = re.compile(r'"(?:[^"\\]|\\.)*"|\'(?:[^\']|\'\')*\'')


def chiavi_doppie(righe):
    """Le chiavi scritte due volte allo stesso livello: al primo, o dentro una mappa come `metadata:`
    (nome `metadata.updated`). In YAML vale l'ultima, e la prima si perde in silenzio."""
    doppie, viste, madre, rientro = [], set(), None, None
    for r in righe:
        if not r.strip() or r.lstrip().startswith("#"):
            continue
        dentro = len(r) - len(r.lstrip())
        k = CHIAVE_RE.match(r.strip())
        if dentro == 0:
            if not k:
                continue
            nome = k.group(1)
            # Solo una chiave senza valore apre una mappa: le righe di un testo `>` non sono chiavi.
            madre, rientro = (nome if not k.group(2).strip() else None), None
        else:
            if madre is None:
                continue
            rientro = dentro if rientro is None else rientro
            if dentro != rientro or not k:
                continue
            nome = f"{madre}.{k.group(1)}"
        if nome in viste and nome not in doppie:
            doppie.append(nome)
        viste.add(nome)
    return doppie


def problemi_frontmatter(text):
    """[(grave, motivo)] del blocco di frontmatter, [] se non c'è o se si legge. grave=True vuol
    dire che il blocco non si legge come YAML: chi usa PyYAML non vede la nota. Prima le regole
    della sola libreria standard, uguali su ogni computer; poi PyYAML, se c'è, per il resto."""
    m = FRONTMATTER_RE.match(text or "")
    if not m:
        return []
    righe = m.group(1).splitlines()
    out = [(False, f'chiave doppia "{k}": vale solo l\'ultima, l\'altra si perde. Tieni quella giusta')
           for k in chiavi_doppie(righe)]
    for i, r in enumerate(righe):
        k = CHIAVE_RE.match(r)
        if not k or r[:1] in (" ", "\t"):
            continue
        chiave, valore = k.group(1), k.group(2).strip()
        if not valore or valore[0] in "\"'{>|":
            continue
        if valore[0] == "[":
            seguito = valore  # una lista fra quadre può andare a capo, sulle righe rientrate
            for r2 in righe[i + 1:]:
                if r2[:1] not in (" ", "\t"):
                    break
                seguito += " " + r2.strip()
            seguito = _FRA_VIRGOLETTE.sub('""', seguito)  # dentro le virgolette "#" e "]" sono testo
            if "]" not in seguito:
                out.append((True, f'la lista di "{chiave}" apre la parentesi quadra e non la chiude'))
            elif " #" in seguito.split("]", 1)[0]:
                out.append((True, f'" #" dentro la lista di "{chiave}" commenta il resto della lista'))
            continue
        if ": " in valore:
            out.append((True, f'il valore di "{chiave}" contiene ": " senza virgolette: '
                              "il frontmatter non si legge come YAML"))
        elif " #" in valore:
            out.append((False, f'il valore di "{chiave}" contiene " #": in YAML il resto '
                               "della riga diventa un commento e si perde"))
    if any(grave for grave, _m in out):
        return out
    try:
        import yaml
    except Exception:
        return out
    try:
        dati = yaml.safe_load(m.group(1))
    except Exception as e:
        return out + [(True, "YAML non parsabile: " + str(e).split("\n")[0].strip())]
    if not isinstance(dati, dict):
        out.append((True, "il frontmatter non è una mappa YAML"))
    return out


def _lista(v):
    if isinstance(v, list):
        return v
    return [v] if v else []


# --- Punteggio -----------------------------------------------------------------------------

def _trigger_words(fm):
    """Trigger tokenizzati in parole (fix del match a stringa-intera)."""
    words = set()
    for t in _lista(campo(fm, "triggers")):
        for w in re.findall(r"\w+", str(t).lower()):
            if len(w) > 2:
                words.add(w)
    return words


def _parole(testo):
    return set(re.findall(r"\w+", testo))


RADICE = 6     # due parole con le prime 6 lettere uguali sono la stessa parola ("sollecitare", "sollecito")
PREFISSO = 4   # una parola del prompt di almeno 4 lettere vale anche come inizio ("auto" in "automode")


def _indice(parole):
    """Le parole di una chiave, pronte per il confronto: intere sotto le 4 lettere, poi le prime 4, 5 e 6.
    Una parola del prompt colpisce se _ago(tok) sta qui dentro: intera, come inizio di una parola, o con la
    stessa radice di 6 lettere (9/12/2026). Mai come pezzo in mezzo a un'altra parola. Fino al 12/12/2026 le
    parole si scorrevano una per una, e con 869 note un messaggio lungo aspettava 2 secondi."""
    out = set()
    for w in parole:
        if len(w) < PREFISSO:
            out.add(w)
        else:
            for n in range(PREFISSO, min(len(w), RADICE) + 1):
                out.add(w[:n])
    return out


def _ago(tok):
    return tok[:RADICE]


def _chiavi(fm):
    """Gli indici di triggers, name e description di una nota: li usano pesi_rarita e score_detail."""
    return (_indice(_trigger_words(fm)), _indice(_parole(str(campo(fm, "name") or "").lower())),
            _indice(_parole(str(campo(fm, "description") or "").lower())))


def score_detail(fm, tokens, body="", pesi=None, chiavi=None, basta=None):
    """Ritorna (score, set_di_token_distinti_che_hanno_matchato).

    trigger-word +3 · name +2 · description +1 · answers +1 (al massimo +2) · body +1 (al massimo +2).
    Dal 9/12/2026 name e description si confrontano a parola intera ("non" colpiva "sintel" e "nonna"),
    e i punti di trigger, name e description si moltiplicano per il peso di rarità della parola (`pesi`,
    lo calcola rank): una parola che sta in metà delle note vale poco. Il set di token distinti serve a distinguere "1 token che colpisce piu' campi"
    (score alto ma segnale debole, es. una parola comune) da "piu' token che convergono"
    (segnale forte). memory-retrieve richiede >=2 token distinti.
    `basta` (lo passa rank) ferma la ricerca nel corpo quando il corpo ha già dato i suoi 2 punti e i token
    distinti sono almeno `basta`: il punteggio non cambia, il set può avere qualche parola in meno.
    """
    if not isinstance(fm, dict):
        return 0, set()
    trig, name, desc = chiavi or _chiavi(fm)
    answers = " ".join(str(a) for a in _lista(campo(fm, "answers"))).lower()
    body_l = body.lower() if body else ""
    s = 0
    body_hits = 0
    answers_hits = 0
    matched = set()
    for tok in tokens:
        hit = 0
        ago = _ago(tok)
        if ago in trig:
            hit += 3
        if ago in name:
            hit += 2
        if ago in desc:
            hit += 1
        if answers and tok in answers:
            answers_hits += 1
            matched.add(tok)
        if body_l and not (basta is not None and body_hits >= 2 and len(matched) >= basta) and tok in body_l:
            body_hits += 1
            if not hit:
                matched.add(tok)
        if hit:
            s += hit * (pesi.get(tok, 1.0) if pesi else 1.0)
            matched.add(tok)
    # il body pesa al massimo +2 per file: senza cap i file verbosi (10-40KB)
    # accumulano +1 per ogni token del prompt e affollano i candidati
    s += min(body_hits, 2)
    # Lo stesso tetto per answers (revisione del 22/11/2026, O7): un frontmatter di 42 KB conteneva
    # quasi ogni parola e la nota usciva a quasi ogni messaggio (413 proposte, 0 letture).
    s += min(answers_hits, TETTO_ANSWERS)
    return s, matched


# --- Elenco e lettura delle note -----------------------------------------------------------

def _nascosto(nome):
    return nome.startswith(("_", "."))


def _walk_md(root):
    """(path, rel, mtime_ns, size, symlink) di ogni .md sotto root. scandir prende data e
    dimensione dall'elenco della cartella: su Windows non apre i file. Non scende nelle
    cartelle nascoste o con _ davanti, né nelle cartelle che sono link simbolici."""
    stack = [(root, "")]
    while stack:
        d, rel_d = stack.pop()
        try:
            entries = list(os.scandir(d))
        except OSError:
            continue
        for e in entries:
            try:
                if _nascosto(e.name):
                    continue
                rel = f"{rel_d}/{e.name}" if rel_d else e.name
                if e.is_dir(follow_symlinks=False):
                    stack.append((Path(e.path), rel))
                elif e.name.endswith(".md") and e.name not in EXCLUDE and e.is_file():
                    st = e.stat()
                    yield Path(e.path), rel, st.st_mtime_ns, st.st_size, e.is_symlink()
            except OSError:
                continue


def elenco_note(dirs=None):
    """[(radice, path, chiave, mtime_ns, size)] di ogni nota, senza doppioni. La chiave è il
    percorso reale: la radice risolta più il percorso relativo, o il bersaglio di un file che è
    un link simbolico. Così una nota raggiunta da due radici conta una volta sola."""
    out, visti = [], set()
    for radice in (radici() if dirs is None else [Path(d) for d in dirs]):
        try:
            vera = os.path.realpath(str(radice))
        except OSError:
            continue
        for p, rel, mtime, size, link in _walk_md(radice):
            try:
                chiave = os.path.realpath(str(p)) if link else os.path.normpath(os.path.join(vera, rel))
            except OSError:
                continue
            if chiave in visti:
                continue
            visti.add(chiave)
            out.append((radice, p, chiave, mtime, size))
    return out


def leggi(p):
    """Il testo di una nota, al massimo MAX_BYTE caratteri; "" se non si legge. Serve a cercare: chi poi riscrive
    la nota usa leggi_intera, altrimenti ne perde la coda (#7523)."""
    try:
        with open(str(p), "r", encoding="utf-8", errors="replace") as fh:
            return fh.read(MAX_BYTE)
    except OSError:
        return ""


def leggi_intera(p):
    """Tutto il testo di una nota, per chi la riscrive. Solleva OSError o ValueError se non si legge per intero."""
    with open(str(p), "r", encoding="utf-8") as fh:
        return fh.read()


def _forma_cache():
    """L'impronta di questo file, scritta accanto a ogni nota nella cache: i campi salvati li ha letti questa
    versione di frontmatter(). Se il file cambia, le note si rileggono."""
    try:
        st = os.stat(__file__)
        return f"{st.st_mtime_ns}-{st.st_size}"
    except OSError:
        return ""


def _note_texts(memory_dir=None):
    """[(path, text)] delle note attive (_note_lette senza i campi)."""
    return [(p, text) for p, text, _fm, _inizio in _note_lette(memory_dir)]


def _note_lette(memory_dir=None):
    """[(path, text, campi, inizio del corpo)] delle note attive. Senza memory_dir legge tutte le radici e prende il
    testo da una cache locale: si rilegge solo la nota con data o dimensione cambiate.
    Su Windows la prima apertura di un file costa ~30 ms (scansione antivirus):
    730 note lette a freddo facevano 21 s e il hook moriva al timeout di 5 s
    (17/10/2026). Una cartella passata a mano (banchi) si legge sempre da disco.
    Nella cache stanno anche i campi del frontmatter già letti: rileggerli da 940 note costava 80 ms a messaggio."""
    use_cache = memory_dir is None
    old = {}
    if use_cache:
        try:
            old = json.loads(NOTES_CACHE.read_text(encoding="utf-8"))
        except Exception:
            old = {}
        if not isinstance(old, dict):
            old = {}
    new, changed, out, forma = {}, False, [], _forma_cache()
    for _radice, p, chiave, mtime, size in elenco_note(None if memory_dir is None else [memory_dir]):
        hit = old.get(chiave)
        if isinstance(hit, list) and len(hit) == 6 and hit[0] == mtime and hit[1] == size and hit[3] == forma:
            text, fm, inizio = hit[2], hit[4], hit[5]
        else:
            text = leggi(p)
            if not text:
                continue
            fm, corpo = frontmatter(text)
            inizio = len(text) - len(corpo)
            changed = True
        new[chiave] = [mtime, size, text, forma, fm, inizio]
        out.append((p, text, fm, inizio))
    if use_cache and (changed or new.keys() != old.keys()):
        try:
            NOTES_CACHE.parent.mkdir(parents=True, exist_ok=True)
            tmp = NOTES_CACHE.with_name(f"{NOTES_CACHE.name}.{os.getpid()}.tmp")
            tmp.write_text(json.dumps(new, ensure_ascii=False), encoding="utf-8")
            os.replace(str(tmp), str(NOTES_CACHE))
        except Exception:
            pass
    return out


def iter_notes(memory_dir=None, want_body=False):
    """Itera (path, fm, body) sulle note attive di tutte le radici, o della sola memory_dir.
    Le note senza frontmatter non contano."""
    for p, text, fm, inizio in _note_lette(memory_dir):
        if not isinstance(fm, dict):
            continue
        # per il match sul corpo passiamo solo il testo dopo il frontmatter
        yield p, fm, (text[inizio:] if want_body else "")


RARA = 0.02  # una parola che sta nelle chiavi di al massimo il 2% delle note pesa pieno (9/12/2026)
RARA_MIN = 3  # e comunque una parola che sta in al massimo 3 note


def pesi_rarita(tokens, chiavi):
    """{parola: peso in (0, 1]}: l'idf della parola sulle chiavi delle note (name, description, triggers),
    diviso l'idf di una parola che sta nel RARA delle note. È l'idea del BM25 di melchior_recall, ridotta
    a un fattore: le parole rare tengono i loro punti, quelle che stanno ovunque ("sessione", "sistema",
    "progetto") ne perdono fino a quasi tutti. Il corpo non conta: lì una parola comune è normale.
    `chiavi` è la lista di _chiavi() delle note."""
    import math
    n = len(chiavi)
    if not n or not tokens:
        return {}
    df = dict.fromkeys(tokens, 0)
    aghi = {}  # ago -> le parole del messaggio che lo cercano
    for tok in df:
        aghi.setdefault(_ago(tok), []).append(tok)
    for trig, name, desc in chiavi:
        for ago in aghi.keys() & (trig | name | desc):
            for tok in aghi[ago]:
                df[tok] += 1
    soglia = max(RARA_MIN, RARA * n)  # con poche note ogni parola sembra comune: sotto la soglia pesa pieno
    pieno = math.log(1 + n / (soglia + 0.5))
    return {tok: 1.0 if d <= soglia else min(1.0, math.log(1 + n / (d + 0.5)) / pieno) for tok, d in df.items()}


def rank(tokens, memory_dir=None, want_body=False, min_score=1, min_distinct=1):
    """Ritorna [(score, path, fm)] ordinato desc.

    Filtra per score >= min_score E numero di token distinti matchati >= min_distinct.
    min_distinct=2 (retrieve) scarta i match da un solo token che colpisce piu' campi.
    """
    note = list(iter_notes(memory_dir, want_body=want_body))
    chiavi = [_chiavi(fm) for _p, fm, _body in note]
    pesi = pesi_rarita(tokens, chiavi)
    scored = []
    for (p, fm, body), sue in zip(note, chiavi):
        s, matched = score_detail(fm, tokens, body=body, pesi=pesi, chiavi=sue, basta=min_distinct)
        if s >= min_score and len(matched) >= min_distinct:
            scored.append((s, p, fm))
    scored.sort(key=lambda x: (-x[0], x[1].name, str(x[1])))
    return scored
