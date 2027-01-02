// L'archivio del server di Arturo: le query su D1. Separato da worker.js, che importa cloudflare:email,
// così test-sql.mjs prova le query vere su SQLite con node, senza Cloudflare.
import { LIMITI, ritenzione, calcolaIndietro, sconosciute, derivaPubblica, tempoPrimoFine, giornoMeno, improntaEmail } from "./logica.js";

// v2026-10-15: da qui /setup manda i suoi eventi alla telemetria.
const SETUP_DAL = "2026-10-15";

// Le statistiche delle guardie contano solo le installazioni che il server ha visto in almeno
// LIMITI.giorniGuardie giorni diversi (17/10/2026, #3507). Chiunque può mandare eventi con un id nuovo: un
// lotto di un giorno solo non deve bastare a far sembrare inutile una guardia. Il giorno è quello in cui il
// server ha ricevuto il lotto, che il client non sceglie.
// Dal 24/10/2026 lo stesso filtro vale per comandi, setup, versioni di Claude Code e aggiornamenti non applicati:
// sono i numeri che decidono cosa correggere, e un id inventato li spostava come spostava le guardie.
// Dal 7/12/2026 (#7284) l'elenco si calcola una volta per richiesta: la sottoquery su eventi rileggeva tutta la tabella in ognuna
// delle venti query che la usano, e il 2/12 D1 ha superato i 5 milioni di righe lette.
// Dal 23/12/2026 l'elenco sta nella tabella viste, e le query ci cercano l'id con l'indice. Prima entrava nel loro testo, e D1
// rifiuta una query oltre 100.000 byte: 50 id inventati al giorno fermavano recap e riepilogo in un mese. Si aggiungono solo gli
// id nuovi. Chi scende sotto i due giorni può farlo solo con la pulizia, che svuota la tabella. Un id che non ha la forma
// controllata all'arrivo (ID in logica.js) resta fuori.
const SQL_VISTE = `INSERT OR IGNORE INTO viste (installazione) SELECT installazione FROM eventi
  WHERE length(installazione) BETWEEN 8 AND 64 AND installazione NOT GLOB '*[^A-Za-z0-9-]*'
  GROUP BY installazione HAVING COUNT(DISTINCT ricevuto_giorno) >= ${Number(LIMITI.giorniGuardie)}`;

// Le installazioni di chi mantiene Arturo (revisione del 22/11/2026, A6): le prime 8 cifre dell'id, dalla var del Worker
// INSTALLAZIONI_INTERNE. Fanno quasi metà delle sessioni, e spostavano i numeri che decidono cosa correggere: "Dove
// migliorare", memoria, comandi e guardie le lasciano fuori. Le rimaste indietro e i guasti (config, banchi) no.
// Dal 12/12/2026 (#7503) anche ritenzione, primo /fine e testata dei riepiloghi.
// Solo esadecimali di 8 caratteri: l'elenco entra nella query come testo, mai un valore che arriva da una richiesta.
export function interneValide(elenco) {
  const lista = Array.isArray(elenco) ? elenco : String(elenco || "").split(/[^0-9A-Za-z]+/);
  return [...new Set(lista.map((x) => String(x).trim().toLowerCase()).filter((x) => /^[0-9a-f]{8}$/.test(x)))].sort();
}

// Un giorno è della persona (12/12/2026, #7503) se in quel giorno c'è un comando, una fase di /setup o dei messaggi suoi.
// Si usa in una query raggruppata per installazione e giorno. La rotazione lancia /inizio da sola, e nella sessione che
// apre il suo messaggio conta come un turno: /inizio e i turni "1" contano solo oltre il numero delle rotazioni. Così il
// conto vale anche per gli eventi già arrivati e per le versioni che non mandano `inizio`. Sessioni, versione di Claude
// Code, banchi, deriva e aggiornamenti non dicono niente su chi c'era. Una sessione lunga manda i turni solo alla chiusura:
// per questo c'è `attiva`, al primo messaggio del giorno. Le altre regole restano per le versioni che non lo mandano.
const ROTAZIONI = "SUM(evento = 'inizio' AND valore = 'rotazione')";
const PERSONA = `(SUM(evento IN ('setup', 'attiva') OR (evento = 'comando' AND valore <> 'inizio') OR (evento = 'turni' AND valore <> '1')
    OR (evento = 'inizio' AND valore = 'persona')) > 0
  OR SUM(evento = 'comando' AND valore = 'inizio') > ${ROTAZIONI} OR SUM(evento = 'turni' AND valore = '1') > ${ROTAZIONI})`;

// I comandi della persona da righe { installazione, valore, n }: da /inizio si tolgono le rotazioni della stessa
// installazione ({ installazione, n }). Prima la classifica gonfiava /inizio quanto più Arturo ruotava da solo.
function senzaRotazioni(comandi, rotazioni) {
  const giri = new Map(rotazioni.map((x) => [x.installazione, x.n]));
  return comandi.map((x) => (x.valore === "inizio" ? { ...x, n: x.n - (giri.get(x.installazione) || 0) } : x)).filter((x) => x.n > 0);
}

// Cercavano un'intestazione che l'hook non stampa più, e mandano `richiamo` sempre a zero (12/12/2026, #7503).
const RICHIAMO_ROTTO = "versione NOT IN ('v0.2.32', 'v0.2.33')";

// I contatori che portano l'id di un'installazione dopo i due punti: dimentica() cancella solo questi (23/12/2026). Prima
// guardava solo la parte dopo i due punti, e l'id inventato "download" azzerava "sito:download". Il caso Q29 legge logica.js e
// si ferma se nasce un contatore con un id che manca qui.
export const CONTATORI_CON_ID = ["rotta", "setup-fine", "segnala", "indietro"];

const TETTO_USO = 200;

// Le righe con un giorno che non esiste ("2026-12-00"), arrivate prima del 23/12/2026, restano fuori dai conti sulle date. In
// SQLite date() dà NULL per quel giorno, e un altro giorno per "2026-11-31".
const GIORNO_VERO = "date(giorno) = giorno";

// Il lunedì della settimana di un giorno AAAA-MM-GG.
const lunediDi = (giorno) => giornoMeno(giorno, (new Date(`${giorno}T12:00:00Z`).getUTCDay() + 6) % 7);

export function archivio(db, { interne = [] } = {}) {
  const fuori = interneValide(interne);
  // Senza le installazioni di chi mantiene Arturo, ma con chi è stato visto un giorno solo, che ESTERNE scarta.
  const ELENCO_INTERNE = fuori.map((x) => `'${x}'`).join(", ");
  const NON_INTERNE = `substr(installazione, 1, 8) NOT IN (${ELENCO_INTERNE})`;
  // I filtri VISTE ed ESTERNE: la tabella viste si aggiorna alla prima query che li usa, e di nuovo dopo una scrittura.
  let filtri = null;
  const leggiFiltri = async () => {
    if (filtri) return filtri;
    await db.prepare(SQL_VISTE).run();
    const VISTE = "installazione IN (SELECT installazione FROM viste)";
    const ESTERNE = `${VISTE} AND ${NON_INTERNE}`;
    filtri = { VISTE, ESTERNE };
    return filtri;
  };
  const iscritta = async (email) => Boolean(await db.prepare("SELECT 1 AS c FROM iscritti WHERE lower(email) = lower(?) LIMIT 1").bind(email).first());
  // Uscita l'ultima iscrizione di un indirizzo, la conferma non vale più: chi ce lo riscrive non lo fa rientrare. Una richiesta
  // senza risposta invece resta fino alla scadenza, così togliersi e rimettersi non fa partire altre email.
  const scordaConferma = async (email) => {
    if (!await iscritta(email)) {
      await db.prepare("DELETE FROM conferme WHERE email_hash = ? AND confermata <> ''").bind(await improntaEmail(email)).run();
    }
  };
  return {
    // Gli eventi del giorno di un'installazione. Il totale di tutte sta nel contatore "eventi".
    async contaEventi(installazione, giorno) {
      const r = await db.prepare("SELECT COUNT(*) AS n FROM eventi WHERE installazione = ? AND ricevuto_giorno = ?").bind(installazione, giorno).first();
      return r ? r.n : 0;
    },
    // Vero se dall'installazione non è mai arrivato niente: è la prima volta che Arturo gira lì.
    async installazioneNuova(installazione) {
      return !(await db.prepare("SELECT 1 AS x FROM eventi WHERE installazione = ? LIMIT 1").bind(installazione).first());
    },
    // Vero se i suoi eventi sono arrivati in almeno due giorni diversi (LIMITI.giorniGuardie): il primo e l'ultimo giorno di
    // arrivo, letti dall'indice, senza scorrere gli eventi dell'installazione.
    async vistaInPiuGiorni(installazione) {
      const r = await db.prepare(`SELECT (SELECT MIN(ricevuto_giorno) FROM eventi WHERE installazione = ?)
        < (SELECT MAX(ricevuto_giorno) FROM eventi WHERE installazione = ?) AS x`).bind(installazione, installazione).first();
      return Boolean(r && r.x);
    },
    async scriviEventi(righe, ricevuto) {
      filtri = null;
      const giorno = ricevuto.slice(0, 10);
      const insert = db.prepare(
        "INSERT INTO eventi (giorno, ricevuto_giorno, installazione, versione, sistema, evento, valore) VALUES (?, ?, ?, ?, ?, ?, ?)");
      await db.batch(righe.map((x) => insert.bind(x.giorno, giorno, x.installazione, x.versione, x.sistema, x.evento, x.valore)));
    },
    async contaSegnalazioni(giorno) {
      const r = await db.prepare("SELECT COUNT(*) AS n FROM segnalazioni WHERE substr(ricevuta, 1, 10) = ?").bind(giorno).first();
      return r ? r.n : 0;
    },
    async salvaSegnalazione(s, ricevuta) {
      const r = await db.prepare(
        `INSERT INTO segnalazioni (ricevuta, tipo, titolo, testo, versione, sistema, installazione, origine, pacchetto, codice_hash,
         contatto_nome, contatto_email, invio_hash, stato, aggiornata)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ricevuta', ?) ON CONFLICT DO NOTHING RETURNING id`)
        .bind(ricevuta, s.tipo, s.titolo, s.testo, s.versione, s.sistema, s.installazione, s.origine || "segnala",
          s.pacchetto || "", s.codice_hash || "", s.contatto_nome || "", s.contatto_email || "", s.invio_hash || "", ricevuta).first();
      return r ? r.id : null;
    },
    // Il numero di una segnalazione già salvata con lo stesso invio (14/12/2026, #7544, T07), o null.
    async numeroInvio(invioHash) {
      const r = await db.prepare("SELECT id FROM segnalazioni WHERE invio_hash = ? AND invio_hash != ''").bind(invioHash).first();
      return r ? r.id : null;
    },
    // Lo sportello (4/11/2026, #3925): la riga che serve a controllare il codice e a rispondere alla persona.
    async contributo(id) {
      return await db.prepare(
        "SELECT id, codice_hash, stato, risposta, versione_fix, aggiornata, seguiti FROM segnalazioni WHERE id = ?")
        .bind(id).first() || null;
    },
    // Una segnalazione ritirata non cambia più (#7544, T04): torna null, come per un numero che non c'è.
    async aggiornaContributo(id, cambi, quando) {
      const campi = ["stato", "risposta", "versione_fix"].filter((c) => cambi[c] !== undefined);
      const r = await db.prepare(`UPDATE segnalazioni SET ${campi.map((c) => `${c} = ?`).join(", ")}, aggiornata = ?
        WHERE id = ? AND stato != 'ritirata' RETURNING id`).bind(...campi.map((c) => cambi[c]), quando, id).first();
      return r ? await this.contributo(id) : null;
    },
    // Scrive solo sopra la riga che chi chiama ha letto: vero se è ancora quella (#7544, T04). Prima un ritiro arrivato fra
    // la lettura e la scrittura spariva, e tornavano anche le aggiunte che il ritiro aveva cancellato.
    async seguitoContributo(id, seguiti, stato, quando, letta) {
      return Boolean(await db.prepare(
        "UPDATE segnalazioni SET seguiti = ?, stato = ?, aggiornata = ? WHERE id = ? AND stato = ? AND seguiti = ? RETURNING id")
        .bind(seguiti, stato, quando, id, letta.stato, letta.seguiti).first());
    },
    // Ritirata: resta il numero, con tipo e data, perché NOVITA e le risposte lo citano. Restano anche le impronte del codice
    // e dell'invio: la prima fa rileggere "ritirata" a chi ha la ricevuta, la seconda ferma un secondo invio dello stesso
    // testo. Il resto si cancella, dal 14/12/2026 anche versione, sistema, origine e versione della correzione.
    // Dal 24/12/2026 il numero va anche in "copie:<numero>", come per dimentica: l'email può portare il testo, e va tolta.
    async ritiraContributo(id, quando) {
      await db.batch([db.prepare(
        "INSERT INTO contatori (giorno, chiave, n) VALUES (?, ?, 1) ON CONFLICT (giorno, chiave) DO UPDATE SET n = n + 1")
        .bind(quando.slice(0, 10), `copie:${Number(id)}`), db.prepare(
        `UPDATE segnalazioni SET titolo = '(ritirata)', testo = '', pacchetto = '', seguiti = '[]', installazione = '',
         contatto_nome = '', contatto_email = '', risposta = '', versione = '', sistema = '', origine = '', versione_fix = '',
         stato = 'ritirata', aggiornata = ? WHERE id = ?`).bind(quando, id)]);
    },
    // La cancellazione chiesta dalla persona (20/11/2026, #4793): eventi, segnalazioni collegate e i contatori con l'id
    // nella chiave (rotta:<id> del giorno, setup-fine:<id> per sempre). Torna quanti eventi e i numeri delle segnalazioni.
    // I numeri vanno anche nei contatori "copie:<numero>", senza l'id: il cron li manda a chi mantiene Arturo e poi li toglie.
    async dimentica(installazione, giorno) {
      filtri = null;
      const n = await db.prepare("SELECT COUNT(*) AS n FROM eventi WHERE installazione = ?").bind(installazione).first();
      const s = await db.prepare("SELECT id FROM segnalazioni WHERE installazione = ? ORDER BY id").bind(installazione).all();
      const v = await db.prepare("SELECT COUNT(*) AS n FROM volta_giorni WHERE installazione = ?").bind(installazione).first();
      await db.batch([
        db.prepare(`INSERT OR IGNORE INTO contatori (giorno, chiave, n)
          SELECT ?, 'copie:' || id, 1 FROM segnalazioni WHERE installazione = ?`).bind(giorno, installazione),
        db.prepare("DELETE FROM eventi WHERE installazione = ?").bind(installazione),
        db.prepare("DELETE FROM segnalazioni WHERE installazione = ?").bind(installazione),
        db.prepare("DELETE FROM persone WHERE installazione = ?").bind(installazione),
        db.prepare("DELETE FROM volta_giorni WHERE installazione = ?").bind(installazione),
        db.prepare("DELETE FROM viste WHERE installazione = ?").bind(installazione),
        db.prepare(`DELETE FROM contatori WHERE chiave IN (${CONTATORI_CON_ID.map(() => "?").join(", ")})`)
          .bind(...CONTATORI_CON_ID.map((c) => `${c}:${installazione}`)),
      ]);
      return { eventi: n ? n.n : 0, segnalazioni: (s.results || []).map((r) => r.id), volta: v ? v.n : 0 };
    },
    // Le segnalazioni cancellate con dimentica() di cui chi mantiene Arturo non ha ancora ricevuto i numeri (#7544, T08).
    async copieDaTogliere() {
      const r = await db.prepare("SELECT DISTINCT CAST(substr(chiave, 7) AS INTEGER) AS n FROM contatori WHERE chiave LIKE 'copie:%' ORDER BY n").all();
      return r.results.map((x) => x.n);
    },
    async copieAvvisate(numeri) {
      await db.batch(numeri.map((n) => db.prepare("DELETE FROM contatori WHERE chiave = ?").bind(`copie:${Number(n)}`)));
    },
    async svuotaPacchetti(fino) {
      await db.prepare("UPDATE segnalazioni SET pacchetto = '' WHERE pacchetto != '' AND substr(ricevuta, 1, 10) <= ?").bind(fino).run();
    },
    // Vero solo la prima volta che la chiave compare nel giorno: un avviso al giorno, non uno per lotto.
    async primaVolta(giorno, chiave) {
      const r = await db.prepare(
        "INSERT INTO contatori (giorno, chiave, n) VALUES (?, ?, 1) ON CONFLICT (giorno, chiave) DO UPDATE SET n = n + 1 RETURNING n")
        .bind(giorno, chiave).first();
      return r.n === 1;
    },
    // Il valore di un contatore del giorno, senza scrivere (31/12/2026): zero se non c'è.
    async conta(giorno, chiave) {
      const r = await db.prepare("SELECT n FROM contatori WHERE giorno = ? AND chiave = ?").bind(giorno, chiave).first();
      return r ? r.n : 0;
    },
    // Un contatore del giorno: torna il valore dopo l'aggiunta. Tiene i tetti di eventi, email, avvisi, feedback e download.
    async incrementa(giorno, chiave, quanti = 1) {
      const r = await db.prepare(
        "INSERT INTO contatori (giorno, chiave, n) VALUES (?, ?, ?) ON CONFLICT (giorno, chiave) DO UPDATE SET n = n + excluded.n RETURNING n")
        .bind(giorno, chiave, quanti).first();
      return r.n;
    },
    async salvaFeedback(f, ricevuta) {
      const r = await db.prepare(
        "INSERT INTO feedback (ricevuto, tipo, testo, email) VALUES (?, ?, ?, ?) RETURNING id")
        .bind(ricevuta, f.tipo, f.testo, f.email).first();
      return r.id;
    },
    // Per la pagina privata (27/10/2026): l'elenco senza il testo, le più recenti prima, e una segnalazione intera.
    async segnalazioni(limite) {
      const r = await db.prepare(
        `SELECT id, ricevuta, tipo, titolo, versione, sistema, installazione, email_inviata, origine, stato, aggiornata,
         contatto_nome FROM segnalazioni ORDER BY id DESC LIMIT ?`)
        .bind(limite).all();
      return r.results || [];
    },
    async segnalazione(id) {
      return await db.prepare(
        `SELECT id, ricevuta, tipo, titolo, testo, versione, sistema, installazione, email_inviata, origine, pacchetto, stato,
         risposta, versione_fix, aggiornata, seguiti, contatto_nome, contatto_email FROM segnalazioni WHERE id = ?`)
        .bind(id).first() || null;
    },
    async segnaEmail(id) {
      await db.prepare("UPDATE segnalazioni SET email_inviata = 1 WHERE id = ?").bind(id).run();
    },
    // L'elenco corrente della deriva per installazione: le righe dopo l'ultimo `insieme:<n>`.
    // Il giorno: solo gli elenchi cambiati nella finestra. La settimana: anche quelli fermi ma non vuoti, di
    // un'installazione attiva negli ultimi 30 giorni.
    // Dal 8/11/2026 (review del 7/11, finding 41) tre query in tutto, non una per installazione: 1200 id inventati
    // portavano il cron del lunedì oltre il tetto delle query di D1, e un marcatore restava nel conto per 12 mesi.
    // `vista` dice se l'installazione è arrivata in almeno LIMITI.giorniGuardie giorni: solo quelle fanno un task
    // (recap.js, finding 37). Al massimo LIMITI.derivaInstallazioni, prima le viste e le più recenti.
    // I valori passano dagli elenchi chiusi anche in lettura: le righe di prima avevano le radici aperte.
    async deriva(dal, al, settimana) {
      const MARCATORI = `SELECT installazione, MAX(rowid) AS r FROM eventi WHERE evento = 'deriva' AND valore LIKE 'insieme:%' GROUP BY installazione`;
      const trenta = new Date(Date.parse(`${al}T12:00:00Z`) - 30 * 86400000).toISOString().slice(0, 10);
      const minimo = Number(LIMITI.giorniGuardie);
      const marcatori = (await db.prepare(
        `SELECT e.installazione, e.rowid AS r, e.valore, e.giorno, a.ultima, a.giorni FROM eventi e
         JOIN (${MARCATORI}) m ON e.rowid = m.r
         JOIN (SELECT installazione, MAX(giorno) AS ultima, COUNT(DISTINCT ricevuto_giorno) AS giorni FROM eventi GROUP BY installazione) a
           ON a.installazione = e.installazione`).all()).results
        .filter((m) => (m.giorno > dal && m.giorno <= al) || (settimana && m.valore !== "insieme:0" && m.ultima > trenta))
        .sort((x, y) => Number(y.giorni >= minimo) - Number(x.giorni >= minimo) || (x.giorno < y.giorno ? 1 : x.giorno > y.giorno ? -1 : 0))
        .slice(0, Number(LIMITI.derivaInstallazioni));
      const conflitti = new Set((await db.prepare(
        "SELECT DISTINCT installazione FROM eventi WHERE evento = 'aggiorna' AND valore = 'conflitto' AND giorno > date(?, '-30 day') AND giorno <= ?")
        .bind(al, al).all()).results.map((x) => x.installazione));
      if (!marcatori.length) return [];
      const valori = new Map(marcatori.map((m) => [m.installazione, []]));
      for (const x of (await db.prepare(
        `SELECT e.installazione, e.valore FROM eventi e JOIN (${MARCATORI}) m ON e.installazione = m.installazione AND e.rowid > m.r
         WHERE e.evento = 'deriva' AND e.valore NOT LIKE 'insieme:%' ORDER BY e.rowid`).all()).results) {
        if (valori.has(x.installazione)) valori.get(x.installazione).push(derivaPubblica(x.valore));
      }
      return marcatori.map((m) => ({ installazione: m.installazione, valori: valori.get(m.installazione), conflitto: conflitti.has(m.installazione),
        vista: Number(m.giorni) >= minimo }));
    },
    // Le installazioni rimaste indietro (calcolaIndietro in logica.js): la versione dell'ultimo evento di chi è
    // attivo negli ultimi `finestra` giorni, e il primo giorno di ogni versione. Solo installazioni viste in più giorni.
    // Gli avvisi di ogni giorno guardano LIMITI.fermaGiorni; il riepilogo del lunedì LIMITI.fermaSettimanaGiorni (#5640).
    async indietro(al, finestra = LIMITI.fermaGiorni) {
      const { VISTE } = await leggiFiltri();
      const tutte = async (sql, ...valori) => (await db.prepare(sql).bind(...valori).all()).results;
      const attive = await tutte(
        `SELECT e.installazione AS installazione, e.versione AS versione, m.ultima AS ultima FROM eventi e
         JOIN (SELECT installazione, MAX(rowid) AS r, MAX(giorno) AS ultima FROM eventi
               WHERE giorno > date(?, '-${Number(finestra)} day') AND giorno <= ? AND ${VISTE} GROUP BY installazione) m
         ON e.rowid = m.r`, al, al);
      // Il giorno in cui il server ha visto un rilascio, non quello dell'evento: una coda vecchia parte con la versione di
      // oggi, e con date fino a LIMITI.giorniIndietro giorni fa un rilascio nasceva prima di uscire (12/12/2026).
      const versioni = await tutte(
        `SELECT versione, MIN(ricevuto_giorno) AS prima, COUNT(DISTINCT installazione) AS n FROM eventi
         WHERE giorno <= ? AND ${VISTE} GROUP BY versione`, al);
      const fuori = calcolaIndietro(attive, versioni, al);
      // Una versione che non è un rilascio (un tag della persona, `sconosciuta`) non risulta mai indietro: dal 23/11/2026
      // (revisione del 22/11, A14) le installazioni attive con una versione così stanno in una riga loro (sconosciute).
      if (!fuori.length) return fuori;
      // Perché è ferma (14/11/2026, #5610): l'ultimo esito di un aggiornamento e la forma dell'installazione, plugin
      // o clone. Prima il riepilogo diceva chi era fermo e non il perché.
      const ultimi = async (filtro) => new Map((await tutte(
        `SELECT installazione, valore FROM eventi WHERE rowid IN (SELECT MAX(rowid) FROM eventi WHERE ${filtro}
         AND giorno <= ? GROUP BY installazione)`, al)).map((x) => [x.installazione, x.valore]));
      const esiti = await ultimi("evento = 'aggiorna'");
      const forme = await ultimi("evento = 'sessione' AND valore <> ''");
      const limite = new Date(Date.parse(`${al}T12:00:00Z`) - LIMITI.fermaAutomaticoGiorni * 86400000).toISOString().slice(0, 10);
      // Una macchina di chi mantiene Arturo resta fra le ferme, ma il suo task non dice di scrivere a qualcuno (#7382).
      const mie = new Set(interneValide(interne));
      return fuori.map((x) => ({ ...x, esito: esiti.get(x.installazione) || "", forma: forme.get(x.installazione) || "",
        ...(mie.has(String(x.installazione).slice(0, 8)) ? { interna: true } : {}) }))
        .filter((x) => x.esito !== "automatico" || x.dal <= limite);
    },
    // Le installazioni sbloccate (revisione del 22/11/2026, A7): avvisate come indietro negli ultimi 30 giorni (il contatore
    // indietro:<id> di avvisiIndietro), attive negli ultimi LIMITI.fermaGiorni giorni e non più indietro. Il loro task di
    // sblocco si chiude da solo: il recap porta per ognuna un task con azione "chiudi". Ripetere la chiusura non fa danni.
    async sbloccate(al, indietro = null) {
      const ferme = new Set((indietro || (await this.indietro(al))).map((x) => x.installazione));
      const righe = (await db.prepare(
        `SELECT DISTINCT substr(chiave, 10) AS installazione FROM contatori
         WHERE chiave LIKE 'indietro:%' AND giorno <> 'sempre' AND giorno > date(?, '-30 day') AND giorno <= ?
           AND substr(chiave, 10) IN (SELECT installazione FROM eventi
             WHERE giorno > date(?, '-${Number(LIMITI.fermaGiorni)} day') AND giorno <= ?)
         ORDER BY 1`).bind(al, al, al, al).all()).results;
      return righe.map((x) => x.installazione).filter((x) => !ferme.has(x)).slice(0, LIMITI.taskDerivaPerEmail);
    },
    // Le installazioni attive negli ultimi LIMITI.fermaGiorni giorni con una versione che non è un rilascio (A14, 23/11/2026).
    async sconosciute(al) {
      const { VISTE } = await leggiFiltri();
      return sconosciute((await db.prepare(
        `SELECT e.installazione AS installazione, e.versione AS versione, m.ultima AS ultima FROM eventi e
         JOIN (SELECT installazione, MAX(rowid) AS r, MAX(giorno) AS ultima FROM eventi
               WHERE giorno > date(?, '-${Number(LIMITI.fermaGiorni)} day') AND giorno <= ? AND ${VISTE} GROUP BY installazione) m
         ON e.rowid = m.r`).bind(al, al).all()).results);
    },
    // Il giorno dell'ultimo avviso con questa chiave, per non ripeterlo ogni mattina.
    async ultimoAvviso(chiave) {
      const r = await db.prepare("SELECT MAX(giorno) AS giorno FROM contatori WHERE chiave = ? AND giorno <> 'sempre'").bind(chiave).first();
      return r ? r.giorno : null;
    },
    // "Dove migliorare Arturo", per il riepilogo del lunedì e per /v1/riepilogo. Numeri e rapporti,
    // nessuna soglia che decide: il giudizio su cosa correggere spetta a chi legge. La finestra è di
    // 30 giorni, perché con poche installazioni una settimana non mostra niente. Dal 24/10/2026 vale per
    // tutto il blocco: prima setup e ritenzione contavano tutto lo storico, sotto un titolo che diceva 30 giorni.
    async miglioramento(al) {
      const { ESTERNE } = await leggiFiltri();
      const tutte = async (sql, ...valori) => (await db.prepare(sql).bind(...valori).all()).results;
      const uno = async (sql, ...valori) => ((await db.prepare(sql).bind(...valori).first()) || { n: 0 }).n;
      const trenta = "giorno > date(?, '-30 day') AND giorno <= ?";
      const indietro = await this.indietro(al, LIMITI.fermaSettimanaGiorni);
      return {
        indietro,
        sconosciute: await this.sconosciute(al),
        sbloccate: await this.sbloccate(al, indietro),
        // L'ultima fase vista per installazione, se non è arrivata in fondo e tace da 3 giorni.
        setupFermi: await tutte(
          `SELECT e.valore AS valore, COUNT(*) AS n FROM eventi e
           JOIN (SELECT installazione, MAX(rowid) AS r FROM eventi WHERE evento = 'setup' AND ${ESTERNE} GROUP BY installazione) m ON e.rowid = m.r
           WHERE e.valore <> 'fine' AND e.giorno > date(?, '-30 day') AND e.giorno <= date(?, '-3 day')
             AND e.installazione NOT IN (SELECT installazione FROM eventi WHERE evento = 'setup' AND valore = 'fine')
           GROUP BY e.valore ORDER BY n DESC`, al, al),
        setupFiniti: await uno(
          `SELECT COUNT(DISTINCT installazione) AS n FROM eventi WHERE evento = 'setup' AND valore = 'fine' AND ${trenta} AND ${ESTERNE}`, al, al),
        setupIniziati: await uno(
          `SELECT COUNT(DISTINCT installazione) AS n FROM eventi WHERE evento = 'setup' AND ${trenta} AND ${ESTERNE}`, al, al),
        // Chi non ha mai lanciato /setup: installazioni nate da SETUP_DAL (il primo rilascio che manda
        // gli eventi di /setup) e negli ultimi 30 giorni, da almeno un giorno, senza nessun evento setup.
        // Prima di SETUP_DAL lo zero non vuol dire niente.
        setupMai: await uno(
          `SELECT COUNT(*) AS n FROM (SELECT installazione FROM eventi WHERE ${ESTERNE} GROUP BY installazione
             HAVING MIN(giorno) >= ? AND MIN(giorno) > date(?, '-30 day') AND MIN(giorno) <= date(?, '-1 day') AND SUM(evento = 'setup') = 0)`,
          SETUP_DAL, al, al),
        // Quante volte una guardia chiede, e quante volte la persona conferma.
        // Ogni numero dice quante installazioni lo producono.
        conferme: await tutte(
          `SELECT valore, SUM(evento = 'chiede') AS chiede, SUM(evento = 'confermata') AS confermata, SUM(evento = 'giudicata') AS giudicata,
             COUNT(DISTINCT installazione) AS installazioni FROM eventi
           WHERE evento IN ('chiede', 'confermata', 'giudicata') AND ${trenta} AND ${ESTERNE} GROUP BY valore ORDER BY chiede DESC LIMIT 20`, al, al),
        // Le stesse, sommate per guardia: block-dangerous (dal 22/10/2026) e commit-secret-gate (dal 23/10) mandano <guardia>.<regola>, e
        // con tante regole le altre guardie uscirebbero dalle prime 20 di `conferme` (#3799).
        confermeGuardie: await tutte(
          `SELECT CASE WHEN instr(valore, '.py.') > 0 THEN substr(valore, 1, instr(valore, '.py.') + 2) ELSE valore END AS valore,
             SUM(evento = 'chiede') AS chiede, SUM(evento = 'confermata') AS confermata, SUM(evento = 'giudicata') AS giudicata,
             COUNT(DISTINCT installazione) AS installazioni FROM eventi
           WHERE evento IN ('chiede', 'confermata', 'giudicata') AND ${trenta} AND ${ESTERNE} GROUP BY 1 ORDER BY chiede DESC LIMIT 20`, al, al),
        errori: await tutte(
          `SELECT valore, COUNT(*) AS n, COUNT(DISTINCT installazione) AS installazioni FROM eventi
           WHERE evento = 'errore' AND ${trenta} AND ${ESTERNE} GROUP BY valore ORDER BY n DESC LIMIT 20`, al, al),
        // Solo gli esiti non riusciti: "automatico" è un aggiornamento installato alla chiusura, come "applicato". Fino al
        // 29/12/2026 occupava 18 delle 20 righe, e un bloccato-firma di una sola installazione non si vedeva (#7935).
        aggiornaStorti: await tutte(
          `SELECT versione, valore, COUNT(*) AS n, COUNT(DISTINCT installazione) AS installazioni FROM eventi
           WHERE evento = 'aggiorna' AND valore NOT IN ('applicato', 'automatico') AND ${trenta} AND ${ESTERNE} GROUP BY versione, valore ORDER BY n DESC LIMIT 20`, al, al),
        // La finestra della ritenzione sta in ritenzione() (logica.js). Senza il filtro VISTE: chi è stato visto un giorno
        // solo è chi non è tornato.
        ritenzione: ritenzione((await tutte(
          `SELECT installazione, MIN(giorno) AS prima, GROUP_CONCAT(CASE WHEN persona THEN giorno END) AS persona
           FROM (SELECT installazione, giorno, ${PERSONA} AS persona FROM eventi WHERE giorno <= ? AND ${GIORNO_VERO} AND ${NON_INTERNE}
                 GROUP BY installazione, giorno) GROUP BY installazione`, al))
          .map((x) => ({ ...x, persona: x.persona ? x.persona.split(",") : [] })), al),
        claude: await tutte(
          `SELECT valore, COUNT(DISTINCT installazione) AS n FROM eventi
           WHERE evento = 'claude' AND ${trenta} AND ${ESTERNE} GROUP BY valore ORDER BY n DESC LIMIT 20`, al, al),
        memoria: await this.memoria(al),
        interne: fuori.length,
      };
    },
    // Se la memoria serve (15/11/2026, M7 della memoria, #5672): le due misure del piano, il tempo dalla prima sessione
    // al primo /fine e la quota di sessioni aperte con un /inizio scritto dalla persona, più lo stato della memoria, le
    // note proposte e aperte e i salvataggi automatici. Stessa finestra di 30 giorni e stesso filtro VISTE del resto;
    // il primo /fine conta tutte le nate, come la ritenzione: una persona nuova al primo giorno è il caso che interessa.
    async memoria(al) {
      const { ESTERNE } = await leggiFiltri();
      const tutte = async (sql, ...valori) => (await db.prepare(sql).bind(...valori).all()).results;
      const uno = async (sql, ...valori) => ((await db.prepare(sql).bind(...valori).first()) || { n: 0 }).n || 0;
      const trenta = "giorno > date(?, '-30 day') AND giorno <= ?";
      const salvati = (await db.prepare(
        `SELECT COUNT(*) AS n, COUNT(DISTINCT installazione) AS installazioni FROM eventi
         WHERE evento = 'salvataggio' AND ${trenta} AND ${ESTERNE}`).bind(al, al).first()) || {};
      // Dal 23/11/2026 (revisione del 22/11, A14) le sessioni contano solo le installazioni che mandano gli eventi della memoria:
      // prima la quota di /inizio divideva anche per le sessioni delle versioni che `inizio` non lo mandano.
      const mandano = `installazione IN (SELECT installazione FROM eventi WHERE evento IN ('memoria', 'richiamo', 'inizio') AND ${trenta})`;
      return {
        sessioni: await uno(`SELECT COUNT(*) AS n FROM eventi WHERE evento = 'sessione' AND ${trenta} AND ${ESTERNE} AND ${mandano}`, al, al, al, al),
        installazioni: await uno(`SELECT COUNT(DISTINCT installazione) AS n FROM eventi WHERE ${trenta} AND ${ESTERNE} AND ${mandano}`, al, al, al, al),
        inizio: await tutte(
          `SELECT valore, COUNT(*) AS n FROM eventi WHERE evento = 'inizio' AND ${trenta} AND ${ESTERNE} GROUP BY valore ORDER BY valore`, al, al),
        primoFine: tempoPrimoFine(await tutte(
          `SELECT installazione, MIN(giorno) AS prima, MIN(CASE WHEN evento = 'comando' AND valore = 'fine' THEN giorno END) AS fine
           FROM eventi WHERE giorno <= ? AND ${GIORNO_VERO} AND ${NON_INTERNE} GROUP BY installazione HAVING MIN(giorno) > date(?, '-30 day')`, al, al)),
        // L'ultimo stato visto per installazione: accesa con le note in fasce, o spenta.
        stato: await tutte(
          `SELECT e.valore AS valore, COUNT(*) AS n FROM eventi e
           JOIN (SELECT installazione, MAX(rowid) AS r FROM eventi WHERE evento = 'memoria' AND ${trenta} AND ${ESTERNE}
                 GROUP BY installazione) m ON e.rowid = m.r
           GROUP BY e.valore ORDER BY n DESC, e.valore`, al, al),
        richiamo: await tutte(
          `SELECT valore, COUNT(*) AS n FROM eventi WHERE evento = 'richiamo' AND ${RICHIAMO_ROTTO} AND ${trenta} AND ${ESTERNE} GROUP BY valore ORDER BY n DESC, valore`, al, al),
        salvataggi: { n: Number(salvati.n) || 0, installazioni: Number(salvati.installazioni) || 0 },
      };
    },
    // Chi usa Arturo, quanto e come (2/11/2026, #4539): una riga per installazione vista fino ad `al`, con
    // l'attività nella finestra (dal, al]. Federico: "voglio sapere se le persone lo stanno usando, quanto e come".
    // I nomi non stanno qui: li aggiunge la pagina privata dell'admin, che li tiene fuori dal repo pubblico.
    // Dal 12/12/2026 (#7503) `giorniAttivi` conta i giorni della persona (PERSONA), e il tetto prende prima le
    // installazioni viste in più giorni: duecento id inventati toglievano dall'elenco quelle vere.
    // Dal 22/12/2026 (#7503) `dove` conta i giorni per posto da cui la persona scrive (`attiva`), `macchina` è l'ultimo
    // sistema e l'ultimo chip dichiarati. Con `settimane: N` ogni riga porta i giorni della persona nelle ultime N settimane,
    // dal lunedì, senza quelle vuote. Lo chiede solo la rotta: il recap chiama uso() due volte e non le mostra.
    async uso(dal, al, { settimane = 0 } = {}) {
      const tutte = async (sql, ...v) => (await db.prepare(sql).bind(...v).all()).results;
      const finestra = "giorno > ? AND giorno <= ?";
      // SQLite: con MAX(rowid) le colonne nude vengono dalla stessa riga, cioè l'ultima ricevuta.
      const base = await tutte(
        `SELECT installazione, MIN(giorno) AS prima, MAX(giorno) AS ultima, versione, sistema, MAX(rowid) AS r
         FROM eventi WHERE giorno <= ? AND ${GIORNO_VERO} GROUP BY installazione
         ORDER BY COUNT(DISTINCT ricevuto_giorno) >= ${Number(LIMITI.giorniGuardie)} DESC, ultima DESC LIMIT ${TETTO_USO}`, al);
      // Una lettura sola per la finestra e per le settimane: due rileggerebbero gli stessi giorni.
      const primoLunedi = settimane ? giornoMeno(lunediDi(al), 7 * (settimane - 1)) : null;
      const daQui = primoLunedi && primoLunedi <= dal ? giornoMeno(primoLunedi, 1) : dal;
      const letti = await tutte(
        `SELECT installazione, giorno, SUM(evento = 'sessione') AS sessioni, ${PERSONA} AS persona FROM eventi WHERE ${finestra} AND ${GIORNO_VERO}
         GROUP BY installazione, giorno ORDER BY giorno`, daQui, al);
      const giorni = letti.filter((g) => g.giorno > dal);
      const valori = await tutte(
        `SELECT installazione, evento, valore, COUNT(*) AS n FROM eventi
         WHERE evento IN ('comando', 'aggiorna', 'durata', 'turni', 'skill', 'attiva') AND ${finestra}
         GROUP BY installazione, evento, valore ORDER BY n DESC`, dal, al);
      const rotazioni = await tutte(`SELECT installazione, COUNT(*) AS n FROM eventi
         WHERE evento = 'inizio' AND valore = 'rotazione' AND ${finestra} GROUP BY installazione`, dal, al);
      const comandi = senzaRotazioni(valori.filter((v) => v.evento === "comando"), rotazioni).sort((a, b) => b.n - a.n);
      // Forma (plugin o clone) e ultimo stato della memoria, per persona (revisione del 22/11/2026, A14): l'ultimo valore visto.
      const ultimi = {};
      for (const x of await tutte(
        `SELECT installazione, evento, valore FROM eventi WHERE rowid IN (SELECT MAX(rowid) FROM eventi
           WHERE evento IN ('sessione', 'memoria') AND valore <> '' AND giorno <= ? GROUP BY installazione, evento)`, al)) {
        (ultimi[x.installazione] ||= {})[x.evento] = x.valore;
      }
      // L'ultimo valore per chiave: `so:mac-27` e `chip:arm64` arrivano in due righe.
      const macchine = {};
      for (const x of await tutte(
        `SELECT installazione, valore FROM eventi WHERE rowid IN (SELECT MAX(rowid) FROM eventi
           WHERE evento = 'macchina' AND giorno <= ? GROUP BY installazione, substr(valore, 1, instr(valore, ':')))`, al)) {
        const [chiave, valore] = x.valore.split(":");
        (macchine[x.installazione] ||= {})[chiave] = valore;
      }
      const setup = new Set((await tutte(
        "SELECT DISTINCT installazione FROM eventi WHERE evento = 'setup' AND valore = 'fine' AND giorno <= ?", al))
        .map((x) => x.installazione));
      const segnalazioni = new Map((await tutte(
        `SELECT installazione, COUNT(*) AS n FROM segnalazioni WHERE installazione <> ''
         AND substr(ricevuta, 1, 10) > ? AND substr(ricevuta, 1, 10) <= ? GROUP BY installazione`, dal, al))
        .map((x) => [x.installazione, x.n]));
      return base.map(({ installazione, prima, ultima, versione, sistema }) => {
        const miei = giorni.filter((g) => g.installazione === installazione);
        const conta = (evento) => valori.filter((v) => v.installazione === installazione && v.evento === evento)
          .map(({ valore, n }) => ({ valore, n }));
        const perSettimana = new Map();
        for (const g of settimane ? letti : []) {
          if (g.installazione !== installazione || !g.persona || g.giorno < primoLunedi) continue;
          const lunedi = lunediDi(g.giorno);
          perSettimana.set(lunedi, (perSettimana.get(lunedi) || 0) + 1);
        }
        return {
          installazione, prima, ultima, versione, sistema,
          // Se è una macchina di chi mantiene Arturo, per la pagina privata (13/12/2026, #7503): l'elenco vive solo qui.
          // Senza elenco il campo manca, e la pagina usa il suo: un "false" a tutte le direbbe di altri.
          ...(fuori.length ? { interna: fuori.includes(installazione.slice(0, 8)) } : {}),
          giorniAttivi: miei.filter((g) => g.persona).length,
          sessioni: miei.reduce((s, g) => s + g.sessioni, 0),
          perGiorno: miei.map(({ giorno, sessioni, persona }) => ({ giorno, sessioni, persona: Boolean(persona) })),
          comandi: comandi.filter((v) => v.installazione === installazione).map(({ valore, n }) => ({ valore, n })),
          aggiorna: conta("aggiorna"),
          durata: conta("durata"), turni: conta("turni"), skill: conta("skill"),
          setupFinito: setup.has(installazione),
          segnalazioni: segnalazioni.get(installazione) || 0,
          forma: (ultimi[installazione] || {}).sessione || "", memoria: (ultimi[installazione] || {}).memoria || "",
          dove: conta("attiva"), macchina: macchine[installazione] || {},
          ...(settimane ? { settimane: [...perSettimana].map(([settimana, n]) => ({ settimana, giorni: n })) } : {}),
        };
      });
    },
    // Tutte le installazioni viste fino ad `al`: la rotta /v1/uso ne ricava quante ne taglia il tetto di uso().
    async quante(al) {
      return (await db.prepare("SELECT COUNT(DISTINCT installazione) AS n FROM eventi WHERE giorno <= ? AND " + GIORNO_VERO).bind(al).first()).n;
    },
    // Il giorno del recap del mattino (5/11/2026, #4810): chi ha usato Arturo e come, confrontato con i sette giorni
    // prima, le conferme chieste dalle guardie, i setup, le segnalazioni per tipo e stato, il sito e chi è rimasto
    // indietro. Federico: "deve far capire quanto e come Arturo è usato". La finestra di riepilogo() resta quella.
    async giorno(al) {
      const tutte = async (sql, ...v) => (await db.prepare(sql).bind(...v).all()).results;
      const uno = async (sql, ...v) => ((await db.prepare(sql).bind(...v).first()) || { n: 0 }).n || 0;
      const meno = (n) => new Date(Date.parse(`${al}T12:00:00Z`) - n * 86400000).toISOString().slice(0, 10);
      const attive = (righe) => righe.filter((x) => x.giorniAttivi > 0);
      const prima = await tutte(
        `SELECT giorno, SUM(persona) AS installazioni, SUM(sessioni) AS sessioni FROM (
           SELECT installazione, giorno, SUM(evento = 'sessione') AS sessioni, ${PERSONA} AS persona FROM eventi
           WHERE giorno > ? AND giorno <= ? GROUP BY installazione, giorno) GROUP BY giorno`, meno(8), meno(1));
      const somma = (k) => prima.reduce((s, g) => s + (Number(g[k]) || 0), 0);
      const contatore = (chiave) => uno("SELECT COALESCE(SUM(n), 0) AS n FROM contatori WHERE chiave = ? AND giorno = ?", chiave, al);
      return {
        uso: attive(await this.uso(meno(1), al)),
        settimana: attive(await this.uso(meno(7), al)).map(({ installazione, giorniAttivi, sessioni }) => ({ installazione, giorniAttivi, sessioni })),
        media: { installazioni: somma("installazioni") / 7, sessioni: somma("sessioni") / 7 },
        chiede: await tutte(
          `SELECT valore, SUM(evento = 'chiede') AS chiede, SUM(evento = 'confermata') AS confermata, SUM(evento = 'giudicata') AS giudicata, COUNT(DISTINCT installazione) AS installazioni
           FROM eventi WHERE evento IN ('chiede', 'confermata', 'giudicata') AND giorno = ? GROUP BY valore ORDER BY chiede DESC LIMIT 20`, al),
        setupIniziati: await uno("SELECT COUNT(DISTINCT installazione) AS n FROM eventi WHERE evento = 'setup' AND giorno = ?", al),
        setupFiniti: await uno("SELECT COUNT(DISTINCT installazione) AS n FROM eventi WHERE evento = 'setup' AND valore = 'fine' AND giorno = ?", al),
        segnalazioni: await tutte(
          "SELECT id, tipo, stato FROM segnalazioni WHERE substr(ricevuta, 1, 10) = ? ORDER BY id", al),
        feedback: await contatore("feedback"),
        download: await contatore("sito:download"),
        github: await contatore("sito:github"),
        ...(await (async () => { const indietro = await this.indietro(al); return { indietro, sbloccate: await this.sbloccate(al, indietro) }; })()),
      };
    },
    async riepilogo(dal, al, { settimana = false } = {}) {
      const { ESTERNE } = await leggiFiltri();
      const gruppo = async (evento) => (await db.prepare(
        "SELECT valore, COUNT(*) AS n FROM eventi WHERE evento = ? AND giorno > ? AND giorno <= ? GROUP BY valore ORDER BY n DESC LIMIT 20")
        .bind(evento, dal, al).all()).results;
      const colonna = async (nome) => (await db.prepare(
        `SELECT ${nome} AS valore, COUNT(DISTINCT installazione) AS n FROM eventi WHERE giorno > ? AND giorno <= ? GROUP BY ${nome} ORDER BY n DESC LIMIT 20`)
        .bind(dal, al).all()).results;
      const uno = async (sql) => ((await db.prepare(sql).bind(dal, al).first()) || { n: 0 }).n;
      // I contatori senza id del giorno (24/10/2026): eventi scartati, avvisi Telegram ed email non partiti.
      const contatore = async (chiave) => ((await db.prepare(
        "SELECT COALESCE(SUM(n), 0) AS n FROM contatori WHERE chiave = ? AND giorno > ? AND giorno <= ?").bind(chiave, dal, al).first()) || { n: 0 }).n;
      const lista = async (sql) => (await db.prepare(sql).bind(dal, al).all()).results;
      const somme = new Map();
      for (const x of senzaRotazioni(
        await lista(`SELECT installazione, valore, COUNT(*) AS n FROM eventi WHERE evento = 'comando' AND giorno > ? AND giorno <= ? AND ${ESTERNE}
           GROUP BY installazione, valore`),
        await lista(`SELECT installazione, COUNT(*) AS n FROM eventi WHERE evento = 'inizio' AND valore = 'rotazione' AND giorno > ? AND giorno <= ?
           GROUP BY installazione`))) somme.set(x.valore, (somme.get(x.valore) || 0) + x.n);
      const comandi = [...somme].map(([valore, n]) => ({ valore, n })).sort((a, b) => b.n - a.n).slice(0, 20);
      return {
        installazioni: await uno("SELECT COUNT(DISTINCT installazione) AS n FROM eventi WHERE giorno > ? AND giorno <= ?"),
        sessioni: await uno("SELECT COUNT(*) AS n FROM eventi WHERE evento = 'sessione' AND giorno > ? AND giorno <= ?"),
        versioni: await colonna("versione"),
        sistemi: await colonna("sistema"),
        interne: fuori.length ? { installazioni: await uno(`SELECT COUNT(DISTINCT installazione) AS n FROM eventi WHERE giorno > ? AND giorno <= ? AND NOT (${NON_INTERNE})`),
          sessioni: await uno(`SELECT COUNT(*) AS n FROM eventi WHERE evento = 'sessione' AND giorno > ? AND giorno <= ? AND NOT (${NON_INTERNE})`) }
          : { installazioni: 0, sessioni: 0 },
        comandi,
        guardie: (await db.prepare(
          `SELECT valore, COUNT(*) AS n, COUNT(DISTINCT installazione) AS installazioni FROM eventi
           WHERE evento = 'guardia' AND giorno > ? AND giorno <= ? AND ${ESTERNE} GROUP BY valore ORDER BY n DESC LIMIT 20`)
          .bind(dal, al).all()).results,
        aggiorna: await gruppo("aggiorna"),
        config: await gruppo("config"),
        // I banchi delle guardie rossi sui computer di chi usa Arturo (4/11/2026, #4588): uno per banco e installazione,
        // con la versione dell'evento più recente e il primo giorno visti nella finestra. La versione non si prende con
        // MAX: "v2026-10-21" viene dopo "v0.2.3" in ordine alfabetico. Senza il filtro VISTE, come le config rotte: è un
        // guasto da guardare, non una statistica che decide una correzione.
        banchi: (await db.prepare(
          `SELECT valore, installazione, (SELECT u.versione FROM eventi u WHERE u.evento = 'banchi' AND u.valore = e.valore
             AND u.installazione = e.installazione AND u.giorno > ? AND u.giorno <= ? ORDER BY u.giorno DESC, u.rowid DESC LIMIT 1)
             AS versione, MIN(giorno) AS dal FROM eventi e
           WHERE evento = 'banchi' AND giorno > ? AND giorno <= ? GROUP BY valore, installazione ORDER BY valore, installazione LIMIT 30`)
          .bind(dal, al, dal, al).all()).results,
        deriva: await this.deriva(dal, al, settimana),
        guardieFrequenti: settimana ? (await db.prepare(
          `SELECT installazione, valore, COUNT(*) AS n FROM eventi WHERE evento = 'guardia' AND giorno > ? AND giorno <= ? AND ${ESTERNE}
           GROUP BY installazione, valore HAVING n >= ? ORDER BY n DESC LIMIT 20`)
          .bind(dal, al, LIMITI.guardieFrequenti).all()).results : null,
        migliorare: settimana ? await this.miglioramento(al) : null,
        segnalazioni: await uno("SELECT COUNT(*) AS n FROM segnalazioni WHERE substr(ricevuta, 1, 10) > ? AND substr(ricevuta, 1, 10) <= ?"),
        scartati: await contatore("scartati"),
        vecchi: await contatore("vecchi"),
        telegramKo: await contatore("telegram-ko"),
        emailKo: await contatore("email-ko"),
        uso: settimana ? await this.uso(dal, al) : null,
      };
    },
    // Le impronte dei tetti per rete, ogni chiave "<cosa>-ip:<impronta>": valgono un giorno, poi se ne vanno.
    async dimenticaMittenti(oggi) {
      await db.prepare("DELETE FROM contatori WHERE chiave LIKE '%-ip:%' AND giorno < ?").bind(oggi).run();
    },
    // Gli iscritti agli aggiornamenti (14/12/2026, #7547). Restano finché si tolgono: la pulizia dei 12 mesi non li tocca.
    async salvaIscritto(i, giorno) {
      const prima = await db.prepare("SELECT email FROM iscritti WHERE codice_hash = ?").bind(i.codice_hash).first();
      await db.prepare(
        `INSERT INTO iscritti (giorno, consenso, nome, email, codice_hash) VALUES (?, ?, ?, ?, ?)
         ON CONFLICT (codice_hash) DO UPDATE SET giorno = excluded.giorno, consenso = excluded.consenso, nome = excluded.nome, email = excluded.email`)
        .bind(giorno, i.consenso, i.nome, i.email, i.codice_hash).run();
      if (prima && prima.email !== i.email) await scordaConferma(prima.email);
    },
    // Il codice prova chi ha scritto la riga, non di chi è l'indirizzo: toglie solo la sua (23/12/2026, SV2). Prima toglieva anche
    // quelle degli altri computer, e un estraneo che scriveva la stessa email faceva uscire la persona vera.
    async togliIscritto(hash) {
      const tolta = await db.prepare("DELETE FROM iscritti WHERE codice_hash = ? RETURNING email").bind(hash).first();
      if (tolta) await scordaConferma(tolta.email);
    },
    async togliEmail(email) {
      const tolti = ((await db.prepare("DELETE FROM iscritti WHERE lower(email) = lower(?) RETURNING id").bind(email).all()).results || []).length;
      await scordaConferma(email);
      return tolti;
    },
    // Una riga per email, l'ultima: la stessa persona può avere Arturo su due computer. `confermato` dice se può entrare nella
    // newsletter, `chiesta` il giorno della richiesta già partita.
    async iscritti() {
      const righe = (await db.prepare(
        "SELECT giorno, consenso, nome, email FROM iscritti WHERE id IN (SELECT MAX(id) FROM iscritti GROUP BY lower(email)) ORDER BY id").all()).results || [];
      const conferme = new Map(((await db.prepare("SELECT email_hash, chiesta, confermata FROM conferme").all()).results || []).map((c) => [c.email_hash, c]));
      return Promise.all(righe.map(async (r) => {
        const c = conferme.get(await improntaEmail(r.email));
        return { ...r, confermato: Boolean(c && c.confermata), chiesta: c ? c.chiesta : "" };
      }));
    },
    // Segna la richiesta prima che l'email parta: vero se è la prima per quell'indirizzo, falso se c'era già o se non è iscritto.
    async chiediConferma(email, gettone_hash, giorno) {
      if (!await iscritta(email)) return false;
      return Boolean(await db.prepare(
        "INSERT INTO conferme (email_hash, chiesta, gettone_hash) VALUES (?, ?, ?) ON CONFLICT DO NOTHING RETURNING chiesta")
        .bind(await improntaEmail(email), giorno, gettone_hash).first());
    },
    // L'email non è partita: la richiesta torna da fare. Solo quella con lo stesso gettone, e solo se nessuno ha confermato.
    async annullaConferma(email, gettone_hash) {
      await db.prepare("DELETE FROM conferme WHERE email_hash = ? AND gettone_hash = ? AND confermata = ''")
        .bind(await improntaEmail(email), gettone_hash).run();
    },
    // Vero se l'indirizzo del gettone è confermato, adesso o già da prima. Falso se il link è scaduto o l'iscrizione non c'è più.
    async conferma(gettone_hash, giorno, scaduteFino) {
      const c = await db.prepare("SELECT email_hash, chiesta, confermata FROM conferme WHERE gettone_hash = ?").bind(gettone_hash).first();
      if (!c) return false;
      if (c.confermata) return true;
      if (c.chiesta <= scaduteFino) return false;
      const email = ((await db.prepare("SELECT DISTINCT lower(email) AS email FROM iscritti").all()).results || []).map((r) => r.email);
      const impronte = await Promise.all(email.map(improntaEmail));
      if (!impronte.includes(c.email_hash)) return false;
      await db.prepare("UPDATE conferme SET confermata = ? WHERE gettone_hash = ? AND confermata = ''").bind(giorno, gettone_hash).run();
      return true;
    },
    // Le richieste rimaste senza risposta: se ne vanno con le iscrizioni che le avevano fatte nascere. Un sì ridato dopo la
    // richiesta resta, e ne fa partire un'altra.
    async pulisciConferme(fino) {
      const scadute = new Map(((await db.prepare("SELECT email_hash, chiesta FROM conferme WHERE confermata = '' AND chiesta <= ?").bind(fino).all())
        .results || []).map((c) => [c.email_hash, c.chiesta]));
      if (!scadute.size) return;
      const righe = (await db.prepare("SELECT id, giorno, email FROM iscritti").all()).results || [];
      for (const r of righe) {
        const chiesta = scadute.get(await improntaEmail(r.email));
        if (chiesta && r.giorno <= chiesta) await db.prepare("DELETE FROM iscritti WHERE id = ?").bind(r.id).run();
      }
      await db.prepare("DELETE FROM conferme WHERE confermata = '' AND chiesta <= ?").bind(fino).run();
    },
    // Il nome legato all'installazione (22/12/2026, #7749): una riga per id, l'ultima risposta vale.
    async salvaPersona(p, giorno) {
      await db.prepare(
        `INSERT INTO persone (installazione, giorno, consenso, nome, email) VALUES (?, ?, ?, ?, ?)
         ON CONFLICT (installazione) DO UPDATE SET giorno = excluded.giorno, consenso = excluded.consenso, nome = excluded.nome, email = excluded.email`)
        .bind(p.installazione, giorno, p.consenso, p.nome, p.email).run();
    },
    async togliPersona(installazione) {
      await db.prepare("DELETE FROM persone WHERE installazione = ?").bind(installazione).run();
    },
    async persone() {
      return (await db.prepare("SELECT installazione, giorno, nome, email FROM persone").all()).results || [];
    },
    // Volta (22/12/2026, #7503): una tabella sua, che nessuna query di Arturo legge.
    async voltaNuova(installazione) {
      return !(await db.prepare("SELECT 1 AS x FROM volta_giorni WHERE installazione = ? LIMIT 1").bind(installazione).first());
    },
    // Lo stesso giorno due volte riscrive la riga. Resta il primo giorno di arrivo: un reinvio non fa sembrare un id visto in più giorni.
    async scriviVolta(r, ricevuto) {
      await db.prepare(
        `INSERT INTO volta_giorni (installazione, giorno, ricevuto_giorno, consenso, app, mod, sistema, arturo, gesti, funzioni)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT (installazione, giorno) DO UPDATE SET consenso = excluded.consenso, app = excluded.app,
         mod = excluded.mod, sistema = excluded.sistema, arturo = excluded.arturo, gesti = excluded.gesti, funzioni = excluded.funzioni`)
        .bind(r.installazione, r.giorno, ricevuto, r.consenso, r.app, r.mod, r.sistema, r.arturo, r.gesti, r.funzioni).run();
    },
    // Quello che serve a contaVolta() di logica.js: la nascita di ogni installazione e i giorni degli ultimi 58.
    async usoVolta(al) {
      const tutte = async (sql, ...v) => (await db.prepare(sql).bind(...v).all()).results || [];
      return {
        al, interne: fuori,
        nate: await tutte(`SELECT installazione, MIN(giorno) AS prima, COUNT(DISTINCT ricevuto_giorno) AS ricevuti
          FROM volta_giorni WHERE giorno <= ? GROUP BY installazione`, al),
        righe: await tutte(`SELECT installazione, giorno, app, mod, sistema, arturo, funzioni FROM volta_giorni
          WHERE giorno > ? AND giorno <= ? ORDER BY giorno`, giornoMeno(al, 58), al),
      };
    },
    // Cancella fino al giorno `fino` compreso: quello che compie 12 mesi oggi se ne va oggi (#7544, T11).
    async pulisci(fino) {
      filtri = null;
      await db.batch([
        db.prepare("DELETE FROM eventi WHERE giorno <= ?").bind(fino),
        db.prepare("DELETE FROM volta_giorni WHERE giorno <= ?").bind(fino),
        // Chi ha perso eventi può non arrivare più a due giorni: l'elenco si rifà alla prossima lettura.
        db.prepare("DELETE FROM viste"),
        db.prepare("DELETE FROM contatori WHERE giorno <= ?").bind(fino),
        // Le chiavi "una volta per installazione" (giorno 'sempre', come setup-fine:<id>) non hanno una data:
        // se ne vanno con l'ultimo evento della loro installazione, cioè dopo gli stessi 12 mesi (#3507).
        db.prepare(`DELETE FROM contatori WHERE giorno = 'sempre' AND NOT EXISTS
          (SELECT 1 FROM eventi WHERE eventi.installazione = substr(contatori.chiave, instr(contatori.chiave, ':') + 1))`),
        // Il nome legato all'installazione serve finché ci sono i suoi eventi: se ne va con l'ultimo (22/12/2026, #7749).
        db.prepare(`DELETE FROM persone WHERE giorno <= ? AND NOT EXISTS
          (SELECT 1 FROM eventi WHERE eventi.installazione = persone.installazione)`).bind(fino),
        // Il feedback del sito può avere un'email: si cancella con gli eventi, dopo 12 mesi.
        db.prepare("DELETE FROM feedback WHERE substr(ricevuto, 1, 10) <= ?").bind(fino),
        // Le segnalazioni hanno testo libero e a volte l'id dell'installazione: dal 24/10/2026 se ne vanno anche
        // loro dopo 12 mesi, con la stessa data degli eventi. Prima restavano per sempre.
        db.prepare("DELETE FROM segnalazioni WHERE substr(ricevuta, 1, 10) <= ?").bind(fino),
      ]);
    },
  };
}
