#!/usr/bin/env python3
"""IP01-IP08: il plugin di Arturo generato dal repository rispetta il contratto (strati F2, docs/prove-plugin.md).

IP01 bin/impacchetta.py genera il pacchetto e la sua verifica non trova errori;
IP02 ogni commands/<nome>.md è skills/<nome>/SKILL.md con name: e disable-model-invocation, e nel
     pacchetto non c'è commands/ (un comando del plugin prende il prefisso arturo:); fine, segnala e
     diagnosi restano senza il flag, perché li lancia anche Claude (review del 7/11/2026, finding 74);
     dal 21/11/2026 anche creaskill (IP22);
IP03 hooks/hooks.json ha tutti gli hook di settings.json, coi file tra virgolette in ${CLAUDE_PLUGIN_ROOT};
IP04 impostazioni/arturo.json non ha hook, lo stile è "arturo:Conciso", la barra legge il puntatore;
IP05 i percorsi ai dati della persona restano nella config (data/handoffs in /fine, dal 9/12/2026 con CLAUDE_CONFIG_DIR), quelli al codice no;
IP06 arturo impostazioni applica: in un'Orsa vuota scrive settings e blocco, la seconda volta non cambia
     niente, una voce propria della persona resta, un permesso cambiato da tutte e due le parti ferma
     tutto con rc 1 e il file intatto;
IP25 la barra, la lingua e lo stile che la persona aveva già non fermano l'unione: restano suoi con una riga TENUTA,
     e permessi e regole di blocco arrivano (#7479, 11/12/2026). Una barra vecchia di Arturo prende quella nuova,
     un secondo applica tiene ancora la sua, --di-arturo statusLine prende quella di Arturo;
IP07 col codice fuori da ~/.claude l'avvio scrive ~/.claude/arturo/radice e dice dove sta il codice;
IP08 il marketplace elenca Arturo, e il plugin Arturo porta il modulo del suo mod (skills/arturo/hooks/register.tsx
     sotto "modules" in hooks.json, mod passo 3 del 3/11/2026): nel pacchetto skills/arturo non è un plugin a sé;
IP09 col plugin il metodo (shared/metodo.md) entra all'avvio da un hook suo, sotto i 9.000 caratteri e col
     percorso al codice già risolto; il settings.json del clone non lo registra (strati F2, 5/11/2026). Su resume
     non entra una seconda volta: matcher startup|clear|compact e uscita vuota con source resume (revisione del
     4/12/2026, rilievo n. 21);
IP11 arturo impostazioni adotta: settings della persona intatti, blocco col frammento di oggi; un
     applica dopo porta solo il cambio nuovo di Arturo e tiene le voci della persona; un blocco con un
     frammento diverso non si sostituisce senza --forza (strati F5, la config di Federico);
IP12 adotta si ferma se mancano regole di blocco di Arturo, anche senza settings.json, non scrive il blocco, e
     solo --forza le lascia fuori, dicendolo: dopo non arriverebbero più (revisione del 6/11/2026);
IP13 adotta si ferma su un hook doppio, anche con --forza;
IP14 col plugin e le impostazioni applicate, l'audit di /system-audit non ha FAIL: cerca il codice dalla
     sua cartella, gli hook in hooks.json e la barra dal puntatore (review del 7/11/2026, finding 73);
IP15 col plugin la FASE 0 di /inizio e il Passo 0 di /novita non lanciano git in ~/.claude e leggono il catalogo
     firmato: niente "rete?" a ogni avvio (finding 76);
IP16 la verifica del pacchetto trova un rimando a shared/ o docs/ senza ~/.claude in una skill (finding 77);
IP17 gli stili della persona e il venv di scrape restano in ~/.claude, /setup dice arturo:Conciso, e /creaskill
     dà occupato il nome di una skill di Arturo anche col plugin (finding 78);
IP18 senza un repository in ~/.claude l'identità di Git di /setup vale nei progetti: identita-git.sh la scrive e
     la copia, /inizio e /fine la usano, e col plugin /setup salta la FASE 7 (finding 79 e 80);
IP19 metodo e la regola 1 del CLAUDE.md dicono la stessa cosa sul passo bloccato (finding 81); lo stile Conciso
     rimanda al metodo e non ne tiene una copia (revisione del 4/12/2026, doppione 6);
IP20 i testi per il subagente e per il login di gws danno i percorsi veri del codice (finding 56);
IP21 senza identità di Arturo né email nella config, identita-git.sh CARTELLA accetta l'identità automatica di
     Git con un AVVISO e rc 0, e /fine e /inizio lo dicono; con useConfigOnly, che fa fallire anche il commit, resta MANCA
     (segnalazione n. 67, 10/11/2026);
IP22 nel pacchetto creaskill è chiamabile dal modello: senza disable-model-invocation e con la sua
     description. Il metodo dice a Claude di proporre /creaskill, e /inizio lo apre dopo la risposta
     sul lavoro che torna, col percorso del pacchetto (21/11/2026, #6277);
IP23 il pacchetto porta data/transito.paths uguale al repository: bin/sync_transito.py lo legge accanto a sé, e
     senza il ramo sync non trova nessun path (plugin 0.2.24, #6621, 24/11/2026);
IP24 arturo impostazioni togli (revisione del 4/12/2026, rilievo n. 30): dopo applica toglie allow, defaultMode e
     autoMode.allow di Arturo, tiene il permesso che la persona aveva prima di Arturo e quello aggiunto dopo, le
     regole deny e soft_deny e la barra, lascia settings.json.prima-di-togli; un applica dopo rimette tutto;
IP26 togli riconosce i permessi di Arturo anche senza una copia di prima buona (#7523, 13/12/2026): un blocco "migrato"
     di una versione di prima, con settings.json.prima-di-arturo nata dopo; un'installazione partita senza
     settings.json, dopo un aggiornamento; un settings.json arrivato senza il blocco. La voce della persona uguale a
     una di Arturo arrivata dopo resta;
IP27 il disco pieno fra settings.json e il blocco (#7523): togli dopo toglie i permessi, un applica dopo completa e
     il blocco resta senza in_corso; se è settings.json a non scriversi, il blocco torna com'era;
IP28 togli toglie le eccezioni di Arturo da una sandbox che la persona aveva già accesa, e lascia quella accesa da
     Arturo con le sue eccezioni (#7523);
IP29 arturo lascia: settings.json torna alle voci della persona, quelle di prima e quelle cambiate dopo, escono
     sandbox, registri, plugin e catalogo; --prova e una sessione aperta non cambiano niente; una CLI che fallisce
     dà uscita 1 e il comando da rifare (#7523);
IP30 nei comandi delle skill e di shared/ i percorsi del codice sono fra virgolette: il primo blocco di /setup gira da
     una cartella con spazi e accenti (revisione del 13/12/2026, M16, #7523);
IP31 una destinazione che è il plugin di un altro, o il repository di un plugin di nome arturo senza MANIFEST, non si
     cancella; un pacchetto di Arturo si rigenera (T09, #7523);
IP32 l'anteprima di `impostazioni stato` su una configurazione nuova mostra ogni permesso, la modalità auto e ogni regola
     di blocco, e dice cosa vuol dire; un valore lungo tagliato dice quanto è lungo (P06, #7523);
IP10 un hook di Arturo rimasto nei settings della persona (un clone di prima) è doppio: applica si ferma con
     rc 1 e il file intatto, applica --togli-doppi lo toglie e tiene l'hook proprio della persona.

Sulla base c247fed (il dev prima di F2) sono tutti rossi: il generatore non c'è. Con --avvelena una
copia del repository rotta in un punto alla volta deve far fallire il caso che lo sorveglia.
"""
from __future__ import annotations

import argparse
import functools
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fine_testo import testo_fine  # noqa: E402
from inizio_testo import testo_inizio  # noqa: E402
from rossi_veleno import fino_al_rosso  # noqa: E402

CASI = ["IP01", "IP02", "IP03", "IP04", "IP05", "IP06", "IP07", "IP08", "IP09", "IP10", "IP11", "IP12", "IP13", "IP14", "IP15",
        "IP16", "IP17", "IP18", "IP19", "IP20", "IP21", "IP22", "IP23", "IP24", "IP25", "IP26", "IP27", "IP28", "IP29",
        "IP30", "IP31", "IP32"]
DISCRIMINANTI = list(CASI)
A_PARTE = {"IP26", "IP27", "IP28", "IP29", "IP30", "IP31", "IP32"}  # una funzione a testa
BASH = shutil.which("bash") or "bash"


def esegui(argv, **kw):
    return subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=120, **kw)


def blocco_bash(skill: Path, titolo: str) -> str:
    """Il primo blocco ```bash dopo `titolo` nella skill del pacchetto."""
    testo = skill.read_text(encoding="utf-8")
    inizio = testo.index("```bash\n", testo.index(titolo)) + len("```bash\n")
    return testo[inizio:testo.index("\n```", inizio)]


def finto_claude(tmp: Path) -> Path:
    """Una CLI di Claude Code che risponde a tutto con niente: il catalogo di Arturo non c'è."""
    if os.name == "nt":
        f = tmp / "claude.cmd"
        f.write_text("@exit /b 0\r\n", encoding="utf-8")
    else:
        f = tmp / "claude"
        f.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        f.chmod(0o755)
    return f


def comandi_hook(hooks: dict) -> list:
    return [h.get("command", "") for gruppi in hooks.values() for g in gruppi for h in g.get("hooks", [])]


def prova(repo: Path, solo: str | None = None) -> list[str]:
    """I casi rossi. Con `solo` (il caso di un veleno) si ferma al suo primo rosso, e un caso che sta in una funzione
    sua gira da solo."""
    generatore = repo / "bin" / "impacchetta.py"
    if not generatore.exists():
        return [f"{c} manca bin/impacchetta.py" for c in CASI]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        pacchetto = tmp / "arturo"
        esito = esegui([sys.executable, str(generatore), "--uscita", str(pacchetto), "--versione", "v0.2.0"])
        if esito.returncode != 0 or not (pacchetto / ".claude-plugin" / "plugin.json").exists():
            return [f"IP01 il generatore fallisce: {(esito.stdout + esito.stderr)[-200:]!r}"] + \
                   [f"{c} pacchetto non generato" for c in CASI[1:]]
        return fino_al_rosso(functools.partial(casi, repo, tmp, pacchetto, solo), solo)


def casi(repo: Path, tmp: Path, pacchetto: Path, solo: str | None, rossi: list) -> None:
    if solo not in A_PARTE:
        transito_repo, transito_pacchetto = repo / "data" / "transito.paths", pacchetto / "data" / "transito.paths"
        if not transito_pacchetto.is_file() or (transito_repo.is_file() and
                                                 transito_pacchetto.read_bytes() != transito_repo.read_bytes()):
            rossi.append("IP23 data/transito.paths manca nel pacchetto o è diverso dal repository")

        comandi = sorted(p.stem for p in (repo / "commands").glob("*.md"))
        mancanti = []
        for nome in comandi:
            skill = pacchetto / "skills" / nome / "SKILL.md"
            testa = skill.read_text(encoding="utf-8").split("\n---", 1)[0] if skill.exists() else ""
            bloccato = "disable-model-invocation: true" in testa
            if f"name: {nome}" not in testa or bloccato == (nome in ("fine", "segnala", "diagnosi", "creaskill", "voce")):
                mancanti.append(nome)
        if mancanti or (pacchetto / "commands").exists() or not comandi:
            rossi.append(f"IP02 comandi non diventati skill: {mancanti[:4]}")

        crea = pacchetto / "skills" / "creaskill" / "SKILL.md"
        testa_crea = crea.read_text(encoding="utf-8").split("\n---", 1)[0] if crea.exists() else ""
        inizio_p = pacchetto / "shared" / "inizio-risposta.md"  # la FASE 6 di /inizio, dal 27/11/2026
        inizio_t = inizio_p.read_text(encoding="utf-8") if inizio_p.exists() else ""
        casi_p = repo / "shared" / "metodo-casi.md"
        metodo_t = casi_p.read_text(encoding="utf-8") if casi_p.is_file() else ""
        if "disable-model-invocation" in testa_crea or "\ndescription:" not in testa_crea \
                or "proponi `/creaskill`" not in metodo_t \
                or "$ARTURO_CODICE/skills/creaskill/SKILL.md" not in inizio_t:  # shared/ usa $ARTURO_CODICE
            rossi.append(f"IP22 creaskill non è chiamabile dal modello nel pacchetto: flag "
                         f"{'disable-model-invocation' in testa_crea}, /inizio col percorso del pacchetto "
                         f"{'skills/creaskill/SKILL.md' in inizio_t}")

        settings = json.loads((repo / "settings.json").read_text(encoding="utf-8"))
        hooks = json.loads((pacchetto / "hooks" / "hooks.json").read_text(encoding="utf-8")).get("hooks", {})
        attesi = comandi_hook(settings.get("hooks", {})) + ['bash "${CLAUDE_PLUGIN_ROOT}/hooks/metodo.sh"']
        generati = comandi_hook(hooks)
        sbagliati = [c for c in generati if "~/.claude/" in c or "$HOME/.claude/" in c
                     or ("${CLAUDE_PLUGIN_ROOT}" in c and '"${CLAUDE_PLUGIN_ROOT}/' not in c)]
        if sorted(c.split()[-1].strip('"').rsplit("/", 1)[-1] for c in attesi) != \
                sorted(c.split()[-1].strip('"').rsplit("/", 1)[-1] for c in generati) or len(attesi) != len(generati) \
                or sbagliati or set(hooks) != set(settings.get("hooks", {})):
            rossi.append(f"IP03 hooks.json: {len(generati)} hook su {len(attesi)}, sbagliati {sbagliati[:2]}")

        imp = json.loads((pacchetto / "impostazioni" / "arturo.json").read_text(encoding="utf-8"))
        linea = imp.get("statusLine", {}).get("command", "")
        if "hooks" in imp or imp.get("outputStyle") != "arturo:Conciso" or "arturo/radice" not in linea:
            rossi.append(f"IP04 impostazioni: stile {imp.get('outputStyle')!r}, barra {linea[:60]!r}")

        fine = "".join((pacchetto / x).read_text(encoding="utf-8") for x in ("skills/fine/SKILL.md", "shared/fine-completo.md",
                                                                           "shared/fine-rotazione.md"))
        # Dal 22/12/2026 (#7750) il percorso dell'handoff lo dà bin/chiusura.py, con la cartella della config attiva.
        dove = (pacchetto / "bin" / "chiusura.py").read_text(encoding="utf-8")
        if "hdir = cx.cartella_handoff(slug)" not in dove or "/data/handoffs/" in fine.replace("~/.claude/data/handoffs/", "") or "~/.claude/bin/" in fine or "${CLAUDE_PLUGIN_ROOT}/bin/" not in fine:
            rossi.append("IP05 /fine nel pacchetto: dati della persona spostati o codice ancora in ~/.claude/bin")

        orsa = tmp / "orsa"
        orsa.mkdir()
        (orsa / "settings.json").write_text('{"permissions": {"allow": ["Bash(mio-comando:*)"]}}\n', encoding="utf-8")
        env = {**os.environ, "CLAUDE_CONFIG_DIR": str(orsa), "ARTURO_TELEMETRIA": "0"}
        arturo = [sys.executable, str(pacchetto / "bin" / "arturo"), "impostazioni"]
        primo = esegui(arturo + ["applica"], env=env)
        dati = json.loads((orsa / "settings.json").read_text(encoding="utf-8"))
        secondo = esegui(arturo + ["applica"], env=env)
        blocco = orsa / "data" / "arturo-impostazioni.lock"
        ok = (primo.returncode == 0 and blocco.exists() and "Bash(mio-comando:*)" in dati["permissions"]["allow"]
              and dati.get("outputStyle") == "arturo:Conciso" and "già applicate" in secondo.stdout)
        dati["permissions"]["defaultMode"] = "plan"
        (orsa / "settings.json").write_text(json.dumps(dati), encoding="utf-8")
        frammento = pacchetto / "impostazioni" / "arturo.json"
        nuovo = dict(imp, permissions=dict(imp["permissions"], defaultMode="acceptEdits"))
        frammento.write_text(json.dumps(nuovo), encoding="utf-8")
        prima = (orsa / "settings.json").read_text(encoding="utf-8")
        terzo = esegui(arturo + ["applica"], env=env)
        if not ok or terzo.returncode != 4 or (orsa / "settings.json").read_text(encoding="utf-8") != prima \
                or "permissions.defaultMode" not in terzo.stderr:
            rossi.append(f"IP06 impostazioni applica: {(primo.stdout + secondo.stdout + terzo.stderr)[-200:]!r}")
        frammento.write_text(json.dumps(imp), encoding="utf-8")

        home = tmp / "casa"
        (home / ".claude").mkdir(parents=True)
        progetto = tmp / "progetto"
        progetto.mkdir()
        avvio = esegui([BASH, str(pacchetto / "hooks" / "session-start.sh")], input='{"source":"startup"}',
                       cwd=progetto, env={**os.environ, "HOME": str(home), "USERPROFILE": str(home),
                                          "ARTURO_TELEMETRIA": "0", "ARTURO_AGGIORNAMENTI": "manuali",
                                          "GIT_TERMINAL_PROMPT": "0"})
        puntatore = home / ".claude" / "arturo" / "radice"
        letto = puntatore.read_text(encoding="utf-8") if puntatore.exists() else ""
        # L'avvio scrive la cartella come la vede bash: su Windows `/tmp/...` o `/c/...`, che Python
        # leggerebbe come `C:\tmp`. Si confronta con la stessa cartella vista da bash (#4790).
        visto = esegui([BASH, "-c", 'cd "$1" && pwd', "_", str(pacchetto)]).stdout.strip()
        if not letto or (Path(letto).resolve() != pacchetto.resolve() and letto != visto):
            rossi.append(f"IP07 puntatore della barra: {letto!r}")
        elif "ARTURO: il codice di Arturo sta in" not in avvio.stdout:
            rossi.append("IP07 l'avvio non dice dove sta il codice")

        esegui(arturo + ["applica"], env={**env, "CLAUDE_CONFIG_DIR": str(home / ".claude")})
        audit = esegui([BASH, str(pacchetto / "skills" / "system-audit" / "audit.sh")], cwd=progetto,
                       env={**os.environ, "HOME": str(home), "USERPROFILE": str(home), "ARTURO_TELEMETRIA": "0"})
        if audit.returncode != 0 or "FAIL=0" not in audit.stdout:
            rossi.append(f"IP14 audit col plugin: {[r for r in audit.stdout.splitlines() if r.startswith('FAIL')][:3]} "
                         f"{audit.stdout.splitlines()[-1:]!r}")

        casa_env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home), "ARTURO_TELEMETRIA": "0",
                    "ARTURO_CODICE": visto, "ARTURO_CLAUDE": str(finto_claude(tmp)), "GIT_TERMINAL_PROMPT": "0"}
        uscite = []
        for nome, titolo in (("inizio", "## FASE 0: L'avvio in una chiamata"), ("novita", "## Passo 0")):
            # Claude Code sostituisce ${CLAUDE_PLUGIN_ROOT} quando carica la skill: qui lo fa il banco.
            blocco = blocco_bash(pacchetto / "skills" / nome / "SKILL.md", titolo).replace("${CLAUDE_PLUGIN_ROOT}", visto)
            r = esegui([BASH, "-c", blocco], cwd=progetto, env=casa_env)
            uscite.append(f"{nome}: {(r.stdout + r.stderr).strip()}")
        if any("rete?" in u or "fatal:" in u or "NESSUN RILASCIO" not in u for u in uscite):
            rossi.append(f"IP15 /inizio e /novita col plugin: {[u[:120] for u in uscite]}")

        skill_setup = pacchetto / "skills" / "setup" / "SKILL.md"
        originale = skill_setup.read_text(encoding="utf-8")
        skill_setup.write_text(originale + "\nSegui `shared/setup-ritratto.md`, parte 2b.\n", encoding="utf-8")
        trovati = [e for e in mod_impacchetta(repo).verifica(pacchetto) if "percorso senza ~/.claude" in e]
        skill_setup.write_text(originale, encoding="utf-8")
        if not trovati or not trovati[0].startswith("skills/setup/SKILL.md:"):
            rossi.append(f"IP16 la verifica non trova il rimando relativo: {trovati[:2]}")

        venv = home / ".claude" / "data" / "scrapling" / ".venv"
        for py in (venv / "bin" / "python", venv / "Scripts" / "python.exe"):
            py.parent.mkdir(parents=True, exist_ok=True)
            py.write_text("#!/bin/sh\n", encoding="utf-8")
            py.chmod(0o755)
        scrape = esegui([BASH, str(pacchetto / "tools" / "scrapling" / "setup.sh"), "--controlla"], env=casa_env)
        nome_preso = esegui([BASH, "-c", "NOME=fine\n" + blocco_bash(pacchetto / "skills" / "creaskill" / "SKILL.md",
                                                                       "Prima controlla che sia libero").split("\n", 1)[1]],
                            cwd=progetto, env=casa_env)
        # Un comando della persona in ~/.claude/commands occupa il nome anche col plugin.
        (home / ".claude" / "commands").mkdir(parents=True, exist_ok=True)
        (home / ".claude" / "commands" / "mia-lettera.md").write_text("x\n", encoding="utf-8")
        nome_mio = esegui([BASH, "-c", "NOME=mia-lettera\n" + blocco_bash(pacchetto / "skills" / "creaskill" / "SKILL.md",
                                                                          "Prima controlla che sia libero").split("\n", 1)[1]],
                          cwd=progetto, env=casa_env)
        secondo = pacchetto / "shared" / "setup-secondo-tempo.md"  # lo stile sta nel secondo tempo dal 16/12/2026
        stile = originale + (secondo.read_text(encoding="utf-8") if secondo.is_file() else "")
        if "~/.claude/output-styles/<nome>.md" not in stile or "arturo:Conciso" not in stile \
                or "già installato" not in scrape.stdout or "OCCUPATO" not in nome_preso.stdout \
                or "OCCUPATO" not in nome_mio.stdout:
            rossi.append(f"IP17 dati della persona col plugin: scrape {scrape.stdout.strip()!r}, "
                         f"creaskill {nome_preso.stdout.strip()!r}/{nome_mio.stdout.strip()!r}")

        vuoto = tmp / "gitconfig-vuoto"
        vuoto.write_text("", encoding="utf-8")
        git_env = {k: v for k, v in casa_env.items() if not k.startswith(("GIT_AUTHOR_", "GIT_COMMITTER_"))}
        git_env.update(GIT_CONFIG_GLOBAL=str(vuoto), GIT_CONFIG_NOSYSTEM="1", EMAIL="")
        identita = [BASH, str(pacchetto / "bin" / "identita-git.sh")]
        manca = esegui(identita + ["--controlla"], env=git_env, cwd=tmp)
        esegui(identita + ["--imposta", "Mario Rossi"], env=git_env, cwd=tmp)
        repo_prog = tmp / "prog-git"
        esegui(["git", "init", "-q", str(repo_prog)], env=git_env)
        copiata = esegui(identita + [str(repo_prog)], env=git_env)
        commit = esegui(["git", "-C", str(repo_prog), "-c", "user.useConfigOnly=true", "commit", "-q",
                         "--allow-empty", "-m", "x"], env=git_env)
        autore = esegui(["git", "-C", str(repo_prog), "log", "-1", "--format=%an <%ae>"], env=git_env).stdout.strip()
        testi = [(pacchetto / s).read_text(encoding="utf-8") for s in ("shared/inizio-casi.md", "shared/fine-completo.md")]
        # arturo migra toglie .git da ~/.claude: l'identità di un /setup di prima passa nel file prima.
        clone = tmp / "clone-orsa"
        esegui(["git", "init", "-q", str(clone)], env=git_env)
        esegui(["git", "-C", str(clone), "config", "user.name", "Ada"], env=git_env)
        esegui(["git", "-C", str(clone), "config", "user.email", "ada@example.org"], env=git_env)
        migra = carica(repo / "bin" / "migra.py")
        migra.salva_identita(clone)
        salvata = esegui(["git", "config", "--file", str(clone / "arturo" / "git-identita"), "user.email"],
                         env=git_env).stdout.strip()
        if salvata != "ada@example.org" or "    salva_identita(orsa)\n" not in (repo / "bin" / "migra.py").read_text(encoding="utf-8"):
            rossi.append(f"IP18 arturo migra non salva l'identità di Git: {salvata!r}")
        if "MANCA" not in manca.stdout or copiata.returncode != 0 or commit.returncode != 0 \
                or autore != "Mario Rossi <mario-rossi@arturo.local>" \
                or not all('bin/identita-git.sh" .' in x for x in testi) \
                or "salta anche la FASE 7" not in (pacchetto / "shared" / "setup-plugin.md").read_text(encoding="utf-8"):
            rossi.append(f"IP18 identità di Git: {manca.stdout.strip()!r}, rc {copiata.returncode}/{commit.returncode}, "
                         f"autore {autore!r}, {(copiata.stdout + commit.stderr)[-120:]!r}")

        senza_arturo = tmp / "orsa-senza-identita"
        senza_arturo.mkdir()
        # EMAIL: Git ricava l'indirizzo da utente e nome del computer, ma su un computer senza dominio
        # (un PC Windows: utente@PC.(none)) lo rifiuta, e anche il commit fallisce. Con EMAIL l'identità
        # automatica esiste su ogni macchina, e useConfigOnly la ignora lo stesso (#6383).
        # GIT_AUTHOR_NAME: Git prende il nome dal nome completo dell'utente (GECOS), e sul runner Linux della
        # CI è vuoto: git var fallisce anche con EMAIL (#6453). L'indirizzo resta quello automatico.
        env_auto = {**git_env, "CLAUDE_CONFIG_DIR": str(senza_arturo), "EMAIL": "prova@computer.example",
                    "GIT_AUTHOR_NAME": NOME_AUTOMATICO}
        repo_auto = tmp / "prog-auto"
        esegui(["git", "init", "-q", str(repo_auto)], env=env_auto)
        automatica = esegui(identita + [str(repo_auto)], env=env_auto)
        esegui(["git", "-C", str(repo_auto), "config", "user.useConfigOnly", "true"], env=env_auto)
        rifiutata = esegui(identita + [str(repo_auto)], env=env_auto)
        avviso_fine = "Se lo script stampa `AVVISO`" in testo_fine(repo)
        avviso_inizio = "Se lo script stampa `AVVISO`" in testo_inizio(repo)
        if automatica.returncode != 0 or "AVVISO" not in automatica.stdout \
                or rifiutata.returncode != 1 or "MANCA" not in rifiutata.stdout or not avviso_fine or not avviso_inizio:
            rossi.append(f"IP21 identità automatica di Git: rc {automatica.returncode} {automatica.stdout.strip()[:80]!r}, "
                         f"useConfigOnly rc {rifiutata.returncode}, /fine {avviso_fine}, /inizio {avviso_inizio}")

        eccezione = "L'eccezione è il classificatore della modalità auto"
        regole = {f: (repo / f).read_text(encoding="utf-8") for f in
                  ("shared/metodo.md", "shared/setup-claude-md.md")}
        regole = {f: " ".join(x.split()) for f, x in regole.items()}
        if any(eccezione not in testo or "cerca un'altra via" not in testo.lower() for testo in regole.values()):
            rossi.append(f"IP19 regola del passo bloccato diversa: {[f for f, x in regole.items() if eccezione not in x]}")
        # Lo stile Conciso rimanda al metodo e non ne tiene una copia (revisione del 4/12/2026, doppione 6).
        conciso = " ".join((repo / "output-styles" / "conciso.md").read_text(encoding="utf-8").split())
        if "shared/metodo.md` (Autonomia)" not in conciso or eccezione in conciso or "cerca un'altra via" in conciso:
            rossi.append("IP19 lo stile Conciso copia la regola del passo bloccato invece di rimandare al metodo")

        for nome in ("radici", "melchior_match", "correzioni"):
            sys.modules.pop(nome, None)  # migra.py sopra ha caricato quelli del repository
        sys.path.insert(0, str(pacchetto / "hooks"))
        try:
            sotto = carica(pacchetto / "hooks" / "subagent-memory-context.py").CONTESTO
            gws = carica(pacchetto / "hooks" / "gws-esito.py").nota("lavoro", "~/.config/gws-lavoro")
        finally:
            sys.path.remove(str(pacchetto / "hooks"))
            for nome in ("radici", "melchior_match", "correzioni"):
                sys.modules.pop(nome, None)
        vero = os.path.realpath(pacchetto).replace(os.sep, "/")
        # Su Windows la cartella temporanea sta sotto la home: radici._corto la scrive con ~ (#5173).
        forme = [vero] + ["~" + vero[len(c):] for c in {str(Path.home()).replace(os.sep, "/"),
                          os.path.realpath(Path.home()).replace(os.sep, "/")} if vero.startswith(c + "/")]
        if "melchior_recall.py" in sotto or not any(f"{f}/bin/arturo memoria cerca" in sotto.replace(os.sep, "/") for f in forme) \
                or "~/.claude/docs" in gws or "docs/onboarding/gws.md" not in gws.replace(os.sep, "/"):
            rossi.append(f"IP20 percorsi dei testi degli hook: {sotto[sotto.find('cerca prima'):][:90]!r} {gws[-90:]!r}")

        mercato = json.loads((pacchetto / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        nomi = {p["name"]: p["source"] for p in mercato.get("plugins", [])}
        altri = sorted(p.parent.parent.name for p in (repo / "skills").glob("*/.claude-plugin/plugin.json")
                       if p.parent.parent.name != "arturo")
        moduli = json.loads((pacchetto / "hooks" / "hooks.json").read_text(encoding="utf-8")).get("modules")
        modulo_c_e = (pacchetto / "skills" / "arturo" / "hooks" / "register.tsx").is_file()
        if nomi.get("arturo") != "./" or any(nomi.get(m) != f"./skills/{m}" for m in altri) or "arturo" in [
                m for m in nomi if nomi[m] != "./"] or moduli != ["../skills/arturo/hooks/register.tsx"] \
                or not modulo_c_e or (pacchetto / "skills" / "arturo" / ".claude-plugin").exists():
            rossi.append(f"IP08 marketplace {nomi}, moduli {moduli}, modulo nel pacchetto {modulo_c_e}")

        avvii = comandi_hook({"SessionStart": json.loads((pacchetto / "hooks" / "hooks.json").read_text(
            encoding="utf-8"))["hooks"].get("SessionStart", [])})
        metodo = esegui([BASH, str(pacchetto / "hooks" / "metodo.sh")], cwd=progetto,
                        input='{"hook_event_name":"SessionStart","source":"startup"}')
        ripresa = esegui([BASH, str(pacchetto / "hooks" / "metodo.sh")], cwd=progetto,
                         input='{"hook_event_name":"SessionStart","source": "resume"}')
        gruppi_metodo = [g for g in json.loads((pacchetto / "hooks" / "hooks.json").read_text(encoding="utf-8"))
                         ["hooks"].get("SessionStart", []) if any("metodo.sh" in h.get("command", "")
                                                                  for h in g.get("hooks", []))]
        if ripresa.returncode != 0 or ripresa.stdout.strip() or \
                [g.get("matcher") for g in gruppi_metodo] != ["startup|clear|compact"]:
            rossi.append(f"IP09 il metodo entra di nuovo su resume: {len(ripresa.stdout)} caratteri, matcher "
                         f"{[g.get('matcher') for g in gruppi_metodo]}")
        nel_clone = any("metodo.sh" in c for c in comandi_hook(settings.get("hooks", {})))
        if sum("hooks/metodo.sh" in c for c in avvii) != 1 or nel_clone or metodo.returncode != 0 \
                or "# Il metodo di Arturo" not in metodo.stdout or "$ARTURO_CODICE" in metodo.stdout \
                or f"{visto}/shared/metodo-casi.md" not in metodo.stdout or len(metodo.stdout) > 9000:
            rossi.append(f"IP09 metodo all'avvio: {sum('hooks/metodo.sh' in c for c in avvii)} hook, nel clone "
                         f"{nel_clone}, {len(metodo.stdout)} caratteri, {metodo.stdout[:80]!r}")

        orsa2 = tmp / "orsa2"
        orsa2.mkdir()
        mio = {"type": "command", "command": "bash ~/mio-hook.sh"}
        vecchio = {"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "bash ~/.claude/hooks/session-start.sh"}, mio]}]}}
        (orsa2 / "settings.json").write_text(json.dumps(vecchio), encoding="utf-8")
        env2 = {**env, "CLAUDE_CONFIG_DIR": str(orsa2)}
        prima2 = (orsa2 / "settings.json").read_text(encoding="utf-8")
        fermo = esegui(arturo + ["applica"], env=env2)
        intatto = (orsa2 / "settings.json").read_text(encoding="utf-8") == prima2
        tolto = esegui(arturo + ["applica", "--togli-doppi"], env=env2)
        dopo = json.loads((orsa2 / "settings.json").read_text(encoding="utf-8"))
        restano = comandi_hook(dopo.get("hooks", {}))
        stato = esegui(arturo + ["stato"], env=env2)
        if fermo.returncode != 1 or not intatto or "due volte" not in fermo.stderr or tolto.returncode != 0 \
                or restano != ["bash ~/mio-hook.sh"] or "già applicate" not in stato.stdout or stato.stderr:
            rossi.append(f"IP10 hook doppi: rc {fermo.returncode}/{tolto.returncode}, intatto {intatto}, "
                         f"restano {restano}, {(fermo.stderr + tolto.stderr + stato.stderr)[-160:]!r}")

        orsa3 = tmp / "orsa3"
        orsa3.mkdir()
        blocchi = imp["permissions"]["deny"]
        miei = {"outputStyle": "Mio", "permissions": {"allow": ["Bash(mio-comando:*)"], "deny": blocchi},
                "env": {"MIA": "1"}}
        (orsa3 / "settings.json").write_text(json.dumps(miei, indent=4) + "\n", encoding="utf-8")
        prima3 = (orsa3 / "settings.json").read_bytes()
        env3 = {**env, "CLAUDE_CONFIG_DIR": str(orsa3)}
        adotta = esegui(arturo + ["adotta"], env=env3)
        intatti = (orsa3 / "settings.json").read_bytes() == prima3
        blocco3 = orsa3 / "data" / "arturo-impostazioni.lock"
        base3 = json.loads(blocco3.read_text(encoding="utf-8")).get("frammento") if blocco3.exists() else None
        di_nuovo = esegui(arturo + ["adotta"], env=env3)
        nuovo3 = json.loads(json.dumps(imp))
        nuovo3.setdefault("env", {})["ARTURO_PROVA_IP11"] = "1"
        frammento.write_text(json.dumps(nuovo3), encoding="utf-8")
        dopo_cambio = esegui(arturo + ["applica"], env=env3)
        unito3 = json.loads((orsa3 / "settings.json").read_text(encoding="utf-8"))
        frammento.write_text(json.dumps(imp), encoding="utf-8")
        # Il blocco ha ora il frammento con ARTURO_PROVA_IP11, il plugin quello di prima: adotta si ferma.
        senza_forza = esegui(arturo + ["adotta"], env=env3)
        if adotta.returncode != 0 or not intatti or base3 != imp or "già adottate" not in di_nuovo.stdout \
                or dopo_cambio.returncode != 0 or unito3.get("outputStyle") != "Mio" \
                or unito3.get("env", {}).get("ARTURO_PROVA_IP11") != "1" or unito3["env"].get("MIA") != "1" \
                or unito3["permissions"].get("allow") != ["Bash(mio-comando:*)"] or senza_forza.returncode != 1:
            rossi.append(f"IP11 adotta: rc {adotta.returncode}/{dopo_cambio.returncode}/{senza_forza.returncode}, "
                         f"intatti {intatti}, base {base3 == imp}, unito {json.dumps(unito3)[:120]}, "
                         f"{(adotta.stdout + adotta.stderr + dopo_cambio.stderr)[-160:]!r}")

        orsa4 = tmp / "orsa4"
        orsa4.mkdir()
        env4 = {**env, "CLAUDE_CONFIG_DIR": str(orsa4)}
        blocco4 = orsa4 / "data" / "arturo-impostazioni.lock"
        senza_file = esegui(arturo + ["adotta"], env=env4)
        (orsa4 / "settings.json").write_text('{"permissions": {"allow": ["Bash(ls:*)"]}}', encoding="utf-8")
        fermo4 = esegui(arturo + ["adotta"], env=env4)
        scritto4 = blocco4.exists()
        forzato = esegui(arturo + ["adotta", "--forza"], env=env4)
        if senza_file.returncode != 1 or fermo4.returncode != 1 or "regole di blocco" not in fermo4.stderr or scritto4 \
                or forzato.returncode != 0 or not blocco4.exists() or "Restano fuori" not in forzato.stdout:
            rossi.append(f"IP12 regole mancanti: rc {senza_file.returncode}/{fermo4.returncode}/{forzato.returncode}, "
                         f"blocco scritto {scritto4}, {(fermo4.stderr + forzato.stdout)[-200:]!r}")

        orsa5 = tmp / "orsa5"
        orsa5.mkdir()
        env5 = {**env, "CLAUDE_CONFIG_DIR": str(orsa5)}
        doppio = {"permissions": {"deny": blocchi}, "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
            {"type": "command", "command": "python3 ~/.claude/hooks/block-dangerous.py"}]}]}}
        (orsa5 / "settings.json").write_text(json.dumps(doppio), encoding="utf-8")
        fermo5 = esegui(arturo + ["adotta", "--forza"], env=env5)
        if fermo5.returncode != 1 or "due volte" not in fermo5.stderr \
                or (orsa5 / "data" / "arturo-impostazioni.lock").exists():
            rossi.append(f"IP13 hook doppio: rc {fermo5.returncode}, {(fermo5.stdout + fermo5.stderr)[-200:]!r}")

        orsa6 = tmp / "orsa6"
        orsa6.mkdir()
        env6 = {**env, "CLAUDE_CONFIG_DIR": str(orsa6)}
        gia_mio = imp["permissions"]["allow"][0]  # la persona l'aveva già prima di Arturo
        (orsa6 / "settings.json").write_text(json.dumps({"permissions": {"allow": [gia_mio]}}), encoding="utf-8")
        applicato = esegui(arturo + ["applica"], env=env6)
        dati6 = json.loads((orsa6 / "settings.json").read_text(encoding="utf-8"))
        dati6["permissions"]["allow"].append("Bash(mio-dopo:*)")
        (orsa6 / "settings.json").write_text(json.dumps(dati6), encoding="utf-8")
        tolto6 = esegui(arturo + ["togli"], env=env6)
        senza = json.loads((orsa6 / "settings.json").read_text(encoding="utf-8"))
        di_nuovo6 = esegui(arturo + ["togli"], env=env6)
        rimesso6 = esegui(arturo + ["applica"], env=env6)
        dopo6 = json.loads((orsa6 / "settings.json").read_text(encoding="utf-8"))
        permessi = senza.get("permissions") or {}
        if applicato.returncode != 0 or tolto6.returncode != 0 \
                or sorted(permessi.get("allow") or []) != sorted([gia_mio, "Bash(mio-dopo:*)"]) \
                or "defaultMode" in permessi or (senza.get("autoMode") or {}).get("allow") \
                or permessi.get("deny") != imp["permissions"]["deny"] \
                or (senza.get("autoMode") or {}).get("soft_deny") != imp["autoMode"]["soft_deny"] \
                or "statusLine" not in senza or not (orsa6 / "settings.json.prima-di-togli").exists() \
                or "niente da togliere" not in di_nuovo6.stdout or rimesso6.returncode != 0 \
                or not set(imp["permissions"]["allow"]) <= set(dopo6["permissions"]["allow"]) \
                or dopo6["permissions"].get("defaultMode") != imp["permissions"]["defaultMode"] \
                or "Bash(mio-dopo:*)" not in dopo6["permissions"]["allow"]:
            rossi.append(f"IP24 impostazioni togli: rc {applicato.returncode}/{tolto6.returncode}/{rimesso6.returncode}, "
                         f"allow {(permessi.get('allow') or [])[:3]}, defaultMode {permessi.get('defaultMode')!r}, "
                         f"rimesso {dopo6['permissions'].get('defaultMode')!r}, "
                         f"{(tolto6.stdout + tolto6.stderr + rimesso6.stderr)[-200:]!r}")

        orsa7 = tmp / "orsa7"
        orsa7.mkdir()
        env7 = {**env, "CLAUDE_CONFIG_DIR": str(orsa7)}
        file7 = orsa7 / "settings.json"
        mia = {"type": "command", "command": "bash ~/mia-barra.sh", "padding": 0}
        parole = {"mode": "replace", "verbs": ["Penso"]}
        file7.write_text(json.dumps({"statusLine": mia, "language": "english", "outputStyle": "Mio",
                                     "spinnerVerbs": parole}), encoding="utf-8")
        primo7 = esegui(arturo + ["applica"], env=env7)
        dati7 = json.loads(file7.read_text(encoding="utf-8"))
        # Arturo cambia la sua barra in una versione dopo: quella della persona resta.
        altra = dict(imp, statusLine=dict(imp["statusLine"], command=imp["statusLine"]["command"] + " #2"))
        frammento.write_text(json.dumps(altra), encoding="utf-8")
        secondo7 = esegui(arturo + ["applica"], env=env7)
        dopo7 = json.loads(file7.read_text(encoding="utf-8"))
        frammento.write_text(json.dumps(imp), encoding="utf-8")
        presa7 = esegui(arturo + ["applica", "--di-arturo", "statusLine"], env=env7)
        barra7 = json.loads(file7.read_text(encoding="utf-8")).get("statusLine")
        ignota7 = esegui(arturo + ["applica", "--di-arturo", "nonEsiste"], env=env7)
        gruppo7 = esegui(arturo + ["applica", "--di-arturo", "permissions"], env=env7)
        orsa8 = tmp / "orsa8"
        orsa8.mkdir()
        (orsa8 / "settings.json").write_text(json.dumps({"statusLine": {
            "type": "command", "command": "node ~/.claude/hooks/statusline.js"}}), encoding="utf-8")
        vecchia8 = esegui(arturo + ["applica"], env={**env, "CLAUDE_CONFIG_DIR": str(orsa8)})
        barra8 = json.loads((orsa8 / "settings.json").read_text(encoding="utf-8")).get("statusLine")
        controlli = {"rc": primo7.returncode == 0, "barra sua": dati7.get("statusLine") == mia,
                     "lingua sua": dati7.get("language") == "english", "stile suo": dati7.get("outputStyle") == "Mio",
                     "riga TENUTA": "TENUTA: statusLine" in primo7.stdout,
                     "parole d'attesa sue": dati7.get("spinnerVerbs") == parole == dopo7.get("spinnerVerbs"),
                     "regole di blocco": (dati7.get("permissions") or {}).get("deny") == imp["permissions"]["deny"],
                     "versione dopo": secondo7.returncode == 0 and dopo7.get("statusLine") == mia,
                     "--di-arturo": presa7.returncode == 0 and barra7 == imp["statusLine"],
                     "voce ignota": ignota7.returncode == 1 and gruppo7.returncode == 1,
                     "barra vecchia di Arturo": vecchia8.returncode == 0 and barra8 == imp["statusLine"]}
        if not all(controlli.values()):
            rossi.append(f"IP25 preferenze della persona: {[k for k, v in controlli.items() if not v]}, "
                         f"{(primo7.stdout[-100:] + primo7.stderr + presa7.stderr + vecchia8.stderr)[-240:]!r}")
    frammento = pacchetto / "impostazioni" / "arturo.json"
    imp = json.loads(frammento.read_text(encoding="utf-8"))
    for caso, controllo in (("IP26", ip26), ("IP27", ip27), ("IP28", ip28), ("IP29", ip29),
                            ("IP30", ip30), ("IP31", functools.partial(ip31, repo)), ("IP32", ip32)):
        if solo in A_PARTE and caso != solo:
            continue
        try:
            controllo(Pacchetto(pacchetto, tmp / caso, imp))
        except (AssertionError, OSError, ValueError, KeyError, AttributeError) as e:
            rossi.append(f"{caso} {type(e).__name__}: {str(e)[:300]}")
        finally:
            frammento.write_text(json.dumps(imp), encoding="utf-8")


class Pacchetto:
    """Il plugin generato e una cartella dove ogni prova ha le sue Orse."""

    def __init__(self, codice: Path, base: Path, imp: dict):
        self.codice, self.base, self.imp = codice, base, imp
        base.mkdir()

    def orsa(self, nome: str, settings=None, **file) -> Path:
        cartella = self.base / nome
        (cartella / "data").mkdir(parents=True)
        if settings is not None:
            (cartella / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
        for rel, dati in file.items():
            (cartella / rel).write_text(json.dumps(dati), encoding="utf-8")
        return cartella

    def env(self, orsa: Path) -> dict:
        env = {**os.environ, "CLAUDE_CONFIG_DIR": str(orsa), "ARTURO_TELEMETRIA": "0", "ARTURO_ALTRE_SESSIONI": "0",
               "HOME": str(self.base), "USERPROFILE": str(self.base)}
        for variabile in ("CLAUDE_PLUGIN_ROOT", "ARTURO_CODICE", "ARTURO_RADICE"):
            env.pop(variabile, None)
        return env

    def arturo(self, orsa: Path, *argomenti, **altro):
        return esegui([sys.executable, str(self.codice / "bin" / "arturo"), *argomenti],
                      env=dict(self.env(orsa), **altro), stdin=subprocess.DEVNULL)

    def frammento(self, dati: dict) -> None:
        (self.codice / "impostazioni" / "arturo.json").write_text(json.dumps(dati), encoding="utf-8")


def dati_di(orsa: Path, nome: str = "settings.json") -> dict:
    f = orsa / nome
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


BLOCCO = "data/arturo-impostazioni.lock"


def larghi(settings: dict) -> tuple:
    permessi = settings.get("permissions") or {}
    return permessi.get("allow") or [], permessi.get("defaultMode"), (settings.get("autoMode") or {}).get("allow")


def ip26(p: Pacchetto) -> None:
    allow = p.imp["permissions"]["allow"]
    con_mio = json.loads(json.dumps(p.imp))
    con_mio["permissions"]["allow"].append("Bash(mio:*)")
    migrata = p.orsa("migrata", con_mio)
    (migrata / "settings.json.prima-di-arturo").write_text(json.dumps(con_mio), encoding="utf-8")
    (migrata / BLOCCO).write_text(json.dumps({"versione": "0.2.30", "frammento": p.imp, "migrato": True}), encoding="utf-8")
    vuota = p.orsa("vuota")
    assert p.arturo(vuota, "impostazioni", "applica").returncode == 0, "applica senza settings.json non riesce"
    dopo = json.loads(json.dumps(p.imp))
    dopo["permissions"]["allow"] += ["Bash(nuovo-di-arturo:*)", "Bash(mio:*)"]
    p.frammento(dopo)
    for orsa, resta in ((migrata, ["Bash(mio:*)"]), (vuota, [])):
        r = p.arturo(orsa, "impostazioni", "applica")
        assert r.returncode == 0 and "Bash(nuovo-di-arturo:*)" in larghi(dati_di(orsa))[0], \
            f"{orsa.name}: l'aggiornamento non arriva: {r.stderr[-200:]}"
        assert (orsa / "settings.json.prima-di-arturo").exists(), f"{orsa.name}: manca la copia che ingannava togli"
        r = p.arturo(orsa, "impostazioni", "togli")
        assert larghi(dati_di(orsa)) == (resta, None, None), \
            f"{orsa.name}: dopo togli restano {len(larghi(dati_di(orsa))[0])} allow, {larghi(dati_di(orsa))[1]}: {r.stdout[-120:]}"
    # Un blocco scritto prima del 13/12/2026, senza gia: vale la copia di prima, se è nata prima.
    vecchia = p.orsa("vecchia", p.imp)
    (vecchia / "settings.json.prima-di-arturo").write_text(json.dumps({"permissions": {"allow": allow[:1]}}), encoding="utf-8")
    (vecchia / BLOCCO).write_text(json.dumps({"versione": "0.2.30", "frammento": p.imp}), encoding="utf-8")
    p.arturo(vecchia, "impostazioni", "togli")
    assert larghi(dati_di(vecchia)) == (allow[:1], None, None), f"blocco vecchio: {larghi(dati_di(vecchia))[0][:3]}"
    senza = p.orsa("senza", p.imp)
    p.arturo(senza, "impostazioni", "togli")
    assert larghi(dati_di(senza)) == ([], None, None), "senza il blocco togli lascia i permessi di Arturo"
    # Adottate: tutto quello che c'è è della persona.
    sue = p.orsa("sue", p.imp)
    assert p.arturo(sue, "impostazioni", "adotta").returncode == 0, "adotta non riesce"
    p.arturo(sue, "impostazioni", "togli")
    assert larghi(dati_di(sue))[0] == allow, "togli porta via le voci di chi ha adottato"


# Lancia impostazioni.py con la scrittura numero N che fallisce per disco pieno.
DISCO_PIENO = """import runpy, sys
sys.argv = sys.argv[1:]
rotta, file = int(sys.argv.pop(0)), sys.argv[0]
import os
vera, conta = os.replace, [0]
def replace(a, b):
    conta[0] += 1
    if conta[0] >= rotta:
        raise OSError(28, "No space left on device")
    vera(a, b)
os.replace = replace
runpy.run_path(file, run_name="__main__")
"""


def ip27(p: Pacchetto) -> None:
    lancio = p.base / "disco_pieno.py"
    lancio.write_text(DISCO_PIENO, encoding="utf-8")

    def pieno(orsa: Path, rotta: int, azione: str):
        r = esegui([sys.executable, str(lancio), str(rotta), str(p.codice / "bin" / "impostazioni.py"), azione],
                   env=p.env(orsa))
        assert r.returncode == 1 and "Traceback" not in r.stderr, \
            f"scrittura {rotta} fallita: rc {r.returncode}, {r.stderr[-200:]}"

    mio = p.imp["permissions"]["allow"][0]
    for seguito in ("togli", "applica"):
        orsa = p.orsa("fra-" + seguito, {"permissions": {"allow": [mio]}})
        pieno(orsa, 3, "applica")  # 1 il blocco in corso, 2 settings.json, 3 il blocco definitivo
        assert larghi(dati_di(orsa))[1] == "auto", "la prova non si ferma dopo settings.json"
        r = p.arturo(orsa, "impostazioni", seguito)
        assert r.returncode == 0, f"{seguito} dopo il disco pieno: {r.stderr[-200:]}"
        if seguito == "applica":
            assert dati_di(orsa, BLOCCO).get("frammento") == p.imp and "in_corso" not in dati_di(orsa, BLOCCO), \
                "il blocco resta a metà dopo un applica riuscito"
            p.arturo(orsa, "impostazioni", "togli")
        assert larghi(dati_di(orsa)) == ([mio], None, None), \
            f"{seguito}: togli dopo il disco pieno lascia {len(larghi(dati_di(orsa))[0])} allow"
    prima = {"permissions": {"allow": [mio]}}
    orsa = p.orsa("settings", prima)
    pieno(orsa, 2, "applica")
    assert dati_di(orsa) == prima and not (orsa / BLOCCO).exists(), "settings.json non scritto, e il blocco dice di sì"
    # Il computer spento fra le due scritture: il blocco in corso c'è, settings.json è ancora quello di prima.
    spenta = p.orsa("spenta", prima)
    (spenta / BLOCCO).write_text(json.dumps({"versione": "x", "frammento": p.imp, "in_corso": {"frammento": {}},
                                             "gia": prima}), encoding="utf-8")
    assert p.arturo(spenta, "impostazioni", "applica").returncode == 0, "applica dopo lo spegnimento non riesce"
    assert dati_di(spenta)["permissions"].get("deny") == p.imp["permissions"]["deny"], \
        "dopo lo spegnimento le regole di blocco non arrivano più"


def ip28(p: Pacchetto) -> None:
    mia = {"enabled": True, "excludedCommands": ["mio *"], "filesystem": {"allowWrite": ["/tmp/mio"]}}
    for nome, di_prima in (("sua", {"sandbox": mia}), ("di-arturo", {})):
        orsa = p.orsa(nome, di_prima)
        assert p.arturo(orsa, "impostazioni", "applica").returncode == 0, "applica non riesce"
        accesa = esegui([sys.executable, str(p.codice / "bin" / "arturo"), "sandbox", "accendi"], env=p.env(orsa))
        if sys.platform == "win32":  # lì accendi non scrive niente: si scrive come farebbe sul Mac
            sys.path.insert(0, str(p.codice / "bin"))
            modulo = carica(p.codice / "bin" / "sandbox.py")
            nuovi, aggiunte = modulo.aggiungi(dati_di(orsa))
            (orsa / "settings.json").write_text(json.dumps(nuovi), encoding="utf-8")
            (orsa / "data" / "arturo-sandbox.json").write_text(json.dumps({"aggiunte": aggiunte}), encoding="utf-8")
        assert accesa.returncode == 0 and "git push *" in dati_di(orsa)["sandbox"]["excludedCommands"], "sandbox non scritta"
        r = p.arturo(orsa, "impostazioni", "togli")
        dopo = dati_di(orsa).get("sandbox") or {}
        if nome == "sua":
            assert dopo.get("excludedCommands") == ["mio *"] and dopo.get("filesystem") == mia["filesystem"] \
                and "network" not in dopo and dopo.get("enabled") is True, f"restano le eccezioni di Arturo: {str(dopo)[:200]}"
            assert dopo.get("credentials"), "togli porta via anche le chiavi chiuse"
        else:
            assert dopo.get("enabled") is True and "git push *" in dopo["excludedCommands"], "togli rompe la sandbox di Arturo"
            assert "arturo sandbox spegni" in r.stdout, f"togli non dice che la sandbox resta: {r.stdout[-200:]}"


def ip29(p: Pacchetto) -> None:
    registro = p.base / "chiamate.txt"
    claude = p.base / ("claude.cmd" if os.name == "nt" else "claude")
    claude.write_text(f'@echo %*>>"{registro}"\r\n@exit /b %ESITO_FINTO%\r\n' if os.name == "nt" else
                      f'#!/bin/sh\necho "$@" >> "{registro}"\nexit "$ESITO_FINTO"\n', encoding="utf-8")
    claude.chmod(0o755)
    mie = {"model": "opus", "language": "english", "permissions": {"allow": [p.imp["permissions"]["allow"][0]],
                                                                    "defaultMode": "plan"}}
    orsa = p.orsa("via", mie)
    (orsa / "plugins").mkdir()
    (orsa / "plugins" / "installed_plugins.json").write_text(json.dumps({"plugins": {"arturo@arturo": [
        {"scope": "user", "installPath": str(p.codice)}]}}), encoding="utf-8")
    (orsa / "plugins" / "known_marketplaces.json").write_text('{"arturo": {}}', encoding="utf-8")
    assert p.arturo(orsa, "impostazioni", "applica", "--di-arturo", "permissions.defaultMode").returncode == 0, "applica"
    dati = dati_di(orsa)
    dati["permissions"]["allow"].append("Bash(dopo:*)")
    dati["cleanupPeriodDays"] = 7
    (orsa / "settings.json").write_text(json.dumps(dati), encoding="utf-8")
    esegui([sys.executable, str(p.codice / "bin" / "arturo"), "sandbox", "accendi"], env=p.env(orsa))
    intatto = dati_di(orsa)
    finto = {"ARTURO_CLAUDE": str(claude), "ESITO_FINTO": "0"}
    r = p.arturo(orsa, "lascia", "--prova", **finto)
    assert r.returncode == 0 and dati_di(orsa) == intatto and not registro.exists(), f"--prova cambia qualcosa: {r.stderr[-200:]}"
    r = p.arturo(orsa, "lascia", "--si", **dict(finto, ARTURO_ALTRE_SESSIONI="1"))
    assert r.returncode == 1 and dati_di(orsa) == intatto and not registro.exists(), "parte con una sessione aperta"
    r = p.arturo(orsa, "lascia", **finto)
    assert r.returncode == 1 and dati_di(orsa) == intatto, "senza conferma e senza terminale va avanti"
    r = p.arturo(orsa, "lascia", "--si", **dict(finto, ESITO_FINTO="1"))
    assert r.returncode == 1 and "claude plugin uninstall arturo@arturo" in r.stderr, f"CLI fallita: {r.returncode} {r.stderr[-200:]}"
    attesi = {"model": "opus", "language": "english", "cleanupPeriodDays": 7,
              "permissions": {"allow": [mie["permissions"]["allow"][0], "Bash(dopo:*)"], "defaultMode": "plan"}}
    dopo = dati_di(orsa)
    assert dopo == attesi, f"settings dopo lascia: {json.dumps(dopo, ensure_ascii=False)[:280]}"
    assert dati_di(orsa, "settings.json.prima-di-lasciare") == intatto, "manca la copia di prima"
    assert not (orsa / BLOCCO).exists() and not (orsa / "data" / "arturo-sandbox.json").exists(), "restano i registri"
    registro.unlink()
    r = p.arturo(orsa, "lascia", "--si", **finto)
    chiamate = [x.strip() for x in registro.read_text(encoding="utf-8").splitlines()]
    assert r.returncode == 0 and "FATTO" in r.stdout and dati_di(orsa) == attesi, f"secondo giro: {r.stderr[-200:]}"
    assert chiamate == ["plugin uninstall arturo@arturo", "plugin marketplace remove arturo"], f"chiamate {chiamate}"
    # Coi registri dei plugin rotti non si sa se Arturo c'è: si prova a toglierlo, e non si dice FATTO (#7598, 16/12/2026).
    for rotto in ("installed_plugins.json", "known_marketplaces.json"):
        for nome in ("installed_plugins.json", "known_marketplaces.json"):
            (orsa / "plugins" / nome).write_text('{"plugins": {' if nome == rotto else "{}", encoding="utf-8")
        registro.unlink(missing_ok=True)
        r = p.arturo(orsa, "lascia", "--si", **finto)
        chiamate = registro.read_text(encoding="utf-8") if registro.exists() else ""
        assert r.returncode == 1 and "FATTO" not in r.stdout and rotto in r.stderr and "arturo" in chiamate, \
            f"registro {rotto} rotto: rc {r.returncode} {r.stdout[-160:]!r} {r.stderr[-300:]!r} chiamate {chiamate!r}"


# Un percorso del codice che la shell spezza su uno spazio: dopo uno spazio o un segno di shell, senza virgolette.
NUDO = re.compile(r"(?:^|[\s(;&|=])(?:\$\{CLAUDE_PLUGIN_ROOT\}|\$ARTURO_CODICE)/")


def ip30(p: Pacchetto) -> None:
    nudi = []
    for md in [*(p.codice / "skills").rglob("*.md"), *(p.codice / "shared").rglob("*.md")]:
        for blocco in re.findall(r"^[ \t]*```(?:bash|sh)\n(.*?)^[ \t]*```", md.read_text(encoding="utf-8"), re.M | re.S):
            nudi += [f"{md.parent.name}/{md.name}: {r.strip()[:70]}" for r in blocco.splitlines()
                     if NUDO.search(r.split(" # ")[0])]
    assert not nudi, f"percorsi senza virgolette: {len(nudi)}, {nudi[:2]}"
    setup = p.codice / "skills" / "setup" / "SKILL.md"
    in_linea = re.findall(r"`(python3 [^`]*)`", setup.read_text(encoding="utf-8"))
    assert in_linea and not [c for c in in_linea if NUDO.search(c)], "comandi fra backtick senza virgolette in /setup"
    lontano = p.base / "config con spazi è" / "plugin"
    shutil.copytree(p.codice, lontano)
    orsa = p.orsa("spazi", {})
    visto = esegui([BASH, "-c", 'cd "$1" && pwd', "_", str(lontano)]).stdout.strip()
    blocco = blocco_bash(setup, "## FASE 0").replace("${CLAUDE_PLUGIN_ROOT}", visto)
    r = esegui([BASH, "-c", blocco], cwd=p.base, env=p.env(orsa), stdin=subprocess.DEVNULL)
    assert "voci da cambiare" in r.stdout and "can't open file" not in r.stderr, \
        f"/setup da una cartella con spazi: {(r.stdout + r.stderr)[-240:]!r}"


def ip31(repo: Path, p: Pacchetto) -> None:
    def genera(dest):
        return esegui([sys.executable, "-B", str(repo / "bin" / "impacchetta.py"), "--uscita", str(dest)])

    for nome, meta in (("altro", {"name": "altro"}), ("senza-manifest", {"name": "arturo"})):
        dest = p.base / nome
        (dest / ".claude-plugin").mkdir(parents=True)
        (dest / ".claude-plugin" / "plugin.json").write_text(json.dumps(meta), encoding="utf-8")
        (dest / "lavoro.txt").write_text("mio\n", encoding="utf-8")
        r = genera(dest)
        assert r.returncode != 0 and (dest / "lavoro.txt").exists(), f"cancella il plugin {nome}: {r.stdout[-120:]!r}"
    mio = p.base / "mio"
    shutil.copytree(p.codice, mio)
    (mio / "vecchio.txt").write_text("x\n", encoding="utf-8")
    r = genera(mio)
    assert r.returncode == 0 and not (mio / "vecchio.txt").exists(), f"non si rigenera: {(r.stdout + r.stderr)[-200:]!r}"


def ip32(p: Pacchetto) -> None:
    r = p.arturo(p.orsa("nuova"), "impostazioni", "stato")
    permessi = p.imp["permissions"]
    mancano = [v for k in ("allow", "ask", "deny") for v in permessi[k] if v not in r.stdout]
    assert r.returncode == 0 and not mancano, f"l'anteprima nasconde {len(mancano)} permessi: {mancano[:3]}"
    for frase in ("senza chiederti il sì", "Claude non lo può fare", "-> auto", "caratteri)"):
        assert frase in r.stdout, f"manca {frase!r} nell'anteprima"


# (caso, file, testo giusto, testo rotto): ogni veleno toglie la riga che il caso sorveglia.
VELENI = [
    ("IP02", "bin/impacchetta.py", 'testa = f"name: {nome}\\n" + testa', "pass"),
    ("IP02", "bin/impacchetta.py", 'CHIAMATI_DAL_MODELLO = ("fine", "segnala", "diagnosi", "creaskill", "voce")',
     "CHIAMATI_DAL_MODELLO = ()"),
    ("IP22", "bin/impacchetta.py", 'CHIAMATI_DAL_MODELLO = ("fine", "segnala", "diagnosi", "creaskill", "voce")',
     'CHIAMATI_DAL_MODELLO = ("fine", "segnala", "diagnosi", "voce")'),
    ("IP22", "shared/inizio-risposta.md", "`~/.claude/commands/creaskill.md` e seguilo", "`/creaskill` e seguilo"),
    ("IP03", "bin/impacchetta.py", """r'"${CLAUDE_PLUGIN_ROOT}/\\1"'""", """r'${CLAUDE_PLUGIN_ROOT}/\\1'"""),
    ("IP04", "bin/impacchetta.py", 'resto["outputStyle"] = f"{NOME}:{stile}"', "pass"),
    ("IP06", "bin/impostazioni.py", "    sospese = conflitti(unisci, base, nostro, loro)\n", "    sospese = []\n"),
    ("IP25", "bin/impostazioni.py", "    base, nostro, c.tenute = preferenze(unisci, base, nostro, loro)\n", "    c.tenute = []\n"),
    ("IP25", "bin/impostazioni.py", "                nostro[k] = suo\n", "                tenute.append(k)\n"),
    ("IP25", "bin/impostazioni.py", '        if k == "spinnerVerbs" and suo', "        if False and suo"),
    ("IP07", "hooks/session-start.sh", '|| printf \'%s\' "$_codice_nativo" > "$ORSA_RADICE/arturo/radice"', "|| true"),
    ("IP08", "bin/impacchetta.py", '        dati_hooks["modules"] = [f"../skills/{NOME}/hooks/register.tsx"]', "        pass"),
    ("IP09", "hooks/metodo.sh", '[[ "$entrata" =~ \\"source\\"', '[[ "$entrata" =~ \\"nessuna\\"'),
    ("IP09", "bin/impacchetta.py", '{"matcher": MATCHER_METODO, "hooks"', '{"hooks"'),
    ("IP09", "hooks/metodo.sh", 'printf \'%s\\n\' "${testo//\\$ARTURO_CODICE/$CODICE}"', 'printf \'%s\\n\' "$testo"'),
    ("IP10", "bin/impostazioni.py", "                if any(u in registrati for u in usati):", "                if False:"),
    ("IP15", "bin/sync-config.sh", '!= "$(cd "$ORSA" 2>/dev/null && pwd -P)" ] && PLUGIN=1', '] && PLUGIN=0'),
    ("IP16", "bin/impacchetta.py", 'elif relativo.parts[0] in ("skills", "shared", "agents", "kit") and RELATIVO.search(riga):',
     "elif False:"),
    ("IP17", "commands/creaskill.md", ' "${ARTURO_CODICE:-$HOME/.claude}/skills/$NOME"; do', "; do"),
    ("IP17", "bin/impacchetta.py", '(?!commands/\\")", radice_codice', '", radice_codice'),
    ("IP18", "bin/identita-git.sh", 'git -C "$CARTELLA" config user.name "${NOME:-$INDIRIZZO}" && git -C "$CARTELLA" config user.email "$INDIRIZZO" ;;',
     "true ;;"),
    ("IP18", "bin/migra.py", "    file.parent.mkdir(parents=True, exist_ok=True)\n    for chiave", "    return\n    for chiave"),
    ("IP21", "bin/identita-git.sh", '      if [ -n "$AUTO" ]; then', '      if false; then'),
    ("IP21", "bin/identita-git.sh", 'NOME="$(leggi name)"; INDIRIZZO="$(leggi email)"',
     'NOME="$(leggi name)"; EMAIL="$(leggi email)"; INDIRIZZO="$EMAIL"'),
    ("IP21", "shared/fine-completo.md", "Se lo script stampa `AVVISO`", "Se lo script stampa qualcosa"),
    ("IP21", "shared/inizio-casi.md", "Se lo script stampa `AVVISO`", "Se lo script stampa qualcosa"),
    ("IP19", "output-styles/conciso.md", "vale la regola di `~/.claude/shared/metodo.md` (Autonomia), senza copie qui.",
     "cerca un'altra via (`~/.claude/shared/metodo.md` (Autonomia)). L'eccezione è il classificatore della modalità auto."),
    ("IP19", "shared/metodo.md", "L'eccezione è il classificatore della modalità auto, quando ferma un passo che la persona ha già approvato: lì non cercare un'altra via, prepara un solo comando da lanciare con `!`.", ""),
    ("IP20", "hooks/subagent-memory-context.py", '"cerca prima di agire: " + radici.comando_arturo() + " memoria cerca \\"parole chiave\\" "',
     '"cerca prima di agire: python3 ~/.claude/scripts/melchior_recall.py \\"parole chiave\\" "'),
    ("IP14", "skills/system-audit/audit.sh", 'CODICE="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." 2>/dev/null && pwd)"', 'CODICE="$CLAUDE_DIR"'),
    ("IP11", "bin/impostazioni.py", '_scrivi(blocco_file, dict(nuovo, spente=spente) if spente else nuovo)',
     '_scrivi(orsa() / "settings.json", dict(nuovo, spente=spente) if spente else nuovo)'),
    ("IP12", "bin/impostazioni.py", "    if mancano and not forza:\n", "    if False:\n"),
    ("IP13", "bin/impostazioni.py", "    trovati = doppi(settings)\n", "    trovati = []\n"),
    ("IP23", "bin/impacchetta.py", '\n        "data/transito.paths"]', "]"),
    ("IP24", "bin/impostazioni.py", 'LARGHI = (("permissions", "allow"), ("permissions", "defaultMode"), ', "LARGHI = ("),
    ("IP24", "bin/impostazioni.py", "            mie = gia if isinstance(gia, list) else []\n", "            mie = []\n"),
    ("IP24", "bin/impostazioni.py", "    scrivi_coppia(radice, nuovi, dict(blocco, frammento=base, gia=gia), blocco_prima)\n",
     "    _scrivi(settings_file, nuovi)\n"),
    ("IP26", "bin/impostazioni.py", "                    gia=gia_persona)\n", "                    )\n"),
    ("IP26", "bin/impostazioni.py", "    return 2 * sum(x in miei for x in suoi) > len(suoi)\n", "    return False\n"),
    ("IP27", "bin/impostazioni.py", '        _scrivi(file, dict(blocco, in_corso={k: prima[k] for k in ("frammento", "spente") if prima.get(k)}))\n', ""),
    ("IP27", "bin/impostazioni.py", "                    file.unlink()\n", "                    pass\n"),
    ("IP27", "bin/impostazioni.py", "    blocco = ripreso(c.blocco_prima, attuale)\n",
     '    blocco = {k: v for k, v in c.blocco_prima.items() if k != "in_corso"}\n'),
    ("IP28", "bin/impostazioni.py", "    nuovi, restano = sandbox.senza_aperture(nuovi, registro)\n", "    restano = registro\n"),
    ("IP28", "bin/sandbox.py", 'if not via or any(v["via"] == ["enabled"] for v in aggiunte):', "if not via:"),
    ("IP29", "bin/lascia.py", "    vie = [via for via, _ in impostazioni._foglie(base)]\n", "    vie = impostazioni.LARGHI\n"),
    ("IP29", "bin/lascia.py", "    aperte = aggiornamenti.processi_claude()\n", "    aperte = 0\n"),
    ("IP29", "bin/lascia.py", "        return not isinstance(json.loads(f.read_text(encoding=\"utf-8-sig\")), dict)\n", "        return False\n"),
    ("IP29", "bin/lascia.py", "    if da_rifare:\n        problemi", "    if False:\n        problemi"),
    ("IP30", "bin/impacchetta.py", "cita(riscrivi(prima, radice_codice, skill), radice_codice)",
     "riscrivi(prima, radice_codice, skill)"),
    ("IP31", "bin/impacchetta.py", ' and dati.get("name") == nome and (meta / "MANIFEST").is_file()', ""),
    ("IP31", "bin/impacchetta.py", ' and (meta / "MANIFEST").is_file()', ""),
    ("IP32", "bin/impostazioni.py", '" · ".join(_corta(x) for x in voci)', '" · ".join(_corta(x) for x in voci)[:60]'),
]


def carica(percorso: Path):
    spec = importlib.util.spec_from_file_location(percorso.stem.replace("-", "_"), percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def mod_impacchetta(repo: Path):
    return carica(repo / "bin" / "impacchetta.py")


NOME_AUTOMATICO = "Utente Computer"


def identita_senza_email() -> bool:
    """Git ricava un'identità automatica anche senza EMAIL: sul Mac, dove il nome del computer ha un dominio
    (.local). Lì il veleno di IP21 su EMAIL non ha cosa rompere: attacca dove Git la rifiuta, come su Windows."""
    with tempfile.TemporaryDirectory() as tmp:
        env = {k: v for k, v in os.environ.items() if k not in ("EMAIL", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL")}
        # Lo stesso nome del caso: qui conta solo se Git ricava l'indirizzo.
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME=NOME_AUTOMATICO)
        subprocess.run(["git", "init", "-q", tmp], capture_output=True, env=env)
        r = subprocess.run(["git", "-C", tmp, "var", "GIT_AUTHOR_IDENT"], capture_output=True, env=env)
        return r.returncode == 0


def veleno_uno(repo: str, i: int) -> "tuple[str, str, bool]":
    """Il veleno i: (caso, riga, morde), con riga "SALTO" se qui non ha cosa rompere. Gira in un processo suo."""
    caso, rel, giusto, rotto = VELENI[i]
    if 'EMAIL="$(leggi email)"' in rotto and identita_senza_email():
        return caso, "SALTO", True
    with tempfile.TemporaryDirectory() as tmp:
        copia = Path(tmp) / "repo"
        shutil.copytree(repo, copia, ignore=shutil.ignore_patterns(".git", "__pycache__", "node_modules", "tests"))
        testo = (copia / rel).read_text(encoding="utf-8")
        assert testo.count(giusto) == 1, f"veleno {caso}: il testo da rompere non c'è più in {rel}"
        (copia / rel).write_text(testo.replace(giusto, rotto), encoding="utf-8")
        rossi = prova(copia, solo=caso)
    codici = [r.split()[0] for r in rossi]
    if caso not in codici:
        return caso, f"VELENO {caso} NON ATTACCA: rossi {codici}", False
    return caso, f"VELENO {caso} ROSSO: {next(r for r in rossi if r.startswith(caso))[:120]}", True


def avvelena(repo: Path) -> int:
    from veleni_paralleli import in_parallelo  # noqa: PLC0415 - le copie rotte in più processi (1/12/2026)
    esiti = []
    for caso, riga, morde in in_parallelo(functools.partial(veleno_uno, str(repo)), len(VELENI)):
        if riga == "SALTO":
            from salti_windows import dichiara  # noqa: PLC0415
            dichiara(f"veleno {caso} (EMAIL)", "qui Git ricava l'identità anche senza EMAIL, il veleno non ha cosa rompere")
            esiti.append(caso)
            continue
        print(riga)
        if not morde:
            return 1
        esiti.append(caso)
    print(f"VELENI_ROSSI={','.join(esiti)} veleni={len(VELENI)}")
    return 0 if len(esiti) == len(VELENI) else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--baseline-ref")
    parser.add_argument("--avvelena", action="store_true")
    argomenti = parser.parse_args()
    if argomenti.avvelena:
        return avvelena(Path(argomenti.repo))
    rossi = prova(Path(argomenti.repo))
    if argomenti.baseline_ref:
        codici = [r.split()[0] for r in rossi]
        assert codici == DISCRIMINANTI, f"baseline non discriminante: rossi {codici}, attesi {DISCRIMINANTI}"
        print(f"BASELINE_DISCRIMINANTE={','.join(codici)}")
        return 0
    for r in rossi:
        print("ROSSO", r)
    print(f"impacchetta: {len(CASI) - len(rossi)}/{len(CASI)} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
