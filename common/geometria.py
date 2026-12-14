"""Primitivas de geometría computacional 2D (Tema 5).

Todas las funciones trabajan con puntos como tuplas (x, y).
"""
import math

EPS = 1e-9


def resta(p, q):
    return (p[0] - q[0], p[1] - q[1])


def dist(p, q):
    return math.hypot(p[0] - q[0], p[1] - q[1])


def cruz(o, a, b):
    """Producto vectorial (a - o) x (b - o).

    > 0 giro antihorario, < 0 giro horario, = 0 puntos colineales.
    """
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def orientacion(o, a, b):
    c = cruz(o, a, b)
    if abs(c) < EPS:
        return 0
    return 1 if c > 0 else -1


def en_segmento(p, q, r):
    """¿El punto r, colineal con p-q, cae dentro del segmento p-q? (caso límite)."""
    return (min(p[0], q[0]) - EPS <= r[0] <= max(p[0], q[0]) + EPS and
            min(p[1], q[1]) - EPS <= r[1] <= max(p[1], q[1]) + EPS)


def segmentos_intersectan(p1, p2, q1, q2):
    """Test de intersección de segmentos p1-p2 y q1-q2.

    Intersectan si cada segmento "cubre" la recta del otro (orientaciones de
    signo opuesto) o, en el caso límite, si un extremo cae sobre el otro segmento
    (incluye segmentos colineales solapados).
    """
    o1 = orientacion(p1, p2, q1)
    o2 = orientacion(p1, p2, q2)
    o3 = orientacion(q1, q2, p1)
    o4 = orientacion(q1, q2, p2)
    if o1 != o2 and o3 != o4 and o1 != 0 and o2 != 0 and o3 != 0 and o4 != 0:
        return True
    if o1 == 0 and en_segmento(p1, p2, q1):
        return True
    if o2 == 0 and en_segmento(p1, p2, q2):
        return True
    if o3 == 0 and en_segmento(q1, q2, p1):
        return True
    if o4 == 0 and en_segmento(q1, q2, p2):
        return True
    return False


def punto_en_poligono(p, poligono):
    """Inclusión de un punto en un polígono simple mediante el test del rayo."""
    x, y = p
    dentro = False
    n = len(poligono)
    for i in range(n):
        x1, y1 = poligono[i]
        x2, y2 = poligono[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            x_corte = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < x_corte:
                dentro = not dentro
    return dentro


def area_con_signo(poligono):
    """Área con signo (fórmula del lazador): > 0 si los vértices van en sentido antihorario."""
    s = 0.0
    n = len(poligono)
    for i in range(n):
        x1, y1 = poligono[i]
        x2, y2 = poligono[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return s / 2


def segmento_cruza_poligono(p, q, poligono):
    """¿El segmento p-q atraviesa el polígono (zona no-fly)?

    Cierto si corta alguna arista o si su punto medio está dentro.
    """
    n = len(poligono)
    for i in range(n):
        if segmentos_intersectan(p, q, poligono[i], poligono[(i + 1) % n]):
            return True
    medio = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    return punto_en_poligono(medio, poligono)


def inflar_poligono(poligono, margen):
    """Desplaza cada vértice `margen` unidades hacia fuera desde el centroide.

    Los vértices inflados quedan fuera del polígono y sirven como puntos de paso
    del grafo de visibilidad (el dron bordea la zona sin tocarla).
    """
    cx = sum(v[0] for v in poligono) / len(poligono)
    cy = sum(v[1] for v in poligono) / len(poligono)
    res = []
    for x, y in poligono:
        d = math.hypot(x - cx, y - cy)
        res.append((x + (x - cx) / d * margen, y + (y - cy) / d * margen))
    return res
