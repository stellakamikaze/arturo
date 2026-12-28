# A che punto siamo coi soldi

1. **I dati sono freschi?** Guarda la data dell'ultima riga di `spese.csv` e se in `documenti/` c'è qualcosa di nuovo. Se manca
   un pezzo, passa prima da `registro.md`, almeno per i documenti nuovi.
2. **Gli impegni.** È la domanda che cambia la risposta: "c'è qualcosa che hai già ordinato o promesso e che non è ancora stato
   fatturato?". Ogni accordo diventa una riga di tipo `impegno`, anche se è a voce e ne sai solo il
   totale. Senza gli impegni, "restano 3.000 euro" è spesso falso.
3. **Lancia `conti.py controlla .`** Il quadro dà, per ogni voce, previsto, impegnato, registrato e quanto resta; poi quanto c'è da
   pagare, quanto da incassare, che cosa è scaduto. Se c'è qualcosa da correggere, correggi prima di dare una cifra. Se non puoi,
   la cifra si dà insieme a ciò che la può cambiare. Con `QUADRO INCOMPLETO` resta meno di quanto è scritto: chiedi l'importo che manca.
4. **Leggi il quadro.**
   - Una voce sforata: quanto, per colpa di quale spesa, e quale altra voce può coprirla. Lo spostamento lo decide la persona.
   - Una voce ancora intera a fine lavori: è un risparmio, o una fattura che non è arrivata?
   - Il margine: entrate meno spese, a oggi e con gli impegni. Sono due numeri diversi, dilli tutti e due.
   - La cassa: ciò che si deve pagare entro un mese contro ciò che entra entro un mese. Un progetto in utile può restare senza soldi.
5. **La previsione**, se la persona la chiede: registrato, più impegni, più ciò che manca, voce per voce, con la parola "stima" su quello che
   stimi. Non prolungare una linea: le spese di un progetto non arrivano regolari.
6. **La risposta.** Una frase con la cifra, la base (con o senza IVA) e la data. La tabella del quadro, copiata com'è. Al massimo tre cose
   da fare, con chi e entro quando. Le scadenze possono andare nei todo, se la persona vuole.

Finito quando: la persona sa quanto può ancora spendere, e che cosa potrebbe smentire quel numero.
