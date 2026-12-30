import sys, shutil, json, time, datetime as dt
from scena import *
RADICE = FUORI
OGGI = dt.date.today(); g = lambda n: (OGGI + dt.timedelta(days=n)).isoformat()
T = lambda s: {"type": "text", "text": s}
B = lambda c, d: {"type": "tool_use", "name": "Bash", "input": {"command": c, "description": d}}
PROGETTI = {"guida-dei-fiumi": ("Guida dei fiumi", "una guida tascabile a dodici fiumi da camminare"), "mostra-lanterne": ("Mostra delle lanterne", "una mostra di lanterne di carta in un ex mulino"), "atlante-dei-semi": ("Atlante dei semi", "duecento schede di semi antichi, con le foto")}
TODO = (("guida-dei-fiumi", "Scegliere la foto di copertina fra le tre rimaste", "decidi", g(1), "alta"), ("guida-dei-fiumi", "Telefonare alla tipografia per la prova di stampa", "tu", g(2), "media"),
        ("guida-dei-fiumi", "Controllare i chilometri di ogni tappa sulla mappa", "io", None, "alta"), ("guida-dei-fiumi", "Uniformare i nomi dei sentieri nei dodici capitoli", "io", None, "media"),
        ("mostra-lanterne", "Scegliere fra i due preventivi delle luci", "decidi", g(1), "alta"), ("mostra-lanterne", "Preparare i cartellini delle ventiquattro lanterne", "io", None, "media"),
        ("atlante-dei-semi", "Rifare le quattro foto sfocate", "tu", g(5), "bassa"), ("atlante-dei-semi", "Ordinare le schede per famiglia", "io", None, "media"))
HANDOFF = """# Session Handoff - %s 18:20
## Progetto
- Nome: guida-dei-fiumi / Branch: main / Status: in progress
- Filone: guida-dei-fiumi

## Ripartenza
I capitoli sono dodici e i primi tre sono chiusi. Nel quarto i chilometri del testo e quelli della mappa non tornano.
**Prossimo passo:** controllo le tappe del capitolo 4 sulla mappa, fatto quando i due totali sono uguali.

## Task Pendenti
| ID | Priorità | Task | Chi |
|---|---|---|---|
| 1 | alta | Scegliere la foto di copertina fra le tre rimaste | decidi |

## Decisioni
1. Ogni tappa si misura sulla traccia, non sul testo della prima edizione.
"""
def casa_nuova(nome):
    casa = RADICE / nome
    if casa.exists(): shutil.rmtree(casa)
    cl = casa / ".claude"; cl.mkdir(parents=True)
    fidati = {}
    for s in PROGETTI:
        d = casa / "Lavori" / s; d.mkdir(parents=True); fidati[str(d)] = {"hasTrustDialogAccepted": True, "hasCompletedProjectOnboarding": True}
    (casa / ".claude.json").write_text(json.dumps({"hasCompletedOnboarding": True, "theme": "dark", "lastOnboardingVersion": "9.9.9", "customApiKeyResponses": {"approved": [CHIAVE[-20:]], "rejected": []}, "projects": fidati}))
    rc, o, e = arturo(casa, "impostazioni", "applica")
    if rc: print("impostazioni", rc, o[-300:], e[-300:])
    (cl / "arturo").mkdir(exist_ok=True); (cl / "arturo/radice").write_text(str(ART))   # senza, la barra non trova il codice al primo avvio
    lav = casa / "Lavori/guida-dei-fiumi"
    for n, c in (("capitoli/04-sorgenti.md", "# Le sorgenti\n\nLa tappa misura 14,5 km e segue sempre la riva sinistra.\n"), ("mappe/tappe.csv", "tappa;km\n1;11,3\n2;9,1\n3;17,8\n4;8,4\n"), ("copertina/note.md", "Tre foto rimaste.\n"), *(("prove-vecchie/bozza-%d.md" % i, "bozza %d\n" % i) for i in range(1, 7))):
        (lav / n).parent.mkdir(parents=True, exist_ok=True); (lav / n).write_text(c)
    amb = ambiente(casa)
    (casa / ".gitconfig").write_text("[user]\n\tname = Vera\n\temail = vera@esempio.it\n[init]\n\tdefaultBranch = main\n[commit]\n\tgpgsign = false\n")
    for a in (("init", "-q"), ("add", "capitoli", "mappe", "copertina"), ("commit", "-qm", "I primi quattro capitoli")): subprocess.run(["git", *a], cwd=lav, env=amb, check=True)
    h = cl / "data/handoffs/guida-dei-fiumi"; h.mkdir(parents=True)
    (h / ("HANDOFF_%s_18-20.md" % g(-1))).write_text(HANDOFF % g(-1))
    (cl / "data/handoffs/INDEX.md").write_text("| Progetto | Ultimo handoff | Data | Stato | Prossimo passo |\n|---|---|---|---|---|\n| guida-dei-fiumi | [HANDOFF_%s_18-20.md](guida-dei-fiumi/HANDOFF_%s_18-20.md) | %s | in progress | controllo le tappe del capitolo 4 |\n" % (g(-1), g(-1), g(-1)))
    m = cl / "data/memory/progetti"; m.mkdir(parents=True)
    for s, (t, d) in PROGETTI.items(): (m / ("progetto-%s.md" % s)).write_text("---\nname: progetto-%s\ndescription: %s\ntitolo: %s\ncartella: ~/Lavori/%s\nstatus: active\n---\n# %s\n\n%s.\n" % (s, d, t, s, t, d.capitalize()))
    for p, t, chi, sc, pr in TODO:
        rc, o, e = arturo(casa, "todo", "aggiungi", t, "--progetto", p, "--chi", chi, "--priorita", pr, *(("--scadenza", sc) if sc else ()))
        if rc: print("todo", rc, o[-300:], e[-300:])
    return casa, lav
AV = "python3 \"$ARTURO_CODICE/bin/arturo\" "
def inizio():
    casa, lav = casa_nuova("inizio")
    t = Terminale(casa, lav, [[B(AV + "avvio --stdin <<'ARGOMENTI'\nguida-dei-fiumi\nARGOMENTI", "Apre il progetto e ne legge lo stato")], [T("""**Guida dei fiumi**, si riparte da ieri alle 18:20.

I primi tre capitoli sono chiusi. Nel quarto i chilometri del testo e quelli della mappa non tornano.

**Decidi tu, poi faccio io**
1. Scegliere la foto di copertina fra le tre rimaste · scade domani

**Tocca a te**
2. Telefonare alla tipografia per la prova di stampa · fra 2 giorni

**Faccio io**
3. Controllare i chilometri di ogni tappa sulla mappa
4. Uniformare i nomi dei sentieri nei dodici capitoli

Parto dal 3, perché il totale del capitolo 4 finisce anche nella tabella in fondo al libro.

**Quale delle tre foto metto in copertina?** Le ho aperte in `copertina/`: ti consiglio la seconda, l'unica col sentiero in vista.""")]], righe=44)
    t.leggi(9); t.tasti("/arturo:inizio guida-dei-fiumi", 1.5); t.tasti("\r"); t.aspetta("Do you want", 30); t.tasti("\r"); print(t.aspetta("sentiero in vista", 60)); t.leggi(2); t.scatta("inizio", "guida-dei-fiumi"); t.chiudi()
def guardia():
    casa, lav = casa_nuova("guardia")
    t = Terminale(casa, lav, [[T("Tolgo la cartella `prove-vecchie`, con le sei bozze di marzo."), B("rm -rf prove-vecchie", "Cancella la cartella delle prove vecchie")], [T("Fatto.")]], righe=36)
    t.leggi(9); t.tasti("Fai ordine: le prove vecchie non servono più", 1); t.tasti("\r"); print(t.aspetta("Do you want", 40, 3)); t.scatta("guardia", "guida-dei-fiumi"); t.chiudi()
def segreto():
    casa, lav = casa_nuova("segreto")
    finta = "ghp_" + "".join("aB3dE7gH1jK9mN2pQ5rS8tU4vW6xY0zA1bC3"[i] for i in range(36))
    (lav / "pubblica.sh").write_text("#!/bin/sh\nTOKEN=%s\n" % finta)
    t = Terminale(casa, lav, [[T("Salvo le modifiche di oggi."), B("git add capitoli pubblica.sh && git commit -m 'Script per pubblicare la guida'", "Salva le modifiche in git")], [T("""Mi sono fermato: dentro `pubblica.sh` c'è una chiave di accesso scritta in chiaro. Nella cronologia resterebbe leggibile anche dopo averla tolta.

Sposto la chiave nel portachiavi del computer e nello script lascio solo il comando che la legge. Poi salvo.""")]], righe=36)
    t.leggi(9); t.tasti("Salva il lavoro di oggi, anche lo script nuovo", 1); t.tasti("\r"); print(t.aspetta("Poi salvo", 40, 2)); t.scatta("segreto", "guida-dei-fiumi"); t.chiudi()
def dafare():
    casa, lav = casa_nuova("dafare")
    t = Terminale(casa, lav, [], righe=40, col=124)
    t.leggi(9); t.tasti("/dafare", 1.5); t.tasti("\r", 5); t.scatta("dafare", "guida-dei-fiumi"); t.chiudi()
def todo():
    casa, lav = casa_nuova("todo")
    t = Terminale(casa, lav, [[B(AV + "todo aggiungi 'Portare le bozze in biblioteca' --progetto guida-dei-fiumi --chi tu --scadenza %s" % g(6), "Segna la cosa da fare")], [B(AV + "todo --progetto guida-dei-fiumi", "Rilegge le cose da fare del progetto")], [T("Segnato: **Portare le bozze in biblioteca**, per te, entro martedì.\n\nPrima di quella ne hai una sola, telefonare alla tipografia, fra 2 giorni.")]], righe=32)
    t.leggi(9); t.tasti("ricordami di portare le bozze in biblioteca martedì", 1); t.tasti("\r"); t.aspetta("Do you want", 30); t.tasti("\r"); print(t.aspetta("fra 2 giorni.", 40, 2)); t.scatta("todo", "guida-dei-fiumi"); t.chiudi()
def orsa():
    casa, lav = casa_nuova("orsa")
    print(arturo(casa, "orsa", dentro=lav)[1]); print(arturo(casa, "kit", dentro=lav)[1]); print(arturo(casa, "todo", dentro=lav)[1])
globals()[sys.argv[1]]()
