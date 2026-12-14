"""Gráficas a partir de resultados/resumen.csv y resultados/frentes/*.json."""
import csv
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from common.evaluacion import Evaluador
from common.instancia import cargar
from metaheuristic import sa

RAIZ = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(RAIZ, "resultados")
ALGS = ["bb", "geo", "sa"]
NOMBRE = {"bb": "B&B", "geo": "Geométrica", "sa": "Recocido simulado"}
COLOR = {"bb": "#2a5d9f", "geo": "#d08a1e", "sa": "#2e8b57"}
MARCA = {"bb": "o", "geo": "s", "sa": "^"}


def leer_resumen():
    with open(os.path.join(OUT, "resumen.csv"), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def barras(ax, filas, campo, desv, titulo, etiqueta):
    ns = sorted({int(r["N"]) for r in filas})
    ancho = 0.26
    for i, k in enumerate(ALGS):
        v = [float(next(r for r in filas if r["algoritmo"] == k and int(r["N"]) == n)[campo]) for n in ns]
        e = [float(next(r for r in filas if r["algoritmo"] == k and int(r["N"]) == n)[desv]) for n in ns]
        ax.bar([j + (i - 1) * ancho for j in range(len(ns))], v, ancho, yerr=e, capsize=3,
               color=COLOR[k], label=NOMBRE[k])
    ax.set_xticks(range(len(ns)), [f"N={n}" for n in ns])
    ax.set_title(titulo)
    ax.set_ylabel(etiqueta)
    ax.grid(axis="y", alpha=.3)
    ax.legend(fontsize=8)


def main():
    filas = leer_resumen()
    ns = sorted({int(r["N"]) for r in filas})

    # 1. Tiempo vs N (escala logarítmica)
    fig, ax = plt.subplots(figsize=(5.2, 3.6))
    for k in ALGS:
        t = [float(next(r for r in filas if r["algoritmo"] == k and int(r["N"]) == n)["tiempo_medio_s"]) for n in ns]
        ax.plot(ns, t, marker=MARCA[k], color=COLOR[k], label=NOMBRE[k])
        if k == "bb":
            inc = [(n, ti) for n, ti in zip(ns, t)
                   if next(r for r in filas if r["algoritmo"] == k and int(r["N"]) == n)["completo"] == "False"]
            if inc:
                ax.scatter([n for n, _ in inc], [ti for _, ti in inc], s=90, facecolors="white",
                           edgecolors=COLOR[k], zorder=3, linewidths=1.5)
                ax.annotate("límite de tiempo (no termina)", xy=inc[len(inc) // 2], xytext=(0, 11),
                            textcoords="offset points", ha="center", fontsize=7, color=COLOR[k])
    ax.set_yscale("log")
    ax.set_ylim(top=80)
    ax.set_xlabel("N (destinos)")
    ax.set_ylabel("Tiempo medio (s, log)")
    ax.set_title("Tiempo de ejecución frente a N")
    ax.set_xticks(ns)
    ax.grid(alpha=.3, which="both")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "tiempo_vs_n.png"), dpi=160)
    plt.close(fig)

    # 2 y 3. Hipervolumen y diversidad
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.6))
    barras(axs[0], filas, "hv_medio", "hv_desv", "Hipervolumen dominado (normalizado)", "HV")
    barras(axs[1], filas, "diversidad_media", "diversidad_desv", "Diversidad de la frontera", "Distancia media")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "hv_diversidad.png"), dpi=160)
    plt.close(fig)

    # 4. Frentes de Pareto (distancia vs riesgo; tamaño = recargas)
    fig, axs = plt.subplots(2, 2, figsize=(10, 6.4))
    axs = axs.ravel()
    for ax, n in zip(axs, ns):
        for k in ALGS:
            with open(os.path.join(OUT, "frentes", f"n{n}_{k}.json"), encoding="utf-8") as f:
                fr = json.load(f)["replicas"][0]
            ax.scatter([p[0] for p in fr], [p[1] for p in fr], marker=MARCA[k], color=COLOR[k],
                       s=[18 + 14 * (p[2] - min(q[2] for q in fr)) for p in fr], alpha=.75,
                       label=NOMBRE[k], edgecolors="white", linewidths=.4)
        ax.set_title(f"N={n}", fontsize=10)
        ax.grid(alpha=.3)
    for ax in axs[2:]:
        ax.set_xlabel("Distancia (km)")
    for ax in axs[::2]:
        ax.set_ylabel("Riesgo acumulado")
    axs[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "frentes.png"), dpi=160)
    plt.close(fig)

    # 5. Mapa de la instancia N=15 con dos rutas extremas del frente
    inst = cargar(os.path.join(RAIZ, "instancias", "n15.json"))
    archivo, _ = sa.resolver(inst, semilla=0)
    ev = Evaluador(inst)
    sols = sorted(archivo.sol)
    corta, segura = sols[0], min(sols, key=lambda s: s[0][1])
    fig, axs = plt.subplots(1, 2, figsize=(10, 4.8))
    for ax, (obj, orden), titulo in zip(axs, (corta, segura), ("Ruta más corta", "Ruta de menor riesgo")):
        for z in inst.zonas:
            ax.add_patch(plt.Circle(z["centro"], z["radio"], color="#f2b8b5", alpha=.25 + .08 * z["peso"], lw=0))
        for pol in inst.no_fly:
            ax.add_patch(plt.Polygon(pol, color="#555", alpha=.85))
        _, circ = ev.evaluar(orden, con_circuito=True)
        for u, v in zip(circ, circ[1:]):
            cam = inst.caminos[(u, v)]
            ax.plot([p[0] for p in cam], [p[1] for p in cam], color="#2a5d9f", lw=1.4)
        dx = [inst.puntos[i] for i in inst.ids_destinos]
        ax.scatter([p[0] for p in dx], [p[1] for p in dx], s=22, color="#2a5d9f", zorder=3, label="Destino")
        es = [inst.puntos[i] for i in inst.ids_recarga[1:]]
        ax.scatter([p[0] for p in es], [p[1] for p in es], s=60, marker="P", color="#2e8b57", zorder=3, label="Estación")
        ax.scatter(*inst.hub, s=110, marker="*", color="#c0392b", zorder=4, label="Hub")
        ax.set_title(f"{titulo}: {obj[0]:.1f} km · riesgo {obj[1]:.1f} · {obj[2]} recargas", fontsize=9)
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 10)
        ax.set_aspect("equal")
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, fontsize=8, frameon=False)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(os.path.join(OUT, "mapa_n15.png"), dpi=160)
    plt.close(fig)
    print("Gráficas guardadas en", OUT)


if __name__ == "__main__":
    main()
