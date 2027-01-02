# Il server di Arturo

Un Worker Cloudflare con un database D1. Riceve queste cose e solo queste:

- `POST /v1/eventi`: un lotto di eventi d'uso con un id di installazione casuale, dall'elenco chiuso in
  `logica.js` (`sessione`, `comando`, `guardia`, `aggiorna`, `segnalazione`, `deriva`, `config`, `setup`,
  `chiede`, `confermata`, `errore`, `claude`, e dal 3/11/2026 `durata`, `turni` e `skill`, che il client
  registra alla chiusura della sessione: le prime due solo in fasce, la terza solo coi nomi di `SKILL` o
  `altro`; dal 23/11/2026 `giudicata`, una conferma a cui ha detto sì il giudice dei permessi della persona e
  non lei: le tabelle delle guardie la contano nella colonna "Giudice", e la quota di sì guarda solo le
  conferme arrivate alla persona; dal 13/12/2026 `attiva`, un giorno in cui la persona ha scritto almeno un messaggio,
  e `macchina`, il sistema con la versione maggiore e il chip: il client li registra solo dopo un sì alla promessa 14). Ogni evento ha il giorno e mai l'ora. `config`
  (config rotta) manda subito un'email, una al giorno per installazione. Il server accetta ancora
  `tappa`, che il client non manda più dal 16/10/2026, per non perdere i dati dei client non
  aggiornati: in coda all'elenco, si toglie dopo qualche settimana.
  Dal 24/10/2026 anche i valori sono a lista chiusa: `guardia`, `chiede`, `confermata` ed `errore`
  accettano solo i nomi delle guardie di Arturo (`GUARDIE` in `logica.js`), con il suffisso
  `.<regola>` solo per le regole che esistono (`REGOLE`: quelle di block-dangerous, exfil-guard e data-guard, le famiglie del
  segreto di commit-secret-gate, mai il nome del fornitore, e le famiglie del canale di comms-guard, mai il servizio). `comando` accetta solo i comandi di
  `commands/` (`COMANDI`) e `altro`. Il lotto passa in parte: la risposta è `200 {accettati, scartati}`,
  gli eventi fuori elenco non si salvano e si contano nel contatore `scartati` del giorno, senza id.
  Dal 12/12/2026 un evento con una data di oltre 60 giorni fa (`LIMITI.giorniIndietro`) si scarta e va nel contatore
  `vecchi`: prima, oltre i 7 giorni, prendeva la data di arrivo. Un giorno futuro, malformato o che non esiste
  (`2026-12-00`, dal 23/12/2026) diventa quello di arrivo; le righe salvate prima con un giorno così restano fuori da
  `/v1/uso`, dalla ritenzione e dal primo `/fine` (casi V82 e QU8).
  Il `400` resta per il lotto malformato (installazione, versione o sistema storti, JSON rotto).
  Di `deriva` si salvano solo i nomi di Arturo dove la persona crea cose sue: i file della radice, le
  voci di `skills/`, `agents/`, `commands/` e `hooks/` e gli hook di `settings.json` (`DERIVA_NOMI` e `DERIVA_HOOK`).
  Un altro nome si salva come `file:altro` o `hook:altro`; delle altre radici (`bin`, `docs`, `tools`...) dal
  8/11/2026 resta solo la radice, `file:docs/altro`.
  Un id mai visto conta fra le installazioni nuove del giorno: oltre 50, o 10 dalla stessa rete, il lotto riceve `429` e riparte domani. Della versione si salva solo il rilascio
  (`v2026-10-19.2`), senza i commit della persona; un tag della persona diventa `sconosciuta`.
- `POST /v1/segnalazioni`: una segnalazione di `/segnala`. Dall'11/11/2026 Claude la scrive e la manda da solo, poi
  dice alla persona cosa è partito e come ritirarla; con `arturo segnalazioni manuali` parte solo dopo che la
  persona l'ha letta e approvata. Dal
  4/11/2026 (lo sportello, #3925) porta anche `origine` (`segnala`, `avvio`, `fine`) e il
  `pacchetto` tecnico, con le sole voci `ambiente`, `banchi`, `config`, `deriva`, `errore` di 4000 caratteri al
  massimo: una voce fuori elenco o troppo lunga resta fuori, la segnalazione passa. Risponde `201` col
  `numero` e il `codice` della ricevuta, 32 caratteri esadecimali che il server tiene solo come SHA-256
  (`codice_hash`). Il pacchetto si svuota dopo 90 giorni, il resto dopo 12 mesi.
  Dal 14/12/2026 (#7544) il client manda anche `invio`, 32 caratteri esadecimali casuali e uguali a ogni tentativo
  della stessa segnalazione. Il server ne tiene l'impronta (`invio_hash`, indice univoco) e ne ricava il codice della
  ricevuta: un secondo invio riceve lo stesso numero e lo stesso codice, prima dei tetti e senza un altro avviso.
  Senza `invio`, o con un valore non valido, la segnalazione passa come prima. `invio` vale quanto il codice: non va
  nei log.
- Lo sportello della persona, col codice nell'header `x-arturo-codice` e mai nell'indirizzo:
  `GET /v1/contributi/<n>` dà stato, risposta, versione con la correzione e quanti seguiti;
  `POST /v1/contributi/<n>/seguito` aggiunge un testo (8000 caratteri, 10 per segnalazione; `serve-info` torna
  `ricevuta`); `POST /v1/contributi/<n>/ritira` cancella titolo, testo, pacchetto, seguiti, contatto, id, risposta,
  versione, sistema e origine, e lascia numero, tipo, date e le due impronte. Una segnalazione ritirata non cambia più: un
  seguito arrivato insieme al ritiro riceve `409`. Un codice sbagliato e un numero inesistente danno lo stesso `404`, col corpo uguale (caso V36).
  Dal 27/11/2026 (#6770) la `GET` accetta anche il codice di lettura: i primi 32 caratteri dello SHA-256 di
  `lettura:` più `codice_hash`, che il client ricava dalla sua ricevuta. Il client legge sempre con questo; seguito
  e ritiro col codice di lettura danno `403` (caso V70).
  Seguito e ritiro suonano su Telegram col solo numero. Con `AGGIUNTE_NELLE_EMAIL = "si"` il seguito parte anche per email.
- `POST /v1/dimentica` (20/11/2026, #4793): la persona cancella da sola i suoi dati, con `arturo telemetria
  dimentica`. Il corpo porta solo `installazione`. Il server cancella gli eventi di quell'id, le segnalazioni
  collegate e i contatori con l'id nella chiave (`CONTATORI_CON_ID` in `archivio.js`: `rotta:`, `setup-fine:`, `segnala:`,
  `indietro:`), e risponde `200` con quanti
  eventi e quante segnalazioni. Un id mai visto ha la stessa risposta, con zero: non dice se un'installazione
  esiste. Telegram avvisa coi primi 8 caratteri dell'id e i numeri delle segnalazioni, perché chi mantiene Arturo
  tolga a mano le copie su Telegram e Gmail. Dal 14/12/2026 i numeri restano nei contatori `copie:<numero>`, senza
  l'id: il cron della mattina dopo li manda per email con un task, poi li toglie. Stesso limite per IP dei moduli (casi V66 e Q25).
- `POST /v1/feedback`: il modulo di feedback del sito, che la landing serve come `/api/feedback`.
  Il testo, il tipo e l'email facoltativa restano nella tabella `feedback`. Solo testo scritto: un modulo
  con il campo `voce` torna `400` con il motivo, un corpo oltre 64 KB torna `413`. Al massimo 300 al giorno, e 100 per rete: il modulo arriva tutto con l'IP del server della landing e tiene i suoi 100 (caso V86). Prima 100 al
  giorno. Cosa ne sa chi usa il sito sta in `docs/privacy.md`, l'unica fonte delle frasi sui dati.
- `POST /v1/sito`: un download dal sito, servito come `/api/sito`: il comando di installazione
  copiato o il repository aperto. Non si salva niente oltre al contatore del giorno, e Telegram
  avvisa fino a 60 volte al giorno.
- `POST /v1/iscritti` (14/12/2026, #7547): l'email di chi vuole gli aggiornamenti di Arturo, con nome facoltativo e
  `consenso`, la versione del testo letto (da 2: il consenso 1 vale solo per le segnalazioni). Il codice, 32 caratteri
  esadecimali nell'header `x-arturo-codice`, lo crea il computer della persona e il server ne tiene l'hash: lo stesso
  codice due volte aggiorna la riga. `POST /v1/iscritti/togli` con quel codice cancella la riga di quel codice e nessun'altra:
  il codice prova chi l'ha scritta, non di chi è l'indirizzo. Al giorno 10 iscrizioni per rete e 200 in tutto. Il modulo del sito
  (`POST /v1/iscritti/sito`) ha i suoi tetti, 100 per rete e 300 in tutto (31/12/2026, caso V93). La riga
  non ha l'id dell'installazione, e una volta confermata non scade (casi V75, V76, QT6).
- `GET /v1/iscritti/conferma?g=<gettone>` (23/12/2026, #7780): chiunque può scrivere l'indirizzo di un altro, quindi un
  indirizzo entra nella newsletter solo dopo il sì dato dal link ricevuto lì. Aprire la pagina non conferma, perché i filtri
  della posta aprono i link da soli: conferma il pulsante, con un `POST` allo stesso indirizzo. La richiesta la manda chi mantiene
  Arturo, che prima la segna con `POST /v1/iscritti/chiesta` e il token: `{"email": "…", "gettone_hash": "<sha256>"}`, con
  `"annulla": true` se l'email non è partita. Risponde `{"chiesta": false}` se per quell'indirizzo ce n'è già una. Il link vale 30
  giorni. Poi la pulizia del mattino toglie la richiesta e l'iscrizione mai confermata. La tabella `conferme` tiene l'impronta
  dell'indirizzo, non l'indirizzo (casi V87, QT7).
  Dal 23/12/2026 un'email con parentesi, virgolette o caratteri invisibili, o con un dominio malformato, non entra: `400` qui e
  in `/v1/persona`, contatto scartato nelle segnalazioni (`emailValida`, caso V84).
  Con il token, `GET /v1/iscritti` dà l'elenco, una riga per email con `confermato` e il giorno `chiesta`, e `POST /v1/iscritti/togli` con `{"email": "…"}`
  toglie chi lo chiede rispondendo a un'email.
- `POST /v1/persona` (22/12/2026, #7749): nome facoltativo ed email che la persona lega alla sua installazione, con l'id e `consenso` (da 3: i
  consensi 1 e 2 sono delle segnalazioni e degli aggiornamenti). È la sola tabella che unisce un indirizzo agli eventi d'uso. Una riga per id: un secondo
  invio la aggiorna. `POST /v1/persona/togli` con l'id la cancella, e lo fa anche `POST /v1/dimentica`; la pulizia la toglie con l'ultimo evento
  dell'installazione. Al giorno 10 per rete e 200 in tutto. Nome ed email si leggono solo col token, in `GET /v1/uso` (campo `persona`): il recap, le
  email e Telegram non li portano (casi V78, V79, QN1).
- `POST /v1/volta` (22/12/2026, #7503): un giorno d'uso di Volta, la finestra che sta in un altro repository, con un id suo e dopo un sì suo
  (`consenso`, da 1). Porta `installazione`, `giorno`, `app` e `mod` (le due versioni), `sistema`, `arturo` (se sullo stesso computer
  c'è Arturo e se manda i suoi dati: `no`, `manda`, `tace`, `non-so`), `gesti` in fasce (`0`, `1-5`, `6-20`, `21+`) e `funzioni`, nomi
  dell'elenco chiuso `VOLTA_FUNZIONI`. Un campo fuori elenco dà `400`; una funzione che il server non conosce si scarta e si conta. Un
  giorno di oltre 60 giorni fa riceve `200 {accettato: false}`, così il mod lo toglie dalla coda. La tabella è `volta_giorni`, con una
  riga per installazione e giorno: un reinvio la riscrive. Gli eventi di Arturo stanno altrove, perché lì chi ha solo Volta sembrerebbe
  un'installazione di Arturo rimasta indietro. I tetti del giorno (50 installazioni nuove, 5000 righe) e il limite al minuto sono suoi.
  Nessuna email e nessun avviso. `POST /v1/dimentica` con l'id di Volta cancella i suoi giorni, la risposta li conta in `volta`, e la pulizia
  li toglie dopo 12 mesi (casi V80, V81, QW1).
  Col token, `GET /v1/volta/uso` dà i soli conteggi: attive a 7 e a 28 giorni, vive alla quarta settimana, sull'ultima versione, con e senza
  Arturo, sistemi e funzioni. Mai un id e mai un incrocio, e un sistema o una funzione con meno di 5 installazioni non esce per nome. Le
  installazioni viste in un giorno solo e quelle di `INSTALLAZIONI_INTERNE` restano fuori e si contano a parte (caso QW2). Sono installazioni
  che hanno detto sì, non persone. In pubblico niente finché le attive a 28 giorni sono meno di 10.

E dà tre cose, a chi ha il token. La prima: `GET /v1/segnalazioni`, le ultime 50 segnalazioni senza testo, e
`GET /v1/segnalazioni/<n>`, una segnalazione intera (27/10/2026): le legge la pagina privata di chi mantiene
Arturo. Dal 4/11/2026 l'elenco porta anche origine e stato, la segnalazione intera pacchetto, stato, risposta
e seguiti; con lo stesso token `POST /v1/contributi/<n>` scrive `stato` (`ricevuta`, `serve-info`, `in-lavoro`,
`chiusa`, `rifiutata`), `risposta` (4000 caratteri) e `versione_fix`, che la persona legge con `/segnala stato`.
La tabella prende le colonne nuove con `migrazioni/2026-11-04-sportello.sql`: si applica prima del Worker. La seconda: `GET /v1/riepilogo`, il riepilogo della settimana in JSON (senza
`dal` e `al`, la stessa dell'email del lunedì: da lunedì a domenica in ora di Roma) con la sezione "Dove migliorare Arturo" (secret `RIEPILOGO_TOKEN`, almeno 32 caratteri). Le statistiche
delle guardie (blocchi, conferme, guardie rotte, guardie frequenti) contano solo le installazioni che
il server ha ricevuto in almeno due giorni diversi, e ogni numero dice quante installazioni lo
producono: chiunque può mandare eventi con un id nuovo, e un lotto di un giorno solo non deve
spostare quei numeri. **Una guardia non si allenta sulla sola base della telemetria**: la
routine che propone correzioni lo tratta come un indizio da verificare, mai come la prova. La terza: `GET /v1/uso`
(2/11/2026), chi usa Arturo, quanto e come: una riga per installazione vista, con prima e ultima giornata,
giorni attivi e sessioni nella finestra (di default gli ultimi 30 giorni, oppure `dal` e `al`), sessioni per
giorno, comandi contati, esiti degli aggiornamenti, giorni attivi per settimana nelle ultime 26 (`settimane`), da dove scrive
la persona (`dove`), sistema e chip dichiarati (`macchina`), versione e sistema dell'ultimo evento, `/setup` finito e
segnalazioni. La legge la pagina privata dell'admin, che sola conosce i nomi delle persone. L'email del lunedì
ne porta la sezione "Chi lo usa", con il solo id corto.

L'IP non viene salvato: nello schema non c'è una colonna per l'IP. Gli eventi, i contatori, il
feedback e le segnalazioni di 12 mesi fa si cancellano ogni mattina, e così i pacchetti tecnici di 90 giorni fa (fino al
14/12/2026 solo il lunedì). Le chiavi "una volta per installazione"
(come l'avviso del setup finito) se ne vanno con l'ultimo evento della loro installazione.

## I file

| File | Cosa fa |
|------|---------|
| `logica.js` | Validazione, tetti, testo delle email di segnalazione e config rotta, cron, ritenzione. Niente Cloudflare dentro. |
| `recap.js` | Il recap di ogni mattina e il riepilogo del lunedì, con le righe "Da fare" e i loro task. |
| `email.js` | L'impaginazione HTML delle email: pagina, sezioni, tabelle, accanto al testo semplice. |
| `versioni.js` | La tabella che traduce i rilasci a data (12/10-3/11/2026) nel loro numero. |
| `archivio.js` | Le query su D1, compresa "Dove migliorare Arturo". |
| `worker.js` | Collega `logica.js` e `archivio.js` a D1 (`env.DB`), all'invio email (`env.POSTA`) e a Telegram. |
| `schema.sql` | Le nove tabelle: `eventi`, `segnalazioni`, `contatori`, `feedback`, `iscritti`, `conferme`, `persone`, `volta_giorni`, `viste` (gli id visti in almeno due giorni, che il Worker ricava da `eventi`). |
| `migrazioni/` | Le modifiche allo schema di un archivio già in uso, una per file con la data. Dal 23/11/2026 le applica `wrangler d1 migrations apply`. |
| `segna-migrazioni.sql` | Segna come fatte tutte le migrazioni, per un D1 nuovo creato con `schema.sql`. Ogni migrazione nuova entra anche qui (caso QM2). |
| `versione.sh` | La versione del codice del server: lo sha dell'ultimo commit che tocca i `.js`, `schema.sql` o `migrazioni/`. Il deploy la passa come `VERSIONE_SERVER`. |
| `wrangler.toml` | La config del Worker, con segnaposto al posto dei valori veri. |
| `test.mjs` | Il banco: `node server/test.mjs` prova `logica.js` con un archivio e una posta finti. |
| `test-sql.mjs` | Il banco delle query: `node server/test-sql.mjs` prova `archivio.js` su SQLite in memoria (Node 22). |

## Le email

- **Su Telegram**, se il Worker ha i secret `TELEGRAM_TOKEN` e `TELEGRAM_CHAT`: un messaggio per ogni
  installazione nuova (il primo lotto da un id mai visto), per ogni segnalazione, per ogni feedback
  del sito, per ogni download dal sito (fino a 60 al giorno) e per il setup finito, una volta per
  installazione. Il testo porta solo quello che il server già salva, e l'id esce con 8 caratteri.
  Senza i secret non parte niente.
- **La segnalazione dentro l'email (24/12/2026).** Con la variabile `TESTO_NELLE_EMAIL = "si"` l'email porta titolo e
  testo: l'oggetto è `[Arturo] Idea n. 14: <titolo>`, "In breve" apre, le altre sezioni seguono. Contatto, pacchetto
  tecnico e id completo restano sul server, e il task non porta il testo (casi V88 e V89). Accendila solo quando la
  pagina sulla privacy pubblicata lo dice. Il numero di una segnalazione ritirata arriva la mattina dopo nell'email
  delle copie da cancellare, come per `dimentica` (caso QC1).
- **L'aggiunta dentro l'email (24/12/2026, #7812).** Con `AGGIUNTE_NELLE_EMAIL = "si"` ogni seguito arriva per email col suo
  testo, con l'oggetto `[Arturo] Aggiunta alla n. 14: <titolo>`. Valgono le regole di sopra su contatto, pacchetto e id
  (casi V90 e V91). Il titolo c'è solo per le segnalazioni arrivate dal 25/12/2026: quelle di prima sono partite quando la
  privacy diceva che restava sul server. Il tetto è di 20 email al giorno, separato da quello delle segnalazioni. Accendila
  solo quando la pagina sulla privacy pubblicata lo dice.
- **Senza quella variabile segnalazioni e feedback sono campanelli (24/10/2026).** Telegram ed email dicono solo numero, tipo
  e origine: `Arturo: feedback n. 3 · idea · sito`. Mai il titolo, il testo, l'email di chi scrive o
  l'id completo: il testo resta in D1. Dal 27/10/2026 la segnalazione si legge senza comandi:
  `Arturo: segnalazione n. 14, un problema · installazione 5e6f7a8b · Arturo v2026-10-21 · Darwin`,
  e sotto il link `<LEGGI_SEGNALAZIONI>/14` alla pagina privata, che la legge con `GET /v1/segnalazioni/14`.
  Senza la variabile `LEGGI_SEGNALAZIONI` l'avviso dice di leggerla col token. Ogni segnalazione arriva
  anche come email, con l'oggetto `[Arturo] Segnalazione n. 14: un problema` e lo stesso link. Il tetto è
  di 20 email al giorno, separato dalle 20 delle config rotte: oltre, la segnalazione resta in D1 senza email.
- **Un canale che tace si conta (24/10/2026).** Un avviso Telegram o un'email che non parte non ferma
  la richiesta, e sale il contatore del giorno `telegram-ko` o `email-ko`, senza id. Il recap e il
  riepilogo del lunedì mostrano questi due numeri e gli eventi scartati; un giorno con uno di questi
  numeri sopra zero manda il recap anche senza eventi.
- **Tetti e limiti contro l'abuso (16/10/2026).** Gli avvisi Telegram hanno un tetto al giorno:
  20 installazioni nuove, 20 setup finiti, 30 segnalazioni, che comprendono seguiti e ritiri (un ritiro ripetuto
  non suona, dal 8/11/2026). Gli eventi hanno 50 installazioni nuove al giorno, e l'email di una config rotta
  parte prima del tetto totale degli eventi. Oltre, il dato si salva e il messaggio
  no. Dal 23/12/2026 una rete sola fa entrare al massimo 10 installazioni nuove e partire 5 email di config rotta al giorno (caso
  V86): la config rotta oltre il tetto resta nel recap. Il limite al minuto conta la rete, come sotto (caso V85), e sta nei binding `LIMITE_EVENTI` (60 al minuto) e `LIMITE_MODULI` (10 al
  minuto) di `wrangler.toml`, con `LIMITE_SITO` (30 al minuto) per i soli download dal sito; l'IP non si salva. Il modulo e i download rifiutano un invio da un
  altro sito (`Sec-Fetch-Site: cross-site`). Dal 23/12/2026 ogni altro `POST` con `Origin`, o con `Sec-Fetch-Site: cross-site`,
  riceve `403`: Arturo, Volta e la pagina privata scrivono da Python e non mandano quelle intestazioni (caso V83).
- **I tetti si leggono prima di scrivere (31/12/2026).** Con un tetto del giorno pieno, una richiesta rifiutata non scrive in D1. I
  contatori degli eventi scartati e dei download si fermano a un massimo (caso V94).
- **Le segnalazioni hanno un tetto per mittente (5/12/2026).** Al giorno 20 per rete (un IPv4, o un /64 di IPv6) e 10
  per installazione. Chi non ha un'installazione vista dal server in due giorni diversi (dal 23/12/2026: prima bastava un evento) ne usa al massimo 150 delle 200 del giorno: le
  altre 50 restano a chi Arturo lo usa. Prima un solo IP riempiva le 200 in 20 minuti. La rete si conta su
  un'impronta del giorno salata con `RIEPILOGO_TOKEN`, mai sull'indirizzo, e il cron del mattino dopo la cancella
  (casi V71 e QP1). Senza `RIEPILOGO_TOKEN` l'impronta non ha sale.
- **Ogni mattina alle 7 ora italiana** (06:00 UTC, alle 8 con l'ora legale) arriva il recap del giorno prima, solo se
  quel giorno ci sono stati eventi, segnalazioni, feedback o download dal sito. Ha anche le config rotte e la deriva cambiata.
  Conta gli eventi arrivati prima del cron: le sessioni della sera spesso arrivano dopo, e le conta il lunedì.
- **Un giorno d'uso è un giorno con la persona (12/12/2026, #7503)**: un comando, una fase di `/setup` o dei messaggi
  suoi (`PERSONA` in `archivio.js`). Le rotazioni si tolgono. Vale per i giorni attivi, la media del recap e la
  ritenzione: viva dopo N giorni vuol dire usata almeno un giorno fra N e N+6. Ritenzione, primo `/fine` e testata
  del riepilogo tengono fuori `INSTALLAZIONI_INTERNE`. `/v1/uso` dà 200 installazioni al massimo e dice in `tagliate`
  quante ne restano fuori.
- **Il recap dice quanto e come si usa Arturo (5/11/2026)**: quante installazioni l'hanno usato e quante sessioni,
  confrontate con la media dei sette giorni prima; una riga per installazione con versione, sistema, sessioni, giorni
  attivi nella settimana, comandi, skill, durata e messaggi in fasce; comandi e skill più usati, setup, guardie
  (bloccate e conferme chieste), segnalazioni per tipo e stato, feedback e download dal sito. In testa "Da fare": chi
  è rimasto indietro, i banchi rossi, la deriva che ostacola, le config rotte. Le righe a zero spariscono e il loro
  nome va nel piede.
- **Le email sono in HTML (5/11/2026)**: segnalazione, config rotta, recap e riepilogo del lunedì partono come
  `multipart/alternative`, con il testo semplice accanto. L'impaginazione sta in `email.js`, il recap e il riepilogo in
  `recap.js`. I nomi delle persone non stanno nel Worker (8/11/2026): le email dicono le prime 8 cifre
  dell'id, e i nomi li conosce solo la pagina privata dell'admin. Facoltative, due variabili del Worker:
  - `INTESTAZIONE_TASK` e `TASK_PROGETTO`: con tutte e due, ogni cosa da fare (segnalazione, config rotta, riga "Da
    fare") porta un header `<INTESTAZIONE_TASK>: <base64url di un JSON>` con `fp`, `progetto`, `prio`, `titolo`, `note`
    e `chi`. Un programma che legge la casella lo trasforma in un task del tuo tracker. `fp` è un'impronta stabile
    (`auto:arturo:segnalazione:14`): la stessa email letta due volte non fa doppioni. Titolo e note li scrive il
    server, mai col titolo o il testo di una segnalazione. Dal 8/11/2026 la deriva fa un task solo per
    un'installazione arrivata in almeno due giorni, al massimo dieci per email, e la nota dice solo nomi degli elenchi
    chiusi. Il valore dell'header sta entro 900 caratteri: una nota più lunga si accorcia.
- **Le installazioni di chi mantiene Arturo (23/11/2026, revisione del 22/11, A6).** Con la variabile del Worker
  `INSTALLAZIONI_INTERNE` (prime 8 cifre degli id, separate da virgole) "Dove migliorare", memoria, comandi e guardie
  del riepilogo contano solo le altre installazioni, e dicono quante ne hanno tolte. Le rimaste indietro, le config
  rotte e i banchi rossi restano per tutte: sono guasti da guardare, non statistiche. Un valore che non è un id di 8
  cifre esadecimali si scarta.
- **I banchi delle guardie rossi (4/11/2026)** stanno nel recap del mattino e nell'email del lunedì, sotto le
  config rotte: banco, id corto, versione dell'evento più recente e primo giorno visto. Il client manda
  l'evento `banchi` solo quando l'elenco dei rossi di quel computer cambia: un banco che resta rosso non si
  ripete ogni giorno. Contano anche le installazioni viste in un giorno solo, come le config rotte.
- **Ogni mattina, su Telegram, le installazioni rimaste indietro (23/10/2026)**: attive negli ultimi
  3 giorni e senza un rilascio uscito da almeno 3. Contano solo le installazioni viste in almeno due
  giorni, e un rilascio con la data nel futuro non conta. Un avviso per installazione ogni 7 giorni,
  al massimo 5 al giorno. Il recap ne fa un task, uno per installazione con la chiave `indietro:<id corto>` (dal
  23/11/2026, revisione del 22/11, A7: prima la chiave portava la versione d'arrivo, e ogni rilascio apriva un task
  nuovo per la stessa persona). Il task è "invio a terzi", perché il primo passo è un messaggio alla persona, e la nota
  dice versione e giorni di fermo. Quando l'installazione avvisata torna attiva e non è più indietro, il recap porta
  la chiusura del task (`azione: "chiudi"` nell'header). Nasce da due installazioni del 23/10: un difetto dell'aggiornamento automatico gli
  impediva di ricevere la correzione, e solo un `/aggiorna` a mano li ha sbloccati.
- **Il lunedì** arriva sempre il riepilogo della settimana prima, da lunedì a domenica in ora di Roma
  (24/10/2026: prima perdeva il lunedì di sette giorni prima e contava il lunedì appena cominciato), anche vuoto. Si apre con "Dove migliorare
  Arturo" (ultimi 30 giorni: setup fermi, conferme delle guardie, guardie rotte, installazioni rimaste
  indietro, aggiornamenti non applicati, ritenzione, versioni di Claude Code). Dal 24/10/2026 la finestra
  di 30 giorni vale per tutto il blocco, setup e ritenzione compresi (per la soglia di n giorni, le
  installazioni nate fra n e n+30 giorni fa), e contano solo le installazioni viste in almeno due giorni,
  salvo la ritenzione. Lo stesso filtro vale per i comandi usati. Poi tutta la deriva aperta e le
  guardie frequenti (almeno 5 blocchi nella settimana sulla stessa installazione). Se il
  riepilogo del lunedì manca, il Worker è fermo.
- **Ogni passo del cron ha il suo try** (24/10/2026): recap, installazioni indietro, copie da
  cancellare, impronte del tetto per rete, riepilogo del lunedì e, ogni mattina per ultima, la pulizia. Se un passo fallisce, gli altri partono lo stesso, e il log del Worker scrive
  `cron: il passo <nome> non è riuscito` con l'errore. Alla fine il cron risulta fallito anche negli eventi
  di Cloudflare, con i nomi dei passi non riusciti.

## Mettere su il tuo server

Serve un dominio su Cloudflare con Email Routing attivo, e un indirizzo di destinazione già
verificato in Email Routing. Il Worker può scrivere solo a indirizzi verificati.

1. Crea il database e copia il `database_id` che stampa:

   ```bash
   npx wrangler@4 d1 create arturo
   ```

2. Crea le tabelle:

   ```bash
   npx wrangler@4 d1 execute arturo --remote --file schema.sql
   npx wrangler@4 d1 execute arturo --remote --file segna-migrazioni.sql
   ```

   Il secondo comando segna come fatte le migrazioni di `migrazioni/`: `schema.sql` ha già tutte le colonne.

3. Prepara la config fuori dal repository, così i tuoi indirizzi non finiscono in un commit:

   ```bash
   mkdir -p ~/arturo-deploy && cp logica.js archivio.js worker.js email.js recap.js versioni.js schema.sql ~/arturo-deploy/
   cp -R migrazioni ~/arturo-deploy/ && bash versione.sh > ~/arturo-deploy/VERSIONE
   sed -e 's/DOMINIO_DEL_SERVER/dati.tuodominio.org/' \
       -e 's/ID_DEL_DATABASE/<database_id>/' \
       -e 's/DESTINATARIO_VERIFICATO/tu@esempio.org/g' \
       -e 's/MITTENTE_SUL_TUO_DOMINIO/arturo@tuodominio.org/' \
       wrangler.toml > ~/arturo-deploy/wrangler.toml
   ```

4. Pubblica, poi dai al Worker il token del riepilogo in JSON (almeno 32 caratteri, lo chiede
   wrangler e non finisce in nessun file):

   ```bash
   cd ~/arturo-deploy && npx wrangler@4 deploy --var "VERSIONE_SERVER:$(cat VERSIONE)"
   npx wrangler@4 secret put RIEPILOGO_TOKEN
   ```

   `VERSIONE_SERVER` è la versione del codice che pubblichi (`versione.sh`, revisione del 22/11/2026). Senza,
   `GET /` dice "Versione del server: sconosciuta", e chi rilascia non sa quale codice gira.

   L'output di `deploy` elenca i binding (`env.POSTA`, `env.DB`), il dominio e il cron `0 6 * * *`.
   Senza il token `GET /v1/riepilogo` risponde sempre 401: è il comportamento sicuro.

   Facoltativi, gli avvisi su Telegram (installazioni nuove e segnalazioni). Crea un bot con
   @BotFather, scrivigli un messaggio, e leggi l'id della chat da
   `https://api.telegram.org/bot<token>/getUpdates` (`message.chat.id`). Poi dai al Worker i due
   secret, sempre da wrangler:

   ```bash
   npx wrangler@4 secret put TELEGRAM_TOKEN
   npx wrangler@4 secret put TELEGRAM_CHAT
   ```

   Senza i due secret non parte niente verso Telegram. Il token del bot è un segreto: chi lo ha
   può scrivere a nome del bot, quindi non va in nessun file né in un commit.

5. Prova che risponde. Un `GET /` restituisce due righe di testo, la seconda con la versione del server:

   ```bash
   curl https://dati.tuodominio.org/
   ```

6. Indica il tuo server ai client: cambia la costante `URL` in `bin/telemetria.py`, oppure
   imposta `ARTURO_TELEMETRIA_URL`. Anche `/segnala` passa da lì. Da una HOME in una cartella
   temporanea (un banco di prova) vale solo la variabile: la costante lì non conta, e senza
   variabile non parte niente.

Per un aggiornamento ripeti i passi 3 e 4. Il database e i dati restano. Prima del passo 4 applica le
migrazioni nuove, da `~/arturo-deploy` dopo il passo 3: `npx wrangler@4 d1 migrations apply arturo --remote`.
Wrangler applica in ordine di nome solo quelle che `d1_migrations` non ha ancora, e le segna. Il passo 2 crea solo
le tabelle che mancano e non aggiunge colonne. Un D1 creato prima del 23/11/2026 riceve una volta sola
`segna-migrazioni.sql`, perché le migrazioni di allora erano già applicate a mano con `d1 execute`.
Sul server di Arturo il deploy parte solo da un tag `server-<versione>` firmato (`docs/manutenzione.md`).
L'ordine è sempre migrazione, Worker, client: `firma-rilascio-arturo.sh` di chi mantiene Arturo legge la versione
in `GET /` e non firma un rilascio che porta un `server/` più nuovo del Worker. Senza `migrazioni/2026-11-04-sportello.sql` il Worker dello sportello non salva più nessuna
segnalazione: l'INSERT cerca colonne che non ci sono. Lo stesso vale per `migrazioni/2026-12-14-invio.sql` (la colonna
`invio_hash` e due indici). Prima di un `ALTER` leggi un export della tabella.

L'MCP di Cloudflare non basta per il deploy: la sua autorizzazione non scrive su D1. Usa
`npx wrangler@4`, autenticato con `npx wrangler@4 login`.

## Le query

Da una cartella senza `wrangler.toml`, con wrangler autenticato. Da `server/` non funzionano: il
`wrangler.toml` del repository ha i segnaposto, e la query risponde "Invalid uuid [code: 7400]".

```bash
# Gli eventi degli ultimi 30 giorni, per tipo e valore
npx wrangler@4 d1 execute arturo --remote --command "SELECT evento, valore, COUNT(*) n FROM eventi WHERE giorno >= date('now','-30 day') GROUP BY 1,2 ORDER BY n DESC"

# Le installazioni attive per settimana
npx wrangler@4 d1 execute arturo --remote --command "SELECT strftime('%Y-%W', giorno) settimana, COUNT(DISTINCT installazione) n FROM eventi GROUP BY 1 ORDER BY 1 DESC LIMIT 12"

# Le ultime segnalazioni, e quelle rimaste senza email
npx wrangler@4 d1 execute arturo --remote --command "SELECT id, ricevuta, tipo, titolo, email_inviata FROM segnalazioni ORDER BY id DESC LIMIT 20"

# Il testo di una segnalazione
npx wrangler@4 d1 execute arturo --remote --command "SELECT testo FROM segnalazioni WHERE id = 1"
```

Per cancellare i dati di un'installazione che lo chiede, serve il suo id. La persona lo legge
con `python3 ~/.claude/bin/arturo telemetria mostra`. Il feedback del sito non ha un id: si
cancella con l'email che la persona ha lasciato nel modulo:

```bash
npx wrangler@4 d1 execute arturo --remote --command "DELETE FROM eventi WHERE installazione = '<id>'"
npx wrangler@4 d1 execute arturo --remote --command "DELETE FROM segnalazioni WHERE installazione = '<id>'"
npx wrangler@4 d1 execute arturo --remote --command "DELETE FROM contatori WHERE substr(chiave, instr(chiave, ':') + 1) = '<id>'"
npx wrangler@4 d1 execute arturo --remote --command "DELETE FROM feedback WHERE email = '<email>'"
```

La terza toglie le chiavi dei contatori che portano l'id (`setup-fine:`, `rotta:`, `indietro:`), che
altrimenti restano fino a 12 mesi. Una segnalazione mandata senza id, o un feedback senza email, si
cancella col suo numero (`DELETE` con `WHERE id = N`), se la persona lo dice.
Le copie già uscite verso Gmail e Telegram non si raggiungono dal server, e la pulizia dei 12 mesi non
le tocca: il recap e il riepilogo del lunedì (prime 8 cifre dell'id con deriva, guardie frequenti e
installazioni indietro), gli avvisi di installazione nuova, setup finito, installazione indietro e config
rotta. Prima del 24/10/2026 portavano anche il testo delle segnalazioni e del feedback. Chi mantiene
Arturo le cancella a mano nella casella e nella chat; l'elenco intero sta in `docs/privacy.md` ("Chi li
riceve"). La stessa procedura sta in `docs/manutenzione.md`: il banco CP01 le confronta.
