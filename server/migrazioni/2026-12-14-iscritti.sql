-- Gli iscritti agli aggiornamenti (14/12/2026, #7547): l'email che la persona lascia con `arturo contatto aggiornamenti si`.
-- Nessun id d'installazione: un indirizzo non si lega mai agli eventi d'uso. La riga resta finché la persona si toglie.
-- Tabella nuova, nessun dato cambia. Ordine: migrazione, poi il Worker, poi il client. Si applica con
--   npx wrangler@4 d1 migrations apply arturo --remote
CREATE TABLE IF NOT EXISTS iscritti (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  giorno TEXT NOT NULL,           -- il giorno del consenso, mai l'ora
  consenso INTEGER NOT NULL,      -- la versione del testo a cui la persona ha detto sì (bin/contatto.py)
  nome TEXT NOT NULL DEFAULT '',
  email TEXT NOT NULL,
  codice_hash TEXT NOT NULL UNIQUE
);
