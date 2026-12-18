// La logica della rotazione, pura: si prova senza motore (3/11/2026).

// Fra due rotazioni non c'è più un tempo minimo (10/11/2026): il limite di 3 minuti fermava il giro
// quando una rotazione decisa non partiva e si riarmava subito. Resta solo se ROTAZIONE_MIN_S lo chiede.
export const MIN_INTERVALLO_MS = 0
export const ATTESA_CLEAR_MS = 800
export const ATTESA_INIZIO_MS = 1500
export const RIPROVA_CLEAR_MS = 5000
// Dopo il secondo /clear: se la sessione non si chiude entro questo tempo, la rotazione si annulla.
export const SCADENZA_CLEAR_MS = 10_000
// Testo nella casella a fine turno: si aspetta invece di annullare. Il 7 e l'8/11 un "2" rimasto
// nella casella per ore ha annullato due rotazioni ("stai scrivendo"). Una bozza ferma per un minuto
// è vecchia: si ruota e la si rimette nella casella. Una bozza che cambia aspetta fino a 10 minuti.
export const CONTROLLO_BOZZA_MS = 15_000
export const BOZZA_FERMA_MS = 60_000
export const ATTESA_BOZZA_MAX_MS = 10 * 60_000

// `domanda`: la domanda alla persona arrivata dopo ruota nello stesso turno (segnalazione n. 65, 10/11/2026).
// `riavvio`: il job in background da riavviare al posto di /clear, dopo un aggiornamento (#7650).
export type Rotazione = { progetto: string; compito: string; domanda?: string; traccia?: string; riavvio?: Riavvio }
export type Riavvio = { id: string; sessione: string }

// Il compito lasciato al processo nuovo vale per questo tempo: installare un rilascio può prendere due minuti.
export const RIAVVIO_SCADENZA_MS = 5 * 60_000
// Nel processo nuovo /clear aspetta che la sessione abbia finito di aprirsi.
export const ATTESA_RIPRESA_MS = 3000
// Ogni quanto si guarda la casella mentre lo script installa e riavvia.
export const CASELLA_RIAVVIO_MS = 2000

// L'id del job dalla sua cartella (CLAUDE_JOB_DIR, ~/.claude/jobs/<id>). Fuori dal background non c'è.
export function idJob(cartella: string | undefined): string | undefined {
  const id = (cartella ?? '').replace(/[\\/]+$/, '').split(/[\\/]/).pop() ?? ''
  return /^[A-Za-z0-9][\w-]*$/.test(id) ? id : undefined
}

// L'id della conversazione dal nome della trascrizione (<id>.jsonl).
export function idSessione(trascrizione: string | undefined): string | undefined {
  return /([A-Za-z0-9][\w-]*)\.jsonl$/.exec(trascrizione ?? '')?.[1]
}

export type Ripresa = { rot: Rotazione; bozza: string }

export function scriviRipresa(rot: Rotazione, bozza: string, ora: number): string {
  const { progetto, compito, domanda, traccia } = rot
  return JSON.stringify({ progetto, compito, domanda, traccia, bozza, ora })
}

// Il file scritto dal processo di prima. Vuoto, rotto, scaduto o con uno slug non valido: niente da riprendere.
export function leggiRipresa(testo: string, ora: number): Ripresa | undefined {
  try {
    const d = JSON.parse(testo) as Record<string, unknown>
    if (typeof d.ora !== 'number' || ora - d.ora > RIAVVIO_SCADENZA_MS || ora < d.ora - 60_000) return undefined
    const rot = leggiArgomenti(d)
    if (typeof rot === 'string') return undefined
    if (typeof d.domanda === 'string' && d.domanda) rot.domanda = d.domanda
    return { rot, bozza: typeof d.bozza === 'string' ? d.bozza : '' }
  } catch {
    return undefined
  }
}

// Quanto della domanda viaggia nella riga di /inizio.
export const DOMANDA_MAX = 300

// La domanda aperta alla fine del turno: quella fatta con AskUserQuestion dopo ruota, se c'è, oppure l'ultima
// riga del testo finale quando finisce con "?". Senza domanda, undefined: la rotazione riparte come sempre.
export function domandaAperta(answer: string, chiesta?: string): string | undefined {
  if (chiesta && chiesta.trim()) return chiesta.replace(/\s+/g, ' ').trim()
  const righe = answer.split('\n').map(r => r.replace(/[*_`>#]/g, '').trim()).filter(Boolean)
  const ultima = righe[righe.length - 1]
  return ultima && /\?\s*$/.test(ultima) ? ultima : undefined
}

// Il testo delle domande di una chiamata ad AskUserQuestion.
export function testoDomande(e: unknown): string {
  const q = (e as { questions?: unknown }).questions
  if (!Array.isArray(q)) return ''
  return q.map(x => (x && typeof (x as { question?: unknown }).question === 'string' ? (x as { question: string }).question : ''))
    .filter(Boolean).join(' · ')
}

export type Esito =
  | { azione: 'clear' }
  | { azione: 'attendi' }
  | { azione: 'niente' }
  | { azione: 'disarma'; motivo: string }

// Il nome del tool viene dal plugin: `rotazione` in Arturo, la copia nella config ha il suo.
export function nomeTool(plugin: string): string {
  return `mcp__${plugin}__ruota`
}

// La decisione a fine turno.
export function decidi(p: {
  armata: Rotazione | undefined
  reason: string
  agentId: string | undefined
  bozza: string
  ora: number
  ultima: number | undefined
  intervalloMs?: number // ROTAZIONE_MIN_S: tempo minimo fra due rotazioni, spento se manca
}): Esito {
  if (!p.armata) return { azione: 'niente' }
  if (p.agentId) return { azione: 'niente' } // turno di un subagent: la rotazione aspetta il turno principale
  if (p.reason !== 'answer') return { azione: 'disarma', motivo: 'turno interrotto: rotazione annullata' }
  if (p.bozza.trim() !== '') return { azione: 'attendi' }
  const intervallo = p.intervalloMs ?? MIN_INTERVALLO_MS
  if (intervallo > 0 && p.ultima !== undefined && p.ora - p.ultima < intervallo)
    return {
      azione: 'disarma',
      motivo: `due rotazioni in meno di ${Math.round(intervallo / 1000)} secondi: giro fermato`,
    }
  return { azione: 'clear' }
}

// Un controllo della casella durante l'attesa. `fermaDa` è quando la bozza ha preso il testo attuale.
export type Attesa = { bozza: string; fermaDa: number; iniziata: number }
export function vediBozza(a: Attesa, testo: string, ora: number):
  | { azione: 'clear'; bozza: string }
  | { azione: 'aspetta'; attesa: Attesa }
  | { azione: 'disarma'; motivo: string } {
  if (testo.trim() === '') return { azione: 'clear', bozza: '' }
  if (testo !== a.bozza) {
    if (ora - a.iniziata >= ATTESA_BOZZA_MAX_MS)
      return { azione: 'disarma', motivo: 'stai scrivendo da 10 minuti: rotazione annullata' }
    return { azione: 'aspetta', attesa: { ...a, bozza: testo, fermaDa: ora } }
  }
  if (ora - a.fermaDa >= BOZZA_FERMA_MS) return { azione: 'clear', bozza: testo }
  return { azione: 'aspetta', attesa: a }
}

// Vero se nella casella c'è testo che la persona ha scritto adesso. `nota` è la bozza ferma che la rotazione
// ha già visto e rimette da sola nella casella dopo /inizio: quella non ferma il /clear.
export function staScrivendo(testo: string, nota: string): boolean {
  return testo.trim() !== '' && testo !== nota
}

// Con una domanda aperta la riga porta --in-attesa: /inizio in rotazione si ferma lì e rifà la domanda.
export function argomentiInizio(r: Rotazione): string {
  const compito = r.compito.replace(/\s+/g, ' ').trim()
  const domanda = (r.domanda ?? '').replace(/\s+/g, ' ').trim().slice(0, DOMANDA_MAX)
  return `${r.progetto.trim()} -- --rotazione ${compito}${domanda ? ` --in-attesa ${domanda}` : ''}`
}

export function leggiArgomenti(e: unknown): Rotazione | string {
  const a = e as { progetto?: unknown; compito?: unknown; traccia?: unknown }
  const progetto = typeof a.progetto === 'string' ? a.progetto.trim() : ''
  const compito = typeof a.compito === 'string' ? a.compito.trim() : ''
  if (!/^[\w.-]+$/.test(progetto)) return 'progetto mancante o non valido (serve lo slug, es. "arturo")'
  if (compito === '') return 'compito mancante: scrivi il prossimo step in una frase'
  return { progetto, compito, traccia: tracciaPulita(a.traccia) }
}

// Freni fuori dal modello (#6334, 22/11/2026): un giro che riparte da solo si ferma a un tetto di giri e
// dopo due giri di fila che non lasciano niente di nuovo. Il conto riparte da zero a ogni messaggio della
// persona. ARTURO_ROTAZIONE_GIRI cambia il tetto.
export const GIRI_MAX = 10
export const VUOTI_MAX = 2

// Il conto dei giri fatti dall'ultimo messaggio della persona, con la traccia dell'ultimo giro.
export type Giri = { n: number; vuoti: number; traccia: string }

// Una traccia che non dice niente vale come vuota: il modello a volte scrive "nessuna" invece di lasciarla vuota.
export function tracciaPulita(t: unknown): string {
  const s = typeof t === 'string' ? t.replace(/\s+/g, ' ').trim() : ''
  return /^(-+|niente|nulla|nessun[ao]?( traccia)?|none|n\/?a)\.?$/i.test(s) ? '' : s
}

// Il tetto da ARTURO_ROTAZIONE_GIRI: un intero da 1 in su, altrimenti GIRI_MAX.
export function tettoGiri(valore: string | undefined): number {
  const v = (valore ?? '').trim()
  return /^\d+$/.test(v) && Number(v) >= 1 ? Number(v) : GIRI_MAX
}

// Conta il giro che ruota adesso. Un giro è vuoto se non porta una traccia o porta la stessa del giro prima.
export function contaGiro(prima: Giri | undefined, traccia: string, tetto: number):
  | { azione: 'ruota'; giri: Giri }
  | { azione: 'ferma'; giri: Giri; motivo: string } {
  const p = prima ?? { n: 0, vuoti: 0, traccia: '' }
  const vuoto = traccia === '' || traccia === p.traccia
  const giri = { n: p.n + 1, vuoti: vuoto ? p.vuoti + 1 : 0, traccia: traccia || p.traccia }
  if (giri.vuoti >= VUOTI_MAX)
    return { azione: 'ferma', giri, motivo: `${VUOTI_MAX} giri di fila senza niente di nuovo: giro fermato` }
  if (giri.n > tetto) return { azione: 'ferma', giri, motivo: `${tetto} giri di fila senza un tuo messaggio: giro fermato` }
  return { azione: 'ruota', giri }
}

export function leggiGiri(v: unknown): Giri | undefined {
  const g = v as Partial<Giri> | undefined
  if (!g || typeof g.n !== 'number' || typeof g.vuoti !== 'number') return undefined
  return { n: g.n, vuoti: g.vuoti, traccia: typeof g.traccia === 'string' ? g.traccia : '' }
}

// Il /inizio che lancia il mod passa da prompt.submit come un messaggio: non azzera il conto.
export function messaggioDellaPersona(testo: unknown): boolean {
  return typeof testo === 'string' && testo.trim() !== '' && !/^\/\S*inizio\s.*\s--\s+--rotazione\s/.test(testo.trim())
}

// Un mod cambiato a processo aperto (#7409, 9/12/2026): il processo perde il mod intero, hook e freni compresi, e
// /clear non lo ricarica. La sessione ruotata nello stesso processo partirebbe senza: un'email di prova è partita
// senza l'anteprima del suo mod di invio. Qui i nomi dei mod con un file più nuovo dell'avvio del processo.
export type FileMod = { mod: string; mtimeMs: number }
export function modCambiati(file: readonly FileMod[], avvio: number): string[] {
  return [...new Set(file.filter(f => f.mtimeMs > avvio).map(f => f.mod))].sort()
}

// I plugin installati (plugins/installed_plugins.json) aggiornati dopo l'avvio del processo.
export function pluginAggiornati(testo: string | null, avvio: number): string[] {
  if (!testo) return []
  try {
    const dati = JSON.parse(testo) as { plugins?: Record<string, unknown> }
    const out: string[] = []
    for (const [nome, voci] of Object.entries(dati.plugins ?? {})) {
      if (!Array.isArray(voci)) continue
      const quando = voci.map(v => Date.parse(String((v as { lastUpdated?: unknown }).lastUpdated ?? '')))
      if (quando.some(t => Number.isFinite(t) && t > avvio)) out.push(nome.split('@')[0] ?? nome)
    }
    return out.sort()
  } catch {
    return []
  }
}

export function testoModCambiati(nomi: readonly string[], progetto: string): string {
  return (
    `Rotazione fermata: ${nomi.join(', ')} è cambiato dopo l'avvio di questo processo. /clear non lo ricarica: ` +
    'la sessione nuova partirebbe senza i suoi hook, freni dell\'invio compresi. Non ruotare e non richiamare ' +
    `ruota: chiudi il turno dicendo alla persona di chiudere e riaprire Claude Code, poi /inizio ${progetto}.`
  )
}

// Il nome della sessione dopo una rotazione (#7409): un job in background tiene il nome della sua prima richiesta
// anche dopo molti /clear, e la riga di stato mostrava il nome di un altro lavoro su una sessione di Arturo. Il nome nuovo è il progetto con le prime parole del compito. Un nome "prova-" resta: lo legge /fine.
// Un nome che comincia già col progetto resta com'è.
export function nomeDopoRotazione(attuale: string | undefined, r: Rotazione): string | undefined {
  const slug = (s: string) => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '')
    .replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '')
  const progetto = slug(r.progetto)
  if (!progetto) return undefined
  // Senza il nome attuale non si sa se è un nome di prova: resta com'è.
  const prima = (attuale ?? '').trim().toLowerCase()
  if (!prima || prima.startsWith('prova-') || prima === progetto || prima.startsWith(`${progetto}-`)) return undefined
  const parole = slug(r.compito).split('-').filter(Boolean).slice(0, 3)
  return [progetto, ...parole].join('-').slice(0, 48).replace(/-+$/, '')
}

// Il nome attuale dalla trascrizione: l'ultima riga "custom-title" o "agent-name".
export function nomeDaTrascrizione(testo: string): string | undefined {
  let nome: string | undefined
  for (const riga of testo.split('\n')) {
    if (!riga.includes('"custom-title"') && !riga.includes('"agent-name"')) continue
    try {
      const d = JSON.parse(riga) as { type?: unknown; customTitle?: unknown; agentName?: unknown }
      const v = d.type === 'custom-title' ? d.customTitle : d.type === 'agent-name' ? d.agentName : undefined
      if (typeof v === 'string' && v.trim()) nome = v.trim()
    } catch {
      // una riga rotta non decide
    }
  }
  return nome
}

// "0", "no", "off", "spenta" spengono la rotazione; vuoto o assente la lasciano accesa.
export function spenta(valore: string | undefined): boolean {
  return valore !== undefined && /^(0|no|off|spent[ao]|false)$/i.test(valore.trim())
}
