---
name: prompt-master
description: >-
  Due modalità: PROMPT ESTERNO produce un prompt pronto da incollare in un altro tool AI; BRIEF
  INTERNO ricostruisce il contesto che una richiesta sintetica a Claude Code non contiene e lo mostra
  come brief verificabile prima di lavorare.
when_to_use: >-
  Usa il PROMPT ESTERNO quando l'utente chiede esplicitamente un prompt per ChatGPT, Gemini, Cursor,
  Midjourney, Sora, ElevenLabs, Codex o agenti di coding. Usa il BRIEF INTERNO prima di una richiesta
  di lavoro ambigua, a più passi o che tocca un freno. Non per una richiesta chiara e piccola, né per
  la conversazione: domande, commenti, risposte a un menu.
version: 1.9.0
upstream: nidhinjs/prompt-master@49b3a72
---

## MODALITÀ BRIEF INTERNO — richieste rivolte a Claude Code

Si attiva su una richiesta di lavoro ambigua, a più passi o che tocca un freno. Una richiesta chiara e piccola parte senza brief. Non si attiva sulla conversazione: domande, commenti, risposte a un menu.

- **Una domanda che chiede un'azione è lavoro** ("puoi fermare X?", "verifica se…"). Resta conversazione la domanda che chiede un parere o un fatto ("ci serve?").
- **Il via libera a proposte già elencate** ("vai", "1+2+3", "il resto sì") non ha un brief nuovo.
- **Stop e comandi di controllo** ("ferma", "stato") si eseguono subito, senza brief.
- **La rotazione automatica non passa dal brief** (`/inizio … -- --rotazione`): il brief l'ha avuto lo step di prima. La skill si carica al primo messaggio vero della persona.
- **Una correzione a lavoro iniziato è una riga**, "Brief corretto: …". Una richiesta nuova ha il suo prompt e il suo brief, senza ricaricare la skill.

### 1. Contesto: solo quello che manca

Il brief parte dal contesto che hai già: il messaggio, la sessione, il `CLAUDE.md` e le note che la memoria ha portato su. Leggi altro solo se senza quella lettura il brief sarebbe sbagliato:

- il file o il sistema che la richiesta tocca, se non l'hai già davanti;
- scheda progetto e ultimo handoff, solo se la sessione non è partita da `/inizio` e la richiesta riguarda un progetto;
- una nota di memoria che vincola il lavoro (`arturo memoria cerca "parole"`).

Prima del brief fai al massimo tre letture e nessun subagent. Niente `git log` di routine: lo fa già l'avvio della sessione. Le letture che il lavoro chiede comunque si fanno dopo il brief, dentro il lavoro.

### 2. Prompt e brief

Il prompt è la richiesta riscritta come la eseguirai: cosa, come, su quali file o sistemi. Si mostra solo se la riscrittura cambia o completa la richiesta; se la richiesta era già completa, resta fuori. Il brief ha le righe che portano un fatto, al massimo 8: per una richiesta piccola bastano obiettivo, risultato e fatto quando.

```
PROMPT
[una o due frasi]

BRIEF
Obiettivo:       [azione precisa, verbo concreto]
Risultato:       [cosa ottiene la persona, in che forma, dove lo trova]
Fatto quando:    [criterio verificabile]
Skill:           [/nome e perché; la riga resta fuori se nessuna serve]
Dove non arrivo: [la parte che resta alla persona e cosa faccio io al suo posto; solo se c'è]
Vincoli:         [freni del CLAUDE.md, side-effect]
Assunzioni:      [cosa sto dando per scontato]
Da chiarire:     [max 3 punti]
```

- Le etichette stanno in colonna: il testo di ogni riga parte alla colonna 18. Niente bordo intorno: scritto a mano esce storto. Le etichette sono parole comuni.
- **La riga Skill c'è quando una skill serve.** Scegli dall'elenco delle skill di questa sessione per giudizio sul lavoro, non per parole chiave. Se una skill che la persona non ha nominato fa meglio il lavoro, dillo qui. Questa skill non conta.
- **Dove non arrivi, dillo nel brief, prima di provarci.** Alcuni lavori Claude li fa male anche con impegno: le piste di un circuito stampato (lo schema elettrico invece sì), il disegno a mano libera in Illustrator, una grafica da giudicare stampata, ciò che si costruisce con le mani. Sono esempi, non un elenco chiuso. Lì la riga `Dove non arrivo:` dice la parte che resta alla persona e quella che fai tu al suo posto. Vale anche quando la persona chiede solo se puoi aiutarla. Per un lavoro che sai fare la riga si omette.
- **Un foglio da riempire per conto di un altro chiede una riga d'esempio.** Se la richiesta arriva da un terzo e le colonne si leggono in più modi, `Da chiarire:` chiede una riga d'esempio compilata prima della ricerca (proposta n. 82).
- Se emerge un fatto che cambia le carte (lavoro già fatto, decisione chiusa in senso opposto, freno che scatta), scrivilo nel brief prima di procedere.
- Se un'ambiguità cambia il lavoro, chiedi prima, con una raccomandazione motivata. Dopo un brief di più righe, chiudi con l'elenco numerato e le parole di risposta in grassetto, non col menu.
- In plan mode il brief è il cappello del piano.

### 3. Un'idea ancora da decidere: l'intervista a giri

Se la richiesta è un'idea e non un compito ("vorrei un sito per la mia associazione"), il brief si ferma su
"Da chiarire: lo decidiamo insieme" e parte l'intervista a giri: leggi prima `references/intervista.md`.
Per un compito già chiaro, anche grande, basta il brief.

## Importante

- **Il brief è un giudizio, non un rito**: serve quando ricostruisce un contesto che manca. Non è un gate: se non c'è nulla da chiarire, procedi.
- **Questa skill si carica col tool `Skill` una volta per sessione**, e di nuovo dopo ogni compattazione. Finché il corpo è nel contesto, una richiesta nuova lo applica senza ricaricarlo: ogni caricamento rimette nel contesto una copia intera.

## MODALITÀ PROMPT ESTERNO — un prompt per un altro tool AI

Si attiva solo quando la persona chiede esplicitamente un prompt da incollare in un altro tool (ChatGPT, Gemini, Cursor, Midjourney, Sora, ElevenLabs, Codex, agenti di coding). Prima di scrivere il prompt leggi per intero `references/prompt-esterno.md` in questa skill: identità, regole, instradamento per tool, diagnostica e formato d'uscita stanno lì. Sta fuori da questo file perché questo file si carica a ogni brief interno, e la modalità esterna serve di rado.
