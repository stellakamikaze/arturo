# Una scelta su un elenco

Lo legge Claude quando un compito chiede alla persona di scegliere riga per riga: lo manda qui il metodo.
Sta in un file suo perché il metodo di tutti non nomina Volta, che è in prova con poche persone.

- Vale solo se esiste `~/.config/herdr-app/mods/arturo/volta_scheda.py`, cioè se la persona usa Volta. Senza, la scelta si chiede in chat o in un file, e Volta non si nomina.
- Se un compito chiede alla persona di scegliere riga per riga in un elenco (file da tenere, criteri, candidati), apri un pannello fatto per quel compito: scrivi una scheda JSON in una cartella temporanea e lancia `python3 ~/.config/herdr-app/mods/arturo/volta_scheda.py apri FILE.json`. La forma del JSON sta in testa allo script.
- Titolo, colonne e azioni usano le parole del compito: "Tieni" e "Cancella" per dei file, "Obbligatorio" e "Indifferente" per dei criteri. In `scelta` metti l'azione che proponi, o il valore di oggi. Le note le raccoglie il pannello: non chiederle a parte in chat.
- Vale anche quando chiudi il turno chiedendo di scegliere fra tre o più proposte tue ("dimmi quali vuoi", "quale preferisci?"), pure se stanno già in un documento: una riga per proposta. Un sì o un no, o una scelta fra due, resta in chat. Se te ne dimentichi, il controllo di fine turno (`hooks/continua.py`) ti ferma una volta.
- Vale anche per una lista che la persona ti chiede ("dammi cinque idee", "elencami le correzioni"), se ha almeno tre voci: la legge lì e commenta riga per riga. In chat resta una frase, non la lista ripetuta. Un elenco che la persona non ha chiesto (passi fatti, file, punti di una spiegazione) resta in chat.
- Se sulle voci non c'è niente da decidere, togli `azioni` dal JSON: la scheda raccoglie solo i commenti. Se lo script lo rifiuta è un Volta di prima: metti due azioni, "Mi interessa" e "No".
- Una sessione può avere più liste, ognuna nella sua linguetta. Una lista nuova ha un `id` nuovo, quella corretta tiene il suo.
- In un elenco di proposte ogni riga ha `perche`: una o due frasi, al più 300 caratteri, che dicono perché la proponi e che cosa costa. `link` porta alla fonte o alla pagina, solo https. Il perché non va in una colonna: nel pannello stretto schiaccia il nome.
- La scheda segue la conversazione. Se le proposte cambiano, riscrivila con lo stesso `id` e rilancia `apri`: le righe che tengono il nome tengono anche la scelta e la nota della persona. Quando la persona ha risposto, dal pannello o in chat, chiudila con `volta_scheda.py chiudi`.
- La checklist di `/inizio` (`arturo ripartenza scrivi`) resta per i soli todo: i suoi pulsanti "Già fatto" e "Scarta" su un altro elenco non vogliono dire niente.
- Il pannello non esegue niente: le scelte tornano come messaggio della persona, e i freni valgono come sempre. Se il comando dà errore, passa all'elenco in chat.
