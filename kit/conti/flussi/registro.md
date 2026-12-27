# Mettere in ordine spese e fatture

1. **Che cosa c'è.** Elenca i file: fogli, fatture, ricevute, estratti conto. Se le fatture stanno sparse, copiale in `documenti/`: copiale,
   non spostarle. Di' quanti documenti hai trovato e di che periodo.
2. **Il foglio della persona**, se c'è: leggilo con `conti.py foglio` e portalo in `spese.csv`, nella forma di `../tabelle.md`. Tutte le righe,
   anche quelle strane. Se una colonna non è chiara, come "importo" senza dire se è con l'IVA, prova sulle fatture che hai prima di
   chiedere.
3. **Le fatture elettroniche** (`.xml`, `.xml.p7m`): `conti.py documenti documenti/` dà una riga ciascuna, già coi numeri giusti. Se la spesa era nel
   foglio della persona non si aggiunge: si completa quella riga col numero, il file e la scadenza.
4. **PDF, foto e scontrini**: li apri tu, uno per uno, tutti. Fornitore, data, numero, imponibile, IVA, totale, copiati dal documento. Una
   cifra che non si legge resta vuota, con una domanda. Un file che non è una spesa, come un preventivo rifiutato, va in un'altra
   cartella.
5. **La voce di ogni spesa.** Usa quelle del budget. Se il dubbio è vero, come una spesa che sta in due voci, raccogli i casi e chiedi una
   volta sola, con la tua proposta.
6. **I pagamenti.** "Pagato il" si riempie da un estratto conto, da una ricevuta di bonifico o da ciò che dice la persona. Una fattura
   scaduta non è una fattura pagata.
7. **Lancia il controllo**: `conti.py controlla .` nella cartella del progetto. Per ogni riga da correggere torna al documento: è lui che
   decide, non il foglio. Correggi `spese.csv` e rilancia. Se il documento stesso è sbagliato, per esempio una fattura col totale
   errato, non correggerlo: è una cosa da dire al fornitore.
8. **Leggi le righe `GUARDA`.** "FORSE DOPPIA" può essere lo stesso affitto di due mesi. "SENZA DOCUMENTO" è una fattura da chiedere. "IVA" insolita può essere
   una fattura con due aliquote. Per ognuna hai una spiegazione letta in un documento, oppure una domanda.
9. **Di' che cosa non torna**, dalla più cara: che cosa dice il foglio, che cosa dice il documento, la differenza, che cosa fare. Poi le
   fatture che mancano, con il nome di chi le deve mandare. Se la persona vuole, prepari le richieste: le manda lei.

Finito quando: ogni documento della cartella ha la sua riga, ogni riga ha il documento o un perché, e lo script non ha niente da
correggere.
