"""Evaluación de una ruta: decodifica un orden de visita en un circuito factible.

La decisión del algoritmo es la permutación de destinos. La política de recarga es
determinista: el dron vuela directamente al siguiente destino si le queda batería
suficiente para llegar y, desde allí, alcanzar algún punto de recarga; en otro caso
se desvía a la estación que minimiza el rodeo y recarga al 100 %.
Devuelve el vector de objetivos (distancia, riesgo, recargas) y el circuito completo.
"""


class Evaluador:
    def __init__(self, inst):
        self.inst = inst
        self.D, self.R, self.E = inst.D, inst.R, inst.E
        self.B = inst.bateria
        self.recarga = inst.ids_recarga
        m = len(inst.puntos)
        # Energía mínima para llegar desde v a un punto de recarga
        self.reserva = [min(self.E[v][s] for s in self.recarga if s != v) if v not in self.recarga else 0.0
                        for v in range(m)]
        self.evaluaciones = 0

    def evaluar(self, orden, con_circuito=False):
        """orden: lista de destinos (sin el hub). Devuelve (objetivos, circuito) o (None, None)."""
        self.evaluaciones += 1
        D, R, E, B = self.D, self.R, self.E, self.B
        b = B
        dist = riesgo = 0.0
        recargas = 0
        u = 0
        circuito = [0] if con_circuito else None
        secuencia = list(orden) + [0]
        for idx, v in enumerate(secuencia):
            necesita = E[u][v] + (0.0 if v == 0 else self.reserva[v])
            if b + 1e-9 >= necesita:
                b -= E[u][v]
            else:
                mejor, mejor_s = float("inf"), -1
                for s in self.recarga:
                    if s == u or s == v or E[u][s] > b + 1e-9:
                        continue
                    if B + 1e-9 < E[s][v] + (0.0 if v == 0 else self.reserva[v]):
                        continue
                    c = D[u][s] + D[s][v]
                    if c < mejor:
                        mejor, mejor_s = c, s
                if mejor_s < 0:
                    return None, None
                s = mejor_s
                dist += D[u][s]
                riesgo += R[u][s]
                recargas += 1
                if con_circuito:
                    circuito.append(s)
                u = s
                b = B - E[s][v]
            dist += D[u][v]
            riesgo += R[u][v]
            if con_circuito:
                circuito.append(v)
            u = v
        return (dist, riesgo, recargas), circuito
