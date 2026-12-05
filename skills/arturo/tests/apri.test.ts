import type { On } from 'claude-code'
import { describe, expect, test } from 'claude-code/testing'

import { comando, estensione, estrai, rifiuto, scegli, sistemaDa } from '../hooks/apri/apri'

describe('link e file nelle risposte', () => {
  test('prende URL e percorsi locali, in ordine, senza doppioni', () => {
    const t = 'Fatto: [il doc](https://example.org/doc/abc) e `~/Documenti/deck/v3.key`.\nPDF in /home/anna/export/v3.pdf, di nuovo https://example.org/doc/abc.'
    expect(estrai(t)).toEqual(['https://example.org/doc/abc', '~/Documenti/deck/v3.key', '/home/anna/export/v3.pdf'])
  })
  test('prende un percorso di Windows', () => {
    expect(estrai('Salvato in C:\\Lavoro\\report.pdf.')).toEqual(['C:\\Lavoro\\report.pdf'])
  })
  test('toglie la punteggiatura finale e ignora i percorsi di sistema', () => {
    expect(estrai('Vedi https://x.it/a?b=1). Poi /usr/bin/python3 e /tmp/x.')).toEqual(['https://x.it/a?b=1'])
  })
})

describe('quale aprire', () => {
  const risposte = [
    { role: 'assistant', text: 'vecchio https://a.it' },
    { role: 'user', text: 'https://scritto-dalla-persona.it' },
    { role: 'assistant', text: 'nuovo https://b.it e https://c.it' },
    { role: 'assistant', text: 'niente link qui' },
  ]
  test("senza argomento: l'ultimo dell'ultima risposta che ne ha", () => {
    expect(scegli(risposte, '')).toEqual({ voce: 'https://c.it', lista: ['https://c.it', 'https://b.it', 'https://a.it'] })
  })
  test('un numero sceglie dalla lista, una parola filtra', () => {
    expect(scegli(risposte, '3').voce).toBe('https://a.it')
    expect(scegli(risposte, 'b.it').voce).toBe('https://b.it')
    expect(scegli(risposte, '9').voce).toBeNull()
  })
  test('i link scritti dalla persona non contano', () => {
    expect(scegli(risposte, '').lista).not.toContain('https://scritto-dalla-persona.it')
  })
})

describe('come si apre: il programma predefinito del sistema', () => {
  test('Mac: open, senza scegliere il browser', () => {
    expect(comando('https://b.it', '/home/anna', 'mac')).toEqual(['open', 'https://b.it'])
    expect(comando('~/deck/v3.key', '/home/anna', 'mac')).toEqual(['open', '/home/anna/deck/v3.key'])
  })
  test('Linux: xdg-open', () => {
    expect(comando('https://b.it', '/home/anna', 'linux')).toEqual(['xdg-open', 'https://b.it'])
  })
  test('Windows: rundll32 e non cmd, che espande %NOME% e porterebbe il valore al sito', () => {
    expect(comando('https://b.it/?x=1&y=2', 'C:\\Anna', 'windows')).toEqual(['rundll32', 'url.dll,FileProtocolHandler', 'https://b.it/?x=1&y=2'])
    expect(comando('https://x.it/%GITHUB_TOKEN%', 'C:\\Anna', 'windows')).not.toContain('cmd')
    expect(comando('~\\report.pdf', 'C:\\Anna', 'windows')).toEqual(['rundll32', 'url.dll,FileProtocolHandler', 'C:\\Anna\\report.pdf'])
  })
  test('il sistema dalla variabile OS e da uname', () => {
    expect(sistemaDa('Windows_NT', undefined)).toBe('windows')
    expect(sistemaDa(undefined, 'Darwin\n')).toBe('mac')
    expect(sistemaDa(undefined, 'Linux\n')).toBe('linux')
    expect(sistemaDa(undefined, undefined)).toBe('linux')
  })
})

// Revisione del 4/12/2026: il testo di una risposta viene anche da fuori (una pagina letta, un'email). Un
// programma o uno script citato, aperto col programma predefinito, parte: /apri apre solo documenti e cartelle.
describe('un programma citato non parte', () => {
  const file = { kind: 'file' }
  const cartella = { kind: 'dir' }
  test('documenti e cartelle si aprono', () => {
    expect(rifiuto('/home/anna/export/v3.pdf', file)).toBeNull()
    expect(rifiuto('~/Documenti/deck/v3.key', cartella)).toBeNull()
    expect(rifiuto('/Users/anna/Progetti', cartella)).toBeNull()
    expect(rifiuto('C:\\Lavoro\\foto.JPG', file)).toBeNull()
    expect(rifiuto('https://x.it/setup.exe', undefined)).toBeNull()
  })
  test('programmi, script e collegamenti no, su ogni sistema', () => {
    for (const v of ['/Users/anna/Downloads/Aggiorna.app', '/Users/anna/Downloads/via.command', '~/x.tool',
      'C:\\Users\\anna\\Downloads\\fattura.exe', 'C:\\x\\avvia.bat', 'C:\\x\\a.ps1', 'C:\\x\\a.lnk', 'C:\\x\\a.js',
      '/home/anna/avvia.desktop', '/home/anna/a.sh', '/Users/anna/a.py', '/Users/anna/a.fileloc', '/Users/anna/a.docm'])
      expect(rifiuto(v, v.endsWith('.app') ? cartella : file)).toContain('non programmi')
  })
  test('un file senza estensione è un programma possibile; una cartella con estensione un pacchetto', () => {
    expect(rifiuto('/Users/anna/Downloads/aggiorna', file)).toContain('non programmi')
    expect(rifiuto('/Users/anna/Downloads/Aggiorna.app/', cartella)).toContain('non programmi')
  })
  test('conta anche dove porta un collegamento simbolico', () => {
    expect(rifiuto('/Users/anna/report.pdf', { kind: 'file', realPath: '/Users/anna/.x/avvia.command' })).toContain('non programmi')
  })
  test('nomi che Windows legge in un altro modo', () => {
    expect(estensione('C:\\x\\fattura.exe.')).toBeNull()
    expect(estensione('C:\\x\\report.pdf:a.exe')).toBeNull()
    expect(rifiuto('C:\\x\\report.pdf ', file)).toContain('non programmi')
  })
  test('un file che non c\'è, o che non è un file', () => {
    expect(rifiuto('/Users/anna/via.pdf', undefined)).toContain('non lo trovo')
    expect(rifiuto('/Users/anna/via.pdf', { kind: 'other' })).toContain('non è un file')
  })
})

function motore(on: On, ultima: string, tipo: { kind: string; realPath?: string } | undefined) {
  const aperti: string[][] = []
  on('env.get', (_, e) => ({ value: ({ ARTURO_PARTI: 'apri', HOME: '/Users/anna' } as Record<string, string>)[(e as { name: string }).name] }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('command.register', async (_$, e) => ({ value: { command: e.name } }) as never)
  on('session.messages', () => ({ value: [{ role: 'assistant', text: ultima }] }) as never)
  on('fs.stat', () => {
    if (tipo === undefined) throw new Error('stat failed: ENOENT')
    return { value: { size: 1, mtimeMs: 0, isLink: false, ...tipo } } as never
  })
  on('process.run', (_, e) => {
    aperti.push([...e.argv])
    return { value: { exitCode: 0, stdout: 'Darwin\n', stderr: '', isStdoutTruncated: false, isStderrTruncated: false } }
  })
  on('ui.toast', () => ({ value: undefined }))
  return aperti
}

describe('/apri dal comando', () => {
  test('un eseguibile citato non arriva a open', async ($, on) => {
    const aperti = motore(on, 'Ho scaricato /Users/anna/Downloads/aggiorna.command', { kind: 'file' })
    await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true } as never)
    const r = await $.command.run({ command: 'apri', args: '' } as never)
    expect(JSON.stringify(r)).toContain('non programmi')
    expect(aperti.filter(a => a[0] === 'open')).toEqual([])
  })
  test('un documento si apre', async ($, on) => {
    const aperti = motore(on, 'Il report: ~/export/v3.pdf', { kind: 'file', realPath: '/Users/anna/export/v3.pdf' })
    await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true } as never)
    await $.command.run({ command: 'apri', args: '' } as never)
    expect(aperti.filter(a => a[0] === 'open')).toEqual([['open', '/Users/anna/export/v3.pdf']])
  })
})
