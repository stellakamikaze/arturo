# La voce cresce con l'uso

Parte della skill `humanizer` (`../SKILL.md`): si legge quando manca il file della voce o quando la
persona corregge un testo riscritto.

Il file `personale/humanizer.md` è della persona: lo scrivi solo dopo il suo sì, e un aggiornamento
di Arturo non lo tocca mai.

- **Se manca**, proponi `/voce` in una riga, una volta sola per sessione: costruisce la sua voce con qualche testo suo, una prova e
  il suo sì (`${CLAUDE_PLUGIN_ROOT}/skills/voce/SKILL.md`). Col sì lancia `/voce`, poi torna al testo. Se vuole andare
  avanti senza, scrivi il testo e dille che segue le regole generali di questa skill, non la sua voce.
  Il file lo compone `/voce` col modello `voce-modello.md`, con le quattro parti.
- **Mai un'altra persona come modello**: la voce si ricava dai testi di chi firma. Il nome di un'altra
  persona entra solo se lei lo chiede esplicitamente, e allora lo scrivi con le sue parole.
- **Quando la persona corregge** un testo che hai riscritto ("io avrei scritto...", una sua versione
  incollata, una parola cambiata), proponi di aggiungere una riga in `## Le mie correzioni`, con il prima
  e il dopo insieme e fra parentesi la situazione: `- (email a un collega) Prima: "..." — Dopo: "..."`.
  Una correzione vale per quella situazione: in un'email a un collega può volere "Mi mandi il file?" e a un
  ente una formula più cortese. Se tre correzioni dicono la stessa cosa, proponi la regola al posto delle tre:
  in `## Per tipo di testo` se vengono tutte dallo stesso tipo, in `## Le mie regole` se vengono da tipi diversi.
- **Se una correzione contraddice una regola**, mostrale insieme e chiedi quale vale e per quali testi.
  Non tenere due regole opposte nel file.
- Mostra sempre il testo che aggiungeresti, poi scrivi solo col sì.
