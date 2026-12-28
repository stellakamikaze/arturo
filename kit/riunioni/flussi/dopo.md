# Dalla riunione alle cose da fare

1. **Il testo e la data.** Trova la trascrizione o gli appunti, il giorno della riunione, chi c'era. Se la persona
   parla di "me" e non sai quale voce è la sua, chiedilo.
2. **Leggi tutto e segna.** Per ogni cosa che conta: la frase, chi la dice, il minuto. Segui ogni argomento fino in fondo: una
   proposta delle dieci può diventare un no alle dieci e quaranta.
3. **Dividi in tre.**
   - **Decisione**: qualcuno ha proposto e chi doveva dire sì l'ha detto. Vale anche una conclusione detta chiara
     davanti a chi doveva dire sì, se nessuno si è opposto. Se quella persona non c'era, è un punto aperto.
   - **Cosa da fare**: un'azione che una persona può spuntare. "Pensare al sito" non lo è: scrivi l'azione detta, o mettila fra i
     punti aperti. Chi la fa è chi l'ha presa, o chi l'ha avuta e ha risposto sì. Se Marta dice "Luca, ci pensi tu?" e Luca
     non risponde, il nome è "non detto".
   - **Punto aperto**: una domanda rimasta senza risposta, un "vediamo", un disaccordo.
4. **Scrivi `resoconto.md`** accanto alla trascrizione, in questa forma. La colonna Frase è copiata, non riassunta: tre parole o più,
   con "[...]" dove tagli. Se la trascrizione non ha i minuti, Minuto resta vuoto.

   ```markdown
   # Festa di quartiere, seconda riunione

   Data: 14/01/2027
   Presenti: Marta Rossi, Luca, Ines
   Da: trascrizione.vtt

   La festa si fa il 6 giugno nel cortile della scuola. Manca ancora chi chiede il permesso al Comune.

   ## Decisioni

   | Che cosa | Frase | Minuto |
   |---|---|---|
   | La festa è il 6 giugno | "allora è deciso, il sei giugno" | 12:40 |

   ## Cose da fare

   | Che cosa | Chi | Entro | Frase | Minuto |
   |---|---|---|---|---|
   | Chiedere due preventivi per il palco | Luca | venerdì 22/01/2027 | "i preventivi li chiedo io entro venerdì prossimo" | 18:05 |
   | Chiedere il permesso al Comune | non detto | non detto | "qualcuno deve sentire il Comune" | 25:30 |

   ## Punti aperti

   | Che cosa | Frase | Minuto |
   |---|---|---|
   | Se far pagare l'ingresso | "sull'ingresso vediamo quando sappiamo i costi" | 31:12 |
   ```

   Le due righe sotto la testata sono il riassunto: la decisione più importante e la cosa che blocca. Un numero, un prezzo o
   una data che qualcuno dovrà ricordare sta in una decisione o in un punto aperto, non solo nel riassunto. Chi riceve un compito e
   non c'era si scrive "Ugo (assente)": qualcuno deve dirglielo.
5. **Lancia il controllo**, sempre:

   ```bash
   python3 <cartella di questa skill>/scripts/resoconto.py resoconto.md
   ```

   Dice quale frase non è stata detta così, quale minuto, giorno o nome non torna. Correggi e rilancia finché non resta niente da
   correggere. Se una frase non si trova, torna alla trascrizione: spesso è la riga che era sbagliata, non la virgoletta. Le righe
   `GUARDA` possono restare, ma leggile una per una. "PEZZO SENZA RIGHE" vuol dire dieci minuti senza niente: rileggi quel tratto.
6. **Il senso lo guardi tu.** Per ogni decisione rileggi le righe prima e dopo la frase: era ironica, era una citazione, è stata
   ritirata dopo? Lo script non lo vede.
7. **La consegna.** In chat come dice la guida. L'ultima delle dieci righe offre ciò che serve:
   - le cose da fare della persona nei suoi todo, una per una, con la data (`arturo todo aggiungi`, come dice la skill `todo`). Se te
     le ha chieste lei, segnale subito. Quelle degli altri restano nel resoconto;
   - il messaggio per chi c'era: decisioni, compiti, e la domanda sui "non detto". Senza la colonna Frase, che serve alla
     persona per controllare. Se c'è la skill `testi`, scrivilo con quella. Lo manda la persona.

Finito quando: lo script non ha niente da correggere, ogni `GUARDA` è stata letta, e la persona sa che cosa tocca a lei.
