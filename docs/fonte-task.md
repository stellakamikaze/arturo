# La fonte dei task fuori da Arturo

Arturo tiene i todo in `~/.claude/data/todo/`. Se li tieni già in un altro strumento (un database, un
tracker, un foglio), Arturo può leggerli e scriverli lì, senza cambiare `/inizio` e `/fine`.

## Il modo semplice: chiedilo ad Arturo

Di' "collega i miei todo a Notion" (o ad Airtable, Trello, un foglio). Arturo legge come risponde oggi quel servizio, scrive un
adattatore corto in `~/.claude/personale/fonti/` e ti mostra tre todo veri prima di scrivere qualunque cosa. La guida che segue è
`$ARTURO_CODICE/shared/collega-database.md`. Da terminale sono gli stessi passi:

| Comando | Cosa fa |
|---|---|
| `arturo collega` | dice dove stanno i todo adesso |
| `arturo collega chiave NOME` | chiede la chiave del servizio e la mette nel portachiavi del sistema |
| `arturo collega prova FILE` | legge e mostra tre todo, senza scrivere |
| `arturo collega collauda FILE` | aggiunge una riga di prova, la cambia, la ferma e la chiude, rileggendo ogni volta |
| `arturo collega accendi FILE` | da qui i todo stanno nel database; rifiuta senza un collaudo riuscito negli ultimi 7 giorni |
| `arturo collega porta [--prova]` | copia nel database i todo aperti di questo computer |
| `arturo collega spegni` | i todo tornano quelli di questo computer; il database non cambia |

L'adattatore è un file Python con `leggi()`, `aggiungi(campi)` e `cambia(chiave, campi)`. Ai verbi qui sotto risponde il ponte,
`bin/fonte_ponte.py`, che tiene una copia del database in `~/.claude/data/todo/fonti/<nome>/`: lì stanno i numeri dei todo e ciò che
il database non ha, come le note. Per i campi che il database ha, vince lui. I numeri valgono su un computer solo.

`accendi` scrive in `~/.claude/arturo/fonte-task.local` la riga `adattatore = <file>` e il nome dello strumento.

## Con un programma tuo

Se hai già un programma che risponde ai verbi di questa pagina, scrivi in `~/.claude/arturo/fonte-task.local` una riga:

```
comando = python3 ~/.claude/personale/mia_fonte.py
```

Per provarlo prima: `arturo collega collauda --comando "python3 ~/.claude/personale/mia_fonte.py"`. `accendi`, con lo stesso
`--comando`, scrive la riga al posto tuo.

Da quel momento `arturo todo <argomenti>` lancia il tuo programma con gli stessi argomenti, senza shell,
e restituisce la sua uscita e il suo codice. Nei percorsi usa le barre dritte (`/`), anche su Windows.
Con una seconda riga, `nome = Notion`, Arturo e Volta chiamano il tuo strumento per nome: "I task vanno in: Notion".
Il file è tuo: gli aggiornamenti di Arturo non lo toccano. Per tornare all'archivio di Arturo, toglilo.
La pagina `arturo web` legge solo l'archivio di Arturo: con una fonte esterna non parte e rimanda a `/dafare`.
Arturo lo cerca sempre lì, nella tua cartella di casa, anche se lanci Arturo da un'altra cartella: un banco con una casa di prova non trova la tua fonte e non scrive sul tuo strumento.

Il file lo legge un punto solo, `fonte_locale()` di `bin/todo_store.py`: lo usano `arturo todo`, `/inizio`,
`/fine`, `arturo contesto`, `arturo sessione`, la pagina `arturo web` e il ponte dei task di `/monitor`.
La cartella è quella di Claude Code: `CLAUDE_CONFIG_DIR` se l'hai impostata, altrimenti `~/.claude`.
`ARTURO_HOME` e la cartella del codice di Arturo non contano. Se scrivi un file `fonte-task.local` accanto
al codice, Arturo lo ignora. Il vecchio posto, `$ARTURO_CODICE/bin/fonte-task.local`, vale finché manca quello
nuovo. Un file senza una riga `comando` o `adattatore` vale come nessun file: i todo restano nell'archivio di Arturo.

## La scelta fatta in Volta

Al primo "Nuovo progetto" Volta chiede dove tieni le cose da fare, una volta sola per tutti i progetti. La risposta sta in
`~/.claude/data/todo/dove.json` e si legge con `arturo progetti dove`. Se scegli un database che usi già, Arturo ricorda la
descrizione e i campi che hai approvato su un esempio inventato. I todo restano sul tuo computer finché non chiedi ad Arturo
di collegare il database: parte da quella descrizione, e accende solo dopo un collaudo riuscito. Con una fonte già collegata la domanda non compare.

## Cosa deve fare il tuo programma

Riceve gli argomenti di `arturo todo` e risponde come lui. Quelli che `/inizio`, `/fine` e
`arturo contesto` usano:

| Argomenti | Cosa fa | Uscita |
|---|---|---|
| `--progetto <slug> --json [--tutti]` | i todo aperti del progetto | il JSON qui sotto |
| `aggiungi "<titolo>" --progetto <slug> [--chi …] [--priorita …]` | un todo nuovo | `#<numero>` del todo |
| `fatto <numero>` | chiude un todo | una riga di conferma |
| `ferma <numero> "<motivo>"`, `nota <numero> "<testo>"`, `modifica <numero> …` | cambia un todo | una riga di conferma |

I verbi qui sotto sono facoltativi: se il tuo programma non li conosce, esce con 2 e Arturo prosegue senza.

| Argomenti | Cosa fa | Uscita |
|---|---|---|
| `aggiungi "<titolo>" … --dopo N[,M]` | il todo nuovo aspetta i todo N e M | `#<numero>` del todo |
| `stato [--progetto <slug>] ["<riga>"]` | senza riga legge, con la riga scrive a che punto è il progetto | la riga |
| `catalogo --json` | tutti i progetti che il tuo strumento conosce, anche senza todo aperti | il JSON qui sotto |
| `aggiungi "<titolo>" … --chiave <hash>` | il todo nuovo porta l'impronta di /monitor (8 cifre esadecimali); se un todo l'ha già, anche chiuso, non ne crea un altro, e su quello aperto lascia la nota "di nuovo il G/M/AAAA" | `#<numero>` del todo nuovo, oppure `Già presente #<numero>` con exit 0 |
| `chiavi --json` | le impronte dei todo, aperti e chiusi | `{"chiavi": [{"chiave": "1a2b3c4d", "id": 12, "stato": "fatto"}]}` |
| `chiudi --chiave <hash> [--motivo "<testo>"]` | chiude il todo aperto con quell'impronta | `Chiuso #<numero>`, oppure `Nessun todo aperto` con exit 0 |
| `decisioni [--n 10] --json` | i todo della persona da decidere, scaduti prima | `{"data": "2026-12-15", "voci": [{"id": 12, "progetto": "sito", "motivo": "fermo", "ultima": "2026-10-20", "scadenza": "", "titolo": "…"}]}` |

### Le proposte restano in Arturo

Dal 26/12/2026 ciò che la persona non ha chiesto nasce come proposta, non come todo: `arturo todo proponi`, `proposte`,
`accetta`, `rifiuta`, `generi`. Questi verbi non arrivano al tuo programma: Arturo tiene le proposte in
`~/.claude/data/todo/proposte.jsonl` e ti manda solo quelle accettate, con `aggiungi "<titolo>" --progetto … --chi …` e,
se c'è una nota, `nota <numero> "<testo>"`. Se il tuo programma non risponde, la proposta resta in attesa.

### Due regole per chi crea todo da solo

Valgono per /monitor, per un ponte personale e per ogni script che chiama `aggiungi` senza una persona
davanti (#7364, 8/12/2026). Senza queste regole la lista cresce di un todo al giorno per la stessa cosa.

1. **Un filo, un todo.** La chiave nasce da un ID stabile della fonte, senza data: il thread, la pagina,
   il workflow. Lo stesso evento il giorno dopo ha la stessa chiave, e diventa una nota sul todo aperto.
2. **Chi apre, chiude.** La fonte che apre un todo sa anche quando la cosa è finita (la CI torna verde,
   il bando chiude, la segnalazione ha risposta) e lancia `chiudi --chiave <hash>`.

Il freno sui titoli quasi uguali vale anche con una chiave nuova: `aggiungi` esce 4 col numero del todo
aperto, e chi crea aggiunge una nota a quello.

`catalogo` serve a `arturo progetti`, l'elenco che la finestra di Arturo mostra a sinistra
([volta.md](volta.md)). Arturo lo unisce ai progetti che ha già su disco: cartelle, handoff,
righe di stato. Non scrive niente nel tuo strumento.

```json
{"progetti": [
  {"slug": "sito", "titolo": "Sito nuovo", "categoria": "Clienti", "alias": ["sito-2026"]}
]}
```

`slug` è il nome del progetto per `/inizio`. `titolo` e `categoria` sono facoltativi. `alias` elenca gli
altri nomi dello stesso progetto: se il tuo strumento lo chiama `sito` e la cartella si chiama `sito-2026`,
Arturo mostra una voce sola, col nome che ha gli handoff. Un alias che ha handoff suoi resta una voce a
parte e dal catalogo prende la categoria: è un filone che apri da solo con `/inizio`. Il programma risponde entro
10 secondi, altrimenti Arturo prosegue con l'elenco che ha su disco.

Senza `--chiave` il giro di /monitor riprova `aggiungi` senza impronta e tiene lui l'elenco dei todo
che ha creato, in `~/.claude/data/monitor/creati.jsonl`: i doppioni restano fuori lo stesso, ma solo per
i todo nati da /monitor.

`arturo progetti unisci PERDENTE VINCITORE` (bin/unisci.py) usa un verbo facoltativo in più. Se il tuo
programma non lo conosce, esce con 2 senza scrivere niente: Arturo unisce i suoi file e avvisa che i task
del perdente restano dove sono.

| Argomenti | Cosa fa | Uscita |
|---|---|---|
| `unisci <perdente> <vincitore> --prova --json` | dice cosa sposterebbe, senza scrivere | `{"task": 4, "riassunto": "…", "avvisi": []}` |
| `unisci <perdente> <vincitore> --backup <cartella> --json` | copia in `<cartella>` quello che cambia, poi porta i task del perdente al vincitore e fa del perdente un nome alternativo del vincitore | lo stesso JSON, coi conti di quello che ha fatto |

Se l'unione non si può fare (per esempio non sai dire quali task sono del perdente), esci con 2 e stampa
`{"rifiuto": "<motivo>"}`: Arturo si ferma prima di scrivere e mostra il motivo. Con 3 Arturo non scrive
niente.

Il pannello `/dafare` usa altri verbi. Se il tuo programma non li conosce, il tasto risponde con il suo
errore e non cambia niente.

| Argomenti | Cosa fa | Uscita |
|---|---|---|
| `mostra <numero> --json` | un todo, per aprire una sessione su di lui (tasto o) | JSON con almeno `titolo` e `progetto` |
| `riprendi <numero>`, `su <numero>`, `giu <numero>` | riapre, avvicina, allontana | una riga di conferma |
| `ripristina <numero> --atteso=stato=<s> [--motivo=<m>] -- <stato>` | l'annulla di fatto, ferma, riprendi | una riga di conferma |
| `modifica <numero> --chi <chi>` o `--quando <quando>` `[--atteso=<campo>=<valore>] [--annullo]` | chi lo fa, e l'annulla di su e giu | una riga di conferma |

`--atteso=<campo>=<valore>` vuol dire: scrivi solo se il campo ha ancora quel valore, altrimenti esci
con 2. Il `progetto` di `mostra` diventa il nome dopo `/inizio`: Arturo lo riduce a lettere, numeri e
trattini.

`--titolo-atteso=<testo>` su un verbo che scrive vuol dire: il todo `<numero>` deve avere ancora quel
titolo, altrimenti fermati con exit 2 e dillo.

Il JSON di `--json`:

```json
{
  "gruppi": [
    {"tipo": "io", "todo": [{"id": 12, "titolo": "Rileggere il capitolo", "stato": "da fare",
                             "priorita": "alta", "scadenza_testo": "entro venerdì"}]}
  ],
  "chiusi_todo": [{"id": 11, "titolo": "Scrivere l'indice", "stato": "fatto", "chiuso": "2026-10-30T18:00"}]
}
```

`tipo` vale `tu`, `decidi`, `io` o `fermo`. Di ogni todo servono `id` e `titolo`; gli altri campi
(`stato`, `priorita`, `scadenza_testo`, `perche`, `motivo`, `attende`) sono facoltativi. `chiusi_todo`
serve solo con `--tutti`. Anche `versione` e `avvisi` sono facoltativi: se mandi `versione`, vale `1`, e
un altro numero fa dire al pannello che va aggiornato.

Il pannello `/dafare` legge anche il blocco facoltativo `progetti`: un elemento per progetto con todo
aperti, dal più urgente. Se manca, il pannello lo ricava dai gruppi, con la riga dichiarata come calcolata.

```json
"progetti": [
  {"nome": "sito", "parola": "va", "riga": "La home è scritta a metà", "calcolato": false,
   "scritto": "2026-11-05T09:00", "eta_gg": 0, "vecchio": false, "aperti": 3, "scaduti": 0,
   "chiedono_te": 0, "fermi": 0, "catena": [2, 3, 4], "da_dove": {"id": 2, "motivo": "Sblocca #3"}}
]
```

`parola` vale `a rischio`, `chiede te`, `fermo` o `va`. `catena` elenca i todo legati da "dopo", dal
primo passo all'ultimo; `da_dove` è il todo da cui ripartire, o `null`. Con `--progetto <slug>` il
blocco ha solo quel progetto.

Tre campi facoltativi servono alla finestra di Arturo in Herdr ([volta.md](volta.md)): `titolo`, il nome del
progetto come lo leggono le persone ("Casa / Mutuo Torino"); `categoria`, la sezione in cui compare
("Commesse", "Personale"); `slug`, il nome per `/inizio` quando `nome` è diverso. Senza `titolo` la
finestra ricava il nome da `nome`, senza `categoria` mette tutto sotto "I tuoi progetti".

## Codici d'uscita

- `0` fatto;
- `2` uso sbagliato (argomenti, numero inesistente, titolo atteso diverso);
- `3` fonte giù, oppure esito incerto (per esempio un timeout dopo l'invio: il todo può esistere).

Con `3` in lettura, `arturo contesto` mostra i task della tabella dell'ultimo handoff con l'avviso
NON VERIFICATO. Con `3` su `aggiungi`, `/fine` non ritenta: prima cerca il titolo, poi scrive
`OFFLINE` nella tabella.

Se tieni i task fuori da Arturo, scrivi anche `arturo/handoff-gate.local` con `archivio = no`: il
controllo dell'handoff non cerca più i numeri nell'archivio di Arturo (vedi `bin/handoff_profilo.py`).
