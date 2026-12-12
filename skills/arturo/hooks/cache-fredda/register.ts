import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import { type Avanti, casa, configInUso, type Evento, parteSpenta, stato } from '../parti'
import { avvisi, cacheFredda, gwsDaRifare, SEGNALI_VUOTI, ttlDa, VUOTA } from './cache'

// Gli avvisi stanno nella riga sotto il prompt (stato() di parti.ts, una riga per tutto il mod), accanto a quelli di Claude Code: non
// coprono la fascia di /dafare. Solo eccezioni: cache fredda e token gws in errore.
const cache = atom({ plugin: 'arturo', key: 'cache' } as const, VUOTA)
const segnali = atom({ plugin: 'arturo', key: 'segnali' } as const, SEGNALI_VUOTI)
const UN_MINUTO = 60_000
const SEI_ORE = 6 * 3_600_000

async function mostra($: EngineInterface): Promise<void> {
  stato($, 'cache-fredda', avvisi(await read($, cache), await read($, segnali)))
}

async function controlla($: EngineInterface): Promise<void> {
  const c = await read($, cache)
  const fredda = cacheFredda(c, await $.clock.now())
  if (fredda === c.fredda) return
  await update($, cache, x => ({ ...x, fredda }))
  await mostra($)
}

async function rinnovata($: EngineInterface): Promise<void> {
  const { context, rateLimits } = await $.session.usage()
  const ora = await $.clock.now()
  await update($, cache, () => ({ ultimo: ora, tokens: context.tokens ?? null, ttlMs: ttlDa(rateLimits), fredda: false }))
  await mostra($)
}

// Il controllo dei token lo fa hooks/gws-token-health.py, al massimo ogni 6 ore: qui si legge il suo esito, senza
// lanciare gws una seconda volta (12/12/2026). Senza il file non si mostra niente. Un login più nuovo dell'esito
// lo supera: l'avviso va via senza aspettare il controllo dopo.
async function gws($: EngineInterface): Promise<void> {
  const home = await casa($)
  if (home === '') return
  const cartella = `${await configInUso($, home)}/session-env`
  const esito = (await $.fs.list(cartella).catch(() => [])).find(v => v.name === 'gws-health.cache')
  const testo = esito === undefined ? '' : await $.fs.read(`${cartella}/gws-health.cache`).catch(() => '')
  const ko: string[] = []
  for (const nome of gwsDaRifare(typeof testo === 'string' ? testo : '')) {
    const voci = await $.fs.list(`${home}/.config/${nome}`).catch(() => [])
    const rifatto = voci.some(v => /^credentials\.(enc|json)$/.test(v.name) && v.mtimeMs > (esito?.mtimeMs ?? 0))
    if (!rifatto) ko.push(nome)
  }
  await update($, segnali, s => ({ ...s, gwsKo: ko }))
  await mostra($)
}

export async function avvio($: EngineInterface, e: Evento<'session.start'>, next: Avanti<'session.start'>) {
  if (await parteSpenta($, 'cache-fredda')) return next(e)
  $.clock.every(UN_MINUTO, () => void controlla($))
  // Dopo un minuto: il controllo che l'hook lancia all'avvio dura fino a 45 secondi.
  $.clock.after(UN_MINUTO, () => void gws($).catch(() => undefined))
  $.clock.every(SEI_ORE, () => void gws($).catch(() => undefined))
  return next(e)
}

export async function fineTurno($: EngineInterface, e: Evento<'turn.complete'>, next: Avanti<'turn.complete'>) {
  if (await parteSpenta($, 'cache-fredda')) return next(e)
  const r = await next(e)
  // Un errore di $.session.usage non deve rompere la catena di fine turno (review 7/11, finding 69).
  if (e.agentId === undefined) await rinnovata($).catch(() => undefined)
  return r
}

export const register: Register = on => {

  // Ogni richiesta al modello della sessione principale rinnova la cache: un turno lungo la tiene calda.
  on('turn.step', async function* ($, e, next) {
    if (await parteSpenta($, 'cache-fredda')) return yield* next(e)
    const risposta = yield* next(e)
    if (e.agentId === undefined) {
      const ora = await $.clock.now()
      await update($, cache, c => ({ ...c, ultimo: ora, fredda: false })).catch(() => undefined)
      await mostra($).catch(() => undefined)
    }
    return risposta
  })

}
