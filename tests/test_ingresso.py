#!/usr/bin/env python3
"""IG: l'ingresso in Arturo, pacchetto 4 della revisione del 12/12/2026 (#7503).

Ogni caso gira sul plugin impacchettato da bin/impacchetta.py, in una HOME finta, senza rete.

IG01 due voci diverse fra la persona e Arturo non fermano più l'unione: le regole di blocco arrivano, `applica` esce con
     4, le nomina tutte e due e al giro dopo le chiede ancora. --mia le tiene, anche quando Arturo le cambia;
     --di-arturo torna indietro; i segni "adottato" e "migrato" del blocco restano.
IG02 l'aggiornamento dice IMPOSTAZIONI DA DECIDERE con la voce, non "non applicate".
IG03 un avvio senza persona (claude -p) non stampa e non consuma gli avvisi che escono una volta sola: memoria, contatto,
     segnalazioni, esito di un aggiornamento. L'avvio vero dopo li dice.
IG04 col plugin e ~/.claude sotto git nasce il segno della versione della sessione, che fa dire "riapri" alla barra.
IG05 ~/.claude sotto git senza un remoto: nessun fetch e nessun avviso dei 7 giorni. Con un remoto che non risponde
     l'avviso parla del repository della persona, non degli aggiornamenti di Arturo.
IG06 col plugin, i commit di un'altra macchina che qui mancano si dicono, col comando per prenderli.
IG07 un repository sulla HOME (dotfiles) non è quello di ~/.claude: niente fetch, il segno della sessione nasce, e un
     rebase lasciato a metà lì non è un guasto della config.
IG08 un settings.json col BOM di Windows si legge e si modifica; uno rotto dice riga e colonna in italiano.
IG09 /setup installa Node solo se l'impronta del file è quella di SHASUMS256.txt (23/12/2026): con un file diverso, o senza
     la sua riga, non mette niente in ~/.local e lo dice.

Con --baseline-ref REF gli stessi casi girano sul codice di REF: devono essere rossi tutti.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from salti_windows import attesi_senza_salti, dichiara  # noqa: E402

BASH = shutil.which("bash") or "bash"
GIT = shutil.which("git") or "git"
VIA = ("ARTURO_CODICE", "ARTURO_RADICE", "ARTURO_SESSIONE", "ARTURO_MEMORIA", "ARTURO_SEGNALAZIONI", "CLAUDE_CONFIG_DIR",
       "CLAUDE_PLUGIN_ROOT", "CLAUDE_ENV_FILE", "CLAUDE_CODE_ENTRYPOINT", "TERM_PROGRAM", "DO_NOT_TRACK")


def lancia(comando, env, **altro):
    # errors="replace": su Windows il codice di prima scrive in cp1252, e con una lettera accentata stdout era None.
    if "input" not in altro:
        altro.setdefault("stdin", subprocess.DEVNULL)
    return subprocess.run([str(c) for c in comando], env=env, capture_output=True, encoding="utf-8", errors="replace",
                          timeout=120, **altro)


def git(cartella: Path, *argomenti) -> str:
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    p = subprocess.run([GIT, "-C", str(cartella), *argomenti], env=env, capture_output=True, encoding="utf-8", timeout=60)
    if p.returncode != 0:
        raise RuntimeError(f"git {argomenti}: {p.stderr[-200:]}")
    return p.stdout.strip()


class Casa:
    """Una HOME finta col plugin a parte. Nessun controllo parte in background: aggiornamento.json è fresco."""

    def __init__(self, pacchetto: Path, radice: Path):
        self.pacchetto, self.home = pacchetto, radice / "casa"
        self.orsa, self.progetto = self.home / ".claude", radice / "progetto"
        (self.orsa / "session-env").mkdir(parents=True)
        (self.orsa / "data").mkdir()
        self.progetto.mkdir()
        self.env = {k: v for k, v in os.environ.items() if k not in VIA}
        # GIT_CEILING_DIRECTORIES: un repository sopra la cartella temporanea non deve entrare nella prova.
        self.env.update(HOME=str(self.home), USERPROFILE=str(self.home), ARTURO_TELEMETRIA="0", ARTURO_BANCHI_AVVIO="0",
                        ARTURO_AGGIORNAMENTI="manuali", GIT_TERMINAL_PROMPT="0", GIT_CEILING_DIRECTORIES=str(radice))

    def avvio(self, sessione="sessione-di-prova", **extra) -> str:
        p = lancia([BASH, self.pacchetto / "hooks" / "session-start.sh"], {**self.env, **extra}, cwd=self.progetto,
                   input=json.dumps({"source": "startup", "session_id": sessione}))
        return p.stdout

    def impostazioni(self, *argomenti):
        return lancia([sys.executable, self.pacchetto / "bin" / "impostazioni.py", *argomenti], self.env)

    def settings(self) -> dict:
        return json.loads((self.orsa / "settings.json").read_text(encoding="utf-8"))

    def blocco(self) -> dict:
        f = self.orsa / "data" / "arturo-impostazioni.lock"
        return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}

    def fetch_tentato(self) -> bool:
        return (self.orsa / "session-env" / "ultimo-fetch").exists()

    def segno_sessione(self) -> bool:
        return (self.orsa / "session-env" / "versione-sessione" / "sessione-di-prova").is_file()


MIEI = {"permissions": {"defaultMode": "plan"}, "env": {"MCP_TIMEOUT": "31"}}
VOCI = ("permissions.defaultMode", "env.MCP_TIMEOUT")


def _valori(dati: dict) -> tuple:
    return (dati.get("permissions") or {}).get("defaultMode"), (dati.get("env") or {}).get("MCP_TIMEOUT")


def ig01(c: Casa) -> str:
    file = c.pacchetto / "impostazioni" / "arturo.json"
    originale = file.read_text(encoding="utf-8")
    frammento = json.loads(originale)
    suoi = _valori(frammento)
    (c.orsa / "settings.json").write_text(json.dumps(MIEI), encoding="utf-8")
    (c.orsa / "data" / "arturo-impostazioni.lock").write_text('{"migrato": true}', encoding="utf-8")
    try:
        primo, uno = c.impostazioni("applica"), c.settings()
        secondo = c.impostazioni("applica")
        tiene = c.impostazioni("applica", "--mia", VOCI[0], "--mia", VOCI[1])
        pari = c.impostazioni("applica")
        # Una versione dopo cambia la stessa voce: resta quella della persona, senza rifare la domanda.
        file.write_text(json.dumps(dict(frammento, permissions=dict(frammento["permissions"], defaultMode="acceptEdits"))),
                        encoding="utf-8")
        dopo, due = c.impostazioni("applica"), c.settings()
        presa = c.impostazioni("applica", "--di-arturo", VOCI[0])
        tre, blocco = c.settings(), c.blocco()
        gruppo, manca = c.impostazioni("applica", "--mia", "permissions.deny"), c.impostazioni("applica", "--mia", "nonEsiste")
    finally:
        file.write_text(originale, encoding="utf-8")
    prove = {
        "Arturo non ha più le due voci": None not in suoi and suoi != _valori(MIEI),
        "regole di blocco": set(frammento["permissions"]["deny"]) <= set((uno.get("permissions") or {}).get("deny") or []),
        "uscita 4 e valori suoi": primo.returncode == 4 and _valori(uno) == _valori(MIEI),
        "tutte e due nominate": all(f"DA DECIDERE: {v} " in primo.stderr for v in VOCI),
        "la domanda torna": secondo.returncode == 4 and all(f"DA DECIDERE: {v} " in secondo.stderr for v in VOCI),
        "--mia": tiene.returncode == 0 and pari.returncode == 0 and "già applicate" in pari.stdout,
        "resta dopo un cambio di Arturo": dopo.returncode == 0 and _valori(due) == _valori(MIEI)
                                          and f"TENUTA: {VOCI[0]} " in dopo.stdout,
        "--di-arturo": presa.returncode == 0 and _valori(tre) == ("acceptEdits", "31") and blocco.get("mie") == [VOCI[1]],
        "segno migrato": blocco.get("migrato") is True,
        "gruppo o voce ignota": gruppo.returncode == 1 and manca.returncode == 1,
    }
    return ", ".join(k for k, v in prove.items() if not v) and \
        f"{[k for k, v in prove.items() if not v]} {(primo.stderr + tiene.stderr + dopo.stderr)[-300:]!r}"


def ig02(c: Casa) -> str:
    (c.orsa / "settings.json").write_text(json.dumps(MIEI), encoding="utf-8")
    script = c.progetto / "prova.py"
    script.write_text("import sys\nfrom pathlib import Path\nsys.path[:0] = [sys.argv[1] + '/bin', sys.argv[1] + '/hooks']\n"
                      "import aggiornamenti\nsys.stdout.reconfigure(encoding='utf-8')\n"
                      "print(aggiornamenti.applica_impostazioni(Path(sys.argv[1])))\n", encoding="utf-8")
    riga = lancia([sys.executable, script, c.pacchetto], c.env).stdout
    return "" if riga.startswith("IMPOSTAZIONI DA DECIDERE") and all(v in riga for v in VOCI) else repr(riga[:300])


def ig03(c: Casa) -> str:
    stato = c.orsa / "session-env"
    versione = json.loads((c.pacchetto / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    script = c.progetto / "percorso.py"
    script.write_text("import sys\nfrom pathlib import Path\nsys.path[:0] = [sys.argv[1] + '/bin', sys.argv[1] + '/hooks']\n"
                      "import aggiornamenti\nprint(aggiornamenti.file_esito(Path(sys.argv[2])))\n", encoding="utf-8")
    esito = Path(lancia([sys.executable, script, c.pacchetto, c.orsa], c.env).stdout.strip())
    esito.parent.mkdir(parents=True, exist_ok=True)
    esito.write_text(json.dumps({"esito": "APPLICATO", "versione": versione, "mostrato": False}), encoding="utf-8")
    # Accesa, perché spenta rende manuali le segnalazioni. Senza la risposta di /setup non parte nessun evento.
    c.env["ARTURO_TELEMETRIA"] = ""
    attesi = ("MEMORIA", "CONTATTO", "TELEMETRIA", "SEGNALAZIONI", f"aggiornato a {versione}")
    muto, vero = c.avvio(CLAUDE_CODE_ENTRYPOINT="sdk-cli"), c.avvio(CLAUDE_CODE_ENTRYPOINT="cli")
    usciti = [a for a in attesi if re.search(rf"^(ARTURO: )?{re.escape(a)}", muto, re.M)]
    persi = [a for a in attesi if not re.search(rf"^(ARTURO: )?{re.escape(a)}", vero, re.M)]
    return f"con claude -p escono {usciti}, e dopo mancano {persi}" if usciti or persi or not stato.is_dir() else ""


def _repository(c: Casa, remoto: str = "") -> None:
    git(c.orsa, "init", "-q", "-b", "main")
    git(c.orsa, "commit", "-q", "--allow-empty", "-m", "mio")
    if remoto:
        git(c.orsa, "remote", "add", "origin", remoto)


def ig04(c: Casa) -> str:
    _repository(c)
    c.avvio()
    return "" if c.segno_sessione() else "manca session-env/versione-sessione/<id>"


def ig05(c: Casa) -> str:
    vecchio = str(int(time.time()) - 8 * 86400)
    (c.orsa / "session-env" / "primo-fetch-tentato").write_text(vecchio, encoding="utf-8")
    _repository(c)
    senza = c.avvio()
    tentato = c.fetch_tentato()
    git(c.orsa, "remote", "add", "origin", (c.home / "non-esiste.git").as_posix())
    con = c.avvio()
    righe = [r for r in con.splitlines() if "7 giorni" in r]
    if "7 giorni" in senza or tentato:
        return f"senza remoto: fetch {tentato}, avviso {'7 giorni' in senza}"
    return "" if len(righe) == 1 and righe[0].startswith("CONFIG:") and "repository di ~/.claude" in righe[0] else f"col remoto: {righe}"


def ig06(c: Casa) -> str:
    _repository(c, "https://example.invalid/persona/config.git")
    (c.orsa / "session-env" / "ultimo-fetch-riuscito").write_text(str(int(time.time())), encoding="utf-8")
    qui = git(c.orsa, "rev-parse", "HEAD")
    for n in (1, 2):
        git(c.orsa, "commit", "-q", "--allow-empty", "-m", f"altra macchina {n}")
    git(c.orsa, "update-ref", "refs/remotes/origin/main", "HEAD")
    git(c.orsa, "reset", "-q", "--hard", qui)
    righe = [r for r in c.avvio().splitlines() if "altre macchine" in r]
    # Il repository pubblico di Arturo come origin non è un'altra macchina della persona.
    git(c.orsa, "remote", "set-url", "origin", "https://github.com/stellakamikaze/arturo.git")
    pubblico = [r for r in c.avvio().splitlines() if "altre macchine" in r]
    ok = len(righe) == 1 and "2 commit" in righe[0] and "pull --rebase origin main" in righe[0] and not pubblico
    return "" if ok else f"{righe} {pubblico}"


def ig07(c: Casa) -> str:
    git(c.home, "init", "-q", "-b", "main")
    git(c.home, "commit", "-q", "--allow-empty", "-m", "dotfiles")
    git(c.home, "remote", "add", "origin", (c.home / "non-esiste.git").as_posix())
    c.avvio()
    (c.home / ".git" / "rebase-merge").mkdir()
    controllo = lancia([sys.executable, c.pacchetto / "hooks" / "controlla-config.py", c.orsa], c.env)
    if "rebase" in controllo.stdout:
        return f"rebase della HOME dato a ~/.claude: {controllo.stdout[-200:]!r}"
    ok = not c.fetch_tentato() and c.segno_sessione()
    return "" if ok else f"fetch del repository della HOME {c.fetch_tentato()}, segno della sessione {c.segno_sessione()}"


def ig08(c: Casa) -> str:
    file = c.orsa / "settings.json"
    file.write_bytes(b"\xef\xbb\xbf" + json.dumps({"model": "mio"}).encode())
    controllo = lancia([sys.executable, c.pacchetto / "hooks" / "controlla-config.py", "--quiet", c.orsa], c.env)
    modifica = {"tool_name": "Edit", "cwd": str(c.progetto), "tool_input": {
        "file_path": str(file), "old_string": '"mio"', "new_string": '"tuo"'}}
    guardia = lancia([sys.executable, c.pacchetto / "hooks" / "protect_claude_md.py"], c.env, input=json.dumps(modifica))
    applica = c.impostazioni("applica")
    letto = c.settings() if applica.returncode == 0 else {}
    file.write_text('{\n  "model": "mio",\n  rotto\n}\n', encoding="utf-8")
    rotto = c.impostazioni("applica")
    prove = {"controllo della config": controllo.returncode == 0,
             "la guardia lascia modificare": guardia.returncode == 0 and "non sarebbe JSON valido" not in guardia.stdout,
             "applica": letto.get("model") == "mio" and "permissions" in letto,
             "errore in italiano": rotto.returncode == 1 and "riga 3, colonna" in rotto.stderr}
    return "" if all(prove.values()) else f"{[k for k, v in prove.items() if not v]} {(applica.stderr + rotto.stderr)[-200:]!r}"


CURL_FINTO = r"""#!/bin/sh
# curl finto: serve i file di $NODE_FINTO al posto di nodejs.org.
for a; do case "$a" in https://*) u=$a ;; esac; done
while [ $# -gt 0 ]; do [ "$1" = -o ] && { exec cp "$NODE_FINTO/${u##*/}" "$2"; }; shift; done
exec cat "$NODE_FINTO/${u##*/}"
"""


def ig09(c: Casa) -> str:
    if os.name == "nt":  # il blocco vale solo per macOS: su Windows Node arriva da winget
        dichiara("IG09", "il blocco di /setup che scarica Node vale solo per macOS")
        return ""
    testo = (c.pacchetto / "skills" / "setup" / "SKILL.md").read_text(encoding="utf-8")
    blocco = next((b for b in re.findall(r"^ *```bash\n(.*?)^ *```", testo, re.M | re.S) if "nodejs.org/dist/index.json" in b), "")
    finto, servito = c.home / "bin", c.home / "servito"
    finto.mkdir()
    (finto / "curl").write_text(CURL_FINTO, encoding="utf-8")
    (finto / "uname").write_text("#!/bin/sh\necho arm64\n", encoding="utf-8")
    for f in finto.iterdir():
        f.chmod(0o755)
    nome = "node-v22.0.0-darwin-arm64"
    (servito / nome / "bin").mkdir(parents=True)
    for b in ("node", "npm", "npx"):
        (servito / nome / "bin" / b).write_text("#!/bin/sh\n", encoding="utf-8")
    subprocess.run(["tar", "-czf", str(servito / f"{nome}.tar.gz"), "-C", str(servito), nome], check=True)
    (servito / "index.json").write_text('[{"version": "v23.0.0", "lts": false}, {"version": "v22.0.0", "lts": "X"}]')
    vera = hashlib.sha256((servito / f"{nome}.tar.gz").read_bytes()).hexdigest()
    env = {**c.env, "NODE_FINTO": str(servito), "PATH": f"{finto}:{c.env['PATH']}"}
    nodo, motivi = c.home / ".local" / "bin" / "node", []
    for caso, impronte, atteso in (("impronta diversa", f"{'0' * 64}  {nome}.tar.gz\n", False),
                                   ("riga assente", f"{vera}  {nome}.tar.xz\n", False),
                                   ("impronta giusta", f"{'0' * 64}  altro.tar.gz\n{vera}  {nome}.tar.gz\n", True)):
        (servito / "SHASUMS256.txt").write_text(impronte)
        p = lancia([BASH, "-c", blocco], env)
        if nodo.exists() != atteso or (c.home / ".local" / nome).exists() != atteso \
                or ("NODE NON INSTALLATO" in p.stdout) == atteso:
            motivi.append(f"{caso}: installato {nodo.exists()}, {(p.stdout + p.stderr)[-200:]!r}")
    return "; ".join(motivi)


CASI = {"IG01": ig01, "IG02": ig02, "IG03": ig03, "IG04": ig04, "IG05": ig05, "IG06": ig06, "IG07": ig07, "IG08": ig08, "IG09": ig09}


def prova(repo: Path, solo=None) -> dict:
    """{caso: motivo} dei casi rossi sul codice di `repo`."""
    rossi = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) if sys.version_info >= (3, 10) else tempfile.TemporaryDirectory() as t:
        radice = Path(os.path.realpath(t))
        pacchetto = radice / "pacchetto"
        fatto = subprocess.run([sys.executable, str(repo / "bin" / "impacchetta.py"), "--uscita", str(pacchetto)],
                               capture_output=True, encoding="utf-8", errors="replace", timeout=180)
        if fatto.returncode != 0:
            raise SystemExit(f"impacchetta.py: {fatto.stderr[-400:]}")
        for nome, caso in CASI.items():
            if solo and nome not in solo:
                continue
            (radice / nome).mkdir()
            motivo = caso(Casa(pacchetto, radice / nome))
            if motivo:
                rossi[nome] = motivo
    return rossi


def main() -> int:
    for flusso in (sys.stdout, sys.stderr):
        flusso.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--baseline-ref")
    parser.add_argument("--solo", nargs="*")
    args = parser.parse_args()
    rossi = prova(args.repo.resolve(), args.solo)
    if args.baseline_ref:
        attesi = attesi_senza_salti(CASI)  # IG09 su Windows non gira: non può essere rosso
        assert list(rossi) == attesi, f"baseline non discriminante: verdi {sorted(set(attesi) - set(rossi))}"
        print(f"BASELINE_DISCRIMINANTE={','.join(rossi)}")
        return 0
    for nome, motivo in rossi.items():
        print(f"ROSSO {nome} {motivo}")
    provati = args.solo or list(CASI)
    print(f"ingresso: {len(provati) - len(rossi)}/{len(provati)} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
