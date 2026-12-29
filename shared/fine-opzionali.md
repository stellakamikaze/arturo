# /fine: gli opzionali

`arturo chiusura prepara --full` stampa questo file. Senza `--full` leggilo quando la condizione di un opzionale è vera.

## A. CLAUDE.md personale

Condizione: `--full`, o la sessione ha prodotto una regola che vale in ogni sessione.

Sale in `~/.claude/CLAUDE.md` solo una di queste:
- una preferenza della persona;
- un freno prima di un'azione con effetti;
- una correzione che si è ripetuta.

Una riga per regola. Le scrivi tutte insieme, comprese quelle in attesa negli handoff vecchi, con un Edit solo e
mai dalla shell. La finestra di conferma mostra le righe ed è il sì della persona: non chiederlo prima in chat. Un
no le lascia fuori, e non le riproponi. Entrano nel commit della FASE 5. Se a chiudere non è la persona, restano
nell'handoff sotto `## Note in attesa del sì`.

## B. Doc staleness

Condizione: `--full`, o la sessione ha toccato documenti `.md`.

Confronta le modifiche con i `.md` del repo. Un documento che descrive codice cambiato e non aggiornato
diventa un todo e una riga della tabella dell'handoff.
