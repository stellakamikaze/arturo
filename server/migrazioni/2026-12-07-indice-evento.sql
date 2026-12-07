-- L'indice per tipo di evento (#7284, 7/12/2026): le query con MAX(rowid) per installazione su un solo tipo di evento
-- leggono le righe di quel tipo invece di tutta la tabella. Il 2/12 D1 aveva superato i 5 milioni di righe lette al giorno.
-- Solo un indice nuovo: nessun dato cambia, e si toglie con DROP INDEX eventi_evento. Si applica con
--   npx wrangler@4 d1 migrations apply arturo --remote
CREATE INDEX IF NOT EXISTS eventi_evento ON eventi (evento, installazione, giorno);
