# Consegnare

L'ultimo giorno serve per gli imprevisti. Il piano è inviare almeno due giorni prima.

1. **Riapri la pagina ufficiale.** Una proroga, una rettifica o un modello nuovo cambiano la consegna. Scrivi che l'hai guardata, e
   quando.
2. **Scrivi tu `consegna.md`**, se non c'è, accanto alla cartella `consegna/`, dalla scheda o, se la scheda non c'è, dal bando: ogni
   file, ogni testo da incollare in un modulo, ogni limite di spesa. Nella colonna File va il nome vero del file che c'è, anche se il
   formato è sbagliato: è lo script a dirlo. Il nome chiesto dal bando si scrive solo se il file manca. Una casella che il bando non
   fissa resta vuota, ma si scrive: ogni riga ha tutte le sue colonne. Se il bando conta le parole, scrivi `300 parole`; se il massimo
   è una cifra e non una quota, scrivila senza `%` e lascia vuoto "Su quanto". La forma è questa:

   ```markdown
   Scadenza: 15/01/2027 12:00

   ## File

   | Che cosa | File | Formati | Firma | Peso massimo | Pagine massime |
   |---|---|---|---|---|---|
   | Domanda | consegna/domanda.pdf.p7m | p7m | sì | 10 MB | |
   | Relazione | consegna/relazione.pdf | pdf | no | 10 MB | 20 |

   ## Testi

   | Campo | File | Caratteri massimi | Spazi |
   |---|---|---|---|
   | Descrizione del progetto | testi/descrizione.txt | 3000 | sì |

   ## Budget

   | Voce | Importo |
   |---|---|
   | Personale | 12.000,00 |
   | Materiali | 3.500,00 |
   | Totale | 15.500,00 |

   ## Limiti

   | Che cosa | Quanto | Su quanto | Massimo |
   |---|---|---|---|
   | Contributo chiesto | 12.400,00 | 15.500,00 | 80% |
   ```

3. **Lancia il controllo**, sempre, prima di aprire i file da inviare. Caratteri, pagine e pesi li conta lui, non rifarli a mano:

   ```bash
   python3 <cartella di questa skill>/scripts/consegna.py consegna.md
   ```

   Dice che cosa manca, che cosa supera un limite, quale firma non c'è, quale conto non torna, e quanto tempo resta. Correggi e
   rilancia finché esce pulito. Una riga `A MANO` resta: guardala tu e di' alla persona che cosa hai visto. Di un `.p7m` lo script
   vede se c'è un firmatario, di un PDF solo un indizio di firma. Se è valida e di chi è si guarda con un programma di verifica
   (`../regole.md`).
4. **Ciò che lo script non vede.** Apri ogni file di `consegna/` e guardalo: è la versione giusta, si legge, ha la data e il nome
   del bando, non ha commenti, revisioni aperte, `[DA CHIEDERE]` o il nome di un altro bando. In una gara cerca i prezzi fuori
   dall'offerta economica. I dati della persona sono gli stessi in ogni documento.
5. **Che cosa sta per firmare.** Elenca le dichiarazioni, gli impegni e gli importi, in parole semplici. Una firma digitale vale come
   quella a mano. Chiedi la firma per ultima, quando il documento è completo e ricontrollato: ogni modifica dopo vuole una firma nuova.
6. **L'invio lo fa la persona.** Accompagnala passo per passo: accesso, caricamento, riepilogo da rileggere, invio. "Caricato" non è
   "inviato": molti portali vogliono un ultimo pulsante. Bolli, contributi e garanzie si pagano prima, e la ricevuta fa parte
   dei documenti. Se il portale non funziona: schermata con l'ora, segnalazione scritta all'assistenza, e non chiudere niente.
7. **La prova.** Ricevuta, numero di protocollo o ricevuta di consegna della PEC vanno nella cartella, con una copia esatta di ciò
   che è partito. Senza ricevuta la domanda non è consegnata.
8. **Dopo.** Segna quando esce l'esito e chi guarda la PEC. Se l'ente chiede un'integrazione, il termine è breve e saltarlo può
   fare escludere. Se si vince: CUP sulle fatture, date delle spese, pubblicità del contributo (`../regole.md`). Se si perde, si
   chiedono i punteggi: servono alla volta dopo.

Finito quando: c'è la ricevuta, è nella cartella, e la persona sa che cosa aspettare e fino a quando.
