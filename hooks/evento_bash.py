#!/usr/bin/env python3
"""La parte Python di bash-dispatcher.sh: un processo al posto di tre, e le guardie dalla cache (#6327, 22/11/2026).

Modulo del dispatcher, non un hook. Tre comandi:

  evento_bash.py leggi [crlf]
      Legge su stdin il JSON del PreToolUse e scrive su stdout quattro campi: il comando com'è scritto
      (COMMAND), il comando che leggono le guardie (GUARD_COMMAND), la copia dell'evento col comando delle
      guardie (GUARD_INPUT) e il tool_use_id. La prima riga dà la lunghezza in byte di ognuno, poi i campi
      seguono attaccati: il dispatcher li legge con un solo `$(...)`, che legge a blocchi. Un separatore
      nullo obbligava `read -d ''`, che da una pipe legge un byte alla volta (430 ms su 300.000 caratteri).
      Prima servivano jq e due python3, uno per gli heredoc e uno per la copia: su un Mac erano circa 50 ms a
      ogni comando Bash.
      GUARD_COMMAND è il comando senza gli heredoc inerti (heredoc.py, Heredoc.dati) e senza il suffisso `.exe`
      in fondo alle parole. Con `crlf` (Git Bash su Windows) il CR davanti a un LF si toglie, come faceva il
      dispatcher. Un campo che non si costruisce esce vuoto, e il dispatcher chiede conferma: una guardia non
      riceve mai meno di quello che bash esegue.
      I campi seguono le regole della shell di prima: gli a capo in coda spariscono, come in `$(...)`, e un
      byte nullo sparisce, come lo toglieva bash.

  evento_bash.py prefiltra [crlf] [nocase] [zsh]
      Come `leggi`, con due campi in più: le viste del pre-filtro (hooks/prefiltro_bash.py), cioè le guardie
      che devono partire, e il comando ridotto di comms-prefilter, vuoto se nessun ramo lo chiede. `nocase`
      confronta i nomi dei programmi senza maiuscole (macOS e Windows), `zsh` cerca i glob nelle opzioni. Lo
      usa il dispatcher dal 22/11/2026 (#6327): prima i confronti erano regex di bash, 13 µs per carattere.

  evento_bash.py esegui FILE [ARG...]
      Esegue lo script FILE come `python3 FILE ARG...`, ma dal bytecode in __pycache__: uno script lanciato
      direttamente si ricompila dal sorgente a ogni avvio, e per block-dangerous (4.000 righe) erano circa 19
      ms su 65. Il bytecode è a hash controllato (PEP 552): Python lo usa solo se l'impronta del sorgente è
      quella di quando l'ha compilato, anche dopo una modifica nello stesso secondo e con la stessa
      lunghezza. Se la cartella non è scrivibile, Python compila in memoria come prima. Codice d'uscita,
      stdout e stderr sono quelli dello script. Con ARTURO_RESTANTE=N lo script ha al massimo N secondi (fra
      0,5 e 25): oltre esce con 1, e il dispatcher chiede conferma (#6363).

Solo libreria standard, Python 3.8 o successivo.
"""
import os
import sys

# Su Windows il suffisso `.exe` in fondo a una parola si toglie prima di ogni confronto: `rm.exe` è `rm`
# (revisione del 10/11/2026, HK-1). È la regex del ciclo che stava nel dispatcher (_RE_EXE), con la classe
# [[:space:]] di bash scritta per intero: `\s` di Python conta anche gli spazi Unicode.
_SPAZI = " \t\n\r\f\v"
_RE_EXE = None
# Gli argomenti di cp, mv, rm e simili sono file: lì `unica.exe` resta com'è, o la guardia cerca un file che non c'è
# e una copia lo copre senza conferma (revisione del 13/12/2026, G11). Il nome del programma perde il suffisso.
_RE_ARGOMENTI = None


def _senza_exe(testo):
    global _RE_EXE, _RE_ARGOMENTI
    if ".exe" not in testo.lower():
        return testo
    import re
    if _RE_ARGOMENTI is None:
        _RE_ARGOMENTI = re.compile(r"((?:^|[;&|(`\n])[ \t]*(?:[^\s;&|()`\"']*/)?(?:cp|mv|rm|unlink|ln|install|rsync)"
                                   r"(?:\.exe)?)(?=[ \t])([^;&|()`\n]*)", re.I)
    testo = _RE_ARGOMENTI.sub(lambda m: m.group(1) + re.sub(r"\.(exe)", "\0\\1", m.group(2), flags=re.I), testo)
    return _toglie_exe(testo).replace("\0", ".")


def _toglie_exe(testo):
    global _RE_EXE
    if _RE_EXE is None:
        import re
        _RE_EXE = re.compile("^(.*[^" + _SPAZI + "/\\\\])\\.[Ee][Xx][Ee]([" + _SPAZI + ";&|()<>\"'`].*)?\\Z", re.S)
    while True:
        m = _RE_EXE.match(testo)
        if not m:
            return testo
        testo = m.group(1) + (m.group(2) or "")


def _riduci_heredoc(comando):
    """GUARD_COMMAND prima del suffisso .exe: il comando senza gli heredoc che vanno a un lettore e che nessuno
    esegue (heredoc.py). Un errore tiene il comando intero, come faceva il dispatcher."""
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "arturo_heredoc", os.path.join(os.path.dirname(os.path.abspath(__file__)), "heredoc.py"))
        hd = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(hd)
        # Il dispatcher passava il comando con `<<<`, che aggiunge un a capo: la chiusura di un heredoc in
        # fondo al comando si riconosce solo con quell'a capo.
        return hd.togli((comando + "\n").replace("\r\n", "\n"), lambda h: h.dati()).rstrip("\n")
    except Exception:
        return comando


def _campi(crlf):
    """I quattro campi di `leggi`, più il JSON letto e il testo grezzo dell'evento."""
    return campi_da(sys.stdin.buffer.read().decode("utf-8", "replace"), crlf)


def campi_da(grezzo, crlf):
    """I campi di `_campi` dal testo dell'evento già letto: lo usa anche hooks/dispatcher.py (#6492)."""
    import json
    campi = ["", "", "", ""]
    try:
        dati = json.loads(grezzo)
    except Exception:
        dati = None
    comando = ""
    if isinstance(dati, dict) and isinstance(dati.get("tool_input"), dict):
        valore = dati["tool_input"].get("command")
        if isinstance(valore, str):
            comando = valore
        elif valore is not None and valore is not False:
            comando = json.dumps(valore)
    # Un surrogato isolato (`\ud800` nel JSON) non si scrive in UTF-8: diventa `?` qui e in ogni copia.
    comando = comando.encode("utf-8", "replace").decode("utf-8").replace("\0", "").rstrip("\n")
    if crlf:
        comando = comando.replace("\r\n", "\n")
    campi[0] = comando
    guardie = _riduci_heredoc(comando)
    if crlf:
        guardie = guardie.replace("\r\n", "\n")
    guardie = _senza_exe(guardie)
    campi[1] = guardie
    if isinstance(dati, dict):
        try:
            copia = dict(dati)
            copia["tool_input"] = dict(dati.get("tool_input") or {})
            copia["tool_input"]["command"] = guardie
            campi[2] = json.dumps(copia)
        except Exception:
            campi[2] = ""
        uso = dati.get("tool_use_id")
        campi[3] = uso if isinstance(uso, str) and "\0" not in uso else ""
    return campi, dati, grezzo


def _scrivi(campi):
    dati_campi = [c.encode("utf-8", "replace") for c in campi]
    testa = " ".join(str(len(c)) for c in dati_campi).encode("ascii") + b"\n"
    sys.stdout.buffer.write(testa + b"".join(dati_campi))
    return 0


def leggi(crlf):
    return _scrivi(_campi(crlf)[0])


def prefiltra(opzioni):
    """I campi di `leggi`, poi le viste del pre-filtro (hooks/prefiltro_bash.py) separate da spazi e il comando
    ridotto di comms-prefilter. Un errore del pre-filtro dà la sola vista `errore`, e il dispatcher chiede
    conferma: una guardia che non si sa se serve non si salta."""
    campi, dati, grezzo = _campi("crlf" in opzioni)
    viste, ridotto = viste_da(campi, dati, grezzo, opzioni)
    return _scrivi(campi + [" ".join(viste), ridotto or ""])


def viste_da(campi, dati, grezzo, opzioni):
    """Le viste del pre-filtro e il comando ridotto (None se nessun ramo lo chiede), dai campi di `campi_da`."""
    viste, ridotto = [], None
    if campi[0] and isinstance(dati, dict):
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                "arturo_prefiltro_bash", os.path.join(os.path.dirname(os.path.abspath(__file__)), "prefiltro_bash.py"))
            pf = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(pf)
            viste, ridotto = pf.analizza(campi[0], campi[1], grezzo, dati, senza_maiuscole="nocase" in opzioni,
                                         windows="crlf" in opzioni, zsh="zsh" in opzioni)
        except Exception:
            viste, ridotto = ["errore"], None
    return viste, ridotto


def _bytecode_controllato(percorso):
    """Il bytecode di `percorso` a hash controllato, se manca o è di un altro tipo. Un errore non conta:
    Python compila in memoria."""
    if sys.dont_write_bytecode:
        return
    try:
        import importlib.util
        pyc = importlib.util.cache_from_source(percorso)
        try:
            with open(pyc, "rb") as f:
                testa = f.read(8)
            # Byte 4-7: i flag di PEP 552. 3 = a hash, da controllare sul sorgente a ogni avvio.
            if testa[:4] == importlib.util.MAGIC_NUMBER and int.from_bytes(testa[4:8], "little") == 3:
                return
        except OSError:
            pass
        import py_compile
        py_compile.compile(percorso, cfile=pyc, doraise=True,
                           invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH)
    except Exception:
        pass


def esegui(percorso, argomenti):
    import importlib.util
    # ARTURO_RESTANTE: i secondi che restano all'hook, scritti dal dispatcher a ogni guardia (25 meno quelli già
    # passati). Oltre, la guardia esce con 1 e il dispatcher chiede conferma. Senza, su 90.000 caratteri di `curl`
    # ripetuti block-dangerous impiegava 83 secondi: Claude Code ferma l'hook dopo 30, e il comando partiva senza
    # giudizio (22/11/2026, #6363). faulthandler conta da un suo thread, anche su Windows e dentro una regex.
    restante = os.environ.get("ARTURO_RESTANTE")
    if restante is not None:
        try:
            import faulthandler
            faulthandler.dump_traceback_later(min(max(float(restante), 0.5), 25.0), exit=True)
        except Exception:
            pass
    percorso = os.path.abspath(percorso)
    _bytecode_controllato(percorso)
    sys.argv = [percorso] + list(argomenti)
    # Come per uno script: la sua cartella è la prima dove cerca i moduli.
    sys.path[0] = os.path.dirname(percorso)
    spec = importlib.util.spec_from_file_location("__main__", percorso)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules["__main__"] = modulo
    spec.loader.exec_module(modulo)
    return 0


def main():
    if sys.argv[1:2] == ["leggi"]:
        return leggi(sys.argv[2:3] == ["crlf"])
    if sys.argv[1:2] == ["prefiltra"]:
        return prefiltra(set(sys.argv[2:]))
    if sys.argv[1:2] == ["esegui"] and len(sys.argv) >= 3:
        return esegui(sys.argv[2], sys.argv[3:])
    sys.stderr.write("uso: evento_bash.py leggi [crlf] | prefiltra [crlf] [nocase] [zsh] | esegui FILE [ARG...]\n")
    return 64


if __name__ == "__main__":
    sys.exit(main())
