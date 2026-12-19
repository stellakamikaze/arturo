// Motore finto del tool Workflow, per i banchi (19/12/2026, #7682). Fa girare uno script di Workflow con agenti
// finti e stampa su stdout, in JSON, cosa lo script ha chiesto e cosa ha restituito. Non lancia nessun agente vero.
//
//   node tests/workflow_finto.mjs SCRIPT SCENARIO.json     fa girare lo script
//   node tests/workflow_finto.mjs --comuni comuni.js       legge i blocchi comuni: vincoli, gravità, verdetti
//
// Lo scenario: { args, risposte: [{etichetta: 'regex sulla label', risposta: ...}] }. La prima voce che combacia
// risponde. Una risposta null è un agente caduto. Una risposta { getta: 'testo' } è un agente che getta un errore,
// come fa il motore vero quando il tetto di token è finito. Tre risposte si costruiscono dagli id che stanno nel prompt:
//   { scettico: { predefinito: 'confermato', per_id: {id: verdetto}, salta: [id] } }
//   { correttore: { predefinito: 'fatto', per_id: {id: esito}, salta: [id], senza_commit: [id], ramo, percorso, pr } }
//   { controllo: { predefinito: true, per_id: {id: false} } }
// Come il motore vero: lo script comincia con "export const meta = {...}" letterale puro, gira come corpo di una
// funzione async, e Date.now(), Math.random() e new Date() senza argomenti gettano un errore.
import { readFileSync } from 'node:fs'

const esci = (cosa) => { process.stdout.write(JSON.stringify(cosa)); process.exit(0) }
const argomenti = process.argv.slice(2)

if (argomenti[0] === '--comuni') {
  const testo = readFileSync(argomenti[1], 'utf8')
  const letti = new Function(`${testo}\nreturn { VINCOLI, vincoli, GRAVITA, VERDETTI, FORMA_RILIEVI }`)()
  const nomi = Object.keys(letti.VINCOLI)
  esci({
    nomi,
    righe: Object.fromEntries(nomi.map(n => [n, letti.VINCOLI[n].length])),
    testo: Object.fromEntries(nomi.map(n => [n, letti.vincoli(n)])),
    gravita: letti.GRAVITA,
    verdetti: letti.VERDETTI,
    forma: letti.FORMA_RILIEVI,
  })
}

const testo = readFileSync(argomenti[0], 'utf8').replace(/\r\n/g, '\n')
const scenario = JSON.parse(readFileSync(argomenti[1], 'utf8'))
const INIZIO = 'export const meta = '
const fine = testo.indexOf('\n}\n')
if (!testo.startsWith(`${INIZIO}{`) || fine < 0) esci({ errore_motore: 'lo script non comincia con "export const meta = {"' })
let meta
try {
  meta = new Function(`"use strict"; return (${testo.slice(INIZIO.length, fine + 2)})`)()
} catch (errore) {
  esci({ errore_motore: `meta non è un letterale puro: ${errore.message}` })
}

const chiamate = [], registro = [], fasi = []
const idNelPrompt = (prompt) => [...new Set([...prompt.matchAll(/"id": "([^"]+)"/g)].map(m => m[1]))]
const costruisci = (risposta, prompt) => {
  if (risposta && risposta.scettico) {
    const s = risposta.scettico
    return { verdetti: idNelPrompt(prompt).filter(id => !(s.salta || []).includes(id))
      .map(id => ({ id, verdetto: (s.per_id || {})[id] || s.predefinito || 'confermato', motivo: `finto: ${id}` })) }
  }
  if (risposta && risposta.correttore) {
    const c = risposta.correttore
    return {
      ramo: c.ramo || 'ramo-finto', percorso: c.percorso === undefined ? '/copia/finta' : c.percorso, pr: c.pr || '',
      esiti: idNelPrompt(prompt).filter(id => !(c.salta || []).includes(id)).map(id => {
        const esito = (c.per_id || {})[id] || c.predefinito || 'fatto'
        return { id, esito, commit: esito === 'fatto' && !(c.senza_commit || []).includes(id) ? `c0ffee-${id}` : '', motivo: `finto: ${id}` }
      }),
    }
  }
  if (risposta && risposta.controllo) {
    const c = risposta.controllo
    return { controlli: idNelPrompt(prompt).map(id => ({ id, tiene: id in (c.per_id || {}) ? c.per_id[id] : c.predefinito !== false, motivo: `finto: ${id}` })) }
  }
  return risposta
}
const agent = async (prompt, opzioni = {}) => {
  chiamate.push({ label: opzioni.label || '', phase: opzioni.phase || '', schema: !!opzioni.schema, model: opzioni.model || '',
    agentType: opzioni.agentType || '', isolation: opzioni.isolation || '', prompt })
  const voce = (scenario.risposte || []).find(r => new RegExp(r.etichetta).test(opzioni.label || ''))
  if (!voce) throw new Error(`motore finto: nessuna risposta per l'agente "${opzioni.label}"`)
  if (voce.risposta && voce.risposta.getta) throw new Error(voce.risposta.getta)
  return costruisci(voce.risposta, prompt)
}
// Come nel motore vero: uno stadio che getta lascia null al posto della voce, e la chiamata non fallisce.
const pipeline = (voci, ...stadi) => Promise.all(voci.map(async (voce, i) => {
  try {
    let esito = voce
    for (const stadio of stadi) esito = await stadio(esito, voce, i)
    return esito
  } catch (errore) {
    registro.push(`STADIO CADUTO: ${errore.message}`)
    return null
  }
}))
const parallel = (lavori) => Promise.all(lavori.map(async (lavoro) => {
  try { return await lavoro() } catch (errore) { registro.push(`LAVORO CADUTO: ${errore.message}`); return null }
}))
const vietato = (nome) => () => { throw new Error(`${nome} è vietato in uno script di Workflow: la ripresa non lo regge`) }
const DataFinta = new Proxy(Date, {
  construct(vera, dati) { if (!dati.length) vietato('new Date() senza argomenti')(); return new vera(...dati) },
  get(vera, nome) { return nome === 'now' ? vietato('Date.now()') : Reflect.get(vera, nome) },
})
const MathFinta = new Proxy(Math, { get(vera, nome) { return nome === 'random' ? vietato('Math.random()') : Reflect.get(vera, nome) } })

const Asincrona = (async () => {}).constructor
let risultato = null, errore = ''
try {
  const corpo = new Asincrona('agent', 'pipeline', 'parallel', 'phase', 'log', 'args', 'budget', 'workflow', 'Date', 'Math', testo.slice(fine + 3))
  risultato = await corpo(agent, pipeline, parallel, (titolo) => fasi.push(titolo), (riga) => registro.push(String(riga)), scenario.args,
    { total: null, spent: () => 0, remaining: () => Infinity }, vietato('workflow() dentro un workflow salvato'), DataFinta, MathFinta)
} catch (e) {
  errore = e.message
}
esci({ meta, risultato, errore, chiamate, registro, fasi })
