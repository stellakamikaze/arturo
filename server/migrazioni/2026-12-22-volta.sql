-- I giorni d'uso di Volta (22/12/2026, #7503): una riga per installazione e giorno, e un secondo invio la riscrive. L'id è di
-- Volta, non quello di Arturo: le due tabelle non si uniscono mai, e Volta non entra nei numeri di Arturo.
-- Tabella nuova, nessun dato cambia. Ordine: migrazione, poi il Worker, poi il mod di Volta. Si applica con
--   npx wrangler@4 d1 migrations apply arturo --remote
CREATE TABLE IF NOT EXISTS volta_giorni (
  installazione TEXT NOT NULL,    -- id casuale creato da Volta dopo il sì, diverso da quello di Arturo
  giorno TEXT NOT NULL,           -- il giorno d'uso sul computer della persona, mai l'ora
  ricevuto_giorno TEXT NOT NULL,  -- il primo giorno in cui il server l'ha ricevuto
  consenso INTEGER NOT NULL,      -- la versione del testo a cui la persona ha detto sì
  app TEXT NOT NULL,
  mod INTEGER NOT NULL,
  sistema TEXT NOT NULL,
  arturo TEXT NOT NULL,           -- no, manda, tace, non-so
  gesti TEXT NOT NULL,            -- in fasce: 0, 1-5, 6-20, 21+
  funzioni TEXT NOT NULL DEFAULT '',  -- nomi dell'elenco chiuso, separati da virgole
  PRIMARY KEY (installazione, giorno)
);
CREATE INDEX IF NOT EXISTS volta_giorni_giorno ON volta_giorni (giorno);
