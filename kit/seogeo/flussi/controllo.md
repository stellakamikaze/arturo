# Che cosa non va

1. **Lancia la sonda, prima di aprire i file del sito**, sull'indirizzo che la persona ha dato, o con `--sola` sulla pagina di cui si
   parla. Vale anche per un'anteprima sul computer (`http://127.0.0.1:…`, `http://localhost:…`): leggere i file non la sostituisce.
   Se la persona nomina una pagina che non si trova, parti da quella. Per un sito grande `--pagine 30`. Se il sito è suo, aggiungi
   `--robot`: prova anche coi nomi dei robot delle IA, che molti servizi di protezione bloccano senza dirlo.
2. **Se non si legge** (NON LETTA sulla home), apri nel browser la home, `/robots.txt` e `/sitemap.xml`, se la persona lo ha
   collegato. Altrimenti dille che il controllo è a metà, e che cosa manca.
3. **Google la conosce?** Se Search Console è collegato o la persona ci può entrare, "Controllo URL" dice se una pagina è
   nell'indice e perché no: è la risposta che conta. Senza, cerca `site:esempio.it` nel browser: vedere la pagina prova che c'è,
   non vederla non prova niente. Un sito nato da poche settimane può non essere ancora stato letto.
4. **Traduci i rossi e i gialli** con `../tecnica.md`. Per ognuno chiediti se è voluto: una pagina "grazie per l'ordine" fuori
   dalla ricerca va bene così, la home no. Un sito intero con `noindex` spesso ha ancora acceso l'interruttore dei lavori in
   corso: in WordPress è in Impostazioni, Lettura.
5. **Leggi la home e due pagine interne come chi cerca.** Quelle che la sonda non ha controllato, come succede se il sito non ha una
   sitemap, passale con `--sola`, una per volta. In tre righe si capisce che cosa offre, a chi e dove? C'è una pagina per ogni
   cosa che la persona vende o fa, o sta tutto in una? Il testo è dentro un'immagine? Spesso il sito è a posto e manca la pagina
   che risponde alla ricerca: allora continua con `pagina.md`.
6. **La velocità**, se la persona la nomina o il sito si apre piano: pagespeed.web.dev, gratuito, nel browser. Contano i dati
   "degli utenti reali", se ci sono; il voto della prova simulata cambia a ogni giro.
7. **La consegna** è quella della guida. Se la correzione tocca chi ha fatto il sito, prepara il messaggio da mandargli: problema,
   prova, che cosa chiedere.

Per il sito di un altro, un concorrente per esempio, guarda ciò che è pubblico e niente di più: senza `--robot`.

Finito quando: la sonda ha letto la home e le pagine di cui parli, ogni rosso è spiegato o corretto, e la persona sa qual è la prima
cosa da fare.
