import itertools
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from common.evaluacion import Evaluador
from common.geometria import punto_en_poligono, segmento_cruza_poligono, segmentos_intersectan
from common.instancia import cargar
from common.pareto import Archivo, diversidad, domina, hipervolumen_2d, hipervolumen_3d
from exact_bb import bb
from geo_heuristic import geo
from metaheuristic import sa

INST = os.path.join(os.path.dirname(__file__), "..", "instancias")


class TestGeometria(unittest.TestCase):
    def test_interseccion_propia(self):
        self.assertTrue(segmentos_intersectan((0, 0), (2, 2), (0, 2), (2, 0)))

    def test_sin_interseccion(self):
        self.assertFalse(segmentos_intersectan((0, 0), (1, 1), (2, 2), (3, 0)))

    def test_casos_limite(self):
        self.assertTrue(segmentos_intersectan((0, 0), (2, 0), (1, 0), (1, 1)))   # extremo sobre segmento
        self.assertTrue(segmentos_intersectan((0, 0), (2, 0), (1, 0), (3, 0)))   # colineales solapados
        self.assertFalse(segmentos_intersectan((0, 0), (1, 0), (2, 0), (3, 0)))  # colineales separados

    def test_punto_en_poligono(self):
        cuadrado = [(0, 0), (2, 0), (2, 2), (0, 2)]
        self.assertTrue(punto_en_poligono((1, 1), cuadrado))
        self.assertFalse(punto_en_poligono((3, 1), cuadrado))

    def test_cruza_poligono(self):
        cuadrado = [(1, 1), (2, 1), (2, 2), (1, 2)]
        self.assertTrue(segmento_cruza_poligono((0, 1.5), (3, 1.5), cuadrado))
        self.assertFalse(segmento_cruza_poligono((0, 0), (3, 0), cuadrado))


class TestPareto(unittest.TestCase):
    def test_dominancia(self):
        self.assertTrue(domina((1, 1, 0), (2, 1, 0)))
        self.assertFalse(domina((1, 2, 0), (2, 1, 0)))
        self.assertFalse(domina((1, 1, 0), (1, 1, 0)))

    def test_archivo(self):
        a = Archivo()
        a.anadir((2, 2, 0), [1])
        a.anadir((1, 3, 0), [2])
        a.anadir((3, 3, 0), [3])   # dominada
        a.anadir((1, 1, 0), [4])   # domina a todas
        self.assertEqual(a.objetivos(), [(1, 1, 0)])

    def test_hipervolumen(self):
        self.assertAlmostEqual(hipervolumen_2d([(0, 0)], (1, 1)), 1.0)
        self.assertAlmostEqual(hipervolumen_2d([(0, 0.5), (0.5, 0)], (1, 1)), 0.75)
        self.assertAlmostEqual(hipervolumen_3d([(0, 0, 0)], (1, 1, 1)), 1.0)
        self.assertAlmostEqual(hipervolumen_3d([(0, 0, 0.5), (0.5, 0.5, 0)], (1, 1, 1)), 0.5 + 0.25 * 0.5)

    def test_diversidad(self):
        self.assertAlmostEqual(diversidad([(0, 0), (3, 4)]), 5.0)


class TestAlgoritmos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inst = cargar(os.path.join(INST, "n6.json"))
        ev = Evaluador(cls.inst)
        cls.exacto = Archivo()
        for p in itertools.permutations(cls.inst.ids_destinos):   # fuerza bruta
            o, _ = ev.evaluar(p)
            if o:
                cls.exacto.anadir(o, p)

    def test_aristas_evitan_nofly(self):
        for cam in self.inst.caminos.values():
            for a, b in zip(cam, cam[1:]):
                self.assertTrue(self.inst.libre(a, b))

    def test_circuito_valido(self):
        ev = Evaluador(self.inst)
        _, circ = ev.evaluar(self.inst.ids_destinos, con_circuito=True)
        self.assertEqual(circ[0], 0)
        self.assertEqual(circ[-1], 0)
        destinos = [v for v in circ if v in self.inst.ids_destinos]
        self.assertEqual(sorted(destinos), self.inst.ids_destinos)   # cada destino una sola vez

    def test_bb_igual_a_fuerza_bruta(self):
        a, est = bb.resolver(self.inst)
        self.assertTrue(est["completo"])
        for x, y in zip(a.objetivos(), self.exacto.objetivos()):
            for u, v in zip(x, y):
                self.assertAlmostEqual(u, v, places=6)
        self.assertEqual(len(a.objetivos()), len(self.exacto.objetivos()))

    def test_heuristicas_no_mejoran_al_optimo(self):
        for arch in (geo.resolver(self.inst)[0], sa.resolver(self.inst, semilla=1)[0]):
            for o in arch.objetivos():
                # ninguna solución heurística puede ser mejor que el óptimo (con tolerancia numérica)
                mejor = [e for e in self.exacto.objetivos()
                         if all(x <= y - 1e-9 for x, y in zip(o, e))]
                self.assertEqual(mejor, [])

    def test_sa_reproducible(self):
        a1, _ = sa.resolver(self.inst, semilla=7)
        a2, _ = sa.resolver(self.inst, semilla=7)
        self.assertEqual(a1.objetivos(), a2.objetivos())


if __name__ == "__main__":
    unittest.main()
