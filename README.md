# Arturo

**Arturo è un harness per il lavoro della conoscenza, pensato per chi usa già l'intelligenza artificiale in chat e non ha mai aperto un terminale.** Un progetto di [Federico Nejrotti](https://stellakamikaze.org) · [stellakamikaze.org](https://stellakamikaze.org).

Un harness è l'insieme di regole e strumenti che sta intorno a un'intelligenza artificiale e le dice come lavorare: cosa può fare da sola, cosa deve chiederti, dove tiene la memoria del lavoro. L'IA che usi in chat, al lavoro nelle tue cartelle. Prima di fare danni, chiede a te.

[![Licenza MIT](https://img.shields.io/badge/licenza-MIT-0a66ff)](LICENSE) [![Ultima versione](https://img.shields.io/github/v/release/stellakamikaze/arturo?label=versione&color=0a66ff)](https://github.com/stellakamikaze/arturo/releases) [![Sito](https://img.shields.io/badge/sito-arturo.stellakamikaze.org-0a66ff)](https://arturo.stellakamikaze.org)

> **In English.** Arturo is a harness for knowledge work, made for people who already use AI in chat but have never opened a terminal. In a chat window you gather the material yourself and paste it in. In Claude Code the AI fetches it from your folders, and from your email and calendar once you connect them. Arturo adds rules that ask for your yes before anything that can't be undone, such as deleting a folder or sending an email, and commands that close a session with a summary and pick it up the next day. It is free and open source (MIT). Its commands, guard messages and documentation are in Italian, and will stay so. Overview in English: [arturo.stellakamikaze.org/en](https://arturo.stellakamikaze.org/en/).
>
> **What you need.** A paid Anthropic plan that includes Claude Code; macOS, Linux or Windows (on Windows, inside Git Bash); git 2.34, OpenSSH 8.2, Python 3.8 and Node 18, or later versions. `/setup` also turns on Claude Code's auto mode: most commands run without asking, and Arturo's guards stop the ones that can do damage. If you remove the guards, turn auto mode off too.
>
> **What leaves your computer.** What you write, and what Claude reads, goes to Anthropic. Usage events go to the maintainer only after you say yes in `/setup`: names of commands and numbers, never your texts or files. They are not anonymous, because the random id stays the same. Problem reports are separate: when something in Arturo breaks, Claude writes a short report and sends it, then tells you what was sent and how to withdraw it. After `arturo segnalazioni manuali` each report waits for your yes. Full policy, in Italian: [`docs/privacy.md`](docs/privacy.md).

Claude Code è l'IA di Anthropic che lavora sui file del tuo computer: legge e scrive i tuoi documenti, cerca sul web, prepara le bozze delle email e riprende il lavoro dal punto in cui l'avevi lasciato. Arturo te lo consegna già configurato, in italiano, con regole che chiedono una conferma prima di ogni gesto che non si annulla, come cancellare una cartella, mandare un messaggio o mettere una password in un commit. Arturo è gratuito e open source, con licenza MIT; Claude Code richiede un abbonamento a pagamento ad Anthropic.

La guida passo per passo sta su [arturo.stellakamikaze.org](https://arturo.stellakamikaze.org): ci vuole circa un'ora per tutto, il primo lavoro arriva subito dopo le protezioni, e ogni comando è già scritto: lo copi e lo incolli. Funziona su Mac, Windows e Linux. Su Linux lo provano i banchi automatici; l'uso di ogni giorno, finora, è su Mac e Windows. Quali sistemi provano i banchi, e quali no, lo dice [Requisiti](#requisiti).

Arturo nasce dalla configurazione con cui lavoro in Claude Code, ripulita dai miei dati, dalle credenziali e dai riferimenti alle mie macchine. Lo sviluppo ogni giorno, e gli aggiornamenti arrivano a chi lo usa in automatico, con una firma che prova che vengono da me.

---

## In breve

Se arrivi qui per la prima volta, queste sei righe bastano per decidere. Ognuna rimanda alla sua sezione.

- **Cos'è.** Un insieme di regole, comandi e memoria che si aggiunge a Claude Code. Claude lavora nelle tue cartelle e ti chiede un sì prima di un gesto che non si annulla.
- **Per chi è.** Per chi scrive, cerca, organizza e consegna lavori fatti di parole e documenti, e non programma ([Per chi è](#per-chi-è)).
- **Come si installa.** Apri Claude Code e incolla una frase. Claude fa il resto e chiede un sì a ogni passo ([Installazione](#installazione)).
- **Il primo comando.** `/setup`, una volta sola. Poi `/inizio` quando cominci a lavorare e `/fine` quando smetti ([Il primo comando](#il-primo-comando)).
- **Come si toglie.** Con un comando. I tuoi file restano sul tuo computer ([Come si toglie](#come-si-toglie)).
- **Cosa esce dal tuo computer.** La conversazione va ad Anthropic, come sempre con Claude Code. A chi mantiene Arturo arrivano nomi di comandi e numeri, mai i tuoi testi, e si spegne con un comando ([Cosa esce dal tuo computer](#cosa-esce-dal-tuo-computer)).

---

## Come si presenta

Arturo si aggiunge a Claude Code, quindi quasi sempre lo vedi in una finestra di terminale, dove tu e Claude vi scrivete in italiano. Le righe in inglese, come "Do you want to proceed?", sono di Claude Code. Le schermate vengono dal programma vero, ma i progetti che vedi sono inventati e le risposte di Claude sono scritte per l'esempio.

### La mattina: `/inizio`

Scrivi il comando col nome del progetto. Claude rilegge il riepilogo di ieri e le cose da fare, poi le divide in tre: quelle che può fare dopo una tua decisione, quelle che puoi fare solo tu e quelle che fa da subito. Nella schermata lo vedi col nome per esteso, `/arturo:inizio`: è lo stesso comando.

<img src=".github/schermate/inizio.png" width="780" alt="Una sessione che riparte dal progetto Guida dei fiumi: a che punto è il lavoro, quattro cose da fare divise fra la persona e Claude, e una domanda sulla foto di copertina">

### Prima di un gesto che non si annulla

Qui Claude sta per cancellare una cartella. Arturo lo ferma e ti dice quanti file sono, quanto pesano e di quando è l'ultima modifica, perché dal terminale una cartella cancellata non passa dal cestino. Se rispondi "No", la cartella resta dov'è.

<img src=".github/schermate/cancellazione.png" width="780" alt="La domanda di Arturo prima di cancellare la cartella prove-vecchie: sei file, 19 KB, modificati fino al 14 marzo 2026">

Arturo ti ferma anche quando in un file che stai per salvare c'è una chiave di accesso, cioè una password usata dai programmi. Il progetto conserva tutte le versioni salvate, quindi la chiave si leggerebbe ancora anche dopo che l'hai tolta dal file.

<img src=".github/schermate/chiave.png" width="780" alt="La domanda di Arturo prima di salvare in git uno script che contiene una chiave di accesso a GitHub">

### Le cose da fare

Chiedi a Claude di ricordarti una cosa, con le parole che useresti con una persona. La segna fra le cose da fare del progetto e, se dici un giorno, ci mette la scadenza.

<img src=".github/schermate/ricordami.png" width="780" alt="Alla richiesta 'ricordami di portare le bozze in biblioteca martedì' Claude risponde di averlo segnato, e dice che cosa viene prima">

`/dafare` apre l'elenco accanto alla conversazione. Il tasto `f` segna una cosa come fatta, il tasto `o` apre una sessione nuova per lavorarci.

<img src=".github/schermate/dafare.png" width="780" alt="Il pannello di /dafare accanto alla conversazione, con le quattro cose da fare del progetto Guida dei fiumi e i tasti per cambiarle">

Se preferisci il browser, chiedi a Claude di aprire la pagina delle cose da fare (`arturo web`). La pagina sta solo sul tuo computer: da internet non la vede nessuno.

<img src=".github/schermate/pagina.png" width="780" alt="La pagina delle cose da fare nel browser: da dove partire, una casella per aggiungere una cosa, e tre progetti con quello che manca a ognuno">

### La sera: `/fine`

Claude salva il lavoro, scrive il riepilogo e ti dice che cosa resta aperto. La mattina dopo `/inizio` riparte da qui.

<img src=".github/schermate/fine.png" width="780" alt="La chiusura della giornata: il capitolo 4 corretto e salvato, tre cose ancora aperte e il passo di domani">

---

## Tre promesse

Il primo caso d'uso è il lavoro con le parole e le informazioni: scrivere e revisionare, cercare e sintetizzare, tenere in ordine posta e documenti. Il secondo è costruire piccoli strumenti su misura per un tuo caso preciso, senza saper programmare. Perché il passaggio conta anche se non scrivi codice lo racconto [più sotto](#perché-usare-il-terminale-anche-se-non-scrivi-codice).

A chi lo usa Arturo fa tre promesse:

1. **Si configura con te, senza codice**: lo installi incollando una frase in Claude Code, e `/setup` lo configura con te: poche domande, poi un primo lavoro su un tuo documento. Le regole di sicurezza ci sono dal primo minuto, quindi prima di un gesto che non si annulla, come cancellare una cartella o mandare un'email, Claude ti chiede un sì.
2. **Ricorda i progetti fra una sessione e l'altra**: `/fine` chiude la sessione con un riepilogo e le cose da fare, e la mattina dopo `/inizio` riparte da lì, dallo stato vero dei file. Così un lavoro che dura settimane non si perde fra una conversazione e l'altra.
3. **Ti propone cosa automatizzare**: oggi `/guidami` nota le richieste che tornano uguali da una sessione all'altra e te le propone come cose da delegare. Con la Scoperta Arturo legge anche come cambiano i file su cui lavori, e quando trova un lavoro che ripeti, a fine sessione ti mostra le date e le modifiche, insieme a una bozza da leggere ([La Scoperta](docs/riferimento.md#la-scoperta-arturo-scoperta)). La skill nasce solo dopo il tuo sì, e puoi sempre annullarla.

La parte della configurazione che cresce con le tue correzioni e con i tuoi sì si chiama Orsa: come cresce lo spiega [Il ciclo dell'Orsa](#il-ciclo-dellorsa).

---

## Per chi è

Arturo è per chi lavora con la conoscenza: raccoglie materiali e ne ricava un lavoro da consegnare a qualcun altro. Di solito questa persona usa già l'IA in una chat web, e la chat resta: Arturo le dà un secondo posto dove lavorare, dentro le sue cartelle. In chat il materiale lo raccogli tu, e l'IA vede solo il pezzo che le incolli.

Le famiglie di mestieri sono sei. Per ognuna, un esempio di quello che Claude fa già oggi, se glielo chiedi:

- **La parola** (giornalismo, pubblicità, editoria, comunicazione): Claude scrive la bozza leggendo le fonti nella cartella del pezzo, anche quelle che in chat non avresti fatto in tempo a incollare.
- **L'immagine** (art direction, fotografia, grafica, video): mette in ordine la cartella dei riferimenti e ne ricava una pagina sola per il cliente, con le immagini scelte e le note.
- **L'insegnamento e la ricerca**: oltre alle slide, costruisce una pagina web in cui gli studenti provano da soli il concetto della lezione.
- **La produzione e l'organizzazione** (eventi, cultura, audiovisivo): confronta il foglio delle spese con le fatture e segna le voci che non tornano; se glielo chiedi, ne fa una pagina in cui il cliente cambia le voci e vede cosa succede al totale.
- **La consulenza e l'analisi**: legge la trascrizione di una riunione e ne ricava le decisioni e le cose da fare, ognuna con chi e quando, se la trascrizione lo dice.
- **L'archivio e la cura** (curatela, archivi, biblioteche): apre le schede una per una, anche centinaia, le riporta allo stesso formato in un foglio solo e segna i campi che mancano.

Per ogni famiglia, [I mestieri della conoscenza](docs/mestieri.md) elenca anche i materiali e i lavori che tornano.

### Di chi è il lavoro

In chat il modello e il contesto del tuo lavoro stanno nello stesso posto, sui server del servizio che usi. In Claude Code il modello resta dell'azienda che lo vende, ma la memoria, i riepiloghi delle sessioni e i todo che Arturo scrive stanno sul tuo computer, accanto ai documenti, in file di testo che puoi aprire. Li correggi a mano quando sbagliano, e restano tuoi se un giorno cambi strumento. Quello che Claude legge passa comunque dai server di Anthropic, come spiega [Cosa non è neutro](#cosa-non-è-neutro).

### Dove sta andando

Per chi arriva dalla chat c'è la voce "Arturo parte da quello che hai già fatto con l'IA" della [roadmap](ROADMAP.md): Arturo legge l'esportazione delle tue chat e ne ricava un indice dei tuoi lavori. Sul computer resta solo l'indice che approvi, lavoro per lavoro, e non il testo delle chat. Poi viene la voce "L'intervista che continua": `/inizio` ti fa al massimo una domanda al giorno sul tuo lavoro. Nella voce "Arturo ti propone cosa automatizzare" la Scoperta propone, oltre alle automazioni, anche sintesi e pagine web locali ([La Scoperta](docs/riferimento.md#la-scoperta-arturo-scoperta)).

Più avanti, la voce "Esportare un progetto e limitare cosa Claude legge" porta un comando per passare a un collega il contesto di un progetto, e la voce "Arturo ti propone uno spazio quando ti serve" porta le proposte di Melchior e dell'Orsa: Arturo te le fa quando la memoria è spenta e il lavoro cresce, o quando correggi spesso la stessa cosa. Lo stato di ognuna sta nella roadmap.

---

## Installazione

Arturo si installa come plugin di Claude Code. Per cominciare servono tre passi:

1. Installa Claude Code (vedi [Requisiti](#requisiti)).
2. Scrivi `claude` e incolla questa frase: `Installa Arturo: https://github.com/stellakamikaze/arturo/blob/landing-v2/INIZIA.md`. Claude installa Arturo e ti chiede un sì prima di ogni passo (vedi [Con Claude Code](#con-claude-code-consigliata)).
3. Scrivi `/exit` e riapri con `claude`, perché comandi e guardie si caricano all'avvio della sessione; poi scrivi `/setup`, che ti guida una cosa per volta.

Arturo si aggiorna da solo, come Claude Code. Quando esce una versione nuova la barra in basso te lo dice, e alla chiusura della sessione si installa. Si installano solo i rilasci firmati da chi mantiene Arturo. Se preferisci guardare prima, `arturo aggiornamenti manuali` lo spegne: da lì in poi `/aggiorna` ti mostra cosa arriva e installa dopo il tuo sì.

### Requisiti

Ti serve **Claude Code**, con un piano che lo include ([guida ufficiale](https://docs.anthropic.com/en/docs/claude-code)). Il resto lo controlla e lo installa Claude, col tuo sì.

| Strumento | Serve per | Note |
|---|---|---|
| **git** ≥ 2.34 con **OpenSSH** ≥ 8.2 | sessioni, sync, firma dei rilasci | senza OpenSSH 8.2 la firma degli aggiornamenti non si controlla e Arturo non si aggiorna |
| **python3** ≥ 3.8 | quasi tutte le guardie | solo standard library, nessun pip |
| **node** ≥ 18 | barra in basso, avviso sul contesto | senza, la barra scrive "Arturo: manca node" e l'avvio lo dice con la riga `NODE` |

**Sistemi.** macOS, Linux e Windows. Su Windows Arturo funziona solo dentro **Git Bash** (Git for Windows): senza, Claude Code esegue i comandi con PowerShell e le guardie di Arturo non li vedono. Il `python3` deve essere quello di python.org, non il rimando del Microsoft Store. Se manca un `python3` che funziona, le guardie non leggono i comandi: allora ogni comando della shell chiede conferma, e l'avvio lo dice con la riga `PYTHON:`. Claude e `/setup` controllano entrambe le cose.

**Sistemi provati.** I banchi di Arturo girano su GitHub Actions su tre sistemi: `macos-latest`, `ubuntu-latest` e `windows-latest`, quest'ultimo con Git Bash (`.github/workflows/gate.yml`). Il giro completo parte a ogni rilascio. A ogni push su `dev` girano Linux e Windows. Il profilo pulito (`tests/test_profilo_pulito.py`) installa Arturo come una persona nuova, con una config vuota in `CLAUDE_CONFIG_DIR` e la sandbox accesa. Gira su Linux a ogni push e a ogni pull request, e sui tre sistemi a ogni rilascio. Nessuna prova automatica copre WSL, le distribuzioni Linux diverse da Ubuntu e la sandbox vera di Claude Code: il banco la imita coi permessi dei file. L'uso di ogni giorno, finora, è su Mac e Windows.

Facoltativi: **`gitleaks`** (audit segreti), **`bw`** (Bitwarden CLI, per le credenziali), **`gws`** (Google Workspace CLI, solo per più account Google, vedi [Collegare Gmail, Calendar e Drive](#collegare-gmail-calendar-e-drive-opzionale)).

### Con Claude Code (consigliata)

1. Installa Claude Code col comando di Anthropic e fai il login.
2. Scrivi `claude` e incolla: `Installa Arturo: https://github.com/stellakamikaze/arturo/blob/landing-v2/INIZIA.md`
3. Claude scarica lo script, lo confronta con la copia su GitHub e lo lancia dopo il tuo sì. Se manca un programma, lo installa col tuo sì: le finestre di sistema le confermi tu.
4. Lo script aggiunge a Claude Code il catalogo di Arturo, controlla che indichi un rilascio firmato e fa installare il plugin. Poi controlla che la copia installata sia proprio quel rilascio. Login, conversazioni, `CLAUDE.md` e i tuoi plugin restano come sono. In `settings.json` Claude Code accende solo il plugin: permessi, regole di blocco e barra in basso li aggiunge `/setup`, col tuo sì.
5. Scrivi `/exit`, poi `claude`, poi `/setup`.

### A mano

Nel Terminale (macOS e Linux) o in Git Bash (Windows). La riga lancia lo stesso script, preso da GitHub:

```bash
curl -fsSL https://raw.githubusercontent.com/stellakamikaze/arturo/landing-v2/sito/installa.sh | bash
```

Lo script sta nel ramo `landing-v2` (`sito/installa.sh`): la riga lo prende da GitHub, la stessa copia che Claude confronta nella strada consigliata. Se Arturo è già installato, come plugin o come copia dentro `~/.claude`, si ferma e lo dice. Lo script controlla la firma del rilascio prima di installare. I due comandi qui sotto fanno la stessa installazione senza quel controllo: Claude Code installa il rilascio che il catalogo indica, e l'avvio di Arturo controlla poi la copia con la firma.

```bash
claude plugin marketplace add stellakamikaze/arturo#catalogo
claude plugin install arturo@arturo
```

Poi apri un terminale nuovo, scrivi `claude` e poi `/setup`.

### Togliere Arturo

`/setup` scrive in `settings.json` permessi larghi, come la modalità auto, che valgono solo con le guardie di Arturo accese. Prima di spegnere o togliere il plugin, lancia `arturo impostazioni togli`: toglie quei permessi e lascia le regole di blocco e le tue voci. Per toglierlo del tutto basta `arturo lascia`, che lo fa da sé e poi lancia `claude plugin uninstall arturo@arturo`. I passi stanno in [`docs/migrazione.md`](docs/migrazione.md#togliere-arturo), e cosa resta sul computer in [Come si toglie](#come-si-toglie).

### Arturo dentro `~/.claude` (la forma di prima)

Prima del plugin Arturo si installava come copia dentro `~/.claude`, col repository git di Arturo in quella cartella. Quella forma riceve ancora gli aggiornamenti firmati, con `/aggiorna` e alla chiusura della sessione, fino alla data scritta nella [roadmap](ROADMAP.md). Per passare al plugin c'è `arturo migra`, che fa prima una copia di sicurezza e si annulla con `arturo migra indietro`. Con più computer i passi sono diversi: li dice [`docs/migrazione.md`](docs/migrazione.md).

### Il comando `arturo` nel terminale

I comandi `arturo …` di questa pagina li lancia Claude, se glielo chiedi: "spegni la telemetria", "mostrami i todo". Nei comandi di Claude `arturo` si trova da solo. In un terminale tuo invece no, perché col plugin la cartella di Arturo cambia a ogni versione. Lì, al posto di `arturo`, scrivi:

```bash
python3 "$(cat ~/.claude/arturo/radice 2>/dev/null || echo ~/.claude)/bin/arturo"
```

seguito dal resto del comando, per esempio `telemetria spegni`. La stessa riga vale con Arturo dentro `~/.claude` e col plugin: col plugin l'avvio scrive in `~/.claude/arturo/radice` la cartella della versione installata. Se in `/setup` hai detto sì al comando breve (FASE 7c), la riga sta già in un alias, e nel terminale basta `arturo`.

---

## Il primo comando

Dopo l'installazione chiudi Claude Code con `/exit` e riaprilo con `claude`. Poi:

1. Scrivi **`/setup`**. Ti chiede cosa può uscire dal computer, i permessi da dare a Claude e la cartella dei lavori, e controlla i programmi. Poi lavorate subito su un tuo documento. Dopo, se vuoi, ti fa qualche altra domanda e scrive con te un file con le tue istruzioni: puoi farlo anche più avanti, con `/setup secondo tempo`.
2. Da quel momento apri ogni giornata di lavoro con **`/inizio`**, seguito dal nome del progetto. Claude ti dice dove eri rimasto.
3. Quando smetti, scrivi **`/fine`**. Claude salva un riepilogo e le cose da fare.

Se non sai cosa chiedere, scrivi `/guidami`. Se qualcosa non funziona, scrivi `/diagnosi`. Se vuoi dirlo a chi mantiene Arturo, scrivi `/segnala`. Gli altri comandi stanno in [I comandi](docs/riferimento.md#i-comandi-commands).

---

## Come si toglie

Chiudi Claude Code. Poi scrivi questa riga nel Terminale (macOS e Linux) o in Git Bash (Windows):

```bash
python3 "$(cat ~/.claude/arturo/radice)/bin/arturo" lascia
```

Ti mostra cosa farà e chiede conferma. Toglie da `settings.json` le voci che ha scritto Arturo: i permessi, le regole di blocco, la barra in basso, lo stile e la sandbox, se l'aveva accesa lui. Le voci che avevi prima tornano, quelle che hai cambiato o aggiunto tu restano. Poi toglie il plugin e l'indirizzo da cui Claude Code lo scaricava.

- Per vedere prima cosa farebbe, aggiungi `--prova` in fondo alla riga: non cambia niente.
- **Non togliere Arturo solo con `claude plugin uninstall`, e non spegnerlo dal menu `/plugin`.** `/setup` dà a Claude permessi larghi, perché le guardie di Arturo li controllano. Senza Arturo resterebbero i permessi senza le guardie. Se vuoi solo spegnerlo, prima chiedi a Claude di lanciare `arturo impostazioni togli`.
- La copia di `settings.json` di prima resta in `~/.claude/settings.json.prima-di-lasciare`.

**Cosa resta.** Restano i file che sono tuoi: i todo, la memoria e i riepiloghi in `~/.claude/data`, le tue aggiunte in `~/.claude/personale`, il tuo `~/.claude/CLAUDE.md` e le skill che hai creato in `~/.claude/skills`. Claude Code continua a funzionare, senza Arturo. Se non ti servono, cancella queste cartelle a mano, insieme a `~/.claude/arturo`. Se in `/setup` hai detto sì al comando breve, nel profilo della shell resta una riga `alias arturo=`: il comando ti dice dove, e la togli con un editor di testo.

**I dati sul server.** Per cancellare anche quelli, aggiungi `--dati-server` alla riga qui sopra: ritira una per una le segnalazioni mandate da questo computer, cancella gli eventi d'uso e ti toglie dagli aggiornamenti per email. Se vuoi tenere Arturo e cancellare solo gli eventi, c'è `arturo telemetria dimentica`: le segnalazioni non collegate al tuo id si ritirano col loro numero, `arturo segnala ritira N`. Dopo aver tolto Arturo, scrivi a federico@stellakamikaze.org.

Se hai ancora la forma di prima, con Arturo copiato dentro `~/.claude`, questi comandi non valgono: i passi stanno in [`docs/migrazione.md`](docs/migrazione.md).

---

## Cosa esce dal tuo computer

Con Arturo installato, dal tuo computer escono sei cose. Tutto il resto resta sul disco: memoria, todo, riepiloghi delle sessioni e file di lavoro.

| Cosa esce | A chi arriva | Come si ferma |
|---|---|---|
| La conversazione con Claude, compresi i file che Claude legge | Anthropic, come sempre con Claude Code | non si ferma: è il servizio che usi |
| Gli eventi d'uso di Arturo: nomi di comandi, skill e guardie, esiti e numeri. Mai i tuoi testi, i tuoi file o i percorsi del tuo computer. In un'installazione nuova partono solo dopo il tuo sì in `/setup` | chi mantiene Arturo | chiedi a Claude "spegni la telemetria di Arturo" (`arturo telemetria spegni`) |
| Le segnalazioni: un testo che Claude scrive quando qualcosa di Arturo si inceppa, senza nomi né contenuti del tuo lavoro. Claude ti dice subito cosa è partito e come ritirarlo | chi mantiene Arturo | chiedi a Claude "manda le segnalazioni solo dopo il mio sì" (`arturo segnalazioni manuali`) |
| Il controllo degli aggiornamenti: una richiesta a GitHub, senza dati tuoi | GitHub | `arturo aggiornamenti manuali` ferma l'installazione automatica; il controllo resta |
| Il tuo nome e la tua email, solo se li dai in `/setup`. Partono con le segnalazioni | chi mantiene Arturo | `arturo contatto` li mostra e li toglie |
| Il tuo nome e la tua email accanto all'id di questa installazione, solo se dici sì alla domanda "chi sei". Servono a scriverti se Arturo smette di aggiornarsi | chi mantiene Arturo | `arturo persona no` li toglie, anche dal server |
| La tua email, solo se dici sì agli aggiornamenti di Arturo per email. È un sì a parte da quello per le segnalazioni | chi mantiene Arturo | `arturo contatto aggiornamenti no` la toglie anche dal server |

Per vedere gli eventi che partono, chiedi a Claude "mostrami la telemetria di Arturo" (`arturo telemetria mostra`). L'elenco completo degli eventi, chi tiene i dati, per quanto tempo e come farli cancellare stanno in [`docs/privacy.md`](docs/privacy.md). Le condizioni che non dipendono da Arturo stanno in [Cosa non è neutro](#cosa-non-è-neutro).

---

## I sei strati

Ogni parte di Arturo ha un proprietario e una funzione. I todo, per esempio, sono tuoi e stanno nella tua cartella, ma servono alla memoria del lavoro. Il disegno, con chi possiede e chi aggiorna ogni parte, sta in [`docs/come-e-fatto.md`](docs/come-e-fatto.md); il contratto per chi sviluppa Arturo sta in [`docs/strati.md`](docs/strati.md). Per funzione Arturo è fatto a strati, e ogni strato poggia su quelli prima:

1. **Protezione**: le guardie chiedono un sì prima di un gesto che non si annulla, e fermano segreti e dati che escono. Viene per prima perché gli altri strati danno a Claude accesso a file, posta e pagine web, e senza le guardie quell'accesso non ha freni ([Le guardie](docs/riferimento.md#le-guardie-hooks), [Sicurezza](#sicurezza)).
2. **Metodo**: Claude riscrive la richiesta prima di partire, si ferma davanti a un passo costoso e dice "fatto" solo dopo aver controllato. Queste regole entrano all'avvio della sessione, insieme allo stile Conciso e alle skill ([Le skill](docs/riferimento.md#le-skill-skills)).
3. **Memoria**: `/inizio` e `/fine`, gli handoff, i todo e la memoria Melchior fanno ripartire ogni sessione dallo stato vero ([I comandi](docs/riferimento.md#i-comandi-commands), [La memoria](docs/riferimento.md#la-memoria)).
4. **Collegamenti**: posta, agenda, documenti e pagine web entrano nel lavoro con i connettori di Google, con `/monitor`, che smista quello che ti arriva, e con `scrape`, che legge una pagina ([Collegare Gmail, Calendar e Drive](#collegare-gmail-calendar-e-drive-opzionale)).
5. **Scoperta**: Arturo legge le versioni dei file che cambi e, quando un lavoro si ripete, ti propone di automatizzarlo mostrandoti le date e le modifiche; la skill nasce solo se dici sì ([La Scoperta](docs/riferimento.md#la-scoperta-arturo-scoperta)). Questa è la prima versione, e quello che verrà dopo è nella [roadmap](ROADMAP.md).
6. **Orsa**: la parte che è tua, cioè il `CLAUDE.md`, le aggiunte in `personale/`, le skill create con `/creaskill` e le regole sul tuo modo di scrivere (la sezione "Come scrivo" del `CLAUDE.md` e `personale/humanizer.md`). Nessun aggiornamento la tocca ([Personalizzazione](#personalizzazione)). L'Orsa è l'unica parte che sta su tutti e due i piani: è tua, ed è anche quello che Arturo fa crescere.

Due parti servono a tutti gli strati. L'**ingresso** è l'installazione, `/setup` e gli aggiornamenti. La **misura** sono i banchi di prova, `/diagnosi`, la telemetria e `/segnala`: dicono a chi mantiene Arturo dove si inceppa.

---

## Il ciclo dell'Orsa

Il nome Arturo viene da Arktouros, "il guardiano dell'orsa", la stella che i naviganti usavano per tenere la rotta. L'Orsa è la parte della configurazione che è tua, e cresce in un ciclo:

1. Lavori, e il lavoro lascia versioni dei file, handoff e memoria.
2. Arturo legge queste tracce e ne ricava una proposta: una regola, una skill, un'automazione, con le prove.
3. Se dici sì, la proposta entra nella tua Orsa, e ogni automazione si annulla; se dici no, la stessa proposta non torna.
4. Dalla sessione dopo, Claude lavora con la regola, la skill o l'automazione che hai accettato.

Oggi il ciclo gira in tre modi: quando correggi un testo che mandi fuori, Claude segna la correzione e la rilegge prima del testo dopo, e quando tre dicono la stessa cosa ti propone una regola per `personale/humanizer.md`; una correzione che vale sempre entra nel `CLAUDE.md` con `/fine`, che ti propone la regola quando la stessa correzione torna in più sessioni; e un lavoro che ripeti diventa una skill tua con `/creaskill`, oppure una proposta di `/guidami`. La Scoperta aggiunge un quarto modo: a ogni `/fine` può arrivare al massimo una proposta ricavata dalle versioni dei file.

Per vedere a che punto è la tua Orsa, chiedi a Claude "cosa c'è nella mia Orsa?" (`arturo orsa`). Ti mostra in una pagina le tue regole, la tua voce, le tue skill, quello che Arturo ricorda, le automazioni che hai accettato e i todo, e per ogni parte ti dice come si cambia. La pagina legge soltanto, e di `CLAUDE.md` mostra i titoli, non il testo.

---

## Perché usare il terminale anche se non scrivi codice

Faccio l'autore, non il programmatore, e Claude Code è diventato lo strumento con cui lavoro ogni giorno. In chat l'intelligenza artificiale risponde a quello che le incolli: il materiale lo raccogli tu, e alla fine copi la risposta in un file. In Claude Code lavora dentro le tue cartelle, quindi va a prendere da sola appunti, trascrizioni e fogli di calcolo, li mette accanto al resto del materiale e scrive il risultato in un file. Nel mio lavoro la raccolta del materiale è la parte che porta via più tempo, e in chat resta tutta a te.

L'altra differenza sta nella durata: in chat il lavoro vive dentro la conversazione, e quando ne apri una nuova lo rimetti insieme tu; in Claude Code, quando chiudi la sessione con `/fine`, Arturo scrive un riepilogo e le cose da fare, e la mattina dopo `/inizio` riparte da lì. Così un lavoro che dura settimane, come riconciliare le fatture dello studio con i movimenti della banca o costruire un sito, non si perde fra una conversazione e l'altra.

Anthropic ha visto lo stesso uso crescere nelle sessioni di Claude Code fra ottobre 2025 e aprile 2026: la scrittura e l'analisi dei dati sono passate da circa il 10 al 20% delle sessioni, e chi non lavora nel software arriva a un risultato verificato nel 26% delle sessioni, contro il 30% di chi ci lavora. Secondo la ricerca conta più conoscere il proprio mestiere che saper programmare, e quello che succede su Claude Code può essere un'anteprima di dove va il lavoro della conoscenza ([Agentic coding and persistent returns to expertise](https://www.anthropic.com/research/claude-code-expertise), giugno 2026). Dentro Anthropic il gruppo di growth marketing usa Claude Code su file con centinaia di annunci, e con un plugin di Figma costruito così le varianti di un gruppo di annunci, che chiedevano ore di copia e incolla, escono in mezzo secondo ([How Anthropic teams use Claude Code](https://claude.com/blog/how-anthropic-teams-use-claude-code), luglio 2025). Ethan Mollick, che alla Wharton studia l'IA nel lavoro, indica la stessa ragione che ho trovato io: Claude Code è potente perché lavora sul tuo computer e sui tuoi file, e serve a chi fa lavoro della conoscenza di ogni tipo, anche se oggi è costruito per i programmatori ([Claude Code and What Comes Next](https://www.oneusefulthing.org/p/claude-code-and-what-comes-next), gennaio 2026). Simon Willison, programmatore indipendente che da anni scrive di questi strumenti, ha scritto che Claude Code ha un nome sbagliato, perché serve ad automatizzare il computer in generale e non solo a scrivere codice ([Claude Skills are awesome, maybe a bigger deal than MCP](https://simonwillison.net/2025/Oct/16/claude-skills/), ottobre 2025). Per questo ho costruito Arturo, che prepara Claude Code per chi non programma.

Le prove indipendenti però mostrano anche dove l'IA sbaglia. In un esperimento del 2023 di Harvard e Boston Consulting Group su 758 consulenti, chi usava GPT-4 su compiti alla portata dell'IA ne finiva il 12,2% in più, il 25,1% più in fretta e con una qualità più alta del 40%; su un compito costruito per sfuggirle, invece, chi usava l'IA dava la risposta giusta fra il 60 e il 70% delle volte, contro l'84% di chi lavorava senza ([Centaurs and Cyborgs on the Jagged Frontier](https://www.oneusefulthing.org/p/centaurs-and-cyborgs-on-the-jagged), settembre 2023). Uno studio di Microsoft Research su 319 persone che fanno lavoro della conoscenza ha trovato che chi si fida di più dell'IA dichiara di esercitare meno il pensiero critico ([The Impact of Generative AI on Critical Thinking](https://www.microsoft.com/en-us/research/publication/the-impact-of-generative-ai-on-critical-thinking-self-reported-reductions-in-cognitive-effort-and-confidence-effects-from-a-survey-of-knowledge-workers/), CHI 2025). E Willison avverte che un agente che legge i tuoi dati, incontra testi scritti da altri e può comunicare all'esterno può essere usato per rubarli, perché quei testi possono contenere istruzioni che l'agente esegue come se venissero da te ([The lethal trifecta for AI agents](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/), giugno 2025).

A questi rischi Arturo risponde in due modi diversi. Contro il furto dei dati ha regole che chiedono un sì prima di ogni gesto che non si annulla, come cancellare una cartella o mandare un messaggio; la stessa conferma per le pagine web che portano fuori un dato è ancora in lavorazione. Contro una risposta sbagliata accettata per fiducia non basta una regola: il risultato lo controlla chi lavora, ed è per questo che conta conoscere il proprio mestiere, come dice anche la ricerca di Anthropic.

Questi sono i lavori che delego più spesso, misurati sulle mie sessioni degli ultimi mesi:

- **Fatture e movimenti** — prima cercavo a mano, uno alla volta, la fattura di ognuno dei trecento movimenti senza giustificativo, fra email, portali dei fornitori e gestionale contabile; ora Claude legge il foglio in cui il commercialista segna i movimenti scoperti, cerca nei tre posti, carica i PDF su Drive, e io guardo solo quelli che restano aperti;
- **Le email** — la bozza arriva nel thread giusto, scritta con la voce che Claude ricava dalle email che ho già mandato, e la mando io; quando la correggo, la correzione entra nelle regole che usa la volta dopo;
- **Riunioni e cose da fare** — dalla trascrizione di una call Claude ricava le decisioni, le cifre e le cose da fare, ognuna con un responsabile e una data, e le scrive nel gestionale dei task;
- **Presentazioni e pagine web** — scrivo io il contenuto; Claude monta il Keynote con le slide del catalogo dello studio, oppure costruisce la pagina web che ho descritto, e io rifinisco il risultato.

Il terminale spaventa perché sembra un posto dove un errore costa caro, ed è così: lì un comando cancella una cartella senza passare dal cestino. Per questo Arturo mette intorno a Claude Code regole che chiedono un sì prima di ogni azione che non si annulla, come cancellare una cartella o mandare un'email, e comandi come `/inizio` che ti dicono da dove partire: così passi dalla chat a Claude Code senza dover imparare il terminale.

---

## Cosa non è neutro

Arturo è gratuito e open source. Lo strumento su cui gira non lo è. Prima di cominciare devi sapere cinque cose:

- **Claude Code è un servizio a pagamento di Anthropic, un'azienda privata.** Anthropic decide prezzi, limiti e funzioni, e li può cambiare. Arturo non cambia questa condizione.
- **Quello che scrivi passa dai server di Anthropic.** Le guardie di Arturo fermano segreti e credenziali, ma la conversazione esce comunque dal tuo computer. Anche quello che `/setup` legge nelle tue cartelle passa da Anthropic, come ogni conversazione. Quello che legge resta nella cronologia della conversazione, che Claude Code tiene sul tuo computer e cancella da sola dopo 90 giorni: Arturo non ne fa altre copie, e scrive solo il `CLAUDE.md` che approvi.
- **Un aggiornamento di Arturo è codice scritto da altri, e gira sul tuo computer.** Arturo si aggiorna da solo alla chiusura della sessione, e installa solo i rilasci firmati con la chiave di chi lo mantiene: la firma si controlla con la chiave che hai già, quindi un repository manomesso non basta per farti girare codice. Se preferisci leggere ogni aggiornamento prima, spegni l'aggiornamento automatico con `arturo aggiornamenti manuali` e usa `/aggiorna`: ti mostra cosa arriva e installa dopo il tuo sì.
- **Anche Claude Code manda ad Anthropic la sua telemetria d'uso, e Arturo la lascia accesa.** Secondo Anthropic gli eventi non contengono codice, percorsi dei file o comandi. Spegnerla costa: con `DISABLE_TELEMETRY` Claude Code non scarica più le impostazioni delle sue funzioni, e perdi tra l'altro il segno sui testi incollati, che aiuta Claude a non scambiare per tue le istruzioni scritte da altri. Se la vuoi spenta lo stesso, aggiungi `export DISABLE_TELEMETRY=1` al profilo della shell (`~/.zshrc` sul Mac, `~/.bashrc` in Git Bash su Windows).
- **Arturo manda a chi lo mantiene eventi d'uso.** In un'installazione nuova non parte niente finché non rispondi alla domanda che `/setup` ti fa all'inizio: se dici no, la telemetria si spegne. Dopo il sì escono nomi di comandi, skill e guardie, esiti e numeri, mai i tuoi testi o i tuoi file: l'[Impegno 3](#impegni) dice le regole, [`docs/privacy.md`](docs/privacy.md) ha l'elenco intero. Si spegne quando vuoi, con un comando.

Il primo capitolo del curriculum, [Chi possiede lo strumento](docs/principi/00-chi-possiede-lo-strumento.md), spiega perché conviene usare Claude Code lo stesso e come tenere bassa la dipendenza.

---

## Impegni

Arturo cambia ogni giorno. Chi lo usa ha diritto di sapere cosa aspettarsi:

1. **Il repository resta pubblico e con licenza MIT.** Non diventa privato e non viene cancellato.
2. **Gli aggiornamenti si installano da soli solo se sono firmati, e li puoi tenere a mano.** Dal 16 ottobre 2026 Arturo si aggiorna da solo alla chiusura della sessione, come Claude Code: prima l'impegno era "solo `/aggiorna`, dopo il tuo sì". Si installano solo i rilasci con un tag firmato dalla chiave di chi mantiene Arturo, verificato con la chiave che hai già installata (`firme/rilasci.allowed_signers`). Niente si installa da solo se la storia pubblicata è stata riscritta o se hai modifiche non salvate: resta l'avviso, e `/aggiorna` fa il resto con te. Con un'altra sessione aperta la chiusura rinvia una volta: il rilascio rinviato si installa alla chiusura dopo, anche con altre sessioni aperte, che leggono gli hook nuovi da subito, oppure all'apertura di Claude Code se è l'unica sessione. Se un tuo commit cambia un file di Arturo che cambia anche il rilascio, vince il file del rilascio: la tua versione resta in `personale/conflitti/`, e l'avvio te lo dice una volta. Restano da risolvere con te solo `settings.json` e i `CLAUDE.md`. Anche `/aggiorna` applica solo l'ultimo tag firmato, mai `main`: se la firma manca o non torna, l'avviso dice "possibile compromissione: non aggiornare, segnala a chi mantiene Arturo", e niente si installa. Con `arturo aggiornamenti manuali` (o `ARTURO_AGGIORNAMENTI=manuali`) torni al sì per ogni aggiornamento. Se hai collegato un tuo repository privato, `/inizio` sincronizza quello: sono le tue macchine, non codice di altri.
3. **Arturo manda eventi d'uso e segnalazioni, mai i contenuti del tuo lavoro, e li fermi quando vuoi.** Chi mantiene Arturo li legge ogni mattina e in un riepilogo il lunedì, per capire dove le persone si bloccano, quante lo usano e cosa correggere. Quando una correzione nasce da questi dati, la sua voce in [`NOVITA.md`](NOVITA.md) lo scrive.
   - **Quando partono gli eventi.** `/setup` te lo chiede all'inizio, e fino alla tua risposta restano sul tuo computer. Poi partono in un lotto, al massimo ogni sei ore. Le installazioni che avevano già fatto `/setup` prima del 19 novembre 2026 li mandavano già, e continuano solo se avevi detto sì. Un tipo di dato nuovo parte solo dopo un altro sì.
   - **Cosa contengono.** I nomi dei comandi, delle skill e delle guardie di Arturo, gli esiti, le versioni, i file di Arturo che hai cambiato, il tipo di computer e qualche conteggio in fasce larghe, con il giorno e mai l'ora. Mai quello che scrivi a Claude, le sue risposte, i tuoi file, i percorsi del tuo computer o i nomi di persone. L'elenco completo sta in [`docs/privacy.md`](docs/privacy.md#gli-eventi-duso-uno-per-uno).
   - **Non sono anonimi.** Ogni installazione ha un numero casuale (id) che resta lo stesso, e chi mantiene Arturo può sapere quale persona c'è dietro, se la conosce. Il server non salva l'indirizzo IP e tiene gli eventi 12 mesi.
   - **Le segnalazioni portano un testo.** Claude le scrive e le manda da solo quando qualcosa di Arturo si inceppa, senza nomi né contenuti del tuo lavoro, e ti dice subito cosa è partito e come ritirarlo. Con `arturo segnalazioni manuali`, o a telemetria spenta, partono solo dopo il tuo sì. Il tuo nome e la tua email le accompagnano solo se li hai dati tu.
   - **Come li controlli.** `arturo telemetria mostra` fa vedere cosa parte, `arturo telemetria spegni` ferma gli eventi, `arturo telemetria dimentica` cancella dal server quelli già arrivati e le segnalazioni collegate al tuo id.
   - **L'email per gli aggiornamenti.** Con un sì a parte puoi lasciare un'email per ricevere gli aggiornamenti di Arturo: sta in un elenco separato dagli eventi d'uso, senza il tuo id, e ci resta finché ti togli con `arturo contatto aggiornamenti no`.
4. **Arturo resta in italiano.**
5. **Se lo sviluppo si ferma, lo scrivo.** Lo dichiarano l'ultima entry di [`NOVITA.md`](NOVITA.md) e la cima di questa pagina. La copia che hai continua a funzionare, e puoi farne un fork.

---

## Indice

- [In breve](#in-breve)
- [Come si presenta](#come-si-presenta)
- [Tre promesse](#tre-promesse)
- [Per chi è](#per-chi-è)
- [Installazione](#installazione)
- [Il primo comando](#il-primo-comando)
- [Come si toglie](#come-si-toglie)
- [Cosa esce dal tuo computer](#cosa-esce-dal-tuo-computer)
- [I sei strati](#i-sei-strati)
- [Il ciclo dell'Orsa](#il-ciclo-dellorsa)
- [Perché usare il terminale anche se non scrivi codice](#perché-usare-il-terminale-anche-se-non-scrivi-codice)
- [Cosa non è neutro](#cosa-non-è-neutro)
- [Impegni](#impegni)
- [Riferimento tecnico](#riferimento-tecnico)
  - [Filosofia](#filosofia)
  - [Aggiornare Arturo](#aggiornare-arturo)
  - [Prima accensione — checklist](#prima-accensione--checklist)
  - [Come funziona: il dispatcher](#come-funziona-il-dispatcher)
  - [Cosa c'è dentro](#cosa-cè-dentro)
  - [Cosa NON c'è (di proposito)](#cosa-non-cè-di-proposito)
  - [Imparare con Arturo](#imparare-con-arturo)
  - [Personalizzazione](#personalizzazione)
  - [Sicurezza](#sicurezza)
  - [Multi-macchina](#multi-macchina)
  - [Collegare Gmail, Calendar e Drive (opzionale)](#collegare-gmail-calendar-e-drive-opzionale)
  - [Troubleshooting](#troubleshooting)
  - [Autore e manutenzione](#autore-e-manutenzione)
  - [Licenza](#licenza)

---

## Riferimento tecnico

Da qui in giù la pagina spiega come funziona Arturo dentro: aggiornamenti, guardie, comandi, personalizzazione. Per cominciare non serve leggerla.

---

## Filosofia

Tre idee tengono insieme tutto:

1. **La sicurezza sta nei rail, non nell'attrito.** `defaultMode: auto`: il classificatore di Claude Code giudica ogni comando, senza un popup per ogni passo. Sopra di lui i deny espliciti e i hook guard formano una seconda rete, deterministica, che intercetta le operazioni davvero pericolose: una cancellazione ricorsiva fuori dalle cartelle rigenerabili, un invio, un segreto in un commit. Meglio pochi blocchi affidabili che cento popup ignorati per abitudine.
2. **Mai exit-0 muto.** Un check che non gira non è un check passato. Il validation gate distingue "verde" da "assente" — l'assenza di test non è un successo.
3. **Ogni regola è un passivo.** L'harness compensa solo ciò che il modello non può garantirsi da solo: guardie deterministiche, integrazioni, preferenze genuine. Tutto il resto va potato, non accresciuto (la skill `system-audit` include un "Bitter Lesson pass" proprio per questo).

---

## Aggiornare Arturo

Arturo continua a evolvere, e si aggiorna da solo come Claude Code. Quando esce una versione nuova
la barra in basso te lo dice, e alla chiusura della sessione si installa, con la stessa procedura
di `/aggiorna` qui sotto. Se alla chiusura c'è un'altra sessione aperta, si installa alla chiusura dopo,
anche con altre sessioni aperte, oppure alla prossima apertura di Claude Code se è l'unica sessione. Si installano da soli solo i rilasci con un tag firmato dalla chiave di chi
mantiene Arturo, verificato con la chiave che hai già (`firme/rilasci.allowed_signers`). Se un
aggiornamento non può installarsi da solo (modifiche non salvate, un conflitto su `settings.json` o
su un `CLAUDE.md`), l'avviso resta col motivo, e `/aggiorna` lo applica con te. Un `settings.json` riscritto da
Claude Code, se è l'unico file non salvato, non ferma più niente: la chiusura lo salva con un commit suo, senza
segreti dentro, e l'aggiornamento lo unisce. Se un rilascio aspetta da più di 24 ore perché lavori solo con
`/clear`, avvio e barra ti dicono di chiudere e riaprire Claude Code. Se invece l'ultimo rilascio non
ha una firma valida, non si installa in nessun modo, e l'avviso lo dice. Se è il computer a non saper
controllare la firma (git prima della 2.34, OpenSSH prima della 8.2), l'avviso lo dice senza allarme:
non è una compromissione, e il rilascio arriva quando aggiorni git e OpenSSH.

```
ARTURO: possibile compromissione: non aggiornare, segnala a chi mantiene Arturo. Il rilascio v0.2.1 non ha la firma di Arturo: ...
```

Con `arturo aggiornamenti manuali` lo tieni a mano: resta solo l'avviso.
**`/aggiorna`** fa il resto: ti dice quale versione hai e quale arriva, ti racconta cosa cambia
nelle guardie, controlla che non travolga le tue modifiche e applica dopo il tuo sì. Se
l'applicazione non riesce, la annulla da sola: la tua copia non resta mai a metà. L'aggiornamento
gira prima in una **copia di prova** a parte, fuori da `~/.claude`. Claude Code legge `settings.json`
e gli hook mentre lavora: un aggiornamento fatto lì dentro, anche se annullato subito, potrebbe
lasciare per un attimo un file rotto. Solo se la copia di prova è integra il risultato arriva in
`~/.claude`. A mano, con lo stesso script del rilascio firmato in arrivo (mai `main`):

```bash
git -C ~/.claude status --short --untracked-files=no -- . ':!data/handoffs' ':!data/todo' ':!data/memory'   # deve restare vuoto: vedi sotto
git -C ~/.claude fetch --tags origin main   # upstream invece di origin, se hai un tuo repository
TAG=$(python3 ~/.claude/bin/aggiornamenti.py firmato) &&
  git -C ~/.claude show "$TAG:bin/aggiorna-applica.sh" > /tmp/aggiorna-applica.sh &&
  bash /tmp/aggiorna-applica.sh ~/.claude rebase "$TAG"   # con un tuo repository: merge al posto di rebase
```

Se la riga di `firmato` dice `POSSIBILE COMPROMISSIONE`, gli altri due comandi non partono: non
aggiornare, e segnalalo a chi mantiene Arturo (`SECURITY.md`). Se dice `FIRMA NON VERIFICABILE`, non
è un problema di sicurezza: questo computer non sa controllare la firma (servono git 2.34 e OpenSSH
8.2). Aggiorna git e OpenSSH, poi rilancia.

La prima parola dell'ultima riga dice com'è andata: `APPLICATO`, `GIÀ AGGIORNATO`,
`APPLICAZIONE NON PARTITA` o `APPLICAZIONE ANNULLATA` (in questi due casi `~/.claude` è com'era).

In entrambi i casi, poi **chiudi e riapri Claude Code**: comandi, hook e skill si caricano all'avvio della sessione,
quindi quelli appena arrivati non compaiono finché non riapri. Se la prima riga elenca dei file,
sono modifiche tue non ancora salvate con un commit (tipico: `/setup` scrive in `settings.json`).
Lo script allora risponde `APPLICAZIONE NON PARTITA` e non tocca niente: salvale con `/fine`, poi
lancia `/aggiorna`. Gli archivi tuoi (`data/handoffs`, `data/todo`, `data/memory`) non contano: una
loro modifica non salvata non ferma l'aggiornamento (segnalazione n. 14, 26/10/2026). Se un commit tuo tocca gli stessi punti dell'aggiornamento, vince il file del rilascio: la tua
versione va in `personale/conflitti/<data>/`, con le differenze, e lo script elenca quei file. Fanno
eccezione `settings.json` e i `CLAUDE.md`, che sono tuoi: lì lo script risponde `APPLICAZIONE ANNULLATA`
con un `CONFLITTO`, `~/.claude` resta com'era e la copia di prova aspetta. Lancia `/aggiorna` e
risolvi con Claude un file per volta, nella copia di prova.

Dopo il primo aggiornamento non serve più ricordarselo: i rilasci firmati si installano da soli
alla chiusura della sessione, **`/aggiorna`** applica quelli che restano in attesa e **`/novita`**
te li racconta.

Se un aggiornamento non ti convince, **`/aggiorna indietro`** riporta alla versione di prima: ti
mostra cosa torna indietro, lo fa solo dopo il tuo sì e conserva le modifiche ai tuoi file.

**Col plugin.** Se hai installato Arturo come plugin, l'aggiornamento alla chiusura e `/aggiorna`
controllano la firma del rilascio e poi lo fanno installare a Claude Code. I comandi a mano qui sopra
valgono solo per Arturo dentro `~/.claude`. Col plugin non c'è un ritorno alla versione di prima:
Claude Code installa solo il rilascio indicato dal catalogo firmato, e `/aggiorna indietro` te lo dice.
Se una versione nuova ti dà un problema, `/segnala`. Le tue aggiunte stanno già fuori da Arturo, in
`~/.claude/personale/`: nessun aggiornamento le tocca. Alla prima sessione col plugin scrivi `/setup`:
un plugin non porta permessi, regole di blocco e barra in basso, e `/setup` li aggiunge al tuo
`settings.json`. Finché non lo fai, l'avvio te lo ricorda una volta al giorno.

Quali file arrivano con gli aggiornamenti e quali restano tuoi:

| Di Arturo (arriva con gli aggiornamenti) | Tuo (nessun aggiornamento lo tocca) |
|---|---|
| `bin/`, `hooks/`, `commands/`, `agents/`, `skills/` (le skill di Arturo; una tua fatta con `/creaskill`, con un nome nuovo, resta tua), `shared/`, `output-styles/` (gli stili di Arturo; uno tuo con un nome nuovo resta tuo), `workflows/` (i workflow salvati di Arturo; uno tuo con un nome nuovo resta tuo), `kit/`, `docs/`, `tools/`, `tests/`, `firme/`, `NOVITA.md`, `README.md` | `CLAUDE.md`, `data/scrapling/.venv/` (il venv di `scrape`), `arturo/git-identita` (l'identità di Git scelta da `/setup`), `personale/` (le tue aggiunte ai comandi e agli hook di sessione di Arturo), `arturo/hosts-interni.local`, `arturo/api-fidate.local`, `arturo/bash-dispatcher.local` e `arturo/protect_claude_md.local` (le tue guardie e le tue scelte su CLAUDE.md, settings e hook), `arturo/handoff-gate.local` (come sono fatti i tuoi handoff, se tieni i task fuori da Arturo), `arturo/index-contenitori.local` (le cartelle di progetto che raccolgono filoni scollegati), `arturo/inventario.local` (i tuoi script che creano documenti online, perché /fine li ritrovi), `arturo/fonte-task.local` (il programma che porta i todo nel tuo strumento: `docs/fonte-task.md`), `data/` (compresi i tuoi todo in `data/todo/` e la scelta fra aggiornamenti automatici e manuali in `data/aggiornamenti.json`), `projects/` e le altre cartelle di lavoro |

Le tue preferenze, i file `.local`, stanno in `~/.claude/arturo/`. Un file `.local` scritto prima in `hooks/` o in `bin/` vale ancora finché lo stesso file non c'è in `~/.claude/arturo/`: spostalo quando vuoi.

`settings.json` è di Arturo, ma le tue modifiche restano come commit locali. `/aggiorna` ti mostra i file cambiati sia da te sia dall'aggiornamento prima di applicare. Se tu, o un'app, e l'aggiornamento cambiate `settings.json` in punti diversi, l'aggiornamento unisce le due versioni come impostazioni e va avanti da solo. Resta un conflitto solo quando avete cambiato la stessa impostazione in modo diverso. Se nella copia di prova `settings.json` non è JSON valido o resta un conflitto, l'aggiornamento non arriva in `~/.claude`: un `settings.json` rotto spegnerebbe tutte le guardie. L'avvio della sessione te lo segnala con una riga `CONFIG ROTTA`.

**Arturo convive con la tua config.** Le tue regole, i tuoi comandi e i tuoi permessi restano tuoi. Se vuoi cambiare un comando di Arturo, scrivi le tue aggiunte in `~/.claude/personale/<comando>.md`: quando lanci il comando Claude le legge, e nessun aggiornamento le tocca. Se hai già modificato un comando di Arturo e un aggiornamento lo cambia, `/aggiorna` sposta da solo le tue modifiche lì: non devi fare niente (con un tuo repository della config, solo se è privato). Lo stesso vale per le righe aggiunte a `hooks/session-start.sh` e `hooks/session-end.sh`: finiscono in `personale/session-start.sh` (o `session-end.sh`), commentate finché non le rileggi con Claude, e l'hook di Arturo le esegue alla fine. I colori di /dafare e della scheda del terminale e i pezzi della barra in basso stanno in `~/.claude/personale/aspetto.json` (`arturo aspetto esempio`, spiegato in `docs/strati.md`). L'avvio ti avvisa con una riga `DERIVA` quando la distanza dalla config di Arturo rischia di rompere qualcosa: un comando di Arturo modificato che andrà in conflitto, un hook di Arturo tolto o spento, una guardia di sicurezza modificata (Claude ti mostra cosa cambia e, se vuoi, la rimette com'è con `arturo personale ripristina`).

> Se `/aggiorna` o `/novita` rispondono "comando sconosciuto", la tua copia è precedente a quei
> comandi: fai l'aggiornamento a mano con i comandi qui sopra e riapri Claude Code. Da lì in poi bastano gli slash.

---

## Prima accensione — checklist

> **La via rapida: `/setup`.** Apri Claude Code e lancia **`/setup`**: ti guida passo-passo in tutta la configurazione qui sotto (prerequisiti, permessi, `PROJECTS_BASE`, lingua, `CLAUDE.md` dal ritratto del tuo lavoro, sync, verifica finale), una cosa alla volta e in linguaggio semplice. È il modo consigliato, soprattutto se non hai mai usato un terminale. La checklist qui sotto è la versione manuale, per chi preferisce farla a mano.

1. **`settings.json` → `env.PROJECTS_BASE`** — la cartella dove vivono i tuoi progetti (default `~/Documents/ClaudeCode`). Vale per `/inizio`.
2. **Host interni** — le guardie conoscono solo regole pubbliche: `localhost` e le reti locali (`10.x`, `172.16.x`-`172.31.x`, `192.168.x`, gli indirizzi Tailscale `100.64.x`, link-local e IPv6 locali). Un nome `.ts.net` non conta come interno, perché con Tailscale Funnel può essere pubblico. I tuoi host personali, compresi quelli della tua tailnet, vanno in `arturo/hosts-interni.local` (una voce per riga: hostname, rete, oppure dominio col punto davanti, come `.tuatailnet.ts.net`, che vale anche per i sottodomini), non nei file `.py`. I nomi `.local` e `.internal` contano già come interni. Le API esterne che usi con la tua chiave (fatturazione, CRM) vanno in `arturo/api-fidate.local`, un nome host esatto per riga: un POST verso di loro non chiede conferma.
3. **Scrivi il tuo `~/.claude/CLAUDE.md`** — le istruzioni personali (chi sei, come lavori, regole tue). Non è incluso: è personale per definizione. `/setup` te ne propone una bozza dal ritratto che fa delle tue conversazioni e delle tue cartelle, se gli dici sì, e la salva solo dopo il tuo ok.
4. **`language` in `settings.json`** — è `italian`; cambialo se serve.
5. Apri Claude Code e lancia **`/system-audit`**: verifica che hook, skill e agent siano collegati bene sulla tua macchina. L'obiettivo è "tutto verde".

---

## Come funziona: il dispatcher

Ogni comando `Bash` passa da un unico router, `hooks/dispatcher.py`, che lo instrada **solo** verso i guard rilevanti. Dal 23/11/2026 il router gira dentro `hooks/hub.py`, l'unico processo che `settings.json` lancia per evento: hub e router lanciano gli hook e i guard Python nel loro processo, senza un `python3` nuovo per ognuno. Un comando innocuo (la stragrande maggioranza) non fa partire nessun guard. Se hub non risponde entro 25 secondi, il comando chiede conferma. Lo stesso vale per ogni guardia di `hub.py pre` che non finisce in tempo: senza la sua decisione, lo strumento chiede conferma.

```
         comando Bash
              │
              ▼
   ┌──────────────────────┐
   │ hub.py → dispatcher.py│  prosa heredoc inerte ridotta; ambiguità → originale
   └──────────┬───────────┘
              │
              ▼
   ┌──────────────────────────────────────────────────────┐
   │ git commit / gh pr create → commit-secret-gate.py     │ ask
   │ git clean -f → block-dangerous.py                     │ ask
   │ branch -D, stash drop/clear → block-dangerous         │ ask
   │ push con destinazione riscritta → block-dangerous     │ ask
   │ git puro non esecutivo → esce                         │
   │ invio email/messaggi → comms-guard.py                 │ ask
   │ rm, CLAUDE.md, config, segreti, avvio auto, sed       │
   │   che esegue in shell → block-dangerous.py            │
   │   (radice, home, disco: blocco)                       │ blocco o ask
   │ upload di un file locale, nc, /dev/tcp → exfil-guard  │ ask
   │ altro codice che usa la rete → classificatore         │
   │ SQL, volumi, rsync → data-guard.py                    │ ask
   │ gh → gh-destructive-guard.py                          │ blocco o ask
   │ memoria e handoff (nessuna guardia ha deciso) → allow │ allow
   └──────────┬───────────────────────────────────────────┘
              │
              ▼
   rc 2 → blocco · JSON valido → decisione · crash/spurio → ask · vuoto → prosegue
```

Gli hook su `Edit`/`Write` proteggono config e forma. Gli scanner PostToolUse rilevano segreti e prompt injection. Un input non interpretabile produce una conferma, non un allow implicito.

---

## Cosa c'è dentro

In tutto, Arturo porta:

- **48 guardie e automazioni** — le guardie chiedono la conferma prima di un gesto che non si annulla; le automazioni aprono e chiudono le sessioni e tengono la memoria del lavoro;
- **12 slash command** — i comandi che si scrivono con la barra davanti, come `/inizio`, `/fine` o `/diagnosi`;
- **9 subagent** — assistenti che Claude manda a fare un compito a parte, come `bug-finder`, che cerca gli errori nel codice;
- **11 skill** — istruzioni che Claude carica quando gli serve un certo lavoro, come `todo` per le cose da fare o `humanizer` per un testo che suona da IA.

Ci sono anche una **CLI per i todo** (`arturo todo`) e per il contesto di un progetto (`arturo contesto`), e un **curriculum di principi** (`docs/principi/`) scritto per chi usa già l'IA in chat ma non ha mai aperto un terminale. Il **server** che raccoglie telemetria e segnalazioni è open source (`server/`): mi dice dove Arturo si inceppa sui computer di chi lo usa. Riceve nomi di comandi e numeri, mai i tuoi testi o i tuoi file, e la telemetria si spegne con un comando ([Impegni](#impegni)). A te non serve un server né un account: il server della telemetria lo tiene chi mantiene Arturo. Ti serve `git`, e la guida ti fa installare anche Python e node, se mancano.

I todo si vedono anche in una pagina del browser: chiedilo a Claude, oppure lancia `arturo web` da un terminale, scritto come dice [Il comando arturo nel terminale](#il-comando-arturo-nel-terminale). La pagina è facoltativa e locale: risponde solo sul tuo computer (127.0.0.1), non si collega a internet e si spegne da sola se per 30 minuti nessuno la tiene aperta.

Il catalogo completo, pezzo per pezzo, sta in [`docs/riferimento.md`](docs/riferimento.md): [le guardie](docs/riferimento.md#le-guardie-hooks), [i comandi](docs/riferimento.md#i-comandi-commands), [i subagent](docs/riferimento.md#i-subagent-agents), [le skill](docs/riferimento.md#le-skill-skills) e [la memoria](docs/riferimento.md#la-memoria).

---

## Cosa NON c'è (di proposito)

Arturo è stato estratto da una config che include anche una memoria su server, un task manager centralizzato e integrazioni con server privati. Quei pezzi **non ci sono** e le loro funzioni sono coperte in modo autosufficiente:

| Al posto di... | Arturo usa |
|---|---|
| Task manager su server | l'archivio locale dei todo (`arturo todo`, in `data/todo/`) + `TaskList`/`TaskCreate` nativi per i passi della sessione |
| Memoria su database/server | il tuo `CLAUDE.md`, gli handoff in `data/handoffs/` e la memoria: le note di Claude Code su questo computer (`arturo memoria`) |
| Sync su server privato | il repo git stesso: `data/handoffs/` e `data/todo/` viaggiano con la config, solo se il suo remote è privato |

A te non serve un server, un dominio o un account. L'unico server è quello della telemetria, lo tiene chi mantiene Arturo e il suo codice è in `server/`.

---

## Imparare con Arturo

Arturo non è solo una configurazione: è pensato anche come **percorso pedagogico** per chi
usa già l'IA in chat, ne intuisce l'impatto, vorrebbe usare Claude Code ma non ha mai aperto un
terminale. Il percorso:

1. **`/setup`** — l'installazione guidata, una cosa per volta, in linguaggio semplice.
2. **`docs/principi/`** — il curriculum: i principi dell'usare bene un'AI, spiegati in
   parole semplici. Si parte da [Chi possiede lo strumento](docs/principi/00-chi-possiede-lo-strumento.md)
   (il potere prima dei comandi), poi [Chiedere bene](docs/principi/01-chiedere-bene.md):
   il modello risponde alla domanda che gli hai fatto, non a quella che avevi in testa.
3. **Lo sparring** — una sessione guidata che prende un principio e lo prova sul TUO
   lavoro reale, con esperimenti piccoli e reversibili. Te lo propongono `/setup` e
   `/novita`, oppure lo chiedi tu. Anche "questo per ora non ti serve" è un risultato.
4. **`/novita`** — quando l'harness si aggiorna (da solo alla chiusura, o con `/aggiorna`),
   all'avvio della sessione Arturo ti avvisa; `/novita` racconta cosa è cambiato, il principio dietro, e ti
   propone lo sparring. Così l'harness — e chi lo usa — restano aggiornati insieme.

Le novità vivono in [`NOVITA.md`](NOVITA.md), la entry più recente in cima.

---

## Personalizzazione

- **Più/meno attrito.** In modalità `auto` decide il classificatore di Claude Code; la protezione deterministica sono deny + guard. Vuoi che Claude chieda conferma più spesso? Metti `defaultMode: "default"` in `settings.json`. Per avere meno interruzioni, guarda da dove arriva quella che ti ferma:
  - Una conferma (popup) viene da una guardia: leggi il nome nel motivo e usa `arturo/bash-dispatcher.local` (punto `attenua`), `arturo/hosts-interni.local`, `arturo/api-fidate.local` o `arturo/protect_claude_md.local`.
  - Un diniego ("denied by the Claude Code auto mode classifier") si allarga con una riga in `autoMode.allow` o `autoMode.environment`: chiedi a Claude di proporla, e dopo il tuo sì la scrive lui. Se il classificatore la nega, Claude ti dà il comando da lanciare con `!`.
  - Una regola `allow` in `permissions` serve solo a saltare il classificatore su un comando preciso: non toglie le conferme dei hook.
  - Per leggere la config git globale usa `git config --show-origin --get-all <chiave>`, `git config --get <chiave>` o `git config --show-origin --list`, senza `--global`, oppure `cat ~/.gitconfig`: il deny su `git config --global` blocca anche le letture.
  - In `~/.ssh` il deny copre le chiavi per nome (`id_*`, `*.pem`, `*.key`, `*.ppk`, `*_rsa`, `*_ed25519`, `*_ecdsa`, `*_dsa`), non `config` né `known_hosts`. Una chiave privata con un nome libero (`~/.ssh/github`) la ferma `block-dangerous.py`, che dal 1/11/2026 guarda anche il tool Read: chiede conferma per ogni file di `~/.ssh` che non è `config`, `known_hosts`, `authorized_keys` o una chiave `.pub`.
- **Permessi in più, a gruppi.** Alcuni permessi servono solo a chi scrive codice (`sviluppo`) o ha un server suo (`server`). `arturo aggiunte` li elenca, `arturo aggiunte accendi server` e `spegni server` li cambiano. Allo stesso modo `grafica` installa o toglie il plugin con le skill dei diagrammi e delle figure, circa 8 MB. Le guardie e le regole di blocco restano le stesse. Chi installa adesso li sceglie in `/setup`; chi usava già Arturo li ha accesi.
- **Host interni e API fidate.** `INTERNAL_HOSTS` e `INTERNAL_NETS` in `exfil-guard.py` e `web-egress-guard.py` sono i default pubblici: non modificarli. Se lavori con un tuo server, aggiungi il suo hostname, la sua rete o il suo dominio col punto davanti (`.esempio.org`, vale anche per i sottodomini) in `arturo/hosts-interni.local`, una voce per riga: le chiamate verso quegli host non chiederanno conferma. Una rete più larga di `/8` viene ignorata. Un servizio esterno che usi con la tua chiave va in `arturo/api-fidate.local`, un nome host esatto per riga (niente reti, niente `*`). I due file sono tuoi, nessun aggiornamento li tocca.
- **Lingua.** La lingua delle risposte è `language` in `settings.json` (di partenza `italian`): se la cambi, resta la tua. I messaggi delle guardie sono in italiano.
- **I file del plugin non si toccano.** Col plugin il codice di Arturo sta nella cartella dei plugin di Claude Code ed è firmato. Se ne cambi un file, all'avvio Arturo ti avvisa che non è più come nel rilascio, e `/aggiorna` ti propone di rimetterlo. Una guardia del plugin non si spegne da un file: per avere meno conferme usa i file `.local` qui sopra. Le tue skill e i tuoi comandi stanno in `~/.claude/skills/` e `~/.claude/commands/`, le tue aggiunte in `~/.claude/personale/`.
- **Disattivare un guard (solo con Arturo dentro `~/.claude`, la forma di prima).** Commenta la chiamata `run_guard` in `hooks/dispatcher.py` (per i guard dei comandi Bash) o la riga della `TABELLA` in `hooks/hub.py` (per gli altri hook). `block-dangerous.py` sta in tutti e due: oltre alla chiamata nel dispatcher ha due righe nella `TABELLA`, `Read|Grep` in `pre` e `dopo` in `post`. Se togli solo la riga `dopo`, la regola di `git commit --amend` chiede conferma a ogni amend. Poi rilancia `/system-audit`.
- **Cambiare un comando di Arturo.** Non modificare `commands/<comando>.md`: scrivi le tue aggiunte in `~/.claude/personale/<comando>.md`. Con la forma di prima, se hai modificato il comando, il prossimo `/aggiorna` sposta le aggiunte lì da solo, oppure lo fai subito con `/aggiorna personale`; con un tuo repository della config succede solo se è privato, altrimenti le modifiche restano dove sono. Claude le legge quando lanci il comando, `/fine` le sincronizza solo verso un tuo repository privato, e nessun aggiornamento le tocca.
- **Aggiungere un comando o una skill.** Un file `.md` in `~/.claude/commands/` diventa uno slash command; una cartella con `SKILL.md` in `~/.claude/skills/` diventa una skill. Il frontmatter `name` + `description` è obbligatorio (`/system-audit` lo verifica).
- **Pulizia mensile.** `bash ~/.claude/bin/monthly-cleanup.sh --prova` elenca cosa toglierebbe (tasks, shell-snapshots e paste-cache vecchi di Claude Code, cache dei package manager) senza toccare niente. Senza `--prova` pulisce. Facoltativi: `PULIZIA_CARTELLA_PROGETTI=<cartella>` archivia in `_archivio/` i file sciolti fermi da 60 giorni (li sposta, non li cancella), `PULIZIA_PREFISSI_LAUNCHAGENT="com.esempio."` segnala su macOS i tuoi LaunchAgent non caricati, `PULIZIA_CACHE=0` salta le cache, `PULIZIA_TETTO_SEGNALI=15` dà a df, tmutil e launchctl al massimo 15 secondi ciascuno: un comando scaduto salta il suo segnale con una NOTA, e la pulizia finisce.

---

## Sicurezza

- Il dispatcher converte un errore o output spurio di una guardia in `ask`. I singoli guard restano conservativi sui pattern riconosciuti.
- `commit-secret-gate.py` chiede conferma se trova un segreto nel diff del repository destinatario. Non confermare credenziali reali.
- Le operazioni GitHub distruttive via `gh` CLI restano coperte dal dispatcher.
- Questo repo è periodicamente auditato (segreti, dati personali, bypass dei guard) prima di ogni pubblicazione. Se trovi qualcosa che non dovrebbe esserci — un segreto, un dato personale, un modo per aggirare una guardia — segnalalo in privato secondo [`SECURITY.md`](SECURITY.md), non con una issue pubblica.

---

## Multi-macchina

Questa sezione vale se la tua `~/.claude` è già un tuo repository privato: chi viene dalla forma di prima, o chi ce l'ha messa da sé. Se parti dal plugin, `~/.claude` di solito non è un repository: installi Arturo su ogni computer, e handoff, todo e memoria restano su quello in cui nascono.

Con il repository, è lui il canale di sync: `/fine` committa e pusha, `/inizio` scarica le modifiche delle tue altre macchine. Anche il sync passa dalla copia di prova di `/aggiorna`: se il risultato non è integro, la config resta com'era e `/inizio` te lo dice. Gli handoff stanno solo in `~/.claude/data/handoffs/`, mai nel repository del progetto, ed entrano nel push solo se `gh repo view` dice che il remote della config è privato. Lo stesso vale per i todo in `~/.claude/data/todo/`: il file è un registro in cui ogni modifica è una riga in più, e `.gitattributes` lo unisce senza conflitti. Se due macchine creano offline un todo con lo stesso numero, il più recente prende un numero nuovo e `arturo todo` te lo dice. `session-start.sh` avvisa se la macchina è rimasta indietro rispetto a `origin/main`. Col plugin `/inizio` non scarica ancora da solo: se un'altra macchina ha salvato qualcosa, l'avvio te lo dice col comando per prenderlo. Il repository contiene solo i tuoi file: su ogni computer `~/.claude` è il clone del tuo repository privato, e il plugin si installa su ognuno con lo script. Chi aveva Arturo come copia dentro `~/.claude` su più computer passa al plugin coi passi di [`docs/migrazione.md`](docs/migrazione.md#con-più-computer). Handoff, stati dei progetti e memoria possono stare su un ramo a parte, `sync`, così `main` riceve solo le tue regole: perché e come si passa, un computer alla volta, in [`docs/ramo-sync.md`](docs/ramo-sync.md).

---

## Collegare Gmail, Calendar e Drive (opzionale)

Lancia:

```
/inizio gws
```

Claude segue [`docs/onboarding/gws.md`](docs/onboarding/gws.md) e ti propone prima la strada semplice: i connettori di claude.ai. Li attivi da claude.ai in Impostazioni › Connettori, riapri Claude Code e Claude controlla con `/mcp` che ci siano. Non serve un progetto su Google Cloud. I connettori arrivano in Claude Code solo se entri con l'abbonamento di claude.ai, non con una chiave API.

La strada avanzata è la CLI `gws`: serve se vuoi più account Google (lavoro + personale) o i comandi `gws` nel terminale. Chiede un progetto su Google Cloud, una config dir per account via `GOOGLE_WORKSPACE_CLI_CONFIG_DIR`, il login e gli alias. Ogni strada chiude con la sua checklist.

---

## Troubleshooting

| Sintomo | Causa probabile | Rimedio |
|---|---|---|
| `/fine` dice "Config push non riuscito" | `~/.claude` è il clone del repo di Arturo, non un tuo repository (nessun accesso in scrittura) | normale con la forma di prima; per sincronizzare passa al plugin: la migrazione lascia in `~/.claude` un repository con i soli file tuoi, da tenere privato (vedi [`docs/migrazione.md`](docs/migrazione.md)) |
| Claude Code fa qualcosa di strano e non sai se è colpa di Arturo | una skill, un hook o un plugin della config | apri `claude --safe-mode`: parte senza config, quindi **senza le guardie di Arturo**. Se lì il problema sparisce, la causa è nella config: richiudi subito e lancia `/diagnosi`, che passa anche `claude doctor` e i test dei mod |
| `/system-audit` segnala `hook diretto mancante` | un file citato in `settings.json` non c'è (copia manuale incompleta) | ricopia il file da Arturo e rilancia `/system-audit` |
| Un guard chiede conferma su un comando legittimo | falso positivo del pattern | conferma ed esegui; se ricorre, scrivi `/segnala` (o apri una issue col comando esatto) |
| Commit bloccato con un messaggio che *parla* di comandi pericolosi | il messaggio contiene un pattern come `curl\|bash` | usa `git commit -F file` (il guard scansiona il comando, non il file) |
| Nel Terminale di macOS accanto al nome c'è in grigio il processo ("caffeinate ◂ claude") | il profilo della scheda mostra processo e indicatore di attività, e il profilo "Arturo" non è ancora attivo | `arturo schede stato` dice il profilo in uso; `arturo schede applica` lo sistema, e lo dice se non ci riesce |
| La scheda del terminale non mostra il progetto, o non cambia colore | il terminale non riceve le sequenze di `scheda-terminale.py`: il colore c'è solo in Windows Terminal e iTerm2, e in Windows Terminal non in una scheda aperta con `--tabColor` | negli altri terminali, compreso il Terminale di macOS, lo stato è nel titolo ("SBLOCCA · arturo" quando Claude aspetta te); se manca anche quello, controlla che `settings.json` abbia `CLAUDE_CODE_DISABLE_TERMINAL_TITLE` e scrivi `/segnala` |
| `/system-audit` segnala `cita /qualcosa, che non esiste` | un documento cita un comando tolto o rinominato | correggi la riga; se è un comando nuovo di Claude Code, aggiungilo a `NATIVE` in `skills/system-audit/audit.sh` |
| `scrape` esce 3 con "bloccato" | il sito rifiuta le richieste automatiche | apri la pagina nel browser: `scrape` non prova a superare le verifiche anti-bot |

---

## Autore e manutenzione

Arturo è un progetto di **[Federico Nejrotti](https://stellakamikaze.org)** ([stellakamikaze.org](https://stellakamikaze.org)) — autore, non programmatore: questo harness
è anche la dimostrazione della sua stessa tesi, che il metodo conta più del codice. La
history del repo è volutamente neutra; la firma sta qui.

Arturo si sviluppa ogni giorno: è l'estratto di una configurazione usata in produzione, e
le novità arrivano a chi lo usa con `/aggiorna`. Gli impegni verso chi lo usa stanno in
[Impegni](#impegni). Le segnalazioni sono benvenute e vengono lette: il modo più semplice è
`/segnala`, che scrive la segnalazione e la consegna. Non c'è promessa di risposta né di fix. Tutto è fatto per essere forkato e adattato. Come si rilascia una
versione — branch, gate, novità, cosa succede se lo sviluppo si ferma — sta in
[`docs/manutenzione.md`](docs/manutenzione.md).

Per segnalare un problema, proporre una skill o mandare una modifica, leggi [come contribuire](.github/CONTRIBUTING.md). Chi partecipa segue il [codice di condotta](.github/CODE_OF_CONDUCT.md).

---

## Licenza

Arturo è distribuito con licenza **MIT** (vedi [`LICENSE`](LICENSE)): usalo, forkalo, adattalo, anche per lavoro, mantenendo l'avviso di copyright. Tre skill adattate da progetti aperti restano sotto la loro licenza MIT originale, con il file accanto: `skills/humanizer/` (`skills/humanizer/LICENSE`, di blader/humanizer), `skills/italiano-semplificato/` (`skills/italiano-semplificato/LICENSE`, di AminBlg/SimpleEnglish) e `skills/prompt-master/` (`skills/prompt-master/LICENSE`). Due skill copiate così come sono restano dei loro autori, con licenza MIT e il file accanto: `skills/diagram-design/` (`skills/diagram-design/LICENSE`, di Cathryn Lavery, con le icone di terzi in `THIRD_PARTY_LICENSES.md`) e `skills/anatomy/` (`skills/anatomy/LICENSE`, di Ryan, wheresryan22/anatomy). L'elenco completo di ciò che Arturo prende da altri, coi font e le icone, sta in [`docs/crediti.md`](docs/crediti.md); chi aggiorna ogni progetto sta in [`docs/come-e-fatto.md`](docs/come-e-fatto.md). Se ci trovi dentro qualcosa che non dovrebbe esserci, segnalalo in privato secondo [`SECURITY.md`](SECURITY.md).
