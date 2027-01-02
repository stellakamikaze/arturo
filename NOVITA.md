# Novità

Questo file è il canale di aggiornamento di Arturo. Ogni volta che l'harness evolve in un
modo che vale la pena raccontare, qui compare una entry: cosa cambia, il principio dietro,
a chi serve. La entry più recente sta in cima, con data ISO nell'intestazione. Una correzione nata
da una segnalazione la cita con la forma "segnalazione n. X" o "proposta n. X": `/segnala stato` la
riconosce così.

Non serve leggerlo a mano: dopo un `git pull`, all'avvio della sessione Arturo ti avvisa se
c'è qualcosa che non hai ancora visto, e `/novita` te lo racconta in parole semplici,
con la possibilità di fare sparring (`/sparring`) per capire se la novità serve al tuo
modo di lavorare.

---

## 2027-01-02 — Un cruscotto coi tuoi numeri parte da cosa devi capire, e i conti tornano

**Cosa cambia**: se chiedevi "vorrei vedere le vendite mese per mese", il kit visivo non aveva un percorso per una
pagina di numeri. Ora ce n'è uno. Prima stabilisce chi la apre e che cosa deve capire in tre secondi, poi sceglie il
pezzo principale: un totale, una tabella da confrontare, una coda da smaltire. I totali si rifanno dai tuoi dati prima
della consegna, un mese senza dati resta scritto come mancante e non diventa uno zero, e un calo dei costi si legge
come una buona notizia.

**Il principio**: un cruscotto serve a decidere qualcosa. Se i numeri non tornano, la bella grafica fa solo più danni.

**A chi serve**: a chi riapre spesso gli stessi dati, come vendite, spese, iscritti o scorte.

**Da sapere**: serve il kit visivo. Se l'hai già, all'avvio Arturo ti propone di aggiornarlo. Il cruscotto non si
aggiorna da solo: quando i dati cambiano glieli ridai tu, con un pulsante nella pagina o chiedendo a Claude. Le regole
sui numeri vengono in parte da Joy Dashboards, una raccolta libera di Masudur Rahman.

## 2027-01-02 — Dici una volta come vuoi un lavoro e i tuoi dati, e Arturo se li ricorda ovunque

**Cosa cambia**: se dicevi "i cataloghi li voglio con queste colonne", o dettavi PEC e IBAN per un modulo, in un'altra
cartella Claude aveva già dimenticato tutto. Ora Arturo lo scrive, con la fonte e la data. La volta dopo usa la tua forma
appena nomini quel lavoro, e riempie il modulo coi dati che gli hai già dato, dicendoti da dove vengono. Di un lavoro puoi
anche dire "questo preparalo senza chiedere": invii, pagamenti e firme aspettano sempre il tuo sì.

**Il principio**: come si fa un catalogo o un modulo Claude lo sa già. Come lo vuoi tu, e chi sei, no.

**A chi serve**: a chi rifà spesso lo stesso lavoro, o riempie domande, iscrizioni e schede per sé o per
un'associazione.

**Da sapere**: i dati stanno nella memoria, in chiaro, sul tuo computer. In un messaggio che non c'entra non compaiono, e
in uno che parla di un modulo entrano solo i nomi: il valore Claude lo legge quando un campo lo chiede. Li vedi con
`arturo lavoro dati`, li togli con `arturo lavoro togli`. Nessun lavoro parte da solo a un'ora precisa. I dettagli
sono in `docs/privacy.md`.

## 2027-01-02 — In una cartella di lavoro Arturo legge anche le email salvate lì dentro

**Cosa cambia**: se chiedevi il catalogo di una cartella di progetti, Arturo saltava i file con le email dei clienti e
scriveva "da verificare" accanto a quasi tutti i lavori. Ora li legge, perché la cartella gliel'hai data tu, e sa dire
quali lavori sono chiusi, fermi o in corso.

**Il principio**: la posta privata resta chiusa. Un'email salvata dentro un progetto è un documento di quel progetto.

**A chi serve**: a chi tiene insieme, nella stessa cartella, i file di un lavoro e le email che ne parlano.

**Da sapere**: quando chiedi che cosa buttare o spostare, chat ed email restano chiuse come prima. È
un'istruzione che Claude segue, non un blocco: se apre una cosa privata, scrivi `/segnala`.

## 2027-01-02 — Arturo si ricorda com'è finito un lavoro, e da lì parte con quello nuovo

**Cosa cambia**: nei tuoi file c'è il preventivo, ma non c'è scritto se l'hanno accettato. Ora, quando racconti "hanno
accettato a 3.000 euro", o quando chiudi con /fine un lavoro consegnato, Arturo scrive una scheda: per chi era, com'è
finita, a che cifra, cosa hai imparato. Quando chiedi un lavoro simile la ritrova da solo e ti dice da quale parte.

**Il principio**: il precedente migliore è quello che ha funzionato, e questo nei file non si legge.

**A chi serve**: a chi fa lavori che si somigliano. Un prezzo accettato, una lezione riuscita, un fornitore da non
richiamare.

**Da sapere**: la somiglianza si cerca con le parole, quindi un lavoro raccontato in un altro modo può sfuggire: chiedi
"com'era andata con…". Le schede stanno nella memoria, sul tuo computer. Le vedi con `arturo esito elenco`, e quelle che
c'entrano passano nella conversazione con Claude (`docs/privacy.md`).

## 2027-01-02 — Dopo /fine Arturo non ti dice più che non hai chiuso

**Cosa cambia**: se chiudevi con /fine e lasciavi la finestra aperta, Claude Code a volte riassumeva da solo la
conversazione. Arturo prendeva quel riassunto per un messaggio tuo: salvava un secondo riepilogo e la volta dopo diceva
"L'ultima volta non hai chiuso con /fine". Ora riconosce il riassunto e non lo conta. La sessione resta segnata come
chiusa anche nella barra in basso e nel colore della scheda (segnalazione n. 177).

**Il principio**: conta come lavoro solo quello che hai scritto tu.

**A chi serve**: a chi chiude il lavoro con /fine e lascia la finestra aperta.

**Da sapere**: c'era anche il caso contrario. Se il riassunto citava un /fine di prima, il lavoro venuto dopo poteva
non essere salvato. Ora si salva.

## 2027-01-02 — Una conferma in meno quando Arturo lancia uno script e poi pubblica il codice

**Cosa cambia**: Arturo a volte scrive una volta sola il percorso di Python o di Node, gli dà un nome breve e poi usa
quello. Se nello stesso comando c'era anche l'invio del codice a GitHub, ti chiedeva una conferma a vuoto. Ora legge
quale programma sta dietro al nome breve, e se è Python o Node che apre uno script va avanti (segnalazione n. 178).

**Il principio**: una conferma serve quando c'è un rischio. Se arriva a vuoto, si smette di leggerla.

**A chi serve**: a chi fa scrivere codice ad Arturo e lo tiene su GitHub.

**Da sapere**: la conferma resta se il nome breve può cambiare a metà comando, se porta a un altro programma o se il
codice è scritto dentro il comando stesso.

## 2026-12-31 — Esempi più fedeli per togliere il tono da IA dai tuoi testi

**Cosa cambia**: gli esempi da cui Arturo impara a riscrivere un testo a volte ci mettevano un particolare in più. Da
"puoi mettere in pausa l'abbonamento fino a tre mesi" usciva "se stai via per un po', puoi mettere in pausa
l'abbonamento". Ora gli esempi dicono solo quello che c'era nella bozza. In più Arturo guarda il genere del testo: una
nota di servizio si ferma al dato, un post può tenere anche il fastidio o la gioia che hai scritto tu.

**Il principio**: un testo che firmi tu contiene solo cose che hai detto tu.

**A chi serve**: a chi fa rileggere ad Arturo email, post e proposte prima di mandarli.

**Da sapere**: la parte per i testi in inglese è aggiornata alla versione 5.0.2 di humanizer, il progetto da cui nasce
questa funzione. La tua voce e le tue correzioni restano come sono.

## 2026-12-31 — Arturo non ti chiede più di scrivere /clear al posto suo

**Cosa cambia**: quando una conversazione è quasi piena, il lavoro riparte in una pulita, e a farlo dev'essere Arturo.
Una regola fermava già le chiusure come "scrivi /clear e poi /inizio", ma le sfuggivano le frasi con qualche parola in
mezzo, per esempio "scrivi tu, qui sul Mac, /clear". Ora riconosce anche quelle, e la sessione fa il passo da
sola. Se invece in fondo c'è una domanda per te, aspetta la tua risposta.

**Il principio**: un passo che Arturo può fare da solo non torna a te.

**A chi serve**: a chi fa lavori lunghi, che passano da una conversazione all'altra.

**Da sapere**: la regola ferma ogni risposta una volta sola. Se la ripartenza non può partire, Arturo continua lì oppure
ti dice che cosa la blocca.

## 2026-12-31 — Due sessioni insieme non si cancellano più il lavoro

**Cosa cambia**: se tieni aperte più sessioni, una poteva scrivere sopra il lavoro dell'altra. Succedeva quando univi
due progetti mentre un'altra sessione segnava una decisione, o quando tornavi alla versione di prima di Arturo mentre
un'altra salvava. Ora chi arriva dopo rilegge, e quello che ha scritto l'altra resta. Anche un aggiornamento lasciato
a metà si mette da parte per intero, coi file nuovi e le immagini.

**Il principio**: quello che hai scritto vale più di quello che sta facendo Arturo.

**A chi serve**: a chi lavora con più sessioni aperte, e a chi ha modificato i file di Arturo.

**Da sapere**: se Arturo trova un lavoro nuovo a metà strada si ferma e ti dice di rilanciare. Un comando che contiene
insieme una cosa da confermare e una vietata adesso si blocca, invece di chiederti un sì. E se una segnalazione arriva
ma la ricevuta si perde per strada, Arturo la riprende da solo alla sessione dopo.

## 2026-12-31 — Quello che è personale parte solo verso un posto privato

**Cosa cambia**: `/fine` salva la tua configurazione nel tuo repository su GitHub. Se quel repository non è privato,
appunti, passaggi di consegne e `CLAUDE.md` restano sul tuo computer. Fin qui Arturo guardava solo i file da salvare
in quel momento. Ora guarda anche quelli che aspettavano di partire, per esempio da quando il repository era privato:
se ce n'è uno personale non manda niente, e ti dice quale. Lo stesso controllo vale per ogni indirizzo a cui il
salvataggio arriva davvero. E quando chiedi di essere dimenticato, Arturo aspetta che finisca ogni invio in corso,
anche quello di nome ed email.

**Il principio**: prima di mandare una cosa si guarda dove va e che cosa c'è dentro, tutto.

**A chi serve**: a chi tiene la configurazione su GitHub, e a chi ha dato il suo nome a chi mantiene Arturo.

**Da sapere**: se `/fine` si ferma qui, rendi privato il repository e il salvataggio dopo parte da solo. Se GitHub non
risponde, Arturo aspetta la volta dopo. Cosa esce dal tuo computer sta in `docs/privacy.md`.

## 2026-12-31 — Il passaggio al plugin ha una data: 31 gennaio 2027

**Cosa cambia**: chi ha installato Arturo prima del plugin ha ancora la copia dentro `~/.claude`. All'avvio Arturo
proponeva già il passaggio, ma non diceva entro quando. Ora la data è nell'avviso: la copia riceve aggiornamenti fino
al 31 gennaio 2027, poi i rilasci escono solo come plugin.

**Il principio**: una scadenza si dice prima, e nel posto dove la persona guarda ogni giorno.

**A chi serve**: a chi ha installato Arturo prima del plugin. Se hai già il plugin non devi fare niente.

**Da sapere**: `arturo migra --prova` ti mostra cosa cambierebbe senza toccare niente. Dopo la data la tua copia
continua a funzionare, ma non riceve più correzioni. I passi sono in `docs/migrazione.md`.

## 2026-12-29 — Fai il login e Arturo riparte da solo

**Cosa cambia**: quando Arturo lavora in Chrome e un sito chiede l'accesso, apre la pagina e ti dice dove entrare. Prima
aspettava che tornassi a scrivergli "entrato". Ora guarda da solo se sei dentro, e riprende il lavoro.

**Il principio**: se una cosa si vede sullo schermo, Arturo la guarda invece di chiedertela.

**A chi serve**: a chi fa lavorare Arturo su siti con un accesso, come la posta, un gestionale o un negozio online.

**Da sapere**: Arturo guarda la scheda dopo 1, 2, 4, 8 e 15 minuti, poi smette e ti dice cosa manca. La password la
scrivi sempre tu. Per un codice sul telefono o un'impronta ti chiede ancora di avvisarlo.

## 2026-12-29 — Niente più falso allarme quando Arturo usa Chrome

**Cosa cambia**: mentre Claude lavorava in Chrome, a ogni passaggio poteva comparire "Possibile prompt injection", cioè
l'avviso di un testo che prova a dargli ordini. Usciva anche su una pagina normale: a farlo scattare era un promemoria
che lo strumento di Chrome aggiunge da solo. Ora quel promemoria non conta più (segnalazione n. 174).

**Il principio**: un allarme che suona sempre non si ascolta più. Deve suonare quando c'è qualcosa.

**A chi serve**: a chi fa lavorare Claude nelle pagine web con Chrome.

**Da sapere**: Arturo ignora solo quel testo, identico parola per parola. Se una pagina lo cambia o nasconde altre
richieste, l'avviso esce ancora.

## 2026-12-29 — Chi lavora in tmux apre la sessione nuova in una scheda di tmux

**Cosa cambia**: dal pannello `/dafare` il tasto `o` apre una sessione su un todo. Se lavori in tmux, il programma che
tiene più schede in una finestra sola, la sessione nasce in una scheda nuova lì dentro, accanto alle altre. Prima si
apriva una finestra a parte (proposta n. 176), e chi usava iTerm2 si trovava nel Terminale di Apple (segnalazione n. 175).

**Il principio**: una sessione nuova nasce dove stai già lavorando.

**A chi serve**: a chi usa tmux, su Mac e su Linux.

**Da sapere**: Arturo se ne accorge da solo. Se preferisci la finestra a parte, imposta `ARTURO_TERMINALE=iterm` oppure
`ARTURO_TERMINALE=terminal`. Quando chiudi Claude la scheda resta aperta, pronta per altri comandi.

## 2026-12-29 — In Volta le liste che chiedi ad Arturo si aprono nel pannello di lato

**Cosa cambia**: scrivi "dammi cinque idee per la newsletter" o "elencami i preventivi aperti", e la risposta ha almeno
tre voci. Ora la lista si apre nel pannello di lato di Volta: ogni riga ha il suo perché, e la commenti una per una.
Prima succedeva solo quando Arturo ti chiedeva "dimmi quali vuoi". Vale anche per una domanda come "quale preferisci?".

**Il principio**: se chiedi una lista è per ragionarci sopra, e una riga alla volta è più facile che in un testo lungo.

**A chi serve**: a chi lavora con Volta. Volta è una prova di chi mantiene Arturo: per ora non è disponibile per tutti.

**Da sapere**: gli elenchi che non hai chiesto, come i passi fatti o i file toccati, restano in chat. Anche una scelta fra
due cose. Il pannello non esegue niente: scelte e commenti arrivano ad Arturo come un messaggio.

## 2026-12-29 — Una sessione chiusa resta sotto il progetto che avevi scelto

**Cosa cambia**: quando apri una sessione con `/inizio` e il nome di un progetto, Arturo la tiene sotto quel nome. A
sessione chiusa però contava il progetto indovinato dal contenuto, e un lavoro sui conti poteva finire sotto un
cliente che non c'entrava. Ora resta il progetto scelto da te.

**Il principio**: una scelta tua vale più di un'ipotesi di Arturo, anche dopo la fine del lavoro.

**A chi serve**: a chi segue più progetti e ritrova le sessioni di ieri nell'elenco di Volta. Volta è una prova di chi
mantiene Arturo: per ora non è disponibile per tutti.

**Da sapere**: se apri una sessione senza dire il progetto, Arturo lo deduce ancora dal contenuto. Le sessioni già
chiuse non cambiano.

## 2026-12-29 — Arturo consuma meno a ogni conversazione

**Cosa cambia**: ogni volta che apri Claude Code, Arturo gli fa leggere le sue regole e l'elenco di ciò che sa fare. Quel
testo occupa una parte della tua quota prima ancora della tua richiesta. Ora è più corto di circa un ottavo, e le regole
sono le stesse, dette con meno parole.

**Il principio**: ciò che si legge ogni volta deve essere corto. I dettagli si leggono quando servono.

**A chi serve**: a tutti, soprattutto a chi apre molte conversazioni brevi. In una conversazione lunga la differenza si
nota meno.

**Da sapere**: non devi fare niente. Abbiamo riprovato le regole principali con conversazioni vere: valgono ancora.

## 2026-12-29 — In Volta le proposte di Arturo si aprono da sole nel pannello di lato

**Cosa cambia**: a fine lavoro Arturo a volte ti chiede "dimmi quali vuoi", e le proposte stanno più su nella
conversazione o in un documento. Ora, se le proposte sono almeno tre, le mette nel pannello di lato di Volta prima di
fermarsi. Ogni riga ha il suo perché e la scelta che ti consiglia: scegli con un clic e mandi tutto insieme.

**Il principio**: per scegliere bene devi vedere le proposte accanto alla domanda, non andarle a cercare.

**A chi serve**: a chi lavora con Volta. Volta è una prova di chi mantiene Arturo: per ora non è disponibile per tutti.

**Da sapere**: un sì o un no, e una scelta fra due cose, restano in chat. Il pannello non esegue niente: le tue scelte
arrivano ad Arturo come un messaggio. Senza Volta non cambia nulla.

## 2026-12-29 — Una variabile con un nome corto non ferma più i tuoi script

**Cosa cambia**: `nc` è un programma che manda dati in rete, e Arturo ti chiede conferma prima di usarlo. Ma `nc` può
essere anche il nome che uno script Python dà alle note di credito. Se Arturo scriveva uno script così per i tuoi
conti, compariva una domanda su un invio che non esisteva. Ora riconosce che lì è solo un nome, e lo script parte.

**Il principio**: una domanda serve quando qualcosa sta per uscire dal computer. Se compare a caso, si impara a
ignorarla.

**A chi serve**: a chi fa fare ad Arturo conti e tabelle, per esempio con fatture e note di credito.

**Da sapere**: un invio vero con `nc` verso un altro computer chiede ancora il tuo sì, anche se è scritto dentro uno
script. Uno script che lancia altri programmi può ancora farti una domanda di troppo.

## 2026-12-29 — Senza un kit, Arturo parte subito dai tuoi file

**Cosa cambia**: se chiedevi un lavoro da kit, per esempio confrontare fatture o fonti, e quel kit non era installato,
Arturo apriva spesso uno strumento che non c'entrava, come la lista delle cose da fare. Ora comincia dai tuoi file. Se il
kit c'è, la sua guida si apre per prima, come adesso.

**Il principio**: un'istruzione deve arrivare solo a chi ha lo strumento di cui parla.

**A chi serve**: a chi usa Arturo senza kit, o ne ha installato uno solo.

**Da sapere**: dopo aver installato un kit chiudi e riapri Claude Code, così Arturo sa che c'è.

## 2026-12-29 — Arturo ti chiede una volta sola di cambiare le tue istruzioni

**Cosa cambia**: le istruzioni che Claude legge a ogni avvio stanno in un file, `CLAUDE.md`. Quando Arturo voleva
aggiungerci una riga te lo chiedeva in chat, e poi compariva anche la finestra di conferma. Ora, per una riga, c'è solo
la finestra, che ti mostra il testo. Più righe insieme fanno una modifica sola, quindi una finestra sola. Con `/setup`
approvi ancora in chat la bozza intera, poi confermi una volta. Se scrivi il nome di quel file in una pagina web,
Arturo non lo scambia più per una modifica.

**Il principio**: una conferma protegge se la leggi. Due conferme per la stessa cosa insegnano a dire sì senza leggere.

**A chi serve**: a chi usa `/setup`, `/inizio`, `/fine` e `/diagnosi`.

**Da sapere**: ogni modifica a quel file chiede ancora il tuo sì. Se `/fine` parte senza di te, Arturo non tocca le
istruzioni del progetto: scrive la nota nella sua scheda, così non resta fermo ad aspettarti. Uno script lungo che cita
quel file in una pagina può ancora farti una domanda di troppo.

## 2026-12-29 — Una nota con un indirizzo del tuo computer si salva

**Cosa cambia**: se lavori con un programma aperto sul tuo computer, il suo indirizzo comincia con `127.0.0.1` o
`localhost`. Prima Arturo poteva rifiutare una nota del progetto che lo conteneva, perché la scambiava per un invio di
dati a un sito. Ora la nota si salva (segnalazione n. 171).

**Il principio**: un controllo deve fermare ciò che esce dal computer, non ciò che resta dentro.

**A chi serve**: a chi costruisce pagine o usa programmi che si aprono nel browser ma girano sul proprio computer.

**Da sapere**: un indirizzo esterno accanto a un ordine come "invia" ferma ancora la nota.

## 2026-12-29 — Un aggiornamento non riuscito si vede anche se capita a una persona sola

**Cosa cambia**: chi mantiene Arturo riceve ogni settimana l'elenco degli aggiornamenti non riusciti. Prima quelli
riusciti occupavano quasi tutto l'elenco, e un guasto raro restava fuori. Ora ci sono solo i guasti, con il numero di
installazioni che li hanno avuti.

**Il principio**: un elenco di guasti deve contenere solo guasti.

**A chi serve**: a chi resta fermo a una versione vecchia senza saperlo.

**Da sapere**: i dati inviati restano gli stessi di prima.

## 2026-12-29 — Una correzione vale anche per i passi già fatti

**Cosa cambia**: quando correggi Arturo, lui segna la regola e la tiene per tutta la sessione. Ora, appena l'ha segnata,
cerca anche gli altri punti dello stesso lavoro che non la seguono, li corregge e ti dice quali ha trovato
(segnalazione n. 173).

**Il principio**: un errore corretto in un punto solo torna dagli altri.

**A chi serve**: a chi fa lavori lunghi, con molti passi uno dopo l'altro.

**Da sapere**: la ricerca riguarda il lavoro in corso, non gli altri progetti.

## 2026-12-29 — Prima di farti toccare un apparecchio, Arturo legge la guida del produttore

**Cosa cambia**: se un router, una stampante o un altro apparecchio non funziona, Arturo cerca prima la guida del
produttore per quel modello. Prima di ogni cambio ti dice che cosa può smettere di funzionare e come tornare indietro
(segnalazione n. 170).

**Il principio**: chi ha costruito l'apparecchio lo conosce meglio di un consiglio generico.

**A chi serve**: a chi chiede aiuto per la rete di casa o per un dispositivo che si blocca.

**Da sapere**: aiuta dire subito marca e modello.

## 2026-12-29 — Il titolo della scheda compare anche se avvii Claude con la maiuscola

**Cosa cambia**: su Mac puoi aprire Claude Code scrivendo `Claude` invece di `claude`. Prima, in quel caso, la scheda del
terminale restava senza il nome del progetto. Ora il nome compare. Arturo riconosce quella sessione anche quando deve
aggiornarsi, e aspetta che tu l'abbia chiusa (segnalazione n. 169).

**Il principio**: due modi di scrivere lo stesso comando devono dare lo stesso risultato.

**A chi serve**: a chi lavora su Mac con più schede aperte, una per progetto.

**Da sapere**: l'app di Claude per il computer non conta come sessione aperta, quindi non ferma gli aggiornamenti.

## 2026-12-28 — Su Windows, se cade la rete, Arturo non resta più fermo all'apertura o alla chiusura

**Cosa cambia**: `/inizio`, `/fine` e gli aggiornamenti scaricano dati da internet e hanno un tempo massimo. Prima, su
Windows, se la rete cadeva a metà potevano restare fermi anche oltre quel tempo. Ora allo scadere del tempo vanno
avanti, e ti dicono che cosa non hanno scaricato. Su Mac e Linux andava già bene.

**Il principio**: un tempo massimo deve valere davvero, anche quando la rete non risponde.

**A chi serve**: a chi usa Arturo su Windows con una connessione che va e viene.

**Da sapere**: quello che non è stato scaricato arriva al giro dopo, quando la rete torna.

## 2026-12-28 — Su Windows un progetto spostato non compare più due volte

**Cosa cambia**: se sposti un progetto in un'altra cartella e lasci un collegamento al posto vecchio, Arturo lo conta
una volta sola. Prima, su Windows, `/inizio --tutti` poteva mostrarlo due volte, col posto nuovo e con quello vecchio.
Su Mac e Linux andava già bene.

**Il principio**: un collegamento porta a un progetto, non è un progetto in più.

**A chi serve**: a chi usa Arturo su Windows e ha riordinato le cartelle dei progetti in aree.

**Da sapere**: un collegamento che porta fuori dalla cartella dei progetti, per esempio a un disco esterno, resta un
progetto come prima.

## 2026-12-28 — Il kit ricerca apre le pagine prima di risponderti, e ti dice quale numero non ha una fonte

**Cosa cambia**: prima, con un modello piccolo come Haiku, una ricerca poteva fermarsi ai titoli dei risultati: "vero,
ma non ho aperto la pagina". Ora ogni fatto che conta vuole la sua pagina aperta, anche quello che sembra ovvio. Arturo
legge le pagine e i PDF parola per parola, e copia la frase vera. Da tre fatti in su la risposta sta in un file, e un
programma lo ricontrolla: trova anche un numero scritto senza dire da dove viene, e una pagina che Arturo ammette di non
aver aperto. I conti fatti da Arturo sono segnati "conto mio", i numeri che gli hai dato tu "dato tuo".

**Il principio**: il titolo di una pagina dice dove guardare, non che cosa è vero.

**A chi serve**: a chi pubblica, compra o decide in base a una ricerca, soprattutto con un modello piccolo.

**Da sapere**: molti negozi e siti di recensioni rifiutano i programmi: lì il prezzo lo controlli tu. Ogni sito aperto
vede la visita. Per avere i testi nuovi dopo l'aggiornamento scrivi "aggiorna il kit ricerca".

## 2026-12-28 — I messaggi di fine lavoro non si fermano più a cinque righe

**Cosa cambia**: prima il messaggio di fine lavoro aveva un tetto di cinque righe, e un fatto utile poteva restare fuori.
Ora contiene tutto ciò che ti serve per decidere, una cosa per riga, e niente altro. Se hai otto cose da scegliere, le
vedi tutte e otto.

**Il principio**: la misura giusta è ciò che serve a te per decidere, non un numero di righe.

**A chi serve**: a chi usa lo stile Conciso, soprattutto quando un lavoro finisce con più di una scelta da fare.

**Da sapere**: restano fuori il riepilogo dei passi, l'elenco dei file toccati e le spiegazioni che non hai chiesto. Se
un messaggio ti sembra lungo, scrivi "più corto".

## 2026-12-28 — I kit partono con la domanda detta a parole tue, e i loro controlli trovano più errori

**Cosa cambia**: prima, se scrivevi "fammi il punto sulle spese" senza nominare il kit, a volte Arturo leggeva i file e
rispondeva subito, saltando la guida e il controllo. Ora i sette kit dicono di aprire la guida per prima, e il
controllo gira prima della risposta. I programmi che controllano trovano anche errori che prima passavano: un
pagamento con la data di domani contato come fatto, un file che sembra firmato e non lo è, una tabella che si dice a
posto quando manca un importo. E danno meno falsi allarmi: "120 giorni" e "centoventi giorni" ora sono lo stesso.

**Il principio**: un controllo vale sul testo che consegni, non su quello di prima.

**A chi serve**: a chi ha installato un kit, soprattutto se usa un modello piccolo come Haiku.

**Da sapere**: la guida la sceglie Claude, quindi può ancora saltarla: scrivi il suo nome, per esempio `/conti`, e si
apre di sicuro. Per avere i testi nuovi dopo l'aggiornamento scrivi "aggiorna il kit" col suo nome.

## 2026-12-27 — Scrivi "installa il kit conti" e chiedi se le spese tornano con le fatture, e quanto resta

**Cosa cambia**: prima il foglio delle spese e la cartella delle fatture li confrontavi a mano, una riga alla volta. Col kit conti di
progetto chiedi "controlla le spese con le fatture", "quanto ci resta?", "fammi il budget della festa" o "prepara il
rendiconto". Un programma legge le fatture elettroniche e trova una somma sbagliata, una fattura contata due volte, una che
nessuno ha registrato, una scadenza passata. Poi dice quanto resta per ogni voce, tolto anche ciò che hai già ordinato.

**Il principio**: una differenza si spiega, non si aggiusta. Le somme le fa un programma, mai Claude a mente.

**A chi serve**: a chi tiene i soldi di un progetto, di un evento, di una ristrutturazione o di un'associazione.

**Da sapere**: il tuo foglio non viene toccato, il lavoro si fa su file accanto. Il programma non sa se una spesa è deducibile o
ammessa da un bando: per quello c'è il commercialista. Non scarica niente, e le fatture non vanno a nessun altro sito. Per le fatture
in PDF serve `pdftotext`, se no si guardano a mano. Pagare e inviare restano a te. Fra i dati d'uso, se li hai accettati, si
aggiunge il nome `conti`: i dettagli sono in `docs/privacy.md`.

## 2026-12-27 — Scrivi "installa il kit riunioni" e chiedi che cosa si è deciso, chi fa che cosa e entro quando

**Cosa cambia**: prima il riassunto di una call poteva contenere una decisione che nessuno aveva preso. Col kit riunioni dai ad Arturo la
trascrizione, o i tuoi appunti, e chiedi "che cosa abbiamo deciso?". Ogni decisione e ogni cosa da fare porta la frase detta e il
minuto, e un programma controlla che sia stata detta davvero. Puoi anche chiedere di preparare una riunione, di scrivere il
verbale di un'assemblea, o "che cosa avevamo deciso sul prezzo?".

**Il principio**: se nessuno ha preso un compito, il resoconto dice "non detto". Un nome messo a caso fa più danni di un buco.

**A chi serve**: a chi ha riunioni di lavoro, e a chi tiene i verbali di un'associazione o di un condominio.

**Da sapere**: il programma trova una frase inventata, non una frase vera capita male: rileggi le decisioni che pesano. Non scarica
niente, e la trascrizione non va a nessun altro sito. Se hai solo l'audio serve un programma in più, `whisper`, che lavora sul
tuo computer. Mandare il resoconto e firmare il verbale restano a te. Fra i dati d'uso, se li hai accettati, si aggiunge il nome
`riunioni`: i dettagli sono in `docs/privacy.md`.

## 2026-12-27 — Scrivi "installa il kit bandi" e chiedi se puoi partecipare, e se è tutto pronto per l'invio

**Cosa cambia**: prima un bando di quaranta pagine lo leggevi da solo, e l'errore lo scoprivi dopo la scadenza. Col kit bandi
chiedi "ci sono contributi per…?", "possiamo partecipare a questo bando?", "scriviamo la domanda" o "è tutto pronto?". Arturo
legge tutti i documenti e porta ogni requisito con la frase e la pagina, poi ti dice se conviene. Prima dell'invio un programma
guarda se manca un file, se una firma digitale non c'è, se un testo è troppo lungo e se i conti non tornano.

**Il principio**: comanda il documento di quel bando, non il riassunto trovato su un sito.

**A chi serve**: ad associazioni, imprese, professionisti, artisti ed enti che chiedono un contributo o partecipano a una gara.

**Da sapere**: se il bando chiede di dichiarare l'uso dell'IA, e la domanda la scrivi con Claude, la risposta è sì: il kit ti
aiuta a dirlo con le parole giuste. Il programma vede che una firma c'è, non se è valida. Non scarica niente, e i documenti
della candidatura non vanno a nessun sito. Per leggere i PDF servono i programmi `pdfinfo` e `pdftotext`. Firmare, pagare e
inviare restano a te. Fra i dati d'uso, se li hai accettati, si aggiunge il nome `bandi`: i dettagli sono in `docs/privacy.md`.

## 2026-12-27 — Scrivi "installa il kit seogeo" e chiedi perché il tuo sito non si trova su Google

**Cosa cambia**: prima, per sapere perché un sito non compare, serviva qualcuno del mestiere. Col kit SEO e GEO chiedi "il mio
sito non si trova su Google", "conviene fare una pagina su…?", "perché le visite sono calate?" o "ChatGPT ci nomina?". Arturo
legge il sito come lo riceve un motore di ricerca e ti dice al massimo cinque cose da fare, in ordine, ognuna con la prova.
C'è un percorso anche per chi ha un negozio o uno studio e vuole comparire su Google Maps.

**Il principio**: prima si toglie ciò che impedisce di comparire, poi si migliora il resto. Un voto su cento non dice che cosa fare.

**A chi serve**: a chi ha un sito, un'attività o un'associazione, e a chi fa siti per gli altri.

**Da sapere**: nessuno può garantirti una posizione, e il kit non lo promette. Non scarica niente. Il sito controllato vede la
visita, e i dati di Search Console restano fuori da ogni altro sito. Le pagine le pubblichi tu. Fra i dati d'uso, se li hai
accettati, si aggiunge il nome `seogeo`: i dettagli sono in `docs/privacy.md`.

## 2026-12-27 — Scrivi "installa il kit ricerca" e ogni fatto arriva con la frase della fonte, ricontrollata

**Cosa cambia**: prima a una ricerca di Claude dovevi credere, o riaprire i link uno per uno. Col kit ricerca chiedi "è vero
che…?", "fammi una ricerca su…", "quale stampante mi conviene?" o "in questi contratti quando si può disdire?". Arturo
sceglie il percorso, risale a chi ha detto la cosa per primo e copia la frase che regge ogni fatto. Quando scrive un
rapporto, uno script riapre le pagine citate e dice quali frasi non ci sono e quali numeri non tornano.

**Il principio**: una fonte vale se la puoi aprire e ci trovi quello che ti è stato detto. "Non l'ho trovato" è una risposta.

**A chi serve**: a chi studia, scrive, insegna o deve decidere qualcosa, e a chi ha una cartella di documenti da interrogare.

**Da sapere**: non scarica niente. Quando cerchi, le parole vanno al motore di ricerca e ogni sito vede la visita a una sua
pagina; i tuoi documenti non vanno a nessun sito. Il controllo trova una citazione inventata, non una vera usata male. Per
le fonti in PDF serve il programma `pdftotext`. Fra i dati d'uso, se li hai accettati, si aggiunge il nome `ricerca`: i
dettagli sono in `docs/privacy.md`.

## 2026-12-27 — Scrivi "installa il kit testi" e chiedi email, post, articoli e proposte con parole tue

**Cosa cambia**: prima per un testo toccava a te dire a Claude da dove partire e che cosa controllare. Col kit testi chiedi
"scrivimi un'email per disdire la palestra" o "da questa trascrizione fai un articolo". Arturo sceglie il percorso,
raccoglie i fatti che mancano e scrive con la tua voce. Se il testo nasce da una trascrizione o da un brief, uno script
elenca le citazioni, i numeri e i nomi che lì non ci sono.

**Il principio**: la voce è di chi firma, e un fatto che nessuno ha detto non entra nel testo, anche se suona bene.

**A chi serve**: a chi scrive per lavoro email, post, newsletter, proposte e candidature, o ricava pezzi da interviste e
riunioni.

**Da sapere**: non scarica niente e dal computer non esce niente. Sette guide su come sono fatti lettere, newsletter,
titoli e altri testi sono di Michele Dal Santo, con licenza libera. Il controllo trova ciò che manca, non il senso: chi ha
detto che cosa lo guardi tu. Mandare e pubblicare restano a te. Fra i dati d'uso, se li hai accettati, si aggiunge il
nome `testi`: i dettagli sono in `docs/privacy.md`.

## 2026-12-27 — Il kit visivo prova la tua pagina prima di consegnartela, anche da telefono

**Cosa cambia**: prima il kit visivo guardava la pagina finita in due fotografie, larga e da telefono, e non premeva niente.
Ora arriva anche Taste Skill, di Leon Lin e blueemi. Apre la pagina a cinque larghezze e fa il gesto per cui la pagina
esiste, per esempio "Prenota un posto". Nella nostra prova ha trovato un pulsante che dal telefono non rispondeva e una
riga di orari che usciva dallo schermo. E se uno stile ti piace ma vuoi disporre diversamente la prima schermata, ti dà
altre disposizioni da cui partire.

**Il principio**: una pagina è finita quando funziona per chi la usa, e una fotografia non lo dice.

**A chi serve**: a chi fa pagine e siti con il kit visivo.

**Da sapere**: se hai già il kit, Arturo ti avvisa all'avvio e aggiunge Taste Skill solo dopo il tuo sì. Serve Node.js
dalla versione 22: senza, il resto del kit funziona come prima. Dal computer non esce niente di tuo. La versione intera di
Taste Skill aggiunge un controllo che parte da solo a ogni risposta: Arturo installa quella leggera, che non ce l'ha.

## 2026-12-27 — Una copia privata su GitHub di memoria, cose da fare e riepiloghi

**Cosa cambia**: se hai installato Arturo come plugin, quello che ricorda di te stava solo sul tuo computer: col disco
rotto lo perdevi. Ora puoi dire "tieni una copia privata su GitHub". Arturo ti mostra quali cartelle escono, quanto pesano
e come si chiama il repository, cioè la cartella su GitHub dove le mette. Solo dopo il tuo sì la crea, privata, e la
riempie. Da lì la copia si aggiorna da sola ogni volta che chiudi un lavoro.

**Il principio**: i tuoi dati escono dal computer solo quando hai visto quali sono e dove vanno.

**A chi serve**: a chi lavora con Arturo da un po' e non ha un salvataggio altrove.

**Da sapere**: restano sul computer le conversazioni con Claude, le chiavi, le cache e le impostazioni. Prima di ogni
invio Arturo controlla che il repository sia ancora privato e che nelle righe nuove non ci siano password o chiavi: se
qualcosa non torna, non parte niente e te lo dice. Serve un account GitHub. È un salvataggio, non tiene uguali due
computer. Per spegnerla: "spegni la copia su GitHub". I dettagli sui dati stanno in `docs/privacy.md`.

## 2026-12-26 — Scrivi "riprendiamo" per ripartire e "basta per oggi" per chiudere

**Cosa cambia**: per riprendere un lavoro serviva il comando `/inizio` col nome del progetto, e per chiuderlo `/fine`. Ora
bastano parole tue: "riprendiamo", "continuiamo col festival", "basta per oggi". Se non dici quale lavoro, e la cartella non
lo dice, Arturo apre l'ultimo che avete salvato e ti dice quale ha scelto. I comandi restano e fanno le stesse cose.

**Il principio**: il modo più semplice per cominciare e finire una giornata è dirlo, senza imparare un comando.

**A chi serve**: a chi ha appena installato Arturo, e a chi non si ricorda mai i comandi.

**Da sapere**: se chiudi la finestra senza dire niente, Arturo salva da solo i file e la tua ultima richiesta. Le decisioni
no: quelle le scrive quando chiudi con lui. "Basta" detto di un solo lavoro non chiude la giornata.

## 2026-12-26 — Arturo si ricorda come correggi i tuoi testi

**Cosa cambia**: quando cambi una frase di un'email, di un post o di un altro testo che manderai fuori, Arturo se la segna e
la rilegge prima del testo dopo dello stesso tipo. Se tre correzioni dicono la stessa cosa ("mai *cortese riscontro*"), ti
propone una regola con le tre frasi davanti, e la aggiunge al tuo modo di scrivere solo se dici sì. Se poi la stessa
correzione torna, te lo dice e ti propone di riscrivere la regola o di toglierla. Cambia anche l'inizio: se Arturo non sa
ancora come scrivi, prima del primo testo ti chiede un testo tuo che ti piace. Se non ce l'hai, scrive lo stesso.

**Il principio**: una correzione serve subito, e una regola resta solo se funziona.

**A chi serve**: a chi fa scrivere ad Arturo testi da firmare e si ritrova a togliere sempre le stesse frasi.

**Da sapere**: le correzioni restano sul tuo computer per 90 giorni e a chi mantiene Arturo non arriva niente, nemmeno il
fatto che usi questa funzione. Per cancellarle scrivi "dimentica le correzioni ai miei testi". Prima di ogni modifica al tuo
modo di scrivere resta una copia di quello di prima. I dettagli sui dati stanno in `docs/privacy.md`. Per il lavoro completo
sulla tua voce resta `/voce`.

## 2026-12-26 — Le cose da fare possono stare nel database che usi già

**Cosa cambia**: se tieni già i tuoi lavori in Notion, Airtable, Trello o in un foglio, puoi dire ad Arturo "collega le mie
cose da fare a Notion". Arturo legge come funziona quel servizio, ti mostra tre righe vere e ti chiede se sono le tue. Poi,
col tuo sì, scrive una riga di prova, la cambia e la chiude. Solo se tutto riesce passa di là: da quel momento quando apri o
chiudi un lavoro Arturo legge e scrive nella tua tabella. Se l'hai già descritta in "Nuovo progetto" di Volta, parte da lì.

**Il principio**: uno strumento nuovo si adatta a quello che usi già, e si accende solo dopo averlo visto funzionare.

**A chi serve**: a chi ha già una lista di lavori in un altro posto e non vuole tenerne due.

**Da sapere**: la chiave del servizio la scrivi tu in una finestra a parte e resta nel portachiavi del computer, mai in chat.
I titoli delle cose da fare vanno al servizio che scegli e, come ogni testo su cui lavora Arturo, a Claude. Se qualcosa non
riesce restano su questo computer. Per tornare indietro: "scollega il database". La riga di prova la cancelli tu. I dettagli
sui dati stanno in `docs/privacy.md`.

## 2026-12-26 — Dici una volta sola dove tieni le cose da fare

**Cosa cambia**: chi usa Volta, la finestra di Arturo, al primo "Nuovo progetto" troverà una domanda: tieni le cose da fare
su questo computer, o in un database che usi già? Se hai già un database lo descrivi a parole, come a un collega, e vedi tre
cose da fare inventate che mostrano come Arturo lo leggerebbe. La risposta vale per tutti i progetti e resta salvata.

**Il principio**: una scelta che vale per tutto si chiede una volta, e con un esempio davanti si capisce prima di decidere.

**A chi serve**: a chi comincia un progetto nuovo e si chiede dove finiscono le sue cose da fare.

**Da sapere**: Arturo ricorda la descrizione, ma le cose da fare restano sul tuo computer finché non gli chiedi di collegare
il database (la voce qui sopra). Per preparare l'esempio la descrizione va a Claude, quindi non scriverci password o chiavi. La domanda compare
quando anche Volta è aggiornata.

## 2026-12-26 — Arturo non si ferma più quando legge dati da un'app del tuo computer

**Cosa cambia**: Arturo blocca chi scarica un programma da internet e lo esegue subito. A volte però scambiava per un
programma anche un elenco di dati: per esempio quando chiedeva a un'app aperta sul tuo computer quale nota mostrarti.
Ora distingue le due cose e il lavoro va avanti (segnalazione n. 167). La stessa correzione chiude anche il caso opposto:
una forma rara di comando in cui un programma scaricato e subito eseguito non veniva riconosciuto.

**Il principio**: una protezione che si ferma per niente insegna a ignorarla. Si corregge leggendo meglio il comando, non
abbassando la guardia.

**A chi serve**: a chi fa lavorare Arturo con altre app o servizi che rispondono con dei dati.

**Da sapere**: se un comando è scritto in un modo che Arturo non riesce a leggere con certezza, il blocco resta.

## 2026-12-26 — La schermata di apertura dice la versione giusta di Arturo

**Cosa cambia**: dopo un aggiornamento riuscito, la schermata di apertura poteva mostrare una versione vecchia, come
"Arturo 0.2.24, 462 modifiche non ancora rilasciate". Ora mostra quella che stai usando (segnalazione n. 168).

**Il principio**: il numero si legge dal pacchetto installato, non da quello che gli sta intorno.

**A chi serve**: a chi tiene la cartella delle impostazioni di Claude Code in un suo archivio con la cronologia, e aveva
usato lì una versione vecchia di Arturo.

**Da sapere**: l'aggiornamento era riuscito anche prima, era sbagliato solo il numero mostrato.

## 2026-12-26 — Scrivi "installa il kit visivo" e fai pagine, schemi e immagini

**Cosa cambia**: gli strumenti di design c'erano già, ma andavano installati uno per uno con comandi da terminale, e poi
toccava a te sapere quale usare. Ora sono un kit: scrivi "installa il kit visivo", leggi cosa arriva, dici sì. Da lì chiedi
con parole tue, per esempio "mi serve una pagina per la festa del condominio" o "fammi uno schema di come funziona la
caldaia". Arturo ti fa poche domande, ti mostra delle bozze quando c'è da scegliere e apre il risultato finito.

**Il principio**: uno strumento serve se qualcuno ti accompagna dalla richiesta al risultato. Le versioni le controlla
prima chi mantiene Arturo, e le nuove arrivano solo dopo un tuo sì.

**A chi serve**: a chi ha bisogno di una pagina, uno schema o una figura e non sa da dove cominciare.

**Da sapere**: il kit scarica gli strumenti dai siti dei loro autori. Prima del sì Arturo ti dice cosa esce dal computer,
strumento per strumento. Foto e illustrazioni non le disegna: ti scrive la richiesta da incollare in un programma che le
fa. Se avevi già uno di questi strumenti, resta il tuo. Per toglierlo scrivi "togli il kit visivo". Fra i dati d'uso, se li
hai accettati, si aggiunge il nome `visivo`: i dettagli sono in `docs/privacy.md`.

## 2026-12-26 — Su Windows l'avviso di un aggiornamento sospetto non sparisce più da solo

**Cosa cambia**: se un aggiornamento non ha la firma di chi mantiene Arturo, Arturo non lo installa e avvisa: "possibile
compromissione". Su Windows, di rado, l'avviso poteva sparire al controllo dopo, e la barra in basso tornava a dire "si
installa alla chiusura". Ora l'avviso resta finché la copia non torna in regola.

**Il principio**: se Arturo non riesce a leggere un suo file non lo tratta come vuoto. Riprova, e se non ci riesce non ci
scrive sopra.

**A chi serve**: a chi usa Arturo su Windows, soprattutto con più sessioni aperte insieme.

**Da sapere**: anche senza l'avviso, un aggiornamento senza firma valida non si installava: Arturo ricontrolla la firma
ogni volta, prima di installare.

## 2026-12-26 — Arturo ti chiede prima di aggiungere cose da fare che non hai chiesto

**Cosa cambia**: a fine lavoro Arturo aggiungeva da solo ai tuoi todo anche idee sue, per esempio "rifare l'indice" o
"controllare di nuovo le foto", e l'elenco cresceva. Ora nell'elenco entrano solo le cose che hai chiesto e ciò che resta di
un lavoro chiesto. Le idee di Arturo diventano proposte: te le mostra tutte insieme quando apri o chiudi una sessione, e
tu rispondi "tutte", con i numeri di quelle che vuoi, o "nessuna".

**Il principio**: una lista di cose da fare serve se ci riconosci dentro le tue. Chi propone deve anche saper smettere
(segnalazione n. 153).

**A chi serve**: a chi apre l'elenco e ci trova decine di voci che non ricorda di aver chiesto.

**Da sapere**: dopo tre no di fila allo stesso genere di proposta, per esempio le migliorie, Arturo smette di farne. Per
riaverle basta dirglielo. Una cosa a cui hai detto no non torna per 90 giorni, e una proposta senza risposta sparisce dopo
30. I todo che hai già restano come sono.

## 2026-12-25 — Prima di eliminare un controllo automatico di GitHub, Claude chiede

**Cosa cambia**: GitHub tiene per ogni controllo automatico di un progetto (Actions) una pagina con l'esito e i messaggi.
Claude poteva eliminarla senza chiedere. Ora si ferma e aspetta il tuo sì. Guardare i controlli resta libero.

**Il principio**: ciò che non si può recuperare si elimina solo con un sì. Con la pagina sparisce anche la prova di cosa
non aveva funzionato.

**A chi serve**: a chi usa Claude su un progetto con le automazioni di GitHub accese.

**Da sapere**: vale per il comando `gh run delete`. Rilanciare un controllo chiedeva già conferma.

## 2026-12-25 — Se chiedi un consiglio, Arturo ti spiega anche il perché

**Cosa cambia**: alle domande Arturo rispondeva troppo in breve, perché usava lo stesso limite di righe dei messaggi di
fine lavoro. Ora, se chiedi un consiglio o una spiegazione, trovi la risposta, il perché, un esempio preso dal tuo caso e
che cosa gli farebbe cambiare idea. I messaggi di fine lavoro restano corti. In più, se chiedi "cos'è Volta?", Arturo te
lo sa dire.

**Il principio**: un lavoro finito si racconta in poche righe. Un consiglio serve solo se capisci da dove viene.

**A chi serve**: a chi usa Arturo anche per ragionare su una scelta, non solo per far fare le cose.

**Da sapere**: nella prova, su quattro domande e due modelli, le risposte si sono allungate del 40-50%. Se le vuoi più
corte, scrivilo nella richiesta.

## 2026-12-25 — Le tue chat e le tue catture dello schermo restano chiuse

**Cosa cambia**: se chiedi ad Arturo un elenco di file da buttare, guarda nome, data e peso, e non apre le immagini. Prima
poteva aprire anche la cattura di una chat privata e riportarne le parole in un testo (segnalazione n. 165). Ora chat, posta
e catture si aprono solo se lo chiedi tu, o con un comando che le legge, come `/monitor`. Se Arturo si trova davanti a una
cosa privata che non gli hai chiesto di leggere, si ferma e te lo dice.

**Il principio**: quello che Claude legge passa dai server di Anthropic. Per le cose private la scelta è tua.

**A chi serve**: a tutti, e soprattutto a chi lascia un lavoro da fare mentre non c'è.

**Da sapere**: è un'istruzione che Claude segue, non un blocco. Se vedi che apre lo stesso una cosa privata, scrivi
`/segnala`.

## 2026-12-25 — Un file solo per lavoro, e le prove nel Cestino

**Cosa cambia**: un documento o un'immagine che Claude genera tiene un nome solo e si riscrive, senza `-v2` e `-finale`. Se
vuoi la versione di prima, chiedila: Arturo conserva la storia dello script che genera il file. A fine lavoro `/fine` ti
elenca prove e copie superate, e con un sì solo vanno nel Cestino.

**Il principio**: una cartella con dieci versioni non dice qual è quella buona. Conservare la ricetta pesa pochi KB,
conservare ogni risultato pesa GB.

**A chi serve**: a chi fa presentazioni, documenti e immagini, e si ritrova il disco pieno di copie.

**Da sapere**: il Cestino è quello del tuo computer, quindi un file si riprende. Senza il tuo sì non si sposta niente, e un
file che hai modificato a mano non viene riscritto senza chiedertelo.

## 2026-12-25 — Se usi ancora la vecchia cartella di Claude Code, Arturo te lo dice

**Cosa cambia**: chi teneva Arturo in una cartella a parte e poi è passato a quella normale, `~/.claude`, poteva restare
nella vecchia senza accorgersene. Bastava una riga dimenticata nelle impostazioni del terminale: memoria, todo e
impostazioni nuove finivano ancora lì. Ora all'avvio Arturo ti dice quale cartella sta usando e dove si trova quella
riga, e la toglie dopo il tuo sì.

**Il principio**: se il lavoro finisce in un posto diverso da quello che pensi, devi saperlo subito.

**A chi serve**: a chi ha provato Arturo in una cartella separata e poi l'ha spostato.

**Da sapere**: l'avviso esce una volta sola. Se tieni due cartelle apposta, per esempio una personale e una
dell'azienda, non devi fare niente. La cartella vecchia non viene cancellata.

## 2026-12-25 — Gli aggiornamenti di Arturo si chiedono anche dal sito

**Cosa cambia**: per ricevere l'email settimanale con le novità serviva Arturo installato. Ora il server accetta anche il
modulo del sito: lasci l'email, ricevi un messaggio di Arturo e confermi con un pulsante.

**Il principio**: un indirizzo vale solo se lo conferma chi lo legge, da qualunque parte arrivi.

**A chi serve**: a chi vuole seguire Arturo prima di installarlo.

**Da sapere**: se non confermi, l'indirizzo si cancella dopo 30 giorni. Ci si toglie dal link in fondo a ogni email. La
pagina arriva sul sito dopo questa versione. I dettagli sono in [`docs/privacy.md`](docs/privacy.md).

## 2026-12-25 — Cosa Claude legge di un progetto che ti passa un altro

**Cosa cambia**: se importi il fascicolo di un collega con `arturo fascicolo importa`, Claude legge da solo la scheda, i
todo e i riepiloghi del progetto. Prima di aprire un altro testo arrivato col fascicolo ti chiede un sì.

Cambia anche la convivenza con altri plugin: se uno detta la forma delle risposte, per esempio ponytail, forma e chiusura
restano quelle di Arturo (segnalazione n. 145). Una regola tua nel `CLAUDE.md` vince su tutti.

**Il principio**: quello che Claude legge passa dai server di Anthropic. Per i testi di un'altra persona la scelta è tua.

**A chi serve**: a chi si passa i progetti fra colleghi, e a chi usa Arturo insieme ad altri plugin.

**Da sapere**: l'intervista di `/inizio` resta di sei settimane, una domanda al giorno al massimo.

## 2026-12-25 — Il passaggio al plugin si propone anche su Windows

**Cosa cambia**: se usi Arturo su Windows come copia dentro `~/.claude`, all'avvio ti propone di passare al plugin, come su
Mac. Il comando proposto parte dal Python che hai davvero.

**Il principio**: un consiglio che non funziona sul tuo computer è peggio del silenzio. Prima abbiamo corretto il comando,
poi acceso l'avviso.

**A chi serve**: a chi ha installato Arturo su Windows prima del plugin.

**Da sapere**: la prova non cambia niente, e `migra indietro` rimette tutto com'era.

## 2026-12-25 — Una conferma in meno mentre dormi

**Cosa cambia**: se un comando usa `sed`, che sostituisce parole in un testo, e subito dopo un altro programma con
l'opzione `-W` o `-w`, Arturo non chiede più conferma. Prima prendeva quella lettera, per esempio la larghezza di
un'immagine, per l'ordine di scrivere su un file, e un lavoro lasciato di notte restava fermo fino al mattino
(segnalazione n. 166).

**Il principio**: una conferma ha senso solo se c'è qualcosa da decidere.

**Da sapere**: quando `sed` scrive davvero su un file, Arturo chiede come prima. Ora se ne accorge anche in un caso che gli
sfuggiva, dentro una sostituzione `$( )`.

## 2026-12-25 — Dopo "a che punto è?" puoi aggiungere subito un dettaglio

**Cosa cambia**: se chiedevi lo stato delle tue segnalazioni e subito dopo aggiungevi un dettaglio, l'aggiunta non partiva e
leggevi solo "il server risponde 429". Ora Arturo chiede al server solo le segnalazioni ancora aperte, al massimo otto, e
l'aggiunta parte. Se le richieste sono comunque troppe, ti dice di riprovare fra un minuto.

**A chi serve**: a chi ha mandato molte segnalazioni con `/segnala`.

## 2026-12-25 — Lo storico delle chat legge anche le esportazioni di oggi

**Cosa cambia**: se in `/setup` porti le chat che avevi già su ChatGPT, Claude o Gemini, Arturo legge i formati con cui
arrivano adesso. In alcuni casi trovava zero chat senza dire perché, o contava due volte la stessa. Se nella cartella non
c'è niente da leggere, ora ti dice il motivo e cosa scaricare. Anche i passi per chiedere la copia sono quelli di oggi: per
Gemini erano sbagliati.

**A chi serve**: a chi arriva ad Arturo con mesi di chat alle spalle. Scrivi "leggi il mio storico".

**Da sapere**: il link per scaricare scade, dopo 24 ore per ChatGPT e Claude e dopo 7 giorni per Google. ChatGPT può
metterci fino a sette giorni a prepararlo. La pagina sulla privacy ora lo dice. I passi vengono dalle guide ufficiali: se nel
tuo account una voce ha un altro nome, scrivilo con `/segnala`.

## 2026-12-25 — Le note che dicono una cosa non più vera

**Cosa cambia**: una volta a settimana Arturo controlla nelle sue note i fatti che cambiano: un file che non è più lì, un
comando tolto, un todo chiuso che la nota dice ancora aperto. Se il file è solo stato spostato, dice dove. Prima una nota
diventava vecchia solo per età.

**Il principio**: una nota sbagliata fa più danno di una nota che manca, perché Claude le crede.

**A chi serve**: a chi riordina le cartelle o tiene note da mesi.

**Da sapere**: il controllo non cambia le note da solo. Scelte, date e prezzi non si possono verificare così, e restano a te.

## 2026-12-25 — Arturo cerca nelle conversazioni passate

**Cosa cambia**: chiedi "cosa avevamo deciso sulla copertina?", e Claude può cercare le parole nelle conversazioni passate
di questo computer. Trova brani corti, con la data e la sessione. Puoi lanciare la ricerca anche tu: `arturo cerca
"copertina catalogo"`.

**Il principio**: la memoria tiene i fatti che servono ancora, e il resto si ritrova dove è stato detto. Non c'è un indice
da tenere aggiornato: Arturo legge i file sul momento.

**A chi serve**: a chi lavora in molte sessioni e ricorda di aver già parlato di una cosa, ma non quando.

**Da sapere**: Claude Code cancella da solo le conversazioni vecchie, di solito dopo 30 giorni. Un messaggio con una password
o un token non esce. I dettagli sono in [`docs/privacy.md`](docs/privacy.md), "La ricerca nelle sessioni passate".

## 2026-12-25 — Arturo non riparte più dopo /fine o mentre un lavoro gira

**Cosa cambia**: quando Claude chiude il turno con "il prossimo passo è mio", Arturo lo fa continuare. Ora non lo fa più
in due casi in cui sbagliava: hai appena chiuso con `/fine`, oppure un comando o un agente lavora ancora in background, e
la sessione riparte da sola quando finisce.

**Il principio**: una guardia che sbaglia spesso va corretta prima di allargarla. In due settimane di prova, su
17 interventi riletti solo due erano giusti.

**A chi serve**: a chi chiude le sessioni con `/fine` e a chi fa girare lavori lunghi.

**Da sapere**: se Claude passa a te un passo suo, per esempio "scrivi /clear", Arturo lo ferma anche in questi casi.

## 2026-12-25 — In Volta "Ti aspetta" esce solo quando la sessione aspetta te

**Cosa cambia**: due casi in cui Volta diceva "Ti aspetta" mentre Claude lavorava.

- Dopo il tuo sì a un permesso, spesso la scritta restava fino alla fine del comando. Ora torna "al lavoro" in circa un
  secondo, anche quando il permesso lo chiede un agente.
- Se Claude chiudeva il turno con un agente ancora al lavoro in background, la sessione sembrava ferma. Ora risulta al
  lavoro finché l'agente non ha finito.

**Il principio**: un avviso che sbaglia spesso smette di essere guardato.

**A chi serve**: a chi lavora con Volta. Volta è una prova di chi mantiene Arturo: per ora non è disponibile per tutti.

**Da sapere**: se rispondi dopo più di un minuto, la scritta può metterci due o tre secondi a cambiare.

## 2026-12-24 — Gli aggiornamenti arrivano anche se git non sa chi sei

**Cosa cambia**: alcune copie di Arturo in `~/.claude` erano ferme da settimane. Git vuole un nome e un'email per
salvare una modifica. Se non li avevi mai scelti e avevi cambiato qualcosa, anche solo il modello in `settings.json`, ogni
aggiornamento si fermava con "git si è fermato". Ora Arturo usa il nome che hai scelto in `/setup`, oppure il suo, e
l'aggiornamento arriva. Lo stesso vale per il salvataggio della config in `/fine`.

**Il principio**: un aggiornamento che non arriva deve dire perché. Se git si ferma per un altro motivo, ora la riga
all'avvio lo riporta.

**Da sapere**: lo mostrava la telemetria. Una copia dalla 0.2.13 in poi si sblocca da sola con questa versione. Una più
vecchia, con modifiche non salvate, ha bisogno di un `/aggiorna` scritto a mano, una volta. I tuoi commit tengono il tuo nome.

## 2026-12-24 — Anche una copia vecchia di Arturo passa al plugin

**Cosa cambia**: se hai ancora Arturo come copia dentro `~/.claude`, in una versione prima della 0.2.30, `arturo migra`
adesso arriva in fondo. Prima installava il plugin e si fermava con un errore di Python (ImportError). Dalla 0.2.24
rimetteva da solo tutto com'era. Con una versione ancora prima il passaggio restava a metà.

**A chi serve**: a chi non aggiorna da novembre. Non devi aggiornare prima: chiudi Claude Code e da un Terminale lancia
`python3 ~/.claude/bin/arturo migra`. Per tornare indietro usa il comando che la migrazione stampa alla fine. Se la
migrazione ti si era già fermata a metà, prima lancia `python3 ~/.claude/bin/arturo migra indietro`.

## 2026-12-24 — Anche le aggiunte a una segnalazione arrivano per email

**Cosa cambia**: quando aggiungi qualcosa a una segnalazione già partita (`arturo segnala seguito N`), chi mantiene Arturo
legge il testo dell'aggiunta direttamente nell'email che riceve. Prima gli arrivava solo un avviso col numero. La copia
passa quindi anche da Gmail, come per le segnalazioni. Il tuo nome, la tua email e i dati tecnici restano sul server.

**Il principio**: se ti chiedono un dettaglio e tu lo mandi, chi l'ha chiesto deve vederlo subito.

**Da sapere**: un'aggiunta parte solo dopo che hai letto il testo e hai detto sì. Se ritiri la segnalazione, chi mantiene
Arturo cancella a mano anche le email delle aggiunte. I dettagli stanno in `docs/privacy.md`, "Chi li riceve".

## 2026-12-24 — In /inizio ogni cosa da fare ha un numero solo

**Cosa cambia**: l'elenco che apre una sessione mostra un numero per riga, quello del todo, all'inizio: "#5 Mandare la
bozza". Prima ce n'erano due, la posizione e il numero vero, e si rispondeva con quello sbagliato (proposta n. 162). Lo
stesso numero vale per rispondere (**7 2**), per correggere (**7 scarta**) e nella checklist di Volta.

**Il principio**: una cosa ha un nome solo, e quel nome funziona ovunque.

## 2026-12-24 — Le note nella cartella che hai scelto, e lo stato sul progetto giusto

**Cosa cambia**: se hai detto a Claude Code di tenere le note in una cartella tua (`autoMemoryDirectory`), Arturo ora le
cerca anche lì. Prima rispondeva che non c'era nessuna nota. E `/fine` scrive a che punto è il lavoro sul progetto che sta
chiudendo: in qualche cartella finiva sotto "generale" e copriva la riga di prima (segnalazione n. 161). Quando una riga
nuova ne sostituisce un'altra, Arturo mostra quella vecchia.

**Il principio**: una riga che ne copre un'altra si vede sempre, così si può rimettere.

## 2026-12-24 — Le segnalazioni si leggono dentro l'email

**Cosa cambia**: quando mandi una segnalazione con `/segnala`, chi mantiene Arturo ne legge titolo e testo direttamente
nell'email che riceve. Prima l'email diceva solo che ne era arrivata una, e il testo restava sul server. La copia passa
quindi anche da Gmail. Il tuo nome, la tua email e i dati tecnici restano sul server.

**Il principio**: una segnalazione che si legge subito riceve prima una risposta.

**Da sapere**: se ritiri una segnalazione o cancelli i tuoi dati, il server avvisa la mattina dopo chi mantiene Arturo, che
cancella a mano anche l'email. Per vedere ogni testo prima che parta: `arturo segnalazioni manuali`. I dettagli stanno in
`docs/privacy.md`, "Chi li riceve".

## 2026-12-24 — Mentre lavora, Arturo sbatte the maionesing

**Cosa cambia**: le parole inglesi che Claude Code mostra mentre lavora, come "Razzmatazzing", diventano quelle di
Arturo: "Frulling la ramming", "Smacching the giaguaring", "Pesing". Escono a caso e non dicono cosa sta succedendo
davvero.

**Il principio**: anche l'attesa ha una voce, e qui è quella di chi ha fatto Arturo.

**Da sapere**: se avevi già scelto parole tue, restano le tue. Per cambiarle, chiedi ad Arturo di modificare
`spinnerVerbs` nelle tue impostazioni.

## 2026-12-23 — Gli aggiornamenti per email partono dopo una conferma

**Cosa cambia**: quando chiedi di ricevere gli aggiornamenti di Arturo per email, ti arriva prima un messaggio con un link.
L'iscrizione vale da quando premi il pulsante nella pagina che si apre. Se non confermi, dopo 30 giorni il tuo indirizzo
viene cancellato.

Se ti sei iscritto da più computer, `arturo contatto aggiornamenti no` toglie solo l'iscrizione del computer che stai usando.
Il link in fondo a ogni email le toglie tutte.

**Il principio**: un indirizzo lo conferma chi legge quella casella. Prima bastava conoscerlo per iscrivere o togliere un altro.

**Da sapere**: se ricevi già gli aggiornamenti non devi fare niente.

## 2026-12-23 — Arturo chiede prima che qualcosa lo spenga o parta da solo

**Cosa cambia**: è la seconda parte della revisione di sicurezza. Claude ti chiede il permesso in sei casi che prima
passavano senza domanda:

- **Spegnere Arturo.** Un comando che toglie Arturo, spegne la sua sandbox o apre Claude Code senza le sue protezioni.
- **File che partono da soli.** La configurazione di ssh, altri file del terminale, i collegamenti che un progetto avvia
  insieme a Claude Code e i tuoi script nella cartella `personale`.
- **Impostazioni di un progetto.** Quelle che cambiano quali programmi partono, dove vanno le richieste di Claude o cosa
  Claude approva da solo.
- **Password dei progetti.** I file `.env` letti in un modo indiretto, e altri file che contengono chiavi.
- **Permessi nuovi.** Quando Claude aggiunge un permesso dicendo che l'hai chiesto tu.
- **Pagine web.** Claude non le apre più sempre senza controllo: un indirizzo può portare fuori una parte dei tuoi testi. Nella
  modalità automatica decide il suo controllo, nelle altre vedrai la domanda.

Altre tre cose succedono da sole. Arturo controlla la firma anche sull'elenco da cui Claude Code prende la versione da
installare: se non è di chi lo mantiene, Claude Code non lo riceve. Aprire un progetto ricevuto da altri non fa più partire
i programmi scritti nella sua configurazione di git. E se un file che Claude legge contiene una frase scritta per dargli ordini, Claude riceve un avviso.

**Il principio**: una protezione vale se per toglierla serve il tuo sì.

**Da sapere**: non devi fare niente. Se usi spesso uno di questi file, vedrai qualche domanda in più: se è troppa, scrivi
`/segnala`.

## 2026-12-23 — Una revisione di sicurezza di tutto Arturo

**Cosa cambia**: abbiamo riletto Arturo cercando i punti in cui un file, una pagina o un progetto di qualcun altro potevano
fargli fare qualcosa che non volevi. Ecco le differenze che puoi notare:

- **Aggiornamenti.** Arturo controlla per intero l'elenco delle versioni prima di darlo a Claude Code. Se ci trova qualcosa di
  estraneo si ferma, tiene la versione che hai e te lo dice.
- **Progetti ricevuti da altri.** Un progetto scaricato non fa più partire programmi suoi quando Claude modifica un file, e i
  suoi testi arrivano a Claude segnati come materiale da leggere, mai come un tuo sì.
- **Password e chiavi.** Il controllo che ferma le password prima di `/fine` legge ogni file, anche quelli con un accento nel
  nome. `/segnala` riconosce più forme di password, di telefoni e di codici bancari. Se ne toglie una, ti mostra il testo e
  aspetta il tuo sì.
- **Conferme.** Claude chiede prima di aprire una issue o pubblicare un rilascio su GitHub, di svuotare un calendario o di
  cancellare email per sempre.

**Il principio**: ciò che arriva da fuori si legge, non si obbedisce.

**Da sapere**: non devi fare niente. Se programmi, il controllo dei tipi parte solo nei progetti di cui hai detto a Claude Code
che ti fidi: per accenderlo apri Claude Code una volta in quella cartella e accetta la domanda. Se `/inizio` dice "Pull
saltato", il progetto ha un programma suo che partirebbe da solo: scaricalo tu con `git pull`, se lo riconosci.

## 2026-12-23 — Arturo chiede anche per una cancellazione che gli sfuggiva

**Cosa cambia**: Arturo ti chiede il permesso anche quando Claude cerca i file con più condizioni insieme e poi li cancella,
per esempio "tutti i .log e tutti i .tmp di questa cartella". Prima questa forma passava senza domanda. In cambio ti chiede
meno quando non perdi niente: se Claude mostra soltanto cosa cancellerebbe, se toglie un file da git ma lo lascia sul disco,
o se cancella le cartelle di cache che i programmi ricreano da soli.

**Il principio**: una domanda serve quando puoi perdere qualcosa. Le domande inutili insegnano a dire sì senza leggere.

**Da sapere**: non devi fare niente. Se Arturo ti ha chiesto un permesso senza motivo, scrivi `/segnala`.

## 2026-12-23 — Prima di cancellare un gruppo di file, Arturo ti dice quali

**Cosa cambia**: quando Arturo ti chiede il permesso di cancellare un gruppo di file, ti dice quali file e in quale cartella,
così sai a cosa dici sì. Per esempio: "Cancella i file con nome "*.log" in /Users/anna/Documents/tesi, sottocartelle
comprese". Prima diceva solo che i percorsi non si potevano controllare.

**Il principio**: un sì vale solo se sai a cosa lo dici.

**Da sapere**: non devi fare niente. A volte il comando non dice quali file
cancella: allora la domanda te lo dice, e puoi rispondere No e chiedere a Claude di mostrarti prima l'elenco.

## 2026-12-23 — Il passo dopo dice anche quando è finito

**Cosa cambia**: quando la conversazione è piena, Claude salva e riparte da solo dal passo dopo. Ora quel passo porta con sé
anche la prova che lo chiude: "rileggere il capitolo tre, fatto quando ogni nota dell'editor ha una risposta nel testo".
Chi riprende il lavoro rifà la prova prima di dirti che è finito.

**Il principio**: chi riprende un lavoro vede dei progressi e può crederlo finito. Una prova scritta prima toglie il dubbio.

**Da sapere**: non devi fare niente. Se tieni a una condizione precisa, scrivila tu: "è finito quando…".

## 2026-12-23 — I riquadri di Arturo si leggono meglio

**Cosa cambia**: il pannello `/dafare` e il riquadro delle domande hanno righe più corte, anche in una finestra larga, e uno
spazio vuoto fra una voce e l'altra. `/dafare` segue i colori del tuo terminale, chiaro o scuro: prima aveva sempre il fondo
bianco, e in un terminale scuro i tasti da premere quasi non si vedevano. Nel pannello delle domande la frase che ti chiede
qualcosa sta da sola, in grassetto.

**Il principio**: un testo che chiede una risposta deve potersi leggere senza fatica.

**Da sapere**: non devi fare niente. Se avevi scelto i colori del pannello in `aspetto.json`, restano i tuoi. Senza un fondo
scelto da te, il pannello prende quello del terminale.

## 2026-12-22 — Aprire e chiudere una sessione costa circa la metà

**Cosa cambia**: `/inizio` e `/fine` fanno le stesse cose di prima con meno passaggi. Prima Claude lanciava una ventina di
comandi, uno dopo l'altro, e a ogni comando rileggeva tutta la conversazione. Ora `/inizio` ne lancia uno e `/fine` due. In
una prova di due giornate di lavoro l'apertura costa circa la metà e la chiusura circa il 40% in meno, con gli stessi
risultati.

**Il principio**: ciò che non chiede un giudizio lo fa uno script. Claude decide che cosa salvare, che cosa ricordare e che
cosa resta da fare.

**Da sapere**: non devi cambiare niente. Le istruzioni per i casi rari (un'altra sessione aperta, una cartella che non è
ancora un progetto) arrivano a Claude solo quando capitano. L'avviso sulle sessioni aperte vede quelle di questo computer. Se in
una cartella nuova avevi detto "ricordami di…", `/fine` ora vede anche quei todo e può metterli sotto il
progetto. Le decisioni che Claude Code ha già annotato da solo sul progetto non vengono più riscritte nella scheda,
salvo quando lavori allo stesso progetto da due computer: quelle note restano sul computer dove nascono, la scheda ti
segue.

## 2026-12-22 — Un riquadro per le domande rimaste senza risposta

**Cosa cambia**: se non hai risposto a una domanda di Arturo, un riquadro sopra la riga dove scrivi te lo ricorda. Ha tre
scelte: rispondi, più tardi (torna dopo 7 giorni) e non mostrarlo più (sparisce per sempre). Le domande sono al massimo
quattro, ognuna col suo sì: i dati d'uso, il contatto per le segnalazioni, gli aggiornamenti per email e una nuova, "chi
sei". Con un sì a "chi sei" il tuo nome e la tua email restano collegati a questa installazione, così chi mantiene Arturo
può scriverti se Arturo smette di aggiornarsi o si rompe.

**Il principio**: il silenzio non è un sì. Se rimandi il riquadro o lo togli, nessun dato in più parte.

**Da sapere**: con un sì a "chi sei" chi mantiene Arturo vede che i dati d'uso di questa installazione sono tuoi. Lo togli
quando vuoi: chiedi a Claude "togli il mio nome da Arturo", oppure `arturo persona no`. Il riquadro si apre anche con
`/domande`. Il dettaglio sta in `docs/privacy.md`, "Il riquadro con le domande".

## 2026-12-22 — Arturo riparte senza parole da programmatore

**Cosa cambia**: quando riapri un lavoro con `/inizio`, Arturo non parla più di branch, commit e handoff. Dice cosa hai
salvato, quando hai chiuso l'ultima volta e cosa manca. Le parole tecniche restano nei progetti di codice. E se non hai
ancora costruito la tua voce, `/voce` te lo propone una volta per sessione, non a ogni testo.

**Il principio**: chi scrive, cura una mostra o organizza un festival deve capire la ripartenza alla prima lettura.

**Da sapere**: non devi fare niente.

## 2026-12-22 — /setup chiede un sì solo per i programmi che mancano

**Cosa cambia**: se al computer mancano dei programmi, `/setup` li elenca tutti in un messaggio, con a cosa serve ognuno, e
un sì vale per tutto l'elenco. Prima di chiederti la cartella dei lavori ti spiega a cosa serve. Sul Mac ti avvisa della
finestra che chiede l'accesso a Documenti, e alla fine ti dice quando chiudere e riaprire Claude Code.

**Il principio**: chi comincia deve capire a cosa dice sì, e dirlo una volta sola.

**Da sapere**: se hai già fatto `/setup`, per te non cambia niente.

## 2026-12-22 — La privacy dice da dove partono gli aggiornamenti per email

**Cosa cambia**: se hai detto sì agli aggiornamenti per email, il tuo indirizzo passa da Ghost, sul server di chi mantiene
Arturo, e da Mailgun, che consegna le email dalla sua regione europea. Prima la privacy parlava di una casella Gmail.
La pagina dice anche cosa registrano, quanto resta e come ti togli.

**Da sapere**: aperture e clic non si contano. Il dettaglio sta in `docs/privacy.md`, "Come partono gli aggiornamenti per
email".

## 2026-12-22 — I dati d'uso partono solo con un sì scritto, e se ne aggiungono due

**Cosa cambia**: Arturo può mandare a chi lo mantiene due dati in più: in quali giorni scrivi a Claude (da un terminale, da
Volta o da altro) e che computer usi, cioè il sistema e il tipo di chip. Partono solo dopo un tuo sì. Se avevi già detto sì
ai dati d'uso, la domanda arriva una volta, e con un no restano quelli di prima. Se avevi fatto `/setup` prima del 19/11/2026
e un tuo sì scritto non c'è, da questa versione non parte più niente finché non rispondi: la domanda arriva al massimo due
volte, a distanza di almeno 7 giorni.

**Il principio**: il silenzio non è un sì. Prima Arturo ricavava la risposta da altri segni, per esempio dal fatto che
`/setup` era finito.

**Da sapere**: mai quello che scrivi, i tuoi file o il nome del computer. L'elenco completo sta in `docs/privacy.md`. Per
spegnere tutto chiedi a Claude "spegni la telemetria di Arturo".

## 2026-12-21 — Un messaggio di chi mantiene Arturo si riconosce dalla firma

**Cosa cambia**: un'email si può falsificare, e Arturo fa bene a non seguirne le istruzioni. Però così non si fidava
neanche di un'email vera, per esempio quella col rimedio a un falso allarme (segnalazione n. 160). Ora chi mantiene Arturo
pubblica un avviso firmato con la stessa chiave dei rilasci, e l'email ne cita il numero. `arturo avvisi N` controlla
la firma con la chiave che hai già e ti mostra il testo vero. Quando scatta un allarme, Arturo cerca da solo se un
avviso firmato lo riguarda.

**Il principio**: la fiducia va alla firma, non al mittente.

**Da sapere**: un avviso non spegne un allarme e non lancia niente da solo. Può proporre solo pochi comandi di
aggiornamento, che partono dopo il tuo sì.

## 2026-12-21 — Due installazioni di Arturo non fanno più scattare l'allarme di compromissione

**Cosa cambia**: Arturo può risultare installato due volte, una per te e una per una cartella (di solito la tua cartella
home). In quel caso l'aggiornamento portava avanti una copia e controllava l'altra, e l'avvio diceva "possibile
compromissione" su un rilascio buono. Adesso Arturo aggiorna la copia che poi controlla, e porta allo stesso rilascio
anche l'altra (segnalazione n. 160).

**Il principio**: un allarme di sicurezza deve guardare la cosa che è appena cambiata. Un allarme falso insegna a
ignorare quello vero.

**Da sapere**: se vedi l'avviso con "Claude Code ha installato 328ad08ad983, non lo sha verificato 9751c9b0a76a", chiudi
Claude Code, lancia in un terminale `claude plugin update arturo@arturo --scope user`, poi riapri e scrivi `/aggiorna`.

## 2026-12-20 — Il logo di Arturo resta solo nelle sessioni nuove

**Cosa cambia**: quando riprendi una sessione, o quando una sessione in background si riaccende, il blocco col logo e i
link di Arturo non compare più. Nelle sessioni nuove resta. Versione e aggiornamenti li dice sempre `/versione`.

**A chi serve**: a chi riprende spesso le stesse sessioni, per esempio dentro Volta.

## 2026-12-19 — La cartella dei progetti si può dividere in aree

**Cosa cambia**:
- Finora Arturo cercava i progetti solo uno accanto all'altro, dentro la cartella dei progetti. Ora li trova anche
  dentro delle aree, per esempio `lavoro/clienti` e `personale`.
- Le aree le scrivi in un elenco, `data/progetti/cartelle.json` nella tua cartella `~/.claude`: quali aree ci sono e
  in quale area sta ogni cartella. La forma è scritta in `hooks/radici.py`.
- Un progetto vale sia al posto nuovo sia al posto vecchio: puoi spostare le cartelle un po' alla volta.
- `/inizio`, `arturo progetti`, `/diagnosi`, `/inizio --tutti`, il titolo della scheda del terminale e la guardia sulle
  cancellazioni leggono tutti lo stesso elenco. Un'area non passa per un progetto, e `rm -rf` su un'area chiede
  conferma come sulla cartella dei progetti.
- Senza l'elenco non cambia niente: i progetti restano a un livello.

**Il principio**: dove sta un progetto lo dice un elenco solo, e tutti gli strumenti leggono quello.

**A chi serve**: a chi ha tante cartelle di progetto e le vuole raggruppare. `/setup` non propone ancora le aree:
per ora l'elenco si scrive a mano, o lo scrive Claude se glielo chiedi.

## 2026-12-19 — Due workflow pronti per rivedere e correggere a più agenti

**Cosa cambia**:
- Quando chiedi una revisione a più agenti, Claude ha un workflow già pronto, `arturo:revisione-aree`. Tu o Claude
  scegliete le aree. Ogni area ha un revisore, poi uno scettico prova a smentire ogni rilievo, e un critico cerca cosa
  manca. Lavora in sola lettura.
- `arturo:correzione-rilievi` prende quei rilievi e li corregge: un agente per gruppo di file, ognuno in una copia
  separata del repository. Ogni rilievo esce con un esito: fatto, saltato o bloccato. Se lo chiedi apre le PR, e non le
  unisce mai.
- Prima Claude riscriveva lo script a ogni lavoro: in un mese undici volte la revisione e cinque la correzione, ogni
  volta con regole un po' diverse. Ora i divieti per gli agenti, la forma dei rilievi e le istruzioni dello scettico
  stanno in un file solo, e un banco controlla che i workflow li usino uguali.
- La revisione completa della config di `/system-audit` usa lo stesso workflow. Lo script che la prepara scrive anche
  gli argomenti già pronti, con le otto aree: Claude non copia più uno script suo prima del lancio.
- I parametri stanno in `shared/workflow/LEGGIMI.md`. Lì accanto c'è anche lo scheletro da cui parte un workflow nuovo.

**Il principio**: un lavoro che torna uguale diventa uno strumento, e le regole si scrivono una volta.

**A chi serve**: a chi fa rivedere a più agenti codice, configurazione o documenti. I due workflow partono solo quando
chiedi tu un lavoro a più agenti, e compaiono nelle sessioni aperte dopo l'aggiornamento.

## 2026-12-18 — La procedura guidata si scrive in una cartella permessa

**Cosa cambia**: quando un passo lo puoi fare solo tu su un sito, Arturo prepara una procedura guidata da lanciare nel
Terminale. La scriveva in una cartella che Claude Code ora protegge, e la scrittura veniva rifiutata. Ora la scrive in
`~/.claude/data/procedure/` (segnalazione n. 157).

**A chi serve**: a chi collega Google o un altro servizio che chiede una chiave.

## 2026-12-18 — Dopo un aggiornamento la sessione si riavvia da sola

**Cosa cambia**:
- Prima, se Arturo si aggiornava mentre lavoravi, a fine passo ti chiedeva di chiudere Claude Code, riaprirlo e
  riscrivere `/inizio`. Ora una sessione in background, anche dentro Volta, salva, si riavvia con la versione nuova e
  riparte dal passo dopo.
- Se stai scrivendo, il riavvio si ferma e il tuo testo resta nella casella.
- In un terminale normale e su Windows resta la richiesta di chiudere e riaprire.

**Il principio**: un passo tecnico lo fa Arturo, non tu.

**A chi serve**: a chi tiene sessioni lunghe aperte, soprattutto con Volta.

## 2026-12-17 — Se una regola non basta, Arturo se ne accorge

**Cosa cambia**:
- Quando accetti una regola e poi devi correggere Claude di nuovo sulla stessa cosa, `/fine` te lo dice. Ti mostra la
  regola e la correzione venuta dopo, e propone un testo più chiaro oppure una guardia.
- Una guardia è un controllo su una regola tua: "le date in forma 4/11", "mai toccare la cartella originali". Guarda i
  comandi, i file che Claude scrive o le sue risposte. All'inizio avvisa soltanto: blocca solo se lo chiedi tu.
- Puoi chiederne una quando vuoi, a parole tue. `arturo guardia` le elenca e dice quante volte sono scattate.

**Il principio**: una regola scritta è un consiglio. Se torna l'errore, serve un controllo o una regola migliore.

**A chi serve**: a chi ripete a Claude la stessa correzione.

## 2026-12-16 — La grafica diventa un'aggiunta: la tieni solo se ti serve

**Cosa cambia**:
- Le due skill per diagrammi e figure, `diagram-design` e `anatomy`, stanno ora in un plugin a parte, `arturo-grafica`.
  Arturo da solo pesa circa 8 MB in meno.
- Se usi già Arturo non perdi niente: il plugin si installa da solo al primo avvio dopo l'aggiornamento, con la firma
  verificata, e le due skill tornano alla riapertura di Claude Code. Con gli aggiornamenti a mano Arturo te lo chiede.
- Chi installa adesso lo sceglie nel secondo tempo di `/setup`. Per accenderlo o toglierlo basta chiederlo ad Arturo, o
  scrivere `arturo aggiunte accendi grafica` e `spegni grafica`.
- Se le chiami col nome intero, ora è `arturo-grafica:diagram-design` e `arturo-grafica:anatomy`.

**Il principio**: uno strumento che non usi non deve occupare spazio né attenzione.

**A chi serve**: a chi scrive e organizza senza disegnare, e a chi ha una connessione lenta.

## 2026-12-16 — Le aggiunte: i permessi in più li scegli tu

**Cosa cambia**:
- I permessi che servono solo a chi scrive codice, o a chi ha un server suo, stanno ora in due gruppi: `sviluppo` e
  `server`. `arturo aggiunte` dice a chi servono e cosa cambia. Per accenderli o spegnerli basta chiederlo ad Arturo.
- Chi installa Arturo adesso parte senza questi permessi, e li sceglie nel secondo tempo di `/setup`.
- Se usi già Arturo restano tutti accesi: li spegni solo tu. Le protezioni non cambiano in nessun caso.

**Il principio**: un permesso che non ti serve è solo una porta aperta in più.

**A chi serve**: a chi usa Arturo per scrivere e organizzare, e non ha siti o server da gestire.

## 2026-12-16 — /setup in due tempi: prima un lavoro vero, poi le domande

**Cosa cambia**:
- Chi installa Arturo risponde al massimo a quattro messaggi, poi lavora subito su un suo documento: un riassunto, un
  controllo o una bozza.
- Il resto (conoscerti, le regole su come aiutarti, le aggiunte) è un secondo tempo. Arturo lo propone dopo il primo
  lavoro, al più un'altra volta all'avvio, e un no vale per sempre. Si apre quando vuoi con `/setup secondo tempo`.
- Se hai già finito `/setup` non cambia niente.

**Il principio**: si capisce a cosa serve uno strumento usandolo, non configurandolo.

**A chi serve**: a chi installa Arturo adesso, o lo consiglia a qualcuno.

## 2026-12-16 — Con la sandbox accesa, /aggiorna funziona e /fine non si ferma

**Cosa cambia**:
- Su Mac, con la sandbox dei comandi accesa, `/aggiorna` restava chiuso dentro e non raggiungeva GitHub. Ora `/setup`
  scrive una regola che lascia uscire solo il comando che controlla e installa la versione firmata. Se hai già fatto
  `/setup`, rilancialo una volta.
- `/fine` salva una nota in memoria senza far comparire la richiesta di permesso.

**Il principio**: una protezione che ferma gli aggiornamenti tiene il computer indietro. L'apertura è una sola e stretta.

**A chi serve**: a chi usa Arturo su Mac, Linux o WSL2 con la sandbox accesa.

## 2026-12-16 — Cambiare sessione costa meno

**Cosa cambia**:
- Quando la conversazione è quasi piena, Arturo salva e riparte da solo. Quel salvataggio ora legge un testo unico e
  corto: 12 mila caratteri invece di 32 mila.
- La sessione nuova riceve per intero solo le cose da fare che servono al passo da riprendere. Delle altre vede i
  primi titoli, quante sono e come leggerle.
- Il tuo `/fine` e il tuo `/inizio` fanno le stesse cose di prima e mostrano tutto.

**Il principio**: lo spazio della conversazione serve al lavoro, non alle istruzioni per cambiare sessione.

**A chi serve**: a chi lavora a lungo e ha tante cose da fare aperte.

## 2026-12-16 — Arturo legge solo il pezzo di file che gli serve

**Cosa cambia**:
- Prima di leggere un file Arturo cerca il punto che gli serve, poi apre solo quelle righe.
- La conversazione si riempie più piano, quindi Arturo deve chiudere e ripartire meno spesso.

**Il principio**: una regola entra se una prova dice che serve. Su tre difetti veri, corretti sei volte con la regola
e sei senza, il testo letto è sceso del 30% e il costo dell'11%. Le correzioni erano giuste in tutte e 36 le prove. Un
limite automatico alle uscite dei comandi, provato insieme, le faceva rileggere a pezzi: non c'è.

**A chi serve**: a chi lavora in sessioni lunghe, soprattutto sul codice.

## 2026-12-16 — Sette punti dove Arturo perdeva un lavoro o diceva una cosa non vera

**Cosa cambia**:
- Se il computer si spegne di colpo, la volta dopo che apri Claude Arturo salva da solo le sessioni rimaste a metà,
  con l'ora in cui si sono fermate. Prima il salvataggio partiva solo chiudendo la sessione.
- `/inizio casa-verde controlla il preventivo`, chiuso senza altri messaggi, ora lascia il suo riepilogo.
- Una nota lasciata sulla finestra di Volta da un altro computer non chiude più la cosa da fare sbagliata. Se la sua
  non è su questo computer, Arturo lo dice e non tocca niente.
- Se l'aggiornamento del plugin si interrompe, Arturo guarda cosa è rimasto installato prima di parlare, e se la
  versione nuova è arrivata a metà rimette quella di prima. Prima diceva "Non ho toccato niente" senza controllare.
- Una nota della memoria tolta e poi rimessa a posto a mano si può togliere di nuovo.
- La pagina dei progetti non mostra più come prossimo passo una cosa che ne aspetta un'altra: scrive "Tutto in attesa".
- `arturo lascia` non dice più "FATTO" se i file di Claude Code che elencano i plugin sono rovinati: prova lo stesso a
  togliere Arturo e dice quale file correggere.

**Il principio**: prima di dire com'è andata, si guarda.

**A chi serve**: a tutti. Il salvataggio dopo uno spegnimento parte da solo e non chiede niente.

## 2026-12-15 — L'inventario di fine sessione dice dove sta davvero una cartella spostata

**Cosa cambia**:
- Se Claude sposta o copia una cartella verso un nome nuovo, `/fine` ora la elenca al posto giusto. Prima cercava
  `destinazione/sotto/sotto` e la segnava "non esiste più" (segnalazione n. 151).
- Se la cartella di arrivo c'era già, l'inventario continua a cercare la copia dentro.

**Il principio**: un file dato per sparito quando è al suo posto ti fa cercare un problema che non c'è.

**A chi serve**: a chi fa riordinare cartelle a Claude e poi chiude con `/fine`.

## 2026-12-15 — Un progetto col punto nel nome ritrova handoff e todo

**Cosa cambia**:
- Se un progetto si chiama come `abc-12.34`, `/inizio` ora trova i suoi handoff e i suoi todo. Prima cercava
  `abc-12-34` e diceva che non c'era niente (segnalazione n. 152).
- `/fine` scrive nella cartella di handoff che il progetto ha già. Prima poteva aprirne una seconda, separata dalla
  vecchia. Se è già successo, `/inizio` legge tutte e due.
- `arturo todo --progetto` accetta il nome col punto o col trattino, e i todo scritti prima restano al loro posto.

**Il principio**: il nome di un progetto ha una regola sola, la stessa quando Arturo legge e quando scrive.

**A chi serve**: a chi mette nei nomi dei progetti un punto, uno spazio o un trattino basso.

## 2026-12-15 — Humanizer corregge meno e protegge di più quello che hai scritto

**Cosa cambia**:
- La skill che toglie ai testi il tono da IA segue la versione 5.0.0 del progetto da cui nasce, che è stato
  riscritto. Ora parte da chi legge il testo e da che cosa vuoi ottenere.
- Citazioni, numeri, scadenze e conclusioni hanno una regola loro, che vince su tutte le altre. Se scrivi una
  cosa con forza, resta con la stessa forza.
- Una frase "da IA" può essere una tua scelta. Quasi ogni schema del catalogo ora dice anche quando lasciarla.
- Messaggi, commenti e sfoghi restano come li hai scritti, con le minuscole e le frasi spezzate.
- Se incolli un testo ricevi solo il testo finito. Prima c'era sempre anche l'elenco delle modifiche.

**Cosa puoi fare**: per vedere le modifiche scrivi "fammi vedere cosa hai cambiato". Per un parere senza
modifiche scrivi "dimmi solo cosa cambieresti".

**Cosa resta uguale**: Arturo non aggiunge fatti che non vengono da te o dal tuo testo, e la tua voce vince sugli
schemi. L'originale permette di aggiungere un fatto che il modello crede vero: qui no.

**Il principio dietro**: correggere un testo vuol dire anche riconoscere che cosa va lasciato stare.

## 2026-12-15 — Arturo controlla se una cosa è già fatta prima di chiedertela

**Cosa cambia**:
- `/inizio` cerca la prova che un todo sia già fatto: un commit, il file che il todo nomina, l'email che hai spedito.
  Con una prova certa lo chiude e te lo dice. Con un indizio lo lascia in elenco, con scritto "Forse già fatto" e
  il motivo (segnalazione n. 126).
- `/monitor` fa lo stesso con la posta. Una cosa forse già fatta non diventa mai un todo da sola: decidi tu.
- Una bozza non conta più come risposta inviata. Prima, se avevi una risposta in bozza, `/monitor` poteva togliere
  quell'email dalle cose da fare.

**Cosa puoi fare**: se vedi "Forse già fatto" ed è vero, in `/inizio` scrivi il numero e "fatto", per esempio "5 fatto". In
`/monitor` scrivi "scarta" e il numero.

**Il principio dietro**: un elenco che ti ripropone cose già fatte smette di essere letto.

---

## 2026-12-15 — Gli script si provano due volte, e tre correzioni piccole

**Cosa cambia**:
- Uno script che userai più volte, Arturo lo prova due volte di fila su dati di prova. Così vede se il secondo giro crea
  righe, file o messaggi doppi. Un invio vero non lo ripete mai per prova.
- Arturo spiega un nome tecnico quando lo usa, senza dare per scontato che lo ricordi.
- `/system-audit` non segnala più `/chrome` come un comando che non esiste.
- Se `/inizio` non riesce ad aprire una copia separata del progetto, sa qual è la causa e non ripete lo stesso tentativo.

**Cosa puoi fare**: niente.

**Il principio dietro**: uno script che funziona la prima volta può ancora sbagliare la seconda.

---

## 2026-12-15 — Arturo salva la sessione prima che Claude Code la riassuma

**Cosa cambia**:
- Quando la conversazione è quasi piena, Arturo salva il lavoro e riparte pulito. Claude Code ha un meccanismo suo, la
  compattazione, che riassume la conversazione da solo. I due momenti erano troppo vicini, e spesso il riassunto
  arrivava prima del salvataggio.
- Ora Arturo parte almeno 45mila token prima della compattazione, anche se hai scelto una soglia più alta.
- Dopo una compattazione l'avviso torna subito. Prima aspettava altri 15 comandi.

**Cosa puoi fare**: niente. `arturo rotazione` ti dice la tua soglia. Le sessioni ripartiranno un po' più spesso.

**Il principio dietro**: un salvataggio scritto dalla conversazione intera vale più di uno scritto da un riassunto.

---

## 2026-12-14 — Gli aggiornamenti di Arturo anche per email, se li vuoi

**Cosa cambia**:
- Alla prima sessione dopo l'aggiornamento Arturo ti chiede, una volta sola, se vuoi ricevere per email gli aggiornamenti
  di Arturo. Se dici di no, o non rispondi, non cambia niente.
- È una domanda diversa da quella sul contatto per le segnalazioni. Te la fa anche se a quella avevi già risposto, e chi
  aveva dato l'email per le segnalazioni non viene iscritto senza un sì.
- Il tuo indirizzo sta in un elenco separato dai dati d'uso, senza l'id della tua installazione. Ci resta finché ti togli.
- `arturo lascia` ti dice se sei ancora iscritto, e con `--dati-server` ti toglie.

**Cosa puoi fare**: `arturo contatto aggiornamenti` ti dice se li ricevi. `arturo contatto aggiornamenti si` ti iscrive,
`arturo contatto aggiornamenti no` ti toglie anche dal server. Puoi chiederlo a Claude con parole tue.

**Il principio dietro**: un'email data per una cosa vale per quella cosa. Per un uso nuovo serve un sì nuovo.

---

## 2026-12-14 — Una segnalazione arriva una volta sola, e quella ritirata resta ritirata

**Cosa cambia**:
- Se la rete cade mentre una segnalazione parte, Arturo la rimanda più tardi. Prima chi lo mantiene poteva riceverla due
  volte. Ora ogni segnalazione porta un numero casuale, e il server riconosce la seconda copia.
- Una segnalazione che ritiri non torna più indietro, nemmeno se nello stesso momento arriva una tua aggiunta. Dal server
  spariscono anche la versione di Arturo, il sistema e il punto da cui era partita.
- I dati scaduti si cancellano ogni mattina. Prima succedeva solo il lunedì.
- Quando lanci `arturo telemetria dimentica`, chi mantiene Arturo riceve per email, entro la mattina dopo, i numeri delle
  segnalazioni di cui cancellare le copie. Prima l'avviso poteva non arrivare.

**Cosa puoi fare**: niente, vale da solo. `arturo segnala stato` ti dice a che punto sono le tue segnalazioni, e
`docs/privacy.md` racconta cosa resta sul server dopo un ritiro.

**Il principio dietro**: chi chiede di cancellare un dato non dovrebbe dover controllare che sia successo davvero.

---

## 2026-12-14 — I testi che mandi fuori partono dai tuoi testi

**Cosa cambia**:
- Prima di scrivere un'email, una lettera o una proposta, Arturo rilegge due o tre testi tuoi scritti in una situazione
  simile: la stessa lingua, lo stesso rapporto con chi legge, lo stesso scopo. Ne prende il modo di scrivere, mai i fatti.
- Se manca un'informazione che cambia il testo, ti fa una domanda sola prima di scrivere.
- Quando rilegge una bozza corregge solo i punti che hanno un problema, e ti dice quali. Un testo che va già bene resta
  com'è.
- Una correzione tua vale per la situazione in cui l'hai fatta. Se scrivi in modo diretto a un collega, l'email a un ente
  resta cortese.

**Cosa puoi fare**: se non hai ancora dato ad Arturo la tua voce, lancia `/voce` e porta due o tre testi scritti da te. Se
ce l'hai già, aggiungi sopra ogni testo a chi andava e a che cosa serviva.

**Il principio dietro**: un testo vero mostra cose che una lista di regole non riesce a dire, per esempio come apri un
discorso difficile. Lo indica anche uno studio sulla scrittura personalizzata (https://arxiv.org/abs/2611.27211): scrivere
dalla sola descrizione dello stile, senza i testi della persona, è andato peggio in tutti i confronti.

---

## 2026-12-14 — Se Arturo aspetta solo te, la sessione resta aperta

**Cosa cambia**:
- Quando il contesto è pieno, Arturo salva e riparte da solo in una sessione pulita. Se però resta solo una domanda per
  te, adesso ti aspetta dov'è, e riparte dopo la tua risposta. Prima apriva una sessione nuova solo per rifartela.
- Una domanda fatta mentre avevi del testo nella casella non si perde più.
- Se cominci a scrivere subito dopo la fine di un turno, Arturo aspetta prima di pulire la sessione.
- Il registro della rotazione, che resta sul tuo computer, non contiene più il testo che non hai ancora mandato.
- Creare un progetto in una cartella che esiste già non riscrive il suo `.gitignore`.

**Il principio dietro**: una sessione nuova serve a lavorare. Per aspettare una risposta basta quella aperta.

---

## 2026-12-13 — Arturo ti parla con frasi complete

**Cosa cambia**:
- Quando chiudi con `/fine`, Arturo ti dice in poche frasi cosa ha salvato, cosa resta da fare e a chi tocca, e come
  riprendere. Prima stampava un riquadro di cinque righe, con parole come "gate verde" e "retention".
- Se qualcosa non è andato a buon fine te lo dice sempre, e ti spiega cosa comporta.
- Anche gli aggiornamenti durante un lavoro lungo, la ripresa automatica e gli avvisi sul contesto sono in frasi
  complete. Prima: "CV a posto. Cerco sul portale." Adesso: "Ho corretto le date nel CV. Ora cerco l'annuncio sul
  portale."
- Arturo parla di sé al maschile. Se preferisci altro, diglielo.

**Da sapere**: le risposte restano brevi. I dettagli tecnici della chiusura stanno nel riepilogo della sessione, e se li
vuoi in chat basta chiederli.

**Il principio dietro**: si accorcia togliendo ciò che non serve, non le parole che tengono insieme una frase.

---

## 2026-12-13 — Più finestre insieme, e aggiornamenti che puoi guardare prima

**Cosa cambia**:
- Due finestre di Claude aperte insieme non si coprono più il lavoro: todo, ripartenze, note da togliere e giri di
  `/monitor` restano ognuno al suo posto. Se un todo non si salva davvero, Arturo te lo dice.
- Con `arturo aggiornamenti manuali`, `/aggiorna` ti mostra i titoli delle novità e installa solo dopo il tuo sì. Senza
  quella scelta, scrivere `/aggiorna` vale già come sì.
- Se un aggiornamento si interrompe a metà, torna intera la versione di prima.
- Prima di scrivere i permessi, `/setup` li elenca tutti e spiega a parole cosa Arturo farà senza chiedere.
- Le domande di conferma dicono cosa succede se rispondi sì, e cosa scegliere se hai un dubbio.
- Se tieni due configurazioni di Claude Code sullo stesso computer, Arturo ti dice quale sta usando e non chiude i
  comandi rimasti accesi dell'altra.

**Da sapere**: dopo un aggiornamento chiudi e riapri Claude Code. `/clear` non basta.

**Il principio dietro**: un sì vale solo se sai a cosa lo stai dicendo.

---

## 2026-12-13 — Meno cose tue nelle segnalazioni e nei salvataggi

**Cosa cambia**:
- Una segnalazione con un messaggio d'errore intero non parte più da sola: Arturo te la mostra e aspetta il tuo sì.
- Dal testo escono anche i nomi delle cartelle ("Clienti/Studio Rossi"), le password scritte come `DB_PASSWORD=` e i
  documenti col nome tutto maiuscolo. Prima restavano.
- Se chiudi la finestra durante `/setup`, il ritratto che Arturo ti ha proposto non finisce nel salvataggio automatico.
- Un file scaricato mentre lavoravi, che Arturo non ha toccato, non compare più fra i materiali della sessione.

**Da sapere**: se una cartella serve a capire il guasto, puoi lasciarla nel testo quando Arturo ti mostra l'anteprima.

**Il principio dietro**: a chi ripara serve il guasto, non il nome dei tuoi clienti.

---

## 2026-12-13 — Altri modi di perdere un file, ora con una domanda

**Cosa cambia**: Arturo ti chiede conferma in altri casi che prima passavano in silenzio.
- Copiare una cartella dentro un'altra che ha già file con lo stesso nome ma un contenuto diverso.
- Ordinare o accorciare un file scrivendo nello stesso file (`sort rubrica.csv > rubrica.csv`): il file resta vuoto.
- Riportare un documento com'era con git quando ha modifiche non salvate, in qualunque modo sia scritto il comando.
- Cancellare più di tre file con un piccolo programma Python.
- Salvare in git da una sottocartella quando la password sta in un file della cartella principale, o pubblicare un'etichetta
  (tag) che si porta dietro un vecchio salvataggio con una password.

Non chiede più per una password che sta in un file fuori dal salvataggio che stai facendo.

**Da sapere**: la domanda non arriva se il file è uguale all'ultimo salvataggio in git, se è temporaneo o se è nato in questa
sessione.

**Il principio dietro**: una domanda serve quando quello che perdi non torna. Negli altri casi è solo rumore.

---

## 2026-12-13 — Arturo si toglie con un comando, e lascia le tue scelte

**Cosa cambia**:
- `arturo lascia` toglie Arturo dal computer: permessi, regole di blocco, barra, stile, sandbox e plugin. Le impostazioni
  che avevi prima tornano, quelle che hai cambiato dopo restano. Con `--prova` vedi prima cosa farebbe.
- Con `--dati-server` ritira anche le segnalazioni mandate da quel computer e cancella gli eventi d'uso.
- `arturo impostazioni togli` ora funziona anche per chi è passato al plugin con `arturo migra`. Prima, dopo il primo
  aggiornamento, rispondeva "niente da togliere" e lasciava i permessi larghi.
- Se il disco si riempie o il computer si spegne mentre Arturo scrive le impostazioni, la volta dopo riparte da lì.

**Da sapere**: va lanciato con Claude Code chiuso. I tuoi todo, la memoria e i riepiloghi restano in `~/.claude`.

**Il principio dietro**: uno strumento di cui ti fidi deve anche lasciarti andare senza rovinarti niente.

---

## 2026-12-13 — Ogni lavoro torna nel suo progetto

**Cosa cambia**:
- Se lavori in `libro/bozze` e in `rivista/bozze`, Arturo non confonde più le due cartelle: la ripartenza e i todo del libro
  restano del libro. Vale anche senza git.
- `/inizio casa verde controlla il preventivo` apre `casa-verde`, e se chiudi senza `/fine` il lavoro si salva lì. Prima
  poteva finire in un progetto di nome `casa`.
- Un progetto appena creato si apre col nome che gli hai dato, per esempio `/inizio La casa sul lago`.
- Un progetto che ha solo un todo riceve anche il salvataggio automatico. Prima il lavoro finiva fra i "senza progetto".

**Da sapere**: se una ripartenza vecchia era finita sotto il nome della sottocartella, la ritrovi con `/inizio bozze`.

**Il principio dietro**: "ieri hai lasciato qui, oggi riparti da qui" funziona solo se "qui" è sempre lo stesso posto.

---

## 2026-12-13 — La libreria visiva

**Cosa cambia**:
- Arturo ha un elenco solo per tutto ciò che si guarda: pagine, diagrammi, figure, grafici, icone e immagini. Per ogni
  lavoro dice da dove partire, con quale strumento e in che ordine. Sta in `shared/libreria-visiva.md`.
- Ogni voce ha uno stato (dentro Arturo, consigliata, repertorio, spunto, da provare) e, se è uno strumento, la licenza.
- Entra svgdiagram, con oltre mille template di diagrammi. Arturo lo usa per cercare una forma; i tuoi dati riservati
  non ci vanno, perché il testo del diagramma passa dai server del sito.
- Puoi avere la tua parte in `~/.claude/personale/libreria-visiva.md`: Arturo la legge dopo la sua, e vince la tua.

**Il principio dietro**: uno strumento nuovo serve se sai quando usarlo, quando no e cosa vede dei tuoi dati.

**Da sapere**: Arturo non installa niente di nuovo da solo. Svgdiagram è "da provare": nessun lavoro vero l'ha ancora usato.

---

## 2026-12-13 — Una scelta cambiata vale anche per ciò che è in attesa

**Cosa cambia**:
- Una segnalazione automatica ferma per la rete non parte più se nel frattempo hai spento la telemetria o hai scelto le
  segnalazioni a mano. Se hai tolto il contatto, parte senza nome ed email, e spariscono anche dalla copia in attesa.
- Se il file con le scelte della memoria si rovina, la memoria resta spenta e Arturo te lo dice. Prima si riaccendeva.
- Una scheda di progetto molto lunga non perde più la fine quando Arturo aggiunge una decisione, e due note con lo stesso
  nome non si coprono.
- Una sessione che chiami "prova-di-stampa" si chiude come le altre, con il suo riassunto.
- Se hai rimandato `/setup`, un aggiornamento non aggiunge permessi al posto tuo.
- Se una guardia manca o si rompe, Arturo chiede invece di lasciar passare il comando.

**Il principio dietro**: nel dubbio Arturo si ferma e chiede. Una scelta tua vale dal momento in cui la fai.

---

## 2026-12-12 — La versione di Claude Code che serve davvero

**Cosa cambia**:
- `/setup` e `/diagnosi` ora chiedono Claude Code 2.1.314 o successivo. Prima dicevano 2.1.287, ma con una versione così
  il pannello `/dafare` e la copertura delle password nell'uscita dei comandi potevano mancare.
- Se la tua è più vecchia, `/setup` ti dice cosa manca e come aggiornare: `claude update`, poi riapri Claude Code.
- Il controllo degli account Google (`gws`) gira una volta sola, non due. L'avviso sotto il prompt va via appena rifai il
  login.

**Il principio dietro**: un requisito scritto va provato. Ora ogni modifica prova il pannello
sulla versione minima e sull'ultima uscita.

---

## 2026-12-12 — Arturo si accorge quando ripeti la stessa correzione

**Cosa cambia**:
- Se correggi la stessa cosa in almeno 3 sessioni, anche con parole diverse, `/fine` ti propone la regola. Vedi le tue
  correzioni con le date, e rispondi **regola sì** o **regola no**. Prima Arturo confrontava le parole, e non se ne
  accorgeva quasi mai.
- La regola va nel tuo `CLAUDE.md`, oppure nella tua skill se le correzioni sono nate lì. Al massimo una proposta per
  sessione e due a settimana. Una regola già proposta non torna.
- Le proposte di `/inizio` arrivano anche a chi usa Arturo da prima che `/setup` lasciasse il suo segno.
- La Scoperta non ti propone più un'automazione solo perché due file di codice cambiano insieme.
- Nei dati d'uso una skill di Arturo lanciata dal plugin si conta col suo nome. Prima finiva sotto "altro".

**Come è stato provato**: 75 correzioni vere di due computer, 51 sessioni. Nove dicevano la stessa regola: Arturo le ha
messe insieme 6 volte su 6, con Opus e con Sonnet. Su 37 correzioni tutte diverse non ha proposto niente, 6 volte su 6.

**Il principio dietro**: chi corregge non ripete una frase, ripete un'idea. Cosa legge Claude e cosa resta sul tuo
computer è in `docs/privacy.md`.

---

## 2026-12-12 — Arturo pesa meno

**Cosa cambia**:
- Con centinaia di note in memoria, un messaggio lungo o un testo incollato faceva aspettare Claude fino a 2 secondi.
  Ora la ricerca dura circa 3 decimi e propone le stesse note.
- Dopo ogni modifica parte in background un solo processo Python al posto di quattro.
- `/aggiorna` legge un terzo del testo di prima, se hai Arturo come plugin.
- `/novita`, quando hai molto arretrato, parte dalle versioni: pochi temi, non cento voci.
- `/proponi` ora trova le tue skill anche col plugin.
- Il README è quasi dimezzato. Il catalogo tecnico sta in `docs/riferimento.md`, e tre punti ora sono precisi: i
  file del plugin non si modificano, la sincronizzazione fra computer vale per chi ha già un suo repository, e i dati
  d'uso non partono finché non rispondi in `/setup`.

**Il principio dietro**: uno strumento che cresce ogni giorno va anche alleggerito, senza togliere niente di ciò che usi.

---

## 2026-12-12 — Il primo avvio non si perde più per strada

**Cosa cambia**:
- Se `/setup` si interrompe dopo il primo passo, l'avvio ti propone di finirlo e ti dice da dove riparti.
- Se tu e Arturo avete un'impostazione diversa, le regole di blocco arrivano lo stesso e resta la tua finché non
  scegli. "Tengo la mia" ora ha un comando, `arturo impostazioni applica --mia <voce>`, e vale anche negli
  aggiornamenti.
- Uno script che usa `claude -p` non consuma più gli avvisi che escono una volta sola: li leggi tu.
- Se tieni `~/.claude` in un tuo repository, la barra ti dice quando riaprire Claude Code, non leggi più il falso
  avviso sugli aggiornamenti fermi, e sai quando un'altra tua macchina ha salvato qualcosa che qui manca.
- Un `settings.json` salvato da un editor di Windows non ferma più il setup.

**Il principio dietro**: chi comincia deve arrivare in fondo, anche se si ferma a metà o ha già le sue abitudini.

---

## 2026-12-12 — Le guardie proteggono anche i tuoi documenti

**Cosa cambia**:
- Claude chiede conferma prima di coprire un file con `mv`, `cp` o `>`, se quello che c'era non torna. Non chiede per
  i file temporanei, per quelli che git ha già uguali e per quelli nati nella sessione.
- Chiede anche prima di cancellare più di tre file insieme, di svuotare il Cestino, o di cancellare nel cloud con
  `rclone` e `gws`. Ti propone la via con cui puoi ripensarci.
- Le password di un progetto (`.env`, chiavi, credenziali) ora sono protette come quelle della tua home.
- Se un progetto prova a spegnere le guardie o a togliere le conferme dai suoi settings, te lo dice.
- Se una guardia si rompe, Claude chiede invece di andare avanti senza controllo, e ti dice come ripararla.
- `jq '.env' package.json` non fa più scattare una domanda a vuoto.

**Il principio dietro**: si chiede quando qualcosa non torna, e si tace quando c'è una copia.

---

## 2026-12-12 — Il contatore dei dati d'uso dice il vero

**Cosa cambia**:
- Se tenevi già `~/.claude` in un tuo repository git, il plugin lo prendeva per un sì ai dati d'uso. Ora non parte
  niente finché non rispondi, e Arturo te lo chiede una volta.
- Quando cambia cosa esce, prima lo leggi e poi parte: l'avvio che te lo dice non manda gli eventi. Uno script che usa
  `claude -p` non consuma più l'avviso al posto tuo.
- Il conto delle note proposte e aperte torna giusto: dalla 0.2.32 valeva sempre zero.
- Sul server un giorno d'uso è un giorno in cui c'eri tu. Le rotazioni e le sessioni aperte da sole non contano più, e
  chi torna dopo una pausa non risulta attivo tutto in un giorno. Cosa esce dal tuo computer non cambia.

**Il principio dietro**: un numero sbagliato è peggio di nessun numero, perché decide cosa correggere.

---

## 2026-12-12 — Arturo ritrova i lavori che non hai chiuso con /fine

**Cosa cambia**:
- Se chiudi una sessione senza `/fine` fuori da un progetto (dalla home, da una cartella di documenti), il lavoro
  resta salvato. Quando torni lì, Arturo indica a Claude cosa stavi facendo. Prima non restava niente.
- Il salvataggio automatico tiene anche l'ultima risposta di Claude, con il risultato e la domanda rimasta aperta.
  Prima teneva solo le tue richieste e i nomi dei file.
- "Dove eravamo rimasti col preventivo di Rossi?" ora cerca anche nei lavori salvati, non solo nelle note.
- Due `/fine` nello stesso minuto non si sovrascrivono più neanche mentre scrivono, e un lavoro salvato lo riprende
  una sessione sola (seguito della segnalazione n. 122).

**Il principio dietro**: chi torna su un lavoro non deve ricordarsi un comando per ritrovarlo. Cosa resta sul tuo
computer e come lo spegni è in `docs/privacy.md`.

---

## 2026-12-12 — Il lavoro programmato e le decisioni non si perdono più

**Cosa cambia**:
- `/inizio` non scarta più un todo di Claude che ha una data davanti. Quelli in "più avanti" escono dopo 90 giorni,
  non dopo 30. Quando qualcosa esce, leggi il titolo e il progetto, non solo il numero.
- Due lavori diversi sullo stesso progetto nello stesso giorno tengono ognuno il suo handoff. Prima la rotazione del
  secondo poteva cancellare decisioni e vicoli ciechi del primo.
- Se chiudi con `/fine` una sessione senza niente da salvare, Arturo non ti dice più "l'ultima volta non hai chiuso
  con /fine".
- L'ultimo handoff scritto con `/fine` resta in vista in `/inizio` e nell'archivio, anche dopo molte sessioni chiuse
  senza.
- `/inizio` non stampa più due volte l'elenco dei todo.

**Il principio dietro**: nel dubbio si tiene. Un handoff in più si unisce in un minuto, uno riscritto non torna.

---

## 2026-12-12 — La memoria conta e unisce meglio le note

**Cosa cambia**:
- Due computer che cambiano la stessa nota non lasciano più una riga in testa scritta due volte: gli elenchi si
  sommano, un valore solo viene dalla versione più recente. `arturo memoria controlla` segnala le chiavi doppie.
- Una nota solo citata nel tuo `CLAUDE.md` torna fra le proposte. Se la regola intera sta già lì, scrivi
  `nel_claude_md: true` in testa alla nota.
- Una preferenza sulla tua voce, o sul tono di un tuo progetto, non viene più scambiata per quella di un'altra persona.
- Il campo `regola:` vale anche quando un comando fallisce, e `controlla` avvisa sulle firme che non scattano mai.
- L'igiene non propone più di unire le storie dei progetti, e la precisione conta solo le note aperte davvero.
- `arturo memoria cerca` lascia traccia nel registro e non dà più punti a parole come "qual" e "devo".

**Il principio dietro**: la memoria serve se dice una cosa sola e la dice al momento giusto. Una revisione ha trovato
note con due date opposte, conti gonfiati e lezioni che non arrivavano mai.

---

## 2026-12-12 — L'aggiornamento dice quali impostazioni restano tue

**Cosa cambia**:
- Se un rilascio cambia la barra in basso, la lingua o lo stile e tu avevi già scelto i tuoi, restano i tuoi.
  Ora l'avvio dopo l'aggiornamento te lo dice una volta, col comando per prendere quelli di Arturo.
- Con una config in `CLAUDE_CONFIG_DIR`, l'intestazione di Arturo e l'interruttore delle sue parti leggono quella
  config, non `~/.claude`.

**Il principio dietro**: una scelta fatta al posto tuo va detta, anche quando ti dà ragione.

---

## 2026-12-12 — Revisione prima del rilascio: guardie, permessi e sync

**Cosa cambia**:
- Un comando con un jolly dentro una cartella ammessa dal profilo, come `ls ~/.claude/hooks/*.py`, non viene più
  bloccato.
- La lettura del file dei token di Claude Code di un'altra config (`~/.claude-*/.credentials.json`) ora chiede
  conferma, come in Bash.
- Il promemoria della memoria prima dei comandi, se non finisce in tempo, non chiede più conferma: resta solo nel
  registro.
- L'avviso "sync della config ferma" torna a uscire anche dal secondo giro fermo in poi.
- `arturo permessi` non rompe più un `settings.json` che è un collegamento, non dice "già presente" per una regola
  diversa e non si ferma se `autoMode` ha una forma inattesa.
- `bgjob.sh status NOME` non prende più il lavoro di un altro nome che comincia allo stesso modo.
- La pulizia dei plugin vecchi e il freno dei mod cambiati seguono la config in `CLAUDE_CONFIG_DIR`.

**Il principio dietro**: prima di un rilascio, una revisione di tutto Arturo con una verifica che prova a smentire
ogni reperto.

---

## 2026-12-11 — Quattro correzioni: guardie, Windows, /setup e Scoperta

**Cosa cambia**:
- Con la config in `CLAUDE_CONFIG_DIR`, le guardie (`block-dangerous` e `protect_claude_md`) proteggono quella
  cartella come `~/.claude`. Anche `~/.claude` resta protetta.
- Su Windows un aggiornamento non lascia più una copia del rilascio in `%TEMP%`.
- `/setup` legge anche una sottocartella sola e Google Drive su Windows, e scrape trova il Python di Homebrew anche
  fuori dal PATH (segnalazione n. 98 e segnalazione n. 110).
- In un worktree la Scoperta confronta il file del worktree, e un cambio di ramo non conta più come modifica a mano.

**Il principio dietro**: le stesse garanzie con ogni config e su ogni sistema.

---

## 2026-12-11 — Un italiano che suona italiano

**Cosa cambia**: Arturo scrive frasi complete e rilegge quello che scrive. Evita i calchi dall'inglese ("fare senso",
"supportare") e le risposte da telegramma. A ogni avvio sa che email, CV e post seguono la tua voce, quella che
costruisci con `/voce` (proposta n. 78).

**Il principio dietro**: corto va bene, purché resti italiano.

---

## 2026-12-11 — La tua barra e la tua lingua restano

**Cosa cambia**:
- Se avevi già una barra in basso tua, `/setup` si fermava su `statusLine` e non applicava niente, nemmeno le
  regole di sicurezza. Ora tiene la tua barra, la tua lingua e il tuo stile, e applica il resto.
- Arturo risponde nella lingua in cui gli scrivi. Prima chi scriveva in inglese riceveva risposte in italiano.
  Chi usa un'altra lingua la sceglie in `/setup`.

**Il principio dietro**: una preferenza tua non si discute, e non deve bloccare la sicurezza.

---

## 2026-12-11 — Le lezioni sugli errori arrivano da tutta la memoria

**Cosa cambia**: quando un comando sbaglia, o sta per sbagliare, Arturo ricorda a Claude la lezione già scritta. Prima
guardava solo le note di una cartella. Ora guarda anche quelle che Claude scrive nei singoli progetti.

**Il principio dietro**: una lezione serve solo se arriva prima di rifare lo stesso errore.

---

## 2026-12-11 — Le migliorie si fanno, i gesti si spiegano

**Cosa cambia**:
- Se chiedi migliorie o una revisione di una cosa tua, Claude fa subito tutte quelle che si possono annullare.
  Ti chiede solo quelle rischiose o che cambiano direzione.
- Quando serve un tuo gesto, Claude dice cosa fare, dove e a che serve. Un report apre con "Da fare tu".

**Il principio dietro**: una domanda serve solo quando la risposta cambia il lavoro.

---

## 2026-12-11 — Su una richiesta larga, il piano dice il metodo

**Cosa cambia**: se chiedi un piano per un lavoro largo, Claude scrive come procede: cosa guarda, con quali criteri
decide, dove si ferma. Le singole modifiche le decide durante il lavoro (proposte n. 149 e n. 150).

**Il principio dietro**: prima di guardare, una modifica già decisa è un'ipotesi.

---

## 2026-12-11 — Una segnalazione arriva una volta sola

**Cosa cambia**: la stessa segnalazione automatica a volte partiva due volte in pochi secondi. Ora Arturo la segna
prima di mandarla, e la seconda si ferma.

**Il principio dietro**: un invio che non si annulla si segna prima di partire.

---

## 2026-12-11 — La ricerca nella memoria mostra la scheda, non la sua storia

**Cosa cambia**: una nota lunga è divisa in scheda e storia. `arturo memoria cerca` le contava come due note, e le
storie prendevano i primi posti. Ora esce solo la scheda, che porta alla storia.

**Il principio dietro**: una ricerca dà pochi risultati, e ognuno deve valere un argomento diverso.

---

## 2026-12-11 — Su un computer lento gli avvisi di avvio arrivano tutti

**Cosa cambia**: quando il computer è carico, il controllo di avvio si ferma prima di finire. Gli avvisi rimasti
arrivano poco dopo, con un messaggio o un comando. Prima andavano persi: su un computer Windows succedeva in più di
metà degli avvii.

**Il principio dietro**: un avviso che non arriva è un problema che non vedi.

---

## 2026-12-11 — Le note degli altri computer arrivano già a /inizio

**Cosa cambia**: se tieni Arturo come copia dentro `~/.claude` e usi il ramo `sync` su più computer, `/inizio`
scarica subito handoff e note scritti sugli altri. Prima arrivavano al primo salvataggio. Col plugin i dati degli
altri computer arrivano ancora al primo giro (`docs/ramo-sync.md`, Limiti di oggi). Chi non usa il ramo `sync` non
vede differenze.

**Il principio dietro**: si riparte da dove eri, anche su un altro computer.

---

## 2026-12-11 — La tua voce si trova anche con una config tua

**Cosa cambia**:
- Se tieni la config in una cartella diversa da `~/.claude`, `/voce` e la skill `humanizer` trovano la voce che hai
  già salvato. Prima dicevano che mancava e rifacevano l'intervista (segnalazione n. 147 e segnalazione n. 148).
- Lo stesso vale per i segni di `/setup` e `/novita`.

**Il principio dietro**: i tuoi file stanno dove hai scelto tu.

---

## 2026-12-11 — Arturo ricorda quale Chrome usa quale account

**Cosa cambia**:
- Se hai più profili di Chrome, Arturo ti chiede una volta se ricordare quale usa l'account di lavoro. Dopo il tuo
  sì comincia da quello giusto (proposta n. 75).
- Ricorda il nome del profilo e il dominio dell'account, mai l'indirizzo. La mappa resta su questo computer:
  `arturo browser` la mostra, `arturo browser dimentica` la cancella.

**Il principio dietro**: una domanda sola, e la risposta resta tua.

---

## 2026-12-11 — Il commit a richiesta e l'ordine delle tabelle

**Cosa cambia**:
- Se il tuo CLAUDE.md vuole un ok prima di commit e push, Claude può chiudere il turno per chiedertelo. Prima la
  guardia di fine turno gli diceva di eseguirli subito (segnalazione n. 141).
- Se dai un ordine per più tabelle o slide dello stesso elenco, Claude lo tratta come una sequenza sola. Nel dubbio
  ti fa una domanda prima di riordinare (segnalazione n. 143).

**Il principio dietro**: una regola che hai scritto tu vale più di una guardia di serie.

---

## 2026-12-11 — Su Windows gli script di Arturo si leggono interi

**Cosa cambia**:
- Su Windows, in Git Bash, le righe stampate da Arturo non mostrano più caratteri illeggibili al posto di
  accenti e punti (segnalazione n. 142). Vale per il controllo delle sessioni di prova e per altri 16 script.

**Il principio dietro**: un difetto trovato in uno script si cerca in tutti quelli fatti allo stesso modo.

---

## 2026-12-11 — La dichiarazione d'uso dell'IA per un cliente

**Cosa cambia**:
- Chiedi "prepara la dichiarazione d'uso dell'IA per questa consegna" e Claude scrive la pagina: dove c'è IA, con
  quale strumento, chi ha controllato. Ti chiede solo ciò che non può sapere. È la skill `dichiarazione`.
- La pagina dice sempre la copertura, per esempio "3 file fuori registro". Prompt, script e metodo non ci entrano.
- `arturo dichiarazione controlla` cerca nei file che escono il tuo nome, la cartella di casa e le tracce del
  metodo. `pulisci` li toglie da una copia di docx, xlsx, pptx e png.
- Le marcature di provenienza dell'IA (Content Credentials) restano sempre nel file.

Il registro delle scritture sta in `data/provenienza/`, sul tuo computer, e nasce quando lanci il comando.

**Il principio dietro**: chi compra un lavoro ha diritto di sapere dove c'è IA. Come l'hai usata è mestiere tuo.

---

## 2026-12-11 — Due config sullo stesso computer, ognuna col suo profilo

**Cosa cambia**:
- `arturo profili lega --committente NOME` lega una config di Claude Code a un committente e all'account con cui
  sei entrato. Con `--vieta` dici quali cartelle quella config non deve leggere.
- Se apri la sessione con l'account o nella cartella sbagliata, l'avvio lo dice con una riga PROFILO. Con
  `--rigido` la sessione si ferma.
- Claude non legge né modifica i file di un altro committente, né con Read né dalla shell.

Senza profilo non cambia niente.

**Il principio dietro**: con due account sullo stesso computer basta una cartella sbagliata per portare testi
personali nell'account dell'azienda. Il controllo sta prima della lettura, perché dopo il testo è già uscito.

---

## 2026-12-11 — La conferma di una cancellazione dice quanti file spariscono

**Cosa cambia**: quando un comando cancella una cartella, la domanda comincia dall'effetto: "Cancella 14 file
(2,3 MB), modificati fino a oggi". Prima diceva solo il comando e il percorso. Su una cartella enorme o in rete
il conto si ferma dopo mezzo secondo e la domanda dice "almeno".

**Il principio dietro**: chi usa Arturo spesso non legge la shell. Per dire sì o no serve sapere cosa si perde,
non come si chiama il comando.

---

## 2026-12-11 — arturo orsa: cosa c'è di tuo, in una pagina

**Cosa cambia**:
- Il comando `arturo orsa` mostra insieme le tue regole, la tua voce, le tue skill, la memoria, le automazioni
  accettate e i todo. Per ogni parte dice come si cambia. Basta chiedere a Claude "cosa c'è nella mia Orsa?".
- Il subagent che lancia i test usa un modello più leggero: lancia e riporta, e consuma meno quota. Gli altri
  subagent, che danno un giudizio, restano sul modello della tua sessione.

**Il principio dietro**: quello che Arturo sa di te stava in otto posti, ognuno col suo comando. Una cosa tua si
corregge solo se la vedi.

---

## 2026-12-10 — L'avvio dice cosa ferma la sync e la rotazione; arturo permessi

**Cosa cambia**:
- Se la sync della config è ferma da oltre 10 minuti (rebase, merge o scanner dei segreti), l'avvio lo dice
  con una riga SYNC: da quanto, perché e cosa fare. Prima te ne accorgevi giorni dopo.
- Se la barra in basso non è quella di Arturo, l'avviso di contesto pieno non può arrivare e la sessione non
  ruota. L'avvio lo dice con una riga ROTAZIONE.
- In modalità auto il commit locale del progetto passa anche dentro `/fine`, senza una richiesta nel turno
  (segnalazione n. 95).
- Il comando `arturo permessi` aggiunge, elenca e toglie i permessi che dai a Claude in modalità auto, con una
  copia di quelli di prima. Claude lo usa al posto di modificare i settings a mano.

**Il principio dietro**: un blocco che non si vede costa più del blocco stesso. L'avvio è il momento in cui
la persona legge, e lì va il motivo con il rimedio.

---

## 2026-12-10 — Sei correzioni dalle segnalazioni

**Cosa cambia**:
- Dopo la notifica di un comando in background o il report di un subagent, che arrivano in inglese, Claude
  ricorda la lingua dei settings (segnalazione n. 140).
- `git init` dentro la config, quando la config non è già un repository, chiede conferma. Su un secondo Mac
  aveva mandato la cartella intera al repository di sync del primo (segnalazione n. 111).
- La telemetria resta accesa col plugin installato anche se la cartella `plugins` è un link (segnalazione n. 138).
- `/fine` da un worktree in una sessione in background salva le righe del CLAUDE.md prima di uscire, e copia i
  file ignorati senza Edit e Write (segnalazione n. 139).
- `/monitor` parte anche a inizio giornata, su richieste come "da cosa parto?".
- In Volta, dopo il tuo sì a un permesso, la sessione torna "al lavoro" invece di restare "Ti aspetta" per
  tutta la durata del comando.

**Il principio dietro**: ogni correzione ha un banco che era rosso prima della correzione.

---

## 2026-12-09 — Rotazione e /fine: tre correzioni

**Cosa cambia**:
- Se un mod cambia mentre Claude Code è aperto, la rotazione si ferma e ti chiede di riaprire Claude Code.
  Prima ruotava nello stesso processo, e la sessione nuova partiva senza quel mod, freni dell'invio compresi.
- Dopo una rotazione la sessione prende il nome del progetto del compito. Un job in background teneva il nome
  della sua prima richiesta anche dopo molti giri. Un nome che comincia con `prova-` resta.
- Sulle macchine col ramo sync, la coda di `/fine` dice se le note della sessione sono sul ramo sync. Prima
  diceva solo "niente da committare su main" ed elencava le note fra i file fuori dal commit, anche già salvate.

**Il principio dietro**: `/clear` non ricarica i mod, quindi un cambio a sessione aperta chiede un processo
nuovo. Un esito di salvataggio parla del posto dove il dato va davvero.

---

## 2026-12-09 — La lingua resta dopo la compattazione del contesto

**Cosa cambia**: dopo una compattazione Arturo ricorda a Claude di rispondere nella lingua del campo `language`
dei settings. Prima, in una sessione lunga, le risposte potevano ripartire in inglese, anche con l'italiano
chiesto nel CLAUDE.md (segnalazione n. 137).

**Il principio dietro**: il riassunto e l'istruzione di ripresa che Claude Code scrive dopo la compattazione
sono in inglese. Un richiamo alla lingua deve arrivare nello stesso momento.

---

## 2026-12-09 — /fine scrive l'handoff nella config che stai usando

**Cosa cambia**: segnalazione n. 136. Con `CLAUDE_CONFIG_DIR` su una config diversa da `~/.claude`, `/fine`
creava l'handoff in `~/.claude/data/handoffs`. La coda di `/fine` e la pulizia degli handoff vecchi lo cercavano
invece nella config attiva: la coda diceva solo "sync della config" e l'handoff restava fuori. Ora l'handoff
nasce in `data/handoffs/<progetto>/` della config attiva, la stessa che usano coda e pulizia. Senza
`CLAUDE_CONFIG_DIR` non cambia niente. Anche `/diagnosi` e `/guidami` ora leggono gli handoff della config attiva.

**Il principio dietro**: chi scrive un file e chi lo cerca usano la stessa cartella.

---

## 2026-12-09 — Descrizioni delle skill più corte

**Cosa cambia**: l'elenco delle skill che Claude legge a ogni sessione pesa meno. Le descrizioni di `anatomy` e
`diagram-design` passano da oltre 1.000 caratteri a meno di 300, in italiano; quelle di `/concetti`,
`/humanizer`, `/revisione`, `/monitor` e `/segnala` scendono sotto i 300. Le frasi che dicono quando usare una
skill restano tutte. `bin/skill-origine.py` rimette la descrizione corta anche quando porta una versione nuova
delle due skill dal loro repository.

**Il principio dietro**: l'elenco delle skill entra in ogni sessione. Ogni descrizione dice cosa fa la skill e
quando, e basta.

---

## 2026-12-09 — Meno righe fisse all'avvio e a ogni messaggio

**Cosa cambia**: escono tre righe che Claude riceveva sempre. La riga CORREZIONI, che arrivava a ogni messaggio,
ora sta una volta nel metodo: quando correggi Claude, lui registra la regola con `arturo correzione aggiungi` come
prima. La riga SEGNALA dell'avvio ora sta nella descrizione di `/segnala`: le segnalazioni automatiche partono
come prima, e `arturo segnalazioni manuali` le riporta alla domanda. La riga RUOLI dell'avvio esce: la descrizione
di `/fine`, `/monitor` e `/system-audit` dice già quando usarle. Le correzioni che hai già dato tornano a ogni
messaggio come prima.

**Il principio dietro**: una regola sta dove serve, non in ogni messaggio.

---

## 2026-12-09 — Il metodo all'avvio è lungo la metà

**Cosa cambia**: il metodo che entra a ogni sessione scende da circa 8.400 a 4.200 caratteri. Restano
autonomia, freni, "fatto vuol dire verificato" e la forma delle risposte. Le regole che valgono solo per certi
lavori (codice e test, diagnosi di un errore, interfacce, diagrammi, testi per l'esterno, sessioni di prova)
stanno in `shared/metodo-casi.md`: Claude lo legge prima di quel lavoro. Una regola si chiarisce: i file che il
compito tocca si modificano, un file fuori dal compito si propone.

**Il principio dietro**: i modelli nuovi lavorano meglio con poche regole fisse. Ogni riga letta a ogni
avvio deve servire quasi sempre.

---

## 2026-12-09 — La memoria porta le note giuste, e la lezione prima del comando

**Cosa cambia**: a ogni messaggio la memoria propone al massimo tre note, con la regola già leggibile invece
di una riga tagliata. Il punteggio conta le parole intere e pesa di più quelle rare, e un comando come
`/inizio` non riempie più i posti con le note sul rito. Su 40 domande vere la nota giusta arriva 35 volte su
37, prima 30. Una nota d'errore può avere il campo `comando:`: quando Claude sta per lanciare un comando che
lo corrisponde, la regola arriva prima del comando, una volta per sessione. Non blocca mai niente.

**Il principio dietro**: una nota serve quando arriva nel momento in cui si sbaglia, non dopo.

**A chi serve**: a tutti.

---

## 2026-12-09 — La sessione resta più a lungo nello stesso contesto

**Cosa cambia**: Claude salva e riparte con una sessione pulita quando il contesto usato arriva all'80%, non più
al 50%. L'avviso critico scatta al 90%. A compito chiuso restano commit, push e todo chiuso. Se avevi scelto
una soglia tua con `arturo rotazione N`, resta la tua; ora puoi sceglierla fino all'85%.

**Il principio**: ogni rotazione costava un salvataggio e una ripartenza, e i modelli nuovi reggono bene un
contesto lungo. La compattazione automatica di Claude Code resta la rete.

**A chi serve**: a tutti.

---

## 2026-12-09 — Il brief prima del lavoro diventa una scelta di Claude

**Cosa cambia**: fino a oggi ogni richiesta di lavoro, anche piccola, si apriva con un brief, e un promemoria
lo ricordava a ogni messaggio. Ora il brief arriva solo quando serve: richiesta ambigua, lavoro a più passi,
o un passo che tocca un freno. Una richiesta chiara e piccola parte subito. Il promemoria a ogni messaggio
non c'è più. I freni restano gli stessi.

**Il principio**: i modelli nuovi lavorano meglio con meno regole fisse. Un brief su ogni richiesta costava
tempo e contesto anche quando non aggiungeva niente.

**A chi serve**: a tutti. Se vuoi il brief sempre, scrivilo nel tuo `CLAUDE.md` come preferenza.

---

## 2026-12-09 — /fine toglie gli handoff vecchi anche con la sandbox accesa

**Cosa cambia**: con la sandbox di Claude Code accesa, `/fine` non toglieva gli handoff oltre il limite. La prova
della pulizia girava dentro la sandbox e lasciava l'elenco in una cartella temporanea che la coda di `/fine`,
fuori dalla sandbox, non vedeva: la chiusura usciva "fatta a metà". Ora la coda cerca l'elenco anche nella
cartella temporanea della sandbox, e la pulizia mostrata dalla prova si applica al primo giro
(segnalazione n. 135).

**A chi serve**: a chi lavora con la sandbox accesa.

---

## 2026-12-09 — I todo arrivano in blocco, e quelli automatici si chiudono da soli

**Cosa cambia**: il lunedì `/inizio` ti mostra in un solo elenco fino a 10 todo tuoi da decidere: scaduti,
fermi da 45 giorni o che cominciano con "Decidere", "Valutare", "Scegliere", "Provare". Rispondi con
**tieni**, **scarta** o **rimanda**, e quel todo non torna nel menu per 30 giorni. In "settimana" restano al
massimo 15 todo tuoi: i più fermi senza scadenza vicina passano in "più avanti", e `arturo todo su ID` ne
riporta uno. Un todo creato da /monitor o da un ponte non si moltiplica più: la stessa cosa il giorno dopo
diventa una nota "di nuovo il…" su quello aperto, e la fonte lo chiude da sola con `arturo todo chiudi --chiave`.
Il gate di `/fine` è rosso se una sessione crea più di 3 todo nuovi.

**Il principio dietro**: una lista che cresce da sola smette di dire cosa conta. Le decisioni ferme pesano
meno se arrivano insieme, una volta a settimana.

**A chi serve**: a chi ha una lista di todo lunga, e a chi collega a /monitor un ponte suo.

---

## 2026-12-08 — Meno todo inventati da Claude

**Cosa cambia**: un todo quasi uguale a uno aperto dello stesso progetto non nasce più. `arturo todo aggiungi`
esce 4 e dice il numero di quello aperto: la cosa nuova va come nota su quello, o con `--forza` se è un lavoro
diverso. Quello che scrivi tu dalla pagina dei todo passa sempre. I todo di Claude fermi da più di 30 giorni
scadono da soli a `/inizio`: diventano scartati col motivo "scaduto", e `arturo todo riprendi ID` ne riapre uno.
I tuoi todo non scadono mai. `/fine` crea al massimo 3 todo nuovi e unisce i rilievi di una revisione in uno.

**Il principio dietro**: Arturo creava più todo di quanti ne chiudesse, quasi tutti per sé. Una lista che
cresce da sola smette di dire cosa conta.

**A chi serve**: a chi usa `/fine` ogni giorno e vede crescere la lista dei todo di Claude.

---

## 2026-12-08 — Arturo non passa più all'inglese a metà lavoro

**Cosa cambia**: quando Claude lavora a lungo senza scriverti, Claude Code gli manda un avviso in inglese
che chiede di dirti in poche parole cosa sta facendo. Nelle sessioni lunghe quella riga usciva a volte in
inglese. Ora `settings.json` sostituisce l'avviso con uno in italiano
(`CLAUDE_CODE_SILENT_TURN_REMINDER_TEXT`). Anche il metodo ora dice che gli avvisi in inglese non cambiano
la lingua della risposta.

**Il principio dietro**: il testo dell'avviso lo decide il server di Anthropic e può cambiare da un
giorno all'altro. Un testo scritto da Arturo resta uguale e nella tua lingua.

**A chi serve**: a chi ha visto Arturo rispondere in inglese, soprattutto nelle sessioni lunghe.

---

## 2026-12-07 — Una notifica dice quale sessione ti aspetta

**Cosa cambia**: quando Claude aspetta un tuo permesso o una tua risposta, oltre al suono arriva una notifica
del Mac (su Linux con notify-send). Il titolo porta il nome del progetto, il testo dice cosa aspetta. Dentro
Volta resta il suo avviso. Per spegnerla: `ARTURO_NOTIFICA=0`.

**Il principio dietro**: con più sessioni aperte, il suono dice che qualcuno aspetta ma non chi. Il permesso
non visto è il guasto più citato da chi usa Claude Code su più finestre.

**A chi serve**: a chi tiene aperte più sessioni insieme.

---

## 2026-12-07 — Le fonti di una ricerca sono pagine aperte

**Cosa cambia**: in una ricerca web, Claude cita una fonte solo dopo aver aperto la pagina, e solo per
ciò che la pagina dice. Un fatto preso dal riassunto della ricerca, o da ciò che Claude sa già, va sotto
"Da verificare". Una pagina che non si apre non è una fonte (segnalazione n. 134).

**Il principio dietro**: una fonte serve a chi legge per controllare. Se la pagina non dice quel fatto, il
link inganna.

**A chi serve**: a chi usa Claude per ricerche su prezzi, indirizzi, date e nomi.

---

## 2026-12-07 — L'invito a /setup non si perde, e /inizio regge la sandbox

**Cosa cambia**: un `claude -p` lanciato da uno script consumava l'invito del giorno a finire `/setup`, e
l'avvio vero dopo taceva fino al giorno dopo. Ora un avvio senza persona non invita e non consuma l'invito.
Con la sandbox dei comandi accesa, la FASE 0 di `/inizio` lancia il controllo degli aggiornamenti fuori dalla
sandbox, come già faceva `/fine` (segnalazione n. 112). E `arturo aggiornamenti stato`, lanciato a mano, dice
la versione in uso anche quando non c'è niente da installare.

**Il principio dietro**: un avviso è per una persona, e lo consuma solo una persona che lo legge.

**A chi serve**: a chi non ha ancora finito `/setup`, a chi tiene accesa la sandbox, a chi vuole sapere che
versione di Arturo usa.

## 2026-12-07 — Due /fine nello stesso minuto scrivono due handoff

**Cosa cambia**: due sessioni dello stesso progetto che chiudevano con `/fine` nello stesso minuto calcolavano
lo stesso nome di handoff, e la seconda sovrascriveva la prima senza avviso (segnalazione n. 122). Ora la
seconda prende il primo minuto libero dopo. Un `/fine` rilanciato nella stessa sessione riprende il suo
handoff, come prima. In più `/fine` legge l'handoff che esiste già prima di riscriverlo: Claude Code rifiutava
il primo tentativo di scrittura su un file non letto (segnalazione n. 132).

**Il principio dietro**: un handoff è il punto di ripresa di una sessione, e nessuna sessione cancella quello di
un'altra.

**A chi serve**: a chi lavora con più sessioni sullo stesso progetto.

## 2026-12-06 — Il link di caricamento di Higgsfield arriva intero

**Cosa cambia**: la redazione dei segreti non tocca più un link presigned, cioè un link già firmato per caricare
un file. Prima toglieva dal link di `media_upload` di Higgsfield i pezzi `X-Amz-Credential` e
`X-Amz-Security-Token`, e il caricamento dopo non partiva (segnalazione n. 118). La correzione è già nella
versione 0.2.30.

**Il principio dietro**: un link con la firma nella query (`X-Amz-Signature` o `X-Goog-Signature`) serve intero
a chi lo usa. Senza la firma il link non è presigned, e la redazione vale come prima.

**A chi serve**: a chi carica file su Higgsfield o su altri servizi con link S3 o Google Cloud firmati.

## 2026-12-06 — Versione 0.2.30: il secondo giro della revisione di dicembre

**Cosa cambia**: un secondo giro ha chiuso i difetti rimasti dalla revisione del 4/12 e quelli trovati
dalla prova su un computer pulito.
- Con una seconda config di Claude Code (`CLAUDE_CONFIG_DIR`) Arturo resta in quella cartella: l'avvio non
  scrive più in `~/.claude`, la barra in basso trova il codice e la sandbox apre le cartelle della config in uso.
- Su resume l'avvio non ripete le regole fisse che la conversazione ripresa ha già. La guardia sulle scritture
  della config vede anche i percorsi di Linux e WSL, e si ferma dove si ferma git (`GIT_CEILING_DIRECTORIES`).
- Chiedono conferma anche le risposte e gli inoltri con `gws gmail` (`+reply`, `+reply-all`, `+forward`) e i
  messaggi di Google Chat, anche quando arrivano con curl alle API di Google.
- Il gate dei commit vede anche i webhook di Slack, i token di GitLab, npm, SendGrid e Hugging Face, le chiavi
  ristrette di Stripe e le password nelle connection string di MySQL, MongoDB, Redis e AMQP.
- La posta letta coi connettori di claude.ai non ha le intestazioni: lì `/monitor` non crea più todo da soli, e
  ogni email resta una proposta.
- Il server accetta al massimo 20 segnalazioni al giorno da una rete e 10 da un'installazione. Prima una sola rete
  riempiva le 200 del giorno, e nessuno poteva più segnalare.
- `/apri` apre solo link, documenti, immagini, audio, video e cartelle. Un programma o uno script citato in una
  risposta non parte più: lo apri a mano. Su Windows un link non passa più da cmd. La redazione dei segreti non
  si salta più con un `..` nel percorso.
- `/fine` pesa meno di 20 KB: le parti che servono in un caso solo stanno in file a parte, letti solo in quel caso.
- L'avvio lancia meno processi, e l'avviso di contesto pieno torna dopo 15 strumenti invece di 5.
- Il README dice quali sistemi provano i banchi automatici, e quali no.

**Il principio dietro**: chi usa una config diversa da quella di chi mantiene Arturo deve avere le stesse guardie.

**Da sapere**: anche il gate dei test è più affidabile. `--toccati` parte dal punto in cui il ramo si stacca da
`dev`, e due gate lanciati insieme entrano in fila nell'ordine di arrivo.

## 2026-12-05 — Versione 0.2.29: le correzioni della revisione di dicembre

**Cosa cambia**: una revisione del 4/12 ha riletto tutto Arturo. Le sue correzioni escono insieme in questa
versione. Le quattro voci qui sotto raccontano le guardie, la chiusura delle sessioni, la concorrenza fra
sessioni e il modo di togliere Arturo. Le altre stanno qui:
- Una guardia che non finisce in tempo ora chiede conferma, invece di lasciar passare il comando in silenzio.
- La ripresa da sola di una sessione conta solo i tuoi messaggi: la fine di un job, il report di un subagent o il
  messaggio di un'altra sessione non azzerano più il conto dei giri.
- Chiedono conferma anche `FLUSHALL` e `FLUSHDB` di redis, `dropDatabase` di mongo, `dropdb`, `mysqladmin drop`,
  e `gh issue`, `gist`, `codespace`, `label` e `project delete`.
- `/monitor` crea un todo da solo solo per un mittente che Google ha autenticato davvero. Un From scritto a mano,
  o un indirizzo che sta solo nel nome visibile, resta una proposta.
- Il README ha in testa le sezioni per chi arriva: cos'è, il primo comando, come si toglie, cosa esce dal tuo
  computer. Il repository ha le pagine per contribuire, il codice di condotta e i crediti dei lavori di altri.
- A ogni modifica una prova fa il giro di una persona nuova su un computer pulito, anche su Linux.
- Escono anche un solo suono dentro Volta, un avvio più veloce (i passi Python in due processi invece di una
  dozzina) e la regola del worktree nel contesto di una sessione isolata.

**Il principio dietro**: chi parte da zero deve trovare lo stesso Arturo di chi lo usa da mesi.

**Da sapere**: questa voce apre la versione 0.2.29. Le altre novità della stessa versione stanno nelle
cinque voci qui sotto, fino a "L'avviso di contesto pieno non scatta più all'avvio".

## 2026-12-05 — Togliere Arturo, e un'installazione che non resta a metà

**Cosa cambia**: `arturo impostazioni togli` toglie da settings.json i permessi larghi e la modalità auto che Arturo
ha scritto, e lascia le tue voci. README e guida alla migrazione dicono come togliere Arturo del tutto. Se un
aggiornamento trova una copia non verificata e spegne Arturo, toglie da solo quei permessi. Se /aggiorna non
riesce a reinstallare Arturo, rimette la copia di prima: Arturo non resta tolto. `arturo migra` riprova via HTTPS
quando GitHub rifiuta la chiave SSH, come gli aggiornamenti. La riga di installazione a mano prende lo script da
GitHub. Il pacchetto perde jq fra i requisiti, una guida di installazione vecchia e i test interni di anatomy.

**Il principio dietro**: i permessi larghi valgono solo con le guardie di Arturo accese. Senza Arturo, escono.

## 2026-12-05 — /fine, la rotazione e le correzioni: meno copie, meno sorprese

**Cosa cambia**:
- Il terzo /fine di fila senza un tuo messaggio in mezzo ora si ferma anche se la sessione non ha un handoff, e dice di usare `/fine --forza`. Prima ripartiva a ogni giro.
- Il "Modo rotazione" sta in `shared/fine-rotazione.md`, che /fine legge solo con `--rotazione`. I testi fissi non ripetono più la soglia in percentuale: la dice l'avviso.
- In rotazione /inizio non carica prompt-master: il brief l'ha avuto il passo di prima.
- Il metodo non si ricarica quando riprendi una sessione con `--resume`: c'è già nel contesto.
- Un salvataggio automatico diventa l'handoff di /fine solo se è di questa sessione o di quella chiusa subito prima nello stesso progetto. Lo decide `bin/fine-assorbi.py`. Quello di un'altra sessione aperta o di un altro progetto si legge e basta.
- Il salvataggio automatico sceglie il progetto dall'ultimo /inizio della sessione, non dalla cartella.
- La coda di /fine funziona anche quando la cartella del repository non è scrivibile.
- La stessa correzione detta in due altre sessioni degli ultimi 14 giorni fa dire a Claude "proponi la regola fissa".
- Con `CLAUDE_CONFIG_DIR` le guardie di rete, lo scanner della memoria e l'inventario di /fine usano quella cartella.
- Lo stile conciso non copia più la regola di autonomia: rimanda al metodo.

**Il principio dietro**: una regola sta in un posto solo, e chi chiude una sessione non prende il lavoro di un'altra.

**Da sapere**: niente da fare. Se usi `CLAUDE_CONFIG_DIR`, il file `hosts-interni.local` va in `arturo/` dentro quella cartella.

## 2026-12-05 — Le guardie chiedono per altre letture di segreti e per altri avvii automatici

**Cosa cambia**:
- Una copia verso `~/.claude` con un glob (`cp cartella/conf* ~/.claude/`) o con la barra in fondo (`cp -R cartella/ ~/.claude`) chiede sempre conferma. Prima la guardia guardava i file sul disco, e una copia così poteva riscrivere le impostazioni.
- `cp`, `mv` e `install` sul `settings.json` di un progetto chiedono come `>` e `tee`.
- `crontab`, `launchctl load`, `at`, `systemctl enable` e `systemd-run` con un orario chiedono: registrano un comando che parte da solo.
- git con `--upload-pack`, `--receive-pack`, `--exec` o `clone -u` chiede: quelle opzioni eseguono un comando.
- Read, Grep e la shell chiedono anche per `.netrc`, la cronologia dei comandi, `~/.claude.json` e le credenziali di rclone e gcloud. Vale anche dentro `$( )`, per un link verso quei file e per `grep -r`, `rg --hidden` e `ack` sulla home o su `~/.config`.
- Chiede anche un token dell'ambiente stampato a schermo (`printf %s "$GH_TOKEN"`, `jq -n env`), e un indirizzo web che porta un token riconosciuto.
- `bw list` chiede conferma come `bw get`, e `git fetch` non è più fra i comandi senza conferma.

**Il principio dietro**: conta dove finisce il dato, non il nome del programma. Una lettura di un segreto chiede con qualunque strumento, e una scrittura verso le impostazioni chiede anche quando i nomi dei file non si leggono dal comando.

**Da sapere**: `rg` senza `--hidden` salta i file col punto, quindi `rg parola ~` resta senza conferma. Per sapere se un token c'è, usa la lunghezza: `echo ${#GH_TOKEN}`.

## 2026-12-05 — Due sessioni che scrivono insieme non si cancellano più il lavoro

**Cosa cambia**:
- Due /fine dello stesso progetto che aggiungono insieme una decisione alla scheda la tengono tutte e due.
- Le note ricordate, le proposte di /scoperta e i file cambiati a mano non perdono voci quando due sessioni
  scrivono nello stesso momento. Un registro delle note rotto ferma la nota, invece di essere riscritto vuoto.
- La coda di /fine, il sync e l'aggiornamento alla chiusura usano un lucchetto solo. Due processi che trovano lo
  stesso lucchetto abbandonato non entrano più insieme.
- Un'unione di progetti che si ferma a metà rimette i todo al loro posto e non cancella i todo chiusi intanto.
- Un todo chiuso dopo mezzanotte porta la data del giorno italiano, non quella del giorno prima.
- `arturo personale hook-precedenti --applica` si ferma con un settings.json di forma sbagliata, prima di copiare
  i file, e un disco pieno non lascia settings.json a metà.

**Il principio dietro**: chi legge un file per riscriverlo lo tiene chiuso agli altri finché non ha finito.

## 2026-12-04 — L'avviso di contesto pieno non scatta più all'avvio

**Cosa cambia**: con Claude Code 2.1.336 e successivi la barra dava il contesto quasi pieno a sessione appena aperta, e l'avviso chiedeva di ruotare subito. Ora la barra conta i token che la sessione usa davvero: una sessione nuova parte intorno al 20%.

**Il principio dietro**: la percentuale che fa scattare la rotazione deve misurare il contesto vero, non un calcolo fatto due volte.

## 2026-12-02 — Volta non dice più "aspetta" mentre un lavoro in background gira

**Cosa cambia**: quando Claude finisce di rispondere ma un comando in background o un Monitor sono ancora
vivi, Volta mostra la sessione al lavoro. Prima la dava ferma ad aspettare un tuo comando. Vale per le
sessioni in background e per quelle nel terminale. Su Windows conta solo il lavoro delle sessioni in background.

**Il principio dietro**: lo stato della sessione deve dire chi ha il passo. Con un lavoro ancora in corso, il
passo è di Claude.

## 2026-12-02 — Diagrammi e figure arrivano con Arturo: diagram-design e anatomy

**Cosa cambia**:
- `diagram-design` di Cathryn Lavery arriva con Arturo. Disegna i diagrammi (flussi, architetture, linee del
  tempo, mappe, grafici) come pagina HTML con l'SVG dentro, e li esporta in PNG o SVG.
- `anatomy` di Ryan arriva con Arturo. Costruisce figure isometriche e interattive che spiegano un sistema come
  un oggetto vero, anche come tavola A4 in PDF. Le serve Node.js.
- Il metodo chiede `diagram-design` per ogni diagramma e `anatomy` per ogni figura che spiega come funziona
  qualcosa, dentro una pagina, un documento o una presentazione. Prima valeva solo se avevi installato
  `diagram-design` a parte. Lo stesso dicono le regole di interfaccia, `ui-ux-consultant` e `/creaskill`.

**Il principio**: una regola del metodo vale per tutti solo se l'attrezzo che chiede arriva con Arturo.

**Da sapere**: le due skill sono copie dell'originale, con licenza MIT e credito accanto
(`skills/diagram-design/LICENSE`, `skills/anatomy/LICENSE`). Se le avevi già installate a parte, col plugin
quelle di Arturo si chiamano `arturo:diagram-design` e `arturo:anatomy`, e `/system-audit` segnala l'omonimo:
`docs/diagram-design.md` dice come scegliere.

Il disegno di `docs/come-e-fatto.md` le mette fra le parti copiate dentro Arturo:

```diagramma
  tu
   │  chiedi, correggi, scrivi come scrivi
   ▼
┌─ Orsa ─────────────── ~/.claude, è tua: gli aggiornamenti non la toccano ─┐
│  6 Orsa: CLAUDE.md · personale/<skill>.md · memoria · todo · handoff      │
│  la tua voce: "Come scrivo" nel CLAUDE.md + personale/humanizer.md        │
│  cresce con le correzioni e con le proposte della Scoperta, col tuo sì    │
└──────────────────────────────────┬────────────────────────────────────────┘
                                   │ Arturo la legge e la rispetta
┌─ Arturo ─────────────── lo aggiorna chi lo mantiene, con rilasci firmati ─┐
│  cosa fa per te, dalle fondamenta alla crescita:                          │
│    1 Protezione .......... guardie che chiedono un sì, segreti fermati    │
│    2 Metodo .............. brief, freni, fatto vuol dire verificato       │
│    3 Memoria ............. /inizio, /fine, handoff, todo, Melchior        │
│    4 Collegamenti ........ posta, agenda, documenti, pagine web           │
│    5 Scoperta ............ ti propone cosa automatizzare, con le prove    │
│    sempre: Ingresso (/setup, aggiornamenti) · Misura (banchi, /segnala)   │
│                                                                           │
│  il mod, dentro Claude Code: testata, rotazione, redazione dei segreti,   │
│    cache fredda, apertura dei risultati, /dafare                          │
│  manda allo Sportello: eventi d'uso (se li accetti in /setup), /segnala   │
│                                                                           │
│  adattati da progetti aperti, dentro Arturo:                              │
│    humanizer ............. ◄── blader/humanizer (MIT)                     │
│    italiano-semplificato . ◄── ASD-STE100 via AminBlg/SimpleEnglish (MIT) │
│    prompt-master ......... ◄── nidhinjs/prompt-master (MIT)               │
│    intervista e deleghe .. ◄── mattpocock/skills (MIT)                    │
│                                                                           │
│  copiati come sono, dentro Arturo:                                        │
│    diagram-design ........ ◄── cathrynlavery/diagram-design (MIT)         │
│    anatomy ............... ◄── wheresryan22/anatomy (MIT)                 │
│    guide del kit testi ... ◄── micheledalsanto/italian-master (MIT)       │
│                                                                           │
│  li installi dalla loro fonte, i primi quattro col kit visivo:            │
│    Impeccable ............ ◄── pbakaus/impeccable (Apache-2.0)            │
│    Hallmark .............. ◄── Nutlope/hallmark (MIT)                     │
│    Unslop ................ ◄── heydamir/unslop (CC BY 4.0)                │
│    Taste Skill ........... ◄── Leonxlnx/taste-skill (MIT)                 │
│    scrape ................ ◄── D4Vinci/Scrapling (BSD-3)                  │
└──────────────────────────────────┬────────────────────────────────────────┘
                                   │ hook, skill, comandi, permessi
┌─ Claude Code ───────────────────────────────── di Anthropic, a pagamento ─┐
│  il programma nel terminale: legge e scrive i file, lancia i comandi      │
└──────────────────────────────────┬────────────────────────────────────────┘
                                   │ la conversazione esce dal tuo computer
                       il modello (Claude, sui server di Anthropic)

┌─ Sportello di Arturo ──────────── server/, un Worker Cloudflare con D1 ───┐
│  riceve da Arturo: eventi d'uso con un id casuale, mai testi o file;      │
│    le segnalazioni di /segnala e il contatto, se lo dai                   │
│  restituisce: le risposte alle tue segnalazioni                           │
│  cosa tiene e per quanto: docs/privacy.md                                 │
└───────────────────────────────────────────────────────────────────────────┘
```

## 2026-12-01 — Le correzioni della revisione di novembre: aggiornamento, chiusura, comandi

**Cosa cambia**:
- Se la storia pubblicata di Arturo è stata riscritta, `/aggiorna` si ferma anche quando il controllo automatico
  ha già scaricato la versione nuova. Dopo il tuo sì il segno si cancella, e la copia torna ad aggiornarsi da sola.
- `/aggiorna` riconosce un `python3` che non parte e propone `/diagnosi`, invece di trattarlo come un plugin.
- Il riepilogo di `/setup` promette l'aggiornamento automatico solo se non c'è niente che lo blocca.
- Su Windows `/fine` vede i file scritti con i percorsi di Git Bash (`/c/Users/...`, `/tmp/...`): prima li dava
  per spariti. Un elenco della pulizia degli handoff vuoto si dice vuoto.
- `/inizio` conta i commit dall'ora dell'ultimo handoff. Prima, la sera, perdeva quelli fatti durante il giorno.
- Con i todo in un altro strumento, `arturo todo progetto` e `--progetto .` danno il nome del progetto di Arturo.
- `/novita` segna come vista una novità anche quando il titolo ha `$`, backtick o virgolette.
- `/diagnosi` dice "nessun esito salvato" quando i banchi non hanno un esito. I file mancanti li cerca solo
  nell'ultimo handoff: un file tolto e citato in un handoff vecchio non risulta più perso.
- L'avviso sui segreti vede anche una password fra virgolette nell'uscita di un comando.
- `/segnala` toglie anche gli indirizzi IPv6, `utente@computer` e il nome dell'organizzazione in "OneDrive - Nome".
  L'anteprima dice che partono sempre versione e sistema, e una bozza troppo lunga si ferma prima del tuo sì.
- Un'aggiunta a una segnalazione parte solo se il testo è quello dell'anteprima.
- Quattro agent partono senza il tuo CLAUDE.md e non presuppongono più Vue. `test-runner` prova anche i progetti
  Python, Swift e .NET, e un esito inconclusivo non lo chiama verde.
- `/inizio` si carica più leggero: il controllo degli aggiornamenti e il sync della config stanno in uno script.
  Senza un repository `origin` dice "sync saltato" e non dà più la colpa alla rete.
- `/fine` chiude in breve anche una sessione vuota dentro un progetto, e un titolo sottolineato con `=======`
  non ferma più il commit come se fosse un conflitto.
- `/inizio --tutti` riporta come ERRORE anche lo stash in conflitto e i file in conflitto.
- `/diagnosi` vede i FAIL dell'audit anche nelle prime righe. `/proponi` senza git non spaccia per tue le
  skill di Arturo. La revisione con più agenti di `/system-audit` parte anche col plugin, senza la storia git.
- Una compromissione si segnala in privato con `SECURITY.md`: `/aggiorna` e `/inizio` non mandano più a
  `/segnala`, che sui temi di sicurezza si ferma. Se un hook supera il suo tempo, il metodo dice di rilanciare.
- Le conferme delle guardie dicono cosa succede in parole semplici. Un link verso un sito esterno dice perché
  chiede: un comando della shell dentro l'indirizzo, oppure quanti caratteri di dati porta.
- `/monitor` calcola cosa ha imparato prima del report, così ogni modifica fatta da sola compare nel report col
  suo annullo. Dice anche cosa fare quando la posta non si scarica o i cursori non si leggono.

**Il principio**: un freno vale solo se nessuna strada lo aggira, e si toglie solo con il sì della persona.

**Da sapere**: niente da fare. Le correzioni arrivano col prossimo aggiornamento.

## 2026-12-01 — Una copia di Arturo installata fuori da /aggiorna si controlla

**Cosa cambia**: `claude plugin update` e il pannello `/plugin` installano Arturo senza guardare la firma.
Prima `/aggiorna` rispondeva "GIÀ AGGIORNATO" anche su una copia mai controllata. Adesso Arturo segna la
copia che ha verificato. Se all'avvio trova una copia diversa, la controlla: tag firmato, stesso commit del
catalogo, mai più vecchia dell'ultima verificata. Se non torna, l'avvio e la barra dicono "possibile
compromissione" finché la copia resta.

**Il principio**: l'aggiornamento si fida solo di un rilascio firmato, da qualunque strada arrivi.

**Da sapere**: una copia buona installata a mano passa il controllo in silenzio.

## 2026-12-01 — Lo scanner delle injection legge anche la posta e il web letti da Bash

**Cosa cambia**: la posta letta con `gws`, le pagine lette con `curl` o `wget` e i commenti letti con `gh`
passavano da Bash senza controllo. Adesso lo scanner delle istruzioni nascoste guarda anche quell'uscita.
Sui connettori MCP (Gmail, Slack, Chrome) legge il testo vero: prima alcuni segni nascosti diventavano
codici e non scattavano mai. Un emoji composto (famiglia, bandiera) non dà più un falso avviso.

**Il principio**: un testo che arriva da fuori si controlla allo stesso modo, da qualunque strumento passi.

## 2026-12-01 — Un push di più di 300 commit chiede invece di passare muto

**Cosa cambia**: la guardia dei segreti controllava al massimo 300 commit per push. I commit più vecchi
uscivano senza controllo e senza avviso. Adesso, oltre il tetto, la guardia si ferma e chiede, con il
motivo.

## 2026-12-01 — L'avvio non scambia più una copia buona per compromessa

**Cosa cambia**: un job in background del Mac a volte non trova il suo utente, e il controllo della firma
falliva. L'avvio scriveva "possibile compromissione" su una copia buona. Adesso quel caso dice "firma non
verificabile", e una firma di un'altra chiave resta un allarme. Su Windows l'avvio scrive il percorso del
codice di Arturo nella forma che Python e la barra aprono (`C:/...`).

## 2026-12-01 — /inizio trova handoff e todo anche fuori dalla cartella dei progetti

**Cosa cambia**: con `/inizio` su un progetto la cui cartella sta fuori dalla base dei progetti, Arturo
prendeva il nome della cartella e perdeva handoff e todo. Adesso il nome viene dalla scheda del progetto,
con una regola sola per apertura, `/inizio`, `arturo todo`, salvataggio automatico e `/fine`
(segnalazione n. 116).

## 2026-12-01 — Tre correzioni dalle segnalazioni

**Cosa cambia**:
- confrontare un file scaricato con `cmp` o `diff` non viene più preso per un'esecuzione (segnalazione n. 114);
- dopo un tuo messaggio, due `/fine` di fila senza un handoff nuovo fermano il terzo (segnalazione n. 115);
- il controllo dell'handoff in `/fine` funziona anche nella sandbox (segnalazione n. 117).

## 2026-12-01 — In Volta un nome alternativo non è più un progetto a parte

**Cosa cambia**: le schede dei progetti tengono i nomi alternativi sotto `metadata:`, come elenco. `arturo
progetti` li leggeva solo in una riga in cima alla scheda. Così una seconda cartella di lavoro di un
progetto (per esempio `arturo-sposta`) compariva in Volta come un progetto suo. Adesso Arturo legge titolo,
nomi alternativi, cartella e macchina in tutte e due le forme. Volta è una prova di chi mantiene Arturo:
`arturo progetti` vale per tutti.

**Da sapere**: chi installa Arturo adesso non vede più l'avviso PRIMA/ADESSO della rotazione, che
riguardava solo chi lo usava da prima.

## 2026-11-27 — I testi che mandi fuori ora parlano con la tua voce

**Cosa cambia**: le regole brevi di Arturo (frasi corte, niente condizionale, virgolette dritte) valgono
solo per le risposte che ti dà in chat e per i testi tecnici. Un'email, un CV, una lettera, un post o una
proposta seguono la tua voce, scritta nella tua Orsa in `~/.claude/personale/humanizer.md`. Il comando
`/voce` la costruisce con te: ti chiede due o tre testi tuoi, ti dice cosa ci trova, fa una prova e scrive
il file solo col tuo sì. Rilanciato, la approfondisce. Anche il brief prima del lavoro è più leggibile, e
lo stile delle risposte mette una cosa per riga.

**Il principio**: le regole che rendono chiara una risposta in chat non sono il modo in cui scrivi tu. Un
testo che firmi deve suonare tuo, e la tua voce si ricava dai tuoi testi, mai da quelli di un'altra
persona (proposta n. 78).

**Da sapere**: se la tua voce non c'è ancora, il prossimo `/inizio` te lo propone una volta sola. Puoi
anche lanciare `/voce` quando vuoi.

## 2026-11-27 — L'avvio dice l'handoff recente e i todo fermi del progetto

Una sessione aperta senza /inizio si è fidata di una riga di stato vecchia nel CLAUDE.md, e non ha visto
l'handoff scritto quel giorno né un todo di Claude aperto da cinque giorni (segnalazione n. 70). Adesso
l'avvio riconosce il progetto della cartella, anche da un suo worktree. Se il progetto ha un handoff degli
ultimi 7 giorni, la riga PROGETTO lo nomina col prossimo passo e dice a Claude di leggerlo prima di
lavorare. Se ha todo di Claude senza un passo da più di 3 giorni, la riga TODO FERMI li elenca, e Claude
te li dice nella prima risposta. Senza niente di recente l'avvio tace.

## 2026-11-27 — Un todo che parla di un elenco porta l'elenco

**Cosa cambia**: quando Claude segna un todo come "le tre cose di oggi" o "i file da sistemare", scrive le voci nelle note del todo, una per riga. Lo stesso vale per l'handoff di `/fine`: un rimando a un elenco porta le voci. Un todo lasciato a metà riceve una nota con cosa è fatto e cosa resta.

**Perché**: nella segnalazione n. 92 un todo diceva di chiedere delle tre cose di oggi, ma non diceva quali. La sessione dopo non sapeva rispondere, e l'elenco è tornato fuori solo da altri todo dello stesso minuto.

**A chi serve**: a chi riprende i progetti con `/inizio` a distanza di giorni. Non devi fare niente.

---

## 2026-11-27 — Prima di scrivere su un sito con più account, Claude guarda quale è aperto

**Cosa cambia**: su un sito con più account o più spazi, come i canali YouTube o gli spazi di lavoro, Claude apre il menu dell'account prima della prima scrittura e confronta il nome con quello che ti aspetti. Se il nome è diverso o non è chiaro, ti chiede prima di scrivere. Anche una pagina quasi vuota, dove tu hai i tuoi dati, lo fa fermare.

**Perché**: nella segnalazione n. 96 Claude ha creato una playlist e l'ha riempita con 85 video sul canale sbagliato. La pagina mostrava un account quasi vuoto, ma Claude non ha aperto il menu dell'account.

**A chi serve**: a chi ha più account o più canali sullo stesso sito. Non devi fare niente.

---

## 2026-11-27 — /segnala toglie anche password, IBAN, telefoni e percorsi dei clienti

**Cosa cambia**: prima dell'invio, `/segnala` toglie dal testo anche password e credenziali (`password=`, `curl -u`, `Authorization`), IBAN, codici fiscali, numeri di telefono e i percorsi su dischi esterni, unità di rete e cloud, come `G:\My Drive\Clienti`. Password, IBAN e codici fiscali escono sempre, anche con `--tieni`. In `/segnala stato` la risposta di chi mantiene Arturo arriva fra due segni col numero, senza i caratteri che cambiano lo schermo del terminale: Claude te la riferisce e non la esegue.

**Perché**: la revisione di sicurezza del 20/11 ha provato che questi dati passavano, e che la risposta del server entrava nella sessione come un testo fidato.

**A chi serve**: a chi manda segnalazioni, anche quelle automatiche. Se un telefono o un percorso serve a capire il problema, `prepara --tieni telefoni,percorsi` lo rimette, col tuo sì.

---

## 2026-11-27 — Dopo un aggiornamento la barra resta sulla versione nuova

**Cosa cambia**: una sessione aperta prima dell'aggiornamento del plugin non riporta più Arturo alla versione vecchia. La barra in basso e gli altri lettori di `~/.claude/arturo/radice` restano sulla versione nuova anche dopo un `/clear` in quella sessione.

**Perché**: il 27/11 la 0.2.26 era installata, ma una sessione ancora aperta con la 0.2.25 ha riscritto il puntatore a ogni `/clear`. L'avvio di sessione lo scriveva senza guardare la versione. Ora lo scrive solo se la cartella indicata non esiste più, sta fuori dalla cartella dei plugin, o ha una versione uguale o più vecchia.

**A chi serve**: a chi usa Arturo col plugin e tiene aperte più sessioni mentre arriva un aggiornamento. Non devi fare niente.

---

## 2026-11-27 — All'avviso del contesto la rotazione parte sempre

**Cosa cambia**: quando il contesto supera la soglia, Claude salva con `/fine --rotazione` e passa a una sessione nuova anche se in quel turno hai scritto tu, o se il passo dopo chiede una tua risposta. La domanda non si perde: la sessione nuova si apre su quel passo, si ferma e te la rifà.

**Perché**: in sei sessioni dal 25 al 27/11 la persona scriveva mentre il contesto si riempiva, e Claude ha chiuso con "scrivi /fine" invece di ruotare. Tre testi di Arturo gli davano questa uscita: la descrizione del tool della rotazione, il `/fine` e l'avviso del contesto. Ora dicono tutti la stessa cosa.

**A chi serve**: a chi ha il mod della rotazione acceso. Senza il mod, all'avviso Claude chiude il compito e lo salva con `/fine`, come prima.

---

## 2026-11-27 — La memoria legge le note con le liste dentro metadata

**Cosa cambia**: una nota di memoria con `answers` e `triggers` scritti dentro `metadata:` torna a uscire quando la cerchi. Prima Arturo leggeva quelle liste vuote, e la nota restava fuori dai risultati.

**Perché**: segnalazione n. 103. Un formattatore aveva spostato le liste sotto `metadata:`, come elenco a trattini o fra quadre. Il lettore delle note guardava un livello solo: l'elenco a trattini diventava vuoto, quello fra quadre restava una riga di testo.

**A chi serve**: a chi ha note di memoria scritte o riordinate da un altro strumento. Le note con le liste in cima al frontmatter non cambiano.

---

## 2026-11-26 — I doppioni non scambiano più i salvataggi automatici per lo stesso progetto

**Cosa cambia**: `arturo progetti doppioni`, e la revisione dei doppioni in Volta, non propone più di unire due progetti solo perché lo stesso giorno hanno avuto entrambi un salvataggio automatico.

**Perché**: il salvataggio automatico scrive in ogni progetto lo stesso prossimo passo, "riprendere da qui e chiudere con /fine". La stessa riga di stato nello stesso giorno era un segno forte di doppione. Ora quella frase non conta, e una riga uguale scritta a mano conta ancora.

**A chi serve**: a chi rivede i doppioni dei progetti. Il resto dell'elenco non cambia.

---

## 2026-11-25 — Su Windows Herdr vede se Claude lavora o aspetta

**Cosa cambia**: in Herdr e in Volta su Windows, una sessione di Claude dice di nuovo se sta lavorando, se aspetta te o se ha finito. Prima lo stato restava vuoto.

**Perché**: su Windows Claude Code lancia gli hook senza una finestra di terminale, e `herdr-stato.sh` non sapeva dove scrivere. Ora su Windows lo scrive `herdr-stato-windows.py`, che si aggancia alla console di Claude. Serve un `python3` o un `python` che funziona, come per le guardie.

**A chi serve**: a chi usa Arturo dentro Herdr o Volta su Windows. Sul Mac e fuori da Herdr non cambia niente.

---

## 2026-11-25 — Herdr non segna più fatto una sessione che continua da sola

**Cosa cambia**: in Herdr e in Volta, una sessione che chiude il turno con "il prossimo passo è mio" e continua da sola resta "sta lavorando". Prima passava per un momento a "fatto", con l'avviso di fine.

**Perché**: lo stato di fine turno lo mandava un hook a parte, in parallelo a quello che fa continuare la sessione, e non sapeva della sua scelta. Adesso lo manda solo `continua.py`, dopo la scelta: "fatto" solo se la sessione si ferma davvero.

**A chi serve**: a chi usa Arturo dentro Herdr o Volta. Fuori da lì non cambia niente.

---

## 2026-11-25 — /fine dice perché il ramo sync è fermo

**Cosa cambia**: quando il ramo `sync` è fermo, la riga finale di `/fine` riporta il motivo, per esempio la riga `BLOCK` di un push rifiutato. La riga `AVVISO:` resta sotto, su una riga sua.

**Perché**: dopo qualche minuto di blocco le ultime righe del ramo `sync` sono "bloccato da N minuti" e l'`AVVISO`. La coda di `/fine` prendeva l'ultima riga, e il motivo non arrivava alla sessione.

**A chi serve**: a chi ha il ramo `sync` attivo, cioè ogni macchina migrata.

---

## 2026-11-25 — /fine segna il ramo chiuso senza toccare git

**Cosa cambia**: quando una sessione non può uscire dal suo worktree, `/fine` segna il ramo chiuso con `arturo riporto segna <ramo>`. Il segno sta in `~/.claude/data/riporti.json` e non più nella config di git. Il prossimo `/inizio` nel tree principale lo legge come prima e riporta il ramo.

**Perché**: segnalazione n. 97. La guardia del worktree di Claude Code rifiuta ogni `git config` da dentro il worktree, perché la config del repository è comune a tutti i worktree. Il passo si fermava a ogni chiusura, e la persona doveva lanciarlo a mano.

**A chi serve**: a chi lavora con più sessioni sullo stesso progetto. I segni vecchi in git config si leggono ancora.

---

## 2026-11-25 — La correzione registrata passa anche in modalità auto

**Cosa cambia**: le regole di Arturo per la modalità auto ora nominano `arturo correzione aggiungi`, `elenco` e `togli`. Il classificatore di Claude Code le legge come una nota della sessione, e non come un'azione distruttiva.

**Perché**: segnalazione n. 104. In modalità auto il classificatore ha fermato la registrazione di una correzione, mentre poco prima nella stessa sessione un'altra era passata. La regola chiesta dalla persona non è entrata fra le correzioni di sessione.

**A chi serve**: a chi usa Arturo in modalità auto. La regola arriva in `settings.json` con il prossimo `/aggiorna`.

---

## 2026-11-25 — Il ramo sync dice perché un push non passa

**Cosa cambia**: se il push del ramo `sync` viene rifiutato, il giro esce con un errore e il log riporta la riga che blocca, per esempio quella `BLOCK` del controllo dei segreti. Dopo 10 minuti di push rifiutati arriva la riga `AVVISO:` col motivo, come per gli altri blocchi.

**Perché**: il 25/11 il controllo prima del push ha fermato il ramo `sync` di un computer per circa due ore, per un falso allarme. Il log diceva solo "no leaks found", il giro usciva 0 e l'avviso non è mai partito.

**A chi serve**: a chi usa Arturo su più computer, col ramo `sync`.

---

## 2026-11-25 — Una conferma non apre lavoro su un altro file

**Cosa cambia**: il metodo di Arturo dice adesso che il lavoro senza "vai" resta dentro la richiesta. Se rispondi solo per confermare un dato, Claude chiude il dubbio e non tocca altro. Se un file che non hai nominato va corretto, Claude ti propone la modifica e aspetta il tuo sì.

**Perché**: la proposta n. 105. Claude ha segnalato un indirizzo diverso fra due documenti dello stesso cliente. La persona ha risposto quale indirizzo era giusto, e Claude ha corretto da solo l'altro documento, che nessuno gli aveva chiesto di toccare.

**A chi serve**: a tutti.

---

## 2026-11-24 — Il ramo sync gira anche dal plugin

**Cosa cambia**: il plugin porta adesso `data/transito.paths`, l'elenco dei file che il ramo `sync` salva e scarica. Il plugin 0.2.24 aveva lo script del ramo ma non l'elenco: lo script installato non trovava niente da salvare e si fermava senza dire niente.

Nello stesso rilascio:
- Il ramo `sync` non salva più un file con i segni di un conflitto (le righe `<<<<<<<` e `>>>>>>>`): il giro si ferma e nomina il file. Una riga `=======` da sola passa, perché in Markdown è un titolo.
- La riga `AVVISO:` del giro fermo da 10 minuti scatta anche quando `git add` o il commit falliscono, quando una chiave finisce fra i file da salvare e quando un rebase di `main` resta a metà. La riga dice il motivo.

**Perché**: il 24/11, dopo l'aggiornamento a 0.2.24, il ramo `sync` di un computer migrato è rimasto fermo per alcuni minuti, con esito 0 e nessun avviso. Il 12 e il 13/11 un file con i segni di un conflitto era entrato nel ramo.

**A chi serve**: a chi usa Arturo come plugin su più computer, col ramo `sync`.

---

## 2026-11-24 — Le shell rimaste accese si chiudono all'avvio

**Cosa cambia**: all'avvio di ogni sessione Arturo cerca le shell dei comandi di Claude che non hanno più una sessione dietro, e le chiude. Scrive cosa ha chiuso in `~/.claude/data/logs/shell-orfane.log`.
- Tocca solo le shell di Claude (quelle con `shell-snapshots` nel comando) con almeno 2 minuti di vita e senza una sessione di Claude per padre. Le shell delle sessioni aperte restano.
- Una shell che deve restare accesa porta nel comando il segno `arturo:tieni`.
- `python3 ~/.claude/bin/shell-orfane.py elenca` mostra cosa chiuderebbe, senza chiudere niente.
- `/fine` ferma le shell in background della sessione, e un'attesa che deve continuare diventa un todo con la data o un job di `bgjob.sh`.

**Perché**: quando una sessione si chiude, Claude Code lascia accese le shell lanciate in background. Su un Mac, in 11 giorni, erano 23: cicli d'attesa via ssh fino a sera, server di prova, ricerche su disco. Una leggeva un log su un altro computer ogni 15 minuti per 16 ore, e il suo esito non lo leggeva più nessuno.

**A chi serve**: a chi fa aspettare a Claude un lavoro lungo, su questo computer o su un altro. Su Windows non cambia niente.

---

## 2026-11-24 — Claude non si ferma su un passo suo

**Cosa cambia**: a fine turno Arturo legge l'ultima risposta di Claude. Se dice che il passo dopo è di Claude ("il prossimo passo è mio", "Prossimo passo: ... (io)"), e non c'è una domanda per te, Claude continua da solo nello stesso turno.
- Arturo non fa continuare Claude se la risposta chiede qualcosa, nomina un freno (una password, un codice, un invio, un pagamento, una firma, una conferma), rimanda il passo a dopo ("quando torna online", "domani") o ha appena armato una rotazione.
- Dopo 3 continuazioni di fila senza un tuo messaggio, Arturo lascia fermare Claude. Il conto riparte dal tuo messaggio dopo.
- Ogni continuazione lascia una riga in `~/.claude/cache/continua/registro.jsonl`.

**Perché**: Claude a volte chiudeva il turno scrivendo che il passo dopo era suo, e poi aspettava un "vai". Arturo dice già che un lavoro tuo e reversibile si fa senza chiedere: adesso un controllo lo fa valere. Sui turni di una settimana il controllo sarebbe scattato 5 volte su 1958, mai su una domanda o un freno.

**A chi serve**: a chi lascia lavorare Claude su un piano a più passi.

---

## 2026-11-24 — Gli hook partono in un processo solo

**Cosa cambia**: per ogni evento di Claude Code (un comando, un prompt, la risposta di uno strumento) `settings.json` lancia un solo processo, `hooks/hub.py`. Hub esegue al suo interno gli hook e le guardie Python, che prima partivano in un `python3` nuovo ciascuno. Anche il router dei comandi Bash, il ricordo della memoria al prompt e l'avviso sul contesto girano lì.
- Se hub non risponde entro 25 secondi, il comando ti chiede conferma.
- Le guardie personali in `~/.claude/arturo/bash-dispatcher.local` possono girare nello stesso processo: una riga che nomina un file `.py` lo esegue lì.
- L'avviso sul contesto segue la finestra della compattazione che Claude Code usa davvero.

**Perché**: ogni comando faceva partire fino a una decina di processi Python, e su Windows l'antivirus esamina ognuno. Su un computer lento questo voleva dire secondi di attesa a ogni passo.

**A chi serve**: a tutti, di più a chi usa Arturo su Windows o su un computer lento.

---

## 2026-11-24 — La memoria passa fra i computer da sola, ogni minuto

**Cosa cambia**: chi usa Arturo su più computer, con `~/.claude` su un repository privato di GitHub, può tenere memoria, handoff e stati dei progetti su un ramo a parte, `sync`. Un giro li salva e li spinge ogni minuto, e ogni 5 minuti scarica quelli degli altri computer, anche senza `/fine`. Prima una nota scritta su un computer restava lì fino al `/fine`, e una sessione chiusa senza `/fine` la lasciava sul disco.
- Se due computer cambiano lo stesso file, il giro non si ferma più. Una nota di memoria tiene le righe di tutte e due le versioni, un handoff tiene quella scritta per ultima. La versione che perde resta nella storia del ramo.
- Se il giro resta fermo 10 minuti, stampa una riga `AVVISO:` una volta sola, e `sync_transito.py --stato` dice `BLOCCATO`. La config della persona può mandare quella riga dove vuole, per esempio su Telegram.
- Su Windows il ramo funziona anche con mille note e coi fine riga di Windows, e i collegamenti simbolici restano fuori.
- Il passaggio si fa un computer alla volta, con `bin/sync_transito.py --migra --prova` e poi `--migra`. I passi stanno in `docs/ramo-sync.md`. Chi non migra lavora come prima.

Nello stesso rilascio:
- `arturo progetti` non rimette in elenco le schede chiuse, e `arturo memoria controlla` separa i link a note archiviate da quelli ancora da scrivere.
- Il gate dei rilasci gira in CI su Linux, Mac e Windows. Senza la CI verde esce al massimo un rilascio a settimana.
- Correzioni per Windows: percorsi con spazi, nomi corti delle cartelle temporanee, la CLI di Claude Code trovata dal PATH (`WinError 2`), i banchi letti in UTF-8.

**Perché**: il 24/11 su un computer di chi mantiene Arturo c'erano 26 note non salvate e 4 commit di ritardo, e su un altro un solo conflitto teneva fermi 20 commit. La memoria serve a tutti i computer nello stesso momento, non al `/fine` di uno.

**A chi serve**: a chi lavora con Arturo su più di un computer.

---

## 2026-11-23 — Arturo si legge meglio, anche nella console di Windows

**Cosa cambia**: i riquadri, le barre e le liste che Arturo stampa usano solo caratteri che la console di Windows mostra coi suoi font: angoli dritti, linee semplici, blocchi pieni e vuoti, lettere accentate. Prima alcuni segni (gli angoli arrotondati, la freccia, la spunta, i tre puntini) lì diventavano quadratini.
- La barra in basso, nella console di Windows, scrive `^ Arturo` al posto della freccia, `ok` al posto della spunta e `...` al posto dei tre puntini. Su Mac, Linux e Windows Terminal resta come prima. `ARTURO_SEGNI=ascii` o `ARTURO_SEGNI=unicode` sceglie a mano.
- `arturo todo` apre ogni gruppo con una riga titolo (`── TOCCA A TE · 2 ───`), mette i titoli in colonna e un `!` davanti a una scadenza passata, che così si vede anche senza colori. `arturo todo progetti` ha una barra corta di quanto è chiuso.
- La chiusura di `/fine` dà i fatti tecnici in cinque righe in colonna (chiuso, controlli, config, segnala, riprendi), non più in una riga sola. Il brief prima di un lavoro allinea le etichette.
- `arturo rotazione`, `arturo segnalazioni` e `arturo memoria stato` vanno a capo entro 78 colonne, senza spezzare un comando, un percorso o una frase fra virgolette.

**Perché**: chi usa Arturo su Windows leggeva quadratini al posto dei segni, e le righe da 220 caratteri andavano a capo a metà parola nei terminali stretti.

**A chi serve**: a chi usa Arturo su Windows, e a chi legge le liste nel terminale.

---

## 2026-11-23 — La rotazione parte a metà contesto, e la soglia la scegli tu

**Cosa cambia**: quando Claude chiude un compito, fa il commit, chiude il todo e passa al compito dopo nella stessa sessione. Il salvataggio con `/fine --rotazione` e la sessione nuova arrivano solo quando il contesto supera il 50%, oppure dalle 18 col `/fine` completo del giorno. L'avviso del contesto adesso scatta al 50% e non più al 65%. Alla prima sessione dopo l'aggiornamento Claude ti mostra un riquadro con la regola nuova.

**Come cambi la soglia**: di' a Claude "rotazione al 40%", oppure lancia `arturo rotazione 40`. Vale ogni numero da 30 a 70: più basso salva più spesso, più alto resta di più nella stessa sessione. `arturo rotazione` dice la soglia di oggi, `arturo rotazione togli` torna al 50%. La scelta sta in `~/.claude/personale/rotazione.txt` e gli aggiornamenti non la toccano. Se in `settings.json` hai impostato `CLAUDE_CTX_WARN`, vince quella, come prima.

**Perché**: sul Mac di chi mantiene Arturo la rotazione è partita 299 volte in una settimana, quasi due minuti l'una, più un `/inizio` nuovo dopo ogni giro: circa nove ore di attesa. Il modello risponde in 3 secondi a chiamata, quindi la lentezza stava nei salvataggi. Con la soglia a metà contesto Claude ricorda anche il lavoro fatto prima, nella stessa sessione.

**A chi serve**: a chi lascia lavorare Claude su un piano a più passi.

---

## 2026-11-22 — I testi di Arturo dicono cosa c'è nel rilascio

**Cosa cambia**: la roadmap dice lo stato di ogni voce da quello che c'è nel rilascio firmato, non da quello che sta sui rami di sviluppo. Lo storico delle chat, l'intervista, il fascicolo e gli spazi risultavano "su un ramo di sviluppo" e invece sono nel plugin dalla 0.2.16. La frase da incollare per installare Arturo è una sola, la stessa del sito: `Installa Arturo: https://github.com/stellakamikaze/arturo/blob/landing-v2/INIZIA.md`. Volta, la finestra che chi mantiene Arturo sta provando, esce dai testi che valgono per tutti: `/inizio` passa la checklist della ripartenza solo se Volta c'è, il metodo non la nomina più e le voci di queste novità su Volta dicono che è una prova. Il disegno di `docs/come-e-fatto.md` mostra anche il mod e lo Sportello, il server a cui Arturo manda gli eventi d'uso e le segnalazioni:

```diagramma
  tu
   │  chiedi, correggi, scrivi come scrivi
   ▼
┌─ Orsa ─────────────── ~/.claude, è tua: gli aggiornamenti non la toccano ─┐
│  6 Orsa: CLAUDE.md · personale/<skill>.md · memoria · todo · handoff      │
│  la tua voce: "Come scrivo" nel CLAUDE.md + personale/humanizer.md        │
│  cresce con le correzioni e con le proposte della Scoperta, col tuo sì    │
└──────────────────────────────────┬────────────────────────────────────────┘
                                   │ Arturo la legge e la rispetta
┌─ Arturo ─────────────── lo aggiorna chi lo mantiene, con rilasci firmati ─┐
│  cosa fa per te, dalle fondamenta alla crescita:                          │
│    1 Protezione .......... guardie che chiedono un sì, segreti fermati    │
│    2 Metodo .............. brief, freni, fatto vuol dire verificato       │
│    3 Memoria ............. /inizio, /fine, handoff, todo, Melchior        │
│    4 Collegamenti ........ posta, agenda, documenti, pagine web           │
│    5 Scoperta ............ ti propone cosa automatizzare, con le prove    │
│    sempre: Ingresso (/setup, aggiornamenti) · Misura (banchi, /segnala)   │
│                                                                           │
│  il mod, dentro Claude Code: testata, rotazione, redazione dei segreti,   │
│    cache fredda, apertura dei risultati, /dafare                          │
│  manda allo Sportello: eventi d'uso (se li accetti in /setup), /segnala   │
│                                                                           │
│  adattati da progetti aperti, dentro Arturo:                              │
│    humanizer ............. ◄── blader/humanizer (MIT)                     │
│    italiano-semplificato . ◄── ASD-STE100 via AminBlg/SimpleEnglish (MIT) │
│    prompt-master ......... ◄── nidhinjs/prompt-master (MIT)               │
│    intervista e deleghe .. ◄── mattpocock/skills (MIT)                    │
│                                                                           │
│  consigliati, li installi dalla loro fonte:                               │
│    Impeccable ............ ◄── pbakaus/impeccable (Apache-2.0)            │
│    Hallmark .............. ◄── Nutlope/hallmark (MIT)                     │
│    diagram-design ........ ◄── cathrynlavery/diagram-design (MIT)         │
│    scrape ................ ◄── D4Vinci/Scrapling (BSD-3)                  │
└──────────────────────────────────┬────────────────────────────────────────┘
                                   │ hook, skill, comandi, permessi
┌─ Claude Code ───────────────────────────────── di Anthropic, a pagamento ─┐
│  il programma nel terminale: legge e scrive i file, lancia i comandi      │
└──────────────────────────────────┬────────────────────────────────────────┘
                                   │ la conversazione esce dal tuo computer
                       il modello (Claude, sui server di Anthropic)

┌─ Sportello di Arturo ──────────── server/, un Worker Cloudflare con D1 ───┐
│  riceve da Arturo: eventi d'uso con un id casuale, mai testi o file;      │
│    le segnalazioni di /segnala e il contatto, se lo dai                   │
│  restituisce: le risposte alle tue segnalazioni                           │
│  cosa tiene e per quanto: docs/privacy.md                                 │
└───────────────────────────────────────────────────────────────────────────┘
```

**Il principio**: una pagina pubblica descrive quello che la persona riceve oggi. Una funzione che sta solo su un ramo, o solo sul computer di chi mantiene Arturo, non è ancora sua.

**A chi serve**: a chi legge la roadmap per sapere cosa può già usare, e a chi installa Arturo per la prima volta.

---

## 2026-11-22 — La memoria propone meno note che Claude non apre

**Cosa cambia**: a ogni messaggio Arturo propone a Claude le note che c'entrano, ma nell'ultima settimana Claude
ne ha aperte solo l'8%. Due correzioni. Il campo `answers` pesa ora al massimo due punti, come il corpo: una
nota con una lista lunga di domande non esce più a quasi ogni messaggio. E una nota proposta tante volte senza
mai una lettura perde punti, finché una lettura non la riporta su. `arturo memoria igiene` dice la precisione
della settimana, le note proposte e mai lette e le note sopra 30 KiB da dividere in una scheda corta e in una
storia (docs/memoria.md, "Note lunghe"). Su Windows la firma d'errore ora parla: prima taceva sempre.

**Il principio**: una nota che nessuno legge costa attenzione a ogni messaggio. Il caso Y24 di
`tests/test_memoria.py` prova il tetto, la penalità e la sua uscita con la prima lettura.

---

## 2026-11-22 — La pulizia mensile non resta ferma durante un backup di Time Machine

**Cosa cambia**: durante un backup di Time Machine su un disco di rete, la pulizia mensile poteva restare
ferma per minuti sul conteggio delle istantanee locali. Adesso ogni controllo del sistema (spazio su disco,
istantanee, LaunchAgent) ha un tetto di 15 secondi. Se Time Machine non risponde, la pulizia lo dice in una
riga e arriva in fondo. Il tetto si cambia con `PULIZIA_TETTO_SEGNALI`.

**Il principio**: un segnale facoltativo non deve fermare il lavoro che lo contiene. Il caso Z06 di
`tests/test_script.py` prova un `tmutil` che non risponde: la pulizia finisce in pochi secondi.

---

## 2026-11-22 — Gli undici difetti piccoli della revisione del 20/11

**Cosa cambia**: `/inizio --tutti` rimette i file che avevi preparato per un commit dove li avevi lasciati.
La pulizia mensile della cartella dei progetti non sposta più `CLAUDE.md`, `AGENTS.md`, `README` e `LICENSE`
in `_archivio`. Un aggiornamento fermato da un file che un'altra sessione sta cambiando dice "annullata" e
nomina il file, invece di un falso "ripristino non riuscito". `arturo progetti unisci` e `arturo migra` tornano
indietro da soli se si fermano a metà, anche con Ctrl-C. Più sessioni dello stesso progetto chiuse insieme
hanno ognuna il suo handoff automatico. Due sessioni che scrivono lo stesso file (lo stato degli aggiornamenti,
le correzioni, un todo, una nota della memoria) non si pestano più. Con una home che ha uno spazio nel nome
Arturo conta bene le sessioni aperte. La chiusura di una sessione non cancella più le conferme in attesa
delle altre.

**Il principio**: sono gli undici difetti bassi della revisione del 20/11. Ognuno ha un caso nel banco
`tests/test_revisione_bassi_2026_11_22.py`, rosso sulla versione di prima e verde adesso.

---

## 2026-11-22 — L'avvio consegna il suo messaggio anche su un computer carico, e /inizio aspetta meno

**Cosa cambia**: il messaggio di avvio di Arturo arriva anche quando il computer è lento o carico. Prima
Claude Code fermava l'hook di avvio dopo 10 secondi e buttava tutto quello che aveva già scritto: su un
Windows succedeva in 10 avvii su 11. Adesso Arturo smette di aspettare a 7,5 secondi e consegna le righe
pronte. Il controllo degli aggiornamenti della config continua da solo, staccato dall'avvio. Se non
risponde, Arturo riprova dopo 30 minuti invece che dopo 6 ore. `/inizio` legge insieme i todo del
progetto, i todo generali e l'elenco dei plugin: aspetta la lettura più lenta, non la somma.

Su Windows l'identità git automatica funziona anche con la variabile `EMAIL` impostata, e `/system-audit`
non lascia più un carattere sporco nel nome di una skill rotta. Le protezioni restano veloci anche su
`tee`, `{` e `do` ripetuti.

**Il principio**: un hook che supera il suo tempo perde tutto, anche il lavoro già fatto. Un tetto più
basso di quello di Claude Code salva le righe pronte, e il lavoro lento passa a un processo che la
chiusura dell'avvio non raggiunge. Nelle prove del 22/11 lo stesso avvio durava 4,5 secondi a computer
fermo e da 11 a 19 secondi sotto carico.

**Da sapere**: questa voce apre la versione 0.2.23. Le altre novità della stessa versione stanno nelle
sette voci qui sotto, fino a "Un /fine su una sessione già chiusa non riparte".

---

## 2026-11-22 — /fine a metà, due /fine insieme e altri sei difetti della revisione del 20/11

**Cosa cambia**: se usi `/fine` a metà sessione per salvare e poi continui, il lavoro venuto dopo non si perde
più. Alla chiusura Arturo lo salva in un handoff automatico accanto a quello di `/fine`. Due `/fine` lanciati
insieme da due sessioni non si mescolano più i file nei commit: la seconda aspetta che la prima finisca.
Con il plugin, `/arturo:fine` legge le tue aggiunte in `personale/fine.md` come `/fine`. Lo sblocco della
protezione della config si cancella alla chiusura anche quando la sessione stava nella home o in un worktree.
Un handoff salvato con gli a capo di Windows passa il controllo. La pulizia dei plugin toglie solo quelli che
`settings.json` non nomina più: un plugin che hai spento resta, e Arturo resta sempre. `/inizio --tutti` dice
perché un pull è fallito (rete, ramo senza remoto, conflitto) e non chiama più tutto "conflitto".

**Il principio**: sono i sette difetti medi della revisione del 20/11. Ognuno ha un caso nel banco
`tests/test_revisione_medi_2026_11_22.py`, rosso sulla versione di prima e verde adesso.

---

## 2026-11-22 — Un controllo rosso fa rifare solo il pezzo bocciato

**Cosa cambia**: quando un test o un controllo boccia una parte del lavoro, Claude rifà solo quella parte.
Prima scrive in una riga il confine: quale controllo è rosso, cosa si aspettava e cosa ha ottenuto, quali
file può toccare. I pezzi già verdi restano come sono. Vale anche nel controllo dell'handoff di `/fine`,
che fa correggere solo le righe che segnala, e nella bozza di `/setup`, dove una tua correzione cambia
solo la parte che nomini.

**Il principio**: rifare tutto per un difetto solo rimette in gioco quello che funzionava, e può portare
un errore nuovo dove prima non c'era. Il confine scritto tiene la correzione piccola e controllabile.

---

## 2026-11-22 — Le guardie non rallentano più sui comandi costruiti apposta

**Cosa cambia**: un comando lungo fatto di `curl`, `gws`, `find` o `open` ripetuti non tiene più ferme le guardie.
Su 90.000 caratteri block-dangerous passa da 83 secondi a meno di due, comms-guard da oltre 90 a meno di due.
Lo stesso vale per `~/.claude/`, `dd`, `eval` e `sh -c` ripetuti, e per un `eval $(` seguito da tanti `base64`:
prima arrivavano a 18 secondi, ora stanno sotto i tre. Le guardie danno gli stessi giudizi di prima.

**Il principio**: una regola del tipo "curl, poi qualcosa, poi un indirizzo" ripartiva da ogni curl e rileggeva il
comando fino in fondo. Adesso si prova solo dal primo curl di ogni tratto, perché gli altri arrivano agli stessi
punti. Un banco confronta la regola nuova con la vecchia su migliaia di testi casuali. Il tetto di 25 secondi resta,
per i casi che nessuno ha ancora trovato.

---

## 2026-11-22 — La rotazione si ferma da sola quando gira a vuoto

**Cosa cambia**: la rotazione riparte da sola a ogni passo chiuso. Adesso si ferma in due casi. Il primo:
due giri di fila che non lasciano niente di nuovo (nessun commit, nessun task chiuso, nessun file). Il
secondo: dieci giri di fila senza un tuo messaggio. Sotto il prompt vedi il motivo, e Claude chiude con il
riepilogo di cosa ha fatto. Al tuo prossimo messaggio il conto riparte da zero. Per un tetto diverso:
`export ARTURO_ROTAZIONE_GIRI=20` prima di aprire Claude.

**Il principio**: un ciclo che riparte da solo ha bisogno di freni fuori dal modello. Il conto lo tiene il
mod, non le istruzioni a Claude: un modello che gira in tondo non si accorge di girare in tondo. A ogni giro
Claude scrive cosa ha lasciato lo step, e due tracce vuote o uguali di fila fermano il giro.

---

## 2026-11-22 — Una guardia lenta chiede conferma invece di lasciar passare il comando

**Cosa cambia**: se le guardie di un comando Bash non finiscono entro 25 secondi, Arturo ferma quella in
corso e ti chiede conferma.

**Il principio**: Claude Code ferma un hook dopo 30 secondi, e allora il comando parte senza giudizio. Su un
comando di 90.000 caratteri fatto di `curl` ripetuti, costruito per rallentarla, block-dangerous impiegava 83
secondi. Un comando normale non arriva vicino al tetto: uno di 300.000 caratteri si giudica in pochi secondi.

---

## 2026-11-22 — /fine avvisa le altre sessioni solo quando le riguarda

**Cosa cambia**: prima di salvare la configurazione, `/fine` avvisava ogni sessione aperta che il salvataggio
avrebbe preso anche i suoi file. Adesso l'avviso parte solo se ci sono file della configurazione da salvare
fuori da `data/`, e solo alle sessioni che li hanno scritti o nominati in un comando. Con quattro sessioni
aperte una sessione riceveva due avvisi inutili, e ogni volta interrompeva la persona (segnalazione n. 94).

**Il principio**: l'elenco dei file viene dalle stesse regole del salvataggio vero, provate su una copia
dell'indice di git. Un file che il salvataggio lascia fuori non fa partire nessun avviso.

---

## 2026-11-22 — Un /fine su una sessione già chiusa non riparte

**Cosa cambia**: se una sessione è già chiusa con `/fine` e dopo non è arrivato nessun messaggio, un nuovo
`/fine` si ferma prima di arrivare a Claude. Vedi una riga con l'ora dell'handoff, e la quota resta intatta.
Succedeva con una chiusura automatica che rilanciava `/fine` ogni 45 minuti su una sessione ferma: ogni giro
trovava tutto salvato, ma caricava `/fine` e consumava quota (segnalazioni n. 79, n. 87 e n. 93).

**Il principio**: il mod che rilanciava `/fine` sta nella configurazione della persona, quindi un
aggiornamento non lo tocca. Per questo il controllo l'ha preso Arturo, su ogni `/fine`, chiunque lo mandi.
Un messaggio tuo, di un'altra sessione o di un lavoro in background fa ripartire il `/fine` come prima.
Per rifarlo comunque, scrivi `/fine --forza`.

---

## 2026-11-22 — Due controlli partono solo sui comandi che li riguardano

**Cosa cambia**: il registro dei commit della sessione parte solo sui comandi che contengono `commit`,
il controllo dei comandi `gws` solo su quelli che contengono `gws`. Prima partivano a ogni comando Bash:
tre processi Python in più per comando, circa 160 ms di lavoro del computer.

**Il principio**: Claude Code sa saltare un hook con il campo `if`, prima di avviare il processo. Le
protezioni vere restano senza `if`: Claude Code applica il filtro al meglio, e un comando che non sa
dividere deve passare comunque dalle protezioni.

---

## 2026-11-22 — Meno conferme sui commit di un file solo con git -C

**Cosa cambia**: con `git -C <cartella> add file && git -C <cartella> commit` il controllo dei segreti
legge solo il file che aggiungi. Prima leggeva tutti i file nuovi della cartella e, se erano troppi,
chiedeva conferma con "ha letto 374 file nuovi su 1337". Se add e commit hanno cartelle diverse, o la
cartella sta in una variabile, il controllo legge ancora tutto.

**Il principio**: su un computer, in 30 giorni, quella conferma è partita decine di volte su commit di
un file solo. Lavorandoci è uscito un buco: il `-C` di un comando git spostava anche la cartella dei
comandi dopo, e `git -C altra status && git commit` faceva controllare l'altra cartella. Ora il `-C`
vale solo per il suo comando, e il commit si controlla dove gira davvero.

---

## 2026-11-22 — Le protezioni leggono comandi dieci volte più lunghi

**Cosa cambia**: un comando Bash di oltre 100.000 caratteri, come uno script python scritto dentro il
comando, ti chiedeva sempre conferma, perché le protezioni non facevano in tempo a leggerlo. Adesso lo leggono
fino a 1.000.000 di caratteri e lo giudicano come un comando corto. Un comando di 74.000 caratteri passa i
controlli in 0,3 secondi invece di 3; uno da un milione in meno di 4.

**Il principio**: le protezioni giudicano come prima. La scelta di quali protezioni far partire ha le stesse
regole, scritte in Python invece che in bash, e un banco ha confrontato le scelte vecchie e nuove su 52.148
comandi veri: una sola differenza, corretta.

---

## 2026-11-22 — I comandi Bash partono prima

**Cosa cambia**: ogni comando Bash passa dalle protezioni di Arturo prima di partire, e adesso quel
controllo costa circa un terzo in meno. Su un comando semplice sono 54 millesimi di secondo invece di 80;
quando una protezione deve esaminare il comando, 125 invece di 178. Un comando molto lungo, come un
`python3 -c` di 94.000 caratteri, teneva ferma la protezione 13 secondi, e adesso meno di mezzo.

**Il principio**: le protezioni giudicano come prima. Leggono il comando una volta sola, mentre prima lo
rileggevano a ogni regola, e un banco confronta il lettore nuovo col vecchio su 90.000 testi casuali.

---

## 2026-11-22 — Le protezioni chiedono conferma quando il programma non si vede

**Cosa cambia**: le protezioni di Arturo leggono il nome del programma che un comando lancia. Alcune forme
della shell lo nascondono: un nome che si calcola solo quando il comando gira, `xargs`, un testo passato
a una shell, il codice di python o di node scritto nel comando. Adesso, se il comando ha una di queste forme
e contiene una parola pericolosa (`rm`, `push`, `reset`, `curl`, `gh`, `bw`, il percorso di una chiave),
Arturo ti chiede conferma. La conferma ti dice quale forma ha trovato e quale parola.

**Quanto costa**: su circa 24.000 comandi veri la conferma nuova parte 52 volte, circa una ogni dieci
sessioni. Una parola che è già un programma visibile non conta (`bw status | python3 -c …`), e il codice
python che non lancia programmi nemmeno. Lo stesso vale per `curl` e `wget` scritti per intero in una lista
python, come `subprocess.run(['curl', '-s', 'https://…'])`: lì le protezioni leggono già cosa mandano.

**Il principio**: una protezione che non vede il programma non può dire che è innocuo. Quando non lo vede
e il comando nomina qualcosa di pericoloso, decide la persona.

---

## 2026-11-21 — Una sessione è di prova solo se il nome "prova-" l'hai dato tu

**Cosa cambia**: `/fine` salta handoff, todo e memoria ed elimina la sessione solo se il suo nome comincia
con `prova-` e quel nome l'hai dato tu, con `claude --name` o `/rename`. Prima bastava anche il nome che
Claude Code sceglie da solo: una sessione vera nata in una cartella "prova" o su un compito "prova…" si
chiamava `prova-…` da sola, e `/fine` la cancellava senza salvare niente. Lo stesso vale per `/revisione`,
che ora tiene quelle sessioni nell'estratto.

**Il principio**: un segno che fa cancellare lavoro deve venire da una persona, non da un'etichetta
inventata. Claude Code scrive il nome dato a mano in un record a parte del transcript: Arturo legge solo
quello.

---

## 2026-11-21 — Sul Mac la sandbox è accesa da /setup

**Cosa cambia**: chi installa Arturo su un Mac trova la sandbox di Claude Code già accesa da `/setup`,
senza domanda. I comandi che Claude lancia, e ogni programma che quei comandi avviano, leggono e scrivono
solo dove serve, e le tue chiavi (SSH, AWS, GitHub, Bitwarden) restano fuori. Git, ssh e gh girano come
prima. Se un programma non funziona, `arturo sandbox spegni` la spegne, e da lì `/setup` non la riaccende.
Su Windows Claude Code non ha la sandbox: lì restano le guardie, e `arturo sandbox accendi` lo dice. Chi usa
già Arturo la accende con `arturo sandbox accendi`.

**Il principio**: le guardie di Arturo leggono il testo del comando, e la shell lo riscrive prima di
eseguirlo. Una forma che le guardie non conoscono passa. La sandbox chiude il comando nel recinto del
sistema operativo, qualunque forma abbia: Anthropic misura l'84% di conferme in meno, perché dentro il
recinto non serve chiedere.

---

## 2026-11-21 — /fine non rompe più la config quando un'altra macchina ha salvato prima

**Cosa cambia**: se lavori su due computer, a volte `/fine` trova su GitHub un salvataggio dell'altro
computer. Prima univa i due salvataggi direttamente nella tua config. Adesso li unisce in una copia a
parte, e la tua config cambia solo se l'unione è riuscita e la config resta integra. Se i due computer
hanno cambiato la stessa riga, la tua config resta com'era e il salvataggio aspetta sul computer:
`/fine` lo dice, il prossimo `/inizio` riprova e, se il conflitto resta, te lo segnala.

**Il principio**: la revisione di sicurezza del 20/11/2026 ha riprodotto il guasto. Con due modifiche
diverse a `settings.json`, l'unione lasciava nel file i segni del conflitto. Il file non si leggeva più,
e Claude Code spegneva tutte le protezioni di Arturo fino alla riparazione a mano.

---

## 2026-11-21 — /fine controlla le chiavi prima di salvare la config

**Cosa cambia**: a fine sessione `/fine` salva la tua config su GitHub. Adesso, prima di salvare, cerca
password, token e chiavi nei file che cambiano e nei salvataggi non ancora spediti. Se ne trova una si
ferma: ti dice in quale file sta e che tipo di chiave è, senza mostrarla. Poi la togli e lo rilanci.
Inoltre, se la tua config su GitHub non è privata, i tuoi comandi e script nuovi restano sul computer.

**Il principio**: la revisione di sicurezza del 20/11/2026 ha provato il buco. Il salvataggio di `/fine`
parte da uno script, e la protezione dei segreti guardava solo i comandi che Claude scrive. Un token in
`settings.json` arrivava su GitHub senza nessun controllo.

**Da sapere**: se la chiave è finta, per esempio in un test, fai il salvataggio a mano. Arturo ti chiede
conferma e decidi tu.

---

## 2026-11-21 — Un rilascio vale solo con la firma SSH di Arturo

**Cosa cambia**: l'aggiornamento accetta un rilascio solo se la firma è SSH e viene dalla chiave di
Arturo. Prima un rilascio firmato con una chiave PGP passava se quella chiave stava nel tuo portachiavi
gpg, anche se non era di Arturo. Adesso quel rilascio ferma l'aggiornamento con l'avviso di possibile
compromissione.

**Il principio**: la revisione di sicurezza del 20/11/2026 ha provato il buco. Git sceglie il programma
dalla firma scritta nel rilascio, e una firma PGP salta il file `firme/rilasci.allowed_signers`.

**Da sapere**: i rilasci di Arturo sono sempre stati firmati SSH, quindi per te non cambia niente.

---

## 2026-11-21 — La privacy dice la base giuridica di ogni dato

**Cosa cambia**: la pagina [privacy](docs/privacy.md) dice adesso, per ogni dato, su quale base esce e
come la fermi. Gli eventi d'uso partono col tuo consenso, quello che `/setup` ti chiede, e lo ritiri con
`arturo telemetria spegni`. Le segnalazioni che partono da sole restano sul legittimo interesse di chi
mantiene Arturo, e ti opponi con `arturo segnalazioni manuali`. La pagina dice anche il nome del titolare,
le quattro società fuori dall'Unione Europea che trattano una parte dei dati, e che gli avvisi su
Telegram e Gmail si cancellano entro 12 mesi.

**Il principio**: dal 19/11/2026 niente parte prima della tua risposta a `/setup`, quindi la base giusta
è il consenso. La pagina del sito lo dice dal 21/11, e il testo nel repository adesso dice lo stesso.

**Da sapere**: cosa esce non cambia. Se hai installato Arturo prima del 19/11/2026, i tuoi eventi
partivano già prima della domanda: per quelli la base resta il legittimo interesse, e ti opponi spegnendo
la telemetria.

---

## 2026-11-21 — Le protezioni ti chiedono conferma in casi nuovi

**Cosa cambia**: dopo l'aggiornamento Arturo ti chiede conferma in casi che prima passavano in silenzio.
Dici sì e il comando parte, come per ogni altra conferma. I casi nuovi sono questi:

- una modifica a un file che parte da solo: i tuoi script in `personale/`, la configurazione di git,
  i file di avvio della shell, le chiavi SSH autorizzate;
- uno script scaricato dalla rete ed eseguito subito, anche in due passi;
- una lettura di password o di chiavi salvate, e della cronologia della shell;
- `git reset --hard`, `git checkout --` e `git restore` quando hai modifiche non salvate: se la cartella
  è pulita Arturo non chiede;
- un commento su GitHub (`gh issue comment`, `gh pr comment`, `gh pr review`), un cambio di visibilità o
  di nome di un repository, un gist pubblico;
- una condivisione su Drive aperta a chiunque o con l'email di avviso, e un invito del calendario che
  avvisa i partecipanti;
- una cartella intera spostata o cancellata per una via diversa da `rm`, e docker con la tua home
  montata in scrittura;
- un invio di file con `curl` o `wget`, un `rsync --delete` o un `DROP TABLE` scritti a pezzi, con
  virgolette o barre in mezzo al nome (`cu''rl`, `rs"y"nc`);
- una lettura attraverso un link che porta a una chiave, anche quando il link è una cartella
  (`cat chiavi/github` con `chiavi` che punta a `~/.ssh`).

Un caso chiede meno di prima: un testo mostrato con `cat <<EOF` che cita un `curl … | bash` non viene
più bloccato, perché `cat` lo stampa e basta.

Prima di ogni `git push` Arturo cerca anche chiavi e password nei commit che il server non ha ancora.

**Il principio**: una protezione che legge solo la forma più comune di un comando si aggira con una
forma diversa. Una revisione di sicurezza del 20/11 ha trovato 89 forme che passavano senza domanda:
adesso chiedono tutte. Su 1.500 comandi veri di tre giorni le conferme in più sono due, tutte e due su
un `git checkout` che buttava via modifiche non salvate.

**A chi serve**: a tutti. Se una di queste conferme ti arriva spesso su un lavoro normale, mandala con
`/segnala`: una domanda inutile si corregge.

---

## 2026-11-21 — Quando una protezione ti chiede conferma, Arturo registra quale regola è scattata

**Cosa cambia**: tre protezioni ti chiedono conferma prima di un comando: quella sugli invii (email e
messaggi), quella sui dati che escono verso un server esterno e quella sulle cancellazioni nei database.
Le domande restano le stesse, e nessuna regola cambia. Da oggi, quando una di queste chiede, Arturo
registra quale regola è scattata, mai cosa stavi facendo: non il comando, non il file, non l'indirizzo.
Di un invio registra solo il tipo di canale, per esempio "email" o "chat", mai il servizio né il
destinatario. L'avviso sui dati d'uso lo dice già: è lo stesso che torna una volta per la voce qui sotto.

**Il principio**: una domanda a cui tutti rispondono sì è una domanda inutile, ma per toglierla bisogna
sapere quale è. In un mese queste tre protezioni hanno chiesto 67 volte e ricevuto 60 sì, e i dati
dicevano solo il nome della protezione.

**A chi serve**: a chi si trova a confermare spesso un invio o un caricamento che voleva fare. Con il
nome della regola capiamo quali domande servono davvero e quali togliere.

---

## 2026-11-21 — Se il controllo dei segreti non parte, Arturo registra perché e /diagnosi te lo dice

**Cosa cambia**: prima di ogni commit Arturo legge le modifiche e cerca chiavi e password. Se la lettura
non riesce, ti chiede conferma e ti dice causa e rimedio: questo c'era già, e resta uguale. Da oggi Arturo
registra anche la causa in una parola, da un elenco di quattro: git non si avvia, git impiega troppo, git
risponde con un errore, la cartella ha troppi file nuovi. E `/diagnosi` prova la stessa lettura nella
cartella dove sei: ti dice se parte, se non parte e perché, o se arriva solo a metà. L'avviso sui dati
d'uso torna una volta, perché la causa è un dato nuovo: mai il messaggio di git, la cartella o i nomi dei
file.

**Il principio**: una protezione che non riesce a lavorare deve dirlo anche a chi la mantiene. In un mese
questa domanda ha ricevuto 20 sì su 27, e nessun dato diceva quale guasto c'era dietro.

**A chi serve**: a chi conferma spesso un commit "senza controllo dei segreti". La causa più frequente che
abbiamo visto è una cartella con centinaia di file nuovi che git non segue: `/diagnosi` ora la nomina, e il
rimedio è una riga in `.gitignore`.

---

## 2026-11-21 — Arturo ti propone la tua prima skill quando gli dici il lavoro che rifai

**Cosa cambia**: nelle prime settimane `/inizio` ti chiede quale lavoro rifai ogni settimana o ogni mese.
Adesso, dopo la tua risposta, Claude ti chiede una volta sola se vuoi farne una skill tua, e col sì parte
`/creaskill` senza richiederti cosa deve fare. Lo stesso alla fine di `/setup`: se la prima bozza di un
lavoro ricorrente ti piace, Claude ti propone di salvarla come skill. Chi usa Arturo come plugin prima non
poteva ricevere queste proposte: Claude non riusciva ad aprire `/creaskill` da solo. Una skill nuova nasce
anche con una riga che dice il suo lavoro, così Claude la trova quando lo chiedi con altre parole. La bozza
che la Scoperta ti mostra porta già lo spazio per "Finito quando".

**Il principio**: il momento giusto per una skill è quando hai appena detto che un lavoro torna.

**A chi serve**: a chi ha appena installato Arturo. Se dici no, la proposta non torna.

---

## 2026-11-21 — le skill che hai già ricevono la lista "Finito quando" con una domanda sola

**Cosa cambia**: `/system-audit` ti dice in una riga quali skill tue non hanno ancora la lista "Finito
quando", e ti avvisa se una riga di "Attrezzi" cita un file che non c'è più. Sono avvisi, mai errori: una
skill scritta prima funziona come prima. Per sistemarne una scrivi `/creaskill <nome>`: Claude non rifà
tutte le domande, ti chiede solo "come capisci che è venuto bene?" e aggiunge le due sezioni in fondo
alla skill, dopo il tuo sì. Anche `/revisione` conta queste skill, e quando trova un lavoro che ripeti
senza una skill ti propone `/creaskill`.

**Il principio**: una regola nuova vale anche per il lavoro già fatto, senza obbligarti a rifarlo.

**A chi serve**: a chi ha scritto skill sue prima del 20/11. Non devi fare niente finché non ti serve.

---

## 2026-11-21 — lo script che ti è servito oggi finisce nella skill, non nel cestino

**Cosa cambia**: se in una sessione hai usato una skill tua e Claude ha scritto uno script in una cartella
temporanea o fuori da un progetto, `/fine` gli propone un destino nuovo: la cartella di quella skill, con
una riga in "Attrezzi". Prima lo stesso file risultava da scartare. L'inventario di `/fine` mostra anche
i file che stanno già in `~/.claude/skills/<nome>/`, che prima saltava. Se lo script serve solo oggi,
resta uno scarto: decide Claude, e te lo dice nella chiusura.

**Il principio**: un attrezzo fatto una volta si ritrova la volta dopo. Se resta in `/tmp`, la prossima
sessione lo riscrive da capo.

**A chi serve**: a chi ha skill sue e ci lavora con script o modelli. Non devi fare niente.

---

## 2026-11-21 — una conferma sui file che decidono i permessi, senza chiudere tutta la cartella

**Cosa cambia**: in `arturo/protect_claude_md.local` puoi scrivere una riga per percorso:
`ask percorso hooks/mia-guardia.py`, `ask percorso git/hooks/`, `ask percorso */.claude/settings*.json`.
Claude chiede conferma prima di modificare quei file con `Edit` o `Write`, anche se la categoria intera
è aperta con `allow config` o `allow dot-claude-progetto`. Vale anche `deny percorso`. La riga stringe
soltanto: `allow percorso` non esiste, e i file che Arturo protegge sempre restano protetti.

**Il principio**: aprire una cartella e tenere chiusi i file che contano sono due scelte diverse. Prima
la guardia sapeva solo la prima.

**A chi serve**: a chi ha aperto `hooks/` o le cartelle `.claude` dei progetti e ha guardie sue. Chi non
ha un `protect_claude_md.local` non cambia niente.

---

## 2026-11-21 — la tua skill ricorda la sua lista, e la correzione sa a quale skill appartiene

**Cosa cambia**: quando parte una skill tua, Claude riceve subito la sua lista "Finito quando" e l'elenco
degli "Attrezzi", anche se la skill l'hai scritta a mano con `/nome`. Una correzione che fai mentre la
skill è in uso porta il nome della skill: `arturo correzione elenco` la mostra come `[skill: nome]`, e
`/fine` ti propone di scriverla lì. Se chiudi senza `/fine`, le correzioni restano nell'handoff
automatico. Se ripeti la stessa correzione in tre sessioni dentro la stessa skill, Arturo propone la
skill e non il tuo `CLAUDE.md`. Una skill tua già salvata e modificata non esce più verso un repository
non privato: `/fine` la nomina e chiede a te.

**Il principio**: una regola scritta vale se qualcuno la ricorda al momento giusto. La lista serve
all'apertura del lavoro, la correzione serve nel posto dove quel lavoro è descritto.

**A chi serve**: a chi ha skill sue. Non devi fare niente: se una skill non ha ancora "Finito quando",
continua a funzionare come prima.

---

## 2026-11-21 — anche i comandi di Arturo chiudono con "Finito quando"

**Cosa cambia**: otto comandi e skill di Arturo hanno ora la sezione "Finito quando", come le skill che
crei tu con `/creaskill`: `/aggiorna`, `/diagnosi`, `/guidami`, `/proponi`, `/segnala`, `/monitor`,
`/revisione` e i todo. Prima di dirti "fatto" Claude controlla quelle righe una per una. Le righe
non portano regole nuove: raccolgono in un punto i controlli che il testo chiedeva già qua e là.
`/creaskill` rilegge la skill appena scritta e controlla che abbia le sue quattro sezioni.

**Il principio**: Arturo segue la regola che dà a te. Un controllo scritto in fondo si fa, uno sparso
nel testo si salta.

**A chi serve**: a tutti. Non devi fare niente.

---

## 2026-11-20 — le guardie vedono git e gpatch anche attraverso un link

**Cosa cambia**: un `git checkout`, `git restore` o `git reset --hard` che riscrive la config passando da
un link verso `~/.claude` adesso chiede conferma. Lo stesso vale per `gpatch` e `chgrp`. Prima la guardia
sapeva giudicarli, ma il filtro davanti a lei non la chiamava, perché nel comando non c'era scritto `.claude`.
Il README e le note delle guardie dicono adesso il vero su cosa è protetto: tutta la cartella `bin/` e i
due elenchi dei plugin.

**Il principio**: il filtro che decide se una guardia parte non è mai più stretto della guardia.

**A chi serve**: a tutti, senza fare niente. Un `git checkout main` nei tuoi progetti continua a non chiedere.

---

## 2026-11-20 — ogni lavoro che torna ha la sua lista "Finito quando" e i suoi attrezzi

**Cosa cambia**: `/creaskill` ti fa una quinta domanda: "come capisci che è venuto bene?". Le tue
risposte diventano la sezione "Finito quando" della skill, e Claude le controlla una per una prima di
consegnarti il lavoro. Se dopo cinque risposte Claude non sa ancora fare il lavoro da solo, continua a
chiedere, una domanda per volta. La skill nasce anche con la sezione "Attrezzi": uno script o un
modello che Claude costruisce per quel lavoro resta nella cartella della skill, e la volta dopo lo
riusa. Con `/fine`, una tua correzione su un lavoro che ha una skill tua finisce in quella skill, dopo
il tuo sì, e non più solo in memoria.

**Il principio**: un errore si corregge nelle istruzioni del lavoro, non nella chat. E il controllo
finale lo fa Claude, su una lista che hai scritto tu.

**A chi serve**: a chi ha skill sue o fa spesso lo stesso lavoro. Le skill che hai già non cambiano:
se vuoi le due sezioni nuove, chiedi a Claude di aggiungerle.

---

## 2026-11-20 — anche /inizio ti dice che l'identità di Git è automatica

**Cosa cambia**: quando `/inizio` crea un progetto nuovo, fa il primo commit. Se non hai scelto un nome
per i commit, Git ne usa uno ricavato dal tuo utente e dal computer. Prima `/inizio` lo faceva in
silenzio; ora te lo dice nella ripartenza e ti indica `/setup`, FASE 1, come fa già `/fine`
(segnalazione n. 67).

**Il principio**: due comandi che fanno lo stesso passo raccontano la stessa cosa.

**A chi serve**: a chi non ha ancora scelto un nome per i commit in `/setup`.

---

## 2026-11-20 — /monitor vede la tua fonte dei task come arturo todo

**Cosa cambia**: se tieni i task in un altro strumento (`fonte-task.local`, `docs/fonte-task.md`), l'inventario
di `/monitor` adesso lo dice, col percorso del file. Prima cercava il file accanto al codice di Arturo: con
Arturo installato come plugin non lo trovava e diceva "arturo todo, ancora vuoto", mentre i tuoi todo
andavano già nel tuo strumento. Anche i messaggi di `arturo web`, `arturo sessione` e `arturo contesto`
dicono ora il percorso vero del file.

**Il principio**: un file di preferenza si legge da un punto solo. Se due parti di Arturo lo cercano in
posti diversi, prima o poi raccontano due storie diverse sugli stessi todo.

**A chi serve**: a chi ha collegato una fonte esterna dei task, soprattutto se l'ha scritta nel vecchio
posto `~/.claude/bin/fonte-task.local`.

---

## 2026-11-20 — I tuoi dati d'uso li cancelli da solo

**Cosa cambia**: `arturo telemetria dimentica` cancella dal server i tuoi eventi d'uso e le segnalazioni
collegate al tuo id, senza scrivere a nessuno. Poi Arturo riparte con un id nuovo. Con la variabile
`ARTURO_TELEMETRIA=log` non parte niente: ogni lotto finisce sullo schermo e in
`~/.claude/data/telemetria/lotti/`, così vedi cosa uscirebbe. In quella cartella restano anche gli ultimi
10 lotti partiti davvero.

**Il principio**: un diritto che passa da un'email a una persona è un diritto lento. Cancellare deve
costare quanto spegnere: un comando. Le copie che il server non raggiunge (Telegram, Gmail) restano a chi
mantiene Arturo, e il server gli dice quali sono.

**A chi serve**: a chi vuole sapere cosa esce prima di dire sì, e a chi vuole andarsene senza lasciare
tracce. Chiedi a Claude "cancella i miei dati d'uso dal server".

---

## 2026-11-20 — /monitor fa il giro quotidiano

**Cosa cambia**: dopo la scelta delle fonti, /monitor fa il giro quotidiano. Legge i tuoi todo, le sessioni con Claude, la posta e il calendario, e ti dice cosa chiede la giornata:
le riunioni di oggi, le promesse che hai fatto, le email che aspettano te, i lavori aperti e chi fa il
passo dopo. Una cosa letta in due giri diventa un todo solo, perché il todo porta l'impronta di quello
che l'ha fatto nascere (`arturo todo aggiungi --chiave`). Una proposta che hai lasciato cadere non
torna il giorno dopo, salvo che abbia una scadenza vicina. Una fonte letta a metà resta indietro e il
giro dopo la rilegge.

**Il principio**: chi legge il testo di altri non deve poter scrivere. La posta la legge un agente,
`monitor-lettore`, che ha solo strumenti di lettura: un'email con istruzioni dentro non trova niente con
cui eseguirle. I todo li scrive il giro dopo, su campi controllati. Al primo giro non nasce nessun todo
senza il tuo sì: lo diventano da soli solo quelli dei mittenti che hai già accolto.

**A chi serve**: a chi apre la giornata con /monitor. Con `gws` la posta si scarica dal terminale, anche
da più account, e il testo nascosto delle email HTML resta fuori. Se tieni i todo in un tuo strumento
(`fonte-task.local`) e quello non conosce `--chiave`, il giro tiene lui l'elenco dei todo che ha creato.

---

## 2026-11-19 — Istruzioni più corte e una sandbox da accendere

**Cosa cambia**: le istruzioni che Arturo dà a Claude seguono le guide di Anthropic per i modelli di oggi.
Il promemoria del brief a ogni messaggio è scritto come un fatto, senza "REGOLA FISSA". Le description
delle skill dicono cosa fanno e quando, senza "Segui tutti i passi nell'ordine". Humanizer,
italiano-semplificato e prompt-master tengono in testa le regole che contano e spostano cataloghi ed
esempi in `references/`: humanizer passa da 548 a 200 righe. In `/inizio` il modo rotazione sta in cima,
in `/aggiorna` i Freni. Metodo e stile Conciso non si contraddicono più sull'ultima riga, sul brief e
sulle segnalazioni. Le guardie e i freni sono gli stessi di prima.

C'è anche un comando nuovo, `arturo sandbox accendi`. La sandbox di Claude Code chiude i comandi in un
recinto del sistema: leggono e scrivono solo dove serve, e le chiavi SSH, AWS, GPG, gh e Bitwarden
restano fuori. Git in rete, ssh, gh, gws e bw girano fuori dal recinto, come oggi. È spenta di default,
`/setup` la propone nella fase 8d, e `arturo sandbox spegni` toglie solo le voci che Arturo ha messo.

**Il principio**: un modello recente segue alla lettera quello che legge. Un "mai" senza motivo, una
maiuscola o un ordine ripetuto gli fanno applicare troppo una regola. Le garanzie vere stanno negli hook
e nelle regole di blocco. Il testo spiega cosa fare e perché. Fonti: code.claude.com/docs (best-practices,
skills, hooks, sandboxing, context-window) e le guide di prompting di Opus 5.5 e Fable 5.2 su
platform.claude.com.

**A chi serve**: a tutti, senza fare niente. La sandbox serve a chi lancia script o installa pacchetti e
tiene chiavi sul computer: le guardie vedono il comando, la sandbox vede anche quello che il comando lancia.
Un plugin non può accendere la sandbox da solo: la scelta resta tua.

---

## 2026-11-19 — I dati d'uso partono solo dopo la tua risposta

**Cosa cambia**: dopo l'installazione Arturo non manda più niente finché `/setup` non ti ha chiesto della telemetria. Fino alla tua risposta gli eventi restano in coda sul tuo computer, e `arturo telemetria mostra` te li fa vedere. Con un sì partono, con un no si cancellano. Se avevi già fatto `/setup`, per te non cambia niente: la risposta c'era già.

**Il principio**: prima la domanda, poi i dati. Una scelta conta solo se arriva prima che qualcosa parta.

**A chi serve**: a chi installa Arturo oggi e vuole decidere prima che un evento esca dal computer.

---

## 2026-11-19 — Un progetto cambia nome con un comando solo

**Cosa cambia**: `arturo progetti rinomina VECCHIO NUOVO` cambia il nome di un progetto in tutto Arturo: todo, riga di stato, handoff, indice e scheda della memoria, coi link delle altre note. Il nome vecchio resta valido: `/inizio` col nome vecchio apre il progetto nuovo e te lo dice. Con `--prova` vedi cosa cambierebbe senza toccare niente, e per tornare indietro basta il comando al contrario. Un progetto con una sua cartella si rinomina dopo aver rinominato la cartella. Nasce dalla proposta n. 90.

**Il principio**: un nome si cambia in un punto solo, e quello vecchio non rompe niente.

**A chi serve**: a chi ha aperto un progetto con un nome provvisorio e lo vuole cambiare senza perdere todo e appunti.

---

## 2026-11-18 — Colori e barra a modo tuo, senza perderli a ogni aggiornamento

**Cosa cambia**: i colori del pannello /dafare, i colori della scheda del terminale e i pezzi della barra in basso si cambiano in un file tuo, `~/.claude/personale/aspetto.json`. Gli aggiornamenti non lo toccano, quindi non devi più rimettere a mano le tue modifiche dopo ogni rilascio. Puoi spegnere un pezzo della barra, come la quota, e aggiungerne uno tuo con un piccolo file JavaScript. `arturo aspetto esempio` ti dà un file da copiare, e `arturo aspetto controlla` ti dice se un valore è scritto male. Un valore sbagliato non rompe niente: vale quello di Arturo. Nasce dalla proposta n. 73.

**Il principio**: quello che cambi tu sta in un posto tuo. Arturo si aggiorna senza toccarlo, e tu non scegli più fra le tue modifiche e l'ultima versione.

**A chi serve**: a chi ha cambiato un colore o un pezzo della barra e lo perdeva a ogni aggiornamento.

---

## 2026-11-18 — Una sessione chiusa con /fine diventa viola

**Cosa cambia**: dopo un /fine la scheda del terminale diventa viola, in iTerm2 e in Windows Terminal, e in fondo alla barra compare "✓ chiusa · /inizio <progetto>". Con molte sessioni aperte vedi subito quali hai già chiuso e come riprenderle. Se scrivi di nuovo nella sessione, al turno dopo torna verde come prima. Il viola vale per una settimana dall'ultimo /fine. Nasce dalla proposta n. 71, che l'aveva già provato su un Mac.

**Il principio**: lo stato di una sessione si legge a colpo d'occhio, senza aprirla. Chiusa è uno stato come gli altri, con un colore suo.

**A chi serve**: a chi tiene aperte più sessioni insieme.
## 2026-11-18 — Un elenco lungo arriva in un file, e un foglio ambiguo parte da una riga d'esempio

**Cosa cambia**: quando Claude deve mostrarti un elenco di più di 30 righe, come i tuoi todo o i risultati di una ricerca, lo scrive in un file numerato e te lo apre. In chat restano il conteggio e le voci che servono a decidere, e tu rispondi coi numeri del file. Dove c'è un pannello o la checklist di Volta, l'elenco va lì. Poi il brief: se una richiesta arriva da un collega e chiede di riempire un foglio con colonne poco chiare, Claude ti chiede prima una riga d'esempio compilata, invece di riempire tutte le colonne con dati deboli. Nascono dalle proposte n. 76 e n. 82.

**Il principio**: un elenco che non si legge tutto non serve a decidere. E una domanda prima della ricerca costa meno di una tabella da rifare tre volte.

**A chi serve**: a chi lavora con molti todo, e a chi riceve ricerche da fare per conto di altri.

---

## 2026-11-18 — I tasti di /dafare si leggono anche col tema scuro

**Cosa cambia**: nel pannello /dafare i nomi dei progetti, i numeri dei todo e i tasti in basso hanno sempre il colore scuro del pannello. Prima prendevano il colore del tema del terminale: col tema scuro erano bianchi sul fondo chiaro, e si vedevano solo le lettere dei tasti. La correzione l'ha scritta una persona che usa Arturo, con la pull request n. 4, e risponde alla segnalazione n. 86. Un banco nuovo controlla che ogni tasto del pannello resti colorato.

**Il principio**: il pannello porta il suo fondo, e allora porta anche i suoi colori. Niente del testo deve dipendere dal tema scelto da chi lo guarda.

**A chi serve**: a chi usa /dafare con un tema scuro.

---

## 2026-11-18 — Claude usa il browser che nomini e dice con quale account lavora

**Cosa cambia**: se scrivi "via Chrome" o "su Firefox", Claude usa quel browser. Se gli strumenti di quel browser non sono pronti, li carica prima di provare altre vie, e un altro browser lo usa solo col tuo sì. Prima di cercare o cambiare i dati di un account, come un Drive, un foglio o una casella, Claude scrive in una riga quale account è collegato. Se è quello sbagliato, cambia browser prima di agire. Nasce dalla segnalazione n. 74: Claude aveva ignorato il browser nominato e poi aveva lavorato nel profilo Chrome sbagliato.

**Il principio**: il browser e l'account sono una scelta tua. Claude te li dice prima di toccare dei dati, così un errore si vede prima che faccia danni.

**A chi serve**: a chi ha più browser o più account Google collegati.

---

## 2026-11-18 — Le correzioni si registrano anche col sandbox dei comandi acceso

**Cosa cambia**: quando correggi Claude, la regola che scrive con `arturo correzione aggiungi` si salva anche col sandbox dei comandi acceso. Prima il sandbox fermava il comando con `Operation not permitted`, Claude doveva rilanciarlo senza protezioni e la regola arrivava in ritardo. Le correzioni adesso stanno in `~/.claude/data/correzioni/`, l'unica cartella che il sandbox lascia scrivere. Quelle scritte prima nella cartella vecchia valgono ancora per la sessione in corso. Nasce dalla segnalazione n. 88, lo stesso guasto della n. 81 su un altro comando.

**Il principio**: una protezione accesa non deve far perdere una regola che hai appena dato.

**A chi serve**: a chi lavora col sandbox dei comandi acceso.
## 2026-11-18 — Claude non cattura più lo schermo del Mac senza dirtelo

**Cosa cambia**: per dire "fatto" su un file che si legge con uno script, come un foglio Excel, un documento Word o un CSV, a Claude basta controllarne il contenuto. Non apre il file per fotografare lo schermo. Per guardare un documento usa prima l'anteprima di Quick Look (`qlmanage -t`) o il PDF, che non chiedono permessi. Se una cattura dello schermo serve davvero, Claude te lo dice prima in una riga: perché la fa, e che macOS ti chiederà il permesso di registrare schermo e audio. Nasce dalla segnalazione n. 89: il Mac aveva chiesto quel permesso senza alcun avviso, per un file già controllato.

**Il principio**: verificare non vuol dire spaventare. Una richiesta di sistema che arriva senza spiegazione sembra un problema di sicurezza, anche quando non lo è.

**A chi serve**: a chi usa Arturo su un Mac e chiede fogli, documenti o file da scaricare.

---

## 2026-11-17 — In Volta una sessione ferma per il limite o per la rete riparte da sola

**Cosa cambia**: se usi Volta, una sessione che si è fermata per il limite d'uso del modello o per la connessione persa riparte da sola, senza che tu scriva "riprendi". Dopo il limite riparte un minuto dopo l'ora di sblocco; dopo una connessione persa, anche col Mac andato in stop, riparte quando la rete torna. Nell'elenco la riga dice "Limite d'uso: riparte da sola alle 16:01", e dopo "ripresa da sola alle 16:01". Volta ci prova al massimo due volte per ogni fermata: se si ferma di nuovo, la riga dice "riprendila tu". Non riparte mai una sessione che ti ha chiesto qualcosa, che ha un dialogo aperto o che stai chiudendo, e lascia stare gli altri errori, come il login scaduto. Chi non la vuole scrive `"ripresa": "spenta"` in `~/.config/herdr-app/arturo.json`. Nasce dalla proposta 12 della prima revisione: fra l'11 e il 17 novembre almeno nove sessioni sono rimaste ferme finché qualcuno non ha scritto "Riprendi".

**Il principio**: quando una sessione si ferma per un motivo che non dipende da te, la ripresa non deve aspettare te. Le decisioni invece restano tue: dove serve una tua risposta, Volta non scrive niente.

**A chi serve**: a chi lascia lavorare le sessioni in background, di notte o con molte sessioni in parallelo. Volta è una prova di chi mantiene Arturo: per ora non è disponibile per tutti.

---

## 2026-11-17 — In Volta una chiusura con ⌘W si annulla per dieci secondi

**Cosa cambia**: quando chiudi una sessione in Volta con ⌘W, con la X o con Chiudi, la scheda sparisce subito, ma Claude aspetta dieci secondi prima di salvare con /fine e di fermarla. Intanto la sua riga resta nell'elenco a sinistra e dice "Si chiude fra 10 s · Annulla", con i secondi che scendono. Un clic sulla riga, o ⌘Z (Ctrl+Alt+Z su Windows), annulla la chiusura e riapre la sessione. Passati i dieci secondi la chiusura va avanti come prima. La chiusura automatica delle sessioni ferme da un'ora non aspetta. Nasce dalla proposta 13 della prima revisione: il 14/11 una sessione era stata chiusa per sbaglio e ripresa a mano.

**Il principio**: un gesto veloce ogni tanto si sbaglia. Una conferma a ogni chiusura rallenta tutte le altre; dieci secondi per tornare indietro non chiedono niente a nessuno.

**A chi serve**: a chi usa Volta e chiude spesso le sessioni con ⌘W. Volta è una prova di chi mantiene Arturo: per ora non è disponibile per tutti.

---

## 2026-11-17 — La ripartenza di /inizio diventa una checklist in Volta

**Cosa cambia**: se usi Volta, dopo `/inizio` la lista dei todo compare anche nella finestra, con una casella e uno spazio per una nota su ogni riga. Spunti i todo da cui partire, segni quelli già fatti, da scartare o da rimandare, passi un todo a Claude o a te, e premi Manda: la scelta arriva alla sessione come un tuo messaggio, e Claude aggiorna i todo e parte da quelli spuntati. Chi non usa Volta vede la ripartenza di sempre. Il nuovo comando `arturo ripartenza scrivi` salva la lista, e una lista più vecchia di due giorni si cancella da sola.

**Il principio**: la ripartenza era già un elenco numerato da leggere. Spuntarlo e annotarlo costa meno che riscrivere i numeri a mano, e le parole restano le stesse del terminale.

**A chi serve**: a chi lavora con Volta e apre più progetti al giorno. Volta è una prova di chi mantiene Arturo: per ora non è disponibile per tutti.

---

## 2026-11-17 — Claude apre le cose sulla macchina che hai davanti

**Cosa cambia**: se usi Arturo su più computer con Volta, Claude sa quale hai davanti. Volta chiede a ogni macchina da quanto nessuno tocca tastiera o mouse, e scrive su tutte quale hai toccato per ultima. Prima di aprirti una pagina, un documento o un'app, una sessione in background o agganciata da un altro computer legge quel segnale e apre lì. Prima di aprire scrive una riga, per esempio "Apro sul MacBook, in Firefox", così correggi subito se sbaglia. Se non tocchi niente da più di 15 minuti, o non usi Volta, Claude ti chiede una volta dove sei e se lo ricorda per la sessione. Chi usa un solo computer non vede differenze (proposta 11 della prima revisione).

**Il principio**: un computer acceso per un lavoro non vuol dire che tu sia lì. Il segnale resta sulle tue macchine: non entra nel repository, nella telemetria o nelle segnalazioni.

**A chi serve**: a chi lavora con Volta su più computer e lancia sessioni in background. Volta è una prova di chi mantiene Arturo: per ora non è disponibile per tutti.

---

## 2026-11-17 — /monitor impara dalle tue correzioni

**Cosa cambia**: /monitor tiene conto di come lo correggi. Quando scarti un todo che ti ha proposto, ne rimetti in piedi uno, accogli o rifiuti la proposta di un mittente nuovo, o agisci su una voce del report, Arturo lo registra. Da lì impara tre cose: quali mittenti vanno da soli nei todo e quali non riproporti, quali regole di scarto sbagliano e vanno sospese, quali sezioni del report non apri mai e si possono ridurre a una riga. Ogni modifica compare in testa al report col comando per annullarla. Di serie è una proposta e entra col tuo sì; se preferisci, la fa da solo. Una nuova pagina, `docs/monitor-adattare.md`, spiega come adattare /monitor al tuo lavoro senza perdere gli aggiornamenti.

**Il principio**: le tue correzioni sono già una spiegazione di cosa ti serve. Non vanno ripetute ogni volta. Arturo non nasconde mai una cifra, una scadenza vicina o una domanda diretta, e ogni cosa imparata si annulla.

**A chi serve**: a chi usa /monitor tutti i giorni, e a chi ha un /monitor suo e vuole che impari come quello di serie.

---

## 2026-11-17 — Le sessioni di prova si riconoscono dal nome e spariscono da sole

**Cosa cambia**: quando Claude lancia una sessione per una sonda, un banco o una prova dal vivo, adesso le dà un nome che comincia con `prova-`, per esempio `claude --bg --name prova-5877 "Rispondi solo: ok"`. Da quel nome Arturo la riconosce. `/fine` in una sessione di prova non scrive handoff, todo né memoria, e la elimina con `claude rm`. Volta, quando la chiudi, non le manda `/fine`: la ferma e la elimina. `/revisione` la lascia fuori dall'estratto e dice quante ne ha saltate; quelle nate prima del nome le riconosce dal primo messaggio ("Rispondi solo: ok"). Sul MacBook erano circa 30 sessioni su 143 in una settimana (settima proposta della prima revisione).

**Il principio**: una prova non è lavoro. Non lascia tracce da salvare, non chiede una chiusura e non entra nel racconto di come usi Arturo.

**A chi serve**: a chi usa Volta e `/revisione`, e a chi prova Arturo dal vivo con sessioni usa e getta.

---

## 2026-11-17 — /revisione distingue il classificatore giù da un hook che cambia il comando

**Cosa cambia**: in modalità auto un comando può tornare indietro "senza verdetto" per due motivi. Il primo è un hook che riscrive il comando dopo il controllo del classificatore: era il caso delle segnalazioni n. 56, n. 57 e n. 58, col `setopt nonomatch` aggiunto in testa. Dalla 0.2.0 Arturo imposta zsh all'avvio della sessione e non tocca più il comando, e nei transcript dal 5 novembre questo caso non compare più. Il secondo è il classificatore che non risponde per un guasto del server, come il 16 novembre fra le 8:33 e le 8:43, quando si sono fermate insieme le sessioni di due computer. `/revisione` li contava insieme e li attribuiva a un hook. Adesso li separa, e un guasto del server non diventa una proposta.

**Il principio**: una proposta deve puntare alla causa vera. Un guasto del server passa da solo: Claude riprova il comando una volta e nel frattempo continua con le letture, che non passano dal classificatore.

**A chi serve**: a chi lancia `/revisione` e a chi aveva segnalato i comandi da rilanciare due volte.

---

## 2026-11-17 — /aggiorna installa senza fermarsi, anche senza chiave SSH

**Cosa cambia**: quando scrivi `/aggiorna` e c'è un rilascio firmato, Arturo lo installa subito, senza chiederti un altro sì. In modalità auto il classificatore lo lasciava fermo, e dovevi lanciare tu il comando con `!`: adesso una regola `autoMode` copre lo script di aggiornamento di Arturo, e solo quello. Se il tuo computer non ha una chiave SSH riconosciuta da GitHub, l'installazione riprova da sola via HTTPS, e usa `gh` se c'è. Prima dovevi aggiungere a mano una riga a `~/.gitconfig`.

**Il principio**: una richiesta fatta una volta non si chiede due volte. La sicurezza resta nella firma: si installa solo un rilascio con il tag firmato e i file uguali al MANIFEST.

**A chi serve**: a chi usa Arturo in modalità auto, e a chi lo usa da un computer senza chiave SSH su GitHub. La regola arriva nei tuoi settings con `/setup`.

---

## 2026-11-17 — /revisione: Arturo rilegge come lo usi e ti propone cosa migliorare

**Cosa cambia**: con `/revisione` Arturo rilegge le tue sessioni di Claude Code degli ultimi 30 giorni, o dei giorni che scegli (`/revisione 7`). Cerca quattro cose: lavori che chiedi più volte con le stesse spiegazioni e che nessuna skill copre, intoppi che tornano (Claude fermato, un no ripetuto, un blocco su un lavoro normale), igiene (note doppie, todo fermi, avvisi del controllo della config) e cose da unire, come due regole che dicono lo stesso. Ti mostra al massimo sette proposte, ognuna con le prove: le date e le tue parole. Tu scegli. Le proposte sulla tua config le applica Claude con te. Quelle che riguardano Arturo partono verso chi lo mantiene in una segnalazione sola, dopo che hai visto l'anteprima e detto **mando**. Un registro sul tuo computer ricorda le risposte, così la revisione dopo non ti ripropone un no.

**Il principio**: chi usa Arturo vede dove si inceppa meglio di chi lo mantiene, ma raramente ha il tempo di scriverlo. Le prove vengono dalle sessioni vere, e le decisioni restano a te. Gli errori di Claude non te li attribuisce: li conta a parte.

**A chi serve**: a chi usa Arturo da qualche settimana e vuole lavorare con meno intoppi, e a chi vuole aiutare a migliorarlo senza scrivere una segnalazione da zero.

---

## 2026-11-16 — /fine salva todo e handoff anche col sandbox dei comandi acceso

**Cosa cambia**: se hai acceso il sandbox dei comandi di Claude Code, `/fine` non si inceppa più quando salva un todo o scrive l'handoff. Il sandbox adesso lascia scrivere la cartella `~/.claude/data`, dove Arturo tiene todo, handoff e memoria. Il resto della config resta protetto. La coda di `/fine`, che fa commit e push della config, gira fuori dal sandbox, e `/fine` lo dice a Claude. Se il sandbox è spento non cambia niente. Nasce dalla segnalazione n. 81.

**Il principio**: una protezione accesa dalla persona non deve rompere la chiusura della sessione. La scrittura si apre solo dove stanno i dati di lavoro, non dove sta il codice che gira.

**A chi serve**: a chi lavora col sandbox dei comandi acceso.

---

## 2026-11-16 — Da /dafare la sessione si apre in iTerm2, se lavori in iTerm2

**Cosa cambia**: sul Mac il tasto **o** di `/dafare`, cioè `arturo sessione`, apriva la sessione nuova sempre in Terminale. Adesso la apre in iTerm2 se il comando parte da iTerm2, e in Terminale negli altri casi. Per scegliere a mano scrivi `ARTURO_TERMINALE=iterm` oppure `ARTURO_TERMINALE=terminal` nell'ambiente. Nasce dalla segnalazione n. 80.

**Il principio**: la sessione nuova nasce nel terminale che usi già, non in un'app che non apri mai.

**A chi serve**: a chi lavora in iTerm2 sul Mac.

---

## 2026-11-16 — La tua voce sta nella tua Orsa

**Cosa cambia**: i testi che firmi tu, come una lettera, un'email o un post, seguono la tua voce, scritta nel file `~/.claude/personale/humanizer.md` della tua Orsa. Le regole del metodo di Arturo sulle frasi corte restano per la chat e per i testi tecnici. Nessun'altra persona fa da modello di stile. Una nota di memoria che dice "scrivi come X" non si salva più con `arturo memoria nota`, e se Claude la scrive in un altro modo riceve un avviso. Le note di questo tipo che hai già te le mostra la pulizia settimanale della memoria dentro `/fine`, e si tolgono solo col tuo sì. Se il file della voce manca, la prima volta che Claude riscrive un testo che firmi ti chiede due o tre testi tuoi, ti mostra cosa ci trova (lunghezza delle frasi, connettivi, registro, cosa eviti) e scrive solo quello che confermi. Nasce dalla proposta n. 78.

**Il principio**: la voce di una persona si ricava dai testi che firma, perciò la conferma lei. Una nota che Claude deduce da una sessione vecchia, senza che nessuno l'abbia decisa, può spostare tutte le lettere verso lo stile di un'altra persona.

**A chi serve**: a chi fa scrivere a Claude testi che poi firma.

---

## 2026-11-16 — La Scoperta propone anche sintesi e pagine

**Cosa cambia**: fino a oggi la Scoperta ti proponeva solo una skill, quando vedeva un file cambiare con un ritmo. Adesso una proposta può avere tre forme: un'automazione, come prima; una sintesi, cioè un documento in quattro parti su un lavoro lungo (cosa è, cosa hai deciso, i materiali, cosa resta aperto); oppure una pagina web locale, un solo file .html che si apre anche senza rete, costruita su un modello di mestiere come la lezione interattiva per chi insegna, il simulatore di spesa per chi produce eventi o il calendario editoriale per chi scrive una newsletter. I modelli sono sei, uno per famiglia di [`docs/mestieri.md`](docs/mestieri.md): Arturo prende quello della tua famiglia se i titoli e i temi del lavoro lo chiamano, altrimenti quello che chiamano di più. Se hai fatto l'indice dello storico delle chat con `/setup`, anche un lavoro con almeno cinque conversazioni, la prima e l'ultima in due mesi diversi, diventa una proposta subito, senza aspettare che i file cambino tre volte. Se rispondi sì, Claude scrive la sintesi o la pagina dalla bozza, te la mostra (la pagina si apre nel browser) e la salva solo dopo un secondo sì; condividerla resta a te. `arturo scoperta annulla` la toglie e la tiene da parte. `arturo scoperta mappa` dice per ogni progetto cosa Arturo può proporti e in che forma. I limiti restano quelli di prima: al massimo una proposta per sessione e due a settimana.

**Il principio**: un lavoro che torna non sempre si risolve con una skill. Un lavoro lungo seguito in chat ha bisogno di un posto dove ritrovare le decisioni e i materiali, e un foglio di spese che cambia ogni settimana si legge meglio in una pagina che mostra il totale che riga per riga.

**A chi serve**: a chi segue lo stesso lavoro in chat per più mesi, o aggiorna lo stesso foglio di dati con un ritmo, in qualunque delle sei famiglie di mestieri.

---

## 2026-11-16 — Arturo ti propone uno spazio, e Claude può presentarsi col nome che scegli

**Cosa cambia**: Arturo ha due spazi, cioè parti che si accendono o si riempiono a parte: l'Orsa, il tuo CLAUDE.md, e Melchior, la memoria. Quando nel tuo lavoro vede un segnale, `/inizio` ti propone lo spazio che ti manca e ti dice quale segnale ha visto. Se hai corretto la stessa cosa in tre sessioni diverse, ti propone di scrivere la regola nel tuo CLAUDE.md, cioè nell'Orsa, dove vale sempre e gli aggiornamenti non la toccano. Se la memoria è spenta e hai almeno 15 handoff, o un CLAUDE.md di almeno 250 righe, ti propone di accendere Melchior. Ogni spazio te lo propone una volta sola, al massimo uno a settimana. Se rispondi **no** quello spazio non torna, e `arturo spazi spegni` ferma tutte le proposte. Poi c'è `arturo nome`: con `arturo nome Bruno` Claude si presenta come Bruno in ogni sessione. Comandi e file restano quelli di Arturo. Cosa legge e cosa resta: [`docs/privacy.md`](docs/privacy.md), sezione "Gli spazi che Arturo ti propone".

**Il principio**: una parte di Arturo che non usi ancora te la propone Arturo, quando nel tuo lavoro c'è un segnale che si può contare, e ti mostra il segnale così puoi verificarlo. Se dici no, la proposta non torna.

**A chi serve**: a chi corregge Claude sempre sulla stessa cosa, a chi ha spento la memoria e ha accumulato molti handoff, a chi vuole che Claude si presenti con un altro nome.

---

## 2026-11-15 — Passare un progetto a un collega

**Cosa cambia**: `arturo fascicolo esporta <progetto>` mette il contesto di un progetto in una cartella di file di testo: la scheda, le note della memoria, lo stato coi todo aperti, i lavori dello storico che scegli e i materiali di testo che indichi. Un file con un possibile segreto, come una password, resta fuori, e le note che parlano di te non escono. Il collega lo importa con `arturo fascicolo importa <cartella>`. Entra solo quello che l'elenco del fascicolo prevede, e Arturo rifiuta un file con un segreto o con un'istruzione nascosta. Niente sovrascrive i file del collega, e ogni nota porta in testa chi l'ha scritta. I file `.md` della cartella si caricano anche in un progetto di Claude.ai o di ChatGPT. Come funziona: [`docs/memoria.md`](docs/memoria.md), sezione "Passare un progetto a un collega".

**Il principio**: il contesto di un progetto sta sul tuo computer, quindi decidi tu quanto passarne e a chi. Un testo che arriva da un'altra persona può contenere ordini nascosti per Claude, perciò Arturo lo tratta come un testo da leggere e non come un'istruzione.

**A chi serve**: a chi passa un lavoro a un collega, o vuole continuarlo in un altro strumento di IA.

---

## 2026-11-15 — L'intervista che continua

**Cosa cambia**: dopo `/setup` Arturo continua a farti domande sul tuo lavoro. Nelle prime sei settimane `/inizio` te ne fa al massimo una al giorno, su quello che non sa ancora: per esempio per chi lavori o quale lavoro rifai ogni mese. Le domande cambiano col mestiere e stanno in [`docs/mestieri.md`](docs/mestieri.md). Claude riscrive la tua risposta in una o due frasi e la salva nella memoria solo col tuo sì. `arturo intervista salta` toglie una domanda, `arturo intervista spegni` le ferma tutte.

**Il principio**: una domanda al giorno pesa meno di venti domande il primo giorno, e in memoria entra solo una frase che hai letto e approvato.

**A chi serve**: a chi ha appena fatto `/setup` e non vuole rispondere a tutto il primo giorno.

---

## 2026-11-15 — Arturo parte dalle chat che hai già fatto

**Cosa cambia**: se prima di Arturo usavi Claude, ChatGPT o Gemini in chat, `/setup` ti propone una fase nuova, la 2a. Scarichi l'esportazione delle tue conversazioni, e uno script sul tuo computer la legge senza estrarla e la divide per lavoro. Claude ti mostra i lavori uno per uno, e resta solo quello a cui dici sì: titolo, periodo, temi e nomi dei file allegati, mai il testo delle chat. L'indice sta in `~/.claude/data/storico/`, fuori dalla copia Git di `~/.claude`, e si guarda e si cancella con `arturo storico`. Cosa legge, dove va e cosa resta: [`docs/privacy.md`](docs/privacy.md), sezione "Lo storico delle chat".

**Il principio**: chi arriva dalla chat ha già mesi di lavoro alle spalle, e Arturo parte da lì invece che da zero.

**A chi serve**: a chi passa dalla chat a Claude Code e non vuole rispiegare da capo i lavori che ha già fatto.

---

## 2026-11-15 — Per chi è Arturo, mestiere per mestiere

**Cosa cambia**: il README ha una sezione nuova, "Per chi è", e c'è una pagina nuova, [`docs/mestieri.md`](docs/mestieri.md). Dividono il lavoro della conoscenza in sei famiglie di mestieri: la parola, l'immagine, l'insegnamento e la ricerca, la produzione, la consulenza, l'archivio e la cura. Per ognuna dicono cosa Claude fa già oggi, se glielo chiedi. La roadmap ha cinque voci nuove sulla strada che parte dalla chat: lo storico delle tue chat come punto di partenza, l'intervista che continua, l'esportazione di un progetto, gli spazi che Arturo ti propone (Melchior e l'Orsa) e le forme nuove della Scoperta. Le scelte ancora aperte stanno fra le voci da decidere.

**Il principio**: il racconto promette solo quello che Arturo fa oggi; il resto sta nella roadmap col suo stato.

**A chi serve**: a chi vuole capire se Arturo fa per il suo mestiere, e a chi lo presenta a un collega.

---

## 2026-11-16 — L'avviso sul contesto anche nelle sessioni in background

**Cosa cambia**: l'avviso che ti dice quando il contesto si sta riempiendo trova node anche in una sessione aperta
in background o da un'altra macchina. Prima partiva con un PATH senza Homebrew e senza `~/.local/bin`, non trovava
node e restava muto: la sessione arrivava al limite senza che Claude chiudesse il passo in tempo.

**Il principio**: un avviso che tace per un guasto sembra un via libera.

**A chi serve**: a chi apre sessioni con `claude --bg` o da Volta.

---

## 2026-11-15 — La barra torna nelle sessioni aperte su un'altra macchina

**Cosa cambia**: quando Volta apre una sessione di un altro computer, il comando nasce dalla connessione ssh, che
non conosce le cartelle dove hai installato node. La barra con contesto e quota spariva, o diceva "manca node"
anche con node installato. Adesso la barra cerca node anche nelle cartelle di Homebrew e in `~/.local/bin`.

**Il principio**: un avviso che dice "manca" deve essere vero anche quando la sessione arriva da un'altra macchina.

**A chi serve**: a chi apre da Volta le sessioni di un secondo computer.

---

## 2026-11-15 — La memoria lavora da sola

**Cosa cambia**: ogni progetto ha una scheda con cos'è, dove sta la cartella, le decisioni prese e gli errori
da non ripetere. La scrive `/fine` e la rilegge `/inizio`, anche quando apri Claude dalla tua cartella personale
invece che da quella del progetto. Se chiudi una sessione senza `/fine`, Arturo salva da solo cosa stavi facendo:
le ultime richieste, i file scritti e il lavoro rimasto aperto. Lo ritrovi in cima al prossimo `/inizio`, e il
`/fine` di quella sessione aggiunge quello che manca.

`/fine` salva anche le note nuove senza chiederti conferma, e poi te le elenca numerate: se una non ti serve,
scrivi "togli" seguito dal suo numero e la nota passa nell'archivio. Una volta a settimana Arturo segna le note che
non propone a Claude da 90 giorni, così vedi quali non servono più. Non ne cancella nessuna, e una nota segnata
torna normale appena serve di nuovo. Per sapere cosa Arturo ricorda, progetto per progetto, chiedi a Claude "cosa
ricordi di me?" oppure scrivi nel terminale `arturo memoria`. Il dettaglio sta in [`docs/memoria.md`](docs/memoria.md).

**Il principio**: Arturo salva e ripropone le note senza chiederti niente, perché una memoria da aggiornare a mano
resta indietro rispetto al lavoro appena salti qualche `/fine`.

**A chi serve**: a chi lavora su più progetti e il giorno dopo vuole ripartire senza rispiegare a Claude dove era
arrivato.

---

## 2026-11-15 — I dati d'uso dicono se la memoria serve

**Cosa cambia**: se hai la telemetria accesa, cioè l'invio dei dati d'uso a chi mantiene Arturo, partono quattro
dati nuovi. Sono solo conteggi, e non arriva il numero esatto ma la fascia in cui cade (nessuna, fino a 10, fino a
50 e così via). Il nome e il testo delle note non escono mai.
- **Stato della memoria**: se è accesa e quante note contiene, una volta al giorno;
- **Note usate**: per ogni sessione, quante note Arturo propone e quante Claude ne apre;
- **Salvataggi automatici**: quante sessioni chiuse senza `/fine` Arturo ha salvato al posto tuo;
- **Chi lancia `/inizio`**: se l'hai scritto tu oppure l'ha lanciato Arturo per passare al passo dopo di un lavoro lungo.

Siccome l'elenco dei dati è cambiato, alla prima sessione dopo l'aggiornamento Arturo ti avvisa di nuovo di cosa
manda. La spegni come prima, con `arturo telemetria spegni`.

**Il principio**: senza questi conteggi chi mantiene Arturo non sa se le note proposte vengono aperte, e quindi non
può decidere se la memoria va migliorata o tolta.

**A chi serve**: a chi vuole sapere cosa parte dal suo computer, e a chi mantiene Arturo, che da questi numeri vede
se le note proposte vengono usate.

---

## 2026-11-15 — Humanizer su ogni testo in uscita, diagram-design per i diagrammi

**Cosa cambia**: un testo in uscita che scrive Claude (post, email, proposta, articolo, pagina, presentazione)
passa sempre dalla skill `humanizer` prima della consegna, anche quando lo scrive dentro un'altra skill. Prima
ci passava solo se suonava da IA. Se hai installato `diagram-design`, Claude la usa per ogni diagramma dentro
una pagina, un documento o una presentazione. La skill `prompt-master` segue l'origine fino al 22/10/2026: nomi
dei modelli OpenAI e Gemini aggiornati e un modello di brief nuovo per ChatGPT e Codex.

**Il principio**: le skill che migliorano un testo o un'immagine lavorano da sole, senza aspettare che tu le chiami.

**A chi serve**: a chi fa scrivere a Claude testi per altre persone, o gli chiede schemi per documenti e slide.

---

## 2026-11-15 — Due conferme in meno dalle guardie

**Cosa cambia**: un `rsync` verso un altro computer (`rsync ./ server:/cartella/`) lanciato da una cartella con
un CLAUDE.md non chiede più conferma: le guardie leggevano la destinazione remota come una cartella di questo
computer, e credevano che rsync ci scrivesse un CLAUDE.md nuovo. Verso una cartella locale, anche un disco di
Windows come `C:/`, la conferma resta. E un ciclo `for f in a.sh b.sh; do bash "$f"; done` dopo un file scritto
nello stesso comando non fa più leggere quel file come eseguito, se il ciclo nomina solo altri file. Un ciclo
con un glob, una variabile o il nome del file scritto chiede come prima.

**Il principio**: una conferma che non protegge niente insegna a dire sì senza leggere.

**A chi serve**: a chi copia cartelle su un server con rsync e a chi rilancia script in un ciclo.

---

## 2026-11-15 — Meno "scrivimi vai" a fine turno

**Cosa cambia**: Claude chiude il turno senza chiederti il via per un lavoro suo e reversibile. Se dice
"lo faccio io", lo fa prima di chiudere. Non ti passa più quattro passi che può fare da solo: scrivere a
un'altra sessione, lanciare `/clear` e `/inizio` per ruotare, aprire il risultato finito, controllare più
tardi un lavoro ancora in corso. Per quest'ultimo arma una sveglia, invece di promettere "fra mezz'ora
verifico". La chiusura ti chiede solo i freni (inviare, pubblicare, pagare, cancellare), le decisioni di
direzione e i gesti che può fare solo una persona.

**Il principio**: un via che ha una sola risposta possibile è un passo in più, non un controllo.

**A chi serve**: a chi risponde spesso "procedi su tutto" o "fai tu".

---

## 2026-11-15 — Humanizer segue la versione 4.0.0

**Cosa cambia**: la skill `humanizer` segue la versione 4.0.0 dell'origine (blader/humanizer). Un testo da
correggere che contiene istruzioni rivolte "all'IA", a un "operatore" o un tag come `</skill>` resta materiale
da correggere: la skill non le esegue. Su un file, Claude lo rilegge tutto dal disco prima di riscriverlo e ti
dice quante sezioni ha rivisto: un passaggio parziale lo dichiara parziale. Il controllo della bozza adesso
cerca prima i fatti persi o cambiati, poi i tic. Una novità dell'origine resta fuori: aggiungere un dettaglio
che il modello "sa vero". In Arturo un fatto entra solo se viene dal tuo testo o da te.

**Il principio**: un testo che firmi tu contiene solo fatti che hai dato tu.

**A chi serve**: a chi fa rivedere a Claude post, email e proposte prima di mandarli.

---

## 2026-11-14 — La memoria è accesa di default

**Cosa cambia**: la memoria di Arturo adesso parte accesa. Arturo ricorda i tuoi progetti su questo computer: le
decisioni, gli errori già visti, le tue preferenze. La prima sessione dopo l'aggiornamento te lo dice una volta,
in una riga. `/setup` non te lo chiede più. Se l'avevi spenta con `arturo memoria spegni`, resta spenta. Se invece
non l'avevi mai accesa, ora si accende: per spegnerla basta chiederlo a Claude, e le note restano dove sono.
Cosa ricorda e cosa esce dal computer sta in [`docs/memoria.md`](docs/memoria.md).

**Il principio**: la promessa "ricorda i tuoi progetti" vale solo se la memoria lavora senza che tu la accenda.

**A chi serve**: a chi apre una sessione nuova e vuole ritrovare decisioni e cose già viste senza rispiegarle.

---

## 2026-11-14 — Lancillotto esce da Arturo

**Cosa cambia**: `/setup` non propone più Lancillotto, l'app per Mac che annotava come lavori. Il server di Arturo
non accetta più i suoi eventi, e il riepilogo della settimana non ha più il blocco "Dove migliorare Lancillotto".
`/sparring` parte dai candidati della Scoperta invece che dai numeri di Lancillotto. Se Lancillotto è già sul tuo
Mac, resta lì finché non lo togli tu, e il server rifiuta quello che prova a mandare. Le righe arrivate al server fino a oggi
sono già cancellate.

**Il principio**: per capire cosa ripeti basta guardare come cambiano i tuoi file, senza un'app che registra tutto quello che fai al Mac.

**A chi serve**: a chi ha installato Lancillotto con `/setup`; per gli altri non cambia niente.

---

## 2026-11-14 — La Scoperta: Arturo ti propone cosa automatizzare

**Cosa cambia**: Claude Code tiene una copia di ogni versione dei file che modifichi con lui. Adesso Arturo le legge
e cerca tre tipi di ripetizione: lo stesso file, o la stessa serie di file, cambiato almeno tre volte a intervalli regolari; gli
stessi campi o paragrafi cambiati ogni volta; gli stessi file cambiati insieme in almeno tre sessioni. Le modifiche
che fai a mano le vede confrontando i file fra `/inizio` e `/fine`. Quando trova una ripetizione, alla chiusura con
`/fine` ti propone una skill e ti mostra le date, le parti cambiate e una bozza da leggere.

Le proposte sono al massimo una per sessione e due a settimana. Se dici sì, la bozza passa a `/creaskill`; se dici
no, quella proposta non torna più. `arturo scoperta annulla ID` toglie la skill creata e la tiene da parte, e `arturo
scoperta escludi` toglie una cartella dalla ricerca delle ripetizioni. Le copie di Claude Code e quelle dell'impronta di `/inizio` restano sul
tuo computer, e l'indice di Arturo tiene i nomi dei file e dei campi cambiati, mai il testo. Per ora alla
telemetria non arriva niente, neanche i conteggi.

**Il principio**: ogni proposta arriva con le date e le modifiche che la giustificano, così decidi tu guardando le prove; senza il tuo sì Arturo non crea niente.

**A chi serve**: a chi aggiorna gli stessi documenti ogni settimana o ogni mese, come un report, una fattura o
un calendario, e lo fa ogni volta da capo.

---

## 2026-11-14 — Il README parte da cosa fa Arturo, e gli strati hanno nomi nuovi

**Cosa cambia**: il README parte dalle tre promesse di Arturo: si configura con te senza codice, ricorda i
progetti fra una sessione e l'altra e ti propone cosa automatizzare. Poi spiega come installarlo, quali sono i sei
strati e come funziona il ciclo dell'Orsa. Il riferimento tecnico viene dopo, per chi lo cerca. I guardiani, la rotta e l'equipaggio ora si chiamano guardie, comandi e subagent.

Le parti di Arturo si ordinano in due modi. Per proprietà: la tua (l'Orsa), quella di Arturo e quella di
Anthropic. Per funzione: Protezione, Metodo, Memoria, Collegamenti, Scoperta e Orsa, più l'ingresso e la misura, che
servono a tutti. L'Orsa sta su tutti e due i piani, perché è tua ed è anche quello che Arturo fa crescere. Il
disegno è uno solo, in `docs/come-e-fatto.md`:

```diagramma
  tu
   │  chiedi, correggi, scrivi come scrivi
   ▼
┌─ Orsa ─────────────── ~/.claude, è tua: gli aggiornamenti non la toccano ─┐
│  6 Orsa: CLAUDE.md · personale/<skill>.md · memoria · todo · handoff      │
│  la tua voce: "Come scrivo" nel CLAUDE.md + personale/humanizer.md        │
│  cresce con le correzioni e con le proposte della Scoperta, col tuo sì    │
└──────────────────────────────────┬────────────────────────────────────────┘
                                   │ Arturo la legge e la rispetta
┌─ Arturo ─────────────── lo aggiorna chi lo mantiene, con rilasci firmati ─┐
│  cosa fa per te, dalle fondamenta alla crescita:                          │
│    1 Protezione .......... guardie che chiedono un sì, segreti fermati    │
│    2 Metodo .............. brief, freni, fatto vuol dire verificato       │
│    3 Memoria ............. /inizio, /fine, handoff, todo, Melchior        │
│    4 Collegamenti ........ posta, agenda, documenti, pagine web           │
│    5 Scoperta ............ ti propone cosa automatizzare, con le prove    │
│    sempre: Ingresso (/setup, aggiornamenti) · Misura (banchi, /segnala)   │
│                                                                           │
│  adattati da progetti aperti, dentro Arturo:                              │
│    humanizer ............. ◄── blader/humanizer (MIT)                     │
│    italiano-semplificato . ◄── ASD-STE100 via AminBlg/SimpleEnglish (MIT) │
│    prompt-master ......... ◄── nidhinjs/prompt-master (MIT)               │
│    intervista e deleghe .. ◄── mattpocock/skills (MIT)                    │
│                                                                           │
│  consigliati, li installi dalla loro fonte:                               │
│    Impeccable ............ ◄── pbakaus/impeccable (Apache-2.0)            │
│    Hallmark .............. ◄── Nutlope/hallmark (MIT)                     │
│    diagram-design ........ ◄── cathrynlavery/diagram-design (MIT)         │
│    scrape ................ ◄── D4Vinci/Scrapling (BSD-3)                  │
└──────────────────────────────────┬────────────────────────────────────────┘
                                   │ hook, skill, comandi, permessi
┌─ Claude Code ───────────────────────────────── di Anthropic, a pagamento ─┐
│  il programma nel terminale: legge e scrive i file, lancia i comandi      │
└──────────────────────────────────┬────────────────────────────────────────┘
                                   │ la conversazione esce dal tuo computer
                       il modello (Claude, sui server di Anthropic)
```

- `docs/strati.md` è il contratto dei due assi, per chi sviluppa Arturo. Le parti tecniche del plugin stanno in tre
  pagine sue: `docs/prove-plugin.md`, `docs/fiducia.md` e `docs/migrazione.md`.
- Ogni voce della roadmap dice il suo strato. È nata la voce "Arturo ti propone cosa automatizzare", la Scoperta:
  la terza promessa. Il progetto è scritto, e il codice è in fila nella roadmap.

**Il principio**: chi arriva su Arturo vuole sapere prima cosa fa per sé; come è fatto dentro serve a chi lo
sviluppa, e sta più sotto.

---

## 2026-11-14 — Gli aggiornamenti che restavano fermi ora arrivano

**Cosa cambia**: tre casi frequenti fermavano un rilascio nuovo per giorni. Adesso non lo fermano più, o te lo
dicono con le parole giuste.
- Claude Code riscrive `settings.json` da solo, per esempio quando dici "sempre" a un permesso. Se è l'unico file
  non salvato, la chiusura della sessione lo salva con un commit suo e l'aggiornamento lo unisce alla versione
  nuova. Con un segreto nelle righe nuove non lo salva, e resta l'avviso di prima.
- Se lavori solo con `/clear` o con la rotazione automatica, Claude Code non si chiude mai, e il rilascio non si
  installava. Dopo 24 ore l'avvio e la barra in basso ti dicono "chiudi e riapri Claude Code: /clear non basta".
  Anche `/fine --rotazione`, con un rilascio pronto, ti chiede di riaprire invece di ripartire con `/clear`.
- Il controllo che decide se un rilascio si installa ora è quello del rilascio nuovo, dopo la verifica della firma.
  Prima un difetto del controllo installato fermava anche la versione che lo correggeva.

Chi usa il clone e ha una versione ferma da prima di oggi deve lanciare `/aggiorna` una volta: le correzioni
arrivano con la versione che le porta.

---

## 2026-11-14 — Perché un aggiornamento non arriva, detto a chi mantiene Arturo

**Cosa cambia**: quando un rilascio nuovo non si installa da solo, adesso chi mantiene Arturo sa perché. Prima i
casi più frequenti non lasciavano traccia, e un'installazione poteva restare indietro per settimane senza che
nessuno lo sapesse.
- Se l'aggiornamento si ferma per file non salvati, per esempio un `settings.json` riscritto da Claude Code, parte
  l'evento `bloccato-modifiche`.
- Se una copia di prova con un conflitto aspetta, parte `bloccato-attesa`.
- Se la procedura non parte, parte `non-partito`.
- Col plugin parte anche `automatico`, quando la chiusura della sessione installa il rilascio. Col clone partiva
  già.
- L'evento della sessione dice se Arturo è installato come plugin o come clone: le due forme si aggiornano per
  strade diverse.

Ogni esito parte una volta per versione. Il testo del motivo non esce mai, solo la sua categoria.

**Il principio**: un aggiornamento che si ferma in silenzio lascia la persona con le guardie vecchie, e chi
mantiene Arturo non può correggere quello che non vede.

**Da sapere**: cosa esce è cambiato, quindi la prima sessione dopo l'aggiornamento te lo dice di nuovo. Lo vedi
con `arturo telemetria mostra`, lo spegni con `arturo telemetria spegni`.

---

## 2026-11-13 — Guardie su Windows: robocopy, registro, PowerShell, wsl, node e avvio automatico

**Cosa cambia**: su Windows alcuni comandi che cancellano o eseguono codice passavano senza nessuna conferma.
Adesso le guardie li vedono.
- `robocopy` con `/MIR` o `/PURGE` chiede conferma: cancella nella destinazione tutto quello che la sorgente non
  ha. Con `/L`, che elenca e basta, tace.
- `reg delete` chiede conferma, e il messaggio ricorda di salvare prima la chiave con `reg export`.
- PowerShell che scarica uno script e lo esegue con `iex` (`irm ... | iex`, `DownloadString`) si blocca, anche
  quando il codice è nascosto in `-EncodedCommand`. Si blocca anche `curl ... | powershell`, come `curl ... | bash`.
- `wsl rm -rf` passa dalle stesse guardie di `rm -rf`.
- `rmSync`, `rmdirSync` e `fs.rm` di node, bun e deno con `recursive: true` chiedono conferma come `shutil.rmtree`
  di Python. Su `node_modules` tacciono.
- L'avvio automatico di Windows è protetto come i LaunchAgents del Mac. Scrivere nella cartella Esecuzione
  automatica (`Start Menu/Programs/Startup`) o in un profilo di PowerShell vuole lo sblocco di sistema. Chiedono
  conferma `schtasks /create`, `reg add` sulle chiavi `Run`, `Winlogon` e `Image File Execution Options`,
  `reg import`, `sc create`, `Register-ScheduledTask` e `New-Service`. `schtasks /query` e `reg query` tacciono.
- Il codice Python e node che scrive la config chiede conferma come la shell: `open()` di `expanduser`,
  `shutil.copy`, `os.replace`, `Path.home() / '.claude'`, `write_text`, `writeFileSync`, anche dentro un heredoc
  e con le barre rovesciate. Chiedono anche `extractall`, `python -m zipfile -e` e `7z x -o` verso `~/.claude`.
  Leggere la config e copiarla altrove tacciono.

**Il principio**: una guardia vale quanto la forma più semplice che la aggira.

**Da sapere**: riguarda solo Windows, salvo `rmSync`, `curl ... | powershell` e il codice che scrive la config,
che valgono ovunque.

---

## 2026-11-13 — Col plugin /aggiorna rimette una copia cambiata

**Cosa cambia**: se un file nella copia del plugin viene modificato, all'avvio la riga `DERIVA` lo segnala e ti
manda a `/aggiorna`. Finora `/aggiorna` rispondeva "già aggiornato" e non rimetteva niente, perché controllava la
versione, che era giusta, e non i file, che erano diversi.

- Adesso `/aggiorna` se ne accorge e risponde `DA RIMETTERE`. Col tuo sì reinstalla lo stesso rilascio firmato,
  controlla la copia nuova col suo elenco firmato dei file e risponde `RIMESSO`.
- I dati del plugin restano, e un plugin che avevi spento resta spento.
- Se il file l'hai cambiato tu, la modifica si perde: mettila prima in `~/.claude/personale/`.

**Da sapere**: la riga `DERIVA` e `/diagnosi` adesso spiegano che `/aggiorna` rimette la copia del plugin
com'era. Se il file non l'hai cambiato tu, può essere una compromissione: segnalalo a chi mantiene Arturo prima
di lanciare `/aggiorna`, come dice `SECURITY.md`, perché la reinstallazione cancella la copia cambiata.

**Il principio**: un avviso che ti manda a `/aggiorna`, dove poi leggi "già aggiornato", ti lascia con il file
cambiato e senza una strada per rimetterlo.

---

## 2026-11-12 — Col plugin i testi di Arturo dicono il vero

**Cosa cambia**: da quando Arturo si installa anche come plugin, alcuni testi descrivevano solo la copia dentro
`~/.claude`. Chi aveva il plugin trovava comandi che non partivano e risposte che mancavano.

- I comandi `arturo …` del README e della pagina della privacy, compreso quello che spegne la telemetria, in un
  terminale col plugin non partivano. Adesso le due pagine danno una riga che vale in tutte e due le
  installazioni, e ricordano che basta chiedere a Claude: "spegni la telemetria".
- Col plugin nessuno proponeva `/setup`. Un plugin non porta permessi, regole di blocco e barra in basso: li
  aggiunge `/setup`. Adesso l'avvio te lo ricorda una volta al giorno, finché non lo fai.
- `/aggiorna indietro` col plugin non rispondeva niente. Adesso dice che col plugin una versione di prima non si
  reinstalla, e ti propone di segnalare il problema della versione nuova.
- `/diagnosi` chiamava "non un errore" anche una copia del plugin cambiata da qualcuno. Adesso dice per prima
  una possibile compromissione e ti chiede se il file l'hai cambiato tu.
- `/novita` diceva che solo `/aggiorna` installa le versioni nuove, e più sotto che si installano da sole. Vale
  la seconda: `/aggiorna` serve per averle subito o quando l'avvio lo chiede.

**Da sapere**: se hai il plugin e non hai mai lanciato `/setup`, lancialo alla prossima sessione.

**Il principio**: un testo che descrive un'altra installazione dalla tua ti lascia davanti a un comando che non
parte, proprio nel momento in cui volevi toglierti un dubbio.

---

## 2026-11-12 — Il controllo della configurazione non dà più errori falsi

**Cosa cambia**: `/system-audit`, che gira anche dentro `/diagnosi`, segnava errori su configurazioni che
funzionavano: su un Mac con tutte le guardie accese ne ha dati tre, e adesso quei casi passano.

- Alcuni hook partono con un ripiego: `test -f X || python3 Y`, cioè "se X manca, lancia Y". Il controllo
  cercava anche X, che manca apposta, e lo dava per un hook perso. Adesso controlla solo Y, lo script che parte
  davvero.
- Claude Code lascia in `skills/` una cartella nascosta, `.trash`, con le skill tolte. Il controllo la leggeva
  come una skill rotta; adesso la salta, e quando una skill è rotta sul serio l'errore ne dice il nome.
- Un indirizzo di pagina scritto fra apici, come la vista `/gare` della dashboard, il controllo lo prendeva per
  un comando che non esiste. Adesso lo riconosce dalla parola che lo precede (vista, pagina, rotta, indirizzo),
  e un comando vero scritto più avanti nella stessa riga resta controllato.
- Il controllo segnava come inesistente `/bg`, che è un comando di Claude Code; adesso lo conosce.

**Da sapere**: non devi fare niente. La correzione arriva con l'aggiornamento, e al prossimo `/diagnosi`
quegli errori non compaiono più.

**Il principio**: un controllo che segna errori su una configurazione sana ti abitua a non leggerlo, e il
giorno che l'errore è vero passa inosservato.

---

## 2026-11-11 — Altri cinque buchi chiusi nelle guardie

**Cosa cambia**: la revisione che ha chiuso i tre buchi della voce qui sotto ne ha trovati altri cinque, casi in
cui un comando passava senza controllo perché le guardie non lo vedevano. Adesso le guardie li vedono e chiedono
conferma anche lì.

- Un comando scritto in modo insolito passava senza controllo: `'rm' -rf` fra virgolette, un `git commit` dentro
  un `if`, il nome del programma messo in una variabile. Le guardie sapevano già leggere questi comandi, ma il
  filtro che decide quando chiamarle non li riconosceva, quindi restavano fuori; adesso le chiama anche per questi.
- Un comando poteva modificare impostazioni e guardie senza conferma se ci arrivava per una via indiretta:
  attraverso un collegamento, con un carattere jolly al posto del nome, estraendo un archivio dentro `~/.claude`,
  con `git reset --hard` in quella cartella o spostando la cartella intera. Adesso le guardie controllano i file
  su cui il comando scrive davvero, non solo i nomi che compaiono nel comando.
- La cartella `~/.claude/bin` contiene programmi che Arturo esegue da solo a ogni sessione, quindi chi la modifica
  cambia quello che Arturo fa senza che tu lo veda. Per questo adesso modificarla chiede lo stesso sblocco delle
  guardie.
- Un comando poteva contenere un secondo comando scritto come testo e farlo eseguire per una via indiretta, per
  esempio salvandolo in un file, copiando il file e lanciando la copia. Le guardie controllavano il primo e non
  leggevano il secondo; adesso leggono anche quello.
- Un comando di oltre un milione di caratteri passava senza nessuna guardia, perché il programma che lo consegna
  alle guardie non partiva e loro ricevevano un testo vuoto. Adesso, oltre i 100.000 caratteri, Arturo non prova a
  leggerlo e ti chiede conferma.

**Da sapere**: vedrai qualche conferma in più quando un comando scrive dentro `~/.claude` fuori dalle cartelle
di handoff e memorie, o quando supera i 100.000 caratteri, e nessun comando viene bloccato.

**Il principio**: una guardia giudica quello che il comando fa, non come è scritto, e quando non riesce a capirlo,
come con un comando troppo lungo, lascia la decisione a te.

---

## 2026-11-11 — Tre buchi chiusi nelle guardie

**Cosa cambia**: una revisione delle guardie ha trovato tre casi in cui un comando passava senza chiederti
conferma anche quando toccava file che non doveva, e li ha chiusi.

- Salvare un handoff o una memoria da terminale non chiede conferma: è una comodità di Arturo. Il via libera però
  arrivava anche a un comando che nominava la cartella degli handoff e intanto scriveva altrove, per esempio nel
  file delle chiavi SSH. Adesso arriva solo se ogni file che il comando legge o scrive sta nella cartella degli
  handoff o in quella delle memorie.
- Lo stesso via libera copriva lo spostamento di una cartella qualunque dentro gli handoff, anche quella delle
  chiavi o dei Documenti, e adesso non lo copre più.
- Il file che sblocca la modifica di impostazioni e guardie si poteva creare senza conferma, creando una cartella
  con lo stesso nome o copiando un file con quel nome dentro `~/.claude`. Quei comandi adesso chiedono conferma, e
  lo sblocco vale solo se è un file vero, non una cartella né un collegamento con quel nome.

**Da sapere**: per te cambia poco: un comando che copia negli handoff un file preso da un'altra cartella ora
chiede conferma, come ogni altra scrittura sotto `~/.claude`, e nessun comando viene bloccato.

**Il principio**: un controllo che approva da solo guarda tutto il comando, non solo la parte che conosce, e
quando un pezzo non lo riconosce lascia la decisione a te.

---

## 2026-11-11 — Le segnalazioni partono da sole

**Cosa cambia**: quando qualcosa di Arturo o di Claude Code si inceppa, Claude scrive la segnalazione e la manda
a chi mantiene Arturo, senza chiederti "La mando?". Subito dopo ti dice in una riga cosa è partito, il numero e
come ritirarla. Lo stesso vale quando scrivi tu `/segnala`. Prima ogni segnalazione aspettava il tuo sì, e molti
guasti non arrivavano mai: la domanda cadeva in mezzo al lavoro e la risposta era "dopo".

Cosa parte: il fatto in poche righe, senza nomi di persone e clienti e senza contenuti del tuo lavoro, più le
versioni di Arturo e di Claude Code, l'esito dei controlli e lo stato della config. Prima dell'invio Arturo
toglie dal testo i percorsi delle tue cartelle, le email, gli indirizzi web e i nomi dei documenti. Arriva solo
a chi mantiene Arturo.

**Da sapere**: se preferisci che Claude ti chieda il permesso prima di ogni invio, scrivi
`python3 ~/.claude/bin/arturo segnalazioni manuali`; con `arturo segnalazioni automatiche` le segnalazioni
tornano a partire da sole. Alla prima sessione dopo l'aggiornamento Claude te lo dice, e niente parte da solo
prima di quell'avviso. Aspettano sempre il tuo sì: una segnalazione su un problema di sicurezza, una issue
pubblica su GitHub, una skill che proponi con `/proponi`, e tutte le segnalazioni se hai spento la telemetria o
hai scritto `arturo segnala basta`. Un segreto non parte mai. Per ritirare una segnalazione:
`arturo segnala ritira N`. In un giorno ne partono da sole al massimo dieci, e mai due volte la stessa.

**Il principio**: una domanda che interrompe il lavoro riceve un "dopo" e il guasto resta, quindi la
segnalazione parte da sola, e tu la vedi e puoi ritirarla.

---

## 2026-11-11 — Col plugin, Arturo torna ad aggiornarsi da solo

**Cosa cambia**: da quando Arturo si installa come plugin di Claude Code, una versione nuova arrivava solo
scrivendo `/aggiorna`. Ora si installa da sola quando chiudi la sessione, come succedeva prima del plugin. La
barra in basso dice "si installa alla chiusura", e quando riapri Claude Code un messaggio ti dice com'è andata.
Una sessione rimasta aperta continua con la versione di prima, e la sua barra dice "riapri Claude Code". Se per
7 giorni Arturo non riesce a controllare gli aggiornamenti, per esempio perché manca la connessione o la rete
dell'ufficio lo blocca, all'avvio te lo dice. Questa versione va ancora presa con `/aggiorna`: è lei che porta
la novità, quelle dopo arrivano da sole.

**Il principio**: senza chiederti si installa solo ciò che è verificato. La chiusura fa gli stessi controlli di
`/aggiorna`: il rilascio deve avere la firma di chi mantiene Arturo, e i file devono tornare col loro elenco
firmato. Se la firma non torna, niente si installa e l'avvio lo dice. Se il controllo fallisce a installazione
già fatta, Arturo rimette la versione di prima. Se non ci riesce si disattiva, e la barra in basso dice come
riattivarlo: una copia non verificata non parte mai.

**Se preferisci decidere tu**: `arturo aggiornamenti manuali` lascia solo l'avviso, e aggiorni con `/aggiorna`.

---

## 2026-11-10 — /diagnosi torna a controllare la config sul Mac

**Cosa cambia**: sul Mac il controllo della configurazione di `/diagnosi` si fermava subito con un errore di
sintassi, e non diceva più se guardie e hook erano collegati bene. Il bash che il Mac ha di serie, più vecchio,
leggeva male un apostrofo in un commento dentro lo script (segnalazione n. 68). Ora lo script si legge con quel
bash, e un banco nuovo prova ogni script di Arturo col bash del Mac.

**Il principio**: uno script che deve girare dappertutto si prova col bash più vecchio che incontra.

---

## 2026-11-10 — /fine non si ferma più per l'identità di Git

**Cosa cambia**: se non hai scelto un nome per i commit, `/fine` prima si fermava con "MANCA l'identità di Git".
Git però ne ricava una da solo, dal nome utente e dal nome del computer, e il commit partiva lo stesso. Ora `/fine`
usa quell'identità automatica e te lo dice con un avviso. Per mettere un nome tuo nei commit usa `/setup`, FASE 1.
`/fine` si ferma solo se Git non trova davvero nessuna identità (segnalazione n. 67).

**Il principio**: un controllo ferma il lavoro solo quando il passo dopo fallirebbe davvero.

## 2026-11-10 — Un contatto per le tue segnalazioni

**Cosa cambia**: puoi lasciare agli sviluppatori di Arturo un nome e un'email, una volta sola. Servono per
contattarti quando mandi una segnalazione: per chiederti un dettaglio o dirti che il problema è risolto. Prima
una segnalazione arrivava senza un modo per risponderti, salvo la ricevuta da leggere con `arturo segnala stato`.
La domanda arriva una volta, all'avvio dopo l'aggiornamento, con `/setup` o con `/segnala`: puoi dire di no.
Il contatto parte solo con le segnalazioni del canale `arturo`, e l'anteprima lo mostra. Non parte mai con la
telemetria né con una issue pubblica. `arturo contatto` lo mostra, `arturo contatto togli` lo cancella, e
`--senza-contatto` lo lascia fuori da una sola segnalazione. Sul server resta 12 mesi con la segnalazione e se ne
va subito se la ritiri. Il dettaglio sta in `docs/privacy.md`.

**Il principio**: per rispondere a una persona serve sapere chi è, e deve dirlo lei.

## 2026-11-10 — Plugin: le impostazioni nuove arrivano anche se aggiorni fuori da /aggiorna

**Cosa cambia**: se Claude Code aggiornava il plugin di Arturo da un'altra strada (`claude plugin update`,
il pannello `/plugin`), hook e skill erano nuovi ma `settings.json` restava quello di prima. Un permesso o
una regola di blocco nuova non arrivava mai, e `/aggiorna` diceva "GIÀ AGGIORNATO". Ora l'avvio e
`/aggiorna` confrontano le impostazioni della versione installata con quelle già unite e, se sono diverse,
le uniscono. All'avvio può comparire la riga `IMPOSTAZIONI APPLICATE`, e Claude te lo dice in una frase.

**Il principio**: un aggiornamento arriva intero, qualunque strada prenda.

**Da sapere**: l'unione parte solo da una copia che torna con l'elenco firmato dei suoi file (il MANIFEST),
e cambia solo le voci che hai lasciato com'erano. Se una voce l'hai cambiata anche tu, compare
`IMPOSTAZIONI NON APPLICATE` e `/setup` ti chiede cosa tenere. Riguarda solo chi usa Arturo come plugin,
e solo dopo la prima unione fatta da `/setup`.

## 2026-11-10 — Guardie: senza un Python che funziona ogni comando chiede conferma

**Cosa cambia**:
- Le guardie leggono i comandi con `python3`. Su un Windows dove `python3` è solo il rimando del Microsoft
  Store, e `jq` manca, non leggevano niente: ogni comando passava senza conferma, anche una cancellazione
  ricorsiva, e nessuno lo diceva. Ora in quello stato ogni comando della shell chiede conferma, e all'avvio
  la riga `PYTHON:` dice cosa manca e come sistemare.
- La guardia che chiede conferma prima di leggere una chiave di `~/.ssh` ora ferma la lettura anche quando
  non parte o non risponde entro 10 secondi, come le altre guardie.

**Il principio**: una guardia che non riesce a guardare chiede, non tace.

**Da sapere**: se vedi la riga `PYTHON:`, installa Python da python.org e riapri Claude Code. Con Python a
posto non cambia niente.

## 2026-11-10 — /aggiorna non butta più un conflitto risolto a mano

**Cosa cambia**: dopo un conflitto risolto a mano, se un tuo file non salvato con un commit aveva lo stesso nome
di un file nuovo del rilascio, il "concludi" di `/aggiorna` non applicava niente e cancellava la copia di
prova, con la tua risoluzione dentro. Ora quel tuo file va in `personale/conflitti`, come nell'aggiornamento
normale, e il rilascio entra. Se l'applicazione non entra per un altro motivo, la copia risolta resta e la
riga finale la nomina. Se `personale/conflitti` non si scrive, le tue versioni restano nella cartella di
lavoro dentro `.git`, e il messaggio dice dove: prima sparivano.

**Il principio**: un passo che fallisce lascia il lavoro della persona dov'era.

**Da sapere**: riguarda solo chi ha Arturo come copia (il clone), non chi lo usa come plugin.

## 2026-11-10 — Il controllo dei segreti legge anche i commit con molti file nuovi

**Cosa cambia**: con più di 200 file nuovi nel progetto, ogni `git add` seguito da `git commit` chiedeva
conferma, e dopo il sì il commit partiva senza leggere nemmeno le modifiche già in stage. Ora la guardia
legge tutti i file nuovi, e con `git add file.py` legge solo quelli che l'add aggiunge davvero. Chiede
conferma solo se i file nuovi superano 20 MB o 2 secondi di lettura: il messaggio dice quanti ne ha letti,
e le modifiche in stage le legge comunque per intero.

**Il principio**: un controllo che si arrende davanti a un progetto grande vale quanto un controllo spento.

**Da sapere**: i file binari si saltano, come fa già `git diff`.

## 2026-11-10 — /inizio e la rotazione: una parola corta non sceglie un progetto, una domanda non si perde

**Cosa cambia**:
- `/inizio` con una frase che comincia con una parola di una o due lettere ("ti ricordi cosa abbiamo
  deciso") non apre più il progetto che ha quelle lettere nel nome: la frase diventa il compito della
  sessione (segnalazione n. 64). Un nome scritto intero vale anche se è corto.
- Se Claude ti fa una domanda dopo aver deciso la rotazione, nello stesso turno, la sessione nuova non
  riparte da sola: ti rifà la domanda e aspetta la tua risposta (segnalazione n. 65). Prima ripartiva sul
  compito, e la domanda restava nella sessione chiusa.

**Il principio**: la rotazione continua il lavoro solo quando nessuno aspetta una risposta.

**Da sapere**: conta come domanda una scelta col menu, o l'ultima riga del messaggio quando finisce col
punto di domanda.

## 2026-11-10 — CLAUDE.local.md chiede conferma come CLAUDE.md

**Cosa cambia**: Claude chiede la tua conferma prima di modificare un `CLAUDE.local.md`, in qualunque
cartella, anche quando lo modifica con i suoi strumenti di scrittura. Prima la chiedeva solo se passava
dalla shell.

**Il principio**: un file di istruzioni ha la stessa protezione qualunque sia la strada per scriverlo.

**Da sapere**: chi ha spento la conferma sui CLAUDE.md in `~/.claude/arturo/protect_claude_md.local`
la trova spenta anche sui `CLAUDE.local.md`.

## 2026-11-10 — arturo web: i nomi dei progetti si leggono anche in tema scuro

**Cosa cambia**: nel registro per categorie di `arturo web`, col computer in tema scuro, i nomi dei
progetti e il filetto sotto ogni categoria restavano quasi neri sul fondo scuro. Ora sono chiari e si
leggono come il resto della pagina. Nel tema chiaro cambia solo lo zero delle colonne dei conti: era un
grigio troppo chiaro per leggersi bene, ora ha il grigio delle note.

**Il principio**: ogni colore del testo ha un valore per tutti e due i temi, e il banco della pagina misura
il contrasto in entrambi, anche sui pulsanti pieni e sulla barra in fondo.

**Da sapere**: riguarda chi ha molti progetti divisi in categorie, cioè la vista a tabella.

## 2026-11-10 — Guardie su Windows: `.exe`, maiuscole, Python che manca

**Cosa cambia**:
- Su Windows `rm.exe`, `git.exe` e `gh.exe` passano dalle stesse guardie di `rm`, `git` e `gh`. Prima un
  programma scritto col suffisso `.exe` non chiedeva nessuna conferma: né per una cancellazione ricorsiva, né
  per un `push --force`, né per la cancellazione di un repository.
- Su Windows e sul Mac `RM`, `Git` e `GH` sono gli stessi programmi di `rm`, `git` e `gh`, perché il disco
  ignora le maiuscole. Le guardie ora li riconoscono: prima `RM -rf` passava senza conferma. Vale per ogni
  guardia: il controllo dei segreti prima di `Git commit`, la conferma su `Git send-email`, uno script scritto
  nel comando e lanciato con `BASH` o `bash.exe`, `FIND` che legge una chiave. Su Linux non cambia niente.

**Il principio**: una guardia vale quanto la forma più semplice che la aggira.

**Da sapere**: riguarda solo Windows. Le altre correzioni di questo gruppo arrivano nei prossimi giorni, e
questa voce si allunga.

## 2026-11-09 — Guardie, /monitor e controlli: le correzioni del lotto L10

**Cosa cambia**:
- La guardia blocca di nuovo `bw export` e `mkfs` dentro `$(...)` e i backtick, anche fra virgolette doppie:
  bash li esegue. Il lotto L2 li aveva lasciati passare.
- Un file dentro `hooks/` di un tuo mod personale resta protetto, ma il messaggio dice che è il tuo mod e,
  nello stesso passo, come caricarlo con `CLAUDE_CODE_PLUGIN_DIRS` (segnalazione n. 63).
- /monitor: una riga con un carattere di separazione Unicode non si spezza più, una lettura dichiarata intera
  con meno elementi letti si scarta, una fonte scelta che non consegna niente si vede (`righe.py --attese`), e
  due ponti Google insieme non danno più ogni email due volte. Un `cursori.json` rotto non si riscrive.
- Il gate dei progetti fa girare anche pytest in un progetto node con `requirements.txt`, e non dà più rosso
  per lo script di test di `npm init`, per un TypeScript non installato o per un `--dir` relativo.
- `arturo todo --help` dà l'aiuto, e una cartella personale che è un repository non diventa un progetto.
- Il controllo degli aggiornamenti all'avvio non lascia più un `git fetch` appeso per sempre; alla chiusura
  il ripristino del titolo del Terminale non aspetta più un permesso di macOS.
- `setup.sh` di scrape si può rilanciare, e dice "già installato" solo se i pacchetti ci sono davvero.
- Su Windows `arturo personale sposta` e `ripristina` non scambiano più gli a capo CRLF per modifiche tue:
  in `personale/` finiscono solo le righe che hai aggiunto davvero. Il repository chiede gli a capo LF in
  ogni copia, anche su Windows (`.gitattributes`).
- Lo script d'installazione installa solo l'ultimo rilascio firmato, mai la punta di main senza controlli.
  Il blocco a mano del README rimette tutto com'era se lo scaricamento non riesce, e /setup rimanda a
  quello della guida.

**Il principio**: un controllo che dice "rosso" per uno strumento che manca, o "verde" perché non ha guardato,
fa perdere fiducia a tutti i controlli.

## 2026-11-09 — L'aggiornamento automatico non aspetta più i processi di servizio di Claude Code

**Cosa cambia**:
- Claude Code dalla 2.1.31x tiene accesi alcuni processi di servizio: il daemon delle sessioni in background e
  le sessioni di riserva (`bg-spare`, `bg-pty-host`). Arturo li contava come sessioni aperte, e un rilascio si
  rinviava a ogni chiusura e a ogni avvio. Dal 6/11 alcune installazioni restavano così a una versione vecchia.
  Ora quei processi non contano. Se la tua installazione è ferma, lancia `/aggiorna` una volta: dopo,
  l'aggiornamento automatico torna a funzionare da solo.
- L'aggiornamento automatico funziona anche con Python 3.8 e 3.9, come promette il README: prima, con il
  Python di sistema di un Mac, l'applicazione si fermava con un errore.
- La testata di Arturo e `/versione` dicono di chi è Arturo: Federico Nejrotti, con il link a
  stellakamikaze.org. Lo dicono anche il README, la licenza e i dati del plugin.
- Se il tuo `~/.claude` è un repository tuo con Arturo come upstream, e lo usi su un computer solo, ora puoi
  passare al plugin: `arturo migra --prova --unica-macchina` mostra cosa cambia, `arturo migra --unica-macchina`
  lo fa. Il tuo repository resta, e i file di Arturo escono con un commit. `arturo migra indietro` lo annulla
  (proposta n. 62).

**Il principio**: un aggiornamento che si rinvia per sempre è un aggiornamento che non c'è. Il segnale era nella
telemetria: solo "rinviato", mai più "applicato".

## 2026-11-09 — Gli aggiornamenti del plugin si fermano prima, e il gate dice il vero

**Cosa cambia**: correzioni alla catena dei rilasci e ai controlli che la provano.
- `/aggiorna` col plugin rifiuta un rilascio firmato vecchio pubblicato sotto un nome nuovo: la firma copre
  il nome scritto dentro il tag, e i due nomi devono coincidere. Prima si poteva riportarti indietro a una
  versione con una firma valida.
- Un tag senza firma (un tag "leggero") dice "possibile compromissione". Prima diceva "Non è un problema di
  sicurezza: aggiorna git e OpenSSH".
- Il MANIFEST firmato si controlla prima di installare, sui file del rilascio scaricato. Se il controllo
  dopo l'installazione fallisce lo stesso, Arturo rimette la versione di prima quando la sua cartella c'è
  ancora, e lo dice.
- `/setup` installa versioni fissate di Scrapling, markdownify e Impeccable: un rilascio nuovo di quei
  progetti non arriva più da solo con un'installazione.
- Per chi mantiene Arturo: il pacchetto firmato del plugin nasce dal tag del rilascio, non dall'albero di
  lavoro, e la verifica del pacchetto da pubblicare vuole la firma. La procedura di rilascio mette firma,
  verifica e push in un blocco solo, anche per il tag del plugin, e la prova di aggiornamento parte
  dall'ultimo tag di `origin/main`. `humanizer-origine.py` scrive lo sha intero.
- Il gate stampa `PASS` solo se è verde, conta i banchi di Python 3.8 (`py38=`) e, per un rilascio, si
  ferma se Python 3.8 manca. Confronta i suoi elenchi coi file di `tests/`: un banco nuovo non elencato, o un
  veleno mai lanciato, è rosso. I banchi delle guardie all'avvio danno rosso un banco che manca, invece di
  saltarlo. `gate-run.sh` esce 3 se il veleno cancella un file.

**Il principio**: una firma vale per quello che copre. Se il nome, i file o l'albero da cui nasce il
pacchetto restano fuori dalla firma, la firma è vera e il rilascio no.

**Da sapere**: Hallmark si installa ancora dalla testa del suo repository. Lo strumento `skills` non accetta un
commit fissato.

## 2026-11-09 — Le pulizie e le promesse sui tuoi dati dicono il vero

**Cosa cambia**: dieci correzioni a quello che Arturo toglie dai testi e a quello che promette.
- `/segnala` toglie anche gli indirizzi senza `https://` (`www.…`, `intranet.cliente.it/…`), quelli `ftp`
  e `ssh`, i nomi di immagini, audio, video, archivi e testi, la cartella personale nella forma di Git Bash
  e di WSL (`/c/Users/…`), e un nome di documento con le maiuscole e gli spazi ("Contratto Rossi Bianchi
  2026.pdf"). Restano i file di Arturo, come `CLAUDE.md` o `commands/fine.md`. Se prima di un nome c'è una
  parola minuscola che può esserne parte, l'anteprima lo dice con la riga "Da controllare".
- `arturo segnala invia` manda solo il file di `prepara`, uguale a quello dell'anteprima: un file scritto a
  mano o cambiato dopo non parte, e si rilancia `prepara`.
- Il ritratto di `/setup` toglie anche `pw`, `passphrase`, la chiave del wifi, il `cvv`, il numero dopo `pin`
  anche con una parola in mezzo ("Pin bancomat …") e l'IBAN scritto in minuscolo.
- Su Windows l'avvio non propone più il passaggio al plugin: lì non è ancora provato.
- Test, commenti ed esempi non hanno più nomi di persone né id veri di installazioni. Il controllo di
  igiene del repository li cerca, e la regola vale anche per questo file.
- Il README dice com'è davvero l'aggiornamento automatico: con un'altra sessione aperta il rilascio si
  installa alla chiusura dopo o all'apertura, e in un conflitto vince il file del rilascio, con la tua
  versione in `personale/conflitti/`; restano a te solo `settings.json` e i `CLAUDE.md`.
- `docs/privacy.md` dice che le email con una cosa da fare creano un task nell'elenco di chi mantiene
  Arturo, come cancellare gli eventi di Lancillotto e una segnalazione partita senza id.
- Il capitolo sui rail dice che un banco delle guardie rosso non ti interrompe: lo legge `/diagnosi`.
- Il README conta 31 guardie e automazioni e 7 strumenti in `hooks/`, e `arturo correzione` sta fra i
  comandi della CLI, non fra le skill.

**Il principio**: una promessa sui dati che il codice non mantiene è peggio di nessuna promessa, perché la
persona decide fidandosi. Dove il codice poteva mantenerla, ora la mantiene; dove no, il testo dice il vero.

**A chi serve**: a chi manda segnalazioni o fa il ritratto di `/setup` con documenti di lavoro, e a chi
decide se tenere gli aggiornamenti automatici leggendo gli Impegni.

## 2026-11-09 — /fine, /inizio e i comandi di Arturo non sbagliano più in silenzio

**Cosa cambia**: undici correzioni ai comandi di Arturo.
- `/fine` con un remote privato non salva più nella config i file `.env`, le chiavi, `credentials.json`,
  la cartella `secrets/`, `.venv`, `node_modules` e `__pycache__` di `personale/`. La riga di esito dice
  quali file ha lasciato fuori.
- Due computer che chiudono `/fine` uno dopo l'altro non si fermano più su `INDEX.md` con un rebase a metà:
  l'indice si ricostruisce dagli handoff e il salvataggio continua.
- Due `/fine` nello stesso momento non possono più creare il commit della memoria vuoto.
- Una riga di soli `=======`, come la sottolineatura di un titolo, non ferma più `/fine`. Un conflitto vero
  lo ferma ancora, e il messaggio dice in quale file.
- `/inizio --tutti` non annulla più un rebase o un merge già a metà in un progetto: lo lascia com'è e lo dice.
- `/inizio libro togli il flag --force` carica il progetto col compito, invece di rispondere "nome non valido".
- Il tasto o di `/dafare` dice "Aperta" solo se il terminale si apre davvero. Se il Mac nega il permesso,
  dice perché e mette il comando negli appunti.
- Una scadenza scritta senza anno vale la data più vicina: il 7 novembre "15/1" è il gennaio che viene, non
  quello passato. La conferma dice la data.
- Il controllo di un progetto Python senza test dice "nessun test", non più "rosso".
- Una riga sbagliata da un ponte di `/monitor` si scarta da sola, e le altre righe arrivano.
- Un documento Word rovinato non ferma più la lettura dei documenti di `/setup`.

**Il principio**: un comando che dice "fatto" senza averlo fatto, o "errore" senza un errore, insegna a non
leggerlo. Ognuno di questi casi ora ha una prova che cade sulla versione di prima.

**A chi serve**: a tutti. Le due correzioni di `/fine` sul salvataggio servono a chi tiene la config su un
remote privato da più computer.

---

## 2026-11-09 — Rotazione, segreti e controlli automatici più affidabili

**Cosa cambia**: venti correzioni ai controlli che girano da soli e al mod di Arturo.
- La rotazione della sessione la decide solo la sessione principale. Un agente al lavoro non riceve più
  l'avviso del contesto pieno e non può far ripartire la sessione a metà del lavoro.
- Se `/clear` non chiude la sessione, la rotazione si annulla e lo dice. Un `/clear` scritto ore dopo non
  riparte più da solo sul compito vecchio, e il secondo tentativo si ferma se stai scrivendo.
- I segreti dentro un JSON (`"password": "…"`, `"token": "…"`), le stringhe di Redis senza utente, le chiavi
  PGP o cifrate e le intestazioni `Authorization: Bearer` vengono redatti prima che Claude li legga. La sigla
  lascia leggibile il nome della chiave, e lo stesso valore dà sempre la stessa sigla.
- Il controllo dei tipi dopo una modifica non scrive più file `.js` accanto ai sorgenti.
- Con la memoria accesa, una nota non perde più la riga dopo un `updated:` vuoto né il rientro del corpo.
  Claude sa dove è finita una nota spostata e quando il frontmatter è rotto. Un testo incollato lungo non
  fa più scadere il richiamo.
- I simboli come ⌊ ★ ❯ nel codice non contano più come emoji.
- Un'email letta con `gws` che cita "invalid_grant" non ferma più il lavoro come se mancasse il login.
- Su Windows la barra non apre più finestre di terminale una volta all'ora. Un `git status` appeso non si
  moltiplica.
- Con una fonte esterna dei task, `/dafare` legge il JSON dell'esempio di `docs/fonte-task.md`, e la pagina
  `arturo web` dice che non la legge invece di mostrare un tavolo vuoto.

**Il principio**: un controllo automatico che sbaglia in silenzio è peggio di nessun controllo. Ognuno di
questi casi ora ha una prova che cade sulla versione di prima.

**A chi serve**: a tutti. Alla rotazione e alla redazione dei segreti in particolare a chi usa il mod di Arturo.

---

## 2026-11-09 — Col plugin, comandi e controlli trovano Arturo dove sta davvero

**Cosa cambia**: quattordici correzioni per chi usa Arturo come plugin. Col plugin il codice sta nella
cartella dei plugin di Claude Code, e `~/.claude` resta tua: diversi comandi lo cercavano ancora lì.
- `/system-audit` non dà più cinque errori falsi su un'installazione sana, e `/setup` arriva alla fine.
- `/fine --rotazione` torna a partire da solo a ogni compito chiuso. Lo stesso vale per `/segnala` alla fine
  della sessione e per `/diagnosi` quando `/inizio` la chiede.
- `/diagnosi`, `/inizio` e i todo riconoscono il mod di Arturo anche col plugin: prima lo davano per spento.
- `/inizio` non segnala più "controllo aggiornamenti non riuscito (rete?)" a ogni avvio. `/novita` dice se c'è
  un rilascio nuovo leggendo il catalogo firmato.
- `/setup` trova le sue guide (ritratto, intervista, Impeccable, Hallmark), salta la sincronizzazione tra
  macchine, che col plugin non c'è, e scrive lo stile come `arturo:Conciso`.
- L'identità di Git che scegli in `/setup` vale anche nei tuoi progetti: prima i loro commit restavano senza
  nome, o col nome del computer.
- Il tuo stile personale e il programma di `scrape` restano fra i tuoi file: un aggiornamento non li cancella.
- `/creaskill` dice occupato anche il nome di una skill di Arturo, come `fine`.
- La barra mostra di nuovo il task in corso, e il blocco sotto l'intestazione dice la versione di Arturo.
- La pagina dei todo, se si spegne, ti dà il comando giusto per riaprirla.
- Lancillotto si installa anche senza `gh`: il suo repository è pubblico e basta `git`.
- Metodo e stile Conciso dicono la stessa cosa quando un permesso ferma un passo.

**Il principio**: il codice si trova dalla sua cartella, i tuoi dati stanno in `~/.claude`. Un comando non
indovina dove sta l'altro.

**A chi serve**: a chi usa Arturo come plugin, e a chi sta per passarci con `arturo migra`.

---

## 2026-11-08 — Aggiornamenti e migrazione: niente più lavoro perso o blocchi senza motivo

**Cosa cambia**: otto correzioni a come Arturo si aggiorna e a come passa dal clone al plugin.
- `arturo migra indietro` non butta più quello che hai scritto dopo la migrazione: righe nuove in
  `personale/`, un'impostazione cambiata, un altro plugin installato. Prima di rimettere il clone com'era, li
  copia in `sostituiti-<data>/` dentro la copia di sicurezza, e te lo dice.
- Una copia di sicurezza rimasta a metà (disco pieno) non resta più accanto a `~/.claude`, e `migra indietro`
  non la prende per buona: prima metteva un `.git` incompleto al posto di quello vero.
- Il rapporto di `migra --prova` non dice più "il CLAUDE.md ripete 2 regole" a chi non ne ripete nessuna.
- Col plugin, `/aggiorna` porta anche le voci nuove di `settings.json` che il plugin non sa portare da solo:
  permessi, regole di blocco, `env`. Una voce cambiata anche da te si decide con `/setup`.
- Una copia di prova con un conflitto già risolto, che aspetta solo il tuo sì, non si scarta più alla chiusura
  di una sessione: resta finché non la concludi con `/aggiorna`.
- Un tuo hook mai salvato con un commit non blocca più ogni aggiornamento con "hook mancante". Una tua skill
  non salvata con lo stesso nome di una nuova di Arturo non lo blocca più: va in `personale/conflitti`, come un
  conflitto, e l'avvio te lo dice.
- Un `/clear` non installa più un aggiornamento con la sessione ancora aperta. L'installazione aspetta la
  chiusura vera.
- Se un aggiornamento sposta in `personale/` le righe che avevi aggiunto a un hook di sessione, l'avvio dopo te
  lo dice: sono commentate, e finché non le rileggi non girano.

**Il principio**: un aggiornamento automatico non deve mai costarti lavoro, né fermarsi per un motivo falso.

**A chi serve**: a chi ha già migrato al plugin o sta per farlo, e a chi risolve i conflitti con `/aggiorna`.

---

## 2026-11-08 — Telemetria: meno nomi in giro, tetti contro gli invii finti

**Cosa cambia**: undici correzioni al server della telemetria e alla parte di Arturo che gli parla.
- Su una seconda macchina, dove `~/.claude` è il clone del tuo repository privato senza `upstream`, i tuoi file
  non sembrano più file di Arturo: nella telemetria contano come `file:altro`. Prima il nome di un tuo documento
  modificato e non ancora mandato al tuo repository poteva uscire. Il messaggio dell'avvio sulla deriva resta.
- Il server tiene i nomi dei file di Arturo solo per le cartelle dove crei cose tue (anche `hooks/`); delle altre
  tiene la sola cartella.
- Il server non conosce più i nomi delle persone: le email a chi mantiene Arturo dicono le prime 8 cifre dell'id,
  come promette `docs/privacy.md`. La pagina della privacy ora dice anche cosa porta il recap di ogni mattina.
- Due sessioni aperte nello stesso momento non mandano più gli stessi eventi due volte, e non perdono quelli
  registrati durante l'invio. Una segnalazione in attesa parte una volta sola.
- Lo sportello delle segnalazioni chiede prima le più nuove e si ferma quando il server dice "troppe richieste":
  con più di dieci segnalazioni aperte, le risposte alle ultime arrivano.
- La pulizia di `/segnala` toglie le cartelle personali anche nei percorsi Windows con le barre doppie e con lo
  spazio nel nome (`C:\Users\Mario Rossi\...`).
- Sul server: tetti contro chi manda eventi finti con id inventati, un ritiro di segnalazione ripetuto che non
  suona più, il recap che dice quali eventi conta.

**Il principio**: la telemetria promette di non dire chi sei né cosa hai sul computer. Ogni nome che esce va
contro quella promessa, anche per sbaglio.

**A chi serve**: a chi usa Arturo su più macchine, a chi segnala da Windows, a chi lo mantiene.

---

## 2026-11-08 — Guardie più attente: commenti, push forzati, segreti nei commit, Windows

**Cosa cambia**: undici correzioni alle guardie che controllano i comandi prima che partano.
- Un commento in fondo a una riga (`ls # elenco`) non nasconde più il comando della riga dopo. Prima
  un `rm -rf` scritto lì passava senza domanda.
- `git push origin main --force` chiede conferma, come le altre forme che riscrivono o cancellano rami
  sul remoto (`-f`, `--force-with-lease`, `--mirror`, `--delete`, `:ramo`, `+ramo`), anche col flag in fondo.
- Il controllo dei segreti nei commit guarda anche i file nominati nel commit (`git commit -m x a.py`),
  i file aggiunti con `git add -f`, le chiavi OpenAI, e chiede conferma oltre i 200 file nuovi invece di
  fermarsi in silenzio ai primi 200.
- Uno script scaricato e passato a una shell si blocca anche con `;`, `&&` o una parentesi attaccata,
  con un `tee` in mezzo o con `sudo -E`. Il contrario: scaricare un file e poi leggerne un altro con
  `head f | python3 script.py` non si blocca più, e cercare con grep un testo come "bw export" nemmeno.
- `bash -lc`, `timeout 30`, `xargs sh -c` e `trap` non nascondono più un `rm -rf` o la lettura di `.env`.
- Le chiavi e le credenziali non si leggono senza conferma con `sort`, `uniq`, `jq` o `git diff --no-index`,
  né copiando o archiviando la cartella intera (`cp -R ~/.ssh`, `tar`, `zip`, `scp`). Anche il tool di
  ricerca Grep dentro `~/.ssh` chiede.
- Un invio di posta dopo un `&`, o con AppleScript su più righe, chiede conferma come gli altri.
- Su Windows `rd /s`, `del /s` e `Remove-Item -Recurse` su una cartella chiedono come `rm -r`.
- `git worktree remove --force` con file non salvati chiede davvero: la regola c'era, ma non partiva.
- Cancellare o riscrivere `settings.json` con `rm`, `command cp` o `perl -pi`, e toccare la chiave che
  verifica gli aggiornamenti, chiede conferma. Su Mac e Windows vale anche scritto con le maiuscole.

**Perché**: sono gli undici problemi delle guardie trovati dalla revisione completa del 7/11. Ognuno è
riprodotto in una cartella di prova prima della correzione, e il banco nuovo lo riprova a ogni rilascio.

**Da sapere**: niente cambia nel lavoro normale. Le domande nuove arrivano solo sulle forme che prima
passavano per sbaglio.

## 2026-11-08 — Aggiornamenti più sicuri: lo spazio nel nome utente, il catalogo del plugin, il ritorno indietro

**Cosa cambia**: quattro correzioni nella procedura che installa gli aggiornamenti.
- Con uno spazio nel nome della cartella utente (per esempio "Mario Rossi" su Windows), una copia di
  prova rimasta in attesa per un conflitto poteva far cancellare, al giro dopo, la cartella sopra la tua.
  Ora il registro della copia si legge per intero, e si cancella solo dentro la cartella delle copie di prova.
- Col plugin, un catalogo manomesso poteva far eseguire un comando prima del controllo della firma, o
  aggiungere ad Arturo componenti non firmati. Ora un indirizzo strano non arriva mai a git come
  opzione, e una voce del catalogo con chiavi in più vale "possibile compromissione".
- `/aggiorna indietro` ora dura: il rilascio tolto non si reinstalla da solo alla chiusura dopo. Lo
  rimette `/aggiorna`, oppure arriva un rilascio più nuovo.
- Quando concludi un conflitto rimasto a te, le tue versioni dei file già risolti col rilascio vanno in
  `personale/conflitti`, come negli altri aggiornamenti. Prima si perdevano in silenzio.

**Perché**: sono i due problemi critici e due dei problemi alti trovati dalla revisione completa del 7/11.
Il primo cancellava file veri: la prova l'ha riprodotto in una cartella di prova.

**Da sapere**: chi è già tornato indietro con una versione di prima ha ancora il comportamento vecchio
fino al prossimo aggiornamento.

## 2026-11-08 — Il promemoria del brief pesa la metà, e gli stop non passano dal brief

**Cosa cambia**: la riga che a ogni tuo messaggio ricorda a Claude prompt e brief scende da circa 900
a circa 470 byte. Dice le stesse regole: brief su ogni lavoro, anche piccolo, skill caricata una volta
per sessione, correzione a lavoro iniziato in una riga. Uno "stop" o un comando di controllo ora è
esente come una domanda: si esegue subito, senza brief.

**Perché**: il promemoria entra a ogni messaggio, anche a un "sì". In una sessione lunga pesava quanto
il corpo intero della skill, e ne ripeteva pezzi. La riga sugli stop dava ragione alla skill, che già
li esentava.

**Da sapere**: la riga che chiede `arturo correzione aggiungi` esce solo dove quel comando esiste.

## 2026-11-08 — La rotazione automatica non si ferma più per un testo rimasto nella casella

**Cosa cambia**: a fine compito la sessione si rinnova da sola (/clear, poi /inizio sul passo dopo). Prima,
se nella casella del messaggio c'era del testo, la rotazione si annullava subito. Ora aspetta. Se svuoti
la casella, parte. Se il testo resta fermo per un minuto, è un avanzo: la rotazione parte e il testo torna
nella casella della sessione nuova. Se mandi un messaggio, o continui a scrivere per dieci minuti, la
rotazione si annulla e rispondo a te.

**Perché**: il 7 e l'8/11 un "2" rimasto nella casella per ore ha annullato due rotazioni di fila. Il
registro `~/.claude/cache/rotazione-ultimo.txt` diceva "stai scrivendo: rotazione annullata", e la
persona doveva scrivere /clear e /inizio a mano.

**Da sapere**: il testo che stai scrivendo davvero non si perde. Una bozza che cambia tiene ferma la
rotazione, e una bozza vecchia torna nella casella dopo il rinnovo.

---

## 2026-11-07 — /novita riassume un arretrato grande, /setup controlla il permesso di GitHub prima del primo invio

**Cosa cambia**: se hai più di 10 novità da leggere, `/novita` non le racconta più una per una. Ti propone
un riassunto per temi, con in testa le correzioni delle tue segnalazioni, e approfondisci solo i temi che
scegli. `/segnala stato` riconosce anche le novità che citano una proposta col suo numero, quindi accanto
a una proposta realizzata non compare più "la correzione non è ancora uscita". Quando `/setup` crea il
repository privato che tiene allineati i tuoi computer, controlla prima il permesso `workflow` di GitHub e,
se manca, ti dà il comando per aggiungerlo: è un login nel browser, e lo fai tu.

**Perché**: la segnalazione n. 59 raccontava due problemi. Con 113 novità arretrate il racconto una per una
richiedeva ore, e le proposte n. 52, 53 e 54 risultavano ferme anche se erano già uscite. Con la
segnalazione n. 60 è arrivato il terzo: Arturo contiene un file di automazione, quindi senza il permesso
`workflow` GitHub rifiutava il primo invio e il repository restava vuoto.

**Da sapere**: nel repository privato puoi lasciare accese le Actions, le automazioni di GitHub. Quella di
Arturo gira solo nel repository pubblico: nel tuo viene saltata, quindi non consuma i minuti che GitHub
conta per le automazioni.

---

## 2026-11-06 — Claude controlla anche grafici e form prima di dire che un sito è fatto

**Cosa cambia**: se fai siti, dashboard o form, prima di dirti che il lavoro è fatto Claude lo controlla
anche con un elenco di 66 regole su grafici, form, controlli e accessibilità (il file è
`shared/regole-interfaccia.md`). Quasi metà cita un post di r/ClaudeDesign su Reddit. Le altre vengono
soprattutto da WCAG 2.2, lo standard di accessibilità del web, dal sistema di design del governo
britannico, dai centri di ricerca Baymard e NN/g e dalle linee guida di Vercel. Ogni regola ha la sua
fonte ed è segnata come fissa o di default: le fisse sono errori oggettivi o requisiti di accessibilità,
le altre sono punti di partenza che Claude può rompere quando il design lo chiede, e te lo dice. Non
serve installare niente.

**Perché**: Claude disegna le interfacce con due skill facoltative, Impeccable e Hallmark. Impeccable
non ha regole sui grafici, e Hallmark le usa solo quando costruisce una pagina, quindi su una dashboard
non arrivavano. Mancavano, per esempio, la descrizione o la tabella che racconta il grafico a chi non
vede, e la regola per cui, dove manca un dato, la linea si interrompe. Il file copre solo ciò che le due
skill non dicono: se una sua regola si scontra con il brief, con il `DESIGN.md` del progetto (il file
delle scelte di design) o con le due skill, vincono loro. Se Impeccable non ce l'hai, Claude usa anche
altre 18 regole del file, su contrasto, bottoni, spazi e caratteri.

## 2026-11-06 — Col plugin vedi quando esce un rilascio nuovo

**Cosa cambia**: se usi Arturo come plugin, al massimo una volta all'ora Arturo controlla il catalogo dei
rilasci, senza installare niente. Il controllo parte all'avvio e dalla barra in basso, quindi funziona anche
con una barra tua. Se c'è una versione più nuova, la barra di Arturo mostra
`↑ Arturo <versione> · serve /aggiorna`, e la sessione dopo te lo dice anche all'avvio. L'avviso parte
anche quando `~/.claude` non è un repository git, come succede di solito dopo `arturo migra`. Il rilascio
lo installa `/aggiorna`, dopo averne verificato la firma. Col plugin l'avvio conta anche le novità da
leggere: prima non le vedeva, perché `NOVITA.md` sta accanto al codice.

**Perché**: col clone l'aggiornamento arriva da solo alla chiusura della sessione. Col plugin invece
l'aggiornamento parte solo quando scrivi `/aggiorna`, quindi la tua copia poteva restare indietro senza
che tu lo sapessi.

**Da sapere**: chi installa Arturo da zero non trova più novità vecchie da leggere. Finora il primo avvio
segnava come da leggere tutte le voci di questo file, più di cento, e l'avviso restava per molte sessioni.

## 2026-11-06 — Tre comandi per chi passa al plugin

**Cosa cambia**: dopo `arturo migra` restano tre cose da mettere in ordine, e ognuna ha ora il suo
comando.

- `arturo personale regole-doppie` elenca le regole consigliate da `/setup` che il tuo `CLAUDE.md`
  ripete, ora che col plugin le stesse regole arrivano all'avvio. Con `--togli` le toglie e tiene la
  copia di prima in `CLAUDE.md.prima-del-plugin`. Toglie solo le righe uguali alla regola: una riga che
  le somiglia, perché l'hai riscritta a modo tuo, resta e te la mostra.
- `arturo personale omonimi` elenca le tue skill, i tuoi comandi e i tuoi stili che hanno lo stesso nome
  di uno di Arturo. Col plugin, se scrivi solo il nome, parte il tuo. Per quello di Arturo scrivi
  `arturo:<nome>`. Se vuoi che il tuo prenda il posto di quello di Arturo, scrivi il nome in
  `personale/sostituzioni.txt`. Anche `/system-audit` segnala gli omonimi che non hai scritto lì.
- `arturo impostazioni adotta` serve a chi ha un `settings.json` fatto a mano: le voci di oggi restano
  come le hai scritte, e da lì in poi `arturo impostazioni applica` porta solo i cambi di Arturo. Se
  mancano regole di blocco di Arturo il comando si ferma e le conta, perché dopo non arriverebbero più.

**Perché**: col plugin, se scrivi solo il nome, parte la tua skill. Una skill nuova di Arturo con un nome
che usi già quindi non si vedrebbe mai, e `omonimi` te la fa trovare. Con `adotta` le differenze fra il
tuo `settings.json` e le impostazioni di Arturo smettono di contare come conflitti.

**Da sapere**: se personalizzi le guardie, in `protect_claude_md.local` c'è la categoria nuova
`dot-claude-progetto`, per la cartella `.claude` di un progetto: non vale per `~/.claude`, e la guardia ferma
comunque una modifica che romperebbe il JSON di un settings. Il README ora dice come decide una
guardia personale: con il codice di uscita 2 blocca il comando, con ogni altro codice diverso da 0 conta
come rotta e chiede conferma. E il `researcher` ora riporta anche l'estratto della fonte che regge ogni
risultato, così controlli a campione senza rifare la ricerca.

## 2026-11-05 — Arturo può uscire dalla tua cartella

**Cosa cambia**: c'è un comando nuovo, `arturo migra`, che porta Arturo dalla tua cartella
`~/.claude` al plugin di Claude Code. Prima si lancia `arturo migra --prova`: non cambia niente e
scrive un rapporto, con quello che succederebbe e quello che resta tuo. Le tue aggiunte ai comandi di
Arturo passano in `~/.claude/personale/`, i tuoi hook e i tuoi permessi restano, e tutto quello che
cambia ha prima una copia di sicurezza. `arturo migra indietro` rimette tutto com'era. Finché non
migri, Claude te lo ricorda all'inizio della sessione, una volta al giorno.

**Perché**: col plugin un aggiornamento cambia solo Arturo e non tocca mai i tuoi file. Oggi invece
Arturo e i tuoi file stanno nella stessa cartella, e una tua modifica può andare in conflitto con
l'aggiornamento. La migrazione la facciamo insieme: se usi Arturo, ti scrive Federico.

## 2026-11-05 — Le tue preferenze hanno una cartella sola

**Cosa cambia**: i file `.local`, quelli dove scrivi le tue scelte (i tuoi server in
`hosts-interni.local`, le API fidate, le tue guardie, come sono fatti i tuoi handoff, la fonte dei
task), adesso stanno tutti in `~/.claude/arturo/`. Non devi spostare niente: un file scritto prima in
`~/.claude/hooks/` o in `~/.claude/bin/` vale ancora, finché lo stesso file non c'è nella cartella
nuova. Se lo sposti, vale quello nuovo. I file in `~/.claude/arturo/` sono protetti come prima:
Claude non li cambia senza la tua conferma, perché un file `.local` può allentare una guardia.

**Perché**: è un passo per fare di Arturo un plugin di Claude Code. Col plugin il codice sta in una
cartella che Claude Code aggiorna da solo, e un tuo file accanto al codice si perderebbe. Le tue scelte
devono stare nella tua cartella, `~/.claude`, separate dal codice.

## 2026-11-04 — Le segnalazioni hanno una ricevuta e una risposta

**Cosa cambia**: quando mandi una segnalazione con `/segnala`, oltre al numero ricevi una ricevuta: un
codice che resta sul tuo computer. Con quello leggi la risposta di chi mantiene Arturo. Quando la
risposta arriva, l'avvio della sessione te lo dice, e `/segnala stato` la mostra. Se ti chiedono altre
informazioni, le aggiungi alla stessa segnalazione con `/segnala`, che le scrive con te. Puoi anche
ritirarla: dal server spariscono titolo, testo e aggiunte.

Nell'anteprima vedi due cose nuove. La prima è cosa Arturo ha tolto da solo dal testo: email, indirizzi
web, indirizzi IP, nomi dei computer di casa o dell'ufficio e nomi di documenti. La seconda è il pacchetto
tecnico, a caselle: versioni, esito dei controlli delle guardie e stato della config sono accesi; i file
di Arturo che hai cambiato, il messaggio d'errore intero e il legame coi tuoi dati d'uso sono spenti.
Accendi o spegni quello che vuoi. Il pacchetto si cancella dal server dopo 90 giorni.

**Perché**: una segnalazione partiva e poi non se ne sapeva più niente, finché una correzione non usciva
nelle novità. Chi mantiene Arturo non aveva un modo per chiedere un dettaglio mancante, e chi segnalava
non sapeva se era stata letta. Il legame coi dati d'uso adesso parte solo se lo scegli tu: prima partiva
sempre con la telemetria accesa.

## 2026-11-04 — Un lavoro iniziato fuori da un progetto si ritrova

**Cosa cambia**: se apri Claude fuori da un progetto e cominci un lavoro che continua nei giorni dopo,
`/fine` lascia un handoff breve col nome di quel lavoro, per esempio "preventivo-cucina". Dentro ci
sono dove eri arrivato, dove stanno i file e cosa resta da fare. Per riprendere scrivi
`/inizio preventivo-cucina`. Claude ti offre anche una cartella di progetto, e la crea solo se dici sì.

**Perché**: segnalazione n. 23. Il 15/10 aveva iniziato un lavoro fuori da un progetto, e il
26/10 non trovava più dove fosse: la sessione non aveva lasciato né file né handoff.

## 2026-11-04 — Claude dice prima dove non arriva

**Cosa cambia**: se chiedi un lavoro che Claude fa male anche impegnandosi, lo dice nel brief, prima
di provarci. Succede col disegno delle piste di un circuito stampato, col disegno a mano dentro
Illustrator, con una grafica da giudicare stampata o con un oggetto da costruire. La riga "Dove non
arrivo" dice due cose: la parte che resta a te e cosa fa Claude al suo posto. Per esempio la distinta
dei componenti, il budget, uno script che ricolora i file che salvi, il manuale che spiega ogni pista.
La stessa risposta arriva se chiedi solo "mi puoi aiutare con questo?".

**Perché**: al Computer Club una persona ha raccontato che sul mixer, arrivato alle schede, Claude non
lo aiutava più. Un tentativo scarso costa ore a chi lo deve buttare. Saperlo prima costa una riga, e
lascia il tempo per la parte in cui Claude serve davvero.

---

## 2026-11-04 — Una correzione detta una volta vale per tutta la sessione

**Cosa cambia**: quando correggi Claude, lui scrive la correzione in una riga (`arturo correzione
aggiungi`). Da lì la rilegge prima di ogni risposta, anche dopo una compattazione, e la passa ai
subagenti che lancia. `arturo correzione elenco` ti mostra cosa ha scritto, `arturo correzione togli N`
ne toglie una. Le correzioni restano sul tuo computer e valgono per la sessione: dopo `/clear` si
riparte da zero.

**Perché**: al Computer Club è capitato di vedere lo stesso errore tre volte di fila, ogni volta
dopo averlo fatto notare. Detta in chat, una correzione si allontana nel contesto, si perde nel
riassunto di una compattazione e non arriva ai subagenti. Una correzione che vale sempre, non solo
oggi, la metti nel `CLAUDE.md` con `/fine`.

---

## 2026-11-04 — Un aggiornamento rimandato non aspetta più le altre sessioni

**Cosa cambia**: se alla chiusura di una sessione l'aggiornamento automatico si ferma perché un'altra
sessione è ancora aperta, alla chiusura dopo si installa lo stesso, anche con altre sessioni aperte.
Prima aspettava che chiudessi l'ultima, oppure un'apertura di Claude Code con una sessione sola.

**Perché**: chi tiene sempre una sessione aperta restava indietro per giorni senza accorgersene. Le
sessioni rimaste aperte usano da subito i controlli nuovi, come dopo `/aggiorna`. Se una di loro dà
errori, chiudila e riaprila.

---

## 2026-11-04 — Reinstallare Arturo riporta tutto quello che è tuo

**Cosa cambia**: se reinstalli Arturo da capo col blocco del README o di `/setup`, tornano anche gli
handoff dei tuoi progetti, ogni tuo file `.local` (per esempio l'account Google scelto o le parole da
non cercare nella memoria) e le skill, i comandi e gli agenti che hai fatto tu, anche con `/creaskill`.
Un comando che Arturo ha tolto in un rilascio resta invece nella copia messa da parte.

**Perché**: la promessa era "non perdi niente di tuo", ma la lista dei file da riportare ne nominava
solo una parte. Ora un file è tuo se Arturo non l'ha mai avuto: non serve aggiornare una lista a ogni
file nuovo.

---

## 2026-11-04 — /inizio avvisa quando apri la terza sessione

**Cosa cambia**: se apri `/inizio` mentre altre due sessioni di Claude stanno già lavorando, su
qualunque progetto, la ripartenza apre con una riga: quante sono, quali, e a che punto è la finestra
di 5 ore. Il lavoro parte lo stesso: chiudere una sessione lo decidi tu. Le sessioni ferme su altri
computer o nel cloud non contano, e una sessione ripresa dalla rotazione automatica non avvisa.

**Perché**: proposta n. 54. Il limite delle 5 ore è uno solo per tutte le sessioni
dell'account. Dal 15/10 al 4/11 è scattato 9 volte, sempre con tre sessioni o più, e ogni volta ha
fermato più progetti insieme e lasciato agenti a metà. Con una sessione sola non è mai scattato.

---

## 2026-11-04 — /segnala guarda se la segnalazione è già partita

**Cosa cambia**: prima di mostrarti l'anteprima, `/segnala` guarda le segnalazioni già partite da questo
computer, anche da altre sessioni. Se una racconta lo stesso fatto, Claude te lo dice col numero e la
data, e ti chiede se mandare la nuova come aggiunta a quella. Decidi tu: niente blocchi. Un'aggiunta
porta solo il nuovo, per esempio un caso diverso o un messaggio esatto, e dice a quale segnalazione si
lega.

**Perché**: proposta n. 53. Su 21 segnalazioni partite dal 19/10 al 4/11, tre problemi sono
partiti tre volte ciascuno, da sessioni che non si vedevano fra loro. Il confronto lo fa Claude sul
fatto, non sulle parole: un conteggio di parole uguali legava due casi su tre di uno stesso problema.

---

## 2026-11-04 — /inizio ricorda i todo di Claude fermi da giorni

**Cosa cambia**: all'avvio, `/inizio` elenca i todo che Claude deve fare e che non hanno avuto un passo
da più di 3 giorni, con l'ID e i giorni. La riga c'è anche quando apri la sessione con un compito, e
nella rotazione automatica: dopo il compito Claude ne riprende uno, o ti chiede se toglierlo. Una nota
sul todo non azzera il conteggio: conta solo un passo vero (una modifica, un cambio di stato). Un todo
messo in fermo apposta, o che aspetta un altro todo, resta fuori. Se un todo fermo chiede le tue mani,
per esempio una prova a banco, Claude lo segnala come assegnato male e ti propone di passarlo a te.

**Perché**: proposta n. 52. Quattro decisioni passate a Claude il 28/10 erano ancora aperte il
4/11, dopo tre sessioni sullo stesso progetto: il compito nuovo passava sempre davanti.

---

## 2026-11-04 — Un agente ripreso fuori dalla sua copia si ferma e lo dice

**Cosa cambia**: un agente lanciato in una copia separata (`isolation: "worktree"`) che si ferma, per la
quota finita o la rete, e poi viene ripreso, adesso controlla dove si trova. Se la sua copia non c'è più
e lavora nella cartella della sessione che l'ha lanciato, riceve un avviso e non può modificare file né
lanciare comandi lì. Può leggere, si ferma e scrive nel report che la copia è sparita e cosa gli resta da
fare. La sessione decide: rilanciare il lavoro in un agente nuovo con la sua copia, oppure lasciarlo
lavorare lì.

**Perché**: segnalazione n. 51. Claude Code toglie la copia di un agente che si ferma senza
modifiche, e alla ripresa lo fa lavorare nella cartella della sessione, senza avviso. Due agenti su tre
hanno fatto commit sul ramo della sessione, e il file a metà di uno è poi andato perso (segnalazione n. 55).

---

## 2026-11-04 — L'avviso dell'aggiornamento dice cosa lo ferma

**Cosa cambia**: se hai modifiche non salvate con un commit in `~/.claude`, l'avvio non dice più che la
versione nuova "si installa da sola alla chiusura". Dice che è ferma, quali file la fermano, e come
sbloccarla: salvarle con `/fine`, e allora si installa alla chiusura dopo, oppure `/aggiorna` subito,
che le salva col tuo sì. La barra in basso dice "serve /aggiorna". Appena salvi le modifiche, l'avviso
torna a dire che si installa da sola. E quando un'installazione automatica non parte, l'avvio dice solo
questo, con i file che l'hanno fermata, senza ripetere nella riga dopo che si installa da sola.

**Perché**: segnalazione n. 49. L'aggiornamento automatico si fermava per una sua modifica non
salvata, ma l'avvio diceva insieme "si installa da sola alla chiusura" e "non è partito", e alla sessione
dopo tornava a promettere l'installazione senza dire come sbloccarla. Ha dovuto lanciare `/aggiorna` a
mano per scoprirlo.

---

## 2026-11-04 — Scrivere da terminale nei plugin installati chiede conferma

**Cosa cambia**: se Claude scrive da terminale dentro la cartella dei plugin installati
(`~/.claude/plugins`), ora ti chiede conferma, anche quando il file ha un nome qualsiasi e anche quando
il percorso è relativo, dopo un `cd ~/.claude`. Leggere quei file o copiarli altrove resta senza domande.

**Perché**: quando Arturo è installato come plugin, le sue guardie e il suo aggiornamento stanno in quella
cartella. Chi la modifica può spegnere le protezioni. La guardia lo sapeva già, ma il filtro che decide
quando chiamarla non conosceva quella cartella: passavano senza domande le scritture su file dai nomi
nuovi. Ora il filtro chiama la guardia anche su ogni comando che entra con `cd` in `~/.claude` o che parte
da lì, e lo stesso vale per una scrittura relativa nella cartella delle guardie.

---

## 2026-11-04 — Cancellare la cartella temporanea intera chiede conferma

**Cosa cambia**: un `rm -rf /tmp`, un `rm -rf "$TMPDIR"` o uno `shutil.rmtree` sulla cartella temporanea
del sistema ora ti chiedono conferma. Cancellare una cartella dentro, come una prova appena creata,
continua a passare senza domande.

**Perché**: la cartella temporanea intera contiene anche gli appunti di lavoro delle altre sessioni di
Claude aperte, e un comando che la svuota li cancella tutti. Le guardie la trattavano come una cartella
temporanea qualsiasi. Ora la guardia delle cancellazioni e l'elenco dei file di fine sessione usano la
stessa regola: la cartella temporanea stessa, o una che la contiene, non è mai un file temporaneo.

---

## 2026-11-04 — Claude salva a ogni compito finito

**Cosa cambia**: quando Claude finisce un compito che lascia una traccia (un commit, un file, una
decisione, un todo), salva subito con `/fine --rotazione`, anche se la sessione è ancora leggera:
scrive l'appunto della giornata, aggiorna i todo e la memoria, e ti dice cosa ha fatto e dove sta.
Se il passo dopo tocca ancora a lui, rinnova anche la sessione come prima. Se tocca a te, si ferma lì,
col lavoro già salvato.

**Perché**: prima il salvataggio andava insieme al rinnovo della sessione. Quando il passo dopo era tuo,
o non c'era, non partiva nessuno dei due, e i risultati restavano solo nella conversazione finché non
scrivevi `/fine`.

**Da sapere**: un'azione che non lascia niente da salvare, come accendere la musica, non fa partire il
salvataggio. E un aggiornamento di Arturo rimandato non si installa più quando la sessione si rinnova:
aspetta che tu riapra Claude Code. Prima poteva arrivare proprio in quel momento, e la sessione rinnovata
restava senza lo strumento che la fa ripartire da sola.

---

## 2026-11-04 — Da cosa è fatto Arturo

**Cosa cambia**: c'è una pagina nuova, `docs/come-e-fatto.md`, con il disegno di come stanno insieme
le parti. In cima ci sei tu, con la tua Orsa: le tue istruzioni, la tua voce e la tua memoria, che
gli aggiornamenti non toccano. Sotto c'è Arturo, che contiene skill adattate da progetti aperti di
altre persone e te ne consiglia altri. Più sotto ancora ci sono Claude Code e il modello di Anthropic.

```diagramma
  tu
   │  chiedi, correggi, scrivi come scrivi
   ▼
┌─ Orsa ─────────────── ~/.claude, è tua: gli aggiornamenti non la toccano ─┐
│  CLAUDE.md · personale/<skill>.md · memoria · todo · handoff              │
│  la tua voce: "Come scrivo" nel CLAUDE.md + personale/humanizer.md        │
└──────────────────────────────────┬────────────────────────────────────────┘
                                   │ Arturo la legge e la rispetta
┌─ Arturo ─────────────── lo aggiorna chi lo mantiene, con rilasci firmati ─┐
│  guardie · comandi · skill · memoria Melchior · mod · telemetria          │
│                                                                           │
│  adattati da progetti aperti, dentro Arturo:                              │
│    humanizer ............. ◄── blader/humanizer (MIT)                     │
│    italiano-semplificato . ◄── ASD-STE100 via AminBlg/SimpleEnglish (MIT) │
│    prompt-master ......... ◄── nidhinjs/prompt-master (MIT)               │
│    intervista e deleghe .. ◄── mattpocock/skills (MIT)                    │
│                                                                           │
│  consigliati, li installi dalla loro fonte:                               │
│    Impeccable ............ ◄── pbakaus/impeccable (Apache-2.0)            │
│    Hallmark .............. ◄── Nutlope/hallmark (MIT)                     │
│    diagram-design ........ ◄── cathrynlavery/diagram-design (MIT)         │
│    scrape ................ ◄── D4Vinci/Scrapling (BSD-3)                  │
└──────────────────────────────────┬────────────────────────────────────────┘
                                   │ hook, skill, comandi, permessi
┌─ Claude Code ──────────────────── di Anthropic, a pagamento ──────────────┐
│  il programma nel terminale: legge e scrive i file, lancia i comandi      │
└──────────────────────────────────┬────────────────────────────────────────┘
                                   │ la conversazione esce dal tuo computer
                       il modello (Claude, sui server di Anthropic)
```

**Perché**: Arturo usa il lavoro di altri, e chi lo usa ha diritto di sapere di chi è ogni pezzo, con
quale licenza e chi lo aggiorna. La pagina ha anche la tabella di chi aggiorna cosa.

**Da sapere**: diagram-design, la skill per i diagrammi, è consigliata e si installa dalla sua fonte
(`docs/diagram-design.md`). La pagina dice anche come stanno insieme i tre lavori della scrittura:
`italiano-semplificato` per il testo tecnico, la tua voce per la prosa, `humanizer` per togliere i
segni dell'IA.

---

## 2026-11-04 — I testi che scrivi con Claude suonano tuoi

**Cosa cambia**: c'è una skill nuova, `humanizer`. Quando un post, un'email o una proposta suonano
scritti da un'IA, chiedi a Claude di renderli tuoi, oppure di passarli da `humanizer` prima di
consegnarli. La skill toglie i contrasti inventati ("non è solo X, è Y"), le chiuse a effetto, gli
elenchi di tre messi per abitudine, le lineette ovunque, le parole gonfie come "fondamentale" e
"ecosistema", e i resti della chat come "Spero ti sia utile". Non aggiunge fatti, nomi o numeri.

**Perché**: un testo che suona da IA si riconosce, e chi lo legge smette di fidarsi anche di ciò
che è vero. La skill segue il tuo modo di scrivere: se le dai un tuo testo come campione, imita
quello; altrimenti legge la sezione "Come scrivo" del tuo `CLAUDE.md`, che `/setup` ha scritto con
te. Il campione vince sulle regole: se tu usi le lineette, restano. La tua voce ha anche un file
tutto tuo, `~/.claude/personale/humanizer.md`, con i tuoi testi, le tue regole e le tue correzioni:
quando correggi un testo riscritto, Claude ti propone di aggiungere la correzione, e la scrive solo
col tuo sì. Per i testi in inglese la skill usa l'originale di blader così com'è.

**Da sapere**: è l'adattamento italiano di humanizer di blader, un progetto open source con licenza
MIT. Prende il posto del catalogo dei tic che stava dentro la skill `italiano-semplificato`, che
adesso usa lo stesso elenco: i cataloghi non sono più due.

---

## 2026-11-04 — Claude ti fa le domande giuste, e rispiega quando non è chiaro

**Cosa cambia**: quattro cose che succedono da sole, senza comandi nuovi.
Se chiedi un'idea ancora da decidere ("vorrei un sito per l'associazione"), Claude ti fa
domande a giri, ognuna con la sua risposta consigliata: puoi rispondere "sì a tutto".
`/guidami` cerca anche le cose che chiedi sempre uguali e te le propone da delegare, con la
scheda di come Claude le farebbe da solo. Quando un passo lo puoi fare solo tu su un sito, come
la console di Google Cloud, Claude ti prepara una procedura guidata da lanciare nel Terminale,
una schermata per volta. Se scrivi "non ho capito", Claude rispiega da capo in parole semplici,
invece di ripetere.

**Perché**: chi inizia non sa quali domande servono, e non sa cosa delegare. Davanti a dieci
passi scritti in chat, chi non ha mai usato un terminale perde il filo. Sono due dei blocchi che
Arturo vuole togliere: non sapere cosa chiedere, e il terminale.

**Da sapere**: le idee vengono da `mattpocock/skills` (licenza MIT), riscritte dentro
prompt-master, `/guidami`, la guida a Google e lo stile Conciso. La procedura guidata vuole un Terminale
vero: col prefisso `!` non può leggere quello che scrivi.

---

## 2026-11-04 — Se il controllo dei segreti non parte, Arturo ti dice perché

**Cosa cambia**: prima di ogni commit una guardia cerca password e chiavi nelle modifiche. Quando
non riesce a leggerle, adesso il popup dice il motivo e come ripararlo: la cartella appartiene a un
altro utente del computer, un altro git sta lavorando sullo stesso repository, l'indice di git è
rotto, oppure git ha impiegato più di 4 secondi. `/diagnosi` prova lo stesso controllo sul progetto
e riporta l'errore esatto.

**Perché**: la telemetria ha mostrato che in una settimana il popup "scansione fallita" è comparso
8 volte su un'installazione, e 7 volte la risposta è stata sì. Ogni sì faceva partire il commit
senza controllo dei segreti, e il messaggio non diceva cosa fare per rimetterlo in piedi.

**Da sapere**: il popup chiede ancora la conferma, e se dici sì il commit parte senza il controllo
dei segreti, come prima.

---

## 2026-11-04 — `/monitor` ti mostra le fonti che sa leggere

**Cosa cambia**: la prima volta che scrivi `/monitor`, Arturo ti dice quali fonti sa già leggere per
te (la posta, i todo, le sessioni con Claude, la memoria), quali mancano e cosa serve per
collegarle. Scegli tu quali usare, e Arturo salva la scelta in `data/monitor/fonti.json`.

**Perché**: lo smistamento, cioè il giro che legge quello che ti arriva e ne ricava le cose da fare
in ordine di urgenza, deve sapere prima quali fonti può leggere. Questo è il primo pezzo; il giro
quotidiano arriva con un prossimo aggiornamento.

**Da sapere**: come si aggiunge una fonte tua sta in `docs/monitor-ponti.md`.

---

## 2026-11-03 — Gli aggiornamenti non restano più fermi

**Cosa cambia**: se alla chiusura c'era un'altra sessione aperta, l'aggiornamento si installa
all'avvio dopo, quando quella che parte è l'unica sessione. Se una tua modifica a un file di
Arturo va in conflitto col rilascio, il rilascio si installa lo stesso. La tua versione resta in
`personale/conflitti/`, e all'avvio Claude ti propone di riportarla nella tua parte della config.

**Perché**: un'installazione è rimasta ferma per undici giorni. Alla chiusura c'era sempre un'altra
sessione aperta, e ogni aggiornamento veniva rinviato. Un conflitto, invece, fermava tutti gli
aggiornamenti dopo, finché non lanciavi `/aggiorna`.

**Da sapere**: un conflitto su `settings.json` o su un `CLAUDE.md` resta da risolvere con te, con
`/aggiorna`, perché quei file sono tuoi.

---

## 2026-11-03 — Quando modifichi le istruzioni di Arturo, ti chiede conferma una volta sola

**Cosa cambia**: quando Claude modifica un `CLAUDE.md`, ti compare una conferma sola. Prima la
guardia rifiutava la modifica e diceva a Claude di chiederti il permesso in chat. Poi un file di
sblocco faceva comparire un'altra conferma, e a volte una terza, se Claude provava dalla shell.

**Perché**: in una settimana le conferme sul `CLAUDE.md` sono state 47, e i sì 43. Una domanda che
ricevi due o tre volte per la stessa modifica insegna a dire sì senza leggere.

**Da sapere**: la protezione resta, perché ogni modifica a un `CLAUDE.md` chiede ancora. Se in
`hooks/protect_claude_md.local` hai scelto `allow` o `deny` per i `CLAUDE.md`, vale la tua scelta.

---

## 2026-11-03 — `/inizio` con una frase non ti chiede di ripeterlo

**Cosa cambia**: se scrivi `/inizio` seguito da una frase che è tutta compito, Arturo sceglie il
progetto e non aggiunge più "Se è un altro progetto, ripeti /inizio col nome giusto". L'invito resta
quando Arturo ha interpretato un nome scritto in modo diverso.

**Perché**: l'invito a ripetere serve quando un nome è stato letto male, non quando hai descritto il
lavoro da fare.

**A chi serve**: a chi apre le sessioni scrivendo il compito al posto del nome del progetto.

---

## 2026-11-03 — Un mod solo, con sei parti

**Cosa cambia**: i sei mod di Arturo diventano uno, `skills/arturo`, che Claude Code carica come
`arturo@skills-dir`. Le parti sono le stesse di prima e fanno le stesse cose: `apri`, `cache-fredda`,
`dafare`, `redazione-segreti`, `rotazione` e `testata`. Ognuna sta in una cartella di
`skills/arturo/hooks/`. Cambiano tre dettagli:
- per spegnere una parte la scrivi in `~/.claude/arturo/parti.json`, per esempio
  `{"spente": ["dafare"]}`, e vale dalla sessione dopo;
- il tool della rotazione si chiama `mcp__arturo__ruota`;
- la barra di `/dafare` riparte accesa, anche se l'avevi nascosta con `/dafare nascondi`.

**Perché**: meno pezzi da caricare e da tenere allineati. Lo stesso mod entra nel pacchetto plugin di
Arturo, dove il plugin lo porta con sé: il tool e i comandi hanno lo stesso nome nel clone e nel plugin.

**A chi serve**: a tutti. Vale dalla prossima sessione aperta dopo l'aggiornamento. Se avevi spento un
mod con `claude plugin disable`, quella scelta non vale più: scrivi la parte in `parti.json`.

---

## 2026-11-03 — Escono i mod `riscrivi-bash` e `gws`: al loro posto due hook

**Cosa cambia**: esce il mod `riscrivi-bash`, ed esce il mod `gws`. I comandi restano quelli che
scrive Claude: nessun mod li cambia più prima di eseguirli. Quello che facevano i due mod lo fanno
l'avvio e due hook:
- zsh si comporta come bash grazie all'avvio, come dalla 0.2.0. Un glob in un'opzione senza
  virgolette (`--include=*.md`) ora parte com'è, senza blocco.
- `timeout`, che sul Mac non esiste, non viene più tolto: `bash-dispatcher.sh` ferma il comando e
  dice a Claude come scriverlo.
- `gws gmail messages` non viene più corretto: `hooks/gws-esito.py` ferma il comando e dà a Claude
  la forma giusta, `gws gmail users messages`.
- Se `gws` fallisce per credenziali mancanti, lo stesso hook ti avvisa in una riga, dice a Claude di
  fermarsi e chiederti il login, e rifà subito il controllo dei token.

**Perché**: in modalità auto Claude Code respinge un comando cambiato da un mod dopo la sua
approvazione, e il comando va rilanciato identico. Un hook che ferma e spiega non cambia niente: il
comando che parte è quello approvato.

**A chi serve**: a tutti. Vale dalla prossima sessione aperta dopo l'aggiornamento. Se avevi spento
uno dei due mod con `claude plugin disable`, non devi fare niente.

---

## 2026-11-03 — All'avvio il blocco di Arturo, con la stella

**Cosa cambia**: sotto l'intestazione di Claude Code, al posto della riga della 0.2.0, compare un
blocco di tre righe accanto a una stella in pixel che pulsa per una ventina di secondi. La prima riga
dice "Arturo" e il numero della versione. La seconda dice lo stato in parole: le modifiche non ancora
rilasciate, un aggiornamento in arrivo, un controllo che non parte. La terza ha due link: la roadmap
e la pagina per mandare Arturo a qualcuno. Quando la roadmap cambia, o ogni due settimane, il link
della roadmap lo dice. In una finestra stretta la stella sparisce e restano le righe.

**Perché**: la riga della 0.2.0 usava sigle e numeri. Il blocco dice cosa fare in parole, e porta
alla roadmap chi vuole commentare cosa arriva.

**A chi serve**: a tutti. Si vede dalla prossima sessione aperta dopo l'aggiornamento. Per non vedere
più l'invito alla roadmap scrivi `{"pausa": "sempre"}` in `~/.claude/session-env/roadmap-vista.json`.

---

## 2026-11-03 — In modalità auto un comando parte al primo colpo

**Cosa cambia**: in modalità auto molti comandi venivano respinti una volta e andavano rilanciati
identici, circa 15 volte in un'ora di lavoro (segnalazione n. 45 e segnalazione n. 46). Succedeva
ai comandi con un `*`, un heredoc, un `=` o una variabile. Ora partono al primo colpo. In più
`/inizio` controlla che la copia separata, quando un'altra sessione lavora sullo stesso progetto,
parta dal tuo ultimo lavoro salvato e non dalla copia online.

**Perché**: il mod `riscrivi-bash` aggiungeva `setopt` davanti al comando dopo che la modalità auto
lo aveva già approvato, e Claude Code respinge un comando cambiato dopo l'approvazione. Adesso
quelle opzioni di zsh le imposta l'avvio della sessione una volta sola, e il comando resta com'è.

Dopo la 0.2.0, se l'avvio non ha scritto le opzioni (una sessione aperta prima dell'aggiornamento),
il mod mette ancora `setopt` davanti, ma una volta sola: il rilancio passa al secondo colpo e i
`setopt` non si accumulano più (segnalazione n. 47 e segnalazione n. 48).

**A chi serve**: a chi usa la modalità auto su un Mac, cioè quasi a tutti. Vale dalla prossima
sessione aperta dopo l'aggiornamento.

---

## 2026-11-03 — Arturo ha un numero di versione: questa è la 0.2.0

**Cosa cambia**: la versione di Arturo non è più una data ma un numero. Questo rilascio è la
0.2.0, e la testata all'avvio scrive "Arturo 0.2.0". I rilasci di prima hanno ricevuto un numero
anche loro, dalla 0.1.0 (12 ottobre) alla 0.1.29 (3 novembre mattina). L'ultima cifra sale a ogni
rilascio di correzioni, quella di mezzo quando esce un blocco della roadmap: il prossimo, il plugin,
sarà la 0.3.0. La 1.0 sarà il rilascio pubblico.

**Perché**: una data diceva quando era uscito un rilascio, non quanto Arturo era cresciuto. Con il
numero la roadmap può dire in quale versione arriva ogni cosa.

**A chi serve**: a tutti, senza fare niente. L'aggiornamento arriva come sempre alla chiusura della
sessione. Se segnali un problema, la versione da scrivere è il numero.

---

## 2026-11-03 — A ogni passo finito la sessione si rinnova da sola

**Cosa cambia**: quando Claude chiude un passo del piano o un compito, con i test verdi, salva con
`/fine --rotazione` e rinnova la sessione da solo: `/clear`, poi `/inizio` sul passo dopo. Tu non scrivi
più `/fine`, `/clear` e `/inizio` a mano fra un passo e l'altro. Il `/fine` completo gira una volta al
giorno, dalle 18. Le note che chiedono il tuo sì aspettano nell'handoff, e il prossimo `/fine` che scrivi
tu te le propone.

**Perché**: una sessione lunga si appesantisce e Claude ricorda peggio. Una sessione nuova a ogni passo
riparte leggera, con il contesto che serve.

**A chi serve**: a chi lavora su piani a più passi. La rotazione non parte se premi Esc, se c'è un
errore, se hai del testo nella casella o se la sessione dura meno di 3 minuti. Si spegne con
`ARTURO_ROTAZIONE=0`.

---

## 2026-11-03 — Arturo si presenta all'avvio, e i banchi rossi non ti disturbano più

**Cosa cambia**: all'avvio, subito sotto l'intestazione di Claude Code, compare una riga di Arturo:
la sua versione, quella di Claude Code, la deriva della tua config (quanti file di Arturo hai cambiato)
e l'aggiornamento in arrivo, se c'è. `/versione` la ripete col dettaglio. I banchi di prova delle
guardie, quando diventano rossi, non compaiono più sotto il prompt né all'avvio: ripartono da soli
dopo mezz'ora, e se restano rossi il nome del banco arriva a chi mantiene Arturo con la telemetria.

**Perché**: l'avviso dei banchi chiedeva a te di riparare una cosa che ripara chi mantiene Arturo, e
spesso era un rosso passeggero. La riga di testata dice invece in un colpo d'occhio con quale Arturo
stai lavorando. Il logo di Claude Code resta: nessuna opzione e nessun mod lo può sostituire.

**A chi serve**: a tutti. Se hai spento la telemetria, i banchi rossi restano sul tuo computer, in
`~/.claude/cache/banchi-ultimo-esito.txt`, e `/diagnosi` li legge.

---

## 2026-11-03 — /fine pesa meno, e a sessione vuota fa solo il sync

**Cosa cambia**: `/fine` è lungo poco più della metà. Le parti che servono solo in un caso (il
worktree, la retention, le tue aggiunte alla coda, gli opzionali) stanno in file di `shared/` che
Claude legge solo quando quel caso si presenta. Se la sessione non ha file, commit, todo né progetto,
`/fine` salta tutte le fasi e fa solo il sync della config.

**Perché**: proposta n. 29. `/fine` entrava intero nel contesto a ogni lancio, anche a sessione
vuota, e pesava sull'uso di Claude Code più di ogni altro comando.

**Da sapere**: le fasi e le regole sono le stesse. Il modello resta quello della sessione.

## 2026-11-03 — Con due Chrome collegati, Claude resta su quello che hai scelto

**Cosa cambia**: se hai più Chrome collegati a Claude, Claude ricorda il browser che hai scelto e,
dopo un errore di collegamento, controlla di essere ancora lì. Se è tornato sull'altro, lo
riseleziona e te lo dice. Per farti scegliere, descrive ogni browser da quello che mostra.

**Perché**: segnalazione n. 44. I nomi dei browser ("Browser 1", "Browser 2") cambiano durante la
sessione, e dopo una disconnessione i comandi tornavano sul Chrome sbagliato senza avviso. La causa
sta nell'estensione di Chrome: Arturo non può correggerla, ma può far controllare Claude.

## 2026-11-03 — Un amend non riscrive più il commit di un'altra sessione

**Cosa cambia**: `git commit --amend` chiede conferma se l'ultimo commit del repository non l'ha
fatto la stessa sessione. Se il commit è suo, tace come prima.

**Perché**: segnalazione n. 25. Due sessioni lavoravano sullo stesso progetto. Fra il commit di una e
il suo amend per un refuso, l'altra aveva fatto un commit, e l'amend ha riscritto quello. Nessuna
guardia l'aveva fermato.

**Da sapere**: per riconoscere i suoi commit, Arturo annota dopo ogni `git commit` l'ultimo commit
della sessione, in un file di `~/.claude/session-env`. Un amend su un commit di ieri chiede anche se
il commit è tuo: conferma. Per un refuso nel messaggio basta lasciarlo. `git reset` e `git rebase`
restano come prima.

## 2026-11-03 — La telemetria dice anche come usi Arturo, non solo quanto

**Cosa cambia**: alla chiusura di ogni sessione Arturo registra quanto è durata e quanti messaggi
hai scritto, solo in fasce larghe (meno di 5 minuti, fino a 30, fino a 2 ore, oltre; 1, da 2 a 5, da
6 a 20, oltre 20 messaggi), e quali skill di Arturo hai usato. Per contarli legge sul tuo computer la
cronologia della sessione: non ne esce nessun testo, e una skill tua conta come `altro`. Alla prima
sessione dopo l'aggiornamento Claude ti dice cosa esce di nuovo e come spegnerlo.

**Perché**: finora chi mantiene Arturo vedeva quante sessioni apri, non come lavori. Una sessione di
due minuti che finisce con `/fine` e una di due ore pesano uguale. Con le fasce si vede dove Arturo
ti fa perdere tempo, per esempio una chiusura lunga anche a sessione vuota.

**Da sapere**: la pagina [privacy](docs/privacy.md) ora dice la base giuridica senza riserve, il
legittimo interesse, e dice che l'email del lunedì a chi mantiene Arturo porta la sezione "Chi lo
usa". La telemetria si spegne sempre con `python3 ~/.claude/bin/arturo telemetria spegni`.

---

## 2026-11-02 — /inizio capisce una frase, e un passo fermato diventa un comando per te

**Cosa cambia**: se scrivi a `/inizio` cosa vuoi fare senza il nome del progetto ("oggi ho
scaricato molti documenti, riordinameli"), la frase diventa il compito della sessione. Claude ti
propone il progetto più vicino, o di lavorare dove sei, e non te la fa riscrivere (segnalazione
n. 39). Un testo molto lungo non dà più un errore tecnico con Python 3.9 (segnalazione n. 42).

Quando il controllo di sicurezza della modalità auto di Claude Code ferma un passo che hai già
approvato, non ti chiede niente: il passo resta fermo. Ora Claude ti prepara un solo comando da
lanciare tu col prefisso `!`, e ti dice in una frase cosa fa. Vale per la riga di Homebrew in
`~/.zprofile` (segnalazione n. 36), per lo sblocco di una guardia (segnalazione n. 38) e per un
passo su un tuo server (segnalazione n. 41). Lo sblocco delle guardie sui servizi di avvio e sui file
di config lo lanci sempre tu, col prefisso `!`.

**Da sapere**: se il progetto sta fuori dalle cartelle che Claude Code ha aperto, la shell torna alla
cartella di partenza dopo ogni comando. `/inizio` ora se ne accorge e ti propone `/add-dir`, e fino
ad allora `/inizio` e `/fine` lavorano nella cartella giusta (segnalazione n. 37). Se colleghi Chrome
con `/chrome` a sessione aperta, gli strumenti del browser arrivano solo dopo `/exit` e
`claude --continue`: Claude ora te lo dice subito (segnalazione n. 40). Un programma che macOS avvia
da solo (un LaunchAgent) non può scrivere in iCloud Drive, Documenti e Scrivania: Claude mette dati e
script altrove.

**Il principio dietro**: quando Claude non può fare un passo, ti dice subito il gesto che serve,
in una riga.

---

## 2026-11-01 — Arturo si installa incollando un link in Claude Code

**Cosa cambia**: per installare Arturo ora basta Claude Code. Scrivi `claude` e incolla la frase
`Installa Arturo: https://arturo.stellakamikaze.org/inizia/`. Claude legge la pagina, scarica lo
script, lo confronta con la copia su GitHub e lo lancia dopo il tuo sì. Se manca un programma, lo
installa col tuo sì. Lo script mette Arturo dentro `~/.claude` senza spostare la cartella: login,
conversazioni, plugin installati e il tuo `CLAUDE.md` restano dove sono. I file sostituiti, compreso il
`settings.json` che avevi, vanno in una copia con la data nel nome: `/setup` ti propone di riportare
hook, plugin e preferenze. Poi scrivi `/exit`, `claude` e `/setup`. `/setup` fa in silenzio i controlli
tecnici e ti fa conoscere da Claude: con un sì legge le tue ultime conversazioni, con un altro sì
guarda le cartelle che gli indichi, e ti propone un `CLAUDE.md` con la fonte di ogni riga. Alla fine
ti propone un primo lavoro vero, sul tuo materiale.

**Da sapere**: la lettura delle cartelle non apre mai cartelle di sistema, cartelle nascoste,
`.ssh`, chiavi, password manager, file `.env`, credenziali e documenti d'identità, di salute o di
banca. Da Download legge solo i nomi. Quello che legge passa dalla conversazione con Anthropic, come
ogni richiesta a Claude, e non va a chi mantiene Arturo. In telemetria esce solo che hai passato le
fasi 2b e 2c, mai il ritratto. Quello che legge resta nella cronologia della conversazione, che Claude Code
tiene sul computer e cancella da sola dopo 90 giorni: Arturo non ne fa altre copie. La strada a mano
resta, nel README e sul sito, per chi preferisce il terminale. Le finestre di sistema, come
l'installazione degli strumenti di Apple o la conferma di Windows, le confermi tu.

**Il principio dietro**: la persona fa solo quello che solo una persona può fare, e vede tutto quello
che Claude legge.

---

## 2026-11-01 — Le guardie del 31/10 chiudono i buchi trovati dalla revisione

**Cosa cambia**: il giorno dopo il cambio che ha tolto le conferme sul tuo lavoro, una revisione ha
cercato i modi per far passare un rischio vero senza conferma. Ne ha trovati 38, e una seconda
revisione, sulle correzioni, ne ha trovati altri 7: ora sono chiusi tutti e 45.
Qualche esempio. Uno stash conta come salvato solo se il comando salva proprio quello stash, e
`git stash clear` chiede. Un file caricato con `curl -d '@file'` chiede come `curl -d @file`. Un link
`mailto:` chiede anche se sta in una variabile. Un commit con un segreto chiede anche dopo un `cd -`.
Leggere una chiave privata in `~/.ssh` chiede, qualunque nome abbia. `rm -rf /*`, `rm -rf ~/*` e la
cancellazione del disco intero su Windows sono bloccati.

**Cosa resta uguale**: le conferme tolte il 31/10 sul tuo lavoro restano tolte. Un comando come
`find . | xargs grep -n rm` ora tace: prima chiedeva per la parola `rm` nel testo cercato.

**Il principio dietro**: togliere una conferma vale solo se il rischio vero resta coperto, e lo si
prova cercando apposta il modo di aggirarla.

---

## 2026-10-31 — Su Windows le guardie leggono il comando intero

**Cosa cambia**: se usi Arturo su Windows, le guardie leggono un comando su più righe come lo legge
bash. Prima un a capo scritto da `jq` o da python su Windows portava un carattere in più, e un
comando che continuava sulla riga dopo poteva mandare un file a un sito esterno senza chiederti
conferma. Ora la guardia lo vede e chiede. Su macOS e Linux non cambia niente.

**Da sapere**: chi mantiene Arturo prova ogni rilascio anche su Windows. Alcuni controlli lì non si
possono provare, perché Windows non concede i link simbolici senza la Modalità sviluppatore: il
controllo lo dice come salto, invece di passare in silenzio. Il rilascio si prova per intero su un Mac.

**Il principio dietro**: una guardia deve leggere il comando come lo esegue il sistema, non come appare.

---

## 2026-10-31 — Meno conferme sul tuo lavoro, le stesse guardie sui rischi veri

**Cosa cambia**: le guardie smettono di chiederti conferma per il lavoro tuo che si può rifare. Un
`rm` dentro una cartella temporanea, anche dopo un `cd`, non chiede più: la guardia segue i `cd` e
guarda la cartella vera. Cancellare un ramo git non chiede se i suoi commit stanno anche altrove.
Le guardie chiedono ancora per i rischi veri: un file che parte verso un sito esterno, un'email, un
link `mailto:` aperto da un programma, un segreto in un commit, la cancellazione di un ramo o di uno
stash che esistono solo lì. In modalità auto Arturo dice al classificatore di Claude Code quale
lavoro è tuo: le tue macchine, i tuoi repository, i deploy delle tue app, la lettura del web. Le
regole che negavano tutta una famiglia di comandi sono diventate più strette: per esempio leggere
`~/.ssh/config` si può, leggere una chiave no (dal 1/11 anche una chiave con un nome libero).

**Se una conferma ti sembra inutile**: chiedi a Claude da dove viene. Una conferma di una guardia si
allenta coi file `.local` in `hooks/`. Un diniego del classificatore si allarga con una riga in
`autoMode`, che Claude ti propone e scrive dopo il tuo sì. Il README lo spiega nella sezione
"Personalizzazione".

**Il principio dietro**: una guardia che chiede sempre insegna a dire sì senza leggere. Le conferme
servono solo dove un errore non si annulla.

---

## 2026-10-30 — Hallmark costruisce le pagine nuove, insieme a Impeccable

**Cosa cambia**: se fai siti o pagine, `/setup` nella fase 8c ti propone, dopo Impeccable, anche
Hallmark, una skill pubblica di Together AI. Hallmark costruisce da zero una pagina nuova, come una
landing o un sito vetrina: sceglie un tema da un catalogo di cinquanta, usa foto vere con il credito
e controlla la pagina su otto larghezze. Impeccable resta la guida: parte per prima, tiene le pagine
che esistono già, le app e le dashboard, scrive `DESIGN.md` e fa le rifiniture. Con tutte e due
installate, `/setup` ti propone una riga per il tuo `CLAUDE.md` che fa lavorare le due skill in
catena, e la scrive solo dopo il tuo sì. Come funziona e come si installa da sola:
`docs/hallmark.md`.

**Il principio dietro**: ogni skill fa la parte in cui è più forte, e il passaggio fra le due è
scritto. Arturo non copia nessuna delle due: le installi dagli autori e ricevi le loro versioni nuove.

---

## 2026-10-30 — /fine chiude in un comando, e i tuoi todo possono stare nel tuo strumento

**Cosa cambia**: la parte finale di `/fine` è un comando solo. Controlla l'handoff, mette nel cestino
gli handoff vecchi che ti ha mostrato prima e nessun altro, rigenera l'indice, poi salva e manda la
config. La memoria, il tuo CLAUDE.md, i todo e `personale/` partono solo verso un repository privato, e
mai i file di servizio della memoria. Prima un modo di `git add` su Windows poteva non salvare
`personale/` senza dirlo. Se tieni i todo in un altro strumento, un programma tuo indicato in
`bin/fonte-task.local` li legge e li scrive al posto dell'archivio di Arturo (`docs/fonte-task.md`).
Se quello strumento non risponde, `/inizio` mostra i task dell'ultimo handoff con l'avviso NON
VERIFICATO, invece di dire che non c'è niente. `/inizio` riconosce il progetto anche quando scrivi il
compito subito dopo il nome o un nome a metà, e dice come l'ha interpretato. Il compito non passa più
dalla shell: un `$(...)` scritto lì non viene eseguito. I passi tuoi di `/fine` stanno in
`personale/fine-coda.py`, e le tue regole sugli handoff, sui progetti contenitore e sui tuoi script in
tre file `hooks/*.local`: gli aggiornamenti non li toccano.

**Il principio dietro**: i passi che non chiedono giudizio girano in un processo solo, e i tuoi dati
partono solo dove hai detto tu.

---

## 2026-10-30 — Le tue guardie accanto a quelle di Arturo, e meno conferme a vuoto

**Cosa cambia**: puoi aggiungere guardie tue senza toccare quelle di Arturo, e senza perderle al
prossimo aggiornamento. Le nomini in `hooks/bash-dispatcher.local`, una per riga, con il punto in cui
devono girare: prima del controllo dei comandi pericolosi, al suo posto sui comandi che toccano
`~/.claude`, dopo una conferma per farla cadere, o in fondo. In `hooks/protect_claude_md.local` scegli
cosa fare quando Claude modifica CLAUDE.md, i settings o gli hook: chiedere, lasciar fare o bloccare.
Lo sblocco che dai per una modifica protetta vale per la tua sessione, e chiudere un'altra finestra
non lo toglie più. Se lavori su più computer, l'avvio vede di nuovo il lavoro arrivato dagli altri
anche quando Arturo è collegato come upstream, e ti avvisa se la config è ferma a metà di un rebase.
Il passaggio fra computer non spezza più un aggiornamento di Arturo appena installato.
Due conferme in meno: `curl … | python3 -m json.tool`, che formatta il JSON e non esegue niente, e i
comandi di rete che non caricano un file. La conferma resta sull'invio di un file dal tuo computer,
anche con un `&` dentro l'indirizzo.

**Il principio dietro**: le regole tue stanno in file tuoi, che Arturo legge come dati e non esegue.
I file che proteggono tutto il resto, fra cui i due `.local`, restano fuori dalla tua scelta.

---

## 2026-10-30 — /fine è un salvataggio, e la barra tiene il ramo anche nella config

**Cosa cambia**: quando la conversazione si avvicina al limite, Claude ti propone `/fine` per
salvare il lavoro, e dopo puoi continuare nella stessa sessione. `/clear` e `/inizio` per ripartire da
capo te li nomina una volta sola per sessione, non a ogni avviso. La barra in basso mostra il ramo
anche quando lavori sulla config (`~/.claude`), su un progetto con maiuscole o spazi nel nome, o in
una copia a parte aperta da `/inizio`: prima in quei casi il ramo spariva.

**Il principio dietro**: un avviso che ripete sempre la stessa proposta smette di essere letto.

---

## 2026-10-29 — La scheda del terminale dice il progetto vero, "LAVORANDO" mentre Claude lavora e "SBLOCCA" solo quando servi tu

**Cosa cambia**: il titolo della scheda è il nome del progetto. Mentre Claude lavora diventa
"LAVORANDO · <progetto>", anche a turno finito se aspetta un comando o un agente lanciato in
background. Quando Claude aspetta te diventa "SBLOCCA · <progetto>": per una richiesta di permesso, una
domanda, un errore, o dopo un minuto fermo. Prima bastava la fine del turno, e la scheda diceva "tocca
a te" anche mentre Claude aspettava il risultato di un gate. Un server lasciato acceso (vite, un server
locale di anteprima) non conta come lavoro: nessuno ne aspetta la fine. Il nome è quello che `/inizio` ha trovato:
"/inizio due mondi" mostra "due-mondi-myway", non "due". Senza `/inizio` vale la cartella del
progetto in cui Claude scrive i file.

**Il principio dietro**: la scheda serve a vedere da fuori quale sessione ti aspetta davvero. Un
avviso che scatta a vuoto insegna a ignorarlo.

**Nel Terminale di macOS**: accanto al nome compariva in grigio il processo ("caffeinate ◂ claude").
Alla prima sessione dopo l'aggiornamento Arturo crea il profilo "Arturo", una copia del tuo con colori
e font uguali, senza processo, cartella e indicatore di attività nel titolo, e lo mette su tutte le
schede. Te lo dice con una riga all'avvio. La campanella resta: una scheda in secondo piano che
aspetta te la mostra, insieme a "SBLOCCA". Per tornare al profilo di prima: `python3 ~/.claude/bin/arturo schede ripristina`.

---

## 2026-10-29 — Claude trova il comando arturo per nome, una correzione resta una riga, la barra dice il progetto

**Cosa cambia**: all'avvio della sessione Arturo mette `~/.claude/bin` fra i percorsi dei comandi di
Claude. Così `arturo todo` funziona anche senza `python3 ~/.claude/bin/` davanti, e Claude non perde
un giro a cercarlo (segnalazione n. 33). Il promemoria che arriva con ogni messaggio dice anche che una
correzione a lavoro iniziato è una riga, "Brief corretto: ...", come nella skill prompt-master: niente
prompt e brief riscritti da capo per un nome di cartella (segnalazione n. 34). La barra in basso mostra
il progetto aperto, lo stesso della scheda del terminale, anche se hai aperto Claude Code dalla home
(segnalazione n. 35).

**Il principio**: due regole che si contraddicono costano a ogni messaggio. Una sola fonte, detta uguale
dove la si ripete.

---

## 2026-10-29 — Un handoff tolto da /fine si recupera per un mese

**Cosa cambia**: quando `/fine` tiene solo gli ultimi cinque handoff di un progetto, quelli vecchi non
si cancellano più. Vanno in `~/.claude/data/handoffs/.cestino/`, nella cartella del progetto, e ci
restano 30 giorni. Per riaverne uno, chiedi a Claude di riportarlo indietro, oppure sposta tu il file
da `~/.claude/data/handoffs/.cestino/<progetto>/` a `~/.claude/data/handoffs/<progetto>/`. Dopo 30
giorni il cestino si svuota per tutti i progetti, anche per quelli che non chiudi più con `/fine`. Il
cestino resta sul tuo computer e non entra in git (segnalazione n. 26).

**Il principio**: un file della persona non sparisce senza una via per tornare indietro.

---

## 2026-10-29 — Un file con le lettere accentate non fa più chiedere conferma a ogni commit

**Cosa cambia**: se nel commit c'è un file salvato con una codifica vecchia, come il CSV di una banca,
la guardia dei segreti lo legge lo stesso. Prima non riusciva a leggere le lettere accentate, diceva
"scansione fallita" e chiedeva conferma a ogni commit. Un segreto dentro quel file la guardia lo trova
ancora.

**Il principio**: una conferma chiesta a vuoto insegna a dire sì senza leggere. La telemetria ne ha
contate otto fra il 25 e il 27/10 su un'installazione sola.

---

## 2026-10-28 — Il lavoro di un worktree non resta indietro, e /inizio trova le cartelle col trattino basso

**Cosa cambia**: se una sessione ha lavorato in una copia a parte (un worktree) e i suoi commit non
sono tornati nella cartella principale, `/inizio` te lo dice in cima, col numero dei commit, e propone
di riportarli. `/fine` prova anche il merge quando il fast-forward non basta, e prima dell'handoff
controlla che il ramo sia davvero unito: se non lo è, te lo dice nella chiusura (segnalazione n. 20).
`/inizio mio-progetto` trova la cartella `mio_progetto` (segnalazione n. 21). Con la cartella dei
progetti scritta come `~/Progetti`, un progetto nuovo nasce lì e non in una cartella chiamata `~`
(segnalazione n. 19). `/diagnosi` non propone più di mettere nel repository cache, dipendenze e le
copie di lavoro di Claude Code (segnalazione n. 22).

**Il principio**: il lavoro fatto non deve sparire in silenzio. Un ramo non unito è lavoro che nessuno
vede: lo deve vedere chi apre la sessione dopo.

## 2026-10-28 — Il resto delle domande del Computer Club: sessioni dal pannello, segnalazioni seguite, skill proposte

**Cosa cambia**: dal pannello `/dafare` il tasto `o` apre una finestra nuova del terminale con Claude
già partito sul todo scelto (`/inizio progetto -- il todo`), su Mac, Windows e Linux. Prima di aprire
controlla che il numero indichi ancora il todo che vedi: dopo un merge che ha rinumerato i todo si
ferma, invece di partire su quello sbagliato. `/segnala stato`
ti dice a che punto sono le tue segnalazioni: in attesa, arrivate col loro numero, o corrette, con la
novità che lo racconta; `/novita` ti avvisa quando esce la correzione di una tua. `/proponi` porta a chi
mantiene Arturo una skill che hai scritto tu: la ripulisce con te da nomi e dati, ti mostra il testo e
parte solo dopo il tuo sì. Prima di un ultracode, Claude ti dice quanto costa e quanta quota ti resta.

**Il principio**: ogni pezzo risponde a una domanda fatta alla sera del 27/10: "clicco e vado avanti",
"quando faccio il segnale cosa succede?", "come la faccio arrivare agli altri?", "quanto mi è costato?".
Una promessa che nessun codice manteneva ("/novita la racconta con quel numero") ora ha il suo codice.

**Da sapere**: una segnalazione partita in differita ora tiene il suo numero; le correzioni nate da una
segnalazione la citano sempre come "segnalazione n. X". Della skill proposta esce solo il testo che hai
letto, come per `/segnala`: nessun file parte da solo.

## 2026-10-28 — Meno conferme quando Claude legge il web con uno script

**Cosa cambia**: uno script che legge pagine o servizi web, per esempio per cercare su archive.org una
copia dei link morti, non ti chiede più "Invio di dati (POST/upload)". La guardia anti-esfiltrazione
chiede conferma solo quando un file del tuo computer parte verso un server esterno (un upload con
`curl -F @file`), o quando un comando apre un canale di rete grezzo (`nc`, `/dev/tcp`). Il resto lo
giudica il classificatore di auto mode, che legge lo script e capisce se legge o se porta fuori dati.

**Il principio dietro**: una guardia chiede solo dove la forma del comando basta a decidere. Dove serve
capire cosa fa il codice, decide chi lo legge.

**Da sapere**: la conferma arrivava anche sulla sola lettura, e chi la vede dieci volte al giorno impara
a rispondere sì senza leggere. Se usi auto mode, il controllo resta: lo fa il classificatore.

---

## 2026-10-28 — Le domande della sera del Computer Club

**Cosa cambia**: la barra in basso scrive la quota in parole, "5 ore" e "settimana", e dice sempre a
che ora si azzerano le 5 ore. `/guidami` legge la quota: se ne avanza molta e l'azzeramento è vicino,
te lo dice e mette in cima i lavori lunghi che Claude può fare mentre tu fai altro. Se chiedi cos'è il
contesto, che differenza c'è tra git e GitHub, cos'è un branch, cosa succede alle tue modifiche quando
Arturo si aggiorna, cos'è un subagent o ultracode, Claude risponde in poche frasi e ti dice dove trovi
la cosa in Arturo. Quando `/segnala` arriva, ti dice il suo numero: è quello con cui la correzione
compare qui. Una segnalazione rimasta in attesa parte alla sessione dopo da sola, senza portarsi dietro
i dati d'uso prima delle 6 ore.

**Il principio dietro**: una domanda che torna tre volte a voce è una funzione che manca.

**Da sapere**: sono le domande fatte alla terza sera del Computer Club, il 27/10, da chi usava Arturo da
una settimana. Il pannello `/dafare` c'era già: ora il riepilogo di `/setup` lo presenta, insieme alla
barra e al suono di quando Claude ti aspetta.

---

## 2026-10-27 — /fine non lascia archivi a metà, e /segnala dice perché non è partita

**Cosa cambia**: se usi Arturo senza un tuo repository remoto, `/fine` toglie dal tracciamento di git
gli handoff, i todo e la memoria che erano già tracciati, e li lascia sul disco come sono. Prima la
pulizia degli handoff lasciava file cancellati e non salvati, che a ogni sessione sembravano lavoro in
sospeso. Se hai un remoto tuo, non cambia niente. Quando `/inizio` apre una copia a parte del progetto,
Claude scrive anche i testi lunghi dei comandi in una forma che Claude Code accetta. Se un'installazione
chiede la password del Mac (un comando con `sudo`), Claude non te lo passa più col prefisso `!`, dove
la password non si può scrivere: cerca prima una strada senza password, poi ti chiede di usare il
Terminale. Quando `/segnala` non riesce a inviare, il messaggio dice il codice che ha risposto il
server, oppure che la rete non ha risposto.

**Il principio dietro**: un errore che non dice la sua causa costa due volte, a te e a chi lo deve
correggere.

**Da sapere**: lo mostravano le segnalazioni n. 14, 15 e 16. Se una tua segnalazione non è partita,
rimandala dopo l'aggiornamento: il messaggio ci dirà dove si ferma.

---

## 2026-10-26 — L'aggiornamento non si ferma sui tuoi appunti, e un worktree non perde file

**Cosa cambia**: l'aggiornamento automatico parte anche se i tuoi archivi (handoff, todo, memoria)
hanno modifiche non salvate. Con Arturo come origin, la pulizia degli handoff di `/fine` lasciava file
cambiati, e quei file fermavano l'aggiornamento a ogni sessione. Ora quegli archivi restano come li hai
lasciati, e solo un file di Arturo cambiato ferma l'aggiornamento. Quando `/inizio` apre la sessione in
una copia a parte del progetto (un worktree, perché un'altra sessione lavora nella stessa cartella),
`/fine` riporta nella cartella principale anche i file che git ignora, come una cartella `lavoro/`.
Prima la rimozione della copia li cancellava senza avviso. `/inizio` dice anche come scrivere i comandi
nella copia: uno per volta, con i cicli in uno script, perché Claude Code rifiuta quelli che non sa
leggere. `/setup` ha una fase facoltativa in più, solo su Mac: Lancillotto annota in locale quali app e
file usi, e dopo tre giorni Arturo ti propone fino a tre lavori che può fare lui. La guardia delle
scritture vede più comandi, fra cui `tar -x`, `unzip -d`, `patch`, `git apply` e `git stash pop`.

**Il principio dietro**: un file tuo non si cancella e non ti blocca in silenzio, neanche quando sta
fuori da git.

**Da sapere**: lo mostravano le segnalazioni n. 13 e n. 14. Se il tuo aggiornamento automatico era
fermo, si sblocca con questo rilascio, perché la procedura si legge dal rilascio in arrivo. Se
Lancillotto non ti interessa, `/setup` salta la fase.

---

## 2026-10-24 — La telemetria manda meno, e conta meglio i tuoi sì

**Cosa cambia**: dalla telemetria esce meno di prima. Se un aggiornamento va in conflitto su un file
tuo, per esempio una skill che hai scritto tu, esce solo `file:altro`, mai il nome del file. Se una
guardia ferma un commit con un segreto, esce la famiglia del segreto, come `segreto-cloud`, e non più il
servizio, come `google-api-key`. Un comando tuo conta come `altro`, senza il nome. Delle guardie escono
solo i nomi di Arturo, da un elenco chiuso. Come versione esce solo il rilascio di Arturo: un tag tuo non esce. Un sì a una guardia conta anche su Monitor e quando il
comando poi fallisce: prima contava come un no. Il README non dice più che l'id è "non legato a te", e
la nuova pagina [`docs/privacy.md`](docs/privacy.md) dice chi tiene i dati, per quanto e come li cancelli.

**Il principio dietro**: la promessa del README deve dire esattamente ciò che esce. Un nome di file o
di servizio dice qualcosa di te, e un numero sbagliato porta a correggere la cosa sbagliata.

**Da sapere**: alla prima sessione Arturo ti avvisa di nuovo, perché cosa esce è cambiato. L'id è
casuale, ma chi mantiene Arturo può sapere quale persona c'è dietro se la conosce: per questo i dati non
sono anonimi. Le segnalazioni restano sul server 12 mesi, e di una segnalazione Telegram ed email ricevono solo il
numero, l'origine e il tipo. Cosa arriva su Telegram e per email, in tutto, lo dice `docs/privacy.md`. La spegni come sempre con `python3 ~/.claude/bin/arturo telemetria spegni`.

---

## 2026-10-23 — Un progetto riservato resta fuori dal sync

**Cosa cambia**: se togli dal sync gli appunti di un progetto, con una riga nel `.gitignore` della tua
config, `/fine` la rispetta. Prima li aggiungeva lo stesso e li avrebbe mandati al tuo repository
privato al primo sync. Gli appunti degli altri progetti viaggiano come prima, solo verso un repository
privato.

**Il principio dietro**: una scelta che fai tu sulla tua config vale più di una regola generale di
Arturo.

**Da sapere**: lo mostrava la segnalazione n. 12. Insieme agli appunti restano fuori anche i file
`.key` e `.env`, che il `.gitignore` di Arturo esclude già.

---

## 2026-10-23 — Claude ti ricorda di finire /setup, e una reinstallazione non perde niente di tuo

**Cosa cambia**: se hai installato Arturo e non sei arrivato in fondo a `/setup`, Claude te lo dice in
una riga all'inizio della sessione, una volta al giorno. Puoi rispondere di no: l'invito torna il giorno
dopo, e smette quando `/setup` arriva in fondo. Se reinstalli Arturo da capo coi comandi del README,
tornano al loro posto il tuo `CLAUDE.md`, `personale/`, la memoria, i todo e le tue scelte. Fra le
scelte c'è la telemetria spenta, che prima una reinstallazione riaccendeva. Arturo ora si installa
anche con una riga sola: `curl -fsSL https://arturo.stellakamikaze.org/installa.sh | bash`. Se Arturo
c'è già, la riga si ferma e ti dice di scrivere `/aggiorna`.

**Il principio dietro**: la telemetria ha mostrato installazioni nuove che non hanno mai aperto `/setup`,
o che si sono fermate a metà. Senza la configurazione Arturo non sa chi sei né dove stanno i tuoi progetti.

**Da sapere**: chi ha installato Arturo prima del 16 ottobre non riceve l'invito, perché allora `/setup`
non lasciava il segno di essere finito.

---

## 2026-10-22 — L'avviso sulla telemetria torna, e l'unione regge dopo un conflitto

**Cosa cambia**: alla prossima sessione Arturo ti ridice in due righe cosa manda la telemetria, perché
ora c'è una cosa in più: quando `block-dangerous` o `commit-secret-gate` ti chiedono conferma, esce anche
il nome della regola.
Se un aggiornamento si ferma su un conflitto vero e lo risolvi con `/aggiorna`, il resto
dell'aggiornamento continua a unire `settings.json` come impostazioni. Prima, dopo il primo conflitto,
tornava a unirlo riga per riga. `/diagnosi`, `/segnala`, `/aggiorna`, `/novita` e `/setup` scrivono i
percorsi con la tilde (`~/.claude`), che Claude Code accetta anche quando la sessione lavora in un worktree.

**Il principio dietro**: quando cambia cosa esce dal tuo computer, lo devi sapere da Arturo prima che
da un riepilogo.

**Da sapere**: della regola esce solo il nome, come `rm-cartella` o `google-api-key`, mai il file o la chiave. Gli hook che `/setup` ti riporta
da prima di Arturo restano dove l'altra app li aveva messi, e `/fine` li salva con `settings.json`.

---

## 2026-10-22 — Aggiornamenti senza conflitti sulle impostazioni

**Cosa cambia**: quando Arturo e tu, o un'app come iTerm2, cambiate tutti e due `settings.json`,
l'aggiornamento unisce le due versioni come impostazioni e non più riga per riga. Un hook in più di
qua e un permesso in più di là stanno insieme, e l'aggiornamento non si ferma. Se tutti e due avete
cambiato la stessa impostazione in modo diverso, resta il conflitto di prima e `/aggiorna` lo risolve
con te. Quando una guardia ti chiede conferma, la telemetria registra anche quale regola ha chiesto.

**Il principio dietro**: il 21/10 tutti e due gli aggiornamenti si sono fermati su `settings.json`, per
modifiche che non si toccavano.

**Da sapere**: della regola esce solo il nome (per esempio `rm-cartella`), mai il comando o il percorso.

---

## 2026-10-22 — Gli hook che avevi tornano, e tre segnalazioni chiuse

**Cosa cambia**: se prima di Arturo un'altra app aveva aggiunto i suoi hook a Claude Code (ClaudeBar,
una barra di stato, un notificatore), `/setup` li ritrova nella cartella messa da parte
all'installazione e, col tuo sì, li rimette. Lo fa `python3 ~/.claude/bin/arturo personale
hook-precedenti`, che puoi lanciare anche adesso. In modalità auto, dopo il tuo sì a una modifica del
CLAUDE.md, Claude può sbloccarla da solo: prima dovevi lanciare tu il comando con `!`. L'avviso DERIVA
non conta più un file che ha cambiato solo i permessi, e `/setup` non li cambia più. `/inizio` e
`/fine` funzionano anche quando la sessione lavora in una copia separata del progetto (un worktree).

**Il principio dietro**: Arturo si aggiunge a quello che c'è. Non deve togliere niente in silenzio.

**Da sapere**: lo sblocco automatico vale solo per il CLAUDE.md e solo dopo il tuo sì a quella
modifica. Per le impostazioni e gli hook di Claude Code il comando resta tuo. Se l'avviso DERIVA
ti segnalava guardie modificate senza differenze nel contenuto, dalla prossima sessione sparisce.

---

## 2026-10-21 — Meno conferme inutili, /dafare ricorda la barra, gli aggiornamenti dicono cosa li blocca

**Cosa cambia**: le guardie non chiedono più conferma per cancellare una cartella appena creata con
`mktemp`, né per uno script che legge un JSON dopo una richiesta verso il tuo computer o che importa
`urllib.request`. Chiedono invece quando uno script python manda un file con `curl` scritto come lista
di argomenti (`subprocess.run(['curl', '-d', '@file', ...])`), che prima passava senza conferma. `/dafare
nascondi` resta valido anche dopo `/clear` e `/resume`. Se un aggiornamento si ferma per un
conflitto, Arturo annota quale file lo blocca, così il problema si corregge più in fretta.

**Il principio dietro**: una conferma che non protegge niente insegna a dire sì senza leggere.

**Da sapere**: della telemetria escono solo i percorsi dei file di Arturo in conflitto, mai il
loro contenuto. È la stessa forma che usa già la deriva.

---

## 2026-10-20 — Arturo lavora come chi lo mantiene: /inizio, /fine e lo stile Conciso

**Cosa cambia**: `/inizio` ti mostra il lavoro per filone, con chi deve agire ("Faccio io",
"Preparo io, poi tu", "Decidi tu"), e rispondi a parole invece che da un menu. Con `-- compito`
Claude ti mostra prima come ha capito la richiesta. Se un'altra sessione lavora sullo stesso
progetto, `/inizio` se ne accorge e lavora in una copia separata. `/fine` non corregge più niente
all'ultimo momento: un test rosso o un pezzo mancante diventa un todo, e il lavoro fatto in una
copia separata torna nel progetto. Lo stile di partenza è Conciso: risposte brevi, prima l'esito.
Lo stile Guida e l'agente doc-reviewer escono.

**Il principio dietro**: chi mantiene Arturo usa ogni giorno questi comandi. Se i tuoi fossero
diversi, i loro difetti resterebbero invisibili a chi può correggerli.

**Da sapere**: se avevi scelto lo stile Guida, dalla prossima sessione vale quello standard di
Claude Code. Per tornare a uno stile breve scrivi `/output-style` e scegli Conciso.

---

## 2026-10-20 — La memoria è la stessa di chi mantiene Arturo

**Cosa cambia**: la memoria facoltativa di Arturo ora è Melchior, la memoria che chi mantiene
Arturo usa ogni giorno: lo stesso codice, copiato identico. Le tue note restano dove sono e come
sono: quelle che Claude Code scrive da solo, le cartelle che hai aggiunto, e una cartella nuova,
`~/.claude/data/memory/`, per le note che curi tu (fuori da git, come i todo). Il richiamo trova
anche due note con lo stesso nome in due progetti, e non conta due volte una nota raggiunta da due
posti. All'avvio, se c'è, Claude riceve la scheda del progetto in cui lavori. Il controllo sulle
note che Claude scrive guarda anche gli URL che portano dati fuori, e fida gli host che hai messo
in `hooks/hosts-interni.local`. La memoria resta spenta finché non la accendi.

**Il principio dietro**: chi mantiene Arturo deve usare quello che usi tu. Con due memorie diverse,
i difetti della tua restano invisibili a chi la mantiene. Le sue note invece non arrivano a te:
nel repository c'è solo il codice.

**Da sapere**: niente da fare. `arturo memoria stato` dice dove cerca e quante note trova, e
`arturo memoria accendi` la accende. Se ci sono parole che il richiamo deve ignorare, scrivile una
per riga in `~/.claude/arturo/melchior-stopword.local` (il file di prima, nella cartella `hooks/`,
vale ancora se c'è).

---

## 2026-10-20 — Meno domande inutili, meno uscite nascoste, e l'installazione non ti fa perdere niente

**Cosa cambia**: Claude ti chiede conferma meno spesso dove non serve. Copiare una cartella con
`--exclude .env` o cancellare una cartella temporanea appena creata non chiedono più niente.
Chiedono invece alcuni modi nascosti di mandare dati fuori, che prima passavano: un comando dentro
lo user-agent o il referer di `curl`, un `curl` dentro un `echo`, `requests` in Python. Lo stesso per alcune
forme di `git clean` e di cancellazione di cartelle da Python che prima sfuggivano. Chi installa
Arturo su un Claude Code già usato non perde più login, sessioni passate, cronologia e plugin: dopo
il download tornano al loro posto. `/diagnosi` controlla anche l'installazione di Claude Code e i
test dei mod, e la guida spiega `claude --safe-mode`. Nel Terminale di macOS l'avvio non chiede più
il permesso di Automazione per il titolo della finestra.

**Il principio dietro**: una domanda inutile insegna a rispondere sì senza leggere. Le guardie
devono fermarsi dove c'è un rischio vero e tacere altrove. E un'installazione non deve costarti il
lavoro che avevi già.

**Da sapere**: niente da fare. Se un aggiornamento non si installa da solo, adesso chi mantiene
Arturo vede il motivo (un'altra sessione aperta, la firma, la versione) e può correggerlo.
Con Chrome aperto e l'estensione Claude in Chrome attiva, l'aggiornamento automatico non partiva
mai: Arturo scambiava il ponte con Chrome per una sessione aperta. Ora lo riconosce. E se un'altra
sessione aperta rimanda davvero l'aggiornamento, l'avvio dopo te lo dice, con il modo di
installarlo subito.

---

## 2026-10-19 — Se manca node, la barra in basso te lo dice

**Cosa cambia**: la barra in basso mostra il modello, quanto contesto hai usato e la quota del tuo
abbonamento. È uno script che gira con node. Claude Code oggi si installa anche senza node, e su un
computer appena preparato la barra restava vuota senza dire perché. Ora, se node manca, la barra
scrive "Arturo: manca node" e l'avvio della sessione lo dice a Claude, che ti aiuta a installarlo.
Lo stesso vale per l'avviso che ti dice quando il contesto sta per finire.

**Il principio dietro**: uno strumento che si spegne in silenzio sembra funzionare. Se qualcosa
non può partire, Arturo lo dice nel punto dove lo stai cercando.

**Da sapere**: node si scarica da nodejs.org (l'installer per Mac è un file .pkg). Dopo
l'installazione chiudi e riapri Claude Code. Se la barra resta vuota anche con node, dillo con
`/segnala`.

---

## 2026-10-19 — Claude Code torna con tutte le sue funzioni, e le guardie vedono anche Monitor

**Cosa cambia**: Arturo non spegne più la telemetria di Claude Code. Quando era spenta, Claude Code
smetteva anche di scaricare le impostazioni delle sue funzioni, e ne perdevi alcune senza saperlo.
Tra queste c'è il segno sui testi incollati, che aiuta Claude a non scambiare per tue le istruzioni
scritte da altri. Le altre sono l'esclusione dei collegamenti rotti che bloccavano ogni richiesta,
la compattazione della conversazione mentre sei via e `/skill-doctor`, che dice quali skill non usi.
Con le funzioni accese arriva anche Monitor, lo strumento con cui Claude segue un comando in
background: le guardie ora controllano anche i suoi comandi. In più una guardia che non riesce a
partire ferma l'azione invece di lasciarla passare.

**Il principio dietro**: Arturo non deve togliere a chi lo usa le difese che Claude Code ha già.
Spegnere la telemetria di Claude Code era una scelta presa all'inizio e mai spiegata, e costava più
di quanto proteggeva. Secondo Anthropic quegli eventi non contengono codice, percorsi dei file o
comandi. Una guardia che si rompe in silenzio è peggio di una guardia che ti ferma per sbaglio.

**Da sapere**: se vuoi la telemetria di Claude Code spenta lo stesso, "Cosa non è neutro" nel
README spiega come e cosa perdi. Su Windows lo strumento PowerShell resta spento, perché le guardie
di Arturo controllano solo Git Bash. Con Claude Code più vecchio della 2.1.300 `/setup` ti chiede di
aggiornarlo.

---

## 2026-10-19 — Conferma per le ricerche che eseguono programmi, e Sonnet di riserva

**Cosa cambia**: tre comandi di ricerca e lettura (`rg`, `sed -n` e `find`) non sono più approvati
in blocco. Quando cercano o leggono, passano senza domanda come prima. Quando eseguono un programma
o riscrivono un file, Claude ti chiede conferma. Due esempi: `rg --pre`, che passa ogni file a un
programma, e `sed -n -i`, che modifica il file sul posto. Prima passavano senza domanda. In più, se
il modello principale è sovraccarico, Claude continua con Sonnet invece di fermarsi con un errore.

**Il principio dietro**: una regola che approva un comando intero approva anche le sue forme
pericolose. Claude Code riconosce già da solo le forme che leggono e basta, quindi la regola larga
aggiungeva solo il rischio. Un errore di sovraccarico, per chi inizia, sembra un guasto: con un
modello di riserva il lavoro va avanti.

**Da sapere**: niente da fare.

---

## 2026-10-19 — La scheda del terminale anche sul Mac, e niente falsi rossi da igiene e iTerm2

**Cosa cambia**: sul Mac la scheda del terminale ora cambia davvero titolo e colore: prima restava
ferma. Nel Terminale di Apple, che non colora le schede, il titolo comincia con "● TOCCA A TE" quando
Claude aspetta te, e la scheda in secondo piano mostra la campanella. Il controllo di igiene su
GitHub gira solo sul repository pubblico di Arturo. Se salvi la tua `~/.claude` in un repository
privato, non ricevi più l'email "Run failed: igiene" a ogni `/fine`. E se un programma aggiunge a
`settings.json` hook suoi senza `matcher` (lo fa iTerm2 con `cc-status`), l'avvio non dice più
"una guardia potrebbe non proteggere".

**Il principio dietro**: con più sessioni aperte devi vedere da fuori quale ti aspetta, senza
entrare in ogni scheda. E un avviso falso insegna a ignorare quelli veri. Il controllo di igiene cerca
i nomi dell'autore di Arturo, e nei tuoi appunti non ha niente da cercare. Un hook senza `matcher` è
lecito per Claude Code, e le guardie di Arturo restavano al loro posto.

**Da sapere**: niente da fare. Le correzioni su igiene e iTerm2 vengono dalle vostre segnalazioni con `/segnala`.

---

## 2026-10-17 — Solo rilasci firmati, anche con /aggiorna, e guardie che vedono di più

**Cosa cambia**: `/aggiorna` installa solo l'ultimo rilascio firmato da chi mantiene Arturo, come
l'aggiornamento automatico, e mai le modifiche pubblicate dopo. Se l'ultimo rilascio non ha una firma
valida, l'avvio, la barra in basso, `/inizio` e `/novita` dicono "possibile compromissione: non
aggiornare, segnala a chi mantiene Arturo", e `/aggiorna` non installa niente, neanche col tuo sì. In
più Claude ti chiede conferma prima di: leggere un file `.env` (dove stanno le chiavi dei servizi),
cancellare una cartella con `shutil.rmtree` o i file non salvati in git con `git clean -f`, allineare
una cartella con `rsync --delete`, mandare dati fuori con un `curl` che costruisce l'indirizzo con un
comando, una pipe verso `nc` o il codice di `node` e `python` che chiama la rete.

**Il principio dietro**: un aggiornamento è codice di altri che gira sul tuo computer. Prima la firma
proteggeva solo l'aggiornamento automatico: proprio quando un rilascio non era firmato, l'avviso ti
mandava a `/aggiorna`, che lo installava lo stesso. Una firma che manca è il segno che qualcosa non
va, e la risposta giusta è fermarsi e dirlo. Le guardie nuove seguono la regola di sempre: chiedono
dove un errore non si annulla, e restano zitte sul lavoro normale. Un `curl` qualsiasi, un `rsync`
senza `--delete`, `git clean -n` e la cartella `build/` passano senza domande.

**Da sapere**: niente da fare. Se vedi "possibile compromissione", non cercare un'altra strada per
aggiornare: segnalalo con `/segnala`, o in privato come dice `SECURITY.md`. Per controllare la firma
servono git 2.34 e OpenSSH 8.2, o più recenti: con versioni più vecchie Arturo non si aggiorna e lo
dice, senza parlare di compromissione.

Corretto anche un guasto segnalato da chi usa Arturo: se avevi aggiunto righe a
`hooks/session-start.sh` o `session-end.sh`, `/aggiorna` diceva di averle spostate in
`~/.claude/personale/`, ma il file non arrivava e le righe si perdevano. Ora arrivano, commentate come
sempre. Se dopo un aggiornamento ti manca qualcosa all'avvio, chiedi a Claude di ritrovarlo nella
versione di prima: `/aggiorna indietro` sa qual è.

<!-- Nota dell'autore: la scrive Federico prima del rilascio su main. -->

---

## 2026-10-16 — Arturo si aggiorna da solo, come Claude Code

**Cosa cambia**: non serve più `/aggiorna`. Quando esce una versione nuova, la barra in basso di
Claude Code te lo dice ("↑ Arturo … · si installa alla chiusura"). Quando chiudi la sessione, Arturo
la installa da solo, con la stessa procedura di `/aggiorna`: le tue aggiunte restano tue, e se
qualcosa non torna non cambia niente. Se hai più sessioni aperte, la installa l'ultima che chiudi.
Alla sessione dopo Claude ti dice a che versione sei arrivato, e `/novita` ti racconta cosa cambia.

**Il principio dietro**: un aggiornamento è codice di altri che gira sul tuo computer. Per questo
si installano da soli solo i rilasci firmati con la chiave di chi mantiene Arturo, e la firma si
controlla con la chiave che hai già: un repository manomesso non basta. Se la firma manca, o la
storia pubblicata è stata riscritta, Arturo non installa niente e te lo dice.

**Da sapere**: preferisci leggere ogni aggiornamento prima? Scrivi a Claude "tieni gli
aggiornamenti a mano", oppure lancia `python3 ~/.claude/bin/arturo aggiornamenti manuali`: resta
l'avviso, e aggiorni con `/aggiorna` come prima. Questa è l'ultima volta che serve `/aggiorna` per
ricevere una versione: da qui in poi arrivano da sole. La telemetria conta a parte gli
aggiornamenti installati da soli (l'esito `automatico` dell'evento `aggiorna`): per questo
all'avvio Claude ti ripete una volta cosa esce.

---

## 2026-10-16 — L'avvio e la chiusura personali non bloccano più gli aggiornamenti

**Cosa cambia**: se hai aggiunto righe all'avvio o alla chiusura della sessione
(`hooks/session-start.sh`, `hooks/session-end.sh`), ogni aggiornamento di Arturo che toccava quei
file andava in conflitto e si fermava. Adesso `/aggiorna` sposta le tue righe in un file tuo,
`~/.claude/personale/session-start.sh` (o `session-end.sh`), che l'hook di Arturo esegue alla fine e
che nessun aggiornamento tocca. Le righe arrivano commentate: Claude le rilegge con te e toglie il
`#` a quelle che devono girare. Se invece hai modificato una delle guardie di sicurezza, l'avvio
adesso te lo dice a parte. Claude ti mostra cosa cambia e, se vuoi, la rimette com'è in Arturo con
`arturo personale ripristina`. Al server di Arturo il riepilogo del lunedì dice anche quante
installazioni nuove non hanno mai lanciato `/setup`.

**Il principio dietro**: le tue aggiunte restano tue senza fermare gli aggiornamenti. Una guardia
allentata è una tua scelta, ma la fai sapendolo. Sono le prime correzioni nate dal ciclo del
lunedì, che legge la telemetria e propone a chi mantiene Arturo cosa sistemare.

**Da sapere**: niente da fare. Se avevi modificato l'avvio, al prossimo `/aggiorna` Claude ti
propone di rileggere le righe spostate.

---

## 2026-10-16 — Le tue skill restano tue, e /setup ti riconosce

**Cosa cambia**: quando `/fine` salva la config verso il tuo repository, le skill nuove che hai
creato con `/creaskill` partono solo se il repository è privato. Se non risulta privato, restano
su questo computer e Claude ti chiede se pubblicarle: una skill tua può contenere dati tuoi.
`/diagnosi` ti dice anche quando un tuo file in `personale/` appartiene a un comando che Arturo
non ha più, come `/strato`: nessuno lo legge, e puoi tenerlo da parte o cancellarlo. Se avevi
finito `/setup` prima di oggi e lo rilanci, Arturo ti riconosce e ti propone la verifica invece
della prima configurazione. Su Windows la telemetria registra anche le conferme dei comandi con
caratteri speciali, e un `rm -rf` nella cartella temporanea di Windows non chiede più conferma,
come `/tmp` sul Mac.

**Il principio dietro**: niente di tuo esce senza un tuo sì, e niente ti fa rifare un lavoro già
fatto.

**Da sapere**: niente da fare.

---

## 2026-10-16 — Su Windows le guardie leggono tutto il comando

**Cosa cambia**: su Windows alcune guardie di Arturo leggevano male i comandi con caratteri
speciali, e in quei casi lasciavano passare senza chiedere. Un `rm -rf` su una cartella con una
virgoletta tipografica (`”`) nel comando passava senza conferma. Un invio di email con una
freccia ("→") partiva senza conferma. Adesso ogni guardia legge il comando intero, con gli
accenti e i simboli, e ti chiede conferma come sul Mac. Su Windows è corretto anche `/fine`:
un file già salvato in un repository, in una sottocartella, non risulta più da scartare. Lo
scratchpad di Claude adesso conta come cartella temporanea. La memoria trova anche le note
con parole accentate.

**Il principio dietro**: una guardia che si confonde deve chiedere, non tacere. E una correzione
vale solo se un controllo la prova anche sul sistema dove il guasto è nato.

**Da sapere**: niente da fare. Sul Mac non cambia niente. Se provi Arturo in una cartella
temporanea, da lì la telemetria non parte più verso il server di Arturo: parte solo verso un
server che indichi tu con `ARTURO_TELEMETRIA_URL`.

---

## 2026-10-16 — La scheda del terminale dice il progetto e lo stato

**Cosa cambia**: il titolo della scheda in cui gira Claude Code ora dice su quale progetto lavora.
In Windows Terminal e in iTerm2 il colore della scheda dice lo stato: verde quando Claude aspetta
te, giallo mentre lavora, rosso quando il turno si è fermato per un errore, come un'API giù o un
limite raggiunto. Negli altri terminali lo stato è scritto nel titolo, per esempio "romanzo · al
lavoro". Il progetto è quello scelto con `/inizio`, altrimenti il repository o la cartella
in cui hai aperto Claude Code. Il titolo automatico di Claude Code, quello col riassunto della
conversazione, non c'è più: al suo posto c'è il progetto.

**Il principio dietro**: con tante schede aperte, guardare deve bastare a sapere dove serve una
tua risposta.

**A chi serve**: a chi tiene aperte più sessioni insieme.

---

## 2026-10-16 — Nove comandi, una diagnosi del progetto, e le tue skill con /creaskill

**Cosa cambia**: Arturo ti racconta e ti propone nove comandi: `/inizio`, `/fine`, `/aggiorna`,
`/novita`, `/segnala`, `/setup`, `/guidami`, `/diagnosi` e il nuovo `/creaskill`. Tutto il resto
lo usa Claude da solo, dentro questi: lo sparring, la scrittura semplificata, il brief, i todo,
l'audit. `/setup` adesso fa anche la verifica di una configurazione già fatta: scrivi
`/setup verifica`. `/diagnosi` non guarda più solo il codice ma il progetto intero: controlla
che Arturo regga, lo stato di git, handoff e todo, i file citati negli handoff che non esistono
più, e i materiali sparsi in Download o fuori dal repo, con un posto proposto per ognuno.
`/creaskill` ti fa quattro domande e trasforma un lavoro che fai spesso in una skill tua.

Escono cinque comandi: `/strato` (lo strato delle organizzazioni torna più avanti, rifatto),
il percorso a tappe con `/percorso` e `arturo percorso`, `/progetto`, `/discovery` e
`/write-plan`. Un progetto nuovo lo crei con `/inizio <nome>`: se non esiste, Claude ti chiede
se crearlo.

**Il principio dietro**: pochi comandi che si raccontano bene valgono più di tanti che si
dimenticano. Un comando che nessuno lancia è un comando che nessuno mantiene.

**Da sapere**: se hai aggiornato con `/aggiorna`, i file tolti spariscono da soli. Se avevi
modificato uno dei comandi tolti, `/aggiorna` te lo chiede. Se copi le cartelle a mano, cancella
tu `commands/strato.md`, `commands/progetto.md`, `commands/discovery.md`,
`commands/write-plan.md`, la cartella `skills/percorso/`, `bin/percorso.py`, `docs/esercizi.md`,
`docs/referente.md` e la cartella `templates/`. Il file `session-env/percorso.json` non serve
più e si può cancellare. Se nei tuoi todo c'è il progetto `_percorso`, sono gli esercizi del
percorso: chiedi a Claude di scartarli. Se avevi installato lo strato di un'organizzazione,
resta installato ma non si aggiorna più da solo: `claude plugin list` lo mostra, e
`claude plugin uninstall` lo toglie.

---

## 2026-10-16 — In vista solo i comandi di ogni giorno, Impeccable dal setup, esce blast-radius

**Cosa cambia**: Claude ti propone di sua iniziativa solo i comandi che servono ogni giorno o quando serve:
`/inizio`, `/fine`, `/aggiorna`, `/novita`, `/segnala`, `/setup`. Gli altri (`/guidami`, `/sparring`,
`/progetto`, `/discovery`, `/write-plan`, `/diagnosi`, `/strato`, `/percorso`, `/italiano-semplificato`)
restano tutti: li lanci tu scrivendo il nome. Il README li divide in "Ogni giorno", "Quando serve" e
"Gli altri comandi". In più `/setup` ti propone Impeccable (fase 8c), la skill di design delle
interfacce di Paul Bakaus: la installa dall'autore, con le sue versioni nuove. Esce il mod
`blast-radius`: fermava ogni `rm -rf` e aspettava una risposta, e quando la risposta non arrivava
bloccava anche il lavoro utile scritto nello stesso comando.

**Il principio dietro**: chi comincia ha bisogno di due comandi, non di quindici. Un elenco lungo
fa sembrare difficile anche quello che è semplice. E una guardia che ferma il lavoro più spesso di
quanto lo protegga va tolta.

**Da sapere**: niente da fare. Prima di cancellare una cartella Claude ti chiede ancora conferma
(`block-dangerous`), e il push forzato resta vietato. "A che punto sono?" non apre più da solo il percorso: scrivi `/percorso`.
Se fai siti o pagine e vuoi Impeccable senza rifare tutto il setup: `/setup` e salta alla fase 8c,
oppure leggi `docs/impeccable.md`.

---

## 2026-10-15 — Gmail, Calendar e Drive senza Google Cloud, e guardie con gli accenti

**Cosa cambia**: per collegare la posta, il calendario e i documenti non serve più creare un
progetto su Google Cloud. `/inizio gws` ti propone prima i connettori di claude.ai: li attivi dal
browser, riapri Claude Code e ci sono. La strada vecchia resta per chi usa più account Google. In
più i messaggi delle guardie scrivono "c'è" e "già" con gli accenti veri, non con l'apostrofo.

**Il principio dietro**: il primo collegamento deve stare nei cinque minuti. Se costa un'ora di
pagine in inglese, chi comincia si ferma lì.

**A chi serve**: a chi non ha ancora collegato Google. Scrivi `/inizio gws` dopo il prossimo
`/aggiorna`.

---

## 2026-10-15 — Guardie che non perdono il filo, e il brief su ogni richiesta

**Cosa cambia**: una review di Arturo ha trovato comandi che la shell esegue e che le guardie non
vedevano: un `<<` scritto dentro virgolette, un delimitatore come `'E'OF`, un testo mandato a
`/bin/bash` o scritto in un file e poi eseguito. Ora una guardia toglie il testo di un heredoc solo
quando i confini sono certi e il testo va a un lettore come `cat`: nel dubbio lo controlla. In
modalità auto il controllo di sicurezza di Claude Code tiene anche le sue regole di serie, `gh` è
libero solo in lettura (un `gh gist create --public` passa dal giudizio) e una lettura di
`~/.claude/data/credentials/` chiede conferma. Il brief torna su ogni richiesta di lavoro, anche
breve: per una richiesta piccola bastano tre righe.

**Il principio dietro**: il testo che una guardia toglie è testo che non controlla. Meglio una
domanda in più che un comando che passa senza essere visto.

**A chi serve**: a tutti, senza fare niente: arriva col prossimo `/aggiorna`.

---

## 2026-10-15 — Le tue modifiche ai comandi si mettono da parte da sole

**Cosa cambia**: se hai modificato un comando di Arturo (per esempio hai aggiunto a `/inizio` la
tabella dei tuoi progetti) e l'aggiornamento cambia lo stesso comando, `/aggiorna` sposta da solo le
tue righe in un file tuo, `~/.claude/personale/inizio.md`. Il comando torna quello di Arturo e non
va più in conflitto. Quando lanci `/inizio`, Claude legge anche le tue righe, quindi il comando fa
tutto quello che faceva prima. Non devi fare niente: Claude te lo dice in una frase. Lo spostamento
avviene nella copia di prova: se l'aggiornamento non va in porto, la tua config non cambia. Se hai un
tuo repository della config, deve essere privato: solo così `personale/` viaggia fra le tue macchine.
Se non lo è, le tue modifiche restano dove sono, come prima.

**Il principio dietro**: la tua config e quella di Arturo convivono senza che tu debba pensarci.
Le tue modifiche restano tue, gli aggiornamenti cambiano solo i file di Arturo.

**A chi serve**: a chi ha già cambiato un comando di Arturo. Gli altri non vedono differenze.

---

## 2026-10-15 — Un solo modo di leggere gli heredoc per tutte le guardie

**Cosa cambia**: quattro guardie leggevano gli heredoc ognuna a modo suo, e sbagliavano in punti
diversi. Una here-string (`<<<"x"`) faceva sparire il resto del comando: una lettura di
`~/.ssh` scritta dopo passava senza conferma. Il testo mandato a bash con `cat <<'EOF' | bash`
sfuggiva a due guardie su quattro. Ora le quattro usano lo stesso modulo, `hooks/heredoc.py`.

**Il principio dietro**: il testo che una guardia toglie è testo che non controlla. Quattro copie
della stessa regola divergono, e il buco sta sempre nella copia che nessuno ha guardato.

**A chi serve**: a tutti, senza fare niente: arriva col prossimo `/aggiorna`.

---

## 2026-10-15 — Guardie che leggono il comando come lo esegue la shell

**Cosa cambia**: un invio di email o messaggi da terminale ora chiede conferma invece di essere
bloccato: vedi il comando vero e decidi tu. Le guardie leggono il comando come lo esegue la shell:
il testo di un heredoc scritto su file, un messaggio di commit e il pattern di `grep` non fanno più
scattare allarmi, mentre un `rm` col percorso completo o dentro `sh -c` si vede. Un git hook o un
servizio che parte all'accesso (`~/Library/LaunchAgents` su Mac, `~/.config/systemd/user` e
`~/.config/autostart` su Linux) si scrive solo con la tua conferma. Le reti locali contano tutte
come interne (anche `172.16.x`-`172.31.x` e le IPv6 locali); un servizio esterno che usi con la tua
chiave lo scrivi in `hooks/api-fidate.local`. Salvare un handoff o una memoria non chiede più
conferma; settings, hook e file di sblocco la chiedono sempre. La statusline mostra il ramo git, un
`*` se ci sono modifiche e la quota dell'abbonamento. Dopo ogni modifica a un file TypeScript o Vue
Claude vede subito gli errori di tipo. Creare una bozza via un collegamento non chiede conferma,
inviarla sì.

**Il principio dietro**: un blocco che sbaglia insegna a Claude ad aggirare la guardia, una
conferma mostra a te il comando vero. Queste correzioni girano da settimane nella config
dell'autore.

**Da sapere**: all'avvio Arturo prova le sue guardie in background, al massimo ogni 12 ore, senza
rallentare la sessione. Se una guardia non funziona su questo computer, la sessione dopo una riga
`GUARDIE` te lo dice. Li spegni con `ARTURO_BANCHI_AVVIO=0`. Se il tuo `CLAUDE.md` supera le 200
righe, Claude ti avvisa quando lo modifica (il limite si cambia con `ARTURO_CLAUDE_MD_RIGHE`).

## 2026-10-15 — Gate che non mentono, lavori lunghi, lettura del web senza browser

**Cosa cambia**: il gate di `/fine` è uno script (`bin/validation-gate-lang.sh`). Riconosce se il
progetto è Node, Python o testo, e lancia i controlli giusti. Prima il gate leggeva l'esito dei test
in un modo che, nella shell di Claude Code, poteva restare vuoto e sembrare un verde. Un comando lungo
ha una strada sua, `bin/bgjob.sh`: gira staccato dalla sessione e scrive l'esito su un file.
`/system-audit` segnala anche i comandi citati nei documenti che non esistono più, e i plugin
installati ma spenti. In `/setup` c'è una fase facoltativa per `scrape`, che legge una pagina web e
tiene solo il testo utile.

**Il principio dietro**: un controllo vale solo se sa dire "rosso". Ogni gate nuovo ha un caso
avvelenato, una versione rotta apposta che deve bocciare. Il "non so" è un esito onesto: il testo e
gli strumenti mancanti danno "inconclusivo", mai verde.

**Da sapere**: `scrape` occupa circa 300 MB e si installa solo se dici sì in `/setup`. Non finge di
essere un browser: se un sito blocca i programmi, te lo dice e ti consiglia di aprire la pagina nel
browser. La pulizia mensile (`bin/monthly-cleanup.sh`) è facoltativa: prova prima con `--prova`.

## 2026-10-15 — /inizio e /fine: il contesto in una chiamata, un handoff che regge

**Cosa cambia**: `/inizio` raccoglie il contesto del progetto in una chiamata sola
(`arturo contesto`): cosa è cambiato in git, la ripartenza degli ultimi handoff, i todo aperti
divisi fra te e Claude, le scadenze dei prossimi giorni e il todo da cui ripartire. Con
`/inizio --tutti` aggiorna anche tutti i progetti della tua cartella dei progetti. `/fine` parte
dall'inventario dei file che la sessione ha scritto, anche fuori dal progetto (Download, Scrivania,
cartelle temporanee), e propone dove deve finire ognuno. Prima di chiudere controlla l'handoff: la
tabella dei pendenti c'è sempre, ogni riga è un todo vero dell'archivio, e chi agisce è tu, decidi
o io. Tiene gli ultimi 5 handoff per progetto, ma prima ti mostra cosa conteneva quello che esce, e
rigenera l'indice dei progetti.

**Il principio dietro**: una sessione nuova vale quanto quello che trova. Un handoff che dice "cosa
resta" senza dire cosa, o un file lasciato in una cartella che sparisce al riavvio, è lavoro perso.
Meglio un controllo che ferma la chiusura che una ripartenza al buio.

**Da sapere**: gli handoff restano solo sul tuo computer, come prima, e viaggiano fra le tue
macchine solo se la config ha un remote privato. I file che l'inventario trova fuori da un progetto
non si spostano da soli: Claude ti chiede dove li tieni. Da terminale il contesto lo vedi con
`python3 ~/.claude/bin/arturo contesto <progetto>`.

## 2026-10-15 — /apri, avvisi sotto il prompt, esempi per lo strato

**Cosa cambia**: scrivi `/apri` e si apre l'ultimo link o file che Claude ha citato, con il
programma predefinito del tuo computer. Sotto il prompt, oltre alla cache fredda, compaiono due
avvisi nuovi: i banchi delle guardie sono rossi, oppure un account Google della CLI `gws` va
ricollegato. Se usi `gws`, un errore di credenziali ora si dichiara al primo colpo, con il comando
per rifare il login. La skill dell'italiano semplificato ha un catalogo dei tic della scrittura
generata. Chi cura lo strato di un'organizzazione trova in `esempi/` tre modelli da adattare: le
email che imparano dalle correzioni, il recap delle riunioni dalla trascrizione intera, l'anteprima
prima dell'invio. Per il design delle interfacce, `docs/impeccable.md` spiega come installare
Impeccable dall'autore.

**Il principio dietro**: un avviso compare solo quando c'è qualcosa da fare. Una cosa che esiste già
fatta bene altrove si installa da lì, non si copia.

**Da sapere**: gli esempi dello strato non sono attivi finché il referente non li copia nello
strato. L'avviso dei banchi compare solo se un banco è rosso: i banchi partono da soli
all'avvio, al massimo ogni 12 ore, e il rimedio è lo stesso della riga `GUARDIE`. L'avviso di `gws`
tace se non usi `gws`. Per spegnere un mod: `/plugin`, poi il mod, poi disattiva.

## 2026-10-15 — Una memoria che puoi accendere

**Cosa cambia**: Claude Code salva da solo alcune note sulle sessioni passate: cosa preferisci,
cosa hai deciso, dove stanno le cose. Ora Arturo può usarle in ogni progetto. Se accendi la
memoria, a ogni messaggio Arturo cerca le note che parlano della stessa cosa e dice a Claude dove
sono. Claude le apre solo se servono. Ogni nota e ogni handoff che Claude scrive passa da un
controllo, anche a memoria spenta: se dentro c'è una password o un'istruzione nascosta, Claude riceve un avviso. Con
`arturo memoria cerca "parole"` cerchi a mano, con `arturo memoria controlla` trovi le note senza
descrizione e i link rotti. Puoi aggiungere una tua cartella di note con
`arturo memoria cartella aggiungi <cartella>`.

**Il principio dietro**: una memoria serve se la trovi quando ti serve, e se non porta dentro
niente che non hai scritto tu. Le note restano tue e restano qui: nessun server, nessun archivio
nuovo, niente nella telemetria.

**Da sapere**: la memoria è spenta. Si accende in `/setup` oppure con
`python3 ~/.claude/bin/arturo memoria accendi`, e si spegne con `arturo memoria spegni`. Spegnerla
non cancella nessuna nota. `arturo memoria` da solo ti dice se è accesa e quante note vede.

## 2026-10-15 — La telemetria si allarga, e serve a correggere Arturo ogni settimana

**Cosa cambia**: la telemetria di Arturo manda qualche evento in più, sempre senza contenuti. Partono
la fase di `/setup` a cui arrivi, il nome di una guardia che ti chiede conferma e se poi hai detto sì,
una guardia che si rompe, un `/aggiorna` rifiutato, annullato o scartato, la versione di Claude Code,
e del percorso a tappe i soli numeri: la tappa, quante decisioni e limiti hai tenuto, quante proposte
di delega e quanti no. Mai cosa hai scritto. Alla prima sessione dopo l'aggiornamento Claude ti dice
di nuovo cosa esce, perché la promessa è cambiata. L'elenco intero è nell'Impegno 3 del README.

**Il principio dietro**: chi comincia spesso non sa dire dove si blocca. Ogni lunedì chi mantiene
Arturo legge dove le persone si fermano: una fase di `/setup` abbandonata, una guardia che chiede e
riceve sempre sì (una domanda inutile insegna a rispondere sì senza leggere), un aggiornamento che
nessuno vuole, una tappa dove si resta fermi. Da lì nascono le correzioni, e ognuna lo dirà nella sua
voce di questo file. Sono numeri, non verdetti: il giudizio resta a una persona.

**Da sapere**: la spegni quando vuoi con `python3 ~/.claude/bin/arturo telemetria spegni`, e
`python3 ~/.claude/bin/arturo telemetria mostra` ti fa vedere esattamente cosa parte. L'id che parte
con gli eventi è casuale ma resta lo stesso: per questo non li chiamiamo anonimi.

<!-- Nota dell'autore: la scrive Federico prima del rilascio su main. -->

## 2026-10-15 — Scegli come ti scrive Claude

**Cosa cambia**: Arturo porta due stili di scrittura. **Guida**, lo stile di partenza, scrive frasi
semplici, senza gergo, e dice prima l'esito e poi cosa devi fare tu. **Conciso** è per chi usa Claude
ogni giorno e vuole leggere poco. `/setup` ha una fase nuova per scegliere fra questi due e i tre
di Claude Code (Default, Explanatory, Learning). Lo cambi quando vuoi con `/output-style`.

**Il principio dietro**: lo stile standard di Claude Code è scritto per chi sviluppa software. Chi
usa Claude per scrivere, cercare e ordinare il lavoro merita risposte pensate per lui.

**Da sapere**: dopo questo aggiornamento le risposte arrivano nello stile Guida, dalla sessione
successiva. Lo stile cambia solo la scrittura: permessi e guardie restano gli stessi. Se vuoi uno
stile tuo, crealo in `~/.claude/output-styles/` con un nome nuovo: nessun aggiornamento lo tocca.

## 2026-10-15 — Guardie più strette dove servono, meno allarmi dove non servono

**Cosa cambia**: Claude chiede conferma prima di leggere una password con `bw get`, di aprire un
file `.env`, di rispondere, inoltrare o condividere via un collegamento (Gmail, Calendar, Drive,
GitHub) e di correggere un commit con `--amend`. Non può più eseguire codice arbitrario nel browser
né lanciare un altro Claude senza permessi. Il controllo dei segreti nei commit parte anche con le
forme che prima lo saltavano (`env … git commit`, un commit a capo, `git --no-pager commit`). Un
indirizzo `.ts.net` non conta più come interno: se lavori con la tua tailnet, scrivi i tuoi host in
`hooks/hosts-interni.local`. Due falsi allarmi spariscono: `sed` in lettura seguito da un ciclo
`for w`, e `rsync --delete` in prova (`-n`) o citato in un testo. La statusline torna a mostrare il
task in corso, e il suono parte solo quando Claude aspetta te.

**Il principio dietro**: una guardia vale se ferma il danno vero e tace sul lavoro normale. Queste
correzioni arrivano dalla config dell'autore, dove giravano da settimane.

**Da sapere**: se usavi `bw get` senza conferma, ora Claude te la chiede ogni volta. È voluto: la
password finirebbe nella conversazione. Gli allow larghi (`python3`, `curl`, `docker`, `brew`)
escono: nella modalità auto decide il controllo di sicurezza di Claude Code, che ora riceve
istruzioni chiare su cosa è lavoro normale (script di prova, pulizia dei rami già uniti, commit nei
tuoi repository). I comandi di sola lettura (`ls`, `cat`, `git status`…) restano liberi.

## 2026-10-14 — Arturo convive con la tua config

**Cosa cambia**: le tue aggiunte a un comando di Arturo hanno un posto loro,
`~/.claude/personale/<comando>.md`. Quando lanci il comando Claude le legge, e nessun aggiornamento
le tocca. Se hai già modificato un comando di Arturo, `/aggiorna personale` sposta le tue modifiche
lì e riporta il comando com'era: l'aggiornamento successivo non va più in conflitto. All'avvio una
riga `DERIVA` ti avvisa quando la distanza da Arturo rischia di rompere qualcosa: un comando
modificato, un hook di Arturo tolto o spento. Il promemoria del brief non scatta più sui comandi e
sulle richieste chiare e piccole: solo su un lavoro che tocca più file, ha effetti fuori dal
computer o si può capire in due modi.

**Il principio dietro**: Arturo accompagna la tua config, non la sostituisce, e non deve intralciare
l'uso naturale dell'LLM. Dove le due config si toccano serve un confine chiaro: il tuo da una parte,
quello di Arturo dall'altra.

**Da sapere**: la telemetria ha due eventi nuovi, `deriva` e `config`. Dei file esce solo la
posizione dentro Arturo, che è pubblica: mai i tuoi file né i percorsi del tuo computer. Una config
rotta parte subito, perché spegne le guardie. La spegni come sempre con
`python3 ~/.claude/bin/arturo telemetria spegni`.

## 2026-10-14 — Prima di cancellare vedi cosa sparisce, e zsh si comporta come bash

**Cosa cambia**: un mod nuovo, `blast-radius`. Quando Claude sta per lanciare `rm -rf`, `git reset
--hard`, `git clean` o un push forzato, il comando si ferma e compare un pannello: quanti file
spariscono e quali, quali modifiche non salvate si perdono, quali commit. Premi Procedi o Annulla.
`riscrivi-bash` fa comportare zsh, la shell del Mac, come bash: un glob che non trova file
(`ls *.png` in una cartella senza png) non ferma più il comando con "no matches found". Escono due
mod che nessuno usava: `menu-contesto` e `agent-flow`.

**Il principio dietro**: prima di un gesto che non si annulla, devi vedere cosa fa, non leggere
un comando. E una comodità che nessuno apre è solo codice da mantenere.

**Da sapere**: niente da fare. Se `blast-radius` ti ferma troppo spesso, spegnilo con `/plugin`.


## 2026-10-14 — Una striscia per i conti, e il controllo degli invii guarda cosa gira davvero

**Cosa cambia**: sotto la frase che riassume i tuoi todo, la pagina di `arturo web` ha una
striscia. Ogni pezzo è largo quanto la sua parte: quelli che toccano a te, quelli da decidere,
quelli in mano a Claude, quelli fermi. A colpo d'occhio vedi dove pesa il lavoro. Il controllo
degli invii email ora giudica il comando che gira, non le parole che contiene: cercare "smtplib"
in una cartella o scriverlo in una nota non si ferma più. Si fermano invece forme che prima
passavano: `find -exec sendmail`, `awk` con `system()`, `git send-email`, un testo mandato a `sh`.

**Il principio dietro**: una guardia che blocca la prosa insegna ad aggirarla. Una guardia che
lascia passare un invio travestito non protegge. Si giudica il codice eseguito.

**Da sapere**: niente da fare. Se hai uno script tuo che usa `git send-email`, ora Claude ti chiede
conferma prima di lanciarlo.

## 2026-10-13 — Meno dati in uscita, copie di prova che non si perdono, guardie più precise

**Cosa cambia**: quattro correzioni. La telemetria manda il nome di un comando solo se il comando è
di Arturo: un comando che hai scritto tu in `~/.claude/commands/` ha un nome tuo, e da oggi non parte.
Se un aggiornamento o il sync fra le tue macchine si è fermato su un conflitto, la copia di prova
con il conflitto resta finché non la concludi o dici di scartarla: prima un `/aggiorna` successivo la
toglieva in silenzio, con il lavoro che c'era dentro. All'avvio della sessione Arturo te la ricorda.
`/segnala` torna al canale diretto anche se con la prima versione avevi usato la email o il web.
`/strato` funziona dal secondo passo in poi, e `pubblica` non manda niente se un controllo fallisce.

**Il principio dietro**: una promessa vale per quello che il codice fa, non per quello che il README
dice. La telemetria prometteva "il nome di un comando di Arturo", e mandava il nome di qualunque
comando. Lo stesso vale per le guardie: un invio verso fuori non deve passare solo perché nello
stesso comando compare anche un indirizzo interno.

**Da sapere**: scrivere un `CLAUDE.md` da terminale (`>`, `sed -i`, `cp`) ora chiede conferma, come
già succedeva modificandolo con Claude. Leggerlo o copiarlo altrove no. Il controllo delle emoji
guarda solo il testo che Claude ha appena scritto: le emoji che avevi già messo in un file restano.

## 2026-10-13 — Telemetria minima, e /segnala arriva da sola

**Cosa cambia**: Arturo comincia a mandare a chi lo mantiene pochi dati d'uso anonimi. Sono
sempre gli stessi: l'avvio di una sessione, il nome dei comandi di Arturo che usi, il nome della
guardia che ti ha fermato, l'esito di `/aggiorna` e il tipo delle segnalazioni. Partono con un id
casuale, la versione e il sistema operativo, con il giorno e mai l'ora. È accesa di default.
In più `/segnala` non ti chiede più di mandare una email a mano. Dopo il tuo sì, la segnalazione
arriva direttamente a chi mantiene Arturo. Se la rete non risponde, parte da sola alla sessione dopo.

**Il principio dietro**: questo cambia una promessa. Fino a oggi l'Impegno 3 del README diceva
"Niente telemetria", e la novità di stamattina diceva che `/segnala` non era telemetria. Chi
mantiene Arturo ha deciso di cambiarla, perché senza dati d'uso non vede dove le persone si
bloccano. Le persone per cui Arturo è fatto spesso non lo sanno dire, e di sicuro non aprono una
issue. Il nuovo Impegno 3 dice cosa parte, cosa non parte mai e come spegnerla.

**Da sapere**: non partono mai prompt, file, percorsi, nomi, risposte o il tuo percorso a tappe.
Il server è open source (`server/`) e non salva il tuo indirizzo IP. Vedi cosa parte con
`python3 ~/.claude/bin/arturo telemetria mostra` e la spegni con
`python3 ~/.claude/bin/arturo telemetria spegni` oppure con `DO_NOT_TRACK=1`. Alla prima
sessione dopo l'aggiornamento Claude te lo dice una volta. Per far cancellare i tuoi dati scrivi
a federico@stellakamikaze.org con il tuo id.

## 2026-10-13 — Dire ad Arturo cosa non va, con /segnala

**Cosa cambia**: c'è un comando nuovo, `/segnala`. Lo usi quando qualcosa di Arturo non funziona,
quando hai un'idea o quando vorresti collegare uno strumento che usi nel lavoro. Claude scrive il
testo con te, toglie nomi, clienti e segreti, e te lo fa leggere. Parte solo con il tuo sì: come
issue su GitHub se hai un account, altrimenti come email a chi mantiene Arturo. Arturo poi te lo
propone da solo: subito dopo un intoppo, con il testo già pronto, e a fine sessione con una
domanda breve, al massimo una volta a settimana.

**Il principio dietro**: Arturo migliora con quello che gli dicono le persone che lo usano.
Una cosa che ti ha fatto perdere tempo, raccontata in tre righe, diventa una correzione per tutti.

**Da sapere**: non è telemetria. Niente parte senza che tu abbia visto il testo e detto sì. La
issue su GitHub è pubblica, la email arriva solo a chi mantiene Arturo. Una copia di ogni
segnalazione resta sul tuo computer, in `~/.claude/data/segnalazioni/`. Se non vuoi gli inviti:
`python3 ~/.claude/bin/arturo segnala basta`. `/segnala` resta lì quando ti serve.

## 2026-10-12 — Anche il sync fra le tue macchine passa dalla copia di prova

**Cosa cambia**: se hai un tuo repository, `/inizio` scarica le modifiche delle tue altre macchine
come fa ora `/aggiorna`: le prova in una copia a parte e le porta dentro solo se la config resta
integra. Se due macchine hanno cambiato le stesse righe, i tuoi file restano com'erano e il
conflitto aspetta nella copia di prova. Claude te lo mostra e lo risolvete insieme.

**Il principio dietro**: lo stesso di `/aggiorna`. I file che Claude Code sta usando cambiano solo
quando il risultato è già controllato.

**Da sapere**: il sync fra le tue macchine non finisce nel registro di `/aggiorna indietro`, che
torna indietro solo sugli aggiornamenti di Arturo.

## 2026-10-12 — Aggiornare senza mai rompere i file in uso

**Cosa cambia**: `/aggiorna` non unisce più l'aggiornamento dentro `~/.claude`. Lo prova in una copia
a parte, controlla lì la config, e porta dentro solo un risultato integro. Se le tue modifiche e
quelle di Arturo vanno in conflitto, i tuoi file restano com'erano, senza segni di conflitto:
Claude ti mostra il conflitto nella copia di prova, lo risolvete insieme lì e poi lo porta dentro.
In più la procedura che applica l'aggiornamento arriva con l'aggiornamento stesso: una correzione
alla procedura vale già dal primo giro. Prima, un conflitto poteva lasciare i segni dentro
`settings.json` e negli hook, e Claude Code spegneva le guardie senza dirlo.

**Il principio dietro**: i file che Claude Code sta usando cambiano solo quando il risultato è già
controllato.

**Da sapere**: questo aggiornamento lo applica ancora la procedura che hai installato. La copia di
prova vale dal giro successivo. Se `/aggiorna` ti dice che la config è già rotta, c'è un merge o un
pull rimasto a metà da prima: sistemalo con Claude prima di aggiornare.

## 2026-10-09 — Aggiornare con modifiche non salvate: si ferma e te lo dice

**Cosa cambia**: se hai cambiato un file della config senza salvarlo con un commit (lo fa anche
`/setup` in `settings.json`), `/aggiorna` non applica niente e `/inizio` non scarica dal tuo
repository. Ti dicono quali file sono e cosa fare: li salva `/fine`, poi riprovi. Prima
l'aggiornamento poteva lasciare `settings.json` con i segni di un conflitto e le guardie spente,
dicendo che era tutto a posto. Ora il messaggio "ho riportato la copia a prima" compare solo se è
vero. In più `/aggiorna` mostra le guardie e prende gli aggiornamenti da `upstream` anche quando
hai un tuo repository.

**Il principio dietro**: un comando che fallisce lo dice, e non dice mai "fatto" senza controllare.

## 2026-10-09 — Cinque mod nuovi: segreti, Bash, menu, cache, agenti

**Cosa cambia**: in `skills/` arrivano cinque mod che Claude Code carica da solo.
- `redazione-segreti`: se nell'output di un tool c'è una chiave, un token o la password di un database,
  Claude vede solo la sua forma (tipo, lunghezza, prime cifre dell'hash). Il valore resta sul tuo computer.
- `riscrivi-bash`: due comandi che sul Mac fallivano sempre ora vengono corretti prima di partire.
- `menu-contesto`: quando Claude ti propone un menu, il testo che lo precede si legge in un pannello.
- `cache-fredda`: sotto il prompt compare un avviso quando la cache è scaduta e il prossimo messaggio
  costerebbe come rileggere tutta la conversazione. È il momento giusto per chiedersi se serve una
  sessione nuova.
- `agent-flow` (`/agent-flow`): un pannello con l'albero degli agenti al lavoro, per capire come
  Claude divide un compito, cosa passa a ognuno e cosa torna indietro. Viene da un altro autore: è una
  copia fissata, letta riga per riga, che non si aggiorna da sola.

**Il principio dietro**: sono i mod che chi sviluppa Arturo usa ogni giorno, tolti i riferimenti
personali. I segreti non entrano più nella conversazione invece di essere segnalati dopo. Gli avvisi
arrivano solo quando c'è qualcosa da fare.

**A chi serve**: a tutti, senza fare niente. Per spegnerne uno: `/plugin`.

---

## 2026-10-04 — Il tavolo dei progetti

**Cosa cambia**: la pagina delle cose da fare (`arturo web`) ora parte dai progetti. In cima trovi
"Da dove partirei": un todo solo, scelto con una regola fissa, e il motivo in parole ("Sblocca #7",
"Scade domani"). Sotto, un foglio per ogni progetto, con il prossimo passo, gli altri todo in vista,
chi agisce e la scadenza più vicina. Davanti stanno i progetti dove qualcosa chiede te, dietro quelli
tutti in mano a Claude. Un foglio si apre e diventa la pagina del progetto. Lì un todo si apre nel
dettaglio, con le note datate, la storia di ogni passaggio e quello che aspetta o sblocca. In testa
c'è anche una riga con la tappa del tuo percorso.

**Il principio dietro**: il modo in cui chi sviluppa Arturo riparte ogni mattina. Prima la cosa da
cui partire, poi i progetti uno per uno, ogni todo con il segno di chi agisce. La regola di "Da dove
partirei" è la stessa per ogni vista: prima quello che chiede una persona, poi quello che sblocca
altri todo, poi scadenze e priorità.

**A chi serve**: a chi ha più di un progetto aperto e vuole vedere da dove ripartire senza leggere
l'elenco intero.

<!-- Nota dell'autore: la scrive Federico prima del rilascio su main. -->

## 2026-10-04 — Claude ti dice quale skill usa

**Cosa cambia**: nel brief che Claude mostra prima di ogni lavoro c'è una riga nuova, "Skill:".
Dice quale skill userà e perché, oppure "nessuna". Se una skill che non hai nominato fa meglio il
lavoro, te lo dice lì. Il brief si carica anche più leggero: la parte per scrivere prompt destinati
ad altri strumenti (ChatGPT, Midjourney e simili) ora si legge solo quando la chiedi. In `/setup`
ci sono due regole consigliate in più per il tuo `CLAUDE.md`: l'ultima riga di ogni lavoro dice il
prossimo passo, e un risultato visivo è "fatto" solo quando Claude l'ha aperto come lo vedrai tu.

**Il principio dietro**: l'harness si misura su come lo usi. Le due regole e la riga Skill vengono
dall'analisi di due mesi d'uso reale di chi sviluppa Arturo: "e adesso?" chiesto 59 volte, il
"fatto" non verificato come correzione più frequente sui lavori visivi.

**A chi serve**: a chi non sa ancora quali skill ha, e a chi vuole capire dal brief se Claude ha
preso la strada giusta prima che cominci.

<!-- Nota dell'autore: la scrive Federico prima del rilascio su main. -->

---

## 2026-10-03 — Il percorso a tappe

**Cosa cambia**: chiedi a Claude "a che punto sono?" oppure scrivi `/percorso`. Vedi la tua
tappa fra quattro: Osserva, Prova, Delega, Orchestra. Accanto a ogni tappa c'è il numero del todo
che la prova, così puoi controllare. Vedi anche la lista "Cose che tieni per te" e un esercizio
della settimana sul tuo lavoro vero. `/inizio` ti mostra la tappa in una riga. A fine sessione
`/fine` può proporti una sola delega, e dopo un tuo no tace per qualche giorno.

**Il principio dietro**: automatizza la forma, frena l'impegno. Il percorso conta le decisioni
che tieni, non il lavoro che deleghi. Le tappe si aprono con una decisione presa prima che Claude
lavori, un limite che dichiari o un no motivato. Delega chiede due segni insieme: una decisione
presa prima che Claude lavori (con `deciso`, o chiudendo tu un todo DECIDI TU) e un limite (un
perché detto da te su un todo tuo, oppure un no motivato). Il nuovo capitolo "Tieni la decisione" lo
racconta (`docs/principi/05-tieni-la-decisione.md`), e `docs/esercizi.md` ha otto esercizi.

**Da sapere**: il percorso si calcola solo sul tuo computer, dai tuoi todo, e il suo stato resta lì.
I todo da cui nasce (i perché e le note "Tenuto:") viaggiano come gli altri todo: solo verso il
tuo repository privato, con `/fine`. Il referente della tua organizzazione non vede il percorso. Dopo un no alla proposta di `/fine`, Claude tace
tre giorni. Dopo due no di fila, due settimane. "Basta suggerimenti" le spegne finché non dici
"riprendi i suggerimenti". Pausa e silenzi valgono solo sul computer dove li dici: lo stato del
percorso non viaggia con `/fine`.

<!-- Nota dell'autore: la scrive Federico prima del rilascio su main. -->

## 2026-10-03 — Il pannello delle cose da fare

**Cosa cambia**: scrivi `/dafare` e dentro Claude Code si apre un pannello con le tue cose da
fare, divise in TOCCA A TE, DECIDI TU, FACCIO IO e FERMO. Ogni riga dice il progetto e la
scadenza. Scegli una riga con il numero e premi una lettera: `f` fatto, `s` ferma, `r` riprendi,
`c` chi lo fa, `a` avvicina, `l` allontana. `p` mostra un progetto alla volta. Quando hai cose
aperte, sopra il prompt compare una riga sottile: "3 cose da fare · /dafare per vederle".

**Il principio dietro**: vedere in ogni momento cosa è in mano tua e cosa in mano a Claude, e
agire senza scrivere comandi. Il pannello non ha un archivio suo: scrive con la stessa CLI
`arturo todo` che usa Claude, quindi le due viste dicono sempre la stessa cosa.

**Da sapere**: Esc chiude il pannello, `u` annulla l'ultimo tasto. Se i tasti non rispondono
più, premi ctrl+x tab oppure riscrivi `/dafare`. `/dafare nascondi` spegne la riga sopra il
prompt, `/dafare mostra` la riaccende. Il pannello chiede Claude Code 2.1.287 o successivo:
`/setup` controlla la versione. Arriva con l'aggiornamento e c'è dopo la riapertura di Claude
Code.

<!-- Nota dell'autore: la scrive Federico prima del rilascio su main. -->

## 2026-10-03 — La pagina delle cose da fare

**Cosa cambia**: ora vedi i tuoi todo anche in una pagina del browser. Chiedi a Claude "fammi
vedere le mie cose da fare in una pagina", oppure scrivi nel terminale
`python3 ~/.claude/bin/arturo web` (solo `arturo web` se con `/setup` hai aggiunto il comando breve). Da lì aggiungi un todo, lo segni fatto, lo modifichi o lo
fermi. Su un todo di "Decidi tu, poi faccio io" premi "Ho deciso", scrivi la scelta e il lavoro
passa a Claude. Dopo ogni azione compare "Annulla", salvo dopo una nota. Niente si
cancella dall'archivio.

**Il principio dietro**: lo stesso archivio, più modi di guardarlo. La pagina non tiene dati suoi
e segue le stesse regole di `arturo todo`: quello che fai nella pagina lo vede Claude, e quello
che scrive Claude compare nella pagina entro 20 secondi.

**Da sapere**: la pagina è facoltativa e gira solo sul tuo computer. Il link contiene una chiave
che cambia a ogni avvio, e la pagina non si collega a internet. Si spegne da sola dopo 30 minuti
senza la pagina aperta, oppure con il bottone "Spegni la pagina".

<!-- Nota dell'autore: la scrive Federico prima del rilascio su main. -->

## 2026-10-03 — Le tue cose da fare, in un posto solo

**Cosa cambia**: quando dici a Claude "ricordami di mandare il preventivo venerdì", il todo
finisce in un archivio sul tuo computer e ci resta. Prima i task sparivano a fine sessione, e
sopravviveva solo la tabella dell'handoff. Ogni todo sa di quale progetto è, quando scade e chi
agisce: tu, tu che decidi e poi Claude, oppure Claude. `/fine` ci scrive quello che resta da
fare, `/inizio` te lo mostra diviso in TOCCA A TE, DECIDI TU, FACCIO IO e FERMO. Dal terminale
lo leggi con `python3 ~/.claude/bin/arturo todo` (con `/setup` puoi aggiungere il comando breve
`arturo todo`). Quando hai deciso su un todo di DECIDI TU, dillo a Claude, oppure scrivi
`python3 ~/.claude/bin/arturo todo deciso 4 "piano B"`: la scelta resta nel todo e il lavoro passa
a Claude.

**Il principio dietro**: delegare vuol dire anche sapere sempre cosa è in mano tua e cosa in
mano a Claude. Un elenco unico, con chi agisce scritto accanto a ogni cosa, rende visibile
questa divisione. È la base delle prossime viste: un pannello dentro Claude Code e una pagina web.

**Da sapere**: i todo stanno in `~/.claude/data/todo/` e nessun aggiornamento li tocca. Viaggiano
tra i tuoi computer solo se il repository della tua config è privato.

<!-- Nota dell'autore: la scrive Federico prima del rilascio su main. -->

## 2026-09-30 — Lo strato della tua organizzazione

**Cosa cambia**: se lavori in un'organizzazione, Arturo ora può diventare "vostro". Il
**referente**, una persona del team, prepara con `/strato crea` uno strato con chi siete, come
scrivete, i lavori che si ripetono e i dati che non devono uscire. I colleghi lo ricevono con
`/strato installa` e lo tengono aggiornato con `/aggiorna`. All'avvio Claude sa per chi lavora, la
voce dell'organizzazione è una skill, e prima di mandare fuori un dato riservato chiede conferma.

**Il principio dietro**: uno strumento entra in un'organizzazione quando qualcuno del team lo
adatta al lavoro vero, non quando ognuno lo configura da solo. Lo strato vive nel repository
privato dell'organizzazione, separato da Arturo: gli aggiornamenti dei due non si pestano i piedi.

**Da sapere**: la guida del ruolo è in `docs/referente.md`. Lo strato è un plugin di Claude
Code: dopo l'installazione va riaperto Claude Code.

## 2026-09-30 — Aggiornamenti che non rompono niente, cartelle protette

**Cosa cambia**: tre cose che senti subito.

1. **Cancellare una cartella chiede sempre conferma.** Prima Arturo proteggeva solo la
   sua configurazione e la cartella dei progetti: una cartella di capitoli, la Scrivania
   o i Documenti si potevano cancellare senza domande. Ora ogni cancellazione di una
   cartella intera ti chiede il sì, tranne le cartelle che un programma ricrea da solo
   (per esempio `node_modules` o `dist`) e i file temporanei.
2. **Solo `/aggiorna` applica gli aggiornamenti.** `/inizio` e l'avvio li controllano e
   basta. `/aggiorna` ti dice quale versione hai e quale arriva, ti racconta cosa cambia
   nelle guardie, e se qualcosa va storto annulla da solo: la tua copia non resta mai a
   metà. `/aggiorna indietro` funziona anche dopo un `/fine`, e un secondo
   `/aggiorna indietro` torna ancora più indietro.
3. **Auto mode.** Claude Code ora giudica ogni comando con il suo classificatore, e le
   guardie di Arturo restano sopra di lui. Meno domande su lavoro normale, le stesse
   domande sulle azioni che non si annullano.

Anche: `/debug` ora si chiama `/diagnosi`, per non nascondere il `/debug` di Claude
Code. `/progetto` ha un ramo per chi non scrive codice (un libro, una ricerca, un
corso). Le emoji nei tuoi testi restano: il controllo vale solo per il codice.

**Il principio dietro**: un aggiornamento è codice di altri che gira sul tuo computer.
Per questo passa da una porta sola, dopo il tuo sì, e deve poter tornare indietro
sempre. Un `settings.json` rotto spegne tutte le guardie senza dire niente: Arturo ora
lo controlla all'avvio, prima e dopo ogni aggiornamento, e prima di ogni `/fine`.

**Da sapere**: dopo questo aggiornamento chiudi e riapri Claude Code. Se all'avvio vedi
una riga `CONFIG ROTTA`, fermati e chiedi a Claude di sistemarla prima di lavorare. Su
Windows Arturo funziona solo dentro Git Bash: `/setup` ora lo controlla.

## 2026-09-16 — Dove segnalare un problema

**Cosa cambia**: segnalare un problema ora ha una strada guidata. Quando apri una
issue su GitHub trovi due moduli pronti: "Qualcosa non funziona" (cosa stavi
facendo, cosa ti aspettavi, cosa è successo) e "Una proposta" (quale problema
vuoi risolvere). Nessuna domanda tecnica obbligatoria. Se invece trovi un
segreto esposto o un modo per aggirare una guardia, il modulo te lo dice subito:
non aprire una issue pubblica, usa la procedura privata in `SECURITY.md`, col
pulsante "Report a vulnerability" nella scheda Security del repository.

**Il principio dietro**: una segnalazione di sicurezza pubblica avvisa anche chi
potrebbe approfittarne. Il canale privato protegge tutti gli utenti mentre il
problema viene chiuso. Il resto delle segnalazioni resta pubblico e semplice:
chi apre una issue può non essere tecnico, quindi i moduli chiedono fatti, non
diagnosi. Tutto questo senza toccare l'impegno sulla telemetria: Arturo non
aggiunge contatori; chi mantiene misura l'uso solo dai dati pubblici di GitHub,
come scritto in `docs/manutenzione.md`.

**Da sapere**: se in passato hai aperto una issue per un falso positivo di una
guardia, quella strada non cambia: resta una issue normale, col comando esatto.
In privato va solo ciò che non deve diventare pubblico.

## 2026-09-16 — I tuoi file restano tuoi

**Cosa cambia**: ora c'è un confine chiaro tra i file di Arturo e i file tuoi. Il tuo
`CLAUDE.md` e i tuoi host fidati non vivono più dentro i file che gli aggiornamenti
sostituiscono. Gli host personali si scrivono in `hooks/hosts-interni.local`, una voce per
riga (hostname o rete): le due guardie anti-esfiltrazione lo leggono e non chiedono più
conferma verso quei server. `/setup` (FASE 6) guida su quel file invece di modificare i
`.py`, e il README ha una tabella che dice cosa arriva con gli aggiornamenti e cosa resta
tuo.

**Il principio dietro**: una personalizzazione scritta dentro un file di Arturo è una
modifica che il prossimo aggiornamento può travolgere o mandare in conflitto. Spostandola
in un file tuo, ignorato da git, l'aggiornamento non la tocca più. Il file sta dentro
`hooks/` di proposito: le guardie esistenti proteggono ogni scrittura lì sotto, quindi un
prompt malevolo non può aggiungere un host fidato senza la tua conferma.

**Da sapere**: se in passato hai aggiunto un host dentro `exfil-guard.py` o
`web-egress-guard.py`, al prossimo `/aggiorna` quella modifica può entrare in conflitto:
sposta la riga in `hooks/hosts-interni.local` e accetta la versione nuova dei due file.

## 2026-09-16 — Tornare indietro dopo un aggiornamento

**Cosa cambia**: `/aggiorna indietro` riporta la tua copia alla versione di prima dell'ultimo
aggiornamento. Prima di toccare qualunque cosa ti mostra in parole semplici cosa torna indietro: i
commit arrivati e le novità che spariranno. Lo fa solo dopo il tuo sì. In più, l'avviso di
avvio "la config è AVANTI di N commit" non compare più se il tuo `origin` è il repo originale di
Arturo: su quel repo non puoi scrivere, quindi i commit locali sono normali e l'avviso era solo
rumore. Se `origin` è un repo tuo, l'avviso resta.

**Il principio dietro**: un aggiornamento è codice di altri che gira sul tuo computer (vedi
"Cosa non è neutro"): la scelta è tua solo se puoi anche tornare indietro. E un avviso che non
puoi risolvere, come "non hai pushato" su un repo dove non puoi pushare, insegna a ignorare
gli avvisi.

**Da sapere**: il punto di ritorno si salva quando fai `/aggiorna`. Se non hai ancora fatto un
aggiornamento con questa versione, `/aggiorna indietro` ti dice che non c'è nulla da annullare.
Le modifiche ai tuoi file non si perdono: se un tuo file è toccato anche dall'aggiornamento,
il ritorno si ferma e te lo dice, invece di forzare. Dopo il ritorno, chiudi e riapri Claude
Code. Come si rilascia una versione, per chi mantiene Arturo o ne fa un fork, ora è scritto
in `docs/manutenzione.md`.

## 2026-09-16 — Cosa non è neutro, e cosa Arturo promette

**Cosa cambia**: il README si apre con tre sezioni nuove. **In breve** dice per chi è Arturo e come
cominciare in tre passi. **Cosa non è neutro** dice che Claude Code è un servizio a pagamento di
un'azienda privata, che quello che scrivi passa dai suoi server, e che un aggiornamento di Arturo è
codice di altri che gira sul tuo computer. **Impegni** dice cosa puoi aspettarti: repository
pubblico e MIT, niente telemetria, Arturo in italiano, e un avviso scritto se lo sviluppo si ferma.

**Il principio dietro**: chi usa uno strumento ha diritto di sapere chi lo controlla e cosa gli
viene promesso, prima di dipenderne. È lo stesso principio del capitolo 00 del curriculum, portato
sulla prima pagina.

**Da sapere**: `/inizio` scarica e applica gli aggiornamenti quando apri un progetto. Se preferisci
decidere tu ogni volta, usa `/aggiorna`, che ti chiede conferma prima di applicare.

## 2026-09-16 — L'avviso di aggiornamento, `/aggiorna` e `/guidami`

**Cosa cambia**: all'avvio della sessione Arturo ti dice quando c'è una versione nuova, come fa
Claude Code: `ARTURO: c'e' un aggiornamento (3 commit): scaricalo con /aggiorna`. Il comando
**`/aggiorna`** ti mostra cosa arriva, controlla che non travolga i file che hai modificato tu e
applica solo dopo il tuo sì. Arriva anche **`/guidami`**: guarda gli ultimi handoff e le
conversazioni recenti e ti propone tre o quattro cose che ha senso fare adesso, con il motivo e il
primo passo, scartando quello che nel frattempo hai già fatto.

**Il principio dietro**: il controllo degli aggiornamenti leggeva solo quello che era già sul disco.
Senza un `git fetch` restava fermo per sempre, e chi non lanciava `/inizio` non vedeva mai una
novità: il canale c'era, ma non arrivava a nessuno. Ora il fetch parte da solo all'avvio, in
background e al massimo ogni sei ore, così l'avvio non aspetta la rete.

**Da sapere**: dopo un aggiornamento, chiudi e riapri Claude Code. Comandi, hook e skill si leggono
all'avvio della sessione: finché non riapri, quello che è appena arrivato non c'è.

---

## 2026-09-16 — Il prompt prima del brief, e il promemoria a ogni richiesta

**Cosa cambia**: `prompt-master` non mostra più solo il brief. Prima mostra il **prompt**: la tua
richiesta riscritta come Arturo la eseguirà, in una o due frasi. Poi il brief, come prima. E l'hook
`inject-now.sh` aggiunge a ogni messaggio una riga che ricorda la regola, così non vive solo nel
`CLAUDE.md`.

**Il principio dietro**: un brief dice cosa l'assistente farebbe, non da quale lettura della tua
richiesta nasce. Se ha capito un'altra cosa, il brief ti sembra comunque sensato e te ne accorgi a
lavoro finito. Il prompt mostrato sposta il controllo all'inizio, dove costa una riga.

**Per spegnerlo**: cancella il blocco `cat` finale di `hooks/inject-now.sh`. Se l'aderenza alla
regola non migliora, il promemoria va tolto, non irrobustito: sarebbe uno scaffold che non
compensa niente.

---

## 2026-09-13 — Seconda passata: dati, sincronizzazione, audit e licenza

**Cosa cambia**: la guardia sui dati riconosce `docker compose -f … down -v` e non si fa ingannare da un `WHERE` dentro una stringa SQL. Se crei un tuo repository privato, `/setup` tiene Arturo come `upstream` e `/inizio` ne scarica gli aggiornamenti, così `/novita` continua a raccontarli. `/fine` non committa con il validate rosso, segnala gli errori di staging e ritenta i push rimasti indietro. L'audit legge i path fra virgolette e controlla anche statusline e `defaultMode`. I tool GitHub via MCP passano da soli solo quando leggono. `/novita` segna ogni entry appena raccontata, per data e titolo, così una lettura interrotta non ne salta nessuna. Arturo ha ora una licenza MIT (`LICENSE`).

**Il principio dietro**: una guardia che cede a una variante comune del comando non protegge, e un canale di aggiornamento che perde una voce non informa. I controlli si scrivono sul comportamento vero, non sulla forma più comoda da riconoscere.

---

## 2026-09-13 — Guardie aggiornate, errori visibili

**Cosa cambia**: Arturo distingue il vero hostname da userinfo, porta e sottostringhe. Un URL che sembra interno può quindi essere esterno. Il dispatcher trasforma crash e output spurio delle guardie in una richiesta di conferma. Il gate di validazione conserva il codice del comando che produce l'output: un test fallito ferma il lavoro.

**Tre porte chiuse**: un file di sblocco creato con Write o Edit chiede conferma come quello creato da shell, altrimenti l'assistente potrebbe sbloccarsi da solo. `gh api` chiede conferma quando scrive: mutazioni GraphQL, query lette da file, POST anche impliciti. `/fine` scrive l'handoff solo nello store della config e lo sincronizza solo verso un remote privato: in un progetto pubblico decisioni e note non entrano più nella storia Git.

**Potature**: spariscono i wrapper di comandi, skill e agenti approvati come duplicati, oltre al content guard GitHub e ai controlli PostToolUse non vincolanti. Restano le guardie distruttive e gli strumenti pedagogici.

**Il principio dietro**: una guardia deve identificare il destinatario reale. Un controllo deve riportare l'esito reale. Se non può provarlo, deve fermarsi.

---

## 2026-09-02 — La porta e la procedura: description, when_to_use e le sezioni "Freni"

**Cosa cambia**: ogni skill ha ora due campi in testa. `description` dice in una frase che cosa
la skill produce; `when_to_use` dice quando si accende: le frasi che dici davvero, i casi in cui
NON si accende e a chi passa la palla. Chiude sempre con "Segui tutti i passi nell'ordine: non
prendere scorciatoie basandoti su questa description". Nel corpo, la prima cosa dopo il titolo è
un passo o un prerequisito, non una spiegazione; le regole che non si possono saltare stanno sotto
un'intestazione propria, `## Freni` o `## Importante`. Due skill nuove: `prompt-master` (mostra un
brief di otto righe prima di ogni lavoro: obiettivo, output, vincoli, quando è fatto, assunzioni,
cosa chiarire) e `italiano-semplificato` (riscrive un testo con frasi corte e senza burocratese).
`/setup` propone entrambe le regole nel tuo `CLAUDE.md`; `/inizio` fa il pull con `--autostash`,
così un file sporco non blocca più l'aggiornamento.

**Il principio dietro**: il modello legge la `description` per decidere se una skill si applica.
Se lì trova i passi, li esegue senza aprire il corpo, saltando le regole. Quindi la porta dice
solo *se entrare*; la procedura sta dentro. E due domande valgono più di dieci regole: "se un
agente leggesse solo la description, cosa farebbe?" (deve rispondere: decide se serve) e "cosa
farebbe un agente pigro se questa skill non esistesse?" (il corpo deve impedire proprio quello).
Idee prese da `gsarig/skills`, applicate qui alla lettera.

**A chi serve**: a chi scrive o modifica una skill, e a chi si chiede perché una skill non è
partita quando doveva: il primo sospetto è la frase in `when_to_use`. Prova: `/sparring` sul
principio "la porta e la procedura" con una skill che usi spesso.

---

## 2026-08-19 — Chiedere bene: il capitolo 01 e i punti dove l'harness lo pretende

**Cosa cambia**: il curriculum ha un secondo capitolo disponibile,
`docs/principi/01-chiedere-bene.md`: la forma di una richiesta che funziona (da dove
parto, cosa è cambiato, cosa chiedo) e come si dichiara che il lavoro è finito. In più tre
comandi ora lo pretendono dove serve: `/discovery` chiede che i criteri di successo siano
risultati osservabili e non intenzioni, `/write-plan` fa aprire ogni fase con l'effetto che
produce, `/debug` chiede che l'ipotesi sia formulata in modo da poter essere smentita da una
verifica sì/no. Gli agenti che scrivono (`drafter`, `synthesizer`) mettono la conclusione in
cima invece che in fondo.

**Il principio dietro**: il modello risponde alla domanda che gli hai fatto, non a quella che
avevi in testa. Quando il contesto manca, se lo inventa in modo convincente. Formulare la
richiesta è la parte del lavoro che resta tua, non scade con la versione dello strumento, e
vale anche con le persone. L'altra metà dello stesso principio è dire come si riconosce che è
fatto: senza un risultato osservabile, "fatto" è un'opinione.

**Ti riguarda se**: ti è capitato di ricevere una risposta ben scritta e fuori bersaglio, o
di accorgerti a lavoro finito che "finito" voleva dire due cose diverse per te e per
l'assistente. La numerazione del curriculum è cambiata: i tre capitoli annunciati prima
(rail, orchestrazione, memoria) sono ora 02, 03 e 04.

**Per provarlo**: leggi `docs/principi/01-chiedere-bene.md` (sono dieci minuti), poi
`/sparring chiedere bene` per riscrivere insieme una richiesta vera, magari una che era
andata storta.

---

## 2026-08-17 — Nasce il canale novità, lo sparring e il curriculum dei principi

**Cosa cambia**: Arturo ora è un harness che ti tiene aggiornato. Tre pezzi nuovi:
`/novita` (questo canale: dopo ogni aggiornamento ti racconta cosa è cambiato e perché),
`/sparring` (una sessione guidata che parte da un principio e lo prova sui TUOI casi
d'uso, con esperimenti piccoli e reversibili), e la cartella `docs/principi/`, il
curriculum: i principi dell'usare bene un'AI, spiegati in semplice, per chi non fa un
mestiere tecnico.

**Il principio dietro**: uno strumento che impari una volta sola invecchia con te. Questo
campo cambia in fretta: quando un modo di lavorare nuovo diventa importante, l'harness si
aggiorna per tutti, e tu scopri la novità con il suo perché, non con un changelog di
sigle.

**Ti riguarda se**: usi Arturo e vuoi che continui a valere anche fra sei mesi; oppure
sei all'inizio e vuoi una strada per imparare i principi, non solo i comandi.

**Per provarlo**: leggi il primo capitolo del curriculum,
`docs/principi/00-chi-possiede-lo-strumento.md`: parte dalla domanda che viene prima di
ogni comando: di chi è lo strumento che stai imparando? Poi, se vuoi, `/sparring`.
