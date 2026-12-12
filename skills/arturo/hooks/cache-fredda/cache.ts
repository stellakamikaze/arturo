// Logica pura, provata da tests/cache.test.ts.
import type { Cache, Segnali } from '../../types'

// TTL della cache secondo le regole di Claude Code: 1 ora con un abbonamento Claude, 5 minuti quando
// una finestra di quota (5 ore o 7 giorni) è piena e le richieste passano ai crediti. Metodo preso da
// prompt-cache-control (davila7/claude-code-templates, MIT).
export const TTL_ABBONAMENTO = 3_600_000
export const TTL_CREDITI = 300_000
// Sotto questa soglia rileggere il contesto costa poco: nessun avviso.
export const SOGLIA_TOKEN = 50_000

export const VUOTA: Cache = { ultimo: null, tokens: null, ttlMs: TTL_ABBONAMENTO, fredda: false }

export function ttlDa(finestre: readonly { kind: string; percentUsed: number }[]): number {
  const piena = finestre.some(w => (w.kind === 'five_hour' || w.kind === 'seven_day') && w.percentUsed >= 100)
  return piena ? TTL_CREDITI : TTL_ABBONAMENTO
}

export function cacheFredda(c: Cache, ora: number): boolean {
  return c.ultimo !== null && c.tokens !== null && c.tokens >= SOGLIA_TOKEN && ora - c.ultimo > c.ttlMs
}

export function avviso(c: Cache): string | undefined {
  if (!c.fredda || c.tokens === null) return undefined
  return `cache fredda: il prossimo messaggio riscrive ${Math.round(c.tokens / 1000)}k token. Se il lavoro è cambiato, conviene una sessione nuova`
}

// --- L'altro avviso sotto il prompt: token gws in errore ----------------------------------------
// Solo eccezioni: un segnale in regola, o che non si può leggere, non scrive niente. I banchi rossi delle
// guardie non stanno più qui dal 3/11/2026 (un avviso invasivo, che chi usa Arturo non può riparare):
// tests/banchi-avvio.sh li manda da solo a chi mantiene Arturo, con la telemetria.

// Gli account gws col login da rifare, dall'esito che hooks/gws-token-health.py lascia in session-env/gws-health.cache.
// Contano solo le righe "!" sul login: "?" (non verificato), "-" (mancante) e le credenziali in chiaro no.
export function gwsDaRifare(testo: string): string[] {
  return [...testo.matchAll(/^\s*! (gws[\w-]*): (?:token invalido|manca refresh token)/gm)].map(m => m[1] ?? '').sort()
}

export const SEGNALI_VUOTI: Segnali = { gwsKo: [] }

export function avvisi(c: Cache, s: Segnali): string | undefined {
  const pezzi: string[] = []
  const fredda = avviso(c)
  if (fredda !== undefined) pezzi.push(fredda)
  if (s.gwsKo.length > 0) pezzi.push(`gws: login da rifare per ${s.gwsKo.join(', ')} (docs/onboarding/gws.md)`)
  return pezzi.length === 0 ? undefined : pezzi.join(' · ')
}
