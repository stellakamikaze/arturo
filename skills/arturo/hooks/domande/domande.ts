// Le domande di Arturo rimaste senza risposta: la lettura di `arturo domande --json` e le frasi del riquadro. Senza $.
import type { Domande } from '../../types'

export const AIUTO = 'Scrivi /domande per rispondere, /domande dopo per rivederlo fra una settimana, /domande mai per toglierlo per sempre.'

// Un JSON che non torna, o di una versione che questo mod non conosce, vale "niente da chiedere".
export function leggiDomande(testo: string): Domande | null {
  try {
    const d = JSON.parse(testo) as Partial<Domande> & { versione?: unknown }
    if (d.versione !== 1 || !Array.isArray(d.domande)) return null
    const domande = d.domande.filter(x =>
      typeof x?.id === 'string' && typeof x.titolo === 'string' && typeof x.testo === 'string' && typeof x.email === 'boolean')
    return {
      mostra: d.mostra === true && domande.length > 0,
      email: typeof d.email === 'string' ? d.email : '',
      nome: typeof d.nome === 'string' ? d.nome : '',
      domande,
    }
  } catch {
    return null
  }
}

export function invito(quante: number): string {
  return quante === 1 ? 'Arturo ha una domanda per te.' : `Arturo ha ${quante} domande per te. Bastano due minuti.`
}

// Gli argomenti di `arturo domande`: nome ed email solo con un sì, il nome solo se c'è.
export function risposta(id: string, si: boolean, dati?: { nome: string; email: string }): string[] {
  const nome = dati?.nome.trim() ?? ''
  return ['rispondi', id, si ? 'si' : 'no',
    ...(si && dati ? ['--email', dati.email.trim(), ...(nome === '' ? [] : ['--nome', nome])] : [])]
}
