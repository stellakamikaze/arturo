# /setup col plugin (FASE 0)

Col plugin il codice di Arturo sta nella cartella dei plugin di Claude Code, e `~/.claude` è la
cartella della persona, non un repo di Arturo: è giusto così, e il resto della FASE 0 sul clone non vale.

Dopo la risposta su cosa esce dal computer (FASE 0), e prima della FASE 1, applica le impostazioni che un plugin non può portare (permessi, `env`, barra in basso, stile):
- prima di tutto lancia `python3 "$ARTURO_CODICE/bin/arturo" aggiunte base --se-nuova`: chi installa adesso parte coi permessi di
  base, e quelli per chi sviluppa o ha server suoi li sceglie nel secondo tempo. Chi usa già Arturo tiene tutto.
  Poi rilancia `python3 "$ARTURO_CODICE/bin/arturo" impostazioni stato`, perché quello della FASE 0 li contava ancora;
- prima del sì di' cosa cambia per la persona, con le righe che `stato` stampa. In quest'ordine: cosa farai senza
  chiederle il sì (`permissions.allow`, per gruppi: leggere, scrivere e spostare file, cercare e leggere sul web, usare
  il browser, i comandi), la modalità auto, cosa non potrai fare (`permissions.deny`: quante regole e i tre gruppi
  più importanti), la barra, la lingua e lo stile. Nello stesso messaggio offri l'elenco intero e chiedi conferma,
  perché cambia `~/.claude/settings.json`;
- col sì lancia `python3 "$ARTURO_CODICE/bin/arturo" impostazioni applica`. La prima volta salva una copia in
  `settings.json.prima-di-arturo`, e il file di blocco `data/arturo-impostazioni.lock` ricorda cosa ha
  scritto Arturo e cosa la persona aveva già: un aggiornamento cambia solo quelle voci;
- una riga `TENUTA: <voce>` dice che la persona aveva già quella voce (la barra in basso, la lingua, lo
  stile) e che resta la sua: dillo in una frase. Se vuole quella di Arturo: `applica --di-arturo <voce>`;
- una riga `DA DECIDERE: <voce>` dice che la persona e Arturo hanno valori diversi (permessi, sandbox, `env`).
  Le altre voci, con le regole di blocco, sono già scritte. Mostra i due valori e chiedi quale tenere: la sua
  resta con `applica --mia <voce>`, quella di Arturo arriva con `applica --di-arturo <voce>`. Le voci si possono
  decidere tutte in un comando solo;
- se elenca hook doppi (li lascia un Arturo installato prima come clone), spiega che scatterebbero due
  volte e, col sì, lancia `applica --togli-doppi`. Gli hook tuoi, che il plugin non porta, restano;
- chiudi con `impostazioni stato`: deve dire "già applicate" senza hook doppi.
Il metodo di Arturo (`$ARTURO_CODICE/shared/metodo.md`) col plugin arriva da solo all'avvio di ogni sessione.

Nel secondo tempo salta anche la FASE 7: per chi parte dal plugin `~/.claude` di solito non è un repository, e la sincronizzazione
tra macchine di `/setup` vale solo col clone. Se lo è già (chi viene dal clone, o chi ce l'ha messa da sé) vale la
sezione "Multi-macchina" del README. Se la persona vuole un salvataggio fuori dal computer, c'è la copia privata su
GitHub: segui `$ARTURO_CODICE/shared/copia-github.md`, che manda memoria, todo e handoff solo dopo un sì sull'elenco. Dillo in una riga se la persona usa più computer, e aggiungi che su un
secondo computer non si fa `git init` in `~/.claude` per collegarlo al repository di un altro: la cartella
ha sessioni, cronologia e backup, e un merge col repository di un clone toglie i file di Arturo
(segnalazione n. 111). Su ogni computer si installa il plugin. La guardia chiede conferma a un `git init`
in `~/.claude`. L'identità di Git della
FASE 1 invece vale: `identita-git.sh` non chiede un repository in `~/.claude`.
