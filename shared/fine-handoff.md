# /fine: le regole della tabella e dei todo

Il modello dell'handoff sta in `$ARTURO_CODICE/shared/fine-completo.md` e in `$ARTURO_CODICE/shared/fine-rotazione.md`. Questo file si legge
quando il gate (`bin/handoff-gate.sh`) è rosso, o per un caso dei todo che là non c'è.

La tabella la scrive `arturo chiusura chiudi` dai todo aperti, se l'handoff non ha la sezione. Chi tiene i todo in una fonte sua
(`arturo/handoff-gate.local`) la scrive a mano, così:

```markdown
## Task Pendenti
Tutti i todo aperti del progetto.

| ID | Progetto | Priorità | Task | Status | Descrizione | Chi |
|----|----------|----------|------|--------|-------------|-----|
| #4 | libro | alta | Rileggere il capitolo tre | da fare | Mancano le note dell'editor: senza, la revisione resta a metà | Claude |
| #5 | libro | media | Mandare la bozza all'editor | da fare | La bozza è pronta nella cartella del progetto | Tu: invio a terzi |

```

La riga "- Sessione:" serve: `/fine` rilanciato ritrova da lì il suo handoff.

## Le regole della tabella `## Task Pendenti`

- **La sezione c'è sempre**, con questo titolo esatto. Senza task contiene la frase "Nessun task pendente".
- **La colonna ID ha il numero del todo** nell'archivio (`#4`): prima crei il todo, poi scrivi la riga.
  Un todo chiuso non sta nella tabella. Entrano anche i todo aperti delle sessioni prima: la tabella è
  la fotografia, la fonte di verità è l'archivio.
- **Chi** è l'ultima colonna. Vale `Claude` per ogni passo che Claude esegue da solo, `Decidi tu` se
  serve una scelta della persona prima che Claude lavori, `Tu: <cosa serve>` se il gesto è della persona
  (`Tu: invio a terzi`, `Tu: password`, `Tu: pagamento`, `Tu: gesto fisico`). Il `Tu: <cosa serve>`
  nomina il gesto del passo, non un perché.
- Status `da fare|in corso|fermo`, priorità `alta|media|bassa`, come in `arturo todo`.
- **Task e Descrizione si leggono senza contesto**: il verbo all'infinito e cosa serve per riprendere.
  Gergo, percorsi e hash vanno in Decisioni.
- **Un elenco si scrive per intero**: se un task o la Ripartenza rimanda a un elenco ("le tre cose di
  oggi", "i file rimasti"), le voci stanno nelle note del todo o in Decisioni, una per riga. Un rimando
  senza le voci non basta a riprendere (segnalazione n. 92).
- **Ogni idea ha un destino**: un'idea già vista prima non resta idea una terza volta. Una cosa da fare è una proposta (`→ P4`). "→ memoria"
  nomina con `[[nome]]` la nota dove l'idea è finita: il gate cerca quella nota nella memoria o in
  `_in-attesa.md`, e senza nota esce rosso.

## Le regole dei todo

Valgono per i comandi `arturo todo` della FASE 3.

- **Freno alla nascita** (8/12/2026: Arturo creava più todo di quanti ne chiudesse). Dal 26/12/2026 un todo nasce da
  solo in due casi: la persona ha chiesto la cosa, oppure è il resto di un lavoro che ha chiesto (segnalazione n. 153).
  Un test rosso o un rilievo su quel lavoro è il suo resto. Tutto ciò che viene in mente a te (una prova in più, una
  miglioria, una guida, un riordino) è una proposta: `arturo todo proponi "titolo" --genere G --note "perché serve"`. Le
  chiede tutte insieme la chiusura del `/fine` scritto dalla persona, o il primo `/inizio`; in rotazione nessuno risponde e
  aspettano. Nel dubbio proponi. Exit 5: genere spento dopo tre no, no già detto o troppe in attesa, e non insisti. Non
  aggirarlo con `aggiungi` o con un altro genere. Per i todo:
  - un passo di Claude, piccolo e reversibile, si fa nella sessione e non diventa un todo;
  - più rilievi della stessa sessione o della stessa revisione vanno in **un solo todo**, con l'elenco nelle note;
  - una cosa detta di sfuggita diventa un todo solo se la persona lo chiede o se blocca un passo, altrimenti è una proposta;
  - le prove a mano per la persona vanno nel todo "Prove da fare": se c'è già, la prova nuova è una `nota`;
  - al massimo **3 todo nuovi** per /fine: oltre, li unisci in uno.

  `todo aggiungi` esce 4 se nello stesso progetto c'è un todo aperto quasi uguale: aggiungi una `nota` a
  quello. `--forza` solo per un lavoro davvero diverso. I todo di Claude fermi da 30 giorni scadono a `/inizio`.

- **Il todo della sessione** (#4994), se la sessione è partita da "Lavoraci" in Herdr. Lavoro finito:
  `fatto ID --stdin`. Non finito: `riprendi ID --stdin` più una `nota` col punto a cui è arrivato. Il titolo atteso
  (come `--titolo-atteso`) passa dallo stdin, in un heredoc fra apici (`<<'TITOLO'`): fra virgolette la shell ne eseguirebbe `$(...)`. Dopo `/fine` un todo non resta in corso, salvo in rotazione sullo stesso todo.
- Un item che può partire solo dopo un altro nasce con `--dopo ID`: `/inizio` lo salta finché ID è aperto.
- La riga di stato si scrive a ogni `/fine`: una frase sul punto in cui è il progetto, per chi non c'era.
  Se la fonte dei task è esterna e risponde 2, salta la riga e prosegui.
- Nell'archivio Chi vale `tu`, `decidi` o `io`: `Claude` è `io`, `Decidi tu` è `decidi`, `Tu: …` è `tu`.
  Un todo bloccato va in FERMO con `ferma`, non con `--chi`. Mai da tu a io o decidi senza un sì.
- Le righe "Attenzione:" vanno alla persona: un todo può aver cambiato numero dopo un merge. Per un numero
  letto da un handoff passa il titolo con `--stdin`: se il titolo non coincide, la CLI non scrive.
- Il titolo dice l'azione a una persona. Un todo chiesto nella sessione ("ricordami di…") c'è già:
  aggiornalo. Un todo `tu` porta un perché (`--perche`) solo se la persona lo ha detto con parole sue: un
  perché dedotto diventa un limite finto.
