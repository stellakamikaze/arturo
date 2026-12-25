import type { On } from 'claude-code'
import { describe, expect, mock, test } from 'claude-code/testing'

import {
  argomentiInizio,
  contaGiro,
  decidi,
  domandaAperta,
  GIRI_MAX,
  idJob,
  idSessione,
  leggiRipresa,
  messaggioDellaPersona,
  modCambiati,
  nomeDaTrascrizione,
  nomeDopoRotazione,
  nomeTool,
  pluginAggiornati,
  RIAVVIO_SCADENZA_MS,
  scriviRipresa,
  spenta,
  testoDomande,
  tettoGiri,
  tracciaPulita,
  vediBozza,
} from '../hooks/rotazione/rotazione'

// Il nome che il motore finto dà al tool: il mod usa quello, qualunque sia il nome del plugin.
const TOOL = 'mcp__prova__ruota'

const base = { armata: { progetto: 'arturo', compito: 'step 2' }, reason: 'answer', agentId: undefined, bozza: '', ora: 10_000_000, ultima: undefined }

describe('decidi', () => {
  test('armata, turno finito, casella vuota: clear', () => {
    expect(decidi(base)).toEqual({ azione: 'clear' })
  })
  test('niente armato: niente', () => {
    expect(decidi({ ...base, armata: undefined })).toEqual({ azione: 'niente' })
  })
  test('turno interrotto con Esc: disarma', () => {
    expect(decidi({ ...base, reason: 'aborted' }).azione).toBe('disarma')
  })
  test('errore API: disarma', () => {
    expect(decidi({ ...base, reason: 'error' }).azione).toBe('disarma')
  })
  test('testo nella casella: aspetta, non disarma', () => {
    expect(decidi({ ...base, bozza: 'aspetta' })).toEqual({ azione: 'attendi' })
  })
  test('turno di un subagent: aspetta, non disarma', () => {
    expect(decidi({ ...base, agentId: 'a1' })).toEqual({ azione: 'niente' })
  })
  test('seconda rotazione subito dopo la prima: clear, senza tempo minimo', () => {
    expect(decidi({ ...base, ultima: base.ora - 1 })).toEqual({ azione: 'clear' })
  })
  test('con ROTAZIONE_MIN_S, seconda rotazione entro il limite: disarma', () => {
    const esito = decidi({ ...base, ultima: base.ora - 59_999, intervalloMs: 60_000 })
    expect(esito).toEqual({ azione: 'disarma', motivo: 'due rotazioni in meno di 60 secondi: giro fermato' })
  })
  test('con ROTAZIONE_MIN_S, rotazione dopo il limite: clear', () => {
    expect(decidi({ ...base, ultima: base.ora - 60_000, intervalloMs: 60_000 })).toEqual({ azione: 'clear' })
  })
})

describe('vediBozza', () => {
  const a = { bozza: '2', fermaDa: 0, iniziata: 0 }
  test('bozza ferma da meno di un minuto: aspetta', () => {
    expect(vediBozza(a, '2', 30_000).azione).toBe('aspetta')
  })
  test('bozza ferma da un minuto: clear e la bozza da rimettere', () => {
    expect(vediBozza(a, '2', 60_000)).toEqual({ azione: 'clear', bozza: '2' })
  })
  test('casella svuotata: clear senza bozza', () => {
    expect(vediBozza(a, '', 15_000)).toEqual({ azione: 'clear', bozza: '' })
  })
  test('bozza che cambia: aspetta e riparte il minuto', () => {
    expect(vediBozza(a, '2 e', 45_000)).toEqual({ azione: 'aspetta', attesa: { bozza: '2 e', fermaDa: 45_000, iniziata: 0 } })
  })
  test('bozza che cambia da 10 minuti: disarma', () => {
    expect(vediBozza(a, 'altro', 600_000).azione).toBe('disarma')
  })
})

test('argomenti di /inizio: slug, separatore, marca, compito su una riga', () => {
  expect(argomentiInizio({ progetto: 'arturo', compito: 'scrivere\n  i test' })).toBe('arturo -- --rotazione scrivere i test')
})

describe('domanda aperta dopo ruota (segnalazione n. 65)', () => {
  test('ultima riga con il punto di domanda: è la domanda', () => {
    expect(domandaAperta('Fatto il passo 2.\n\nRifaccio anche la **copertina**?')).toBe('Rifaccio anche la copertina?')
  })
  test('testo senza domanda in fondo: nessuna', () => {
    expect(domandaAperta('Ti ho chiesto se va bene? Sì, va bene.\nRuoto.')).toBeUndefined()
    expect(domandaAperta('')).toBeUndefined()
  })
  test('AskUserQuestion vince sul testo', () => {
    expect(domandaAperta('Ruoto.', 'Quale account uso?')).toBe('Quale account uso?')
  })
  test('le domande di AskUserQuestion in una riga', () => {
    expect(testoDomande({ questions: [{ question: 'Uno?' }, { question: 'Due?' }] })).toBe('Uno? · Due?')
    expect(testoDomande({})).toBe('')
  })
  test('argomenti di /inizio con la domanda: --in-attesa in fondo, su una riga', () => {
    expect(argomentiInizio({ progetto: 'arturo', compito: 'step 3', domanda: 'Va bene\n così?' }))
      .toBe('arturo -- --rotazione step 3 --in-attesa Va bene così?')
  })
})

// #6334, 22/11/2026: freni fuori dal modello, un tetto di giri e lo stop dopo due giri a vuoto.
describe('conto dei giri', () => {
  test('primo giro con traccia: ruota, giro 1, nessun vuoto', () => {
    expect(contaGiro(undefined, 'commit abc', 10)).toEqual({ azione: 'ruota', giri: { n: 1, vuoti: 0, traccia: 'commit abc' } })
  })
  test('un giro vuoto: ruota ancora', () => {
    expect(contaGiro({ n: 1, vuoti: 0, traccia: 'commit abc' }, '', 10).azione).toBe('ruota')
  })
  test('due giri vuoti di fila: ferma', () => {
    const r = contaGiro({ n: 3, vuoti: 1, traccia: 'commit abc' }, '', 10)
    expect(r.azione).toBe('ferma')
    expect(r.azione === 'ferma' && r.motivo).toContain('2 giri di fila senza niente di nuovo')
  })
  test('la stessa traccia del giro prima vale come vuota', () => {
    const uno = contaGiro({ n: 1, vuoti: 0, traccia: 'commit abc' }, 'commit abc', 10)
    expect(uno).toEqual({ azione: 'ruota', giri: { n: 2, vuoti: 1, traccia: 'commit abc' } })
    expect(contaGiro(uno.giri, 'commit abc', 10).azione).toBe('ferma')
  })
  test('una traccia nuova dopo un vuoto azzera i vuoti', () => {
    expect(contaGiro({ n: 2, vuoti: 1, traccia: 'commit abc' }, 'commit def', 10).giri.vuoti).toBe(0)
  })
  test('tetto: il giro oltre il tetto ferma, quello al tetto ruota', () => {
    expect(contaGiro({ n: 9, vuoti: 0, traccia: 'a' }, 'b', 10).azione).toBe('ruota')
    const r = contaGiro({ n: 10, vuoti: 0, traccia: 'b' }, 'c', 10)
    expect(r.azione === 'ferma' && r.motivo).toContain('10 giri di fila senza un tuo messaggio')
  })
  test('traccia che non dice niente: vuota', () => {
    expect(['', ' - ', 'niente', 'Nessuna traccia.', 'nulla', 'n/a'].map(tracciaPulita)).toEqual(['', '', '', '', '', ''])
    expect(tracciaPulita('commit  abc\n#6334')).toBe('commit abc #6334')
    expect(tracciaPulita(undefined)).toBe('')
  })
  test('ARTURO_ROTAZIONE_GIRI: un intero da 1 in su, altrimenti il tetto di default', () => {
    expect([undefined, '', '0', 'tanti', '-3', '4'].map(tettoGiri)).toEqual([GIRI_MAX, GIRI_MAX, GIRI_MAX, GIRI_MAX, GIRI_MAX, 4])
  })
  test('il /inizio della rotazione non è un messaggio della persona', () => {
    expect(messaggioDellaPersona('/inizio arturo -- --rotazione step 2')).toBe(false)
    expect(messaggioDellaPersona('/arturo:inizio arturo -- --rotazione step 2')).toBe(false)
    expect(messaggioDellaPersona('/inizio arturo -- step 2')).toBe(true)
    expect(messaggioDellaPersona('vai avanti')).toBe(true)
    expect(messaggioDellaPersona('')).toBe(false)
  })
})

test('nome del tool dal plugin: rotazione in Arturo, una copia rinominata ha il suo', () => {
  expect(nomeTool('rotazione')).toBe('mcp__rotazione__ruota')
  expect(nomeTool('mia-rotazione')).toBe('mcp__mia-rotazione__ruota')
})

test('interruttore: 0, no, off spengono; vuoto o assente no', () => {
  expect(['0', 'no', 'OFF', 'spenta', 'false'].map(spenta)).toEqual([true, true, true, true, true])
  expect([undefined, '', '1', 'si'].map(spenta)).toEqual([false, false, false, false])
})

type Dati = {
  comandi: { command: string; args: string }[]
  store: Record<string, unknown>
  stato: (string | undefined)[]
  toast: string[]
  riempita?: string
  descrizione?: string
}

function motore(on: On, opz: { bozza?: string | (() => string); env?: Record<string, string>; parti?: string } = {}): Dati {
  // Il mod arturo ha più parti: qui si prova solo questa (ARTURO_PARTI, hooks/parti.ts).
  on('env.get', { name: 'ARTURO_PARTI' }, () => ({ value: opz.parti ?? 'rotazione' }))
  const d: Dati = { comandi: [], store: {}, stato: [], toast: [] }
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('tool.register', (_, e) => {
    d.descrizione = String((e as { description?: unknown }).description)
    return { value: { tool: `mcp__prova__${e.name}` } }
  })
  on('tool.call', () => ({ result: 'motore' }))
  on('turn.complete', () => ({ text: '' }))
  on('session.end', (_, e) => ({ sessionId: e.sessionId }))
  on('prompt.read', () => ({ value: { text: typeof opz.bozza === 'function' ? opz.bozza() : opz.bozza ?? '', cursor: 0 } }))
  on('prompt.fill', (_, e) => {
    d.riempita = (e as { text: string }).text
    return { isFilled: true }
  })
  on('env.get', (_, e) => ({ value: (opz.env ?? {})[(e as { name: string }).name] }))
  on('store.get', (_, e) => ({ value: d.store[e.key] }))
  on('store.set', (_, e) => {
    d.store[e.key] = e.value
    return { value: undefined }
  })
  on('ui.status', (_, e) => {
    d.stato.push((e as { text?: string }).text)
    return { value: undefined }
  })
  on('ui.toast', (_, e) => {
    d.toast.push(String((e as { text?: unknown }).text))
    return { value: undefined }
  })
  on('command.run', (_, e) => {
    d.comandi.push({ command: e.command, args: e.args })
    return { text: '' }
  })
  return d
}

const fineTurno = (reason: 'answer' | 'aborted') =>
  ({ reason, answer: '', durationMs: 1, isAborted: reason === 'aborted', turnId: 't1' }) as never
const fine = { reason: 'clear', sessionId: 's1', resume: { id: 's1' } } as never

test('giro intero: ruota → fine turno → /clear → /inizio con la marca, riga per la persona', async ($, on) => {
  const d = motore(on)
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  const r = await $.tool.call({ tool: TOOL, progetto: 'arturo', compito: 'scrivere i test' } as never)
  expect(JSON.stringify(r)).toContain('Rotazione armata')
  await $.turn.complete(fineTurno('answer'))
  await clock.advance(1_000)
  expect(d.comandi).toEqual([{ command: 'clear', args: '' }])
  await $.session.end(fine)
  await clock.advance(2_000)
  expect(d.comandi[1]).toEqual({ command: 'inizio', args: 'arturo -- --rotazione scrivere i test' })
  expect(d.stato.at(-1)).toBeUndefined()
  expect(d.toast.some(t => t.includes('Sessione rinnovata'))).toBe(true)
})

test('domanda con AskUserQuestion dopo ruota: /inizio la porta con --in-attesa', async ($, on) => {
  const d = motore(on)
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  await $.tool.call({ tool: TOOL, progetto: 'arturo', compito: 'step 3' } as never)
  const r = await $.tool.call({ tool: 'AskUserQuestion', questions: [{ question: 'Pubblico su main?' }] } as never)
  expect(JSON.stringify(r)).toContain('motore')
  await $.turn.complete(fineTurno('answer'))
  await clock.advance(1_000)
  await $.session.end(fine)
  await clock.advance(2_000)
  expect(d.comandi[1]).toEqual({ command: 'inizio', args: 'arturo -- --rotazione step 3 --in-attesa Pubblico su main?' })
})

test('domanda nel testo finale dopo ruota: /inizio la porta con --in-attesa', async ($, on) => {
  const d = motore(on)
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  await $.tool.call({ tool: TOOL, progetto: 'arturo', compito: 'step 3' } as never)
  await $.turn.complete({ reason: 'answer', answer: 'Ruoto.\nRifaccio la copertina?', durationMs: 1, isAborted: false, turnId: 't1' } as never)
  await clock.advance(1_000)
  await $.session.end(fine)
  await clock.advance(2_000)
  expect(d.comandi[1]).toEqual({ command: 'inizio', args: 'arturo -- --rotazione step 3 --in-attesa Rifaccio la copertina?' })
})

test('AskUserQuestion prima di ruota non conta: la domanda ha già la risposta', async ($, on) => {
  const d = motore(on)
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  await $.tool.call({ tool: 'AskUserQuestion', questions: [{ question: 'Parto?' }] } as never)
  await $.tool.call({ tool: TOOL, progetto: 'arturo', compito: 'step 3' } as never)
  await $.turn.complete(fineTurno('answer'))
  await clock.advance(1_000)
  await $.session.end(fine)
  await clock.advance(2_000)
  expect(d.comandi[1]).toEqual({ command: 'inizio', args: 'arturo -- --rotazione step 3' })
})

test('un altro tool passa al motore', async ($, on) => {
  motore(on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  const r = await $.tool.call({ tool: 'Bash', command: 'ls' } as never)
  expect(JSON.stringify(r)).toContain('motore')
})

test('ARTURO_ROTAZIONE=0: il tool non arma, nessun /clear', async ($, on) => {
  const d = motore(on, { env: { ARTURO_ROTAZIONE: '0' } })
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  const r = await $.tool.call({ tool: TOOL, progetto: 'arturo', compito: 'x' } as never)
  expect(JSON.stringify(r)).toContain('Rotazione spenta')
  await $.turn.complete(fineTurno('answer'))
  await clock.advance(20_000)
  expect(d.comandi).toEqual([])
})

test('/clear che non chiude la sessione: un solo secondo tentativo', async ($, on) => {
  const d = motore(on)
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  await $.tool.call({ tool: TOOL, progetto: 'arturo', compito: 'x' } as never)
  await $.turn.complete(fineTurno('answer'))
  await clock.advance(20_000)
  expect(d.comandi).toEqual([{ command: 'clear', args: '' }, { command: 'clear', args: '' }])
})

test('Esc durante il turno: nessun /clear', async ($, on) => {
  const d = motore(on)
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  await $.tool.call({ tool: TOOL, progetto: 'arturo', compito: 'x' } as never)
  await $.turn.complete(fineTurno('aborted'))
  await clock.advance(20_000)
  expect(d.comandi).toEqual([])
})

test('testo nella casella: nessun /clear nei primi 20 secondi', async ($, on) => {
  const d = motore(on, { bozza: 'aspetta un attimo' })
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  await $.tool.call({ tool: TOOL, progetto: 'arturo', compito: 'x' } as never)
  await $.turn.complete(fineTurno('answer'))
  await clock.advance(20_000)
  expect(d.comandi).toEqual([])
})

test('VELENO 7/11: un "2" rimasto nella casella non annulla la rotazione, e torna nella casella', async ($, on) => {
  let casella = '2'
  const d = motore(on, { bozza: () => casella })
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  await $.tool.call({ tool: TOOL, progetto: 'arturo', compito: 'step 5' } as never)
  await $.turn.complete(fineTurno('answer'))
  await clock.advance(45_000)
  expect(d.comandi).toEqual([])
  await clock.advance(16_000)
  expect(d.comandi).toEqual([{ command: 'clear', args: '' }])
  casella = ''
  await $.session.end(fine)
  await clock.advance(2_000)
  expect(d.comandi[1]).toEqual({ command: 'inizio', args: 'arturo -- --rotazione step 5' })
  expect(d.riempita).toBe('2')
})

test('casella svuotata durante l\'attesa: clear al controllo dopo', async ($, on) => {
  let casella = 'una frase'
  const d = motore(on, { bozza: () => casella })
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  await $.tool.call({ tool: TOOL, progetto: 'arturo', compito: 'x' } as never)
  await $.turn.complete(fineTurno('answer'))
  casella = ''
  await clock.advance(17_000)
  expect(d.comandi[0]).toEqual({ command: 'clear', args: '' })
})

test('messaggio mandato durante l\'attesa: nessun /clear', async ($, on) => {
  const d = motore(on, { bozza: 'sto scrivendo' })
  on('prompt.submit', (_, e) => e as never)
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  await $.tool.call({ tool: TOOL, progetto: 'arturo', compito: 'x' } as never)
  await $.turn.complete(fineTurno('answer'))
  await $.prompt.submit({ text: 'sto scrivendo' } as never)
  await clock.advance(120_000)
  expect(d.comandi).toEqual([])
})

test('sessione headless: il tool non arma', async ($, on) => {
  const d = motore(on)
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: null, isInteractive: false })
  const r = await $.tool.call({ tool: TOOL, progetto: 'arturo', compito: 'x' } as never)
  expect(JSON.stringify(r)).toContain('non disponibile')
  await $.turn.complete(fineTurno('answer'))
  await clock.advance(20_000)
  expect(d.comandi).toEqual([])
})

test('slug non valido: rifiuto', async ($, on) => {
  motore(on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  const r = await $.tool.call({ tool: TOOL, progetto: 'a b; rm', compito: 'x' } as never)
  expect(JSON.stringify(r)).toContain('deny')
})

test('un /clear scritto a mano non lancia /inizio', async ($, on) => {
  const d = motore(on)
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  await $.session.end(fine)
  await clock.advance(5_000)
  expect(d.comandi).toEqual([])
})

// Review del 7/11/2026, lotto L6.
test('finding 61: un subagente che chiama ruota non arma, la sessione principale non fa /clear', async ($, on) => {
  const d = motore(on)
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  const r = await $.tool.call({ tool: TOOL, progetto: 'arturo', compito: 'del subagente', agentId: 'a1' } as never)
  expect(JSON.stringify(r)).toContain('non disponibile in un subagente')
  await $.turn.complete({ ...(fineTurno('answer') as object), agentId: 'a1' } as never)
  await $.turn.complete(fineTurno('answer'))
  await clock.advance(20_000)
  expect(d.comandi).toEqual([])
})

test('finding 64: due /clear che non chiudono, poi un /clear a mano ore dopo: nessun /inizio', async ($, on) => {
  const d = motore(on)
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  await $.tool.call({ tool: TOOL, progetto: 'arturo', compito: 'compito vecchio' } as never)
  await $.turn.complete(fineTurno('answer'))
  await clock.advance(20_000)
  expect(d.comandi).toEqual([{ command: 'clear', args: '' }, { command: 'clear', args: '' }])
  expect(d.stato.at(-1)).toBeUndefined()
  expect(d.toast.some(t => t.includes('non ha chiuso la sessione'))).toBe(true)
  await clock.advance(3 * 3_600_000)
  await $.session.end(fine)
  await clock.advance(5_000)
  expect(d.comandi.some(c => c.command === 'inizio')).toBe(false)
})

test('finding 65: testo nella casella dopo il primo /clear fallito: niente secondo /clear', async ($, on) => {
  let casella = ''
  const d = motore(on, { bozza: () => casella })
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  await $.tool.call({ tool: TOOL, progetto: 'arturo', compito: 'x' } as never)
  await $.turn.complete(fineTurno('answer'))
  await clock.advance(1_000)
  expect(d.comandi).toEqual([{ command: 'clear', args: '' }])
  casella = 'sto scrivendo una cosa lunga'
  await clock.advance(6_000)
  expect(d.comandi).toEqual([{ command: 'clear', args: '' }])
  expect(d.toast.some(t => t.includes('secondo /clear annullato'))).toBe(true)
  await $.session.end(fine)
  await clock.advance(5_000)
  expect(d.comandi.some(c => c.command === 'inizio')).toBe(false)
})

test('finding 69: $.session.usage che fallisce a fine turno non lascia la rotazione armata per dopo', async ($, on) => {
  const d = motore(on, { parti: 'rotazione,cache-fredda' })
  const clock = mock.clock(on)
  let rotta = true
  on('session.usage', () => {
    if (rotta) throw new Error('usage giù')
    return { value: { context: { tokens: 1 }, rateLimits: [] } } as never
  })
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  await $.tool.call({ tool: TOOL, progetto: 'arturo', compito: 'x' } as never)
  await $.turn.complete(fineTurno('answer')).catch(() => undefined)
  await clock.advance(20_000)
  // la rotazione decisa al turno 1 parte al turno 1, oppure si annulla: mai un /clear un'ora dopo
  const dopoTurno1 = d.comandi.length
  rotta = false
  await clock.advance(3_600_000)
  await $.turn.complete(fineTurno('answer')).catch(() => undefined)
  await clock.advance(20_000)
  expect(d.comandi.length).toBe(dopoTurno1)
})

// #6334: il freno vive nel mod, non nelle istruzioni al modello.
type Motore = Parameters<Extract<Parameters<typeof test>[1], (...args: never[]) => unknown>>[0]
async function giro($: Motore, clock: { advance(ms: number): Promise<unknown> }, traccia: string): Promise<string> {
  const r = await $.tool.call({ tool: TOOL, progetto: 'arturo', compito: 'step', traccia } as never)
  await $.turn.complete(fineTurno('answer'))
  await clock.advance(1_000)
  await $.session.end(fine)
  await clock.advance(2_000)
  return JSON.stringify(r)
}

test('#6334: due giri di fila senza traccia nuova, il secondo non ruota', async ($, on) => {
  const d = motore(on)
  on('prompt.submit', (_, e) => e as never)
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  expect(await giro($, clock, 'commit abc')).toContain('Rotazione armata')
  expect(await giro($, clock, 'commit abc')).toContain('Rotazione armata')
  const n = d.comandi.length
  expect(await giro($, clock, '')).toContain('Rotazione fermata')
  expect(d.comandi.length).toBe(n)
  expect(d.toast.at(-1)).toContain('2 giri di fila senza niente di nuovo')
})

test('#6334: il tetto di giri ferma il giro, un messaggio della persona lo azzera', async ($, on) => {
  const d = motore(on, { env: { ARTURO_ROTAZIONE_GIRI: '2' } })
  on('prompt.submit', (_, e) => e as never)
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  expect(await giro($, clock, 'commit 1')).toContain('Rotazione armata')
  await $.prompt.submit({ text: '/inizio arturo -- --rotazione step' } as never)
  expect(await giro($, clock, 'commit 2')).toContain('Rotazione armata')
  const n = d.comandi.length
  expect(await giro($, clock, 'commit 3')).toContain('Rotazione fermata')
  expect(d.comandi.length).toBe(n)
  expect(d.toast.at(-1)).toContain('2 giri di fila senza un tuo messaggio')
  await $.prompt.submit({ text: 'continua pure' } as never)
  expect(await giro($, clock, 'commit 4')).toContain('Rotazione armata')
})

// #7409: un mod cambiato a processo aperto sparisce, e /clear non lo ricarica.
describe('#7409 mod cambiati', () => {
  test('modCambiati: solo i mod con un file più nuovo dell avvio, senza doppi', () => {
    const file = [
      { mod: 'invio', mtimeMs: 100 },
      { mod: 'invio', mtimeMs: 300 },
      { mod: 'invio', mtimeMs: 400 },
      { mod: 'altro', mtimeMs: 150 },
    ]
    expect(modCambiati(file, 200)).toEqual(['invio'])
    expect(modCambiati(file, 500)).toEqual([])
  })
  test('pluginAggiornati: lastUpdated dopo l avvio, testo rotto o assente non conta', () => {
    const testo = JSON.stringify({
      plugins: {
        'invio@miei-mod': [{ lastUpdated: '2026-12-09T19:39:00.000Z' }],
        'arturo@arturo': [{ lastUpdated: '2026-12-09T11:49:11.929Z' }],
      },
    })
    const avvio = Date.parse('2026-12-09T14:21:00.000Z')
    expect(pluginAggiornati(testo, avvio)).toEqual(['invio'])
    expect(pluginAggiornati('{rotto', avvio)).toEqual([])
    expect(pluginAggiornati(null, avvio)).toEqual([])
  })
})

describe('#7409 nome della sessione', () => {
  const rot = { progetto: 'arturo', compito: 'Correggere sul ramo i tre difetti' }
  test('un nome di un altro lavoro prende progetto e prime parole del compito', () => {
    expect(nomeDopoRotazione('analisi-di-un-thread', rot)).toBe('arturo-correggere-sul-ramo')
  })
  test('un nome prova-, uno già del progetto o uno sconosciuto restano', () => {
    expect(nomeDopoRotazione('prova-5877', rot)).toBeUndefined()
    expect(nomeDopoRotazione('arturo-rotazione', rot)).toBeUndefined()
    expect(nomeDopoRotazione('arturo', rot)).toBeUndefined()
    expect(nomeDopoRotazione(undefined, rot)).toBeUndefined()
  })
  test('nomeDaTrascrizione: l ultima riga custom-title o agent-name', () => {
    const righe = [
      JSON.stringify({ type: 'custom-title', customTitle: 'analisi-di-un-thread' }),
      '{rotta',
      JSON.stringify({ type: 'user', message: { content: 'custom-title' } }),
      JSON.stringify({ type: 'agent-name', agentName: 'altro-nome' }),
    ].join('\n')
    expect(nomeDaTrascrizione(righe)).toBe('altro-nome')
    expect(nomeDaTrascrizione('')).toBeUndefined()
  })
})

// Su Windows il mod risolve /casa in C:\casa con le barre rovesce: il confronto usa la forma con /.
const normale = (p: string) => p.replace(/\\/g, '/').replace(/^[A-Za-z]:/, '')

function cartellaMod(on: Parameters<typeof motore>[0], mtimeMod: number, trascrizione = '') {
  on('session.info', () => ({ value: { transcriptPath: '/casa/t.jsonl' } }) as never)
  on('fs.list', (_, e) => {
    const p = normale((e as { path: string }).path)
    if (p === '/casa/.claude/mods')
      return { value: [{ name: 'invio', kind: 'dir', size: 0, mtimeMs: 0 }, { name: '_archive', kind: 'dir', size: 0, mtimeMs: 0 }] } as never
    if (p === '/casa/.claude/mods/invio') return { value: [{ name: 'hooks', kind: 'dir', size: 0, mtimeMs: 0 }] } as never
    if (p === '/casa/.claude/mods/invio/hooks')
      return { value: [{ name: 'invio.ts', kind: 'file', size: 10, mtimeMs: mtimeMod }] } as never
    if (p === '/casa/.claude/mods/_archive') return { value: [{ name: 'x.ts', kind: 'file', size: 1, mtimeMs: 9_999 }] } as never
    throw new Error(`ENOENT ${p}`)
  })
  on('fs.read', (_, e) => {
    const p = normale((e as { path: string }).path)
    if (p === '/casa/t.jsonl') return { value: trascrizione }
    throw new Error(`ENOENT ${p}`)
  })
  on('fs.write', () => ({ value: undefined }))
}

test('#7409: un mod cambiato dopo l avvio del processo ferma la rotazione e dice di riaprire', async ($, on) => {
  const d = motore(on, { env: { HOME: '/casa' } })
  cartellaMod(on, 5_000)
  const clock = mock.clock(on, { now: 1_000 })
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  const r = JSON.stringify(await $.tool.call({ tool: TOOL, progetto: 'arturo', compito: 'step 2', traccia: 'commit a' } as never))
  expect(r).toContain('Rotazione fermata')
  expect(r).toContain('invio')
  expect(r).toContain('riaprire Claude Code')
  await $.turn.complete(fineTurno('answer'))
  await clock.advance(10_000)
  expect(d.comandi).toEqual([])
  expect(d.toast.at(-1)).toContain('riapri Claude Code')
})

test('#7409: un mod più vecchio dell avvio non ferma; dopo /clear il nome di un altro lavoro diventa del progetto', async ($, on) => {
  const d = motore(on, { env: { HOME: '/casa' } })
  cartellaMod(on, 500, JSON.stringify({ type: 'agent-name', agentName: 'analisi-di-un-thread' }))
  const clock = mock.clock(on, { now: 1_000 })
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  const r = JSON.stringify(await $.tool.call({ tool: TOOL, progetto: 'arturo', compito: 'step due del piano', traccia: 'commit a' } as never))
  expect(r).toContain('Rotazione armata')
  await $.turn.complete(fineTurno('answer'))
  await clock.advance(1_000)
  await $.session.end(fine)
  await clock.advance(2_000)
  expect(d.comandi).toEqual([
    { command: 'clear', args: '' },
    { command: 'rename', args: 'arturo-step-due-del' },
    { command: 'inizio', args: 'arturo -- --rotazione step due del piano' },
  ])
})

test('#7409: un nome prova- resta dopo la rotazione', async ($, on) => {
  const d = motore(on, { env: { HOME: '/casa' } })
  cartellaMod(on, 500, JSON.stringify({ type: 'custom-title', customTitle: 'prova-rotazione' }))
  const clock = mock.clock(on, { now: 1_000 })
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  await $.tool.call({ tool: TOOL, progetto: 'arturo', compito: 'step', traccia: 'commit a' } as never)
  await $.turn.complete(fineTurno('answer'))
  await clock.advance(1_000)
  await $.session.end(fine)
  await clock.advance(2_000)
  expect(d.comandi.map(c => c.command)).toEqual(['clear', 'inizio'])
})

// #7538, 14/12/2026: col testo nella casella la domanda si perdeva, e /inizio ripartiva senza fermarsi.
test('#7538: domanda a fine turno con testo nella casella: /inizio la porta con --in-attesa', async ($, on) => {
  let casella = 'mah'
  const d = motore(on, { bozza: () => casella })
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  await $.tool.call({ tool: TOOL, progetto: 'arturo', compito: 'step 3' } as never)
  await $.turn.complete({ reason: 'answer', answer: 'Ruoto.\nRifaccio la copertina?', durationMs: 1, isAborted: false, turnId: 't1' } as never)
  await clock.advance(62_000)
  expect(d.comandi).toEqual([{ command: 'clear', args: '' }])
  casella = ''
  await $.session.end(fine)
  await clock.advance(2_000)
  expect(d.comandi[1]).toEqual({ command: 'inizio', args: 'arturo -- --rotazione step 3 --in-attesa Rifaccio la copertina?' })
  expect(d.riempita).toBe('mah')
})

test('#7538: la descrizione dice di restare nella sessione con la sola domanda, e di ruotare dopo la risposta', async ($, on) => {
  const d = motore(on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  const descrizione = d.descrizione ?? ''
  expect(descrizione).toContain('Se resta solo una domanda')
  expect(descrizione).toContain('non chiamarlo')
  expect(descrizione).toContain('dopo la risposta')
  expect(descrizione).toContain('anche se la persona ha scritto nel turno')
})

// #7542, 14/12/2026: il primo /clear partiva dopo 800 ms senza riguardare la casella.
test('#7542: testo scritto subito dopo la fine del turno: il primo /clear aspetta', async ($, on) => {
  let casella = ''
  const d = motore(on, { bozza: () => casella })
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  await $.tool.call({ tool: TOOL, progetto: 'arturo', compito: 'x' } as never)
  await $.turn.complete(fineTurno('answer'))
  casella = 'aspetta, prima'
  await clock.advance(10_000)
  expect(d.comandi).toEqual([])
  casella = ''
  await clock.advance(7_500)
  expect(d.comandi).toEqual([{ command: 'clear', args: '' }])
})

test('#7542: un messaggio mandato prima del primo /clear annulla la rotazione', async ($, on) => {
  const d = motore(on)
  on('prompt.submit', (_, e) => e as never)
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  await $.tool.call({ tool: TOOL, progetto: 'arturo', compito: 'x' } as never)
  await $.turn.complete(fineTurno('answer'))
  await $.prompt.submit({ text: 'aspetta' } as never)
  await clock.advance(30_000)
  expect(d.comandi).toEqual([])
})

test('#7542: il registro non contiene il testo non inviato', async ($, on) => {
  let casella = 'la mia password segreta'
  const d = motore(on, { bozza: () => casella, env: { HOME: '/casa' } })
  const scritti: string[] = []
  on('fs.read', () => { throw new Error('ENOENT') })
  on('fs.list', () => { throw new Error('ENOENT') })
  on('fs.write', (_, e) => {
    scritti.push(JSON.stringify(e))
    return { value: undefined }
  })
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  await $.tool.call({ tool: TOOL, progetto: 'arturo', compito: 'x' } as never)
  await $.turn.complete(fineTurno('answer'))
  await clock.advance(62_000)
  expect(d.comandi).toEqual([{ command: 'clear', args: '' }])
  expect(scritti.some(s => s.includes('bozza=23 caratteri'))).toBe(true)
  expect(scritti.some(s => s.includes('password'))).toBe(false)
})

// --- #7650: il riavvio da sola di una sessione in background ---------------------------------

describe('#7650 riavvio, parte pura', () => {
  test('id del job e della conversazione', () => {
    expect(idJob('/casa/.claude/jobs/bf3d0439')).toBe('bf3d0439')
    expect(idJob('C:\\casa\\jobs\\bf3d0439\\')).toBe('bf3d0439')
    expect(idJob(undefined)).toBeUndefined()
    expect(idJob('/casa/jobs/a b')).toBeUndefined()
    expect(idSessione('/casa/p/9dc6915a-af32.jsonl')).toBe('9dc6915a-af32')
    expect(idSessione(undefined)).toBeUndefined()
  })
  test('il compito va e torna; scaduto, vuoto, rotto o con slug non valido no', () => {
    const rot = { progetto: 'arturo', compito: 'step "2" $(x)', domanda: 'Va bene?', traccia: 'commit a' }
    const testo = scriviRipresa(rot, 'bozza', 1_000)
    expect(leggiRipresa(testo, 2_000)).toEqual({ rot, bozza: 'bozza' })
    expect(leggiRipresa(testo, 1_001 + RIAVVIO_SCADENZA_MS)).toBeUndefined()
    expect(leggiRipresa('', 2_000)).toBeUndefined()
    expect(leggiRipresa('{', 2_000)).toBeUndefined()
    expect(leggiRipresa(scriviRipresa({ ...rot, progetto: 'a b' }, '', 1_000), 2_000)).toBeUndefined()
  })
})

const FILE_RIAVVIO = '/casa/.claude/cache/rotazione-riavvio-job1.json'

function inBackground(on: On, opz: { puo?: boolean; pronto?: boolean; cambiato?: boolean; avvia?: number; file?: string; bozza?: () => string } = {}) {
  const d = motore(on, { env: { HOME: '/casa', CLAUDE_JOB_DIR: '/casa/.claude/jobs/job1' }, bozza: opz.bozza })
  const lanci: string[][] = []
  const disco: Record<string, string> = opz.file === undefined ? {} : { [FILE_RIAVVIO]: opz.file }
  on('session.info', () => ({ value: { transcriptPath: '/casa/s1.jsonl' } }) as never)
  on('fs.list', (_, e) => {
    const p = normale((e as { path: string }).path)
    if (p === '/casa/.claude/mods') return { value: [{ name: 'invio', kind: 'dir', size: 0, mtimeMs: 0 }] } as never
    if (p === '/casa/.claude/mods/invio')
      return { value: [{ name: 'a.ts', kind: 'file', size: 1, mtimeMs: opz.cambiato === false ? 1 : 5_000 }] } as never
    throw new Error(`ENOENT ${p}`)
  })
  on('fs.read', (_, e) => {
    const p = normale((e as { path: string }).path)
    if (p in disco) return { value: disco[p] as string }
    throw new Error(`ENOENT ${p}`)
  })
  on('fs.write', (_, e) => {
    const x = e as unknown as { path: string; content?: string; text?: string; data?: string }
    disco[normale(x.path)] = String(x.content ?? x.text ?? x.data ?? '')
    return { value: undefined }
  })
  on('process.run', (_, e) => {
    const argv = e.argv.slice(2)
    lanci.push([...argv])
    const stdout = argv[0] === 'controlla' ? JSON.stringify({ puo: opz.puo ?? true, pronto: opz.pronto ?? false }) : ''
    const exitCode = argv[0] === 'avvia' ? opz.avvia ?? 0 : 0
    return { value: { exitCode, stdout, stderr: '', isStdoutTruncated: false, isStderrTruncated: false } }
  })
  return { d, lanci, disco }
}
const avviaSessione = { cwd: '/', surface: 'terminal', isInteractive: true } as const
const ruota2 = { tool: TOOL, progetto: 'arturo', compito: 'step 2', traccia: 'commit a' } as never

test('#7650: in background un mod cambiato riavvia la sessione, senza /clear e senza chiedere niente', async ($, on) => {
  const { d, lanci, disco } = inBackground(on)
  const clock = mock.clock(on, { now: 1_000 })
  await $.session.start(avviaSessione)
  const r = JSON.stringify(await $.tool.call(ruota2))
  expect(r).toContain('si riavvia da sola')
  expect(r).not.toContain('Rotazione fermata')
  await $.turn.complete(fineTurno('answer'))
  await clock.advance(10_000)
  expect(lanci).toEqual([['controlla', 'job1', 's1'], ['avvia', 'job1', 's1']])
  expect(d.comandi).toEqual([])
  expect(JSON.parse(disco[FILE_RIAVVIO] as string).compito).toBe('step 2')
})

test('#7650: un rilascio pronto, senza mod cambiati, riavvia lo stesso', async ($, on) => {
  const { lanci } = inBackground(on, { cambiato: false, pronto: true })
  const clock = mock.clock(on, { now: 1_000 })
  await $.session.start(avviaSessione)
  await $.tool.call(ruota2)
  await $.turn.complete(fineTurno('answer'))
  await clock.advance(2_000)
  expect(lanci.at(-1)).toEqual(['avvia', 'job1', 's1'])
})

test('#7650: niente di cambiato: il /clear di sempre', async ($, on) => {
  const { d, lanci } = inBackground(on, { cambiato: false })
  const clock = mock.clock(on, { now: 1_000 })
  await $.session.start(avviaSessione)
  await $.tool.call(ruota2)
  await $.turn.complete(fineTurno('answer'))
  await clock.advance(1_000)
  expect(d.comandi).toEqual([{ command: 'clear', args: '' }])
  expect(lanci.map(l => l[0])).toEqual(['controlla'])
})

test('#7650: il job è di un altra conversazione: resta la richiesta di riaprire', async ($, on) => {
  inBackground(on, { puo: false })
  mock.clock(on, { now: 1_000 })
  await $.session.start(avviaSessione)
  expect(JSON.stringify(await $.tool.call(ruota2))).toContain('riaprire Claude Code')
})

test('#7650: il processo nuovo legge il compito una volta sola, poi /clear e /inizio', async ($, on) => {
  const file = scriviRipresa({ progetto: 'arturo', compito: 'step 2', domanda: 'Va bene?' }, 'testo mio', 500)
  const { d, disco } = inBackground(on, { file })
  const clock = mock.clock(on, { now: 1_000 })
  await $.session.start(avviaSessione)
  expect(disco[FILE_RIAVVIO]).toBe('')
  await clock.advance(3_500)
  expect(d.comandi).toEqual([{ command: 'clear', args: '' }])
  await $.session.end(fine)
  await clock.advance(2_000)
  expect(d.comandi.at(-1)).toEqual({ command: 'inizio', args: 'arturo -- --rotazione step 2 --in-attesa Va bene?' })
  expect(d.riempita).toBe('testo mio')
})

test('#7650: un compito scaduto non riparte', async ($, on) => {
  const file = scriviRipresa({ progetto: 'arturo', compito: 'step 2' }, '', 0)
  const { d } = inBackground(on, { file })
  const clock = mock.clock(on, { now: RIAVVIO_SCADENZA_MS + 1 })
  await $.session.start(avviaSessione)
  await clock.advance(20_000)
  expect(d.comandi).toEqual([])
})

test('#7650: chi scrive mentre il rilascio si installa ferma il riavvio', async ($, on) => {
  let bozza = ''
  const { d, disco } = inBackground(on, { bozza: () => bozza })
  const clock = mock.clock(on, { now: 1_000 })
  await $.session.start(avviaSessione)
  await $.tool.call(ruota2)
  await $.turn.complete(fineTurno('answer'))
  await clock.advance(1_500)
  expect(disco[FILE_RIAVVIO]).not.toBe('')
  bozza = 'aspetta'
  await clock.advance(3_000)
  expect(disco[FILE_RIAVVIO]).toBe('')
  expect(d.toast.at(-1)).toContain('stai scrivendo')
})

test('#7650: lo script che non parte svuota il compito e dice di riaprire', async ($, on) => {
  const { d, disco } = inBackground(on, { avvia: 1 })
  const clock = mock.clock(on, { now: 1_000 })
  await $.session.start(avviaSessione)
  await $.tool.call(ruota2)
  await $.turn.complete(fineTurno('answer'))
  await clock.advance(2_000)
  expect(disco[FILE_RIAVVIO]).toBe('')
  expect(d.toast.at(-1)).toContain('chiudi e riapri Claude Code')
})

test('#7650: un /clear a mano durante l attesa annulla il riavvio e non lancia /inizio', async ($, on) => {
  const { d, disco } = inBackground(on)
  const clock = mock.clock(on, { now: 1_000 })
  await $.session.start(avviaSessione)
  await $.tool.call(ruota2)
  await $.turn.complete(fineTurno('answer'))
  await clock.advance(1_500)
  await $.session.end(fine)
  await clock.advance(5_000)
  expect(disco[FILE_RIAVVIO]).toBe('')
  expect(d.comandi).toEqual([])
})
