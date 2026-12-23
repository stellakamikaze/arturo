-- L'elenco delle installazioni viste dal server in almeno due giorni diversi (23/12/2026, revisione di sicurezza, SV5). Prima
-- entrava nel testo di ogni query, e oltre 100.000 byte D1 la rifiuta: da circa 2.500 installazioni recap e riepilogo si fermavano.
-- Tabella nuova e vuota, nessun dato cambia: la riempie il Worker alla prima lettura (leggiFiltri in archivio.js). Il Worker di
-- prima non la usa. Ordine: migrazione, poi il Worker. Si applica con
--   npx wrangler@4 d1 migrations apply arturo --remote
CREATE TABLE IF NOT EXISTS viste (
  installazione TEXT PRIMARY KEY  -- lo stesso id di eventi
);
