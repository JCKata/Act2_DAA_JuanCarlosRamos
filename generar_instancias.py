"""Generador reproducible de instancias .json (semilla fija).

Ciudad de 10 x 10 km con el hub en el centro, 4 estaciones de recarga,
≥ 3 zonas no-fly (polígonos convexos) y zonas sensibles circulares
(colegios, hospitales...) que aumentan el riesgo del sobrevuelo.
Uso: python generar_instancias.py
"""
import json
import math
import os
import random

from common.geometria import dist, punto_en_poligono

LADO = 10.0
SEMILLA = 2026
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "instancias")


def poligono_convexo(rng, centro, radio, lados):
    angs = sorted(rng.uniform(0, 2 * math.pi) for _ in range(lados))
    return [[round(centro[0] + radio * rng.uniform(0.7, 1.0) * math.cos(a), 3),
             round(centro[1] + radio * rng.uniform(0.7, 1.0) * math.sin(a), 3)] for a in angs]


def lejos_de_nofly(p, nofly, margen=0.3):
    for pol in nofly:
        if punto_en_poligono(p, pol):
            return False
        cx = sum(v[0] for v in pol) / len(pol)
        cy = sum(v[1] for v in pol) / len(pol)
        r = max(dist((cx, cy), v) for v in pol)
        if dist(p, (cx, cy)) < r + margen:
            return False
    return True


def generar(n, rng, n_nofly=4):
    hub = [LADO / 2, LADO / 2]
    nofly = []
    while len(nofly) < n_nofly:
        c = (rng.uniform(1.5, 8.5), rng.uniform(1.5, 8.5))
        if dist(c, hub) < 1.8 or any(dist(c, (sum(v[0] for v in p) / len(p), sum(v[1] for v in p) / len(p))) < 2.6 for p in nofly):
            continue
        nofly.append(poligono_convexo(rng, c, rng.uniform(0.7, 1.1), rng.randint(4, 6)))
    # Una estación de recarga por cuadrante, cerca de (2,2), (8,2), (2,8), (8,8)
    estaciones = []
    for cx, cy in [(2.0, 2.0), (8.0, 2.0), (2.0, 8.0), (8.0, 8.0)]:
        e = [cx, cy]
        while not lejos_de_nofly(e, nofly):
            e = [round(cx + rng.uniform(-1.5, 1.5), 2), round(cy + rng.uniform(-1.5, 1.5), 2)]
        estaciones.append(e)
    destinos = []
    while len(destinos) < n:
        p = [round(rng.uniform(0.3, LADO - 0.3), 3), round(rng.uniform(0.3, LADO - 0.3), 3)]
        if lejos_de_nofly(p, nofly) and all(dist(p, q) > 0.4 for q in destinos + [hub] + estaciones):
            destinos.append(p)
    zonas = [{"centro": [round(rng.uniform(1, 9), 2), round(rng.uniform(1, 9), 2)],
              "radio": round(rng.uniform(0.8, 1.6), 2),
              "peso": round(rng.uniform(2.0, 5.0), 2)} for _ in range(5)]
    return {
        "nombre": f"n{n}",
        "hub": hub,
        "destinos": destinos,
        "estaciones": estaciones,
        "no_fly": nofly,
        "zonas_sensibles": zonas,
        "bateria": 14.0,
        "consumo_km": 1.0,
        "viento": [0.25, 0.1],
        "riesgo_base": 0.1,
    }


def main():
    os.makedirs(DIR, exist_ok=True)
    for n in (6, 10, 15, 20, 25):
        rng = random.Random(SEMILLA + n)
        datos = generar(n, rng)
        ruta = os.path.join(DIR, f"n{n}.json")
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(datos, f, indent=1)
        print("Instancia creada:", ruta)


if __name__ == "__main__":
    main()
