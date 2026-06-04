"""
NEXUSCORE SYSTEMS - Punto de entrada Flask.

Sistema Web Dinámico de Logística y Optimización de Talento.
"""

from __future__ import annotations

import os

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, send_file
from io import BytesIO

from algorithms.hungarian import HungarianMethodSolver
from algorithms.transport import TransportProblemSolver
from services.groq_service import GroqAnalysisService
from services.pdf_service import NexusCorePDFExporter

load_dotenv()

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False


def _parse_float_list(values: list) -> list[float]:
    """Convierte lista a floats con validación."""
    result = []
    for v in values:
        try:
            f = float(v)
            if f != f:  # NaN
                raise ValueError("Valor numérico inválido (NaN).")
            result.append(f)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Valor no numérico: {v}") from exc
    return result


# ------------------------------------------------------------------ #
# Vistas
# ------------------------------------------------------------------ #
@app.route("/")
def index():
    """Página principal con los tres módulos."""
    return render_template("index.html")


# ------------------------------------------------------------------ #
# API Módulo 1 - Transporte
# ------------------------------------------------------------------ #
@app.route("/api/transport/default", methods=["GET"])
def transport_default():
    """Carga datos por defecto del caso base corporativo."""
    return jsonify(TransportProblemSolver.corporate_default())


@app.route("/api/transport/solve", methods=["POST"])
def transport_solve():
    """Resuelve problema de transporte con validación estricta."""
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Cuerpo JSON requerido."}), 400
    try:
        supplies = _parse_float_list(data.get("supplies", []))
        demands = _parse_float_list(data.get("demands", []))
        costs_raw = data.get("costs", [])
        costs = [_parse_float_list(row) for row in costs_raw]
        origins = data.get("origin_names") or []
        destinations = data.get("destination_names") or []
        if len(origins) != len(supplies):
            origins = [f"Origen {i + 1}" for i in range(len(supplies))]
        if len(destinations) != len(demands):
            destinations = [f"Destino {j + 1}" for j in range(len(demands))]

        solver = TransportProblemSolver(
            supplies, demands, costs, origins, destinations
        )
        result = solver.solve()
        return jsonify({"success": True, "solution": result})
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": f"Error interno: {exc}"}), 500


# ------------------------------------------------------------------ #
# API Módulo 2 - Asignación (Húngaro)
# ------------------------------------------------------------------ #
@app.route("/api/assignment/default", methods=["GET"])
def assignment_default():
    """Carga caso base de 4 ingenieros × 4 módulos."""
    return jsonify(HungarianMethodSolver.corporate_default())


@app.route("/api/assignment/solve", methods=["POST"])
def assignment_solve():
    """Resuelve asignación con método húngaro."""
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Cuerpo JSON requerido."}), 400
    try:
        matrix_raw = data.get("cost_matrix", [])
        matrix = [_parse_float_list(row) for row in matrix_raw]
        row_names = data.get("row_names") or []
        col_names = data.get("col_names") or []
        n = len(matrix)
        if len(row_names) != n:
            row_names = [f"Ingeniero {i + 1}" for i in range(n)]
        if len(col_names) != n:
            col_names = [f"Módulo {j + 1}" for j in range(n)]

        solver = HungarianMethodSolver(matrix, row_names, col_names)
        result = solver.solve()
        return jsonify({"success": True, "solution": result})
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": f"Error interno: {exc}"}), 500


# ------------------------------------------------------------------ #
# API Módulo 3 - Groq y PDF
# ------------------------------------------------------------------ #
@app.route("/api/analyze", methods=["POST"])
def analyze_with_groq():
    """Optimizar y analizar vía Groq COO."""
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Cuerpo JSON requerido."}), 400
    try:
        transport_data = data.get("transport_data", {})
        transport_solution = data.get("transport_solution", {})
        assignment_data = data.get("assignment_data", {})
        assignment_solution = data.get("assignment_solution", {})

        if not transport_solution or not assignment_solution:
            return jsonify(
                {"error": "Debe resolver primero los Módulos 1 y 2."}
            ), 400

        service = GroqAnalysisService()
        result = service.analyze(
            transport_data,
            transport_solution,
            assignment_data,
            assignment_solution,
        )
        return jsonify({"success": True, **result})
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": f"Error al consultar Groq: {exc}"}), 500


@app.route("/api/export/pdf", methods=["POST"])
def export_pdf():
    """Genera PDF formal descargable."""
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Cuerpo JSON requerido."}), 400
    try:
        groq_analysis = data.get("groq_analysis", "")
        if not groq_analysis:
            return jsonify(
                {"error": "Ejecute 'Optimizar y Analizar' antes de exportar."}
            ), 400

        exporter = NexusCorePDFExporter()
        pdf_bytes = exporter.generate(
            data.get("transport_data", {}),
            data.get("transport_solution", {}),
            data.get("assignment_data", {}),
            data.get("assignment_solution", {}),
            groq_analysis,
        )
        return send_file(
            BytesIO(pdf_bytes),
            mimetype="application/pdf",
            as_attachment=True,
            download_name="NexusCore_Informe_Optimizacion.pdf",
        )
    except Exception as exc:
        return jsonify({"error": f"Error al generar PDF: {exc}"}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "1") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug)
