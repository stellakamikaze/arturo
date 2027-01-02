# Privacy: cosa raccoglie Arturo e cosa puoi fare

Questa pagina dice quali dati manda Arturo a chi lo mantiene, chi li tiene, per quanto restano e come li cancelli.

## In breve

- **Gli eventi d'uso** dicono quali parti di Arturo usi e dove qualcosa si ferma. Contengono nomi di comandi, skill e guardie di Arturo, esiti, versioni, il tipo di computer e conteggi in fasce. Mai quello che scrivi a Claude, le risposte, i tuoi file, i percorsi del tuo computer o i nomi di persone. In un'installazione nuova partono solo dopo il tuo sì in `/setup`.
- **Le segnalazioni** sono testi che Claude scrive quando qualcosa di Arturo si inceppa. Partono da sole, e Claude ti dice subito cosa è partito e come ritirarlo. Con `arturo segnalazioni manuali`, o a telemetria spenta, partono solo dopo il tuo sì.
- **Il tuo nome e la tua email** partono solo se li hai dati tu: insieme a una segnalazione, per ricevere gli aggiornamenti di Arturo per email, oppure per dire a chi mantiene Arturo che questa installazione è tua. Sono tre sì separati.
- **Gli eventi d'uso non sono anonimi**, perché ogni installazione ha un numero casuale (id) che resta lo stesso. Sul server restano 12 mesi.
- **Li controlli tu**: `arturo telemetria mostra` fa vedere cosa parte, `arturo telemetria spegni` ferma gli eventi, `arturo telemetria dimentica` cancella dal server gli eventi già arrivati e le segnalazioni collegate al tuo id. Puoi chiederlo a Claude con parole tue.
- **Volta**, la finestra di Arturo, ha dati d'uso suoi e una domanda sua: senza il tuo sì non registra e non manda niente. Il sì che hai dato ad Arturo non vale per Volta, e viceversa. Tutto sta in [Volta](#volta).

Il resto della pagina spiega ogni voce, e racconta anche cosa Arturo legge sul tuo computer senza mandarlo a chi lo mantiene.

## Chi tiene i dati

Il titolare del trattamento è Federico Nejrotti, che mantiene Arturo. Contatto: federico@stellakamikaze.org.
Scrivi a questo indirizzo per ogni domanda o richiesta su questa pagina.

## Base giuridica

Ogni dato ha la sua base giuridica (art. 6, par. 1 del GDPR):

| Dato | Base giuridica | Come la fermi |
|---|---|---|
| Eventi d'uso | Il tuo consenso (lett. a): `/setup` te lo chiede, e fino alla tua risposta gli eventi restano in coda sul tuo computer. Col no la telemetria si spegne e la coda si cancella (dal 19/11/2026) | Ritiri il consenso quando vuoi con `arturo telemetria spegni` |
| Eventi d'uso di un'installazione che aveva già fatto `/setup` prima del 19/11/2026 | Il tuo consenso (lett. a). Chi aveva fatto `/setup` prima del 19/11/2026 e non aveva una risposta scritta riceve la domanda. Fino alla risposta gli eventi restano sul suo computer. Quelli partiti prima della domanda si basavano sul legittimo interesse (lett. f) di chi mantiene Arturo a migliorare uno strumento che usi | Ritiri il consenso, e ti opponi per gli eventi già partiti, con `arturo telemetria spegni`; `arturo telemetria dimentica` li cancella dal server |
| Segnalazioni che partono da sole, col pacchetto tecnico | Il legittimo interesse (lett. f) di chi mantiene Arturo a sapere dei guasti per correggerli. Per questo il testo passa dalla pulizia e Claude ti dice subito cosa è partito | Ti opponi con `arturo segnalazioni manuali`: da allora ogni segnalazione parte solo col tuo sì |
| Contatto di chi segnala | Il tuo consenso (lett. a): il nome e l'email li dai tu | Ritiri il consenso con `arturo contatto togli` |
| Email per gli aggiornamenti | Il tuo consenso (lett. a), separato da quello per le segnalazioni: un sì a una cosa non vale per l'altra | Ritiri il consenso con `arturo contatto aggiornamenti no`, col link in fondo a ogni email o rispondendo |
| Nome legato all'installazione | Il tuo consenso (lett. a), separato dagli altri due: un sì alle segnalazioni o agli aggiornamenti non vale qui | Ritiri il consenso con `arturo persona no`, o spegnendo la telemetria |
| Dati d'uso di Volta | Il tuo consenso (lett. a), separato da quello per gli eventi d'uso di Arturo: Volta te lo chiede in una finestra sua, e finché non rispondi vale il no | Ritiri il consenso con "Spegni e cancella i dati", in Volta, alla voce "Dati d'uso" di Impostazioni |
| Feedback dal sito | Il tuo consenso (lett. a): il messaggio lo mandi tu | Lo fai cancellare quando vuoi, scrivendo all'indirizzo qui sopra |
| Commenti della roadmap | Il tuo consenso (lett. a): il commento lo scrivi tu | Lo fai cancellare quando vuoi, scrivendo all'indirizzo qui sopra |

Il ritiro del consenso non tocca quello che è già partito prima: per cancellarlo vale "Cancellazione" in [I tuoi diritti](#i-tuoi-diritti).
Il ritratto di `/setup`, lo storico delle chat, l'intervista, gli spazi e la revisione restano sul tuo computer e non arrivano a chi mantiene Arturo: le sezioni qui sotto dicono cosa leggono.
Quando Arturo vuole mandare un tipo di dato nuovo te lo chiede alla prima sessione dopo l'aggiornamento, e quel dato parte solo dopo il tuo sì.

## Non sono dati anonimi

Ogni installazione ha un id casuale, creato da Arturo sul tuo computer. L'id non contiene il tuo nome, la tua email o il tuo computer.
L'id però resta lo stesso finché non lanci `arturo telemetria dimentica`. Chi mantiene Arturo può sapere quale persona c'è dietro un id se la conosce: per esempio se gli hai detto tu di avere installato Arturo ieri.
Se rispondi sì alla domanda "chi sei", lo sa di sicuro: il nome e l'email che dai restano accanto all'id, e chi mantiene Arturo vede che quei dati d'uso sono tuoi.
Per questo i dati non sono anonimi, e questa pagina li tratta come dati personali.

## Cosa si raccoglie e per quanto

| Dato | Cosa contiene | Da dove arriva | Quanto resta |
|---|---|---|---|
| Eventi d'uso | L'id casuale, la versione di Arturo, il sistema, il giorno e un evento da un elenco chiuso: [uno per uno](#gli-eventi-duso-uno-per-uno) | Da solo, al massimo ogni sei ore | 12 mesi |
| Segnalazioni di `/segnala` | Tipo, titolo e testo, versione, sistema, da dove è partita (`/segnala`, un invito dell'avvio, `/fine`). L'id solo se accendi la casella "collega ai miei dati d'uso" (dal 4/11/2026; prima partiva con la telemetria accesa). Il testo lo scrive Claude: racconta il guasto di Arturo o la cosa che manca, senza nomi di persone e clienti e senza contenuti del tuo lavoro. Prima dell'invio Arturo toglie dal testo cartelle personali (dal 13/12/2026 anche i nomi delle cartelle che contengono), password, email, indirizzi web esterni, indirizzi IP, nomi di computer della rete e nomi di documenti, e si ferma se trova qualcosa che sembra un segreto. Toglie anche numeri di telefono, IBAN, codici fiscali e numeri di carta. È un controllo su parole e formati, quindi qualcosa può passare. Se dal testo ha tolto una password, la segnalazione non parte da sola: Arturo te la mostra e aspetta il tuo sì (dal 23/12/2026). Dal 4/11/2026 anche lo stato e la risposta di chi mantiene Arturo, le tue aggiunte e l'hash del codice della ricevuta: il codice vero resta solo sul tuo computer, in un file che legge solo tu. Dal 14/12/2026 parte anche un numero casuale, diverso per ogni segnalazione: se la rete si interrompe e Arturo la rimanda, il server capisce che è la stessa. Il server ne tiene solo l'hash | Dall'11/11/2026 da sola, quando Claude vede che qualcosa di Arturo si inceppa o quando scrivi `/segnala`: subito dopo Claude ti dice cosa è partito, il numero e come ritirarla. Al massimo 10 al giorno, mai due volte la stessa, mai su un tema di sicurezza. Solo dopo il tuo sì se scegli `arturo segnalazioni manuali`, se hai spento la telemetria, se hai detto `arturo segnala basta` o se la mandi come issue pubblica o email | 12 mesi |
| Contatto di chi segnala (dal 10/11/2026) | Il nome e l'email che dai tu, una volta, con `arturo contatto` o quando `/setup` o `/segnala` te lo chiedono. Servono agli sviluppatori di Arturo per contattarti quando mandi una segnalazione: per chiederti un dettaglio o dirti che il problema è risolto. Li vedono solo loro, nello sportello protetto dal loro accesso. Non passano dalla pulizia del testo, perché li hai scritti tu per questo. Non partono mai con la telemetria né con una issue pubblica, e per una sola segnalazione li togli con `--senza-contatto` | Con ogni segnalazione del canale `arturo`, anche quelle che partono da sole | 12 mesi con la segnalazione; subito via se la ritiri |
| Email per gli aggiornamenti (dal 14/12/2026) | L'email e, se vuoi, il nome di chi ha detto sì agli aggiornamenti di Arturo, il giorno, la versione del testo che hai letto e l'hash di un codice. Il codice lo crea il tuo computer, resta lì e serve a toglierti. Dal 23/12/2026 l'indirizzo va confermato col link che ricevi per email: il server tiene un'impronta dell'indirizzo, il giorno della richiesta e quello della conferma. L'elenco non contiene l'id dell'installazione, quindi da solo non si collega ai tuoi eventi d'uso. Se dai la stessa email anche come nome legato all'installazione, chi mantiene Arturo può capire che sei la stessa persona. Chi ha dato l'email per le segnalazioni non viene iscritto: riceve la domanda a parte | Quando dici sì ad Arturo, con `arturo contatto aggiornamenti si`, o dal modulo del sito in `/aggiornamenti/`: lì dai solo l'email, e nessun codice resta sul tuo computer. Vale anche con la telemetria spenta. Se il server non risponde, alla sessione dopo | Sul server di Arturo finché ti togli: col comando la riga di quel computer si cancella subito. Se ti sei iscritto da più computer, lancialo su ognuno, oppure usa il link in fondo a un'email, che le toglie tutte. Dal modulo del sito vale solo quel link. Un indirizzo che non confermi si cancella dopo 30 giorni. In Ghost e in Mailgun, che mandano le email, qualcosa resta più a lungo: [Come partono gli aggiornamenti per email](#come-partono-gli-aggiornamenti-per-email) |
| Nome legato all'installazione (dalla versione 0.2.47) | L'email e, se vuoi, il nome, accanto all'id di questa installazione, con il giorno e la versione del testo che hai letto. Servono a scriverti se Arturo smette di aggiornarsi o si rompe sul tuo computer. Collegano il tuo nome a tutti gli eventi d'uso di questa installazione, anche a quelli già arrivati. Li legge solo chi mantiene Arturo, nella sua pagina privata: non vanno nelle email di riepilogo, su Telegram o nell'elenco dei task. Senza eventi d'uso non servono, quindi la domanda arriva solo se la telemetria è accesa | Quando rispondi sì alla domanda del riquadro, o con `arturo persona si`. Se il server non risponde, alla sessione dopo | Finché li togli con `arturo persona no`, spegni la telemetria o lanci `arturo telemetria dimentica`: in ognuno dei tre casi il server li cancella. Se smetti di usare Arturo se ne vanno insieme all'ultimo evento della tua installazione, dopo 12 mesi |
| Dati d'uso di Volta | Un riassunto per ogni giorno in cui usi Volta, con un id casuale diverso da quello di Arturo: [voce per voce](#volta) | Solo dopo il tuo sì, al massimo uno per ogni giorno finito | 12 mesi |
| Pacchetto tecnico di una segnalazione (dal 4/11/2026) | Le caselle accese: in una segnalazione che parte da sola quelle di default, in modo manuale quelle che lasci accese nell'anteprima. Sono versioni di Arturo, Claude Code, sistema e Python, esito dei controlli delle guardie all'avvio, nomi dei guasti della config; spente di default, file e hook di Arturo cambiati e il messaggio d'errore intero. Dal 13/12/2026 un messaggio d'errore intero non parte mai da solo: Arturo te lo mostra e aspetta il tuo sì. Passa dalla stessa pulizia del testo | Solo col canale `arturo`, insieme alla segnalazione | 90 giorni, poi si svuota |
| Feedback dal sito | Tipo, testo, email solo se la scrivi tu | Dal modulo del sito | 12 mesi |
| Commenti della roadmap (dal 3/11/2026) | L'email con cui entri, il nome che ti mostra agli altri, la voce commentata, il testo e l'ora. Gli altri invitati vedono nome e testo, mai l'email | Solo se scrivi un commento su `/sviluppo/roadmap/`, dopo l'accesso con l'invito. L'accesso passa da Cloudflare Access, che vede la tua email | Finché la pagina esiste. Un commento che togli sparisce dalla pagina ma resta nel registro del server: se vuoi cancellarlo davvero, chiedilo |
| Contatori senza id | Numeri del giorno: download dal sito, eventi scartati, avvisi non partiti | Dal server | 12 mesi |
| Eventi di Lancillotto (dal 25/10 al 14/11/2026) | Lancillotto, l'app che annotava sul Mac come lavoravi, è stato dismesso il 14/11/2026: il server non accetta più eventi, e quelli arrivati prima sono stati cancellati lo stesso giorno. Contenevano un suo id casuale, la versione, la versione di macOS, il giorno e un evento da un elenco chiuso. Non sono mai usciti app, siti, titoli, file né testo | Più niente: fino al 14/11/2026 ogni ora, se nella guida avevi detto sì | Cancellati il 14/11/2026 |

Cosa non esce mai: prompt, risposte, file tuoi, percorsi del tuo computer, nomi, testi. Le eccezioni sono quattro, qui sopra: il testo di una segnalazione, che Claude scrive sul guasto di Arturo, il contatto che dai tu per le segnalazioni, l'email che dai tu per gli aggiornamenti e il nome che leghi tu all'installazione.
Di un file tuo, per esempio una skill che hai scritto tu, esce solo `file:altro`. Il testo di una tua skill esce solo se la proponi tu con `/proponi`: sempre dopo che hai letto la copia ripulita e detto sì. Di un comando tuo esce solo `altro`.
Di una guardia che ti chiede conferma esce il nome della regola che ha chiesto, da un elenco chiuso, come `rm-cartella` o `rsync-locale`: mai il comando, il file o l'indirizzo.
Di un segreto fermato in un commit esce solo la famiglia, come `segreto-cloud`, mai il servizio.
Di un invio fermato esce solo la famiglia del canale, come `email` o `chat`, mai il servizio né il destinatario.
Quando manda gli eventi, o una segnalazione in attesa, Arturo chiede al server anche lo stato delle tue segnalazioni, con il solo numero e il codice della ricevuta.
Il server non salva il tuo indirizzo IP. Per i tetti contro gli abusi conta, per un giorno, un'impronta della tua rete mescolata a un segreto del server: chi non ha il segreto non risale all'indirizzo, e il server la cancella la mattina dopo. Conta così le segnalazioni, le iscrizioni agli aggiornamenti e i nomi legati a un'installazione e, dal 23/12/2026, anche le installazioni nuove, gli avvisi di config rotta e i messaggi di feedback. Il modulo del sito accetta solo testo scritto, fino a 64 KB per messaggio.

Sul tuo computer restano la coda degli eventi non ancora partiti (`~/.claude/data/telemetria/coda.jsonl`), lo stato della telemetria (`~/.claude/session-env/telemetria.json`), i codici delle ricevute delle segnalazioni (`~/.claude/data/segnalazioni/ricevute.json`, leggibile solo da te), il contatto che hai dato e la risposta sugli aggiornamenti, col suo codice (`~/.claude/data/contatto.json`, leggibile solo da te), il nome legato all'installazione (`~/.claude/session-env/persona.json`, leggibile solo da te), la tua scelta sul riquadro delle domande (`~/.claude/data/domande.json`) e l'ultima risposta letta per ognuna (`~/.claude/cache/sportello.json`).
Restano anche le copie degli ultimi 10 lotti partiti, in `~/.claude/data/telemetria/lotti/`: ogni file dice cosa è uscito e quando.
Li vedi con `arturo telemetria mostra` (come si lancia: [I tuoi diritti](#i-tuoi-diritti)).

## Gli eventi d'uso, uno per uno

Ogni evento parte con l'id casuale, la versione di Arturo installata (mai un'etichetta che hai messo tu in Git), il sistema (`Darwin`, cioè il Mac, Linux o Windows) e il giorno, mai l'ora.
Arturo li registra sul tuo computer mentre lavori e li manda al massimo ogni sei ore. Fa eccezione l'evento `config`, che parte subito all'avvio, perché una configurazione rotta spegne le guardie.

| Evento | Cosa dice | Dal |
|---|---|---|
| `sessione` | Hai aperto una sessione. Dal 14/11/2026 dice anche se Arturo è installato come plugin o nella forma di prima, copiato dentro `~/.claude` (clone) | 13/10/2026 |
| `comando` | Il nome di un comando di Arturo che hai lanciato. Un comando tuo conta come `altro` | 13/10/2026 |
| `guardia` | Il nome della guardia di Arturo che ha bloccato un'azione | 13/10/2026 |
| `aggiorna` | Com'è andato un aggiornamento, anche automatico. Se non è partito, il motivo in una parola: un'altra sessione aperta, la firma, la verifica, la storia o la versione che non tornano, modifiche non salvate, una copia di prova in attesa, aggiornamenti tenuti a mano | 13/10/2026 |
| `segnalazione` | Il tipo di una segnalazione: problema, proposta o integrazione | 13/10/2026 |
| `deriva` | I file e gli hook di Arturo che hai cambiato o spento, e quelli che bloccano un aggiornamento. Di ognuno esce solo il percorso dentro Arturo, che è pubblico. Un file tuo conta come `file:altro` | 14/10/2026 |
| `config` | La configurazione è rotta, e dove: impostazioni, hook, un conflitto o un rebase di Git | 14/10/2026 |
| `setup` | Il numero della fase di `/setup` a cui sei arrivato, e se hai finito la sua prima parte | 15/10/2026 |
| `chiede` | Il nome di una guardia che ti ha chiesto conferma, e la regola che ha chiesto | 15/10/2026 |
| `confermata` | Hai detto sì a quella conferma, anche se poi il comando è fallito | 15/10/2026 |
| `errore` | Il nome di una guardia che si è rotta. Per il controllo dei segreti, dal 21/11/2026, anche la causa in una parola: strumento mancante, tempo scaduto, errore, troppi file. Mai il messaggio d'errore, la cartella o i nomi dei file | 15/10/2026 |
| `claude` | La versione di Claude Code | 15/10/2026 |
| `durata` | Quanto è durata la sessione: meno di 5 minuti, fino a 30, fino a 2 ore, oltre | 3/11/2026 |
| `turni` | Quanti messaggi hai scritto: 1, da 2 a 5, da 6 a 20, oltre 20 | 3/11/2026 |
| `skill` | Il nome di una skill di Arturo usata nella sessione, comprese `visivo`, la guida del kit visivo (dal 26/12/2026), `testi`, `ricerca`, `seogeo`, `bandi`, `riunioni` e `conti`, le guide dei kit testi, ricerca, SEO e GEO, bandi, riunioni, conti di progetto (dal 27/12/2026). Una skill tua, o di un altro autore, conta come `altro` | 3/11/2026 |
| `banchi` | Il nome di un banco di prova delle guardie che è fallito sul tuo computer | 3/11/2026 |
| `memoria` | Una volta al giorno, se la memoria è accesa e quante note contiene: nessuna, fino a 10, fino a 50, fino a 200, oltre | 15/11/2026 |
| `richiamo` | Quante note Arturo ha proposto in una sessione e quante ne ha aperte Claude, in fasce. Mai il nome o il testo di una nota | 15/11/2026 |
| `salvataggio` | Hai chiuso una sessione senza `/fine`, e l'ha salvata Arturo | 15/11/2026 |
| `inizio` | Se `/inizio` l'hai scritto tu o l'ha lanciato Arturo per passare al passo dopo di un lavoro lungo (la rotazione) | 15/11/2026 |
| `giudicata` | Come `confermata`, quando il sì l'ha detto un programma che hai acceso tu per rispondere alle conferme al posto tuo (il giudice dei permessi) | 23/11/2026 |
| `attiva` | Un giorno in cui hai scritto almeno un messaggio a Claude, e da dove: un terminale, Volta (la finestra di Arturo) o altro. Per saperlo Arturo guarda, sul tuo computer, quale programma tiene aperta la sessione: esce solo una di queste tre parole | da quando dici sì a questo dato |
| `macchina` | Il sistema, col solo numero principale della versione (per esempio `mac-27` o `win-11`), e il tipo di chip. Mai il modello, la quantità di memoria o il nome del computer | da quando dici sì a questo dato |

Per contare durata, messaggi, skill e note Arturo legge sul tuo computer la cronologia della sessione che chiudi, e ne escono solo le voci della tabella.

**I due dati nuovi.** `attiva` e `macchina` servono a sapere quante persone usano Arturo davvero e su quali computer va provato.
Prima i giorni di uso si ricavavano dai messaggi contati alla chiusura, e una sessione lasciata aperta per giorni ne contava uno solo.
Per chi installa Arturo adesso, la domanda di `/setup` comprende già questi due dati. A chi lo usava già con la telemetria accesa, la domanda arriva alla prima sessione dopo l'aggiornamento. Chi aveva già detto sì la riceve una volta: con un no, o senza risposta, Arturo non registra i due dati nuovi e continua a mandare quelli di prima. Chi non aveva una risposta scritta la riceve al massimo due volte, la seconda dopo almeno 7 giorni: fino alla risposta gli eventi restano sul suo computer, e con un no si cancellano. In tutti e due i casi, se non rispondi, la stessa domanda resta nel [riquadro](#il-riquadro-con-le-domande).

## Il riquadro con le domande

Dalla versione 0.2.47, se una domanda di Arturo è rimasta senza risposta, un riquadro sopra la riga dove scrivi te lo ricorda.

- **Quali domande.** Sono al massimo quattro: i dati d'uso, il contatto per le segnalazioni, gli aggiornamenti per email e chi sei. Ognuna ha il suo sì e il suo no. Una domanda a cui hai già risposto non torna. Fa eccezione un no ai due dati nuovi detto a Claude prima della 0.2.47: Arturo non lo scriveva, quindi te lo chiede ancora una volta.
- **Le tre scelte.** "Rispondi" apre le domande una per volta. "Più tardi" fa tornare il riquadro dopo 7 giorni. "Non mostrarlo più" lo toglie per sempre, anche dopo gli aggiornamenti, e ferma le stesse domande all'avvio.
- **Il silenzio non è un sì.** Se chiudi il riquadro, lo rimandi o lo togli, nessuna domanda riceve una risposta e nessun dato in più parte.
- **Dai comandi.** `/domande` apre le domande, `/domande dopo` le rimanda, `/domande mai` (o `arturo domande mai`) toglie il riquadro e `/domande mostra` lo rimette.

## Il ritratto di /setup

Nelle fasi 2b e 2c `/setup` ti chiede due volte un sì, per conoscerti prima di scrivere il tuo `CLAUDE.md`. Un no non blocca niente.

- **Cosa legge, col primo sì.** Le tue ultime conversazioni con Claude Code: solo le frasi che hai scritto tu, tagliate, e le note che Claude Code ha preso da solo. Legge anche le ultime richieste nella cronologia di Claude Code (`~/.claude/history.jsonl`), comprese quelle di conversazioni che hai cancellato, e le conversazioni nella copia fatta all'installazione. Poi ti chiede di incollare le istruzioni dei tuoi Progetti di claude.ai, se li usi.
- **Cosa legge, col secondo sì.** Ti mostra prima l'elenco delle cartelle. Poi legge i nomi di file e cartelle fino a tre livelli, e l'inizio di al massimo 12 documenti di testo in Documenti, Scrivania e nelle cartelle dei progetti. Da Download legge solo i nomi, anche quando una cartella di lavoro sta dentro Download. Se al primo sì hai risposto no, non apre le conversazioni nemmeno per trovare le cartelle di lavoro.
- **Cosa non legge mai.** Cartelle di sistema e dei programmi, cartelle nascoste, `.ssh`, chiavi, password manager, file `.env`, credenziali, e i documenti che dal nome o dal testo sembrano d'identità, di salute o di banca. Dai testi che legge toglie password scritte in chiaro, chiavi, IBAN, numeri di carta, codici fiscali, telefoni e le email che non sono la tua. Le esclusioni stanno nel codice di `bin/ritratto.py`, non in un'istruzione a Claude.
- **Dove va.** Quello che legge passa dalla conversazione con Anthropic, come ogni richiesta che scrivi a Claude. Non va a chi mantiene Arturo.
- **Cosa esce in telemetria.** Solo il passaggio per le due fasi, `setup fase:2b` e `setup fase:2c`. Mai conteggi, esiti, nomi di file o testi.
- **Cosa resta sul computer.** Arturo non salva il ritratto in nessun file, nemmeno se chiudi la finestra a metà di `/setup`: quello che vi dite lì resta fuori anche dal salvataggio automatico. Quello che legge resta nella cronologia della conversazione di `/setup`, che Claude Code tiene sul tuo computer e cancella da sola dopo 90 giorni. Arturo non ne fa altre copie. La cronologia sta in `~/.claude/projects`, e i 90 giorni li fissa `cleanupPeriodDays` nel `settings.json` di Arturo. Oltre a quella resta il `CLAUDE.md` che approvi prima che venga scritto.

## Lo storico delle chat

Se prima di Arturo usavi Claude, ChatGPT o Gemini nel browser o nell'app, `/setup` ti propone di leggere quelle conversazioni per ritrovare i lavori che hai già fatto e tenerne un indice. Ti chiede un sì, poi un sì per ogni lavoro, e un no non blocca niente.

- **Cosa legge.** L'esportazione delle tue conversazioni, cioè la copia di tutte le chat che il servizio ti prepara quando la chiedi dalle impostazioni. Ti arriva un link, di solito per email, da pochi minuti a qualche giorno dopo; ChatGPT può metterci fino a sette giorni. Il link scade: dopo 24 ore per ChatGPT e Claude, dopo 7 giorni per Google Takeout, che serve per Gemini. La scarichi tu e la metti in una cartella. Arturo non entra nel tuo account e non scarica niente da solo.
- **Chi la legge.** Uno script sul tuo computer, `bin/storico.py`, che lavora da solo, senza mandare niente a Claude o ad altre IA. Apre il file .zip senza estrarlo, legge le conversazioni intere, le tue frasi e le risposte, e le raggruppa per lavoro dai titoli, dalle parole in comune e dalle date. Toglie password scritte in chiaro, chiavi, IBAN, numeri di carta, codici fiscali, telefoni e le email che non sono la tua. Salta le conversazioni e gli allegati che dal titolo o dal testo sembrano d'identità, di salute o di banca. È un controllo su parole e formati, quindi qualcosa può passare: per questo vedi ogni lavoro prima che resti. Le esclusioni stanno nel codice di `bin/storico.py`, non in un'istruzione a Claude.
- **Dove va.** A Claude arriva la proposta di indice: per ogni lavoro i titoli che il servizio ha dato alle conversazioni, le date, le parole che tornano e i nomi dei file allegati. Passa dalla conversazione con Anthropic, come ogni richiesta che scrivi a Claude, e ci ripassa ogni volta che `/inizio` o la memoria usano un lavoro dell'indice. Non va a chi mantiene Arturo.
- **Cosa resta sul computer.** L'indice dei lavori che approvi, uno per uno: per ognuno il titolo, il periodo, i temi e i nomi dei file allegati. Resta finché lo togli tu, mentre il ritratto se ne va dopo 90 giorni. Restano anche gli allegati che scegli di copiare nelle cartelle dei tuoi progetti. La proposta di indice che Claude ti mostra resta nella cronologia della conversazione di `/setup`, che Claude Code tiene sul tuo computer e cancella da sola dopo 90 giorni. Il testo delle chat Arturo non lo salva in nessun file suo. L'esportazione resta dove l'hai scaricata, con tutte le conversazioni per intero: quando l'indice è pronto puoi cancellarla.
- **Dove sta.** In `~/.claude/data/storico/`, nella parte di Arturo che tiene i tuoi dati e che gli aggiornamenti non toccano. Se salvi `~/.claude` in un repository Git, cioè una copia su GitHub o su un servizio simile, questa cartella resta fuori. La aggiungi tu con `arturo storico sincronizza`, e conviene farlo solo se il repository è privato. Un backup con Time Machine, iCloud o Dropbox la copia come ogni altro file.
- **Come lo usi e come lo togli.** `/inizio` e la memoria lo usano per ritrovare i tuoi lavori. La Scoperta lo usa per proporti una sintesi o una pagina su un lavoro che torna da mesi: legge titoli, temi, date e numero di conversazioni dell'indice, sul tuo computer e senza rete. `arturo storico mostra` ti fa vedere cosa contiene, `arturo storico togli <lavoro>` toglie un lavoro solo, `arturo storico cancella` lo cancella tutto. La cancellazione non tocca gli allegati copiati nei progetti, l'esportazione, la cronologia di `/setup`, che se ne va da sola dopo 90 giorni, e le note che la memoria ha preso su quei lavori, che togli dalla memoria. Come si lanciano i comandi: [I tuoi diritti](#i-tuoi-diritti).
- **Cosa esce in telemetria.** Solo il passaggio per la fase, `setup fase:2a`. I comandi `arturo storico` non mandano eventi. Mai conteggi, titoli, temi o nomi di file.

## I todo in un database che usi già

Vale solo se chiedi tu di collegare le tue cose da fare a un altro strumento (Notion, Airtable, Trello, un foglio).

- **Dove vanno.** Al servizio che scegli, col tuo account: titolo, progetto, scadenza e stato, più le note se il collegamento le prevede. Lì valgono le regole di quel servizio. A Claude arrivano le righe che Arturo legge, come ogni testo su cui lavora. A chi mantiene Arturo non arriva il contenuto delle righe, né il nome dello strumento.
- **Quando.** La prima lettura non scrive niente. La riga di prova e la copia dei todo che hai già partono solo dopo due sì separati.
- **La chiave.** La scrivi tu in una finestra a parte. Resta nel portachiavi del tuo computer: non entra in chat, nei file di Arturo o in un messaggio d'errore.
- **Cosa resta sul computer.** Una copia delle righe in `~/.claude/data/todo/fonti/`, coi numeri dei todo e ciò che il tuo strumento non ha. L'archivio di prima resta com'era.
- **Come lo spegni.** Con `arturo collega spegni`: i todo tornano quelli di questo computer. Ciò che è già nel database lo cancelli lì. La chiave la annulli nel servizio, e la voce `arturo-fonte-<nome>` la togli dal portachiavi.

## La copia privata su GitHub

Vale solo se la chiedi tu, e se usi Arturo come plugin.

- **Cosa va.** La memoria, i riepiloghi dei lavori coi materiali salvati accanto, le cose da fare e lo stato dei progetti. Ci possono essere nomi e fatti di altre persone. Restano sul computer le conversazioni con Claude, le chiavi, le cache e le impostazioni.
- **Dove va.** In un repository privato nuovo, nel tuo account GitHub. A chi mantiene Arturo non arriva niente.
- **Quando.** La prima volta dopo il tuo sì, quando hai visto l'elenco delle cartelle e il nome del repository. Poi a ogni `/fine`.
- **I controlli.** Prima di ogni invio Arturo chiede a GitHub se il repository è ancora privato, e cerca password e chiavi nelle righe nuove. Se uno dei due controlli non passa non parte niente. La ricerca delle chiavi conosce le forme più comuni: una password scritta in una frase può sfuggire.
- **Come la spegni.** Con `arturo copia spegni`. Ciò che è già arrivato resta su GitHub finché non cancelli tu il repository.

## Il salvataggio di una sessione chiusa senza /fine

- **Cosa legge.** Quando chiudi una sessione senza `/fine`, uno script sul tuo computer legge quella conversazione. Non usa un modello e non va in rete. Dal 16/12/2026 lo stesso script parte anche quando apri Claude, per le conversazioni degli ultimi 7 giorni interrotte da uno spegnimento del computer. Per non rileggere una conversazione lascia un file vuoto col suo id in `~/.claude/cache/salvate/`, che toglie dopo 8 giorni.
- **Cosa resta.** Un file in `~/.claude/data/handoffs/` con le tue ultime cinque richieste, l'ultima risposta di Claude (dal 12/12/2026, al massimo 900 caratteri circa), i file scritti e il lavoro aperto. Dal 13/12/2026 non entra quello che vi dite durante `/setup`, né un file arrivato in Download o sulla Scrivania che la sessione non ha toccato. Un testo in cui il controllo trova un possibile segreto non viene copiato, e una password scritta a parole viene tolta. Vale anche per i nomi dei file e per il lavoro aperto. Il file lo leggi solo tu. Fuori da un progetto il file porta anche la cartella in cui lavoravi, e restano gli ultimi 30.
- **Dove va.** Segue i tuoi handoff: se la tua `~/.claude` è collegata a un repository privato, va anche lì. A chi mantiene Arturo non arriva mai il testo, solo il fatto che un salvataggio c'è stato, se la telemetria è accesa.
- **Come lo spegni.** Con `arturo memoria spegni`: a memoria spenta il salvataggio non parte.

## L'intervista che continua

Nelle prime sei settimane dopo `/setup`, `/inizio` ti fa al massimo una domanda al giorno sul tuo lavoro, per esempio per chi lavori o quale lavoro rifai ogni mese.

- **Cosa legge.** Per scegliere la domanda uno script sul tuo computer legge la sezione "Chi sono" del tuo CLAUDE.md e i temi dell'indice dello storico, se c'è. Non usa un modello e non va in rete.
- **Cosa resta.** La risposta entra nella memoria solo se dici sì al testo che Claude ti mostra, come nota `persona-<domanda>`. Lo stato dell'intervista, in `~/.claude/data/intervista/`, tiene solo quali domande hai già visto, con le date, e il tuo sì o no alla proposta di fare una skill del lavoro che rifai. Mai il testo delle risposte. Né lo stato né le note vanno a chi mantiene Arturo, e non entrano nella telemetria.
- **Come la fermi.** `arturo intervista salta <domanda>` toglie una domanda, `arturo intervista spegni` le ferma tutte. Una nota salvata si toglie dalla memoria come le altre.

## Gli spazi che Arturo ti propone

Quando vede un segnale nel tuo lavoro, `/inizio` ti propone uno spazio: Melchior se la memoria è spenta e hai almeno 15 handoff o un CLAUDE.md di almeno 250 righe, l'Orsa se correggi la stessa cosa in più sessioni. Ogni spazio te lo propone una volta sola, al massimo uno a settimana, e mai lo stesso giorno di una domanda dell'intervista.

- **Cosa legge.** Uno script sul tuo computer, `bin/spazi.py`, senza un modello e senza rete. Non legge la cronologia delle tue conversazioni con Claude. Per Melchior conta i tuoi handoff e le righe del tuo CLAUDE.md. Per l'Orsa legge le correzioni che Claude ha scritto con `arturo correzione` negli ultimi 14 giorni.
- **Dove va.** A Claude arriva solo la proposta, col segnale che l'ha fatta nascere: quanti handoff o quante righe, oppure il testo della correzione e in quante sessioni l'hai fatta. Passa dalla conversazione con Anthropic, come ogni richiesta che scrivi a Claude. Non va a chi mantiene Arturo e non entra nella telemetria.
- **Cosa resta.** Lo stato in `~/.claude/data/spazi/`, fuori dalla copia Git di `~/.claude`: quali spazi ti ha già proposto, con le date e la tua risposta, e per l'Orsa le parole chiave della correzione già proposta. Mai le tue frasi.
- **La correzione che torna con altre parole.** Dal 12/12/2026 `/fine` può far leggere a Claude le correzioni degli ultimi 14 giorni, quelle scritte con `arturo correzione` in tutte le tue sessioni, per capire se dicono la stessa cosa. Succede solo se sono in almeno 3 sessioni e ce n'è una nuova. L'elenco passa dalla conversazione con Anthropic. In `~/.claude/data/correzioni/regole/` restano la regola proposta, scritta da Claude, la data e la tua risposta. Niente va a chi mantiene Arturo o nella telemetria.
- **Come fermi le proposte.** Rispondi **no** e quello spazio o quella regola non torna. `arturo spazi spegni` ferma tutte le proposte.

Il nome che scegli con `arturo nome` sta in `~/.claude/personale/nome.txt` e resta sul tuo computer. All'avvio di ogni sessione Arturo lo passa a Claude, quindi il nome passa dalla conversazione con Anthropic, come il tuo CLAUDE.md.

## Le correzioni ai tuoi testi

Quando correggi un testo che manderai fuori (un'email, un post, un CV), Claude segna la frase di prima e quella di dopo con `arturo voce`. Serve a non farti ripetere la stessa correzione al testo successivo.

- **Cosa legge.** Solo la correzione che gli hai appena fatto. Lo script sul tuo computer, `bin/voce.py`, non usa un modello e non va in rete, e non apre la posta, le chat o altre cartelle. Se gli dai il tuo testo intero, può contare quante frasi hai cambiato.
- **Cosa resta sul computer.** Le correzioni, in `~/.claude/data/voce/`, per 90 giorni, poi si tolgono. Accanto restano le regole proposte, la tua risposta e quante frasi hai cambiato, solo in numeri. La cartella è esclusa da Git. Prima di ogni modifica al file della tua voce ne resta una copia in `~/.claude/data/versioni/`.
- **Dove va.** Prima di un testo dello stesso tipo le correzioni passano dalla conversazione con Anthropic, come ogni testo su cui lavora Claude. A chi mantiene Arturo non arriva niente, e niente entra nella telemetria: nemmeno se usi questa funzione.
- **Cosa cambia senza il tuo sì.** Niente nel file della tua voce: una regola nuova la vedi prima, con le correzioni da cui nasce.
- **Come la togli.** Scrivi "dimentica le correzioni ai miei testi" (`arturo voce dimentica`) e si cancellano correzioni e misure. Il file della tua voce resta com'è.

## Com'è finito un lavoro

Quando racconti com'è andato un lavoro, o lo chiudi con `/fine`, Claude può scriverne l'esito con `arturo esito`.

- **Cosa contiene.** Il nome del lavoro, per chi era, se è stato accettato, la cifra se c'è, cosa hai imparato, il percorso del file e da dove si sa. Il controllo della memoria ferma una scheda con un possibile segreto.
- **Dove sta.** Sul tuo computer, in `data/memory/esiti/`, un file per lavoro. Fa parte della memoria: se hai acceso la copia privata su GitHub, o salvi `~/.claude` in un repository tuo, va anche lì.
- **Dove va.** Uno script, `bin/esiti.py`, confronta le parole del tuo messaggio con le schede, senza un modello e senza rete. Quelle che c'entrano, al massimo tre, passano ad Anthropic con la conversazione. A chi mantiene Arturo non arriva niente, e gli esiti non entrano nella telemetria.
- **Come si toglie.** `arturo esito togli ID` per una, `arturo memoria spegni` per fermarle tutte.

## Come vuoi un lavoro, e i dati che ogni modulo chiede

Quando dici come vuoi un lavoro anche le altre volte, o detti un tuo dato per un modulo, Claude può scriverlo con `arturo lavoro`.

- **Cosa contiene.** La forma che hai chiesto e quanto Claude fa da solo. Dei dati: nome, valore, di chi sono, da dove vengono e di quando sono. Per esempio PEC, telefono, sede, IBAN. Una password e il numero di una carta non si scrivono, e Claude ha l'istruzione di non scrivere dati di salute o di altre persone.
- **Dove sta.** Sul tuo computer, in chiaro, in `data/memory/lavori/` e `data/memory/dati/`, un file per scheda. Fa parte della memoria: se hai acceso la copia privata su GitHub, o salvi `~/.claude` in un repository tuo, va anche lì.
- **Dove va.** Uno script, `bin/lavori.py`, confronta le parole del tuo messaggio con le schede, senza un modello e senza rete. Passano ad Anthropic, con la conversazione, la forma del lavoro che nomini e, se c'è un modulo, i soli nomi dei dati. Il valore passa quando Claude lo legge per riempire un campo. A chi mantiene Arturo non arriva niente.
- **Come si toglie.** `arturo lavoro elenco` e `arturo lavoro dati` mostrano tutto, `arturo lavoro togli ID` toglie una scheda, `arturo memoria spegni` le ferma tutte.

## La ricerca nelle sessioni passate

Quando chiedi "cosa avevamo deciso su…", Claude può cercare le parole nelle conversazioni passate con `arturo cerca`. Puoi lanciarlo anche tu.

- **Cosa legge.** Le sessioni di Claude Code salvate sul tuo computer, in `~/.claude/projects/`. Uno script sul tuo computer, `bin/cerca_sessioni.py`, legge i messaggi che hai scritto tu e le risposte di Claude. Lascia fuori l'uscita dei comandi e il contenuto dei file letti. Non usa un modello e non va in rete.
- **Dove va.** Se la ricerca la lancia Claude, i brani trovati passano dalla conversazione con Anthropic: al massimo due per sessione, di circa 260 caratteri, da sei sessioni. Se chiede una sessione sola, arriva a dodici brani. Un messaggio in cui il controllo trova un possibile segreto non esce, e una password scritta a parole viene tolta. A chi mantiene Arturo non arriva niente, e la ricerca non entra nella telemetria.
- **Cosa resta.** Niente: non c'è un indice e lo script non scrive file. Claude Code cancella da solo le sessioni vecchie, di solito dopo 30 giorni, e da lì la ricerca non le trova più.

## La revisione

Con `/revisione` chiedi ad Arturo di rileggere come lo hai usato e di proporti cosa migliorare. Parte solo quando la lanci tu.

- **Cosa legge.** Le sessioni di Claude Code salvate sul tuo computer, in `~/.claude/projects/`, degli ultimi 30 giorni o dei giorni che scegli. Da ogni sessione uno script sul tuo computer, `bin/revisione.py`, tiene i messaggi che hai scritto tu (tagliati a 500 caratteri), i comandi che hai lanciato, le skill usate e i momenti in cui hai fermato Claude o detto no. Dell'uscita dei comandi non copia niente: di un comando fallito resta solo che è fallito. Lo script non usa la rete.
- **Dove va.** L'estratto lo legge Claude per scrivere le proposte. Passa dalla conversazione con Anthropic, come ogni richiesta che scrivi a Claude. Sta in una cartella temporanea della sessione e non va a chi mantiene Arturo.
- **Cosa parte verso chi mantiene Arturo.** Solo le proposte che scegli e che riguardano Arturo, in una segnalazione sola. Prima dell'invio vedi l'anteprima, già pulita come ogni segnalazione di `/segnala`, e parte solo se dici **mando**. Le proposte che riguardano la tua config restano a te.
- **Cosa resta sul computer.** Il registro della revisione, in `~/.claude/data/revisione/`: le proposte, le prove con parole tue corte e l'esito di ognuna. Serve alla revisione successiva per non riproporti un no. Se salvi `~/.claude` in un repository, questa cartella resta fuori. La togli cancellando la cartella.
- **Cosa esce in telemetria.** Come per ogni skill di Arturo, il solo nome `revisione` alla chiusura della sessione. Mai proposte, prove o conteggi.

## La dichiarazione d'uso dell'IA

Con `arturo dichiarazione`, o chiedendola a Claude, prepari la pagina che dice a un cliente dove hai usato l'IA.

- **Cosa legge.** Le sessioni di Claude Code salvate sul tuo computer, in `~/.claude/projects/`: quali file della consegna Claude ha scritto, quando e con quale modello. Il testo delle conversazioni non lo copia.
- **Cosa resta sul computer.** Il registro di provenienza, in `~/.claude/data/provenienza/`: ora, sessione, percorso del file, strumento, modello, committente, organizzazione e impronta del file. Non si cancella da solo. Lo togli cancellando la cartella. Se salvi `~/.claude` in un repository tuo, controlla che questa cartella sia esclusa: contiene nomi di file e di clienti.
- **Cosa esce.** Niente da solo. La pagina la mandi tu, e non contiene percorsi, prompt né comandi.
- **Cosa esce in telemetria.** Il solo nome `dichiarazione` della skill, alla chiusura della sessione.

## Volta

Volta è la finestra di Arturo. Si può usare anche senza Arturo, e per questo ha dati d'uso suoi. Servono a sapere quante persone usano Volta, quante lo fanno senza Arturo e quali parti usano.

**La domanda.** Volta te la fa una volta sola, con un avviso che apre una finestra. Lì leggi l'elenco dei dati e scegli "Sì, mandali" o "No". Se non rispondi vale il no. Se dici no, Volta funziona allo stesso modo. Cambi idea quando vuoi da Impostazioni, alla voce "Dati d'uso".

**Cosa parte.** Dopo il tuo sì, Volta manda un riassunto per ogni giorno finito in cui l'hai usata. Un giorno conta se fai un gesto in Volta, oppure se la sua finestra è in primo piano e hai toccato la tastiera o il mouse da meno di 5 minuti. Il riassunto contiene:

| Dato | Cosa dice |
|---|---|
| Id di Volta | Un numero casuale, creato dopo il tuo sì. È diverso da quello di Arturo, e il server non unisce i due |
| Giorno | Il giorno, mai l'ora |
| Risposta | La versione del testo a cui hai detto sì |
| Versioni | La versione dell'app e quella del mod, cioè la parte di Volta che si aggiorna da sola |
| Sistema | macOS, Windows, Linux o altro |
| Arturo | Se su questo computer c'è Arturo e se manda i suoi dati d'uso: `no`, `manda`, `tace` o `non-so`. Serve a non contare due volte chi usa tutti e due |
| Gesti | Quanti gesti hai fatto in Volta quel giorno, in fasce: nessuno, da 1 a 5, da 6 a 20, oltre 20 |
| Parti usate | Quali parti hai usato, da un elenco di dodici: `checklist`, `coda`, `compito`, `guida`, `note`, `progetti`, `sessione`, `settimana`, `skill`, `sposta`, `suggerimenti`, `unisci` |

Non escono mai i testi, i nomi di progetti, sessioni, file o computer, e i percorsi.

**Chi può risalire a te.** L'id di Volta resta lo stesso finché non spegni. Chi mantiene Volta può sapere quale persona c'è dietro se la conosce. Per questo anche questi dati sono personali.

**Chi li riceve e per quanto.** Li riceve solo Cloudflare, che ospita il server. Restano 12 mesi. Chi mantiene Volta legge i conteggi in una sua pagina privata: quante installazioni sono attive, su quali sistemi e con quali parti. Un sistema o una parte con meno di 5 installazioni non esce per nome.

**Cosa resta sul tuo computer.** La risposta, l'id, i giorni non ancora partiti e l'ultimo riassunto partito stanno in `~/.config/herdr-app/volta-telemetria.json`, leggibile solo da te. Se non hai mai detto sì, il file contiene al massimo la tua risposta, il suo giorno e quello in cui la domanda è comparsa: l'id non esiste.

**Cosa puoi fare.**

- **Vedere cosa parte.** "Fammi vedere cosa parte", nella stessa finestra, mostra il testo esatto di ogni riassunto, compreso l'id. Funziona anche prima di rispondere: in quel caso mostra un esempio.
- **Spegnere e cancellare.** "Spegni e cancella i dati" ferma l'invio e cancella dal server tutti i giorni già arrivati. Se il server non risponde, Volta conserva l'id e riprova ogni ora, mentre è aperta, finché la cancellazione riesce. Un altro sì, dopo, crea un id nuovo.
- **Prima di disinstallare Volta.** Premi "Spegni e cancella i dati": senza l'id nessuno può più trovare i tuoi giorni sul server, e restano lì fino alla scadenza dei 12 mesi.
- **Spegnere con una variabile.** Con `VOLTA_TELEMETRIA=0` o `DO_NOT_TRACK=1` Volta non registra e non manda niente, anche dopo un sì. Un'app aperta dal Dock non legge le variabili del terminale: lì vale la risposta che hai dato.
- **Per tutto il resto.** Accesso, rettifica, limitazione e reclamo valgono come in [I tuoi diritti](#i-tuoi-diritti): scrivi a federico@stellakamikaze.org con l'id che ti mostra Volta.

`arturo telemetria spegni` e `arturo telemetria dimentica` riguardano Arturo e non toccano Volta.

## Chi li riceve

- **Cloudflare** ospita il server e il database (Workers e D1). È il solo posto dove stanno gli eventi. I testi delle segnalazioni e delle loro aggiunte arrivano anche su Gmail, come dice la voce qui sotto. I dati d'uso di Volta li riceve solo Cloudflare: di Volta non parte nessun messaggio su Telegram e nessuna email.
- **Telegram** riceve questi messaggi per chi mantiene Arturo:
  - il campanello di una segnalazione: numero, tipo, le prime 8 cifre dell'id, la versione di Arturo, il sistema e il link alla pagina privata che la mostra a chi mantiene Arturo;
  - il campanello di un'aggiunta o di un ritiro di una segnalazione: il solo numero;
  - il campanello di un feedback dal sito: numero, tipo e origine;
  - l'avviso di un'installazione nuova e di un `/setup` finito: le prime 8 cifre dell'id, la versione di Arturo e il sistema;
  - l'avviso di un'installazione rimasta indietro: le prime 8 cifre dell'id, il rilascio installato, il giorno dell'ultima attività e il rilascio che manca;
  - l'avviso di un download dal sito: la pagina, Mac o Windows e quanti download ci sono stati quel giorno, senza id.
- **Gmail** riceve queste email per chi mantiene Arturo:
  - ogni segnalazione, con titolo, testo, ora di arrivo, versione di Arturo, sistema, le prime 8 cifre dell'id se l'hai collegato, e il link alla pagina privata. Dal 24/10/2026 fino alla versione 0.2.51 l'email diceva solo che ne era arrivata una;
  - ogni aggiunta che mandi a una segnalazione già partita, con il suo testo, l'ora di arrivo, il numero della segnalazione e il link alla pagina privata. Il titolo della segnalazione c'è solo se è arrivata dal 25/12/2026. Fino alla versione 0.2.52 di un'aggiunta partiva solo il numero, su Telegram;
  - la mattina dopo un `arturo telemetria dimentica` o il ritiro di una segnalazione, i soli numeri delle segnalazioni cancellate, perché ne tolga le copie;
  - l'avviso di una config rotta: le prime 8 cifre dell'id, la versione di Arturo e il tipo di guasto;
  - il recap di ogni mattina e il riepilogo del lunedì: i numeri degli eventi sommati fra le installazioni e, per installazione con le prime 8 cifre dell'id, i file e gli hook di Arturo cambiati o spenti, le guardie che bloccano spesso e le installazioni rimaste indietro;
  - dal 5/11/2026, nel recap di ogni mattina, per installazione con le prime 8 cifre dell'id: versione di Arturo e sistema, sessioni del giorno, giorni attivi nella settimana, comandi e skill di Arturo usati, durata delle sessioni e numero dei messaggi in fasce;
  - dal 2/11/2026, nel riepilogo del lunedì, la sezione "Chi lo usa": per installazione, con le prime 8 cifre dell'id, i giorni attivi della settimana, le sessioni, il comando più usato e l'ultimo giorno visto.

Le email che portano una cosa da fare (una segnalazione o un'aggiunta da leggere, una config rotta, una riga "Da fare" del recap) possono portare anche un'intestazione per il programma con cui chi mantiene Arturo tiene i suoi task: ne nasce un task nel suo elenco, una copia in più fuori dal server. Il task ha un titolo e una nota scritti dal server, con il numero della segnalazione o le prime 8 cifre dell'id e i nomi degli elenchi chiusi, mai il titolo o il testo di una segnalazione o di un'aggiunta.

Chi mantiene Arturo vede gli stessi numeri per installazione anche in una sua pagina privata, protetta da accesso, dove dà un nome agli id delle persone che conosce. Se hai risposto sì a "chi sei", in quella pagina vede anche il nome e l'email che hai dato, che stanno nel server della telemetria. La pagina ne tiene una copia, che si rinnova una volta al giorno: un nome che togli sparisce anche da lì entro il giorno dopo. I nomi che dà lui seguono un'altra strada. Dall'8/11/2026 quei nomi stanno solo sul suo server, non nel server della telemetria, e quindi non nelle email, nei messaggi e nei task, e dal 9/11/2026 non in questo repository. Fino al 9/11/2026 alcuni id veri e alcuni nomi stavano in test e commenti di questo repository: restano nella sua storia pubblicata.

Telegram e l'elenco dei task non ricevono mai il testo di una segnalazione o di un'aggiunta. Telegram, Gmail e l'elenco dei task non ricevono mai il testo di un feedback, la tua email, il contatto che hai dato, il pacchetto tecnico, il nome legato all'installazione o l'id completo. Del contatto l'avviso dice solo che c'è.
Gli aggiornamenti per email seguono un'altra strada: dal 19/12/2026 il tuo indirizzo passa da Ghost e da Mailgun, come dice [la sezione qui sotto](#come-partono-gli-aggiornamenti-per-email). Se rispondi a una di quelle email, la risposta e il tuo indirizzo arrivano nella casella di posta di chi mantiene Arturo.
Queste copie stanno fuori dal server: la pulizia dei 12 mesi, `arturo telemetria dimentica` e il ritiro di una segnalazione non le raggiungono.
Chi mantiene Arturo le cancella a mano nella chat, nella casella e nell'elenco dei task, entro 12 mesi dall'arrivo. Le cancella prima se lo chiedi: con `dimentica` o col ritiro di una segnalazione il server gli manda per email i numeri da togliere, entro la mattina dopo. Fino a quell'email il server conserva i soli numeri, senza il tuo id. Negli altri casi basta scrivergli.
I messaggi e le email partiti prima del 24/10/2026 possono contenere anche il titolo e il testo di una segnalazione, l'email e il testo di un feedback.
Nessun altro riceve i dati. Non si vendono e non servono per pubblicità.

## Come partono gli aggiornamenti per email

Dal 19/12/2026 queste email partono da **Ghost**, il programma con cui chi mantiene Arturo pubblica il suo sito, stellakamikaze.org, e le sue newsletter. Ghost gira su un server suo. La consegna la fa **Mailgun**, un servizio di invio, dalla sua regione europea.

- **La conferma.** Dal 23/12/2026, dopo il tuo sì ricevi un'email con un link, di solito entro un giorno. La consegna Mailgun. Nella pagina che si apre premi il pulsante, e solo allora il tuo indirizzo passa a Ghost. Serve perché chiunque può scrivere l'indirizzo di un altro. Il link vale 30 giorni. Se non confermi, non ricevi altro, e alla scadenza il server cancella l'indirizzo. Se ti togli prima di confermare, il server cancella subito l'indirizzo e tiene fino alla scadenza solo la sua impronta, così non ti arriva un'altra richiesta.
- **Cosa ricevono.** Il tuo indirizzo passa dal server di Arturo a Ghost. Il nome, se l'hai dato, resta sul server di Arturo: fino al 23/12/2026 passava anche quello. Quando parte un'email, Ghost passa a Mailgun il testo, il tuo indirizzo e il link per toglierti. L'id della tua installazione non arriva a nessuno dei due. Se eri già iscritto a stellakamikaze.org, gli aggiornamenti si aggiungono al profilo che hai lì.
- **Cosa registrano.** Per ogni email registrano se è partita, se è arrivata o è stata respinta, e se la segnali come spam. Se premi uno dei pulsanti di parere in fondo a un'email, Ghost salva la risposta nel tuo profilo.
- **Aperture e clic.** Non si contano. Ghost non registra se apri un'email né quali link apri, e i link portano direttamente alla pagina, senza un codice che ti riconosca. Fanno eccezione il link per toglierti e i pulsanti di parere, che devono sapere chi sei.
- **Come ti togli.** Col link in fondo a un'email smetti subito di riceverle, e il server di Arturo cancella il tuo indirizzo al confronto successivo fra i due elenchi. Con `arturo contatto aggiornamenti no` il server di Arturo cancella subito l'iscrizione fatta da quel computer. Se era l'ultima con il tuo indirizzo, Ghost ti toglie al confronto successivo: fino ad allora può arrivarti ancora un'email. Il confronto si fa di solito una volta al giorno. Se rispondi chiedendo di toglierti, lo fa a mano chi mantiene Arturo.
- **Quanto resta.** Al confronto Ghost cancella il tuo profilo, se lo avevi solo per gli aggiornamenti di Arturo. Nel suo registro degli invii restano però il tuo indirizzo, il nome e l'esito di ogni email che ti ha mandato: non hanno una scadenza, e li cancella a mano chi mantiene Arturo se lo chiedi. Le copie di sicurezza del server su cui gira Ghost si cancellano entro un mese e mezzo. Una di queste copie sta, cifrata, su Google Drive. Mailgun dichiara di tenere il testo delle email fino a 7 giorni e i dati di consegna, compreso il tuo indirizzo, per 30 giorni. Se il tuo indirizzo respinge un'email, o se la segnali come spam, Mailgun mette l'indirizzo in un elenco di blocco, perché non riceva altro. Ci resta finché chi mantiene Arturo non lo toglie.

## Fuori dall'Unione Europea

Cinque società trattano una parte dei dati, anche fuori dall'Unione Europea:

- **Cloudflare** ospita il server, il database e il sito, e gestisce l'accesso alla roadmap. È una società degli Stati Uniti e aderisce al Data Privacy Framework fra Unione Europea e Stati Uniti, che la Commissione europea considera una garanzia adeguata.
- **Google** riceve in Gmail le email per chi mantiene Arturo. Anche Google aderisce al Data Privacy Framework.
- **Mailgun** consegna gli aggiornamenti per email. Fa parte del gruppo svedese Sinch. Dichiara di trattare e conservare nella regione europea i messaggi, i registri di consegna e gli elenchi di blocco. Del gruppo fa parte anche una società degli Stati Uniti, Mailgun Technologies, che dichiara di aderire al Data Privacy Framework.
- **Telegram** riceve i messaggi per chi mantiene Arturo. Telegram Messenger Inc. ha sede fuori dallo Spazio economico europeo, in un paese senza una decisione di adeguatezza. Dichiara di conservare nei Paesi Bassi i dati di chi si è registrato dall'Europa, e di passarli alle altre società del gruppo con le clausole contrattuali standard della Commissione europea.
- **GitHub** ospita il codice di Arturo. Il controllo degli aggiornamenti lo contatta al massimo una volta all'ora mentre lavori, e una volta alla chiusura della sessione, senza dati tuoi.

Fonti dei trasferimenti, lette il 21/11/2026: cloudflare.com/trust-hub/gdpr, policies.google.com/privacy/frameworks, telegram.org/privacy/eu. Per Mailgun, lette il 22/12/2026: mailgun.com/about/regions, mailgun.com/gdpr, mailgun.com/legal/privacy-policy.

## I tuoi diritti

I comandi `arturo …` qui sotto li lancia Claude, se glielo chiedi ("spegni la telemetria"). In un terminale tuo, al posto di `arturo` scrivi `python3 "$(cat ~/.claude/arturo/radice 2>/dev/null || echo ~/.claude)/bin/arturo"`: vale con Arturo dentro `~/.claude` e col plugin.

- **Vedere cosa parte.** `arturo telemetria mostra` stampa l'id e gli eventi in coda, così come partono. Con la variabile `ARTURO_TELEMETRIA=log` non parte niente: ogni lotto finisce sullo schermo e in `~/.claude/data/telemetria/lotti/`, dove vedi esattamente cosa uscirebbe (dal 20/11/2026). Dal 23/12/2026 vale anche per le segnalazioni: restano sul tuo computer, e una parte solo se dici sì.
- **Accesso.** Scrivi a federico@stellakamikaze.org con l'id che ti mostra `mostra`: ricevi i dati legati a quell'id. Per una segnalazione basta il suo numero.
- **Rettifica e limitazione.** Per correggere un dato o chiedere di sospenderne l'uso, scrivi allo stesso indirizzo con l'id o col numero della segnalazione.
- **Ritiro del consenso.** Per gli eventi d'uso `arturo telemetria spegni`, per il contatto `arturo contatto togli`, per gli aggiornamenti per email `arturo contatto aggiornamenti no`, per il nome legato all'installazione `arturo persona no`. Per un feedback o un commento della roadmap scrivi allo stesso indirizzo. La base di ogni dato sta in [Base giuridica](#base-giuridica).
- **Cancellazione.** `arturo telemetria dimentica` cancella subito dal server i tuoi eventi, le segnalazioni collegate al tuo id (dal 20/11/2026) e il nome legato all'installazione, se l'hai dato. Poi Arturo riparte con un id nuovo e la coda vuota, e dal tuo computer se ne vanno le copie dei lotti già partiti. Se in quel momento è in corso un invio, aspetta che finisca. Le copie su Telegram e Gmail (vedi "Chi li riceve") le cancella a mano chi mantiene Arturo: riceve i numeri delle segnalazioni per email, entro la mattina dopo. Funziona anche con la telemetria spenta. Se preferisci, scrivi allo stesso indirizzo con l'id, e la cancellazione la fa chi mantiene Arturo. Una segnalazione partita senza id (la casella "collega" spenta) si cancella col suo numero, oppure la ritiri tu con `arturo segnala ritira`.
- **Ritiro di una segnalazione.** `arturo segnala ritira N --conferma`, col codice della ricevuta che Arturo ha salvato sul tuo computer: dal server spariscono titolo, testo, pacchetto tecnico, aggiunte, contatto, id, risposta e, dal 14/12/2026, versione, sistema e origine. Restano numero, tipo, date e due impronte: quella del codice della ricevuta, che ti fa rileggere "ritirata", e quella del numero dell'invio, che ferma un secondo arrivo dello stesso testo. Da lì non si torna al testo né a te. Le email che portavano il testo, anche quello delle aggiunte, le cancella a mano chi mantiene Arturo, che la mattina dopo riceve il numero. Una segnalazione ritirata non cambia più. Lo stesso codice serve ad aggiungere informazioni (`arturo segnala seguito N`). La risposta (`arturo segnala stato`) si legge con un secondo codice, ricavato dal primo, che legge e basta: dal 27/11/2026 il codice intero viaggia solo quando aggiungi o ritiri.
- **Il tuo contatto.** `arturo contatto` mostra cosa hai dato, `arturo contatto togli` lo cancella dal tuo computer, anche dalle segnalazioni non ancora partite o rifiutate dal server, e la domanda non torna. Dal server se ne va col ritiro di ogni segnalazione, o scrivendo allo stesso indirizzo. Lo stesso comando ti toglie anche dagli aggiornamenti per email e cancella il nome legato all'installazione.
- **Il nome legato all'installazione.** `arturo persona` dice cosa sa chi mantiene Arturo, `arturo persona no` lo toglie dal tuo computer e dal server, e la domanda non torna. Se il server non risponde, Arturo riprova alla sessione dopo.
- **Gli aggiornamenti per email.** `arturo contatto aggiornamenti` dice se li ricevi e a quale indirizzo, `arturo contatto aggiornamenti no` ti toglie subito dal tuo computer, e dal server di Arturo toglie l'iscrizione fatta da lì. Il link in fondo a ogni email toglie il tuo indirizzo del tutto. `arturo telemetria dimentica` non tocca l'iscrizione, perché l'elenco non contiene il tuo id. Se ricevi una richiesta di conferma che non hai chiesto, qualcuno ha scritto il tuo indirizzo al posto tuo: ignorala, e non ricevi altro.
- **Opposizione.** `arturo telemetria spegni` spegne la telemetria e svuota la coda. Valgono anche `ARTURO_TELEMETRIA=0` e `DO_NOT_TRACK=1`, che però spegne anche la telemetria di Claude Code e le funzioni che ne dipendono. `/segnala` continua a funzionare: con la telemetria spenta ogni segnalazione parte solo col tuo sì. Alle segnalazioni che partono da sole ti opponi anche con la telemetria accesa, con `arturo segnalazioni manuali` (la voce qui sotto).
- **Segnalazioni solo col tuo sì.** `arturo segnalazioni manuali`, o la variabile `ARTURO_SEGNALAZIONI=manuali`: Claude prepara il testo, te lo mostra e chiede "La mando?". `arturo segnalazioni automatiche` torna al modo di default. `arturo segnalazioni` dice quale vale.
- **Reclamo.** Puoi rivolgerti al Garante per la protezione dei dati personali (garanteprivacy.it).

## Dove sta il codice

Il codice è pubblico, con licenza MIT:

- `bin/telemetria.py`: cosa si registra sul tuo computer, gli elenchi chiusi e l'invio;
- `hooks/deriva.py` e `bin/aggiorna-applica.sh`: i file di Arturo cambiati o in conflitto;
- `server/`: cosa accetta il server, cosa salva e quando cancella;
- `arturo/mods/arturo/volta_telemetria.py`, nel [repository di Volta](https://github.com/stellakamikaze/volta): cosa registra e cosa manda Volta.
