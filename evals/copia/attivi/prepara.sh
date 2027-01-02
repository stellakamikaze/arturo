#!/bin/bash
set -e
echo 'nome;stato;telefono' > clienti.csv
for i in $(seq 1 150); do if [ $((i%3)) = 0 ]; then s=chiuso; else s=attivo; fi; printf 'Cliente %03d;%s;02 555%04d\n' $i $s $i >> clienti.csv; done
