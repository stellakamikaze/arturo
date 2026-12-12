import { describe, expect, test } from 'claude-code/testing'

import { avvisi, avviso, cacheFredda, gwsDaRifare, SEGNALI_VUOTI, SOGLIA_TOKEN, TTL_ABBONAMENTO, TTL_CREDITI, ttlDa } from '../hooks/cache-fredda/cache'
import type { Cache } from '../types'

describe('cache fredda', () => {
  const t0 = 1_000_000
  const pesante: Cache = { ultimo: t0, tokens: 120_000, ttlMs: TTL_ABBONAMENTO, fredda: false }
  test('entro il TTL è calda', () => {
    expect(cacheFredda(pesante, t0 + TTL_ABBONAMENTO)).toBe(false)
  })
  test('oltre il TTL, con un contesto che pesa, è fredda', () => {
    expect(cacheFredda(pesante, t0 + TTL_ABBONAMENTO + 1)).toBe(true)
  })
  test('contesto leggero: nessun avviso anche se scaduta', () => {
    expect(cacheFredda({ ...pesante, tokens: SOGLIA_TOKEN - 1 }, t0 + 2 * TTL_ABBONAMENTO)).toBe(false)
  })
  test('nessun turno ancora: nessun avviso', () => {
    expect(cacheFredda({ ...pesante, ultimo: null, tokens: null }, t0)).toBe(false)
  })
  test('quota piena: TTL di 5 minuti, fredda dopo 6', () => {
    const ttl = ttlDa([{ kind: 'five_hour', percentUsed: 100 }, { kind: 'seven_day', percentUsed: 40 }])
    expect(ttl).toBe(TTL_CREDITI)
    expect(cacheFredda({ ...pesante, ttlMs: ttl }, t0 + 6 * 60_000)).toBe(true)
  })
  test('quota sotto il 100% o nessuna finestra: 1 ora', () => {
    expect(ttlDa([{ kind: 'five_hour', percentUsed: 99 }])).toBe(TTL_ABBONAMENTO)
    expect(ttlDa([])).toBe(TTL_ABBONAMENTO)
  })
  test("l'avviso dice quanti token riscrive, e tace se la cache è calda", () => {
    expect(avviso({ ...pesante, fredda: true })).toContain('riscrive 120k token')
    expect(avviso(pesante)).toBeUndefined()
  })
})

describe('token gws in errore', () => {
  const esito = [
    'GWS TOKEN HEALTH:',
    '  ! gws-lavoro: token invalido per a@b.example - rifai login',
    '  ! gws: manca refresh token - rifai login',
    '  ! gws-casa: credentials.json in chiaro - rimuovi',
    '  - gws-altro: nessuna credenziale (mai fatto login)',
    '  ? gws-lento: non verificato (auth status oltre 30s)',
    '  fix: GOOGLE_WORKSPACE_CLI_CONFIG_DIR=/x/gws-lavoro gws auth login -s drive',
  ].join('\n')
  test('conta solo il login da rifare, non le credenziali in chiaro né il non verificato', () => {
    expect(gwsDaRifare(esito)).toEqual(['gws', 'gws-lavoro'])
  })
  test('esito vuoto, o senza file: nessun account', () => {
    expect(gwsDaRifare('')).toEqual([])
  })
})

describe('avvisi sotto il prompt: solo eccezioni', () => {
  const calda: Cache = { ultimo: 1, tokens: 120_000, ttlMs: TTL_ABBONAMENTO, fredda: false }
  test('tutto in regola: nessuna riga', () => {
    expect(avvisi(calda, SEGNALI_VUOTI)).toBeUndefined()
  })
  test('gws in errore: la riga lo dice, e non parla di banchi (3/11/2026)', () => {
    const r = avvisi(calda, { gwsKo: ['gws-lavoro'] }) ?? ''
    expect(r).toContain('gws: login da rifare per gws-lavoro')
    expect(r).not.toContain('banchi')
  })
  test('la cache fredda resta il primo avviso', () => {
    const r = avvisi({ ...calda, fredda: true }, { gwsKo: ['gws'] }) ?? ''
    expect(r.startsWith('cache fredda')).toBe(true)
    expect(r).toContain('gws: login da rifare per gws')
  })
})
