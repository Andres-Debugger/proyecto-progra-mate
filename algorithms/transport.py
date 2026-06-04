"""
Módulo 1 - Problema de Transporte (Cadena de Suministro).

Encapsula balanceo, creación de nodos ficticios y resolución paso a paso
mediante el Método de Aproximación de Vogel (VAM) y el Método MODI.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any


@dataclass
class TransportStep:
    """Representa un paso visible en la interfaz web."""

    phase: str
    title: str
    description: str
    matrix: list[list[float | str]]
    row_labels: list[str]
    col_labels: list[str]
    allocations: list[dict[str, Any]] | None = None
    extra: dict[str, Any] = field(default_factory=dict)


class TransportProblemSolver:
    """
    Resuelve el problema de transporte con validación, balanceo automático
    y registro detallado de cada iteración para visualización en el cliente.
    """

    def __init__(
        self,
        supplies: list[float],
        demands: list[float],
        costs: list[list[float]],
        origin_names: list[str] | None = None,
        destination_names: list[str] | None = None,
    ) -> None:
        self._validate_inputs(supplies, demands, costs)
        self.original_supplies = [float(s) for s in supplies]
        self.original_demands = [float(d) for d in demands]
        self.original_costs = [[float(c) for c in row] for row in costs]
        self.origin_names = origin_names or [f"Origen {i + 1}" for i in range(len(supplies))]
        self.destination_names = destination_names or [
            f"Destino {j + 1}" for j in range(len(demands))
        ]
        self.steps: list[TransportStep] = []
        self.dummy_added: str | None = None  # "origin" | "destination" | None

    # ------------------------------------------------------------------ #
    # Validación estricta
    # ------------------------------------------------------------------ #
    @staticmethod
    def _validate_inputs(
        supplies: list[float], demands: list[float], costs: list[list[float]]
    ) -> None:
        if not supplies or not demands:
            raise ValueError("Debe existir al menos un origen y un destino.")
        if any(s < 0 for s in supplies):
            raise ValueError("Las ofertas no pueden ser negativas.")
        if any(d < 0 for d in demands):
            raise ValueError("Las demandas no pueden ser negativas.")
        if len(costs) != len(supplies):
            raise ValueError("La matriz de costos debe tener una fila por cada origen.")
        for row in costs:
            if len(row) != len(demands):
                raise ValueError(
                    "Cada fila de costos debe tener una columna por cada destino."
                )
            if any(c < 0 for c in row):
                raise ValueError("Los costos unitarios no pueden ser negativos.")

    # ------------------------------------------------------------------ #
    # Caso base corporativo (evaluación)
    # ------------------------------------------------------------------ #
    @classmethod
    def corporate_default(cls) -> dict[str, Any]:
        """Datos por defecto: 3 plantas y 4 data centers."""
        return {
            "origin_names": ["Planta 1", "Planta 2", "Planta 3"],
            "destination_names": [
                "Data Center 1",
                "Data Center 2",
                "Data Center 3",
                "Data Center 4",
            ],
            "supplies": [250, 400, 350],
            "demands": [200, 300, 250, 250],
            "costs": [
                [10, 20, 5, 11],
                [13, 9, 12, 8],
                [4, 15, 7, 9],
            ],
        }

    # ------------------------------------------------------------------ #
    # Balanceo
    # ------------------------------------------------------------------ #
    def _balance_problem(
        self,
    ) -> tuple[list[float], list[float], list[list[float]], list[str], list[str]]:
        """Crea origen o destino ficticio con costo cero si hay desbalance."""
        supplies = copy.deepcopy(self.original_supplies)
        demands = copy.deepcopy(self.original_demands)
        costs = copy.deepcopy(self.original_costs)
        origins = list(self.origin_names)
        destinations = list(self.destination_names)

        total_supply = sum(supplies)
        total_demand = sum(demands)
        diff = round(total_supply - total_demand, 6)

        self.steps.append(
            TransportStep(
                phase="balance",
                title="Verificación de balance",
                description=(
                    f"Suma de ofertas = {total_supply:.2f} | "
                    f"Suma de demandas = {total_demand:.2f} | "
                    f"Diferencia = {diff:.2f}"
                ),
                matrix=self._cost_matrix_display(costs),
                row_labels=origins,
                col_labels=destinations,
                extra={
                    "total_supply": total_supply,
                    "total_demand": total_demand,
                    "balanced": abs(diff) < 1e-6,
                },
            )
        )

        if abs(diff) < 1e-6:
            return supplies, demands, costs, origins, destinations

        if diff > 0:
            # Exceso de oferta → destino ficticio
            self.dummy_added = "destination"
            destinations.append("Destino Ficticio (demanda)")
            demands.append(diff)
            for row in costs:
                row.append(0.0)
            note = (
                f"Se agregó destino ficticio con demanda {diff:.2f} "
                "y costos unitarios cero."
            )
        else:
            # Exceso de demanda → origen ficticio
            self.dummy_added = "origin"
            deficit = -diff
            origins.append("Origen Ficticio (oferta)")
            supplies.append(deficit)
            costs.append([0.0] * len(demands))
            note = (
                f"Se agregó origen ficticio con oferta {deficit:.2f} "
                "y costos unitarios cero."
            )

        self.steps.append(
            TransportStep(
                phase="balance_fix",
                title="Balanceo automático",
                description=note,
                matrix=self._cost_matrix_display(costs),
                row_labels=origins,
                col_labels=destinations,
                extra={"dummy_type": self.dummy_added},
            )
        )
        return supplies, demands, costs, origins, destinations

    @staticmethod
    def _cost_matrix_display(costs: list[list[float]]) -> list[list[float | str]]:
        return [[c for c in row] for row in costs]

    # ------------------------------------------------------------------ #
    # Vogel Approximation Method (solución inicial)
    # ------------------------------------------------------------------ #
    def _vam_initial(
        self,
        supplies: list[float],
        demands: list[float],
        costs: list[list[float]],
        origins: list[str],
        destinations: list[str],
    ) -> list[list[float]]:
        """Genera solución básica factible inicial con VAM."""
        s = [float(x) for x in supplies]
        d = [float(x) for x in demands]
        allocation = [[0.0] * len(d) for _ in range(len(s))]
        cost_copy = copy.deepcopy(costs)
        iteration = 0

        while any(val > 1e-9 for val in s) and any(val > 1e-9 for val in d):
            iteration += 1
            row_penalties: list[float | None] = []
            for i, si in enumerate(s):
                if si <= 1e-9:
                    row_penalties.append(None)
                    continue
                row_costs = sorted(
                    [cost_copy[i][j] for j in range(len(d)) if d[j] > 1e-9]
                )
                if len(row_costs) >= 2:
                    row_penalties.append(row_costs[1] - row_costs[0])
                elif len(row_costs) == 1:
                    row_penalties.append(row_costs[0])
                else:
                    row_penalties.append(None)

            col_penalties: list[float | None] = []
            for j, dj in enumerate(d):
                if dj <= 1e-9:
                    col_penalties.append(None)
                    continue
                col_costs = sorted(
                    [cost_copy[i][j] for i in range(len(s)) if s[i] > 1e-9]
                )
                if len(col_costs) >= 2:
                    col_penalties.append(col_costs[1] - col_costs[0])
                elif len(col_costs) == 1:
                    col_penalties.append(col_costs[0])
                else:
                    col_penalties.append(None)

            best_row = max(
                (p if p is not None else -1, i)
                for i, p in enumerate(row_penalties)
            )[1]
            best_col = max(
                (p if p is not None else -1, j)
                for j, p in enumerate(col_penalties)
            )[1]

            if (row_penalties[best_row] or 0) >= (col_penalties[best_col] or 0):
                # Asignar en fila con mayor penalización
                j_min = min(
                    (cost_copy[best_row][j], j)
                    for j in range(len(d))
                    if d[j] > 1e-9
                )[1]
                qty = min(s[best_row], d[j_min])
                allocation[best_row][j_min] += qty
                s[best_row] -= qty
                d[j_min] -= qty
                desc = (
                    f"VAM iteración {iteration}: penalización fila "
                    f"'{origins[best_row]}' → asignar {qty:.2f} a "
                    f"'{destinations[j_min]}' (costo {cost_copy[best_row][j_min]:.2f})"
                )
            else:
                i_min = min(
                    (cost_copy[i][best_col], i)
                    for i in range(len(s))
                    if s[i] > 1e-9
                )[1]
                qty = min(s[i_min], d[best_col])
                allocation[i_min][best_col] += qty
                s[i_min] -= qty
                d[best_col] -= qty
                desc = (
                    f"VAM iteración {iteration}: penalización columna "
                    f"'{destinations[best_col]}' → asignar {qty:.2f} desde "
                    f"'{origins[i_min]}' (costo {cost_copy[i_min][best_col]:.2f})"
                )

            self.steps.append(
                TransportStep(
                    phase="vam",
                    title=f"VAM - Paso {iteration}",
                    description=desc,
                    matrix=self._allocation_display(allocation, cost_copy),
                    row_labels=origins,
                    col_labels=destinations,
                    allocations=self._flat_allocations(
                        allocation, cost_copy, origins, destinations
                    ),
                    extra={
                        "row_penalties": row_penalties,
                        "col_penalties": col_penalties,
                        "remaining_supply": list(s),
                        "remaining_demand": list(d),
                    },
                )
            )

        return allocation

    @staticmethod
    def _allocation_display(
        allocation: list[list[float]], costs: list[list[float]]
    ) -> list[list[float | str]]:
        """Celda como 'cantidad [costo]' para la UI."""
        display: list[list[float | str]] = []
        for i, row in enumerate(allocation):
            display_row: list[float | str] = []
            for j, qty in enumerate(row):
                if qty > 1e-9:
                    display_row.append(f"{qty:.0f} @ {costs[i][j]:.0f}")
                else:
                    display_row.append(costs[i][j])
            display.append(display_row)
        return display

    @staticmethod
    def _flat_allocations(
        allocation: list[list[float]],
        costs: list[list[float]],
        origins: list[str],
        destinations: list[str],
    ) -> list[dict[str, Any]]:
        result = []
        for i, row in enumerate(allocation):
            for j, qty in enumerate(row):
                if qty > 1e-9:
                    result.append(
                        {
                            "origin": origins[i],
                            "destination": destinations[j],
                            "quantity": qty,
                            "unit_cost": costs[i][j],
                            "total_cost": qty * costs[i][j],
                        }
                    )
        return result

    # ------------------------------------------------------------------ #
    # MODI (optimización)
    # ------------------------------------------------------------------ #
    def _modi_optimize(
        self,
        allocation: list[list[float]],
        costs: list[list[float]],
        origins: list[str],
        destinations: list[str],
    ) -> tuple[list[list[float]], float]:
        """Mejora la solución con multiplicadores u_i, v_j (Método MODI)."""
        m, n = len(allocation), len(allocation[0])
        alloc = copy.deepcopy(allocation)
        modi_step = 0

        while True:
            modi_step += 1
            basic = self._basic_cells(alloc)
            if len(basic) < m + n - 1:
                # Degeneración: agregar celda epsilon
                for i in range(m):
                    for j in range(n):
                        if (i, j) not in basic and alloc[i][j] == 0:
                            basic.append((i, j))
                            alloc[i][j] = 1e-10
                            break
                    if len(basic) >= m + n - 1:
                        break

            u = [None] * m
            v = [None] * n
            u[0] = 0.0
            changed = True
            while changed:
                changed = False
                for i, j in basic:
                    if u[i] is not None and v[j] is None:
                        v[j] = costs[i][j] - u[i]
                        changed = True
                    elif v[j] is not None and u[i] is None:
                        u[i] = costs[i][j] - v[j]
                        changed = True

            # Costos reducidos
            reduced = [
                [costs[i][j] - (u[i] if u[i] is not None else 0) - (v[j] if v[j] is not None else 0)
                 for j in range(n)]
                for i in range(m)
            ]

            min_reduced = min(reduced[i][j] for i in range(m) for j in range(n))

            self.steps.append(
                TransportStep(
                    phase="modi",
                    title=f"MODI - Iteración {modi_step}",
                    description=(
                        f"Multiplicadores u, v calculados. "
                        f"Costo reducido mínimo = {min_reduced:.4f}. "
                        + (
                            "Solución óptima alcanzada."
                            if min_reduced >= -1e-6
                            else "Se requiere pivotaje."
                        )
                    ),
                    matrix=[[round(reduced[i][j], 4) for j in range(n)] for i in range(m)],
                    row_labels=origins,
                    col_labels=destinations,
                    allocations=self._flat_allocations(alloc, costs, origins, destinations),
                    extra={
                        "u": [round(x, 4) if x is not None else None for x in u],
                        "v": [round(x, 4) if x is not None else None for x in v],
                        "optimal": min_reduced >= -1e-6,
                    },
                )
            )

            if min_reduced >= -1e-6:
                total = sum(
                    alloc[i][j] * costs[i][j]
                    for i in range(m)
                    for j in range(n)
                    if alloc[i][j] > 1e-9
                )
                return alloc, total

            # Celda entrante (más negativa)
            enter_i, enter_j = min(
                ((reduced[i][j], i, j) for i in range(m) for j in range(n)),
                key=lambda x: x[0],
            )[1:]

            # Ciclo de ajuste
            cycle = self._find_cycle(basic, enter_i, enter_j, m, n)
            if not cycle:
                total = sum(alloc[i][j] * costs[i][j] for i in range(m) for j in range(n))
                return alloc, total

            theta = min(
                alloc[i][j]
                for i, j in cycle[1::2]  # celdas (-) del ciclo
            )
            for idx, (i, j) in enumerate(cycle):
                if idx % 2 == 0:
                    alloc[i][j] += theta
                else:
                    alloc[i][j] -= theta
                    if alloc[i][j] < 1e-9:
                        alloc[i][j] = 0.0

            self.steps.append(
                TransportStep(
                    phase="modi_pivot",
                    title=f"MODI - Pivotaje {modi_step}",
                    description=(
                        f"Celda entrante ({origins[enter_i]}, {destinations[enter_j]}). "
                        f"Theta = {theta:.2f}. Ciclo: {cycle}"
                    ),
                    matrix=self._allocation_display(alloc, costs),
                    row_labels=origins,
                    col_labels=destinations,
                    allocations=self._flat_allocations(alloc, costs, origins, destinations),
                    extra={"cycle": cycle, "theta": theta},
                )
            )

            if modi_step > 50:
                break

        total = sum(
            alloc[i][j] * costs[i][j]
            for i in range(m)
            for j in range(n)
            if alloc[i][j] > 1e-9
        )
        return alloc, total

    @staticmethod
    def _basic_cells(allocation: list[list[float]]) -> list[tuple[int, int]]:
        return [
            (i, j)
            for i in range(len(allocation))
            for j in range(len(allocation[0]))
            if allocation[i][j] > 1e-9
        ]

    @staticmethod
    def _find_cycle(
        basic: list[tuple[int, int]],
        start_i: int,
        start_j: int,
        m: int,
        n: int,
    ) -> list[tuple[int, int]] | None:
        """Construye ciclo alternado para el pivotaje MODI."""
        path: list[tuple[int, int]] = [(start_i, start_j)]

        def dfs(current: tuple[int, int], depth: int, horizontal: bool) -> bool:
            if depth > 0 and current == (start_i, start_j):
                return True
            if depth > 2 * (m + n):
                return False
            ci, cj = current
            if horizontal:
                for j in range(n):
                    if j == cj:
                        continue
                    if (ci, j) in basic or (ci, j) == (start_i, start_j):
                        nxt = (ci, j)
                        if nxt in path and nxt != (start_i, start_j):
                            continue
                        path.append(nxt)
                        if dfs(nxt, depth + 1, False):
                            return True
                        path.pop()
            else:
                for i in range(m):
                    if i == ci:
                        continue
                    if (i, cj) in basic or (i, cj) == (start_i, start_j):
                        nxt = (i, cj)
                        if nxt in path and nxt != (start_i, start_j):
                            continue
                        path.append(nxt)
                        if dfs(nxt, depth + 1, True):
                            return True
                        path.pop()
            return False

        if dfs((start_i, start_j), 0, True):
            return path
        return None

    # ------------------------------------------------------------------ #
    # API pública
    # ------------------------------------------------------------------ #
    def solve(self) -> dict[str, Any]:
        """Ejecuta pipeline completo y retorna JSON serializable."""
        self.steps = []
        supplies, demands, costs, origins, destinations = self._balance_problem()
        allocation = self._vam_initial(supplies, demands, costs, origins, destinations)
        final_alloc, total_cost = self._modi_optimize(
            allocation, costs, origins, destinations
        )

        self.steps.append(
            TransportStep(
                phase="result",
                title="Solución óptima",
                description=f"Costo total mínimo de transporte: {total_cost:.2f}",
                matrix=self._allocation_display(final_alloc, costs),
                row_labels=origins,
                col_labels=destinations,
                allocations=self._flat_allocations(
                    final_alloc, costs, origins, destinations
                ),
                extra={"total_cost": total_cost},
            )
        )

        return {
            "original": {
                "supplies": self.original_supplies,
                "demands": self.original_demands,
                "costs": self.original_costs,
                "origin_names": self.origin_names,
                "destination_names": self.destination_names,
            },
            "balanced": {
                "supplies": supplies,
                "demands": demands,
                "costs": costs,
                "origin_names": origins,
                "destination_names": destinations,
            },
            "dummy_added": self.dummy_added,
            "total_supply": sum(self.original_supplies),
            "total_demand": sum(self.original_demands),
            "total_cost": total_cost,
            "final_allocation": final_alloc,
            "steps": [self._step_to_dict(s) for s in self.steps],
        }

    @staticmethod
    def _step_to_dict(step: TransportStep) -> dict[str, Any]:
        return {
            "phase": step.phase,
            "title": step.title,
            "description": step.description,
            "matrix": step.matrix,
            "row_labels": step.row_labels,
            "col_labels": step.col_labels,
            "allocations": step.allocations,
            "extra": step.extra,
        }
