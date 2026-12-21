# Arturo dentro Codex

Il codice di Arturo sta in `$ARTURO_CODICE`. I dati della persona (memoria, handoff, todo) stanno in `~/.claude`,
gli stessi che usa con Claude Code.

Il metodo qui sotto nasce per Claude Code. In Codex cambia così:

- **Le conferme.** Quando una guardia ferma un'azione che vuole un sì, non compare una finestra: l'azione non parte.
  Chiudi il turno, spiega in parole semplici cosa succede e chiedi sì o no. Dopo il sì rilancia la stessa azione,
  identica. Non cercare un'altra via, e chiedi una sola conferma per volta.
- **Le skill** si chiamano col dollaro: `$inizio` e `$fine` al posto di `/inizio` e `/fine`.
- **Non ci sono** il tool `ruota`, `/dafare`, `SendMessage` e `ListAgents`: salta le frasi che li nominano.
- **Le altre skill** nominate nel metodo (`prompt-master`, `humanizer`, `italiano-semplificato`) non sono ancora in
  questa versione: segui la regola senza caricarle.
- **La sandbox** può fermare una scrittura in `~/.claude/data`: chiedi il permesso di Codex per quel comando.
