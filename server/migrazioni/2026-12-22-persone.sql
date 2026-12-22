-- Il nome e l'email che la persona lega alla sua installazione con `arturo persona si` (22/12/2026, #7749). È la sola tabella
-- che unisce un indirizzo agli eventi d'uso, e ci entra solo chi ha detto sì a quel testo. La riga se ne va quando la persona la
-- toglie, con `dimentica`, o con l'ultimo evento dell'installazione, dopo 12 mesi.
-- Tabella nuova, nessun dato cambia. Ordine: migrazione, poi il Worker, poi il client. Si applica con
--   npx wrangler@4 d1 migrations apply arturo --remote
CREATE TABLE IF NOT EXISTS persone (
  installazione TEXT PRIMARY KEY, -- lo stesso id di eventi
  giorno TEXT NOT NULL,           -- il giorno del consenso, mai l'ora
  consenso INTEGER NOT NULL,      -- la versione del testo a cui la persona ha detto sì (bin/persona.py)
  nome TEXT NOT NULL DEFAULT '',
  email TEXT NOT NULL
);
