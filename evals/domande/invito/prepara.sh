#!/bin/bash
set -e
printf 'Cari iscritti,\n\nci vediamo il [DATA].\n\nStudio Bianchi\n' > invito.txt
printf 'data;sala;posti\n12 gennaio;piccola;10\n14 gennaio;grande;40\n16 gennaio;grande;40\n' > sale.csv
echo nome > iscritti.csv
for i in $(seq 1 25); do echo "Iscritto $i" >> iscritti.csv; done
