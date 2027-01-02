# /fine completo

Commit, todo, memoria e handoff partono in un messaggio solo, coi tool in parallelo.

## FASE 1 · Destino di ogni file

L'INVENTARIO propone, tu decidi, e aggiungi i file che non ha visto. Ogni file finisce dove sopravvive a un riavvio,
mai scratchpad o `/tmp`:
- **repo**: codice, testi e note del progetto. Un file scritto fuori si copia dentro.
- **archivia**: un documento fuori da un repository. Chiedi alla persona dove lo tiene e spostalo dopo il sì.
- **resta**: un file pesante o creato online. L'handoff scrive dove sta.
- **scarto**: prove e copie superate: `- Cestino, aspetta il sì: <percorso>`.
- **skill**: uno script nato mentre era in uso una skill della persona. Se serve di nuovo va in `~/.claude/skills/<nome>/`,
  con la sua riga in `## Attrezzi` del `SKILL.md`.

Una bozza di email riceve un esito nell'handoff. Ferma con `TaskStop` shell e Monitor accesi: un'attesa lunga è un todo
con la data o un job di `bgjob.sh`.

## FASE 2 · Commit del progetto

- **Validate.** VERDE: commit. Con ROSSO o INCONCLUSIVO sul codice, il codice toccato resta fuori e l'errore esatto diventa
  un todo. I casi: `~/.claude/shared/validation-gate.md` (mode=quick).
- **Completezza.** `structural-completeness-reviewer` solo per un refactoring, una rimozione o codice in
  oltre 5 file. I gap: un solo todo.
- **Commit per pathspec**, in una riga: `git add -- <file> && git commit -m "<messaggio>" -- <file> && git show --stat
  --oneline HEAD`. Mai `git add .` o `-A`, mai `.env`, credenziali o file temporanei, niente riga Co-Authored-By.
- Senza git: `git -C <cartella> init -b main`, mai nella HOME, con un `CLAUDE.md` breve e un `.gitignore`; poi `bash
  ~/.claude/bin/identita-git.sh .`. Se lo script stampa `AVVISO`, il commit parte e nella chiusura inviti a scegliere
  un'identità con `/setup`. Solo `MANCA` lo ferma.

## FASE 3 · Todo e handoff

**Todo.** Cosa resta, cosa è fallito, quali chiudere, in una chiamata Bash:

```bash
python3 ~/.claude/bin/arturo todo aggiungi "verbo e oggetto" --chi io --priorita media --note "cosa serve per riprendere"  # o --dopo ID
python3 ~/.claude/bin/arturo todo fatto ID  # anche: ferma ID "motivo" · nota ID "testo" · modifica ID --chi tu
python3 ~/.claude/bin/arturo todo proponi "verbo e oggetto" --genere miglioria --note "perché"
python3 ~/.claude/bin/arturo todo stato "a che punto è, in una frase" --progetto PROGETTO
```

- È un todo solo ciò che la persona ha chiesto, o il resto di quel lavoro: al massimo 3 nuovi, più rilievi in uno con l'elenco
  nelle note. Il resto si propone (controllo, miglioria, documento, pulizia, ricerca, contatto, altro) e la chiusura lo
  chiede. Un passo tuo piccolo e reversibile si fa. Exit 4: c'è già, aggiungi una nota. 5: lascia perdere.
- Chi vale `tu`, `decidi` o `io`, e non passa mai da tu a io o decidi senza un sì. Il todo di questa sessione non resta in
  corso. Gli altri casi: `~/.claude/shared/fine-handoff.md`.

**Handoff.** Scrivilo con Write nel file della riga `HANDOFF:`, mai nel repository del progetto. La tabella `## Task Pendenti`
la aggiunge la chiusura dai todo aperti. Una sezione vuota si toglie.

```markdown
# Session Handoff - AAAA-MM-GG HH:MM
## Progetto
<le righe di INTESTAZIONE> e, se ci sono: - Filone: <nome, sempre lo stesso> · - Piano: <percorso · step N di M fatto>
## Ripartenza
<Per la persona fra una settimana, tre o quattro frasi senza gergo, hash e nomi di file: cosa esiste adesso, dove vi siete
fermati e perché.>
Prossimo passo: <una azione col gesto che serve: "mi dici quale account uso">
## Decisioni
1. <decisione e motivo>
## Vicoli ciechi
- NON fare X: causa Y, con l'errore esatto se c'è
## File e materiali
- <file o oggetto> → <posizione finale: percorso, link, scarto>
## In sospeso
- <decisione rimandata o dubbio>
## Idee
- <idea> → #ID o P4 | → memoria [[nome-della-nota]] | → scartata: <motivo>
```

## FASE 4 · Memoria

Cosa di questa sessione serve fra tre mesi e può ripresentarsi? Anche le CORREZIONI DELLA SESSIONE passano da qui.
Una chiamata per voce, senza heredoc, e nel testo niente `"`, `$` o apici rovesciati.
- **Vale per questo progetto**: la scheda, che `/inizio` rilegge ovunque. Senza chiedere, solo i fatti che
  le NOTE DI CLAUDE CODE non hanno: `python3 ~/.claude/bin/arturo memoria scheda <slug> --cosa "<cos'è, solo la prima volta>"
  --cartella "<cartella>" --decisione "<scelta chiusa>" --errore "NON fare X: causa Y"`. Se a chiudere è la persona,
  una trappola va anche nel suo `CLAUDE.md`, se c'è, con un Edit solo prima del commit.
- **Vale per ogni progetto**: una nota. Prima `arturo memoria cerca "parole"`: se c'è, aggiorna quella. Poi `python3
  ~/.claude/bin/arturo memoria nota --tipo user|feedback|project|reference --nome <nome-coi-trattini> --descrizione "<una riga>"
  --testo "<il fatto, con **Why:** e **How to apply:** se è un feedback>"`. La salvi senza chiedere.
- **Un lavoro consegnato, o la risposta di chi lo ha ricevuto**: `python3 ~/.claude/bin/arturo esito segna "<lavoro>" --per
  "<chi>" --stato consegnato|accettato|rifiutato|finito --cifra "<se c'è>" --imparato "<una cosa>" --file "<quello consegnato>"
  --parole "<tema, settore, tipo>" --fonte "<da dove si sa>"`. Solo ciò che hai visto o che ha detto la persona: un invio è `consegnato`, mai `accettato`.
- **Vale per una skill della persona**: la correzione, anche quella con `[skill: <nome>]`, nata mentre quella skill era in uso,
  va in `~/.claude/skills/<nome>/` e non in memoria. Mostra la riga e scrivila dopo il sì. Una skill di Arturo non si tocca: `/segnala`.
- **Vale in ogni sessione**: una riga nel `CLAUDE.md` personale (`~/.claude/shared/fine-opzionali.md`).

Exit 4: memoria spenta, non chiedi. 5: un segreto, riscrivi senza. 6: la nota c'è già. Exit 7: la voce di un'altra persona, non si salva.
Mai todo, password, dati sensibili (salute, politica, religione, terzi), né come scrive la persona (skill `humanizer`).

**Se Arturo si è inceppato** (comando fallito, guardia su un lavoro legittimo, correzione della persona) e non è già partita,
una segnalazione sola: `/segnala` dal Passo 1, con `manda` e `--origine fine`.

## FASE 5 · La chiamata che chiude

Lancia il comando della riga `PER CHIUDERE`, con `; echo "rc=$?"` e `timeout: 600000`. Col sandbox acceso lancialo fuori
(`dangerouslyDisableSandbox`): fa tabella, gate, avvisi, indice, commit e push di `~/.claude`. Se si ferma, l'uscita dice cosa
fare: correggi solo quello e rilancialo.

## Chiusura

Poche frasi complete: cosa è salvato e dove (oltre tre materiali, uno per riga), cosa resta da fare e a chi tocca, come si
riprende.

> Ho salvato il capitolo tre nella cartella del libro. Resta da mandare la bozza all'editor: è pronta in Gmail e l'invio
> tocca a te. Per riprendere scrivi `/inizio libro`.

Commit, gate e sync restano nell'handoff. Un passo saltato o fallito si dice sempre, con l'effetto: "La copia online non è
riuscita: due salvataggi restano solo su questo computer". Una segnalazione partita porta il suo numero e "se non la vuoi,
dimmi ritirala".

Se hai scritto memoria segue **Memoria applicata**, una frase per voce. Poi ciò che la chiamata ha detto di mettere, e il blocco
di una proposta (`SCOPERTA`, `REGOLA`, igiene con coppie da unire: le unisci dopo un sì), uno solo. Con le note ricordate la
riga finale è "scrivimi **togli N** per toglierne una": al "togli N" lanci `arturo memoria togli N` e di nuovo la FASE 5. Le righe
del `CLAUDE.md` personale ancora in attesa chiudono con "scrivimi **salva** per scriverle".
