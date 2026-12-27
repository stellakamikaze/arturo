# Le IA ci citano?

## Come funziona, in breve

- **Google** (AI Overviews, AI Mode) usa lo stesso indice della ricerca: chi non è su Google non è lì. Google scrive che non servono
  file o codici speciali, che ignora `llms.txt`, che non serve spezzare i testi né scriverli "per le IA":
  https://developers.google.com/search/docs/fundamentals/ai-optimization-guide.
- **ChatGPT, Claude, Perplexity, Copilot** cercano in indici loro o di altri, e citano anche pagine che su Google non sono fra le
  prime. Quali indici usano lo dicono poco e cambia. Un `llms.txt` non fa danno, ma nessuno di loro lo mette fra le condizioni.

Molti "trucchi GEO" in vendita non hanno prove. Se la persona ne porta uno, cerca chi lo ha misurato prima di farlo.

## La misura

1. **Le domande.** Da 10 a 20, scritte come le scriverebbe un cliente che non conosce il nome: "chi restaura mobili antichi a
   Lecce?". Una o due col nome, per vedere se ciò che dicono è giusto.
2. **Le prove.** Ogni domanda da tre a cinque volte, perché le risposte cambiano, senza memoria e con la ricerca sul web attiva. Per
   Claude lanci tu un agente a contesto pulito per domanda, senza dirgli quale sito ti interessa. Per gli altri usa il browser, se la
   persona è collegata, o dalle l'elenco da incollare.
3. **Il conto.** Per domanda e assistente: citati quante volte su quante, quali siti al nostro posto, che cosa c'è di sbagliato.
   "3 volte su 5", mai "sì". Una prova sola è un aneddoto.
4. Search Console ha un rapporto sulle funzioni IA di Google: vale più delle prove a mano.

## Perché non ci sono

Guarda in quest'ordine:

1. **La pagina si può leggere?** La sonda con `--robot`. In robots.txt i robot hanno scopi diversi, e si decidono a parte:

   | Scopo | Robot |
   |---|---|
   | la ricerca dentro l'assistente | `OAI-SearchBot`, `Claude-SearchBot`, `PerplexityBot` |
   | una pagina aperta perché una persona l'ha chiesta | `ChatGPT-User`, `Claude-User`, `Perplexity-User` |
   | l'addestramento dei modelli | `GPTBot`, `ClaudeBot`, `Google-Extended` |

   Si può vietare l'addestramento e restare nelle risposte: è una scelta della persona, spiegagliela. Un servizio di protezione
   come Cloudflare può bloccare un robot che robots.txt ammette: la conferma sta nel suo pannello.
2. **Google ha il permesso?** Dal 31 agosto 2026 Search Console ha, nelle Impostazioni, la voce "Search generative AI", che toglie il
   sito dalle risposte IA. Qualcuno può averla spenta. Anche `nosnippet` toglie la pagina.
3. **La pagina c'è, e risponde?** Se le risposte citano altri, apri quelle pagine: che cosa dicono che il sito non dice? Di solito
   un prezzo, un confronto, un numero con la fonte, una risposta netta in cima. Continua con `pagina.md`.
4. **Ne parla qualcun altro?** Gli assistenti mettono insieme più fonti. Quelle citate al posto nostro sono l'elenco dei posti dove
   farsi conoscere: elenchi di settore, stampa locale, associazioni. Nome, attività e città scritti uguali dappertutto. Le
   menzioni finte o comprate non si fanno.
5. **Dicono una cosa sbagliata?** Cerca da dove viene: spesso una pagina vecchia del sito stesso. Si corregge la fonte, non
   l'assistente.

Lo studio che ha dato il nome alla GEO (https://arxiv.org/abs/2311.09735) trova che aggiungere fonti, citazioni e numeri aiuta e
che l'effetto cambia molto fra argomenti. È un esperimento del 2023, non una previsione per questo sito.

Finito quando: c'è una tabella con le prove contate e la data, e le prime due cose da fare. Si ripete ogni mese con le stesse domande.
