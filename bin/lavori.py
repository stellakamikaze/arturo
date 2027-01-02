"""arturo lavoro: un lavoro che torna, e i dati della persona che ogni modulo richiede. Si dicono una volta sola.

Nasce dalla prova del 2/1/2027 (#7816). Claude cataloga e compila già bene da solo, ma cambiando cartella dimentica la
forma voluta e i dati già dettati: 0 volte su 2, con la sua memoria e con quella di Arturo. Qui restano tre cose per ogni
lavoro: la forma, i dati, quanto Claude fa da solo. La quarta, com'è finita, è `arturo esito`. Mai istruzioni sul come.

  forma "LAVORO" --come "..."   come la persona vuole quel lavoro. LAVORO è la parola con cui lo chiede: "catalogo di progetti"
      --da-solo GRADO       chiedi (di serie: quando lo chiede lei), prepara (preparalo e aspetta il sì), fai (fallo e dillo)
      --parole "elenco, spese"   altri modi di chiamarlo, e ciò che arriva quando è ora di farlo
      --fonte "..."  --id ID (per aggiornare una scheda precisa, anche nel nome)
  dato NOME=VALORE [NOME=VALORE ...]   i dati che tornano in ogni modulo: sede, PEC, telefono, IBAN, numero di soci
      --di "CHI"            di chi sono: la persona, la sua associazione, la sua ditta
      --fonte "..."         da dove si sa: "detto dalla persona", "verbale del 18/5/2024"
      --data AAAA-MM-GG     da quando vale; senza, oggi
  dati [NOME ...]    i valori, con fonte e data. Senza nomi tutti; --di "CHI" restringe
  elenco             i lavori, e dei dati solo i nomi
  togli ID           toglie una scheda o un dato
  (il messaggio della persona passa da `arturo esito blocco`, che chiama blocco() qui sotto)

Il messaggio della persona porta la forma del lavoro che nomina e, se c'è un modulo da riempire, i NOMI dei dati che ci
sono. I valori non escono mai da qui da soli: li legge Claude con `dati`, quando un campo li chiede.
Una scheda per file, in data/memory/lavori/ e data/memory/dati/: stesso interruttore e stessa copia privata della memoria.
Solo libreria standard, Python 3.8 o successivo. Banco: tests/test_lavori.py.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.append(str(Path(os.path.realpath(__file__)).parent))
import esiti  # noqa: E402
from esiti import VUOTE_PIANE, accesa, chiave, memoria, nuovi_per, piano, radici_di, una_riga  # noqa: E402
from radici import radice_orsa, scrivi_atomico  # noqa: E402

GRADI = {"chiedi": "", "prepara": "preparalo senza chiedere e aspetta il sì prima di consegnarlo",
         "fai": "fallo senza chiedere e dillo alla fine; invii, pagamenti e firme restano col sì"}
MASSIMO_COME = 800
MASSIMO_LAVORI = 3
MASSIMO_NOMI = 30
ID = r"[a-z0-9][a-z0-9-]{1,79}"
# La persona dice come vuole una cosa, oggi e le altre volte.
PREFERENZA = re.compile(r"\bd'ora in (?:poi|avanti)\b|\b(?:voglio|vorrei|preferisco|usa|metti|fammi|falli|falle|fallo)\b[^.?!\n]{0,60}"
                        r"\b(?:sempre|ogni volta|tutte le volte)\b|\bsempre (?:così|in quest|con quest|quest[aeio])"
                        r"|\bsenza (?:chieder|domandar)\w*|\b(?:fall|preparal|mandal)[oiae] da solo\b"
                        r"|\b(?:li|le|lo|la) (?:voglio|vorrei|preferisco) (?:sempre |tutt[ei] )?così\b", re.IGNORECASE)
# La persona detta un suo dato: il nome del dato e, poco dopo, un valore con una cifra o una chiocciola.
DETTATO = re.compile(r"\b(?:pec|iban|partita iva|p\.? ?iva|codice fiscale|telefono|cellulare|indirizzo|sede(?: legale)?|codice univoco|sdi"
                     r"|matricola)\b[^?!\n]{0,60}?(?:\d{2}|\w@\w)", re.IGNORECASE)
# C'è qualcosa da riempire. "Il progetto non compila" non lo è.
CARTA = (r"(?:modul[oi]\b|domand[ae]\b|formular|questionari|contratt|iscrizion|anagrafic|candidatur|richiest|fattur|dichiarazion"
         r"|ricevut|preventiv)")
MODULO = re.compile(r"(?<!non )\b(?:compil|riemp|complet)\w*[^.?!\n]{0,60}\b" + CARTA + r"|\bmodulo (?:di|da|per) (?:iscri|richie|domand|ades|compil)"
                    r"|\b(?:i|coi|con i) (?:miei|nostri) dati\b|\bdati (?:anagrafici|fiscali|bancari|di fatturazione)\b"
                    r"|\bfill (?:in|out)\b[^.?!\n]{0,40}\bform\b", re.IGNORECASE)


def cartella(tipo: str) -> Path:
    return radice_orsa() / "data" / "memory" / tipo


def leggi(tipo: str) -> list:
    """Le schede di "lavori" o "dati", dalla più recente. Una rotta si salta: non deve fermare il messaggio."""
    campi = ("lavoro", "come") if tipo == "lavori" else ("nome", "valore")
    trovate = []
    for f in sorted(cartella(tipo).glob("*.json")):
        try:
            e = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(e, dict) and all(isinstance(e.get(c), str) and e[c] for c in campi):
            trovate.append(dict(e, id=f.stem))
    return sorted(trovate, key=lambda e: str(e.get("aggiornato") or ""), reverse=True)


def scrivi(tipo: str, nome: str, e: dict) -> None:
    f = cartella(tipo) / f"{nome}.json"
    e = {k: v for k, v in e.items() if k != "id"}
    e["aggiornato"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    scrivi_atomico(f, json.dumps(e, ensure_ascii=False, indent=1) + "\n")


def parole_di(testo: str) -> list:
    """Le parole in ordine, alla radice, anche corte: un lavoro si può chiamare "CV"."""
    return [re.sub(r"[aeiou]{1,2}$", "", p)[:9] or p for p in re.findall(r"[a-z0-9]+", piano(testo)) if len(p) >= 2 and p not in VUOTE_PIANE]


def che_tornano(testo: str, lavori: list) -> list:
    """I lavori nominati nel messaggio: la prima parola del nome ("catalogo" di "catalogo di progetti") o una di --parole,
    oppure due delle altre."""
    dette = set(parole_di(testo))
    punti = []
    for n, e in enumerate(lavori):
        nome = parole_di(e["lavoro"])
        nomi = set(nome[:1]) | radici_di(e.get("parole") or "")
        voto = 2 * len(nomi & dette) + len((set(nome[1:]) - nomi) & dette)
        if voto >= 2:
            punti.append((-voto, n, e))
    return [p[-1] for p in sorted(punti, key=lambda p: p[:2])]


def giorno(data) -> str:
    try:
        return datetime.date.fromisoformat(str(data)[:10]).strftime("%d/%m/%Y")
    except ValueError:
        return "data ignota"


def riga_lavoro(e: dict) -> str:
    grado = GRADI.get(e.get("da_solo") or "", "")
    return (f"{e['lavoro']}: {e['come']}" + (f" · {grado}" if grado else "")
            + f" · {e.get('fonte') or 'detto dalla persona'}, {giorno(e.get('data'))} [{e['id']}]")


def riga_dato(e: dict) -> str:
    return (f"{e['nome']}" + (f" di {e['di']}" if e.get("di") else "") + f": {e['valore']} · "
            f"{e.get('fonte') or 'fonte non scritta'}, {giorno(e.get('data'))} [{e['id']}]")


def nomi_dei_dati(dati: list) -> str:
    gruppi: dict = {}
    for e in dati[:MASSIMO_NOMI]:
        gruppi.setdefault(e.get("di") or "", []).append(e["nome"])
    return "; ".join(", ".join(n) + (f" di {di}" if di else "") for di, n in gruppi.items())


def carta_di_credito(valore: str) -> bool:
    """13-19 cifre che passano il controllo di Luhn. Un IBAN ha le lettere, una partita IVA undici cifre."""
    cifre = re.sub(r"[ -]", "", valore)
    if not re.fullmatch(r"\d{15,19}", cifre):
        return False
    return sum(int(c) if i % 2 == 0 else sum(divmod(int(c) * 2, 10)) for i, c in enumerate(reversed(cifre))) % 10 == 0


def rifiuta(testo: str) -> bool:
    sospetti = memoria().motivi_scanner(testo)
    if sospetti:
        print("non scritto: " + "; ".join(map(str, sospetti))[:300] + ". Riscrivi senza.", file=sys.stderr)
    return bool(sospetti)


def errore(testo: str, codice: int = 2) -> int:
    print(testo, file=sys.stderr)
    return codice


# --- comandi -------------------------------------------------------------------------------------------------------

def comando_forma(a) -> int:
    lavoro, come = una_riga(a.lavoro), una_riga(a.come, MASSIMO_COME + 1)
    nome = a.id or chiave(lavoro, "")
    if not re.fullmatch(ID, nome):
        return errore(f"id non valido: {nome}")
    prima = next((e for e in leggi("lavori") if e["id"] == nome), None)
    if a.id and prima is None:
        return errore(f"nessun lavoro con id {a.id}: arturo lavoro elenco li mostra", 3)
    if prima is None and not (parole_di(lavoro) and come):
        return errore('per un lavoro nuovo servono il nome e --come "..."')
    if len(come) > MASSIMO_COME:
        return errore(f"--come supera {MASSIMO_COME} caratteri: qui sta la forma, il modello intero resta in un file tuo")
    e = dict(prima or {"da_solo": "chiedi"})
    e["lavoro"] = lavoro or e["lavoro"]
    for campo, nuovo in (("come", come), ("parole", una_riga(a.parole)), ("fonte", una_riga(a.fonte)), ("da_solo", a.da_solo)):
        if nuovo:
            e[campo] = nuovo
    e["data"] = time.strftime("%Y-%m-%d")
    if rifiuta(json.dumps(e, ensure_ascii=False)):
        return 5
    gemelli = [x["lavoro"] + f" [{x['id']}]" for x in leggi("lavori") if x["id"] != nome and parole_di(x["lavoro"])[:1] == parole_di(e["lavoro"])[:1]]
    scrivi("lavori", nome, e)
    if gemelli and not prima:
        print("ce n'è già uno simile: " + ", ".join(gemelli[:3]) + ". Se è lo stesso lavoro tieni una scheda sola: aggiorna quella con --id e togli questa.")
    print(("aggiornato: " if prima else "scritto: ") + riga_lavoro(dict(e, id=nome)))
    return 0


def comando_dato(a) -> int:
    if a.data:
        try:
            datetime.date.fromisoformat(a.data)
        except ValueError:
            return errore("--data vuole la forma AAAA-MM-GG")
    di, pronti = una_riga(a.di), []
    gia = {e["id"]: e for e in leggi("dati")}
    for coppia in a.coppie:  # prima si controllano tutti, poi si scrive: mai metà dei dati
        nome, _, valore = coppia.partition("=")
        nome, valore = una_riga(nome, 60), una_riga(valore)
        if not parole_di(nome) or not valore:
            return errore(f"{una_riga(nome, 40) or 'un dato'}: serve NOME=VALORE")
        if carta_di_credito(valore):
            return errore(f"{nome}: sembra il numero di una carta, e qui non si tiene", 5)
        e = {"nome": nome, "valore": valore, "di": di, "fonte": una_riga(a.fonte), "data": a.data or time.strftime("%Y-%m-%d")}
        if rifiuta(json.dumps(e, ensure_ascii=False)):
            return 5
        pronti.append((chiave(nome, di), e))
    for ident, e in pronti:
        vecchio = gia.get(ident)
        scrivi("dati", ident, e)
        print(("aggiornato: " if vecchio else "scritto: ") + riga_dato(dict(e, id=ident))
              + (f" · prima era {vecchio['valore']}" if vecchio and vecchio["valore"] != e["valore"] else ""))
        gemelli = [f"{x['nome']} di {x.get('di') or 'nessuno'} [{i}]" for i, x in gia.items()
                   if i != ident and not vecchio and set(parole_di(x["nome"])) & set(parole_di(e["nome"]))]
        if gemelli:
            print("  ce n'è già uno simile: " + ", ".join(gemelli[:3]) + ". Se è lo stesso dato togli il doppione.")
    return 0


def comando_dati(a) -> int:
    cercati, di = [set(parole_di(n)) for n in a.nomi], set(parole_di(a.di))
    scelti = [e for e in leggi("dati") if (not cercati or any(c & set(parole_di(e["nome"])) for c in cercati))
              and (not di or di & set(parole_di(e.get("di") or "")))]
    for e in scelti:
        print("- " + riga_dato(e))
    if not scelti:
        print("nessun dato" + (". Ci sono: " + nomi_dei_dati(leggi("dati")) if leggi("dati") else ""))
    return 0


def comando_elenco(_a) -> int:
    lavori, dati = leggi("lavori"), leggi("dati")
    for e in lavori:
        print("- " + riga_lavoro(e))
    if dati:
        print("Dati, solo i nomi (i valori: arturo lavoro dati): " + nomi_dei_dati(dati))
    if not (lavori or dati):
        print("nessun lavoro e nessun dato")
    return 0


def comando_togli(a) -> int:
    for tipo in ("lavori", "dati"):
        f = cartella(tipo) / f"{a.id}.json"
        if re.fullmatch(ID, a.id) and f.is_file():
            f.unlink()
            print(f"tolto: {a.id}")
            return 0
    return errore(f"nessuna scheda con id {a.id}: arturo lavoro elenco e arturo lavoro dati li mostrano", 3)


# --- il messaggio della persona ------------------------------------------------------------------------------------

def blocco(testo: str, sessione: str) -> list:
    """Le righe da mettere davanti a Claude. Dei dati solo i nomi: il valore di un IBAN non entra in una conversazione
    che non lo chiede. Lo chiama esiti.comando_blocco, che ha già letto il messaggio: un processo solo per messaggio."""
    ci_sono = [t for t in ("lavori", "dati") if cartella(t).is_dir()]
    preferenza, dettato, modulo = (bool(r.search(testo)) for r in (PREFERENZA, DETTATO, MODULO))
    if not (ci_sono or preferenza or dettato or modulo) or not accesa():
        return []
    righe = []
    tornano = nuovi_per(sessione, che_tornano(testo, leggi("lavori"))[:MASSIMO_LAVORI])
    if tornano:
        righe.append("LAVORO CHE TORNA: la persona ha già detto come lo vuole. Seguilo senza richiederlo; se adesso chiede altro, vale adesso.")
        righe += ["- " + riga_lavoro(e) for e in tornano]
    dati = leggi("dati")
    nominati = [e for e in dati if set(parole_di(e["nome"])) <= set(parole_di(testo))]
    if dati and (modulo or nominati):
        righe.append(f"DATI GIÀ DATI, solo i nomi: {nomi_dei_dati(dati)}. Se un campo ne chiede uno leggi il valore con arturo lavoro dati, "
                     "invece di chiederlo. Di' da dove viene e di quando è; se un documento più recente dice altro, vale il documento.")
    if preferenza:
        righe.append("FORMA: sembra che la persona dica come vuole un lavoro anche le altre volte. Se è così scrivilo ora: arturo lavoro forma "
                     '"<la parola con cui lo chiede>" --come "<la forma, con le sue parole>" --parole "<altri nomi, e ciò che arriva quando è ora di farlo>". Se ha detto quanto fare '
                     "da solo: --da-solo prepara (lo prepari e aspetti il sì) o fai (lo fai e lo dici). Solo ciò che ha detto.")
    if dettato or modulo:
        righe.append("DATI: quelli della persona o della sua organizzazione che torneranno in altri moduli, dettati da lei o trovati nei suoi "
                     'documenti, scrivili ora: arturo lavoro dato "<NOME>=<VALORE>" ... --di "<chi>" --fonte "<detto dalla persona, o il documento>" '
                     "--data <quella del documento>, un comando per fonte. Poi dillo in una riga. Mai dati di altri, password, carte o salute.")
    return righe


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="arturo lavoro", description="la forma di un lavoro che torna, e i dati già dati")
    s = p.add_subparsers(dest="cmd")
    c = s.add_parser("forma")
    c.add_argument("lavoro", nargs="?", default="")
    c.add_argument("--da-solo", dest="da_solo", choices=sorted(GRADI))
    for campo in ("--come", "--parole", "--fonte", "--id"):
        c.add_argument(campo, default="")
    c = s.add_parser("dato")
    c.add_argument("coppie", nargs="+")
    for campo in ("--di", "--fonte", "--data"):
        c.add_argument(campo, default="")
    c = s.add_parser("dati")
    c.add_argument("nomi", nargs="*")
    c.add_argument("--di", default="")
    s.add_parser("elenco")
    s.add_parser("togli").add_argument("id")
    return p


def main(argv=None) -> int:
    for flusso in (sys.stdout, sys.stderr):
        try:
            flusso.reconfigure(encoding="utf-8")
        except Exception:
            pass
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] in (["aiuto"], ["--help"], ["-h"]):
        print(__doc__)
        return 0
    a = parser().parse_args(argv or ["elenco"])
    if a.cmd in ("forma", "dato") and not accesa():
        return errore("memoria spenta: non si scrive niente. Si accende con arturo memoria accendi.", 4)
    return {"forma": comando_forma, "dato": comando_dato, "dati": comando_dati, "elenco": comando_elenco, "togli": comando_togli}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
