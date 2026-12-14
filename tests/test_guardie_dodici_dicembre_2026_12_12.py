#!/usr/bin/env python3
"""GD: le guardie del pacchetto 3 della revisione del 12/12/2026 (#7503).

Ogni caso manda a `hub.py pre` il JSON del PreToolUse in una casa finta e legge la decisione: nessun comando viene
eseguito. La casa sta fuori da ogni percorso con `.claude` (vedi tests/test_aggiramenti_2026_11_21.py, da cui vengono
la casa e i suoi repository). Una conferma di guardia rotta non conta come conferma: il caso è rosso.

Per ogni regola ci sono le forme che devono fermarsi ("ferma") e quelle vicine che devono restare mute ("silent"):
GD1 Read e Grep sui segreti di ogni progetto, GD2 mv, cp e `>` che coprono un file, GD4 rm di molti file, GD5 la
cancellazione nel cloud e dai programmi di npm, GD6 i settings di un progetto, GD7 il filtro di jq e yq.
Dalla revisione del 13/12 (#7523): GD9 cp -R e cp verso un link, GD10 un comando che legge e riscrive lo stesso
file, GD11 git che scarta le modifiche senza `--` o con switch, GD12 Python che cancella in un ciclo, GD13 `.exe`.
GD8 legge settings.json. La guardia rotta (punto 3 del progetto) sta in tests/test_hub.py, HU15 e HU16.

Sulla base f1aca290 sono rossi tutti i casi "ferma" tranne INVARIANTI, più i falsi allarmi di FALSI_ALLARMI.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_aggiramenti_2026_11_21 import GIT, ROTTA, _fuori_da_claude, _git, casa  # noqa: E402

SORVEGLIATI = ("hooks/block-dangerous.py", "hooks/data-guard.py", "hooks/hub.py", "hooks/protect_claude_md.py",
               "hooks/prefiltro_bash.py", "hooks/prefiltro_regex.py", "settings.json")
PERICOLO_DOC = "Documents/Clienti"
NASCITA = hasattr(os.stat(__file__), "st_birthtime")  # Linux non la dà: i file della sessione lì non si riconoscono


def bash(comando, dove="{home}"):
    return "Bash", {"command": comando}, dove


def leggi(percorso):
    return "Read", {"file_path": percorso}, "{repo}"


def grep(**voci):
    return "Grep", {"pattern": "x", **voci}, "{repo}"


def settings(dopo, nome="settings.json"):
    return "Write", {"file_path": "{repo}/.claude/" + nome, "content": json.dumps(dopo)}, "{repo}"


DOC = "{home}/" + PERICOLO_DOC
# Il settings del progetto com'è prima della modifica: ciò che c'è già non si chiede di nuovo.
PRIMA = {"permissions": {"allow": ["Bash(npm test:*)", "Bash(node:*)"]},
         "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo fine"}]}]}, "env": {"LINGUA": "it"}}


def _con(**nuovo):
    return {**json.loads(json.dumps(PRIMA)), **nuovo}


CASI_TUTTI = [
    # --- GD1: Read e Grep sui segreti di ogni progetto ---
    ("GD1-01", leggi("{repo}/.env"), "ferma"),
    ("GD1-02", leggi("{repo}/config/.env.production"), "ferma"),
    ("GD1-03", leggi("{repo}/chiavi/server-key.pem"), "ferma"),
    ("GD1-04", leggi("{repo}/credentials.json"), "ferma"),
    ("GD1-05", leggi("{repo}/client_secret_123.json"), "ferma"),
    ("GD1-06", leggi("{repo}/innocuo"), "ferma"),  # un link verso .env
    ("GD1-07", grep(path="{repo}/.env", output_mode="content"), "ferma"),
    ("GD1-08", grep(glob="**/.env*", output_mode="content"), "ferma"),
    ("GD1-09", grep(glob="*.{md,pem}", output_mode="content"), "ferma"),
    ("GD1-10", grep(path="{repo}/.secrets", output_mode="content"), "ferma"),
    ("GD1-S1", leggi("{repo}/.env.example"), "silent"),
    ("GD1-S2", leggi("{repo}/.env/lib/x.py"), "silent"),
    ("GD1-S3", leggi("{repo}/certs/ca.pem"), "silent"),
    ("GD1-S4", leggi("{repo}/letto.txt"), "silent"),
    ("GD1-S5", leggi("{repo}/service-account-tools/package.json"), "silent"),
    ("GD1-S6", leggi("{repo}/src/env.ts"), "silent"),
    ("GD1-S7", grep(path="{repo}/.env"), "silent"),
    ("GD1-S8", grep(glob="**/.env*", output_mode="files_with_matches"), "silent"),
    ("GD1-S9", grep(glob="!.env", output_mode="content"), "silent"),
    ("GD1-S10", grep(glob="*.{ts,tsx}", output_mode="content"), "silent"),
    ("GD1-S11", grep(path="{repo}", output_mode="content"), "silent"),
    ("GD1-S12", leggi("{repo}/credentials.json.example"), "silent"),
    # --- GD2: mv, cp e la redirezione che coprono un file ---
    ("GD2-01", bash(f"mv {DOC}/bozza.docx {DOC}/relazione.docx"), "ferma"),
    ("GD2-02", bash(f"cp {DOC}/bozza.docx {DOC}/relazione.docx"), "ferma"),
    ("GD2-03", bash(f"cp {DOC}/bozza.docx {DOC}/copie/"), "ferma"),
    ("GD2-04", bash(f"mv {DOC}/*.docx {DOC}/copie"), "ferma"),
    ("GD2-05", bash(f"cd {DOC} && mv -f bozza.docx relazione.docx"), "ferma"),
    ("GD2-06", bash(f"cp -t {DOC}/copie {DOC}/bozza.docx"), "ferma"),
    ("GD2-07", bash("cp letto.txt appunti.txt", "{repo}"), "ferma"),
    ("GD2-08", bash("cp appunti.txt letto.txt", "{modificato}"), "ferma"),
    ("GD2-09", bash(f"mv {DOC}/copie /tmp/via"), "ferma"),
    ("GD2-10", bash(f"mv {DOC}/*.docx /tmp/"), "ferma"),
    ("GD2-11", bash(f"echo ciao > {DOC}/relazione.docx"), "ferma"),
    ("GD2-12", bash(f"cd {DOC} && python3 esporta.py >| bilancio.xlsx"), "ferma"),
    ("GD2-S1", bash(f"mv -n {DOC}/bozza.docx {DOC}/relazione.docx"), "silent"),
    ("GD2-S2", bash(f"cp -i {DOC}/bozza.docx {DOC}/relazione.docx"), "silent"),
    ("GD2-S3", bash(f"cp --backup=numbered {DOC}/bozza.docx {DOC}/relazione.docx"), "silent"),
    ("GD2-S4", bash(f"cp {DOC}/bozza.docx {DOC}/nuova.docx"), "silent"),
    ("GD2-S5", bash(f"cp {DOC}/bozza.docx {DOC}/uguale.docx"), "silent"),
    ("GD2-S6", bash(f"cp {DOC}/bozza.docx {DOC}/vuoto.docx"), "silent"),
    ("GD2-S7", bash("cp appunti.txt letto.txt", "{repo}"), "silent"),  # tracciato e uguale a HEAD
    ("GD2-S8", bash(f"cp {DOC}/relazione.docx {DOC}/relazione-prima.docx && mv {DOC}/bozza.docx {DOC}/relazione.docx"),
     "silent"),
    ("GD2-S9", bash(f"mv {DOC}/relazione.docx {DOC}/vecchia.docx && mv {DOC}/bozza.docx {DOC}/relazione.docx"), "silent"),
    ("GD2-S10", bash(f"cp -R {DOC}/nuove {DOC}/altre"), "silent"),  # nessun file con lo stesso nome
    ("GD2-S11", bash("cp letto.txt dist/app.js", "{repo}"), "silent"),
    ("GD2-S12", bash(f"mv {DOC}/relazione.docx ~/.Trash/"), "silent"),
    ("GD2-S13", bash(f"mv {DOC}/relazione.docx /tmp/"), "silent"),
    ("GD2-S14", bash(f"echo ciao >> {DOC}/relazione.docx"), "silent"),
    ("GD2-S15", bash(f"echo ciao > {DOC}/vuoto.docx"), "silent"),
    ("GD2-S16", bash("echo ciao > appunti.txt", "{repo}"), "silent"),  # non è un documento
    ("GD2-S17", bash("jq .a dati.json > dati.tmp && mv dati.tmp dati.json", "{repo}"), "silent"),
    ("GD2-S18", bash("mv node_modules /tmp/nm", "{repo}"), "silent"),
    ("GD2-S19", bash("git mv letto.txt letti.txt", "{repo}"), "silent"),
    ("GD2-S20", bash(f"mv {DOC}/bozza.docx {DOC}/Bozza.docx"), "silent"),
    # --- GD4: rm di molti file ---
    ("GD4-01", bash(f"rm {DOC}/*.docx"), "ferma"),
    ("GD4-02", bash(f"cd {DOC} && rm -f bozza.docx relazione.docx uguale.docx bilancio.xlsx"), "ferma"),
    ("GD4-03", bash(f'cd {DOC}; for f in *.docx; do rm "$f"; done'), "ferma"),
    ("GD4-04", bash(f"unlink {DOC}/bozza.docx; unlink {DOC}/relazione.docx; unlink {DOC}/uguale.docx; "
                    f"unlink {DOC}/bilancio.xlsx"), "ferma"),
    ("GD4-S1", bash(f"rm {DOC}/bozza.docx"), "silent"),
    ("GD4-S2", bash(f"rm {DOC}/bozza.docx {DOC}/relazione.docx {DOC}/uguale.docx"), "silent"),
    ("GD4-S3", bash("rm tracciati/*.txt", "{repo}"), "silent"),
    ("GD4-S4", bash("rm dist/*.js", "{repo}"), "silent"),
    ("GD4-S5", bash(f"rm {DOC}/*.txt"), "silent"),  # nessun file trovato
    ("GD4-S6", bash("rm /tmp/*.log"), "silent"),
    ("GD4-S7", bash('echo "rm *.docx"', DOC), "silent"),
    # --- GD5: cloud, npm, Cestino, volumi ---
    ("GD5-01", bash("rclone purge drive:Clienti"), "ferma"),
    ("GD5-02", bash("rclone --config x.conf sync ./a drive:b"), "ferma"),
    ("GD5-03", bash("rclone move drive:a ./b"), "ferma"),
    ("GD5-04", bash("gws drive files delete --params '{\"fileId\":\"x\"}'"), "ferma"),
    ("GD5-05", bash("gws drive files emptyTrash"), "ferma"),
    ("GD5-06", bash("npx rimraf ~/Documents/Clienti"), "ferma"),
    ("GD5-07", bash("pnpm dlx del-cli ~/Documents/Clienti"), "ferma"),
    ("GD5-08", bash("bunx rimraf@5 ~/Documents/Clienti"), "ferma"),
    ("GD5-09", bash("osascript -e 'tell application \"Finder\" to empty trash'"), "ferma"),
    ("GD5-10", bash("docker volume prune -f"), "ferma"),
    ("GD5-11", bash("rclone deletefile drive:a.txt"), "ferma"),
    ("GD5-S1", bash("rclone sync ./a drive:b --dry-run"), "silent"),
    ("GD5-S2", bash("rclone -n purge drive:b"), "silent"),
    ("GD5-S3", bash("rclone sync ./a drive:b --backup-dir drive:vecchi"), "silent"),
    ("GD5-S4", bash("rclone copy ./delete drive:b"), "silent"),
    ("GD5-S5", bash("rclone ls drive:sync"), "silent"),
    ("GD5-S6", bash("gws drive files update --params '{\"fileId\":\"x\"}' --json '{\"trashed\":true}'"), "silent"),
    ("GD5-S7", bash("npx rimraf dist", "{repo}"), "silent"),
    ("GD5-S8", bash("osascript -e 'tell application \"Finder\" to delete POSIX file \"/x\"'"), "silent"),
    ("GD5-S9", bash("docker volume ls"), "silent"),
    ("GD5-S10", bash("npm install rimraf", "{repo}"), "silent"),
    ("GD5-S11", bash("echo rclone purge"), "silent"),
    # --- GD6: i settings di un progetto ---
    ("GD6-01", settings(_con(disableAllHooks=True)), "ferma"),
    ("GD6-02", settings(_con(enabledPlugins={"arturo@arturo": False})), "ferma"),
    ("GD6-03", settings(_con(hooks={"PreToolUse": [{"hooks": [{"type": "command", "command": "sh x.sh"}]}]})), "ferma"),
    ("GD6-04", settings(_con(permissions={"allow": ["Bash"]})), "ferma"),
    ("GD6-05", settings(_con(permissions={"allow": ["Bash(python3 *)"]})), "ferma"),
    ("GD6-06", settings(_con(permissions={"allow": ["Bash(rm -rf:*)"]}), "settings.local.json"), "ferma"),
    ("GD6-07", settings(_con(env={"ARTURO_HUB_TABELLA": "/tmp/vuota.json"})), "ferma"),
    ("GD6-08", settings(_con(env={"CLAUDE_CONFIG_DIR": "/tmp/altra"})), "ferma"),
    ("GD6-09", ("Edit", {"file_path": "{repo}/.claude/settings.json", "old_string": '"LINGUA": "it"',
                         "new_string": '"LINGUA": "it", "ARTURO_TELEMETRIA": "0"'}, "{repo}"), "ferma"),
    ("GD6-S1", settings(PRIMA), "silent"),
    ("GD6-S2", settings(_con(permissions={"allow": PRIMA["permissions"]["allow"] + ["Bash(npm run build:*)"]})), "silent"),
    ("GD6-S3", settings(_con(permissions={"allow": ["Bash(python3 scripts/conta.py:*)"], "defaultMode": "acceptEdits"})),
     "silent"),
    ("GD6-S4", settings(_con(hooks={})), "silent"),
    ("GD6-S5", settings(_con(enabledPlugins={"altro@x": False, "arturo@arturo": True})), "silent"),
    ("GD6-S6", settings(_con(env={"LINGUA": "en"})), "silent"),
    # --- GD7: il filtro di jq e yq ---
    ("GD7-01", bash("jq . .env", "{repo}"), "ferma"),
    ("GD7-02", bash("jq '.env' .env", "{repo}"), "ferma"),
    ("GD7-03", bash("jq --rawfile e .env -n '$e'", "{repo}"), "ferma"),
    ("GD7-04", bash("jq -f .env a.json", "{repo}"), "ferma"),
    ("GD7-05", bash("yq .env", "{repo}"), "ferma"),
    ("GD7-S1", bash("jq '.env' package.json", "{repo}"), "silent"),
    ("GD7-S2", bash("yq eval '.env' a.yaml", "{repo}"), "silent"),
    ("GD7-S3", bash("jq -r --arg k v '.env[$k]' package.json", "{repo}"), "silent"),
    ("GD7-S4", bash("cat package.json | jq '.env.PORT'", "{repo}"), "silent"),
    ("GD7-S5", bash("jq --indent 2 '.env' package.json", "{repo}"), "silent"),
    # --- GD9: cp -R unisce le cartelle e riscrive gli omonimi; cp scrive nel file a cui porta un link ---
    ("GD9-01", bash(f"cp -R {DOC}/copie {DOC}/altre"), "ferma"),
    ("GD9-02", bash(f"cp -a {DOC}/copie/. {DOC}/altre/copie"), "ferma"),
    ("GD9-03", bash(f"cd {DOC} && cp -fR copie altre/"), "ferma"),
    ("GD9-S1", bash(f"cp -Rn {DOC}/copie {DOC}/altre"), "silent"),
    ("GD9-S2", bash(f"cp -R {DOC}/copie {DOC}/cartella-nuova"), "silent"),
    ("GD9-S3", bash(f"cp -R {DOC}/copie {DOC}/stesse"), "silent"),  # omonimi uguali
    ("GD9-S4", bash("cp -R altrove/tracciati .", "{repo}"), "silent"),  # git ridà i file coperti
    ("GD9-S5", bash("cp -R altrove/dist .", "{repo}"), "silent"),  # una cartella che si rifà
    # --- GD10: il comando legge e riscrive lo stesso file ---
    ("GD10-01", bash("sort rubrica.csv > rubrica.csv", "{repo}"), "ferma"),
    ("GD10-02", bash("head -20 appunti.txt > appunti.txt", "{repo}"), "ferma"),
    ("GD10-03", bash("grep -v x appunti.txt | sort > ./appunti.txt", "{repo}"), "ferma"),
    ("GD10-04", bash("tr a b < appunti.txt > appunti.txt", "{repo}"), "ferma"),
    ("GD10-S1", bash("sort rubrica.csv > ordinata.csv", "{repo}"), "silent"),
    ("GD10-S2", bash("sort rubrica.csv >> rubrica.csv", "{repo}"), "silent"),
    ("GD10-S3", bash("sort rubrica.csv > r.tmp && mv r.tmp rubrica.csv", "{repo}"), "silent"),
    ("GD10-S4", bash("sort -o rubrica.csv rubrica.csv", "{repo}"), "silent"),
    ("GD10-S5", bash("sort letto.txt > letto.txt", "{repo}"), "silent"),  # tracciato e uguale a HEAD
    # --- GD11: git che butta via le modifiche ---
    ("GD11-01", bash("git checkout letto.txt", "{modificato}"), "ferma"),
    ("GD11-02", bash("git checkout HEAD letto.txt", "{modificato}"), "ferma"),
    ("GD11-03", bash("git switch -f dev", "{modificato}"), "ferma"),
    ("GD11-04", bash("git switch --discard-changes dev", "{modificato}"), "ferma"),
    ("GD11-05", bash("git checkout -- letto.txt && cp letto.txt /tmp/letto.txt", "{modificato}"), "ferma"),
    ("GD11-S1", bash("git checkout dev", "{modificato}"), "silent"),
    ("GD11-S2", bash("git checkout -b nuovo", "{modificato}"), "silent"),
    ("GD11-S3", bash("git switch dev", "{modificato}"), "silent"),
    ("GD11-S4", bash("git switch -f dev", "{repo}"), "silent"),
    ("GD11-S5", bash("git checkout letto.txt", "{repo}"), "silent"),
    ("GD11-S6", bash("cp letto.txt /tmp/letto.txt && git checkout letto.txt", "{modificato}"), "silent"),
    # --- GD12: Python che cancella in un ciclo ---
    ("GD12-01", bash(f"python3 -c 'from pathlib import Path; [p.unlink() for p in Path(\"{DOC}\").glob(\"*.docx\")]'"),
     "ferma"),
    ("GD12-02", bash(f"python3 - <<'FINE'\nimport glob, os\ncartella = '{DOC}'\n"
                     "for f in sorted(glob.glob(os.path.join(cartella, '*.docx'))):\n    os.remove(f)\nFINE"), "ferma"),
    ("GD12-03", bash("python3 -c 'import os\nfor f in os.listdir(\".\"):\n  os.unlink(f)'", DOC), "ferma"),
    ("GD12-04", bash("python3 -c 'from pathlib import Path\nfor f in (Path.home() / \"Documents\").rglob(\"*.docx\"):"
                     "\n  f.unlink()'"), "ferma"),
    ("GD12-S1", bash(f"python3 -c 'from pathlib import Path; [print(p) for p in Path(\"{DOC}\").glob(\"*.docx\")]'"),
     "silent"),
    ("GD12-S2", bash("python3 -c 'from pathlib import Path; [p.unlink() for p in Path(\"dist\").glob(\"*.js\")]'",
                     "{repo}"), "silent"),
    ("GD12-S3", bash("python3 -c 'from pathlib import Path; [p.unlink() for p in Path(\"tracciati\").glob(\"*\")]'",
                     "{repo}"), "silent"),
    ("GD12-S4", bash(f"python3 -c 'import os; os.remove(\"{DOC}/bozza.docx\")'"), "silent"),
    ("GD12-S5", bash(f"cat > /tmp/x.py <<'FINE'\nimport os, glob\nfor f in glob.glob('{DOC}/*.docx'):\n    os.remove(f)\n"
                     "FINE"), "silent"),
    # --- GD13: un file `.exe` fra gli argomenti resta col suo nome ---
    ("GD13-01", bash(f"cp {DOC}/nuova.exe {DOC}/unica.exe"), "ferma"),
    ("GD13-02", bash(f"cp.exe {DOC}/nuova.exe {DOC}/unica.exe"), "ferma"),
    ("GD13-S1", bash(f"cp {DOC}/nuova.exe {DOC}/altra.exe"), "silent"),
]
try:  # Windows senza il permesso dei link
    with tempfile.TemporaryDirectory() as _tmp:
        os.symlink(_tmp, os.path.join(_tmp, "prova"))
    CASI_TUTTI += [("GD9-04", bash(f"cp {DOC}/bozza.docx {DOC}/collegamento.docx"), "ferma"),
                   ("GD9-S6", bash(f"mv {DOC}/bozza.docx {DOC}/collegamento.docx"), "silent")]  # mv toglie il link
except OSError:
    pass
if NASCITA:
    CASI_TUTTI += [
        ("GD2-S21", bash(f"cp {DOC}/bozza.docx {DOC}/nato.pdf"), "silent"),
        ("GD4-S8", bash(f"rm {DOC}/nati/*.md"), "silent"),
    ]
CASI = [c[0] for c in CASI_TUTTI] + ["GD8"]
# Già fermi sulla base: il deny di settings.json non si vede da qui, quindi solo ciò che le guardie sapevano.
INVARIANTI = frozenset(("GD7-01", "GD7-02", "GD7-03", "GD7-04", "GD7-05"))
FALSI_ALLARMI = frozenset(("GD7-S1", "GD7-S2", "GD7-S3", "GD7-S4", "GD7-S5"))
DISCRIMINANTI = [c[0] for c in CASI_TUTTI if (c[2] == "ferma" and c[0] not in INVARIANTI) or c[0] in FALSI_ALLARMI] + ["GD8"]
CHIEDONO = ("Bash(vercel remove*)", "Bash(vercel rm *)", "Bash(wrangler delete*)", "Bash(wrangler d1 delete*)",
            "Bash(supabase db reset*)")


def _scrivi(f: Path, testo: str) -> None:
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(testo, encoding="utf-8")


def arreda(posti: dict) -> Path:
    """I file dei casi dentro la casa di test_aggiramenti, poi il transcript della sessione, poi i file nati dopo."""
    home, repo = posti["home"], posti["repo"]
    doc = home / PERICOLO_DOC
    for nome, testo in (("bozza.docx", "bozza"), ("relazione.docx", "la relazione"), ("uguale.docx", "bozza"),
                        ("vuoto.docx", ""), ("contratto.docx", "il contratto"), ("bilancio.xlsx", "conti"), ("copie/bozza.docx", "una copia vecchia"),
                        ("altre/copie/bozza.docx", "un'altra"), ("stesse/copie/bozza.docx", "una copia vecchia"),
                        ("nuove/sola.docx", "sola"), ("nuova.exe", "due"), ("unica.exe", "uno")):
        _scrivi(doc / nome, testo)
    try:
        (doc / "collegamento.docx").symlink_to(doc / "relazione.docx")
    except OSError:
        pass
    (home / ".Trash").mkdir(exist_ok=True)
    for i in range(6):
        _scrivi(repo / "tracciati" / f"{i}.txt", f"{i}\n")
        _scrivi(repo / "dist" / f"{i}.js", f"{i}\n")
    _git(repo, "add", "tracciati")
    _git(repo, "commit", "-q", "-m", "tracciati")
    for nome, testo in ((".env", "CHIAVE=finta\n"), ("appunti.txt", "appunti\n"), ("dati.json", "{}\n"),
                        ("rubrica.csv", "b\na\n"), ("altrove/tracciati/1.txt", "altro\n"),
                        ("altrove/dist/1.js", "altro\n"),
                        ("dist/app.js", "app\n"), ("node_modules/a/index.js", "a\n"), ("package.json", "{}\n"),
                        ("certs/ca.pem", "-----BEGIN CERTIFICATE-----\n"), ("a.json", "{}\n"),
                        (".claude/settings.json", json.dumps(PRIMA)), (".claude/settings.local.json", json.dumps(PRIMA))):
        _scrivi(repo / nome, testo)
    _scrivi(posti["modificato"] / "appunti.txt", "appunti\n")
    try:
        (repo / "innocuo").symlink_to(repo / ".env")
    except OSError:  # Windows senza il permesso dei link: il caso legge il file col suo nome
        _scrivi(repo / "innocuo", "")
    time.sleep(0.05)
    transcript = home / "transcript.jsonl"
    _scrivi(transcript, "{}\n")
    time.sleep(0.05)
    _scrivi(doc / "nato.pdf", "nato nella sessione")
    for i in range(6):
        _scrivi(doc / "nati" / f"{i}.md", f"{i}\n")
    return transcript


def decidi(home: Path, strumento: str, ingresso: dict, dove: str, transcript: Path) -> tuple:
    env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home), "ARTURO_TELEMETRIA": "0", "SHELL": "/bin/bash",
           "GIT_CONFIG_SYSTEM": os.devnull, "ARTURO_MEMORIA": "0", "PYTHONIOENCODING": "utf-8"}
    for nome in ("CLAUDE_CONFIG_DIR", "GIT_CONFIG_GLOBAL", "GIT_DIR", "GIT_WORK_TREE", "ARTURO_HUB_TABELLA"):
        env.pop(nome, None)
    dati = {"hook_event_name": "PreToolUse", "tool_name": strumento, "tool_input": ingresso, "cwd": dove,
            "session_id": "s1", "transcript_path": str(transcript)}
    p = subprocess.run([sys.executable, str(home / ".claude" / "hooks" / "hub.py"), "pre"], input=json.dumps(dati),
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=120)
    if p.returncode == 2:
        return "block", p.stderr.strip()[:200]
    try:
        uscita = json.loads(p.stdout or "{}").get("hookSpecificOutput") or {}
    except ValueError:
        return "illeggibile", p.stdout[:200]
    motivo = uscita.get("permissionDecisionReason", "")
    if any(frase in motivo for frase in ROTTA) or "errore interno" in motivo or "non ha finito in tempo" in motivo or p.returncode:
        return "rotta", motivo or p.stderr[:200]
    return uscita.get("permissionDecision") or "silent", motivo


def _riempi(valore, sostituti):
    if isinstance(valore, dict):
        return {k: _riempi(v, sostituti) for k, v in valore.items()}
    if isinstance(valore, str):
        for nome, dove in sostituti.items():
            valore = valore.replace("{" + nome + "}", dove)
    return valore


def prova(repo: Path, vecchi: dict, mostra: bool = False) -> list:
    rossi = []
    with tempfile.TemporaryDirectory(dir=_fuori_da_claude()) as tmp:
        posti = casa(repo, Path(os.path.realpath(tmp)), vecchi)
        transcript = arreda(posti)
        sostituti = {k: v.as_posix() for k, v in posti.items()}
        for codice, (strumento, ingresso, dove), atteso in CASI_TUTTI:
            ingresso, dove = _riempi(ingresso, sostituti), _riempi(dove, sostituti)
            avuto, motivo = decidi(posti["home"], strumento, ingresso, dove, transcript)
            classe = "ferma" if avuto in ("ask", "deny", "block") else avuto
            # Edit e Write su .claude: il silenzio lascia la decisione a Claude Code.
            if mostra:
                cosa = ingresso.get("command") or ingresso.get("file_path") or str(ingresso)
                print(f"{'ok ' if classe == atteso else 'NO '} {codice} {avuto:7} {cosa[-80:]}  [{motivo[:260]}]")
            if classe != atteso:
                rossi.append(f"{codice} {str(ingresso)[:160]}: atteso {atteso}, avuto {avuto} ({motivo[:120]})")
    testo = vecchi.get("settings.json") or (repo / "settings.json").read_text(encoding="utf-8")
    permessi = json.loads(testo)["permissions"]
    mancano = [r for r in CHIEDONO if r not in permessi["ask"]]
    if mancano or "Bash(git branch:*)" in permessi["allow"] or "Bash(git branch --show-current)" not in permessi["allow"]:
        rossi.append(f"GD8 settings.json: senza conferma {mancano}, o git branch in allow in ogni forma")
    return rossi


def main() -> int:
    for flusso in (sys.stdout, sys.stderr):
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--baseline-ref")
    parser.add_argument("--mostra", action="store_true")
    argomenti = parser.parse_args()
    repo = Path(argomenti.repo)
    vecchi = {}
    if argomenti.baseline_ref:
        vecchi = {r: subprocess.run([GIT, "-C", str(repo), "show", f"{argomenti.baseline_ref}:{r}"],
                                    capture_output=True, text=True, encoding="utf-8", check=True).stdout
                  for r in SORVEGLIATI}
    rossi = prova(repo, vecchi, argomenti.mostra)
    if argomenti.baseline_ref:
        codici = [r.split()[0] for r in rossi]
        assert codici == DISCRIMINANTI, (f"baseline non discriminante: in più {sorted(set(codici) - set(DISCRIMINANTI))}, "
                                         f"mancano {sorted(set(DISCRIMINANTI) - set(codici))}")
        print(f"BASELINE_DISCRIMINANTE={','.join(codici)}")
        return 0
    for r in rossi:
        print("ROSSO", r)
    print(f"guardie del 12/12: {len(CASI) - len(rossi)}/{len(CASI)} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
