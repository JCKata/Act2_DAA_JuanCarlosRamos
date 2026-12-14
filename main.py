"""Resuelve una instancia .json con uno o varios algoritmos.

Ejemplos:
    python main.py instancias/n10.json
    python main.py instancias/n15.json --algoritmo sa --semilla 3
    python main.py instancias/n20.json --algoritmo bb --limite 30 --salida sol.json
"""
import argparse
import json
import time

from common.evaluacion import Evaluador
from common.instancia import cargar
from exact_bb import bb
from geo_heuristic import geo
from metaheuristic import sa

ALGORITMOS = {
    "bb": ("Ramificación y poda", lambda inst, a: bb.resolver(inst, limite_s=a.limite)),
    "geo": ("Heurística geométrica", lambda inst, a: geo.resolver(inst)),
    "sa": ("Recocido simulado", lambda inst, a: sa.resolver(inst, semilla=a.semilla)),
}


def frente_a_dict(inst, archivo):
    ev = Evaluador(inst)
    res = []
    for obj, orden in sorted(archivo.sol):
        _, circuito = ev.evaluar(orden, con_circuito=True)
        res.append({"distancia_km": round(obj[0], 4), "riesgo": round(obj[1], 4),
                    "recargas": obj[2], "orden_destinos": orden, "circuito": circuito})
    return res


def main():
    p = argparse.ArgumentParser(description="Planificación multiobjetivo de rutas de drones")
    p.add_argument("instancia", help="archivo .json de la instancia")
    p.add_argument("--algoritmo", choices=["bb", "geo", "sa", "todos"], default="todos")
    p.add_argument("--limite", type=float, default=15.0, help="límite de tiempo del B&B en segundos")
    p.add_argument("--semilla", type=int, default=0, help="semilla del recocido simulado")
    p.add_argument("--salida", help="guardar las soluciones en este .json")
    a = p.parse_args()

    inst = cargar(a.instancia)
    print(f"Instancia {inst.nombre}: N={inst.N} destinos, {len(inst.ids_recarga)} puntos de recarga, "
          f"{len(inst.no_fly)} zonas no-fly")
    salida = {}
    claves = list(ALGORITMOS) if a.algoritmo == "todos" else [a.algoritmo]
    for k in claves:
        nombre, f = ALGORITMOS[k]
        t0 = time.perf_counter()
        archivo, estad = f(inst, a)
        t = time.perf_counter() - t0
        print(f"\n{nombre}: {len(archivo.sol)} soluciones no dominadas en {t:.3f} s  {estad}")
        print(f"  {'distancia (km)':>15} {'riesgo':>10} {'recargas':>9}")
        for d, r, c in archivo.objetivos():
            print(f"  {d:15.3f} {r:10.3f} {c:9d}")
        salida[k] = {"tiempo_s": t, "estadisticas": estad, "frente": frente_a_dict(inst, archivo)}
    if a.salida:
        with open(a.salida, "w", encoding="utf-8") as f:
            json.dump(salida, f, indent=1)
        print("\nSoluciones guardadas en", a.salida)


if __name__ == "__main__":
    main()
