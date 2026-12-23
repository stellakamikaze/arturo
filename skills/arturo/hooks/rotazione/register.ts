// rotazione: a ogni milestone il modello chiama il tool `ruota`; a fine turno il mod lancia /clear
// e nella sessione nuova `/inizio <progetto> -- --rotazione <compito>` (3/11/2026).
// Provato su Claude Code 2.1.317: $.command.run esegue /clear e i comandi slash;
// $.prompt.submit con un testo che comincia con "/" non esegue il comando.
// Il nome del tool viene da $.plugin.name: nel mod arturo è mcp__arturo__ruota.
import type { EngineInterface, Register } from 'claude-code'

import {
  ATTESA_CLEAR_MS,
  ATTESA_INIZIO_MS,
  ATTESA_RIPRESA_MS,
  CASELLA_RIAVVIO_MS,
  type Attesa,
  argomentiInizio,
  CONTROLLO_BOZZA_MS,
  contaGiro,
  decidi,
  leggiGiri,
  messaggioDellaPersona,
  modCambiati,
  nomeDaTrascrizione,
  nomeDopoRotazione,
  pluginAggiornati,
  testoModCambiati,
  type FileMod,
  tettoGiri,
  domandaAperta,
  idJob,
  idSessione,
  leggiRipresa,
  RIAVVIO_SCADENZA_MS,
  type Riavvio,
  scriviRipresa,
  testoDomande,
  vediBozza,
  leggiArgomenti,
  nomeTool,
  RIPROVA_CLEAR_MS,
  type Rotazione,
  SCADENZA_CLEAR_MS,
  spenta,
  staScrivendo,
} from './rotazione'
import { type Avanti, type Evento, casa, configInUso, parteSpenta, radiceCodice, stato } from '../parti'

const CHIAVE_ULTIMA = 'ultima-rotazione'
// i giri fatti dall'ultimo messaggio della persona (#6334)
const CHIAVE_GIRI = 'giri-rotazione'

let armata: Rotazione | undefined
// la domanda fatta con AskUserQuestion dopo ruota, nello stesso turno (segnalazione n. 65)
let chiestaDopo: string | undefined
let inCorso: Rotazione | undefined
// rotazione decisa con testo nella casella: aspetta che la bozza si fermi o si svuoti
let inAttesa: { rot: Rotazione; attesa: Attesa } | undefined
// la bozza vecchia da rimettere nella casella dopo /inizio
let bozzaDaRimettere = ''
let interattiva = true
let nomeRegistrato: string | undefined
// Quando il modulo ha visto la prima sessione: per un mod cambiato dopo, il processo l'ha perso (#7409).
// Un reload del modulo arturo la sposta avanti: un cambio di un altro mod prima di quel reload sfugge.
let avvioProcesso: number | undefined
// Il nome della sessione prima del /clear, letto dalla trascrizione vecchia (#7409)
let nomePrima: string | undefined

export async function avvio($: EngineInterface, e: Evento<'session.start'>, next: Avanti<'session.start'>) {
  if (await parteSpenta($, 'rotazione')) return next(e)
  const r = await next(e)
  interattiva = e.isInteractive
  avvioProcesso ??= await $.clock.now().catch(() => undefined)
  // Il nome completo lo dà il motore (mcp__<plugin>__ruota): vale per Arturo e per una copia rinominata.
  const { tool } = await $.tool.register({
    name: 'ruota',
    description:
      'Rotazione della sessione a fine milestone (uno step del piano o un compito chiuso). Chiamalo DOPO ' +
      '/fine --rotazione andato a buon fine, come ultima azione del turno. A fine turno /clear, poi ' +
      '/inizio <progetto> -- --rotazione <compito>: il lavoro riparte da solo con il contesto pulito. ' +
      "Il /fine --rotazione parte solo dopo l'avviso CONTEXT WARNING, che dice la soglia, o dalle 18: " +
      'prima, a compito chiuso fai commit e todo e continua nello stesso contesto. ' +
      "All'avviso, se c'è uno step tuo, ruota, anche se la persona ha scritto nel turno: una domanda che non " +
      "lo ferma va nell'handoff e in fondo a compito. Se resta solo una domanda alla persona (una decisione, un " +
      'invio, un pagamento, un accesso) non chiamarlo: salva con /fine --rotazione, chiudi con la domanda ' +
      "nell'ultima riga, e ruota dopo la risposta. Una domanda scritta lo stesso dopo ruota non si perde: " +
      'il mod la porta nella sessione nuova con --in-attesa. Non chiamarlo se non ci sono step. ' +
      'In traccia scrivi cosa ha lasciato lo step appena chiuso (commit, task chiuso, file): vuota se non ' +
      'ha trovato niente di nuovo. Dopo due giri di fila senza una traccia nuova, o oltre il tetto di giri ' +
      'senza un messaggio della persona, il tool non ruota.',
    inputSchema: {
      type: 'object',
      properties: {
        progetto: { type: 'string', description: 'slug del progetto per /inizio' },
        compito: {
          type: 'string',
          description:
            'il prossimo step in una frase, poi "fatto quando" e la prova che la sessione nuova può rifare da sola, es. ' +
            '"rileggere il capitolo tre, fatto quando ogni nota dell\'editor ha una risposta nel testo"',
        },
        traccia: {
          type: 'string',
          description: 'cosa ha lasciato lo step appena chiuso, es. "commit abc1234, #6334 chiuso"; vuota se niente di nuovo',
        },
      },
      required: ['progetto', 'compito', 'traccia'],
    },
    isDeferred: false,
  })
  nomeRegistrato = tool
  if (interattiva) await riprendi($)
  return r
}

export async function fineTurno($: EngineInterface, e: Evento<'turn.complete'>, next: Avanti<'turn.complete'>) {
  if (await parteSpenta($, 'rotazione')) return next(e)
  // Una parte dopo nella catena che fallisce (per esempio $.session.usage in cache-fredda) non deve
  // lasciare la rotazione armata per il turno dopo, magari un'ora più tardi (review 7/11, finding 69).
  let r: Awaited<ReturnType<typeof next>>
  try {
    r = await next(e)
  } catch (err) {
    if (armata && e.agentId === undefined) {
      armata = undefined
      stato($, 'rotazione', undefined)
      $.ui.toast(`rotazione: errore a fine turno, nessuna rotazione (${String(err)})`)
    }
    throw err
  }
  if (!armata) return r
  const chiesta = chiestaDopo
  chiestaDopo = undefined
  try {
    const [box, ora, ultima, minS] = await Promise.all([
      $.prompt.read(),
      $.clock.now(),
      $.store.get(CHIAVE_ULTIMA),
      $.env.get('ROTAZIONE_MIN_S').catch(() => undefined),
    ])
    const esito = decidi({
      armata,
      reason: e.reason,
      agentId: e.agentId,
      bozza: box.text,
      ora,
      ultima: typeof ultima === 'number' ? ultima : undefined,
      intervalloMs: minS !== undefined && /^\d+$/.test(minS) ? Number(minS) * 1000 : undefined,
    })
    await registra(
      $,
      `${e.reason} agent=${e.agentId ?? '-'} bozza=${box.text.length} caratteri ` +
        `ultima=${typeof ultima === 'number' ? Math.round((ora - ultima) / 1000) + 's fa' : '-'} → ${esito.azione}` +
        (esito.azione === 'disarma' ? ` (${esito.motivo})` : ''),
    )
    // Una domanda alla persona dopo ruota non si perde: viaggia con /inizio, che si ferma lì. Si legge prima
    // dei due percorsi: fino al 14/12/2026 quello col testo nella casella la lasciava indietro (#7538).
    const domanda = domandaAperta(e.answer ?? '', chiesta)
    const rot = domanda ? { ...armata, domanda } : armata
    if (esito.azione === 'disarma') {
      armata = undefined
      stato($, 'rotazione', `rotazione: ${esito.motivo}`)
      $.ui.toast(`rotazione: ${esito.motivo}`)
    } else if (esito.azione === 'attendi') {
      inAttesa = { rot, attesa: { bozza: box.text, fermaDa: ora, iniziata: ora } }
      armata = undefined
      stato($, 'rotazione', 'rotazione in attesa: c\'è testo nella casella')
      $.clock.after(CONTROLLO_BOZZA_MS, () => controllaBozza($))
    } else if (esito.azione === 'clear') {
      armata = undefined
      if (domanda) {
        await registra($, `domanda aperta dopo ruota → /inizio si ferma: ${JSON.stringify(domanda.slice(0, 80))}`)
        stato($, 'rotazione', 'rotazione: riparto e ti rifaccio la domanda')
      }
      await avviaClear($, rot, ora)
    }
  } catch (err) {
    armata = undefined
    $.ui.toast(`rotazione: errore a fine turno, nessuna rotazione (${String(err)})`)
  }
  return r
}

async function avviaClear($: EngineInterface, rot: Rotazione, ora: number, attesaMs = ATTESA_CLEAR_MS): Promise<void> {
  inCorso = rot
  nomePrima = await leggiNome($)
  await $.store.set(CHIAVE_ULTIMA, ora)
  $.clock.after(attesaMs, () => primoClear($, rot))
  if (rot.riavvio) return // il riavvio ha la sua scadenza, in lanciaRiavvio
  // Il 3/11 un /clear deciso non è partito (1 su 8): se dopo 5 s la sessione non si è chiusa,
  // un secondo tentativo, registrato.
  const attesa = inCorso
  $.clock.after(attesaMs + RIPROVA_CLEAR_MS, async () => {
    if (inCorso !== attesa || !attesa) return
    // La persona può aver cominciato a scrivere dopo la fine del turno: il secondo /clear
    // cancellerebbe la conversazione sotto le sue mani (finding 65).
    const box = await $.prompt.read().catch(() => ({ text: '' }))
    if (inCorso !== attesa) return
    if (staScrivendo(box.text, bozzaDaRimettere)) {
      annullaClear($, 'stai scrivendo: secondo /clear annullato, nessuna rotazione')
      await registra($, 'clear: nessuna chiusura dopo 5 s, bozza nella casella → annullato')
      return
    }
    await registra($, 'clear: nessuna chiusura dopo 5 s, secondo tentativo')
    await lanciaClear($)
    // Se anche il secondo non chiude, la rotazione si chiude qui: un /clear scritto a mano ore dopo
    // non deve ripartire da solo sul compito vecchio (finding 64).
    $.clock.after(SCADENZA_CLEAR_MS, async () => {
      if (inCorso !== attesa) return
      annullaClear($, '/clear non ha chiuso la sessione: nessuna rotazione. Scrivi /clear e /inizio a mano')
      await registra($, 'clear: nessuna chiusura dopo il secondo tentativo → annullato')
    })
  })
}

// Fra la fine del turno e il primo /clear passano 800 ms: chi comincia a scrivere lì non deve trovarsi la
// conversazione cancellata. La rotazione torna ad aspettare la casella (#7542).
async function primoClear($: EngineInterface, rot: Rotazione): Promise<void> {
  if (inCorso !== rot) return
  const box = await $.prompt.read().catch(() => ({ text: '' }))
  if (inCorso !== rot) return
  if (!staScrivendo(box.text, bozzaDaRimettere)) return rot.riavvio ? lanciaRiavvio($, rot, rot.riavvio) : lanciaClear($)
  const ora = await $.clock.now()
  if (inCorso !== rot) return
  inCorso = undefined
  bozzaDaRimettere = ''
  inAttesa = { rot, attesa: { bozza: box.text, fermaDa: ora, iniziata: ora } }
  stato($, 'rotazione', 'rotazione in attesa: c\'è testo nella casella')
  $.clock.after(CONTROLLO_BOZZA_MS, () => controllaBozza($))
  await registra($, `clear: ${box.text.length} caratteri nella casella prima del lancio → attesa`)
}

function annullaClear($: EngineInterface, motivo: string): void {
  // Col file vuoto lo script staccato non riavvia più (#7650).
  if (inCorso?.riavvio) void scriviCompito($, inCorso.riavvio.id, '')
  inCorso = undefined
  bozzaDaRimettere = ''
  stato($, 'rotazione', undefined)
  $.ui.toast(`rotazione: ${motivo}`)
}

async function controllaBozza($: EngineInterface): Promise<void> {
  const corrente = inAttesa
  if (!corrente) return
  try {
    const [box, ora] = await Promise.all([$.prompt.read(), $.clock.now()])
    if (inAttesa !== corrente) return
    const v = vediBozza(corrente.attesa, box.text, ora)
    if (v.azione === 'aspetta') {
      inAttesa = { rot: corrente.rot, attesa: v.attesa }
      $.clock.after(CONTROLLO_BOZZA_MS, () => controllaBozza($))
      return
    }
    inAttesa = undefined
    if (v.azione === 'disarma') {
      await registra($, `attesa bozza → disarma (${v.motivo})`)
      stato($, 'rotazione', `rotazione: ${v.motivo}`)
      $.ui.toast(`rotazione: ${v.motivo}`)
      return
    }
    await registra($, `attesa bozza → clear, bozza di ${v.bozza.length} caratteri da rimettere`)
    bozzaDaRimettere = v.bozza
    await avviaClear($, corrente.rot, ora)
  } catch (err) {
    inAttesa = undefined
    $.ui.toast(`rotazione: errore nell'attesa della bozza, nessuna rotazione (${String(err)})`)
  }
}

export const register: Register = on => {

  // Un messaggio mandato durante l'attesa vince: la persona è tornata, la rotazione si annulla.
  on('prompt.submit', async ($, e, next) => {
    // Un messaggio della persona azzera il conto dei giri: il tetto vale per i giri fatti da soli (#6334).
    if (messaggioDellaPersona((e as { text?: unknown }).text)) await $.store.set(CHIAVE_GIRI, null).catch(() => undefined)
    if (inAttesa) {
      inAttesa = undefined
      await registra($, 'attesa bozza → disarma (messaggio mandato)')
      stato($, 'rotazione', undefined)
    } else if (inCorso && !/^\s*\/clear\b/.test(String((e as { text?: unknown }).text ?? ''))) {
      // Mandato fra la fine del turno e il /clear: il /clear cancellerebbe il turno appena partito (#7542).
      annullaClear($, 'messaggio mandato: nessuna rotazione')
      await registra($, 'clear → annullato (messaggio mandato)')
    }
    return next(e)
  })

  on('tool.call', async ($, e, next) => {
    if (await parteSpenta($, 'rotazione')) return next(e)
    if (armata && e.agentId === undefined && e.tool === 'AskUserQuestion') {
      const t = testoDomande(e)
      if (t) chiestaDopo = t
      return next(e)
    }
    if (e.tool !== (nomeRegistrato ?? nomeTool($.plugin.name))) return next(e)
    // Un subagente vede il tool ma non chiude la sessione: armata è del modulo, e al turno dopo della
    // sessione principale partirebbe /clear a metà del suo lavoro (review 7/11, finding 61).
    if (e.agentId !== undefined)
      return { result: 'Rotazione non disponibile in un subagente: la decide la sessione principale. Riporta il risultato e chiudi.' }
    if (!interattiva) return { result: 'Rotazione non disponibile qui: sessione senza prompt (headless o SDK).' }
    const interruttore = await $.env.get('ARTURO_ROTAZIONE').catch(() => undefined)
    if (spenta(interruttore))
      return { result: 'Rotazione spenta (ARTURO_ROTAZIONE). Chiudi come sempre: proponi /fine, poi /clear e /inizio.' }
    const r = leggiArgomenti(e)
    if (typeof r === 'string') return { deny: `rotazione: ${r}` }
    const cambiati = await cercaModCambiati($)
    // In background la sessione si riavvia da sola, e il processo nuovo carica la versione nuova (#7650).
    const riavvio = await cercaRiavvio($, cambiati.length > 0)
    if (cambiati.length > 0 && !riavvio) {
      await registra($, `ruota: mod cambiati dopo l'avvio del processo (${cambiati.join(', ')}) → ferma`)
      stato($, 'rotazione', `rotazione ferma: riapri Claude Code (${cambiati.join(', ')} cambiato)`)
      $.ui.toast(`rotazione: ${cambiati.join(', ')} è cambiato a sessione aperta, riapri Claude Code`)
      return { result: testoModCambiati(cambiati, r.progetto) }
    }
    const [prima, tetto] = await Promise.all([
      $.store.get(CHIAVE_GIRI).catch(() => undefined),
      $.env.get('ARTURO_ROTAZIONE_GIRI').catch(() => undefined),
    ])
    const conto = contaGiro(leggiGiri(prima), r.traccia ?? '', tettoGiri(tetto))
    await $.store.set(CHIAVE_GIRI, conto.giri).catch(() => undefined)
    await registra(
      $,
      `ruota: giro ${conto.giri.n}, vuoti di fila ${conto.giri.vuoti} → ${conto.azione}` +
        (conto.azione === 'ferma' ? ` (${conto.motivo})` : ''),
    )
    if (conto.azione === 'ferma') {
      stato($, 'rotazione', `rotazione: ${conto.motivo}`)
      $.ui.toast(`rotazione: ${conto.motivo}`)
      return {
        result:
          `Rotazione fermata: ${conto.motivo}. Non ruotare e non richiamare ruota: chiudi il turno con il ` +
          'riepilogo per la persona, cosa è fatto e il prossimo passo. Il conto riparte al suo prossimo messaggio.',
      }
    }
    armata = riavvio ? { ...r, riavvio } : r
    stato($, 'rotazione', `rotazione pronta: a fine turno riparto da "${r.compito}"`)
    if (riavvio)
      return {
        result:
          `Rotazione armata: Arturo è aggiornato, quindi a fine turno la sessione si riavvia da sola, poi /inizio ${argomentiInizio(r)}. ` +
          'Chiudi il turno ora, senza chiedere alla persona di riaprire Claude Code.',
      }
    return { result: `Rotazione armata: a fine turno /clear, poi /inizio ${argomentiInizio(r)}. Chiudi il turno ora.` }
  })
}

// session.end non ha matcher: lo registra hooks/register.tsx, in catena con le altre parti.
export async function fineSessione($: EngineInterface, e: Evento<'session.end'>, next: Avanti<'session.end'>) {
  if (await parteSpenta($, 'rotazione')) return next(e)
  const r = await next(e)
  if (e.reason !== 'clear' || !inCorso) return r
  if (inCorso.riavvio) {
    annullaClear($, '/clear scritto a mano: riavvio annullato')
    return r
  }
  const rot = inCorso
  inCorso = undefined
  // la riga "rotazione pronta" della sessione vecchia resterebbe sotto il prompt
  stato($, 'rotazione', undefined)
  $.clock.after(ATTESA_INIZIO_MS, () => lanciaInizio($, rot))
  return r
}

// L'ultima decisione, in un file da leggere quando una rotazione non parte (ultime 40 righe).
async function registra($: EngineInterface, riga: string): Promise<void> {
  try {
    // Fino al 23/11/2026 solo HOME: su Windows Claude Code parte spesso senza, e il registro taceva (#6492, B6).
    const home = await casa($)
    const radice = await configInUso($, home)
    if (!radice) return
    const f = `${radice}/cache/rotazione-ultimo.txt`
    let prima = ''
    try {
      prima = await $.fs.read(f)
    } catch {
      prima = ''
    }
    const righe = `${prima}${new Date().toISOString()} ${riga}\n`.split('\n').filter(Boolean).slice(-40)
    await $.fs.write(f, righe.join('\n') + '\n')
  } catch {
    // il registro non deve mai fermare la rotazione
  }
}

async function scriviCompito($: EngineInterface, id: string, testo: string): Promise<void> {
  const radice = await configInUso($, await casa($))
  if (!radice) throw new Error('cartella della config non trovata')
  await $.fs.write(`${radice}/cache/rotazione-riavvio-${id}.json`, testo)
}

// Uno script di Arturo, col primo Python che parte.
async function script($: EngineInterface, argomenti: string[]): Promise<string | undefined> {
  const file = `${radiceCodice($.plugin.root)}/bin/riavvia-sessione.py`
  for (const py of ['python3', 'python']) {
    const r = await $.process.run([py, file, ...argomenti], { timeoutMs: 30_000 }).catch(() => undefined)
    if (r?.exitCode === 0) return r.stdout
  }
  return undefined
}

// Il job da riavviare, se questa è una sessione in background e c'è un motivo: un mod cambiato sotto il processo
// (`cambiato`), o un rilascio pronto che aspetta una chiusura vera. Un errore vale come no.
async function cercaRiavvio($: EngineInterface, cambiato: boolean): Promise<Riavvio | undefined> {
  try {
    const id = idJob(await $.env.get('CLAUDE_JOB_DIR').catch(() => undefined))
    if (!id) return undefined
    const sessione = idSessione((await $.session.info()).transcriptPath)
    if (!sessione) return undefined
    const esito = JSON.parse((await script($, ['controlla', id, sessione])) ?? '{}') as { puo?: unknown; pronto?: unknown }
    await registra($, `riavvio: cambiato=${cambiato} puo=${esito.puo === true} pronto=${esito.pronto === true}`)
    return esito.puo === true && (cambiato || esito.pronto === true) ? { id, sessione } : undefined
  } catch {
    return undefined
  }
}

async function lanciaRiavvio($: EngineInterface, rot: Rotazione, riavvio: Riavvio): Promise<void> {
  try {
    await scriviCompito($, riavvio.id, scriviRipresa(rot, bozzaDaRimettere, await $.clock.now()))
    if (inCorso !== rot) return scriviCompito($, riavvio.id, '')
    stato($, 'rotazione', 'rotazione: mi riavvio con la versione nuova di Arturo')
    if ((await script($, ['avvia', riavvio.id, riavvio.sessione])) === undefined) throw new Error('lo script non parte')
    await registra($, `riavvio: lanciato su ${riavvio.id}`)
    sorvegliaCasella($, rot)
    $.clock.after(RIAVVIO_SCADENZA_MS, async () => {
      if (inCorso !== rot) return
      annullaClear($, `il riavvio non è partito: chiudi e riapri Claude Code, poi /inizio ${rot.progetto}`)
      await registra($, 'riavvio: la sessione è ancora aperta dopo la scadenza → annullato')
    })
  } catch (err) {
    await registra($, `riavvio: fallito ${String(err)}`)
    if (inCorso === rot) annullaClear($, `il riavvio non è partito: chiudi e riapri Claude Code, poi /inizio ${rot.progetto}`)
  }
}

// Installare il rilascio può prendere un minuto: chi comincia a scrivere in quel tempo ferma il riavvio, che
// cancellerebbe il testo non inviato.
function sorvegliaCasella($: EngineInterface, rot: Rotazione): void {
  $.clock.after(CASELLA_RIAVVIO_MS, async () => {
    if (inCorso !== rot) return
    const box = await $.prompt.read().catch(() => ({ text: '' }))
    if (inCorso !== rot) return
    if (!staScrivendo(box.text, bozzaDaRimettere)) return sorvegliaCasella($, rot)
    annullaClear($, 'stai scrivendo: riavvio annullato')
    await registra($, 'riavvio: testo nella casella → annullato')
  })
}

// Nel processo nuovo: il compito lasciato da quello di prima, una volta sola, poi il giro di sempre (/clear, /inizio).
async function riprendi($: EngineInterface): Promise<void> {
  try {
    const id = idJob(await $.env.get('CLAUDE_JOB_DIR').catch(() => undefined))
    if (!id || inCorso || armata) return
    const radice = await configInUso($, await casa($))
    const testo = await $.fs.read(`${radice}/cache/rotazione-riavvio-${id}.json`).catch(() => '')
    if (typeof testo !== 'string' || testo.trim() === '') return
    await scriviCompito($, id, '')
    const ora = await $.clock.now()
    const ripresa = leggiRipresa(testo, ora)
    await registra($, `riavvio: processo nuovo, ${ripresa ? 'riprendo il compito' : 'compito scaduto o rotto'}`)
    if (!ripresa) return
    bozzaDaRimettere = ripresa.bozza
    await avviaClear($, ripresa.rot, ora, ATTESA_RIPRESA_MS)
  } catch (err) {
    await registra($, `riavvio: ripresa fallita ${String(err)}`)
  }
}

async function lanciaClear($: EngineInterface): Promise<void> {
  try {
    await registra($, 'clear: lanciato')
    const r = await $.command.run({ command: 'clear', args: '' })
    await registra($, `clear: risolto ${JSON.stringify(r).slice(0, 120)}`)
  } catch (err) {
    await registra($, `clear: rifiutato ${String(err)}`)
    inCorso = undefined
    stato($, 'rotazione', undefined)
    $.ui.toast(`rotazione: /clear rifiutato, nessuna rotazione (${String(err)})`)
  }
}

async function lanciaInizio($: EngineInterface, rot: Rotazione): Promise<void> {
  try {
    $.ui.toast(`Sessione rinnovata: salvato tutto, riparto da "${rot.compito}"`)
    await rinomina($, rot)
    await registra($, `inizio: lanciato ${argomentiInizio(rot)}`)
    await $.command.run({ command: 'inizio', args: argomentiInizio(rot) })
    if (bozzaDaRimettere) {
      const testo = bozzaDaRimettere
      bozzaDaRimettere = ''
      const box = await $.prompt.read()
      if (box.text.trim() === '') {
        const f = await $.prompt.fill({ text: testo })
        await registra($, `bozza rimessa nella casella: ${JSON.stringify(f).slice(0, 80)}`)
      }
    }
  } catch (err) {
    await registra($, `inizio: rifiutato ${String(err)}`)
    $.ui.toast(`rotazione: /inizio non partito (${String(err)}). Scrivi: /inizio ${rot.progetto}`)
  }
}

// I mod della config in uso (<config>/mods/<nome>, senza _archive e nomi col punto) con un file più nuovo dell'avvio
// del processo, e i plugin aggiornati dopo. Un errore di lettura non ferma la rotazione: torna vuoto.
async function cercaModCambiati($: EngineInterface): Promise<string[]> {
  try {
    const avvio = avvioProcesso
    const radice = await configInUso($, await casa($))
    if (avvio === undefined || !radice) return []
    const file: FileMod[] = []
    const cartelle = await $.fs.list(`${radice}/mods`).catch(() => [])
    for (const c of cartelle) {
      if (c.kind !== 'dir' || c.name.startsWith('.') || c.name.startsWith('_')) continue
      await raccogli($, `${radice}/mods/${c.name}`, c.name, file, 0)
    }
    const installati = await $.fs.read(`${radice}/plugins/installed_plugins.json`).then(
      x => (typeof x === 'string' ? x : null),
      () => null,
    )
    return [...new Set([...modCambiati(file, avvio), ...pluginAggiornati(installati, avvio)])].sort()
  } catch {
    return []
  }
}

const SALTA = new Set(['node_modules', '.git', '__pycache__', 'tests'])
async function raccogli($: EngineInterface, dir: string, mod: string, out: FileMod[], livello: number): Promise<void> {
  if (livello > 4 || out.length > 2000) return
  const voci = await $.fs.list(dir).catch(() => [])
  for (const v of voci) {
    if (v.kind === 'file') out.push({ mod, mtimeMs: v.mtimeMs })
    else if (v.kind === 'dir' && !SALTA.has(v.name)) await raccogli($, `${dir}/${v.name}`, mod, out, livello + 1)
  }
}

async function leggiNome($: EngineInterface): Promise<string | undefined> {
  try {
    const { transcriptPath } = await $.session.info()
    if (!transcriptPath) return undefined
    return nomeDaTrascrizione(await $.fs.read(transcriptPath))
  } catch {
    return undefined
  }
}

// Il nome della sessione segue il progetto della rotazione, prima di /inizio. Un rifiuto resta nel registro.
async function rinomina($: EngineInterface, rot: Rotazione): Promise<void> {
  const nome = nomeDopoRotazione(nomePrima, rot)
  nomePrima = undefined
  if (!nome) return
  try {
    await $.command.run({ command: 'rename', args: nome })
    await registra($, `rename: ${nome}`)
  } catch (err) {
    await registra($, `rename: rifiutato ${String(err)}`)
  }
}
