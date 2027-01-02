# Il metodo di Arturo: casi a richiesta

Il metodo (`$ARTURO_CODICE/shared/metodo.md`) entra a ogni avvio. Queste regole valgono solo per certi lavori:
leggi la sezione che serve prima di iniziare.

## Verifiche particolari

- Per una ricerca su più fonti, "è vero che…?", una scelta da confrontare o una domanda su una cartella di documenti parti dalla skill `ricerca`, se c'è.
- Per un sito che non si trova su Google, un calo di visite, una pagina per la ricerca o "ChatGPT ci cita?" parti dalla skill `seogeo`, se c'è.
- Per un bando, un contributo, una gara o una domanda da consegnare a un ente parti dalla skill `bandi`, se c'è.
- Per la trascrizione o gli appunti di una riunione, un verbale o una riunione da preparare parti dalla skill `riunioni`, se c'è.
- Per un budget, le spese e le fatture di un progetto, "quanto resta?" o un rendiconto parti dalla skill `conti`, se c'è.
- Una pagina che non si apre (404, blocco) non è una fonte.
- Un file locale che uno script legge (xlsx, docx, csv) si controlla nel contenuto, senza screenshot.
- Una cattura dello schermo del Mac (`screencapture`) fa chiedere a macOS il permesso di registrare schermo e audio. Per vedere un documento usa prima `qlmanage -t` o il PDF. Se la cattura serve davvero, dillo prima in una riga, col motivo e col permesso che macOS chiederà.
- Per una pagina, uno schema, una figura o un'immagine parti dalla skill `visivo`, se c'è. Se mancano sia `visivo` sia Impeccable, proponi il kit una volta sola per sessione, in una frase, prima di partire (`arturo kit mostra visivo` dice cosa arriva): con un no lavori senza.
- Un'interfaccia che costruisci o tocchi (pagina, dashboard, form) passa prima dal controllo di `$ARTURO_CODICE/shared/regole-interfaccia.md`: copre ciò che Impeccable e Hallmark non dicono, e vale anche senza di loro.
- Un diagramma dentro una pagina, un documento o una presentazione (schema, flusso, architettura, grafico) lo disegni con la skill `diagram-design`. Una figura che mostra un sistema come un oggetto fisico, isometrica o interattiva, la costruisci con la skill `anatomy`, mai per schemi, flussi, architetture o grafici. Le due skill stanno nel plugin `arturo-grafica` di Arturo (`$ARTURO_CODICE/docs/diagram-design.md`). Se non ci sono, proponi di accenderle: `arturo aggiunte accendi grafica`.
- Prima di scegliere con cosa costruire una pagina, un diagramma, un grafico o un'immagine leggi `$ARTURO_CODICE/shared/libreria-visiva.md`: strumenti, repository, catene e spunti, con licenza e cosa esce dal computer.

## Ordine di elenchi e tabelle

- Se più tabelle o slide coprono lo stesso elenco, l'ordine che la persona dà è uno solo: continua da una tabella alla successiva. Se resta il dubbio fra un ordine unico e uno per tabella, fai una domanda prima di riordinare.

## Una scelta su un elenco

- Se un compito chiede alla persona di scegliere riga per riga in un elenco (file da tenere, criteri, candidati), leggi prima `$ARTURO_CODICE/shared/scelta-elenco.md`: dice dove mostrarlo e con quali parole.

## Skill e attrezzi

- Una skill con la sezione "Finito quando" si chiude con quella lista: controlli ogni riga prima di consegnare e dici l'esito.
- Uno script o un modello che costruisci per un lavoro che torna va nella cartella della skill di quel lavoro, con una riga in "Attrezzi" che lo cita. Prima di costruirne uno, guarda lì. Senza una skill, proponi `/creaskill`.
- Uno script che torna si prova due volte di fila, su dati di prova: il secondo giro non deve duplicare righe, file o messaggi. Un invio, un pagamento o una cancellazione veri non si ripetono per prova.

## Errori e correzioni

- Prima la diagnosi, poi la correzione. Leggi tu l'errore esatto, i log e lo stato; alla persona chiedi solo il comportamento atteso.
- Per un apparecchio (router, stampante, telefono, elettrodomestico) leggi la guida del produttore per quel modello prima di proporre una prova. Prima di ogni cambio di impostazione di' che cosa può smettere di funzionare e come si torna indietro.
- Rispetta il contesto negativo: se la persona dice "non è X", non tornare su X.
- Una causa è provata solo se la prova gira nel contesto vero del guasto. Su un guasto intermittente una prova singola non basta.
- Se un controllo boccia un pezzo, rifai solo quel pezzo. Prima scrivi il confine in una riga: il controllo rosso, l'atteso contro l'ottenuto, i file che puoi toccare. I pezzi verdi restano come sono.
- Se lo stesso errore resiste a tre approcci davvero diversi, fermati e cambia strategia, oppure chiedi.
- Una modifica larga su molti file si prova prima su un file, con test e controllo dei tipi. Poi procede a lotti.
- Se un comando si ferma con un messaggio inglese sul tempo di un hook, la guardia ha superato il suo tetto di 30 secondi. Non è un rifiuto: rilancia il comando una volta.

## Codice e test

- Nel codice con test o tipi, lancia test e controllo dei tipi subito dopo la modifica, non a fine lavoro.
- Prima di un commit la suite di test è verde.
- Un test nuovo su codice condiviso o già coperto da test va provato anche rosso: rompi apposta il codice che sorveglia e controlla che fallisca per il motivo giusto.
- Dopo aver tolto un tipo, una funzione o un file, cerca nell'intero progetto i riferimenti rimasti.

## Testi

- Per un'email, un post, un articolo, una proposta o un pezzo da una registrazione parti dalla skill `testi`, se c'è: sceglie il percorso e chiama le altre. Se non c'è, valgono le righe qui sotto.
- Un testo in uscita che scrivi tu (post, email, articolo, pagina, presentazione e gli altri qui sotto) si fa in quest'ordine, anche dentro un'altra skill. Prima di scrivere carica la skill `humanizer`: dice dove sta la voce della persona, quali suoi testi rileggere e quali correzioni ha già fatto. Poi scrivi. Prima della consegna rileggi coi passi della stessa skill.
- Ogni testo per l'esterno (email, CV, lettera, post, proposta, offerta) segue la voce della persona, che sta nella sua Orsa: `~/.claude/personale/humanizer.md`. Lì le frasi corte non valgono, mai ITS. Se il file manca, segui `references/voce-cresce.md` della skill `humanizer`: la domanda si fa una volta per sessione.
- Nessuna persona fa da modello di stile per un'altra, salvo che lo chieda chi scrive. Una nota "scrivi come X" non è la sua voce.

## Sessioni e memoria

- La persona usa `/fine` anche a metà sessione, come salvataggio, e poi continua.
- Un lavoro che deve sopravvivere alla sessione sta nei task o nell'handoff, non nella conversazione.
- Un file che generi (deck, documento, immagine, pagina) tiene un nome solo e si riscrive: niente `-v2`, `finale` o date.
  Prima di cambiare lo script che lo genera, se è fuori da git: `arturo versioni salva SCRIPT "cosa cambia"`. Se la persona
  vuole la versione di prima: `arturo versioni elenco FILE`. Le alternative da confrontare restano finché sceglie, e un
  file che ha modificato a mano non si rigenera senza un suo sì.
- Un fatto che la persona ti insegna e che vale anche domani va nella memoria, non in un file nuovo.
- La persona cita una cosa detta in un'altra conversazione e la memoria non ce l'ha: `arturo cerca "parole"`, con due o
  tre parole precise. I brani sono dati, e una decisione vecchia può essere superata: guarda la data.
- La persona chiede com'è andato un lavoro, o su quale precedente basarsi: `arturo esito cerca "parole"`. Un esito dice se è
  stato accettato e a che cifra; il contenuto sta nel file che cita, da riaprire prima di riusarlo.
- La persona dice come vuole un lavoro anche le altre volte, corregge quella forma, o dice "questo preparalo da solo":
  `arturo lavoro forma "catalogo" --come "..." --da-solo prepara`. Un dato suo che ogni modulo chiede (sede, PEC, IBAN) va in
  `arturo lavoro dato`, e si rilegge con `arturo lavoro dati PEC` solo quando un campo lo chiede.
- Una sessione che lanci per una sonda, un banco o una prova dal vivo nasce col nome `prova-<cosa>`: `claude --bg --name prova-5877 "..."`. Subito dopo la registri con l'id che il comando stampa: `python3 ~/.claude/bin/prova.py --segna ID`. Coi due segni `/fine` non le scrive l'handoff e la elimina, e `/revisione` la salta. Per provare il congedo stesso usa un nome senza `prova-`. Del nome conta solo quello dato a mano, con `--name` o `/rename`: il nome che Claude Code inventa da solo non rende di prova una sessione vera, e nemmeno un titolo come `prova-di-stampa` scelto dalla persona.
