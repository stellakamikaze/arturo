---
name: inizio
description: Apre la sessione su un progetto con Arturo. Usa quando la persona scrive $inizio, "iniziamo da…", "riprendiamo il progetto…" o chiede a che punto era un lavoro. Non per chiudere (fine).
---

# Inizio sessione

Le parole dopo `$inizio` sono il nome del progetto. Le parole dopo il nome, o dopo " -- ", sono il compito.

## 1. Il contesto

Lancia questo blocco con le parole della persona fra le due righe `ARGOMENTI`, copiate identiche:

```bash
python3 "$ARTURO_CODICE/bin/arturo" contesto --stdin <<'ARGOMENTI'
nome-del-progetto -- compito
ARGOMENTI
```

- Uscita 0: il contesto è pronto. Lavora nella cartella della riga `cartella:`. Con `cartella: nessuna` resta dove sei.
- Uscita 2, `NON TROVATO`: proponi i nomi simili che lo script stampa e aspetta la scelta. Non creare cartelle senza un sì.
- Uscita 3: il nome non è valido, chiedi quello giusto.

Poi leggi per intero l'ultimo handoff, al percorso scritto nella riga "da leggere per intero". Le decisioni e i vicoli
ciechi valgono come vincoli: un "NON fare X" non si riprova.

Se il progetto ha un remote, lancia `git pull --ff-only`. Se non riesce dillo alla persona: niente rebase.

## 2. La ripartenza

Scrivi alla persona, in parole semplici e senza sigle:
1. dove eravate rimasti, in due o tre frasi prese dalla Ripartenza dell'handoff;
2. cosa è cambiato da allora: commit nuovi, todo chiusi, scadenze vicine;
3. i todo aperti, divisi fra quelli che tocca a lei fare e quelli che fai tu.

Se c'è un compito, chiudi con "Oggi: <compito>" e parti. Senza compito proponi da dove partire, con un motivo, e aspetta.
