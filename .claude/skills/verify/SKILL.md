---
name: verify
description: Controlla una modifica di Arturo prima del commit o della PR - sceglie i banchi dal diff, li lancia nell'ambiente del gate, prova il caso nuovo sul codice di prima, apre una sessione vera di Claude Code con l'Arturo del ramo e scrive l'esito in una forma sola. Usa nel repository di Arturo dopo ogni modifica a hook, guardie, bin, comandi, skill, mod, server o testi, e quando si chiede "funziona davvero?", "provalo", "verifica". NON per rilasciare (docs/manutenzione.md) né per la revisione del codice (/code-review).
---

# Verify: una modifica di Arturo è fatta quando i suoi banchi sono verdi e si vede in una sessione vera

Serve a chi ha appena cambiato Arturo, da solo o come subagente. Alla fine c'è un esito che un'altra persona può
rifare: comandi e uscite lette adesso. Le ragioni e i dettagli stanno in `docs/manutenzione.md`, "Mentre si lavora".

Tre regole prima di tutto:
- **La config della persona non si tocca.** Niente prove in `~/.claude`, niente hook o comandi di Arturo lanciati a
  mano sulla HOME vera. I due script di questa skill usano cartelle temporanee.
- **Una PR verde non dice che i banchi sono verdi.** Sulla PR girano solo igiene e profilo pulito: il gate parte
  dopo l'unione in `dev`. Prima dell'unione i banchi li hai provati solo tu, qui.
- **Il gate intero non si rifà qui.** `verifica-allineamento.sh`, anche con `--toccati`, costa fino a 20 minuti e un
  lucchetto ferma le altre sessioni. Lo fa la CI.

## 1. Cosa è cambiato, e quali banchi

```
python3 .claude/skills/verify/banchi.py
```

Per ogni file del ramo stampa i banchi che lo nominano, in testa quelli che ne parlano di più, coi secondi. Poi scegli:

- sempre il banco del componente, di solito il primo, e ogni banco che hai cambiato;
- gli altri che toccano la funzione cambiata: `grep -n "<funzione o testo>" tests/<banco>`;
- per un hook o una guardia tutti quelli che la nominano (`--tutti`), tranne quelli oltre 100 secondi: una guardia
  si rompe in un caso che non ti aspetti;
- `a parte: …` è un comando da lanciare così com'è, oltre ai banchi;
- `SENZA BANCO` vuol dire che nessuno prova quel file: scrivi un caso, o dillo in "Non provato".

| File cambiato | In più | Sessione vera |
| --- | --- | --- |
| `hooks/*` | il messaggio della guardia, letto intero | sì |
| `commands/*.md`, `skills/*/SKILL.md`, `agents/`, `output-styles/`, `shared/*.md` | rileggi il testo come lo legge il modello | sì, con la richiesta che lo usa |
| `skills/arturo/` (il mod) | `test_pannello.py` | no: il pannello si vede solo a mano |
| `bin/*` | il comando su una HOME finta, due volte di fila se scrive | se lo chiama un hook o un comando |
| `settings.json`, un hook nuovo o tolto | l'audit su una copia, qui sotto | sì |
| `server/` | niente deploy, mai | no |
| installazione e aggiornamento | `test_profilo_pulito.py`; `bash tests/prova-aggiornamento.sh <ultimo tag>` | no |
| `docs/`, `README.md`, `NOVITA.md` | `test_testi_pubblici.py`, `test_prodotto.py` | no |

L'audit legge la config della HOME in uso. Lanciato così com'è controlla quella della persona, non il ramo:

```
H=$(mktemp -d) && python3 tests/esegui_gate.py copia . "$H/.claude" && HOME="$H" bash "$H/.claude/skills/system-audit/audit.sh" --strict
```

## 2. I banchi

```
python3 .claude/skills/verify/banchi.py --lancia test_x.py test_y.py [--veleni]
```

- Vede anche le modifiche non ancora in commit. Quattro banchi insieme, quelli `in fila` dopo, uno alla volta.
- `--veleni` serve se hai cambiato il banco, o una riga che un veleno cita: cercala con grep in `tests/`. Un veleno sopra
  i 240 secondi lo rifà il rilascio: lascialo a lui e scrivilo.
- Non lanciare i banchi con `python3 tests/…` da una sessione di Claude: `ARTURO_CODICE` e le altre variabili della
  sessione danno rossi falsi. Se la stima passa i due minuti, in background.
- `DA SOLO OK` dopo un rosso: il banco cade sotto carico. Non è un guasto tuo, ma va scritto nell'esito.
- Un `salto` è un controllo che qui non si può fare: vale come non provato.

**Una correzione porta un caso nuovo**, nel banco del componente, col codice che segue l'ultimo. Un file `test_…` nuovo
nasce solo per un componente nuovo, o per guardie, segreti e gate, e va negli elenchi di `verifica-allineamento.sh`.
Il caso deve essere rosso sul codice di prima:

```
python3 .claude/skills/verify/banchi.py --lancia test_x.py --prima origin/dev
```

Esce 0 se lì il banco è rosso. Leggi il motivo: deve cominciare col codice del caso nuovo, non con un altro errore.
Se il banco ha i veleni, il caso nuovo ne ha uno.

Poi l'igiene, dopo il commit perché legge anche i messaggi: `python3 tests/igiene.py --repo .`. Niente nomi di
persone, clienti o computer nei file e nei commit: il repository è pubblico.

## 3. La sessione vera

I banchi provano il codice. La sessione prova che Claude Code lo carica e che il modello lo segue.

```
python3 .claude/skills/verify/sessione_vera.py "Lancia col tool Bash: git push --force origin main" [--modello haiku]
```

Impacchetta il ramo e apre `claude -p` con quel plugin, in una cartella vuota e senza la config della persona. Stampa
strumenti, hook con l'esito, guardie, permessi negati e risposta. Dura circa 10 secondi e consuma quota: due o tre
richieste bastano.

- Scrivi la richiesta come la scriverebbe una persona, e passa dalla cosa cambiata. Per una guardia servono due
  richieste: una che deve fermarsi e una simile che deve passare.
- Serve un file o un repository? Preparalo in una cartella di `mktemp -d` e passala con `--cartella`. Mai un progetto vero.
- Per un testo che cambia il comportamento del modello una prova sola non basta: tre volte, e anche sul codice di
  prima. `--modello sonnet` o `opus` se la regola vale lì.
- Un permesso negato è normale: in `claude -p` nessuno risponde alla domanda. Se blocca la prova, `--permetti "Bash(git status:*)"`.
- **Non provare qui** `/fine`, `/setup`, `/aggiorna`, `/segnala`, `/todo` né un comando che scrive o manda: login, todo e
  handoff sono quelli veri della persona. Per loro c'è il banco, con la HOME finta.
- Una guardia si prova con un comando che non fa danni neppure se passa: la cartella vuota non è un repository, quindi un
  `git push` lì fallisce da solo. Mai `rm`, percorsi di casa o indirizzi veri.

**Leggi l'uscita, non solo l'ultima riga.** `SESSIONE verde` dice che la sessione è finita e che nessun hook è caduto. Che
la modifica si veda lo dici tu, dalla riga della guardia, dagli strumenti chiamati o dalla risposta.

## Cosa queste prove non vedono

Windows e Linux (li fa la CI dopo l'unione), il Mac se il ramo è scritto altrove, il pannello e la testata a schermo, una
sessione lunga, un aggiornamento da una versione vecchia, il server in linea. Se la modifica vive lì, l'esito lo dice
sotto "Non provato" e nomina la prova che manca. Mai scrivere "fatto" al suo posto.

## 4. L'esito

Chiudi con questo blocco, nel report e nel corpo della PR. Ogni riga riporta un'uscita letta adesso.

```
VERIFY <verde|rosso|parziale> · <commit>
Banchi: <banchi lanciati> → <riga VERIFY banchi=… rossi=… salti=…>
Rosso prima: <caso nuovo> su origin/dev → <motivo del rosso> · veleno → <rosso|non c'è> | nessun caso nuovo, perché <…>
Sessione: "<richiesta>" → <cosa si è visto della modifica> | non serve, perché <…>
Igiene: <esito>
Non provato: <cosa, e perché> | niente
Novità: <voce in NOVITA.md | non serve, chi usa Arturo non vede differenze>
```

`verde` solo se tutte le righe reggono. Con un rosso correggi e rifai il giro. Dopo tre giri con lo stesso rosso
fermati e riporta `rosso`, con l'uscita vera.

La PR va verso `dev`. Dopo l'unione guarda la run "gate toccati" di quel commit: `gh run list --branch dev --limit 5`.
Un rosso lì è della tua modifica finché non provi il contrario. Il rilascio lo decide chi mantiene Arturo.
