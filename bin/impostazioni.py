#!/usr/bin/env python3
"""arturo impostazioni: le voci di settings.json che il plugin di Arturo non può portare (docs/strati.md).

Un plugin porta hook, skill e stili, ma non permessi, autoMode, env, statusLine e lo stile di base.
Queste voci stanno nel frammento `impostazioni/arturo.json` del plugin, e questo comando le unisce
in ~/.claude/settings.json, il file della persona.

Il file di blocco ~/.claude/data/arturo-impostazioni.lock tiene il frammento applicato l'ultima volta.
L'unione è a tre vie, con le regole di unisci-settings.py: base = il blocco, nostro = settings.json
della persona, loro = il frammento nuovo. Così Arturo cambia solo le voci che la persona ha lasciato
com'erano. Se la stessa voce l'hanno cambiata tutte e due le parti, dipende dalla voce. Una preferenza (barra
in basso, lingua, stile) resta quella della persona, e una riga TENUTA lo dice: fino all'11/12/2026 una barra
sua fermava tutta l'unione, regole di blocco comprese (#7479). La riga TENUTA esce una volta sola,
perché il blocco scritto dopo toglie il conflitto dal giro seguente: l'aggiornamento automatico la raccoglie
(aggiornamenti.applica_impostazioni) e la dice all'avvio dopo. Permessi, sandbox,
autoMode ed env no: lì decide la persona. Finché non ha deciso la voce resta la sua, una riga DA DECIDERE la
nomina e `applica` esce con 4; tutte le altre voci, regole di blocco comprese, si scrivono. Fino al
12/12/2026 un solo conflitto fermava tutto, e chi rispondeva "tengo la mia" restava senza protezioni (#7503).

  arturo impostazioni stato              applicato o no, e cosa cambierebbe
  arturo impostazioni applica [--prova]  unisce il frammento; --prova mostra senza scrivere
  arturo impostazioni applica --togli-doppi
                                         toglie prima dai settings della persona gli hook che il plugin
                                         porta già (un clone di prima li aveva lì): senza, scatterebbero
                                         due volte e applica si ferma
  arturo impostazioni applica --di-arturo <voce>
                                         per quella voce (statusLine, permissions.defaultMode) prende il
                                         valore di Arturo al posto di quello della persona
  arturo impostazioni applica --mia <voce>
                                         per quella voce (permissions.defaultMode, env.MCP_TIMEOUT) tiene il
                                         valore della persona, anche negli aggiornamenti dopo. --di-arturo
                                         sulla stessa voce torna indietro
  arturo impostazioni adotta [--forza]   scrive il file di blocco col frammento di oggi e non cambia
                                         settings.json: chi passa al plugin con settings suoi già fatti
                                         (la config da cui Arturo è nato) tiene le sue voci, e da lì
                                         riceve solo i cambi futuri di Arturo. Si ferma se mancano regole
                                         di blocco di Arturo o se un hook è doppio. --forza accetta le
                                         regole mancanti e sostituisce un blocco scritto da un frammento
                                         diverso; un hook doppio ferma sempre
  arturo impostazioni togli              toglie da settings.json i permessi larghi che Arturo ha scritto
                                         (allow, defaultMode, le regole autoMode che consentono, la
                                         scrittura della sandbox) e che non hai cambiato. Restano le regole
                                         di blocco (deny, ask, soft_deny), la barra e le altre scelte. Serve
                                         quando Arturo è spento o lo togli: quei permessi valgono solo con
                                         le sue guardie accese. Copia di prima in settings.json.prima-di-togli;
                                         un `applica` dopo li rimette. Se la sandbox era già accesa prima di
                                         Arturo, escono anche le eccezioni che `arturo sandbox accendi` ci aveva
                                         messo. Per togliere Arturo del tutto: `arturo lascia`

Il blocco tiene anche `gia`: le voci uguali a quelle di Arturo che la persona aveva già per conto suo. `togli` e
`arturo lascia` le riconoscono da lì, e le lasciano. Fino al 13/12/2026 lo capivano da settings.json.prima-di-arturo:
dopo una migrazione, o per chi partiva senza settings.json, quella copia nasceva coi permessi di Arturo già dentro, e
`togli` non toglieva niente (#7523).

I due file si scrivono uno dopo l'altro. Il blocco va per primo, col segno `in_corso` e il frammento di prima: se il
computer si spegne nel mezzo, il giro dopo legge dai settings cosa era arrivato (#7523).

Le regole dei gruppi che la persona ha spento con `arturo aggiunte` restano fuori dall'unione. Il blocco tiene il
frammento intero, perché l'avvio lo confronta con quello del plugin, e in `spente` i gruppi lasciati fuori: senza,
un gruppo riacceso sembrerebbe tolto dalla persona e non tornerebbe più (#7545).

Nel clone (Arturo dentro ~/.claude) settings.json è già quello di Arturo: non c'è niente da applicare.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path
sys.path.append(str(Path(os.path.realpath(__file__)).parent.parent / "hooks"))

CODICE = Path(__file__).resolve().parent.parent

try:
    from radici import in_orsa, radice_orsa  # noqa: E402
except ImportError:
    # `arturo migra` di un clone vecchio carica questo file dal plugin nuovo, con in memoria il suo radici.py. Prima della
    # 0.2.30 in_orsa non c'era: la migrazione si fermava qui e tornava indietro (24/12/2026, MG23). Si prende il
    # radici.py accanto a questo file, e quello in memoria resta al codice del clone.
    _spec = importlib.util.spec_from_file_location("radici_del_plugin", CODICE / "hooks" / "radici.py")
    _radici = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_radici)
    in_orsa, radice_orsa = _radici.in_orsa, _radici.radice_orsa


def orsa() -> Path:
    return radice_orsa()


def locale(frammento):
    """Il frammento con le cartelle di allowWrite della sandbox nella config in uso. Il frammento dice
    ~/.claude/data, e la sandbox non espande CLAUDE_CONFIG_DIR (PP10 di tests/test_profilo_pulito.py).
    Il file di blocco tiene il frammento com'è nel plugin: il confronto all'avvio (aggiornamenti.py) non cambia."""
    voci = _prendi(frammento, ("sandbox", "filesystem", "allowWrite"))
    if not isinstance(voci, list):
        return frammento
    copia = json.loads(json.dumps(frammento))
    _metti(copia, ("sandbox", "filesystem", "allowWrite"), [in_orsa(v) for v in voci])
    return copia


def _unione():
    spec = importlib.util.spec_from_file_location("unisci_settings", CODICE / "bin" / "unisci-settings.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _aggiunte():
    spec = importlib.util.spec_from_file_location("aggiunte_arturo", CODICE / "bin" / "aggiunte.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _leggi(percorso: Path) -> dict:
    if not percorso.exists():
        return {}
    # utf-8-sig: alcuni editor di Windows scrivono il BOM, e Claude Code un settings.json così lo legge (provato il
    # 12/12/2026 con la 2.1.346). Qui il setup si fermava con un errore di Python in inglese.
    testo = percorso.read_text(encoding="utf-8-sig")
    try:
        return json.loads(testo) if testo.strip() else {}
    except json.JSONDecodeError as e:
        raise ValueError(f"{percorso} non è JSON valido: errore alla riga {e.lineno}, colonna {e.colno}") from None


def _scrivi(percorso: Path, dati: dict) -> None:
    """Scrittura atomica: un settings.json a metà spegne guardie e permessi alla sessione dopo.
    Un collegamento simbolico (settings.json in una cartella dotfiles) resta un collegamento: si scrive il file
    a cui punta (review del 10/11/2026)."""
    percorso = Path(os.path.realpath(str(percorso)))
    percorso.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=percorso.parent, prefix=f".{percorso.name}.", suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(dati, indent=2, ensure_ascii=False) + "\n")
    os.replace(tmp, percorso)


# Cosa vuol dire per la persona una voce che allarga o stringe ciò che Claude fa da solo.
IN_PAROLE = {"permissions.allow": "Claude lo fa senza chiederti il sì", "permissions.ask": "Claude te lo chiede ogni volta",
             "permissions.deny": "Claude non lo può fare",
             "permissions.defaultMode": "con auto, ciò che sta fuori dagli elenchi lo valuta un controllo di Claude Code, e "
                                        "chiede a te solo quando si ferma"}
IN_FILA = 5  # oltre, le voci aggiunte a un elenco stanno su una riga sola


def _corta(valore, tetto: int = 90) -> str:
    """Il valore per la persona. Un taglio si vede: fino al 13/12/2026 la prima anteprima si fermava a 60 caratteri, e
    chi diceva sì non vedeva 63 permessi su 68, la modalità auto e le regole di blocco (P06, #7523)."""
    testo = valore if isinstance(valore, str) else json.dumps(valore, ensure_ascii=False)
    return testo if len(testo) <= tetto else f"{testo[:tetto]}… ({len(testo)} caratteri)"


def _differenze(prima, dopo, via="") -> list:
    if isinstance(prima, dict) and dopo is None:
        dopo = {}
    if isinstance(dopo, dict) and dopo and prima is None:
        prima = {}
    if isinstance(prima, dict) and isinstance(dopo, dict):
        righe = []
        for k in list(dopo) + [k for k in prima if k not in dopo]:
            righe += _differenze(prima.get(k), dopo.get(k), f"{via}.{k}" if via else k)
        return righe
    if prima == dopo:
        return []
    nome = f"{via} ({IN_PAROLE[via]})" if via in IN_PAROLE else via
    elenchi = [x for x in (prima, dopo) if x is not None]
    if elenchi and all(isinstance(x, list) for x in elenchi):
        prima, dopo = prima or [], dopo or []
        righe = []
        for segno, voci in (("+", [x for x in dopo if x not in prima]), ("-", [x for x in prima if x not in dopo])):
            if len(voci) > IN_FILA:
                righe.append(f"{nome}: {segno}{len(voci)}: " + " · ".join(_corta(x) for x in voci))
            else:
                righe += [f"{nome}: {segno}{_corta(x)}" for x in voci]
        return righe
    return [f"{nome}: {_corta(prima) if prima is not None else 'niente'} -> "
            f"{_corta(dopo) if dopo is not None else 'niente'}"]


def _registrati() -> set:
    """I file (hooks/x, bin/y) che gli hook del plugin lanciano, da hooks/hooks.json."""
    hooks = _leggi(CODICE / "hooks" / "hooks.json").get("hooks", {})
    file = set()
    for gruppi in hooks.values():
        for gruppo in gruppi:
            for hook in gruppo.get("hooks", []):
                file.update(re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/((?:hooks|bin)/[^\s\"']+)", hook.get("command", "")))
    # hooks/hub.py lancia nel suo processo gli hook della sua TABELLA (#6492, 23/11/2026): contano come
    # registrati, insieme ai file che facevano lo stesso lavoro prima di hub.
    if "hooks/hub.py" in file:
        try:
            testo = (CODICE / "hooks" / "hub.py").read_text(encoding="utf-8")
        except OSError:
            testo = ""
        for f in re.findall(r"\"((?:hooks|bin)/[A-Za-z0-9_.-]+\.(?:py|sh|js))\"", testo):
            file.add(f)
            file.update(EQUIVALENTI.get(f, ()))
    return file


# Un file della TABELLA di hub e quello che lo lanciava prima: bash-dispatcher.sh è il guscio di
# dispatcher.py, inject-now.sh di inject-now.py, telemetria-esito.sh lanciava bin/telemetria.py esito.
EQUIVALENTI = {"hooks/dispatcher.py": ("hooks/bash-dispatcher.sh",),
               "hooks/inject-now.py": ("hooks/inject-now.sh",),
               "hooks/context-monitor.py": ("hooks/context-monitor.js",),
               "bin/telemetria.py": ("bin/telemetria-esito.sh",)}


def doppi(settings: dict) -> list:
    """Gli hook dei settings della persona che lanciano un file di Arturo che il plugin registra già.
    Li lascia un clone di prima (settings.json era quello di Arturo): col plugin scatterebbero due volte."""
    registrati = _registrati()
    radici = ["~/.claude", "$HOME/.claude", "${HOME}/.claude", str(orsa()).replace("\\", "/")]
    prefisso = "|".join(re.escape(r) for r in radici)
    trovati = []
    for evento, gruppi in (settings.get("hooks") or {}).items():
        for gruppo in gruppi if isinstance(gruppi, list) else []:
            for hook in gruppo.get("hooks", []) if isinstance(gruppo, dict) else []:
                comando = hook.get("command", "") if isinstance(hook, dict) else ""
                usati = re.findall(rf"(?:{prefisso})/((?:hooks|bin)/[^\s\"']+)", comando.replace("\\", "/"))
                if any(u in registrati for u in usati):
                    trovati.append((evento, comando))
    return trovati


def senza_doppi(settings: dict) -> dict:
    """I settings senza gli hook doppi; gruppi ed eventi rimasti vuoti escono anche loro."""
    via = {(e, c) for e, c in doppi(settings)}
    copia = json.loads(json.dumps(settings))
    hooks = copia.get("hooks") or {}
    for evento in list(hooks):
        gruppi = []
        for gruppo in hooks[evento]:
            restanti = [h for h in gruppo.get("hooks", []) if (evento, h.get("command", "")) not in via]
            if restanti:
                gruppi.append(dict(gruppo, hooks=restanti))
        if gruppi:
            hooks[evento] = gruppi
        else:
            del hooks[evento]
    if "hooks" in copia and not hooks:
        del copia["hooks"]
    return copia


def senza_ripetuti(settings: dict) -> dict:
    """I settings senza le voci ripetute nei permessi: lo stesso permesso scritto due volte fermava tutta l'unione,
    e la regola di blocco nuova non arrivava (review del 10/11/2026). Solo permissions: lì l'ordine non conta."""
    permessi = settings.get("permissions")
    if not isinstance(permessi, dict):
        return settings
    puliti = {}
    for nome, voci in permessi.items():
        if isinstance(voci, list) and all(isinstance(v, str) for v in voci):
            voci = list(dict.fromkeys(voci))
        puliti[nome] = voci
    return dict(settings, permissions=puliti)


# Le voci dove un valore diverso non si decide da solo: lì una scelta sbagliata allarga o rompe le guardie.
# Voci con più campi che valgono come una scelta sola: metà barra non fa niente, e una lista di parole
# d'attesa scritta dalla persona non si mescola con quella di Arturo.
INTERE = ("statusLine", "spinnerVerbs")
DELICATE = ("permissions", "sandbox", "autoMode", "env", "hooks")
DA_DECIDERE = 4  # l'uscita di `applica` quando resta almeno una voce da decidere: il resto è scritto


def barra_di_arturo(linea) -> bool:
    """La barra è di Arturo (di un clone o di una versione di prima): si aggiorna, non si tiene."""
    comando = linea.get("command") if isinstance(linea, dict) else None
    if not isinstance(comando, str):
        return False
    if "arturo/radice" in comando or "Arturo: manca node" in comando:
        return True
    # Il comando di un clone vecchio, col file che è uscito da ~/.claude: la barra resterebbe vuota.
    return "~/.claude/hooks/statusline.js" in comando and not (orsa() / "hooks" / "statusline.js").is_file()


def preferenze(unisci, base, nostro: dict, loro: dict) -> tuple:
    """(base, nostro, tenute): le preferenze cambiate da tutte e due le parti diventano quelle della persona.
    Una barra vecchia di Arturo prende invece quella nuova."""
    b = dict(base) if isinstance(base, dict) else {}
    nostro, tenute = dict(nostro), []
    for k, suo in loro.items():
        if k in DELICATE or k not in nostro:
            continue
        if k == "spinnerVerbs" and suo not in (nostro[k], b.get(k)) and nostro[k] != b.get(k):
            b[k] = suo  # l'unione sommerebbe le due liste
            tenute.append(k)
            continue
        try:
            unisci.unisci(b.get(k, unisci.MANCA), nostro[k], suo)
        except unisci.Conflitto:
            if k == "statusLine" and barra_di_arturo(nostro[k]):
                nostro[k] = suo
            else:
                b[k] = suo  # per l'unione la voce di Arturo non è cambiata: resta quella della persona
                tenute.append(k)
    return b, nostro, tenute


def conflitti(unisci, base, nostro, loro, via="") -> list:
    """Tutte le voci in cui l'unione si ferma, ognuna la più interna: la persona le decide in una volta."""
    try:
        unisci.unisci(base, nostro, loro)
        return []
    except unisci.Conflitto:
        pass
    if not (isinstance(nostro, dict) and isinstance(loro, dict)):
        return [via]
    b, voci = base if isinstance(base, dict) else {}, []
    for k in list(loro) + [k for k in nostro if k not in loro]:
        voci += conflitti(unisci, b.get(k, unisci.MANCA), nostro.get(k, unisci.MANCA), loro.get(k, unisci.MANCA),
                          f"{via}.{k}" if via else k)
    return voci


def _una_voce(loro: dict, voce: str) -> tuple:
    """(via, valore di Arturo) di una voce nominata dalla persona, o ValueError."""
    via = tuple(voce.split("."))
    suo = _prendi(loro, via)
    if suo is _VUOTO:
        raise ValueError(f"Arturo non ha la voce {voce}")
    if via[0] in DELICATE and isinstance(suo, (dict, list)):
        # Una lista intera (permissions.deny) porterebbe via le regole che l'altra parte ha aggiunto.
        raise ValueError(f"{voce} è un gruppo di voci: indicane una sola, per esempio permissions.defaultMode")
    return via, suo


def _foglie(frammento: dict, via: tuple = ()):
    """(via, valore) per ogni voce del frammento. Quelle in INTERE sono una voce sola."""
    for k, v in frammento.items():
        if isinstance(v, dict) and (via or k not in INTERE):
            yield from _foglie(v, via + (k,))
        else:
            yield via + (k,), v


def voci_della_persona(gia: dict, base: dict, nostro: dict, loro: dict) -> dict:
    """`gia` con le voci di `loro` (il frammento) che in `nostro` ci sono già e Arturo non aveva scritto (`base`):
    le ha messe la persona. Ha la forma dei settings. Di un valore solo tiene quello della persona, anche diverso."""
    nuova = json.loads(json.dumps(gia))
    for via, suo in _foglie(loro):
        mio, vecchio, note = _prendi(nostro, via), _prendi(base, via), _prendi(nuova, via)
        if mio is _VUOTO:
            continue
        if isinstance(suo, list) and isinstance(mio, list):
            note = note if isinstance(note, list) else []
            scritte = vecchio if isinstance(vecchio, list) else []
            sue = [x for x in mio if x in suo and x not in scritte and x not in note]
            if sue:
                _metti(nuova, via, note + sue)
        elif vecchio is _VUOTO and note is _VUOTO:
            _metti(nuova, via, mio)
    return nuova


def con_arturo_dentro(settings: dict, frammento: dict) -> bool:
    """Vero se questi settings hanno più di metà degli allow di Arturo: li ha scritti lui, non la persona."""
    suoi, miei = (_prendi(x, ("permissions", "allow")) for x in (frammento, settings))
    if not isinstance(suoi, list) or not isinstance(miei, list) or len(suoi) < 10:
        return False
    return 2 * sum(x in miei for x in suoi) > len(suoi)


def gia_di(blocco: dict, prima: dict, base: dict) -> dict:
    """Le voci che la persona aveva già, per un blocco che ha un frammento. Uno scritto prima del 13/12/2026 non le
    tiene: si ricavano dalla copia di prima di Arturo, se è nata davvero prima: dopo una migrazione nasceva
    al primo aggiornamento, coi permessi di Arturo già dentro."""
    if isinstance(blocco.get("gia"), dict):
        return blocco["gia"]
    if not blocco.get("adottato") and con_arturo_dentro(prima, base):
        return {}
    return voci_della_persona({}, {}, prima, base)


def effettivo(blocco: dict) -> dict:
    """Il blocco col solo frammento scritto davvero: senza le regole dei gruppi spenti allora, e senza `spente`."""
    nuovo = {k: v for k, v in blocco.items() if k != "spente"}
    if isinstance(nuovo.get("frammento"), dict):
        nuovo["frammento"] = _aggiunte().filtra(nuovo["frammento"], blocco.get("spente"))
    return nuovo


def ripreso(blocco: dict, settings: dict) -> dict:
    """Il blocco effettivo e senza `in_corso`. Se la scrittura si è fermata nel mezzo, il frammento da tenere è quello
    di prima più le voci di quello nuovo che nei settings ci sono: così una voce non arrivata arriva al giro dopo."""
    in_corso = blocco.get("in_corso")
    blocco = effettivo(blocco)
    if not isinstance(in_corso, dict):
        return blocco
    frammento = locale(effettivo(in_corso).get("frammento") or {})
    for via, suo in _foglie(locale(blocco.get("frammento") or {})):
        mio, vecchio = _prendi(settings, via), _prendi(frammento, via)
        if isinstance(suo, list) and isinstance(mio, list):
            vecchio = vecchio if isinstance(vecchio, list) else []
            _metti(frammento, via, vecchio + [x for x in suo if x in mio and x not in vecchio])
        elif mio == suo:
            _metti(frammento, via, suo)
    return dict({k: v for k, v in blocco.items() if k != "in_corso"}, frammento=frammento)


def scrivi_coppia(radice: Path, settings, blocco: dict, prima: dict) -> None:
    """settings.json (None = non cambia) e il blocco che dice cosa ci ha scritto Arturo, senza che uno resti indietro
    rispetto all'altro. `prima` è il blocco che c'era: torna lui se settings.json non si scrive (disco pieno)."""
    file = radice / "data" / "arturo-impostazioni.lock"
    if settings is not None:
        _scrivi(file, dict(blocco, in_corso={k: prima[k] for k in ("frammento", "spente") if prima.get(k)}))
        try:
            _scrivi(radice / "settings.json", settings)
        except OSError:
            try:
                if prima:
                    _scrivi(file, prima)
                else:
                    file.unlink()
            except OSError:
                pass  # resta in_corso: lo scioglie il giro dopo
            raise
    _scrivi(file, blocco)


class Calcolo:
    """L'esito di calcola(): i settings di adesso e quelli uniti, e il blocco da scrivere."""

    def __init__(self):
        self.clone = False  # Arturo è un clone in ~/.claude: niente da unire
        self.attuale = self.unito = self.blocco = None
        self.blocco_prima = {}  # com'era sul disco
        self.tenute = []  # voci rimaste della persona, da dire una volta
        self.da_decidere = []  # (voce, valore della persona, valore di Arturo)


def calcola(togli_doppi: bool = False, di_arturo: tuple = (), mie: tuple = ()) -> Calcolo:
    """L'unione per la radice dell'Orsa, senza scrivere niente."""
    c = Calcolo()
    frammento_file = CODICE / "impostazioni" / "arturo.json"
    if not frammento_file.exists():
        c.clone = True
        return c
    settings_file = orsa() / "settings.json"
    c.blocco_prima = _leggi(orsa() / "data" / "arturo-impostazioni.lock")
    frammento = _leggi(frammento_file)
    attuale = _leggi(settings_file)
    blocco = ripreso(c.blocco_prima, attuale)
    unisci = _unione()
    base = blocco.get("frammento", unisci.MANCA)
    base = base if base is unisci.MANCA else locale(base)
    nostro = senza_ripetuti(senza_doppi(attuale) if togli_doppi else attuale)
    aggiunte = _aggiunte()
    spente = aggiunte.spente(orsa(), c.blocco_prima)
    intero = locale(frammento)  # con le regole dei gruppi spenti: servono a riconoscere quelle della persona
    loro = aggiunte.filtra(intero, spente)
    prima = _leggi(orsa() / "settings.json.prima-di-arturo")
    if base is not unisci.MANCA:
        gia_persona = voci_della_persona(gia_di(blocco, prima, base), base, nostro, intero)
    elif not con_arturo_dentro(nostro, loro):
        gia_persona = voci_della_persona({}, {}, nostro, intero)
    else:  # un clone di prima, o una scrittura rimasta a metà prima del 13/12/2026: quei permessi sono di Arturo
        gia_persona = {} if con_arturo_dentro(prima, loro) else voci_della_persona({}, {}, prima, intero)
        if aggiunte.regole(nostro, spente):  # quelle dei gruppi spenti escono
            base = {"autoMode": {"allow": aggiunte.regole(nostro, spente)}}
    # Una regola di gruppo che la persona aveva già e poi ha tolto non è più sua: un gruppo riacceso la riporta come
    # di Arturo. Se c'è ancora, spegnere il gruppo non la porta via: per l'unione Arturo non l'aveva scritta.
    tutte = list(aggiunte.GRUPPI)
    gia_persona = aggiunte.senza(gia_persona, [r for r in aggiunte.regole(gia_persona, tutte)
                                               if r not in aggiunte.regole(nostro, tutte)])
    if base is not unisci.MANCA:
        base = aggiunte.senza(base, aggiunte.regole(gia_persona, spente))
    nostro = json.loads(json.dumps(nostro))
    for voce in di_arturo:
        _metti(nostro, *_una_voce(loro, voce))
    for voce in mie:
        if _prendi(nostro, _una_voce(loro, voce)[0]) is _VUOTO:
            raise ValueError(f"in settings.json non c'è la voce {voce}: non ho un valore tuo da tenere")
    base, nostro, c.tenute = preferenze(unisci, base, nostro, loro)
    # Le voci che la persona ha scelto di tenere, adesso o in un giro di prima: nella base entra il valore di Arturo,
    # e l'unione vede cambiata solo la sua. Il blocco le ricorda, o l'aggiornamento dopo rifarebbe la domanda.
    gia = [v for v in blocco.get("mie") or [] if isinstance(v, str) and v not in di_arturo and v not in mie]
    gia = [v for v in gia if _prendi(loro, tuple(v.split("."))) is not _VUOTO]
    base = json.loads(json.dumps(base))
    ferme = conflitti(unisci, base, nostro, loro)
    c.tenute += [v for v in gia if v in ferme]
    for voce in [*gia, *mie]:
        via = tuple(voce.split("."))
        _metti(base, via, _prendi(loro, via))
    # Le voci ancora in conflitto restano della persona, e nel blocco resta la base di prima: la domanda torna
    # finché non decide. Un conflitto che non è una voce sola (un testo al posto di un gruppo) ferma tutto.
    sospese = conflitti(unisci, base, nostro, loro)
    nuovo = json.loads(json.dumps(frammento))
    for voce in sospese:
        via = tuple(voce.split("."))
        mio, suo = _prendi(nostro, via), _prendi(loro, via)
        if not voce or any(x is _VUOTO or isinstance(x, (dict, list)) for x in (mio, suo)):
            raise ValueError(f"la voce {voce or '?'} è cambiata sia da te sia da Arturo, e non so unirla: guardala con Claude")
        c.da_decidere.append((voce, mio, suo))
        _metti(nuovo, via, _prendi(blocco.get("frammento") or {}, via))
        _metti(base, via, suo)
    c.attuale, c.unito = attuale, unisci.unisci(base, nostro, loro)
    c.blocco = {k: v for k, v in blocco.items() if k != "mie"}  # i segni "adottato" e "migrato" restano
    c.blocco.update(versione=_leggi(CODICE / ".claude-plugin" / "plugin.json").get("version", ""), frammento=nuovo,
                    gia=gia_persona)
    if spente:
        c.blocco["spente"] = spente
    if gia or mie:
        c.blocco["mie"] = sorted({*gia, *mie})
    return c


def _dove(unisci, base, nostro, loro, via=""):
    """La voce più interna in cui l'unione si ferma, per dirla alla persona."""
    if not (isinstance(nostro, dict) and isinstance(loro, dict)):
        return via
    b = base if isinstance(base, dict) else {}
    for k in loro:
        try:
            unisci.unisci(b.get(k, unisci.MANCA), nostro.get(k, unisci.MANCA), loro[k])
        except unisci.Conflitto:
            return _dove(unisci, b.get(k, unisci.MANCA), nostro.get(k), loro[k], f"{via}.{k}" if via else k)
    return via


def adotta(forza: bool = False) -> int:
    """Il frammento di oggi diventa la base dell'unione, e settings.json resta com'è.

    Perché esiste (strati F5, 5/11/2026): la config di chi mantiene Arturo ha già le sue voci, scelte una per una.
    Con applica la prima unione partirebbe da una base vuota, e ogni voce che il frammento ha diversa
    dai suoi settings sarebbe un conflitto. Con adotta la base è il frammento di oggi: le voci di oggi
    restano sue, e un applica dopo porta solo quello che Arturo cambia da qui in avanti.

    Per lo stesso motivo una voce che manca conta da qui in poi come tolta dalla persona: una regola di
    blocco assente non arriverebbe più. Allora adotta si ferma e le elenca, e solo --forza le lascia fuori
    (revisione del 6/11/2026). Un hook doppio scatterebbe due volte: ferma sempre, come in applica."""
    frammento_file = CODICE / "impostazioni" / "arturo.json"
    if not frammento_file.exists():
        print("IMPOSTAZIONI: Arturo è installato come clone in ~/.claude: settings.json è già il suo.")
        return 0
    try:
        frammento = _leggi(frammento_file)
        blocco_file = orsa() / "data" / "arturo-impostazioni.lock"
        blocco = _leggi(blocco_file)
        settings = _leggi(orsa() / "settings.json")
    except (OSError, ValueError) as e:
        print(f"IMPOSTAZIONI: non leggo il frammento, il blocco o i settings ({e}): non scrivo niente.",
              file=sys.stderr)
        return 1
    if blocco.get("frammento") == frammento:
        print("IMPOSTAZIONI: già adottate, il blocco ha il frammento di oggi.")
        return 0
    if "frammento" in blocco and not forza:
        # Il blocco vecchio è la base dei cambi che Arturo non ha ancora portato: sostituirlo li perde.
        print("IMPOSTAZIONI: il blocco ha già un frammento diverso da quello di oggi: con adotta i cambi di "
              "Arturo fra i due non arriverebbero più. Usa `arturo impostazioni applica`, oppure "
              "`adotta --forza` se vuoi davvero tenere i tuoi settings come sono.", file=sys.stderr)
        return 1
    trovati = doppi(settings)
    if trovati:
        print(f"IMPOSTAZIONI: {len(trovati)} hook di settings.json lanciano un file che il plugin porta già, e "
              f"scatterebbero due volte (il primo: {trovati[0][1][:80]}). Togli quegli hook, oppure usa "
              "`arturo impostazioni applica --togli-doppi`. Non ho scritto niente.", file=sys.stderr)
        return 1
    mie = (settings.get("permissions") or {}).get("deny") or []
    mancano = [r for r in (frammento.get("permissions") or {}).get("deny") or [] if r not in mie]
    if mancano and not forza:
        print(f"IMPOSTAZIONI: mancano {len(mancano)} regole di blocco di Arturo (la prima: {mancano[0]}). Con adotta "
              "non arriverebbero più. Usa `arturo impostazioni applica`, che le aggiunge, oppure `adotta --forza` "
              "se vuoi davvero lasciarle fuori. Non ho scritto niente.", file=sys.stderr)
        return 1
    versione = _leggi(CODICE / ".claude-plugin" / "plugin.json").get("version", "")
    # Con adotta Arturo non scrive niente: tutto quello che c'è, anche uguale al suo, è della persona.
    nuovo = {"versione": versione, "frammento": frammento, "adottato": True,
             "gia": voci_della_persona({}, {}, settings, locale(frammento))}
    spente = _aggiunte().spente(orsa(), blocco)
    _scrivi(blocco_file, dict(nuovo, spente=spente) if spente else nuovo)
    print(f"IMPOSTAZIONI: adottate ({versione or 'versione senza numero'}). settings.json non è cambiato; "
          "da qui arrivano solo i cambi futuri di Arturo.")
    if mancano:
        print(f"Restano fuori {len(mancano)} regole di blocco di Arturo, per tua scelta.")
    return 0


# Le voci del frammento che allargano i permessi: valgono solo con le guardie di Arturo accese (revisione del
# 4/12/2026, rilievo n. 30). Restano deny, ask, autoMode.soft_deny, la barra (dice "Arturo disattivato") e il resto.
LARGHI = (("permissions", "allow"), ("permissions", "defaultMode"), ("autoMode", "allow"),
          ("autoMode", "environment"), ("sandbox", "filesystem", "allowWrite"))
_VUOTO = object()


def _prendi(dati, via):
    for k in via:
        if not isinstance(dati, dict) or k not in dati:
            return _VUOTO
        dati = dati[k]
    return dati


def _metti(dati: dict, via, valore) -> None:
    """Scrive valore in via; con _VUOTO toglie la chiave e i contenitori rimasti vuoti."""
    catena = [dati]
    for k in via[:-1]:
        if not isinstance(catena[-1].get(k), dict):
            if valore is _VUOTO:
                return
            catena[-1][k] = {}
        catena.append(catena[-1][k])
    if valore is not _VUOTO:
        catena[-1][via[-1]] = valore
        return
    catena[-1].pop(via[-1], None)
    for i in range(len(via) - 1, 0, -1):
        if catena[i]:
            break
        catena[i - 1].pop(via[i - 1], None)


def senza_arturo(settings: dict, base: dict, prima: dict, vie=LARGHI) -> tuple:
    """(settings, base) senza le voci di `vie` che Arturo ha scritto (base = il frammento del blocco) e la
    persona non ha cambiato. Una voce che la persona aveva già per conto suo (`prima`, da gia_di) resta, o torna.
    Nella base nuova le voci tolte mancano: un `applica` dopo le vede come nuove e le rimette."""
    nuovi, nuova_base = json.loads(json.dumps(settings)), json.loads(json.dumps(base))
    for via in vie:
        nostro, suo, gia = _prendi(nuovi, via), _prendi(base, via), _prendi(prima, via)
        if suo is _VUOTO or nostro is _VUOTO:
            continue
        if isinstance(suo, list) and isinstance(nostro, list):
            mie = gia if isinstance(gia, list) else []
            via_le = [x for x in suo if x not in mie]
            restano = [x for x in nostro if x not in via_le]
            _metti(nuovi, via, restano if restano else _VUOTO)
            _metti(nuova_base, via, [x for x in suo if x not in via_le] or _VUOTO)
        elif nostro == suo and gia != suo:
            _metti(nuovi, via, gia)
            _metti(nuova_base, via, gia)
    return nuovi, nuova_base


def _sandbox():
    spec = importlib.util.spec_from_file_location("sandbox_arturo", CODICE / "bin" / "sandbox.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def togli(cartella: Path = None) -> int:
    """I permessi larghi di Arturo escono da settings.json di `cartella` (l'Orsa, se manca). La chiama anche
    aggiornamenti.py quando spegne una copia non verificata: col plugin spento allow e modalità auto restavano
    senza guardie (rilievo n. 30)."""
    if not (CODICE / "impostazioni" / "arturo.json").exists():
        print("IMPOSTAZIONI: Arturo è installato come clone in ~/.claude: settings.json è il suo, non tolgo niente. "
              "Per tornare a prima usa la copia settings.json.prima-di-arturo, se c'è.")
        return 0
    radice = cartella or orsa()
    settings_file = radice / "settings.json"
    registro_file = radice / "data" / "arturo-sandbox.json"
    try:
        blocco_prima = _leggi(radice / "data" / "arturo-impostazioni.lock")
        settings = _leggi(settings_file)
        prima = _leggi(radice / "settings.json.prima-di-arturo")
        blocco = ripreso(blocco_prima, settings)
        frammento = _leggi(CODICE / "impostazioni" / "arturo.json")
        registro = _leggi(registro_file)
    except (OSError, ValueError) as e:
        print(f"IMPOSTAZIONI: non leggo i settings o il blocco ({e}): non tolgo niente.", file=sys.stderr)
        return 1
    if not isinstance(blocco.get("frammento"), dict):
        if not con_arturo_dentro(settings, locale(frammento)):
            print("IMPOSTAZIONI: Arturo non ha scritto voci in settings.json (manca il blocco): niente da togliere.")
            return 0
        # I permessi ci sono e il registro no: una scrittura rimasta a metà, o un settings.json arrivato col
        # repository della persona da un altro computer (docs/migrazione.md, Con più computer).
        blocco = {"frammento": frammento}
    base = locale(blocco["frammento"])
    gia = gia_di(blocco, prima, base)
    nuovi, base = senza_arturo(settings, base, gia)
    sandbox = _sandbox()
    nuovi, restano = sandbox.senza_aperture(nuovi, registro)
    righe = _differenze(settings, nuovi)
    if not righe:
        print("IMPOSTAZIONI: nessun permesso largo di Arturo in settings.json: niente da togliere.")
        return 0
    shutil.copy2(settings_file, radice / "settings.json.prima-di-togli")
    scrivi_coppia(radice, nuovi, dict(blocco, frammento=base, gia=gia), blocco_prima)
    if restano != registro:
        _scrivi(registro_file, restano)
    print(f"IMPOSTAZIONI: tolte {len(righe)} voci di Arturo che allargano i permessi (copia di prima in "
          "settings.json.prima-di-togli). Restano le regole di blocco. Con Arturo di nuovo acceso, "
          "`arturo impostazioni applica` le rimette.")
    if restano != registro:
        print("Escono anche le eccezioni che Arturo aveva messo nella tua sandbox: le rimette `arturo sandbox accendi`.")
    elif sandbox.accesa(nuovi) and registro.get("aggiunte"):
        print("La sandbox accesa da Arturo resta: protegge anche senza di lui. La toglie `arturo sandbox spegni`.")
    return 0


def main(argv: list) -> int:
    azione = argv[0] if argv else "stato"
    if azione in ("-h", "--help", "aiuto"):
        print(__doc__)
        return 0
    if azione not in ("stato", "applica", "adotta", "togli"):
        print(f"Comando sconosciuto: {azione}. I comandi sono \"stato\", \"applica\", \"adotta\" e \"togli\".",
              file=sys.stderr)
        return 2
    if azione == "togli":
        return togli()
    if azione == "adotta":
        return adotta("--forza" in argv)
    togli_doppi = "--togli-doppi" in argv
    try:
        di_arturo, mie = (tuple(argv[i + 1] for i, a in enumerate(argv[:-1]) if a == scelta)
                          for scelta in ("--di-arturo", "--mia"))
        c = calcola(togli_doppi, di_arturo, mie)
    except (OSError, ValueError) as e:
        print(f"IMPOSTAZIONI: non scrivo niente ({e}).", file=sys.stderr)
        return 1
    if c.clone:
        print("IMPOSTAZIONI: Arturo è installato come clone in ~/.claude: settings.json è già il suo.")
        return 0
    attuale, unito = c.attuale, c.unito
    restano = doppi(unito)
    if restano:
        print(f"IMPOSTAZIONI: {len(restano)} hook dei tuoi settings lanciano file che il plugin di Arturo "
              "lancia già, e scatterebbero due volte:", file=sys.stderr)
        for evento, comando in restano[:20]:
            print(f"  {evento}: {comando[:100]}", file=sys.stderr)
        print("  Con `arturo impostazioni applica --togli-doppi` li tolgo, con una copia dei settings di prima.",
              file=sys.stderr)
        if azione == "applica" and "--prova" not in argv:
            print("IMPOSTAZIONI: non scrivo niente finché ci sono hook doppi.", file=sys.stderr)
            return 1
    for voce in c.tenute:
        print(f"TENUTA: {voce} resta la tua. Per quella di Arturo: "
              f"arturo impostazioni applica --di-arturo {voce}")
    for voce in mie:
        print(f"IMPOSTAZIONI: {voce} resta la tua, anche negli aggiornamenti.")
    righe = _differenze(attuale, unito)
    if not righe:
        print("IMPOSTAZIONI: già applicate, niente da cambiare.")
    else:
        prova = azione == "stato" or "--prova" in argv
        print(f"IMPOSTAZIONI: {len(righe)} voci {'da cambiare' if prova else 'cambiate'}:")
        for r in righe[:80]:
            print("  " + r)
        if len(righe) > 80:
            print(f"  … e altre {len(righe) - 80} voci")
    for voce, mio, suo in c.da_decidere:
        print(f"DA DECIDERE: {voce} tu hai {json.dumps(mio, ensure_ascii=False)[:80]}, Arturo propone "
              f"{json.dumps(suo, ensure_ascii=False)[:80]}. Resta la tua finché non scegli: "
              f"arturo impostazioni applica --mia {voce}, oppure --di-arturo {voce}", file=sys.stderr)
    esito = DA_DECIDERE if c.da_decidere else 0
    if azione == "stato" or "--prova" in argv:
        return 0 if azione == "stato" else esito
    settings_file = orsa() / "settings.json"
    copia = orsa() / "settings.json.prima-di-arturo"
    if righe and settings_file.exists() and not copia.exists():
        shutil.copy2(settings_file, copia)
    try:
        scrivi_coppia(orsa(), unito if righe else None, c.blocco, c.blocco_prima)
    except OSError as e:
        print(f"IMPOSTAZIONI: non sono riuscito a scrivere ({e}). Rilancia lo stesso comando: riparte da dove si è "
              "fermato.", file=sys.stderr)
        return 1
    return esito


if __name__ == "__main__":
    # Su Windows la pipe verso Claude Code ha la codepage della console: le accentate uscivano rotte (#5102).
    for flusso in (sys.stdout, sys.stderr):
        try:
            flusso.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    sys.exit(main(sys.argv[1:]))
