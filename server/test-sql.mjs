// Banco delle query vere del server (sigla Q): archivio.js su SQLite in memoria, con un piccolo
// adattatore che imita D1 (prepare, bind, all, first, run, batch). test.mjs prova la logica con un
// archivio finto: qui si prova che le query dicono quello che il riepilogo promette.
// Uso: node server/test-sql.mjs   (Node 22 o successivo; esce con 0 se tutto passa)
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { DatabaseSync } from "node:sqlite";
import * as moduloArchivio from "./archivio.js";
import { recapSettimana } from "./recap.js";
import { settimanale, giornaliero, programmato, pulizia, gestisci, avvisoTelegram, testoUso, testoMigliorare, testoRiepilogo } from "./logica.js";

const { archivio } = moduloArchivio;

// Una query oltre 100.000 byte D1 la rifiuta (developers.cloudflare.com/d1/platform/limits): il banco fa lo stesso.
function d1(sql = readFileSync(new URL("./schema.sql", import.meta.url), "utf8")) {
  const db = new DatabaseSync(":memory:");
  db.exec(sql);
  const corta = (sql) => { if (Buffer.byteLength(sql) > 100000) throw new Error("D1_ERROR: statement too long: SQLITE_TOOBIG"); return sql; };
  const preparata = (sql, valori = []) => ({
    bind: (...v) => preparata(sql, v),
    // D1 restituisce oggetti normali, node:sqlite oggetti senza prototipo: si copiano.
    all: async () => ({ results: db.prepare(corta(sql)).all(...valori).map((r) => ({ ...r })) }),
    first: async () => { const r = db.prepare(corta(sql)).get(...valori); return r ? { ...r } : null; },
    run: async () => db.prepare(corta(sql)).run(...valori),
  });
  return { prepare: (sql) => preparata(sql), batch: async (lista) => { for (const p of lista) await p.run(); }, db };
}

const AL = "2026-10-13";
// Una riga per evento: [giorno, installazione, evento, valore, versione?]
async function con(righe) {
  const a = archivio(d1());
  for (const [giorno, installazione, evento, valore = "", versione = "v1"] of righe) {
    await a.scriviEventi([{ giorno, installazione, versione, sistema: "Darwin", evento, valore }], `${giorno}T10:00:00Z`);
  }
  return a;
}

const casi = {
  // Setup: conta l'ultima fase di chi non è arrivato in fondo e tace da 3 giorni. Dal 24/10/2026 contano solo
  // installazioni viste in almeno due giorni: la sessione del 30/09 dà a ognuna il secondo giorno.
  async Q01() {
    const a = await con([
      ...["aaaaaaaa", "bbbbbbbb", "cccccccc", "dddddddd"].map((io) => ["2026-09-30", io, "sessione"]),
      ["2026-10-01", "aaaaaaaa", "setup", "fase:0"], ["2026-10-01", "aaaaaaaa", "setup", "fase:2"],
      ["2026-10-01", "bbbbbbbb", "setup", "fase:0"], ["2026-10-01", "bbbbbbbb", "setup", "fine"],
      ["2026-10-12", "cccccccc", "setup", "fase:1"],  // ferma da un giorno: non ancora
      ["2026-10-02", "dddddddd", "setup", "fase:2"],
      // Arrivata in fondo e poi rilancia /setup per cambiare una cosa sola: non è ferma.
      ["2026-09-20", "eeeeeeee", "setup", "fine"], ["2026-10-01", "eeeeeeee", "setup", "fase:3"],
    ]);
    const m = await a.miglioramento(AL);
    assert.deepEqual(m.setupFermi, [{ valore: "fase:2", n: 2 }], "Q01 setup fermi");
    assert.equal(m.setupIniziati, 5, "Q01 setup iniziati");
    assert.equal(m.setupFiniti, 2, "Q01 setup finiti");
  },
  // Chi non lancia mai /setup: nata dal 15/10, da almeno un giorno, senza nessun evento setup.
  async Q07() {
    const a = await con([
      ["2026-10-14", "aaaaaaaa", "sessione"],                                  // nata prima degli eventi di /setup
      ["2026-10-15", "bbbbbbbb", "sessione"], ["2026-10-16", "bbbbbbbb", "sessione"],  // mai /setup
      ["2026-10-15", "cccccccc", "sessione"], ["2026-10-15", "cccccccc", "setup", "fase:0"],
      ["2026-10-17", "dddddddd", "sessione"],                                  // nata oggi: ancora presto
    ]);
    const m = await a.miglioramento("2026-10-17");
    assert.equal(m.setupMai, 1, "Q07 installazioni senza /setup");
  },
  // Guardie: chiede e confermata contati per guardia, solo negli ultimi 30 giorni.
  async Q02() {
    const a = await con([
      ["2026-10-10", "aaaaaaaa", "chiede", "exfil-guard.py"], ["2026-10-10", "aaaaaaaa", "confermata", "exfil-guard.py"],
      ["2026-10-11", "bbbbbbbb", "chiede", "exfil-guard.py"],
      ["2026-08-01", "aaaaaaaa", "chiede", "exfil-guard.py"],  // fuori finestra
      ["2026-10-12", "aaaaaaaa", "errore", "data-guard.py"], ["2026-10-12", "bbbbbbbb", "errore", "data-guard.py"],
    ]);
    const m = await a.miglioramento(AL);
    assert.deepEqual(m.conferme, [{ valore: "exfil-guard.py", chiede: 2, confermata: 1, giudicata: 0, installazioni: 2 }], "Q02 conferme");
    assert.deepEqual(m.errori, [{ valore: "data-guard.py", n: 2, installazioni: 2 }], "Q02 errori");
  },
  // Aggiornamenti non applicati per versione, ritenzione dalla prima e dall'ultima volta, Claude Code.
  async Q04() {
    const a = await con([
      ["2026-10-05", "aaaaaaaa", "aggiorna", "rifiutato", "v2026-10-05"], ["2026-10-06", "cccccccc", "aggiorna", "rifiutato", "v2026-10-05"],
      ["2026-10-06", "cccccccc", "aggiorna", "applicato", "v2026-10-05"],
      ["2026-08-01", "aaaaaaaa", "sessione"], ["2026-10-02", "aaaaaaaa", "comando", "fine"],
      ["2026-08-01", "bbbbbbbb", "sessione"], ["2026-10-12", "bbbbbbbb", "sessione"],
      ["2026-10-12", "aaaaaaaa", "claude", "2.1.290"], ["2026-10-12", "cccccccc", "claude", "2.1.290"],
    ]);
    const m = await a.miglioramento(AL);
    assert.deepEqual(m.aggiornaStorti, [{ versione: "v2026-10-05", valore: "rifiutato", n: 2, installazioni: 2 }], "Q04 aggiornamenti");
    // Gli aggiornamenti riusciti da soli non tolgono il posto a quelli storti (#7935): 25 versioni con due "automatico"
    // ciascuna riempivano le 20 righe, e l'unico bloccato-firma restava fuori.
    const b = await con([
      ...Array.from({ length: 25 }, (_, i) => ["aaaaaaaa", "bbbbbbbb"].map((id) => ["2026-10-10", id, "aggiorna", "automatico", `v0.1.${i}`])).flat(),
      ["2026-10-11", "aaaaaaaa", "sessione"], ["2026-10-11", "bbbbbbbb", "sessione"],
      ["2026-10-11", "aaaaaaaa", "aggiorna", "bloccato-firma", "v0.1.9"],
    ]);
    assert.deepEqual((await b.miglioramento(AL)).aggiornaStorti, [{ versione: "v0.1.9", valore: "bloccato-firma", n: 1, installazioni: 1 }],
      "Q04 un aggiornamento riuscito copre quello bloccato");
    assert.deepEqual(m.ritenzione.soglie.find((s) => s.giorni === 60), { giorni: 60, idonee: 2, vive: 1 }, "Q04 ritenzione a 60");
    assert.deepEqual(m.claude, [{ valore: "2.1.290", n: 2 }], "Q04 versioni di Claude Code");
  },
  // Il riepilogo della settimana porta "Dove migliorare"; quello del giorno no. Le query vecchie girano ancora.
  async Q05() {
    const a = await con([["2026-10-12", "aaaaaaaa", "sessione"], ["2026-10-12", "aaaaaaaa", "comando", "fine"]]);
    const settimana = await a.riepilogo("2026-10-06", AL, { settimana: true });
    assert.ok(settimana.migliorare && Array.isArray(settimana.migliorare.conferme), "Q05 manca \"Dove migliorare\"");
    assert.equal(settimana.migliorare.tappe, undefined, "Q05 la query delle tappe c'è ancora");
    assert.equal(settimana.sessioni, 1, "Q05 sessioni");
    const giorno = await a.riepilogo("2026-10-11", "2026-10-12");
    assert.equal(giorno.migliorare, null, "Q05 \"Dove migliorare\" nel recap del giorno");
  },
  // Il feedback del sito e i contatori del giorno (16/10/2026): testo salvato, conteggio che sale.
  async Q08() {
    const a = await con([]);
    const n = await a.salvaFeedback({ tipo: "idea", testo: "Un comando per le bozze.", email: "" }, "2026-10-13T10:00:00Z");
    assert.equal(n, 1, "Q08 il feedback non ha un numero");
    assert.equal(await a.conta("2026-10-13", "feedback"), 0, "Q08 un contatore che non c'è non vale zero");
    assert.equal(await a.incrementa("2026-10-13", "feedback"), 1, "Q08 il contatore non parte da 1");
    assert.deepEqual([await a.conta("2026-10-13", "feedback"), await a.conta("2026-10-13", "feedback"), await a.conta("2026-10-14", "feedback")],
      [1, 1, 0], "Q08 leggere il contatore lo cambia, oppure mescola i giorni");
    assert.equal(await a.incrementa("2026-10-13", "feedback"), 2, "Q08 il contatore non sale");
    assert.equal(await a.incrementa("2026-10-14", "feedback"), 1, "Q08 il contatore non riparte il giorno dopo");
    assert.equal(await a.incrementa("2026-10-14", "eventi", 40), 40, "Q08 il contatore non aggiunge un lotto intero");
    assert.equal(await a.incrementa("2026-10-14", "eventi", 2), 42, "Q08 il contatore del lotto non somma");
  },
  // Il feedback può avere un'email: pulisci() lo cancella dopo 12 mesi, come gli eventi (#3482).
  async Q09() {
    const db = d1();
    const a = archivio(db);
    await a.salvaFeedback({ tipo: "idea", testo: "vecchio", email: "a@b.it" }, "2025-10-01T10:00:00Z");
    await a.salvaFeedback({ tipo: "idea", testo: "nuovo", email: "" }, "2026-10-13T10:00:00Z");
    await a.pulisci("2025-10-16");
    const resto = await db.prepare("SELECT testo FROM feedback ORDER BY id").all();
    assert.deepEqual(resto.results.map((r) => r.testo), ["nuovo"], "Q09 pulisci() non tiene solo il feedback degli ultimi 12 mesi");
  },
  // Le statistiche delle guardie contano solo installazioni che il server ha visto in almeno due giorni
  // diversi, e dicono quante installazioni producono ogni numero (#3507). Il giorno che il client dichiara
  // non conta: conta quello in cui il server ha ricevuto il lotto.
  async Q10() {
    const a = await con([
      ["2026-10-10", "aaaaaaaa", "chiede", "data-guard.py"], ["2026-10-11", "aaaaaaaa", "confermata", "data-guard.py"],
      ["2026-10-10", "aaaaaaaa", "guardia", "block-dangerous.py"], ["2026-10-11", "aaaaaaaa", "errore", "exfil-guard.py"],
    ]);
    // Un id nuovo, tutto in un lotto ricevuto lo stesso giorno, anche se dichiara giorni diversi.
    const finte = [];
    for (let i = 0; i < 30; i++) {
      finte.push({ giorno: `2026-10-${String(5 + (i % 7)).padStart(2, "0")}`, installazione: "ffffffff", versione: "v1", sistema: "Darwin",
        evento: i % 3 === 0 ? "chiede" : i % 3 === 1 ? "confermata" : "guardia", valore: i % 3 === 2 ? "block-dangerous.py" : "data-guard.py" });
    }
    finte.push({ giorno: "2026-10-12", installazione: "ffffffff", versione: "v1", sistema: "Darwin", evento: "errore", valore: "exfil-guard.py" });
    await a.scriviEventi(finte, "2026-10-12T10:00:00Z");
    const m = await a.miglioramento(AL);
    assert.deepEqual(m.conferme, [{ valore: "data-guard.py", chiede: 1, confermata: 1, giudicata: 0, installazioni: 1 }],
      "Q10 le conferme contano un'installazione vista in un giorno solo");
    assert.deepEqual(m.errori, [{ valore: "exfil-guard.py", n: 1, installazioni: 1 }], "Q10 gli errori contano un'installazione vista in un giorno solo");
    const r = await a.riepilogo("2026-10-01", AL, { settimana: true });
    assert.deepEqual(r.guardie, [{ valore: "block-dangerous.py", n: 1, installazioni: 1 }], "Q10 i blocchi contano un'installazione vista in un giorno solo");
    assert.deepEqual(r.guardieFrequenti, [], "Q10 le guardie frequenti contano un'installazione vista in un giorno solo");
  },
  // Le chiavi "una volta per installazione" (giorno 'sempre') se ne vanno con gli eventi della loro
  // installazione, dopo 12 mesi: prima restavano per sempre (#3507).
  async Q11() {
    const db = d1();
    const a = archivio(db);
    await a.scriviEventi([{ giorno: "2025-09-01", installazione: "vecchiaa", versione: "v1", sistema: "Darwin", evento: "setup", valore: "fine" }],
      "2025-09-01T10:00:00Z");
    await a.scriviEventi([{ giorno: "2026-10-12", installazione: "viva0000", versione: "v1", sistema: "Darwin", evento: "setup", valore: "fine" }],
      "2026-10-12T10:00:00Z");
    assert.equal(await a.primaVolta("sempre", "setup-fine:vecchiaa"), true, "Q11 la prima volta non è vera");
    assert.equal(await a.primaVolta("sempre", "setup-fine:viva0000"), true, "Q11 la prima volta non è vera");
    await a.pulisci("2025-10-16");
    const resto = (await db.prepare("SELECT chiave FROM contatori WHERE giorno = 'sempre' ORDER BY chiave").all()).results.map((r) => r.chiave);
    assert.deepEqual(resto, ["setup-fine:viva0000"], "Q11 pulisci() non toglie le chiavi \"sempre\" delle installazioni senza più eventi");
    assert.equal(await a.primaVolta("sempre", "setup-fine:viva0000"), false, "Q11 la chiave di un'installazione viva è sparita");
  },
  // Dal 22/10/2026 block-dangerous dice la regola: le conferme si sommano anche per guardia, e
  // ventuno regole non fanno sparire dal riepilogo un'altra guardia (#3799).
  async Q12() {
    const righe = [];
    for (const io of ["aaaaaaaa", "bbbbbbbb"]) {
      righe.push(["2026-10-01", io, "sessione"]);
      for (let i = 0; i < 21; i++) righe.push(["2026-10-10", io, "chiede", `block-dangerous.py.regola-${i}`]);
      righe.push(["2026-10-10", io, "confermata", "block-dangerous.py.regola-0"]);
    }
    righe.push(["2026-10-11", "aaaaaaaa", "chiede", "exfil-guard.py"]);
    const m = await (await con(righe)).miglioramento(AL);
    assert.ok(!m.conferme.some((x) => x.valore === "exfil-guard.py"), "Q12 prova: exfil-guard.py resta nelle prime 20 regole");
    assert.deepEqual(m.confermeGuardie, [
      { valore: "block-dangerous.py", chiede: 42, confermata: 2, giudicata: 0, installazioni: 2 },
      { valore: "exfil-guard.py", chiede: 1, confermata: 0, giudicata: 0, installazioni: 1 },
    ], "Q12 le conferme per guardia");
  },
  // Le installazioni rimaste indietro, con le query vere (23/10/2026): conta la versione dell'ultimo evento,
  // e solo chi il server ha visto in almeno due giorni.
  async Q13() {
    const a = await con([
      ["2026-10-18", "anna0000", "sessione", "", "v2026-10-19.3"], ["2026-10-19", "anna0000", "sessione", "", "v2026-10-19.3"],
      ["2026-10-22", "anna0000", "sessione", "", "v2026-10-22.2"],
      ["2026-10-19", "carl0000", "sessione", "", "v2026-10-19.2"], ["2026-10-23", "carl0000", "sessione", "", "v2026-10-19.2-1-gdf1c2d0"],
      ["2026-10-23", "nuov0000", "sessione", "", "v2026-10-14"],  // vista un giorno solo: non conta
      ["2026-10-10", "vecc0000", "sessione", "", "v2026-10-14"], ["2026-10-11", "vecc0000", "sessione", "", "v2026-10-14"],  // non attiva
    ]);
    const fuori = await a.indietro("2026-10-23");
    assert.deepEqual(fuori.map((x) => [x.installazione, x.rilascio, x.nuovo, x.dal, x.ultima]),
      [["carl0000", "v0.1.16", "v0.1.17", "2026-10-18", "2026-10-23"]], "Q13 installazioni indietro");
    assert.equal(await a.ultimoAvviso("indietro:carl0000"), null, "Q13 un avviso mai mandato ha un giorno");
    await a.incrementa("2026-10-23", "indietro:carl0000");
    assert.equal(await a.ultimoAvviso("indietro:carl0000"), "2026-10-23", "Q13 l'ultimo avviso non si ritrova");
    // Il riepilogo del lunedì guarda 30 giorni (#5640): porta anche vecc0000, ferma e silenziosa da 12 giorni.
    assert.deepEqual((await a.miglioramento("2026-10-23")).indietro.map((x) => x.installazione), ["carl0000", "vecc0000"],
      "Q13 il riepilogo non porta chi è indietro");
  },
  // Un'installazione ferma che non lavora da più di 3 giorni (#5640, il caso del 15/11/2026): niente avviso del giorno,
  // ma il riepilogo del lunedì la porta, col giorno dell'ultima attività. Oltre i 30 giorni esce anche dal riepilogo.
  async Q26() {
    const a = await con([
      ["2026-10-18", "anna0000", "sessione", "", "v2026-10-19.3"], ["2026-10-22", "anna0000", "sessione", "", "v2026-10-22.2"],
      ["2026-10-19", "anna1111", "sessione", "", "v2026-10-22.2"],
      ["2026-10-10", "zitt0000", "sessione", "plugin", "v2026-10-14"], ["2026-10-12", "zitt0000", "sessione", "plugin", "v2026-10-14"],
      ["2026-09-01", "anti0000", "sessione", "", "v2026-10-14"], ["2026-09-02", "anti0000", "sessione", "", "v2026-10-14"],
    ]);
    assert.deepEqual(await a.indietro("2026-10-23"), [], "Q26 l'avviso del giorno prende chi non lavora da 11 giorni");
    const m = await a.miglioramento("2026-10-23");
    assert.deepEqual(m.indietro.map((x) => [x.installazione, x.ultima]), [["zitt0000", "2026-10-12"]],
      "Q26 il riepilogo del lunedì perde l'installazione ferma e silenziosa, o prende quella oltre i 30 giorni");
    const testo = [].concat(testoMigliorare(m)).join("\n");
    assert.ok(testo.includes("attiva il 2026-10-12") && testo.includes("attive negli ultimi 30 giorni"),
      `Q26 il riepilogo non dice da quando tace: ${testo}`);
  },
  // Perché un'installazione è ferma (14/11/2026, #5610): l'ultimo esito dell'aggiornamento e la forma, plugin o clone.
  async Q23() {
    const a = await con([
      ["2026-10-18", "anna0000", "sessione", "plugin", "v2026-10-19.3"], ["2026-10-22", "anna0000", "sessione", "plugin", "v2026-10-22.2"],
      ["2026-10-19", "carl0000", "sessione", "clone", "v2026-10-19.2"], ["2026-10-20", "carl0000", "aggiorna", "rinviato", "v2026-10-19.2"],
      ["2026-10-21", "carl0000", "aggiorna", "bloccato-modifiche", "v2026-10-19.2"],
      ["2026-10-23", "carl0000", "sessione", "", "v2026-10-19.2"],
      ["2026-10-19", "dora0000", "sessione", "", "v2026-10-19.2"], ["2026-10-23", "dora0000", "sessione", "", "v2026-10-19.2"],
    ]);
    const fuori = await a.indietro("2026-10-23");
    assert.deepEqual(fuori.map((x) => [x.installazione, x.esito, x.forma]),
      [["carl0000", "bloccato-modifiche", "clone"], ["dora0000", "", ""]], "Q23 l'installazione ferma non dice esito e forma");
    const testo = [].concat(testoMigliorare(await a.miglioramento("2026-10-23"))).join("\n");
    assert.ok(testo.includes("clone, ultimo esito bloccato-modifiche"), `Q23 il riepilogo non dice perché è ferma: ${testo}`);
  },
  // Installazione nuova: vera solo finché dall'id non è arrivato niente (l'avviso Telegram parte una volta).
  // Chi si aggiorna da solo e apre ogni 3 giorni è indietro di poco e non è fermo (22/12/2026, #6849): niente avviso. Dopo
  // fermaAutomaticoGiorni senza installare, sì.
  async Q27() {
    const righe = [
      ["2026-12-17", "anna0000", "sessione", "plugin", "v0.2.40"], ["2026-12-18", "anna0000", "sessione", "plugin", "v0.2.41"],
      ["2026-12-18", "bice0000", "sessione", "plugin", "v0.2.41"], ["2026-12-19", "bice0000", "sessione", "plugin", "v0.2.41"],
      ["2026-12-16", "sola0000", "aggiorna", "automatico", "v0.2.32"],
      ["2026-12-18", "sola0000", "sessione", "plugin", "v0.2.40"], ["2026-12-21", "sola0000", "sessione", "plugin", "v0.2.40"],
    ];
    assert.deepEqual(await (await con(righe)).indietro("2026-12-21"), [], "Q27 chi si aggiorna da solo risulta fermo");
    const dopo = await con([...righe, ["2027-01-02", "sola0000", "sessione", "plugin", "v0.2.40"]]);
    assert.deepEqual((await dopo.indietro("2027-01-02")).map((x) => x.installazione), ["sola0000"], "Q27 un fermo vero dopo un automatico non si vede");
  },
  // Una macchina di chi mantiene Arturo (INSTALLAZIONI_INTERNE) resta fra le ferme, ed è segnata (22/12/2026, #7382).
  async Q28() {
    const a = archivio(d1(), { interne: ["faaa0000"] });
    for (const [giorno, installazione, versione] of [["2026-12-12", "anna0000", "v0.2.33"], ["2026-12-13", "anna0000", "v0.2.33"],
      ["2026-12-12", "bice0000", "v0.2.33"], ["2026-12-13", "bice0000", "v0.2.33"], ["2026-12-10", "faaa0000", "v0.2.32"],
      ["2026-12-11", "faaa0000", "v0.2.32"], ["2026-12-10", "altr0000", "v0.2.32"], ["2026-12-11", "altr0000", "v0.2.32"]])
      await a.scriviEventi([{ giorno, installazione, versione, sistema: "Darwin", evento: "sessione", valore: "plugin" }], `${giorno}T10:00:00Z`);
    const fuori = await a.indietro("2026-12-21", 30);
    assert.deepEqual(fuori.map((x) => [x.installazione, x.interna === true]).sort(), [["altr0000", false], ["faaa0000", true]],
      "Q28 una macchina interna ferma non è segnata, o lo è una esterna");
  },
  async Q06() {
    const a = await con([["2026-10-12", "aaaaaaaa", "sessione"]]);
    assert.equal(await a.installazioneNuova("aaaaaaaa"), false, "Q06 un'installazione già vista risulta nuova");
    assert.equal(await a.installazioneNuova("bbbbbbbb"), true, "Q06 un'installazione mai vista non risulta nuova");
    // Vista in più giorni: conta il giorno di arrivo, che il client non sceglie, e legge dall'indice.
    const base = d1();
    const p = archivio(base);
    const arriva = (giorno, ricevuto) => p.scriviEventi([{ giorno, installazione: "cccccccc", versione: "v1", sistema: "Darwin", evento: "sessione", valore: "" }], `${ricevuto}T10:00:00Z`);
    await arriva("2026-10-01", "2026-10-12");
    await arriva("2026-10-12", "2026-10-12");
    assert.equal(await p.vistaInPiuGiorni("cccccccc"), false, "Q06 bastano due giorni dichiarati dal client");
    await arriva("2026-10-12", "2026-10-13");
    assert.deepEqual([await p.vistaInPiuGiorni("cccccccc"), await p.vistaInPiuGiorni("dddddddd")], [true, false], "Q06 vista in due giorni di arrivo");
  },
  // Il riepilogo del lunedì sulle query vere: conta il lunedì della settimana prima, non il lunedì di oggi (24/10/2026).
  async Q14() {
    const a = await con([
      ["2026-10-18", "dddddddd", "sessione"],  // domenica della settimana prima ancora: fuori
      ["2026-10-19", "aaaaaaaa", "sessione"], ["2026-10-19", "a2a2a2a2", "sessione"],  // lunedì 19: dentro
      ["2026-10-25", "bbbbbbbb", "sessione"],  // domenica 25: dentro
      ["2026-10-26", "cccccccc", "sessione"],  // lunedì 26, il giorno del riepilogo: fuori
    ]);
    const email = [];
    await settimanale({ archivio: a, posta: async (m) => { email.push(m); }, adesso: new Date("2026-10-26T06:00:00Z") });
    assert.match(email[0].testo, /Installazioni attive: 3\nSessioni: 3\n/, "Q14 la settimana non conta dal lunedì 19 alla domenica 25");
  },
  // F1 della telemetria (24/10/2026). Le segnalazioni se ne vanno dopo 12 mesi, con la data degli eventi:
  // una di 366 giorni si cancella, una di 364 resta.
  async Q15() {
    const db = d1();
    const a = archivio(db);
    const s = (titolo) => ({ tipo: "problema", titolo, testo: "x", versione: "", sistema: "Darwin", installazione: "" });
    await a.salvaSegnalazione(s("di 366 giorni"), "2025-10-12T10:00:00Z");
    await a.salvaSegnalazione(s("di 364 giorni"), "2025-10-14T10:00:00Z");
    await pulizia({ archivio: a, adesso: new Date("2026-10-13T06:00:00Z") });
    const resto = (await db.prepare("SELECT titolo FROM segnalazioni ORDER BY id").all()).results.map((r) => r.titolo);
    assert.deepEqual(resto, ["di 364 giorni"], "Q15 pulisci() non cancella le segnalazioni più vecchie di 12 mesi");
  },
  // "Dove migliorare" conta gli ultimi 30 giorni in tutto il blocco: setup e ritenzione non contano più lo storico.
  async Q19() {
    const a = await con([
      ["2026-09-02", "vecchia0", "sessione"], ["2026-09-03", "vecchia0", "setup", "fase:0"], ["2026-09-03", "vecchia0", "setup", "fine"],  // 40 giorni fa
      ["2026-09-07", "ferma000", "sessione"], ["2026-09-08", "ferma000", "setup", "fase:4"],  // ferma da 35 giorni: fuori
      ["2026-10-02", "nuova000", "sessione"], ["2026-10-03", "nuova000", "setup", "fase:2"],  // ferma da 10 giorni: dentro
      ["2026-03-27", "antica00", "sessione"], ["2026-07-05", "antica00", "sessione"],  // nata 200 giorni fa: fuori da ogni soglia
      ["2026-08-04", "giovane0", "sessione"], ["2026-10-08", "giovane0", "turni", "2-5"],  // nata 70 giorni fa, usata al 65: dentro a 60
    ]);
    const m = await a.miglioramento(AL);
    assert.equal(m.setupIniziati, 1, "Q19 i setup iniziati contano oltre i 30 giorni");
    assert.equal(m.setupFiniti, 0, "Q19 i setup finiti contano oltre i 30 giorni");
    assert.deepEqual(m.setupFermi, [{ valore: "fase:2", n: 1 }], "Q19 i setup fermi contano oltre i 30 giorni");
    assert.deepEqual(m.ritenzione.soglie.find((x) => x.giorni === 60), { giorni: 60, idonee: 1, vive: 1 }, "Q19 la ritenzione conta tutto lo storico");
    // Anche chi non ha mai lanciato /setup: una nata 40 giorni fa resta fuori, una nata 11 giorni fa conta. La data è dopo
    // SETUP_DAL, così la finestra è l'unico filtro che le separa.
    const b = await con([
      ["2026-10-22", "mai00040", "sessione"], ["2026-10-23", "mai00040", "sessione"],
      ["2026-11-20", "mai00011", "sessione"], ["2026-11-21", "mai00011", "sessione"],
    ]);
    assert.equal((await b.miglioramento("2026-12-01")).setupMai, 1, "Q19 le installazioni senza /setup contano oltre i 30 giorni");
  },
  // Comandi, setup, versioni di Claude Code e aggiornamenti non applicati contano solo installazioni viste in almeno
  // due giorni: un id nuovo, tutto in un lotto di un giorno, non li sposta (24/10/2026).
  async Q20() {
    const a = await con([
      ["2026-10-10", "vera0000", "sessione"], ["2026-10-11", "vera0000", "comando", "fine"], ["2026-10-11", "vera0000", "setup", "fase:1"],
      ["2026-10-11", "vera0000", "claude", "2.1.290"], ["2026-10-11", "vera0000", "aggiorna", "rifiutato", "v2026-10-05"],
    ]);
    const finta = (evento, valore, versione = "v1") => ({ giorno: "2026-10-09", installazione: "finta000", versione, sistema: "Darwin", evento, valore });
    await a.scriviEventi([...Array.from({ length: 5 }, () => finta("comando", "inizio")), finta("setup", "fase:1"), finta("claude", "9.9.9"),
      finta("aggiorna", "rifiutato", "v2026-10-05"), { ...finta("sessione", ""), giorno: "2026-10-12" }], "2026-10-12T10:00:00Z");
    const r = await a.riepilogo("2026-10-06", AL, { settimana: true });
    assert.deepEqual(r.comandi, [{ valore: "fine", n: 1 }], "Q20 i comandi contano un'installazione vista in un giorno solo");
    assert.equal(r.migliorare.setupIniziati, 1, "Q20 i setup contano un'installazione vista in un giorno solo");
    assert.deepEqual(r.migliorare.claude, [{ valore: "2.1.290", n: 1 }], "Q20 le versioni di Claude Code contano un'installazione vista in un giorno solo");
    assert.deepEqual(r.migliorare.aggiornaStorti, [{ versione: "v2026-10-05", valore: "rifiutato", n: 1, installazioni: 1 }],
      "Q20 gli aggiornamenti contano un'installazione vista in un giorno solo");
    // Lo stesso per chi non ha mai lanciato /setup e per i setup fermi: un id visto in un giorno solo non li sposta.
    const c = await con([
      ["2026-11-20", "vista000", "sessione"], ["2026-11-21", "vista000", "sessione"],                   // due giorni, mai /setup: conta
      ["2026-11-20", "unavolta", "sessione"],                                                         // un giorno solo, mai /setup: fuori
      ["2026-11-10", "ferma001", "sessione"], ["2026-11-11", "ferma001", "setup", "fase:3"],           // ferma, due giorni: conta
      ["2026-11-12", "ferma002", "setup", "fase:5"],                                                  // ferma, un giorno solo: fuori
    ]);
    const mc = await c.miglioramento("2026-12-01");
    assert.equal(mc.setupMai, 1, "Q20 le installazioni senza /setup contano un'installazione vista in un giorno solo");
    assert.deepEqual(mc.setupFermi, [{ valore: "fase:3", n: 1 }], "Q20 i setup fermi contano un'installazione vista in un giorno solo");
  },
  // I contatori senza id (scartati, telegram-ko, email-ko) arrivano nel riepilogo, sommati nella finestra, e un
  // lotto con un evento ignoto passa in parte anche sulle query vere.
  async Q21() {
    const db = d1();
    const a = archivio(db);
    const res = await gestisci(new Request("https://arturo.example/v1/eventi", { method: "POST", body: JSON.stringify({
      installazione: "bbbbbbbb-1111", versione: "v1", sistema: "Darwin",
      eventi: [{ evento: "sessione" }, { evento: "guardia", valore: "hook-di-rossi" }] }) }),
      { archivio: a, posta: async () => {}, adesso: new Date("2026-10-12T10:00:00Z") });
    assert.deepEqual(await res.json(), { accettati: 1, scartati: 1 }, "Q21 il lotto non passa in parte sulle query vere");
    await a.incrementa("2026-10-12", "scartati", 4);
    await a.incrementa("2026-10-12", "telegram-ko");
    await a.incrementa("2026-10-12", "email-ko");
    await a.incrementa("2026-10-11", "email-ko");  // fuori dalla finestra (11, 12]
    await a.incrementa("2026-10-12", "avviso-segnalazione", 7);  // un'altra chiave: non conta
    const r = await a.riepilogo("2026-10-11", "2026-10-12");
    assert.deepEqual([r.scartati, r.telegramKo, r.emailKo], [5, 1, 1], "Q21 il riepilogo non porta i contatori senza id");
    const conId = (await db.prepare("SELECT chiave FROM contatori WHERE chiave LIKE '%bbbbbbbb%'").all()).results;
    assert.deepEqual(conId, [], "Q21 un contatore porta l'id dell'installazione");
    const salvati = (await db.prepare("SELECT valore FROM eventi WHERE evento = 'guardia'").all()).results;
    assert.deepEqual(salvati, [], "Q21 la guardia scartata è salvata");
  },
  // I banchi rossi nel riepilogo (4/11/2026, #4588): uno per banco e installazione, con l'ultima versione e il primo
  // giorno della finestra; fuori finestra non contano, e non serve il secondo giorno di VISTE.
  async QB1() {
    const a = await con([
      ["2026-10-11", "aaaaaaaa-1", "banchi", "test_guardie_unite.py", "v1"],  // fuori dalla finestra (11, 13]
      ["2026-10-12", "aaaaaaaa-1", "banchi", "test_guardie_unite.py", "v2026-10-21"],
      ["2026-10-13", "aaaaaaaa-1", "banchi", "test_guardie_unite.py", "v0.2.3"],  // il rilascio dopo, alfabeticamente prima
      ["2026-10-13", "aaaaaaaa-1", "banchi", "test_mod_skill.py", "v2"],
      ["2026-10-13", "bbbbbbbb-2", "banchi", "test_guardie_unite.py", "v2"],  // vista un giorno solo: conta lo stesso
      ["2026-10-13", "bbbbbbbb-2", "guardia", "data-guard.py"],
    ]);
    const r = await a.riepilogo("2026-10-11", AL);
    assert.deepEqual(r.banchi, [
      { valore: "test_guardie_unite.py", installazione: "aaaaaaaa-1", versione: "v0.2.3", dal: "2026-10-12" },
      { valore: "test_guardie_unite.py", installazione: "bbbbbbbb-2", versione: "v2", dal: "2026-10-13" },
      { valore: "test_mod_skill.py", installazione: "aaaaaaaa-1", versione: "v2", dal: "2026-10-13" },
    ], "QB1 i banchi rossi del riepilogo");
    assert.deepEqual((await a.riepilogo("2026-10-01", "2026-10-10")).banchi, [], "QB1 un banco fuori finestra entra nel riepilogo");
  },
  // Q25 (20/11/2026, #4793): dimentica cancella eventi, segnalazioni e contatori con l'id, e lascia quelli degli altri.
  async Q25() {
    const db = d1();
    const a = archivio(db);
    const io = "aaaaaaaa-1111", altro = "bbbbbbbb-2222";
    await a.scriviEventi([{ giorno: AL, installazione: io, versione: "v1", sistema: "Darwin", evento: "sessione", valore: "" },
      { giorno: AL, installazione: io, versione: "v1", sistema: "Darwin", evento: "comando", valore: "fine" },
      { giorno: AL, installazione: altro, versione: "v1", sistema: "Darwin", evento: "sessione", valore: "" }], `${AL}T10:00:00Z`);
    const s = (installazione) => ({ tipo: "problema", titolo: "t", testo: "x", versione: "v1", sistema: "Darwin", installazione });
    await a.salvaSegnalazione(s(altro), `${AL}T10:00:00Z`);
    const mia = await a.salvaSegnalazione(s(io), `${AL}T10:00:00Z`);
    await a.primaVolta("sempre", `setup-fine:${io}`);
    await a.primaVolta(AL, `rotta:${io}`);
    await a.primaVolta("sempre", `setup-fine:${altro}`);
    await a.incrementa(AL, "eventi", 3);
    assert.deepEqual(await a.dimentica(io, AL), { eventi: 2, segnalazioni: [mia], volta: 0 }, "Q25 dimentica non conta i dati dell'id");
    const conta = async (sql, ...v) => (await db.prepare(sql).bind(...v).first()).n;
    assert.equal(await conta("SELECT COUNT(*) AS n FROM eventi WHERE installazione = ?", io), 0, "Q25 restano eventi");
    assert.equal(await conta("SELECT COUNT(*) AS n FROM segnalazioni WHERE installazione = ?", io), 0, "Q25 restano segnalazioni");
    assert.equal(await conta("SELECT COUNT(*) AS n FROM contatori WHERE chiave LIKE ?", `%${io}`), 0, "Q25 restano contatori con l'id");
    assert.equal(await conta("SELECT COUNT(*) AS n FROM eventi WHERE installazione = ?", altro), 1, "Q25 via gli eventi di un altro");
    assert.equal(await conta("SELECT COUNT(*) AS n FROM segnalazioni WHERE installazione = ?", altro), 1, "Q25 via la segnalazione di un altro");
    assert.equal(await conta("SELECT COUNT(*) AS n FROM contatori WHERE chiave = ? OR chiave = 'eventi'", `setup-fine:${altro}`), 2,
      "Q25 via i contatori di un altro o i totali del giorno");
  },
  // dimentica() toglie solo i contatori con l'id, in ogni giorno (23/12/2026): "download" ha la forma di un id, e azzerava
  // "sito:download". Ogni contatore che logica.js compone con un id di installazione sta nell'elenco.
  async Q29() {
    const db = d1();
    const a = archivio(db);
    const io = "aaaaaaaa-1111";
    await a.incrementa("2026-10-12", "sito:download", 7);
    await a.incrementa(AL, "sito:download", 3);
    for (const c of ["rotta", "setup-fine", "segnala", "indietro"]) for (const giorno of ["2026-10-12", AL]) await a.incrementa(giorno, `${c}:${io}`);
    const resto = async () => (await db.prepare("SELECT giorno || ' ' || chiave || ' ' || n AS k FROM contatori ORDER BY 1").all()).results.map((r) => r.k);
    await a.dimentica("download", AL);
    assert.ok((await resto()).includes("2026-10-12 sito:download 7"), "Q29 l'id inventato \"download\" azzera i download del sito");
    await a.dimentica(io, AL);
    assert.deepEqual(await resto(), ["2026-10-12 sito:download 7", `${AL} sito:download 3`], "Q29 restano contatori con l'id, o se ne va un altro");
    const logica = readFileSync(new URL("./logica.js", import.meta.url), "utf8");
    const conId = [...logica.matchAll(/`([a-z-]+):\$\{(?:[a-z]+\.installazione|installazione|inst)\}`/g)].map((m) => m[1]);
    assert.ok(conId.length >= 4, "Q29 non trova i contatori con l'id in logica.js");
    assert.deepEqual(conId.filter((c) => !moduloArchivio.CONTATORI_CON_ID.includes(c)), [], "Q29 un contatore con l'id non si cancella con dimentica");
  },
  // Lancillotto è dismesso dal 14/11/2026 (#5617). Il Worker non crea più la sua tabella e il riepilogo non la
  // legge. La tabella è cancellata da D1: una copia rimasta in un database vecchio non rompe la pulizia.
  async QL1() {
    const db = d1();
    const a = archivio(db);
    await a.pulisci("2025-10-13");
    const tabella = async () => (await db.prepare(
      "SELECT COUNT(*) AS n FROM sqlite_master WHERE type = 'table' AND name = 'eventi_lancillotto'").first()).n;
    assert.equal(await tabella(), 0, "QL1 il Worker crea ancora eventi_lancillotto");
    await db.prepare(`CREATE TABLE eventi_lancillotto (giorno TEXT NOT NULL, ricevuto_giorno TEXT NOT NULL,
      installazione TEXT NOT NULL, versione TEXT NOT NULL, sistema TEXT NOT NULL, evento TEXT NOT NULL, valore TEXT NOT NULL DEFAULT '')`).run();
    await db.prepare("INSERT INTO eventi_lancillotto VALUES ('2025-01-01', '2025-01-01', 'aaaa1111-l', '0.2.0', 'macos-26', 'installa', 'nuova')").run();
    assert.equal("lancillotto" in await a.riepilogo("2026-10-11", "2026-10-12"), false, "QL1 il riepilogo porta ancora Lancillotto");
    await a.pulisci("2026-10-13");
  },
  // Le segnalazioni per la pagina privata (27/10/2026): l'elenco dal più recente, senza testo, col tetto;
  // la segnalazione intera col testo; null per un numero che non c'è.
  async QS1() {
    const a = archivio(d1());
    const s = (titolo) => ({ tipo: "problema", titolo, testo: `testo di ${titolo}`, versione: "v2026-10-13", sistema: "Darwin", installazione: "" });
    for (const t of ["prima", "seconda", "terza"]) await a.salvaSegnalazione(s(t), "2026-10-13T10:00:00Z");
    const elenco = await a.segnalazioni(2);
    assert.deepEqual(elenco.map((r) => r.titolo), ["terza", "seconda"], "QS1 ordine o tetto dell'elenco");
    assert.ok(elenco.every((r) => !("testo" in r)), "QS1 l'elenco porta il testo");
    assert.equal((await a.segnalazione(1)).testo, "testo di prima", "QS1 la segnalazione intera non ha il testo");
    assert.equal(await a.segnalazione(99), null, "QS1 un numero che non c'è non dà null");
  },
  // Chi lo usa (2/11/2026, #4539): una riga per installazione, giorni attivi e sessioni nella finestra, comandi
  // contati, versione dell'ultima riga, setup finito; un'installazione ferma resta con zero giorni; la rotta
  // vuole il token.
  async QU1() {
    const a = await con([
      ["2026-10-01", "aaaaaaaa-1", "sessione", "", "v1"],
      ["2026-10-10", "aaaaaaaa-1", "sessione", "", "v1"], ["2026-10-10", "aaaaaaaa-1", "sessione", "", "v1"],
      ["2026-10-10", "aaaaaaaa-1", "comando", "inizio", "v1"], ["2026-10-11", "aaaaaaaa-1", "comando", "fine", "v1"],
      ["2026-10-11", "aaaaaaaa-1", "comando", "fine", "v1"], ["2026-10-12", "aaaaaaaa-1", "sessione", "", "v2"],
      ["2026-10-12", "aaaaaaaa-1", "setup", "fine", "v2"],
      ["2026-09-20", "bbbbbbbb-2", "sessione", "", "v1"],
    ]);
    const uso = await a.uso("2026-10-06", AL);
    const io = uso.find((x) => x.installazione === "aaaaaaaa-1");
    const ferma = uso.find((x) => x.installazione === "bbbbbbbb-2");
    assert.deepEqual([io.giorniAttivi, io.sessioni, io.versione, io.prima, io.ultima, io.setupFinito],
      [3, 3, "v2", "2026-10-01", "2026-10-12", true], "QU1 giorni, sessioni, versione o setup dell'installazione attiva");
    assert.deepEqual(io.comandi, [{ valore: "fine", n: 2 }, { valore: "inizio", n: 1 }], "QU1 i comandi non sono contati");
    assert.deepEqual(io.perGiorno.map((g) => g.sessioni), [2, 0, 1], "QU1 le sessioni per giorno");
    assert.deepEqual([ferma.giorniAttivi, ferma.sessioni], [0, 0], "QU1 l'installazione ferma conta attività");
    const testo = testoUso(uso).join("\n");
    assert.ok(testo.includes("aaaaaaaa  3 giorni, 3 sessioni, fine, ultimo 2026-10-12"), "QU1 la riga dell'email: " + testo);
    assert.ok(testo.includes("ferme nella settimana: 1"), "QU1 l'email non conta le ferme");
    const token = "t".repeat(40);
    const chiedi = (h) => gestisci(new Request("https://arturo.example/v1/uso?dal=2026-10-06&al=2026-10-13", { headers: h }),
      { archivio: a, posta: async () => {}, adesso: new Date("2026-10-13T10:00:00Z"), token });
    assert.equal((await chiedi({})).status, 401, "QU1 la rotta risponde senza token");
    const json = await (await chiedi({ authorization: "Bearer " + token })).json();
    assert.deepEqual([json.dal, json.al, json.installazioni.length], ["2026-10-06", "2026-10-13", 2], "QU1 la rotta col token");
  },
  // Il giorno del recap del mattino (5/11/2026, #4810) sulle query vere: chi ha usato Arturo ieri, i giorni attivi
  // nella settimana, la media dei sette giorni prima, conferme, setup, segnalazioni e sito. Poi l'email intera.
  async QG1() {
    const a = await con([
      ["2026-10-06", "aaaaaaaa-1", "sessione"], ["2026-10-06", "bbbbbbbb-2", "sessione"],
      ["2026-10-06", "aaaaaaaa-1", "turni", "2-5"], ["2026-10-06", "bbbbbbbb-2", "turni", "1"], ["2026-10-07", "bbbbbbbb-2", "claude", "2.1.290"],
      ["2026-10-10", "aaaaaaaa-1", "sessione"], ["2026-10-10", "aaaaaaaa-1", "turni", "6-20"],
      ["2026-10-13", "aaaaaaaa-1", "sessione"], ["2026-10-13", "aaaaaaaa-1", "sessione"],
      ["2026-10-13", "aaaaaaaa-1", "comando", "fine"], ["2026-10-13", "aaaaaaaa-1", "skill", "todo"],
      ["2026-10-13", "aaaaaaaa-1", "durata", "5-30m"], ["2026-10-13", "aaaaaaaa-1", "chiede", "exfil-guard.py"],
      ["2026-10-13", "aaaaaaaa-1", "confermata", "exfil-guard.py"],
      ["2026-10-13", "cccccccc-3", "setup", "fase:0"], ["2026-10-13", "cccccccc-3", "setup", "fine"],
      ["2026-09-01", "dddddddd-4", "sessione"],
    ]);
    await a.salvaSegnalazione({ tipo: "problema", titolo: "Titolo riservato", testo: "Testo riservato", versione: "v1", sistema: "Darwin",
      installazione: "aaaaaaaa-1" }, "2026-10-13T09:00:00Z");
    await a.incrementa(AL, "sito:download", 2);
    const g = await a.giorno(AL);
    assert.deepEqual(g.uso.map((x) => x.installazione).sort(), ["aaaaaaaa-1", "cccccccc-3"], "QG1 chi ha usato Arturo il giorno");
    assert.equal(g.settimana.find((x) => x.installazione === "aaaaaaaa-1").giorniAttivi, 2, "QG1 i giorni attivi della settimana");
    assert.deepEqual([g.media.installazioni, g.media.sessioni], [3 / 7, 3 / 7], "QG1 la media dei sette giorni prima");
    assert.deepEqual(g.chiede, [{ valore: "exfil-guard.py", chiede: 1, confermata: 1, giudicata: 0, installazioni: 1 }], "QG1 le conferme del giorno");
    assert.deepEqual([g.setupIniziati, g.setupFiniti, g.download, g.feedback], [1, 1, 2, 0], "QG1 setup e sito");
    assert.deepEqual(g.segnalazioni, [{ id: 1, tipo: "problema", stato: "ricevuta" }], "QG1 le segnalazioni del giorno");
    const email = [];
    await giornaliero({ archivio: a, posta: async (m) => { email.push(m); }, adesso: new Date("2026-10-14T06:00:00Z"),
      leggi: "https://admin.example/segnalazioni" });
    assert.equal(email.length, 1, "QG1 il recap non parte");
    const { testo, html } = email[0];
    assert.match(testo, /^Arturo, il giorno 2026-10-13\n\nIeri 2 installazioni hanno usato Arturo, 2 sessioni\./, "QG1 la testa del testo: " + testo.slice(0, 200));
    assert.match(testo, /  aaaaaaaa  2 sessioni, 2 su 7, \/fine 1 · skill todo 1/, "QG1 la riga dell'installazione nel testo");
    assert.ok(html.includes(">aaaaaaaa<") && html.includes("https://admin.example/segnalazioni/1"), "QG1 id o link nell'HTML");
    assert.ok(!/riservato/.test(testo + html), "QG1 il recap porta il testo di una segnalazione");
  },
  // Lo sportello (4/11/2026, #3925) sulle query vere: ricevuta col codice, risposta col token, seguito, ritiro, e il
  // pacchetto tecnico svuotato dopo 90 giorni mentre il testo resta.
  async QC1() {
    const a = archivio(d1());
    const token = "t".repeat(40);
    const email = [];
    const opzioni = { archivio: a, posta: async (m) => { email.push(m); }, avviso: async () => {}, token, aggiunteEmail: true, adesso: new Date("2026-11-04T10:00:00Z") };
    const r = await gestisci(new Request("https://arturo.example/v1/segnalazioni", { method: "POST", body: JSON.stringify(
      { tipo: "problema", titolo: "t", testo: "testo", origine: "avvio", pacchetto: { banchi: "ROSSO" },
        contatto: { nome: "Persona Prova", email: "prova@example.com" } }) }), opzioni);
    const { numero, codice } = await r.json();
    const con = (percorso, init = {}) => gestisci(new Request(`https://arturo.example${percorso}`, init), opzioni);
    const persona = (percorso, init = {}) => con(percorso, { ...init, headers: { "x-arturo-codice": codice } });
    assert.equal((await con(`/v1/contributi/${numero}`, { method: "POST", headers: { authorization: `Bearer ${token}` },
      body: JSON.stringify({ stato: "serve-info", risposta: "Su quale cartella?" }) })).status, 200, "QC1 la risposta non si scrive");
    const letta = await (await persona(`/v1/contributi/${numero}`)).json();
    assert.deepEqual([letta.stato, letta.risposta], ["serve-info", "Su quale cartella?"], "QC1 la persona non legge la risposta");
    assert.equal((await persona(`/v1/contributi/${numero}/seguito`, { method: "POST", body: JSON.stringify({ testo: "Documenti" }) })).status, 201,
      "QC1 il seguito non si salva");
    assert.match(email.at(-1).testo, /Documenti/, "QC1 l'aggiunta non arriva per email");
    assert.doesNotMatch(email.at(-1).testo + email.at(-1).html, /Persona Prova|prova@example|ROSSO/, "QC1 l'email dell'aggiunta porta contatto o pacchetto");
    const intera = await a.segnalazione(numero);
    assert.deepEqual([intera.stato, JSON.parse(intera.seguiti).map((x) => x.testo), JSON.parse(intera.pacchetto), intera.origine],
      ["ricevuta", ["Documenti"], { banchi: "ROSSO" }, "avvio"], "QC1 seguito, pacchetto o origine non si leggono");
    assert.ok(!("codice_hash" in intera), "QC1 la segnalazione intera porta l'hash del codice");
    assert.equal((await a.segnalazioni(5))[0].stato, "ricevuta", "QC1 l'elenco non porta lo stato");
    // Il contatto (10/11/2026): l'elenco porta il nome, la segnalazione intera nome ed email, il ritiro li cancella.
    assert.equal((await a.segnalazioni(5))[0].contatto_nome, "Persona Prova", "QC1 l'elenco non porta il nome del contatto");
    assert.equal("contatto_email" in (await a.segnalazioni(5))[0], false, "QC1 l'elenco porta anche l'email");
    assert.deepEqual([intera.contatto_nome, intera.contatto_email], ["Persona Prova", "prova@example.com"], "QC1 il contatto non si legge");
    await pulizia({ archivio: a, adesso: new Date("2027-02-03T10:00:00Z") });
    const dopo = await a.segnalazione(numero);
    assert.deepEqual([dopo.pacchetto, dopo.testo], ["", "testo"], "QC1 dopo 90 giorni il pacchetto resta o il testo se ne va");
    assert.equal((await persona(`/v1/contributi/${numero}/ritira`, { method: "POST" })).status, 200, "QC1 il ritiro non riesce");
    const ritirata = await a.segnalazione(numero);
    assert.deepEqual([ritirata.titolo, ritirata.testo, ritirata.stato], ["(ritirata)", "", "ritirata"], "QC1 il ritiro lascia il testo");
    assert.deepEqual([ritirata.contatto_nome, ritirata.contatto_email], ["", ""], "QC1 il ritiro lascia il contatto");
    // Dal 24/12/2026 l'email può portare il testo: il numero ritirato va fra le copie da togliere.
    assert.ok((await a.copieDaTogliere()).includes(numero), "QC1 il ritiro non chiede di togliere la copia dalla casella");
    assert.deepEqual([ritirata.seguiti, ritirata.pacchetto, ritirata.installazione, ritirata.versione, ritirata.sistema, ritirata.origine,
      ritirata.versione_fix, ritirata.risposta], ["[]", "", "", "", "", "", "", ""], "QC1 il ritiro lascia aggiunte o dati tecnici");
  },
  // I difetti della revisione del 13/12/2026 (#7544) sulle query vere. QT1 (T04): un ritiro arrivato fra la lettura e la
  // scrittura di un seguito resta un ritiro. Un altro seguito arrivato in mezzo non si perde.
  async QT1() {
    const a = archivio(d1());
    const opzioni = { archivio: a, posta: async () => {}, adesso: new Date("2026-12-14T10:00:00Z") };
    const manda = (percorso, corpo, codice = "") => gestisci(new Request(`https://arturo.example/v1/${percorso}`, { method: "POST",
      headers: codice ? { "x-arturo-codice": codice } : {}, body: JSON.stringify(corpo) }), opzioni);
    const scrivi = a.seguitoContributo;
    const inMezzo = (cosa) => { a.seguitoContributo = async (...x) => { a.seguitoContributo = scrivi; await cosa(); return scrivi(...x); }; };
    const testi = async (n) => JSON.parse((await a.segnalazione(n)).seguiti).map((x) => x.testo);
    const nuova = async () => (await manda("segnalazioni", { tipo: "problema", titolo: "t", testo: "x" })).json();

    const uno = await nuova();
    inMezzo(() => manda(`contributi/${uno.numero}/seguito`, { testo: "primo" }, uno.codice));
    assert.equal((await manda(`contributi/${uno.numero}/seguito`, { testo: "secondo" }, uno.codice)).status, 201, "QT1 due seguiti insieme: uno fallisce");
    assert.deepEqual(await testi(uno.numero), ["primo", "secondo"], "QT1 due seguiti insieme: uno si perde");
    inMezzo(() => manda(`contributi/${uno.numero}/ritira`, {}, uno.codice));
    assert.equal((await manda(`contributi/${uno.numero}/seguito`, { testo: "terzo" }, uno.codice)).status, 409, "QT1 un seguito passa sopra un ritiro");
    assert.deepEqual([(await a.segnalazione(uno.numero)).stato, await testi(uno.numero)], ["ritirata", []], "QT1 il seguito riporta indietro i testi ritirati");
    assert.equal(await a.aggiornaContributo(uno.numero, { stato: "chiusa" }, "2026-12-14T11:00:00Z"), null, "QT1 una risposta cambia una segnalazione ritirata");
  },
  // QT2 (T07): D1 cade dopo il salvataggio. La persona riceve lo stesso la ricevuta, e un secondo invio con lo stesso
  // numero casuale ritrova la segnalazione, anche quando i due arrivano insieme e anche dopo il ritiro.
  async QT2() {
    const a = archivio(d1());
    const opzioni = { archivio: a, posta: async () => {}, adesso: new Date("2026-12-14T10:00:00Z") };
    const corpo = JSON.stringify({ tipo: "problema", titolo: "t", testo: "x", invio: "0123456789abcdef".repeat(2) });
    const manda = () => gestisci(new Request("https://arturo.example/v1/segnalazioni", { method: "POST", body: corpo }), opzioni);
    const incrementa = a.incrementa;
    a.incrementa = async (g, chiave, n) => {
      if (/^(avviso|email)-segnalazione$/.test(chiave)) throw new Error("D1 simulato");
      return incrementa(g, chiave, n);
    };
    const prima = await manda();
    assert.equal(prima.status, 201, "QT2 un guasto dopo il salvataggio fa fallire la risposta");
    a.incrementa = incrementa;
    const { numero, codice } = await prima.json();
    const numeroInvio = a.numeroInvio;
    let giri = 0;
    a.numeroInvio = async (h) => (giri++ ? numeroInvio(h) : null);  // l'altro invio arriva dopo il controllo
    for (const caso of ["insieme", "dopo"]) {
      const r = await (await manda()).json();
      assert.deepEqual([r.numero, r.codice], [numero, codice], `QT2 il secondo invio (${caso}) non ritrova la segnalazione`);
    }
    const con = (percorso, init = {}) => gestisci(new Request(`https://arturo.example/v1/contributi/${numero}${percorso}`,
      { ...init, headers: { "x-arturo-codice": codice } }), opzioni);
    assert.equal((await con("")).status, 200, "QT2 il codice del secondo invio non legge la segnalazione");
    assert.equal((await con("/ritira", { method: "POST" })).status, 200, "QT2 il codice del secondo invio non ritira");
    await manda();
    assert.deepEqual((await a.segnalazioni(10)).map((x) => x.titolo), ["(ritirata)"], "QT2 un secondo invio fa una segnalazione doppia o riporta quella ritirata");
  },
  // QT3 (T11): la pulizia gira ogni mattina, e il dato se ne va il giorno in cui compie 90 o 365 giorni. Il 15/12 è un martedì.
  async QT3() {
    const a = archivio(d1());
    const mattina = new Date("2026-12-15T06:00:00Z");
    const s = { tipo: "problema", titolo: "t", testo: "x", versione: "", sistema: "Darwin", installazione: "", pacchetto: "{}" };
    for (const giorni of [365, 364, 90, 89]) await a.salvaSegnalazione(s, new Date(mattina.getTime() - giorni * 86400000).toISOString());
    await programmato({ archivio: a, posta: async () => {}, adesso: mattina });
    const resto = await Promise.all([1, 2, 3, 4].map((n) => a.segnalazione(n)));
    assert.deepEqual(resto.map((x) => (x ? x.pacchetto : null)), [null, "", "", "{}"], "QT3 un dato resta oltre i 365 o i 90 giorni, o se ne va prima");
  },
  // QT4 (T08): con Telegram spento i numeri delle segnalazioni dimenticate arrivano lo stesso con l'email del mattino dopo.
  async QT4() {
    const a = archivio(d1());
    const io = "aaaaaaaa-1", email = [];
    const opzioni = { archivio: a, posta: async (m) => { email.push(m); }, avviso: avvisoTelegram({}), adesso: new Date("2026-12-14T10:00:00Z") };
    const manda = (percorso, corpo) => gestisci(new Request(`https://arturo.example/v1/${percorso}`, { method: "POST", body: JSON.stringify(corpo) }), opzioni);
    for (const installazione of [io, "bbbbbbbb-1", io]) await manda("segnalazioni", { tipo: "problema", titolo: "t", testo: "x", installazione });
    email.length = 0;
    assert.deepEqual(await (await manda("dimentica", { installazione: io })).json(), { eventi: 0, segnalazioni: 2, volta: 0 }, "QT4 dimentica non cancella");
    const mattina = { ...opzioni, adesso: new Date("2026-12-15T06:00:00Z") };
    await programmato(mattina);
    const copie = email.filter((m) => /Copie/.test(m.oggetto));
    assert.equal(copie.length, 1, "QT4 i numeri da cancellare non arrivano a chi mantiene Arturo");
    assert.match(copie[0].testo, /n\. 1, n\. 3\./, "QT4 l'email non dice i numeri giusti");
    assert.ok(!JSON.stringify(copie[0]).includes("aaaaaaaa"), "QT4 l'email porta l'id dimenticato");
    await programmato(mattina);
    assert.equal(email.filter((m) => /Copie/.test(m.oggetto)).length, 1, "QT4 gli stessi numeri ripartono ogni mattina");
  },
  // QT5 (T12): il conto del giorno e la ricerca dell'invio passano da un indice, non da tutta la tabella.
  async QT5() {
    const base = d1();
    const piani = [];
    const a = archivio({ ...base, prepare: (sql) => {
      piani.push(base.db.prepare(`EXPLAIN QUERY PLAN ${sql}`).all("x").map((r) => r.detail).join(" "));
      return base.prepare(sql);
    } });
    await a.contaSegnalazioni(AL);
    await a.numeroInvio("x");
    assert.equal(piani.length, 2, "QT5 le query non sono due");
    for (const piano of piani) assert.match(piano, /^SEARCH segnalazioni USING .*INDEX segnalazioni_/, `QT5 la query legge tutta la tabella: ${piano}`);
  },
  // Review del 7/11/2026, lotto L3 (#4973), finding 41 e 37: la deriva legge con tre query anche con cento id inventati,
  // dice quali installazioni sono viste in più giorni, lascia fuori dalla settimana chi tace da oltre 30 giorni e chiude
  // in lettura i valori salvati con le radici aperte.
  async Q22() {
    const base = d1();
    let query = 0;
    const contato = { ...base, prepare: (sql) => { query++; return base.prepare(sql); } };
    const a = archivio(contato);
    const scrivi = (giorno, installazione, valore, ricevuto = giorno) =>
      a.scriviEventi([{ giorno, installazione, versione: "v1", sistema: "Darwin", evento: "deriva", valore }], `${ricevuto}T10:00:00Z`);
    for (let i = 0; i < 100; i++) {
      await scrivi("2026-10-12", `finta-${String(i).padStart(4, "0")}`, "insieme:1");
      await scrivi("2026-10-12", `finta-${String(i).padStart(4, "0")}`, "file:docs/preventivo-rossi.md");
    }
    await scrivi("2026-10-11", "vera-0001", "insieme:1", "2026-10-11");
    await scrivi("2026-10-12", "vera-0001", "hook:hub.py", "2026-10-12");
    await scrivi("2026-08-01", "ferma-0001", "insieme:1", "2026-08-01");
    await scrivi("2026-08-02", "ferma-0001", "hook:hub.py", "2026-08-02");
    query = 0;
    const d = await a.deriva("2026-10-06", AL, true);
    assert.ok(query <= 3, `Q22 la deriva fa una query per installazione: ${query}`);
    const vera = d.find((x) => x.installazione === "vera-0001");
    assert.ok(vera && vera.vista === true && d.filter((x) => x.vista).length === 1, "Q22 la deriva non dice chi è visto in più giorni");
    assert.ok(!d.some((x) => x.installazione === "ferma-0001"), "Q22 un'installazione ferma da oltre 30 giorni resta nella settimana");
    assert.ok(!JSON.stringify(d).includes("preventivo"), "Q22 la deriva rilegge un valore con la radice aperta");
    assert.equal(d[0].installazione, "vera-0001", "Q22 le installazioni viste non vengono prima");
  },
  // M7 della memoria (15/11/2026): le due misure del piano e lo stato della memoria, nella finestra di 30 giorni.
  // aaaa: nata il 1/10, primo /fine il 4/10, due /inizio suoi e una rotazione. bbbb: nata il 10/10, mai /fine,
  // memoria spenta. cccc: nata ad agosto, fuori dalle nate della finestra. Tutte viste in due giorni (VISTE).
  async Q24() {
    const a = await con([
      ["2026-10-01", "aaaaaaaa", "sessione"], ["2026-10-01", "aaaaaaaa", "inizio", "persona"],
      ["2026-10-04", "aaaaaaaa", "comando", "fine"], ["2026-10-04", "aaaaaaaa", "sessione"],
      ["2026-10-05", "aaaaaaaa", "sessione"], ["2026-10-05", "aaaaaaaa", "inizio", "rotazione"],
      ["2026-10-06", "aaaaaaaa", "sessione"], ["2026-10-06", "aaaaaaaa", "inizio", "persona"],
      ["2026-10-04", "aaaaaaaa", "memoria", "accesa:1-10"], ["2026-10-06", "aaaaaaaa", "memoria", "accesa:11-50"],
      ["2026-10-04", "aaaaaaaa", "richiamo", "2-5/1"], ["2026-10-06", "aaaaaaaa", "richiamo", "1/0"],
      ["2026-10-06", "aaaaaaaa", "richiamo", "0/0"], ["2026-10-05", "aaaaaaaa", "salvataggio", "automatico"],
      ["2026-10-10", "bbbbbbbb", "sessione"], ["2026-10-11", "bbbbbbbb", "sessione"], ["2026-10-11", "bbbbbbbb", "memoria", "spenta"],
      ["2026-08-01", "cccccccc", "sessione"], ["2026-10-02", "cccccccc", "comando", "fine"],
    ]);
    const mem = (await a.miglioramento(AL)).memoria;
    assert.deepEqual(mem.inizio, [{ valore: "persona", n: 2 }, { valore: "rotazione", n: 1 }], "Q24 /inizio per origine");
    assert.equal(mem.sessioni, 6, "Q24 sessioni nella finestra");
    assert.deepEqual(mem.primoFine, { nate: 2, conFine: 1, mediana: 3 }, "Q24 tempo al primo /fine");
    assert.deepEqual(mem.stato, [{ valore: "accesa:11-50", n: 1 }, { valore: "spenta", n: 1 }], "Q24 l'ultimo stato della memoria");
    assert.deepEqual(mem.salvataggi, { n: 1, installazioni: 1 }, "Q24 salvataggi automatici");
    const testo = testoMigliorare(await a.miglioramento(AL)).join("\n");
    assert.match(testo, /\/inizio scritto dalla persona: 2 su 5 sessioni non aperte dalla rotazione \(40%\)/, "Q24 la quota di /inizio nel riepilogo");
    assert.match(testo, /Primo \/fine: 1 su 2 installazioni nate negli ultimi 30 giorni, dopo 3 giorni \(mediana\)/, "Q24 il primo /fine nel riepilogo");
    assert.match(testo, /Richiamo: 2 sessioni su 3 con note proposte \(67%\), 1 con almeno una nota aperta \(50%/, "Q24 il richiamo nel riepilogo");
    const r = await a.riepilogo("2026-10-06", AL, { settimana: true });
    assert.match(recapSettimana(r, { lunedi: "2026-10-07", domenica: AL }).html, />Memoria</, "Q24 il riepilogo HTML non ha la sezione Memoria");
  },
  // La migrazione dello sportello porta la tabella di prima alle stesse colonne, coi default, di schema.sql.
  async QM1() {
    const colonne = (x) => x.db.prepare("PRAGMA table_info(segnalazioni)").all().map((c) => [c.name, c.type, c.notnull, c.dflt_value]);
    const vecchia = d1(`CREATE TABLE segnalazioni (id INTEGER PRIMARY KEY AUTOINCREMENT, ricevuta TEXT NOT NULL, tipo TEXT NOT NULL,
      titolo TEXT NOT NULL, testo TEXT NOT NULL, versione TEXT NOT NULL DEFAULT '', sistema TEXT NOT NULL DEFAULT '',
      installazione TEXT NOT NULL DEFAULT '', email_inviata INTEGER NOT NULL DEFAULT 0);
      INSERT INTO segnalazioni (ricevuta, tipo, titolo, testo) VALUES ('2026-10-01T10:00:00Z', 'problema', 'vecchia', 'x');`);
    // Le migrazioni in ordine: lo sportello (4/11/2026), il contatto (10/11/2026), l'invio (14/12/2026).
    for (const m of ["2026-11-04-sportello.sql", "2026-11-10-contatto.sql", "2026-12-14-invio.sql"]) {
      vecchia.db.exec(readFileSync(new URL(`./migrazioni/${m}`, import.meta.url), "utf8"));
    }
    assert.deepEqual(colonne(vecchia), colonne(d1()), "QM1 la migrazione e schema.sql non danno le stesse colonne");
    const indici = (x) => x.db.prepare("SELECT name, sql FROM sqlite_master WHERE type = 'index' AND tbl_name = 'segnalazioni' ORDER BY name")
      .all().map((i) => [i.name, i.sql]);
    assert.deepEqual(indici(vecchia), indici(d1()), "QM1 la migrazione e schema.sql non danno gli stessi indici");
    const riga = await archivio(vecchia).segnalazione(1);
    assert.deepEqual([riga.stato, riga.seguiti, riga.pacchetto, riga.contatto_nome, riga.contatto_email], ["ricevuta", "[]", "", "", ""],
      "QM1 le righe di prima non prendono i default");
  },
  // Il giudice e chi mantiene Arturo (revisione del 22/11/2026, A6): `giudicata` sta in una colonna sua, e le installazioni di
  // INSTALLAZIONI_INTERNE restano fuori da "Dove migliorare" e dai comandi. Un valore che non è un id di 8 cifre si scarta.
  async QI1() {
    const a = archivio(d1(), { interne: "aaaaaaaa, zz, BBBBBBBB; drop" });
    for (const io of ["aaaaaaaa-1", "bbbbbbbb-1", "cccccccc-1"]) {
      for (const g of ["2026-10-01", "2026-10-10"]) {
        await a.scriviEventi([{ giorno: g, installazione: io, versione: "v1", sistema: "Darwin", evento: "sessione", valore: "" }], `${g}T10:00:00Z`);
      }
      const ev = ["chiede", "chiede", "confermata", "giudicata"].map((evento) => ({ giorno: "2026-10-10", installazione: io, versione: "v1",
        sistema: "Darwin", evento, valore: "exfil-guard.py" }));
      ev.push({ giorno: "2026-10-10", installazione: io, versione: "v1", sistema: "Darwin", evento: "comando", valore: "fine" });
      await a.scriviEventi(ev, "2026-10-10T11:00:00Z");
    }
    const r = await a.riepilogo("2026-10-06", AL, { settimana: true });
    assert.deepEqual(r.migliorare.conferme, [{ valore: "exfil-guard.py", chiede: 2, confermata: 1, giudicata: 1, installazioni: 1 }],
      "QI1 le conferme contano chi mantiene Arturo o non separano il giudice");
    assert.equal(r.migliorare.interne, 2, "QI1 l'elenco delle interne non scarta i valori storti");
    assert.deepEqual(r.comandi, [{ valore: "fine", n: 1 }], "QI1 i comandi contano chi mantiene Arturo");
    assert.equal(r.installazioni, 3, "QI1 le installazioni attive non contano più tutte");
    const testo = testoMigliorare(r.migliorare).join("\n");
    assert.match(testo, /exfil-guard\.py {2}2 \/ 1 \/ 100%, giudice 1, 1 installazione/, "QI1 la quota di sì conta i sì del giudice");
    assert.match(testo, /Senza le 2 installazioni di chi mantiene Arturo/, "QI1 il riepilogo non dice che le interne sono fuori");
  },
  // Le installazioni sbloccate (revisione del 22/11/2026, A7): avvisate come indietro negli ultimi 30 giorni, attive negli ultimi
  // giorni e non più indietro. Una ancora indietro, una ferma e una avvisata da più di 30 giorni restano fuori.
  async QS2() {
    const a = archivio(d1());
    const ev = (installazione, giorno) => a.scriviEventi([{ giorno, installazione, versione: "v1", sistema: "Darwin", evento: "sessione",
      valore: "" }], `${giorno}T10:00:00Z`);
    for (const [io, avviso, ultima] of [["aaaa1111-x", "2026-10-01", "2026-10-12"], ["bbbb2222-x", "2026-10-02", "2026-10-12"],
      ["cccc3333-x", "2026-10-03", "2026-10-01"], ["dddd4444-x", "2026-09-01", "2026-10-12"]]) {
      await a.incrementa(avviso, `indietro:${io}`);
      await ev(io, ultima);
    }
    const sbloccate = await a.sbloccate(AL, [{ installazione: "bbbb2222-x" }]);
    assert.deepEqual(sbloccate, ["aaaa1111-x"], "QS2 le sbloccate non sono le avvisate, attive e non più indietro");
  },
  // Per persona (revisione del 22/11/2026, A14): la vista uso porta forma e ultimo stato della memoria; le quote della memoria
  // contano solo le installazioni che mandano gli eventi della memoria; un'installazione con una versione che non è un
  // rilascio sta nella riga delle sconosciute.
  async QU2() {
    const a = await con([
      ["2026-10-01", "aaaa1111-x", "sessione", "plugin", "v0.2.20"], ["2026-10-12", "aaaa1111-x", "sessione", "plugin", "v0.2.20"],
      ["2026-10-12", "aaaa1111-x", "memoria", "accesa:1-10", "v0.2.20"], ["2026-10-12", "aaaa1111-x", "inizio", "persona", "v0.2.20"],
      ["2026-10-01", "bbbb2222-x", "sessione", "clone", "v0.1.2"], ["2026-10-12", "bbbb2222-x", "sessione", "clone", "v0.1.2"],
      ["2026-10-12", "bbbb2222-x", "sessione", "clone", "v0.1.2"],
      ["2026-10-01", "cccc3333-x", "sessione", "", "sconosciuta"], ["2026-10-12", "cccc3333-x", "sessione", "", "sconosciuta"],
    ]);
    const uso = new Map((await a.uso("2026-10-06", AL)).map((x) => [x.installazione, x]));
    assert.deepEqual([uso.get("aaaa1111-x").forma, uso.get("aaaa1111-x").memoria, uso.get("bbbb2222-x").forma, uso.get("bbbb2222-x").memoria],
      ["plugin", "accesa:1-10", "clone", ""], "QU2 la vista uso non dice forma e memoria per persona");
    const m = await a.miglioramento(AL);
    assert.deepEqual([m.memoria.sessioni, m.memoria.installazioni], [2, 1], "QU2 le quote della memoria contano chi non manda l'evento");
    assert.deepEqual(m.sconosciute, [{ installazione: "cccc3333-x", versione: "sconosciuta", ultima: "2026-10-12" }],
      "QU2 manca la riga delle versioni sconosciute");
    const testo = testoMigliorare(m).join("\n");
    assert.match(testo, /Versione sconosciuta[^\n]*\n {2}cccc3333 {2}sconosciuta, attiva il 2026-10-12/, "QU2 il riepilogo non mostra le sconosciute");
    assert.match(testo, /Installazioni che mandano gli eventi della memoria, le sole che contano qui: 1\./, "QU2 il riepilogo non dice su quante");
  },
  // La conferma per email (23/12/2026, #7780): migrazione e schema uguali; nella tabella non c'è l'indirizzo; vale per l'indirizzo e
  // non per il codice; un estraneo non la toglie e non la eredita; le richieste senza risposta se ne vanno con la loro iscrizione.
  async QT7() {
    const colonne = (x) => x.db.prepare("SELECT sql FROM sqlite_master WHERE name = 'conferme'").get().sql;
    const vecchia = d1("SELECT 1");
    vecchia.db.exec(readFileSync(new URL("./migrazioni/2026-12-23-conferme.sql", import.meta.url), "utf8"));
    const base = d1();
    assert.equal(colonne(vecchia), colonne(base), "QT7 la migrazione e schema.sql non danno la stessa tabella conferme");
    const a = archivio(base);
    const iscrivi = (email, codice_hash, giorno) => a.salvaIscritto({ nome: "", email, consenso: 2, codice_hash }, giorno);
    const stato = async () => (await a.iscritti()).map((x) => [x.email, x.confermato, x.chiesta]);
    const quante = async () => (await base.prepare("SELECT COUNT(*) AS n FROM conferme").first()).n;
    assert.equal(await a.chiediConferma("nessuno@example.com", "g0", "2026-10-01"), false, "QT7 si chiede a chi non è iscritto");
    await iscrivi("Vera@example.com", "h1", "2026-10-01");
    assert.deepEqual(await stato(), [["Vera@example.com", false, ""]], "QT7 un iscritto nuovo è già confermato");
    assert.equal(await a.chiediConferma("vera@example.com", "g1", "2026-10-01"), true, "QT7 la richiesta non si segna");
    assert.equal(await a.chiediConferma("VERA@example.com", "g2", "2026-10-02"), false, "QT7 parte una seconda richiesta");
    assert.ok(!/vera/i.test(JSON.stringify(await base.prepare("SELECT * FROM conferme").first())), "QT7 la tabella tiene l'indirizzo");
    await a.annullaConferma("vera@example.com", "g2");
    assert.equal(await quante(), 1, "QT7 un gettone sbagliato annulla la richiesta");
    assert.equal(await a.conferma("g1", "2026-10-31", "2026-10-01"), false, "QT7 un link scaduto conferma");
    assert.equal(await a.conferma("g2", "2026-10-02", "2026-09-02"), false, "QT7 un gettone sconosciuto conferma");
    assert.equal(await a.conferma("g1", "2026-10-02", "2026-09-02"), true, "QT7 il link buono non conferma");
    assert.equal(await a.conferma("g1", "2027-10-02", "2027-09-02"), true, "QT7 il secondo clic dice che il link non vale");
    await iscrivi("vera@example.com", "estraneo", "2026-10-03");
    await a.togliIscritto("estraneo");
    assert.deepEqual(await stato(), [["Vera@example.com", true, "2026-10-01"]], "QT7 un estraneo toglie l'iscrizione o la conferma");
    await a.annullaConferma("vera@example.com", "g1");
    assert.equal(await quante(), 1, "QT7 si annulla una conferma già data");
    await a.togliIscritto("h1");
    await iscrivi("vera@example.com", "estraneo", "2026-10-04");
    assert.deepEqual(await stato(), [["vera@example.com", false, ""]], "QT7 chi riscrive l'indirizzo eredita la conferma");
    // Togliersi e rimettersi prima della risposta non fa partire un'altra email.
    await a.chiediConferma("vera@example.com", "g3", "2026-10-04");
    await a.togliIscritto("estraneo");
    assert.equal(await a.conferma("g3", "2026-10-05", "2026-09-05"), false, "QT7 conferma un'iscrizione che non c'è più");
    await iscrivi("vera@example.com", "estraneo", "2026-10-04");
    assert.equal(await a.chiediConferma("vera@example.com", "g4", "2026-10-05"), false, "QT7 togliersi e rimettersi fa partire un'altra email");
    // Un codice che cambia indirizzo lascia andare la conferma di quello di prima.
    await iscrivi("prima@example.com", "h5", "2026-10-04");
    await a.chiediConferma("prima@example.com", "g5", "2026-10-04");
    await a.conferma("g5", "2026-10-04", "2026-09-04");
    await iscrivi("dopo@example.com", "h5", "2026-10-05");
    assert.equal(await quante(), 1, "QT7 resta la conferma di un indirizzo che non c'è più");
    // Il sì ridato dopo la richiesta resta alla scadenza, quello di prima se ne va.
    await a.chiediConferma("dopo@example.com", "g6", "2026-10-04");
    await a.pulisciConferme("2026-10-03");
    assert.equal(await quante(), 2, "QT7 la pulizia toglie una richiesta ancora buona");
    await a.pulisciConferme("2026-10-04");
    assert.deepEqual([await stato(), await quante()], [[["dopo@example.com", false, ""]], 0], "QT7 la pulizia delle richieste scadute è sbagliata");
    await a.chiediConferma("dopo@example.com", "g7", "2026-10-05");
    await a.conferma("g7", "2026-10-05", "2026-09-05");
    await a.pulisciConferme("2027-10-05");
    assert.deepEqual(await stato(), [["dopo@example.com", true, "2026-10-05"]], "QT7 la pulizia toglie chi ha confermato");
    await a.togliEmail("DOPO@example.com");
    assert.equal(await quante(), 0, "QT7 chi esce dal link dell'email lascia la conferma");
  },
  async QM3() {
    const colonne = (x) => x.db.prepare("SELECT sql FROM sqlite_master WHERE name = 'iscritti'").get().sql;
    const vecchia = d1("SELECT 1");
    vecchia.db.exec(readFileSync(new URL("./migrazioni/2026-12-14-iscritti.sql", import.meta.url), "utf8"));
    assert.equal(colonne(vecchia), colonne(d1()), "QM3 la migrazione e schema.sql non danno la stessa tabella iscritti");
  },
  // Il nome legato all'installazione (22/12/2026, #7749): migrazione e schema uguali; una riga per id; se ne va col ritiro,
  // con `dimentica` e con l'ultimo evento, mai prima; nel riepilogo che va per email non c'è.
  async QN1() {
    const colonne = (x) => x.db.prepare("SELECT sql FROM sqlite_master WHERE name = 'persone'").get().sql;
    const vecchia = d1("SELECT 1");
    vecchia.db.exec(readFileSync(new URL("./migrazioni/2026-12-22-persone.sql", import.meta.url), "utf8"));
    const base = d1();
    assert.equal(colonne(vecchia), colonne(base), "QN1 la migrazione e schema.sql non danno la stessa tabella persone");
    const a = archivio(base);
    const persona = (installazione, email) => ({ installazione, email, nome: "Persona Prova", consenso: 3 });
    const chi = async () => (await a.persone()).map((x) => x.email).sort();
    await a.salvaPersona(persona("aaaaaaaa-1", "vecchia@example.com"), "2026-10-01");
    await a.salvaPersona(persona("aaaaaaaa-1", "uno@example.com"), "2026-10-02");
    await a.salvaPersona(persona("bbbbbbbb-2", "due@example.com"), "2026-10-02");
    await a.salvaPersona(persona("cccccccc-3", "tre@example.com"), "2026-10-02");
    assert.deepEqual(await chi(), ["due@example.com", "tre@example.com", "uno@example.com"], "QN1 un secondo invio non aggiorna la riga");
    await a.scriviEventi([{ giorno: "2026-10-12", installazione: "aaaaaaaa-1", versione: "v0.2.47", sistema: "Darwin", evento: "sessione", valore: "" },
      { giorno: "2026-10-12", installazione: "bbbbbbbb-2", versione: "v0.2.47", sistema: "Darwin", evento: "sessione", valore: "" }], "2026-10-12T10:00:00Z");
    assert.ok(!JSON.stringify(await a.riepilogo("2026-10-06", "2026-10-13", { settimana: true })).includes("example.com"), "QN1 il riepilogo porta un'email");
    await a.pulisci("2026-10-05");
    assert.deepEqual(await chi(), ["due@example.com", "uno@example.com"], "QN1 la pulizia toglie chi ha eventi, o lascia chi non ne ha più");
    await a.dimentica("aaaaaaaa-1", "2026-10-13");
    assert.deepEqual(await chi(), ["due@example.com"], "QN1 dimentica lascia il nome");
    await a.togliPersona("bbbbbbbb-2");
    assert.deepEqual(await chi(), [], "QN1 il ritiro lascia il nome");
    await a.incrementa("2026-10-12", "persona-ip:abc");
    await a.dimenticaMittenti("2026-10-13");
    assert.equal((await base.prepare("SELECT COUNT(*) AS n FROM contatori WHERE chiave LIKE 'persona-ip:%'").first()).n, 0, "QN1 l'impronta della rete resta oltre il giorno");
  },
  // Volta (22/12/2026, #7503): migrazione e schema uguali; un reinvio riscrive la riga; i numeri di Arturo restano identici
  // prima e dopo l'arrivo dei giorni di Volta; `dimentica` e la pulizia dei 12 mesi la raggiungono.
  async QW1() {
    const colonne = (x) => x.db.prepare("SELECT sql FROM sqlite_master WHERE name LIKE 'volta_giorni%' ORDER BY name").all().map((r) => r.sql);
    const vecchia = d1("SELECT 1");
    vecchia.db.exec(readFileSync(new URL("./migrazioni/2026-12-22-volta.sql", import.meta.url), "utf8"));
    const base = d1();
    assert.deepEqual(colonne(vecchia), colonne(base), "QW1 la migrazione e schema.sql non danno la stessa tabella");
    const a = archivio(base);
    for (const g of ["2026-10-11", "2026-10-12"]) {
      await a.scriviEventi([{ giorno: g, installazione: "aaaaaaaa-1", versione: "v0.2.47", sistema: "Darwin", evento: "comando", valore: "fine" }], `${g}T10:00:00Z`);
    }
    const numeri = async () => JSON.stringify([await a.uso("2026-09-13", AL, { settimane: 26 }), await a.quante(AL), await a.miglioramento(AL),
      await a.riepilogo("2026-10-06", AL, { settimana: true }), await a.indietro(AL)]);
    const prima = await numeri();
    const giorno = (installazione, g, gesti = "1-5") => ({ installazione, giorno: g, consenso: 1, app: "0.1.20.1824", mod: 100, sistema: "Darwin",
      arturo: "no", gesti, funzioni: "sessione" });
    await a.scriviVolta(giorno("eeeeeeee-1", "2026-10-11"), "2026-10-12");
    await a.scriviVolta(giorno("eeeeeeee-1", "2026-10-11", "21+"), "2026-10-13");
    await a.scriviVolta(giorno("eeeeeeee-1", "2026-10-12"), "2026-10-13");
    await a.scriviVolta(giorno("ffffffff-2", "2025-10-13"), "2026-10-13");
    assert.equal(await numeri(), prima, "QW1 i giorni di Volta spostano i numeri di Arturo");
    const righe = () => base.db.prepare("SELECT installazione, giorno, ricevuto_giorno, gesti FROM volta_giorni ORDER BY installazione, giorno").all().map((r) => Object.values(r).join(" "));
    assert.deepEqual(await righe(), ["eeeeeeee-1 2026-10-11 2026-10-12 21+", "eeeeeeee-1 2026-10-12 2026-10-13 1-5", "ffffffff-2 2025-10-13 2026-10-13 1-5"],
      "QW1 un reinvio raddoppia la riga o cambia il giorno di arrivo");
    assert.deepEqual([await a.voltaNuova("eeeeeeee-1"), await a.voltaNuova("aaaaaaaa-1")], [false, true], "QW1 un id di Arturo vale per Volta");
    await pulizia({ archivio: a, adesso: new Date(`${AL}T06:00:00Z`) });
    assert.equal(righe().length, 2, "QW1 la pulizia dei 12 mesi non tocca Volta");
    assert.equal((await a.dimentica("aaaaaaaa-1", AL)).volta, 0, "QW1 dimentica di Arturo conta righe di Volta");
    assert.equal(righe().length, 2, "QW1 dimentica di Arturo cancella Volta");
    const r = await gestisci(new Request("https://arturo.example/v1/dimentica", { method: "POST", body: JSON.stringify({ installazione: "eeeeeeee-1" }) }),
      { archivio: a, posta: async () => {}, avviso: async () => { throw new Error("QW1 il campanello suona per Volta"); } });
    assert.deepEqual([r.status, await r.json()], [200, { eventi: 0, segnalazioni: 0, volta: 2 }], "QW1 dimentica non risponde coi giorni di Volta");
    assert.deepEqual(righe(), [], "QW1 dimentica lascia i giorni di Volta");
  },
  // I numeri di Volta: attive a 7 e 28 giorni, quarta settimana, con e senza Arturo. Fuori gli id visti un giorno solo e le
  // macchine di chi la mantiene. Un gruppo sotto 5 non esce per nome, e nessun id esce mai.
  async QW2() {
    const a = archivio(d1(), { interne: "99999999" });
    const manda = (installazione, giorni, altro = {}) => Promise.all(giorni.map((g) => a.scriviVolta({ installazione, giorno: g, consenso: 1,
      app: "0.1.20.1824", mod: 99, sistema: "Darwin", arturo: "manda", gesti: "1-5", funzioni: "sessione", ...altro }, g)));
    for (let i = 0; i < 5; i++) await manda(`aaaaaaa${i}-v`, ["2026-10-09", "2026-10-12"]);
    await manda("bbbbbbbb-v", ["2026-09-20", "2026-10-01"], { arturo: "no", sistema: "Windows", funzioni: "coda,sessione", app: "0.1.20.924" });
    await manda("cccccccc-v", ["2026-08-20", "2026-09-12"], { arturo: "tace" });            // viva alla quarta settimana, ferma da 31 giorni
    await manda("dddddddd-v", ["2026-08-20", "2026-08-21"]);                                 // idonea, non viva
    await manda("dddddddd-w", ["2026-10-12"], { arturo: "non-so", mod: 99999 });             // un giorno solo
    await manda("99999999-v", ["2026-10-10", "2026-10-12"], { arturo: "no", mod: 100 });     // di chi la mantiene
    const token = "t".repeat(40);
    const r = await gestisci(new Request(`https://arturo.example/v1/volta/uso?al=${AL}`, { headers: { authorization: `Bearer ${token}` } }),
      { archivio: a, posta: async () => {}, token });
    const dati = await r.json();
    assert.deepEqual(dati, { al: AL, attive7: 5, attive28: 6, quartaSettimana: { vive: 1, su: 2 }, ultima: { app: "0.1.20.1824", conApp: 5, mod: 99, conMod: 6 },
      arturo: { no: 1, manda: 5, tace: 0, "non-so": 0 }, sistemi: [{ valore: "Darwin", n: 5 }, { valore: "altro", n: 1 }],
      funzioni: [{ valore: "sessione", n: 6 }], funzioniPoche: 1, unGiornoSolo: 1, interne: 1 }, "QW2 i numeri di Volta non tornano");
    assert.ok(!/-v|bbbbbbbb/.test(JSON.stringify(dati)), "QW2 esce un id");
  },
  // Gli iscritti agli aggiornamenti (14/12/2026, #7547): stesso codice, riga aggiornata; due computer, una riga in elenco;
  // un codice toglie solo la sua (23/12/2026, #7780); la pulizia e `dimentica` non li toccano.
  async QT6() {
    const base = d1();
    const a = archivio(base);
    await a.salvaIscritto({ nome: "", email: "vecchia@example.com", consenso: 2, codice_hash: "h1" }, "2026-10-01");
    await a.salvaIscritto({ nome: "Uno", email: "uno@example.com", consenso: 2, codice_hash: "h1" }, "2026-10-02");
    await a.salvaIscritto({ nome: "Uno", email: "UNO@example.com", consenso: 2, codice_hash: "h2" }, "2026-10-03");
    await a.salvaIscritto({ nome: "", email: "due@example.com", consenso: 2, codice_hash: "h3" }, "2026-10-04");
    assert.deepEqual((await a.iscritti()).map((x) => x.email), ["UNO@example.com", "due@example.com"], "QT6 l'elenco ha un doppione o un indirizzo vecchio");
    await a.pulisci("2027-12-31");
    await a.dimentica("aaaaaaaa-1", "2026-10-13");
    assert.equal((await a.iscritti()).length, 2, "QT6 la pulizia cancella gli iscritti");
    await a.togliIscritto("sconosciuto");
    assert.equal((await a.iscritti()).length, 2, "QT6 un codice sconosciuto cancella qualcuno");
    await a.togliIscritto("h1");
    assert.deepEqual((await a.iscritti()).map((x) => x.email), ["UNO@example.com", "due@example.com"], "QT6 un codice toglie la riga di un altro");
    await a.togliIscritto("h2");
    assert.deepEqual((await a.iscritti()).map((x) => x.email), ["due@example.com"], "QT6 il codice non toglie la sua riga");
    assert.equal(await a.togliEmail("DUE@example.com"), 1, "QT6 togliEmail non trova l'indirizzo");
    assert.equal((await a.iscritti()).length, 0, "QT6 togliEmail non cancella");
    await a.incrementa("2026-10-12", "iscrivi-ip:abc");
    await a.dimenticaMittenti(AL);
    assert.equal((await base.prepare("SELECT COUNT(*) AS n FROM contatori").first()).n, 0, "QT6 l'impronta della rete resta oltre il giorno");
  },
  // Le migrazioni passano da `wrangler d1 migrations apply` (revisione del 22/11/2026, A4): segna-migrazioni.sql elenca
  // ogni file di migrazioni/, così un D1 nuovo fatto con schema.sql non le riapplica. Gira su schema.sql senza errori.
  async QM2() {
    const segna = readFileSync(new URL("./segna-migrazioni.sql", import.meta.url), "utf8");
    const file = readdirSync(new URL("./migrazioni/", import.meta.url)).filter((n) => n.endsWith(".sql")).sort();
    const mancano = file.filter((n) => !segna.includes(`('${n}')`));
    assert.deepEqual(mancano, [], "QM2 una migrazione non sta in segna-migrazioni.sql");
    const nuovo = d1();
    nuovo.db.exec(segna);
    nuovo.db.exec(segna);
    const fatte = nuovo.db.prepare("SELECT name FROM d1_migrations ORDER BY name").all().map((r) => r.name);
    assert.deepEqual(fatte, file, "QM2 segna-migrazioni.sql non segna le migrazioni una volta ciascuna");
  },
  // Il filtro VISTE si legge una volta per richiesta (#7284, 7/12/2026): "Dove migliorare" fa una sola lettura delle
  // installazioni viste, una scrittura di eventi la fa rifare, e un id con un apice arrivato nel database resta fuori.
  async QV1() {
    const base = d1();
    let letture = 0;
    const conta = { ...base, prepare: (sql) => { if (sql.includes("HAVING COUNT(DISTINCT ricevuto_giorno)")) letture += 1; return base.prepare(sql); } };
    const a = archivio(conta);
    const scrivi = (giorno, installazione) => a.scriviEventi(
      [{ giorno, installazione, versione: "v1", sistema: "Darwin", evento: "claude", valore: "2.1.290" }], `${giorno}T10:00:00Z`);
    await scrivi("2026-10-11", "aaaaaaaa");
    await scrivi("2026-10-12", "aaaaaaaa");
    base.db.exec("INSERT INTO eventi (giorno, ricevuto_giorno, installazione, versione, sistema, evento, valore) VALUES " +
      "('2026-10-11', '2026-10-11', 'x'' OR 1=1 --', 'v1', 'Darwin', 'claude', '2.1.290'), " +
      "('2026-10-12', '2026-10-12', 'x'' OR 1=1 --', 'v1', 'Darwin', 'claude', '2.1.290')");
    assert.deepEqual((await a.miglioramento(AL)).claude, [{ valore: "2.1.290", n: 1 }], "QV1 l'id con l'apice entra nei conti");
    assert.equal(letture, 1, "QV1 le installazioni viste si leggono più di una volta per richiesta");
    await scrivi("2026-10-11", "bbbbbbbb");
    await scrivi("2026-10-12", "bbbbbbbb");
    assert.deepEqual((await a.miglioramento(AL)).claude, [{ valore: "2.1.290", n: 2 }], "QV1 dopo una scrittura il filtro resta quello vecchio");
    assert.equal(letture, 2, "QV1 la scrittura non fa rileggere le installazioni viste");
  },
  // Tremila installazioni con l'id lungo (23/12/2026): recap, riepilogo e cron passano, e ognuna conta. L'elenco nel testo delle
  // query le portava oltre il limite di D1. dimentica() toglie la riga, e dopo la pulizia l'elenco si rifà da capo.
  async QV3() {
    const base = d1();
    const id = (i) => `lunga-${i}-`.padEnd(64, "z");
    const metti = base.db.prepare("INSERT INTO eventi (giorno, ricevuto_giorno, installazione, versione, sistema, evento, valore) VALUES (?, ?, ?, 'v0.2.47', 'Darwin', 'claude', '2.1.290')");
    base.db.exec("BEGIN");
    for (let i = 0; i < 3000; i++) for (const g of ["2026-10-10", "2026-10-12"]) metti.run(g, g, id(i));
    metti.run("2026-10-12", "2026-10-12", "un-giorno-solo");
    metti.run("2025-10-01", "2025-10-01", "scade-con-la-pulizia");
    metti.run("2026-10-12", "2026-10-12", "scade-con-la-pulizia");
    base.db.exec("COMMIT");
    const a = archivio(base);
    assert.deepEqual((await a.miglioramento(AL)).claude, [{ valore: "2.1.290", n: 3001 }], "QV3 le installazioni viste non contano tutte, o conta chi è stato visto un giorno solo");
    const token = "t".repeat(40);
    assert.equal((await gestisci(new Request("https://arturo.example/v1/riepilogo", { headers: { authorization: `Bearer ${token}` } }),
      { archivio: archivio(base), posta: async () => {}, adesso: new Date(`${AL}T10:00:00Z`), token })).status, 200, "QV3 il riepilogo cade con tante installazioni");
    const viste = () => base.db.prepare("SELECT COUNT(*) AS n FROM viste").get().n;
    await a.dimentica(id(0), AL);
    assert.equal(base.db.prepare("SELECT COUNT(*) AS n FROM viste WHERE installazione = ?").get(id(0)).n, 0, "QV3 dimentica lascia l'id fra le viste");
    await programmato({ archivio: archivio(base), posta: async () => {}, adesso: new Date(`${AL}T06:00:00Z`) });
    assert.equal(viste(), 0, "QV3 la pulizia non fa rifare l'elenco");
    assert.deepEqual((await a.miglioramento(AL)).claude, [{ valore: "2.1.290", n: 2999 }], "QV3 dopo la pulizia conta ancora chi è rimasto con un giorno solo");
  },
  // Le query cercano fra le viste con l'indice, e nessuna rilegge tutti gli eventi per rifare l'elenco: è il costo che #7284 aveva
  // tolto. La migrazione e schema.sql danno la stessa tabella.
  async QV4() {
    const base = d1();
    const lette = [];
    const a = archivio({ ...base, prepare: (sql) => { lette.push(sql); return base.prepare(sql); } });
    await a.riepilogo("2026-10-06", AL, { settimana: true });
    const conViste = lette.filter((sql) => sql.includes("FROM viste)"));
    assert.ok(conViste.length >= 15, `QV4 le query filtrate sono solo ${conViste.length}`);
    assert.equal(lette.filter((sql) => sql.includes("INTO viste")).length, 1, "QV4 l'elenco delle viste si rifà più volte in una richiesta");
    for (const sql of conViste) {
      const piano = base.db.prepare(`EXPLAIN QUERY PLAN ${sql}`).all(...Array((sql.match(/\?/g) || []).length).fill(AL)).map((r) => r.detail);
      assert.ok(!piano.some((x) => /^SCAN viste/.test(x)), `QV4 una query scorre tutte le viste: ${piano.join(" | ")}`);
    }
    const tabella = (x) => x.db.prepare("SELECT sql FROM sqlite_master WHERE name = 'viste'").get().sql;
    const vecchia = d1("SELECT 1");
    vecchia.db.exec(readFileSync(new URL("./migrazioni/2026-12-23-viste.sql", import.meta.url), "utf8"));
    assert.equal(tabella(vecchia), tabella(base), "QV4 la migrazione e schema.sql non danno la stessa tabella viste");
  },
  // Il tetto per IP delle segnalazioni (revisione di sicurezza del 5/12/2026): le impronte dei giorni passati se ne vanno
  // col cron del mattino, quelle di oggi restano, e gli altri contatori non si toccano.
  async QP1() {
    const base = d1();
    const a = archivio(base);
    await a.incrementa("2026-10-12", "segnala-ip:abc");
    await a.incrementa(AL, "segnala-ip:def");
    for (const cosa of ["nuove", "rotta", "feedback", "iscrivi", "persona"]) await a.incrementa("2026-10-12", `${cosa}-ip:abc`);
    await a.incrementa("2026-10-12", "segnala:1b2c3d4e-aaaa-bbbb");
    await a.incrementa("2026-10-12", "eventi");
    await a.dimenticaMittenti(AL);
    const resto = (await base.prepare("SELECT giorno || ' ' || chiave AS k FROM contatori ORDER BY 1").all()).results.map((r) => r.k);
    assert.deepEqual(resto, ["2026-10-12 eventi", "2026-10-12 segnala:1b2c3d4e-aaaa-bbbb", `${AL} segnala-ip:def`],
      "QP1 le impronte di ieri restano, o se ne va un altro contatore");
  },
  // Il contatore dice il vero (12/12/2026, #7503): un giorno è della persona se c'è un comando, un setup o dei messaggi
  // suoi. La rotazione lancia /inizio da sola e il suo messaggio conta come turno: quei due si tolgono. Le sessioni, la
  // versione di Claude Code e i banchi non dicono niente su chi c'era.
  async QU3() {
    const io = "aaaaaaaa-1";
    const a = await con([
      ["2026-10-07", io, "sessione"], ["2026-10-07", io, "claude", "2.1.290"], ["2026-10-07", io, "banchi", "exfil-guard"],  // nessuno
      ["2026-10-08", io, "sessione"], ["2026-10-08", io, "comando", "inizio"], ["2026-10-08", io, "inizio", "rotazione"],
      ["2026-10-08", io, "turni", "1"],  // solo la rotazione
      ["2026-10-09", io, "comando", "inizio"], ["2026-10-09", io, "inizio", "rotazione"], ["2026-10-09", io, "turni", "2-5"],  // poi la persona scrive
      ["2026-10-10", io, "comando", "inizio"], ["2026-10-10", io, "inizio", "persona"],
      ["2026-10-11", io, "comando", "inizio"],  // una versione di prima, senza l'evento inizio
      ["2026-10-12", io, "turni", "1"],
    ]);
    const uso = (await a.uso("2026-10-06", AL))[0];
    assert.equal(uso.giorniAttivi, 4, "QU3 i giorni attivi contano un giorno senza persona, o ne perdono uno");
    assert.deepEqual(uso.perGiorno.map((g) => [g.giorno.slice(8), g.persona]),
      [["07", false], ["08", false], ["09", true], ["10", true], ["11", true], ["12", true]], "QU3 il giorno non dice se c'era la persona");
    assert.deepEqual(uso.comandi, [{ valore: "inizio", n: 2 }], "QU3 la rotazione conta come /inizio della persona");
    const r = await a.riepilogo("2026-10-06", AL);
    assert.deepEqual(r.comandi, [{ valore: "inizio", n: 2 }], "QU3 il riepilogo conta la rotazione come /inizio della persona");
    const solo = await con([["2026-10-08", io, "comando", "inizio"], ["2026-10-08", io, "inizio", "rotazione"], ["2026-10-09", io, "sessione"]]);
    assert.deepEqual((await solo.riepilogo("2026-10-06", AL)).comandi, [], "QU3 un comando a zero resta nell'elenco");
    const g = await a.giorno("2026-10-08");
    assert.deepEqual([g.uso.length, g.media.installazioni], [0, 0], "QU3 il recap del giorno conta la rotazione come uso");
  },
  // `attiva` fa un giorno della persona anche senza turni, cioè con la sessione ancora aperta, e non conta due volte con
  // gli altri segni. `macchina` non dice niente su chi c'era (#7503).
  async QU6() {
    const io = "aaaaaaaa-1";
    const a = await con([
      ["2026-10-08", io, "sessione"], ["2026-10-08", io, "attiva", "terminale"],
      ["2026-10-09", io, "attiva", "volta"],  // la stessa sessione, il giorno dopo
      ["2026-10-10", io, "sessione"], ["2026-10-10", io, "macchina", "so:mac-27"], ["2026-10-10", io, "macchina", "chip:arm64"],
      ["2026-10-11", io, "comando", "inizio"], ["2026-10-11", io, "inizio", "rotazione"], ["2026-10-11", io, "turni", "1"],  // solo la rotazione
      ["2026-10-12", io, "attiva", "altro"], ["2026-10-12", io, "comando", "fine"], ["2026-10-12", io, "turni", "2-5"],
    ]);
    const uso = (await a.uso("2026-10-06", AL))[0];
    assert.deepEqual(uso.perGiorno.map((g) => [g.giorno.slice(8), g.persona]),
      [["08", true], ["09", true], ["10", false], ["11", false], ["12", true]], "QU6 attiva non fa un giorno della persona, o lo fa macchina");
    assert.equal(uso.giorniAttivi, 3, "QU6 un giorno con attiva e turni conta due volte, o non conta");
  },
  // Le settimane, il posto da cui si scrive e la macchina, per la pagina privata (22/12/2026, #7503).
  async QU7() {
    const a = await con([
      ["2026-04-19", "aaaaaaaa-1", "comando", "fine"], ["2026-04-20", "aaaaaaaa-1", "comando", "fine"],
      ["2026-09-28", "aaaaaaaa-1", "attiva", "terminale"], ["2026-10-04", "aaaaaaaa-1", "attiva", "volta"],
      ["2026-10-05", "aaaaaaaa-1", "sessione", ""], ["2026-10-09", "aaaaaaaa-1", "attiva", "volta"],
      ["2026-10-12", "aaaaaaaa-1", "attiva", "volta"], ["2026-10-12", "aaaaaaaa-1", "attiva", "terminale"],
      ["2026-10-08", "aaaaaaaa-1", "macchina", "so:mac-26"], ["2026-10-08", "aaaaaaaa-1", "macchina", "chip:arm64"],
      ["2026-10-12", "aaaaaaaa-1", "macchina", "so:mac-27"], ["2026-10-12", "bbbbbbbb-2", "sessione", ""],
    ]);
    const token = "t".repeat(40);
    const json = await (await gestisci(new Request("https://arturo.example/v1/uso?dal=2026-10-06&al=2026-10-12", { headers: { authorization: "Bearer " + token } }),
      { archivio: a, posta: async () => {}, adesso: new Date("2026-10-13T10:00:00Z"), token })).json();
    const di = Object.fromEntries(json.installazioni.map((x) => [x.installazione, x]));
    const io = di["aaaaaaaa-1"], altra = di["bbbbbbbb-2"];
    // 26 settimane dal lunedì 20/4: il 19/4 resta fuori. Il 5/10 ha solo una sessione, e non è un giorno della persona.
    assert.deepEqual(io.settimane, [{ settimana: "2026-04-20", giorni: 1 }, { settimana: "2026-09-28", giorni: 2 },
      { settimana: "2026-10-05", giorni: 1 }, { settimana: "2026-10-12", giorni: 1 }], "QU7 i giorni per settimana");
    assert.deepEqual([io.giorniAttivi, io.perGiorno.map((g) => g.giorno)], [2, ["2026-10-08", "2026-10-09", "2026-10-12"]],
      "QU7 le settimane allargano la finestra dei giorni");
    assert.deepEqual(io.dove, [{ valore: "volta", n: 2 }, { valore: "terminale", n: 1 }], "QU7 da dove scrive, nella finestra");
    assert.deepEqual(io.macchina, { so: "mac-27", chip: "arm64" }, "QU7 l'ultima macchina per chiave");
    assert.deepEqual([altra.settimane, altra.dove, altra.macchina], [[], [], {}], "QU7 chi non manda i dati nuovi");
    assert.equal("settimane" in (await a.uso("2026-10-06", AL))[0], false, "QU7 il recap calcola le settimane che non mostra");
  },
  // Una riga con un giorno che non esiste, salvata prima del 23/12/2026, non fa cadere /v1/uso né entra nei suoi conti: la
  // stessa installazione tiene i giorni veri, e chi ha solo giorni falsi non esce. Il cron e il riepilogo passano.
  async QU8() {
    const base = d1();
    const a = archivio(base);
    const riga = (giorno, installazione, evento, valore = "") => a.scriviEventi([{ giorno, installazione, versione: "v0.2.47", sistema: "Darwin", evento, valore }],
      "2026-12-20T10:00:00Z");
    for (const [evento, valore] of [["comando", "fine"], ["sessione", "plugin"], ["setup", "fase:2"], ["attiva", "volta"], ["config", "rotta-hook"],
      ["banchi", "test_x.py"], ["deriva", "insieme:0"]]) {
      for (const giorno of ["2026-12-00", "2026-11-31"]) await riga(giorno, "solofalsi-1", evento, valore);
    }
    await riga("2026-12-00", "aaaaaaaa-1", "comando", "fine");
    await riga("2026-12-18", "aaaaaaaa-1", "comando", "fine");
    const token = "t".repeat(40);
    const adesso = new Date("2026-12-21T06:00:00Z");  // un lunedì
    const chiedi = (via) => gestisci(new Request(`https://arturo.example${via}`, { headers: { authorization: "Bearer " + token } }),
      { archivio: archivio(base), posta: async () => {}, adesso, token });
    const r = await (await chiedi("/v1/uso")).json();
    assert.deepEqual(r.installazioni.map((x) => [x.installazione, x.prima, x.giorniAttivi, x.settimane]),
      [["aaaaaaaa-1", "2026-12-18", 1, [{ settimana: "2026-12-14", giorni: 1 }]]], "QU8 un giorno che non esiste entra in /v1/uso");
    assert.equal(r.tagliate, 0, "QU8 le righe con un giorno falso risultano tagliate dal tetto");
    assert.equal((await chiedi("/v1/uso?al=2026-12-00&dal=2026-11-31")).status, 200, "QU8 un giorno falso nell'indirizzo fa cadere /v1/uso");
    assert.equal((await chiedi("/v1/riepilogo")).status, 200, "QU8 il riepilogo cade");
    await programmato({ archivio: archivio(base), posta: async () => {}, adesso });
  },
  // Il tetto di 200 righe di uso(): prima le installazioni viste in più giorni, e la rotta dice quante ne taglia.
  async QU4() {
    const a = await con([["2026-10-01", "vera-0001", "sessione"], ["2026-10-02", "vera-0001", "comando", "fine"]]);
    for (let i = 0; i < 205; i++) {
      await a.scriviEventi([{ giorno: "2026-10-12", installazione: `finta${String(i).padStart(4, "0")}`, versione: "v1", sistema: "Darwin",
        evento: "sessione", valore: "" }], "2026-10-12T10:00:00Z");
    }
    const uso = await a.uso("2026-10-01", AL);
    assert.deepEqual([uso.length, uso[0].installazione], [200, "vera-0001"], "QU4 duecento id di un giorno solo tolgono l'installazione vera");
    const token = "t".repeat(40);
    const json = await (await gestisci(new Request("https://arturo.example/v1/uso?dal=2026-10-01&al=2026-10-13", { headers: { authorization: "Bearer " + token } }),
      { archivio: a, posta: async () => {}, adesso: new Date("2026-10-13T10:00:00Z"), token })).json();
    assert.deepEqual([json.installazioni.length, json.tagliate], [200, 6], "QU4 la rotta non dice quante installazioni taglia");
  },
  // /v1/uso dice quali installazioni sono di chi mantiene Arturo (#7503). Senza elenco il campo manca: non è un no.
  async QU5() {
    const token = "t".repeat(40);
    const leggi = async (opzioni) => {
      const a = archivio(d1(), opzioni);
      for (const installazione of ["aaaaaaaa-1", "bbbbbbbb-2"]) {
        await a.scriviEventi([{ giorno: "2026-10-12", installazione, versione: "v1", sistema: "Darwin", evento: "sessione", valore: "" }],
          "2026-10-12T10:00:00Z");
      }
      const json = await (await gestisci(new Request("https://arturo.example/v1/uso?dal=2026-10-01&al=2026-10-13", { headers: { authorization: "Bearer " + token } }),
        { archivio: a, posta: async () => {}, adesso: new Date("2026-10-13T10:00:00Z"), token })).json();
      return json.installazioni.map((x) => [x.installazione, x.interna]).sort();
    };
    assert.deepEqual(await leggi({ interne: "aaaaaaaa" }), [["aaaaaaaa-1", true], ["bbbbbbbb-2", false]], "QU5 le interne non sono segnate");
    assert.deepEqual(await leggi({}), [["aaaaaaaa-1", undefined], ["bbbbbbbb-2", undefined]], "QU5 senza elenco il campo non manca");
  },
  // Le installazioni di chi mantiene Arturo fuori da ritenzione e primo /fine, e separate nella testata. Chi è stato
  // visto un giorno solo resta nella ritenzione: è proprio chi non è tornato.
  async QI2() {
    const a = archivio(d1(), { interne: "aaaaaaaa" });
    const riga = (giorno, installazione, evento, valore = "") => a.scriviEventi([{ giorno, installazione, versione: "v1", sistema: "Darwin", evento, valore }],
      `${giorno}T10:00:00Z`);
    await riga("2026-09-20", "aaaaaaaa-1", "comando", "fine");  // interna, tornata
    await riga("2026-09-28", "aaaaaaaa-1", "comando", "fine");
    await riga("2026-09-20", "bbbbbbbb-1", "comando", "fine");  // tornata al giorno 8
    await riga("2026-09-28", "bbbbbbbb-1", "comando", "fine");
    await riga("2026-09-20", "cccccccc-1", "comando", "inizio");  // un giorno solo
    await riga("2026-09-20", "dddddddd-1", "comando", "inizio");  // tornano solo le sessioni, senza persona
    await riga("2026-09-28", "dddddddd-1", "sessione");
    await riga("2026-10-12", "aaaaaaaa-1", "sessione");
    await riga("2026-10-12", "bbbbbbbb-1", "sessione");
    await riga("2026-10-12", "bbbbbbbb-1", "sessione");
    const m = await a.miglioramento(AL);
    assert.deepEqual(m.ritenzione.soglie[0], { giorni: 7, idonee: 3, vive: 1 }, "QI2 la ritenzione conta le interne, o un giorno senza persona");
    assert.deepEqual(m.memoria.primoFine, { nate: 3, conFine: 1, mediana: 0 }, "QI2 il primo /fine conta le interne");
    const r = await a.riepilogo("2026-10-06", AL, { settimana: true });
    assert.deepEqual([r.installazioni, r.sessioni, r.interne], [2, 3, { installazioni: 1, sessioni: 1 }], "QI2 la testata non separa le interne");
    assert.match(testoRiepilogo(r, "t"), /Installazioni attive: 1, più 1 di chi mantiene Arturo\nSessioni: 2, più 1 di chi mantiene Arturo\n/,
      "QI2 il testo somma le interne");
    const html = recapSettimana(r, { lunedi: "2026-10-07", domenica: AL }).html;
    assert.match(html, /La settimana di Arturo: 1 installazione attiva, 2 sessioni/, "QI2 il titolo dell'email somma le interne");
  },
  // Le versioni 0.2.32 e 0.2.33 mandano il richiamo sempre a zero (cercavano un'intestazione che l'hook non stampa più):
  // quei numeri non entrano nella misura della memoria.
  async QR1() {
    const a = await con([["2026-10-10", "aaaaaaaa", "richiamo", "0/0", "v0.2.32"], ["2026-10-11", "aaaaaaaa", "richiamo", "0/0", "v0.2.33"],
      ["2026-10-12", "aaaaaaaa", "richiamo", "2-5/1", "v0.2.34"], ["2026-10-09", "aaaaaaaa", "richiamo", "1/0", "v0.2.31"]]);
    assert.deepEqual((await a.miglioramento(AL)).memoria.richiamo, [{ valore: "1/0", n: 1 }, { valore: "2-5/1", n: 1 }],
      "QR1 il richiamo conta le versioni che lo mandano rotto");
  },
  // Un evento di settembre spedito oggi da una versione uscita oggi non fa nascere quella versione a settembre: il giorno
  // di un rilascio è quello in cui il server lo ha visto, altrimenti chi è fermo da un giorno risulta fermo da un mese.
  async QV2() {
    const a = await con([["2026-10-10", "aaaaaaaa", "sessione", "", "v0.1.16"], ["2026-10-12", "aaaaaaaa", "sessione", "", "v0.1.16"],
      ["2026-10-11", "bbbbbbbb", "sessione", "", "v0.1.16"]]);
    await a.scriviEventi([{ giorno: "2026-09-01", installazione: "bbbbbbbb", versione: "v0.1.17", sistema: "Darwin", evento: "sessione", valore: "" }],
      "2026-10-12T10:00:00Z");
    assert.deepEqual(await a.indietro("2026-10-13"), [], "QV2 un evento vecchio retrodata il rilascio che lo spedisce");
  },
};

// `node test-sql.mjs Q15 Q19` fa girare i soli casi nominati (24/10/2026: serve al veleno di un caso alla volta).
// Due casi con lo stesso nome (revisione del 13/12/2026, T05): in un oggetto vince il secondo, e il primo non gira mai
// senza che nessuno lo veda. V70 è rimasto muto dal 5/12.
const nomi = [...readFileSync(new URL(import.meta.url), "utf8").matchAll(/^ {2}async ([A-Z]+[0-9]+)\(/gm)].map((m) => m[1]);
const doppi = nomi.filter((nome, i) => nomi.indexOf(nome) !== i);
if (doppi.length) throw new Error(`due casi con lo stesso nome: ${doppi.join(" ")}`);
const scelti = process.argv.slice(2);
const ignoti = scelti.filter((nome) => !(nome in casi));
if (ignoti.length) throw new Error(`nessun caso con questi nomi: ${ignoti.join(" ")}`);
const daFare = Object.entries(casi).filter(([nome]) => !scelti.length || scelti.includes(nome));
for (const [, caso] of daFare) await caso();
console.log(`PASS ${daFare.map(([nome]) => nome).join(",")} controlli=${daFare.length}`);
