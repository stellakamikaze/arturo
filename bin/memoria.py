"""arturo memoria: la memoria di Arturo. È accesa di default, e "arturo memoria spegni" la spegne.

Arturo usa Melchior, la stessa memoria della config di chi lo mantiene: lo stesso codice, in
hooks/melchior_match.py e negli hook qui sotto. Cosa fa quando è accesa:
- a ogni tuo messaggio l'hook memory-retrieve.py cerca le note che parlano della stessa cosa e
  ne dà a Claude il percorso. Claude apre una nota solo se gli serve;
- all'avvio memory-autoload.py indica la scheda del progetto (progetto-<cartella>.md), se c'è;
- i subagenti sanno che la memoria esiste e come cercarla (subagent-memory-context.py);
- melchior-postwrite.py tiene in ordine solo le note di ~/.claude/data/memory/ (date e cartelle).
Sempre acceso, anche a memoria spenta: ogni scrittura in una nota o in un handoff passa da
memory-write-scanner.py, e se il testo contiene un segreto o un'istruzione nascosta Claude riceve
un avviso.

Le note sono quelle che Claude Code scrive da solo (~/.claude/projects/*/memory/*.md), quelle di
~/.claude/data/memory/, più le cartelle che aggiungi tu. Lo schema è uno, in docs/memoria.md:
name, description e type. Le note stanno su questo computer. Il richiamo ne tiene una copia del
testo in ~/.claude/cache/melchior-notes.json, per leggerle in fretta. Le note che Claude apre
passano ad Anthropic come il resto della conversazione. Il nome e il testo delle note non entrano mai nella
telemetria, che ne conta solo il numero in fasce (docs/memoria.md, "Cosa esce dal computer").

  (senza comando) [--tutti] [--json]
                                 cosa ricorda: per progetto quante note e le ultime decisioni, le
                                 note dormienti, dove stanno i file; --tutti mostra tutti i progetti
  stato                          accesa o spenta, dove cerca, quante note
  accendi | spegni               accende o spegne gli hook della memoria
  cerca "testo" [-n N] [--json]  le note più vicine al testo, anche a memoria spenta
  controlla [--json]             frontmatter mancanti o illeggibili, link rotti
  cartella aggiungi DIR          aggiunge una tua cartella di note
  cartella togli DIR             la toglie (i file restano dove sono)
  scheda SLUG                    la scheda del progetto: cos'è, dove sta, decisioni chiuse, errori
  scheda SLUG --cosa T [--titolo T] [--cartella DIR] [--alias a,b] [--decisione T]... [--errore T]...
                                 la scrive o la aggiorna (/fine); le righe scritte a mano restano
  nota --tipo T --nome N --descrizione D [--testo T]
                                 salva una nota nuova in data/memory/<cartella del tipo>/ (testo
                                 anche da stdin) e la mette fra quelle da annunciare (/fine)
  ricordate [--annuncia] [--json] le note salvate e non ancora annunciate; --annuncia le numera
  togli N | NOME                 archivia la nota N dell'ultimo annuncio (o per nome), senza cancellarla
  igiene [--prova] [--se-dovuta] [--json]
                                 note dormienti (mai proposte da 90 giorni), coppie quasi uguali,
                                 link rotti, fatti non più veri (percorsi, comandi, todo); --se-dovuta gira una volta a settimana (/fine completo)

L'interruttore sta in ~/.claude/data/memoria/impostazioni.json, fuori da git. La variabile
ARTURO_MEMORIA=1 o ARTURO_MEMORIA=0 (nell'ambiente o in "env" di settings.json) vince sul file.
`cerca` è scripts/melchior_recall.py (BM25). Solo libreria standard, Python 3.8 o successivo.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI.parent / "scripts"))
sys.path.insert(0, str(QUI.parent / "hooks"))
sys.path.append(str(QUI))  # in fondo: disegno.py, senza coprire i moduli di scripts/ e hooks/
import melchior_match as mm  # noqa: E402
import melchior_recall as mr  # noqa: E402
from radici import radice_arturo, scrivi_atomico, slug_progetto  # noqa: E402
from disegno import a_capo  # noqa: E402
import todo_store as ts  # noqa: E402  il lucchetto fra processi (rilievo n. 39)

AIUTO = __doc__.split("\n\n")[3] if __doc__ else ""

TIPI = mm.TIPI
INDICE = "MEMORY.md"
frontmatter = mm.frontmatter
campo = mm.campo
breve = mm.breve
leggi = mm.leggi


# --- Interruttore e cartelle ---------------------------------------------------------------

def radice() -> Path:
    return mm.CLAUDE_DIR


def file_impostazioni() -> Path:
    return mm.IMPOSTAZIONI


def leggi_impostazioni() -> dict:
    return mm.leggi_impostazioni()


scrivi_impostazioni = mm.scrivi_impostazioni


def da_ambiente():
    """True o False se ARTURO_MEMORIA decide, None se il file decide."""
    valore = os.environ.get("ARTURO_MEMORIA", "").strip()
    if valore in ("1", "0"):
        return valore == "1"
    return None


def accesa() -> bool:
    return mm.memoria_accesa()


def cartelle_native() -> list:
    return mm.cartelle_progetti()


def cartelle_mie() -> list:
    """Le cartelle che ha scelto la persona: quella di autoMemoryDirectory, se non è già fra le altre, e le aggiunte."""
    note = {os.path.realpath(str(d)) for d in [mm.MEMORY_DIR, *cartelle_native(), *mm.cartelle_aggiunte()]}
    return [d for d in mm.cartella_scelta() if d.is_dir() and os.path.realpath(str(d)) not in note] + mm.cartelle_aggiunte()


def cartelle() -> list:
    return mm.radici()


tipo = mm.tipo


def file_note(dirs=None) -> list:
    """(cartella, percorso) delle note, senza indici, file e cartelle che iniziano con _ o punto,
    doppioni per percorso reale. Lo stesso elenco del richiamo (melchior_match.elenco_note)."""
    return [(d, p) for d, p, _chiave, _m, _s in mm.elenco_note(dirs)]


# --- Controllo (lint minimo) ----------------------------------------------------------------

WIKILINK = re.compile(r"\[\[([^\]]+)\]\]")
LINK_MD = re.compile(r"\]\(([^)\s]+\.md)(?:#[^)]*)?\)")
RECINTO = re.compile(r"^\s*(```|~~~)")
CODICE = re.compile(r"`[^`]*`")
BARRATO = re.compile(r"~~.*?~~")


def righe_utili(testo: str):
    """(numero, riga) fuori dai blocchi di codice, senza `codice` e ~~barrato~~."""
    dentro = False
    for n, r in enumerate(testo.splitlines(), 1):
        if RECINTO.match(r):
            dentro = not dentro
            continue
        if not dentro:
            yield n, BARRATO.sub("", CODICE.sub("", r))


def bersaglio(interno: str):
    """[[cartella/nome|testo#ancora]] -> nome in minuscolo, None se non sembra un nome."""
    t = interno.replace("\\|", "|").split("|", 1)[0].split("#", 1)[0].strip()
    t = t.split("/")[-1].strip().lower()
    if t.endswith(".md"):
        t = t[:-3]
    if not t or re.search(r"\s", t) or not re.search(r"[a-z0-9]", t):
        return None
    return t


def note_archiviate(dirs) -> dict:
    """{nome: successore} delle note in <cartella>/_archive/. Il successore viene da superseded_by o unito_in
    (lo scrive `arturo progetti unisci`), senza [[ ]] e virgolette; "" se la nota non ne ha."""
    fuori = {}
    for d in dirs:
        for p in sorted((Path(d) / "_archive").rglob("*.md")):
            fm, _ = frontmatter(leggi(p))
            fm = fm if isinstance(fm, dict) else {}
            dopo = campo(fm, "superseded_by") or campo(fm, "unito_in") or ""
            dopo = re.sub(r"[\[\]\"' ]", "", str(dopo[0] if isinstance(dopo, list) and dopo else dopo)).split(",")[0]
            for nome in {p.stem.lower(), str(campo(fm, "name") or "").lower()} - {""}:
                fuori.setdefault(nome, dopo.lower())
    return fuori


# Le firme che nessun errore porta (12/12/2026): Claude Code chiama PostToolUseFailure solo quando il tool è
# partito e ha fallito. Il rifiuto di una sessione isolata in un worktree lo dà il tool, e quello scatta.
FIRMA_MUTA = re.compile(r"^\s*(?:BLOCCATO\b|BLOCKED\b)|\bhook error\b|InputValidationError|tool_use_error", re.I)


def controlla(dirs=None) -> dict:
    dirs = cartelle() if dirs is None else dirs
    errori, avvisi, da_scrivere, archiviate = [], [], [], []
    elenco = file_note(dirs)
    testi = {p: leggi(p) for _d, p in elenco}
    nomi = set()
    for _d, p in elenco:
        nomi.add(p.stem.lower())
        fm, _ = frontmatter(testi[p])
        if isinstance(fm, dict) and campo(fm, "name"):
            nomi.add(str(campo(fm, "name")).lower())

    archivio = note_archiviate(dirs)
    for _d, p in elenco:
        testo = testi[p]
        fm, _ = frontmatter(testo)
        dove = breve(p)
        if fm is None:
            errori.append({"file": dove, "motivo": "senza frontmatter: il richiamo non la vede"})
            continue
        for k in ("name", "description"):
            if not campo(fm, k):
                errori.append({"file": dove, "motivo": f'manca "{k}" nel frontmatter'})
        t = campo(fm, "type")
        if not t:
            avvisi.append({"file": dove, "motivo": f"manca \"type\" ({', '.join(TIPI)}): il richiamo la trova, "
                                                   "ma una nota nuova non sa in che cartella andare"})
        elif str(t) not in TIPI:
            avvisi.append({"file": dove, "motivo": f"type \"{t}\" fuori dai quattro di Claude Code ({', '.join(TIPI)})"})
        for grave, motivo in mm.problemi_frontmatter(testo):
            (errori if grave else avvisi).append({"file": dove, "motivo": motivo})
        for f in mm._lista(campo(fm, "firma")):
            if FIRMA_MUTA.search(str(f)):
                avvisi.append({"file": dove, "motivo": f'la firma "{f}" non scatta mai: il blocco di un hook e un '
                               "input non valido non arrivano alle firme. Usa comando: con un'espressione sul comando"})
        for n, r in righe_utili(testo):
            for w in WIKILINK.finditer(r):
                b = bersaglio(w.group(1))
                if b and b not in nomi:
                    if b in archivio:
                        dopo = archivio[b] if archivio[b] in nomi else ""
                        archiviate.append({"file": dove, "riga": n, "link": b, "successore": dopo})
                    else:
                        da_scrivere.append({"file": dove, "riga": n, "link": b})
            for l in LINK_MD.finditer(r):
                dest = l.group(1)
                if "://" in dest:
                    continue
                if not (p.parent / dest).exists():
                    errori.append({"file": dove, "riga": n, "motivo": f"link rotto: {dest} non esiste"})

    for d in dirs:
        indice = d / INDICE
        if not indice.is_file():
            continue
        testo = leggi(indice)
        citati = set()
        for n, r in righe_utili(testo):
            for l in LINK_MD.finditer(r):
                dest = l.group(1)
                if "://" in dest:
                    continue
                citati.add(os.path.normpath(str(d / dest)))
                if not (d / dest).exists():
                    errori.append({"file": breve(indice), "riga": n,
                                   "motivo": f"l'indice punta a {dest}, che non esiste"})
        for dd, p in elenco:
            if dd == d and p.parent == d and os.path.normpath(str(p)) not in citati:
                avvisi.append({"file": breve(p), "motivo": f"fuori da {INDICE}: Claude Code non la vede all'avvio"})

    return {"note": len(elenco), "cartelle": len(dirs), "errori": errori, "avvisi": avvisi,
            "da_scrivere": da_scrivere, "archiviate": archiviate}


# --- Comandi ---------------------------------------------------------------------------------

def stato() -> int:
    env = da_ambiente()
    acc = accesa()
    if env is not None:
        perche = " (lo decide ARTURO_MEMORIA nell'ambiente)"
    elif mm.impostazioni_illeggibili():
        perche = f" ({breve(file_impostazioni())} non si legge: scegli con accendi o spegni)"
    elif not isinstance(leggi_impostazioni().get("accesa"), bool):
        perche = " (di default)"
    else:
        perche = ""
    print(f"Memoria: {'accesa' if acc else 'spenta'}{perche}.")
    native = cartelle_native()
    mie = cartelle_mie()
    if mm.MEMORY_DIR.is_dir():
        print(f"Note curate: {len(file_note([mm.MEMORY_DIR]))} in {breve(mm.MEMORY_DIR)}.")
    print(f"Note di Claude Code: {len(file_note(native))} in {len(native)} cartelle ({breve(radice() / 'projects')}/*/memory).")
    if mie:
        print("Cartelle tue:")
        for d in mie:
            print(f"  - {breve(d)} ({len(file_note([d]))} note)")
    print(a_capo("Le note stanno su questo computer. Quelle che Claude apre passano ad Anthropic con la conversazione."))
    print(a_capo("Il nome e il testo delle note non entrano mai nella telemetria: solo il loro numero, in fasce."))
    print(a_capo(f"Cosa ricorda e dove: {breve(radice_arturo() / 'docs' / 'memoria.md')}."))
    print('Accendi con "arturo memoria accendi", spegni con "arturo memoria spegni".')
    return 0


def interruttore(acceso: bool) -> int:
    if mm.impostazioni_illeggibili():
        rotto = file_impostazioni().with_name(file_impostazioni().name + ".rotto")
        try:
            os.replace(str(file_impostazioni()), str(rotto))
        except OSError as e:
            print(f"Errore: {breve(file_impostazioni())} non si legge e non si sposta ({e.strerror or e}).", file=sys.stderr)
            return 2
        print(f"Le impostazioni non si leggevano: il file di prima è {breve(rotto)}. Le cartelle aggiunte da te vanno "
              "rimesse con: arturo memoria cartella aggiungi PERCORSO")
    dati = leggi_impostazioni()
    dati["accesa"] = acceso
    scrivi_impostazioni(dati)
    if acceso:
        print("Memoria accesa: dal prossimo messaggio Claude riceve le note che parlano di quello che chiedi.")
    else:
        print("Memoria spenta: gli hook della memoria non fanno più niente. Le note restano dove sono.")
    env = da_ambiente()
    if env is not None and env != acceso:
        print(f"Attenzione: ARTURO_MEMORIA={'1' if env else '0'} nell'ambiente vince su questa scelta.")
    return 0


def cartella(azione: str, percorso: str) -> int:
    p = Path(os.path.expanduser(percorso)).resolve()
    if mm.impostazioni_illeggibili():
        print(f"Errore: {breve(file_impostazioni())} non si legge. Prima scegli con: arturo memoria accendi, oppure "
              "arturo memoria spegni", file=sys.stderr)
        return 2
    dati = leggi_impostazioni()
    voci = [str(v) for v in (dati.get("cartelle") or []) if isinstance(v, str)]
    scritta = breve(p)
    presenti = {str(Path(os.path.expanduser(v)).resolve()) for v in voci}
    if azione == "aggiungi":
        if not p.is_dir():
            print(f"Errore: {percorso} non è una cartella.", file=sys.stderr)
            return 2
        if str(p) in presenti:
            print(f"{scritta} c'è già.")
            return 0
        voci.append(scritta)
        print(f"Aggiunta {scritta}: {len(file_note([p]))} note.")
    else:
        resto = [v for v in voci if str(Path(os.path.expanduser(v)).resolve()) != str(p)]
        if len(resto) == len(voci):
            print(f"{scritta} non era fra le tue cartelle.")
            return 0
        voci = resto
        print(f"Tolta {scritta}. I file restano dove sono.")
    dati["cartelle"] = voci
    scrivi_impostazioni(dati)
    return 0


def comando_cerca(argv: list) -> int:
    ap = argparse.ArgumentParser(prog="arturo memoria cerca", add_help=False)
    ap.add_argument("testo", nargs="+")
    ap.add_argument("-n", type=int, default=8)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--solo-frontmatter", action="store_true", help=argparse.SUPPRESS)
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        print('Uso: arturo memoria cerca "testo" [-n N] [--json]', file=sys.stderr)
        return 2
    testo = " ".join(a.testo)
    if mr.povera(testo):
        print("Scrivi almeno due parole che dicono di cosa parla la nota.", file=sys.stderr)
        return 2
    # Il recall profondo di Melchior (scripts/melchior_recall.py) su tutte le radici.
    # --solo-frontmatter è la sua controprova: serve solo al banco.
    risultati = mr.build(controprova=a.solo_frontmatter).rank(testo, n=a.n)
    if not a.solo_frontmatter:  # la controprova del banco non è una ricerca
        mm.registra_accessi([p for _s, p, _fm, _c in risultati], "recall")
    if a.json:
        print(json.dumps([{"punti": round(s, 3), "nome": str(campo(fm, "name") or p.stem), "file": breve(p),
                           "tipo": tipo(fm), "parole": colpiti, "description": str(campo(fm, "description") or "")}
                          for s, p, fm, colpiti in risultati], ensure_ascii=False, indent=1))
        return 0
    if not risultati:
        print("Nessuna nota.")
        return 0
    for s, p, fm, colpiti in risultati:
        desc = str(campo(fm, "description") or "")[:100]
        print(f"  - {campo(fm, 'name') or p.stem} [{tipo(fm)}] · {s:.1f} · {','.join(colpiti)} — {desc}")
        print(f"    {breve(p)}")
    return 0


def comando_controlla(argv: list) -> int:
    esito = controlla()
    if "--json" in argv:
        print(json.dumps(esito, ensure_ascii=False, indent=1))
        return 1 if esito["errori"] else 0
    print(f"Note controllate: {esito['note']} in {esito['cartelle']} cartelle.")
    for titolo, voci in (("ERRORI", esito["errori"]), ("AVVISI", esito["avvisi"])):
        if voci:
            print(f"\n{titolo} ({len(voci)}):")
            for v in voci:
                riga = f":{v['riga']}" if "riga" in v else ""
                print(f"  - {v['file']}{riga}: {v['motivo']}")
    if esito["da_scrivere"]:
        print(f"\nDA SCRIVERE ({len(esito['da_scrivere'])}): link [[nome]] senza nota. Per Claude Code va bene: "
              "segnano una nota da scrivere più avanti.")
        for v in esito["da_scrivere"]:
            print(f"  - [[{v['link']}]] in {v['file']}:{v['riga']}")
    if esito.get("archiviate"):
        print("\n" + a_capo(f"ARCHIVIATE ({len(esito['archiviate'])}): link [[nome]] a una nota in _archive/. Il link "
                            "regge come storia; dove c'è un successore vivo, il link può puntare a lui."))
        for v in esito["archiviate"]:
            dopo = f" → [[{v['successore']}]]" if v["successore"] else ""
            print(f"  - [[{v['link']}]] in {v['file']}:{v['riga']}{dopo}")
    n = len(esito["errori"])
    print("\nEsito: " + ("tutto a posto." if not n else f"{n} errori da correggere."))
    return 1 if n else 0


# --- La scheda del progetto (M3 del piano della memoria, 14/11/2026) -----------------------
# /fine la scrive, arturo contesto (/inizio) la rilegge. Ha cos'è, dove sta, decisioni chiuse ed errori
# da non ripetere: stato e todo restano negli handoff e in arturo todo.

COSA = "## Cos'è"
SEZIONI = {"decisione": "## Decisioni chiuse", "errore": "## Errori da non ripetere"}
MAX_VOCE = 300
MAX_DESCRIZIONE = 200
_SCANNER = []


def una_riga(testo, n: int = MAX_VOCE) -> str:
    testo = " ".join(str(testo or "").split())
    return testo if len(testo) <= n else testo[:n - 1].rstrip() + "…"


def motivi_scanner(testo: str) -> list:
    """I motivi di sospetto di hooks/memory-write-scanner.py: una scrittura da script non passa dall'hook
    di Write, quindi il controllo lo chiama qui. Senza scanner, nessun motivo."""
    if not _SCANNER:
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("memory_write_scanner",
                                                          str(QUI.parent / "hooks" / "memory-write-scanner.py"))
            modulo = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(modulo)
            _SCANNER.append(modulo)
        except Exception:
            _SCANNER.append(None)
    try:
        return list(_SCANNER[0].trova(testo)) if _SCANNER[0] is not None else []
    except Exception:
        return []


def modelli_di_stile(testo: str) -> tuple:
    """(persone, dubbi) presi come modello di stile (proposta n. 78): il controllo dell'hook della memoria."""
    motivi_scanner("")
    try:
        return _SCANNER[0].modelli_di_stile(testo) if _SCANNER[0] is not None else ([], [])
    except Exception:
        return [], []


def cartella_con_tilde(cartella: str) -> str:
    """La cartella sotto la home diventa ~/...: la scheda vale anche su un computer con un'altra home."""
    if not cartella:
        return ""
    try:
        vera, casa = Path(os.path.expanduser(cartella)).resolve(), Path.home().resolve()
        return "~/" + vera.relative_to(casa).as_posix() if vera != casa else "~"
    except (OSError, ValueError, RuntimeError):
        return cartella


def _valore_fm(v: str) -> str:
    return '"' + v.replace('"', "'") + '"'


def _imposta_fm(righe: list, fine: int, chiave: str, valore: str) -> int:
    """Scrive `chiave: valore` nel frontmatter righe[1:fine]; ritorna il nuovo indice della riga ---."""
    for i in range(1, fine):
        if not righe[i].startswith((" ", "\t")) and righe[i].split(":", 1)[0].strip() == chiave:
            righe[i] = f"{chiave}: {valore}"
            return fine
    righe.insert(fine, f"{chiave}: {valore}")
    return fine + 1


def _alias_di(righe: list, fine: int) -> list:
    for i in range(1, fine):
        if righe[i].startswith("alias:"):
            return [a for a in (x.strip().strip("\"'") for x in righe[i][6:].strip().strip("[]").split(",")) if a]
    return []


def _sezione(righe: list, titolo: str, inizio: int) -> tuple:
    """(indice del titolo, indice dopo l'ultima riga piena della sezione), o (None, None)."""
    for i in range(inizio, len(righe)):
        if righe[i].strip().lower() == titolo.lower():
            j = i + 1
            while j < len(righe) and not righe[j].startswith("## "):
                j += 1
            while j > i + 1 and not righe[j - 1].strip():
                j -= 1
            return i, j
    return None, None


def _norma(voce: str) -> str:
    return " ".join(voce.lstrip("-* ").split()).casefold()


def testo_nuova_scheda(s: str, cosa: str, titolo: str, cartella: str, alias: list) -> str:
    righe = ["---", f"name: progetto-{s}", f"description: {_valore_fm(una_riga(cosa, MAX_DESCRIZIONE))}",
             "type: project"]
    if titolo:
        righe.append(f"titolo: {_valore_fm(titolo)}")
    if alias:
        righe.append(f"alias: [{', '.join(alias)}]")
    if cartella:
        righe.append(f"cartella: {cartella}")
    righe += ["---", f"# {titolo or s}", "", COSA, una_riga(cosa, 1000)]
    return "\n".join(righe) + "\n"


def aggiorna_scheda(testo: str, cosa: str, titolo: str, cartella: str, alias: list, voci: dict) -> tuple:
    """(testo nuovo, {decisione: n, errore: n} voci aggiunte). Tocca solo i campi dati e aggiunge in coda
    alle sezioni le voci che non ci sono già: le righe scritte a mano restano."""
    righe = testo.splitlines()
    fine = None
    if righe and righe[0].strip() == "---":
        fine = next((i for i, r in enumerate(righe[1:], 1) if r.strip() == "---"), None)
    if fine is None:
        raise ValueError("la scheda non ha il frontmatter fra due righe ---")
    if cosa:
        fine = _imposta_fm(righe, fine, "description", _valore_fm(una_riga(cosa, MAX_DESCRIZIONE)))
    if titolo:
        fine = _imposta_fm(righe, fine, "titolo", _valore_fm(titolo))
    if alias:
        uniti = list(dict.fromkeys(_alias_di(righe, fine) + alias))
        fine = _imposta_fm(righe, fine, "alias", f"[{', '.join(uniti)}]")
    if cartella:
        fine = _imposta_fm(righe, fine, "cartella", cartella)
    if cosa:
        i, j = _sezione(righe, COSA, fine + 1)
        if i is None:
            dove = next((k + 1 for k in range(fine + 1, len(righe)) if righe[k].startswith("# ")), fine + 1)
            righe[dove:dove] = ["", COSA, una_riga(cosa, 1000)]
        else:
            righe[i + 1:j] = [una_riga(cosa, 1000)]
    aggiunte = {}
    for chiave, titolo_sez in SEZIONI.items():
        nuove = [una_riga(v) for v in voci.get(chiave, []) if una_riga(v)]
        i, j = _sezione(righe, titolo_sez, fine + 1)
        gia = {_norma(r) for r in righe[i + 1:j]} if i is not None else set()
        nuove = [v for v in dict.fromkeys(nuove) if _norma(v) not in gia]
        aggiunte[chiave] = len(nuove)
        if not nuove:
            continue
        if i is None:
            while righe and not righe[-1].strip():
                righe.pop()
            righe += ["", titolo_sez] + [f"- {v}" for v in nuove]
        else:
            righe[j:j] = [f"- {v}" for v in nuove]
    return "\n".join(righe).rstrip("\n") + "\n", aggiunte


def comando_scheda(argv: list) -> int:
    """arturo memoria scheda <slug> [--cosa T] [--titolo T] [--cartella DIR] [--alias a,b]
    [--decisione T]... [--errore T]...: senza opzioni stampa la scheda."""
    p = argparse.ArgumentParser(prog="arturo memoria scheda", add_help=False)
    p.add_argument("slug")
    p.add_argument("--cosa", default="")
    p.add_argument("--titolo", default="")
    p.add_argument("--cartella", default="")
    p.add_argument("--alias", default="")
    p.add_argument("--decisione", action="append", default=[])
    p.add_argument("--errore", action="append", default=[])
    try:
        a = p.parse_args(argv)
    except SystemExit:
        print('uso: arturo memoria scheda <slug> [--cosa "..."] [--titolo "..."] [--cartella DIR] '
              '[--alias a,b] [--decisione "..."]... [--errore "..."]...', file=sys.stderr)
        return 3
    s = slug_progetto(a.slug)
    if not s:
        print(f'nome di progetto non valido: "{a.slug}"', file=sys.stderr)
        return 3
    esistente = mm.trova_scheda(s)
    cosa, titolo, cartella = una_riga(a.cosa, 1000), una_riga(a.titolo, 60), una_riga(a.cartella, 400)
    cartella = cartella_con_tilde(cartella)
    alias = [x for x in (slug_progetto(v) for v in a.alias.split(",")) if x and x != s]
    voci = {"decisione": a.decisione, "errore": a.errore}
    if not (cosa or titolo or cartella or alias or a.decisione or a.errore):
        if not esistente:
            print(f"nessuna scheda per {s}")
            return 2
        print(f"scheda: {breve(esistente)}")
        print(leggi(esistente).rstrip())
        return 0
    if not mm.memoria_accesa():
        print("memoria spenta: la scheda non si scrive. Per accenderla: arturo memoria accendi")
        return 4
    motivi = motivi_scanner("\n".join([cosa, titolo, cartella] + a.decisione + a.errore))
    if motivi:
        print(f"scheda di {s} non scritta: " + "; ".join(motivi), file=sys.stderr)
        return 5
    f = esistente or mm.MEMORY_DIR / "progetti" / f"progetto-{s}.md"
    # Lettura e scrittura sotto lo stesso lucchetto: due /fine dello stesso progetto che aggiungono una decisione
    # insieme leggevano la stessa scheda, e la seconda scrittura toglieva la decisione della prima (rilievo n. 39).
    try:
        with ts.Lucchetto(f):
            if f.is_file():
                try:
                    prima = mm.leggi_intera(f)  # tutta: leggi() si ferma a 256 KB, e la coda andava persa (#7523)
                except (OSError, ValueError) as e:
                    print(f"{breve(f)} non si legge per intero ({type(e).__name__}): non la riscrivo", file=sys.stderr)
                    return 2
                try:
                    testo, aggiunte = aggiorna_scheda(prima, cosa, titolo, cartella, alias, voci)
                except ValueError as e:
                    print(f"{breve(f)}: {e}", file=sys.stderr)
                    return 2
                esito = "aggiornata" if testo != prima else "invariata"
            else:
                if not cosa:
                    print(f"la scheda di {s} non c'è ancora: la prima volta serve --cosa \"di cosa si tratta, in una riga\"",
                          file=sys.stderr)
                    return 3
                testo, aggiunte = aggiorna_scheda(testo_nuova_scheda(s, cosa, titolo, cartella, alias), "", "", "", [], voci)
                esito = "creata"
            if esito != "invariata":
                scrivi_atomico(f, testo)
    except ts.ErroreTodo as e:
        print(f"scheda di {s} non scritta: {e}", file=sys.stderr)
        return 2
    print(f"scheda {esito}: {breve(f)} · decisioni nuove {aggiunte['decisione']} · errori nuovi {aggiunte['errore']}")
    return 0


# --- Note salvate e annunciate (M5 del piano della memoria, 15/11/2026) -----------------------
# /fine salva una nota nuova senza chiedere e la annuncia nella chiusura che la persona legge:
# "Ho ricordato: 1. … 2. …". "togli N" la sposta in data/memory/_archive/, non la cancella.
# Il registro sta in data/memoria/ricordate.json, fuori da git come l'interruttore.

NOME_NOTA = re.compile(r"^[a-z0-9][a-z0-9-]{1,79}$")
MAX_TESTO = 20000


def file_registro() -> Path:
    return mm.IMPOSTAZIONI.parent / "ricordate.json"


class RegistroRotto(Exception):
    """ricordate.json c'è ma non si legge: chi scrive si ferma invece di riscriverlo vuoto (rilievo n. 39)."""


def leggi_registro(rigido: bool = False) -> dict:
    """Il registro delle note ricordate. Con `rigido` un file che c'è e non si legge solleva RegistroRotto: chi
    poi lo riscrive cancellerebbe tutte le voci. Senza, vale come vuoto, per chi legge e basta."""
    try:
        dati = json.loads(file_registro().read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"voci": [], "annuncio": 0}
    except (OSError, ValueError) as e:
        if rigido:
            raise RegistroRotto(f"{breve(file_registro())} non si legge ({type(e).__name__})") from None
        return {"voci": [], "annuncio": 0}
    if not isinstance(dati, dict) or not isinstance(dati.get("voci"), list):
        if rigido:
            raise RegistroRotto(f"{breve(file_registro())} non ha la forma del registro")
        return {"voci": [], "annuncio": 0}
    dati["voci"] = [v for v in dati["voci"] if isinstance(v, dict) and isinstance(v.get("file"), str)]
    if not isinstance(dati.get("annuncio"), int):
        dati["annuncio"] = 0
    return dati


def scrivi_registro(dati: dict) -> None:
    scrivi_atomico(file_registro(), json.dumps(dati, ensure_ascii=False, indent=1) + "\n")


def registro_rotto(e: Exception) -> int:
    print(f"{e}: non lo riscrivo, perderei le voci delle note ricordate. Correggilo o spostalo, poi rilancia.",
          file=sys.stderr)
    return 2


def oggi() -> str:
    from datetime import date
    return date.today().isoformat()


def note_curate() -> list:
    """Le note di data/memory, fuori da _archive e dai file che iniziano con _ o punto."""
    return [p for _d, p in file_note([mm.MEMORY_DIR])] if mm.MEMORY_DIR.is_dir() else []


def comando_nota(argv: list) -> int:
    p = argparse.ArgumentParser(prog="arturo memoria nota", add_help=False)
    p.add_argument("--tipo", required=True)
    p.add_argument("--nome", required=True)
    p.add_argument("--descrizione", required=True)
    p.add_argument("--testo", default=None)
    try:
        a = p.parse_args(argv)
    except SystemExit:
        print('uso: arturo memoria nota --tipo user|feedback|project|reference --nome nome-della-nota '
              '--descrizione "una riga" [--testo "..."] (senza --testo lo legge da stdin)', file=sys.stderr)
        return 3
    if a.tipo not in TIPI:
        print(f'tipo "{a.tipo}" sconosciuto: usa uno di {", ".join(TIPI)}', file=sys.stderr)
        return 3
    nome = a.nome.strip()
    if not NOME_NOTA.match(nome):
        print(f'nome "{nome}" non valido: lettere minuscole, cifre e trattini, da 2 a 80', file=sys.stderr)
        return 3
    testo = a.testo if a.testo is not None else ("" if sys.stdin is None or sys.stdin.isatty() else sys.stdin.read())
    testo = (testo or "").strip()
    descrizione = una_riga(a.descrizione, MAX_DESCRIZIONE)
    if not descrizione or not testo:
        print("servono una descrizione e un testo: una nota vuota non si salva", file=sys.stderr)
        return 3
    if len(testo) > MAX_TESTO:
        print(f"testo di {len(testo)} caratteri: una nota sta sotto i {MAX_TESTO}. Tieni il fatto, non il documento.",
              file=sys.stderr)
        return 3
    if not mm.memoria_accesa():
        print("memoria spenta: la nota non si salva. Per accenderla: arturo memoria accendi")
        return 4
    motivi = motivi_scanner("\n".join([nome, descrizione, testo]))
    if motivi:
        print(f"nota {nome} non salvata: " + "; ".join(motivi), file=sys.stderr)
        return 5
    altrui, dubbi = modelli_di_stile("\n".join([descrizione, testo]))
    if altrui:
        print(f"nota {nome} non salvata: prende come modello di stile {', '.join(altrui)}. La voce della persona "
              "sta nella sua Orsa, ~/.claude/personale/humanizer.md, e la scrive la skill humanizer col suo sì.",
              file=sys.stderr)
        return 7
    if dubbi:
        print(f"AVVISO: la nota prende come modello di stile {', '.join(dubbi)}. {_SCANNER[0].VOCE_DUBBIO}",
              file=sys.stderr)
    f = mm.MEMORY_DIR / mm.CARTELLA_TIPO[a.tipo] / f"{nome}.md"
    corpo = "\n".join(["---", f"name: {nome}", f"description: {_valore_fm(descrizione)}", f"type: {a.tipo}",
                       f"created: {oggi()}", "---", testo]) + "\n"
    # Il registro si rilegge e si riscrive sotto lucchetto: una nota salvata da un'altra sessione nello stesso
    # momento non perde la sua voce (rilievo n. 39).
    try:
        with ts.Lucchetto(file_registro()):
            # Il nome si cerca qui dentro: cercato prima, due /fine insieme salvavano la stessa nota e una spariva (#7523).
            gia = [q for q in note_curate() if q.stem == nome]
            if gia:
                print(f"la nota {nome} c'è già: {breve(gia[0])}. Aggiorna quella invece di farne una nuova.",
                      file=sys.stderr)
                return 6
            dati = leggi_registro(rigido=True)
            scrivi_atomico(f, corpo)
            dati["voci"].append({"nome": nome, "file": f.relative_to(mm.MEMORY_DIR).as_posix(),
                                 "descrizione": descrizione, "giorno": oggi(), "annuncio": None, "tolta": False})
            scrivi_registro(dati)
    except RegistroRotto as e:
        return registro_rotto(e)
    except ts.ErroreTodo as e:
        print(f"nota {nome} non salvata: {e}", file=sys.stderr)
        return 2
    print(f"nota salvata: {breve(f)} · la annuncia la chiusura di /fine")
    return 0


def sessione() -> str:
    return os.environ.get("CLAUDE_CODE_SESSION_ID", "").strip()


def _ultimo_annuncio(dati: dict) -> list:
    """Le note dell'ultimo annuncio di questa sessione: il numero che la persona scrive viene da lì. Fuori da una
    sessione, o prima del suo primo annuncio, l'ultimo di tutti (M13, #7523)."""
    annunciate = [v for v in dati["voci"] if v.get("annuncio")]
    mie = [v for v in annunciate if sessione() and v.get("sessione") == sessione()]
    ultimo = max((v["annuncio"] for v in mie), default=dati["annuncio"])
    return [v for v in annunciate if v["annuncio"] == ultimo]


def _di_un_altra(voci: list) -> bool:
    """Vero se un'altra sessione ha annunciato queste note: i loro numeri la persona non li ha letti qui."""
    return bool(sessione()) and any(v.get("sessione") and v["sessione"] != sessione() for v in voci)


def sotto_lucchetto(fare) -> int:
    """`fare(dati)` col registro letto e riscritto sotto lucchetto (rilievo n. 39)."""
    try:
        with ts.Lucchetto(file_registro()):
            return fare(leggi_registro(rigido=True))
    except RegistroRotto as e:
        return registro_rotto(e)
    except ts.ErroreTodo as e:
        print(f"registro delle note ricordate occupato: {e}", file=sys.stderr)
        return 2


def comando_ricordate(argv: list) -> int:
    if "--annuncia" in argv:
        return sotto_lucchetto(lambda dati: _ricordate(argv, dati))
    return _ricordate(argv, leggi_registro())


def _ricordate(argv: list, dati: dict) -> int:
    attesa = [v for v in dati["voci"] if v.get("annuncio") is None and not v.get("tolta")
              and (mm.MEMORY_DIR / v["file"]).is_file()]
    if "--json" in argv:
        print(json.dumps({"da_annunciare": attesa, "ultimo_annuncio": _ultimo_annuncio(dati)},
                         ensure_ascii=False, indent=1))
        return 0 if attesa else 3
    if not attesa:
        return 3
    if "--annuncia" in argv:
        dati["annuncio"] += 1
        for v in attesa:
            v["annuncio"] = dati["annuncio"]
            v["sessione"] = sessione()
        scrivi_registro(dati)
    print("Ho ricordato:")
    for n, v in enumerate(attesa, 1):
        print(f"{n}. {v.get('descrizione') or v['nome']} ({breve(mm.MEMORY_DIR / v['file'])})")
    if "--annuncia" in argv:
        print("Se una non ti serve, scrivimi togli e il numero: la sposto nell'archivio, non la cancello.")
    return 0


def comando_togli(argv: list) -> int:
    if len(argv) != 1:
        print("uso: arturo memoria togli N | nome-della-nota", file=sys.stderr)
        return 3
    chiave = argv[0].strip()
    return sotto_lucchetto(lambda dati: _togli(chiave, dati))


def _togli(chiave: str, dati: dict) -> int:
    voce, f = None, None
    if chiave.isdigit():
        ultime = _ultimo_annuncio(dati)
        n = int(chiave)
        if _di_un_altra(ultime):
            print("questa sessione non ha annunciato note, e l'ultimo annuncio è di un'altra. Non tolgo niente. "
                  "Per toglierne una scrivi il nome: " + ", ".join(v["nome"] for v in ultime), file=sys.stderr)
            return 2
        if not 1 <= n <= len(ultime):
            print(f"nell'ultimo annuncio non c'è la nota {n}: le note annunciate sono {len(ultime)}", file=sys.stderr)
            return 2
        voce = ultime[n - 1]
        f = mm.MEMORY_DIR / voce["file"]
    else:
        trovate = [q for q in note_curate() if q.stem == chiave]
        if not trovate:
            print(f"nessuna nota {chiave} in {breve(mm.MEMORY_DIR)}", file=sys.stderr)
            return 2
        f = trovate[0]
        rel = f.relative_to(mm.MEMORY_DIR).as_posix()
        voce = next((v for v in reversed(dati["voci"]) if v["file"] == rel), None)
    # Una nota rimessa a posto a mano, come dice l'ultima riga qui sotto, si può togliere di nuovo (#7598).
    if voce is not None and voce.get("tolta") and not f.is_file():
        print(f"la nota {voce['nome']} è già nell'archivio")
        return 0
    if not f.is_file():
        print(f"la nota {breve(f)} non c'è più", file=sys.stderr)
        return 2
    dest = mm.MEMORY_DIR / "_archive" / f.relative_to(mm.MEMORY_DIR)
    base, n = dest, 1
    while dest.exists():  # la terza archiviazione dello stesso giorno copriva la seconda (#7523)
        dest = base.with_name(f"{base.stem}-{oggi()}{f'-{n}' if n > 1 else ''}{base.suffix}")
        n += 1
    dest.parent.mkdir(parents=True, exist_ok=True)
    os.replace(str(f), str(dest))
    if voce is not None:
        voce["tolta"] = True
        scrivi_registro(dati)
    print(f"tolta: {f.stem}, spostata in {breve(dest)}. Non è cancellata: per riaverla rimettila in {breve(f.parent)}.")
    return 0


# --- Igiene (M5): il primo lettore del log degli accessi in Arturo ---------------------------
# Senza modello e senza cancellare: segna le note dormienti nel frontmatter, segnala le coppie
# quasi uguali e i link rotti. Una nota dormiente torna sveglia appena il richiamo la propone.

GIORNI_DORMIENTE = 90
GIORNI_IGIENE = 7
SOGLIA_COPPIA = 0.7
MAX_COPPIE = 20
SOGLIA_PESANTE = 30 * 1024  # una nota più grande si divide in scheda e storia (revisione del 22/11/2026, O7)


def file_ultima_igiene() -> Path:
    return mm.IMPOSTAZIONI.parent / "ultima-igiene"


def accessi(log_dir: Path) -> tuple:
    """({nome della nota: ultima proposta}, prima riga del log): i datetime sono ingenui, ora locale."""
    from datetime import datetime
    ultime, prima = {}, None
    try:
        logs = sorted(log_dir.glob("*.log")) if log_dir.is_dir() else []
    except OSError:
        logs = []
    for log in logs:
        try:
            righe = log.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for r in righe:
            parti = r.split("\t")
            if len(parti) < 2:
                continue
            try:
                ts = datetime.fromisoformat(parti[0].strip()[:19])
            except ValueError:
                continue
            nome = parti[1].strip()
            if nome not in ultime or ts > ultime[nome]:
                ultime[nome] = ts
            if prima is None or ts < prima:
                prima = ts
    return ultime, prima


def _chiave_fm(testo: str, chiave: str):
    """Il valore di `chiave:` al primo livello del frontmatter, None se manca."""
    righe = testo.splitlines()
    if not righe or righe[0].strip() != "---":
        return None
    for r in righe[1:]:
        if r.strip() == "---":
            return None
        if not r.startswith((" ", "\t")) and r.split(":", 1)[0].strip() == chiave and ":" in r:
            return r.split(":", 1)[1].strip()
    return None


def _cambia_fm(testo: str, chiave: str, valore) -> str:
    """Scrive (valore stringa) o toglie (None) `chiave:` nel frontmatter; il resto resta com'è."""
    righe = testo.split("\n")
    fine = next((i for i, r in enumerate(righe[1:], 1) if r.strip() == "---"), None)
    if not righe or righe[0].strip() != "---" or fine is None:
        return testo
    righe_fm = [i for i in range(1, fine) if not righe[i].startswith((" ", "\t"))
                and righe[i].split(":", 1)[0].strip() == chiave]
    if valore is None:
        for i in reversed(righe_fm):
            del righe[i]
    elif righe_fm:
        righe[righe_fm[0]] = f"{chiave}: {valore}"
    else:
        righe.insert(fine, f"{chiave}: {valore}")
    return "\n".join(righe)


def _parole_titolo(p: Path, fm) -> set:
    nome = str(campo(fm, "name") or p.stem).replace("-", " ").replace("_", " ")
    return set(mr.tokenize(nome + " " + str(campo(fm, "description") or "")))


def fatti_cambiati() -> list:
    """Le note con un percorso, un comando o un todo non più vero (bin/fatti_note.py, #7530), le più colpite prima."""
    import fatti_note
    casa = Path.home()
    try:
        chiusi = {str(t.get("id")) for t in ts.carica()[0].values() if t.get("stato") in ("fatto", "scartato")}
    except Exception:  # noqa: BLE001 - i todo illeggibili non fermano l'igiene delle note
        chiusi = set()
    testo_cli = leggi(Path(os.path.realpath(__file__)).parent / "arturo")
    comandi = set(re.findall(r'^    "([a-z]+)": \(', testo_cli.partition("\nCOMANDI = {")[2], re.M))
    fuori = []
    for _d, p in file_note(cartelle()):
        testo = leggi(p)
        fm, _ = frontmatter(testo)
        if a_riposo(p, fm if isinstance(fm, dict) else {}):
            continue
        trovati = fatti_note.fatti(testo, casa, comandi, chiusi)
        if trovati:
            fuori.append({"nota": breve(p), "sessione": fatti_note.origine(testo), "fatti": [
                {"riga": n, "tipo": tipo, "cosa": cosa, "forse": fatti_note.forse(cosa, casa) if tipo == "percorso" else ""}
                for n, tipo, cosa in trovati]})
    return sorted(fuori, key=lambda x: (-len(x["fatti"]), x["nota"]))


def igiene(prova: bool = False) -> dict:
    from datetime import datetime, timedelta
    ora = datetime.now()
    soglia = ora - timedelta(days=GIORNI_DORMIENTE)
    ultime, prima = accessi(mm.ACCESS_LOG_DIR)
    copertura = (ora - prima).days if prima else 0
    dormienti, sveglie = [], []
    if copertura >= GIORNI_DORMIENTE:
        for p in note_curate():
            testo = leggi(p)
            segno = _chiave_fm(testo, "dormiente")
            proposta = ultime.get(p.name)
            recente = proposta is not None and proposta >= soglia
            if segno is not None and recente:
                elenco, valore = sveglie, None
            elif segno is None and not recente:
                try:
                    vecchia = datetime.fromtimestamp(p.stat().st_mtime) < soglia
                except OSError:
                    continue
                if not vecchia:
                    continue
                elenco, valore = dormienti, ora.date().isoformat()
            else:
                continue
            try:
                testo = mm.leggi_intera(p)  # si riscrive: serve anche la parte oltre i 256 KB (#7523)
            except (OSError, ValueError):
                continue
            elenco.append(breve(p))
            nuovo = _cambia_fm(testo, "dormiente", valore)
            if not prova and nuovo != testo:
                scrivi_atomico(p, nuovo)

    voci, altrui = [], []
    for _d, p in file_note(cartelle()):
        testo_nota = leggi(p)
        nomi = modelli_di_stile(testo_nota)[0]
        if nomi:
            altrui.append((breve(p), nomi))
        fm, _ = frontmatter(testo_nota)
        fm = fm if isinstance(fm, dict) else {}
        # Le storie di schede diverse si somigliano tutte: 218 coppie su 218 il 12/12/2026, nessuna da unire.
        if a_riposo(p, fm):
            continue
        parole = _parole_titolo(p, fm)
        if len(parole) >= 3:
            voci.append((p, parole))
    coppie = []
    for i in range(len(voci)):
        a, pa = voci[i]
        for b, pb in voci[i + 1:]:
            if a.parent == b.parent and a.stem == b.stem:
                continue
            sim = len(pa & pb) / len(pa | pb)
            if sim >= SOGLIA_COPPIA:
                # os.scandir non ordina: senza sorted la coppia esce girata su ext4 e dritta su APFS.
                coppie.append((round(sim, 2), *sorted((breve(a), breve(b)))))
    coppie.sort(key=lambda c: (-c[0], c[1], c[2]))

    esito = controlla()
    rotti = [v for v in esito["errori"] if "riga" in v]
    if not prova:
        f = file_ultima_igiene()
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(ora.date().isoformat() + "\n", encoding="utf-8")
    return {"copertura_giorni": copertura, "dormienti": dormienti, "sveglie": sveglie,
            "coppie": coppie[:MAX_COPPIE], "coppie_totali": len(coppie), "link_rotti": rotti,
            "voce_altrui": [{"nota": n, "nomi": v} for n, v in altrui], "prova": prova,
            "precisione": precisione_richiamo(ora), "pesanti": note_pesanti(), "fatti": fatti_cambiati()}


def precisione_richiamo(ora=None) -> dict | None:
    """La precisione del richiamo nell'ultima settimana (revisione del 22/11/2026, O7): quante note
    proposte Claude ha poi letto, e le note proposte più spesso senza mai una lettura. None se questo
    computer non registra le letture."""
    p = mm.precisione(ora=ora, giorni=GIORNI_IGIENE)
    if p is None:
        return None
    mai = sorted(((n, v[0]) for n, v in p["per_nota"].items() if v[1] == 0 and v[0] >= mm.PASSO_NON_LETTE),
                 key=lambda x: (-x[1], x[0]))
    return {"proposte": p["proposte"], "lette": p["lette"], "mai_lette": mai[:MAX_COPPIE], "mai_lette_totali": len(mai)}


def a_riposo(p: Path, fm) -> bool:
    """La storia di una scheda (<nome>-storia) o una nota `stato: dormiente`: Arturo non la propone da sola, e
    l'igiene non la divide né la mette in coppia."""
    return p.stem.endswith("-storia") or str(campo(fm, "stato") or "") == "dormiente"


def note_pesanti() -> list:
    """[(percorso breve, KiB)] delle note curate sopra SOGLIA_PESANTE: vanno divise in una scheda corta e
    in una storia (docs/memoria.md, "Note lunghe")."""
    out = []
    for p in note_curate():
        try:
            kib = p.stat().st_size // 1024
        except OSError:
            continue
        if kib * 1024 >= SOGLIA_PESANTE and not a_riposo(p, frontmatter(leggi(p))[0]):
            out.append((breve(p), kib))
    return sorted(out, key=lambda x: (-x[1], x[0]))


def igiene_dovuta() -> bool:
    from datetime import date
    try:
        ultima = date.fromisoformat(file_ultima_igiene().read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return True
    return (date.today() - ultima).days >= GIORNI_IGIENE


def comando_igiene(argv: list) -> int:
    noti = {"--prova", "--se-dovuta", "--json"}
    if any(a not in noti for a in argv):
        print("uso: arturo memoria igiene [--prova] [--se-dovuta] [--json]", file=sys.stderr)
        return 3
    if not mm.memoria_accesa():
        print("memoria spenta: niente igiene. Per accenderla: arturo memoria accendi")
        return 4
    if "--se-dovuta" in argv and not igiene_dovuta():
        return 3
    e = igiene(prova="--prova" in argv)
    if "--json" in argv:
        print(json.dumps(e, ensure_ascii=False, indent=1))
        return 0
    verbo = "da segnare" if e["prova"] else "segnate"
    print("IGIENE DELLA MEMORIA" + (" (prova: non scrive niente)" if e["prova"] else ""))
    if e["copertura_giorni"] < GIORNI_DORMIENTE:
        print(f"- Note dormienti: il registro delle proposte copre {e['copertura_giorni']} giorni, ne servono "
              f"{GIORNI_DORMIENTE}. Per ora nessuna.")
    else:
        print(f"- Note dormienti {verbo}: {len(e['dormienti'])}. Restano nel richiamo, e tornano sveglie "
              f"appena servono.")
        for d in e["dormienti"][:10]:
            print(f"    {d}")
        if len(e["dormienti"]) > 10:
            print(f"    e altre {len(e['dormienti']) - 10}")
        if e["sveglie"]:
            print(f"- Tornate sveglie: {len(e['sveglie'])}.")
    print(f"- Coppie quasi uguali: {e['coppie_totali']}." + (" Valuta se unirle:" if e["coppie"] else ""))
    for sim, a, b in e["coppie"]:
        print(f"    {a} ~ {b}")
    print(f"- Link rotti: {len(e['link_rotti'])}.")
    for v in e["link_rotti"][:10]:
        print(f"    {v['file']}:{v['riga']}: {v['motivo']}")
    pr = e.get("precisione")
    if pr is None:
        print("- Precisione del richiamo: questo computer non registra le letture delle note.")
    elif pr["proposte"]:
        print(f"- Precisione del richiamo negli ultimi {GIORNI_IGIENE} giorni: {pr['lette']} note lette su "
              f"{pr['proposte']} proposte ({round(100 * pr['lette'] / pr['proposte'])}%).")
        if pr["mai_lette"]:
            print(f"  Proposte almeno {mm.PASSO_NON_LETTE} volte e mai lette: {pr['mai_lette_totali']}. Il richiamo le "
                  "propone meno da solo; se una non serve più, archiviala:")
            for nome, n in pr["mai_lette"]:
                print(f"    {nome} ({n} proposte)")
    if e["pesanti"]:
        print(f"- Note sopra {SOGLIA_PESANTE // 1024} KiB: {len(e['pesanti'])}. Dividile in una scheda corta e in "
              "una storia (docs/memoria.md, \"Note lunghe\"):")
        for n, kib in e["pesanti"][:10]:
            print(f"    {n} ({kib} KiB)")
        if len(e["pesanti"]) > 10:
            print(f"    e altre {len(e['pesanti']) - 10}")
    if e["fatti"]:
        print(f"- Note con un fatto che non risulta più: {len(e['fatti'])}. Apri la nota e controlla. Se il dubbio resta, guarda "
              "com'è nata con `arturo cerca \"parole\" --sessione ID`. Correggi da solo un percorso spostato; "
              "per il resto proponi alla persona: tieni, aggiorna, unisci o archivia.")
        detto = {"percorso": "non esiste", "comando": "non è un comando di Arturo", "todo": "è chiuso, la nota lo dice aperto"}
        for v in e["fatti"][:10]:
            print(f"    {v['nota']}" + (f" (sessione {v['sessione']})" if v["sessione"] else ""))
            for f in v["fatti"][:3]:
                print(f"      riga {f['riga']}: {f['cosa']} {detto[f['tipo']]}" + (f", forse è {f['forse']}" if f["forse"] else ""))
            if len(v["fatti"]) > 3:
                print(f"      e altri {len(v['fatti']) - 3}")
        if len(e["fatti"]) > 10:
            print(f"    e altre {len(e['fatti']) - 10}: `arturo memoria igiene --prova --json`")
    if e["voce_altrui"]:
        print(f"- Note che prendono un'altra persona come modello di stile: {len(e['voce_altrui'])}. Mostrale "
              "alla persona: col suo sì togli la riga o la nota. La sua voce va in ~/.claude/personale/humanizer.md.")
        for v in e["voce_altrui"][:10]:
            print(f"    {v['nota']} ({', '.join(v['nomi'])})")
    return 0


# --- Cosa ricorda (M6 del piano della memoria, 15/11/2026) -----------------------------------
# "arturo memoria" senza argomenti: per progetto quante note e le ultime decisioni, le note dormienti,
# dove stanno i file. Risponde anche a "cosa ricordi di me?" (skill concetti). riepilogo() dà i dati,
# testo_riepilogo() le parole: arturo orsa (S10 C) riusa il primo. Niente nomi interni nel testo.

MAX_PROGETTI = 8
ULTIME_DECISIONI = 3
CWD_JSONL = re.compile(r'"cwd"\s*:\s*"((?:[^"\\]|\\.)*)"')
PAROLE_TIPO = (("user", "su di te"), ("feedback", "su come vuoi che Claude lavori"),
               ("project", "su lavori senza una scheda"), ("reference", "di riferimento: link, documenti, contatti"),
               ("?", "di altro tipo"))


def cartella_codificata(cartella: str) -> str:
    """Il nome che Claude Code dà a projects/<nome> per una cartella: ogni carattere che non è una
    lettera, una cifra o un trattino diventa un trattino."""
    return re.sub(r"[^A-Za-z0-9-]", "-", str(cartella))


def cwd_del_progetto(d: Path):
    """La cartella di lavoro di projects/<nome>/memory, letta in testa al transcript più recente."""
    try:
        trascritti = sorted(d.parent.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)
    except OSError:
        return None
    for t in trascritti[:3]:
        try:
            with open(t, "r", encoding="utf-8", errors="replace") as f:
                testa = f.read(65536)
        except OSError:
            continue
        m = CWD_JSONL.search(testa)
        if m:
            try:
                return json.loads('"' + m.group(1) + '"')
            except ValueError:
                continue
    return None


def _quando(p: Path) -> float:
    try:
        return p.stat().st_mtime
    except OSError:
        return 0.0


def _giorno(ts: float) -> str:
    from datetime import datetime
    return datetime.fromtimestamp(ts).strftime("%d/%m/%Y") if ts else ""


def _decisioni(testo: str) -> list:
    righe = testo.splitlines()
    i, j = _sezione(righe, SEZIONI["decisione"], 0)
    if i is None:
        return []
    return [una_riga(r.strip()[2:].replace("**", "").replace("`", ""), 120)
            for r in righe[i + 1:j] if r.strip().startswith(("- ", "* "))]


def _progetti_e_note() -> tuple:
    """I progetti con le loro note (insiemi di Path), tutte le note, i loro testi e le altre note per
    tipo. Una nota sta in un progetto se vive nella sua memory/ di Claude Code o se cita la sua scheda."""
    memdir_vera = os.path.realpath(str(mm.MEMORY_DIR))
    tutte = file_note(cartelle())
    testi = {p: leggi(p) for _d, p in tutte}
    progetti, per_scheda, per_cartella = [], {}, {}

    for p in mm._schede("progetto-*.md"):
        if p in per_scheda.values():
            continue
        fm, _ = frontmatter(testi.get(p) or leggi(p))
        fm = fm if isinstance(fm, dict) else {}
        nome = p.stem[len("progetto-"):]
        dec = _decisioni(testi.get(p) or leggi(p))
        cart = str(campo(fm, "cartella") or "")
        voce = {"nome": nome, "titolo": str(campo(fm, "titolo") or nome), "scheda": breve(p),
                "cosa": una_riga(campo(fm, "description") or "", 120), "cartella": cart,
                "decisioni_totali": len(dec), "ultime_decisioni": dec[-ULTIME_DECISIONI:][::-1],
                "note": set(), "ultima": _quando(p)}
        progetti.append(voce)
        per_scheda[nome] = p
        if cart:
            per_cartella[cartella_codificata(os.path.expanduser(cart).replace("\\", "/").rstrip("/"))] = voce

    per_nome = {v["nome"]: v for v in progetti}
    schede = set(per_scheda.values())
    nomi_scheda = {f"progetto-{n}": v for n, v in per_nome.items()}

    for d in cartelle_native():
        try:
            vera = os.path.realpath(str(d))
        except OSError:
            continue
        if vera == memdir_vera or vera.startswith(memdir_vera + os.sep):
            continue
        note = [p for dd, p in tutte if dd == d and p not in schede]
        if not note:
            continue
        voce = per_cartella.get(d.parent.name)
        if voce is None:
            cwd = cwd_del_progetto(d)
            nome = slug_progetto(Path(cwd).name) if cwd else ""
            if not nome:
                casa = cartella_codificata(str(Path.home()))
                nome = d.parent.name[len(casa):] if d.parent.name.startswith(casa) else d.parent.name
                nome = slug_progetto(nome) or d.parent.name
            voce = per_nome.get(nome)
            if voce is None:
                voce = {"nome": nome, "titolo": Path(cwd).name if cwd else nome, "scheda": "", "cosa": "",
                        "cartella": cartella_con_tilde(cwd) if cwd else "", "decisioni_totali": 0,
                        "ultime_decisioni": [], "note": set(), "ultima": 0.0}
                progetti.append(voce)
                per_nome[nome] = voce
        voce["note"].update(note)

    legate = set()
    for v in progetti:
        legate |= v["note"]
    altre = {}
    for _d, p in tutte:
        if p in schede or p in legate:
            continue
        citati = {bersaglio(w.group(1)) for _n, r in righe_utili(testi[p]) for w in WIKILINK.finditer(r)}
        collegati = [nomi_scheda[c] for c in sorted(c for c in citati if c) if c in nomi_scheda]
        for progetto in collegati:  # una nota che cita due schede conta in tutti e due i progetti
            progetto["note"].add(p)
        if collegati:
            continue
        fm, _ = frontmatter(testi[p])
        t = tipo(fm if isinstance(fm, dict) else {})
        t = t if t in TIPI else "?"
        altre[t] = altre.get(t, 0) + 1
    return progetti, tutte, testi, altre


def note_del_progetto(slug: str) -> tuple:
    """(scheda o None, note del progetto in ordine di nome, senza la scheda): la usa arturo fascicolo."""
    s = slug_progetto(slug)
    scheda = mm.trova_scheda(s) if s else None
    progetti, _tutte, _testi, _altre = _progetti_e_note()
    for v in progetti:
        if v["nome"] == s or (scheda is not None and v["nome"] == scheda.stem[len("progetto-"):]):
            return scheda, sorted((p for p in v["note"] if p != scheda), key=lambda p: (p.name, str(p)))
    return scheda, []


def riepilogo() -> dict:
    """I dati di "arturo memoria": progetti (scheda, note, ultime decisioni), altre note per tipo,
    dormienti, cartelle. Legge e basta."""
    memdir_vera = os.path.realpath(str(mm.MEMORY_DIR))
    progetti, tutte, testi, altre = _progetti_e_note()

    dormienti = []
    for _d, p in tutte:
        if _chiave_fm(testi[p], "dormiente") is not None:
            fm, _ = frontmatter(testi[p])
            dormienti.append({"nome": str(campo(fm, "name") or p.stem) if isinstance(fm, dict) else p.stem,
                              "file": breve(p), "da": str(_chiave_fm(testi[p], "dormiente")).strip("\"'")})

    for v in progetti:
        v["ultima"] = max([v["ultima"]] + [_quando(p) for p in v["note"]])
    progetti.sort(key=lambda v: (-v["ultima"], v["nome"]))
    native = [d for d in cartelle_native() if os.path.realpath(str(d)) != memdir_vera]
    curate = [p for dd, p in tutte if dd == mm.MEMORY_DIR]
    return {
        "accesa": accesa(),
        "note_totali": len(tutte),
        "progetti": [{**{k: v[k] for k in ("nome", "titolo", "scheda", "cosa", "cartella", "decisioni_totali",
                                            "ultime_decisioni")},
                      "note": len(v["note"]), "aggiornato": _giorno(v["ultima"])} for v in progetti],
        "altre_note": altre,
        "dormienti": dormienti,
        "dove": {"curate": {"cartella": breve(mm.MEMORY_DIR), "note": len(curate)},
                 "claude_code": {"cartella": breve(radice() / "projects") + "/*/memory",
                                 "note": sum(1 for dd, _p in tutte if dd in native),
                                 "cartelle": sum(1 for d in native if any(dd == d for dd, _p in tutte))},
                 "tue": [{"cartella": breve(d), "note": sum(1 for dd, _p in tutte if dd == d)}
                         for d in cartelle_mie()],
                 "copia": breve(mm.NOTES_CACHE.parent)},
    }


def _note(n: int) -> str:
    return "1 nota" if n == 1 else f"{n} note"


def testo_riepilogo(r: dict, tutti: bool = False) -> str:
    out = []
    if not r["accesa"]:
        out += ["La memoria è spenta: Arturo non propone le note a Claude e non ne salva di nuove.",
                "Le note di prima restano dove sono. Per accenderla: arturo memoria accendi", ""]
    progetti = r["progetti"]
    if not r["note_totali"]:
        out += ["Arturo non ricorda ancora niente su questo computer.",
                "Le prime note arrivano a fine lavoro, quando chiudi con /fine.", ""]
    else:
        out.append(f"Arturo ricorda {len(progetti)} progett{'o' if len(progetti) == 1 else 'i'} e "
                   f"{_note(r['note_totali'])} in tutto.")
        out.append("")
    if progetti:
        out.append("Progetti, dal più recente:")
        mostrati = progetti if tutti else progetti[:MAX_PROGETTI]
        for v in mostrati:
            pezzi = [_note(v["note"]) if v["note"] else "solo la scheda"]
            pezzi.append(f"scheda aggiornata il {v['aggiornato']}" if v["scheda"] else "senza scheda")
            titolo = v["titolo"] if v["titolo"] == v["nome"] else f"{v['titolo']} ({v['nome']})"
            out.append(f"- {titolo}: {', '.join(pezzi)}")
            if v["cosa"]:
                out.append(f"  {v['cosa']}")
            if v["ultime_decisioni"]:
                altre = v["decisioni_totali"] - len(v["ultime_decisioni"])
                out.append("  Ultime decisioni" + (f" (su {v['decisioni_totali']})" if altre > 0 else "") + ":")
                out += [f"    · {d}" for d in v["ultime_decisioni"]]
        if len(progetti) > len(mostrati):
            out.append(f"E altri {len(progetti) - len(mostrati)}: arturo memoria --tutti")
        out.append("Per una scheda intera: arturo memoria scheda <nome del progetto>")
        out.append("")
    altre = r["altre_note"]
    if altre:
        out.append("Note fuori dai progetti:")
        for chiave, parole in PAROLE_TIPO:
            if altre.get(chiave):
                out.append(f"- {_note(altre[chiave])} {parole}")
        out.append("")
    dorm = r["dormienti"]
    if dorm:
        out.append(f"Note dormienti: {len(dorm)}. Claude non le usa da più di {GIORNI_DORMIENTE} giorni.")
        out.append("Restano dove sono, e tornano attive appena servono di nuovo:")
        out += [f"- {d['nome']}" for d in dorm[:5]]
        if len(dorm) > 5:
            out.append(f"- e altre {len(dorm) - 5}")
        out.append("")
    dove = r["dove"]
    out.append("Dove stanno i file:")
    out.append(f"- {dove['curate']['cartella']}: le schede dei progetti e le note salvate a fine lavoro "
               f"({_note(dove['curate']['note'])})")
    out.append(f"- {dove['claude_code']['cartella']}: le note che Claude Code scrive da solo, una cartella "
               f"per progetto ({_note(dove['claude_code']['note'])})")
    for c in dove["tue"]:
        out.append(f"- {c['cartella']}: una cartella tua ({_note(c['note'])})")
    out.append(f"- {dove['copia']}: una copia del testo per la ricerca veloce")
    out.append("Tutto resta su questo computer. Le note che Claude apre passano ad Anthropic con la conversazione.")
    out.append('Per cercare: arturo memoria cerca "due parole". Per toglierne una: arturo memoria togli <nome>.')
    return "\n".join(out)


def comando_riepilogo(argv: list) -> int:
    noti = {"--json", "--tutti"}
    if any(a not in noti for a in argv):
        print("uso: arturo memoria [--tutti] [--json]", file=sys.stderr)
        return 3
    r = riepilogo()
    if "--json" in argv:
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return 0
    print(testo_riepilogo(r, tutti="--tutti" in argv))
    return 0


def main(argv: list) -> int:
    if argv and argv[0] in ("-h", "--help", "aiuto", "help"):
        print(AIUTO)
        return 0
    if not argv or all(a.startswith("--") for a in argv):
        return comando_riepilogo(argv)
    if argv[0] == "stato":
        return stato()
    if argv == ["accendi"]:
        return interruttore(True)
    if argv == ["spegni"]:
        return interruttore(False)
    if argv[0] == "cerca":
        return comando_cerca(argv[1:])
    if argv[0] == "controlla":
        return comando_controlla(argv[1:])
    if argv[0] == "scheda" and len(argv) > 1:
        return comando_scheda(argv[1:])
    if argv[0] == "nota":
        return comando_nota(argv[1:])
    if argv[0] == "ricordate":
        return comando_ricordate(argv[1:])
    if argv[0] == "togli":
        return comando_togli(argv[1:])
    if argv[0] == "igiene":
        return comando_igiene(argv[1:])
    if len(argv) == 3 and argv[0] == "cartella" and argv[1] in ("aggiungi", "togli"):
        return cartella(argv[1], argv[2])
    print(f"Errore: comando sconosciuto: \"{' '.join(argv)}\"\n\n{AIUTO}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252, Claude legge UTF-8
        try:
            flusso.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    raise SystemExit(main(sys.argv[1:]))
