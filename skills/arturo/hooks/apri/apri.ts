// Logica pura, provata da tests/apri.test.ts.
// "Aprimi quel link" costa un turno intero del modello. /apri apre su questo computer l'ultimo link
// o file citato nelle risposte, senza turno e senza modello, con il programma predefinito.

const URL_RE = /https?:\/\/[^\s<>()`"'\]]+(?:\([^\s()]*\))?[^\s<>()`"'\].,;:!?]*/g
// Percorsi della persona: ~/…, la cartella utente del Mac o di Linux, un disco di Windows.
const PERCORSO = /(?:^|[\s(`'"])((?:~|\/(?:Users|home)|[A-Za-z]:)[\\/][^\s`'"()<>]+)/g
const PUNTI = /[.,;:!?)\]]+$/

export type Sistema = 'mac' | 'windows' | 'linux'

export function estrai(testo: string): string[] {
  const trovati: { i: number; v: string }[] = []
  for (const m of testo.matchAll(URL_RE)) trovati.push({ i: m.index ?? 0, v: m[0].replace(PUNTI, '') })
  for (const m of testo.matchAll(PERCORSO)) {
    const v = m[1] as string
    trovati.push({ i: (m.index ?? 0) + m[0].indexOf(v), v: v.replace(PUNTI, '') })
  }
  const visti = new Set<string>()
  return trovati
    .sort((a, b) => a.i - b.i)
    .map(x => x.v)
    .filter(v => (visti.has(v) ? false : (visti.add(v), true)))
}

export type Messaggio = { role: string; text?: string }

// La lista va dalla risposta più recente alla più vecchia, e dentro una risposta dall'ultimo link
// al primo. Contano solo le risposte di Claude: un link scritto dalla persona non entra.
export function scegli(messaggi: readonly Messaggio[], args: string): { voce: string | null; lista: string[] } {
  const lista: string[] = []
  for (const m of [...messaggi].reverse()) {
    if (m.role !== 'assistant' || typeof m.text !== 'string') continue
    for (const v of estrai(m.text).reverse()) if (!lista.includes(v)) lista.push(v)
    if (lista.length >= 20) break
  }
  const a = args.trim()
  if (a === '') return { voce: lista[0] ?? null, lista }
  if (/^\d+$/.test(a)) return { voce: lista[Number(a) - 1] ?? null, lista }
  return { voce: lista.find(v => v.toLowerCase().includes(a.toLowerCase())) ?? null, lista }
}

// I tipi di file che /apri apre: documenti, immagini, audio e video. Il testo che porta un percorso viene
// anche da fuori (una pagina letta, un'email, un file del repository): un programma, uno script, un
// collegamento (.app, .command, .exe, .bat, .lnk, .desktop, .fileloc, .py) o un file senza estensione,
// aperti col programma predefinito, partono. Per questo vale una lista di tipi ammessi, non di tipi
// vietati. Un altro tipo si apre a mano (revisione del 4/12/2026, /apri apre un eseguibile citato).
export const DOCUMENTI: ReadonlySet<string> = new Set([
  'pdf', 'txt', 'md', 'markdown', 'rtf', 'csv', 'tsv', 'json', 'xml', 'yaml', 'yml', 'log',
  'docx', 'xlsx', 'pptx', 'odt', 'ods', 'odp', 'key', 'pages', 'numbers', 'epub', 'html', 'htm',
  'png', 'jpg', 'jpeg', 'gif', 'webp', 'svg', 'heic', 'tif', 'tiff', 'bmp', 'avif',
  'mp3', 'wav', 'm4a', 'aac', 'flac', 'ogg', 'opus', 'mp4', 'mov', 'm4v', 'mkv', 'webm', 'avi',
])

export function locale(voce: string): boolean {
  return !/^https?:\/\//.test(voce)
}

// Il percorso da aprire: ~ diventa la cartella di casa.
export function percorso(voce: string, home: string): string {
  return locale(voce) ? voce.replace(/^~(?=[\\/])/, home) : voce
}

// L'estensione dell'ultimo nome, minuscola; '' senza punto (una cartella nascosta come .config non ne ha).
// null per un nome che Windows legge in un altro modo: due punti (flusso alternativo, file.pdf:x.exe),
// punto o spazio finale (Windows li toglie, e report.exe. diventa report.exe).
export function estensione(p: string): string | null {
  const nome = p.replace(/[\\/]+$/, '').split(/[\\/]/).pop() ?? ''
  if (nome === '' || nome.includes(':') || /[. ]$/.test(nome)) return null
  const i = nome.lastIndexOf('.')
  return i <= 0 ? '' : nome.slice(i + 1).toLowerCase()
}

// Perché un file non si apre, o null se si apre. `info` è $.fs.stat del percorso con resolve: true,
// undefined se il file non c'è. Contano il nome citato e il nome dove porta un collegamento simbolico.
export function rifiuto(voce: string, info: { kind: string; realPath?: string } | undefined): string | null {
  if (!locale(voce)) return null
  if (info === undefined) return `non lo trovo: ${voce}`
  if (info.kind !== 'file' && info.kind !== 'dir') return `non è un file né una cartella: ${voce}`
  for (const p of [voce, info.realPath].filter((x): x is string => typeof x === 'string')) {
    const ext = estensione(p)
    // Una cartella senza estensione si apre; una con estensione può essere un'app (.app, .bundle).
    const ammesso = ext !== null && (DOCUMENTI.has(ext) || (info.kind === 'dir' && ext === ''))
    if (!ammesso)
      return `/apri apre solo documenti, immagini, audio, video e cartelle, non programmi né script: ${voce}. Se ti serve, aprilo a mano`
  }
  return null
}

// Il programma predefinito del sistema: il browser per i link, l'app di solito per i file. Su Windows
// rundll32 e non cmd: cmd legge %NOME% anche fra le virgolette, e un link con %GITHUB_TOKEN% porterebbe
// il valore della variabile al sito (revisione del 4/12/2026).
export function comando(voce: string, home: string, sistema: Sistema): string[] {
  const v = percorso(voce, home)
  if (sistema === 'windows') return ['rundll32', 'url.dll,FileProtocolHandler', v]
  if (sistema === 'mac') return ['open', v]
  return ['xdg-open', v]
}

export function sistemaDa(os: string | undefined, uname: string | undefined): Sistema {
  if (os === 'Windows_NT') return 'windows'
  return (uname ?? '').trim() === 'Darwin' ? 'mac' : 'linux'
}
