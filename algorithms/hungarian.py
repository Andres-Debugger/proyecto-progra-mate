"""
Módulo 2 - Método Húngaro (Asignación de Talento).

Implementación POO con registro exhaustivo de pasos geométricos y algebraicos.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any


@dataclass
class HungarianStep:
    """Paso individual del algoritmo húngaro para la UI."""

    phase: str
    title: str
    description: str
    matrix: list[list[float | str | None]]
    row_labels: list[str]
    col_labels: list[str]
    highlights: dict[str, Any] = field(default_factory=dict)


class HungarianMethodSolver:
    """
    Resuelve el problema de asignación cuadrada minimizando el tiempo total.
    Registra reducciones por fila/columna, cobertura de ceros y asignaciones.
    """

    def __init__(
        self,
        cost_matrix: list[list[float]],
        row_names: list[str] | None = None,
        col_names: list[str] | None = None,
    ) -> None:
        self._validate(cost_matrix)
        self.original_matrix = [[float(c) for c in row] for row in cost_matrix]
        n = len(cost_matrix)
        self.row_names = row_names or [f"Ingeniero {i + 1}" for i in range(n)]
        self.col_names = col_names or [f"Módulo {j + 1}" for j in range(n)]
        self.steps: list[HungarianStep] = []

    @staticmethod
    def _validate(matrix: list[list[float]]) -> None:
        n = len(matrix)
        if n < 2:
            raise ValueError("La matriz de asignación debe ser al menos 2×2.")
        for row in matrix:
            if len(row) != n:
                raise ValueError("La matriz debe ser cuadrada (N×N).")
            if any(c < 0 for c in row):
                raise ValueError("Los tiempos no pueden ser negativos.")

    @classmethod
    def corporate_default(cls) -> dict[str, Any]:
        """Caso base: 4 ingenieros × 4 módulos."""
        return {
            "row_names": ["Ing. 1", "Ing. 2", "Ing. 3", "Ing. 4"],
            "col_names": [
                "Finanzas",
                "Seguridad",
                "Procesamiento",
                "API Gateway",
            ],
            "cost_matrix": [
                [12, 9, 11, 8],
                [10, 14, 12, 11],
                [8, 11, 15, 9],
                [9, 10, 12, 13],
            ],
        }

    def _log(
        self,
        phase: str,
        title: str,
        description: str,
        matrix: list[list[float]],
        highlights: dict[str, Any] | None = None,
    ) -> None:
        display = [[round(v, 4) if isinstance(v, float) else v for v in row] for row in matrix]
        self.steps.append(
            HungarianStep(
                phase=phase,
                title=title,
                description=description,
                matrix=display,
                row_labels=list(self.row_names),
                col_labels=list(self.col_names),
                highlights=highlights or {},
            )
        )

    # ------------------------------------------------------------------ #
    # Cobertura mínima de ceros (líneas)
    # ------------------------------------------------------------------ #
    @staticmethod
    def _max_independent_zeros(
        matrix: list[list[float]],
    ) -> tuple[int, list[int], list[int]]:
        """
        Encuentra asignación máxima de ceros independientes mediante
        matching bipartito (equivalente a cubrir con mínimo de líneas).
        """
        n = len(matrix)
        INF = 10**9

        # Convertir a costos 0/1 para ceros
        adj = [
            [j for j in range(n) if abs(matrix[i][j]) < 1e-9]
            for i in range(n)
        ]

        match_r = [-1] * n
        match_c = [-1] * n

        def try_match(row: int, seen: list[bool]) -> bool:
            for col in adj[row]:
                if seen[col]:
                    continue
                seen[col] = True
                if match_c[col] == -1 or try_match(match_c[col], seen):
                    match_r[row] = col
                    match_c[col] = row
                    return True
            return False

        count = 0
        for i in range(n):
            seen = [False] * n
            if try_match(i, seen):
                count += 1

        return count, match_r, match_c

    def _minimum_lines_cover(
        self, matrix: list[list[float]]
    ) -> tuple[int, list[int], list[int]]:
        """
        Teorema de König: número mínimo de líneas = n - matching máximo de ceros.
        Las líneas son filas NO marcadas + columnas marcadas (procedimiento estándar).
        """
        n = len(matrix)
        count, match_r, _ = self._max_independent_zeros(matrix)
        lines_needed = n - count

        # Filas/columnas con asignación de cero en el matching
        assigned_row = {i for i in range(n) if match_r[i] >= 0}
        assigned_col = {match_r[i] for i in range(n) if match_r[i] >= 0}

        marked_rows: set[int] = set()
        marked_cols: set[int] = set()

        # Filas sin cero asignado en el matching
        for i in range(n):
            if i not in assigned_row:
                marked_rows.add(i)

        changed = True
        while changed:
            changed = False
            for i in list(marked_rows):
                for j in range(n):
                    if abs(matrix[i][j]) < 1e-9 and j not in marked_cols:
                        marked_cols.add(j)
                        changed = True
            for j in list(marked_cols):
                for i in range(n):
                    if i in assigned_row and match_r[i] == j and i not in marked_rows:
                        marked_rows.add(i)
                        changed = True

        line_rows = [i for i in range(n) if i not in marked_rows]
        line_cols = list(marked_cols)
        return lines_needed, line_rows, line_cols

    # ------------------------------------------------------------------ #
    # Resolución principal
    # ------------------------------------------------------------------ #
    def solve(self) -> dict[str, Any]:
        """Pipeline completo del método húngaro."""
        self.steps = []
        matrix = copy.deepcopy(self.original_matrix)
        n = len(matrix)

        self._log(
            "initial",
            "Matriz inicial de tiempos (días)",
            "Matriz de costos/tiempos original ingresada por el usuario.",
            matrix,
        )

        # Paso 1: reducción por filas
        row_mins = [min(row) for row in matrix]
        for i in range(n):
            for j in range(n):
                matrix[i][j] -= row_mins[i]
        self._log(
            "row_reduce",
            "Reducción por filas",
            f"Restar mínimo de cada fila: {row_mins}",
            matrix,
            {"row_mins": row_mins},
        )

        # Paso 2: reducción por columnas
        col_mins = [min(matrix[i][j] for i in range(n)) for j in range(n)]
        for j in range(n):
            for i in range(n):
                matrix[i][j] -= col_mins[j]
        self._log(
            "col_reduce",
            "Reducción por columnas",
            f"Restar mínimo de cada columna: {col_mins}",
            matrix,
            {"col_mins": col_mins},
        )

        iteration = 0
        while True:
            iteration += 1
            lines, line_rows, line_cols = self._minimum_lines_cover(matrix)
            self._log(
                "cover",
                f"Cobertura de ceros - Iteración {iteration}",
                (
                    f"Líneas mínimas necesarias: {lines} "
                    f"(filas marcadas: {line_rows}, columnas: {line_cols}). "
                    f"Se requieren {n} líneas para optimidad."
                ),
                matrix,
                {
                    "lines": lines,
                    "line_rows": line_rows,
                    "line_cols": line_cols,
                    "lines_needed": lines,
                },
            )

            if lines >= n:
                break

            # Paso 3: ajuste - restar mínimo no cubierto
            uncovered_min = INF = 10**9
            for i in range(n):
                for j in range(n):
                    row_covered = i in line_rows
                    col_covered = j in line_cols
                    if not row_covered and not col_covered:
                        uncovered_min = min(uncovered_min, matrix[i][j])

            if uncovered_min >= INF:
                uncovered_min = 0.0

            for i in range(n):
                for j in range(n):
                    if i in line_rows and j in line_cols:
                        matrix[i][j] += uncovered_min
                    elif i not in line_rows and j not in line_cols:
                        matrix[i][j] -= uncovered_min

            self._log(
                "adjust",
                f"Ajuste matricial - Iteración {iteration}",
                (
                    f"Mínimo elemento no cubierto = {uncovered_min:.4f}. "
                    "Sumar a intersección de líneas, restar al resto."
                ),
                matrix,
                {"uncovered_min": uncovered_min},
            )

            if iteration > 20:
                break

        # Asignación final: un cero por fila y columna
        assignment = self._extract_assignment(matrix)
        total_time = sum(
            self.original_matrix[i][assignment[i]]
            for i in range(n)
            if assignment[i] is not None
        )

        assignment_detail = []
        for i in range(n):
            j = assignment[i]
            if j is not None:
                assignment_detail.append(
                    {
                        "engineer": self.row_names[i],
                        "module": self.col_names[j],
                        "days": self.original_matrix[i][j],
                    }
                )

        self._log(
            "result",
            "Asignación óptima",
            f"Tiempo total mínimo: {total_time:.2f} días. "
            + ", ".join(
                f"{self.row_names[i]} → {self.col_names[assignment[i]]} "
                f"({self.original_matrix[i][assignment[i]]} d)"
                for i in range(n)
                if assignment[i] is not None
            ),
            matrix,
            {
                "assignment": assignment,
                "assignment_detail": assignment_detail,
                "total_time": total_time,
            },
        )

        return {
            "original_matrix": self.original_matrix,
            "row_names": self.row_names,
            "col_names": self.col_names,
            "total_time": total_time,
            "assignment": assignment_detail,
            "steps": [self._step_to_dict(s) for s in self.steps],
        }

    def _extract_assignment(self, matrix: list[list[float]]) -> list[int | None]:
        """Greedy sobre ceros independientes para asignación final."""
        n = len(matrix)
        assignment: list[int | None] = [None] * n
        col_used = [False] * n
        for i in range(n):
            for j in range(n):
                if abs(matrix[i][j]) < 1e-9 and not col_used[j] and assignment[i] is None:
                    assignment[i] = j
                    col_used[j] = True
        # Completar si falta
        for i in range(n):
            if assignment[i] is None:
                j = min(range(n), key=lambda c: self.original_matrix[i][c])
                assignment[i] = j
        return assignment

    @staticmethod
    def _step_to_dict(step: HungarianStep) -> dict[str, Any]:
        return {
            "phase": step.phase,
            "title": step.title,
            "description": step.description,
            "matrix": step.matrix,
            "row_labels": step.row_labels,
            "col_labels": step.col_labels,
            "highlights": step.highlights,
        }
