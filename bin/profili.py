#!/usr/bin/env python3
"""arturo profili: avvisa quando una config di Claude Code usa file di un'altra config (#7120).

  arturo profili controlla [--json]   i collegamenti della config verso fuori, con dove portano
  arturo profili riga                 per session-start.sh: le righe PROFILI, PROFILO e CONFIG VECCHIA, o niente
  arturo profili mostra               il profilo di questa config e se l'account e la cartella tornano
  arturo profili lega --committente NOME [--cartella P] [--vieta P] [--rigido]
                                      scrive il profilo, con l'organizzazione del login di adesso

Nasce il 2/12/2026 dal caso di un tester con due config sullo stesso computer: una personale e una
dell'azienda (CLAUDE_CONFIG_DIR). La config dell'azienda aveva collegamenti simbolici verso il CLAUDE.md e
la cartella personale/ dell'altra: i testi personali entravano nelle sessioni dell'account aziendale.

Il controllo guarda CLAUDE.md, personale/, data/, data/memory/, skills/, commands/, agents/, projects/ e la
memoria nativa di ogni progetto (projects/*/memory). Per ognuno risolve il percorso vero, collegamenti
compresi. Un percorso che esce dalla radice della config si divide in due casi:
- dentro un'altra config di Claude Code: è l'avviso. La riga PROFILI esce all'avvio e controlla esce 1;
- altrove (un repository dove sviluppi una skill, una cartella di note): controlla lo elenca e basta.
Un'altra config è una cartella con projects/ e, accanto, settings.json o history.jsonl. La home non conta:
la config predefinita tiene lì .claude.json, ma la config vera è ~/.claude.

Due config dello stesso committente possono condividere file apposta. Le eccezioni stanno in
<config>/arturo/collegamenti-ammessi.txt: un percorso per riga (anche con ~), # per i commenti. Un bersaglio
dentro un percorso ammesso non dà avviso.

La riga CONFIG VECCHIA (#7821, 25/12/2026): chi passa da una CLAUDE_CONFIG_DIR separata a ~/.claude può avere la
variabile ancora nel terminale o nell'env di ~/.claude/settings.json. Claude Code e Arturo usano allora insieme la
cartella vecchia, e la persona non lo sa. La riga esce una volta sola per config (arturo/config-vecchia-detta), e
tace se la config ha un profilo: lì le due cartelle sono una scelta.

Il profilo (#7123) sta in <config>/arturo/profilo.json e lo applica hooks/profilo.py, che dice anche i campi.
`lega` lo scrive una volta sola: un profilo che c'è già lo cambia la persona a mano, perché cambiarlo può
togliere un divieto. Solo libreria standard, Python 3.8 o successivo.
"""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional

sys.path.insert(0, str(Path(os.path.realpath(__file__)).parent.parent / "hooks"))
import profilo as _profilo  # noqa: E402
from radici import _corto, comando_arturo, radice_orsa, scrivi_atomico, senza_persona  # noqa: E402

# Le parti della config dove un collegamento porta testi dentro le sessioni. Le ricorsive si visitano fino a
# PROFONDITA livelli; le puntuali solo loro stesse.
RICORSIVE = ("personale", "data/memory", "skills", "commands", "agents")
PUNTUALI = ("CLAUDE.md", "data", "projects")
PROFONDITA = 6
TETTO_VOCI = 20000  # all'avvio il controllo resta sotto il decimo di secondo anche con una memoria grande
AMMESSI = "collegamenti-ammessi.txt"
DETTA = "config-vecchia-detta"
# Dove un terminale prende le variabili, e come le scrive: NOME=valore, $env:NOME = valore, set -gx NOME valore.
AVVII = (".zshenv", ".zprofile", ".zshrc", ".zlogin", ".bash_profile", ".bash_login", ".bashrc", ".bash_aliases",
         ".profile", ".config/fish/config.fish", ".config/powershell/profile.ps1",
         ".config/powershell/Microsoft.PowerShell_profile.ps1", "Documents/PowerShell/profile.ps1",
         "Documents/PowerShell/Microsoft.PowerShell_profile.ps1", "Documents/WindowsPowerShell/profile.ps1",
         "Documents/WindowsPowerShell/Microsoft.PowerShell_profile.ps1")
ASSEGNA = re.compile(r"^(?!\s*#).*(?:\bCLAUDE_CONFIG_DIR\s*=|\bset(?:env)?\s(?:-\S+\s+)*CLAUDE_CONFIG_DIR\s+\S)")
TETTO_AVVIO = 1_000_000  # byte: oltre, non è un file di avvio scritto da una persona

USO = __doc__.split("\n\n")[1]


def reale(percorso: str) -> str:
    return os.path.normcase(os.path.realpath(percorso))


def dentro(figlio: str, padre: str) -> bool:
    return figlio == padre or figlio.startswith(padre.rstrip(os.sep) + os.sep)


def config_di(bersaglio: str, radice: str) -> Optional[str]:
    """La radice dell'altra config di Claude Code che contiene `bersaglio`, o None."""
    cartella = bersaglio if os.path.isdir(bersaglio) else os.path.dirname(bersaglio)
    casa = reale(str(Path.home()))
    while True:
        # La home non conta: la config predefinita tiene .claude.json lì, fuori da ~/.claude.
        if cartella not in (radice, casa) and os.path.isdir(os.path.join(cartella, "projects")) and (
                os.path.isfile(os.path.join(cartella, "settings.json"))
                or os.path.isfile(os.path.join(cartella, "history.jsonl"))):
            return cartella
        sopra = os.path.dirname(cartella)
        if sopra == cartella:
            return None
        cartella = sopra


def ammessi(radice: Path) -> List[str]:
    try:
        righe = (radice / "arturo" / AMMESSI).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return []
    fuori = []
    for r in righe:
        r = r.strip()
        if r and not r.startswith("#"):
            fuori.append(reale(os.path.expanduser(r)))
    return fuori


def voci(radice: Path):
    """I percorsi da controllare: le parti puntuali, le ricorsive con tutto quello che contengono."""
    for rel in PUNTUALI:
        yield radice / rel
    progetti = radice / "projects"
    if progetti.is_dir():
        try:
            for p in sorted(progetti.iterdir()):
                yield p / "memory"
        except OSError:
            pass
    contate = 0
    for rel in RICORSIVE:
        base = radice / rel
        yield base
        if not base.is_dir() or base.is_symlink():
            continue
        livello0 = str(base).count(os.sep)
        for cartella, sotto, file in os.walk(str(base)):
            for nome in sotto + file:
                contate += 1
                if contate > TETTO_VOCI:
                    return
                # os.walk non segue i collegamenti: sotto una cartella vera, solo un collegamento porta fuori.
                voce = os.path.join(cartella, nome)
                if os.path.islink(voce):
                    yield Path(voce)
            if str(cartella).count(os.sep) - livello0 >= PROFONDITA:
                sotto[:] = []


def controlla(radice: Optional[Path] = None) -> Dict[str, list]:
    """{"altre_config": [...], "fuori": [...]}: ogni voce è {percorso, bersaglio, config?}."""
    radice = radice or radice_orsa()
    vera = reale(str(radice))
    eccezioni = ammessi(radice)
    altre, fuori, visti = [], [], set()
    for p in voci(radice):
        if not os.path.lexists(str(p)):
            continue
        bersaglio = reale(str(p))
        if dentro(bersaglio, vera):
            continue
        # Un collegamento più in alto (data -> altrove) porta fuori anche tutto ciò che sta sotto: si riporta
        # una volta, alla voce più in alto.
        if any(dentro(str(p), v) for v in visti):
            continue
        visti.add(str(p))
        if any(dentro(bersaglio, a) for a in eccezioni):
            continue
        voce = {"percorso": str(p.relative_to(radice)).replace(os.sep, "/"), "bersaglio": bersaglio}
        altra = config_di(bersaglio, vera)
        if altra:
            voce["config"] = altra
            altre.append(voce)
        else:
            fuori.append(voce)
    return {"altre_config": altre, "fuori": fuori}


def riga(radice: Optional[Path] = None) -> str:
    radice = radice or radice_orsa()
    altre = controlla(radice)["altre_config"]
    if not altre:
        return ""
    prima = altre[0]
    resto = f" (e altri {len(altre) - 1})" if len(altre) > 1 else ""
    return (f"PROFILI: la config {_corto(radice)} usa file di un'altra config di Claude Code: {prima['percorso']} "
            f"porta a {_corto(Path(prima['bersaglio']))}{resto}. Se le due config sono di account diversi (personale "
            f"e azienda), i testi dell'una entrano nelle sessioni dell'altra. Dillo alla persona una volta, all'inizio, "
            f"e mostrale l'elenco con: {comando_arturo()} profili controlla. Il collegamento lo toglie lei, dopo il suo sì.")


def stampa(esito: dict, radice: Path) -> None:
    altre, fuori = esito["altre_config"], esito["fuori"]
    if not altre and not fuori:
        print(f"Nessun collegamento fuori dalla config {_corto(radice)}.")
        return
    if altre:
        print(f"Usano file di un'altra config di Claude Code ({len(altre)}):")
        for v in altre:
            print(f"  {v['percorso']} -> {_corto(Path(v['bersaglio']))}   (config {_corto(Path(v['config']))})")
        print("Se le due config sono di account diversi, i testi dell'una entrano nelle sessioni dell'altra.\n"
              f"Togli il collegamento, oppure, se le config sono dello stesso committente, scrivi il percorso in "
              f"{_corto(radice / 'arturo' / AMMESSI)}.")
    if fuori:
        if altre:
            print()
        print(f"Portano fuori dalla config, non in un'altra config ({len(fuori)}):")
        for v in fuori:
            print(f"  {v['percorso']} -> {_corto(Path(v['bersaglio']))}")


def _cartella() -> str:
    try:
        return os.getcwd()
    except OSError:
        return ""


def riga_profilo() -> str:
    """La riga d'avvio se il profilo è illeggibile, o se l'account o la cartella non sono i suoi."""
    radice = radice_orsa()
    dove = _corto(radice / "arturo" / _profilo.FILE)
    try:
        p = _profilo.leggi(radice)
        if p is None:
            return ""
        guai = _profilo.problemi(radice, p, _cartella())
    except ValueError as e:
        return (f"PROFILO: il profilo di questa config non vale: {e}. Finché non è corretto ogni lettura chiede "
                "conferma. Dillo alla persona subito.")
    if not guai:
        return ""
    ferma = " Il profilo è rigido: i messaggi si fermano finché non torna." if p.get("rigido") else ""
    return (f"PROFILO: questa config è di {p.get('committente') or 'senza nome'}, ma {'; '.join(guai)}.{ferma} Dillo "
            f"alla persona come prima cosa, e non leggere file finché non risponde. Il profilo sta in {dove}.")


def dove_variabile(casa: Path) -> List[str]:
    """I posti che danno CLAUDE_CONFIG_DIR alle sessioni: file e riga, mai il testo della riga."""
    posti = []
    for rel in AVVII:
        f = casa / rel
        try:
            if not f.is_file() or f.stat().st_size > TETTO_AVVIO:
                continue
            righe = f.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        posti += [f"{_corto(f)} alla riga {n}" for n, r in enumerate(righe, 1) if ASSEGNA.search(r)]
    f = casa / ".claude" / "settings.json"
    try:
        d = json.loads(f.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        d = None
    env = d.get("env") if isinstance(d, dict) else None
    if isinstance(env, dict) and env.get("CLAUDE_CONFIG_DIR"):
        posti.append(f"{_corto(f)} alla voce env")
    if os.name == "nt":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                winreg.QueryValueEx(k, "CLAUDE_CONFIG_DIR")
            posti.append("le variabili d'ambiente dell'utente di Windows")
        except (ImportError, OSError):
            pass
    return posti


def riga_vecchia() -> str:
    """La riga d'avvio, una volta sola, se CLAUDE_CONFIG_DIR tiene la sessione fuori da ~/.claude e Arturo è
    anche lì. Tace, e non consuma la volta, quando nessuno legge la sessione."""
    if not os.environ.get("CLAUDE_CONFIG_DIR") or senza_persona():
        return ""
    radice, casa = radice_orsa(), Path.home()
    normale = casa / ".claude"
    segno = radice / "arturo" / DETTA
    if reale(str(radice)) == reale(str(normale)) or segno.exists() \
            or os.path.lexists(str(radice / "arturo" / _profilo.FILE)) \
            or not ((normale / "data" / "setup-fatto").is_file() or (normale / "arturo" / "radice").is_file()):
        return ""
    try:
        scrivi_atomico(segno, date.today().isoformat() + "\n")
    except OSError:
        pass  # config in sola lettura: meglio l'avviso ripetuto che nessun avviso
    posti = dove_variabile(casa)
    dove = (f"La variabile è scritta in: {'; '.join(posti)}." if posti else
            "Non ho trovato dove è scritta la variabile: può stare in uno script o in un'app che apre Claude Code.")
    qui = _corto(radice)
    return (f"CONFIG VECCHIA: questa sessione usa la cartella {qui}, perché CLAUDE_CONFIG_DIR la indica, ma Arturo "
            f"c'è anche in ~/.claude. Se la persona è passata a ~/.claude, impostazioni, memoria e todo finiscono "
            f"ancora in {qui} senza che lei lo sappia. {dove} Dillo alla persona una volta, all'inizio, e chiedile "
            "quale cartella vuole usare. Se vuole ~/.claude: dopo il suo sì togli la variabile da lì, poi lei chiude "
            f"Claude Code e lo riapre da un terminale nuovo. {qui} non si cancella: può avere memoria e handoff che "
            "in ~/.claude mancano. Se le usa tutte e due apposta, non c'è niente da fare: questo avviso non torna.")


def mostra() -> int:
    radice = radice_orsa()
    try:
        p = _profilo.leggi(radice)
    except ValueError as e:
        print(f"Il profilo non vale: {e}")
        return 1
    if p is None:
        print(f"La config {_corto(radice)} non ha un profilo. Per legarla a un committente: {comando_arturo()} "
              "profili lega --committente NOME")
        return 0
    r = _profilo.Regole(radice, p)
    print(f"Config {_corto(radice)}: {r.nome}{' (rigido)' if p.get('rigido') else ''}")
    print(f"  organizzazione attesa: {p.get('organizzazione') or 'nessuna'}")
    for c in p.get("cartelle", []):
        print(f"  sua: {c}")
    for v, di in r.vietate:
        print(f"  vietata: {_corto(Path(v))} ({di})")
    guai = _profilo.problemi(radice, p, _cartella())
    print("Non torna: " + "; ".join(guai) + "." if guai else "L'account e la cartella tornano.")
    return 1 if guai else 0


def lega(args: List[str]) -> int:
    dati: dict = {"committente": "", "organizzazione": "", "cartelle": [], "radici_vietate": [], "rigido": False}
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--rigido":
            dati["rigido"] = True
            i += 1
            continue
        if a not in ("--committente", "--cartella", "--vieta") or i + 1 >= len(args) or args[i + 1].startswith("--"):
            print(USO, file=sys.stderr)
            return 2
        if a == "--committente":
            dati["committente"] = args[i + 1].strip()
        else:
            p = os.path.abspath(_profilo._nativo(args[i + 1]))
            dati["cartelle" if a == "--cartella" else "radici_vietate"].append(p)
        i += 2
    if not dati["committente"]:
        print(USO, file=sys.stderr)
        return 2
    radice = radice_orsa()
    f = radice / "arturo" / _profilo.FILE
    if os.path.lexists(str(f)):
        print(f"Il profilo c'è già: {_corto(f)}. Cambiarlo può togliere un divieto, e lo fa la persona a mano.",
              file=sys.stderr)
        return 1
    conto = _profilo.account(radice)
    dati["organizzazione"] = conto.get("uuid", "")
    scrivi_atomico(f, json.dumps(dati, ensure_ascii=False, indent=1) + "\n")
    print(f"Scritto {_corto(f)}: la config {_corto(radice)} è di {dati['committente']}.")
    if conto:
        print(f"Organizzazione attesa: {conto.get('nome') or conto['uuid']}, quella del login di adesso.")
    else:
        print("Non trovo l'organizzazione del login: il controllo dell'account resta spento.")
    return 0


def main(argv: List[str]) -> int:
    for flusso in (sys.stdout, sys.stderr):
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    comando = argv[0] if argv else ""
    if comando == "riga" and len(argv) == 1:
        for testo in (riga(), riga_profilo(), riga_vecchia()):
            if testo:
                print(testo)
        return 0
    if comando == "mostra" and len(argv) == 1:
        return mostra()
    if comando == "lega":
        return lega(argv[1:])
    if comando == "controlla" and argv[1:] in ([], ["--json"]):
        radice = radice_orsa()
        esito = controlla(radice)
        if argv[1:]:
            print(json.dumps({"config": str(radice), **esito}, ensure_ascii=False, indent=1))
        else:
            stampa(esito, radice)
        return 1 if esito["altre_config"] else 0
    print(USO, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
