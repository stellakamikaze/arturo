# La voce cresce con l'uso

Parte della skill `humanizer` (`../SKILL.md`): si legge quando manca il file della voce o quando la
persona corregge un testo riscritto.

Il file `personale/humanizer.md` è della persona: lo scrivi solo dopo il suo sì, e un aggiornamento
di Arturo non lo tocca mai.

- **Se manca** e la persona chiede un testo per l'esterno, la prima volta nella sessione non scrivere ancora: fai una
  domanda sola e chiudi il turno lì. "Hai un testo tuo di questo tipo che ti piace? Incollalo qui o dimmi dov'è il
  file. Se non ce l'hai, lo scrivo lo stesso." Se lo dà, leggilo per intero e usalo come campione. A testo consegnato
  proponi in una riga di tenerlo per le prossime volte: col sì lo salvi intero in `## I miei testi`, col modello
  `voce-modello.md`. Il file può nascere con quella parte e la riga delle virgolette. Se non ne ha, scrivi con le
  regole generali di questa skill e dillo in una riga, senza parlare di file. Posta, chat e cartelle non si aprono per
  cercare campioni, salvo che lo chieda lei. `/voce` resta per chi vuole il lavoro completo.
- **Mai un'altra persona come modello**: la voce si ricava dai testi di chi firma. Il nome di un'altra
  persona entra solo se lei lo chiede esplicitamente, e allora lo scrivi con le sue parole.
- **Quando la persona corregge** un testo che hai scritto o riscritto ("io avrei scritto...", una sua versione
  incollata, una parola cambiata), segna la correzione da solo con `arturo voce segna`, senza chiedere: resta sul
  suo computer e il file della voce non cambia. Un nome, una data o una cifra corretti non si segnano: sono
  contenuto, non voce. Una correzione vale per quella situazione: in un'email a un collega può volere "Mi mandi il
  file?" e a un ente una formula più cortese.
- **Se tre correzioni dicono la stessa cosa**, prima di proporre la regola fai due controlli. Avrebbe evitato tutte e
  tre? I testi in `## I miei testi` dello stesso tipo la rispettano? Se uno fa il contrario, la regola è sbagliata o
  troppo larga: restringila o lascia stare. Poi `arturo voce regola` prepara la proposta con le prove, e la mostri. Il
  file cambia solo dopo il suo sì.
- **Se una correzione contraddice una regola**, mostrale insieme e chiedi quale vale e per quali testi.
  Non tenere due regole opposte nel file.
- Mostra sempre il testo che aggiungeresti, poi scrivi solo col sì.

## I comandi

TIPO è `email`, `post`, `cv`, `documento` o `altro`: quale testo va in quale tipo lo dice `../SKILL.md`, "La voce". La
correzione si passa da stdin, una per volta e solo la frase
cambiata: le virgolette e gli apostrofi della persona arrivano come sono.

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/bin/arturo" voce segna email <<'FINE'
Situazione: a un collega, per avere un file
Prima: Resto in attesa di un cortese riscontro.
Dopo: Mi mandi il file?
FINE
```

La risposta elenca le altre correzioni dello stesso tipo, con la loro sigla, e le regole che valgono lì.

- **La proposta**: `arturo voce regola TIPO "REGOLA" SIGLA SIGLA SIGLA`. Con `tutti` al posto del tipo vale per ogni testo,
  e servono correzioni da almeno due tipi. Dopo la risposta della persona: `arturo voce risposta ID si`, che scrive la
  regola nel file, oppure `arturo voce risposta ID no`.
- **La correzione dice la stessa cosa di una regola accettata**: `arturo voce torna ID SIGLA`. La regola non ha
  funzionato: proponi un testo più chiaro (`arturo voce cambia ID "REGOLA"`) o di toglierla (`arturo voce togli ID`).
