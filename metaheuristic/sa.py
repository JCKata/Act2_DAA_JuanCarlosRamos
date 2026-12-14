"""Recocido simulado multiobjetivo (MOSA) con archivo de Pareto.

Se lanzan K cadenas de recocido; cada una minimiza una escalarización distinta
    f_w(x) = w1·d̂(x) + w2·r̂(x) + w3·ĉ(x)
con pesos w aleatorios (Monte Carlo sobre el simplex de pesos). Todas las
soluciones factibles visitadas se ofrecen a un archivo de no dominadas, acotado
con la distancia de apiñamiento (crowding distance) de NSGA-II.
Vecindario: inversión 2-opt, reinserción de un destino o intercambio de dos.
Enfriamiento geométrico T_{k+1} = α·T_k, de T0 a T0·10⁻³.
"""
import math
import random

from common.evaluacion import Evaluador
from common.pareto import Archivo
from geo_heuristic import geo

CADENAS = 8
ITER_POR_DESTINO = 1000
CAPACIDAD_ARCHIVO = 60


def vecino(orden, rng):
    s = list(orden)
    n = len(s)
    r = rng.random()
    i, j = sorted(rng.sample(range(n), 2))
    if r < 0.5:
        s[i:j + 1] = reversed(s[i:j + 1])
    elif r < 0.8:
        v = s.pop(i)
        s.insert(j, v)
    else:
        s[i], s[j] = s[j], s[i]
    return s


def resolver(inst, semilla=0, cadenas=CADENAS, iter_por_destino=ITER_POR_DESTINO, inicial=None):
    rng = random.Random(semilla)
    ev = Evaluador(inst)
    archivo = Archivo(capacidad=CAPACIDAD_ARCHIVO)

    # Soluciones de partida: las de la heurística geométrica (refinamiento)
    if inicial is None:
        inicial, _ = geo.resolver(inst)
    semillas = [orden for _, orden in inicial.sol] or [rng.sample(inst.ids_destinos, inst.N)]
    for obj, orden in inicial.sol:
        archivo.anadir(obj, orden)

    # Escalas de normalización
    ref = [max(o[k] for o, _ in inicial.sol) for k in range(3)] if inicial.sol else [1, 1, 1]
    escala = [max(r, 1e-9) for r in ref]
    escala[2] = max(ref[2], 1.0)

    iteraciones = iter_por_destino * inst.N
    for k in range(cadenas):
        w = [-math.log(rng.random()) for _ in range(3)]   # pesos uniformes en el simplex
        w = [x / sum(w) for x in w]

        def f(obj):
            return sum(wi * o / e for wi, o, e in zip(w, obj, escala))

        actual = list(rng.choice(semillas))
        obj_act, _ = ev.evaluar(actual)
        f_act = f(obj_act)
        # Temperatura inicial: aceptar con prob. 0,5 un empeoramiento medio
        empeoramientos = []
        for _ in range(30):
            o, _ = ev.evaluar(vecino(actual, rng))
            if o is not None and f(o) > f_act:
                empeoramientos.append(f(o) - f_act)
        T0 = (sum(empeoramientos) / len(empeoramientos) if empeoramientos else 0.01) / math.log(2)
        alfa = (1e-3) ** (1 / iteraciones)
        T = T0
        for _ in range(iteraciones):
            cand = vecino(actual, rng)
            obj_c, _ = ev.evaluar(cand)
            if obj_c is not None:
                f_c = f(obj_c)
                if f_c <= f_act or rng.random() < math.exp(-(f_c - f_act) / T):
                    actual, f_act = cand, f_c
                archivo.anadir(obj_c, cand)
            T *= alfa
    return archivo, {"evaluaciones": ev.evaluaciones}
