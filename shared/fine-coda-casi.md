# La coda di /fine: i passi, le uscite e i casi

`arturo chiusura chiudi` stampa questo file quando la coda (`bin/fine-coda.py`) esce con un codice diverso da 0 o
se stampa `SKILL TUE NON SALVATE`, `FILE TUOI NON SALVATI` o `SEGRETO`, o se la persona ha
`~/.claude/personale/fine-coda.py` (le sue aggiunte). Dal 5/12/2026 le uscite stanno qui e non in
`commands/fine.md`, per tenere il comando sotto i 20 KB.

## Le uscite

La coda trova l'handoff dalla riga "- Sessione:" (un altro con `--handoff <percorso>`; attribuzione dei
commit con `--trailer "<riga>"`). Confronta lo stat di ogni commit (`-- commit <hash> --`) e le righe rimaste
fuori coi file della sessione. L'ultima riga (`coda: ...`) serve a te: in chiusura dici solo cosa non è riuscito.
- **rc=1**: gate rosso, niente commit. In rotazione anche `ROTAZIONE rossa`: l'handoff chiede alla persona
  `/clear` e `/inizio`. Riscrivi il passo dopo ("io faccio <passo>") e rilancia.
- **rc=4**: rebase a metà, config rotta, marcatori di conflitto o blocco delle tue aggiunte, niente commit.
  Con rc=1 e rc=4 leggi la riga, sistema e rilancia.
- **rc=5**: la coda ha ricevuto un'opzione che non conosce, non ha fatto niente: correggi il comando.
- **rc=6**: `git add` o `git commit` falliti, la riga dice perché.
- **rc=3**: le tue aggiunte dicono che un servizio è giù, il resto è fatto.
- **rc=7**: la guardia dei segreti trova una chiave nello stage (niente commit) o nei commit da spingere
  (niente push). Non aggirarla: leggi il caso `SEGRETO` qui sotto.
- **rc=8**: un'altra `/fine` tiene la config da più di cinque minuti, niente commit. Rilancia quando
  finisce. Se nessuna `/fine` è in corso, cancella il lucchetto che la riga nomina e rilancia.
- **rc=9**: fatto a metà. I commit ci sono, ma il push, l'indice o la retention non sono riusciti: la riga
  `fatto a metà:` dice cosa manca. Rilancia la coda una volta; se resta 9, in rotazione non ruotare e dillo.

La coda si può rilanciare senza danni, e un push fallito si ritenta.

**Il sandbox dei comandi.** Un todo o un handoff che il sandbox ferma con `Operation not permitted` vuol dire
una config di prima dell'aggiornamento: il sandbox lascia scrivere solo `~/.claude/data` (segnalazione n. 81).
Rilancia quel comando fuori dal sandbox e dillo nella chiusura.

## Cosa fa la coda, in ordine

1. Si ferma se `~/.claude` è a metà di un rebase o se `hooks/controlla-config.py` la trova rotta: una
   config rotta committata arriverebbe su tutte le macchine.
2. Ripete il gate dell'handoff. Senza handoff della sessione salta gate, retention e indice e fa solo il
   sync della config. In rotazione (`--leggero` o `--rotazione`) si ferma anche se l'handoff chiede alla
   persona `/clear` e `/inizio`: in rotazione li fa il tool `ruota`. Con `ARTURO_ROTAZIONE=0` tace.
3. Sposta nel cestino gli handoff che `arturo chiusura prepara` ha mostrato in uscita e rigenera l'indice.
4. Aggiunge al commit i file di Arturo e gli handoff. CLAUDE.md, `personale/`, todo e memoria entrano
   solo se il remote della config risulta privato a `gh`. Mai lucchetti, log delle letture della
   memoria, copie `.bak-*` e indice della memoria. Verso un remote non privato, nelle cartelle di Arturo
   (`commands`, `bin`, `hooks` e le altre) entrano solo i file già salvati in git.
5. Ferma il commit se un file in stage ha i marcatori di conflitto.
6. Ferma il commit se la guardia dei segreti trova una chiave nelle righe nuove dello stage (exit 7).
7. Fa due commit: la memoria a parte ("memoria: applicata da /fine"), così si annulla da sola, poi il sync.
8. Ferma il push se la guardia trova una chiave nei commit che il remote non ha ancora (exit 7).
9. Verso un remote che non risulta privato non fa il push se un commit in attesa porta `CLAUDE.md`, `personale/`,
   handoff, todo o memoria (caso `FILE PERSONALI` qui sotto, exit 9).
10. Fa il push. Se il push è rifiutato, rifà i commit sopra quelli del remote in una copia di prova dentro
   `.git`, mai nei file che Claude Code sta leggendo, e riprova una volta. In `~/.claude` arriva solo una
   copia integra. Con un conflitto vero, o con un file modificato qui che il remote cambia, `~/.claude` resta
   com'era, i commit restano in locale e la riga dice "push non riuscito" col motivo (exit 9, fatto a metà). Non pusha
   se origin è il repository pubblico di Arturo.

## SEGRETO (exit 7)

La coda nomina il file e il tipo di chiave, mai il valore. Commit e push partono da uno script: la guardia
dei comandi Bash non li vede, e per questo la coda fa lo stesso controllo.
- **Chiave vera**: toglila dal file e mettila nel vault o in una variabile d'ambiente. Se sta già in un
  commit non spinto, toglila anche da lì (`git -C ~/.claude log origin/main..HEAD` elenca quei commit).
  Poi rilancia la coda.
- **Falso allarme** (una chiave finta di un test): fai tu il commit o il push a mano. La guardia dei comandi
  chiede conferma alla persona, e la decisione resta sua.
- **La guardia non si carica**: manca `hooks/commit-secret-gate.py`. Reinstalla Arturo con `/aggiorna`.

## FILE PERSONALI (exit 9)

Il repository della config non risulta privato, e un commit non ancora spinto porta file personali: fatti a mano, o
quando il repository era privato. I commit restano su questa macchina. Dillo alla persona coi nomi dei file, e chiedi:
- **Il repository doveva essere privato**: lo rende privato lei su GitHub, e la coda dopo fa il push.
- **`gh` non risponde** (visibilità sconosciuta): di solito è la rete o il login, `gh auth status` lo dice.
- **Li vuole pubblici**: col suo sì il push lo fai a mano, `git -C ~/.claude push origin main`.

## FILE TUOI NON SALVATI

Come per le skill qui sotto: sono file nuovi della persona nelle cartelle di Arturo (un comando, un hook,
uno script). Il repository della config non risulta privato, quindi restano su questa macchina. Col suo sì
li pubblichi con `git -C ~/.claude add -- <file>`, poi commit e push.

## SKILL TUE NON SALVATE

Dillo alla persona con i nomi delle skill: il repository della sua config non risulta privato, e
pubblicarle lì le rende visibili a tutti. L'elenco porta le skill nuove e quelle sue già salvate che la
sessione ha modificato, per esempio con una correzione. Chiedi se vuole pubblicarle. Col suo sì, per ognuna:
1. `git -C ~/.claude add -- skills/<nome>`;
2. `git -C ~/.claude commit -m "skill <nome>"`;
3. `git -C ~/.claude push origin main`.

Senza sì restano su questa macchina, e il prossimo `/fine` lo ricorda.

## Le tue aggiunte

Se esiste `~/.claude/personale/fine-coda.py`, la coda lo lancia due volte: dopo l'indice
(`"fase": "dopo-index"`) e prima del commit (`"fase": "prima-commit"`). Gli aggiornamenti di Arturo
non lo toccano.

- **Ingresso**: su stdin un JSON con fase, handoff, slug, radice, i file in stage, `leggero`, `rotazione`
  e gli argomenti scritti dopo `--` nel comando della coda.
- **Uscita**: una riga JSON `{"esiti": [...], "path": [...], "blocca": null}`. Gli esiti finiscono
  nella riga `coda:`. I path entrano nel commit, solo verso un remote privato: quelli sotto `data/memory`
  nel commit della memoria, gli altri nel commit di sync.
- **Solo i tuoi path**: con `--solo-percorsi` la coda non aggiunge per cartella. Entrano l'handoff,
  l'indice, il segno del fine completo, le uscite della retention e i path del tuo script. Serve se tieni
  più sessioni sulla stessa config: il lavoro a metà delle altre resta fuori dal commit.
- **Exit**: 0 fatto, 3 servizio giù, 4 blocca. La coda risponde con lo stesso codice: con 3 il resto è
  fatto, con 4 non parte nessun commit.
