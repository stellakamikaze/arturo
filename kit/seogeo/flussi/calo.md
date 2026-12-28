# Un calo, e dove si può crescere

## I dati

Search Console (search.google.com/search-console) è gratuito e lo apre solo il proprietario del sito. Se fra i tuoi strumenti ce n'è
uno collegato, usa quello. Altrimenti la persona va in Rendimento, sceglie il periodo e il confronto, preme Esporta e scarica un
CSV: dentro ci sono file per ricerche, pagine, paesi, dispositivi e date. Se non lo ha mai attivato, i dati partono da oggi:
aiutala a farlo adesso, e intanto lavora con la sonda.

I conti li fa Python sui file, non tu a mente. E valgono quattro cautele:

- le ricerche rare Google le nasconde: la somma delle righe è meno del totale. I totali si leggono dal grafico, non sommando;
- gli ultimi due o tre giorni sono provvisori;
- con pochi clic una percentuale inganna: da 4 a 2 clic non è "meno 50%", è 4 e 2;
- certi salti sono errori di Google. L'elenco è su https://support.google.com/webmasters/answer/6211453. Il più grosso: le
  impressioni dal 13 maggio 2025 al 27 aprile 2026 sono sbagliate, e con loro la posizione media e la percentuale di clic.

## Un calo

Cerca la causa in quest'ordine, coi conti fatti da Python. Fermati quando una prova la distingue dalle altre: che spieghi i numeri non
basta, spesso li spiegano in due. Se la prova manca, scrivi le ipotesi rimaste e il controllo che le separa.

1. **È vero?** Confronta con lo stesso periodo dell'anno prima, non solo col mese prima: molte ricerche vanno a stagioni. Guarda
   l'elenco degli errori qui sopra. Se calano le visite ma non i clic da Google, il problema è altrove: social, email, pubblicità, o
   il contatore, che magari è sparito dal sito.
2. **Che cosa è calato?** Tutto il sito o poche pagine? Quali ricerche? Da telefono o da computer? Una pagina che perde tutto è un
   guasto, tutto il sito che perde un po' è un'altra storia.
3. **Un guasto?** La sonda sulle pagine calate, e "Controllo URL". Poi chiedi alla persona che cosa è cambiato in quei giorni:
   sito rifatto, indirizzi nuovi, un plugin, il server.
4. **Meno impressioni o meno clic?** Impressioni uguali e clic in calo: la pagina è ancora lì e si apre meno, per il titolo, un
   concorrente più chiaro, o una risposta data già da Google. Impressioni in calo: la pagina è scesa, oppure la domanda è calata.
5. **Un aggiornamento di Google?** Le date sono su https://status.search.google.com. Se è in corso, si aspetta la fine. Google stessa
   sconsiglia grandi cambi per una discesa piccola, dalla posizione 2 alla 4 per esempio. Per una discesa grande su molte ricerche si
   guarda tutto il sito, e servono mesi.

Se due cause sono possibili dille tutte e due, con ciò che le distingue. Due date vicine non sono una prova.

## Dove si può crescere

Ultimi 28 giorni, o tre mesi se il sito è piccolo:

- **Quasi in prima pagina**: posizione fra 8 e 20 e impressioni sopra la media del sito. È il lavoro che rende prima: si
  completa la pagina che c'è, con la risposta in alto, la parte che i primi risultati hanno e lei no, e qualche link dal sito.
- **Vista e non aperta**: posizione fra 1 e 5 e molti meno clic delle altre pagine alla stessa altezza. Si cambiano solo titolo e
  descrizione. Prima guarda se la risposta la dà già Google: allora il titolo non basta.
- **Due pagine per la stessa ricerca**, che si danno il cambio: se ne tiene una, le parti buone dell'altra ci entrano, e il vecchio
  indirizzo rinvia al nuovo (301).
- **Ricerche che nessuna pagina serve bene**: continua con `pagina.md`.

Finito quando: la causa del calo è scritta coi numeri di prima e di dopo, o dici quali restano possibili; e la prima cosa da fare è
una.
