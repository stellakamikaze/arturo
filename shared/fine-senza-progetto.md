# /fine: la sessione senza progetto

`/fine` legge questo file nella FASE 4 solo quando `arturo contesto` dice `cartella: nessuna` o NON TROVATO
(proposta n. 23, #4071). Dal 5/12/2026 sta qui e non in `commands/fine.md`, per tenere il comando sotto i 20 KB.

**Sessione senza progetto.** Se il lavoro riprende nei giorni dopo, lascia un handoff breve: senza, la
persona non ritrova più dove stava. Lo slug viene dal lavoro, non dalla cartella corrente, che qui è la home
o la cartella dei progetti. Scegli un nome di due o tre parole che la persona riconosce ("preventivo-cucina").
Prima lancia `python3 "$ARTURO_CODICE/bin/arturo" contesto <nome>`: se trova un progetto che è lo stesso lavoro, usa
quello, altrimenti scegli un altro nome. Nel blocco di "Dove va l'handoff" della FASE 4 la prima riga diventa
`SLUG="<nome>"`, e così nella FASE 6.

L'handoff breve ha `## Progetto` con `- Nome: <slug> / Cartella: nessuna`, `## Ripartenza`,
`## File e materiali` con la posizione di ogni file e documento, e `## Task Pendenti` coi todo creati con
`--progetto <slug>`. Le altre sezioni entrano solo se hanno qualcosa. La chiusura dice "Per riprendere
scrivi /inizio <slug>" e offre in una riga la cartella di progetto: la crei solo dopo un sì.
