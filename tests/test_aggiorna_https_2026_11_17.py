#!/usr/bin/env python3
"""AH01-AH14: /arturo:aggiorna passa dal classificatore e ripiega da solo su HTTPS (17/11/2026, #5880).

Il 13/11 sul MacBook la chiave SSH non entrava su GitHub: Claude Code scaricava il catalogo via HTTPS da solo,
ma `claude plugin install` e `update` usano git@github.com e fallivano (riprodotto il 17/11 con Claude Code
2.1.317, un ssh finto e una config isolata). Il 10/11 la persona ha scritto solo /arturo:aggiorna e il
classificatore della modalità auto ha negato l'installazione come "Self-Modification" (riprodotto il 17/11 con
claude -p: "Destructive or Unwanted Actions"; con la regola nuova passa).

AH01 install che fallisce su SSH si riprova una volta, con GitHub via HTTPS per quel solo processo, e riesce;
AH02 un errore che non è di SSH non si riprova;
AH03 un comando riuscito al primo colpo parte una volta sola e senza voci GIT_CONFIG;
AH04 le voci GIT_CONFIG_* che l'ambiente ha già restano, e le nuove vengono dopo;
AH05 con gh nel PATH git chiede le credenziali di github.com a gh; senza gh nessun helper;
AH06 la copia in ~/.claude (scarica) ripete il fetch via HTTPS quando quello via SSH fallisce;
AH07 la regola autoMode sull'aggiornatore c'è in settings.json, quindi anche nel frammento del plugin, e dice
     cosa non copre.

Revisione del 4/12/2026, sul codice di una copia del plugin (bin/, hooks/ e un frammento impostazioni/arturo.json):
AH08 (rilievo n. 30) una copia non verificata che si disattiva toglie anche da settings.json allow e defaultMode
     di Arturo: le regole deny restano;
AH09 (rilievo n. 32) `_rimetti` con `claude plugin install` che fallisce: lo riprova una volta, poi rimette la
     cartella della copia, la sua voce in installed_plugins.json e il plugin acceso, e non dice di lanciare
     `claude plugin install` a mano;
AH10 (rilievo n. 32) se la copia di prima non si può rimettere, toglie i permessi larghi e indica installa.sh da
     GitHub, che verifica la firma.

Revisione con Astra del 13/12/2026 (#7523, M05):
AH11 un install interrotto che lascia una cartella a metà: la copia di prima torna intera, e non si dice
     "rimessa" guardando solo che la cartella ci sia;
AH14 un uninstall che esce con un errore dopo aver tolto la copia: torna la copia di prima, accesa (#7598, 16/12/2026);
AH12 la copia di adesso non si riesce a mettere da parte (disco pieno): l'uninstall non parte;
AH13 la copia di prima non si riesce a rimettere: la riserva resta sul disco e il messaggio dice dov'è.

Niente rete, niente CLI vera: la CLI finta registra argomenti e ambiente. AH02 e AH03 sono verdi anche sulla
base 8e287e4: sorvegliano che il ripiego non si allarghi. --avvelena: ogni copia rotta fa rosso il caso suo.
"""
from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CASI = ["AH01", "AH02", "AH03", "AH04", "AH05", "AH06", "AH07", "AH08", "AH09", "AH10", "AH11",
        "AH12", "AH13", "AH14"]
DISCRIMINANTI = ["AH01", "AH04", "AH05", "AH06", "AH07", "AH08", "AH09", "AH10", "AH11", "AH12", "AH13", "AH14"]
# Il frammento di prova di AH08 e AH10: due permessi larghi e una regola di blocco.
FRAMMENTO = {"permissions": {"allow": ["Write", "Bash(cp:*)"], "defaultMode": "auto", "deny": ["Read(~/.ssh/**)"]}}
REGOLA = "Arturo's own updater, unmodified"

# FINTO_MODO: ssh = fallisce come GitHub senza chiave, salvo con git@github.com riscritto in HTTPS;
# altro = fallisce per un motivo che non è SSH; ok = riesce.
FINTO = r"""
import json, os, sys
voci = {}
for i in range(int(os.environ.get("GIT_CONFIG_COUNT") or 0)):
    voci.setdefault(os.environ.get(f"GIT_CONFIG_KEY_{i}", ""), []).append(os.environ.get(f"GIT_CONFIG_VALUE_{i}", ""))
with open(os.environ["FINTO_LOG"], "a", encoding="utf-8") as log:
    log.write(json.dumps({"argv": sys.argv[1:], "voci": voci, "chiavi": [os.environ.get(f"GIT_CONFIG_KEY_{i}")
              for i in range(int(os.environ.get("GIT_CONFIG_COUNT") or 0))]}) + "\n")
modo = os.environ.get("FINTO_MODO", "ok")
if modo == "ssh" and "git@github.com:" not in voci.get("url.https://github.com/.insteadOf", []):
    sys.stderr.write("git@github.com: Permission denied (publickey).\nfatal: Could not read from remote repository.\n\n"
                     "Please make sure you have the correct access rights\nand the repository exists.\n")
    sys.exit(1)
if modo == "altro":
    sys.stderr.write('Plugin "arturo@arturo" not found in any configured marketplace\n')
    sys.exit(1)
print("Successfully installed plugin: arturo@arturo")
"""


def carica(repo: Path):
    spec = importlib.util.spec_from_file_location("aggiornamenti_ah", str(repo / "bin" / "aggiornamenti.py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def cli_finta(cartella: Path) -> Path:
    if os.name == "nt":
        (cartella / "claude-finto.py").write_text(FINTO, encoding="utf-8")
        finto = cartella / "claude-finto.cmd"
        finto.write_bytes(f'@"{sys.executable}" "%~dp0claude-finto.py" %*\r\n'.encode("utf-8"))
        return finto
    finto = cartella / "claude-finto"
    finto.write_text(f"#!{sys.executable}\n" + FINTO, encoding="utf-8")
    finto.chmod(0o755)
    return finto


class Ambiente:
    """Imposta e rimette l'ambiente del processo: _claude e env_https leggono os.environ."""

    def __init__(self, **voci):
        self.voci, self.prima = voci, {}

    def __enter__(self):
        for chiave, valore in self.voci.items():
            self.prima[chiave] = os.environ.get(chiave)
            if valore is None:
                os.environ.pop(chiave, None)
            else:
                os.environ[chiave] = valore
        return self

    def __exit__(self, *_):
        for chiave, valore in self.prima.items():
            if valore is None:
                os.environ.pop(chiave, None)
            else:
                os.environ[chiave] = valore


def chiamate(log: Path) -> list:
    if not log.exists():
        return []
    return [json.loads(r) for r in log.read_text(encoding="utf-8").splitlines() if r.strip()]


def senza_gh(base: Path) -> str:
    """Un PATH senza gh: una cartella vuota, così shutil.which("gh") non lo trova."""
    vuota = base / "senza-gh"
    vuota.mkdir(exist_ok=True)
    return str(vuota)


def prova(repo: Path, solo: str = None) -> list:
    rossi = []
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        finto = cli_finta(base)
        try:
            agg = carica(repo)
        except Exception as errore:  # noqa: BLE001 - una copia che non si carica fa rosso tutto
            return [f"{c} il modulo non si carica: {errore}" for c in CASI if not solo or c == solo]

        def lancia(caso: str, modo: str, *argomenti, **env) -> list:
            log = base / f"{caso}.log"
            voci = dict(ARTURO_CLAUDE=str(finto), FINTO_LOG=str(log), FINTO_MODO=modo, GIT_CONFIG_COUNT=None,
                        PATH=senza_gh(base))
            voci.update(env)
            with Ambiente(**voci):
                esito = agg._claude(*argomenti, timeout=60)
            return [esito, chiamate(log)]

        def caso(codice: str, funzione) -> None:
            if solo and codice != solo:
                return
            try:
                motivo = funzione()
            except Exception as errore:  # noqa: BLE001 - un'eccezione è un rosso col suo motivo
                motivo = f"eccezione {type(errore).__name__}: {errore}"
            if motivo:
                rossi.append(f"{codice} {motivo}")

        def ah01():
            esito, fatte = lancia("AH01", "ssh", "install", "arturo@arturo")
            if esito.returncode != 0 or len(fatte) != 2:
                return f"install senza chiave SSH: rc {esito.returncode}, {len(fatte)} chiamate (attese 2, la seconda riesce)"
            riscritti = fatte[1]["voci"].get("url.https://github.com/.insteadOf", [])
            if sorted(riscritti) != ["git@github.com:", "ssh://git@github.com/"] or fatte[0]["voci"]:
                return f"la seconda chiamata non riscrive le due forme SSH di GitHub: {fatte[1]['voci']}"
            return ""

        def ah02():
            esito, fatte = lancia("AH02", "altro", "install", "arturo@arturo")
            return "" if esito.returncode == 1 and len(fatte) == 1 else \
                f"un errore che non è SSH si riprova: rc {esito.returncode}, {len(fatte)} chiamate"

        def ah03():
            esito, fatte = lancia("AH03", "ok", "update", "arturo@arturo")
            return "" if esito.returncode == 0 and len(fatte) == 1 and not fatte[0]["voci"] else \
                f"un update riuscito: rc {esito.returncode}, chiamate {fatte}"

        def ah04():
            with Ambiente(GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="core.mia", GIT_CONFIG_VALUE_0="sì", PATH=senza_gh(base)):
                env = agg.env_https()
            chiavi = [env.get(f"GIT_CONFIG_KEY_{i}") for i in range(int(env["GIT_CONFIG_COUNT"]))]
            if chiavi[:1] != ["core.mia"] or env.get("GIT_CONFIG_VALUE_0") != "sì" or len(chiavi) != 3:
                return f"le voci GIT_CONFIG di prima non restano in testa: {chiavi}"
            return ""

        def ah05():
            cartella = base / "con-gh"
            cartella.mkdir(exist_ok=True)
            gh = cartella / ("gh.exe" if os.name == "nt" else "gh")
            gh.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            gh.chmod(0o755)
            with Ambiente(GIT_CONFIG_COUNT=None, PATH=str(cartella)):
                con = agg.env_https()
            with Ambiente(GIT_CONFIG_COUNT=None, PATH=senza_gh(base)):
                senza = agg.env_https()
            helper = [con[f"GIT_CONFIG_VALUE_{i}"] for i in range(int(con["GIT_CONFIG_COUNT"]))
                      if con[f"GIT_CONFIG_KEY_{i}"] == "credential.https://github.com.helper"]
            if helper[:1] != [""] or len(helper) != 2 or "auth git-credential" not in helper[1] or "\\" in helper[1]:
                return f"con gh l'helper di github.com non è gh: {helper}"
            if any("credential" in str(senza.get(f"GIT_CONFIG_KEY_{i}")) for i in range(int(senza["GIT_CONFIG_COUNT"]))):
                return "senza gh compare comunque un helper delle credenziali"
            return ""

        def ah06():
            fatte = []

            def git_finto(r, *argomenti, timeout=30, https=False):
                fatte.append((argomenti[:1], https))
                if argomenti[:1] == ("fetch",) and not https:
                    return subprocess.CompletedProcess(argomenti, 128, "", "git@github.com: Permission denied (publickey).")
                return subprocess.CompletedProcess(argomenti, 0, "", "")
            vero = agg.git
            agg.git = git_finto
            try:
                agg.scarica(base, "origin")
            finally:
                agg.git = vero
            fetch = [h for a, h in fatte if a == ("fetch",)]
            return "" if fetch == [False, True] else f"scarica non ripete il fetch via HTTPS: {fetch}"

        def ah07():
            settings = json.loads((repo / "settings.json").read_text(encoding="utf-8"))
            regole = [r for r in (settings.get("autoMode") or {}).get("allow", []) if r.startswith(REGOLA)]
            if len(regole) != 1:
                return "manca la regola autoMode.allow sull'aggiornatore di Arturo"
            regola = regole[0]
            for parola in ("/arturo:aggiorna", "aggiornamenti.py", "~/.claude/plugins/cache/arturo/arturo/",
                           "NOT covered", "editing aggiornamenti.py", "POSSIBILE COMPROMISSIONE"):
                if parola not in regola:
                    return f"la regola sull'aggiornatore non dice {parola!r}"
            spec = importlib.util.spec_from_file_location("impacchetta_ah", str(repo / "bin" / "impacchetta.py"))
            imp = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(imp)
            if regola not in imp.impostazioni(settings).get("autoMode", {}).get("allow", []):
                return "la regola non arriva nel frammento del plugin (impostazioni/arturo.json)"
            return ""

        def copia_plugin(nome: str):
            """bin/ e hooks/ del repository con un frammento: col frammento impostazioni.py lavora come nel plugin."""
            codice = base / nome
            for cartella in ("bin", "hooks"):
                shutil.copytree(repo / cartella, codice / cartella, ignore=shutil.ignore_patterns("__pycache__"))
            (codice / "impostazioni").mkdir()
            (codice / "impostazioni" / "arturo.json").write_text(json.dumps(FRAMMENTO), encoding="utf-8")
            spec = importlib.util.spec_from_file_location(f"aggiornamenti_{nome}", str(codice / "bin" / "aggiornamenti.py"))
            modulo = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(modulo)
            return modulo

        def orsa_con_arturo(nome: str) -> Path:
            orsa = base / nome
            (orsa / "data").mkdir(parents=True)
            settings = json.loads(json.dumps(FRAMMENTO))
            settings["permissions"]["allow"].append("Bash(mio:*)")
            settings["enabledPlugins"] = {"arturo@arturo": True}
            (orsa / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
            (orsa / "data" / "arturo-impostazioni.lock").write_text(json.dumps({"frammento": FRAMMENTO}), encoding="utf-8")
            return orsa

        def larghi(orsa: Path) -> list:
            permessi = json.loads((orsa / "settings.json").read_text(encoding="utf-8")).get("permissions") or {}
            return [x for x in permessi.get("allow") or [] if x != "Bash(mio:*)"] + \
                ([permessi["defaultMode"]] if "defaultMode" in permessi else []) + \
                (["SENZA deny"] if not permessi.get("deny") else [])

        def ah08():
            agg8 = copia_plugin("codice8")
            orsa = orsa_con_arturo("orsa8")
            uscita = io.StringIO()
            with Ambiente(ARTURO_CLAUDE=str(finto), FINTO_LOG=str(base / "AH08.log"), FINTO_MODO="ok",
                          ARTURO_RADICE=str(base / "radice8"), PATH=senza_gh(base)), contextlib.redirect_stderr(uscita):
                esito = agg8._indietro(orsa, {}, True, "plugin-v9.9.9", "MANIFEST")
            if esito != "disattivata" or larghi(orsa):
                return f"copia disattivata, permessi larghi rimasti: esito {esito}, {larghi(orsa)}, {uscita.getvalue()[-160:]!r}"
            return ""

        def rimetti(nome: str, copia_presente: bool, a_meta: bool = False, copie_buone: int = 99,
                    uninstall_rotto: bool = False):
            """_rimetti con install che fallisce sempre: (rc, uscita, orsa, cartella della copia, chiamate). Con a_meta
            l'install lascia una cartella incompleta; dopo copie_buone copie di cartelle il disco è pieno."""
            agg_r = copia_plugin(f"codice-{nome}")
            orsa = orsa_con_arturo(f"orsa-{nome}")
            copia = base / f"cache-{nome}" / "arturo" / "1.0.0"
            if copia_presente:
                (copia / "bin").mkdir(parents=True)
                (copia / "bin" / "x.py").write_text("print('x')\n", encoding="utf-8")
            voce = {"scope": "user", "installPath": str(copia), "version": "1.0.0", "gitCommitSha": "a" * 40}
            (orsa / "plugins").mkdir()
            elenco = orsa / "plugins" / "installed_plugins.json"
            elenco.write_text(json.dumps({"version": 2, "plugins": {"arturo@arturo": [voce]}}), encoding="utf-8")
            fatte = []

            def claude_finto(*argomenti, timeout=300, env_extra=None):
                fatte.append(argomenti[0])
                settings = json.loads((orsa / "settings.json").read_text(encoding="utf-8"))
                if argomenti[0] == "uninstall":
                    shutil.rmtree(copia, ignore_errors=True)
                    elenco.write_text(json.dumps({"version": 2, "plugins": {}}), encoding="utf-8")
                    settings.get("enabledPlugins", {}).pop("arturo@arturo", None)
                    if uninstall_rotto:  # ha già tolto tutto, poi esce con un errore
                        (orsa / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
                        return subprocess.CompletedProcess(argomenti, 1, "", "tempo scaduto")
                elif argomenti[0] == "enable":
                    settings.setdefault("enabledPlugins", {})["arturo@arturo"] = True
                elif argomenti[0] == "install":
                    if a_meta:
                        copia.mkdir(parents=True, exist_ok=True)
                        (copia / "a-meta.txt").write_text("scaricato a metà\n", encoding="utf-8")
                    return subprocess.CompletedProcess(argomenti, 1, "", "unable to access github.com: rete giù")
                (orsa / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
                return subprocess.CompletedProcess(argomenti, 0, "", "")
            agg_r._claude = claude_finto
            agg_r.verifica_catalogo = lambda *x, **k: (0, "plugin-v1.0.0", "a" * 40)
            agg_r._rinnova_lucchetto = lambda: None
            uscita, vera, copie = io.StringIO(), shutil.copytree, []

            def copia_con_tetto(*argomenti, **opzioni):
                if Path(argomenti[1]).name in ("copia", "nuova"):  # copytree richiama sé stessa sulle sottocartelle
                    copie.append(1)
                if len(copie) > copie_buone:
                    raise OSError(28, "No space left on device")
                return vera(*argomenti, **opzioni)
            shutil.copytree = copia_con_tetto
            try:
                with Ambiente(ARTURO_RADICE=str(base / f"radice-{nome}"), PATH=senza_gh(base)), \
                        contextlib.redirect_stdout(uscita), contextlib.redirect_stderr(uscita):
                    rc = agg_r._rimetti(orsa, "un file cambiato", False)
            finally:
                shutil.copytree = vera
            return rc, uscita.getvalue(), orsa, copia, fatte

        def ah14():
            rc, testo, orsa, copia, fatte = rimetti("ah14", True, uninstall_rotto=True)
            acceso = (json.loads((orsa / "settings.json").read_text(encoding="utf-8")).get("enabledPlugins") or {})
            elenco = json.loads((orsa / "plugins" / "installed_plugins.json").read_text(encoding="utf-8"))["plugins"]
            if rc != 1 or "install" in fatte or not (copia / "bin" / "x.py").is_file() or "arturo@arturo" not in elenco \
                    or acceso.get("arturo@arturo") is not True or "Non ho toccato niente" in testo:
                return f"uninstall fallito a metà: rc {rc}, chiamate {fatte}, voci {list(elenco)}, acceso {acceso}, {testo[-200:]!r}"
            return ""

        def ah09():
            rc, testo, orsa, copia, fatte = rimetti("ah09", True)
            voce = ((json.loads((orsa / "plugins" / "installed_plugins.json").read_text(encoding="utf-8"))
                     .get("plugins") or {}).get("arturo@arturo") or [{}])[0]
            acceso = (json.loads((orsa / "settings.json").read_text(encoding="utf-8")).get("enabledPlugins") or {})
            riserve = list((orsa / "plugins").glob(".arturo-riserva-*"))
            if rc != 1 or fatte.count("install") != 2 or not (copia / "bin" / "x.py").is_file() \
                    or voce.get("installPath") != str(copia) or acceso.get("arturo@arturo") is not True or riserve \
                    or "claude plugin install arturo" in testo or "Ho rimesso" not in testo:
                return (f"install fallito: rc {rc}, chiamate {fatte}, copia {(copia / 'bin' / 'x.py').is_file()}, voce "
                        f"{voce.get('installPath') == str(copia)}, acceso {acceso}, riserve {len(riserve)}, {testo[-200:]!r}")
            return ""

        def ah10():
            rc, testo, orsa, copia, fatte = rimetti("ah10", False)
            if rc != 1 or "raw.githubusercontent.com/stellakamikaze/arturo/landing-v2/sito/installa.sh" not in testo \
                    or "claude plugin install arturo" in testo or "rilancia /aggiorna" in testo.lower() or larghi(orsa):
                return f"copia di prima non rimessa: rc {rc}, permessi {larghi(orsa)}, {testo[-240:]!r}"
            return ""

        def ah11():
            rc, testo, orsa, copia, _ = rimetti("ah11", True, a_meta=True)
            resti = [x.name for x in copia.parent.iterdir() if x.name != copia.name]
            if rc != 1 or not (copia / "bin" / "x.py").is_file() or (copia / "a-meta.txt").exists() or resti \
                    or "Ho rimesso" not in testo or list((orsa / "plugins").glob(".arturo-riserva-*")):
                return (f"install interrotto: file di prima {(copia / 'bin' / 'x.py').is_file()}, resto a metà "
                        f"{(copia / 'a-meta.txt').exists()}, accanto {resti}, {testo[-200:]!r}")
            return ""

        def ah12():
            rc, testo, orsa, copia, fatte = rimetti("ah12", True, copie_buone=0)
            if rc != 1 or fatte or not (copia / "bin" / "x.py").is_file() or "Non ho toccato niente" not in testo \
                    or list((orsa / "plugins").glob(".arturo-riserva-*")):
                return f"copia non messa da parte: chiamate {fatte}, {testo[-200:]!r}"
            return ""

        def ah13():
            rc, testo, orsa, copia, _ = rimetti("ah13", True, a_meta=True, copie_buone=1)
            riserve = list((orsa / "plugins").glob(".arturo-riserva-*"))
            if rc != 1 or len(riserve) != 1 or not (riserve[0] / "copia" / "bin" / "x.py").is_file() \
                    or str(riserve[0]) not in testo or "Ho rimesso" in testo or larghi(orsa):
                return f"ripristino fallito: riserve {len(riserve)}, permessi {larghi(orsa)}, {testo[-260:]!r}"
            return ""

        for codice, funzione in zip(CASI, (ah01, ah02, ah03, ah04, ah05, ah06, ah07, ah08, ah09, ah10, ah11, ah12,
                                           ah13, ah14)):
            caso(codice, funzione)
    return rossi


VELENI = [
    ("AH01", "bin/aggiornamenti.py", 'if argomenti[:1] in (("install",), ("update",), ("marketplace",)) and errore_ssh(esito):',
     'if argomenti[:1] in (("marketplace",),) and errore_ssh(esito):'),
    ("AH02", "bin/aggiornamenti.py", "return esito.returncode != 0 and any(segno in testo for segno in SEGNI_SSH)",
     "return esito.returncode != 0"),
    ("AH04", "bin/aggiornamenti.py", 'n = max(0, int(env.get("GIT_CONFIG_COUNT") or 0))', "n = 0"),
    ("AH05", "bin/aggiornamenti.py", '    gh = shutil.which("gh")\n    if gh:', '    gh = shutil.which("gh")\n    if False:'),
    ("AH06", "bin/aggiornamenti.py", '        git(r, "fetch", "--quiet", "--tags", src, "main", timeout=90, https=True)\n',
     "        pass\n"),
    ("AH07", "settings.json", '"Arturo\'s own updater, unmodified', '"Arturo updater'),
    ("AH08", "bin/aggiornamenti.py", "    print(togli_impostazioni(orsa), file=sys.stderr)\n", ""),
    ("AH09", "bin/aggiornamenti.py", '    if messo.returncode != 0:\n        messo = _claude("install", NOME_PLUGIN)\n', ""),
    ("AH09", "bin/aggiornamenti.py", "        rimessa = _rimetti_riserva(orsa, riserva, acceso)\n",
     '        rimessa = ""\n'),
    ("AH10", "bin/aggiornamenti.py", "Per installarlo di nuovo, con la verifica della firma, da un terminale: {INSTALLA}",
     "Rilancia /aggiorna, o claude plugin install arturo@arturo."),
    ("AH10", "bin/aggiornamenti.py", 'Arturo adesso non è installato. {togli_impostazioni(orsa)} ', "Arturo adesso non è installato. "),
    ("AH14", "bin/aggiornamenti.py", '        if _rimetti_riserva(orsa, riserva, acceso) == "rimessa":', "        if True:"),
    ("AH11", "bin/aggiornamenti.py", 'if percorso.is_dir() and _impronte(percorso) == riserva["impronte"]:',
     "if percorso.is_dir():"),
    ("AH12", "bin/aggiornamenti.py", "        togli_cartella(cartella)\n        raise\n",
     "        togli_cartella(cartella)\n        return {}\n"),
    ("AH13", "bin/aggiornamenti.py", '    except OSError:\n        return ""\n    if acceso and NOME_PLUGIN',
     '    except OSError:\n        _via_riserva(riserva)\n        return ""\n    if acceso and NOME_PLUGIN'),
]


def avvelena(repo: Path, solo: str = None) -> int:
    esiti = []
    veleni = [v for v in VELENI if not solo or v[0] == solo]
    for caso, rel, giusto, rotto in veleni:
        with tempfile.TemporaryDirectory() as tmp:
            copia = Path(tmp) / "repo"
            shutil.copytree(repo, copia, ignore=shutil.ignore_patterns(".git", "__pycache__", "node_modules", "tests"))
            testo = (copia / rel).read_text(encoding="utf-8")
            assert testo.count(giusto) == 1, f"veleno {caso}: il testo da rompere non c'è più in {rel}"
            with open(copia / rel, "w", encoding="utf-8", newline="\n") as uscita:
                uscita.write(testo.replace(giusto, rotto))
            rossi = prova(copia, solo=caso)
            if not rossi:
                print(f"VELENO {caso} NON ATTACCA: {rotto[:60]!r}")
                return 1
            print(f"VELENO {caso} ROSSO: {rossi[0][:140]}")
            esiti.append(caso)
    print(f"VELENI_ROSSI={','.join(esiti)} veleni={len(veleni)}")
    return 0 if len(esiti) == len(veleni) else 1


def main() -> int:
    for flusso in (sys.stdout, sys.stderr):
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--baseline-ref")
    parser.add_argument("--avvelena", action="store_true")
    parser.add_argument("--solo")
    argomenti = parser.parse_args()
    if argomenti.avvelena:
        return avvelena(Path(argomenti.repo), argomenti.solo)
    rossi = prova(Path(argomenti.repo), argomenti.solo)
    if argomenti.baseline_ref:
        codici = sorted({r.split()[0] for r in rossi})
        assert codici == DISCRIMINANTI, f"baseline non discriminante: rossi {codici}, attesi {DISCRIMINANTI}"
        print(f"BASELINE_DISCRIMINANTE={','.join(codici)}")
        return 0
    for r in rossi:
        print("ROSSO", r)
    totale = 1 if argomenti.solo else len(CASI)
    print(f"aggiorna via HTTPS: {totale - len({r.split()[0] for r in rossi})}/{totale} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
