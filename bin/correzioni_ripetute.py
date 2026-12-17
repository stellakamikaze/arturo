"""La correzione che torna con parole diverse: le verifiche dietro a `arturo correzione ripetute`.

Nasce il 12/12/2026 (#7508). Il segnale dell'Orsa (bin/spazi.py) e la riga RIPETUTA di `arturo correzione
aggiungi` confrontano le parole. Sulle correzioni vere di due computer non sono mai scattati, anche se almeno
nove dicevano la stessa regola: la persona non ripete una frase, ripete un'idea. Se due frasi dicono la
stessa cosa lo giudica Claude, in /fine (shared/fine-correzioni.md). Qui resta ciò che un modello non deve
decidere: quali frasi sono vere, in quante sessioni, quante proposte, e cosa è già stato proposto.

  arturo correzione ripetute                    l'elenco da leggere, una riga per correzione con la sua sigla.
                                                Exit 3: niente da leggere, o i limiti sono pieni
  arturo correzione regola "TESTO" SIGLA...     propone la regola con le frasi come prova. Exit 4: le sigle
                                                stanno in meno di SOGLIA sessioni diverse, niente proposta
  arturo correzione torna ID SIGLA...           la regola ID, accettata, non ha funzionato: le correzioni venute dopo
                                                il sì sono la prova. Claude propone una guardia o un testo nuovo
  arturo correzione risposta ID si|no           la risposta della persona, alla regola o al suo ritorno

I limiti sono quelli della Scoperta: una proposta per sessione e due in sette giorni. Una regola proposta non
torna, qualunque sia la risposta, e `arturo spazi spegni` ferma anche queste. L'elenco esce solo se c'è una
correzione che nessun /fine ha ancora letto. Dopo il sì a una regola basta una correzione nuova, e allora esce solo
ciò che è venuto dopo il sì (#7526, 17/12/2026): prima una regola accettata che non funzionava non tornava mai. Lo stato sta in ~/.claude/data/correzioni/regole/stato.json: il
testo della regola scritto da Claude, le sigle, le date e la risposta, mai le frasi. Solo libreria standard,
Python 3.8 o successivo, niente rete.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import sys
import time
from pathlib import Path

QUI = Path(os.path.realpath(__file__)).parent
sys.path.insert(0, str(QUI))
sys.path.insert(0, str(QUI.parent / "hooks"))
import correzioni  # noqa: E402
import spazi  # noqa: E402
import todo_store as ts  # noqa: E402  il lucchetto fra processi
from radici import radice_orsa, scrivi_atomico  # noqa: E402

SOGLIA = spazi.SOGLIA_ORSA  # sessioni diverse con la stessa correzione
PER_SESSIONE = 1
PER_SETTIMANA = 2
NIENTE = 3
POCHE = 4


def file_stato() -> Path:
    # In una cartella sua: i *.json di data/correzioni/ sono sessioni, e si tolgono dopo 14 giorni.
    return correzioni.cartella() / "regole" / "stato.json"


def leggi_stato() -> dict:
    try:
        dati = json.loads(file_stato().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        dati = {}
    dati = dati if isinstance(dati, dict) else {}
    regole = dati.get("regole")
    letti = dati.get("letti")
    return {"regole": {k: v for k, v in regole.items() if isinstance(v, dict)} if isinstance(regole, dict) else {},
            "letti": [x for x in letti if isinstance(x, str)] if isinstance(letti, list) else []}


def scrivi_stato(dati: dict) -> None:
    gi = file_stato().parent / ".gitignore"
    if not gi.exists():
        gi.write_text("# Le regole proposte restano su questo computer.\n*\n", encoding="utf-8")
    scrivi_atomico(file_stato(), json.dumps(dati, ensure_ascii=False, indent=1) + "\n")


def sigla(sessione: str, testo: str) -> str:
    """Il nome di una correzione. Un numero cambierebbe se un'altra sessione ne scrive una fra i due comandi."""
    return hashlib.sha256(f"{sessione}\0{testo}".encode("utf-8")).hexdigest()[:6]


def gia_proposte(stato: dict) -> set:
    """Le sigle delle correzioni che stanno già in una regola proposta."""
    return {s for r in stato["regole"].values() for p in [r] + ritorni(r) for s in (p.get("sigle") or [])
            if isinstance(s, str)}


def ritorni(r: dict) -> list:
    """Le volte che una regola accettata è tornata, ognuna con le sue sigle e la risposta."""
    voci = r.get("ritorni")
    return [x for x in voci if isinstance(x, dict)] if isinstance(voci, list) else []


def accettata_il(r: dict) -> str:
    """Da quando la regola vale, o "" se non vale: senza un sì, o se la persona ha già detto no a un suo ritorno.
    Le risposte di prima del 17/12/2026 hanno solo il giorno: contano dalla sua fine."""
    if r.get("risposta") != "sì" or any(x.get("risposta") == "no" for x in ritorni(r)):
        return ""
    inizi = [str(r.get("risposta_quando") or "") or str(r.get("risposta_data") or "") + "T23:59:59"]
    return max(inizi + [str(x.get("risposta_quando") or x.get("quando") or "") for x in ritorni(r)])


def recenti() -> list:
    """Le correzioni degli ultimi giorni, dalla più vecchia, senza quelle già dentro una proposta."""
    limite = time.time() - correzioni.GIORNI * 86400
    proposte = gia_proposte(leggi_stato())
    # Anche quelle che /inizio ha già proposto a parole uguali (bin/spazi.py).
    parole_proposte = [set(p) for p in spazi.leggi_stato()["orsa"] if isinstance(p, list)]
    fuori = []
    for f in correzioni.cartella().glob("*.json"):
        try:
            if f.stat().st_mtime < limite:
                continue
        except OSError:
            continue
        for v in correzioni.leggi(f.stem):
            testo = " ".join(v["testo"].split())
            s = sigla(f.stem, testo)
            if not testo or s in proposte or any(spazi.simili(spazi.parole(testo), p) for p in parole_proposte):
                continue
            fuori.append({"sigla": s, "sessione": f.stem, "testo": testo, "quando": str(v.get("quando") or ""),
                          "skill": correzioni.skill_di(v)})
    return sorted(fuori, key=lambda c: (c["quando"], c["sigla"]))


def data(quando: str) -> str:
    try:
        d = dt.datetime.fromisoformat(quando)
    except ValueError:
        return "senza data"
    return f"{d.day}/{d.month}"


def limiti_permettono(stato: dict, sessione: str) -> bool:
    fatte = [p for r in stato["regole"].values() for p in [r] + ritorni(r)]
    if sum(1 for r in fatte if r.get("sessione") == sessione) >= PER_SESSIONE:
        return False
    da = (dt.datetime.now() - dt.timedelta(days=7)).isoformat(timespec="seconds")
    return sum(1 for r in fatte if str(r.get("quando") or "") >= da) < PER_SETTIMANA


def ripetute(sessione: str) -> int:
    if spazi.spente(spazi.leggi_stato()):
        print("Le proposte sono spente (arturo spazi accendi le riprende).")
        return NIENTE
    with ts.Lucchetto(_lucchetto()):
        stato = leggi_stato()
        voci = recenti()
        letti = set(stato["letti"])
        valide = {i: accettata_il(r) for i, r in stato["regole"].items() if accettata_il(r)}
        dopo_il_si = [c for c in voci if valide and c["quando"] > min(valide.values())]
        if all(c["sigla"] in letti for c in voci) or not limiti_permettono(stato, sessione):
            print("Niente da leggere.")
            return NIENTE
        if len({c["sessione"] for c in voci}) < SOGLIA:
            voci = dopo_il_si
            if not {c["sigla"] for c in voci} - letti:
                print("Niente da leggere.")
                return NIENTE
        stato["letti"] = sorted(letti & {c["sigla"] for c in recenti()} | {c["sigla"] for c in voci})
        scrivi_stato(stato)
    quante = len({c["sessione"] for c in voci})
    print(f"CORREZIONI DEGLI ULTIMI {correzioni.GIORNI} GIORNI ({len(voci)}, in {quante} sessioni: "
          "sigla · data · sessione · testo)")
    for c in voci:
        print(f"{c['sigla']} · {data(c['quando'])} · {c['sessione'][:8]} · {c['testo']}"
              + (f" [skill: {c['skill']}]" if c["skill"] else ""))
    if valide:
        print("REGOLE ACCETTATE (se una correzione venuta dopo il sì dice la stessa cosa, la regola non funziona: torna ID SIGLA):")
        for i, quando in valide.items():
            print(f"- {i} · dal {data(quando)} · {stato['regole'][i].get('testo')}")
    altre = [r for i, r in stato["regole"].items() if i not in valide]
    if altre:
        print("REGOLE GIÀ PROPOSTE (non tornano, nemmeno con altre parole):")
        for r in altre:
            print(f"- {r.get('testo')} ({r.get('risposta') or 'senza risposta'})")
    return 0


def _lucchetto() -> Path:
    file_stato().parent.mkdir(parents=True, exist_ok=True)
    return file_stato()


def destinazione(membri: list) -> str:
    """Dove va la regola: nella skill della persona in cui è nata la maggior parte delle correzioni, o nel CLAUDE.md."""
    sessioni = {c["sessione"] for c in membri}
    per_skill: dict = {}
    for c in membri:
        if c["skill"]:
            per_skill.setdefault(c["skill"], set()).add(c["sessione"])
    for nome in sorted(per_skill, key=lambda n: (-len(per_skill[n]), n)):
        if 2 * len(per_skill[nome]) > len(sessioni) and (radice_orsa() / "skills" / nome / "SKILL.md").is_file():
            return f"nella tua skill {nome} (~/.claude/skills/{nome}/SKILL.md)"
    return "nel tuo CLAUDE.md, dove vale in ogni sessione"


def regola(sessione: str, argomenti: list) -> int:
    testo = " ".join(argomenti[0].split()) if argomenti else ""
    sigle = list(dict.fromkeys(a.strip(",").lower() for a in argomenti[1:]))
    if not testo or not sigle:
        print('Errore: scrivi la regola e le sigle, per esempio arturo correzione regola "Le date in forma 4/11" '
              "a1b2c3 d4e5f6 778899.", file=sys.stderr)
        return 2
    if len(testo) > correzioni.LUNGHEZZA:
        print(f"Errore: la regola supera {correzioni.LUNGHEZZA} caratteri. Scrivila in una riga.", file=sys.stderr)
        return 2
    with ts.Lucchetto(_lucchetto()):
        stato = leggi_stato()
        per_sigla = {c["sigla"]: c for c in recenti()}
        ignote = [s for s in sigle if s not in per_sigla]
        if ignote:
            print(f"Errore: sigle che non stanno nell'elenco: {', '.join(ignote)}. Le sigle vere le stampa "
                  "arturo correzione ripetute.", file=sys.stderr)
            return 2
        if not limiti_permettono(stato, sessione):
            print(f"Niente proposta: al massimo {PER_SESSIONE} per sessione e {PER_SETTIMANA} in sette giorni.")
            return NIENTE
        membri = [per_sigla[s] for s in sigle]
        quante = len({c["sessione"] for c in membri})
        if quante < SOGLIA:
            print(f"Niente proposta: queste correzioni stanno in {quante} sessioni diverse, ne servono {SOGLIA}.")
            return POCHE
        ident = sigla("regola", testo)
        stato["regole"][ident] = {"testo": testo, "sigle": sigle, "sessione": sessione, "risposta": None,
                                  "quando": dt.datetime.now().isoformat(timespec="seconds")}
        scrivi_stato(stato)
    print(f"REGOLA {ident}: in {quante} sessioni degli ultimi {correzioni.GIORNI} giorni hai corretto la stessa cosa.")
    print("\nProve:")
    for c in membri:
        print(f"- {data(c['quando'])}: \"{c['testo']}\"")
    print(f"\nRegola proposta: {testo}")
    print(f"Dove va: {destinazione(membri)}.")
    print("Scrivimi **regola sì** e la scrivo lì, **regola no** e non torna più.")
    return 0


def torna(sessione: str, argomenti: list) -> int:
    ident, sigle = (argomenti or [""])[0], list(dict.fromkeys(a.strip(",").lower() for a in argomenti[1:]))
    with ts.Lucchetto(_lucchetto()):
        stato = leggi_stato()
        r = stato["regole"].get(ident)
        dal = accettata_il(r) if r else ""
        per_sigla = {c["sigla"]: c for c in recenti()}
        ignote = [s for s in sigle if s not in per_sigla]
        if not dal or not sigle or ignote:
            print("Errore: " + (f"sigle che non stanno nell'elenco: {', '.join(ignote)}." if dal and ignote else
                                "scrivi arturo correzione torna ID SIGLA..., con l'ID di una regola accettata.")
                  + " ID e sigle li stampa arturo correzione ripetute.", file=sys.stderr)
            return 2
        if not limiti_permettono(stato, sessione):
            print(f"Niente proposta: al massimo {PER_SESSIONE} per sessione e {PER_SETTIMANA} in sette giorni.")
            return NIENTE
        membri = [per_sigla[s] for s in sigle]
        prima = [c["sigla"] for c in membri if c["quando"] <= dal]
        if prima:
            print(f"Niente proposta: {', '.join(prima)} è di prima del sì alla regola, non dice se funziona.")
            return POCHE
        r["ritorni"] = ritorni(r) + [{"sigle": sigle, "sessione": sessione, "risposta": None,
                                      "quando": dt.datetime.now().isoformat(timespec="seconds")}]
        scrivi_stato(stato)
    print(f"REGOLA {ident} NON BASTA: l'hai accettata il {data(dal)}, e dopo hai corretto di nuovo la stessa cosa.")
    print(f"\nRegola di oggi: {r.get('testo')}\n\nProve:")
    for c in membri:
        print(f"- {data(c['quando'])}: \"{c['testo']}\"")
    return 0


def risposta(argomenti: list) -> int:
    ident, detta = (argomenti + ["", ""])[:2]
    detta = {"si": "sì", "sì": "sì", "no": "no"}.get(detta.lower(), "")
    with ts.Lucchetto(_lucchetto()):
        stato = leggi_stato()
        if not detta or ident not in stato["regole"]:
            print("Errore: scrivi arturo correzione risposta ID si|no, con l'ID di una regola proposta.", file=sys.stderr)
            return 2
        r = stato["regole"][ident]
        aperti = [x for x in ritorni(r) if not x.get("risposta")]  # la risposta va al ritorno, se ce n'è uno aperto
        (aperti[-1] if aperti else r).update(risposta=detta, risposta_data=dt.date.today().isoformat(),
                                             risposta_quando=dt.datetime.now().isoformat(timespec="seconds"))
        scrivi_stato(stato)
    print(f"{ident}: risposta {detta}, la proposta non torna.")
    return 0


def main(verbo: str, argomenti: list) -> int:
    if verbo == "risposta":
        return risposta(argomenti)
    sessione = correzioni.sessione_corrente()
    if verbo == "torna":
        return torna(sessione, argomenti)
    return ripetute(sessione) if verbo == "ripetute" else regola(sessione, argomenti)
