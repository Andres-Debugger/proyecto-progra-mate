"""
Módulo 3 - Integración con API Groq (llama3-8b-8192).

Genera análisis cualitativo como Director de Operaciones (COO).
"""

from __future__ import annotations

import os
from typing import Any

try:
    from groq import Groq  # type: ignore
except Exception:
    Groq = None  # type: ignore


class GroqAnalysisService:
    """Encapsula la comunicación con Groq y la construcción del prompt dinámico.

    Si la librería `groq` o la variable de entorno no están disponibles,
    proporciona un analizador offline que genera un resumen heurístico.
    """

    MODEL_ID = "llama3-8b-8192"

    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or os.environ.get("GROQ_API_KEY", "")
        self._offline = False
        if Groq is None or not self.api_key:
            # Modo offline: no requiere dependencias ni clave
            self._offline = True
            self._client = None
        else:
            self._client = Groq(api_key=self.api_key)

    def build_coo_prompt(
        self,
        transport_data: dict[str, Any],
        transport_solution: dict[str, Any],
        assignment_data: dict[str, Any],
        assignment_solution: dict[str, Any],
    ) -> str:
        """Construye prompt dinámico con datos y soluciones numéricas."""
        t_orig = transport_data.get("origin_names", [])
        t_dest = transport_data.get("destination_names", [])
        supplies = transport_data.get("supplies", [])
        demands = transport_data.get("demands", [])
        costs = transport_data.get("costs", [])

        alloc_lines = []
        for a in transport_solution.get("steps", []):
            if a.get("phase") == "result" and a.get("allocations"):
                for item in a["allocations"]:
                    alloc_lines.append(
                        f"  - {item['origin']} → {item['destination']}: "
                        f"{item['quantity']} uds × ${item['unit_cost']} = "
                        f"${item['total_cost']:.2f}"
                    )
        if not alloc_lines:
            final = transport_solution.get("final_allocation", [])
            for i, row in enumerate(final):
                for j, qty in enumerate(row):
                    if qty > 0:
                        alloc_lines.append(
                            f"  - {t_orig[i]} → {t_dest[j]}: {qty} unidades"
                        )

        assign_lines = [
            f"  - {a['engineer']} → {a['module']}: {a['days']} días"
            for a in assignment_solution.get("assignment", [])
        ]

        return f"""Eres el Director de Operaciones (COO) de NexusCore Systems.
Analiza los siguientes resultados de optimización logística y de talento.
Responde en español, de forma ejecutiva y estructurada (máximo 600 palabras).

## MÓDULO 1 - TRANSPORTE (Cadena de Suministro)
Orígenes: {t_orig}
Ofertas: {supplies}
Destinos: {t_dest}
Demandas: {demands}
Matriz de costos unitarios: {costs}
Costo total óptimo calculado: {transport_solution.get('total_cost', 'N/A')}
Dummy agregado: {transport_solution.get('dummy_added', 'ninguno')}
Asignación óptima:
{chr(10).join(alloc_lines) if alloc_lines else '  (ver solución numérica)'}

## MÓDULO 2 - ASIGNACIÓN (Gestión de Talento)
Ingenieros: {assignment_data.get('row_names', [])}
Módulos: {assignment_data.get('col_names', [])}
Matriz de tiempos (días): {assignment_data.get('cost_matrix', [])}
Tiempo total mínimo: {assignment_solution.get('total_time', 'N/A')} días
Asignación óptima:
{chr(10).join(assign_lines) if assign_lines else '  (pendiente)'}

## TU ANÁLISIS DEBE INCLUIR:
1. Cuellos de botella en la cadena de suministro
2. Riesgos logísticos y de costo
3. Balance de carga de trabajo del equipo de ingeniería
4. Recomendaciones estratégicas accionables para la dirección
"""

    def analyze(
        self,
        transport_data: dict[str, Any],
        transport_solution: dict[str, Any],
        assignment_data: dict[str, Any],
        assignment_solution: dict[str, Any],
    ) -> dict[str, Any]:
        """Envía prompt a Groq y retorna respuesta textual."""
        prompt = self.build_coo_prompt(
            transport_data,
            transport_solution,
            assignment_data,
            assignment_solution,
        )
        if not self._offline and self._client is not None:
            response = self._client.chat.completions.create(
                model=self.MODEL_ID,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Eres un COO experto en logística y gestión de talento tech. "
                            "Responde siempre en español con tono profesional."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.4,
                max_tokens=1200,
            )
            content = response.choices[0].message.content or ""
            return {
                "analysis": content,
                "model": self.MODEL_ID,
                "prompt_preview": prompt[:500] + "...",
            }

        # --- Modo offline: generar análisis heurístico simple ---
        lines: list[str] = []
        # Transporte: revisar asignaciones y costos
        total_cost = transport_solution.get("total_cost") or transport_solution.get("total_cost", 0)
        lines.append(f"Resumen: costo total estimado = {total_cost}")

        # Detectar cuellos de botella por orígenes/destinos con alta carga
        allocs = []
        for s in transport_solution.get("steps", []):
            if s.get("phase") == "result" and s.get("allocations"):
                allocs = s["allocations"]
                break
        if not allocs:
            allocs = transport_solution.get("final_allocation", [])

        load_by_origin = {}
        load_by_dest = {}
        for a in allocs:
            o = a.get("origin")
            d = a.get("destination")
            q = float(a.get("quantity", 0))
            load_by_origin[o] = load_by_origin.get(o, 0) + q
            load_by_dest[d] = load_by_dest.get(d, 0) + q

        if load_by_origin:
            max_o = max(load_by_origin.items(), key=lambda x: x[1])
            lines.append(f"Posible cuello de botella (origen): {max_o[0]} → carga {max_o[1]}")
        if load_by_dest:
            max_d = max(load_by_dest.items(), key=lambda x: x[1])
            lines.append(f"Posible presión en destino: {max_d[0]} → carga {max_d[1]}")

        # Asignación: balance de carga
        assign_lines = []
        total_time = assignment_solution.get("total_time") or 0
        for a in assignment_solution.get("assignment", []):
            assign_lines.append(f"{a.get('engineer')} → {a.get('module')}: {a.get('days')} d")
        lines.append(f"Tiempo total mínimo (asignación): {total_time}")

        # Recomendaciones simples
        recs = []
        recs.append("Revisar orígenes con alta carga y evaluar redistribución.")
        recs.append("Considerar rutas alternativas con menor costo unitario.")
        recs.append("Balancear asignaciones de trabajo entre ingenieros si hay variación significativa.")

        analysis = "\n".join(lines + ["", "Recomendaciones:"] + [f"- {r}" for r in recs])
        return {
            "analysis": analysis,
            "model": "offline",
            "prompt_preview": prompt[:500] + "...",
        }
