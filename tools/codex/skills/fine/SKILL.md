---
name: fine
description: Chiude la sessione con Arturo e salva a che punto è il lavoro. Usa quando la persona scrive $fine, "chiudiamo", "per oggi basta" o "salva dove siamo". Non per aprire una sessione (inizio).
---

# Fine sessione

Qui non si sviluppa: un difetto trovato adesso diventa un todo. La skill si può rilanciare senza danni.

## 1. I file

Lancia `git status --short` nella cartella del progetto. Fai il commit dei soli file di questa sessione, uno per uno:
`git add -- <file>` e `git commit -m "<messaggio>" -- <file>`. Mai `git add .`. Restano fuori `.env`, credenziali e file
temporanei. Se la cartella non ha git, salta questo passo e dillo nella chiusura.

## 2. I todo

```bash
python3 "$ARTURO_CODICE/bin/arturo" todo --progetto .
```

Chiudi quelli finiti con `todo fatto ID`. Aggiungi solo ciò che serve per riprendere, al massimo tre, con
`todo aggiungi "verbo e oggetto" --chi io --note "cosa serve"`. `--chi` vale `io` per un passo tuo, `tu` per un gesto della
persona, `decidi` per una sua scelta.

## 3. L'handoff

Leggi `shared/fine-handoff.md` nella cartella del codice di Arturo: ha il modello e le regole della tabella. Il nome del
file lo dà questo blocco:

```bash
SLUG=$(python3 "$ARTURO_CODICE/bin/arturo" contesto --slug)
HDIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/data/handoffs/$SLUG"
mkdir -p "$HDIR" && echo "Handoff: $HDIR/$(python3 "$ARTURO_CODICE/bin/handoff-nome.py" "$HDIR")"
```

Se `SLUG` è vuoto fermati: non sei in un progetto, chiedi alla persona come chiamare questo lavoro.
Scrivi l'handoff in quel file, mai nella cartella del progetto. Nella colonna Chi un passo tuo si scrive `Claude`: è il
valore che leggono anche le sessioni di Claude Code. Al posto della riga "- Sessione:" scrivi "- Aperta con: Codex".

Poi controllalo, e correggi finché non è verde:

```bash
bash "$ARTURO_CODICE/bin/handoff-gate.sh" "<percorso dell'handoff>"
```

## 4. La chiusura

Di' alla persona in due o tre frasi cosa è stato salvato, dove si riparte e se tocca a lei fare qualcosa.
