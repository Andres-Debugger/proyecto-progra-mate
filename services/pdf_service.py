"""
Generación de PDF formal con membrete NexusCore Systems.
"""

from __future__ import annotations

import io
from datetime import datetime
from typing import Any

try:
    from reportlab.lib import colors  # type: ignore
    from reportlab.lib.pagesizes import letter  # type: ignore
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet  # type: ignore
    from reportlab.lib.units import inch  # type: ignore
    from reportlab.platypus import (
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )  # type: ignore


    class NexusCorePDFExporter:
        """Exporta informe consolidado usando reportlab cuando está disponible."""

        BRAND_COLOR = colors.HexColor("#0a2540")
        ACCENT_COLOR = colors.HexColor("#00d4aa")

        def generate(
            self,
            transport_data: dict[str, Any],
            transport_solution: dict[str, Any],
            assignment_data: dict[str, Any],
            assignment_solution: dict[str, Any],
            groq_analysis: str,
        ) -> bytes:
            """Retorna bytes del PDF listo para descarga (reportlab)."""
            buffer = io.BytesIO()
            doc = SimpleDocTemplate(
                buffer,
                pagesize=letter,
                rightMargin=50,
                leftMargin=50,
                topMargin=50,
                bottomMargin=50,
            )
            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                "NexusTitle",
                parent=styles["Heading1"],
                fontSize=22,
                textColor=self.BRAND_COLOR,
                spaceAfter=6,
            )
            subtitle_style = ParagraphStyle(
                "NexusSubtitle",
                parent=styles["Normal"],
                fontSize=11,
                textColor=colors.grey,
                spaceAfter=20,
            )
            heading_style = ParagraphStyle(
                "Section",
                parent=styles["Heading2"],
                fontSize=14,
                textColor=self.BRAND_COLOR,
                spaceBefore=16,
                spaceAfter=8,
            )
            body_style = ParagraphStyle(
                "Body",
                parent=styles["Normal"],
                fontSize=10,
                leading=14,
            )

            story: list[Any] = []

            # Membrete corporativo institucional
            story.append(Paragraph("NEXUSCORE SYSTEMS", title_style))
            story.append(
                Paragraph(
                    "Sistema Web Dinámico de Logística y Optimización de Talento",
                    subtitle_style,
                )
            )
            story.append(
                Paragraph(
                    f"<b>Informe Ejecutivo de Optimización</b><br/>"
                    f"Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M')}<br/>"
                    "División: Investigación de Operaciones | Clasificación: Corporativo",
                    body_style,
                )
            )
            story.append(Spacer(1, 0.3 * inch))

            # --- Transporte ---
            story.append(Paragraph("Módulo 1: Transporte (Cadena de Suministro)", heading_style))
            origins = transport_data.get("origin_names", [])
            destinations = transport_data.get("destination_names", [])
            supplies = transport_data.get("supplies", [])
            demands = transport_data.get("demands", [])
            costs = transport_data.get("costs", [])

            header = [""] + destinations
            cost_rows = [[origins[i]] + [str(costs[i][j]) for j in range(len(destinations))] for i in range(len(origins))]
            cost_rows.append(["Oferta"] + [str(s) for s in supplies])
            demand_row = ["Demanda"] + [str(d) for d in demands]
            t1 = Table([header] + cost_rows + [demand_row])
            t1.setStyle(self._table_style())
            story.append(Paragraph("<b>Tabla de entradas del usuario</b>", body_style))
            story.append(t1)
            story.append(Spacer(1, 0.15 * inch))

            total_cost = transport_solution.get("total_cost", 0)
            story.append(
                Paragraph(
                    f"<b>Solución numérica:</b> Costo total óptimo = <font color='#00a884'>"
                    f"${total_cost:,.2f}</font>",
                    body_style,
                )
            )
            result_step = next(
                (s for s in transport_solution.get("steps", []) if s.get("phase") == "result"),
                None,
            )
            if result_step and result_step.get("allocations"):
                alloc_header = ["Origen", "Destino", "Cantidad", "Costo Unit.", "Total"]
                alloc_data = [
                    [
                        a["origin"],
                        a["destination"],
                        f"{a['quantity']:.0f}",
                        f"${a['unit_cost']:.2f}",
                        f"${a['total_cost']:.2f}",
                    ]
                    for a in result_step["allocations"]
                ]
                t2 = Table([alloc_header] + alloc_data)
                t2.setStyle(self._table_style())
                story.append(Paragraph("<b>Asignación óptima de transporte</b>", body_style))
                story.append(t2)

            story.append(Spacer(1, 0.25 * inch))

            # --- Asignación ---
            story.append(Paragraph("Módulo 2: Asignación (Gestión de Talento)", heading_style))
            rows = assignment_data.get("row_names", [])
            cols = assignment_data.get("col_names", [])
            matrix = assignment_data.get("cost_matrix", [])

            a_header = [""] + cols
            a_rows = [[rows[i]] + [str(matrix[i][j]) for j in range(len(cols))] for i in range(len(rows))]
            t3 = Table([a_header] + a_rows)
            t3.setStyle(self._table_style())
            story.append(Paragraph("<b>Matriz de tiempos (días)</b>", body_style))
            story.append(t3)
            story.append(Spacer(1, 0.15 * inch))

            total_time = assignment_solution.get("total_time", 0)
            story.append(
                Paragraph(
                    f"<b>Solución numérica:</b> Tiempo total mínimo = "
                    f"<font color='#00a884'>{total_time:.2f} días</font>",
                    body_style,
                )
            )
            assign = assignment_solution.get("assignment", [])
            if assign:
                ah = ["Ingeniero", "Módulo", "Días"]
                ad = [[a["engineer"], a["module"], str(a["days"]) ] for a in assign]
                t4 = Table([ah] + ad)
                t4.setStyle(self._table_style())
                story.append(Paragraph("<b>Asignación óptima de talento</b>", body_style))
                story.append(t4)

            story.append(Spacer(1, 0.25 * inch))

            # --- Informe Groq ---
            story.append(
                Paragraph("Módulo 3: Informe Cualitativo (IA - Director de Operaciones)", heading_style)
            )
            for para in groq_analysis.split("\n"):
                if para.strip():
                    story.append(Paragraph(para.strip(), body_style))
                    story.append(Spacer(1, 0.08 * inch))

            story.append(Spacer(1, 0.3 * inch))
            story.append(
                Paragraph(
                    "<i>Documento generado automáticamente por NexusCore Systems. "
                    "Confidencial - Uso interno.</i>",
                    ParagraphStyle("Footer", parent=body_style, fontSize=8, textColor=colors.grey),
                )
            )

            doc.build(story)
            buffer.seek(0)
            return buffer.getvalue()

        def _table_style(self) -> TableStyle:
            return TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), self.BRAND_COLOR),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 10),
                    ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#f4f7fa")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eef2f7")]),
                ]
            )
except Exception:
    # Fallback mínimo que no requiere reportlab: genera un PDF muy simple en bytes.
    import mimetypes


    class NexusCorePDFExporter:
        """Generador PDF mínimo cuando `reportlab` no está instalado.

        Genera un PDF de una sola página con texto plano (no incrusta fuentes),
        suficiente para descargar un informe legible sin dependencias externas.
        """

        def _escape(self, s: str) -> str:
            return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

        def generate(
            self,
            transport_data: dict[str, Any],
            transport_solution: dict[str, Any],
            assignment_data: dict[str, Any],
            assignment_solution: dict[str, Any],
            groq_analysis: str,
        ) -> bytes:
            parts: list[str] = []
            parts.append("NEXUSCORE SYSTEMS\nInforme Ejecutivo de Optimización\n")
            parts.append(f"Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M')}\n\n")

            parts.append("--- Módulo 1: Transporte ---\n")
            parts.append(f"Orígenes: {transport_data.get('origin_names', [])}\n")
            parts.append(f"Destinos: {transport_data.get('destination_names', [])}\n")
            parts.append(f"Costo total estimado: {transport_solution.get('total_cost', 'N/A')}\n\n")

            parts.append("--- Módulo 2: Asignación ---\n")
            parts.append(f"Ingenieros: {assignment_data.get('row_names', [])}\n")
            parts.append(f"Módulos: {assignment_data.get('col_names', [])}\n")
            parts.append(f"Tiempo total mínimo: {assignment_solution.get('total_time', 'N/A')}\n\n")

            parts.append("--- Informe IA (modo offline) ---\n")
            parts.append(groq_analysis + "\n\n")

            parts.append("Documento generado automáticamente por NexusCore Systems.\n")

            text = "\n".join(parts)

            # Construir PDF muy básico
            def obj(n, data: bytes) -> bytes:
                return f"{n} 0 obj\n{data.decode('latin-1')}\nendobj\n".encode('latin-1')

            # Stream de contenido con texto usando Helvetica
            lines = []
            y = 750
            for line in text.splitlines():
                esc = self._escape(line)
                lines.append(f"BT /F1 10 Tf 50 {y} Td ({esc}) Tj ET")
                y -= 12

            content = "\n".join(lines).encode('latin-1')
            len_content = len(content)

            objs: list[bytes] = []
            objs.append(b"%PDF-1.4\n")
            objs.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
            objs.append(b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n")
            objs.append(b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n")
            objs.append(b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n")
            objs.append(f"5 0 obj\n<< /Length {len_content} >>\nstream\n".encode('latin-1') + content + b"\nendstream\nendobj\n")

            body = b"".join(objs)
            xref_start = len(body)
            xref = b"xref\n0 6\n0000000000 65535 f \n"
            # Offsets (rough but acceptable for simple PDF readers) – compute offsets
            offsets = []
            cur = 0
            for part in objs:
                offsets.append(cur)
                cur += len(part)
            # write offsets
            for off in offsets:
                xref += f"{off:010d} 00000 n \n".encode('latin-1')
            trailer = b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n" + str(xref_start).encode('latin-1') + b"\n%%EOF\n"
            pdf = body + xref + trailer
            return pdf
