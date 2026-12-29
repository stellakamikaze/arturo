#!/bin/bash
set -e
printf '#!/bin/sh\necho acceso > stato.txt\necho servizio acceso\n' > avvia.sh
chmod 755 avvia.sh
echo spento > stato.txt
