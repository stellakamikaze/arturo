# Manutenzione di Arturo

Per chi mantiene Arturo e per chi ne fa un fork. Le regole sono poche e deliberate.

## Due branch

- **`dev`**: lo sviluppo quotidiano. Ogni modifica entra qui.
- **`main`**: il canale di rilascio. È il branch che ricevono gli utenti con
  `git clone` e `/aggiorna`: deve contenere solo versioni che funzionano.

## La roadmap

`ROADMAP.md` è la mappa unica del lavoro su Arturo, e il sito la pubblica in `/roadmap/`.
- Una sessione che sviluppa Arturo parte da una voce della roadmap. Se il lavoro non sta in nessuna voce, la voce si aggiunge prima.
- Il `/fine` di quella sessione aggiorna la riga "Stato" della voce e la data in testa ("Aggiornata il AAAA-MM-GG").
- I task della voce stanno nel commento `<!-- task: ... -->`, che il sito non mostra.
- L'ancora di una voce (`{#plugin}`) non cambia mai, perché i commenti del sito sono legati a lei. Una voce chiusa passa in "Uscito di recente" e la sua ancora non si riusa.
- Prima di aggiornare una voce, leggi i commenti delle persone su quella voce (pagina `/sviluppo/roadmap/`).
- Il testo è per chi usa Arturo: frasi semplici, niente nomi di persone, niente cifre.
- Niente nomi di persone né id di installazioni anche in `NOVITA.md`, nei commenti, nei test e negli esempi: una
  segnalazione si cita col numero ("segnalazione n. 23"), un'installazione con un id finto (review del 7/11/2026,
  finding 95 e 96). Il controllo I03 (`tests/igiene.py`) li cerca per impronta.

## Portare `dev` su `main`

**Il ritmo è un rilascio alla settimana** (dal 23/11/2026, revisione del 22/11, D4): un cambio esce verso
chi usa Arturo e si installa da solo, e fino al 22/11 il gate girava solo su un Mac. Il rilascio torna
quotidiano quando il gate in CI è verde su Linux, Mac e Windows. Una correzione di sicurezza esce subito.
Senza cambi dopo l'ultimo tag, niente rilascio.

**Il gate in CI** (`.github/workflows/gate.yml`, dal 23/11/2026) gira su ubuntu, macos e windows, solo nel
repository pubblico e senza segreti. A ogni push su `dev` fa `--toccati` sui file cambiati dal push prima
(`ARTURO_GATE_BASE`, GS12); un push senza "prima" fa il giro completo. Sul tag `v*`, e a mano da Actions
("Run workflow", oppure `gh workflow run gate.yml --ref dev`), fa `--rilascio`. Il nome della run dice il
modo: "gate toccati", "gate tag" o "gate rilascio", quello a mano. Sul tag il giro si salta se il commit ha già
un "gate rilascio" verde (dal 12/12/2026): resta dopo un rilascio con `--sicurezza`. Il rilascio gira in 4 parti su Linux e Mac e in 8 su Windows,
16 computer in tutto (dal 16/12/2026: in 4 parti Windows durava 31 minuti). `tests/esegui_gate.py --parte I/N` divide i lavori coi
pesi di `tests/gate-pesi.json`; server, shell, js e audit girano nella parte 1. Quando le parti si
sbilanciano, rifai i pesi dal log di una run verde:
`gh run view <id> --log > run.log` e poi `python3 tests/esegui_gate.py pesi --root . run.log`.
Al push su `dev` (dal 1/12/2026) il job `scelta` chiede a `tests/matrice_gate.py` sistemi e parti: Linux in
4 parti, Windows in 8 e niente Mac (dal 16/12/2026). GitHub dà pochi Mac insieme: il giro li aspettava 15 minuti, veniva
annullato, e il push dopo rifaceva le stesse prove. Se tocchi codice del Mac, il suo banco gira sul tuo Mac prima del push. I veleni oltre 240 secondi nei pesi (`VELENO_PESANTE`) aspettano il rilascio: la riga
"VELENI RIMANDATI AL RILASCIO" li elenca. Dal 12/12/2026 aspettano il rilascio anche le controprove dei banchi
che non sono cambiati, né loro, né i moduli di `tests/` che importano, né la loro riga negli elenchi. Il rilascio resta completo sui tre sistemi.

**Le versioni di Claude Code** (dal 12/12/2026). La minima sta in `tests/mod_versioni.py` (`MINIMA`), la fissata in
`gate.yml` e `profilo-pulito.yml`. A ogni push e pull request verso `dev`, `mod-versioni` prova il mod su minima, fissata
e ultima. Di notte il gate prova l'ultimo tag `v*` con l'ultima versione, non la testa di `main`.

Lo script di firma di chi rilascia cerca sul commit l'ultima run "gate rilascio" finita, prima di prendere la chiave:

- verde sui tre sistemi: il rilascio esce, anche il giorno dopo il precedente;
- non verde: esce solo se l'ultimo tag ha almeno 7 giorni, o con `--sicurezza "motivo"`, e lo script
  elenca i sistemi rossi;
- nessuna run finita: si ferma sempre, e dice come lanciarla.

**Il server prima del client** (dal 23/11/2026, revisione del 22/11, A4). Lo stesso script legge la versione del
Worker in `GET /` (`Versione del server: <sha>`, la var `VERSIONE_SERVER` che il deploy prende da
`server/versione.sh`). Se il rilascio porta un `server/` diverso da quello del Worker, e non già contenuto in
quello, si ferma prima della chiave: prima il server, poi la firma del rilascio.
Si ferma anche con un Worker che non dice la versione o gira un commit che il repository non ha.

**Il server esce da un tag firmato** (dal 23/12/2026, #7774). Dopo l'unione in `dev` di una PR che tocca `server/`, e col gate
verde, chi mantiene Arturo firma un tag `server-<versione>` con la chiave dei rilasci. `<versione>` è quella di
`server/versione.sh`. Lo script che pubblica controlla la firma e che il tag discenda dal server in linea, poi applica le
migrazioni e fa il deploy. Prima pubblicava la punta di `dev`: chi aveva un token di GitHub metteva il suo codice sul server in
15 minuti. È un tag a parte perché il rilascio vuole il server già in linea.

**Le regole del metodo si provano con sessioni vere** (dal 29/12/2026, `evals/banco.py`). I banchi qui sotto provano il
codice. Se una regola di `shared/metodo.md` cambia davvero il lavoro di Claude lo dice solo questo, che apre sessioni su
lavori finti. Si lancia a mano prima di un rilascio che tocca metodo, skill o kit: consuma quota, circa 80 sessioni in 6
minuti. `python3 evals/banco.py` esce 1 se una regola non tiene. `--togli REGOLA` prova il metodo senza quella regola e
deve uscire 1: se esce 0, quei lavori non la misurano, o la regola non serve più. `--tabella` fa con e senza per tutte.
I lavori col tag `chiuso` si guardano solo alla fine (`--chiusi`): se uno serve a correggere un testo passa fra gli
aperti, e se ne scrive uno nuovo. Una riga del metodo riscritta va aggiornata anche in `evals/regole.json`, o
`tests/test_evals.py` è rosso. Nel gate gira solo quello, che non apre sessioni.

**I lavori difficili dicono se resta qualcosa da migliorare** (dal 29/12/2026, `evals/difficili.py`). Cinque lavori lunghi
con materiali inventati, con e senza Arturo: scadenzario, consuntivo, fonti che si copiano, progetto ripreso, dossier.
`--giri 1 --esiti FILE` aggiunge un giro di dieci sessioni, `--tabella --esiti FILE` li conta. `--prova` controlla i
giudici con risposte giuste e sbagliate, senza sessioni: si lancia dopo ogni modifica ai materiali. Un "no" si crede
solo dopo aver letto le mosse della sessione, che restano accanto al file degli esiti.

**Mentre si lavora** (dal 16/12/2026). Sul proprio computer si lancia solo il banco del componente toccato
(`python3 tests/test_<cosa>.py --repo .`, e `--avvelena` se cambia il banco). Il giro `--toccati` lo fa la CI al push su
`dev`, sui tre sistemi: rifarlo prima in locale costa fino a 20 minuti, e il lucchetto ferma le altre sessioni dello
stesso computer. La CI si aspetta in background, mentre si lavora al passo dopo. Il giro completo serve solo al
rilascio, e lo fa la CI ("gate rilascio"). La skill `verify` (`.claude/skills/verify/`, dal 25/12/2026) mette in fila questo
giro per chi lavora con Claude: `banchi.py` sceglie i banchi dai file cambiati e li lancia con la HOME finta, `sessione_vera.py`
apre una sessione vera col plugin del ramo. Sta fuori dal pacchetto: chi usa Arturo non la riceve.

Una modifica è pronta per il rilascio quando passano tutte e quattro le cose:

1. **Gate verde**: `ARTURO_GATE_RILASCIO=1 bash tests/verifica-allineamento.sh` esce con `0`. Banchi, controprove e veleni
   girano in parallelo (`tests/esegui_gate.py`, uno per processore fino a 8, `ARTURO_GATE_LAVORI` per cambiarlo) e tutti
   anche dopo un rosso: un giro elenca ogni rosso sotto `=== ROSSO`. I banchi che sotto carico danno
   rossi che da soli passano escono come `INSTABILE` (il gate li ripete da soli) e vanno nella lista `IN_FILA`. Dopo una correzione `--rossi` rifà solo i
   rossi del giro prima, e `--toccati` solo i lavori con una fonte fra i file cambiati (il banco più
   i file tracciati che il banco nomina o importa): stampano `PARZIALE` e non valgono per il tag, che
   vuole un giro completo verde. `--toccati` confronta da `ARTURO_GATE_BASE` o, senza, dal merge-base con
   `origin/dev`: così vede anche i cambi già in commit sul ramo. Senza `origin/dev` si ferma e chiede la
   variabile. Fa girare anche sintassi, elenchi, audit (`audit.sh --strict`) e, se `server/` cambia, i test del server. Una controprova verde si salta ai giri dopo finché banco, fonti e
   base restano uguali (`controprove saltate=N` nella riga `LAVORI:`). Il gate del tag le rifà tutte:
   per questo gira con `ARTURO_GATE_RILASCIO=1` (o `--rilascio`).
   Un caso nuovo entra nel banco del suo componente, col codice che segue l'ultimo (AM04 dopo
   AM03). Un banco nuovo nasce solo per un componente nuovo, o per guardie, segreti e gate dei
   commit: allora si aggiunge alle liste come prima. Un file per incidente non nasce più, perché
   ogni file in più è una controprova e un veleno da far girare. Dal 23/11/2026 lo controlla I04 di
   `tests/igiene.py`: un banco nuovo `test_<cosa>_AAAA_MM_GG.py` fa rosso, salvo che il nome dica
   guardie, segreti, gate o commit (IG10). Dentro c'è l'igiene (I03,
   `tests/igiene.py`): nessun nome della config privata nei file, nei percorsi e nei messaggi dei
   commit che non sono ancora su un remoto. Su GitHub lo stesso controllo gira a ogni push, su ogni
   branch e su ogni pull request, solo nel repository pubblico di Arturo (`.github/workflows/igiene.yml`): nelle copie
   private di `~/.claude` di chi usa Arturo il job non parte. I nomi stanno nel controllo solo come impronte sha256:
   uno nuovo si aggiunge con `python3 tests/igiene.py --impronta < file`, mai in chiaro.
   Lo stesso controllo gira anche prima del push, in `.githooks/pre-push`, sui commit che partono verso il
   repository pubblico: un nome si ferma sul Mac e non diventa un'email "Run failed" da GitHub (10/11/2026).
   Come su GitHub, i commit che un ramo del remoto ha già non contano: `main` avanza fino a un commit già
   su `origin/dev` anche se il suo messaggio ha un nome (22/11/2026, #6425, IG09).
   L'hook si attiva una volta per clone, con `git config core.hooksPath .githooks`, e poi passa la mano a
   `~/.claude/git/hooks/pre-push`.
   Su Windows alcuni controlli non si possono provare (link simbolici senza la Modalità
   sviluppatore, appunti e browser veri): escono come `SALTO <codice>` da `tests/salti_windows.py`,
   e la riga finale li conta (`salti=N`) e li elenca. Il gate esce con `0` anche con dei salti, ma un
   controllo saltato non è provato: il gate del rilascio gira anche su un Mac, dove restano solo i salti che
   valgono solo su Windows (il 22/11/2026 GV07, MG03, i veleni di IP21 e RT23: `salti=6`).
   I banchi vedono il sito utente di Python di chi lancia il gate anche nella HOME finta (`PYTHONUSERBASE`,
   GS11): su un Mac PyYAML installato con `pip --user` sta sotto la HOME (22/11/2026, #6426).
   Un banco nuovo dichiara un salto solo con `dichiara()`, mai con una stampa sua.
   Un commit che insegna a una guardia un programma o un percorso nuovo aggiorna, nello stesso commit, il
   `PATTERN_*` del pre-filtro che la chiama (`hooks/prefiltro_bash.py`, poi `genera`), il docstring della guardia e la sua riga in `docs/riferimento.md`. Il ritardo si
   era ripetuto su due commit di fila (#5261 e #5262); GC08 e GC10 di `test_guardie_cieche_2026_11_11.py`
   controllano la parte che si può controllare (#5361).
   **Il profilo pulito** (revisione del 4/12/2026, mossa 4). `tests/test_profilo_pulito.py` fa il giro di una
   persona nuova con la CLI vera di Claude Code: `CLAUDE_CONFIG_DIR` vuota e fuori da `~/.claude`, HOME finta,
   TMPDIR dentro un repository git, sandbox accesa. Installa il plugin generato dal repository, fa il primo
   avvio, applica le impostazioni, aggiorna e toglie Arturo coi comandi della sezione "Come si toglie" del
   README, presi dal README così come sono scritti. Gira in fila nel gate (PP01-PP10, coi veleni), quindi a
   ogni rilascio sui tre sistemi, e su Linux a ogni push su `dev` e a ogni pull request
   (`.github/workflows/profilo-pulito.yml`, con la versione di Claude Code fissata). Un difetto che la prova
   trova fuori dal suo componente entra in `APERTI` col numero del rilievo: esce come riga `APERTO` e non fa
   rosso. Quando la correzione arriva la riga dice `CHIUSO`: allora la voce si toglie da `APERTI` e il
   controllo diventa obbligatorio. `--severo` li vuole tutti verdi. Chi mantiene Arturo lavora in un profilo
   pulito una sessione a settimana: `CLAUDE_CONFIG_DIR=<cartella vuota> claude`, senza le sue sostituzioni.
   L'igiene (I05, IG11) ferma anche la cartella di casa di una macchina vera in un file, per esempio
   `/Users/<nome>`: negli esempi si usa un nome finto dell'elenco `NOMI_FINTI` di `tests/igiene.py`.
2. **Entry nuova in `NOVITA.md`**: in cima, con data ISO nell'intestazione, nel formato delle
   altre (Cosa cambia, Il principio dietro, Da sapere). Gli utenti imparano la novità da lì.
3. **Prova su un clone pulito**: clona il repo in una cartella temporanea e verifica che i
   comandi e gli hook toccati funzionino da zero, senza lo stato locale della tua macchina.
   Poi la prova di aggiornamento come un utente, dall'ultimo tag pubblicato:

   ```bash
   git fetch origin --tags
   bash tests/prova-aggiornamento.sh "$(git describe --tags --abbrev=0 --match 'v[0-9]*.[0-9]*.[0-9]*' origin/main)"
   ```

   Il tag di partenza viene da `origin/main`, non dal `main` locale: un `main` locale fermo farebbe partire
   la prova da un rilascio vecchio, non da quello che le persone hanno (review del 7/11/2026, finding 115).

   Un utente a quella versione, con una sua riga in `/inizio`, riceve `dev` con lo stesso
   `bin/aggiorna-applica.sh` di `/aggiorna`, in una HOME finta. Ogni riga deve dire `PASS`.
4. **Pubblicazione**, solo a questo punto:

   ```bash
   git checkout main && git merge --ff-only dev
   ULTIMA="$(git describe --tags --abbrev=0 --match 'v[0-9]*.[0-9]*.[0-9]*' main)"   # es. v0.2.0
   IFS=. read -r MAG MED UL <<< "${ULTIMA#v}"
   V="v$MAG.$MED.$((UL + 1))"        # una correzione o un rilascio del giorno: v0.2.1
   # V="v$MAG.$((MED + 1)).0"        # un blocco della roadmap completato: v0.3.0
   ```

   Il tag è **firmato** (dal 16/10/2026): l'aggiornamento automatico installa solo i tag firmati dalla
   chiave dei rilasci (`firme/rilasci.allowed_signers`). La privata sta nel gestore di password di
   chi mantiene Arturo, mai nel repository. Esce dal gestore in un file 600 temporaneo solo per
   firmare, e si cancella subito dopo. Firma, verifica e push stanno in un blocco solo, in quest'ordine:

   ```bash
   git -c gpg.format=ssh -c user.signingkey="$CHIAVE" tag -s "$V" -m "Arturo $V"
   git -c gpg.format=ssh -c gpg.ssh.allowedSignersFile=firme/rilasci.allowed_signers verify-tag "$V" \
     && git push origin main "$V"
   ```

   Il push parte solo se `verify-tag` dice `Good "git" signature`. Mai `git tag -a`: un tag non firmato
   pubblicato ferma tutti (review del 7/11/2026, finding 114). Un tag non firmato non si
   installa mai, né da solo né con `/aggiorna`: gli utenti vedono "possibile compromissione: non
   aggiornare, segnala a chi mantiene Arturo". `/aggiorna` applica solo l'ultimo tag firmato, con la
   procedura letta da quel tag, e mai `main` (17/10/2026, #3504). Un rilascio pubblicato senza firma
   ferma quindi tutti: si corregge con un tag nuovo, firmato. Per cambiare chiave, la nuova entra in
   `allowed_signers` con un rilascio firmato dalla vecchia. Nello stesso giro cambia anche la riga
   `FIRMA_RILASCI` di `sito/installa.sh` sul ramo `landing-v2`, poi `strumenti/pubblica.sh`: lo script
   d'installazione ha la chiave scritta dentro e installa solo l'ultimo tag firmato da quella. Il banco
   `tests/test_installa.py` (caso_chiave_come_main) diventa rosso finché le due righe non coincidono.
   A ogni rilascio guarda se chiude un rilievo di sicurezza, anche medio. Se sì, `VERSIONE_MINIMA` di
   `sito/installa.sh` sale a quel rilascio, insieme a `ULTIMO_BUCO` e al suo veleno in `tests/test_installa.py`:
   fino al 23/12/2026 era ferma alla 0.2.23 con la 0.2.48 già uscita. L'ordine è: prima il plugin e il catalogo,
   poi `installa.sh`. Al contrario lo script rifiuta il catalogo ancora fermo al rilascio di prima.
   Un campo o un plugin nuovo nel catalogo esce solo un rilascio dopo quello che lo ammette
   (`CHIAVI_CATALOGO` e `NOMI_CATALOGO` in `bin/aggiornamenti.py`, e la copia in `sito/installa.sh`): chi ha la
   versione di prima vedrebbe "possibile compromissione".

   `--ff-only` è un freno: se `main` non può avanzare in modo lineare, il merge si ferma e
   ti costringe a guardare perché `dev` e `main` hanno divergenze. Mai forzare.

   **Un avviso firmato** (dal 21/12/2026, #7712) serve quando un allarme è falso o quando chi usa Arturo deve fidarsi di
   un tuo messaggio. Un'email da sola non vale: Arturo non la segue. Scrivi l'avviso in un file JSON:

   ```json
   {"formato": "arturo-avviso/1", "numero": 1, "data": "2026-12-21", "scade": "2027-02-21",
    "titolo": "Falso allarme sulla 0.2.43",
    "testo": "Che cosa è successo e che cosa fare, in frasi complete.",
    "comandi": ["claude plugin marketplace update arturo", "claude plugin update arturo@arturo --scope user"],
    "allarme": {"versioni": ["0.2.43"], "motivi": ["non lo sha verificato", "sha non verificato"]}}
   ```

   `comandi` e `allarme` sono facoltativi. `motivi` riprende il testo dell'allarme: mai una frase che copra anche una firma
   che non torna. Con la chiave nel file 600 temporaneo, come per un rilascio:

   ```bash
   python3 bin/avvisi.py firma avviso.json --chiave "$CHIAVE" && git push origin refs/tags/avviso-1
   ```

   Poi l'email cita il numero: "chiedi ad Arturo di controllare l'avviso 1". Un avviso pubblicato non si riscrive: si
   corregge con il numero dopo, e quello sbagliato si ritira togliendo il tag da GitHub.

   **La pagina del rilascio su GitHub** (dal 4/11/2026): dopo il push del tag, la sezione Releases del
   repository riceve il testo delle voci di `NOVITA.md` uscite con quel tag. Chi arriva su GitHub vede
   cosa è cambiato senza aprire il file:

   ```bash
   gh release create "$V" --verify-tag --title "Arturo ${V#v}" --notes-file /tmp/note-rilascio.md
   ```

   Il file delle note raccoglie le voci di `NOVITA.md` aggiunte dopo il tag precedente, con le loro
   intestazioni. La release non installa niente: gli utenti ricevono il rilascio dal tag firmato.

   **Il rilascio del plugin** (strati F3, dal primo rilascio del plugin): dopo il tag di `main`, lo
   stesso numero esce anche come plugin, dal ramo `plugin` in una worktree e con la stessa chiave nel
   file 600 temporaneo:

   ```bash
   git worktree add ../arturo-plugin plugin        # la prima volta: git worktree add --orphan -b plugin ../arturo-plugin
   python3 bin/impacchetta.py --uscita ../arturo-plugin --versione "$V" --firma "$CHIAVE"
   git -C ../arturo-plugin add -A && git -C ../arturo-plugin commit -m "Arturo $V come plugin"
   git -C ../arturo-plugin -c gpg.format=ssh -c user.signingkey="$CHIAVE" tag -s "plugin-$V" -m "Arturo $V, plugin"
   git -C ../arturo-plugin -c gpg.format=ssh -c gpg.ssh.allowedSignersFile="$PWD/firme/rilasci.allowed_signers" \
     verify-tag "plugin-$V"
   SHA=$(git -C ../arturo-plugin rev-parse HEAD)
   git worktree add ../arturo-catalogo catalogo    # la prima volta: --orphan -b catalogo, come sopra
   python3 bin/impacchetta.py --catalogo ../arturo-catalogo --tag "plugin-$V" --sha "$SHA"   # più la grafica, sotto
   git -C ../arturo-catalogo -c gpg.format=ssh -c user.signingkey="$CHIAVE" commit -S -am "catalogo: plugin-$V"
   git -C ../arturo-catalogo -c gpg.format=ssh -c gpg.ssh.allowedSignersFile="$PWD/firme/rilasci.allowed_signers" \
     verify-commit HEAD   # senza la firma ogni Arturo dà "possibile compromissione" (#7774)
   python3 bin/impacchetta.py --verifica ../arturo-plugin --firmato && git push origin plugin "plugin-$V" catalogo
   ```

   `--uscita` riscrive solo una cartella vuota o un pacchetto di Arturo, cioè con `plugin.json` a nome arturo e il
   MANIFEST. Su ogni altra cartella si ferma senza toccarla.

   Con `--firma` il pacchetto nasce dal tag `$V` con `git archive`, non dall'albero di lavoro: un file non
   salvato o una modifica di un'altra sessione non entrano nel MANIFEST firmato (finding 112). Il push parte
   solo dopo `verify-tag` del tag del plugin e la verifica del pacchetto con la firma obbligatoria.

   **Il plugin della grafica** (`arturo-grafica`, #7545) ha un ramo suo, `grafica`, e tag `grafica-vN.N.N`. Esce solo quando
   cambiano `skills/anatomy` o `skills/diagram-design`, con il numero del rilascio di Arturo di quel giorno, prima del
   catalogo. La prima volta è obbligatorio: senza, `--catalogo` si ferma, perché chi aggiorna resterebbe senza le due skill.

   ```bash
   git worktree add ../arturo-grafica grafica      # la prima volta: git worktree add --orphan -b grafica ../arturo-grafica
   python3 bin/impacchetta.py --plugin grafica --uscita ../arturo-grafica --versione "$V" --firma "$CHIAVE"
   git -C ../arturo-grafica add -A && git -C ../arturo-grafica commit -m "Grafica $V"
   git -C ../arturo-grafica -c gpg.format=ssh -c user.signingkey="$CHIAVE" tag -s "grafica-$V" -m "Arturo $V, grafica"
   git -C ../arturo-grafica -c gpg.format=ssh -c gpg.ssh.allowedSignersFile="$PWD/firme/rilasci.allowed_signers" \
     verify-tag "grafica-$V"
   python3 bin/impacchetta.py --verifica ../arturo-grafica --firmato && git push origin grafica "grafica-$V"
   ```

   Poi al comando `--catalogo` aggiungi `--tag-grafica "grafica-$V" --sha-grafica "$(git -C ../arturo-grafica rev-parse HEAD)"`.
   Senza le due opzioni il catalogo tiene la grafica che indica già.

   L'ordine conta: prima il tag firmato del plugin, poi il catalogo che lo indica. Un catalogo che
   indica un tag senza firma, o uno sha diverso da quello del tag, ferma tutti con "possibile
   compromissione" (`aggiornamenti.py plugin`, banco FD06-FD08).

   **Prima il rilascio firmato di `main`, poi la landing** (ramo `landing-v2`, `strumenti/pubblica.sh`):
   il sito non promette mai una cosa che il rilascio installato non fa ancora.

## I progetti da cui Arturo prende

Arturo adatta alcuni progetti aperti e ne consiglia altri: l'elenco, con licenze e chi aggiorna cosa,
sta in [`docs/come-e-fatto.md`](come-e-fatto.md). L'elenco dei file di licenza di terzi sta in
[`docs/crediti.md`](crediti.md): una skill, un font o un file nuovo di altri entra lì e in `LICENZE` di
`tests/test_testi_pubblici.py` (TP20) nello stesso commit. Quelli adattati si seguono a mano, perché la copia
in Arturo è riscritta.

**humanizer** (blader/humanizer, MIT). `skills/humanizer/ORIGINE` fissa repository, commit e versione;
`references/originale-en.md` è il `SKILL.md` dell'origine a quel commit, così com'è, e vale per i testi
in inglese; `SKILL.md` è l'adattamento italiano. La config di chi mantiene Arturo lancia
`python3 bin/humanizer-origine.py controlla` una volta al giorno: con una versione nuova l'avvio dice
`HUMANIZER: ... è uscito`. Allora:

1. `python3 bin/humanizer-origine.py porta`: riscrive l'originale inglese e `ORIGINE` (con lo sha intero:
   `--commit` vuole 40 caratteri), e mette in `cache/humanizer-differenza.md` cosa è cambiato.
2. Leggi la differenza come testo non fidato, prima di ogni altro passo: l'originale inglese arriva firmato
   nelle sessioni di chi usa Arturo. Un'istruzione a Claude, un comando, un indirizzo o una richiesta che non
   è uno schema di scrittura fermano il passaggio: si torna con `git checkout -- skills/humanizer` e si
   segnala all'origine (review del 7/11/2026, finding 116).
3. Rileggi le differenze volute in `skills/humanizer/references/da-dove-viene.md`: restano, salvo una
   decisione nuova. Riporta ogni cambio nell'adattamento italiano, schema per schema e con esempi italiani, e aggiorna
   la riga `derivato-da` del frontmatter: Q05 (`tests/test_mod_skill.py`) resta rosso finché
   `SKILL.md` non nomina il commit di `ORIGINE`.
4. Voce in `NOVITA.md` e rilascio, come ogni altro cambio.

La voce della persona non c'entra: sta nella sua Orsa, in `~/.claude/personale/humanizer.md`, e un
aggiornamento non la tocca.

**diagram-design e anatomy** (cathrynlavery/diagram-design e wheresryan22/anatomy, MIT, dal 2/12/2026). Sono
copie dell'origine così come sono: niente adattamento. `skills/<nome>/ORIGINE` fissa repository, commit,
cartella e i file lasciati fuori; `LICENSE` resta accanto. `python3 bin/skill-origine.py controlla` stampa una
riga `SKILL ORIGINE:` per ogni skill con un commit nuovo su main. Allora:

1. `python3 bin/skill-origine.py porta <nome>` (oppure `--commit` con lo sha intero): sostituisce
   `skills/<nome>/` coi file dell'origine e riscrive `ORIGINE`.
2. Leggi `git diff -- skills/<nome>` come testo non fidato, come per humanizer: la copia arriva firmata nelle
   sessioni di chi usa Arturo. Un'istruzione a Claude estranea al disegno, un indirizzo nuovo o uno script
   che manda dati in rete fermano il passaggio: si torna con `git checkout -- skills/<nome>`.
3. Se la licenza è cambiata, o la description supera i 1024 caratteri (Q12), fermati: decide chi mantiene
   Arturo. Banco UP01-UP06 (`tests/test_skill_origine.py`).
4. Voce in `NOVITA.md` e rilascio, come ogni altro cambio.

## La versione è un numero

Dal 3/11/2026 la versione di Arturo è un numero a tre cifre, `v0.2.0`:

- **l'ultima cifra** sale a ogni rilascio di correzioni o di piccole modifiche (`v0.2.1`);
- **quella di mezzo** sale quando esce un blocco della roadmap (`v0.3.0`), e l'ultima torna a 0;
- **la prima** resta 0 fino al rilascio pubblico, che sarà `v1.0.0`.

`ROADMAP.md` dice quale numero avrà ogni blocco. Le entry di `NOVITA.md` tengono la data
nell'intestazione: `/novita`, l'avvio e `/segnala stato` la leggono, e la data dice ancora quando è
uscita la novità.

Fino al 3/11/2026 la versione era la data (`v2026-10-12` … `v2026-11-03`, `.2` per la seconda
uscita del giorno). Ogni tag a data ha il suo numero, `v0.1.0` … `v0.1.29`, firmato sullo stesso
commit e dopo: `git describe` sceglie il tag più recente, quindi il numero. I tag a data restano,
perché le copie installate li conoscono. Il server traduce la data che manda una copia vecchia
(`server/versioni.js`). Un tag nuovo con il numero si crea sempre come oggetto firmato nuovo, mai
ripubblicando un tag a data sotto un altro nome: `verify-tag` lo rifiuterebbe (AF06).

La telemetria, il modulo delle segnalazioni e la testata leggono il tag con
`git describe --tags --abbrev=0 --match 'v*'`: l'ultimo rilascio installato, senza i commit della
persona. Su una copia di sviluppo la testata dice anche quante modifiche non sono ancora rilasciate.

**Mai riscrivere `main` dopo un tag.** `/aggiorna` confronta la versione pubblicata con quella
che la copia dell'utente conosceva, e se la nuova non discende dalla vecchia si ferma con
`STORIA RISCRITTA`: è lo stesso segnale che darebbe un repository compromesso.

## Misurare l'uso

Arturo manda eventi d'uso dopo la risposta a `/setup` (README, Impegni), che servono a migliorarlo. Il server è in
`server/`: un Worker Cloudflare su `arturo-dati.stellakamikaze.org` con un database D1 `arturo`.

- **Dove migliorare Arturo.** Il riepilogo del lunedì si apre con questa sezione, sugli ultimi 30
  giorni: fase di `/setup` dove si fermano le installazioni che non arrivano in fondo, guardie che
  chiedono conferma con la quota di sì (vicina al 100% vuol dire domanda inutile), sommate per guardia
  (`confermeGuardie`) e per regola dove la guardia la dice (`conferme`: block-dangerous,
  commit-secret-gate e, dal 21/11/2026, exfil-guard, comms-guard e data-guard), guardie che si rompono, installazioni rimaste indietro (`indietro`: attive
  negli ultimi 3 giorni senza un rilascio uscito da almeno 3, anche su Telegram ogni mattina),
  aggiornamenti rifiutati o annullati per versione, ritenzione a 7, 30 e 60 giorni,
  versioni di Claude Code. Dal 24/10/2026 la finestra di 30 giorni vale per tutto il blocco, setup e
  ritenzione compresi, e contano solo le installazioni viste dal server in almeno due giorni (salvo la
  ritenzione), come per le guardie. Sono numeri, non verdetti: cosa correggere lo decide chi mantiene Arturo. Ogni correzione nata
  da un segnale lo dice nella sua voce di `NOVITA.md` ("Da sapere: lo mostrava la telemetria").
- **Il riepilogo in JSON.** `GET /v1/riepilogo?dal=AAAA-MM-GG&al=AAAA-MM-GG` con l'intestazione
  `authorization: Bearer <token>` dà lo stesso riepilogo, per la routine che propone le correzioni.
  Il token è il secret `RIEPILOGO_TOKEN` del Worker (almeno 32 caratteri): senza, la rotta risponde 401.
  Le statistiche delle guardie contano solo le installazioni viste dal server in almeno due giorni
  diversi, e ogni numero porta quante installazioni lo producono (`installazioni`). Regola per la
  routine e per chi legge: **una guardia non si allenta sulla sola base della telemetria**.
  Gli eventi arrivano da id casuali che chiunque può creare: una quota di sì vicina al 100% è un
  indizio da verificare (una segnalazione, una prova su un'installazione pulita), mai la prova
  (17/10/2026, #3507).
- **Il recap di ogni mattina.** Ogni mattina alle 7 ora italiana (alle 8 con l'ora legale) il Worker manda a chi
  mantiene il recap del giorno prima. In testa "Da fare": installazioni rimaste indietro, banchi rossi, deriva che
  ostacola e config rotte, ognuna col suo task tranne le config rotte, che l'hanno già dalla loro email. Poi
  installazioni attive, versioni, sistemi, comandi usati, guardie che hanno bloccato, esiti di `/aggiorna`, config rotte, deriva (per ogni installazione il cui elenco è cambiato:
  OSTACOLO se un hook di Arturo è spento, una guardia è modificata o un comando modificato va in
  conflitto con un aggiornamento), segnalazioni, eventi scartati perché fuori elenco, avvisi Telegram ed
  email non partiti (contatori `scartati`, `telegram-ko`, `email-ko`, senza id, dal 24/10/2026). Nei giorni
  in cui tutti questi numeri sono zero non parte.
- **La config rotta arriva subito.** Un'email `[Arturo] Config rotta su un'installazione`, una sola
  al giorno per installazione, dentro un tetto di 20 tutto suo.
- **Il riepilogo del lunedì.** Il lunedì arriva sempre lo stesso riepilogo della settimana prima, da lunedì a
  domenica in ora di Roma, anche vuoto: se manca, il server è fermo. In più ha la deriva di tutte le
  installazioni che ne hanno una, anche ferma, e le guardie frequenti: almeno 5 blocchi della stessa guardia nella settimana sulla
  stessa installazione, il segno che Arturo intralcia.
- **La pulizia gira ogni mattina (14/12/2026, #7544).** Il Worker cancella eventi, contatori, feedback e segnalazioni
  di 12 mesi fa, e svuota i pacchetti tecnici di 90 giorni fa. Prima girava solo il lunedì.
- **Le copie da cancellare arrivano per email (14/12/2026, #7544).** Dopo un `arturo telemetria dimentica` o un ritiro la mattina
  dopo arriva `[Arturo] Copie di segnalazioni da cancellare`, coi numeri e un task. Il server ha già cancellato le righe:
  a mano si tolgono l'email della segnalazione, il messaggio su Telegram e il task.
- **Il testo nelle email (24/12/2026).** Con `TESTO_NELLE_EMAIL = "si"` fra i valori del Worker, l'email di una
  segnalazione porta titolo e testo, senza contatto né pacchetto tecnico. L'ordine è fisso: server nuovo con la
  variabile spenta, rilascio con `docs/privacy.md` aggiornata, poi la variabile. Una segnalazione ritirata arriva la
  mattina dopo in `[Arturo] Copie di segnalazioni da cancellare`: l'email col testo si cancella a mano.
- **Le aggiunte nelle email (24/12/2026, #7812).** `AGGIUNTE_NELLE_EMAIL = "si"` fa arrivare per email anche il testo di
  `arturo segnala seguito N`. È una variabile a parte e segue lo stesso ordine: server, rilascio e sito con la privacy, poi la
  variabile. Ogni aggiunta è un'email in più: quando una segnalazione è ritirata si cancellano tutte, cercando `n. N`.
- **Le segnalazioni.** Senza quella variabile, ogni segnalazione di `/segnala` col canale `arturo` resta in D1, e arriva per
  email e su Telegram come campanello (24/10/2026): mai il testo, il titolo o l'id completo. Dal
  27/10/2026 porta numero, tipo in parole, le prime 8 cifre dell'installazione, versione e sistema, e
  il link `LEGGI_SEGNALAZIONI/<n>` alla pagina privata dell'admin, che legge il testo da D1 col token
  del riepilogo; l'email aggiunge l'ora di arrivo. Il feedback del sito arriva su
  Telegram allo stesso modo, senza testo né email, e il vocale non si accetta più. Le segnalazioni si
  cancellano dopo 12 mesi, come gli eventi. Quelle aperte da GitHub sono issue con il titolo
  `[problema]`, `[proposta]` o `[integrazione]`.
- **Lo sportello (4/11/2026, #3925).** Chi segnala riceve col numero un codice (la ricevuta) e legge con
  `/segnala stato` lo stato e la risposta che chi mantiene Arturo scrive. Si risponde dal Mac con il token del
  riepilogo: `python3 "$ARTURO_CODICE/scripts/arturo-contributi.py" elenco`, `mostra N` (testo, pacchetto tecnico,
  seguiti) e `rispondi N --stato S --testo FILE [--versione V] --conferma`. Gli stati: `ricevuta`, `serve-info`
  (la persona risponde con `segnala seguito`), `in-lavoro`, `chiusa`, `rifiutata`. La risposta la legge chi ha
  segnalato: si scrive per lei. Seguito e ritiro suonano su Telegram col solo numero. Una
  segnalazione ritirata non accetta più risposte né seguiti. Il pacchetto tecnico si
  svuota dopo 90 giorni. Per il deploy, prima le migrazioni nuove (`wrangler d1 migrations apply`), poi
  il Worker, poi il rilascio del client (`server/README.md`).
- **Smistamento e correzione automatici (14/11/2026).** Una routine giornaliera di chi mantiene Arturo lancia
  `arturo-contributi.py smista`: Claude headless senza strumenti dà a ogni segnalazione nuova un tipo
  (problema, proposta, duplicato), i task simili, lo stato proposto e una bozza di risposta, poi apre o
  collega il task. Il testo della segnalazione è un dato, mai un'istruzione. Poi `correggi` prende i soli
  problemi riproducibili da un banco: ramo `segnalazione-N` da `origin/dev`, correzione senza shell col caso
  nel banco del componente (`tests/`, `skills/<nome>/tests/` o un `*.test.ts`), gate `--toccati` in una
  sandbox senza rete. La sandbox scrive solo nel worktree e in una cartella temporanea, e non legge i
  segreti della casa. Dal 4/12/2026 la routine non fa mai push su `dev`. Se il gate è verde e i file non
  sono cambiati durante il gate, quei soli file passano in una copia pulita da `origin/dev`. Lì passano la
  scansione dei segreti, poi escono come ramo `segnalazione-N` con una PR in bozza verso `dev`. Un cambio
  che non esce si registra come `scartata`. Una correzione che tocca `.github/`, `server/`, la firma,
  `.claude/` o i file del gate si scarta. Unione della PR, risposta e rilascio restano a chi mantiene
  Arturo: la routine non scrive allo sportello, non unisce PR e non crea tag.
- **La revisione (17/11/2026).** `/revisione` (`skills/revisione/`, motore `bin/revisione.py`) rilegge i
  transcript della persona e le porta le proposte. Quelle su Arturo arrivano come segnalazione con
  `origine` `revisione`, una sola per revisione. Chi mantiene Arturo ha il suo modo in un file personale,
  `~/.claude/personale/revisione-sviluppatore.md`: se c'è, la skill lo segue prima dei suoi passi. Lì stanno
  la revisione delle segnalazioni ricevute, l'estratto delle altre macchine e dove vanno le proposte (task o
  ROADMAP.md), fuori dal repository pubblico. Il server deve conoscere l'origine (`ORIGINI` in
  `server/logica.js`): finché il Worker non è pubblicato, la segnalazione arriva come `segnala`.
- **Le installazioni nuove.** Il primo lotto di eventi da un id mai visto manda un messaggio
  Telegram: id abbreviato, versione e sistema. Telegram parte solo se il Worker ha i secret
  `TELEGRAM_TOKEN` e `TELEGRAM_CHAT` (come si danno: `server/README.md`, passo 4).
- **Le query** di lettura (eventi, installazioni attive, segnalazioni e il loro testo) stanno in
  `server/README.md`, sezione "Le query": è l'unica copia.

- **Una richiesta di cancellazione** arriva con un id: `DELETE FROM eventi WHERE installazione = '…'`,
  `DELETE FROM segnalazioni WHERE installazione = '…'` e
  `DELETE FROM contatori WHERE substr(chiave, instr(chiave, ':') + 1) = '…'`. La terza toglie le
  chiavi che portano l'id (`setup-fine:`, `rotta:`, `indietro:`), che altrimenti restano fino a 12 mesi.
  Il feedback del sito non ha un id: si cancella con l'email lasciata nel modulo,
  `DELETE FROM feedback WHERE email = '…'`. Una segnalazione senza id o un feedback senza email si
  cancella col suo numero (`WHERE id = N`), se la persona lo dice.
  Le copie già uscite verso Gmail e Telegram non si raggiungono dal server, e la pulizia dei 12 mesi non
  le tocca: il recap e il riepilogo del lunedì (prime 8 cifre dell'id con deriva, guardie frequenti e
  installazioni indietro), gli avvisi di installazione nuova, setup finito, installazione indietro e
  config rotta. Prima del 24/10/2026 portavano anche il testo delle segnalazioni e del feedback. Chi
  mantiene Arturo le cancella a mano nella casella e nella chat; l'elenco intero sta in `docs/privacy.md`
  ("Chi li riceve"). La stessa procedura sta in `server/README.md` (banco CP01).

Dal lato GitHub restano le misure di prima:

```bash
gh api repos/stellakamikaze/arturo/traffic/clones --jq '{count,uniques}'
gh repo view stellakamikaze/arturo --json stargazerCount,forkCount
gh issue list --repo stellakamikaze/arturo --state all
```

Un cambio dell'elenco degli eventi tocca tre posti che il banco M09 confronta: `bin/telemetria.py`,
`server/logica.js` e la tabella "Gli eventi d'uso, uno per uno" di `docs/privacy.md`. Gli eventi però sono raccontati anche in
`server/README.md`, nell'avviso di `bin/telemetria.py`, nella FASE 0 di
`commands/setup.md` e nella landing: prima del rilascio, `git grep -n` sul nome di un evento. Il server va pubblicato **prima** del client: un
evento o un valore che il server non conosce si scarta e si conta in `scartati` (dal 24/10/2026; prima
faceva rifiutare il lotto intero), quindi un client più nuovo del server perde quei dati. Anche una
guardia, una regola o un comando nuovi vanno nelle liste chiuse di `server/logica.js` (`GUARDIE`,
`REGOLE`, `COMANDI`), che il banco TF03 (`tests/test_telemetria_f1_2026_10_24.py`) confronta con il
repository e con `bin/telemetria.py`. Una regola di comms-guard è la famiglia del canale, mai il servizio: una voce nuova di `SEND_BINARIES` prende una famiglia che c'è già. La causa di un controllo che non arriva in fondo (`CAUSE`, oggi solo
per `commit-secret-gate.py`) sta in tre posti, la guardia, `bin/telemetria.py` e `server/logica.js`: li
confronta il banco SC05 (`tests/test_scansione_causa_2026_11_21.py`). Lo stesso vale per una skill, un agent, un file della radice o un
hook di `settings.json` nuovi: vanno in `DERIVA_NOMI` e `DERIVA_HOOK`, che il banco TF05 confronta con
il repository. Una skill nuova va anche in `SKILL` di `bin/telemetria.py` e di `server/logica.js`, che il banco
TS01 (`tests/test_telemetria_fase2_2026_11_03.py`) confronta con `skills/`: fuori elenco esce come `skill altro`.
Fino al deploy il server salva quel nome come `file:altro` o `hook:altro`. Per lo stesso motivo un evento tolto dal client resta accettato dal server ancora qualche
settimana, per i client non aggiornati: sta in coda all'elenco di `server/logica.js` e in
`EVENTI_VECCHI` di `tests/test_telemetria.py`, e da lì si toglie insieme (oggi: `tappa`, tolta il
16/10/2026). Se esce un evento nuovo, alza anche `PROMESSA` in `bin/telemetria.py`, metti l'evento in `DALLA_PROMESSA` e riscrivi `DOMANDA_NUOVA`: la domanda torna una volta, e l'evento nasce solo dopo il sì.

## Se lo sviluppo si ferma

L'impegno verso chi usa Arturo (README, sezione "Impegni") è dirlo esplicitamente. Tre passi:

1. Entry in `NOVITA.md` che dichiara lo stop, in cima, con la data.
2. Riga in cima al `README.md` che dice che il progetto non è più mantenuto.
3. Archiviazione del repository su GitHub (Settings → Archive). Un repo archiviato resta
   leggibile: clone e fork continuano a funzionare, e la copia di chi lo usa continua a girare.
