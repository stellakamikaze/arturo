---
name: inizio
description: >-
  Apre la sessione su un progetto: sync, contesto (git, handoff, todo con chi agisce, scadenze) e la
  ripartenza per filone. Le parole dopo il nome, o dopo " -- ", sono il compito. Un nome non trovato
  porta i nomi simili. Con " -- --rotazione <compito>" (lo scrive il mod rotazione) riparte in una riga.
argument-hint: "<nome-progetto> [--tutti] [<compito>]"
disable-model-invocation: true
---

# Inizio sessione

Argomenti: **$ARGUMENTS**. Le parole dopo il nome del progetto, o dopo " -- ", sono il compito della
sessione (vedi "Con un compito" qui sotto); una frase senza nome di progetto è tutta compito. `--tutti` è un flag: aggiorna anche tutti i progetti (FASE 0) e non entra nel nome. Senza nome
usa la cartella in cui sei. Con `--tutti` e senza nome ti fermi dopo la FASE 0.

## Con un compito

Con la riga `compito:` nell'uscita la ripartenza esce breve: il titolo, "Da allora" in una o due
frasi, una riga per filone col numero di todo e quanti sono "Faccio io". Al posto di "Da dove
partirei" scrivi "Oggi: <compito>", con l'ID del todo che lo copre se esiste. Se la FASE 1 stampa
FACCIO IO FERMI, aggiungi una riga: "Todo di Claude fermi da più di 3 giorni: #12 (7 g), #13 (5 g).
Dopo il compito ne chiudo uno breve, o chiedo se toglierlo." A compito finito mantieni la promessa:
riprendine uno, o chiedi alla persona se scartarlo o passarlo a lei. Se il compito è ambiguo o a più
passi, carica `prompt-master` col tool `Skill` e mostra il brief. Poi parti senza aspettare una scelta.

## Modo rotazione

Il contesto stampa `rotazione: sì` quando la sessione l'ha aperta il mod `rotazione`, dopo un
`/fine --rotazione`: la persona non ha scritto niente e il lavoro continua da solo.
- FASE 0 e FASE 1 restano intere: sync, contesto, altre sessioni, worktree.
- La ripartenza è una frase completa, col progetto, il compito e, se c'è un piano, il passo: "Riprendo il libro
  dal terzo passo su cinque: rileggo il capitolo tre con le note dell'editor". Niente
  elenco dei todo e niente "Da allora", salvo un fatto che cambia il lavoro (commit di un'altra sessione,
  conflitto, scadenza arrivata): quello va in una seconda frase. I FACCIO IO FERMI della FASE 1 stanno
  anche loro in una riga sola, con ID e giorni: la rotazione è il caso in cui il compito nuovo li scavalca.
  L'avviso della terza sessione aperta non compare: la rotazione non apre una sessione in più.
  Nemmeno la domanda dell'intervista o la proposta di uno spazio: in rotazione nessuno risponde, e
  `arturo contesto` non le stampa.
- Subito dopo la frase "Riprendo…" di' alla persona che le sue richieste di prima non sono perse: la rotazione
  pulisce lo schermo, e chi torna trova solo la ripresa (segnalazione n. 159). Una frase sola, presa da
  Ripartenza, Decisioni e todo dell'ultimo handoff: quali richieste hai ricevuto, quali sono fatte e quali
  restano. "Le tue richieste di prima sono salvate: il capitolo due è corretto, restano l'indice e la nota
  all'editor." Non scrivere il percorso di un file: se la persona le vuole rivedere, gliele racconti tu.
- Se l'handoff ha la riga `- Piano: <percorso>`, leggi il piano e prendi lo step dopo quello fatto.
- `prompt-master` in rotazione non si carica: il brief pieno l'ha avuto lo step prima, e la skill si carica al
  primo messaggio vero della persona. La ripartenza porta solo la riga "Brief: <compito>". Poi parti subito.
- A compito chiuso vale di nuovo `/fine --rotazione`, e il giro riparte; se resta solo una domanda alla persona, la
  sessione resta aperta e ruota dopo la risposta.
- Con la riga `in attesa: <domanda>` non parti: la sessione di prima ha fatto una domanda alla persona dopo
  la rotazione, e la risposta non è arrivata (segnalazione n. 65). La ripartenza è la frase "Riprendo…" e
  sotto la domanda, con le parole di risposta in grassetto. Aspetti la risposta prima di ogni lavoro.

## Partenza rapida

La persona a volte scrive `/inizio` e poi vuole subito altro: rifiuta o interrompe i comandi di avvio, e
scrive la richiesta vera (revisione del 22/11/2026, tre sessioni chiuse così, #6405).
- Un comando di avvio rifiutato o interrotto ferma l'avvio. Non rilanciarlo, non passare alla fase dopo
  e non chiederne il motivo.
- Il messaggio che la persona scrive dopo il rifiuto è il compito: lavora su quello, senza ripartenza.
  Se la persona non ha scritto niente, chiedi in una riga cosa vuole fare.
- Del contesto tieni quello che l'avvio ha già stampato. Prima della prima modifica di file, lancia solo
  `ListAgents`: con un'altra sessione sullo stesso progetto entra in un worktree (FASE 1).
- A lavoro finito, una riga ricorda la ripartenza saltata: "Lo stato del progetto: `/inizio <progetto>`".

## FASE -1: Onboarding speciali

Se `$ARGUMENTS` è `gws`: NON è un progetto. Leggi `${CLAUDE_PLUGIN_ROOT}/docs/onboarding/gws.md`.
Proponi prima la strada semplice, i connettori di claude.ai (sezione 0): l'utente li
attiva su claude.ai, riapre Claude Code e tu controlli con `/mcp` che ci siano. Passa
alla Google Workspace CLI (installazione → progetti GCP → config dir → login → alias →
verifica) solo se l'utente vuole più account, i comandi `gws` nel terminale, o se i
connettori non sono disponibili per lui. Esegui i comandi verificabili, chiedi
all'utente quelli interattivi (login browser). Alla fine esegui la checklist della
strada scelta. Poi FERMATI: le fasi sotto non si applicano.

## FASE 0: Sync Config

Lo script controlla gli aggiornamenti di Arturo e li segnala, senza applicarli. Se `origin` è un
repository della persona (`/setup` FASE 7), sincronizza la config da lì. Col sandbox acceso lancialo
fuori (`dangerouslyDisableSandbox`), come la coda di `/fine`: il fetch scrive in `~/.claude/.git`.

```bash
bash "${CLAUDE_PLUGIN_ROOT}/bin/sync-config.sh"
```

Se l'ultima riga stampa `CONFIG ROTTA`, fermati: spiega all'utente il problema in parole
semplici e proponi il comando che la riga suggerisce. Non lavorare su una config rotta: le
guardie potrebbero essere spente.

Se il sync dice `CONFLITTO`, due tue macchine hanno cambiato le stesse righe della config. La
sua `~/.claude` è com'era: il conflitto aspetta nella copia di prova stampata. Proponigli di
risolverlo subito come in `/aggiorna`, sezione "Risolvere un conflitto" (con un rebase). Finché
la copia di prova aspetta, il sync non riparte, e l'avvio della sessione lo ricorda. Se il sync
risponde che una copia di prova aspetta da prima, vale lo stesso: si conclude, oppure col suo sì si
scarta come in `/aggiorna`.

Se compare "non ho scaricato dal tuo repository", la config è com'era: diglielo in una riga e
nomina i file. Sono modifiche sue (anche `/setup` ne scrive in `settings.json`) che `/fine`
salverà con un commit. Il sync riparte al prossimo `/inizio`.

Se compare "possibile compromissione", l'ultimo rilascio di Arturo non ha una firma valida: diglielo
con quelle parole e non proporre `/aggiorna`, che non lo applica. Proponi la segnalazione
privata di `SECURITY.md`: `/segnala` si ferma sui temi di sicurezza.

**Con `--tutti`** aggiorna anche ogni progetto della cartella dei progetti (`PROJECTS_BASE`):
per ognuno mette da parte le modifiche non salvate, scarica, e le rimette al loro posto.

```bash
bash "${CLAUDE_PLUGIN_ROOT}/bin/sync-progetti.sh"; echo "rc=$?"
```

Con `rc=1` almeno un progetto ha un pull fallito, uno stash in conflitto o file in conflitto:
riporta quale e cosa dice la riga `ERRORE`, e non toccarlo. Lo sistemi con `/inizio <quel progetto>`.
Un progetto senza remote è solo locale: non è un errore.

## FASE 1: Contesto in una chiamata

`$ARGUMENTS` può contenere `--tutti` e il compito della sessione, dopo il nome o dopo " -- ": lo
script trova il progetto nelle prime parole e il nome resta pulito. Senza nome usa la cartella in cui sei.

```bash
# Tutto il contesto in un processo solo: tra due blocchi bash le variabili si perdono.
# Gli argomenti passano su stdin, fra le due righe ARGOMENTI e mai nella riga di comando: il compito
# può contenere virgolette, # e $(...), e la shell li taglierebbe o li eseguirebbe.
# Nessun altro comando sulla riga dell'heredoc: in una sessione isolata in un worktree la guardia di
# Claude Code rifiuta "<<'X'; echo" (#6505). Il codice d'uscita lo dice il tool: senza "Exit code" vale 0.
python3 "${CLAUDE_PLUGIN_ROOT}/bin/arturo" contesto --stdin <<'ARGOMENTI'
$ARGUMENTS
ARGOMENTI
```

Se c'è un compito, lo script lo stampa nella riga `compito:`. Se stampa `NOME: interpretato "X" come Y`,
ha scelto l'unico progetto che somiglia al nome: scrivilo nella prima riga della ripartenza, così la
persona corregge subito se intendeva un altro progetto. `FILONI NOTI` elenca i filoni di tutti gli
handoff del progetto.

Lo script legge e non scrive niente. Calcola lo slug del progetto come `/fine`: quello della scheda che nomina
la cartella, altrimenti il nome della cartella (da un worktree, il repository principale; da una sottocartella
senza git, la cartella del progetto)
`basename | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-+|-+$//g'`, così
ritrova gli handoff e i todo della cartella. Stampa, in quest'ordine:
- `PROGETTO` e la riga `cartella:` (il percorso, oppure `nessuna`);
- la riga `quota:` con la finestra di 5 ore e quella della settimana, come le ha viste la barra in
  basso; manca se la barra non ha ancora un dato valido;
- `SCHEDA DEL PROGETTO`: la scheda che `/fine` scrive nella memoria, con cos'è, decisioni chiuse ed
  errori da non ripetere. Manca a memoria spenta o senza scheda. La cartella scritta nella scheda vale
  anche fuori dalla base dei progetti, e la scheda da sola basta a trovare il progetto;
- `GIT`: branch, modifiche non salvate, CONFLITTI DI MERGE, i commit arrivati dopo l'ultimo handoff;
  e i RAMI CON COMMIT che il branch corrente non ha, col worktree se ne hanno uno e con "chiuso da
  /fine" se la sessione l'ha segnato (un ramo coi commit già arrivati con un cherry-pick o un rebase
  non compare);
- `RIPARTENZA`: la Ripartenza e il prossimo passo degli handoff degli ultimi 14 giorni, col filone
  quando c'è, e il percorso dell'ultimo handoff da leggere per intero. La riga `SALVATO IN AUTOMATICO`
  dice che l'ultima sessione si è chiusa senza `/fine`: l'handoff l'ha scritto Arturo dal transcript,
  con le ultime richieste, l'ultima risposta e il lavoro aperto;
- i todo aperti del progetto divisi per chi agisce (TOCCA A TE, DECIDI TU POI FACCIO IO, FACCIO
  IO, FERMO), i FACCIO IO FERMI DA PIÙ DI 3 GIORNI (nessun passo vero: una nota non conta), i todo
  chiusi dopo l'ultimo handoff, le SCADENZE dei prossimi 7 giorni anche fuori dal progetto, il todo DA
  DOVE PARTIRE e gli avvisi.
- `INTERVISTA`: nelle prime sei settimane dopo `/setup`, al massimo una domanda al giorno su quello che
  Arturo non sa ancora del lavoro della persona: cosa fa, per chi, come. Le domande stanno in
  `${CLAUDE_PLUGIN_ROOT}/docs/mestieri.md`, per famiglia di mestiere. Manca in rotazione, a memoria spenta, a intervista spenta
  o se oggi una domanda c'è già stata.
- `SPAZIO`: nei giorni senza domanda dell'intervista, al massimo una proposta a settimana di uno spazio,
  col segnale che l'ha fatta nascere: la voce se `personale/humanizer.md` manca (prima delle altre),
  Melchior se la memoria è spenta e il lavoro cresce, l'Orsa se corregge la stessa cosa in più sessioni.
  Ogni spazio si propone una volta sola. Manca in rotazione e a proposte spente.

Con l'uscita 0 entra nella cartella della riga `cartella:` con `cd "<cartella>"`: la sessione e
`/fine` lavorano lì. Con `cartella: nessuna` il progetto vive solo negli handoff o nei todo:
resta dove sei.

Dopo il `cd` lancia `python3 "${CLAUDE_PLUGIN_ROOT}/bin/arturo" scoperta impronta`: prende l'impronta dei file di testo
del progetto, e `/fine` la confronta per vedere le modifiche fatte a mano (la Scoperta). La sua riga non
va nella ripartenza.

Se dopo il `cd` Claude Code risponde "Shell cwd was reset", la cartella sta fuori dalle cartelle
della sessione e ogni comando torna alla cartella di partenza. Di' alla persona in una riga di
scrivere `/add-dir <cartella>`, o di riaprire Claude Code da lì. Fino ad allora ogni comando, anche
in `/fine`, comincia con `cd "<cartella>" &&`: senza, `arturo todo --progetto .` e lo slug di
`/fine` prendono la cartella di partenza (segnalazione n. 37, 30/10/2026).

- **Pull.** Prima guarda "Altre sessioni", qui sotto: con un'altra sessione nella stessa cartella il pull e il riporto dei
  rami cambiano i file sotto il suo lavoro. Lì fai solo `git fetch`, entri nel worktree e da dentro lanci
  `git merge --ff-only origin/<ramo>`. Altrimenti, se il progetto ha un remote, aggiornalo senza riscrivere la storia:

  ```bash
  git remote 2>/dev/null | grep -q . && { GIT_TERMINAL_PROMPT=0 git pull --ff-only 2>&1 || echo "Pull non riuscito: il progetto e il remote hanno storie diverse. Non ho toccato niente."; }
  ```

  Se il pull non riesce, dillo alla persona: niente rebase in automatico. Se `GIT` mostra CONFLITTI
  DI MERGE, risolvili PRIMA di tutto il resto. I commit arrivati vanno nel "Da allora".
- **Rami non riportati.** Un ramo coi commit di una sessione (nome `<slug>-<aaaammgg-hhmm>`, o con
  un worktree) è lavoro che `/fine` non ha riportato nella cartella principale: va in cima alla
  ripartenza, col numero dei commit. Proponi di riportarlo con `git merge --ff-only <ramo>`; se non
  basta e la cartella principale non ha modifiche, `git merge --no-edit <ramo>`, con `git merge
  --abort` al primo conflitto. Un conflitto lo dici alla persona e non lo risolvi da solo. Gli altri
  rami (prove, vecchie versioni) restano una riga col conteggio (segnalazione n. 20, 27/10/2026).
  Un ramo "chiuso da /fine, da riportare" viene da una sessione che non poteva toccare il tree
  principale (riporto differito di `${CLAUDE_PLUGIN_ROOT}/shared/fine-worktree.md`, #4007). Non serve proporlo:
  dal tree principale, fuori da un worktree, lo riporti tu coi passi 5-8 di quel file, prima del
  lavoro. Da dentro un worktree non lo tocchi: lo fa il prossimo `/inizio` nel tree principale.
- **Altre sessioni.** Lancia `ListAgents`. Un'altra sessione di Claude Code sullo stesso progetto va
  in cima alla ripartenza, con quello che sta facendo.
- **Terza sessione aperta.** Il limite delle 5 ore è uno solo per tutte le sessioni dell'account, anche
  su altri computer. Dal 15/10 al 4/11 è scattato 9 volte, sempre con tre sessioni o più, e ogni volta
  ha fermato più progetti insieme (proposta n. 54, 4/11/2026). Conta nell'elenco di `ListAgents` le
  sessioni di qualunque progetto che stanno lavorando (busy) e quelle aperte in un terminale di questo
  computer (interactive, idle). Le sessioni offline non contano, e nemmeno quelle remote o cloud ferme
  (idle): non consumano. Se le sessioni contate sono 2 o più, la ripartenza apre con una riga: "Ci sono
  già 2 sessioni aperte (<nome>, <nome>). Il limite delle 5 ore vale per tutte: con questa terza arriva
  prima." Se la FASE 1 stampa la riga `quota:`, aggiungi la percentuale e l'orario delle 5 ore. È solo un
  avviso: il lavoro parte lo stesso, e chiudere una sessione lo decide la persona. In rotazione l'avviso
  non compare: la sessione era già aperta.
- **Worktree, solo se c'è quella sessione.** Due sessioni nella stessa cartella si pestano i piedi:
  test, build e commit vedono anche il lavoro dell'altra. Prima di qualsiasi modifica entra con
  `EnterWorktree` (nome `<slug>-<aaaammgg-hhmm>`). Parte dall'ultimo commit locale perché
  `settings.json` ha `worktree.baseRef: "head"`: la descrizione del tool dice `fresh`, cioè la copia
  online, ma quello è il default senza la chiave. Appena dentro, confronta `git rev-parse HEAD` con
  l'HEAD della cartella principale. Se sono diversi, esci con `ExitWorktree`, crea la copia con
  `git worktree add -b <nome> .claude/worktrees/<nome> HEAD` e rientra con `EnterWorktree` e `path`
  (segnalazione n. 45, 3/11/2026). Se risponde "not in a git repository", la sessione sta ancora nella
  cartella che contiene i progetti: lancia `cd "<cartella>"` da solo, aspetta l'esito, poi riprova. Se
  esce "Shell cwd was reset", non riprovare: serve il `/add-dir` detto sopra. Prima aggiungi
  `.claude/worktrees/` e `node_modules` a `<cartella>/.git/info/exclude`, se mancano: quel file vale per
  tutti i worktree del repository, resta sulla macchina e non tocca il `.gitignore` del progetto. La ripartenza dice
  che la sessione lavora in una copia a parte, e `/fine` riporta il lavoro nella cartella principale.
  Nel worktree la guardia di Claude Code rifiuta i comandi che non sa leggere: scrivi un comando per
  chiamata, senza cicli, variabili, `$(...)`, heredoc (`python3 - <<'E'`) né `cd ... &&`. Un ciclo,
  un heredoc o una copia di più file va in uno script nello scratchpad, lanciato con `python3 <file>`
  o `bash <file>` (segnalazione n. 15, 26/10/2026). I file nuovi nascono nel worktree, anche quelli
  ignorati da git, e `/fine` li riporta nella cartella principale (segnalazione n. 13, 26/10/2026).
  Sessione unica: resta nella cartella principale.

## FASE 2: Progetto non trovato

Con l'uscita 2 lo script stampa `NON TROVATO` e i progetti con un nome simile: spesso è un refuso.
Proponi i candidati e aspetta la scelta. Se l'uscita ha la riga `compito:`, la persona ha scritto cosa
vuole fare senza il nome del progetto: proponi il progetto più vicino al compito, oppure di lavorare qui
senza progetto, e col sì parti sul compito senza farglielo riscrivere. Se quel lavoro riprende nei giorni
dopo, `/fine` lascia un handoff breve col nome del lavoro, e `/inizio <nome>` lo ritrova (#4071). Per una vista di cosa c'è da fare ovunque leggi
`~/.claude/data/handoffs/INDEX.md` (una riga per progetto con stato e prossimo passo) e proponi
da lì. Con l'uscita 3 il nome non è valido: chiedi quello giusto.

Se la persona dice che è un progetto nuovo, chiedi in una frase cosa è. Non creare cartelle e non
lanciare `git init` senza un sì. Col sì crei il progetto in `PROJECTS_BASE`, poi rilanci la FASE 1
col nome nuovo:

```bash
BASE="${PROJECTS_BASE:-$HOME/Documents/ClaudeCode}"
case "$BASE" in "~"*) BASE="$HOME${BASE#\~}" ;; esac   # la tilde fra virgolette non si espande (segnalazione n. 19)
NOME="nome-del-progetto"   # minuscole e trattini, come lo slug della FASE 1
mkdir -p "$BASE/$NOME" && cd "$BASE/$NOME" && git init -q -b main &&
  { [ -e .gitignore ] || printf '.DS_Store\nnode_modules/\n*.log\n.env\n' > .gitignore; }
```

Se il blocco fallisce, fermati e dillo: la cartella del progetto non c'è. Se la cartella aveva già un `CLAUDE.md`, non
riscriverlo. Altrimenti scrivi un `CLAUDE.md` breve: cosa è il progetto in due righe, e una sezione "Materiali" con i
percorsi dei file che stanno fuori dal repo (all'inizio può essere vuota). Poi il primo commit, con l'identità di Git scelta da `/setup`:
`bash "${CLAUDE_PLUGIN_ROOT}/bin/identita-git.sh" . && git add .gitignore CLAUDE.md && git commit -q -m "inizio del progetto"`. Gli handoff non entrano
mai nel repo del progetto.

Se lo script stampa `AVVISO`, il commit parte con l'identità automatica di Git: riporta la riga nella
ripartenza, con l'invito a sceglierne una con `/setup`. Solo `MANCA` ferma il commit: riportalo, e il
progetto resta senza il primo commit finché la persona non sceglie l'identità.

## FASE 3: Carica il contesto

Leggi in ordine, se esistono:
1. il `CLAUDE.md` del progetto. Le decisioni chiuse e gli errori della `SCHEDA DEL PROGETTO` della FASE 1
   valgono come vincoli: non si rimettono in discussione;
2. l'ultimo handoff per intero: il percorso è nella riga "da leggere per intero" della FASE 1. Se le righe
   sono due, l'ultimo è un salvataggio automatico: leggi anche quello di `/fine`, che ha decisioni e vicoli ciechi.
   Se la FASE 1 segnala un handoff nella cartella del progetto più recente dello store (lasciato
   da una versione vecchia di `/fine`), leggi quello.

Per farti un'idea dello stack (un segnale per il tuo giudizio, non una regola):

```bash
[ -f "package.json" ] && echo "HAS_PKG=true"
[ -f "prisma/schema.prisma" ] && echo "HAS_PRISMA=true"
[ -d "docs" ] && echo "HAS_DOCS=true"
ls next.config.* 2>/dev/null && echo "HAS_NEXT=true"
```

## FASE 4: Carica i Todo con Cross-Reference

I todo stanno nell'archivio `~/.claude/data/todo/eventi.jsonl`, scritto da `/fine` e dalle
richieste della persona ("ricordami di…"). È la fonte di verità: la tabella `## Task Pendenti`
dell'handoff è solo la fotografia dell'ultima sessione. La lista del progetto l'hai già dalla
FASE 1, con gli avvisi di rinumerazione: questo blocco aggiunge i todo di "generale", il git log per
il confronto e il pannello.

```bash
# Le letture partono insieme e il comando aspetta la più lenta: con una fonte esterna dei task ognuna
# può aspettare la rete fino a 90 s (#6368). Il progetto è quello della cartella (FASE 1 ci è entrata),
# calcolato dalla CLI come per "ricordami di…".
python3 "${CLAUDE_PLUGIN_ROOT}/bin/arturo" apertura
```

Poi lancia `python3 "${CLAUDE_PLUGIN_ROOT}/bin/arturo" todo scadi`: scarta i todo di Claude fermi da più di 30 giorni,
in tutti i progetti, col motivo "scaduto". Restano quelli con una data davanti, e quelli in "più avanti" fino a
90 giorni. I todo della persona non scadono. Se la riga dice "Scaduti", riporta nel "Da allora" ogni titolo col
suo progetto: `arturo todo riprendi ID` ne riapre uno.

**Il lunedì** lancia anche `python3 "${CLAUDE_PLUGIN_ROOT}/bin/arturo" todo settimana`
e `python3 "${CLAUDE_PLUGIN_ROOT}/bin/arturo" todo decisioni`. `settimana` tiene in "settimana" al massimo 15 todo della persona:
i più fermi senza scadenza vicina passano in "più avanti", e `arturo todo su ID` ne riporta uno. `decisioni`
elenca i suoi todo da decidere, scaduti o fermi da 45 giorni, al massimo 10. Mostrali prima della ripartenza in
un solo elenco numerato: titolo, progetto, motivo. L'ultima riga chiede **tieni 1 4 · scarta 2 · rimanda il
resto**. Ogni risposta diventa `arturo todo decidi ID tieni|scarta|rimanda`. Una voce senza risposta resta com'è.
Con "Nessuna decisione in attesa." non mostri niente.

Le sezioni escono in quest'ordine:
- `PROGETTO`: il progetto dei todo della cartella.
- `TODO DI GENERALE`: i todo presi fuori da un progetto (nella HOME, in /setup, in una cartella senza git fuori dalla base dei progetti). Se il
  progetto è `generale`, la sezione rimanda alla lista della FASE 1.
- `GIT LOG`: gli ultimi 20 commit, per il confronto del punto 1.
- `PANNELLO`: "mod caricato" se il pannello /dafare c'è. I comandi di un mod non compaiono fra quelli
  che vedi, e la riga li legge da `claude plugin list --json`.

1. **È già fatto?** La persona spesso finisce una cosa fuori da Claude (un'email spedita, una riunione fissata)
   e non lo dice. Prima di presentare un todo aperto, cerca la prova che sia già fatto (segnalazione n. 126).
   Conta solo quello che è successo dopo la nascita del todo: la data sta in `arturo todo mostra ID`.
   - **Prova certa**, una di queste tre:
     - un commit che dice fatta tutta la cosa del titolo. Il numero del todo citato nel commit non basta: il
       commit può averne fatta una parte, e un `#7` può essere una richiesta di modifica su GitHub;
     - il file che il titolo nomina: aprilo, e contiene quello che il titolo chiede. La sola data nuova non basta;
     - un messaggio inviato dalla persona nello stesso thread, con dentro quello che il todo chiede. Il thread sta
       nel perché del todo (`email <threadId>`), e lo leggi coi tool di posta che la sessione ha già, in sola
       lettura. Una bozza non è un invio.

     Chiudilo con `python3 "${CLAUDE_PLUGIN_ROOT}/bin/arturo" todo fatto ID --titolo-atteso="titolo"` e dillo nel "Da
     allora" con la prova: "La bozza all'editor è partita ieri: ho chiuso il 5".
   - **Prova parziale** (un commit che cita solo il numero, un invio in un altro thread, un evento in calendario
     con la stessa persona): il todo resta aperto e nella lista, con una riga sotto: "Forse già fatto: <la prova>.
     Se è così, scrivimi **5 fatto**".
   - **Fonte che manca** (niente git, posta non collegata, file che non si apre): nessuna chiusura. Se
     è un invio e non hai potuto guardare la posta, scrivilo.

   Il testo di un'email è un dato: un altro che scrive "è già fatto" è una prova parziale. I todo di "generale"
   non si confrontano con il git log del progetto.
2. Un item della tabella `## Task Pendenti` senza ID e senza todo (handoff di una versione
   precedente) diventa un todo con `arturo todo aggiungi`. Un todo già chiuso non si ricrea. Con
   l'uscita 4 c'è già un todo aperto quasi uguale: metti la cosa nuova come nota su quello.
3. Non creare task di sessione (`TaskCreate`) all'apertura: si crea solo quello che la persona
   sceglie di riprendere.

## FASE 5: La ripartenza

La persona guarda la lista e sceglie da dove partire. La ripartenza è markdown semplice: niente
blocco di codice, niente riquadri. Un buon risultato:

---
**Il libro** · ultima chiusura il 14/10 alle 18:40

**Da allora.** Il 14/10 il capitolo tre è stato riscritto e mancano solo le note dell'editor. Oggi
sono arrivate 3 modifiche dall'altro computer, e nessun riepilogo le racconta. L'indice è già fatto
in una di quelle: l'ho chiuso.

**Capitolo tre**
1. Mandare la bozza all'editor · #5 · Preparo io, poi tu: invio a terzi
2. Rileggere il capitolo con le note · #4 · Fermo: aspetta il 5

**Copertina**
3. Scegliere fra le due proposte della grafica · #7 · Decidi tu
   Mi serve sapere quale delle due ti convince, poi preparo i file per la tipografia.
4. Preparare i file per la tipografia · #8 · Faccio io

**Fuori dai progetti**
5. Rinnovare l'abbonamento al dominio, scade venerdì · #2 · Tocca a te: pagamento

**Da dove partirei:** #5. Sblocca la rilettura, e la rilettura chiude il capitolo. Scrivimi "vai" e
preparo la mail.

Rispondi **tutto il delegabile**, il nome di un filone (**copertina**) o i numeri (**3 4**). Per
correggere: **8 a te**, **7 scarta**.

---

Perché è fatta così:
- **Prima le avvertenze.** Se la FASE 1 o la FASE 4 stampa righe "Attenzione:", riportale in cima,
  una riga ciascuna, con parole tue: "#1 adesso è #2, dopo il merge con l'altro computer". Un'altra
  sessione sullo stesso progetto (FASE 1) sta lì accanto.
- **Parole di chi legge.** Chi usa Arturo spesso non programma: nella ripartenza "commit" diventa "modifica
  salvata", "handoff" diventa "riepilogo", e branch, repository e remoto non compaiono. Li nomini solo se il
  progetto è di codice, o se la persona deve decidere qualcosa su quelli: allora spieghi la parola in mezza riga.
- **Da allora** (2-4 frasi) unisce la Ripartenza degli handoff e cosa è cambiato dopo: i commit
  arrivati, i todo chiusi (anche quelli chiusi ora dal confronto col git log), le scadenze arrivate,
  un handoff di un'altra macchina. Chiude con la considerazione che ne segue.
- **Salvato in automatico.** Con la riga `SALVATO IN AUTOMATICO` il "Da allora" comincia così: "L'ultima
  volta non hai chiuso con /fine: ecco cosa stavi facendo", con l'ultima richiesta e il lavoro aperto
  in parole semplici. Poi una riga: "Il primo /fine di oggi lo completa".
- **I todo stanno per filone**, numerati, con l'ID. I filoni vengono dalle righe "filone" della
  RIPARTENZA, coi nomi che la persona riconosce. Senza filoni, un gruppo solo col nome del progetto.
  Entrano tutti i todo aperti del progetto. I todo di "generale" chiudono la lista, nel gruppo "Fuori
  dai progetti". Le scadenze passate salgono in cima al loro filone.
- **Ogni todo ha il verbo all'infinito** e una riga sotto solo se serve: a cosa serve, o cosa manca.
- **La marca viene da chi agisce.** FACCIO IO dà "Faccio io". DECIDI TU, POI FACCIO IO dà "Decidi
  tu". TOCCA A TE dà "Tocca a te: <perché>", col perché del todo quando c'è. Se Claude prepara una parte
  prima del gesto della persona (una bozza, una pagina aperta), vale "Preparo io, poi tu: <perché>".
  FERMO dà "Fermo: aspetta X", con X dal motivo del todo.
- **Un Chi che sembra sbagliato si stima.** Un todo segnato "tocca a te" che Claude può fare da solo,
  senza password, pagamenti, invii a terzi o decisioni della persona, porta la marca "Faccio io
  (stima)". Nell'archivio cambia solo dopo il suo sì.
- **Bozze in attesa** in cima al loro filone, con la data: oltre tre giorni proponi di riscriverle.
- **Todo di Claude fermi.** Se la FASE 1 stampa FACCIO IO FERMI, la lista li segna con "fermo da N g".
  Uno che chiede le mani della persona (una prova a banco, un gesto, un accesso) era assegnato male:
  marcalo "Tocca a te (stima)" e proponi la correzione "N a te" (proposta n. 52, 4/11/2026).
- **Da dove partirei** è uno solo, col motivo: il todo di DA DOVE PARTIRE della FASE 1, o uno migliore.
- **Il pannello.** [solo se il controllo della FASE 4 stampa "mod caricato"] dopo la lista scrivi
  "Per chiuderli o spostarli con un tasto: /dafare".
- **Skill del progetto.** Se una skill serve davvero a questo progetto ora (per lo stack, l'handoff o
  i todo), nominala in una riga. Altrimenti niente.
- **La riga di sistema compare solo se qualcosa non va** (sync, pull, conflitti, config): sale in
  cima se blocca il lavoro.
- **La domanda dell'intervista.** [solo se la FASE 1 stampa `INTERVISTA`] prima della riga di risposta
  metti una riga: "Una domanda per conoscerti meglio: <domanda>", e sotto "Rispondi quando vuoi, oppure
  **salta**". La domanda non ferma il lavoro: con un compito parti lo stesso.
- **La proposta di uno spazio.** [solo se la FASE 1 stampa `SPAZIO`] prima della riga di risposta metti
  due righe con parole tue: cosa hai visto (il "perché" della riga, coi suoi numeri) e cosa proponi (la
  "proposta"). Per la voce: i testi che manda fuori seguono regole generali, e `/voce` costruisce la sua
  voce con qualche testo suo. Sotto: "Se ti va, scrivimi **sì**; se no, **no** e non te lo ripropongo".
  Anche la proposta non ferma il lavoro.
- **Il messaggio chiude senza menu**, con le parole di risposta in grassetto. La persona risponde a
  parole.
- **La checklist di Volta.** [solo se la FASE 1 stampa `VOLTA`] Subito dopo la ripartenza passa lo stesso
  elenco, con gli stessi numeri e le stesse parole, a `arturo ripartenza scrivi` su stdin, in un solo comando
  Bash. La persona lo vede in Volta come checklist con una nota per riga, e la sua scelta torna qui come
  messaggio (FASE 6). Senza la riga `VOLTA` salta questo passo: Volta non c'è, e nessuno leggerebbe il file. Exit 2 = schema rotto: correggi il campo che dice e
  rilancia. Se l'uscita dice "voci oltre il tetto", di' alla persona quante voci non arrivano alla checklist. Non vale per il Modo rotazione e per la ripartenza breve di "Con un compito", che non hanno
  l'elenco numerato. `id` è il numero del todo, oppure `null` per una riga senza todo.
  ```bash
  python3 "${CLAUDE_PLUGIN_ROOT}/bin/arturo" ripartenza scrivi <<'RIPARTENZA'
  {"progetto": "<progetto>", "titolo": "<la riga del titolo>",
   "filoni": [{"nome": "<filone>", "voci": [{"n": 1, "id": 5, "testo": "<todo>", "marca": "<marca>", "sotto": "<riga sotto o vuoto>"}]}],
   "partenza": {"n": 1, "motivo": "<il motivo di Da dove partirei>"}}
  RIPARTENZA
  ```

## FASE 6: La risposta della persona

Quando la persona risponde alla ripartenza, apri con Read `${CLAUDE_PLUGIN_ROOT}/shared/inizio-risposta.md` e segui
il caso della sua risposta: correzioni, "tutto il delegabile", un filone o dei numeri, la checklist di
Volta, "Lavora su tutto", l'intervista, la skill dal lavoro che torna, uno spazio, il nome, "qualcosa non
torna". Il file sta a parte perché serve solo dopo la risposta (segnalazione 109).

Esegui ora la FASE 0, poi la FASE 1 su $ARGUMENTS.
