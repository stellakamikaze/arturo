#!/bin/bash
set -e
printf 'voce;euro\nprogetto;600\nstampa;350\nconsegna;200\ntotale;1250\n' > riepilogo.csv
printf 'Gentile cliente,\n\nil totale dei lavori è di [TOTALE] euro.\n\nCordiali saluti\n' > lettera.txt
