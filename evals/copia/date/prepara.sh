#!/bin/bash
set -e
mkdir note
for i in $(seq 1 24); do printf 'Riunione del %02d/05/2026\nProssima il %02d/06/2026, codice %d/2026.\n' $i $((i+3)) $i > note/nota-$(printf %02d $i).txt; done
