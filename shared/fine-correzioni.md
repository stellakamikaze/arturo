# /fine: la correzione che torna con altre parole

`/fine` legge questo file nella FASE 8 solo quando `arturo correzione ripetute` esce con 0. L'elenco ha una
riga per correzione: sigla, data, sessione, testo. La persona non ripete una frase, ripete un'idea: il
confronto delle parole non la vede, tu sì.

1. **Raggruppa per senso.** Due correzioni stanno insieme se una regola sola, scritta in una riga, le avrebbe
   evitate tutte e due. Conta il comportamento da cambiare, non l'argomento: due correzioni sullo stesso
   progetto o sulla stessa app che chiedono cose diverse non sono un gruppo.
   La prova: leggi ogni correzione da sola e chiediti se la persona direbbe "sì, è quella regola". Se per farcela
   stare devi allargare la regola a un principio generale ("verifica le fonti", "cura la forma"), toglila.
2. **Scegli un gruppo solo**, quello con più sessioni diverse. Ne servono almeno 3. Lascia stare un fatto di un
   solo lavoro (un nome, una data, un titolo) e le regole sotto `REGOLE GIÀ PROPOSTE`. Se il `CLAUDE.md` della
   persona dice già la regola e la correzione torna lo stesso, la riga non funziona: proponi come riscriverla.
3. **Proponi.** Scrivi la regola in una riga, come istruzione, e passa le sigle di tutte le correzioni del gruppo:
   `python3 "$ARTURO_CODICE/bin/arturo" correzione regola "<regola>" <sigla> <sigla> <sigla>`. Il blocco `REGOLA` va
   nella Chiusura dopo la Memoria, così come lo stampa. Con exit 3 o 4 non c'è proposta, e non lo dici. Con exit 2
   una sigla è sbagliata: correggila e rilancia.

Senza un gruppo di 3 sessioni non proporre niente e non dirlo: un gruppo forzato costa la fiducia.

- **Al sì** scrivi la regola dove dice la riga `Dove va:`, in una riga. Se lì c'è già una regola simile, cambia
  quella e mostra prima e dopo. Poi lancia `python3 "$ARTURO_CODICE/bin/arturo" correzione risposta <ID> si`.
- **Al no** lancia `python3 "$ARTURO_CODICE/bin/arturo" correzione risposta <ID> no`.
