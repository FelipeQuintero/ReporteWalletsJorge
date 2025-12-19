"""
Módulo de cálculo de scoring y categorización de riesgo.
"""
import pandas as pd
import numpy as np
from typing import Union

from app.config.settings import WEIGHTS, RIESGO_MAP, WALLET_STATUS_MAP, THRESHOLDS
from app.config.logging_config import get_logger

logger = get_logger(__name__)


class RiskScoreCalculator:
    """
    Calculadora de scoring de riesgo para análisis de compliance.
    
    Implementa el modelo de scoring basado en:
    - Porcentaje de contaminación total
    - Nivel de riesgo de fuente de fondos
    - Nivel de riesgo de uso de fondos
    - Estado del wallet
    """
    
    def __init__(self, weights: dict = None):
        """
        Inicializa el calculador con los pesos del modelo.
        
        Args:
            weights: Diccionario con pesos personalizados. Si es None, usa WEIGHTS por defecto.
        """
        self.weights = weights if weights is not None else WEIGHTS
        self._validate_weights()
    
    def _validate_weights(self) -> None:
        """Valida que los pesos sumen 1.0."""
        total = sum(self.weights.values())
        if not np.isclose(total, 1.0, atol=0.01):
            logger.warning(f"Los pesos no suman 1.0 (suma actual: {total})")
    
    @staticmethod
    def normalize_contaminacion(pct_total: float) -> float:
        """
        Normaliza el porcentaje de contaminación a un valor entre 0 y 1.
        
        Args:
            pct_total: Porcentaje de contaminación (0-100)
        
        Returns:
            Valor normalizado entre 0.0 y 1.0
        """
        try:
            val = float(pct_total)
            return min(max(val, 0.0), 100.0) / 100.0
        except (ValueError, TypeError):
            return 0.0
    
    @staticmethod
    def normalize_riesgo(nivel_riesgo: Union[str, float]) -> float:
        """
        Normaliza el nivel de riesgo a un valor numérico.
        
        Args:
            nivel_riesgo: Nivel de riesgo (LOW, MEDIUM, HIGH, UNKNOWN)
        
        Returns:
            Valor normalizado según RIESGO_MAP
        """
        if pd.isna(nivel_riesgo):
            return RIESGO_MAP["UNKNOWN"]
        
        nivel_str = str(nivel_riesgo).strip().upper()
        return RIESGO_MAP.get(nivel_str, RIESGO_MAP["UNKNOWN"])
    
    @staticmethod
    def normalize_wallet_status(status: Union[str, float]) -> float:
        """
        Normaliza el estado del wallet a un valor numérico.
        
        Args:
            status: Estado del wallet (ACTIVE, UNDER_REVIEW, BLOCKED, NEW)
        
        Returns:
            Valor normalizado según WALLET_STATUS_MAP
        """
        if pd.isna(status):
            return WALLET_STATUS_MAP["UNDER_REVIEW"]
        
        status_str = str(status).strip().upper()
        return WALLET_STATUS_MAP.get(status_str, WALLET_STATUS_MAP["UNDER_REVIEW"])
    
    def compute_score(self, row: pd.Series) -> float:
        """
        Calcula el score de riesgo para una fila del DataFrame.
        
        Args:
            row: Serie de pandas con los datos de la transacción
        
        Returns:
            Score de riesgo (0-100)
        """
        # Normalizar cada componente
        contaminacion = self.normalize_contaminacion(
            row.get("pct_contaminacion_total_fuente", 0)
        )
        riesgo_fuente = self.normalize_riesgo(
            row.get("riesgo_fuente_fondos")
        )
        riesgo_uso = self.normalize_riesgo(
            row.get("riesgo_uso_fondos")
        )
        wallet_status = self.normalize_wallet_status(
            row.get("wallet_status")
        )
        
        # Calcular score ponderado
        score = 100.0 * (
            self.weights["w1_contaminacion"] * contaminacion +
            self.weights["w2_riesgo_fuente"] * riesgo_fuente +
            self.weights["w3_riesgo_uso"] * riesgo_uso +
            self.weights["w4_wallet_status"] * wallet_status
        )
        
        return round(float(score), 2)
    
    @staticmethod
    def categorize_risk(score: float) -> str:
        """
        Categoriza el score en nivel de riesgo (BAJO, MEDIO, ALTO).
        
        Args:
            score: Score de riesgo (0-100)
        
        Returns:
            Categoría de riesgo
        """
        if pd.isna(score):
            return "SIN DATOS"
        
        if score <= THRESHOLDS["low"]:
            return "BAJO"
        elif score <= THRESHOLDS["medium"]:
            return "MEDIO"
        else:
            return "ALTO"
    
    @staticmethod
    def get_category_color(category: str) -> str:
        """
        Obtiene el color Bootstrap asociado a una categoría de riesgo.
        
        Args:
            category: Categoría de riesgo
        
        Returns:
            Color Bootstrap (success, warning, danger, secondary)
        """
        color_map = {
            "BAJO": "success",
            "MEDIO": "warning",
            "ALTO": "danger",
            "SIN DATOS": "secondary",
        }
        return color_map.get(category, "secondary")
    
    def calculate_scores_for_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calcula scores para todas las filas de un DataFrame.
        
        Args:
            df: DataFrame con los datos
        
        Returns:
            DataFrame con columnas adicionales 'score_model_v1' y 'categoria_riesgo'
        """
        if df.empty:
            return df
        
        logger.info(f"Calculando scores para {len(df)} registros...")
        
        df = df.copy()
        df["score_model_v1"] = df.apply(self.compute_score, axis=1)
        df["categoria_riesgo"] = df["score_model_v1"].apply(self.categorize_risk)
        
        logger.info(f"Scores calculados exitosamente")
        
        return df


# Instancia global del calculador
_calculator = RiskScoreCalculator()

# Funciones de conveniencia para compatibilidad con código existente
def f_contaminacion(val: float) -> float:
    """Función de conveniencia para normalizar contaminación."""
    return _calculator.normalize_contaminacion(val)

def f_riesgo(val: Union[str, float]) -> float:
    """Función de conveniencia para normalizar riesgo."""
    return _calculator.normalize_riesgo(val)

def f_wallet_status(val: Union[str, float]) -> float:
    """Función de conveniencia para normalizar wallet status."""
    return _calculator.normalize_wallet_status(val)

def compute_score_row(row: pd.Series) -> float:
    """Función de conveniencia para calcular score de una fila."""
    return _calculator.compute_score(row)

def risk_category(score: float) -> str:
    """Función de conveniencia para categorizar riesgo."""
    return _calculator.categorize_risk(score)

def color_for_category(category: str) -> str:
    """Función de conveniencia para obtener color de categoría."""
    return _calculator.get_category_color(category)
