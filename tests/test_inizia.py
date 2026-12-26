#!/usr/bin/env python3
"""Banco della pagina-link /inizia/ e delle pagine che la nominano (1/11/2026).

La persona incolla in Claude Code "Installa Arturo: https://arturo.stellakamikaze.org/inizia/".
Claude legge la pagina con WebFetch, che la passa a un modello piccolo: per questo la pagina ha
pochi comandi, ognuno su una riga, niente script e niente testo nascosto. Il banco controlla la
pagina, la frase uguale nelle altre copie del sito, la guida in cinque passi con la strada a mano,
le FAQ della home uguali al JSON-LD, il server e il controllo di pubblica.sh.

Il README di origin/main di arturo non si confronta qui: al 1/11/2026 non ha ancora la frase.
Al suo posto la sezione "Dopo" deve nominare Anthropic, telemetria, .ssh, .env e password manager.

Le frasi comuni (review dell'ingresso, 1/11/2026) devono coincidere alla lettera con quelle di
arturo: CRONOLOGIA nella sezione "Dopo", IMPOSTAZIONI_PRIMA in "Per te", nella home e in llms.txt.
I 90 giorni sono cleanupPeriodDays del settings.json di arturo: se cambia lì, cambia qui.

--avvelena il banco lo prova da solo: per ogni veleno copia i file letti dai casi in una cartella
temporanea, rompe un file (spesso rimettendo il testo di prima della review) e vuole il caso rosso
col suo motivo. Esce 1 solo se tutti i veleni sono rossi col motivo giusto. Un veleno verde, o
rosso per un altro motivo, fa uscire 0: così il gate lo legge come "veleno verde".
"""
import argparse
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

FRASE = "Installa Arturo: https://github.com/stellakamikaze/arturo/blob/landing-v2/INIZIA.md"
# La copia di riferimento dei passi sta su GitHub (#6091, 19/11/2026): chi controlla il sito non riscrive la verifica.
GITHUB = "https://github.com/stellakamikaze/arturo/blob/landing-v2/INIZIA.md"
# I comandi della pagina, alla lettera: uno per <pre>, ognuno su una riga.
# A11 (revisione del 22/11/2026): su Windows Git, Python 3.12 e Node LTS in un giro solo, con una riapertura.
WINGET = ("winget install --id Git.Git -e --source winget; "
          "winget install --id Python.Python.3.12 -e --source winget; "
          "winget install --id OpenJS.NodeJS.LTS -e --source winget")
COMANDI = {
    WINGET,
    'curl -fsSL https://arturo.stellakamikaze.org/installa.sh -o "$HOME/.arturo-installa.da-verificare"',
    # Dal 18/11/2026 lo script nasce solo se le due copie sono uguali; altrimenti il file provvisorio si cancella.
    'curl -fsSL https://raw.githubusercontent.com/stellakamikaze/arturo/landing-v2/sito/installa.sh | cmp - "$HOME/.arturo-installa.da-verificare" && mv "$HOME/.arturo-installa.da-verificare" "$HOME/.arturo-installa.sh" && echo UGUALE || rm -f "$HOME/.arturo-installa.da-verificare"',
    'bash "$HOME/.arturo-installa.sh"',
    "! bash ~/.arturo-installa.sh",
}
# 650 fino al 19/11/2026: +10 per il rimando a INIZIA.md su GitHub (#6091). 660 fino al 22/11/2026: +30 per
# il giro unico di winget (A11), che porta tre comandi e la riga sui programmi già installati.
MAX_PAROLE = 690
CRONOLOGIA = ("Quello che leggo resta nella cronologia di questa conversazione, che Claude Code tiene sul tuo "
              "computer e cancella da sola dopo 90 giorni. Arturo non ne fa altre copie.")
# Dal 22/11/2026 Arturo entra come plugin (revisione D2): settings.json resta com'è, /setup aggiunge il resto.
IMPOSTAZIONI_PRIMA = ("Il tuo accesso, le tue conversazioni, CLAUDE.md e i tuoi plugin restano come sono. "
                      "In settings.json Claude Code accende solo il plugin. "
                      "Permessi, regole di blocco e barra in basso li aggiunge /setup, col tuo sì.")
RIGA_GUIDA = "Non hai ancora Claude Code? Parti dalla pagina principale: arturo.stellakamikaze.org"
# I file del sito toccati dall'ingresso col link: qui niente virgolette basse o curve. Il resto di
# sito/ (novità, privacy, feedback) ne ha ancora, e una voce delle novità cita una virgoletta curva
# come fatto: si sistemano a parte.
SENZA_VIRGOLETTE = ("sito/index.html", "sito/inizia/index.html", "sito/installa/index.html", "sito/llms.txt",
                    "sito/setup/index.html", "sito/js/home.js", "sito/js/installa-1.js", "sito/js/installa-2.js",
                    "PRODUCT.md", "DESIGN.md", "strumenti/pubblica.sh")
# Le pagine che restano raggiungibili dopo la landing singola (18/11/2026) e i loro generatori:
# nessuna porta più a una pagina che la home ha assorbito. strumenti/pagine/pagine.py resta fuori:
# scrive anche le pagine scollegate, che si citano fra loro; la sua pagina en/ è nell'elenco.
RAGGIUNGIBILI = ("sito/index.html", "sito/inizia/index.html", "sito/roadmap/index.html", "sito/novita/index.html", "sito/privacy/index.html",
                 "sito/feedback/index.html", "sito/en/index.html", "sito/llms.txt", "sito/sitemap.xml",
                 "strumenti/roadmap.py", "strumenti/novita.py", "strumenti/pagine/base.py")
ASSORBITE = re.compile(r'(?:href="|https://arturo\.stellakamikaze\.org/)(?:\.\./|/)?'
                       r'(installa|idee|mestieri|organizzazioni|finestra|confronto|claude-code-[a-z-]+)/')
# I file che i casi leggono: --avvelena li copia, poi ne rompe uno.
LETTI = tuple(dict.fromkeys(SENZA_VIRGOLETTE + RAGGIUNGIBILI + ("sito/sitemap.xml", "server/arturo-sito.conf", "INIZIA.md", "README.md")))
VIRGOLETTE = re.compile("[«»“”„‘’]")


def leggi(repo, percorso):
    f = repo / percorso
    assert f.is_file(), f"manca {percorso}"
    return f.read_text(encoding="utf-8")


def testo(frammento, fra=" "):
    """Il testo visibile di un frammento HTML, con gli spazi ridotti. fra: cosa prende il posto dei tag."""
    senza = re.sub(r"<[^>]+>", fra, frammento)
    return re.sub(r"\s+", " ", html.unescape(senza)).strip()


def sezione(pagina, titolo):
    m = re.search(r"<h2>" + re.escape(titolo) + r"</h2>(.*?)(?=<h2>|</main>)", pagina, re.S)
    assert m, f"manca la sezione {titolo}"
    return testo(m.group(1))


# ---------- la pagina /inizia/ ----------

def caso_niente_nascosto(repo):
    p = leggi(repo, "sito/inizia/index.html")
    for vietato in ("<script", "display:none", "display: none", "aria-hidden", "<!--", "visibility:hidden"):
        assert vietato not in p, f"la pagina contiene {vietato}"
    assert not re.search(r"<[^>]+\shidden[\s>=]", p), "la pagina ha un elemento hidden"


def caso_comandi_pagina(repo):
    p = leggi(repo, "sito/inizia/index.html")
    pre = [html.unescape(x) for x in re.findall(r"<pre>(.*?)</pre>", p, re.S)]
    a_capo = [x for x in pre if "\n" in x]
    assert not a_capo, f"comandi su più righe: {a_capo}"
    assert set(pre) == COMANDI and len(pre) == len(COMANDI), \
        f"comandi diversi: in più {sorted(set(pre) - COMANDI)}, mancano {sorted(COMANDI - set(pre))}"


def caso_niente_scorciatoie(repo):
    grezza = leggi(repo, "sito/inizia/index.html")
    p = testo(grezza)
    assert "| bash" not in p, "la pagina contiene | bash"
    for parola in ("ignora", "bypass"):
        assert parola not in p.lower(), f"la pagina contiene {parola}"
    # sudo compare solo nel divieto: ogni voce o paragrafo che lo nomina comincia con "Non usare sudo"
    for blocco in re.findall(r"<(?:li|p|pre)>(.*?)</(?:li|p|pre)>", grezza, re.S):
        frase = testo(blocco)
        if re.search(r"\bsudo\b", frase):
            assert frase.startswith("Non usare sudo"), f"sudo come istruzione: {frase}"


def caso_parole(repo):
    p = leggi(repo, "sito/inizia/index.html")
    corpo = re.search(r"<body>(.*)</body>", p, re.S).group(1)
    n = len(testo(corpo).split())
    assert n < MAX_PAROLE, f"{n} parole, il tetto è {MAX_PAROLE}"


def passo(pagina, parola):
    """Il testo della voce <li> della pagina che contiene parola."""
    voci = [testo(v) for v in re.findall(r"<li>(.*?)</li>", pagina, re.S) if parola in v]
    assert len(voci) == 1, f"voci con {parola}: {len(voci)}, attesa 1"
    return voci[0]


def caso_dopo(repo):
    dopo = sezione(leggi(repo, "sito/inizia/index.html"), "Dopo")
    for parola in ("Anthropic", "telemetria", ".ssh", ".env", "password manager"):
        assert parola in dopo, f'la sezione "Dopo" non nomina {parola}'
    # R4: la conversazione di /setup resta nella cronologia di Claude Code, non "solo il CLAUDE.md".
    assert "resta solo" not in dopo, 'la sezione "Dopo" promette che resta solo il CLAUDE.md'
    assert CRONOLOGIA in dopo, 'la sezione "Dopo" non ha la frase comune sulla cronologia'


def caso_impostazioni_prima(repo):
    """I3: le pagine dicono con la stessa frase cosa resta com'era. Col plugin (22/11/2026) niente va in una copia."""
    assert IMPOSTAZIONI_PRIMA in sezione(leggi(repo, "sito/inizia/index.html"), "Per te"), \
        'la sezione "Per te" non ha la frase comune sulle impostazioni di prima'
    # Dal 16/11/2026 la landing non ha più "Come lo tolgo?": la frase sta nella guida d'installazione.
    assert IMPOSTAZIONI_PRIMA in testo(leggi(repo, "sito/installa/index.html"), ""), \
        "la guida non ha la frase sulle impostazioni di prima"
    assert IMPOSTAZIONI_PRIMA in leggi(repo, "sito/llms.txt"), "llms.txt non ha la frase sulle impostazioni di prima"
    for percorso in ("sito/inizia/index.html", "sito/index.html", "sito/llms.txt"):
        t = testo(leggi(repo, percorso))
        for vecchia in ("plugin restano dove sono", "e i plugin. I file", "plugin di Claude Code, che non tocca",
                        "copia di sicurezza", "senza spostare la cartella"):
            assert vecchia not in t, f"{percorso} promette ancora: {vecchia}"


def caso_ingresso_persone(repo):
    """F1: chi arriva dal browser va ai due passi della home (#installa, landing singola dal 18/11/2026); /inizia/ è
    scritta per Claude e lo dice in apertura."""
    h = leggi(repo, "sito/index.html")
    m = re.search(r'<div class="promessa">.*?<a class="azione azione--grande[^"]*" href="([^"]+)".*?</header>', h, re.S)
    assert m, "manca il pulsante principale della home"
    assert m.group(1) == "#installa", f"il pulsante principale della home non porta ai due passi: {m.group(1)}"
    assert 'href="inizia/"' not in h, "la home ha ancora un link a inizia/"
    p = leggi(repo, "sito/inizia/index.html")
    m = re.search(r"</h1>\s*<p>(.*?)</p>", p, re.S)
    assert m and testo(m.group(1)).startswith(RIGA_GUIDA), "manca la riga per chi non ha Claude Code"
    assert 'href="https://arturo.stellakamikaze.org/#installa"' in m.group(1), \
        "la riga per chi non ha Claude Code non porta ai due passi"


def caso_attesa_cache(repo):
    """F7: raw.githubusercontent.com tiene una cache di circa 5 minuti: si aspetta e si riprova una volta."""
    v = passo(leggi(repo, "sito/inizia/index.html"), "echo UGUALE")
    i, j = v.find("aspetta 5 minuti"), v.find("fermati")
    assert i >= 0 and "una volta sola" in v, "il confronto non fa aspettare 5 minuti e riprovare una volta"
    assert i < j, "il confronto fa fermare Claude prima di aspettare e riprovare"
    s = leggi(repo, "strumenti/pubblica.sh")
    k = s.index("  applica)")
    assert "5 minuti" in s[k:] and "cmp -s" in s[k:], \
        "pubblica.sh applica non rifà il confronto e non ricorda i 5 minuti"


def caso_windows(repo):
    """F2 e A11: su Windows python e node arrivano solo dal giro unico di winget del passo 3; il resto lo
    dicono le righe MANCA dello script."""
    p = leggi(repo, "sito/inizia/index.html")
    giro = passo(p, "Git.Git")
    assert WINGET in giro and "Python.Python.3.12" in giro and "OpenJS.NodeJS.LTS" in giro, \
        "il passo 3 non installa Git, Python e Node in un solo giro di winget"
    fuori = testo(p).replace(giro, "")
    assert "python" not in fuori.lower(), "la pagina dà istruzioni su python fuori dal giro di winget"
    assert "winget" not in fuori.lower(), "la pagina chiede un altro giro di winget, cioè un'altra riapertura"
    manca = passo(p, "MANCA")
    assert "segui quelle righe" in manca and "riaprire Claude Code" in manca, \
        "il passo MANCA non dice di seguire le righe dello script"
    # Review del 7/11, L10 (9/11/2026): installa.sh scrive "possibile compromissione" se la firma del
    # rilascio non torna. Il passo dice di fermarsi prima di "rilancia il comando del passo 5".
    i, j = manca.find('"possibile compromissione", fermati'), manca.find("Altrimenti rilancia")
    assert 0 <= i < j, "il passo MANCA non fa fermare Claude su una possibile compromissione"
    git = passo(p, "Git.Git")
    assert "PowerShell" in git and "finestra nuova" in git, \
        "dopo winget il riavvio non chiede una finestra nuova di PowerShell"


# ---------- la frase nelle altre copie ----------

def caso_frase_ovunque(repo):
    for percorso in ("sito/index.html", "sito/installa/index.html", "sito/llms.txt", "sito/setup/index.html"):
        assert FRASE in html.unescape(leggi(repo, percorso)).replace("<wbr>", ""), f"{percorso} non cita la frase con INIZIA.md su GitHub"


def caso_inizia_github(repo):
    """INIZIA.md su GitHub e /inizia/ danno gli stessi comandi, e /inizia/ rimanda a GitHub."""
    md = leggi(repo, "INIZIA.md")
    blocchi = [b.strip() for b in re.findall(r"```\n(.*?)```", md, re.S)]
    assert set(blocchi) == COMANDI and len(blocchi) == len(COMANDI), \
        f"INIZIA.md: in più {sorted(set(blocchi) - COMANDI)}, mancano {sorted(COMANDI - set(blocchi))}"
    assert f'href="{GITHUB}"' in leggi(repo, "sito/inizia/index.html"), "/inizia/ non rimanda alla copia su GitHub"


def caso_virgolette(repo):
    for percorso in SENZA_VIRGOLETTE:
        for i, riga in enumerate(leggi(repo, percorso).splitlines(), 1):
            m = VIRGOLETTE.search(riga)
            assert not m, f"{percorso}:{i} virgoletta {m.group(0)!r}"


# ---------- la guida in cinque passi ----------

def caso_guida_cinque(repo):
    g = leggi(repo, "sito/installa/index.html")
    tappe = re.findall(r'<li class="tappa" id="tappa-(\d+)"', g)
    assert tappe == ["1", "2", "3", "4", "5"], f"tappe {tappe}, attese 1-5"
    assert "dieci passi" not in g.lower() and "un'ora" not in g, "la guida dice ancora dieci passi o un'ora"
    for js in ("sito/js/installa-1.js", "sito/js/home.js"):
        s = leggi(repo, js)
        assert "'arturo-setup-2'" in s and "TOTALE=5" in s, f"{js}: chiave o totale vecchi"
        assert "arturo-setup-1" not in s, f"{js}: chiave vecchia"
    s = leggi(repo, "sito/js/installa-1.js")
    assert "'#tappa-5'" in s and "a-mano" in s, "manca l'alias #tappa-5 verso #a-mano"


def caso_a_mano(repo):
    g = leggi(repo, "sito/installa/index.html")
    m = re.search(r'<section class="a-mano" id="a-mano".*?</section>', g, re.S)
    assert m, 'manca <section id="a-mano">'
    mano = html.unescape(m.group(0))
    # Dal 22/11/2026 la strada a mano installa il plugin: niente più clone col ciclo for x in.
    assert "claude plugin marketplace add stellakamikaze/arturo#catalogo" in mano \
        and "claude plugin install arturo@arturo" in mano, "i comandi del plugin non stanno in #a-mano"
    assert "for x in" not in mano and "git clone" not in mano, "#a-mano ha ancora il clone"
    assert "Self-Modification" in mano, "la nota Self-Modification non sta in #a-mano"
    fuori = g[:m.start()] + g[m.end():]
    assert "Git Bash" not in fuori, "Git Bash fuori da #a-mano nella guida"
    for percorso in ("sito/index.html", "sito/inizia/index.html"):
        assert "Git Bash" not in leggi(repo, percorso), f"{percorso} nomina Git Bash"
    llms = leggi(repo, "sito/llms.txt")
    i = llms.find("### A mano")
    assert i >= 0, "llms.txt: manca la sezione A mano"
    assert "Git Bash" not in llms[:i], "llms.txt nomina Git Bash prima della strada a mano"
    assert "tappa-5" not in llms and "dieci passi" not in llms, "llms.txt: #tappa-5 o dieci passi"


# ---------- la home ----------

def caso_faq_uguali(repo):
    h = leggi(repo, "sito/index.html")
    j = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', h, re.S).group(1))
    nodi = {n["@type"]: n for n in j["@graph"]}
    app = nodi["SoftwareApplication"]
    assert app["installUrl"] == "https://arturo.stellakamikaze.org/inizia/", "installUrl non è /inizia/"
    assert app["softwareRequirements"] == "Claude Code", "softwareRequirements diverso da Claude Code"
    assert app["operatingSystem"] == "macOS, Windows, Linux", "operatingSystem diverso"
    # Dal 16/11/2026 la landing a passi non ha più le domande: il JSON-LD non deve dichiararne di invisibili,
    # e le risposte che contano stanno nelle pagine che le danno (la strada a mano, cosa legge Claude).
    json_ld = [(q["name"], q["acceptedAnswer"]["text"]) for q in nodi.get("FAQPage", {}).get("mainEntity", [])]
    visibili = [(testo(s, ""), testo(r, "")) for s, r in re.findall(
        r'<details>\s*<summary>(.*?)</summary>\s*<div class="risposta">(.*?)</div>\s*</details>', h, re.S)]
    assert visibili == json_ld, f"FAQ diverse: visibili {visibili} JSON-LD {json_ld}"
    assert 'id="a-mano"' in leggi(repo, "sito/installa/index.html"), "la guida non ha più la strada a mano"
    assert "Cosa legge" in leggi(repo, "sito/privacy/index.html") or "legge" in leggi(repo, "sito/privacy/index.html"), \
        "la privacy non dice cosa legge Claude"
    assert "un'ora" not in h.lower(), "la home dice ancora un'ora"


def caso_carte(repo):
    """Dal 16/11/2026 la finestra con le carte di Installalo è uscita dalla landing. Dal 18/11/2026 la frase sta una
    volta sola, nella sezione #installa in fondo (caso_frase_in_vista), e nessuna copia porta la riga di installa.sh."""
    h = leggi(repo, "sito/index.html")
    assert '<ol class="carte"' not in h, "la landing ha ancora le carte di Installalo"
    assert h.replace("<wbr>", "").count(f">{FRASE}</pre>") == 1, "la frase da copiare non sta in un posto solo (#installa)"
    assert "curl -fsSL https://arturo.stellakamikaze.org/installa.sh" not in h, "la landing dà la riga di installa.sh"


def frase_copiabile(pezzo, ident):
    """Il testo del <pre id=ident> nel pezzo di pagina, se ha accanto il suo pulsante Copia."""
    m = re.search(r'<pre id="' + re.escape(ident) + r'">(.*?)</pre>\s*<button type="button" data-copia="'
                  + re.escape(ident) + r'">Copia</button>', pezzo, re.S)
    return testo(m.group(1), "") if m else None


def caso_frase_in_vista(repo):
    """I due passi e la frase col Copia stanno nella sezione #installa in fondo, senza schede né testo nascosto, e
    l'apertura ci porta con un link (18/11/2026: prima il perché, poi come si installa; prima stavano anche in apertura).

    Chi apre la home deve trovare i due passi e la frase col Copia senza cliccare una scheda."""
    h = leggi(repo, "sito/index.html")
    m = re.search(r'<div class="promessa">(.*?)</header>', h, re.S)
    assert m and 'href="#installa"' in m.group(1), "l'apertura non porta ai due passi (#installa)"
    m = re.search(r'<section class="sezione vuoto chiusura" id="installa".*?</section>', h, re.S)
    assert m, "manca la sezione #installa con i due passi"
    via = m.group(0)
    assert frase_copiabile(via, "c-frase") == FRASE, "manca la frase da copiare nei due passi"
    assert not re.search(r"<[^>]+\shidden[\s>=]", via), "il blocco dei due passi è nascosto"
    # Sul Mac la riga aggiunge ~/.local/bin al PATH (22/12/2026, #7546): l'installatore lo segnala e non lo fa, e su un
    # Mac nuovo `claude` nella stessa finestra dava "command not found".
    for riga in ("curl -fsSL https://claude.ai/install.sh | bash &amp;&amp; echo 'export PATH=\"$HOME/.local/bin:$PATH\"'"
                 " &gt;&gt; ~/.zshrc &amp;&amp; source ~/.zshrc", "irm https://claude.ai/install.ps1 | iex"):
        assert f">{riga}</pre>" in via, f"i due passi non dicono come si installa Claude Code: {riga}"
    for comando in ("/exit", "claude", "/setup"):
        assert f"<code>{comando}</code>" in via, f"i due passi non dicono {comando}"
    assert h.count('id="c-frase"') == 1, "id c-frase non unico"
    assert "querySelectorAll('[data-copia]')" in leggi(repo, "sito/js/home.js"), "home.js non copia ogni [data-copia]"


# ---------- server, sitemap, rimandi, pubblicazione ----------

def caso_server(repo):
    c = leggi(repo, "server/arturo-sito.conf")
    assert re.search(r"location = /inizia \{[^}]*try_files /inizia/index\.html =404;", c), "manca location = /inizia"
    # /novita/ è una pagina vera dal 17/12/2026: se torna fra i rimandi alla home, i collegamenti non portano da nessuna parte.
    rimandi = re.findall(r"location ~ (\S+) \{ return 301", c)
    assert rimandi and not any(re.search(x, "/novita/") for x in rimandi), "/novita/ rimanda alla home"
    assert any(re.search(x, "/confronto/") for x in rimandi), "/confronto/ non rimanda più alla home"
    assert "<loc>https://arturo.stellakamikaze.org/novita/</loc>" in leggi(repo, "sito/sitemap.xml"), "la sitemap non ha /novita/"
    assert 'href="novita/"' in leggi(repo, "sito/index.html"), "la home non porta alle novità"
    assert "charset utf-8;" in c and "charset_types text/plain;" in c, "manca il charset"
    assert re.search(r"location = /installa\.sh \{(?:[^{}]|\{\s*\})*?default_type text/plain;", c), "installa.sh non è text/plain"


def caso_rimandi(repo):
    s = leggi(repo, "sito/setup/index.html")
    assert 'url=../#installa' in s and 'canonical" href="https://arturo.stellakamikaze.org/"' in s, \
        "setup/ non porta ai due passi della home"
    assert "<loc>https://arturo.stellakamikaze.org/inizia/</loc>" in leggi(repo, "sito/sitemap.xml"), "la sitemap non ha /inizia/"


def caso_pubblica_punta(repo):
    p = leggi(repo, "strumenti/pubblica.sh")
    i = p.index("  prepara)")
    j = p.index("git -C \"$RADICE\" -c core.autocrlf=false archive", i)
    assert "origin/landing-v2" in p[i:j], "prepara non controlla la punta di origin/landing-v2 prima di caricare"


def caso_pagina_sola(repo):
    trovati = []
    for f in RAGGIUNGIBILI:
        for m in ASSORBITE.finditer(leggi(repo, f)):
            trovati.append(f"{f}: {m.group(0)}")
    assert not trovati, "una pagina raggiungibile porta a una pagina assorbita: " + "; ".join(trovati[:5])


# A12 (revisione del 22/11/2026): il ramo porta solo il sito, i suoi strumenti, la config del server, INIZIA.md e
# i banchi del sito. L'harness di settembre (hooks/, skills/, settings.json...) non torna: chi lo legge da qui
# trova un Arturo fermo al 16/09.
RAMO = {".github/workflows/igiene.yml", ".gitignore", "DESIGN.md", "INIZIA.md", "LICENSE", "PRODUCT.md",
        "README.md", "tests/igiene.py", "tests/test_igiene.py", "tests/test_inizia.py", "tests/test_installa.py", "tests/test_roadmap.py"}
CARTELLE_RAMO = ("sito/", "strumenti/", "server/")


def file_del_ramo(repo):
    """I file tracciati del ramo; fuori da git (le copie di --avvelena) i file della cartella."""
    if (repo / ".git").exists():
        r = subprocess.run(["git", "-C", str(repo), "ls-files"], capture_output=True, text=True, check=True)
        return [x for x in r.stdout.splitlines() if x]
    return [f.relative_to(repo).as_posix() for f in repo.rglob("*") if f.is_file()]


def caso_ramo_potato(repo):
    fuori = sorted(f for f in file_del_ramo(repo) if f not in RAMO and not f.startswith(CARTELLE_RAMO))
    assert not fuori, f"il ramo del sito porta file che non sono del sito: {fuori[:8]}"


def caso_readme(repo):
    """A12 e #6091: il README del ramo dice cos'è il ramo e dà la stessa frase d'ingresso, senza il clone."""
    r = leggi(repo, "README.md")
    assert FRASE in r, "il README del ramo non dà la frase con INIZIA.md su GitHub"
    assert "git clone" not in r, "il README del ramo insegna ancora a clonare Arturo"
    assert "ramo `dev`" in r and "ramo `main`" in r, "il README del ramo non rimanda a dev e main per il codice"


CASI = [caso_niente_nascosto, caso_comandi_pagina, caso_niente_scorciatoie, caso_parole, caso_dopo,
        caso_impostazioni_prima, caso_ingresso_persone, caso_attesa_cache, caso_windows,
        caso_frase_ovunque, caso_virgolette, caso_guida_cinque, caso_a_mano, caso_faq_uguali, caso_carte,
        caso_frase_in_vista, caso_server, caso_rimandi, caso_pubblica_punta, caso_pagina_sola, caso_inizia_github,
        caso_ramo_potato, caso_readme]

INIZIA = "sito/inizia/index.html"


def togli(da, a):
    """Un veleno che taglia il testo da `da` ad `a` compreso."""
    return lambda s: re.sub(re.escape(da) + ".*?" + re.escape(a), "", s, count=1, flags=re.S)


def sostituisci(vecchio, nuovo):
    return lambda s: s.replace(vecchio, nuovo)


# (nome, file rotto, come si rompe, caso, motivo atteso del rosso). I veleni F/R/I rimettono il testo
# di prima della review dell'ingresso (1/11/2026).
VELENI = [
    ("INIZIA.md su GitHub con un comando diverso", "INIZIA.md", sostituisci("&& echo UGUALE", "; echo UGUALE"),
     caso_inizia_github, "INIZIA.md"),
    ("/inizia/ senza il rimando a GitHub", INIZIA, sostituisci("blob/landing-v2/INIZIA.md", "blob/main/INIZIA.md"),
     caso_inizia_github, "non rimanda"),
    ("un comando in più", INIZIA, sostituisci(
        "<pre>! bash ~/.arturo-installa.sh</pre>", "<pre>! bash ~/.arturo-installa.sh</pre>\n<pre>sh ~/.arturo-installa.sh</pre>"),
     caso_comandi_pagina, "comandi diversi"),
    ("un URL diverso", INIZIA, sostituisci(
        "https://arturo.stellakamikaze.org/installa.sh -o", "https://arturo.example.org/installa.sh -o"),
     caso_comandi_pagina, "comandi diversi"),
    ("R4 resta solo il CLAUDE.md", INIZIA, lambda p: re.sub(
        r"Prima di leggere, Claude te lo dice: .*? prima che venga salvato\.",
        "Sul computer resta solo il tuo CLAUDE.md, e lo approvi tu prima che venga salvato.", p, flags=re.S),
     caso_dopo, "resta solo il CLAUDE.md"),
    ("I3 plugin restano dove sono", INIZIA, sostituisci(
        IMPOSTAZIONI_PRIMA, "Restano dove sono il tuo accesso, le tue conversazioni e i plugin."),
     caso_impostazioni_prima, "frase comune sulle impostazioni di prima"),
    ("F1 pulsante della home su inizia/", "sito/index.html", sostituisci(
        '<a class="azione azione--grande stretta" href="#installa">', '<a class="azione azione--grande stretta" href="inizia/">'),
     caso_ingresso_persone, "il pulsante principale della home non porta ai due passi"),
    ("F1 senza la riga per chi non ha Claude Code", INIZIA, togli("<p>Non hai ancora Claude Code?", "</p>\n"),
     caso_ingresso_persone, "manca la riga per chi non ha Claude Code"),
    ("F1 setup/ rimanda a inizia/", "sito/setup/index.html", sostituisci("../#installa", "../inizia/"),
     caso_rimandi, "setup/ non porta ai due passi"),
    ("F7 si ferma subito", INIZIA, sostituisci(
        "aspetta 5 minuti (GitHub si aggiorna in ritardo) e rilancia i due comandi, una volta sola. Se ancora non compare, fermati", "fermati"),
     caso_attesa_cache, "non fa aspettare 5 minuti"),
    ("F7 pubblica.sh senza confronto", "strumenti/pubblica.sh", togli("    # Il confronto di /inizia/", "    fi\n"),
     caso_attesa_cache, "pubblica.sh applica non rifà il confronto"),
    ("F2 istruzione python su Windows", INIZIA, sostituisci(
        "<li>Se lo script scrive \"possibile", "<li>Su Windows installa python3 da python.org.</li>\n<li>Se lo script scrive \"possibile"),
     caso_windows, "istruzioni su python"),
    ("F2 rilancia anche su una compromissione", INIZIA, sostituisci(
        '"possibile compromissione", fermati e avvisa la persona. ', ""),
     caso_windows, "possibile compromissione"),
    ("F2 riavvio nella stessa finestra", INIZIA, sostituisci(
        "di chiudere PowerShell, aprire una finestra nuova, scrivere <code>claude</code> e",
        "di chiudere Claude Code, riaprirlo e"),
     caso_windows, "finestra nuova"),
    ("apertura senza link ai due passi", "sito/index.html", sostituisci(
        '<a class="azione azione--grande stretta" href="#installa">', '<a class="azione azione--grande stretta" href="installa/">'),
     caso_frase_in_vista, "l'apertura non porta ai due passi"),
    ("due passi senza Claude Code per Windows", "sito/index.html", togli('<li><strong>Windows:</strong>', "</li>"),
     caso_frase_in_vista, "i due passi non dicono come si installa Claude Code"),
    ("due passi senza frase", "sito/index.html", togli('<div class="comando comando--pila"><pre id="c-frase">', "</div>"),
     caso_frase_in_vista, "manca la frase da copiare nei due passi"),
    ("F8 virgolette basse in PRODUCT.md", "PRODUCT.md", sostituisci(
        '"update automatico è acceso di default"', "\u00abupdate automatico è acceso di default\u00bb"),
     caso_virgolette, "PRODUCT.md:"),
    ("P1 la roadmap torna alla guida", "sito/roadmap/index.html", sostituisci(
        'href="../#installa">Installa</a>', 'href="../installa/">Installa</a>'),
     caso_pagina_sola, "sito/roadmap/index.html: href=\"../installa/"),
    ("P1 il generatore delle pagine torna alla guida", "strumenti/pagine/base.py", sostituisci(
        'href="../#installa">Tutti i passi</a>', 'href="../installa/">Tutti i passi</a>'),
     caso_pagina_sola, "strumenti/pagine/base.py: href=\"../installa/"),
    ("P1 llms.txt torna a una pagina assorbita", "sito/llms.txt", sostituisci(
        "https://arturo.stellakamikaze.org/#installa", "https://arturo.stellakamikaze.org/installa/"),
     caso_pagina_sola, "sito/llms.txt: https://arturo.stellakamikaze.org/installa/"),
    ("le novità tornano un rimando alla home", "server/arturo-sito.conf", sostituisci(
        "|confronto|claude-code", "|confronto|novita|claude-code"),
     caso_server, "/novita/ rimanda alla home"),
    ("F8 virgolette basse in DESIGN.md", "DESIGN.md", sostituisci(
        '"Sessione di esempio"', "\u00abSessione di esempio\u00bb"),
     caso_virgolette, "DESIGN.md:"),
    ("A12 torna un hook dell'harness", "hooks/session-start.sh", lambda s: "#!/usr/bin/env bash\n",
     caso_ramo_potato, "non sono del sito"),
    ("A12 README col clone", "README.md", sostituisci(FRASE, "git clone https://github.com/stellakamikaze/arturo ~/.claude"),
     caso_readme, "frase con INIZIA.md"),
    ("A11 su Windows solo Git", INIZIA, sostituisci(WINGET, "winget install --id Git.Git -e --source winget"),
     caso_windows, "un solo giro di winget"),
    ("A11 node con un altro giro", INIZIA, sostituisci(
        "<li>Se lo script scrive \"possibile",
        "<li>Se manca node, lancia winget install -e --id OpenJS.NodeJS.LTS e fai riaprire Claude Code.</li>\n"
        "<li>Se lo script scrive \"possibile"),
     caso_windows, "un altro giro di winget"),
]


def main():
    for flusso in (sys.stdout, sys.stderr):
        try:
            flusso.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--avvelena", action="store_true",
                    help="prova i casi su copie rotte dei file: ogni veleno deve dare rosso col suo motivo")
    a = ap.parse_args()
    repo = Path(a.repo)
    if a.avvelena:
        return avvelena(repo)
    passati = 0
    for caso in CASI:
        try:
            caso(repo)
            passati += 1
            print(f"PASS {caso.__name__}")
        except AssertionError as e:
            print(f"FAIL {caso.__name__}: {e}")
    print(f"inizia: {passati}/{len(CASI)}")
    return 0 if passati == len(CASI) else 1


def avvelena(repo):
    rossi = 0
    with tempfile.TemporaryDirectory() as t:
        for n, (nome, percorso, guasta, caso, motivo) in enumerate(VELENI):
            copia = Path(t) / str(n)
            for f in LETTI:
                (copia / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(repo / f, copia / f)
            # Un percorso fuori dalla copia è un file che il veleno aggiunge (caso_ramo_potato).
            prima = leggi(copia, percorso) if (copia / percorso).is_file() else ""
            (copia / percorso).parent.mkdir(parents=True, exist_ok=True)
            rotta = guasta(prima)
            if rotta == prima:
                print(f"GUASTO {caso.__name__} ({nome}): il veleno non cambia {percorso}")
                continue
            (copia / percorso).write_text(rotta, encoding="utf-8", newline="\n")
            try:
                caso(copia)
                print(f"VELENO VERDE {caso.__name__} ({nome})")
            except AssertionError as e:
                if motivo in str(e):
                    rossi += 1
                    print(f"FAIL {caso.__name__} ({nome}): {e}")
                else:
                    print(f"VELENO ROSSO PER UN ALTRO MOTIVO {caso.__name__} ({nome}): {e}; atteso {motivo!r}")
    print(f"inizia: {rossi}/{len(VELENI)} veleni rossi col motivo atteso (veleno)")
    return 1 if rossi == len(VELENI) else 0


if __name__ == "__main__":
    sys.exit(main())
