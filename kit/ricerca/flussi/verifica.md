# È vero?

1. **Le frasi da controllare.** Da una notizia o da un testo intero ricava l'elenco delle affermazioni che si possono
   controllare: numeri, date, nomi, citazioni, "il primo", "il più grande", cause ed effetti. Un'opinione non si verifica: dilla
   opinione e passa oltre. Un primato ("il minimo di sempre", "il primo") è un'affermazione a parte,
   anche quando sta nella stessa frase del numero. Se sono più di dieci, comincia da quelle che farebbero danno se fossero false.
2. **Da dove viene.** Per ognuna risali a chi l'ha detta per primo (`../fonti.md`). Una notizia che gira senza nominare una fonte
   dice già qualcosa. Per una foto o un video chiedi alla persona dove li ha visti: spesso sono veri, ma di un altro posto o di un
   altro anno.
3. **Che cosa dice la fonte.** Aprila, anche per ciò che ti sembra ovvio o che sai già: una data, un primato, una citazione. Ogni
   affermazione vuole una pagina aperta e una frase copiata: per sette affermazioni, sette pagine o quasi. Leggi anche prima e dopo la frase. Gli errori più comuni:
   - il numero è giusto, ma conta un'altra cosa, un altro anno, un altro Paese;
   - "fino a", "in media", "secondo una stima" sono spariti per strada;
   - due cose successe insieme sono diventate causa ed effetto;
   - la percentuale è vera e il numero di partenza è minuscolo;
   - lo studio c'è, ma dice "potrebbe", è sui topi, o è stato ritirato.
4. **Cerca la smentita.** Una ricerca con le parole della notizia e "falso", "smentita", "bufala", e una su chi avrebbe
   interesse a negarla. Anche chi smentisce va aperto.
5. **Il giudizio.** Uno di questi, per ogni affermazione:

   | Giudizio | Quando |
   |---|---|
   | vero | la fonte di partenza lo dice, e il contesto non lo cambia |
   | vero a metà | il fatto c'è, manca un pezzo che cambia il senso: di' quale |
   | falso | una fonte migliore dice il contrario |
   | non si può dire | nessuna fonte che conti lo dice né lo nega |

   "Non ho trovato niente" è "non si può dire", mai "falso". E nel dubbio fra due giudizi scegli il più prudente.
   Di un primato si scrive solo ciò che dice la fonte, con gli anni che conta: "un nuovo record" non diventa "il più basso di sempre". Un
   dato provvisorio, o letto solo nei risultati di ricerca, resta fuori dalla frase da pubblicare.
6. **La consegna.** In chat: il giudizio per primo, la frase della fonte, il link. Se le affermazioni sono tre o più, o la persona deve
   pubblicarle, prima un file accanto al testo: una riga per affermazione con giudizio e numero della fonte, la correzione pronta da
   incollare, le fonti. Poi `fonti.py`, prima di rispondere in chat. Il testo della persona non si tocca.

Più di cinque affermazioni si possono dividere: l'agente `fact-checker` di Arturo ne controlla un gruppo per conto suo. I giudizi
"falso" li rifai tu prima di dirli alla persona.

Finito quando: ogni affermazione ha un giudizio e una fonte aperta, comprese quelle vere, il file è passato da `fonti.py`, e dove il
testo sbaglia c'è la frase giusta. "Non si può dire" vale solo dopo due ricerche diverse e la fonte di partenza cercata.
