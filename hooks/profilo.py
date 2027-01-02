#!/usr/bin/env python3
"""Il profilo di una config: lega la config a un committente e ferma le letture verso le altre (#7123, 11/12/2026).

Chi ha due config di Claude Code sullo stesso computer (personale e azienda) può aprire per sbaglio la cartella
personale con l'account dell'azienda, o leggere da lì un file dell'altra. Il profilo sta in
<config>/arturo/profilo.json. Senza quel file questo hook tace.

  {"committente": "Azienda",                  il nome che esce nei messaggi
   "organizzazione": "0f3c…",                 l'organizationUuid atteso nel login di Claude Code
   "cartelle": ["~/Lavoro/azienda"],          le cartelle di questo profilo
   "radici_vietate": ["~/.claude", "~/Privato"],  le cartelle che questa config non legge
   "rigido": false}                           true: se l'account o la cartella non tornano, la sessione si ferma

Si vietano da sole anche le altre config (~/.claude, ~/.claude-*, e quelle fra le radici vietate) che hanno un
profilo con un altro committente, con le loro cartelle. Fra un permesso e un divieto vince il percorso più
preciso. Permessi: questa config, le sue cartelle, i percorsi di arturo/collegamenti-ammessi.txt, il codice di
Arturo.

Hook, dentro hub.py:
- PreToolUse (Read, Grep, Edit, Write, Bash, Monitor): un percorso in una radice vietata è un no. Una ricerca
  ricorsiva in una cartella che contiene una radice vietata chiede conferma.
- UserPromptSubmit: col profilo rigido e un problema, il messaggio si ferma (uscita 2).
Con un profilo.json illeggibile, o se il controllo si rompe, lo strumento chiede conferma: tacere lascerebbe
passare la lettura.

Il fascicolo di un'altra persona (25/12/2026, #5710), anche senza profilo.json: dopo `arturo fascicolo importa` Claude
legge da solo i todo, i riepiloghi e la scheda del progetto. Per gli altri testi arrivati col fascicolo
(data/fascicoli/ e data/memory/importati/) chiede conferma (fascicolo_altrui()). È il limite già deciso per Codex.

È una guardia contro lo sbaglio, non contro chi vuole aggirarla: un percorso costruito a pezzi da uno script, o
una variabile che non si risolve, passa. Solo libreria standard, Python 3.8 o successivo.
"""
from __future__ import annotations

import fnmatch
import json
import os
import re
import sys
import unicodedata
from pathlib import Path
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from radici import _corto, radice_arturo, radice_orsa  # noqa: E402

FILE = "profilo.json"
AMMESSI = "collegamenti-ammessi.txt"
# Col clone il codice di Arturo sta in ~/.claude, che per l'altra config può essere vietata: queste cartelle
# sono codice, non dati della persona.
CODICE = ("bin", "hooks", "shared")
TETTO_PAROLE = 400
_PIEGA = sys.platform in ("darwin", "win32")


def piega(p: str) -> str:
    """Il percorso come lo confronta il disco. Sul Mac un accento ha due forme (NFC e NFD) per lo stesso file: con
    una sola delle due il divieto saltava (13/12/2026, #7523). Su Linux sono due file diversi, e restano due."""
    if sys.platform == "darwin":
        return unicodedata.normalize("NFC", p.casefold())
    return p.casefold() if _PIEGA else p


def _casa() -> str:
    return os.environ.get("HOME") or os.path.expanduser("~")


def _nativo(p: str) -> str:
    """`/c/Users/x` di Git Bash come `C:/Users/x`, e `~` espansa sulla home della sessione."""
    if os.name == "nt":
        p = re.sub(r"^/([a-zA-Z])(?=/|$)", lambda m: m.group(1).upper() + ":", p)
        p = re.sub(r"^([a-zA-Z]:)$", r"\1/", p)
    if p == "~" or p.startswith(("~/", "~\\")):
        p = _nativo(_casa()) + p[1:]
    return p


def forme(p: str, base: str = "") -> List[str]:
    """Il percorso assoluto, come è scritto e coi link risolti. Vuoto se non si può sapere."""
    p = _nativo(p)
    if not p or "\0" in p:
        return []
    if not os.path.isabs(p):
        if not base:
            return []
        p = os.path.join(_nativo(base), p)
    scritto = os.path.normpath(p)
    fuori = [scritto]
    try:
        fuori.append(os.path.realpath(scritto))
    except (OSError, ValueError):
        pass
    return list(dict.fromkeys(piega(x) for x in fuori))


def dentro(figlio: str, padre: str) -> bool:
    return figlio == padre or figlio.startswith(padre.rstrip(os.sep) + os.sep)


# --- Il file ------------------------------------------------------------------------------------------------

def leggi(radice) -> Optional[dict]:
    """Il profilo della config, None se non c'è. ValueError se il file non è un profilo valido."""
    f = Path(radice) / "arturo" / FILE
    try:
        testo = f.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError) as e:
        raise ValueError(f"{_corto(f)} non si legge: {e}")
    try:
        d = json.loads(testo)
    except ValueError as e:
        raise ValueError(f"{_corto(f)} non è JSON valido: {e}")
    if not isinstance(d, dict):
        raise ValueError(f"{_corto(f)} non è un oggetto JSON")
    for campo in ("committente", "organizzazione"):
        if not isinstance(d.get(campo, ""), str):
            raise ValueError(f"{_corto(f)}: {campo} non è un testo")
    for campo in ("cartelle", "radici_vietate"):
        v = d.get(campo, [])
        if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
            raise ValueError(f"{_corto(f)}: {campo} non è un elenco di percorsi")
    if not isinstance(d.get("rigido", False), bool):
        raise ValueError(f"{_corto(f)}: rigido vuole true o false")
    return d


def radice_di(dati: dict) -> Path:
    """La config della sessione: dal transcript (<config>/projects/…), che un progetto non può spostare con
    CLAUDE_CONFIG_DIR nell'env dei suoi settings; senza, quella di radici.radice_orsa()."""
    p = str(dati.get("transcript_path") or "")
    su = os.path.dirname(os.path.expanduser(p)) if p else ""
    while su and os.path.dirname(su) != su:
        if os.path.basename(su) == "projects":
            return Path(os.path.dirname(su))
        su = os.path.dirname(su)
    return radice_orsa()


def account(radice) -> Dict[str, str]:
    """L'organizzazione del login di Claude Code. Per la config predefinita .claude.json sta nella home."""
    radice = Path(radice)
    casa = Path(_nativo(_casa()))
    posti = [radice / ".claude.json"]
    if forme(str(radice))[-1:] == forme(str(casa / ".claude"))[-1:]:
        posti.insert(0 if not os.environ.get("CLAUDE_CONFIG_DIR") else 1, casa / ".claude.json")
    for f in posti:
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        o = d.get("oauthAccount") if isinstance(d, dict) else None
        if isinstance(o, dict) and o.get("organizationUuid"):
            return {"uuid": str(o["organizationUuid"]), "nome": str(o.get("organizationName") or "")}
    return {}


# --- Le regole ----------------------------------------------------------------------------------------------

class Regole:
    def __init__(self, radice, profilo: dict) -> None:
        self.radice = Path(radice)
        self.profilo = profilo
        self.nome = profilo.get("committente") or "senza nome"
        self.permesse: List[str] = []
        self.vietate: List[Tuple[str, str]] = []  # (percorso, di chi è)
        sua = forme(str(self.radice))
        for p in [str(self.radice)] + profilo.get("cartelle", []) + self._ammessi() + self._codice():
            self.permesse += forme(p)
        self.scritte: List[str] = []
        for p in profilo.get("radici_vietate", []):
            self._vieta(p, "una cartella che il profilo vieta", sua)
        for altra, d in self._altre():
            di = f"il profilo {d.get('committente') or 'senza nome'}"
            for p in [str(altra)] + d.get("cartelle", []):
                self._vieta(p, di, sua)

    def _vieta(self, p: str, di: str, sua: List[str]) -> None:
        predefinita = forme(os.path.join(_casa(), ".claude"))
        for q in forme(p):
            if q in sua:
                continue
            if q not in [v for v, _ in self.vietate]:
                self.vietate.append((q, di))
            if q in predefinita:  # la config predefinita tiene anche un file accanto, nella home
                self.vietate.append((q + ".json", di))

    def _ammessi(self) -> List[str]:
        try:
            righe = (self.radice / "arturo" / AMMESSI).read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            return []
        return [r.strip() for r in righe if r.strip() and not r.strip().startswith("#")]

    @staticmethod
    def _codice() -> List[str]:
        return [str(radice_arturo() / c) for c in CODICE]

    def _altre(self) -> List[Tuple[Path, dict]]:
        """Le altre config con un profilo di un altro committente."""
        casa = Path(_nativo(_casa()))
        try:
            candidate = [casa / ".claude"] + sorted(casa.glob(".claude-*"))
        except OSError:
            candidate = [casa / ".claude"]
        candidate += [Path(_nativo(p)) for p in self.profilo.get("radici_vietate", [])]
        fuori, visti = [], set(forme(str(self.radice)))
        for c in candidate:
            chiave = (forme(str(c)) or [""])[-1]
            if not chiave or chiave in visti:
                continue
            visti.add(chiave)
            try:
                d = leggi(c)
            except ValueError:
                continue
            if d and piega(str(d.get("committente") or "")) != piega(str(self.profilo.get("committente") or "")):
                fuori.append((c, d))
        return fuori

    def vietato(self, p: str, base: str = "") -> Optional[Tuple[str, str]]:
        """(percorso, di chi è) se `p` cade in una radice vietata. Vince il percorso più preciso."""
        for q in forme(p, base):
            no = max((v for v in self.vietate if dentro(q, v[0])), key=lambda v: len(v[0]), default=None)
            permessa = max((len(a) for a in self.permesse if dentro(q, a)), default=0)
            if no and len(no[0]) >= permessa:
                return q, no[1]
            if any(c in q for c in "*?["):
                trovato = self._jolly(q, permessa)
                if trovato:
                    return trovato
        return None

    def _jolly(self, q: str, permessa: int = 0) -> Optional[Tuple[str, str]]:
        """`~/.cl*/x`: i pezzi del percorso con un jolly combaciano con quelli di una radice vietata?
        Una radice vietata più corta della cartella permessa che contiene `q` non conta (`~/.claude/hooks/*.py`)."""
        pezzi = q.split(os.sep)
        for v, di in self.vietate:
            suoi = v.split(os.sep)
            if len(v) < permessa:
                continue
            if len(pezzi) >= len(suoi) and all(fnmatch.fnmatchcase(b, a) for a, b in zip(pezzi, suoi)):
                return q, di
        return None

    def sopra(self, p: str, base: str = "") -> Optional[Tuple[str, str]]:
        """(radice vietata, di chi è) se la cartella `p` ne contiene una."""
        for q in forme(p, base):
            for v, di in self.vietate:
                if v != q and dentro(v, q):
                    return v, di
        return None


def problemi(radice, profilo: dict, cwd: str) -> List[str]:
    """Cosa non torna fra il profilo e la sessione: l'account, la cartella."""
    fuori = []
    atteso = profilo.get("organizzazione") or ""
    if atteso:
        a = account(radice)
        if not a:
            fuori.append("non trovo l'organizzazione del login di Claude Code")
        elif a["uuid"] != atteso:
            fuori.append(f"l'account collegato è di un'altra organizzazione ({a['nome'] or a['uuid'][:8]})")
    no = Regole(radice, profilo).vietato(cwd) if cwd else None
    if no:
        fuori.append(f"la cartella {_corto(Path(cwd))} è di {no[1]}")
    return fuori


# --- I percorsi di uno strumento ----------------------------------------------------------------------------

_RICORSIVI = frozenset("rg ag ack tar rsync zip 7z".split())
_RICORSIVI_CON_R = frozenset("grep egrep fgrep cp scp".split())
_FIND_FA = frozenset("-exec -execdir -ok -okdir -delete".split())
_MESSAGGIO_GIT = re.compile(r"(\bgit\b[^;&|\n]*?\s(?:-m|-am|--message)[= ]\s*)(['\"])((?:(?!\2).)*)\2", re.DOTALL)


def _nel_testo(regole: Regole, testo: str) -> Optional[Tuple[str, str]]:
    """Una radice vietata scritta nel comando, anche dentro il codice di un interprete o fra virgolette."""
    piatto = re.sub(r"/{2,}", "/", testo.replace("\\", "/"))
    casa = [c.replace(os.sep, "/") for c in forme(_casa())]
    cercato = piega(piatto)
    for v, _ in regole.vietate:
        dritto = v.replace(os.sep, "/").rstrip("/")
        if not dritto:
            continue
        modi = [dritto]
        if re.match(r"^[a-zA-Z]:/", dritto):
            modi.append("/" + dritto[0] + dritto[2:])
        for c in casa:
            if dritto.startswith(c + "/"):
                resto = dritto[len(c):]
                modi += [piega(t) + resto for t in ("~", "$HOME", "${HOME}", '"$HOME"', '"${HOME}"', "$USERPROFILE",
                                                   "%USERPROFILE%", "$env:USERPROFILE")]
        for modo in modi:
            for m in re.finditer(r"(?<![\w./~-])" + re.escape(modo) + r"(?![\w.-])([^\s'\";|&()<>`]*)", cercato):
                no = regole.vietato(v + m.group(1).replace("/", os.sep))
                if no:
                    return no
    return None


def _parole(args: List[str]) -> List[str]:
    fuori = []
    for a in args:
        a = re.sub(r"^(?:\d*|&)[<>]+[|&]?", "", a)
        if a.startswith("-") and "=" not in a:
            continue
        for x in ([a, a.split("=", 1)[1]] if "=" in a else [a]):
            x = x[1:] if x.startswith("@") else x
            if x and "://" not in x and not x.startswith(("//", "\\\\", "-")):
                fuori.append(x)
    return fuori


def giudica_bash(regole: Regole, comando: str, cwd: str) -> Optional[Tuple[str, str, str]]:
    """(decisione, percorso, di chi è) oppure None."""
    import forma_comando as fc
    # I corpi che un lettore stampa soltanto (cat <<'EOF') e i messaggi di commit sono testo, non letture.
    testo = fc._togli_heredoc(comando, lambda h: h.dati())
    testo = _MESSAGGIO_GIT.sub(lambda m: m.group(0) if "$(" in m.group(3) or "`" in m.group(3)
                               else m.group(1) + "''", testo)
    no = _nel_testo(regole, testo)
    if no:
        return ("deny",) + no
    assegnate = fc._assegnazioni(testo)
    basi = [cwd] if cwd else []
    chiede, contate = None, 0
    for tok, args in fc.comandi(testo):
        nome = fc._nome(tok)
        grezze = _parole([tok] + args if "/" in tok else args)
        parole = []
        for w in grezze:
            if "$" in w:
                w = fc._espandi_variabili(w, assegnate)
            if w:
                parole.append(w)
        for w in dict.fromkeys(parole):
            contate += 1
            if contate > TETTO_PAROLE:
                return chiede
            for b in basi or [""]:
                no = regole.vietato(w, b)
                if no:
                    return ("deny",) + no
        if nome in ("cd", "pushd") and len(basi) < 8:
            meta = parole[0] if parole else _casa()
            basi += [q for b in (basi or [""]) for q in forme(meta, b)[:1] if q not in basi][:8 - len(basi)]
        ricorsivo = nome in _RICORSIVI or (nome == "find" and any(a in _FIND_FA for a in args)) or (
            nome in _RICORSIVI_CON_R and any(a in ("--recursive", "--dereference-recursive", "--archive") or
                                            (re.match(r"^-[a-zA-Z]+$", a) and re.search(r"[rRa]", a))
                                            for a in args))
        if ricorsivo and chiede is None:
            # rg, ag, ack e grep -r senza una cartella cercano in quella del comando
            qui = ["."] if nome not in ("tar", "rsync", "zip", "7z", "cp", "scp") and len(parole) < 2 else []
            for w in parole + qui:
                for b in basi or [""]:
                    sopra = regole.sopra(w, b)
                    if sopra:
                        chiede = ("ask",) + sopra
    return chiede


def giudica(regole: Regole, dati: dict) -> Optional[Tuple[str, str, str]]:
    cwd = str(dati.get("cwd") or "")
    qui = regole.vietato(cwd) if cwd else None
    if qui:
        return ("deny",) + qui
    ti = dati.get("tool_input") or {}
    strumento = dati.get("tool_name")
    if strumento in ("Bash", "Monitor"):
        comando = ti.get("command")
        return giudica_bash(regole, comando, cwd) if isinstance(comando, str) and comando else None
    percorso = str(ti.get("file_path") or ti.get("notebook_path") or ti.get("path") or "")
    if percorso:
        no = regole.vietato(percorso, cwd)
        if no:
            return ("deny",) + no
    if strumento == "Grep":
        sopra = regole.sopra(percorso or cwd, cwd)
        if sopra:
            return ("ask",) + sopra
    return None


# --- L'hook -------------------------------------------------------------------------------------------------

DECISO = []  # le decisioni già scritte su stdout in questo evento


def _decidi(decisione: str, motivo: str) -> None:
    DECISO.append(decisione)
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decisione,
                                             "permissionDecisionReason": motivo}}, ensure_ascii=False))


def _dove(radice) -> str:
    return _corto(Path(radice) / "arturo" / FILE)


def strumento(dati: dict, radice) -> int:
    try:
        profilo = leggi(radice)
        if profilo is None:
            return 0
        regole = Regole(radice, profilo)
        esito = giudica(regole, dati)
    except Exception as e:  # noqa: BLE001 - col profilo rotto tacere lascerebbe passare la lettura
        _decidi("ask", f"Il profilo di questa config non si può applicare ({e}). Conferma solo se il file è di "
                       f"questa config. Per sistemare: correggi {_dove(radice)}.")
        return 0
    if not esito:
        return 0
    decisione, percorso, di = esito
    if decisione == "deny":
        _decidi("deny", f"Profilo {regole.nome}: {_corto(Path(percorso))} è di {di}, e questa sessione non lo legge "
                        f"né lo modifica. Non cercare un'altra via. Di' alla persona di aprire lì una sessione con "
                        f"l'altra config. Se il divieto è sbagliato, lo corregge lei in {_dove(radice)}.")
    else:
        _decidi("ask", f"Profilo {regole.nome}: la ricerca comprende {_corto(Path(percorso))}, che è di {di}. "
                       "Cerca in una cartella più precisa, o conferma solo se serve davvero.")
    return 0


def prompt(dati: dict, radice) -> int:
    try:
        profilo = leggi(radice)
        if not profilo or not profilo.get("rigido"):
            return 0
        guai = problemi(radice, profilo, str(dati.get("cwd") or ""))
    except Exception:  # noqa: BLE001 - un profilo rotto lo dice l'avvio, e gli strumenti chiedono conferma
        return 0
    if not guai:
        return 0
    sys.stderr.write(f"Sessione ferma, profilo {profilo.get('committente') or 'senza nome'}: {'; '.join(guai)}. "
                     f"Apri la sessione con la config giusta, o cambia account con /login. La regola sta in "
                     f"{_dove(radice)}.\n")
    return 2


def fascicolo_altrui(dati: dict, radice) -> str:
    """Il percorso di un testo arrivato col fascicolo di un'altra persona, se lo strumento lo legge; altrimenti ""."""
    if dati.get("tool_name") not in ("Read", "Grep", "Bash", "Monitor"):
        return ""
    ingresso = dati.get("tool_input") if isinstance(dati.get("tool_input"), dict) else {}
    cwd = str(dati.get("cwd") or "")
    if dati.get("tool_name") in ("Bash", "Monitor"):
        comando = str(ingresso.get("command") or "")
        # Senza uno dei due nomi non c'è niente da guardare: è il caso di quasi ogni comando.
        if "fascicoli" not in comando and "importati" not in comando:
            return ""
        # `arturo fascicolo` e la pulizia di una nota non leggono i testi: hanno i loro controlli.
        candidati = [p for p in re.split(r"[\s\"'`;|&()<>=]+", comando) if "fascicoli" in p or "importati" in p]
    else:
        candidati = [str(ingresso.get("file_path") or ingresso.get("path") or cwd)]
    basi = [Path(str(radice)) / "data" / "fascicoli", Path(str(radice)) / "data" / "memory" / "importati"]
    for c in candidati:
        for forma in forme(c, cwd):
            for base in basi:
                if any(dentro(forma, b) for b in forme(str(base))) and not re.search(r"(?:^|[/\\])scheda(?:-importata)?\.md$", forma):
                    return c
    return ""


def main() -> int:
    try:
        dati = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return 0
    if not isinstance(dati, dict):
        return 0
    radice = radice_di(dati)
    evento = dati.get("hook_event_name")
    if (radice / "arturo" / FILE).exists():
        if evento == "UserPromptSubmit":
            return prompt(dati, radice)
        esito = strumento(dati, radice)
        if esito or DECISO:  # il no del profilo vince sulla domanda
            return esito
    testo = "" if evento == "UserPromptSubmit" else fascicolo_altrui(dati, radice)
    if testo:
        _decidi("ask", f"{testo} è arrivato col fascicolo di un'altra persona. Claude legge da solo todo, riepiloghi e scheda "
                       "del progetto; gli altri testi li legge se dici sì, e da lì passano ad Anthropic con la conversazione.")
    return 0


if __name__ == "__main__":
    for _flusso in (sys.stdout, sys.stderr):
        try:
            _flusso.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    sys.exit(main())
