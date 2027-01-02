# Pagina o sito nuovo

Chiamo `impeccable` il comando `../impeccable/scripts/impeccable` (su Windows senza `sh`: `impeccable.cmd`), lanciato dalla
cartella del lavoro. Di Impeccable e Hallmark apri il `SKILL.md` con Read e segui quello, coi limiti scritti qui.

1. **La cartella e il contesto.** Crea la cartella del lavoro, se non c'è, poi `impeccable context`. Senza `PRODUCT.md` le
   domande di Impeccable (`init`) e le tue sono una ronda sola: per chi è la pagina, cosa deve fare chi la apre, cosa
   sarebbe sbagliato. Chiedi anche testi e foto che la persona ha già. Nessuna proposta di stile prima del passo 3.
2. **Come si usa** (solo con più pagine o un percorso, come una prenotazione). La mappa delle pagine e una sequenza di
   schermate grigie per ogni scopo, con cosa fa la persona e cosa risponde il sito. Aspetta il suo sì. Una pagina sola
   salta questo passo.
3. **Le direzioni.** Segui `new-work-world.md` di Impeccable: `concept-seed --scope direction --mode <modo>`, poi la pagina
   di scelta con `serve-question`. Ogni carta, anche quella classica, ha una bozza HTML vera della prima schermata coi
   testi e i dati della persona. Niente anteprime generate come immagine. Guarda ogni bozza (`impeccable shot`) e
   correggila prima di chiederle di scegliere. Scrivi etichette e descrizioni nella sua lingua. Se non le piace nessuna,
   chiedi cosa manca e rifai il giro.
   Se lo stile piace e la disposizione no, le alternative le dà Taste, se c'è Node.js: segui "Le disposizioni" in
   `taste.md`.
4. **La costruzione.** Una pagina che deve convincere o farsi guardare, anche piccola come un invito, la costruisce
   Hallmark: apri `../hallmark/SKILL.md` prima di scrivere il file. La direzione scelta è il vincolo, e la sua domanda
   iniziale ha già risposta. Un'app, un pannello o un testo da consultare restano a Impeccable.
   Una pagina semplice è un file HTML che si apre con un doppio clic, senza niente da installare.
5. **La verifica.** Segui `../impeccable/reference/audit.md` e lancia `impeccable detect`; gli screenshot li fa
   `impeccable shot`, a 1280x800 e a 390x844. Su una pagina di Hallmark anche `sloplint`, se c'è Node.js: `--render` vuole un
   pezzo in più (puppeteer-core), senza bastano gli screenshot. Se la pagina ha un'animazione, guardala anche a fine corsa.
   Poi usala: "La prova d'uso" in `taste.md` fa il gesto principale della pagina, largo e da telefono.
   Poi `$ARTURO_CODICE/shared/regole-interfaccia.md`, Parte A. Correggi ciò che vedi.
6. **La consegna.** Apri la pagina alla persona. Dille in poche righe cosa ha davanti e cosa manca (i segni fra parentesi
   quadre, le foto provvisorie). Scrivi `DESIGN.md` con `../impeccable/reference/document.md`: serve alla prossima modifica.

Finito quando: la pagina è aperta davanti alla persona, i controlli non hanno errori aperti, e l'elenco di cosa manca è
scritto.
