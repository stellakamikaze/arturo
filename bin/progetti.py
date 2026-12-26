#!/usr/bin/env python3
"""arturo progetti: tutti i progetti che la persona segue, letti dalla memoria che c'è già.

Uso: arturo progetti [--json]
     arturo progetti titolo <slug> "<Titolo>"
     arturo progetti rinomina VECCHIO NUOVO [--prova]   (bin/rinomina.py, proposta n. 90)
     arturo progetti unisci PERDENTE VINCITORE [--prova] [--json] [--solo-memoria]   (bin/unisci.py, #6187)
     arturo progetti doppioni [--json] [--scartate FILE]   (bin/doppioni.py, #6422: le coppie probabili)
     arturo progetti elimina PROGETTO [--prova] [--json]   (bin/elimina.py: la memoria va in Miscellanea)
     arturo progetti nuovo "NOME" --cosa "una riga" [--json]   (bin/nuovo_progetto.py: la scheda di un progetto nuovo)
     arturo progetti dove [computer|database …] [--json]   (bin/dove_task.py, #6982: dove la persona tiene i task)

Il primo modo non crea e non scrive niente: unisce per slug quello che Arturo ha già su disco.
  - le cartelle della base dei progetti (PROJECTS_BASE);
  - gli handoff (data/handoffs/<slug>/): data dell'ultimo, stato e prossimo passo dall'INDEX.md, oppure
    dall'ultimo handoff quando l'INDEX manca o è più vecchio di lui;
  - le righe di stato dei progetti (arturo todo stato);
  - le schede progetto-<slug>.md della memoria, se ci sono: la descrizione, e i campi facoltativi
    `titolo:` (il nome che la persona vede, vince sul titolo della fonte) e `alias:` (i nomi alternativi
    del progetto, come quelli della fonte: "alias: [volta-celeste, volta]");
  - il catalogo della fonte esterna dei task (fonte-task.local, verbo facoltativo "catalogo --json"): i
    progetti che stanno nello strumento della persona, con titolo, categoria e i nomi alternativi (alias).

Un nome alternativo senza handoff suoi (il nome vecchio di un progetto, il nome che ha nello strumento,
un nome la cui cartella di handoff è un collegamento a quella del progetto) entra nella voce del progetto,
in "alias". Un nome alternativo con i suoi handoff resta una voce a parte:
la persona lo apre da solo con /inizio, e dalla fonte prende solo la categoria.
Se la fonte non conosce "catalogo" o non risponde, resta l'elenco locale con un avviso.

Uscita --json: {versione, progetti: [{slug, nome, titolo, categoria, descrizione, riga, data, stato,
prossimo, filoni, cartella, handoff, alias, fonte, dove, macchine, repo}], avvisi}, dal progetto con l'handoff più recente.
Il secondo modo scrive il titolo di un progetto nella sua scheda (solo la riga `titolo:` del frontmatter,
al più 60 caratteri): lo chiama /fine quando il nome del progetto cambia. Lo slug non cambia mai.
Exit: 0 · 2 scheda che non c'è · 3 uso sbagliato.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

QUI = Path(os.path.realpath(__file__)).parent
sys.path.insert(0, str(QUI))
import contesto as cx  # noqa: E402
import todo_store as ts  # noqa: E402

VERSIONE = 1
ATTESA_FONTE = 10  # secondi: Volta rilegge l'elenco ogni 30 e non può restare appesa alla fonte
MAX_RIGA = 200
RIGHE_SCHEDA = 150  # il frontmatter sta in cima; 40 righe tagliavano 8 schede vere con answers lunghi (13/11/2026)


def percorsi_cartelle() -> dict:
    """{slug: cartella} dei progetti della base, accanto o dentro le aree (#7665), senza le nascoste, quelle
    con "_" davanti e quelle dentro un'area con "_" davanti ("_archivio")."""
    fuori = {}
    base = cx.base_progetti()
    for p in cx.cp.cartelle_progetti(base):
        nome = cx.cp.nome_noto(p, base)
        try:
            sopra = p.relative_to(base).parts
        except ValueError:
            sopra = (p.name,)
        if nome[:1] in "._" or any(x[:1] in "._" for x in sopra):
            continue
        s = cx.slug(nome)
        if s:
            fuori.setdefault(s, p)
    return fuori


def cartelle() -> dict:
    """{slug: nome} delle cartelle di progetto: il nome con cui le conoscono schede, handoff e todo."""
    base = cx.base_progetti()
    return {s: cx.cp.nome_noto(p, base) for s, p in percorsi_cartelle().items()}


def collegata(d: Path) -> bool:
    """Una cartella di handoff che è un collegamento a quella di un altro progetto (herdr-arturo -> volta,
    dopo un'unione): quegli handoff sono dell'altro. Contarli lasciava il nome vecchio in elenco come
    progetto a parte, e Volta proponeva di unire due progetti già uniti (21/11/2026)."""
    try:
        if not d.is_symlink():
            return False
        vera = Path(os.path.realpath(d))
        return vera.name != d.name and vera.parent == Path(os.path.realpath(d.parent))
    except OSError:
        return False


def ultimi_handoff() -> dict:
    """{slug: (nome cartella, data, percorso dell'ultimo handoff)}: si leggono solo i nomi dei file.
    Un collegamento alla cartella di un altro progetto non conta (collegata)."""
    fuori = {}
    try:
        voci = sorted(cx.handoff_dir().iterdir())
    except OSError:
        return fuori
    for d in voci:
        if d.name.startswith(".") or d.name == cx.SENZA_PROGETTO or not cx.e_cartella(d) or collegata(d):
            continue
        lista = cx.handoff_in([d])
        s = cx.slug(d.name)
        if lista and s and (s not in fuori or lista[0][0] > fuori[s][2].name):
            fuori[s] = (d.name, lista[0][1], lista[0][3])
    return fuori


def righe_index(ix) -> dict:
    """{slug: {file, stato, prossimo, filoni}} dalla riga più recente di ogni progetto nell'INDEX."""
    fuori = {}
    for r in ix.leggi_index(cx.handoff_dir() / "INDEX.md"):
        cartella = r["file"].split("/")[0] if "/" in r["file"] else ix.slug_etichetta(r["etichetta"])
        s = cx.slug(cartella)
        if not s:
            continue
        v = fuori.setdefault(s, {"file": "", "stato": "", "prossimo": "", "etichette": set()})
        v["etichette"].add(r["etichetta"])
        nome_file = r["file"].split("/")[-1]
        if nome_file >= v["file"]:
            v.update(file=nome_file, stato=r["stato"], prossimo=r["prossimo"])
    for v in fuori.values():
        v["filoni"] = len(v.pop("etichette"))
    return fuori


MAX_TITOLO = 60


def radici_memoria() -> list:
    try:
        sys.path.append(str(QUI.parent / "hooks"))
        import melchior_match as mm
        return list(mm.radici())
    except Exception:  # la memoria è facoltativa: una sua rottura non ferma l'elenco
        return []


def scheda_di(slug: str):
    """Il file progetto-<slug>.md della memoria, o None."""
    for radice in radici_memoria():
        try:
            for f in sorted(radice.rglob(f"progetto-{slug}.md")):
                if not any(p[:1] in "._" for p in f.relative_to(radice).parts):
                    return f
        except OSError:
            continue
    return None


def schede() -> dict:
    """{slug: {descrizione, titolo, alias}} dalle schede progetto-<slug>.md della memoria. Senza memoria: {}."""
    radici = radici_memoria()
    fuori = {}
    for radice in radici:
        try:
            trovate = sorted(radice.rglob("progetto-*.md"))
        except OSError:
            continue
        for f in trovate:
            # la storia di una nota divisa (progetto-x-storia.md) non è un progetto
            if any(p[:1] in "._" for p in f.relative_to(radice).parts) or f.stem.endswith("-storia"):
                continue
            s = cx.slug(f.stem[len("progetto-"):])
            if not s or s in fuori:
                continue
            fuori[s] = testa(f)
    return fuori


def testa(f: Path) -> dict:
    """Descrizione, titolo, alias, dove sta il codice (cartella, macchina, repo) e status dal frontmatter
    di una scheda; i campi che mancano restano vuoti."""
    v = {"descrizione": "", "titolo": "", "alias": [], "dove": "", "macchine": [], "repo": "", "status": ""}
    try:
        with open(f, encoding="utf-8", errors="replace") as fh:
            righe = [next(fh, "") for _ in range(RIGHE_SCHEDA)]
    except OSError:
        return v
    if not righe or righe[0].strip() != "---":
        return v
    # Le chiavi valgono in cima e annidate (sotto `metadata:`), e gli elenchi in riga ("[a, b]") o a
    # trattini: la memoria riscrive le schede così, e un alias annidato restava fuori (1/12/2026, i
    # worktree arturo-* comparivano in Volta come progetti a parte). Una chiave in cima vince su
    # un'annidata; gli elenchi si sommano.
    elenchi = {"alias": "alias", "macchina": "macchine"}
    scalari = {"description": "descrizione", "titolo": "titolo", "cartella": "dove", "repo": "repo", "status": "status"}
    presi, aperto = set(), None
    for r in righe[1:]:
        if r.strip() == "---":
            break
        if aperto and r.lstrip().startswith("- "):
            v[aperto].append(r.lstrip()[2:])
            continue
        aperto = None
        chiave, _, valore = r.partition(":")
        in_cima, chiave, valore = not r[:1].isspace(), chiave.strip(), valore.strip()
        if chiave in elenchi:
            if valore:
                v[elenchi[chiave]] += valore.strip("[]").split(",")
            else:
                aperto = elenchi[chiave]
        elif chiave in scalari and valore and (in_cima or scalari[chiave] not in presi):
            v[scalari[chiave]] = valore.strip("\"'")
            if in_cima:
                presi.add(scalari[chiave])
    v["descrizione"] = corta(v["descrizione"])
    v["titolo"] = corta(v["titolo"])[:MAX_TITOLO]
    pulite = lambda xs: [x.strip().strip("\"'") for x in xs if x.strip().strip("\"'")]
    v["alias"] = list(dict.fromkeys(a for a in (cx.slug(x) for x in pulite(v["alias"])) if a))
    v["macchine"] = list(dict.fromkeys(pulite(v["macchine"])))
    return v


def descrizione(f: Path) -> str:
    return testa(f)["descrizione"]


def corta(testo: str) -> str:
    testo = " ".join(ts.pulisci(testo or "").split())
    return testo if len(testo) <= MAX_RIGA else testo[:MAX_RIGA - 1].rstrip() + "…"


def catalogo_fonte(avvisi: list) -> list:
    """Le voci del catalogo della fonte esterna: [{slug, titolo, categoria, alias}]. Senza fonte: []."""
    comando = ts.comando_fonte()
    if not comando:
        return []
    try:
        r = subprocess.run(comando + ["catalogo", "--json"], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=ATTESA_FONTE, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError) as e:
        avvisi.append(f"la fonte dei task non risponde a catalogo ({type(e).__name__}): elenco senza i suoi progetti")
        return []
    if r.returncode == 2:
        avvisi.append("la fonte dei task non ha il verbo catalogo: elenco senza i suoi progetti e senza alias")
        return []
    try:
        voci = json.loads(r.stdout)["progetti"] if r.returncode == 0 else None
    except (ValueError, KeyError, TypeError):
        voci = None
    if not isinstance(voci, list):
        avvisi.append(f"la fonte dei task ha risposto male a catalogo (uscita {r.returncode}): elenco senza i suoi progetti")
        return []
    fuori = []
    for v in voci:
        if not isinstance(v, dict) or not cx.slug(str(v.get("slug") or "")):
            continue
        alias = v.get("alias") if isinstance(v.get("alias"), list) else []
        fuori.append({"slug": cx.slug(str(v["slug"])), "titolo": corta(str(v.get("titolo") or "")),
                      "categoria": corta(str(v.get("categoria") or "")),
                      "alias": [a for a in (cx.slug(str(x)) for x in alias) if a]})
    return fuori


def locali() -> dict:
    """Le voci dalla memoria su file, per slug."""
    ix = cx.modulo_index()
    dirs, ultimi, index, note = cartelle(), ultimi_handoff(), righe_index(ix), schede()
    stati = {}
    for nome, v in ts.stati().items():
        stati.setdefault(cx.slug(nome), v)
    voci = {}
    # una scheda aperta è un progetto anche senza cartella né handoff: il catalogo sono le schede della memoria (13/11/2026)
    aperte = {s for s, n in note.items() if n.get("status") != "closed"}
    for s in sorted(set(dirs) | set(ultimi) | set(stati) | aperte):
        fonte = [n for n, c in (("cartella", dirs), ("handoff", ultimi), ("stato", stati), ("scheda", note)) if s in c]
        v = {"slug": s, "nome": dirs.get(s) or (ultimi[s][0] if s in ultimi else s), "titolo": "", "categoria": "",
             "descrizione": note.get(s, {}).get("descrizione", ""), "riga": "", "data": "", "stato": "", "prossimo": "", "filoni": 0,
             "cartella": s in dirs, "handoff": s in ultimi, "alias": [], "fonte": fonte,
             "dove": note.get(s, {}).get("dove", ""), "macchine": note.get(s, {}).get("macchine", []),
             "repo": note.get(s, {}).get("repo", "")}
        if s in ultimi:
            _, v["data"], percorso = ultimi[s]
            riga = index.get(s)
            if riga and riga["file"] >= percorso.name:
                v.update(stato=riga["stato"], prossimo=corta(riga["prossimo"]), filoni=riga["filoni"])
            else:  # l'INDEX manca o è rimasto indietro: vale l'ultimo handoff
                try:
                    testo = percorso.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    testo = ""
                v.update(stato=ix.stato_handoff(testo), prossimo=corta(ix.prossimo_handoff(testo)),
                         filoni=riga["filoni"] if riga else 1)
        v["riga"] = corta(stati[s]["riga"]) if s in stati else v["prossimo"]
        v["titolo"] = note.get(s, {}).get("titolo", "")
        voci[s] = v
    return voci


def catalogo_schede() -> list:
    """Le schede con titolo o alias, nella forma del catalogo della fonte: i loro nomi alternativi si
    fondono come quelli della fonte, e il titolo della scheda vince (fondi lo tiene)."""
    return [{"slug": s, "titolo": v["titolo"], "categoria": "", "alias": v["alias"]}
            for s, v in sorted(schede().items()) if v.get("alias") and v.get("status") != "closed"]


def nomi_chiusi() -> set:
    """I nomi (slug e alias) delle schede chiuse: status closed, oppure spostate in _archive/. Il catalogo
    della fonte tiene le commesse chiuse, e senza questo filtro un progetto archiviato tornava in elenco
    col suo nome della fonte (riordino del 24/11/2026)."""
    fuori = set()
    for radice in radici_memoria():
        try:
            trovate = sorted(radice.rglob("progetto-*.md"))
        except OSError:
            continue
        for f in trovate:
            parti = f.relative_to(radice).parts
            archiviata = "_archive" in parti
            if not archiviata and any(p[:1] in "._" for p in parti):
                continue
            v = testa(f)
            if archiviata or v.get("status") == "closed":
                fuori |= {cx.slug(f.stem[len("progetto-"):]), *v["alias"]}
    return fuori - {""}


def fondi(voci: dict, catalogo: list, marca: bool = True) -> dict:
    """Porta il catalogo della fonte nelle voci. Il capo di un gruppo di nomi è lo slug della fonte se ha
    handoff, altrimenti il nome con l'handoff più recente. I nomi senza handoff entrano nel capo."""
    for c in catalogo:
        gruppo = [c["slug"]] + [a for a in c["alias"] if a != c["slug"]]
        # uno slug della fonte che è già alias di una voce fusa prima (scheda o fonte) è quella voce, non un progetto nuovo
        propri = {a: v["slug"] for v in voci.values() for a in v["alias"]}
        gruppo += [propri[s] for s in list(gruppo) if s not in voci and s in propri and propri[s] not in gruppo]
        presenti = [voci[s] for s in gruppo if s in voci]
        if presenti:
            capo = max(presenti, key=lambda v: (v["handoff"] and v["slug"] == c["slug"], v["data"], v["cartella"],
                                                v["slug"] == c["slug"]))
        else:
            capo = {"slug": c["slug"], "nome": c["slug"], "titolo": "", "categoria": "", "descrizione": "", "riga": "",
                    "data": "", "stato": "", "prossimo": "", "filoni": 0, "cartella": False, "handoff": False,
                    "alias": [], "fonte": [], "dove": "", "macchine": [], "repo": ""}
            voci[c["slug"]] = capo
        for v in presenti:
            if v is capo:
                continue
            if v["handoff"]:  # un filone che la persona apre da solo: resta, con la categoria del gruppo
                v["categoria"] = v["categoria"] or c["categoria"]
                if marca and "fonte" not in v["fonte"]:
                    v["fonte"].append("fonte")
                continue
            capo["cartella"] = capo["cartella"] or v["cartella"]
            capo["filoni"] += v["filoni"]
            for campo in ("descrizione", "riga", "dove", "macchine", "repo"):
                capo[campo] = capo[campo] or v.get(campo)
            capo["fonte"] += [f for f in v["fonte"] if f not in capo["fonte"]]
            del voci[v["slug"]]
        capo["alias"] = sorted(set(capo["alias"]) | {s for s in gruppo if s != capo["slug"] and s not in voci})
        # il titolo scritto nella scheda (capo["titolo"], da locali) vince su quello della fonte
        capo["titolo"], capo["categoria"] = capo["titolo"] or c["titolo"], c["categoria"] or capo["categoria"]
        if marca and "fonte" not in capo["fonte"]:
            capo["fonte"].append("fonte")
    return voci


def elenco() -> dict:
    avvisi = []
    voci = fondi(locali(), catalogo_schede(), marca=False)
    # un nome della fonte che appartiene solo a schede chiuse non torna in elenco; se è anche di una voce viva, resta
    chiusi, vivi = nomi_chiusi(), set(voci) | {a for v in voci.values() for a in v["alias"]}
    catalogo = [c for c in catalogo_fonte(avvisi)
                if not ({c["slug"], *c["alias"]} & chiusi) or {c["slug"], *c["alias"]} & vivi]
    voci = fondi(voci, catalogo)
    ordinati = sorted(voci.values(), key=lambda v: v["slug"])
    ordinati.sort(key=lambda v: v["data"], reverse=True)
    return {"versione": VERSIONE, "progetti": ordinati, "avvisi": avvisi}


def scrivi_titolo(slug: str, titolo: str) -> int:
    """Scrive `titolo:` nel frontmatter della scheda del progetto, e solo quella riga. Atomico."""
    titolo = " ".join(str(titolo).replace('"', "'").split())[:MAX_TITOLO].strip()
    s = cx.slug(slug)
    f = scheda_di(s) if s else None
    if not f or not titolo:
        print(f"nessuna scheda progetto-{s}.md nella memoria" if titolo else "titolo vuoto", file=sys.stderr)
        return 2 if titolo else 3
    righe = f.read_text(encoding="utf-8").splitlines(keepends=True)
    if not righe or righe[0].strip() != "---":
        print(f"{f.name} non ha il frontmatter", file=sys.stderr)
        return 2
    fine = next((i for i, r in enumerate(righe[1:], 1) if r.strip() == "---"), None)
    if fine is None:
        print(f"{f.name}: frontmatter senza chiusura", file=sys.stderr)
        return 2
    nuova = f'titolo: "{titolo}"\n'
    i = next((i for i in range(1, fine) if righe[i].startswith("titolo:")), None)
    if i is not None:
        righe[i] = nuova
    else:
        dopo = next((i for i in range(1, fine) if righe[i].startswith("name:")), 0)
        righe.insert(dopo + 1, nuova)
    sys.path.insert(0, str(QUI.parent / "hooks"))
    from radici import scrivi_atomico  # noqa: PLC0415  temporaneo dal nome unico, non più fisso (4/12/2026)
    scrivi_atomico(f, "".join(righe))
    print(f"{s}: {titolo}")
    return 0


def main(argv: list) -> int:
    if any(a in ("-h", "--help", "aiuto") for a in argv):
        print(__doc__.strip())
        return 0
    if argv[:1] == ["rinomina"]:
        import rinomina
        return rinomina.main(argv[1:])
    if argv[:1] == ["unisci"]:
        import unisci
        return unisci.main(argv[1:])
    if argv[:1] == ["doppioni"]:
        import doppioni
        return doppioni.main(argv[1:])
    if argv[:1] == ["elimina"]:
        import elimina
        return elimina.main(argv[1:])
    if argv[:1] == ["nuovo"]:
        import nuovo_progetto
        return nuovo_progetto.main(argv[1:])
    if argv[:1] == ["dove"]:
        import dove_task
        return dove_task.main(argv[1:])
    if argv[:1] == ["titolo"]:
        if len(argv) != 3:
            print('uso: arturo progetti titolo <slug> "<Titolo>"', file=sys.stderr)
            return 3
        return scrivi_titolo(argv[1], argv[2])
    if [a for a in argv if a != "--json"]:
        print("uso: arturo progetti [--json]", file=sys.stderr)
        return 3
    dati = elenco()
    if "--json" in argv:
        print(json.dumps(dati, ensure_ascii=False))
        return 0
    for v in dati["progetti"]:
        pezzi = [v["titolo"] or v["nome"], v["data"] or "senza handoff", v["stato"], v["riga"]]
        print(" · ".join(p for p in pezzi if p))
    for a in dati["avvisi"]:
        print(f"AVVISO: {a}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
