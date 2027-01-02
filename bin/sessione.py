"""arturo sessione: apre una finestra nuova del terminale con Claude già partito su un progetto.

Nasce dal Computer Club N.3 (27/10/2026): "slash cosa da fare... clicco e vado avanti". Il pannello
/dafare lo lancia col tasto o sulla riga scelta. Il prompt è sempre /inizio <progetto>, con il titolo
del todo dopo "--" quando c'è un todo: il titolo si legge dall'archivio per numero, mai da un testo
passato da fuori.

Il terminale cambia col sistema, e il comando passa sempre come argv:
- dentro tmux, su Mac e Linux: una scheda nuova (finestra di tmux) nella sessione in uso (proposta n. 176);
- macOS: Terminal, con osascript e il comando come argomento (mai dentro l'AppleScript);
- Windows: Windows Terminal (wt) se c'è, altrimenti una finestra di cmd con start;
- Linux: gnome-terminal, konsole o x-terminal-emulator, il primo che trova.
Senza terminale stampa il comando da lanciare a mano e lo copia negli appunti.

Solo libreria standard, Python 3.8 o successivo.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(os.path.realpath(__file__)).parent))
import contesto  # noqa: E402
import todo_store as ts  # noqa: E402

AIUTO = """arturo sessione: una finestra nuova del terminale con Claude già partito su un progetto.

  arturo sessione PROGETTO               apre /inizio PROGETTO
  arturo sessione --todo ID              apre /inizio sul progetto del todo, col suo titolo
  --titolo-atteso=TESTO                  con --todo: si ferma se il todo ha un altro titolo
  --stampa                               scrive il comando senza aprire niente
  arturo sessione progetto SID SLUG --fonte F   scrive il progetto nel file della sessione (cache/scheda)
  arturo sessione spostata SID --su MACCHINA    segna che la sessione è stata spostata
                                         il file ha un solo padrone: docs/scheda-sessione.md

Lo usa il pannello /dafare (tasto o). Dentro tmux apre una scheda nuova di tmux. Fuori, sul Mac apre la
finestra in iTerm2 se il comando parte da iTerm2, altrimenti in Terminale. ARTURO_TERMINALE sceglie a mano:
tmux, iterm oppure terminal. Su Linux terminal vuol dire una finestra separata."""

SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
ATTESA_CLAUDE = 6  # secondi di attesa della CLI mentre npm la reinstalla (#6683, come hooks/titolo-sessione.py)
# Caratteri che cmd di Windows legge anche dentro le virgolette, e le virgolette stesse: dal titolo
# di un todo si tolgono, perché il prompt deve arrivare a claude così com'è.
SPORCHI = re.compile(r'["%^`\x00-\x1f\x7f]')


def sistema() -> str:
    """darwin, windows o linux. ARTURO_SISTEMA lo finge, solo per i banchi."""
    finto = os.environ.get("ARTURO_SISTEMA", "")
    if finto in ("darwin", "windows", "linux"):
        return finto
    if sys.platform == "darwin":
        return "darwin"
    return "windows" if os.name == "nt" else "linux"


def prompt_per(progetto: str, todo: dict | None) -> str:
    if not todo:
        return f"/inizio {progetto}"
    titolo = " ".join(SPORCHI.sub(" ", str(todo.get("titolo", ""))).split())[:200]
    return f"/inizio {progetto} -- #{todo['id']} {titolo}".rstrip()


def todo_dalla_fonte(esterna: list, numero: str, titolo: str | None) -> tuple:
    """(todo, errore) letti dalla fonte esterna con "mostra N --json". Il progetto passa poi per SLUG."""
    if not re.fullmatch(r"\d{1,9}", str(numero)):
        return None, f"il numero del todo deve essere un numero: {str(numero)[:20]!r}"
    try:
        r = subprocess.run([*esterna, "mostra", str(numero), "--json"], capture_output=True, timeout=30,
                           env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    except (OSError, subprocess.SubprocessError) as e:
        return None, f"la fonte dei task di {ts.nome_fonte()} non risponde ({e})"
    if r.returncode != 0:
        prima = next((x.strip() for x in r.stderr.decode("utf-8", "replace").splitlines() if x.strip()), "")
        return None, f"la fonte dei task non trova il todo #{numero}" + (f": {prima}" if prima else "")
    try:
        todo = json.loads(r.stdout.decode("utf-8"))
    except ValueError:
        return None, "la fonte dei task ha risposto a \"mostra --json\" in un formato che non leggo"
    if not (isinstance(todo, dict) and isinstance(todo.get("titolo"), str) and isinstance(todo.get("progetto"), str)):
        return None, "la fonte dei task non dice titolo e progetto del todo"
    todo["id"] = str(numero)
    if titolo is not None and todo["titolo"] != titolo:
        return None, f"il todo #{numero} è cambiato: ora si chiama \"{todo['titolo']}\". Ricarica la lista."
    return todo, None


def cartella() -> Path:
    """La cartella dei progetti (PROJECTS_BASE): /inizio poi entra nel progetto."""
    base = contesto.base_progetti()
    return base if base.is_dir() else Path.home()


def scelto_a_mano(env) -> str:
    """ARTURO_TERMINALE letto con i suoi sinonimi: "tmux", "iterm", "terminal", o "" se manca o non si capisce."""
    scelta = str(env.get("ARTURO_TERMINALE") or "").strip().lower()
    if scelta in ("iterm", "iterm2", "iterm.app"):
        return "iterm"
    if scelta in ("terminal", "terminale", "terminal.app"):
        return "terminal"
    return "tmux" if scelta == "tmux" else ""


def in_tmux(env=None) -> bool:
    """Vero se la sessione va in una scheda di tmux: il comando parte dentro tmux (TMUX), o la persona l'ha chiesto con
    ARTURO_TERMINALE=tmux. Una scelta diversa vince, e senza il programma tmux si apre una finestra. Proposta n. 176."""
    env = os.environ if env is None else env
    scelta = scelto_a_mano(env)
    return (scelta == "tmux" or (not scelta and bool(env.get("TMUX")))) and bool(shutil.which("tmux"))


def argv_tmux(a_mano: str, env=None) -> list:
    """La scheda nuova parte con la shell della persona, interattiva e di login: trova claude come in una scheda aperta
    a mano. Alla fine di claude resta la shell, nella cartella dei progetti: senza, la scheda si chiuderebbe da sola."""
    env = os.environ if env is None else env
    shell = env.get("SHELL") or "/bin/sh"
    return ["tmux", "new-window", shell, "-l", "-i", "-c", f"{a_mano}; exec {shlex.quote(shell)} -l"]


def terminale_mac(env=None) -> str:
    """Il terminale del Mac in cui aprire la sessione: "iterm" o "terminal". Vale ARTURO_TERMINALE, se c'è;
    altrimenti il terminale da cui parte il comando (TERM_PROGRAM=iTerm.app dentro iTerm2). Segnalazione n. 80.
    Dentro tmux TERM_PROGRAM vale "tmux": lì parlano le variabili che iTerm2 lascia alla sessione. Segnalazione n. 175."""
    env = os.environ if env is None else env
    scelta = scelto_a_mano(env)
    if scelta in ("iterm", "terminal"):
        return scelta
    programma = env.get("TERM_PROGRAM")
    if programma == "tmux":
        in_iterm = env.get("LC_TERMINAL") == "iTerm2" or env.get("__CFBundleIdentifier") == "com.googlecode.iterm2"
        return "iterm" if in_iterm else "terminal"
    return "iterm" if programma == "iTerm.app" else "terminal"


def comando(sis: str, dove: Path, prompt: str) -> tuple:
    """(argv da lanciare, riga da scrivere a mano). argv vuoto: nessun terminale trovato."""
    a_mano = f"cd {shlex.quote(str(dove))} && claude {shlex.quote(prompt)}"
    if sis != "windows" and in_tmux():
        return argv_tmux(a_mano), a_mano
    if sis == "darwin":
        if terminale_mac() == "iterm":
            script = ["on run argv", 'tell application "iTerm"', "activate",
                      "set finestra to (create window with default profile)",
                      "tell current session of finestra to write text (item 1 of argv)", "end tell", "end run"]
        else:
            script = ["on run argv", 'tell application "Terminal"', "do script (item 1 of argv)", "activate",
                      "end tell", "end run"]
        argv = ["osascript"]
        for riga in script:
            argv += ["-e", riga]
        return argv + [a_mano], a_mano
    if sis == "windows":
        a_mano = f'cd /d "{dove}" && claude "{prompt}"'
        if shutil.which("wt"):
            # Per wt il punto e virgola separa due schede anche dentro un argomento: senza \; un todo con ";"
            # apriva una seconda scheda col resto del testo (review del 9/11/2026, #5102).
            return ["wt", "-d", str(dove), "claude", prompt.replace(";", "\\;")], a_mano
        return ["cmd", "/c", "start", "", "/d", str(dove), "claude", prompt], a_mano
    for nome, argv in (("gnome-terminal", ["gnome-terminal", f"--working-directory={dove}", "--", "claude", prompt]),
                       ("konsole", ["konsole", "--workdir", str(dove), "-e", "claude", prompt]),
                       ("x-terminal-emulator", ["x-terminal-emulator", "-e", "claude", prompt])):
        if shutil.which(nome):
            return argv, a_mano
    return [], a_mano


def claude_presente(attesa: float = ATTESA_CLAUDE) -> bool:
    """Vero se il comando claude c'è. Se manca, riprova ogni 0,2 s per `attesa` secondi: l'aggiornatore di Claude
    Code lo reinstalla con npm e il link manca per 4-5 s, e arturo sessione usciva con "Non trovo" (#6683)."""
    scade = time.monotonic() + attesa
    while True:
        if shutil.which("claude"):
            return True
        if time.monotonic() >= scade:
            return False
        time.sleep(0.2)


NOME_PROGETTO = re.compile(r"^[\w.-]{1,60}$")


def file_sessione(argv: list) -> int:
    """`progetto SID SLUG --fonte F` e `spostata SID --su MACCHINA`: il verbo unico del file di sessione.
    Exit 0 scritto, 2 rifiutato dalla regola delle fonti, 3 argomenti non validi."""
    gesto, resto = argv[0], list(argv[1:])
    sys.path.insert(0, str(Path(os.path.realpath(__file__)).parent.parent / "hooks"))
    import scheda_file  # noqa: PLC0415 - gli altri gesti di arturo sessione non lo richiedono
    fonte = su = None
    pos = []
    while resto:
        voce = resto.pop(0)
        if voce == "--fonte" and resto:
            fonte = resto.pop(0)
        elif voce == "--su" and resto:
            su = resto.pop(0)
        else:
            pos.append(voce)
    if gesto == "progetto":
        if len(pos) != 2 or fonte is None or not NOME_PROGETTO.match(pos[1]):
            print("uso: arturo sessione progetto SID SLUG --fonte F", file=sys.stderr)
            return 3
        ok, motivo = scheda_file.imposta_progetto(pos[0], pos[1], fonte)
        if not ok and (motivo.startswith(("sessione non", "fonte sconosciuta", "progetto vuoto"))):
            print(motivo, file=sys.stderr)
            return 3
    else:
        if len(pos) != 1 or not su:
            print("uso: arturo sessione spostata SID --su MACCHINA", file=sys.stderr)
            return 3
        ok, motivo = scheda_file.segna_spostata(pos[0], su)
        if not ok and motivo.startswith(("sessione non", "macchina vuota")):
            print(motivo, file=sys.stderr)
            return 3
    if not ok:
        print(motivo, file=sys.stderr)
        return 2
    print("scritto")
    return 0


def main(argv: list) -> int:
    if not argv or argv[0] in ("-h", "--help", "aiuto", "help"):
        print(AIUTO)
        return 0 if argv else 2
    if argv[0] in ("progetto", "spostata"):
        return file_sessione(argv)
    progetto, numero, stampa, titolo = "", None, False, None
    resto = list(argv)
    while resto:
        voce = resto.pop(0)
        if voce == "--stampa":
            stampa = True
        elif voce == "--todo" and resto:
            numero = resto.pop(0)
        elif voce.startswith("--todo="):
            numero = voce.split("=", 1)[1]
        elif voce.startswith("--titolo-atteso="):
            titolo = voce[len("--titolo-atteso="):]
        elif not voce.startswith("-") and not progetto:
            progetto = voce
        else:
            print(f"Errore: argomento non previsto: {voce}\n\n{AIUTO}", file=sys.stderr)
            return 2

    todo = None
    if numero is not None:
        esterna = ts.comando_fonte()
        if esterna:
            # Con ~/.claude/arturo/fonte-task.local il todo sta nell'altro strumento: titolo e progetto si leggono
            # con "mostra N --json" (docs/fonte-task.md). Il prompt lo compone sempre questo script.
            todo, errore = todo_dalla_fonte(esterna, numero, titolo)
            if errore:
                print(f"Errore: {errore}", file=sys.stderr)
                return 1
        else:
            try:
                todo_map, _ = ts.carica()
                todo = ts.per_id(todo_map, numero)
                # Dopo un merge lo stesso numero può indicare un altro todo: la sessione partirebbe sul
                # lavoro sbagliato (#4106).
                ts.controlla_atteso(todo, {"titolo": titolo} if titolo is not None else None)
            except ts.ErroreTodo as e:
                print(f"Errore: {e}", file=sys.stderr)
                return 1
        progetto = progetto or todo["progetto"]
    progetto = contesto.slug(progetto)
    if not SLUG.match(progetto):
        print("Errore: serve il nome di un progetto (lettere, numeri e trattini) oppure --todo ID.", file=sys.stderr)
        return 2

    prompt = prompt_per(progetto, todo)
    dove = cartella()
    argv_terminale, a_mano = comando(sistema(), dove, prompt)
    if stampa:
        print(json.dumps({"argv": argv_terminale, "a_mano": a_mano, "prompt": prompt}, ensure_ascii=False))
        return 0
    if not claude_presente():
        print("Non trovo il comando claude: scrivi /diagnosi in una sessione aperta.", file=sys.stderr)
        return 1
    perche = ""
    if argv_terminale:
        # "Aperta" solo se il terminale è partito davvero: osascript senza il permesso di comandare
        # Terminal, o wt che fallisce, escono subito con un codice diverso da 0 (review del 7/11/2026,
        # finding 29). osascript torna dopo "do script"; gli altri, se dopo un secondo girano ancora, sono
        # la finestra aperta. Lo stderr va in un file e non in una pipe: un terminale che resta aperto
        # dopo l'uscita di questo script non deve trovare la pipe chiusa.
        attesa = 60 if sistema() == "darwin" else 1
        try:
            with tempfile.TemporaryFile() as errori:
                p = subprocess.Popen(argv_terminale, cwd=str(dove), stdin=subprocess.DEVNULL,
                                     stdout=subprocess.DEVNULL, stderr=errori, start_new_session=True)
                try:
                    rc = p.wait(timeout=attesa)
                except subprocess.TimeoutExpired:
                    rc = None
                if rc == 0 or (rc is None and attesa == 1):
                    print(f"Aperta una sessione nuova: {prompt}")
                    return 0
                if rc is None:
                    p.kill()
                    perche = f"{argv_terminale[0]} non ha risposto in {attesa} secondi"
                else:
                    errori.seek(0)
                    righe = [r.strip() for r in errori.read().decode("utf-8", "replace").splitlines() if r.strip()]
                    perche = f"{argv_terminale[0]} è uscito con {rc}" + (f": {righe[-1][:200]}" if righe else "")
        except OSError as e:
            perche = str(e)
    import segnala
    copiato = segnala.copia_appunti(a_mano)
    print("Non riesco ad aprire un terminale" + (f" ({perche})" if perche else "") + ". "
          + ("Il comando è negli appunti: " if copiato else "Lancia questo: ") + a_mano)
    return 1


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252 (#7451)
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main(sys.argv[1:]))
