# Il verbale di un'assemblea

Un resoconto serve a chi lavora. Un verbale è la prova di che cosa un'assemblea ha deliberato: si firma, si conserva, qualcuno può
contestarlo. Comandano lo statuto o il regolamento: cercali per primi, e leggi che cosa dicono di convocazione, maggioranze e verbale.

## Che cosa dice la legge

Letto il 27/12/2026. Riapri la pagina se il caso è delicato: gli articoli cambiano.

| Dove | Che cosa chiede | Pagina |
|---|---|---|
| Condominio | il verbale si trascrive nel registro tenuto dall'amministratore (art. 1136 del codice civile) | `https://www.brocardi.it/codice-civile/libro-terzo/titolo-vii/capo-ii/art1136.html` |
| Condominio | nel registro vanno anche le assemblee che non si sono potute costituire, e le brevi dichiarazioni di chi chiede di metterle (art. 1130, n. 7) | `https://www.brocardi.it/codice-civile/libro-terzo/titolo-vii/capo-ii/art1130.html` |
| Condominio | chi era assente, contrario o astenuto ha trenta giorni per impugnare: dalla delibera, o da quando la riceve se era assente (art. 1137). Per questo servono i nomi | `https://www.brocardi.it/codice-civile/libro-terzo/titolo-vii/capo-ii/art1137.html` |
| Condominio in videoconferenza | il verbale lo redige il segretario e lo firma il presidente, e va mandato all'amministratore e a tutti i condomini (art. 66 delle disposizioni di attuazione) | `https://www.brocardi.it/disposizioni-per-attuazione-del-codice-civile/capo-i/sezione-iii/art66.html` |
| Associazione del Terzo settore | serve un libro delle adunanze e delle deliberazioni delle assemblee (art. 15 del Codice del Terzo settore) | `https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2017-07-03;117~art15` |
| Società per azioni | firme di presidente e segretario, o notaio; data; chi ha votato a favore, contro o si è astenuto; per l'assemblea straordinaria serve il notaio (art. 2375) | `https://www.brocardi.it/codice-civile/libro-quinto/titolo-v/capo-v/sezione-vi/art2375.html` |

Per un altro caso, come una srl, una cooperativa o un consiglio di istituto, cerca la regola e cita la pagina che hai aperto. Una
modifica dello statuto, una lite o una somma importante vogliono un professionista: prepara la domanda precisa da fargli.

## I passi

1. **I dati di apertura**: ente, tipo di assemblea, luogo o collegamento, data, ora di inizio e di fine, prima o seconda convocazione,
   ordine del giorno copiato dalla convocazione, presidente, segretario, presenti e deleghe. Ciò che manca lo chiedi: `[DA CHIEDERE: …]`.
2. **Il numero legale.** Quanti sono, su quanti, e la soglia con l'articolo dello statuto o della legge. In condominio contano le
   teste e i millesimi. Se non torna, fermati e dillo: è la prima cosa che si contesta.
3. **Prima il resoconto, sempre.** Fai `resoconto.md` nella forma di `dopo.md`, anche da appunti di dieci righe: tiene le frasi, e ti
   dice se una delibera è stata presa davvero. In `Da:` va il percorso degli appunti originali, visto da `resoconto.md`: non copiarli.
   Aggiungi i voti e lancia lo script, che controlla anche la somma:

   ```markdown
   ## Votazioni

   | Che cosa | Favorevoli | Contrari | Astenuti | Votanti |
   |---|---|---|---|---|
   | Bilancio 2026 | 14 | 2 | 1 | 17 |
   | Bilancio 2026, millesimi | 612,50 | 80 | 41,30 | 733,80 |
   ```

   I decimali valgono solo in una riga che ha "millesimi" o "quote" in Che cosa. Un "siamo tutti d'accordo" non è un conteggio: chiedi i
   numeri e, dove servono, i nomi di chi ha votato contro o si è astenuto. Finché mancano, il verbale riporta le parole degli appunti e
   l'esito resta `[DA CONFERMARE]`: non scrivere "approva".
4. **Scrivi `verbale.md`.** Un punto dell'ordine del giorno per volta: che cosa si è discusso in due o tre righe, la proposta messa ai
   voti con le sue parole, il voto, "l'assemblea approva" o "non approva". Terza persona, passato o presente ma uno solo, nessun
   aggettivo e nessun giudizio. Le dichiarazioni entrano se chi le ha fatte ha chiesto di metterle a verbale. Una cosa votata fuori
   dall'ordine del giorno si segna alla persona: può non essere valida.
5. **La chiusura**: ora, "letto e approvato" solo se è stato letto davvero, spazio per le firme, elenco degli allegati.
6. **La rilettura, dopo l'ultima modifica.** Lo script guarda solo il resoconto, il verbale lo confronti tu: punto per punto, voti,
   nomi, importi e date uguali fra i due. Se cambi il resoconto rilancia lo script, se cambi il verbale rifai il confronto. Le frasi e
   i minuti restano nel resoconto. Finché non è firmato, in testa c'è scritto "Bozza".
7. **Che cosa resta a loro**: leggerlo, correggerlo, firmarlo, metterlo nel registro, mandarlo a chi deve averlo. Di' in una riga a chi e
   entro quando, se lo statuto o la legge lo dicono.

Finito quando: ogni punto dell'ordine del giorno ha un esito, anche "da confermare", i voti tornano, e ciò che manca è una domanda e
non un'ipotesi.
