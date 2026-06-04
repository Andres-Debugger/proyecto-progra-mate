# NEXUSCORE SYSTEMS

Sistema Web Dinámico de Logística y Optimización de Talento.

## Estructura del proyecto

```
parcial4/
├── app.py                      # Servidor Flask (punto de entrada)
├── requirements.txt
├── .env.example
├── algorithms/
│   ├── __init__.py
│   ├── transport.py            # POO: Problema de transporte (VAM + MODI)
│   └── hungarian.py            # POO: Método Húngaro
├── services/
│   ├── groq_service.py         # Integración API Groq (llama3-8b-8192)
│   └── pdf_service.py          # Exportación PDF con membrete corporativo
├── templates/
│   ├── base.html
│   └── index.html
└── static/
    ├── css/style.css
    └── js/
        ├── transport.js
        ├── assignment.js
        └── integration.js
```

## Requisitos

- Python 3.10+
- Clave API de [Groq](https://console.groq.com/)

## Ejecución

```bash
python app.py
```

Abrir en el navegador: **http://localhost:5000**

## Módulos

| Módulo | Descripción |
|--------|-------------|
| **1 - Transporte** | Matriz m×n dinámica, balanceo en tiempo real, nodo ficticio automático, VAM + MODI paso a paso |
| **2 - Asignación** | Matriz N×N (ingenieros × módulos), Método Húngaro con todos los pasos |
| **3 - Integración** | Análisis COO vía Groq + PDF formal descargable |

## Datos por defecto

- **Transporte:** 3 plantas (250, 400, 350) → 4 data centers (200, 300, 250, 250) con costos del enunciado.
- **Asignación:** 4 ingenieros × 4 módulos (Finanzas, Seguridad, Procesamiento, API Gateway).

Botones **"Cargar datos por defecto"** en cada módulo.

## API REST

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/api/transport/default` | Caso base corporativo |
| POST | `/api/transport/solve` | Resolver transporte |
| GET | `/api/assignment/default` | Caso base asignación |
| POST | `/api/assignment/solve` | Resolver húngaro |
| POST | `/api/analyze` | Análisis Groq COO |
| POST | `/api/export/pdf` | Descargar PDF |
