# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

HTML e CSS statici, nessun framework, nessuna dipendenza di build. Sorgente in `sito/`, configurazione del server in `server/`. Pubblica dal 16/10/2026, senza parola d'ordine (decisione di Federico: "togli l'accesso via parola d'ordine"); prima era dietro una parola d'ordine condivisa (1/10/2026). `/admin/` resta dietro Cloudflare Access. `/sviluppo/` (dal 27/10/2026) raccoglie le pagine dove Federico chiede un parere agli utenti invitati, dietro una sua app di Access e in un suo container, senza i poteri dell'admin.

## Users

Visitatore principale: **chi conosce già l'IA e la usa in chat** (ChatGPT, Claude) ma non ha mai usato un terminale (decisione di Federico, 15/10/2026). Primo utente reale: una persona non tecnica, dal 16/9/2026.

Dal 16/11/2026 la home è una landing unica a sette passi, ognuno con una scena da toccare. Dal 18/11/2026 il sito è una pagina sola (Federico: "una landing page singola, nessuna pagina dietro, con tutto dentro"): paper, mestieri, guida d'installazione e pagina per le organizzazioni sono entrati nella home come approfondimenti richiudibili e come sezione `#installa`; le loro pagine restano nel repository, fuori da menu, piede e sitemap. Restano raggiungibili solo le pagine con una funzione: `/inizia/` (la legge Claude), `/privacy/`, `/feedback/`, `/roadmap/` (i commenti) e `/en/`; "Come lo uso io", le domande, le figure e gli articoli sono usciti dalla landing. Dal 18/11/2026 il racconto segue i tre atti dei vocali di Federico del 15/11 in due blocchi. "Dalla chat al terminale. Con una guida.": chi lavora con la conoscenza (sei famiglie di mestieri, `/mestieri/`), il recinto della chat che salta, Arturo come briglia (istruzioni pronte e guardie) subito dopo, perché risponde alla paura di dare il computer all'IA. "Un ambiente di lavoro tuo.": il modello è dell'azienda e il contesto è tuo, Arturo impara come lavori (storico delle chat e intervista), ti propone automazioni, sintesi e pagine, e cresce con ordine nell'Orsa e in Melchior. Volta compare con una riga nel passo 7, come prova, per chi non vuole il terminale; resta fuori da menu, piede e sitemap. Tutto il racconto è al presente: le funzioni sono nella 0.2.19. L'etichetta "Nella prossima versione" torna solo per una funzione che è su dev e non in un rilascio.

Casi d'uso, in quest'ordine: il lavoro cognitivo e della conoscenza (scrivere e revisionare, ricerca e sintesi, posta e progetti, archivio e documenti), poi i piccoli strumenti su misura per un caso d'uso specifico. Le organizzazioni (studio, redazione, associazione) stanno nella home come voce dei limiti. La pagina `sito/organizzazioni/` resta nel ramo, senza link che la raggiungano.

## Product Purpose

Arturo è un harness per Claude Code: guardie di sicurezza, sessioni che si aprono e si chiudono in ordine, agenti, skill e un curriculum dei principi. Gratuito, open source (MIT), in italiano. Successo: chi parte da zero installa Claude Code, incolla un link, lo configura con `/setup` e lavora senza fare danni irreversibili.

## Positioning

Estratto da una configurazione usata ogni giorno in produzione, igienizzato. Bene comune prima, contatti come effetto (decisione del 16/9/2026). Dice apertamente cosa non è neutro: Claude Code è un servizio a pagamento di un'azienda privata, ogni aggiornamento è codice di altri che gira sul tuo computer, e Arturo manda dati d'uso a chi lo mantiene, se dici sì.

## Operating Context

Terminale e Claude Code. Installazione ufficiale (dal 1/11/2026): la persona installa Claude Code e incolla `Installa Arturo: https://github.com/stellakamikaze/arturo/blob/landing-v2/INIZIA.md`. Claude legge la pagina, scarica `installa.sh`, lo confronta con la copia su GitHub e lo lancia col suo sì; poi `/exit`, `claude`, `/setup`. Sulla home i due passi e la frase da copiare stanno una volta sola, nella sezione `#installa` in fondo; l'apertura ha il pulsante della guida e un link ai due passi (18/11/2026: prima il perché, poi come si installa). Nella guida cinque tappe. La strada a mano (`curl ... | bash` o il blocco `git clone`, con Claude Code chiuso) resta secondaria, in fondo alla guida (`#a-mano`). La pagina /inizia/ non ha JavaScript né testo nascosto, e ogni comando sta su una riga. Ciclo: `/inizio`, lavoro, `/fine`. Aggiornamenti: automatici alla chiusura della sessione, solo rilasci con tag firmati (dal 16/10/2026, decisione di Federico: "update automatico è acceso di default"); avviso nella barra in basso; `/aggiorna` per guardare prima, `/aggiorna indietro` per tornare. Curriculum in `docs/principi/`, novità in `NOVITA.md` raccontate da `/novita`. Nove comandi in vetrina: `/inizio`, `/fine`, `/aggiorna`, `/novita`, `/segnala`, `/setup`, `/guidami`, `/diagnosi`, `/creaskill`. Lo sparring lo apre Claude.

## Capabilities and Constraints

- 23 guardie e automazioni, 11 comandi, 8 agenti, 7 skill (README di dev al 4/11/2026: vanno riletti dal README prima di citarli). Lo strato delle organizzazioni, il percorso a tappe, `/progetto`, `/discovery` e `/write-plan` sono usciti il 16/10/2026: lo strato torna più avanti, rifatto.
- Impegni del README: repository pubblico e MIT, aggiornamenti automatici solo con rilasci firmati e spegnibili (`arturo aggiornamenti manuali`), telemetria minima solo dopo un sì scritto, con il perché, Arturo in italiano, stop dichiarato.
- La telemetria è centrale nel racconto: Arturo impara da come lo usi. Parte solo dopo un sì scritto (Federico, 22/12/2026), si spegne con `arturo telemetria spegni`, `ARTURO_TELEMETRIA=0` o `DO_NOT_TRACK=1`. Escono solo eventi da un elenco chiuso con un id di installazione casuale e stabile (sulla pagina non si scrive che i dati sono senza nome: l'id resta lo stesso nel tempo), mai testi, file o nomi. La pagina dice cosa esce, cosa no, come si spegne e come i dati diventano correzioni.
- Firma solo "Progetto di Federico Nejrotti" (decisione del 15/10/2026). Nessuna cifra, nessun prezzo. L'affiancamento a pagamento non compare finché la sua forma non è decisa.
- La pagina conta le visite con Plausible, ospitato da chi mantiene Arturo e servito dal dominio della landing (decisione di Federico, 15/10/2026: "implementa Plausible"). Niente cookie, niente tracker di terzi, nessun font da server esterni, e il piede lo dice. La telemetria riguarda Arturo sul computer di chi lo usa, non il sito.
- La home porta gli articoli sull'IA di stellakamikaze.org e l'iscrizione alla sua newsletter (decisione di Federico, 15/10/2026). Il modulo di Ghost è copiato in `sito/vendor/`, non caricato da un CDN.

## Brand Commitments

- Nome: **Arturo**. Da Arktouros, "il guardiano dell'orsa", la stella dei naviganti.
- Figura: **la stella Arturo** che segue l'Orsa e veglia sui naviganti (dal 1/10/2026; il maggiordomo custode è uscito il 30/9).
- Firma: "progetto di Federico Nejrotti". Voce: italiano semplice, diretto, onesto sui limiti.
- Identità visiva propria di Arturo, separata dal canone SK di Federico.
- Registro: landing di prodotto delle IA, accanto a Ghost AI, Steel.dev e Save.design (preferenza di Federico, 15/10/2026: "vorrei più una landing page di prodotto"). La stella resta nel marchio e nel reticolo del cielo.

## Evidence on Hand

README.md, NOVITA.md, docs/principi/00 e 01, commands/*.md. Nessuna testimonianza, nessun cliente: non inventarne. I numeri d'uso esistono, ma restano privati a chi mantiene Arturo: la pagina non ne cita.

## Product Principles

1. Chi non programma deve capire e installare senza aiuto.
2. Onestà prima della persuasione: i limiti si dicono nella stessa pagina dei benefici.
3. Nessuna promessa che il codice non mantiene.
