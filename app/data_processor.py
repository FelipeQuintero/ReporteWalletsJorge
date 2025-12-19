import pandas as pd
import unidecode
import logging
import re

logger = logging.getLogger(__name__)

# ======================================================
# === FUNCIÓN PARA NORMALIZAR NOMBRES DE COLUMNAS ======
# ======================================================
def normalize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """
    Normaliza los nombres de las columnas de un DataFrame para que sean
    identificadores válidos de Python.

    - Convierte a minúsculas.
    - Elimina acentos.
    - Reemplaza espacios y caracteres no alfanuméricos por guiones bajos.
    - Asegura que no haya guiones bajos duplicados.
    """
    if not isinstance(df, pd.DataFrame):
        logger.error("La entrada para normalize_dataframe no es un DataFrame.")
        return pd.DataFrame()

    df_copy = df.copy()
    new_columns = {}

    for col in df_copy.columns:
        clean_col = unidecode.unidecode(str(col))  # elimina tildes
        normalized_col = re.sub(r"[^a-zA-Z0-9]+", "_", clean_col)  # solo letras y números
        normalized_col = normalized_col.lower().strip("_")  # minúsculas + sin bordes
        new_columns[col] = normalized_col

    df_copy = df_copy.rename(columns=new_columns)
    return df_copy


# ======================================================
# === FUNCIÓN PRINCIPAL DE PROCESAMIENTO ===============
# ======================================================
def procesar_datos(excel_path: str, sheet_name: str = "Wallets Monitoring Clients") -> pd.DataFrame:
    """
    Carga y procesa la hoja principal del archivo Excel.
    - Lee la hoja especificada (por defecto: 'Wallets Monitoring Clients')
    - Normaliza encabezados.
    - Verifica que existan columnas clave ('client' y 'wallet').
    """
    print("📂 Cargando datos desde:", excel_path)

    try:
        # Leer hoja específica
        df = pd.read_excel(excel_path, sheet_name=sheet_name)
        logger.info(f"Archivo cargado correctamente con {len(df)} filas.")
    except Exception as e:
        logger.error(f"Error al cargar el archivo Excel: {e}")
        raise

    # Normalizar encabezados
    df = normalize_dataframe(df)

    # Verificar columnas esenciales
    required_cols = ["client", "wallet"]
    for col in required_cols:
        if col not in df.columns:
            print(f"⚠️ Advertencia: la columna '{col}' no se encontró en el DataFrame.")
            logger.warning(f"Columna faltante: {col}")

    # Mostrar resumen rápido
    print(f"✅ Datos cargados y normalizados ({len(df)} filas, {len(df.columns)} columnas).")
    print(f"🔠 Encabezados: {list(df.columns[:10])} ...")

    return df


# ======================================================
# === CLASE OPCIONAL PARA FUTURA EXPANSIÓN =============
# ======================================================
class DataProcessor:
    """
    Clase placeholder para futuras versiones más complejas (procesamiento avanzado).
    """
    def __init__(self, excel_path: str):
        self.excel_path = excel_path

    def run(self):
        df = procesar_datos(self.excel_path)
        return df
