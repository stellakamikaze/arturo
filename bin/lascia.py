"""arturo lascia: toglie Arturo da questo computer con un comando solo (#7523, 13/12/2026).

  arturo lascia --prova        cosa toglie e cosa resta, senza cambiare niente
  arturo lascia                lo mostra, chiede conferma e lo fa. Con Claude Code chiuso, da un Terminale
  arturo lascia --si           senza la domanda
  arturo lascia --dati-server  in più, prima di tutto, ritira le segnalazioni mandate da qui, cancella gli eventi
                               d'uso e ti toglie dagli aggiornamenti per email: dopo, i comandi per farlo non ci
                               sono più

Prima c'erano due strade, e nessuna era giusta: rimettere il settings.json di prima cancellava le scelte fatte
dopo, e `arturo impostazioni togli` lasciava barra, stile ed eccezioni della sandbox.

In quest'ordine: i dati sul server, se chiesti; settings.json, da cui esce ogni voce scritta da Arturo e non
cambiata dalla persona, e tornano le sue di prima; la sandbox, se l'aveva accesa Arturo; il profilo del Terminale;
il plugin e il suo catalogo. I permessi escono prima del plugin: se un passo dopo si ferma, non restano permessi
larghi senza guardie. Rilanciarlo continua da dove si era fermato. Todo, memoria, handoff e file personali restano.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(os.path.realpath(__file__)).parent))
sys.path.append(str(Path(os.path.realpath(__file__)).parent.parent / "hooks"))
import aggiornamenti  # noqa: E402
import impostazioni  # noqa: E402
import sandbox  # noqa: E402
import schede_mac  # noqa: E402
from radici import PLUGIN_GRAFICA, comando_arturo, radice_orsa  # noqa: E402

PLUGIN = "arturo@arturo"
MERCATO = "arturo"
COPIA = "settings.json.prima-di-lasciare"
OPZIONI = ("--prova", "--si", "--dati-server")


def settings_senza_arturo(orsa: Path) -> tuple:
    """(settings di adesso, settings senza le voci di Arturo)."""
    leggi = impostazioni._leggi
    settings = leggi(orsa / "settings.json")
    prima = leggi(orsa / "settings.json.prima-di-arturo")
    frammento = leggi(impostazioni.CODICE / "impostazioni" / "arturo.json")
    blocco = impostazioni.ripreso(leggi(orsa / "data" / "arturo-impostazioni.lock"), settings)
    nuovi = settings
    if not isinstance(blocco.get("frammento"), dict) \
            and impostazioni.con_arturo_dentro(settings, impostazioni.locale(frammento)):
        blocco = {"frammento": frammento}
    if isinstance(blocco.get("frammento"), dict):
        base = impostazioni.locale(blocco["frammento"])
        vie = [via for via, _ in impostazioni._foglie(base)]
        nuovi, _ = impostazioni.senza_arturo(settings, base, impostazioni.gia_di(blocco, prima, base), vie)
    nuovi = sandbox.togli(nuovi, leggi(orsa / "data" / "arturo-sandbox.json").get("aggiunte") or [])
    return settings, nuovi


def segnalazioni_da_ritirare() -> list:
    """I numeri delle segnalazioni partite da questo computer che sul server hanno ancora il testo."""
    import telemetria  # noqa: PLC0415
    sportello = telemetria.leggi_sportello()
    return sorted(int(n) for n in telemetria.codici() if (sportello.get(int(n)) or {}).get("stato") != "ritirata")


def iscritto() -> bool:
    """Vero se sul server può esserci ancora l'email per gli aggiornamenti: il codice resta finché non è tolta."""
    import contatto  # noqa: PLC0415
    return bool(contatto.aggiornamenti().get("codice"))


def nome_dato() -> bool:
    """Vero se sul server può esserci ancora il nome legato a questa installazione (22/12/2026, #7749)."""
    import persona  # noqa: PLC0415
    return bool(persona.leggi().get("id"))


def alias_nel_profilo() -> list:
    """Le righe `alias arturo=` nei profili della shell: le toglie la persona, quei file sono suoi."""
    trovate = []
    for nome in (".zshrc", ".bashrc", ".bash_profile", ".zprofile", ".profile"):
        try:
            righe = (Path.home() / nome).read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        trovate += [f"~/{nome}, riga {i}" for i, riga in enumerate(righe, 1) if riga.strip().startswith("alias arturo=")]
    return trovate


def piano(righe: list, numeri: list, dati_server: bool, email: bool) -> str:
    testo = ["Arturo esce da questo computer. In ordine:"]
    passi = []
    if dati_server:
        passi.append(f"dal server: ritiro {len(numeri)} segnalazioni e cancello gli eventi d'uso"
                     + (", e tolgo la tua email dagli aggiornamenti" if email else ""))
    passi.append(f"da settings.json: {len(righe)} voci di Arturo. Le tue restano, e la copia di prima va in {COPIA}"
                 if righe else "settings.json: nessuna voce di Arturo da togliere")
    if terminale_di_arturo():
        passi.append("dal Terminale: torna il profilo che avevi prima di \"Arturo\"")
    passi.append("da Claude Code: il plugin e il suo catalogo")
    testo += [f"  {i}. {p}." for i, p in enumerate(passi, 1)]
    testo.append("Restano i tuoi file: todo, memoria, riepiloghi, CLAUDE.md, skill e personale/.")
    if not dati_server:
        testo.append(f"Sul server restano gli eventi d'uso e {len(numeri)} segnalazioni. Per cancellare anche quelli "
                     "aggiungi --dati-server: dopo, da qui non si può più.")
        if email:
            testo.append("Resta anche la tua email per gli aggiornamenti di Arturo: continui a riceverli. Con "
                         "--dati-server ti togli, oppure più avanti rispondi a una di quelle email.")
    return "\n".join(testo)


def terminale_di_arturo() -> bool:
    segno = schede_mac.leggi_segno()
    return schede_mac.sistema() == "darwin" and bool(segno.get("creato") or segno.get("importato"))


def cancella_dal_server(numeri: list) -> bool:
    """Vero se sul server non resta niente di questo computer."""
    import segnala  # noqa: PLC0415
    import telemetria  # noqa: PLC0415
    # Prima il ritiro: dopo `dimentica` l'id cambia, e una segnalazione non collegata all'id resterebbe lì.
    rimaste = [n for n in numeri if segnala.ritira(str(n), {"--conferma": True}) != 0]
    fatto = telemetria.main(["dimentica"]) == 0
    if iscritto():
        import contatto  # noqa: PLC0415
        if contatto.aggiornamenti_no() != "fatto":
            print("La tua email è ancora nell'elenco degli aggiornamenti.", file=sys.stderr)
            fatto = False
    if nome_dato():  # `dimentica` lo toglie insieme all'id: qui si arriva se non è riuscito
        import persona  # noqa: PLC0415
        if persona.togli() != "fatto":
            print("Il nome legato a questa installazione è ancora sul server.", file=sys.stderr)
            fatto = False
    if rimaste:
        print(f"Non ritirate: {', '.join(f'n. {n}' for n in rimaste)}.", file=sys.stderr)
    return fatto and not rimaste


def togli_file(percorso: Path) -> None:
    try:
        percorso.unlink()
    except FileNotFoundError:
        pass


def registro_rotto(f: Path) -> bool:
    """Il registro dei plugin di Claude Code c'è ma non si legge: non dice se Arturo è installato."""
    if not f.exists():
        return False
    try:
        return not isinstance(json.loads(f.read_text(encoding="utf-8-sig")), dict)
    except (OSError, ValueError):
        return True


def togli_plugin() -> list:
    """Toglie plugin e catalogo. I comandi da rifare, vuoto se è andato tutto bene. Con un registro che non si legge
    prova lo stesso, e il comando resta da rifare se dopo il registro è ancora rotto: fino al 16/12/2026 saltava il
    passo e il comando diceva FATTO (#7598)."""
    orsa, da_rifare = radice_orsa(), []
    installati, cataloghi = (orsa / "plugins" / n for n in ("installed_plugins.json", "known_marketplaces.json"))
    passi = []
    if aggiornamenti.installato(orsa, PLUGIN_GRAFICA):  # prima di Arturo: dopo, il suo catalogo non c'è più
        passi.append(("uninstall", f"{PLUGIN_GRAFICA}@{MERCATO}"))
    if aggiornamenti.installato(orsa) or registro_rotto(installati):
        passi.append(("uninstall", PLUGIN))
    if MERCATO in aggiornamenti.leggi(cataloghi) or registro_rotto(cataloghi):
        passi.append(("marketplace", "remove", MERCATO))
    for passo in passi:
        esito = aggiornamenti._claude(*passo, env_extra={"ARTURO_AGGIORNAMENTI": "manuali"})
        if esito.returncode != 0:
            da_rifare.append("claude plugin " + " ".join(passo))
            print(f"claude plugin {passo[0]}: {(esito.stderr or esito.stdout).strip()[:200]}", file=sys.stderr)
        elif registro_rotto(installati if passo[0] == "uninstall" else cataloghi):
            da_rifare.append("claude plugin " + " ".join(passo))
            print(f"{installati if passo[0] == 'uninstall' else cataloghi} non si legge: non so se Arturo è uscito. "
                  "Correggi quel file, o chiedi a Claude Code di farlo.", file=sys.stderr)
    return da_rifare


def lascia(si: bool, prova: bool, dati_server: bool) -> int:
    orsa = radice_orsa()
    if not (impostazioni.CODICE / "impostazioni" / "arturo.json").exists():
        print("LASCIA: Arturo è installato come clone in ~/.claude, insieme ai tuoi file. Prima passa al plugin con "
              f"{comando_arturo()} migra, che li separa. Poi rilancia questo comando.", file=sys.stderr)
        return 1
    try:
        settings, nuovi = settings_senza_arturo(orsa)
    except (OSError, ValueError) as errore:
        print(f"LASCIA: non leggo le impostazioni ({errore}). Niente è cambiato.", file=sys.stderr)
        return 1
    righe = impostazioni._differenze(settings, nuovi)
    numeri = segnalazioni_da_ritirare()
    print(piano(righe, numeri, dati_server, iscritto()))
    if prova:
        return 0
    aperte = aggiornamenti.processi_claude()
    if aperte:
        print(f"LASCIA: ci sono {aperte} sessioni di Claude Code aperte, e resterebbero senza guardie. Chiudile e "
              "rilancia da un Terminale. Niente è cambiato.", file=sys.stderr)
        return 1
    if not si:
        if not sys.stdin.isatty():
            print("LASCIA: per farlo senza la domanda aggiungi --si. Niente è cambiato.", file=sys.stderr)
            return 1
        if input("Procedo? Scrivi sì: ").strip().lower() not in ("sì", "si", "s", "sí"):
            print("Niente è cambiato.")
            return 1
    if dati_server and not cancella_dal_server(numeri):
        import segnala  # noqa: PLC0415
        print("LASCIA: sul server è rimasto qualcosa, e senza Arturo da qui non si cancella più. Riprova fra poco, "
              f"oppure rilancia senza --dati-server e scrivi a {segnala.EMAIL}. Le impostazioni e il "
              "plugin non sono cambiati.", file=sys.stderr)
        return 1
    try:
        if righe:
            shutil.copy2(str(orsa / "settings.json"), str(orsa / COPIA))
            impostazioni._scrivi(orsa / "settings.json", nuovi)
        # Senza le voci i due registri non dicono più il vero: un'installazione dopo ripartirebbe da lì.
        togli_file(orsa / "data" / "arturo-impostazioni.lock")
        togli_file(orsa / "data" / "arturo-sandbox.json")
    except OSError as errore:
        print(f"LASCIA: settings.json non si scrive ({errore}). Il plugin resta acceso: rilancia il comando.",
              file=sys.stderr)
        return 1
    problemi = []
    if terminale_di_arturo() and schede_mac.ripristina() != 0:
        problemi.append("il profilo del Terminale è ancora \"Arturo\": cambialo in Terminale, Impostazioni, Profili")
    da_rifare = togli_plugin()
    if da_rifare:
        problemi.append("il plugin non è uscito del tutto: lancia " + " e poi ".join(da_rifare))
    for problema in problemi:
        print(f"DA FARE: {problema}.", file=sys.stderr)
    for dove in alias_nel_profilo():
        print(f"DA FARE: togli la riga `alias arturo=` in {dove}.")
    if not da_rifare:
        print("FATTO: Arturo non c'è più. I tuoi file sono ancora in ~/.claude: data, personale, CLAUDE.md e skills.")
    return 1 if problemi else 0


def main(argv: list) -> int:
    if argv and argv[0] in ("-h", "--help", "aiuto"):
        print(__doc__)
        return 0
    ignote = [a for a in argv if a not in OPZIONI]
    if ignote:
        print(f"arturo lascia: non conosco {ignote[0]} ({', '.join(OPZIONI)})", file=sys.stderr)
        return 2
    return lascia("--si" in argv, "--prova" in argv, "--dati-server" in argv)
