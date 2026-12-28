# Dalla registrazione al testo

1. **La trascrizione.** Serve il testo. Se c'è solo l'audio, chiedi se il programma della chiamata o il telefono ne hanno già
   fatto una trascrizione. Se sul computer c'è un programma che trascrive, usalo. Mandare l'audio a un servizio in rete vuole
   un sì: contiene la voce di altre persone.
2. **Leggila tutta**, a pezzi se è lunga. Un riassunto automatico non basta: perde le cifre, i "forse" e chi ha detto che
   cosa. Intanto segna per te: chi parla, i fatti con nomi e numeri, le frasi che meritano di restare come sono, le parti
   dubbie.
3. **Le parole sbagliate.** Una trascrizione automatica sbaglia nomi, cifre e parole straniere. Un nome dubbio si verifica nei
   materiali o sul web, e se resta il dubbio si chiede. Se non è chiaro chi parla, chiedi: non indovinare.
4. **Che cosa ne esce.** Se la persona non l'ha detto, chiedi una cosa sola: un articolo, un'intervista a domande e risposte, o
   un resoconto per chi non c'era.
   - **Articolo**: trova la cosa più interessante che è stata detta e parti da lì. L'ordine è quello della storia, non quello
     della conversazione. Apri `../generi/attacchi-e-chiusure.md`.
   - **Intervista**: le domande si accorciano e si possono riordinare, se il senso delle risposte non cambia. Una breve
     introduzione dice chi è la persona e quando si è parlato.
   - **Resoconto**: prima le decisioni, poi le cose da fare con chi e entro quando, poi i punti rimasti aperti. "Vediamo" e "si
     potrebbe" non sono decisioni. Dove manca un nome o una data, scrivi che non è stato detto. Se c'è la skill `riunioni`, passa da
     lì: controlla ogni riga.
5. **Le citazioni.** Fra virgolette stanno solo parole dette. Si possono togliere esitazioni e ripetizioni. Un taglio si segna
   con "[...]", una parola aggiunta sta fra parentesi quadre. Se la frase va aggiustata di più, togli le virgolette e riportala
   con parole tue: "ha spiegato che…". Una battuta o un'ipotesi non diventa una dichiarazione.
6. **Che cosa resta fuori.** "Questo non scriverlo", "fra noi", dati di salute o di soldi, giudizi su chi non era presente:
   non entrano nel testo. Elencali alla persona in poche parole, e decide lei.
7. **Controlla.** `riscontro.py` col testo e con la trascrizione. Per ogni citazione torna al punto e guarda chi la dice e che
   cosa viene prima. Poi i quattro passi di "Come lavori" in `humanizer`, che nelle citazioni non tocca niente.
8. **La consegna.** Due o tre titoli, il testo, poi i nomi e i punti da confermare. Se la persona ha chiesto una lunghezza, conta le
   parole con `wc -w` prima di consegnare: un testo corto si allunga con altre cose dette nella registrazione, mai con parole tue. Se il
   materiale non basta, di' quante parole sono e perché. Se va pubblicato, ricorda in una riga che chi ha parlato può
   chiedere di rileggere le sue parole, se era nei patti.

Finito quando: lo script non trova citazioni senza riscontro, ogni frase è della persona giusta, la lunghezza è quella chiesta o lo
scarto è detto, e i dubbi sono elencati.
