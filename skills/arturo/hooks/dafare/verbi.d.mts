// I tipi di verbi.mjs, che resta JavaScript puro perché lo carica anche il banco con node.
type Riga = { id: number; titolo: string; stato: string; motivo: string | null; chi: string; quando: string }
type Voce = { tasto: string; etichetta: string; argv: (t: Riga) => string[]; inverso: (t: Riga) => string[] }

export const GIRO_CHI: string[]
export function prossimoChi(chi: string): string
export function titolo(t: Riga): string
export const VERBI: Record<'fatto' | 'ferma' | 'riprendi' | 'chi' | 'avvicina' | 'allontana', Voce>
