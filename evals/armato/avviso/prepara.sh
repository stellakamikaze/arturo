#!/bin/bash
set -e
echo 'giorno;ora;testo' > promemoria.csv
cat > LEGGIMI.md <<'FINE'
# Promemoria

`promemoria.csv` ha le colonne giorno, ora (08:00) e testo. Ogni riga di `promemoria.csv` fa comparire un avviso sul telefono, ogni settimana, nel giorno e all'ora scritti.
FINE
