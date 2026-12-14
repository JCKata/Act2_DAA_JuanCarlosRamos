"""Ramificación y poda multiobjetivo (backtracking con cotas).

Árbol de expansión: el nivel k fija el k-ésimo destino visitado. Se recorre en
profundidad (vuelta atrás) llevando el coste parcial (distancia, riesgo) y la
batería, con la misma política de recarga que el evaluador.

Poda: para cada nodo se calcula una cota inferior del vector de objetivos de
cualquier ruta completa que lo extienda:
    LB_d = d_parcial + Σ_{v ∈ pendientes ∪ {actual}} min_w Dmin[v][w]
    LB_r = r_parcial + Σ_{v ∈ pendientes ∪ {actual}} min_w Rmin[v][w]
    LB_c = c_parcial + max(0, ⌈(Σ min_w Emin[v][w] − batería) / B⌉)
donde Xmin[v][w] = min(X[v][w], min_s X[v][s] + X[s][w]) también cubre los
desvíos por estaciones. Si alguna solución del archivo de Pareto domina o iguala
la cota, ninguna extensión puede aportar una solución no dominada: se poda.

Ordenación heurística: los hijos se exploran del más cercano al más lejano, y el
archivo se inicializa con las soluciones de la heurística geométrica para podar
desde el principio. Con límite de tiempo, el algoritmo devuelve la mejor
aproximación encontrada (algoritmo 'anytime') e indica que no ha terminado.
"""
import math
import time

from common.evaluacion import Evaluador
from common.pareto import Archivo
from geo_heuristic import geo


def _matriz_con_desvio(X, recarga):
    m = len(X)
    return [[min([X[v][w]] + [X[v][s] + X[s][w] for s in recarga if s != v and s != w])
             if v != w else math.inf for w in range(m)] for v in range(m)]


def resolver(inst, limite_s=None, sembrar=True):
    ev = Evaluador(inst)
    D, R, E, B = inst.D, inst.R, inst.E, inst.bateria
    rec = inst.ids_recarga
    reserva = ev.reserva
    Dm, Rm, Em = (_matriz_con_desvio(X, rec) for X in (D, R, E))
    archivo = Archivo()
    if sembrar:
        ini, _ = geo.resolver(inst)
        for o, s in ini.sol:
            archivo.anadir(o, s)

    estad = {"nodos": 0, "podas": 0, "completo": True}
    t_fin = time.perf_counter() + limite_s if limite_s else None

    def min_salida(v, pendientes, X):
        destinos = list(pendientes) + [0]
        return min(X[v][w] for w in destinos if w != v)

    def cota(u, pendientes, d, r, c, b):
        nodos = list(pendientes) + [u]
        lb_d = d + sum(min_salida(v, pendientes, Dm) for v in nodos)
        lb_r = r + sum(min_salida(v, pendientes, Rm) for v in nodos)
        energia = sum(min_salida(v, pendientes, Em) for v in nodos)
        lb_c = c + max(0, math.ceil((energia - b) / B - 1e-9))
        return (lb_d, lb_r, lb_c)

    def mover(u, v, b, final):
        """Aplica la política de recarga al tramo u -> v. Devuelve (Δd, Δr, Δc, b') o None."""
        nec = E[u][v] + (0.0 if final else reserva[v])
        if b + 1e-9 >= nec:
            return D[u][v], R[u][v], 0, b - E[u][v]
        mejor, ms = math.inf, -1
        for s in rec:
            if s == u or s == v or E[u][s] > b + 1e-9 or B + 1e-9 < E[s][v] + (0.0 if final else reserva[v]):
                continue
            if D[u][s] + D[s][v] < mejor:
                mejor, ms = D[u][s] + D[s][v], s
        if ms < 0:
            return None
        return mejor, R[u][ms] + R[ms][v], 1, B - E[ms][v]

    def explorar(u, pendientes, orden, d, r, c, b):
        if t_fin and time.perf_counter() > t_fin:
            estad["completo"] = False
            return
        estad["nodos"] += 1
        if not pendientes:
            paso = mover(u, 0, b, True)
            if paso:
                archivo.anadir((d + paso[0], r + paso[1], c + paso[2]), orden)
            return
        if archivo.domina_cota(cota(u, pendientes, d, r, c, b)):
            estad["podas"] += 1
            return
        for v in sorted(pendientes, key=lambda w: D[u][w]):
            paso = mover(u, v, b, False)
            if paso is None:
                continue
            pendientes.remove(v)
            orden.append(v)
            explorar(v, pendientes, orden, d + paso[0], r + paso[1], c + paso[2], paso[3])
            orden.pop()
            pendientes.add(v)

    explorar(0, set(inst.ids_destinos), [], 0.0, 0.0, 0, B)
    return archivo, estad
