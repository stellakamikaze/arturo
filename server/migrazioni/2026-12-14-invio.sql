-- Le segnalazioni doppie e il conto del giorno (#7544, 14/12/2026). La colonna tiene l'impronta del numero casuale di ogni
-- invio, e l'indice univoco vale solo per le righe che ce l'hanno: quelle di prima e quelle dei client vecchi restano ''.
-- Il secondo indice serve a ogni query che cerca le segnalazioni per giorno di arrivo.
-- Nessun dato cambia. Ordine: migrazione, poi il Worker, poi il client. Si applica con
--   npx wrangler@4 d1 migrations apply arturo --remote
ALTER TABLE segnalazioni ADD COLUMN invio_hash TEXT NOT NULL DEFAULT '';
CREATE UNIQUE INDEX IF NOT EXISTS segnalazioni_invio ON segnalazioni (invio_hash) WHERE invio_hash != '';
CREATE INDEX IF NOT EXISTS segnalazioni_giorno ON segnalazioni (substr(ricevuta, 1, 10));
