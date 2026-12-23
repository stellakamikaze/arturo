"""arturo guardia: le regole della persona che un controllo fa rispettare (#7526, 17/12/2026).

Cosa fa una guardia e dove guarda lo dice hooks/guardia_persona.py, che le legge. Qui si scrivono e si tolgono:

  arturo guardia                        l'elenco, con quante volte ognuna è scattata
  arturo guardia nuova NOME --dove DOVE --cerca ESPRESSIONE [--salvo ESPRESSIONE] --regola "TESTO"
                        --scatta "ESEMPIO" --tace "ESEMPIO"
                                        DOVE è comando, file, testo, prompt o risposta. Nasce come avviso
  arturo guardia prova NOME "TESTO"     dice se scatterebbe su un testo, senza registrare niente
  arturo guardia blocca NOME --parole "FRASE"   da avviso a blocco, con le parole con cui la persona ha detto sì
  arturo guardia avvisa NOME            da blocco ad avviso
  arturo guardia togli NOME             la toglie

Una guardia nuova vuole i due esempi: uno dove deve scattare e uno vicino dove deve tacere. Se uno dei due non torna non
si scrive niente. Un'espressione che su un testo lungo supera due secondi è rifiutata. Solo libreria standard, Python
3.8 o successivo, niente rete.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

QUI = Path(os.path.realpath(__file__)).parent
sys.path.insert(0, str(QUI.parent / "hooks"))
sys.path.insert(0, str(QUI))
import guardia_persona as gp  # noqa: E402
import todo_store as ts  # noqa: E402  il lucchetto fra processi
from radici import scrivi_atomico  # noqa: E402

MASSIMO = 20
LUNGHEZZA = 300
TEMPO = 2.0
NOME = re.compile(r"^[a-z0-9][a-z0-9-]{1,39}$")
OPZIONI = {"nuova": ("dove", "cerca", "salvo", "regola", "scatta", "tace"), "blocca": ("parole",)}
VUOLE = ("dove", "cerca", "regola", "scatta", "tace")
# Testi lunghi dove un'espressione coi ripetitori annidati, tipo (a+)+$, non finisce più.
LENTA = """import json, re, sys
d = json.load(sys.stdin)
n = %d
for t in ["a" * n + "!", " " * n + "!", "a " * (n // 2) + "!", "1" * n + "!"] + [(e * (n // len(e) + 1))[:n] + "!" for e in d["esempi"] if e]:
    for r in d["espressioni"]:
        re.search(r, t, re.I | re.M)
""" % gp.TETTO_TESTO


class Errore(Exception):
    pass


def leggi_tutto() -> dict:
    """Il file intero, con le righe che il controllo non sa usare: riscrivendolo non si perdono."""
    f = gp.file_guardie()
    if not f.exists():
        return {"guardie": []}
    try:
        dati = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Errore(f"{f} non si legge ({e}). Correggilo o spostalo, poi rilancia.")
    if not isinstance(dati, dict) or not isinstance(dati.get("guardie"), list):
        raise Errore(f"{f} non ha la forma attesa: serve un oggetto con l'elenco \"guardie\".")
    return dati


def scrivi(dati: dict) -> None:
    scrivi_atomico(gp.file_guardie(), json.dumps(dati, ensure_ascii=False, indent=1) + "\n")


def lucchetto():
    gp.file_guardie().parent.mkdir(parents=True, exist_ok=True)
    return ts.Lucchetto(gp.file_guardie())


def di_nome(dati: dict, nome: str) -> dict:
    for g in dati["guardie"]:
        if isinstance(g, dict) and g.get("nome") == nome:
            return g
    raise Errore(f"non c'è una guardia di nome \"{nome}\". L'elenco lo dà arturo guardia.")


def opzioni(argomenti: list, nomi: tuple) -> dict:
    prese, i = {}, 0
    while i < len(argomenti):
        chiave = argomenti[i][2:] if argomenti[i].startswith("--") else ""
        if chiave not in nomi or i + 1 >= len(argomenti):
            raise Errore(f"non capisco \"{argomenti[i]}\". Le opzioni sono " + ", ".join("--" + n for n in nomi) + ", ognuna col suo testo.")
        prese[chiave] = argomenti[i + 1]
        i += 2
    return prese


def lenta(g: dict, esempi: list) -> bool:
    ingresso = json.dumps({"espressioni": [g["cerca"]] + ([g["salvo"]] if g.get("salvo") else []), "esempi": esempi})
    try:
        return subprocess.run([sys.executable, "-I", "-c", LENTA], input=ingresso.encode("utf-8"), capture_output=True,
                              timeout=TEMPO + 1).returncode != 0
    except subprocess.TimeoutExpired:
        return True


def nuova(nome: str, argomenti: list) -> str:
    if not NOME.match(nome):
        raise Errore("il nome va in minuscolo, con lettere, numeri e trattini, per esempio date-corte.")
    o = opzioni(argomenti, OPZIONI["nuova"])
    mancano = [k for k in VUOLE if not (o.get(k) or "").strip()]
    if mancano:
        raise Errore("mancano " + ", ".join("--" + k for k in mancano) + ".")
    regola = " ".join(o["regola"].split())
    if len(regola) > LUNGHEZZA:
        raise Errore(f"la regola supera {LUNGHEZZA} caratteri: scrivila in una riga.")
    if o["dove"] not in gp.DOVE:
        raise Errore(f"--dove può essere {', '.join(gp.DOVE)}.")
    g = {"nome": nome, "regola": regola, "dove": o["dove"], "cerca": o["cerca"], "azione": "avvisa",
         "creata": dt.date.today().isoformat()}
    if o.get("salvo"):
        g["salvo"] = o["salvo"]
    if not gp.valida(g):
        raise Errore("l'espressione di --cerca o di --salvo non è valida.")
    if lenta(g, [o["scatta"], o["tace"]]):
        raise Errore(f"l'espressione impiega più di {TEMPO:.0f} secondi su un testo lungo: rendila più semplice.")
    if not gp.scatta(g, o["scatta"]):
        raise Errore("la guardia tace sull'esempio di --scatta: correggi l'espressione.")
    if gp.scatta(g, o["tace"]):
        raise Errore("la guardia scatta sull'esempio di --tace: restringi l'espressione o aggiungi --salvo.")
    with lucchetto():
        dati = leggi_tutto()
        if any(isinstance(x, dict) and x.get("nome") == nome for x in dati["guardie"]):
            raise Errore(f"la guardia \"{nome}\" c'è già: togli quella o scegli un altro nome.")
        if len(dati["guardie"]) >= MASSIMO:
            raise Errore(f"ci sono già {MASSIMO} guardie: togline una.")
        dati["guardie"].append(g)
        scrivi(dati)
    return f"Guardia \"{nome}\" accesa, come avviso: guarda {g['dove']}. Vale da subito, in ogni sessione."


def azione(nome: str, quale: str, argomenti: list) -> str:
    parole = " ".join(opzioni(argomenti, OPZIONI.get(quale, ())).get("parole", "").split())
    if quale == "blocca" and not parole:
        raise Errore("per bloccare serve il sì della persona: aggiungi --parole con la sua frase.")
    with lucchetto():
        dati = leggi_tutto()
        g = di_nome(dati, nome)
        if quale == "blocca" and g.get("dove") == "prompt":
            raise Errore("un messaggio della persona non si ferma: questa guardia può solo avvisare.")
        g["azione"] = quale
        g.pop("parole", None)
        if parole:
            g["parole"] = parole[:LUNGHEZZA]
        scrivi(dati)
    return f"Guardia \"{nome}\": da adesso " + ("blocca." if quale == "blocca" else "avvisa soltanto.")


def togli(nome: str) -> str:
    with lucchetto():
        dati = leggi_tutto()
        g = di_nome(dati, nome)
        dati["guardie"].remove(g)
        scrivi(dati)
    return f"Tolta la guardia \"{nome}\": {g.get('regola')}"


def scatti() -> dict:
    conto: dict = {}
    f = gp.file_registro()
    for file in (Path(str(f) + ".1"), f):
        try:
            righe = file.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for r in righe:
            try:
                d = json.loads(r)
            except ValueError:
                continue
            if isinstance(d, dict):
                quante, _ = conto.get(d.get("nome"), (0, ""))
                conto[d.get("nome")] = (quante + 1, str(d.get("quando") or "")[:10])
    return conto


def elenco() -> str:
    voci = leggi_tutto()["guardie"]
    if not voci:
        return "Nessuna guardia tua. Ne nasce una quando una correzione torna dopo che hai accettato la regola, o se la chiedi."
    conto, righe = scatti(), []
    for g in voci:
        if not gp.valida(g):
            righe.append(f"- {g.get('nome') if isinstance(g, dict) else g}: non si legge, non fa niente. Toglila o correggila.")
            continue
        quante, ultima = conto.get(g["nome"], (0, ""))
        righe.append(f"- {g['nome']} · {g['azione']} · guarda {g['dove']} · "
                     + (f"scattata {quante} volt{'a' if quante == 1 else 'e'}, l'ultima il {ultima}" if quante else "mai scattata") + f"\n  {g['regola']}")
    return f"LE TUE GUARDIE ({len(voci)}):\n" + "\n".join(righe)


def main(argv: list) -> int:
    verbo, resto = (argv[0] if argv else "elenco"), argv[1:]
    if verbo in ("-h", "--help", "aiuto", "help"):
        print(__doc__.strip())
        return 0
    try:
        if verbo == "elenco":
            print(elenco())
        elif verbo in ("nuova", "prova", "blocca", "avvisa", "togli"):
            if not resto:
                raise Errore(f"manca il nome: arturo guardia {verbo} NOME.")
            if verbo == "nuova":
                print(nuova(resto[0], resto[1:]))
            elif verbo == "prova":
                g = di_nome(leggi_tutto(), resto[0])
                if not gp.valida(g):
                    raise Errore(f"la guardia \"{resto[0]}\" non si legge.")
                print("Scatta." if gp.scatta(g, " ".join(resto[1:])) else "Tace.")
            elif verbo == "togli":
                print(togli(resto[0]))
            else:
                print(azione(resto[0], verbo, resto[1:]))
        else:
            raise Errore(f"comando sconosciuto \"{verbo}\". I comandi sono elenco, nuova, prova, blocca, avvisa e togli.")
    except Errore as e:
        print(f"Errore: {e}", file=sys.stderr)
        return 2
    return 0
