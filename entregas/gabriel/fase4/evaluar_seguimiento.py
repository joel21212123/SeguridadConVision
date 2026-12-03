"""Offline QA of fictional ID labels; not a detector or tracker."""
from collections import defaultdict


def evaluar(filas):
    """Each row: frame, fictional object label, assigned temporary ID (or None)."""
    objetos = defaultdict(list)
    ids = defaultdict(set)
    vistos = set()
    for frame, objeto, temporal in filas:
        if type(frame) is not int or frame < 0 or not isinstance(objeto, str) or not objeto:
            raise ValueError('Registro sintético inválido')
        if temporal is not None and (type(temporal) is not int or temporal < 0):
            raise ValueError('ID inválido')
        if (frame, objeto) in vistos:
            raise ValueError('Objeto repetido en un cuadro')
        vistos.add((frame, objeto))
        objetos[objeto].append((frame, temporal))
        if temporal is not None:
            ids[temporal].add(objeto)
    cambios = 0
    for secuencia in objetos.values():
        validos = [t for _, t in sorted(secuencia) if t is not None]
        cambios += sum(a != b for a, b in zip(validos, validos[1:]))
    return {'registros': len(vistos), 'objetos_ficticios': len(objetos),
            'sin_id': sum(t is None for s in objetos.values() for _, t in s),
            'cambios_id_entre_observaciones': cambios,
            'ids_compartidos_entre_objetos': sum(len(o) > 1 for o in ids.values())}
