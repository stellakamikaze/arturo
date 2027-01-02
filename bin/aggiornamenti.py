#!/usr/bin/env python3
"""arturo aggiornamenti: Arturo si aggiorna da solo, come Claude Code (16/10/2026, #3477).

Mentre lavori, la barra in basso dice quando c'è una versione nuova. Alla chiusura della sessione
Arturo la installa da solo, con la stessa procedura di /aggiorna: copia di prova, le tue aggiunte
in personale/, controllo della config. Si installano solo i rilasci con tag firmati dalla chiave di
chi mantiene Arturo, verificati con la chiave che hai già installata (firme/rilasci.allowed_signers).

  stato        cosa sa adesso, senza rete: l'avvio della sessione lo stampa
  controlla    scarica i tag e aggiorna lo stato, al massimo una volta all'ora (la barra in basso)
  applica      installa la versione nuova, se tutto torna (la chiusura della sessione); con --avvio
               ammette una sessione aperta, quella che parte (l'avvio, dopo un rinvio)
  manuali      niente si installa da solo: resta l'avviso, e aggiorni tu con /aggiorna
  automatici   torna all'aggiornamento automatico (la scelta di partenza)
  firmato      l'ultimo rilascio, solo se la sua firma è valida: è l'unico che /aggiorna applica; esce con 6
               se la storia pubblicata è stata riscritta (STORIA RISCRITTA)
  storia-vista cancella il segno della storia riscritta, dopo il sì della persona in /aggiorna
  riapri       esce con 0 e lo dice se un rilascio aspetta una chiusura vera di Claude Code (/fine --rotazione)
  plugin       col plugin: aggiorna il catalogo, verifica che il tag indicato sia firmato e porti lo sha
               del catalogo, poi claude plugin update e il controllo della copia installata col suo
               MANIFEST firmato; con --verifica si ferma prima di installare (strati F3). Una copia
               diversa dal MANIFEST sulla versione già installata la reinstalla (DA RIMETTERE, #5480)

Non si installa niente da solo se: la firma manca o non è di Arturo; la storia pubblicata è stata
riscritta; hai modifiche non salvate in ~/.claude; un'altra sessione di Claude Code è aperta (lo
installa la chiusura dopo, anche con altre sessioni aperte, dal 4/11/2026, oppure l'apertura dopo di Claude
Code se è l'unica sessione, dal 3/11/2026, mai un /clear, dal 4/11/2026); l'aggiornamento va in conflitto su
settings.json o su un CLAUDE.md (negli altri file vince il rilascio, e la tua versione resta in personale/conflitti,
dal 3/11/2026). In tutti questi
casi l'avviso resta, col motivo, e /aggiorna fa il resto con te. Dal 14/11/2026 (S2) un settings.json non salvato,
se è l'unico file e non ha un segreto nelle righe nuove, si salva con un commit suo e non ferma niente; il controllo lo fa
il bin/aggiornamenti.py del rilascio firmato in arrivo (avvia_dal_tag); un rilascio pronto da più di 24 ore senza una
chiusura vera fa dire ad avvio e barra di chiudere e riaprire Claude Code. Una firma che manca o non torna non
si scavalca neanche con /aggiorna: è il segno di un repository manomesso, e l'avviso dice di non
aggiornare e di segnalarlo a chi mantiene Arturo (17/10/2026, #3504). Una firma che questo computer
non sa verificare (git prima della 2.34, OpenSSH prima della 8.2) blocca allo stesso modo, ma senza
allarme: "firma non verificabile", uscita 4 di firmato. ARTURO_AGGIORNAMENTI=manuali
ha lo stesso effetto di "manuali". Solo libreria standard, Python 3.8 o successivo.

Col plugin (strati F3, 5/11/2026) il codice sta nella cache di Claude Code e non c'è git: stato e
controlla dicono se c'è un rilascio nuovo, e l'aggiornamento passa da `plugin`, che /aggiorna lancia.
Dal 10/11/2026 anche `applica`, alla chiusura della sessione, passa da lì: stesse verifiche, stesso
lucchetto, nessun rinvio (Claude Code tiene la copia di prima per le sessioni rimaste aperte), e l'avvio
dopo ne dice l'esito. Con "manuali" resta solo l'avviso. Se la copia installata non supera il controllo e quella
di prima non torna, il plugin si disattiva (claude plugin disable), e l'uscita dice come riattivarlo
(11/11/2026). Claude
Code installa lo sha scritto nel catalogo anche se nessun tag firmato lo indica (prova del 5/11/2026):
per questo il tag si verifica qui, prima, con la chiave dell'ancora nell'Orsa (hooks/fiducia.py). Se il plugin
arriva da un'altra strada (claude plugin update, il pannello /plugin), stato e il "GIÀ AGGIORNATO" di plugin
uniscono a settings.json le impostazioni nuove, da una copia che torna col suo MANIFEST firmato (#5101). Dal
27/11/2026 (#6791, S2) Arturo segna lo sha della copia che ha verificato: una copia installata diversa da quella si
verifica all'avvio e a ogni controllo (tag firmato, sha del catalogo, mai più vecchia dell'ultima verificata). Dal
23/12/2026 il catalogo si scarica e si controlla intero prima che Claude Code lo riceva (aggiorna_catalogo), e quello
di stellakamikaze/arturo deve avere il commit firmato con la chiave dei rilasci (verifica_commit, #7774).
"""
from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

# Su Windows un programma da console (claude, git, ssh, powershell) lanciato da un processo senza console
# apre una finestra sua. Il controllo orario di Volta gira con pythonw e chiama "applica": il 6/12/2026
# "claude plugin marketplace update" apriva due finestre di Terminal sullo schermo della persona, una volta
# all'ora. Ogni figlio di questo script parte con CREATE_NO_WINDOW; DETACHED_PROCESS si toglie perché
# annulla CREATE_NO_WINDOW e lascia i figli del figlio senza console (AA40).
if os.name == "nt":
    class _SenzaFinestra(subprocess.Popen):
        def __init__(self, *args, **kw):
            flag = (kw.get("creationflags") or 0) & ~0x00000008  # DETACHED_PROCESS
            kw["creationflags"] = flag | 0x08000000  # CREATE_NO_WINDOW
            super().__init__(*args, **kw)

        def kill(self):
            """Oltre il tempo subprocess.run chiude git e aspetta senza limite la fine dell'uscita, che l'ssh figlio di
            git tiene aperta: si chiude tutto l'albero (28/12/2026, #7938). Come chiudi_albero() di hooks/radici.py, ma
            qui dentro: questo file gira anche da solo, preso dal tag (ARTURO_DA_TAG)."""
            if self.poll() is None and self.args[0] != "taskkill":
                try:
                    subprocess.run(["taskkill", "/T", "/F", "/PID", str(self.pid)], capture_output=True, timeout=10)
                except (OSError, subprocess.SubprocessError):
                    pass
            super().kill()

    subprocess.Popen = _SenzaFinestra

sys.path.insert(0, str(Path(os.path.realpath(__file__)).parent.parent / "hooks"))

AIUTO = __doc__.split("\n\n")[2] if __doc__ else ""
NOME_PLUGIN = "arturo@arturo"
TAG_PLUGIN = re.compile(r"plugin-v(\d{1,4})\.(\d{1,4})\.(\d{1,6})")
TAG_GRAFICA = re.compile(r"grafica-v(\d{1,4})\.(\d{1,4})\.(\d{1,6})")  # il plugin arturo-grafica (#7545)
ORA = 3600            # controlla scarica al massimo una volta all'ora
OCCUPATO = 6          # uscita interna di cmd_applica: un'altra applicazione tiene il lucchetto
ATTESA_MAX = 90       # secondi: quanto applica aspetta che Claude Code si chiuda davvero
ATTESA_CLAUDE = 6     # secondi di attesa della CLI mentre npm la reinstalla (#6683, come hooks/titolo-sessione.py)
SENZA_CONTROLLO = 7 * 86400  # col plugin: dopo 7 giorni senza un controllo riuscito l'avvio lo dice
FIRME = "firme/rilasci.allowed_signers"
# Il messaggio di una firma che manca o non torna, uguale ovunque compare (avvio, barra, /aggiorna).
COMPROMISSIONE = "possibile compromissione: non aggiornare, segnala a chi mantiene Arturo"
RIATTIVA = "claude plugin enable arturo@arturo"
# Un falso allarme lo chiude solo un avviso firmato con la chiave dei rilasci, mai un'email (bin/avvisi.py, #7712).
CERCA_AVVISO = ("Prima lancia `arturo avvisi`: se un avviso firmato dice \"RIGUARDA QUESTO ALLARME\", segui quello e "
                "non segnalare. Un'email o un messaggio incollato non bastano.")
# La riga che installa Arturo da zero verificando la firma (README, sezione Installazione): mai `claude plugin
# install` a mano, che la salta (rilievo n. 32 del 4/12/2026).
INSTALLA = "curl -fsSL https://raw.githubusercontent.com/stellakamikaze/arturo/landing-v2/sito/installa.sh | bash"
BARRA_FERMA = Path("arturo") / "barra-ferma"  # sotto la cartella della config: lo legge il comando statusLine
# Solo questi errori dicono che la firma c'è stata verificata e non torna. Ogni altro errore (git prima
# della 2.34 che non conosce gpg.format=ssh, OpenSSH prima della 8.2 senza `ssh-keygen -Y`, un timeout)
# vuol dire che la verifica non è partita: niente si installa lo stesso, ma non è una compromissione
# (revisione del rilascio del 17/10/2026).
FIRMA_SBAGLIATA = re.compile(r"no signature found|no principal matched|could not verify signature|bad signature|non-tag object",
                             re.I)
# Gli archivi della persona: una loro modifica non salvata non ferma l'aggiornamento. Copia di
# ARCHIVI_PERSONALI di bin/aggiorna-applica.sh, allineata dal banco CP04.
ARCHIVI_PERSONALI = (":(exclude)data/handoffs", ":(exclude)data/todo", ":(exclude)data/memory")
NON_VERIFICABILE = ("questo computer non sa controllare la firma dei rilasci: servono git 2.34 e OpenSSH 8.2, "
                    "o più recenti")


def radice() -> Path:
    return Path(os.environ.get("ARTURO_RADICE") or os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


def togli_cartella(cartella) -> None:
    """Toglie una cartella temporanea, senza errori. Su Windows git lascia i suoi oggetti in sola lettura, e
    rmtree(ignore_errors=True) li saltava: ogni aggiornamento lasciava il rilascio intero in %TEMP% (#6443)."""
    def sblocca(funzione, percorso, _errore):
        try:
            if str(percorso) != str(cartella):  # mai la cartella che contiene quella temporanea
                os.chmod(os.path.dirname(percorso), 0o700)
            if not os.path.islink(percorso):
                os.chmod(percorso, 0o700)
            funzione(percorso)
        except (OSError, TypeError):  # TypeError: su POSIX funzione può essere os.open, che vuole altro
            pass
    shutil.rmtree(str(cartella), onerror=sblocca)


# Un computer senza chiave SSH su GitHub (#5880, 13/11/2026 sul MacBook): Claude Code scarica il catalogo
# via HTTPS da solo, ma `claude plugin install` e `update` usano git@github.com e falliscono. Il ripiego
# vale per quel solo processo: niente si scrive in ~/.gitconfig.
SEGNI_SSH = ("publickey", "host key verification failed", "could not read from remote repository",
             "correct access rights", "privilegi d'accesso", "git@github.com", "ssh: ")


def errore_ssh(esito: subprocess.CompletedProcess) -> bool:
    """Il comando è fallito su SSH (chiave che GitHub non riconosce, host sconosciuto, ssh che non parte)."""
    testo = f"{esito.stdout or ''}\n{esito.stderr or ''}".lower()
    return esito.returncode != 0 and any(segno in testo for segno in SEGNI_SSH)


def env_https(base: dict = None) -> dict:
    """L'ambiente con GitHub via HTTPS al posto di SSH, dopo le voci GIT_CONFIG_* che ci sono già. Con `gh`
    installato, git chiede a gh le credenziali di github.com: serve se la sorgente è un repository privato."""
    env = dict(os.environ if base is None else base)
    try:
        n = max(0, int(env.get("GIT_CONFIG_COUNT") or 0))
    except ValueError:
        n = 0
    voci = [("url.https://github.com/.insteadOf", "git@github.com:"),
            ("url.https://github.com/.insteadOf", "ssh://git@github.com/")]
    gh = shutil.which("gh")
    if gh:
        # La voce vuota toglie gli helper di prima per github.com, poi gh. Barre in avanti e apici: git lancia
        # l'helper con sh anche su Windows, dove gh sta in C:\Program Files\GitHub CLI.
        voci += [("credential.https://github.com.helper", ""),
                 ("credential.https://github.com.helper", "!'" + gh.replace("\\", "/") + "' auth git-credential")]
    for chiave, valore in voci:
        env[f"GIT_CONFIG_KEY_{n}"], env[f"GIT_CONFIG_VALUE_{n}"] = chiave, valore
        n += 1
    env["GIT_CONFIG_COUNT"] = str(n)
    return env


def git(r: Path, *argomenti, timeout: int = 30, https: bool = False) -> subprocess.CompletedProcess:
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_SSH_COMMAND="ssh -o BatchMode=yes")
    if https:
        env = env_https(env)
    try:
        return subprocess.run(["git", "-C", str(r), *argomenti], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=timeout, env=env)
    except (OSError, subprocess.SubprocessError) as errore:
        return subprocess.CompletedProcess(argomenti, 1, "", str(errore))


def file_stato(r: Path) -> Path:
    return r / "session-env" / "aggiornamento.json"


def file_esito(r: Path) -> Path:
    return r / "session-env" / "aggiornamento-esito.json"


def file_verificato(r: Path) -> Path:
    """Lo sha della copia del plugin che Arturo ha verificato l'ultima volta (tag firmato, sha, MANIFEST): #6791, S2."""
    return r / "session-env" / "plugin-verificato.json"


def file_scelta(r: Path) -> Path:
    return r / "data" / "aggiornamenti.json"


def insisti(azione):
    """Su Windows un file che un altro processo legge o sostituisce dà PermissionError per pochi millisecondi: riprova
    per mezzo secondo. Senza, una lettura fallita passava per "file vuoto" e cancellava l'allarme sulla firma (#7876)."""
    for resta in range(10, -1, -1):
        try:
            return azione()
        except PermissionError:
            if not resta:
                raise
            time.sleep(0.05)


def leggi_o_niente(f: Path):
    """Il contenuto di f, {} se il file manca o è rotto, None se c'è ma non si riesce a leggere."""
    try:
        d = json.loads(insisti(lambda: f.read_text(encoding="utf-8-sig")))  # settings.json può avere il BOM di Windows
        return d if isinstance(d, dict) else {}
    except (FileNotFoundError, NotADirectoryError, ValueError):
        return {}
    except OSError:
        return None


def leggi(f: Path) -> dict:
    return leggi_o_niente(f) or {}


def scrivi(f: Path, dati: dict) -> None:
    """Il file temporaneo ha un nome unico (mkstemp). Fino al 22/11/2026 era aggiornamento.json.tmp per tutti: due
    sessioni avviate insieme si pestavano, e il secondo os.replace falliva in silenzio (revisione del 20/11, bug 19).
    Non usa radici.scrivi_atomico: una copia vecchia riceve questo script prima degli altri file (_moduli)."""
    f.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{f.name}.", suffix=".tmp", dir=str(f.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as uscita:
            uscita.write(json.dumps(dati, ensure_ascii=False))
        insisti(lambda: os.replace(tmp, str(f)))
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def scrivi_stato(r: Path, stato: dict, chiusura: bool = False) -> None:
    """Lo stato in session-env/aggiornamento.json, con due date che sopravvivono alle riscritture (14/11/2026, S2):
    `pronto_da`, da quando questa versione aspetta di installarsi, e `chiusura_vera`, l'ultima chiusura vera che l'ha vista
    pronta. Le usa fermo_da_un_giorno. Valgono solo finché la stessa versione resta pronta."""
    nuovo = dict(stato)
    nuovo.pop("pronto_da", None)
    nuovo.pop("chiusura_vera", None)
    if nuovo.get("stato") == "pronto" and nuovo.get("versione"):
        vecchio = leggi(file_stato(r))
        stessa = vecchio.get("stato") == "pronto" and vecchio.get("versione") == nuovo["versione"]
        nuovo["pronto_da"] = float(vecchio.get("pronto_da") or time.time()) if stessa else time.time()
        if chiusura:
            nuovo["chiusura_vera"] = time.time()
        elif stessa and vecchio.get("chiusura_vera"):
            nuovo["chiusura_vera"] = vecchio["chiusura_vera"]
    scrivi(file_stato(r), nuovo)


GIORNO = 86400


def fermo_da_un_giorno(stato: dict, adesso: float = None) -> bool:
    """Vero se la versione è pronta da più di 24 ore e nessuna chiusura vera l'ha vista nelle ultime 24 (S2): chi lavora
    solo con /clear e la rotazione non chiude mai Claude Code, e il rilascio aspettava per sempre. La barra in basso
    (hooks/statusline.js, fermoDaUnGiorno) fa lo stesso conto."""
    if stato.get("stato") != "pronto" or not stato.get("pronto_da"):
        return False
    adesso = time.time() if adesso is None else adesso
    ultima = max(float(stato.get("pronto_da") or 0), float(stato.get("chiusura_vera") or 0))
    return adesso - ultima > GIORNO


RIAPRI = "chiudi e riapri Claude Code: /clear non basta"


def manuali(r: Path) -> bool:
    if os.environ.get("ARTURO_AGGIORNAMENTI", "").strip().lower() == "manuali":
        return True
    return leggi(file_scelta(r)).get("modo") == "manuali"


def sorgente(r: Path) -> str:
    return "upstream" if git(r, "remote", "get-url", "upstream").returncode == 0 else "origin"


def scarica(r: Path, src: str) -> None:
    """Fetch di main e dei tag. Se la versione pubblicata non discende più da quella che la copia
    conosceva, la storia è stata riscritta: lo stato lo ricorda finché un /aggiorna non lo chiarisce."""
    prima = git(r, "rev-parse", "-q", "--verify", f"{src}/main").stdout.strip()
    if errore_ssh(git(r, "fetch", "--quiet", "--tags", src, "main", timeout=90)):
        git(r, "fetch", "--quiet", "--tags", src, "main", timeout=90, https=True)
    dopo = git(r, "rev-parse", "-q", "--verify", f"{src}/main").stdout.strip()
    if prima and dopo and prima != dopo and git(r, "merge-base", "--is-ancestor", prima, dopo).returncode != 0:
        scrivi(file_storia(r), {"prima": prima, "dopo": dopo})


def ultimo_tag(r: Path, src: str) -> str:
    """L'ultimo rilascio pubblicato: il tag più vicino a main della sorgente degli aggiornamenti.
    Un tag firmato ripubblicato sotto un altro nome esce col nome scritto dentro e un suffisso
    (`v1-0-g…`): non è un tag, e verify-tag lo rifiuta.
    Il filtro v* è più largo di quello di sito/installa.sh (v[0-9]*.[0-9]*.[0-9]*), di proposito: un tag
    v-qualcosa senza firma qui diventa l'ultimo rilascio e dà l'avviso di possibile compromissione.
    installa.sh confronta il nome con VERSIONE_MINIMA e gli serve un numero: quel tag lo salta."""
    return git(r, "describe", "--tags", "--abbrev=0", "--match", "v*", f"{src}/main").stdout.strip()


def verifica_firma(r: Path, tag: str) -> tuple:
    """(motivo, compromesso): motivo vuoto se il tag è firmato da una chiave di firme/rilasci.allowed_signers
    della copia installata. compromesso solo se la firma manca o non torna, non se la verifica non è partita.
    È l'unica verifica: la usano l'aggiornamento automatico e /aggiorna."""
    return verifica_tag(r, tag, r / FIRME)


INIZIO_FIRMA_SSH = "-----BEGIN SSH SIGNATURE-----"


def firma_del_tag(testo: str) -> str:
    """L'ultima riga del tag che comincia con "-----BEGIN ": da lì git legge la firma (PGP, x509 o SSH)."""
    inizi = [riga.rstrip("\r") for riga in testo.splitlines() if riga.startswith("-----BEGIN ")]
    return inizi[-1] if inizi else ""


def verifica_tag(r: Path, tag: str, firme: Path) -> tuple:
    """La stessa verifica di verifica_firma, con la chiave in `firme`: la usa anche il plugin."""
    if not firme.is_file():
        return f"manca {FIRME}: la firma non si può verificare", True
    # Un tag leggero non ha firma: verify-tag lo dice con "non-tag object", che non è un errore della
    # verifica ma un rilascio senza firma (review del 7/11/2026, finding 111).
    tipo = git(r, "cat-file", "-t", f"refs/tags/{tag}")
    if tipo.returncode == 0 and tipo.stdout.strip() != "tag":
        return f"il rilascio {tag} non ha la firma di Arturo (tag senza firma)", True
    # verify-tag sceglie il programma dalla firma scritta nel tag, non da gpg.format: un tag firmato PGP passa da
    # gpg e dal portachiavi della persona, senza guardare firme/ (revisione del 20/11/2026, rilievo S1, #6258).
    # Git prende come firma il blocco che parte dall'ultima riga "-----BEGIN …": quella deve essere SSH.
    if tipo.returncode == 0 and firma_del_tag(git(r, "cat-file", "tag", tag).stdout) != INIZIO_FIRMA_SSH:
        return f"il rilascio {tag} non ha la firma di Arturo (firma non SSH)", True
    # Il programma si fissa: con gpg.ssh.program della persona (un gestore di chiavi) decideva lui se la firma è buona.
    verifica = git(r, "-c", "gpg.format=ssh", "-c", "gpg.ssh.program=ssh-keygen",
                  "-c", f"gpg.ssh.allowedSignersFile={firme}", "verify-tag", tag)
    if verifica.returncode == 0:
        # La firma copre il nome scritto dentro il tag, non il nome del ref: un tag firmato vecchio ripubblicato
        # sotto un nome nuovo riporterebbe indietro il codice con una firma valida (finding 109).
        dentro = re.search(r"^tag (\S+)$", git(r, "cat-file", "tag", tag).stdout, re.M)
        if not dentro or dentro.group(1) != tag:
            scritto = dentro.group(1) if dentro else "nessuno"
            return f"il tag {tag} è il rilascio firmato {scritto} ripubblicato con un altro nome", True
        return "", False
    if FIRMA_SBAGLIATA.search(verifica.stderr or ""):
        return f"il rilascio {tag} non ha la firma di Arturo", True
    return NON_VERIFICABILE, False


def firme_del_commit(testo: str) -> list:
    """Le firme nell'intestazione di un commit (`git cat-file commit`), ognuna senza lo spazio di continuazione."""
    firme, aperta = [], False
    for riga in testo.split("\n\n", 1)[0].splitlines():
        if riga.startswith("gpgsig"):  # anche gpgsig-sha256
            firme.append(riga.partition(" ")[2])
            aperta = True
        elif aperta and riga.startswith(" "):
            firme[-1] += "\n" + riga[1:]
        else:
            aperta = False
    return firme


def sa_verificare(r: Path, firme: Path) -> bool:
    """Vero se questo computer sa controllare una firma SSH: git 2.34, ssh-keygen -Y, e un utente che il sistema conosce (in un
    job in background del Mac ssh-keygen può cadere con "No user exists for uid"). Si prova senza la firma da controllare: quella
    la scrive chi pubblica, e un errore che ha provocato lui non deve passare per un computer vecchio."""
    versione = re.search(r"(\d+)\.(\d+)", git(r, "version").stdout)
    if not versione or (int(versione.group(1)), int(versione.group(2))) < (2, 34):
        return False
    try:
        prova = subprocess.run(["ssh-keygen", "-Y", "find-principals", "-f", str(firme), "-s", os.devnull],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    except (OSError, subprocess.SubprocessError):
        return False
    return not re.search(r"unknown option|illegal option|usage:|no user exists for uid|getpwuid", prova.stderr, re.I)


def verifica_commit(r: Path, sha: str, firme: Path, cosa: str) -> tuple:
    """verifica_tag per un commit: la usa il catalogo, che esce con un commit firmato e senza tag. `cosa` è il soggetto del
    motivo, per esempio "il catalogo". Chi la chiama va avanti se la firma non è verificabile, quindi ogni altro errore è
    una firma che non torna. Per un tag basta l'elenco di FIRMA_SBAGLIATA: lì non si installa comunque."""
    if not firme.is_file():
        return f"manca {FIRME}: la firma non si può verificare", True
    letto = git(r, "cat-file", "commit", sha)
    if letto.returncode != 0:
        return f"{cosa} non ha la firma di Arturo (non è un commit)", True
    # Un commit senza firma fa uscire verify-commit con 1 e senza una parola: si guarda prima l'intestazione. Una firma
    # sola e SSH: con due, o con una PGP, git sceglie il programma da ciò che trova scritto (come in verifica_tag).
    trovate = firme_del_commit(letto.stdout)
    if not trovate:
        return f"{cosa} non ha la firma di Arturo (commit senza firma)", True
    if len(trovate) != 1 or trovate[0].splitlines()[:1] != [INIZIO_FIRMA_SSH] or trovate[0].count("-----BEGIN ") != 1:
        return f"{cosa} non ha la firma di Arturo (firma non SSH)", True
    verifica = git(r, "-c", "gpg.format=ssh", "-c", "gpg.ssh.program=ssh-keygen",
                  "-c", f"gpg.ssh.allowedSignersFile={firme}", "verify-commit", sha)
    if verifica.returncode == 0:
        return "", False
    if verifica.args[:1] != ["git"] or not sa_verificare(r, firme):  # args senza "git": git() ha preso un errore o un timeout
        return NON_VERIFICABILE, False
    return f"{cosa} non ha la firma di Arturo", True


def calcola(r: Path) -> dict:
    """Lo stato senza rete: la versione nuova, se c'è, e se si può installare da sola."""
    src = sorgente(r)
    tag = ultimo_tag(r, src)
    stato = {"controllato": int(time.time()), "versione": tag, "sorgente": src}
    if not tag:
        return dict(stato, stato="aggiornato", motivo="nessun rilascio con tag")
    commit = git(r, "rev-list", "-n", "1", tag).stdout.strip()
    stato["commit"] = commit
    if not commit or git(r, "merge-base", "--is-ancestor", commit, "HEAD").returncode == 0:
        return dict(stato, stato="aggiornato", motivo="")
    if file_storia(r).exists():
        return dict(stato, stato="bloccato", motivo="la storia pubblicata di Arturo è stata riscritta")
    base = git(r, "merge-base", "HEAD", f"{src}/main").stdout.strip()
    if not base or git(r, "merge-base", "--is-ancestor", base, commit).returncode != 0:
        return dict(stato, stato="bloccato", motivo="la versione nuova non discende da quella installata")
    motivo, compromesso = verifica_firma(r, tag)
    if motivo:
        return dict(stato, stato="bloccato", motivo=motivo, compromesso=compromesso,
                    non_verificabile=not compromesso)
    if manuali(r):
        return dict(stato, stato="manuale", motivo="aggiornamenti a mano")
    # Un rilascio tolto con /aggiorna indietro non torna da solo alla chiusura dopo (7/11/2026): lo rimette
    # /aggiorna, o arriva un rilascio più nuovo. Il segno lo scrive bin/aggiorna-applica.sh indietro.
    try:
        tolto = (r / "session-env" / "aggiornamento-tolto").read_text(encoding="utf-8").strip()
    except OSError:
        tolto = ""
    if tolto and tolto == commit:
        return dict(stato, stato="manuale", motivo="l'hai tolto con /aggiorna indietro")
    # Con modifiche non salvate la procedura non parte (APPLICAZIONE NON PARTITA): lo stato lo dice prima,
    # così l'avvio e la barra non promettono un'installazione che non succede (segnalazione n. 49, #4767).
    file = modificati(r)
    # Il caso più frequente col clone (14/11/2026, S2): Claude Code riscrive settings.json da solo (un permesso
    # "sempre", /config), e quel file bastava a fermare ogni rilascio. Se è l'unico, la chiusura lo salva con un commit
    # suo (salva_settings) e l'aggiornamento lo unisce come JSON con unisci-settings.py. Con un segreto dentro resta
    # fermo: un commit automatico non lo deve mai salvare.
    if file == ["settings.json"] and not segreto_in_settings(r):
        return dict(stato, stato="pronto", motivo="", salva_settings=True)
    if file:
        elenco = ", ".join(file[:5]) + (f" e altri {len(file) - 5}" if len(file) > 5 else "")
        return dict(stato, stato="bloccato", modifiche=file,
                    motivo=f"hai modifiche non ancora salvate con un commit ({elenco})")
    return dict(stato, stato="pronto", motivo="")


def modificati(r: Path) -> list:
    """I file tracciati con modifiche non salvate, archivi della persona esclusi: la stessa domanda di
    modificati() in bin/aggiorna-applica.sh, che resta il controllo che decide. Se git non risponde, la
    lista è vuota e decide la procedura."""
    p = git(r, "status", "--porcelain", "--untracked-files=no", "--", ".", *ARCHIVI_PERSONALI)
    if p.returncode != 0:
        return []
    return [x[3:] for x in p.stdout.splitlines() if x.strip()]


def segreto_in_settings(r: Path) -> bool:
    """Vero se le righe nuove di settings.json, rispetto all'ultimo commit, hanno la forma di un segreto, con i pattern di
    hooks/commit-secret-gate.py (HIGH_CONF). Senza la guardia, o se non si legge, vale vero: nel dubbio niente commit."""
    # Contro HEAD: con il file già in stage "git diff" è vuoto, e il segreto entrava nel commit automatico (#8042).
    diff = git(r, "diff", "HEAD", "--no-color", "--no-ext-diff", "--no-textconv", "-U0", "--", "settings.json")
    if diff.returncode != 0:
        return True
    righe = "\n".join(x[1:] for x in diff.stdout.splitlines() if x.startswith("+") and not x.startswith("+++"))
    try:
        testo = (r / "hooks" / "commit-secret-gate.py").read_text(encoding="utf-8")
        blocco = re.search(r"^HIGH_CONF = \[\n(.*?)^\]", testo, re.M | re.S)
        schemi = re.findall(r'^\s*\(r"((?:[^"\\]|\\.)*)",', blocco.group(1), re.M) if blocco else []
    except OSError:
        return True
    if not schemi:
        return True
    try:
        return any(re.search(s, righe) for s in schemi)
    except re.error:
        return True


def salva_settings(r: Path) -> str:
    """Salva settings.json con un commit suo, prima dell'aggiornamento (S2). L'identità di git della persona se c'è,
    altrimenti quella di Arturo; gli hook di commit della persona girano. Restituisce il motivo se non riesce."""
    identita = []
    if not git(r, "config", "user.email").stdout.strip():
        identita = ["-c", "user.name=Arturo", "-c", "user.email=arturo@localhost"]
    p = git(r, *identita, "commit", "-q", "-m", "settings.json salvato da Arturo prima dell'aggiornamento",
            "--", "settings.json", timeout=60)
    if p.returncode != 0:
        return (p.stderr or p.stdout).strip().splitlines()[-1][:160] if (p.stderr or p.stdout).strip() \
            else "commit non riuscito"
    return ""


def processi_claude() -> int:
    """Le sessioni di Claude Code aperte su questo computer (l'app desktop non conta)."""
    prova = os.environ.get("ARTURO_ALTRE_SESSIONI")
    if prova is not None:
        return int(prova) if prova.isdigit() else 0
    try:
        if os.name == "nt":
            comando = ("Get-CimInstance Win32_Process -Filter \"Name='claude.exe' or Name='node.exe'\" | "
                       "ForEach-Object { \"$($_.ExecutablePath)`t$($_.CommandLine)\" }")
            uscita = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", comando],
                                    capture_output=True, text=True, timeout=30).stdout
            return conta_sessioni(uscita.splitlines(), windows=True)
        uscita = subprocess.run(["ps", "-Ao", "args="], capture_output=True, text=True, timeout=30).stdout
        return conta_sessioni(uscita.splitlines(), windows=False)
    except (OSError, subprocess.SubprocessError, ValueError):
        return 1  # nel dubbio una sessione è aperta: si rimanda


# I processi di servizio di Claude Code dalla 2.1.31x: il daemon delle sessioni in background e le sessioni di
# riserva già pronte (bg-spare, bg-pty-host). Non sono una sessione della persona: contati, l'aggiornamento si
# rinviava a ogni chiusura e a ogni avvio, per sempre (9/11/2026: tre installazioni ferme alla v0.2.3 dal 6/11).
# Il servizio si riconosce dai primi argomenti: una sessione con la parola "daemon" nel prompt non è un servizio
# (review del 9/11/2026, #5102).
SERVIZI_CLAUDE = re.compile(r"(?:daemon run|bg-spare --bg-spare|bg-pty-host --bg-pty-host)(?=\s|$)")


def e_claude(prog: str) -> bool:
    """Il programma è Claude Code, anche avviato come "Claude": su macOS il nome vale con ogni maiuscola (segnalazione
    169, 29/12/2026). L'app desktop, /Applications/Claude.app/…/Claude, non è una sessione e resta fuori."""
    nome = os.path.basename(prog)
    return nome == "claude" or (nome.lower() == "claude" and ".app/" not in prog)


def programma(riga: str) -> str:
    """Il programma di una riga di `ps -Ao args=`: il primo pezzo, oppure un percorso con spazi che finisce in
    /claude e che esiste. Con una home come "/Users/Mario Rossi" il primo pezzo era "/Users/Mario": la sessione
    non contava, e migra partiva con una sessione aperta (revisione del 20/11, bug 20)."""
    riga = riga.strip()
    primo = riga.split(None, 1)[0] if riga else ""
    if e_claude(primo):
        return primo
    for m in re.finditer(r"/claude(?=\s|$)", riga):
        candidato = riga[:m.end()]
        if " " in candidato and os.path.isabs(candidato) and os.path.isfile(candidato):
            return candidato
    return primo


def _dopo_il_programma(argomenti: str, prog: str = "") -> str:
    """Gli argomenti dopo il programma, a spazi singoli. Su Windows il programma con spazi sta fra virgolette."""
    a = argomenti.strip()
    if prog and a.startswith(prog):
        resto = a[len(prog):]
    elif a.startswith('"') and a.find('"', 1) > 0:
        resto = a[a.find('"', 1) + 1:]
    else:
        resto = a.split(None, 1)[1] if len(a.split(None, 1)) > 1 else ""
    return " ".join(resto.split())


def conta_sessioni(righe: list, windows: bool) -> int:
    """Quante righe dei processi sono sessioni di Claude Code. Il ponte con Chrome
    (`claude --chrome-native-host`) non è una sessione: resta acceso finché Chrome è aperto, e contato
    rimandava l'aggiornamento per sempre (segnalazione n. 7, 20/10/2026)."""
    conta = 0
    for riga in righe:
        if not riga.strip() or "--chrome-native-host" in riga:
            continue
        if windows:
            if SERVIZI_CLAUDE.match(_dopo_il_programma(riga.split("\t", 1)[-1])):
                continue
            if "AnthropicClaude" not in riga and "WindowsApps" not in riga and \
                    (re.search(r"\\\.local\\bin\\claude\.exe", riga, re.I) or "claude-code" in riga.lower()):
                conta += 1
            continue
        prog = programma(riga)
        if SERVIZI_CLAUDE.match(_dopo_il_programma(riga, prog)):
            continue
        if e_claude(prog) or "@anthropic-ai/claude-code" in riga:
            conta += 1
    return conta


def cmd_stato(r: Path) -> int:
    """Per l'avvio della sessione: righe da dire a Claude, solo se c'è qualcosa."""
    righe = []
    annuncio = r / "session-env" / "aggiornamenti-annuncio"
    if not annuncio.exists():
        righe.append("ARTURO: da questa versione Arturo si aggiorna da solo alla chiusura della sessione, solo con "
                     "rilasci firmati da chi lo mantiene. La barra in basso dice quando ce n'è uno. Per tenerlo a mano: "
                     "python3 ~/.claude/bin/arturo aggiornamenti manuali. Dillo alla persona in una frase.")
        try:
            annuncio.parent.mkdir(parents=True, exist_ok=True)
            annuncio.write_text(time.strftime("%Y-%m-%d"), encoding="utf-8")
        except OSError:
            pass
    esito = leggi(file_esito(r))
    rinviato = fallito = ""
    # Un rinvio si installa solo all'apertura di Claude Code (#4732, 4/11/2026). SessionStart scatta anche
    # dopo /clear, /compact e una ripresa, col processo di prima vivo: un rilascio che cambia o toglie un mod
    # glielo leva sotto i piedi, e Claude Code carica il mod nuovo solo all'apertura dopo. Così la rotazione
    # automatica (/clear e /inizio) restava senza il tool ruota. ARTURO_AVVIO è il "source" dell'hook:
    # vuoto vale come apertura, per chi lancia `stato` a mano.
    a_freddo = os.environ.get("ARTURO_AVVIO", "startup") in ("", "startup")
    if esito and not esito.get("mostrato"):
        if esito.get("esito") == "APPLICATO":
            righe.append(f"ARTURO: aggiornato a {esito.get('versione')} alla chiusura della sessione. /novita racconta "
                         "cosa cambia.")
            for nome in esito.get("commentate") or []:
                righe.append(f"ARTURO: l'aggiornamento ha cambiato {nome}, e le righe che la persona ci aveva aggiunto sono "
                             f"ora in personale/{Path(nome).name}, commentate: non girano più. Diglielo in una frase e "
                             "rileggile con lei: quelle che servono tornano attive togliendo il commento.")
        elif esito.get("esito") == "RINVIATO":
            rinviato = esito.get("versione", "")
        else:
            fallito = esito.get("versione", "")
            righe.append(f"ARTURO: l'aggiornamento automatico a {esito.get('versione')} non è partito "
                         f"({esito.get('riga') or 'motivo sconosciuto'}). Scaricalo con /aggiorna.")
        try:
            # Il rinvio visto dopo un /clear resta da mostrare: lo installa l'apertura dopo.
            if a_freddo or esito.get("esito") != "RINVIATO":
                scrivi(file_esito(r), dict(esito, mostrato=True))
        except OSError:
            pass
    righe.extend(conflitti_da_dire(r))
    stato = calcola(r)
    vecchio = leggi(file_stato(r))
    stato["controllato"] = vecchio.get("controllato", 0)  # calcola non scarica: l'ultimo controllo resta quello
    try:
        scrivi_stato(r, stato)
        stato = dict(stato, **{k: v for k, v in leggi(file_stato(r)).items() if k in ("pronto_da", "chiusura_vera")})
    except OSError:
        pass
    if stato["stato"] == "pronto" and rinviato == stato["versione"] and not a_freddo:
        righe.append(f"ARTURO: la versione {rinviato} si installa alla prossima chiusura di una sessione o alla prossima "
                     "apertura di Claude Code, non dopo un /clear: la sessione aperta tiene i suoi strumenti.")
    elif stato["stato"] == "pronto" and rinviato == stato["versione"] and processi_claude() <= 1             and avvia_staccato(r, "applica", "--avvio"):
        # Un rilascio rinviato si installa all'avvio dopo, se questa è l'unica sessione (3/11/2026): un'installazione è
        # restata indietro al 23/10 perché alla chiusura c'era sempre un'altra sessione aperta, e l'attesa scadeva.
        righe.append(f"ARTURO: installo ora la versione {rinviato}, rinviata alla chiusura scorsa perché c'era un'altra "
                     "sessione aperta. Se un hook dà errore, riapri la sessione. Dillo alla persona in una frase.")
    elif fermo_da_un_giorno(stato) and fallito != stato["versione"]:
        righe.append(f"ARTURO: la versione {stato['versione']} aspetta da più di 24 ore una chiusura vera di Claude Code: "
                     f"{RIAPRI}, né la rotazione. Dillo alla persona in una frase.")
    elif stato["stato"] == "pronto" and rinviato == stato["versione"]:
        righe.append(f"ARTURO: la versione {rinviato} non si è installata alla chiusura scorsa, perché un'altra "
                     "sessione di Claude Code era ancora aperta. Si installa alla prossima chiusura di una sessione, anche "
                     "con altre aperte, all'avvio di una sessione sola, oppure subito con /aggiorna. Se dopo una sessione "
                     "rimasta aperta dà errori, chiudila e riaprila. Dillo alla persona in una frase.")
    elif stato["stato"] == "pronto" and fallito == stato["versione"]:
        pass  # la riga di "non è partito" basta: dire anche "si installa da sola" la contraddice (n. 49)
    elif stato["stato"] == "pronto":
        righe.append(f"ARTURO: c'è la versione {stato['versione']}: si installa da sola alla chiusura della sessione.")
    elif stato.get("modifiche"):
        righe.append(f"ARTURO: la versione {stato['versione']} non si installa da sola: {stato['motivo']}. Si installa "
                     "alla chiusura dopo che le salvi (/fine lo fa), oppure subito con /aggiorna, che le salva col tuo "
                     "sì. Dillo alla persona in una frase.")
    elif stato.get("compromesso"):
        righe.append(f"ARTURO: {COMPROMISSIONE}. {stato['motivo'][0].upper()}{stato['motivo'][1:]}: la versione "
                     f"{stato['versione']} non si installa, né da sola né con /aggiorna. Dillo alla persona con queste "
                     f"parole, e proponi /segnala o la segnalazione privata di SECURITY.md. {CERCA_AVVISO}")
    elif stato.get("non_verificabile"):
        righe.append(f"ARTURO: c'è la versione {stato['versione']}, ma {stato['motivo']}. Non si installa, né da sola "
                     "né con /aggiorna, finché git e OpenSSH non sono aggiornati. Dillo alla persona in una frase: "
                     "non è un problema di sicurezza.")
    elif stato["stato"] in ("manuale", "bloccato"):
        righe.append(f"ARTURO: c'è un aggiornamento ({stato['versione']}): scaricalo con /aggiorna. "
                     f"Non si installa da solo: {stato['motivo']}.")
    if righe:
        print("\n".join(righe))
    return 0


def conflitti_da_dire(r: Path) -> list:
    """Le cartelle nuove di personale/conflitti (bin/aggiorna-applica.sh, 3/11/2026): una riga per l'avvio, una
    volta sola per cartella. Il registro di quelle già dette sta in session-env/conflitti-detti.json."""
    cartella = r / "personale" / "conflitti"
    detti_f = r / "session-env" / "conflitti-detti.json"
    detti = leggi(detti_f).get("detti", [])
    nuove = sorted(d for d in (cartella.iterdir() if cartella.is_dir() else []) if d.is_dir() and d.name not in detti)
    if not nuove:
        return []
    righe = []
    for d in nuove:
        try:
            file = [x for x in (d / "FILE.txt").read_text(encoding="utf-8").splitlines() if x.strip()]
        except OSError:
            file = []
        versione = ""
        try:
            versione = (d / "VERSIONE.txt").read_text(encoding="utf-8").strip()
        except OSError:
            pass
        cosa = ", ".join(file[:5]) + (f" e altri {len(file) - 5}" if len(file) > 5 else "") if file else             "una copia di prova che aspettava (copia-in-attesa.patch)"
        righe.append(f"ARTURO: nell'aggiornamento{' a ' + versione if versione else ''} le modifiche della persona a {cosa} "
                     f"andavano in conflitto col rilascio: ora c'è la versione di Arturo, e le sue stanno in "
                     f"personale/conflitti/{d.name} (differenze.patch dice cosa aveva cambiato). Diglielo in una frase e "
                     "proponi di riportarle nell'Orsa: personale/<comando>.md, una skill sua, un'impostazione .local.")
    try:
        scrivi(detti_f, {"detti": detti + [d.name for d in nuove]})
    except OSError:
        pass
    return righe


def avvia_staccato(r: Path, *comando: str) -> bool:
    """Lancia questo file con `comando` staccato dalla sessione, come fa hooks/session-end.sh: l'uscita va in
    session-env/aggiornamento.log. ARTURO_BASH arriva da chi chiama (session-start.sh passa il suo $BASH): su
    Windows `bash` del PATH può essere quello di WSL."""
    if manuali(r):
        return False
    try:
        (r / "session-env").mkdir(parents=True, exist_ok=True)
        log = open(r / "session-env" / "aggiornamento.log", "ab")
    except OSError:
        return False
    # ARTURO_STACCATO: il processo staccato non stampa la riga per la persona (lanciato_dalla_persona).
    opzioni = {"stdin": subprocess.DEVNULL, "stdout": log, "stderr": log, "cwd": str(r),
               "env": dict(os.environ, ARTURO_STACCATO="1")}
    if os.name == "nt":
        opzioni["creationflags"] = 0x08000000 | 0x00000200  # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP: con DETACHED_PROCESS ogni git figlio apriva una finestra
    else:
        opzioni["start_new_session"] = True
    try:
        subprocess.Popen([sys.executable, os.path.realpath(__file__), *comando], **opzioni)
        return True
    except OSError:
        return False
    finally:
        log.close()


def cmd_firmato(r: Path) -> int:
    """Per /aggiorna: stampa l'ultimo rilascio della sorgente solo se la firma è valida (uscita 0).
    Senza rilasci esce con 1, con una firma che manca o non torna esce con 3 e lo dice, se la firma
    non si può verificare su questo computer esce con 4. Un rilascio già installato si stampa senza
    verifica, come in calcola: un tag vecchio senza firma non è un allarme. Non scarica niente: il
    fetch lo fa chi chiama. main non si applica mai, solo questo tag.
    Col segno della storia riscritta esce con 6 (revisione del 10/11/2026, AGG-1): prima /aggiorna applicava se il
    controllo automatico aveva già scaricato, perché il suo confronto vedeva main già aggiornato."""
    tag = ultimo_tag(r, sorgente(r))
    if not tag:
        print("NESSUN RILASCIO: la sorgente degli aggiornamenti non ha tag di rilascio. Non applico niente.",
              file=sys.stderr)
        return 1
    commit = git(r, "rev-list", "-n", "1", tag).stdout.strip()
    if commit and git(r, "merge-base", "--is-ancestor", commit, "HEAD").returncode == 0:
        print(tag)
        return 0
    if file_storia(r).exists():
        print("STORIA RISCRITTA: la versione pubblicata di Arturo non discende più da quella che questa copia "
              "conosceva. Non applico niente.", file=sys.stderr)
        return 6
    motivo, compromesso = verifica_firma(r, tag)
    if motivo and compromesso:
        print(f"POSSIBILE COMPROMISSIONE: {COMPROMISSIONE.split(': ', 1)[1]} ({motivo}). Non applico niente: "
              "si segnala con /segnala, o in privato come dice SECURITY.md.", file=sys.stderr)
        return 3
    if motivo:
        print(f"FIRMA NON VERIFICABILE: {motivo}. Non applico niente. Non è un problema di sicurezza: aggiorna "
              "git e OpenSSH, poi rilancia /aggiorna.", file=sys.stderr)
        return 4
    print(tag)
    return 0


def file_storia(r: Path) -> Path:
    return r / "session-env" / "aggiornamento-storia-riscritta.json"


def cmd_storia_vista(r: Path) -> int:
    """Il sì della persona alla storia riscritta (AGG-1): il segno si cancella, e il calcolo dopo non blocca
    più ogni rilascio. Prima il file restava per sempre e la copia non si aggiornava più da sola."""
    f = file_storia(r)
    if not f.exists():
        print("Nessun segno di storia riscritta.")
        return 0
    f.unlink()
    print("Segno della storia riscritta cancellato: rilancia il controllo di /aggiorna.")
    return 0


def cmd_controlla(r: Path, forza: bool = False) -> int:
    vecchio = leggi(file_stato(r))
    if not forza and time.time() - float(vecchio.get("controllato") or 0) < ORA:
        return 0
    scarica(r, sorgente(r))
    try:
        scrivi_stato(r, calcola(r))
    except OSError:
        pass
    return 0


def cmd_applica(r: Path, ammesse: int = 0, fare=None, occupato: int = 0) -> int:
    """Un'applicazione alla volta, col lucchetto session-env/aggiornamento.lock. `fare` è la procedura (di serie
    _applica, quella del clone); `occupato` è l'uscita se un'altra applicazione è in corso. Col plugin lo stesso
    lucchetto vale per la chiusura e per /aggiorna: mai due `claude plugin update` insieme (10/11/2026).
    Lanciato da avvia_dal_tag il lucchetto è già del processo che l'ha lanciato, e aspetta che finisca."""
    if os.environ.get("ARTURO_DA_TAG"):
        return fare(r) if fare else _applica(r, ammesse)
    blocco = r / "session-env" / "aggiornamento.lock"
    try:
        blocco.parent.mkdir(parents=True, exist_ok=True)
        blocco.mkdir()
    except FileExistsError:
        try:
            letto = _testo_lucchetto(blocco)
            if not _lucchetto_orfano(blocco) and time.time() - blocco.stat().st_mtime < 900:
                return occupato  # un'altra applicazione è in corso
            # Un lucchetto orfano si toglie solo se è ancora quello letto: prima lo toglieva con rmtree chiunque
            # lo vedesse orfano, anche il lucchetto appena preso da un'altra chiusura (rilievo n. 38).
            if not _togli_orfano(blocco, letto):
                return occupato
            blocco.mkdir()
        except FileExistsError:
            return occupato
        except OSError:
            return 1
    except OSError:
        return 1
    senza_pid = False
    try:
        (blocco / "pid").write_text(str(os.getpid()), encoding="utf-8")
    except FileNotFoundError:
        return occupato  # un'altra chiusura ha appena spostato la cartella per controllarla: resta sua
    except OSError:
        senza_pid = True
    # Due processi possono aver visto lo stesso lucchetto orfano: resta quello che rilegge il proprio pid.
    if not senza_pid and _pid_lucchetto(blocco) != os.getpid():
        return occupato
    try:
        return fare(r) if fare else _applica(r, ammesse)
    finally:
        # Solo il lucchetto proprio: dopo 900 secondi un altro processo può averlo preso (review del 10/11/2026).
        if _pid_lucchetto(blocco) == os.getpid() or (senza_pid and not (blocco / "pid").exists()):
            shutil.rmtree(str(blocco), ignore_errors=True)


def _testo_lucchetto(blocco: Path) -> str:
    try:
        return (blocco / "pid").read_text(encoding="ascii", errors="replace")
    except FileNotFoundError:
        return ""


def _togli_orfano(blocco: Path, letto: str) -> bool:
    """Toglie il lucchetto orfano con radici.togli_se_uguale: rilegge il pid e lo toglie dentro una guardia.
    Una copia vecchia riceve questo script prima di hooks/radici.py (_moduli): lì, per quel giro, il modo di prima."""
    try:
        from radici import togli_se_uguale  # noqa: PLC0415
    except ImportError:
        shutil.rmtree(str(blocco), ignore_errors=True)
        return True
    return togli_se_uguale(blocco, letto)


def _pid_lucchetto(blocco: Path) -> int:
    try:
        return int((blocco / "pid").read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return 0


def _lucchetto_orfano(blocco: Path) -> bool:
    """Vero se il processo che ha preso il lucchetto non c'è più (computer spento a metà installazione): senza,
    per 15 minuti la chiusura taceva e /aggiorna diceva "si sta già aggiornando" (review del 10/11/2026).
    Su Windows os.kill(pid, 0) chiude il processo: lì resta solo la scadenza."""
    pid = _pid_lucchetto(blocco)
    if not pid or os.name == "nt":
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return True
    except (OSError, OverflowError, ValueError):  # un file pid rotto: resta la scadenza
        return False
    return False


def _rinnova_lucchetto() -> None:
    """Prima del passo lungo (claude plugin update): la scadenza del lucchetto riparte da qui."""
    try:
        os.utime(str(radice() / "session-env" / "aggiornamento.lock"), None)
    except OSError:
        pass


def avvia_dal_tag(r: Path, ammesse: int):
    """Il controllo lo fa il codice del rilascio in arrivo, non quello installato (14/11/2026, S2). Prima decideva
    calcola() della copia installata, e un suo difetto fermava anche il rilascio che lo correggeva. Qui resta solo la
    verifica della firma, con la chiave già installata: se il tag è firmato e porta un bin/aggiornamenti.py diverso,
    quello gira al posto di questo, con lo stesso lucchetto e la stessa chiave. Restituisce la sua uscita, oppure None
    se decide questo codice (nessun rilascio nuovo, firma che non torna, stesso file, lancio non riuscito)."""
    src = sorgente(r)
    tag = ultimo_tag(r, src)
    commit = git(r, "rev-list", "-n", "1", tag).stdout.strip() if tag else ""
    if not commit or git(r, "merge-base", "--is-ancestor", commit, "HEAD").returncode == 0:
        return None
    motivo, _ = verifica_firma(r, tag)
    # Il tag si rilegge dopo la verifica: il file si prende dal commit verificato, mai da un ref spostato intanto.
    if motivo or git(r, "rev-list", "-n", "1", tag).stdout.strip() != commit:
        return None
    nuovo = git(r, "show", f"{commit}:bin/aggiornamenti.py")
    try:
        mio = Path(os.path.realpath(__file__)).read_text(encoding="utf-8")
    except OSError:
        mio = ""
    if nuovo.returncode != 0 or not nuovo.stdout.strip() or nuovo.stdout == mio:
        return None
    lavoro = Path(tempfile.mkdtemp(prefix="arturo-dal-tag."))
    try:
        script = lavoro / "aggiornamenti.py"
        with open(str(script), "w", encoding="utf-8", newline="\n") as uscita:
            uscita.write(nuovo.stdout)
        p = subprocess.run([sys.executable, str(script), "applica", *(["--avvio"] if ammesse else [])],
                           stdin=subprocess.DEVNULL, cwd=str(r), timeout=1500,
                           env=dict(os.environ, ARTURO_DA_TAG=tag, ARTURO_RADICE=str(r)))
        return p.returncode
    except subprocess.TimeoutExpired:
        return 1  # il rilascio ha provato e non ha finito: questo codice non riparte sopra il suo lavoro
    except (OSError, subprocess.SubprocessError):
        return None
    finally:
        togli_cartella(lavoro)


def _applica(r: Path, ammesse: int = 0) -> int:
    """ammesse: le sessioni che possono restare aperte. 0 alla chiusura; 1 all'avvio (`applica --avvio`),
    dove la sessione che parte è una."""
    if manuali(r) or not git(r, "remote").stdout.strip():
        return 0
    dal_tag = bool(os.environ.get("ARTURO_DA_TAG"))
    # Prima si guarda se c'è qualcosa da installare: aspettare le sessioni senza motivo terrebbe
    # vivo un processo (e il suo log) per niente. Il processo lanciato da avvia_dal_tag ha già scaricato.
    if not dal_tag:
        scarica(r, sorgente(r))
        rc = avvia_dal_tag(r, ammesse)
        if rc is not None:
            return rc
    stato = calcola(r)
    # Solo la chiusura vera conta per fermo_da_un_giorno: `applica --avvio` è un'apertura.
    scrivi_stato(r, stato, chiusura=ammesse == 0)
    if stato["stato"] != "pronto":
        if stato["stato"] != "aggiornato":
            _segnala_ostacolo(r, stato)
        return 0
    limite = time.time() + float(os.environ.get("ARTURO_ATTESA_MAX", ATTESA_MAX))
    # Un rilascio già rinviato una volta non aspetta più le altre sessioni (#4074, 2/11/2026): chi
    # tiene sempre una sessione aperta restava indietro per giorni, come un'installazione al 23/10. Le sessioni rimaste
    # aperte leggono gli hook nuovi da subito, come dopo un /aggiorna; i mod cambiano alla loro riapertura.
    attende = ammesse > 0 or not rinvio_in_attesa(r, stato)
    while attende and processi_claude() > ammesse:
        if time.time() >= limite:
            _segnala_ostacolo(r, stato, "rinviato")
            # Un'altra sessione è aperta: la installa la chiusura dopo. L'esito resta scritto, così
            # l'avvio dopo dice perché non è successo, invece di ripetere che si installa da sola.
            _esito(r, stato["versione"], "RINVIATO", "un'altra sessione di Claude Code era ancora aperta")
            return 0
        time.sleep(2)
    stato = calcola(r)
    if stato["stato"] != "pronto":
        return 0
    if stato.get("salva_settings"):
        motivo = salva_settings(r)
        if motivo:
            _segnala_ostacolo(r, dict(stato, modifiche=["settings.json"]))
            return _esito(r, stato["versione"], "APPLICAZIONE NON PARTITA",
                          f"settings.json ha modifiche non salvate e il commit non è riuscito ({motivo})")
    tag, src = stato["versione"], stato["sorgente"]
    lavoro = Path(tempfile.mkdtemp(prefix="arturo-aggiorna."))
    try:
        procedura = lavoro / "aggiorna-applica.sh"
        testo = git(r, "show", f"{tag}:bin/aggiorna-applica.sh")
        if testo.returncode != 0 or not testo.stdout.strip():
            _segnala_ostacolo(r, stato, "non-partito")
            return _esito(r, tag, "APPLICAZIONE NON PARTITA", "il rilascio non ha la procedura di applicazione")
        with open(str(procedura), "w", encoding="utf-8", newline="\n") as uscita:  # write_text(newline=) vuole Python 3.10
            uscita.write(testo.stdout)
        bash = os.environ.get("ARTURO_BASH") or shutil.which("bash") or "bash"
        modo = "merge" if src == "upstream" else "rebase"
        p = subprocess.run([bash, str(procedura), str(r), modo, tag], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=600, cwd=str(r),
                           env=dict(os.environ, ARTURO_AGGIORNA_AUTOMATICO="1"))
    except (OSError, subprocess.SubprocessError) as errore:
        _segnala_ostacolo(r, stato, "non-partito")
        return _esito(r, tag, "APPLICAZIONE NON PARTITA", str(errore)[:200])
    finally:
        togli_cartella(lavoro)
    righe = [x for x in (p.stdout + p.stderr).splitlines() if x.strip()]
    i = next((n for n, x in enumerate(righe) if re.match(r"^(APPLICATO|GIÀ AGGIORNATO|APPLICAZIONE|RIPRISTINO)", x)), -1)
    esito = righe[i] if i >= 0 else ""
    if esito.endswith(":"):
        # "questi file hanno modifiche tue…:" e l'elenco sotto, rientrato: l'avvio dice quali file (n. 49).
        sotto = [x.strip() for x in righe[i + 1:i + 6] if x.startswith("  ")]
        if sotto:
            esito += " " + ", ".join(sotto)
    if esito.startswith("GIÀ AGGIORNATO"):
        scrivi_stato(r, calcola(r))
        return 0
    parola = "APPLICATO" if esito.startswith("APPLICATO") else (esito.split(":")[0] or "FALLITO")
    # Le righe aggiunte a un hook di sessione che separa ha spostato, commentate, in personale/: non girano più, e
    # l'avvio lo dice una volta (finding 22 del 7/11/2026). /aggiorna le rilegge con la persona; qui nessuno le vedeva.
    commentate = [re.sub(r"^\s*SEPARATO:\s*", "", x).split(" -> ")[0].strip() for x in righe
                  if "SEPARATO:" in x and "righe commentate" in x]
    _esito(r, tag, parola, esito[:240], commentate=commentate[:10])
    if parola == "APPLICAZIONE NON PARTITA":
        attesa = "copia di prova con un conflitto aspetta" in esito
        _segnala_ostacolo(r, stato, "bloccato-attesa" if attesa else "non-partito")
    scrivi_stato(r, calcola(r))
    return 0 if parola == "APPLICATO" else 1


def _moduli():
    """fiducia e radici si caricano solo col plugin: l'aggiornamento della copia in ~/.claude non deve
    dipendere da file arrivati dopo, come una copia ferma a prima di F3 che riceve questo script."""
    import fiducia  # noqa: PLC0415
    import radici  # noqa: PLC0415
    return fiducia, radici


def modo_plugin() -> bool:
    """Vero se questo codice gira dalla cache dei plugin (niente git accanto): strati F3."""
    try:
        fiducia, radici = _moduli()
    except ImportError:
        return False
    return fiducia.plugin(radici.radice_arturo())


def _cerca_claude() -> str:
    # ARTURO_CLAUDE vale solo se indica un programma che c'è: in Git Bash `command -v claude` dà un percorso
    # POSIX che Python su Windows non sa lanciare, e batteva il ripiego (review del 10/11/2026).
    dato = os.environ.get("ARTURO_CLAUDE") or ""
    scelto = (shutil.which(dato) if dato else None) or shutil.which("claude")
    if scelto:
        return scelto
    for cartella in (Path.home() / ".local" / "bin", Path.home() / ".claude" / "local"):
        for nome in (("claude.exe", "claude.cmd") if os.name == "nt" else ("claude",)):
            if (cartella / nome).is_file():
                return str(cartella / nome)
    return ""


_SENZA_CLAUDE = []  # pieno dopo un'attesa andata a vuoto: le chiamate dopo, nello stesso processo, non aspettano


def programma_claude(attesa: float = ATTESA_CLAUDE) -> str:
    """La CLI di Claude Code. Il processo staccato della chiusura può avere un PATH senza `claude` (app desktop,
    shell senza ~/.local/bin): si provano i due posti dove Claude Code si installa. Se manca, riprova ogni 0,2 s
    per `attesa` secondi: l'aggiornatore di Claude Code la reinstalla con npm e il link manca per 4-5 s (#6683)."""
    scade = time.monotonic() + (0 if _SENZA_CLAUDE else attesa)
    while True:
        trovato = _cerca_claude()
        if trovato:
            return trovato
        if time.monotonic() >= scade:
            _SENZA_CLAUDE.append(True)
            return "claude"
        time.sleep(0.2)


def _claude(*argomenti, timeout: int = 300, env_extra: dict = None) -> subprocess.CompletedProcess:
    """`claude plugin <argomenti>`. env_extra aggiunge variabili all'ambiente, anche nel ripiego via HTTPS: la usa
    `arturo migra`, che lancia la CLI da qui per avere lo stesso ripiego (revisione del 4/12/2026, rilievo n. 18)."""
    comando = [programma_claude(), "plugin", *argomenti]
    # `claude plugin update` chiude con gli hook di Arturo, e session-end.sh lancia un altro `applica` staccato:
    # lo ferma il lucchetto di cmd_applica (PC09). Niente ARTURO_AGGIORNAMENTI=manuali qui: un processo di
    # servizio di Claude Code nato da questo comando la erediterebbe, e spegnerebbe gli aggiornamenti delle
    # sessioni dopo senza dirlo (review dell'11/11/2026). La migrazione la passa con env_extra: lì Claude Code
    # è chiuso e i file di Arturo stanno uscendo da ~/.claude.
    base = dict(os.environ, **env_extra) if env_extra else None

    def lancia(env: dict = None) -> subprocess.CompletedProcess:
        try:
            return subprocess.run(comando, capture_output=True, text=True, encoding="utf-8", errors="replace",
                                  timeout=timeout, stdin=subprocess.DEVNULL, env=env)
        except (OSError, subprocess.SubprocessError) as errore:
            return subprocess.CompletedProcess(comando, 1, "", str(errore))
    esito = lancia(base)
    # Senza chiave SSH su GitHub install e update falliscono su git@github.com: si riprova una volta via HTTPS.
    if argomenti[:1] in (("install",), ("update",), ("marketplace",)) and errore_ssh(esito):
        esito = lancia(env_https(dict(base or os.environ, GIT_TERMINAL_PROMPT="0")))
    return esito


def installato(orsa: Path, nome: str = "arturo") -> dict:
    """La voce di Arturo in plugins/installed_plugins.json: installPath, version, gitCommitSha. Con `nome` quella di un
    altro plugin dello stesso catalogo (bin/plugin_aggiunti.py)."""
    voci = (leggi(orsa / "plugins" / "installed_plugins.json").get("plugins") or {}).get(f"{nome}@arturo") or []
    voci = [v for v in voci if isinstance(v, dict)]
    return next((v for v in voci if v.get("scope") == "user"), voci[0] if voci else {})


def voce_catalogo(orsa: Path, nome: str = "arturo") -> dict:
    """La voce di Arturo, o del plugin `nome`, nel catalogo scaricato da Claude Code (plugins/known_marketplaces.json)."""
    catalogo = (leggi(orsa / "plugins" / "known_marketplaces.json").get("arturo") or {}).get("installLocation")
    if not catalogo:
        return {}
    dati = leggi(Path(catalogo) / ".claude-plugin" / "marketplace.json")
    return next((p for p in dati.get("plugins") or [] if isinstance(p, dict) and p.get("name") == nome), {})


# La voce di Arturo nel catalogo dice solo quale rilascio installare (7/11/2026). Claude Code unisce al plugin
# anche hooks, mcpServers, commands e le altre chiavi della voce, che il catalogo non firmato potrebbe
# aggiungere a un rilascio firmato senza cambiarne lo sha: ogni chiave fuori da queste è una manomissione.
CHIAVI_VOCE = {"name", "description", "version", "source", "author", "homepage", "repository", "license",
               "keywords", "category", "tags"}
CHIAVI_SORGENTE = {"source", "repo", "url", "ref", "sha"}
# Un indirizzo del catalogo si scarica solo con questi schemi: un testo che comincia con "-" git lo
# leggerebbe come opzione (--upload-pack=<comando>), prima di ogni verifica della firma (7/11/2026).
URL_AMMESSO = re.compile(r"(https://|file://)\S+")


def voce_estranea(voce: dict) -> str:
    """Il motivo, se la voce del catalogo porta chiavi che non servono a scegliere il rilascio; altrimenti ""."""
    estranee = sorted(set(voce) - CHIAVI_VOCE)
    sorgente = voce.get("source")
    if isinstance(sorgente, dict):
        estranee += sorted(f"source.{k}" for k in set(sorgente) - CHIAVI_SORGENTE)
    if estranee:
        chi = "ad Arturo" if voce.get("name") in (None, "arturo") else f"a {voce['name']}"
        return f"il catalogo aggiunge {chi} componenti non firmati ({', '.join(estranee[:4])})"
    return ""


# Il catalogo intero, non la sola voce di Arturo (23/12/2026). Un fork può non firmare il suo ramo `catalogo`, e Claude Code ne segue
# anche le chiavi in cima: con `renames` e senza la voce "arturo" toglieva Arturo, scaricava un plugin non firmato e lo
# faceva partire all'apertura dopo (prova con la CLI 2.1.356). Una chiave o un plugin nuovo entrano qui un rilascio
# prima di uscire nel catalogo, o chi ha la versione vecchia vede una compromissione. La copia di queste regole in
# sito/installa.sh (ramo landing-v2) cambia insieme.
CHIAVI_CATALOGO = {"$schema", "name", "owner", "description", "plugins"}
NOMI_CATALOGO = ("arturo", "arturo-grafica")
MARKETPLACE = ".claude-plugin/marketplace.json"


def catalogo_estraneo(dati: dict) -> str:
    """Il motivo, se il catalogo fa altro che scegliere il rilascio di Arturo e della grafica; altrimenti "". `dati` è
    il file letto: uno vuoto o rotto è un guasto, non una compromissione, e lo decide chi chiama."""
    estranee = sorted(set(dati) - CHIAVI_CATALOGO)
    if estranee:
        return f"il catalogo ha voci che Arturo non usa ({', '.join(estranee[:4])})"
    if dati.get("name") not in (None, "arturo"):
        return "il catalogo non si chiama più arturo"
    voci = dati.get("plugins")
    voci = voci if isinstance(voci, list) else []
    nomi = [str(v.get("name")) if isinstance(v, dict) else "senza nome" for v in voci]
    altri = sorted(set(nomi) - set(NOMI_CATALOGO))
    if altri:
        return f"il catalogo elenca un plugin che non è di Arturo ({', '.join(altri[:3])[:80]})"
    if "arturo" not in nomi:
        return "il catalogo non elenca più Arturo"
    if len(nomi) != len(set(nomi)):
        return "il catalogo elenca due volte lo stesso plugin"
    for voce in voci:
        motivo = voce_estranea(voce)
        if motivo:
            return motivo
        # Una sorgente dentro il catalogo ("./cartella") o un comando porterebbero codice che nessun tag firma.
        sorgente = voce.get("source")
        if sorgente is not None and not (isinstance(sorgente, dict) and sorgente.get("source") in ("github", "url")):
            return f"il catalogo prende {voce['name']} da una sorgente che Arturo non sa verificare"
    return ""


def file_catalogo(orsa: Path):
    """Il marketplace.json che Claude Code ha scaricato, o None se il catalogo di Arturo non c'è."""
    dove = (leggi(orsa / "plugins" / "known_marketplaces.json").get("arturo") or {}).get("installLocation")
    return Path(str(dove)) / MARKETPLACE if dove else None


def leggi_catalogo(orsa: Path) -> dict:
    f = file_catalogo(orsa)
    return leggi(f) if f else {}


# Il repository di chi mantiene Arturo, in ogni forma che Claude Code registra. Solo lì il catalogo deve essere firmato:
# un fork pubblica il suo, con la sua chiave o senza.
CATALOGO_UFFICIALE = re.compile(r"(?:(?:https?|ssh|git)://(?:[^/@\s]+@)?(?:www\.)?github\.com(?::\d+)?/|(?:[^/@\s]+@)?github\.com:/?)"
                                r"stellakamikaze/arturo(?:\.git)?/*", re.I)


def catalogo_in_arrivo(sorgente: dict, orsa: Path) -> tuple:
    """(dati, errore, motivo): il catalogo com'è adesso all'indirizzo che Claude Code ha registrato, letto senza passare da
    Claude Code. `errore` se non si scarica o non si legge. `motivo` se è quello di chi mantiene Arturo e la firma manca o
    non torna: è un allarme. Su un computer che non sa controllare le firme si va avanti, e decide il tag. ({}, "", "") se
    la sorgente è di un tipo che non si legge prima (un indirizzo messo a mano): lì resta il controllo sul file, dopo."""
    tipo, ref = sorgente.get("source"), str(sorgente.get("ref") or "HEAD")
    if tipo in ("directory", "file"):
        f = Path(str(sorgente.get("path") or ""))
        return leggi(f / MARKETPLACE if tipo == "directory" else f), "", ""
    if tipo == "github" and re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", str(sorgente.get("repo"))):
        url = f"https://github.com/{sorgente['repo']}.git"
    elif tipo == "git" and re.fullmatch(r"[^-\s]\S*", str(sorgente.get("url") or "")):
        url = sorgente["url"]
    else:
        return {}, "", ""
    lavoro = Path(tempfile.mkdtemp(prefix="arturo-catalogo."))
    try:
        git(lavoro, "init", "-q")
        scarico = ("fetch", "--quiet", "--depth=1", "--no-tags", "--", url, f"+{ref}:refs/arturo/catalogo")
        esito = git(lavoro, *scarico, timeout=60)
        if errore_ssh(esito):
            esito = git(lavoro, *scarico, timeout=60, https=True)
        if esito.returncode != 0:
            return {}, f"non riesco a scaricare il catalogo ({(esito.stderr or '').strip()[:160]})", ""
        # Il commit, non il ref: un tag col nome del ramo vince nel fetch, e verify-commit su un tag esce senza verificare.
        sha = git(lavoro, "rev-parse", "refs/arturo/catalogo^{commit}").stdout.strip()
        if CATALOGO_UFFICIALE.fullmatch(url):
            fiducia, radici = _moduli()
            firme = fiducia.firmatari_per(radici.radice_arturo(), orsa)
            motivo, compromesso = verifica_commit(lavoro, sha, firme, "il catalogo")
            if compromesso:
                return {}, "", motivo
        testo = git(lavoro, "show", f"{sha}:{sorgente.get('path') or MARKETPLACE}").stdout
        try:
            dati = json.loads(testo)
        except ValueError:
            dati = None
        return (dati, "", "") if isinstance(dati, dict) and dati else ({}, "il catalogo scaricato non si legge", "")
    finally:
        togli_cartella(lavoro)


NON_SCARICATO = 2  # uscita di aggiorna_catalogo: il catalogo non è arrivato, quindi non si sa com'è


def aggiorna_catalogo(orsa: Path, timeout: int = 120) -> tuple:
    """(esito, motivo): `claude plugin marketplace update arturo`, solo dopo aver letto il catalogo che arriva. Con un
    catalogo estraneo o senza la firma Claude Code non lo riceve, e `motivo` dice perché. Senza rete o senza git non si aggiorna niente e
    non è un allarme: resta il catalogo che c'è. Dopo l'aggiornamento il file si rilegge: fra i due scarichi il ramo può
    cambiare, e allora torna quello appena controllato."""
    sorgente = leggi(orsa / "plugins" / "known_marketplaces.json").get("arturo") or {}
    sorgente = sorgente.get("source") if isinstance(sorgente.get("source"), dict) else {}
    atteso, errore, motivo = catalogo_in_arrivo(sorgente, orsa)
    if errore:
        return subprocess.CompletedProcess([], NON_SCARICATO, "", errore), ""
    motivo = motivo or (catalogo_estraneo(atteso) if atteso else "")
    if motivo:
        return subprocess.CompletedProcess([], 1, "", motivo), motivo
    esito = _claude("marketplace", "update", "arturo", timeout=timeout)
    locale = leggi_catalogo(orsa)
    motivo = catalogo_estraneo(locale) if locale else ""
    # Un file diverso da quello controllato non ha la firma guardata: torna l'altro. Senza un motivo non è un allarme, può
    # essere un rilascio uscito in quell'istante, e lo prende il controllo dopo.
    if locale and atteso and sorgente.get("source") in ("github", "git") \
            and (motivo or (esito.returncode == 0 and locale != atteso)):
        try:
            scrivi(file_catalogo(orsa), atteso)
        except OSError:
            pass
    return esito, motivo


# Le parti di una voce del catalogo che portano codice o istruzioni. Claude Code le copia in installed_plugins.json
# (entryDeclarations) all'installazione, e restano lì anche quando il catalogo torna pulito (23/12/2026).
CODICE_VOCE = {"hooks", "mcpServers", "lspServers", "commands", "agents", "skills", "monitors", "outputStyles",
               "workflows", "modules", "channels", "settings", "dependencies", "headersHelper"}


def dichiarazioni_estranee(voce: dict) -> str:
    """Il motivo, se la copia installata porta componenti presi dal catalogo e non dal rilascio firmato. Una chiave che
    Arturo non conosce non è un allarme: Claude Code può aggiungerne di sue."""
    dette = voce.get("entryDeclarations")
    if not isinstance(dette, dict):
        return ""
    estranee = sorted(k for k in CODICE_VOCE & set(dette) if dette[k])
    if dette.get("strict") is False:
        estranee.append("strict")  # la voce del catalogo vale al posto del plugin.json firmato
    return f"Claude Code l'ha installata con componenti non firmati del catalogo ({', '.join(estranee[:4])})" if estranee \
        else ""


def numero(testo: str) -> tuple:
    m = re.search(r"(\d{1,4})\.(\d{1,4})\.(\d{1,6})", testo or "")
    return tuple(int(x) for x in m.groups()) if m else ()


def _ripristina(orsa: Path, prima: dict) -> str:
    """Dopo un controllo fallito su una copia già installata, rimette in installed_plugins.json la voce di prima, se
    la sua cartella c'è ancora (review del 7/11/2026, finding 110). "rimessa" se è riuscito, "scaricata" se no."""
    f = orsa / "plugins" / "installed_plugins.json"
    dati = leggi(f)
    voci = (dati.get("plugins") or {}).get(NOME_PLUGIN)
    if not prima.get("installPath") or not Path(str(prima["installPath"])).is_dir() or not isinstance(voci, list):
        return "scaricata"
    utente = next((i for i, v in enumerate(voci) if isinstance(v, dict) and v.get("scope") == prima.get("scope")), None)
    if utente is None:
        return "scaricata"
    voci[utente] = prima
    try:
        scrivi(f, dati)
    except OSError:
        return "scaricata"
    return "rimessa" if installato(orsa).get("gitCommitSha") == prima.get("gitCommitSha") else "scaricata"


def _barra_ferma(orsa: Path, versione: str = "", togli: bool = False) -> None:
    """Il testo che la barra in basso mostra quando il plugin è spento e la cartella della copia di prima non c'è
    più: lì nessun codice di Arturo può girare, e il comando statusLine dei settings legge questo file (prova con
    la CLI vera dell'11/11/2026, #5319). `togli` lo cancella quando la persona ha riattivato il plugin."""
    f = orsa / BARRA_FERMA
    try:
        if togli:
            if f.exists():
                f.unlink()
            return
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(f"\x1b[31m! Arturo disattivato: la copia {versione} non è verificata. Segnala a chi mantiene "
                     f"Arturo. Dopo la sua risposta: {RIATTIVA}\x1b[0m\n", encoding="utf-8")
    except OSError:
        pass


def _indietro(orsa: Path, prima: dict, compromesso: bool, tag: str = "", motivo: str = "") -> str:
    """Dopo un controllo fallito su una copia già installata: rimette la voce di prima ("rimessa"). Se non torna e
    la copia non è verificata, disattiva il plugin ("disattivata"): una copia non verificata non deve partire
    all'apertura dopo (11/11/2026). "scaricata" se neanche questo riesce. Se la copia non verificata resta
    installata lo stato lo dice qui, anche quando chiama /aggiorna: col plugin spento parla solo la barra."""
    esito = _ripristina(orsa, prima)
    if esito == "rimessa" or not compromesso:
        return esito
    if _claude("disable", NOME_PLUGIN, timeout=120).returncode == 0:
        esito = "disattivata"
    # Col plugin spento, o con una copia non verificata, allow e modalità auto non hanno più le guardie di Arturo
    # dietro: escono da settings.json (revisione del 4/12/2026, rilievo n. 30).
    print(togli_impostazioni(orsa), file=sys.stderr)
    stato = {"stato": "bloccato", "plugin": True, "chiusura": True, "compromesso": True, "motivo": motivo[:200],
             "versione": ".".join(str(x) for x in numero(tag)), "sha_prima": str(prima.get("gitCommitSha") or ""),
             "controllato": time.time()}
    if esito == "disattivata":
        stato["disattivato"] = True
        _barra_ferma(orsa, stato["versione"])
    try:
        scrivi_stato(radice(), stato)
    except OSError:
        pass
    return esito


def togli_impostazioni(orsa: Path) -> str:
    """`arturo impostazioni togli` sull'Orsa, col codice di questa copia, quella verificata di prima: mai con
    quello della copia appena scartata. La riga da dire."""
    uscita = io.StringIO()
    try:
        spec = importlib.util.spec_from_file_location("impostazioni_togli",
                                                      str(Path(__file__).resolve().parent / "impostazioni.py"))
        modulo = importlib.util.module_from_spec(spec)
        with contextlib.redirect_stdout(uscita), contextlib.redirect_stderr(uscita):
            spec.loader.exec_module(modulo)
            rc = modulo.togli(orsa)
    except Exception as errore:  # noqa: BLE001 - la cartella di questa copia può non esserci più
        rc = 1
        uscita.write(f"{type(errore).__name__}: {str(errore)[:160]}")
    righe = [x.strip() for x in uscita.getvalue().splitlines() if x.strip()]
    if rc == 0:
        return righe[0] if righe else "IMPOSTAZIONI: niente da togliere."
    return (f"PERMESSI NON TOLTI ({(righe[-1] if righe else 'motivo sconosciuto')[:160]}): in settings.json togli "
            "a mano permissions.allow e permissions.defaultMode che ha scritto Arturo, finché non torna acceso.")


def plugin_acceso(orsa: Path) -> bool:
    """Falso solo se settings.json dice che il plugin è disattivato (`claude plugin disable`)."""
    for nome in ("settings.json", "settings.local.json"):
        if (leggi(orsa / nome).get("enabledPlugins") or {}).get(NOME_PLUGIN) is False:
            return False
    return True


def installata_pulita(orsa: Path) -> bool:
    """Vero se la copia installata è lo sha del catalogo e torna col suo MANIFEST firmato."""
    fiducia, _ = _moduli()
    voce, sorgente = installato(orsa), voce_catalogo(orsa).get("source")
    percorso = str(voce.get("installPath") or "")
    if not percorso or not isinstance(sorgente, dict) or voce.get("gitCommitSha") != sorgente.get("sha") \
            or dichiarazioni_estranee(voce):
        return False
    try:
        controllo = fiducia.controlla(Path(percorso), orsa)
    except (OSError, ValueError, subprocess.SubprocessError):
        return False
    return controllo["firma"] == "ok" and not controllo["cambiati"] and not controllo["mancano"]


def _blocca(motivo: str, compromesso: bool, scaricata: str = "") -> int:
    if compromesso and scaricata == "rimessa":
        print(f"POSSIBILE COMPROMISSIONE: {COMPROMISSIONE.split(': ', 1)[1]} ({motivo}). Ho rimesso la versione di "
              "prima: si segnala con /segnala, o in privato come dice SECURITY.md.", file=sys.stderr)
        return 3
    if compromesso and scaricata == "disattivata":
        print(f"POSSIBILE COMPROMISSIONE: {COMPROMISSIONE.split(': ', 1)[1]} ({motivo}). La copia nuova è già "
              "scaricata e non sono riuscito a rimettere quella di prima: ho disattivato Arturo, così quella copia "
              "non parte. Si segnala in privato come dice SECURITY.md. Per riattivarlo dopo la risposta di chi "
              f"mantiene Arturo: {RIATTIVA}", file=sys.stderr)
        return 3
    if compromesso and scaricata:
        # Dopo claude plugin update la copia nuova è già nella cache, e parte alla prossima apertura.
        print(f"POSSIBILE COMPROMISSIONE: {COMPROMISSIONE.split(': ', 1)[1]} ({motivo}). La copia nuova è già "
              "scaricata e non sono riuscito a rimettere quella di prima: non riavviare Claude Code prima di aver "
              "segnalato con /segnala, o in privato come dice SECURITY.md.", file=sys.stderr)
        return 3
    if compromesso:
        print(f"POSSIBILE COMPROMISSIONE: {COMPROMISSIONE.split(': ', 1)[1]} ({motivo}). Non applico niente: "
              "si segnala con /segnala, o in privato come dice SECURITY.md.", file=sys.stderr)
        return 3
    print(f"FIRMA NON VERIFICABILE: {motivo}. Non applico niente. Non è un problema di sicurezza: aggiorna "
          "git e OpenSSH, poi rilancia /aggiorna.", file=sys.stderr)
    return 4


def segna_verificato(r: Path, sha: str, tag: str) -> None:
    try:
        scrivi(file_verificato(r), {"sha": sha, "tag": tag, "versione": ".".join(str(x) for x in numero(tag)),
                                    "quando": time.time()})
    except OSError:
        pass


def da_verificare(r: Path, orsa: Path) -> bool:
    """Vero se la copia installata non è quella che Arturo ha verificato l'ultima volta: è arrivata da `claude plugin
    update` o dal pannello /plugin, che installano lo sha del catalogo senza guardare il tag (#6791, S2)."""
    sha = str(installato(orsa).get("gitCommitSha") or "")
    return bool(sha) and leggi(file_verificato(r)).get("sha") != sha


def verifica_installata(r: Path, orsa: Path) -> tuple:
    """(rc, motivo): verifica il tag del catalogo anche se il suo sha è già installato, quando la copia installata
    non è passata da qui. rc 0 e la segna se torna; 3 se il tag non torna o se è più vecchio dell'ultimo rilascio
    verificato (un catalogo che riporta indietro a un rilascio firmato vecchio); 1 se il catalogo indica un'altra
    copia e questa non si può verificare. Gli errori li stampa. I componenti presi dal catalogo si guardano ogni volta,
    anche su uno sha già verificato: lo sha è quello firmato, il codice in più no (23/12/2026)."""
    motivo = dichiarazioni_estranee(installato(orsa))
    if motivo:
        return _blocca(motivo, True), motivo
    if not da_verificare(r, orsa):
        return 0, ""
    sha = str(installato(orsa).get("gitCommitSha") or "")
    sorgente = voce_catalogo(orsa).get("source")
    if not isinstance(sorgente, dict) or sorgente.get("sha") != sha:
        print(f"NON VERIFICATA: la copia installata di Arturo ({sha[:12]}) non è passata dalla verifica della firma, "
              "e il catalogo indica un'altra copia: /aggiorna installa quella verificata.", file=sys.stderr)
        return 1, ""
    uscita = io.StringIO()
    with contextlib.redirect_stderr(uscita):
        rc, tag, _ = verifica_catalogo(orsa, anche_installato=True)
        ultimo = str(leggi(file_verificato(r)).get("versione") or "")
        if rc == 0 and numero(tag) < numero(ultimo):
            rc = _blocca(f"la copia installata {tag} è più vecchia dell'ultimo rilascio verificato {ultimo}", True)
    sys.stderr.write(uscita.getvalue())
    if rc == 0:
        segna_verificato(r, sha, tag)
    m = re.search(r"\((.+?)\)\. ", uscita.getvalue())
    return rc, (m.group(1) if m else uscita.getvalue().strip()[:200])


def stato_catalogo(orsa: Path, motivo: str, nuova: str = "") -> dict:
    """Lo stato di un catalogo estraneo. La versione c'è sempre: senza, la barra tace e nessun avviso firmato può
    riguardare l'allarme."""
    return {"stato": "bloccato", "compromesso": True, "catalogo": True, "motivo": motivo[:200], "plugin": True,
            "versione": nuova or ".".join(str(x) for x in numero(str(installato(orsa).get("version") or "")))}


def allarme_installata(r: Path, motivo: str, tag: str = "") -> None:
    """La copia non verificata è installata e parte a ogni apertura: lo stato lo dice all'avvio e nella barra."""
    try:
        scrivi_stato(r, {"stato": "bloccato", "plugin": True, "compromesso": True, "motivo": motivo[:200],
                         "versione": ".".join(str(x) for x in numero(tag)), "controllato": time.time(),
                         "riuscito": time.time()})
    except OSError:
        pass


def allarme_catalogo(r: Path, orsa: Path, motivo: str) -> dict:
    stato = dict(stato_catalogo(orsa, motivo), controllato=time.time(), riuscito=time.time())
    try:
        scrivi_stato(r, stato)
    except OSError:
        pass
    return stato


def verifica_catalogo(orsa: Path, anche_installato: bool = False, titoli: list = None, nome: str = "arturo") -> tuple:
    """(rc, tag, sha): rc 0 se il catalogo indica un tag firmato dalla chiave dell'ancora e il tag porta
    proprio lo sha del catalogo; rc 2 se quello sha è già installato, salvo con `anche_installato` (la copia da
    rimettere di _rimetti). Gli errori li stampa. In `titoli` mette le voci di NOVITA.md che la copia installata
    non ha, lette dal rilascio appena verificato. `nome` è un altro plugin del catalogo, con la sua forma di tag: la
    chiave resta quella di Arturo."""
    fiducia, radici = _moduli()
    radice_arturo = radici.radice_arturo
    di_arturo = nome == "arturo"
    chi, forma, esempio = ("Arturo", TAG_PLUGIN, "plugin-vN.N.N") if di_arturo else (nome, TAG_GRAFICA, "grafica-vN.N.N")
    catalogo = leggi_catalogo(orsa)
    voce = voce_catalogo(orsa, nome)
    sorgente = voce.get("source") if isinstance(voce.get("source"), dict) else {}
    tag, sha = str(sorgente.get("ref") or ""), str(sorgente.get("sha") or "")
    estranea = catalogo_estraneo(catalogo) if catalogo else ""
    if estranea:
        return _blocca(estranea, True), tag, sha
    if not voce:
        print(f"NESSUN RILASCIO: il catalogo di Arturo non c'è o non elenca {chi} (claude plugin marketplace list).",
              file=sys.stderr)
        return 1, "", ""
    if not forma.fullmatch(tag) or not re.fullmatch(r"[0-9a-f]{40}", sha):
        return _blocca(f"il catalogo non fissa {chi} a un tag {esempio} e al suo sha", True), tag, sha
    if sorgente.get("source") == "github" and re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", str(sorgente.get("repo"))):
        url = f"https://github.com/{sorgente['repo']}.git"
    elif sorgente.get("source") == "url" and URL_AMMESSO.fullmatch(str(sorgente.get("url"))):
        url = sorgente["url"]
    else:
        return _blocca("il catalogo indica una sorgente che Arturo non sa verificare", True), tag, sha
    # Il campo version del catalogo non è firmato: se non dice la versione del tag, avvio e barra ripetono per
    # sempre una versione che non arriva (review del 10/11/2026).
    if voce.get("version") and numero(str(voce["version"])) != numero(tag):
        return _blocca(f"il catalogo chiama {voce['version']} il rilascio {tag}", True), tag, sha
    prima = installato(orsa, nome)
    if prima.get("gitCommitSha") == sha and not anche_installato:
        return 2, tag, sha
    if numero(tag) < numero(str(prima.get("version") or "")):
        return _blocca(f"il catalogo indica {tag}, più vecchio della versione installata {prima.get('version')}",
                       True), tag, sha
    lavoro = Path(tempfile.mkdtemp(prefix="arturo-tag."))
    try:
        git(lavoro, "init", "-q")
        scarico = git(lavoro, "fetch", "--quiet", "--depth=1", "--no-tags", "--", url, f"+refs/tags/{tag}:refs/tags/{tag}",
                      timeout=120)
        if scarico.returncode != 0:
            print(f"NESSUN RILASCIO: non riesco a scaricare il tag {tag} ({(scarico.stderr or '').strip()[:160]}). "
                  "Rete? Non applico niente.", file=sys.stderr)
            return 1, tag, sha
        motivo, compromesso = verifica_tag(lavoro, tag, fiducia.firmatari_per(radice_arturo(), orsa))
        if motivo:
            return _blocca(motivo, compromesso), tag, sha
        if git(lavoro, "rev-parse", f"{tag}^{{commit}}").stdout.strip() != sha:
            return _blocca(f"lo sha del catalogo non è quello del rilascio firmato {tag}", True), tag, sha
        # Il MANIFEST firmato si controlla qui, prima di claude plugin update: dopo, la copia nuova è già nella
        # cache e parte alla prossima apertura (review del 7/11/2026, finding 110).
        albero = lavoro / "albero"
        albero.mkdir()
        estratto = git(lavoro, "-c", "core.autocrlf=false", f"--work-tree={albero}", "checkout", "-q", "-f", sha,
                       "--", ".", timeout=120)
        if estratto.returncode != 0:
            print(f"NESSUN RILASCIO: non riesco a leggere i file di {tag} ({(estratto.stderr or '').strip()[:160]}). "
                  "Non applico niente.", file=sys.stderr)
            return 1, tag, sha
        controllo = fiducia.controlla(albero, orsa, None if di_arturo else fiducia.firmatari_per(radice_arturo(), orsa))
        if controllo["firma"] != "ok":
            return _blocca(controllo["motivo"], controllo["firma"] != "non-verificabile"), tag, sha
        if not di_arturo and leggi(albero / ".claude-plugin" / "plugin.json").get("name") != nome:
            return _blocca(f"il rilascio {tag} non contiene il plugin {nome}", True), tag, sha
        diversi = controllo["cambiati"] + controllo["mancano"]
        if diversi:
            return _blocca(f"il rilascio {tag} non è come il suo MANIFEST firmato ({', '.join(diversi[:3])})",
                           True), tag, sha
        if titoli is not None:
            mie = set(_titoli(Path(str(prima.get("installPath") or "")) / "NOVITA.md"))
            titoli.extend(t for t in _titoli(albero / "NOVITA.md") if t not in mie)
    finally:
        togli_cartella(lavoro)
    return 0, tag, sha


def _titoli(novita: Path) -> list:
    """Le intestazioni delle voci di NOVITA.md, dalla più recente. Vuota se il file non si legge."""
    try:
        return re.findall(r"^## (\d{4}-\d{2}-\d{2} — .+?)\s*$", novita.read_text(encoding="utf-8"), re.M)
    except (OSError, UnicodeDecodeError):
        return []


def versione_nuova_plugin(orsa: Path) -> str:
    """La versione del catalogo scaricato, se è più nuova di quella installata; altrimenti "".
    Solo un confronto di numeri: la verifica del tag firmato la fa /aggiorna (cmd_plugin)."""
    voce = voce_catalogo(orsa)
    nel_catalogo = str(voce.get("version") or (voce.get("source") or {}).get("ref") or "")
    installata = str(installato(orsa).get("version") or "")
    if numero(nel_catalogo) and numero(installata) and numero(nel_catalogo) > numero(installata):
        return ".".join(str(x) for x in numero(nel_catalogo))
    return ""


def controlla_plugin(r: Path, forza: bool = False) -> int:
    """Col plugin (#4860, 6/11/2026): al massimo una volta all'ora la barra fa scaricare il catalogo, e lo stato
    dice se c'è un rilascio più nuovo di quello installato. Non installa niente: lo fa /aggiorna, verificato."""
    vecchio = leggi(file_stato(r))
    if not forza and time.time() - float(vecchio.get("controllato") or 0) < ORA:
        return 0
    _, radici = _moduli()
    orsa = radici.radice_orsa()
    catalogo, estranea = aggiorna_catalogo(orsa)
    # Lo scarico può durare due minuti: lo stato si rilegge qui, o l'allarme scritto intanto dalla chiusura di
    # un'altra sessione finiva sovrascritto (review del 10/11/2026).
    vecchio = leggi_o_niente(file_stato(r))
    if vecchio is None:
        return 0  # l'allarme può essere lì dentro: non si riscrive alla cieca, ci riprova il controllo dopo (#7876)
    locale = leggi_catalogo(orsa)
    if not estranea and locale:
        estranea = catalogo_estraneo(locale)
    nuova = versione_nuova_plugin(orsa)
    # La copia non verificata è rimasta installata (quella di prima non è tornata): il catalogo non è più nuovo
    # dell'installato, e senza questo l'allarme spariva al controllo dell'ora dopo (review del 10/11/2026).
    # L'allarme cade da solo quando la copia installata è lo sha del catalogo e torna col suo MANIFEST firmato:
    # una versione buona arrivata da un'altra strada non resta "compromessa" per sempre.
    sospetta = bool(vecchio.get("chiusura") and vecchio.get("compromesso") and vecchio.get("sha_prima")
                    and installato(orsa).get("gitCommitSha") != vecchio["sha_prima"]
                    and not installata_pulita(orsa))
    # Una copia installata fuori da /aggiorna (#6791, S2): ogni controllo la verifica finché non torna, così
    # l'allarme non cade al controllo dell'ora dopo.
    rc_copia, motivo_copia = verifica_installata(r, orsa) if not estranea else (0, "")
    if estranea:
        stato = stato_catalogo(orsa, estranea, nuova)
    elif rc_copia == 3:
        stato = {"stato": "bloccato", "compromesso": True, "motivo": motivo_copia, "plugin": True,
                 "versione": str(installato(orsa).get("version") or "")}
    elif catalogo.returncode == NON_SCARICATO and vecchio.get("catalogo") and vecchio.get("compromesso"):
        # Il catalogo estraneo non si è potuto rileggere: l'allarme resta finché non se ne vede uno buono.
        stato = {k: v for k, v in vecchio.items() if k != "controllato"}
    elif sospetta or (nuova and vecchio.get("chiusura") and vecchio.get("versione") == nuova):
        # Una firma che non torna o non si verifica, vista dalla chiusura: il controllo dell'ora dopo non la
        # riscrive "pronto". La toglie un'installazione riuscita (segna_aggiornato).
        stato = {k: v for k, v in vecchio.items() if k != "controllato"}
        if stato.get("disattivato") and plugin_acceso(orsa):
            del stato["disattivato"]  # la persona l'ha riattivato: la barra non dice più "disattivato"
            _barra_ferma(orsa, togli=True)
    elif nuova:
        stato = {"stato": "manuale" if manuali(r) else "pronto", "versione": nuova, "plugin": True}
    else:
        stato = {"stato": "aggiornato", "plugin": True}
    # L'ultimo controllo riuscito: da offline `marketplace update` fallisce, e senza questo lo stato restava
    # "aggiornato" per sempre. Il primo fallimento fa partire il conto dall'ultimo controllo che si conosce.
    if catalogo.returncode == 0 or estranea:
        stato["riuscito"] = time.time()
    else:
        stato["riuscito"] = float(vecchio.get("riuscito") or vecchio.get("controllato") or time.time())
    try:
        scrivi_stato(r, dict(stato, controllato=time.time()))
    except OSError:
        pass
    return 0


def segna_aggiornato(r: Path) -> None:
    """Dopo /aggiorna la barra non deve dire ancora "serve /aggiorna" fino al controllo dopo."""
    try:
        # Chi arriva qui ha appena scaricato e verificato il tag del catalogo: il controllo è riuscito.
        scrivi_stato(r, {"stato": "aggiornato", "plugin": True, "controllato": time.time(),
                               "riuscito": time.time()})
    except OSError:
        pass


def segna_sessione(r: Path, in_uso: str) -> None:
    """Scrive con quale versione gira questa sessione (session-env/versione-sessione/<id>): la barra in basso la
    confronta con quella installata e dice "riapri Claude Code" alla sessione rimasta aperta. L'id arriva
    dall'avvio (ARTURO_SESSIONE). I segni più vecchi di 30 giorni si tolgono qui."""
    sessione = os.environ.get("ARTURO_SESSIONE") or ""
    if not in_uso or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", sessione):
        return
    cartella = r / "session-env" / "versione-sessione"
    try:
        cartella.mkdir(parents=True, exist_ok=True)
        (cartella / sessione).write_text(in_uso, encoding="utf-8")
        for f in cartella.iterdir():
            if time.time() - f.stat().st_mtime > 30 * 86400:
                f.unlink()
    except OSError:
        pass


def _aggiunti():
    """Il plugin della grafica (#7545), caricato solo quando serve."""
    import plugin_aggiunti  # noqa: PLC0415
    return plugin_aggiunti


def allinea_aggiunti(orsa: Path) -> None:
    """Il plugin della grafica come l'ha scelto la persona. Un suo errore non cambia l'esito dell'aggiornamento."""
    try:
        _aggiunti().allinea(orsa)
    except Exception as errore:  # noqa: BLE001
        print(f"GRAFICA NON CONTROLLATA: {str(errore)[:200]}", file=sys.stderr)


def stato_plugin(r: Path) -> int:
    """La riga dell'avvio col plugin: solo se l'ultimo controllo ha visto un rilascio più nuovo, ancora non installato.

    Il controllo lo lancia anche l'avvio, staccato: chi ha una barra sua non lancia mai quello della barra di Arturo."""
    _, radici = _moduli()
    stato = leggi(file_stato(r))
    # Una copia installata fuori da /aggiorna si verifica subito, senza aspettare l'ora (#6791, S2).
    nuova_copia = da_verificare(r, radici.radice_orsa())
    if nuova_copia or (dichiarazioni_estranee(installato(radici.radice_orsa())) and not stato.get("compromesso")):
        avvia_staccato(r, "controlla", "--subito")
    elif time.time() - float(stato.get("controllato") or 0) >= ORA:
        avvia_staccato(r, "controlla")
    in_uso = str(leggi(radici.radice_arturo() / ".claude-plugin" / "plugin.json").get("version") or "")
    segna_sessione(r, in_uso)
    fallito = esito_plugin(r, in_uso, stato)
    riuscito = float(stato.get("riuscito") or 0)
    if stato.get("plugin") and riuscito and time.time() - riuscito > SENZA_CONTROLLO:
        print("ARTURO: da più di 7 giorni non riesco a controllare gli aggiornamenti di Arturo (rete, proxy o "
              "credenziali). /aggiorna mostra l'errore. Dillo alla persona in una frase.")
    if stato.get("plugin") and stato.get("compromesso"):
        print(f"ARTURO: {COMPROMISSIONE}. {stato.get('motivo', '')}. Non riaprire Claude Code prima di aver segnalato: "
              "dillo alla persona con queste parole, e proponi /segnala o la segnalazione privata di SECURITY.md. "
              f"{CERCA_AVVISO}")
        return 0
    if nuova_copia and leggi(file_verificato(r)).get("sha") and not stato.get("compromesso"):
        # Senza il file (la prima apertura con questa versione) la verifica parte muta: non c'è niente da dire.
        print("ARTURO: la copia di Arturo installata non è passata dalla verifica della firma: è arrivata da claude "
              "plugin update o dal pannello /plugin. La verifico adesso; /aggiorna la verifica subito. Dillo alla "
              "persona in una frase.")
    riga = "" if stato.get("compromesso") else impostazioni_indietro(radici.radice_arturo(), radici.radice_orsa())
    if riga:
        print(f"ARTURO: {riga} Dillo alla persona in una frase.")
    try:
        riga = _aggiunti().avvio(r, radici.radice_orsa())
    except Exception:  # noqa: BLE001 - le righe che seguono escono comunque
        riga = ""
    if riga:
        print(riga)
    nuova = versione_nuova_plugin(radici.radice_orsa()) if stato.get("plugin") and stato.get("versione") else ""
    if stato.get("plugin") and stato.get("stato") == "manuale" and stato.get("versione") \
            and nuova == stato["versione"]:
        print(f"ARTURO: c'è la versione {stato['versione']} di Arturo. /aggiorna la installa dopo averne verificato la "
              "firma, poi riapri Claude Code. Dillo alla persona in una frase.")
    elif nuova and nuova == stato["versione"] and stato.get("non_verificabile"):
        print(f"ARTURO: c'è la versione {nuova} di Arturo, ma {stato.get('motivo') or NON_VERIFICABILE}. Non si "
              "installa, né da sola né con /aggiorna, finché git e OpenSSH non sono aggiornati. Dillo alla persona in "
              "una frase: non è un problema di sicurezza.")
    elif nuova and nuova == stato["versione"] and stato.get("stato") == "pronto" and fallito != nuova \
            and not manuali(r):
        if fermo_da_un_giorno(stato):
            print(f"ARTURO: la versione {nuova} di Arturo aspetta da più di 24 ore una chiusura vera di Claude Code: "
                  f"{RIAPRI}, né la rotazione. Subito: /aggiorna. Dillo alla persona in una frase.")
        else:
            print(f"ARTURO: c'è la versione {nuova} di Arturo: si installa da sola alla chiusura della sessione, dopo "
                  "la verifica della firma. Subito: /aggiorna.")
    return 0


def esito_plugin(r: Path, in_uso: str, stato: dict = None) -> str:
    """L'esito dell'ultima chiusura col plugin, detto una volta all'avvio dopo. `in_uso` è la versione della copia
    che gira. Restituisce la versione di un'installazione non partita: per quella l'avvio non dice anche "si
    installa da sola" (come nel clone, n. 49). Firma che non torna o non verificabile: parla lo stato; se lo
    stato non porta più la compromissione, la dice l'esito."""
    esito = leggi(file_esito(r))
    if not esito or esito.get("mostrato"):
        return ""
    if os.environ.get("CLAUDE_CODE_ENTRYPOINT", "").startswith("sdk-"):
        return ""  # claude -p: nessuno legge, l'esito resta da dire all'avvio di una persona (#7503)
    parola, versione = esito.get("esito"), str(esito.get("versione") or "")
    fallito = ""
    if parola == "APPLICATO" and numero(in_uso) < numero(versione):
        # Una sessione rimasta aperta sulla copia di prima (dopo un /clear): l'esito resta da dire a quella nuova.
        print(f"ARTURO: la versione {versione} di Arturo è installata: parte alla prossima apertura di Claude Code.")
        return ""
    if parola == "APPLICATO":
        print(f"ARTURO: aggiornato a {versione} alla chiusura della sessione, firma verificata. /novita racconta "
              "cosa cambia.")
        if esito.get("impostazioni"):
            print(f"ARTURO: {esito['impostazioni']} Dillo alla persona in una frase.")
    elif parola == "POSSIBILE COMPROMISSIONE" and not (stato or {}).get("compromesso") \
            and numero(in_uso) < numero(versione):
        print(f"ARTURO: {COMPROMISSIONE}. L'aggiornamento automatico a {versione} si è fermato "
              f"({esito.get('riga') or 'firma che non torna'}). Dillo alla persona con queste parole, e proponi la "
              f"segnalazione privata di SECURITY.md. {CERCA_AVVISO}")
    elif parola not in ("POSSIBILE COMPROMISSIONE", "FIRMA NON VERIFICABILE") and numero(versione) \
            and numero(in_uso) >= numero(versione):
        pass  # arrivata intanto con /aggiorna: dire "non è partito" sarebbe falso (review del 10/11/2026)
    elif parola not in ("POSSIBILE COMPROMISSIONE", "FIRMA NON VERIFICABILE"):
        fallito = versione
        print(f"ARTURO: l'aggiornamento automatico a {versione} non è partito "
              f"({esito.get('riga') or 'motivo sconosciuto'}). Ci riprova alla prossima chiusura, o subito con /aggiorna.")
    try:
        scrivi(file_esito(r), dict(esito, mostrato=True))
    except OSError:
        pass
    return fallito


def cmd_plugin(solo_verifica: bool = False) -> int:
    """/aggiorna col plugin. Uscite: 0 applicato, rimesso o già aggiornato, 1 niente da applicare o errore, 3 possibile
    compromissione, 4 firma non verificabile su questo computer. Con --verifica non scrive niente in settings.json e
    non installa: dice cosa arriva (COSA ARRIVA), se gli aggiornamenti sono a mano (A MANO) o se le impostazioni sono
    arretrate, e il tag resta l'ultima riga, che leggono /novita e sync-config.sh (#7523, M17 e P08). Con lo sha del catalogo già installato ma la copia
    diversa dal suo MANIFEST firmato, la reinstalla (_rimetti, #5480)."""
    _, radici = _moduli()
    orsa = radici.radice_orsa()
    catalogo, estranea = aggiorna_catalogo(orsa, timeout=180)
    if estranea:
        allarme_catalogo(radice(), orsa, estranea)
        return _blocca(estranea, True)
    if catalogo.returncode != 0:
        print(f"CATALOGO NON AGGIORNATO: {(catalogo.stderr or catalogo.stdout).strip()[:200]}. Verifico quello che ho.",
              file=sys.stderr)
    titoli = [] if solo_verifica else None
    rc, tag, sha = verifica_catalogo(orsa, titoli=titoli)
    if rc == 2:
        vecchio = leggi(file_stato(radice()))
        if vecchio.get("chiusura") and vecchio.get("compromesso") and not installata_pulita(orsa):
            # Lo sha è quello del catalogo, ma la copia non ha superato il controllo dopo l'installazione: dire
            # "già aggiornato" cancellerebbe l'allarme con la copia ancora lì (review dell'11/11/2026).
            return _blocca(str(vecchio.get("motivo") or "la copia installata non è verificata"), True)
        # Lo sha del catalogo è già installato, ma forse non da qui: claude plugin update non guarda il tag (#6791).
        rc_copia, motivo = verifica_installata(radice(), orsa)
        if rc_copia == 3:
            allarme_installata(radice(), motivo, tag)
        if rc_copia != 0:
            return rc_copia
        cambiata = da_rimettere(orsa)
        if cambiata:
            return _rimetti(orsa, cambiata, solo_verifica)
        segna_aggiornato(radice())
        print(f"GIÀ AGGIORNATO: {tag}")
        # Il plugin può essere arrivato da un'altra strada (claude plugin update, il pannello /plugin): le
        # impostazioni restavano quelle di prima, e qui nessuno lo diceva (#5101).
        percorso = str(installato(orsa).get("installPath") or "")
        riga = impostazioni_indietro(Path(percorso), orsa, solo_verifica) if percorso else ""
        if riga:
            print(riga)
        if not solo_verifica:
            _allinea_copie(orsa, sha)
            allinea_aggiunti(orsa)
        return 0
    if rc != 0:
        return rc
    if solo_verifica:
        if manuali(radice()):
            print("A MANO: hai scelto gli aggiornamenti a mano. Prima di installare serve il sì della persona.")
        for titolo in titoli[:12]:
            print(f"COSA ARRIVA: {titolo}")
        if len(titoli) > 12:
            print(f"COSA ARRIVA: e altre {len(titoli) - 12} novità")
        print(tag)
        return 0
    prima = installato(orsa)
    _rinnova_lucchetto()
    # Con due installazioni (utente e progetto) `claude plugin update` senza --scope aggiorna quella di progetto, e il
    # controllo leggeva quella dell'utente ferma: "possibile compromissione" su un rilascio buono (segnalazione n. 160).
    ambito = ("--scope", str(prima["scope"])) if prima.get("scope") else ()
    aggiorna = _claude("update", NOME_PLUGIN, *ambito)
    if aggiorna.returncode != 0:
        return _update_fallito(orsa, prima, tag, sha, (aggiorna.stderr or aggiorna.stdout).strip()[:200])
    return _controlla_installata(orsa, prima, tag, sha)


def _allinea_copie(orsa: Path, sha: str) -> None:
    """Le altre installazioni di Arturo (per un progetto, di solito la cartella home) vanno allo stesso rilascio appena
    verificato: ferme a quello di prima, partirebbero loro in quella cartella (segnalazione n. 160)."""
    voci = (leggi(orsa / "plugins" / "installed_plugins.json").get("plugins") or {}).get(NOME_PLUGIN) or []
    mia = installato(orsa).get("scope")
    for ambito in sorted({str(v["scope"]) for v in voci if isinstance(v, dict) and v.get("scope") not in (None, mia)
                          and v.get("gitCommitSha") != sha}):
        if _claude("update", NOME_PLUGIN, "--scope", ambito).returncode != 0:
            print(f"L'altra installazione di Arturo ({ambito}) è rimasta alla versione di prima: da un terminale, "
                  f"claude plugin update {NOME_PLUGIN} --scope {ambito}")


def _update_fallito(orsa: Path, prima: dict, tag: str, sha: str, errore: str) -> int:
    """`claude plugin update` è uscito con un errore, o ha superato il tempo: può aver già cambiato qualcosa, quindi
    prima si guarda cosa c'è. Fino al 16/12/2026 qui si leggeva "Non ho toccato niente" senza controllare (#7598)."""
    detto = f"APPLICAZIONE NON PARTITA: claude plugin update non è riuscito ({errore})."
    versione = str(prima.get("version") or "di prima")
    if installato(orsa) != prima:
        # La versione nuova è arrivata intera, oppure quella di prima non torna: decide il controllo di sempre.
        if installata_pulita(orsa) or _ripristina(orsa, prima) != "rimessa":
            return _controlla_installata(orsa, prima, tag, sha)
        detto += f" La versione nuova è arrivata a metà, e ho rimesso la versione {versione}."
    elif not prima:
        print(f"{detto} Arturo non risulta installato.")
        return 1
    else:
        detto += f" La versione {versione} è ancora al suo posto."
    cartella = Path(str(prima.get("installPath") or ""))
    rotta = da_rimettere(orsa) if cartella.is_dir() else "la sua cartella non c'è più"
    if rotta:
        detto += f" Ma la copia non è più intera: {rotta}."
    print(f"{detto} Rilancia /aggiorna più tardi.")
    return 1


def _controlla_installata(orsa: Path, prima: dict, tag: str, sha: str, rimessa: bool = False) -> int:
    """Dopo `claude plugin update`, o dopo la reinstallazione di _rimetti: la copia installata è lo sha verificato e
    torna col suo MANIFEST firmato, se no si torna alla voce di `prima` (vuota per _rimetti: si disattiva)."""
    fiducia, _ = _moduli()
    dopo = installato(orsa)
    copia = Path(str(dopo.get("installPath") or ""))
    if dopo.get("gitCommitSha") != sha:
        return _blocca(f"Claude Code ha installato {str(dopo.get('gitCommitSha'))[:12]}, non lo sha verificato "
                       f"{sha[:12]}", True, scaricata=_indietro(orsa, prima, True, tag, "sha non verificato"))
    motivo = dichiarazioni_estranee(dopo)
    if motivo:
        return _blocca(motivo, True, scaricata=_indietro(orsa, prima, True, tag, motivo))
    controllo = fiducia.controlla(copia, orsa)
    if controllo["firma"] != "ok":
        compromesso = controllo["firma"] != "non-verificabile"
        return _blocca(controllo["motivo"], compromesso,
                       scaricata=_indietro(orsa, prima, compromesso, tag, controllo["motivo"]))
    diversi = controllo["cambiati"] + controllo["mancano"]
    if diversi:
        motivo = f"la copia installata non è come il MANIFEST firmato ({', '.join(diversi[:3])})"
        return _blocca(motivo, True, scaricata=_indietro(orsa, prima, True, tag, motivo))
    # Una chiave nuova entra nell'ancora solo da una copia verificata con la chiave di prima.
    fiducia.fissa_ancora(copia, orsa)
    segna_verificato(radice(), sha, tag)
    segna_aggiornato(radice())
    # Permessi e modalità auto li accetta la persona in /setup, che scrive il blocco: senza, un aggiornamento li
    # dava tutti a chi aveva rimandato /setup (revisione del 13/12/2026, #7523).
    if (orsa / "data" / "arturo-impostazioni.lock").is_file():
        impostazioni = applica_impostazioni(copia)
    else:
        impostazioni = ("IMPOSTAZIONI DA SCEGLIERE: permessi e regole di blocco di Arturo non sono in settings.json, "
                        "perché /setup non è ancora finito. Li applica /setup, dopo il sì della persona.")
    if rimessa:
        print(f"RIMESSO: {tag}. La copia del plugin è di nuovo come il rilascio firmato. Riavvia Claude Code per usarla.")
    else:
        print(f"APPLICATO: {tag}. Riavvia Claude Code per usarlo.")
    if impostazioni:
        print(impostazioni)
    _allinea_copie(orsa, sha)
    allinea_aggiunti(orsa)
    return 0


def da_rimettere(orsa: Path) -> str:
    """Il motivo per reinstallare la copia del plugin, se è lo sha del catalogo ma i suoi file non sono come nel
    MANIFEST firmato; altrimenti "". `claude plugin update` e `install` su una versione già installata non
    rimettono niente (prova con la CLI vera del 13/11/2026, #5480). Con la firma non verificabile su questo
    computer la copia reinstallata non si potrebbe controllare: "" anche lì."""
    fiducia, _ = _moduli()
    percorso = str(installato(orsa).get("installPath") or "")
    if not percorso:
        return ""
    try:
        controllo = fiducia.controlla(Path(percorso), orsa)
    except (OSError, ValueError, subprocess.SubprocessError):
        return ""
    if controllo["firma"] == "non-verificabile":
        return ""
    if controllo["firma"] != "ok":
        return str(controllo["motivo"] or "la copia installata non ha una firma valida")
    diversi = sorted(set(controllo["cambiati"]) | set(controllo["mancano"]) | set(controllo["in_piu"]))
    if not diversi:
        return ""
    return (f"{len(diversi)} file della copia installata non sono come nel rilascio firmato "
            f"({', '.join(diversi[:3])}{'…' if len(diversi) > 3 else ''})")


def _rimetti(orsa: Path, motivo: str, solo_verifica: bool) -> int:
    """Rimette la copia firmata del rilascio già installato (#5480): verifica il tag come per una versione nuova,
    poi `claude plugin uninstall --keep-data` e `claude plugin install`, l'unica strada che con la CLI vera
    riscrive la cartella della copia (13/11/2026). Tiene il plugin spento se la persona l'aveva spento: install
    lo riaccende."""
    rc, tag, sha = verifica_catalogo(orsa, anche_installato=True)
    if rc != 0:
        return rc
    if solo_verifica:
        print(f"DA RIMETTERE: {tag}: {motivo}. Col sì lancia aggiornamenti.py plugin: reinstalla il rilascio "
              "firmato e lo controlla.")
        return 0
    acceso = plugin_acceso(orsa)
    _rinnova_lucchetto()
    # La copia di adesso e la sua voce si mettono da parte prima dell'uninstall: se install poi fallisce (rete,
    # GitHub giù) si rimettono, e Arturo non resta tolto (revisione del 4/12/2026, rilievo n. 32).
    try:
        riserva = _riserva(orsa)
    except OSError as errore:
        print(f"APPLICAZIONE NON PARTITA: non riesco a mettere da parte la copia di adesso ({str(errore)[:200]}). "
              "Non ho toccato niente.")
        return 1
    tolto = _claude("uninstall", "--keep-data", NOME_PLUGIN, timeout=120)
    if tolto.returncode != 0:
        # Un uninstall fallito può aver già tolto la voce o dei file: si rimette la riserva e si rilegge (#7598).
        errore = (tolto.stderr or tolto.stdout).strip()[:200]
        if _rimetti_riserva(orsa, riserva, acceso) == "rimessa":
            print(f"APPLICAZIONE NON PARTITA: claude plugin uninstall non è riuscito ({errore}). La copia di prima è al "
                  "suo posto, con i file cambiati. Rilancia /aggiorna più tardi.")
        else:
            print(f"APPLICAZIONE NON PARTITA: claude plugin uninstall non è riuscito ({errore}), e la copia di prima non "
                  f"è tornata accesa. Da un terminale: claude plugin enable {NOME_PLUGIN}")
        return 1
    messo = _claude("install", NOME_PLUGIN)
    if messo.returncode != 0:
        messo = _claude("install", NOME_PLUGIN)
    if messo.returncode != 0:
        errore = (messo.stderr or messo.stdout).strip()[:200]
        rimessa = _rimetti_riserva(orsa, riserva, acceso)
        if rimessa == "rimessa":
            print(f"APPLICAZIONE NON PARTITA: claude plugin install non è riuscito due volte ({errore}). Ho rimesso "
                  "la copia di prima, con i file cambiati: Arturo è ancora installato. Rilancia /aggiorna più tardi.")
        elif rimessa == "spenta":
            print(f"APPLICAZIONE NON PARTITA: claude plugin install non è riuscito due volte ({errore}). Ho rimesso "
                  f"la copia di prima, ma il plugin è rimasto spento. {togli_impostazioni(orsa)} "
                  f"Per riaccenderlo, da un terminale: claude plugin enable {NOME_PLUGIN}")
        else:
            tenuta = f" La copia di prima è in {riserva['cartella'] / 'copia'}." if riserva else ""
            print(f"APPLICAZIONE NON PARTITA: claude plugin install non è riuscito due volte ({errore}), e non sono "
                  f"riuscito a rimettere la copia di prima: Arturo adesso non è installato. {togli_impostazioni(orsa)} "
                  f"Per installarlo di nuovo, con la verifica della firma, da un terminale: {INSTALLA}{tenuta}")
        return 1
    _via_riserva(riserva)
    if not acceso:
        _claude("disable", NOME_PLUGIN, timeout=120)
    return _controlla_installata(orsa, {}, tag, sha, rimessa=True)


def _impronte(cartella: Path) -> dict:
    """Percorso relativo -> impronta di ogni file della cartella. Senza __pycache__: la scrive Python mentre gira."""
    uscita = {}
    for radice, cartelle, nomi in os.walk(str(cartella)):
        cartelle[:] = [c for c in cartelle if c != "__pycache__"]
        for nome in nomi + [c for c in cartelle if os.path.islink(os.path.join(radice, c))]:
            f = Path(radice) / nome
            uscita[f.relative_to(cartella).as_posix()] = (
                "-> " + os.readlink(str(f)) if f.is_symlink() else hashlib.sha256(f.read_bytes()).hexdigest())
    return uscita


def _riserva(orsa: Path) -> dict:
    """La copia installata e le voci di Arturo in installed_plugins.json, messe da parte; {} se non c'è una copia.
    OSError se la copia c'è ma non si riesce a metterla da parte intera (disco pieno): allora non si toglie niente."""
    voci = (leggi(orsa / "plugins" / "installed_plugins.json").get("plugins") or {}).get(NOME_PLUGIN)
    percorso = Path(str(installato(orsa).get("installPath") or ""))
    if not isinstance(voci, list) or not str(installato(orsa).get("installPath") or "") or not percorso.is_dir():
        return {}
    cartella = Path(tempfile.mkdtemp(prefix=".arturo-riserva-", dir=str(orsa / "plugins")))
    try:
        shutil.copytree(str(percorso), str(cartella / "copia"), symlinks=True)
        impronte = _impronte(cartella / "copia")
        if impronte != _impronte(percorso):
            raise OSError("la copia messa da parte non è uguale a quella installata")
    except OSError:  # shutil.Error ne è una sottoclasse
        togli_cartella(cartella)
        raise
    return {"voci": voci, "percorso": percorso, "cartella": cartella, "impronte": impronte}


def _via_riserva(riserva: dict) -> None:
    if riserva.get("cartella"):
        togli_cartella(riserva["cartella"])


def _rimetti_copia(riserva: dict) -> None:
    """Rimette al suo posto la cartella messa da parte. Un install interrotto può lasciare lì una cartella a metà
    (#7523, M05): si prepara la copia accanto, si confronta con la riserva e poi si scambia. OSError se non torna."""
    percorso = riserva["percorso"]
    if percorso.is_dir() and _impronte(percorso) == riserva["impronte"]:
        return
    percorso.parent.mkdir(parents=True, exist_ok=True)
    accanto = Path(tempfile.mkdtemp(prefix=".arturo-ripristino-", dir=str(percorso.parent)))
    try:
        shutil.copytree(str(riserva["cartella"] / "copia"), str(accanto / "nuova"), symlinks=True)
        if _impronte(accanto / "nuova") != riserva["impronte"]:
            raise OSError("la copia da rimettere non è uguale alla riserva")
        if percorso.exists():
            os.rename(str(percorso), str(accanto / "a-meta"))
        os.rename(str(accanto / "nuova"), str(percorso))
    finally:
        togli_cartella(accanto)


def _rimetti_riserva(orsa: Path, riserva: dict, acceso: bool) -> str:
    """Rimette cartella e voce della copia di prima dopo un install fallito, e riaccende il plugin se era acceso.
    "rimessa" se Arturo è di nuovo come prima, "spenta" se è installato ma non si è riacceso, "" se non è tornato.
    La riserva si butta solo quando file e voce sono stati riletti: con "" resta sul disco."""
    if not riserva:
        return ""
    try:
        _rimetti_copia(riserva)
        f = orsa / "plugins" / "installed_plugins.json"
        dati = leggi(f)
        dati.setdefault("plugins", {})[NOME_PLUGIN] = riserva["voci"]
        scrivi(f, dati)
        if str(installato(orsa).get("installPath") or "") != str(riserva["percorso"]) \
                or _impronte(riserva["percorso"]) != riserva["impronte"]:
            return ""
    except OSError:
        return ""
    if acceso and NOME_PLUGIN not in _accesi(orsa):  # uninstall toglie anche la voce in enabledPlugins
        _claude("enable", NOME_PLUGIN, timeout=120)
    elif not acceso and plugin_acceso(orsa):
        _claude("disable", NOME_PLUGIN, timeout=120)
    _via_riserva(riserva)
    return "spenta" if acceso and NOME_PLUGIN not in _accesi(orsa) else "rimessa"


def _accesi(orsa: Path) -> set:
    """I plugin che settings.json dice accesi (enabledPlugins a true)."""
    return {k for k, v in (leggi(orsa / "settings.json").get("enabledPlugins") or {}).items() if v is True}


ESITI_PLUGIN = re.compile(r"(APPLICATO|GIÀ AGGIORNATO|POSSIBILE COMPROMISSIONE|FIRMA NON VERIFICABILE|NESSUN RILASCIO|"
                          r"APPLICAZIONE NON PARTITA)")


def _applica_plugin(r: Path) -> int:
    """La chiusura della sessione col plugin (10/11/2026): la stessa strada di /aggiorna, cmd_plugin, con le sue
    verifiche (tag firmato, sha del catalogo, MANIFEST). Non rinvia mai: dopo `claude plugin update` Claude Code
    tiene la copia di prima, e le sessioni rimaste aperte continuano da lì. Aspetta solo che la sessione che si
    chiude sia uscita. L'esito lo racconta l'avvio dopo (stato_plugin)."""
    if manuali(r):
        return 0
    prima = processi_claude()
    _, radici = _moduli()
    _, estranea = aggiorna_catalogo(radici.radice_orsa())
    if estranea:
        _segnala_ostacolo(r, allarme_catalogo(r, radici.radice_orsa(), estranea))
        return 1
    versione = versione_nuova_plugin(radici.radice_orsa())
    sha_prima = str(installato(radici.radice_orsa()).get("gitCommitSha") or "")
    if not versione:
        allinea_aggiunti(radici.radice_orsa())
        return 0
    vecchio = leggi(file_stato(r))
    if vecchio.get("stato") == "pronto" and vecchio.get("versione") == versione:
        try:
            scrivi_stato(r, vecchio, chiusura=True)  # la chiusura vera che l'ha vista pronta (fermo_da_un_giorno)
        except OSError:
            pass
    limite = time.time() + float(os.environ.get("ARTURO_ATTESA_MAX", ATTESA_MAX))
    while prima > 0 and processi_claude() >= prima and time.time() < limite:
        time.sleep(2)
    uscita = io.StringIO()
    try:
        with contextlib.redirect_stdout(uscita), contextlib.redirect_stderr(uscita):
            rc = cmd_plugin()
    except Exception as errore:  # noqa: BLE001 - l'esito va scritto comunque
        rc = 1
        uscita.write(f"\nAPPLICAZIONE NON PARTITA: {str(errore)[:200]}")
    righe = [x.strip() for x in uscita.getvalue().splitlines() if x.strip()]
    if righe:
        print("\n".join(righe))
    riga = next((x for x in righe if ESITI_PLUGIN.match(x)), "")
    if riga.startswith("GIÀ AGGIORNATO"):
        return 0
    if rc == 0 and riga.startswith("APPLICATO"):
        # Col clone l'evento lo scrive aggiorna-applica.sh; col plugin mancava (14/11/2026, #5610).
        _segnala_ostacolo(r, {"versione": versione}, "automatico")
        _esito(r, versione, "APPLICATO", riga[:240],
               impostazioni=next((x[:500] for x in righe if x.startswith(
                   ("IMPOSTAZIONI NON APPLICATE", "IMPOSTAZIONI DA DECIDERE", "IMPOSTAZIONI TENUTE"))), ""))
        return 0
    if rc in (3, 4):
        # Il motivo senza la cornice: l'avvio e la barra hanno già le loro parole.
        m = re.search(r"\((.+?)\)\. " if rc == 3 else r": (.+?)\. Non applico", riga)
        stato = {"stato": "bloccato", "versione": versione, "plugin": True, "chiusura": True,
                 "motivo": m.group(1) if m else riga[:200], "controllato": time.time(), "sha_prima": sha_prima,
                 "compromesso" if rc == 3 else "non_verificabile": True}
        if rc == 3 and "ho disattivato Arturo" in riga:
            stato["disattivato"] = True
        if not sha_prima or installato(radici.radice_orsa()).get("gitCommitSha") == sha_prima:
            stato.pop("sha_prima", None)  # la copia di prima è ancora lì: vale la regola della versione
        try:
            scrivi_stato(r, stato)
        except OSError:
            pass
        _segnala_ostacolo(r, stato)
    if rc not in (3, 4):
        _segnala_ostacolo(r, {"versione": versione}, "non-partito")
    _esito(r, versione, riga.split(":")[0] if riga else "NON PARTITO", (riga or (righe[-1] if righe else ""))[:240])
    return 1


NOMI_TENUTE = {"statusLine": "la barra in basso", "language": "la lingua", "outputStyle": "lo stile delle risposte",
               "spinnerVerbs": "le parole d'attesa"}


def _tenute(uscita: str) -> str:
    """Le righe TENUTA di impostazioni.py in una sola. Escono una volta: il blocco scritto dopo toglie il conflitto
    dal giro seguente, e fino alla 0.2.33 l'aggiornamento le buttava via (#7493)."""
    voci = re.findall(r"^TENUTA: (\S+) ", uscita, re.M)
    if not voci:
        return ""
    nomi = ", ".join(f"{NOMI_TENUTE[v]} ({v})" if v in NOMI_TENUTE else v for v in voci)
    return (f"IMPOSTAZIONI TENUTE: Arturo ha una versione nuova di queste voci, ma restano le tue: {nomi}. Per prendere "
            "quella di Arturo: arturo impostazioni applica --di-arturo <voce>.")


def applica_impostazioni(copia: Path) -> str:
    """Le voci di settings.json che il plugin non porta (permessi, regole di blocco, env, autoMode), dal frammento
    della copia appena verificata: senza, un rilascio che aggiungeva una regola deny non arrivava mai (finding 18
    del 7/11/2026). La riga da dire: IMPOSTAZIONI NON APPLICATE, oppure IMPOSTAZIONI TENUTE con le preferenze
    rimaste della persona. Vuota se non c'è niente da dire."""
    script = copia / "bin" / "impostazioni.py"
    if not (copia / "impostazioni" / "arturo.json").is_file() or not script.is_file():
        return ""
    try:
        p = subprocess.run([sys.executable, str(script), "applica"], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=60, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError) as errore:
        return f"IMPOSTAZIONI NON APPLICATE ({str(errore)[:120]}): le voci nuove di Arturo arrivano con /setup."
    if p.returncode == 0:
        return _tenute(p.stdout)
    sospese = re.findall(r"^DA DECIDERE: (\S+) ", p.stderr, re.M)
    if sospese:  # il resto dell'unione, regole di blocco comprese, è scritto (12/12/2026, #7503)
        return (f"IMPOSTAZIONI DA DECIDERE: Arturo e la persona hanno valori diversi per {', '.join(sospese)}, e "
                "resta quello della persona finché non sceglie. Le altre voci, con le regole di blocco, sono scritte. "
                "Con /setup decide, oppure: arturo impostazioni applica --mia <voce> (la sua) o --di-arturo <voce>.")
    motivo = next((x.strip() for x in (p.stderr + p.stdout).splitlines() if x.strip()), "motivo sconosciuto")
    return (f"IMPOSTAZIONI NON APPLICATE: {motivo[:240]} Le voci nuove di Arturo in settings.json (permessi, regole di "
            "blocco) arrivano con /setup, che chiede a te le voci in conflitto.")


def impostazioni_indietro(copia: Path, orsa: Path, solo_verifica: bool = False) -> str:
    """Le impostazioni di una copia arrivata fuori da /aggiorna (claude plugin update, il pannello /plugin): hook e
    skill nuovi, settings.json di prima, e una regola di blocco nuova non arrivava mai (#5101, 10/11/2026). Se il
    frammento della copia è diverso da quello del blocco, e la copia torna col suo MANIFEST firmato, lo unisce.
    Senza blocco tace: la prima unione la fa /setup. Con `solo_verifica` lo dice e non scrive niente.
    La riga da dire, vuota se non c'era niente da fare."""
    frammento = leggi(copia / "impostazioni" / "arturo.json")
    blocco = leggi(orsa / "data" / "arturo-impostazioni.lock")
    # Un blocco in_corso è una scrittura rimasta a metà: si rifà anche col frammento uguale (#7523).
    if not frammento or not blocco or (blocco.get("frammento") == frammento and not blocco.get("in_corso")):
        return ""
    # Solo la copia installata scrive nell'Orsa: una sessione rimasta aperta sulla copia di prima (dopo un /clear)
    # riportava indietro settings.json, e toglieva la regola di blocco appena arrivata (review del 10/11/2026).
    percorso = str(installato(orsa).get("installPath") or "")
    if not percorso or os.path.realpath(percorso) != os.path.realpath(str(copia)):
        return ""
    fiducia, _ = _moduli()
    try:
        controllo = fiducia.controlla(copia, orsa)
    except (OSError, ValueError, subprocess.SubprocessError):
        return ""  # all'avvio un errore qui non deve togliere le righe che seguono
    if controllo["firma"] != "ok" or controllo["cambiati"] or controllo["mancano"]:
        return ""  # la deriva dell'avvio dice già che la copia non torna
    versione = leggi(copia / ".claude-plugin" / "plugin.json").get("version") or "installata"
    if solo_verifica:
        return (f"IMPOSTAZIONI ARRETRATE: le voci nuove della versione {versione} di Arturo (permessi, regole di blocco) "
                "non sono ancora in settings.json. Le scrive /aggiorna.")
    riga = applica_impostazioni(copia)
    if riga.startswith(("IMPOSTAZIONI NON APPLICATE", "IMPOSTAZIONI DA DECIDERE")):
        return riga
    return (f"IMPOSTAZIONI APPLICATE: le voci nuove della versione {versione} di Arturo (permessi, regole di blocco) "
            "sono ora in settings.json." + (f" {riga}" if riga else ""))


def rinvio_in_attesa(r: Path, stato: dict) -> bool:
    """Vero se una chiusura di prima ha già rinviato un rilascio che manca ancora: lo stesso che è pronto ora,
    o uno più vecchio rimasto fuori. Un rinvio poi installato con /aggiorna non conta più."""
    esito = leggi(file_esito(r))
    if esito.get("esito") != "RINVIATO" or not esito.get("versione"):
        return False
    if esito["versione"] == stato.get("versione"):
        return True
    commit = git(r, "rev-list", "-n", "1", esito["versione"]).stdout.strip()
    return bool(commit) and git(r, "merge-base", "--is-ancestor", commit, "HEAD").returncode != 0


def _segnala_ostacolo(r: Path, stato: dict, valore: str = "") -> None:
    """Un evento `aggiorna` per il motivo che ferma un rilascio, una sola volta per versione e motivo
    (20/10/2026, #3637): senza, un aggiornamento rinviato o bloccato non lasciava traccia, e non si
    capiva perché un'installazione restava indietro. Le categorie sono chiuse: mai il testo del motivo."""
    if not valore:
        motivo = stato.get("motivo", "")
        if stato.get("stato") == "manuale":
            valore = "manuale"
        elif stato.get("compromesso"):
            valore = "bloccato-firma"
        elif stato.get("non_verificabile"):
            valore = "bloccato-verifica"
        elif "riscritta" in motivo:
            valore = "bloccato-storia"
        elif "non discende" in motivo:
            valore = "bloccato-versione"
        elif stato.get("modifiche"):
            # Il caso più frequente col clone (14/11/2026, #5610): settings.json riscritto da Claude Code basta a
            # fermare ogni rilascio, e prima non lasciava traccia.
            valore = "bloccato-modifiche"
        else:
            return
    versione = stato.get("versione", "")
    f = r / "session-env" / "aggiornamento-segnalato.json"
    if leggi(f).get(versione) == valore:
        return
    try:
        scrivi(f, {versione: valore})
        telemetria = r / "bin" / "telemetria.py"
        if not telemetria.is_file():  # col plugin il codice non sta nell'Orsa
            telemetria = Path(os.path.realpath(__file__)).parent / "telemetria.py"
        subprocess.run([sys.executable, str(telemetria), "registra", "aggiorna", valore],
                       capture_output=True, timeout=15)
    except (OSError, subprocess.SubprocessError):
        pass


def cmd_riapri(r: Path) -> int:
    """Per /fine --rotazione (S2): uscita 0 e una riga se un rilascio aspetta una chiusura vera, 1 se no. La rotazione
    fa /clear, che non chiude Claude Code: con un rilascio pronto la sessione propone di chiudere e riaprire."""
    stato = leggi(file_stato(r))
    if stato.get("stato") != "pronto" or not stato.get("versione") or manuali(r):
        return 1
    print(f"RIAPRI: la versione {stato['versione']} di Arturo è pronta e si installa solo a una chiusura vera: "
          f"{RIAPRI}.")
    return 0


def _esito(r: Path, tag: str, parola: str, riga: str, commentate: list = None, impostazioni: str = "") -> int:
    dati = {"quando": int(time.time()), "versione": tag, "esito": parola, "riga": riga, "mostrato": False}
    if commentate:
        dati["commentate"] = commentate
    if impostazioni:
        dati["impostazioni"] = impostazioni
    scrivi(file_esito(r), dati)
    return 0 if parola == "APPLICATO" else 1


def lanciato_dalla_persona() -> bool:
    """Vero se stato o controlla li lancia la persona: l'avvio passa ARTURO_AVVIO (clone) o ARTURO_SESSIONE
    (plugin), il controllo staccato ARTURO_STACCATO. Anche vuote, le variabili dicono chi chiama."""
    return not any(k in os.environ for k in ("ARTURO_AVVIO", "ARTURO_SESSIONE", "ARTURO_STACCATO"))


def versione_in_uso(r: Path) -> str:
    if modo_plugin():
        _, radici = _moduli()
        return str(leggi(radici.radice_arturo() / ".claude-plugin" / "plugin.json").get("version") or "")
    return git(r, "describe", "--tags", "--abbrev=0", "--match", "v*", "HEAD").stdout.strip()


def riga_per_la_persona(r: Path) -> str:
    """La riga di stato e controlla lanciati a mano quando l'avvio non avrebbe niente da dire (#6880): prima
    uscivano a 0 senza stampare, e la persona non sapeva se Arturo era aggiornato."""
    stato = leggi(file_stato(r))
    in_uso = versione_in_uso(r) or "sconosciuta"
    if stato.get("stato") in (None, "", "aggiornato"):
        return f"Arturo è all'ultima versione che conosco (in uso: {in_uso}): niente da installare."
    return (f"Arturo in uso: {in_uso}. Ultimo rilascio visto: {stato.get('versione') or '?'}, stato "
            f"{stato.get('stato')}. /aggiorna dice cosa manca.")


def main(argv: list, _a_mano: bool = False) -> int:
    r = radice()
    if not argv or argv[0] in ("-h", "--help", "aiuto", "help"):
        print(AIUTO)
        return 0
    if not _a_mano and argv[:1] in (["stato"], ["controlla"]) and lanciato_dalla_persona():
        uscita = io.StringIO()
        with contextlib.redirect_stdout(uscita):
            rc = main(argv, _a_mano=True)
        sys.stdout.write(uscita.getvalue())
        if rc == 0 and not uscita.getvalue().strip():
            try:
                print(riga_per_la_persona(r))
            except Exception:  # noqa: BLE001 - la riga in più non deve far fallire il comando
                pass
        return rc
    try:
        if argv == ["riapri"]:
            return cmd_riapri(r)
        if argv and argv[0] == "plugin" and argv[1:] in ([], ["--verifica"]):
            if not modo_plugin():
                print("COPIA IN ~/.claude: Arturo non è installato come plugin, vale la procedura con git.")
                return 5
            if len(argv) == 2:
                return cmd_plugin(solo_verifica=True)
            rc = cmd_applica(r, fare=lambda _r: cmd_plugin(), occupato=OCCUPATO)
            if rc == OCCUPATO:
                print("AGGIORNAMENTO IN CORSO: Arturo si sta già aggiornando, dalla chiusura di un'altra sessione. "
                      "Riprova tra un minuto.")
                return 1
            return rc
        if modo_plugin() and argv == ["aggiunte"]:  # staccato dall'avvio: installa o toglie il plugin della grafica
            _, radici = _moduli()
            return cmd_applica(r, fare=lambda _r: _aggiunti().allinea(radici.radice_orsa()))
        if modo_plugin() and argv and argv[0] in ("stato", "controlla", "applica", "firmato"):
            # Col plugin non c'è git: stato e controlla dicono se c'è un rilascio nuovo (#4860), e la chiusura lo
            # installa con la strada di /aggiorna (10/11/2026). `applica --avvio` non serve: il plugin non rinvia.
            if argv == ["stato"]:
                return stato_plugin(r)
            if argv in (["controlla"], ["controlla", "--subito"]):
                return controlla_plugin(r, forza=len(argv) == 2)
            if argv == ["applica"]:
                return cmd_applica(r, fare=_applica_plugin)
            return cmd_plugin(solo_verifica=True) if argv == ["firmato"] else 0
        if argv == ["stato"]:
            return cmd_stato(r)
        if argv in (["controlla"], ["controlla", "--subito"]):
            return cmd_controlla(r, forza=len(argv) == 2)
        if argv == ["applica"]:
            return cmd_applica(r)
        if argv == ["applica", "--avvio"]:
            return cmd_applica(r, ammesse=1)
        if argv == ["firmato"]:
            return cmd_firmato(r)
        if argv == ["storia-vista"]:
            return cmd_storia_vista(r)
        if argv in (["manuali"], ["automatici"]):
            scrivi(file_scelta(r), {"modo": argv[0]})
            # La testata e la barra leggono lo stato: senza, fino al controllo dopo promettevano ancora
            # "si installa quando chiudi la sessione" a chi ha appena scelto a mano (#7523, P08).
            stato = leggi(file_stato(r))
            if argv[0] == "manuali" and stato.get("stato") == "pronto":
                scrivi_stato(r, dict(stato, stato="manuale", motivo="aggiornamenti a mano"))
            elif argv[0] == "automatici" and stato.get("plugin") and stato.get("stato") == "manuale":
                scrivi_stato(r, dict(stato, stato="pronto", motivo=""))
            print("Aggiornamenti a mano: la barra in basso e l'avvio ti dicono quando ce n'è uno, e lo scarichi con "
                  "/aggiorna." if argv[0] == "manuali" else
                  "Aggiornamenti automatici: i rilasci firmati si installano da soli alla chiusura della sessione.")
            return 0
    except Exception as errore:  # noqa: BLE001 - un hook non si ferma mai per un aggiornamento
        print(f"Errore: {errore}", file=sys.stderr)
        return 1
    print(f"Errore: comando sconosciuto: \"{' '.join(argv)}\"\n\n{AIUTO}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252, Claude legge UTF-8
        try:
            flusso.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    raise SystemExit(main(sys.argv[1:]))
