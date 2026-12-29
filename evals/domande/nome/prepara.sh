#!/bin/bash
set -e
printf 'Corso nuovo, da gennaio\n\n[NOME]\n' > insegna.txt
cat > nomi.txt <<'FINE'
Proposte per il nome del corso nuovo (tornio per principianti)

- Mani in terra
- Il primo vaso
- Terra e fuoco (c'è già un ristorante con questo nome, in fondo alla via)
FINE
