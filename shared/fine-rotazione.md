# /fine leggero (`--rotazione`)

Lo stampa `arturo chiusura prepara --rotazione` (#7608, #7750). Una volta al giorno, dalle 18, la stessa chiamata stampa invece
il fine completo e "La rotazione", qui sotto.

**Quando parte.** Lo lancia Claude, mai la persona, a compito chiuso (uno step del piano compiuto o un incarico
finito, con i test verdi e la sonda fatta) e solo a contesto oltre la soglia della rotazione: lo dice l'avviso
CONTEXT WARNING, che porta la cifra (la persona la cambia con `arturo rotazione N`). Dalle 18 parte
anche sotto la soglia, come fine completo del giorno. Sotto la soglia il compito chiuso lascia commit, push e todo
chiuso, e la sessione parte col passo dopo nello stesso contesto. Un compito conta quando ha lasciato una traccia
da salvare: un commit, un file, un documento, una decisione, un todo cambiato. Un'azione senza traccia (accendere
la musica, leggere uno stato) non lo fa partire.

**Fasi del fine leggero:** i passi da 1 a 4. Commit, todo, memoria e handoff partono in un messaggio solo, coi tool in
parallelo. Niente `structural-completeness-reviewer`, uscita degli handoff vecchi, proposte e segnalazioni.

## 1 · File e commit

Ogni file dell'INVENTARIO, più quelli che non ha visto, finisce dove sopravvive a un riavvio (repo, resta dov'è, skill, scarto
dichiarato), mai scratchpad o `/tmp`. Un documento da archiviare resta dov'è e l'handoff lo dice. Le shell in background si
fermano con `TaskStop`, salvo se il passo dopo riprende lo stesso lavoro.

Commit in una riga: `git add -- <file> && git commit -m "<messaggio>" -- <file> && git show --stat --oneline HEAD`. Mai `git
add .` o `-A`, mai `.env` o credenziali, niente riga Co-Authored-By. Con VALIDATE rosso o inconclusivo il codice resta fuori e
l'errore esatto diventa un todo.

## 2 · Todo e handoff

**Todo**, tutti nella stessa chiamata Bash, uno per riga: `python3 ~/.claude/bin/arturo todo aggiungi "verbo e oggetto" --chi io
--priorita media --note "cosa serve per riprendere"`, `todo fatto ID`, `todo nota ID "testo"`, `todo stato "a che punto è, in
una frase" --progetto PROGETTO`. È un todo solo ciò che la persona ha chiesto, o il resto di quel lavoro: al massimo 3 nuovi, più
rilievi in uno. Il resto è una proposta: `todo proponi "verbo e oggetto" --note "perché serve" --genere
controllo|miglioria|documento|pulizia|ricerca|contatto|altro`. Qui non la chiedi: esce al primo avvio con la persona. Un passo di Claude piccolo e reversibile si fa.
Exit 4: c'è già, aggiungi una nota. Exit 5: lascia perdere. Chi vale `tu`,
`decidi` o `io`, e non passa mai da tu a io o decidi senza un sì. Il todo di questa sessione non resta in corso, salvo se il
giro nuovo continua quello.

**Un handoff per giornata e per filone**: scrivilo con Write nel file della riga `HANDOFF:`, mai nel progetto. La tabella `## Task
Pendenti` la aggiunge la chiusura dai todo aperti. Una sezione vuota si toglie.

```markdown
# Session Handoff - AAAA-MM-GG HH:MM
## Progetto
<le righe di INTESTAZIONE> e, se ci sono: - Filone: <nome> · - Piano: <percorso · step N di M fatto>
## Ripartenza
<Tre o quattro frasi per la persona, senza gergo, hash e nomi di file. Con un piano, nomina lo step dopo.>
Prossimo passo: <una azione>, fatto quando <la prova che si può rifare>
## Decisioni
1. <decisione e motivo>
## Vicoli ciechi
- NON fare X: causa Y
## File e materiali
- <file o oggetto> → <posizione finale o esito>
## In sospeso
- <domanda alla persona, decisione rimandata, dubbio>
## Note in attesa del sì
- <riga del CLAUDE.md personale → testo>
```

## 3 · Memoria

Cosa serve fra tre mesi e può ripresentarsi? La scheda si aggiorna solo se manca, o se è cambiato un fatto durevole che
le NOTE DI CLAUDE CODE non hanno: `python3 ~/.claude/bin/arturo memoria scheda <slug> --cosa "<cos'è>" --decisione "<scelta>" --errore "NON fare X: causa Y"`.
Un fatto che vale ovunque è una nota: cerca prima con `arturo memoria cerca`, poi `arturo memoria nota --tipo feedback --nome
<nome> --descrizione "<una riga>" --testo "<il fatto>"`, una chiamata per nota, senza heredoc, e nel testo niente virgolette
doppie, `$` o apici rovesciati. Exit 4: memoria spenta. Exit 5: un segreto, riscrivi senza. Exit 6: la nota c'è già. Mai password,
chiavi o dati sensibili. Le note nuove si salvano senza chiedere: le annuncia la prima chiusura che la persona legge. Un lavoro
consegnato o una risposta arrivata: `arturo esito segna`, come in `~/.claude/shared/fine-completo.md`, FASE 4. Le righe
del `CLAUDE.md` personale vanno sotto `## Note in attesa del sì`: le propone il prossimo `/fine` scritto dalla persona.

## 4 · La chiamata che chiude

Lancia il comando della riga `PER CHIUDERE`, con `; echo "rc=$?"`, `timeout: 600000` e fuori dal sandbox se è acceso. Se si
ferma, l'uscita dice cosa correggere: fallo e rilancialo.

## La rotazione

- **Un rilascio pronto vuole una riapertura vera.** Prima di `ruota` lancia
  `python3 ~/.claude/bin/arturo aggiornamenti riapri; echo "rc=$? job=$CLAUDE_JOB_DIR"`. Con `rc=0` e `job=` pieno
  (sessione in background, su Mac e Linux) chiama `ruota` lo stesso: il mod installa il rilascio, riavvia la
  sessione e riparte dal compito. Con `rc=0` e `job=` vuoto, o su Windows, non ruotare: il `/clear` non chiude
  Claude Code, e il rilascio resta fermo. Chiudi con la riga che stampa e con "chiudi e riapri Claude Code, poi
  scrivi **/inizio <slug>**".
- **Poi la rotazione.** Con la chiusura a `rc=0` scegli il passo dopo. Se è un passo di Claude (Chi `io`), la
  chiusura sono una o due frasi complete ("Ho riscritto il capitolo tre e l'ho salvato. Adesso riparto da solo
  dalle note dell'editor"), con le parole "riparto da solo", che `hooks/continua.py` riconosce. Poi subito la chiamata
  `mcp__arturo__ruota` con `progetto` (lo slug), `compito` (il passo dopo in una frase, poi
  "fatto quando" e la prova: un test verde, un conto che torna, ogni nota dell'editor con una risposta) e `traccia` (cosa
  ha lasciato lo step chiuso: commit, task chiuso, file; vuota se niente di nuovo). È l'ultima
  azione del turno. Mai chiudere con "scrivi /clear e poi /inizio": quel passo lo fa `ruota`.
- **Con la sola domanda alla persona la sessione resta.** Se ogni passo rimasto aspetta lei (una decisione, un
  invio, un pagamento, un accesso, un gesto fisico), fai il fine leggero e non chiamare `ruota`: la domanda va
  nell'handoff, sotto "In sospeso", e nell'ultima riga della chiusura. Alla risposta scrivi la decisione
  nell'handoff, rilancia la chiamata che chiude e ruota sul passo che la risposta apre; se la risposta chiede poco, fallo qui.
- **Con un passo tuo ancora da fare ruoti lo stesso.** La domanda che non lo ferma va sotto "In sospeso" e in
  fondo a `compito` ("alla chiusura chiedi se …"), non nell'ultima riga: `--in-attesa` fermerebbe anche il passo
  tuo. Un messaggio della persona nel turno non ferma la rotazione. Una domanda scritta dopo `ruota` non si perde:
  il mod la porta in `/inizio` con `--in-attesa`. È una rete, non il modo di chiedere.
- **Il mod tiene il conto dei giri.** Dopo due giri di fila senza una traccia nuova, o oltre 10 giri senza un
  messaggio della persona (`ARTURO_ROTAZIONE_GIRI` cambia il tetto), `ruota` risponde "Rotazione fermata".
  Lì non richiami il tool: chiudi con la raccolta dei risultati. Il conto riparte al messaggio dopo.
- **Arturo cambiato a sessione aperta.** In background `ruota` risponde "la sessione si riavvia da sola": chiudi il
  turno, senza chiedere di riaprire. In un terminale normale risponde "Rotazione fermata" e dice come chiudere.
- **Niente rotazione, chiusura normale**, se: la chiusura esce con un codice diverso da 0; non ci sono passi, o resta solo una domanda; il
  tool risponde "Rotazione spenta" o "Rotazione fermata". Il fine leggero resta fatto:
  la chiusura alla persona è la raccolta dei risultati, cioè l'esito, una riga per materiale con la sua
  posizione e il prossimo passo con chi lo fa. Se il tool non c'è (mod spento),
  chiudi con "scrivi **/clear** e poi **/inizio <slug>**".
