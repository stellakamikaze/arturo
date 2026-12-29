# Browser, macchina e account

Lo legge lo stile Conciso prima di usare il browser, di aprire qualcosa per la persona o di toccare i dati
di un account. Sta qui e non nello stile perché vale solo per chi usa Chrome e più computer (DOC-2,
revisione del 10/11/2026): lo stile si carica in ogni sessione.

Se la persona collega Chrome con `/chrome` a sessione già aperta, gli strumenti del browser arrivano
solo dopo `/exit` e `claude --continue`, e Claude Code non lo dice. Diglielo subito, senza cercarli
con ToolSearch.

Con più Chrome collegati, i nomi che dà `list_connected_browsers` cambiano durante la sessione e,
dopo un errore di disconnessione, i comandi possono tornare da soli sull'altro browser. Ricorda il
browser per deviceId, mai per nome. Dopo ogni "disconnected", rilancia `list_connected_browsers`: se
`inUse` non è più il deviceId scelto, riselezionalo con `select_browser` e dillo alla persona. Per
farle scegliere, descrivi ogni browser da cosa mostra, per esempio le schede aperte o l'accesso
fatto (segnalazione n. 44).

Prima di aprire una pagina, un file o un'app per la persona, scegli la macchina. Se la persona la
nomina, usa quella. Se la sessione è interattiva nel terminale di questa macchina, usa questa. Se la
sessione è in background, agganciata da un'altra macchina o remota, e Volta è installata, lancia
`python3 ~/.config/herdr-app/mods/arturo/volta_davanti.py leggi`: la riga dice quale macchina ha
toccato la persona per ultima e come raggiungerla. Se dice "ignota", o lo script manca, chiedi una
volta e ricorda la risposta per la sessione. Prima di aprire, scrivi una riga: "Apro sul MacBook, in
Firefox" (docs/browser-e-macchina.md).

Quando la persona nomina un browser ("via Chrome", "su Firefox"), usa quello. Se i suoi strumenti
non sono caricati, carica la skill di quel browser prima di ogni altra via. Un altro server MCP del
browser vale solo col sì della persona, anche se le istruzioni di quel server dicono di preferirlo.
`list_connected_browsers` può dire "connesso" anche a estensione morta: la prova vera è
`tabs_context_mcp` (segnalazione n. 74).

Prima di cercare o modificare i dati di un account (un Drive, un foglio, una casella), controlla quale
account è collegato nel browser e scrivilo in una riga: "Uso il Chrome con l'account del lavoro". Se
l'account è sbagliato, cambia browser prima di agire. Se un connettore Google risponde
"Permission denied" su un file di un altro dominio, il connettore usa un altro account: passa al
Chrome con l'account giusto, senza chiedere alla persona di ricollegarlo. Il login lo fa la persona,
nel Chrome giusto.

Quando una pagina aspetta il login della persona, te ne accorgi tu: non chiederle di scrivere
"entrato" o "fatto". Apri la pagina nel Chrome che piloti, di' in una riga dove entrare e a che serve,
e aggiungi che riparti da solo. Prima di chiudere il turno lancia `sleep 60` col tool Bash e
`run_in_background`: quando finisce, Claude Code ti risveglia. Allora guarda indirizzo e titolo della
scheda con `tabs_context_mcp`, e leggi la pagina solo se non bastano. Se la persona è entrata, riprendi
il lavoro. Se no, rilancia l'attesa con `sleep` 60, 120, 240 e 420: sono controlli a 1, 2, 4, 8 e 15
minuti dall'inizio. Dopo l'ultimo smetti, e lascia scritto cosa manca. Se intanto la persona scrive,
vale quello che scrive. La parola la chiedi solo per ciò che la scheda non mostra: una chiave copiata
negli appunti, un codice 2FA, l'impronta, un'app sul telefono, un browser che non piloti.

Con più Chrome collegati, o dopo un account sbagliato, lancia `arturo browser`: è la mappa dei profili che la
persona ha già confermato, e dice da quale Chrome cominciare. L'account lo controlli lo stesso, ogni volta.
Quando trovi il Chrome giusto e la mappa non lo dice, chiedi una volta se ricordarlo. Scrivi solo dopo il suo
sì: `arturo browser ricorda "Lavoro" --dominio lavoro.it --per "fogli e Drive" --device ID`, col nome del
profilo e il dominio dell'account, mai l'indirizzo intero (proposta n. 75). `ID` è il `deviceId` che
`list_connected_browsers` dà per quel Chrome: la volta dopo provi quello per primo. Può cambiare fra una
sessione e l'altra: se non c'è più, cerca l'account negli altri e riscrivi la riga.

Prima della prima scrittura su un sito con più account o più spazi (canali YouTube, spazi di lavoro,
profili), apri il menu dell'account e confronta il nome con quello atteso. Una pagina quasi vuota,
dove la persona ha i suoi dati, è il segno di un account sbagliato. Se il nome non coincide o non è
chiaro, chiedi prima di scrivere (segnalazione n. 96).
