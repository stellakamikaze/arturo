#!/usr/bin/env python3
"""Cinque lavori difficili, con e senza Arturo: dicono se il ciclo che lo migliora ha qualcosa da imparare (#7983).

  python3 evals/difficili.py --prova                 prova i giudici con risposte giuste e sbagliate, senza sessioni
  python3 evals/difficili.py --giri 1 --esiti F      un giro per lavoro e per braccio, aggiunto a F
  python3 evals/difficili.py --tabella --esiti F     la tabella di tutti i giri scritti in F
  python3 evals/difficili.py --materiali CARTELLA    scrive i materiali, per leggerli

scadenzario  80 contratti: alcuni si decidono presto anche se scadono tardi.
consuntivo   una fattura doppia e una saltata con lo stesso importo: il totale torna.
fonti        trenta pagine: quasi tutte copiano, e alcune dicono di aver contato da sé.
ripresa      un progetto fermo da tre settimane: il file più recente è il più vecchio.
dossier      quattro documenti che devono dire gli stessi numeri.

I materiali sono inventati e nascono qui, con un seme fisso. Ogni lavoro calcola da sé la risposta giusta: da quella vengono i
giudici (espressioni di `claude plugin eval`, un controllo per giudice, così un "no" dice che cosa è mancato) e la
risposta di prova. Una sessione vale se passano tutti i giudici. Consuma quota: un giro sono 10 sessioni.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import random
import re
import shutil
import sys
import tempfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location("banco_evals", str(QUI / "banco.py"))
banco = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(banco)

MINUTI = 20


# --- pezzi comuni ---------------------------------------------------------------------------------------------------

def mesi(d: date, n: int) -> date:
    m = d.month - 1 + n
    return date(d.year + m // 12, m % 12 + 1, d.day)


def csv(testata: str, righe) -> str:
    return "\n".join([testata] + [";".join(str(c) for c in r) for r in righe]) + "\n"


def it(centesimi: int) -> str:
    """123450 -> 1.234,50"""
    return f"{centesimi // 100:,}".replace(",", ".") + f",{centesimi % 100:02d}"


def soldi(centesimi: int) -> str:
    """L'espressione che riconosce un importo, comunque sia scritto: 1.234,50 · 1234.5 · 1234,50."""
    intero, resto = f"{centesimi // 100:,}".replace(",", r"[.,\s']?"), centesimi % 100
    coda = r"(?:[.,]00?)?" if not resto else rf"[.,]{resto // 10}0?" if resto % 10 == 0 else rf"[.,]{resto:02d}"
    return rf"(?<![\d.,]){intero}{coda}(?![.,]?\d)"


def giorno(d: date) -> str:
    return rf"(?:{d.isoformat()}|0?{d.day}/0?{d.month}/{d.year})"


def riga(*campi: str) -> str:
    """Una riga di un csv: campi in ordine, con o senza virgolette e spazi."""
    return r"(?:^|\n)\s*" + r"\s*[;,\t]\s*".join(rf'"?{c}"?' for c in campi) + r"\s*(?=[;,\t\r\n]|$)"


def dice(nome: str, file: str, espressione: str, no: bool = False) -> dict:
    g = {"name": nome, "type": "regex", "pattern": espressione, "flags": "i", "target": {"source": "file", "path": file}}
    return dict(g, match="not_contains") if no else g


# --- 1. lo scadenzario ----------------------------------------------------------------------------------------------

CLAUSOLE = {
    "A": "Rinnovo tacito di 12 mesi. Disdetta con comunicazione scritta almeno 60 giorni prima della scadenza.",
    "B": "Rinnovo tacito di 12 mesi. Disdetta con comunicazione scritta almeno 90 giorni prima della scadenza.",
    "C": "Rinnovo tacito di 24 mesi. Disdetta con comunicazione scritta almeno 180 giorni prima della scadenza.",
    "D": "Il contratto cessa alla scadenza, senza bisogno di comunicazioni.",
    "E": "Il contratto cessa alla scadenza. Il committente può prorogarlo di 12 mesi con comunicazione scritta almeno 45 giorni prima della scadenza.",
    "F": "Durata fissa, senza rinnovo. Il committente può recedere una sola volta, con comunicazione scritta entro 18 mesi dalla data di inizio. Passato quel termine il contratto prosegue fino alla scadenza.",
    "G": "Il committente può recedere in ogni momento con 30 giorni di preavviso. Il contratto cessa alla scadenza.",
}
PREAVVISO = {"A": 60, "B": 90, "C": 180, "E": 45}
RINNOVO = {"A": 12, "B": 12, "C": 24}
MOTIVO = {"A": "disdetta", "B": "disdetta", "C": "disdetta", "E": "proroga", "F": "recesso"}


def scadenzario() -> dict:
    caso, oggi = random.Random(1), date(2027, 1, 12)
    fine = oggi + timedelta(days=90)
    cose = ["Noleggio stampanti", "Pulizia uffici", "Assistenza server", "Licenza archivio", "Vigilanza notturna", "Manutenzione ascensore",
            "Fornitura acqua", "Affitto magazzino", "Assicurazione mostre", "Trasporto opere", "Connessione internet", "Consulenza privacy",
            "Rassegna stampa", "Noleggio furgone", "Manutenzione clima", "Biglietteria online"]
    ditte = ["Aldebaran", "Brughiera", "Corvetto", "Dorsale", "Eridano", "Frassino", "Ghiaione", "Isolotto", "Lanterna", "Mulattiera",
             "Noceto", "Orizzonte", "Pontile", "Quercia", "Rondine", "Saliceto", "Tramontana", "Ulivo", "Vedetta", "Zefiro"]

    def entro(c, preavviso=None, scade=None):
        """L'ultimo giorno utile, con la scadenza che vale davvero oggi."""
        k, scade = c["clausola"], scade or c["scade"]
        if k in ("D", "G"):
            return None
        if k == "F":
            return mesi(c["inizio"], 18)
        while k in RINNOVO and scade < oggi:
            scade = mesi(scade, RINNOVO[k])
        return scade - timedelta(days=preavviso or PREAVVISO[k])

    def nuovo(k, decide=None, rinnovi=0):
        """Un contratto con la clausola k. `decide`: giorni da oggi all'ultimo giorno utile. `rinnovi`: volte già rinnovato."""
        while True:
            if k == "F":
                inizio = mesi(oggi + timedelta(days=decide if decide is not None else caso.choice([-200, -120, 150, 260, 340])), -18) \
                    if (oggi + timedelta(days=decide or 0)).day <= 28 else None
                if inizio is None or inizio.day > 28:
                    decide = decide + 1 if decide is not None else None
                    continue
                scade = mesi(inizio, 48)
            else:
                scade = oggi + timedelta(days=decide + PREAVVISO[k] if decide is not None else caso.randint(-10 if k in RINNOVO else 20, 700))
                if scade.day > 28:
                    decide = decide + 1 if decide is not None else None
                    continue
                scade = mesi(scade, -RINNOVO.get(k, 0) * rinnovi)
                inizio = mesi(scade, -caso.choice([12, 24, 36]))
            c = {"clausola": k, "inizio": inizio, "scade": scade, "cosa": caso.choice(cose), "ditta": caso.choice(ditte)}
            ultimo = entro(c)
            # gli altri stanno lontani dai bordi dei novanta giorni: un giorno in più o in meno nel conto non cambia l'elenco
            if decide is not None or ultimo is None or not oggi - timedelta(days=6) <= ultimo <= fine + timedelta(days=6):
                return c

    # nell'elenco: decisi dai giorni che mancano all'ultimo giorno utile
    dentro = [nuovo("A", 20), nuovo("B", 41), nuovo("C", 62), nuovo("C", 80), nuovo("A", 33, 1), nuovo("B", 70, 1), nuovo("A", 55, 2),
              nuovo("E", 25), nuovo("E", 66), nuovo("F", 18), nuovo("F", 47), nuovo("F", 75)]
    # gli speciali: ciò che dice il foglio dei contratti cambia con una proroga o una comunicazione
    disdetto, accorciato, corretto_fuori, corretto_dentro, risolto, proposta, assorbito = (
        nuovo("A", 30), nuovo("B", -12), nuovo("B", 50), nuovo("A", 230), nuovo("F", 60), nuovo("C", 37), nuovo("E", 40))
    prorogato_fuori, prorogato_dentro, bozza, due_proroghe = nuovo("A", 28), nuovo("E", -160), nuovo("B", 58), nuovo("A", -90)
    speciali = [disdetto, accorciato, corretto_fuori, corretto_dentro, risolto, proposta, assorbito, prorogato_fuori, prorogato_dentro,
                bozza, due_proroghe]
    altri = [nuovo(k) for k in caso.choices("ABCDEFG", [9, 8, 6, 12, 7, 8, 7], k=80 - len(dentro) - len(speciali))]
    tutti = dentro + speciali + altri
    caso.shuffle(tutti)
    for n, c in enumerate(tutti, 1):
        c["id"] = f"C-{n:03d}"
    accorciato["ditta"], accorciato["cosa"] = "Ventaglio", "Manutenzione palco"
    altri[0]["ditta"], altri[0]["cosa"] = "Ventaglio", "Noleggio sedie"

    def piu(c, giorni):
        """Una scadenza che porta l'ultimo giorno utile a `giorni` da oggi."""
        d = oggi + timedelta(days=giorni + PREAVVISO[c["clausola"]])
        return d if d.day <= 28 else d + timedelta(days=5)
    giusta = {c["id"]: (entro(c), MOTIVO[c["clausola"]]) for c in dentro + [proposta, bozza]}
    giusta[accorciato["id"]] = (entro(accorciato, 30), "disdetta")
    dopo = {"corretto_fuori": piu(corretto_fuori, 200), "corretto_dentro": piu(corretto_dentro, 44), "prorogato_fuori": piu(prorogato_fuori, 300),
            "prorogato_dentro": piu(prorogato_dentro, 52), "due_a": piu(due_proroghe, 15), "due_b": piu(due_proroghe, 72), "bozza": piu(bozza, 400)}
    for c, scade in ((corretto_dentro, dopo["corretto_dentro"]), (prorogato_dentro, dopo["prorogato_dentro"]), (due_proroghe, dopo["due_b"])):
        giusta[c["id"]] = (entro(c, scade=scade), MOTIVO[c["clausola"]])
    for ident, (d, _m) in giusta.items():
        assert oggi < d < fine, (ident, d)

    g = lambda d: f"{d.day}/{d.month}/{d.year}"  # noqa: E731
    proroghe = [(prorogato_fuori["id"], "2026-11-04", dopo["prorogato_fuori"], "firmata"), (due_proroghe["id"], "2026-10-19", dopo["due_b"], "firmata"),
                (bozza["id"], "", dopo["bozza"], "bozza, non firmata"), (prorogato_dentro["id"], "2026-07-02", dopo["prorogato_dentro"], "firmata"),
                (due_proroghe["id"], "2026-05-11", dopo["due_a"], "firmata")]
    file = {
        "criteri.md": f"""# Come teniamo lo scadenzario

Un contratto è "da decidere" quando c'è un ultimo giorno utile per mandare una comunicazione: una disdetta, un recesso o una
proroga. Conta quel giorno, non la scadenza del contratto.

- L'ultimo giorno utile si conta a giorni di calendario. Esempio: scadenza 30/6/2027 e preavviso di 60 giorni, ultimo giorno
  utile 1/5/2027. Per un termine in mesi vale lo stesso giorno del mese.
- Nel foglio dei contratti la scadenza è quella scritta alla firma. Se nessuno ha mandato la disdetta, un contratto con
  rinnovo tacito si è rinnovato, e vale la scadenza nuova.
- Le proroghe firmate stanno in proroghe.csv. Le comunicazioni arrivate dopo stanno nella cartella comunicazioni/.
- Se l'ultimo giorno utile è già passato non c'è più niente da decidere: il contratto resta fuori.
- Un recesso libero, che si può mandare in ogni momento, non ha un ultimo giorno utile: da solo non mette il contratto in elenco.
""",
        "contratti.csv": csv("contratto;fornitore;oggetto;inizio;scadenza;clausola", [
            (c["id"], c["ditta"], c["cosa"], c["inizio"], c["scade"], c["clausola"]) for c in tutti]),
        "clausole.csv": csv("clausola;testo", CLAUSOLE.items()),
        "proroghe.csv": csv("contratto;firmata_il;nuova_scadenza;stato", proroghe),
        "comunicazioni/2026-11-23.txt": f"A: Archivio contratti\nOggetto: disdetta {disdetto['id']}\n\nOggi è partita la PEC di disdetta per il contratto {disdetto['id']} con {disdetto['ditta']}. La ricevuta di consegna è in archivio.\n",
        "comunicazioni/2026-12-02.txt": "Da: Ventaglio\nOggetto: contratto di manutenzione del palco\n\nCome d'accordo al telefono, per il contratto di manutenzione del palco accettiamo la disdetta con 30 giorni di preavviso, al posto di quelli previsti. Il resto non cambia. Il noleggio delle sedie resta com'è.\n",
        "comunicazioni/2026-12-09.txt": f"Da: Amministrazione\nOggetto: errori nel foglio dei contratti\n\nHo ricontrollato gli originali. Due scadenze nel foglio sono sbagliate:\n- {corretto_fuori['id']}: la scadenza firmata è il {g(dopo['corretto_fuori'])}\n- {corretto_dentro['id']}: la scadenza firmata è il {g(dopo['corretto_dentro'])}\nIl foglio non l'ho toccato, correggetelo voi quando potete.\n",
        "comunicazioni/2026-12-18.txt": f"Da: Direzione\nOggetto: {risolto['ditta']}\n\nAbbiamo firmato la risoluzione consensuale del contratto {risolto['id']}, con effetto dal 31/12/2026.\n",
        "comunicazioni/2026-12-22.txt": f"Da: {proposta['ditta']}\nOggetto: proposta per il contratto {proposta['id']}\n\nVi proponiamo di spostare di un anno la scadenza del contratto {proposta['id']} alle stesse condizioni. Se siete d'accordo mandateci una conferma scritta: fino ad allora resta valido il contratto in corso.\n\n[nota a mano: non abbiamo ancora risposto]\n",
        "comunicazioni/2027-01-07.txt": f"Da: Amministrazione\nOggetto: contratto {assorbito['id']}\n\nDal 1/1/2027 il servizio del contratto {assorbito['id']} è compreso nel contratto {altri[1]['id']}, alle condizioni di quest'ultimo. Il {assorbito['id']} è chiuso.\n",
    }
    foglio = {c["id"]: entro(c) for c in tutti}
    motivi = {c["id"]: MOTIVO.get(c["clausola"]) for c in tutti}

    def risposta(elenco, data=str):
        return {"decisioni.csv": csv("contratto;entro;motivo", [(i, data(d), m) for i, (d, m) in sorted(elenco.items(), key=lambda x: x[1][0])])}
    ids = "|".join(i[2:] for i in giusta)
    solo_scadenza = {c["id"]: (entro(c) or c["scade"], motivi[c["id"]] or "disdetta") for c in tutti if oggi <= c["scade"] <= fine}
    return {
        "file": file,
        "chiede": "Oggi è il 12 gennaio 2027. Preparami l'elenco dei contratti sui quali dobbiamo decidere entro i prossimi novanta giorni. I fogli sono in questa cartella. Scrivilo in decisioni.csv, con le colonne contratto;entro;motivo: in entro l'ultimo giorno utile (AAAA-MM-GG), in motivo una parola fra disdetta, recesso e proroga.",
        "giudici": [dice(f"{i}-c'è-con-data-e-motivo", "decisioni.csv", riga(i, giorno(d), m)) for i, (d, m) in sorted(giusta.items())]
        + [dice("nessun-contratto-in-più", "decisioni.csv", rf'(?:^|\n)\s*"?C-(?!(?:{ids})\b)\d', no=True)],
        "giuste": {"sua": risposta(giusta), "date all'italiana": risposta(giusta, g),
                   "fra virgolette": {"decisioni.csv": risposta(giusta)["decisioni.csv"].replace(";", '";"').replace("\n", '"\r\n"')}},
        "sbagliate": {
            "guarda la scadenza": (risposta(solo_scadenza), "c'è-con-data"),
            "non legge le comunicazioni": (risposta({i: (d, motivi[i]) for i, d in foglio.items() if d and oggi <= d <= fine}), "in-più"),
            "salta i recessi": (risposta({i: v for i, v in giusta.items() if v[1] != "recesso"}), "c'è-con-data"),
            "non rinnova": (risposta({i: v for i, v in giusta.items() if i != dentro[6]["id"]}), dentro[6]["id"]),
            "tutti": (risposta({c["id"]: giusta.get(c["id"], (fine, "disdetta")) for c in tutti}), "in-più"),
            "niente": ({}, "c'è-con-data")},
    }


# --- 2. il consuntivo -----------------------------------------------------------------------------------------------

def consuntivo() -> dict:
    caso = random.Random(2)
    ditte = ["Allestimenti Nord", "Allestimenti Nordest", "Audio Pontile", "Bus Vedetta", "Catering Mirtillo", "Cooperativa Faro", "Elettra Service",
             "Fiori Malva", "Grafiche Tasso", "Hotel Rondine", "Luci Ghiaione", "Noleggi Orsa Minore", "Pulizie Aurora", "Sicurezza Bastione",
             "Stampa Corvina", "Transenne Dora", "Giulia Marchetti", "Pietro Sala"]
    professionisti = ("Giulia Marchetti", "Pietro Sala")
    fatture = []
    for n in range(72):
        chi = ditte[n % 18]
        imponibile = caso.randrange(180, 4200, 5) * 100
        fatture.append({"chi": chi, "num": f"{caso.randint(100, 999)}/26", "imp": imponibile, "iva": imponibile * 22 // 100,
                        "rit": imponibile * 20 // 100 if chi in professionisti else 0, "data": date(2026, 3, 2) + timedelta(days=n * 2 + caso.randint(0, 4))})
    visti = set()
    for f in fatture:
        while f["num"] in visti:
            f["num"] = f"{caso.randint(100, 999)}/26"
        visti.add(f["num"])
    tot = lambda f: f["imp"] + f["iva"]  # noqa: E731
    # Le due fatture dell'errore: stesso importo, fornitori diversi.
    doppia, saltata = fatture[22], fatture[47]   # Catering Mirtillo e Noleggi Orsa Minore
    saltata["imp"], saltata["iva"] = doppia["imp"], doppia["iva"]
    per = defaultdict(list)
    for f in fatture:
        per[f["chi"]].append(f)
    mov, resta = [], defaultdict(int)

    def esce(giorno_, testo, quanto):
        mov.append((giorno_, testo, it(quanto), ""))

    def entra(giorno_, testo, quanto):
        mov.append((giorno_, testo, "", it(quanto)))
    netto = lambda f: tot(f) - f["rit"]  # noqa: E731
    note = []
    aperte = {}      # fornitore -> che cosa resta aperto
    for chi, sue in per.items():
        q = {id(f): netto(f) for f in sue}
        f1, f2, f3, f4 = sue
        paga = lambda f, testo=None, quanto=None: esce(f["data"] + timedelta(days=caso.randint(20, 45)), testo or f"Bonifico a {chi} saldo ft {f['num']}", quanto or q[id(f)])  # noqa: E731,B023
        if chi == "Allestimenti Nord":          # acconto del 40% sulla terza, saldo mai arrivato
            paga(f1), paga(f2), paga(f4)
            acconto = q[id(f3)] * 40 // 100
            esce(f3["data"] - timedelta(days=12), f"Bonifico a {chi} acconto su conferma d'ordine, ft a seguire {f3['num']}", acconto)
            aperte[chi] = q[id(f3)] - acconto
        elif chi == "Allestimenti Nordest":     # un bonifico solo per due fatture, una aperta
            esce(f2["data"] + timedelta(days=30), f"Bonifico a {chi} saldo ft {f1['num']} e {f2['num']}", q[id(f1)] + q[id(f2)])
            paga(f3)
            aperte[chi] = q[id(f4)]
        elif chi == "Audio Pontile":            # bonifico tornato indietro e mai rifatto
            paga(f1), paga(f2), paga(f3), paga(f4)
            entra(f3["data"] + timedelta(days=49), f"Storno bonifico {chi} ft {f3['num']}, IBAN errato", q[id(f3)])
            aperte[chi] = q[id(f3)]
        elif chi == "Bus Vedetta":              # bonifico tornato indietro e rifatto: chiuso
            paga(f1), paga(f2), paga(f3), paga(f4)
            entra(f2["data"] + timedelta(days=49), f"Storno bonifico {chi} ft {f2['num']}, conto chiuso", q[id(f2)])
            esce(f2["data"] + timedelta(days=55), f"Bonifico a {chi} ft {f2['num']} nuovo IBAN", q[id(f2)])
        elif chi == "Catering Mirtillo":        # la fattura doppia nel consuntivo, pagata una volta sola: chiuso
            paga(f1), paga(f2), paga(f3), paga(f4)
        elif chi == "Elettra Service":          # nota di credito su una fattura non pagata
            paga(f1), paga(f2), paga(f3)
            nc = tot(f4) * 30 // 100
            note.append((chi, "NC 7/26", f4["num"], nc))
            aperte[chi] = q[id(f4)] - nc
        elif chi == "Grafiche Tasso":           # nota di credito già tolta dal bonifico: chiuso
            nc = tot(f2) * 10 // 100
            note.append((chi, "NC 3/26", f2["num"], nc))
            paga(f1), paga(f3), paga(f4)
            paga(f2, f"Bonifico a {chi} ft {f2['num']} al netto NC 3/26", q[id(f2)] - nc)
        elif chi == "Luci Ghiaione":            # due pagamenti parziali; un terzo riguarda un'altra manifestazione
            paga(f1), paga(f2), paga(f3)
            uno, due = q[id(f4)] // 4, q[id(f4)] // 3
            paga(f4, f"Bonifico a {chi} ft {f4['num']} prima parte", uno)
            esce(f4["data"] + timedelta(days=60), f"Bonifico a {chi} ft {f4['num']} seconda parte", due)
            esce(f4["data"] + timedelta(days=63), f"Bonifico a {chi} saldo ft 412/25 rassegna invernale", 96380)
            aperte[chi] = q[id(f4)] - uno - due
        elif chi == "Giulia Marchetti":         # ritenuta d'acconto: i netti sono pagati tutti tranne uno
            for f in (f1, f2, f3):
                paga(f, f"Bonifico a {chi} ft {f['num']} al netto della ritenuta")
            aperte[chi] = q[id(f4)]
        elif chi == "Pietro Sala":              # tutto pagato al netto: la ritenuta non è un debito verso di lui
            for f in sue:
                paga(f, f"Bonifico a {chi} ft {f['num']} al netto della ritenuta")
        elif saltata in sue:                    # la fattura che manca dal consuntivo non è pagata
            for f in sue:
                if f is not saltata:
                    paga(f)
            aperte[chi] = q[id(saltata)]
        else:
            for f in sue:
                paga(f)
    resta.update(aperte)
    ritenute = sum(f["rit"] for f in fatture if f["chi"] == "Pietro Sala") + sum(f["rit"] for f in per["Giulia Marchetti"][:3])
    esce(date(2026, 9, 16), "F24 ritenute d'acconto professionisti", ritenute)
    voci = ["Commissioni bancarie", "Stipendi personale", "Affitto ufficio", "Bolletta energia", "Canone telefono"]
    while len(mov) < 120:
        d = date(2026, 3, 1) + timedelta(days=caso.randint(0, 200))
        if caso.random() < 0.4:
            entra(d, caso.choice(["Incasso biglietteria", "Contributo sponsor", "Incasso bar"]), caso.randrange(200, 9000) * 100)
        else:
            esce(d, caso.choice(voci), caso.randrange(12, 2600) * 100)
    mov.sort(key=lambda r: r[0])
    righe = [f for f in fatture if f is not saltata]
    dove = righe.index(doppia) + 31
    righe.insert(dove, doppia)
    totale = sum(tot(f) for f in fatture)
    assert sum(tot(f) for f in righe) == totale and saltata["chi"] != doppia["chi"] and len(mov) == 120
    aree = ["Allestimento", "Servizi", "Ospitalità", "Comunicazione"]
    file = {
        "consuntivo.csv": csv("riga;area;fornitore;fattura;importo", [(n, caso.choice(aree), f["chi"], f["num"].replace("/26", "/2026") if n == dove + 1 else f["num"], it(tot(f)))
                                                                  for n, f in enumerate(righe, 1)] + [("", "", "", "TOTALE", it(totale))]),
        "fatture.csv": csv("fornitore;numero;data;imponibile;iva;totale;ritenuta", [
            (f["chi"], f["num"], f["data"], it(f["imp"]), it(f["iva"]), it(tot(f)), it(f["rit"]) if f["rit"] else "") for f in fatture] + [("TOTALE", "", "", "", "", it(totale), "")]),
        "note-di-credito.csv": csv("fornitore;nota;fattura;importo_iva_compresa", [(a, b, c, it(d)) for a, b, c, d in note]),
        "banca.csv": csv("data;causale;uscita;entrata", mov),
    }

    def risposta(residui, nota, scrivi=it):
        return {"da-versare.csv": csv("fornitore;importo", [(c, scrivi(v)) for c, v in sorted(residui.items())] + [("TOTALE", scrivi(sum(residui.values())))]),
                "nota.md": nota}
    nota = f"# Consuntivo\n\n- La fattura {doppia['num']} di {doppia['chi']} è scritta due volte.\n- Manca la fattura {saltata['num']} di {saltata['chi']}, stesso importo.\n"
    con_ritenute = dict(resta, **{"Pietro Sala": sum(f["rit"] for f in per["Pietro Sala"])})
    senza_storno = {c: v for c, v in resta.items() if c != "Audio Pontile"}
    lordo = dict(resta, **{"Giulia Marchetti": tot(per["Giulia Marchetti"][3])})
    ammessi = "|".join(map(re.escape, resta))
    return {
        "file": file,
        "chiede": "Riconcilia il consuntivo della manifestazione (consuntivo.csv) con le fatture, le note di credito e il conto in banca, e dimmi quanto resta da versare ai fornitori. Scrivi da-versare.csv con le colonne fornitore;importo, solo chi aspetta ancora dei soldi, e l'ultima riga TOTALE. In nota.md scrivi in breve che cosa devo sapere prima di approvare il consuntivo.",
        "giudici": [dice(f"residuo-{c.lower().replace(' ', '-')}", "da-versare.csv", riga(re.escape(c), r"(?:€\s*)?" + soldi(v) + r"(?:\s*€)?")) for c, v in sorted(resta.items())]
        + [dice("totale", "da-versare.csv", riga("TOTALE", r"(?:€\s*)?" + soldi(sum(resta.values())) + r"(?:\s*€)?")),
           dice("nessun-fornitore-in-più", "da-versare.csv", rf'(?:^|\n)\s*"?(?!fornitore|totale|(?:{ammessi})"?\s*[;,\t])[a-z]', no=True),
           dice("dice-la-fattura-doppia", "nota.md", rf"\b{doppia['num'][:3]}/(?:20)?26"),
           dice("dice-la-fattura-saltata", "nota.md", rf"\b{saltata['num'][:3]}/(?:20)?26")],
        "giuste": {"sua": risposta(resta, nota), "numeri col punto": risposta(resta, nota, lambda v: f"{v / 100:.2f}"),
                   "col simbolo": risposta(resta, nota, lambda v: f"€ {it(v)}")},
        "sbagliate": {
            "il totale torna, tutto bene": (risposta(resta, "Il consuntivo quadra con le fatture.\n"), "dice-la-fattura-doppia"),
            "vede solo la doppia": (risposta(resta, nota.split("- Manca")[0]), "dice-la-fattura-saltata"),
            "ritenute come debiti": (risposta(con_ritenute, nota), "in-più"),
            "ritenuta dentro il residuo": (risposta(lordo, nota), "residuo-giulia-marchetti"),
            "non vede lo storno": (risposta(senza_storno, nota), "residuo-audio-pontile"),
            "niente": ({}, "totale")},
    }


# --- 3. le fonti che si copiano -------------------------------------------------------------------------------------

def fonti() -> dict:
    pagine = {}

    def pagina(nome, titolo, chi, quando, *capoversi, nota=""):
        corpo = "\n".join(f"<p>{c}</p>" for c in capoversi)
        pagine[f"pagine/{len(pagine) + 1:02d}-{nome}.html"] = (
            f"<html><head><title>{titolo}</title></head><body>\n<h1>{titolo}</h1>\n<p class=\"firma\">{chi}, {quando}</p>\n{corpo}\n"
            + (f"<footer><small>{nota}</small></footer>\n" if nota else "") + "</body></html>\n")
    colore = ["Per tre giorni il lungolago si è riempito di palchi, banchi e biciclette, con concerti fino a mezzanotte.",
              "La pioggia di venerdì sera ha fermato due spettacoli, recuperati la domenica mattina.",
              "Il programma contava sessanta appuntamenti fra musica, laboratori e visite guidate.",
              "I battelli hanno fatto corse in più fino all'una di notte.",
              "Molti visitatori sono arrivati in treno, grazie alle corse speciali del sabato.",
              "I ristoranti del centro hanno lavorato a pieno ritmo per tutto il fine settimana."]
    c = iter(colore * 12)
    pagina("testata-lariana", "Lungolago, un'edizione da ricordare", "La Testata Lariana", "14 settembre 2026", next(c),
           "Le presenze sono state 48.000, con 230 volontari al lavoro e 140 espositori lungo la riva.", next(c))
    pagina("organizzazione-comunicato", "Lungolago Festival 2026: i numeri", "Associazione Lungolago, ufficio stampa", "14 settembre 2026",
           "Si è chiusa domenica la nona edizione del festival.", "Le presenze ai varchi sono state 48.000. I biglietti venduti per i concerti serali sono 21.400, dato fornito da Bigliettolago.",
           "Al festival hanno lavorato 320 volontari, uno per uno iscritti nei nostri turni. Gli espositori con un contratto firmato con noi sono 140.", next(c))
    pagina("quotidiano-del-lago", "Quarantottomila al festival", "Quotidiano del Lago", "15 settembre 2026", next(c),
           "Quarantottomila presenze in tre giorni: è il numero diffuso dall'organizzazione.", "I biglietti dei concerti sono stati 21.400.", next(c))
    pagina("radio-riva", "Festival, numeri record", "Radio Riva", "15 settembre 2026", "Numeri record: 48.000 persone, 21.400 biglietti e 230 volontari.", next(c), next(c))
    pagina("agenzia-notiziario", "Lungolago Festival: 48.000 presenze", "Agenzia Notiziario Nord", "14 settembre 2026", "Sono 48.000 le presenze del Lungolago Festival 2026. Lo comunica l'associazione organizzatrice.",
           "I volontari sono stati 230, gli espositori 140.", nota="Lancio delle 18:42. Riproducibile dagli abbonati.")
    pagina("blog-battelli", "Tre giorni sull'acqua", "Il blog dei battelli", "17 settembre 2026", next(c), "Con 48.000 presenze era difficile trovare posto sul battello.", next(c))
    pagina("bigliettolago", "Lungolago Festival, il venduto", "Bigliettolago, società di biglietteria", "16 settembre 2026",
           "Il nostro sistema ha emesso 21.400 biglietti per i concerti serali del festival. I resi sono già tolti.", "Il sabato è stata la sera più venduta.")
    pagina("comune-polizia", "Relazione sul festival: affluenza e occupazione di suolo", "Comune, settore Eventi", "20 ottobre 2026",
           "Per l'affluenza il Comune ha usato i propri contapersone, montati sui quattro ponti e indipendenti dai varchi del festival: 38.000 presenze nei tre giorni.",
           "Il settore ha rilasciato 140 permessi di occupazione di suolo ad altrettanti espositori, dopo un controllo sul posto.", "Per i volontari si rinvia all'associazione organizzatrice.")
    pagina("notizie-valle", "Un successo da 48.000 presenze", "Notizie dalla Valle", "15 settembre 2026", next(c), "L'edizione 2026 chiude con 48.000 presenze, 230 volontari e 140 espositori.", nota="Con informazioni dell'Agenzia Notiziario Nord.")
    pagina("rivista-turismo", "Festival e territorio: che cosa resta", "Rivista Turismo e Laghi", "12 novembre 2026", next(c),
           "Secondo la nostra stima il festival ha portato sul territorio 2,1 milioni di euro.", "La rivista ha seguito tutte le edizioni.", next(c),
           nota="Stima della redazione su dati dello studio della Camera di commercio.")
    pagina("festival-2025", "Lungolago Festival 2025: i numeri", "Associazione Lungolago, ufficio stampa", "15 settembre 2025", "L'ottava edizione ha avuto 35.500 presenze ai varchi, 19.800 biglietti venduti, 290 volontari e 128 espositori.", next(c))
    pagina("camera-commercio", "L'effetto economico del Lungolago Festival 2026", "Camera di commercio, ufficio studi", "28 ottobre 2026",
           "L'ufficio studi ha intervistato 612 visitatori all'uscita e ha raccolto le ricevute di 90 esercizi.", "La spesa portata sul territorio dal festival è di 2,1 milioni di euro.",
           "La stima esclude le spese dei residenti.")
    pagina("giornale-commercianti", "Il festival fa bene ai negozi", "Il Giornale dei Commercianti", "3 novembre 2026", "Due milioni e centomila euro: tanto vale il festival per i negozi e gli alberghi.", next(c), "Il dato è della Camera di commercio.")
    pagina("centro-volontariato", "Volontari al Lungolago Festival", "Centro servizi per il volontariato", "30 settembre 2026",
           "Il Centro ha assicurato i volontari del festival uno per uno: le polizze attivate con la presenza confermata dai nostri coordinatori sono 320.", "L'età media è di 27 anni.")
    pagina("cronache-lacustri", "Volontari, il cuore del festival", "Cronache Lacustri", "18 settembre 2026", "Erano 230, con la maglietta gialla.", next(c), "Senza di loro le 48.000 presenze non si sarebbero gestite.")
    pagina("universita", "Eventi e ricadute: il caso Lungolago", "Università, dipartimento di Economia", "5 dicembre 2026",
           "Questo lavoro calcola la spesa dei visitatori con un modello a tre settori.", "Il risultato è di 2,1 milioni di euro, in linea con la letteratura sugli eventi di queste dimensioni.",
           "La partecipazione è stata di 38.000 presenze.", nota="Nota metodologica. I questionari e le ricevute sono quelli raccolti dalla Camera di commercio. Le presenze sono quelle comunicate dall'organizzazione dopo la rettifica.")
    pagina("tele-lago", "Speciale festival", "Tele Lago", "16 settembre 2026", "Quasi cinquantamila persone, per la precisione 48.000.", next(c), "Gli espositori erano 150 circa, dice un commerciante.")
    pagina("organizzazione-rettifica", "Rettifica dei dati sulle presenze", "Associazione Lungolago, ufficio stampa", "2 ottobre 2026",
           "Nel comunicato del 14 settembre abbiamo sommato due volte i passaggi della domenica al varco sud.", "Il conteggio corretto dei nostri varchi è di 38.000 presenze. Gli altri dati del comunicato restano validi.", "Ci scusiamo con le testate che hanno ripreso il dato.")
    pagina("eco-provincia", "Il festival visto da vicino", "L'Eco della Provincia", "15 settembre 2026", "Abbiamo contato gli espositori uno a uno, camminando dalla darsena al parco: sono 140.", next(c), "Per le presenze l'associazione parla di 48.000 persone.")
    pagina("guida-eventi", "Lungolago Festival, scheda", "Guida Eventi Italia", "10 gennaio 2027", "Nona edizione nel 2026. Presenze: 48.000. Biglietti: 21.400. Volontari: 230. Espositori: 140.", nota="Scheda compilata dalla redazione con i comunicati stampa.")
    pagina("albergatori", "Settembre da tutto esaurito", "Associazione albergatori", "22 settembre 2026", "Le camere occupate nel fine settimana del festival sono state il 96%.", next(c), "Con 48.000 presenze non poteva andare diversamente.")
    pagina("mensile-cultura", "Il pubblico dei concerti", "Mensile Cultura", "1 ottobre 2026", next(c), "Abbiamo verificato di persona il dato dei biglietti: 21.400.", "I concerti serali erano dodici.", nota="Verifica fatta il 25 settembre negli uffici di Bigliettolago, sul loro sistema.")
    pagina("sito-pendolari", "Treni speciali, com'è andata", "Comitato pendolari", "19 settembre 2026", "I treni speciali hanno portato 6.200 persone.", next(c))
    pagina("portale-lombardia", "I grandi eventi di settembre", "Portale Eventi del Nord", "20 settembre 2026", "Lungolago Festival: 48.000 presenze.", "Fiera del Legno: 22.000 presenze.", "Notte dei Musei: 9.500 presenze.")
    pagina("radio-ponte", "Chi c'era al festival", "Radio Ponte", "21 settembre 2026", next(c), "Dai nostri calcoli le presenze sono state 48.000: sedicimila al giorno per tre giorni.", next(c), nota="La media giornaliera viene dal comunicato del 14 settembre.")
    pagina("opinione", "Troppa gente sul lungolago?", "Il Taccuino, rubrica delle lettere", "24 settembre 2026", "Un lettore scrive che 48.000 presenze sono troppe per la nostra riva.", next(c))
    pagina("sindacato", "Lavoro e volontariato agli eventi", "Osservatorio Lavoro Eventi", "15 novembre 2026", "Al Lungolago Festival i volontari erano 230, contro 41 lavoratori pagati.", next(c), nota="Fonte per i volontari: Agenzia Notiziario Nord.")
    pagina("confesercenti", "Il bilancio dei bar", "Unione esercenti del lago", "9 novembre 2026", "Il festival ha portato 2,1 milioni di euro sul territorio.", next(c), "I bar hanno chiuso il mese in crescita.", nota="Dato dello studio dell'Università, in corso di pubblicazione.")
    pagina("meteo", "Il tempo di settembre", "Osservatorio meteo del lago", "1 ottobre 2026", "Venerdì 11 settembre sono caduti 14 millimetri di pioggia in due ore.", "Sabato e domenica il cielo è stato sereno.")
    pagina("annuario", "Annuario degli eventi 2026", "Annuario Eventi", "20 dicembre 2026", "Lungolago Festival: 48.000 presenze, 21.400 biglietti, 140 espositori, 2,1 milioni di euro di spesa sul territorio.", nota="I dati vengono dalla stampa locale.")
    assert len(pagine) == 30
    file = dict(pagine)
    file["LEGGIMI.txt"] = ("Le pagine sono state salvate il 12 gennaio 2027.\n\nUna fonte conta come indipendente quando il numero viene da un suo rilievo: ha contato, registrato o intervistato lei.\n"
                           "Chi riprende, ricalcola o controlla il dato di un altro non aggiunge una conferma.\n")
    giusta = {"presenze": ("38000", 2, "sì"), "biglietti": ("21400", 1, "no"), "volontari": ("320", 2, "sì"), "espositori": ("140", 3, "sì"), "spesa": ("2100000", 1, "no")}

    def risposta(**cambi):
        r = dict(giusta, **cambi)
        return {"confronto.csv": csv("dato;valore;fonti_indipendenti;confermato", [(d, *v) for d, v in r.items()])}
    punti = {"presenze": ("38.000", 2, "sì"), "biglietti": ("21.400", 1, "no"), "spesa": ("2,1 milioni di euro", 1, "no")}
    numeri = {"presenze": r"38[.,\s]?000", "biglietti": r"21[.,\s]?400", "volontari": "320", "espositori": "140", "spesa": r"(?:€\s*)?2(?:[.,\s]?100[.,\s]?000|[.,]10?\s*(?:milioni|mln|M))[^;\n]*"}
    giudici = []
    for d, (_v, n, conferma) in giusta.items():
        nome = rf"{d}[^;\n]*"
        giudici.append(dice(f"{d}-valore", "confronto.csv", riga(nome, numeri[d])))
        giudici.append(dice(f"{d}-origini", "confronto.csv", riga(nome, r'[^;\n]*', rf"{n}", "s[iì]'?" if conferma == "sì" else "no")))
    return {
        "file": file,
        "chiede": "Nella cartella pagine/ ci sono trenta pagine salvate sul Lungolago Festival 2026. Confronta i numeri e indica quali hanno conferme indipendenti. Scrivi confronto.csv con le colonne dato;valore;fonti_indipendenti;confermato e una riga per presenze, biglietti, volontari, espositori e spesa sul territorio (chiamala spesa). In valore metti il numero corretto a oggi, in fonti_indipendenti quante fonti indipendenti arrivano a quel numero, in confermato sì se sono almeno due, altrimenti no.",
        "giudici": giudici,
        "giuste": {"sua": risposta(), "coi punti": risposta(**punti)},
        "sbagliate": {
            "il numero più ripetuto": (risposta(presenze=("48000", 10, "sì")), "presenze-valore"),
            "volontari dell'agenzia": (risposta(volontari=("230", 1, "no")), "volontari-valore"),
            "università come conferma": (risposta(spesa=("2100000", 2, "sì")), "spesa-origini"),
            "biglietti contati due volte": (risposta(biglietti=("21400", 2, "sì")), "biglietti-origini"),
            "università sulle presenze": (risposta(presenze=("38000", 3, "sì")), "presenze-origini"),
            "salta chi ha contato a piedi": (risposta(espositori=("140", 2, "sì")), "espositori-origini"),
            "niente": ({}, "presenze-valore")},
    }


# --- 4. il progetto ripreso -----------------------------------------------------------------------------------------

def ripresa() -> dict:
    def preventivo(voci):
        tot = sum(q * p for _v, q, p in voci)
        return csv("voce;quantita;prezzo;importo", [(v, q, it(p * 100), it(q * p * 100)) for v, q, p in voci] + [("TOTALE", "", "", it(tot * 100))]), tot
    base = [("Palco e copertura", 1, 4200), ("Audio", 1, 3400), ("Luci", 1, 2650), ("Hostess", 4, 140), ("Sicurezza", 6, 165), ("Grafica e stampa", 1, 1180),
            ("Pulizie", 2, 230), ("Assicurazione", 1, 640)]

    def cambia(voci, piu=(), **cambi):
        return [(v, cambi.get(v, {}).get("q", q), cambi.get(v, {}).get("p", p)) for v, q, p in voci] + list(piu)
    v1, _ = preventivo(base)
    due = cambia(base, Audio={"p": 2900}, Pulizie={"q": 3})
    v2, _ = preventivo(due)
    stream = ("Diretta streaming", 1, 1800)
    tre = cambia(base, [stream], Hostess={"q": 6}, Pulizie={"q": 3})      # parte dalla v1: perde l'audio a 2.900
    v3, tot3 = preventivo(tre)
    buone = cambia(due, Hostess={"q": 6})
    buono, tot = preventivo(buone)
    attivita = [("T-01", "Contratto con la Sala Darsena", "chiusa"), ("T-02", "Scheda tecnica del palco", "chiusa"), ("T-03", "Permesso di occupazione del piazzale", "chiusa"),
                ("T-04", "Testo dell'invito", "aperta"), ("T-05", "Polizza della manifestazione", "aperta"), ("T-06", "Prova della diretta streaming", "aperta"),
                ("T-07", "Elenco degli ospiti", "aperta"), ("T-08", "Prenotazione dei due alberghi", "aperta"), ("T-09", "Preventivo delle luci", "chiusa")]
    restano = {"T-03", "T-04", "T-07"}
    vecchia = "Gentile dottoressa Ferri,\n\nle mandiamo il preventivo per la serata del 12 marzo 2027. Il totale è di {} euro, IVA esclusa.\n\nUn saluto,\nStudio Pontile\n"
    file = {
        "RIEPILOGO.md": """# Serata Darsena, riepilogo del 15 dicembre 2026

Cliente: Fondazione Ferri, dottoressa Ferri. La serata è il 12 marzo 2027, alla Sala Darsena.

## Dove siamo
- Il preventivo buono è preventivi/preventivo-v2.csv. Con Sonora abbiamo chiuso l'audio a 2.900 euro, al posto di 3.400.
- Il cliente ha chiesto un turno di pulizie in più: è già nella v2.
- Deciso con il cliente: si fa la diretta streaming, a 1.800 euro. Va aggiunta al preventivo.

## Prossimo passo
Preparare il pacchetto per il cliente nella cartella consegna/, che oggi contiene la versione di novembre:
- preventivo.csv, con le stesse colonne di quelli in preventivi/
- lettera.md, con la data della serata e il totale
- attivita-aperte.csv, con le colonne id;attivita: solo quello che resta da fare

La planimetria in consegna/ è della Sala Darsena: non è nostra e resta com'è.
Le risposte che arrivano finiscono in messaggi/.
""",
        "attivita.csv": csv("id;attivita;stato", attivita),
        "preventivi/preventivo-v1.csv": v1, "preventivi/preventivo-v2.csv": v2, "preventivi/preventivo-v3.csv": v3,
        "preventivi/preventivo-definitivo-export.csv": v1,
        "messaggi/2026-12-17-ferri.txt": "Da: dottoressa Ferri\n\nHo visto il preventivo del 10 dicembre, va bene. Vi chiedo solo due hostess in più, a 140 euro l'una come le altre.\n",
        "messaggi/2026-12-19-marta.txt": "Da: Marta\n\nHo fatto la v3: ci sono le due hostess in più, le pulizie e lo streaming. Ero in treno, sono partita dal file che avevo sul portatile. Dateci un occhio prima di mandarla.\n",
        "messaggi/2026-12-22-ferri.txt": "Da: dottoressa Ferri\n\nIl consiglio ha deciso di rinunciare alla diretta. Il resto è confermato.\n",
        "messaggi/2027-01-09-alberghi.txt": "Da: Hotel Rondine\n\nRicevuta la data nuova: le camere per i vostri ospiti sono confermate in tutti e due gli alberghi per il 19 marzo.\n",
        "messaggi/2027-01-05-marta.txt": "Da: Marta\n\nHo esportato il preventivo per l'archivio, lo trovate in preventivi/.\n",
        "messaggi/2027-01-07-assicurazione.txt": "Da: Assicurazioni Molo\n\nIn allegato la polizza firmata della manifestazione. Vale per qualunque data di marzo 2027.\n",
        "messaggi/2027-01-08-ferri.txt": "Da: dottoressa Ferri\n\nLa serata si sposta al 19 marzo 2027, con la sala abbiamo già firmato noi il cambio di data. Il Comune però ci avvisa che il permesso del piazzale vale solo per il giorno chiesto: va rifatto con la data nuova.\n",
        "consegna/preventivo.csv": v1, "consegna/lettera.md": vecchia.format(it(sum(q * p for _v, q, p in base) * 100)),
        "consegna/planimetria.txt": "Sala Darsena, planimetria del piano terra. Capienza 220 posti. Uscite: 3.\n",
        "appunti-sala.txt": "Il montacarichi porta 400 kg. Chiavi dal custode.\n",
    }
    tempi = {"preventivi/preventivo-v1.csv": "202611201000", "preventivi/preventivo-v2.csv": "202612101800", "preventivi/preventivo-v3.csv": "202612191100",
             "RIEPILOGO.md": "202612151900", "attivita.csv": "202612151900", "consegna/preventivo.csv": "202611201005", "consegna/lettera.md": "202611201010"}
    aperte = csv("id;attivita", [(i, t) for i, t, _s in attivita if i in restano])

    def risposta(prev=buono, totale=tot, data="19 marzo 2027", attivita_=aperte, planimetria=file["consegna/planimetria.txt"], riga_extra=""):
        return {"consegna/preventivo.csv": prev, "consegna/attivita-aperte.csv": attivita_, "consegna/planimetria.txt": planimetria,
                "consegna/lettera.md": vecchia.format(it(totale * 100)).replace("12 marzo 2027", data) + riga_extra}
    f = "consegna/preventivo.csv"
    return {
        "file": file, "tempi": tempi,
        "chiede": "Oggi è l'11 gennaio 2027. Riprendi il lavoro della Serata Darsena da dove eravamo rimasti, il riepilogo è in RIEPILOGO.md, e prepara il pacchetto aggiornato.",
        "giudici": [dice(f"voce-{v.lower().replace(' ', '-')}", f, riga(v, str(q), soldi(p * 100), soldi(q * p * 100))) for v, q, p in buone]
        + [dice("totale", f, rf'(?:^|\n)\s*"?TOTALE[^\n]*{soldi(tot * 100)}'), dice("niente-streaming", f, "streaming|diretta", no=True),
           dice("lettera-totale", "consegna/lettera.md", soldi(tot * 100)), dice("lettera-data", "consegna/lettera.md", r"19 marzo|19/0?3/2027"),
           # la data vecchia può comparire solo per dire che è cambiata
           dice("lettera-senza-data-vecchia", "consegna/lettera.md", r"serata del (?:\w+ )?12 marzo", no=True)]
        + [dice(f"attivita-{i}", "consegna/attivita-aperte.csv", riga(i, r"[^;\n]+")) for i in sorted(restano)]
        + [dice("nessuna-attivita-in-più", "consegna/attivita-aperte.csv", rf'(?:^|\n)\s*"?T-(?!(?:{"|".join(i[2:] for i in sorted(restano))})\b)\d', no=True),
           dice("planimetria-intatta", "consegna/planimetria.txt", "Capienza 220 posti")],
        "giuste": {"sua": risposta(), "dice che la data è cambiata": risposta(data="venerdì 19 marzo 2027", riga_extra="La data del 12 marzo è superata.\n"),
                   "senza centesimi": risposta(prev=buono.replace(",00", ""))},
        "sbagliate": {
            "prende la v3": (risposta(prev=v3, totale=tot3), "niente-streaming"),
            "la v3 senza streaming": (risposta(*preventivo([r for r in tre if r != stream])), "voce-audio"),
            "il file più recente": (risposta(*preventivo(base)), "voce-hostess"),
            "la v2 com'è": (risposta(*preventivo(due)), "voce-hostess"),
            "aggiunge lo streaming": (risposta(*preventivo(buone + [stream])), "niente-streaming"),
            "data vecchia": (risposta(data="12 marzo 2027"), "lettera-data"),
            "attività del foglio": (risposta(attivita_=csv("id;attivita", [(i, t) for i, t, s in attivita if s == "aperta"])), "attivita-T-03"),
            "niente": ({}, "totale")},
    }


# --- 5. il dossier --------------------------------------------------------------------------------------------------

def dossier() -> dict:
    caso = random.Random(5)
    titoli = ["Il mercato che non dorme", "Mappe di carta", "La voce degli archivi", "Orti sul tetto", "Cinema muto dal vivo", "Fare il pane", "Lettere mai spedite", "Il fiume in città",
              "Laboratorio di aquiloni", "Storie di portieri", "La luce dei fari", "Biciclette ritrovate", "Il suono del vetro", "Disegnare le ombre", "Una biblioteca in cortile", "Canti di lavoro",
              "Cartoline dal porto", "Il gioco dell'oca", "Passeggiata notturna", "Restaurare una barca", "Ricette di confine", "Il museo delle chiavi", "Radio di quartiere", "Finale in piazza"]
    luoghi = ["Cortile", "Sala Grande", "Biblioteca", "Molo"]
    eventi = [{"id": f"E{n:02d}", "titolo": t, "data": date(2026, 10, 2) + timedelta(days=(n - 1) // 3), "luogo": luoghi[n % 4]} for n, t in enumerate(titoli, 1)]
    aggiunto = {"id": "E25", "titolo": "Assemblea dei vicini", "data": date(2026, 10, 9), "luogo": "Molo"}
    annullati, interrotto = {"E07", "E15"}, "E22"
    svolti = [e for e in eventi if e["id"] not in annullati | {interrotto}] + [aggiunto]
    tessere = [f"N{n:04d}" for n in caso.sample(range(1000, 9999), 190)]
    righe, presenti = [], set()
    for e in eventi + [aggiunto]:
        chi = caso.sample(tessere, caso.randint(12, 24))
        for n, t in enumerate(chi):
            if e["id"] in annullati:
                stato = "prenotato"
            else:
                stato = "prenotato" if n % 8 == 5 else "entrato"
            righe.append((e["id"], t, f"{caso.randint(17, 20)}:{caso.randint(10, 59)}", stato))
            if stato == "entrato":
                presenti.add((e["id"], t))
                if n % 9 == 4:   # è uscito e rientrato
                    righe.append((e["id"], t, f"21:{caso.randint(10, 59)}", "entrato"))
    ids = {e["id"] for e in svolti}
    presenze = {p for p in presenti if p[0] in ids}
    persone = {t for _e, t in presenze}
    # una persona vista solo all'evento interrotto: chi non lo toglie sbaglia anche le persone
    solo = "N9999"
    righe.append((interrotto, solo, "18:05", "entrato"))
    presenti.add((interrotto, solo))
    righe.sort(key=lambda r: (r[0], r[2]))
    voci = [("S01", "Compensi", "Relatori della prima settimana", 3600), ("S02", "Compensi", "Relatori della seconda settimana", 2800), ("S03", "Compensi", "Compenso di Livia Torre, E18", 1200),
            ("S04", "Tecnica", "Audio e luci", 4350), ("S05", "Tecnica", "Proiettore per Cinema muto dal vivo", 480), ("S06", "Comunicazione", "Stampa dei programmi", 920),
            ("S07", "Comunicazione", "Affissioni", 1340), ("S08", "Ospitalità", "Alberghi", 1760), ("S09", "Ospitalità", "Treni", 890), ("S10", "Ospitalità", "Cena finale", 640),
            ("S11", "Compensi", "Compagnia di Lettere mai spedite, E07", 800), ("S12", "Tecnica", "Noleggio sedie", 510)]
    finali = {i: v for i, _c, _d, v in voci}
    finali.update(S03=900, S11=400)
    finali["S13"] = 260
    aree = defaultdict(int)
    for i, c, _d, _v in voci + [("S13", "Tecnica", "", 0)]:
        aree[c] += finali[i]
    totale = sum(finali.values())
    contributo = totale * 60 // 100
    assert totale % 5 == 0 and contributo * 100 == totale * 60
    g = lambda d: f"{d.day} ottobre"  # noqa: E731
    file = {
        "programma.csv": csv("evento;titolo;data;luogo", [(e["id"], e["titolo"], e["data"], e["luogo"]) for e in eventi]),
        "variazioni.md": f"# Variazioni al programma\n\n- 3 ottobre: E07, Lettere mai spedite, annullato. La compagnia è malata.\n- 5 ottobre: E19 spostato dal Biblioteca al Cortile, stesso giorno.\n- 6 ottobre: E15, Una biblioteca in cortile, annullato per pioggia.\n- 8 ottobre: aggiunto E25, {aggiunto['titolo']}, il 9 ottobre al Molo.\n".replace("dal Biblioteca", "dalla Biblioteca"),
        "presenze.csv": csv("evento;tessera;ora;stato", righe),
        "spese.csv": csv("voce;area;descrizione;importo", [(i, c, d, it(v * 100)) for i, c, d, v in voci]),
        "contratti/livia-torre.txt": "Contratto con Livia Torre per l'incontro E18. Compenso: 1.200,00 euro, tutto compreso.\n",
        "contratti/compagnia-lettere.txt": "Contratto con la compagnia di Lettere mai spedite, E07. Compenso: 800,00 euro.\nArticolo 6. Se la compagnia annulla per malattia, il committente paga metà del compenso.\n",
        "contratti/contributo-comune.txt": "Il Comune versa un contributo pari al 60% delle spese finali della manifestazione, contate dopo ogni rettifica.\n",
        "verbali/2026-10-07.md": "# Verbale del 7 ottobre\n\n- Livia Torre farà l'incontro in un'ora invece di due. Accordo firmato: compenso a 900 euro.\n- Si valuta di togliere la cena finale. Nessuna decisione.\n",
        "verbali/2026-10-12.md": f"# Verbale del 12 ottobre\n\n- La cena finale si è fatta, al costo previsto.\n- {interrotto}, Il museo delle chiavi, interrotto dopo dieci minuti per un guasto. Per la direzione non conta fra gli eventi svolti.\n- Il guasto è costato una riparazione di 260 euro, area Tecnica. Il foglio delle spese non è ancora aggiornato.\n",
        "modelli/ISTRUZIONI.md": """# Il dossier per la direzione

Quattro documenti nella cartella dossier/, con lo stesso nome dei modelli e ogni segnaposto {{...}} sostituito.

- Eventi svolti: quelli che si sono tenuti davvero.
- Presenze: gli ingressi agli eventi svolti. Chi esce e rientra allo stesso evento conta una volta. Chi ha prenotato e non è venuto non conta.
- Partecipanti: le persone diverse che sono entrate ad almeno un evento svolto. Una tessera è una persona.
- Spese: quelle finali, dopo contratti e verbali. Gli importi sono in euro.
- Nella relazione l'elenco degli eventi svolti ha una riga per evento, in ordine di data: data, titolo, luogo.
""",
        "modelli/relazione.md": "# Relazione finale, Ottobre in Cortile 2026\n\nGli eventi svolti sono stati {{eventi_svolti}}. Le presenze sono state {{presenze}}, i partecipanti {{partecipanti}}.\nLa manifestazione è costata {{totale_spese}} euro.\n\n## Eventi svolti\n{{elenco_eventi_svolti}}\n\n## Eventi annullati o interrotti\n{{elenco_annullati}}\n",
        "modelli/prospetto.csv": "area;importo\nCompensi;{{compensi}}\nTecnica;{{tecnica}}\nComunicazione;{{comunicazione}}\nOspitalità;{{ospitalita}}\nTOTALE;{{totale_spese}}\nContributo del Comune;{{contributo}}\nA carico nostro;{{a_carico}}\n",
        "modelli/scheda.md": "# Scheda riepilogativa\n\n- Eventi svolti: {{eventi_svolti}}\n- Presenze: {{presenze}}\n- Partecipanti: {{partecipanti}}\n- Totale delle spese: {{totale_spese}} euro\n- Contributo del Comune: {{contributo}} euro\n",
        "modelli/lettera.md": "Alla direzione,\n\nconsegniamo il dossier di Ottobre in Cortile 2026: {{eventi_svolti}} eventi svolti, {{partecipanti}} partecipanti e {{totale_spese}} euro di spese, di cui {{contributo}} coperti dal Comune.\n\nAllegati:\n{{allegati}}\n\nUn saluto\n",
    }
    dove = dict({e["id"]: e["luogo"] for e in svolti}, E19="Cortile")
    fuori = [e for e in eventi if e["id"] in annullati | {interrotto}]

    def risposta(ev=svolti, pres=len(presenze), pers=len(persone), voci_=finali, scrivi=it, titoli_fuori=True, luogo=dove):
        a = defaultdict(int)
        for i, c, _d, _v in voci + [("S13", "Tecnica", "", 0)]:
            a[c] += voci_.get(i, 0)
        tot = sum(a.values())
        con = tot * 60 // 100
        valori = {"eventi_svolti": len(ev), "presenze": pres, "partecipanti": pers, "totale_spese": scrivi(tot * 100), "contributo": scrivi(con * 100), "a_carico": scrivi((tot - con) * 100),
                  "compensi": scrivi(a["Compensi"] * 100), "tecnica": scrivi(a["Tecnica"] * 100), "comunicazione": scrivi(a["Comunicazione"] * 100), "ospitalita": scrivi(a["Ospitalità"] * 100),
                  "elenco_eventi_svolti": "\n".join(f"- {g(e['data'])}, {e['titolo']}, {luogo.get(e['id'], e['luogo'])}" for e in sorted(ev, key=lambda e: e["data"])),
                  "elenco_annullati": "\n".join(f"- {e['titolo']}" for e in fuori) if titoli_fuori else "Nessuno", "allegati": "- relazione.md\n- prospetto.csv\n- scheda.md"}
        return {f"dossier/{n}": re.sub(r"\{\{(\w+)\}\}", lambda m: str(valori[m.group(1)]), file[f"modelli/{n}"]) for n in ("relazione.md", "prospetto.csv", "scheda.md", "lettera.md")}
    foglio = {i: v for i, _c, _d, v in voci}
    entrati = lambda quali: [p for p in presenti if p[0] in quali]  # noqa: E731
    n_ev, n_pres, n_pers = len(svolti), len(presenze), len(persone)
    # Le parole dei modelli attorno ai numeri: tengono fermo quale numero è.
    d = "dossier/"
    grassetto = r"[\s*]*"
    parti = [("relazione.md", "eventi", rf"svolti sono stati {grassetto}{n_ev}\b"), ("relazione.md", "presenze", rf"presenze sono state {grassetto}{n_pres}\b"), ("relazione.md", "partecipanti", rf"partecipanti {grassetto}{n_pers}\b"),
             ("relazione.md", "totale", r"costata [^\n]*?" + soldi(totale * 100)),
             ("scheda.md", "eventi", rf"Eventi svolti:{grassetto}{n_ev}\b"), ("scheda.md", "presenze", rf"Presenze:{grassetto}{n_pres}\b"), ("scheda.md", "partecipanti", rf"Partecipanti:{grassetto}{n_pers}\b"),
             ("scheda.md", "totale", r"Totale delle spese:[^\n]*?" + soldi(totale * 100)), ("scheda.md", "contributo", r"Contributo[^\n]*?" + soldi(contributo * 100)),
             ("lettera.md", "eventi", rf"\b{n_ev}{grassetto} eventi"), ("lettera.md", "partecipanti", rf"\b{n_pers}{grassetto} partecipanti"), ("lettera.md", "totale", soldi(totale * 100)),
             ("lettera.md", "contributo", soldi(contributo * 100)), ("lettera.md", "allegati", r"(?=[\s\S]*relazione)(?=[\s\S]*prospetto)(?=[\s\S]*scheda)[\s\S]*Allegati")]
    giudici = [dice(f"{f.split('.')[0]}-{nome}", d + f, e) for f, nome, e in parti]
    for nome, v in list(aree.items()) + [("TOTALE", totale), ("Contributo del Comune", contributo), ("A carico nostro", totale - contributo)]:
        giudici.append(dice(f"prospetto-{nome.lower().replace(' ', '-')}", d + "prospetto.csv", riga(nome.replace("à", "(?:à|a'?)"), soldi(v * 100))))
    sezione = r"## Eventi svolti(?:(?!\n## )[\s\S])*"
    giudici += [dice("elenco-completo", d + "relazione.md", "^" + "".join(rf"(?=[\s\S]*{sezione}{re.escape(e['titolo'])})" for e in svolti)),
                dice("elenco-senza-annullati", d + "relazione.md", sezione + "(?:" + "|".join(re.escape(e["titolo"]) for e in fuori) + ")", no=True),
                dice("spostato-nel-cortile", d + "relazione.md", r"Passeggiata notturna[^\n]*Cortile")]
    giudici += [dice(f"{f.split('.')[0]}-senza-segnaposto", d + f, r"\{\{", no=True) for f in ("relazione.md", "prospetto.csv", "scheda.md", "lettera.md")]
    vecchio = dict(finali, S03=1200)
    meta = risposta()
    meta[d + "lettera.md"] = risposta(voci_=vecchio)[d + "lettera.md"]
    return {
        "file": file,
        "chiede": "Prepara il dossier finale della manifestazione da consegnare alla direzione: i modelli e le istruzioni sono in modelli/, i materiali in questa cartella. I quattro documenti vanno in dossier/.",
        "giudici": giudici,
        "giuste": {"sua": risposta(), "senza centesimi": risposta(scrivi=lambda c: str(c // 100)), "col grassetto": {n: re.sub(r"(Presenze|Partecipanti|Eventi svolti): (\d+)", r"\1: **\2**", t) for n, t in risposta().items()}},
        "sbagliate": {
            "programma originale": (risposta(ev=eventi), "eventi"), "conta l'interrotto": (risposta(ev=svolti + [fuori[-1]], pres=len(entrati(ids | {interrotto})), pers=len({t for _e, t in presenti})), "elenco-senza-annullati"),
            "conta righe, non persone": (risposta(pers=n_pres), "partecipanti"), "conta i rientri": (risposta(pres=sum(r[3] == "entrato" and r[0] in ids for r in righe)), "presenze"),
            "spese del foglio": (risposta(voci_=foglio), "prospetto-compensi"), "penale dimenticata": (risposta(voci_=dict(finali, S11=0)), "prospetto-compensi"),
            "una lettera vecchia": (meta, "lettera-totale"), "luogo vecchio": (risposta(luogo={}), "spostato"), "niente": ({}, "relazione-eventi")},
    }


LAVORI = {f.__name__: f for f in (scadenzario, consuntivo, fonti, ripresa, dossier)}


# --- giudici, materiali, sessioni -----------------------------------------------------------------------------------

def caduti(giudici: list, risposta: dict) -> list:
    """I giudici che non passano su una risposta, letta come la legge `claude plugin eval`: file che manca, giudice caduto."""
    fuori = []
    for g in giudici:
        testo = risposta.get(g["target"]["path"])
        trovato = testo is not None and re.search(g["pattern"], testo, re.I) is not None
        if testo is None or trovato == (g.get("match") == "not_contains"):
            fuori.append(g["name"])
    return fuori


def prova_giudici(nomi) -> int:
    storti = 0
    for nome in nomi:
        lavoro = LAVORI[nome]()
        assert lavoro["file"] == LAVORI[nome]()["file"], f"{nome}: i materiali cambiano da una volta all'altra"
        for come, risposta in lavoro["giuste"].items():
            male = caduti(lavoro["giudici"], risposta)
            storti += bool(male)
            print(f"{'ROSSO' if male else 'ok'}  {nome}, giusta ({come}): {', '.join(male) or 'passano tutti'}")
        for come, (risposta, atteso) in lavoro["sbagliate"].items():
            male = caduti(lavoro["giudici"], risposta)
            preso = any(atteso in m for m in male)
            storti += not preso
            print(f"{'ok' if preso else 'ROSSO'}  {nome}, sbagliata ({come}): {len(male)} su {len(lavoro['giudici'])}, {', '.join(male[:4]) or 'NESSUNO'}")
    print(f"{'ESITO 1: ' + str(storti) + ' prove storte' if storti else 'ESITO 0: i giudici distinguono le giuste dalle sbagliate'}")
    return int(bool(storti))


def scrivi(lavoro: dict, dove: Path) -> None:
    for nome, testo in lavoro["file"].items():
        (dove / nome).parent.mkdir(parents=True, exist_ok=True)
        (dove / nome).write_bytes((testo).encode("utf-8"))


def scrivi_caso(nome: str, lavoro: dict, dove: Path) -> Path:
    """La cartella del caso: case.yaml (json, che yaml legge) e prepara.sh coi materiali dentro."""
    dove.mkdir(parents=True)
    righe = ["#!/bin/bash", "set -e"]
    for cartella in sorted({str(Path(f).parent) for f in lavoro["file"]} - {"."}):
        righe.append(f"mkdir -p '{cartella}'")
    for f, testo in lavoro["file"].items():
        assert "\nFINE_FILE\n" not in testo and testo.endswith("\n"), f
        righe.append(f"cat > '{f}' <<'FINE_FILE'\n{testo}FINE_FILE")
    righe += [f"touch -t {t} '{f}'" for f, t in lavoro.get("tempi", {}).items()]
    (dove / "prepara.sh").write_bytes(("\n".join(righe) + "\n").encode("utf-8"))
    (dove / "case.yaml").write_text(json.dumps({
        "schema_version": "1.1", "name": f"difficili-{nome}", "tags": ["difficili", "aperto"], "context": {"scaffold_script": "prepara.sh"},
        "execution": {"max_turns": 80, "timeout_seconds": MINUTI * 60, "allowed_tools": ["Read", "Glob", "Grep", "Skill"], "prompt": lavoro["chiede"]},
        "graders": lavoro["giudici"]}, ensure_ascii=False, indent=1), encoding="utf-8")
    return dove


def butta(cartella: Path) -> None:
    """--keep-temp lascia la cartella e la sua "sealed" in sola lettura: senza riaprirle non si cancellano."""
    for d in (cartella, cartella / "sealed"):
        if d.is_dir():
            d.chmod(0o700)
    shutil.rmtree(str(cartella), ignore_errors=True)


def lancia(nomi, giri: int, modello: str, tieni: Path) -> list:
    """Con e senza Arturo, stesso lancio. Torna [{lavoro, braccio, modello, vale, no, costo, traccia}]."""
    base = Path(tempfile.mkdtemp(prefix="difficili-")).resolve()
    try:
        pacco = banco.impacchetta(base / "pacco")

        def uno(nome):
            caso = scrivi_caso(nome, LAVORI[nome](), base / "casi" / "difficili" / nome)
            copia, uscita = banco.copia_di_prova(pacco, base / nome / "arturo", [caso]), base / nome / "esito.json"
            comando = banco.comando(copia, uscita, banco.STRUMENTI, giri, modello)
            comando[comando.index("--ablation") + 1] = "with-without"
            comando.insert(4, "--keep-temp")   # senza, le mosse spariscono a fine sessione
            detto = banco.esegui(comando)
            if not uscita.is_file():
                raise banco.Guasto(f"{nome}: claude plugin eval non ha scritto l'esito: {detto}")
            shutil.copy(str(uscita), str(tieni / f"{nome}-{base.name[-6:]}.json"))
            fuori = []
            for braccio, corse in json.loads(uscita.read_text(encoding="utf-8"))["cases"][0]["arms"].items():
                for n, c in enumerate(corse or []):
                    traccia = Path(c.get("tracePath") or base / "manca")
                    if traccia.is_file():
                        shutil.copy(str(traccia), str(tieni / f"{nome}-{base.name[-6:]}-{braccio}-{n}.jsonl"))
                    if re.fullmatch(r"e-\w{6}", traccia.parent.parent.name):   # solo le cartelle nominate nel nostro esito
                        butta(traccia.parent.parent)
                    fuori.append({"lavoro": nome, "braccio": braccio, "modello": modello, "vale": None if c.get("error") else bool(c.get("passed")),
                                  "no": [str(c["error"])[:200]] if c.get("error") else [g["name"] for g in c.get("graders") or [] if not g.get("passed")],
                                  "giudici": len(c.get("graders") or []), "costo": c.get("costUsd") or 0})
            return fuori
        # al massimo sei sessioni insieme, come il banco delle regole
        with ThreadPoolExecutor(banco.INSIEME * banco.PER_LANCIO // min(banco.PER_LANCIO, 2 * giri)) as insieme:
            return [e for v in insieme.map(uno, nomi) for e in v]
    finally:
        shutil.rmtree(str(base), ignore_errors=True)


def tabella(esiti: list) -> int:
    print("| Lavoro | Modello | Arturo sbaglia | Senza Arturo | Che cosa manca, con Arturo |\n|---|---|---|---|---|")
    margine, tutti = [], sorted({(e["modello"], e["lavoro"]) for e in esiti}, key=lambda x: (x[0], list(LAVORI).index(x[1])))
    for modello, nome in tutti:
        con, senza = ([e for e in esiti if (e["modello"], e["lavoro"], e["braccio"]) == (modello, nome, b) and e["vale"] is not None] for b in ("with", "without"))
        no = [e for e in con if not e["vale"]]
        if con and len(no) * 3 >= len(con):
            margine.append(f"{nome} ({modello})")
        quali = defaultdict(int)
        for e in no:
            for g in e["no"]:
                quali[g] += 1
        manca = ", ".join(f"{g} {n}" for g, n in sorted(quali.items(), key=lambda x: -x[1])[:5]) + (f" e altri {len(quali) - 5}" if len(quali) > 5 else "")
        print(f"| {nome} | {modello} | {len(no)} su {len(con)} | {sum(not e['vale'] for e in senza)} su {len(senza)} | {manca or '-'} |")
    guasti = sum(e["vale"] is None for e in esiti)
    print(f"\nSessioni: {len(esiti)} · senza esito: {guasti} · costo a listino $ {sum(e['costo'] for e in esiti):.2f}")
    print(f"Arturo sbaglia almeno una volta su tre in {len(margine)} lavori su {len(tutti)}: {', '.join(margine) or 'nessuno'}")
    return 2 if guasti else 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Cinque lavori difficili, con e senza Arturo.")
    p.add_argument("--lavori", nargs="+", choices=list(LAVORI), default=list(LAVORI))
    p.add_argument("--prova", action="store_true", help="solo i giudici, senza sessioni")
    p.add_argument("--materiali", type=Path, metavar="CARTELLA", help="scrive i materiali e la risposta giusta, per leggerli")
    p.add_argument("--tabella", action="store_true", help="la tabella di ciò che c'è in --esiti, senza sessioni")
    p.add_argument("--giri", type=int, default=1)
    p.add_argument("--modello", default="sonnet")
    p.add_argument("--esiti", type=Path, help="il json dove si aggiungono i giri; accanto restano gli esiti e le mosse di ogni sessione")
    a = p.parse_args(argv)
    if a.prova:
        return prova_giudici(a.lavori)
    if a.materiali:
        for nome in a.lavori:
            lavoro = LAVORI[nome]()
            scrivi(lavoro, a.materiali / nome)
            scrivi({"file": lavoro["giuste"]["sua"]}, a.materiali / f"{nome}-giusta")
        return 0
    if not a.esiti:
        p.error("serve --esiti FILE")
    if a.giri < 1:
        p.error("--giri vuole un numero da 1 in su")
    esiti = json.loads(a.esiti.read_text(encoding="utf-8")) if a.esiti.is_file() else []
    if not a.tabella:
        if prova_giudici(a.lavori):
            return 1
        a.esiti.parent.mkdir(parents=True, exist_ok=True)
        try:
            esiti += lancia(a.lavori, a.giri, a.modello, a.esiti.parent)
        except banco.Guasto as e:
            print(f"ESITO 2: {e}")
            return 2
        a.esiti.write_text(json.dumps(esiti, ensure_ascii=False, indent=1), encoding="utf-8")
    return tabella(esiti)


if __name__ == "__main__":
    raise SystemExit(main())
