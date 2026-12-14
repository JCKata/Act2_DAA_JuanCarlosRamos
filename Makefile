PY ?= python3

run:
	$(PY) ejecutar.py

test:
	$(PY) -m unittest discover -s tests -v

instancias:
	$(PY) generar_instancias.py

experimentos:
	$(PY) experimentos.py

clean:
	rm -rf resultados/* */__pycache__ __pycache__
