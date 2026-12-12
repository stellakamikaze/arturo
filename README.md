# Arturo

**Arturo è un harness per il lavoro della conoscenza, pensato per chi usa già l'intelligenza artificiale in chat e non ha mai aperto un terminale.** Un progetto di [Federico Nejrotti](https://stellakamikaze.org) · [stellakamikaze.org](https://stellakamikaze.org).

Un harness è l'insieme di regole e strumenti che sta intorno a un'intelligenza artificiale e le dice come lavorare: cosa può fare da sola, cosa deve chiederti, dove tiene la memoria del lavoro. L'IA che usi in chat, al lavoro nelle tue cartelle. Prima di fare danni, chiede a te.

[![Licenza MIT](https://img.shields.io/badge/licenza-MIT-0a66ff)](LICENSE) [![Ultima versione](https://img.shields.io/github/v/release/stellakamikaze/arturo?label=versione&color=0a66ff)](https://github.com/stellakamikaze/arturo/releases) [![Sito](https://img.shields.io/badge/sito-arturo.stellakamikaze.org-0a66ff)](https://arturo.stellakamikaze.org)

> **In English.** Arturo is a harness for knowledge work, made for people who already use AI in chat but have never opened a terminal. In a chat window you gather the material yourself and paste it in. In Claude Code the AI fetches it from your folders, and from your email and calendar once you connect them. Arturo adds rules that ask for your yes before anything that can't be undone, such as deleting a folder or sending an email, and commands that close a session with a summary and pick it up the next day. It is free and open source (MIT), and Arturo itself speaks Italian; Claude Code needs a paid Anthropic plan. Overview in English: [arturo.stellakamikaze.org/en](https://arturo.stellakamikaze.org/en/).

Claude Code è l'IA di Anthropic che lavora sui file del tuo computer: legge e scrive i tuoi documenti, cerca sul web, prepara le bozze delle email e riprende il lavoro dal punto in cui l'avevi lasciato. Arturo te lo consegna già configurato, in italiano, con regole che chiedono una conferma prima di ogni gesto che non si annulla, come cancellare una cartella, mandare un messaggio o mettere una password in un commit. Arturo è gratuito e open source, con licenza MIT; Claude Code richiede un abbonamento a pagamento ad Anthropic.

La guida passo per passo sta su [arturo.stellakamikaze.org](https://arturo.stellakamikaze.org): ci vuole circa un'ora, e ogni comando è già scritto: lo copi e lo incolli. Funziona su Mac, Windows e Linux. Su Linux lo provano i banchi automatici; l'uso di ogni giorno, finora, è su Mac e Windows. Quali sistemi provano i banchi, e quali no, lo dice [Requisiti](#requisiti).

Arturo nasce dalla configurazione con cui lavoro in Claude Code, ripulita dai miei dati, dalle credenziali e dai riferimenti alle mie macchine. Lo sviluppo ogni giorno, e gli aggiornamenti arrivano a chi lo usa in automatico, con una firma che prova che vengono da me.

---

## In breve

Se arrivi qui per la prima volta, queste sei righe bastano per decidere. Ognuna rimanda alla sua sezione.

- **Cos'è.** Un insieme di regole, comandi e memoria che si aggiunge a Claude Code. Claude lavora nelle tue cartelle e ti chiede un sì prima di un gesto che non si annulla.
- **Per chi è.** Per chi scrive, cerca, organizza e consegna lavori fatti di parole e documenti, e non programma ([Per chi è](#per-chi-è)).
- **Come si installa.** Apri Claude Code e incolla una frase. Claude fa il resto e chiede un sì a ogni passo ([Installazione](#installazione)).
- **Il primo comando.** `/setup`, una volta sola. Poi `/inizio` quando cominci a lavorare e `/fine` quando smetti ([Il primo comando](#il-primo-comando)).
- **Come si toglie.** Con tre comandi. I tuoi file restano sul tuo computer ([Come si toglie](#come-si-toglie)).
- **Cosa esce dal tuo computer.** La conversazione va ad Anthropic, come sempre con Claude Code. A chi mantiene Arturo arrivano nomi di comandi e numeri, mai i tuoi testi, e si spegne con un comando ([Cosa esce dal tuo computer](#cosa-esce-dal-tuo-computer)).

---

## Tre promesse

Il primo caso d'uso è il lavoro con le parole e le informazioni: scrivere e revisionare, cercare e sintetizzare, tenere in ordine posta e documenti. Il secondo è costruire piccoli strumenti su misura per un tuo caso preciso, senza saper programmare. Perché il passaggio conta anche se non scrivi codice lo racconto [più sotto](#perché-usare-il-terminale-anche-se-non-scrivi-codice).

A chi lo usa Arturo fa tre promesse:

1. **Si configura con te, senza codice**: lo installi incollando una frase in Claude Code, e `/setup` lo configura con te, una domanda per volta. Le regole di sicurezza ci sono dal primo minuto, quindi prima di un gesto che non si annulla, come cancellare una cartella o mandare un'email, Claude ti chiede un sì.
2. **Ricorda i progetti fra una sessione e l'altra**: `/fine` chiude la sessione con un riepilogo e le cose da fare, e la mattina dopo `/inizio` riparte da lì, dallo stato vero dei file. Così un lavoro che dura settimane non si perde fra una conversazione e l'altra.
3. **Ti propone cosa automatizzare**: oggi `/guidami` nota le richieste che tornano uguali da una sessione all'altra e te le propone come cose da delegare. Con la Scoperta Arturo legge anche come cambiano i file su cui lavori, e quando trova un lavoro che ripeti, a fine sessione ti mostra le date e le modifiche, insieme a una bozza da leggere ([La Scoperta](#la-scoperta-arturo-scoperta)). La skill nasce solo dopo il tuo sì, e puoi sempre annullarla.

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

Per chi arriva dalla chat c'è la voce "Arturo parte da quello che hai già fatto con l'IA" della [roadmap](ROADMAP.md): Arturo legge l'esportazione delle tue chat e ne ricava un indice dei tuoi lavori. Sul computer resta solo l'indice che approvi, lavoro per lavoro, e non il testo delle chat. Poi viene la voce "L'intervista che continua": `/inizio` ti fa al massimo una domanda al giorno sul tuo lavoro. Nella voce "Arturo ti propone cosa automatizzare" la Scoperta propone, oltre alle automazioni, anche sintesi e pagine web locali ([La Scoperta](#la-scoperta-arturo-scoperta)).

Più avanti, la voce "Esportare un progetto e limitare cosa Claude legge" porta un comando per passare a un collega il contesto di un progetto, e la voce "Arturo ti propone uno spazio quando ti serve" porta le proposte di Melchior e dell'Orsa: Arturo te le fa quando la memoria è spenta e il lavoro cresce, o quando correggi spesso la stessa cosa. Lo stato di ognuna sta nella roadmap.

---

## Installazione

Arturo si installa come plugin di Claude Code. Per cominciare servono tre passi:

1. Installa Claude Code (vedi [Requisiti](#requisiti)).
2. Scrivi `claude` e incolla questa frase: `Installa Arturo: https://github.com/stellakamikaze/arturo/blob/landing-v2/INIZIA.md`. Claude installa Arturo e ti chiede un sì prima di ogni passo (vedi [Con Claude Code](#con-claude-code-consigliata)).
3. Scrivi `/exit` e riapri con `claude`, perché comandi e guardie si caricano all'avvio della sessione; poi scrivi `/setup`, che ti guida una cosa per volta.

Arturo si aggiorna da solo, come Claude Code. Quando esce una versione nuova la barra in basso te lo dice, e alla chiusura della sessione si installa. Si installano solo i rilasci firmati da chi mantiene Arturo. Se preferisci guardare prima, `arturo aggiornamenti manuali` lo spegne e `/aggiorna` ti mostra cosa arriva.

### Requisiti

Ti serve **Claude Code**, con un piano che lo include ([guida ufficiale](https://docs.anthropic.com/en/docs/claude-code)). Il resto lo controlla e lo installa Claude, col tuo sì.

| Strumento | Serve per | Note |
|---|---|---|
| **git** ≥ 2.34 con **OpenSSH** ≥ 8.2 | sessioni, sync, firma dei rilasci | senza OpenSSH 8.2 la firma degli aggiornamenti non si controlla e Arturo non si aggiorna |
| **python3** ≥ 3.8 | quasi tutte le guardie | solo standard library, nessun pip |
| **node** ≥ 18 | barra in basso, avviso sul contesto | senza, la barra scrive "Arturo: manca node" e l'avvio lo dice con la riga `NODE` |

**Sistemi.** macOS, Linux e Windows. Su Windows Arturo funziona solo dentro **Git Bash** (Git for Windows): senza, Claude Code esegue i comandi con PowerShell e le guardie di Arturo non li vedono. Il `python3` deve essere quello di python.org, non il rimando del Microsoft Store. Se manca un `python3` che funziona, le guardie non leggono i comandi: allora ogni comando della shell chiede conferma, e l'avvio lo dice con la riga `PYTHON:`. Claude e `/setup` controllano entrambe le cose.

**Sistemi provati.** I banchi di Arturo girano su GitHub Actions su tre sistemi: `macos-latest`, `ubuntu-latest` e `windows-latest`, quest'ultimo con Git Bash (`.github/workflows/gate.yml`). Il giro completo parte a ogni rilascio. A ogni push su `dev` girano Linux e Windows, e il Mac solo se il push tocca un file del Mac. Il profilo pulito (`tests/test_profilo_pulito.py`) installa Arturo come una persona nuova, con una config vuota in `CLAUDE_CONFIG_DIR` e la sandbox accesa. Gira su Linux a ogni push e a ogni pull request, e sui tre sistemi a ogni rilascio. Nessuna prova automatica copre WSL, le distribuzioni Linux diverse da Ubuntu e la sandbox vera di Claude Code: il banco la imita coi permessi dei file. L'uso di ogni giorno, finora, è su Mac e Windows.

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

`/setup` scrive in `settings.json` permessi larghi, come la modalità auto, che valgono solo con le guardie di Arturo accese. Prima di spegnere o togliere il plugin, lancia `arturo impostazioni togli`: toglie quei permessi e lascia le regole di blocco e le tue voci. Poi `claude plugin uninstall arturo@arturo`. I passi stanno in [`docs/migrazione.md`](docs/migrazione.md#togliere-arturo), e cosa resta sul computer in [Come si toglie](#come-si-toglie).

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

1. Scrivi **`/setup`**. Ti fa una domanda per volta: controlla i programmi, aggiunge permessi e regole di blocco col tuo sì, e ti propone un file con le tue istruzioni. Si fa una volta sola.
2. Da quel momento apri ogni giornata di lavoro con **`/inizio`**, seguito dal nome del progetto. Claude ti dice dove eri rimasto.
3. Quando smetti, scrivi **`/fine`**. Claude salva un riepilogo e le cose da fare.

Se non sai cosa chiedere, scrivi `/guidami`. Se qualcosa non funziona, scrivi `/diagnosi`. Se vuoi dirlo a chi mantiene Arturo, scrivi `/segnala`. Gli altri comandi stanno in [I comandi](#i-comandi-commands).

---

## Come si toglie

Chiudi Claude Code. Poi scrivi queste tre righe nel Terminale (macOS e Linux) o in Git Bash (Windows):

```bash
cp ~/.claude/settings.json.prima-di-arturo ~/.claude/settings.json
claude plugin uninstall arturo@arturo
claude plugin marketplace remove arturo
```

1. La prima riga rimette le impostazioni di Claude Code com'erano prima di `/setup`. Toglie i permessi, le regole di blocco e la barra in basso di Arturo.
2. La seconda riga toglie Arturo. La terza toglie l'indirizzo da cui Claude Code lo scaricava.

Tre cose da sapere:

- **Non saltare la prima riga.** `/setup` dà a Claude permessi larghi, perché le guardie di Arturo li controllano. Se togli Arturo e lasci i permessi, restano i permessi senza le guardie.
- La prima riga cancella le modifiche che hai fatto tu a `settings.json` dopo `/setup`. Per tenerle, prima di chiudere Claude Code chiedigli di lanciare `arturo impostazioni togli`, e salta la prima riga: toglie solo i permessi larghi e lascia le regole di blocco e le tue voci.
- Se non hai mai lanciato `/setup`, il file `settings.json.prima-di-arturo` non c'è: salta la prima riga.

**Cosa resta.** Restano i file che sono tuoi: i todo, la memoria e i riepiloghi in `~/.claude/data`, le tue aggiunte in `~/.claude/personale`, il tuo `~/.claude/CLAUDE.md` e le skill che hai creato in `~/.claude/skills`. Claude Code continua a funzionare, senza Arturo. Se non ti servono, cancella queste cartelle a mano, insieme a `~/.claude/arturo`. Se in `/setup` hai detto sì al comando breve, nel profilo della shell resta una riga `alias arturo=`: toglila con un editor di testo.

**I dati sul server.** Prima di togliere Arturo puoi far cancellare gli eventi d'uso e le segnalazioni che ha mandato: chiedi a Claude "cancella i miei dati dal server di Arturo", e lui lancia `arturo telemetria dimentica`. Dopo, scrivi a federico@stellakamikaze.org.

Se hai ancora la forma di prima, con Arturo copiato dentro `~/.claude`, questi comandi non valgono: i passi stanno in [`docs/migrazione.md`](docs/migrazione.md).

---

## Cosa esce dal tuo computer

Con Arturo installato, dal tuo computer escono cinque cose. Tutto il resto resta sul disco: memoria, todo, riepiloghi delle sessioni e file di lavoro.

| Cosa esce | A chi arriva | Come si ferma |
|---|---|---|
| La conversazione con Claude, compresi i file che Claude legge | Anthropic, come sempre con Claude Code | non si ferma: è il servizio che usi |
| Gli eventi d'uso di Arturo: nomi di comandi, skill e guardie, esiti e numeri. Mai i tuoi testi, i tuoi file o i percorsi del tuo computer | chi mantiene Arturo | chiedi a Claude "spegni la telemetria di Arturo" (`arturo telemetria spegni`) |
| Le segnalazioni: un testo che Claude scrive quando qualcosa di Arturo si inceppa, senza nomi né contenuti del tuo lavoro. Claude ti dice subito cosa è partito e come ritirarlo | chi mantiene Arturo | chiedi a Claude "manda le segnalazioni solo dopo il mio sì" (`arturo segnalazioni manuali`) |
| Il controllo degli aggiornamenti: una richiesta a GitHub, senza dati tuoi | GitHub | `arturo aggiornamenti manuali` ferma l'installazione automatica; il controllo resta |
| Il tuo nome e la tua email, solo se li dai in `/setup`. Partono con le segnalazioni | chi mantiene Arturo | `arturo contatto` li mostra e li toglie |

Per vedere gli eventi che partono, chiedi a Claude "mostrami la telemetria di Arturo" (`arturo telemetria mostra`). L'elenco completo degli eventi sta nell'[Impegno 3](#impegni). Chi tiene i dati, per quanto tempo e come farli cancellare sta in [`docs/privacy.md`](docs/privacy.md). Le condizioni che non dipendono da Arturo stanno in [Cosa non è neutro](#cosa-non-è-neutro).

---

## I sei strati

Ogni parte di Arturo ha un proprietario e una funzione. I todo, per esempio, sono tuoi e stanno nella tua cartella, ma servono alla memoria del lavoro. Il disegno, con chi possiede e chi aggiorna ogni parte, sta in [`docs/come-e-fatto.md`](docs/come-e-fatto.md); il contratto per chi sviluppa Arturo sta in [`docs/strati.md`](docs/strati.md). Per funzione Arturo è fatto a strati, e ogni strato poggia su quelli prima:

1. **Protezione**: le guardie chiedono un sì prima di un gesto che non si annulla, e fermano segreti e dati che escono. Viene per prima perché gli altri strati danno a Claude accesso a file, posta e pagine web, e senza le guardie quell'accesso non ha freni ([Le guardie](#le-guardie-hooks), [Sicurezza](#sicurezza)).
2. **Metodo**: Claude riscrive la richiesta prima di partire, si ferma davanti a un passo costoso e dice "fatto" solo dopo aver controllato. Queste regole entrano all'avvio della sessione, insieme allo stile Conciso e alle skill ([Le skill](#le-skill-skills)).
3. **Memoria**: `/inizio` e `/fine`, gli handoff, i todo e la memoria Melchior fanno ripartire ogni sessione dallo stato vero ([I comandi](#i-comandi-commands), [La memoria](#la-memoria)).
4. **Collegamenti**: posta, agenda, documenti e pagine web entrano nel lavoro con i connettori di Google, con `/monitor`, che smista quello che ti arriva, e con `scrape`, che legge una pagina ([Collegare Gmail, Calendar e Drive](#collegare-gmail-calendar-e-drive-opzionale)).
5. **Scoperta**: Arturo legge le versioni dei file che cambi e, quando un lavoro si ripete, ti propone di automatizzarlo mostrandoti le date e le modifiche; la skill nasce solo se dici sì ([La Scoperta](#la-scoperta-arturo-scoperta)). Questa è la prima versione, e quello che verrà dopo è nella [roadmap](ROADMAP.md).
6. **Orsa**: la parte che è tua, cioè il `CLAUDE.md`, le aggiunte in `personale/`, le skill create con `/creaskill` e le regole sul tuo modo di scrivere (la sezione "Come scrivo" del `CLAUDE.md` e `personale/humanizer.md`). Nessun aggiornamento la tocca ([Personalizzazione](#personalizzazione)). L'Orsa è l'unica parte che sta su tutti e due i piani: è tua, ed è anche quello che Arturo fa crescere.

Due parti servono a tutti gli strati. L'**ingresso** è l'installazione, `/setup` e gli aggiornamenti. La **misura** sono i banchi di prova, `/diagnosi`, la telemetria e `/segnala`: dicono a chi mantiene Arturo dove si inceppa.

---

## Il ciclo dell'Orsa

Il nome Arturo viene da Arktouros, "il guardiano dell'orsa", la stella che i naviganti usavano per tenere la rotta. L'Orsa è la parte della configurazione che è tua, e cresce in un ciclo:

1. Lavori, e il lavoro lascia versioni dei file, handoff e memoria.
2. Arturo legge queste tracce e ne ricava una proposta: una regola, una skill, un'automazione, con le prove.
3. Se dici sì, la proposta entra nella tua Orsa, e ogni automazione si annulla; se dici no, la stessa proposta non torna.
4. Dalla sessione dopo, Claude lavora con la regola, la skill o l'automazione che hai accettato.

Oggi il ciclo gira in tre modi: quando correggi un testo riscritto, Claude ti propone di aggiungere la correzione a `personale/humanizer.md`; una correzione che vale sempre entra nel `CLAUDE.md` con `/fine`, che ti propone la regola quando la stessa correzione torna in più sessioni; e un lavoro che ripeti diventa una skill tua con `/creaskill`, oppure una proposta di `/guidami`. La Scoperta aggiunge un quarto modo: a ogni `/fine` può arrivare al massimo una proposta ricavata dalle versioni dei file.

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
- **Un aggiornamento di Arturo è codice scritto da altri, e gira sul tuo computer.** Arturo si aggiorna da solo alla chiusura della sessione, e installa solo i rilasci firmati con la chiave di chi lo mantiene: la firma si controlla con la chiave che hai già, quindi un repository manomesso non basta per farti girare codice. Se preferisci leggere ogni aggiornamento prima, spegni l'aggiornamento automatico e usa `/aggiorna`, che ti mostra cosa arriva.
- **Anche Claude Code manda ad Anthropic la sua telemetria d'uso, e Arturo la lascia accesa.** Secondo Anthropic gli eventi non contengono codice, percorsi dei file o comandi. Spegnerla costa: con `DISABLE_TELEMETRY` Claude Code non scarica più le impostazioni delle sue funzioni, e perdi tra l'altro il segno sui testi incollati, che aiuta Claude a non scambiare per tue le istruzioni scritte da altri. Se la vuoi spenta lo stesso, aggiungi `export DISABLE_TELEMETRY=1` al profilo della shell (`~/.zshrc` sul Mac, `~/.bashrc` in Git Bash su Windows).
- **Arturo manda a chi lo mantiene eventi d'uso, e la telemetria è accesa di default.** Escono nomi di comandi, skill e guardie, esiti e numeri, mai i tuoi testi o i tuoi file: l'elenco intero è nell'Impegno 3. Si spegne con un comando.

Il primo capitolo del curriculum, [Chi possiede lo strumento](docs/principi/00-chi-possiede-lo-strumento.md), spiega perché conviene usare Claude Code lo stesso e come tenere bassa la dipendenza.

---

## Impegni

Arturo cambia ogni giorno. Chi lo usa ha diritto di sapere cosa aspettarsi:

1. **Il repository resta pubblico e con licenza MIT.** Non diventa privato e non viene cancellato.
2. **Gli aggiornamenti si installano da soli solo se sono firmati, e li puoi tenere a mano.** Dal 16 ottobre 2026 Arturo si aggiorna da solo alla chiusura della sessione, come Claude Code: prima l'impegno era "solo `/aggiorna`, dopo il tuo sì". Si installano solo i rilasci con un tag firmato dalla chiave di chi mantiene Arturo, verificato con la chiave che hai già installata (`firme/rilasci.allowed_signers`). Niente si installa da solo se la storia pubblicata è stata riscritta o se hai modifiche non salvate: resta l'avviso, e `/aggiorna` fa il resto con te. Con un'altra sessione aperta la chiusura rinvia una volta: il rilascio rinviato si installa alla chiusura dopo, anche con altre sessioni aperte, che leggono gli hook nuovi da subito, oppure all'apertura di Claude Code se è l'unica sessione. Se un tuo commit cambia un file di Arturo che cambia anche il rilascio, vince il file del rilascio: la tua versione resta in `personale/conflitti/`, e l'avvio te lo dice una volta. Restano da risolvere con te solo `settings.json` e i `CLAUDE.md`. Anche `/aggiorna` applica solo l'ultimo tag firmato, mai `main`: se la firma manca o non torna, l'avviso dice "possibile compromissione: non aggiornare, segnala a chi mantiene Arturo", e niente si installa. Con `arturo aggiornamenti manuali` (o `ARTURO_AGGIORNAMENTI=manuali`) torni al sì per ogni aggiornamento. Se hai collegato un tuo repository privato, `/inizio` sincronizza quello: sono le tue macchine, non codice di altri.
3. **Telemetria accesa di default: eventi e numeri, mai contenuti, per migliorare Arturo.** Arturo si sviluppa ogni giorno per persone che spesso non sanno dire dove si bloccano. Per questo manda a chi lo mantiene eventi d'uso da un elenco chiuso, e chi lo mantiene li legge ogni lunedì per decidere cosa correggere: la fase di `/setup` dove ci si ferma, le guardie che chiedono conferma a vuoto, gli aggiornamenti rifiutati. Ogni correzione nata da un segnale lo dice nella sua voce di [`NOVITA.md`](NOVITA.md). Gli eventi: `sessione` (dal 14 novembre 2026 con la forma dell'installazione: plugin o clone), `comando` (il nome di un comando di Arturo, mai il testo; un comando tuo conta come `altro`), `guardia` (il nome della guardia di Arturo che ha bloccato, da un elenco chiuso), `aggiorna` (l'esito di `/aggiorna`: applicato, conflitto, fallito, rifiutato, indietro, scartato, oppure automatico per un'installazione alla chiusura della sessione, e una volta per versione il motivo per cui un rilascio non si installa da solo: rinviato perché un'altra sessione è aperta, bloccato per firma, verifica, storia o versione, oppure manuale, e dal 14 novembre 2026 bloccato da modifiche non salvate, da una copia di prova in attesa, oppure non partito), `segnalazione` (il tipo), `deriva` (i file e gli hook di Arturo che hai cambiato o spento, e i file che bloccano un aggiornamento in conflitto: dei file solo la posizione dentro Arturo, che è pubblica, e solo per un file di Arturo; un file tuo conta come `file:altro`), `config` (la config rotta, che parte subito perché spegne le guardie), `setup` (il numero della fase di `/setup` raggiunta), `chiede` e `confermata` (il nome di una guardia che ti chiede conferma, per `block-dangerous` anche il nome della regola, come `rm-cartella`, per `commit-secret-gate` solo la famiglia del segreto, come `segreto-cloud`, mai il servizio, e se hai detto sì, anche quando il comando poi fallisce), `errore` (il nome di una guardia che si è rotta), `claude` (la versione di Claude Code), e dal 3 novembre 2026, alla chiusura di ogni sessione, `durata` (in fasce larghe: meno di 5 minuti, fino a 30, fino a 2 ore, oltre), `turni` (quanti messaggi hai scritto, in fasce: 1, da 2 a 5, da 6 a 20, oltre 20, mai il testo) e `skill` (il nome di una skill di Arturo usata nella sessione; una skill tua conta come `altro`), `banchi` (il nome di un banco di prova delle guardie di Arturo diventato rosso sul tuo computer, così chi mantiene Arturo lo ripara senza disturbarti), e dal 15 novembre 2026, per capire se la memoria serve, quattro eventi che non contengono mai il nome o il testo di una nota: `memoria` (una volta al giorno, se è accesa o spenta e quante note contiene, in fasce: nessuna, fino a 10, fino a 50, fino a 200, oltre), `richiamo` (per ogni sessione, quante note Arturo propone e quante Claude ne apre, sempre in fasce), `salvataggio` (una sessione chiusa senza `/fine` che Arturo salva al posto tuo) e `inizio` (se `/inizio` l'hai scritto tu o l'ha lanciato Arturo da solo per passare al passo dopo di un lavoro lungo (la rotazione)), e dal 23 novembre 2026 `giudicata` (come `confermata`, quando al posto tuo ha detto sì un giudice dei permessi che hai acceso tu, così il tuo sì e il suo si contano a parte). Con gli eventi partono un id casuale creato da Arturo, sempre lo stesso, il rilascio di Arturo installato (un tuo tag non esce) e il sistema operativo, con il solo giorno e mai l'ora. L'id non contiene niente di te, ma chi mantiene Arturo può sapere quale persona c'è dietro un id se la conosce: per questo non sono dati anonimi. Mai prompt, file tuoi, percorsi del tuo computer, nomi o risposte, e niente del ritratto di `/setup`. Il server (`server/`, open source) non salva l'indirizzo IP e tiene gli eventi 12 mesi. Vedi cosa parte con `arturo telemetria mostra`, la spegni con `arturo telemetria spegni` o con `DO_NOT_TRACK=1`, che però spegne anche la telemetria di Claude Code e le funzioni che ne dipendono. Quando cambia cosa esce, Arturo te lo dice di nuovo alla prima sessione. Per far cancellare i tuoi dati scrivi a federico@stellakamikaze.org con l'id che ti mostra `mostra`. Chi tiene i dati, per quanto, con quale base giuridica e i tuoi diritti: [`docs/privacy.md`](docs/privacy.md). Gli altri contatti automatici con l'esterno: il controllo degli aggiornamenti (un `git fetch` di main e dei tag al massimo ogni ora mentre lavori, e uno alla chiusura della sessione) e l'invio degli eventi (al massimo ogni sei ore, salvo una config rotta, che parte all'avvio). Con l'invio, anche a telemetria spenta quando una segnalazione aspetta di partire, Arturo chiede al server lo stato delle tue segnalazioni con la ricevuta, col solo numero e il codice. Le segnalazioni di `/segnala` partono solo dopo che hai letto il testo e detto sì, e arrivano solo a chi mantiene Arturo, salvo che tu scelga una issue pubblica su GitHub. Prima dell'anteprima Arturo toglie email, indirizzi web esterni, indirizzi IP, nomi di computer della rete e nomi di documenti. Il pacchetto tecnico parte con le caselle che lasci accese; l'id parte solo con la casella "collega ai miei dati d'uso". Il contatto parte solo se l'hai dato tu: un nome e un'email che `/setup` ti chiede una volta, per gli sviluppatori di Arturo, che li usano per contattarti sulle tue segnalazioni. Si guarda e si toglie con `arturo contatto`. Il server cancella il pacchetto dopo 90 giorni e il resto dopo 12 mesi. Di una segnalazione Telegram e l'email di chi mantiene Arturo ricevono solo un campanello: il numero, il tipo, le prime 8 cifre dell'id, la versione e il sistema, e il link a una pagina privata di chi mantiene Arturo, mai il testo né la tua email. Di un'aggiunta o di un ritiro, Telegram riceve il solo numero. Ricevono anche gli avvisi e i recap con le prime 8 cifre dell'id, mai l'id completo: l'elenco sta in [`docs/privacy.md`](docs/privacy.md). Le segnalazioni sono un'altra cosa, e portano un testo: dall'11 novembre 2026 Claude le scrive e le manda da solo quando qualcosa di Arturo si inceppa, senza nomi né contenuti del tuo lavoro, e ti dice subito cosa è partito e come ritirarlo. Prima l'impegno era "solo dopo il tuo sì": lo ritrovi con `arturo segnalazioni manuali`, e vale da solo se spegni la telemetria.
4. **Arturo resta in italiano.**
5. **Se lo sviluppo si ferma, lo scrivo.** Lo dichiarano l'ultima entry di [`NOVITA.md`](NOVITA.md) e la cima di questa pagina. La copia che hai continua a funzionare, e puoi farne un fork.

---

## Indice

- [In breve](#in-breve)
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
  - [Cosa c'è dentro](#cosa-cè-dentro): [le guardie](#le-guardie-hooks), [i comandi](#i-comandi-commands), [i subagent](#i-subagent-agents), [le skill](#le-skill-skills), [la memoria](#la-memoria)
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
| `bin/`, `hooks/`, `commands/`, `agents/`, `skills/` (le skill di Arturo; una tua fatta con `/creaskill`, con un nome nuovo, resta tua), `shared/`, `output-styles/` (gli stili di Arturo; uno tuo con un nome nuovo resta tuo), `docs/`, `tools/`, `tests/`, `firme/`, `NOVITA.md`, `README.md` | `CLAUDE.md`, `data/scrapling/.venv/` (il venv di `scrape`), `arturo/git-identita` (l'identità di Git scelta da `/setup`), `personale/` (le tue aggiunte ai comandi e agli hook di sessione di Arturo), `arturo/hosts-interni.local`, `arturo/api-fidate.local`, `arturo/bash-dispatcher.local` e `arturo/protect_claude_md.local` (le tue guardie e le tue scelte su CLAUDE.md, settings e hook), `arturo/handoff-gate.local` (come sono fatti i tuoi handoff, se tieni i task fuori da Arturo), `arturo/index-contenitori.local` (le cartelle di progetto che raccolgono filoni scollegati), `arturo/inventario.local` (i tuoi script che creano documenti online, perché /fine li ritrovi), `arturo/fonte-task.local` (il programma che porta i todo nel tuo strumento: `docs/fonte-task.md`), `data/` (compresi i tuoi todo in `data/todo/` e la scelta fra aggiornamenti automatici e manuali in `data/aggiornamenti.json`), `projects/` e le altre cartelle di lavoro |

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

- **47 guardie e automazioni** — le guardie chiedono la conferma prima di un gesto che non si annulla; le automazioni aprono e chiudono le sessioni e tengono la memoria del lavoro;
- **12 slash command** — i comandi che si scrivono con la barra davanti, come `/inizio`, `/fine` o `/diagnosi`;
- **9 subagent** — assistenti che Claude manda a fare un compito a parte, come `bug-finder`, che cerca gli errori nel codice;
- **11 skill** — istruzioni che Claude carica quando gli serve un certo lavoro, come `todo` per le cose da fare o `humanizer` per un testo che suona da IA.

Ci sono anche una **CLI per i todo** (`arturo todo`) e per il contesto di un progetto (`arturo contesto`), e un **curriculum di principi** (`docs/principi/`) scritto per chi usa già l'IA in chat ma non ha mai aperto un terminale. Il **server** che raccoglie telemetria e segnalazioni è open source (`server/`): mi dice dove Arturo si inceppa sui computer di chi lo usa. Riceve nomi di comandi e numeri, mai i tuoi testi o i tuoi file, e la telemetria si spegne con un comando ([Impegni](#impegni)). A te non serve un server né un account: il server della telemetria lo tiene chi mantiene Arturo. Ti serve `git`, e la guida ti fa installare anche Python e node, se mancano.

I todo si vedono anche in una pagina del browser: chiedilo a Claude, oppure lancia `arturo web` da un terminale, scritto come dice [Il comando arturo nel terminale](#il-comando-arturo-nel-terminale). La pagina è facoltativa e locale: risponde solo sul tuo computer (127.0.0.1), non si collega a internet e si spegne da sola se per 30 minuti nessuno la tiene aperta.

```
settings.json        Permessi (allow/deny/ask), wiring hook, preferenze
hooks/               47 guardie e automazioni, più 16 strumenti che usano
bin/                 La CLI arturo e i suoi moduli
tools/scrapling/     scrape: lettura di una pagina web senza browser (facoltativo, si installa da /setup)
server/              Il server della telemetria e delle segnalazioni (Cloudflare Worker, open source)
commands/            12 slash command (quelli qui sotto tranne /revisione, che è una skill, più lo sparring che Claude apre da solo)
agents/              9 subagent specializzati
skills/              11 skill (+ regole condivise in shared/)
output-styles/       Lo stile di scrittura Conciso, quello di partenza (lo stile si cambia in /setup)
docs/principi/       Il curriculum: i principi spiegati in semplice
docs/onboarding/     Guide di setup guidato (/inizio gws)
docs/impeccable.md   Come installare Impeccable (design delle interfacce) dall'upstream
docs/hallmark.md     Come installare Hallmark (pagine nuove) dall'upstream, e come lavora con Impeccable
shared/regole-interfaccia.md Le regole di interfaccia che Impeccable e Hallmark non coprono
docs/diagram-design.md diagram-design (diagrammi) e anatomy (figure): cosa fanno, da dove vengono, come si seguono
docs/come-e-fatto.md Il disegno di Arturo: Orsa, Arturo, Claude Code e i progetti da cui dipende
docs/privacy.md      Cosa raccoglie la telemetria, per quanto, e i tuoi diritti
docs/browser-e-macchina.md Per chi sviluppa: come Claude sceglie macchina, browser e profilo
docs/ramo-sync.md    Con più computer: handoff, stati e memoria sul ramo sync, fuori da main, e come si migra
tests/               I banchi di prova: il gate completo e i banchi delle guardie che l'avvio lancia da solo
firme/               La chiave pubblica dei rilasci: l'aggiornamento automatico installa solo i tag firmati con essa
NOVITA.md            Canale di aggiornamento (lo racconta /novita)
```

### Le guardie (`hooks/`)

Instradati dal dispatcher. Vale per tutte le guardie della tabella: su Windows un programma scritto con `.exe` (`git.exe`) e, su Windows e macOS, un programma scritto in maiuscolo (`Git`, `GH`, `CURL`, `SED`) sono letti come il nome corto in minuscolo, perché lì il disco non distingue. Le opzioni restano esatte: `-c` e `-C` di git, `-T` e `-t` di curl sono opzioni diverse. Su Linux `RM` è un altro file e non conta come `rm`.

| Guard | Cosa intercetta | Esito |
|---|---|---|
| `block-dangerous.py` | `rm` ricorsivi su tree protetti (su Windows anche scritto `rm.exe`, e su Windows e macOS anche in maiuscolo, `RM`: suffisso e maiuscole si tolgono prima di ogni confronto), export vault, scrittura su config/hook (anche via `cd`), creazione di file di unlock, lettura segreti via shell (incl. `perl`/`ruby`/`nc`/redirezioni e comandi dentro `$(...)`), `curl\|bash` e sue varianti (process-sub, `eval`, pipe verso interpreti), fork bomb, `docker volume rm`. Dal 17/10/2026 anche la lettura di un file `.env` (non `.env.example`), `shutil.rmtree` fuori da cartelle rigenerabili e temporanei, e `git clean -f` anche con opzioni in mezzo (`git -C dir clean -fdx`), tranne il dry-run. Un `rm` ricorsivo si riconosce anche con le opzioni separate, in una subshell, dentro `sh -c` o `eval`, e dietro `xargs`, dove chiede sempre. Una scrittura shell su un `CLAUDE.md` chiede conferma. Una scrittura shell su un git hook o su un servizio di avvio (`~/Library/LaunchAgents`, `~/.config/systemd/user`, `~/.config/autostart`, su Windows la cartella `Start Menu/Programs/Startup` e i profili di PowerShell) chiede conferma. Dal 13/11/2026 su Windows chiedono anche `schtasks /create`, `reg add` sulle chiavi `Run`, `Winlogon` e `Image File Execution Options`, `reg import`, `restore` e `load`, `sc create`, `Register-ScheduledTask` e `New-Service`. Il testo di un heredoc con confini certi, verso `cat` o verso python che non lancia programmi, un messaggio `-m` e il pattern di `grep` non contano come comandi o file letti. Dal 31/10/2026 un `rm` si giudica sulla cartella vera, seguendo la catena dei `cd` (e dei `pushd`) che lo precede: un `rm` relativo nello scratchpad non chiede. `git branch -D` tace se i commit del ramo stanno anche in un altro ramo o sul remoto, altrimenti chiede. `git stash drop` tace se lo stesso comando salva prima quello stesso stash (`git stash show -p [stash@{N}] > file` o `git tag nome stash@{N}`), altrimenti chiede; `git stash clear` chiede sempre. Un `find` che cancella chiede anche con `-exec sh -c`, `unlink`, `shred` e `xargs rm`. Dal 1/11/2026 blocca la cancellazione della radice, della home o di un disco intero (`rm -rf /*`, `rm -rf ~/*`, `del /s C:\*`, `rd /s C:\`, `format C:`, anche dentro `cmd /c`), giudicata sui programmi del comando: il testo citato da `grep` o in una stringa tace. Chiede per `sed` che esegue in shell (comando `e` o flag `e` di `s///`), per un `git push` con la destinazione riscritta nello stesso comando (`-c remote.X.url=`, `pushurl`, `insteadOf`, `--config-env`, `GIT_CONFIG_*`, con le chiavi in qualunque maiuscola) e, sul tool `Read`, per un file di `~/.ssh` che non è `config`, `known_hosts`, `authorized_keys` o una chiave `.pub`. Dal 3/11/2026 `git commit --amend` chiede se l'ultimo commit non l'ha fatto la stessa sessione: con due sessioni sullo stesso repository, l'amend riscriveva il commit dell'altra. Per saperlo, la stessa guardia registra dopo ogni `git commit` l'ultimo commit della sessione in `session-env/commit-<sessione>.json`. Dal 13/11/2026 blocca il codice PowerShell che scarica uno script e lo esegue con `iex` (anche dentro `-EncodedCommand`) e `curl\|powershell`; `wsl rm -rf` passa dalle regole di `rm`, e `rmSync`, `rmdirSync` e `fs.rm` ricorsivi di node, bun e deno da quelle di `shutil.rmtree`. Chiede anche per il codice python e node che scrive la config (`open()` di `expanduser`, `shutil.copy`, `os.replace`, `Path.home() / '.claude'`, `write_text`, `writeFileSync`, `extractall`, anche in un heredoc), e per `python -m zipfile -e` e `7z x -o` verso `~/.claude`. Dall'11/11/2026 giudica il percorso vero di una scrittura sulla config, non quello scritto: un link verso `~/.claude`, un glob (`~/.claud[e]/…`), un archivio estratto (`tar -C`, `unzip -d`), `patch`, `checkout -- F`, `restore` e `reset --hard` di Git dentro `~/.claude`, `mv` e `chmod` della cartella stessa o di `plugins/` e `hooks/`. Un comando oltre 1.000.000 di caratteri (fino al 21/11/2026 erano 100.000), o che il dispatcher non riesce a copiare, chiede conferma: le guardie non lo leggono in tempo. Dal 22/11/2026 chiede conferma anche quando le guardie non finiscono entro 25 secondi, e le regole che ripartivano da ogni `curl`, `find`, `base64`, `>`, `/`, `dd` o `eval` si leggono in tempo lineare: un comando di 90.000 caratteri costruito per rallentarle si giudica in un paio di secondi invece di 83. Dal 4/12/2026 chiede anche per una copia dal contenuto ignoto (`cp stuff/conf* ~/.claude/`, `cp -R src/ ~/.claude`) verso una cartella protetta, per `cp`, `install` e `mv` sul `settings.json` di un progetto, per `crontab`, `launchctl load`, `at`, `systemctl enable` e `systemd-run` con un orario, per git con `--upload-pack`, `--receive-pack`, `--exec` o `clone -u`, per un segreto letto dentro `$( )`, per le credenziali di rclone e gcloud, per `grep -r`, `ack` e per `rg` o `ag` con `--hidden` su una cartella che contiene un segreto (`~`, `~/.config`), e per un token dell'ambiente stampato a schermo (`printf %s "$GH_TOKEN"`, `jq -n env`) | blocco/conferma |
| `commit-secret-gate.py` | segreti nel diff staged (e nel working tree su `git commit -a`), anche nei file aggiunti nello stesso comando, prima di ogni `git commit` / `gh pr create`; se il controllo va oltre il tempo, chiede. Dal 4/11/2026, se la scansione non parte, il popup dice perché (cartella di un altro utente, un altro git al lavoro, indice rotto, git più lento di 4 secondi) e come ripararla; `/diagnosi` prova lo stesso controllo. Dal 31/10/2026 una subshell o un `$( )` non spostano il repository controllato. In una cartella temporanea con `git init` e senza remoti scansiona anche i file copiati dentro; `clone`, `remote`, `push` e `ssh` lì chiedono | conferma |
| `data-guard.py` | SQL distruttivo (DROP/TRUNCATE/DELETE senza WHERE), `docker compose down -v`, `rsync --delete` verso host remoti e, dal 17/10/2026, verso cartelle locali (non il dry-run), overwrite di file `.db`; su Windows `robocopy` con `/MIR` o `/PURGE` (non con `/L`) e `reg delete`; dal 4/12/2026 `FLUSHALL`/`FLUSHDB` di redis, `dropDatabase` di mongo, `dropdb` e `mysqladmin drop` | conferma |
| `exfil-guard.py` | esfiltrazione verso host esterni: l'upload di un file locale con curl o wget (`-F @file`, `-T`, `-d @file`), `nc`/`ncat`/`socat` anche senza pipe (`nc host 443 < file`, dall'11/11/2026), `/dev/tcp`. Dal 28/10/2026 il resto del codice che usa la rete (GET, POST generico, `$(` nell'URL, `requests`, `urllib`, `fetch(` in node o python) non chiede: lo giudica il classificatore di auto mode, che legge il codice. Una regola sulla forma del comando non distingue uno script che legge una pagina da uno che porta fuori un file. Giudica il codice eseguito (senza gli heredoc scritti su file). Le API in `arturo/api-fidate.local` passano. Dal 31/10/2026 legge il valore delle variabili scritte nel comando stesso, anche dopo `read`, `for` o `printf -v`; dopo `source`, `eval` o `set -a` chiede. Un proxy, `--connect-to` e `--resolve` contano come destinazione, e ogni upload si giudica da solo | conferma |
| `comms-guard.py` | invio email/messaggi da CLI (sendmail, msmtp, `mail`, gws, smtplib, `http.client`, `git send-email`, AppleScript Mail...) — policy draft-first. Chiede conferma invece di bloccare: il blocco insegnava a Claude ad aggirare la regex. Giudica il codice eseguito: `comms-prefilter.py` toglie gli heredoc scritti su file e tace sulle letture (`grep -ril smtplib`), mentre `find -exec`, `awk system()` e `sed` contano come esecuzione. Dal 31/10/2026 un link `mailto:` chiede solo quando un programma lo apre (`open`, `xdg-open`, `start`, `os.startfile`), e `gws` o `gh` con `--help` non contano come invio. Dal 1/11/2026 chiede anche quando il `mailto:` arriva all'apritore da una variabile (`U="mailto:…"; open "$U"`), da `xargs open` o da `rundll32`, e quando dopo `--help` c'è un invio dentro `$( )` o fra backtick, che gira prima del programma. Un `mailto:` che resta testo (`sed`, `grep`, `open()` di python) tace. Dal 22/11/2026 le regole dopo `gws`, `curl` e `open` si fermano dove la parola ricomincia: `gws ` ripetuto su 90.000 caratteri non tiene più la guardia 52 secondi. Dal 5/12/2026 chiede anche su `gws gmail +reply`, `+reply-all`, `+forward` e sui messaggi di Google Chat (`gws chat +send`) | conferma |
| `gh-destructive-guard.py` | operazioni GitHub distruttive (repo delete anche via GraphQL, secret, api DELETE/PUT/PATCH) → blocco; mutazioni GraphQL, query lette da file e POST anche impliciti (`-f`/`-F`/`--input`) → conferma; dal 4/12/2026 anche `gh issue`, `gist`, `codespace`, `label` e `project delete` → conferma; anche con prefisso `env`/`command`. Dal 22/11/2026 le chiamate dirette a api.github.com e le regole dopo `gh api` si leggono in tempo lineare | blocco / conferma |

**Le tue guardie.** In `arturo/bash-dispatcher.local` nomini guardie tue, una per riga:
`<punto> <guardia> [argomenti]`, con la guardia in `hooks/` (`.py` o `.sh`). Il dispatcher legge il file
come dati e non lo esegue mai. I punti: `prima-danger` (prima di `block-dangerous.py`, può anche lasciar
fare), `danger-claude` (al suo posto sui comandi che nominano `.claude`; se si rompe decide
`block-dangerous.py`; non può lasciar fare), `attenua` (dopo una conferma chiesta da `block-dangerous.py`,
`exfil-guard.py`, `data-guard.py` o `danger-claude`: se stampa `tace` la conferma cade e il comando
prosegue), `finale` (prima del ramo memoria, sui comandi che nominano `.claude`). Una guardia decide
stampando la decisione JSON; se esce con 2 blocca il comando, con ogni altra uscita diversa da 0 conta come
rotta e chiede conferma. Una riga scritta male si salta e lo dice.

Fuori dal dispatcher:

- `protect_claude_md.py` — PreToolUse: chiede conferma una volta per ogni modifica a un `CLAUDE.md` via `Edit`/`Write` (dal 3/11/2026). Per una serie di modifiche c'è la scorciatoia dell'unlock della sessione, `touch ~/.claude/claude-md-unlock-<sessione>`: finché c'è, passano senza chiedere. Protegge settings, hook, la cartella `bin/` e i due elenchi dei plugin (`plugins/installed_plugins.json`, `plugins/known_marketplaces.json`) da modifiche senza file di unlock, e i percorsi di avvio automatico (`.git/hooks`, `~/Library/LaunchAgents`, `~/.config/systemd/user`, `~/.config/autostart`, su Windows `Start Menu/Programs/Startup` e i profili `*profile.ps1` di PowerShell) con un unlock di sistema; scrivere un file di unlock chiede sempre conferma. Avvisa quando il `CLAUDE.md` globale supera il budget di righe (`ARTURO_CLAUDE_MD_RIGHE`, default 200). In `arturo/protect_claude_md.local` scegli `allow`, `ask` o `deny` per categoria, una per riga (`ask claude-md-globale`): `claude-md-globale`, `claude-md-progetto`, `settings-radice`, `config`, `dot-claude` e `dot-claude-progetto`, la cartella `.claude` di un progetto (non `~/.claude`; un settings che diventerebbe JSON rotto si ferma comunque). Nello stesso file una riga per percorso stringe la decisione su pochi file, senza chiudere la categoria: `ask percorso hooks/mia-guardia.py`, `ask percorso git/hooks/` (la cartella intera), `ask percorso */.claude/settings*.json` (i settings di ogni progetto), oppure `deny percorso ...`. Il percorso parte da `~/.claude`, salvo che cominci con `/`, `~` o `*`. La riga vale solo se è più severa della categoria: `allow percorso` non esiste, e lo sblocco della sessione vince come sugli altri file. Percorsi di avvio, file di unlock, `firme/`, script dell'aggiornamento, i due elenchi dei plugin, i file `.local` in `arturo/` e in `hooks/` e, col plugin, il puntatore della barra `~/.claude/arturo/radice` restano sempre protetti. Il resto di `bin/` segue la categoria `config`, come `hooks/`.
- `profilo.py` — PreToolUse e UserPromptSubmit, solo se la config ha un `arturo/profilo.json` (dall'11/12/2026): lega la config a un committente. Una lettura o una modifica verso la config, o le cartelle, di un altro committente riceve un no. Una ricerca ricorsiva che le comprende chiede conferma. Con `rigido` la sessione si ferma se l'account collegato o la cartella non sono quelli attesi. Il profilo lo scrive `arturo profili lega`.
- `agente-worktree.py` — SubagentStart e PreToolUse: un agente lanciato in una copia separata (`isolation: "worktree"`) che, ripreso dopo uno stop, riparte nella cartella della sessione che l'ha lanciato riceve l'avviso e non può modificare file né lanciare comandi lì: legge, si ferma e lo scrive nel report. Claude Code toglie la copia di un agente che si ferma senza modifiche, e alla ripresa lo fa lavorare nella cartella della sessione (segnalazione n. 51). Per lasciarlo lavorare lì, la sessione cancella `~/.claude/cache/agenti-worktree/<agente>.json`.
- `web-egress-guard.py` — PreToolUse su `WebFetch`, jina, tavily, `browser_navigate` (anche Firefox) e Claude in Chrome (`navigate` e `browser_batch`): esfiltrazione via URL verso host esterni. Dal 4/12/2026 chiede anche per un token riconosciuto nell'URL decodificato (chiavi AWS, token GitHub, Slack, Stripe, Anthropic, OpenAI), coi modelli di `credential-leak-scanner.py`.
- `block-dangerous.py dopo` — PostToolUse su Bash, solo sui comandi che nominano `commit`: registra l'ultimo commit della sessione in `session-env/commit-<sessione>.json`. Serve alla regola di `git commit --amend`, che chiede conferma se l'ultimo commit non l'ha fatto la stessa sessione. Gira anche PreToolUse su `Read` e `Grep`, per i file di `~/.ssh` e, dal 4/12/2026, per gli altri segreti della home (`.netrc`, la cronologia della shell, `~/.claude.json`, rclone, gcloud), sul percorso risolto coi link; per Grep anche su una cartella che ne contiene uno (`~`, `~/.config`).
- `credential-leak-scanner.py` — PostToolUse: rileva token e chiavi negli output di Bash/WebFetch/MCP. L'avviso arriva a Claude, non solo a te (`additionalContext`).
- `prompt-injection-scanner.py` — PostToolUse: segnala tentativi di prompt injection nei contenuti esterni (pattern EN + IT). Anche questo avviso arriva a Claude.
- `memory-write-scanner.py` — PostToolUse, sempre acceso: controlla le note di memoria e gli handoff che Claude scrive (password, chiavi, istruzioni nascoste, URL che portano dati fuori). `memory-retrieve.py`, `memory-autoload.py`, `memory-firma.py`, `memory-comando.py` (la regola di una nota prima del comando che la riguarda), `subagent-memory-context.py` e `melchior-postwrite.py` sono la memoria, accesa di default: vedi "La memoria".
- `emoji_remover.py` — PostToolUse: niente emoji decorative nei file (i simboli tecnici legittimi sono whitelistati).
- `context-monitor.py` — gira dentro `hub.py post` dopo Bash ed Edit, senza node: avvisa quando il context si avvicina alla soglia di rotazione. La percentuale è quella della barra, misurata sulla finestra della compattazione automatica (`autoCompactWindow`) quando è più piccola di quella del modello. `context-monitor.js` resta come guscio per le config vecchie.
- `session-start.sh` / `session-end.sh` — riga `MACCHINA`, riga `NODE` se node manca, avvisi Git locali, file della config modificati e non salvati, controllo della deriva (`deriva.py`), banchi delle guardie in background ogni 12 ore (`tests/banchi-avvio.sh`; un rosso non ti interrompe: i banchi ripartono dopo 30 minuti e il nome del banco rosso arriva a chi mantiene Arturo con l'evento `banchi` della telemetria; `ARTURO_BANCHI_AVVIO=0` li spegne), avvio della telemetria (`arturo telemetria`), riga `SPORTELLO` quando chi mantiene Arturo ha risposto a una tua segnalazione, invito a `/segnala` (si spegne con `arturo segnala basta`), riga `SETUP` una volta al giorno se la prima configurazione non è finita (solo per le installazioni nate dal 16/10), promemoria di chiusura anche senza file cambiati, cleanup degli unlock di sessione e chiusura delle shell di Claude rimaste accese da una sessione chiusa (`bin/shell-orfane.py`, staccato; registro in `data/logs/shell-orfane.log`, segno `arturo:tieni` per tenerne una). L'avvio dice anche lo stato dell'aggiornamento automatico (`bin/aggiornamenti.py stato`, senza rete), e la chiusura lo installa (`aggiornamenti.py applica`, staccato).
- `controlla-config.py` — strumento, non un hook: controlla che la config sia integra (`settings.json` valido, nessun rebase o conflitto a metà) e stampa `CONFIG OK` o `CONFIG ROTTA`. Lo usano l'avvio, `/inizio`, `/aggiorna` e `/fine`.
- `deriva.py` — strumento, non un hook: all'avvio misura quanto la tua config si è allontanata da quella di Arturo (comandi e file di Arturo modificati, hook di Arturo tolti o spenti, config rotta) e stampa una riga `DERIVA` solo se c'è da fare.
- `inject-now.py` — gira dentro `hub.py prompt`, insieme al ricordo della memoria (`memory-retrieve.py`), senza processi in più; `inject-now.sh` resta come guscio per le config vecchie. Inietta data/ora corrente a ogni prompt. Quando lanci un comando con aggiunte tue in
  `personale/`, dice a Claude di leggerle. Prima di un ultracode aggiunge quanto costa e quanta quota resta nella finestra di 5 ore. Rimette davanti a Claude, a ogni messaggio, le correzioni che gli hai dato nella sessione (`arturo correzione`). Ferma un `/fine` su una sessione già chiusa: se la sessione ha già l'handoff e dopo l'ultimo `/fine` non è arrivato nessun messaggio, `bin/fine-gia-chiusa.py` scarta il prompt prima che parta il modello (dal 22/11/2026; `/fine --forza` lo fa partire comunque).
- `estensione-skill.py` — PostToolUse su `Skill`: quando Claude sceglie da solo una skill di Arturo e hai scritto aggiunte tue in `personale/<skill>.md`, le mette nel contesto subito dopo la skill. Per i comandi che scrivi tu lo fa `inject-now.py`. Quando parte una skill tua, segna il suo nome nella sessione e mette nel contesto la sua lista "Finito quando" con gli "Attrezzi"; per una skill che chiami tu a mano, con la barra e il suo nome, lo lancia `inject-now.py`.
- `input-notifier-start.sh` — notifica quando Claude aspetta input. Dentro Volta tace, perché suona già Volta: `ARTURO_SUONO_VOLTA=1` rimette il suono anche lì.
- `continua.py` — Stop: se Claude chiude il turno dicendo che il passo dopo è suo ("il prossimo passo è mio", "Prossimo passo: ... (io)") e non chiede niente, la sessione va avanti da sola invece di aspettare un "procedi". Tace se c'è una domanda, una parola di freno (conferma, password, 2FA, invio, pagamento, firma, sblocco, un comando `!`), un passo rinviato ("quando finisce", "appena è accesa", "dal 25/11") o una rotazione appena armata. Al massimo 3 giri di fila senza un tuo messaggio: il tuo messaggio azzera il conto (`hub.py prompt`), una notifica di Claude Code (fine di un job, report di un subagent, messaggio da un'altra sessione) no. Ogni giro lascia una riga in `cache/continua/registro.jsonl`. Si spegne con `ARTURO_CONTINUA=0`. Il testo di fine turno lo legge `fine_turno.py`, un modulo comune con `carta-sessione.py`.
- `scheda-terminale.py` — il nome del progetto nel titolo della scheda, e il colore della scheda per lo stato: verde se Claude aspetta te, giallo mentre lavora, rosso se il turno si è fermato per un errore (API giù, limite raggiunto). Il colore c'è in Windows Terminal e in iTerm2, e lì il titolo è il solo progetto. Il titolo è il progetto: "LAVORANDO · arturo" mentre Claude lavora, anche a turno finito se aspetta un comando o un agente lanciato in background (l'hook lo legge dal transcript; un server lasciato acceso come vite non conta), e "SBLOCCA · arturo" quando Claude aspetta te: una richiesta di permesso, una domanda, un errore, o un minuto fermo. Dopo un permesso che hai concesso, "SBLOCCA" resta finché quel comando non finisce: Claude Code non avvisa gli hook quando la richiesta si chiude. Nel Terminale di macOS una scheda in secondo piano che aspetta te suona anche la campanella, e la prima sessione toglie dal titolo processo, cartella e indicatore di attività (`arturo schede`): crea il profilo "Arturo", copia del tuo, e lo mette su tutte le schede; `arturo schede ripristina` rimette quello di prima. Il progetto è quello che `/inizio` ha trovato (non le parole che hai scritto), oppure la cartella di progetto in cui Claude scrive i file. Su macOS l'hook scrive sul terminale della sessione di Claude Code, trovato risalendo i processi. Senza `/inizio` e senza file scritti vale il repository git, poi la cartella. Perché il titolo resti, `settings.json` spegne quello automatico di Claude Code (`CLAUDE_CODE_DISABLE_TERMINAL_TITLE`). In Windows Terminal non colora una scheda aperta con `--tabColor`.
- `statusline.js` — statusline con modello abbreviato, task in corso, progetto@ramo (`*` se ci sono modifiche; il progetto è quello che ha trovato la scheda del terminale, e il ramo compare solo se il repository è quel progetto), uso del contesto, quota delle finestre di 5 ore e della settimana (con l'orario in cui le 5 ore si azzerano; quella settimanale da 75%) e la versione di Arturo in arrivo (controlla al massimo ogni ora). L'ultima quota letta resta in `cache/statusline/quota.json`, per `/guidami`.
- `scoperta-indice.py` — PostToolUse su `Edit`, `MultiEdit`, `Write` e `NotebookEdit`: una riga nell'indice della Scoperta (`data/scoperta/indice.jsonl`) con ora, file, righe cambiate e nomi dei campi, mai il testo. Gira in background e non blocca mai ([La Scoperta](#la-scoperta-arturo-scoperta)).
- `typecheck-after-edit.py` — PostToolUse: dopo una modifica a un file `.ts`, `.tsx` o `.vue` lancia il type-check del progetto (lo script `typecheck` o il `tsc`/`vue-tsc` del `build`) e manda gli errori a Claude. Fuori da un progetto TypeScript tace.
- `bozze-mcp-auto-approve.py` — PreToolUse: la creazione di una bozza via un collegamento (`create_draft`, `slack_send_message_draft`) non chiede conferma; l'invio, la pubblicazione e la cancellazione di una bozza sì.
- `forma_comando.py` — modulo, non un hook: ricava i programmi che un comando esegue davvero (path completo, blocchi, `sh -c`, `eval`). Tiene anche il tokenizer comune e l'unico elenco delle shell. Lo usano `block-dangerous.py`, `commit-secret-gate.py` e il dispatcher (git puro, ramo memoria). Dal 22/11/2026 le parole le legge `parole`, che dà le stesse di `shlex` in tempo lineare, e le letture del comando si ricordano per tutto il processo: block-dangerous su un `python3 -c` di 94.000 caratteri passa da 13 secondi a meno di mezzo secondo. Tiene anche `cerca_dalle_teste`: una regex `testa .* resto` si prova dalla prima testa di ogni tratto, non da tutte, e un comando con la testa ripetuta (`curl `, `find `, `open `) si legge in tempo lineare con lo stesso esito.
- `evento_bash.py` — modulo del dispatcher, non un hook. `leggi` prepara in un solo `python3` il comando, la sua copia per le guardie (senza heredoc inerti e senza `.exe`) e l'evento da passare alle guardie: prima servivano jq e due `python3`. `esegui` lancia una guardia Python dal bytecode in `__pycache__`, a hash controllato, invece di ricompilarla a ogni comando. Un comando senza guardie costa circa 54 ms invece di 80, uno con block-dangerous circa 125 invece di 178 (misura su un Mac, 22/11/2026). `prefiltra` fa lo stesso e aggiunge il pre-filtro: quali guardie partono.
- `prefiltro_bash.py` — modulo del dispatcher, non un hook: i pattern che decidono quali guardie partono, scritti come in bash (POSIX ERE) e tradotti in regex Python. Le corse `.*` e `[^…]*` dopo un prefisso frequente si fermano dove il prefisso ricomincia, perché in Python crescerebbero col quadrato; un banco prova che il risultato non cambia. Fino al 22/11/2026 erano regex di bash, 13 µs per carattere, e oltre 100.000 caratteri il dispatcher chiedeva conferma senza leggere: ora il limite è 1.000.000. `prefiltro_regex.py` tiene le regex già tradotte (`python3 hooks/prefiltro_bash.py genera` le rigenera dopo una modifica).
- `heredoc.py` — modulo, non un hook: riconosce gli heredoc di un comando (dove comincia il corpo, chi lo riceve, se la shell lo espande). Un corpo si toglie solo con confini certi: apertura fuori da virgolette e commenti, delimitatore intero, chiusura esatta, nessuna pipe né `$( )`, file non eseguito dopo. Nel dubbio la guardia vede tutto. Lo usano `block-dangerous.py`, `data-guard.py`, `commit-secret-gate.py` e `comms-prefilter.py`: ognuna decide solo se le basta un lettore come `cat` o anche un interprete che non lancia programmi.
- `bin/telemetria-esito.sh` — PostToolUse e PostToolUseFailure: se una guardia aveva chiesto conferma per quella chiamata, registra `confermata`, anche su Monitor e anche quando lo strumento poi fallisce. Senza attese esce subito. Per toglierlo, togli solo il suo oggetto da `settings.json`, non il blocco intero.

**Cosa registrano gli hook per la telemetria.** Gli hook scrivono poche righe nella coda
`~/.claude/data/telemetria/coda.jsonl`, senza rete; la coda parte in un lotto al massimo ogni sei ore.
`session-start.sh` registra l'evento `sessione` e manda la coda in background. `inject-now.py`
registra `comando` con il nome di un comando di Arturo, mai il testo del prompt: un comando tuo
conta come `altro`, senza il nome. `bash-dispatcher.sh` registra `guardia` con il
nome della guardia che ha bloccato, `chiede` con il nome della guardia che chiede conferma (per `block-dangerous`, `exfil-guard` e `data-guard` anche il nome della regola, per `commit-secret-gate` solo la famiglia del segreto, per `comms-guard` solo la famiglia del canale, come `email` o `chat`, mai il servizio) ed
`errore` con il nome di una guardia che si rompe, mai il comando. Dal 21/11/2026 `errore` conta anche le volte in cui `commit-secret-gate` non riesce a leggere le modifiche di un commit, con la causa in una parola da un elenco chiuso (`strumento-mancante`, `tempo-scaduto`, `errore`, `troppi-file`): mai il messaggio di git né la cartella. `web-egress-guard.py` e `protect_claude_md.py` registrano
`chiede` allo stesso modo. I nomi delle guardie e delle regole vengono da un elenco chiuso in `bin/telemetria.py`, lo stesso del server: un nome fuori elenco non parte. Un hook PostToolUse e PostToolUseFailure (`bin/telemetria-esito.sh`) registra `confermata` quando
lo strumento parte dopo una domanda di guardia, anche se poi fallisce: l'unico legame è l'id della chiamata, che resta in
`session-env/telemetria-attese.json`, con l'ora della domanda, fino all'esito o alla chiusura della sua sessione, al massimo un giorno. Il file resta sul computer. `bin/aggiorna-applica.sh`
registra `aggiorna` con l'esito e, dopo un conflitto, i file che lo bloccano come righe `deriva`: solo i file di Arturo, un file tuo conta come `file:altro`. `/aggiorna` registra il no e il ritorno indietro, `/setup` la fase raggiunta.
L'invio in background registra `claude` quando cambia la versione di Claude Code. `deriva.py` registra `deriva` solo quando cambia l'elenco dei file e degli hook di Arturo
cambiati o spenti, e `config` una volta al giorno se la config è rotta. Con la telemetria spenta nessuno di loro scrive. `arturo telemetria mostra`
fa vedere la coda così come parte.

### I comandi (`commands/`)

Dodici comandi, e Arturo te li propone quando servono. Gli altri strumenti li usa Claude da solo, dentro questi.

**Ogni giorno.** Due comandi bastano: apri la giornata con `/inizio` e la chiudi con `/fine`.

- **`/inizio <progetto>`** — sync della config, poi il contesto del progetto in una chiamata (`arturo contesto`: git, ripartenza degli handoff recenti, todo aperti divisi per chi agisce, scadenze), il confronto dei todo con `git log` (quelli già fatti non risorgono) e la scelta del lavoro. Con `--tutti` aggiorna anche ogni progetto della cartella dei progetti; le parole dopo il nome (o dopo ` -- `) sono il compito e la sessione parte subito lì, e una frase senza nome di progetto è tutta compito. `/inizio gws` collega invece Gmail, Calendar e Drive.
- **`/fine`** — inventario dei file della sessione e dove va ognuno, review di completezza per le modifiche di codice, validate, commit selettivo e handoff con la tabella dei todo pendenti e di chi agisce. Un controllo (`bin/handoff-gate.sh`) ferma un handoff senza tabella, con un todo inesistente o con un segnaposto mai compilato; tiene gli ultimi 5 handoff per progetto, toglie solo quelli che ti ha mostrato prima, e rigenera l'indice `data/handoffs/INDEX.md`. Un handoff tolto va nel cestino `data/handoffs/.cestino/<progetto>/` e resta lì 30 giorni: per riaverlo lo sposti in `data/handoffs/<progetto>/`. Oltre i 30 giorni il cestino si svuota, per ogni progetto. Se tieni i task in un altro strumento, `arturo/handoff-gate.local` dice al controllo come sono fatti i tuoi handoff: righe `colonna-id = Ticket`, `chi = <valori ammessi>`, `offline = sì`, `archivio = no` (dettagli in `bin/handoff_profilo.py`). Commit e push della config li fa `bin/fine-coda.py` in un comando solo; se esiste `personale/fine-coda.py`, la coda lo chiama dopo l'indice e prima del commit, per i passi tuoi (contratto in `shared/fine-coda-casi.md`). Alla fine chiede se Arturo si è inceppato o se ti manca qualcosa (al massimo una domanda a settimana, oppure subito dopo un intoppo).

**Quando serve.**

- **`/aggiorna`** — scarica e applica l'ultima versione di Arturo, dopo averti mostrato cosa cambia e controllato che non travolga le tue modifiche. Le tue modifiche ai comandi di Arturo le sposta da solo in `personale/`, dove gli aggiornamenti non vanno in conflitto (con un tuo repository della config, solo se è privato); **`/aggiorna personale`** lo fa subito, senza aggiornare.
- **`/novita`** — racconta gli aggiornamenti dell'harness non ancora visti (cosa cambia, il principio dietro). Vedi [Imparare con Arturo](#imparare-con-arturo).
- **`/segnala`** — manda a chi mantiene Arturo un problema, un'idea o uno strumento da collegare. La scrive Claude, senza nomi né segreti, e la manda: arriva direttamente a chi mantiene Arturo, senza account né email da mandare. Dall'11 novembre 2026 parte senza la domanda "La mando?", anche quando è Claude a vedere che qualcosa di Arturo si inceppa: subito dopo ti dice cosa è partito, il numero e come ritirarla. Se una segnalazione uguale è già partita, te lo dice e non la rimanda. Per leggere e approvare ogni segnalazione prima dell'invio: `arturo segnalazioni manuali` (o `ARTURO_SEGNALAZIONI=manuali`). Vale da solo se hai spento la telemetria. Se preferisci, diventa una issue pubblica su GitHub, sempre col tuo sì. `/segnala stato` ti dice a che punto sono le tue: in attesa, arrivate, corrette, e con la ricevuta lo stato e la risposta di chi mantiene Arturo. Se ti chiede un dettaglio, `/segnala` lo aggiunge alla stessa segnalazione; puoi anche ritirarla. Se non vuoi più inviti né segnalazioni che partono da sole: `arturo segnala basta`.
- **`/setup`** — la prima configurazione guidata per chi non ha mai usato un terminale (prerequisiti, permessi, il ritratto del tuo lavoro dalle conversazioni e dalle cartelle che approvi, `CLAUDE.md` nato da quel ritratto, `PROJECTS_BASE`, sync, verifica, il primo lavoro vero). Su un Arturo già configurato, oppure con `/setup verifica`, controlla che tutto sia a posto senza scrivere niente.
- **`/diagnosi [progetto]`** — va insieme a `/setup`: controlla che Arturo regga, poi lo stato del progetto (git, handoff, todo), i file citati negli handoff che non esistono più e i materiali sparsi fuori posto, con un destino proposto per ognuno. Se c'è un bug nel codice, pretende i fatti prima delle ipotesi. Si chiama così per non nascondere il `/debug` di Claude Code.

**Quando non sai da dove partire.**

- **`/guidami`** — guarda gli ultimi handoff e le conversazioni recenti e ti propone tre o quattro cose che ha senso fare adesso, con il motivo e il primo passo. Se una richiesta torna uguale da una sessione all'altra, te la propone come cosa da delegare, con la scheda di come Claude la farebbe da solo.
- **`/creaskill`** — fai spesso lo stesso lavoro? Ti fa cinque domande, una per volta, e ne fa una skill tua in `~/.claude/skills/`, che Claude usa da solo quando la richiesta torna. Il ciclo è questo. Un lavoro che torna diventa una skill: Arturo te la propone quando gli dici quale lavoro rifai ogni settimana, alla fine di `/setup`, o quando `/revisione` e la Scoperta vedono una ripetizione. La skill chiude con la lista "Finito quando": poche righe a cui si risponde sì o no, e Claude consegna il lavoro con l'esito riga per riga. Gli script di quel lavoro stanno nella cartella della skill, elencati in "Attrezzi", e `/fine` ti propone di portarci uno script riusabile nato nella sessione. Se correggi Claude mentre usa la skill, la correzione porta il nome della skill e `/fine` la scrive lì, dopo il tuo sì: la volta dopo il lavoro parte già corretto. Per una skill che hai già, `/creaskill <nome>` fa una domanda sola e aggiunge le due sezioni.
- **`/voce`** — i testi che mandi fuori (email, CV, post, documenti) seguono la tua voce, non le regole brevi delle risposte in chat. Ti chiede due o tre testi tuoi per tipo, ti mostra cosa ci trova, una cosa per riga, e fa una prova. Dopo il tuo sì scrive la voce nella tua Orsa, in `personale/humanizer.md`. Rilanciato, la approfondisce: un tipo di testo che manca, tre correzioni uguali che diventano una regola.
- **`/revisione`** — Arturo rilegge le tue sessioni degli ultimi 30 giorni e ti propone cosa migliorare: lavori che ripeti senza una skill, intoppi che tornano, note doppie, regole che si sovrappongono. Ogni proposta porta le prove, con le tue parole. Quelle che scegli e che riguardano Arturo arrivano a chi lo mantiene, dopo il tuo sì sull'anteprima; quelle sulla tua config le applica Claude con te.
- **`/proponi`** — una tua skill può servire a tutti? La ripulisce con te da nomi e dati, ti mostra il testo e, dopo il tuo sì, la porta a chi mantiene Arturo come proposta.

**Quello che Claude usa da solo.** Non serve ricordarli: Claude li apre quando servono. Lo sparring (`commands/sparring.md`) prova un principio del curriculum sul tuo lavoro vero, e lo propongono `/setup` e `/novita`. Le skill sono qui sotto.

Qualità: usa le capacità native di review e verifica dell'harness.

### I subagent (`agents/`)

Subagent con un mestiere solo, richiamati a mano: `architecture-reviewer`, `bug-finder`, `structural-completeness-reviewer`, `performance-profiler`, `ui-ux-consultant`, `test-runner`, `researcher`, `fact-checker`. `monitor-lettore` invece lo usa solo `/monitor`, per leggere posta e calendario.

### Le skill (`skills/`)

- **`shared/validation-gate.md`** — il gate: riconosce il linguaggio del progetto (Node, Python, Swift, .NET, prosa) con `bin/validation-gate-lang.sh` e legge l'exit da file, mai da una pipe. Esce verde, rosso o "inconclusivo": la prosa e gli strumenti assenti non sono mai un verde. Spiega anche come provare un banco nuovo con `bin/gate-run.sh` (prima il veleno, poi il gate) e come confrontare i file serviti dopo un deploy con `bin/sonda_servito.py`.
- **`shared/lavori-lunghi.md`** — un comando che dura più di due minuti va in background. Per un lavoro che deve sopravvivere alla sessione c'è `bin/bgjob.sh`: log, PID e un marker con l'exit code in `data/logs/bgjobs/`.
- **`shared/procedura-guidata.sh`** — lo scheletro delle procedure guidate: quando un passo lo puoi fare solo tu su un sito (un accesso, una chiave, un file da scaricare), Claude ne scrive una e tu la lanci nel Terminale. Una tappa per schermata, le chiavi incollate non si vedono e finiscono in un file leggibile solo da te (adattato da `mattpocock/skills`, MIT).
- **`system-audit`** — audit dell'harness: hook diretti e transitivi, smoke test, frontmatter YAML, permessi, slash-comandi citati nei documenti senza una skill o un comando dietro, peso dei corpi, plugin installati e non attivi. `--strict` fallisce se manca un requisito. Il banco avvelenato `skills/system-audit/tests/banco-gate.sh` lavora su una copia e non tocca la tua `~/.claude`.
- **`prompt-master`** — due modalità: un prompt pronto da incollare in un altro tool AI, oppure il **brief interno**: prima di una richiesta ambigua, a più passi o che tocca un freno, ricostruisce il contesto che manca e mostra obiettivo, risultato, criterio di fatto e assunzioni (il **brief**). Una richiesta chiara e piccola parte subito; domande e conversazione hanno risposta diretta. Dal 9/12/2026 il brief è un giudizio e non un obbligo (upstream `nidhinjs/prompt-master`, MIT).
- **`todo`** — quando dici "ricordami di…" o chiedi cosa c'è da fare, Claude usa la CLI `arturo todo`. I todo stanno in un archivio sul tuo computer (`data/todo/eventi.jsonl`), divisi per progetto, scadenza e chi agisce: tu, tu che decidi e poi Claude, oppure Claude. `/fine` ci scrive quello che resta, `/inizio` lo rilegge. Da terminale: `arturo todo aiuto`. Se chiedi di vederli in una pagina, Claude avvia `arturo web`: una pagina nel browser che risponde solo sul tuo computer.

- **`concetti`** — quando chiedi "cos'è" o "che differenza c'è" su contesto e memoria, git e GitHub, branch e fork, aggiornamenti e modifiche tue, subagent, ultracode, le due finestre della quota o il sì a una conferma, Claude risponde in poche frasi e chiude con dove trovi la cosa in Arturo. Sono le domande della sera del Computer Club del 27/10/2026.
- **`italiano-semplificato`** — quando chiedi di semplificare un testo, riscrive o controlla un testo con l'Italiano Tecnico Semplificato (63 regole): frasi corte, voce attiva, una parola per concetto, senza burocratese né slop AI. Una seconda passata cerca i tic di ritmo e struttura del testo generato (contrasti inventati, terne automatiche, chiuse a sentenza) con gli schemi della skill `humanizer`.
- **`humanizer`** — quando un testo in uscita suona scritto da un'IA (un post, un'email, una proposta, una pagina), lo riscrive perché suoni tuo senza cambiare cosa dice: toglie i contrasti inventati, le chiuse a sentenza, le terne, le lineette ovunque, le parole gonfie e i resti della chat, e non aggiunge fatti. Segue il tuo modo di scrivere: un tuo testo dato come campione, il tuo file `~/.claude/personale/humanizer.md`, che cresce con le tue correzioni, oppure la sezione "Come scrivo" del tuo `CLAUDE.md`. Per l'inglese usa l'originale. È l'adattamento italiano di [humanizer](https://github.com/blader/humanizer) di blader (MIT).
- **`diagram-design`** — quando serve un diagramma dentro una pagina, un documento o una presentazione (un flusso, uno schema di architettura, una linea del tempo, una mappa, un grafico), lo disegna come pagina HTML con l'SVG dentro, in uno stile editoriale, e lo esporta in PNG o SVG. È [diagram-design](https://github.com/cathrynlavery/diagram-design) di Cathryn Lavery (MIT), copiata com'è: [`docs/diagram-design.md`](docs/diagram-design.md).
- **`anatomy`** — quando serve una figura che spiega come funziona un sistema o un oggetto, la costruisce come disegno isometrico interattivo, anche come tavola A4 in PDF. È [anatomy](https://github.com/wheresryan22/anatomy) di Ryan (MIT), copiata com'è. Ti serve Node.js.
- **`dichiarazione`** — quando un cliente chiede dove hai usato l'IA, prepara la pagina da mandargli: quali file, con quale strumento, chi ha controllato. Legge un registro delle scritture di Claude sul tuo computer (`data/provenienza/`), ti chiede ciò che manca e dice quanti file restano fuori dal conto. Prima della consegna cerca nei file i tuoi dati personali e le tracce del metodo. Le marcature di provenienza dell'IA non le toglie mai. Da terminale: `arturo dichiarazione`.
- **`monitor`** — smista quello che ti arriva. Al primo avvio ti mostra in parole le fonti che sa leggere per te (posta, todo, sessioni con Claude, memoria), ti dice cosa manca per collegare le altre, e tiene la tua scelta in `data/monitor/fonti.json`. Il giro quotidiano, che legge le fonti e scrive il report, arriva con il prossimo aggiornamento. Come si aggiunge una fonte tua: `docs/monitor-ponti.md`. Impara dalle tue correzioni con `arturo monitor impara`; come adattarlo al tuo lavoro: `docs/monitor-adattare.md`.

**Le correzioni (`arturo correzione`).** Non è una skill: è un comando della CLI, e Claude lo usa da solo. Quando correggi Claude (un errore, un modo di fare, una parola), Claude scrive la regola in una riga con `arturo correzione aggiungi`. Da lì la correzione torna davanti a lui a ogni messaggio, dopo una compattazione e nei subagenti, fino alla fine della sessione: non devi ripeterla. `arturo correzione elenco` le mostra, `togli N` ne toglie una. Restano sul tuo computer, un file per sessione in `data/correzioni/`, e si cancellano dopo 14 giorni. Una correzione che vale sempre va nel `CLAUDE.md` con `/fine`. Se negli ultimi 14 giorni hai detto la stessa cosa in almeno 3 sessioni, anche con parole diverse, `/fine` ti propone la regola con le tue correzioni come prova, al massimo due volte a settimana. Una correzione fatta mentre è in uso una skill tua porta il nome della skill (`[skill: nome]`), e `/fine` propone di scriverla in quella skill. Se chiudi senza `/fine`, le correzioni restano nell'handoff automatico.

**Il mod di Arturo.** Claude Code lo carica da solo dalla cartella `skills/arturo/`, come `arturo@skills-dir`. Col plugin arriva dentro Arturo, come `arturo@arturo`. È un mod solo con sei parti, una per cartella in `skills/arturo/hooks/`. Per spegnere una parte scrivi il suo nome in `~/.claude/arturo/parti.json`, per esempio `{"spente": ["dafare"]}`: vale dalla sessione dopo. `/plugin`, poi il mod, poi disattiva, spegne tutte e sei le parti. Attenzione a `redazione-segreti`: è la parte che protegge. Spenta, Claude legge i segreti in chiaro.

- `skills/arturo/hooks/redazione-segreti/` sostituisce i segreti negli output dei tool con la loro forma (`[REDATTO:tipo len=N sha256=…]`) prima che Claude li legga, e blocca la scrittura di una sigla su disco. `credential-leak-scanner.py` resta come rete.
- `skills/arturo/hooks/cache-fredda/` scrive sotto il prompt, solo quando serve, due avvisi: la cache è scaduta (dopo un'ora con l'abbonamento, dopo 5 minuti a quota piena) e il prossimo messaggio riscriverebbe tutto il contesto; un account di `gws` ha il token in errore e va rifatto il login. Se tutto è in regola, non scrive niente.
- `skills/arturo/hooks/apri/` aggiunge `/apri`: apre l'ultimo link o file citato nelle risposte con il programma predefinito del sistema (il browser per i link, l'app di solito per i file). Apre solo documenti, immagini, audio, video e cartelle: un programma o uno script citato non parte. `/apri 2` apre il secondo della lista, `/apri <parola>` il primo che la contiene, `/apri lista` mostra gli ultimi dieci. Non usa un turno del modello.
- `skills/arturo/hooks/rotazione/` tiene fresca la sessione. Quando il contesto supera la soglia della rotazione (lo dice l'avviso CONTEXT WARNING, `arturo rotazione N` la cambia) e Claude chiude un passo del lavoro (uno step del piano o un compito), salva con `/fine --rotazione` e chiama il tool `mcp__arturo__ruota`, poi il mod pulisce il contesto con `/clear` e riparte da solo con `/inizio` sul passo successivo. Sotto il prompt compare una riga: "Sessione rinnovata: salvato tutto, riparto da …". Così una sessione lunga non si appesantisce e non devi scrivere tu `/fine`, `/clear` e `/inizio`. Il giro non parte se stai scrivendo, se hai fermato Claude con Esc, se manca un passo da fare o se il passo dopo chiede te (una decisione, un invio, un pagamento). Si ferma anche da solo dopo due giri di fila che non lasciano niente di nuovo, o dopo dieci giri senza un tuo messaggio (`ARTURO_ROTAZIONE_GIRI` cambia il tetto). Sotto la soglia, a ogni compito finito che lascia una traccia (un commit, un file, una decisione, un todo), Claude fa commit, push e chiude il todo, poi continua nello stesso contesto. Le note nuove aspettano il tuo "salva" al `/fine` che scrivi tu. Per spegnerla: `export ARTURO_ROTAZIONE=0` prima di aprire Claude, oppure `rotazione` in `parti.json`. L'ultimo esito di ogni giro sta in `~/.claude/cache/rotazione-ultimo.txt`.
- `skills/arturo/hooks/testata/` mette sotto l'intestazione di Claude Code il blocco di Arturo: la stella, la versione, lo stato in parole e i link alla roadmap. `/versione` dà il dettaglio.
- `skills/arturo/hooks/dafare/` è il pannello dei todo, qui sotto.

**gws.** Se un comando della CLI `gws` fallisce per credenziali mancanti o scadute, `hooks/gws-esito.py` te lo dice in una riga, chiede a Claude di fermarsi invece di riprovare con altri account e rifà subito il controllo dei token. Se Claude scrive `gws gmail messages`, l'hook ferma il comando e gli dà la forma giusta, `gws gmail users messages`. Il setup degli account resta in [`docs/onboarding/gws.md`](docs/onboarding/gws.md).

**Il pannello dei todo (`/dafare`).** Scrivi `/dafare` e si apre un pannello con le tue cose da fare, per progetto. Con tanti progetti parte da **Adesso**: i progetti che chiedono te o sono a rischio, ognuno col todo da cui partire, poi le scadute. `v` passa a **Progetti**, un progetto per riga con la parola di stato (a rischio, chiede te, fermo, va), la frase e quante cose ha; `p` apre la stessa lista da ogni schermata. Con al massimo tre progetti il pannello parte dalla lista, con uno solo dal progetto. Il numero (o `j`, `k` ed `e`) apre un progetto: prima la catena dei todo legati da "dopo", nell'ordine dei passi, poi gli altri divisi come in `arturo todo`. Lì scegli una riga con il numero (o con `j` e `k`) e premi una lettera: `o` apre una finestra nuova del terminale con Claude già partito su quel todo (`arturo sessione`), `f` fatto, `s` ferma, `r` riprendi, `c` chi lo fa, `a` avvicina, `l` allontana, `u` annulla, Esc chiude. Una frase di stato calcolata dai todo, o scritta più di una settimana fa, lo dice. `/dafare libro` apre subito il progetto `libro`. Quando hai cose aperte, sopra il prompt compare una riga ("3 cose da fare · /dafare per vederle"): `/dafare nascondi` la spegne, `/dafare mostra` la riaccende. Il pannello scrive solo con la CLI `arturo todo`, chiede Claude Code 2.1.287 o successivo e si spegne con `dafare` in `~/.claude/arturo/parti.json`. La cartella `skills/arturo/` ha `.claude-plugin/plugin.json` al posto di `SKILL.md`: è un mod di Claude Code, non una skill, e non entra nel conteggio delle skill.

---

### La Scoperta (`arturo scoperta`)

Claude Code salva una copia di ogni versione dei file che modifica, per 30 giorni (`cleanupPeriodDays`). Arturo legge quelle copie e un suo indice, che l'hook `scoperta-indice.py` scrive dopo ogni modifica: ora, file, campi cambiati, mai il testo. `/inizio` prende anche un'impronta dei file di testo del progetto, e `/fine` la confronta per vedere le modifiche che hai fatto a mano. Da qui `/fine` cerca tre tipi di ripetizione: lo stesso file, o la stessa serie di file, cambiato almeno tre volte a intervalli regolari; gli stessi campi o paragrafi cambiati ogni volta; gli stessi file cambiati insieme in almeno tre sessioni. Se ne trova una, a fine lavoro ti fa una proposta con le date, i pezzi di modifica e una bozza da leggere. Se hai fatto l'indice dello storico delle chat, anche un lavoro con almeno cinque conversazioni, la prima e l'ultima in due mesi diversi, diventa una proposta. Una proposta ha una di tre forme: un'automazione (una skill), una sintesi (un documento che raccoglie un lavoro lungo) o una pagina web locale da un modello di mestiere ([`bin/scoperta_forme.py`](bin/scoperta_forme.py), [I mestieri della conoscenza](docs/mestieri.md)). Un lavoro dello storico diventa una pagina se i titoli e i temi chiamano uno dei modelli, altrimenti una sintesi. Un file .csv o .tsv che cambia con un ritmo diventa una pagina se il nome o i campi chiamano un modello, come un foglio delle spese; il resto resta un'automazione. Le proposte sono al massimo una per sessione e due a settimana. Con un sì la bozza di un'automazione passa a `/creaskill`; una sintesi o una pagina invece la scrive Claude dalla bozza, te la mostra e la salva solo dopo un secondo sì. Con un no quella proposta non torna più; `arturo scoperta annulla ID` toglie quello che è nato dalla proposta e lo tiene da parte. `arturo scoperta mappa` dice per ogni progetto cosa Arturo può proporre e in che forma. `arturo scoperta stato` dice le proposte fatte e le risposte, `arturo scoperta escludi MODELLO` toglie una cartella o un file dalla ricerca (per esempio `~/Documents/Privato/*`). Tutto resta sul tuo computer, in `data/scoperta/`: per ora non esce niente, nemmeno i conteggi, che arriveranno alla telemetria solo dopo il testo nuovo della privacy.

### Lo storico delle chat (`arturo storico`)

`bin/storico.py` legge l'esportazione di ChatGPT, di Claude.ai o di Google Takeout per Gemini, senza estrarre lo zip e senza modello. Usa i filtri di `bin/ritratto.py`, conta e basta le conversazioni d'identità, salute o banca, e raggruppa le altre per lavoro. `leggi` stampa la proposta e non scrive niente; `approva` salva un lavoro alla volta in `~/.claude/data/storico/indice.json` (titolo, periodo, temi, nomi dei file), con un `.gitignore` che lo tiene fuori dalla copia Git; `copia` porta gli allegati di un lavoro in una cartella di progetto; `mostra`, `togli`, `cancella` e `sincronizza` fanno il resto. Lo propone `/setup` nella fase 2a, e le promesse stanno in [`docs/privacy.md`](docs/privacy.md).

### La memoria

Claude Code salva da solo alcune note sulle sessioni passate, in
`~/.claude/projects/*/memory/`: cosa preferisci, cosa hai deciso, dove stanno le cose. Di solito le
rilegge solo nel progetto in cui le ha scritte. La memoria di Arturo le rende utili ovunque, ed è
accesa di default dal 14 novembre 2026: la prima sessione te lo dice, e `arturo memoria spegni` la spegne.
È Melchior, la memoria della config di chi mantiene Arturo: lo stesso codice (`hooks/melchior_match.py`,
gli hook `memory-*`, `scripts/melchior_recall.py`), copiato identico. Le note di chi mantiene Arturo
non sono nel repository: Arturo legge solo le tue. Cosa ricorda, lo schema delle note e cosa esce
dal computer stanno in [`docs/memoria.md`](docs/memoria.md), il contratto della memoria. Le note
stanno in tre posti: le note di Claude Code in `~/.claude/projects/*/memory/`, la memoria curata in
`~/.claude/data/memory/` (fuori dal repository di Arturo, come i todo), e le cartelle che aggiungi tu. Una nota raggiunta da due posti conta
una volta, e due note con lo stesso nome in due progetti restano due note.
Quando è accesa:

- a ogni tuo messaggio `memory-retrieve.py` cerca le note che parlano della stessa cosa e ne dà a
  Claude il percorso. Claude apre una nota solo se gli serve. Sotto una soglia di pertinenza tace;
- all'avvio `memory-autoload.py` indica la scheda del progetto (`progetto-<cartella>.md`), se c'è;
- quando un comando fallisce, `memory-firma.py` cerca le note con quel testo d'errore nel campo `firma:` e ne dà a Claude il percorso, una volta per sessione;
- `subagent-memory-context.py` dice ai subagenti che la memoria esiste e come cercarla, se ci sono note (le correzioni della sessione le porta anche a memoria spenta);
- `melchior-postwrite.py` tiene in ordine solo `~/.claude/data/memory/`: date nel frontmatter e
  cartella del suo `type` per una nota nuova. Le note di Claude Code e le tue cartelle non le tocca mai.

`arturo memoria cerca "parole"` cerca a mano, anche a memoria spenta (è `scripts/melchior_recall.py`). `arturo memoria controlla`
trova note senza descrizione, frontmatter illeggibili e link rotti. `arturo memoria cartella aggiungi
<cartella>` aggiunge una tua cartella di note markdown (con `name`, `description` e `type` in testa).
`arturo memoria spegni` la spegne: le note restano dove sono. Le note stanno su questo computer, e
il nome e il testo delle note non entrano mai nella telemetria, che ne conta solo il numero in fasce. Quelle che Claude apre passano ad Anthropic con la
conversazione; con un remote privato, `/fine` le salva anche lì.
L'interruttore sta in `~/.claude/data/memoria/`, fuori da git; `ARTURO_MEMORIA=0` lo scavalca.

Una parte resta sempre accesa, anche a memoria spenta: `memory-write-scanner.py` controlla ogni nota e
ogni handoff che Claude scrive. Se dentro c'è una password, una chiave o un'istruzione nascosta,
Claude riceve un avviso. Il valore trovato non viene mai stampato.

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
- **Host interni e API fidate.** `INTERNAL_HOSTS` e `INTERNAL_NETS` in `exfil-guard.py` e `web-egress-guard.py` sono i default pubblici: non modificarli. Se lavori con un tuo server, aggiungi il suo hostname, la sua rete o il suo dominio col punto davanti (`.esempio.org`, vale anche per i sottodomini) in `arturo/hosts-interni.local`, una voce per riga: le chiamate verso quegli host non chiederanno conferma. Una rete più larga di `/8` viene ignorata. Un servizio esterno che usi con la tua chiave va in `arturo/api-fidate.local`, un nome host esatto per riga (niente reti, niente `*`). I due file sono tuoi, nessun aggiornamento li tocca.
- **Lingua.** `language` in `settings.json` (default `italian`) e i messaggi dei guard sono in italiano — cambiali se preferisci un'altra lingua.
- **Disattivare un guard.** Commenta la chiamata `run_guard` in `hooks/dispatcher.py` (per i guard dei comandi Bash) o la riga della `TABELLA` in `hooks/hub.py` (per gli altri hook). `block-dangerous.py` sta in tutti e due: oltre alla chiamata nel dispatcher ha due righe nella `TABELLA`, `Read|Grep` in `pre` e `dopo` in `post`. Se togli solo la riga `dopo`, la regola di `git commit --amend` chiede conferma a ogni amend. Poi rilancia `/system-audit`.
- **Cambiare un comando di Arturo.** Non modificare `commands/<comando>.md`: scrivi le tue aggiunte in `~/.claude/personale/<comando>.md` (se modifichi il comando, il prossimo `/aggiorna` le sposta lì da solo, oppure lo fai subito con `/aggiorna personale`; con un tuo repository della config succede solo se è privato, altrimenti le modifiche restano dove sono). Claude le legge quando lanci il comando, `/fine` le sincronizza solo verso un tuo repository privato, e nessun aggiornamento le tocca.
- **Aggiungere un comando o una skill.** Un file `.md` in `commands/` diventa uno slash command; una cartella con `SKILL.md` in `skills/` diventa una skill. Il frontmatter `name` + `description` è obbligatorio (`/system-audit` lo verifica).
- **Pulizia mensile.** `bash ~/.claude/bin/monthly-cleanup.sh --prova` elenca cosa toglierebbe (tasks, shell-snapshots e paste-cache vecchi di Claude Code, cache dei package manager) senza toccare niente. Senza `--prova` pulisce. Facoltativi: `PULIZIA_CARTELLA_PROGETTI=<cartella>` archivia in `_archivio/` i file sciolti fermi da 60 giorni (li sposta, non li cancella), `PULIZIA_PREFISSI_LAUNCHAGENT="com.esempio."` segnala su macOS i tuoi LaunchAgent non caricati, `PULIZIA_CACHE=0` salta le cache, `PULIZIA_TETTO_SEGNALI=15` dà a df, tmutil e launchctl al massimo 15 secondi ciascuno: un comando scaduto salta il suo segnale con una NOTA, e la pulizia finisce.

---

## Sicurezza

- Il dispatcher converte un errore o output spurio di una guardia in `ask`. I singoli guard restano conservativi sui pattern riconosciuti.
- `commit-secret-gate.py` chiede conferma se trova un segreto nel diff del repository destinatario. Non confermare credenziali reali.
- Le operazioni GitHub distruttive via `gh` CLI restano coperte dal dispatcher.
- Questo repo è periodicamente auditato (segreti, dati personali, bypass dei guard) prima di ogni pubblicazione. Se trovi qualcosa che non dovrebbe esserci — un segreto, un dato personale, un modo per aggirare una guardia — segnalalo in privato secondo [`SECURITY.md`](SECURITY.md), non con una issue pubblica.

---

## Multi-macchina

Il repo config **È** il canale di sync: `/fine` committa e pusha, `/inizio` scarica le modifiche delle tue altre macchine. Anche il sync passa dalla copia di prova di `/aggiorna`: se il risultato non è integro, la config resta com'era e `/inizio` te lo dice. Gli handoff stanno solo in `~/.claude/data/handoffs/`, mai nel repository del progetto, ed entrano nel push solo se `gh repo view` dice che il remote della config è privato. Lo stesso vale per i todo in `~/.claude/data/todo/`: il file è un registro in cui ogni modifica è una riga in più, e `.gitattributes` lo unisce senza conflitti. Se due macchine creano offline un todo con lo stesso numero, il più recente prende un numero nuovo e `arturo todo` te lo dice. `session-start.sh` avvisa se la macchina è rimasta indietro rispetto a `origin/main`. Col plugin `/inizio` non scarica ancora da solo: se un'altra macchina ha salvato qualcosa, l'avvio te lo dice col comando per prenderlo. Il repository contiene solo i tuoi file: su ogni computer `~/.claude` è il clone del tuo repository privato, e il plugin si installa su ognuno con lo script. Chi aveva Arturo come copia dentro `~/.claude` su più computer passa al plugin coi passi di [`docs/migrazione.md`](docs/migrazione.md#con-più-computer). Handoff, stati dei progetti e memoria possono stare su un ramo a parte, `sync`, così `main` riceve solo le tue regole: perché e come si passa, un computer alla volta, in [`docs/ramo-sync.md`](docs/ramo-sync.md).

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
| `/fine` dice "Config push non riuscito" | `~/.claude` è il clone del repo di Arturo, non un tuo repository (nessun accesso in scrittura) | normale con la forma di prima; per sincronizzare passa al plugin e fai di `~/.claude` un tuo repository privato (vedi [`docs/migrazione.md`](docs/migrazione.md)) |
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
