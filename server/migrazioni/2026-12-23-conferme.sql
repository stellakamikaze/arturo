-- La conferma per email di chi si iscrive agli aggiornamenti (23/12/2026, #7780): chiunque può scrivere l'indirizzo di un altro, quindi
-- un indirizzo entra nella newsletter solo dopo il sì dato dal link ricevuto lì. Una riga per indirizzo.
-- Tabella nuova e vuota, nessun dato cambia, e il Worker di prima non la usa. Ordine: migrazione, poi il Worker. Si applica con
--   npx wrangler@4 d1 migrations apply arturo --remote
CREATE TABLE IF NOT EXISTS conferme (
  email_hash TEXT PRIMARY KEY,    -- l'impronta dell'indirizzo in minuscolo, mai l'indirizzo
  chiesta TEXT NOT NULL,          -- il giorno in cui è partita la richiesta
  gettone_hash TEXT NOT NULL UNIQUE,
  confermata TEXT NOT NULL DEFAULT ''  -- il giorno della conferma, vuoto finché manca
);
