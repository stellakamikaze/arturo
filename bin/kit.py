#!/usr/bin/env python3
"""arturo kit: gruppi di skill che si installano insieme, coi flussi di lavoro già pronti (26/12/2026, #7883).

  arturo kit                  i kit e il loro stato
  arturo kit mostra NOME      cosa arriva, da chi, cosa esce dal computer e cosa manca: si legge prima del sì
  arturo kit installa NOME    lo installa, o completa un'installazione rimasta a metà
  arturo kit aggiorna NOME    porta le skill alle versioni scelte da questa versione di Arturo
  arturo kit togli NOME       manda nel Cestino i file messi da Arturo; quelli cambiati dalla persona restano

Un kit è una cartella in kit/<nome>/: kit.json dice quali skill, a quale commit e con quale licenza; il resto è la skill
d'ingresso, che si copia intera. Un kit nuovo è una cartella in più, il codice non cambia.

- Le skill di altri autori si scaricano con git al commit scritto in kit.json, che arriva col rilascio firmato di Arturo:
  mai "l'ultima versione". Un collegamento simbolico o un sottomodulo nell'origine ferma tutto.
- Un kit può anche non scaricare niente: tutto ciò che gli serve sta nella sua cartella, e "dentro" in kit.json dice di chi è.
  Se usandolo qualcosa esce dal computer, lo dice "esce" del kit.
- Dove l'autore pubblica un pacchetto più leggero del repository si prende quello ("archivio" in kit.json): passa solo se la
  sua impronta è quella scritta lì.
- Prima si scarica tutto, poi si copia. Se un passo non riesce torna com'era: non resta un kit a metà.
- Una skill con lo stesso nome messa dalla persona non si tocca. data/arturo-kit.json tiene commit e impronta di ogni file
  messo da Arturo, e un file con un'altra impronta è della persona.
- Nessun hook, nessuna voce in settings.json.
- `regola` la chiama solo hooks/metodo.sh: dice al modello di aprire per prima la guida dei kit installati.

Solo libreria standard e git, Python 3.8 o successivo. Banco: tests/test_kit.py.
"""
from __future__ import annotations

import fnmatch
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(os.path.realpath(__file__)).parent))
sys.path.append(str(Path(os.path.realpath(__file__)).parent.parent / "hooks"))
from radici import lascia_lucchetto, prendi_lucchetto, radice_arturo, radice_orsa, scrivi_atomico  # noqa: E402

KIT = radice_arturo() / "kit"
NOME = re.compile(r"[a-z0-9][a-z0-9-]*")
# Una connessione ferma per 60 secondi chiude lo scaricamento, invece di lasciarlo appeso.
AMBIENTE_GIT = {"GIT_TERMINAL_PROMPT": "0", "LANGUAGE": "en", "GIT_HTTP_LOW_SPEED_LIMIT": "500", "GIT_HTTP_LOW_SPEED_TIME": "60"}
TETTO_ARCHIVIO = 20_000_000  # byte: quello di Taste Skill ne pesa meno di uno
AVANZI = ("__pycache__", ".DS_Store")  # li crea il computer usando la skill: non sono file della persona


class Errore(Exception):
    pass


# --- I kit e la memoria di cosa ha messo Arturo ---------------------------------------------------------------

def leggi_kit(nome: str) -> dict:
    f = KIT / nome / "kit.json"
    if not NOME.fullmatch(nome) or not f.is_file():
        raise Errore(f"non c'è un kit che si chiama {nome}. Ci sono: {', '.join(nomi_kit()) or 'nessuno'}.")
    return json.loads(f.read_text(encoding="utf-8"))


def nomi_kit() -> list:
    return sorted(p.parent.name for p in KIT.glob("*/kit.json"))


def file_stato(orsa: Path) -> Path:
    return orsa / "data" / "arturo-kit.json"


def leggi_stato(orsa: Path) -> dict:
    """{kit: {"skill": {nome: {"commit", "file": {percorso: impronta}, "prima": {percorso: [impronte]}}}, "aggiunte": [...]}}.
    "prima" c'è solo durante un cambio: se il computer si spegne a metà, anche due volte, i file vecchi restano riconoscibili."""
    try:
        dati = json.loads(file_stato(orsa).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except ValueError:
        raise Errore(f"{file_stato(orsa)} non si legge: non so più quali file ho messo io, e non tocco niente.")
    if not isinstance(dati, dict):
        raise Errore(f"{file_stato(orsa)} non ha la forma attesa: non tocco niente.")
    for kit in dati.values():  # i percorsi guidano spostamenti e cancellazioni: mai fuori da skills/ e agents/
        for skill in kit.get("skill", {}).values():
            for rel in (*skill.get("file", {}), *skill.get("prima", {})):
                if not re.match(r"(skills|agents)/[^/]", rel) or "\\" in rel or {"..", "", "."} & set(rel.split("/")):
                    raise Errore(f"{file_stato(orsa)} nomina un percorso che non è di un kit ({rel}): non tocco niente.")
    return dati


def scrivi_stato(orsa: Path, dati: dict) -> None:
    scrivi_atomico(file_stato(orsa), json.dumps(dati, ensure_ascii=False, indent=1, sort_keys=True) + "\n")


def impronta(f: Path) -> str:
    # gli a capo di Windows non contano: la cartella della persona può passare da un computer all'altro con git
    return hashlib.sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def com_e(orsa: Path, rel: str, skill: dict) -> str:
    """"manca", "nostro" se il file è uno di quelli messi da Arturo, "suo" se è della persona o l'ha cambiato lei."""
    f = orsa / rel
    if not os.path.lexists(f):
        return "manca"
    pezzi = rel.split("/")
    if any((orsa / "/".join(pezzi[:n])).is_symlink() for n in range(2, len(pezzi) + 1)) or not f.is_file():
        return "suo"
    return "nostro" if impronta(f) in (skill["file"].get(rel), *skill.get("prima", {}).get(rel, ())) else "suo"


# --- Lo scaricamento ------------------------------------------------------------------------------------------

def git(cartella: Path, *argomenti: str) -> str:
    comando = ["git", "-c", f"core.hooksPath={os.devnull}", "-c", "core.autocrlf=false", "-c", "core.fsmonitor=false",
               "-c", "advice.detachedHead=false", "-C", str(cartella), *argomenti]
    r = subprocess.run(comando, capture_output=True, timeout=300, env=dict(os.environ, **AMBIENTE_GIT),
                       stdin=subprocess.DEVNULL)
    if r.returncode:
        raise Errore(r.stderr.decode("utf-8", "replace").strip()[-300:] or f"git {argomenti[0]} non riuscito")
    return r.stdout.decode("utf-8", "replace")


def da_archivio(skill: dict, dove: Path) -> dict:
    """I file della skill dal pacchetto zip dell'autore, nella stessa forma di `scarica`."""
    nome, base, archivio = skill["nome"], skill["percorso"].strip("/") + "/", skill["archivio"]
    dove.mkdir(parents=True)
    try:
        if not shutil.which("curl"):  # e non urllib: il Python di python.org su Mac nasce senza certificati
            raise Errore("manca il programma curl")
        r = subprocess.run(["curl", "-fsSL", "--max-time", "120", "--max-filesize", str(TETTO_ARCHIVIO), archivio["indirizzo"]],
                           capture_output=True, timeout=150, stdin=subprocess.DEVNULL)
        if r.returncode:
            raise Errore(r.stderr.decode("utf-8", "replace").strip()[-300:] or "curl non riuscito")
        if hashlib.sha256(r.stdout).hexdigest() != archivio["impronta"]:
            raise Errore("il pacchetto non è quello che chi mantiene Arturo ha controllato")
        scelti = {}
        with zipfile.ZipFile(io.BytesIO(r.stdout)) as z:
            for voce in z.infolist():
                rel = voce.filename[len(base):]
                if voce.is_dir() or not voce.filename.startswith(base) or any(fnmatch.fnmatch(rel, f) for f in skill.get("fuori", ())):
                    continue
                if any(p in ("", ".", "..") for p in rel.split("/")) or re.search(r"[\\:]", rel):
                    raise Errore(f"{voce.filename} porta fuori dalla cartella della skill")
                (dove / rel).parent.mkdir(parents=True, exist_ok=True)
                (dove / rel).write_bytes(z.read(voce))
                scelti[f"skills/{nome}/{rel}"] = dove / rel
        for serve in ("SKILL.md", "LICENSE"):
            if f"skills/{nome}/{serve}" not in scelti:
                raise Errore(f"nel pacchetto non c'è {base}{serve}")
    except (Errore, subprocess.TimeoutExpired, zipfile.BadZipFile) as e:
        motivo = "la connessione è troppo lenta" if isinstance(e, subprocess.TimeoutExpired) else e
        raise Errore(f"{nome} non si scarica da {archivio['indirizzo']}, versione {skill['versione']}: {motivo}")
    return scelti


def scarica(skill: dict, dove: Path) -> dict:
    """I file della skill al commit fissato: {percorso nella cartella della persona: file scaricato}."""
    if "archivio" in skill:
        return da_archivio(skill, dove)
    nome, commit, base = skill["nome"], skill["commit"], skill["percorso"].strip("/")
    agenti = skill.get("agenti", "").strip("/")
    dove.mkdir(parents=True)
    try:
        git(dove, "init", "-q")
        git(dove, "remote", "add", "origin", skill["repository"])
        git(dove, "fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", commit)
        if git(dove, "rev-parse", "FETCH_HEAD").strip() != commit:
            raise Errore("l'origine ha risposto con un altro commit")
        voci = [v.partition("\t")[::2] for v in git(dove, "ls-tree", "-r", "-z", commit).split("\0") if v]
        scelti = {}
        for dati, p in voci:
            if p.startswith(base + "/"):
                rel = p[len(base) + 1:]
                if any(fnmatch.fnmatch(rel, f) for f in skill.get("fuori", ())):
                    continue
                dest = f"skills/{nome}/{rel}"
            elif agenti and p.startswith(agenti + "/") and fnmatch.fnmatch(p[len(agenti) + 1:], f"{nome}-*.md"):
                dest = f"agents/{p[len(agenti) + 1:]}"
            elif p in skill.get("in_piu", ()):
                dest = f"skills/{nome}/{p}"
            else:
                continue
            if dati.split()[0] not in ("100644", "100755"):
                raise Errore(f"{p} non è un file normale, ma un collegamento o un altro repository")
            scelti.setdefault(dest, p)
        if f"skills/{nome}/SKILL.md" not in scelti:
            raise Errore(f"al commit {commit[:7]} non c'è {base}/SKILL.md")
        # Solo le cartelle che servono: Impeccable intero pesa circa 1 GB.
        git(dove, "config", "core.sparseCheckout", "true")
        (dove / ".git" / "info").mkdir(exist_ok=True)
        (dove / ".git" / "info" / "sparse-checkout").write_text(
            "".join(f"/{p}\n" for p in (f"{base}/", f"{agenti}/" if agenti else "", *skill.get("in_piu", ())) if p),
            encoding="utf-8")
        git(dove, "checkout", "-q", commit)
        mancano = [p for p in scelti.values() if not (dove / p).is_file()]
        if mancano:
            raise Errore(f"manca {mancano[0]} fra i file scaricati")
    except (Errore, subprocess.TimeoutExpired) as e:
        motivo = "la connessione è troppo lenta" if isinstance(e, subprocess.TimeoutExpired) else e
        raise Errore(f"{nome} non si scarica da {skill['repository']}, versione {skill['versione']}: {motivo}")
    return {dest: dove / p for dest, p in scelti.items()}


def ingresso(kit: dict) -> tuple:
    """(nome, impronta, file) della skill d'ingresso, che arriva con Arturo; ("", "", {}) se il kit non ne ha una."""
    nome, base = kit.get("ingresso", ""), KIT / kit["nome"]
    if not nome:
        return "", "", {}
    file = {f"skills/{nome}/{p.relative_to(base).as_posix()}": p for p in sorted(base.rglob("*"))
            if p.is_file() and not p.is_symlink() and not set(p.relative_to(base).parts) & set(AVANZI)}
    tutte = "".join(f"{rel} {impronta(p)}\n" for rel, p in file.items())
    return nome, hashlib.sha256(tutte.encode()).hexdigest()[:40], file


def commit_attesi(kit: dict) -> dict:
    """{skill: commit} come li vuole questa versione di Arturo."""
    nome, segno, _ = ingresso(kit)
    return {**{s["nome"]: s["commit"] for s in kit["skill"]}, **({nome: segno} if nome else {})}


# --- Il cambio, tutto o niente --------------------------------------------------------------------------------

class Cambio:
    """Copia e toglie file tenendo da parte quelli di prima: se qualcosa non riesce, `indietro` rimette tutto."""

    def __init__(self, orsa: Path, tavolo: Path):
        self.orsa, self.prima, self.fatti = orsa, tavolo / "prima", []

    def _da_parte(self, rel: str) -> None:
        f, copia = self.orsa / rel, self.prima / rel
        c_era = os.path.lexists(f)
        if c_era:
            copia.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(str(f), str(copia))
        self.fatti.append((rel, c_era))

    def _posa(self, sorgente: Path, rel: str) -> None:
        dest = self.orsa / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        provvisorio = dest.with_name(f".{dest.name}.kit-tmp")
        try:
            shutil.copy2(str(sorgente), str(provvisorio))
            os.replace(str(provvisorio), str(dest))
        finally:
            if provvisorio.exists():
                provvisorio.unlink()

    def metti(self, sorgente: Path, rel: str) -> None:
        self._da_parte(rel)
        self._posa(sorgente, rel)

    def togli(self, rel: str) -> None:
        self._da_parte(rel)
        (self.orsa / rel).unlink()

    def indietro(self) -> None:
        for rel, c_era in reversed(self.fatti):
            if c_era:
                self._posa(self.prima / rel, rel)
            elif os.path.lexists(self.orsa / rel):
                (self.orsa / rel).unlink()
        cartelle_vuote(self.orsa, [rel for rel, _ in self.fatti])


def cartelle_vuote(orsa: Path, percorsi: list) -> None:
    """Toglie le cartelle rimaste vuote sotto skills/<nome>, dalla più interna. skills/ e agents/ restano."""
    cartelle = {"/".join(r.split("/")[:n]) for r in percorsi for n in range(2, len(r.split("/")))}
    for c in sorted(cartelle, key=lambda c: c.count("/"), reverse=True):
        try:
            (orsa / c).rmdir()
        except OSError:
            pass


class Tavolo:
    """Il lucchetto e la cartella di lavoro, dentro la cartella della persona: due sessioni non si pestano."""

    def __init__(self, orsa: Path):
        self.base = orsa / "session-env"

    def __enter__(self) -> Path:
        self.base.mkdir(parents=True, exist_ok=True)
        self.preso = prendi_lucchetto(self.base / "arturo-kit.lock", vecchio=1800)
        if self.preso is None:
            raise Errore("un'altra sessione sta già lavorando su un kit. Riprova fra un minuto.")
        try:
            self.dir = Path(tempfile.mkdtemp(prefix="arturo-kit-", dir=str(self.base)))
        except BaseException:
            lascia_lucchetto(self.preso)
            raise
        return self.dir

    def __exit__(self, *_) -> None:
        # git segna i suoi oggetti in sola lettura, e Windows non cancella un file in sola lettura
        def sblocca(funzione, percorso, _):
            try:
                os.chmod(percorso, 0o700)
                funzione(percorso)
            except OSError:
                pass
        shutil.rmtree(str(self.dir), onerror=sblocca)
        lascia_lucchetto(self.preso)


def porta(orsa: Path, kit: dict, installa: bool) -> list:
    """Porta il kit alle versioni attese. Ritorna le righe da dire. `installa` rimette anche ciò che la persona ha tolto."""
    nome, detto = kit["nome"], []
    with Tavolo(orsa) as tavolo:
        stato = leggi_stato(orsa)
        vecchie = stato.get(nome, {}).get("skill", {})
        entrata, segno, suoi = ingresso(kit)
        voci = [(s["nome"], s["commit"], s) for s in kit["skill"]] + ([(entrata, segno, None)] if entrata else [])
        arrivi = []
        for skill, commit, conf in voci:
            vecchia, cartella = vecchie.get(skill), orsa / "skills" / skill
            if vecchia is None and os.path.lexists(cartella):
                detto.append(f"{skill}: c'era già, è tua e resta com'è.")
                continue
            if vecchia is not None and cartella.is_symlink():
                detto.append(f"{skill}: al suo posto c'è un collegamento tuo, non lo tocco.")
                continue
            if vecchia is not None and not cartella.exists() and not installa:
                detto.append(f"{skill}: l'hai tolta tu, non la rimetto. Per riaverla: arturo kit installa {nome}")
                continue
            if vecchia is not None and vecchia["commit"] == commit and "prima" not in vecchia \
                    and all(os.path.lexists(orsa / rel) for rel in vecchia["file"]):
                continue
            arrivi.append((skill, commit, conf))
        # Tutto lo scaricamento viene prima della prima copia: senza rete qui non è ancora cambiato niente.
        arrivi = [(s, c, scarica(conf, tavolo / s) if conf else suoi) for s, c, conf in arrivi]
        if not arrivi:
            return detto
        com_era = json.dumps(stato)
        nuove = dict(vecchie)
        for skill, commit, file in arrivi:
            vecchia = vecchie.get(skill, {})
            prima = {rel: list(note) for rel, note in vecchia.get("prima", {}).items()}
            for rel, nota in vecchia.get("file", {}).items():
                prima.setdefault(rel, []).append(nota)
            nuove[skill] = {"commit": commit, "file": {rel: impronta(p) for rel, p in file.items()}, "prima": prima}
        cambio = Cambio(orsa, tavolo)
        try:
            # Lo stato si scrive prima: se il computer si spegne a metà, il giro dopo riconosce i file e finisce.
            scrivi_stato(orsa, {**stato, nome: {**stato.get(nome, {}), "skill": nuove}})
            for skill, commit, file in arrivi:
                nuova, tenuti = nuove[skill], []
                for rel, p in file.items():
                    if com_e(orsa, rel, nuova) == "suo":
                        tenuti.append(rel)
                    else:
                        cambio.metti(p, rel)
                for rel in set(nuova["prima"]) - set(file):  # l'autore l'ha tolto dalla versione nuova
                    c_e = com_e(orsa, rel, nuova)
                    if c_e == "nostro":
                        cambio.togli(rel)
                    elif c_e == "suo":
                        tenuti.append(rel)
                cartelle_vuote(orsa, list(nuova["prima"]))
                detto.append(f"{skill}: " + ("aggiornata." if skill in vecchie else "installata."))
                if tenuti:
                    detto.append(f"{skill}: ho lasciato com'erano i file cambiati da te: {elenca(tenuti)}.")
            finite = {s: {k: v for k, v in d.items() if k != "prima"} for s, d in nuove.items()}
            scrivi_stato(orsa, {**stato, nome: {**stato.get(nome, {}), "skill": finite}})
        except BaseException:
            cambio.indietro()
            scrivi_stato(orsa, json.loads(com_era))
            raise
    return detto


def elenca(percorsi: list) -> str:
    percorsi = sorted(percorsi)
    return ", ".join(percorsi[:5]) + (f" e altri {len(percorsi) - 5}" if len(percorsi) > 5 else "")


# --- La grafica, che è un plugin a parte ----------------------------------------------------------------------

def grafica(orsa: Path, nomi: list, accendi: bool) -> tuple:
    """(gruppi cambiati, esito). Accende solo quelli spenti, così `togli` spegne solo ciò che ha acceso il kit."""
    if not nomi or not (radice_arturo() / "impostazioni" / "arturo.json").exists():
        return [], 0  # con Arturo come clone le due skill stanno già nella sua cartella
    import aggiunte  # noqa: PLC0415 - si trascina gli aggiornamenti, e l'elenco non ne ha bisogno
    import plugin_aggiunti  # noqa: PLC0415
    da_cambiare = [n for n in nomi if (plugin_aggiunti.stato(orsa) != "accesa") == accendi]
    if not da_cambiare:
        return [], 0
    spente = [n for n in da_cambiare if plugin_aggiunti.spenta(orsa)]
    esito = aggiunte.main(["accendi" if accendi else "spegni", *da_cambiare])
    return (spente if accendi else da_cambiare), esito


# --- I programmi che servono ----------------------------------------------------------------------------------

def trova(programma: dict) -> str:
    """Il percorso del programma su questo computer, "" se non c'è. I posti da guardare li dice kit.json."""
    for posto in programma["cerca"]:
        esteso = os.path.expanduser(re.sub(r"%([^%]+)%", lambda m: os.environ.get(m.group(1), m.group(0)), posto))
        trovato = esteso if os.path.isabs(esteso) and os.path.isfile(esteso) else \
            shutil.which(esteso) if not re.search(r"[\\/]", esteso) else None
        if trovato:
            return trovato
    return ""


def git_c_e() -> bool:
    try:  # su un Mac senza strumenti di sviluppo il comando git esiste, ma esce con un errore
        return subprocess.run(["git", "--version"], capture_output=True, timeout=30).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def mancanti(kit: dict) -> list:
    righe = ["Manca git: senza, il kit non si scarica."] if kit["skill"] and not git_c_e() else []
    return righe + [f"Manca {p['nome']}: {p['serve']}" for p in kit.get("programmi", ()) if not trova(p)]


# --- I comandi ------------------------------------------------------------------------------------------------

def stato_kit(orsa: Path, kit: dict, stato: dict) -> str:
    voce = stato.get(kit["nome"])
    if voce is None:
        return "non installato"
    attesi, messe = commit_attesi(kit), voce.get("skill", {})
    if any("prima" in s for s in messe.values()):
        return f"da completare: arturo kit installa {kit['nome']}"
    if any(messe[s]["commit"] != c for s, c in attesi.items() if s in messe) \
            or any(s not in messe and not os.path.lexists(orsa / "skills" / s) for s in attesi):
        return f"installato, c'è una versione nuova: arturo kit aggiorna {kit['nome']}"
    return "installato"


def stato_skill(orsa: Path, skill: str, attesi: dict, messe: dict) -> str:
    c_e = os.path.lexists(orsa / "skills" / skill)
    if skill not in messe:
        return "c'era già, è tua" if c_e else "non installata"
    if not c_e:
        return "l'hai tolta tu"
    if messe[skill]["commit"] != attesi.get(skill):
        return "c'è una versione nuova"
    cambiati = [r for r in messe[skill]["file"] if com_e(orsa, r, messe[skill]) == "suo"]
    return f"installata, con {len(cambiati)} file cambiati da te" if cambiati else "installata"


def elenco(orsa: Path) -> int:
    stato = leggi_stato(orsa)
    print("I kit di Arturo: skill che si installano insieme, coi flussi di lavoro già pronti.")
    for nome in nomi_kit():
        kit = leggi_kit(nome)
        print(f"\n{nome} · {kit['titolo']}: {stato_kit(orsa, kit, stato)}\n   Serve {kit['serve']}.")
        if nome in stato:
            attesi, messe = commit_attesi(kit), stato[nome].get("skill", {})
            for s in attesi:
                print(f"   - {s}: {stato_skill(orsa, s, attesi, messe)}")
    print("\nCosa c'è dentro: arturo kit mostra NOME. Poi: installa NOME, aggiorna NOME, togli NOME.")
    return 0


def mostra(orsa: Path, kit: dict) -> int:
    messe = leggi_stato(orsa).get(kit["nome"], {}).get("skill", {})
    attesi = commit_attesi(kit)
    print(f"{kit['titolo']}: serve {kit['serve']}.\n")
    if kit.get("ingresso"):
        print(f"/{kit['ingresso']}: la porta d'ingresso, coi flussi di lavoro. È di Arturo.")
    for s in kit["skill"]:
        print(f"{s['nome']} {s['versione']}: {s['cosa']}. Di {s['autore']}, licenza {s['licenza']}, da {s['repository']}.\n"
              f"   Cosa esce dal computer: {s['esce']}")
        if s["nome"] not in messe and os.path.lexists(orsa / "skills" / s["nome"]):
            print("   C'è già una skill tua con questo nome: resta la tua.")
    for d in kit.get("dentro", ()):
        print(f"{d['nome']}: {d['cosa']}. Di {d['autore']}, licenza {d['licenza']}, da {d['repository']}.")
    if not kit["skill"]:
        esce = f"Cosa esce dal computer: {kit['esce']}" if kit.get("esce") else "Dal computer non esce niente."
        print(f"Non si scarica niente: arriva tutto con Arturo. {esce}")
    for a in kit.get("aggiunte", ()):
        print(f"{a}: il gruppo di arturo aggiunte, firmato da Arturo. Niente esce dal computer.")
    for riga in mancanti(kit):
        print(riga)
    fatto = all(messe.get(s, {}).get("commit") == c for s, c in attesi.items())
    print("\nÈ già installato." if fatto else f"\nCol sì della persona: arturo kit installa {kit['nome']}")
    return 0


def installa(orsa: Path, kit: dict) -> int:
    nome = kit["nome"]
    if kit["skill"] and not git_c_e():
        raise Errore("manca git, e senza git il kit non si scarica. Su Mac si installa con xcode-select --install, "
                     "su Windows da https://git-scm.com. Poi rilancia lo stesso comando.")
    detto = porta(orsa, kit, installa=True)
    stato = leggi_stato(orsa)
    print("\n".join(detto) if detto else f"KIT: {nome} era già a posto.")
    if nome not in stato:  # ogni skill c'era già, ed è della persona
        scrivi_stato(orsa, {**stato, nome: {"skill": {}}})
    accese, esito = grafica(orsa, kit.get("aggiunte", []), True)
    if accese:
        stato = leggi_stato(orsa)
        stato[nome]["aggiunte"] = sorted({*stato[nome].get("aggiunte", []), *accese})
        scrivi_stato(orsa, stato)
    for riga in mancanti(kit):
        print(riga)
    comincia = f" Si comincia scrivendo /{kit['ingresso']}." if kit.get("ingresso") else ""
    print(f"KIT: {nome} installato.{comincia} Se le skill non compaiono, chiudi e riapri Claude Code.")
    return esito if esito in (3, 4) else 0  # 3 e 4: la grafica non è quella firmata. Senza rete ci riprova l'avvio


def aggiorna(orsa: Path, kit: dict) -> int:
    if kit["nome"] not in leggi_stato(orsa):
        raise Errore(f"{kit['nome']} non è installato. Per installarlo: arturo kit installa {kit['nome']}")
    detto = porta(orsa, kit, installa=False)
    print("\n".join(detto + [f"KIT: {kit['nome']} è alle versioni di questo Arturo."]))
    return 0


def cestina(cartella: Path) -> None:
    import versioni  # noqa: PLC0415
    versioni.cestina(cartella)


def togli(orsa: Path, nome: str) -> int:
    """Lavora su ciò che è scritto nello stato: funziona anche per un kit che questa versione di Arturo non ha più."""
    with Tavolo(orsa) as tavolo:
        stato = leggi_stato(orsa)
        if nome not in stato:
            raise Errore(f"{nome} non è installato.")
        # Una cartella sola nel Cestino, coi file al loro posto: la persona la ritrova e la può rimettere.
        sacco, spostati, tenuti = tavolo / f"kit {nome} tolto da Arturo", [], []
        for skill in stato[nome].get("skill", {}).values():
            for rel in {**skill.get("prima", {}), **skill["file"]}:
                c_e = com_e(orsa, rel, skill)
                (spostati if c_e == "nostro" else tenuti if c_e == "suo" else []).append(rel)
        try:
            for n, rel in enumerate(spostati):
                (sacco / rel).parent.mkdir(parents=True, exist_ok=True)
                os.replace(str(orsa / rel), str(sacco / rel))
            if spostati:
                cestina(sacco)
        except (Exception, SystemExit, KeyboardInterrupt) as e:
            for rel in spostati:
                if (sacco / rel).exists() and not os.path.lexists(orsa / rel):
                    (orsa / rel).parent.mkdir(parents=True, exist_ok=True)
                    os.replace(str(sacco / rel), str(orsa / rel))
            if isinstance(e, KeyboardInterrupt):
                raise
            raise Errore(f"il Cestino non ha preso i file, e li ho rimessi al loro posto: {e}")
        for skill in stato[nome].get("skill", {}):
            cartella = orsa / "skills" / skill
            if cartella.is_dir() and not cartella.is_symlink():
                avanzi_via(cartella)
        cartelle_vuote(orsa, spostati)
        accese = stato.pop(nome).get("aggiunte", [])
        scrivi_stato(orsa, stato)
    if tenuti:
        print(f"Ho lasciato i file cambiati da te: {elenca(tenuti)}.")
    esito = grafica(orsa, accese, False)[1] if accese else 0
    print(f"KIT: {nome} tolto. {len(spostati)} file nel Cestino." if spostati else f"KIT: {nome} tolto.")
    return esito


def avanzi_via(cartella: Path) -> None:
    """Toglie __pycache__ e .DS_Store, ma solo se nella cartella non è rimasto un file della persona."""
    rimasti = [p for p in cartella.rglob("*") if p.is_symlink() or not p.is_dir()]
    if all(set(p.relative_to(cartella).parts) & set(AVANZI) for p in rimasti):
        shutil.rmtree(str(cartella), ignore_errors=True)


def avviso(orsa: Path) -> str:
    """La riga dell'avvio, "" quasi sempre: un kit installato che questa versione di Arturo ha spostato in avanti."""
    try:
        stato = leggi_stato(orsa)
        nuovi = [n for n in nomi_kit() if n in stato and stato_kit(orsa, leggi_kit(n), stato) != "installato"]
    except (Errore, OSError, ValueError, KeyError, TypeError, AttributeError):
        return ""
    if not nuovi:
        return ""
    return (f"ARTURO: il kit {' e il kit '.join(nuovi)} ha versioni nuove delle sue skill. Dillo alla persona in una frase: "
            f"col suo sì lancia arturo kit aggiorna {nuovi[0]}")


def regola(orsa: Path) -> str:
    """Il paragrafo che hooks/metodo.sh aggiunge al metodo, "" senza kit. Nomina i soli kit installati: scritta nel metodo per
    tutti, la regola faceva aprire una skill qualunque a chi il kit non l'ha (5 sessioni su 6 con Sonnet, 29/12/2026, #7984)."""
    try:
        stato, guide = leggi_stato(orsa), []
        for kit in (leggi_kit(n) for n in nomi_kit() if n in stato):
            guida = kit.get("ingresso", "")
            if guida and guida in stato[kit["nome"]].get("skill", {}) and (orsa / "skills" / guida / "SKILL.md").is_file():
                guide.append(f"`{guida}` ({kit['lavoro']})")
    except (Errore, OSError, ValueError, KeyError, TypeError, AttributeError):
        return ""
    if not guide:
        return ""
    return (f"Kit già installati, con la guida nell'elenco delle skill: {', '.join(guide)}. Se la richiesta è uno di questi lavori, il "
            "primo strumento è Skill con quel nome, prima di `ls`, Glob o Read: i file da leggere, e in che ordine, li dice la guida. "
            "Per ogni altro lavoro parti dai file.\n")


def main(argv: list) -> int:
    if argv and argv[0] in ("-h", "--help", "aiuto"):
        print(__doc__)
        return 0
    azione, resto = (argv[0], argv[1:]) if argv else ("elenco", [])
    if (azione not in ("elenco", "stato", "avviso", "regola") or resto) and (azione not in ("mostra", "installa", "aggiorna", "togli") or len(resto) != 1):
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    orsa = radice_orsa()
    if azione == "avviso":  # lo chiama solo l'avvio
        print(avviso(orsa), end="")
        return 0
    if azione == "regola":  # la chiama solo hooks/metodo.sh
        print(regola(orsa), end="")
        return 0
    try:
        if azione in ("elenco", "stato"):
            return elenco(orsa)
        if azione == "togli":
            return togli(orsa, resto[0])
        return {"mostra": mostra, "installa": installa, "aggiorna": aggiorna}[azione](orsa, leggi_kit(resto[0]))
    except (Errore, ValueError) as e:
        print(f"KIT: {e}", file=sys.stderr)
    except OSError as e:
        print(f"KIT: non riesco a scrivere o leggere un file ({e}). Quello che c'era è rimasto com'era.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252 (#7451)
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
