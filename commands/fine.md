---
description: >-
  Chiude la sessione: destino dei file, commit, handoff coi todo e chi agisce, memoria e sync della config.
  Si può rilanciare. Con --rotazione è il fine leggero a passo chiuso dopo l'avviso CONTEXT WARNING, seguito dal tool ruota.
argument-hint: "[--full] [salva] [--rotazione] [--forza] [note opzionali]"
ruolo: chiudere la sessione o un compito con commit, handoff e todo
---

# Fine sessione

Argomenti e note della persona: **$ARGUMENTS**. Con `--full`, o quando la loro condizione è vera, applica
anche gli opzionali in fondo. `salva` dà il sì alle note rimaste in `## Note in attesa del sì` di handoff
vecchi, tranne il `CLAUDE.md` personale: le note nuove si salvano già da sole (FASE 8).

Tre regole per tutte le fasi:
- **Dentro /fine non si sviluppa.** Un gap, un fix o un test rosso diventa un todo con un numero.
- **/fine si può rilanciare senza danni.** L'handoff si riscrive, un todo che c'è non si ricrea, un commit vuoto non parte.
- **Un destino incerto non ferma la chiusura.** Il file resta dov'è e l'handoff dice dove sta.

**Sessione già chiusa.** Se dopo l'ultimo /fine riuscito di questa sessione non è arrivato nessun messaggio,
non rifare le fasi: chiudi con "Sessione già chiusa alle HH:MM, niente di nuovo da salvare". `--forza` fa
ripartire le fasi.

## Modo rotazione (`--rotazione`)

Dopo la FASE 0 segui solo `~/.claude/shared/fine-rotazione.md`. Senza `--rotazione` non leggerlo.
Il `/fine` scritto dalla persona è sempre completo e non ruota.

## FASE 0 · Sessione di prova

Prima di tutto lancia `python3 ~/.claude/bin/prova.py --elimina; echo "rc=$?"`. Con `rc=0` la sessione è
di prova (nome dato a mano con `prova-`, `--name` o `/rename`, e id registrato da chi l'ha lanciata: regola
nel metodo, #5877): salta tutte le fasi e chiudi con la riga che stampa. Con `rc=1` o `rc=2` prosegui.

## Le fasi

Leggi per intero un solo file e seguilo:
- senza `--rotazione`: `~/.claude/shared/fine-completo.md`;
- con `--rotazione`: `~/.claude/shared/fine-rotazione.md`, che dice anche quando passare al completo.
