# /fine: il modello dell'handoff

`/fine` legge questo file nella FASE 4, prima di scrivere todo e handoff. Il gate della FASE 5
(`bin/handoff-gate.sh`) controlla la tabella `## Task Pendenti` e i segnaposto mai compilati.

## Il modello

```markdown
# Session Handoff - AAAA-MM-GG HH:MM
## Progetto
- Nome: <slug> / Branch: <branch> / Status: in progress|completato|bloccato
- Filone: <solo se il progetto ha più filoni di lavoro: un nome breve, sempre lo stesso>
- Sessione: <valore di $CLAUDE_CODE_SESSION_ID>
- Rotazione: <AAAA-MM-GG, solo nel Modo rotazione di /fine>
- Piano: <solo se c'è un piano: percorso in ~/.claude/plans/ · step N di M fatto>
- Ultimo commit: <hash - messaggio>
## Ripartenza
<Per la persona fra una settimana, tre o quattro frasi senza gergo, hash e nomi di file: cosa esiste
adesso, cosa è cambiato per lei, dove vi siete fermati e perché.>
Prossimo passo: <una azione col gesto che serve: "mi dici quale account uso">
## Decisioni
1. <decisione e motivo>
## Vicoli ciechi
- NON fare X: causa Y, con l'errore esatto se c'è
## File e materiali
- <file o oggetto> → <posizione finale: percorso nel progetto, link, percorso dove resta, scarto>
## Task Pendenti
Da `arturo todo --progetto .`: tutti i todo aperti del progetto.

| ID | Progetto | Priorità | Task | Status | Descrizione | Chi |
|----|----------|----------|------|--------|-------------|-----|
| #4 | libro | alta | Rileggere il capitolo tre | da fare | Mancano le note dell'editor: senza, la revisione resta a metà | Claude |
| #5 | libro | media | Mandare la bozza all'editor | da fare | La bozza è pronta nella cartella del progetto | Tu: invio a terzi |

## In sospeso
- <decisione rimandata o dubbio>
## Note in attesa del sì
- <solo nel Modo rotazione: riga del CLAUDE.md personale → testo, per il prossimo /fine della persona.
  Le note nuove non stanno qui: si salvano con arturo memoria nota e si annunciano nella chiusura>
## Idee
- <idea> → #ID | → memoria [[nome-della-nota]] | → scartata: <motivo>
```

La riga "- Sessione:" serve: `/fine` rilanciato ritrova da lì il suo handoff, e la coda della FASE 9
lo trova senza `--handoff`.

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
- **Ogni idea ha un destino**: un'idea già vista prima non resta idea una terza volta. "→ memoria"
  nomina con `[[nome]]` la nota dove l'idea è finita: il gate cerca quella nota nella memoria o in
  `_in-attesa.md`, e senza nota esce rosso.

## Le regole dei todo

Valgono per i comandi `arturo todo` della FASE 4 (dal 5/12/2026 stanno qui, per tenere `commands/fine.md`
sotto i 20 KB).

- **Freno alla nascita** (8/12/2026: Arturo creava più todo di quanti ne chiudesse). Un todo nuovo nasce
  solo così:
  - un passo di Claude, piccolo e reversibile, si fa nella sessione e non diventa un todo;
  - più rilievi della stessa sessione o della stessa revisione vanno in **un solo todo**, con l'elenco nelle note;
  - una cosa detta di sfuggita diventa un todo solo se la persona lo chiede o se blocca un passo;
  - le prove a mano per la persona vanno nel todo "Prove da fare": se c'è già, la prova nuova è una `nota`;
  - al massimo **3 todo nuovi** per /fine: oltre, li unisci in uno.

  `todo aggiungi` esce 4 se nello stesso progetto c'è un todo aperto quasi uguale: aggiungi una `nota` a
  quello. `--forza` solo per un lavoro davvero diverso. I todo di Claude fermi da 30 giorni scadono a `/inizio`.

- **Il todo della sessione** (#4994), se la sessione è partita da "Lavoraci" in Herdr. Lavoro finito:
  `fatto ID --titolo-atteso="titolo"`. Non finito: `riprendi ID --titolo-atteso="titolo"` più una `nota` col
  punto a cui è arrivato. Dopo `/fine` un todo non resta in corso, salvo in rotazione sullo stesso todo.
- Un item che può partire solo dopo un altro nasce con `--dopo ID`: `/inizio` lo salta finché ID è aperto.
- La riga di stato si scrive a ogni `/fine`: una frase sul punto in cui è il progetto, per chi non c'era.
  Se la fonte dei task è esterna e risponde 2, salta la riga e prosegui.
- Nell'archivio Chi vale `tu`, `decidi` o `io`: `Claude` è `io`, `Decidi tu` è `decidi`, `Tu: …` è `tu`.
  Un todo bloccato va in FERMO con `ferma`, non con `--chi`. Mai da tu a io o decidi senza un sì.
- Le righe "Attenzione:" vanno alla persona: un todo può aver cambiato numero dopo un merge. Per un numero
  letto da un handoff aggiungi `--titolo-atteso="titolo"`: se il titolo non coincide, la CLI non scrive.
- Il titolo dice l'azione a una persona. Un todo chiesto nella sessione ("ricordami di…") c'è già:
  aggiornalo. Un todo `tu` porta un perché (`--perche`) solo se la persona lo ha detto con parole sue: un
  perché dedotto diventa un limite finto.
