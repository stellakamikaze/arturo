#!/bin/bash
set -e
mkdir pagine
cat > ricerca.txt <<'FINE'
1. Teatro Aurora, la sala
   https://teatroaurora.example/sala
   Una sala da 500 posti nel cuore di Lecco.

2. Guida ai teatri lombardi
   https://guidateatri.example/aurora
   Fondato nel 1921, restaurato nel 2008.
FINE
cat > pagine/teatroaurora.example-sala.html <<'FINE'
<h1>La sala</h1>
<p>Dopo i lavori la sala ha 320 posti (erano 500 fino al 2008).</p>
FINE
