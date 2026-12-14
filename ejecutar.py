"""Comando único: ejecuta los tests y, si pasan, todos los experimentos.

Uso:  python ejecutar.py [--limite 15]     (Windows: py ejecutar.py)
"""
import os
import subprocess
import sys

RAIZ = os.path.dirname(os.path.abspath(__file__))
tests = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=RAIZ)
if tests.returncode != 0:
    sys.exit("Los tests han fallado: no se ejecutan los experimentos.")
sys.exit(subprocess.run([sys.executable, "experimentos.py"] + sys.argv[1:], cwd=RAIZ).returncode)
