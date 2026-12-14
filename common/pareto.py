"""Dominancia de Pareto, archivo de soluciones no dominadas y métricas de calidad.

Todos los objetivos se minimizan: (distancia, riesgo, recargas).
"""
import math


def domina(a, b):
    """a domina a b si no es peor en ningún objetivo y es mejor en al menos uno."""
    return all(x <= y for x, y in zip(a, b)) and any(x < y for x, y in zip(a, b))


def domina_o_iguala(a, b):
    return all(x <= y + 1e-9 for x, y in zip(a, b))


class Archivo:
    """Conjunto de soluciones mutuamente no dominadas (una por vector objetivo)."""

    def __init__(self, capacidad=None):
        self.sol = []  # lista de (objetivos, orden)
        self.capacidad = capacidad

    def anadir(self, obj, orden):
        for o, _ in self.sol:
            if domina_o_iguala(o, obj):
                return False
        self.sol = [(o, s) for o, s in self.sol if not domina(obj, o)]
        self.sol.append((tuple(obj), list(orden)))
        if self.capacidad and len(self.sol) > self.capacidad:
            self._truncar()
        return True

    def domina_cota(self, cota):
        """¿Alguna solución del archivo es al menos tan buena como la cota inferior?"""
        return any(domina_o_iguala(o, cota) for o, _ in self.sol)

    def objetivos(self):
        return sorted(o for o, _ in self.sol)

    def _truncar(self):
        """Elimina la solución más 'apiñada' (menor crowding distance, como en NSGA-II)."""
        cd = crowding_distance([o for o, _ in self.sol])
        peor = min(range(len(self.sol)), key=lambda i: cd[i])
        del self.sol[peor]


def crowding_distance(puntos):
    n = len(puntos)
    if n <= 2:
        return [math.inf] * n
    cd = [0.0] * n
    for k in range(len(puntos[0])):
        orden = sorted(range(n), key=lambda i: puntos[i][k])
        lo, hi = puntos[orden[0]][k], puntos[orden[-1]][k]
        cd[orden[0]] = cd[orden[-1]] = math.inf
        if hi == lo:
            continue
        for j in range(1, n - 1):
            cd[orden[j]] += (puntos[orden[j + 1]][k] - puntos[orden[j - 1]][k]) / (hi - lo)
    return cd


def no_dominados(puntos):
    res = []
    for p in puntos:
        if not any(domina(q, p) for q in puntos):
            if p not in res:
                res.append(p)
    return res


def normalizar(puntos, ideal, nadir):
    res = []
    for p in puntos:
        res.append(tuple((x - lo) / (hi - lo) if hi > lo else 0.0 for x, lo, hi in zip(p, ideal, nadir)))
    return res


def hipervolumen_2d(puntos, ref):
    """Área dominada por puntos 2D (minimización) y acotada por ref."""
    pts = sorted(p for p in no_dominados([p for p in puntos if p[0] < ref[0] and p[1] < ref[1]]))
    area, y_prev = 0.0, ref[1]
    for x, y in pts:
        if y < y_prev:
            area += (ref[0] - x) * (y_prev - y)
            y_prev = y
    return area


def hipervolumen_3d(puntos, ref):
    """Volumen dominado en 3D por rebanadas en el tercer objetivo.

    Como el tercer objetivo (recargas) toma pocos valores distintos, se ordenan sus
    niveles z1 < z2 < ... y se suman HV2D({p : p_z <= z_k}) · (z_{k+1} - z_k).
    """
    pts = [p for p in puntos if all(x < r for x, r in zip(p, ref))]
    if not pts:
        return 0.0
    niveles = sorted(set(p[2] for p in pts)) + [ref[2]]
    vol = 0.0
    for z, z_sig in zip(niveles, niveles[1:]):
        capa = [(p[0], p[1]) for p in pts if p[2] <= z]
        vol += hipervolumen_2d(capa, ref[:2]) * (z_sig - z)
    return vol


def diversidad(puntos):
    """Distancia euclídea media entre todos los pares de soluciones (espacio normalizado)."""
    n = len(puntos)
    if n < 2:
        return 0.0
    s = 0.0
    for i in range(n):
        for j in range(i + 1, n):
            s += math.dist(puntos[i], puntos[j])
    return s / (n * (n - 1) / 2)
