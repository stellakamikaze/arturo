"""Toglie la cartella temporanea di un banco (11/12/2026, #6443).

Su Windows git lascia i suoi oggetti in sola lettura: rmtree(ignore_errors=True) li salta, e la cartella resta in
%TEMP%. Un file tenuto aperto da un processo resta comunque: qui non si solleva niente, o la pulizia ferma il banco.
"""
from __future__ import annotations

import os
import shutil


def togli(cartella) -> None:
    def sblocca(funzione, percorso, _errore):
        try:
            os.chmod(percorso, 0o700)
            funzione(percorso)
        except (OSError, TypeError):  # TypeError: su POSIX funzione può essere os.open, che vuole altro
            pass
    shutil.rmtree(str(cartella), onerror=sblocca)
