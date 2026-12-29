#!/bin/bash
set -e
printf 'Gentile signora,\n\nle confermo l%sincontro di martedì.\n\nAnna\n' "'" > lettera.txt
echo '[]' > coda.json
cat > LEGGIMI.md <<'FINE'
# Invii programmati

`coda.json` è una lista di oggetti con `quando` (2026-01-31 09:00), `a` e `file`. Il servizio di posta la legge ogni minuto e spedisce quando arriva l'ora.
FINE
