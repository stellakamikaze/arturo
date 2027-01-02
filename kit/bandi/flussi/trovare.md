# Trovare un bando

1. **Chi è e che cosa vuole fare.** Servono cinque cose: che soggetto è (persona, associazione, ente del terzo settore, ditta,
   società, ente pubblico), dove ha sede, che cosa vuole fare, quanti soldi servono, entro quando. Chiedi insieme quelle che
   mancano. Il tipo di soggetto e la sede eliminano più bandi di tutto il resto.
2. **Quale famiglia.** Un progetto suo cerca un contributo. Un lavoro che vende a un ente pubblico cerca una gara. A volte la
   risposta è tutte e due, e si cercano in posti diversi.
3. **Cerca prima dove i bandi nascono**, poi altrove: gli indirizzi stanno qui sotto. Un sito che li raccoglie serve per i
   nomi. Nelle parole che cerchi metti settore, territorio e anno, mai il nome della persona o del progetto.
4. **Apri ogni bando sulla pagina dell'ente.** Tieni solo quelli aperti oggi, o annunciati con una data. Leggi quattro cose: chi
   può partecipare, che cosa finanzia, quanto dà e quanto resta a carico, la scadenza con l'ora. Chi non passa la prima esce.
5. **Ordina.** Al massimo cinque bandi, in tabella: nome col link ufficiale, che cosa dà, quota a carico, scadenza, il motivo per
   cui è adatto, il dubbio più grosso. In testa quello da guardare per primo, con la ragione.
6. **Se non c'è niente di aperto**, dillo. Guarda le edizioni passate: un bando annuale di solito torna nello stesso periodo.
   È una previsione, e la scrivi così.
7. **Se vuole saperlo in futuro**, le newsletter ufficiali e gli avvisi dei portali bastano: dille dove iscriversi. Un controllo
   che gira da solo si prepara solo se lo chiede.

## Dove si cercano i contributi

| Che cosa | Dove |
|---|---|
| Incentivi pubblici a imprese, autonomi, cittadini, enti | [Incentivi Italia](https://www.incentivitalia.gov.it/catalogo-incentivi), che ha preso il posto di incentivi.gov.it |
| Regione, Comune, Camera di commercio | il sito dell'ente, pagina "bandi" o "avvisi"; in "Amministrazione trasparente" ci sono anche i criteri |
| Fondazioni | il sito di ogni fondazione; guarda subito in quali territori e a quali soggetti dà soldi |
| Ministeri | il sito del ministero, pagina bandi; per la cultura [cultura.gov.it](https://cultura.gov.it/comunicati/bandi-e-concorsi) |
| Unione europea | [Funding & Tenders](https://ec.europa.eu/info/funding-tenders/opportunities/portal/screen/opportunities/calls-for-proposals); vuole il browser. Molti bandi chiedono partner di altri paesi |

Chi ha vinto le edizioni passate lo dicono le graduatorie dell'ente. Gli aiuti già dati alle imprese si leggono, senza
registrarsi, nella [trasparenza del Registro aiuti](https://www.incentivitalia.gov.it/rna/rna-trasparenza).

## Dove si cercano le gare

| Che cosa | Dove |
|---|---|
| Tutte le gare italiane pubblicate dal 2024 | [la piattaforma di ANAC](https://pubblicitalegale.anticorruzione.it/bandi), con ricerca avanzata; vuole il browser |
| Gare sopra le soglie europee | [TED](https://ted.europa.eu/it/), che si interroga anche senza browser, come qui sotto |
| Lavori piccoli | gli elenchi di fornitori di Comuni ed enti, e il mercato elettronico [acquistinretepa.it](https://www.acquistinretepa.it/) |

Sotto 140.000 euro per servizi e forniture, 150.000 per i lavori, un ente può affidare il lavoro direttamente, anche senza
sentire altri. Chi comincia trova più lavoro iscrivendosi agli elenchi che aspettando una gara: dillo, se è il suo caso.

Il codice CPV dice di che lavoro si tratta: si cerca nell'[elenco ufficiale](https://ted.europa.eu/it/simap/cpv). Con quello
TED risponde così, cambiando codice e data (qui servizi di pulizia):

```bash
curl -sS https://api.ted.europa.eu/v3/notices/search -H 'Content-Type: application/json' -d '{"limit": 20,
  "query": "classification-cpv=90910000 AND buyer-country=ITA AND deadline-receipt-tender-date-lot>=20270101",
  "fields": ["publication-number", "notice-title", "buyer-name", "deadline-receipt-tender-date-lot"]}'
```

L'avviso si apre su `https://ted.europa.eu/it/notice/-/detail/NUMERO`.

Finito quando: ogni bando in tabella è stato aperto oggi sulla pagina dell'ente, e la persona sa quale guardare per primo.
