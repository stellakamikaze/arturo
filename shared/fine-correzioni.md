# /fine: la correzione che torna con altre parole

`arturo chiusura prepara` stampa questo file solo quando `arturo correzione ripetute` esce con 0. L'elenco ha una
riga per correzione: sigla, data, sessione, testo. La persona non ripete una frase, ripete un'idea: il
confronto delle parole non la vede, tu sì.

1. **Prima le regole accettate.** Se sotto `REGOLE ACCETTATE` c'è una regola e una correzione venuta dopo il sì dice la
   stessa cosa, quella regola non funziona. Basta una correzione. Vai a "La regola che non basta" e salta il resto.
2. **Raggruppa per senso.** Due correzioni stanno insieme se una regola sola, scritta in una riga, le avrebbe
   evitate tutte e due. Conta il comportamento da cambiare, non l'argomento: due correzioni sullo stesso
   progetto o sulla stessa app che chiedono cose diverse non sono un gruppo.
   La prova: leggi ogni correzione da sola e chiediti se la persona direbbe "sì, è quella regola". Se per farcela
   stare devi allargare la regola a un principio generale ("verifica le fonti", "cura la forma"), toglila.
3. **Scegli un gruppo solo**, quello con più sessioni diverse. Ne servono almeno 3. Lascia stare un fatto di un
   solo lavoro (un nome, una data, un titolo) e le regole sotto `REGOLE GIÀ PROPOSTE`. Se il `CLAUDE.md` della
   persona dice già la regola e la correzione torna lo stesso, la riga non funziona: proponi come riscriverla.
4. **Proponi.** Scrivi la regola in una riga, come istruzione, e passa le sigle di tutte le correzioni del gruppo:
   `python3 "$ARTURO_CODICE/bin/arturo" correzione regola "<regola>" <sigla> <sigla> <sigla>`. Il blocco `REGOLA` va
   nella Chiusura dopo la Memoria, così come lo stampa. Con exit 3 o 4 non c'è proposta, e non lo dici. Con exit 2
   una sigla è sbagliata: correggila e rilancia.

Senza un gruppo di 3 sessioni non proporre niente e non dirlo: un gruppo forzato costa la fiducia. Lancia allora `python3
"$ARTURO_CODICE/bin/arturo" scoperta proponi`: con exit 0 leggi `$ARTURO_CODICE/shared/fine-scoperta.md`, con exit 3 taci.

- **Al sì** scrivi la regola dove dice la riga `Dove va:`, in una riga. Se lì c'è già una regola simile, cambia
  quella e mostra prima e dopo. Poi lancia `python3 "$ARTURO_CODICE/bin/arturo" correzione risposta <ID> si`.
- **Al no** lancia `python3 "$ARTURO_CODICE/bin/arturo" correzione risposta <ID> no`.

## La regola che non basta

Lancia `python3 "$ARTURO_CODICE/bin/arturo" correzione torna <ID> <sigla>`, con le sigle delle correzioni venute dopo il sì.
Con exit 3 o 4 non c'è proposta, e non lo dici. Il blocco `REGOLA <ID> NON BASTA` va nella Chiusura, e sotto scrivi
una proposta sola:

- **Una guardia**, se la regola si riconosce da un testo: un comando, il percorso o il testo di un file, la risposta che
  chiude il turno. "Le date in forma 4/11" sì, "sii più sintetico" no. Di' alla persona che cosa cercherà, un esempio
  in cui scatta e uno vicino in cui tace, e che all'inizio avvisa soltanto.
- **Un testo nuovo della regola**, in tutti gli altri casi: mostra prima e dopo. Più corta, con un esempio preso dalle
  prove, o spostata nella skill dove l'errore nasce.

Chiudi con "Scrivimi **guardia sì**" o "Scrivimi **regola sì**", e "**regola no** e non torna più".

- **Al sì** fai il passo e lancia `python3 "$ARTURO_CODICE/bin/arturo" correzione risposta <ID> si`. La guardia si scrive così:
  `python3 "$ARTURO_CODICE/bin/arturo" guardia nuova <nome> --dove comando|file|testo|prompt|risposta --cerca '<espressione>'
  --regola "<regola>" --scatta "<esempio>" --tace "<esempio vicino>"`. Se un esempio non torna, il comando dice quale.
- **Al no** lancia `python3 "$ARTURO_CODICE/bin/arturo" correzione risposta <ID> no`.

Una guardia blocca solo se la persona lo chiede con parole sue, dopo averla vista avvisare:
`python3 "$ARTURO_CODICE/bin/arturo" guardia blocca <nome> --parole "<la sua frase>"`. Non toglierla e non allentarla da solo:
se ferma un lavoro giusto, dillo e chiedi.
