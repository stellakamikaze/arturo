import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register, RenderInput } from 'claude-code'

import { cli } from '../dafare/register'
import { type Avanti, type Evento, parteSpenta } from '../parti'
import { AIUTO, invito, LARGHEZZA, leggiDomande, paragrafi, risposta } from './domande'

// Il riquadro sopra il prompt per chi non ha risposto a tutte le domande di Arturo (22/12/2026, #7749). Tre scelte:
// rispondi, più tardi, non mostrarlo più. La risposta si dà in un pannello, una domanda per volta, col testo intero
// scritto in bin/. Chiudere il pannello non è una risposta. Cosa è aperto e cosa resta scritto lo decide bin/domande.py.
//
// I tasti del riquadro sono lettere: una cifra premerebbe un pulsante anche a chi risponde "3" a Claude nel prompt vuoto.
const PANE = 'domande'
const vista = atom({ plugin: 'arturo', key: 'domande' } as const, null)
const passo = atom({ plugin: 'arturo', key: 'domandePasso' } as const, 'domanda')
const esito = atom({ plugin: 'arturo', key: 'domandeEsito' } as const, '')
// Col pannello aperto il riquadro ripeteva sotto le stesse domande e rubava righe: sparisce finché non si chiude.
const aperto = atom({ plugin: 'arturo', key: 'domandeAperto' } as const, false)
// Quello che la persona sta scrivendo nei due campi. Non è in $.state: ogni lettera ridisegnerebbe il pannello.
const bozza = { nome: '', email: '' }

async function carica($: EngineInterface): Promise<void> {
  const r = await cli($, ['--json'], 'domande')
  const letta = r.ok ? leggiDomande(r.stdout) : null
  await update($, vista, () => letta)
}

async function apri($: EngineInterface): Promise<void> {
  await update($, passo, () => 'domanda')
  await update($, esito, () => '')
  await carica($)
  if (((await read($, vista))?.domande.length ?? 0) === 0) return
  try {
    await $.ui.open({ id: PANE, title: 'Le domande di Arturo', focus: true, closeOnEscape: true, holdToasts: true, rows: 30 })
    await update($, aperto, () => true)
  } catch {
    // Senza una superficie (claude -p) il pannello non si apre.
  }
}

async function chiudi($: EngineInterface): Promise<void> {
  await $.ui.close({ id: PANE }).catch(() => undefined)
}

// Più tardi e non mostrarlo più: il riquadro sparisce solo se la scelta è scritta, altrimenti la persona lo rivedrebbe
// senza sapere perché.
async function rimanda($: EngineInterface, scelta: 'dopo' | 'mai'): Promise<string> {
  const r = await cli($, [scelta], 'domande')
  if (!r.ok) return r.testo
  await update($, vista, v => (v === null ? v : { ...v, mostra: false }))
  await chiudi($)
  return r.stdout.trim()
}

async function rispondi($: EngineInterface, id: string, si: boolean, dati?: { nome: string; email: string }): Promise<void> {
  const r = await cli($, risposta(id, si, dati), 'domande')
  await update($, esito, () => (r.ok ? '' : r.testo))
  if (!r.ok) return
  await update($, passo, () => 'domanda')
  await carica($)
  if (((await read($, vista))?.domande.length ?? 0) > 0) return
  await chiudi($)
  $.ui.toast('Grazie, non ho altre domande.')
}

async function chiediEmail($: EngineInterface): Promise<void> {
  const v = await read($, vista)
  bozza.nome = v?.nome ?? ''
  bozza.email = v?.email ?? ''
  await update($, esito, () => '')
  await update($, passo, () => 'email')
}

export async function avvio($: EngineInterface, e: Evento<'session.start'>, next: Avanti<'session.start'>) {
  if (await parteSpenta($, 'domande')) return next(e)
  await $.command.register({
    name: 'domande',
    description: 'Risponde alle domande di Arturo rimaste aperte, o toglie il riquadro',
    argumentHint: '[dopo | mai | mostra]',
  })
  $.clock.after(1_000, () => void carica($).catch(() => undefined))
  return next(e)
}

// Claude può aver scritto una risposta nel turno: si rilegge solo col riquadro acceso.
export async function fineTurno($: EngineInterface, e: Evento<'turn.complete'>, next: Avanti<'turn.complete'>) {
  if (await parteSpenta($, 'domande')) return next(e)
  const r = await next(e)
  if (e.agentId === undefined && (await read($, vista))?.mostra) await carica($).catch(() => undefined)
  return r
}

// Dopo /clear e /resume $.state è vuoto e session.start non riparte, come in dafare.
export async function fineSessione($: EngineInterface, e: Evento<'session.end'>, next: Avanti<'session.end'>) {
  if (await parteSpenta($, 'domande')) return next(e)
  const r = await next(e)
  if (e.reason === 'clear' || e.reason === 'resume') $.clock.after(1_000, () => void carica($).catch(() => undefined))
  return r
}

// Il riquadro, o null se non c'è niente da mostrare. La fascia sopra il prompt è una per mod: la registra dafare, che
// chiede prima qui.
export async function riquadro($: EngineInterface, e: RenderInput<'AbovePrompt'>) {
  if (await parteSpenta($, 'domande')) return null
  const v = await read($, vista)
  if (e.props.hasSurvey || !v?.mostra || (await read($, aperto))) return null
  const { Box, Text, Button } = $.ui.resolve(e)
  // Una fascia bassa taglia il fondo: lì restano le domande e i pulsanti.
  const basso = e.props.maxRows < 12
  const scegli = async (scelta: 'dopo' | 'mai') => $.ui.toast(await rimanda($, scelta))
  return (
    <Box flexDirection="column" gap={basso ? 0 : 1} borderStyle="round" paddingX={2} width={Math.min(LARGHEZZA + 6, e.props.bodyColumns)}>
      <Box flexDirection="column">
        <Text bold wrap="wrap">{invito(v.domande.length)}</Text>
        <Text dimColor wrap="wrap">{v.domande.map(d => d.titolo).join(' · ')}</Text>
      </Box>
      <Box columnGap={2} flexWrap="wrap">
        <Button key="rispondi" hotkey="r" variant="primary" label="rispondi" onPress={() => apri($)} />
        <Button key="dopo" hotkey="t" label="più tardi" onPress={() => scegli('dopo')} />
        <Button key="mai" hotkey="n" label="non mostrarlo più" onPress={() => scegli('mai')} />
      </Box>
      {e.surface === 'terminal' && !basso ? (
        <Box flexDirection="column">
          {AIUTO.map(([comando, cosa]) => (
            <Box gap={1}>
              <Box width={14}><Text>{comando}</Text></Box>
              <Text dimColor wrap="wrap">{cosa}</Text>
            </Box>
          ))}
        </Box>
      ) : null}
    </Box>
  )
}

export const register: Register = on => {
  on('command.run', { command: 'domande' }, async ($, e, next) => {
    if (await parteSpenta($, 'domande')) return next(e)
    const arg = e.args.trim()
    if (arg === 'dopo' || arg === 'mai') return { text: await rimanda($, arg) }
    if (arg === 'mostra') {
      const r = await cli($, ['mostra'], 'domande')
      await carica($)
      return { text: r.ok ? 'Il riquadro torna, se c\'è una domanda aperta.' : r.testo }
    }
    await apri($)
    const v = await read($, vista)
    if (v === null) return { text: 'Non riesco a leggere le domande: scrivi /diagnosi.' }
    return { text: v.domande.length === 0 ? 'Nessuna domanda aspetta una risposta.' : `${invito(v.domande.length)} Rispondi nel pannello. Esc lo chiude, e non vale come risposta.` }
  })

  // Esc, il pulsante di chiusura e chiudi() passano tutti di qui.
  on('ui.close', { id: PANE }, async ($, e, next) => {
    const r = await next(e)
    await update($, aperto, () => false)
    return r
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e, next) => {
    if (await parteSpenta($, 'domande')) return next(e)
    const { Box, Text, Button, Input } = $.ui.resolve(e)
    const v = await read($, vista)
    const d = v?.domande[0]
    const problema = await read($, esito)
    const scrive = (await read($, passo)) === 'email'
    if (!d) return <Box paddingX={1}><Text>Nessuna domanda aspetta una risposta.</Text></Box>
    const resto = (v?.domande.length ?? 1) - 1
    const manda = async () => {
      if (bozza.email.trim() === '') return update($, esito, () => 'Manca l\'email: con Tab passi al campo sotto.')
      return rispondi($, d.id, true, { ...bozza })
    }
    return (
      <Box flexDirection="column" gap={1} paddingX={1} paddingY={1} width={Math.min(LARGHEZZA + 2, e.props.bodyColumns)}>
        <Box flexDirection="column">
          <Text bold wrap="wrap">{d.titolo}</Text>
          {resto > 0 ? <Text dimColor>{resto === 1 ? 'Dopo questa ce n\'è un\'altra.' : `Dopo questa ce ne sono altre ${resto}.`}</Text> : null}
        </Box>
        {paragrafi(d.testo).map(x => <Text bold={x.chiede} wrap="wrap">{x.testo}</Text>)}
        {scrive ? (
          <Box flexDirection="column">
            <Input key="nome" label="Nome, se vuoi" autoFocus value={bozza.nome} submitLabel="manda"
              onInput={x => { bozza.nome = x }} onSubmit={x => { bozza.nome = x; void manda() }} />
            <Input key="email" label="Email" value={bozza.email} submitLabel="manda"
              onInput={x => { bozza.email = x }} onSubmit={x => { bozza.email = x; void manda() }} />
          </Box>
        ) : null}
        {problema === '' ? null : <Text color="error" wrap="wrap">{problema}</Text>}
        {scrive ? (
          <Box gap={2}>
            <Button key="manda" variant="primary" label="manda" onPress={manda} />
            <Button key="indietro" label="indietro" onPress={() => update($, passo, () => 'domanda')} />
          </Box>
        ) : (
          <Box gap={2}>
            <Button key="si" hotkey="s" label="sì" onPress={() => (d.email ? chiediEmail($) : rispondi($, d.id, true))} />
            <Button key="no" hotkey="n" label="no" onPress={() => rispondi($, d.id, false)} />
            <Button key="chiudi" hotkey="t" label="più tardi" onPress={() => rimanda($, 'dopo').then(t => $.ui.toast(t))} />
          </Box>
        )}
      </Box>
    )
  })
}
