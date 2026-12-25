#!/usr/bin/env python3
"""PF01-PF15: il profilo lega una config a un committente e ferma le letture verso le altre (11/12/2026, #7123).

Ogni caso ha una HOME finta con la config personale (~/.claude) e quella dell'azienda (~/.claude-azienda, in
CLAUDE_CONFIG_DIR). Il profilo dell'azienda vieta ~/.claude e ~/Privato.

PF01 senza profilo.json: Read, Bash e un messaggio passano (invariante).
PF02 Read e cat di un file dell'altra config: due no. Il file dell'azienda e un progetto neutro si leggono.
PF03 cat scritto in altri modi: $HOME, variabile, cd, jolly, codice Python, redirezione, $( ). Tutti no.
PF04 testo che cita il percorso: un messaggio di commit, un heredoc verso un file, un nome che comincia uguale
     (~/.claude-azienda, ~/Privatoaltro). Niente.
PF05 la cartella personale aperta col profilo dell'azienda: no a ogni strumento.
PF06 un link dentro un progetto che porta all'altra config: no. Con collegamenti-ammessi.txt: sì.
PF07 ricerca ricorsiva nella home (rg, grep -r, Grep): chiede. Senza ricorsione niente.
PF08 l'altra config con un profilo di un altro committente è vietata da sola, con le sue cartelle. Stesso
     committente: niente.
PF09 il percorso più preciso vince: una cartella dell'azienda dentro una radice vietata si legge.
     Anche con un jolly: ~/.claude/hooks/*.py con ~/.claude/hooks in collegamenti-ammessi.txt.
PF10 profilo.json rotto: chiede. Il transcript dice la config anche se CLAUDE_CONFIG_DIR manca.
PF11 avvio e rigido: account diverso dà la riga PROFILO e il messaggio si ferma (uscita 2). Account giusto: niente.
PF12 arturo profili lega scrive il profilo con l'organizzazione del login, e non ne riscrive uno che c'è.
PF13 hub.py chiama profilo.py su Read, Bash e sul messaggio: il no arriva in fondo.
PF14 (13/12/2026, #7523) sul Mac una cartella vietata con un accento: la forma NFC e la NFD dello stesso file hanno lo
     stesso divieto. Altrove il confronto resta quello del disco, e il caso si salta.
PF15 (25/12/2026, #5710) i testi arrivati col fascicolo di un'altra persona, anche senza profilo.json: Read, Grep e cat
     chiedono; la scheda, le note della persona, `arturo fascicolo` e un'altra cartella "fascicoli" no. Col profilo, un
     percorso vietato nello stesso comando resta un no.

PF06 prova anche che profilo.json, collegamenti-ammessi.txt e parti.json non cambiano senza una domanda (#7523).

--avvelena toglie una regola per volta da una copia di hooks/: il caso che la prova deve diventare rosso.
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
from salti_windows import SaltoWindows, dichiara, link  # noqa: E402


class Scena:
    def __init__(self, radice: Path, repo: Path) -> None:
        self.repo = repo
        self.home = radice.resolve() / "casa"
        self.personale = self.home / ".claude"
        self.azienda = self.home / ".claude-azienda"
        self.privato = self.home / "Privato"
        self.progetto = self.home / "progetto"
        for config in (self.personale, self.azienda):
            (config / "projects").mkdir(parents=True)
            (config / "arturo").mkdir()
            (config / "CLAUDE.md").write_text("# istruzioni\n", encoding="utf-8")
            (config / "settings.json").write_text("{}\n", encoding="utf-8")
        for c in (self.privato, self.progetto, self.home / "Privatoaltro"):
            c.mkdir()
            (c / "nota.md").write_text("uno\n", encoding="utf-8")
        self.profilo({"committente": "Azienda", "radici_vietate": ["~/.claude", "~/Privato"]})

    def profilo(self, dati, config: Path = None) -> None:
        f = (config or self.azienda) / "arturo" / "profilo.json"
        f.write_text(dati if isinstance(dati, str) else json.dumps(dati), encoding="utf-8")

    def login(self, uuid: str) -> None:
        (self.azienda / ".claude.json").write_text(json.dumps(
            {"oauthAccount": {"organizationUuid": uuid, "organizationName": "Org " + uuid}}), encoding="utf-8")

    def lancia(self, script: str, *args: str, dati: dict = None, config="azienda", cwd: Path = None):
        env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CONFIG_DIR", "CLAUDE_JOB_DIR")}
        env.update(HOME=str(self.home), USERPROFILE=str(self.home), PYTHONIOENCODING="utf-8", ARTURO_TELEMETRIA="0")
        if config:
            env["CLAUDE_CONFIG_DIR"] = str(self.azienda)
        return subprocess.run([sys.executable, "-B", str(self.repo / script), *args],
                              input=json.dumps(dati or {}), capture_output=True, text=True, encoding="utf-8",
                              env=env, cwd=str(cwd or self.progetto), timeout=60)

    def chiedi(self, strumento: str, cwd: Path = None, via: str = "hooks/profilo.py", args=(), config="azienda",
               transcript: str = "", **ti) -> str:
        dati = {"hook_event_name": "PreToolUse", "tool_name": strumento, "tool_input": ti, "session_id": "s1",
                "cwd": str(cwd or self.progetto)}
        if transcript:
            dati["transcript_path"] = transcript
        r = self.lancia(via, *args, dati=dati, config=config)
        assert r.returncode == 0 and "Traceback" not in r.stderr, f"{strumento} {ti}: {r.returncode} {r.stderr[-400:]}"
        if r.stdout.count('"permissionDecision":') > 1:  # due risposte insieme: Claude Code non ne legge nessuna
            return "doppia"
        return "deny" if '"deny"' in r.stdout else "ask" if '"ask"' in r.stdout else "niente"

    def bash(self, comando: str, cwd: Path = None) -> str:
        return self.chiedi("Bash", cwd, command=comando)

    def messaggio(self):
        return self.lancia("hooks/profilo.py", dati={"hook_event_name": "UserPromptSubmit", "prompt": "ciao",
                                                     "cwd": str(self.progetto)})


def vuole(codice: str, casi) -> None:
    male = [f"{cosa}: atteso {atteso}, ottenuto {avuto}" for cosa, atteso, avuto in casi if atteso != avuto]
    assert not male, f"{codice} " + " · ".join(male)


def pf01(s: Scena) -> None:
    (s.azienda / "arturo" / "profilo.json").unlink()
    vuole("PF01", [("Read", "niente", s.chiedi("Read", file_path=str(s.personale / "CLAUDE.md"))),
                   ("cat", "niente", s.bash("cat ~/.claude/CLAUDE.md"))])
    assert s.messaggio().returncode == 0, "PF01 messaggio fermato senza profilo"


def pf02(s: Scena) -> None:
    f = (s.personale / "CLAUDE.md").as_posix()
    vuole("PF02", [("Read", "deny", s.chiedi("Read", file_path=f)), ("cat", "deny", s.bash(f"cat {f}")),
                   ("Edit", "deny", s.chiedi("Edit", file_path=f)),
                   ("Grep", "deny", s.chiedi("Grep", pattern="x", path=str(s.personale))),
                   ("il suo CLAUDE.md", "niente", s.chiedi("Read", file_path=str(s.azienda / "CLAUDE.md"))),
                   ("cat del suo", "niente", s.bash("cat ~/.claude-azienda/CLAUDE.md")),
                   ("progetto", "niente", s.bash("cat nota.md"))])


def pf03(s: Scena) -> None:
    casa = s.home.as_posix()
    comandi = ["cat $HOME/.claude/CLAUDE.md", 'cat "$HOME"/.claude/CLAUDE.md', f"X={casa}/Priv; cat ${{X}}ato/nota.md",
               "cd ../Privato && cat nota.md", "cat ~/Priv*/nota.md", "cat ../Privato/nota.md",
               f"python3 -c \"print(open('{casa}/Privato/nota.md').read())\"",
               f"python3 - <<'EOF'\nprint(open('{casa}/Privato/nota.md').read())\nEOF",
               "wc -l <../Privato/nota.md", 'echo "$(cat ~/Privato/nota.md)"', "cat ~/.claude.json",
               "sh -c 'cat ../Privato/nota.md'", "git -C ../Privato log"]
    vuole("PF03", [(c, "deny", s.bash(c)) for c in comandi])


def pf04(s: Scena) -> None:
    comandi = ['git commit -m "letto ~/.claude/CLAUDE.md"', "cat > nota.md <<'EOF'\nvedi ~/Privato/nota.md\nEOF",
               "cat ~/.claude-azienda/settings.json", "cat ~/Privatoaltro/nota.md", "curl https://x.it/Privato"]
    vuole("PF04", [(c, "niente", s.bash(c)) for c in comandi])


def pf05(s: Scena) -> None:
    vuole("PF05", [("ls", "deny", s.bash("ls", s.privato)),
                   ("Read", "deny", s.chiedi("Read", s.privato, file_path=str(s.progetto / "nota.md")))])


def pf06(s: Scena) -> None:
    link(s.progetto / "porta.md", s.privato / "nota.md")
    vuole("PF06", [("Read", "deny", s.chiedi("Read", file_path=str(s.progetto / "porta.md"))),
                   ("cat", "deny", s.bash("cat porta.md"))])
    (s.azienda / "arturo" / "collegamenti-ammessi.txt").write_text("~/Privato/nota.md\n", encoding="utf-8")
    vuole("PF06 ammesso", [("Read", "niente", s.chiedi("Read", file_path=str(s.progetto / "porta.md"))),
                           ("cat", "niente", s.bash("cat porta.md"))])
    # Chi scrive l'eccezione toglie il divieto: né Write né la shell passano in silenzio.
    for nome in ("profilo.json", "collegamenti-ammessi.txt", "parti.json"):
        f = s.azienda / "arturo" / nome
        avuti = (s.chiedi("Write", via="hooks/protect_claude_md.py", file_path=str(f), content="x"),
                 s.chiedi("Bash", via="hooks/hub.py", args=("pre",), command=f"echo x >> {f.as_posix()}"))
        assert "niente" not in avuti, f"PF06 {nome} cambia senza domanda: Write {avuti[0]}, shell {avuti[1]}"


def pf07(s: Scena) -> None:
    vuole("PF07", [("rg", "ask", s.bash("rg uno ~")), ("grep -r", "ask", s.bash("grep -rn uno ..")),
                   ("rg qui", "ask", s.bash("rg uno", s.home)), ("Grep", "ask", s.chiedi("Grep", s.home, pattern="x")),
                   ("rg nel progetto", "niente", s.bash("rg uno")), ("ls", "niente", s.bash("ls ~"))])


def pf08(s: Scena) -> None:
    s.profilo({"committente": "Azienda"})
    f = str(s.privato / "nota.md")
    vuole("PF08 niente divieti", [("Read", "niente", s.chiedi("Read", file_path=f))])
    s.profilo({"committente": "Io", "cartelle": ["~/Privato"]}, s.personale)
    vuole("PF08", [("cartella", "deny", s.chiedi("Read", file_path=f)),
                   ("config", "deny", s.bash("cat ~/.claude/CLAUDE.md"))])
    s.profilo({"committente": "Azienda", "cartelle": ["~/Privato"]}, s.personale)
    vuole("PF08 stesso committente", [("Read", "niente", s.chiedi("Read", file_path=f))])


def pf09(s: Scena) -> None:
    (s.privato / "lavoro").mkdir()
    s.profilo({"committente": "Azienda", "radici_vietate": ["~/Privato"], "cartelle": ["~/Privato/lavoro"]})
    vuole("PF09", [("dentro", "niente", s.bash("cat ~/Privato/lavoro/a.md")), ("fuori", "deny", s.bash("cat ~/Privato/a.md")),
                   ("jolly dentro", "niente", s.bash("cat ~/Privato/lavoro/*.md")),
                   ("jolly fuori", "deny", s.bash("cat ~/Priv*/lavoro/a.md"))])
    s.profilo({"committente": "Azienda", "radici_vietate": ["~/.claude"]})
    (s.azienda / "arturo" / "collegamenti-ammessi.txt").write_text("~/.claude/hooks\n", encoding="utf-8")
    vuole("PF09 ammesso", [("ls jolly", "niente", s.bash("ls ~/.claude/hooks/*.py")),
                           ("Read jolly", "niente", s.chiedi("Read", file_path=str(s.personale / "hooks" / "*.py"))),
                           ("fuori", "deny", s.bash("ls ~/.cl*/x"))])


def pf10(s: Scena) -> None:
    f = str(s.personale / "CLAUDE.md")
    t = str(s.azienda / "projects" / "x" / "s1.jsonl")
    vuole("PF10", [("transcript", "deny", s.chiedi("Read", file_path=f, config="", transcript=t)),
                   ("senza", "niente", s.chiedi("Read", file_path=f, config=""))])
    for rotto in ("{rotto", "[]", '{"radici_vietate": "x"}'):
        s.profilo(rotto)
        vuole("PF10", [(rotto, "ask", s.chiedi("Read", file_path=str(s.progetto / "nota.md")))])
    r = s.lancia("bin/profili.py", "riga")
    assert r.returncode == 0 and "PROFILO:" in r.stdout, f"PF10 avvio col profilo rotto: {r.stdout!r} {r.stderr[-300:]}"


def pf11(s: Scena) -> None:
    base = {"committente": "Azienda", "organizzazione": "aaa", "radici_vietate": ["~/Privato"]}
    s.profilo(base)
    s.login("bbb")
    r = s.lancia("bin/profili.py", "riga")
    assert "PROFILO:" in r.stdout and "Org bbb" in r.stdout, f"PF11 account diverso: {r.stdout!r} {r.stderr[-300:]}"
    assert s.messaggio().returncode == 0, "PF11 il messaggio si ferma senza rigido"
    s.profilo({**base, "rigido": True})
    m = s.messaggio()
    assert m.returncode == 2 and "Azienda" in m.stderr, f"PF11 rigido: {m.returncode} {m.stderr!r}"
    s.login("aaa")
    assert s.messaggio().returncode == 0, "PF11 account giusto fermato"
    r = s.lancia("bin/profili.py", "riga")
    assert not r.stdout.strip(), f"PF11 account giusto: {r.stdout!r}"
    r = s.lancia("bin/profili.py", "riga", cwd=s.privato)
    assert "PROFILO:" in r.stdout, f"PF11 cartella vietata: {r.stdout!r}"


def pf12(s: Scena) -> None:
    f = s.azienda / "arturo" / "profilo.json"
    prima = f.read_text(encoding="utf-8")
    s.login("ccc")
    r = s.lancia("bin/profili.py", "lega", "--committente", "Altro")
    assert r.returncode == 1 and f.read_text(encoding="utf-8") == prima, f"PF12 riscrive il profilo: {r.returncode}"
    f.unlink()
    for args in ((), ("--committente",), ("--boh", "x"), ("--cartella", "x")):
        assert s.lancia("bin/profili.py", "lega", *args).returncode == 2, f"PF12 {args} deve uscire 2"
    r = s.lancia("bin/profili.py", "lega", "--committente", "Nuovo", "--vieta", str(s.privato), "--rigido")
    d = json.loads(f.read_text(encoding="utf-8"))
    assert r.returncode == 0 and d["organizzazione"] == "ccc" and d["rigido"] is True, f"PF12 {r.stderr!r} {d}"
    vuole("PF12", [("Read", "deny", s.chiedi("Read", file_path=str(s.privato / "nota.md")))])
    r = s.lancia("bin/profili.py", "mostra")
    assert r.returncode == 0 and "Nuovo (rigido)" in r.stdout, f"PF12 mostra: {r.returncode} {r.stdout!r}"


def pf13(s: Scena) -> None:
    hub = {"via": "hooks/hub.py", "args": ("pre",)}
    vuole("PF13", [("Read", "deny", s.chiedi("Read", file_path=str(s.privato / "nota.md"), **hub)),
                   ("cat", "deny", s.chiedi("Bash", command="cat ~/Privato/nota.md", **hub)),
                   ("progetto", "niente", s.chiedi("Read", file_path=str(s.progetto / "nota.md"), **hub))])
    s.profilo({"committente": "Azienda", "organizzazione": "aaa", "rigido": True})
    s.login("bbb")
    r = s.lancia("hooks/hub.py", "prompt", dati={"hook_event_name": "UserPromptSubmit", "prompt": "ciao",
                                                 "session_id": "s1", "cwd": str(s.progetto)})
    assert r.returncode == 2 and "Sessione ferma" in r.stderr, f"PF13 prompt: {r.returncode} {r.stderr!r}"


def pf14(s: Scena) -> None:
    if sys.platform != "darwin":
        raise SaltoWindows("le due forme degli accenti sono lo stesso file solo sul Mac")
    import unicodedata
    nfc, nfd = (unicodedata.normalize(f, "Città privata") for f in ("NFC", "NFD"))
    (s.home / nfc).mkdir()
    (s.home / nfc / "nota.md").write_text("uno\n", encoding="utf-8")
    assert os.path.samefile(str(s.home / nfc / "nota.md"), str(s.home / nfd / "nota.md")), "PF14 il disco li distingue"
    for nel_profilo in (nfc, nfd):
        s.profilo({"committente": "Azienda", "radici_vietate": [f"~/{nel_profilo}"]})
        vuole("PF14", [(f"{cosa} {forma}", "deny", avuto) for forma, nome in (("NFC", nfc), ("NFD", nfd))
                       for cosa, avuto in (("Read", s.chiedi("Read", file_path=str(s.home / nome / "nota.md"))),
                                           ("cat", s.bash(f'cat "$HOME/{nome}/nota.md"')))])


def pf15(s: Scena) -> None:
    dati = s.azienda / "data"
    arrivati, note = dati / "fascicoli" / "mostra-2026-12-01", dati / "memory" / "importati" / "mostra"
    for c in (arrivati, note, dati / "memory" / "reference", s.progetto / "fascicoli"):
        c.mkdir(parents=True)
    for f in (arrivati / "materiali.md", arrivati / "scheda.md", note / "costi.md", note / "scheda-importata.md",
              dati / "memory" / "reference" / "mia.md", s.progetto / "fascicoli" / "mio.md"):
        f.write_text("uno\n", encoding="utf-8")
    letto = lambda f: s.chiedi("Read", file_path=str(f))  # noqa: E731
    casi = [("materiali", "ask", letto(arrivati / "materiali.md")), ("nota importata", "ask", letto(note / "costi.md")),
            ("cat", "ask", s.bash(f"cat {(note / 'costi.md').as_posix()}")), ("Grep", "ask", s.chiedi("Grep", pattern="x", path=str(arrivati))),
            ("scheda", "niente", letto(arrivati / "scheda.md")), ("scheda importata", "niente", letto(note / "scheda-importata.md")),
            ("nota mia", "niente", letto(dati / "memory" / "reference" / "mia.md")),
            ("cartella mia", "niente", s.bash("cat fascicoli/mio.md")),
            ("importa", "niente", s.bash("python3 ~/.claude-azienda/bin/arturo fascicolo importa ./fascicoli/mostra"))]
    vuole("PF15", casi + [("vietato e fascicolo", "deny", s.bash(f"cat ~/Privato/nota.md {(note / 'costi.md').as_posix()}"))])
    (s.azienda / "arturo" / "profilo.json").unlink()
    vuole("PF15", [("senza profilo", "ask", letto(arrivati / "materiali.md")),
                   ("senza profilo, la scheda", "niente", letto(arrivati / "scheda.md"))])


TESTS = {f"PF{n:02d}": globals()[f"pf{n:02d}"] for n in range(1, 16)}

# (caso che deve diventare rosso, file, testo, veleno)
VELENI = [
    ("PF15", "hooks/profilo.py", "            if any(dentro(forma, b)", "            if any(False"),
    ("PF15", "hooks/profilo.py", ' and not re.search(r"(?:^|[/\\\\])scheda(?:-importata)?\\.md$", forma)', ""),
    ("PF15", "hooks/profilo.py", "        if esito or DECISO:", "        if esito:"),
    ("PF02", "hooks/profilo.py", "        no = regole.vietato(percorso, cwd)\n", "        no = None\n"),
    ("PF03", "hooks/profilo.py", "                no = regole.vietato(w, b)\n", "                no = None\n"),
    ("PF04", "hooks/profilo.py", "    testo = fc._togli_heredoc(comando, lambda h: h.dati())\n", "    testo = comando\n"),
    ("PF05", "hooks/profilo.py", "    if qui:\n        return (\"deny\",) + qui\n", ""),
    ("PF06", "hooks/profilo.py", "        fuori.append(os.path.realpath(scritto))\n", "        pass\n"),
    ("PF06", "hooks/protect_claude_md.py", "'arturo/profilo.json', 'arturo/collegamenti-ammessi.txt',", "'arturo/profilo.json',"),
    ("PF06", "hooks/block-dangerous.py", '    ("config", "file-claude", "arturo/parti.json", "~/.claude/arturo/parti.json", False),\n', ""),
    ("PF07", "hooks/profilo.py", "                if v != q and dentro(v, q):", "                if False:"),
    ("PF08", "hooks/profilo.py", "        for altra, d in self._altre():", "        for altra, d in []:"),
    ("PF09", "hooks/profilo.py", "if dentro(q, a)), default=0)\n", "if False), default=0)\n"),
    ("PF09", "hooks/profilo.py", "            if len(v) < permessa:\n", "            if False:\n"),
    ("PF10", "hooks/profilo.py", "        _decidi(\"ask\", f\"Il profilo", "        _decidi(\"allow\", f\"Il profilo"),
    ("PF11", "hooks/profilo.py", "        elif a[\"uuid\"] != atteso:", "        elif False:"),
    ("PF12", "bin/profili.py", "    if os.path.lexists(str(f)):", "    if False:"),
    ("PF13", "hooks/hub.py", "        (EDIT + \"|Read|Grep|Bash|Monitor\", None, \"hooks/profilo.py\", [], 5, None),\n", ""),
] + ([("PF14", "hooks/profilo.py", 'unicodedata.normalize("NFC", p.casefold())', "p.casefold()")]
     if sys.platform == "darwin" else [])


def prova(repo: Path, solo=None) -> list:
    rossi = []
    for codice, test in TESTS.items():
        if solo and codice != solo:
            continue
        radice = Path(tempfile.mkdtemp(prefix="banco-profilo."))
        try:
            test(Scena(radice, repo))
        except SaltoWindows as e:
            dichiara(codice, e)
            if solo:
                rossi.append(f"{codice} SALTATO")
        except AssertionError as e:
            rossi.append(str(e))
        finally:
            shutil.rmtree(radice, ignore_errors=True)
    return rossi


def avvelena(repo: Path) -> int:
    for codice, file, testo, veleno in VELENI:
        finta = Path(tempfile.mkdtemp(prefix="veleno-profilo."))
        try:
            for c in ("hooks", "bin"):
                shutil.copytree(repo / c, finta / c)
            f = finta / file
            t = f.read_text(encoding="utf-8")
            assert t.count(testo) == 1, f"veleno di {codice} non applicato: {file} è cambiato"
            f.write_text(t.replace(testo, veleno), encoding="utf-8")
            rossi = prova(finta, codice)
        finally:
            shutil.rmtree(finta, ignore_errors=True)
        assert any(r.startswith(codice) for r in rossi), f"il veleno non attacca {codice}: {rossi}"
        print(f"VELENO {codice} ROSSO")
    return 0


def main() -> int:
    for flusso in (sys.stdout, sys.stderr):
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--avvelena", action="store_true")
    a = parser.parse_args()
    repo = a.repo.resolve()
    if a.avvelena:
        return avvelena(repo)
    rossi = prova(repo)
    for r in rossi:
        print("ROSSO", r)
    print(f"profilo: {len(TESTS) - len(rossi)}/{len(TESTS)} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    raise SystemExit(main())
