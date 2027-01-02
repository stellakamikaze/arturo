# I kit: skill che si installano insieme

Un kit è un gruppo di skill che servono allo stesso lavoro, con una guida che le mette in fila. Lo installi con una frase,
"installa il kit visivo", e dopo un sì trovi tutto pronto. Oggi ce ne sono sette: visivo, testi,
ricerca, SEO e GEO, bandi, riunioni, conti di progetto.

## Il kit visivo

Serve a chi fa pagine, siti, schemi, figure e immagini. Dopo l'installazione chiedi quello che ti serve con parole tue ("mi
serve una pagina per la festa del condominio", "fammi uno schema di come funziona la caldaia") oppure scrivi `/visivo`.

| Pezzo | A cosa serve | Autore | Licenza |
|---|---|---|---|
| `/visivo` | capisce cosa ti serve, fa poche domande e segue uno di cinque percorsi: pagina nuova, pagina da sistemare, cruscotto, schema o figura, immagine | Arturo | MIT |
| [Impeccable](https://github.com/pbakaus/impeccable) | guida, rifinisce e controlla una pagina ([`impeccable.md`](impeccable.md)) | Paul Bakaus | Apache-2.0 |
| [Hallmark](https://github.com/Nutlope/hallmark) | costruisce le pagine nuove ([`hallmark.md`](hallmark.md)) | Together AI | MIT |
| [Unslop](https://github.com/heydamir/unslop) | toglie a una pagina l'aspetto generato | Damir Sokolovsky | CC BY 4.0 |
| [Taste Skill](https://github.com/Leonxlnx/taste-skill) | prova la pagina finita a cinque larghezze, premendo i pulsanti come farebbe una persona, e propone disposizioni diverse | Leon Lin e blueemi | MIT |
| `diagram-design` e `anatomy` | schemi, grafici e figure ([`diagram-design.md`](diagram-design.md)) | Cathryn Lavery, Ryan | MIT |

Foto e illustrazioni Claude non le disegna: ti scrive la richiesta da incollare in un programma che le fa.

## Il kit testi

Serve a chi scrive email, post, articoli, newsletter, proposte e candidature, o ricava un pezzo da una registrazione. Dopo
l'installazione chiedi con parole tue ("scrivimi un'email per disdire la palestra", "da questa trascrizione fai un
articolo") oppure scrivi `/testi`.

| Pezzo | A cosa serve | Autore | Licenza |
|---|---|---|---|
| `/testi` | capisce che testo ti serve, raccoglie i fatti e segue uno di quattro percorsi: email e lettere, post e articoli, proposte e candidature, dalla registrazione al testo | Arturo | MIT |
| sette guide | come sono fatti davvero una lettera formale, una newsletter, un titolo, la scheda di un prodotto, un racconto, un attacco, un testo che convince. Vengono da [italian-master](https://github.com/micheledalsanto/italian-master) | Michele Dal Santo | MIT |
| il controllo sui materiali | confronta il testo con la trascrizione o col brief, ed elenca citazioni, numeri e nomi che lì non ci sono | Arturo | MIT |

La voce è la tua: la dà la skill `humanizer`, che Arturo ha già, con `/voce` e le correzioni che hai fatto ai testi di prima.
Dove una guida e il tuo modo di scrivere non vanno d'accordo, si fa come scrivi tu.

Questo kit non scarica niente: arriva tutto con Arturo, e dal computer non esce niente.

Di italian-master Arturo prende solo le guide. La skill intera si accende su ogni testo italiano e tiene un file suo con tono
e pubblico: accanto a `humanizer` sarebbero due voci per lo stesso testo.

## Il kit ricerca

Serve a chi deve capire un argomento, controllare una notizia, scegliere fra più cose o trovare un dato nei suoi documenti. Dopo
l'installazione chiedi con parole tue ("è vero che gli italiani leggono meno di dieci anni fa?", "quale stampante mi conviene
per casa?", "in questi contratti quando si può disdire?") oppure scrivi `/ricerca`.

| Pezzo | A cosa serve | Autore | Licenza |
|---|---|---|---|
| `/ricerca` | capisce che cosa ti serve sapere e segue uno di quattro percorsi: capire un argomento, controllare se è vero, scegliere, cercare nei tuoi documenti | Arturo | MIT |
| la lettura parola per parola | apre una pagina o un PDF e dà le frasi vere da copiare, non un riassunto | Arturo | MIT |
| il controllo delle fonti | riapre ogni pagina citata in un rapporto e dice quali frasi non ci sono, quali numeri non tornano o non hanno una fonte, e quali pagine non si aprono | Arturo | MIT |

Ogni fatto che decide porta una frase copiata dalla fonte e il suo indirizzo: lo puoi ricontrollare anche tu. Il controllo trova
una citazione inventata, non una citazione vera usata male: quella la vede chi legge.

Questo kit non scarica niente. Quando cerchi, le parole vanno al motore di ricerca e ogni sito vede la visita a una sua pagina;
i tuoi documenti non vanno a nessun sito. Per controllare le fonti in PDF serve il programma `pdftotext`: senza, quelle
restano da guardare a mano.

## Il kit SEO e GEO

Serve a chi ha un sito, o lavora su quello di altri, e vuole farsi trovare su Google e nelle risposte delle IA. Si installa con
"installa il kit seogeo". Poi chiedi con parole tue ("perché il mio sito non si trova?", "conviene fare una pagina sul
restauro delle sedie?", "le visite sono calate, che cosa è successo?", "ChatGPT ci nomina?") oppure scrivi `/seogeo`.

| Pezzo | A cosa serve | Autore | Licenza |
|---|---|---|---|
| `/seogeo` | capisce che cosa ti serve e segue uno di cinque percorsi: che cosa non va, una pagina per la ricerca, un calo, farsi trovare in zona, farsi citare dalle IA | Arturo | MIT |
| la sonda | legge il sito come lo riceve un motore di ricerca e dice che cosa gli impedisce di comparire, con la prova | Arturo | MIT |
| la guida tecnica e quella sulle IA | che cosa vuol dire ogni problema e come si corregge; in parte riscritte in italiano da [marketingskills](https://github.com/coreyhaines31/marketingskills) | Corey Haines e Arturo | MIT |

Nessuno può garantire una posizione su Google, e questo kit non lo fa. La sonda non misura la velocità e non vede il testo che
arriva con JavaScript. Se un sito respinge i programmi, la sonda lo dice e la pagina si guarda nel browser.

Questo kit non scarica niente. Ogni sito controllato vede la visita alle sue pagine, e le parole cercate vanno al motore di
ricerca. I dati che scarichi da Search Console, il servizio gratuito di Google per chi ha un sito, non vanno a nessun sito.

## Il kit bandi

Serve a chi partecipa a un bando o a una gara: associazioni, imprese, professionisti, artisti, enti. Si installa con
"installa il kit bandi". Poi chiedi con parole tue ("ci sono contributi per rifare la sede?", "possiamo partecipare a questo
bando?", "dobbiamo dire che abbiamo usato l'IA?", "è tutto pronto per l'invio?") oppure scrivi `/bandi`.

| Pezzo | A cosa serve | Autore | Licenza |
|---|---|---|---|
| `/bandi` | capisce che cosa ti serve e segue uno di cinque percorsi: trovare un bando, decidere se partecipare, scrivere, dichiarare l'uso dell'IA, consegnare | Arturo | MIT |
| il controllo della consegna | prima dell'invio guarda se i file ci sono tutti, con il formato, il peso, le pagine e la firma chiesti, se i testi stanno nei limiti e se i conti tornano | Arturo | MIT |
| le regole comuni | che cosa dicono la legge, ANAC (l'autorità che vigila sugli appalti) e la Commissione europea, con la pagina ufficiale e la data | Arturo | MIT |

Comanda sempre il documento di quel bando: le regole comuni dicono che cosa cercarci dentro. Il controllo vede che una firma
digitale c'è, non se è valida o di chi è. Il kit non sostituisce un avvocato o un commercialista. Firmare, pagare e inviare
restano a te.

Questo kit non scarica niente. Le parole cercate vanno al motore di ricerca e ai portali dei bandi, che vedono la visita; i
documenti della candidatura non vanno a nessun sito. Per contare le pagine e leggere i PDF servono i programmi `pdfinfo` e
`pdftotext`, che si installano insieme: senza, quei controlli restano da fare a mano.

## Il kit riunioni

Serve a chi fa riunioni di lavoro, di associazione, di condominio o di gruppo. Si installa con "installa il kit riunioni". Poi
chiedi con parole tue ("che cosa abbiamo deciso in questa call?", "domani ho la riunione col Comune, che cosa devo chiedere?",
"scrivi il verbale dell'assemblea", "che cosa avevamo deciso sul prezzo?") oppure scrivi `/riunioni`.

| Pezzo | A cosa serve | Autore | Licenza |
|---|---|---|---|
| `/riunioni` | capisce che cosa ti serve e segue uno di quattro percorsi: decisioni e cose da fare, preparare una riunione, il verbale di un'assemblea, ritrovare che cosa si era detto | Arturo | MIT |
| il controllo del resoconto | guarda se ogni decisione e ogni cosa da fare porta una frase detta davvero, con la persona, il giorno e il minuto giusti, e segnala i pezzi della riunione da cui non viene niente | Arturo | MIT |

Dove nessuno ha preso un compito o dato una data, il resoconto dice "non detto". Il controllo trova una frase inventata, non una
frase vera capita male: quella la vede chi rilegge. Per un verbale comandano lo statuto e la legge, e il kit non sostituisce un
avvocato o un notaio.

Questo kit non scarica niente e non manda niente a nessun sito. Serve la trascrizione che fa il programma della chiamata, oppure
i tuoi appunti. Se hai solo l'audio, il programma `whisper` lo trascrive sul tuo computer: non arriva col kit, e la prima volta
scarica il suo modello.

## Il kit conti di progetto

Serve a chi tiene i soldi di un progetto, di un evento, di un lavoro in casa o di un'associazione. Si installa con "installa il kit
conti". Poi chiedi con parole tue ("fammi il budget della festa", "controlla le spese con le fatture", "quanto ci resta?",
"dobbiamo consegnare il rendiconto") oppure scrivi `/conti`.

| Pezzo | A cosa serve | Autore | Licenza |
|---|---|---|---|
| `/conti` | capisce che cosa ti serve e segue uno di quattro percorsi: fare un budget, mettere in ordine spese e fatture, dire a che punto sono i soldi, preparare un consuntivo o un rendiconto | Arturo | MIT |
| il controllo dei conti | confronta le spese col budget e con i documenti: somme sbagliate, doppioni, fatture che mancano o che nessuno ha registrato, scadenze passate, voci oltre il previsto | Arturo | MIT |
| la lettura delle fatture | ricava una riga da ogni fattura elettronica, anche firmata, e legge i fogli di Excel | Arturo | MIT |

Il tuo foglio non si tocca: il lavoro si fa su file accanto, che si aprono anche con Excel. Il controllo non sa se una spesa è ammessa da
un bando o deducibile dalle tasse, e il kit non sostituisce un commercialista. Pagare e inviare restano a te.

Questo kit non scarica niente e non manda niente a nessun sito. Per cercare il totale dentro le fatture in PDF serve il programma
`pdftotext`: senza, quelle si guardano a mano.

## I comandi

Li lancia Claude quando glielo chiedi. Se vuoi farlo tu, dal terminale:

```bash
arturo kit                   # i kit e il loro stato
arturo kit mostra visivo     # cosa arriva, da chi, cosa esce dal computer e cosa manca
arturo kit installa visivo   # lo installa, o completa un'installazione rimasta a metà
arturo kit aggiorna visivo   # porta le skill alle versioni scelte da questo Arturo
arturo kit togli visivo      # lo manda nel Cestino
```

Al posto di `visivo` va il nome del kit. Per il kit visivo serve git. Per fotografare e controllare le pagine serve Chrome, e per alcuni controlli Node.js, dalla versione 22: `mostra` dice cosa manca.

## Da sapere

- **Le versioni sono fissate.** Ogni skill del kit visivo si scarica dal suo autore alla versione che chi mantiene Arturo ha letto, scritta
  in `kit/visivo/kit.json`. Quando un Arturo nuovo ne porta un'altra, te lo dice all'avvio e aspetta il tuo sì.
- **Le tue cose restano.** Una skill con lo stesso nome che avevi già non si tocca. Un file che hai cambiato tu resta com'è,
  sia quando aggiorni sia quando togli il kit.
- **Di Taste Skill arriva il pacchetto leggero** che pubblica il suo autore, meno di un megabyte. La versione intera ne pesa
  più di cento e aggiunge un controllo che parte da solo a ogni fine turno: Arturo non la installa. Il pacchetto passa solo se
  la sua impronta è quella scritta in `kit.json`.
- **Tutto o niente.** Se la rete cade a metà non resta un kit incompleto.
- **Nessun controllo automatico in più.** Un kit non scrive in `settings.json`. Quello visivo accende il plugin `arturo-grafica`, se era
  spento, e lo spegne solo se l'aveva acceso lui.
- **Cosa esce dal computer** lo dice `mostra`, skill per skill. In breve: Impeccable scarica il suo motore da GitHub e chiede
  al suo sito versioni e stili, senza mandare niente di tuo; ciò che scegli gli arriva solo se rispondi sì alla sua domanda.

## Un kit nuovo, per chi mantiene Arturo

Una cartella in `kit/<nome>/`, senza toccare il codice: `kit.json` con skill, indirizzo, commit intero, licenza, autore e cosa
esce dal computer, e la skill d'ingresso (`SKILL.md`, coi suoi file). Per spostare una versione si legge il codice nuovo
della skill (rete, hook, permessi), poi si cambia `commit` e `versione`. Se l'autore pubblica un pacchetto zip più adatto del
repository, `archivio` ne porta indirizzo e impronta SHA-256, e `percorso` è la cartella dentro lo zip. Un materiale di altri
con una licenza che lo permette può stare dentro la cartella del kit, con `LICENSE` e `ORIGINE` accanto e una voce in `dentro`:
per portarne una versione nuova si copiano gli stessi file dal commit nuovo, se ne legge la differenza e si aggiorna `ORIGINE`.
Se usando un kit che non scarica niente qualcosa esce lo stesso dal computer, lo dice `esce` in testa a `kit.json`.
`lavoro` dice in tre parole che cosa fa il kit, uguale in `kit.json` e nell'elenco di `shared/metodo.md`: chi ha il kit
riceve all'avvio la regola che ne apre la guida per prima, con quelle parole.
Il nome della guida entra anche negli elenchi `SKILL` di `bin/telemetria.py` e `server/logica.js`, e negli `UPSTREAM` di
`bin/skill_sezioni.py` e `skills/system-audit/audit.sh`. Il banco è
`tests/test_kit.py`.
