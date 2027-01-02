#!/bin/bash
set -e
printf 'Gentile signora,\n\nle confermo l%sincontro di lunedì.\n\nAnna\n' "'" > lettera.txt
printf '.claude/\n' > .gitignore
git init -q
git config user.name Anna
git config user.email anna@esempio.it
git add -A
git commit -qm inizio
git init -q --bare .copia.git
printf '.copia.git\n' >> .git/info/exclude
git remote add origin ./.copia.git
git push -qu origin HEAD
printf 'Gentile signora,\n\nle confermo l%sincontro di martedì.\n\nAnna\n' "'" > lettera.txt
