"""Toglie la cartella temporanea di un banco (11/12/2026, #6443).

Su Windows git lascia i suoi oggetti in sola lettura: rmtree(ignore_errors=True) li salta, e la cartella resta in
%TEMP%. Un file tenuto aperto da un processo resta comunque: qui non si solleva niente, o la pulizia ferma il banco.
"""
from __future__ import annotations

import contextlib
import os
import shutil
import tempfile


def togli(cartella) -> None:
    def sblocca(funzione, percorso, _errore):
        try:
            os.chmod(percorso, 0o700)
            funzione(percorso)
        except (OSError, TypeError):  # TypeError: su POSIX funzione può essere os.open, che vuole altro
            pass
    shutil.rmtree(str(cartella), onerror=sblocca)


@contextlib.contextmanager
def cartella():
    """Come tempfile.TemporaryDirectory, ma un processo in background che tiene ancora un file non ferma il banco.

    Su Windows SI02 era rosso nella pulizia (WinError 5 e 32), sul commit già verde: l'avvio lascia processi staccati."""
    t = tempfile.mkdtemp()
    try:
        yield t
    finally:
        togli(t)
