import type { Register } from 'claude-code'

import { parteSpenta } from '../parti'
import { DB_URL, PATTERNS, PRESIGNED } from './patterns'

// I fixture dei test contengono token finti per mestiere: redatti, un Edit su quei file fallirebbe.
// Vale anche per i test dei mod in skills/ e in mods/ (i mod personali accanto ad Arturo): il test di questo
// mod tornerebbe a Claude con la sigla al posto del codice.
const ESENTI = /\/(?:hooks\/test[^/]*|tests\/fixtures\/|(?:skills|mods)\/[^/]+\/tests\/)/

// Un percorso con un segmento ".." non è esente: /progetto/tests/fixtures/../../.env nomina una cartella di
// fixture ma legge il .env vero, che passerebbe in chiaro (revisione del 4/12/2026).
export function esente(percorso: string): boolean {
  return ESENTI.test(percorso) && !percorso.split(/[\\/]/).includes('..')
}

// Una sigla completa, come la scrive forma(): se compare in un testo da scrivere, Claude sta
// riscrivendo su disco un file che ha letto redatto, e il valore vero andrebbe perso.
export const SIGLA = /\[REDATTO:[a-z0-9-]+ len=\d+ sha256=[0-9a-f]{8}\]/

export function testiDaScrivere(e: Record<string, unknown>): string[] {
  const out: string[] = []
  for (const k of ['content', 'new_string', 'new_source']) if (typeof e[k] === 'string') out.push(e[k] as string)
  if (Array.isArray(e.edits)) {
    for (const ed of e.edits as unknown[]) {
      const ns = (ed as { new_string?: unknown } | null)?.new_string
      if (typeof ns === 'string') out.push(ns)
    }
  }
  return out
}

async function hash8(value: string): Promise<string> {
  const bytes = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(value))
  return Array.from(new Uint8Array(bytes).slice(0, 4), b => b.toString(16).padStart(2, '0')).join('')
}

async function forma(tipo: string, value: string): Promise<string> {
  return `[REDATTO:${tipo} len=${value.length} sha256=${await hash8(value)}]`
}

async function replaceAsync(text: string, modello: RegExp, fn: (m: RegExpExecArray) => Promise<string>): Promise<string> {
  // Una copia per chiamata: il modello è condiviso e fn si sospende, quindi due redazioni insieme si spostavano
  // lastIndex a vicenda e un token restava in chiaro (revisione del 13/12/2026, #7523).
  const re = new RegExp(modello.source, modello.flags)
  const parti: string[] = []
  let ultimo = 0
  for (let m = re.exec(text); m !== null; m = re.exec(text)) {
    parti.push(text.slice(ultimo, m.index), await fn(m))
    ultimo = m.index + m[0].length
    if (m[0].length === 0) re.lastIndex += 1
  }
  parti.push(text.slice(ultimo))
  return parti.join('')
}

const INTERPOLAZIONE = /^(?:\$\{[^}]*\}|\$[A-Za-z_][A-Za-z0-9_]*|%s|\{[^}]*\})$/

// Nel base64 di un file una forma di soli caratteri base64 (BSA…, AKIA…, AIza…) compare per caso, e la sigla
// rompeva il file da caricare (segnalazione n. 158). Da 200 caratteri di fila in su è un blocco di dati: le
// chiavi di quelle forme sono molto più corte. Le forme con un trattino, un punto o il nome della chiave restano.
const BLOCCO_BASE64 = 200
const SOLO_BASE64 = /^[A-Za-z0-9+/]+$/

function nelBase64(m: RegExpExecArray): boolean {
  if (!SOLO_BASE64.test(m[0])) return false
  let da = m.index
  let a = da + m[0].length
  while (a - da < BLOCCO_BASE64 && SOLO_BASE64.test(m.input.charAt(da - 1))) da -= 1
  while (a - da < BLOCCO_BASE64 && SOLO_BASE64.test(m.input.charAt(a))) a += 1
  return a - da >= BLOCCO_BASE64
}

export async function redigi(text: string): Promise<{ text: string; count: number }> {
  let count = 0
  // I link presigned escono dal testo prima delle regole e rientrano alla fine (patterns.ts, PRESIGNED).
  // Il segnaposto non contiene niente che una regola riconosca.
  const presigned: string[] = []
  let out = text.replace(PRESIGNED, link => `\u0000P${presigned.push(link) - 1}\u0000`)
  out = await replaceAsync(out, DB_URL, async m => {
    // Una password fatta solo di interpolazione (${pw}, $PW, %s, {pw}) è codice, non un segreto:
    // redigerla faceva leggere a Claude sorgenti falsati, compreso il test di questo mod (3/10/2026).
    if (INTERPOLAZIONE.test(m[3] ?? '')) return m[0]
    count += 1
    return `${m[1]}://${m[2]}:${await forma('db-password', m[3] ?? '')}@`
  })
  for (const [re, tipo] of PATTERNS) {
    out = await replaceAsync(out, re, async m => {
      if (nelBase64(m)) return m[0]
      count += 1
      // Col gruppo resta il nome della chiave: la sigla prende solo il valore, che sta in fondo al match.
      const valore = m[1]
      if (valore === undefined) return forma(tipo, m[0])
      return m[0].slice(0, m[0].length - valore.length) + (await forma(tipo, valore))
    })
  }
  if (presigned.length > 0) out = out.replace(/\u0000P(\d+)\u0000/g, (s, i: string) => presigned[Number(i)] ?? s)
  return { text: out, count }
}

type Blocco = { type: string; [field: string]: unknown }

async function redigiBlocchi(blocchi: readonly Blocco[]): Promise<{ blocchi: Blocco[]; count: number }> {
  let count = 0
  const out: Blocco[] = []
  for (const b of blocchi) {
    if (b.type === 'text' && typeof b.text === 'string') {
      const r = await redigi(b.text)
      count += r.count
      out.push({ ...b, text: r.text })
    } else if (b.type === 'tool_result' && typeof b.content === 'string') {
      const r = await redigi(b.content)
      count += r.count
      out.push({ ...b, content: r.text })
    } else if (b.type === 'tool_result' && Array.isArray(b.content)) {
      const r = await redigiBlocchi(b.content as Blocco[])
      count += r.count
      out.push({ ...b, content: r.blocchi })
    } else {
      out.push(b)
    }
  }
  return { blocchi: out, count }
}

export const register: Register = on => {
  // tool_use_id dei Read su fixture esenti. Una variabile del modulo basta: un reload perde
  // al massimo la chiamata in corso, che allora viene redatta (fallisce verso il lato sicuro).
  const esenti = new Set<string>()

  on('tool.call', { tool: 'Read' }, async ($, e, next) => {
    if (await parteSpenta($, 'redazione-segreti')) return next(e)
    if (e.tool_use_id !== undefined && esente(e.file_path)) esenti.add(e.tool_use_id)
    return next(e)
  })

  on('tool.call', { tool: ['Write', 'Edit', 'NotebookEdit'] }, async ($, e, next) => {
    if (await parteSpenta($, 'redazione-segreti')) return next(e)
    // Se il controllo si rompe, la scrittura si ferma: senza controllo una sigla passerebbe (19/10/2026).
    let conSigla = true
    try {
      conSigla = testiDaScrivere(e as unknown as Record<string, unknown>).some(t => SIGLA.test(t))
    } catch {
      return {
        deny:
          'redazione-segreti: il controllo della sigla [REDATTO:…] si è rotto, quindi la scrittura si ferma. ' +
          'Riprova, oppure chiedi a chi usa Claude Code di farla a mano.',
      }
    }
    if (conSigla) {
      return {
        deny:
          'redazione-segreti: il testo da scrivere contiene una sigla [REDATTO:…]. Il file è stato letto redatto: ' +
          'scrivere la sigla cancellerebbe il valore vero. Modifica solo le righe senza segreti, oppure chiedi a chi usa Claude Code di farla a mano.',
      }
    }
    return next(e)
  })

  on('session.append', { door: 'tool-result' }, async ($, e, next) => {
    if (await parteSpenta($, 'redazione-segreti')) return next(e)
    const ids = e.message.content.flatMap(b => (b.type === 'tool_result' && typeof b.tool_use_id === 'string' ? [b.tool_use_id] : []))
    if (ids.length > 0 && ids.every(id => esenti.delete(id))) return next(e)

    const { blocchi, count } = await redigiBlocchi(e.message.content)
    if (count === 0) return next(e)

    $.ui.toast(`${count} segreti redatti nell'output`)
    return next({ ...e, message: { ...e.message, content: blocchi } })
  }).catch(($, e, next) =>
    next({
      ...e,
      message: {
        ...e.message,
        content: e.message.content.map(b =>
          b.type === 'tool_result' ? { ...b, content: '[REDATTO: errore del mod redazione-segreti, output nascosto]' } : b,
        ),
      },
    }),
  )
}
