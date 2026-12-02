---
name: fine
description: >-
  Chiude la sessione: destino dei file, commit, handoff coi todo e chi agisce, memoria e sync della config.
  Si può rilanciare. Con --rotazione è il fine leggero a ogni passo chiuso, seguito dal tool ruota.
argument-hint: "[--full] [salva] [--rotazione] [--forza] [note opzionali]"
ruolo: chiudere la sessione o un compito con commit, handoff e todo
---

# Fine sessione

Argomenti e note della persona: **$ARGUMENTS**. Con `--full`, o quando la loro condizione è vera, applica
anche gli opzionali in fondo. `salva` dà il sì alle note rimaste in `## Note in attesa del sì` di handoff
vecchi, tranne il `CLAUDE.md` personale: le note nuove si salvano già da sole (FASE 8).

Tre regole per tutte le fasi:
- **Dentro /fine non si sviluppa.** Un gap, un fix o un test rosso diventa un todo con un numero.
- **/fine si può rilanciare senza danni.** L'handoff si riscrive, un todo che c'è non si ricrea, un commit vuoto non parte.
- **Un destino incerto non ferma la chiusura.** Il file resta dov'è e l'handoff dice dove sta.

**Sessione già chiusa.** Se dopo l'ultimo /fine riuscito di questa sessione non è arrivato nessun messaggio,
non rifare le fasi: chiudi con una riga, "Sessione già chiusa alle HH:MM, niente di nuovo da salvare". Di
solito il giro non arriva qui, perché `inject-now.py` lo ferma prima (`bin/fine-gia-chiusa.py`). `--forza`
fa ripartire le fasi anche su una sessione chiusa.

## Modo rotazione (`--rotazione`)

Lo lancia Claude, mai la persona, a compito chiuso (uno step del piano compiuto o un incarico finito, con i
test verdi e la sonda fatta) e solo a contesto oltre la soglia della rotazione (50% di default; la persona la
cambia con `arturo rotazione N`, da 30 a 70): lo dice l'avviso CONTEXT WARNING. Dalle 18 parte
anche sotto il 50%, come fine completo del giorno. È la raccolta dei risultati (handoff del giorno, todo,
memoria, commit). Sotto la soglia il compito chiuso lascia commit, push e todo chiuso, e la sessione parte col
passo dopo nello stesso contesto (23/11/2026: prima partiva a ogni compito chiuso, e sul Mac di chi mantiene
Arturo 136 rotazioni a settimana costavano circa 6 ore). Un compito conta quando ha
lasciato una traccia da salvare: un commit, un file, un documento, una decisione, un todo cambiato.
Un'azione senza traccia (accendere la musica, leggere uno stato) non lo fa partire.
La rotazione è il secondo tempo, e solo se il passo dopo è di Claude: dopo la coda il tool `ruota` del mod
`rotazione` fa `/clear` e `/inizio` da solo, e il lavoro riparte sul passo dopo.

- **Una volta al giorno è completo.** Se `~/.claude/data/handoffs/<slug>/.ultimo-fine-completo` non porta la
  data di oggi e sono passate le 18, questo giro segue tutte le fasi, con la coda
  `python3 ${CLAUDE_PLUGIN_ROOT}/bin/fine-coda.py --rotazione`, poi ruota. Il `/fine` scritto dalla
  persona è sempre completo e non ruota.
- **Fasi del fine leggero:** FASE 1, poi 2, 3 senza `structural-completeness-reviewer`, 4, 5, 7 solo se è
  cambiato un fatto durevole del progetto o se il progetto non ha ancora la scheda, 8, e la 9 con `python3 ${CLAUDE_PLUGIN_ROOT}/bin/fine-coda.py --leggero`.
  Saltano la FASE 6 (la retention aspetta il fine completo) e la FASE 10.
- **Un handoff per giornata.** Prima del blocco della FASE 4 cerca nel mirror l'ultimo handoff con
  `- Rotazione: <oggi>`: se c'è, riscrivi quello e aggiorna la sua riga `- Sessione:`. Se non c'è, il
  nuovo handoff porta `- Rotazione: <AAAA-MM-GG>` sotto `- Sessione:`.
- **Il piano sopravvive al /clear.** Se la sessione lavora su un piano, l'handoff porta
  `- Piano: <percorso in ~/.claude/plans/> · step <N> di <M> fatto`, e la Ripartenza nomina lo step dopo.
- **Le note si salvano anche qui, e si annunciano dopo.** Nel fine leggero la FASE 8 salva le note nuove
  con `arturo memoria nota` come sempre, ma non lancia `ricordate --annuncia`: le annuncia la prima chiusura
  che la persona legge. Solo le righe del `CLAUDE.md` personale vanno nella sezione `## Note in attesa del
  sì` dell'handoff, col testo. Il prossimo `/fine` scritto dalla persona le propone.
- **Poi la rotazione.** Con la coda a `rc=0` scegli il passo dopo. Se è un passo di Claude (Chi `io`), la
  chiusura è una riga ("ruoto: step N fatto · commit abc1234 · riparto da <passo>") e subito la chiamata
  `mcp__arturo__ruota` con `progetto` (lo slug), `compito` (il passo dopo in una frase) e `traccia` (cosa
  ha lasciato lo step chiuso: commit, task chiuso, file; vuota se niente di nuovo). È l'ultima
  azione del turno. Mai chiudere con "scrivi /clear e poi /inizio": quel passo lo fa `ruota`.
- **Il mod tiene il conto dei giri.** Dopo due giri di fila senza una traccia nuova, o oltre 10 giri senza un
  messaggio della persona (`ARTURO_ROTAZIONE_GIRI` cambia il tetto), `ruota` risponde "Rotazione fermata".
  Lì non richiami il tool: chiudi con la raccolta dei risultati. Il conto riparte al messaggio dopo.
- **Un rilascio pronto vuole una riapertura vera.** Prima di `ruota` lancia
  `python3 ${CLAUDE_PLUGIN_ROOT}/bin/arturo aggiornamenti riapri`. Con uscita 0 non ruotare: il `/clear` non chiude Claude
  Code, e il rilascio resta fermo. Chiudi con la riga che stampa e con "chiudi e riapri Claude Code, poi
  scrivi **/inizio <slug>**".
- **Una domanda alla persona viaggia con la rotazione.** Se il passo dopo chiede la persona (una decisione, un
  invio, un pagamento, un accesso, un gesto fisico), ruoti lo stesso: `compito` è quel passo, e dopo `ruota`
  la chiusura finisce con la domanda nell'ultima riga. Il mod la porta in `/inizio` con `--in-attesa`, e la
  sessione nuova si ferma lì e la rifà. Un messaggio della persona nel turno non ferma la rotazione.
- **Niente rotazione, chiusura normale**, se: la coda esce con un codice diverso da 0; non ci sono passi; il
  tool risponde "Rotazione spenta" o "Rotazione fermata". Il fine leggero resta fatto:
  la chiusura alla persona è la raccolta dei risultati, cioè l'esito, una riga per materiale con la sua
  posizione e il prossimo passo con chi lo fa. Se il tool non c'è (mod spento),
  chiudi con "scrivi **/clear** e poi **/inizio <slug>**".

## FASE 0 · Sessione di prova

Prima di tutto lancia `python3 ${CLAUDE_PLUGIN_ROOT}/bin/prova.py --elimina; echo "rc=$?"`. Con `rc=0` la sessione è
di prova: il nome dato a mano, con `--name` o `/rename`, comincia con `prova-` (#5877). Il nome che
Claude Code inventa da solo non conta, anche se comincia con `prova-` (#6321). Allora salta tutte le fasi: niente handoff, todo,
memoria, commit né sync. Se è in background, lo script lancia `claude rm` fra 30 secondi. Chiudi con la
riga che stampa. Con `rc=1` o `rc=2` prosegui dalla FASE 1.

## FASE 1 · Inventario

Git, validate e commit girano nella cartella del progetto: la riga `cartella:` di `arturo contesto`, che
`/inizio` ha letto. Senza `/inizio`, lancia `python3 ${CLAUDE_PLUGIN_ROOT}/bin/arturo contesto` e leggi la riga. Con
`cartella: nessuna` non c'è commit di progetto. Poi lancia `git status --short`, `TaskList` e l'inventario:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/bin/inventario-sessione.py; echo "rc=$?"
```

Lancialo col parametro `timeout` del tool Bash a 600000, come la coda della FASE 9.

Lo script legge la trascrizione (file scritti, uscite dei comandi, file nuovi in Download e Scrivania,
oggetti creati online), salta `~/.claude` e propone per ogni voce un `destino` col motivo. Con `rc=2`
(manca l'id o la trascrizione) o `rc=124` (oltre 120 secondi: non rilanciarlo) ricostruisci l'elenco dalla
conversazione e dillo nella riga tecnica. Aggiungi i file che lo script non ha visto e i punti pendenti.

**Shell in background.** Ferma con `TaskStop` le shell `run_in_background` e i Monitor della sessione ancora
accesi, salvo il fine leggero di una rotazione che riprende lo stesso lavoro. Un'attesa che deve continuare
diventa un todo con la data o un job di `bgjob.sh` (`${CLAUDE_PLUGIN_ROOT}/shared/lavori-lunghi.md`, Regole): Claude Code
non spegne queste shell alla chiusura, e il loro esito non lo legge più nessuno.

**Uscita breve a sessione vuota.** Se valgono tutte e quattro le condizioni, salta le fasi 2-8 e 10:
- l'inventario non ha file né oggetti;
- `git status --short` del progetto è pulito;
- la sessione non ha todo nuovi né punti pendenti, e non ha aperto un lavoro che riprende nei giorni dopo;
- la sessione non ha fatto commit nel progetto: `arturo contesto` dice `cartella: nessuna` o NON TROVATO,
  oppure i commit dopo l'ultimo handoff sono zero.

Lancia solo i due comandi della FASE 9, l'anteprima degli avvisi (`python3 ${CLAUDE_PLUGIN_ROOT}/bin/fine-coda.py
--avvisi`) e la coda (`python3 ${CLAUDE_PLUGIN_ROOT}/bin/fine-coda.py`): senza handoff la coda fa solo il sync della config. Chiudi con una riga tecnica breve: "chiuso · sessione vuota · config: push riuscito".
Se una condizione manca, segui tutte le fasi.

## FASE 2 · Destino di ogni file

Il destino proposto è un punto di partenza, il giudizio è tuo. Ogni file finisce dove sopravvive a un riavvio:
- **repo**: codice, testi e note del progetto. Un file scritto fuori (scratchpad, Download) si copia dentro.
- **archivia**: un documento fuori da un repository. Chiedi alla persona dove lo tiene e spostalo lì dopo il sì.
- **resta**: un file pesante (video, immagini grandi) o creato online. L'handoff scrive dove sta.
- **scarto**: un file temporaneo. La chiusura lo nomina, non lo cancella.
- **skill**: uno script o un modello nato mentre era in uso una skill della persona. Se serve di nuovo, copialo
  in `~/.claude/skills/<nome>/` e aggiungi la sua riga in `## Attrezzi` del `SKILL.md`. Se serve solo oggi, è scarto.

Nessun handoff indica scratchpad o `/tmp` come posizione: si perdono al riavvio. Una bozza di email della
sessione riceve un esito nell'handoff (mandata, da mandare, scartata).

## FASE 3 · Completezza, validate, commit del progetto

- **Completezza.** Confronta l'obiettivo della sessione con i deliverable. Se la sessione ha toccato
  codice, lancia l'agente `structural-completeness-reviewer`. Ogni gap diventa un todo.
- **Validate.** Applica `${CLAUDE_PLUGIN_ROOT}/shared/validation-gate.md` con **mode=quick** (tsc, test, console.log).
  Verde: commit. Rosso: il codice toccato resta fuori e l'errore esatto diventa un todo. Non committare
  il codice rosso e non correggerlo qui. Un esito inconclusivo non è verde.
- **Commit per pathspec.** Se il progetto non ha un git, crealo nella sua cartella, mai nella HOME
  (`git -C <cartella> init -b main`, un `CLAUDE.md` breve, un `.gitignore` per i binari). Staging file per
  file (`git add -- <file>`), mai `git add .` o `-A`; fuori restano `.env`, credenziali e file temporanei.
  Niente riga Co-Authored-By.

```bash
# Un conflitto ha <<<<<<< e >>>>>>> insieme: una riga di soli ======= è anche un titolo Markdown sottolineato.
git diff --cached | grep -qE '^\+<<<<<<< ' && git diff --cached | grep -qE '^\+>>>>>>> ' && echo "MARCATORE DI CONFLITTO: fermati e risolvi prima del commit"
git diff --cached --stat
# Un progetto senza identità prende quella scelta da /setup: col plugin ~/.claude non è un repository.
bash ${CLAUDE_PLUGIN_ROOT}/bin/identita-git.sh .
```

  Se lo script stampa `AVVISO`, il commit parte con l'identità automatica di Git: procedi e riporta la riga
  nella chiusura, con l'invito a sceglierne una con `/setup`. Solo `MANCA` ferma il commit.

  Controlla che l'elenco coincida con quello che volevi, poi `git commit -m "<messaggio>" -- <file-1> <file-2>`.
- **Sessione in un worktree** (aperto da `/inizio` perché un'altra sessione lavorava sullo stesso
  progetto, o da sola in background): leggi `${CLAUDE_PLUGIN_ROOT}/shared/fine-worktree.md` e seguilo prima
  dell'handoff. Riporta il lavoro nel tree principale senza perdere i file ignorati e controlla che il
  ramo sia arrivato. Se la sessione non può uscire dal worktree, il ramo resta segnato e lo riporta il
  prossimo `/inizio`.

## FASE 4 · Handoff e todo

L'handoff vive **solo** in `~/.claude/data/handoffs/<slug>/`, mai nel repository del progetto: in un
progetto pubblico decisioni e task entrerebbero nella storia Git. Prima chiediti cosa resta da fare (anche
detto di sfuggita), cosa è in sospeso o fallito, quali todo vecchi chiudere, quali bozze aspettano un
esito, cosa non ha funzionato. Poi leggi `${CLAUDE_PLUGIN_ROOT}/shared/fine-handoff.md`: modello e regole della tabella.

**Todo.** Prima dell'handoff porta ogni item nell'archivio `~/.claude/data/todo/eventi.jsonl`, che
sopravvive alla sessione e che `/inizio` rilegge. `TaskList` vale solo per questa sessione.

```bash
# Il progetto lo calcola la CLI dalla cartella, come per "ricordami di…" (fuori da git: la cartella della base dei progetti, o quella con i suoi handoff). Comando intero
# su ogni riga, tilde fuori dalle virgolette: regge una HOME con spazi, e la guardia del worktree rifiuta "$HOME".
python3 ${CLAUDE_PLUGIN_ROOT}/bin/arturo todo progetto
python3 ${CLAUDE_PLUGIN_ROOT}/bin/arturo todo --progetto .     # cosa c'è già: non creare doppioni
```

Poi, per ogni item, una riga intera:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/bin/arturo todo aggiungi "verbo e oggetto" --chi io --priorita media --note "cosa serve per riprendere"
python3 ${CLAUDE_PLUGIN_ROOT}/bin/arturo todo fatto ID
python3 ${CLAUDE_PLUGIN_ROOT}/bin/arturo todo ferma ID "motivo"
python3 ${CLAUDE_PLUGIN_ROOT}/bin/arturo todo nota ID "testo"
python3 ${CLAUDE_PLUGIN_ROOT}/bin/arturo todo modifica ID --chi tu
python3 ${CLAUDE_PLUGIN_ROOT}/bin/arturo todo aggiungi "passo che viene dopo" --dopo ID   # la catena: aspetta il todo ID
python3 ${CLAUDE_PLUGIN_ROOT}/bin/arturo todo stato "a che punto è il progetto, in una frase"
```

- **Il todo della sessione** (#4994). Se la sessione è partita da "Lavoraci" in Herdr (il compito di
  `/inizio` o il messaggio "Lavoriamo sul todo #ID"), quel todo è in corso e il pannello dice che Claude
  ci lavora. Lavoro finito: `fatto ID --titolo-atteso="titolo"`. Lavoro non finito: `riprendi ID
  --titolo-atteso="titolo"` più una `nota` col punto a cui è arrivato. Dopo `/fine` un todo non resta in
  corso, salvo con `--rotazione` quando il passo dopo continua lo stesso todo.
- Un item che può partire solo dopo un altro nasce legato con `--dopo ID`: `/inizio` e le viste lo
  saltano finché ID è aperto, e mettono avanti chi lo sblocca.
- La riga di stato si scrive a ogni `/fine`: una frase sul punto in cui è il progetto, letta da chi non c'era
  ("La bozza è finita, manca la rilettura del capitolo 3"). `/inizio` la mostra prima dei todo, la pagina
  web sotto il nome del progetto. Se la fonte dei task è esterna e risponde 2, salta la riga e prosegui.

- Nell'archivio Chi vale `tu`, `decidi` o `io`: `Claude` è `io`, `Decidi tu` è `decidi`, `Tu: …` è `tu`.
  Un todo bloccato va in FERMO con `ferma`, non con `--chi`. Mai da tu a io o decidi senza un sì.
- Le righe "Attenzione:" vanno alla persona: un todo può aver cambiato numero dopo un merge. Per un numero
  letto da un handoff aggiungi `--titolo-atteso="titolo"`: se il titolo non coincide, la CLI non scrive.
- Il titolo dice l'azione a una persona ("Mandare a Giulia la parola d'ordine"). Un todo chiesto nella
  sessione ("ricordami di…") c'è già: aggiornalo. Un todo `tu` porta un perché (`--perche`) solo se la
  persona lo ha detto con parole sue ("la firma la metto io"): un perché dedotto diventa un limite finto.

**Dove va l'handoff.** Lo slug è quello di `/inizio`: il nome della scheda che nomina la cartella, se c'è,
altrimenti il nome della cartella del progetto in kebab-case (da un worktree, il repository principale).
Se la shell torna alla cartella di partenza ("Shell cwd was reset"), apri il blocco con
`cd "<cartella del progetto>" &&`, altrimenti lo slug esce dalla cartella sbagliata:

```bash
SLUG=$(python3 ${CLAUDE_PLUGIN_ROOT}/bin/arturo contesto --slug 2>/dev/null)   # il progetto della cartella, come in /inizio
[ -n "$SLUG" ] || SLUG=$(basename "$(git rev-parse --show-toplevel 2>/dev/null || pwd)" | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-+|-+$//g')   # senza arturo: il nome della cartella
HDIR=~/.claude/data/handoffs/"$SLUG"
mkdir -p "$HDIR"
HANDOFF_FILE="$HDIR/HANDOFF_$(date +%Y-%m-%d_%H-%M).md"
GIA=""
if [ -n "${CLAUDE_CODE_SESSION_ID:-}" ]; then   # /fine rilanciato riscrive l'handoff della sessione
  GIA=$(grep -l -- "^- Sessione: $CLAUDE_CODE_SESSION_ID\$" "$HDIR"/HANDOFF_*.md 2>/dev/null | sort -r | head -1)
  [ -n "$GIA" ] && HANDOFF_FILE="$GIA"
fi
ULTIMO=$(ls "$HDIR"/HANDOFF_*.md 2>/dev/null | sort -r | head -1)   # una sessione chiusa senza /fine
if [ -z "$GIA" ] && [ -n "$ULTIMO" ] && grep -qx -- "- Salvato: in automatico" "$ULTIMO"; then
  echo "Salvato in automatico, da completare: $ULTIMO"
fi
echo "Handoff: $HANDOFF_FILE"
```

**Salvato in automatico.** La riga `Salvato in automatico, da completare:` nomina l'handoff che
`bin/salva-automatico.py` ha scritto quando l'ultima sessione si è chiusa senza `/fine`. Leggilo e porta
nel nuovo handoff ciò che vale ancora: richieste, file, lavoro aperto. Poi lancia
`mv "<quel file>" "<file stampato dopo Handoff:>"` e scrivi lì il modello: il salvataggio diventa
l'handoff di questa sessione, senza doppione. La retention lo contava già come un handoff normale.

**Sessione senza progetto** (`cartella: nessuna` o NON TROVATO; proposta n. 23, #4071). Se il lavoro
riprende nei giorni dopo, lascia un handoff breve: senza, la persona non ritrova più dove stava. Lo slug
viene dal lavoro, non dalla cartella corrente, che qui è la home o la cartella dei progetti. Scegli un
nome di due o tre parole che la persona riconosce ("preventivo-cucina"). Prima lancia
`python3 ${CLAUDE_PLUGIN_ROOT}/bin/arturo contesto <nome>`: se trova un progetto che è lo stesso lavoro, usa quello,
altrimenti scegli un altro nome. Nel blocco sopra, di "Dove va l'handoff", la prima riga diventa `SLUG="<nome>"`. L'handoff
breve ha `## Progetto` con `- Nome: <slug> / Cartella: nessuna`, `## Ripartenza`, `## File e materiali`
con la posizione di ogni file e documento, e `## Task Pendenti` coi todo creati con
`--progetto <slug>`. Le altre sezioni entrano solo se hanno qualcosa. La chiusura dice "riprendi:
/inizio <slug>" e offre in una riga la cartella di progetto: la crei solo dopo un sì.

Scrivi il modello nel file stampato dopo "Handoff:". Ogni blocco gira in una shell nuova: dopo, scrivi il
percorso intero. Una copia nel progetto solo su richiesta: mostra la visibilità del remote
(`gh repo view --json visibility`) e aspetta un sì esplicito.

## FASE 5 · Gate dell'handoff

Lancialo sul file appena scritto, al posto di `<handoff>`:

```bash
bash ${CLAUDE_PLUGIN_ROOT}/bin/handoff-gate.sh "<handoff>"; echo "rc=$?"
```

Il gate è bloccante. Il rosso (`rc=1`) stampa una riga per difetto (tabella, ID, Chi, segnaposto mai
compilato). Correggi solo le righe che il gate nomina, nell'handoff e nell'archivio: il resto resta com'è.
Poi rilancia finché è verde. Con `rc=2` il gate non ha letto il file: il percorso è sbagliato o manca.

## FASE 6 · Retention e indice

Lo store tiene gli ultimi 5 handoff per progetto o per filone. Prima guarda cosa uscirebbe, senza cancellare
(in una sessione senza progetto la prima riga diventa `SLUG="<slug della FASE 4>"`):

```bash
SLUG=$(python3 ${CLAUDE_PLUGIN_ROOT}/bin/arturo contesto --slug 2>/dev/null)
[ -n "$SLUG" ] || SLUG=$(basename "$(git rev-parse --show-toplevel 2>/dev/null || pwd)" | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-+|-+$//g')   # senza arturo: il nome della cartella
python3 ${CLAUDE_PLUGIN_ROOT}/bin/handoff-retention.py "$SLUG"; echo "rc=$?"
```

Se stampa un blocco `=== IN USCITA`, leggi `${CLAUDE_PLUGIN_ROOT}/shared/fine-retention.md` e scegli per ogni voce.
Cestino e indice li fa la coda della FASE 9, solo per ciò che questo dry-run ha mostrato.

## FASE 7 · CLAUDE.md e scheda del progetto

Il `CLAUDE.md` del progetto è la sua memoria durevole: cosa è, decisioni chiuse, trappole già viste ("NON
fare X: causa Y"), percorsi dei materiali fuori dal repo. Non è un diario: la riga che invecchia si
riscrive, e stato e prossimo passo stanno nei todo e nell'handoff. Le righe nuove entrano nel commit del
progetto. Senza `CLAUDE.md`, se il progetto ha sostanza, proponilo.

**La scheda del progetto** è la memoria che `/inizio` rilegge anche aperto dalla home, e vale anche per
un progetto senza cartella. La scrivi senza chiedere, con lo slug della FASE 4:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/bin/arturo memoria scheda <slug> --cosa "<cos'è, in una riga>" --cartella "<cartella del progetto>" \
  --decisione "<scelta chiusa>" --errore "NON fare X: causa Y"
```

- La prima volta `--cosa` serve: la scheda nasce in `~/.claude/data/memory/progetti/progetto-<slug>.md`.
- Le volte dopo passi solo i fatti nuovi di questa sessione. Una decisione o un errore che la scheda ha
  già non si ripete, e le righe scritte a mano restano. `--titolo` e `--alias a,b` quando il nome cambia.
- Stato, todo e prossimo passo non vanno nella scheda: stanno nell'handoff e in `arturo todo`.
- Exit 4 vuol dire memoria spenta: niente scheda, e non lo chiedi. Exit 5 vuol dire che il testo ha un
  segreto: riscrivi la voce senza.
- La riga `scheda creata` o `scheda aggiornata` va nel blocco **Memoria applicata** della chiusura.

## FASE 8 · Memoria

La domanda: **cosa di questa sessione serve fra tre mesi?** Il test: **può ripresentarsi?**
- Vale per questo progetto: due righe nel `CLAUDE.md` del progetto (FASE 7).
- Vale per ogni progetto: una nota nella memoria di Arturo (`~/.claude/data/memory`). Prima cerca se esiste già
  (`python3 ${CLAUDE_PLUGIN_ROOT}/bin/arturo memoria cerca "parole"`) e aggiorna quella. Un fatto, un file.
- Vale in ogni sessione: una regola nel `CLAUDE.md` personale (opzionale A). Altrimenti muore con l'handoff.
  Le correzioni della sessione (`arturo correzione elenco`) passano da questo test: finiscono con la sessione.
- Vale per un lavoro che ha una skill della persona (`~/.claude/skills/<nome>/`): la correzione va in quella
  skill, in "Cosa non fare" o in "Finito quando", e non in memoria. Mostra la riga e scrivila dopo il sì.
  Una correzione che l'elenco chiude con `[skill: <nome>]` è nata mentre quella skill era in uso: la skill è
  quella, salvo che la regola non riguardi il suo lavoro.
  Una skill di Arturo non si tocca: lì la correzione parte con `/segnala`.

Mai in memoria: todo, uno stato che si legge dal vivo, una correzione una tantum, la copia di un documento
stabile, password e chiavi, dati sensibili (salute, opinioni politiche, religione, dati di terzi che la
persona non ha dato per lavoro), come scrive la persona. La sua voce sta nella sua Orsa, in
`~/.claude/personale/humanizer.md`: la propone la skill `humanizer` (`references/voce-cresce.md`) e la
scrive solo col suo sì. Mai una nota che prende un'altra persona come modello di stile. Claude **applica** una riga nel `CLAUDE.md` del progetto e un fatto
aggiornato in una nota che esiste. **Una nota nuova la salva senza chiedere**, e la chiusura la annuncia:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/bin/arturo memoria nota --tipo feedback --nome <nome-della-nota> --descrizione "<una riga>" <<'NOTA'
<il fatto, con **Why:** e **How to apply:** se è un feedback>
NOTA
```

- `--tipo` è uno dei quattro di Claude Code (`user`, `feedback`, `project`, `reference`): la nota va in
  `data/memory/<cartella del tipo>/<nome>.md`. Il nome è corto, in minuscolo coi trattini.
- Exit 6 vuol dire che la nota c'è già: aggiorna quella. Exit 5 vuol dire un segreto o un'istruzione
  nascosta: riscrivi senza. Exit 7 vuol dire una nota di voce che prende un'altra persona come modello:
  non la salvi. Exit 4 vuol dire memoria spenta: niente nota, e non lo chiedi.
- **Chiede il sì** solo per il `CLAUDE.md` personale. Un `/fine` scritto dalla persona propone anche le
  righe rimaste in `## Note in attesa del sì` degli handoff precedenti, di qualunque giorno, e al sì le
  toglie dalla sezione.

**L'igiene della memoria**, solo nel fine completo: `python3 ${CLAUDE_PLUGIN_ROOT}/bin/arturo memoria igiene
--se-dovuta`. Gira una volta a settimana: con exit 3 o 4 taci. Con exit 0 segna dormienti le note mai
proposte da 90 giorni, senza cancellarle, e stampa il blocco `IGIENE DELLA MEMORIA`. Il blocco va nella
Chiusura solo se ha coppie da unire o link rotti: le coppie le unisci tu solo se la persona dice sì.

**La Scoperta.** Lancia sempre `python3 ${CLAUDE_PLUGIN_ROOT}/bin/arturo scoperta confronta`: salva le modifiche fatte a
mano dall'impronta di `/inizio`. Fuori dal Modo rotazione lancia poi `python3 ${CLAUDE_PLUGIN_ROOT}/bin/arturo scoperta
proponi`. Con exit 3 taci. Con exit 0 il blocco `SCOPERTA` va nella Chiusura, dopo la Memoria: la frase,
le prove e la bozza come le stampa, poi "scrivimi **scoperta sì** e la costruiamo, **scoperta no** e non
torna più". Al sì lancia `arturo scoperta rispondi <ID> si` e segui la forma della bozza (riga `Forma:`):
un'automazione passa da `/creaskill` partendo dalla bozza, e a skill creata lanci `arturo scoperta creata <ID>
<cartella della skill>`. Una sintesi o una pagina la scrivi tu dalla bozza, nella cartella del progetto: la
mostri, una pagina la apri nel browser della persona, e salvi solo col suo sì. Poi lanci `arturo scoperta
creata <ID> <file>`. Al no, `rispondi <ID> no`.

## FASE 9 · Config Sync, in una chiamata

Dopo le fasi 4-8, o subito con l'uscita breve. Prima della coda lancia l'anteprima degli avvisi. La coda, in
ogni forma (anche `--leggero` e `--rotazione`), e l'inventario della FASE 1 si lanciano col parametro `timeout`
del tool Bash a 600000: il tetto di 120 secondi tronca la coda, e non escono né `rc=` né la riga `coda:`.

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/bin/fine-coda.py --avvisi; echo "rc=$?"
python3 ${CLAUDE_PLUGIN_ROOT}/bin/fine-coda.py; echo "rc=$?"
```

L'anteprima dice quali altre sessioni vive su questa macchina hanno toccato i file della config fuori da
`data/` che il commit di sync prenderà. Con exit 3 non avvisi nessuno. Con exit 0, per ogni riga `AVVISA
<nome> (sessione <id>): <file>` manda un `SendMessage` a quella sessione col suo nome di `ListAgents`, con i
file della riga: il commit di sync li salva adesso (#6275, segnalazione n. 94).

**Con il sandbox dei comandi acceso** la coda gira fuori dal sandbox (`dangerouslyDisableSandbox`): fa commit e
push di `~/.claude`, e il sandbox lascia scrivere solo `~/.claude/data`, dove stanno todo e handoff (segnalazione
n. 81). Un todo o un handoff che il sandbox ferma con `Operation not permitted` vuol dire una config di prima
dell'aggiornamento: rilancia quel comando fuori dal sandbox e dillo nella riga tecnica.

La coda trova l'handoff dalla riga "- Sessione:" (un altro con `--handoff <percorso>`; attribuzione dei
commit con `--trailer "<riga>"`). Si ferma su un rebase a metà o una config rotta
(`hooks/controlla-config.py`), ripete il gate, applica la retention, committa (la memoria a parte) e
pusha; memoria, todo, `personale/` e `CLAUDE.md` solo verso un remote privato. Confronta lo stat di ogni commit
(`-- commit <hash> --`) e le righe rimaste fuori coi file della sessione. L'ultima riga (`coda: ...`) va
nella riga tecnica.
- **rc=1**: gate rosso, niente commit. In rotazione anche `ROTAZIONE rossa`: l'handoff chiede alla persona
  `/clear` e `/inizio`. Riscrivi il passo dopo ("io faccio <passo>") e rilancia. **rc=4**: rebase a metà, config rotta, marcatori di conflitto o
  blocco delle tue aggiunte, niente commit. In entrambi i casi leggi la riga, sistema e rilancia.
- **rc=5**: la coda ha ricevuto un'opzione che non conosce, non ha fatto niente: correggi il comando.
- **rc=6**: `git add` o `git commit` falliti, la riga dice perché. **rc=3**: le tue aggiunte dicono che
  un servizio è giù, il resto è fatto.
- **rc=7**: la guardia dei segreti trova una chiave nello stage (niente commit) o nei commit da spingere
  (niente push). Non aggirarla: leggi il caso `SEGRETO` del file qui sotto.
- **rc=8**: un'altra `/fine` tiene la config da più di cinque minuti, niente commit. Rilancia quando
  finisce. Se nessuna `/fine` è in corso, cancella il lucchetto che la riga nomina e rilancia.
- **rc=9**: fatto a metà. I commit ci sono, ma il push, l'indice o la retention non sono riusciti: la riga
  `fatto a metà:` dice cosa manca. Rilancia la coda una volta; se resta 9, in rotazione non ruotare e dillo.

La coda si può rilanciare senza danni, e un push fallito si ritenta. Se l'uscita non è chiara, se esce
`SKILL TUE NON SALVATE`, `FILE TUOI NON SALVATI` o `SEGRETO`, o se esiste `~/.claude/personale/fine-coda.py`, leggi `${CLAUDE_PLUGIN_ROOT}/shared/fine-coda-casi.md`.

## FASE 10 · Migliorare Arturo

Una sola proposta per sessione, mai un elenco.
- **Se Arturo o Claude Code si sono inceppati** (comando fallito, guardia su un lavoro legittimo,
  correzione della persona, cosa che Arturo non sa fare) e il fatto non è già partito in questa sessione,
  segnalalo senza chiedere: segui `/segnala` dal Passo 1, con `manda` e `--origine fine`. Poi dillo in una
  riga: "Ho segnalato a chi mantiene Arturo che X non ha funzionato: è la n. N. Se non la vuoi, dimmi
  ritirala." Se `manda` esce con 4, serve il sì: fai la domanda del Passo 5 di `/segnala`. Nel Modo
  rotazione, con un'uscita 4, non chiedere: scrivi il fatto nell'handoff, sotto "In sospeso".
- **Altrimenti** lancia `python3 ${CLAUDE_PLUGIN_ROOT}/bin/arturo segnala chiedi`. Con exit 0 chiedi in una riga: "In
  questi giorni Arturo ti ha fatto perdere tempo, o c'è una cosa che vorresti facesse?" e, se la persona
  racconta qualcosa, segui `/segnala`. Con exit 3 taci. Se lei non vuole più queste domande, lancia
  `python3 ${CLAUDE_PLUGIN_ROOT}/bin/arturo segnala basta`.

## Opzionali (`--full`, o quando la condizione è vera)

**A. CLAUDE.md personale**, se la sessione ha prodotto una regola che vale in ogni sessione. **B. Doc
staleness**, se la sessione ha toccato documenti `.md`. Per entrambi leggi `${CLAUDE_PLUGIN_ROOT}/shared/fine-opzionali.md`.

## Chiusura

La chiusura non ristampa la ripartenza di `/inizio`. Il messaggio ha, in quest'ordine:
1. una riga per file o materiale della FASE 1 con la posizione finale, anche gli scarti;
2. la Ripartenza dell'handoff in tre righe, col prossimo passo;
3. il blocco tecnico, in un blocco di codice: cinque righe, l'etichetta a sinistra in 12 colonne e i fatti
   dopo, senza bordo (un bordo scritto a mano esce storto, 23/11/2026). Così si legge nel Terminale del Mac e
   nella console di Windows:
   ```
   chiuso      commit a1b2c3d · handoff HANDOFF_2026-10-03_18-40.md
   controlli   gate verde · validate ok · retention: 1 tolto
   config      push riuscito
   segnala     nessuna
   riprendi    /inizio libro
   ```
   config: "push riuscito", "niente da pushare", "push non riuscito: N commit da ritentare" o "solo
   locale". segnalazione: "inviata n. N", "in coda", "proposta, non inviata", "domanda fatta" o "nessuna".
   Un passo saltato o fallito lo dice al suo posto, sulla sua riga. Solo caratteri semplici: lettere, cifre,
   "·" e ":", niente emoji né spunte.

Se la FASE 7 o la FASE 8 hanno scritto memoria, segue il blocco **Memoria applicata** (un percorso per riga
e cosa è cambiato). Poi, in una chiusura che la persona legge (non nel giro che ruota), lancia
`python3 ${CLAUDE_PLUGIN_ROOT}/bin/arturo memoria ricordate --annuncia`: con exit 0 il blocco "Ho ricordato: 1. … 2. …"
va nella chiusura com'è, anche con le note salvate dai giri in rotazione. Con exit 3 taci. Nessun menu: la
riga finale dice "scrivimi **togli N** per toglierne una". Al "togli N" lanci `arturo memoria togli N`,
che la sposta in `data/memory/_archive/` senza cancellarla, e se tocca `~/.claude` ripeti la FASE 9.
Le righe del `CLAUDE.md` personale in attesa del sì chiudono con "scrivimi **salva** per scriverle".
