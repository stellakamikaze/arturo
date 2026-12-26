---
description: >-
  Chiude la sessione: destino dei file, commit, handoff coi todo e chi agisce, memoria e sync della config.
  Si può rilanciare. Usa anche quando la persona chiude a parole: "basta per oggi", "per oggi ho finito", "chiudiamo qui".
  NON quando "basta" parla di un solo lavoro. Con --rotazione è il fine leggero a passo chiuso dopo l'avviso CONTEXT WARNING, seguito dal tool ruota.
argument-hint: "[--full] [salva] [--rotazione] [--forza] [note opzionali]"
ruolo: chiudere la sessione o un compito con commit, handoff e todo
---

# Fine sessione

Argomenti: **$ARGUMENTS**. `salva` dà il sì alle note rimaste in `## Note in attesa del sì` di
handoff vecchi, tranne il `CLAUDE.md` personale. Il `/fine` scritto dalla persona è sempre completo e non ruota. Vale anche per "basta per oggi" e le frasi simili.

- **Dentro /fine non si sviluppa.** Un gap, un fix o un test rosso diventa un todo con un numero.
- **/fine si può rilanciare senza danni.** L'handoff si riscrive, un todo che c'è non si ricrea, un commit vuoto non parte.
- **Un destino incerto non ferma la chiusura.** Il file resta dov'è e l'handoff dice dove sta.
- **Sessione già chiusa.** Se dopo l'ultimo /fine riuscito non è arrivato nessun messaggio, chiudi con "Sessione già chiusa
  alle HH:MM, niente di nuovo da salvare". `--forza` fa ripartire le fasi.

## FASE 0: La chiamata che prepara

```bash
python3 ~/.claude/bin/arturo chiusura prepara; echo "rc=$?"
```

Aggiungi `--rotazione` o `--full` se stanno negli argomenti, `--filone "<nome>"` in rotazione se il progetto ha più filoni,
e il nome del progetto se la sessione ha lavorato in un'altra cartella. Dai al tool `timeout: 600000`.

Fa insieme inventario dei file, git, validate, todo, nome dell'handoff, proposte. Non rilanciare quei passi. L'uscita finisce
con `ISTRUZIONI PER QUESTA CHIUSURA`: sono parte di questo comando, seguile fino in fondo. Se la shell torna alla cartella di
partenza ("Shell cwd was reset"), apri ogni blocco con `cd "<cartella del progetto>" &&`.
