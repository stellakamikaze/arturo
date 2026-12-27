# Che cosa vuol dire, e come si corregge

L'ordine: la pagina si trova, si legge, si capisce, merita. Prima i rossi del gradino più basso.

## Le righe della sonda

| Riga | Che cosa vuol dire | Correzione |
|---|---|---|
| `noindex` | la pagina chiede a Google di non mostrarla | si toglie dal sistema del sito, o dall'intestazione `X-Robots-Tag` del server |
| robots.txt vieta la home | i robot nominati non entrano | si cambia quella regola; per i robot delle IA può essere una scelta |
| robots.txt risponde 5xx | finché dura, Google può smettere di passare | si aggiusta il server; un file assente invece va bene |
| risponde 404 o 5xx | la pagina non c'è, o il server cade | si ripristina, o si rinvia (301) alla pagina equivalente. Mai tutto alla home |
| una pagina inventata risponde 200 | le pagine che non esistono sembrano vere | il server deve rispondere 404 |
| canonical verso un'altra pagina | la pagina dice "la versione buona è quella": Google di solito mostra l'altra | punta a sé stessa, salvo doppioni veri |
| `nosnippet` | niente riassunto sotto il titolo, niente risposte IA | si toglie, se non è voluto |
| più rinvii in fila | chi arriva aspetta, e ogni passaggio si può rompere | un rinvio solo, diretto |
| http, o con e senza www | lo stesso sito a due indirizzi | uno solo, l'altro ci porta |
| titolo o descrizione uguali | le pagine si confondono fra loro | uno per pagina |
| H1 assente | la pagina non dice in grande di che cosa parla | un titolo visibile, coerente con quello della scheda del browser |
| poche parole nell'HTML | il testo sta nelle immagini o arriva con JavaScript | aprila nel browser: se lì il testo c'è, "Controllo URL" dice se lo vede anche Google |
| sitemap con un errore | l'elenco delle pagine non si legge | si rigenera dal sistema del sito. Un sito di poche pagine vive anche senza |
| JSON-LD con un errore | i dati strutturati si ignorano | si corregge la sintassi |
| viewport assente | sul telefono il sito è minuscolo | va aggiunto al modello delle pagine |
| immagini senza `alt` | chi non vede non sa che cosa c'è, e Google nemmeno | una descrizione per le immagini che dicono qualcosa; vuoto per i decori |

`noindex` e il divieto in robots.txt non si usano insieme: una pagina vietata non viene riletta, quindi il suo `noindex` non si vede.
Per togliere una pagina dalla ricerca si lascia entrare Google e si mette `noindex`.

## Titolo e descrizione

- Il titolo comincia con ciò che la persona cerca, poi il motivo per aprire, il nome in fondo. Circa 50-60 caratteri: Google taglia
  per larghezza, quindi ciò che conta sta all'inizio.
- La descrizione non fa salire. Fa aprire: dice che cosa si trova, con un fatto concreto. Circa 150 caratteri.
- Se Google mostra un titolo diverso, quello della pagina è troppo lungo, generico o lontano dal contenuto.
- Un anno nel titolo solo se il contenuto è stato rivisto quell'anno. La data di aggiornamento cambia quando cambia il testo.

## Link interni

- Una pagina che conta riceve link dal testo di altre pagine, non solo dal menu, e sta al massimo a tre clic dalla home.
- Il testo del link dice dove porta: "il listino del restauro", non "clicca qui".

## Dati strutturati

Un blocco di codice (JSON-LD) che ripete in forma ordinata ciò che la pagina già mostra. Può dare un risultato più ricco: prezzo,
data, stelle. Non fa salire, e alle risposte IA di Google non serve.

- Solo per ciò che si vede nella pagina. Voti e recensioni inventati sono una violazione.
- Di solito bastano `Organization` o `Person` per dire chi è, `LocalBusiness` per un'attività con una sede, `Article` con autore e
  date, `Product` con il prezzo, `Event`, `BreadcrumbList`.
- Prima di proporre un tipo, guarda se dà ancora qualcosa:
  https://developers.google.com/search/docs/appearance/structured-data/search-gallery. Le domande frequenti (FAQ), per esempio, Google non
  le mostra più dal 7 maggio 2026.
- Può arrivare con JavaScript, e allora la sonda non lo vede: si prova su https://search.google.com/test/rich-results.

## Più lingue

- Ogni versione ha il suo indirizzo ed elenca tutte le altre e sé stessa (`hreflang`). Se il rinvio non è reciproco, si ignora.
- I codici sono lingua e, se serve, Paese: `it`, `en-GB`. Mai il Paese da solo.
- Il canonical resta nella stessa lingua. Tradurre solo il menu non basta.

## Velocità

Tre misure, sui visitatori veri: la parte principale compare entro 2,5 secondi (LCP), la pagina risponde a un tocco entro 200
millesimi (INP), niente si sposta mentre si legge (CLS sotto 0,1): https://web.dev/articles/vitals. Le cause più comuni sono foto troppo
pesanti, troppi plugin e un server lento. Si misura su pagespeed.web.dev.
