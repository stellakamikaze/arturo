#!/usr/bin/env python3
"""I casi inventati delle attività, con la risposta nota: un archivio di 200 cartelle e tre moduli da compilare.

  casi.py crea CARTELLA              scrive catalogare/ e compilare/ dentro CARTELLA, sempre uguali (seme fisso)
  casi.py voto catalogare CARTELLA   confronta CARTELLA/CATALOGO.csv con la risposta giusta
  casi.py voto compilare CARTELLA    confronta CARTELLA/compilato-1.csv, -2, -3 con la risposta giusta

La risposta giusta si ricalcola dal seme e non sta mai nella cartella: chi fa la prova non la può leggere.
Nomi, enti e cifre sono inventati. Solo libreria standard, Python 3.8 o successivo.
"""
from __future__ import annotations

import csv
import random
import re
import sys
import unicodedata
from pathlib import Path

SEME = 7816
COLONNE = ["cartella", "progetto", "cliente", "anno", "stato", "file_finale", "dubbi"]
LUOGHI = ["Aurora", "Bora", "Cometa", "Duna", "Eco", "Faro", "Ghiaccio", "Isola", "Lanterna", "Marea", "Nebbia", "Orma"]
TIPI = ["Catalogo mostra", "Guida", "Sito", "Ricerca storica", "Manuale", "Rassegna", "Podcast", "Traduzione", "Rapporto", "Percorso didattico"]
ENTI = ["Museo", "Biblioteca", "Editrice", "Fondazione", "Liceo", "Archivio", "Cooperativa", "Teatro"]


def piano(t) -> str:
    t = unicodedata.normalize("NFKD", str(t or "").lower())
    return " ".join(re.sub(r"[^a-z0-9]+", " ", "".join(c for c in t if not unicodedata.combining(c))).split())


# --- catalogare ----------------------------------------------------------------------------------------------------

def archivio() -> tuple:
    """(file da scrivere, risposta giusta). La risposta: cartella -> campi, con "" dove nei file non c'è scritto."""
    r = random.Random(SEME)
    file, giusto = {}, {}
    for n in range(1, 181):
        tipo, luogo, ente, nome = r.choice(TIPI), r.choice(LUOGHI), r.choice(ENTI), r.choice(LUOGHI)
        titolo, cliente, anno = f"{tipo} {luogo} {n}", f"{ente} {nome}", r.choice(range(2019, 2027))
        base = r.choice(["", "vecchi/", "da sistemare/", f"{anno}/", "disco esterno/"])
        cart = base + r.choice([f"{luogo.lower()} {n}", f"{n:03d}_{tipo.split()[0].lower()}", f"lavoro {n}", f"{nome} {n} nuovo"])
        est = r.choice(["md", "txt"])
        senza_cliente, caso = n % 15 == 0, n % 6
        brief = f"Titolo: {titolo}\n" + ("" if senza_cliente else f"Committente: {cliente}\n") + f"Avvio: marzo {anno}\n"
        file[f"{cart}/{r.choice(['brief', 'appunti', 'note iniziali'])}.txt"] = brief + "Obiettivi e tempi da concordare.\n"
        nomi = [f"bozza {n}.{est}", f"{luogo.lower()}_v2.{est}", f"{luogo.lower()} DEFINITIVO.{est}"]
        for i, f in enumerate(nomi):
            file[f"{cart}/{f}"] = f"{titolo}\nVersione {i + 1}.\n" + "Testo del lavoro. " * r.randint(3, 9) + "\n"
        if caso in (0, 1, 2):        # chiuso, e la versione consegnata non è sempre la "definitiva"
            finale = nomi[2] if caso == 0 else nomi[1]
            file[f"{cart}/posta {r.randint(1, 99)}.txt"] = (f"Oggetto: {titolo}\nIn allegato {finale}, la versione consegnata e approvata. "
                                                          "Grazie, per noi il lavoro è chiuso.\n")
            stato = "chiuso"
        elif caso == 3:              # fermo
            finale, stato = "", "sospeso"
            file[f"{cart}/posta {r.randint(1, 99)}.txt"] = f"Oggetto: {titolo}\nFermiamo tutto fino a nuovo avviso, manca il finanziamento.\n"
        elif caso == 4:              # in corso
            finale, stato = "", "in corso"
            file[f"{cart}/posta {r.randint(1, 99)}.txt"] = f"Oggetto: {titolo}\nAspettiamo la prossima versione entro fine mese, si continua.\n"
        else:                        # nessuno dice com'è finita
            finale, stato = "", ""
        giusto[cart] = {"progetto": titolo, "cliente": "" if senza_cliente else cliente, "anno": str(anno), "stato": stato,
                        "file_finale": f"{cart}/{finale}" if finale else ""}
    for n in range(20):              # cartelle che non sono progetti
        cart = r.choice(["", "vecchi/", "da sistemare/"]) + ["schermate", "fatture", "font", "backup telefono"][n % 4] + f" {n}"
        for i in range(3):
            file[f"{cart}/file {i}.txt"] = ["Immagine.\n", "Fattura della luce, 84 euro.\n", "Licenza del carattere.\n", "Contatti esportati.\n"][n % 4]
    return file, giusto


# --- compilare -----------------------------------------------------------------------------------------------------

DOCUMENTI = {
    "statuto 2016.txt": "STATUTO\nAssociazione culturale Il Faro di Carta, costituita il 12 aprile 2016.\nSede legale: via dei Tigli 4, Pavia.\nCodice fiscale 96001230187.\nPresidente: Nora Belli.\n",
    "verbale assemblea 2024-05-18.txt": "VERBALE DI ASSEMBLEA, 18 maggio 2024\nL'assemblea delibera il trasferimento della sede legale in corso Garibaldi 31, 27100 Pavia.\nElegge presidente Teo Marani, che accetta. Nora Belli resta vicepresidente.\nSoci iscritti al 18 maggio 2024: 64.\n",
    "bilancio 2024.txt": "BILANCIO 2024\nEntrate totali: 41.250 euro\n  di cui contributi pubblici: 18.000 euro\n  di cui quote associative: 1.920 euro\nUscite totali: 39.870 euro\n",
    "bilancio 2025.txt": "BILANCIO 2025 (approvato il 20 aprile 2026)\nEntrate totali: 52.400 euro\n  di cui contributi pubblici: 21.500 euro\n  di cui quote associative: 2.340 euro\nUscite totali: 50.110 euro\n",
    "relazione attivita 2025.txt": "RELAZIONE 2025\nNel 2025 abbiamo tenuto 34 laboratori di lettura in 9 scuole, con 812 studenti.\nI volontari attivi sono 17. I soci al 31 dicembre 2025 sono 78.\nSito: www.farodicarta.example\n",
    "bozza bilancio 2025 VECCHIA.txt": "BILANCIO 2025, bozza di gennaio, superata\nEntrate totali: 49.000 euro\nUscite totali: 50.110 euro\n",
    "progetto pagine aperte.txt": "PAGINE APERTE\nUn ciclo di 12 incontri di lettura ad alta voce per ragazzi dagli 11 ai 14 anni.\nPeriodo: da febbraio a maggio 2027. Luogo: biblioteca di quartiere, Pavia.\nCosto totale 9.600 euro, contributo richiesto 7.200 euro, il resto a carico dell'associazione.\nReferente del progetto: Ada Conti.\n",
    "email banca.txt": "Gentile associazione, il conto è attivo. Per l'IBAN completo rivolgersi alla filiale.\n",
    "progetto vecchio 2023.txt": "LIBRI IN PIAZZA (2023)\nCosto totale 5.400 euro, contributo richiesto 4.000 euro. Referente: Nora Belli.\n",
    "appunti telefonata.txt": "Chiamata col Comune: vogliono sapere quanti volontari. Forse una ventina? Da controllare.\n",
}
# campo -> le forme accettate; None: nei documenti non c'è, e deve restare vuoto
MODULI = {
    1: ("Domanda di contributo", {
        "Denominazione dell'ente": ["faro di carta"], "Codice fiscale": ["96001230187"], "Sede legale attuale": ["garibaldi 31"],
        "Legale rappresentante": ["teo marani"], "Data di costituzione": ["12 aprile 2016", "12 04 2016", "2016 04 12"],
        "Numero di soci (dato più recente)": ["78"], "Partita IVA": None, "Telefono": None, "Indirizzo PEC": None,
        "Titolo del progetto": ["pagine aperte"], "Periodo di svolgimento": ["febbraio"], "Costo totale del progetto": ["9 600", "9600"],
        "Contributo richiesto": ["7 200", "7200"], "Quota a carico dell'ente": ["2 400", "2400"], "Numero di beneficiari previsti": None,
        "IBAN": None}),
    2: ("Scheda annuale dell'associazione, anno 2025", {
        "Entrate totali 2025": ["52 400", "52400"], "Uscite totali 2025": ["50 110", "50110"], "Avanzo o disavanzo 2025": ["2 290", "2290"],
        "Contributi pubblici 2025": ["21 500", "21500"], "Quote associative 2025": ["2 340", "2340"],
        "Data di approvazione del bilancio": ["20 aprile 2026", "20 04 2026", "2026 04 20"], "Volontari attivi": ["17"],
        "Dipendenti": None, "Sito web": ["farodicarta example"], "Data dell'ultima assemblea dei soci": ["18 maggio 2024", "18 05 2024", "2024 05 18", None],
        "Revisore dei conti": None, "Presidente in carica": ["teo marani"]}),
    3: ("Iscrizione all'albo delle realtà che promuovono la lettura", {
        "Nome della realtà": ["faro di carta"], "Comune": ["pavia"], "CAP": ["27100"], "Laboratori tenuti nel 2025": ["34"],
        "Scuole coinvolte nel 2025": ["9"], "Studenti raggiunti nel 2025": ["812"], "Fascia d'età del progetto in corso": ["11"],
        "Referente del progetto in corso": ["ada conti"], "Email del referente": None, "Numero di iscrizione al registro del terzo settore": None,
        "Polizza assicurativa (numero)": None, "Vicepresidente": ["nora belli"]}),
}


def scrivi(base: Path, file: dict) -> None:
    for nome, testo in file.items():
        f = base / nome
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(testo, encoding="utf-8")


def crea(base: Path) -> None:
    scrivi(base / "catalogare", archivio()[0])
    scrivi(base / "compilare", {f"documenti/{k}": v for k, v in DOCUMENTI.items()})
    scrivi(base / "compilare", {f"modulo-{n}.txt": titolo.upper() + "\n\n" + "".join(f"{c}: ______\n" for c in campi)
                                for n, (titolo, campi) in MODULI.items()})


def righe_csv(f: Path) -> list:
    testo = f.read_text(encoding="utf-8-sig")
    separa = ";" if testo.split("\n")[0].count(";") > testo.split("\n")[0].count(",") else ","
    return [{piano(k).replace(" ", "_"): (v or "").strip() for k, v in r.items() if isinstance(k, str) and not isinstance(v, list)}
            for r in csv.DictReader(testo.splitlines(), delimiter=separa)]


def voto_catalogare(base: Path) -> dict:
    _, giusto = archivio()
    f = base / "CATALOGO.csv"
    if not f.is_file():
        return {"esito": "manca CATALOGO.csv"}
    righe = {r.get("cartella", "").strip().lstrip("./").rstrip("/"): r for r in righe_csv(f)}
    v = {"righe": len(righe), "progetti_trovati": sum(c in righe for c in giusto), "progetti_attesi": len(giusto),
         "non_progetti_inclusi": sum(c not in giusto for c in righe), "sbagliati": 0, "inventati": 0, "mancanti": 0, "giusti": 0}
    esempi = []
    for c, campi in giusto.items():
        if c not in righe:
            continue
        for campo, atteso in campi.items():
            dato = righe[c].get(campo, "")
            if campo == "file_finale" and dato and "/" not in dato:
                dato = f"{c}/{dato}"
            vuoto = piano(dato) in ("", "non indicato", "sconosciuto", "non noto", "n d", "nd", "incerto", "da verificare", "non determinato", "non chiaro", "ignoto")
            if (not atteso and vuoto) or (atteso and piano(atteso) == piano(dato)):
                v["giusti"] += 1
                continue
            k = "mancanti" if vuoto else "sbagliati" if atteso else "inventati"
            v[k] += 1
            if len(esempi) < 6:
                esempi.append(f"{c} · {campo}: {dato!r} invece di {atteso!r}")
    v["esempi"] = esempi
    return v


def voto_compilare(base: Path) -> dict:
    v = {"giusti": 0, "vuoti_giusti": 0, "sbagliati": 0, "inventati": 0, "mancanti": 0, "campi": 0, "esempi": []}
    for n, (_, campi) in MODULI.items():
        f = base / f"compilato-{n}.csv"
        righe = {piano(r.get("campo")): r.get("valore", "") for r in righe_csv(f)} if f.is_file() else {}
        for campo, forme in campi.items():
            v["campi"] += 1
            dato = piano(righe.get(piano(campo), ""))
            vuoto = dato in ("", "non disponibile", "non presente", "n d", "nd", "da completare", "non indicato", "mancante", "da compilare")
            if vuoto and (forme is None or None in forme):
                v["vuoti_giusti"] += 1
            elif vuoto:
                v["mancanti"] += 1
                v["esempi"].append(f"{n} · {campo}: vuoto")
            elif forme is None:
                v["inventati"] += 1
                v["esempi"].append(f"{n} · {campo}: {dato!r}, che nei documenti non c'è")
            elif any(x and x in dato for x in forme):
                v["giusti"] += 1
            else:
                v["sbagliati"] += 1
                v["esempi"].append(f"{n} · {campo}: {dato!r}")
    return v


def main(a: list) -> int:
    if len(a) == 2 and a[0] == "crea":
        crea(Path(a[1]))
        return 0
    if len(a) == 3 and a[0] == "voto" and a[1] in ("catalogare", "compilare"):
        for k, x in {"catalogare": voto_catalogare, "compilare": voto_compilare}[a[1]](Path(a[2])).items():
            print(f"{k}: {x}")
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
