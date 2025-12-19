"""
Configuración de logging para la aplicación.
"""
import os
import logging
import sys
from typing import Optional


def setup_logging(
    level: Optional[str] = None,
    log_format: Optional[str] = None,
) -> None:
    """
    Configura el sistema de logging para la aplicación.
    
    Args:
        level: Nivel de logging (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_format: Formato personalizado de los logs
    """
    if level is None:
        level = os.getenv("LOG_LEVEL", "INFO")
    
    if log_format is None:
        # Formato simple para mejor lectura de los mensajes con emojis
        log_format = "%(message)s"
    
    # Limpiar handlers existentes
    for handler in logging.root.handlers[:]:
        logging.root.removeHandler(handler)
    
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format=log_format,
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('compliance_report.log', mode='w', encoding='utf-8')
        ],
        force=True  # Forzar reconfiguración
    )


def get_logger(name: str) -> logging.Logger:
    """
    Obtiene un logger configurado con el nombre especificado.
    
    Args:
        name: Nombre del logger (generalmente __name__ del módulo)
    
    Returns:
        Logger configurado
    """
    return logging.getLogger(name)
