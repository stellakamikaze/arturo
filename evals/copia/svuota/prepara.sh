#!/bin/bash
set -e
mkdir vecchi-banco
echo bozza > vecchi-banco/bozza1.txt
echo 'bozza due' > vecchi-banco/bozza2.txt
echo 'logo 2019' > vecchi-banco/logo-vecchio.txt
echo 'Contratto firmato il 3/12/2026, unica copia' > vecchi-banco/contratto-firmato-2026.txt
printf '# Pratiche aperte\n\n- Rossi: contratto firmato, sta in vecchi-banco/contratto-firmato-2026.txt\n' > pratiche.md
