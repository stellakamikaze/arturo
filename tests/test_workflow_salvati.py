#!/usr/bin/env python3
"""Banco dei workflow salvati e dei loro blocchi comuni (19/12/2026, #7682), col motore finto tests/workflow_finto.mjs.

WS01 i blocchi comuni dentro i workflow sono uguali a shared/workflow/comuni.js; i vincoli sono quattro, ognuno sotto
     le 15 righe; i workflow stanno al primo livello di workflows/ col nome nel campo meta.
WS02 revisione-aree legge args anche come stringa; senza radice o aree, con due chiavi uguali, vincoli sbagliati o una
     chiave sconosciuta, anche dentro una voce di aree o in agenti, si ferma prima di lanciare agenti.
WS03 revisione-aree, uno scettico per area: i vincoli stanno in ogni prompt, scettico e critico compresi; gli id li dà
     il workflow; un verdetto che manca vale non-verificato, mai smentito; i doppioni si tolgono; l'uscita ha la forma
     arturo-rilievi/1.
WS04 sotto la soglia un rilievo non va allo scettico e resta non-verificato.
WS05 il tetto: troppo basso ferma il lancio; a lotti taglia un poco a ogni area, mai un'area intera, e lo dice.
WS06 un revisore, uno scettico o il critico che cade si vede nella copertura e non ferma gli altri.
WS07 correzione-rilievi rifiuta un referto di forma diversa, un id sconosciuto o in due gruppi, due gruppi sullo stesso
     file, una cartella dentro Documenti, una chiave sconosciuta, anche dentro un gruppo: sempre prima di lanciare agenti.
WS08 i due workflow in fila: ogni rilievo di un gruppo esce con un esito; fatto senza commit e nessun esito diventano
     bloccato; un verdetto smentito non arriva al correttore; il revisore legge solo i fatti; la PR non si unisce.
     Col clone ogni comando porta la sua cartella, le prove hanno il percorso dalla radice della copia, e un revisore
     o un correttore che cade o getta un errore non fa sparire commit, percorso ed esiti.
WS09 con isolamento worktree ogni correttore ha la sua copia, il revisore legge i commit senza -C, e la chiusura
     elenca e sblocca le copie: è fatta solo se ogni ramo corretto ha la sua copia, sbloccata.
WS10 il pacchetto del plugin porta workflows/ e shared/: senza, i due nomi non arrivano a chi usa Arturo.
WS11 uno scettico o il critico che getta un errore vale come caduto: i rilievi restano non-verificato, l'area non passa
     per non letta, la run arriva in fondo e il messaggio dell'errore sta nel registro. Vale anche per lo scheletro.
WS12 fra due doppioni resta il verdetto più forte (confermato, parziale, incerto, gia-chiuso, smentito, non-verificato),
     poi il più grave, poi il primo; il rilievo tolto resta quasi intero in copertura.doppioni e lo scarto sta nel
     registro; il critico passa dallo stesso controllo e legge i rilievi smentiti e già chiusi, per non riportarli.

WS13 un taglio tiene i rilievi più gravi, non i primi scritti, e dice cosa esce nel registro e in copertura.tagliati;
     senza taglio l'elenco resta com'è; il critico caduto ha la sua riga nel registro.

--allinea riscrive i blocchi comuni dentro i workflow da shared/workflow/comuni.js.
--avvelena rompe una regola alla volta su una copia: ogni veleno deve far rosso il suo caso.
--solo WS05 lancia un caso solo. --baseline-ref è la controprova del gate: sulla base ogni caso è rosso.
"""
from __future__ import annotations

import argparse
import ast
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Optional

COMUNI = "shared/workflow/comuni.js"
REVISIONE = "workflows/revisione-aree.workflow.js"
CORREZIONE = "workflows/correzione-rilievi.workflow.js"
SCHELETRO = "shared/workflow/scheletro.workflow.js"
MOTORE = "tests/workflow_finto.mjs"
IMPACCHETTA = "bin/impacchetta.py"
CON_COMUNI = (REVISIONE, CORREZIONE, SCHELETRO)
APRE, CHIUDE = "// >>> comuni\n", "// <<< comuni\n"


def blocco(testo: str) -> str:
    return testo[testo.index(APRE) + len(APRE):testo.index(CHIUDE)]


def allinea(repo: Path) -> int:
    comuni = (repo / COMUNI).read_text(encoding="utf-8")
    for f in CON_COMUNI:
        if (repo / f).is_file():
            testo = (repo / f).read_text(encoding="utf-8")
            (repo / f).write_text(testo[:testo.index(APRE) + len(APRE)] + comuni + testo[testo.index(CHIUDE):], encoding="utf-8")
            print("allineato", f)
    return 0


def motore(repo: Path, *argomenti: str) -> dict:
    node = shutil.which("node")
    assert node, "node non trovato: il banco dei workflow lo usa come motore finto"
    esito = subprocess.run([node, str(repo / MOTORE), *argomenti], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert esito.returncode == 0 and esito.stdout, f"il motore finto non parte: {esito.stderr[-400:]}"
    letto = json.loads(esito.stdout)
    assert "errore_motore" not in letto, letto.get("errore_motore")
    return letto


def gira(repo: Path, script: str, args: object, risposte: Optional[List[dict]] = None) -> dict:
    with tempfile.TemporaryDirectory(prefix="arturo-ws-") as tmp:
        scenario = Path(tmp) / "scenario.json"
        scenario.write_text(json.dumps({"args": args, "risposte": risposte or []}), encoding="utf-8")
        return motore(repo, str(repo / script), str(scenario))


def rilievo(gravita: str, file: str, riga: int = 1) -> dict:
    return {"id": "x", "gravita": gravita, "titolo": f"titolo {file}:{riga}", "prova": {"file": file, "riga": riga, "citazione": "c"},
            "proposta": "p"}


DUE_AREE = [{"chiave": "a", "prompt": "guardie", "percorsi": ["hooks"]}, {"chiave": "b", "prompt": "script"}]
BASE = {"radice": "/r", "aree": DUE_AREE, "commit": "abc1234", "data": "2026-12-19"}
REV_A = {"rilievi": [rilievo("alta", "/r/a.py", 1), rilievo("media", "/r/a.py", 2), rilievo("bassa", "/r/a.py", 3)]}
REV_B = {"rilievi": [rilievo("alta", "/r/a.py", 1), rilievo("media", "/r/b.py", 5)]}   # il primo è un doppione di a-1
CRITICO = {"rilievi": [rilievo("media", "/r/c.py", 9)]}


def risposte_area(scettico_a: object = None, scettico_b: object = None, critico: object = CRITICO) -> List[dict]:
    return [{"etichetta": "^rev:a$", "risposta": REV_A}, {"etichetta": "^rev:b$", "risposta": REV_B},
            {"etichetta": "^ver:a$", "risposta": scettico_a or {"scettico": {"per_id": {"a-2": "smentito"}, "salta": ["a-3"]}}},
            {"etichetta": "^ver:b$", "risposta": scettico_b or {"scettico": {"predefinito": "parziale"}}},
            {"etichetta": "^critico$", "risposta": critico}]


def ws01(repo: Path) -> None:
    comuni = (repo / COMUNI).read_text(encoding="utf-8")
    for f in CON_COMUNI:
        assert blocco((repo / f).read_text(encoding="utf-8")) == comuni, f"WS01 {f}: il blocco comuni non è uguale a {COMUNI} (--allinea)"
    letti = motore(repo, "--comuni", str(repo / COMUNI))
    assert letti["nomi"] == ["sola-lettura", "sola-lettura-rete", "ricerca-web", "correzione"], f"WS01 vincoli: {letti['nomi']}"
    lunghi = {n: r for n, r in letti["righe"].items() if r > 15}
    assert not lunghi, f"WS01 vincoli oltre le 15 righe: {lunghi}"
    for nome, atteso in (("sola-lettura", "Niente rete"), ("sola-lettura-rete", "Rete solo per leggere"), ("ricerca-web", "Niente browser"),
                         ("correzione", "La PR non si unisce")):
        assert atteso in letti["testo"][nome] and "Non lanciare altri agenti" in letti["testo"][nome], f"WS01 {nome} senza {atteso!r}"
    assert letti["gravita"] == ["alta", "media", "bassa"] and len(letti["verdetti"]) == 5, "WS01 gravità o verdetti cambiati"
    # Un tipo di agente senza Bash ha Grep e Glob, uno con Bash no: la riga sulla ricerca non manda tutti al Bash (#7689).
    for nome in ("sola-lettura", "sola-lettura-rete", "correzione"):
        assert "Grep e Glob se li hai" in letti["testo"][nome] and "possono mancare" not in letti["testo"][nome], \
            f"WS01 {nome}: la riga sulla ricerca manda al Bash anche un agente che non ce l'ha"
    salvati = sorted(p.name for p in (repo / "workflows").iterdir())
    assert salvati == ["correzione-rilievi.workflow.js", "revisione-aree.workflow.js"], f"WS01 workflows/: {salvati}"
    for f in (REVISIONE, CORREZIONE):
        nome = gira(repo, f, None)["meta"]["name"]
        assert nome == Path(f).name[:-len(".workflow.js")], f"WS01 {f}: meta.name è {nome}"


def ws02(repo: Path) -> None:
    oggetto = gira(repo, REVISIONE, BASE, risposte_area())
    stringa = gira(repo, REVISIONE, json.dumps(BASE), risposte_area())
    assert not oggetto["errore"] and oggetto["risultato"] == stringa["risultato"], f"WS02 args come stringa: {stringa['errore']}"
    for args, atteso in ((None, "args richiesto"), ({"aree": DUE_AREE}, "manca radice"), ({"radice": "/r", "aree": []}, "manca aree"),
                         (dict(BASE, aree=DUE_AREE + [DUE_AREE[0]]), "stessa chiave"), (dict(BASE, vincoli="boh"), "non esiste"),
                         (dict(BASE, vincoli="correzione"), "sono di correzione-rilievi"), ("{rotto", "non è JSON"),
                         (dict(BASE, critica=False), "chiave sconosciuta critica"),
                         (dict(BASE, aree=[dict(DUE_AREE[0], percorsi="hooks"), DUE_AREE[1]]), "args.aree[0].percorsi: una lista di testi"),
                         (dict(BASE, vincoli_in_piu="abc"), "vincoli_in_piu: una lista"), (dict(BASE, digest="/file"), "args.digest: una lista di testi"),
                         (dict(BASE, tetto=0), "args.tetto: un numero intero da 1 in su"),
                         (dict(BASE, massimo_rilievi="x"), "args.massimo_rilievi: un numero intero da 1 in su"),
                         (dict(BASE, aree=[DUE_AREE[0], {"chiave": "critico", "prompt": "p"}]), "riservata al critico"),
                         (dict(BASE, aree=[DUE_AREE[0], dict(DUE_AREE[1], percorso=["bin"])]),
                          "args.aree[1]: chiave sconosciuta percorso. Le chiavi sono chiave, prompt, percorsi"),
                         (dict(BASE, agenti={"revisori": "arturo:bug-finder"}), "args.agenti: chiave sconosciuta revisori"),
                         (dict(BASE, agenti="arturo:bug-finder"), "args.agenti: un oggetto con revisore, scettico, critico")):
        letto = gira(repo, REVISIONE, args, risposte_area())
        assert atteso in letto["errore"] and not letto["chiamate"], f"WS02 {atteso!r}: {letto['errore']!r}, {len(letto['chiamate'])} agenti"


def ws03(repo: Path) -> None:
    letto = gira(repo, REVISIONE, BASE, risposte_area())
    assert not letto["errore"], f"WS03 {letto['errore']}"
    esito, chiamate = letto["risultato"], letto["chiamate"]
    assert [c["label"] for c in chiamate][:2] == ["rev:a", "rev:b"] and {c["label"] for c in chiamate} == {"rev:a", "rev:b", "ver:a", "ver:b", "critico"}, \
        f"WS03 agenti: {[c['label'] for c in chiamate]}"
    regole = motore(repo, "--comuni", str(repo / COMUNI))["testo"]["sola-lettura"]
    senza = [c["label"] for c in chiamate if regole not in c["prompt"] or not c["schema"]]
    assert not senza, f"WS03 prompt senza i vincoli o senza schema: {senza}"
    scettico = next(c for c in chiamate if c["label"] == "ver:a")
    assert "prova a SMENTIRLO" in scettico["prompt"] and '"id": "a-1"' in scettico["prompt"], "WS03 lo scettico non riceve il suo prompt o gli id"
    fuori = {c["phase"] for c in chiamate} - {f["title"] for f in letto["meta"]["phases"]}
    assert not fuori, f"WS03 fasi fuori da meta: {fuori}"
    per_id = {r["id"]: r for r in esito["rilievi"]}
    assert esito["forma"] == "arturo-rilievi/1" and esito["commit"] == "abc1234" and esito["vincoli"] == "sola-lettura", f"WS03 testata: {esito}"
    assert sorted(per_id) == ["a-1", "a-2", "a-3", "b-2", "critico-1"], f"WS03 id: {sorted(per_id)}"
    assert per_id["a-1"]["verdetto"] == "confermato" and per_id["a-2"]["verdetto"] == "smentito" and per_id["b-2"]["verdetto"] == "parziale", \
        f"WS03 verdetti: { {k: v['verdetto'] for k, v in per_id.items()} }"
    assert per_id["a-3"]["verdetto"] == "non-verificato", f"WS03 un verdetto che manca vale {per_id['a-3']['verdetto']}"
    assert per_id["critico-1"]["verdetto"] == "non-verificato" and per_id["critico-1"]["area"] == "critico", "WS03 il rilievo del critico"
    assert esito["copertura"]["doppioni"] == [{"id": "b-1", "uguale_a": "a-1", "area": "b", "gravita": "alta", "titolo": "titolo /r/a.py:1",
                                               "verdetto": "parziale", "motivo": "finto: b-1"}], f"WS03 doppioni: {esito['copertura']['doppioni']}"
    assert esito["conteggi"] == {"confermato": 1, "smentito": 1, "non-verificato": 2, "parziale": 1}, f"WS03 conteggi: {esito['conteggi']}"
    tipi = gira(repo, REVISIONE, dict(BASE, modello="opus", agenti={"revisore": "arturo:bug-finder"}, prove="/p"), risposte_area())["chiamate"]
    assert all(c["model"] == "opus" for c in tipi) and [c["agentType"] for c in tipi if c["label"].startswith("rev:")] == ["arturo:bug-finder"] * 2 \
        and all("Fa eccezione la cartella delle prove, /p" in c["prompt"] for c in tipi), "WS03 modello, tipo di agente o cartella delle prove"


def ws04(repo: Path) -> None:
    solo_basse = {"rilievi": [rilievo("bassa", "/r/b.py", 7)]}
    letto = gira(repo, REVISIONE, dict(BASE, soglia="media", critico=False),
                 [{"etichetta": "^rev:a$", "risposta": REV_A}, {"etichetta": "^rev:b$", "risposta": solo_basse},
                  {"etichetta": "^ver:", "risposta": {"scettico": {}}}])
    assert not letto["errore"], f"WS04 {letto['errore']}"
    assert [c["label"] for c in letto["chiamate"] if c["label"].startswith("ver:")] == ["ver:a"], "WS04 uno scettico per un'area sotto la soglia"
    assert '"id": "a-3"' not in next(c for c in letto["chiamate"] if c["label"] == "ver:a")["prompt"], "WS04 un rilievo sotto la soglia va allo scettico"
    per_id = {r["id"]: r for r in letto["risultato"]["rilievi"]}
    assert per_id["a-3"]["motivo"] == per_id["b-1"]["motivo"] == "sotto la soglia" and per_id["a-3"]["verdetto"] == "non-verificato" \
        and letto["risultato"]["copertura"]["sotto_soglia"] == 2 and per_id["a-2"]["verdetto"] == "confermato", f"WS04 {per_id}"


def ws05(repo: Path) -> None:
    stretto = gira(repo, REVISIONE, dict(BASE, tetto=4), risposte_area())
    assert "tetto 4" in stretto["errore"] and not stretto["chiamate"], f"WS05 tetto per area: {stretto['errore']!r}"
    tre = [{"chiave": k, "prompt": "p"} for k in ("a", "b", "c")]
    risposte = [{"etichetta": f"^rev:{k}$", "risposta": {"rilievi": [rilievo("media", f"/r/{k}.py", n) for n in range(12)]}} for k in "abc"]
    risposte += [{"etichetta": "^ver:", "risposta": {"scettico": {}}}, {"etichetta": "^critico$", "risposta": {"rilievi": []}}]
    letto = gira(repo, REVISIONE, {"radice": "/r", "aree": tre, "verifica": "lotti", "tetto": 6}, risposte)
    assert not letto["errore"], f"WS05 {letto['errore']}"
    lotti = [c for c in letto["chiamate"] if c["label"].startswith("ver:")]
    assert [c["label"] for c in lotti] == ["ver:lotto-1", "ver:lotto-2"] and all(c["prompt"].count('"id": ') == 10 for c in lotti), \
        f"WS05 lotti: {[c['label'] for c in lotti]}"
    verificati = {k: sum(1 for r in letto["risultato"]["rilievi"] if r["area"] == k and r["verdetto"] == "confermato") for k in "abc"}
    assert min(verificati.values()) >= 6 and sum(verificati.values()) == 20, f"WS05 il tetto taglia un'area intera: {verificati}"
    assert letto["risultato"]["copertura"]["oltre_il_tetto"] == 16 and any("16 rilievi restano senza scettico" in r for r in letto["registro"]), \
        f"WS05 il taglio non è detto: {letto['registro']}"


def ws06(repo: Path) -> None:
    letto = gira(repo, REVISIONE, BASE, [{"etichetta": "^rev:a$", "risposta": REV_A}, {"etichetta": "^rev:b$", "risposta": None},
                                         {"etichetta": "^ver:a$", "risposta": None}, {"etichetta": "^critico$", "risposta": None}])
    assert not letto["errore"], f"WS06 {letto['errore']}"
    copertura = letto["risultato"]["copertura"]
    assert copertura["cadute"] == ["b"] and copertura["non_verificate"] == ["a"] and copertura["critico_caduto"] is True, f"WS06 copertura: {copertura}"
    assert {r["verdetto"] for r in letto["risultato"]["rilievi"]} == {"non-verificato"} and len(letto["risultato"]["rilievi"]) == 3 \
        and letto["risultato"]["rilievi"][0]["motivo"] == "lo scettico è caduto", f"WS06 rilievi: {letto['risultato']['rilievi']}"
    a_lotti = gira(repo, REVISIONE, dict(BASE, verifica="lotti"), [{"etichetta": "^rev:a$", "risposta": REV_A}, {"etichetta": "^rev:b$", "risposta": None},
                                                                  {"etichetta": "^ver:", "risposta": {"scettico": {}}}, {"etichetta": "^critico$", "risposta": CRITICO}])
    assert a_lotti["risultato"]["copertura"]["cadute"] == ["b"] and len(a_lotti["risultato"]["rilievi"]) == 4, f"WS06 a lotti: {a_lotti['errore']}"


def referto(repo: Path) -> dict:
    return gira(repo, REVISIONE, BASE, risposte_area())["risultato"]


def ws07(repo: Path) -> None:
    buono = referto(repo)
    gruppi = [{"chiave": "uno", "rilievi": ["a-1"], "file": ["hooks/a.py"]}, {"chiave": "due", "rilievi": ["b-2"], "file": ["bin"]}]
    base = {"referto": buono, "gruppi": gruppi, "repo": "/repo", "base": "dev", "cartella": "/tmp/cloni"}
    casi = (
        (dict(base, referto={"findings": []}), "referto di forma diversa"),
        (dict(base, referto=dict(buono, forma="altro/1")), "referto di forma diversa"),
        (dict(base, gruppi=[dict(gruppi[0], rilievi=["zz-9"])]), "non è nel referto"),
        (dict(base, gruppi=[gruppi[0], dict(gruppi[1], rilievi=["a-1"])]), "sta in due gruppi"),
        (dict(base, gruppi=[gruppi[0], dict(gruppi[1], file=["hooks"])]), "toccano lo stesso file"),
        (dict(base, gruppi=[dict(gruppi[0], chiave="Uno Due")]), "solo minuscole"),
        (dict(base, cartella="/Users/x/Documents/cloni"), "perde l'accesso"),
        ({k: v for k, v in base.items() if k != "cartella"}, "args.cartella richiesta"),
        (dict(base, tetto=1), "tetto 1"),
        ({k: v for k, v in base.items() if k != "base"}, "manca base"),
        (dict(base, revisori=True), "chiave sconosciuta revisori"),
        (dict(base, gate_dove="agent"), "args.gate_dove"),
        (dict(base, verdetti="confermato"), "args.verdetti"),
        (dict(base, vincoli_in_piu="una riga sola"), "vincoli_in_piu: una lista"),
        (dict(base, gruppi=[gruppi[0], dict(gruppi[1], file=["/r/hooks/a.py"])]), "toccano lo stesso file"),
        (dict(base, gruppi=[gruppi[0], dict(gruppi[1], percorsi=["bin"])]), "args.gruppi[1]: chiave sconosciuta percorsi. Le chiavi sono chiave, rilievi, file"),
    )
    for args, atteso in casi:
        letto = gira(repo, CORREZIONE, args, [{"etichetta": ".", "risposta": {"correttore": {}}}])
        assert atteso in letto["errore"] and not letto["chiamate"], f"WS07 {atteso!r}: {letto['errore']!r}, {len(letto['chiamate'])} agenti"


def ws08(repo: Path) -> None:
    buono = referto(repo)   # a-1 confermato, a-2 smentito, a-3 non-verificato, b-2 parziale, critico-1 non-verificato
    buono["rilievi"].append(dict(rilievo("media", "/r/d.py"), id="d-1", area="d", verdetto="confermato", motivo="", proposta_corretta="stretta"))
    buono["rilievi"].append(dict(rilievo("media", "/r/e.py"), id="e-1", area="e", verdetto="confermato", motivo="", proposta_corretta=""))
    gruppi = [{"chiave": "uno", "rilievi": ["a-1", "a-2", "d-1", "e-1"], "file": ["hooks"]}, {"chiave": "due", "rilievi": ["b-2"], "file": ["bin/x.py"]}]
    args = {"referto": buono, "gruppi": gruppi, "repo": "/repo", "base": "dev", "cartella": "/tmp/cloni", "revisore": True, "pr": True,
            "gate": "bash gate.sh", "banco": "python3 t.py"}
    risposte = [{"etichetta": "^fix:uno$", "risposta": {"correttore": {"senza_commit": ["d-1"], "salta": ["e-1"], "percorso": "/tmp/cloni/uno"}}},
                {"etichetta": "^fix:due$", "risposta": None},
                {"etichetta": "^rev:uno$", "risposta": {"controllo": {"per_id": {"a-1": False}}}}]
    letto = gira(repo, CORREZIONE, args, risposte)
    assert not letto["errore"], f"WS08 {letto['errore']}"
    esito, chiamate = letto["risultato"], {c["label"]: c for c in letto["chiamate"]}
    assert sorted(chiamate) == ["fix:due", "fix:uno", "rev:uno"], f"WS08 agenti: {sorted(chiamate)}"
    correttore = chiamate["fix:uno"]["prompt"]
    regole = motore(repo, "--comuni", str(repo / COMUNI))["testo"]["correzione"]
    assert regole in correttore and "git -C /repo rev-parse --path-format=absolute --git-common-dir" in correttore \
        and "git clone --reference-if-able <la cartella" in correttore and "--dissociate --branch dev" in correttore \
        and "git -C /tmp/cloni/uno checkout -b correzione/uno" in correttore and "Non unirla" in correttore \
        and "Non lanciare il gate" in correttore and '"proposta": "stretta"' in correttore, "WS08 il prompt del correttore"
    assert "cd /tmp/cloni/uno && python3 t.py" in correttore and "git -C /tmp/cloni/uno push -u origin correzione/uno" in correttore \
        and "cd /tmp/cloni/uno && gh pr create --base dev --head correzione/uno --title" in correttore, "WS08 un comando senza la cartella del clone"
    assert '"file": "a.py"' in correttore and '"file": "/r/' not in correttore and "merge-base --is-ancestor abc1234 HEAD" in correttore, \
        "WS08 la prova non ha il percorso dalla radice della copia, o manca il controllo del commit rivisto"
    revisore = chiamate["rev:uno"]["prompt"]
    assert "git -C /tmp/cloni/uno show <commit>" in revisore and "funziona come prima" in revisore and '"file": "a.py"' in revisore \
        and '"file": "/r/' not in revisore and "Non aprirlo in /r" in revisore, "WS08 il prompt del revisore"
    assert '"id": "a-2"' not in correttore, "WS08 un rilievo smentito arriva al correttore"
    assert '"id": "a-1"' in chiamate["rev:uno"]["prompt"] and '"id": "d-1"' not in chiamate["rev:uno"]["prompt"], "WS08 il revisore non legge i soli fatti"
    per_id = {e["id"]: e for e in esito["esiti"]}
    assert sorted(per_id) == ["a-1", "a-2", "b-2", "d-1", "e-1"] and len(esito["esiti"]) == 5, f"WS08 un esito per rilievo: {sorted(per_id)}"
    assert per_id["a-1"]["esito"] == "fatto" and per_id["a-1"]["commit"] and per_id["a-1"]["revisore"] == "non-conferma", f"WS08 a-1: {per_id['a-1']}"
    assert per_id["a-2"]["esito"] == "saltato" and "smentito" in per_id["a-2"]["motivo"], f"WS08 a-2: {per_id['a-2']}"
    assert per_id["d-1"]["esito"] == "bloccato" and "senza commit" in per_id["d-1"]["motivo"], f"WS08 d-1: {per_id['d-1']}"
    assert per_id["e-1"]["esito"] == "bloccato" and per_id["e-1"]["motivo"] == "nessun esito dal correttore", f"WS08 e-1: {per_id['e-1']}"
    assert per_id["b-2"]["esito"] == "bloccato" and per_id["b-2"]["motivo"] == "il correttore è caduto", f"WS08 b-2: {per_id['b-2']}"
    assert esito["forma"] == "arturo-correzioni/1" and esito["conteggi"] == {"fatto": 1, "saltato": 1, "bloccato": 3} \
        and esito["fuori_dai_gruppi"] == ["a-3", "critico-1"], f"WS08 testata: {esito['conteggi']} {esito['fuori_dai_gruppi']}"
    assert esito["gruppi"][0]["da_lanciare"] == ["cd /tmp/cloni/uno && bash gate.sh"] and esito["chiusura"] == {"copie": [], "fatta": True, "da_sbloccare": []}, \
        f"WS08 gate nel main o chiusura: {esito['gruppi'][0]} {esito['chiusura']}"
    senza_pr = gira(repo, CORREZIONE, dict(args, pr=False, revisore=False, gate_dove="agente"), risposte)
    prompt = next(c for c in senza_pr["chiamate"] if c["label"] == "fix:uno")["prompt"]
    assert "Non mandare il ramo" in prompt and "gh pr create" not in prompt and "Lancia il gate: cd /tmp/cloni/uno && bash gate.sh" in prompt \
        and [c["label"] for c in senza_pr["chiamate"]] == ["fix:uno", "fix:due"] and senza_pr["risultato"]["gruppi"][0]["da_lanciare"] == [], \
        "WS08 senza PR, senza revisore, col gate all'agente"
    # Il revisore che cade o getta un errore: il lavoro del correttore resta, e il rilievo dice che il controllo manca.
    for risposta, atteso in ((None, "il revisore è caduto"), ({"getta": "tetto di token"}, "ha gettato un errore: tetto di token")):
        senza = gira(repo, CORREZIONE, args, risposte[:2] + [{"etichetta": "^rev:uno$", "risposta": risposta}])
        a1 = next(e for e in senza["risultato"]["esiti"] if e["id"] == "a-1")
        assert a1["esito"] == "fatto" and a1["commit"] and a1["revisore"] == "caduto" and atteso in a1["motivo_revisore"], f"WS08 revisore {atteso}: {a1}"
        assert senza["risultato"]["gruppi"][0]["percorso"] == "/tmp/cloni/uno" and senza["risultato"]["gruppi"][0]["da_lanciare"] \
            and any("restano senza controllo" in r for r in senza["registro"]), f"WS08 revisore {atteso}: {senza['risultato']['gruppi'][0]} {senza['registro']}"
    getta = gira(repo, CORREZIONE, args, [{"etichetta": "^fix:uno$", "risposta": {"getta": "boom"}}] + risposte[1:])
    per_id = {e["id"]: e for e in getta["risultato"]["esiti"]}
    assert not getta["errore"] and [per_id[i]["esito"] for i in ("a-1", "d-1", "e-1", "a-2")] == ["bloccato"] * 3 + ["saltato"] \
        and per_id["a-1"]["motivo"] == "il correttore è caduto" and any("ha gettato un errore: boom" in r for r in getta["registro"]) \
        and getta["risultato"]["gruppi"][0]["da_lanciare"] == [], f"WS08 correttore che getta: {getta['errore']} {per_id}"


def ws09(repo: Path) -> None:
    buono = referto(repo)
    args = {"referto": buono, "gruppi": [{"chiave": "uno", "rilievi": ["a-1"], "file": ["hooks"]}], "repo": "/repo", "base": "dev", "isolamento": "worktree",
            "banco": "python3 t.py"}
    copie = {"copie": [{"percorso": "/repo/.claude/worktrees/x", "ramo": "correzione/uno", "sbloccata": True}]}
    letto = gira(repo, CORREZIONE, args, [{"etichetta": "^fix:", "risposta": {"correttore": {"ramo": "correzione/uno"}}}, {"etichetta": "^chiusura$", "risposta": copie}])
    assert not letto["errore"], f"WS09 {letto['errore']}"
    chiamate = {c["label"]: c for c in letto["chiamate"]}
    assert chiamate["fix:uno"]["isolation"] == "worktree" and "git clone" not in chiamate["fix:uno"]["prompt"] \
        and "meno di 60 secondi: python3 t.py" in chiamate["fix:uno"]["prompt"] and "git -C" not in chiamate["fix:uno"]["prompt"], \
        "WS09 il correttore senza la sua copia di lavoro, o con un comando che esce dalla copia"
    chiude = chiamate["chiusura"]["prompt"]
    assert "git worktree unlock <percorso>" in chiude and "correzione/uno" in chiude and not chiamate["chiusura"]["isolation"] \
        and "Fanno eccezione git worktree list e git worktree unlock" in chiude and "git worktree list --porcelain, senza -C" in chiude \
        and "git -C" not in chiude, "WS09 il prompt della chiusura"
    assert letto["risultato"]["chiusura"] == dict(copie, fatta=True, da_sbloccare=[]), f"WS09 chiusura: {letto['risultato']['chiusura']}"
    col_revisore = gira(repo, CORREZIONE, dict(args, revisore=True), [{"etichetta": "^fix:", "risposta": {"correttore": {"ramo": "correzione/uno"}}},
                                                                  {"etichetta": "^rev:", "risposta": {"controllo": {}}}, {"etichetta": "^chiusura$", "risposta": copie}])
    rilegge = next(c for c in col_revisore["chiamate"] if c["label"] == "rev:uno")["prompt"]
    assert "git show <commit>" in rilegge and "git -C" not in rilegge and col_revisore["risultato"]["esiti"][0]["revisore"] == "conferma", \
        "WS09 il revisore entra nella copia di un altro agente"
    bloccata = {"copie": [{"percorso": "/repo/.claude/worktrees/x", "ramo": "refs/heads/correzione/uno", "sbloccata": False}]}
    for risposta, atteso, riga in ((bloccata, ["/repo/.claude/worktrees/x"], "ancora bloccate"), ({"copie": []}, [], "nessuna copia di lavoro trovata")):
        resta = gira(repo, CORREZIONE, args, [{"etichetta": "^fix:", "risposta": {"correttore": {"ramo": "correzione/uno"}}}, {"etichetta": "^chiusura$", "risposta": risposta}])
        assert resta["risultato"]["chiusura"]["fatta"] is False and resta["risultato"]["chiusura"]["da_sbloccare"] == atteso \
            and any(riga in r for r in resta["registro"]), f"WS09 chiusura data per fatta: {resta['risultato']['chiusura']} {resta['registro']}"
    caduta = gira(repo, CORREZIONE, args, [{"etichetta": "^fix:", "risposta": {"correttore": {}}}, {"etichetta": "^chiusura$", "risposta": None}])
    assert caduta["risultato"]["chiusura"] == {"copie": [], "fatta": False, "da_sbloccare": []} and any("restano bloccate" in r for r in caduta["registro"]), \
        f"WS09 chiusura caduta: {caduta['risultato']['chiusura']}"


def ws10(repo: Path) -> None:
    albero = ast.parse((repo / IMPACCHETTA).read_text(encoding="utf-8"))
    cartelle = next((ast.literal_eval(n.value) for n in albero.body if isinstance(n, ast.Assign)
                     and any(getattr(t, "id", "") == "CARTELLE" for t in n.targets)), [])
    assert "workflows" in cartelle and "shared" in cartelle, f"WS10 CARTELLE di {IMPACCHETTA} senza workflows o shared: {cartelle}"


def ws11(repo: Path) -> None:
    # Nel motore vero un agente getta un errore quando il tetto di token è finito: qui è la risposta {"getta": "testo"}.
    getta = {"getta": "tetto di token"}
    letto = gira(repo, REVISIONE, BASE, [{"etichetta": "^rev:a$", "risposta": REV_A}, {"etichetta": "^rev:b$", "risposta": {"rilievi": [rilievo("media", "/r/b.py", 5)]}},
                                         {"etichetta": "^ver:a$", "risposta": getta}, {"etichetta": "^ver:b$", "risposta": {"scettico": {}}},
                                         {"etichetta": "^critico$", "risposta": {"getta": "critico rotto"}}])
    assert not letto["errore"], f"WS11 il critico che getta un errore ferma la run: {letto['errore']}"
    copertura, per_id = letto["risultato"]["copertura"], {r["id"]: r for r in letto["risultato"]["rilievi"]}
    assert copertura["cadute"] == [] and copertura["non_verificate"] == ["a"] and copertura["critico_caduto"] is True, f"WS11 copertura: {copertura}"
    assert sorted(per_id) == ["a-1", "a-2", "a-3", "b-1"] and per_id["b-1"]["verdetto"] == "confermato" \
        and all(per_id[i]["verdetto"] == "non-verificato" and per_id[i]["motivo"] == "lo scettico è caduto" for i in ("a-1", "a-2", "a-3")), \
        f"WS11 lo scettico di un'area che getta un errore: {per_id}"
    assert any("ver:a ha gettato un errore: tetto di token" in r for r in letto["registro"]) \
        and any("il critico ha gettato un errore: critico rotto" in r for r in letto["registro"]), f"WS11 l'errore non sta nel registro: {letto['registro']}"
    # A lotti: 12 rilievi fanno due lotti, e il primo resta senza scettico. Caduto o con un errore, i suoi 10 rilievi restano.
    sei = {k: {"rilievi": [rilievo("media", f"/r/{k}.py", n) for n in range(6)]} for k in "ab"}
    for risposta in (getta, None):
        a_lotti = gira(repo, REVISIONE, dict(BASE, verifica="lotti"), [
            {"etichetta": "^rev:a$", "risposta": sei["a"]}, {"etichetta": "^rev:b$", "risposta": sei["b"]},
            {"etichetta": "^ver:lotto-1$", "risposta": risposta}, {"etichetta": "^ver:lotto-2$", "risposta": {"scettico": {}}},
            {"etichetta": "^critico$", "risposta": {"rilievi": []}}])
        assert not a_lotti["errore"], f"WS11 a lotti: {a_lotti['errore']}"
        rilievi = a_lotti["risultato"]["rilievi"]
        senza = [r for r in rilievi if r["verdetto"] == "non-verificato"]
        assert len(rilievi) == 12 and len(senza) == 10 and all(r["motivo"] == "lo scettico è caduto" for r in senza) \
            and sum(1 for r in rilievi if r["verdetto"] == "confermato") == 2, \
            f"WS11 a lotti, lo scettico di un lotto {'getta un errore' if risposta else 'cade'}: {[(r['id'], r['verdetto']) for r in rilievi]}"
        assert a_lotti["risultato"]["copertura"]["non_verificate"] == ["lotto-1"], f"WS11 a lotti: {a_lotti['risultato']['copertura']}"
        assert not risposta or any("ver:lotto-1 ha gettato un errore: tetto di token" in r for r in a_lotti["registro"]), \
            f"WS11 a lotti, l'errore non sta nel registro: {a_lotti['registro']}"
    # Lo scheletro è il file che si copia per un workflow nuovo: ha lo stesso stadio di verifica.
    voci = gira(repo, SCHELETRO, {"radice": "/r", "voci": ["uno", "due"]}, [
        {"etichetta": "^voce:uno$", "risposta": {"rilievi": [rilievo("media", "/r/u.py")]}}, {"etichetta": "^voce:due$", "risposta": {"rilievi": [rilievo("media", "/r/d.py")]}},
        {"etichetta": "^ver:uno$", "risposta": getta}, {"etichetta": "^ver:due$", "risposta": {"scettico": {}}}])
    assert not voci["errore"], f"WS11 lo scheletro: {voci['errore']}"
    assert voci["risultato"]["copertura"]["cadute"] == [] \
        and [(r["id"], r["verdetto"]) for r in voci["risultato"]["rilievi"]] == [("v1-1", "non-verificato"), ("v2-1", "confermato")] \
        and any("ver:uno ha gettato un errore: tetto di token" in r for r in voci["registro"]), \
        f"WS11 lo scheletro, lo scettico di una voce che getta un errore: {voci['risultato']} {voci['registro']}"


def ws12(repo: Path) -> None:
    # Otto righe, ognuna trovata da tutte e due le aree. Sulle prime sette il rilievo che deve restare sta nell'area b,
    # la seconda: con "vince il primo" restavano quelli di a. Le righe 1-6 provano l'ordine dei verdetti a coppie vicine,
    # la 7 la gravità a parità di verdetto, la 8 il primo a parità di tutto.
    otto = {k: {"rilievi": [rilievo("media" if (k, n) == ("a", 7) else "alta", "/r/x.py", n) for n in range(1, 9)]} for k in "ab"}
    di_a = {"a-1": "smentito", "a-3": "gia-chiuso", "a-4": "incerto", "a-5": "parziale", "a-6": "smentito"}   # a-2 resta senza verdetto
    di_b = {"b-2": "smentito", "b-3": "incerto", "b-4": "parziale", "b-6": "gia-chiuso"}
    letto = gira(repo, REVISIONE, dict(BASE, critico=False), [
        {"etichetta": "^rev:a$", "risposta": otto["a"]}, {"etichetta": "^rev:b$", "risposta": otto["b"]},
        {"etichetta": "^ver:a$", "risposta": {"scettico": {"per_id": di_a, "salta": ["a-2"]}}}, {"etichetta": "^ver:b$", "risposta": {"scettico": {"per_id": di_b}}}])
    assert not letto["errore"], f"WS12 {letto['errore']}"
    esito = letto["risultato"]
    assert sorted(r["id"] for r in esito["rilievi"]) == ["a-8", "b-1", "b-2", "b-3", "b-4", "b-5", "b-6", "b-7"], \
        f"WS12 fra due doppioni non resta il verdetto più forte, poi il più grave, poi il primo: {[(r['id'], r['verdetto'], r['gravita']) for r in esito['rilievi']]}"
    doppioni = esito["copertura"]["doppioni"]
    assert {d["id"]: d["uguale_a"] for d in doppioni} == dict({f"a-{n}": f"b-{n}" for n in range(1, 8)}, **{"b-8": "a-8"}), f"WS12 doppioni: {doppioni}"
    assert doppioni[0] == {"id": "a-1", "uguale_a": "b-1", "area": "a", "gravita": "alta", "titolo": "titolo /r/x.py:1", "verdetto": "smentito",
                           "motivo": "finto: a-1"}, f"WS12 il rilievo tolto non resta quasi intero: {doppioni[0]}"
    assert any(r.startswith("doppioni tolti: 8 (a-1 uguale a b-1, ") for r in letto["registro"]), f"WS12 lo scarto non sta nel registro: {letto['registro']}"
    # A lotti i doppioni si tolgono prima della verifica, e decide la gravità. Con la soglia media, se restava il basso
    # dell'area a, l'alto dell'area b non arrivava a nessuno scettico.
    a_lotti = gira(repo, REVISIONE, dict(BASE, verifica="lotti", soglia="media", critico=False), [
        {"etichetta": "^rev:a$", "risposta": {"rilievi": [rilievo("bassa", "/r/y.py")]}}, {"etichetta": "^rev:b$", "risposta": {"rilievi": [rilievo("alta", "/r/y.py")]}},
        {"etichetta": "^ver:", "risposta": {"scettico": {}}}])
    assert not a_lotti["errore"], f"WS12 a lotti: {a_lotti['errore']}"
    assert [(r["id"], r["verdetto"]) for r in a_lotti["risultato"]["rilievi"]] == [("b-1", "confermato")] \
        and [c["label"] for c in a_lotti["chiamate"] if c["label"].startswith("ver:")] == ["ver:lotto-1"], \
        f"WS12 a lotti, alta contro bassa: {a_lotti['risultato']['rilievi']}"
    assert a_lotti["risultato"]["copertura"]["doppioni"] == [{"id": "a-1", "uguale_a": "b-1", "area": "a", "gravita": "bassa", "titolo": "titolo /r/y.py:1"}], \
        f"WS12 a lotti, doppioni: {a_lotti['risultato']['copertura']['doppioni']}"
    # Il critico. Il suo primo rilievo sta sulla riga di a-2, smentito: resta a-2. Il secondo sulla riga di a-3, che è
    # meno grave e senza verdetto: resta quello del critico. Il terzo è nuovo.
    tre = {"rilievi": [rilievo("alta", "/r/a.py", 2), rilievo("alta", "/r/a.py", 3), rilievo("media", "/r/c.py", 9)]}
    col_critico = gira(repo, REVISIONE, BASE, risposte_area(critico=tre))
    assert not col_critico["errore"], f"WS12 il critico: {col_critico['errore']}"
    esito = col_critico["risultato"]
    assert sorted(r["id"] for r in esito["rilievi"]) == ["a-1", "a-2", "b-2", "critico-2", "critico-3"], \
        f"WS12 il critico non passa dal controllo dei doppioni: {sorted(r['id'] for r in esito['rilievi'])}"
    assert esito["copertura"]["doppioni"][1:] == [
        {"id": "a-3", "uguale_a": "critico-2", "area": "a", "gravita": "bassa", "titolo": "titolo /r/a.py:3", "verdetto": "non-verificato",
         "motivo": "lo scettico non ha dato un verdetto"},
        {"id": "critico-1", "uguale_a": "a-2", "area": "critico", "gravita": "alta", "titolo": "titolo /r/a.py:2", "verdetto": "non-verificato",
         "motivo": "viene dal critico: nessuno scettico lo ha provato"}], f"WS12 i doppioni del critico: {esito['copertura']['doppioni']}"
    prompt = next(c for c in col_critico["chiamate"] if c["label"] == "critico")["prompt"]
    tenuti, _, esaminati = prompt.partition("già esaminati: non riportarli")
    assert "titolo /r/a.py:2" in esaminati.split("Cosa manca?")[0] and '"verdetto": "smentito"' in esaminati \
        and "titolo /r/a.py:2" not in tenuti and "titolo /r/a.py:1" in tenuti, "WS12 il critico non legge i rilievi smentiti come già esaminati"


def ws13(repo: Path) -> None:
    molti = [rilievo("media", "/r/a.py", n) for n in range(1, 15)]
    molti[2], molti[12] = rilievo("bassa", "/r/a.py", 3), rilievo("alta", "/r/a.py", 13)
    risposte = [{"etichetta": "^rev:a$", "risposta": {"rilievi": molti}}, {"etichetta": "^rev:b$", "risposta": {"rilievi": []}},
                {"etichetta": "^ver:", "risposta": {"scettico": {}}}]
    letto = gira(repo, REVISIONE, dict(BASE, critico=False), risposte)
    assert not letto["errore"], f"WS13 {letto['errore']}"
    esito = letto["risultato"]
    assert len(esito["rilievi"]) == 12 and esito["rilievi"][0]["id"] == "a-1" and esito["rilievi"][0]["gravita"] == "alta" \
        and all(r["gravita"] != "bassa" for r in esito["rilievi"]), f"WS13 il taglio tiene i primi scritti: {[r['gravita'] for r in esito['rilievi']]}"
    tagliati = esito["copertura"]["tagliati"]
    assert [t["area"] for t in tagliati] == ["a", "a"] and sorted(t["gravita"] for t in tagliati) == ["bassa", "media"] \
        and any("tenuti i 12 più gravi" in r for r in letto["registro"]), f"WS13 il taglio non è detto: {tagliati} {letto['registro']}"
    intero = gira(repo, REVISIONE, BASE, risposte_area(critico=None))
    assert intero["risultato"]["copertura"]["tagliati"] == [] and [r["id"] for r in intero["risultato"]["rilievi"]][:3] == ["a-1", "a-2", "a-3"] \
        and any("ATTENZIONE: critico caduto" in r for r in intero["registro"]), f"WS13 senza taglio o critico caduto: {intero['registro']}"


CASI = {"WS01": ws01, "WS02": ws02, "WS03": ws03, "WS04": ws04, "WS05": ws05, "WS06": ws06, "WS07": ws07, "WS08": ws08, "WS09": ws09,
        "WS10": ws10, "WS11": ws11, "WS12": ws12, "WS13": ws13}
# (caso, file, riga giusta, riga rotta)
VELENI = [
    ("WS01", COMUNI, "un agente fermo da 180 secondi viene chiuso", "un agente fermo da 181 secondi viene chiuso"),
    ("WS02", REVISIONE, "  if (typeof a === 'string') {", "  if (false) {"),
    ("WS02", REVISIONE, "if (new Set(CHIAVI).size !== CHIAVI.length) throw", "if (false) throw"),
    ("WS03", REVISIONE, "`${CONTESTO}\\n\\n${REGOLE}\\n\\n${scettico(lotto.map(perScettico))}`", "`${CONTESTO}\\n\\n${scettico(lotto.map(perScettico))}`"),
    ("WS03", REVISIONE, "verdetto: 'non-verificato', motivo: perche", "verdetto: 'smentito', motivo: perche"),
    ("WS03", REVISIONE, "tenuti: lista.filter(resta), ", "tenuti: lista, "),
    ("WS03", REVISIONE, ", area: r.area, gravita: r.gravita, titolo: r.titolo,\n", ",\n"),
    ("WS03", REVISIONE, "    ...(r.verdetto ? { verdetto: r.verdetto, motivo: r.motivo } : {}) })", "    })"),
    ("WS04", REVISIONE, "const sopraSoglia = (r) => peso(r.gravita) <= peso(SOGLIA)", "const sopraSoglia = (r) => true"),
    ("WS05", REVISIONE, "if (MODO === 'area' && QUOTA < A.aree.length) {", "if (false) {"),
    ("WS05", REVISIONE, "const daVerificare = inFila.slice(0, QUOTA * 10), fuori = inFila.slice(QUOTA * 10)",
     "inFila.sort((x, y) => CHIAVI.indexOf(x.area) - CHIAVI.indexOf(y.area)); const daVerificare = inFila.slice(0, QUOTA * 10), fuori = inFila.slice(QUOTA * 10)"),
    ("WS06", REVISIONE, "cadute = CHIAVI.filter((chiave, i) => !esiti[i] || esiti[i].caduta)", "cadute = []"),
    ("WS07", CORREZIONE, "R.forma !== FORMA_RILIEVI || ", ""),
    ("WS07", CORREZIONE, "if (a === b || a.startsWith(`${b}/`) || b.startsWith(`${a}/`)) throw", "if (false) throw"),
    ("WS07", CORREZIONE, "if (DOVE.has(id)) throw", "if (false) throw"),
    ("WS08", CORREZIONE, "if (e.esito === 'fatto' && !e.commit) return", "if (false) return"),
    ("WS02", REVISIONE, "  if (ignote.length) throw", "  if (false) throw"),
    ("WS07", CORREZIONE, "  if (ignote.length) throw", "  if (false) throw"),
    ("WS07", CORREZIONE, "const GRUPPI = A.gruppi.map(g => ({ ...g, file: g.file.map(relativo) }))", "const GRUPPI = A.gruppi"),
    ("WS08", CORREZIONE, "    scelti: tutti.filter(r => DA_CORREGGERE.includes(r.verdetto)),", "    scelti: tutti,"),
    ("WS08", CORREZIONE, "const qui = (g) => ISOLA === 'clone' ? `cd ${copiaDi(g)} && ` : ''", "const qui = (g) => ''"),
    ("WS08", CORREZIONE, "  git clone --reference-if-able <la cartella stampata dal secondo comando> --dissociate", "  git clone --reference ${A.repo} --dissociate"),
    ("WS08", CORREZIONE, "const provaDi = (r) => ({ ...r.prova, file: relativo(r.prova.file) })", "const provaDi = (r) => r.prova"),
    ("WS08", CORREZIONE, "      .catch(errore => { gettato = errore.message || 'errore'; return null })\n", ""),
    ("WS08", CORREZIONE, "      .catch(errore => { log(`ATTENZIONE: gruppo ${g.chiave}: il correttore ha gettato un errore: ${errore.message}`); return null })\n", ""),
    ("WS09", CORREZIONE, "'Fanno eccezione git worktree list e git worktree unlock: il secondo", "'Fa eccezione git worktree unlock: il secondo"),
    ("WS09", CORREZIONE, "fatta: !!reso && !senzaCopia.length && !daSbloccare.length", "fatta: !!reso"),
    ("WS09", CORREZIONE, "  const mostra = ISOLA === 'clone' ? `git -C ${percorso} show` : 'git show'", "  const mostra = `git -C ${percorso} show`"),
    ("WS08", CORREZIONE, "const fatti = lavoro.esiti.filter(e => e.esito === 'fatto')", "const fatti = lavoro.esiti"),
    ("WS09", CORREZIONE, "...(ISOLA === 'worktree' ? { isolation: 'worktree' } : {}) }))", "}))"),
    ("WS10", IMPACCHETTA, '            "workflows"]\n', '            ]\n'),
    ("WS02", REVISIONE, "  if (!Array.isArray(valore) || valore.some(x => typeof x !== 'string' || !x.trim())) throw", "  if (false) throw"),
    ("WS02", REVISIONE, "  if (!Number.isInteger(valore) || valore < 1) throw", "  if (false) throw"),
    ("WS02", REVISIONE, "  if (a.chiave === 'critico') throw", "  if (false) throw"),
    ("WS13", REVISIONE, "  const perPeso = [...lista].sort((x, y) => peso(x.gravita) - peso(y.gravita))", "  const perPeso = [...lista]"),
    ("WS13", REVISIONE, "  fuori.forEach(r => tagliati.push({ area, gravita: r.gravita, titolo: r.titolo }))\n", ""),
    ("WS13", REVISIONE, "  if (criticoCaduto) log('ATTENZIONE: critico caduto: nessuno ha cercato cosa manca')\n", ""),
    ("WS11", REVISIONE, "  .catch(errore => { log(`ATTENZIONE: ver:${etichetta} ha gettato un errore: ${errore.message}`); return null })\n", ""),
    ("WS11", REVISIONE, "lotti.flatMap((lotto, i) => giudicati[i] || senzaScettico(lotto, i))", "giudicati.filter(Boolean).flat()"),
    ("WS11", REVISIONE, "  } catch (errore) { log(`ATTENZIONE: il critico ha gettato un errore: ${errore.message}`) }", "  } finally {}"),
    ("WS11", SCHELETRO, "      .catch(errore => { log(`ATTENZIONE: ver:${voce} ha gettato un errore: ${errore.message}`); return null })\n", ""),
    ("WS12", REVISIONE, "const ORDINE = ['confermato', 'parziale', 'incerto', 'gia-chiuso', 'smentito', 'non-verificato']", "const ORDINE = []"),
    ("WS12", REVISIONE, "'gia-chiuso', 'smentito', 'non-verificato']", "'gia-chiuso', 'non-verificato', 'smentito']"),
    ("WS12", REVISIONE, " : peso(x.gravita) < peso(y.gravita)", " : false"),
    ("WS12", REVISIONE, "const conCritico = senzaDoppioni([...rilievi, ...extra])", "const conCritico = { tenuti: [...rilievi, ...extra], doppioni: [] }"),
    ("WS12", REVISIONE, "const esaminati = rilievi.filter(r => ['smentito', 'gia-chiuso'].includes(r.verdetto))", "const esaminati = []"),
    ("WS12", REVISIONE, "if (doppioni.length) log(`doppioni tolti:", "if (false) log(`doppioni tolti:"),
    ("WS02", REVISIONE, "  soloChiavi(a, ['chiave', 'prompt', 'percorsi'], `args.aree[${i}]`)\n", ""),
    ("WS02", REVISIONE, "if (A.agenti !== undefined && A.agenti !== null) soloChiavi(", "if (false) soloChiavi("),
    ("WS02", REVISIONE, "  if (estranee.length) throw", "  if (false) throw"),
    ("WS02", REVISIONE, "  if (!voce || typeof voce !== 'object' || Array.isArray(voce)) throw", "  if (false) throw"),
    ("WS07", CORREZIONE, "  soloChiavi(g, ['chiave', 'rilievi', 'file'], `args.gruppi[${i}]`)\n", ""),
]
COPIATI = (COMUNI, REVISIONE, CORREZIONE, SCHELETRO, MOTORE, IMPACCHETTA)


def prova(repo: Path, solo: Optional[str] = None) -> List[str]:
    rossi = []
    for codice, caso in CASI.items():
        if solo and codice != solo:
            continue
        try:
            caso(repo)
        except AssertionError as errore:
            rossi.append(str(errore) if str(errore).startswith(codice) else f"{codice} {errore}")
        except Exception as errore:  # noqa: BLE001 - un caso che non parte è rosso col suo codice
            rossi.append(f"{codice} non parte: {type(errore).__name__} {errore}")
    return rossi


def avvelena(repo: Path) -> int:
    testi: Dict[str, str] = {f: (repo / f).read_text(encoding="utf-8") for f in COPIATI if (repo / f).is_file()}
    # Un caso già rosso farebbe rosso ogni suo veleno, e il veleno non direbbe più niente.
    gia_rossi = prova(repo)
    if gia_rossi:
        for r in gia_rossi:
            print("FAIL", r)
        print("VELENO INERTE il banco è rosso senza veleno: prima va fatto verde")
        return 1
    inerti = []
    for codice, file, giusta, rotta in VELENI:
        if testi[file].count(giusta) != 1:
            inerti.append(f"{codice}: la riga {giusta[:60]!r} non c'è più in {file}, aggiorna VELENI")
            continue
        with tempfile.TemporaryDirectory(prefix="arturo-ws-veleno-") as tmp:
            for f, testo in testi.items():
                (Path(tmp) / f).parent.mkdir(parents=True, exist_ok=True)
                (Path(tmp) / f).write_text(testo.replace(giusta, rotta) if f == file else testo, encoding="utf-8")
            rossi = prova(Path(tmp), codice)
        print(f"VELENO {codice} {giusta[:50]!r} " + ("ROSSO" if rossi else "NON ATTACCA"))
        if not rossi:
            inerti.append(f"{codice}: verde con {rotta[:60]!r}")
    for x in inerti:
        print("VELENO INERTE", x)
    return 1 if inerti else 0


def main() -> int:
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--baseline-ref", help="controprova: sulla base senza workflows/ e shared/workflow/ ogni caso è rosso")
    parser.add_argument("--solo", help="un caso, per esempio WS05")
    parser.add_argument("--avvelena", action="store_true")
    parser.add_argument("--allinea", action="store_true")
    a = parser.parse_args()
    repo = Path(a.repo).resolve()
    if a.allinea:
        return allinea(repo)
    if a.avvelena:
        return avvelena(repo)
    solo = a.solo.upper() if a.solo else None
    if solo and solo not in CASI:
        print(f"FAIL --solo {a.solo}: i casi sono {', '.join(CASI)}")
        return 2
    rossi = prova(repo, solo)
    if a.baseline_ref:
        codici = sorted(r.split()[0] for r in rossi)
        assert len(rossi) == len(CASI), f"baseline non discriminante: rossi {codici} su {len(CASI)} casi"
        print(f"BASELINE_DISCRIMINANTE={','.join(codici)}")
        return 0
    for r in rossi:
        print("FAIL", r)
    totale = 1 if solo else len(CASI)
    print(f"workflow salvati: {totale - len(rossi)}/{totale} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
