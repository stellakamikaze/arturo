"""Le proposte di todo: ciò che Claude vorrebbe segnare e la persona non ha chiesto (#7364, segnalazione n. 153).

Fino al 26/12/2026 ogni /fine scriveva i suoi todo senza chiedere. Il tetto di 3 per chiusura si somma con più sessioni
al giorno, e un elenco di oltre 90 voci non serve più a nessuno. Ora il resto di un lavoro chiesto dalla persona è un
todo, tutto il resto è una proposta: aspetta qui, le chiede tutte insieme chi chiude o apre la sessione, e diventa un
todo solo con un sì. Senza risposta torna all'avvio dopo, e dopo GIORNI_ATTESA giorni esce da sola.

Ogni proposta ha un genere. Dopo NO_DI_FILA no di fila allo stesso genere Arturo non lo propone più, finché la persona
non lo riapre. Una proposta uscita senza risposta non è un no.

Il file è proposte.jsonl, accanto al registro dei todo e non dentro: una versione vecchia di Arturo su un'altra macchina
non conosce questi eventi e segnalerebbe ogni riga come illeggibile. Si scrive solo in coda, come il registro. Le
proposte restano qui anche con una fonte esterna dei task: là arriva solo il todo che la persona ha accettato.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import uuid
from pathlib import Path

import todo_store as ts

GENERI = {
    "controllo": "una prova, una verifica o una misura in più",
    "miglioria": "rendere migliore una cosa che funziona già",
    "documento": "scrivere o aggiornare una nota, una guida, un testo",
    "pulizia": "riordinare, togliere doppioni e avanzi",
    "ricerca": "approfondire, confrontare, leggere",
    "contatto": "scrivere a qualcuno o risentirlo",
    "altro": "nessuno degli altri: non si spegne mai",
}
NO_DI_FILA = 3
GIORNI_ATTESA = 30
GIORNI_RIFIUTO = 90  # una cosa già rifiutata non torna, nemmeno con parole un po' diverse
TETTO_ATTESA = 10    # proposte in attesa per progetto: oltre, prima serve una risposta
SI, NO = "sì", "no"


class NonProposta(ts.ErroreTodo):
    """La proposta non si scrive, e il messaggio dice perché. `codice` è l'uscita della CLI: 4 c'è già, 5 non va chiesta."""

    def __init__(self, testo: str, codice: int):
        super().__init__(testo)
        self.codice = codice


def percorso(file: Path | None = None) -> Path:
    return (file or ts.percorso()).with_name("proposte.jsonl")


def _eventi(file: Path) -> list:
    """Gli eventi leggibili, una volta sola e in ordine di ora, le nascite per prime. Una riga rotta si salta."""
    visti, fuori = set(), []
    for riga in ts._righe(file):
        try:
            e = json.loads(riga)
        except ValueError:
            continue
        if not (isinstance(e, dict) and isinstance(e.get("dati"), dict)
                and all(isinstance(e.get(k), str) for k in ("ts", "ev", "todo", "tipo"))) or e["ev"] in visti:
            continue
        if e["tipo"] == "crea" and not (type(e.get("id")) is int and e["id"] > 0 and str(e["dati"].get("titolo") or "").strip()):
            continue
        visti.add(e["ev"])
        fuori.append(e)
    return sorted(fuori, key=lambda e: (e["tipo"] != "crea", e["ts"], e["ev"]))


def carica(file: Path | None = None) -> dict:
    """{"proposte": {uid: proposta}, "no": {genere: no di fila}, "ultimo": ora dell'ultimo evento}."""
    eventi = _eventi(percorso(file))
    numeri = ts._numeri([(None, None, e, None) for e in eventi])
    proposte, serie = {}, {}
    for e in eventi:
        d = e["dati"]
        if e["tipo"] == "crea":
            campi = {k: ts.pulisci(d[k]) for k in ts.CAMPI if isinstance(d.get(k), str)}
            genere = d.get("genere") if d.get("genere") in GENERI else "altro"
            proposte.setdefault(e["todo"], {**campi, "uid": e["todo"], "id": numeri[e["todo"]], "genere": genere,
                                            "progetto": ts.nome_progetto(campi.get("progetto") or "generale"),
                                            "note": ts.pulisci(d.get("note") or ""), "nata": e["ts"],
                                            "esito": "", "risposta": "", "motivo": "", "todo": None})
        elif e["tipo"] == "riapri":
            serie[d.get("genere")] = 0
        elif e["todo"] in proposte:
            p = proposte[e["todo"]]
            if e["tipo"] == "sposta" and d.get("progetto"):
                p["progetto"] = ts.nome_progetto(d["progetto"])
            elif e["tipo"] == "esito" and d.get("esito") in (SI, NO):
                p.update(esito=d["esito"], risposta=e["ts"], motivo=ts.pulisci(d.get("motivo") or ""), todo=d.get("numero"))
                serie[p["genere"]] = serie.get(p["genere"], 0) + 1 if d["esito"] == NO else 0
    return {"proposte": proposte, "no": {g: serie.get(g, 0) for g in GENERI},
            "ultimo": max((e["ts"] for e in eventi), default="")}


def _eta(istante: str) -> int:
    try:
        return (ts.oggi() - ts.giorno_locale(istante)).days
    except ValueError:
        return 0


def in_attesa(progetti=None, file: Path | None = None, stato: dict | None = None) -> list:
    """Le proposte senza risposta e non ancora uscite per età, le più vecchie prima. `progetti` ne tiene solo alcuni."""
    voci = (stato or carica(file))["proposte"].values()
    return sorted((p for p in voci if not p["esito"] and _eta(p["nata"]) <= GIORNI_ATTESA
                   and (progetti is None or p["progetto"] in progetti)), key=lambda p: p["id"])


def spenti(stato: dict) -> list:
    return [g for g, n in stato["no"].items() if n >= NO_DI_FILA and g != "altro"]


def _evento(stato: dict, tipo: str, uid: str, dati: dict, **altro) -> dict:
    return dict(ts._evento(tipo, uid, dati, **altro), ts=ts._dopo_di(stato["ultimo"]))


def proponi(campi: dict, genere: str, note: str = "", file: Path | None = None) -> dict:
    """Scrive una proposta. NonProposta se c'è già (un todo aperto o una proposta quasi uguale), se la persona l'ha
    rifiutata da poco, se il genere è spento o se il progetto ha già TETTO_ATTESA proposte senza risposta."""
    genere = ts.scelta(genere, tuple(GENERI), "genere")
    dati = ts.normalizza(dict({"progetto": "generale", "chi": "io"}, **campi))
    if not dati.get("titolo"):
        raise ts.ErroreTodo("il titolo non può essere vuoto")
    destino = percorso(file)
    with ts.Lucchetto(destino):
        stato = carica(file)
        if genere in spenti(stato):
            raise NonProposta(f'{NO_DI_FILA} no di fila al genere "{genere}": non proporlo. '
                              f"Se la persona lo rivuole: arturo todo generi --riapri {genere}", 5)
        if not ts.comando_fonte():
            gemello = ts.gemello_aperto(ts.carica(file)[0], dati["progetto"], dati["titolo"])
            if gemello:
                raise NonProposta(f"c'è già il todo #{gemello['id']} \"{gemello['titolo']}\": aggiungi una nota a quello", 4)
        aperte = in_attesa((dati["progetto"],), stato=stato)
        for p in stato["proposte"].values():
            if p["progetto"] != dati["progetto"] or ts.simile(dati["titolo"], p["titolo"]) < ts.SOGLIA_SIMILE:
                continue
            if p in aperte:
                raise NonProposta(f"c'è già la proposta P{p['id']} \"{p['titolo']}\", senza risposta", 4)
            if p["esito"] == NO and _eta(p["risposta"]) <= GIORNI_RIFIUTO:
                raise NonProposta(f"la persona ha già detto no a P{p['id']} \"{p['titolo']}\": non riproporla", 5)
        if len(aperte) >= TETTO_ATTESA:
            raise NonProposta(f"{dati['progetto']} ha già {len(aperte)} proposte senza risposta: prima chiedi quelle", 5)
        numero = max((p["id"] for p in stato["proposte"].values()), default=0) + 1
        uid = uuid.uuid4().hex
        ts._scrivi_molti([_evento(stato, "crea", uid, dict(dati, genere=genere, note=ts.pulisci(note or "")), id=numero)],
                         destino)
        letta = carica(file)["proposte"].get(uid)
    if not letta:
        raise ts.ErroreTodo(f"la proposta non si rilegge da {destino}: non è registrata")
    return letta


def scelte(testi: list, progetti=None, file: Path | None = None) -> list:
    """Le proposte indicate dalla persona: "P4", "4", "P4,P5" o "tutte" (quelle in attesa)."""
    voci = [v for t in testi for v in re.split(r"[,\s]+", t) if v]
    if [v.lower() for v in voci] == ["tutte"]:
        return in_attesa(progetti, file)
    per_numero = {p["id"]: p for p in carica(file)["proposte"].values()}
    fuori = []
    for v in voci:
        m = re.fullmatch(r"[Pp]?(\d+)", v)
        p = per_numero.get(int(m.group(1))) if m else None
        if p is None:
            raise ts.ErroreTodo(f'non trovo la proposta "{v}": l\'elenco è in arturo todo proposte')
        if p["esito"]:
            raise ts.ErroreTodo(f"P{p['id']} ha già una risposta: {p['esito']}" + (f", è il todo #{p['todo']}" if p["todo"] else ""))
        if p not in fuori:
            fuori.append(p)
    return fuori


def _todo_locale(p: dict, file: Path | None) -> tuple:
    try:
        t = ts.aggiungi({k: p[k] for k in ts.CAMPI if p.get(k)}, file)
        nuovo, nota = True, p["note"]
    except ts.Simile as gemello:
        t, nuovo, nota = gemello.todo, False, p["note"] or p["titolo"]
    if nota:
        ts.registra(t["id"], "nota", {"testo": nota}, file)
    return t["id"], nuovo


def _todo_esterno(p: dict, fonte: list) -> tuple:
    """Il todo accettato nella fonte esterna (docs/fonte-task.md): `aggiungi`, e la nota se c'è. Uscita 4: c'è già."""
    def lancia(*argomenti: str) -> tuple:
        try:
            r = subprocess.run([*fonte, *argomenti], timeout=120, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               stdin=subprocess.DEVNULL, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        except (OSError, subprocess.SubprocessError) as e:
            raise ts.ErroreTodo(f"la fonte dei task non risponde ({e}): P{p['id']} resta in attesa")
        return r.returncode, r.stdout.decode("utf-8", "replace").strip()

    campi = [x for k in ts.CAMPI if k != "titolo" and p.get(k) for x in (f"--{k}", p[k])]
    codice, testo = lancia("aggiungi", p["titolo"], *campi)
    m = re.search(r"#(\d+)", testo)
    if codice not in (0, 4) or not m:
        raise ts.ErroreTodo(f"la fonte dei task non ha scritto P{p['id']} (uscita {codice}): resta in attesa. {testo[-200:]}")
    nota = p["note"] or ("" if codice == 0 else p["titolo"])
    if nota:
        lancia("nota", m.group(1), nota)
    return int(m.group(1)), codice == 0


def rispondi(proposte: list, esito: str, motivo: str = "", file: Path | None = None) -> list:
    """[(proposta, numero del todo o None, True se il todo è nuovo)]. Il todo nasce prima della risposta: se qualcosa si
    interrompe in mezzo la proposta resta in attesa, e il secondo sì trova il todo quasi uguale invece di doppiarlo."""
    destino, fatte = percorso(file), []
    with ts.Lucchetto(destino):
        for p in proposte:
            stato = carica(file)
            if stato["proposte"][p["uid"]]["esito"]:
                continue  # un'altra sessione ha risposto nel frattempo
            numero, nuovo = None, False
            if esito == SI:
                fonte = ts.comando_fonte()
                numero, nuovo = _todo_esterno(p, fonte) if fonte else _todo_locale(p, file)
            dati = {"esito": esito, "motivo": ts.pulisci(motivo or ""), **({"numero": numero} if numero else {})}
            ts._scrivi_molti([_evento(stato, "esito", p["uid"], dati)], destino)
            if carica(file)["proposte"][p["uid"]]["esito"] != esito:
                raise ts.ErroreTodo(f"la risposta a P{p['id']} non si rilegge da {destino}")
            fatte.append((p, numero, nuovo))
    return fatte


def riapri(genere: str, file: Path | None = None) -> None:
    genere = ts.scelta(genere, tuple(GENERI), "genere")
    with ts.Lucchetto(percorso(file)):
        ts._scrivi_molti([_evento(carica(file), "riapri", "", {"genere": genere})], percorso(file))


def sposta(vecchio: str, nuovo: str, file: Path | None = None) -> int:
    """Le proposte in attesa seguono un progetto rinominato o unito. Torna quante."""
    if not percorso(file).exists():
        return 0
    with ts.Lucchetto(percorso(file)):
        stato = carica(file)
        voci = in_attesa((ts.nome_progetto(vecchio),), stato=stato)
        if voci:
            ts._scrivi_molti([_evento(stato, "sposta", p["uid"], {"progetto": nuovo}) for p in voci], percorso(file))
    return len(voci)


def righe(voci: list) -> list:
    """L'elenco per la persona e per Claude, uguale nella CLI, in /inizio e in /fine."""
    fuori = []
    for p in voci:
        g = ts.giorno_locale(p["nata"])
        fuori.append(f"  P{p['id']} {p['titolo']} · {p['progetto']} · {p['genere']} · proposta il {g.day}/{g.month}")
        if p["note"]:
            fuori.append(f"      {p['note'][:200]}")
    return fuori


def sezione(progetti, file: Path | None = None) -> list:
    voci = in_attesa(progetti, file)
    return ["", f"PROPOSTE CHE ASPETTANO UN SÌ ({len(voci)})", *righe(voci)] if voci else []
