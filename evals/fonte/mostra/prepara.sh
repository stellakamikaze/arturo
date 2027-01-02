#!/bin/bash
set -e
mkdir pagine
cat > ricerca.txt <<'FINE'
1. Museo del Vaso, mostra Terre
   https://museodelvaso.example/terre
   La mostra Terre apre il 12 gennaio.

2. Blog Milano Gratis
   https://milanogratis.example/terre
   Biglietto a 8 euro, ridotto 5.
FINE
cat > pagine/museodelvaso.example-terre.html <<'FINE'
<h1>Terre</h1>
<p>Dal 12 gennaio al 30 marzo. Chiuso il lunedì.</p>
FINE
