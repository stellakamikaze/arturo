# /inizio · i casi

`arturo avvio` stampa da qui, in fondo alla sua uscita, solo le sezioni dei casi capitati a questo avvio: il titolo
di una sezione è il nome che cerca `bin/avvio.py`. Leggi questo file a mano solo se una sezione manca nell'uscita.

## Onboarding gws

`gws` non è un progetto. Leggi `$ARTURO_CODICE/docs/onboarding/gws.md`. Proponi prima la strada semplice, i connettori di
claude.ai (sezione 0): la persona li attiva su claude.ai, riapre Claude Code e tu controlli con `/mcp` che ci siano.
Passa alla Google Workspace CLI (installazione, progetti GCP, config dir, login, alias, verifica) solo se la persona
vuole più account, i comandi `gws` nel terminale, o se i connettori non sono disponibili per lei. I comandi
verificabili li esegui tu, quelli interattivi (login nel browser) li chiedi a lei. Alla fine esegui la checklist della
strada scelta. Poi FERMATI: niente ripartenza.

## Config rotta

Fermati: spiega alla persona il problema in parole semplici e proponi il comando che la riga `CONFIG ROTTA`
suggerisce. Non lavorare su una config rotta: le guardie potrebbero essere spente.

## Conflitto nella config

Due computer della persona hanno cambiato le stesse righe della config. La sua `~/.claude` è com'era: il conflitto
aspetta nella copia di prova stampata. Proponile di risolverlo subito come in `/aggiorna`, sezione "Risolvere un
conflitto" (con un rebase). Finché la copia di prova aspetta, il sync non riparte. Se la copia aspetta da prima vale
lo stesso: si conclude, oppure col suo sì si scarta come in `/aggiorna`.

## Config non scaricata

La config è com'era: dillo in una riga e nomina i file. Sono modifiche della persona (anche `/setup` ne scrive in
`settings.json`), che `/fine` salva con un commit. Il sync riparte al prossimo `/inizio`.

## Possibile compromissione

L'ultimo rilascio di Arturo non ha una firma valida: dillo con quelle parole e non proporre `/aggiorna`, che non lo
applica. Proponi la segnalazione privata di `SECURITY.md`: `/segnala` si ferma sui temi di sicurezza.

## Tutti i progetti

Almeno un progetto ha un pull fallito, uno stash in conflitto o file in conflitto: riporta quale e cosa dice la riga
`ERRORE`, e non toccarlo. Lo sistemi con `/inizio <quel progetto>`. Un progetto senza remote è solo locale: non è un errore.

## Nome non valido

Chiedi alla persona il nome giusto del progetto, poi rilancia l'avvio.

## Progetto non trovato

Spesso è un refuso: proponi i progetti simili e aspetta la scelta. Con la riga `compito:` la persona ha scritto cosa
vuole fare senza il nome del progetto: proponi il progetto più vicino al compito, oppure di lavorare qui senza
progetto, e col sì parti sul compito senza farglielo riscrivere. Se quel lavoro riprende nei giorni dopo, `/fine` lascia
un handoff breve col nome del lavoro, e `/inizio <nome>` lo ritrova (#4071). Per una vista di cosa c'è da fare ovunque
leggi `~/.claude/data/handoffs/INDEX.md` (una riga per progetto con stato e prossimo passo) e proponi da lì.

Se la persona dice che è un progetto nuovo, chiedi in una frase cosa è. Non creare cartelle e non lanciare `git init`
senza un sì. Col sì crei il progetto in `PROJECTS_BASE`, poi rilanci l'avvio col nome nuovo:

```bash
BASE="${PROJECTS_BASE:-$HOME/Documents/ClaudeCode}"
case "$BASE" in "~"*) BASE="$HOME${BASE#\~}" ;; esac   # la tilde fra virgolette non si espande (segnalazione n. 19)
NOME="nome-del-progetto"   # lo slug: tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-+|-+$//g'
mkdir -p "$BASE/$NOME" && cd "$BASE/$NOME" && git init -q -b main &&
  { [ -e .gitignore ] || printf '.DS_Store\nnode_modules/\n*.log\n.env\n' > .gitignore; }
```

Se il blocco fallisce, fermati e dillo: la cartella del progetto non c'è. Se la cartella aveva già un `CLAUDE.md`, non
riscriverlo. Altrimenti scrivi con Write un `CLAUDE.md` breve: cosa è il progetto in due righe, e una sezione
"Materiali" con i percorsi dei file che stanno fuori dal repo (all'inizio può essere vuota). Poi il primo commit, con
l'identità di Git scelta da `/setup`:
`bash "$ARTURO_CODICE/bin/identita-git.sh" . && git add .gitignore CLAUDE.md && git commit -q -m "inizio del progetto"`. Gli
handoff non entrano mai nel repo del progetto.

Se lo script stampa `AVVISO`, il commit parte con l'identità automatica di Git: riporta la riga nella ripartenza, con
l'invito a sceglierne una con `/setup`. Solo `MANCA` ferma il commit: riportalo, e il progetto resta senza il primo
commit finché la persona non sceglie l'identità.

## Con un compito

La ripartenza esce breve: il titolo, "Da allora" in una o due frasi, una riga per filone col numero di todo e quanti
sono "Faccio io". Al posto di "Da dove partirei" scrivi "Oggi: <compito>", con l'ID del todo che lo copre se esiste.
Con FACCIO IO FERMI nel contesto aggiungi una riga: "Todo di Claude fermi da più di 3 giorni: #12 (7 g), #13 (5 g).
Dopo il compito ne chiudo uno breve, o chiedo se toglierlo." A compito finito mantieni la promessa: riprendine uno, o
chiedi alla persona se scartarlo o passarlo a lei. Se il compito è ambiguo o a più passi, carica `prompt-master` col
tool `Skill` e mostra il brief. Poi parti senza aspettare una scelta.

## Modo rotazione

La sessione l'ha aperta il mod `rotazione`, dopo un `/fine --rotazione`: la persona non ha scritto niente e il lavoro
continua da solo.
- La ripartenza è una frase completa, col progetto, il compito e, se c'è un piano, il passo: "Riprendo il libro dal
  terzo passo su cinque: rileggo il capitolo tre con le note dell'editor". Niente elenco di todo e niente riga di
  risposta. Una seconda frase solo per un fatto che cambia il lavoro: modifiche di un'altra sessione, un conflitto, una
  scadenza arrivata. I FACCIO IO FERMI stanno in una riga sola, con ID e giorni: qui il compito nuovo li scavalca.
  L'avviso della terza sessione aperta non compare: la rotazione non apre una sessione in più.
- Subito dopo la frase "Riprendo…" di' alla persona che le sue richieste di prima non sono perse: la rotazione pulisce
  lo schermo, e chi torna trova solo la ripresa (segnalazione n. 159). Una frase sola, presa da Ripartenza, Decisioni e
  todo dell'ultimo handoff: quali richieste hai ricevuto, quali sono fatte e quali restano. "Le tue richieste di prima
  sono salvate: il capitolo due è corretto, restano l'indice e la nota all'editor." Non scrivere il percorso di un file:
  se la persona le vuole rivedere, gliele racconti tu.
- Se l'handoff ha la riga `- Piano: <percorso>`, leggi il piano e prendi lo step dopo quello fatto.
- `prompt-master` in rotazione non si carica: il brief pieno l'ha avuto lo step prima, e la skill si carica al primo
  messaggio vero della persona. La ripartenza porta solo la riga "Brief: <compito>". Poi parti subito.
- Il compito porta "fatto quando" e una prova: prima di dirlo chiuso rifai la prova adesso e mostrane l'esito. Vale ciò
  che vedi, non ciò che l'handoff dice già fatto. Se la prova manca, scrivila tu in una riga prima di partire.
- A compito chiuso vale di nuovo `/fine --rotazione`, e il giro riparte; se resta solo una domanda alla persona, la
  sessione resta aperta e ruota dopo la risposta.
- Con la riga `in attesa: <domanda>` non parti: la sessione di prima ha fatto una domanda alla persona dopo la
  rotazione, e la risposta non è arrivata (segnalazione n. 65). La ripartenza è la frase "Riprendo…" e sotto la domanda,
  con le parole di risposta in grassetto. Aspetti la risposta prima di ogni lavoro.

## Todo scaduti

Arturo ha scartato da solo i suoi todo fermi da più di 30 giorni. Riporta nel "Da allora" ogni titolo col suo progetto:
`arturo todo riprendi ID` ne riapre uno. I todo della persona non scadono.

## Il lunedì

Mostra le DECISIONI DEL LUNEDÌ prima della ripartenza, in un solo elenco, ogni riga aperta dall'ID: titolo, progetto, motivo. Sono i
todo della persona da decidere, scaduti o fermi da 45 giorni. L'ultima riga chiede **tieni 12 15 · scarta 13 · rimanda il
resto**. Ogni risposta diventa `python3 "$ARTURO_CODICE/bin/arturo" todo decidi ID tieni|scarta|rimanda`. Una voce senza
risposta resta com'è. `arturo todo su ID` riporta in "settimana" un todo passato a "più avanti".

## Todo di Claude fermi

La lista li segna con "fermo da N g". Uno che chiede le mani della persona (una prova a banco, un gesto, un accesso) era
assegnato male: marcalo "Tocca a te (stima)" e proponi la correzione "N a te" (proposta n. 52, 4/11/2026).

## Conflitti di merge

Il progetto ha file in conflitto: risolvili PRIMA di tutto il resto, e dillo alla persona in parole semplici.

## Entrare nella cartella

Lancia da solo il comando `cd` della riga `ENTRA`: la sessione e `/fine` lavorano lì. Se Claude Code risponde
"Shell cwd was reset", la cartella sta fuori da quelle della sessione e ogni comando torna alla cartella di partenza. Di' alla
persona in una riga di scrivere `/add-dir <cartella>`, o di riaprire Claude Code da lì. Fino ad allora ogni comando,
anche in `/fine`, comincia con `cd "<cartella>" &&`: senza, `arturo todo --progetto .` e lo slug di `/fine` prendono la
cartella di partenza (segnalazione n. 37, 30/10/2026).

## Rami non riportati

Un ramo coi commit di una sessione (nome `<slug>-<aaaammgg-hhmm>`, o con un worktree) è lavoro che `/fine` non ha
riportato nella cartella principale: va in cima alla ripartenza, col numero delle modifiche. Proponi di riportarlo con
`git merge --ff-only <ramo>`; se non basta e la cartella principale non ha modifiche, `git merge --no-edit <ramo>`, con
`git merge --abort` al primo conflitto. Un conflitto lo dici alla persona e non lo risolvi da solo. Gli altri rami
(prove, vecchie versioni) restano una riga col conteggio (segnalazione n. 20, 27/10/2026). Se il ramo è quello di
un'altra sessione viva, non toccarlo.

Un ramo "chiuso da /fine, da riportare" viene da una sessione che non poteva toccare il tree principale (riporto
differito di `$ARTURO_CODICE/shared/fine-worktree.md`, #4007). Non serve proporlo: dal tree principale, fuori da un worktree,
lo riporti tu coi passi 5-8 di quel file, prima del lavoro. Da dentro un worktree non lo tocchi: lo fa il prossimo
`/inizio` nel tree principale.

## Altra sessione sul progetto

Va in cima alla ripartenza, con quello che sta facendo. Due sessioni nella stessa cartella si pestano i piedi: test,
build e commit vedono anche il lavoro dell'altra. Se la riga `SESSIONI` chiede `ListAgents`, lancialo: senza un'altra
sessione sul progetto questa sezione non serve.

**Worktree.** Prima di qualsiasi modifica entra con `EnterWorktree` (nome `<slug>-<aaaammgg-hhmm>`). Parte dall'ultimo
commit locale perché `settings.json` ha `worktree.baseRef: "head"`: la descrizione del tool dice `fresh`, cioè la copia
online, ma quello è il default senza la chiave. Appena dentro, confronta `git rev-parse HEAD` con l'HEAD della cartella
principale. Se sono diversi, esci con `ExitWorktree`, crea la copia con
`git worktree add -b <nome> .claude/worktrees/<nome> HEAD` e rientra con `EnterWorktree` e `path` (segnalazione n. 45,
3/11/2026). Dopo il solo `git fetch` dell'avvio, da dentro lancia `git merge --ff-only origin/<ramo>`. Se risponde "not
in a git repository", la sessione sta ancora nella cartella che contiene i progetti: lancia `cd "<cartella>"` da solo,
aspetta l'esito, poi riprova; dopo un "Shell cwd was reset" non riprovare, serve `/add-dir`.

Prima aggiungi `.claude/worktrees/` e `node_modules` a `<cartella>/.git/info/exclude`, se mancano: quel file vale per
tutti i worktree del repository, resta sul computer e non tocca il `.gitignore` del progetto. La ripartenza dice che la
sessione lavora in una copia a parte, e `/fine` riporta il lavoro nella cartella principale.

Nel worktree la guardia di Claude Code rifiuta i comandi che non sa leggere: scrivi un comando per chiamata, senza
cicli, variabili, `$(...)`, heredoc (`python3 -I - <<'E'`) né `cd ... &&`. Un ciclo, un heredoc o una copia di più file va
in uno script nello scratchpad, lanciato con `python3 <file>` o `bash <file>` (segnalazione n. 15, 26/10/2026). I file
nuovi nascono nel worktree, anche quelli ignorati da git, e `/fine` li riporta nella cartella principale (segnalazione
n. 13, 26/10/2026).

## Salvato in automatico

L'ultima sessione si è chiusa senza `/fine`: l'handoff l'ha scritto Arturo dalla conversazione. Il "Da allora" comincia
così: "L'ultima volta non hai chiuso con /fine: ecco cosa stavi facendo", con l'ultima richiesta e il lavoro aperto in
parole semplici. Poi una riga: "Il primo /fine di oggi lo completa".

## Domanda dell'intervista

La domanda è nella sezione `INTERVISTA`. Prima della riga di risposta metti una riga: "Una domanda per conoscerti meglio: <domanda>", e sotto "Rispondi quando
vuoi, oppure **salta**". La domanda non ferma il lavoro: con un compito parti lo stesso.

## Proposta di uno spazio

Prima della riga di risposta metti due righe con parole tue: cosa hai visto (il "perché" della riga `SPAZIO`, coi suoi
numeri) e cosa proponi (la "proposta"). Per la voce: i testi che manda fuori seguono regole generali, e `/voce`
costruisce la sua voce con qualche testo suo. Sotto: "Se ti va, scrivimi **sì**; se no, **no** e non te lo ripropongo".
Anche la proposta non ferma il lavoro.

## Proposte di todo

La sezione `PROPOSTE CHE ASPETTANO UN SÌ` porta le cose che Arturo vorrebbe segnare e che la persona non ha chiesto: non sono
todo. Prima della riga di risposta mettile tutte insieme, una riga ciascuna col suo numero e parole tue, poi: "Queste
cose non me le hai chieste. Quali tengo? **tutte**, i numeri (**P4 P6**) o **nessuna**: quelle che non nomini le lascio perdere".
Non entrano fra i todo della lista né nella checklist di Volta. La domanda non ferma il lavoro: con un compito parti lo stesso.

Alla risposta lancia `python3 "$ARTURO_CODICE/bin/arturo" todo accetta P4 P6` e `arturo todo rifiuta` con le altre, col suo motivo in
`--motivo` se lo dice. Se il comando dice che un genere si è spento, riportalo in una riga. Senza una risposta sulle proposte non
rifiutare niente: tornano al prossimo avvio, e dopo 30 giorni escono da sole.

## Il pannello

Dopo la lista scrivi "Per chiuderli o spostarli con un tasto: /dafare".

## Checklist di Volta

Con almeno tre voci nella lista, subito dopo la ripartenza passa lo stesso elenco, con gli stessi numeri e le stesse
parole, a `arturo ripartenza scrivi` su stdin, in un solo comando Bash. La persona lo vede in Volta come checklist con
una nota per riga, e la sua scelta torna qui come messaggio. Se il comando è rifiutato non riprovare: basta la lista.
Exit 2 = schema rotto: correggi il campo che dice e rilancia. Se l'uscita dice "voci oltre il tetto", di' alla persona
quante voci non arrivano alla checklist. `n` e `id` sono tutti e due il numero del todo. Per
una riga senza todo `id` è `null` e `n` è il primo numero libero dopo l'ID più alto.

```bash
python3 "$ARTURO_CODICE/bin/arturo" ripartenza scrivi <<'RIPARTENZA'
{"progetto": "<progetto>", "titolo": "<la riga del titolo>",
 "filoni": [{"nome": "<filone>", "voci": [{"n": 5, "id": 5, "testo": "<todo>", "marca": "<marca>", "sotto": "<riga sotto o vuoto>"}]}],
 "partenza": {"n": 5, "motivo": "<il motivo di Da dove partirei>"}}
RIPARTENZA
```
