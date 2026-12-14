"""Experimentos: 4 instancias × 3 algoritmos × 5 réplicas.

Para cada algoritmo e instancia se mide el tiempo medio de 5 réplicas, la memoria
pico (ejecución aparte con tracemalloc), el hipervolumen dominado y la diversidad
de la frontera. Resultados en resultados/*.csv, resultados/frentes/*.json y gráficas.
Uso: python experimentos.py [--limite 15]
"""
import argparse
import csv
import json
import os
import statistics

from common.instancia import cargar
from common.medir import medir_memoria, medir_tiempo
from common.pareto import diversidad, hipervolumen_3d, normalizar
from exact_bb import bb
from geo_heuristic import geo
from metaheuristic import sa

RAIZ = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(RAIZ, "resultados")
INSTANCIAS = [10, 15, 20, 25]
REPLICAS = 5
NOMBRES = {"bb": "B&B", "geo": "Geométrica", "sa": "Recocido simulado"}


def ejecutores(limite):
    return {
        "bb": lambda inst, rep: bb.resolver(inst, limite_s=limite),
        "geo": lambda inst, rep: geo.resolver(inst),
        "sa": lambda inst, rep: sa.resolver(inst, semilla=rep),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limite", type=float, default=15.0, help="límite de tiempo del B&B (s)")
    args = ap.parse_args()
    os.makedirs(os.path.join(OUT, "frentes"), exist_ok=True)
    algs = ejecutores(args.limite)
    filas_rep, resumen = [], []

    for n in INSTANCIAS:
        inst = cargar(os.path.join(RAIZ, "instancias", f"n{n}.json"))
        print(f"\n=== Instancia n{n} (N={inst.N}) ===")
        frentes = {}   # (alg, réplica) -> lista de objetivos
        datos = {}
        for k, f in algs.items():
            tiempos = []
            for rep in range(REPLICAS):
                (archivo, estad), t = medir_tiempo(f, inst, rep)
                tiempos.append(t)
                frentes[(k, rep)] = archivo.objetivos()
                filas_rep.append([inst.nombre, n, k, rep, round(t, 6), len(archivo.sol),
                                  estad.get("nodos", ""), estad.get("completo", "")])
            pico = medir_memoria(f, inst, 0)
            datos[k] = {"tiempos": tiempos, "pico": pico, "estad": estad}
            print(f"  {NOMBRES[k]:18s} t̄={statistics.mean(tiempos):8.3f} s  memoria={pico/1024:9.1f} KiB  "
                  f"|frente|={len(frentes[(k, 0)])}  {estad}")

        # Normalización común por instancia: ideal y nadir de la unión de todos los frentes
        todos = [o for fr in frentes.values() for o in fr]
        ideal = [min(o[i] for o in todos) for i in range(3)]
        nadir = [max(o[i] for o in todos) for i in range(3)]
        ref = (1.1, 1.1, 1.1)
        for k in algs:
            hvs, divs = [], []
            for rep in range(REPLICAS):
                pts = normalizar(frentes[(k, rep)], ideal, nadir)
                hvs.append(hipervolumen_3d(pts, ref))
                divs.append(diversidad(pts))
            d = datos[k]
            resumen.append({
                "instancia": inst.nombre, "N": n, "algoritmo": k,
                "tiempo_medio_s": statistics.mean(d["tiempos"]),
                "tiempo_desv_s": statistics.stdev(d["tiempos"]),
                "memoria_pico_kib": d["pico"] / 1024,
                "hv_medio": statistics.mean(hvs), "hv_desv": statistics.stdev(hvs),
                "diversidad_media": statistics.mean(divs), "diversidad_desv": statistics.stdev(divs),
                "n_soluciones": statistics.mean(len(frentes[(k, r)]) for r in range(REPLICAS)),
                "completo": d["estad"].get("completo", ""),
            })
            with open(os.path.join(OUT, "frentes", f"{inst.nombre}_{k}.json"), "w", encoding="utf-8") as fj:
                json.dump({"ideal": ideal, "nadir": nadir,
                           "replicas": [frentes[(k, r)] for r in range(REPLICAS)]}, fj)

    with open(os.path.join(OUT, "replicas.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["instancia", "N", "algoritmo", "replica", "tiempo_s", "n_soluciones", "nodos_bb", "bb_completo"])
        w.writerows(filas_rep)
    with open(os.path.join(OUT, "resumen.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(resumen[0]))
        w.writeheader()
        for r in resumen:
            w.writerow({k: (round(v, 6) if isinstance(v, float) else v) for k, v in r.items()})
    print("\nResultados guardados en", OUT)

    try:
        import graficas
        graficas.main()
    except ImportError:
        print("matplotlib no está instalado: se omiten las gráficas")


if __name__ == "__main__":
    main()
