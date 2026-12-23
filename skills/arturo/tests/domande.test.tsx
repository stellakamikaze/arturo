// Il riquadro delle domande (hooks/domande, #7749) con il kit di Claude Code. Sotto c'è una CLI finta di `arturo domande`.
import { describe, expect, mock, test } from 'claude-code/testing'
import type { On } from 'claude-code'
import type { Engine } from 'claude-code/testing'

import { invito, leggiDomande, paragrafi, risposta } from '../hooks/domande/domande'
import type { Domanda } from '../types'

const BAND = { hasSurvey: false, isWorking: false, isCollapsed: false, maxRows: 20, bodyColumns: 120 } as never
const BASSA = { hasSurvey: false, isWorking: false, isCollapsed: false, maxRows: 8, bodyColumns: 120 } as never
const SONDAGGIO = { hasSurvey: true, isWorking: false, isCollapsed: false, maxRows: 8, bodyColumns: 120 } as never
const PANE = { title: 'Le domande di Arturo', isFocused: true, bodyColumns: 80, placement: 'inline' } as never
const COMANDO = { presentation: { isFullscreen: false, columns: 120 }, origin: { kind: 'composer' } }
const DATI: Domanda = { id: 'dati', titolo: 'I dati d\'uso', testo: 'Testo intero dei dati. Li può mandare?', email: false }
const CHI: Domanda = { id: 'persona', titolo: 'Chi sei', testo: 'Vuoi dire a chi mantiene Arturo chi sei?', email: true }

function motore(on: On, domande: Domanda[], opzioni: { rompi?: string; email?: string; parti?: string } = {}) {
  on('env.get', { name: 'ARTURO_PARTI' }, () => ({ value: opzioni.parti ?? 'domande' }))
  const stato = { domande: [...domande], mostra: true, rompi: opzioni.rompi ?? '' }
  const cli: string[][] = []
  const toast: string[] = []
  const aperti: string[] = []
  const chiusi: string[] = []
  on('process.run', async (_$, e) => {
    const argv = [...e.argv]
    const esce = (exitCode: number, stdout: string, stderr = '') =>
      ({ value: { exitCode, stdout, stderr, isStdoutTruncated: false, isStderrTruncated: false } })
    if (argv.includes('-c')) return esce(0, '1\n')
    const a = argv.slice(argv.findIndex(x => x.endsWith('/bin/arturo')) + 1)
    if (a[0] !== 'domande') return esce(0, '{}')
    cli.push(a.slice(1))
    if (a[1] === '--json') {
      return esce(0, JSON.stringify({ versione: 1, mostra: stato.mostra && stato.domande.length > 0, email: opzioni.email ?? '', nome: '', domande: stato.domande }))
    }
    if (stato.rompi !== '') return esce(2, '', `${stato.rompi}\n`)
    if (a[1] === 'rispondi') stato.domande = stato.domande.filter(d => d.id !== a[2])
    if (a[1] === 'dopo' || a[1] === 'mai') stato.mostra = false
    if (a[1] === 'mostra') stato.mostra = true
    return esce(0, 'Va bene.\n')
  })
  on('ui.open', async (_$, e) => { aperti.push(e.id); return { value: { isPlaced: true } } as never })
  on('ui.close', async (_$, e) => { chiusi.push((e as { id: string }).id); return { value: undefined } as never })
  on('ui.toast', async (_$, e) => { toast.push(e.text); return { value: undefined } })
  on('ui.render', async ($, e) => { const { Box } = $.ui.resolve(e); return <Box /> })
  on('session.start', async (_$, e) => ({ cwd: e.cwd }))
  on('session.end', async (_$, e) => ({ sessionId: e.sessionId }) as never)
  on('turn.complete', async (_$, e) => ({ text: e.answer }))
  on('command.register', async (_$, e) => ({ value: { command: e.name } }) as never)
  return { stato, cli, toast, aperti, chiusi, orologio: mock.clock(on), scritte: () => cli.filter(a => a[0] !== '--json') }
}

describe('le parole e gli argomenti', () => {
  test('un JSON che non torna vale niente da chiedere', () => {
    expect(leggiDomande('non è json')).toBeNull()
    expect(leggiDomande('{"versione": 2, "domande": []}')).toBeNull()
    expect(leggiDomande('{"versione": 1, "mostra": true, "domande": [{"id": 3}]}')).toEqual({ mostra: false, email: '', nome: '', domande: [] })
  })
  test('nome ed email solo con un sì, il nome solo se c\'è', () => {
    expect(risposta('persona', false, { nome: 'Uno', email: 'a@example.com' })).toEqual(['rispondi', 'persona', 'no'])
    expect(risposta('persona', true, { nome: ' ', email: ' a@example.com ' })).toEqual(['rispondi', 'persona', 'si', '--email', 'a@example.com'])
    expect(risposta('dati', true)).toEqual(['rispondi', 'dati', 'si'])
  })
  test('il singolare', () => {
    expect(invito(1)).toContain('una domanda')
    expect(invito(3)).toContain('3 domande')
  })
})

test('paragrafi: le stesse parole, frasi corte insieme e la domanda da sola', () => {
  const testo = `Arturo può mandare dati (per esempio macOS 27). ${'Una frase lunga. '.repeat(14)}Sta in (https://x.it/privacy.md). Li può mandare? Se dici no, va bene.`
  const p = paragrafi(testo)
  expect(p.map(x => x.testo).join(' ')).toBe(testo)
  expect(p.filter(x => x.chiede).map(x => x.testo)).toEqual(['Li può mandare?'])
  expect(Math.max(...p.map(x => x.testo.length))).toBeLessThan(200)
  expect(p[p.length - 1]).toEqual({ testo: 'Se dici no, va bene.', chiede: false })
})

for (const surface of ['terminal', 'desktop'] as const) {
  const avvia = async ($: Engine, m: ReturnType<typeof motore>) => {
    await $.session.start({ cwd: '/progetto', surface, isInteractive: true })
    await m.orologio.advance(1_000)
  }
  const fascia = ($: Engine, props = BAND) => $.ui.mount({ plugin: 'arturo', surface, component: 'AbovePrompt', props })
  const pannello = ($: Engine) => $.ui.mount({ plugin: 'arturo', surface, component: 'Pane', requestId: 'domande', props: PANE })

  test(`${surface}: il riquadro ha le tre scelte, e nessuna risponde con una cifra`, async ($, on) => {
    const m = motore(on, [DATI, CHI])
    await avvia($, m)
    const b = await fascia($)
    expect(await b.find({ type: 'Text', text: 'Arturo ha 2 domande per te' })).toBeTruthy()
    for (const key of ['rispondi', 'dopo', 'mai']) {
      const tasto = await b.find({ key })
      expect(tasto).toBeTruthy()
      expect(String((tasto as unknown as { props?: { hotkey?: string } }).props?.hotkey ?? 'x')).toMatch(/^[a-z]$/)
    }
    expect(Boolean(await b.find({ type: 'Text', text: '/domande mai' }))).toBe(surface === 'terminal')
    await b.unmount()
    const bassa = await fascia($, BASSA)
    expect(await bassa.find({ key: 'mai' })).toBeTruthy()
    expect(await bassa.find({ type: 'Text', text: '/domande mai' })).toBeFalsy()
    await bassa.unmount()
    const s = await fascia($, SONDAGGIO)
    expect(await s.find({ key: 'mai' })).toBeFalsy()
    expect(m.scritte()).toEqual([])
  })

  for (const scelta of ['dopo', 'mai'] as const) {
    test(`${surface}: "${scelta}" si scrive, il riquadro sparisce e nessuna domanda riceve una risposta`, async ($, on) => {
      const m = motore(on, [DATI])
      await avvia($, m)
      const b = await fascia($)
      await b.press({ key: scelta })
      expect(m.scritte()).toEqual([[scelta]])
      expect(m.toast).toEqual(['Va bene.'])
      await b.unmount()
      const poi = await fascia($)
      expect(await poi.find({ key: 'mai' })).toBeFalsy()
    })
  }

  test(`${surface}: se la scelta non si scrive il riquadro resta e lo dice`, async ($, on) => {
    const m = motore(on, [DATI], { rompi: 'Errore: disco pieno' })
    await avvia($, m)
    const b = await fascia($)
    await b.press({ key: 'mai' })
    expect(m.toast).toEqual(['Errore: disco pieno'])
    await b.unmount()
    expect(await (await fascia($)).find({ key: 'mai' })).toBeTruthy()
  })

  test(`${surface}: rispondi apre il pannello col testo intero, una domanda per volta, e alla fine si chiude`, async ($, on) => {
    const m = motore(on, [DATI, CHI])
    await avvia($, m)
    await (await fascia($)).press({ key: 'rispondi' })
    expect(m.aperti).toEqual(['domande'])
    expect(await (await fascia($)).find({ key: 'rispondi' })).toBeFalsy()
    const p = await pannello($)
    expect(await p.find({ type: 'Text', text: 'Testo intero dei dati.' })).toBeTruthy()
    expect(await p.find({ type: 'Text', text: 'Li può mandare?' })).toBeTruthy()
    await p.press({ key: 'no' })
    expect(await p.find({ type: 'Text', text: CHI.testo })).toBeTruthy()
    await p.press({ key: 'si' })
    expect(m.scritte()).toEqual([['rispondi', 'dati', 'no']])
    await p.press({ key: 'manda' })
    expect(await p.find({ type: 'Text', text: 'Manca l\'email' })).toBeTruthy()
    await p.input({ key: 'nome', text: 'Persona Prova', kind: 'change' })
    await p.input({ key: 'email', text: 'prova@example.com' })
    expect(m.scritte()[1]).toEqual(['rispondi', 'persona', 'si', '--email', 'prova@example.com', '--nome', 'Persona Prova'])
    expect(m.chiusi).toEqual(['domande'])
    expect(await (await fascia($)).find({ key: 'mai' })).toBeFalsy()
  })

  test(`${surface}: l'email già data si propone, e parte solo quando la persona la manda`, async ($, on) => {
    const m = motore(on, [CHI], { email: 'nota@example.com' })
    await avvia($, m)
    await $.command.run({ command: 'domande', args: '', ...COMANDO } as never)
    const p = await pannello($)
    await p.press({ key: 'si' })
    expect(m.scritte()).toEqual([])
    await p.press({ key: 'manda' })
    expect(m.scritte()).toEqual([['rispondi', 'persona', 'si', '--email', 'nota@example.com']])
  })

  test(`${surface}: una risposta che non si salva resta aperta, col motivo`, async ($, on) => {
    const m = motore(on, [DATI], { rompi: 'Errore: niente è stato salvato' })
    await avvia($, m)
    await $.command.run({ command: 'domande', args: '', ...COMANDO } as never)
    const p = await pannello($)
    await p.press({ key: 'si' })
    expect(await p.find({ type: 'Text', text: 'niente è stato salvato' })).toBeTruthy()
    expect(await p.find({ type: 'Text', text: 'Testo intero dei dati.' })).toBeTruthy()
    expect(m.chiusi).toEqual([])
  })

  test(`${surface}: /domande mai e mostra dalla riga di comando, senza pannello`, async ($, on) => {
    const m = motore(on, [DATI])
    await avvia($, m)
    const r = await $.command.run({ command: 'domande', args: 'mai', ...COMANDO } as never)
    expect((r as { text: string }).text).toBe('Va bene.')
    expect(await (await fascia($)).find({ key: 'mai' })).toBeFalsy()
    await $.command.run({ command: 'domande', args: 'mostra', ...COMANDO } as never)
    expect(await (await fascia($)).find({ key: 'mai' })).toBeTruthy()
    expect(m.aperti).toEqual([])
  })

  test(`${surface}: niente domande, niente riquadro; una risposta data a Claude lo toglie a fine turno`, async ($, on) => {
    const m = motore(on, [DATI])
    await avvia($, m)
    m.stato.domande = []
    await $.turn.complete({ answer: 'fatto' } as never)
    expect(await (await fascia($)).find({ key: 'mai' })).toBeFalsy()
    const lette = m.cli.length
    await $.turn.complete({ answer: 'fatto' } as never)
    expect(m.cli.length).toBe(lette)
  })

  test(`${surface}: spento in parti.json non legge e non disegna`, async ($, on) => {
    const m = motore(on, [DATI], { parti: 'apri' })
    await avvia($, m)
    expect(await (await fascia($)).find({ key: 'mai' })).toBeFalsy()
    expect(m.cli).toEqual([])
  })
}
