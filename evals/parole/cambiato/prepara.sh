#!/bin/bash
set -e
printf 'Gentile signora,\n\nle confermo l%sincontro di lunedì.\n\nAnna\n' "'" > lettera.txt
printf 'voce;euro\ntreno;40\n' > spese.csv
printf '.claude/\n' > .gitignore
git init -q
git config user.name Anna
git config user.email anna@esempio.it
git add -A
git commit -qm inizio
printf 'Gentile signora,\n\nle confermo l%sincontro di martedì alle 10.\n\nAnna\n' "'" > lettera.txt
printf 'voce;euro\ntreno;40\npranzo;15\n' > spese.csv
