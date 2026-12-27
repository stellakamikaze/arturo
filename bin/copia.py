#!/usr/bin/env python3
"""arturo copia: una copia privata su GitHub di memoria, todo e handoff, per chi ha Arturo come plugin (#6982).

Uso: arturo copia [--json]                             se la copia è accesa, dove va e quando è partita l'ultima volta
     arturo copia mostra [--nome NOME] [--json]        cosa uscirebbe dal computer e il codice per accendere; non scrive
     arturo copia accendi --visto CODICE [--nome NOME] crea il repository privato e fa il primo invio
     arturo copia spegni                               da qui non parte più niente; il repository resta su GitHub

Il codice lo stampa `mostra` e vale per quelle cartelle e quel nome: senza, `accendi` rifiuta. Serve a non mandare fuori
dati personali prima che la persona abbia visto l'elenco. La guida per la sessione è shared/copia-github.md.

L'ordine di `accendi`: prima il salvataggio sul computer, con la guardia dei segreti, poi il repository, poi il controllo
che sia privato, poi l'invio. Così una chiave in una nota ferma tutto quando su GitHub non c'è ancora niente. Il motore è
bin/sync_transito.py, che rifà questi controlli a ogni /fine. Il nome senza valore è "arturo-copia".

Exit: 0 fatto · 2 uso sbagliato o rifiuto, niente è uscito · 3 GitHub non risponde o rifiuta · 7 una chiave nei file.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

QUI = Path(os.path.realpath(__file__)).parent
sys.path.insert(0, str(QUI))
import sync_transito as sy  # noqa: E402

VERSIONE = 1
NOME = "arturo-copia"
RE_NOME = re.compile(r"(?!\.{1,2}$)[A-Za-z0-9._-]{1,100}")
RE_URL = re.compile(r"https://github\.com/([A-Za-z0-9-]+)/([A-Za-z0-9._-]+?)(?:\.git)?")
PAROLE = {"data/handoffs": "i riepiloghi dei lavori, coi materiali salvati accanto", "data/memory": "la memoria",
          "data/progetti/stati.json": "lo stato dei progetti", "data/todo": "le cose da fare"}
FUORI = ["le conversazioni con Claude", "le chiavi e gli accessi", "le cache", "le impostazioni"]
USO = __doc__.split("\n\n")[1]


class Rifiuto(Exception):
    def __init__(self, testo: str, codice: int = 2):
        super().__init__(testo)
        self.codice = codice


def gh(*a: str, timeout: int = 60):
    """gh passa da bash, come nel motore: su Windows è il bash di Git."""
    return sy.run([sy.BASH_VERO, "-c", 'gh "$@"', "gh", *a], timeout)


def stato_gh() -> str:
    """pronto, manca (il programma non c'è) o fuori (nessun accesso, o GitHub non risponde)."""
    rc = gh("auth", "status", "--hostname", "github.com", timeout=30)[0]
    return "pronto" if rc == 0 else "manca" if rc == 127 else "fuori"


def indirizzo() -> str:
    return sy.git("config", "--get", "remote.origin.url")[1].strip() if (sy.SYNC / "HEAD").exists() else ""


def nome_di(url: str) -> str:
    m = RE_URL.fullmatch(url)
    return m.group(2) if m else ""


def accesa() -> bool:
    return sy.senza_repository() and bool(indirizzo()) and not sy.spenta().exists()


def codice_visto(nome: str) -> str:
    return hashlib.sha256(json.dumps([nome, sy.percorsi()]).encode("utf-8")).hexdigest()[:8]


def leggi() -> dict:
    eta = sy.secondi_dall_ultimo_push()
    blocco = sy.SYNC / "bloccato-dal"
    righe = blocco.read_text(encoding="utf-8").splitlines() if blocco.is_file() else []
    return {"versione": VERSIONE, "possibile": sy.senza_repository(), "accesa": accesa(), "repository": indirizzo(),
            "ultimo": None if eta > 1e8 else time.strftime("%Y-%m-%d %H:%M", time.localtime(time.time() - eta)),
            "ferma": righe[1] if len(righe) > 1 else ""}


def stato(come_json: bool) -> int:
    d = leggi()
    if come_json:
        print(json.dumps(d, ensure_ascii=False))
    elif not d["possibile"]:
        print("Copia privata: non serve, la tua cartella di Claude è già un repository (/setup, FASE 7)")
    elif not d["accesa"]:
        print("Copia privata: spenta. Memoria, todo e handoff stanno solo su questo computer")
    else:
        print(f"Copia privata: accesa, in {d['repository']} · ultimo invio: {d['ultimo'] or 'mai'}"
              + (f" · FERMA: {d['ferma']}" if d["ferma"] else ""))
    return 0


def controlla_casa() -> None:
    if not sy.senza_repository():
        raise Rifiuto("la tua cartella di Claude è già un repository: la copia la fa quello (/setup, FASE 7)")


def nome_valido(nome: str) -> str:
    if not RE_NOME.fullmatch(nome):
        raise Rifiuto("il nome del repository può avere solo lettere senza accenti, cifre, punti e trattini")
    return nome


def misura(byte: int) -> str:
    return f"{byte / 1048576:.1f} MB".replace(".", ",") if byte >= 104858 else f"{max(1, round(byte / 1024))} KB"


def mostra(nome: str, come_json: bool) -> int:
    controlla_casa()
    tutti = sy.file_su_disco()
    grossi = [x for x in tutti if sy.grosso(x)]
    cartelle = []
    for p in sy.percorsi():
        miei = [x for x in tutti if (x == p or x.startswith(p + "/")) and x not in grossi]
        cartelle.append({"path": p, "cosa": PAROLE.get(p, p), "file": len(miei),
                         "byte": sum((sy.CL / x).stat().st_size for x in miei if (sy.CL / x).is_file())})
    d = {"versione": VERSIONE, "nome": nome, "cartelle": cartelle, "fuori": FUORI, "grossi": grossi,
         "gh": stato_gh(), "visto": codice_visto(nome)}
    if come_json:
        print(json.dumps(d, ensure_ascii=False))
        return 0
    print(f"Repository privato su GitHub: {nome}\nEscono dal computer, adesso e a ogni /fine:")
    for c in cartelle:
        print(f"  ~/.claude/{c['path']}: {c['cosa']} ({c['file']} file, {misura(c['byte'])})")
    print("Restano qui: " + ", ".join(FUORI) + ".")
    if grossi:
        print("Restano qui anche questi file, oltre i 95 MB: " + ", ".join(grossi))
    print({"pronto": "GitHub: accesso pronto.", "manca": "GitHub: manca il programma gh.",
           "fuori": "GitHub: serve l'accesso (gh auth login)."}[d["gh"]])
    print(f"Col sì della persona: arturo copia accendi --nome {nome} --visto {d['visto']}")
    return 0


def crea(nome: str) -> str:
    """Il repository nuovo, controllato: privato e vuoto. Torna l'indirizzo."""
    if gh("repo", "view", nome, "--json", "name")[0] == 0:
        raise Rifiuto(f"su GitHub hai già un repository {nome}: non lo tocco. Scegli un altro nome con --nome")
    rc, out, err = gh("repo", "create", nome, "--private", "--description", "Copia privata di Arturo", timeout=90)
    url = next((r.strip() for r in out.splitlines() if RE_URL.fullmatch(r.strip())), "")
    if rc != 0 or not url:
        raise Rifiuto(f"GitHub non ha creato il repository: {sy.ultima(err, out)}", 3)
    vis = sy.visibilita(url)
    if vis != "PRIVATE":
        raise Rifiuto(f"il repository {url} non risulta privato ({vis or 'GitHub non risponde'}): non mando niente. "
                      "Guardalo su GitHub, e cancellalo se non ti serve", 3)
    return url


def accendi(nome: str, nome_dato: bool, visto: str) -> int:
    controlla_casa()
    prima = indirizzo()
    if prima and not nome_dato:
        nome = nome_di(prima) or nome
    if visto != codice_visto(nome):
        raise Rifiuto("manca il codice di `arturo copia mostra` per questo nome: mostra l'elenco alla persona, e lancia "
                      "questo comando solo dopo il suo sì")
    if prima and nome_di(prima) != nome:
        raise Rifiuto(f"c'è già una copia in {prima}: riaccendi quella, senza --nome")
    come = stato_gh()
    if come != "pronto":
        raise Rifiuto("manca il programma gh di GitHub" if come == "manca" else
                      "GitHub non risponde, o manca l'accesso: gh auth login", 3)
    nuova = not (sy.SYNC / "HEAD").exists()
    sy.prepara()
    if nuova or not prima:
        sy.spenta().write_text("la copia non è ancora accesa\n", encoding="utf-8")
    lucchetto = sy.aspetta_lucchetto()
    if lucchetto is None:
        raise Rifiuto("un altro salvataggio è in corso: riprova fra un minuto")
    esiti: list = []
    try:
        rc = sy.commit(sy.guardia_segreti(), esiti)
    finally:
        sy.lascia_lucchetto(lucchetto)
    if rc:
        print("Copia non accesa, niente è uscito dal computer." + (" " + " · ".join(esiti) if esiti else ""))
        return 7 if rc == 7 else 2
    if not prima:
        url = crea(nome)
        # Le credenziali sono quelle di gh, e solo per questa cartella: la config generale di git non cambia.
        sy.git("config", "--add", "credential.https://github.com.helper", "")
        sy.git("config", "--add", "credential.https://github.com.helper", "!gh auth git-credential")
        if sy.git("remote", "add", "origin", url)[0] != 0 or indirizzo() != url:
            raise Rifiuto(f"l'indirizzo {url} non si salva in {sy.SYNC}")
    sy.spenta().unlink(missing_ok=True)
    rc = sy.giro(subito=True)
    url = indirizzo()
    qui = sy.git("rev-parse", "HEAD")[1].strip()
    la = sy.git("ls-remote", "origin", f"refs/heads/{sy.RAMO}", timeout=60)[1].split()
    if rc or not qui or la[:1] != [qui]:
        print(f"Il repository {url} c'è, ma il primo invio non è riuscito. Riprova da solo al prossimo /fine.")
        return 3
    n = len([x for x in sy.git("ls-tree", "-r", "-z", "--name-only", "HEAD")[1].split("\0") if x])
    print(f"Copia privata accesa: {url}, {n} file arrivati e riletti da GitHub. Parte da sola a ogni /fine.")
    return 0


def spegni() -> int:
    if not accesa():
        print("La copia privata è già spenta.")
        return 0
    sy.spenta().write_text("spenta dalla persona\n", encoding="utf-8")
    (sy.SYNC / "bloccato-dal").unlink(missing_ok=True)
    print(f"Copia privata spenta: da qui non parte più niente. Quello già inviato resta in {indirizzo()}: "
          "per toglierlo, cancella il repository su GitHub.")
    return 0


def main(argv: list) -> int:
    come_json, valori, liberi, i = False, {}, [], 0
    while i < len(argv):
        a = argv[i]
        if a == "--json":
            come_json = True
        elif a in ("--nome", "--visto"):
            i += 1
            if i >= len(argv):
                print(f"Errore: manca il valore di {a}\n\n{USO}", file=sys.stderr)
                return 2
            valori[a] = argv[i]
        else:
            liberi.append(a)
        i += 1
    cosa = liberi[0] if liberi else ""
    if len(liberi) > 1 or cosa not in ("", "mostra", "accendi", "spegni"):
        print(USO, file=sys.stderr)
        return 0 if cosa in ("-h", "--help") else 2
    try:
        nome = nome_valido(valori.get("--nome", NOME))
        if cosa == "mostra":
            return mostra(nome if "--nome" in valori else nome_di(indirizzo()) or nome, come_json)
        if cosa == "accendi":
            return accendi(nome, "--nome" in valori, valori.get("--visto", ""))
        return spegni() if cosa == "spegni" else stato(come_json)
    except Rifiuto as e:
        print(f"Errore: {e}", file=sys.stderr)
        return e.codice
    except (OSError, RuntimeError) as e:
        print(f"Errore: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
