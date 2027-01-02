#!/usr/bin/env python3
"""bin/sync_transito.py: i dati di transito su un ramo sync, un giro alla volta, un push al minuto (23/11/2026,
revisione del 22/11, D5, #6424).

ST01 un giro senza cambi non fa nessun commit.
ST02 un handoff nuovo: un commit nel ramo sync, nessun commit su main (che lo ignora), push sul ramo sync.
ST03 due giri entro il minuto: il secondo fa il suo commit ma non spinge. Dopo il minuto spinge.
ST04 il lucchetto preso da un processo vivo: il giro esce 0 e non committa. Un pid morto: il lucchetto si riprende.
ST05 una chiave nel file: exit 7, niente commit, il file è nominato e il valore no.
ST06 origin è il repository pubblico di Arturo, o la visibilità non è PRIVATE: commit locale, niente push.
ST07 --migra --prova non scrive niente.
ST08 due macchine scrivono INDEX.md insieme (merge=union): il rebase le unisce, nessun marcatore.
ST09 un lucchetto .lock sotto data/ resta fuori dal ramo sync.
ST10 il pull di main porta il commit che toglie i path di transito (git rm --cached e .gitignore): un file
     cambiato qui non manda in conflitto l'autostash, i file spariti dal disco tornano da --dopo-il-pull con la
     copia più nuova, e il ramo sync non registra cancellazioni.
ST11 una cancellazione vera arrivata da main (la retention di una macchina non migrata) non torna.
ST12 col segno "pull in corso" il giro non committa; un segno vecchio di oltre 10 minuti non ferma più.
ST13 --dopo-il-pull porta i commit dell'altra macchina anche dentro il minuto.
ST14 più di 25 file cancellati in un giro: exit 4, niente commit; con SYNC_TRANSITO_CANCELLAZIONI_OK=1 passa.
ST15 un giro senza niente di nuovo non tocca la rete: con origin irraggiungibile esce 0 senza errori.
ST16 la seconda macchina si aggancia senza un handoff che il ramo ha: non lo cancella dal ramo e lo riprende
     su disco; un file cambiato solo sul ramo vince, uno cambiato da tutte e due le parti si fonde.
ST18 fine riga di Windows (una macchina Windows, 24/11/2026): main ha core.autocrlf=true e le note stanno su disco in CRLF.
     Agganciata al ramo, la macchina non vede cambiato nessun file, e sul ramo non entra nessun CR.
ST19 mille note con nomi lunghi e un handoff nello stesso giro: il commit non passa i path nella riga di comando,
     che su Windows si ferma a 32.767 caratteri (WinError 206). Un git finto rifiuta le righe oltre 30.000.
ST20 un collegamento simbolico di main (data/handoffs/link -> volta): la macchina Windows lo ha su disco come
     file di testo e non lo mette nel ramo; se c'era già entrato, il giro lo toglie. L'altra macchina, col
     collegamento vero su disco, riceve il ramo senza conflitto nel rebase.
ST21 due macchine cambiano la stessa nota e lo stesso handoff (24/11/2026): il giro della seconda non si ferma.
     La nota tiene le righe di tutte e due, l'handoff la versione scritta per ultimo, anche se è quella dell'altra.
ST22 un giro fermo (exit 4) da più di 10 minuti stampa AVVISO una volta sola; il primo giro riuscito toglie il segno.
ST23 un file con le righe <<<<<<< e >>>>>>> (stati.json dopo un merge fermo, #5528): exit 4, niente commit e
     niente push, lo stage vuoto. Un titolo Markdown con ======= passa. Tolti i segni, il giro riparte.
ST24 anche una chiave nello stage (exit 7) e un rebase di main a metà (exit 0) contano come blocco: dopo 10
     minuti l'AVVISO col motivo, senza il valore della chiave; il primo giro riuscito toglie il segno (#6566).
ST25 il pre-push blocca ogni push (gitleaks, 25/11/2026, #6654): un pre-push finto stampa la riga INF colorata su
     stdout e la riga BLOCK su stderr. Il giro esce 9, dice la riga BLOCK senza la INF e senza i colori, e dopo 10
     minuti stampa l'AVVISO col motivo. Tolto il blocco, il push passa e il segno sparisce.
ST26 su Windows shutil.which("bash") trova il bash di WSL in System32 (segnalazione n. 120, 1/12/2026): gh non
     parte e il push salta con "visibilità sconosciuta". Il bash per gh è quello di Git accanto a git.exe; un bash
     fuori da System32 resta com'è, e fuori da Windows non cambia niente.
ST29 /inizio (bin/sync-config.sh) su una macchina migrata porta l'handoff dell'altra macchina, anche quando il sync di
     main è fermo per un file modificato, e toglie il segno "pull in corso" (#6483).
ST30 --prima-del-pull riporta un handoff alla copia di main, poi il pull non parte: --dopo-il-pull rimette la copia
     nuova, e il ramo sync non torna indietro.
ST31 due macchine cambiano il frontmatter della stessa nota (12/12/2026): ogni chiave esce una volta sola. Gli elenchi
     si sommano (una voce tolta resta tolta), uno scalare viene dal commit più recente anche se è dell'altra
     macchina, `metadata:` si unisce allo stesso modo, il corpo tiene le righe di tutte e due.
ST32 una nota riscritta da un'altra sessione dopo il controllo dei segreti (revisione del 13/12/2026, M06, #7523): nel
     commit c'è il testo controllato, non quello del disco. Il testo nuovo entra col giro dopo.
ST33 (revisione del 23/12/2026) una chiave in una nota col nome accentato, con diff.noprefix nella config di git, o
     in una nota UTF-16: exit 7, niente commit. Le stesse note senza chiave entrano nel ramo.
ST34 (23/12/2026) il repository diventa pubblico dopo il primo push: il giro di /fine (--subito) chiede di nuovo la
     visibilità e non spinge; se gh non risponde vale la risposta dell'ultima ora.
ST17 una macchina ferma riceve le note dell'altra senza spingere niente (24/11/2026): passati i 5 minuti
     dall'ultimo fetch (SYNC_TRANSITO_ENTRATA) il giro fa fetch e rebase; dentro i 5 minuti non tocca la rete.
ST35 git --git-dir=.git-sync status gira (exit 0): core.excludesFile punta a un file vero, non a os.devnull, che
     su Windows vale "nul" e fa morire git status (una macchina Windows, 24/11/2026).
ST36 una macchina migrata col codice vecchio (autocrlf=false nel ramo sync) ha in stage blob CRLF: al passaggio
     a core.autocrlf=true il giro rifà lo stage, e sul remote non arriva nessun CR.
ST37 i registri di Melchior: due macchine allungano .melchior-log.jsonl e il rebase unisce le righe senza
     conflitto; la coda .melchior-crystallize-queue.jsonl esce dal ramo e resta su disco.
ST38 un comando oltre il suo tempo, con un figlio che tiene aperta l'uscita (il fetch con l'ssh appeso su Windows,
     28/12/2026): run() torna subito dopo il limite, non alla fine del figlio, e su Windows chiude anche il figlio.
ST39 lo stesso per gli altri script che parlano con la rete: lancia() di bin/avvio.py, run() di bin/fine-coda.py e git()
     di bin/aggiornamenti.py, che avvisi.py usa per i suoi (28/12/2026, #7938).
ST40 un pushurl di .git-sync che porta altrove: la visibilità si chiede anche per quell'indirizzo, e se non è privato non
     parte niente (#8042).
ST41 l'indirizzo di Arturo scritto con una barra in fondo, maiuscole o porta resta quello di Arturo: /inizio
     (bin/sync-config.sh) non applica i commit di main che nessun rilascio firma (#8042).

La coda di /fine (bin/fine-coda.py) con il ramo sync:
FY01 con .git-sync migrato: handoff e indice non entrano nel commit su main né vanno sul remote main; li porta
     il ramo sync, e il remote lo riceve. La riga della coda lo dice.
FY02 senza .git-sync (macchina non migrata) il comportamento è quello di prima: l'handoff esce su main.
FY03 una chiave in un handoff col ramo sync attivo: exit 7, niente sul ramo sync del remote.
FY04 la coda lanciata da una sottocartella della config (data/handoffs): handoff e indice entrano lo stesso nel
     ramo sync. Prima il git del ramo sync leggeva i path dalla cartella corrente, e "git add" non trovava
     data/handoffs/INDEX.md (segnalazione n. 101, 24/11/2026).
FY05 il passo del ramo sync fallisce (index.lock di .git-sync occupato): la coda esce 6, non 0, e lo dice.
FY06 un altro giro tiene il lucchetto del ramo sync oltre l'attesa: la coda esce 6, non 0, e dice che handoff e
     note non sono sul ramo. Prima usciva 0 con "niente da committare" (segnalazione n. 102, 24/11/2026).
FY07 il ramo sync è fermo da 11 minuti su un push rifiutato: la riga della coda dice il motivo (la riga BLOCK), non
     "bloccato da 11 minuti" né la riga AVVISO, che resta sotto. Prima la coda prendeva l'ultima riga (#6655).
FY08 una nota della sessione (path dall'aggancio personale) già portata sul ramo sync dal giro del minuto: la coda
     dice "note della sessione sul ramo sync: 1" ed esce 0, e "fuori dal commit" non elenca la nota, anche se
     main la traccia ancora. Prima diceva solo "niente da committare su main", e la sessione la credeva persa (#7409).
FY09 una nota della sessione che il ramo sync non prende (una copia .bak-): la coda la nomina come NON sul ramo
     sync ed esce 9, il codice del passo a metà.
"""
from __future__ import annotations

import argparse
import importlib.util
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

QUI = Path(__file__).resolve().parent
SCRIPT = QUI.parent / "bin" / "sync_transito.py"
TOKEN = "gh" + "p_" + "A1b2C3d4" * 5


def sh(cwd, *a, env=None):
    p = subprocess.run(list(a), cwd=str(cwd), capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=env)  # git scrive UTF-8, Windows leggerebbe cp1252 (ST30)
    return p.stdout.strip()


class Macchina:
    def __init__(self, tmp: Path, nome: str, origin: Path, url=None):
        self.cl = tmp / nome
        self.cl.mkdir()
        sh(self.cl, "git", "init", "-q", "-b", "main")
        sh(self.cl, "git", "config", "user.name", "Prova")
        sh(self.cl, "git", "config", "user.email", "prova@example.com")
        sh(self.cl, "git", "remote", "add", "origin", url or str(origin))
        (self.cl / ".gitattributes").write_text("data/handoffs/INDEX.md merge=union\n", encoding="utf-8")
        (self.cl / ".gitignore").write_text("data/handoffs/\ndata/memory/\n", encoding="utf-8")
        sh(self.cl, "git", "add", ".")
        sh(self.cl, "git", "commit", "-q", "-m", "base")
        self.env = dict(os.environ, SYNC_TRANSITO_CLAUDE=str(self.cl), SYNC_TRANSITO_VISIBILITA="PRIVATE")

    def scrivi(self, rel, testo):
        p = self.cl / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(testo, encoding="utf-8", newline="\n")  # LF su ogni sistema: a fa da Mac, solo b scrive CRLF (ST18)

    def lancia(self, *a, env=None):
        return subprocess.run([sys.executable, str(SCRIPT), *a], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", env=env or self.env, timeout=120)

    def sync(self, *a):
        return sh(self.cl, "git", f"--git-dir={self.cl / '.git-sync'}", f"--work-tree={self.cl}", *a)

    def commit_sync(self):
        return int(self.sync("rev-list", "--count", "HEAD") or 0)

    def commit_main(self):
        return int(sh(self.cl, "git", "rev-list", "--count", "HEAD") or 0)


def coppia(tmp):
    origin = tmp / "origin.git"
    sh(tmp, "git", "init", "-q", "--bare", "-b", "main", str(origin))
    return origin


def st01(tmp):
    m = Macchina(tmp, "m", coppia(tmp))
    m.scrivi("data/handoffs/a/HANDOFF_1.md", "uno\n")
    m.lancia("--migra")
    n = m.commit_sync()
    r = m.lancia("--giro")
    if r.returncode != 0 or m.commit_sync() != n or "niente da committare" not in r.stdout:
        return f"rc={r.returncode} commit {n}->{m.commit_sync()} {r.stdout!r}"


def st02(tmp):
    origin = coppia(tmp)
    m = Macchina(tmp, "m", origin)
    main_prima = m.commit_main()
    m.scrivi("data/handoffs/a/HANDOFF_1.md", "uno\n")
    r = m.lancia("--migra")
    remoto = sh(tmp, "git", f"--git-dir={origin}", "ls-tree", "-r", "--name-only", "sync")
    if r.returncode != 0 or m.commit_main() != main_prima or "data/handoffs/a/HANDOFF_1.md" not in remoto:
        return f"rc={r.returncode} main {main_prima}->{m.commit_main()} remoto={remoto!r} {r.stdout!r}{r.stderr!r}"
    if sh(m.cl, "git", "status", "--short"):
        return f"main non pulito: {sh(m.cl, 'git', 'status', '--short')!r}"


def st03(tmp):
    origin = coppia(tmp)
    m = Macchina(tmp, "m", origin)
    m.scrivi("data/handoffs/a/HANDOFF_1.md", "uno\n")
    m.lancia("--migra")
    m.scrivi("data/handoffs/a/HANDOFF_2.md", "due\n")
    r = m.lancia("--giro")
    sul_remoto = sh(tmp, "git", f"--git-dir={origin}", "rev-list", "--count", "sync")
    if "push al prossimo minuto" not in r.stdout or m.commit_sync() <= int(sul_remoto):
        return f"secondo giro: {r.stdout!r} locale {m.commit_sync()} remoto {sul_remoto}"
    env = dict(m.env, SYNC_TRANSITO_MINUTO="0")
    r = m.lancia("--giro", env=env)
    sul_remoto2 = sh(tmp, "git", f"--git-dir={origin}", "rev-list", "--count", "sync")
    if "push riuscito" not in r.stdout or int(sul_remoto2) != m.commit_sync():
        return f"dopo il minuto: {r.stdout!r} locale {m.commit_sync()} remoto {sul_remoto2}"


def st04(tmp):
    m = Macchina(tmp, "m", coppia(tmp))
    m.scrivi("data/handoffs/a/HANDOFF_1.md", "uno\n")
    m.lancia("--migra")
    n = m.commit_sync()
    m.scrivi("data/handoffs/a/HANDOFF_2.md", "due\n")
    lock = m.cl / ".git-sync" / "lock"
    lock.write_text(f"{os.getppid()}\n", encoding="ascii")  # il processo che ha lanciato il banco è vivo
    r = m.lancia("--giro")
    if r.returncode != 0 or m.commit_sync() != n or "lucchetto" not in r.stdout:
        return f"vivo: rc={r.returncode} commit {n}->{m.commit_sync()} {r.stdout!r}"
    lock.write_text("999999\n", encoding="ascii")  # un pid che non esiste
    r = m.lancia("--giro")
    if r.returncode != 0 or m.commit_sync() != n + 1 or lock.exists():
        return f"morto: rc={r.returncode} commit {n}->{m.commit_sync()} lock={lock.exists()} {r.stdout!r}"


def st05(tmp):
    m = Macchina(tmp, "m", coppia(tmp))
    m.scrivi("data/handoffs/a/HANDOFF_1.md", "uno\n")
    m.lancia("--migra")
    n = m.commit_sync()
    m.scrivi("data/memory/nota.md", f"chiave {TOKEN}\n")
    r = m.lancia("--giro")
    if r.returncode != 7 or m.commit_sync() != n or "nota.md" not in r.stdout or TOKEN in r.stdout + r.stderr:
        return f"rc={r.returncode} commit {n}->{m.commit_sync()} {r.stdout!r}"


def st33(tmp):
    m = Macchina(tmp, "m", coppia(tmp))
    m.scrivi("data/handoffs/a/HANDOFF_1.md", "uno\n")
    m.lancia("--migra")
    n = m.commit_sync()
    senza = dict(m.env, GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="diff.noprefix", GIT_CONFIG_VALUE_0="true")
    for nome, codifica, env in (("perché.md", "utf-8", m.env), ("nota.md", "utf-8", senza), ("larga.md", "utf-16", m.env)):
        m.scrivi(f"data/memory/{nome}", "")
        (m.cl / "data/memory" / nome).write_bytes(f"chiave {TOKEN}\n".encode(codifica))
        r = m.lancia("--giro", env=env)
        if r.returncode != 7 or m.commit_sync() != n or nome not in r.stdout or TOKEN in r.stdout + r.stderr:
            return f"{nome}: rc={r.returncode} commit {n}->{m.commit_sync()} {r.stdout!r}"
        (m.cl / "data/memory" / nome).write_bytes("una nota è qui\n".encode(codifica))
    r = m.lancia("--giro")
    if r.returncode != 0 or m.commit_sync() == n:
        return f"note pulite: rc={r.returncode} {r.stdout!r}"


def st34(tmp):
    m = Macchina(tmp, "m", coppia(tmp))
    finti = tmp / "finti"
    finti.mkdir()
    env = dict(m.env, PATH=str(finti) + os.pathsep + os.environ.get("PATH", ""), SYNC_TRANSITO_MINUTO="0")
    env.pop("SYNC_TRANSITO_VISIBILITA")

    def gh(corpo):
        (finti / "gh").write_text(f"#!/bin/sh\n{corpo}\n", encoding="utf-8", newline="\n")
        (finti / "gh").chmod(0o755)

    def nel_remoto():
        return sh(tmp / "origin.git", "git", "ls-tree", "-r", "--name-only", "sync").split()

    for nome, corpo, arriva in (("a.md", "echo PRIVATE", True), ("b.md", "exit 1", True), ("c.md", "echo PUBLIC", False)):
        gh(corpo)
        m.scrivi(f"data/memory/{nome}", "nota\n")
        r = m.lancia("--migra" if nome == "a.md" else "--subito", env=env)
        if r.returncode != 0 or (f"data/memory/{nome}" in nel_remoto()) != arriva:
            return f"{nome} con gh {corpo!r}: rc={r.returncode} remoto={nel_remoto()} {r.stdout!r}"


def st06(tmp):
    origin = coppia(tmp)
    m = Macchina(tmp, "m", origin, url="git@github.com:stellakamikaze/arturo.git")
    m.scrivi("data/handoffs/a/HANDOFF_1.md", "uno\n")
    r = m.lancia("--migra")
    if r.returncode != 0 or m.commit_sync() != 1 or "solo locale" not in r.stdout:
        return f"arturo: rc={r.returncode} commit {m.commit_sync()} {r.stdout!r}"
    origin2 = tmp / "o2.git"
    sh(tmp, "git", "init", "-q", "--bare", "-b", "main", str(origin2))
    m2 = Macchina(tmp, "m2", origin2)
    m2.scrivi("data/handoffs/a/HANDOFF_1.md", "uno\n")
    r = m2.lancia("--migra", env=dict(m2.env, SYNC_TRANSITO_VISIBILITA="PUBLIC"))
    if "solo locale" not in r.stdout or sh(tmp, "git", f"--git-dir={origin2}", "branch", "--list", "sync"):
        return f"pubblico: {r.stdout!r}"


def st07(tmp):
    m = Macchina(tmp, "m", coppia(tmp))
    m.scrivi("data/handoffs/a/HANDOFF_1.md", "uno\n")
    r = m.lancia("--migra", "--prova")
    if r.returncode != 0 or (m.cl / ".git-sync").exists() or "(prova)" not in r.stdout:
        return f"rc={r.returncode} .git-sync={(m.cl / '.git-sync').exists()} {r.stdout!r}"


def st08(tmp):
    origin = coppia(tmp)
    a = Macchina(tmp, "a", origin)
    a.scrivi("data/handoffs/INDEX.md", "riga base\n")
    a.lancia("--migra")
    b = Macchina(tmp, "b", origin)
    b.scrivi("data/handoffs/INDEX.md", "riga base\n")
    b.lancia("--migra")  # aggancia il ramo di a, il file su disco è già uguale
    a.scrivi("data/handoffs/INDEX.md", "riga base\nriga di a\n")
    b.scrivi("data/handoffs/INDEX.md", "riga base\nriga di b\n")
    zero = dict(a.env, SYNC_TRANSITO_MINUTO="0")
    ra = a.lancia("--giro", env=zero)
    rb = b.lancia("--giro", env=dict(b.env, SYNC_TRANSITO_MINUTO="0"))
    ra2 = a.lancia("--giro", env=zero)
    for m, nome in ((a, "a"), (b, "b")):
        testo = (m.cl / "data/handoffs/INDEX.md").read_text(encoding="utf-8")
        if "<<<<<<<" in testo:
            return f"marcatori in {nome}: {testo!r} | {ra.stdout!r} {rb.stdout!r} {rb.stderr!r}"
    tb = (b.cl / "data/handoffs/INDEX.md").read_text(encoding="utf-8")
    if "riga di a" not in tb or "riga di b" not in tb:
        return f"b non ha le due righe: {tb!r} | {rb.stdout!r} {rb.stderr!r}"


def st09(tmp):
    m = Macchina(tmp, "m", coppia(tmp))
    m.scrivi("data/handoffs/a/HANDOFF_1.md", "uno\n")
    m.scrivi("data/memory/.indice.lock", "123\n")
    m.scrivi("data/memory/nota.md.bak-1", "vecchia\n")
    m.lancia("--migra")
    tracciati = m.sync("ls-files")
    if ".lock" in tracciati or ".bak-" in tracciati or "HANDOFF_1.md" not in tracciati:
        return f"tracciati: {tracciati!r}"


def con_dati_su_main(tmp):
    """Una macchina migrata la cui main traccia ancora handoff e stati (prima del passo 5), e un autore che
    lavora su un'altra copia di main."""
    origin = coppia(tmp)
    m = Macchina(tmp, "m", origin)
    (m.cl / ".gitignore").write_text("", encoding="utf-8")
    m.scrivi("data/handoffs/a/HANDOFF_1.md", "uno\n")
    m.scrivi("data/handoffs/a/HANDOFF_2.md", "due\n")
    m.scrivi("data/progetti/stati.json", "{}\n")
    sh(m.cl, "git", "add", "-A")
    sh(m.cl, "git", "commit", "-q", "-m", "dati su main")
    sh(m.cl, "git", "push", "-q", "origin", "main")
    m.lancia("--migra")
    autore = tmp / "autore"
    sh(tmp, "git", "clone", "-q", str(origin), str(autore))
    sh(autore, "git", "config", "user.name", "Autore")
    sh(autore, "git", "config", "user.email", "autore@example.com")
    return origin, m, autore


def pull_di_main(m):
    """Quello che fa config-sync-pull.sh: --prima-del-pull, il pull con l'autostash, poi --dopo-il-pull."""
    prima = sh(m.cl, "git", "rev-parse", "HEAD")
    r1 = m.lancia("--prima-del-pull")
    p = subprocess.run(["git", "pull", "-q", "--rebase", "--autostash", "origin", "main"], cwd=str(m.cl),
                       capture_output=True, text=True)
    conflitti = sh(m.cl, "git", "diff", "--name-only", "--diff-filter=U")
    if p.returncode != 0 or conflitti:
        raise RuntimeError(f"pull di main: rc={p.returncode} conflitti={conflitti!r} {p.stderr[-300:]!r} {r1.stdout!r}")
    return prima, r1


def st10(tmp):
    origin, m, autore = con_dati_su_main(tmp)
    m.scrivi("data/handoffs/a/HANDOFF_1.md", "uno\npiù nuovo\n")  # cambio di questa macchina, solo su disco
    sh(autore, "git", "rm", "-r", "-q", "--cached", "data")
    (autore / ".gitignore").write_text("data/handoffs/\ndata/progetti/stati.json\n", encoding="utf-8")
    sh(autore, "git", "add", ".gitignore")
    sh(autore, "git", "commit", "-q", "-m", "via i path di transito")
    sh(autore, "git", "push", "-q", "origin", "main")
    prima, r1 = pull_di_main(m)
    spariti = not (m.cl / "data/handoffs/a/HANDOFF_1.md").exists()
    r2 = m.lancia("--dopo-il-pull", prima)
    h1 = m.cl / "data/handoffs/a/HANDOFF_1.md"
    testo = h1.read_text(encoding="utf-8") if h1.exists() else None
    tracciati = m.sync("ls-files")
    if not spariti or testo != "uno\npiù nuovo\n" or "ripristinati 3" not in r2.stdout \
            or "HANDOFF_2.md" not in tracciati or (m.cl / ".git-sync" / "pull-in-corso").exists():
        return f"spariti={spariti} testo={testo!r} {r1.stdout!r} {r2.stdout!r}{r2.stderr!r} tracciati={tracciati!r}"
    if m.sync("log", "--diff-filter=D", "--name-only", "--format=") != "":
        return f"cancellazioni nel ramo: {m.sync('log', '--diff-filter=D', '--name-only', '--format=')!r}"


def st11(tmp):
    origin, m, autore = con_dati_su_main(tmp)
    sh(autore, "git", "rm", "-q", "data/handoffs/a/HANDOFF_2.md")
    sh(autore, "git", "commit", "-q", "-m", "retention")
    sh(autore, "git", "push", "-q", "origin", "main")
    prima, _ = pull_di_main(m)
    r = m.lancia("--dopo-il-pull", prima)
    if r.returncode != 0 or "sync dopo il pull" not in r.stdout or "HANDOFF_1.md" not in m.sync("ls-files"):
        return f"dopo il pull non girato: rc={r.returncode} {r.stdout!r}{r.stderr[-200:]!r}"
    if (m.cl / "data/handoffs/a/HANDOFF_2.md").exists() or "HANDOFF_2.md" in m.sync("ls-files") \
            or "ripristinati" in r.stdout:
        return f"la cancellazione è tornata: {r.stdout!r} {m.sync('ls-files')!r}"


def st12(tmp):
    m = Macchina(tmp, "m", coppia(tmp))
    m.scrivi("data/handoffs/a/HANDOFF_1.md", "uno\n")
    m.lancia("--migra")
    n = m.commit_sync()
    m.scrivi("data/handoffs/a/HANDOFF_2.md", "due\n")
    segno = m.cl / ".git-sync" / "pull-in-corso"
    segno.write_text("1 1\n", encoding="utf-8")
    r = m.lancia("--giro")
    if r.returncode != 0 or m.commit_sync() != n or "pull della config in corso" not in r.stdout:
        return f"col segno: rc={r.returncode} commit {n}->{m.commit_sync()} {r.stdout!r}"
    vecchio = time.time() - 700
    os.utime(segno, (vecchio, vecchio))
    r = m.lancia("--giro")
    if m.commit_sync() != n + 1:
        return f"segno vecchio: commit {n}->{m.commit_sync()} {r.stdout!r}"


def st13(tmp):
    origin = coppia(tmp)
    a = Macchina(tmp, "a", origin)
    a.scrivi("data/handoffs/a/HANDOFF_1.md", "uno\n")
    a.lancia("--migra")
    b = Macchina(tmp, "b", origin)
    b.scrivi("data/handoffs/a/HANDOFF_1.md", "uno\n")
    b.lancia("--migra")
    a.scrivi("data/handoffs/a/HANDOFF_2.md", "due di a\n")
    a.lancia("--giro", env=dict(a.env, SYNC_TRANSITO_MINUTO="0"))
    r = b.lancia("--dopo-il-pull", sh(b.cl, "git", "rev-parse", "HEAD"))
    h2 = b.cl / "data/handoffs/a/HANDOFF_2.md"
    if r.returncode != 0 or not h2.exists() or "aggiornato" not in r.stdout:
        return f"rc={r.returncode} h2={h2.exists()} {r.stdout!r}{r.stderr!r}"


def st14(tmp):
    m = Macchina(tmp, "m", coppia(tmp))
    for i in range(30):
        m.scrivi(f"data/memory/nota{i}.md", f"{i}\n")
    m.lancia("--migra")
    n = m.commit_sync()
    shutil.rmtree(m.cl / "data" / "memory")
    r = m.lancia("--giro")
    if r.returncode != 4 or m.commit_sync() != n or "30 file cancellati" not in r.stdout:
        return f"rc={r.returncode} commit {n}->{m.commit_sync()} {r.stdout!r}"
    r = m.lancia("--giro", env=dict(m.env, SYNC_TRANSITO_CANCELLAZIONI_OK="1"))
    if r.returncode != 0 or m.commit_sync() != n + 1:
        return f"col via: rc={r.returncode} commit {n}->{m.commit_sync()} {r.stdout!r}"


def st15(tmp):
    m = Macchina(tmp, "m", coppia(tmp))
    m.scrivi("data/handoffs/a/HANDOFF_1.md", "uno\n")
    m.lancia("--migra")
    sh(m.cl, "git", "remote", "set-url", "origin", str(tmp / "non-esiste.git"))
    r = m.lancia("--giro", env=dict(m.env, SYNC_TRANSITO_MINUTO="0"))
    if r.returncode != 0 or "remote" in r.stdout or "push" in r.stdout:
        return f"rc={r.returncode} {r.stdout!r}{r.stderr!r}"


def st17(tmp):
    origin = coppia(tmp)
    a = Macchina(tmp, "a", origin)
    a.scrivi("data/memory/uno.md", "uno\n")
    a.lancia("--migra")
    b = Macchina(tmp, "b", origin)
    b.scrivi("data/memory/uno.md", "uno\n")
    b.lancia("--migra")
    a.scrivi("data/memory/nota-di-a.md", "scritta su a\n")
    a.lancia("--giro", env=dict(a.env, SYNC_TRANSITO_MINUTO="0"))
    nota = b.cl / "data/memory/nota-di-a.md"
    r = b.lancia("--giro")
    if r.returncode != 0 or nota.exists():
        return f"dentro i 5 minuti: rc={r.returncode} nota={nota.exists()} {r.stdout!r}"
    r = b.lancia("--giro", env=dict(b.env, SYNC_TRANSITO_ENTRATA="0"))
    if r.returncode != 0 or not nota.exists() or "aggiornato" not in r.stdout or b.sync("status", "--short"):
        return f"dopo i 5 minuti: rc={r.returncode} nota={nota.exists()} {r.stdout!r}{r.stderr!r}"


def st18(tmp):
    origin = coppia(tmp)
    a = Macchina(tmp, "a", origin)
    for i in range(5):
        a.scrivi(f"data/memory/nota-{i}.md", f"riga uno {i}\nriga due\n")
    a.lancia("--migra")
    b = Macchina(tmp, "b", origin)
    sh(b.cl, "git", "config", "core.autocrlf", "true")
    for i in range(5):
        p = b.cl / f"data/memory/nota-{i}.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(f"riga uno {i}\r\nriga due\r\n".encode())
    r = b.lancia("--migra", env=dict(b.env, SYNC_TRANSITO_MINUTO="0"))
    cambiati = b.sync("status", "--short")
    blob = sh(tmp, "git", f"--git-dir={origin}", "show", "sync:data/memory/nota-0.md", env=None)
    cr = subprocess.run(["git", f"--git-dir={origin}", "show", "sync:data/memory/nota-0.md"],
                        capture_output=True).stdout
    con_cr = b"\r" in cr
    if r.returncode != 0 or cambiati or con_cr or "riga uno 0" not in blob or b.commit_sync() != a.commit_sync():
        return f"rc={r.returncode} cambiati={cambiati!r} cr={con_cr} commit a={a.commit_sync()} " \
               f"b={b.commit_sync()} {r.stdout.strip()[-300:]!r}"


def st19(tmp):
    if os.name == "nt":
        dichiara("ST19", "il git finto è uno script sh; su Windows il limite vero lo prova una macchina Windows")
        return None
    vero = shutil.which("git")
    finto = tmp / "bin"
    finto.mkdir()
    (finto / "git").write_text(
        "#!/bin/sh\n"
        "n=$(printf '%s' \"$*\" | wc -c)\n"
        "if [ \"$n\" -gt 30000 ]; then echo \"riga di comando di $n caratteri (WinError 206)\" >&2; exit 1; fi\n"
        f"exec '{vero}' \"$@\"\n", encoding="utf-8")
    (finto / "git").chmod(0o755)
    m = Macchina(tmp, "m", coppia(tmp))
    m.scrivi("data/handoffs/a/HANDOFF_1.md", "uno\n")
    m.lancia("--migra")
    lungo = "nota-con-un-nome-lungo-come-quelli-veri-della-memoria-di-melchior-e-dei-suoi-progetti"
    for i in range(1000):
        m.scrivi(f"data/memory/{lungo}-{i:04d}.md", f"nota {i}\n")
    m.scrivi("data/handoffs/a/HANDOFF_1.md", "uno, cambiato\n")
    n = m.commit_sync()
    r = m.lancia("--giro", env=dict(m.env, PATH=f"{finto}{os.pathsep}{os.environ['PATH']}"))
    if r.returncode != 0 or m.commit_sync() != n + 2 or m.sync("status", "--short"):
        return f"rc={r.returncode} commit {n}->{m.commit_sync()} {r.stdout.strip()[-300:]!r}"


def st20(tmp):
    if os.name == "nt":
        dichiara("ST20", "os.symlink su Windows chiede privilegi; il caso Windows qui si simula con core.symlinks")
        return None
    origin = coppia(tmp)
    a = Macchina(tmp, "a", origin)
    a.scrivi("data/handoffs/volta/H.md", "h\n")
    os.symlink("volta", a.cl / "data/handoffs/link")
    a.lancia("--migra")
    b = Macchina(tmp, "b", origin)
    sh(b.cl, "git", "config", "core.symlinks", "false")
    b.scrivi("data/handoffs/volta/H.md", "h\n")
    b.scrivi("data/handoffs/link", "volta")
    blob = sh(b.cl, "git", "hash-object", "-w", "data/handoffs/link")
    sh(b.cl, "git", "update-index", "--add", "--cacheinfo", f"120000,{blob},data/handoffs/link")
    sh(b.cl, "git", "commit", "-q", "-m", "collegamento")
    b.lancia("--migra", env=dict(b.env, SYNC_TRANSITO_MINUTO="0"))
    # Lo stato di prima della correzione: il file di testo è già entrato nel ramo e sta su origin.
    b.sync("add", "-f", "data/handoffs/link")
    b.sync("commit", "-q", "-m", "come su Windows prima della correzione")
    b.sync("push", "-q", "origin", "HEAD:sync")
    b.scrivi("data/handoffs/volta/H2.md", "da b\n")
    r = b.lancia("--giro", env=dict(b.env, SYNC_TRANSITO_MINUTO="0"))
    albero = sh(tmp, "git", f"--git-dir={origin}", "ls-tree", "-r", "--name-only", "sync")
    if r.returncode != 0 or "data/handoffs/link" in albero.split("\n"):
        return f"b: rc={r.returncode} link nel ramo={'data/handoffs/link' in albero.split(chr(10))} " \
               f"{r.stdout.strip()[-300:]!r}"
    r = a.lancia("--giro", env=dict(a.env, SYNC_TRANSITO_ENTRATA="0"))
    if r.returncode != 0 or not (a.cl / "data/handoffs/link").is_symlink() \
            or not (a.cl / "data/handoffs/volta/H2.md").exists():
        return f"a: rc={r.returncode} {r.stdout.strip()[-300:]!r}{r.stderr.strip()[-200:]!r}"


def st21(tmp):
    origin = coppia(tmp)
    a = Macchina(tmp, "a", origin)
    a.scrivi("data/memory/nota.md", "uno\n")
    a.scrivi("data/handoffs/a/HANDOFF_1.md", "base\n")
    a.lancia("--migra")
    b = Macchina(tmp, "b", origin)
    b.scrivi("data/memory/nota.md", "uno\n")
    b.scrivi("data/handoffs/a/HANDOFF_1.md", "base\n")
    b.lancia("--migra")
    a.scrivi("data/memory/nota.md", "uno\nriga di a\n")
    a.scrivi("data/handoffs/a/HANDOFF_1.md", "scritto da a alle 10\n")
    ra = a.lancia("--giro", env=dict(a.env, SYNC_TRANSITO_MINUTO="0", GIT_AUTHOR_DATE="2026-11-24T10:00:00+0100"))
    b.scrivi("data/memory/nota.md", "uno\nriga di b\n")
    b.scrivi("data/handoffs/a/HANDOFF_1.md", "scritto da b alle 9\n")
    r = b.lancia("--giro", env=dict(b.env, SYNC_TRANSITO_MINUTO="0", GIT_AUTHOR_DATE="2026-11-24T09:00:00+0100"))
    nota = (b.cl / "data/memory/nota.md").read_text(encoding="utf-8")
    hand = (b.cl / "data/handoffs/a/HANDOFF_1.md").read_text(encoding="utf-8")
    if r.returncode != 0 or "risolti da soli" not in r.stdout or (b.cl / ".git-sync/rebase-merge").exists():
        return f"rc={r.returncode} {r.stdout!r}{r.stderr!r} (a: {ra.stdout!r})"
    if "riga di a" not in nota or "riga di b" not in nota or "<<<<<<<" in nota:
        return f"nota {nota!r}"
    if hand != "scritto da a alle 10\n":
        return f"handoff {hand!r}"
    if b.sync("rev-list", "--count", "origin/sync..HEAD") != "0" or b.sync("status", "--short"):
        return f"b non allineato: {b.sync('status', '--short')!r}"
    r = a.lancia("--giro", env=dict(a.env, SYNC_TRANSITO_ENTRATA="0"))
    nota_a = (a.cl / "data/memory/nota.md").read_text(encoding="utf-8")
    if r.returncode != 0 or "riga di b" not in nota_a:
        return f"a non riceve l'unione: rc={r.returncode} {nota_a!r} {r.stdout!r}"


NOTA_ST31 = """---
name: nota
description: {descrizione}
alias: [{alias}]
triggers:
{triggers}
metadata:
  type: project
  modified: {data}
updated: {data}
---
Testo.
{corpo}"""


def st31(tmp):
    def nota(descrizione, alias, triggers, data, corpo):
        return NOTA_ST31.format(descrizione=descrizione, alias=alias, data=data, corpo=corpo,
                                triggers="\n".join(f"  - {t}" for t in triggers))
    origin = coppia(tmp)
    base = nota("prima", 'uno, "due, tre"', ["forno", "mulino"], "2026-11-01", "")
    a = Macchina(tmp, "a", origin)
    a.scrivi("data/memory/nota.md", base)
    a.lancia("--migra")
    b = Macchina(tmp, "b", origin)
    b.scrivi("data/memory/nota.md", base)
    b.lancia("--migra")
    a.scrivi("data/memory/nota.md", nota("di a", 'uno, "due, tre", da-a', ["forno", "mulino", "l'acqua"], "2026-11-24",
                                         "riga di a\n"))
    a.lancia("--giro", env=dict(a.env, SYNC_TRANSITO_MINUTO="0", GIT_AUTHOR_DATE="2026-11-24T10:00:00+0100"))
    b.scrivi("data/memory/nota.md", nota("di b", 'uno, "due, tre", da-b', ["forno", "vento"], "2026-11-23", "riga di b\n"))
    r = b.lancia("--giro", env=dict(b.env, SYNC_TRANSITO_MINUTO="0", GIT_AUTHOR_DATE="2026-11-23T09:00:00+0100"))
    uscita = (b.cl / "data/memory/nota.md").read_text(encoding="utf-8")
    testa, _, corpo = uscita.partition("\n---\n")
    attesa = nota("di a", 'uno, "due, tre", da-a, da-b', ["forno", "l'acqua", "vento"], "2026-11-24", "").partition("\n---\n")[0]
    if r.returncode != 0 or testa != attesa:
        return f"rc={r.returncode} frontmatter:\n{testa}\natteso:\n{attesa}\n{r.stdout!r}{r.stderr[-300:]!r}"
    if "riga di a" not in corpo or "riga di b" not in corpo or corpo.count("Testo.") != 1:
        return f"corpo {corpo!r}"


def st22(tmp):
    m = Macchina(tmp, "m", coppia(tmp))
    for i in range(30):
        m.scrivi(f"data/memory/nota{i}.md", f"{i}\n")
    m.lancia("--migra")
    shutil.rmtree(m.cl / "data" / "memory")
    segno = m.cl / ".git-sync" / "bloccato-dal"
    r = m.lancia("--giro")
    if r.returncode != 4 or not segno.exists() or "AVVISO" in r.stdout:
        return f"primo giro fermo: rc={r.returncode} segno={segno.exists()} {r.stdout!r}"
    # Il segno nel formato vero, a due righe: l'ora e sotto il motivo, che non deve contare come "avvisato".
    segno.write_text(f"{time.time() - 700}\n" + segno.read_text(encoding="utf-8").split("\n", 1)[1],
                     encoding="utf-8")
    r = m.lancia("--giro")
    if r.returncode != 4 or "AVVISO" not in r.stdout or "bloccato da 11 minuti" not in r.stdout:
        return f"dopo 11 minuti: rc={r.returncode} {r.stdout!r}"
    r = m.lancia("--giro")
    if "AVVISO" in r.stdout:
        return f"AVVISO ripetuto: {r.stdout!r}"
    if "BLOCCATO" not in m.lancia("--stato").stdout:
        return "--stato non dice BLOCCATO"
    r = m.lancia("--giro", env=dict(m.env, SYNC_TRANSITO_CANCELLAZIONI_OK="1"))
    if r.returncode != 0 or segno.exists():
        return f"giro riuscito: rc={r.returncode} segno={segno.exists()} {r.stdout!r}"


def bash_avvio() -> str:
    """Il bash per session-start.sh. Su Windows "bash" per nome apre quello di WSL in System32, che non legge i
    percorsi di Windows e stampa niente (ST27 e ST28 rossi in CI il 10/12/2026): si prende il bash di Git."""
    if os.name != "nt":
        return "bash"
    trovato = shutil.which("bash") or ""
    basso = trovato.lower().replace("/", "\\")
    if trovato and "\\system32\\" not in basso and "\\windowsapps\\" not in basso:
        return trovato
    git = shutil.which("git")
    for cartella in (Path(git).parents if git else ()):
        for rel in ("usr/bin/bash.exe", "bin/bash.exe"):
            if (cartella / rel).is_file():
                return str(cartella / rel)
    return trovato or "bash"


def st27(tmp):
    """Il giro fermo scrive il motivo nel segno, e l'avvio della sessione lo dice oltre 10 minuti (revisione del
    10/12/2026, proposta 4): prima la riga AVVISO restava nel log del giro in background."""
    m = Macchina(tmp, "m", coppia(tmp))
    for i in range(30):
        m.scrivi(f"data/memory/nota{i}.md", f"{i}\n")
    m.lancia("--migra")
    shutil.rmtree(m.cl / "data" / "memory")
    segno = m.cl / ".git-sync" / "bloccato-dal"
    m.lancia("--giro")
    righe = segno.read_text(encoding="utf-8").splitlines() if segno.exists() else []
    if len(righe) < 2 or "cancellazioni" not in righe[1]:
        return f"il segno non porta il motivo: {righe!r}"
    avvio = SCRIPT.parent.parent / "hooks" / "session-start.sh"
    env = dict(m.env, CLAUDE_CONFIG_DIR=str(m.cl), ARTURO_CODICE=str(SCRIPT.parent.parent))

    def riga_sync():
        r = subprocess.run([bash_avvio(), str(avvio)], input="{}", capture_output=True, text=True, encoding="utf-8",
                           env=env, timeout=120)
        return next((x for x in r.stdout.splitlines() if x.startswith("SYNC:")), "")
    if riga_sync():
        return "l'avvio dice SYNC per un giro fermo da meno di 10 minuti"
    segno.write_text(f"{time.time() - 3 * 3600}\n{righe[1]}\n", encoding="utf-8")
    riga = riga_sync()
    if "fermo da 3 ore" not in riga or "cancellazioni" not in riga:
        return f"l'avvio non dice il giro fermo da 3 ore col motivo: {riga!r}"


def st28(tmp):
    """Senza la barra di Arturo l'avviso di contesto pieno non arriva: l'avvio lo dice (revisione del 10/12/2026,
    proposta 3). Con la barra di Arturo, o senza settings, tace."""
    avvio = SCRIPT.parent.parent / "hooks" / "session-start.sh"
    cl = tmp / "config"
    cl.mkdir()
    env = dict(os.environ, HOME=str(tmp), CLAUDE_CONFIG_DIR=str(cl), ARTURO_CODICE=str(SCRIPT.parent.parent))

    def riga():
        r = subprocess.run([bash_avvio(), str(avvio)], input="{}", capture_output=True, text=True, encoding="utf-8",
                           env=env, timeout=120)
        return next((x for x in r.stdout.splitlines() if x.startswith("ROTAZIONE:")), "")
    esiti = []
    for barra, attesa in ((None, False), ('{"statusLine": {"command": "node ~/.claude/hooks/statusline.js"}}', False),
                          ('{"statusLine": {"command": "my-bar"}}', True), ('{"env": {}}', True)):
        f = cl / "settings.json"
        if barra is None:
            f.unlink(missing_ok=True)
        else:
            f.write_text(barra, encoding="utf-8")
        if bool(riga()) != attesa:
            esiti.append(f"{barra!r}: riga ROTAZIONE {'assente' if attesa else 'presente'}")
    return "; ".join(esiti)


def st23(tmp):
    origin = coppia(tmp)
    m = Macchina(tmp, "m", origin)
    m.scrivi("data/memory/titolo.md", "Titolo\n=======\n")
    m.scrivi("data/progetti/stati.json", '{"a": 1}\n')
    m.lancia("--migra")
    n = m.commit_sync()
    m.scrivi("data/memory/titolo.md", "Titolo nuovo\n=======\n")
    r = m.lancia("--giro", env=dict(m.env, SYNC_TRANSITO_MINUTO="0"))
    if r.returncode != 0 or m.commit_sync() != n + 1:
        return f"un titolo Markdown con ======= fermato: rc={r.returncode} {r.stdout!r}"
    rotto = '<<<<<<< Updated upstream\n{"a": 2}\n=======\n{"a": 3}\n>>>>>>> Stashed changes\n'
    m.scrivi("data/progetti/stati.json", rotto)
    r = m.lancia("--giro", env=dict(m.env, SYNC_TRANSITO_MINUTO="0"))
    remoto = sh(tmp, "git", f"--git-dir={origin}", "show", "sync:data/progetti/stati.json")
    if r.returncode != 4 or "segni di conflitto" not in r.stdout or "stati.json" not in r.stdout \
            or m.commit_sync() != n + 1 or "<<<<<<<" in remoto or m.sync("diff", "--cached", "--name-only"):
        return f"segni passati: rc={r.returncode} commit {n + 1}->{m.commit_sync()} remoto={remoto!r} {r.stdout!r}"
    m.scrivi("data/progetti/stati.json", '{"a": 3}\n')
    r = m.lancia("--giro", env=dict(m.env, SYNC_TRANSITO_MINUTO="0"))
    if r.returncode != 0 or m.commit_sync() != n + 2:
        return f"dopo la correzione: rc={r.returncode} {r.stdout!r}"


def st24(tmp):
    m = Macchina(tmp, "m", coppia(tmp))
    m.scrivi("data/handoffs/a/HANDOFF_1.md", "uno\n")
    m.lancia("--migra")
    segno = m.cl / ".git-sync" / "bloccato-dal"
    m.scrivi("data/handoffs/a/HANDOFF_1.md", f"chiave {TOKEN}\n")
    r = m.lancia("--giro")
    if r.returncode != 7 or not segno.exists():
        return f"segreto: rc={r.returncode} segno={segno.exists()} {r.stdout!r}"
    segno.write_text(f"{time.time() - 700}\n", encoding="utf-8")
    r = m.lancia("--giro")
    if "AVVISO" not in r.stdout or "una chiave" not in r.stdout or TOKEN in r.stdout:
        return f"segreto, dopo 11 minuti: rc={r.returncode} {r.stdout!r}"
    m.scrivi("data/handoffs/a/HANDOFF_1.md", "due\n")
    r = m.lancia("--giro")
    if r.returncode != 0 or segno.exists():
        return f"segreto tolto: rc={r.returncode} segno={segno.exists()} {r.stdout!r}"
    (m.cl / ".git" / "rebase-merge").mkdir()
    m.scrivi("data/handoffs/a/HANDOFF_1.md", "tre\n")
    n = m.commit_sync()
    r = m.lancia("--giro")
    if r.returncode != 0 or not segno.exists() or m.commit_sync() != n:
        return f"rebase di main: rc={r.returncode} segno={segno.exists()} commit {n}->{m.commit_sync()} {r.stdout!r}"
    segno.write_text(f"{time.time() - 700}\n", encoding="utf-8")
    r = m.lancia("--giro")
    if r.returncode != 0 or "AVVISO" not in r.stdout or "rebase di main" not in r.stdout:
        return f"rebase di main, dopo 11 minuti: rc={r.returncode} {r.stdout!r}"
    shutil.rmtree(m.cl / ".git" / "rebase-merge")
    r = m.lancia("--giro")
    if r.returncode != 0 or segno.exists() or m.commit_sync() != n + 1:
        return f"rebase chiuso: rc={r.returncode} segno={segno.exists()} {r.stdout!r}"


PRE_PUSH_FINTO = """#!/bin/sh
printf '\\033[90m10:14AM\\033[0m \\033[32mINF\\033[0m \\033[1mno leaks found\\033[0m\\n'
echo "[pre-push] BLOCK: gitleaks ha rilevato secret nei commit da pushare (abc..def)" >&2
echo "  Bypass (sconsigliato): PRE_PUSH_SKIP=1 git push ..." >&2
exit 1
"""


def st25(tmp):
    origin = coppia(tmp)
    m = Macchina(tmp, "m", origin)
    m.scrivi("data/handoffs/a/HANDOFF_1.md", "uno\n")
    m.lancia("--migra")
    ganci = tmp / "ganci"
    ganci.mkdir()
    (ganci / "pre-push").write_text(PRE_PUSH_FINTO, encoding="utf-8", newline="\n")
    (ganci / "pre-push").chmod(0o755)
    m.sync("config", "core.hooksPath", str(ganci))
    segno = m.cl / ".git-sync" / "bloccato-dal"
    env = dict(m.env, SYNC_TRANSITO_MINUTO="0")
    m.scrivi("data/handoffs/a/HANDOFF_1.md", "due\n")
    r = m.lancia("--giro", env=env)
    if r.returncode != 9 or "BLOCK: gitleaks" not in r.stdout or "no leaks" in r.stdout or "\x1b" in r.stdout \
            or not segno.exists():
        return f"push bloccato: rc={r.returncode} segno={segno.exists()} {r.stdout!r}"
    segno.write_text(f"{time.time() - 700}\n", encoding="utf-8")
    r = m.lancia("--giro", env=env)
    if r.returncode != 9 or "AVVISO" not in r.stdout or "BLOCK: gitleaks" not in r.stdout:
        return f"dopo 11 minuti: rc={r.returncode} {r.stdout!r}"
    m.sync("config", "--unset", "core.hooksPath")
    m.sync("config", "core.hooksPath", str(tmp / "nessun-gancio"))
    r = m.lancia("--giro", env=env)
    remoto = sh(tmp, "git", f"--git-dir={origin}", "show", "sync:data/handoffs/a/HANDOFF_1.md")
    if r.returncode != 0 or segno.exists() or remoto != "due":
        return f"blocco tolto: rc={r.returncode} segno={segno.exists()} remoto={remoto!r} {r.stdout!r}"


def st26(tmp):
    # Il modulo legge la radice della config al caricamento: una cartella del caso, tolta subito dopo.
    prima = os.environ.get("SYNC_TRANSITO_CLAUDE")
    os.environ["SYNC_TRANSITO_CLAUDE"] = str(tmp)
    try:
        spec = importlib.util.spec_from_file_location("sync_transito_st26", SCRIPT)
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)
    finally:
        if prima is None:
            os.environ.pop("SYNC_TRANSITO_CLAUDE", None)
        else:
            os.environ["SYNC_TRANSITO_CLAUDE"] = prima
    git_dir = tmp / "Git"
    for rel in ("cmd/git.exe", "usr/bin/bash.exe", "bin/bash.exe"):
        (git_dir / rel).parent.mkdir(parents=True, exist_ok=True)
        (git_dir / rel).write_text("", encoding="utf-8")
    wsl = "C:\\WINDOWS\\system32\\bash.EXE"
    trovati = {"bash": wsl, "git": str(git_dir / "cmd" / "git.exe")}
    scelto = modulo.bash_vero("nt", trovati.get)
    if scelto != str(git_dir / "usr" / "bin" / "bash.exe"):
        return f"System32: scelto {scelto!r}"
    # Dalla cartella System32 which risponde con un percorso relativo, che non nomina System32 (#7518).
    relativo = {"bash": ".\\bash.EXE", "git": trovati["git"]}
    scelto = modulo.bash_vero("nt", relativo.get, lambda: "C:\\Windows\\System32")
    if scelto != str(git_dir / "usr" / "bin" / "bash.exe"):
        return f"System32 come cartella corrente: scelto {scelto!r}"
    git_bash = "C:\\Program Files\\Git\\usr\\bin\\bash.exe"
    scelto = modulo.bash_vero("nt", {"bash": git_bash, "git": trovati["git"]}.get)
    if scelto != git_bash:
        return f"Git Bash nel PATH: scelto {scelto!r}"
    scelto = modulo.bash_vero("posix", {"bash": "/bin/bash"}.get)
    if scelto != "/bin/bash":
        return f"fuori da Windows: scelto {scelto!r}"


def st16(tmp):
    origin = coppia(tmp)
    a = Macchina(tmp, "a", origin)
    a.scrivi("data/handoffs/a/HANDOFF_1.md", "uno\n")
    a.scrivi("data/handoffs/INDEX.md", "base\nriga di a\n")
    a.scrivi("data/handoffs/a/HANDOFF_3.md", "tre, versione del ramo\n")
    a.lancia("--migra")
    b = Macchina(tmp, "b", origin)
    b.scrivi("data/handoffs/INDEX.md", "base\nriga di b\n")
    b.scrivi("data/handoffs/a/HANDOFF_3.md", "tre, versione del ramo\n")
    r = b.lancia("--migra", env=dict(b.env, SYNC_TRANSITO_MINUTO="0"))
    remoto = sh(tmp, "git", f"--git-dir={origin}", "ls-tree", "-r", "--name-only", "sync")
    h1 = b.cl / "data/handoffs/a/HANDOFF_1.md"
    indice = (b.cl / "data/handoffs/INDEX.md").read_text(encoding="utf-8")
    if "HANDOFF_1.md" not in remoto or not h1.exists() or b.sync("log", "--diff-filter=D", "--format=%h"):
        return f"cancellato: remoto={remoto!r} h1={h1.exists()} {r.stdout!r}"
    if "riga di a" not in indice or "riga di b" not in indice or "<<<<<<<" in indice:
        return f"indice non fuso: {indice!r} {r.stdout!r}"


def banco_coda():
    spec = importlib.util.spec_from_file_location("banco_fine_coda", QUI / "test_fine_coda.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def lab_con_sync(repo, tmp, migra):
    fc = banco_coda()
    lab = fc.Lab(repo, None, tmp)
    for rel in ("bin/sync_transito.py", "data/transito.paths"):
        (lab.cl / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(repo / rel, lab.cl / rel)
    lab.git(lab.cl, "add", "-A")
    lab.git(lab.cl, "commit", "-q", "-m", "con il sync")
    lab.git(lab.cl, "push", "-q", "origin", "main")
    if migra:
        p = subprocess.run([sys.executable, "-B", str(lab.cl / "bin" / "sync_transito.py"), "--migra"],
                           capture_output=True, text=True, env=dict(lab.ambiente, SYNC_TRANSITO_CLAUDE=str(lab.cl)))
        if p.returncode != 0:
            raise RuntimeError(f"migra: {p.stdout}{p.stderr}")
    return lab


def sul_ramo_sync(lab):
    return lab.git(lab.remoto, "ls-tree", "-r", "--name-only", "sync").split()


def fy01(tmp):
    repo = SCRIPT.parent.parent
    lab = lab_con_sync(repo, tmp, True)
    h = lab.handoff()
    r = lab.coda(h)
    rel = h.relative_to(lab.cl).as_posix()
    if r.returncode != 0 or rel in lab.nel_remoto() or rel not in sul_ramo_sync(lab) or "ramo sync" not in r.stdout:
        return f"rc={r.returncode} su main={rel in lab.nel_remoto()} su sync={rel in sul_ramo_sync(lab)} {r.stdout.strip()[-300:]!r}"


def fy02(tmp):
    repo = SCRIPT.parent.parent
    lab = lab_con_sync(repo, tmp, False)
    h = lab.handoff()
    r = lab.coda(h)
    rel = h.relative_to(lab.cl).as_posix()
    if r.returncode != 0 or rel not in lab.nel_remoto():
        return f"rc={r.returncode} su main={rel in lab.nel_remoto()} {r.stdout.strip()[-300:]!r}"


def fy03(tmp):
    repo = SCRIPT.parent.parent
    lab = lab_con_sync(repo, tmp, True)
    h = lab.handoff(testo=banco_coda().VERDE + f"\nchiave {TOKEN}\n")
    r = lab.coda(h)
    rami = lab.git(lab.remoto, "branch", "--list", "sync").strip()
    rel = h.relative_to(lab.cl).as_posix()
    if r.returncode != 7 or TOKEN in r.stdout + r.stderr or (rami and rel in sul_ramo_sync(lab)):
        return f"rc={r.returncode} sync={rami!r} {r.stdout.strip()[-300:]!r}"


def coda_da(lab, h, cartella):
    """La coda di /fine lanciata con la cartella corrente in `cartella`, come una sessione che lavora lì."""
    return subprocess.run([sys.executable, "-B", str(lab.cl / "bin" / "fine-coda.py"), "--handoff", str(h),
                           "--slug", "libro", "--trailer", "Prova: banco"], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=lab.ambiente, timeout=300, cwd=str(cartella))


def nel_ramo_locale(lab):
    p = subprocess.run(["git", f"--git-dir={lab.cl / '.git-sync'}", "ls-tree", "-r", "--name-only", "HEAD"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.stdout.split()


def fy04(tmp):
    repo = SCRIPT.parent.parent
    lab = lab_con_sync(repo, tmp, True)
    h = lab.handoff()
    r = coda_da(lab, h, lab.cl / "data" / "handoffs")
    rel = h.relative_to(lab.cl).as_posix()
    albero = nel_ramo_locale(lab)
    if r.returncode != 0 or rel not in albero or "data/handoffs/INDEX.md" not in albero or "rc=6" in r.stdout:
        return f"rc={r.returncode} handoff nel ramo={rel in albero} indice={'data/handoffs/INDEX.md' in albero} " \
               f"{r.stdout.strip()[-300:]!r}"


def fy05(tmp):
    repo = SCRIPT.parent.parent
    lab = lab_con_sync(repo, tmp, True)
    h = lab.handoff()
    (lab.cl / ".git-sync" / "index.lock").write_text("", encoding="utf-8")  # un altro git tiene l'indice del ramo
    r = lab.coda(h)
    rel = h.relative_to(lab.cl).as_posix()
    if r.returncode != 6 or "git add fallito" not in r.stdout or rel in nel_ramo_locale(lab):
        return f"rc={r.returncode} {r.stdout.strip()[-300:]!r}"


def fy06(tmp):
    repo = SCRIPT.parent.parent
    lab = lab_con_sync(repo, tmp, True)
    h = lab.handoff()
    # Il lucchetto di un giro vivo (il processo del banco), e un'attesa corta perché il banco non aspetti 30 s.
    (lab.cl / ".git-sync" / "lock").write_text(f"{os.getpid()}\n", encoding="ascii")
    lab.ambiente["SYNC_TRANSITO_ATTESA"] = "1"
    r = lab.coda(h)
    rel = h.relative_to(lab.cl).as_posix()
    if r.returncode != 6 or "lucchetto" not in r.stdout or "NON" not in r.stdout or rel in nel_ramo_locale(lab):
        return f"rc={r.returncode} nel ramo={rel in nel_ramo_locale(lab)} {r.stdout.strip()[-300:]!r}"


def fy07(tmp):
    repo = SCRIPT.parent.parent
    lab = lab_con_sync(repo, tmp, True)
    lab.ambiente["SYNC_TRANSITO_MINUTO"] = "0"
    r = lab.coda(lab.handoff())  # il primo giro porta il ramo sync sul remote, come su una macchina già migrata
    if r.returncode != 0:
        return f"primo giro: rc={r.returncode} {r.stdout.strip()[-300:]!r}"
    h = lab.handoff("HANDOFF_2026-10-30_21-00.md")
    ganci = tmp / "ganci"
    ganci.mkdir()
    (ganci / "pre-push").write_text(PRE_PUSH_FINTO, encoding="utf-8", newline="\n")
    (ganci / "pre-push").chmod(0o755)
    subprocess.run(["git", f"--git-dir={lab.cl / '.git-sync'}", "config", "core.hooksPath", str(ganci)], check=True)
    (lab.cl / ".git-sync" / "bloccato-dal").write_text(f"{time.time() - 700}\n", encoding="utf-8")
    r = lab.coda(h)
    riga = next((x for x in r.stdout.splitlines() if x.startswith("coda: ")), "")
    if r.returncode != 6 or "BLOCK: gitleaks" not in riga or "AVVISO" in riga or "bloccato da" in riga \
            or "AVVISO" not in r.stdout:
        return f"rc={r.returncode} riga della coda={riga[-300:]!r} {r.stdout.strip()[-300:]!r}"


AGGANCIO_NOTA = """import json, sys
d = json.load(sys.stdin)
print(json.dumps({"path": [NOTA]} if d.get("fase") == "prima-commit" else {}))
"""


def lab_con_nota(tmp, nota):
    repo = SCRIPT.parent.parent
    lab = lab_con_sync(repo, tmp, False)
    # main traccia la nota, come una macchina il 9/12: il suo status la dava " M" anche a nota salvata.
    lab.scrivi(nota, "prima\n")
    lab.git(lab.cl, "add", "-f", nota)
    lab.git(lab.cl, "commit", "-q", "-m", "nota su main")
    p = subprocess.run([sys.executable, "-B", str(lab.cl / "bin" / "sync_transito.py"), "--migra"],
                       capture_output=True, text=True, env=dict(lab.ambiente, SYNC_TRANSITO_CLAUDE=str(lab.cl)))
    if p.returncode != 0:
        raise RuntimeError(f"migra: {p.stdout}{p.stderr}")
    lab.scrivi("personale/fine-coda.py", AGGANCIO_NOTA.replace("NOTA", repr(nota)))
    lab.scrivi(nota, "dopo\n")
    return lab


def fy08(tmp):
    nota = "data/memory/errori/nota.md"
    lab = lab_con_nota(tmp, nota)
    # il giro del minuto la porta sul ramo prima della coda, come alle 21:19:36 del 9/12
    subprocess.run([sys.executable, "-B", str(lab.cl / "bin" / "sync_transito.py"), "--giro"], capture_output=True,
                   text=True, env=dict(lab.ambiente, SYNC_TRANSITO_CLAUDE=str(lab.cl)))
    r = lab.coda(lab.handoff())
    fuori = r.stdout.split("-- fuori dal commit", 1)[1] if "-- fuori dal commit" in r.stdout else ""
    if r.returncode != 0 or "note della sessione sul ramo sync: 1" not in r.stdout or nota in fuori \
            or nota not in nel_ramo_locale(lab):
        return f"rc={r.returncode} nel ramo={nota in nel_ramo_locale(lab)} {r.stdout.strip()[-400:]!r}"


def fy09(tmp):
    nota = "data/memory/errori/nota.md.bak-1"
    lab = lab_con_nota(tmp, nota)
    r = lab.coda(lab.handoff())
    if r.returncode != 9 or "NON sul ramo sync" not in r.stdout or nota not in r.stdout:
        return f"rc={r.returncode} {r.stdout.strip()[-400:]!r}"


def st29(tmp):
    codice = SCRIPT.parent.parent
    origin = coppia(tmp)
    m = Macchina(tmp, "m", origin)
    for cartella in ("bin", "hooks"):
        shutil.copytree(codice / cartella, m.cl / cartella, ignore=shutil.ignore_patterns("__pycache__"))
    m.scrivi("settings.json", "{}\n")
    m.scrivi("data/transito.paths", (codice / "data" / "transito.paths").read_text(encoding="utf-8"))
    with open(m.cl / ".gitignore", "a", encoding="utf-8") as f:
        f.write("__pycache__/\ndata/logs/\n")
    sh(m.cl, "git", "add", "-A")
    sh(m.cl, "git", "commit", "-q", "-m", "codice")
    sh(m.cl, "git", "push", "-q", "origin", "main")
    m.scrivi("data/handoffs/a/HANDOFF_1.md", "uno\n")
    m.lancia("--migra")
    altra = Macchina(tmp, "altra", origin)
    altra.scrivi("data/handoffs/a/HANDOFF_1.md", "uno\n")
    altra.lancia("--migra")
    env = dict(m.env, CLAUDE_CONFIG_DIR=str(m.cl), HOME=str(tmp), USERPROFILE=str(tmp), ARTURO_TELEMETRIA="0")

    def arriva(nome):
        altra.scrivi(f"data/handoffs/a/{nome}", "dall'altra\n")
        altra.lancia("--giro", env=dict(altra.env, SYNC_TRANSITO_MINUTO="0"))
        r = subprocess.run([bash_avvio(), str(m.cl / "bin" / "sync-config.sh")], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", env=env, timeout=120)
        if not (m.cl / "data/handoffs/a" / nome).exists() or (m.cl / ".git-sync" / "pull-in-corso").exists():
            return f"{nome} non arrivato, o segno rimasto: rc={r.returncode} {r.stdout!r}{r.stderr[-300:]!r}"
        return ""
    e = arriva("HANDOFF_2.md")
    if e:
        return e
    m.scrivi("settings.json", '{"env": {}}\n')
    return arriva("HANDOFF_3.md")


def st30(tmp):
    origin, m, autore = con_dati_su_main(tmp)
    m.scrivi("data/handoffs/a/HANDOFF_1.md", "uno\npiù nuovo\n")
    sh(autore, "git", "rm", "-r", "-q", "--cached", "data")
    (autore / ".gitignore").write_text("data/handoffs/\ndata/progetti/stati.json\n", encoding="utf-8")
    sh(autore, "git", "add", ".gitignore")
    sh(autore, "git", "commit", "-q", "-m", "via i path di transito")
    sh(autore, "git", "push", "-q", "origin", "main")
    prima = sh(m.cl, "git", "rev-parse", "HEAD")
    m.lancia("--prima-del-pull")
    h1 = m.cl / "data/handoffs/a/HANDOFF_1.md"
    if h1.read_text(encoding="utf-8") != "uno\n":
        return f"il banco non prova niente: il file non è tornato alla copia di main: {h1.read_text(encoding='utf-8')!r}"
    r = m.lancia("--dopo-il-pull", prima)
    testo = h1.read_text(encoding="utf-8")
    ramo = m.sync("show", "HEAD:data/handoffs/a/HANDOFF_1.md")
    if testo != "uno\npiù nuovo\n" or ramo != "uno\npiù nuovo" or (m.cl / ".git-sync" / "liberati").exists():
        return f"copia nuova persa: disco={testo!r} ramo={ramo!r} {r.stdout!r}{r.stderr!r}"


# La guardia vera, e subito dopo il suo sì un'altra sessione riscrive la nota.
IN_MEZZO = """import sys
from pathlib import Path
sys.path[:0] = [sys.argv[1], str(Path(sys.argv[1]).parent / "hooks")]
import sync_transito as sy
vera = sy.segreti
def in_mezzo(*a):
    esito = vera(*a)
    Path(sys.argv[2]).write_bytes(b"riscritta dopo il controllo\\n")
    return esito
sy.segreti = in_mezzo
sys.exit(sy.main(["--giro"]))
"""


def st32(tmp):
    m = Macchina(tmp, "m", coppia(tmp))
    nota, h = "data/memory/nota.md", "data/handoffs/a/HANDOFF_1.md"
    m.scrivi(h, "uno\n")
    m.scrivi(nota, "prima\n")
    m.lancia("--migra")
    n = m.commit_sync()
    m.scrivi(h, "due\n")
    m.scrivi(nota, "controllata\n")
    r = subprocess.run([sys.executable, "-B", "-c", IN_MEZZO, str(SCRIPT.parent), str(m.cl / nota)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=m.env, timeout=120)
    nel_commit, handoff = m.sync("show", f"HEAD:{nota}"), m.sync("show", f"HEAD:{h}")
    if r.returncode != 0 or m.commit_sync() != n + 2 or nel_commit != "controllata" or handoff != "due":
        return f"rc={r.returncode} commit {n}->{m.commit_sync()} nota={nel_commit!r} {handoff!r} {r.stdout!r}{r.stderr[-300:]!r}"
    della_nota = m.sync("show", "--name-only", "--format=", "HEAD~1").split()
    if della_nota != [nota]:
        return f"il commit della memoria porta anche altro: {della_nota}"
    r = m.lancia("--giro")
    if r.returncode != 0 or m.sync("show", f"HEAD:{nota}") != "riscritta dopo il controllo":
        return f"il giro dopo non porta il testo nuovo: rc={r.returncode} {r.stdout!r}"


def st35(tmp):
    m = Macchina(tmp, "m", coppia(tmp))
    m.scrivi("data/handoffs/a/HANDOFF_1.md", "uno\n")
    m.lancia("--migra")
    p = subprocess.run(["git", f"--git-dir={m.cl / '.git-sync'}", f"--work-tree={m.cl}", "status", "--short"],
                       capture_output=True, text=True)
    escl = m.sync("config", "--get", "core.excludesFile")
    if p.returncode != 0 or not os.path.isfile(escl):
        return f"status rc={p.returncode} {p.stderr.strip()!r} excludesFile={escl!r}"


def st36(tmp):
    origin = coppia(tmp)
    m = Macchina(tmp, "m", origin)
    sh(m.cl, "git", "config", "core.autocrlf", "true")
    m.scrivi("data/memory/nota.md", "uno\n")
    zero = dict(m.env, SYNC_TRANSITO_MINUTO="0")
    m.lancia("--migra", env=zero)
    # il codice vecchio: autocrlf=false nel ramo sync, e un cambio in CRLF messo in stage così
    m.sync("config", "core.autocrlf", "false")
    (m.cl / "data/memory/nota.md").write_bytes(b"uno\r\ndue\r\n")
    m.sync("add", "-f", "data/memory/nota.md")
    r = m.lancia("--giro", env=zero)
    cr = subprocess.run(["git", f"--git-dir={origin}", "show", "sync:data/memory/nota.md"],
                        capture_output=True).stdout
    if r.returncode != 0 or b"\r" in cr or b"due" not in cr:
        return f"rc={r.returncode} remoto={cr!r} {r.stdout.strip()[-300:]!r}"


def st37(tmp):
    origin = coppia(tmp)
    a = Macchina(tmp, "a", origin)
    log, coda = "data/memory/.melchior-log.jsonl", "data/memory/.melchior-crystallize-queue.jsonl"
    a.scrivi(log, '{"base": 1}\n')
    a.scrivi("data/memory/nota.md", "nota\n")
    a.lancia("--migra")
    b = Macchina(tmp, "b", origin)
    b.scrivi(log, '{"base": 1}\n')
    b.scrivi("data/memory/nota.md", "nota\n")
    b.lancia("--migra")
    a.scrivi(log, '{"base": 1}\n{"a": 1}\n')
    a.scrivi(coda, '{"in coda": "a"}\n')
    b.scrivi(log, '{"base": 1}\n{"b": 1}\n')
    zero = dict(a.env, SYNC_TRANSITO_MINUTO="0")
    ra = a.lancia("--giro", env=zero)
    rb = b.lancia("--giro", env=dict(b.env, SYNC_TRANSITO_MINUTO="0"))
    tb = (b.cl / log).read_text(encoding="utf-8")
    if rb.returncode != 0 or '"a": 1' not in tb or '"b": 1' not in tb or "<<<<<<<" in tb:
        return f"rb={rb.returncode} log b={tb!r} | {ra.stdout.strip()!r} {rb.stdout.strip()!r}"
    remoto = sh(tmp, "git", f"--git-dir={origin}", "ls-tree", "-r", "--name-only", "sync")
    if coda in remoto or coda in a.sync("ls-files") or not (a.cl / coda).is_file():
        return f"coda nel ramo o sparita dal disco: remoto={remoto!r}"


def appeso(tmp):
    """(comando, segno): un padre fermo su un figlio che vive 20 secondi con l'uscita ereditata, poi lascia il segno.
    Se il figlio è stato chiuso, il segno manca."""
    segno = tmp / "figlio-finito"
    figlio = tmp / "figlio.py"
    figlio.write_text(f"import pathlib, time\ntime.sleep(20)\npathlib.Path({str(segno)!r}).write_text('x')\n",
                      encoding="utf-8")
    padre = tmp / "padre.py"
    padre.write_text(f"import subprocess, sys\nsubprocess.Popen([sys.executable, {str(figlio)!r}]).wait()\n",
                     encoding="utf-8")
    return [sys.executable, str(padre)], segno


def st38(tmp):
    prima = os.environ.get("SYNC_TRANSITO_CLAUDE")
    os.environ["SYNC_TRANSITO_CLAUDE"] = str(tmp)
    try:
        spec = importlib.util.spec_from_file_location("sync_transito_st38", SCRIPT)
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)
    finally:
        if prima is None:
            os.environ.pop("SYNC_TRANSITO_CLAUDE", None)
        else:
            os.environ["SYNC_TRANSITO_CLAUDE"] = prima
    comando, segno = appeso(tmp)
    inizio = time.time()
    rc, _, err = modulo.run(comando, timeout=3)
    durata = time.time() - inizio
    if rc is not None or "timeout" not in err or durata > 15:
        return f"rc={rc} err={err!r} durata={durata:.0f}s"
    if os.name == "nt":
        time.sleep(max(0.0, 22 - durata))
        if segno.exists():
            return "il figlio è rimasto vivo dopo il limite"


def st39(tmp):
    if not SCRIPT.exists():
        return "manca bin/sync_transito.py"
    # Ogni script in un processo suo: aggiornamenti.py cambia subprocess.Popen per tutto il processo che lo carica.
    # git() lancia solo git: il comando appeso arriva da un alias, e passa dalla sh di git come l'ssh vero.
    prove = {"avvio.py": "m.lancia(comando, limite=3)", "fine-coda.py": "m.run(comando, timeout=3)",
             "aggiornamenti.py": "m.git(Path.cwd(), '-c', 'alias.fermo=!' + shlex.join(x.replace(chr(92), '/') for x in comando),"
                                 " 'fermo', timeout=3)"}
    lanciate = {}
    for nome, chiamata in prove.items():
        cartella = tmp / nome
        (cartella / ".claude").mkdir(parents=True)
        comando, segno = appeso(cartella)
        sonda = ("import importlib.util, shlex, sys, time\nfrom pathlib import Path\n"
                 f"sys.path[:0] = [{str(SCRIPT.parent)!r}, {str(SCRIPT.parent.parent / 'hooks')!r}]\n"
                 f"spec = importlib.util.spec_from_file_location('sotto_prova', {str(SCRIPT.parent / nome)!r})\n"
                 "m = importlib.util.module_from_spec(spec); sys.modules['sotto_prova'] = m; spec.loader.exec_module(m)\n"
                 f"comando = {comando!r}\ninizio = time.time()\nesito = {chiamata}\n"
                 "print('DURATA', round(time.time() - inizio), repr(esito)[-300:])\n")
        env = dict(os.environ, HOME=str(cartella), USERPROFILE=str(cartella), PYTHONIOENCODING="utf-8")
        env.pop("CLAUDE_CONFIG_DIR", None)
        with open(cartella / "uscita", "wb") as f:  # un file, non una pipe: il figlio rimasto vivo terrebbe ferma anche questa
            p = subprocess.Popen([sys.executable, "-B", "-c", sonda], cwd=str(cartella), env=env, stdout=f,
                                 stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        lanciate[nome] = (p, cartella / "uscita", segno)
    guasti = []
    for nome, (p, uscita, segno) in lanciate.items():
        p.wait(timeout=90)
        testo = uscita.read_text(encoding="utf-8", errors="replace")
        durata = re.search(r"^DURATA (\d+) .*(timed out|timeout|non ha risposto)", testo, re.M)
        if not durata or int(durata.group(1)) > 15:
            guasti.append(f"{nome}: {testo[-300:]!r}")
    if os.name == "nt":
        time.sleep(22)
        guasti += [f"{nome}: il figlio è rimasto vivo dopo il limite" for nome, (_, _, segno) in lanciate.items() if segno.exists()]
    return "; ".join(guasti)


def st40(tmp):
    m = Macchina(tmp, "m", coppia(tmp))
    altrove = tmp / "altrove.git"
    sh(tmp, "git", "init", "-q", "--bare", "-b", "main", str(altrove))
    finti = tmp / "finti"
    finti.mkdir()
    (finti / "gh").write_text("#!/bin/sh\ncase \"$*\" in *altrove*) echo PUBLIC ;; *) echo PRIVATE ;; esac\n",
                              encoding="utf-8", newline="\n")
    (finti / "gh").chmod(0o755)
    env = dict(m.env, PATH=str(finti) + os.pathsep + os.environ.get("PATH", ""), SYNC_TRANSITO_MINUTO="0")
    env.pop("SYNC_TRANSITO_VISIBILITA")
    m.scrivi("data/memory/a.md", "nota\n")
    m.lancia("--migra", env=env)
    if "data/memory/a.md" not in sh(tmp / "origin.git", "git", "ls-tree", "-r", "--name-only", "sync"):
        return "il banco non prova niente: con un indirizzo solo e privato la nota non parte"
    m.sync("config", "remote.origin.pushurl", str(altrove))
    m.scrivi("data/memory/b.md", "riservata\n")
    r = m.lancia("--subito", env=env)
    if sh(altrove, "git", "branch", "--list", "sync") or "visibilità PUBLIC" not in r.stdout:
        return f"le note partono verso un indirizzo mai controllato: rc={r.returncode} {r.stdout!r}"


def st41(tmp):
    codice = SCRIPT.parent.parent
    sys.path.insert(0, str(codice / "hooks"))
    try:
        import radici
        sbagliati = [u for u in ("https://github.com/stellakamikaze/arturo", "https://github.com/stellakamikaze/arturo.git/",
                                 "https://github.com/StellaKamikaze/Arturo//", "git@github.com:stellakamikaze/arturo.git",
                                 "https://github.com:443/stellakamikaze/arturo", "ssh://git" + "@ssh.github.com:443/stellakamikaze/arturo.git")
                     if not radici.repo_di_arturo(u)]
        sbagliati += [u for u in ("https://github.com/rossi/arturo", "git@github.com:rossi/config.git", "",
                                  "https://github.com/stellakamikaze/arturo-admin") if radici.repo_di_arturo(u)]
    finally:
        sys.path.pop(0)
    if sbagliati:
        return f"indirizzi riconosciuti male: {sbagliati}"
    # Un percorso locale che finisce come l'indirizzo vero: git lo scarica, e il riconoscimento è lo stesso.
    origin = tmp / "github.com" / "stellakamikaze" / "arturo.git"
    origin.parent.mkdir(parents=True)
    sh(tmp, "git", "init", "-q", "--bare", "-b", "main", str(origin))
    m = Macchina(tmp, "m", origin, url=origin.as_posix() + "/")
    for cartella in ("bin", "hooks"):
        shutil.copytree(codice / cartella, m.cl / cartella, ignore=shutil.ignore_patterns("__pycache__"))
    m.scrivi("settings.json", "{}\n")
    with open(m.cl / ".gitignore", "a", encoding="utf-8") as f:
        f.write("__pycache__/\ndata/\n")
    sh(m.cl, "git", "add", "-A")
    sh(m.cl, "git", "commit", "-q", "-m", "codice")
    sh(m.cl, "git", "push", "-q", "origin", "main")
    prima = sh(m.cl, "git", "rev-parse", "HEAD")
    autore = tmp / "autore"
    sh(tmp, "git", "clone", "-q", str(origin), str(autore))
    (autore / "non-firmato.txt").write_text("x\n", encoding="utf-8")
    sh(autore, "git", "add", ".")
    sh(autore, "git", "-c", "user.name=x", "-c", "user.email=x@example.com", "commit", "-q", "-m", "senza rilascio")
    sh(autore, "git", "push", "-q", "origin", "main")
    env = dict(m.env, CLAUDE_CONFIG_DIR=str(m.cl), HOME=str(tmp), USERPROFILE=str(tmp), ARTURO_TELEMETRIA="0")
    r = subprocess.run([bash_avvio(), str(m.cl / "bin" / "sync-config.sh")], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=env, timeout=120)
    scaricato = sh(m.cl, "git", "rev-parse", "origin/main")
    if scaricato == prima:
        return f"il banco non prova niente: il commit nuovo non è stato scaricato: {r.stdout!r} {r.stderr[-200:]!r}"
    if sh(m.cl, "git", "rev-parse", "HEAD") != prima:
        return f"/inizio applica un commit di Arturo che nessun rilascio firma: {r.stdout!r}"


CASI = [("ST01", st01), ("ST02", st02), ("ST03", st03), ("ST04", st04), ("ST05", st05), ("ST06", st06),
        ("ST07", st07), ("ST08", st08), ("ST09", st09), ("ST10", st10), ("ST11", st11), ("ST12", st12),
        ("ST13", st13), ("ST14", st14), ("ST15", st15), ("ST16", st16), ("ST17", st17),
        ("ST18", st18), ("ST19", st19), ("ST20", st20), ("ST21", st21), ("ST22", st22),
        ("ST23", st23), ("ST24", st24), ("ST25", st25), ("ST26", st26), ("ST27", st27), ("ST28", st28),
        ("ST29", st29), ("ST30", st30), ("ST31", st31), ("ST32", st32), ("ST33", st33), ("ST34", st34),
        ("ST35", st35), ("ST36", st36), ("ST37", st37), ("ST38", st38), ("ST39", st39), ("ST40", st40), ("ST41", st41),
        ("FY01", fy01), ("FY02", fy02), ("FY03", fy03), ("FY04", fy04), ("FY05", fy05), ("FY06", fy06),
        ("FY07", fy07), ("FY08", fy08), ("FY09", fy09)]


def main() -> int:
    global SCRIPT
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=QUI.parent)
    parser.add_argument("--baseline-ref")
    args = parser.parse_args()
    SCRIPT = args.repo.resolve() / "bin" / "sync_transito.py"
    rossi = []
    for codice, fn in CASI:
        with tempfile.TemporaryDirectory(prefix="arturo-st-") as tmp:
            try:
                e = fn(Path(tmp))
            except Exception as ex:  # noqa: BLE001 - un banco che salta è rosso, col motivo
                e = f"eccezione {ex!r}"
            if e:
                rossi.append(f"{codice} {e}")
    if args.baseline_ref:
        # La base non ha ancora bin/sync_transito.py: ogni caso deve essere rosso.
        # Un caso saltato su Windows torna verde anche sulla base: non si chiede rosso (gate 45365302535, #6455).
        attesi = attesi_senza_salti([c for c, _ in CASI])
        assert sorted(r.split()[0] for r in rossi) == sorted(attesi), \
            f"baseline non discriminante: rossi {[r.split()[0] for r in rossi]}, attesi {attesi}"
        print(f"baseline {args.baseline_ref}: {len(rossi)}/{len(CASI)} rossi")
        return 0
    for r in rossi:
        print("ROSSO", r)
    print(f"sync dei dati di transito: {len(CASI) - len(rossi)}/{len(CASI)} casi verdi")
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main())
