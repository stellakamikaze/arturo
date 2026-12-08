---
description: >-
  Chiude la sessione: destino dei file, commit, handoff coi todo e chi agisce, memoria e sync della config.
  Si può rilanciare. Con --rotazione è il fine leggero a passo chiuso dopo l'avviso CONTEXT WARNING, seguito dal tool ruota.
argument-hint: "[--full] [salva] [--rotazione] [--forza] [note opzionali]"
ruolo: chiudere la sessione o un compito con commit, handoff e todo
---

# Fine sessione

Argomenti e note della persona: **$ARGUMENTS**. Con `--full`, o quando la loro condizione è vera, applica
anche gli opzionali in fondo. `salva` dà il sì alle note rimaste in `## Note in attesa del sì` di handoff
vecchi, tranne il `CLAUDE.md` personale: le note nuove si salvano già da sole (FASE 8).

Tre regole per tutte le fasi:
- **Dentro /fine non si sviluppa.** Un gap, un fix o un test rosso che la sessione non ha chiuso diventa un
  todo con un numero, col freno alla nascita della FASE 4.
- **/fine si può rilanciare senza danni.** L'handoff si riscrive, un todo che c'è non si ricrea, un commit vuoto non parte.
- **Un destino incerto non ferma la chiusura.** Il file resta dov'è e l'handoff dice dove sta.

**Sessione già chiusa.** Se dopo l'ultimo /fine riuscito di questa sessione non è arrivato nessun messaggio,
non rifare le fasi: chiudi con "Sessione già chiusa alle HH:MM, niente di nuovo da salvare". `--forza` fa
ripartire le fasi.

## Modo rotazione (`--rotazione`)

Con `--rotazione` leggi prima `~/.claude/shared/fine-rotazione.md` e seguilo: dice quando parte, quali fasi
fa il fine leggero, l'handoff della giornata e la chiamata al tool `ruota`. Senza `--rotazione` non leggerlo.
Il `/fine` scritto dalla persona è sempre completo e non ruota.

## FASE 0 · Sessione di prova

Prima di tutto lancia `python3 ~/.claude/bin/prova.py --elimina; echo "rc=$?"`. Con `rc=0` la sessione è
di prova (nome dato a mano con `prova-`, `--name` o `/rename`: regola nel metodo, #5877): salta tutte le
fasi e chiudi con la riga che stampa. Con `rc=1` o `rc=2` prosegui dalla FASE 1.

## FASE 1 · Inventario

Git, validate e commit girano nella cartella del progetto: la riga `cartella:` di `arturo contesto`, che
`/inizio` ha letto. Senza `/inizio`, lancia `python3 ~/.claude/bin/arturo contesto` e leggi la riga. Con
`cartella: nessuna` non c'è commit di progetto. Poi lancia `git status --short`, `TaskList` e l'inventario:

```bash
python3 ~/.claude/bin/inventario-sessione.py; echo "rc=$?"
```

Lancialo col parametro `timeout` del tool Bash a 600000. Lo script legge la trascrizione e i file nuovi in
Download e Scrivania, salta `~/.claude` e propone per ogni voce un `destino` col motivo. Con `rc=2` (manca
l'id o la trascrizione) o `rc=124` (oltre 120 secondi: non rilanciarlo) ricostruisci l'elenco dalla
conversazione e dillo nella riga tecnica. Aggiungi i file che lo script non ha visto e i punti pendenti.

**Shell in background.** Ferma con `TaskStop` le shell `run_in_background` e i Monitor ancora accesi, salvo
in una rotazione che riprende lo stesso lavoro: Claude Code non le spegne. Un'attesa che deve continuare
diventa un todo con la data o un job di `bgjob.sh` (`~/.claude/shared/lavori-lunghi.md`).

**Uscita breve a sessione vuota.** Se valgono tutte e quattro le condizioni, salta le fasi 2-8 e 10:
- l'inventario non ha file né oggetti;
- `git status --short` del progetto è pulito;
- la sessione non ha todo nuovi né punti pendenti, e non ha aperto un lavoro che riprende nei giorni dopo;
- la sessione non ha fatto commit nel progetto: `arturo contesto` dice `cartella: nessuna` o NON TROVATO,
  oppure i commit dopo l'ultimo handoff sono zero.

Lancia solo i due comandi della FASE 9 (`python3 ~/.claude/bin/fine-coda.py --avvisi`, poi la coda): senza
handoff la coda fa solo il sync della config. Chiudi con "chiuso · sessione vuota · config: push riuscito".
Se una condizione manca, segui tutte le fasi.

## FASE 2 · Destino di ogni file

Il destino proposto è un punto di partenza. Ogni file finisce dove sopravvive a un riavvio:
- **repo**: codice, testi e note del progetto. Un file scritto fuori (scratchpad, Download) si copia dentro.
- **archivia**: un documento fuori da un repository. Chiedi alla persona dove lo tiene e spostalo lì dopo il sì.
- **resta**: un file pesante (video, immagini grandi) o creato online. L'handoff scrive dove sta.
- **scarto**: un file temporaneo. La chiusura lo nomina, non lo cancella.
- **skill**: uno script o un modello nato mentre era in uso una skill della persona. Se serve di nuovo, copialo
  in `~/.claude/skills/<nome>/` e aggiungi la sua riga in `## Attrezzi` del `SKILL.md`. Se serve solo oggi, è scarto.

Nessun handoff indica scratchpad o `/tmp` come posizione: si perdono al riavvio. Una bozza di email della
sessione riceve un esito nell'handoff (mandata, da mandare, scartata).

## FASE 3 · Completezza, validate, commit del progetto

- **Completezza.** Confronta l'obiettivo con i deliverable. Con codice toccato lancia l'agente
  `structural-completeness-reviewer`. Un gap che si chiude in pochi minuti lo chiudi prima del commit. Gli
  altri gap vanno in un solo todo della sessione, con l'elenco nelle note.
- **Validate.** Applica `~/.claude/shared/validation-gate.md` con **mode=quick** (tsc, test, console.log).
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
# Un progetto senza identità prende quella scelta da /setup.
bash ~/.claude/bin/identita-git.sh .
```

  Se lo script stampa `AVVISO`, il commit parte con l'identità automatica di Git: procedi e riporta la riga
  nella chiusura, con l'invito a sceglierne una con `/setup`. Solo `MANCA` ferma il commit.

  Controlla che l'elenco coincida con quello che volevi, poi `git commit -m "<messaggio>" -- <file-1> <file-2>`.
- **Sessione in un worktree** (aperto da `/inizio` o da una sessione in background): leggi
  `~/.claude/shared/fine-worktree.md` e seguilo prima dell'handoff. Riporta il lavoro nel tree principale,
  file ignorati compresi, e segna il ramo se la sessione non può uscire dal worktree.

## FASE 4 · Handoff e todo

L'handoff vive **solo** in `~/.claude/data/handoffs/<slug>/`, mai nel repository del progetto, dove
decisioni e task entrerebbero nella storia Git. Prima chiediti cosa resta da fare, cosa è in sospeso o
fallito, quali todo vecchi chiudere, quali bozze aspettano un esito, cosa non ha funzionato. Poi leggi
`~/.claude/shared/fine-handoff.md`: modello e regole della tabella.

**Todo.** Prima dell'handoff porta gli item nell'archivio `~/.claude/data/todo/eventi.jsonl`, che
sopravvive alla sessione e che `/inizio` rilegge. `TaskList` vale solo per questa sessione.

**Freno alla nascita** (8/12/2026: Arturo creava più todo di quanti ne chiudesse). Un todo nuovo nasce solo così:
- un passo di Claude, piccolo e reversibile, si fa nella sessione e non diventa un todo;
- più rilievi della stessa sessione o della stessa revisione vanno in **un solo todo**, con l'elenco nelle note;
- una cosa detta di sfuggita diventa un todo solo se la persona lo chiede o se blocca un passo;
- le prove a mano per la persona vanno nel todo "Prove da fare": se c'è già, la prova nuova è una `nota`;
- al massimo **3 todo nuovi** per /fine: oltre, li unisci in uno.

`todo aggiungi` esce 4 se nello stesso progetto c'è un todo aperto quasi uguale: aggiungi una `nota` a quello.
`--forza` solo per un lavoro davvero diverso. I todo di Claude fermi da 30 giorni scadono da soli a `/inizio`.

```bash
# Il progetto lo calcola la CLI dalla cartella. Comando intero su ogni riga, tilde fuori dalle virgolette:
# regge una HOME con spazi, e la guardia del worktree rifiuta "$HOME".
python3 ~/.claude/bin/arturo todo progetto
python3 ~/.claude/bin/arturo todo --progetto .     # cosa c'è già: non creare doppioni
```

Poi, per ogni item, una riga intera:

```bash
python3 ~/.claude/bin/arturo todo aggiungi "verbo e oggetto" --chi io --priorita media --note "cosa serve per riprendere"
python3 ~/.claude/bin/arturo todo fatto ID
python3 ~/.claude/bin/arturo todo ferma ID "motivo"
python3 ~/.claude/bin/arturo todo nota ID "testo"
python3 ~/.claude/bin/arturo todo modifica ID --chi tu
python3 ~/.claude/bin/arturo todo aggiungi "passo che viene dopo" --dopo ID   # la catena: aspetta il todo ID
python3 ~/.claude/bin/arturo todo stato "a che punto è il progetto, in una frase"
```

Le regole dei todo (Chi, `--dopo`, riga di stato, todo della sessione, titolo e perché) stanno in
`~/.claude/shared/fine-handoff.md`, che leggi prima di scrivere.

**Dove va l'handoff.** Lo slug è quello di `/inizio`: la scheda che nomina la cartella, o il nome della
cartella in kebab-case (da un worktree, il repository principale). Se la shell torna alla cartella di
partenza ("Shell cwd was reset"), apri il blocco con `cd "<cartella del progetto>" &&`:

```bash
SLUG=$(python3 ~/.claude/bin/arturo contesto --slug 2>/dev/null)
[ -n "$SLUG" ] || SLUG=$(basename "$(git rev-parse --show-toplevel 2>/dev/null || pwd)" | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-+|-+$//g')   # senza arturo: il nome della cartella
HDIR=~/.claude/data/handoffs/"$SLUG"
mkdir -p "$HDIR"
HANDOFF_FILE="$HDIR/HANDOFF_$(date +%Y-%m-%d_%H-%M).md"
GIA=$(grep -lx -- "- Sessione: ${CLAUDE_CODE_SESSION_ID:-?}" "$HDIR"/HANDOFF_*.md 2>/dev/null | sort -r | head -1)
if [ -n "$GIA" ]; then HANDOFF_FILE="$GIA"   # /fine rilanciato riscrive il suo
elif [ -e "$HANDOFF_FILE" ]; then N=$(python3 ~/.claude/bin/handoff-nome.py "$HDIR") && HANDOFF_FILE="$HDIR/$N"; fi
ULTIMO=$(ls "$HDIR"/HANDOFF_*.md 2>/dev/null | sort -r | head -1)
if [ -z "$GIA" ] && [ -n "$ULTIMO" ] && grep -qx -- "- Salvato: in automatico" "$ULTIMO"; then
  python3 ~/.claude/bin/fine-assorbi.py --handoff "$ULTIMO" --slug "$SLUG"   # ASSORBI o SOLO LETTURA
fi
echo "Handoff: $HANDOFF_FILE"
```

**Salvato in automatico.** Le righe `ASSORBI:` e `SOLO LETTURA:` nominano l'handoff di una sessione chiusa
senza `/fine` (`bin/salva-automatico.py`). Leggilo e porta nel nuovo handoff ciò che vale ancora: richieste,
file, lavoro aperto. Solo con `ASSORBI:` lancia `mv "<quel file>" "<file stampato dopo Handoff:>"` e scrivi
lì il modello, senza doppione. Con `SOLO LETTURA:` il file resta com'è: la regola sta in `bin/fine-assorbi.py`.

**Sessione senza progetto** (`cartella: nessuna` o NON TROVATO): se il lavoro riprende nei giorni dopo,
leggi `~/.claude/shared/fine-senza-progetto.md` prima del blocco qui sopra. Dice lo slug e l'handoff breve.

Scrivi il modello nel file stampato dopo "Handoff:", col percorso intero: ogni blocco gira in una shell
nuova. Se il file esiste già, leggilo con Read prima: Claude Code rifiuta il Write su un file non letto. Una
copia nel progetto solo su richiesta, dopo aver mostrato la visibilità del remote (`gh repo view --json
visibility`) e con un sì esplicito.

## FASE 5 · Gate dell'handoff

Lancialo sul file appena scritto, al posto di `<handoff>`:

```bash
bash ~/.claude/bin/handoff-gate.sh "<handoff>"; echo "rc=$?"
```

Il gate è bloccante. Il rosso (`rc=1`) stampa una riga per difetto. Correggi solo le righe che il gate nomina, nell'handoff e nell'archivio: il resto resta com'è.
Poi rilancia finché è verde. Con `rc=2` il gate non ha letto il file: il percorso è sbagliato o manca.

## FASE 6 · Retention e indice

Lo store tiene gli ultimi 5 handoff per progetto o per filone. Prima guarda cosa uscirebbe, senza cancellare
(in una sessione senza progetto la prima riga diventa `SLUG="<slug della FASE 4>"`):

```bash
SLUG=$(python3 ~/.claude/bin/arturo contesto --slug 2>/dev/null)
[ -n "$SLUG" ] || SLUG=$(basename "$(git rev-parse --show-toplevel 2>/dev/null || pwd)" | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-+|-+$//g')   # senza arturo: il nome della cartella
python3 ~/.claude/bin/handoff-retention.py "$SLUG"; echo "rc=$?"
```

Se stampa un blocco `=== IN USCITA`, leggi `~/.claude/shared/fine-retention.md` e scegli per ogni voce.
Cestino e indice li fa la coda della FASE 9, solo per ciò che questo dry-run ha mostrato.

## FASE 7 · CLAUDE.md e scheda del progetto

Il `CLAUDE.md` del progetto è la sua memoria durevole: cosa è, decisioni chiuse, trappole ("NON fare X:
causa Y"), materiali fuori dal repo. Non è un diario, come la scheda: stato e prossimo passo stanno nei todo
e nell'handoff.
Le righe nuove entrano nel commit del progetto. Senza `CLAUDE.md`, se il progetto ha sostanza, proponilo.

**La scheda del progetto** è la memoria che `/inizio` rilegge anche dalla home, anche senza cartella. La
scrivi senza chiedere, con lo slug della FASE 4:

```bash
python3 ~/.claude/bin/arturo memoria scheda <slug> --cosa "<cos'è, in una riga>" --cartella "<cartella del progetto>" \
  --decisione "<scelta chiusa>" --errore "NON fare X: causa Y"
```

- `--cosa` serve la prima volta, quando la scheda nasce. Le volte dopo passi solo i fatti nuovi: una voce che
  la scheda ha già non si ripete, e le righe scritte a mano restano. `--titolo` e `--alias a,b` quando il nome cambia.
- Exit 4 vuol dire memoria spenta: niente scheda, e non lo chiedi. Exit 5 vuol dire un segreto: riscrivi senza.
- La riga `scheda creata` o `scheda aggiornata` va nel blocco **Memoria applicata** della chiusura.

## FASE 8 · Memoria

La domanda: **cosa di questa sessione serve fra tre mesi?** Il test: **può ripresentarsi?**
- Vale per questo progetto: due righe nel `CLAUDE.md` del progetto (FASE 7).
- Vale per ogni progetto: una nota nella memoria di Arturo (`~/.claude/data/memory`). Prima cerca se esiste già
  (`python3 ~/.claude/bin/arturo memoria cerca "parole"`) e aggiorna quella. Un fatto, un file.
- Vale in ogni sessione: una regola nel `CLAUDE.md` personale (opzionale A). Altrimenti muore con l'handoff.
  Le correzioni della sessione (`arturo correzione elenco`) passano da questo test: finiscono con la sessione.
- Vale per un lavoro che ha una skill della persona (`~/.claude/skills/<nome>/`): la correzione va in quella
  skill, in "Cosa non fare" o in "Finito quando", e non in memoria. Mostra la riga e scrivila dopo il sì.
  Una correzione che l'elenco chiude con `[skill: <nome>]` è nata mentre quella skill era in uso: la skill è
  quella, salvo che la regola non riguardi il suo lavoro.
  Una skill di Arturo non si tocca: lì la correzione parte con `/segnala`.

Mai in memoria: todo, uno stato che si legge dal vivo, una correzione una tantum, la copia di un documento
stabile, password e chiavi, dati sensibili (salute, politica, religione, dati di terzi), come scrive la
persona (la sua voce sta in `~/.claude/personale/humanizer.md`, la propone la skill `humanizer`). Claude **applica** una riga nel `CLAUDE.md` del progetto e un fatto
aggiornato in una nota che esiste. **Una nota nuova la salva senza chiedere**, e la chiusura la annuncia:

```bash
python3 ~/.claude/bin/arturo memoria nota --tipo feedback --nome <nome-della-nota> --descrizione "<una riga>" <<'NOTA'
<il fatto, con **Why:** e **How to apply:** se è un feedback>
NOTA
```

- `--tipo` è `user`, `feedback`, `project` o `reference`. Il nome è in minuscolo coi trattini.
- Exit 6: la nota c'è già, aggiorna quella. Exit 5: un segreto o un'istruzione nascosta, riscrivi senza.
  Exit 7: una nota di voce che prende un'altra persona come modello, non la salvi. Exit 4: memoria spenta,
  niente nota, e non lo chiedi.
- **Chiede il sì** solo per il `CLAUDE.md` personale. Un `/fine` scritto dalla persona propone anche le
  righe rimaste in `## Note in attesa del sì` degli handoff precedenti, e al sì le toglie dalla sezione.

**L'igiene della memoria**, solo nel fine completo: `python3 ~/.claude/bin/arturo memoria igiene
--se-dovuta`. Con exit 3 o 4 taci. Con exit 0 il blocco `IGIENE DELLA MEMORIA` va nella Chiusura solo se ha
coppie da unire o link rotti: le coppie le unisci tu solo se la persona dice sì.

**La Scoperta.** Lancia sempre `python3 ~/.claude/bin/arturo scoperta confronta`: salva le modifiche fatte a
mano dall'impronta di `/inizio`. Fuori dal Modo rotazione lancia poi `python3 ~/.claude/bin/arturo scoperta
proponi`. Con exit 3 taci. Con exit 0 leggi `~/.claude/shared/fine-scoperta.md`: dice come proporla e cosa
fare al sì e al no.

## FASE 9 · Config Sync, in una chiamata

Dopo le fasi 4-8, o subito con l'uscita breve. Ogni forma della coda (anche `--leggero` e `--rotazione`)
vuole il `timeout` del tool Bash a 600000: il tetto di 120 secondi la tronca. Col sandbox acceso la coda
gira fuori (`dangerouslyDisableSandbox`), perché fa commit e push di `~/.claude`.

```bash
python3 ~/.claude/bin/fine-coda.py --avvisi; echo "rc=$?"
python3 ~/.claude/bin/fine-coda.py; echo "rc=$?"
```

L'anteprima `--avvisi` dice quali altre sessioni vive hanno toccato i file della config fuori da `data/`.
Con exit 3 non avvisi nessuno. Con exit 0, per ogni riga `AVVISA <nome> (sessione <id>): <file>` manda un
`SendMessage` a quella sessione col nome di `ListAgents` e i file della riga (#6275).

La coda si ferma su un rebase a metà o una config rotta (`hooks/controlla-config.py`), ripete il gate,
applica la retention, committa (la memoria a parte) e pusha; memoria, todo, `personale/` e `CLAUDE.md` solo
verso un remote privato. Confronta lo stat di ogni commit (`-- commit <hash> --`) e le righe rimaste fuori
coi file della sessione. L'ultima riga (`coda: ...`) va nella riga tecnica.
Con un `rc=` diverso da 0, con un'uscita non chiara, con `SKILL TUE NON SALVATE`, `FILE TUOI NON SALVATI` o
`SEGRETO`, o se esiste `~/.claude/personale/fine-coda.py`, leggi `~/.claude/shared/fine-coda-casi.md`.

## FASE 10 · Migliorare Arturo

Una sola proposta per sessione, mai un elenco.
- **Se Arturo o Claude Code si sono inceppati** (comando fallito, guardia su un lavoro legittimo,
  correzione della persona) e il fatto non è già partito, segui `/segnala` dal Passo 1, con `manda` e
  `--origine fine`. Poi una riga: "Ho segnalato a chi mantiene Arturo che X non ha funzionato: è la n. N.
  Se non la vuoi, dimmi ritirala." Se `manda` esce con 4, fai la domanda del Passo 5 di `/segnala`; nel Modo
  rotazione scrivi il fatto nell'handoff, sotto "In sospeso".
- **Altrimenti** lancia `python3 ~/.claude/bin/arturo segnala chiedi`. Con exit 0 chiedi: "In questi giorni
  Arturo ti ha fatto perdere tempo, o c'è una cosa che vorresti facesse?" e, se racconta, segui `/segnala`.
  Con exit 3 taci. Se non vuole più la domanda, lancia `python3 ~/.claude/bin/arturo segnala basta`.

## Opzionali (`--full`, o quando la condizione è vera)

Leggi `~/.claude/shared/fine-opzionali.md` se la sessione ha prodotto una regola che vale in ogni sessione
(A, `CLAUDE.md` personale) o ha toccato documenti `.md` (B, doc staleness).

## Chiusura

Senza ristampare la ripartenza di `/inizio`, il messaggio ha in quest'ordine:
1. una riga per file o materiale della FASE 1 con la posizione finale, anche gli scarti;
2. la Ripartenza dell'handoff in tre righe, col prossimo passo;
3. il blocco tecnico in un blocco di codice: cinque righe, l'etichetta in 12 colonne e i fatti dopo, senza bordo:
   ```
   chiuso      commit a1b2c3d · handoff HANDOFF_2026-10-03_18-40.md
   controlli   gate verde · validate ok · retention: 1 tolto
   config      push riuscito
   segnala     nessuna
   riprendi    /inizio libro
   ```
   config: "push riuscito", "niente da pushare", "push non riuscito: N commit da ritentare" o "solo
   locale". segnalazione: "inviata n. N", "in coda", "proposta, non inviata", "domanda fatta" o "nessuna".
   Un passo saltato o fallito lo dice sulla sua riga. Niente emoji né spunte: leggono male su Windows.

Se la FASE 7 o la FASE 8 hanno scritto memoria, segue il blocco **Memoria applicata** (un percorso per riga
e cosa è cambiato). Poi, in una chiusura che la persona legge (non nel giro che ruota), lancia
`python3 ~/.claude/bin/arturo memoria ricordate --annuncia`: con exit 0 il blocco "Ho ricordato: 1. … 2. …"
va nella chiusura com'è. Con exit 3 taci. Nessun menu: la riga finale dice "scrivimi **togli N** per
toglierne una". Al "togli N" lanci `arturo memoria togli N`, che la sposta in `data/memory/_archive/`, e se
tocca `~/.claude` ripeti la FASE 9. Le righe del `CLAUDE.md` personale in attesa del sì chiudono con
"scrivimi **salva** per scriverle".
