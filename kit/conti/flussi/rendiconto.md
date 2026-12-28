# Il consuntivo, o il rendiconto

Un consuntivo racconta a un cliente o a dei soci com'è andata. Un rendiconto prova a chi ha dato i soldi che sono stati spesi come era
scritto: una spesa senza prova non conta.

1. **Le regole di chi lo riceve.** Bando, convenzione, contratto, statuto, modello da riempire. Cerca: quali spese valgono, fra quali date,
   con o senza IVA, quali documenti e quali pagamenti, quanto ci si può spostare da una voce all'altra, entro quando. Ogni regola col
   suo punto e la frase copiata. Se c'è la skill `bandi`, le regole comuni sono lì. Se le regole non dicono una cosa, è una domanda
   per chi riceve il rendiconto.
2. **Il registro in ordine.** Passa da `registro.md`. Poi riempi la colonna Prova: contabile del bonifico eseguito, estratto conto, ricevuta.
   Un ordine di bonifico non è una prova che sia partito, e i contanti spesso non sono ammessi.
3. **Lancia `conti.py controlla . --rendiconto`.** In più del solito vuole, per ogni spesa, documento, data del pagamento e prova. Gli
   impegni rimasti non sono spese: o arriva la fattura, o restano fuori.
4. **Spesa per spesa, è ammessa?** Lo script non lo sa: confronta tu ogni riga con le regole. Guarda le date, l'intestazione della
   fattura, i codici che andavano scritti sopra, la descrizione. Tre gruppi: sì, no, da chiedere, col perché. Le spese non ammesse non
   si cancellano dal registro: restano fuori dal rendiconto, in una copia.
5. **Previsto e speso.** Una tabella voce per voce, con la differenza spiegata in una riga ognuna. Dopo le
   esclusioni rilancia `conti.py controlla <cartella della copia> --rendiconto`: le cifre da consegnare sono quelle di questo giro, non del
   primo. Per una spesa ammessa solo in parte la fattura resta intera: la parte ammessa e il nuovo totale li calcoli con Python, e nel
   documento si vedono tutte e due le cifre. Se uno
   scostamento supera ciò che le regole permettono, si dice prima di consegnare, non dopo.
6. **Il documento.** Se c'è un modello si usa quello, e i totali si ricopiano identici. Se no: riassunto di mezza pagina, tabella per voce,
   elenco delle spese numerate, e i documenti con lo stesso numero nel nome. Chi controlla deve arrivare da una cifra alla sua
   fattura in un passo. Per un cliente basta spesso la prima parte.
7. **Che cosa non va fuori.** Margini, note interne, IBAN e dati di altre persone, se nessuno li ha chiesti. Rileggi il file come lo vedrà
   chi lo riceve.
8. **Resta della persona**: firmare, dichiarare che è tutto vero, inviare. Dille che cosa sta per dichiarare, in parole semplici. Per un
   dubbio su tasse o contabilità, la domanda precisa va a un commercialista.

Finito quando: ogni spesa del rendiconto ha documento, pagamento e prova, i totali sono quelli dell'ultimo controllo della
copia e sono uguali ovunque, e le esclusioni hanno un perché.
