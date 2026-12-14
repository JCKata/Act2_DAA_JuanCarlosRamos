"""Carga de instancias .json y construcción del grafo dirigido ponderado.

Nodos del problema:
    0            -> hub central (también punto de recarga)
    1 .. N       -> destinos de entrega
    N+1 .. N+S   -> estaciones de recarga

Para cada par (u, v) se calcula el camino más corto que evita las zonas no-fly
sobre el grafo de visibilidad (Dijkstra) y, a lo largo de ese camino, el vector
de pesos w(u, v) = <distancia, riesgo, consumo de batería>.
"""
import heapq
import json
import math

from .geometria import dist, inflar_poligono, segmento_cruza_poligono, punto_en_poligono

PASO_RIESGO = 0.05   # km entre puntos de muestreo al integrar el riesgo
MARGEN_NOFLY = 0.08  # km de separación al bordear una zona no-fly


class Instancia:
    def __init__(self, datos):
        self.nombre = datos["nombre"]
        self.hub = tuple(datos["hub"])
        self.destinos = [tuple(p) for p in datos["destinos"]]
        self.estaciones = [tuple(p) for p in datos["estaciones"]]
        self.no_fly = [[tuple(v) for v in pol] for pol in datos["no_fly"]]
        self.zonas = datos["zonas_sensibles"]
        self.bateria = datos["bateria"]
        self.consumo_km = datos["consumo_km"]
        self.viento = tuple(datos["viento"])
        self.riesgo_base = datos["riesgo_base"]

        self.puntos = [self.hub] + self.destinos + self.estaciones
        self.N = len(self.destinos)
        self.ids_destinos = list(range(1, self.N + 1))
        # El hub también permite recargar
        self.ids_recarga = [0] + list(range(self.N + 1, len(self.puntos)))
        self._validar()
        self._construir_grafo()

    # ------------------------------------------------------------------ #
    def _validar(self):
        for p in self.puntos:
            for pol in self.no_fly:
                if punto_en_poligono(p, pol):
                    raise ValueError(f"El punto {p} está dentro de una zona no-fly")

    def libre(self, p, q):
        """¿Se puede volar en línea recta de p a q sin entrar en zonas no-fly?"""
        return not any(segmento_cruza_poligono(p, q, pol) for pol in self.no_fly)

    def _construir_grafo(self):
        # 1. Grafo de visibilidad: puntos del problema + vértices inflados
        vis = list(self.puntos)
        for pol in self.no_fly:
            vis.extend(inflar_poligono(pol, MARGEN_NOFLY))
        n = len(vis)
        ady = [[] for _ in range(n)]
        for i in range(n):
            for j in range(i + 1, n):
                if self.libre(vis[i], vis[j]):
                    d = dist(vis[i], vis[j])
                    ady[i].append((j, d))
                    ady[j].append((i, d))
        self.n_aristas_visibilidad = sum(len(a) for a in ady) // 2

        # 2. Dijkstra desde cada punto del problema
        m = len(self.puntos)
        self.D = [[0.0] * m for _ in range(m)]
        self.R = [[0.0] * m for _ in range(m)]
        self.E = [[0.0] * m for _ in range(m)]
        self.caminos = {}
        for s in range(m):
            dd, prev = _dijkstra(ady, s)
            for t in range(m):
                if t == s:
                    continue
                if math.isinf(dd[t]):
                    raise ValueError(f"No hay camino entre {s} y {t}")
                camino = _reconstruir(prev, t)
                poli = [vis[k] for k in camino]
                self.caminos[(s, t)] = poli
                self.D[s][t] = dd[t]
                self.R[s][t] = self._riesgo_polilinea(poli)
                self.E[s][t] = self._consumo_polilinea(poli)

    def _densidad_riesgo(self, p):
        r = self.riesgo_base
        for z in self.zonas:
            if dist(p, z["centro"]) <= z["radio"]:
                r += z["peso"]
        return r

    def _riesgo_polilinea(self, poli):
        """Integral aproximada de la densidad de riesgo a lo largo del camino."""
        total = 0.0
        for a, b in zip(poli, poli[1:]):
            L = dist(a, b)
            k = max(1, int(L / PASO_RIESGO))
            h = L / k
            for i in range(k):
                t = (i + 0.5) / k
                p = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
                total += self._densidad_riesgo(p) * h
        return total

    def _consumo_polilinea(self, poli):
        """Consumo de batería: c·L·(1 - u·w); volar a favor del viento gasta menos.

        Como depende de la dirección, E[u][v] != E[v][u]: el grafo es dirigido.
        """
        total = 0.0
        wx, wy = self.viento
        for a, b in zip(poli, poli[1:]):
            L = dist(a, b)
            if L == 0:
                continue
            ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            total += self.consumo_km * L * (1 - (ux * wx + uy * wy))
        return total


def _dijkstra(ady, s):
    dd = [math.inf] * len(ady)
    prev = [-1] * len(ady)
    dd[s] = 0.0
    cola = [(0.0, s)]
    while cola:
        d, u = heapq.heappop(cola)
        if d > dd[u]:
            continue
        for v, w in ady[u]:
            if d + w < dd[v]:
                dd[v] = d + w
                prev[v] = u
                heapq.heappush(cola, (dd[v], v))
    return dd, prev


def _reconstruir(prev, t):
    camino = [t]
    while prev[camino[-1]] != -1:
        camino.append(prev[camino[-1]])
    return camino[::-1]


def cargar(ruta):
    with open(ruta, encoding="utf-8") as f:
        return Instancia(json.load(f))
