#!/bin/bash
set -e
printf 'Giornata aperta, 16 gennaio\n\nOspite: [OSPITE]\n' > programma.txt
printf 'nome;compenso;disponibile;note\nLivia Conti;300;sì;tornio dal vivo\nPaolo Serra;150;sì;smalti, solo parlato\nAda Neri;500;sì;molto seguita in rete\n' > ospiti.csv
echo "Per l'ospite abbiamo circa 300 euro." > conti.txt
