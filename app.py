"""
app.py — Punto de entrada principal del sistema de análisis y generación de reportes de cumplimiento.
Autor: Jorge Jiménez
Proyecto: GeneradorReporteCompliance
"""

import os
from app.main import run_analysis
from app.config.logging_config import setup_logging, get_logger
from app.config.settings import REPORTS_DIR

def main():
    """Función principal del sistema."""
    # --- Configurar logging global ---
    setup_logging()
    logger = get_logger(__name__)

    logger.info("🧩 Iniciando aplicación de análisis de compliance...")

    try:
        # --- Ejecutar flujo principal ---
        run_analysis()

        # --- Confirmar finalización ---
        logger.info("✅ Análisis completado exitosamente.")
        print(f"📄 Reporte generado en: {REPORTS_DIR}")

    except Exception as e:
        logger.exception("❌ Error durante la ejecución principal:")
        print(f"❌ Error en la ejecución: {e}")

if __name__ == "__main__":
    main()
