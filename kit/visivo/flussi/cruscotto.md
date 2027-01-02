# Cruscotto: una pagina di numeri che si riapre

Per chi torna a guardare gli stessi dati: vendite, spese, iscritti, ore, scorte. Un grafico solo, fermo, è `schema.md`.

1. **I dati, per primi.** Apri il file o la tabella della persona e guarda righe, periodo, buchi, unità e totali. Senza dati
   veri chiedili: un cruscotto pieno di numeri inventati non si consegna. Se servono solo per una bozza, ogni schermata porta
   scritto "dati di esempio".
2. **Quattro risposte, una riga ciascuna**, prima di scegliere la forma. Ciò che non si capisce dalla richiesta lo chiedi:
   - chi lo apre, e che cosa fa subito dopo averlo guardato;
   - che cosa deve capire nei primi tre secondi;
   - quale pezzo glielo dice meglio;
   - che cosa può restare fuori.
3. **Il pezzo principale viene dal lavoro**, e prende lo spazio più grande:

   | Chi lo apre vuole | Nei primi tre secondi vede | Pezzo principale | Sotto |
   |---|---|---|---|
   | sapere quanto c'è e se va meglio | l'ultima cifra e la sua direzione | una frase con quella cifra, e l'andamento nel tempo | le righe che lo compongono |
   | confrontare e trovare chi va male | chi è primo e chi chiede attenzione | una tabella che si ordina, a tutta larghezza | un grafico su ciò che la tabella non mostra |
   | arrivare a un obiettivo | quanto manca | l'avanzamento verso l'obiettivo | la prossima cosa da fare |
   | smaltire ciò che arriva | che cosa aspetta e da quanto | la coda, con un'azione per riga | i numeri di riepilogo |
   | reggere una giornata | che cosa viene adesso e che cosa è in ritardo | l'elenco con gli orari | i numeri, in una riga sola |

   "Va meglio" si misura sulla media dei periodi prima che hanno dati e non erano chiusi, non sul solo periodo precedente: dillo
   accanto alla cifra. Un buco in mezzo è "n.d."; i periodi non ancora arrivati restano vuoti, con una parola che lo dice.
   Un grafico c'è solo se un andamento risponde a una delle quattro domande, una tabella solo se si confrontano righe. Sotto il
   pezzo principale stanno al massimo due sezioni. Quattro riquadri uguali in fila con una lineetta dentro sono il segno di
   un cruscotto fatto senza le quattro risposte.
4. **La costruzione** è di Impeccable. Leggi `../impeccable/reference/operate.md` e `../impeccable/reference/craft-floor.md`, e per la
   forma dei grafici `../hallmark/references/data-viz.md`: bastano, le direzioni di stile servono solo se la persona chiede un
   aspetto suo. Fino a dodici periodi le barre vanno bene, anche più larghe di quanto dice `data-viz.md`. Se la pagina ha già uno
   stile, resta quello. Una pagina semplice è un file HTML che si apre con un doppio clic; se i dati stanno in un file che
   cresce, un pulsante lo rilegge e rifà conti e frasi, senza mandarlo da nessuna parte.
5. **Il conto torna?** Rifai i totali dai dati di partenza con uno script, non a occhio, e confrontali con ciò che la pagina
   mostra. Poi `$ARTURO_CODICE/shared/regole-interfaccia.md`, Parte A e Parte B: "Numeri che tornano" e "Dati e grafici" qui
   valgono per intero. Prova il periodo senza dati e, se ci sono filtri, uno che non trova niente.
6. **Guardalo** largo e da telefono (`impeccable shot`), usalo con la sola tastiera, e fai "La prova d'uso" in `taste.md` sul
   gesto principale, per esempio cambiare periodo. Poi aprilo alla persona e dille da quali dati viene, fino a che data, e che
   cosa deve fare per aggiornarlo.

Finito quando: la prima schermata, senza scorrere, risponde alla seconda domanda del punto 2, e ogni totale è uguale a quello
rifatto dai dati.
