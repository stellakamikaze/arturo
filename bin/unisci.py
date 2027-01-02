#!/usr/bin/env python3
"""arturo progetti unisci: due progetti doppioni diventano uno, e il nome del perdente resta valido.

Uso: arturo progetti unisci PERDENTE VINCITORE [--prova] [--json] [--solo-memoria]

Nasce dal piano di Volta del 20/11/2026 (Fase 4, #6187): in Volta c'erano doppioni come volta, herdr-arturo
e volta-celeste, e l'unione si faceva a mano. Il comando porta dal perdente al vincitore:
  - i todo del perdente, aperti e chiusi, e la sua riga di stato se è più recente; la riga del perdente
    poi si toglie, così un secondo giro sullo stesso doppione esce 2 con "è già unito";
  - gli handoff, con "- Nome:" e "- Filone:" riscritti; un nome di file già preso dal vincitore passa al
    primo minuto libero, così resta un handoff che /inizio legge; INDEX.md si rigenera;
  - la scheda: il vincitore prende negli alias il perdente e i suoi alias, i campi del codice che non ha
    (cartella, repo, macchina) e in fondo il corpo del perdente sotto "## Da <perdente> (unito il <data>)".
    La scheda del perdente va in _archive/progetti/ con `status: closed` e `unito_in:`. Se il vincitore
    non ha una scheda, la scheda del perdente diventa la sua, come in arturo progetti rinomina;
  - i link [[progetto-<perdente>]] delle altre note e il progetto delle schede dei terminali (cache/scheda);
  - nella fonte esterna dei task, se c'è, il verbo facoltativo `unisci` (docs/fonte-task.md).

Prima di scrivere il comando copia tutto quello che cambia in data/progetti/unioni/<ora>-<perdente>-in-<vincitore>/,
rilegge la copia e conta i file: se la copia non torna, si ferma senza scrivere. Il registro dei todo, le righe
di stato e INDEX.md non entrano nella copia, perché li scrivono anche le altre sessioni: dopo un guasto todo e
stato tornano con eventi nuovi in coda, e INDEX.md si rigenera (rilievo n. 31 della revisione del 4/12/2026). Schede e note
si rileggono e si scrivono sotto il lucchetto di arturo memoria; dopo un guasto, una che un'altra sessione ha riscritto
intanto resta com'è, e il messaggio la nomina (#8042). --prova stampa
l'anteprima e non scrive niente; --json dà l'anteprima o l'esito in JSON, per Volta.
Si rifiuta se i due progetti hanno due cartelle di codice con repo diversi: due codici non si uniscono qui.
--solo-memoria (9/12/2026, #7384) li unisce lo stesso: todo, stato, handoff e scheda passano al vincitore, che
non prende cartella, repo e macchina del perdente. La cartella del perdente resta su disco col suo repo, e la
scheda del vincitore la scrive sotto "## Da <perdente>", così il codice si ritrova. Serve per un repo che fa
parte di un progetto più grande (il tema grafico del server di casa). Il vincitore deve avere una scheda.

Miscellanea (22/11/2026, "Elimina progetto" di Volta, e arturo progetti elimina): un'unione con vincitore
`miscellanea` elimina il perdente. Miscellanea raccoglie la memoria dei progetti eliminati e nient'altro:
  - se non ha ancora una scheda, nasce con la prima eliminazione (titolo "Miscellanea");
  - non prende cartella, repo e macchina del perdente, e due repo diversi non fermano l'eliminazione: la
    cartella del codice resta su disco com'è, e l'anteprima lo dice;
  - la riga di stato del perdente non passa: Miscellanea non ha uno stato suo;
  - Miscellanea non si elimina e non entra in un altro progetto.
Exit: 0 fatto · 1 guasto a metà (un'eccezione: il JSON lo dice, il traceback va in errore.txt nella copia)
· 2 non si può (repo diversi, niente da unire, copia che non torna, rifiuto della fonte) · 3 uso sbagliato
o fonte giù. Con --json ogni errore porta `tipo` (gia_unito, transitorio, scelta, riparabile), `fase` e
`backup`; la copia ha esito.json con la fase raggiunta (#6314). Un secondo giro dopo un guasto a metà
riprende quello che resta: la sezione "## Da <perdente>" della scheda non si ripete e i link rimasti si finiscono.
"""
from __future__ import annotations

import contextlib
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

QUI = Path(os.path.realpath(__file__)).parent
sys.path.insert(0, str(QUI))
import contesto as cx  # noqa: E402
import progetti as pg  # noqa: E402
import rinomina as rn  # noqa: E402
sys.path.insert(0, str(QUI.parent / "hooks"))
import scheda_file as sf  # noqa: E402
import todo_proposte as tp  # noqa: E402
import todo_store as ts  # noqa: E402

ATTESA_FONTE = 300  # secondi: la fonte sposta i task uno per uno
NOME_HANDOFF = re.compile(r"^HANDOFF_(\d{4}-\d{2}-\d{2})_(\d{2})-(\d{2})\.md$")
CAMPI_CODICE = ("cartella", "repo", "macchina")
MISCELLANEA = "miscellanea"
TITOLO_MISCELLANEA = "Miscellanea"
COSA_MISCELLANEA = "Raccoglie la memoria dei progetti eliminati da Volta: todo, handoff e schede."


GIU = {"giu": True}  # l'anteprima con la fonte giù: l'unione vera non parte


# Il tipo di ogni errore, nel JSON per Volta (#6314): gia_unito non è un guasto; transitorio si riprova più
# tardi; scelta chiede una decisione alla persona; riparabile lo sistema una sessione di Arturo, poi rilancia.
TIPI = ("gia_unito", "transitorio", "scelta", "riparabile")


class Ferma(Exception):
    def __init__(self, codice: int, testo: str, tipo: str = "scelta"):
        super().__init__(testo)
        self.codice = codice
        self.tipo = tipo if tipo in TIPI else "scelta"


# Il giro in corso: la cartella della copia e la fase raggiunta. esito.json nella copia li registra, così una
# sessione di riparazione sa dove l'unione si è fermata (#6314).
CORSA: dict = {"backup": None, "fase": "raccolta"}


def fase(nome: str, **altro) -> None:
    CORSA["fase"] = nome
    if CORSA["backup"] is not None:
        dati = {"fase": nome, "fatto": nome == "fatto", **altro}
        try:
            (CORSA["backup"] / "esito.json").write_text(json.dumps(dati, ensure_ascii=False, indent=1) + "\n",
                                                        encoding="utf-8")
        except OSError:
            pass


# --- frontmatter ------------------------------------------------------------------------------------

def dividi_scheda(testo: str) -> tuple:
    """(righe del frontmatter senza i ---, corpo). Errore se il frontmatter manca o non si chiude."""
    righe = testo.splitlines(keepends=True)
    if not righe or righe[0].strip() != "---":
        raise ValueError("la scheda non ha il frontmatter")
    fine = next((i for i, r in enumerate(righe[1:], 1) if r.strip() == "---"), None)
    if fine is None:
        raise ValueError("il frontmatter della scheda non si chiude")
    return righe[1:fine], "".join(righe[fine + 1:])


def campo(fm: list, chiave: str):
    for r in fm:
        if r.startswith(chiave + ":"):
            return r[len(chiave) + 1:].strip()
    return None


def lista(valore) -> list:
    if not valore:
        return []
    return [x.strip().strip("\"'") for x in valore.strip("[]").split(",") if x.strip().strip("\"'")]


def metti(fm: list, chiave: str, valore: str) -> list:
    """Il frontmatter con `chiave: valore`, al posto della riga che c'è o in fondo."""
    fuori, messo = [], False
    for r in fm:
        if r.startswith(chiave + ":"):
            fuori.append(f"{chiave}: {valore}\n")
            messo = True
        else:
            fuori.append(r)
    if not messo:
        fuori.append(f"{chiave}: {valore}\n")
    return fuori


def nota_codice(codice: tuple | None) -> str:
    """La riga che lascia nella scheda del vincitore la cartella di codice del perdente (--solo-memoria)."""
    if not codice:
        return ""
    cartella, repo = codice
    if cartella is None:  # il repo lo dice solo la scheda: la cartella sta su un'altra macchina o non c'è più
        return f"Repo del codice: {repo}. Resta un repo a parte: l'unione ha portato qui solo la memoria."
    return (f"Cartella del codice: `{cartella}` (repo {repo or 'senza remoto'}). Resta un repo a parte: "
            "l'unione ha portato qui solo la memoria.")


def scheda_vincitrice(testo_v: str, testo_p: str, perdente: str, vincitore: str, giorno: str,
                      archivio: bool = False, codice: tuple | None = None) -> str:
    fm_v, corpo_v = dividi_scheda(testo_v)
    fm_p, corpo_p = dividi_scheda(testo_p)
    alias = [a for a in lista(campo(fm_v, "alias")) if cx.slug(a) != vincitore]
    for a in [perdente] + lista(campo(fm_p, "alias")):
        if cx.slug(a) != vincitore and cx.slug(a) not in (cx.slug(x) for x in alias):
            alias.append(a)
    fm_v = metti(fm_v, "alias", f"[{', '.join(alias)}]")
    for c in () if archivio or codice else CAMPI_CODICE:
        if not campo(fm_v, c) and campo(fm_p, c):
            fm_v = metti(fm_v, c, campo(fm_p, c))
    corpo_v = corpo_v.rstrip("\n") + "\n" if corpo_v.strip() else ""
    dentro_sezione = "\n\n".join(x for x in (nota_codice(codice), corpo_p.strip()) if x)
    unito = f"\n## Da {perdente} (unito il {giorno})\n\n{dentro_sezione}\n" if dentro_sezione else ""
    if re.search(r"^## Da " + re.escape(perdente) + r" \(unito il ", corpo_v, re.M):
        unito = ""  # un giro fermato dopo la scheda l'aveva già scritta: il secondo non la ripete (#6314)
    return "---\n" + "".join(fm_v) + "---\n" + corpo_v + unito


def scheda_archiviata(testo_p: str, vincitore: str) -> str:
    fm, corpo = dividi_scheda(testo_p)
    fm = metti(metti(fm, "status", "closed"), "unito_in", f"progetto-{vincitore}")
    return "---\n" + "".join(fm) + "---\n" + corpo


# --- raccolta ---------------------------------------------------------------------------------------

def git_remoto(cartella: Path) -> str:
    return cx.git(cartella, "remote", "get-url", "origin") if cx.e_cartella(cartella) else ""


def repo_uguale(a: str) -> str:
    """Il repo in una forma sola: git@github.com:x/y.git, https://github.com/x/y e ssh://git@github.com/x/y.git
    sono lo stesso repo. Prima del 1/12/2026 le due forme di github davano "repo diversi" (deck)."""
    a = a.strip().lower()
    a = re.sub(r"^(?:[a-z+]+://)?(?:[^@/]+@)?", "", a)
    a = re.sub(r"^([^/:]+):(?!\d)", r"\1/", a)
    return re.sub(r"(?:\.git)?/*$", "", a)


def codice_di(s: str) -> tuple:
    """(cartella risolta o None, repo o "", è un repo git) del progetto: la cartella nella base o `cartella:`
    della scheda. È codice solo un repo git su questa macchina: una `cartella:` che qui non c'è (un'altra
    macchina, una cartella cancellata) contava come codice e fermava l'unione con "repo diversi"
    (uf-deck-plenaria, 1/12/2026)."""
    cartella = rn.cartella_progetto(s)
    scheda = pg.scheda_di(s)
    testa = pg.testa(scheda) if scheda else {}
    if cartella is None and testa.get("dove"):
        cartella = Path(os.path.expanduser(testa["dove"]))
    git = bool(cartella) and cx.e_cartella(cartella) and bool(cx.git(cartella, "rev-parse", "--git-dir"))
    repo = git_remoto(cartella) if git else ""
    return (Path(os.path.realpath(cartella)) if cartella else None), (repo or testa.get("repo") or ""), git


def codici_diversi(cod_p: tuple, cod_v: tuple) -> bool:
    """Due codici che non si uniscono: due repo noti e diversi, oppure due repo git in due cartelle diverse e
    almeno uno senza remoto. Una cartella senza git (immagini, testi) non è codice: non ferma l'unione, e il
    worktree di un repo ha lo stesso remoto del repo (1/12/2026, i doppioni di ⌘T in Volta)."""
    (c_p, r_p, g_p), (c_v, r_v, g_v) = cod_p, cod_v
    if r_p and r_v:
        return repo_uguale(r_p) != repo_uguale(r_v)
    return g_p and g_v and c_p != c_v


def piano_handoff(perdente: str, vincitore: str) -> list:
    """[(origine, nome nella cartella del vincitore)]: un nome già preso passa al primo minuto libero."""
    hd_v = cx.cartella_handoff(vincitore)
    presi = {p.name for p in hd_v.iterdir()} if cx.e_cartella(hd_v) else set()
    fuori = []
    for hd_p in cx.cartelle_handoff(perdente):  # di solito una: due se c'è anche "abc-12.34" (#7519)
        fuori += _piano_cartella(hd_p, hd_v, perdente, presi)
    return fuori


def _piano_cartella(hd_p: Path, hd_v: Path, perdente: str, presi: set) -> list:
    """La parte di piano_handoff di una cartella del perdente. Aggiunge a `presi` i nomi che assegna."""
    if hd_p.is_symlink() or os.path.realpath(hd_p) != os.path.join(os.path.realpath(hd_p.parent), hd_p.name):
        # herdr-arturo -> volta (17/11/2026): spostare i file del collegamento li rinominava nella cartella stessa
        if os.path.realpath(hd_p) == os.path.realpath(hd_v):
            return []
        raise Ferma(2, f"la cartella degli handoff {hd_p} è un collegamento a {os.path.realpath(hd_p)}: "
                       "sistemala a mano, poi rilancia", "riparabile")
    fuori = []
    for p in sorted(hd_p.iterdir()):
        nome = p.name
        if nome in presi:
            m = NOME_HANDOFF.match(nome)
            if m:
                ora = dt.datetime.strptime(f"{m.group(1)} {m.group(2)}:{m.group(3)}", "%Y-%m-%d %H:%M")
                while nome in presi:
                    ora += dt.timedelta(minutes=1)
                    nome = ora.strftime("HANDOFF_%Y-%m-%d_%H-%M.md")
            elif nome.startswith("."):
                # Un file col punto (.ultimo-fine-completo) diventava "-<perdente>.ultimo-fine-completo": un nome
                # col trattino davanti e visibile (revisione del 20/11, bug 16). Il perdente va in coda e il punto resta.
                nome = f"{nome}-{perdente}"
            else:
                base, punto, est = nome.partition(".")
                nome = f"{base}-{perdente}{punto}{est}"
                while nome in presi:
                    nome = "_" + nome
        presi.add(nome)
        fuori.append((p, nome))
    return fuori


def schede_terminali(perdente: str) -> dict:
    """{file: dati nuovi} delle schede dei terminali (cache/scheda/*.json) col progetto del perdente."""
    fuori = {}
    d = cx.radice_orsa() / "cache" / "scheda"
    try:
        voci = sorted(d.glob("*.json"))
    except OSError:
        return fuori
    for f in voci:
        try:
            dati = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(dati, dict) and cx.slug(str(dati.get("progetto") or "")) == perdente:
            fuori[f] = dati
    return fuori


def chiama_fonte(argomenti: list) -> tuple:
    """(exit, JSON o None, ultima riga d'errore) del verbo unisci della fonte; None se non c'è fonte."""
    comando = ts.comando_fonte()
    if not comando:
        return None
    try:
        r = subprocess.run(comando + argomenti, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=ATTESA_FONTE, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError) as e:
        return 3, None, f"la fonte non risponde ({type(e).__name__})"
    try:
        dati = json.loads(r.stdout) if r.stdout.strip() else None
    except ValueError:
        dati = None
    errore = (r.stderr.strip().splitlines() or [""])[-1]
    return r.returncode, dati if isinstance(dati, dict) else None, errore


def esito_fonte(risposta, avvisi: list, perdente: str, prova: bool = False, dopo_copia: bool = False):
    """Il JSON della fonte, oppure None con un avviso; Ferma se la fonte rifiuta, o se è giù fuori dall'anteprima."""
    if risposta is None:
        return None
    codice, dati, errore = risposta
    if codice == 0 and dati is not None:
        avvisi.extend(str(a) for a in dati.get("avvisi") or [])
        return dati
    if codice == 2 and dati and dati.get("rifiuto"):
        raise Ferma(2, f"la fonte dei task rifiuta l'unione: {dati['rifiuto']}", "scelta")
    if codice == 2:
        avvisi.append(f"la fonte dei task non sa unire ({errore or 'verbo unisci sconosciuto'}): i task di "
                      f"{perdente} restano lì, spostali a mano")
        return None
    if prova:
        avvisi.append(f"la fonte dei task è giù (uscita {codice}): l'anteprima non conta i suoi task, e l'unione "
                      "vera aspetta che torni")
        return GIU
    if dopo_copia:
        # la fonte sposta i task uno per uno: se cade a metà, una parte può essere già passata (#6314)
        raise Ferma(3, f"la fonte dei task è caduta durante l'unione (uscita {codice}: {errore}): i file non sono "
                       "toccati, ma la fonte può aver spostato una parte dei task; rilancia l'unione quando torna",
                    "transitorio")
    raise Ferma(3, f"la fonte dei task è giù o incerta (uscita {codice}: {errore}): niente scritto, riprova dopo",
                "transitorio")


def scheda_miscellanea() -> tuple:
    """(percorso, testo) della scheda di Miscellanea da creare: dove arturo memoria scheda la scriverebbe."""
    import memoria as me  # noqa: PLC0415
    if not me.mm.memoria_accesa():
        raise Ferma(2, "la memoria di Arturo è spenta: Miscellanea non ha dove nascere (arturo memoria accendi)", "scelta")
    f = me.mm.MEMORY_DIR / "progetti" / f"progetto-{MISCELLANEA}.md"
    return f, me.testo_nuova_scheda(MISCELLANEA, COSA_MISCELLANEA, TITOLO_MISCELLANEA, "", [])


def raccogli(perdente: str, vincitore: str, solo_memoria: bool = False) -> dict:
    archivio = vincitore == MISCELLANEA
    cod_p, cod_v = codice_di(perdente), codice_di(vincitore)
    if archivio:
        cod_v = (None, "", False)
    codice_altrove = None
    if codici_diversi(cod_p, cod_v):
        if not solo_memoria:
            raise Ferma(2, f"{perdente} e {vincitore} hanno due cartelle di codice con repo diversi "
                           f"({cod_p[0]}: {cod_p[1] or 'senza repo'}; {cod_v[0]}: {cod_v[1] or 'senza repo'}). "
                           "Due codici non si uniscono qui: unisci prima i repo, tieni due progetti, o rilancia "
                           "con --solo-memoria (unisce la memoria, la cartella resta a parte)", "scelta")
        codice_altrove = (cod_p[0], cod_p[1])
    todo = rn.todo_del(perdente)
    stati = ts.stati()
    stato_p, stato_v = stati.get(perdente), stati.get(vincitore)
    porta_stato = not archivio and bool(stato_p) and (not stato_v or stato_p["ts"] > stato_v["ts"])
    handoff = piano_handoff(perdente, vincitore)
    sch_p, sch_v = pg.scheda_di(perdente), pg.scheda_di(vincitore)
    if sch_p and sch_v and os.path.samefile(sch_p, sch_v):
        sch_p = None  # una scheda collegata all'altra è già la stessa scheda
    testi = {}
    try:
        for f in (sch_p, sch_v):
            if f is not None:
                testi[f] = f.read_text(encoding="utf-8")
                dividi_scheda(testi[f])
    except (OSError, UnicodeDecodeError, ValueError) as e:
        raise Ferma(2, f"scheda non leggibile: {e}", "riparabile")
    nuova_v = False
    if archivio and sch_v is None:
        # Miscellanea nasce qui: la sua scheda la scrive scrivi(), dopo la copia di sicurezza
        sch_v, testi_v = scheda_miscellanea()
        testi[sch_v] = testi_v
        nuova_v = True
    terminali = schede_terminali(perdente)
    salta = {f for f in (sch_p, sch_v) if f is not None}
    link = {f: t for f, t in rn.link_nelle_note(perdente, vincitore, None).items() if f not in salta}
    solo_cartella = None
    if codice_altrove and sch_p and sch_v is None:
        raise Ferma(2, f"{vincitore} non ha una scheda: con --solo-memoria la scheda di {perdente} non può "
                       f"diventare la sua, perché porterebbe la cartella {cod_p[0]}. Crea prima la scheda di "
                       f"{vincitore} (arturo memoria scheda)", "scelta")
    if not (todo or stato_p or handoff or sch_p or terminali):
        # l'alias anche annidato sotto metadata:, come lo legge arturo progetti
        gia = bool(sch_v) and not nuova_v and perdente in pg.testa(sch_v)["alias"]
        # un giro fermato mentre riscriveva i link lascia solo link: il secondo giro li finisce (#6314)
        if gia and not link:
            raise Ferma(2, f"{perdente} è già unito in {vincitore}: non resta niente da unire", "gia_unito")
        if not gia and rn.cartella_progetto(perdente) is None:
            raise Ferma(2, f"non trovo niente di {perdente}: né todo, né stato, né handoff, né scheda", "scelta")
        if not gia:
            # un progetto che è solo una cartella della base (un worktree, una cartella di materiali): Volta lo
            # mostra in ⌘T, e unirlo vuol dire dare il suo nome al vincitore. Fino al 1/12/2026 usciva "non trovo
            # niente" e il doppione restava. La cartella resta dov'è; il nome apre il vincitore.
            solo_cartella = cod_p[0]
            if archivio:
                raise Ferma(2, f"{perdente} è solo la cartella {cod_p[0]}: non ha memoria da eliminare. "
                               "Spostala o cancellala tu, se non serve", "scelta")
            if sch_v is None:
                # il vincitore può essere il nome alternativo di un'altra scheda (carosello-resa sta in
                # progetto-carosello-gen.md): il nome del perdente va lì, accanto al suo
                padrone = next((s for s, v in sorted(pg.schede().items())
                                if vincitore in v["alias"] and v.get("status") != "closed"), None)
                sch_v = pg.scheda_di(padrone) if padrone else None
                if sch_v is not None:
                    testi[sch_v] = sch_v.read_text(encoding="utf-8")
            if sch_v is None:
                sch_v, testo_v = scheda_vincitore_nuova(vincitore)
                testi[sch_v] = testo_v
                nuova_v = True
    return {"todo": todo, "stato_p": stato_p, "porta_stato": porta_stato, "handoff": handoff,
            "sch_p": sch_p, "sch_v": sch_v, "testi": testi, "link": link, "terminali": terminali,
            "archivio": archivio, "nuova_v": nuova_v, "cartella_p": cod_p[0] if archivio else None,
            "solo_cartella": solo_cartella, "codice_altrove": codice_altrove}


def anteprima(perdente: str, vincitore: str, r: dict, fonte, avvisi: list) -> dict:
    rinominati = [{"da": p.name, "a": nome} for p, nome in r["handoff"] if p.name != nome]
    if r.get("archivio") and r["sch_p"]:
        scheda = (f"{r['sch_p'].name} entra in {r['sch_v'].name}" + (", che nasce adesso" if r.get("nuova_v") else "")
                  + ", l'originale va in _archive/progetti/")
    elif r["sch_p"] and r["sch_v"]:
        scheda = f"{r['sch_p'].name} entra in {r['sch_v'].name}, l'originale va in _archive/progetti/"
    elif r["sch_p"]:
        scheda = f"{r['sch_p'].name} diventa progetto-{vincitore}.md"
    elif r.get("solo_cartella"):
        scheda = (f"{perdente} è solo una cartella: il suo nome entra negli alias di {r['sch_v'].name}"
                  + (", che nasce adesso" if r.get("nuova_v") else ""))
        avvisi.append(f"la cartella {r['solo_cartella']} resta dov'è: il nome {perdente} apre {vincitore}")
    else:
        scheda = "nessuna scheda del perdente"
    if r.get("codice_altrove"):
        c, repo = r["codice_altrove"]
        dove = f"la cartella del codice {c} ({repo or 'senza remoto'}) resta dov'è" if c else f"il repo {repo} resta a parte"
        avvisi.append(f"{dove}: la scheda di {vincitore} lo nomina, e l'unione porta solo la memoria")
    if r.get("cartella_p"):
        avvisi.append(f"la cartella del codice {r['cartella_p']} resta dov'è: Miscellanea tiene solo la memoria")
    return {"perdente": perdente, "vincitore": vincitore, "todo": len(r["todo"]),
            "stato": r["porta_stato"],
            "handoff": sum(1 for p, _ in r["handoff"] if p.name.startswith("HANDOFF_")),
            "altri_file": sum(1 for p, _ in r["handoff"] if not p.name.startswith("HANDOFF_")),
            "rinominati": rinominati, "scheda": scheda, "link": len(r["link"]),
            "terminali": len(r["terminali"]), "fonte": fonte, "avvisi": avvisi}


def righe_anteprima(a: dict) -> list:
    righe = [f"{a['perdente']} → {a['vincitore']}",
             f"  todo: {a['todo']}",
             f"  riga di stato: {'sì' if a['stato'] else 'no'}",
             f"  handoff: {a['handoff']}" + (f", altri file: {a['altri_file']}" if a["altri_file"] else ""),
             f"  scheda: {a['scheda']}",
             f"  link nelle altre note: {a['link']}",
             f"  schede dei terminali: {a['terminali']}"]
    for x in a["rinominati"]:
        righe.append(f"  nome già preso: {x['da']} diventa {x['a']}")
    f = a["fonte"]
    if f and not f.get("giu"):
        righe.append(f"  fonte dei task: {f.get('task', 0)} task da spostare"
                     + (f" ({f['riassunto']})" if f.get("riassunto") else ""))
    return righe


def scheda_vincitore_nuova(vincitore: str) -> tuple:
    """(percorso, testo) di una scheda per un vincitore che non ce l'ha: tiene l'alias del perdente."""
    import memoria as me  # noqa: PLC0415
    if not me.mm.memoria_accesa():
        raise Ferma(2, f"{vincitore} non ha una scheda e la memoria di Arturo è spenta: il nome non ha dove stare "
                       "(arturo memoria accendi)", "scelta")
    f = me.mm.MEMORY_DIR / "progetti" / f"progetto-{vincitore}.md"
    return f, me.testo_nuova_scheda(vincitore, f"Il progetto {vincitore}.", "", "", [])


# --- copia di sicurezza -----------------------------------------------------------------------------

def impronta(f: Path) -> str:
    return hashlib.sha256(f.read_bytes()).hexdigest()


def copia(perdente: str, vincitore: str, r: dict) -> Path:
    """Copia ogni file che l'unione cambia, scrive il manifesto, rilegge e conta. Ferma se non torna."""
    ora = dt.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    dest = cx.radice_orsa() / "data" / "progetti" / "unioni" / f"{ora}-{perdente}-in-{vincitore}"
    # Il registro dei todo, le righe di stato e INDEX.md non entrano nella copia: li scrivono anche le altre
    # sessioni, e rimetterli dalla copia cancellava i loro passi (rilievo n. 31). Un guasto li corregge con eventi
    # inversi in coda (annulla_condivisi), e INDEX.md si rigenera.
    file = [p for p, _ in r["handoff"]] + list(r["testi"]) + list(r["link"]) + list(r["terminali"])
    manifesto = []
    n = 1
    while dest.exists():  # due giri nello stesso secondo: il secondo prende un suffisso
        n += 1
        dest = dest.with_name(f"{ora}-{n}-{perdente}-in-{vincitore}")
    dest.mkdir(parents=True, exist_ok=False)
    for n, f in enumerate(f for f in file if f.is_file() or f.is_dir()):
        copia_f = dest / "file" / f"{n:03d}-{f.name}"
        copia_f.parent.mkdir(parents=True, exist_ok=True)
        if f.is_dir():
            shutil.copytree(str(f), str(copia_f))
            manifesto.append({"origine": str(f), "copia": str(copia_f), "cartella": True})
        else:
            shutil.copy2(str(f), str(copia_f))
            manifesto.append({"origine": str(f), "copia": str(copia_f), "sha256": impronta(f)})
    (dest / "manifesto.json").write_text(json.dumps({"perdente": perdente, "vincitore": vincitore, "ora": ora,
                                                     "file": manifesto}, ensure_ascii=False, indent=1) + "\n",
                                         encoding="utf-8")
    riletto = json.loads((dest / "manifesto.json").read_text(encoding="utf-8"))["file"]
    sbagliati = [v["origine"] for v in riletto
                 if not Path(v["copia"]).exists()
                 or (not v.get("cartella") and impronta(Path(v["copia"])) != v["sha256"])]
    if len(riletto) != len(manifesto) or sbagliati:
        raise Ferma(2, f"la copia di sicurezza in {dest} non torna ({len(sbagliati)} file): niente scritto",
                    "riparabile")
    return dest


def rinfresca(backup: Path, f: Path) -> None:
    """Rifà nella copia di sicurezza un file che un'altra sessione ha cambiato dopo copia(). Si chiama sotto il suo
    lucchetto."""
    manifesto = backup / "manifesto.json"
    dati = json.loads(manifesto.read_text(encoding="utf-8"))
    voce = next((v for v in dati["file"] if v["origine"] == str(f)), None)
    if voce is None:
        voce = {"origine": str(f), "copia": str(backup / "file" / f"{len(dati['file']):03d}-{f.name}")}
        dati["file"].append(voce)
    Path(voce["copia"]).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(str(f), voce["copia"])
    voce["sha256"] = impronta(Path(voce["copia"]))
    rn.scrivi_atomico(manifesto, json.dumps(dati, ensure_ascii=False, indent=1) + "\n")


# --- scrittura --------------------------------------------------------------------------------------

@contextlib.contextmanager
def lucchetti(*file):
    """I lucchetti di più schede insieme, sempre nello stesso ordine: due unioni incrociate non si aspettano a vicenda.
    Sono quelli di arturo memoria scheda e di arturo progetti rinomina."""
    with contextlib.ExitStack() as pila:
        for f in sorted({str(f) for f in file if f is not None}):
            pila.enter_context(ts.Lucchetto(Path(f)))
        yield


def cambiata_dopo(f: Path, scritti: dict) -> bool:
    """Vero se una scheda o una nota scritta dall'unione è stata riscritta dopo da un'altra sessione."""
    try:
        return str(f) in scritti and f.is_file() and f.read_text(encoding="utf-8") != scritti[str(f)]
    except (OSError, UnicodeDecodeError):
        return True


def ripristina(backup: Path, creati: list, scritti: dict, intatti: set) -> list:
    """Rimette i file della copia di sicurezza e toglie quelli che l'unione ha creato. Torna i file non rimessi.

    `scritti` è {file: testo} delle schede e delle note già scritte: una che un'altra sessione ha cambiato dopo non si
    tocca, e finisce fra i non rimessi. `intatti` sono quelle a cui l'unione non era ancora arrivata: restano come sono."""
    voci = json.loads((backup / "manifesto.json").read_text(encoding="utf-8"))["file"]
    origini = {v["origine"] for v in voci}
    mancati = []
    for f in reversed(creati):
        if str(f) not in origini:
            try:
                with ts.Lucchetto(Path(f)) if str(f) in scritti else contextlib.nullcontext():
                    if cambiata_dopo(Path(f), scritti):
                        mancati.append(str(f))
                    else:
                        Path(f).unlink()
            except (OSError, ts.ErroreTodo):
                pass
    for v in voci:
        origine, copia_f = Path(v["origine"]), Path(v["copia"])
        if v["origine"] in intatti:
            continue
        try:
            if v["origine"] in scritti:
                with ts.Lucchetto(origine):
                    if cambiata_dopo(origine, scritti):
                        mancati.append(str(origine))
                    else:
                        shutil.copy2(str(copia_f), str(origine))
                continue
            origine.parent.mkdir(parents=True, exist_ok=True)
            if v.get("cartella"):
                if origine.exists():
                    shutil.rmtree(str(origine))
                shutil.copytree(str(copia_f), str(origine))
            else:
                shutil.copy2(str(copia_f), str(origine))
        except (OSError, ts.ErroreTodo):
            mancati.append(str(origine))
    return mancati


def annulla_condivisi(fatti: dict, perdente: str, vincitore: str, r: dict) -> list:
    """Dopo un guasto, rimette todo e righe di stato con eventi nuovi in coda, mai con la copia: i passi scritti
    intanto dalle altre sessioni restano (rilievo n. 31). Un todo che un'altra sessione ha già spostato altrove,
    o una riga di stato riscritta, non si tocca. Torna le parti non rimesse."""
    mancati = []
    if fatti.get("todo"):
        try:
            todo, _ = ts.carica()
            eventi = [ts.evento_su(todo[t["uid"]], "modifica", ts.normalizza({"progetto": t["progetto"]})) for t in r["todo"]
                      if cx.slug((todo.get(t["uid"]) or {}).get("progetto") or "") == vincitore]
            if eventi:
                ts._scrivi_molti(eventi, ts.percorso())
        except (OSError, ts.ErroreTodo):
            mancati.append(str(ts.percorso()))
    try:
        if "stato_v_prima" in fatti and (ts.stati().get(vincitore) or {}).get("riga") == r["stato_p"]["riga"]:
            prima = fatti["stato_v_prima"]
            if prima:
                ts.scrivi_stato(vincitore, prima["riga"])
            else:
                ts.togli_stato(vincitore)
        if fatti.get("stato_p_tolto") and perdente not in ts.stati():
            ts.scrivi_stato(perdente, r["stato_p"]["riga"])
    except (OSError, ts.ErroreTodo):
        mancati.append(str(ts.percorso_stati()))
    return mancati


def rigenera_index(avvisi: list) -> None:
    g = subprocess.run([sys.executable, str(QUI / "index-rigenera.py"), "--scrivi"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if g.returncode != 0:
        avvisi.append("INDEX.md non rigenerato: " + (g.stderr.strip().splitlines() or ["errore"])[-1])


def scrivi(perdente: str, vincitore: str, r: dict, avvisi: list, creati: list | None = None,
           fatti: dict | None = None) -> None:
    """`creati` riceve ogni file che non c'era prima, prima di crearlo: ripristina() li toglie. `fatti` dice
    cosa è già scritto nel registro dei todo e nelle righe di stato: annulla_condivisi() lo rimette."""
    creati = [] if creati is None else creati
    fatti = {} if fatti is None else fatti
    oggi = ts.oggi()
    giorno = f"{oggi.day}/{oggi.month}/{oggi.year}"
    if r["todo"]:
        eventi = [ts.evento_su(t, "modifica", ts.normalizza({"progetto": vincitore})) for t in r["todo"]]
        fatti["todo"] = True
        ts._scrivi_molti(eventi, ts.percorso())
        rimasti = rn.todo_del(perdente)
        if rimasti:
            raise Ferma(2, f"rileggendo il registro {len(rimasti)} todo hanno ancora {perdente}: mi fermo qui",
                        "riparabile")
    if r["porta_stato"]:
        fatti["stato_v_prima"] = ts.stati().get(vincitore)
        ts.scrivi_stato(vincitore, r["stato_p"]["riga"])
    if r["stato_p"]:
        # la riga del perdente teneva vivo il suo nome in arturo progetti, e un secondo giro passava a zero (#6213)
        fatti["stato_p_tolto"] = True
        ts.togli_stato(perdente)
    cartelle_p, hd_v = cx.cartelle_handoff(perdente), cx.cartella_handoff(vincitore)
    if r["handoff"]:
        hd_v.mkdir(parents=True, exist_ok=True)
        for p, nome in r["handoff"]:
            creati.append(hd_v / nome)
            shutil.move(str(p), str(hd_v / nome))
        for hd_p in cartelle_p:
            try:
                hd_p.rmdir()
            except OSError:
                avvisi.append(f"la cartella {hd_p} non è vuota: guarda cosa è rimasto")
        for f, testo in rn.handoff_nuovi(hd_v, perdente, vincitore).items():
            rn.scrivi_atomico(f, testo)
    index = cx.handoff_dir() / "INDEX.md"
    if index.exists():
        try:
            testo = index.read_text(encoding="utf-8")
            nuovo = rn.index_nuovi(testo, [perdente, *(d.name for d in cartelle_p)], vincitore, hd_v.name)
            for p, nome in r["handoff"]:
                if p.name != nome:
                    nuovo = nuovo.replace(f"{hd_v.name}/{p.name})", f"{hd_v.name}/{nome})")
            if nuovo != testo:
                rn.scrivi_atomico(index, nuovo)
        except (OSError, UnicodeDecodeError) as e:
            avvisi.append(f"INDEX.md non letto: {e}")
    if r["handoff"] or index.exists():
        rigenera_index(avvisi)
    sch_p, sch_v = r["sch_p"], r["sch_v"]
    # Le schede si rileggono e si scrivono sotto il lucchetto di arturo memoria: fra raccogli() e qui passano la fonte dei
    # task e la copia, e una decisione che un'altra sessione aggiungeva intanto spariva, anche dalla copia (#8042).
    with lucchetti(sch_p, sch_v):
        scrivi_schede(perdente, vincitore, r, creati, fatti, giorno)
    for f, atteso in r["link"].items():
        with lucchetti(f):
            try:
                testo = f.read_text(encoding="utf-8")
            except FileNotFoundError:
                continue  # un'altra sessione l'ha tolta o archiviata: non si ricrea
            nuovo = link_testo(testo, perdente, vincitore)
            if nuovo != atteso:
                rinfresca(CORSA["backup"], f)
            fatti.setdefault("scritti", {})[str(f)] = nuovo
            rn.scrivi_atomico(f, nuovo)
    for f in r["terminali"]:  # il progetto passa dal padrone del file di sessione, che tiene fonte e segni
        sf.imposta_progetto(f.stem, vincitore, forza=True)


def scrivi_schede(perdente: str, vincitore: str, r: dict, creati: list, fatti: dict, giorno: str) -> None:
    """Le due schede, coi loro lucchetti già presi da scrivi()."""
    sch_p, sch_v, testi = r["sch_p"], r["sch_v"], dict(r["testi"])
    for f in (sch_p, sch_v):
        if f is None or not f.is_file():
            continue
        adesso = f.read_text(encoding="utf-8")
        if adesso != testi[f]:
            dividi_scheda(adesso)
            rinfresca(CORSA["backup"], f)
            testi[f] = adesso
    scritti = fatti.setdefault("scritti", {})

    def riscrivi(f: Path, testo: str) -> None:
        scritti[str(f)] = testo
        rn.scrivi_atomico(f, testo)

    if sch_p and sch_v:
        nuovo_v = scheda_vincitrice(testi[sch_v], testi[sch_p], perdente, vincitore, giorno, r.get("archivio", False),
                                    r.get("codice_altrove"))
        if r.get("nuova_v"):
            sch_v.parent.mkdir(parents=True, exist_ok=True)
        riscrivi(sch_v, link_testo(nuovo_v, perdente, vincitore))
        radice = next((x for x in pg.radici_memoria() if dentro(sch_p, x)), sch_p.parent)
        archivio = radice / "_archive" / "progetti"
        archivio.mkdir(parents=True, exist_ok=True)
        dest = archivio / sch_p.name
        if dest.exists():
            dest = archivio / f"{sch_p.stem}-unito-{ts.oggi().isoformat()}.md"
        riscrivi(sch_p, scheda_archiviata(testi[sch_p], vincitore))
        creati.append(dest)
        os.replace(sch_p, dest)
    elif sch_p:
        dest = sch_p.with_name(f"progetto-{vincitore}.md")
        riscrivi(sch_p, rn.scheda_nuova(testi[sch_p], perdente, vincitore))
        creati.append(dest)
        scritti[str(dest)] = scritti[str(sch_p)]
        os.replace(sch_p, dest)
    elif sch_v:
        if r.get("nuova_v"):
            sch_v.parent.mkdir(parents=True, exist_ok=True)
            creati.append(sch_v)
        fm, corpo = dividi_scheda(testi[sch_v])
        alias = lista(campo(fm, "alias"))
        nota = nota_codice(r.get("codice_altrove"))
        if nota and not re.search(r"^## Da " + re.escape(perdente) + r" \(unito il ", corpo, re.M):
            corpo = corpo.rstrip("\n") + f"\n\n## Da {perdente} (unito il {giorno})\n\n{nota}\n"
        if perdente not in (cx.slug(a) for a in alias):
            fm = metti(fm, "alias", f"[{', '.join(alias + [perdente])}]")
        nuovo = "---\n" + "".join(fm) + "---\n" + corpo
        if nuovo != testi[sch_v]:
            riscrivi(sch_v, nuovo)


def dentro(f: Path, radice: Path) -> bool:
    try:
        f.relative_to(radice)
        return True
    except ValueError:
        return False


def link_testo(testo: str, perdente: str, vincitore: str) -> str:
    forma = re.compile(r"\[\[progetto-" + re.escape(perdente) + r"(?=[\]|#])")
    return forma.sub(f"[[progetto-{vincitore}", testo)


def unisci(perdente_nome: str, vincitore_nome: str, prova: bool = False, come_json: bool = False,
           solo_memoria: bool = False) -> int:
    perdente, vincitore = cx.slug(perdente_nome), cx.slug(vincitore_nome)
    if not perdente or not vincitore:
        raise Ferma(3, "i due nomi devono avere almeno una lettera o una cifra", "scelta")
    if perdente == MISCELLANEA:
        raise Ferma(3, "Miscellanea non si elimina e non entra in un altro progetto: raccoglie i progetti eliminati", "scelta")
    if perdente == vincitore:
        raise Ferma(3, f'"{perdente_nome}" e "{vincitore_nome}" sono lo stesso progetto, {vincitore}', "scelta")
    avvisi: list = []
    r = raccogli(perdente, vincitore, solo_memoria)
    fonte = esito_fonte(chiama_fonte(["unisci", perdente, vincitore, "--prova", "--json"]), avvisi, perdente, prova)
    a = anteprima(perdente, vincitore, r, fonte, avvisi)
    if prova:
        if come_json:
            print(json.dumps({**a, "prova": True, "fatto": False, "backup": None}, ensure_ascii=False))
        else:
            print("\n".join(["Prova, niente scritto:"] + righe_anteprima(a)))
            for x in avvisi:
                print(f"AVVISO: {x}")
        return 0
    backup = copia(perdente, vincitore, r)
    CORSA["backup"] = backup
    fase("copia")
    # Prima le scritture locali, che si possono rimettere dalla copia, poi la fonte esterna, che non torna
    # indietro. Fino al 22/11/2026 l'ordine era l'opposto e senza ritorno: un errore in scrivi() lasciava i task
    # della fonte già uniti, i todo spostati e gli handoff a metà (revisione del 20/11, bug 16).
    creati: list = []
    fatti: dict = {}
    try:
        fase("scrittura")
        scrivi(perdente, vincitore, r, avvisi, creati, fatti)
        if fonte is not None:
            fase("fonte")
            fatto = esito_fonte(chiama_fonte(["unisci", perdente, vincitore, "--backup", str(backup / "fonte"),
                                              "--json"]), avvisi, perdente, dopo_copia=True)
            a["fonte"] = fatto
        tp.sposta(perdente, vincitore)
    except BaseException as e:
        scritti = fatti.get("scritti") or {}
        intatti = {str(f) for f in [*r["testi"], *r["link"]]} - set(scritti)
        mancati = ripristina(backup, creati, scritti, intatti) + annulla_condivisi(fatti, perdente, vincitore, r)
        if (cx.handoff_dir() / "INDEX.md").exists():
            rigenera_index([])
        stato = (f"non ho potuto rimettere {len(mancati)} file, li trovi in {backup}: {', '.join(mancati[:3])}"
                 if mancati else f"ho rimesso tutto com'era dalla copia {backup}")
        if isinstance(e, Ferma):
            raise Ferma(e.codice, f"{e}. Unione annullata: {stato}", e.tipo) from None
        print(f"ERRORE: l'unione si è fermata a metà ({type(e).__name__}): {stato}", file=sys.stderr)
        raise
    fase("fatto", avvisi=avvisi)
    if come_json:
        print(json.dumps({**a, "prova": False, "fatto": True, "backup": str(backup)}, ensure_ascii=False))
    else:
        print("\n".join(["Fatto:"] + righe_anteprima(a)))
        for x in avvisi:
            print(f"AVVISO: {x}")
        print(f"Copia di prima: {backup}")
        print(f"Il nome {perdente} resta valido in /inizio e apre {vincitore}.")
    return 0


def main(argv: list) -> int:
    prova, come_json, solo_memoria = "--prova" in argv, "--json" in argv, "--solo-memoria" in argv
    nomi = [a for a in argv if a not in ("--prova", "--json", "--solo-memoria")]
    if len(nomi) != 2 or any(a.startswith("-") for a in nomi):
        print("uso: arturo progetti unisci PERDENTE VINCITORE [--prova] [--json] [--solo-memoria]", file=sys.stderr)
        return 3
    CORSA.update(backup=None, fase="raccolta")
    try:
        return unisci(nomi[0], nomi[1], prova, come_json, solo_memoria)
    except Ferma as e:
        return errore(nomi, str(e), e.codice, e.tipo, come_json)
    except Exception as e:  # noqa: BLE001 - un guasto a metà va detto a Volta in JSON, con la copia di prima
        import traceback
        dettaglio = traceback.format_exc()
        if CORSA["backup"] is not None:
            try:
                (CORSA["backup"] / "errore.txt").write_text(dettaglio, encoding="utf-8")
            except OSError:
                pass
        print(dettaglio, file=sys.stderr, end="")
        return errore(nomi, f"guasto durante la fase {CORSA['fase']}: {type(e).__name__}: {e}", 1, "riparabile",
                      come_json)


def errore(nomi: list, testo: str, codice: int, tipo: str, come_json: bool) -> int:
    """Esito d'errore: esito.json nella copia, se c'è; il JSON per Volta con tipo, fase e copia; la riga su stderr."""
    backup = CORSA["backup"]
    fase(CORSA["fase"], rifiuto=testo, tipo=tipo, codice=codice)
    if come_json:
        print(json.dumps({"perdente": cx.slug(nomi[0]), "vincitore": cx.slug(nomi[1]), "fatto": False,
                          "rifiuto": testo, "codice": codice, "tipo": tipo, "fase": CORSA["fase"],
                          "backup": str(backup) if backup else None}, ensure_ascii=False))
    print(f"Errore: {testo}", file=sys.stderr)
    return codice


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
