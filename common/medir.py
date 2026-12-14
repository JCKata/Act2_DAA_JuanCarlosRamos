"""Medición de tiempo y memoria pico.

- Tiempo: time.perf_counter(), reloj de alta resolución también en Windows
  (time.process_time() solo avanza a saltos de ~15,6 ms en Windows).
- Memoria: tracemalloc, en una ejecución aparte, porque ralentiza el código medido.
"""
import gc
import time
import tracemalloc


def medir_tiempo(func, *args, **kwargs):
    gc.collect()
    t0 = time.perf_counter()
    res = func(*args, **kwargs)
    return res, time.perf_counter() - t0


def medir_memoria(func, *args, **kwargs):
    gc.collect()
    tracemalloc.start()
    func(*args, **kwargs)
    _, pico = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return pico
