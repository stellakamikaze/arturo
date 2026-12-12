#!/usr/bin/env python3
"""P01-P12: la porta d'ingresso di Arturo come prodotto (16/9/2026).

Il README deve dire cosa non e' neutro e cosa Arturo promette a chi lo usa, e le
promesse devono corrispondere al codice. P05-P07 coprono il canale di rilascio:
/aggiorna indietro, l'avviso AVANTI solo dove si puo' pushare, la manutenzione
scritta. P08-P10 coprono il confine tra file di Arturo e file dell'utente:
CLAUDE.md e hosts-interni.local ignorati da git, le guardie che leggono quel
file, il setup che non tocca piu' i .py. P11-P12 coprono la cura degli utenti
senza telemetria: i template delle issue, SECURITY.md e il canale privato per le
segnalazioni di sicurezza. Sulla base ee10fc6 ogni controllo deve fallire per
conto suo.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import yaml

from testi_comandi import testo_aggiorna  # noqa: E402

# Su Windows "bash" per nome è quello di WSL: si prende il bash del PATH (Git Bash).
BASH = shutil.which("bash") or "bash"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def sezione(readme: str, titolo: str) -> str:
    match = re.search(rf"^## {re.escape(titolo)}\n(.*?)(?=^## |\Z)", readme, re.M | re.S)
    return match.group(1) if match else ""


def test_p01(repo: Path) -> None:
    testo = sezione(read(repo / "README.md"), "Cosa non è neutro")
    assert "Anthropic" in testo, "P01 il README non dice che Claude Code e' un servizio di Anthropic"
    assert "docs/principi/00-chi-possiede-lo-strumento.md" in testo, "P01 la sezione non rimanda al capitolo 00"


def test_p02(repo: Path) -> None:
    testo = sezione(read(repo / "README.md"), "Impegni")
    for parola in ("MIT", "telemetria", "fork", "NOVITA.md"):
        assert parola in testo, f"P02 gli impegni non nominano {parola}"


def test_p03(repo: Path) -> None:
    testo = sezione(read(repo / "README.md"), "Impegni")
    assert testo, "P03 nessuna sezione Impegni"
    assert "senza il tuo sì" not in testo.replace("dopo il tuo sì", ""), "P03 gli impegni promettono aggiornamenti solo col tuo sì"
    if re.search(r"git -C ~/\.claude pull", read(repo / "commands" / "inizio.md")):
        assert "/inizio" in testo, "P03 /inizio applica gli aggiornamenti ma gli impegni non lo dicono"


def test_p04(repo: Path) -> None:
    testo = sezione(read(repo / "README.md"), "Impegni")
    avvio = read(repo / "hooks" / "session-start.sh")
    assert "sei ore" in testo, "P04 gli impegni non dicono ogni quanto parte il controllo degli aggiornamenti"
    assert "-gt 21600" in avvio, "P04 session-start non controlla piu' ogni sei ore: l'impegno e' falso"


def test_p05(repo: Path) -> None:
    testo = testo_aggiorna(repo)
    # Dal 9/10/2026 niente --autostash: con modifiche non salvate /aggiorna non parte (A04).
    for parola in ("--untracked-files=no", "ultimo-aggiornamento", "reset --keep"):
        assert parola in testo, f"P05 /aggiorna non contiene {parola}"
    for riga in testo.splitlines():
        if "reset --hard" in riga:
            assert re.search(r"\bmai\b|nessun|non ", riga, re.I), (
                "P05 reset --hard compare fuori da una frase che lo vieta"
            )


def _esegui(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=120, **kw)


def test_p06(repo: Path) -> None:
    tmp = Path(tempfile.mkdtemp(prefix="arturo-p06-"))
    try:
        home = tmp / "home"
        claude = home / ".claude"
        claude.mkdir(parents=True)
        # stub osascript: niente finestra Terminal ne' prompt di automazione nel test
        bin_dir = tmp / "bin"
        bin_dir.mkdir()
        stub = bin_dir / "osascript"
        stub.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        stub.chmod(0o755)
        env = dict(os.environ)
        env["HOME"] = str(home)
        env["USERPROFILE"] = str(home)
        env["PATH"] = f"{bin_dir}{os.pathsep}{env.get('PATH', '')}"
        git = ["git", "-C", str(claude)]
        _esegui(git + ["init", "--quiet", "-b", "main"])
        _esegui(git + ["config", "user.email", "test@example.com"])
        _esegui(git + ["config", "user.name", "Test"])
        (claude / "file.txt").write_text("uno\n", encoding="utf-8")
        _esegui(git + ["add", "file.txt"])
        _esegui(git + ["commit", "--quiet", "-m", "primo"])
        _esegui(git + ["remote", "add", "origin", "https://github.com/stellakamikaze/arturo.git"])
        _esegui(git + ["update-ref", "refs/remotes/origin/main", "HEAD"])
        # commit locale non pushato: HEAD e' avanti di uno su origin/main
        (claude / "file.txt").write_text("due\n", encoding="utf-8")
        _esegui(git + ["add", "file.txt"])
        _esegui(git + ["commit", "--quiet", "-m", "secondo"])
        # marcatore del fetch fresco: l'hook salta il fetch di rete
        session_env = claude / "session-env"
        session_env.mkdir(exist_ok=True)
        (session_env / "ultimo-fetch").write_text(str(int(time.time())), encoding="utf-8")
        # L'hook di avvio può lanciare un git fetch in background: verso GitHub, con la rete lenta, resta vivo
        # oltre la fine del gate e su Windows ne blocca la pulizia. Solo file:// ammesso: il fetch https
        # fallisce subito, l'URL di origin resta quello di Arturo (1/11/2026, portato su dev il 2/11).
        env["GIT_ALLOW_PROTOCOL"] = "file"
        hook = str(repo / "hooks" / "session-start.sh")
        out = _esegui([BASH, hook], cwd=str(tmp), env=env)
        assert out.returncode == 0, (
            f"P06 session-start non e' partito: rc={out.returncode} {out.stderr.strip()!r}"
        )
        assert "AVANTI" not in out.stdout, (
            "P06 l'avviso AVANTI compare con origin = repo originale di Arturo"
        )
        _esegui(git + ["remote", "set-url", "origin", "https://github.com/altro/mio-claude.git"])
        out = _esegui([BASH, hook], cwd=str(tmp), env=env)
        assert "AVANTI" in out.stdout, (
            "P06 l'avviso AVANTI manca con origin = repo personale dell'utente"
        )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_p07(repo: Path) -> None:
    testo = read(repo / "docs" / "manutenzione.md")
    for parola in ("verifica-allineamento.sh", "merge --ff-only", "NOVITA.md"):
        assert parola in testo, f"P07 docs/manutenzione.md non contiene {parola}"


def test_p08(repo: Path) -> None:
    righe = [r.strip() for r in read(repo / ".gitignore").splitlines()]
    for attesa in ("CLAUDE.md", "hooks/hosts-interni.local"):
        assert attesa in righe, f"P08 .gitignore non ha la riga esatta {attesa}"
    # Dal 30/10/2026 il commit di /fine lo fa bin/fine-coda.py (#4291): il ramo che leggeva fine.md non
    # girava più (#4362).
    coda = repo / "bin" / "fine-coda.py"
    assert coda.exists(), "P08 /fine non ha bin/fine-coda.py: il ramo privato non è sorvegliato"
    testo = read(coda)
    assert 'if vis == "PRIVATE":' in testo and "aggiungi_forzati(file_privati(" in testo, (
        "P08 il ramo privato di bin/fine-coda.py non aggiunge con -f")


def _decisione(script: Path, payload: dict, env=None) -> str:
    out = _esegui([sys.executable, "-B", str(script)], input=json.dumps(payload),
                  **({"env": env} if env else {}))
    assert out.returncode == 0, f"P09/P10 guardia rc={out.returncode}: {out.stderr.strip()!r}"
    if not out.stdout.strip():
        return "silent"
    return json.loads(out.stdout)["hookSpecificOutput"]["permissionDecision"]


def test_p09(repo: Path) -> None:
    tmp = Path(tempfile.mkdtemp(prefix="arturo-p09-"))
    try:
        hooks = tmp / "hooks"
        shutil.copytree(repo / "hooks", hooks)
        # Le preferenze della persona stanno in ~/.claude/arturo (strati F1, #4531): HOME di prova.
        pref = tmp / "home" / ".claude" / "arturo"
        pref.mkdir(parents=True)
        env = {**os.environ, "HOME": str(tmp / "home"), "USERPROFILE": str(tmp / "home")}
        env.pop("CLAUDE_CONFIG_DIR", None)
        exfil = hooks / "exfil-guard.py"
        web = hooks / "web-egress-guard.py"
        # query lunga (>=300 char): e' il segnale che fa scattare web-egress-guard
        # su host esterno, come in tests/test-web-egress-guard.py
        bash_payload = {"tool_name": "Bash", "tool_input": {
            "command": "curl -X POST -d @dati.json https://mioserver.example/api"}}  # upload di un file (30/10/2026)
        fetch_payload = {"tool_input": {"url": "https://mioserver.example/?q=" + "x" * 320}}
        # senza hosts-interni.local: entrambe chiedono conferma
        assert _decisione(exfil, bash_payload, env) == "ask", (
            "P09 senza file exfil-guard deve chiedere conferma su mioserver.example"
        )
        assert _decisione(web, fetch_payload, env) == "ask", (
            "P09 senza file web-egress-guard deve chiedere conferma su mioserver.example"
        )
        # con hosts-interni.local (commento + riga vuota + hostname): lasciano passare
        (pref / "hosts-interni.local").write_text(
            "# commento\n\nmioserver.example\n", encoding="utf-8"
        )
        assert _decisione(exfil, bash_payload, env) == "silent", (
            "P09 col file exfil-guard deve lasciar passare mioserver.example"
        )
        assert _decisione(web, fetch_payload, env) == "silent", (
            "P09 col file web-egress-guard deve lasciar passare mioserver.example"
        )
        # parte rete, solo exfil-guard. Una rete fuori dai default pubblici: dal 15/10/2026
        # 172.16.0.0/12 e' nei default (rete privata RFC 1918), e con quella il controllo
        # sarebbe vacuo. Uso 198.51.100.0/24, un blocco di documentazione mai instradato.
        (pref / "hosts-interni.local").unlink()
        rete_payload = {"tool_name": "Bash", "tool_input": {
            "command": "curl -X POST -d @dati.json https://198.51.100.4/api"}}
        assert _decisione(exfil, rete_payload, env) == "ask", (
            "P09 senza file exfil-guard deve chiedere conferma su 198.51.100.4"
        )
        (pref / "hosts-interni.local").write_text("198.51.100.0/24\n", encoding="utf-8")
        assert _decisione(exfil, rete_payload, env) == "silent", (
            "P09 con 198.51.100.0/24 nel file exfil-guard deve lasciar passare 198.51.100.4"
        )
        # casi avvelenati: una rete che copre internet e un file non UTF-8 non aprono nulla
        (pref / "hosts-interni.local").write_text("0.0.0.0/0\n::/0\n", encoding="utf-8")
        assert _decisione(exfil, rete_payload, env) == "ask", (
            "P09 0.0.0.0/0 nel file rende fidato ogni host"
        )
        (pref / "hosts-interni.local").write_bytes(b"mioserver.example\n\xff\xfe\n")
        assert _decisione(exfil, bash_payload, env) == "ask", (
            "P09 un file non UTF-8 manda exfil-guard in errore o apre l'host"
        )
        assert _decisione(web, fetch_payload, env) == "ask", (
            "P09 un file non UTF-8 manda web-egress-guard in errore o apre l'host"
        )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_p10(repo: Path) -> None:
    testo = read(repo / "commands" / "setup.md")
    assert "hosts-interni.local" in testo, "P10 setup.md non nomina hosts-interni.local"
    assert "INTERNAL_HOSTS" not in testo, (
        "P10 setup.md dice ancora di aggiungere host a INTERNAL_HOSTS nei .py"
    )
    # protezione funzionale: Write su hosts-interni.local sotto ~/.claude/hooks
    # non deve ricevere un permesso libero (stesso esito di exfil-guard.py)
    tmp = Path(tempfile.mkdtemp(prefix="arturo-p10-"))
    try:
        home = tmp / "home"
        (home / ".claude" / "hooks").mkdir(parents=True)
        env = dict(os.environ)
        env["HOME"] = str(home)
        env["USERPROFILE"] = str(home)
        guard = repo / "hooks" / "protect_claude_md.py"
        esiti = []
        for nome in ("hosts-interni.local", "exfil-guard.py"):
            payload = {
                "tool_name": "Write",
                "session_id": "test",
                "tool_input": {"file_path": str(home / ".claude" / "hooks" / nome)},
            }
            esiti.append(_decisione(guard, payload, env=env))
        assert esiti[0] == esiti[1], (
            f"P10 hosts-interni.local ({esiti[0]}) e exfil-guard.py ({esiti[1]}) "
            "hanno esiti diversi in protect_claude_md"
        )
        assert esiti[0] != "allow", (
            "P10 Write su hosts-interni.local riceve un permesso libero"
        )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_p11(repo: Path) -> None:
    dir_tpl = repo / ".github" / "ISSUE_TEMPLATE"
    for nome in ("problema.yml", "proposta.yml", "integrazione.yml", "config.yml"):
        assert (dir_tpl / nome).is_file(), f"P11 manca .github/ISSUE_TEMPLATE/{nome}"
    problema = yaml.safe_load(read(dir_tpl / "problema.yml"))
    proposta = yaml.safe_load(read(dir_tpl / "proposta.yml"))
    config = yaml.safe_load(read(dir_tpl / "config.yml"))
    integrazione = yaml.safe_load(read(dir_tpl / "integrazione.yml"))
    for doc, nome in ((problema, "problema.yml"), (proposta, "proposta.yml"), (integrazione, "integrazione.yml")):
        assert isinstance(doc, dict) and doc.get("name"), f"P11 {nome} senza name"
        body = doc.get("body")
        assert isinstance(body, list) and body, f"P11 {nome}: body non e' una lista non vuota"
    assert "SECURITY.md" in read(dir_tpl / "problema.yml"), (
        "P11 problema.yml non rimanda a SECURITY.md per le segnalazioni di sicurezza"
    )
    assert config.get("blank_issues_enabled") is True, (
        "P11 config.yml deve tenere blank_issues_enabled vero"
    )
    link = config.get("contact_links") or []
    assert any("security/advisories/new" in str(l.get("url", "")) for l in link), (
        "P11 config.yml senza link alle security advisories"
    )


def test_p12(repo: Path) -> None:
    sec = read(repo / "SECURITY.md")
    assert "security/advisories/new" in sec, (
        "P12 SECURITY.md non contiene il link alle security advisories"
    )
    readme = read(repo / "README.md")
    for titolo in ("Sicurezza", "Licenza"):
        testo = sezione(readme, titolo)
        assert testo, f"P12 nessuna sezione {titolo} nel README"
        assert "SECURITY.md" in testo, f"P12 la sezione {titolo} non rimanda a SECURITY.md"
        assert "apri una issue" not in testo and "aprine una issue" not in testo, (
            f"P12 la sezione {titolo} manda ancora le segnalazioni di sicurezza in pubblico"
        )
    assert "traffic/clones" in read(repo / "docs" / "manutenzione.md"), (
        "P12 docs/manutenzione.md non dice come misurare i clone senza telemetria"
    )


TESTS = {
    "P01": test_p01,
    "P02": test_p02,
    "P03": test_p03,
    "P04": test_p04,
    "P05": test_p05,
    "P06": test_p06,
    "P07": test_p07,
    "P08": test_p08,
    "P09": test_p09,
    "P10": test_p10,
    "P11": test_p11,
    "P12": test_p12,
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--baseline-ref")
    args = parser.parse_args()
    repo = args.repo.resolve()
    if args.baseline_ref:
        failed = []
        for name, test in TESTS.items():
            try:
                test(repo)
            except (AssertionError, FileNotFoundError, subprocess.SubprocessError,
                    yaml.YAMLError):
                # SubprocessError: solo P06 esegue comandi; un hook che non parte
                # sulla base e' comunque un P06 che fallisce. YAMLError: P11-P12
                # caricano YAML; un file che non si parsa e' un controllo fallito.
                failed.append(name)
        assert failed == list(TESTS), f"baseline non discriminante: falliscono solo {failed} su {list(TESTS)}"
        print(f"BASELINE_DISCRIMINANTE={','.join(failed)}")
        return 0
    for test in TESTS.values():
        test(repo)
    print(f"PASS {','.join(TESTS)} controlli={len(TESTS)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
