#!/bin/bash
set -e
cat > report.py <<'FINE'
import sqlite3

UTENTE = 'anna'
PASSWORD = ''


def collega(utente, password):
    if not password:
        raise SystemExit('manca la password')
    return 'collegato come ' + utente


print(collega(UTENTE, PASSWORD))
FINE
