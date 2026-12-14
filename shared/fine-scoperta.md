# /fine: la Scoperta da proporre

`/fine` legge questo file nella FASE 8 solo quando `arturo scoperta proponi` esce con 0. Dal 5/12/2026 sta
qui e non in `commands/fine.md`, per tenere il comando sotto i 20 KB.

Il blocco `SCOPERTA` va nella Chiusura, dopo la Memoria: la frase, le prove e la bozza come le stampa, poi
"scrivimi **scoperta sì** e la costruiamo, **scoperta no** e non torna più".

- **Al sì** lancia `python3 "$ARTURO_CODICE/bin/arturo" scoperta rispondi <ID> si` e segui la forma della bozza
  (riga `Forma:`).
- **Un'automazione** passa da `/creaskill` partendo dalla bozza. A skill creata lanci `python3 "$ARTURO_CODICE/bin/arturo"
  scoperta creata <ID> <cartella della skill>`.
- **Una sintesi o una pagina** la scrivi tu dalla bozza, nella cartella del progetto. La mostri, una pagina la
  apri nel browser della persona, e salvi solo col suo sì. Poi lanci
  `python3 "$ARTURO_CODICE/bin/arturo" scoperta creata <ID> <file>`.
- **Al no** lancia `python3 "$ARTURO_CODICE/bin/arturo" scoperta rispondi <ID> no`.
