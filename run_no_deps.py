#!/usr/bin/env python3
"""
Servidor HTTP minimal que permite ejecutar la aplicación sin instalar dependencias.
- Sirve la interfaz estática pre-renderizada `static_index.html`.
- Expone las mismas API usadas por la UI: transporte, asignación, análisis y exportar PDF.
- Usa únicamente la biblioteca estándar de Python y los módulos locales en `algorithms/` y `services/`.

Ejecutar: `python run_no_deps.py` y abrir http://localhost:5000
"""

from http.server import BaseHTTPRequestHandler, HTTPServer
import socketserver
import json
import os
import urllib.parse
import mimetypes
from io import BytesIO

from algorithms.transport import TransportProblemSolver
from algorithms.hungarian import HungarianMethodSolver
from services.groq_service import GroqAnalysisService
from services.pdf_service import NexusCorePDFExporter

HERE = os.path.dirname(__file__)
STATIC_ROOT = os.path.join(HERE, "static")
INDEX_FILE = os.path.join(HERE, "static_index.html")

PORT = int(os.environ.get("PORT", "5000"))


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, obj, status=200):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _serve_file(self, path):
        try:
            with open(path, "rb") as f:
                data = f.read()
            ctype, _ = mimetypes.guess_type(path)
            if ctype is None:
                ctype = "application/octet-stream"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except FileNotFoundError:
            self.send_response(404)
            self.end_headers()

    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        path = url.path
        if path in ("/", "/index.html"):
            return self._serve_file(INDEX_FILE)
        if path.startswith("/static/"):
            fs_path = os.path.join(HERE, path.lstrip("/"))
            return self._serve_file(fs_path)
        if path == "/api/transport/default":
            return self._send_json(TransportProblemSolver.corporate_default())
        if path == "/api/assignment/default":
            return self._send_json(HungarianMethodSolver.corporate_default())
        # Not found
        self.send_response(404)
        self.end_headers()

    def _read_json_body(self):
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return None
        body = self.rfile.read(length)
        try:
            return json.loads(body.decode("utf-8"))
        except Exception:
            return None

    def do_POST(self):
        url = urllib.parse.urlparse(self.path)
        path = url.path
        data = self._read_json_body()
        if path == "/api/transport/solve":
            if not data:
                return self._send_json({"error": "Cuerpo JSON requerido."}, status=400)
            try:
                supplies = [float(x) for x in data.get("supplies", [])]
                demands = [float(x) for x in data.get("demands", [])]
                costs = [[float(c) for c in row] for row in data.get("costs", [])]
                origins = data.get("origin_names") or []
                destinations = data.get("destination_names") or []
                solver = TransportProblemSolver(supplies, demands, costs, origins, destinations)
                result = solver.solve()
                return self._send_json({"success": True, "solution": result})
            except ValueError as exc:
                return self._send_json({"error": str(exc)}, status=400)
            except Exception as exc:
                return self._send_json({"error": f"Error interno: {exc}"}, status=500)

        if path == "/api/assignment/solve":
            if not data:
                return self._send_json({"error": "Cuerpo JSON requerido."}, status=400)
            try:
                matrix = [[float(x) for x in row] for row in data.get("cost_matrix", [])]
                rows = data.get("row_names") or []
                cols = data.get("col_names") or []
                solver = HungarianMethodSolver(matrix, rows, cols)
                result = solver.solve()
                return self._send_json({"success": True, "solution": result})
            except ValueError as exc:
                return self._send_json({"error": str(exc)}, status=400)
            except Exception as exc:
                return self._send_json({"error": f"Error interno: {exc}"}, status=500)

        if path == "/api/analyze":
            if not data:
                return self._send_json({"error": "Cuerpo JSON requerido."}, status=400)
            try:
                transport_data = data.get("transport_data", {})
                transport_solution = data.get("transport_solution", {})
                assignment_data = data.get("assignment_data", {})
                assignment_solution = data.get("assignment_solution", {})
                service = GroqAnalysisService()
                result = service.analyze(
                    transport_data,
                    transport_solution,
                    assignment_data,
                    assignment_solution,
                )
                return self._send_json({"success": True, **result})
            except ValueError as exc:
                return self._send_json({"error": str(exc)}, status=400)
            except Exception as exc:
                return self._send_json({"error": f"Error al analizar: {exc}"}, status=500)

        if path == "/api/export/pdf":
            if not data:
                return self._send_json({"error": "Cuerpo JSON requerido."}, status=400)
            try:
                groq_analysis = data.get("groq_analysis", "")
                if not groq_analysis:
                    return self._send_json({"error": "Ejecute 'Optimizar y Analizar' antes de exportar."}, status=400)
                exporter = NexusCorePDFExporter()
                pdf_bytes = exporter.generate(
                    data.get("transport_data", {}),
                    data.get("transport_solution", {}),
                    data.get("assignment_data", {}),
                    data.get("assignment_solution", {}),
                    groq_analysis,
                )
                self.send_response(200)
                self.send_header("Content-Type", "application/pdf")
                self.send_header("Content-Disposition", "attachment; filename=Informe_NexusCore.pdf")
                self.send_header("Content-Length", str(len(pdf_bytes)))
                self.end_headers()
                self.wfile.write(pdf_bytes)
                return
            except Exception as exc:
                return self._send_json({"error": f"Error al generar PDF: {exc}"}, status=500)

        self.send_response(404)
        self.end_headers()


if __name__ == "__main__":
    print(f"Iniciando servidor en http://0.0.0.0:{PORT} — sin dependencias externas")
    with HTTPServer(("0.0.0.0", PORT), Handler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("Servidor detenido.")
