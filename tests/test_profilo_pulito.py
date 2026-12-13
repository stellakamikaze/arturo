#!/usr/bin/env python3
"""PP01-PP10: il profilo pulito. Arturo installato da una persona nuova, dall'inizio alla fine (revisione del
4/12/2026, mossa 4).

Perché esiste: chi mantiene Arturo lo usa con la sua config, in ~/.claude, senza sandbox e su un Mac. I guasti
di chi parte da zero qui non si vedevano: una seconda config (CLAUDE_CONFIG_DIR), la sandbox accesa, la
cartella temporanea dentro un repository. Questo banco fa il giro di una persona nuova con la CLI vera di
Claude Code, senza rete e senza login:

  - HOME finta e vuota, CLAUDE_CONFIG_DIR vuota e fuori da ~/.claude;
  - TMPDIR dentro un repository git, che è anche la cartella di lavoro;
  - il plugin generato da questo repository con bin/impacchetta.py, in un catalogo locale.

PP01 `claude plugin marketplace add` e `claude plugin install arturo@arturo` installano il plugin nella config
     di prova, e nella HOME finta non nasce niente.
PP02 il primo avvio: ogni hook SessionStart di hooks/hooks.json esce con 0 e senza Traceback; l'avvio invita a
     /setup, dice dove stanno il codice e la config in uso e scrive arturo/radice nella config di prova; hooks/metodo.sh porta il metodo.
PP03 dopo il primo avvio il repository che contiene TMPDIR è com'era: nessun file nuovo, nessuna modifica.
PP04 `arturo impostazioni applica` scrive settings.json nella config di prova, con permessi, regole di blocco
     e barra; resta la copia di prima (settings.json.prima-di-arturo); `impostazioni stato` non ha più cambi;
     in ~/.claude non nasce nessun settings.json.
PP05 la sandbox accesa (`arturo sandbox accendi`, bin/sandbox.py): con le sole cartelle di allowWrite scrivibili,
     più la cartella di lavoro e TMPDIR, i comandi del primo giorno funzionano (todo, memoria, telemetria,
     impostazioni stato). La sandbox è imitata coi permessi dei file: su Windows e da root il caso salta.
PP06 l'aggiornamento: `claude plugin update` porta la versione nuova, l'avvio dopo sposta arturo/radice sulla
     cartella nuova, il todo di prima c'è ancora e una voce di settings.json cambiata dalla persona resta sua.
PP07 la disinstallazione: i comandi della sezione "Come si toglie" del README, eseguiti così come sono scritti,
     tolgono plugin, catalogo, permessi, hook e barra; i todo della persona restano.

PP08 con CLAUDE_CONFIG_DIR l'avvio non scrive niente in ~/.claude (rilievo n. 35).
PP09 la barra in basso, lanciata come la lancia Claude Code, trova il codice di Arturo anche con CLAUDE_CONFIG_DIR.
PP10 le cartelle di allowWrite della sandbox stanno nella config in uso, non in ~/.claude (rilievi n. 28 e 35).

PP08-PP10 sono nati come rilievi aperti e sono chiusi dal 5/12/2026 (secondo giro della revisione). Un rilievo
nuovo può entrare in APERTI: lì esce come riga "APERTO" e non fa rosso, finché la riga dice "CHIUSO". Con
--severo anche APERTI è obbligatorio.

Con --avvelena una copia del repository rotta in un punto alla volta deve far fallire il caso che lo sorveglia.
Solo libreria standard, Python 3.8 o successivo. Nessun modello, nessuna rete.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import salti_windows  # noqa: E402

CLAUDE = shutil.which("claude")
# Il bash del PATH: un "bash" senza percorso, su Windows, apre il bash.exe di WSL in System32 (#6455).
BASH = shutil.which("bash") or "bash"
OBBLIGATORI = ("PP01", "PP02", "PP03", "PP04", "PP05", "PP06", "PP07", "PP08", "PP09", "PP10")
# Rilievi aperti: codice -> perché non è ancora obbligatorio. Una voce si toglie quando la riga dice CHIUSO.
APERTI: Dict[str, str] = {}
# Le variabili di una sessione aperta puntano alla config vera: ai processi della prova non arrivano.
VIA = ("CLAUDE_CONFIG_DIR", "CLAUDE_PLUGIN_ROOT", "CLAUDE_PLUGIN_DATA", "CLAUDE_ENV_FILE", "CLAUDE_PROJECT_DIR",
       "CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "ARTURO_CODICE", "ARTURO_RADICE", "ARTURO_SESSIONE")
TITOLO_TOGLIE = "Come si toglie"
TODO = "prova del profilo pulito"


def esegui(argv: List[str], **kw) -> subprocess.CompletedProcess:
    kw.setdefault("capture_output", True)
    kw.setdefault("text", True)
    kw.setdefault("encoding", "utf-8")  # su Windows il default è cp1252 e l'uscita dei comandi cade (#4987)
    kw.setdefault("errors", "replace")
    kw.setdefault("timeout", 180)
    if "input" not in kw:
        kw.setdefault("stdin", subprocess.DEVNULL)
    try:
        return subprocess.run([str(a) for a in argv], **kw)
    except (OSError, subprocess.SubprocessError) as errore:
        return subprocess.CompletedProcess(argv, 99, "", str(errore))


def coda(p: subprocess.CompletedProcess) -> str:
    return ((p.stdout or "") + (p.stderr or ""))[-600:]


def blocco_del_readme(readme: str, titolo: str) -> List[str]:
    """Le righe di comando del primo blocco ```bash sotto il titolo `## <titolo>` del README."""
    m = re.search(rf"^## {re.escape(titolo)}\n(.*?)(?=^## |\Z)", readme, re.M | re.S)
    if not m:
        return []
    b = re.search(r"```bash\n(.*?)```", m.group(1), re.S)
    return [r.strip() for r in (b.group(1).splitlines() if b else []) if r.strip() and not r.strip().startswith("#")]


class Profilo:
    """Una persona nuova: casa vuota, config vuota e altrove, lavoro in un repository che contiene TMPDIR."""

    def __init__(self, repo: Path, base: Path) -> None:
        self.repo, self.base = repo, base
        self.casa, self.config = base / "casa", base / "config-di-prova"
        self.lavoro, self.catalogo = base / "lavoro", base / "catalogo"
        self.tmp = self.lavoro / "tmp"
        for d in (self.casa, self.config, self.tmp):
            d.mkdir(parents=True)
        self.env = {k: v for k, v in os.environ.items() if k not in VIA}
        self.env.update(
            HOME=str(self.casa), USERPROFILE=str(self.casa), CLAUDE_CONFIG_DIR=str(self.config),
            TMPDIR=str(self.tmp), TEMP=str(self.tmp), TMP=str(self.tmp), PYTHONIOENCODING="utf-8",
            GIT_CONFIG_GLOBAL=str(base / "gitconfig"), GIT_CONFIG_NOSYSTEM="1", GIT_CEILING_DIRECTORIES=str(base),
            ARTURO_TELEMETRIA="0", ARTURO_BANCHI_AVVIO="0", DISABLE_AUTOUPDATER="1", PYTHONDONTWRITEBYTECODE="1")
        (base / "gitconfig").write_text("[user]\n\tname = prova\n\temail = prova@example.invalid\n", encoding="utf-8")
        for argomenti in (("init", "-q"), ("commit", "-q", "--allow-empty", "-m", "radice")):
            p = self.git(*argomenti)
            assert p.returncode == 0, f"PP01 git {argomenti[0]} nel repository di lavoro: {coda(p)}"
        self.radice: Optional[Path] = None

    def git(self, *argomenti: str) -> subprocess.CompletedProcess:
        return esegui(["git", "-C", self.lavoro, *argomenti], env=self.env)

    def claude(self, *argomenti: str) -> subprocess.CompletedProcess:
        return esegui([CLAUDE, *argomenti], env=self.env, cwd=str(self.lavoro))

    def impacchetta(self, versione: str) -> None:
        p = esegui([sys.executable, "-B", self.repo / "bin" / "impacchetta.py", "--uscita", self.catalogo,
                    "--versione", versione], env=self.env, cwd=str(self.repo))
        assert p.returncode == 0 and "0 errori" in p.stdout, f"PP01 bin/impacchetta.py non genera il plugin: {coda(p)}"

    def installato(self) -> Optional[Path]:
        f = self.config / "plugins" / "installed_plugins.json"
        try:
            voci = json.loads(f.read_text(encoding="utf-8")).get("plugins", {}).get("arturo@arturo") or []
        except (OSError, ValueError):
            return None
        return Path(voci[0]["installPath"]) if voci else None

    def ambiente_sessione(self) -> Dict[str, str]:
        assert self.radice is not None
        return dict(self.env, CLAUDE_PLUGIN_ROOT=str(self.radice), ARTURO_CODICE=str(self.radice),
                    CLAUDE_PLUGIN_DATA=str(self.config / "plugins" / "data" / "arturo-arturo"))

    def hook_di_avvio(self) -> List[str]:
        dati = json.loads((self.radice / "hooks" / "hooks.json").read_text(encoding="utf-8"))
        return [h["command"] for b in dati["hooks"].get("SessionStart", []) for h in b.get("hooks", [])
                if h.get("type", "command") == "command" and h.get("command")]

    def avvio(self, sessione: str) -> Dict[str, subprocess.CompletedProcess]:
        """Lancia gli hook SessionStart come li lancia Claude Code: una shell, l'evento su stdin."""
        evento = json.dumps({"hook_event_name": "SessionStart", "source": "startup", "session_id": sessione,
                             "cwd": str(self.lavoro)})
        return {c: esegui([BASH, "-c", c], env=self.ambiente_sessione(), cwd=str(self.lavoro), input=evento)
                for c in self.hook_di_avvio()}

    def arturo(self, *argomenti: str) -> subprocess.CompletedProcess:
        return esegui([sys.executable, "-B", self.radice / "bin" / "arturo", *argomenti],
                      env=self.ambiente_sessione(), cwd=str(self.lavoro))

    def settings(self) -> dict:
        return json.loads((self.config / "settings.json").read_text(encoding="utf-8"))

    def in_casa(self) -> List[str]:
        return sorted(p.relative_to(self.casa).as_posix() for p in self.casa.rglob("*") if p.is_file())


def pp01(p: Profilo) -> None:
    assert CLAUDE, "PP01 manca la CLI di Claude Code (claude): il profilo pulito si prova con quella vera"
    p.impacchetta("v0.0.1")
    r = p.claude("plugin", "marketplace", "add", str(p.catalogo))
    assert r.returncode == 0, f"PP01 claude plugin marketplace add non riesce nella config vuota: {coda(r)}"
    r = p.claude("plugin", "install", "arturo@arturo")
    assert r.returncode == 0, f"PP01 claude plugin install arturo@arturo non riesce nella config vuota: {coda(r)}"
    p.radice = p.installato()
    assert p.radice and (p.radice / "hooks" / "hooks.json").is_file(), \
        f"PP01 dopo l'installazione la config di prova non ha il plugin di Arturo: {p.radice}"
    assert not p.in_casa(), f"PP01 l'installazione scrive nella HOME, fuori dalla config scelta: {p.in_casa()[:5]}"


RE_CODICE = re.compile(r"il codice di Arturo sta in (.+?) \(\$ARTURO_CODICE")


def stessa_cartella(detta: str, vera: Path) -> bool:
    """Vero se il percorso detto apre la stessa cartella di quello vero, in qualunque forma sia scritto."""
    try:
        return os.path.samefile(detta, str(vera))
    except (OSError, ValueError):
        return False


def pp02(p: Profilo) -> None:
    esiti = p.avvio("profilo-pulito-1")
    assert esiti, "PP02 hooks/hooks.json del plugin non ha hook SessionStart"
    for comando, r in esiti.items():
        nome = comando.split("/hooks/")[-1].split('"')[0]
        assert r.returncode == 0, f"PP02 al primo avvio {nome} esce con {r.returncode}: {coda(r)}"
        assert "Traceback" not in (r.stderr or ""), f"PP02 al primo avvio {nome} si rompe: {r.stderr[-600:]}"
    avvio = next(r.stdout for c, r in esiti.items() if "session-start.sh" in c)
    assert "SETUP:" in avvio and "/setup" in avvio, f"PP02 il primo avvio non invita a /setup: {avvio[-400:]}"
    # Su Windows lo stesso percorso ha più forme: C:/... di pwd -W, C:\..., e il nome corto 8.3 di TEMP
    # (RUNNER~1) accanto a quello lungo che scrive claude. Conta la cartella, non la stringa.
    detto = RE_CODICE.search(avvio)
    assert detto and stessa_cartella(detto.group(1), p.radice), \
        f"PP02 il primo avvio non dice dove sta il codice di Arturo ({p.radice}): {avvio[-600:]}"
    assert "CONFIG IN USO: " in avvio, "PP02 con una seconda config l'avvio non dice dove sta: i testi di Arturo dicono ~/.claude"
    radice = p.config / "arturo" / "radice"
    assert radice.is_file() and stessa_cartella(radice.read_text(encoding="utf-8").strip(), p.radice), \
        "PP02 il primo avvio non scrive arturo/radice nella config in uso"
    metodo = next((r.stdout for c, r in esiti.items() if "metodo.sh" in c), "")
    assert len(metodo) > 1000, "PP02 hooks/metodo.sh non porta il metodo all'avvio del plugin"


def pp03(p: Profilo) -> None:
    r = p.git("status", "--porcelain", "--untracked-files=all", "--", ".", ":!tmp")
    assert r.returncode == 0 and not r.stdout.strip(), \
        f"PP03 il primo avvio lascia file nel repository che contiene TMPDIR: {r.stdout[:300]} {r.stderr[:200]}"
    r = p.git("log", "--oneline")
    assert len(r.stdout.strip().splitlines()) == 1, f"PP03 il primo avvio fa commit nel repository di lavoro: {r.stdout}"


def pp04(p: Profilo) -> None:
    r = p.arturo("impostazioni", "applica")
    assert r.returncode == 0, f"PP04 arturo impostazioni applica esce con {r.returncode}: {coda(r)}"
    s = p.settings()
    permessi = s.get("permissions") or {}
    assert permessi.get("deny") and permessi.get("allow") and s.get("statusLine"), \
        f"PP04 settings.json della config in uso non ha permessi, regole di blocco e barra: {sorted(s)}"
    assert (s.get("enabledPlugins") or {}).get("arturo@arturo") is True, "PP04 applica spegne il plugin"
    assert (p.config / "settings.json.prima-di-arturo").is_file(), \
        "PP04 manca la copia di prima dei settings (settings.json.prima-di-arturo): serve per togliere Arturo"
    r = p.arturo("impostazioni", "stato")
    assert r.returncode == 0 and "voci da cambiare" not in r.stdout, \
        f"PP04 dopo applica, impostazioni stato ha ancora cambi: {coda(r)}"
    assert not (p.casa / ".claude" / "settings.json").exists(), \
        "PP04 con CLAUDE_CONFIG_DIR applica scrive settings.json in ~/.claude"


def scrivibili(p: Profilo) -> List[Path]:
    """Dove un comando può scrivere con la sandbox accesa: lavoro, TMPDIR e allowWrite. Conta solo una voce
    dentro la config in uso; un ~/.claude rimasto vale la config, ma PP10 lo boccia."""
    voci = ((p.settings().get("sandbox") or {}).get("filesystem") or {}).get("allowWrite") or []
    fuori = [p.lavoro]
    config = p.config.resolve()
    for v in voci:
        v = v.replace("\\", "/")
        if v.startswith("~/.claude"):
            fuori.append(p.config / v[len("~/.claude"):].lstrip("/"))
            continue
        voce = Path(str(p.casa) + v[1:]) if v.startswith("~/") else Path(v)
        if voce.is_absolute() and (voce.resolve() == config or config in voce.resolve().parents):
            fuori.append(voce)
    return fuori


def chiudi(p: Profilo, aperte: List[Path], scrive: bool) -> None:
    """Toglie (o rimette) il permesso di scrittura a casa e config, tranne che nelle cartelle aperte."""
    for radice in (p.casa, p.config):
        for cartella, _, file in os.walk(str(radice)):
            c = Path(cartella)
            if any(a == c or a in c.parents for a in aperte):
                continue
            for voce in [c] + [c / f for f in file]:
                try:
                    modo = stat.S_IMODE(voce.lstat().st_mode)
                    voce.chmod(modo | stat.S_IWUSR if scrive else modo & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
                except OSError:
                    pass


def pp05(p: Profilo) -> None:
    r = p.arturo("sandbox", "accendi")
    assert r.returncode == 0, f"PP05 arturo sandbox accendi esce con {r.returncode}: {coda(r)}"
    sandbox = p.settings().get("sandbox") or {}
    if sys.platform == "win32":
        # Claude Code non ha la sandbox su Windows: accendi non scrive niente e lo dice (#6322, bin/sandbox.py).
        assert sandbox.get("enabled") is not True and "Windows" in r.stdout, \
            f"PP05 su Windows accendi scrive una sandbox che Claude Code non ha: {sandbox} {coda(r)}"
        salti_windows.dichiara("PP05", "su Windows Claude Code non ha la sandbox: accendi non scrive niente")
        return
    assert sandbox.get("enabled") is True, f"PP05 dopo accendi la sandbox non è accesa in settings.json: {sandbox}"
    aperte = scrivibili(p)
    assert len(aperte) > 1, "PP05 la sandbox accesa non ha cartelle di allowWrite sotto ~/.claude"
    if os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0):
        salti_windows.dichiara("PP05", "la sandbox è imitata coi permessi dei file: su Windows e da root non si prova")
        return
    for a in aperte:
        a.mkdir(parents=True, exist_ok=True)
    chiudi(p, aperte, scrive=False)
    try:
        spia = p.config / "spia-della-sandbox"
        try:
            spia.write_text("x", encoding="utf-8")
            raise AssertionError("PP05 l'imitazione della sandbox non chiude la config: il caso non prova niente")
        except OSError:
            pass
        comandi = (("todo", "aggiungi", TODO), ("todo",), ("memoria", "stato"), ("telemetria", "stato"),
                   ("impostazioni", "stato"), ("sandbox", "stato"))
        for argomenti in comandi:
            r = p.arturo(*argomenti)
            assert r.returncode == 0 and "Traceback" not in (r.stderr or ""), \
                f"PP05 con la sandbox accesa `arturo {' '.join(argomenti)}` si rompe (uscita {r.returncode}): {coda(r)}"
        assert TODO in p.arturo("todo").stdout, "PP05 con la sandbox accesa il todo aggiunto non si ritrova"
    finally:
        chiudi(p, [], scrive=True)


def pp06(p: Profilo) -> None:
    if TODO not in p.arturo("todo").stdout:  # PP05 saltato: il todo nasce qui
        assert p.arturo("todo", "aggiungi", TODO).returncode == 0, "PP06 arturo todo aggiungi non riesce"
    s = p.settings()
    s["language"] = "english"  # una scelta della persona, fatta dopo /setup
    (p.config / "settings.json").write_text(json.dumps(s, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    prima = p.radice
    p.impacchetta("v0.0.2")
    r = p.claude("plugin", "marketplace", "update", "arturo")
    assert r.returncode == 0, f"PP06 claude plugin marketplace update non riesce: {coda(r)}"
    r = p.claude("plugin", "update", "arturo@arturo")
    assert r.returncode == 0, f"PP06 claude plugin update arturo@arturo non riesce: {coda(r)}"
    p.radice = p.installato()
    assert p.radice and p.radice != prima and p.radice.name == "0.0.2", \
        f"PP06 dopo l'aggiornamento la copia installata non è la versione nuova: {p.radice}"
    for comando, r in p.avvio("profilo-pulito-2").items():
        nome = comando.split("/hooks/")[-1].split('"')[0]
        assert r.returncode == 0 and "Traceback" not in (r.stderr or ""), \
            f"PP06 dopo l'aggiornamento {nome} esce con {r.returncode}: {coda(r)}"
    # Per cartella, come in PP02: su Windows il nome corto 8.3 di TEMP e quello lungo sono la stessa cartella.
    scritta = (p.config / "arturo" / "radice").read_text(encoding="utf-8").strip()
    assert stessa_cartella(scritta, p.radice), \
        f"PP06 dopo l'aggiornamento arturo/radice indica ancora la versione di prima: {scritta} (installata: {p.radice})"
    r = p.arturo("impostazioni", "applica")
    assert r.returncode == 0, f"PP06 dopo l'aggiornamento impostazioni applica esce con {r.returncode}: {coda(r)}"
    assert p.settings().get("language") == "english", "PP06 l'aggiornamento riscrive una voce di settings.json cambiata dalla persona"
    assert TODO in p.arturo("todo").stdout, "PP06 dopo l'aggiornamento il todo della persona non c'è più"


def pp07(p: Profilo) -> None:
    righe = blocco_del_readme((p.repo / "README.md").read_text(encoding="utf-8"), TITOLO_TOGLIE)
    assert righe, f'PP07 il README non ha la sezione "{TITOLO_TOGLIE}" con i comandi in un blocco bash'
    testo = "\n".join(righe)
    for serve in ("arturo/radice", "bin/arturo", " lascia"):
        assert serve in testo, f'PP07 la sezione "{TITOLO_TOGLIE}" del README non dice: {serve}'
    for riga in righe:
        # --si al posto della risposta alla domanda, e le altre sessioni aperte su questo computer non contano.
        riga = riga.replace("~/.claude", p.config.as_posix()) + (" --si" if riga.endswith(" lascia") else "")
        r = esegui([BASH, "-c", riga], env=dict(p.env, ARTURO_ALTRE_SESSIONI="0"), cwd=str(p.lavoro))
        assert r.returncode == 0, f"PP07 un comando della disinstallazione del README fallisce: {riga}: {coda(r)}"
    s = p.settings()
    restano = [k for k in ("hooks", "permissions", "statusLine", "outputStyle", "autoMode", "sandbox") if s.get(k)]
    assert not restano, f"PP07 dopo la disinstallazione del README restano in settings.json le voci di Arturo: {restano}"
    assert s.get("language") == "english", "PP07 la disinstallazione cancella una scelta fatta dalla persona dopo /setup"
    assert not (s.get("enabledPlugins") or {}).get("arturo@arturo"), "PP07 dopo la disinstallazione il plugin è ancora acceso"
    assert "arturo" not in (s.get("extraKnownMarketplaces") or {}), "PP07 dopo la disinstallazione il catalogo di Arturo resta"
    assert p.installato() is None, "PP07 dopo la disinstallazione Claude Code ha ancora il plugin di Arturo"
    eventi = p.config / "data" / "todo" / "eventi.jsonl"
    assert eventi.is_file() and TODO in eventi.read_text(encoding="utf-8"), \
        "PP07 la disinstallazione cancella i todo della persona"


def pp08(p: Profilo) -> None:
    fuori = p.in_casa()
    assert not fuori, f"PP08 con CLAUDE_CONFIG_DIR Arturo scrive in ~/.claude {len(fuori)} file: {fuori[:6]}"


def pp09(p: Profilo) -> None:
    comando = (p.settings().get("statusLine") or {}).get("command") or ""
    assert comando, "PP09 settings.json non ha la barra in basso"
    r = esegui([BASH, "-c", comando], env=p.ambiente_sessione(), cwd=str(p.lavoro),
               input=json.dumps({"session_id": "profilo-pulito-1", "cwd": str(p.lavoro)}))
    assert "non trovo il codice" not in (r.stdout or ""), \
        "PP09 la barra in basso non trova il codice: legge ~/.claude/arturo/radice, ma con CLAUDE_CONFIG_DIR il file sta nella config in uso"


def pp10(p: Profilo) -> None:
    voci = ((p.settings().get("sandbox") or {}).get("filesystem") or {}).get("allowWrite") or []
    fisse = [v for v in voci if v.replace("\\", "/").startswith(("~/.claude", "$HOME/.claude"))]
    assert voci and not fisse, f"PP10 allowWrite della sandbox indica ~/.claude e non la config in uso: {fisse}"


def giro(repo: Path, severo: bool = False) -> List[str]:
    """Il giro intero, in ordine. Torna le righe APERTO e CHIUSO dei rilievi aperti."""
    note: List[str] = []

    def aperto(codice: str, controllo, p: Profilo) -> None:
        try:
            controllo(p)
        except AssertionError as e:
            if severo or codice not in APERTI:
                raise
            note.append(f"APERTO {codice}: {APERTI[codice]}. {str(e)[:160]}")
        else:
            if codice in APERTI:
                note.append(f"CHIUSO {codice}: il controllo passa, togli la voce da APERTI")

    base = Path(tempfile.mkdtemp(prefix="arturo-profilo-pulito."))
    p = None
    try:
        p = Profilo(repo, base)
        pp01(p)
        pp02(p)
        pp03(p)
        aperto("PP08", pp08, p)
        pp04(p)
        aperto("PP09", pp09, p)
        pp05(p)
        aperto("PP10", pp10, p)
        pp06(p)
        pp07(p)
    finally:
        if p is not None:
            chiudi(p, [], scrive=True)
        shutil.rmtree(base, ignore_errors=True)
    return note


# (codice, file, vecchio, nuovo, motivo atteso nel messaggio)
VELENI = (
    ("PP02", "hooks/session-start.sh", "export PYTHONIOENCODING=utf-8\n", "export PYTHONIOENCODING=utf-8\nexit 3\n", "esce con 3"),
    ("PP03", "hooks/metodo.sh", 'testo="$(cat "$CODICE/shared/metodo.md")"\n',
     'testo="$(cat "$CODICE/shared/metodo.md")"\n: > lasciato-da-arturo.txt\n', "lascia file"),
    ("PP04", "bin/impostazioni.py", 'copia = orsa() / "settings.json.prima-di-arturo"',
     'copia = orsa() / "settings.json.copia"', "copia di prima"),
    ("PP05", "bin/sandbox.py", '    "enabled": True,\n', '    "enabled": False,\n', "non è accesa"),
    ("PP08", "hooks/session-start.sh", 'date +%F > "$ORSA_RADICE/arturo/rotazione-avviso-visto"',
     'mkdir -p "$HOME/.claude/arturo" && date +%F > "$HOME/.claude/arturo/rotazione-avviso-visto"', "scrive in ~/.claude"),
    ("PP09", "bin/impacchetta.py", 'CONFIG_IN_USO = "${CLAUDE_CONFIG_DIR:-$HOME/.claude}"', 'CONFIG_IN_USO = "$HOME/.claude"',
     "non trova il codice"),
    ("PP10", "bin/sandbox.py", "            valore = in_orsa(valore)\n", "            pass\n", "indica ~/.claude"),
    ("PP07", "README.md", "claude plugin uninstall arturo@arturo\nclaude plugin marketplace remove arturo\n",
     "claude plugin marketplace remove arturo\n", "non dice"),
)


# Su Windows `arturo sandbox accendi` non scrive la sandbox: i veleni di bin/sandbox.py non hanno cosa rompere.
# PP10 resta provato sulle voci di allowWrite che scrive `arturo impostazioni applica` (gate di rilascio del 6/12/2026).
SENZA_WINDOWS = {"PP05": "su Windows accendi non arriva a scrivere enabled: niente da rompere",
                 "PP10": "su Windows accendi non scrive la sandbox: bin/sandbox.py non arriva a in_orsa"}


def avvelena(repo: Path) -> int:
    inerti = []
    for codice, rel, vecchio, nuovo, motivo in VELENI:
        if codice in SENZA_WINDOWS and sys.platform == "win32":
            salti_windows.dichiara(f"veleno {codice}", SENZA_WINDOWS[codice])
            continue
        copia = Path(tempfile.mkdtemp(prefix="arturo-profilo-veleno.")) / "repo"
        try:
            shutil.copytree(repo, copia, symlinks=True,
                            ignore=shutil.ignore_patterns(".git", "node_modules", "__pycache__"))
            testo = (copia / rel).read_bytes().decode("utf-8").replace("\r\n", "\n")
            assert testo.count(vecchio) >= 1, f"veleno {codice}: il punto da rompere non c'è più in {rel}"
            (copia / rel).write_bytes(testo.replace(vecchio, nuovo, 1).encode("utf-8"))
            try:
                giro(copia)
                inerti.append(f"{codice}: verde con il veleno")
            except AssertionError as e:
                if str(e).startswith(codice) and motivo in str(e):
                    print(f"VELENO {codice} ROSSO: {str(e)[:120]}")
                else:
                    inerti.append(f"{codice}: rosso col motivo sbagliato: {str(e)[:300]}")
        finally:
            shutil.rmtree(copia.parent, ignore_errors=True)
    assert not inerti, "veleni che non attaccano:\n" + "\n".join(inerti)
    fatti = [v[0] for v in VELENI if not (v[0] in SENZA_WINDOWS and sys.platform == "win32")]
    print(f"VELENI_ROSSI={','.join(fatti)} veleni={len(fatti)}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Il profilo pulito: Arturo installato da una persona nuova")
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--avvelena", action="store_true")
    parser.add_argument("--severo", action="store_true", help="anche i rilievi aperti (APERTI) sono obbligatori")
    args = parser.parse_args()
    for flusso in (sys.stdout, sys.stderr):
        try:
            flusso.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    repo = args.repo.resolve()
    if args.avvelena:
        return avvelena(repo)
    note = giro(repo, args.severo)
    for riga in note:
        print(riga)
    aperti = sum(1 for r in note if r.startswith("APERTO"))
    print(f"PASS {','.join(OBBLIGATORI)} controlli={len(OBBLIGATORI)} aperti={aperti}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except AssertionError as errore:
        print(f"FAIL {errore}", file=sys.stderr)
        sys.exit(1)
