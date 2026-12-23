-- Il database D1 del server di Arturo. Nessuna colonna per l'IP, per scelta.
CREATE TABLE IF NOT EXISTS eventi (
  giorno TEXT NOT NULL,           -- il giorno dell'evento sul computer della persona, mai l'ora
  ricevuto_giorno TEXT NOT NULL,  -- il giorno in cui il server l'ha ricevuto, per i tetti
  installazione TEXT NOT NULL,    -- id casuale creato da Arturo: non è anonimo, vedi docs/privacy.md
  versione TEXT NOT NULL,
  sistema TEXT NOT NULL,
  evento TEXT NOT NULL,
  valore TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS eventi_giorno ON eventi (giorno, evento);
CREATE INDEX IF NOT EXISTS eventi_installazione ON eventi (installazione, ricevuto_giorno);
CREATE INDEX IF NOT EXISTS eventi_ricevuti ON eventi (ricevuto_giorno);
-- Le query che cercano l'ultimo evento di un tipo per installazione (MAX(rowid) ... GROUP BY installazione) leggono
-- solo le righe di quel tipo (#7284, 7/12/2026). Prima rileggevano tutta la tabella.
CREATE INDEX IF NOT EXISTS eventi_evento ON eventi (evento, installazione, giorno);

CREATE TABLE IF NOT EXISTS segnalazioni (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ricevuta TEXT NOT NULL,
  tipo TEXT NOT NULL,
  titolo TEXT NOT NULL,
  testo TEXT NOT NULL,
  versione TEXT NOT NULL DEFAULT '',
  sistema TEXT NOT NULL DEFAULT '',
  installazione TEXT NOT NULL DEFAULT '',
  email_inviata INTEGER NOT NULL DEFAULT 0,
  -- Lo sportello (4/11/2026, server/migrazioni/2026-11-04-sportello.sql): da dove arriva, il pacchetto tecnico
  -- (JSON, svuotato dopo 90 giorni), l'hash del codice della ricevuta, stato e risposta di chi mantiene Arturo,
  -- i seguiti della persona (JSON).
  origine TEXT NOT NULL DEFAULT 'segnala',
  pacchetto TEXT NOT NULL DEFAULT '',
  codice_hash TEXT NOT NULL DEFAULT '',
  stato TEXT NOT NULL DEFAULT 'ricevuta',
  risposta TEXT NOT NULL DEFAULT '',
  versione_fix TEXT NOT NULL DEFAULT '',
  aggiornata TEXT NOT NULL DEFAULT '',
  seguiti TEXT NOT NULL DEFAULT '[]',
  -- Il contatto di chi segnala (10/11/2026, server/migrazioni/2026-11-10-contatto.sql): nome ed email dati con
  -- `arturo contatto`, facoltativi. Si cancellano col ritiro e con la riga, dopo 12 mesi.
  contatto_nome TEXT NOT NULL DEFAULT '',
  contatto_email TEXT NOT NULL DEFAULT '',
  -- L'impronta del numero casuale che il client dà a ogni invio (14/12/2026, server/migrazioni/2026-12-14-invio.sql): un
  -- secondo invio della stessa segnalazione, dopo un guasto, ritrova la riga invece di farne un'altra.
  invio_hash TEXT NOT NULL DEFAULT ''
);
CREATE UNIQUE INDEX IF NOT EXISTS segnalazioni_invio ON segnalazioni (invio_hash) WHERE invio_hash != '';
-- Il tetto del giorno, il recap e la pulizia cercano per giorno di arrivo: senza, ogni segnalazione nuova rileggeva
-- tutta la tabella.
CREATE INDEX IF NOT EXISTS segnalazioni_giorno ON segnalazioni (substr(ricevuta, 1, 10));

CREATE TABLE IF NOT EXISTS contatori (
  giorno TEXT NOT NULL,
  chiave TEXT NOT NULL,
  n INTEGER NOT NULL,
  PRIMARY KEY (giorno, chiave)
);

-- Il modulo di feedback del sito (16/10/2026): solo messaggi scritti. La colonna voce è uscita il 25/10/2026
-- (server/migrazioni/2026-10-25-feedback-senza-voce.sql): nessun vocale era mai arrivato.
CREATE TABLE IF NOT EXISTS feedback (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ricevuto TEXT NOT NULL,
  tipo TEXT NOT NULL,
  testo TEXT NOT NULL DEFAULT '',
  email TEXT NOT NULL DEFAULT ''
);

-- Gli iscritti agli aggiornamenti (14/12/2026, #7547): l'email che la persona lascia con `arturo contatto aggiornamenti si`.
-- Nessun id d'installazione: un indirizzo non si lega mai agli eventi d'uso. La riga resta finché la persona si toglie.
CREATE TABLE IF NOT EXISTS iscritti (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  giorno TEXT NOT NULL,           -- il giorno del consenso, mai l'ora
  consenso INTEGER NOT NULL,      -- la versione del testo a cui la persona ha detto sì (bin/contatto.py)
  nome TEXT NOT NULL DEFAULT '',
  email TEXT NOT NULL,
  codice_hash TEXT NOT NULL UNIQUE
);

-- La conferma per email di un iscritto (23/12/2026, #7780). Vale per l'indirizzo, non per il codice di chi l'ha scritto. Una richiesta
-- senza risposta dura 30 giorni e tiene il posto anche se l'iscrizione se ne va: togliersi e rimettersi non fa partire altre email.
CREATE TABLE IF NOT EXISTS conferme (
  email_hash TEXT PRIMARY KEY,    -- l'impronta dell'indirizzo in minuscolo, mai l'indirizzo
  chiesta TEXT NOT NULL,          -- il giorno in cui è partita la richiesta
  gettone_hash TEXT NOT NULL UNIQUE,
  confermata TEXT NOT NULL DEFAULT ''  -- il giorno della conferma, vuoto finché manca
);

-- Il nome e l'email che la persona lega alla sua installazione con `arturo persona si` (22/12/2026, #7749). È la sola tabella
-- che unisce un indirizzo agli eventi d'uso, e ci entra solo chi ha detto sì a quel testo. La riga se ne va quando la persona la
-- toglie, con `dimentica`, o con l'ultimo evento dell'installazione, dopo 12 mesi.
CREATE TABLE IF NOT EXISTS persone (
  installazione TEXT PRIMARY KEY, -- lo stesso id di eventi
  giorno TEXT NOT NULL,           -- il giorno del consenso, mai l'ora
  consenso INTEGER NOT NULL,      -- la versione del testo a cui la persona ha detto sì (bin/persona.py)
  nome TEXT NOT NULL DEFAULT '',
  email TEXT NOT NULL
);

-- Le installazioni viste dal server in almeno due giorni diversi (23/12/2026): la scrive il Worker prima delle statistiche, che
-- contano solo queste. Si ricava da eventi e non contiene altro che l'id. `dimentica` toglie la riga, la pulizia svuota la tabella.
CREATE TABLE IF NOT EXISTS viste (
  installazione TEXT PRIMARY KEY  -- lo stesso id di eventi
);

-- I giorni d'uso di Volta (22/12/2026, #7503): una riga per installazione e giorno, e un secondo invio la riscrive. L'id è di
-- Volta, non quello di Arturo: le due tabelle non si uniscono mai, e Volta non entra nei numeri di Arturo.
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

-- Lancillotto è dismesso dal 14/11/2026 (#5617): il Worker non crea né legge più eventi_lancillotto, e la tabella
-- è stata cancellata dal database remoto lo stesso giorno.
