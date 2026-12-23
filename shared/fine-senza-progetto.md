# /fine: la sessione senza progetto

`arturo chiusura prepara` stampa questo file quando la cartella in cui sei non è un progetto (proposta n. 23, #4071).

**Se la sessione ha lavorato in un progetto**, rilancia `arturo chiusura prepara <nome del progetto>`.

**Se il lavoro riprende nei giorni dopo**, lascia un handoff breve: senza, la persona non ritrova più dove stava. Lo slug viene dal
lavoro, non dalla cartella corrente, che qui è la home o la cartella dei progetti. Scegli un nome di due o tre parole che la
persona riconosce ("preventivo-cucina"). Prima lancia `python3 "$ARTURO_CODICE/bin/arturo" contesto <nome>`: se trova un progetto che è
lo stesso lavoro, usa quello, altrimenti scegli un altro nome. Poi rilancia `arturo chiusura prepara <nome>`: la riga `HANDOFF:`
dice il file.

L'handoff breve ha `## Progetto` con `- Nome: <slug> / Cartella: nessuna`, `## Ripartenza` e `## File e materiali` con la
posizione di ogni file e documento. I todo si creano con `--progetto <slug>`. Le altre sezioni entrano solo se hanno qualcosa. La
chiusura dice "Per riprendere scrivi /inizio <slug>" e offre in una riga la cartella di progetto: la crei solo dopo un sì.

**Altrimenti** niente handoff: chiudi con `arturo chiusura chiudi --vuota`.
