# Arturo

## In una frase
Arturo è un harness per Claude Code, in italiano, per chi lavora con la conoscenza e non ha mai aperto un terminale: guardie, metodo, memoria e ripartenza fra sessioni.

## Scopo
Dentro:
- guardie che chiedono un sì prima di un gesto che non si annulla;
- metodo di lavoro iniettato a ogni avvio: brief, freni, fatto vuol dire verificato;
- ripartenza fra sessioni con /inizio, /fine, handoff e todo;
- memoria dei progetti, delle decisioni e degli errori;
- installazione come plugin firmato, aggiornamenti e segnalazioni;
- Volta, la finestra che tiene le sessioni insieme.
Fuori:
- modificare Claude Code o il modello (contratto degli strati, docs/strati.md);
- far crescere Volta oltre le funzioni che ha (Federico, 22/11/2026).
Funziona se: chi non ha mai aperto un terminale installa Arturo, lavora una settimana e riparte ogni giorno dal punto giusto senza chiedere aiuto.

## Parti
Sei silos. Una sessione lavora un silo alla volta: il filone dell'handoff è `arturo/<silo>`. Un silo parla con gli altri solo dalle porte scritte qui sotto. Se un lavoro deve aprire una porta nuova, la porta entra prima in questa mappa.

### harness
Cosa: il motore di ogni sessione: guardie, metodo, /inizio e /fine, rotazione, skill e comandi generici.
Dove: `hooks/`, `shared/`, `bin/`, `commands/`, `skills/` di questo repo; il contratto degli strati in `docs/strati.md`.
Porte: verso l'Orsa il frammento dei settings col file di blocco e i file `personale/<skill>.md`; verso la memoria il richiamo a ogni messaggio e la cattura di /fine; verso Volta i comandi `arturo progetti`, `arturo note`, `arturo contesto --json`.
Si prova con: i banchi di `tests/` e il gate.

### prodotto
Cosa: Arturo per chi non lo mantiene: installazione e plugin, /setup, /aggiorna, rilasci firmati, sito, roadmap, telemetria, segnalazioni.
Dove: `server/`, `firme/`, `docs/onboarding/`, `README.md`, `ROADMAP.md`, `NOVITA.md`, `bin/impacchetta.py`; il sito nel repo arturo-landing; la pagina admin nel repo arturo-admin.
Porte: prende l'harness così com'è al rilascio; riceve le segnalazioni e le passa all'harness come voci della roadmap.
Si prova con: un'installazione pulita su ognuno dei tre sistemi delle prove, con `bash tests/prova-silo-prodotto.sh` (installatore del sito, HOME nuova, primo avvio; senza login, quindi senza /setup).

### Orsa
Cosa: la configurazione della persona: CLAUDE.md, preferenze, skill proprie, todo, handoff. Per chi mantiene Arturo è la sua config, in un repo privato.
Dove: `~/.claude` della persona. Arturo non la scrive, salvo le voci dei settings del file di blocco.
Porte: riceve dall'harness solo gli aggiornamenti; un conflitto va in `personale/conflitti/<data>/`.
Si prova con: `/system-audit` e un aggiornamento che non tocca i file della persona.

### memoria
Cosa: Melchior, cosa Arturo ricorda: progetti, decisioni, errori, persone, preferenze.
Dove: il motore in `bin/memoria.py` e negli hook di richiamo; le note nell'Orsa, in `~/.claude/data/memory/`; il contratto in `docs/memoria.md`.
Porte: l'harness la legge a ogni messaggio e la scrive da /fine o quando la persona insegna un fatto; la persona la legge e la corregge come file.
Si prova con: `/system-audit memoria`.

### scrittura
Cosa: la voce della persona nei testi che escono: regole, campioni, correzioni imparate dagli invii.
Dove: dentro l'Orsa, in `personale/humanizer.md` e nei campioni della persona; in Arturo le skill `humanizer` e `italiano-semplificato`.
Porte: le skill di Arturo leggono la voce dall'Orsa e non la copiano; la voce cambia solo con un campione o una correzione della persona.
Si prova con: il revisore della voce su un testo in uscita.

### Volta
Cosa: la finestra che tiene le sessioni di Claude Code insieme, nata da Herdr.
Dove: il repo volta, con installatore, servizi, firma e mod nella sua cartella `arturo/`; in questo repo solo i comandi che Volta chiama e gli hook `herdr-stato.sh` e `titolo-sessione.py`.
Porte: chiama i tre comandi dell'harness e legge lo stato delle sessioni dagli hook.
Si prova con: i banchi del repo volta e una prova su ogni macchina.

## Stato
in costruzione · versione in uso: v0.2.26 · dove: plugin firmato su GitHub, sito arturo.stellakamikaze.org · blocca: niente · aggiornato il 30/11/2026

## Tappe
- versione 0.3: Arturo diventa un plugin separato dalle modifiche della persona, con le correzioni della revisione di novembre
- versione 0.4: Arturo propone cosa automatizzare, con le prove
- prove verdi su tre sistemi: da lì i rilasci non sono più settimanali

## Prossimi passi
- prototipo a silo del prodotto, il primo silo scelto · chi: Arturo (#6870)
- correggere i rilievi della revisione del 22/11, passo 3: file doppi fuori · chi: Arturo (#6416)
- far tornare verde su Windows il gate in CI · chi: Arturo (#6455)

## Chi
- Decide: chi mantiene Arturo (Federico Nejrotti)
- Usa: chi installa Arturo, e chi lo mantiene come primo utente
- Costruisce: Claude Code con Arturo stesso, su indicazione di chi lo mantiene

## Decisioni
- 30/11/2026 · Federico · Arturo si lavora a silos, con una mappa e non con un progetto per silo; il primo silo da prototipare è il prodotto: i progressi orizzontali su tutto rendevano poco chiari i problemi di ognuno
- 22/11/2026 · Federico · cinque direzioni dopo la revisione: chiudere il passaggio al plugin, far entrare i nuovi utenti dal plugin, fermare la crescita di Volta, rilasciare ogni settimana finché le prove non girano su tre sistemi, togliere i dati di passaggio dal ramo principale

## Documentazione
- Chi usa: `README.md`, il sito arturo.stellakamikaze.org e le guide in `docs/`
- Chi sviluppa: `docs/come-e-fatto.md` e `docs/strati.md`
