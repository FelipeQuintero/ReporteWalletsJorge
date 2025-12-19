"""
settings.py — Configuración global del proyecto GeneradorReporteCompliance
Autor: Jorge Jiménez
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# ==========================================================
# === CARGA DE VARIABLES DE ENTORNO ========================
# ==========================================================
# Si tienes un archivo .env (para credenciales o tokens), lo cargamos automáticamente.
load_dotenv()

# ==========================================================
# === RUTAS BASE DEL PROYECTO ==============================
# ==========================================================
# Carpeta raíz del proyecto
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Carpeta donde se almacenan los reportes generados
REPORTS_DIR = BASE_DIR / "reports"
REPORTS_DIR.mkdir(exist_ok=True)

# Carpeta donde se encuentran los archivos de datos (Excel, CSV, etc.)
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

# Carpeta para los archivos de logs del sistema
LOGS_DIR = BASE_DIR / "logs"
LOGS_DIR.mkdir(exist_ok=True)

# Carpeta de recursos estáticos (logos, íconos, etc.)
ASSETS_DIR = BASE_DIR / "assets"
ASSETS_DIR.mkdir(exist_ok=True)

# ==========================================================
# === CONFIGURACIONES DE APLICACIÓN ========================
# ==========================================================
# Nombre del proyecto
APP_NAME = "GeneradorReporteCompliance"

# Configuración general
DEBUG = True  # Cambia a False en producción
DEFAULT_ENCODING = "utf-8"

# ==========================================================
# === CONFIGURACIONES DE LOGGING ===========================
# ==========================================================
LOG_FILE_PATH = LOGS_DIR / "compliance_report.log"

LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "standard": {
            "format": "[%(asctime)s] [%(levelname)s] [%(name)s] — %(message)s",
            "datefmt": "%Y-%m-%d %H:%M:%S",
        },
    },
    "handlers": {
        "file": {
            "level": "INFO",
            "class": "logging.FileHandler",
            "filename": LOG_FILE_PATH,
            "formatter": "standard",
            "encoding": "utf-8",
        },
        "console": {
            "level": "DEBUG",
            "class": "logging.StreamHandler",
            "formatter": "standard",
        },
    },
    "loggers": {
        "": {  # raíz
            "handlers": ["file", "console"],
            "level": "DEBUG" if DEBUG else "INFO",
            "propagate": True,
        },
    },
}

# ==========================================================
# === MODELO DE SCORING Y RIESGO ===========================
# ==========================================================
# Pesos del Modelo de Scoring
WEIGHTS = {
    "w1_contaminacion": 0.45,
    "w2_riesgo_fuente": 0.20,
    "w3_riesgo_uso": 0.20,
    "w4_wallet_status": 0.15,
}

# Mapeo de Niveles de Riesgo
RIESGO_MAP = {
    "LOW": 0.0,
    "MEDIUM": 0.5,
    "HIGH": 1.0,
    "UNKNOWN": 0.5,
}

# Mapeo de Estados de Wallet
WALLET_STATUS_MAP = {
    "ACTIVE": 0.0,
    "UNDER_REVIEW": 0.5,
    "BLOCKED": 1.0,
    "NEW": 0.25,
}

# Umbrales de Categorización
THRESHOLDS = {
    "low": 33,      # Score <= 33: BAJO
    "medium": 66,   # Score <= 66: MEDIO
    # Score > 66: ALTO
}

# Configuración de Aplicación Dash
DEFAULT_PORT = 8055
DEBUG_MODE = False

# ==========================================================
# === CONFIGURACIONES DE REPORTES ==========================
# ==========================================================
# Nombre por defecto del reporte generado
DEFAULT_REPORT_NAME = "Reporte_Compliance.pdf"

# Fuente y colores principales (puedes usarlos en pdf_generator)
REPORT_COLORS = {
    "header": "#2C3E50",
    "subheader": "#34495E",
    "accent": "#3498DB",
    "background": "#ECF0F1",
    "low_risk": "#27AE60",
    "medium_risk": "#F39C12",
    "high_risk": "#E74C3C",
}

# ==========================================================
# === VARIABLES DE CONEXIÓN (para futura expansión) ========
# ==========================================================
# Ejemplo de configuración para integrar APIs externas (Infolaft, Chainalysis, etc.)
API_KEYS = {
    "INFOLAFT_API_KEY": os.getenv("INFOLAFT_API_KEY", ""),
    "BLOCKCHAIN_ANALYSIS_KEY": os.getenv("BLOCKCHAIN_ANALYSIS_KEY", ""),
}

# ==========================================================
# === DEBUG INFO ===========================================
# ==========================================================
if DEBUG:
    print("🔧 Configuración cargada correctamente desde settings.py")
    print(f"📁 BASE_DIR: {BASE_DIR}")
    print(f"📂 REPORTS_DIR: {REPORTS_DIR}")
    print(f"📂 DATA_DIR: {DATA_DIR}")
    print(f"📂 LOGS_DIR: {LOGS_DIR}")
