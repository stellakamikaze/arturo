"""Il plugin della grafica, arturo-grafica: anatomy e diagram-design fuori dal plugin di Arturo (#7545, 16/12/2026).

Claude Code non sa nascondere una skill di un plugin, quindi un'aggiunta fatta di skill è un plugin a parte, nello stesso
catalogo. Lo accende e lo spegne `arturo aggiunte` (bin/aggiunte.py). Qui sta il lavoro sul plugin:

  metti(orsa)      lo installa o lo aggiorna, dopo aver verificato tag firmato, sha del catalogo e MANIFEST
  togli(orsa)      lo disinstalla
  da_fare(orsa)    cosa manca perché il computer sia come la scelta: "metti", "togli", "aggiorna" o ""
  allinea(orsa)    lo fa: la chiamano /aggiorna, la chiusura e l'avvio (bin/aggiornamenti.py)
  avvio(r, orsa)   la riga dell'avvio, e il lancio staccato

La chiave che verifica è quella di Arturo (l'ancora, o la copia di Arturo che gira): il pacchetto della grafica non
porta una chiave sua. Il segno di questo computer sta in session-env/arturo-grafica.json: `messa` dice che l'ha
installato Arturo. Se poi il plugin non c'è più l'ha tolto la persona, e Arturo non lo rimette da solo.

Solo libreria standard, Python 3.8 o successivo.
"""
from __future__ import annotations

import contextlib
import io
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(os.path.realpath(__file__)).parent))
sys.path.append(str(Path(os.path.realpath(__file__)).parent.parent / "hooks"))
import aggiornamenti as agg  # noqa: E402
import aggiunte  # noqa: E402
import fiducia  # noqa: E402
from radici import PLUGIN_GRAFICA, SKILL_GRAFICA, comando_arturo, radice_arturo, senza_persona  # noqa: E402

GRUPPO = "grafica"
ID = f"{PLUGIN_GRAFICA}@arturo"
NOMI = " e ".join(SKILL_GRAFICA)


def file_segno(orsa: Path) -> Path:
    return orsa / "session-env" / "arturo-grafica.json"


def _segna(orsa: Path, **voci) -> None:
    try:
        agg.scrivi(file_segno(orsa), dict(agg.leggi(file_segno(orsa)), provato=time.time(), **voci))
    except OSError:
        pass


def messa(orsa: Path) -> bool:
    return bool(agg.leggi(file_segno(orsa)).get("messa"))


def installata(orsa: Path) -> dict:
    return agg.installato(orsa, PLUGIN_GRAFICA)


def spenta(orsa: Path) -> bool:
    return GRUPPO in aggiunte.spente(orsa, agg.leggi(orsa / "data" / "arturo-impostazioni.lock"))


def _diversa(orsa: Path, sha: str) -> tuple:
    """(motivo, compromessa) se la copia installata non è il rilascio verificato `sha`; ("", False) se lo è."""
    voce = installata(orsa)
    if voce.get("gitCommitSha") != sha:
        return f"Claude Code ha installato {str(voce.get('gitCommitSha'))[:12]}, non lo sha verificato {sha[:12]}", True
    estranee = agg.dichiarazioni_estranee(voce)
    if estranee:
        return estranee, True
    controllo = fiducia.controlla(Path(str(voce.get("installPath") or "")), orsa,
                                  fiducia.firmatari_per(radice_arturo(), orsa))
    if controllo["firma"] != "ok":
        return controllo["motivo"], controllo["firma"] != "non-verificabile"
    diversi = controllo["cambiati"] + controllo["mancano"]
    return (f"la copia installata non è come il MANIFEST firmato ({', '.join(diversi[:3])})", True) if diversi else ("", False)


def metti(orsa: Path) -> int:
    """0 installato o già a posto, 1 non riuscito, 3 possibile compromissione, 4 firma non verificabile. Stampa l'esito."""
    rc, tag, sha = agg.verifica_catalogo(orsa, nome=PLUGIN_GRAFICA)
    if rc == 2:
        if not _diversa(orsa, sha)[0]:
            _segna(orsa, messa=True, esito="", compromesso=False)
            print(f"GRAFICA: {tag} è già installato.")
            return 0
        # Su una versione già installata `claude plugin install` non riscrive i file (#5480): si toglie e si rimette.
        rc, tag, sha = agg.verifica_catalogo(orsa, anche_installato=True, nome=PLUGIN_GRAFICA)
        if rc == 0:
            agg._claude("uninstall", ID, timeout=120)
    if rc != 0:
        return rc
    esito = agg._claude("update" if installata(orsa) else "install", ID)
    if esito.returncode != 0:
        print(f"GRAFICA NON INSTALLATA: claude plugin non è riuscito ({(esito.stderr or esito.stdout).strip()[:200]}).",
              file=sys.stderr)
        return 1
    motivo, compromessa = _diversa(orsa, sha)
    if motivo:
        fuori = agg._claude("uninstall", ID, timeout=120).returncode == 0 and not installata(orsa)
        if not fuori:
            fuori = agg._claude("disable", ID, timeout=120).returncode == 0
        resta = "L'ho tolta." if fuori else f"Non sono riuscito a toglierla: claude plugin uninstall {ID}."
        if compromessa:
            print(f"POSSIBILE COMPROMISSIONE: il plugin della grafica non è quello firmato ({motivo}). {resta} Si segnala "
                  "con /segnala, o in privato come dice SECURITY.md.", file=sys.stderr)
            return 3
        print(f"FIRMA NON VERIFICABILE: {motivo}. {resta}", file=sys.stderr)
        return 4
    _segna(orsa, messa=True, esito="", compromesso=False)
    print(f"GRAFICA: installato {tag}, firma verificata. Le skill {NOMI} ci sono dalla prossima apertura di Claude Code.")
    return 0


def togli(orsa: Path) -> int:
    if installata(orsa):
        esito = agg._claude("uninstall", ID, timeout=120)
        if esito.returncode != 0 or installata(orsa):
            print(f"GRAFICA NON TOLTA: claude plugin uninstall non è riuscito "
                  f"({(esito.stderr or esito.stdout).strip()[:200]}).", file=sys.stderr)
            return 1
        print(f"GRAFICA: tolto il plugin con {NOMI}.")
    _segna(orsa, messa=False, esito="", compromesso=False)
    return 0


def da_rifare(orsa: Path) -> None:
    """La persona l'ha appena chiesta e non è arrivata: l'avvio dopo ci prova, anche se prima l'aveva tolta lei."""
    _segna(orsa, messa=False, compromesso=False)
    try:
        agg.scrivi(file_segno(orsa), dict(agg.leggi(file_segno(orsa)), provato=0))
    except OSError:
        pass


def da_fare(orsa: Path) -> str:
    if not agg.installato(orsa):
        return ""  # senza la voce di Arturo il registro dei plugin non dice niente di sicuro
    c_e = installata(orsa)
    if spenta(orsa):
        return "togli" if c_e and messa(orsa) else ""
    sorgente = agg.voce_catalogo(orsa, PLUGIN_GRAFICA).get("source")
    if not isinstance(sorgente, dict):
        return ""
    if c_e:
        return "aggiorna" if agg.numero(str(sorgente.get("ref"))) > agg.numero(str(c_e.get("version"))) else ""
    if messa(orsa):
        return ""  # l'ha tolto la persona, dal pannello /plugin o con claude plugin uninstall
    import impostazioni  # noqa: PLC0415
    # Prima di /setup la persona non ha ancora scelto: chi installa adesso parte senza.
    return "" if aggiunte.nuova(impostazioni, orsa) else "metti"


def allinea(orsa: Path) -> int:
    """Porta il plugin alla scelta della persona. Un giro non riuscito resta nel segno, e lo dice l'avvio."""
    cosa = da_fare(orsa)
    if not cosa:
        return 0
    errori = io.StringIO()
    with contextlib.redirect_stderr(errori):
        rc = togli(orsa) if cosa == "togli" else metti(orsa)
    testo = errori.getvalue().strip()
    if rc != 0:
        _segna(orsa, esito=testo.splitlines()[-1][:240] if testo else "motivo sconosciuto", compromesso=rc == 3)
        print(testo, file=sys.stderr)
    return rc


def avvio(r: Path, orsa: Path) -> str:
    """La riga dell'avvio, "" se non c'è niente da dire. Lancia `aggiunte` staccato, al massimo una volta all'ora."""
    if senza_persona():
        return ""
    segno, cosa = agg.leggi(file_segno(orsa)), da_fare(orsa)
    if cosa and segno.get("compromesso"):
        return (f"ARTURO: {agg.COMPROMISSIONE}. {segno.get('esito')} Dillo alla persona con queste parole, e proponi "
                "/segnala o la segnalazione privata di SECURITY.md.")
    if cosa not in ("metti", "togli"):
        return ""
    comando = f"{comando_arturo()} aggiunte {'accendi' if cosa == 'metti' else 'spegni'} {GRUPPO}"
    if agg.manuali(r):
        return "" if cosa == "togli" else (
            f"ARTURO: le skill {NOMI} stanno ora in un plugin a parte, e con gli aggiornamenti a mano non lo installo da "
            f"solo. Dillo alla persona in una frase: col suo sì lancia {comando}")
    if time.time() - float(segno.get("provato") or 0) < agg.ORA or not agg.avvia_staccato(r, "aggiunte"):
        return ""
    if cosa == "togli":
        return ""
    if segno.get("esito"):
        return (f"ARTURO: il plugin con {NOMI} non si è ancora installato ({segno['esito']}). Ci riprovo adesso. Dillo "
                "alla persona in una frase.")
    return (f"ARTURO: le skill {NOMI} stanno ora in un plugin a parte, {PLUGIN_GRAFICA}. Lo installo adesso: ci sono dalla "
            "prossima apertura di Claude Code. Dillo alla persona in una frase.")


def stato(orsa: Path) -> str:
    """Lo stato del gruppo nell'elenco di `arturo aggiunte`."""
    c_e = bool(installata(orsa))
    if spenta(orsa):
        return "spenta, ma il plugin è ancora installato" if c_e else "spenta"
    if c_e:
        return "accesa"
    if messa(orsa):
        return "accesa, ma il plugin è stato tolto: per rimetterlo, arturo aggiunte accendi grafica"
    return "accesa, da installare: ci pensa la prossima apertura, o subito arturo aggiunte accendi grafica"
