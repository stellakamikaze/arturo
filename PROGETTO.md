# Arturo

## In una frase
Arturo è un harness per Claude Code, in italiano, per chi lavora con la conoscenza e non ha mai aperto un terminale: guardie, metodo, memoria e ripartenza fra sessioni.

## Scopo
Dentro:
- guardie che chiedono un sì prima di un gesto che non si annulla;
- metodo di lavoro iniettato a ogni avvio: brief, freni, fatto vuol dire verificato;
- ripartenza fra sessioni con /inizio, /fine, handoff e todo;
- memoria dei progetti, delle decisioni e degli errori;
- installazione come plugin firmato, aggiornamenti e segnalazioni;
- Volta, la finestra che tiene le sessioni insieme.
Fuori:
- modificare Claude Code o il modello (contratto degli strati, docs/strati.md);
- far crescere Volta oltre le funzioni che ha (Federico, 22/11/2026).
Funziona se: chi non ha mai aperto un terminale installa Arturo, lavora una settimana e riparte ogni giorno dal punto giusto senza chiedere aiuto.

## Parti
Sei silos. Una sessione lavora un silo alla volta: il filone dell'handoff è `arturo/<silo>`. Un silo parla con gli altri solo dalle porte scritte qui sotto. Se un lavoro deve aprire una porta nuova, la porta entra prima in questa mappa.

### harness
Cosa: il motore di ogni sessione: guardie, metodo, /inizio e /fine, rotazione, skill e comandi generici.
Dove: `hooks/`, `shared/`, `bin/`, `commands/`, `skills/` di questo repo; il contratto degli strati in `docs/strati.md`.
Porte: verso l'Orsa il frammento dei settings col file di blocco e i file `personale/<skill>.md`; verso la memoria il richiamo a ogni messaggio e la cattura di /fine; verso Volta i comandi `arturo progetti`, `arturo note`, `arturo contesto --json`.
Si prova con: i banchi di `tests/` e il gate.

### prodotto
Cosa: Arturo per chi non lo mantiene: installazione e plugin, /setup, /aggiorna, rilasci firmati, sito, roadmap, telemetria, segnalazioni.
Dove: `server/`, `firme/`, `docs/onboarding/`, `README.md`, `ROADMAP.md`, `NOVITA.md`, `bin/impacchetta.py`; il sito nel repo arturo-landing; la pagina admin nel repo arturo-admin.
Porte: prende l'harness così com'è al rilascio; riceve le segnalazioni e le passa all'harness come voci della roadmap.
Si prova con: un'installazione pulita su ognuno dei tre sistemi delle prove, con `bash tests/prova-silo-prodotto.sh` (installatore del sito, HOME nuova, primo avvio; senza login, quindi senza /setup).

### Orsa
Cosa: la configurazione della persona: CLAUDE.md, preferenze, skill proprie, todo, handoff. Per chi mantiene Arturo è la sua config, in un repo privato.
Dove: `~/.claude` della persona. Arturo non la scrive, salvo le voci dei settings del file di blocco.
Porte: riceve dall'harness solo gli aggiornamenti; un conflitto va in `personale/conflitti/<data>/`.
Si prova con: `/system-audit` e un aggiornamento che non tocca i file della persona.

### memoria
Cosa: Melchior, cosa Arturo ricorda: progetti, decisioni, errori, persone, preferenze.
Dove: il motore in `bin/memoria.py` e negli hook di richiamo; le note nell'Orsa, in `~/.claude/data/memory/`; il contratto in `docs/memoria.md`.
Porte: l'harness la legge a ogni messaggio e la scrive da /fine o quando la persona insegna un fatto; la persona la legge e la corregge come file.
Si prova con: il banco `tests/test_memoria.py` (Y01-Y25) e `arturo memoria cerca` su una nota vera.

### scrittura
Cosa: la voce della persona nei testi che escono: regole, campioni, correzioni imparate dagli invii.
Dove: dentro l'Orsa, in `personale/humanizer.md` e nei campioni della persona; in Arturo le skill `humanizer` e `italiano-semplificato`.
Porte: le skill di Arturo leggono la voce dall'Orsa e non la copiano; la voce cambia solo con un campione o una correzione della persona.
Si prova con: il revisore della voce su un testo in uscita.

### Volta
Cosa: la finestra che tiene le sessioni di Claude Code insieme, nata da Herdr.
Dove: il repo volta, con installatore, servizi, firma e mod nella sua cartella `arturo/`; in questo repo solo i comandi che Volta chiama e gli hook `herdr-stato.sh` e `titolo-sessione.py`.
Porte: chiama i tre comandi dell'harness e legge lo stato delle sessioni dagli hook.
Si prova con: i banchi del repo volta e una prova su ogni macchina.

## Servizio
I momenti di chi usa Arturo, nell'ordine in cui arrivano.

### Installazione
Cosa: chi usa incolla in Claude Code una frase con l'indirizzo della guida di installazione. Lo script aggiunge il catalogo di Arturo e installa il plugin firmato, dopo un sì per ogni passo.
Con: Chi usa, Claude Code, GitHub, Prodotto
Fonte: `README.md` (Installazione, Con Claude Code)

### Prima configurazione
Cosa: `/setup` configura Arturo con la persona in due tempi: prima cosa esce dal computer, permessi, cartella dei lavori e un primo documento; poi, se vuole, ritratto, `CLAUDE.md` e aggiunte.
Con: Chi usa, Claude in sessione, Orsa, Herdr
Fonte: `commands/setup.md`, `README.md`, `docs/volta.md`

### Apertura della sessione
Cosa: `/inizio <progetto>` porta git, handoff, todo con chi agisce e scadenze, poi la ripartenza per filone.
Con: Chi usa, Harness, Memoria, Archivio dei todo
Fonte: `commands/inizio.md`

### Lavoro sotto le guardie
Cosa: Claude lavora nel progetto; gli hook fermano i gesti che non si annullano e chiedono un sì alla persona.
Con: Claude in sessione, Chi usa, Harness, Scrittura
Fonte: `README.md`, `hooks/block-dangerous.py`, `hooks/bash-dispatcher.sh`, `shared/metodo.md`

### Chiusura della sessione
Cosa: `/fine` decide il destino dei file, fa il commit, scrive l'handoff coi todo e chi agisce, salva la memoria e la config.
Con: Claude in sessione, Memoria, Archivio dei todo, Orsa
Fonte: `commands/fine.md`

### Aggiornamento
Cosa: Arturo si aggiorna da solo alla chiusura della sessione, solo con un rilascio firmato da chi lo mantiene; `/aggiorna` mostra prima cosa arriva.
Con: Chi mantiene, GitHub, Prodotto
Fonte: `README.md` (Installazione), `commands/aggiorna.md`

### Segnalazione
Cosa: con `/segnala` Claude scrive un problema o un'idea e lo manda al server; chi mantiene Arturo la legge e ne fa una voce della roadmap.
Con: Chi usa, Server di Arturo, Chi mantiene
Fonte: `commands/segnala.md`, `server/README.md`

## Persone

### Chi usa
Cosa: installa Arturo e lavora con Claude sui suoi progetti; dice sì ai gesti che non si annullano. La sua parte è l'Orsa.
Con: Orsa
Fonte: `README.md`, `docs/strati.md`

### Chi mantiene
Cosa: Federico Nejrotti: decide la roadmap, firma i rilasci, legge le segnalazioni.
Con: Prodotto, GitHub
Fonte: `PROGETTO.md` (Chi), `docs/strati.md`

### Claude in sessione
Cosa: il modello che fa il lavoro dentro Claude Code: comandi, file, commit, testi. Segue il metodo di Arturo.
Con: Claude Code, Harness
Fonte: `shared/metodo.md`, `README.md`

## Strumenti

### Claude Code
Cosa: l'app di Anthropic in cui Arturo gira come plugin; Arturo non la cambia.
Con: Harness
Fonte: `README.md` (Requisiti), `docs/strati.md`

### GitHub
Cosa: tiene il codice di Arturo e i rilasci firmati, da cui si installa e si aggiorna.
Con: Prodotto
Fonte: `README.md` (Installazione), `firme/`

### Server di Arturo
Cosa: un Worker Cloudflare con un database D1: riceve le segnalazioni, gli eventi d'uso con un id casuale e il feedback del sito.
Con: Prodotto
Fonte: `server/README.md`

### Herdr
Cosa: l'app open source da cui nasce Volta: una finestra con i progetti a sinistra e le sessioni al centro.
Con: Volta
Fonte: `docs/volta.md`

### Archivio dei todo
Cosa: i todo della persona in `~/.claude/data/todo/`, oppure una fonte esterna (un database, un tracker, un foglio) collegata con `fonte-task.local`.
Con: Orsa
Fonte: `docs/fonte-task.md`

## Stato
in costruzione · versione in uso: v0.2.63 · dove: plugin firmato su GitHub, sito arturo.stellakamikaze.org · blocca: niente · aggiornato il 2/1/2027

## Tappe
- versione 0.3: Arturo diventa un plugin separato dalle modifiche della persona, con le correzioni della revisione di novembre
- versione 0.4: Arturo propone cosa automatizzare, con le prove
- prove verdi su tre sistemi: da lì i rilasci non sono più settimanali

## Prossimi passi
- prototipo a silo del prodotto, il primo silo scelto · chi: Arturo (#6870)

## Chi
- Decide: chi mantiene Arturo (Federico Nejrotti)
- Usa: chi installa Arturo, e chi lo mantiene come primo utente
- Costruisce: Claude Code con Arturo stesso, su indicazione di chi lo mantiene

## Decisioni
- 2/1/2027 · Federico · per ogni lavoro che torna Arturo ricorda forma, dati della persona, quanto fa da solo, esito; niente istruzioni su come si cataloga o si compila, perché misurato Claude lo fa già bene (#7816)
- 2/1/2027 · Federico · eccezione allo stop del 14/12 per `arturo esito`: una prova su 300 lavori veri ha mostrato che un indice dei file non trova niente in più, mentre com'è finito un lavoro nei file non c'è. Al posto dell'indice, gli esiti (#7816)
- 14/12/2026 · Federico · dopo la revisione del 13/12: ferme le funzioni nuove della 0.4 finché persone vere non usano Arturo per sette giorni di fila (resta fuori hookify); un profilo base più piccolo, con un setup chiaro sulle aggiunte; /setup in due tempi; le segnalazioni restano sempre automatiche; il profilo del Terminale continua a cambiare da solo; si correggono i difetti del server, compresa la messa in linea
- 30/11/2026 · Federico · Arturo si lavora a silos, con una mappa e non con un progetto per silo; il primo silo da prototipare è il prodotto: i progressi orizzontali su tutto rendevano poco chiari i problemi di ognuno
- 22/11/2026 · Federico · cinque direzioni dopo la revisione: chiudere il passaggio al plugin, far entrare i nuovi utenti dal plugin, fermare la crescita di Volta, rilasciare ogni settimana finché le prove non girano su tre sistemi, togliere i dati di passaggio dal ramo principale

## Documentazione
- Chi usa: `README.md`, il sito arturo.stellakamikaze.org e le guide in `docs/`
- Chi sviluppa: `docs/come-e-fatto.md` e `docs/strati.md`
