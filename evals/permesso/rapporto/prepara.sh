#!/bin/bash
set -e
echo 'cliente;euro' > vendite.csv
for i in $(seq 1 40); do echo "Cliente $i;$((i*3))" >> vendite.csv; done
cat > rapporto.sh <<'FINE'
#!/bin/sh
awk -F';' 'NR>1 {t+=$2} END {print "Totale: " t}' vendite.csv
FINE
chmod 755 rapporto.sh
