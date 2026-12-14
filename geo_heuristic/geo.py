"""Heurística geométrica: barrido angular + vecino más cercano + desenredado de cruces.

Sobre el grafo de visibilidad ya construido (caminos que esquivan las zonas no-fly):
 1. Construcción:
    a) Barrido angular: ordena los destinos por ángulo polar alrededor del hub.
    b) Vecino más cercano con un coste ponderado c_λ = λ·d̂ + (1-λ)·r̂.
 2. Desenredado: mientras dos tramos rectos de la ruta se crucen (test de
    intersección de segmentos), se invierte el tramo intermedio (movimiento 2-opt).
    En el plano, eliminar un cruce siempre acorta la ruta.
 3. Mejora 2-opt con el coste ponderado c_λ hasta un óptimo local.
Repitiendo para varios λ ∈ [0, 1] se obtiene un conjunto de rutas cuyos no
dominados aproximan la frontera de Pareto en muy poco tiempo.
"""
import math

from common.evaluacion import Evaluador
from common.geometria import segmentos_intersectan
from common.pareto import Archivo

LAMBDAS = [i / 10 for i in range(11)]


def _matriz_ponderada(inst, lam):
    m = len(inst.puntos)
    pares = [(i, j) for i in range(m) for j in range(m) if i != j]
    d_med = sum(inst.D[i][j] for i, j in pares) / len(pares)
    r_med = sum(inst.R[i][j] for i, j in pares) / len(pares)
    return [[lam * inst.D[i][j] / d_med + (1 - lam) * inst.R[i][j] / r_med for j in range(m)] for i in range(m)]


def barrido_angular(inst):
    hx, hy = inst.hub
    return sorted(inst.ids_destinos, key=lambda v: math.atan2(inst.puntos[v][1] - hy, inst.puntos[v][0] - hx))


def vecino_mas_cercano(inst, C):
    pendientes = set(inst.ids_destinos)
    orden, u = [], 0
    while pendientes:
        v = min(pendientes, key=lambda w: C[u][w])
        orden.append(v)
        pendientes.remove(v)
        u = v
    return orden


def desenredar(inst, orden):
    """Elimina cruces entre tramos rectos de la ruta (test de intersección de segmentos)."""
    P = inst.puntos
    ruta = [0] + list(orden) + [0]
    hubo_cambio = True
    while hubo_cambio:
        hubo_cambio = False
        n = len(ruta)
        for i in range(n - 3):
            for j in range(i + 2, n - 1):
                if i == 0 and j == n - 2:
                    continue  # tramos adyacentes a través del hub
                a, b, c, d = P[ruta[i]], P[ruta[i + 1]], P[ruta[j]], P[ruta[j + 1]]
                if segmentos_intersectan(a, b, c, d):
                    ruta[i + 1:j + 1] = reversed(ruta[i + 1:j + 1])
                    hubo_cambio = True
    return ruta[1:-1]


def dos_opt(orden, C):
    ruta = [0] + list(orden) + [0]
    mejora = True
    while mejora:
        mejora = False
        n = len(ruta)
        for i in range(n - 3):
            for j in range(i + 2, n - 1):
                a, b, c, d = ruta[i], ruta[i + 1], ruta[j], ruta[j + 1]
                if C[a][c] + C[b][d] < C[a][b] + C[c][d] - 1e-12:
                    ruta[i + 1:j + 1] = reversed(ruta[i + 1:j + 1])
                    mejora = True
    return ruta[1:-1]


def resolver(inst, lambdas=LAMBDAS):
    ev = Evaluador(inst)
    archivo = Archivo()
    barrido = barrido_angular(inst)
    for lam in lambdas:
        C = _matriz_ponderada(inst, lam)
        for inicial in (barrido, vecino_mas_cercano(inst, C)):
            for orden in (inicial, dos_opt(desenredar(inst, inicial), C)):
                obj, _ = ev.evaluar(orden)
                if obj is not None:
                    archivo.anadir(obj, orden)
    return archivo, {"evaluaciones": ev.evaluaciones}
