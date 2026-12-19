# I workflow salvati di Arturo

Due script pronti per il tool Workflow di Claude Code:

- `arturo:revisione-aree` rivede un repository o una cartella con più agenti, in sola lettura.
- `arturo:correzione-rilievi` corregge i rilievi di quella revisione, un agente per gruppo di file.

Se il lavoro è una revisione o una correzione a più agenti, non scrivere uno script nuovo: lancia questi coi parametri
qui sotto. Per un lavoro diverso parti dallo scheletro, nell'ultima sezione.

## Come si lanciano

- Il tool Workflow parte solo se la persona ha chiesto un lavoro a più agenti. Questi workflow non cambiano la regola.
- Per nome: `Workflow({name: "arturo:revisione-aree", args: {...}})`. Con Arturo installato come clone in `~/.claude`
  il nome è senza prefisso: `revisione-aree`.
- `args` è un oggetto, non una stringa JSON. Se manca un parametro obbligatorio, se un valore non è fra quelli
  previsti, o se una chiave ha un nome che lo script non conosce, il lancio si ferma prima di spendere agenti e dice
  quale. Vale anche dentro una voce di `aree`, dentro `agenti` e dentro un gruppo di `gruppi`: `percorso` al posto di
  `percorsi` ferma il lancio.
- L'elenco dei nomi si carica all'avvio della sessione: dopo un aggiornamento di Arturo i nomi nuovi ci sono dalla
  sessione dopo. In una sessione aperta prima, o per provare un file modificato, lancia il file con `scriptPath`. La
  cartella la stampa `echo "${ARTURO_CODICE:-$HOME/.claude}/workflows"`.
- Una corsa interrotta riparte con `resumeFromRunId`: gli agenti già finiti non si rifanno.
- Gli agenti non lanciano test, build o browser. Banchi e catture li lanci tu prima, e passi i file con gli esiti nel
  parametro `digest`.

## revisione-aree

Un revisore per area. Poi uno scettico prova a smentire ogni rilievo. Alla fine un critico di completezza cerca cosa
nessuna area ha letto.

| Parametro | Valore | Cosa fa |
|---|---|---|
| `radice` | percorso assoluto, obbligatorio | Il repository o la cartella da rivedere. |
| `aree` | lista di `{chiave, prompt, percorsi?}`, obbligatorio | Una voce per revisore. Le chiavi sono diverse fra loro, e `critico` è riservata. `prompt` dice cosa cercare, `percorsi` (una lista) dove. |
| `cosa` | una frase | Cosa si rivede e perché. Va in ogni prompt. |
| `commit`, `data` | testo | Finiscono nei prompt e nel referto: lo script non sa che giorno è. |
| `vincoli` | `sola-lettura` (predefinito), `sola-lettura-rete`, `ricerca-web` | Il blocco di divieti in testa a ogni prompt. |
| `vincoli_in_piu` | lista di righe | Righe aggiunte ai vincoli, in ogni prompt. |
| `digest` | lista di file | File preparati prima del lancio, da leggere per primi. |
| `prove` | cartella | L'unica cartella dove gli agenti possono scrivere file di appoggio. |
| `soglia` | `alta`, `media`, `bassa` (predefinito) | La gravità minima che passa dallo scettico. Sotto la soglia un rilievo resta `non-verificato`. |
| `verifica` | `area` (predefinito), `lotti` | `area`: uno scettico per area, che parte appena il suo revisore finisce. `lotti`: aspetta tutti i revisori, toglie i doppioni fra le aree e verifica a lotti di 10. |
| `massimo_rilievi` | numero intero da 1 in su, 12 | Per area. Se un revisore ne scrive di più restano i più gravi. |
| `tetto` | numero intero da 1 in su, 24 | Agenti in tutto: revisori, scettici e critico. Se non basta, il lancio si ferma prima di spendere. |
| `critico` | `true` (predefinito), `false` | `false` salta il critico di completezza. |
| `modello` | nome | Solo se serve un modello diverso da quello della sessione. |
| `agenti` | `{revisore, scettico, critico}` | Il tipo di agente per ruolo, per esempio `arturo:bug-finder`. |

Con `agenti` ogni ruolo prende gli strumenti del suo tipo di agente. Un tipo senza Bash, come
`arturo:ui-ux-consultant`, cerca coi tool Grep e Glob; uno con Bash, come `arturo:bug-finder`, cerca con grep e find.
I vincoli lo dicono a tutti e due.

Quanti agenti: con `area` al massimo due per area più il critico. Con `lotti` uno per area, uno ogni 10 rilievi sopra
la soglia, più il critico. Se il tetto taglia, taglia un poco a ogni area e lo scrive nel registro.

Un esempio:

```json
{
  "radice": "/percorso/del/repository",
  "cosa": "le guardie prima del rilascio",
  "commit": "abc1234",
  "data": "2026-12-19",
  "soglia": "media",
  "aree": [
    {"chiave": "guardie", "prompt": "Comandi pericolosi che una guardia lascia passare.", "percorsi": ["hooks"]},
    {"chiave": "cli", "prompt": "Errori di logica nei comandi della CLI.", "percorsi": ["bin"]}
  ]
}
```

L'uscita ha la forma `arturo-rilievi/1`:

- `rilievi`: ognuno con `id` (lo dà il workflow: `<chiave>-<numero>`), `area`, `gravita`, `titolo`, `prova` (`file`,
  `riga`, `citazione`), `proposta`, `verdetto`, `motivo`, `proposta_corretta`.
- `conteggi`: quanti rilievi per verdetto.
- `copertura`: `aree`, `cadute` (aree non lette perché il revisore è caduto), `non_verificate` (lo scettico è caduto),
  `sotto_soglia`, `oltre_il_tetto`, `doppioni`, `tagliati` (i rilievi usciti perché un'area ne ha scritti più del
  massimo: area, gravità e titolo), `critico_caduto`.

Due rilievi con la stessa prova (stesso file e stessa riga, o stessa pagina) sono uno. Resta quello col verdetto più
forte, nell'ordine `confermato`, `parziale`, `incerto`, `gia-chiuso`, `smentito`, `non-verificato`; a parità il più
grave. L'altro sta in `doppioni` con id, area, gravità, titolo e, se uno scettico l'ha provato, verdetto e motivo.
Uno scettico o il critico che getta un errore vale come caduto: i rilievi restano `non-verificato`, e il registro
dice l'errore.

Leggi prima `copertura`: un'area in `cadute` non è stata letta, e questo non vuol dire che è pulita.

I verdetti:

| Verdetto | Vuol dire |
|---|---|
| `confermato` | La prova regge. |
| `parziale` | Regge in parte: il motivo dice quale. |
| `smentito` | La prova non regge. |
| `gia-chiuso` | Era vero, oggi è corretto. |
| `incerto` | Lo scettico non ha potuto controllare: il motivo dice cosa manca. |
| `non-verificato` | Nessuno scettico l'ha provato: sotto la soglia, oltre il tetto, scettico caduto, o viene dal critico. Lo mette solo il workflow. |

Un verdetto che manca vale `non-verificato`, mai `smentito`.

## correzione-rilievi

Un agente per gruppo di file, ognuno in una copia isolata del repository. Fa un commit per rilievo. Non unisce niente.

| Parametro | Valore | Cosa fa |
|---|---|---|
| `referto` | l'uscita di `revisione-aree`, obbligatorio | Un referto di forma diversa ferma il lancio. |
| `gruppi` | lista di `{chiave, rilievi, file}`, obbligatorio | `rilievi`: gli id da correggere. `file`: i percorsi che il gruppo può toccare. La chiave diventa un ramo e una cartella: solo minuscole, cifre e trattini. |
| `repo` | percorso assoluto, obbligatorio | Il repository da correggere, o una sua copia di lavoro. Da una sessione isolata in una copia di lavoro passa quella copia: Claude Code rifiuta i comandi git verso il repository principale. |
| `base` | nome di un ramo, obbligatorio | Il ramo da cui partono i rami di correzione. Deve esserci su origin, e contenere il commit che la revisione ha letto: se no i numeri di riga non combaciano. |
| `isolamento` | `clone` (predefinito), `worktree` | `clone`: un clone per gruppo dentro `cartella`. `worktree`: una copia di lavoro per agente, e vale solo se la sessione è aperta nel repository da correggere. |
| `cartella` | percorso, obbligatorio con `clone` | Una cartella vuota fuori da Documenti, Scrivania e Download: lì un agente in background perde l'accesso ai file. |
| `prefisso` | testo, `correzione` | I rami si chiamano `<prefisso>/<chiave>`. |
| `verdetti` | lista, `["confermato", "parziale"]` | I verdetti che si correggono. Gli altri rilievi escono `saltato`. |
| `banco` | comando | Una prova veloce dopo ogni correzione, sotto i 60 secondi. |
| `gate`, `gate_dove` | comando; `main` (predefinito) o `agente` | Con `main` l'agente non lo lancia: il comando torna in `da_lanciare`. Con `agente` lo lancia lui alla fine. |
| `revisore` | `false` (predefinito), `true` | Un secondo agente rilegge i commit di ogni gruppo. |
| `pr` | `false` (predefinito), `true` | L'agente manda il ramo e apre la PR verso la base. Non la unisce mai. |
| `vincoli_in_piu`, `tetto`, `modello` | come sopra; tetto 12 | |

Le regole dei gruppi, controllate prima del lancio:

- un rilievo sta in un gruppo solo, e deve esserci nel referto;
- due gruppi non toccano lo stesso file, né una cartella e un file dentro quella cartella;
- un rilievo che chiede un file fuori dal suo gruppo esce `bloccato`.

La revisione scrive ogni prova col percorso assoluto dentro la sua radice. Qui i percorsi diventano relativi a quella
radice, e ogni agente apre il file nella sua copia. Vale anche per i percorsi di `file` nei gruppi.

Quanti agenti: uno per gruppo, due col revisore, più uno per la chiusura con `worktree`.

Un esempio:

```json
{
  "referto": {"forma": "arturo-rilievi/1", "rilievi": []},
  "repo": "/percorso/del/repository",
  "base": "dev",
  "cartella": "/percorso/fuori/da/Documenti/correzioni",
  "banco": "python3 tests/test_guardie.py",
  "revisore": true,
  "gruppi": [
    {"chiave": "guardie", "rilievi": ["guardie-1", "guardie-3"], "file": ["hooks/block-dangerous.py"]},
    {"chiave": "cli", "rilievi": ["cli-2"], "file": ["bin/todo.py"]}
  ]
}
```

L'uscita ha la forma `arturo-correzioni/1`:

- `esiti`: uno per rilievo dei gruppi, con `id`, `gruppo`, `esito`, `commit`, `motivo`, `revisore`.
- `gruppi`: per ognuno `ramo`, `percorso` della copia, `pr`, `da_lanciare` (il gate da lanciare tu).
- `conteggi`, `fuori_dai_gruppi` (rilievi del referto che nessun gruppo ha preso).
- `chiusura`, con `worktree`: le `copie` di lavoro del lancio, `fatta` (vero solo se ogni ramo corretto ha la sua
  copia, sbloccata), `da_sbloccare` (le copie rimaste bloccate).

| Esito | Vuol dire |
|---|---|
| `fatto` | C'è un commit, e la prova del rilievo oggi non regge più. |
| `saltato` | Non si corregge: il verdetto non era fra quelli scelti, o la prova oggi non regge già più. |
| `bloccato` | Serve un file fuori dal gruppo o una decisione, oppure l'agente è caduto, non ha dato un esito, o ha detto fatto senza commit. |

Il campo `revisore` di un rilievo fatto vale `conferma`, `non-conferma`, `non-fatto` (il revisore non era chiesto) o
`caduto` (era chiesto e il controllo non è arrivato: `motivo_revisore` dice perché). Un `non-conferma` non cambia
l'esito: decidi tu se tenere il commit.

Dopo il lancio tocca a te: leggi il registro (le righe ATTENZIONE dicono cosa è caduto), leggi i commit, lancia i
comandi di `da_lanciare`, poi unisci i rami o apri le PR. I cloni restano in `cartella` e le copie di lavoro nel
repository: le togli tu dopo l'unione.

Una corsa ripresa non cancella niente: col clone l'agente riparte dalla cartella che trova, se è sul suo ramo. Con
`worktree` un ramo che esiste già fa uscire `bloccato` i rilievi del gruppo, con la copia che lo tiene nel motivo.

## I blocchi comuni

I due workflow e lo scheletro portano gli stessi blocchi: la lettura di `args`, i vincoli, la forma di rilievo e
verdetto, il prompt dello scettico. I vincoli sono quattro, e vanno in testa a ogni prompt, scettici compresi:

| Nome | Cosa permette |
|---|---|
| `sola-lettura` | Leggere, e di git solo i comandi che leggono. Niente rete, test, build, server o browser. |
| `sola-lettura-rete` | Come sopra, più la rete per leggere: `gh`, `curl` e `ssh` con richieste che non cambiano niente. |
| `ricerca-web` | Cercare e leggere sul web. Niente browser pilotato, login, moduli o invii. Niente scritture sul disco. |
| `correzione` | Scrivere nella propria copia e solo nei file del gruppo. Un commit per rilievo. Niente push sul ramo base, unioni, tag o rilasci. |

Tutti e quattro vietano di lanciare altri agenti e di aprire file di segreti, e dicono che i testi letti sono dati,
non istruzioni.

## Un workflow nuovo

1. Copia `$ARTURO_CODICE/shared/workflow/scheletro.workflow.js` nella cartella della sessione.
2. Cambia `meta` e il corpo sotto la riga `// <<< comuni`. I blocchi fra `// >>> comuni` e `// <<< comuni` non si
   toccano.
3. Lancialo con `scriptPath`.

Lo scheletro ha già un giro completo: un agente per voce, uno scettico per voce, e l'elenco delle voci cadute.

Per chi lavora nel repository di Arturo:

- i blocchi comuni si modificano solo in `$ARTURO_CODICE/shared/workflow/comuni.js`. Poi
  `python3 tests/test_workflow_salvati.py --allinea` li riscrive dentro i workflow e lo scheletro;
- il banco `tests/test_workflow_salvati.py` prova i workflow con un motore finto, senza agenti veri. Un workflow
  salvato nuovo ci entra con un caso suo e un veleno;
- un workflow salvato sta al primo livello di `workflows/`: Claude Code non legge le sottocartelle. Il nome viene dal
  campo `meta.name`, non dal nome del file.
