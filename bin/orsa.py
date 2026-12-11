#!/usr/bin/env python3
"""arturo orsa: cosa Arturo sa di te e cosa c'è di tuo nella configurazione, in una pagina sola.

L'Orsa è la parte della configurazione che è della persona (docs/strati.md): istruzioni, voce, aggiunte,
skill, memoria, automazioni accettate, todo. Le parti stavano in otto posti, ognuna col suo comando. Qui
si leggono insieme, e ogni parte dice dove sta e come si cambia (roadmap C, piano del 14/11/2026, #5620).

  arturo orsa            la pagina
  arturo orsa --json     gli stessi dati, per un'altra pagina o per Volta

Legge e basta: non scrive, non usa la rete e non copia il testo dei file. Di CLAUDE.md dà solo i titoli, perché
il testo può contenere dati privati e la pagina finisce nella conversazione. Una parte che non si legge dice il
motivo e non ferma le altre. Solo libreria standard, Python 3.8 o successivo.
"""
from __future__ import annotations

import json
import os
import re
import sys
import textwrap
import time
from pathlib import Path

sys.path.append(str(Path(os.path.realpath(__file__)).parent.parent / "hooks"))
sys.path.insert(0, str(Path(os.path.realpath(__file__)).parent))
import todo_store as ts  # noqa: E402
from disegno import titolo  # noqa: E402
from radici import _corto, radice_arturo, radice_orsa  # noqa: E402

LARGHEZZA = 78
MAX_TITOLO = 60      # caratteri di un titolo di CLAUDE.md
MAX_TITOLI = 12      # titoli elencati: oltre, il conto
MAX_VOCI = 12        # skill, aggiunte e automazioni elencate nella pagina: il JSON le ha tutte
RECINTO = re.compile(r"^\s*(```|~~~)")
INTESTAZIONE = re.compile(r"^(#{1,2})\s+(.+?)\s*#*\s*$")
COME_SCRIVO = "come scrivo"

for _flusso in (sys.stdout, sys.stderr):
    try:
        _flusso.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def testo_di(f: Path) -> str:
    """Il testo del file, vuoto se il file non c'è. Un file che c'è ma non si legge fa errore."""
    try:
        return f.read_text(encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return ""


def titoli(testo: str) -> list:
    """I titoli "## " fuori dai blocchi di codice, o i "# " se non c'è nessun "## "."""
    trovati, dentro = {1: [], 2: []}, False
    for riga in testo.splitlines():
        if RECINTO.match(riga):
            dentro = not dentro
            continue
        m = None if dentro else INTESTAZIONE.match(riga)
        if m:
            trovati[len(m.group(1))].append(m.group(2)[:MAX_TITOLO])
    return trovati[2] or trovati[1]


def regole() -> dict:
    import permessi
    f = radice_orsa() / "CLAUDE.md"
    testo = testo_di(f)
    return {"file": _corto(f), "righe": len(testo.splitlines()), "titoli": titoli(testo),
            "modalita_auto": len(permessi.della_persona(permessi.leggi()))}


def voce() -> dict:
    f = radice_orsa() / "personale" / "humanizer.md"
    istruzioni = titoli(testo_di(radice_orsa() / "CLAUDE.md"))
    return {"file": _corto(f), "righe": len(testo_di(f).splitlines()),
            "come_scrivo": any(t.casefold().startswith(COME_SCRIVO) for t in istruzioni)}


def aggiunte() -> dict:
    import nome
    cartella = radice_orsa() / "personale"
    voci = []
    if cartella.is_dir():
        voci = sorted(p.name + ("/" if p.is_dir() else "") for p in cartella.iterdir()
                      if not p.name.startswith((".", "__")) and p.name != "humanizer.md")
    return {"cartella": _corto(cartella), "voci": voci, "nome": nome.leggi()}


def skill() -> dict:
    """Le skill, i comandi e gli stili della persona. Col plugin sono tutti quelli in ~/.claude. Col clone la
    cartella è la stessa di Arturo: sono suoi quelli che il ramo pubblicato di Arturo non ha."""
    import personale
    orsa, codice = radice_orsa(), radice_arturo()
    clone = os.path.realpath(str(orsa)) == os.path.realpath(str(codice))
    if not clone:
        mie = personale.nomi(orsa, codice)
        comuni = set(personale.nomi(codice)) & set(mie)
    else:
        ref = personale.riferimento(orsa)
        r = personale.git(orsa, "ls-tree", "-r", "--name-only", ref, "--", "skills", "commands",
                          "output-styles") if ref else None
        if r is None or r.returncode != 0:
            raise OSError("non trovo il ramo di Arturo in ~/.claude, e senza non distinguo le tue dalle sue")
        di_arturo = r.stdout.splitlines()
        mie = {n: rel for n, rel in personale.nomi(orsa).items()
               if not any(a == rel or a.startswith(rel + "/") for a in di_arturo)}
        comuni = set()
    return {"voci": [{"nome": n, "file": rel, "al_posto_di_arturo": n in comuni} for n, rel in sorted(mie.items())]}


def ricordi() -> dict:
    import memoria
    r = memoria.riepilogo()
    return {"accesa": r["accesa"], "note": r["note_totali"], "progetti": len(r["progetti"]),
            "dormienti": len(r["dormienti"])}


def correzioni_recenti() -> dict:
    import correzioni
    limite, sessioni, totale = time.time() - correzioni.GIORNI * 86400, 0, 0
    for f in correzioni.cartella().glob("*.json"):
        try:
            if f.stat().st_mtime < limite:
                continue
        except OSError:
            continue
        n = len(correzioni.leggi(f.stem))
        sessioni += bool(n)
        totale += n
    return {"giorni": correzioni.GIORNI, "correzioni": totale, "sessioni": sessioni}


def automazioni() -> dict:
    import scoperta
    attive, accettate, sospese = [], [], []
    for ident, p in scoperta.leggi_proposte().items():
        if not isinstance(p, dict):
            continue
        v = {"id": ident, "descrizione": str(p.get("descrizione") or "")}
        if p.get("stato") == "accettata" and p.get("creata"):
            # Un file che la persona ha tolto a mano non è più un'automazione sua.
            if os.path.exists(str(p["creata"])):
                attive.append(dict(v, file=_corto(Path(str(p["creata"])))))
        elif p.get("stato") == "accettata":
            accettate.append(v)
        elif p.get("stato") == "proposta":
            sospese.append(v)
    return {"attive": attive, "accettate": accettate, "senza_risposta": sospese}


def compiti() -> dict:
    """I conti dei todo. Con una fonte esterna non la chiama: può stare in rete e metterci un minuto."""
    if ts.comando_fonte():
        return {"fonte": ts.nome_fonte()}
    todo, _avvisi = ts.carica()
    conti = {}
    for t in todo.values():
        g = ts.gruppo(t)
        if g is not None and t["progetto"] != ts.PROGETTO_PERCORSO:
            conti[g] = conti.get(g, 0) + 1
    return {"fonte": None, "aperti": sum(conti.values()), "gruppi": conti}


PARTI = (("regole", regole), ("voce", voce), ("aggiunte", aggiunte), ("skill", skill), ("memoria", ricordi),
         ("correzioni", correzioni_recenti), ("automazioni", automazioni), ("todo", compiti))


def raccogli() -> dict:
    """Tutte le parti. Una che fa errore diventa {"errore": motivo}."""
    dati = {"versione": 1, "orsa": _corto(radice_orsa())}
    for chiave, leggi in PARTI:
        try:
            dati[chiave] = leggi()
        except Exception as e:  # noqa: BLE001 - una parte rotta non toglie le altre alla persona
            dati[chiave] = {"errore": " ".join(str(e).split())[:200] or type(e).__name__}
    return dati


def quanti(n: int, uno: str, molti: str) -> str:
    return f"{n} {uno if n == 1 else molti}"


def elenco_corto(voci: list, tetto: int) -> str:
    """Le prime `tetto` voci in fila, poi quante restano."""
    testo = ", ".join(voci[:tetto])
    return testo + (f" e altre {len(voci) - tetto}" if len(voci) > tetto else "")


def righe_regole(d: dict) -> list:
    if not d["righe"]:
        fuori = [f"Non hai ancora le tue istruzioni. /setup scrive con te {d['file']}."]
    else:
        fuori = [f"{d['file']}: {quanti(d['righe'], 'riga', 'righe')}."]
        if d["titoli"]:
            fuori.append("Parla di: " + elenco_corto(d["titoli"], MAX_TITOLI) + ".")
        fuori.append('Per cambiarle: dillo a Claude ("da ora in poi…").')
    if d["modalita_auto"]:
        n = quanti(d["modalita_auto"], "permesso dato", "permessi dati")
        fuori.append(f"Hai {n} a Claude in modalità auto: arturo permessi.")
    return fuori


def righe_voce(d: dict) -> list:
    fuori = []
    if d["righe"]:
        fuori.append(f"{d['file']}: {quanti(d['righe'], 'riga', 'righe')}. /voce la approfondisce.")
    if d["come_scrivo"]:
        fuori.append('La sezione "Come scrivo" sta nel tuo CLAUDE.md.')
    return fuori or ["Arturo non conosce ancora la tua voce. /voce la ricava dai tuoi testi."]


def righe_aggiunte(d: dict) -> list:
    fuori = [f"Mi chiami {d['nome']}: arturo nome."] if d["nome"] else []
    if d["voci"]:
        fuori.append(f"{d['cartella']}: " + elenco_corto(d["voci"], MAX_VOCI) + ".")
    return fuori


def righe_skill(d: dict) -> list:
    if not d["voci"]:
        return ["Nessuna, per ora. /creaskill ne fa una da un lavoro che rifai spesso."]
    nomi = [v["nome"] + (" (al posto di quella di Arturo)" if v["al_posto_di_arturo"] else "") for v in d["voci"]]
    return [f"{len(nomi)}: " + elenco_corto(nomi, MAX_VOCI) + ".", "Stanno in skills/, commands/ e output-styles/."]


def righe_memoria(d: dict) -> list:
    if not d["note"]:
        fuori = ["Nessuna nota ancora. Le prime arrivano quando chiudi con /fine."]
    else:
        fuori = [f"{quanti(d['note'], 'nota', 'note')} su {quanti(d['progetti'], 'progetto', 'progetti')}"
                 + (f", {d['dormienti']} dormienti" if d["dormienti"] else "") + ": arturo memoria."]
    return fuori if d["accesa"] else ["La memoria è spenta: arturo memoria accendi."] + fuori


def righe_correzioni(d: dict) -> list:
    if not d["correzioni"]:
        return []
    return [f"{quanti(d['correzioni'], 'correzione', 'correzioni')} negli ultimi {d['giorni']} giorni, in "
            f"{quanti(d['sessioni'], 'sessione', 'sessioni')}. Una che vale sempre: chiedi a Claude di renderla fissa."]


def righe_automazioni(d: dict) -> list:
    fuori = [f"{v['id']}: {v['descrizione']} ({v['file']})" for v in d["attive"][:MAX_VOCI]]
    if len(d["attive"]) > MAX_VOCI:
        fuori.append(f"E altre {len(d['attive']) - MAX_VOCI}: arturo orsa --json.")
    if d["attive"]:
        fuori.append("Per togliere una: arturo scoperta annulla e il suo nome.")
    if d["accettate"]:
        fuori.append(f"Accettate, da costruire: {len(d['accettate'])}.")
    if d["senza_risposta"]:
        fuori.append(f"Proposte che aspettano una risposta: {len(d['senza_risposta'])} (arturo scoperta stato).")
    return fuori or ["Nessuna. Arturo te ne propone una quando vede un lavoro che si ripete."]


def righe_todo(d: dict) -> list:
    if d["fonte"]:
        return [f"Stanno nel tuo strumento ({d['fonte']}): arturo todo."]
    if not d["aperti"]:
        return ["Nessuno aperto."]
    parole = (("tu", "da fare tu"), ("decidi", "da decidere tu"), ("io", "di Claude"), ("fermo", "fermi"))
    conti = ", ".join(f"{d['gruppi'][g]} {p}" for g, p in parole if d["gruppi"].get(g))
    return [f"{quanti(d['aperti'], 'aperto', 'aperti')}: {conti}. Per vederli: arturo todo."]


GRUPPI = (("regole", "LE TUE REGOLE", righe_regole), ("voce", "LA TUA VOCE", righe_voce),
          ("aggiunte", "LE TUE AGGIUNTE", righe_aggiunte), ("skill", "LE TUE SKILL", righe_skill),
          ("memoria", "COSA RICORDO", righe_memoria), ("correzioni", "LE TUE CORREZIONI", righe_correzioni),
          ("automazioni", "LE TUE AUTOMAZIONI", righe_automazioni), ("todo", "I TUOI TODO", righe_todo))


def a_fila(riga: str) -> str:
    """Una riga della pagina, a capo fra due parole: un percorso non si spezza."""
    return textwrap.fill(riga, LARGHEZZA, initial_indent="  ", subsequent_indent="  ",
                         break_long_words=False, break_on_hyphens=False)


def pagina(dati: dict) -> str:
    fuori = [f"La tua Orsa, in {dati['orsa']}. È tua: gli aggiornamenti di Arturo non la toccano."]
    for chiave, nome, righe in GRUPPI:
        d = dati[chiave]
        corpo = [f"Non riesco a leggere questa parte: {d['errore']}"] if "errore" in d else righe(d)
        if corpo:
            fuori += ["", titolo(nome)] + [a_fila(r) for r in corpo]
    return "\n".join(fuori)


def main(argv: list) -> int:
    if argv and argv[0] in ("-h", "--help", "aiuto", "help"):
        print(__doc__.split("\n\n")[2])
        return 0
    if any(a != "--json" for a in argv):
        print("uso: arturo orsa [--json]", file=sys.stderr)
        return 2
    dati = raccogli()
    print(json.dumps(dati, ensure_ascii=False, indent=1) if argv else pagina(dati))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
