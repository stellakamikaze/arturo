#!/usr/bin/env python3
"""AG01-AG14: arturo aggiunte accende e spegne a gruppi le regole della modalità auto (16/12/2026, #7545).
Il filtro sta in bin/aggiunte.py, l'unione in bin/impostazioni.py, il comando in bin/arturo. Ogni caso gira sul plugin
ridotto ai file che servono, con una config finta (CLAUDE_CONFIG_DIR temporanea).

AG01 ogni inizio di GRUPPI trova una regola sola in settings.json, e nessuna regola sta in due gruppi.
AG02 senza il file della scelta applica scrive le stesse voci di sempre, e il blocco non ha "spente".
AG03 spegni e riaccendi: le regole del gruppo escono e tornano, il resto di settings.json non cambia.
AG04 base spegne tutto: escono solo regole di autoMode.allow, mai deny, ask, soft_deny, environment o permessi.
AG05 una regola uguale che la persona aveva già, o che scrive a gruppo spento, resta anche spegnendo.
AG06 un aggiornamento col gruppo spento porta le voci nuove, e il gruppo resta spento.
AG07 un aggiornamento da una versione senza aggiunte lascia tutto acceso.
AG08 computer spento a metà, nei due versi: il giro dopo finisce il lavoro, e spegnere poi toglie ancora.
AG09 togli e adotta con un gruppo spento: togli non lascia permessi, adotta non cambia settings.json.
AG10 base --se-nuova vale solo dove Arturo non ha ancora scritto niente; dopo, applica lascia fuori i gruppi.
AG11 il file della scelta rotto: vale l'ultima scelta applicata, e le regole di blocco nuove arrivano.
AG12 applica che non riesce (settings.json rotto, hook doppio): esce 1 e la scelta torna quella di prima.
AG13 elenco: nomi, stato, numeri; un nome sbagliato esce 1 e non scrive; nel clone non si spegne niente.
AG14 settings.json coi permessi di Arturo ma senza blocco: un gruppo spento esce.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BLOCCO = "data/arturo-impostazioni.lock"
SCELTA = "data/arturo-aggiunte.json"


class Banco:
    def __init__(self, repo: Path):
        self.repo = repo
        self.settings = json.loads((repo / "settings.json").read_text(encoding="utf-8"))
        self.base = Path(tempfile.mkdtemp(prefix="ag-"))
        self.codice = self.base / "plugin"
        for cartella in ("bin", "hooks"):
            shutil.copytree(str(repo / cartella), str(self.codice / cartella),
                            ignore=shutil.ignore_patterns("__pycache__"))
        (self.codice / "impostazioni").mkdir()
        (self.codice / ".claude-plugin").mkdir()
        (self.codice / ".claude-plugin" / "plugin.json").write_text('{"version": "9.9.9"}', encoding="utf-8")
        hook = '{"hooks": {"Stop": [{"hooks": [{"command": "x ${CLAUDE_PLUGIN_ROOT}/hooks/hub.py"}]}]}}'
        (self.codice / "hooks" / "hooks.json").write_text(hook, encoding="utf-8")
        self.imp = {k: v for k, v in self.settings.items() if k != "hooks"}
        self.frammento(self.imp)
        self.n = 0

    def frammento(self, dati: dict) -> None:
        (self.codice / "impostazioni" / "arturo.json").write_text(json.dumps(dati), encoding="utf-8")

    def orsa(self, settings=None, **file) -> Path:
        self.n += 1
        o = self.base / f"orsa{self.n}"
        (o / "data").mkdir(parents=True)
        if settings is not None:
            scrivi(o, "settings.json", settings)
        return o

    def arturo(self, orsa: Path, *argomenti: str, codice: Path = None):
        env = dict(os.environ, CLAUDE_CONFIG_DIR=str(orsa), HOME=str(self.base), USERPROFILE=str(self.base),
                   ARTURO_TELEMETRIA="0", PYTHONIOENCODING="utf-8")
        for v in ("CLAUDE_PLUGIN_ROOT", "ARTURO_CODICE", "ARTURO_RADICE"):
            env.pop(v, None)
        r = subprocess.run([sys.executable, str((codice or self.codice) / "bin" / "arturo"), *argomenti],
                           capture_output=True, text=True, encoding="utf-8", env=env, stdin=subprocess.DEVNULL)
        assert "Traceback" not in r.stderr, f"{argomenti}: {r.stderr[-300:]}"
        return r

    def bene(self, orsa: Path, *argomenti: str) -> str:
        r = self.arturo(orsa, *argomenti)
        assert r.returncode == 0, f"{argomenti} esce {r.returncode}: {(r.stderr or r.stdout)[-300:]}"
        return r.stdout

    def regole(self, *nomi: str) -> list:
        inizi = tuple(i for n in nomi for i in self.gruppi()[n]["regole"])
        return [r for r in self.imp["autoMode"]["allow"] if r.startswith(inizi)]

    def gruppi(self) -> dict:
        sys.path.insert(0, str(self.codice / "bin"))
        import aggiunte
        return aggiunte.GRUPPI


def scrivi(orsa: Path, nome: str, dati) -> None:
    (orsa / nome).write_text(dati if isinstance(dati, str) else json.dumps(dati), encoding="utf-8")


def dati(orsa: Path, nome: str = "settings.json") -> dict:
    return json.loads((orsa / nome).read_text(encoding="utf-8"))


def allow(orsa: Path) -> list:
    return (dati(orsa).get("autoMode") or {}).get("allow") or []


def senza_allow(settings: dict) -> dict:
    auto = {k: v for k, v in (settings.get("autoMode") or {}).items() if k != "allow"}
    return dict(settings, autoMode=auto)


def ag01(b: Banco) -> None:
    voci, viste = b.settings["autoMode"]["allow"], []
    for nome, g in b.gruppi().items():
        for inizio in g["regole"]:
            trovate = [r for r in voci if r.startswith(inizio)]
            assert len(trovate) == 1, f"{nome}: {inizio!r} trova {len(trovate)} regole"
            viste += trovate
    assert len(viste) == len(set(viste)), "una regola sta in due gruppi"


def ag02(b: Banco) -> None:
    o = b.orsa()
    b.bene(o, "impostazioni", "applica")
    assert allow(o) == b.imp["autoMode"]["allow"], "senza scelta mancano delle regole"
    assert "spente" not in dati(o, BLOCCO) and dati(o, BLOCCO)["frammento"] == b.imp, "il blocco è cambiato"


def ag03(b: Banco) -> None:
    o = b.orsa({"permissions": {"allow": ["Bash(mio:*)"]}, "autoMode": {"allow": ["$defaults", "Regola mia: allow."]}})
    b.bene(o, "impostazioni", "applica")
    prima = dati(o)
    b.bene(o, "aggiunte", "spegni", "server")
    via = [r for r in prima["autoMode"]["allow"] if r not in allow(o)]
    assert sorted(via) == sorted(b.regole("server")), f"spegni server toglie {len(via)} regole"
    assert senza_allow(dati(o)) == senza_allow(prima), "spegni cambia altre voci"
    assert dati(o, BLOCCO)["frammento"] == b.imp, "il blocco non tiene il frammento intero: l'avvio riapplica ogni volta"
    b.bene(o, "aggiunte", "accendi", "1", "2")
    assert sorted(allow(o)) == sorted(prima["autoMode"]["allow"]), "accendi non riporta le regole"
    b.bene(o, "aggiunte", "spegni", "server")
    assert not set(b.regole("server")) & set(allow(o)), "la seconda volta spegni non toglie più"


def ag04(b: Banco) -> None:
    o = b.orsa()
    b.bene(o, "impostazioni", "applica")
    prima = dati(o)
    b.bene(o, "aggiunte", "base")
    tolte = [r for r in b.imp["autoMode"]["allow"] if r not in allow(o)]
    assert sorted(tolte) == sorted(b.regole("sviluppo", "server")), f"base toglie {len(tolte)} regole"
    assert senza_allow(dati(o)) == senza_allow(prima), "base cambia anche altre voci"
    for k in ("deny", "ask"):
        assert dati(o)["permissions"][k] == b.imp["permissions"][k], f"base tocca permissions.{k}"
    assert dati(o)["autoMode"]["soft_deny"] == b.imp["autoMode"]["soft_deny"], "base tocca soft_deny"


def ag05(b: Banco) -> None:
    mia, altra = b.regole("server")[:2]
    o = b.orsa({"autoMode": {"allow": ["$defaults", mia]}})
    b.bene(o, "impostazioni", "applica")
    uscita = b.bene(o, "aggiunte", "spegni", "server")
    assert mia in allow(o) and altra not in allow(o), "la regola della persona è uscita col gruppo"
    assert "rimaste di questi gruppi: 1." in uscita, f"non dice che una regola resta: {uscita!r}"
    s = dati(o)
    s["autoMode"]["allow"].append(altra)
    scrivi(o, "settings.json", s)
    b.bene(o, "aggiunte", "accendi", "server")
    b.bene(o, "aggiunte", "spegni", "server")
    assert mia in allow(o) and altra in allow(o), "una regola scritta a gruppo spento è uscita"
    # La persona toglie la sua: riaccesa, la regola è di Arturo, e spegnendo esce.
    s = dati(o)
    s["autoMode"]["allow"].remove(mia)
    scrivi(o, "settings.json", s)
    b.bene(o, "impostazioni", "applica")
    assert mia not in allow(o), "applica rimette una regola tolta a gruppo spento"
    b.bene(o, "aggiunte", "accendi", "server")
    assert mia in allow(o), "accendi non la riporta"
    b.bene(o, "aggiunte", "spegni", "server")
    assert mia not in allow(o), "una regola tornata con Arturo non esce più"


def nuovo_rilascio(b: Banco) -> dict:
    dopo = json.loads(json.dumps(b.imp))
    dopo["permissions"]["deny"].append("Bash(nuovo-divieto:*)")
    dopo["autoMode"]["allow"].append("Regola nuova di Arturo: allow.")
    b.frammento(dopo)
    return dopo


def ag06(b: Banco) -> None:
    o = b.orsa()
    b.bene(o, "impostazioni", "applica")
    b.bene(o, "aggiunte", "spegni", "sviluppo")
    nuovo_rilascio(b)
    b.bene(o, "impostazioni", "applica")
    assert "Bash(nuovo-divieto:*)" in dati(o)["permissions"]["deny"], "la regola di blocco nuova non arriva"
    assert "Regola nuova di Arturo: allow." in allow(o), "la regola nuova del base non arriva"
    assert not set(b.regole("sviluppo")) & set(allow(o)), "l'aggiornamento riaccende il gruppo"
    assert "niente da cambiare" in b.bene(o, "impostazioni", "stato"), "dopo applica resta altro da applicare"


def ag07(b: Banco) -> None:
    o = b.orsa(b.imp)
    scrivi(o, BLOCCO, {"versione": "0.2.36", "frammento": b.imp, "gia": {}})
    scrivi(o, "data/setup-fatto", "2026-12-01")
    nuovo_rilascio(b)
    b.bene(o, "impostazioni", "applica")
    assert set(b.regole("sviluppo", "server")) <= set(allow(o)), "l'aggiornamento toglie regole a chi usa già Arturo"
    assert b.bene(o, "aggiunte").count(": accesa") == len(b.gruppi()), "le aggiunte non risultano tutte accese"


def ag08(b: Banco) -> None:
    o = b.orsa()
    b.bene(o, "impostazioni", "applica")
    acceso, blocco_acceso = dati(o), dati(o, BLOCCO)
    b.bene(o, "aggiunte", "spegni", "server")
    spento, blocco_spento = dati(o), dati(o, BLOCCO)
    regole = set(b.regole("server"))
    versi = (("spegni", blocco_spento, blocco_acceso, ["server"]), ("accendi", blocco_acceso, blocco_spento, []))
    for verso, blocco, prima, scelta in versi:
        for nome, settings in (("prima di settings.json", acceso if scelta else spento),
                               ("dopo settings.json", spento if scelta else acceso)):
            q = b.orsa(settings)
            in_corso = {k: prima[k] for k in ("frammento", "spente") if k in prima}
            scrivi(q, BLOCCO, dict(blocco, in_corso=in_corso))
            scrivi(q, SCELTA, {"spente": scelta})
            b.bene(q, "impostazioni", "applica")
            presenti = regole & set(allow(q))
            assert presenti == (set() if scelta else regole), f"{verso}, fermo {nome}: {len(presenti)} regole"
            assert "in_corso" not in dati(q, BLOCCO), f"{verso}, fermo {nome}: il blocco resta a metà"
            b.bene(q, "aggiunte", "spegni", "server")
            assert not regole & set(allow(q)), f"{verso}, fermo {nome}: spegnere non toglie più le regole"


def ag09(b: Banco) -> None:
    o = b.orsa({"autoMode": {"allow": ["$defaults", "Regola mia: allow."]}})
    b.bene(o, "impostazioni", "applica")
    b.bene(o, "aggiunte", "spegni", "server")
    b.bene(o, "impostazioni", "togli")
    assert allow(o) == ["$defaults", "Regola mia: allow."], f"togli lascia {len(allow(o))} regole"
    b.bene(o, "impostazioni", "applica")
    assert not set(b.regole("server")) & set(allow(o)) and set(b.regole("sviluppo")) <= set(allow(o)), \
        "applica dopo togli non rispetta la scelta"
    q = b.orsa(b.imp)
    scrivi(q, SCELTA, {"spente": ["server"]})
    b.bene(q, "impostazioni", "adotta")
    assert dati(q) == b.imp and dati(q, BLOCCO).get("spente") == ["server"], "adotta cambia settings o perde la scelta"
    b.bene(q, "impostazioni", "applica")
    assert set(b.regole("server")) <= set(allow(q)), "dopo adotta, applica toglie regole della persona"


def ag10(b: Banco) -> None:
    o = b.orsa({"theme": "dark"})
    b.bene(o, "aggiunte", "base", "--se-nuova")
    assert dati(o) == {"theme": "dark"} and not (o / BLOCCO).exists(), "base scrive settings.json prima del sì"
    assert "autoMode" in b.bene(o, "impostazioni", "stato"), "stato non mostra la modalità auto"
    b.bene(o, "impostazioni", "applica")
    assert len(allow(o)) == len(b.imp["autoMode"]["allow"]) - len(b.regole("sviluppo", "server")), "gruppi non esclusi"
    b.bene(o, "aggiunte", "accendi", "sviluppo")
    b.bene(o, "aggiunte", "base", "--se-nuova")
    assert set(b.regole("sviluppo")) <= set(allow(o)), "un secondo /setup spegne ciò che la persona ha acceso"
    usata, fatta = b.orsa(b.imp), b.orsa()
    scrivi(fatta, "data/setup-fatto", "2026-12-01")
    for q in (usata, fatta):
        b.bene(q, "aggiunte", "base", "--se-nuova")
        assert not (q / SCELTA).exists(), "base --se-nuova spegne le aggiunte a chi usa già Arturo"


def ag11(b: Banco) -> None:
    o = b.orsa()
    b.bene(o, "impostazioni", "applica")
    b.bene(o, "aggiunte", "spegni", "server")
    nuovo_rilascio(b)
    for rotto in ("{", "[]", '{"spente": "server"}'):
        scrivi(o, SCELTA, rotto)
        b.bene(o, "impostazioni", "applica")
        assert not set(b.regole("server")) & set(allow(o)), f"{rotto!r}: il gruppo si riaccende da solo"
    assert "Bash(nuovo-divieto:*)" in dati(o)["permissions"]["deny"], "la regola di blocco nuova non arriva"


def ag12(b: Banco) -> None:
    o = b.orsa()
    b.bene(o, "impostazioni", "applica")
    s = dati(o)
    s["hooks"] = {"Stop": [{"hooks": [{"type": "command", "command": "python3 ~/.claude/hooks/hub.py stop"}]}]}
    for rotto in (json.dumps(s), "{"):
        scrivi(o, "settings.json", rotto)
        r = b.arturo(o, "aggiunte", "spegni", "server")
        assert r.returncode == 1 and "quella di prima" in r.stderr, f"esce {r.returncode}: {r.stderr[-200:]}"
        assert not (o / SCELTA).exists(), "la scelta resta scritta e non applicata"
        assert (o / "settings.json").read_text(encoding="utf-8") == rotto, "settings.json è cambiato"


def ag13(b: Banco) -> None:
    o = b.orsa()
    b.bene(o, "impostazioni", "applica")
    b.bene(o, "aggiunte", "spegni", "2")
    uscita = b.bene(o, "aggiunte")
    assert "1. sviluppo: accesa" in uscita and "2. server: spenta" in uscita, f"elenco: {uscita!r}"
    prima = (o / SCELTA).read_text(encoding="utf-8")
    for sbagliato in (["spegni", "guardie"], ["spegni", "0"], ["accendi", "3"]):
        r = b.arturo(o, "aggiunte", *sbagliato)
        assert r.returncode == 1 and "sviluppo" in r.stderr, f"{sbagliato} esce {r.returncode}: {r.stderr!r}"
    for incompleto in (["spegni"], ["base", "server"], ["boh"]):
        assert b.arturo(o, "aggiunte", *incompleto).returncode == 2, f"{incompleto} non esce 2"
    assert (o / SCELTA).read_text(encoding="utf-8") == prima, "un nome sbagliato ha cambiato la scelta"
    clone = b.orsa()
    r = b.arturo(clone, "aggiunte", "spegni", "server", codice=b.repo)
    assert r.returncode == 1 and not (clone / SCELTA).exists(), "nel clone spegne qualcosa"
    assert b.arturo(clone, "aggiunte", codice=b.repo).returncode == 0, "nel clone l'elenco non esce"


def ag14(b: Banco) -> None:
    o = b.orsa(b.imp)
    scrivi(o, SCELTA, {"spente": ["server"]})
    b.bene(o, "impostazioni", "applica")
    assert not set(b.regole("server")) & set(allow(o)), "senza blocco il gruppo spento resta"
    senza = {k: v for k, v in b.imp.items() if k != "autoMode"}
    q = b.orsa(senza)
    scrivi(q, SCELTA, {"spente": ["server"]})
    b.bene(q, "impostazioni", "applica")
    assert allow(q), "senza autoMode le regole non arrivano"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, default=Path(__file__).resolve().parent.parent)
    ap.add_argument("--baseline-ref", help="controprova: sulla base senza bin/aggiunte.py ogni caso è rosso")
    a = ap.parse_args()
    rossi = []
    casi = sorted((k, v) for k, v in globals().items() if k.startswith("ag") and k[2:].isdigit())
    for nome, f in casi:
        banco = Banco(a.repo.resolve())
        try:
            assert (banco.repo / "bin" / "aggiunte.py").is_file(), "manca bin/aggiunte.py"
            f(banco)
            print(f"PASS {nome.upper()}")
        except Exception as e:  # noqa: BLE001
            rossi.append(nome.upper())
            print(f"FAIL {nome.upper()} {type(e).__name__} {e}")
        finally:
            shutil.rmtree(str(banco.base), ignore_errors=True)
    if a.baseline_ref:
        assert len(rossi) == len(casi), f"baseline non discriminante: rossi {rossi} su {len(casi)} casi"
        print(f"BASELINE_DISCRIMINANTE={','.join(rossi)}")
        return 0
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
