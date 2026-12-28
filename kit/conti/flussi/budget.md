# Fare un budget

1. **Che cosa, quando, per quanti, con quali soldi.** Se la persona non l'ha detto chiedi al massimo tre cose. Il tetto di spesa è la più
   importante: cambia tutto il resto.
2. **Le voci.** Parti da ciò che succede, dal primo giorno all'ultimo, non da un elenco generico. Poi passa in rassegna ciò che si
   dimentica: trasporti, montaggio e smontaggio, permessi e diritti, assicurazione, pulizie, pasti, commissioni, il tempo di
   chi lavora, l'IVA. Se c'è un progetto simile già fatto, il suo consuntivo vale più di ogni stima: chiedilo.
3. **Il prezzo di ogni voce, e da dove viene.** In ordine di fiducia: un preventivo scritto, un prezzo già pagato, un listino aperto adesso
   con l'indirizzo, una stima. Una stima si chiama stima, e per una voce grande ha un minimo e un massimo. Se non hai una base,
   scrivi "da chiedere": una cifra verosimile senza fonte finisce in un contratto.
4. **Una base sola.** Con o senza IVA, per tutte le voci. Attenzione ai preventivi: "più IVA" in fondo alla pagina cambia il conto di un
   quinto.
5. **Gli imprevisti** sono una voce, dichiarata. Quanto, lo decide la persona: più stime ci sono, più serve.
6. **Scrivi `budget.csv`** nella forma di `../tabelle.md`, con la riga Totale, e accanto `budget.md` con una riga per voce: come si
   arriva alla cifra ("3 musicisti per 2 giornate, prezzo dell'anno scorso"), la fonte, che cosa è ancora stima. Poi
   lancia `conti.py controlla .`: se non c'è ancora `spese.csv`, creane prima uno con la sola riga dei nomi delle colonne.
7. **Le entrate**, se ci sono, in `entrate.csv`: chi mette quanto, da quando è sicuro. Un contributo chiesto e non ancora avuto non è
   un'entrata.
8. **Che cosa dire.** Il totale con la sua base, le tre voci che pesano di più, quanto è certo e quanto è stima, che cosa si taglia per
   primo se i soldi non bastano. Se il budget non sta nel tetto, dillo subito, prima delle voci.

Finito quando: ogni cifra ha una fonte o la parola "stima", `conti.py controlla .` ha girato sul budget finito, anche senza spese, e la
persona sa quanto è solida.
