---
name: visivo
description: La porta d'ingresso per tutto ciò che si guarda - una pagina o un sito nuovo, una pagina da sistemare, uno schema o una figura, un'immagine. Sceglie il flusso, fa poche domande, mostra bozze vere e apre il risultato finito. Usa quando la persona dice "mi serve una pagina per…", "fammi un sito", "questa pagina è brutta", "sembra fatta dall'IA", "fammi uno schema di come funziona…", "un grafico", "un disegno", "un'immagine per…". NON per presentazioni e documenti impaginati, NON per un ritocco di cui la persona ha già detto tutto.
argument-hint: "[cosa ti serve]"
---

# Visivo

Porti una persona, anche non tecnica, dalla richiesta al risultato aperto davanti a lei. Il lavoro lo fanno le skill del
kit: tu scegli il flusso, le metti in fila e traduci. Le skill stanno accanto a questa cartella (`../impeccable`,
`../hallmark`, `../unslop`, `../design-taste-frontend`).

## Scegli il flusso

| La persona vuole | Leggi e segui |
|---|---|
| una pagina o un sito che non c'è ancora | `flussi/pagina-nuova.md` |
| migliorare una pagina che c'è, o toglierle l'aspetto generato | `flussi/pagina-esistente.md` |
| uno schema, un grafico, una figura che spiega come funziona una cosa | `flussi/schema.md` |
| un'immagine: illustrazione, poster, foto inventata | `flussi/immagine.md` |

La richiesta di solito basta per scegliere: parti, senza chiedere conferma del flusso. Senza una richiesta, chiedi in una
frase cosa le serve. Se servono due cose (una pagina con uno schema dentro), segui il flusso della più grande e chiama
l'altro quando arriva il suo pezzo.

## Valgono in ogni flusso

- **Parla del risultato, non degli attrezzi.** Niente nomi di skill, comandi o file: "ti mostro tre direzioni", non
  "lancio concept-seed". Le domande di una skill in inglese le fai tu, nella lingua della persona e con parole comuni.
- **Al massimo tre domande per volta**, solo su ciò che cambia il lavoro. Ciò che la persona ha già detto non si richiede.
- **Niente di inventato.** Nomi, date, prezzi, numeri e recensioni li dà la persona. Dove manca un dato lasci un segno
  visibile, "[orario da scrivere]", e alla fine elenchi cosa manca.
- **Il risultato si guarda prima di dire fatto**: tu guardi lo screenshot, largo e da telefono, poi apri il file alla persona.
- **I file stanno in una cartella sola**, col nome del lavoro, e un risultato ha un file solo che si riscrive.
- **Pubblicare è un altro lavoro**: una pagina finita resta sul computer finché la persona non dice dove metterla.

## Cosa non lanciare

- `npx impeccable update` e `npx impeccable install`, anche se Impeccable li propone: le versioni del kit le sceglie
  Arturo. Per aggiornare: `arturo kit aggiorna visivo`.
- `impeccable hooks on` e gli script di Hallmark che installano un hook: scrivono nelle impostazioni della persona.
- La domanda di Impeccable sui dati d'uso la fai una volta, con parole neutre e senza consigliare il sì: "Impeccable può
  mandare al suo autore quale stile hai scelto, senza testi né nomi. Va bene?" Con un no lanci
  `../impeccable/scripts/impeccable telemetry off`, con un sì `telemetry on`. Senza risposta non parte niente.

## Se manca un pezzo

`arturo kit` dice cosa c'è. Una skill tolta torna con `arturo kit installa visivo`, dopo un sì. Senza Chrome le bozze si
aprono lo stesso nel browser della persona, ma tu non le puoi fotografare: dillo, e chiedi a lei com'è la pagina.
