"""
Utilidades para manejo de archivos y datos.
"""
import base64
import io
import pandas as pd
import logging
from app.data_processor import normalize_dataframe

logger = logging.getLogger(__name__)


def read_uploaded(contents: str, filename: str) -> pd.DataFrame:
    """
    Lee un archivo cargado a través del componente dcc.Upload de Dash.
    
    Args:
        contents: String en formato base64 con el contenido del archivo
        filename: Nombre del archivo cargado
        
    Returns:
        DataFrame con los datos del archivo y columnas normalizadas
        
    Raises:
        ValueError: Si el formato del archivo no es soportado o hay error en la lectura
    """
    try:
        # El contenido viene en formato "data:tipo;base64,contenido_codificado"
        content_type, content_string = contents.split(',')
        decoded = base64.b64decode(content_string)
        
        # Determinar el tipo de archivo por la extensión
        if filename.endswith('.csv'):
            df = pd.read_csv(io.BytesIO(decoded))
            logger.info(f"✅ Archivo CSV '{filename}' leído exitosamente")
            logger.info(f"📊 DataFrame: {len(df)} filas, {len(df.columns)} columnas")
            
        elif filename.endswith('.xlsx') or filename.endswith('.xls'):
            logger.info(f"📊 Leyendo archivo Excel con múltiples hojas...")
            
            # Leer la hoja principal de monitoreo
            try:
                df_monitoring = pd.read_excel(io.BytesIO(decoded), sheet_name='Wallets Monitoring Clients')
                logger.info(f"✅ Hoja 'Wallets Monitoring Clients': {len(df_monitoring)} filas, {len(df_monitoring.columns)} columnas")
            except ValueError:
                # Si no existe, leer la primera hoja
                df_monitoring = pd.read_excel(io.BytesIO(decoded), sheet_name=0)
                logger.info(f"✅ Primera hoja leída: {len(df_monitoring)} filas")
            
            # Normalizar la hoja de monitoreo
            df_monitoring = normalize_dataframe(df_monitoring)
            
            # Convertir la columna de fecha con dayfirst=True para formato DD/MM/YYYY
            if 'monitoring_date' in df_monitoring.columns:
                df_monitoring['monitoring_date'] = pd.to_datetime(
                    df_monitoring['monitoring_date'], 
                    dayfirst=True,
                    errors='coerce'
                )
            
            # Intentar leer la hoja de información de compañías
            df = df_monitoring  # Por defecto, usar solo monitoring
            try:
                df_companies = pd.read_excel(io.BytesIO(decoded), sheet_name='Companies Information')
                df_companies = normalize_dataframe(df_companies)
                logger.info(f"✅ Hoja 'Companies Information': {len(df_companies)} filas, {len(df_companies.columns)} columnas")
                
                # Buscar columna de cliente en ambos DataFrames
                client_col_monitoring = find_client_column(df_monitoring)
                client_col_companies = find_client_column(df_companies)
                
                if client_col_monitoring and client_col_companies:
                    # Renombrar columnas de companies con prefijo para evitar conflictos
                    cols_to_rename = {col: f"company_{col}" for col in df_companies.columns if col != client_col_companies}
                    df_companies_renamed = df_companies.rename(columns=cols_to_rename)
                    
                    # Hacer merge
                    df = df_monitoring.merge(
                        df_companies_renamed,
                        left_on=client_col_monitoring,
                        right_on=client_col_companies,
                        how='left'
                    )
                    logger.info(f"✅ Merge realizado: {len(df)} filas, {len(df.columns)} columnas")
                else:
                    logger.warning(f"⚠️ No se pudo hacer merge - Columnas de cliente: monitoring={client_col_monitoring}, companies={client_col_companies}")
                    
            except Exception as e:
                logger.warning(f"⚠️ No se pudo leer/procesar 'Companies Information': {e}")
            
            # Intentar leer la hoja de resumen de clientes
            try:
                df_resumen = pd.read_excel(io.BytesIO(decoded), sheet_name='Resumen_Clientes')
                df_resumen = normalize_dataframe(df_resumen)
                logger.info(f"✅ Hoja 'Resumen_Clientes': {len(df_resumen)} filas")
                
                # Buscar columna de cliente
                client_col_resumen = find_client_column(df_resumen)
                client_col_df = find_client_column(df)
                
                if client_col_resumen and client_col_df:
                    # Renombrar columnas de resumen con prefijo para evitar conflictos
                    cols_to_rename = {col: f"resumen_{col}" for col in df_resumen.columns if col != client_col_resumen}
                    df_resumen_renamed = df_resumen.rename(columns=cols_to_rename)
                    
                    # Hacer merge con el DataFrame actual
                    df = df.merge(
                        df_resumen_renamed,
                        left_on=client_col_df,
                        right_on=client_col_resumen,
                        how='left'
                    )
                    logger.info(f"✅ Merge con Resumen_Clientes: {len(df)} filas")
                else:
                    logger.warning(f"⚠️ No se pudo hacer merge con Resumen Clientes - Columnas de cliente: df={client_col_df}, resumen={client_col_resumen}")
                    
            except Exception as e:
                logger.warning(f"⚠️ No se pudo leer/procesar 'Resumen Clientes': {e}")
            
            # ==================== DICCIONARIO DE RISK INDICATORS (HARDCODED) ====================
            # Diccionario creado directamente desde la tabla Risk Indicators GL
            risk_indicators_dict = {
                # ALTO (100)
                'SANCTIONS EVASION': {'score': 100, 'risk_type': 'ALTO', 'original_name': 'Sanctions evasion'},
                
                # ALTO (80)
                'REPORTED HACK': {'score': 80, 'risk_type': 'ALTO', 'original_name': 'Reported Hack'},
                'FINANCIAL CRIME': {'score': 80, 'risk_type': 'ALTO', 'original_name': 'Financial crime'},
                'RANSOMWARE': {'score': 80, 'risk_type': 'ALTO', 'original_name': 'Ransomware'},
                'STEALING': {'score': 80, 'risk_type': 'ALTO', 'original_name': 'Stealing'},
                'SCAM': {'score': 80, 'risk_type': 'ALTO', 'original_name': 'Scam'},
                'CHILD ABUSE': {'score': 80, 'risk_type': 'ALTO', 'original_name': 'Child Abuse'},
                
                # MEDIO (50)
                'DARKNET MARKET': {'score': 50, 'risk_type': 'MEDIO', 'original_name': 'Darknet market'},
                'DARKNET SERVICE': {'score': 50, 'risk_type': 'MEDIO', 'original_name': 'Darknet service'},
                'MIXING': {'score': 50, 'risk_type': 'MEDIO', 'original_name': 'Mixing'},
                'ILLEGAL SERVICE': {'score': 50, 'risk_type': 'MEDIO', 'original_name': 'Illegal service'},
                'GAMBLING': {'score': 50, 'risk_type': 'MEDIO', 'original_name': 'Gambling'},
                'EXCHANGE FRAUDULENT': {'score': 50, 'risk_type': 'MEDIO', 'original_name': 'Exchange fraudulent'},
                'TERRORIST FINANCING': {'score': 50, 'risk_type': 'MEDIO', 'original_name': 'Terrorist financing'},
                'EXCHANGE MLRISK HIGH': {'score': 50, 'risk_type': 'MEDIO', 'original_name': 'Exchange mlrisk high'},
                
                # BAJO (30)
                'ATMMIXER': {'score': 30, 'risk_type': 'BAJO', 'original_name': 'ATMMixer'},
                'EXCHANGE MLRISK MODERATE': {'score': 30, 'risk_type': 'BAJO', 'original_name': 'Exchange mlrisk moderate'},
                'EXCHANGE MLRISK UNKNOWN': {'score': 30, 'risk_type': 'BAJO', 'original_name': 'Exchange mlrisk unknown'},
                'MINER': {'score': 30, 'risk_type': 'BAJO', 'original_name': 'Miner'},
                'PAYMENT': {'score': 30, 'risk_type': 'BAJO', 'original_name': 'Payment'},
                'EXCHANGE MLRISK LOWMODERATE': {'score': 30, 'risk_type': 'BAJO', 'original_name': 'Exchange mlrisk lowmoderate'},
                'WALLET': {'score': 30, 'risk_type': 'BAJO', 'original_name': 'Wallet'},
                'MERCHANT SERVICES': {'score': 30, 'risk_type': 'BAJO', 'original_name': 'Merchant services'},
                'ONLINE GAMBLING LOWRISK': {'score': 30, 'risk_type': 'BAJO', 'original_name': 'Online gambling lowrisk'},
                
                # BAJO (20)
                'EXCHANGE': {'score': 20, 'risk_type': 'BAJO', 'original_name': 'Exchange'},
                'EXCHANGE MLRISK LOW': {'score': 20, 'risk_type': 'BAJO', 'original_name': 'Exchange mlrisk low'},
                'DEFI': {'score': 20, 'risk_type': 'BAJO', 'original_name': 'DeFi'},
                'P2P EXCHANGE MLRISK UNKNOWN': {'score': 20, 'risk_type': 'BAJO', 'original_name': 'P2P exchange mlrisk unknown'},
                'P2P EXCHANGE MLRISK MODERATE': {'score': 20, 'risk_type': 'BAJO', 'original_name': 'P2P exchange mlrisk moderate'},
                'P2P EXCHANGE MLRISK LOW': {'score': 20, 'risk_type': 'BAJO', 'original_name': 'P2P exchange mlrisk low'},
                'P2P EXCHANGE MLRISK LOWMODERATE': {'score': 20, 'risk_type': 'BAJO', 'original_name': 'P2P exchange mlrisk lowmoderate'},
                'ONLINE GAMBLING': {'score': 20, 'risk_type': 'BAJO', 'original_name': 'Online gambling'},
                
                # BAJO (10)
                'OTHER': {'score': 10, 'risk_type': 'BAJO', 'original_name': 'Other'},
                'UNKNOWN': {'score': 10, 'risk_type': 'BAJO', 'original_name': 'Unknown'},
            }
            
            logger.info(f"✅ {len(risk_indicators_dict)} Risk Indicators cargados (diccionario hardcoded)")
            
            # Guardar en DataFrame attrs
            df.attrs['risk_indicators'] = risk_indicators_dict
                
        else:
            raise ValueError(f"Formato de archivo no soportado: {filename}")
        
        # Buscar y renombrar la columna de cliente si es necesario
        if 'cliente' not in df.columns:
            client_col = find_client_column(df)
            if client_col:
                df = df.rename(columns={client_col: 'cliente'})
            else:
                logger.warning(f"⚠️ No se encontró columna de cliente")
        
        return df
        
    except Exception as e:
        logger.error(f"Error al leer archivo '{filename}': {str(e)}")
        raise ValueError(f"No se pudo leer el archivo: {str(e)}")


def find_client_column(df: pd.DataFrame) -> str:
    """
    Busca automáticamente la columna que contiene identificadores de clientes.
    
    Args:
        df: DataFrame donde buscar la columna
        
    Returns:
        Nombre de la columna de clientes, o None si no se encuentra
    """
    
    # Buscar variaciones comunes (después de normalización las columnas están en minúsculas y con underscores)
    possible_names = [
        'cliente', 'client', 'customer', 'nombre_cliente', 'name_client',
        'id_cliente', 'client_id', 'customer_id', 'clientid', 'customerid',
        'nombre', 'name', 'razon_social', 'company_name'
    ]
    
    # Buscar coincidencia exacta
    for col in df.columns:
        col_lower = col.lower()
        if col_lower in possible_names:
            return col
    
    # Buscar columnas que contengan palabras clave
    keywords = ['client', 'customer', 'nombre', 'name', 'empresa', 'company']
    for col in df.columns:
        col_lower = col.lower()
        for keyword in keywords:
            if keyword in col_lower:
                return col
            
    logger.warning(f"⚠️ No se encontró columna de cliente. Columnas disponibles: {df.columns.tolist()}")
    return None
