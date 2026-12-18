# /fine leggero (`--rotazione`)

`/fine` legge solo questo file quando ha `--rotazione` (#7608, 16/12/2026: prima caricava anche tutte le fasi
del completo). Il completo sta in `$ARTURO_CODICE/shared/fine-completo.md`.

**Quando parte.** Lo lancia Claude, mai la persona, a compito chiuso (uno step del piano compiuto o un incarico
finito, con i test verdi e la sonda fatta) e solo a contesto oltre la soglia della rotazione: lo dice l'avviso
CONTEXT WARNING, che porta la cifra (la persona la cambia con `arturo rotazione N`). Dalle 18 parte
anche sotto la soglia, come fine completo del giorno. Sotto la soglia il compito chiuso lascia commit, push e todo
chiuso, e la sessione parte col passo dopo nello stesso contesto. Un compito conta quando ha lasciato una traccia
da salvare: un commit, un file, un documento, una decisione, un todo cambiato. Un'azione senza traccia (accendere
la musica, leggere uno stato) non lo fa partire.

- **Una volta al giorno è completo.** Se `~/.claude/data/handoffs/<slug>/.ultimo-fine-completo` non porta la
  data di oggi e sono passate le 18, leggi `$ARTURO_CODICE/shared/fine-completo.md` e segui tutte le sue fasi, con la coda
  `python3 "$ARTURO_CODICE/bin/fine-coda.py" --rotazione`. Poi torna a "La rotazione", qui sotto.
- **Fasi del fine leggero:** i passi da 1 a 5. Niente `structural-completeness-reviewer`, retention (aspetta il
  fine completo), proposte della memoria e proposta per Arturo.

## 1 · Inventario e file

Slug e cartella sono quelli di `/inizio`; se mancano, `python3 "$ARTURO_CODICE/bin/arturo" contesto`. Poi
`git status --short`, `TaskList` e, col `timeout` del tool Bash a 600000:

`python3 "$ARTURO_CODICE/bin/inventario-sessione.py"; echo "rc=$?"`

Con `rc=2` o `rc=124` non rilanciarlo: ricostruisci l'elenco dalla conversazione e dillo nella chiusura. Aggiungi i
file scritti via Bash. Ogni file ha un destino che sopravvive a un riavvio (repo, resta dov'è, skill, scarto
dichiarato), mai scratchpad o `/tmp`. Un documento da archiviare resta dov'è e l'handoff lo dice. Le shell in
background si fermano con `TaskStop`, salvo se il passo dopo riprende lo stesso lavoro.

## 2 · Commit del progetto

Prima del codice applica `$ARTURO_CODICE/shared/validation-gate.md` con **mode=quick**. Rosso o inconclusivo: il codice resta
fuori e l'errore esatto diventa un todo. `git add -- <file>` e `git commit -m "<messaggio>" -- <file>`, mai
`git add .` o `-A`, mai `.env` o credenziali, dopo aver letto `git diff --cached --stat` e cercato i marcatori di
conflitto. Niente riga Co-Authored-By. In un worktree segui prima `$ARTURO_CODICE/shared/fine-worktree.md`.

## 3 · Todo e handoff

**Todo**, prima dell'handoff: `python3 "$ARTURO_CODICE/bin/arturo" todo --progetto .` mostra cosa c'è già. Poi `todo aggiungi
"verbo e oggetto" --chi io --priorita media --note "cosa serve per riprendere"`, `todo fatto ID`, `todo nota ID
"testo"`, `todo stato "a che punto è il progetto, in una frase"`. Un passo di Claude piccolo e reversibile si fa e
non diventa un todo. Più rilievi stanno in un solo todo, e i todo nuovi sono al massimo 3. Con exit 4 ce n'è già uno
quasi uguale: aggiungi una nota a quello. Nell'archivio Chi vale `tu`, `decidi` o `io`, e non passa mai da tu a io o
decidi senza un sì. Il todo di questa sessione non resta in corso, salvo se il giro nuovo continua quello.

**Un handoff per giornata e per filone**, solo in `data/handoffs/<slug>/` della config, mai nel progetto:

`python3 "$ARTURO_CODICE/bin/fine-assorbi.py" --rotazione --slug "<slug>" --filone "<filone>"`

Il filone è quello della riga `- Filone:` che scriverai (senza filone togli l'opzione). Con `RISCRIVI: <file>` leggi
quel file, tieni le sue decisioni e i vicoli ciechi che valgono ancora, riscrivilo e aggiorna la riga `- Sessione:`.
Con `NUOVO` il nome lo dà `python3 "$ARTURO_CODICE/bin/handoff-nome.py" --prenota <cartella>`. Non riscrivere mai l'handoff di
un altro filone. Senza progetto leggi `$ARTURO_CODICE/shared/fine-senza-progetto.md`.

```markdown
# Session Handoff - AAAA-MM-GG HH:MM
## Progetto
- Nome: <slug> / Branch: <branch> / Status: in progress|completato|bloccato
- Filone: <solo se il progetto ne ha più di uno>
- Sessione: <valore di $CLAUDE_CODE_SESSION_ID>
- Rotazione: <AAAA-MM-GG>
- Piano: <solo se c'è: percorso in ~/.claude/plans/> · step <N> di <M> fatto
- Ultimo commit: <hash - messaggio>
## Ripartenza
<Tre o quattro frasi per la persona, senza gergo, hash e nomi di file. Con un piano, nomina lo step dopo.>
Prossimo passo: <una azione>
## Decisioni
1. <decisione e motivo>
## Vicoli ciechi
- NON fare X: causa Y
## File e materiali
- <file o oggetto> → <posizione finale o esito>
## Task Pendenti
| ID | Progetto | Priorità | Task | Status | Descrizione | Chi |
|----|----------|----------|------|--------|-------------|-----|
| #4 | libro | alta | Rileggere il capitolo tre | da fare | Mancano le note dell'editor | Claude |
## In sospeso
- <domanda alla persona, decisione rimandata, dubbio>
## Note in attesa del sì
- <riga del CLAUDE.md personale → testo>
```

La sezione `## Task Pendenti` c'è sempre, con tutti i todo aperti del progetto o la frase "Nessun task pendente".
Status `da fare|in corso|fermo`, priorità `alta|media|bassa`. Chi è l'ultima colonna: `Claude`, `Decidi tu` o
`Tu: <gesto>`. Poi il gate, finché è verde: `bash "$ARTURO_CODICE/bin/handoff-gate.sh" "<handoff>"; echo "rc=$?"`.

## 4 · Memoria

Cosa serve fra tre mesi e può ripresentarsi? Un fatto del progetto va nel suo `CLAUDE.md`. La scheda si aggiorna solo se
è cambiato un fatto durevole del progetto o se il progetto non ha ancora la scheda: `python3 "$ARTURO_CODICE/bin/arturo" memoria
scheda <slug> --cosa "<cos'è>" --decisione "<scelta>" --errore "NON fare X: causa Y"`. Un fatto che vale ovunque è una
nota: cerca prima con `arturo memoria cerca`, poi `arturo memoria nota --tipo feedback --nome <nome> --descrizione "<una
riga>" --testo "<il fatto>"`, una chiamata per nota, senza heredoc, e nel testo niente virgolette doppie, `$` o apici
rovesciati. Exit 4: memoria spenta. Exit 5: un segreto, riscrivi senza. Exit 6: la nota c'è già.
Mai password, chiavi o dati sensibili. Le note nuove si salvano senza chiedere, ma il fine leggero non lancia `ricordate --annuncia`:
le annuncia la prima chiusura che la persona legge. Solo le righe del `CLAUDE.md` personale vanno nella sezione
`## Note in attesa del sì` dell'handoff: il prossimo `/fine` scritto dalla persona le propone.

## 5 · Coda

Col `timeout` del tool Bash a 600000, e fuori dal sandbox se è acceso:

`python3 "$ARTURO_CODICE/bin/fine-coda.py" --avvisi; echo "rc=$?"` e poi `python3 "$ARTURO_CODICE/bin/fine-coda.py" --leggero; echo "rc=$?"`

Con exit 0 di `--avvisi` manda un `SendMessage` a ogni sessione delle righe `AVVISA`. Con un `rc=` diverso da 0 della
coda, o con `SKILL TUE NON SALVATE`, `FILE TUOI NON SALVATI` o `SEGRETO`, leggi `$ARTURO_CODICE/shared/fine-coda-casi.md`.

## La rotazione

- **Un rilascio pronto vuole una riapertura vera.** Prima di `ruota` lancia
  `python3 "$ARTURO_CODICE/bin/arturo" aggiornamenti riapri; echo "rc=$? job=$CLAUDE_JOB_DIR"`. Con `rc=0` e `job=` pieno
  (sessione in background, su Mac e Linux) chiama `ruota` lo stesso: il mod installa il rilascio, riavvia la
  sessione e riparte dal compito. Con `rc=0` e `job=` vuoto, o su Windows, non ruotare: il `/clear` non chiude
  Claude Code, e il rilascio resta fermo. Chiudi con la riga che stampa e con "chiudi e riapri Claude Code, poi
  scrivi **/inizio <slug>**".
- **Poi la rotazione.** Con la coda a `rc=0` scegli il passo dopo. Se è un passo di Claude (Chi `io`), la
  chiusura sono una o due frasi complete ("Ho riscritto il capitolo tre e l'ho salvato. Adesso riparto da solo
  dalle note dell'editor"), con le parole "riparto da solo", che `hooks/continua.py` riconosce. Poi subito la chiamata
  `mcp__arturo__ruota` con `progetto` (lo slug), `compito` (il passo dopo in una frase) e `traccia` (cosa
  ha lasciato lo step chiuso: commit, task chiuso, file; vuota se niente di nuovo). È l'ultima
  azione del turno. Mai chiudere con "scrivi /clear e poi /inizio": quel passo lo fa `ruota`.
- **Con la sola domanda alla persona la sessione resta.** Se ogni passo rimasto aspetta lei (una decisione, un
  invio, un pagamento, un accesso, un gesto fisico), fai il fine leggero e non chiamare `ruota`: la domanda va
  nell'handoff, sotto "In sospeso", e nell'ultima riga della chiusura. Alla risposta scrivi la decisione
  nell'handoff, rilancia la coda e ruota sul passo che la risposta apre; se la risposta chiede poco, fallo qui.
- **Con un passo tuo ancora da fare ruoti lo stesso.** La domanda che non lo ferma va sotto "In sospeso" e in
  fondo a `compito` ("alla chiusura chiedi se …"), non nell'ultima riga: `--in-attesa` fermerebbe anche il passo
  tuo. Un messaggio della persona nel turno non ferma la rotazione. Una domanda scritta dopo `ruota` non si perde:
  il mod la porta in `/inizio` con `--in-attesa`. È una rete, non il modo di chiedere.
- **Il mod tiene il conto dei giri.** Dopo due giri di fila senza una traccia nuova, o oltre 10 giri senza un
  messaggio della persona (`ARTURO_ROTAZIONE_GIRI` cambia il tetto), `ruota` risponde "Rotazione fermata".
  Lì non richiami il tool: chiudi con la raccolta dei risultati. Il conto riparte al messaggio dopo.
- **Arturo cambiato a sessione aperta.** In background `ruota` risponde "la sessione si riavvia da sola": chiudi il
  turno, senza chiedere di riaprire. In un terminale normale risponde "Rotazione fermata" e dice come chiudere.
- **Niente rotazione, chiusura normale**, se: la coda esce con un codice diverso da 0; non ci sono passi, o resta solo una domanda; il
  tool risponde "Rotazione spenta" o "Rotazione fermata". Il fine leggero resta fatto:
  la chiusura alla persona è la raccolta dei risultati, cioè l'esito, una riga per materiale con la sua
  posizione e il prossimo passo con chi lo fa. Se il tool non c'è (mod spento),
  chiudi con "scrivi **/clear** e poi **/inizio <slug>**".
