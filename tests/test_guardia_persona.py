#!/usr/bin/env python3
"""GP01-GP10: le guardie della persona e la regola accettata che non basta (#7526, 17/12/2026).

GP01 una guardia nasce come avviso, con due esempi: uno dove scatta e uno dove tace. Se un esempio non torna, se
     l'espressione è rotta o troppo lenta, non si scrive niente.
GP02 da avviso: il comando parte, e Claude riceve la regola; un comando che non c'entra non riceve niente.
GP03 blocca solo con le parole della persona; allora il comando si nega, e con `avvisa` torna un avviso.
GP04 file e testo: Write, Edit e MultiEdit, il percorso con le barre di Windows, e --salvo che fa tacere.
GP05 prompt: solo un avviso, e `blocca` è rifiutato.
GP06 risposta: da avviso una riga alla persona; da blocco un block una volta sola per turno, anche con ARTURO_CONTINUA=0.
GP07 il file rotto, una riga rotta o un'espressione rotta non fermano il lavoro, e il comando non riscrive un file rotto.
GP08 `arturo guardia togli` passa sempre, anche con una guardia che blocca ogni comando; con altro accanto no.
GP09 il registro conta gli scatti senza il testo, e l'elenco li dice.
GP10 una correzione venuta dopo il sì a una regola riapre l'elenco da sola, `torna` la propone con la prova, una di prima
     del sì non vale, un no chiude la regola.

Con --avvelena ogni caso riceve una copia rotta nel punto che sorveglia e deve diventare rosso.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

DATE = ["nuova", "date-corte", "--dove", "testo", "--cerca", r"\b0\d/\d\d\b", "--regola", "Le date in forma 4/11, mai 04/11",
        "--scatta", "ci vediamo il 04/11", "--tace", "ci vediamo il 4/11"]
ORIGINALI = ["nuova", "niente-originali", "--dove", "comando", "--cerca", r"\boriginali/", "--regola",
             "Mai toccare la cartella originali", "--scatta", "mv originali/a.doc b.doc", "--tace", "mv copie/a.doc b.doc"]


class Lab:
    def __init__(self, repo: Path, tmp: Path) -> None:
        self.repo, self.home = repo, tmp
        self.cl = tmp / ".claude"
        (self.cl / "data" / "correzioni").mkdir(parents=True)
        (self.cl / "data" / "setup-fatto").write_text("2026-12-01\n", encoding="utf-8")
        self.file = self.cl / "personale" / "guardie.json"

    def env(self, **extra) -> dict:
        env = {k: v for k, v in os.environ.items()
               if k not in ("CLAUDE_CONFIG_DIR", "ARTURO_RADICE", "ARTURO_SPAZI", "ARTURO_CONTINUA", "CLAUDE_JOB_DIR",
                            "HC_TERMINAL_ID", "ARTURO_TITOLO_FIGLIO", "ARTURO_HUB_TABELLA")}
        env.update(HOME=str(self.home), USERPROFILE=str(self.home), PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1",
                   CLAUDE_CODE_SESSION_ID="s-prova", ARTURO_TELEMETRIA="0")
        return dict(env, **extra)

    def _gira(self, argv: list, ingresso: str = "", **extra):
        return subprocess.run([sys.executable, "-B", *argv], input=ingresso, env=self.env(**extra), capture_output=True,
                              text=True, encoding="utf-8", errors="replace", timeout=60, cwd=str(self.home))

    def arturo(self, *argomenti: str, **extra):
        return self._gira([str(self.repo / "bin" / "arturo"), *argomenti], **extra)

    def guardia(self, *argomenti: str):
        return self.arturo("guardia", *argomenti)

    def voci(self) -> list:
        return json.loads(self.file.read_text(encoding="utf-8"))["guardie"] if self.file.exists() else []

    def evento(self, **dati) -> dict:
        """L'evento passa dall'hook com'è in hub.py, con la sola riga delle guardie della persona."""
        r = self._gira([str(self.repo / "hooks" / "guardia_persona.py")],
                       json.dumps(dict({"session_id": "s-prova", "hook_event_name": "PreToolUse"}, **dati)))
        assert r.returncode == 0, f"l'hook esce {r.returncode}: {r.stderr[-200:]}"
        return json.loads(r.stdout)["hookSpecificOutput"] if r.stdout.strip() else {}

    def bash(self, comando: str) -> dict:
        return self.evento(tool_name="Bash", tool_input={"command": comando})

    def stop(self, testo: str, attivo: bool = False, **extra) -> dict:
        r = self._gira([str(self.repo / "hooks" / "continua.py")], json.dumps(
            {"session_id": "s-prova", "hook_event_name": "Stop", "last_assistant_message": testo,
             "stop_hook_active": attivo}), **extra)
        return json.loads(r.stdout) if r.stdout.strip() else {}

    def correggi(self, sessione: str, testo: str, quando: str) -> None:
        (self.cl / "data" / "correzioni" / f"{sessione}.json").write_text(
            json.dumps([{"testo": testo, "quando": quando}]), encoding="utf-8")


def gp01(lab: Lab) -> None:
    r = lab.guardia(*DATE)
    assert r.returncode == 0 and [g["azione"] for g in lab.voci()] == ["avvisa"], f"non nasce come avviso: {r.stderr} {lab.voci()}"
    for cosa, cambi in (("--scatta", {"--scatta": "ci vediamo il 4/11"}), ("--tace", {"--tace": "il 05/12 no"}),
                        ("rotta", {"--cerca": "(04"}), ("lenta", {"--cerca": r"(a+)+$"})):
        a = [x if x != "date-corte" else "seconda" for x in DATE]
        for k, v in cambi.items():
            a[a.index(k) + 1] = v
        if cosa == "lenta":
            a[a.index("--scatta") + 1], a[a.index("--tace") + 1] = "aaa", "bbb"
        r = lab.guardia(*a)
        assert r.returncode == 2 and len(lab.voci()) == 1, f"{cosa}: accettata, rc {r.returncode} {r.stdout}"


def gp02(lab: Lab) -> None:
    lab.guardia(*ORIGINALI)
    u = lab.bash("mv originali/a.doc b.doc")
    assert "Mai toccare la cartella originali" in u.get("additionalContext", "") and "permissionDecision" not in u, f"avviso: {u}"
    assert lab.bash("ls copie") == {}, "parla anche su un comando che non c'entra"
    tabella = subprocess.run([sys.executable, "-B", "-c", "import sys; sys.path.insert(0, sys.argv[1]); import hub; "
                              "print([v for v in ('pre', 'prompt') for r in hub.TABELLA[v] if r[2] == 'hooks/guardia_persona.py'],"
                              " 'hooks/guardia_persona.py' in hub.SUGGERIMENTI)", str(lab.repo / "hooks")],
                             capture_output=True, text=True, env=lab.env()).stdout.strip()
    assert tabella == "['pre', 'prompt'] True", f"hub.py non la lancia o la tratta come una protezione: {tabella}"


def gp03(lab: Lab) -> None:
    lab.guardia(*ORIGINALI)
    r = lab.guardia("blocca", "niente-originali")
    assert r.returncode == 2 and lab.voci()[0]["azione"] == "avvisa", "blocca senza le parole della persona"
    assert lab.guardia("blocca", "niente-originali", "--parole", "sì, fermalo proprio").returncode == 0, "blocca non riesce"
    u = lab.bash("mv originali/a.doc b.doc")
    assert u.get("permissionDecision") == "deny" and "Mai toccare" in u.get("permissionDecisionReason", ""), f"non nega: {u}"
    lab.guardia("avvisa", "niente-originali")
    assert "permissionDecision" not in lab.bash("mv originali/a.doc b.doc"), "avvisa non toglie il blocco"


def gp04(lab: Lab) -> None:
    lab.guardia(*DATE, "--salvo", "protocollo")
    for nome, inp in (("Write", {"file_path": "a.md", "content": "il 04/11"}), ("Edit", {"file_path": "a.md", "new_string": "il 04/11"}),
                      ("MultiEdit", {"file_path": "a.md", "edits": [{"new_string": "x"}, {"new_string": "il 04/11"}]})):
        assert "4/11" in lab.evento(tool_name=nome, tool_input=inp).get("additionalContext", ""), f"{nome} non scatta"
    assert lab.evento(tool_name="Write", tool_input={"file_path": "a.md", "content": "protocollo 04/11"}) == {}, "--salvo non vale"
    assert lab.evento(tool_name="Edit", tool_input={"file_path": "a.md", "old_string": "il 04/11", "new_string": "il 4/11"}) == {}, \
        "scatta sul testo tolto"
    lab.guardia("nuova", "cartella-ferma", "--dove", "file", "--cerca", "contratti/firmati/", "--regola", "I firmati non si toccano",
                "--scatta", "/x/contratti/firmati/a.doc", "--tace", "/x/contratti/bozze/a.doc")
    u = lab.evento(tool_name="Write", tool_input={"file_path": "C:\\lavori\\contratti\\firmati\\a.doc", "content": "x"})
    assert "I firmati non si toccano" in u.get("additionalContext", ""), f"percorso di Windows: {u}"


def gp05(lab: Lab) -> None:
    lab.guardia("nuova", "preventivi", "--dove", "prompt", "--cerca", "preventivo", "--regola", "Le cifre senza IVA",
                "--scatta", "fai il preventivo", "--tace", "fai la lettera")
    u = lab.evento(hook_event_name="UserPromptSubmit", prompt="Fai il preventivo per Rosa")
    assert "Le cifre senza IVA" in u.get("additionalContext", ""), f"il promemoria non arriva: {u}"
    r = lab.guardia("blocca", "preventivi", "--parole", "sì blocca")
    assert r.returncode == 2 and lab.voci()[0]["azione"] == "avvisa", "un messaggio della persona si può fermare"


def gp06(lab: Lab) -> None:
    lab.guardia(*["risposta" if x == "testo" else x for x in DATE])
    u = lab.stop("Ci vediamo il 04/11.")
    assert "4/11" in u.get("systemMessage", "") and "decision" not in u, f"da avviso: {u}"
    assert lab.stop("Ci vediamo il 4/11.") == {}, "parla su una risposta giusta"
    lab.guardia("blocca", "date-corte", "--parole", "sì, fermati")
    for extra in ({}, {"ARTURO_CONTINUA": "0"}):
        u = lab.stop("Ci vediamo il 04/11.", **extra)
        assert u.get("decision") == "block" and "4/11" in u.get("reason", ""), f"da blocco con {extra}: {u}"
    assert lab.stop("Ci vediamo il 04/11.", attivo=True) == {}, "blocca due volte lo stesso turno"


def gp07(lab: Lab) -> None:
    lab.guardia(*ORIGINALI)
    buona = lab.voci()[0]
    lab.file.write_text(json.dumps({"guardie": [{"nome": "storta"}, 7, dict(buona, nome="rotta", cerca="("), buona]}), encoding="utf-8")
    assert "Mai toccare" in lab.bash("mv originali/a b").get("additionalContext", ""), "una riga rotta spegne le altre"
    assert "non si legge" in lab.guardia().stdout, "l'elenco non dice la guardia rotta"
    lab.file.write_text("{rotto", encoding="utf-8")
    assert lab.bash("mv originali/a b") == {}, "col file rotto l'hook parla"
    r = lab.guardia(*DATE)
    assert r.returncode == 2 and lab.file.read_text(encoding="utf-8") == "{rotto", f"il file rotto è riscritto: {r.stdout}"


def gp08(lab: Lab) -> None:
    lab.guardia("nuova", "tutto-fermo", "--dove", "comando", "--cerca", "arturo|rm", "--regola", "Niente",
                "--scatta", "arturo todo", "--tace", "ls")
    lab.guardia("blocca", "tutto-fermo", "--parole", "sì")
    for c in ("python3 ~/.claude/bin/arturo guardia togli tutto-fermo", 'python3 "$ARTURO_CODICE/bin/arturo" guardia togli tutto-fermo'):
        assert lab.bash(c) == {}, f"non si può togliere la guardia: {c}"
    for c in ("arturo guardia; rm a", "arturo guardia && rm a", "arturo guardia $(rm a)", "arturo todo"):
        assert lab.bash(c).get("permissionDecision") == "deny", f"passa: {c}"


def gp09(lab: Lab) -> None:
    lab.guardia(*ORIGINALI)
    lab.bash("mv originali/lettera-a-rosa.doc b.doc")
    assert "scattata 1 volta," in lab.guardia().stdout, f"elenco: {lab.guardia().stdout}"
    lab.bash("mv originali/lettera-a-rosa.doc b.doc")
    registro = (lab.cl / "cache" / "guardie-persona" / "registro.jsonl").read_text(encoding="utf-8")
    assert len(registro.splitlines()) == 2 and "rosa" not in registro, f"registro: {registro}"
    assert "scattata 2 volte" in lab.guardia().stdout, f"elenco: {lab.guardia().stdout}"
    assert lab.guardia("togli", "niente-originali").returncode == 0 and lab.voci() == [], "togli non toglie"


def gp10(lab: Lab) -> None:
    for n, t in enumerate(("Le date in forma 4/11", "Niente zero davanti al giorno", "Scrivi 4/11 e non 04/11")):
        lab.correggi(f"s{n}", t, f"2026-12-0{n + 1}T10:00:00")

    def ripetute(sessione: str):
        r = lab.arturo("correzione", "ripetute", CLAUDE_CODE_SESSION_ID=sessione)
        return r.returncode, r.stdout, re.findall(r"(?m)^([0-9a-f]{6}) · \d", r.stdout)

    _, _, sigle = ripetute("a")
    r = lab.arturo("correzione", "regola", "Le date senza zero", *sigle)
    ident = re.search(r"REGOLA ([0-9a-f]{6})", r.stdout).group(1)
    assert lab.arturo("correzione", "torna", ident, sigle[0]).returncode == 2, "torna vale senza il sì alla regola"
    lab.arturo("correzione", "risposta", ident, "si")
    stato_f = lab.cl / "data" / "correzioni" / "regole" / "stato.json"
    stato = json.loads(stato_f.read_text(encoding="utf-8"))
    stato["regole"][ident].update(risposta_quando="2026-12-05T10:00:00", quando="2026-12-05T09:00:00", sessione="vecchia")
    stato_f.write_text(json.dumps(stato), encoding="utf-8")
    assert ripetute("b")[0] == 3, "l'elenco esce senza una correzione nuova"
    lab.correggi("s7", "Il volantino è verde", "2026-12-04T10:00:00")
    assert ripetute("b")[0] == 3, "una correzione di prima del sì riapre l'elenco"
    lab.correggi("s8", "Ancora lo zero nelle date", "2026-12-09T10:00:00")
    rc, testo, nuove = ripetute("b")
    assert rc == 0 and len(nuove) == 1 and f"{ident} · dal 5/12 · Le date senza zero" in testo, f"il ritorno non esce: {rc} {testo}"
    di_prima = hashlib.sha256("s7\0Il volantino è verde".encode("utf-8")).hexdigest()[:6]
    assert lab.arturo("correzione", "torna", ident, di_prima).returncode == 4, "una correzione di prima del sì fa da prova"
    r = lab.arturo("correzione", "torna", ident, *nuove)
    assert r.returncode == 0 and "NON BASTA" in r.stdout and "Ancora lo zero nelle date" in r.stdout, f"torna: {r.stdout} {r.stderr}"
    lab.arturo("correzione", "risposta", ident, "no")
    regola = json.loads(stato_f.read_text(encoding="utf-8"))["regole"][ident]
    assert regola["risposta"] == "sì" and regola["ritorni"][0]["risposta"] == "no", f"il no va alla regola: {regola}"
    dopo = (dt.datetime.now() + dt.timedelta(hours=1)).isoformat(timespec="seconds")
    lab.correggi("s9", "Di nuovo lo zero", dopo)
    lab.correggi("s10", "Il volantino è blu", dopo)  # tre sessioni: l'elenco esce comunque
    testo = ripetute("c")[1]
    assert "Di nuovo lo zero" in testo and "REGOLE ACCETTATE" not in testo, f"dopo il no la regola torna: {testo}"
    guida = (lab.repo / "shared" / "fine-correzioni.md").read_text(encoding="utf-8")
    for pezzo in ("arturo correzione torna <ID>", "arturo guardia nuova", "--parole", "all'inizio avvisa soltanto"):
        assert pezzo in guida, f"shared/fine-correzioni.md non dice {pezzo!r}"


CASI = {"GP01": gp01, "GP02": gp02, "GP03": gp03, "GP04": gp04, "GP05": gp05, "GP06": gp06, "GP07": gp07, "GP08": gp08,
        "GP09": gp09, "GP10": gp10}
HOOK, CLI, RIP = "hooks/guardia_persona.py", "bin/guardie_persona.py", "bin/correzioni_ripetute.py"
VELENI = [
    ("GP01", CLI, '"cerca": o["cerca"], "azione": "avvisa"', '"cerca": o["cerca"], "azione": "blocca"'),
    ("GP01", CLI, '    if gp.scatta(g, o["tace"]):', "    if False:"),
    ("GP01", CLI, '    if lenta(g, [o["scatta"], o["tace"]]):', "    if False:"),
    ("GP02", HOOK, 'if g["azione"] == "blocca" and evento == "PreToolUse"]', 'if evento == "PreToolUse"]'),
    ("GP02", "hooks/hub.py", 'SUGGERIMENTI = {"hooks/memory-comando.py", "hooks/guardia_persona.py"}',
     'SUGGERIMENTI = {"hooks/memory-comando.py"}'),
    ("GP03", CLI, '    if quale == "blocca" and not parole:', "    if False:"),
    ("GP03", HOOK, '        uscita["permissionDecision"] = "deny"\n', ""),
    ("GP04", HOOK, '.replace("\\\\", "/")', ""),
    ("GP04", HOOK, '    return not (g.get("salvo") and re.search(g["salvo"], testo, modo))', "    return True"),
    ("GP04", HOOK, 'for k in ("content", "new_string", "new_source")]', 'for k in ("content", "new_string", "old_string")]'),
    ("GP05", CLI, '        if quale == "blocca" and g.get("dove") == "prompt":', "        if False:"),
    ("GP06", "hooks/continua.py", '    if dati.get("stop_hook_active"):\n        return False\n    import guardia_persona',
     "    import guardia_persona"),
    ("GP06", "hooks/continua.py", " or guardie_persona(dati)\n", "\n"),
    ("GP07", HOOK, "    return [g for g in voci if valida(g)] if isinstance(voci, list) else []", "    return voci"),
    ("GP08", HOOK, "return {} if COMANDO_SUO.match(comando) else", "return {} if False else"),
    ("GP08", HOOK, r"guardia\b[^;&|`$\n]*$", r"guardia\b.*$"),
    ("GP09", HOOK, '"azione": g["azione"], "sid"', '"azione": g["azione"], "testo": "rosa", "sid"'),
    ("GP10", RIP, '        prima = [c["sigla"] for c in membri if c["quando"] <= dal]', "        prima = []"),
    ("GP10", RIP, 'or any(x.get("risposta") == "no" for x in ritorni(r))', "or False"),
    ("GP10", RIP, "            voci = dopo_il_si\n", "            voci = []\n"),
]


def prova(repo: Path, solo: "str | None" = None) -> list:
    rossi = []
    for codice, caso in CASI.items():
        if solo and codice != solo:
            continue
        tmp = tempfile.mkdtemp(prefix="arturo-gp-")
        try:
            caso(Lab(repo, Path(tmp)))
        except Exception as e:  # noqa: BLE001 - un caso che getta è rosso, col suo motivo
            rossi.append(f"{codice} {type(e).__name__}: {str(e)[:300]}")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return rossi


def avvelena(repo: Path) -> int:
    inerti = []
    for caso, rel, giusto, rotto in VELENI:
        with tempfile.TemporaryDirectory(prefix="arturo-gp-veleno-") as t:
            copia = Path(t) / "repo"
            for d in ("bin", "hooks", "shared"):
                shutil.copytree(repo / d, copia / d, ignore=shutil.ignore_patterns("__pycache__"))
            testo = (copia / rel).read_text(encoding="utf-8")
            if testo.count(giusto) != 1:
                inerti.append(f"{caso}: il punto da rompere compare {testo.count(giusto)} volte: {giusto[:60]!r}")
                continue
            (copia / rel).write_text(testo.replace(giusto, rotto), encoding="utf-8")
            rossi = prova(copia, solo=caso)
        print(f"VELENO {caso} " + (f"ROSSO: {rossi[0][:120]}" if rossi else f"NON ATTACCA: {giusto[:60]!r}"))
        if not rossi:
            inerti.append(f"{caso}: la rottura non lo fa rosso: {giusto[:60]!r}")
    if inerti:
        print("veleni che non attaccano:\n" + "\n".join(inerti))
        return 1
    print(f"VELENI_ROSSI={','.join(v[0] for v in VELENI)} veleni={len(VELENI)}")
    return 0


def main() -> int:
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--avvelena", action="store_true")
    a = parser.parse_args()
    repo = Path(a.repo).resolve()
    if a.avvelena:
        return avvelena(repo)
    rossi = prova(repo)
    for r in rossi:
        print("ROSSO", r)
    print(f"guardie della persona: {len(CASI) - len(rossi)}/{len(CASI)} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
