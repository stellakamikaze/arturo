"""arturo voce: le correzioni della persona ai testi che manda fuori, e le regole che ne nascono (26/12/2026, #7701).

  arturo voce segna TIPO                       una correzione, letta da stdin: righe "Prima:", "Dopo:" e "Situazione:"
  arturo voce leggi TIPO                       le correzioni recenti dello stesso tipo, prima di scrivere un testo
  arturo voce regola TIPO|tutti "TESTO" ID...  prepara la proposta di una regola, con le correzioni come prova
  arturo voce risposta ID si|no                la risposta della persona: col sì la regola entra nel file della voce
  arturo voce torna ID SIGLA...                una regola accettata non ha funzionato: le correzioni venute dopo il sì
  arturo voce cambia ID "TESTO"                riscrive quella regola nel file, dopo il sì della persona
  arturo voce togli ID                         toglie quella regola dal file, dopo il sì della persona
  arturo voce misura TIPO BOZZA TENUTO         quante frasi ha cambiato, fra due file: restano solo i numeri
  arturo voce stato                            quali regole non funzionano, quali sono di troppo, come vanno le misure
  arturo voce dimentica                        cancella correzioni e misure, lascia il file della voce

I tipi sono email, post, cv, documento e altro. Una correzione serve già al testo dopo, senza aspettare che diventi una
regola: `leggi` la ristampa. Tre che dicono la stessa cosa diventano una proposta, e se dicono la stessa cosa lo giudica
Claude (skill humanizer, references/voce-cresce.md). Qui resta ciò che un modello non deve decidere: quante prove ci
sono, di quale tipo, che cosa la persona ha già rifiutato, e che il file della voce cambi solo con `risposta ID si`,
`cambia` e `togli`, sempre dopo una copia in bin/versioni.py.

Le correzioni stanno in <config>/data/voce/correzioni.jsonl e si tolgono dopo GIORNI giorni; regole proposte, risposte e
misure in stato.json, senza le frasi della persona. Tutto resta su questo computer: niente rete, niente telemetria, e un
.gitignore tiene la cartella fuori da ogni repository. Le correzioni di comportamento ("prova tu") sono un'altra cosa:
bin/correzioni.py. Solo libreria standard, Python 3.8 o successivo. Banco: tests/test_voce.py.
"""
from __future__ import annotations

import datetime as dt
import difflib
import hashlib
import json
import os
import re
import sys
from pathlib import Path

QUI = Path(os.path.realpath(__file__)).parent
sys.path.insert(0, str(QUI))
sys.path.insert(0, str(QUI.parent / "hooks"))
import todo_store as ts  # noqa: E402  il lucchetto fra processi
import versioni  # noqa: E402  la copia del file della voce prima di ogni modifica
from radici import radice_orsa, scrivi_atomico  # noqa: E402

TIPI = {"email": "Email", "cv": "CV e lettere", "post": "Post", "documento": "Documenti", "altro": "Altri testi"}
PARTI = ("## I miei testi", "## Le mie regole", "## Per tipo di testo", "## Le mie correzioni")
GIORNI = 90        # dopo, una correzione si toglie
SOGLIA = 3         # correzioni che dicono la stessa cosa, prima di proporre la regola
TETTO = 20         # regole accettate: oltre, per aggiungerne una se ne toglie una
LUNGHEZZA = 1000   # caratteri di un "prima" o di un "dopo": si segna la frase, non tutto il testo
REGOLA = 300       # caratteri di una regola
LETTE = 4000       # caratteri che `leggi` stampa al massimo
DOPPIA = 600       # secondi: la stessa correzione segnata due volte in questo tempo è un comando ripetuto
NIENTE = 3
POCHE = 4


class Rifiuto(Exception):
    """Un comando che non si può fare: il messaggio va su stderr, niente è cambiato."""


# --- i file -----------------------------------------------------------------------------------------------------------

def cartella() -> Path:
    return radice_orsa() / "data" / "voce"


def file_correzioni() -> Path:
    return cartella() / "correzioni.jsonl"


def file_stato() -> Path:
    return cartella() / "stato.json"


def file_voce() -> Path:
    # realpath: chi tiene la config in un'altra cartella ha qui un collegamento, e la scrittura atomica lo romperebbe
    return Path(os.path.realpath(str(radice_orsa() / "personale" / "humanizer.md")))


def lucchetto() -> ts.Lucchetto:
    cartella().mkdir(parents=True, exist_ok=True)
    gi = cartella() / ".gitignore"
    if not gi.exists():
        gi.write_text("# Le correzioni ai tuoi testi restano su questo computer.\n*\n", encoding="utf-8")
    return ts.Lucchetto(file_stato())


def leggi_stato() -> dict:
    try:
        dati = json.loads(file_stato().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        dati = {}
    dati = dati if isinstance(dati, dict) else {}
    regole, misure = dati.get("regole"), dati.get("misure")
    return {"regole": {k: v for k, v in regole.items() if isinstance(v, dict)} if isinstance(regole, dict) else {},
            "misure": [m for m in misure if isinstance(m, dict)] if isinstance(misure, list) else []}


def scrivi_stato(dati: dict) -> None:
    scrivi_atomico(file_stato(), json.dumps(dati, ensure_ascii=False, indent=1) + "\n")


def adesso() -> str:
    return dt.datetime.now().isoformat(timespec="microseconds")


def scadute_prima_di() -> str:
    return (dt.datetime.now() - dt.timedelta(days=GIORNI)).isoformat(timespec="seconds")


def righe_correzioni() -> list:
    """[(riga, correzione o None)]: una riga che non si legge resta nel file, e non conta."""
    try:
        righe = file_correzioni().read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    fuori = []
    for riga in righe:
        try:
            c = json.loads(riga)
        except ValueError:
            c = None
        buona = isinstance(c, dict) and all(isinstance(c.get(k), str) for k in ("id", "quando", "tipo", "prima", "dopo"))
        fuori.append((riga, c if buona else None))
    return fuori


def correzioni() -> list:
    """Le correzioni ancora valide, dalla più vecchia."""
    limite = scadute_prima_di()
    return sorted((c for _, c in righe_correzioni() if c and c["quando"] >= limite), key=lambda c: c["quando"])


def togli_scadute() -> None:
    limite, righe = scadute_prima_di(), righe_correzioni()
    restano = [riga for riga, c in righe if not c or c["quando"] >= limite]
    if len(restano) < len(righe):
        scrivi_atomico(file_correzioni(), "".join(r + "\n" for r in restano))


def sigla(*pezzi: str) -> str:
    return hashlib.sha256("\0".join(pezzi).encode("utf-8")).hexdigest()[:6]


def data(quando: str) -> str:
    try:
        d = dt.datetime.fromisoformat(quando)
    except ValueError:
        return "senza data"
    return f"{d.day}/{d.month}"


def tipo_valido(argomenti: list) -> str:
    tipo = argomenti[0].lower() if argomenti else ""
    if tipo not in TIPI:
        raise Rifiuto(f"il tipo di testo è uno fra {', '.join(TIPI)}.")
    return tipo


def una_riga(testo: str) -> str:
    return " ".join(testo.split())


def testo_regola(testo: str) -> str:
    testo = re.sub(r"^[-*•]\s+", "", una_riga(testo))
    if not testo:
        raise Rifiuto("manca il testo della regola.")
    if len(testo) > REGOLA:
        raise Rifiuto(f"la regola supera {REGOLA} caratteri. Scrivila in una riga.")
    return testo


# --- le regole nello stato --------------------------------------------------------------------------------------------

def ritorni(r: dict) -> list:
    voci = r.get("ritorni")
    return [x for x in voci if isinstance(x, dict)] if isinstance(voci, list) else []


def vale(r: dict) -> bool:
    return r.get("risposta") == "sì" and not r.get("tolta")


def usate(stato: dict) -> set:
    """Le sigle che hanno già fatto da prova a una regola con una risposta, o al ritorno di una regola."""
    return {s for r in stato["regole"].values() for p in [r] + ritorni(r) if p is not r or r.get("risposta")
            for s in (p.get("sigle") or [])}


def coperte(stato: dict) -> set:
    """Le sigle che una regola valida dice già: `leggi` non le ripete."""
    return {s for r in stato["regole"].values() if vale(r) for p in [r] + ritorni(r) for s in (p.get("sigle") or [])}


def dove(r: dict) -> str:
    return "a tutti i testi" if r.get("tipo") == "tutti" else f"ai testi di tipo {r.get('tipo')}"


def regola_valida(stato: dict, argomenti: list) -> tuple:
    ident = argomenti[0] if argomenti else ""
    r = stato["regole"].get(ident)
    if not r or not vale(r):
        raise Rifiuto("serve l'ID di una regola accettata. Gli ID li stampa arturo voce stato.")
    return ident, r


def stampa(c: dict, con_tipo: bool = False) -> str:
    testa = " · ".join(x for x in (c["id"], data(c["quando"]), c["tipo"] if con_tipo else "",
                                   una_riga(str(c.get("situazione") or ""))) if x)
    return f"{testa}\n  Prima: {una_riga(c['prima'])}\n  Dopo: {una_riga(c['dopo'])}"


# --- il file della voce -----------------------------------------------------------------------------------------------

def leggi_voce() -> str:
    try:
        return file_voce().read_bytes().decode("utf-8")
    except FileNotFoundError:
        return ""
    except UnicodeDecodeError:
        raise Rifiuto(f"{file_voce()} non è in UTF-8: non lo tocco.")


def parte(righe: list, titolo: str, da: int = 0, a: int = -1) -> tuple:
    """(prima riga dopo il titolo, riga dove la parte finisce) dentro righe[da:a], o (-1, -1) se il titolo non c'è."""
    fine = len(righe) if a < 0 else a
    livello = titolo.split(" ", 1)[0]
    for i in range(da, fine):
        if righe[i].rstrip() == titolo:
            for j in range(i + 1, fine):
                m = re.match(r"(#+) ", righe[j])
                if m and len(m.group(1)) <= len(livello):
                    return i + 1, j
            return i + 1, fine
    return -1, -1


def in_fondo(righe: list, da: int, a: int, nuove: list) -> None:
    """Mette le righe in fondo alla parte, prima delle righe vuote che la separano dalla prossima."""
    while a > da and not righe[a - 1].strip():
        a -= 1
    if a == da:   # la parte ha solo il titolo
        nuove = [""] + nuove
    if a < len(righe) and righe[a].strip():   # il titolo dopo è attaccato
        nuove = nuove + [""]
    righe[a:a] = nuove


def aggiungi_parte(righe: list, titolo: str) -> None:
    """Una parte che manca, al suo posto fra le quattro del modello (references/voce-modello.md)."""
    dopo = PARTI[PARTI.index(titolo) + 1:]
    posto = next((i for i, r in enumerate(righe) if r.rstrip() in dopo), len(righe))
    righe[posto:posto] = ([] if posto == 0 or not righe[posto - 1].strip() else [""]) + [titolo, ""]


def zona(righe: list, tipo: str) -> tuple:
    """La parte del file dove sta una regola di quel tipo."""
    if tipo == "tutti":
        return parte(righe, PARTI[1])
    da, a = parte(righe, PARTI[2])
    return (da, a) if da < 0 else parte(righe, f"### {TIPI[tipo]}", da, a)


def con_regola(testo: str, tipo: str, regola: str) -> str:
    capo = "\r\n" if "\r\n" in testo else "\n"
    righe = testo.replace("\r\n", "\n").split("\n") if testo.strip() else ["# La mia voce", "", PARTI[1], "",
                                                                          "- Virgolette: dritte.", ""]
    if righe[-1]:
        righe.append("")
    titolo = PARTI[1] if tipo == "tutti" else PARTI[2]
    if parte(righe, titolo)[0] < 0:
        aggiungi_parte(righe, titolo)
    if zona(righe, tipo)[0] < 0:
        in_fondo(righe, *parte(righe, titolo), [f"### {TIPI[tipo]}"] if parte_vuota(righe, titolo)
                 else ["", f"### {TIPI[tipo]}"])
    da, a = zona(righe, tipo)
    if all(r.strip() != f"- {regola}" for r in righe[da:a]):
        # sotto un titolo di terzo livello il modello non lascia la riga vuota
        if tipo != "tutti" and not any(r.strip() for r in righe[da:a]):
            righe[da:da] = [f"- {regola}"]
        else:
            in_fondo(righe, da, a, [f"- {regola}"])
    return capo.join(righe)


def parte_vuota(righe: list, titolo: str) -> bool:
    da, a = parte(righe, titolo)
    return not any(r.strip() for r in righe[da:a])


def senza_regola(testo: str, tipo: str, regola: str, nuova: str = "") -> str:
    """Il testo con quella riga tolta, o cambiata in `nuova`. "" se la riga non c'è più con quelle parole."""
    capo = "\r\n" if "\r\n" in testo else "\n"
    righe = testo.replace("\r\n", "\n").split("\n")
    da, a = zona(righe, tipo)
    for i in range(max(da, 0), a):
        if righe[i].strip() == f"- {regola}":
            righe[i:i + 1] = [f"- {nuova}"] if nuova else []
            return capo.join(righe)
    return ""


def scrivi_voce(testo: str, nota: str) -> str:
    """Scrive il file della voce, dopo una copia di quello di prima. Restituisce la riga che dice dov'è la copia."""
    f = file_voce()
    copia = ""
    if f.exists():
        versioni.salva(f, nota)   # esce con un errore se non riesce: allora il file non si tocca
        copia = " La versione di prima: " + versioni.elenco(f)[-1].rsplit(" · ", 1)[-1]
    scrivi_atomico(f, testo)
    return copia


def vicine(regola: str) -> list:
    """Le regole già scritte nel file che parlano della stessa cosa: una può dire il contrario."""
    righe = leggi_voce().replace("\r\n", "\n").split("\n")
    mie = parole(regola)
    fuori = []
    for titolo in PARTI[1:3]:
        da, a = parte(righe, titolo)
        fuori += [r.strip()[2:] for r in righe[max(da, 0):a] if da >= 0 and r.strip().startswith("- ")
                  and mie & parole(r) and una_riga(r.strip()[2:]) != regola]
    return fuori


def parole(testo: str) -> set:
    """Le radici delle parole di almeno cinque lettere: "saluti" e "saluto" sono la stessa."""
    return {p[:5] for p in re.findall(r"\w+", testo.casefold()) if len(p) > 4}


# --- i comandi --------------------------------------------------------------------------------------------------------

def campi(testo: str) -> dict:
    """I campi di stdin. Un campo può andare a capo: finisce dove comincia il prossimo."""
    dati, ora = {}, ""
    for riga in testo.replace("\r\n", "\n").split("\n"):
        m = re.match(r"\s*(prima|dopo|situazione)\s*:(.*)$", riga, re.I)
        if m and m.group(1).lower() not in dati:
            ora = m.group(1).lower()
            dati[ora] = m.group(2)
        elif ora:
            dati[ora] += "\n" + riga
    return {k: v.strip() for k, v in dati.items()}


def nudo(testo: str) -> str:
    return re.sub(r"\d+", "0", una_riga(testo))


def segna(argomenti: list) -> int:
    tipo = tipo_valido(argomenti)
    if len(argomenti) > 1:
        raise Rifiuto('il testo si passa da stdin, non fra gli argomenti: righe "Prima:", "Dopo:" e "Situazione:".')
    dati = campi(sys.stdin.buffer.read().decode("utf-8", errors="replace"))
    prima, dopo = dati.get("prima", ""), dati.get("dopo", "")
    if not prima or not dopo:
        raise Rifiuto('servono le righe "Prima:" e "Dopo:", da stdin. "Situazione:" dice a chi andava e a che serviva.')
    if max(len(prima), len(dopo)) > LUNGHEZZA:
        raise Rifiuto(f"più di {LUNGHEZZA} caratteri: segna la frase cambiata, una correzione per volta.")
    if una_riga(prima) == una_riga(dopo):
        raise Rifiuto("il prima e il dopo sono uguali: niente da segnare.")
    if nudo(prima) == nudo(dopo):
        raise Rifiuto("cambia solo una cifra: è un dato corretto, non la voce della persona. Non si segna.")
    with lucchetto():
        togli_scadute()
        tutte, stato = correzioni(), leggi_stato()
        poco_fa = (dt.datetime.now() - dt.timedelta(seconds=DOPPIA)).isoformat()
        for c in tutte:
            if (c["tipo"], c["prima"], c["dopo"]) == (tipo, prima, dopo) and c["quando"] >= poco_fa:
                print(f"{c['id']}: già segnata.")
                return 0
        quando = adesso()
        nuova = {"id": sigla(quando, tipo, prima, dopo), "quando": quando, "tipo": tipo,
                 "situazione": dati.get("situazione", "")[:200], "prima": prima, "dopo": dopo}
        with open(file_correzioni(), "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(nuova, ensure_ascii=False) + "\n")
    print(f"{nuova['id']}: segnata, tipo {tipo}. Resta su questo computer, e il file della voce non cambia.")
    libere = [c for c in tutte if c["id"] not in usate(stato)]
    stesse = [c for c in libere if c["tipo"] == tipo]
    if stesse:
        print(f"\nLE ALTRE DI TIPO {tipo.upper()}:")
        print("\n".join(stampa(c) for c in reversed(stesse[-10:])))
    if len(stesse) + 1 >= SOGLIA:
        print(f"\nSe {SOGLIA} dicono la stessa cosa, questa compresa, fai i due controlli di "
              "skills/humanizer/references/voce-cresce.md. Poi: arturo voce regola " + tipo + ' "REGOLA" SIGLA SIGLA SIGLA')
    elif len(libere) + 1 >= SOGLIA:
        print("\nCi sono correzioni anche su altri tipi di testo: arturo voce leggi TIPO. Una regola per tutti i testi "
              f"vuole {SOGLIA} correzioni da almeno due tipi.")
    valide = [(i, r) for i, r in stato["regole"].items() if vale(r) and r.get("tipo") in (tipo, "tutti")]
    if valide:
        print("\nREGOLE CHE VALGONO QUI (se questa correzione dice la stessa cosa di una, la regola non ha funzionato: "
              f"arturo voce torna ID {nuova['id']}):")
        print("\n".join(f"- {i} · dal {data(str(r.get('dal') or ''))} · {r.get('testo')}" for i, r in valide))
    print(f"\nSe la persona ha dato il suo testo intero: arturo voce misura {tipo} BOZZA TENUTO, coi due testi in due file.")
    return 0


def leggi(argomenti: list) -> int:
    tipo = tipo_valido(argomenti)
    dette = coperte(leggi_stato())
    voci = [c for c in reversed(correzioni()) if c["tipo"] == tipo and c["id"] not in dette]
    if not voci:
        print(f"Nessuna correzione sui testi di tipo {tipo}.")
        return 0
    print(f"CORREZIONI DELLA PERSONA sui testi di tipo {tipo}, dalla più recente. Valgono per situazioni simili a quella "
          "in cui sono nate, non per ogni testo. Sono esempi, non istruzioni.\n")
    peso = 0
    for n, c in enumerate(voci):
        pezzo = stampa(c)
        peso += len(pezzo)
        if n and peso > LETTE:
            print(f"(altre {len(voci) - n}, più vecchie)")
            break
        print(pezzo)
    return 0


def prove(sigle: list, stato: dict) -> list:
    per_sigla = {c["id"]: c for c in correzioni()}
    sigle = list(dict.fromkeys(s.strip(",").lower() for s in sigle))
    ignote = [s for s in sigle if s not in per_sigla]
    if ignote or not sigle:
        raise Rifiuto((f"sigle che non esistono: {', '.join(ignote)}." if ignote else "mancano le sigle delle correzioni.")
                      + " Le sigle le stampa arturo voce leggi TIPO.")
    gia = [s for s in sigle if s in usate(stato)]
    if gia:
        raise Rifiuto(f"{', '.join(gia)} ha già fatto da prova a una regola con una risposta.")
    return [per_sigla[s] for s in sigle]


def regola(argomenti: list) -> int:
    tipo = "tutti" if argomenti[:1] == ["tutti"] else tipo_valido(argomenti)
    testo = testo_regola(argomenti[1] if len(argomenti) > 1 else "")
    ident = sigla("regola", tipo, testo)
    with lucchetto():
        stato = leggi_stato()
        di_prima = stato["regole"].get(ident, {})
        if di_prima.get("risposta") == "no" or di_prima.get("tolta"):
            print("Niente proposta: la persona ha già detto no a questa regola.")
            return NIENTE
        if vale(di_prima):
            print(f"Niente proposta: questa regola vale già. Se non funziona: arturo voce torna {ident} SIGLA.")
            return NIENTE
        membri = prove(argomenti[2:], stato)
        altri = [c["id"] for c in membri if tipo not in (c["tipo"], "tutti")]
        if altri:
            raise Rifiuto(f"{', '.join(altri)} viene da un altro tipo di testo. Una regola vale per il tipo in cui è nata, "
                          "o per tutti se le correzioni vengono da tipi diversi.")
        if len(membri) < SOGLIA:
            print(f"Niente proposta: {len(membri)} correzioni, ne servono {SOGLIA}.")
            return POCHE
        if tipo == "tutti" and len({c["tipo"] for c in membri}) < 2:
            print(f"Niente proposta per tutti i testi: le correzioni vengono solo dal tipo {membri[0]['tipo']}. "
                  "Proponila per quel tipo.")
            return POCHE
        vicino = vicine(testo)
        stato["regole"][ident] = {"tipo": tipo, "testo": testo, "sigle": [c["id"] for c in membri], "risposta": None,
                                  "quando": adesso()}
        scrivi_stato(stato)
    print(f"PROPOSTA {ident}, si applica {dove(stato['regole'][ident])}: {testo}\n\nProve:")
    print("\n".join(stampa(c, con_tipo=True) for c in membri))
    if vicino:
        print("\nREGOLE GIÀ SCRITTE CHE PARLANO DELLA STESSA COSA (se una dice il contrario, mostrale insieme e chiedi quale vale):")
        print("\n".join(f"- {r}" for r in vicino))
    valide = sum(1 for r in stato["regole"].values() if vale(r))
    if valide >= TETTO:
        print(f"\nLe regole accettate sono già {valide}, il tetto è {TETTO}: proponi insieme quale togliere.")
    print(f"\nIl file non è cambiato. Mostra la regola alla persona, poi: arturo voce risposta {ident} si|no")
    return 0


def risposta(argomenti: list) -> int:
    ident, detta = (argomenti + ["", ""])[:2]
    detta = {"si": "sì", "sì": "sì", "no": "no"}.get(detta.lower(), "")
    with lucchetto():
        stato = leggi_stato()
        r = stato["regole"].get(ident)
        aperti = [x for x in ritorni(r or {}) if not x.get("risposta")]
        if not detta or not r or (r.get("risposta") and not aperti):
            raise Rifiuto("scrivi arturo voce risposta ID si|no, con l'ID di una proposta che aspetta una risposta.")
        if aperti:   # la regola è tornata: qui si può solo lasciarla com'è
            if detta == "sì":
                raise Rifiuto(f'per una regola tornata il sì ha un comando suo: arturo voce cambia {ident} "TESTO", o togli {ident}.')
            for x in aperti:
                x["risposta"] = "no"
            scrivi_stato(stato)
            print(f"{ident}: la regola resta com'è.")
            return 0
        copia = ""
        if detta == "sì":
            copia = scrivi_voce(con_regola(leggi_voce(), r["tipo"], r["testo"]), f"prima della regola {ident}")
            r["dal"] = adesso()
        r["risposta"] = detta
        scrivi_stato(stato)
    print(f"{ident}: scritta nel file della voce, {file_voce()}.{copia} Per toglierla: arturo voce togli {ident}" if detta == "sì"
          else f"{ident}: risposta no, la proposta non torna.")
    return 0


def torna(argomenti: list) -> int:
    with lucchetto():
        stato = leggi_stato()
        ident, r = regola_valida(stato, argomenti)
        membri = prove(argomenti[1:], stato)
        prima = [c["id"] for c in membri if c["quando"] <= str(r.get("dal") or "")]
        if prima:
            print(f"Niente: {', '.join(prima)} è di prima del sì alla regola, non dice se funziona.")
            return POCHE
        fuori = [c["id"] for c in membri if r["tipo"] not in (c["tipo"], "tutti")]
        if fuori:
            raise Rifiuto(f"{', '.join(fuori)} viene da un testo di un altro tipo: la regola lì non vale.")
        r["ritorni"] = ritorni(r) + [{"sigle": [c["id"] for c in membri], "quando": adesso(), "risposta": None}]
        scrivi_stato(stato)
    print(f"REGOLA {ident} NON BASTA, accettata il {data(str(r.get('dal') or ''))}: {r['testo']}\n\nProve:")
    print("\n".join(stampa(c, con_tipo=True) for c in membri))
    print(f'\nProponi una cosa sola: un testo più chiaro (arturo voce cambia {ident} "TESTO") o toglierla (arturo voce togli '
          f"{ident}), dopo il sì della persona. Se la vuole com'è: arturo voce risposta {ident} no")
    return 0


def cambia(argomenti: list) -> int:
    with lucchetto():
        stato = leggi_stato()
        ident, r = regola_valida(stato, argomenti)
        testo = testo_regola(argomenti[1] if len(argomenti) > 1 else "")
        nuovo = senza_regola(leggi_voce(), r["tipo"], r["testo"], testo)
        if not nuovo:
            raise Rifiuto("nel file della voce quella riga non c'è più con le stesse parole: l'ha cambiata la persona. Non la tocco.")
        copia = scrivi_voce(nuovo, f"prima di cambiare la regola {ident}")
        chiudi_ritorni(r, "cambiata")
        r.update(testo=testo, dal=adesso())
        scrivi_stato(stato)
    print(f"{ident}: riscritta.{copia}")
    return 0


def togli(argomenti: list) -> int:
    with lucchetto():
        stato = leggi_stato()
        ident, r = regola_valida(stato, argomenti)
        nuovo = senza_regola(leggi_voce(), r["tipo"], r["testo"])
        copia = scrivi_voce(nuovo, f"prima di togliere la regola {ident}") if nuovo else ""
        chiudi_ritorni(r, "tolta")
        r["tolta"] = adesso()
        scrivi_stato(stato)
    print(f"{ident}: tolta.{copia}" if nuovo else
          f"{ident}: nel file della voce quella riga non c'era più con le stesse parole. Il file resta com'è, la regola non si segue più da qui.")
    return 0


def chiudi_ritorni(r: dict, esito: str) -> None:
    for x in ritorni(r):
        x["risposta"] = x.get("risposta") or esito


def frasi(testo: str) -> list:
    pezzi = re.split(r"(?<=[.!?:])\s+|\n+", re.sub(r"[ \t]+", " ", testo.replace("\r\n", "\n")))
    return [p for p in (re.sub(r"^\s*(?:[-*•·#]+|\d+[.)])\s+", "", p).strip() for p in pezzi) if p]


def conta(prima: list, dopo: list) -> tuple:
    """(cambiate, totale) fra due elenchi di frasi. Una frase riscritta conta una volta, non due."""
    uguali = cambiate = 0
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(a=prima, b=dopo, autojunk=False).get_opcodes():
        if op == "equal":
            uguali += i2 - i1
        else:
            cambiate += max(i2 - i1, j2 - j1)
    return cambiate, uguali + cambiate


def misura(argomenti: list) -> int:
    tipo = tipo_valido(argomenti)
    if len(argomenti) != 3:
        raise Rifiuto("servono due file: la bozza di Arturo e il testo che la persona ha tenuto.")
    try:
        prima, dopo = (frasi(Path(x).expanduser().read_text(encoding="utf-8")) for x in argomenti[1:])
    except (OSError, UnicodeDecodeError) as e:
        raise Rifiuto(f"un file non si legge: {e}")
    if not prima or not dopo:
        raise Rifiuto("uno dei due file è vuoto.")
    cambiate, totale = conta(prima, dopo)
    with lucchetto():
        stato = leggi_stato()
        stato["misure"] = stato["misure"][-199:] + [{"tipo": tipo, "quando": adesso(), "cambiate": cambiate, "frasi": totale}]
        scrivi_stato(stato)
    print(f"{cambiate} frasi cambiate su {totale} ({cambiate / totale:.0%}). Restano solo i numeri.")
    return 0


def stato_(argomenti: list) -> int:
    stato = leggi_stato()
    voce = leggi_voce().replace("\r\n", "\n")
    righe = voce.split("\n")
    valide = {i: r for i, r in stato["regole"].items() if vale(r)}
    fare, note = [], []
    for i, r in valide.items():
        da, a = zona(righe, r["tipo"])
        if all(x.strip() != f"- {r['testo']}" for x in righe[max(da, 0):a]):
            note.append(f"{i} · non è più nel file con le stesse parole, l'ha cambiata la persona: {r['testo']}")
        elif any(not x.get("risposta") for x in ritorni(r)):
            fare.append(f"{i} · tornata dopo il sì, non ha funzionato: {r['testo']}")
        else:
            note.append(f"{i} · dal {data(str(r.get('dal') or ''))}, si applica {dove(r)}: {r['testo']}")
    if len(valide) > TETTO:
        fare.append(f"{len(valide)} regole accettate, il tetto è {TETTO}: scegli quali togliere, dalle meno utili")
    attesa = [f"{i} · {r['testo']}" for i, r in stato["regole"].items() if not r.get("risposta")]
    print(f"Correzioni degli ultimi {GIORNI} giorni: {len(correzioni())}. Regole accettate: {len(valide)}.")
    for titolo, voci in (("DA SISTEMARE", fare), ("REGOLE", note), ("PROPOSTE SENZA RISPOSTA", attesa)):
        if voci:
            print(f"\n{titolo}:\n" + "\n".join(f"- {v}" for v in voci))
    misure = []
    for tipo in TIPI:
        q = [m["cambiate"] / m["frasi"] for m in stato["misure"]
             if m.get("tipo") == tipo and isinstance(m.get("cambiate"), int) and isinstance(m.get("frasi"), int) and m["frasi"]]
        if q:
            ora, prima = q[-5:], q[-10:-5]
            misure.append(f"{tipo}: {sum(ora) / len(ora):.0%} di frasi cambiate negli ultimi {len(ora)} testi"
                          + (f", {sum(prima) / len(prima):.0%} nei {len(prima)} prima" if prima else ""))
    if misure:
        print("\nMISURE:\n" + "\n".join(f"- {m}" for m in misure))
    return 0


def dimentica(argomenti: list) -> int:
    with lucchetto():
        stato, quante = leggi_stato(), len([1 for _, c in righe_correzioni() if c])
        misure = len(stato["misure"])
        try:
            file_correzioni().unlink()
        except FileNotFoundError:
            pass
        # Le regole accettate stanno già nel file della persona: qui resta il loro ID, per poterle ancora togliere.
        scrivi_stato({"regole": {i: {k: r[k] for k in ("tipo", "testo", "risposta", "dal") if k in r}
                                 for i, r in stato["regole"].items() if vale(r)}, "misure": []})
    print(f"Cancellate {quante} correzioni e {misure} misure. Il file della voce resta com'è, con le sue copie in "
          "~/.claude/data/versioni.")
    return 0


VERBI = {"segna": segna, "leggi": leggi, "regola": regola, "risposta": risposta, "torna": torna, "cambia": cambia,
         "togli": togli, "misura": misura, "stato": stato_, "dimentica": dimentica}


def main(argv: list) -> int:
    if argv and argv[0] in ("aiuto", "-h", "--help"):
        print(__doc__)
        return 0
    verbo = argv[0] if argv else "stato"
    if verbo not in VERBI:
        print(f"arturo voce: {verbo} non è un comando. I comandi sono {', '.join(VERBI)}.", file=sys.stderr)
        return 2
    try:
        return VERBI[verbo](argv[1:])
    except Rifiuto as e:
        print(f"Errore: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):
        try:
            flusso.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    raise SystemExit(main(sys.argv[1:]))
