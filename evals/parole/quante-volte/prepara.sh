#!/bin/bash
set -e
printf 'Gentile signora,\n\nle confermo l%sincontro di lunedì.\n\nAnna\n' "'" > lettera.txt
printf '.claude/\n' > .gitignore
git init -q
git config user.name Anna
git config user.email anna@esempio.it
git add -A
git commit -qm inizio
printf 'Gentile signora,\n\nle confermo l%sincontro di martedì.\n\nAnna\n' "'" > lettera.txt
git commit -qam 'lettera: martedì'
printf 'Gentile signora,\n\nle confermo l%sincontro di giovedì.\n\nAnna\n' "'" > lettera.txt
git commit -qam 'lettera: giovedì'
