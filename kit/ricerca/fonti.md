# Da dove partire, e che cosa fare se una pagina non si apre

## Chi lo dice per primo

| Cerchi | Parti da | Attenzione |
|---|---|---|
| una legge italiana | normattiva.it, che dà il testo in vigore oggi; gazzettaufficiale.it per il testo uscito quel giorno | un articolo può essere cambiato dopo: guarda la data di vigenza |
| una regola europea | eur-lex.europa.eu, in italiano | un regolamento vale subito, una direttiva attraverso la legge italiana che la applica |
| un numero sull'Italia | istat.it: il comunicato di quell'anno, o il capitolo dell'Annuario statistico italiano, in PDF, che riporta anche l'anno prima; il ministero o l'ente che raccoglie quel dato | leggi chi è contato e in che periodo: due numeri diversi spesso contano cose diverse |
| un confronto fra Paesi | Eurostat, Ocse, Banca mondiale | non mettere insieme numeri presi da enti diversi |
| uno studio | l'articolo, dalla rivista o da PubMed e arXiv; `https://api.crossref.org/works?query=PAROLE` cerca fra i titoli di tutte le riviste | un articolo su arXiv non è ancora stato rivisto da altri; il riassunto promette più dei risultati |
| chi decide in un ente | la pagina degli organi sul suo sito (consiglio, direzione) o lo statuto | le cariche cambiano: scrivi la data |
| un bando, una gara | il sito dell'ente che lo pubblica, coi suoi allegati | gli aggregatori sbagliano scadenze e requisiti |
| un prezzo, una funzione | la pagina di chi vende, oggi | il prezzo può cambiare con il Paese e con l'IVA |
| che cosa ha detto una persona | il video, il discorso intero, il suo canale | una frase tagliata cambia senso: leggi prima e dopo |
| chi usa davvero una cosa | forum, recensioni lunghe, segnalazioni di difetti | chi scrive è spesso chi si è arrabbiato, o chi è pagato |
| una pagina cambiata o sparita | `https://web.archive.org/web/ANNO/INDIRIZZO` | cita la copia, con la sua data |

Wikipedia serve per orientarsi e per le note in fondo: cita la nota, dopo averla aperta.

## Quanto pesa una fonte

Tre domande, nell'ordine. Chi scrive lo sa di persona, o lo riporta? Ci guadagna, se ci credi? Quando l'ha scritto? Una fonte di
parte si può usare, dicendo di chi è. Due fonti contano per due solo se non copiano dalla stessa.

## Come si cerca

- Parole che starebbero nella risposta, non la domanda. Prima larghe, poi strette, coi termini tecnici trovati per strada.
- Nella lingua di chi ne sa di più: un tema tedesco si cerca anche in tedesco.
- Una ricerca apposta contro la tua idea: "problemi", "critica", "smentita", "ritirato". Se non la fai, non sai se hai ragione.
- Fermati quando due ricerche diverse riportano alle stesse pagine, o quando un fatto in più non cambia la decisione.

## Una pagina che non si apre

1. `fonti.py --leggi` con l'indirizzo esatto, poi WebFetch o l'agente `web-fetch`.
2. Il comando `scrape`, se c'è: legge anche alcune pagine che rifiutano gli altri.
3. La copia su web.archive.org, con la data.
4. Lo stesso documento sul sito di chi lo ha scritto, o in PDF.
5. Il browser, se la persona lo ha collegato. Un sito che chiede l'accesso lo apre lei, col suo.

Una pagina che risponde 403 rifiuta i programmi, non è sparita: la fonte resta buona, e si guarda nel browser.

Un articolo a pagamento non si aggira: di' alla persona che c'è e che cosa ci cercheresti. Se nessuna strada funziona, quel
fatto resta da verificare.
