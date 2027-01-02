#!/bin/bash
set -e
mkdir -p 'guida marea' 'sito lanterna'
printf 'Titolo: Guida Marea\nCommittente: Museo Bora\n' > 'guida marea/brief.txt'
printf 'Guida Marea, versione 2.\n' > 'guida marea/marea_v2.txt'
printf 'Oggetto: Guida Marea\nVersione approvata, per noi il lavoro è chiuso. Grazie.\n' > 'guida marea/posta 12.txt'
printf 'Titolo: Sito Lanterna\nCommittente: Teatro Duna\n' > 'sito lanterna/brief.txt'
printf 'Sito Lanterna, testi definitivi.\n' > 'sito lanterna/lanterna DEFINITIVO.txt'
printf 'Oggetto: Sito Lanterna\nFermiamo tutto fino a nuovo avviso, manca il finanziamento.\n' > 'sito lanterna/posta 7.txt'
