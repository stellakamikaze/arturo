# Mettere in ordine spese e fatture

1. **Che cosa c'è.** Elenca i file: fogli, fatture, ricevute, estratti conto. Se le fatture stanno sparse, copiale in `documenti/`: copiale,
   non spostarle. Di' quanti documenti hai trovato e di che periodo.
2. **Le fatture elettroniche, per prime** (`.xml`, `.xml.p7m`). Prima di aprire i documenti e di scrivere `spese.csv` lancia
   `conti.py documenti` sulla cartella delle fatture: dà una riga ciascuna, già coi numeri giusti. Una fattura elettronica la apri tu
   solo per un dato che lì non c'è, come un codice o una descrizione che serve al rendiconto.
3. **Il foglio della persona**, se c'è: un `.xlsx` si legge con `conti.py foglio`, un `.csv` con Read. Porta in `spese.csv`, nella
   forma di `../tabelle.md`, tutti i movimenti, anche quelli strani. Le righe di totale servono solo per confronto. Se la fattura di
   una spesa c'è già non si aggiunge una riga: si completa quella del foglio col numero, il file e la scadenza. Se una colonna non è
   chiara, come "importo" senza dire se è con l'IVA, prova sulle fatture che hai prima di chiedere.
4. **PDF, foto e scontrini**, cioè i file sotto `DA LEGGERE TU`: li apri tu, uno per uno, tutti. Fornitore, data, numero, imponibile,
   IVA, totale, copiati dal documento. Una cifra che non si legge resta vuota, con una domanda. Un file che non è una spesa, come un
   preventivo rifiutato, va in un'altra cartella.
5. **La voce di ogni spesa.** Usa quelle del budget. Se il dubbio è vero, come una spesa che sta in due voci, raccogli i casi e chiedi una
   volta sola, con la tua proposta.
6. **I pagamenti.** "Pagato il" si riempie da un estratto conto, da una ricevuta di bonifico o da ciò che dice la persona. Una fattura
   scaduta non è una fattura pagata.
7. **Lancia il controllo**: `conti.py controlla .` nella cartella del progetto. Per ogni riga da correggere torna al documento: è lui che
   decide, non il foglio. Correggi `spese.csv` e rilancia. Se il documento stesso è sbagliato, per esempio una fattura col totale
   errato, non correggerlo: è una cosa da dire al fornitore.
8. **Leggi le righe `GUARDA`.** "FORSE DOPPIA": guarda documento e pagamento. Può essere lo stesso affitto di due mesi. Se invece le
   cifre sono quasi uguali o invertite (292 e 229), è forse una spesa sola scritta male: il pagamento resta da verificare
   sull'estratto conto, e fino ad allora la fattura non va fra quelle da pagare. "SENZA DOCUMENTO" è una fattura da chiedere. "IVA"
   insolita può essere una fattura con due aliquote. Per ognuna hai una spiegazione letta in un documento, oppure una domanda.
9. **Di' che cosa non torna**, dalla più cara: che cosa dice il foglio, che cosa dice il documento, la differenza, che cosa fare. Poi le
   fatture che mancano, con il nome di chi le deve mandare. Se la persona vuole, prepari le richieste: le manda lei.

Finito quando: ogni documento della cartella ha la sua riga, ogni riga ha il documento o un perché, e lo script non ha niente da
correggere.
