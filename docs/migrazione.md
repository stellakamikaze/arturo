# La migrazione dal clone al plugin

Questa pagina dice come `arturo migra` porta Arturo dal clone in `~/.claude` al plugin. È lo strato trasversale Ingresso: separa Arturo dall'Orsa senza toccare i file della persona. Il contratto degli strati sta in [`strati.md`](strati.md), la catena di fiducia in [`fiducia.md`](fiducia.md).

## Come funziona (F4, 5/11/2026)

Il clone riceve gli aggiornamenti firmati fino al 31 gennaio 2027. Dopo quella data i rilasci escono solo come plugin, e l'avvio del clone continua a ricordare il passaggio. La data è quella della [roadmap](../ROADMAP.md#passaggio), e la dice anche l'avviso all'avvio (`FINE_COPIA` in `bin/migra.py`).

Chi ha Arturo come clone in `~/.claude` passa al plugin con `arturo migra` (`bin/migra.py`). Prima si lancia la prova, che non tocca niente; poi la migrazione vera, con Claude Code chiuso, da un Terminale.

```
arturo migra --prova   rapporto: PRONTA o FERMA coi motivi, cosa cambia, cosa resta della persona
                       → ~/.claude/data/migra/rapporto-<data>.txt, da mandare con /segnala
arturo migra           1 controlli del rapporto, e nessuna sessione di Claude Code aperta
                       2 copia di sicurezza: ~/.claude-arturo-clone-<data>/copia (.git, file di Arturo,
                         settings.json, file dei plugin, ancora, file di blocco) + codice (bin e hooks
                         di chi migra, da cui si lancia indietro) + migra.json coi passi
                       3 personale.py separa --senza-commit: /inizio cambiato → personale/inizio.md
                       4 catalogo → ancora = chiave del clone → tag firmato e sha (verifica_catalogo)
                         → claude plugin install → la copia torna col MANIFEST firmato?
                       5 settings.json in una scrittura: via gli hook di Arturo, unione a tre vie col
                         frammento del plugin, file di blocco
                       6 i file di Arturo e .git escono da ~/.claude (la copia li tiene)
                       un passo che fallisce → indietro da solo (uscita 1, 3 per una possibile
                         compromissione, 4 se il computer non sa verificare la firma)
arturo migra indietro  toglie plugin e catalogo messi dalla migrazione, riporta ogni file dalla copia
```

- **La base dell'unione** è il `settings.json` di Arturo da cui il clone è partito (`git show <merge-base>:settings.json`), tradotto come il pacchetto traduce il suo (barra dal puntatore, stile `arturo:`). Una voce che la persona ha lasciato com'era prende il valore del plugin, una voce sua resta sua, una voce cambiata da tutte e due le parti ferma la migrazione e si nomina.
- **Gli hook che escono** sono quelli che lanciano un file di Arturo dentro `~/.claude`, anche se il plugin non li porta più: dopo il passo 6 quel file non c'è. Un hook della persona resta. Una barra in basso della persona che usa un file di Arturo ferma la migrazione.
- **Il rapporto** nomina i file di Arturo e conta quelli della persona, senza nomi e senza i valori dei settings: va a chi mantiene Arturo.
- **Una `~/.claude` con Arturo come `upstream`** (il repository della persona) si migra solo con `--unica-macchina`, dal 9/11/2026 (segnalazione n. 62). `.git` e `.gitignore` restano, e i file di Arturo escono con un commit nel repository della persona, che la `/fine` dopo pubblica. `migra indietro` lo annulla con un `git revert`, senza sostituire `.git`, che nel frattempo può avere commit suoi. Con più computer il commit arriverebbe agli altri alla prima sincronizzazione e lì toglierebbe Arturo e le guardie senza avviso. Per questo senza `--unica-macchina` la migrazione si ferma, e con più computer segue i passi della sezione [Con più computer](#con-più-computer).
- **Un clone vecchio** migra col suo `bin/migra.py`, che nello stesso processo carica `bin/impostazioni.py` dal plugin nuovo. Quel file non può contare sul `radici.py` del clone: se gli manca un nome, prende il `radici.py` accanto a sé. Dalla 0.2.30 alla 0.2.52 mancava questo passo, e un clone prima della 0.2.30 si fermava con un ImportError e tornava indietro (MG23, 24/12/2026).
- **La sessione aperta** blocca la migrazione: una sessione partita col clone ha gli hook in `$ARTURO_CODICE/hooks`, e dopo il passo 6 ogni hook mancante bloccherebbe le sue azioni.
- Il demone fsmonitor di git tiene aperta `.git`: la migrazione lo spegne per i suoi git, e copia e confronto saltano i socket.
- **Il CLAUDE.md** resta della persona. Le regole consigliate che `/setup` ci aveva scritto col plugin arrivano anche col metodo all'avvio: il rapporto le conta, e dopo la migrazione `arturo personale regole-doppie` le elenca e con `--togli` le toglie, con la copia in `CLAUDE.md.prima-del-plugin` (#4874, banco `tests/test_regole_doppie_2026_11_06.py`). Si toglie solo una riga uguale per intero alla regola, e senza un seguito rientrato: una riga che le somiglia si elenca e resta.
- Il banco `tests/test_migra_2026_11_05.py` (MG01-MG23) prova tutto con la CLI vera, in un `CLAUDE_CONFIG_DIR` di prova: rapporto, sessione aperta, migrazione, ritorno identico file per file, tag non firmato, conflitto nei settings dopo l'installazione, `upstream` senza e con `--unica-macchina` (MG07, MG18).

## Con più computer

Chi usa Arturo su più computer ha `~/.claude` come repository suo, con Arturo come `upstream`, e lo tiene allineato con `/fine` e `/inizio`. La migrazione toglie i file di Arturo con un commit in quel repository. Alla prima sincronizzazione il commit arriva agli altri computer e lì toglie Arturo e le guardie. Per questo si migra un computer alla volta, in quest'ordine:

1. Su ogni computer chiudi il lavoro con `/fine`, così il repository ha tutto. Poi chiudi Claude Code su tutti i computer.
2. Sul primo computer, da un Terminale: `arturo migra --prova --unica-macchina`, poi `arturo migra --unica-macchina`. La bandiera dice che in questo momento il repository lo usa solo questo computer: gli altri sono chiusi.
3. Sempre sul primo computer apri Claude Code, scrivi `/setup` e poi `/fine`. `/fine` pubblica il commit della migrazione e i file nuovi di `personale/`.
4. Su ogni altro computer, con Claude Code chiuso, da un Terminale (su Windows in Git Bash):

   ```bash
   git -C ~/.claude pull --ff-only
   curl -fsSL https://raw.githubusercontent.com/stellakamikaze/arturo/landing-v2/sito/installa.sh | bash
   ```

   Il primo comando scarica il commit: i file di Arturo escono, e `settings.json` arriva col plugin acceso e senza gli hook della copia. Fra i due comandi quel computer non ha le guardie: lanciali uno dopo l'altro. Lo script vede un repository tuo senza i file di Arturo, controlla la firma del rilascio e fa installare il plugin a Claude Code. Il catalogo, la copia del plugin e l'ancora della chiave stanno in `plugins/` e in `arturo/`, che `.gitignore` tiene fuori dal repository: ogni computer ha i suoi.
   Se lo script si ferma (rete, OpenSSH vecchio), quel computer ha i permessi larghi di Arturo senza le sue guardie. Non aprire Claude Code finché lo script non riesce. Se ti serve aprirlo prima, togli quei permessi: la sezione [Togliere Arturo](#togliere-arturo) dice come.
5. Apri Claude Code. L'avvio controlla la copia del plugin con la firma, come sul primo computer.

Per tornare indietro prima del passo 4 basta `arturo migra indietro` sul primo computer, seguito da `/fine`. Dopo il passo 4 un computer ha già il plugin, e il ritorno della copia gli metterebbe le guardie due volte: scrivi a chi mantiene Arturo con `/segnala`.

La prova dei passi 4 e 5 (22/11/2026, Claude Code 2.1.330, Mac): una `~/.claude` di prova col repository della persona dopo il commit della migrazione, `upstream` su Arturo e senza `bin/arturo`. Lo script ha installato `plugin-v0.2.23` dal catalogo vero; la firma del MANIFEST è valida e nessun file è cambiato. Nel repository resta da salvare solo `settings.json`, con le stesse voci in un altro ordine.

## Togliere Arturo

`/setup` scrive in `settings.json` permessi larghi: la modalità auto e gli allow su Write, Edit, `cp` e `mv`. Valgono solo con le guardie di Arturo accese. Prima di spegnere o togliere il plugin, togli quei permessi:

```bash
python3 "$(cat ~/.claude/arturo/radice)/bin/arturo" impostazioni togli
```

Per togliere Arturo del tutto basta un comando, con Claude Code chiuso. Toglie anche le regole di blocco, la barra, lo stile e la sandbox accesa da Arturo, poi lancia `claude plugin uninstall arturo@arturo`. Le tue voci restano:

```bash
python3 "$(cat ~/.claude/arturo/radice)/bin/arturo" lascia
```

`impostazioni togli` toglie da `settings.json` gli allow, la modalità auto, le regole `autoMode` che consentono e la scrittura della sandbox, se li ha scritti Arturo e non li hai cambiati. Restano le regole di blocco (`deny`, `ask`, `soft_deny`), i permessi che avevi prima di Arturo e quelli aggiunti da te. Se avevi già la sandbox accesa, escono anche le eccezioni che Arturo ci aveva messo. La copia di prima va in `settings.json.prima-di-togli`. Con Arturo di nuovo acceso, `arturo impostazioni applica` rimette tutto. Quando un aggiornamento non verificato fa spegnere il plugin, Arturo lo fa da solo.
