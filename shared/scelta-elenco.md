# Una scelta su un elenco

Lo legge Claude quando un compito chiede alla persona di scegliere riga per riga: lo manda qui il metodo.
Sta in un file suo perché il metodo di tutti non nomina Volta, che è in prova con poche persone.

- Vale solo se esiste `~/.config/herdr-app/mods/arturo/volta_scheda.py`, cioè se la persona usa Volta. Senza, la scelta si chiede in chat o in un file, e Volta non si nomina.
- Se un compito chiede alla persona di scegliere riga per riga in un elenco (file da tenere, criteri, candidati), apri un pannello fatto per quel compito: scrivi una scheda JSON in una cartella temporanea e lancia `python3 ~/.config/herdr-app/mods/arturo/volta_scheda.py apri FILE.json`. La forma del JSON sta in testa allo script.
- Titolo, colonne e azioni usano le parole del compito: "Tieni" e "Cancella" per dei file, "Obbligatorio" e "Indifferente" per dei criteri. In `scelta` metti l'azione che proponi, o il valore di oggi. Le note le raccoglie il pannello: non chiederle a parte in chat.
- La checklist di `/inizio` (`arturo ripartenza scrivi`) resta per i soli todo: i suoi pulsanti "Già fatto" e "Scarta" su un altro elenco non vogliono dire niente.
- Il pannello non esegue niente: le scelte tornano come messaggio della persona, e i freni valgono come sempre. Se il comando dà errore, passa all'elenco in chat.
