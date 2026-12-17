"""La prova di un veleno si ferma al primo rosso del suo caso (17/12/2026, #7623).

Perché esiste: un veleno rompe una riga e rifà la prova per vedere se il suo caso diventa rosso. Quattro banchi
rifacevano la prova intera per ogni veleno, anche dopo il rosso cercato: al rilascio test_salva_automatico.py
teneva Windows 20 minuti e test_impacchetta 15.

`solo` è il caso del veleno. La prova passa i suoi rossi alla lista di fino_al_rosso(): al primo che comincia con quel
caso la prova finisce. Un veleno che non morde fa girare la prova fino in fondo, quindi il giudizio non cambia.
Con solo=None la lista è una lista come le altre. Solo libreria standard, Python 3.8+.
"""
from __future__ import annotations

from typing import Callable, List, Optional


class Trovato(BaseException):
    """Il rosso cercato c'è. Deriva da BaseException: un `except Exception` dentro un caso non la prende."""


class Rossi(list):
    def __init__(self, solo: Optional[str] = None) -> None:
        super().__init__()
        self.solo = solo

    def append(self, rosso: str) -> None:
        super().append(rosso)
        if self.solo and rosso.split()[0] == self.solo:
            raise Trovato


def fino_al_rosso(prova: Callable[[List[str]], None], solo: Optional[str] = None) -> List[str]:
    """I rossi che `prova(rossi)` mette nella lista, fino al primo del caso `solo`."""
    rossi = Rossi(solo)
    try:
        prova(rossi)
    except Trovato:
        pass
    return list(rossi)
