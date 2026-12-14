# /fine in Modo rotazione (`--rotazione`)

Lo legge `/fine` solo quando ha `--rotazione` (revisione del 4/12/2026, rilievo n. 56: il corpo di `/fine`
superava i 30 KB, e questa parte serve solo nei giri della rotazione).

Lo lancia Claude, mai la persona, a compito chiuso (uno step del piano compiuto o un incarico finito, con i
test verdi e la sonda fatta) e solo a contesto oltre la soglia della rotazione: lo dice l'avviso CONTEXT
WARNING, che porta la cifra (la persona la cambia con `arturo rotazione N`). Dalle 18 parte
anche sotto la soglia, come fine completo del giorno. È la raccolta dei risultati (handoff del giorno, todo,
memoria, commit). Sotto la soglia il compito chiuso lascia commit, push e todo chiuso, e la sessione parte col
passo dopo nello stesso contesto (23/11/2026: prima partiva a ogni compito chiuso, e sul Mac di chi mantiene
Arturo 136 rotazioni a settimana costavano circa 6 ore). Un compito conta quando ha
lasciato una traccia da salvare: un commit, un file, un documento, una decisione, un todo cambiato.
Un'azione senza traccia (accendere la musica, leggere uno stato) non lo fa partire.
La rotazione è il secondo tempo, quando resta un passo di Claude: dopo la coda il tool `ruota` del mod
`rotazione` fa `/clear` e `/inizio` da solo, e il lavoro riparte sul passo dopo.

- **Una volta al giorno è completo.** Se `~/.claude/data/handoffs/<slug>/.ultimo-fine-completo` non porta la
  data di oggi e sono passate le 18, questo giro segue tutte le fasi, con la coda
  `python3 "$ARTURO_CODICE/bin/fine-coda.py" --rotazione`, poi ruota. Il `/fine` scritto dalla
  persona è sempre completo e non ruota.
- **Fasi del fine leggero:** FASE 1, poi 2, 3 senza `structural-completeness-reviewer`, 4, 5, 7 solo se è
  cambiato un fatto durevole del progetto o se il progetto non ha ancora la scheda, 8, e la 9 con `python3 "$ARTURO_CODICE/bin/fine-coda.py" --leggero`.
  Saltano la FASE 6 (la retention aspetta il fine completo) e la FASE 10.
- **Un handoff per giornata e per filone.** Prima del blocco della FASE 4 lancia
  `python3 "$ARTURO_CODICE/bin/fine-assorbi.py" --rotazione --slug "<slug>" --filone "<filone>"`, col filone della riga
  `- Filone:` che scriverai (senza filone togli l'opzione). Con `RISCRIVI: <file>` leggi quel file, tieni le sue
  decisioni e i vicoli ciechi che valgono ancora, riscrivilo e aggiorna la riga `- Sessione:`. Con `NUOVO` ne
  nasce uno, con `- Rotazione: <AAAA-MM-GG>` sotto `- Sessione:`. Non riscrivere mai l'handoff di un altro filone.
- **Il piano sopravvive al /clear.** Se la sessione lavora su un piano, l'handoff porta
  `- Piano: <percorso in ~/.claude/plans/> · step <N> di <M> fatto`, e la Ripartenza nomina lo step dopo.
- **Le note si salvano anche qui, e si annunciano dopo.** Nel fine leggero la FASE 8 salva le note nuove
  con `arturo memoria nota` come sempre, ma non lancia `ricordate --annuncia`: le annuncia la prima chiusura
  che la persona legge. Solo le righe del `CLAUDE.md` personale vanno nella sezione `## Note in attesa del
  sì` dell'handoff, col testo. Il prossimo `/fine` scritto dalla persona le propone.
- **Poi la rotazione.** Con la coda a `rc=0` scegli il passo dopo. Se è un passo di Claude (Chi `io`), la
  chiusura sono una o due frasi complete ("Ho riscritto il capitolo tre e l'ho salvato. Adesso riparto da solo
  dalle note dell'editor"), con le parole "riparto da solo", che `hooks/continua.py` riconosce. Poi subito la chiamata
  `mcp__arturo__ruota` con `progetto` (lo slug), `compito` (il passo dopo in una frase) e `traccia` (cosa
  ha lasciato lo step chiuso: commit, task chiuso, file; vuota se niente di nuovo). È l'ultima
  azione del turno. Mai chiudere con "scrivi /clear e poi /inizio": quel passo lo fa `ruota`.
- **Il mod tiene il conto dei giri.** Dopo due giri di fila senza una traccia nuova, o oltre 10 giri senza un
  messaggio della persona (`ARTURO_ROTAZIONE_GIRI` cambia il tetto), `ruota` risponde "Rotazione fermata".
  Lì non richiami il tool: chiudi con la raccolta dei risultati. Il conto riparte al messaggio dopo.
- **Un rilascio pronto vuole una riapertura vera.** Prima di `ruota` lancia
  `python3 "$ARTURO_CODICE/bin/arturo" aggiornamenti riapri`. Con uscita 0 non ruotare: il `/clear` non chiude Claude
  Code, e il rilascio resta fermo. Chiudi con la riga che stampa e con "chiudi e riapri Claude Code, poi
  scrivi **/inizio <slug>**".
- **Con la sola domanda alla persona la sessione resta.** Se ogni passo rimasto aspetta lei (una decisione, un
  invio, un pagamento, un accesso, un gesto fisico), fai il fine leggero e non chiamare `ruota`: la domanda va
  nell'handoff, sotto "In sospeso", e nell'ultima riga della chiusura. Alla risposta scrivi la decisione
  nell'handoff, rilancia la coda e ruota sul passo che la risposta apre; se la risposta chiede poco, fallo qui.
  Una sessione nuova aperta solo per rifare la domanda costava un avvio intero e non faceva niente (#7538,
  14/12/2026: 25 sessioni in 18 giorni).
- **Con un passo tuo ancora da fare ruoti lo stesso.** La domanda che non lo ferma va sotto "In sospeso" e in
  fondo a `compito` ("alla chiusura chiedi se …"), non nell'ultima riga: `--in-attesa` fermerebbe anche il passo
  tuo. Un messaggio della persona nel turno non ferma la rotazione.
- **Una domanda scritta dopo `ruota` non si perde.** Il mod la porta in `/inizio` con `--in-attesa`, anche se
  c'è testo nella casella, e la sessione nuova si ferma lì e la rifà. È una rete, non il modo di chiedere.
- **Niente rotazione, chiusura normale**, se: la coda esce con un codice diverso da 0; non ci sono passi, o resta solo una domanda; il
  tool risponde "Rotazione spenta" o "Rotazione fermata". Il fine leggero resta fatto:
  la chiusura alla persona è la raccolta dei risultati, cioè l'esito, una riga per materiale con la sua
  posizione e il prossimo passo con chi lo fa. Se il tool non c'è (mod spento),
  chiudi con "scrivi **/clear** e poi **/inizio <slug>**".
