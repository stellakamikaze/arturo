# Versioni di Arturo

Una versione è uno stato consegnato e usabile. Ogni versione ha il suo tag git (`vX.Y.Z` e `plugin-vX.Y.Z`); il dettaglio di ogni cambiamento sta in `NOVITA.md`. Le più recenti in alto.

Questo file parte il 30/11/2026 dagli ultimi tag; le versioni prima stanno nei tag e in `NOVITA.md`.

## v0.2.63 · 2/1/2027
Il riassunto automatico di Claude Code non conta più come un messaggio della persona: dopo `/fine` la sessione resta chiusa, e il lavoro fatto dopo un `/fine` citato nel riassunto si salva (segnalazione 177). La guardia legge quale programma sta dietro a una variabile e non chiede conferma se è Python o Node che apre uno script (segnalazione 178). Dalla rilettura del 30 dicembre: due sessioni insieme non si sovrascrivono, i file personali non partono verso un repository che non è privato, e `/clear` non torna alla persona nemmeno con parole in mezzo. `humanizer` segue l'origine 5.0.2. L'avviso della vecchia copia dentro `~/.claude` dice la data, 31 gennaio 2027.
Dove: plugin firmato, tag v0.2.63 · server server-92b52ac8d86e · grafica ferma alla v0.2.40

## v0.2.62 · 29/12/2026
Quando una pagina in Chrome aspetta il login della persona, Arturo guarda la scheda da solo per 15 minuti e riparte, senza farsi scrivere "entrato". Il promemoria che lo strumento di Chrome aggiunge a ogni passaggio non fa più scattare l'avviso di prompt injection. Dentro tmux il tasto `o` di `/dafare` apre la sessione in una scheda di tmux; chi vuole la finestra a parte trova iTerm2 al posto del Terminale. La vecchia copia dentro `~/.claude` si spegne il 31 gennaio 2027: la data è decisa.
Dove: plugin firmato, tag v0.2.62 · server server-66d769a10086 · grafica ferma alla v0.2.40

## v0.2.61 · 29/12/2026
Il testo che Claude legge a ogni avvio pesa circa un ottavo in meno, con le stesse regole. Il progetto scelto con `/inizio` resta il progetto della sessione anche dopo la chiusura, al posto di quello dedotto dal contenuto. In Volta anche le liste chieste dalla persona, da tre voci in su, si aprono nel pannello di lato, dove si commentano una per una.
Dove: plugin firmato, tag v0.2.61 · server server-66d769a10086 · grafica ferma alla v0.2.40

## v0.2.60 · 29/12/2026
Una correzione vale per tutto il lavoro: Arturo cerca gli altri punti con lo stesso errore, li corregge e dice quali ha trovato. Davanti a un apparecchio legge la guida del produttore prima di proporre prove. Una modifica alle istruzioni della persona costa un sì solo. La regola "la guida per prima" arriva solo a chi ha un kit. In Volta, se le proposte sono almeno tre, si aprono nel pannello di lato. Una nota con un indirizzo del proprio computer si salva, una variabile che si chiama nc non ferma più uno script, e il titolo della scheda compare anche se Claude parte con la maiuscola. Nel riepilogo di chi mantiene Arturo restano i soli aggiornamenti non riusciti.
Dove: plugin firmato, tag v0.2.60 · server server-66d769a10086 · grafica ferma alla v0.2.40

## v0.2.59 · 28/12/2026
Due kit nuovi. Riunioni: decisioni e cose da fare con la frase detta e il minuto, verbali e preparazione di una riunione. Conti di progetto: budget, spese confrontate con le fatture, quanto resta per ogni voce, rendiconto. I sette kit sono stati rivisti: la guida parte per prima e i controlli trovano più errori. Il kit ricerca apre le pagine prima di rispondere e segnala le cifre senza fonte. Lo stile Conciso non ha più il tetto di cinque righe alla chiusura. Su Windows un progetto spostato si conta una volta sola, e se cade la rete l'apertura, la chiusura e gli aggiornamenti rispettano il loro tempo massimo.
Dove: plugin firmato, tag v0.2.59 · server server-158d1c263bf1 · grafica ferma alla v0.2.40

## v0.2.58 · 27/12/2026
Quattro kit nuovi, ognuno con una guida e i percorsi già pronti. Testi: email, post, articoli e proposte, con citazioni, numeri e nomi confrontati coi materiali. Ricerca: rapporti, verifiche e confronti, con le fonti riaperte da uno script. SEO e GEO: perché un sito non si trova su Google o nelle risposte delle IA. Bandi: dal bando letto per intero alla domanda controllata prima dell'invio, compresa la dichiarazione sull'uso dell'IA. Il kit visivo prende Taste Skill, che prova la pagina a cinque larghezze.
Dove: plugin firmato, tag v0.2.58 · server server-03e74e167b94 · grafica ferma alla v0.2.40

## v0.2.57 · 27/12/2026
Arturo si segna come la persona corregge i testi da mandare fuori, e dopo tre correzioni uguali propone una regola; se non sa ancora come scrive, prima le chiede un testo suo. Una giornata si apre con "riprendiamo" e si chiude con "basta per oggi". Le cose da fare possono stare nel database o nel foglio che la persona usa già, e dove stanno si dice una volta sola. Memoria, cose da fare e riepiloghi possono avere una copia privata su GitHub. La guardia non ferma più la lettura di dati da un'app del computer, e la schermata di apertura dice la versione giusta.
Dove: plugin firmato, tag v0.2.57 · server server-74ee08620c8e · grafica ferma alla v0.2.40

## v0.2.56 · 26/12/2026
Arturo ha il primo kit, un gruppo di skill che si installa con una frase: scrivendo "installa il kit visivo" la persona fa pagine, schemi e figure con parole sue. Le idee di Arturo non entrano più da sole fra le cose da fare: diventano proposte, chieste tutte insieme. Prima di eliminare un controllo automatico di GitHub Claude chiede. A chi vuole un consiglio Arturo spiega anche il perché. Su Windows l'avviso di un aggiornamento sospetto resta finché la copia non torna in regola.
Dove: plugin firmato, tag v0.2.56 · server server-74ee08620c8e · grafica ferma alla v0.2.40

## v0.2.55 · 25/12/2026
Claude ritrova una cosa detta in una conversazione passata con `arturo cerca`, e una volta a settimana Arturo segnala le note che dicono una cosa non più vera. Un documento generato tiene un nome solo, e `/fine` manda prove e copie superate nel Cestino con un sì. Chat, posta e catture dello schermo restano chiuse finché la persona non lo chiede. Di un progetto ricevuto da un'altra persona Claude legge senza chiedere solo todo, riepiloghi e scheda. Il passaggio al plugin si propone anche su Windows, e gli aggiornamenti per email si chiedono anche dal sito.
Dove: plugin firmato, tag v0.2.55 · server server-4be9dc8becef · grafica ferma alla v0.2.40

## v0.2.54 · 25/12/2026
Le copie di Arturo ferme da settimane tornano a ricevere gli aggiornamenti: quando git non conosce il nome di chi salva, Arturo usa quello scelto in `/setup`, oppure il suo. Se git si ferma per un altro motivo, la riga all'avvio lo riporta. `arturo migra` arriva in fondo anche da una versione prima della 0.2.30.
Dove: plugin firmato, tag v0.2.54 · grafica ferma alla v0.2.40

## v0.2.53 · 25/12/2026
Chi mantiene Arturo legge nell'email anche il testo che una persona aggiunge a una segnalazione già partita; nome, email e dati tecnici restano sul server. In `/inizio` ogni cosa da fare ha un numero solo, quello del todo. Arturo cerca le note anche nella cartella scelta dalla persona, e `/fine` scrive lo stato sul progetto giusto.
Dove: plugin firmato, tag v0.2.53 · server server-3b271b9a5177 · grafica ferma alla v0.2.40

## v0.2.52 · 24/12/2026
Chi mantiene Arturo legge titolo e testo di una segnalazione dentro l'email che riceve; nome, email e dati tecnici restano sul server. Una segnalazione ritirata gli arriva la mattina dopo fra le copie da cancellare. La pagina sulla privacy lo dice.
Dove: plugin firmato, tag v0.2.52 · server server-7a767f60e02b · grafica ferma alla v0.2.40

## v0.2.51 · 24/12/2026
Le parole che compaiono mentre Claude lavora sono quelle di Arturo, al posto di quelle inglesi; chi ne aveva scelte di sue le tiene. Due copie di sicurezza di `arturo migra` nello stesso secondo non si scontrano più.
Dove: plugin firmato, tag v0.2.51 · grafica ferma alla v0.2.40

## v0.2.50 · 23/12/2026
Arturo chiede il permesso prima che qualcosa lo spenga, prima dei file che partono da soli e prima di un permesso nuovo. L'elenco delle versioni deve avere la firma di chi mantiene Arturo, in `/aggiorna`, in `arturo migra` e in `installa.sh`; anche il server esce solo da un tag firmato. Gli aggiornamenti per email partono dopo una conferma.
Dove: plugin firmato, tag v0.2.50 · grafica ferma alla v0.2.40

## v0.2.49 · 23/12/2026
Una revisione di sicurezza di tutto Arturo: il catalogo si controlla intero prima di darlo a Claude Code, un progetto ricevuto da altri non fa partire programmi suoi, il controllo delle password legge ogni file. La conferma di una cancellazione dice quali file e in quale cartella, e il passo lasciato alla sessione dopo porta la prova che lo chiude.
Dove: plugin firmato, tag v0.2.49 · grafica ferma alla v0.2.40

## v0.2.48 · 23/12/2026
Aprire e chiudere una sessione costa circa la metà dei token: ciò che non chiede un giudizio lo fanno due script. I riquadri di Arturo si leggono meglio.
Dove: plugin firmato, tag v0.2.48 · grafica ferma alla v0.2.40

## v0.2.47 · 22/12/2026
Un riquadro sopra la riga dove si scrive ricorda le domande di Arturo rimaste senza risposta: si risponde, si rimanda di 7 giorni o si toglie per sempre. Una domanda nuova, "chi sei", lega nome ed email all'installazione, solo con un sì. Alla ripartenza /inizio non usa più parole da programmatore, e /voce si propone una volta per sessione.
Dove: plugin firmato, tag v0.2.47 · grafica ferma alla v0.2.40

## v0.2.46 · 22/12/2026
I dati d'uso partono solo con un sì scritto: chi non ne ha uno riceve la domanda al massimo due volte, e fino alla risposta non parte nessun evento. Due dati nuovi, dopo un sì: i giorni di uso e il tipo di computer. La privacy dice che gli aggiornamenti per email passano da Ghost e Mailgun. /setup chiede un sì solo per i programmi che mancano.
Dove: plugin firmato, tag v0.2.46 · grafica ferma alla v0.2.40

## v0.2.45 · 21/12/2026
Un messaggio di chi mantiene Arturo si riconosce dalla firma, non dal mittente: `arturo avvisi N` scarica l'avviso citato in un'email e ne controlla la firma. Davanti a un allarme di compromissione, Arturo cerca prima un avviso firmato che lo riguardi.
Dove: plugin firmato, tag v0.2.45 · grafica ferma alla v0.2.40

## v0.2.44 · 21/12/2026
Con Arturo installato due volte, per la persona e per una cartella, l'aggiornamento non dà più un falso avviso di "possibile compromissione": controlla la copia che ha aggiornato e porta anche l'altra allo stesso rilascio.
Dove: plugin firmato, tag v0.2.44 · grafica ferma alla v0.2.40

## v0.2.43 · 20/12/2026
Il blocco col logo e i link di Arturo compare solo nelle sessioni nuove, non in quelle riprese o riaccese in background.
Dove: plugin firmato, tag v0.2.43 · grafica ferma alla v0.2.40

## v0.2.42 · 19/12/2026
Arturo trova i progetti anche dentro le aree, cioè cartelle che li raggruppano, scritte in `data/progetti/cartelle.json`. Due workflow pronti rivedono e correggono a più agenti: `arturo:revisione-aree` e `arturo:correzione-rilievi`. La procedura guidata si scrive in una cartella permessa, e dopo una rotazione /inizio dice che fine hanno fatto le richieste di prima.
Dove: plugin firmato, tag v0.2.42 · grafica ferma alla v0.2.40

## v0.2.41 · 18/12/2026
Dopo un aggiornamento una sessione in background installa la versione nuova, si riavvia da sola e riprende dal passo dopo, su Mac e Linux. Se una regola accettata non basta, /fine lo dice e propone un testo più chiaro o una guardia, cioè un controllo che all'inizio avvisa soltanto; `arturo guardia` le elenca.
Dove: plugin firmato, tag v0.2.41 · grafica ferma alla v0.2.40

## v0.2.40 · 17/12/2026
/setup è in due tempi: prima le protezioni e un lavoro su un documento della persona, poi le domande facoltative. I permessi per chi scrive codice o ha un server suo si scelgono con `arturo aggiunte`. Le skill di grafica stanno in un plugin a parte, e Arturo da solo pesa circa 8 MB in meno.
Dove: plugin firmato, tag v0.2.40 · grafica firmata, tag grafica-v0.2.40

## v0.2.39 · 16/12/2026
Arturo legge solo il pezzo di file che gli serve e cambiare sessione costa meno; /fine salva le note senza chiedere il permesso; /aggiorna funziona anche con la sandbox accesa, dopo aver rilanciato /setup una volta; su Windows non si aprono più finestre di Terminale da sole.
Dove: plugin firmato, tag v0.2.39

## v0.2.38 · 16/12/2026
Una sessione interrotta da uno spegnimento si ritrova alla riapertura; una nota di Volta non chiude più la cosa da fare sbagliata; Arturo salva prima che Claude Code riassuma la conversazione, controlla se una cosa è già fatta prima di chiederla e dice com'è andato davvero un aggiornamento interrotto.
Dove: plugin firmato, tag v0.2.38

## v0.2.37 · 14/12/2026
Arturo ti chiede una volta sola se vuoi gli aggiornamenti per email, in un elenco separato dai dati d'uso; una segnalazione arriva una volta sola e quella ritirata resta ritirata; i dati scaduti si cancellano ogni mattina.
Dove: plugin firmato, tag v0.2.37

## v0.2.36 · 14/12/2026
Le chiusure, le riprese e gli aggiornamenti sono in frasi complete; i testi che mandi fuori partono dai tuoi testi; se resta solo una domanda per te la sessione non cambia; più sessioni insieme non si coprono il lavoro; altre conferme prima di perdere un file; Arturo si toglie con un comando.
Dove: plugin firmato, tag v0.2.36

## v0.2.35 · 13/12/2026
Arturo si accorge quando ripeti la stessa correzione, anche con parole diverse, e /fine propone la regola; il primo avvio riprende da dove si era fermato; le guardie proteggono anche i documenti; Arturo pesa meno; /setup chiede la versione di Claude Code che serve davvero.
Dove: plugin firmato, tag v0.2.35

## v0.2.34 · 12/12/2026
Un lavoro chiuso senza /fine si ritrova, anche fuori da un progetto e con l'ultima risposta di Arturo; "dove eravamo rimasti?" cerca nei lavori salvati; i todo con una data non escono più da /inizio; i conteggi dei dati d'uso sono corretti.
Dove: plugin firmato, tag v0.2.34

## v0.2.33 · 12/12/2026
La barra e la lingua della persona restano dopo un aggiornamento; Arturo risponde in un italiano naturale e con la voce della persona; la config in CLAUDE_CONFIG_DIR è protetta come ~/.claude; una revisione di tutto Arturo ha corretto guardie, permessi, sync della config e testi.
Dove: plugin firmato, tag v0.2.33

## v0.2.32 · 9/12/2026
Il brief prima del lavoro diventa una scelta di Claude e la sessione ruota all'80% del contesto usato; la memoria porta al massimo tre note con la regola leggibile, e la lezione prima del comando; Arturo non passa più all'inglese a metà lavoro; meno todo generati in automatico.
Dove: plugin firmato, tag v0.2.32

## v0.2.31 · 7/12/2026
Una notifica di sistema dice quale sessione ti aspetta; /inizio parte più in fretta e regge la sandbox; due /fine nello stesso minuto scrivono due handoff; una fonte si cita solo dopo averla aperta; le sessioni in background tornano a dire "fatto" a Herdr.
Dove: plugin firmato, tag v0.2.31

## v0.2.28 · 4/12/2026
La barra misura il contesto dai token: con Claude Code 2.1.336 e successivi l'avviso di contesto pieno non scatta più subito dopo l'avvio. Escono anche diagram-design e anatomy dentro Arturo e il controllo dei profili che usano file di un'altra config.
Dove: plugin firmato, tag v0.2.28

## v0.2.27 · 2/12/2026
Le correzioni della revisione di novembre su aggiornamento, chiusura e comandi; una copia installata fuori da /aggiorna si controlla, e l'avvio non scambia più una copia buona per compromessa; /inizio trova handoff e todo anche fuori dalla cartella dei progetti.
Dove: plugin firmato, tag v0.2.27

## v0.2.26 · 27/11/2026
I testi in uscita parlano con la voce della persona; l'avvio dice l'handoff recente e i todo fermi; /segnala toglie password, IBAN, telefoni e percorsi dei clienti.
Dove: plugin firmato, tag v0.2.26

## v0.2.25 · 24/11/2026
Il plugin porta i percorsi dei dati di passaggio; il ramo sync non fa più commit coi segni di conflitto.
Dove: plugin firmato, tag v0.2.25

## v0.2.24 · 24/11/2026
Gli hook girano in un processo solo; una sessione ferma su un passo di Claude riparte da sola.
Dove: plugin firmato, tag v0.2.24
