#!/usr/bin/env python3
"""La sessione continua da sola quando il passo dopo è di Claude (Stop, 24/11/2026).

Il 24/11/2026 una sessione ha chiuso il turno con "il prossimo passo è mio" e si è fermata: la persona ha
dovuto scrivere "procedi". La regola (un passo reversibile di Claude si esegue nello stesso turno) era solo
testo. Questo hook la fa valere: su Stop legge l'ultimo testo di Claude (fine_turno.py, comune con
carta-sessione.py) e, se la fine dice che il passo è di Claude, risponde con decision "block". Claude Code
allora non chiude il turno e passa il motivo a Claude, che esegue il passo.

Continua solo se, nelle ultime FINESTRA battute:
- c'è una frase del passo mio (PASSO_MIO): "il prossimo passo è mio", "il passo dopo è mio",
  "Prossimo passo: ... (io)", "Prossimo passo: io ...", "Prossimo passo: ... faccio io";
- e non c'è una domanda (chiede() di fine_turno.py, la regola della Coda di Volta);
- né un rinvio (RINVIO: "quando finisce", "appena", "alla prossima", "domani", "dal 25/11");
- né una parola di freno (FRENO: conferma, password, 2FA, OTP, invio, pagamento, firma, sblocco, una
  riga con un comando `! `);
- né la rotazione (una riga "ruoto:", "ruoto adesso", "dopo la rotazione", o il tool ruota chiamato
  nel turno), perché la rotazione ha già il suo giro.
Senza PASSO_MIO l'hook guarda solo la chiusura del turno (#6403, chiusura()): un passo di Claude passato alla
persona, il via chiesto per un lavoro di Claude, un controllo promesso a un'ora senza un richiamo armato nel
turno. Ognuna dà un block col suo motivo una volta sola: col secondo Stop (stop_hook_active) tace, perché un hook
Stop che blocca ogni turno chiude la sessione in un giro infinito (errore-comune-impeccable-stop-hook-blocca-turni).

La scelta fra proposte (#7987, 29/12/2026, scelta()) è la quarta forma, solo per chi usa Volta: la chiusura chiede di
scegliere fra almeno tre proposte e nel turno nessuno le ha messe nel pannello laterale. Il block fa scrivere la scheda
a Claude, che conosce le proposte: nel caso di partenza stavano solo in un documento. La regola scritta
(shared/scelta-elenco.md) c'era già e la sessione non l'aveva seguita. Agisce anche con ARTURO_CONTINUA=ombra: l'ombra
misura le altre forme, che fermavano spesso a torto; questa e la lista sono misurate sui transcript e la persona le ha chieste.

La lista chiesta (#7990, 29/12/2026, lista()) è la quinta forma, sempre e solo per chi usa Volta: la persona ha chiesto
una lista ("dammi 5 idee", "elencami") e la risposta ha almeno tre voci che il pannello non mostra. Da oggi vale anche la
domanda al singolare ("quale vuoi?"). Mai a ogni elenco: sarebbero 95 al giorno, contro due.

Le deleghe (#7535, 14/12/2026, delega()): un comando da lanciare, l'apertura o la chiusura di una sessione, l'unione di
una PR lasciati alla persona senza un motivo. Per ora si misurano e basta: una riga "ombra-delega-<forma>" nel registro,
mai un block, qualunque sia ARTURO_CONTINUA (con 0 l'hook è spento). Un permesso negato nel turno, un blocco nominato
nel testo, un freno o una domanda non sono una delega.

Due silenzi (#7535, 25/12/2026), misurati su 17 turni che in ombra avrebbe fermato, dal 9 al 24/12: due erano giusti.
Il passo mio, il via e il rinvio tacciono se la persona ha chiuso la sessione con /fine nel turno (chiusa_con_fine()): il
passo è della sessione dopo. Tacciono anche se un comando o un agente in background è ancora vivo (lavoro_vivo()): il
turno riparte da solo quando finisce. Un passo passato alla persona blocca lo stesso.

Il passo passato alla persona blocca anche con ARTURO_CONTINUA=ombra (#8082, 31/12/2026). Il 25/12 "scrivi **/clear**" è
finito solo nel registro, e il 26/12 "scrivi tu, qui sul Mac, **/clear**" non è stato visto. Sulle chiusure di 40
giorni (2178 sessioni) la forma scatta quattro volte: tre giuste, e una con una domanda in fondo, dove ora tace.

Un commit o un push che il CLAUDE.md della persona o del progetto vuole dopo un ok (commit_a_richiesta(), 11/12/2026,
segnalazione n. 141) è un freno: né il passo mio né il via chiesto danno un block.

Tetto: al massimo TETTO continuazioni di fila senza un messaggio della persona. Il conto sta in
<CLAUDE_CONFIG_DIR o ~/.claude>/cache/continua/<sessione>, e `hub.py prompt` lo azzera (azzera()). Anche
con stop_hook_active vero (Claude sta già continuando per un hook Stop) il giro conta verso il tetto.
Ogni block e ogni tetto raggiunto lasciano una riga in cache/continua/registro.jsonl, tenuto sotto
REGISTRO_TETTO byte.

Lo stato verso Herdr (25/11/2026, #6594): fino a 0.2.25 un hook Stop a parte (`herdr-stato.sh done`) girava in
parallelo a questo e segnava fatto anche il turno che questo hook faceva continuare. Ora lo stato di fine
turno lo manda solo questo hook, dopo la decisione: "working" se continua, "done" in ogni altro caso, anche
con l'hook spento o rotto. Fuori da Herdr (HC_TERMINAL_ID vuoto) non parte nessun processo. Dal 1/12/2026
(#7037) anche un turno che finisce con lavoro in background vivo (un comando con run_in_background, un
Monitor) manda "working": prima Volta diceva "Aspetta un comando" mentre la shell girava (in_volo()).

Dopo, se il turno finisce, guarda le guardie della persona sulla risposta (#7526, guardie_persona()), anche con
ARTURO_CONTINUA=0.

Si spegne con ARTURO_CONTINUA=0. Con ARTURO_CONTINUA=ombra blocca solo il passo passato alla persona, la scelta e la
lista (ANCHE_IN_OMBRA), e per il resto scrive nel registro "ombra-<esito>"
per ogni turno che avrebbe fatto continuare: misura se l'hook serve (snellimento, 9/12/2026). Non gira dentro
la chiamata al modello di titolo-sessione.py (ARTURO_TITOLO_FIGLIO), dove tace anche verso Herdr. Ogni errore: exit 0 in silenzio. Solo libreria standard,
Python 3.8+. Banco: tests/test_continua.py (CN01-CN19).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from fine_turno import CODA, busta, chiede, testo_del_turno, testo_di  # noqa: E402
from radici import radice_orsa  # noqa: E402

FINESTRA = 300       # battute dal fondo del testo
TETTO = 3            # continuazioni di fila senza un messaggio della persona
REGISTRO_TETTO = 200_000
MOTIVO = ("Il passo dopo è tuo e reversibile: eseguilo ora, nello stesso turno. "
          "Se tocca un freno, fermati e dillo.")

PASSO_MIO = [
    re.compile(r"\b(?:il\s+)?prossimo\s+passo\s+(?:è|e'|resta)\s+mio\b", re.I),
    re.compile(r"\b(?:il\s+)?passo\s+dopo\s+(?:è|e'|resta)\s+mio\b", re.I),
    re.compile(r"\bprossimo\s+passo\b[^\n]{0,200}\((?:io|faccio\s+io|mio)\)", re.I),
    re.compile(r"\bprossimo\s+passo\s*:\s*(?:[*_]+\s*)?io\b", re.I),
    re.compile(r"\bprossimo\s+passo\b[^\n]{0,200}(?<!\bnon )(?<!\bnon lo )\bfaccio\s+io\b", re.I),
]
FRENO = [
    re.compile(r"\bconferm\w*|\bpassword\b|\b2FA\b|\bOTP\b|\bsblocc\w*|\bfren[oi]\b", re.I),
    re.compile(r"\binvi(?:o|are|arla|arlo|arle|arli|ata|ato|ate|ati|a|i)\b|\bpagament\w*|\bpaga(?:re)?\b|\bfirm(?:a|are|arla|arlo)\b", re.I),
    re.compile(r"^\s*`?!\s*\S", re.M),
    re.compile(r"\btuo\s+(?:via|ok|s[iì])\b|\bsenza\s+il\s+tuo\b", re.I),
]
# Un passo mio ma per dopo, nella riga stessa del passo: "quando finisce", "appena è accesa", "alla prossima
# apertura", "dal 25/11". Sui transcript del 17-24/11 erano cinque block su dieci: continuare lì fa provare
# adesso un passo che aspetta altro.
RINVIO = re.compile(r"\bquando\b|\bappena\b|\balla\s+prossima\b|\bla\s+prossima\s+volta\b|\bdomani\b|\bdomattina\b|\bstasera\b|\bstanotte\b"
                    r"|\bpiù\s+tardi\b|\b(?:dal|dopo\s+il|entro\s+il)\s+\d", re.I)
# La rotazione ha già il suo giro: una riga "ruoto:", e anche "ruoto adesso", "dopo la rotazione", "riparte
# da sola col contesto pulito". Sui transcript del 17-24/11 sei block su otto cadevano su turni così, e
# continuare lì toglie il /clear che la rotazione ha appena armato.
RUOTO = re.compile(r"^\s*(?:\W\s*)?ruoto:|\bruot(?:o|a|are|iamo)\b|\brotazion[ei]\b|\bripart[eo]\s+da\s+sol[ao]\b"
                   r"|\bcontesto\s+pulito\b", re.I | re.M)
TOOL_RUOTA = re.compile(r"(?:^|__)ruota$")
FINE_SKILL = re.compile(r"(?:arturo:)?fine$")
FINE_COMANDO = re.compile(r"<command-name>\s*/(?:arturo:)?fine\s*</command-name>|^\s*/(?:arturo:)?fine\b")

# La chiusura del turno (#6403, 26/11/2026). Tre forme dello stesso difetto, misurate sui transcript del 16-26/11
# (3000 chiusure): un passo di Claude passato alla persona (4), il via chiesto per un lavoro di Claude (8), un
# controllo promesso per più tardi senza niente che richiami la sessione (6). Ognuna dà un block col suo motivo,
# una volta sola per turno: con stop_hook_active vero (Claude sta già rispondendo a un block) tacciono, così
# Claude può chiudere di nuovo se il passo era davvero della persona. I menu (AskUserQuestion) con un'opzione di via
# erano 2 su 100, tutti scelte vere: niente controllo lì.
MOTIVO_PASSATO = ("La chiusura passa alla persona un passo tuo (/clear e /inizio, la rotazione, un messaggio a "
                  "un'altra sessione): fallo tu ora, col tool ruota o con SendMessage. Se la rotazione non può partire, "
                  "fai il passo qui, oppure chiudi dicendo che cosa la ferma.")
MOTIVO_VIA = ("La chiusura chiede il via per un lavoro tuo e reversibile: eseguilo ora, nello stesso turno. "
              "Se è un freno o una scelta di direzione, chiudi dicendo quale in una frase completa, senza chiedere il via.")
MOTIVO_RINVIO = ("Prometti un controllo per più tardi, ma niente richiamerà la sessione: arma ora un richiamo "
                 "(Monitor, CronCreate o un comando con run_in_background) e dillo in una frase completa, oppure fai il "
                 "controllo adesso, oppure mettilo in un todo con la data e togli la promessa.")
# Fra il verbo e /clear sta al massimo un inciso di luogo: "scrivi tu, qui sul Mac, **/clear**" (26/12/2026). Un
# testo qualsiasi no: "se scrivi un messaggio dopo /clear" non passa niente a nessuno.
_LUOGO = r"(?:,?\s*\b(?:qui|lì|su|sul|sulla|nel|nella|in)\b[^\n,.:;?!/`*]{0,40},?)?"
PASSATO = [
    re.compile(r"\b(?:scrivi|lancia|digita|dai|fai)(?:\s+(?:tu|ora|adesso|poi))*" + _LUOGO + r"\s+[`*]*/clear\b", re.I),
    re.compile(r"/clear[`*]*\s+e\s+(?:poi\s+)?[`*]*/inizio\b[^\n]{0,60}\b(?:aprono|apri|lanci|riparte|ripartono)\b", re.I),
    re.compile(r"\bfai\s+tu\s+la\s+rotazione\b", re.I),
    re.compile(r"\b(?:scrivi|manda|inoltra)\s+(?:tu\s+)?(?:all['’]\s*|alla\s+)(?:altra\s+)?sessione\b", re.I),
]
# La risposta della persona a una sessione che aspetta lei non è un messaggio fra sessioni: "scrivi alla sessione:
# "sì, in coda venerdì alle 18"" dopo il sì alla fiducia di una cartella (9/12/2026, due falsi positivi di fila).
RISPOSTA_SUA = re.compile(r"\bsessione\b[^\n]{0,15}?[:,]?\s*[*_]*[\"“«]\s*(?:sì|si|no)\b", re.I)
_PAROLA_VIA = r"(?:vai|procedi|ok|parti|correggi|avanti|fallo)"
_FACCIO = (r"(?:parto|procedo|faccio|preparo|applico|scrivo|rivedo|avvio|correggo|sposto|lancio|metto|apro|sistemo"
           r"|chiudo|rifaccio|continuo|riparto)")
VIA = [
    re.compile(r"\b(?:scrivimi|rispondimi|rispondi|dimmi)\s+[*_\"]*" + _PAROLA_VIA + r"\b[^\n]{0,60}?\be\s+(?:poi\s+)?"
               + _FACCIO + r"\b", re.I),
    re.compile(r"\bparto\s+(?:solo\s+)?se\s+mi\s+(?:scrivi|dici|dai)\b", re.I),
]
# Il via per una spesa resta della persona anche senza le parole di FRENO: "parti e avvio la sponsorizzata da 330 euro".
SPESA = re.compile(r"€|\beuro\b|\bsponsorizzat\w*", re.I)
# Un controllo a un'ora, non a un evento: "domattina guardo io", "fra 10 minuti verifico". Un rinvio a un evento
# ("quando finisce", "alla prossima accensione") resta com'è: lì il richiamo è il todo.
RINVIO_ORA = re.compile(r"\b(?:domattina|domani|stasera|stanotte|più\s+tardi|fra\s+poco|tra\s+poco|dopo\s+pranzo"
                        r"|(?:fra|tra)\s+\d+\s*(?:min\w*|or[ae]|h)\b)", re.I)
_CONTROLLO = r"(?:guardo|controllo|verifico|riprovo|rilancio|riguardo|ricontrollo|rileggo|leggo|ti\s+dico|ti\s+scrivo|ti\s+aggiorno)"
RINVIO_MIO = [
    re.compile(RINVIO_ORA.pattern + r"[^\n.]{0,60}?\b" + _CONTROLLO + r"\b", re.I),
    # Il verbo prima dell'ora: "guardo io domattina". Senza "controllo" e "riguardo", che qui sono quasi sempre
    # nomi ("il controllo di domani").
    re.compile(r"\b(?:guardo|verifico|riprovo|rilancio|ricontrollo|rileggo|ti\s+aggiorno)\b(?:\s+io)?[^\n.]{0,40}?"
               + RINVIO_ORA.pattern, re.I),
]
# La domanda vera in fondo: chiede() prende anche "scrivi" e "Prossimo passo:", qui serve il punto interrogativo.
DOMANDA_FINALE = re.compile(r"\?[\s*_`)]*$")
ANCHE_IN_OMBRA = ("passato", "scelta", "lista")
ARMA = {"Monitor", "ScheduleWakeup", "CronCreate", "RemoteTrigger"}

# La scelta fra proposte (#7987, 29/12/2026). Misura sui transcript dal 7 al 29/12: 66 chiusure su 4317, circa tre al
# giorno, quasi tutte scelte vere. "Sì a tutto" da solo non basta: prende i sì o no doppi ("sì a tutti e due"), 129 scatti.
VOLTA_SCHEDA = Path(os.path.expanduser("~")) / ".config" / "herdr-app" / "mods" / "arturo" / "volta_scheda.py"
GUIDA_SCELTA = Path(os.path.realpath(__file__)).parent.parent / "shared" / "scelta-elenco.md"
FINESTRA_SCELTA = 350   # la domanda con le risposte in grassetto è più lunga di FINESTRA
PROPOSTE_MINIME = 3
MOTIVO_SCELTA = (f"La chiusura chiede di scegliere fra più proposte, ma il pannello laterale di Volta non le mostra. Aprilo ora: "
                 f"leggi {GUIDA_SCELTA}, scrivi una riga per proposta col suo perché e la scelta che consigli, poi lancia "
                 "volta_scheda.py apri. Dopo richiudi con la stessa domanda in breve. Se le proposte sono meno di tre, o il "
                 "pannello mostra già proprio queste, chiudi com'era.")
SCELTA = [
    re.compile(r"\b(?:dimmi|scrivimi|indicami|indica)\W+(?:solo\s+)?(?:quali|quelle\s+che|quelli\s+che)\b", re.I),
    re.compile(r"\b(?:rispondi(?:mi)?|scrivi(?:mi)?|scegli|oppure|qui)\b[^\n?]{0,60}?\bi\s+numeri\b", re.I),
    re.compile(r"\bs[iì]\s+tranne\b", re.I),
    re.compile(r"\bquali\b[^\n?]{0,90}?\b(?:vuoi|preferisci|scegli|approvi|tieni|tengo|teniamo|faccio|facciamo|metto|tolgo|togli"
               r"|scarto|mando|pubblico|applico|apro|chiudo|costruisco|ti\s+(?:interessano|piacciono|convincono|servono))\b"
               r"[^\n?]{0,90}\?", re.I),
]
# Un ritocco su un lavoro già fatto non è una scelta: "dimmi quali cambiare".
RITOCCO = re.compile(r"\bquali\s+(?:\w+\s+)?(?:da\s+)?(?:cambiare|correggere|non\s+ti)\b"
                     r"|\bi\s+numeri\s+da\s+(?:cambiare|correggere)\b", re.I)
# La domanda al singolare (#7990, 29/12/2026): "quale vuoi?", "quale costruisco: A, B o C?". Vuole le voci nel testo. Dal
# 7 al 29/12, con la lista chiesta, sono due chiusure al giorno in più.
SCELTA_UNA = re.compile(r"\bquale\b[^\n?]{0,60}?\b(?:vuoi|preferisci|scegli|scelgo|tieni|tengo|teniamo|prendo|prendiamo|costruisco"
                        r"|costruiamo|parto|partiamo|porto|uso|approfondi\w+|svilupp\w+"
                        r"|ti\s+(?:interessa|piace|convince|attira|va|serve))\b[^\n?]{0,120}\?", re.I)
# Fra due sole ("quale prendo: A o B?") si risponde in chat, anche se nel testo ci sono altri elenchi.
FRA_DUE = re.compile(r"[^,:(?]*[:,]\s*[^,:?]+?\s+o\s+[^,:?]+[,?]|quale\s+(?:delle|dei|fra\s+le|fra\s+i|tra\s+le|tra\s+i)\s+due\b", re.I)
# Una voce d'elenco o una riga di tabella, non la riga dei trattini.
VOCE = re.compile(r"^\s*(?:[-*•]|\*{0,2}\d+[.)]|\|(?!\s*:?-))\s*\S", re.M)

# La lista chiesta dalla persona (#7990, 29/12/2026): un verbo rivolto a Claude e il nome di una lista, vicini. "Vorrei",
# "voglio" e "fammi vedere le opzioni" restano fuori: sui transcript parlavano d'altro.
RICHIESTA_CORTA = 1000  # una richiesta più lunga è un lavoro, o un testo incollato
LISTA_CHIESTA = re.compile(
    r"\b(?:dammi|dimmi|fammi|dacci|facci|scrivimi|trovami|preparami|cercami|mi\s+(?:dai|fai|trovi|prepari|scrivi))\s+(?!vedere\b)"
    r"(?:[^\s.,;:?!]+\s+){0,3}(?:idee|proposte|alternative|opzioni|suggerimenti|consigli|spunti|titoli|nomi|migliorie|elenco|lista|liste)\b"
    r"|\b(?:elencami|proponimi|suggeriscimi|mi\s+(?:elenchi|proponi|suggerisci))\b"
    r"|\b(?:quali|che)\s+(?:altre\s+)?(?:idee|alternative|opzioni|migliorie)\s+(?:hai|avresti|proponi|abbiamo|ci\s+sono)\b", re.I)
MOTIVO_LISTA = (f"La persona ha chiesto una lista, e il pannello laterale di Volta non la mostra. Mettila lì ora: leggi {GUIDA_SCELTA}, "
                "scrivi una riga per voce col suo perché, poi lancia volta_scheda.py apri. Se le voci sono solo da commentare, "
                "la scheda non ha azioni. Dopo richiudi in breve, senza riscrivere la lista. Se le voci della risposta non "
                "sono la lista chiesta, o il pannello la mostra già, chiudi com'era.")

# Un passo di Claude lasciato alla persona (#7535, 14/12/2026). Sui transcript del 26/11-14/12 le deleghe evitabili ("fallo
# tu, sempre") stavano accanto a quelle giuste: il comando con `!` dopo un blocco del classificatore, che il metodo
# prescrive, un login, una cancellazione. Perciò le forme nuove non stanno in PASSATO, che blocca prima di guardare i
# freni: hanno i loro silenzi, e per ora solo il registro. Misura: 15 chiusure prese su 2208. "Riavvia" e "chiudi e
# riapri" restano fuori: erano 11, quasi tutte il riavvio di un computer o di Claude Code, che è della persona.
FINESTRA_DELEGA = 600   # la chiusura coi comandi è più lunga: la riga del comando, poi "scrivimi fatto"
CONTESTO_DELEGA = 1500  # dove il testo dice perché il comando tocca alla persona
_A_TE = r"(?:^[^\w\n`!]*|\bprossimo\s+passo\s*:\W*(?:(?!claude\b|arturo\b|volta\b)\w+,?\s+)?|\btu\s+|\bpoi\s+|\bterminale\b[^\n.]{0,50}?\be\s+)"
DELEGHE = [
    ("sessione", re.compile(_A_TE + r"(?:lanci[ai]?|scrivi|digita|apri)\b[^\n`]{0,80}`+\s*!?\s*(?:/(?:fine|clear|inizio)\b|claude(?=[\s`]))", re.I | re.M)),
    ("sessione", re.compile(r"\b(?:contesto|sessione)\b[^\n]{0,60}[:,]\s*(?:quando\s+vuoi\s+salvare,\s*)?lancia\s+`/(?:fine|clear|inizio)\b", re.I)),
    ("comando", re.compile(r"^\s*`*!\s*[\w~/.]", re.M)),
    ("comando", re.compile(_A_TE + r"(?:lanci[ai]?|esegui|incolla(?!\s+qui\b))\b[^\n`]{0,80}`+(?!/)[^`\n]{3,}`", re.I | re.M)),
    ("comando", re.compile(r"\.(?:command|sh)\b[^\n]{0,40}\bdoppio\s+clic|\bdoppio\s+clic\b[^\n]{0,80}\.(?:command|sh)\b", re.I)),
    ("sessione", re.compile(r"\bprossimo\s+passo\s*:\W*tu\s+chiudi\s+la\s+sessione\b", re.I)),
    ("pr", re.compile(_A_TE + r"(?:unisci|fai\s+(?:tu\s+)?il\s+merge)\b[^\n]{0,40}\b(?:PR|pull\s+request)\b", re.I | re.M)),
]
# Il testo dice che qualcosa ha fermato Claude.
BLOCCO = re.compile(r"\bguardi[ae]\b|\bpermess[oi]\b|\bbloccat[oaie]\b|\bblocca(?:no)?\b|\bnegat[oaie]\b|\bnega\b|\bclassificatore\b|\bvietat\w+|\bnon\s+(?:ho|hanno)\s+accesso\b", re.I)
# Il passo stesso è della persona: un accesso, una cancellazione, una pubblicazione, un arresto, una chiamata che scrive.
PASSO_SUO = re.compile(r"\bsudo\b|\blogin\b|\bauth\b|\baccess[oi]\b|\bconsens\w+|\btoken\b|\bbrowser\b|\brm\b|\bdelete\b|\bkill\b"
                       r"|\bcancell\w+|\belimin\w+|\bdeploy\b|\brelease\b|\brilasci\w*|\bpubblic\w+|--applica\b|\bgh\s+api\b"
                       r"|\bpush\b[^\n]*(?:--force|\s-f\b)|\breset\s+--hard\b|\btuo\s+s[iì]\b|\bil\s+s[iì]\b", re.I)
NEGATO = re.compile(r"^\s*(?:Permission\b[^\n]{0,200}\bdenied\b|PreToolUse:|The user doesn't want to proceed)", re.I)

# Il CLAUDE.md che vuole un ok prima di commit e push (segnalazione n. 141): l'hook chiedeva di eseguirli subito.
COMMIT = re.compile(r"\b(?:commit\w*|push\w*)\b", re.I)
VUOLE_OK = re.compile(r"\b(?:ok|okay|conferm\w*|consenso|approvazion\w*|autorizzazion\w*|via\s+libera|chied\w+"
                      r"|(?:mio|suo|un)\s+(?:s[iì]|via)|ask|approval)\b", re.I)
LIBERO = re.compile(r"\bsenza\s+(?:chied\w+|conferm\w*|(?:un\s+|il\s+mio\s+)?(?:ok|consenso|approvazion\w*))"
                    r"|\bnon\s+(?:serve\s+|servono\s+)?(?:chied\w+|conferm\w*|aspett\w+|(?:il\s+mio\s+)?ok)\b"
                    r"|\bwithout\s+asking\b", re.I)
# "Mai un commit senza il mio ok": la negazione davanti ribalta LIBERO.
VIETATO = re.compile(r"\b(?:mai|non|niente|nessun|never)\b[^.;]{0,40}\b(?:commit\w*|push\w*)\b[^.;]{0,40}\bsenza\b"
                     r"|\bsenza\b[^.;]{0,40}\b(?:niente|nessun|non|mai)\b[^.;]{0,20}\b(?:commit\w*|push\w*)\b", re.I)


def commit_a_richiesta(cwd) -> bool:
    """Vero se un CLAUDE.md (della persona, o del progetto da cwd in su) vuole un ok prima di commit o push."""
    file = [Path(str(radice_orsa())) / "CLAUDE.md"]
    if cwd:
        qui = Path(str(cwd))
        for c in [qui] + list(qui.parents)[:8]:
            file += [c / "CLAUDE.md", c / "CLAUDE.local.md", c / ".claude" / "CLAUDE.md"]
    for f in file:
        try:
            righe = f.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for r in righe:
            for frase in re.split(r"(?<=[.;])\s", r):
                if COMMIT.search(frase) and VUOLE_OK.search(frase) and (not LIBERO.search(frase) or VIETATO.search(frase)):
                    return True
    return False


def passo_mio(fine: str) -> bool:
    return any(r.search(fine) for r in PASSO_MIO)


def righe_del_passo(fine: str) -> str:
    """Le righe che dicono il passo mio: il rinvio conta solo lì. Il 24/11 un "quando torna online" di un'altra
    voce, due righe sopra "il prossimo passo è mio", spegneva il caso che ha fatto nascere l'hook."""
    righe = []
    for r in PASSO_MIO:
        for m in r.finditer(fine):
            inizio = fine.rfind("\n", 0, m.start()) + 1
            fine_riga = fine.find("\n", m.end())
            righe.append(fine[inizio:fine_riga if fine_riga >= 0 else len(fine)])
    return "\n".join(righe)


def decidi(testo: str) -> str:
    """'continua' se il passo dopo è di Claude e non tocca niente della persona; altrimenti il motivo del no."""
    fine = str(testo or "")[-FINESTRA:]
    if not passo_mio(fine):
        return "niente"
    if chiede(testo):
        return "domanda"
    if any(r.search(fine) for r in FRENO):
        return "freno"
    if RINVIO.search(righe_del_passo(fine)):
        return "rinvio"
    if RUOTO.search(fine):
        return "rotazione"
    return "continua"


def prompt_vero(d: dict) -> bool:
    """Un messaggio della persona, non il risultato di uno strumento."""
    if d.get("type") != "user" or d.get("isMeta"):
        return False
    c = (d.get("message") or {}).get("content")
    if isinstance(c, str):
        return bool(c.strip())
    return isinstance(c, list) and any(isinstance(b, dict) and b.get("type") == "text" for b in c)


def righe_di(trascrizione: str) -> list:
    """Le righe della trascrizione, lette dal fondo (CODA byte)."""
    try:
        with open(trascrizione, "rb") as fh:
            fh.seek(0, os.SEEK_END)
            fh.seek(max(0, fh.tell() - CODA))
            return fh.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return []


def negato_nel_turno(trascrizione: str) -> bool:
    """Vero se nel turno in corso un permesso, una guardia o la persona ha fermato uno strumento."""
    negato = False
    for r in righe_di(trascrizione):
        try:
            d = json.loads(r)
        except ValueError:
            continue
        if not isinstance(d, dict) or d.get("isSidechain") or d.get("type") != "user":
            continue
        if prompt_vero(d):
            negato = False
            continue
        c = (d.get("message") or {}).get("content")
        for b in c if isinstance(c, list) else []:
            if isinstance(b, dict) and b.get("type") == "tool_result" and b.get("is_error"):
                esito = b.get("content")
                negato = negato or bool(NEGATO.search(esito if isinstance(esito, str) else testo_di(esito)))
    return negato


def strumenti_del_turno(trascrizione: str) -> list:
    """Gli strumenti chiamati nel turno in corso (dopo l'ultimo messaggio della persona): coppie (nome, input)."""
    righe = righe_di(trascrizione)
    visti = []
    for r in righe:
        try:
            d = json.loads(r)
        except ValueError:
            continue
        if not isinstance(d, dict) or d.get("isSidechain"):
            continue
        if prompt_vero(d):
            visti = []
        elif d.get("type") == "assistant":
            for b in (d.get("message") or {}).get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    inp = b.get("input")
                    visti.append((str(b.get("name") or ""), inp if isinstance(inp, dict) else {}))
    return visti


def chiusa_con_fine(trascrizione: str, strumenti: list) -> bool:
    """Vero se il turno in corso è la chiusura della sessione: la persona ha lanciato /fine, o Claude la skill fine.
    Con --rotazione il lavoro continua, e non è una chiusura."""
    if any(nome == "Skill" and FINE_SKILL.match(str(inp.get("skill") or "")) and "--rotazione" not in str(inp.get("args"))
           for nome, inp in strumenti):
        return True
    chiusa = False
    for r in righe_di(trascrizione):
        try:
            d = json.loads(r)
        except ValueError:
            continue
        # Il testo del comando (isMeta) e una notifica di Claude Code non sono un messaggio nuovo della persona.
        if isinstance(d, dict) and not d.get("isSidechain") and prompt_vero(d):
            testo = testo_di((d.get("message") or {}).get("content"))
            if not busta(testo):
                chiusa = bool(FINE_COMANDO.search(testo)) and "--rotazione" not in testo
    return chiusa


def ruota_nel_turno(strumenti: list) -> bool:
    """Vero se nel turno in corso Claude ha chiamato il tool ruota."""
    return any(TOOL_RUOTA.search(nome) for nome, _ in strumenti)


def armato_nel_turno(strumenti: list) -> bool:
    """Vero se nel turno Claude ha armato qualcosa che lo richiama: Monitor, un cron, un comando in background."""
    return any(nome in ARMA or (nome == "Bash" and inp.get("run_in_background")) for nome, inp in strumenti)


def proposte_nel_turno(strumenti: list) -> bool:
    """Vero se nel turno le proposte sono già davanti alla persona: una scheda aperta, o un menu. `nomi` e `chiudi` di
    volta_scheda.py non aprono niente."""
    return any(nome == "AskUserQuestion" or ("volta_scheda" in str(inp.get("command"))
                                             and re.search(r"\bapri\b", str(inp.get("command")))) for nome, inp in strumenti)


def pannello_da_aprire(strumenti: list) -> bool:
    """Vero se la persona usa Volta, è in questa sessione, e nel turno niente è già nel pannello."""
    return (VOLTA_SCHEDA.is_file() and not os.environ.get("CLAUDE_CODE_ENTRYPOINT", "").startswith("sdk-")
            and not proposte_nel_turno(strumenti))


def scelta(testo: str, strumenti: list) -> bool:
    """Vero se la chiusura chiede di scegliere fra almeno tre proposte che il pannello di Volta non mostra (#7987).
    Senza nemmeno una voce nel testo le proposte stanno altrove, di solito in un documento."""
    if not pannello_da_aprire(strumenti):
        return False
    tutto = str(testo or "")
    fine = tutto[-FINESTRA_SCELTA:].replace("*", "")
    if RITOCCO.search(fine):
        return False
    voci = len(VOCE.findall(tutto))
    if any(r.search(fine) for r in SCELTA):
        return voci == 0 or voci >= PROPOSTE_MINIME
    una = SCELTA_UNA.search(fine)
    return bool(una) and voci >= PROPOSTE_MINIME and not FRA_DUE.match(una.group(0))


def richiesta(trascrizione: str) -> str:
    """Il messaggio della persona che ha aperto il turno. Vuoto se è un comando, una notifica o un testo lungo."""
    testo = ""
    for r in righe_di(trascrizione):
        try:
            d = json.loads(r)
        except ValueError:
            continue
        if isinstance(d, dict) and not d.get("isSidechain") and prompt_vero(d):
            testo = testo_di((d.get("message") or {}).get("content")).strip()
    return "" if testo.startswith("<") or len(testo) > RICHIESTA_CORTA else testo


def lista(chiesto: str, testo: str, strumenti: list) -> bool:
    """Vero se la persona ha chiesto una lista e la risposta ha almeno tre voci che il pannello non mostra (#7990)."""
    return (bool(LISTA_CHIESTA.search(chiesto)) and len(VOCE.findall(str(testo or ""))) >= PROPOSTE_MINIME
            and pannello_da_aprire(strumenti))


def chiusura(testo: str, strumenti: list, frenato: bool = False, chiesto: str = "") -> str:
    """Il difetto della chiusura del turno (#6403): 'passato', 'via', 'rinvio', 'scelta', 'lista', oppure 'niente'."""
    fine = str(testo or "")[-FINESTRA:]
    passati = [r for r in PASSATO if r.search(fine)]
    if (passati == [PASSATO[3]] and RISPOSTA_SUA.search(fine)) or DOMANDA_FINALE.search(fine):
        passati = []  # la persona risponde prima, e la rotazione viene dopo la risposta
    if passati and not ruota_nel_turno(strumenti):
        return "passato"
    righe_via = "\n".join(m.string[m.string.rfind("\n", 0, m.start()) + 1:] for r in VIA for m in [r.search(fine)] if m)
    if righe_via and not frenato and not SPESA.search(righe_via) and not any(r.search(fine) for r in FRENO):
        return "via"
    promessa = any(r.search(fine) for r in RINVIO_MIO) or (passo_mio(fine) and RINVIO_ORA.search(righe_del_passo(fine)))
    if promessa and not armato_nel_turno(strumenti):
        return "rinvio"
    if scelta(testo, strumenti):
        return "scelta"
    if lista(chiesto, testo, strumenti):
        return "lista"
    return "niente"


def delega(testo: str) -> str:
    """La forma del passo lasciato alla persona senza un motivo: 'sessione', 'comando', 'pr', oppure 'niente'."""
    tutto = str(testo or "").rstrip()
    if DOMANDA_FINALE.search(tutto) or BLOCCO.search(tutto[-CONTESTO_DELEGA:]):
        return "niente"
    fine = tutto[-FINESTRA_DELEGA:]
    for forma, r in DELEGHE:
        for m in r.finditer(fine):
            # Il passo è la sua riga. Un comando da solo sulla riga prende anche quella sopra, che lo presenta.
            inizio = fine.rfind("\n", 0, m.start() + 1) + 1
            fondo = fine.find("\n", m.end())
            passo = fine[inizio:fondo if fondo >= 0 else len(fine)]
            if passo.lstrip(" `").startswith("!"):
                passo = "\n".join([x for x in fine[:inizio].splitlines() if x.strip(" `")][-1:] + [passo])
            if not PASSO_SUO.search(passo) and not SPESA.search(passo) and not any(f.search(passo) for f in FRENO[:2]):
                return forma
    return "niente"


def sessione_di(sid) -> str:
    return re.sub(r"[^\w-]", "", str(sid or ""))[:64]


def cartella() -> Path:
    return Path(str(radice_orsa())) / "cache" / "continua"


def azzera(sid) -> None:
    """Un messaggio della persona: il conto delle continuazioni riparte da zero (lo chiama hub.py prompt)."""
    s = sessione_di(sid)
    if not s:
        return
    try:
        (cartella() / s).unlink()
    except OSError:
        pass


def leggi_conto(f: Path) -> int:
    try:
        return max(0, int(f.read_text(encoding="utf-8").strip() or 0))
    except (OSError, ValueError):
        return 0


def registra(esito: str, sessione: str, giro: int, attivo: bool) -> None:
    try:
        f = cartella() / "registro.jsonl"
        f.parent.mkdir(parents=True, exist_ok=True)
        if f.is_file() and f.stat().st_size > REGISTRO_TETTO:
            os.replace(str(f), str(f) + ".1")
        riga = {"quando": time.strftime("%Y-%m-%dT%H:%M:%S"), "esito": esito, "sid": sessione,
                "giro": giro, "stop_hook_active": attivo}
        with f.open("a", encoding="utf-8") as h:
            h.write(json.dumps(riga, ensure_ascii=False) + "\n")
    except OSError:
        pass


def figli_shell() -> bool:
    """Vero se il processo claude di questa sessione ha una shell del tool Bash ancora viva (#7037).

    Allo Stop nessun comando in primo piano gira più: una shell figlia di claude con lo snapshot
    (shell-snapshots nel comando) è un comando in background o un Monitor. Il processo claude è il primo
    antenato, al massimo 6, che ha il suo file <CLAUDE_CONFIG_DIR o ~/.claude>/sessions/<pid>.json. Su Windows
    e senza ps: falso."""
    if os.name == "nt" or not shutil.which("ps"):
        return False
    try:
        uscita = subprocess.run(["ps", "-A", "-o", "pid=,ppid=,command="], stdin=subprocess.DEVNULL,
                                capture_output=True, text=True, timeout=2).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    padre, figli = {}, {}
    for r in uscita.splitlines():
        p = r.split(None, 2)
        if len(p) >= 2 and p[0].isdigit() and p[1].isdigit():
            padre[int(p[0])] = int(p[1])
            figli.setdefault(int(p[1]), []).append((int(p[0]), p[2] if len(p) > 2 else ""))
    sessioni = Path(str(radice_orsa())) / "sessions"
    antenati, pid = set(), os.getppid()
    for _ in range(6):
        if pid <= 1:
            return False
        if (sessioni / f"{pid}.json").is_file():
            return any(f not in antenati and "shell-snapshots" in c for f, c in figli.get(pid, []))
        antenati.add(pid)
        pid = padre.get(pid, 0)
    return False


INGRESSO = {}  # l'evento Stop letto da main(), per in_volo()


def in_volo() -> bool:
    """Vero se la sessione ha ancora lavoro in background vivo allo Stop (#7037): un comando con
    run_in_background, un Monitor, un agente. Il turno finisce, ma Claude lavora ancora e tornerà da solo:
    Herdr deve sentire "working", non "done" (il falso "Aspetta un comando" di Volta del 1/12/2026).
    Una sessione in background ha il conto in state.json del job (inFlight); le altre hanno l'elenco
    background_tasks nell'evento Stop (Claude Code dalla 2.1.145), che conta anche un agente, senza shell, e una
    shell senza snapshot (24/12/2026). Senza l'elenco si guardano i figli di claude. Un compagno di squadra
    (teammate) non conta, come prima: può stare in elenco anche da fermo (non provato). Fuori da Herdr non guarda
    niente. Una sessione claude --bg ha solo CLAUDE_JOB_DIR (#7335)."""
    if not (os.environ.get("HC_TERMINAL_ID") or os.environ.get("CLAUDE_JOB_DIR")):
        return False
    return lavoro_vivo()


def lavoro_vivo() -> bool:
    """Il conto di in_volo(), anche fuori da Herdr: lo usa pure passo_di_claude()."""
    job = os.environ.get("CLAUDE_JOB_DIR")
    if job:
        try:
            v = json.loads(Path(job, "state.json").read_text(encoding="utf-8")).get("inFlight")
            if isinstance(v, dict):
                return int(v.get("tasks") or 0) + int(v.get("queued") or 0) > 0
        except (OSError, ValueError, TypeError, AttributeError):
            pass
    lavori = INGRESSO.get("background_tasks")
    if isinstance(lavori, list):
        return any(isinstance(v, dict) and v.get("type") != "teammate" for v in lavori)
    return figli_shell()


def herdr(stato: str) -> None:
    """Lo stato di fine turno verso Herdr, con herdr-stato.sh accanto a questo file. Fuori da Herdr niente.
    Una sessione claude --bg ha solo CLAUDE_JOB_DIR, come accetta herdr-stato.sh: senza, dalla 0.2.26 il
    "done" non partiva e Volta la mostrava sempre al lavoro (7/12/2026)."""
    if not (os.environ.get("HC_TERMINAL_ID") or os.environ.get("CLAUDE_JOB_DIR")) or os.environ.get("ARTURO_TITOLO_FIGLIO"):
        return
    script = os.path.join(os.path.dirname(os.path.realpath(__file__)), "herdr-stato.sh")
    sh = shutil.which("sh")
    if not sh or not os.path.isfile(script):
        return
    try:
        subprocess.run([sh, script, stato], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=3)
    except (OSError, subprocess.SubprocessError):
        pass


def guardie_persona(dati: dict) -> bool:
    """Le guardie della persona sulla risposta (#7526, guardia_persona.py): un blocco, una volta sola per turno, o una
    riga alla persona."""
    if dati.get("stop_hook_active"):
        return False
    import guardia_persona  # noqa: PLC0415 - quasi nessuno ne ha: si carica solo qui
    motivo, riga = guardia_persona.fine_turno(testo_del_turno(dati), dati.get("session_id"))
    if motivo or riga:
        sys.stdout.write(json.dumps({"decision": "block", "reason": motivo} if motivo else {"systemMessage": riga},
                                    ensure_ascii=False))
        sys.stdout.flush()
    return bool(motivo)


def main() -> bool:
    """Vero se il turno continua (block scritto su stdout)."""
    if os.environ.get("ARTURO_TITOLO_FIGLIO"):
        return False
    dati = json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}")
    if not isinstance(dati, dict) or str(dati.get("hook_event_name") or "Stop") != "Stop":
        return False
    INGRESSO.update(dati)
    return (os.environ.get("ARTURO_CONTINUA") != "0" and passo_di_claude(dati)) or guardie_persona(dati)


def passo_di_claude(dati: dict) -> bool:
    """Vero se il passo dopo è di Claude o la chiusura ha un difetto (block scritto su stdout)."""
    sessione = sessione_di(dati.get("session_id"))
    if not sessione:
        return False
    testo = testo_del_turno(dati)
    strumenti = strumenti_del_turno(str(dati.get("transcript_path") or ""))
    attivo = bool(dati.get("stop_hook_active"))
    esito, motivo = "block", MOTIVO
    frenato = bool(COMMIT.search(str(testo or "")[-FINESTRA:])) and commit_a_richiesta(dati.get("cwd"))
    if frenato or decidi(testo) != "continua" or ruota_nel_turno(strumenti):
        # La chiusura si controlla una volta sola per turno: col secondo Stop Claude può confermarla.
        difetto = "niente" if attivo else chiusura(testo, strumenti, frenato, richiesta(str(dati.get("transcript_path") or "")))
        if difetto == "niente":
            forma = "niente" if attivo or frenato or ruota_nel_turno(strumenti) else delega(testo)
            if forma != "niente" and not negato_nel_turno(str(dati.get("transcript_path") or "")):
                registra("ombra-delega-" + forma, sessione, 0, attivo)
            return False
        esito, motivo = difetto, {"passato": MOTIVO_PASSATO, "via": MOTIVO_VIA, "rinvio": MOTIVO_RINVIO,
                                   "scelta": MOTIVO_SCELTA, "lista": MOTIVO_LISTA}[difetto]
    if esito != "passato" and (chiusa_con_fine(str(dati.get("transcript_path") or ""), strumenti) or lavoro_vivo()):
        return False
    if os.environ.get("ARTURO_CONTINUA") == "ombra" and esito not in ANCHE_IN_OMBRA:
        # Prova di una settimana (snellimento, fase 5, 9/12/2026): niente block, il registro conta i casi.
        registra("ombra-" + esito, sessione, 0, attivo)
        return False
    f = cartella() / sessione
    giri = leggi_conto(f)
    if giri >= TETTO:
        registra("tetto", sessione, giri, attivo)
        return False
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(str(giri + 1), encoding="utf-8")
    registra(esito, sessione, giri + 1, attivo)
    sys.stdout.write(json.dumps({"decision": "block", "reason": motivo}, ensure_ascii=False))
    sys.stdout.flush()
    return True


if __name__ == "__main__":
    continua = False
    try:
        continua = main()
    except Exception:  # noqa: BLE001 - un hook di Stop rotto non deve mai fermare né trattenere la sessione
        pass
    try:
        volo = not continua and in_volo()
    except Exception:  # noqa: BLE001 - nel dubbio il turno è finito
        volo = False
    herdr("working" if continua or volo else "done")
    sys.exit(0)
