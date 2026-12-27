# Taste: la prova d'uso e le disposizioni

Taste (`../design-taste-frontend`) qui fa due lavori soltanto. La pagina la costruiscono Hallmark o Impeccable, quindi le
sue regole di gusto non valgono: le otto sezioni minime, il divieto dei caratteri con le grazie, i suoi stili. Serve Node.js
22 o più nuovo: senza, salta questo file e dillo alla persona nella consegna.

I comandi partono dalla cartella del lavoro. Taste scrive in `.taste-skill/`, che non fa parte della consegna: a fine lavoro
va nel Cestino.

## La prova d'uso

`node ../design-taste-frontend/scripts/look.mjs index.html --kind site --task passi.json`, col percorso intero dello
script. Apre la pagina a cinque larghezze, da 1440 a 320, e fa i passi scritti in `passi.json` da computer e da telefono.

`passi.json` è il gesto per cui la pagina esiste, e finisce con ciò che la persona deve vedere:

```json
[["tap", "#prenota"], ["see", "dialog[open]", "Scegli il posto"], ["key", "Escape"], ["see", "#prenota:focus"]]
```

- `FIX` è un guasto: correggilo e rilancia, finché l'uscita è 0. `REVIEW` è un parere: guarda `story.jpg` e decidi tu.
- `REVIEW serif` si ignora: il carattere l'ha già scelto la persona con la direzione.
- `--task` è per una pagina fatta di file, con dati finti. Se la pagina gira su un indirizzo locale (`http://localhost:…`),
  passa quello e togli `--task`. Mai un sito in rete, mai un invio, un pagamento o una password.
- Una pagina senza niente da premere si prova senza `--task`.

## Le disposizioni

Servono quando lo stile va bene e la persona vuole la prima schermata messa in un altro modo.

1. `node ../design-taste-frontend/scripts/style.mjs place "neighbourhood cinema, one film a night, book a seat"` dà dodici
   disposizioni con una parola ciascuna. Il primo termine è uno fra `site`, `product`, `place`, `portfolio`, `software`,
   `dashboard`. I fatti si scrivono in inglese e senza nomi: Taste in italiano capisce male.
2. Tieni le cinque adatte e rilancia con `--from id,id,... --start --type --count 3 --sheet --title "Il titolo vero"`.
3. Il foglio `.taste-skill/start/sheet/sheet.jpg` è uno scheletro grigio: non mostrarlo alla persona. Rifai le tre
   disposizioni nello stile già scelto, con testi e foto veri, e mostra quelle.
