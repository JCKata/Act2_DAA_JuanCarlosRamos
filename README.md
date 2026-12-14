# Planificación multiobjetivo de rutas de drones en entornos urbanos

Un dron parte del hub central, visita una sola vez cada destino de entrega y vuelve
al hub (circuito hamiltoniano), evitando las zonas no-fly y minimizando a la vez:

1. la **distancia** total (km),
2. el **riesgo** acumulado al sobrevolar zonas sensibles,
3. el número de **paradas de recarga**.

Se comparan tres enfoques y se aproxima la **frontera de Pareto** de cada uno.

| Carpeta | Enfoque |
|---|---|
| `exact_bb/` | Ramificación y poda multiobjetivo (backtracking con cotas inferiores y poda por dominancia) |
| `geo_heuristic/` | Heurística geométrica: grafo de visibilidad, barrido angular, vecino más cercano, desenredado de cruces (intersección de segmentos) y 2-opt |
| `metaheuristic/` | Recocido simulado multiobjetivo con pesos aleatorios (Monte Carlo) y archivo de Pareto con crowding distance |
| `common/` | Geometría (Tema 5), carga de instancias y grafo dirigido ponderado, evaluación de rutas, métricas de Pareto |

## Requisitos

Python ≥ 3.10. `matplotlib` solo es necesario para las gráficas:

```bash
pip install -r requirements.txt
```

## Ejecución

Un único comando ejecuta los tests y todos los experimentos (≈ 6 minutos):

```bash
python ejecutar.py            # Windows: py ejecutar.py
make run                      # Linux/macOS
python ejecutar.py --limite 5 # B&B con límite de 5 s por ejecución (más rápido)
```

Resolver una instancia concreta (`.json`):

```bash
python main.py instancias/n10.json                         # los tres algoritmos
python main.py instancias/n15.json --algoritmo sa --semilla 3
python main.py instancias/n20.json --algoritmo bb --limite 30 --salida soluciones.json
```

Otros comandos: `python generar_instancias.py` (regenera el dataset con semilla fija),
`python experimentos.py` (solo experimentos), `python -m unittest discover -s tests -v` (solo tests).

## Dataset (`instancias/`)

`n10.json`, `n15.json`, `n20.json`, `n25.json` (experimentos) y `n6.json` (tests, comparado con
fuerza bruta). Ciudad de 10 × 10 km, 4 polígonos no-fly, 5 zonas sensibles, 4 estaciones de recarga
más el hub. Formato:

```json
{
  "nombre": "n10",
  "hub": [5.0, 5.0],
  "destinos": [[x, y], ...],
  "estaciones": [[x, y], ...],
  "no_fly": [[[x, y], [x, y], ...], ...],
  "zonas_sensibles": [{"centro": [x, y], "radio": 1.2, "peso": 3.5}, ...],
  "bateria": 14.0,
  "consumo_km": 1.0,
  "viento": [0.25, 0.1],
  "riesgo_base": 0.1
}
```

## Resultados (`resultados/`)

- `resumen.csv`: tiempo medio (5 réplicas), memoria pico, hipervolumen, diversidad y tamaño del frente.
- `replicas.csv`: datos de cada réplica.
- `frentes/*.json`: frentes de Pareto de cada algoritmo, instancia y réplica.
- `tiempo_vs_n.png`, `hv_diversidad.png`, `frentes.png`, `mapa_n15.png`: gráficas.
