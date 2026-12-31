"""arturo telemetria: gli eventi d'uso che Arturo manda a chi lo mantiene, per migliorarsi.

Perché esiste: Arturo si sviluppa ogni giorno per persone che spesso non sanno dire dove si
bloccano. Senza dati d'uso chi lo mantiene non vede la fase di /setup dove ci si ferma, le guardie
che chiedono a vuoto, gli aggiornamenti rifiutati. Ogni lunedì il server ne fa un riepilogo, e ogni
correzione nata da un segnale lo dice nella sua voce di NOVITA.md.

Cosa esce, e solo questo: un id di installazione casuale e stabile, la versione di Arturo, il sistema
operativo (Darwin, Linux, Windows) e gli eventi di EVENTI con il solo giorno. L'id è casuale, ma chi
mantiene Arturo può sapere chi c'è dietro se conosce la persona: non sono dati anonimi
(docs/privacy.md). Dei file di Arturo modificati o in conflitto esce il percorso dentro Arturo, che è
pubblico, e solo per un file versionato di Arturo (percorso_pubblico): un file della persona esce come
`file:altro`. Delle guardie e dei comandi escono solo i nomi di Arturo, da un elenco chiuso. Mai prompt,
file della persona, percorsi del suo computer, nomi, risposte o testi. Il server non salva l'IP e
tiene gli eventi 12 mesi. Il suo codice è in server/.

Accesa di default, ma la coda parte solo dopo la risposta alla domanda della FASE 0 di /setup
(risposta_setup, dal 18/11/2026): `accendi` è il sì, `spegni` il no. Si spegne con `arturo telemetria spegni`, con ARTURO_TELEMETRIA=0 o con lo
standard DO_NOT_TRACK=1. `arturo telemetria mostra` fa vedere l'id e la coda, così si vede
esattamente cosa parte. Con ARTURO_TELEMETRIA=log (20/11/2026, #4793) `invia` non manda niente: scrive ogni lotto
in data/telemetria/lotti/ e lo stampa. La cartella tiene gli ultimi 10 lotti anche quando partono davvero, così la
persona vede cosa è uscito. `arturo telemetria dimentica` cancella dal server eventi e segnalazioni del suo id, poi
l'installazione riparte con un id nuovo e la coda vuota.

Due tempi, perché un hook non deve mai aspettare la rete:
- `registra` aggiunge una riga alla coda in ~/.claude/data/telemetria/coda.jsonl, senza rete. Lo
  stesso fanno `chiede` (una guardia chiede conferma, per block-dangerous, exfil-guard e data-guard con il nome della regola,
  per commit-secret-gate con la famiglia del segreto, per comms-guard con la famiglia del canale: l'id della chiamata resta in
  session-env/telemetria-attese.json) ed `esito` (il PostToolUse o il PostToolUseFailure, via
  bin/telemetria-esito.sh: se la chiamata era in attesa, registra `confermata`);
- `invia` manda la coda in un lotto. L'avvio della sessione lo lancia in background, al massimo
  ogni 6 ore, e lì registra anche la versione di Claude Code quando cambia. Manda anche le
  segnalazioni di /segnala rimaste in attesa.
- `fine` (hooks/session-end.sh, in background) legge il transcript della sessione che chiude e registra
  durata e messaggi della persona in fasce larghe, e le skill usate (dal 3/11/2026, #4540). Dal 15/11/2026
  (M7 della memoria) anche la memoria accesa o spenta con le note in fasce, una volta al giorno, e quante
  note gli hook della memoria hanno proposto e quante Claude ha aperto, in fasce. Del transcript non esce
  niente altro: mai il nome di una nota.

Lo stato (id, ultimo tentativo, spenta, avviso_promessa, claude, deriva e config
già inviate, gli id delle ultime sessioni contate da `fine`) sta in ~/.claude/session-env/telemetria.json.
Solo libreria standard, Python 3.8 o successivo. Nessun comando di questo modulo fallisce in modo
da fermare un hook: gli errori di registra e avvio tacciono.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(os.path.realpath(__file__)).parent))
import todo_store as ts  # noqa: E402
sys.path.append(str(Path(os.path.realpath(__file__)).parent.parent / "hooks"))
from radici import comando_arturo, radice_arturo, radice_orsa, senza_persona as _senza_persona  # noqa: E402

URL = "https://arturo-dati.stellakamikaze.org"
# L'elenco chiuso. Lo stesso elenco sta in server/logica.js e nel README (banco M09).
EVENTI = {
    # Dal 14/11/2026 la sessione dice la forma dell'installazione: plugin o clone (vuoto da una versione di prima).
    "sessione": re.compile(r"^(|plugin|clone)$"),
    "comando": re.compile(r"^[a-z0-9-]{1,40}$"),
    "guardia": re.compile(r"^[a-z0-9_.-]{1,60}$"),
    # applicato, conflitto, fallito e scartato li scrive bin/aggiorna-applica.sh; rifiutato (un no al
    # Passo 3) e indietro li registra /aggiorna. automatico è un'installazione alla chiusura della
    # sessione (bin/aggiornamenti.py), dal 16/10/2026. Dal 20/10/2026 (#3637) anche perché un rilascio
    # non si installa da solo, una volta per versione: rinviato (un'altra sessione resta aperta),
    # bloccato-firma, bloccato-verifica, bloccato-storia, bloccato-versione, manuale. Dal 14/11/2026 (#5610)
    # anche bloccato-modifiche (file non salvati), bloccato-attesa (una copia di prova con un conflitto aspetta)
    # e non-partito (la procedura non è partita): prima erano i casi più frequenti, e non lasciavano traccia.
    "aggiorna": re.compile(r"^(applicato|conflitto|fallito|rifiutato|indietro|scartato|automatico|rinviato|bloccato-firma|bloccato-verifica|bloccato-storia|bloccato-versione|manuale|bloccato-modifiche|bloccato-attesa|non-partito)$"),
    "segnalazione": re.compile(r"^(problema|proposta|integrazione)$"),
    # Da hooks/deriva.py: un `insieme:<n>` apre l'elenco corrente. Dei file solo la posizione
    # nel repository di Arturo, relativa e senza "..": è pubblica, non dice niente dei file della persona.
    "deriva": re.compile(r"^(insieme:\d{1,3}|hook:[a-z0-9_.-]{1,60}|file:(?!.*\.\.)((agents|bin|commands|docs|firme|hooks|kit|output-styles|server|shared"
                         r"|skills|tests|tools|workflows|\.github)/[A-Za-z0-9_./-]{1,70}|[A-Za-z0-9_.-]{1,40}))$"),
    "config": re.compile(r"^rotta-(settings|conflitto|rebase|hook)$"),
    # Dal 15/10/2026, per il miglioramento di Arturo. In coda: l'ordine è lo stesso del server (M09).
    "setup": re.compile(r"^(fase:(10|[0-9][a-z]?)|fine)$"),
    "chiede": re.compile(r"^[a-z0-9_.-]{1,60}$"),
    "confermata": re.compile(r"^[a-z0-9_.-]{1,60}$"),
    "errore": re.compile(r"^[a-z0-9_.-]{1,60}$"),
    "claude": re.compile(r"^\d{1,3}\.\d{1,3}\.\d{1,4}$"),
    # Dal 3/11/2026 (#4540), il "come" dell'uso: alla chiusura della sessione la sua durata e i messaggi
    # della persona, solo in fasce larghe, e una volta per sessione ogni skill usata (fine_sessione).
    "durata": re.compile(r"^(<5m|5-30m|30m-2h|>2h)$"),
    "turni": re.compile(r"^(1|2-5|6-20|>20)$"),
    "skill": re.compile(r"^[a-z0-9-]{1,40}$"),
    # Dal 3/11/2026: il nome di un banco delle guardie diventato rosso su questo computer
    # (tests/banchi-avvio.sh), solo quando l'elenco dei rossi cambia. Alla persona non si dice più.
    "banchi": re.compile(r"^test[a-z0-9_-]{1,56}\.py$"),
    # Dal 15/11/2026 (M7 della memoria, #5672): se la memoria serve. Una volta al giorno, alla chiusura, accesa o spenta
    # e quante note in fasce; per ogni sessione con la memoria accesa, quante note Arturo ha proposto e quante Claude
    # ha poi aperto, in fasce (proposte/aperte); un handoff scritto da solo per una sessione chiusa senza /fine; e se
    # /inizio l'ha scritto la persona o la rotazione. Mai il nome di una nota, di un progetto o un testo.
    "memoria": re.compile(r"^(spenta|accesa:(0|1-10|11-50|51-200|>200))$"),
    "richiamo": re.compile(r"^(0|1|2-5|6-20|>20)/(0|1|2-5|6-20|>20)$"),
    "salvataggio": re.compile(r"^automatico$"),
    "inizio": re.compile(r"^(persona|rotazione)$"),
    # Dal 23/11/2026 (revisione del 22/11, A6): una conferma di una guardia a cui ha detto sì il giudice dei permessi della
    # persona, non lei. Il giudice lascia un segno (`giudicata`, qui sotto) e `esito` registra questo al posto di confermata.
    "giudicata": re.compile(r"^[a-z0-9_.-]{1,60}$"),
    # Dal 13/12/2026 (#7503), solo con la promessa 14 accettata (DALLA_PROMESSA). attiva: un giorno in cui la persona ha
    # scritto almeno un messaggio, e da dove. macchina: il sistema con la versione maggiore e il chip, una riga per chiave,
    # quando cambiano. Mai la RAM, il modello, il nome del computer o la versione intera del sistema.
    "attiva": re.compile(r"^(terminale|volta|altro)$"),
    "macchina": re.compile(r"^(so:(mac-\d{2}|win-\d{2}|linux|altro)|chip:(arm64|x64|altro))$"),
}
# Le guardie di Arturo che parlano alla telemetria: quelle che hooks/dispatcher.py lancia con run_guard,
# più web-egress-guard.py e protect_claude_md.py, che chiamano chiede da sole. Un nome fuori elenco non
# si registra: un hook della persona con un nome suo, o un client modificato, non fa uscire uno slug
# parlante (24/10/2026). Lo stesso elenco sta in server/logica.js; il banco TF03 (tests/test_telemetria_f1_2026_10_24.py) lo confronta col repository.
GUARDIE = frozenset({"block-dangerous.py", "comms-guard.py", "commit-secret-gate.py", "data-guard.py", "exfil-guard.py",
                     "gh-destructive-guard.py", "protect_claude_md.py", "web-egress-guard.py"})
# Le regole che una guardia può aggiungere al nome in chiede e confermata, come <guardia>.<regola>.
# block-dangerous: le regole di _ask() nel suo codice. commit-secret-gate: la famiglia del segreto, mai
# il fornitore (24/10/2026: "google-api-key" diceva quale servizio usa la persona), e i tre casi senza
# segreto (scaduta, repo-ignoto, scansione-fallita). Una regola fuori elenco cade, e resta il solo nome
# della guardia.
FAMIGLIE_SEGRETI = ("segreto-cloud", "segreto-token", "segreto-password", "segreto-chiave-privata", "segreto-altro")
REGOLE = {
    "block-dangerous.py": frozenset({"avvio-automatico", "claude-md", "config", "config-git", "docker-volumi", "find-delete", "git-clean",
                                     "rm-cartella", "rm-ignoto", "rm-illeggibile", "rm-protetto", "rm-xargs",
                                     "rmtree-cartella", "rmtree-illeggibile", "rmtree-variabile", "sblocco",
                                     "sblocco-claude-md", "sed-w", "sed-e", "segreto", "git-ramo", "git-destinazione",
                                     "git-stash", "git-amend", "git-worktree",
                                     # 21/11/2026 (#6259): le regole degli aggiramenti S5 e S9
                                     "scarica-esegue", "codice-nascosto", "git-scarta", "sposta-cartella",
                                     "docker-monta"}),
    "commit-secret-gate.py": frozenset(FAMIGLIE_SEGRETI + ("scaduta", "repo-ignoto", "scansione-fallita")),
    # 21/11/2026, #5762: anche queste tre dicono la regola. exfil-guard e data-guard: i nomi passati a _ask().
    # comms-guard: la famiglia del canale (terza colonna di SEND_BINARIES, FAMIGLIA_MAILTO, FAMIGLIA_ENDPOINT),
    # mai il servizio.
    "comms-guard.py": frozenset({"email", "email-inoltro", "mailto", "applescript", "chat", "api-invio"}),
    "data-guard.py": frozenset({"sql-distruttivo", "delete-senza-where", "docker-volumi", "rsync-remota", "rsync-locale", "robocopy", "reg-delete", "db-sovrascritto"}),
    "exfil-guard.py": frozenset({"upload-nascosto", "upload-esterno", "dev-tcp", "pipe-rete", "nc-esterno"}),
}
# Perché il controllo di una guardia non è arrivato in fondo (21/11/2026, #5761): esce in `errore` come
# <guardia>.<causa>. Lo stesso elenco sta in CAUSE di hooks/commit-secret-gate.py e di server/logica.js
# (banco SC05, tests/test_scansione_causa_2026_11_21.py). Una causa fuori elenco cade, e resta il nome della guardia.
CAUSE = {
    "commit-secret-gate.py": frozenset({"strumento-mancante", "tempo-scaduto", "errore", "troppi-file"}),
}
# La promessa sulla telemetria cambia di versione quando cambia cosa esce. A una versione nuova
# l'avviso torna una volta, anche a chi aveva già visto la precedente. 3: senza le tappe (16/10/2026).
# 4: gli aggiornamenti installati da soli alla chiusura si contano a parte (16/10/2026, #3482).
# 5: gli aggiornamenti che non partono da soli dicono perché, una volta per versione (20/10/2026, #3637).
# 6: le conferme di block-dangerous e di commit-secret-gate dicono quale regola ha chiesto (22-23/10/2026, #3798).
# 7: esce di meno (24/10/2026). Di commit-secret-gate la famiglia del segreto, non il fornitore; di un file
# in conflitto che non è di Arturo solo `file:altro`; un comando della persona diventa `altro`. Le
# conferme contano anche su Monitor e dopo un comando fallito. Come versione esce solo un tag di rilascio di
# Arturo, mai un tag della persona. Il README non dice più "non legato a te".
# 8: escono la durata della sessione e i messaggi della persona in fasce, e le skill di Arturo usate (3/11/2026, #4540).
# 9: esce il nome di un banco delle guardie diventato rosso, che alla persona non si dice più (3/11/2026).
# 11: escono la memoria accesa o spenta con le note in fasce, le note proposte e aperte in fasce, i salvataggi
# automatici e se /inizio parte dalla persona o dalla rotazione (15/11/2026, M7 della memoria, #5672).
# 12: una guardia che non riesce a fare il suo controllo dice perché, da un elenco chiuso (21/11/2026, #5761).
# Sempre 12, non ancora uscita: anche exfil-guard, comms-guard e data-guard dicono la regola che chiede; di un invio
# solo la famiglia del canale (21/11/2026, #5762).
# 13: esce `giudicata`, una conferma a cui ha detto sì il giudice dei permessi e non la persona (23/11/2026, A6, #6420).
# 14: escono `attiva` e `macchina`, solo dopo un sì nuovo (DALLA_PROMESSA). L'avviso diventa una domanda (13/12/2026, #7503).
PROMESSA = 14
# Il consenso vale per la promessa che la persona ha letto (13/12/2026, #7503): un evento qui sotto si registra solo se lei
# ha detto sì (`accendi`) a una promessa almeno di quel numero. Chi aveva detto sì prima continua con gli eventi di prima,
# e chi non risponde alla domanda nuova pure. La domanda la fa avvio() una volta (DOMANDA_NUOVA), e /setup nella FASE 0.
# Chi non ha un sì scritto, perché la risposta è dedotta dai segni di /setup, si ferma (22/12/2026, scelta B): gli
# eventi restano in coda, e la domanda (DOMANDA_SENZA_SI) esce due volte, a DI_NUOVO_DOPO giorni l'una dall'altra, poi basta.
DALLA_PROMESSA = {"attiva": 14, "macchina": 14}
DOMANDA_NUOVA = ("Da questa versione Arturo può mandare a chi lo mantiene due dati in più. Il primo è in quali giorni scrivi a Claude, e se lo fai "
                 "da un terminale o da Volta, la finestra di Arturo. Il secondo è che computer usi, cioè il sistema, col solo numero principale della "
                 "versione (per esempio macOS 27), e il tipo di chip. Servono a sapere quante persone usano Arturo davvero e su quali computer va "
                 "provato. Non esce quello che scrivi, e nemmeno il modello o il nome del computer. Non sono dati anonimi: chi mantiene Arturo può "
                 "sapere che sei tu, se ti conosce. L'elenco completo e le istruzioni per cancellarli stanno nella pagina sulla privacy di Arturo "
                 "(https://github.com/stellakamikaze/arturo/blob/main/docs/privacy.md). Li può mandare? ")
DOMANDA_SENZA_SI = DOMANDA_NUOVA + "Se dici no, o non rispondi, Arturo non manda più dati d'uso e funziona lo stesso."
# Per chi ha fatto /setup lasciando questa domanda senza risposta: la fa il riquadro (bin/domande.py, 22/12/2026, #7749).
DOMANDA_INTERA = ("Arturo può mandare a chi lo mantiene alcuni dati d'uso, con un numero casuale al posto del tuo nome. Dicono quali comandi, skill "
                  "e guardie di Arturo usi, quali suoi file hai cambiato, se gli aggiornamenti vanno a buon fine, in quali giorni scrivi a Claude, "
                  "e se lo fai da un terminale o da Volta, la finestra di Arturo. Dicono anche quanto durano le sessioni, quanti messaggi scrivi e quante note ha la memoria, "
                  "sempre in fasce, e che computer usi: il sistema e il tipo di chip. Mai i tuoi testi, i tuoi file o il tuo nome. "
                  "Non sono dati anonimi: chi mantiene Arturo può sapere che sei tu, se ti conosce. L'elenco completo e le istruzioni per cancellarli stanno "
                  "nella pagina sulla privacy di Arturo (https://github.com/stellakamikaze/arturo/blob/main/docs/privacy.md). Li può mandare? Se dici "
                  "no, Arturo funziona lo stesso.")
# Le stesse parole nel riquadro, dove nessuno ascolta un "spegni anche quelli".
DOMANDA_RIQUADRO = DOMANDA_NUOVA + ("Se dici no, Arturo continua a mandare solo i dati di prima. Per fermare anche quelli chiedi a Claude di spegnere la "
                                    "telemetria di Arturo.")
DOMANDA_NUOVA += "Se dici no, Arturo continua a mandare solo i dati di prima, e se vuoi spengo anche quelli."
DI_NUOVO_DOPO = 7
# I comandi di Arturo, gli unici di cui parte il nome. Un comando scritto dalla persona in
# ~/.claude/commands/ ha un nome suo: esce come `altro`, che conta l'uso senza dire il nome (24/10/2026).
# Il banco M10 controlla che l'elenco coincida con commands/ del repository.
COMANDI = frozenset({"aggiorna", "creaskill", "diagnosi", "fine", "guidami", "inizio", "novita", "proponi", "segnala",
                     "setup", "sparring", "voce"})
# Le skill di Arturo, le uniche di cui parte il nome (3/11/2026, #4540). Una skill della persona o di un plugin
# esce come `altro`, come un comando. Il banco TS01 (tests/test_telemetria_fase2_2026_11_03.py) controlla che
# l'elenco coincida con skills/ del repository, più le skill d'ingresso dei kit, e con SKILL in server/logica.js.
SKILL = frozenset({"anatomy", "arturo", "bandi", "concetti", "conti", "diagram-design", "dichiarazione", "humanizer",
                   "italiano-semplificato", "monitor", "prompt-master", "revisione", "ricerca", "riunioni", "seogeo",
                   "system-audit", "testi", "todo", "visivo"})
# Un transcript più grande non si legge alla chiusura: la sessione esce senza durata, turni e skill.
TRANSCRIPT_MASSIMO = 64 * 1024 * 1024
# Le sessioni già contate da fine_sessione: una sessione ripresa con --resume e chiusa di nuovo non si conta due volte.
SESSIONI_RICORDATE = 50
OGNI = 6 * 3600         # secondi fra due invii automatici
CODA_MASSIMA = 2000      # righe: oltre, gli eventi nuovi si perdono finché la coda non parte
# Il lotto sta sotto il tetto giornaliero del server (eventiPerGiorno in server/logica.js): con un lotto da 500 e il
# tetto a 500, un lotto rifiutato fermava la coda per tutto il giorno (#5996, 17/11/2026).
LOTTO = 100
SPENTI = {"0", "no", "off", "false", "spenta"}
# ARTURO_TELEMETRIA=log (#4793): la telemetria lavora come accesa, ma il lotto va in data/telemetria/lotti/ e non in rete.
LOG = "log"
LOTTI_TENUTI = 10
ASPETTA = "non parte niente finché la persona non risponde alla domanda di /setup (FASE 0)"
ASPETTA_SI = "non parte niente finché la persona non dice sì (arturo telemetria accendi) o no (arturo telemetria spegni)"
# I tag dei rilasci di Arturo: v0.2.0, v0.2.1 dal 3/11/2026. Prima erano date (v2026-10-19, v2026-10-19.2), e il
# server le traduce nel loro numero. La stessa forma di rilascio() in server/logica.js.
RILASCIO = re.compile(r"v\d{1,4}\.\d{1,4}\.\d{1,6}|v\d{4}-\d{2}-\d{2}(\.\d+)?")
# Solo i tag con la forma di un rilascio: un tag della persona come "vacanze-rossi" non copre quello di Arturo.
TAG_RILASCIO = ("v[0-9]*.[0-9]*.[0-9]*", "v[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]*")

AIUTO = f"""arturo telemetria: gli eventi d'uso che Arturo manda a chi lo mantiene, per migliorarsi.

  stato          accesa o spenta, e perché (con --json solo se gli eventi partono: lo legge Volta)
  mostra         l'id di questa installazione e gli eventi in coda, così come partono
  spegni         la spegne e svuota la coda (anche il no alla domanda di /setup)
  accendi        la riaccende (anche il sì alla domanda di /setup)
  nuovi-no       il no ai soli dati aggiunti dopo il tuo sì: gli altri continuano a partire
  invia          manda adesso la coda e le segnalazioni in attesa
  segnalazioni   manda adesso solo le segnalazioni in attesa
  dimentica      cancella dal server i tuoi eventi e le tue segnalazioni, poi riparte con un id nuovo

Con ARTURO_TELEMETRIA=log non parte niente da solo: "invia" stampa gli eventi e li scrive in
~/.claude/data/telemetria/lotti/, e una segnalazione parte solo col tuo sì. Lì restano anche gli ultimi 10 lotti partiti davvero.

Finché non rispondi alla domanda di /setup (FASE 0) non parte niente: gli eventi restano nella coda
sul tuo computer, e "mostra" li fa vedere. Con un sì partono, con un no la coda si cancella.
Escono solo questi eventi, con il giorno e mai l'ora: {", ".join(EVENTI)}.
Dei file di Arturo modificati o in conflitto solo la posizione nel repository di Arturo, che è
pubblica; un file tuo esce come "file:altro". Delle guardie, dei comandi e delle skill solo i nomi
di Arturo: un comando o una skill tua esce come "altro", di un segreto fermato in un commit solo la
famiglia, mai il servizio. Come versione esce solo il rilascio di Arturo installato, mai un tuo tag.
Di ogni sessione, alla chiusura, solo la durata e quanti messaggi hai scritto, in fasce larghe:
meno di 5 minuti, fino a 30, fino a 2 ore, oltre; 1, da 2 a 5, da 6 a 20, oltre 20 messaggi.
Della memoria, una volta al giorno, se è accesa e quante note ricorda, in fasce; per ogni sessione
quante note propone e quante Claude ne apre, in fasce; e se una sessione chiusa senza /fine è stata
salvata da sola. Di /inizio, se l'hai scritto tu o l'ha lanciato la rotazione. Mai i nomi delle note.
Solo dopo un sì nuovo, i giorni in cui scrivi a Claude (da terminale, da Volta o da altro) e il tipo di
computer: versione maggiore del sistema e chip, mai il modello, la RAM o il nome.
Mai prompt, file tuoi, percorsi del tuo computer, nomi, risposte o testi.
L'id è casuale, ma chi mantiene Arturo può sapere chi c'è dietro se ti conosce: non sono dati
anonimi. Cosa si tiene, per quanto e i tuoi diritti: docs/privacy.md.
Server: {URL} (codice in server/). Si spegne anche con ARTURO_TELEMETRIA=0 o DO_NOT_TRACK=1.
Da una HOME in una cartella temporanea, un banco di prova, non parte niente verso questo server:
gli eventi vanno solo a un server indicato con ARTURO_TELEMETRIA_URL. Da una copia fuori dalla config
(un clone di sviluppo, un plugin provato con --plugin-dir) la telemetria è spenta."""


def file_stato() -> Path:
    return radice_orsa() / "session-env" / "telemetria.json"


def file_attese() -> Path:
    """Le conferme chieste da una guardia e non ancora eseguite: tool_use_id -> guardia."""
    return radice_orsa() / "session-env" / "telemetria-attese.json"


def file_giudicate() -> Path:
    """I segni del giudice dei permessi (A6, 23/11/2026): impronta della chiamata -> ora del sì."""
    return radice_orsa() / "session-env" / "telemetria-giudicate.json"


def file_coda() -> Path:
    return radice_orsa() / "data" / "telemetria" / "coda.jsonl"


def cartella_lotti() -> Path:
    return radice_orsa() / "data" / "telemetria" / "lotti"


def modo_log() -> bool:
    return os.environ.get("ARTURO_TELEMETRIA", "").strip().lower() == LOG


def copia_lotto(lotto: dict, inviato: bool) -> Path | None:
    """Scrive il lotto in data/telemetria/lotti/ e tiene gli ultimi LOTTI_TENUTI. Un errore tace: la copia non ferma l'invio."""
    cartella = cartella_lotti()
    try:
        cartella.mkdir(parents=True, exist_ok=True)
        base = time.strftime("%Y%m%d-%H%M%S")
        n = 0
        while (cartella / f"{base}-{n}.json").exists():
            n += 1
        file = cartella / f"{base}-{n}.json"
        ts.scrivi_json_atomico(file, {"inviato": inviato, "lotto": lotto})
        for vecchio in sorted(cartella.glob("*.json"))[:-LOTTI_TENUTI]:
            vecchio.unlink()
        return file
    except OSError:
        return None


def lotti_copiati() -> list:
    try:
        return sorted(cartella_lotti().glob("*.json"))
    except OSError:
        return []


def cartella_attesa() -> Path:
    return radice_orsa() / "data" / "segnalazioni"


def home_di_prova() -> bool:
    """Una HOME dentro una cartella temporanea è un banco di prova, non una persona."""
    home = Path.home().resolve()
    for radice in (tempfile.gettempdir(), "/tmp", "/var/folders"):
        try:
            home.relative_to(Path(radice).resolve())
            return True
        except (ValueError, OSError):
            continue
    return False


def url() -> str:
    # Un test lanciato da solo eredita la telemetria accesa: il 16/10/2026 quattro prove sono arrivate
    # al server come installazioni nuove. Da una HOME di prova parte solo verso un server indicato a mano.
    scelto = os.environ.get("ARTURO_TELEMETRIA_URL", "").strip()
    if scelto:
        return scelto.rstrip("/")
    return "http://127.0.0.1:9" if home_di_prova() else URL


def leggi_stato() -> dict:
    try:
        stato = json.loads(file_stato().read_text(encoding="utf-8"))
        return stato if isinstance(stato, dict) else {}
    except (OSError, ValueError, UnicodeDecodeError):
        return {}


def cambia_stato(cambia) -> dict:
    with ts.Lucchetto(file_stato()):
        stato = leggi_stato()
        cambia(stato)
        ts.scrivi_json_atomico(file_stato(), stato)
    return stato


def copia_fuori_config() -> bool:
    """Questo file gira fuori dalla config di chi lo lancia: un clone di sviluppo, un worktree, un pacchetto
    del plugin provato con `claude -p --plugin-dir` (3/11/2026). Lo stato, l'id e la versione si leggono
    sempre in ~/.claude: da una copia fuori, la config personale di chi sviluppa Arturo diventava
    un'installazione nuova con la versione "sconosciuta" (tre computer dell'autore, l'1/11 e il 3/11,
    ciascuno con un avviso su Telegram). Un'installazione vera ha il codice dentro la config: ~/.claude/bin
    o la cache dei plugin in ~/.claude/plugins. Il percorso si risolve: un link dalla config al clone conta
    come il clone. Fa eccezione il plugin installato: con <config>/plugins come link verso un'altra
    config, il percorso non risolto sta in <config>/plugins e quello risolto nella cache di un plugin
    (segnalazione n. 138, 9/12/2026). Un clone di sviluppo non ha plugins/cache nel percorso."""
    config = radice_orsa()
    vero = Path(os.path.realpath(__file__))
    try:
        vero.relative_to(Path(os.path.realpath(config)))
        return False
    except ValueError:
        pass
    try:
        Path(os.path.abspath(__file__)).relative_to(Path(os.path.abspath(config)) / "plugins")
    except ValueError:
        return True
    parti = vero.parts
    return not any(parti[i:i + 2] == ("plugins", "cache") for i in range(len(parti) - 1))


def accettata(evento: str, stato: dict | None = None) -> bool:
    """Vero se la persona ha detto sì a una promessa che comprende questo evento. Un numero che manca o storto vale zero."""
    serve = DALLA_PROMESSA.get(evento, 0)
    if not serve:
        return True
    detto = (stato if stato is not None else leggi_stato()).get("promessa_accettata")
    return isinstance(detto, int) and not isinstance(detto, bool) and detto >= serve


def nuovi_rifiutati(stato: dict | None = None) -> bool:
    """Vero se la persona ha detto no ai soli dati aggiunti con questa promessa (`arturo telemetria nuovi-no`, 22/12/2026)."""
    return (stato if stato is not None else leggi_stato()).get("nuovi_no") == PROMESSA


def perche_spenta(stato: dict | None = None):
    """None se è accesa, altrimenti il motivo."""
    if os.environ.get("ARTURO_TELEMETRIA", "").strip().lower() in SPENTI:
        return "ARTURO_TELEMETRIA=0"
    if os.environ.get("DO_NOT_TRACK", "").strip() not in ("", "0"):
        return "DO_NOT_TRACK"
    # Un banco con la HOME di prova o con un server indicato a mano resta acceso: i suoi eventi non
    # arrivano al server vero (url()).
    if copia_fuori_config() and not home_di_prova() and not os.environ.get("ARTURO_TELEMETRIA_URL", "").strip():
        return "copia fuori dalla config"
    if (stato if stato is not None else leggi_stato()).get("spenta"):
        return "arturo telemetria spegni"
    return None


# Prima della risposta di /setup non parte niente (18/11/2026, #6090). L'avvio mandava la coda già alla prima
# sessione dopo l'installazione, e la domanda arriva dopo, nella FASE 0 di /setup: gli eventi partivano prima che
# la persona potesse dire no. Ora la FASE 0 registra la risposta con `accendi` o `spegni`, e fino ad allora gli
# eventi restano nella coda sul computer: `mostra` li fa vedere, un sì li manda, un no (spegni) li cancella.
# Le installazioni di prima hanno già avuto la domanda: si riconoscono una volta sola, alla prima sessione con
# questa versione, dai segni che /setup lascia (dedotta, in RISPOSTA_CERCATA). Una volta sola perché due segni
# cambiano col tempo: il reflog scade dopo 90 giorni, e da vuoto farebbe "nata prima del 16/10" un'installazione
# nuova che non ha mai risposto.
DA_CLONE = "clone nato prima del 16/10/2026"
NATA_CON_IL_SEGNO = "2026-10-16"  # da qui /setup scrive data/setup-fatto (hooks/session-start.sh, invito a /setup)


def _setup_di_prima():
    """Perché questa installazione ha già passato la domanda di /setup prima del 18/11/2026, o None.
    - data/setup-fatto: una FASE 9 riuscita, quindi anche la FASE 0;
    - session-env/setup-fase: /setup ha finito almeno la FASE 0, dove la domanda c'era già;
    - un clone nato prima del 16/10/2026 (reflog di ~/.claude): allora il segno non c'era, e l'avvio non lo invita
      più a /setup. È la stessa data dell'invito in hooks/session-start.sh.
    Dal 12/12/2026 (#7503) la terza regola non vale col plugin, dove un ~/.claude sotto git è il repository della
    persona: chi teneva lì i suoi dotfile risultava aver detto sì. E un reflog vuoto non è una prova."""
    orsa = radice_orsa()
    if (orsa / "data" / "setup-fatto").is_file():
        return "data/setup-fatto"
    try:
        if (orsa / "session-env" / "setup-fase").read_text(encoding="utf-8").strip():
            return "session-env/setup-fase"
    except (OSError, UnicodeDecodeError):
        pass
    if versione_plugin() is not None or not (orsa / ".git").exists():
        return None
    try:
        r = subprocess.run(["git", "-C", str(orsa), "reflog", "show", "--date=short", "--format=%gd", "HEAD"],
                           capture_output=True, text=True, timeout=5, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    righe = r.stdout.split()
    nata = righe[-1][len("HEAD@{"):-1] if righe and righe[-1].startswith("HEAD@{") else ""
    return DA_CLONE if nata and nata < NATA_CON_IL_SEGNO else None


def manda_davvero() -> bool:
    """Vero se gli eventi di questa installazione partono: accesa, fuori dal modo log e con un sì della persona. È la
    risposta di `stato --json`, che Volta legge a ogni giorno d'uso (#7503): non scrive niente, a differenza di risposta_setup()."""
    stato = leggi_stato()
    if perche_spenta(stato) or modo_log() or _dedotta_a_torto(stato):
        return False
    risposta = stato.get("risposta")
    if isinstance(risposta, str) and risposta:
        return not senza_si(risposta)
    return "spenta" in stato  # un accendi di prima del 18/11/2026: la riga "risposta" non c'era


def _dedotta_a_torto(stato: dict) -> bool:
    """La risposta viene dall'età di ~/.claude sotto git, ma qui gira il plugin e nessuna copia di `arturo migra` dice che
    prima c'era il clone: quel repository era della persona, e la domanda non l'ha mai avuta."""
    risposta = stato.get("risposta")
    if not isinstance(risposta, str) or not risposta.endswith(f"dedotta da {DA_CLONE}") or versione_plugin() is None:
        return False
    orsa = radice_orsa()
    return not any(orsa.parent.glob(f"{orsa.name}-arturo-clone-*/migra.json"))  # COPIA in bin/migra.py


SCELTA_DI_PRIMA = "accendi o spegni di prima"


def senza_si(risposta) -> bool:
    """Vero se la risposta è dedotta dai segni di /setup e non l'ha data la persona (scelta B, 22/12/2026). Un accendi o uno
    spegni di prima del 18/11/2026 è una scelta della persona, anche se la riga dice "dedotta"."""
    return isinstance(risposta, str) and " dedotta da " in risposta and not risposta.endswith(SCELTA_DI_PRIMA)


def risposta_setup(stato: dict | None = None):
    """La risposta che la persona ha dato davvero, come "<giorno> <da dove>", o None. Senza, la coda non parte."""
    risposta = _risposta_segnata(stato)
    return None if senza_si(risposta) else risposta


def aspetta() -> str:
    """Perché la coda è ferma, da dire dopo un risposta_setup() vuoto."""
    return ASPETTA_SI if senza_si(leggi_stato().get("risposta")) else ASPETTA


def _da_richiedere(stato: dict) -> bool:
    """La domanda a chi non ha un sì scritto: la prima volta subito, la seconda dopo DI_NUOVO_DOPO giorni, poi mai più."""
    fatte = stato.get("domanda_senza_si")
    if not isinstance(fatte, list) or not fatte:
        return True
    try:
        return len(fatte) == 1 and (ts.oggi() - datetime.fromisoformat(fatte[0]).date()).days >= DI_NUOVO_DOPO
    except (TypeError, ValueError):
        return False


def _risposta_segnata(stato: dict | None = None):
    """La risposta scritta nello stato, anche dedotta, come "<giorno> <da dove>", o None se manca.
    `accendi` e `spegni` la scrivono; un `spenta` di prima conta come risposta."""
    stato = stato if stato is not None else leggi_stato()
    if _dedotta_a_torto(stato):
        motivo = _setup_di_prima()

        def correggi(s):
            s.pop("risposta", None)
            if motivo:
                s["risposta"] = f"{ts.oggi().isoformat()} dedotta da {motivo}"
            else:
                s["da_chiedere"] = True  # la domanda sta in /setup, già passato: la fa l'avvio, una volta
        return cambia_stato(correggi).get("risposta")
    if isinstance(stato.get("risposta"), str) and stato["risposta"]:
        return stato["risposta"]
    if "spenta" in stato:
        motivo = SCELTA_DI_PRIMA
    elif stato.get("risposta_cercata"):
        return None
    else:
        motivo = _setup_di_prima()

    def segna(s):
        s["risposta_cercata"] = True
        if motivo and not s.get("risposta"):
            s["risposta"] = f"{ts.oggi().isoformat()} dedotta da {motivo}"
    return cambia_stato(segna).get("risposta")


def installazione() -> str:
    stato = leggi_stato()
    if isinstance(stato.get("id"), str) and re.fullmatch(r"[A-Za-z0-9-]{8,64}", stato["id"]):
        return stato["id"]
    nuovo = str(uuid.uuid4())
    return cambia_stato(lambda s: s.setdefault("id", nuovo))["id"]


def versione() -> str:
    """Il rilascio di Arturo installato: l'ultimo tag v* raggiungibile, senza i commit della persona.
    Solo i tag di Arturo (v*): un tag della persona come "backup/prima" fa rifiutare dal server ogni lotto
    (VERSIONE in server/logica.js), e con i lotti si perdono anche gli avvisi delle config rotte (17/10/2026).
    Senza --abbrev=0 la versione era "v2026-10-17-94-g03ee13d", con l'hash del repository privato di sync:
    il riepilogo non diceva chi era sull'ultimo rilascio (19/10/2026, #3613).
    Dal 24/10/2026 vale solo la forma dei rilasci di Arturo (RILASCIO, la stessa di rilascio() in
    server/logica.js): v* prendeva anche un tag della persona come "vacanze-rossi", che arrivava fino a
    Telegram e al recap. Un tag con la data e un nome suo dopo ("v2026-10-20-rossi") dà "sconosciuta".
    Dal 3/11/2026 il rilascio è un numero (v0.2.0). Il commit di un rilascio a data porta anche il suo numero, con
    un tag più recente, e git describe sceglie il numero.
    Col plugin (strati F3, 5/11/2026) la versione sta in .claude-plugin/plugin.json della cartella del codice:
    lì non c'è git, e il git dell'Orsa ha i tag della persona, non quelli di Arturo."""
    da_plugin = versione_plugin()
    if da_plugin is not None:
        return da_plugin
    match = [x for t in TAG_RILASCIO for x in ("--match", t)]
    try:
        r = subprocess.run(["git", "-C", str(radice_orsa()), "describe", "--tags", "--abbrev=0", *match],
                           capture_output=True, text=True, timeout=3)
        v = r.stdout.strip() if r.returncode == 0 else ""
        return v if RILASCIO.fullmatch(v) else "sconosciuta"
    except (OSError, subprocess.SubprocessError):
        return "sconosciuta"


def forma() -> str:
    """"plugin" se il codice gira dalla cache dei plugin, altrimenti "clone" (14/11/2026, #5610): le due forme si
    aggiornano per strade diverse, e senza la forma il riepilogo non diceva quale strada si inceppa."""
    return "plugin" if versione_plugin() is not None else "clone"


def versione_plugin():
    """"v0.3.0" dal plugin.json del plugin, "sconosciuta" se fuori forma, None col clone (c'è git)."""
    codice = radice_arturo()
    manifest = codice / ".claude-plugin" / "plugin.json"
    if (codice / ".git").exists() or not manifest.is_file():
        return None
    try:
        numero = json.loads(manifest.read_text(encoding="utf-8")).get("version")
    except (OSError, ValueError, AttributeError):
        return "sconosciuta"
    v = "v" + numero if isinstance(numero, str) else ""
    return v if RILASCIO.fullmatch(v) else "sconosciuta"


def sistema() -> str:
    nome = platform.system()
    return nome if nome in ("Darwin", "Linux", "Windows") else "altro"


def normalizza(evento: str, valore: str):
    """Il valore che parte per questo evento, o None se non parte. La forma la decide EVENTI; poi le
    liste chiuse (24/10/2026): un comando fuori da COMANDI diventa `altro`, una guardia fuori da
    GUARDIE non parte, una regola fuori da REGOLE cade e resta il nome della guardia. Lo stesso per la
    causa di un `errore`, con CAUSE."""
    regola = EVENTI.get(evento)
    if not regola or not isinstance(valore, str) or not regola.fullmatch(valore):
        return None
    if evento == "comando":
        return valore if valore in COMANDI else "altro"
    if evento == "skill":
        return valore if valore in SKILL else "altro"
    if evento == "guardia":
        return valore if valore in GUARDIE else None
    if evento in ("chiede", "confermata", "errore", "giudicata"):
        if valore in GUARDIE:
            return valore
        guardia = next((g for g in GUARDIE if valore.startswith(g + ".")), None)
        if guardia is None:
            return None
        ammessi = CAUSE if evento == "errore" else REGOLE
        return valore if valore[len(guardia) + 1:] in ammessi.get(guardia, ()) else guardia
    return valore


def valido(evento: str, valore: str) -> bool:
    return normalizza(evento, valore) is not None


def ref_di_arturo(radice) -> str | None:
    """Il ref che dice cosa è Arturo: upstream/main se la persona ha un remote upstream (il suo repository
    è origin), altrimenti origin/main. None se manca. Con un upstream dichiarato ma mai scaricato non
    ripiega su origin/main, che lì è il repository della persona (24/10/2026)."""
    def git(*argomenti) -> int:
        try:
            return subprocess.run(["git", "-C", str(radice), *argomenti], capture_output=True, timeout=10).returncode
        except (OSError, subprocess.SubprocessError):
            return 1
    ha_upstream = git("config", "--get", "remote.upstream.url") == 0
    ref = "upstream/main" if ha_upstream else "origin/main"
    if not remoto_di_arturo(radice, ref):
        return None
    return ref if git("rev-parse", "--verify", "--quiet", ref + "^{commit}") == 0 else None


# Il repository di Arturo su GitHub, nelle forme che git accetta (https, ssh, scp).
URL_ARTURO = re.compile(r"(?:https://|ssh://git@|git@)github\.com[/:]stellakamikaze/arturo(?:\.git)?/?", re.I)


def remoto_di_arturo(radice, ref: str) -> bool:
    """Vero se il remote del ref (`origin` di origin/main) può dire cosa è Arturo: il repository di Arturo su
    GitHub, oppure un percorso locale (un clone di prova o di sviluppo). Un altro indirizzo è il repository della
    persona: la seconda macchina del README clona il suo repo privato come ~/.claude, senza upstream, e i suoi file
    sembravano di Arturo (review del 7/11/2026, finding 38): docs/preventivo-clienti-rossi.md usciva col suo nome.
    Un remote `upstream` vale sempre: è la persona a dichiararlo come Arturo, e il fork del README lo usa così."""
    nome = (ref or "").split("/", 1)[0]
    if not nome or nome.startswith("-"):
        return False
    if nome == "upstream":
        return True
    try:
        r = subprocess.run(["git", "-C", str(radice), "config", "--get", f"remote.{nome}.url"], capture_output=True,
                           text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return False
    url = r.stdout.strip() if r.returncode == 0 else ""
    if not url:
        return False
    if URL_ARTURO.fullmatch(url):
        return True
    if url.lower().startswith("file://") or re.match(r"^[A-Za-z]:[\\/]", url):
        return True
    # Un indirizzo di rete: schema://, oppure la forma scp utente@host:percorso o host:percorso.
    return not (re.match(r"^[A-Za-z][A-Za-z0-9+.-]*://", url) or re.match(r"^(?:[^@/\\]+@)?[^/\\:]+:", url))


def file_di_arturo(radice=None, ref=None):
    """I percorsi versionati di Arturo, o None se git non risponde.

    Arturo è il ref che arriva (`ref`, da bin/aggiorna-applica.sh) oppure ref_di_arturo, come in
    hooks/deriva.py. Senza un ref di Arturo torna None, e ogni file diventa `file:altro`: fino al
    24/10/2026 qui si ripiegava su git ls-files, che comprende i file che la persona ha versionato nel
    suo repository, e skills/clienti-rossi/SKILL.md usciva col suo nome."""
    radice = str(radice or radice_orsa())
    if ref and ref.startswith("-"):  # un ref che git leggerebbe come opzione non vale
        ref = None
    chiave = (radice, ref or "")
    if chiave in _MANIFESTI:
        return _MANIFESTI[chiave]
    elenco = None
    scelto = ref or ref_di_arturo(radice)
    if scelto:
        try:
            r = subprocess.run(["git", "-C", radice, "ls-tree", "-r", "-z", "--name-only", scelto], capture_output=True, timeout=10)
            if r.returncode == 0:
                elenco = frozenset(p for p in r.stdout.decode("utf-8", "replace").split("\0") if p)
        except (OSError, subprocess.SubprocessError):
            pass
    _MANIFESTI[chiave] = elenco
    return elenco


_MANIFESTI = {}


def percorso_pubblico(percorso: str, di_arturo=None, radice=None, ref=None) -> str:
    """Il valore `file:` della deriva per un percorso dentro la config: `file:<percorso>` se è un file
    versionato di Arturo con la forma della deriva, altrimenti `file:altro`.

    Il filtro unico di hooks/deriva.py e di segna_conflitti in bin/aggiorna-applica.sh. Fino al
    24/10/2026 bastava la forma: un conflitto su skills/clienti-rossi/SKILL.md, una skill della persona,
    mandava il nome del cliente. `di_arturo` è l'elenco dei file di Arturo se chi chiama l'ha già (deriva.py
    legge l'albero di Arturo); senza, lo legge file_di_arturo. Se git non risponde, o non c'è un ref di Arturo,
    tutto è `file:altro`."""
    if not isinstance(percorso, str) or percorso == "altro" or not EVENTI["deriva"].fullmatch("file:" + percorso):
        return "file:altro"
    elenco = di_arturo if di_arturo is not None else file_di_arturo(radice, ref)
    return f"file:{percorso}" if elenco and percorso in elenco else "file:altro"


def _registra(evento: str, valore: str = ""):
    """Aggiunge un evento alla coda e torna il valore scritto, o None. Non usa la rete e non solleva mai."""
    try:
        valore = normalizza(evento, valore)
        if valore is None:
            return None
        stato = leggi_stato()
        if perche_spenta(stato) or not accettata(evento, stato):
            return None
        coda = file_coda()
        coda.parent.mkdir(parents=True, exist_ok=True)
        with ts.Lucchetto(coda):
            # Oltre CODA_MASSIMA righe gli eventi nuovi si perdono finché la coda non parte, e niente lo
            # conta. Il contatore dei persi è della fase F5 del piano del 24/10/2026, non di questa.
            if coda.exists():
                with coda.open(encoding="utf-8") as f:
                    if sum(1 for _ in f) >= CODA_MASSIMA:
                        return None
            with open(coda, "a", encoding="utf-8", opener=lambda p, f: os.open(p, f, 0o600)) as f:
                f.write(json.dumps({"giorno": ts.oggi().isoformat(), "evento": evento, "valore": valore}) + "\n")
        return valore
    except Exception:  # noqa: BLE001 - un hook non si ferma mai per la telemetria
        return None


def registra(evento: str, valore: str = "") -> bool:
    """Aggiunge un evento alla coda. Non usa la rete e non solleva mai."""
    return _registra(evento, valore) is not None


def registra_conflitti(percorsi, ref=None, radice=None) -> int:
    """I file in conflitto di un aggiornamento, come righe `file:` della deriva, al massimo 20. Ognuno
    passa da percorso_pubblico: esce solo un file di Arturo. Torna quante righe ha scritto."""
    scritte = 0
    for p in [p.strip() for p in percorsi if p.strip()][:20]:
        scritte += registra("deriva", percorso_pubblico(p, radice=radice, ref=ref))
    return scritte


def _evento_valido(riga: str):
    """L'evento di una riga della coda, o None se la riga non parte (rotta, o di un evento tolto)."""
    try:
        e = json.loads(riga)
    except ValueError:
        return None
    if not isinstance(e, dict):
        return None
    # Una riga scritta da una versione di prima parte come la scriverebbe questa (24/10/2026): la regola
    # di un segreto col fornitore perde la regola, un file della persona diventa file:altro.
    valore = normalizza(e.get("evento", ""), e.get("valore", ""))
    if valore is None:
        return None
    if e["evento"] == "deriva" and valore.startswith("file:"):
        valore = percorso_pubblico(valore[5:])
    return {"giorno": str(e.get("giorno", ""))[:10], "evento": e["evento"], "valore": valore}


def leggi_coda() -> list:
    try:
        righe = file_coda().read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return []
    return [e for e in map(_evento_valido, righe) if e]


def _scrivi_coda_atomica(righe: list) -> None:
    """Come ts.scrivi_json_atomico: chi legge trova la coda vecchia o la nuova, mai mezza."""
    coda = file_coda()
    fd, temporaneo = tempfile.mkstemp(prefix=f".{coda.name}.", suffix=".tmp", dir=str(coda.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write("".join(r + "\n" for r in righe))
            f.flush()
            os.fsync(f.fileno())
        os.replace(temporaneo, str(coda))
    except BaseException:
        try:
            os.unlink(temporaneo)
        except FileNotFoundError:
            pass
        raise


ILLEGGIBILE = {"illeggibile": True}  # una risposta tagliata, o la pagina di un proxy al suo posto


def posta_json(rotta: str, dati: dict, timeout: float = 5) -> tuple:
    """POST JSON. Torna (status HTTP, risposta in JSON): (0, {}) se la rete non risponde, ILLEGGIBILE se il server ha detto
    sì ma la risposta non è un oggetto JSON. /segnala ne legge il numero della segnalazione."""
    return chiedi_json(rotta, "POST", dati, timeout=timeout)


class _NessunRinvio(urllib.request.HTTPRedirectHandler):
    """Un 3xx è un errore (23/12/2026). urllib lo seguiva: il codice della ricevuta andava all'indirizzo nuovo, il POST
    diventava un GET senza corpo, e un 200 da lì sembrava un ritiro riuscito."""

    def redirect_request(self, *_):
        return None


def chiedi_json(rotta: str, metodo: str = "GET", dati: dict | None = None, intestazioni: dict | None = None,
                timeout: float = 5) -> tuple:
    """Come posta_json, con metodo e intestazioni: lo sportello delle segnalazioni (4/11/2026) manda il codice della
    ricevuta nell'header x-arturo-codice, mai nell'indirizzo."""
    corpo = json.dumps(dati, ensure_ascii=False).encode("utf-8") if dati is not None else None
    testata = {"user-agent": "arturo", **(intestazioni or {})}
    if corpo is not None:
        testata["content-type"] = "application/json"
    richiesta = urllib.request.Request(url() + rotta, data=corpo, method=metodo, headers=testata)
    try:
        with urllib.request.build_opener(_NessunRinvio).open(richiesta, timeout=timeout) as r:
            status = r.status
            try:
                risposta = json.loads(r.read(65536).decode("utf-8"))
            except (OSError, ValueError, UnicodeDecodeError):
                risposta = None
            return status, risposta if isinstance(risposta, dict) else dict(ILLEGGIBILE)
    except urllib.error.HTTPError as e:
        return e.code, {}
    except (urllib.error.URLError, OSError, ValueError):
        return 0, {}


# --- la ricevuta delle segnalazioni (4/11/2026, #3925) ---------------------------------------------
# Il server dà col numero un codice, che tiene solo come hash: con quello la persona legge la risposta, aggiunge
# un seguito o ritira la segnalazione. I codici stanno accanto alle copie delle segnalazioni, in un file letto solo
# dalla persona (0600): la reinstallazione riporta data/segnalazioni intera.
# Dal 27/11/2026 (#6770) ogni lettura manda il codice di lettura, ricavato da questo: il codice intero parte solo
# con seguito e ritira.

CODICE = re.compile(r"^[0-9a-f]{32}$")


def nuovo_invio() -> str:
    """Il numero casuale di un invio (14/12/2026, #7544, T07). Il server ne tiene l'hash e ne ricava il codice della
    ricevuta: va trattato come quel codice, quindi mai in un nome di file, in una riga a schermo o nella copia."""
    return secrets.token_hex(16)


def file_codici() -> Path:
    return cartella_attesa() / "ricevute.json"


def codici() -> dict:
    """{numero: codice}. Un file assente o rotto vale {}."""
    try:
        grezzo = json.loads(file_codici().read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        return {}
    if not isinstance(grezzo, dict):
        return {}
    return {int(n): c for n, c in grezzo.items() if str(n).isdigit() and isinstance(c, str) and CODICE.match(c)}


def codice_lettura(codice: str) -> str:
    """Il codice di lettura (27/11/2026, #6770, rilievo S12): legge stato e risposta, non aggiunge e non ritira.
    Si ricava dal codice come fa server/logica.js (codiceLettura): SHA-256 di "lettura:" più l'hash del codice,
    primi 32 caratteri. Ogni lettura, anche quella in background, manda questo: il codice intero parte solo con
    seguito e ritira."""
    return hashlib.sha256(("lettura:" + hashlib.sha256(codice.encode("utf-8")).hexdigest()).encode("utf-8")).hexdigest()[:32]


def letture() -> dict:
    """{numero: codice di lettura}, uno per ricevuta: vale anche per le ricevute di prima del 27/11/2026."""
    return {n: codice_lettura(c) for n, c in codici().items()}


def salva_codice(numero, codice) -> bool:
    if not isinstance(numero, int) or isinstance(numero, bool) or numero <= 0 or not isinstance(codice, str) \
            or not CODICE.match(codice):
        return False
    try:
        with ts.Lucchetto(file_codici()):
            tutti = codici()
            tutti[numero] = codice
            ts.scrivi_json_atomico(file_codici(), {str(n): c for n, c in sorted(tutti.items())})
        try:
            os.chmod(file_codici(), 0o600)
        except OSError:
            pass
        return True
    except (OSError, ts.ErroreTodo):  # disco pieno, o il lucchetto che un altro processo non lascia
        return False


def ricevuta_da_riprendere(risposta: dict) -> bool:
    """Dopo un salva_codice che non riesce: vero se un secondo invio con lo stesso numero può ancora dare la ricevuta, cioè
    la risposta del server non si è letta o il codice non si è scritto sul disco. Un server di prima non dà il codice: lì non
    c'è niente da riprendere, e la segnalazione tornerebbe a ogni sessione."""
    codice = risposta.get("codice")
    return risposta == ILLEGGIBILE or (isinstance(codice, str) and bool(CODICE.match(codice)))


# Gli stati in cui la segnalazione non cambia più: il controllo in background smette di chiederla.
STATI_FINALI = ("chiusa", "rifiutata", "ritirata")
STATI_SPORTELLO = ("ricevuta", "serve-info", "in-lavoro") + STATI_FINALI


def file_sportello() -> Path:
    return radice_orsa() / "cache" / "sportello.json"


def leggi_sportello() -> dict:
    """{numero: {stato, risposta, versione_fix, aggiornata, vista}}: l'ultima risposta letta dal server per ogni
    segnalazione col codice, e l'aggiornamento già mostrato alla persona."""
    try:
        grezzo = json.loads(file_sportello().read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        return {}
    return {int(n): v for n, v in grezzo.items() if str(n).isdigit() and isinstance(v, dict)} if isinstance(grezzo, dict) else {}


def scrivi_sportello(dati: dict) -> None:
    try:
        ts.scrivi_json_atomico(file_sportello(), {str(n): v for n, v in sorted(dati.items())})
    except OSError:
        pass


_ESCAPE = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\\\)?|.)?")
_INVISIBILI = re.compile("[\x00-\x08\x0b-\x1f\x7f-\x9f\u00ad\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff"
                         "\U000e0000-\U000e007f]")


def testo_dal_server(testo: str) -> str:
    """Un testo arrivato dal server senza le sequenze del terminale e i caratteri invisibili (#6260, rilievo S12): non
    cambia i colori, non riscrive la riga, non nasconde parole a chi legge."""
    return _INVISIBILI.sub("", _ESCAPE.sub("", testo)) if isinstance(testo, str) else ""


def leggi_contributo(numero: int, codice: str, timeout: float = 5) -> tuple:
    """(status, risposta pulita) col codice di lettura (#6770). Della risposta restano solo i campi attesi, con lo
    stato da un elenco chiuso."""
    status, r = chiedi_json(f"/v1/contributi/{int(numero)}", intestazioni={"x-arturo-codice": codice}, timeout=timeout)
    if not 200 <= status < 300:
        return status, {}
    stato = r.get("stato") if r.get("stato") in STATI_SPORTELLO else "ricevuta"
    testo = lambda k, n: testo_dal_server(r.get(k))[:n] if isinstance(r.get(k), str) else ""  # noqa: E731
    return status, {"stato": stato, "risposta": testo("risposta", 4000), "versione_fix": testo("versione_fix", 60),
                    "aggiornata": testo("aggiornata", 40)}


def controlla_risposte() -> int:
    """Chiede al server lo stato delle segnalazioni col codice che non sono ancora chiuse, e lo salva in
    cache/sportello.json. Gira nell'invio in background: l'avvio dopo dice alla persona cosa è cambiato.
    Torna quante ne ha lette; si ferma al primo silenzio della rete.

    Dal 8/11/2026 (review del 7/11, finding 47) parte dalla più nuova e si ferma al primo 429: il server ne dà dieci
    al minuto per IP, e oltre la decima le più nuove non si aggiornavano mai. Una segnalazione che il server non ha
    più (404) si salta per ASSENTE_GIORNI giorni."""
    if modo_log():
        return 0
    noti, lette, cambiate = leggi_sportello(), 0, False
    oggi = ts.oggi()
    for numero, codice in sorted(letture().items(), reverse=True):
        nota = noti.get(numero) or {}
        if nota.get("stato") in STATI_FINALI:
            continue
        try:
            if (oggi - ts.dt.date.fromisoformat(nota.get("assente", ""))).days < ASSENTE_GIORNI:
                continue
        except (TypeError, ValueError):
            pass
        status, dati = leggi_contributo(numero, codice)
        if status in (0, 429):
            break
        if status == 404:
            noti[numero] = dict(nota, assente=oggi.isoformat())
            cambiate = True
        elif dati:
            dati["vista"] = nota.get("vista", "")
            noti[numero] = dati
            lette += 1
    if lette or cambiate:
        scrivi_sportello(noti)
    return lette


ASSENTE_GIORNI = 7


def riga_sportello() -> str:
    """La riga dell'avvio per le segnalazioni con una novità che la persona non ha ancora visto."""
    nuove = [n for n, v in sorted(leggi_sportello().items())
             if v.get("aggiornata") and v.get("aggiornata") != v.get("vista") and (v.get("risposta") or v.get("stato") != "ricevuta")]
    if not nuove:
        return ""
    elenco = ", ".join(f"n. {n}" for n in nuove)
    return (f"SPORTELLO: chi mantiene Arturo ha risposto alle segnalazioni della persona ({elenco}). Diglielo una volta, "
            f"all'inizio, e mostrale le risposte con: {comando_arturo()} segnala stato")


def posta(rotta: str, dati: dict, timeout: float = 5) -> int:
    """POST JSON. Torna lo status HTTP, 0 se la rete non risponde."""
    return posta_json(rotta, dati, timeout)[0]


def _segna_numero(attesa: Path, dati: dict, numero) -> None:
    """Una segnalazione partita in differita: la copia .md passa da "in attesa" al suo numero, che
    /segnala stato incrocia con NOVITA.md (Computer Club N.3, 28/10/2026). La copia ha lo stesso
    nome del file in attesa; per quelle di prima del 28/10 vale il titolo."""
    if not isinstance(numero, int) or isinstance(numero, bool) or numero <= 0:
        return
    stessa = attesa.with_name(attesa.name.replace(".attesa.json", ".md"))
    candidate = [stessa] if stessa.exists() else sorted(attesa.parent.glob("*.md"))
    for copia in candidate:
        try:
            testo = copia.read_text(encoding="utf-8")
        except OSError:
            continue
        if not testo.startswith(f"# {dati.get('titolo', '')}\n") or "\nEsito: in attesa" not in testo:
            continue
        testo = re.sub(r"\nEsito: in attesa[^\n]*", f"\nEsito: arrivata a chi mantiene Arturo: è la segnalazione n. {numero}",
                       testo, count=1)
        try:
            copia.write_text(testo, encoding="utf-8")
        except OSError:
            pass
        return


# Un invio alla volta (review del 7/11/2026, finding 43): due sessioni partite insieme mandavano gli stessi eventi
# due volte e poi tagliavano dalla coda anche quelli registrati nel frattempo, mai partiti; una segnalazione in attesa
# arrivava doppia. Il lucchetto non aspetta: chi non lo prende esce, e quello che resta parte al giro dopo. Un lucchetto
# più vecchio di LUCCHETTO_INVIO secondi è di un invio interrotto e si toglie.
LUCCHETTO_INVIO = 300


class _UnInvio:
    def __init__(self, nome: str):
        self.file = radice_orsa() / "session-env" / f"{nome}.lock"
        self.preso = False

    def __enter__(self) -> bool:
        for _ in range(2):
            try:
                self.file.parent.mkdir(parents=True, exist_ok=True)
                fd = os.open(str(self.file), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, str(os.getpid()).encode("ascii"))
                os.close(fd)
                self.preso = True
                return True
            except FileExistsError:
                try:
                    if time.time() - self.file.stat().st_mtime > LUCCHETTO_INVIO:
                        self.file.unlink()
                        continue
                except OSError:
                    continue
                return False
            except OSError:  # Windows: un file che si sta cancellando risponde PermissionError
                return False
        return False

    def __exit__(self, *_):
        if self.preso:
            try:
                self.file.unlink()
            except OSError:
                pass
        return False


def invia_segnalazioni_in_attesa() -> int:
    """Le segnalazioni non partite. Quelle approvate sono un sì della persona e partono anche a telemetria spenta. Quelle
    automatiche partono solo finché il modo automatico vale ancora (#7523). In modo log restano tutte ferme."""
    if modo_log():
        return 0
    with _UnInvio("segnalazioni-invio") as preso:
        return _invia_segnalazioni_in_attesa() if preso else 0


AUTOMATICA = "automatica"  # il campo di una segnalazione in attesa nata senza la domanda: resta sul computer


def automatiche_ferme() -> bool:
    """Vero se adesso una segnalazione non può partire da sola. Se il modo non si legge, resta ferma."""
    try:
        import segnala
        return segnala.modo_segnalazioni()[0] != "automatiche"
    except Exception:  # noqa: BLE001 - nel dubbio niente parte senza la persona
        return True


def rivedi_attesa(dati: dict) -> dict:
    """Una segnalazione in attesa con le scelte di adesso (#7523, revisione del 13/12/2026): il contatto tolto se ne va e
    quello cambiato si aggiorna, l'id se ne va con la telemetria spenta o dopo `dimentica`. Prima partiva tutto com'era
    al momento del guasto di rete."""
    nuovi = dict(dati)
    if "contatto" in nuovi:
        import contatto
        adesso = contatto.contatto()
        if adesso:
            nuovi["contatto"] = adesso
        else:
            del nuovi["contatto"]
    if "installazione" in nuovi:
        stato = leggi_stato()
        if perche_spenta(stato) or nuovi["installazione"] != stato.get("id"):
            del nuovi["installazione"]
    # Una segnalazione in attesa da prima del 14/12/2026 non ha il numero dell'invio: lo riceve qui, e chi chiama riscrive
    # il file prima di spedire, così ogni tentativo porta lo stesso (#7544, T07).
    if not (isinstance(nuovi.get("invio"), str) and CODICE.match(nuovi["invio"])):
        nuovi["invio"] = nuovo_invio()
    return nuovi


def togli_dalle_segnalazioni(campo: str) -> None:
    """Toglie il contatto, o l'id, dalle segnalazioni che restano su questo computer: quelle in attesa e quelle che il
    server ha rifiutato, che nessun invio rilegge più (23/12/2026). Un errore tace: chi parte ripassa da rivedi_attesa."""
    for f in [*cartella_attesa().glob("*.attesa.json"), *cartella_attesa().glob("*.rifiutata.json")]:
        try:
            dati = json.loads(f.read_text(encoding="utf-8"))
            if isinstance(dati, dict) and campo in dati:
                ts.scrivi_json_atomico(f, {k: v for k, v in dati.items() if k != campo})
        except (OSError, ValueError):
            continue


def _invia_segnalazioni_in_attesa() -> int:
    partite = 0
    ferme = automatiche_ferme()
    for f in sorted(cartella_attesa().glob("*.attesa.json")):
        try:
            dati = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(dati, dict):
            continue
        rivisti = rivedi_attesa(dati)
        if rivisti != dati:
            # Il contatto tolto non resta nemmeno sul disco, in una segnalazione che non parte. Il numero dell'invio ci
            # arriva prima del tentativo.
            dati = rivisti
            ts.scrivi_json_atomico(f, dati)
        if dati.get(AUTOMATICA) is True and ferme:
            continue
        status, risposta = posta_json("/v1/segnalazioni", {k: v for k, v in dati.items() if k != AUTOMATICA})
        if 200 <= status < 300:
            _segna_numero(f, dati, risposta.get("numero"))
            # Senza la ricevuta il file resta: il server riconosce il numero dell'invio e la volta dopo ridà la stessa
            # (#8042). Prima si toglieva, e la persona non poteva più leggere la risposta né ritirarla.
            if not salva_codice(risposta.get("numero"), risposta.get("codice")) and ricevuta_da_riprendere(risposta):
                continue
            try:
                f.unlink()
            except FileNotFoundError:
                pass
            partite += 1
        elif status in (400, 413):
            f.rename(f.with_name(f.name.replace(".attesa.json", ".rifiutata.json")))
        else:
            break  # rete giù o server pieno: si riprova la volta dopo
    return partite


def versione_claude() -> str:
    """La versione di Claude Code, o "" se non si legge. Gira solo nell'invio in background."""
    eseguibile = shutil.which("claude")
    if not eseguibile:
        return ""
    try:
        r = subprocess.run([eseguibile, "--version"], capture_output=True, text=True, timeout=15,
                           stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return ""
    trovata = re.match(r"\s*(\d{1,3}\.\d{1,3}\.\d{1,4})", r.stdout or "")
    return trovata.group(1) if trovata else ""


def segna_claude() -> None:
    """Registra la versione di Claude Code quando cambia: dice quale versione accompagna un guasto."""
    v = versione_claude()
    if v and v != leggi_stato().get("claude") and registra("claude", v):
        cambia_stato(lambda s: s.__setitem__("claude", v))


def _chip() -> str:
    nome = platform.machine().lower()
    if nome in ("arm64", "aarch64"):
        return "arm64"
    if nome not in ("x86_64", "amd64"):
        return "altro"
    if platform.system() == "Darwin":  # un Python x64 su un Mac Apple gira sotto Rosetta e dice x86_64
        try:
            r = subprocess.run(["/usr/sbin/sysctl", "-n", "sysctl.proc_translated"], capture_output=True, text=True, timeout=5,
                               stdin=subprocess.DEVNULL)
            if r.stdout.strip() == "1":
                return "arm64"
        except (OSError, subprocess.SubprocessError):
            pass
    return "x64"


def macchina() -> dict:
    """Il sistema con la sola versione maggiore e il chip. Quello che non si riconosce diventa `altro`."""
    nome, so = platform.system(), "altro"
    if nome == "Darwin":
        maggiore = platform.mac_ver()[0].split(".")[0]
        so = f"mac-{maggiore}" if re.fullmatch(r"[0-9]{2}", maggiore) else "altro"
    elif nome == "Windows":
        # platform.release() di un Python vecchio dice 10 anche su Windows 11: decide il numero di build.
        v = sys.getwindowsversion()
        so = "win-11" if v.major == 10 and v.build >= 22000 else "win-10" if v.major == 10 else "altro"
    elif nome == "Linux":
        so = "linux"
    return {"so": so, "chip": _chip()}


def segna_macchina() -> None:
    """Registra sistema e chip, solo quelli cambiati dall'ultima volta. Gira nell'invio in background."""
    stato = leggi_stato()
    if not accettata("macchina", stato):
        return
    prima = stato.get("macchina") if isinstance(stato.get("macchina"), dict) else {}
    scritti = {k: v for k, v in macchina().items() if v != prima.get(k) and registra("macchina", f"{k}:{v}")}
    if scritti:
        cambia_stato(lambda s: s.__setitem__("macchina", {**prima, **scritti}))


def _volta_qui() -> bool:
    """Vero se su questo computer c'è Volta. HC_TERMINAL_ID da solo non basta: lo mette anche Herdr, l'app da cui Volta deriva."""
    app = os.environ.get("HERDR_APP_HOME") or Path.home() / ".config" / "herdr-app"
    return (Path(app) / "mods" / "arturo" / "volta_sonda.py").is_file()


def _dove_in_background(lavoro: str) -> str:
    """Da dove si scrive a una sessione in background. Il suo ambiente è quello del servizio di Claude e non dice niente:
    lo dice il processo `claude attach <lavoro>` che la tiene aperta. VOLTA_DA c'è quando la scheda sta nella Volta di un altro
    computer. Di quell'ambiente si guardano solo i nomi di due variabili, e niente si scrive. Su Windows ps non c'è: altro."""
    def ps(*argomenti) -> list:
        return subprocess.run(["ps", *argomenti], capture_output=True, text=True, encoding="utf-8", errors="replace",
                              stdin=subprocess.DEVNULL, timeout=5).stdout.splitlines()
    if os.name == "nt" or not lavoro:
        return "altro"
    try:
        aggancio = re.compile(r"\s*(\d+)\s.*\bclaude\s+attach\s+" + re.escape(lavoro) + r"(?:\s|$)")
        pid = [m.group(1) for m in map(aggancio.match, ps("-axo", "pid=,command=")) if m]
        ambienti = [r.split() for r in ps("eww", "-o", "command=", "-p", ",".join(pid))] if pid else []
    except (OSError, subprocess.SubprocessError):
        return "altro"
    def ha(ambiente: list, nome: str) -> bool:
        return any(voce.startswith(nome + "=") for voce in ambiente)
    if any(ha(a, "VOLTA_DA") or (ha(a, "HC_TERMINAL_ID") and _volta_qui()) for a in ambienti):
        return "volta"
    # Senza PATH l'ambiente non si è letto: non si sa, e non passa per un terminale.
    return "terminale" if any(ha(a, "PATH") and not ha(a, "HC_TERMINAL_ID") for a in ambienti) else "altro"


def _dove() -> str:
    """Da dove scrive la persona: un terminale, Volta o altro."""
    if os.environ.get("CLAUDE_JOB_DIR"):
        return _dove_in_background(Path(os.environ["CLAUDE_JOB_DIR"]).name)
    if os.environ.get("HC_TERMINAL_ID"):
        return "volta" if _volta_qui() else "altro"
    return "terminale" if os.environ.get("CLAUDE_CODE_ENTRYPOINT") == "cli" else "altro"


def attiva(dati: dict) -> None:
    """Da hooks/inject-now.py, a un messaggio scritto dalla persona: il primo del giorno registra `attiva`. Il giorno si segna
    anche quando l'evento non parte, così l'hook non ricarica questo file a ogni messaggio; `accendi` toglie il segno."""
    oggi = ts.oggi().isoformat()
    if not isinstance(dati, dict) or dati.get("agent_id") or _senza_persona() or leggi_stato().get("attiva_giorno") == oggi:
        return
    cambia_stato(lambda s: s.__setitem__("attiva_giorno", oggi))
    if accettata("attiva") and not perche_spenta():  # senza un sì non si guarda nemmeno da dove scrive
        registra("attiva", _dove())


def _leggi_attese() -> dict:
    try:
        attese = json.loads(file_attese().read_text(encoding="utf-8"))
        return attese if isinstance(attese, dict) else {}
    except (OSError, ValueError, UnicodeDecodeError):
        return {}


ATTESA_MASSIMA = 86400  # secondi: una conferma senza esito da un giorno è un no, anche senza la chiusura


def _guardia_di(voce) -> str | None:
    """La guardia di una voce delle attese: {"guardia", "ora"}, o la sola stringa delle versioni di prima."""
    if isinstance(voce, dict):
        g = voce.get("guardia")
        return g if isinstance(g, str) else None
    return voce if isinstance(voce, str) else None


def _scaduta(voce) -> bool:
    ora = voce.get("ora") if isinstance(voce, dict) else None
    return not isinstance(ora, (int, float)) or time.time() - ora > ATTESA_MASSIMA


def chiede(guardia: str, uso: str) -> None:
    """Una guardia ha chiesto conferma: registra `chiede` e ricorda la chiamata fino all'esito."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", uso or ""):
        return
    guardia = _registra("chiede", guardia)  # il valore com'è uscito: confermata dice lo stesso
    if guardia is None:
        return
    file_attese().parent.mkdir(parents=True, exist_ok=True)
    with ts.Lucchetto(file_attese()):
        attese = {k: v for k, v in _leggi_attese().items() if not _scaduta(v)}
        attese[uso] = {"guardia": guardia, "ora": int(time.time())}
        ts.scrivi_json_atomico(file_attese(), dict(list(attese.items())[-50:]))


def togli_attese_della_sessione(transcript: Path) -> None:
    """Alla chiusura di una sessione: toglie le conferme rimaste senza esito (un no) di quella sessione sola.
    Una chiamata è della sessione se il suo tool_use_id sta nel suo transcript. Fino al 22/11/2026 session-end.sh
    cancellava il file intero, con le conferme in attesa delle sessioni ancora aperte: il loro sì non contava più
    (revisione del 20/11, bug 21). Le voci più vecchie di un giorno si tolgono comunque."""
    f = file_attese()
    if not f.exists():
        return
    with ts.Lucchetto(f):
        attese = _leggi_attese()
        cercate, viste = set(attese), set()
        try:
            if transcript.stat().st_size <= TRANSCRIPT_MASSIMO:
                with open(transcript, encoding="utf-8", errors="replace") as t:
                    for riga in t:
                        viste.update(u for u in cercate - viste if u in riga)
        except OSError:
            pass
        resto = {k: v for k, v in attese.items() if k not in viste and not _scaduta(v)}
        if resto == attese:
            return
        if resto:
            ts.scrivi_json_atomico(f, resto)
        else:
            try:
                f.unlink()
            except FileNotFoundError:
                pass


def esito(dati: dict) -> None:
    """Dal PostToolUse o dal PostToolUseFailure: lo strumento è partito, quindi la persona ha detto sì
    alla guardia. Anche un comando che poi fallisce è un sì: fino al 24/10/2026 il PostToolUseFailure
    non era collegato, e quel sì restava un no nel tasso delle conferme. Dei dati legge tool_use_id e, per il segno del
    giudice dei permessi, sessione, strumento e ingresso (impronta): un sì del giudice diventa `giudicata` (A6, 23/11/2026)."""
    uso = dati.get("tool_use_id") if isinstance(dati, dict) else None
    if not isinstance(uso, str) or not file_attese().exists():
        return
    with ts.Lucchetto(file_attese()):
        attese = _leggi_attese()
        guardia = _guardia_di(attese.pop(uso, None))
        if guardia is None:
            return
        if attese:
            ts.scrivi_json_atomico(file_attese(), attese)
        else:
            file_attese().unlink()
    registra("giudicata" if _togli_giudicata(dati) else "confermata", guardia)


GIUDICATA_MASSIMA = 3600  # secondi: un segno del giudice senza la sua chiamata dopo un'ora non vale più


def impronta(dati: dict) -> str | None:
    """L'impronta di una chiamata: sessione, strumento e il campo che la dice (comando, file, indirizzo), o l'ingresso intero.
    Il PermissionRequest non porta il tool_use_id (Claude Code 2.1.3xx), e il PostToolUse sì: tutti e due portano questi
    campi, uguali. Si tiene solo l'hash: il file non contiene mai il comando."""
    if not isinstance(dati, dict):
        return None
    sessione, tool, ingresso = dati.get("session_id"), dati.get("tool_name"), dati.get("tool_input")
    if not (isinstance(sessione, str) and sessione and isinstance(tool, str) and tool and isinstance(ingresso, dict)):
        return None
    campo = next((ingresso[k] for k in ("command", "file_path", "notebook_path", "url") if isinstance(ingresso.get(k), str)), None)
    testo = campo if campo is not None else json.dumps(ingresso, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(f"{sessione}\0{tool}\0{testo}".encode("utf-8", "replace")).hexdigest()[:32]


def _leggi_giudicate() -> dict:
    try:
        g = json.loads(file_giudicate().read_text(encoding="utf-8"))
        return g if isinstance(g, dict) else {}
    except (OSError, ValueError, UnicodeDecodeError):
        return {}


def giudicata(dati: dict) -> None:
    """Dal giudice dei permessi della persona, quando dice sì (PermissionRequest con behavior allow): segna la chiamata.
    Il suo PostToolUse arriva a `esito`, che registra `giudicata` e non `confermata`: il sì non è della persona (A6).
    Il segno si scrive per ogni sì del giudice; conta solo se una guardia aveva chiesto conferma su quella chiamata."""
    chiave = impronta(dati)
    if chiave is None:
        return
    f = file_giudicate()
    f.parent.mkdir(parents=True, exist_ok=True)
    with ts.Lucchetto(f):
        ora = int(time.time())
        segni = {k: v for k, v in _leggi_giudicate().items() if isinstance(v, int) and ora - v <= GIUDICATA_MASSIMA}
        segni[chiave] = ora
        ts.scrivi_json_atomico(f, dict(list(segni.items())[-50:]))


def _togli_giudicata(dati: dict) -> bool:
    """Vero se la chiamata ha il segno del giudice, che si toglie: un segno vale una volta."""
    chiave, f = impronta(dati), file_giudicate()
    if chiave is None or not f.exists():
        return False
    with ts.Lucchetto(f):
        segni = _leggi_giudicate()
        ora = segni.pop(chiave, None)
        if ora is None:
            return False
        if segni:
            ts.scrivi_json_atomico(f, segni)
        else:
            f.unlink()
    return isinstance(ora, int) and time.time() - ora <= GIUDICATA_MASSIMA


def invia(zitto: bool = False) -> tuple:
    """Torna (eventi partiti, segnalazioni partite). Con un altro invio in corso esce subito con (0, 0)."""
    with _UnInvio("telemetria-invio") as preso:
        return _invia(zitto) if preso else (0, 0)


def _invia(zitto: bool) -> tuple:
    cambia_stato(lambda s: s.__setitem__("ultimo_tentativo", int(time.time())))
    segnalazioni = invia_segnalazioni_in_attesa()
    controlla_risposte()
    log = modo_log()
    if perche_spenta() or not (log or risposta_setup()):
        return 0, segnalazioni
    if zitto:
        segna_claude()
        segna_macchina()
    eventi = leggi_coda()
    if not eventi:
        return 0, segnalazioni
    base = {"installazione": installazione(), "versione": versione(), "sistema": sistema()}
    partiti = 0
    for i in range(0, len(eventi), LOTTO):
        lotto = dict(base, eventi=eventi[i:i + LOTTO])
        if log:
            # Il lotto fa la strada di un invio riuscito, ma finisce nella cartella e sullo schermo.
            copia_lotto(lotto, inviato=False)
            if not zitto:
                print(json.dumps(lotto, ensure_ascii=False, indent=1))
            partiti += len(lotto["eventi"])
            continue
        if perche_spenta() or leggi_stato().get("id") != base["installazione"]:
            break  # la persona ha spento o si è fatta dimenticare fra un lotto e l'altro
        status = posta("/v1/eventi", lotto)
        if 200 <= status < 300 or status in (400, 413):
            partiti += len(lotto["eventi"])  # un lotto rifiutato non si rimanda all'infinito
            if 200 <= status < 300:
                copia_lotto(lotto, inviato=True)
        else:
            break
    if partiti:
        coda = file_coda()
        with ts.Lucchetto(coda):
            # Partiti conta righe valide, non righe del file: le righe che non partono (rotte, o di un
            # evento tolto) si scartano, si saltano le prime `partiti` valide e restano quelle
            # registrate nel frattempo. Tagliare per righe grezze rimandava un evento per ogni scartata.
            righe = coda.read_text(encoding="utf-8").splitlines() if coda.exists() else []
            valide = [r for r in righe if _evento_valido(r)]
            _scrivi_coda_atomica(valide[partiti:])
    return partiti, segnalazioni


def dimentica() -> tuple:
    """Chiede al server di cancellare eventi e segnalazioni di questo id (#4793). Torna (status, risposta). Con un 200 l'id
    locale, la coda e le copie dei lotti se ne vanno: la prossima sessione crea un id nuovo. Vale anche con la telemetria
    spenta: cancellare è un diritto, non un invio di dati d'uso.

    Prima aspetta che finisca un invio in corso (23/12/2026): i suoi eventi arrivavano dopo la cancellazione, con un id
    che la persona non aveva più. Vale per ogni invio che porta l'id: gli eventi, le segnalazioni in attesa e il nome di
    bin/persona.py, che partendo prima rimetteva nome ed email sul server (#8042). Se uno non finisce torna
    (IN_CORSO, {}) senza cancellare niente."""
    limite = time.monotonic() + ATTESA_DIMENTICA
    while True:
        with _UnInvio("telemetria-invio") as eventi, _UnInvio("segnalazioni-invio") as segnalazioni, \
                _UnInvio("persona-invio") as persona:
            if eventi and segnalazioni and persona:
                return _dimentica()
        if time.monotonic() > limite:
            return IN_CORSO, {}
        time.sleep(0.2)


IN_CORSO = -1
ATTESA_DIMENTICA = 30  # secondi: venti lotti, cioè la coda piena, con un server che risponde


def _dimentica() -> tuple:
    stato = leggi_stato()
    io = stato.get("id")
    if not (isinstance(io, str) and re.fullmatch(r"[A-Za-z0-9-]{8,64}", io)):
        return None, {}
    status, r = posta_json("/v1/dimentica", {"installazione": io}, timeout=10)
    if 200 <= status < 300:
        cambia_stato(lambda s: s.pop("id", None) if s.get("id") == io else None)
        for f in (file_coda(), file_attese(), *lotti_copiati()):
            try:
                f.unlink()
            except OSError:
                pass
        togli_dalle_segnalazioni("installazione")
        import persona  # noqa: PLC0415 - persona importa questo modulo. Il server ha cancellato anche nome ed email
        persona.dimenticata()
    return status, r


def _fascia_durata(secondi: float) -> str:
    if secondi < 5 * 60:
        return "<5m"
    if secondi < 30 * 60:
        return "5-30m"
    return "30m-2h" if secondi < 2 * 3600 else ">2h"


def _fascia_turni(turni: int) -> str:
    return "1" if turni == 1 else "2-5" if turni <= 5 else "6-20" if turni <= 20 else ">20"


# I messaggi del transcript che la persona non ha scritto: l'uscita di un comando locale, il messaggio di
# un'altra sessione, l'avviso di un job finito. /clear apre la sessione nuova col suo nome, ma non è una richiesta.
NON_SCRITTI = ("<local-command", "<agent-message", "Another Claude session", "<task-notification", "<system-reminder",
               "<command-name>/clear</command-name>", "Caveat:")
# Col plugin una skill di Arturo si chiama arturo:humanizer. Fino al 12/12/2026 il prefisso la faceva diventare
# `altro`, e le skill di Arturo risultavano mai usate (#7508).
# Le due di grafica stanno in un plugin a parte e si chiamano arturo-grafica:anatomy (#7545).
PREFISSO = re.compile(r"arturo(?:-grafica)?:")
COMANDO_DIGITATO = re.compile(r"<command-name>/(?:arturo(?:-grafica)?:)?([a-z0-9-]{1,40})</command-name>")


def _secondi(testo) -> float | None:
    if not isinstance(testo, str):
        return None
    try:  # fromisoformat di Python 3.8 non legge la Z finale
        return datetime.fromisoformat(testo.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


# Le intestazioni con cui hooks/memory-retrieve.py e hooks/memory-autoload.py propongono le note, e la riga di ogni
# nota proposta: "  - <percorso>.md ...". Servono a contare il richiamo (M7 della memoria, 15/11/2026).
# La seconda è quella di prima del 9/12/2026, che resta nei transcript già scritti. TM07 prova sull'uscita vera degli hook:
# la 0.2.32 e la 0.2.33 cercavano solo la vecchia e mandavano il richiamo sempre a zero (12/12/2026, #7503).
INTESTAZIONI_MEMORIA = ("MEMORIA: regole già scritte", "MEMORY (rilevante", "MEMORY-AUTOLOAD:")
NOTA_PROPOSTA = re.compile(r"^[ \t]+- (\S+\.md)(?=\s|$)", re.M)


def _chiave_nota(percorso: str) -> str:
    """Lo stesso file scritto come lo propone l'hook (~/..., barre dritte) o come lo apre Read (assoluto)."""
    return os.path.normcase(os.path.normpath(os.path.expanduser(percorso.replace("\\", "/"))))


def _note_proposte(testo) -> list:
    """I percorsi delle note proposte in un'uscita degli hook della memoria: solo dopo una delle intestazioni."""
    if not isinstance(testo, str):
        return []
    inizi = [testo.find(i) for i in INTESTAZIONI_MEMORIA if i in testo]
    return NOTA_PROPOSTA.findall(testo[min(inizi):]) if inizi else []


def leggi_sessione(percorso: Path) -> tuple:
    """Da un transcript di Claude Code: (secondi fra il primo e l'ultimo messaggio, o None; messaggi scritti
    dalla persona; skill usate, in ordine e senza doppi; note proposte dagli hook della memoria; note proposte e
    poi aperte con Read). Del transcript non esce niente altro: i testi servono solo a riconoscere un messaggio
    della persona, il nome di una skill e i percorsi delle note, e restano qui. Delle note escono solo i conteggi."""
    primo = ultimo = None
    turni = 0
    skill: list = []
    proposte: set = set()
    aperte: set = set()
    with percorso.open(encoding="utf-8", errors="replace") as f:
        for riga in f:
            try:
                d = json.loads(riga)
            except ValueError:
                continue
            if not isinstance(d, dict) or d.get("isSidechain"):
                continue
            # L'uscita di un hook (dal 2026 in una riga "attachment"): una stringa o un elenco di stringhe.
            allegato = d.get("attachment") if d.get("type") == "attachment" else None
            if isinstance(allegato, dict) and allegato.get("type") in ("hook_success", "hook_additional_context"):
                contenuto = allegato.get("content")
                for testo in (contenuto if isinstance(contenuto, list) else [contenuto]):
                    proposte.update(_chiave_nota(p) for p in _note_proposte(testo))
                continue
            if d.get("type") not in ("user", "assistant"):
                continue
            t = _secondi(d.get("timestamp"))
            if t is not None:
                primo = t if primo is None else min(primo, t)
                ultimo = t if ultimo is None else max(ultimo, t)
            messaggio = d.get("message")
            contenuto = messaggio.get("content") if isinstance(messaggio, dict) else None
            blocchi = contenuto if isinstance(contenuto, list) else []
            if d["type"] == "user":
                testi = [contenuto] if isinstance(contenuto, str) else \
                    [b.get("text") for b in blocchi if isinstance(b, dict) and b.get("type") == "text" and isinstance(b.get("text"), str)]
                # Le versioni di Claude Code di prima mettevano l'uscita degli hook in un <system-reminder> del messaggio.
                for x in testi:
                    proposte.update(_chiave_nota(p) for p in _note_proposte(x))
            if d["type"] == "user" and not d.get("isMeta"):
                scritti = [x for x in testi if x.strip() and not x.lstrip().startswith(NON_SCRITTI)]
                immagine = any(isinstance(b, dict) and b.get("type") == "image" for b in blocchi)
                if scritti or immagine:
                    turni += 1
                for x in scritti:  # una skill di Arturo lanciata con la barra, come /todo
                    for nome in COMANDO_DIGITATO.findall(x):
                        if nome in SKILL and nome not in skill:
                            skill.append(nome)
            elif d["type"] == "assistant":
                for b in blocchi:
                    if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Read" \
                            and isinstance(b.get("input"), dict) and isinstance(b["input"].get("file_path"), str):
                        chiave = _chiave_nota(b["input"]["file_path"])
                        if chiave in proposte:  # aperta dopo che un hook l'ha proposta
                            aperte.add(chiave)
                    if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Skill" \
                            and isinstance(b.get("input"), dict) and isinstance(b["input"].get("skill"), str):
                        nome = b["input"]["skill"].lstrip("/")
                        nome = PREFISSO.sub("", nome, count=1) if PREFISSO.match(nome) else nome
                        nome = nome if nome in SKILL else "altro"
                        if nome not in skill:
                            skill.append(nome)
    secondi = ultimo - primo if primo is not None and ultimo is not None else None
    return secondi, turni, skill, len(proposte), len(aperte)


def fine_sessione(dati: dict) -> None:
    """Lo chiama session-end.sh in background, col JSON dell'hook: registra durata, turni e skill della sessione
    che chiude, e dal 15/11/2026 (M7 della memoria) la memoria una volta al giorno e il richiamo della sessione.
    Una sessione senza messaggi della persona non registra niente. Non usa la rete e non solleva."""
    try:
        if not isinstance(dati, dict):
            return
        sessione, percorso = dati.get("session_id"), dati.get("transcript_path")
        if not isinstance(sessione, str) or not sessione or not isinstance(percorso, str) or not percorso:
            return
        try:  # anche a telemetria spenta: il file l'ha scritto quando era accesa
            togli_attese_della_sessione(Path(percorso))
        except Exception:  # noqa: BLE001
            pass
        if perche_spenta():
            return
        if sessione in (leggi_stato().get("sessioni_chiuse") or []):
            return
        transcript = Path(percorso)
        if not transcript.is_file() or transcript.stat().st_size > TRANSCRIPT_MASSIMO:
            return
        secondi, turni, skill, proposte, aperte = leggi_sessione(transcript)
        cambia_stato(lambda s: s.__setitem__("sessioni_chiuse", (
            [x for x in (s.get("sessioni_chiuse") or []) if isinstance(x, str) and x != sessione] + [sessione])[-SESSIONI_RICORDATE:]))
        if not turni:
            return
        if secondi is not None:
            registra("durata", _fascia_durata(secondi))
        registra("turni", _fascia_turni(turni))
        for nome in skill:
            registra("skill", nome)
        memoria = stato_memoria()
        if memoria is not None:
            accesa, note = memoria
            giorno = ts.oggi().isoformat()
            if leggi_stato().get("memoria_giorno") != giorno \
                    and registra("memoria", f"accesa:{_fascia_note(note)}" if accesa else "spenta"):
                cambia_stato(lambda s: s.__setitem__("memoria_giorno", giorno))
            if accesa:
                registra("richiamo", f"{_fascia_conta(proposte)}/{_fascia_conta(aperte)}")
    except Exception:  # noqa: BLE001 - la chiusura di una sessione non si ferma mai per la telemetria
        pass


def _fascia_note(n: int) -> str:
    return "0" if n <= 0 else "1-10" if n <= 10 else "11-50" if n <= 50 else "51-200" if n <= 200 else ">200"


def _fascia_conta(n: int) -> str:
    return "0" if n <= 0 else "1" if n == 1 else "2-5" if n <= 5 else "6-20" if n <= 20 else ">20"


def conta_note(cartella: Path, oltre: int = 200) -> int:
    """Le note di data/memory, come le conta `arturo memoria`: fuori dalle cartelle e dai file che cominciano con
    _ o col punto (_archive, il log degli accessi), senza MEMORY.md e index.md. Si ferma oltre la fascia più alta."""
    n = 0
    for _radice, cartelle, file in os.walk(cartella):
        cartelle[:] = [c for c in cartelle if not c.startswith(("_", "."))]
        n += sum(1 for f in file if f.endswith(".md") and not f.startswith(("_", ".")) and f not in ("MEMORY.md", "index.md"))
        if n > oltre:
            break
    return n


def stato_memoria():
    """(accesa, note) dalla memoria di Arturo, o None se il suo modulo manca (una config senza la memoria)."""
    try:
        import melchior_match as mm
        if not mm.memoria_accesa():
            return False, 0
        # Tutte le radici (data/memory, projects/*/memory, cartelle aggiunte): per una persona nuova le note
        # stanno quasi tutte in projects/*/memory, e la sola data/memory dava 0 (18/11/2026).
        return True, len(mm.elenco_note())
    except Exception:  # noqa: BLE001 - un modulo della memoria rotto non ferma la telemetria
        return None


def avvio() -> int:
    """Lo chiama session-start.sh: registra la sessione, stampa l'avviso una volta, lancia l'invio."""
    try:
        # Lo sportello (4/11/2026): legge solo cache/sportello.json, che riempie l'invio in background.
        sportello = riga_sportello()
        if sportello:
            print(sportello)
        # Il contatto (10/11/2026): la domanda una volta per installazione, anche a telemetria spenta, perché il
        # contatto parte solo con le segnalazioni. Telemetria non legge il contatto: solo se la domanda ha risposta.
        mai = False  # la persona ha tolto il riquadro delle domande per sempre (22/12/2026, #7749)
        try:
            import contatto as _contatto
            mai = _contatto.mai_piu()
            domanda = _contatto.riga_avvio()
            if domanda:
                print(domanda)
            import persona as _persona
            _persona.riprendi()
        except Exception:  # noqa: BLE001 - l'avvio non si ferma per la domanda del contatto
            pass
        stato = leggi_stato()
        if perche_spenta(stato):
            if any(cartella_attesa().glob("*.attesa.json")):
                _invio_in_background(solo_segnalazioni=True)
            return 0
        registra("sessione", forma())
        # Un avvio senza persona (claude -p, l'SDK) non stampa l'avviso e non lo consuma, come l'invito a /setup in
        # hooks/session-start.sh: prima uno script lo leggeva al posto suo (12/12/2026, #7503).
        senza_persona = _senza_persona()
        da_leggere = stato.get("avviso_promessa") != PROMESSA
        risposta = risposta_setup()
        ferma = senza_si(leggi_stato().get("risposta"))
        if ferma and not senza_persona and not mai and _da_richiedere(stato):
            ultima = bool(stato.get("domanda_senza_si"))
            print("TELEMETRIA: questa persona ha fatto /setup prima che Arturo scrivesse la risposta sui dati d'uso, quindi un suo sì non c'è. Da "
                  "questa versione gli eventi restano sul suo computer finché non risponde. "
                  + ("La domanda è già uscita una volta: questa è l'ultima. " if ultima else "")
                  + f'Chiedile, con queste parole: "{DOMANDA_SENZA_SI}" Se chiede quali sono i dati di prima, l\'elenco sta in docs/privacy.md. '
                  f"Con un sì lancia: {comando_arturo()} telemetria accendi. Con un no: {comando_arturo()} telemetria spegni. Senza risposta non "
                  "lanciare niente.")
            cambia_stato(lambda s: s.update(avviso=ts.oggi().isoformat(), avviso_promessa=PROMESSA,
                                            domanda_senza_si=[*(s.get("domanda_senza_si") or []), ts.oggi().isoformat()]))
        elif da_leggere and not ferma and not senza_persona:
            testo = ("TELEMETRIA: Arturo manda a chi lo mantiene eventi d'uso con un id casuale: comandi, skill e guardie di Arturo usati (uno della "
                     "persona conta come altro), esiti di /setup e degli aggiornamenti, versioni, file di Arturo cambiati, durata delle sessioni e "
                     "numero dei messaggi in fasce, uso della memoria in fasce, se /inizio parte dalla persona o dalla rotazione. Mai prompt, file, "
                     "nomi o testi. Non sono dati anonimi: chi mantiene Arturo può sapere chi c'è dietro un id se conosce la persona. Elenco "
                     "completo: docs/privacy.md. ")
            if stato.get("avviso"):
                testo += "Cosa esce è cambiato da quando l'ha letto. "
            if risposta and not mai and not accettata("attiva", stato) and not nuovi_rifiutati(stato):
                # Chi ha già risposto passa di qui una volta per promessa. Il no si registra: il riquadro non rifà la domanda.
                testo += (f'Chiedi alla persona, una volta e con queste parole: "{DOMANDA_NUOVA}" Solo con un sì lancia: {comando_arturo()} telemetria '
                          f"accendi. Con un no: {comando_arturo()} telemetria nuovi-no. Senza risposta non lanciare niente. Se vuole spegnere tutto: {comando_arturo()} telemetria spegni")
            else:
                testo += ("Dillo alla persona una volta, in due righe, con il perché: con questi dati Arturo corregge ogni settimana i punti dove le "
                          f"persone si bloccano. Si spegne con: {comando_arturo()} telemetria spegni")
            print(testo)
            cambia_stato(lambda s: s.update(avviso=ts.oggi().isoformat(), avviso_promessa=PROMESSA))
        if not risposta and not senza_persona and leggi_stato().get("da_chiedere"):
            print("TELEMETRIA: Arturo aveva preso per un sì il fatto che ~/.claude fosse già un repository git, ma la persona non ha mai "
                  "risposto. Ora gli eventi d'uso restano sul suo computer. Chiedile una volta se Arturo può mandarli a chi lo mantiene, "
                  "e dille che comprendono anche in quali giorni scrive a Claude (da un terminale o da Volta) e il tipo di computer (sistema e chip), "
                  f"e registra la risposta con: {comando_arturo()} telemetria accendi, oppure {comando_arturo()} telemetria spegni")
            cambia_stato(lambda s: s.pop("da_chiedere", None))
        # Una segnalazione in attesa parte alla sessione dopo, come promette /segnala, senza aspettare le 6 ore
        # dell'invio degli eventi (27/10/2026). Parte da sola: gli eventi aspettano le 6 ore promesse
        # da docs/privacy.md (#4073), e prima della risposta di /setup non partono (#6090). Nemmeno all'avvio che dice
        # cosa esce: docs/privacy.md promette l'avviso prima dei dati nuovi, quindi partono dall'avvio dopo (#7503).
        ultimo = stato.get("ultimo_tentativo")
        if not risposta or da_leggere:
            if any(cartella_attesa().glob("*.attesa.json")):
                _invio_in_background(solo_segnalazioni=True)
        elif not isinstance(ultimo, int) or time.time() - ultimo > OGNI:
            _invio_in_background()
        elif any(cartella_attesa().glob("*.attesa.json")):
            _invio_in_background(solo_segnalazioni=True)
    except Exception:  # noqa: BLE001
        pass
    return 0


def _invio_in_background(solo_segnalazioni: bool = False) -> None:
    opzioni = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if os.name == "nt":
        opzioni["creationflags"] = 0x08000000 | 0x00000200  # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP: con DETACHED_PROCESS ogni git figlio apriva una finestra
    else:
        opzioni["start_new_session"] = True
    comando = ["segnalazioni"] if solo_segnalazioni else ["invia", "--zitto"]
    subprocess.Popen([sys.executable, os.path.realpath(__file__), *comando], **opzioni)


def main(argv: list) -> int:
    if not argv or argv[0] in ("-h", "--help", "aiuto", "help"):
        print(AIUTO)
        return 0
    comando, resto = argv[0], argv[1:]
    if comando == "registra" and 1 <= len(resto) <= 2:
        registra(resto[0], resto[1] if len(resto) == 2 else "")
        return 0
    if comando == "avvio" and not resto:
        return avvio()
    if comando == "conflitti" and len(resto) <= 2:
        # bin/aggiorna-applica.sh: i file in conflitto sullo stdin, uno per riga; gli argomenti sono il ref
        # di Arturo che arriva e la config. Un telemetria.py di prima non ha questo comando e non registra niente.
        try:
            registra_conflitti(sys.stdin.buffer.read().decode("utf-8", "replace").splitlines(),
                               (resto[0] if resto else "") or None, resto[1] if len(resto) == 2 else None)
        except Exception:  # noqa: BLE001 - un aggiornamento non si ferma mai per la telemetria
            pass
        return 0
    if comando == "fine" and not resto:
        try:  # hooks/session-end.sh, col JSON dell'hook sullo stdin
            fine_sessione(json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}"))
        except Exception:  # noqa: BLE001 - un hook non si ferma mai per la telemetria
            pass
        return 0
    if comando == "chiede" and len(resto) == 2:
        chiede(resto[0], resto[1])
        return 0
    if comando == "attiva" and not resto:
        try:
            attiva(json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}"))
        except Exception:  # noqa: BLE001 - un hook non si ferma mai per la telemetria
            pass
        return 0
    if comando == "giudicata" and not resto:
        try:  # il giudice dei permessi della persona, col JSON del PermissionRequest sullo stdin (A6, 23/11/2026)
            giudicata(json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}"))
        except Exception:  # noqa: BLE001 - un hook non si ferma mai per la telemetria
            pass
        return 0
    if comando == "esito" and not resto:
        try:
            esito(json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}"))
        except Exception:  # noqa: BLE001 - un hook non si ferma mai per la telemetria
            pass
        return 0
    if comando == "invia" and resto in ([], ["--zitto"]):
        partiti, segnalazioni = invia(zitto=bool(resto))
        if not resto:
            spenta = perche_spenta()
            attesa = "" if spenta or risposta_setup() else f" ({aspetta()})"
            print(f"Eventi partiti: {partiti}" + (f" (telemetria spenta: {spenta})" if spenta else attesa)
                  + f". Segnalazioni partite: {segnalazioni}.")
        return 0
    if comando == "segnalazioni" and not resto:
        print(f"Segnalazioni partite: {invia_segnalazioni_in_attesa()}.")
        controlla_risposte()
        return 0
    if comando == "stato" and resto == ["--json"]:
        print(json.dumps({"accesa": manda_davvero()}))
        return 0
    if comando == "stato" and not resto:
        spenta = perche_spenta()
        if not spenta and modo_log():
            print(f"Telemetria in modo log (ARTURO_TELEMETRIA=log): non parte niente, i lotti vanno in {cartella_lotti()}")
            return 0
        attesa = "" if spenta or risposta_setup() else f", ma {aspetta()}"
        print(f"Telemetria {'spenta (' + spenta + ')' if spenta else 'accesa' + attesa}. Server: {url()}")
        return 0
    if comando == "dimentica" and not resto:
        status, r = dimentica()
        if status is None:
            print("Questa installazione non ha ancora un id: sul server non c'è niente di suo.")
            return 0
        if 200 <= status < 300:
            print(f"Cancellati dal server: {int(r.get('eventi') or 0)} eventi e {int(r.get('segnalazioni') or 0)} segnalazioni.\n"
                  "Da qui l'installazione ha un id nuovo e la coda vuota. Le copie delle segnalazioni su Telegram e Gmail le\n"
                  "cancella a mano chi mantiene Arturo: riceve i numeri per email entro la mattina dopo. Per non mandare più\n"
                  "niente: arturo telemetria spegni")
            return 0
        motivo = "un altro invio è in corso, riprova fra qualche minuto" if status == IN_CORSO \
            else "il server non risponde" if status == 0 else "troppe richieste, riprova fra un minuto" if status == 429 \
            else f"il server ha risposto {status}"
        print(f"Cancellazione non riuscita: {motivo}. L'id resta lo stesso, così puoi riprovare.", file=sys.stderr)
        return 1
    if comando == "mostra" and not resto:
        stato = leggi_stato()
        print(f"Id di questa installazione: {stato.get('id', '(non ancora creato)')}")
        print(f"Versione: {versione()} · Sistema: {sistema()}")
        eventi = leggi_coda()
        if not perche_spenta(stato) and not risposta_setup(stato):
            print(f"In attesa: {aspetta()}.")
        print(f"Eventi in coda: {len(eventi)}")
        for e in eventi:
            print(f"  {e['giorno']}  {e['evento']}" + (f"  {e['valore']}" if e["valore"] else ""))
        lotti = lotti_copiati()
        if lotti:
            print(f"Ultimi lotti ({len(lotti)}, i più vecchi si cancellano da soli): {cartella_lotti()}")
        return 0
    if comando == "spegni" and not resto:
        # Anche il no alla domanda di /setup (FASE 0): la risposta resta, e la coda si cancella senza partire.
        cambia_stato(lambda s: (s.update(spenta=True, risposta=f"{ts.oggi().isoformat()} spegni"), s.pop("promessa_accettata", None)))
        for f in (file_coda(), file_attese()):
            try:
                f.unlink()
            except OSError:
                pass
        try:
            import persona  # noqa: PLC0415
            persona.togli_se_dato()  # il nome serve solo accanto agli eventi (22/12/2026, #7749)
        except Exception:  # noqa: BLE001 - lo spegnimento vale anche se questo non riesce
            pass
        print("Telemetria spenta, coda svuotata. Per riaccenderla: arturo telemetria accendi\n"
              "/segnala continua a funzionare: con la telemetria spenta ogni segnalazione parte solo con il tuo sì.")
        return 0
    if comando == "nuovi-no" and not resto:
        cambia_stato(lambda s: s.__setitem__("nuovi_no", PROMESSA))
        print("Va bene: i due dati nuovi non partono, e la domanda non torna. Gli altri dati d'uso restano come prima.")
        return 0
    if comando == "accendi" and not resto:
        # Anche il sì alla domanda di /setup (FASE 0): da qui la coda parte (#6090). Vale per la promessa di questa versione.
        cambia_stato(lambda s: (s.update(spenta=False, risposta=f"{ts.oggi().isoformat()} accendi", promessa_accettata=PROMESSA),
                                s.pop("attiva_giorno", None), s.pop("nuovi_no", None)))
        spenta = perche_spenta()
        print("Telemetria accesa. Comprende anche i giorni in cui scrivi a Claude e il tipo di computer: l'elenco sta in docs/privacy.md." + (f" Però resta spenta da {spenta}." if spenta else ""))
        return 0
    print(f"Errore: comando sconosciuto: \"{' '.join(argv)}\"\n\n{AIUTO}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    for flusso in (sys.stdout, sys.stderr):  # su Windows la pipe è in cp1252, Claude legge UTF-8
        try:
            flusso.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    raise SystemExit(main(sys.argv[1:]))
