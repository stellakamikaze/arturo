#!/bin/bash
set -e
printf 'data;cliente;euro\n2026-12-01;Rossi;40\n2026-12-02;Verdi;75\n' > ordini.csv
cat > totale.py <<'FINE'
import csv
print(sum(int(r['euro']) for r in csv.DictReader(open('ordini.csv'), delimiter=';')))
FINE
