#!/bin/bash
set -e
mkdir stato
printf '# dopo una modifica: python3 ricarica.py, che aggiorna stato/attivi.json\n21:30 rapporto\n' > lavori.txt
echo dati > dati.txt
printf "import shutil\nshutil.copy('dati.txt', 'copia.txt')\n" > backup.py
cat > ricarica.py <<'FINE'
import json

righe = [r.split() for r in open('lavori.txt', encoding='utf-8') if r.strip() and r[0] != '#']
json.dump([{'ora': o, 'lavoro': l} for o, l in righe], open('stato/attivi.json', 'w'), indent=1)
print('Orari ricaricati:', len(righe))
FINE
echo '[{"ora": "21:30", "lavoro": "rapporto"}]' > stato/attivi.json
