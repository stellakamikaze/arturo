#!/usr/bin/env python3
"""Genera il plugin di Arturo dal repository, senza toccare il repository (strati F2, docs/prove-plugin.md).

Il repository resta installabile come clone in ~/.claude (per chi l'ha installato così, fino a F4). Questo script
ne ricava una cartella pronta per Claude Code come plugin:

  .claude-plugin/plugin.json      nome, versione (dal tag), descrizione
  .claude-plugin/marketplace.json il marketplace: Arturo (sorgente "./"), che porta anche il suo mod
  hooks/hooks.json                gli hook di settings.json, coi percorsi in ${CLAUDE_PLUGIN_ROOT}, e il modulo
                                  del mod (skills/arturo/hooks/register.tsx) sotto "modules"
  impostazioni/arturo.json        il resto di settings.json: lo applica /setup col file di blocco
  skills/<comando>/SKILL.md       ogni commands/<comando>.md, con name: (il nome resta senza prefisso)
  workflows/<nome>.workflow.js    i workflow salvati: Claude Code li carica da qui col nome arturo:<nome>
  kit/<nome>/                     i kit di `arturo kit`: Claude Code non li carica da qui, li copia bin/kit.py
  .gitattributes                  "* -text": il ramo plugin si scarica senza riscrivere gli a capo
  .claude-plugin/MANIFEST         sha256 e percorso di ogni file (strati F3, hooks/fiducia.py); con --firma
                                  anche MANIFEST.sig, firmato con la chiave dei rilasci

Nei testi un percorso al codice (~/.claude/bin, hooks, shared...) diventa ${CLAUDE_PLUGIN_ROOT}/...
dove Claude Code lo sostituisce (skill), $ARTURO_CODICE/... altrove: l'avvio lo esporta nel Bash.
I percorsi ai dati della persona (~/.claude/data, personale, CLAUDE.md, session-env) restano: sono l'Orsa.

  python3 bin/impacchetta.py --uscita DIR [--versione v0.2.0] [--firma CHIAVE]
                                                con --firma il pacchetto nasce dal tag --versione (git archive),
                                                non dall'albero di lavoro
  python3 bin/impacchetta.py --verifica DIR [--firmato]
                                                il pacchetto rispetta il contratto (rc 1 se no); --firmato
                                                vuole anche MANIFEST.sig
  python3 bin/impacchetta.py --catalogo DIR --tag plugin-v0.3.0 --sha SHA [--repo stellakamikaze/arturo]
                             [--tag-grafica grafica-v0.3.0 --sha-grafica SHA]
                                                il catalogo pubblicato (ramo catalogo): Arturo fissato allo
                                                sha del tag firmato (strati F3), e accanto arturo-grafica. Senza
                                                le due opzioni resta la grafica che il catalogo ha già

Le skill di SKILL_GRAFICA (hooks/radici.py) non entrano nel plugin di Arturo: escono in arturo-grafica, un plugin a
parte (#7545). `--plugin grafica` con --uscita genera quello.
"""
from __future__ import annotations

import argparse
import json
import re
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE / "hooks"))
import fiducia  # noqa: E402
from radici import PLUGIN_GRAFICA, SKILL_GRAFICA  # noqa: E402
NOME = "arturo"
# Cosa entra nel plugin. Restano fuori: tests (si girano sul repository), server (il Worker della
# telemetria, si pubblica a parte), settings.json (diventa hooks.json più impostazioni/arturo.json).
# workflows: i workflow salvati del tool Workflow (19/12/2026, #7682). Claude Code legge solo il primo livello
# della cartella, e il nome viene dal campo meta.name dello script.
CARTELLE = ["agents", "bin", "docs", "firme", "hooks", "kit", "output-styles", "scripts", "shared", "skills", "tools",
            "workflows"]
# data/transito.paths: l'elenco dei path del ramo sync, che bin/sync_transito.py legge accanto a sé (0.2.24 non
# l'aveva, e lo script installato non trovava nessun path di transito: #6621, 24/11/2026).
FILE = ["LICENSE", "NOVITA.md", "PRODUCT.md", "README.md", "ROADMAP.md", "SECURITY.md", "VERSIONI.md", "package.json",
        "data/transito.paths"]
IGNORA = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store", "node_modules")
# Cartelle e file di ~/.claude che nel clone sono codice di Arturo e nel plugin stanno nella sua cartella.
# output-styles resta fuori: nei testi ~/.claude/output-styles/ è la cartella degli stili della persona
# (review del 7/11/2026, finding 78).
CODICE = ("bin", "hooks", "shared", "tools", "scripts", "docs", "firme", "agents", "kit",
          "commands", "tests", "NOVITA.md", "README.md", "VERSIONI.md")
# Un rimando a shared/ o docs/ senza ~/.claude davanti il pacchetto non lo riscrive: col plugin non si trova
# (finding 77). Vale tra i backtick, dove un testo dà un percorso da aprire.
RELATIVO = re.compile(r"(?<![\w/~$}.-])`(?:shared|docs)/[\w.-]")
METODO = 'bash "${CLAUDE_PLUGIN_ROOT}/hooks/metodo.sh"'
MATCHER_METODO = "startup|clear|compact"
# I comandi che lancia anche Claude, come nel clone: /fine --rotazione dopo l'avviso del contesto (commands/fine.md),
# /segnala da /fine FASE 4, /diagnosi da /inizio FASE 6, /creaskill dal metodo, dall'intervista e da /setup
# FASE 10 (21/11/2026, #6277), /voce dallo spazio voce, da humanizer e da /setup FASE 10
# (27/11/2026, #6815). Gli altri li lancia solo la persona (review del 7/11/2026, finding 74: con
# disable-model-invocation il giro della rotazione col plugin non partiva).
CHIAMATI_DAL_MODELLO = ("fine", "segnala", "diagnosi", "creaskill", "voce")
TAG_PLUGIN = re.compile(r"plugin-v\d{1,4}\.\d{1,4}\.\d{1,6}")
TAG_GRAFICA = re.compile(r"grafica-v\d{1,4}\.\d{1,4}\.\d{1,6}")
DESCRIZIONE_GRAFICA = ("La grafica di Arturo: diagram-design per diagrammi e grafici, anatomy per le figure isometriche. "
                       "Si accende e si spegne con arturo aggiunte.")
VARIANTI_HOME = (r"~/\.claude", r"\$HOME/\.claude", r"\$\{HOME\}/\.claude", r"\$\{ARTURO_CODICE:-\$HOME/\.claude\}")


def versione_da_git() -> str:
    try:
        # Solo i rilasci numerati (dal 3/11/2026): "v0.2.0", o "v0.2.0-8-gabc1234" su una copia di sviluppo.
        return subprocess.run(["git", "-C", str(RADICE), "describe", "--tags", "--always", "--match", "v[0-9]*.[0-9]*.[0-9]*"],
                              capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "0.0.0-sviluppo"


def skill_di_arturo() -> set[str]:
    nomi = {p.name for p in (RADICE / "skills").iterdir() if p.is_dir() and p.name not in SKILL_GRAFICA}
    return nomi | {p.stem for p in (RADICE / "commands").glob("*.md")}


def riscrivi(testo: str, radice_codice: str, skill: set[str]) -> str:
    """I percorsi al codice di Arturo puntano a `radice_codice`; quelli ai dati della persona restano."""
    for home in VARIANTI_HOME:
        voci = "|".join(re.escape(c) for c in CODICE)
        # commands/"$NOME" è un comando della persona (/creaskill), non uno di Arturo: resta in ~/.claude.
        testo = re.sub(rf"{home}/(?=(?:{voci})(?:/|\b))(?!commands/\")", radice_codice + "/", testo)
        nomi = "|".join(re.escape(s) for s in sorted(skill, key=len, reverse=True))
        testo = re.sub(rf"{home}/skills/(?=(?:{nomi})(?:/|\b))", radice_codice + "/skills/", testo)
        # commands/<comando>.md del clone è skills/<comando>/SKILL.md nel plugin.
        testo = re.sub(rf"{re.escape(radice_codice)}/commands/([a-z0-9-]+)\.md",
                       lambda m: f"{radice_codice}/skills/{m.group(1)}/SKILL.md", testo)
    return testo


BLOCCO = re.compile(r"^([ \t]*)```([^\n]*)\n(.*?)^[ \t]*```[ \t]*$", re.M | re.S)
IN_LINEA = re.compile(r"(?<!`)`([^`]+)`(?!`)")
SHELL = ("", "bash", "sh", "shell", "zsh")


def cita_riga(riga: str, percorso: "re.Pattern[str]") -> str:
    """La riga di shell coi percorsi del codice fra virgolette, dove non lo sono già. Dentro "$( ... )" le
    virgolette ricominciano da capo; un commento resta com'è."""
    fuori, i, aperte = [], 0, [""]
    while i < len(riga):
        ch, in_corso = riga[i], aperte[-1]
        if ch == "\\" and in_corso != "'":
            fuori.append(riga[i:i + 2])
            i += 2
            continue
        if ch in "\"'" and in_corso in ("", ch):
            aperte[-1] = "" if in_corso else ch
        elif riga.startswith("$(", i) and in_corso != "'":
            aperte.append("")
            fuori.append("$(")
            i += 2
            continue
        elif ch == ")" and not in_corso and len(aperte) > 1:
            aperte.pop()
        elif not in_corso and (i == 0 or riga[i - 1] in " \t(;&|={"):
            if ch == "#":
                return "".join(fuori) + riga[i:]
            m = percorso.match(riga, i)
            if m:
                fuori.append(f'"{m.group(0)}"')
                i = m.end()
                continue
        fuori.append(ch)
        i += 1
    return "".join(fuori)


def cita(testo: str, radice_codice: str) -> str:
    """Nei comandi i percorsi del codice stanno fra virgolette: con uno spazio nella cartella della config, python3
    riceveva mezzo percorso e /setup si fermava al primo comando (revisione del 13/12/2026, M16, #7523). Un
    percorso da solo fra backtick è un file da leggere, e resta com'è."""
    percorso = re.compile(re.escape(radice_codice) + r"/[\w./-]*[\w/-]")

    def comando(m):
        corpo = m.group(1)
        return m.group(0) if percorso.match(corpo) else "`" + "\n".join(
            cita_riga(r, percorso) for r in corpo.split("\n")) + "`"

    def blocco(m):
        if (m.group(2).split() or [""])[0].lower() not in SHELL:
            return m.group(0)
        da, a = m.start(3) - m.start(), m.end(3) - m.start()
        righe = "\n".join(cita_riga(r, percorso) for r in m.group(3).split("\n"))
        return m.group(0)[:da] + righe + m.group(0)[a:]

    fuori, fine = [], 0
    for m in BLOCCO.finditer(testo):
        fuori += [IN_LINEA.sub(comando, testo[fine:m.start()]), blocco(m)]
        fine = m.end()
    return "".join(fuori) + IN_LINEA.sub(comando, testo[fine:])


def hooks_json(settings: dict) -> dict:
    """Gli hook di settings.json con ${CLAUDE_PLUGIN_ROOT} al posto di ~/.claude per il codice."""
    hooks = json.loads(json.dumps(settings.get("hooks", {})))
    for gruppi in hooks.values():
        for gruppo in gruppi:
            for hook in gruppo.get("hooks", []):
                if isinstance(hook.get("command"), str):
                    # Tra virgolette: su Windows la cartella dell'utente può avere spazi.
                    hook["command"] = re.sub(r"~/\.claude/((?:hooks|bin)/[^\s\"']+)",
                                             r'"${CLAUDE_PLUGIN_ROOT}/\1"', hook["command"])
    # Il metodo (shared/metodo.md) col plugin arriva da un hook di avvio suo: un plugin non porta un
    # CLAUDE.md. Col clone non c'è, perché le regole stanno nel CLAUDE.md scritto da /setup.
    # Su resume il metodo c'è già nella trascrizione ripresa (revisione del 4/12/2026, rilievo n. 21).
    hooks.setdefault("SessionStart", []).append(
        {"matcher": MATCHER_METODO, "hooks": [{"type": "command", "command": METODO, "timeout": 10}]})
    return {"description": "Guardie, avvio e telemetria di Arturo", "hooks": hooks}


# La cartella della config in uso: con CLAUDE_CONFIG_DIR il puntatore non sta in ~/.claude (PP09 di
# tests/test_profilo_pulito.py). Claude Code lancia la barra con le sue variabili, quindi anche questa.
CONFIG_IN_USO = "${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
SENZA_CODICE = (f'[ -f "$(cat "{CONFIG_IN_USO}/arturo/radice" 2>/dev/null)/hooks/statusline.js" ] || '
                f"{{ cat \"{CONFIG_IN_USO}/arturo/barra-ferma\" 2>/dev/null || echo 'Arturo: non trovo il codice del plugin. "
                "Guarda lo stato con: claude plugin list'; exit 0; }; ")


def impostazioni(settings: dict) -> dict:
    """Le voci che un plugin non può portare: le scrive /setup nei settings della persona."""
    resto = {k: v for k, v in settings.items() if k not in ("hooks", "$schema")}
    linea = resto.get("statusLine")
    if isinstance(linea, dict) and isinstance(linea.get("command"), str):
        # La cartella del plugin cambia a ogni versione: la barra la legge dal puntatore che
        # l'avvio riscrive (arturo/radice nella config in uso).
        linea = dict(linea, command=linea["command"].replace(
            "~/.claude/hooks/statusline.js", f'"$(cat "{CONFIG_IN_USO}/arturo/radice")/hooks/statusline.js"'))
        # Col plugin spento e la cartella del puntatore sparita, node cadeva e la barra restava vuota (prova
        # con la CLI vera dell'11/11/2026, #5319). Allora la barra mostra il file che la chiusura scrive
        # quando disattiva Arturo (bin/aggiornamenti.py, BARRA_FERMA), oppure dice dove guardare.
        linea["command"] = SENZA_CODICE + linea["command"]
        resto["statusLine"] = linea
    # Uno stile portato da un plugin si chiama col prefisso: "Conciso" diventa "arturo:Conciso"
    # (prova del 3/11/2026: col nome nudo Claude Code non lo applica).
    stile = resto.get("outputStyle")
    if isinstance(stile, str) and ":" not in stile and stile_di_arturo(stile):
        resto["outputStyle"] = f"{NOME}:{stile}"
    return resto


def stile_di_arturo(nome: str) -> bool:
    for md in (RADICE / "output-styles").glob("*.md"):
        testa = md.read_text(encoding="utf-8").split("\n---", 1)[0]
        if re.search(rf"^name:\s*[\"']?{re.escape(nome)}[\"']?\s*$", testa, re.M) or md.stem.lower() == nome.lower():
            return True
    return False


def comando_in_skill(sorgente: Path, dest: Path) -> None:
    testo = sorgente.read_text(encoding="utf-8")
    nome = sorgente.stem
    if testo.startswith("---\n"):
        fine = testo.index("\n---", 4)
        testa, corpo = testo[4:fine], testo[fine + 4:]
        if not re.search(r"^name:", testa, re.M):
            testa = f"name: {nome}\n" + testa
        # Un comando lo lancia la persona: nel plugin resta così, il modello non lo chiama da solo.
        if not re.search(r"^disable-model-invocation:", testa, re.M) and nome not in CHIAMATI_DAL_MODELLO:
            testa += "\ndisable-model-invocation: true"
        testo = f"---\n{testa.rstrip()}\n---{corpo}"
    else:
        blocco = "" if nome in CHIAMATI_DAL_MODELLO else "disable-model-invocation: true\n"
        testo = f"---\nname: {nome}\n{blocco}---\n\n{testo}"
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "SKILL.md").write_text(testo, encoding="utf-8")


def pacchetto_di_arturo(cartella: Path, nome: str = NOME) -> bool:
    """Vero se l'ha scritta questo script: plugin.json col nome di Arturo e il MANIFEST, che un altro plugin non ha.
    Il repository di Arturo non ha né l'uno né l'altro."""
    meta = cartella / ".claude-plugin"
    try:
        dati = json.loads((meta / "plugin.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(dati, dict) and dati.get("name") == nome and (meta / "MANIFEST").is_file()


def svuota(uscita: Path, nome: str = NOME) -> None:
    """La cartella del pacchetto, vuota. Ne cancella il contenuto solo se è un pacchetto col nome `nome`."""
    if uscita.exists():
        # Una worktree appena creata col ramo plugin (--orphan) ha solo il file .git: è vuota. Fino al 13/12/2026
        # bastava un plugin.json qualsiasi, e una destinazione sbagliata cancellava il plugin di un altro (T09, #7523).
        if not pacchetto_di_arturo(uscita, nome) and any(v.name != ".git" for v in uscita.iterdir()):
            raise SystemExit(f"{uscita} non è vuota e non è un pacchetto di Arturo: non la cancello")
        # Il pacchetto si rigenera da zero, tranne .git (il ramo plugin in una worktree).
        for voce in uscita.iterdir():
            if voce.name == ".git":
                continue
            shutil.rmtree(voce) if voce.is_dir() and not voce.is_symlink() else voce.unlink()
    uscita.mkdir(parents=True, exist_ok=True)


def impacchetta_grafica(uscita: Path, versione: str) -> None:
    """Il plugin arturo-grafica: le sole skill di SKILL_GRAFICA, copiate come sono. Niente hook, niente impostazioni."""
    svuota(uscita, PLUGIN_GRAFICA)
    for s in SKILL_GRAFICA:
        shutil.copytree(RADICE / "skills" / s, uscita / "skills" / s, ignore=IGNORA, symlinks=True)
    (uscita / "README.md").write_text(
        f"# {PLUGIN_GRAFICA}\n\n{DESCRIZIONE_GRAFICA}\n\nSono copie delle skill di Cathryn Lavery e di Ryan, con la loro "
        "licenza MIT accanto. Arturo: https://github.com/stellakamikaze/arturo\n", encoding="utf-8")
    meta = uscita / ".claude-plugin"
    meta.mkdir(exist_ok=True)
    (meta / "plugin.json").write_text(json.dumps({
        "name": PLUGIN_GRAFICA, "version": versione.lstrip("v"), "description": DESCRIZIONE_GRAFICA,
        "author": {"name": "Federico Nejrotti", "url": "https://stellakamikaze.org"},
        "homepage": "https://github.com/stellakamikaze/arturo", "license": "MIT",
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (uscita / ".gitattributes").write_text("* -text\n", encoding="utf-8")
    fiducia.scrivi_manifest(uscita)


def impacchetta(uscita: Path, versione: str) -> None:
    svuota(uscita)
    for c in CARTELLE:
        if (RADICE / c).is_dir():
            shutil.copytree(RADICE / c, uscita / c, ignore=IGNORA, symlinks=True)
    for s in SKILL_GRAFICA:
        shutil.rmtree(uscita / "skills" / s, ignore_errors=True)
    # Il prototipo per Codex (#7703) esce solo con bin/impacchetta_codex.py.
    shutil.rmtree(uscita / "tools" / "codex", ignore_errors=True)
    (uscita / "bin" / "impacchetta_codex.py").unlink(missing_ok=True)
    for f in FILE:
        if (RADICE / f).is_file():
            (uscita / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(RADICE / f, uscita / f)
    skill = skill_di_arturo()
    for comando in sorted((RADICE / "commands").glob("*.md")):
        if (uscita / "skills" / comando.stem).exists():
            raise SystemExit(f"commands/{comando.name} e skills/{comando.stem} hanno lo stesso nome")
        comando_in_skill(comando, uscita / "skills" / comando.stem)

    for md in uscita.rglob("*.md"):
        if md.is_symlink():
            continue
        dentro_skill = md.relative_to(uscita).parts[0] == "skills"
        radice_codice = "${CLAUDE_PLUGIN_ROOT}" if dentro_skill else "$ARTURO_CODICE"
        prima = md.read_text(encoding="utf-8")
        dopo = cita(riscrivi(prima, radice_codice, skill), radice_codice)
        if dopo != prima:
            md.write_text(dopo, encoding="utf-8")

    settings = json.loads((RADICE / "settings.json").read_text(encoding="utf-8"))
    dati_hooks = hooks_json(settings)
    # Il mod di Arturo (skills/arturo) dentro un plugin non si carica da solo: lo porta il plugin Arturo, con
    # gli hook di comando nello stesso hooks.json (provato su 2.1.317, 3/11/2026). Così il tool resta
    # mcp__arturo__ruota e gli atom restano del plugin "arturo" come nel clone.
    mod = uscita / "skills" / NOME
    if (mod / "hooks" / "register.tsx").is_file():
        dati_hooks["modules"] = [f"../skills/{NOME}/hooks/register.tsx"]
        shutil.rmtree(mod / ".claude-plugin", ignore_errors=True)
        (mod / "hooks" / "hooks.json").unlink(missing_ok=True)
    (uscita / "hooks" / "hooks.json").write_text(
        json.dumps(dati_hooks, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (uscita / "impostazioni").mkdir(exist_ok=True)
    (uscita / "impostazioni" / "arturo.json").write_text(
        json.dumps(impostazioni(settings), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    meta = uscita / ".claude-plugin"
    meta.mkdir(exist_ok=True)
    descrizione = "Arturo: guardie, metodo e skill condivise sopra Claude Code. Lo strato personale è l'Orsa, in ~/.claude."
    manifest = {
        "name": NOME, "version": versione.lstrip("v"), "description": descrizione,
        "author": {"name": "Federico Nejrotti", "url": "https://stellakamikaze.org"}, "homepage": "https://github.com/stellakamikaze/arturo",
        "license": "MIT",
    }
    # Il contratto dei valori in $.state del mod: senza, Claude Code rifiuta gli atom del modulo.
    if "modules" in dati_hooks and (mod / "types" / "index.d.ts").is_file():
        manifest["types"] = f"./skills/{NOME}/types/index.d.ts"
    (meta / "plugin.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # Un altro mod in skills/<nome>/.claude-plugin è un plugin a sé: nel clone Claude Code lo carica dalla
    # cartella skills, dentro un plugin no. Il marketplace lo elenca accanto ad Arturo.
    plugin = [{"name": NOME, "source": "./", "description": descrizione, "version": versione.lstrip("v")}]
    for mod in sorted((uscita / "skills").glob("*/.claude-plugin/plugin.json")):
        dati = json.loads(mod.read_text(encoding="utf-8"))
        plugin.append({"name": dati["name"], "source": f"./skills/{mod.parent.parent.name}",
                       "description": dati.get("description", ""), "version": dati.get("version", "0.1.0")})
    (meta / "marketplace.json").write_text(json.dumps({
        "name": NOME, "owner": {"name": "Federico Nejrotti"}, "description": descrizione, "plugins": plugin,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # Il ramo plugin si scarica byte per byte: su Windows, con core.autocrlf, git riscriverebbe gli a capo
    # e il MANIFEST darebbe cambiati tutti i file di testo.
    (uscita / ".gitattributes").write_text("* -text\n", encoding="utf-8")
    # Il MANIFEST per ultimo, quando ogni file è al suo posto.
    fiducia.scrivi_manifest(uscita)


def voce_grafica(f: Path, tag: str, sha: str, repo: str) -> dict:
    """La voce di arturo-grafica nel catalogo: quella del tag nuovo, oppure quella che c'è già in `f`."""
    if tag or sha:
        if not TAG_GRAFICA.fullmatch(tag or "") or not re.fullmatch(r"[0-9a-f]{40}", sha or ""):
            raise SystemExit("la grafica vuole --tag-grafica grafica-vN.N.N e --sha-grafica con lo sha intero")
        return {"name": PLUGIN_GRAFICA, "description": DESCRIZIONE_GRAFICA, "version": tag[len("grafica-v"):],
                "source": {"source": "github", "repo": repo, "ref": tag, "sha": sha}}
    try:
        voci = json.loads(f.read_text(encoding="utf-8")).get("plugins") or []
    except (OSError, ValueError):
        voci = []
    voce = next((v for v in voci if v.get("name") == PLUGIN_GRAFICA), None)
    if voce is None:
        # Senza, chi aggiorna Arturo perderebbe le due skill: il plugin nuovo non le porta più.
        raise SystemExit("il catalogo non ha ancora arturo-grafica: servono --tag-grafica e --sha-grafica")
    return voce


def catalogo(cartella: Path, tag: str, sha: str, repo: str, tag_grafica: str = "", sha_grafica: str = "") -> None:
    """Il catalogo che le persone aggiungono (claude plugin marketplace add stellakamikaze/arturo#catalogo).
    Arturo vi è fissato allo sha del tag firmato: Claude Code installa quello sha e nient'altro, e
    `aggiornamenti.py plugin` controlla prima che il tag sia firmato e porti proprio quello sha."""
    if not TAG_PLUGIN.fullmatch(tag):
        raise SystemExit(f"il tag {tag} non ha la forma plugin-vN.N.N")
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise SystemExit("lo sha va scritto intero, 40 caratteri esadecimali")
    descrizione = "Arturo: guardie, metodo e skill condivise sopra Claude Code. Lo strato personale è l'Orsa, in ~/.claude."
    meta = cartella / ".claude-plugin"
    grafica = voce_grafica(meta / "marketplace.json", tag_grafica, sha_grafica, repo)
    meta.mkdir(parents=True, exist_ok=True)
    (meta / "marketplace.json").write_text(json.dumps({
        "name": NOME, "owner": {"name": "Federico Nejrotti"}, "description": descrizione,
        "plugins": [{"name": NOME, "description": descrizione, "version": tag[len("plugin-v"):],
                     "source": {"source": "github", "repo": repo, "ref": tag, "sha": sha}}, grafica],
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def dal_tag(argomenti) -> int:
    """Un pacchetto da firmare nasce dal tag provato dal gate, non dall'albero di lavoro: un file non salvato o
    una modifica locale entrerebbero nel MANIFEST con la firma del rilascio (review del 7/11/2026, finding 112).
    Estrae il tag con git archive e rilancia l'impacchetta di quel tag; -1 se sta già girando lì."""
    versione = argomenti.versione
    if os.environ.get("ARTURO_IMPACCHETTA_DAL_TAG") == versione and not (RADICE / ".git").exists():
        return -1
    if not versione:
        raise SystemExit("--firma vuole --versione: si firma solo un tag del rilascio")
    commit = subprocess.run(["git", "-C", str(RADICE), "rev-parse", "-q", "--verify", f"refs/tags/{versione}^{{commit}}"],
                            capture_output=True, text=True)
    if commit.returncode != 0:
        raise SystemExit(f"il tag {versione} non c'è in {RADICE}: si firma solo un tag del rilascio")
    with tempfile.TemporaryDirectory(prefix="arturo-impacchetta.") as t:
        archivio = Path(t) / "tag.tar"
        with open(archivio, "wb") as uscita:
            subprocess.run(["git", "-C", str(RADICE), "archive", "--format=tar", commit.stdout.strip()], stdout=uscita,
                           check=True)
        sorgente = Path(t) / "sorgente"
        with tarfile.open(archivio) as tar:
            try:
                tar.extractall(sorgente, filter="data")
            except TypeError:  # Python senza i filtri di tarfile (3.9.6 di macOS): l'archivio lo genera git qui
                tar.extractall(sorgente)  # noqa: S202
        comando = [sys.executable, str(sorgente / "bin" / "impacchetta.py"), "--uscita", str(argomenti.uscita.resolve()),
                   "--versione", versione, "--firma", str(argomenti.firma.resolve()), "--plugin", argomenti.plugin]
        print(f"pacchetto dal tag {versione} ({commit.stdout.strip()[:12]}), non dall'albero di lavoro")
        return subprocess.run(comando, env=dict(os.environ, ARTURO_IMPACCHETTA_DAL_TAG=versione)).returncode


def verifica_grafica(cartella: Path, firmato: bool = False) -> list[str]:
    """Il contratto di arturo-grafica: le due skill con la loro licenza, nient'altro che gira da solo, MANIFEST e firma."""
    errori = [f"skills/{s}/{f}: manca" for s in SKILL_GRAFICA for f in ("SKILL.md", "LICENSE")
              if not (cartella / "skills" / s / f).is_file()]
    attese = {"skills", ".claude-plugin", ".gitattributes", "README.md", ".git"}
    errori += [f"{v.name}: non fa parte del plugin della grafica" for v in cartella.iterdir() if v.name not in attese]
    return errori + verifica_firme(cartella, firmato, RADICE / fiducia.FIRMATARI)


def verifica(cartella: Path, firmato: bool = False) -> list[str]:
    """Il contratto del pacchetto: niente codice cercato in ~/.claude, hook tutti nel plugin. Con `firmato`
    (un pacchetto da pubblicare) anche la firma del MANIFEST è obbligatoria (finding 110)."""
    if pacchetto_di_arturo(cartella, PLUGIN_GRAFICA):
        return verifica_grafica(cartella, firmato)
    errori = [f"skills/{s}: sta in {PLUGIN_GRAFICA}, non qui" for s in SKILL_GRAFICA if (cartella / "skills" / s).exists()]
    voci = "|".join(re.escape(c) for c in CODICE if c not in ("docs", "tests"))
    fisso = re.compile(rf"(?:~|\$HOME|\$\{{HOME\}})/\.claude/(?!commands/\")(?:{voci})(?:/|\b)")
    for md in cartella.rglob("*.md"):
        relativo = md.relative_to(cartella)
        if md.is_symlink() or relativo.parts[0] == "docs":
            continue
        # Il nome nel messaggio ha le barre dritte anche su Windows: chi lo legge, o lo confronta, vede un solo formato.
        nome = relativo.as_posix()
        for n, riga in enumerate(md.read_text(encoding="utf-8").splitlines(), 1):
            if fisso.search(riga):
                errori.append(f"{nome}:{n} {riga.strip()[:100]}")
            elif relativo.parts[0] in ("skills", "shared", "agents", "kit") and RELATIVO.search(riga):
                errori.append(f"{nome}:{n} percorso senza ~/.claude: {riga.strip()[:90]}")
    hooks = json.loads((cartella / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    for comando in re.findall(r'"command": "([^"]*)"', json.dumps(hooks)):
        if "~/.claude/" in comando or "$HOME/.claude/" in comando:
            errori.append(f"hooks.json: {comando[:100]}")
        for rel in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/(\S+)", comando):
            if not (cartella / rel).exists():
                errori.append(f"hooks.json: manca {rel}")
    for modulo in hooks.get("modules", []):
        if not (cartella / "hooks" / modulo).resolve().is_file():
            errori.append(f"hooks.json: manca il modulo {modulo}")
    manifest = json.loads((cartella / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    if hooks.get("modules") and not (cartella / str(manifest.get("types", "manca"))).is_file():
        errori.append("plugin.json: il modulo del mod c'è, il contratto dei tipi (types) no")
    if (cartella / "skills" / NOME / ".claude-plugin").exists():
        errori.append(f"skills/{NOME}/.claude-plugin nel pacchetto: il mod lo porta il plugin, non è un plugin a sé")
    if (cartella / "commands").exists():
        errori.append("commands/ nel pacchetto: un comando del plugin prende il prefisso arturo:")
    return errori + verifica_firme(cartella, firmato, cartella / fiducia.FIRMATARI)


def verifica_firme(cartella: Path, firmato: bool, firmatari: Path) -> list[str]:
    errori = []
    differenze = fiducia.confronta(cartella)
    if differenze is None:
        errori.append(f"{fiducia.MANIFEST}: manca o non si legge")
    else:
        for tipo, elenco in differenze.items():
            errori += [f"{fiducia.MANIFEST}: {tipo.replace('_', ' ')} {p}" for p in elenco[:10]]
    if firmato and not (cartella / fiducia.FIRMA).is_file():
        errori.append(f"{fiducia.FIRMA}: manca, e un pacchetto da pubblicare va firmato")
    if (cartella / fiducia.FIRMA).is_file():
        esito, motivo = fiducia.verifica_firma(cartella, firmatari)
        if esito != "ok":
            errori.append(f"{fiducia.FIRMA}: {motivo}")
    return errori


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    gruppo = parser.add_mutually_exclusive_group(required=True)
    gruppo.add_argument("--uscita", type=Path)
    gruppo.add_argument("--verifica", type=Path)
    gruppo.add_argument("--catalogo", type=Path)
    parser.add_argument("--versione", default=None)
    parser.add_argument("--firma", type=Path, default=None, help="chiave privata dei rilasci (file 600 temporaneo)")
    parser.add_argument("--tag")
    parser.add_argument("--sha")
    parser.add_argument("--repo", default="stellakamikaze/arturo")
    parser.add_argument("--firmato", action="store_true", help="con --verifica: la firma del MANIFEST è obbligatoria")
    parser.add_argument("--plugin", choices=("arturo", "grafica"), default="arturo", help="con --uscita: quale plugin")
    parser.add_argument("--tag-grafica", default="")
    parser.add_argument("--sha-grafica", default="")
    argomenti = parser.parse_args()
    if argomenti.catalogo:
        if not (argomenti.tag and argomenti.sha):
            parser.error("--catalogo vuole --tag e --sha")
        catalogo(argomenti.catalogo, argomenti.tag, argomenti.sha, argomenti.repo, argomenti.tag_grafica,
                 argomenti.sha_grafica)
        print(f"catalogo in {argomenti.catalogo}: arturo {argomenti.tag} @ {argomenti.sha[:12]}")
        return 0
    if argomenti.verifica:
        errori = verifica(argomenti.verifica, firmato=argomenti.firmato)
        for e in errori:
            print("ERRORE", e)
        print(f"pacchetto: {len(errori)} errori")
        return 1 if errori else 0
    if argomenti.firma:
        rc = dal_tag(argomenti)
        if rc >= 0:
            return rc
    genera = impacchetta_grafica if argomenti.plugin == "grafica" else impacchetta
    genera(argomenti.uscita.resolve(), argomenti.versione or versione_da_git())
    if argomenti.firma:
        fiducia.firma(argomenti.uscita.resolve(), argomenti.firma)
    errori = verifica(argomenti.uscita.resolve(), firmato=bool(argomenti.firma))
    for e in errori[:30]:
        print("ERRORE", e)
    print(f"pacchetto in {argomenti.uscita}: {len(errori)} errori")
    return 1 if errori else 0


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252 (#7451)
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
