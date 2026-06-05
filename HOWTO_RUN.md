Guía rápida: ejecutar el proyecto en una máquina con solo Python

Objetivo
- Permitir ejecutar la aplicación sin instalar paquetes o tener permisos de administrador.

Qué se agregó
- `run_no_deps.py`: servidor HTTP que sirve la UI y expone las mismas APIs. Usa solo la biblioteca estándar.
- `static_index.html`: versión estática pre-renderizada de la interfaz (sin Jinja/Flask).
- `services/groq_service.py`: ahora detecta si falta la librería `groq` o la clave y usa un analizador OFFLINE.
- `services/pdf_service.py`: si `reportlab` no está disponible, genera un PDF simple sin dependencias.

Instrucciones para ejecutar
1. Abrir terminal en la carpeta del proyecto (donde está `run_no_deps.py`).
2. Ejecutar:

```bash
python run_no_deps.py
```

3. Abrir en el navegador: http://localhost:5000

Notas y limitaciones
- Si la máquina tiene la librería `groq` instalada y la variable de entorno `GROQ_API_KEY`, el análisis usará el servicio real.
- Si `reportlab` está instalado, se usará para un PDF más rico; si no, se entregará un PDF básico sin fuentes incrustadas.
- No se requieren permisos de administrador ni instalaciones para usar `run_no_deps.py`.

Sugerencias para la defensa
- Explica que el servidor de respaldo (`run_no_deps.py`) replica el comportamiento de las APIs sin necesitar dependencias.
- Menciona que los módulos algorítmicos (`algorithms/`) son puros en Python y funcionan igual que en la versión Flask.
- Si te preguntan por la IA o PDF, indica que hay modo "online" (si están presentes) y modo "offline" para demostración en entorno restringido.

¿Quieres que ejecute una prueba local (si tengo permiso) o que modifique los mensajes del README en otro estilo?