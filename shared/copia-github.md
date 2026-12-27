# La copia privata su GitHub

Per la sessione che accende la copia di memoria, todo e handoff su un repository privato della persona. Vale per chi ha
Arturo come plugin. È un salvataggio a senso unico: non tiene allineati due computer, e da GitHub non torna niente da solo.

Lancia ogni comando così: `python3 "$ARTURO_CODICE/bin/arturo" copia …`. Il repository lo crea quel comando: non usare
`gh repo create`, `git init` o `git push` al suo posto, perché salteresti i controlli.

## 1. L'elenco
Lancia `copia mostra`. Riporta alla persona, con le tue parole ma senza togliere niente: cosa esce e quanto pesa, cosa
resta qui, il nome del repository. Aggiungi che nei riepiloghi e nella memoria ci possono essere nomi e fatti di altre
persone. Se il comando dice che la cartella di Claude è già un repository, dillo e fermati: la copia c'è già.

## 2. L'accesso a GitHub
Solo se `mostra` dice che manca.
- Manca il programma `gh`: installalo tu (`brew install gh`, su Windows `winget install --id GitHub.cli`), dopo averlo detto.
- Manca l'accesso: la persona lo fa nel browser. Se non ha un account, lo crea su github.com. Sul Mac apri tu la finestra:
  `osascript -e 'tell app "Terminal" to do script "gh auth login --hostname github.com --git-protocol https --web"'`
  Su Windows la persona apre PowerShell e incolla `gh auth login --hostname github.com --git-protocol https --web`.
  Dille che il codice da copiare compare in quella finestra. Poi rilancia `mostra`.

## 3. Il sì
Chiedi, in un messaggio suo, se può partire: "Creo il repository privato NOME su GitHub e ci mando queste cartelle?".
"Voglio la copia", detto prima di vedere l'elenco, non basta. Aspetta la risposta. Se vuole un altro nome, rilancia
`copia mostra --nome …`: il codice cambia.

## 4. Accendi
Lancia il comando che `mostra` ha stampato nell'ultima riga. Poi:
- `Copia privata accesa`: di' dove sta e che parte da sola a ogni `/fine`.
- Exit 7: c'è una chiave in un file. Il comando dice quale, senza il valore. Non è uscito niente. Proponi di togliere la
  chiave dal file; dopo il sì toglila e rilancia. Se è un falso allarme, dillo e fermati.
- Exit 3: GitHub non risponde o rifiuta. Leggi il motivo. Se il repository non risulta privato, non cambiarlo tu: dillo.
- Il nome c'è già: proponine un altro. Non usare un repository che la persona ha già.

## Dopo
- `copia` dice se è accesa, l'ultimo invio e, se è ferma, perché. `copia spegni` la ferma; il repository lo cancella la
  persona su GitHub.
- Se il repository diventa pubblico gli invii si fermano e `/fine` lo dice. Ciò che era già lì è visibile a tutti: dillo subito.
- Per riprendere i file, per esempio su un computer nuovo: `gh repo clone NOME` in una cartella vuota, mai dentro
  `~/.claude`. Poi copia in `~/.claude/data/` solo quello che manca, dopo aver mostrato cosa cambierebbe.
