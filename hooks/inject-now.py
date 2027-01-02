#!/usr/bin/env python3
"""UserPromptSubmit: l'ora in italiano e le righe di Arturo per il prompt (#6492, B4, 23/11/2026).

Porta in Python hooks/inject-now.sh, che avviava fino a 7 processi python3 a ogni messaggio: su Windows un
processo costa 0,1-0,9 s, e il 22/11 i 3 s del tetto bastavano a fermare l'hook 56 volte. In settings.json gira
dentro `hooks/hub.py prompt`; gli script che chiama (fine-gia-chiusa, correzioni, telemetria,
estensione-skill) girano nello stesso processo con nel_processo.lancia. inject-now.sh resta come guscio per
le config vecchie e per i banchi. stdout va nel contesto della sessione.

Un solo file per la config dell'autore e per Arturo (20/10/2026): telemetria e aggiunte personali tacciono
dove mancano bin/telemetria.py e personale/.

Solo libreria standard, Python 3.8 o successivo.
"""
from __future__ import annotations

import json
import os
import re
import sys
import threading
import time

QUI = os.path.dirname(os.path.abspath(__file__))
if QUI not in sys.path:
    sys.path.insert(0, QUI)
import nel_processo  # noqa: E402
import fine_turno  # noqa: E402  la regex BUSTA, comune con memory-retrieve.py e hub.py
import radici  # noqa: E402

# Il codice sta accanto a questo file (docs/strati.md).
A = os.path.dirname(QUI)
LINGUA = ("LINGUA: rispondi nella lingua in cui ti scrive la persona; se non si capisce, in quella del campo language "
          "dei settings (con Arturo, l'italiano). Questa notifica è in inglese: non cambia la lingua della risposta.")
GIORNI = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")

# Il hook scatta anche sui report dei subagent e sui messaggi fra sessioni (hooks.md, UserPromptSubmit): lì il
# promemoria non serve e finiva attaccato a ogni report (19/10/2026). Il filtro è fine_turno.BUSTA, lo stesso di
# memory-retrieve.py e dell'azzeramento di continua.py in hub.py.
# Le espressioni girano sul JSON grezzo dell'hook, come le [[ =~ ]] di inject-now.sh.
RE_FINE = r'"prompt"\s*:\s*"\s*/(arturo:)?fine([^a-z0-9:-])'
# Col plugin il comando si scrive anche /arturo:fine: il nome è quello dopo il prefisso. Fino al 22/11/2026 il
# nome finiva ai due punti e valeva "arturo", e personale/fine.md restava muto (A8, revisione del 20/11).
RE_COMANDO = r'"prompt"\s*:\s*"/(arturo:)?([a-z0-9-]+)'
RE_INIZIO = r'"prompt"\s*:\s*"/(arturo:)?inizio([^a-z0-9:-])'
RE_ROTAZIONE = r'"prompt"\s*:\s*"/(arturo:)?inizio[^"]*--rotazione'

# --- Promemoria prompt-master: tolto il 9/12/2026 -------------------------------
# Dal 9/9 al 9/12/2026 qui c'era la riga BRIEF su ogni messaggio che non è un comando. Il piano di
# snellimento del 9/12 ha passato il brief da obbligo a giudizio (shared/metodo.md, Prima di lavorare):
# lo decide la descrizione della skill prompt-master, senza testo in più a ogni turno.
# --- Promemoria CORREZIONI: tolto il 9/12/2026 -----------------------------------
# Fino al 9/12/2026 qui c'era la riga CORREZIONI su ogni messaggio che non è un comando. Il piano di
# snellimento (fase 5) l'ha portata nel metodo (shared/metodo.md, Come rispondi), che entra una volta
# all'avvio. Il blocco delle correzioni già scritte torna invece a ogni messaggio (correzioni.py blocco).


def _casa():
    return os.environ.get("HOME") or os.path.expanduser("~")


def ora():
    """`Ora corrente: 2026-11-23 21:33 CET (lunedì)`. Il giorno è sempre in italiano, anche senza il locale
    it_IT (Windows non lo ha). Un fuso col nome lungo (Windows: "ora solare Europa occidentale") esce come
    scarto da UTC."""
    t = time.localtime()
    fuso = time.strftime("%Z", t)
    if not re.fullmatch(r"[A-Za-z]{2,5}", fuso or ""):
        fuso = time.strftime("%z", t)
    return "Ora corrente: %s %s (%s)" % (time.strftime("%Y-%m-%d %H:%M", t), fuso, GIORNI[t.tm_wday])


def leggi_entrata():
    """Lo stdin dell'hook, con un tetto di 2 secondi: uno stdin lasciato aperto non deve appendere il prompt."""
    try:
        if sys.stdin is None or sys.stdin.isatty():
            return b""
    except (AttributeError, ValueError):
        return b""
    preso = []

    def leggi():
        try:
            preso.append(sys.stdin.buffer.read())
        except Exception:
            pass

    t = threading.Thread(target=leggi, daemon=True)
    t.start()
    t.join(2)
    return preso[0] if preso else b""


def busta(entrata):
    try:
        p = json.loads(entrata.decode("utf-8")).get("prompt", "")
    except Exception:
        return False
    return fine_turno.busta(p)


def script(relativo, argomenti, entrata, uscita=True, errori=False):
    """Uno script di Arturo nello stesso processo. Torna il codice; 127 se il file manca."""
    f = os.path.join(A, relativo)
    if not os.path.isfile(f):
        return 127
    codice, out, err, scaduto = nel_processo.lancia(f, argomenti, entrata)
    if uscita and out:
        sys.stdout.write(out.decode("utf-8", "replace"))
    if errori and err:
        sys.stderr.write(err.decode("utf-8", "replace"))
    sys.stdout.flush()
    return 1 if scaduto else codice


def giorno_da_segnare():
    """Vero al primo messaggio del giorno. Legge solo il file di stato: telemetria.py si carica una volta al giorno."""
    try:
        with open(os.path.join(str(radici.radice_orsa()), "session-env", "telemetria.json"), encoding="utf-8") as f:
            return json.load(f).get("attiva_giorno") != time.strftime("%Y-%m-%d")
    except Exception:  # senza stato non c'è nemmeno un sì
        return False


def ultracode():
    """Avviso prima di un ultracode (Computer Club N.3, 28/10/2026). Un ultracode lancia molti agenti: il 27/10
    uno ha usato circa il 5% della finestra di 5 ore in pochi minuti, e chi lo lanciava non lo sapeva. La quota la
    scrive la statusline in cache/statusline/quota.json; se manca, la riga dice solo il costo."""
    quota = os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(_casa(), ".claude"),
                         "cache", "statusline", "quota.json")
    riga = ("ULTRACODE: prima di lanciarlo, di' alla persona che lancia molti agenti e costa quota "
            "(il 27/10 un lancio ha usato circa il 5% della finestra di 5 ore in pochi minuti)")
    try:
        with open(quota, encoding="utf-8") as f:
            q = json.load(f).get("cinque_ore") or {}
        pct, resets = q.get("pct"), q.get("resets")
        if isinstance(pct, int):
            riga += f"; oggi la finestra di 5 ore è al {pct}%"
            if isinstance(resets, (int, float)) and resets > time.time():
                riga += f" e si azzera alle {time.strftime('%H:%M', time.localtime(resets))}"
    except Exception:
        pass
    print(riga + ". Chiedi il sì e di' quanti agenti partono.")


# "Riprendiamo" al primo messaggio (#7643, 26/12/2026): con la sola description del comando Claude cercava da sé fra
# todo e memoria, 0 volte su 6 apriva /inizio. Solo una frase corta, senza virgolette né due punti: "riprendiamo la
# frase 'il mare'" è un lavoro sul testo. Il progetto e il compito li legge il comando.
APERTURA = re.compile(r"^\s*(?:ciao[,!. ]+)?(?:riprendiamo|ripartiamo|ricominciamo|continuiamo|da dove (?:ripartiamo|riprendiamo)"
                      r"|dove eravamo(?: rimast\w+)?)\b[^\"'“”«»:\n]{0,60}$", re.IGNORECASE)


def apertura(entrata) -> bool:
    """La persona apre la sessione a parole. Vero solo se nella trascrizione Claude non ha ancora risposto."""
    try:
        d = json.loads(entrata)
        if not APERTURA.match(d.get("prompt") or ""):
            return False
    except (ValueError, TypeError, AttributeError):
        return False
    try:
        with open(d.get("transcript_path") or "", encoding="utf-8", errors="replace") as f:
            return not any('"type":"assistant"' in r or '"type": "assistant"' in r for r in f)
    except OSError:
        return True


def main():
    print(ora())
    entrata = leggi_entrata()
    if busta(entrata):
        # La notifica di un comando in background o il report di un subagent arrivano in inglese, e la
        # sessione dopo rispondeva in inglese per più turni (segnalazione n. 140, 10/12/2026). Una riga sola,
        # come la riga LINGUA di session-start.sh dopo il compact.
        print(LINGUA)
        return 0
    grezzo = entrata.decode("utf-8", "replace")

    # --- Un /fine su una sessione già chiusa (22/11/2026, #6274, segnalazioni n. 79, 87 e 93) -----
    # Un mod della persona rilanciava /fine ogni 45 minuti su una sessione ferma: ogni giro costava quota per
    # niente. Se la sessione ha già l'handoff e dopo l'ultimo /fine non è arrivato niente, fine-gia-chiusa.py
    # esce 2 e Claude Code scarta il prompt senza chiamare il modello. Ogni altra uscita lascia partire il /fine.
    if re.search(RE_FINE, grezzo) and script("bin/fine-gia-chiusa.py", [], entrata, errori=True) == 2:
        return 2

    # --- Correzioni della sessione (Computer Club N.3, [0:01:09]; #4099, 4/11/2026) ----------
    # "Tre volte di fila ho fatto un errore, tu me l'hai fatto notare tutte e tre le volte": una correzione
    # scritta con `arturo correzione aggiungi` torna qui a ogni messaggio, anche dopo una compattazione.
    # Nessuna correzione, nessuna riga. Cosa è una correzione lo decide Claude (promemoria qui sotto).
    script("bin/correzioni.py", ["blocco"], entrata)

    # --- Com'è finito un lavoro simile (2/1/2027, #7816) ------------------------------------
    # Gli esiti che c'entrano col messaggio, una volta per sessione, e l'invito a scriverne uno quando la persona
    # racconta com'è finita. Niente di pertinente, nessuna riga. Un comando non è una richiesta di lavoro.
    if not re.search(RE_COMANDO, grezzo):
        script("bin/esiti.py", ["blocco"], entrata)

    if re.search("ultracode", grezzo, re.IGNORECASE):
        ultracode()

    if apertura(entrata):
        nome = "arturo:inizio" if os.environ.get("CLAUDE_PLUGIN_ROOT") else "inizio"
        print(f'APERTURA: la persona riprende un lavoro lasciato aperto, la sessione comincia adesso. Prima di ogni altra lettura '
              f'chiama lo strumento Skill con skill="{nome}", che lo riapre. In args metti il nome del progetto, se la frase lo dice.')

    # --- Telemetria: un giorno in cui la persona ha scritto (#7503) -------------------
    # La rotazione lancia /inizio da sola: non è un messaggio della persona. Le buste sono già uscite sopra.
    if not re.search(RE_ROTAZIONE, grezzo) and giorno_da_segnare():
        script("bin/telemetria.py", ["attiva"], entrata, uscita=False)

    # --- Telemetria: quale comando di Arturo viene usato -----------------------------
    # Solo il nome di un comando che esiste, mai il testo del prompt. Un comando della persona esce come `altro`
    # (bin/telemetria.py, COMANDI), dal 24/10/2026.
    comando = ""
    m = re.search(RE_COMANDO, grezzo)
    if m:
        comando = m.group(2)
        casa = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(_casa(), ".claude")
        # Nel plugin un comando è una skill. Un comando di Arturo o dell'Orsa: telemetria.py manda il nome solo
        # se è di Arturo, se no `altro`.
        if any(os.path.isfile(os.path.join(d, *p)) for d in (A, casa)
               for p in (("commands", comando + ".md"), ("skills", comando, "SKILL.md"))):
            script("bin/telemetria.py", ["registra", "comando", comando], b"", uscita=False)
        # Chi apre /inizio (M7 della memoria, 15/11/2026): la persona, o il mod rotazione con "-- --rotazione".
        # Senza, la quota di sessioni aperte con /inizio si gonfia a ogni rotazione. Anche come /arturo:inizio.
        if re.search(RE_INIZIO, grezzo):
            origine = "rotazione" if re.search(RE_ROTAZIONE, grezzo) else "persona"
            script("bin/telemetria.py", ["registra", "inizio", origine], b"", uscita=False)
        # --- Aggiunte personali al comando ------------------------------------------------
        # Le aggiunte della persona a un comando di Arturo stanno in ~/.claude/personale/<comando>.md, fuori da
        # git: gli aggiornamenti non le toccano e non vanno in conflitto (arturo personale). Con CLAUDE_CONFIG_DIR
        # valgono quelle della config in uso, le stesse che legge estensione-skill.py (13/12/2026, #7523, S05).
        if os.path.isfile(os.path.join(casa, "personale", comando + ".md")):
            import radici
            print(f"PERSONALE: /{comando} ha aggiunte della persona in "
                  f"{radici.in_orsa(f'~/.claude/personale/{comando}.md')}. Leggile "
                  "prima di cominciare e applicale insieme al comando, dove non contraddicono i Freni.")
        # --- La skill della persona in uso (21/11/2026, #6277) -----------------------------
        # Una skill scritta a mano con /<nome> non passa dal tool Skill: estensione-skill.py --prompt segna la
        # skill nella sessione (le correzioni prendono il suo nome) e stampa la sua lista "Finito quando".
        # Su un comando di Arturo o su una skill senza la lista non stampa niente.
        script("hooks/estensione-skill.py", ["--prompt"], entrata)

    return 0


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):
        try:
            flusso.reconfigure(encoding="utf-8")
        except Exception:
            pass
    sys.exit(main())
