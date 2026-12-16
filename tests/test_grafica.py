#!/usr/bin/env python3
"""GR01-GR10: anatomy e diagram-design escono dal plugin di Arturo e diventano arturo-grafica (16/12/2026, #7545).
Chiavi, rilasci firmati e CLI finta sono quelli di test_fiducia_2026_11_05.py. Dove c'è un'installazione gira la CLI vera di
Claude Code, su un catalogo in una cartella e repository locali: niente rete.

GR01 impacchetta: Arturo esce senza le due skill, arturo-grafica porta solo quelle; una skill in più o la grafica dentro
     Arturo danno errore; il catalogo senza grafica si ferma, poi tiene quella che ha.
GR02 chi usa già Arturo la riceve da sola, una volta, e le skill sono nella copia installata.
GR03 chi non ha ancora fatto /setup non la riceve.
GR04 arturo aggiunte spegni grafica la toglie e non torna; accendi la rimette. I permessi non si toccano.
GR05 tolta dalla persona con claude plugin uninstall: non torna da sola, l'elenco lo dice, accendi la rimette.
GR06 tag non firmato, firmato da un'altra chiave, o un rilascio firmato che non contiene la grafica: non si installa, e
     l'avvio dice possibile compromissione.
GR07 una grafica nuova arriva con /aggiorna anche se Arturo è già aggiornato.
GR08 l'avvio la installa staccato e lo dice; con gli aggiornamenti a mano lo dice e non la installa.
GR09 la CLI non riesce (sandbox, rete): accendi esce 1, la scelta resta e il giro dopo ci riprova.
GR10 il nome col prefisso nuovo vale per la telemetria e per le aggiunte personali; arturo lascia toglie anche lei.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_fiducia_2026_11_05 as fd  # noqa: E402

ID = "arturo-grafica@arturo"
SKILL = ("anatomy", "diagram-design")
FRAMMENTO = {"permissions": {"deny": ["Read(~/.prova/**)"]}}


class Scena:
    """Arturo 0.4.0 installato con la CLI vera, e un catalogo che elenca anche la grafica."""

    def __init__(self, repo: Path, usato: bool = True):
        self.repo = repo
        self.base = Path(tempfile.mkdtemp(prefix="gr-"))
        self.chiavi = {n: fd.chiave(self.base, n) for n in ("rilasci", "altra")}
        self.orsa, self.catalogo = self.base / "orsa", self.base / "catalogo"
        (self.catalogo / ".claude-plugin").mkdir(parents=True)
        self.orsa.mkdir()
        self.env = dict(fd.ambiente(self.orsa), ARTURO_STACCATO="1")
        for v in ("CLAUDE_PLUGIN_ROOT", "ARTURO_CODICE", "ARTURO_RADICE", "ARTURO_AGGIORNAMENTI", "CLAUDE_CODE_ENTRYPOINT"):
            self.env.pop(v, None)
        self.pub = {n: self.base / n for n in ("arturo", "arturo-grafica")}
        for p in self.pub.values():
            p.mkdir()
            fd.git(p, "init", "-q", "-b", "rilasci")
        self.voci = {}
        fd.copia_plugin(repo, self.pub["arturo"], "0.4.0", self.chiavi["rilasci"][1], self.chiavi["rilasci"][0], FRAMMENTO)
        self.pubblica("arturo", "plugin-v0.4.0")
        self.grafica("0.4.0")
        if usato:
            (self.orsa / "data").mkdir()
            (self.orsa / "data" / "setup-fatto").write_text("fatto\n", encoding="utf-8")
        self.claude("marketplace", "add", self.catalogo)
        p = self.claude("install", "arturo@arturo")
        self.codice = Path(str(self.voce("arturo@arturo").get("installPath") or self.base / "manca"))
        assert (self.codice / "bin" / "aggiornamenti.py").is_file(), f"Arturo non si installa: {p.stdout + p.stderr}"

    def pubblica(self, nome: str, tag: str, firma: str = "rilasci") -> None:
        pub = self.pub[nome]
        fd.git(pub, "add", "-A")
        fd.git(pub, "commit", "-qm", tag)
        if firma:
            fd.git(pub, "-c", "gpg.format=ssh", "-c", f"user.signingkey={self.chiavi[firma][0]}", "tag", "-s", tag, "-m", tag)
        else:
            fd.git(pub, "tag", "-a", tag, "-m", tag)
        sha = fd.git(pub, "rev-parse", "HEAD").stdout.strip()
        self.voci[nome] = {"name": nome, "description": "prova", "source": {
            "source": "url", "url": f"file://{pub}", "ref": tag, "sha": sha}}
        (self.catalogo / ".claude-plugin" / "marketplace.json").write_text(json.dumps({
            "name": "arturo", "owner": {"name": "prova"}, "plugins": list(self.voci.values())}), encoding="utf-8")

    def grafica(self, versione: str, firma: str = "rilasci", nome: str = "arturo-grafica") -> None:
        pub = self.pub["arturo-grafica"]
        for s in SKILL:
            (pub / "skills" / s).mkdir(parents=True, exist_ok=True)
            (pub / "skills" / s / "SKILL.md").write_text(f"---\nname: {s}\ndescription: prova\n---\n{versione}\n", encoding="utf-8")
        (pub / ".claude-plugin").mkdir(exist_ok=True)
        (pub / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": nome, "version": versione}), encoding="utf-8")
        (pub / ".gitattributes").write_bytes(b"* -text\n")
        f = fd.modulo_fiducia(self.repo)
        f.scrivi_manifest(pub)
        f.firma(pub, self.chiavi["rilasci"][0])
        self.pubblica("arturo-grafica", f"grafica-v{versione}", firma)

    def claude(self, *argomenti):
        return fd.esegui([fd.CLAUDE, "plugin", *argomenti], env=self.env)

    def voce(self, chi: str = ID) -> dict:
        try:
            dati = json.loads((self.orsa / "plugins" / "installed_plugins.json").read_text(encoding="utf-8"))
            return dati["plugins"][chi][0]
        except (OSError, ValueError, KeyError, IndexError):
            return {}

    def agg(self, *argomenti, **env):
        p = fd.esegui([sys.executable, self.codice / "bin" / "aggiornamenti.py", *argomenti], env=dict(self.env, **env))
        assert "Traceback" not in p.stderr and "NON CONTROLLATA" not in p.stderr, p.stderr[-400:]
        return p

    def aggiunte(self, *argomenti, **env):
        p = fd.esegui([sys.executable, self.codice / "bin" / "arturo", "aggiunte", *argomenti], env=dict(self.env, **env))
        assert "Traceback" not in p.stderr, p.stderr[-400:]
        return p

    def togli(self) -> None:
        shutil.rmtree(self.base, ignore_errors=True)


def gr01(repo: Path) -> None:
    base = Path(tempfile.mkdtemp(prefix="gr-"))
    genera = [sys.executable, repo / "bin" / "impacchetta.py"]
    try:
        a, g, cat = base / "a", base / "g", base / "cat"
        p = fd.esegui([*genera, "--uscita", a, "--versione", "v0.4.0"])
        q = fd.esegui([*genera, "--plugin", "grafica", "--uscita", g, "--versione", "v0.4.0"])
        assert p.returncode == 0 and q.returncode == 0, (p.stdout + p.stderr + q.stdout + q.stderr)[-300:]
        assert not [s for s in SKILL if (a / "skills" / s).exists()], "le due skill sono ancora nel plugin di Arturo"
        assert sorted(x.name for x in (g / "skills").iterdir()) == sorted(SKILL), "la grafica non porta solo le due skill"
        assert json.loads((g / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["name"] == "arturo-grafica"
        for s in SKILL:
            assert (g / "skills" / s / "LICENSE").is_file(), f"{s} senza licenza"
        (g / "hooks").mkdir()
        (g / "hooks" / "hooks.json").write_text("{}", encoding="utf-8")
        assert fd.esegui([*genera, "--verifica", g]).returncode == 1, "un hook in più nella grafica passa"
        shutil.copytree(repo / "skills" / "anatomy", a / "skills" / "anatomy")
        assert "sta in arturo-grafica" in fd.esegui([*genera, "--verifica", a]).stdout, "la grafica dentro Arturo passa"
        base_cat = [*genera, "--catalogo", cat, "--tag", "plugin-v0.4.0", "--sha", "a" * 40]
        assert fd.esegui(base_cat).returncode != 0 and not cat.exists(), "un catalogo senza grafica si pubblica"
        con = fd.esegui([*base_cat, "--tag-grafica", "grafica-v0.4.0", "--sha-grafica", "b" * 40])
        dopo = fd.esegui([*genera, "--catalogo", cat, "--tag", "plugin-v0.4.1", "--sha", "c" * 40])
        voci = json.loads((cat / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))["plugins"]
        assert con.returncode == 0 and dopo.returncode == 0, (con.stderr + dopo.stderr)[-200:]
        assert [(v["name"], v["source"]["ref"], v["source"]["sha"][0]) for v in voci] == \
            [("arturo", "plugin-v0.4.1", "c"), ("arturo-grafica", "grafica-v0.4.0", "b")], voci
        assert fd.esegui([*base_cat, "--tag-grafica", "plugin-v0.4.0", "--sha-grafica", "b" * 40]).returncode != 0
    finally:
        shutil.rmtree(base, ignore_errors=True)


def gr02(s: Scena) -> None:
    p = s.agg("aggiunte")
    copia = Path(str(s.voce().get("installPath") or "/manca"))
    assert p.returncode == 0 and s.voce().get("version") == "0.4.0", (p.stdout + p.stderr)[-300:]
    assert all((copia / "skills" / n / "SKILL.md").is_file() for n in SKILL), "le skill non sono nella copia"
    assert "3. grafica: accesa\n" in s.aggiunte().stdout, s.aggiunte().stdout
    assert s.agg("aggiunte").stdout == "", "il secondo giro rifà qualcosa"


def gr03(s: Scena) -> None:
    p = s.agg("aggiunte")
    assert not s.voce() and p.stdout == "", f"installata prima di /setup: {p.stdout}"
    s.aggiunte("base", "--se-nuova")
    s.agg("aggiunte")
    assert not s.voce() and "3. grafica: spenta\n" in s.aggiunte().stdout, "chi installa adesso non parte senza"


def gr04(s: Scena) -> None:
    s.agg("aggiunte")
    p = s.aggiunte("spegni", "grafica")
    assert p.returncode == 0 and not s.voce(), (p.stdout + p.stderr)[-300:]
    s.agg("aggiunte")
    s.agg("plugin")
    assert not s.voce(), "spenta, e torna da sola"
    assert "DA APPLICARE" not in s.aggiunte().stdout, "la grafica conta come un permesso da applicare"
    p = s.aggiunte("accendi", "grafica")
    assert p.returncode == 0 and s.voce().get("version") == "0.4.0", (p.stdout + p.stderr)[-300:]
    deny = json.loads((s.orsa / "settings.json").read_text(encoding="utf-8")).get("permissions")
    assert not deny and not (s.orsa / "data" / "arturo-impostazioni.lock").exists(), "accendi grafica scrive permessi"


def gr05(s: Scena) -> None:
    s.agg("aggiunte")
    s.claude("uninstall", ID)
    s.agg("aggiunte")
    s.agg("plugin")
    assert not s.voce(), "tolta dalla persona, e Arturo la rimette"
    assert "il plugin è stato tolto" in s.aggiunte().stdout, s.aggiunte().stdout
    assert s.aggiunte("accendi", "3").returncode == 0 and s.voce(), "accendi non la rimette"


def gr06(s: Scena) -> None:
    prove = (("0.4.1", None, "arturo-grafica", "non ha la firma"), ("0.4.2", "altra", "arturo-grafica", "non ha la firma"),
             ("0.4.3", "rilasci", "un-altro", "non contiene il plugin"))
    for versione, firma, nome, atteso in prove:
        s.grafica(versione, firma, nome)
        s.claude("marketplace", "update", "arturo")
        p = s.agg("aggiunte")
        avvio = s.agg("stato").stdout
        assert p.returncode == 3 and atteso in p.stderr and not s.voce(), f"{versione}: {p.returncode} {p.stderr[-300:]}"
        assert "possibile compromissione" in avvio and "/segnala" in avvio, f"{versione}, avvio: {avvio}"
        assert s.aggiunte("accendi", "grafica").returncode == 3 and not s.voce(), f"{versione}: accendi la installa"


def gr07(s: Scena) -> None:
    s.agg("aggiunte")
    s.grafica("0.5.0")
    vista = s.agg("plugin", "--verifica")
    assert s.voce().get("version") == "0.4.0", "--verifica installa"
    p = s.agg("plugin")
    assert p.returncode == 0 and "GIÀ AGGIORNATO" in p.stdout and "GRAFICA: " in p.stdout, (vista.stdout + p.stdout + p.stderr)[-300:]
    assert s.voce().get("version") == "0.5.0", f"resta la {s.voce().get('version')}"


def gr08(s: Scena) -> None:
    (s.orsa / "session-env").mkdir(exist_ok=True)
    (s.orsa / "session-env" / "aggiornamento.json").write_text(json.dumps({
        "stato": "aggiornato", "plugin": True, "controllato": time.time(), "riuscito": time.time()}), encoding="utf-8")
    sha = s.voce("arturo@arturo").get("gitCommitSha")
    (s.orsa / "session-env" / "plugin-verificato.json").write_text(json.dumps({"sha": sha, "versione": "0.4.0"}), encoding="utf-8")
    mano = s.agg("stato", ARTURO_AGGIORNAMENTI="manuali")
    assert "aggiunte accendi grafica" in mano.stdout and "col suo sì" in mano.stdout, mano.stdout
    assert s.agg("stato", CLAUDE_CODE_ENTRYPOINT="sdk-cli").stdout == "", "parla in una sessione senza persona"
    p = s.agg("stato")
    assert "Lo installo adesso" in p.stdout, p.stdout + p.stderr
    segno, limite = s.orsa / "session-env" / "arturo-grafica.json", time.time() + 120
    while not segno.is_file() and time.time() < limite:
        time.sleep(0.5)
    log = s.orsa / "session-env" / "aggiornamento.log"
    assert s.voce().get("version") == "0.4.0", log.read_text(encoding="utf-8")[-300:] if log.is_file() else "nessun log"
    assert s.agg("stato").stdout == "", "l'avvio dopo ripete la riga"


def gr09(s: Scena) -> None:
    rotta = fd.cli_finta(s.base, "import sys\nsys.exit('Operation not permitted')\n")
    p = s.aggiunte("accendi", "grafica", ARTURO_CLAUDE=str(rotta))
    assert p.returncode == 1 and "Operation not permitted" in p.stderr and "prossima apertura" in p.stderr, p.stdout + p.stderr
    assert "da installare" in s.aggiunte().stdout, s.aggiunte().stdout
    s.agg("aggiunte", ARTURO_CLAUDE=str(rotta))
    assert "Operation not permitted" in json.loads(
        (s.orsa / "session-env" / "arturo-grafica.json").read_text(encoding="utf-8"))["esito"], "il motivo non resta"
    s.agg("aggiunte")
    assert s.voce(), "il giro dopo non ci riprova"


PREFISSI = r"""
import importlib.util, sys
from pathlib import Path
codice = Path(sys.argv[1])
sys.path[:0] = [str(codice / "bin"), str(codice / "hooks")]
import lascia, telemetria
spec = importlib.util.spec_from_file_location("estensione", codice / "hooks" / "estensione-skill.py")
e = importlib.util.module_from_spec(spec)
spec.loader.exec_module(e)
print(e.nome_di_arturo("arturo-grafica:anatomy"), e.nome_di_arturo("altri:anatomy"), e.nome_di_arturo("arturo-grafica:boh"))
print(telemetria.PREFISSO.sub("", "arturo-grafica:anatomy", count=1), telemetria.PREFISSO.sub("", "arturo:humanizer", count=1))
print(lascia.togli_plugin())
"""


def gr10(s: Scena) -> None:
    s.agg("aggiunte")
    p = subprocess.run([sys.executable, "-c", PREFISSI, str(s.codice)], capture_output=True, text=True, encoding="utf-8",
                       env=dict(s.env, PYTHONIOENCODING="utf-8"))
    assert p.stdout.split("\n")[:3] == ["anatomy None None", "anatomy humanizer", "[]"], p.stdout + p.stderr[-300:]
    assert not s.voce() and not s.voce("arturo@arturo"), "arturo lascia non toglie i due plugin"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, default=Path(__file__).resolve().parent.parent)
    ap.add_argument("--baseline-ref", help="controprova: sulla base senza bin/plugin_aggiunti.py ogni caso è rosso")
    ap.add_argument("--solo", help="un caso, per esempio GR04")
    a = ap.parse_args()
    repo, rossi = a.repo.resolve(), []
    if not fd.CLAUDE:
        print("FAIL GR manca la CLI claude: questo banco prova la CLI vera")
        return 1
    casi = sorted((k, v) for k, v in globals().items() if k.startswith("gr") and k[2:].isdigit())
    for nome, f in casi:
        if a.solo and nome != a.solo.lower():
            continue
        scena = None
        try:
            assert (repo / "bin" / "plugin_aggiunti.py").is_file(), "manca bin/plugin_aggiunti.py"
            if nome == "gr01":
                f(repo)
            else:
                scena = Scena(repo, usato=nome != "gr03")
                f(scena)
            print(f"PASS {nome.upper()}")
        except Exception as e:  # noqa: BLE001 - un caso rotto è un caso rosso
            rossi.append(nome.upper())
            print(f"FAIL {nome.upper()} {type(e).__name__}: {str(e)[:500]}")
        finally:
            if scena:
                scena.togli()
    if a.baseline_ref:
        assert len(rossi) == len(casi), f"baseline non discriminante: rossi {rossi} su {len(casi)} casi"
        print(f"BASELINE_DISCRIMINANTE={','.join(rossi)}")
        return 0
    return 1 if rossi else 0


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
