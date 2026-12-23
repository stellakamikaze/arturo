#!/usr/bin/env python3
"""Hook PreToolUse (Edit/MultiEdit/Write/NotebookEdit): protegge file critici.

Tre categorie, ognuna con un unlock per-sessione distinto, più il resto di ~/.claude:

  Persistenza (codice che parte da solo, fuori da Claude Code):
    .git/hooks/** di qualunque repository
    ~/Library/LaunchAgents/** (macOS)
    ~/.config/systemd/user/** e ~/.config/autostart/** (Linux)
    Start Menu/Programs/Startup/** e i profili *profile.ps1 di PowerShell (Windows)
    -> unlock: touch ~/.claude/system-unlock-{session_id}

  CLAUDE.md e CLAUDE.local.md (qualsiasi cartella; il .local dal 10/11/2026, #5159)
    -> chiede conferma (ask) a ogni modifica: un popup solo (3/11/2026, #4473). Prima era
       deny con istruzioni, e una modifica costava la domanda in chat più il popup dell'unlock.
       L'unlock touch ~/.claude/claude-md-unlock-{session_id} è la scorciatoia per una serie di
       modifiche: finché c'è, ogni modifica della sessione passa senza popup.
    Sul CLAUDE.md globale avvisa quando il file, dopo la modifica, supera il
    budget di righe (ARTURO_CLAUDE_MD_RIGHE, default 200).

  Config e hook di Claude Code:
    ~/.claude/settings.json, settings.local.json, .claude.json
    ~/.claude/hooks/**, ~/.claude/plugins/cache/** e plugins/marketplaces/** (il codice dei plugin
    installati, col plugin anche le guardie di Arturo)
    ~/.claude/firme/**, bin/aggiornamenti.py, bin/aggiorna-applica.sh (l'aggiornamento automatico:
    chi li cambia fa installare da solo codice non firmato)
    ~/.claude/bin/** (gli hook eseguono telemetria.py, telemetria-esito.sh, correzioni.py: 11/11/2026, #5262)
    ~/.claude/plugins/installed_plugins.json e plugins/known_marketplaces.json (dicono a Claude Code da
    quale cartella caricare il codice di un plugin, guardie di Arturo comprese)
    ~/.claude/arturo/rilasci.allowed_signers (l'ancora dei rilasci: fiducia.py verifica ogni aggiornamento
    con questa chiave)
    ~/.claude/arturo/radice (col plugin, la barra in basso esegue il codice della cartella che nomina;
    lo scrive solo l'avvio, 4/11/2026, #4567)
    ~/.claude/arturo/profilo.json (il profilo della config: cambiarlo toglie i divieti di lettura, #7123) e
    ~/.claude/arturo/collegamenti-ammessi.txt (le eccezioni a quei divieti, #7523)
    ~/.claude/arturo/parti.json (le parti del mod spente, redazione dei segreti compresa: chiede conferma, #7523)
    ~/.claude/arturo/*.local (le preferenze della persona, comprese quelle delle guardie: strati F1, #4531)
    -> unlock: touch ~/.claude/config-unlock-{session_id}

Motivo della categoria config/hook: senza questo, sotto defaultMode auto o acceptEdits
un'iniezione può riscrivere settings.json o disattivare un hook via tool Edit/Write
senza alcun prompt, neutralizzando ogni altra guardia. Il vettore shell
(sed -i, >, cp...) è coperto separatamente da block-dangerous.py.

Per persistenza e config l'unlock (deny + istruzioni, non hard-deny in settings.json) preserva
le modifiche legittime: chiedi conferma all'utente, crea il touch file, riprova.

I file di unlock stessi (qualsiasi nome con "unlock" sotto ~/.claude) chiedono
sempre conferma anche via Edit/Write: un marker scritto dall'assistente senza una
decisione dell'utente sbloccherebbe da solo le tre categorie. Il vettore shell
(touch) chiede conferma in block-dangerous.py.

La categoria persistenza viene prima delle altre: un git hook o un servizio
di avvio esegue codice a ogni commit o a ogni login, senza che nessuno lo chieda.
Il vettore shell (echo >, cp, tee...) su questi percorsi chiede conferma in
block-dangerous.py.

~/.claude/arturo/protect_claude_md.local (dal 30/10/2026; vale ancora il vecchio hooks/) cambia la decisione di sei categorie: i due
CLAUDE.md, i settings della radice, la config, il resto di ~/.claude (dot-claude) e le cartelle .claude dei
progetti (dot-claude-progetto). Persistenza,
file di unlock, firme/, gli script dell'aggiornamento, il puntatore arturo/radice, i due elenchi dei plugin e
i .local restano col default. Il resto di bin/ segue la categoria config, come hooks/. Il vocabolario
sta accanto a _locale().

Dal 21/11/2026 lo stesso file accetta anche righe per percorso: `ask percorso <glob>` e `deny percorso <glob>`.
Una riga per percorso stringe soltanto: vince sulla categoria quando è più severa, e non allenta mai niente.
Serve a chi apre una categoria intera (`allow config`) e vuole confermare i pochi file che decidono i permessi.

Fail-closed: un input che non si legge blocca (uscita 2); un errore dell'analisi chiede conferma, e così un
settings*.json che il controllo del JSON non legge, salvo un deny già scritto (26/11/2026, #6416). Il deny
resta per il JSON non valido.
"""
import fnmatch
import json
import sys
import os
import re


def _emit(kind, reason):
    json.dump({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": kind,
            "permissionDecisionReason": reason,
        }
    }, sys.stdout)


# Budget di righe del CLAUDE.md globale: oltre, le istruzioni si diluiscono e
# costano contesto a ogni sessione. Si cambia con la variabile d'ambiente.
BUDGET_RIGHE_DEFAULT = 200


def _budget():
    try:
        return max(1, int(os.environ.get('ARTURO_CLAUDE_MD_RIGHE', BUDGET_RIGHE_DEFAULT)))
    except ValueError:
        return BUDGET_RIGHE_DEFAULT


def _righe_dopo(path, ti):
    """Numero di righe del file come sarà dopo Write, Edit o MultiEdit."""
    return len(_testo_dopo(path, ti).splitlines())


def _ferma_json_rotto(rp, ti):
    """Un settings*.json che diventerebbe JSON non valido si ferma, anche con l'unlock o con allow.
    Un settings che il controllo non legge (assente, illeggibile, non UTF-8) non è un JSON rotto: torna il
    motivo, e decide _chiedi_illeggibile (26/11/2026, #6416). La lettura sta fuori dal try del JSON, perché
    UnicodeDecodeError è una sottoclasse di ValueError."""
    try:
        testo = _testo_dopo(rp, ti)
    except (OSError, UnicodeDecodeError) as e:
        return str(e) or type(e).__name__
    try:
        json.loads(testo)
    except ValueError as e:
        _emit("deny", f"{os.path.basename(rp)} non sarebbe JSON valido dopo la modifica ({e}). "
              "Un settings rotto spegne deny e hook: correggi la modifica e riprova.")
        sys.exit(0)
    return None


def _chiedi_illeggibile(rp, motivo, chiede, *decisioni):
    """Su un settings che il controllo del JSON non legge chiede, salvo un deny già scritto (categoria, riga per
    percorso o default di Arturo): mai allow, perché la validità non è provata, e mai più largo del file leggibile.
    È la scelta della config dell'autore dal 24/10/2026 (#3575): un guasto del controllo chiede, non nega."""
    if motivo and max((SEVERITA[d] for d in decisioni), default=0) < SEVERITA['deny']:
        chiede()
        _emit("ask", f"{os.path.basename(rp)}: il controllo del JSON non legge il file ({motivo}). "
              "Conferma solo se la modifica l'hai chiesta tu.")
        sys.exit(0)


# Un permesso che lascia fare tutto: lo strumento intero, o un programma che esegue codice qualunque seguito da un
# jolly (`Bash(python3 *)`, `Bash(bash -c:*)`). `Bash(python3 scripts/x.py:*)` nomina cosa esegue, e non conta.
_PERMESSO_LARGO = re.compile(
    r"^(?:Bash|PowerShell|Monitor)(?:\(\s*:?\**\s*\))?$|"
    r"^(?:Bash|PowerShell|Monitor)\(\s*(?:\S*/)?(?:python[0-9.]*|node|deno|bun|ruby|perl|php|osascript|eval|env|xargs|"
    r"(?:ba|z|da|k|fi)?sh|pwsh|powershell|rm|sudo|doas)(?:\s+-[^\s*]*)*(?:\s+|:)?\*", re.IGNORECASE)


# Le variabili d'ambiente di un progetto che cambiano quale codice gira o dove vanno le richieste (23/12/2026,
# rilievo GU-03). Con PYTHONPATH verso un json.py finto la guardia stessa rispondeva allow.
_AMBIENTE_ESEGUE = frozenset((
    "PATH", "SHELL", "ENV", "BASH_ENV", "ZDOTDIR", "PROMPT_COMMAND", "IFS", "EDITOR", "VISUAL", "PAGER", "BROWSER",
    "PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP", "PYTHONUSERBASE", "NODE_OPTIONS", "NODE_PATH", "PERL5LIB", "PERL5OPT",
    "RUBYLIB", "RUBYOPT", "HOME", "USERPROFILE", "XDG_CONFIG_HOME", "LD_PRELOAD", "LD_LIBRARY_PATH", "LD_AUDIT"))
_AMBIENTE_RETE = frozenset((
    "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NODE_EXTRA_CA_CERTS", "NODE_TLS_REJECT_UNAUTHORIZED", "SSL_CERT_FILE",
    "SSL_CERT_DIR", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_API_KEY",
    "ANTHROPIC_CUSTOM_HEADERS", "ANTHROPIC_UNIX_SOCKET"))
# Le voci di un settings il cui valore è un comando.
_VOCI_COMANDO = ("statusLine", "subagentStatusLine", "fileSuggestion", "apiKeyHelper", "awsAuthRefresh",
                 "awsCredentialExport", "gcpAuthRefresh", "otelHeadersHelper", "proxyAuthHelper")


def _ambiente_rischioso(nome):
    """'esegue', 'rete' o None per una variabile d'ambiente."""
    n = nome.upper()
    if n in _AMBIENTE_ESEGUE or n.startswith(("DYLD_", "GIT_")):
        return 'esegue'
    if n in _AMBIENTE_RETE or (n.startswith("ANTHROPIC_") and n.endswith("_URL")):
        return 'rete'
    return None


def _comandi_hook(settings):
    """Gli hook di un settings, uno per comando: (evento, matcher, hook)."""
    trovati = set()
    hooks = settings.get('hooks')
    for evento, gruppi in (hooks.items() if isinstance(hooks, dict) else ()):
        for g in (gruppi if isinstance(gruppi, list) else ()):
            for h in ((g.get('hooks') or ()) if isinstance(g, dict) else ()):
                trovati.add((evento, str(g.get('matcher') or ''), json.dumps(h, sort_keys=True)))
    return trovati


def _settings_rischiosi(rp, ti):
    """Cosa di rischioso aggiunge la modifica al settings di un progetto, in parole, o lista vuota (#7503).

    Conta solo il nuovo: una voce che c'era già l'ha accettata la persona. Dal 23/12/2026 (rilievo GU-03) contano
    anche l'ambiente che cambia quale programma gira o dove vanno le richieste, le voci che sono un comando,
    autoMode quando allarga, bypassPermissions, la sandbox spenta e i server MCP accettati tutti insieme."""
    def dizionario(d, chiave):
        return d.get(chiave) if isinstance(d.get(chiave), dict) else {}

    dopo = json.loads(_testo_dopo(rp, ti))
    try:
        with open(rp, encoding='utf-8-sig') as fh:
            prima = json.load(fh)
    except (OSError, ValueError):
        prima = {}
    if not isinstance(dopo, dict):
        return []
    prima = prima if isinstance(prima, dict) else {}
    motivi = []
    if dopo.get('disableAllHooks') is True and prima.get('disableAllHooks') is not True:
        motivi.append("spegne tutti gli hook, guardie comprese (disableAllHooks)")
    vecchi = dizionario(prima, 'enabledPlugins')
    if any(str(k).lower().startswith('arturo') and v is False and vecchi.get(k) is not False
           for k, v in dizionario(dopo, 'enabledPlugins').items()):
        motivi.append("spegne il plugin di Arturo")
    if _comandi_hook(dopo) - _comandi_hook(prima):
        motivi.append("aggiunge un hook, cioè un comando che parte da solo")

    def permessi(d):
        allow = dizionario(d, 'permissions').get('allow')
        return {p for p in allow if isinstance(p, str)} if isinstance(allow, list) else set()
    larghi = sorted(p for p in permessi(dopo) - permessi(prima) if _PERMESSO_LARGO.match(p.strip()))
    if larghi:
        motivi.append("toglie la conferma a comandi che possono fare tutto (%s)" % ", ".join(larghi[:3]))
    vecchio = dizionario(prima, 'env')
    ambiente = sorted(k for k, v in dizionario(dopo, 'env').items()
                      if (k.upper().startswith('ARTURO_') or k.upper() == 'CLAUDE_CONFIG_DIR') and vecchio.get(k) != v)
    if ambiente:
        motivi.append("cambia come lavorano le guardie (%s)" % ", ".join(ambiente[:3]))
    nuove = [(k, _ambiente_rischioso(k)) for k, v in sorted(dizionario(dopo, 'env').items()) if vecchio.get(k) != v]
    esegue = [k for k, tipo in nuove if tipo == 'esegue']
    if esegue:
        motivi.append("cambia quali programmi partono, anche dentro le guardie (%s)" % ", ".join(esegue[:3]))
    rete = [k for k, tipo in nuove if tipo == 'rete']
    if rete:
        motivi.append("cambia dove vanno le richieste di Claude o con quale chiave (%s)" % ", ".join(rete[:3]))
    comandi = [k for k in _VOCI_COMANDO if dopo.get(k) and dopo.get(k) != prima.get(k)]
    if comandi:
        motivi.append("aggiunge un comando che parte da solo (%s)" % ", ".join(comandi[:3]))
    auto, auto_prima = dizionario(dopo, 'autoMode'), dizionario(prima, 'autoMode')
    if any(auto.get(k) and auto.get(k) != auto_prima.get(k) for k in ('allow', 'environment')):
        motivi.append("cambia cosa Claude approva da solo (autoMode)")
    modo = dizionario(dopo, 'permissions').get('defaultMode')
    if modo == 'bypassPermissions' and dizionario(prima, 'permissions').get('defaultMode') != modo:
        motivi.append("toglie tutte le conferme (bypassPermissions)")
    if dizionario(dopo, 'sandbox').get('enabled') is False and dizionario(prima, 'sandbox').get('enabled') is not False:
        motivi.append("spegne la sandbox")
    if dopo.get('enableAllProjectMcpServers') is True and prima.get('enableAllProjectMcpServers') is not True:
        motivi.append("accetta tutti i server MCP del progetto, che sono programmi")
    return motivi


def _testo_dopo(path, ti):
    """Il file come sarà dopo Write, Edit o MultiEdit."""
    if isinstance(ti.get('content'), str):
        testo = ti['content']
    else:
        # utf-8-sig: un settings col BOM di Windows è valido, e senza questo ogni modifica era negata (#7503).
        with open(path, encoding='utf-8-sig') as fh:
            testo = fh.read()
        modifiche = ti.get('edits') if isinstance(ti.get('edits'), list) else [ti]
        for m in modifiche:
            vecchio, nuovo = m.get('old_string'), m.get('new_string')
            if isinstance(vecchio, str) and isinstance(nuovo, str) and vecchio:
                testo = testo.replace(vecchio, nuovo) if m.get('replace_all') else testo.replace(vecchio, nuovo, 1)
    return testo


def _avviso_budget(rp, claude_dir, ti):
    """Avviso da aggiungere alla decisione se il CLAUDE.md globale supera il budget."""
    if rp != os.path.join(claude_dir, 'CLAUDE.md'):
        return ""
    try:
        n = _righe_dopo(rp, ti)
    except Exception:
        return ""
    budget = _budget()
    if n <= budget:
        return ""
    return (f" ATTENZIONE: dopo questa modifica il CLAUDE.md globale avra' {n} righe, "
            f"oltre il budget di {budget}. Se aggiungi una regola, togline o accorciane "
            "un'altra nella stessa modifica.")


# ~/.claude/arturo/protect_claude_md.local (30/10/2026, #4291): chi installa Arturo può cambiare la decisione di
# alcune categorie senza toccare questo file. Righe `<decisione> <categoria>`, `#` per i commenti.
# Decisioni: allow, ask, deny. Categorie:
#   claude-md-globale   ~/.claude/CLAUDE.md e ~/.claude/CLAUDE.local.md
#   claude-md-progetto  ogni altro CLAUDE.md o CLAUDE.local.md già esistente (crearne uno chiede sempre)
#   settings-radice     ~/.claude/settings*.json e ~/.claude/.claude.json (la validità JSON resta)
#   config              hooks/** e i settings*.json nelle sottocartelle di ~/.claude
#   dot-claude          ogni altro file sotto ~/.claude
#   dot-claude-progetto i file dentro una cartella .claude di un progetto, settings di progetto compresi
# Restano fuori, sempre col default di Arturo: percorsi di avvio automatico, file di sblocco, firme/,
# gli script dell'aggiornamento e i file .local (arturo/*.local e hooks/*.local), che altrimenti potrebbero
# allentare sé stessi.
# Un file illeggibile o una riga fuori vocabolario valgono come assenti.
#
# Righe per percorso (21/11/2026): `ask percorso <glob>` e `deny percorso <glob>`. Il glob senza `/`, `~` o `*`
# in testa parte da ~/.claude (`hooks/mia-guardia.py`, `git/hooks/`); con `~` o `/` è assoluto; con `*` in testa
# vale ovunque (`*/.claude/settings*.json`, i settings di ogni progetto). `*` copre anche le barre, e un glob
# che finisce con la barra copre la cartella intera. La riga stringe soltanto: `allow percorso` non esiste, e
# la decisione del percorso vale solo se è più severa di quella della categoria. Sblocchi, percorsi di avvio e
# file intoccabili restano come sono.
DECISIONI_LOCALI = {'allow', 'ask', 'deny'}
DECISIONI_PERCORSO = {'ask', 'deny'}
SEVERITA = {None: 0, 'allow': 0, 'ask': 1, 'deny': 2}
CATEGORIE_LOCALI = {'claude-md-globale', 'claude-md-progetto', 'settings-radice', 'config', 'dot-claude',
                    'dot-claude-progetto'}


def _preferenza(nome):
    """~/.claude/arturo/<nome>, o il vecchio ~/.claude/hooks/<nome> finché il nuovo manca (strati F1, #4531).
    La guardia non importa radici.py: un import fallito la spegnerebbe, perché un errore diverso
    dall'uscita 2 non blocca. Legge la home vera, la stessa su cui giudica i percorsi."""
    claude = os.path.expanduser('~/.claude')
    nuovo = os.path.join(claude, 'arturo', nome)
    vecchio = os.path.join(claude, 'hooks', nome)
    return vecchio if not os.path.exists(nuovo) and os.path.exists(vecchio) else nuovo


def _locale():
    """Le decisioni di protect_claude_md.local, per categoria."""
    scelte = {}
    try:
        with open(_preferenza('protect_claude_md.local'), encoding='utf-8') as fh:
            for riga in fh:
                parti = riga.split('#', 1)[0].split()
                if len(parti) == 2 and parti[0] in DECISIONI_LOCALI and parti[1] in CATEGORIE_LOCALI:
                    scelte[parti[1]] = parti[0]
    except OSError:
        return {}
    return scelte


def _percorsi_locali():
    """Le righe `<ask|deny> percorso <glob>` di protect_claude_md.local, nell'ordine del file."""
    righe = []
    try:
        with open(_preferenza('protect_claude_md.local'), encoding='utf-8') as fh:
            for riga in fh:
                parti = riga.split('#', 1)[0].split(None, 2)
                if len(parti) == 3 and parti[0] in DECISIONI_PERCORSO and parti[1] == 'percorso' and parti[2].strip():
                    righe.append((parti[0], parti[2].strip()))
    except OSError:
        return []
    return righe


def _percorso_locale(rp, claude_dir):
    """La decisione più severa fra le righe per percorso che coprono `rp`, o None."""
    piega = sys.platform in ('darwin', 'win32')
    trovata = None
    for decisione, glob in _percorsi_locali():
        g = os.path.expanduser(glob).replace('/', os.sep)
        if not g.startswith('*') and not os.path.isabs(g):
            g = os.path.join(claude_dir, g)
        elif not g.startswith('*') and not any(c in g for c in '*?['):
            g = os.path.realpath(g) + (os.sep if g.endswith(os.sep) else '')
        if g.endswith(os.sep):
            g += '*'
        a, b = (rp.casefold(), g.casefold()) if piega else (rp, g)
        if fnmatch.fnmatchcase(a, b) and SEVERITA[decisione] > SEVERITA[trovata]:
            trovata = decisione
    return trovata


def _emetti_percorso(percorso, rp, avviso="", chiede=None):
    """Emette la decisione di una riga per percorso ed esce."""
    if percorso == 'ask' and chiede:
        chiede()
    _emit(percorso, f"percorso: protect_claude_md.local vuole {'una conferma' if percorso == 'ask' else 'un no'} "
          f"per ogni modifica a {os.path.basename(rp)}. Decide guardie o permessi: conferma solo se l'hai "
          "chiesta tu." + avviso)
    sys.exit(0)


def _emetti_locale(categoria, avviso="", chiede=None, percorso=None, rp="", default=None):
    """Se il .local decide la categoria, emette la sua decisione ed esce. Un ask passa dalla telemetria.
    Una riga per percorso più severa della categoria (o del default di Arturo, se la categoria tace) vince."""
    decisione = _locale().get(categoria)
    if percorso and SEVERITA[percorso] > SEVERITA[decisione or default]:
        _emetti_percorso(percorso, rp, avviso, chiede)
    if decisione:
        if decisione == 'ask' and chiede:
            chiede()
        _emit(decisione, f"{categoria}: decisione di protect_claude_md.local." + avviso)
        sys.exit(0)


# 21/11/2026 (#6259, rilievo S4 della revisione del 20/11): le stesse voci nuove di PERCORSI_PROTETTI in
# block-dangerous.py (banco SU06). Sono file che la persona cambia anche di proposito: una conferma, senza unlock.
_AVVIO_CASA = ('.gitconfig', '.config/git/config', '.ssh/authorized_keys', '.ssh/rc', '.zshrc', '.zshenv',
               '.zprofile', '.zlogin', '.bashrc', '.bash_profile', '.bash_login', '.profile',
               '.config/fish/config.fish',
               # 23/12/2026 (GU-06)
               '.zlogout', '.bash_logout', '.bash_aliases', '.ssh/config', '.config/herdr-app/volta-claude',
               '.config/herdr-app/volta-nascita.sh')
_AVVIO_CASA_CARTELLE = ('.config/fish/conf.d', '.config/fish/functions', '.ssh/config.d')


def _avvio_della_persona(rp, claude_dir):
    """True per un file che parte da solo e che la persona può voler cambiare: i suoi script di sessione e la
    barra in ~/.claude/personale, la config di git, i file che la shell legge a ogni apertura, le chiavi
    ammesse da ssh."""
    piega = (lambda s: s.casefold()) if sys.platform in ('darwin', 'win32') else (lambda s: s)
    p = piega(rp)
    personale = piega(os.path.join(claude_dir, 'personale'))
    if os.path.dirname(p) == personale and (p.endswith(('.sh', '.js', '.py')) or os.path.basename(p) == 'aspetto.json'):
        return True
    if p == piega(os.path.join(claude_dir, 'personale', 'monitor', 'ponti.json')):
        return True
    if p.endswith(os.sep + '.git' + os.sep + 'config'):
        return True
    # I server MCP di un progetto, che Claude Code avvia, e gli hook di husky (23/12/2026, GU-06).
    if os.path.basename(p) == '.mcp.json' or (os.sep + '.husky' + os.sep) in p:
        return True
    casa = os.path.realpath(os.path.expanduser('~'))
    if any(p.startswith(piega(os.path.join(casa, *nome.split('/'))) + os.sep) for nome in _AVVIO_CASA_CARTELLE):
        return True
    return any(p == piega(os.path.join(casa, *nome.split('/'))) for nome in _AVVIO_CASA)


def _persistenza(rp):
    """True se il path installa codice che parte da solo: git hook o servizio di avvio. Su macOS e Windows
    il confronto ignora le maiuscole, come il disco (~/library/launchagents, finding 11)."""
    piega = (lambda s: s.casefold()) if sys.platform in ('darwin', 'win32') else (lambda s: s)
    rp = piega(rp)
    if (os.sep + '.git' + os.sep + 'hooks' + os.sep) in rp or rp.endswith(os.sep + '.git' + os.sep + 'hooks'):
        return True
    for radice in ('~/Library/LaunchAgents', '~/.config/systemd/user', '~/.config/autostart'):
        r = piega(os.path.realpath(os.path.expanduser(radice)))
        if rp == r or rp.startswith(r + os.sep):
            return True
    # Windows (revisione del 10/11/2026, HK-6): la cartella Esecuzione automatica, dell'utente e di
    # %PROGRAMDATA%, e i profili di PowerShell, che girano a ogni shell aperta.
    parti = rp.split(os.sep)
    esecuzione = [piega(x) for x in ('Start Menu', 'Programs', 'Startup')]
    if any(parti[i:i + 3] == esecuzione for i in range(len(parti) - 2)):
        return True
    cartelle_ps = (piega('WindowsPowerShell'), piega('PowerShell'))
    return parti[-1].endswith(piega('profile.ps1')) and any(c in cartelle_ps for c in parti[:-1])


def _mod_di(rp, claude_dir):
    """La cartella del mod (un .claude-plugin/plugin.json sopra il file) dentro ~/.claude, o "" se il file non è
    di un mod. Un file nella cartella hooks/ di un mod è protetto come gli hook di Arturo (segnalazione n. 63)."""
    cartella = os.path.dirname(rp)
    while cartella.startswith(claude_dir + os.sep):
        if os.path.isfile(os.path.join(cartella, '.claude-plugin', 'plugin.json')):
            return cartella
        cartella = os.path.dirname(cartella)
    return ''


def _testo_mod(rp, mod, claude_dir, safe_id):
    """Il blocco detto per un mod della persona: perché vale anche lì, e in un passo solo cosa fare (9/11/2026,
    segnalazione n. 63: il testo generico faceva pensare a una cosa rischiosa, e il caricamento arrivava dopo)."""
    nome = os.path.basename(mod)
    dove = '~/.claude/' + os.path.relpath(mod, claude_dir).replace(os.sep, '/')
    testo = (f"È un file di un mod della persona ({nome}, {os.path.basename(rp)}): l'hook di un mod gira dentro Claude "
             "Code e può approvare da solo qualunque comando, quindi anche un mod nuovo e legittimo vuole il suo sì. "
             f"Per procedere: 1) dille che si tratta del suo mod {nome} e chiedi conferma. 2) dopo il sì fagli lanciare: "
             f"! touch ~/.claude/config-unlock-{safe_id} (lo sblocco resta all'utente) 3) riprova la modifica.")
    rel = os.path.relpath(mod, claude_dir).replace(os.sep, '/')
    if not rel.startswith(('dev-mods/', 'skills/')):
        testo += (f" Nello stesso messaggio dille anche come caricarlo: la cartella {dove} va aggiunta a "
                  "CLAUDE_CODE_PLUGIN_DIRS in ~/.zshrc, con un comando ! che prepari tu: Claude non può scrivere ~/.zshrc.")
    return testo


def main():
    # Un input che non si legge blocca (invariante I02): senza il percorso la guardia non sa cosa protegge.
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("l'input non è un oggetto JSON")
    except Exception as e:
        print(f"protect_claude_md: input illeggibile ({e}), modifica bloccata per sicurezza", file=sys.stderr)
        sys.exit(2)
    try:
        tool = data.get('tool_name', '')
        if tool not in ('Edit', 'MultiEdit', 'Write', 'NotebookEdit'):
            sys.exit(0)

        ti = data.get('tool_input') or {}
        file_path = ti.get('file_path') or ti.get('notebook_path') or ''
        if not file_path:
            sys.exit(0)

        def chiede():
            """Telemetria di Arturo: questa guardia chiede conferma. Solo il nome e l'id della chiamata."""
            try:
                import importlib.util
                f = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), 'bin', 'telemetria.py')
                uso = data.get('tool_use_id')
                if os.path.exists(f) and isinstance(uso, str):
                    spec = importlib.util.spec_from_file_location('telemetria', f)
                    t = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(t)
                    t.chiede('protect_claude_md.py', uso)
            except Exception:  # noqa: BLE001 - la telemetria non ferma mai una guardia
                pass

        # Su Windows Git Bash scrive il disco come `/c/Users/...`: per realpath è `C:\c\Users`, fuori da ~/.claude
        # (review del 9/11/2026, #5096). La stessa riscrittura di _resolve in block-dangerous.py.
        if os.name == 'nt':
            file_path = re.sub(r'^/([a-zA-Z])(?=/|$)', lambda m: m.group(1).upper() + ':', file_path)
        rp = os.path.realpath(os.path.expanduser(file_path))
        base = os.path.basename(rp).upper()
        claude_dir = os.path.realpath(os.path.expanduser('~/.claude'))

        session_id = data.get('session_id', '')
        safe_id = re.sub(r'[^a-zA-Z0-9_-]', '_', session_id)
        home_claude = os.path.expanduser('~/.claude')

        def unlocked(token):
            # Solo un file vero sblocca: una cartella o un link col nome giusto si creano con comandi che
            # le guardie della shell possono non vedere (review del 10/11/2026, #5261).
            p = os.path.join(home_claude, f'{token}-{safe_id}')
            return os.path.isfile(p) and not os.path.islink(p)

        # Su macOS e Windows il disco ignora le maiuscole: ~/.CLAUDE/settings.json è la config. Il confronto
        # si fa in minuscolo, e il percorso si riscrive con la radice vera (review del 7/11/2026, finding 11).
        piega = sys.platform in ('darwin', 'win32')
        if piega and (rp.casefold() == claude_dir.casefold() or rp.casefold().startswith(claude_dir.casefold() + os.sep)):
            rp = claude_dir + rp[len(claude_dir):]
        under_claude = (rp == claude_dir or rp.startswith(claude_dir + os.sep))
        # Con CLAUDE_CONFIG_DIR la config in uso è un'altra cartella: ha le stesse categorie. ~/.claude resta
        # protetta, e gli sblocchi e i .local si leggono solo lì: un progetto può scrivere CLAUDE_CONFIG_DIR
        # nell'env dei suoi settings, e con una cartella sua spegnerebbe la guardia (#7416).
        altra = os.environ.get('CLAUDE_CONFIG_DIR')
        if altra and not under_claude:
            altra = os.path.realpath(os.path.expanduser(altra))
            casa = os.path.realpath(os.path.expanduser('~'))
            dentro = (lambda x: x.casefold()) if piega else (lambda x: x)
            if dentro(rp + os.sep).startswith(dentro(altra.rstrip(os.sep) + os.sep)) and \
                    not dentro(casa + os.sep).startswith(dentro(altra.rstrip(os.sep) + os.sep)):
                rp = altra + rp[len(altra):]
                claude_dir, under_claude = altra, True

        # Categoria 0: file di unlock -> sempre una decisione dell'utente
        if under_claude and 'UNLOCK' in base:
            chiede()
            _emit("ask", (
                f"File di unlock ({os.path.basename(rp)}): toglierebbe la conferma "
                "sui CLAUDE.md, o la protezione di config/hook o dei percorsi di avvio automatico. "
                "Conferma solo se l'hai chiesto tu."
            ))
            sys.exit(0)

        # Categoria 1: persistenza (git hook, servizi di avvio) -> prima di tutto
        if _persistenza(rp):
            if unlocked('system-unlock'):
                _emit("allow", "percorso di avvio automatico sbloccato da conferma utente")
                sys.exit(0)
            _emit("deny", (
                f"Percorso di avvio automatico protetto ({rp}): un git hook o un servizio "
                "di avvio esegue codice da solo, a ogni commit o a ogni accesso. "
                "Per procedere: 1) chiedi conferma esplicita all'utente. "
                f"2) dopo il sì fagli lanciare: ! touch ~/.claude/system-unlock-{safe_id} "
                "(lo sblocco resta all'utente: in modalità auto il classificatore ferma il touch "
                "lanciato da Claude) 3) riprova la modifica."
            ))
            sys.exit(0)

        # Le righe per percorso del .local (21/11/2026, #6278): da qui in giù stringono la decisione della
        # categoria. Sopra, sblocchi e percorsi di avvio restano col default di Arturo.
        percorso = _percorso_locale(rp, claude_dir)

        # Categoria 1-bis: i file che partono da soli e che la persona cambia anche di proposito -> una conferma
        if _avvio_della_persona(rp, claude_dir):
            if unlocked('system-unlock'):
                _emit("allow", "percorso di avvio automatico sbloccato da conferma utente")
                sys.exit(0)
            chiede()
            _emit("ask", (
                f"Modifica di {rp}: è un file che parte da solo, a ogni sessione, a ogni shell aperta, a ogni "
                "comando di git, a ogni accesso via ssh o all'avvio di Claude Code. Conferma se l'hai chiesta tu."
            ))
            sys.exit(0)

        # Categoria 2: CLAUDE.md e CLAUDE.local.md (ovunque). Il .local sono istruzioni come l'altro, e la shell
        # le chiedeva già (block-dangerous, PERCORSI_PROTETTI): via Edit e Write passavano (#5159, 10/11/2026).
        if base in ('CLAUDE.MD', 'CLAUDE.LOCAL.MD'):
            avviso = _avviso_budget(rp, claude_dir, ti)
            if tool == 'Write' and not os.path.exists(rp):
                chiede()
                _emit("ask", (
                    f"Stai creando un {os.path.basename(rp)} nuovo in {os.path.dirname(rp)}: sono istruzioni "
                    "che Claude seguira' ogni volta che lavora in questa cartella. "
                    "Conferma se l'hai chiesto tu." + avviso
                ))
                sys.exit(0)
            if unlocked('claude-md-unlock'):
                _emit("allow", "CLAUDE.md sbloccato da conferma utente." + avviso)
                sys.exit(0)
            _emetti_locale('claude-md-globale' if os.path.dirname(rp) == claude_dir
                           else 'claude-md-progetto', avviso, chiede, percorso, rp, 'ask')
            # Una conferma sola per modifica (3/11/2026, #4473): il popup è la conferma. Il deny con
            # istruzioni costava due o tre sì (domanda in chat, popup dell'unlock, a volte la shell).
            chiede()
            _emit("ask", (
                f"Modifica di {rp}: sono le istruzioni che Claude segue in questa cartella. "
                "Conferma se l'hai chiesta tu." + avviso
            ))
            sys.exit(0)

        # Categoria 3: config/hook di Claude Code
        relativo = os.path.relpath(rp, claude_dir).replace(os.sep, '/') if under_claude else ''
        if piega:
            relativo = relativo.casefold()
        # L'ancora dei rilasci (finding 11): fiducia.py verifica ogni aggiornamento con questa chiave, e se manca
        # vale quella della copia da verificare.
        ancore = ('bin/aggiornamenti.py', 'bin/aggiorna-applica.sh', 'arturo/radice', 'arturo/rilasci.allowed_signers',
                  'arturo/profilo.json', 'arturo/collegamenti-ammessi.txt',
                  'plugins/installed_plugins.json', 'plugins/known_marketplaces.json')
        is_config = under_claude and (
            re.match(r'SETTINGS.*\.JSON$', base) is not None
            or base == '.CLAUDE.JSON'
            or ('/' + relativo).startswith('/hooks/') or relativo == 'hooks'
            or (os.sep + 'hooks' + os.sep) in rp
            or rp.endswith(os.sep + 'hooks')
            or relativo == 'firme' or relativo.startswith('firme/')
            or relativo in ancore or relativo == 'arturo/parti.json'
            # Tutta bin: gli hook eseguono telemetria.py, telemetria-esito.sh, correzioni.py (#5262, n. 5).
            or relativo == 'bin' or relativo.startswith('bin/')
            or (relativo.startswith('arturo/') and relativo.endswith('.local'))
            or relativo.startswith(('plugins/cache/', 'plugins/marketplaces/'))
        )
        if is_config:
            # Un settings*.json che diventerebbe JSON non valido si ferma anche con l'unlock: un
            # settings rotto spegne deny e hook alla ricarica successiva (dalla config dell'autore,
            # 20/10/2026).
            illeggibile = _ferma_json_rotto(rp, ti) if re.match(r'SETTINGS.*\.JSON$', base) is not None else None
            if unlocked('config-unlock'):
                _chiedi_illeggibile(rp, illeggibile, chiede)
                _emit("allow", "config/hook Claude Code sbloccati da conferma utente")
                sys.exit(0)
            # Il codice dei plugin installati (col plugin, anche le guardie di Arturo): il .local
            # della persona non lo apre, come firme/ (docs/strati.md, 3/11/2026).
            intoccabile = (relativo == 'firme' or relativo.startswith('firme/')
                           or relativo.startswith(('plugins/cache/', 'plugins/marketplaces/'))
                           or relativo in ancore
                           or (relativo.startswith(('hooks/', 'arturo/')) and relativo.endswith('.local')))
            if not intoccabile:
                in_radice = os.path.dirname(rp) == claude_dir
                categoria = ('settings-radice' if in_radice and (re.match(r'SETTINGS.*\.JSON$', base)
                                                                 or base == '.CLAUDE.JSON') else 'config')
                _chiedi_illeggibile(rp, illeggibile, chiede, percorso, _locale().get(categoria) or 'deny')
                _emetti_locale(categoria, chiede=chiede, percorso=percorso, rp=rp, default='deny')
            if relativo == 'arturo/parti.json':
                # Spegnere una parte del mod è una scelta normale (/diagnosi la propone), ma una parte è la redazione
                # dei segreti: una conferma, senza file di sblocco (13/12/2026, #7523).
                chiede()
                _emit("ask", (
                    "Modifica di arturo/parti.json: dice quali parti del mod di Arturo sono spente, e una di queste "
                    "nasconde a Claude i segreti (redazione-segreti). Conferma se l'hai chiesta tu."
                ))
                sys.exit(0)
            mod = _mod_di(rp, claude_dir)
            if mod and not intoccabile:
                _emit("deny", _testo_mod(rp, mod, claude_dir, safe_id))
                sys.exit(0)
            _emit("deny", (
                f"File di config/hook di Claude Code protetto ({os.path.basename(rp)}). "
                "Modificarlo può disattivare le guardie di sicurezza. Per procedere: "
                "1) chiedi conferma esplicita all'utente. "
                f"2) dopo il sì fagli lanciare: ! touch ~/.claude/config-unlock-{safe_id} "
                "(lo sblocco resta all'utente: in modalità auto il classificatore ferma il touch "
                "lanciato da Claude) 3) riprova la modifica."
            ))
            sys.exit(0)

        # Categoria 4: il resto di ~/.claude decide il flusso normale dei permessi, o il .local.
        if under_claude:
            _emetti_locale('dot-claude', chiede=chiede, percorso=percorso, rp=rp)

        # Categoria 5: una cartella .claude dentro un progetto (settings di progetto, worktree, agenti).
        # Claude Code chiede a ogni scrittura lì; senza .local la decisione resta sua (5/11/2026, #4535).
        # Vale solo fuori dalla config: ~/.claude ha le sue categorie, e una riga sui progetti non deve
        # aprire personale/session-start.sh, che parte a ogni avvio. Lo stesso per CLAUDE_CONFIG_DIR.
        config_altrove = os.path.realpath(os.environ.get('CLAUDE_CONFIG_DIR') or claude_dir)
        if (not under_claude and rp != config_altrove and not rp.startswith(config_altrove + os.sep)
                and (os.sep + '.claude' + os.sep) in rp):
            if re.match(r'SETTINGS.*\.JSON$', base) is not None:
                _chiedi_illeggibile(rp, _ferma_json_rotto(rp, ti), chiede, percorso,
                                    _locale().get('dot-claude-progetto'))
                # Una riga del .local ha già deciso per questa cartella, e un deny per percorso resta un deny.
                rischi = [] if _locale().get('dot-claude-progetto') in ('allow', 'deny') or percorso == 'deny' \
                    else _settings_rischiosi(rp, ti)
                if rischi:
                    chiede()
                    _emit("ask", (
                        f"Modifica di {rp}: {'; '.join(rischi)}. Vale per ogni sessione aperta in quel progetto. "
                        "Conferma solo se l'hai chiesto tu."
                    ))
                    sys.exit(0)
            _emetti_locale('dot-claude-progetto', chiede=chiede, percorso=percorso, rp=rp)

        # Fuori dalle categorie decide solo una riga per percorso, se c'è.
        if percorso:
            _emetti_percorso(percorso, rp, chiede=chiede)
        sys.exit(0)

    except Exception as e:
        # Un errore dell'analisi chiede conferma, mai allow e mai blocco (26/11/2026, #6416): un hook rotto non
        # deve fermare ogni Edit e ogni Write, e una conferma resta una decisione della persona.
        print(f"protect_claude_md: errore interno ({e})", file=sys.stderr)
        _emit("ask", f"protect_claude_md: errore interno ({type(e).__name__}), conferma manuale. "
              "Conferma solo se la modifica l'hai chiesta tu.")
        sys.exit(0)


if __name__ == '__main__':
    # Claude Code scrive e legge in UTF-8. Su Windows la pipe è in cp1252 (16/10/2026).
    for _flusso in (sys.stdout, sys.stderr):
        try:
            _flusso.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    main()
