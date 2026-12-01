"""I veleni di un banco in più processi (1/12/2026).

Perché esiste: i veleni di impacchetta, migra e chiusura del plugin rifanno una prova vera per ogni copia
rotta, 28-37 volte di fila, e valevano dai 4 ai 10 minuti per banco nella CI. Ogni copia rotta è
indipendente: qui girano in più processi, ognuno con il suo os.environ e il suo sys.path (i banchi li
cambiano, i thread se li pesterebbero). L'ordine dei risultati resta quello della lista.

ARTURO_VELENI_LAVORI sceglie quanti processi; il default è 2, perché il gate fa già girare più banchi
insieme. Con 1 i veleni girano in fila nel processo del banco, come prima.
"""
from __future__ import annotations

import os
from concurrent.futures import ProcessPoolExecutor
from typing import Callable, List, TypeVar

T = TypeVar("T")


def lavori() -> int:
    try:
        return max(1, int(os.environ.get("ARTURO_VELENI_LAVORI") or 2))
    except ValueError:
        return 2


def in_parallelo(fn: Callable[[int], T], quanti: int) -> List[T]:
    """fn(0) ... fn(quanti - 1), in ordine. fn deve stare al primo livello di un modulo (si passa a un altro
    processo): per legare argomenti usa functools.partial."""
    n = min(lavori(), quanti)
    if n <= 1:
        return [fn(i) for i in range(quanti)]
    with ProcessPoolExecutor(max_workers=n) as ex:
        return list(ex.map(fn, range(quanti)))
