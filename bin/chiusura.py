#!/usr/bin/env python3
"""arturo chiusura: /fine in due chiamate, una che prepara e una che chiude (#7750, 22/12/2026).

Prima /fine faceva lanciare una ventina di comandi, e ogni comando rilegge tutto il contesto della conversazione.
Qui girano i passi che non chiedono giudizio. Il giudizio (destino dei file, commit, todo, handoff, memoria) sta fra
le due chiamate, in shared/fine-completo.md o in shared/fine-rotazione.md, che la prima chiamata stampa.

Uso:
  arturo chiusura prepara [PROGETTO] [--rotazione] [--full] [--filone NOME]
  arturo chiusura chiudi HANDOFF [--leggero | --rotazione] [--avvisati] [-- argomenti per personale/fine-coda.py]
  arturo chiusura chiudi --vuota        niente handoff: solo il sync della config (uscita breve)

prepara, nell'ordine:
  1. bin/prova.py --elimina: una sessione di prova finisce qui;
  2. progetto, cartella, git, identità, marcatori di conflitto, commit dopo l'ultimo handoff;
  3. insieme: inventario dei file, validate del codice non salvato, todo aperti, correzioni della sessione e, nel fine
     completo, modifiche a mano, proposte e igiene della memoria;
  4. le note che Claude Code ha già scritto da solo sul progetto: i loro fatti non si riscrivono nella scheda;
  5. il file dell'handoff: il nome prenotato, il salvataggio automatico assorbito, in rotazione quello di oggi;
  6. gli handoff che usciranno, in sola lettura;
  7. ISTRUZIONI PER QUESTA CHIUSURA: il testo del fine completo o leggero, e i soli file dei casi di oggi.
Con --rotazione il fine è leggero, salvo una volta al giorno dalle 18, quando diventa completo.

chiudi, nell'ordine: la tabella "## Task Pendenti" dai todo aperti, se l'handoff non ce l'ha; il gate; gli avvisi alle
altre sessioni; bin/fine-coda.py; nel fine completo le note da annunciare, le proposte di todo che aspettano un sì
(bin/todo_proposte.py) e la domanda della settimana.

Exit di prepara: 0 pronto · 3 uso sbagliato. Exit di chiudi: quelli di bin/fine-coda.py (0 fatto, 1 gate rosso, 5 uso
sbagliato o percorso che non è un handoff...) · 2 handoff assente o illeggibile, o archivio dei todo illeggibile · 10 ci sono sessioni da avvisare, niente è partito.
Solo libreria standard, Python 3.8 o successivo. Banco: tests/test_chiusura.py.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

QUI = Path(os.path.realpath(__file__)).parent
sys.path.insert(0, str(QUI))
import contesto as cx  # noqa: E402
import handoff_profilo as hp  # noqa: E402
import todo_proposte as tp  # noqa: E402
import todo_store as ts  # noqa: E402
from avvio import arturo, dentro, git, lancia, memoria_nativa, note_native  # noqa: E402
from radici import radice_orsa, scrivi_atomico  # noqa: E402 - contesto.py mette hooks/ nel percorso

SHARED = QUI.parent / "shared"
TETTO = 28500  # oltre 30.000 caratteri Claude Code mette l'uscita in un file, e leggerla costa un giro in più
SEGNO_COMPLETO = ".ultimo-fine-completo"  # lo scrive bin/fine-coda.py
SALVATO_AUTO = "- Salvato: in automatico"  # la marca di bin/salva-automatico.py
ORA_COMPLETO = 18
MAX_VOCI = 40  # righe per elenco
MAX_NOTE = 12
GIORNI_ALTROVE = 14  # Claude Code tiene le trascrizioni 30 giorni: più indietro, una che manca non prova niente
CODICE = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".sh", ".swift", ".cs", ".go", ".rs", ".java", ".rb",
          ".php", ".vue", ".svelte", ".astro", ".css", ".scss", ".html", ".sql"}
LIMITE_VALIDATE = 240
VALIDATE = {0: "VERDE", 1: "ROSSO", 2: "INCONCLUSIVO, non vale come verde", 124: "non finito in tempo, non vale come verde"}
CHI = {"io": "Claude", "decidi": "Decidi tu"}
# Le righe della coda che hanno una spiegazione in shared/fine-coda-casi.md anche con uscita 0.
SEGNI_CODA = ("SKILL TUE NON SALVATE", "FILE TUOI NON SALVATI", "SEGRETO")


# Com'è finito un lavoro (2/1/2027, #7816): qui e non nel testo di /fine, che ha un tetto di peso.
ESITO = ["ESITI DEI LAVORI", 'Solo se in questa sessione un lavoro della persona è stato consegnato, o è arrivata la risposta: '
         'arturo esito segna "<lavoro>" --per "<chi>" --stato consegnato|accettato|rifiutato|finito '
         '--cifra "<se c\'è>" --imparato "<una cosa>" --parole "<tema, settore>" --file "<quello consegnato>" --fonte "<da dove '
         'si sa>". Solo ciò che hai visto o che ha detto la persona: un invio è consegnato, mai accettato.',
         'Se la persona ha detto o corretto la forma di un lavoro che torna, e non è già scritta: arturo lavoro forma "<lavoro>" '
         '--come "<la forma, con le sue parole>".']


def stampa(righe: list) -> None:
    print("\n".join(righe).rstrip() + "\n", flush=True)


def python(nome: str, *argomenti: str, **altro) -> tuple:
    return lancia([sys.executable, str(QUI / nome), *argomenti], **altro)


def testo_di(nome: str) -> str:
    """Un file di shared/, coi percorsi del codice scritti per intero: Read non conosce $ARTURO_CODICE."""
    try:
        testo = (SHARED / nome).read_text(encoding="utf-8")
    except OSError:
        return ""
    return testo.replace("$ARTURO_CODICE", QUI.parent.as_posix()).strip()


def accorcia(righe: list, massimo: int = MAX_VOCI) -> list:
    return righe if len(righe) <= massimo else [*righe[:massimo], f"  … e altri {len(righe) - massimo}"]


def elenco_todo(testo: str, slug: str) -> list:
    """I primi todo: con centinaia di todo l'uscita intera supererebbe il tetto di Claude Code."""
    righe = testo.splitlines() or ["  nessuno"]
    corte = accorcia(righe)
    return corte if corte is righe else [*corte, f"  elenco intero: arturo todo --progetto {slug}"]


# --- prepara: il progetto --------------------------------------------------------------------------

def comune(cartella: Path) -> str:
    """La cartella .git che tutti i worktree di un repository hanno in comune, o ""."""
    codice, testo = git(cartella, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return os.path.realpath(testo) if codice == 0 else ""


def modificati(lavoro: Path) -> list:
    """I percorsi di git status, uno per file: quelli tolti restano fuori."""
    codice, testo = git(lavoro, "-c", "core.quotePath=false", "status", "--porcelain", "-uall")
    voci = [r for r in testo.splitlines() if len(r) > 3] if codice == 0 else []
    return [r[3:].split(" -> ")[-1].strip('"') for r in voci if "D" not in r[:2]]


def con_conflitti(lavoro: Path, file: list) -> list:
    """I file coi marcatori <<<<<<< e >>>>>>> insieme: una riga di soli ======= è anche un titolo Markdown."""
    fuori = []
    for nome in file:
        f = lavoro / nome
        try:
            testo = f.read_text(encoding="utf-8") if f.stat().st_size < 2_000_000 else ""
        except (OSError, ValueError):
            continue
        if re.search(r"(?m)^<<<<<<< ", testo) and re.search(r"(?m)^>>>>>>> ", testo):
            fuori.append(nome)
    return fuori


def stato_git(lavoro: Path, dal: str) -> tuple:
    """(righe, file modificati, commit dopo l'ultimo handoff, True se è un worktree)."""
    if git(lavoro, "rev-parse", "--git-dir")[0] != 0:
        return ["GIT", "  nessun repository: se la cartella ha file da salvare, crealo (FASE 2)"], [], [], False
    ramo = git(lavoro, "branch", "--show-current")[1] or "nessun ramo"
    cartelle = git(lavoro, "rev-parse", "--path-format=absolute", "--git-dir", "--git-common-dir")[1].splitlines()
    worktree = len(cartelle) == 2 and cartelle[0] != cartelle[1]
    codice, storia = git(lavoro, "log", "--format=%h %s", *([f"--since={dal}"] if dal else ["-20"]))
    commit = storia.splitlines() if codice == 0 else []
    stato = git(lavoro, "-c", "core.quotePath=false", "status", "--short")[1].splitlines()
    file = modificati(lavoro)
    righe = ["GIT", f"  ramo: {ramo}{' (worktree)' if worktree else ''}",
             f"  commit {'dopo l’ultimo handoff' if dal else 'recenti'}: {len(commit) or 'nessuno'}",
             *accorcia([f"    {c}" for c in commit], 12),
             "  da salvare: " + ("niente" if not stato else ""), *accorcia([f"    {r}" for r in stato])]
    if file:
        codice, detto = lancia([shutil.which("bash") or "bash", (QUI / "identita-git.sh").as_posix(), "."], cwd=lavoro)
        righe += [f"  {r}" for r in detto.splitlines()]
        rotti = con_conflitti(lavoro, file)
        if rotti:
            righe.append(f"  MARCATORI DI CONFLITTO in {', '.join(rotti)}: risolvi prima del commit")
    return righe, file, commit, worktree


def validate(lavoro: Path, file: list) -> list:
    """Il validate del codice non ancora salvato. Con soli testi non parte."""
    if not any(Path(f).suffix.lower() in CODICE for f in file):
        return []
    codice, testo = lancia([shutil.which("bash") or "bash", (QUI / "validation-gate-lang.sh").as_posix(), "--mode", "quick",
                            "--dir", str(lavoro)], cwd=lavoro, limite=LIMITE_VALIDATE)
    righe = testo.splitlines()
    coda = righe[-25:] if codice == 1 else [r for r in righe if "[WARN]" in r][:8]
    return ["", f"VALIDATE DEL CODICE: {VALIDATE.get(codice, f'uscita {codice}, non vale come verde')}", *[f"  {r}" for r in coda]]


def inventario() -> tuple:
    """(righe, True se la sessione non ha prodotto niente)."""
    codice, testo = python("inventario-sessione.py", "--json", limite=150)
    try:
        inv = json.loads(testo[testo.index("{"):]) if codice == 0 else None
    except ValueError:
        inv = None
    if inv is None:
        return ["", f"INVENTARIO non riuscito (rc={codice}): ricostruisci l'elenco dei file dalla conversazione e dillo nella "
                "chiusura", f"  {testo[-200:]}"], False
    casa = str(Path.home())

    def corto(p: str) -> str:
        return "~" + p[len(casa):] if p.startswith(casa + os.sep) else p
    voci = [f"  {f['destino']} · {corto(f['path'])} · {'SI PERDE AL RIAVVIO · ' if f['volatile'] else ''}{f['motivo']}"
            for f in inv["file"]]
    voci += [f"  {o['destino']} · online: {o['tipo']} {o['id'] or ''} · {o['motivo']}" for o in inv["online"]]
    spariti = [f"  {corto(s['path'])} ({s['nota']})" for s in inv["spariti"]]
    righe = ["", f"INVENTARIO: {len(voci)} voci, col destino proposto", *accorcia(voci)]
    righe += [f"SPARITI: {len(spariti)}", *accorcia(spariti, 8)] if spariti else []
    if inv.get("skill"):
        righe.append(f"SKILL IN USO: {inv['skill']} (uno script riusabile va nella sua cartella)")
    return righe, not voci


def proposte(lavoro: Path | None, completo: bool) -> tuple:
    """(righe, file dei casi) di igiene, correzioni che tornano e Scoperta. Il fine leggero salva solo le modifiche a
    mano dall'impronta di /inizio, che la Scoperta legge dopo."""
    righe, casi = [], []
    arturo("scoperta", "confronta", cwd=lavoro)
    if not completo:
        return righe, casi
    codice, testo = arturo("memoria", "igiene", "--se-dovuta", cwd=lavoro)
    if codice == 0:
        righe += ["", testo]
    codice, testo = arturo("correzione", "ripetute", cwd=lavoro)
    if codice == 0:
        righe += ["", "CORREZIONI CHE TORNANO", testo]
        casi.append("fine-correzioni.md")
    else:
        codice, testo = arturo("scoperta", "proponi", cwd=lavoro)
        if codice == 0:
            righe += ["", testo]
            casi.append("fine-scoperta.md")
    return righe, casi


# --- prepara: le note di Claude Code ---------------------------------------------------------------

def altro_computer(precedenti: list) -> bool:
    """True se un handoff recente del progetto viene da una sessione che qui non ha lasciato la trascrizione: è di un altro
    computer. Le note di Claude Code stanno in projects/, che non viaggia; la scheda sì."""
    dal = (dt.date.today() - dt.timedelta(days=GIORNI_ALTROVE)).isoformat()
    for _nome, data, _ora, f in precedenti:
        if data < dal:
            break
        m = re.search(r"(?m)^- Sessione:[ \t]*([0-9a-fA-F-]{36})[ \t]*$", f.read_text(encoding="utf-8", errors="replace"))
        if m and not any((radice_orsa() / "projects").glob(f"*/{m.group(1)}.jsonl")):
            return True
    return False


def gia_annotato(lavoro: Path, slug: str, precedenti: list) -> list:
    """Le note che Claude Code ha già scritto da solo: nella prova del 22/12/2026 /fine le riscriveva nella scheda quattro
    volte su quattro. Con la memoria automatica spenta non esce niente, e la scheda resta l'unica memoria del progetto. In
    una cartella scelta dalla persona ci sono le note di tutti i progetti: valgono quelle dell'ultimo giorno."""
    dove, scelta = memoria_nativa(lavoro)
    note = note_native(dove) if dove else []
    if scelta:
        ieri = dt.datetime.now().timestamp() - 86400
        # lì ci sono anche le schede, scritte da /fine: non sono fatti annotati da Claude Code
        note = [f for f in note if f.stat().st_mtime >= ieri and not f.name.startswith("progetto-")]
    if not note:
        return []
    # Sugli altri computer arriva solo ciò che la coda di /fine salva (PRIVATI di bin/fine-coda.py). Di una cartella scelta
    # altrove non si sa: vale come una che non viaggia, perché un fatto scritto due volte costa meno di uno perso (#7760).
    viaggia = scelta and any(dentro(str(dove), radice_orsa() / c) for c in ("data/memory", "personale"))
    mm = cx.memoria()
    voci = []
    for f in note[:MAX_NOTE]:
        campi = mm.frontmatter(f.read_text(encoding="utf-8", errors="replace"))[0] if mm else None
        voci.append(f"  - {f.stem}: {' '.join(str(mm.campo(campi, 'description') or '').split())[:160]}" if mm else f"  - {f.stem}")
    if not viaggia and altro_computer(precedenti):
        regola = ("Il progetto si apre anche da un altro computer, dove queste note non arrivano: nella scheda metti anche i loro "
                  "fatti che valgono ancora.")
    else:
        regola = ("Nella scheda metti solo ciò che qui manca. "
                  + ("Se non manca niente, non toccarla." if cx.scheda_progetto(slug) else
                     "Non c'è ancora: creala con --cosa e --cartella, anche se non manca niente.")
                  + ("" if scelta else " Un fatto che vale per ogni progetto vuole comunque la sua nota: queste si leggono solo qui."))
    altre = [f"  … e altre {len(note) - MAX_NOTE} in {dove}"] if len(note) > MAX_NOTE else []
    return ["", "NOTE DI CLAUDE CODE, già salvate", *voci, *altre, f"  {regola}"]


# --- prepara: l'handoff ----------------------------------------------------------------------------

def file_handoff(cartella: Path, slug: str, rotazione: bool, filone: str) -> tuple:
    """(percorso, righe): il file dove questa sessione scrive il suo handoff."""
    cartella.mkdir(parents=True, exist_ok=True)
    if rotazione:
        detto = python("fine-assorbi.py", "--rotazione", "--slug", slug, "--filone", filone, "--cartella", str(cartella))[1]
        if detto.startswith("RISCRIVI: "):
            f = Path(detto.splitlines()[0][len("RISCRIVI: "):])
            return f, [f"HANDOFF: {f}", "  è la rotazione di oggi di questo filone: leggilo con Read, tieni decisioni e vicoli "
                       "ciechi che valgono ancora, aggiorna la riga Sessione e riscrivilo"]
    codice, nome = python("handoff-nome.py", "--prenota", str(cartella))
    f = cartella / (nome if codice == 0 and nome.startswith("HANDOFF_") else f"HANDOFF_{dt.datetime.now():%Y-%m-%d_%H-%M}.md")
    if f.exists():
        return f, [f"HANDOFF: {f}", "  c'è già ed è di questa sessione: leggilo con Read, poi riscrivilo"]
    righe = [f"HANDOFF: {f}"]
    ultimo = max(cartella.glob("HANDOFF_*.md"), key=lambda p: p.name, default=None)
    if ultimo and SALVATO_AUTO in ultimo.read_text(encoding="utf-8", errors="replace").splitlines():
        detto = python("fine-assorbi.py", "--handoff", str(ultimo), "--slug", slug, "--verso", str(f))[1]
        righe.append(f"  {detto}")
        righe.append("  è il salvataggio automatico di una sessione chiusa senza /fine: leggilo e porta nell'handoff richieste, "
                     "ultima risposta e lavoro aperto che valgono ancora"
                     + ("" if detto.startswith("ASSORBITO") else ". Quel file resta com'è"))
    return f, righe


def intestazione(slug: str, cartella: Path | None, lavoro: Path | None, rotazione: bool) -> list:
    ramo = f"Branch: {git(lavoro, 'branch', '--show-current')[1] or 'nessuno'}" if lavoro else "Cartella: nessuna"
    righe = ["INTESTAZIONE (copiala sotto ## Progetto)", f"- Nome: {slug} / {ramo} / Status: in progress|completato|bloccato",
             f"- Sessione: {os.environ.get('CLAUDE_CODE_SESSION_ID', '')}"]
    return righe + ([f"- Rotazione: {dt.date.today().isoformat()}"] if rotazione else [])


def in_uscita(slug: str, nuovo: Path) -> tuple:
    """(righe, True se qualcosa esce). Il conto si fa come se il nuovo handoff ci fosse già: la coda sposta solo ciò
    che questo elenco ha mostrato, e senza il -1 lo store ne terrebbe sempre uno in più."""
    codice, testo = python("handoff-retention.py", slug, *([] if nuovo.exists() else ["--keep", "4"]))
    return (["", "HANDOFF IN USCITA", testo], True) if codice == 0 and "=== IN USCITA" in testo else ([], False)


# --- prepara ---------------------------------------------------------------------------------------

def istruzioni(principale: str, casi: list, spazio: int) -> list:
    """Il testo del fine e, finché c'è posto, i file dei casi di oggi. Uno che non ci sta si dà col percorso."""
    righe = ["ISTRUZIONI PER QUESTA CHIUSURA", "", principale]
    spazio -= len(principale)
    for nome in dict.fromkeys(casi):
        testo = testo_di(nome)
        if testo and len(testo) < spazio:
            righe += ["", testo]
            spazio -= len(testo)
        else:
            righe += ["", f"Leggi anche {(SHARED / nome).as_posix()}"]
    return righe


def prepara(argv: list) -> int:
    nome, filone, resto = "", "", list(argv)
    if "--filone" in resto:
        i = resto.index("--filone")
        filone = resto[i + 1] if i + 1 < len(resto) else ""
        del resto[i:i + 2]
    vuole_rotazione, full = "--rotazione" in resto, "--full" in resto
    liberi = [a for a in resto if a not in ("--rotazione", "--full")]
    if any(a.startswith("-") for a in liberi) or len(liberi) > 1:
        print("uso: arturo chiusura prepara [PROGETTO] [--rotazione] [--full] [--filone NOME]", file=sys.stderr)
        return 3
    nome = liberi[0] if liberi else ""

    codice, testo = python("prova.py", "--elimina")
    if codice == 0:
        stampa([testo, "", "ISTRUZIONI PER QUESTA CHIUSURA", "È una sessione di prova: niente fasi, chiudi con la riga qui sopra."])
        return 0

    slug, cartella, _, contenitore = cx.identifica(nome)
    qui = Path.cwd()
    if contenitore or (cartella and cartella.resolve() == Path.home().resolve()):
        slug, cartella = "", None
    lavoro = cartella
    if cartella and (not nome or dentro(str(qui), cartella) or comune(qui) == comune(cartella) != ""):
        lavoro = Path(git(qui, "rev-parse", "--show-toplevel")[1]) if comune(qui) else cartella  # da un worktree resta il worktree
    hdir = cx.cartella_handoff(slug) if slug else None
    precedenti = cx.handoff_di(slug) if slug else []
    completo = not vuole_rotazione
    if vuole_rotazione and dt.datetime.now().hour >= ORA_COMPLETO:
        segno = hdir / SEGNO_COMPLETO if hdir else None
        completo = not (segno and segno.is_file() and segno.read_text(encoding="utf-8").strip() == dt.date.today().isoformat())

    casi, scritti = [], []

    def esce(righe: list) -> None:
        scritti.append(sum(len(r) + 1 for r in righe))
        stampa(righe)

    righe = [f"PROGETTO {slug or 'nessuno'}", f"cartella: {lavoro or 'nessuna'}"]
    if nome and slug and not cx.esiste(slug):
        righe.append(f'NOME NUOVO: "{slug}" non era ancora un progetto. Se è un refuso rilancia col nome giusto')
    file, commit, worktree = [], [], False
    if lavoro:
        altre, file, commit, worktree = stato_git(lavoro, f"{precedenti[0][1]} {precedenti[0][2]}" if precedenti else "")
        righe += altre
    with ThreadPoolExecutor(max_workers=5) as pool:
        inv = pool.submit(inventario)
        val = pool.submit(validate, lavoro, file) if lavoro else None
        todo = pool.submit(arturo, "todo", "--progetto", slug, cwd=lavoro) if slug else None
        corrente = pool.submit(arturo, "todo", "progetto") if slug else None
        corr = pool.submit(arturo, "correzione", "elenco")
        prop = pool.submit(proposte, lavoro, completo)
        fatto, vuoto = inv.result()
        righe += [*fatto, *(val.result() if val else [])]
        if todo:
            righe += ["", "TODO APERTI DEL PROGETTO", *elenco_todo(todo.result()[1], slug)]
            qui_va = corrente.result()[1].strip()
            if cx.slug(qui_va) != cx.slug(slug):
                # Una cartella che non è ancora un progetto: "ricordami di…" ha messo il todo in "generale" (X08).
                if not nome:
                    righe += ["", f'TODO DI "{qui_va}", dove finiscono quelli presi in questa cartella',
                              *elenco_todo(arturo("todo", "--progetto", qui_va)[1], qui_va)]
                righe.append(f'Da questa cartella un todo nuovo e la riga di stato vanno in "{qui_va}": aggiungi --progetto {slug}. '
                             f"Uno già preso si sposta con: arturo todo modifica ID --progetto {slug}")
        codice, testo = corr.result()
        if codice == 0 and "Nessuna correzione" not in testo:
            righe += ["", "CORREZIONI DELLA SESSIONE", testo]
        altre, dei_casi = prop.result()
    if lavoro and slug:
        righe += gia_annotato(lavoro, slug, precedenti)
    righe += ["", *ESITO]
    esce(righe)

    if vuoto and not file and (not lavoro or not commit):
        esce(["SESSIONE VUOTA? L'inventario è vuoto e non c'è niente da salvare. Se la sessione non ha todo nuovi né punti "
              "pendenti, e non ha aperto un lavoro che riprende nei giorni dopo, fai solo questo: lancia",
              f'  python3 "{(QUI / "arturo").as_posix()}" chiusura chiudi --vuota',
              'e chiudi con "Non c\'era niente da salvare". Altrimenti segui le istruzioni.'])

    comando = f'python3 "{(QUI / "arturo").as_posix()}" chiusura chiudi'
    opzione = "" if not vuole_rotazione else " --rotazione" if completo else " --leggero"
    if slug:
        f, righe = file_handoff(hdir, hdir.name, vuole_rotazione, filone)
        righe += intestazione(slug, cartella, lavoro, vuole_rotazione)
        if not hp.vero(hp.carica()["archivio"]) or ts.comando_fonte():
            righe.append("TASK PENDENTI: i todo stanno in una fonte tua, la sezione ## Task Pendenti la scrivi tu")
        righe.append(f'PER CHIUDERE: {comando} "{f}"{opzione}')
        if completo:
            uscite, qualcosa = in_uscita(hdir.name, f)
            righe += uscite
            casi += ["fine-retention.md"] if qualcosa else []
        esce(righe)
    else:
        casi.append("fine-senza-progetto.md")
    casi += ["fine-worktree.md"] if worktree else []
    casi += dei_casi + (["fine-opzionali.md"] if full else [])
    if altre:
        esce(altre)

    if completo:
        principale = testo_di("fine-completo.md")
        if vuole_rotazione:
            principale += "\n\n## La rotazione" + testo_di("fine-rotazione.md").partition("\n## La rotazione")[2]
    else:
        principale = testo_di("fine-rotazione.md")
    stampa(istruzioni(principale, casi, TETTO - sum(scritti)))
    return 0


# --- chiudi ----------------------------------------------------------------------------------------

def cella(testo: str) -> str:
    return " ".join(testo.split()).replace("|", "\\|")


def con_i_todo(testo: str, slug: str) -> str:
    """L'handoff con la tabella dei todo aperti del progetto. Quella che Claude ha scritto da sé resta."""
    if re.search(r"(?mi)^##?[ \t]*task[ \t]+pendenti", testo):
        return testo
    todo = [t for t in ts.carica()[0].values() if cx.slug(t["progetto"]) == cx.slug(slug) and t["stato"] in ts.APERTI]
    righe = ["## Task Pendenti"]
    if todo:
        righe += ["", "| ID | Progetto | Priorità | Task | Status | Descrizione | Chi |", "|----|----------|----------|------|--------|-------------|-----|"]
        for t in sorted(todo, key=lambda t: t["id"]):
            nota = t["note"][-1]["testo"] if t["note"] else t["motivo"] or t["perche"] or "Nessuna nota: basta il titolo"
            chi = CHI.get(t["chi"]) or f"Tu: {cella(t['perche']) or 'come dice il titolo'}"
            righe.append(f"| #{t['id']} | {cella(t['progetto'])} | {t['priorita']} | {cella(t['titolo'])} | {t['stato']} | {cella(nota)} | {chi} |")
    else:
        righe.append("Nessun task pendente.")
    blocco = "\n".join(righe) + "\n\n"
    m = re.search(r"(?m)^## (?:In sospeso|Note in attesa del sì|Idee)", testo)
    return testo[:m.start()] + blocco + testo[m.start():] if m else testo.rstrip() + "\n\n" + blocco


def spiegazione(perche: str) -> list:
    return ["", f"ISTRUZIONI: {perche}", testo_di("fine-coda-casi.md")]


def da_cestinare(handoff: Path) -> list:
    """I file delle righe "- Cestino, aspetta il sì: PERCORSO" ancora sul disco, di questo handoff e degli ultimi del
    progetto (#7652)."""
    fuori = []
    for f in [handoff] + sorted(handoff.parent.glob("HANDOFF_*.md"), reverse=True)[:10]:
        try:
            testo = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for v in re.findall(r"(?m)^- Cestino, aspetta il sì:[ \t]*`?([^`\n]+?)`?[ \t]*$", testo):
            if v not in fuori and os.path.lexists(os.path.expanduser(v)):
                fuori.append(v)
    return fuori


def da_chiedere(handoff: Path) -> list:
    """Le proposte di todo senza risposta del progetto e di "generale", con la domanda (#7364). Escono qui e non in prepara:
    questa chiusura ne ha appena scritte di sue. In rotazione non escono, perché nessuno risponde."""
    m = re.search(r"(?m)^- Nome:[ \t]*([^/\n]+)", handoff.read_text(encoding="utf-8", errors="replace"))
    progetti = {ts.nome_progetto(n) for n in (m.group(1) if m else "", handoff.parent.name, "generale") if n.strip()}
    righe = tp.sezione(progetti)
    return righe and [*righe[1:], "", "DOMANDA DELLE PROPOSTE, in fondo alla chiusura: una riga per proposta, col suo numero e parole tue, poi "
                      "\"Queste cose non me le hai chieste. Quali tengo? **tutte**, i numeri (**P4 P6**) o **nessuna**: quelle che non "
                      "nomini le lascio perdere\". Alla risposta: arturo todo accetta P4 P6, arturo todo rifiuta per le altre, poi "
                      "rilancia questo comando, che le salva. Senza risposta non rifiutare niente: tornano al prossimo /inizio."]


def chiudi(argv: list) -> int:
    suoi = argv[argv.index("--"):] if "--" in argv else []
    propri = argv[:argv.index("--")] if "--" in argv else list(argv)
    opzioni = {a for a in propri if a.startswith("--")}
    liberi = [a for a in propri if not a.startswith("--")]
    vuota = "--vuota" in opzioni
    if opzioni - {"--vuota", "--leggero", "--rotazione", "--avvisati"} or len(liberi) != (0 if vuota else 1):
        print("uso: arturo chiusura chiudi HANDOFF [--leggero | --rotazione] [--avvisati] | --vuota", file=sys.stderr)
        return 5
    completo = not vuota and not opzioni & {"--leggero", "--rotazione"}
    coda = []
    if not vuota:
        f = Path(liberi[0]).expanduser()
        if not f.is_file():
            print(f"chiusura: l'handoff non c'è: {f}. Scrivilo con Write, poi rilancia.", file=sys.stderr)
            return 2
        # Prima di leggere e di scrivere: con un percorso sbagliato la tabella dei task finiva in un file qualsiasi, e il
        # controllo di fine-coda.py arrivava dopo (#8042). La cartella è la stessa che controlla lei.
        radice = Path(os.environ.get("FINE_CODA_CLAUDE") or radice_orsa()) / "data" / "handoffs"
        if f.suffix != ".md" or f.name == "INDEX.md" or not dentro(f, radice):
            print(f"chiusura: {f} non è un handoff di {radice}: non l'ho toccato. Passa il file che arturo chiusura prepara ha "
                  "indicato.", file=sys.stderr)
            return 5
        try:
            testo = f.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as e:
            print(f"chiusura: l'handoff non si legge ({type(e).__name__}): {f}. Non l'ho toccato: riscrivilo con Write in "
                  "UTF-8, poi rilancia.", file=sys.stderr)
            return 2
        if hp.vero(hp.carica()["archivio"]) and not ts.comando_fonte():
            m = re.search(r"(?m)^- Nome:[ \t]*([^/\n]+)", testo)
            nuovo = con_i_todo(testo, m.group(1).strip() if m else f.parent.name)
            if nuovo != testo:
                scrivi_atomico(f, nuovo)
        codice, detto = lancia([shutil.which("bash") or "bash", (QUI / "handoff-gate.sh").as_posix(), str(f)])
        if codice != 0:
            stampa([detto, "", "ISTRUZIONI: correggi solo le righe nominate, nell'handoff e nell'archivio dei todo, poi rilancia "
                    f"questo comando. Le regole della tabella stanno in {(SHARED / 'fine-handoff.md').as_posix()}. Niente è stato salvato."])
            return codice
        coda = ["--handoff", str(f), *sorted(opzioni & {"--leggero", "--rotazione"})]
    if "--avvisati" not in opzioni:
        codice, detto = python("fine-coda.py", "--avvisi", limite=180)
        if codice == 0:
            stampa([detto, "", "ISTRUZIONI: per ogni riga AVVISA manda un SendMessage a quella sessione, col nome di ListAgents e i "
                    "file della riga (#6275). Poi rilancia questo comando con --avvisati. Niente è stato salvato."])
            return 10
    codice, detto = python("fine-coda.py", *coda, *suoi, limite=590)
    stampa([detto, f"rc della coda: {codice}"])
    if codice != 0 or any(s in detto for s in SEGNI_CODA):
        stampa(spiegazione("cerca qui sotto l'uscita o la riga della coda, sistema e rilancia questo comando."))
    if completo and codice in (0, 3, 9):
        fatto, detto = arturo("memoria", "ricordate", "--annuncia")
        if fatto == 0:
            stampa(["DA METTERE NELLA CHIUSURA, com'è, prima della riga finale:", detto])
        proposte_aperte = da_chiedere(Path(liberi[0]).expanduser())
        if proposte_aperte:
            stampa(proposte_aperte)
        scarti = da_cestinare(Path(liberi[0]).expanduser())
        if scarti:
            stampa(["DOMANDA, ultima riga della chiusura: l'elenco qui sotto e \"Li metto nel Cestino? **sì**\". Un sì solo vale per "
                    "tutto il gruppo: poi `arturo versioni cestina FILE...`.", *("- " + v for v in scarti)])
        fatto, detto = arturo("segnala", "chiedi")
        if fatto == 0:
            stampa(["DOMANDA DELLA SETTIMANA, in fondo alla chiusura: \"In questi giorni Arturo ti ha fatto perdere tempo, o c'è una "
                    "cosa che vorresti facesse?\" Se racconta, segui /segnala. Se non la vuole più: arturo segnala basta"])
    return codice


def main(argv: list) -> int:
    if argv and argv[0] == "prepara":
        return prepara(argv[1:])
    if argv and argv[0] == "chiudi":
        return chiudi(argv[1:])
    print(__doc__)
    return 0 if argv and argv[0] in ("-h", "--help", "aiuto", "help") else 3


if __name__ == "__main__":
    for flusso in (sys.stdin, sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main(sys.argv[1:]))
