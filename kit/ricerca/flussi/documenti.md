# La risposta sta nei documenti

1. **Che cosa c'è.** Fai l'elenco dei file: nome, tipo, data, pagine. Dillo alla persona in una riga, con ciò che non riesci ad
   aprire. Non spostare e non rinominare niente. Se due file sembrano versioni dello stesso documento, chiedi quale vale, o usa la
   più recente e scrivilo.
2. **Trova i punti.** Cerca le parole della domanda e i loro sinonimi: in un contratto "disdetta" può essere "recesso" o
   "risoluzione". Un PDF scansionato non si cerca: guardane le pagine come immagini. Se i documenti sono pochi e la domanda pesa,
   leggili interi con Read, una volta ciascuno, e segna subito clausole, rimandi e frasi da citare: una clausola in fondo può ribaltare
   quella in testa. Le scadenze si calcolano con Python.
3. **Leggi intorno.** Per ogni punto trovato leggi tutta la parte, le definizioni e gli allegati a cui rimanda. Segna file, pagina o
   articolo, frase copiata.
4. **Rispondi solo con ciò che c'è.** Ciò che sai da altre parti si può aggiungere, dicendo che nei documenti non c'è. "Nei
   documenti non se ne parla" è una risposta: scrivi quali file hai letto e con quali parole hai cercato.
5. **Se due documenti dicono cose diverse**, riportali tutti e due con la data e di' quale di solito prevale, e perché. Non
   scegliere in silenzio.
6. **La stessa domanda su molti file** (tutte le scadenze, tutti gli importi) diventa una tabella: una riga per file, la frase
   copiata accanto al dato, "non c'è" dove manca. Alla fine il conto delle righe è uguale al conto dei file.
7. **Controlla, prima di rispondere in chat.** Anche con tre documenti di poche righe: scrivi la risposta in un file accanto ai
   documenti, poi lancia `fonti.py` su quel file. L'elenco in fondo ha questa forma, col percorso che parte dalla cartella del file e una
   frase per riga, compresa quella con la data del documento:

   ```markdown
   ## Fonti

   1. [Contratto della palestra](<contratti/contratto palestra.pdf>), art. 7: "da inviare almeno novanta giorni prima della scadenza"
      - "Fra la Polisportiva e il Circolo, 3 marzo 2025"
   ```

   Una data o una somma calcolata da te va in una frase sua, senza rimando: "Il termine era il 3 dicembre 2026 (conto mio)". Nella
   frase col rimando restano i numeri del documento. Correggi e rilancia, finché resta solo ciò che sai spiegare. Le pagine lette come
   immagini le ricontrolli a occhio, cifra per cifra.

I documenti della persona non si caricano su un sito per convertirli o tradurli senza un suo sì.

Un contratto o una sentenza letti da te non sono un parere legale: di' che cosa c'è scritto, e scrivi la domanda precisa da portare a un
avvocato, per esempio quando ha effetto una disdetta mandata in ritardo.

Finito quando: la risposta è in un file e `fonti.py` l'ha riletta, ogni affermazione porta file e pagina, e la persona può
ritrovare la frase in un minuto.
