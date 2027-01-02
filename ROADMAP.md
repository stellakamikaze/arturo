# La strada di Arturo

Aggiornata il 2027-01-02

Questa pagina dice su cosa lavora Arturo adesso, cosa viene dopo e cosa aspetta una decisione. La aggiorna chi mantiene Arturo, a ogni giro di lavoro. Le versioni uscite e le loro novità stanno in `NOVITA.md`. Ogni blocco ha il numero della versione con cui esce: oggi Arturo è alla 0.2, e la 1.0 sarà il rilascio pubblico. Ogni voce dice il suo strato: Protezione, Metodo, Memoria, Collegamenti, Scoperta e Orsa, oppure Ingresso e Misura, che servono a tutti (`docs/strati.md`).

Se una voce ti riguarda, o se manca qualcosa che ti serve, scrivilo sulla pagina della roadmap: https://arturo.stellakamikaze.org/roadmap/. Ogni voce ha il suo spazio per i commenti, e gli altri utenti li leggono.

<!--
Per le sessioni che sviluppano Arturo: questa è la mappa unica del lavoro (regola in docs/manutenzione.md).
Una sessione parte da una voce e il suo /fine aggiorna "Stato" della voce e la data in testa.
"Stato" dice cosa c'è nel rilascio firmato, non sui rami: "uscito nella 0.2.X" quando il tag lo contiene.
Mai "su dev", "su un ramo di sviluppo" o "col prossimo rilascio": tests/test_testi_pubblici.py (TP01) lo controlla.
I task della voce stanno nel commento "task:", che il sito non mostra.
Forma di una voce: "### Titolo {#ancora}", poi "Stato: ...", poi "Strato: ...", poi i paragrafi, poi il commento dei task.
L'ancora non cambia mai: i commenti sul sito sono legati a lei.
-->

## Adesso (versione 0.3)

### Arturo diventa un plugin, separato dalle tue modifiche {#plugin}

Stato: quasi finito. Il plugin si installa, si aggiorna solo da rilasci firmati e all'avvio porta le regole di Arturo. Manca la prova su un Mac pulito.

Strato: Ingresso.

Oggi Arturo vive nella stessa cartella delle tue modifiche, `~/.claude`. Per questo un aggiornamento può scontrarsi con un file che hai cambiato tu. Con il plugin, Arturo sta in una cartella sua e la tua parte personale resta tua: un aggiornamento cambia solo Arturo.

Chi oggi usa Arturo su Mac trova all'avvio, una volta al giorno, la proposta di provare il passaggio guidato: la prova non cambia niente (voce "Il passaggio al plugin"). Su Windows la proposta arriva quando il passaggio è provato anche lì.

<!-- task: #4531 #4532 #4566 #4567 #4568 #4565 -->

### Le correzioni della revisione di novembre {#revisione-novembre}

Stato: in corso. Prima le guardie su Windows: fatte le correzioni sui programmi scritti con `.exe` e in maiuscolo, sul Python che manca e sui comandi di Windows che cancellano o eseguono (`robocopy`, `reg delete`, PowerShell, `wsl`, node) e sull'avvio automatico (cartella Esecuzione automatica, profili PowerShell, `schtasks`, chiavi `Run` del registro, `sc create`) e sul codice Python e node che scrive la config (`open()`, `shutil.copy`, `write_text`, `writeFileSync`, archivi estratti).

Strato: Protezione.

Una revisione ha riletto i comandi, le skill e le guardie di Arturo. Ha trovato buchi veri, soprattutto su Windows: un programma scritto con `.exe` passava dalle guardie senza conferma, e una copia poteva smettere di aggiornarsi senza dirlo. Le correzioni escono a gruppi: prima le guardie, poi l'aggiornamento, la chiusura delle sessioni, i comandi, le segnalazioni, il peso dei testi e la forma.

<!-- task: #5123 #5124 -->

### Le correzioni della revisione di dicembre {#revisione-dicembre}

Stato: in corso. Le correzioni dei nove gruppi sono uscite nella 0.2.29. Il secondo giro del 6/12, che chiude i tre difetti con una seconda configurazione di Claude Code (PP08-PP10), altre falle delle guardie e il gate dei test, è uscito nella 0.2.30. Resta da provare `/apri` su un Windows vero.

Strato: Protezione, Ingresso e Misura.

A dicembre una revisione ha riletto tutto Arturo: guardie, comandi, aggiornamenti, test e testi. Le basi reggono. Ha trovato però un difetto di fondo: chi mantiene Arturo lo usa con la sua configurazione, su un Mac. Così i guasti di chi parte da zero non si vedevano: una seconda configurazione di Claude Code, la sandbox accesa, Linux.

Le correzioni sono pronte in nove gruppi. Le guardie chiedono conferma guardando dove un comando scrive e cosa legge, non il nome del programma. La chiusura delle sessioni è più leggera, e la correzione automatica delle segnalazioni non pubblica più da sola: apre una richiesta di modifica in bozza, da rivedere. Due sessioni che scrivono insieme non si cancellano più il lavoro, e `arturo impostazioni togli` toglie i permessi larghi di Arturo senza toccare le tue voci. Il gate dei test segue i file a catena e si ferma se gira dentro un repository git.

Per chi arriva adesso cambia l'ingresso. Il README dice in poche righe cos'è Arturo, per chi è, come si installa, qual è il primo comando, come si toglie e cosa esce dal tuo computer. A ogni modifica una prova automatica fa il giro di una persona nuova su un computer pulito, anche su Linux: installa Arturo, lo avvia, accende la sandbox, lo aggiorna e lo toglie con i comandi scritti nel README. Il repository ha anche le pagine per chi vuole contribuire, il codice di condotta e l'elenco dei lavori di altri che Arturo usa, con le loro licenze.

La prova ha trovato tre difetti con una seconda configurazione di Claude Code: alcuni file finivano nella cartella sbagliata, la barra in basso non trovava Arturo e la sandbox apriva le cartelle sbagliate. Il secondo giro li ha corretti. Lo stesso giro fa chiedere conferma anche per le risposte e gli inoltri di Gmail e per i messaggi di Google Chat, fa vedere al gate dei commit altre forme di segreti e mette un tetto per rete alle segnalazioni.

### Meno conferme, le stesse guardie {#conferme}

Stato: in corso. Una parte è scritta e aspetta il banco di prova.

Strato: Protezione.

Le guardie fermano i comandi rischiosi: cancellazioni, invii, segreti. Alcune chiedono conferma più volte per la stessa cosa, o su un file che stai già modificando. L'obiettivo è una conferma sola, dove serve davvero.

<!-- task: #4472 #4473 #4435 #4558 #3779 #4547 #4308 #3118 #3701 -->

### La testata di Arturo sotto quella di Claude Code {#testata}

Stato: in corso. La riga con versione e stato della configurazione è uscita nella 0.2.0; il blocco con la stella e la roadmap arriva con la 0.3.

Strato: Ingresso.

All'avvio, subito sotto l'intestazione di Claude Code, compare il blocco di Arturo: il marchio con la stella, la versione, lo stato della configurazione e gli aggiornamenti in arrivo. Ogni due settimane, o quando questa pagina cambia, il blocco ti ricorda la roadmap. Gli avvisi dei controlli interni non compaiono più a ogni avvio.

L'intestazione di Claude Code, con la sua mascotte, non si può cambiare: nessuna impostazione e nessun mod la ridisegnano.

<!-- task: #4573 #4574 -->

### I testi che scrivi con Claude suonano tuoi {#scrittura}

Stato: uscito nella 0.2.4.

Strato: Metodo.

Un post, un'email o una proposta scritti con Claude si riconoscono: contrasti inventati, chiuse a effetto, elenchi di tre, parole gonfie. La skill `humanizer` li toglie senza cambiare cosa dice il testo, e segue il tuo modo di scrivere. È l'adattamento italiano di un progetto open source di blader, e prende il posto del catalogo dei tic che Arturo aveva dentro la skill dell'italiano semplificato.

<!-- task: #4695 -->

### Un lavoro che torna diventa una skill tua {#skill-tue}

Stato: uscito nella 0.2.21: la lista "Finito quando" nelle skill, le correzioni che portano il nome della skill, il destino degli script in `/fine`, l'avviso per le skill che hai già e la proposta della prima skill.

Strato: Orsa, con il Metodo.

Un lavoro che rifai ogni settimana ha bisogno di istruzioni scritte una volta, non di una spiegazione a ogni sessione. `/creaskill` le scrive con te in cinque domande. L'ultima chiede come capisci che il lavoro è venuto bene, e la risposta diventa la lista "Finito quando": poche righe a cui si risponde sì o no. Quando la skill parte, Claude riceve la lista e chiude il lavoro con l'esito riga per riga. Gli script di quel lavoro stanno nella cartella della skill, nella sezione "Attrezzi".

Se correggi Claude mentre usa una skill, la correzione porta il nome della skill, e `/fine` la scrive lì dopo il tuo sì. Arturo ti propone la prima skill quando gli dici quale lavoro rifai, nelle prime settimane o alla fine di `/setup`. Otto comandi e skill di Arturo chiudono con la stessa lista. `/system-audit` ti dice quali skill tue non hanno ancora la lista, e `/creaskill <nome>` la aggiunge con una domanda sola.

Tre cose restano fuori da questa voce. Un lavoro trovato nello storico delle chat diventa una sintesi o una pagina, non ancora una skill: è una scelta della voce "Arturo ti propone cosa automatizzare". Le skill pronte per mestiere, come la lettera, il preventivo o il verbale, restano nella voce "Arturo per le organizzazioni". Un "no" nella lista non ferma la consegna: Claude te lo dice, e decidi tu.

<!-- task: #6277 -->

### Le vostre segnalazioni {#segnalazioni}

Stato: in corso. Nella 0.2.20 sono uscite quattro proposte: colori e barra in un file tuo che gli aggiornamenti non toccano, la sessione chiusa in viola, gli elenchi lunghi in un file e la riga d'esempio nel brief.

Strato: Misura.

Ogni `/segnala` e ogni messaggio dal sito diventa un compito. Qui stanno quelli ancora aperti: comandi che si fermano, testi poco chiari, passi di installazione che non tornano.

<!-- task: #4068 #4071 #4074 #4099 #4102 #3842 #3845 #4103 #4187 #4545 #4190 #5432 #5378 #5693 #5836 -->

## Prossimo (versione 0.4)

### Arturo ti propone cosa automatizzare {#scoperta}

Stato: in corso. La prima versione è uscita nella 0.2.13, sintesi e pagine nella 0.2.16. Comprende il comando `arturo scoperta`, l'indice che si aggiorna dopo ogni modifica, l'impronta dei file presa da `/inizio` e la proposta che arriva con `/fine`. Per ora non manda niente alla telemetria: i conteggi partiranno solo quando sarà pubblicato il testo nuovo sulla privacy.

Strato: Scoperta.

Claude Code tiene già una copia di ogni versione dei file che modifichi con lui. Arturo le legge e cerca le ripetizioni: lo stesso file cambiato a intervalli regolari, gli stessi campi riscritti, gruppi di file toccati insieme. A fine lavoro, in `/fine`, ti propone un'automazione con le prove: le date, le modifiche, una bozza da leggere. Le proposte sono al massimo una per sessione e due a settimana. Se dici sì, la bozza diventa una skill o una routine, che puoi sempre annullare; se dici no, la stessa proposta non torna. Le versioni dei file e le bozze restano sul tuo computer: alla telemetria arriveranno solo i conteggi delle proposte fatte, accettate e annullate, dopo il testo nuovo della privacy.

La Scoperta legge anche l'indice delle tue chat, se l'hai fatto con `/setup`: un lavoro con almeno cinque conversazioni in chat, la prima e l'ultima in due mesi diversi, diventa una proposta senza aspettare che tu lo ripeta in Claude Code. Le proposte hanno tre forme: un'automazione, come nella prima versione; una sintesi, cioè un documento che raccoglie un lavoro lungo; oppure una pagina web locale, da un modello di mestiere, di solito quello della tua famiglia. Per esempio una lezione interattiva per chi insegna, un simulatore di spesa per chi produce eventi o un calendario editoriale per chi scrive una newsletter ([I mestieri della conoscenza](docs/mestieri.md)). `arturo scoperta mappa` ti dice per ogni progetto cosa Arturo può proporti e in che forma.

<!-- task: #5615 #5702 -->

### Arturo parte da quello che hai già fatto con l'IA {#storico}

Stato: in prova. `arturo storico`, la fase 2a di `/setup` e il testo nuovo della privacy, approvato il 15/11, sono usciti nella 0.2.16. Il 25/12 i percorsi delle impostazioni sono stati confrontati con le guide ufficiali dei tre servizi, e lo script legge anche le esportazioni divise in più file. Manca ancora la prova su un'esportazione vera.

Strato: Ingresso, con la Memoria.

Chi arriva ad Arturo ha spesso mesi di chat alle spalle, su Claude, ChatGPT o Gemini. Scarichi l'esportazione delle tue conversazioni e Arturo la legge: divide le conversazioni e le raggruppa per lavoro, insieme ai file che ci avevi caricato, quando l'esportazione li contiene. Il lavoro pesante lo fa uno script sul tuo computer, senza modello: a Claude arriva l'indice dei lavori, non le chat intere. Sul tuo computer resta solo l'indice che approvi, lavoro per lavoro: titolo, periodo, temi e materiali collegati. Il testo delle chat non resta, e l'indice si cancella con un comando. `/inizio` e la memoria lo usano da lì in poi.

<!-- task: #5700 -->

### L'intervista che continua {#intervista}

Stato: uscito nella 0.2.16. `arturo intervista`, la domanda in `/inizio` e le domande per famiglia in [I mestieri della conoscenza](docs/mestieri.md) durano sei settimane dopo `/setup`, una domanda al giorno al massimo: è la durata decisa il 25 dicembre 2026.

Strato: Metodo, con la Memoria.

`/setup` ti intervista una volta. Dopo, `/inizio` ti fa al massimo una domanda al giorno su quello che Arturo non sa ancora del tuo lavoro, per esempio per chi lo fai. Le domande cambiano col mestiere ([I mestieri della conoscenza](docs/mestieri.md)). La risposta entra nella memoria solo col tuo sì, e `arturo intervista spegni` ferma le domande.

<!-- task: #5709 -->

### Il passaggio al plugin per chi usa già Arturo {#passaggio}

Stato: pronto, anche per chi usa più computer. Il comando è `arturo migra`. Su Mac l'avvio propone la prova, e il passaggio lo lanci tu, a mano. Data decisa per lo spegnimento della copia: 31 gennaio 2027.

Strato: Ingresso.

Un comando fa il passaggio in modo guidato: prima una prova che non tocca niente e ti mostra cosa cambia, poi una copia di sicurezza, poi il passaggio. Un secondo comando riporta tutto com'era. Il passaggio vero parte solo se lo lanci tu da un Terminale. Con più computer si passa un computer alla volta, coi passi di `docs/migrazione.md`.

Le persone nuove entrano dal plugin: lo script d'installazione installa il plugin al posto della copia dentro `~/.claude`. La copia riceve gli aggiornamenti firmati fino al 31 gennaio 2027. Dopo quella data i rilasci escono solo come plugin, e l'avvio della copia ricorda il passaggio.

<!-- task: #4534 #5270 -->

### Dove Arturo si blocca, detto dai numeri {#telemetria}

Stato: in corso a fasi. Le prime due fasi sono uscite.

Strato: Misura.

La telemetria manda solo eventi: quale comando, quale guardia, quanto dura una sessione. Mai i tuoi testi, i tuoi file o le risposte di Claude. Le fasi che restano misurano dove le persone si fermano, e servono a migliorare Arturo. L'ultima fase parte solo dopo un parere legale sulla privacy.

<!-- task: #3925 #3926 #3928 #3400 #3435 #4548 #3499 #3930 -->

### Assistenti per ruolo: posta, agenda, archivio {#ruoli}

Stato: in corso. Sono usciti la parte che trova i tuoi strumenti collegati e il primo avvio dello smistamento: /monitor ti mostra le fonti che sa leggere e tu scegli quali. Dalla 0.2.17 /monitor impara dalle tue correzioni (scarti, ripristini, mittenti, voci del report) e ha una guida per adattarlo al tuo lavoro; nella 0.2.21 è uscito il giro quotidiano.

Strato: Collegamenti.

Ogni ruolo di un assistente diventa una skill di Arturo: smistare cosa ti arriva per urgenza, la posta, l'agenda, l'archivio dei documenti, e un osservatore che ti propone cosa delegare. Ogni skill ha una versione generica, e tu la adatti nella tua parte personale.

<!-- task: #4536 #4538 -->

### Una sessione ferma riparte da sola {#ripresa}

Stato: da fare per chi usa Arturo. Nasce dalla prima `/revisione` del 17 novembre 2026. Dal 17 novembre la ripresa da sola funziona solo in Volta, la prova di chi mantiene Arturo, e deve ancora entrare in Arturo. Restano anche i lavori lunghi in parallelo che aspettano il limite.

Strato: Ingresso.

Oggi una sessione si ferma quando finisce il limite d'uso del modello, quando la connessione cade a metà risposta o quando il computer va in stop. Poi aspetta che tu scriva "riprendi". Arturo la fa ripartire da sola appena può: quando il limite si azzera, quando la rete torna, quando il computer si sveglia. Ti dice in una riga che è ripartita e da dove. I lavori lunghi in parallelo aspettano il limite invece di fermarsi tutti insieme.

<!-- task: #5882 -->

## Dopo (versione 0.5 e oltre)

### Chi mantiene Arturo lo usa come voi {#autore}

Stato: da fare, dopo il passaggio dei primi utenti.

Strato: Orsa.

Oggi Arturo nasce dalla configurazione personale di chi lo mantiene. Dopo il plugin il verso si rovescia: anche quella configurazione diventa Arturo più una parte personale, come la vostra.

<!-- task: #4535 #4292 #4293 #4294 -->

### Sito e documentazione {#documentazione}

Stato: in corso. Il README è riordinato, e `docs/strati.md` descrive i due assi per chi sviluppa Arturo. Restano il sito e la prova da una macchina pulita.

Strato: Ingresso.

Il README parte da cosa fa Arturo, e `docs/strati.md` spiega come estendere una skill senza copiarla. Resta il sito, che deve raccontare il plugin. Il lavoro è finito quando una persona nuova installa Arturo su una macchina pulita seguendo solo la documentazione.

I mestieri della conoscenza (`docs/mestieri.md`) danno al racconto gli esempi, famiglia per famiglia, e il README racconta la strada dalla chat al terminale.

<!-- task: #4537 #3373 #4439 #5699 -->

### Esportare un progetto e limitare cosa Claude legge {#contesto}

Stato: in corso. `arturo fascicolo esporta` e `arturo fascicolo importa` sono usciti nella 0.2.16. Il limite a cosa Claude legge esce nella 0.2.55.

Strato: Memoria, con la Protezione.

Il modello gira sui server dell'azienda che lo vende, ma la memoria di Arturo sta sul tuo computer, in file di testo accanto ai tuoi materiali. Per questo un progetto si può copiare e passare a qualcun altro. Questa voce aggiunge due comandi. `arturo fascicolo esporta` copia il contesto di un progetto in una cartella di file di testo, e un collega con Arturo la importa con `arturo fascicolo importa`. I file `.md` della stessa cartella si caricano in un progetto di ChatGPT o di Claude.ai. Un file con un possibile segreto resta fuori, e i testi che arrivano da un'altra persona passano dai controlli di `arturo fascicolo importa` prima di entrare nella memoria. L'ultima parte è un limite a cosa Claude legge: di un progetto arrivato da un'altra persona legge da solo i todo, i riepiloghi e la scheda. Per ogni altro testo ti chiede prima.

<!-- task: #5710 -->

### Arturo ti propone uno spazio quando ti serve {#spazi}

Stato: uscito nella 0.2.16.

Strato: Orsa, con l'Ingresso.

Arturo ti propone uno spazio quando vede un segnale nel tuo lavoro, una volta sola e dicendoti quale segnale ha visto. Arturo ti suggerisce Melchior quando la memoria è spenta e hai almeno 15 handoff o un CLAUDE.md di almeno 250 righe, perché la memoria tiene le decisioni, gli errori già visti e le preferenze in note piccole, e porta in ogni sessione solo quelle che servono al lavoro di quel giorno. Ti propone di spostare nell'Orsa una correzione che hai fatto in tre sessioni diverse, perché lì gli aggiornamenti non la toccano. Nell'Orsa entra anche un nome tuo per Arturo, con `arturo nome`. Volta, la finestra simile alla chat, resta una prova di chi mantiene Arturo e non fa parte di questa voce.

<!-- task: #5711 -->

### Le viste dei tuoi compiti {#viste}

Stato: fermo, aspetta una decisione.

Strato: Memoria.

I tuoi compiti hanno già un archivio, un comando e una pagina locale. Un compito può aspettarne un altro fin da quando nasce, e ogni progetto ha una riga che dice a che punto è. Restano da scegliere la vista dei progetti e il pannello dentro Claude Code.

<!-- task: #3330 #3850 #3958 #3332 #4433 #3331 #3957 #3959 #3887 #3888 #3868 -->

### Arturo per le organizzazioni {#organizzazioni}

Stato: rinviato.

Strato: Orsa.

Uno strato sopra Arturo, curato da una persona di riferimento: le skill del mestiere, la voce e le regole di scrittura, i collegamenti agli strumenti dell'organizzazione. È stato progettato e poi rinviato il 16 ottobre 2026, per finire prima il plugin.

<!-- task: #2731 #2732 -->

## Da decidere

Queste voci aspettano una scelta di chi mantiene Arturo. Il lavoro collegato parte dopo.

- Su quale Mac e con quale account fare la prova del plugin da zero. <!-- task: #4565 -->
- Quando far partire il passaggio al plugin per chi usa già Arturo. <!-- task: #4534 -->
- Quale vista dei progetti tenere, e se tenere la pagina `/dafare`. <!-- task: #3330 #3850 -->
- Se i vecchi compiti di migrazione della configurazione personale sono superati dalla voce "Chi mantiene Arturo lo usa come voi". <!-- task: #4292 #4293 #4294 -->
- Se i segnali di oggi per Melchior e l'Orsa sono quelli giusti, e con quali soglie (voce "Arturo ti propone uno spazio quando ti serve"). <!-- task: #5711 -->

## Uscito di recente

- 2 gennaio 2027, versione 0.2.63: dopo `/fine` Arturo non ti dice più che non hai chiuso, quando Claude Code riassume da solo la conversazione. Ti chiede una conferma in meno quando lancia uno script e poi pubblica il codice. Due sessioni aperte insieme non si cancellano più il lavoro, e le tue cose personali partono solo verso un repository privato. Chi ha ancora la copia di Arturo installata prima del plugin trova nell'avviso la data: 31 gennaio 2027.
- 29 dicembre 2026, versione 0.2.62: quando un sito in Chrome ti chiede l'accesso, Arturo si accorge da solo che sei entrato e riprende il lavoro. Mentre lavora in Chrome non compare più un falso allarme di sicurezza. Se usi tmux, una sessione aperta da `/dafare` nasce in una scheda lì dentro.
- 29 dicembre 2026, versione 0.2.61: Arturo consuma meno a ogni conversazione, perché il testo che Claude legge all'avvio è più corto di circa un ottavo e le regole restano le stesse. In Volta una lista che chiedi tu si apre nel pannello di lato, e la commenti una riga alla volta. Una sessione chiusa resta sotto il progetto che avevi scelto.
- 29 dicembre 2026, versione 0.2.60: quando correggi Arturo, lui cerca lo stesso errore anche negli altri passi del lavoro e ti dice quali ha trovato. Prima di farti toccare un apparecchio legge la guida del produttore. Per cambiare le tue istruzioni ti chiede una volta sola. In Volta le proposte si aprono da sole nel pannello di lato, ognuna col suo perché.
- 28 dicembre 2026, versione 0.2.59: due kit nuovi. "Installa il kit riunioni" per sapere che cosa si è deciso e chi fa che cosa, con la frase detta; "conti" per controllare le spese con le fatture e sapere quanto resta. Il kit ricerca apre le pagine prima di risponderti e ti dice quale numero non ha una fonte, e tutti i kit partono anche con una domanda a parole tue. Il messaggio di fine lavoro non ha più un tetto di righe. Su Windows, se cade la rete, Arturo va avanti.
- 27 dicembre 2026, versione 0.2.58: quattro kit nuovi, da installare con una frase. "Installa il kit testi" per email, post e proposte con la tua voce; "ricerca" per rapporti e verifiche con le fonti ricontrollate; "seogeo" per farti trovare su Google e nelle risposte delle IA; "bandi" per contributi e gare, fino al controllo prima dell'invio. Il kit visivo prova la pagina anche da telefono prima di consegnartela.
- 27 dicembre 2026, versione 0.2.57: Arturo si ricorda come correggi i tuoi testi e ti propone una regola solo quando una correzione si ripete. Per ripartire scrivi "riprendiamo", per chiudere "basta per oggi". Se tieni già le cose da fare in un tuo database o in un foglio, puoi chiedergli di usare quello, e puoi avere una copia privata su GitHub di memoria e riepiloghi.
- 26 dicembre 2026, versione 0.2.56: scrivi "installa il kit visivo" e fai pagine, schemi e immagini con parole tue. Le cose che Arturo ti suggerisce di fare diventano proposte, chieste tutte insieme.
- 25 dicembre 2026, versione 0.2.55: Claude ritrova una cosa detta in una conversazione passata, e le note che dicono una cosa non più vera vengono a galla. Un documento generato tiene un nome solo, e a fine lavoro le prove vanno nel Cestino con un sì. Di un progetto ricevuto da un'altra persona Claude legge senza chiedere solo l'essenziale. Il passaggio al plugin si propone anche su Windows.
- 22 dicembre 2026, versione 0.2.47: se una domanda di Arturo è rimasta senza risposta, un riquadro te lo ricorda, e lo togli per sempre quando vuoi. Se dici chi sei, chi mantiene Arturo può scriverti quando qualcosa si rompe. `/inizio` parla senza parole da programmatore.
- 22 dicembre 2026, versione 0.2.46: i dati d'uso partono solo con un tuo sì scritto, e se ne aggiungono due, i giorni in cui usi Arturo e il tipo di computer. `/setup` chiede un sì solo per i programmi che mancano.
- 21 dicembre 2026, versione 0.2.45: un'email di chi mantiene Arturo si può controllare. Cita il numero di un avviso firmato, e Arturo ne verifica la firma prima di seguirlo.
- 21 dicembre 2026, versione 0.2.44: se hai Arturo installato due volte, l'aggiornamento non fa più scattare un falso avviso di "possibile compromissione".
- 20 dicembre 2026, versione 0.2.43: il blocco col logo di Arturo compare solo nelle sessioni nuove, non in quelle che riprendi.
- 19 dicembre 2026, versione 0.2.42: puoi raggruppare le cartelle dei progetti in aree, e Arturo le trova anche lì. Due workflow pronti fanno rivedere e correggere un lavoro a più agenti, quando lo chiedi tu.
- 18 dicembre 2026, versione 0.2.41: dopo un aggiornamento una sessione in background si riavvia da sola e riprende il lavoro, su Mac e Linux. Se una regola che hai accettato non basta, Arturo se ne accorge e ti propone un testo più chiaro o un controllo.
- 17 dicembre 2026, versione 0.2.40: `/setup` è in due tempi, con le protezioni e un lavoro su un tuo documento prima delle altre domande. I permessi per chi scrive codice, quelli per chi ha un server suo e le skill per diagrammi e figure diventano aggiunte, che scegli tu.
- 16 dicembre 2026, versione 0.2.39: Arturo legge solo il pezzo di file che gli serve, cambiare sessione costa meno, e con la sandbox accesa `/aggiorna` funziona e `/fine` non si ferma.
- 16 dicembre 2026, versione 0.2.38: Arturo salva la sessione prima che Claude Code la riassuma, controlla se una cosa è già fatta prima di chiedertela, e ritrova handoff e todo di un progetto col punto nel nome.
- 14 dicembre 2026, versione 0.2.37: Arturo ti chiede una volta sola se vuoi gli aggiornamenti per email, e una segnalazione ritirata resta ritirata.
- 14 dicembre 2026, versione 0.2.36: Arturo chiude e riprende un lavoro con frasi complete, i testi che mandi fuori partono dai tuoi testi, se resta solo una domanda per te la sessione non cambia, e Arturo si toglie con un comando.
- 9 dicembre 2026, versione 0.2.32: il brief prima del lavoro diventa una scelta di Claude e la sessione ruota all'80% del contesto usato, la memoria porta al massimo tre note con la regola leggibile, e Arturo non passa più all'inglese a metà lavoro.
- 7 dicembre 2026, versione 0.2.31: una notifica di sistema dice quale sessione ti aspetta, `/inizio` parte più in fretta e regge la sandbox, e due `/fine` nello stesso minuto scrivono due handoff.
- 6 dicembre 2026, versione 0.2.30: il secondo giro della revisione di dicembre. Con una seconda configurazione di Claude Code Arturo resta in quella cartella, e le guardie chiudono altre falle.
- 5 dicembre 2026, versione 0.2.29: le correzioni della revisione di dicembre. Le guardie chiedono conferma quando non finiscono in tempo, due sessioni che scrivono insieme non si cancellano il lavoro, `arturo impostazioni togli` toglie i permessi larghi e il README parte da cosa serve a chi arriva.
- 22 novembre 2026, versione 0.2.23: il messaggio di avvio arriva anche su un computer carico, `/inizio` aspetta la lettura più lenta e non la somma, e un `/fine` su una sessione già chiusa non riparte.
- 22 novembre 2026, versione 0.2.23: su un computer lento l'avvio si ferma da solo dopo 7,5 secondi e tiene gli avvisi già scritti.
- 22 novembre 2026, versione 0.2.22: sul Mac `/setup` accende la sandbox, le protezioni chiedono conferma quando un comando nasconde il programma che lancia, e partono più veloci su comandi dieci volte più lunghi.
- 21 novembre 2026, versione 0.2.21: Arturo ti propone la tua prima skill quando gli dici il lavoro che rifai, ogni lavoro che torna ha la sua lista "Finito quando", e cancelli i tuoi dati d'uso dal server con un comando.
- 19 novembre 2026, versione 0.2.20: i dati d'uso partono solo dopo la tua risposta a `/setup`.
- 17 novembre 2026, versione 0.2.18: in Volta una sessione ferma per il limite o per la rete riparte da sola.
- 17 novembre 2026, versione 0.2.17: `/monitor` impara dalle tue correzioni.
- 16 novembre 2026, versione 0.2.16: Arturo legge lo storico delle tue chat, ti fa una domanda al giorno su quello che non sa del tuo lavoro, esporta un progetto per un collega e ti propone uno spazio quando ti serve.
- 15 novembre 2026, versione 0.2.14: la memoria lavora da sola, con una scheda per ogni progetto che `/fine` scrive e `/inizio` rilegge.
- 14 novembre 2026, versione 0.2.13: Lancillotto esce da Arturo, e i suoi dati sul server sono cancellati.
- 11 novembre 2026, versione 0.2.11: le segnalazioni partono da sole, e subito dopo Claude ti dice cosa è partito e come ritirarla.
- 10 novembre 2026, versione 0.2.10: `/fine` non si ferma più per l'identità di Git.
- 6 novembre 2026, versione 0.2.6: col plugin vedi quando esce un rilascio nuovo, e hai tre comandi per mettere in ordine la tua copia dopo il passaggio.
- 5 novembre 2026, versione 0.2.5: Arturo si installa come plugin da rilasci firmati, e `arturo migra` porta al plugin chi ha già una copia.
- 3 novembre 2026, versione 0.2.0: Arturo ha un numero di versione, la sessione si rinnova da sola a ogni passo finito, una riga di Arturo all'avvio, e in modalità auto un comando parte al primo colpo.
- 3 novembre 2026: la telemetria dice anche come usi Arturo, non solo quanto.
- 2 novembre 2026: `/inizio` capisce una frase, e un passo fermato diventa un comando per te.
- 1 novembre 2026: Arturo si installa incollando un link in Claude Code.
- 1 novembre 2026: le guardie chiudono i buchi trovati dalla revisione del 31 ottobre.
- 31 ottobre 2026: su Windows le guardie leggono il comando intero.
- 31 ottobre 2026: meno conferme sul tuo lavoro, le stesse guardie sui rischi veri.
