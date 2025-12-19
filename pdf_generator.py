#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generador de Reportes PDF - Versión Simplificada y Standalone
"""
import io
import os
import logging
from datetime import datetime
from typing import Optional

import pandas as pd
import numpy as np

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, PageBreak
)

logger = logging.getLogger(__name__)

DEFAULT_LOGO_PATH = "assets/LogoAdamoServices.png"  # Coloca tu logo aquí si quieres
LOGO_WIDTH = 1
LOGO_HEIGHT = 1

RISK_COLORS = {
    "BAJO": colors.HexColor("#27AE60"),
    "MEDIO": colors.HexColor("#F39C12"),
    "ALTO": colors.HexColor("#E74C3C"),
    "SIN DATOS": colors.HexColor("#95A5A6"),
}

RISK_THRESHOLDS = {"low": 33, "medium": 66}

def generate_pdf_report(cliente: str, df_cliente: pd.DataFrame, logo_path: Optional[str] = None) -> bytes:
    gen = PDFReportGenerator(logo_path=logo_path)
    return gen.generate_client_report(cliente, df_cliente)

def risk_category(score: float) -> str:
    if pd.isna(score):
        return "SIN DATOS"
    if score <= RISK_THRESHOLDS["low"]:
        return "BAJO"
    if score <= RISK_THRESHOLDS["medium"]:
        return "MEDIO"
    return "ALTO"

class PDFReportGenerator:
    def __init__(self, pagesize=letter, logo_path: Optional[str] = None):
        self.pagesize = pagesize
        self.width, self.height = pagesize
        self.logo_path = logo_path or DEFAULT_LOGO_PATH
        self.styles = getSampleStyleSheet()
        self._setup_styles()

    def _setup_styles(self):
        self.styles.add(ParagraphStyle(
            name="CustomTitle",
            parent=self.styles["Heading1"],
            fontSize=20,
            textColor=colors.HexColor("#2C3E50"),
            spaceAfter=20,
            alignment=TA_CENTER,
            fontName="helvetica-Bold",
        ))
        self.styles.add(ParagraphStyle(
            name="SectionHeader",
            parent=self.styles["Heading3"],
            fontSize=12,
            textColor=colors.white,
            spaceAfter=8,
            spaceBefore=16,
            fontName="Helvetica-Bold",
            backColor=colors.HexColor("#2C3E50"),
            borderPadding=8,
        ))
        self.styles.add(ParagraphStyle(
            name="Justified",
            parent=self.styles["BodyText"],
            alignment=TA_JUSTIFY,
            fontSize=9,
            spaceAfter=6,
        ))
        self.styles.add(ParagraphStyle(
            name="ClientInfoSubHeader",
            parent=self.styles["Heading2"],
            fontSize=12,
            textColor=colors.HexColor("#34495E"),
            spaceAfter=12,
            fontName="Helvetica-Bold",
        ))

    def _add_header_footer(self, canvas_obj, doc):
        canvas_obj.saveState()
        # footer
        footer_text = f"Generado el {datetime.now().strftime('%d/%m/%Y %H:%M')} | Holdings BPO: Compliance Report"
        canvas_obj.setFont("Helvetica", 7)
        canvas_obj.setFillColor(colors.grey)
        canvas_obj.drawCentredString(self.width / 2.0, 0.4 * inch, footer_text)
        # page number
        page_num = canvas_obj.getPageNumber()
        canvas_obj.drawRightString(self.width - 0.75 * inch, 0.4 * inch, f"Página {page_num}")
        canvas_obj.restoreState()

    def _create_logo_header(self):
        elements = []
        if self.logo_path and os.path.exists(self.logo_path):
            try:
                img = Image(self.logo_path, width=LOGO_WIDTH * inch, height=LOGO_HEIGHT * inch)
                img.hAlign = 'LEFT'  # Alinear a la izquierda
                elements.append(img)
                elements.append(Spacer(1, 0.2 * inch))
            except Exception as e:
                logger.warning(f"No se pudo cargar el logo: {e}")
        return elements

    def _find_score_column(self, df: pd.DataFrame) -> str | None:
        for col in df.columns:
            if "score" in str(col).lower():
                return col
        return None

    def _create_report_title(self):
        """Crea el título principal del reporte."""
        elements = []
        elements.append(Paragraph("REPORTE DE ANÁLISIS DE COMPLIANCE", self.styles["CustomTitle"]))
        elements.append(Spacer(1, 0.2 * inch))
        return elements
    
    def _create_client_info(self, cliente: str, df_cliente: pd.DataFrame):
        """Crea la tabla de información estática del cliente."""
        elements = []
        elements.append(Paragraph("Información del Cliente", self.styles["ClientInfoSubHeader"]))
        
        # Estilo para celdas
        cell_style = ParagraphStyle(
            name='CellTextInfo',
            parent=self.styles['Normal'],
            fontSize=9,
            leading=11,
            alignment=0
        )
        
        # Datos estáticos del cliente
        info_data = [
            ["Cliente:", Paragraph("Integral Arquitectura y Desarrollo SAS.", cell_style)],
            ["NIT:", Paragraph("901608899", cell_style)],
            ["Dirección:", Paragraph("CARRERA 43 A 1 SUR 100 OFICINA 1605", cell_style)],
            ["Departamento:", Paragraph("Antioquia", cell_style)],
            ["Ciudad:", Paragraph("Medellín", cell_style)],
            ["Representante Legal:", Paragraph("Jhon Mario Restrepo", cell_style)],
            ["Documento Rep. Legal:", Paragraph("71.749.261", cell_style)],
        ]
        
        table = Table(info_data, colWidths=[2.5 * inch, 4 * inch])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#ECF0F1")),
            ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#2C3E50")),
            ("ALIGN", (1, 0), (0, -1), "RIGHT"),
            ("ALIGN", (1, 0), (1, -1), "LEFT"),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("PADDING", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(table)
        elements.append(Spacer(1, 0.3 * inch))
        return elements
    
    def _create_client_summary(self, cliente: str, df_cliente: pd.DataFrame):
        elements = []
        elements.append(Paragraph("Información del Tercero Evaluado", self.styles["ClientInfoSubHeader"]))

        df_sorted = df_cliente.sort_values("monitoring_date") if "monitoring_date" in df_cliente.columns else df_cliente
        
        # Obtener Score Actual - buscar columna "Risk Score" de Companies Information
        score_actual = np.nan
        score_cols = ['company_client_risk_score', 'client_risk_score', 'global_risk_score__monitoring_', 'final_risk_score__monitoring_']
        for col in score_cols:
            if col in df_cliente.columns:
                score_val = df_sorted.iloc[-1].get(col, np.nan)
                try:
                    score_actual = float(score_val) if not pd.isna(score_val) else np.nan
                    if not pd.isna(score_actual):
                        break
                except:
                    continue
        
        # Obtener nivel de riesgo desde "Risk Level" de Companies Information
        risk_level_col = None
        risk_cols = ['company_client_risk_level', 'client_risk_level', 'final_risk_level__monitoring_']
        for col in risk_cols:
            if col in df_cliente.columns:
                risk_level_col = col
                break
        
        # Obtener el nivel de riesgo desde la columna Risk Level
        if risk_level_col:
            risk_level_value = str(df_sorted.iloc[-1].get(risk_level_col, 'N/A')).strip().upper()
            # Mapear valores de Risk Level a categorías
            risk_level_map = {
                'LOW': 'BAJO',
                'MEDIUM': 'MEDIO',
                'HIGH': 'ALTO',
                'BAJO': 'BAJO',
                'MEDIO': 'MEDIO',
                'ALTO': 'ALTO'
            }
            cat = risk_level_map.get(risk_level_value, 'SIN DATOS')
        else:
            # Si no existe Risk Level, calcular basado en score
            cat = risk_category(score_actual)
        
        # Calcular montos totales
        monto_fuente = df_cliente['monto_fuente_fondos'].sum() if 'monto_fuente_fondos' in df_cliente.columns else 0
        monto_uso = df_cliente['monto_uso_fondos'].sum() if 'monto_uso_fondos' in df_cliente.columns else 0
        monto_total = monto_fuente + monto_uso
        
        # Calcular contaminación promedio
        contaminacion_fuente = df_cliente['pct_contaminacion_total_fuente'].mean() if 'pct_contaminacion_total_fuente' in df_cliente.columns else 0
        contaminacion_uso = df_cliente['pct_contaminacion_total_uso'].mean() if 'pct_contaminacion_total_uso' in df_cliente.columns else 0

        # Obtener información adicional de la tabla Companies Information
        # Usar la última fila (registro más reciente) ya que son datos del cliente
        first_row = df_sorted.iloc[-1] if not df_sorted.empty else pd.Series()
        
        # Función auxiliar para obtener valor limpio
        def get_clean_value(row, *keys, is_numeric=False):
            for key in keys:
                val = row.get(key, None)
                if val is not None and not pd.isna(val):
                    val_str = str(val).strip()
                    if val_str not in ('', 'nan', 'None', 'NaT', 'N/A'):
                        # Si es numérico, eliminar el .0 final si existe
                        if is_numeric and val_str.endswith('.0'):
                            val_str = val_str[:-2]
                        return val_str
            return 'N/A'
        
        # NIT / Número de Registro viene de "Company Identification Number" de Companies Information
        company_id = get_clean_value(first_row, 
                                     'company_company_identification_number',  # Del merge (prioridad)
                                     'company_identification_number',
                                     is_numeric=True)
        
        onboarding_date = get_clean_value(first_row, 
                                         'company_client_onboarding_date',  # Del merge
                                         'client_onboarding_date')
        if onboarding_date != 'N/A':
            try:
                # Intentar formato dd.mm.yyyy primero
                onboarding_date_parsed = pd.to_datetime(onboarding_date, format='%d.%m.%Y', errors='coerce')
                if pd.isna(onboarding_date_parsed):
                    # Si falla, intentar parseo automático
                    onboarding_date_parsed = pd.to_datetime(onboarding_date, errors='coerce')
                
                if not pd.isna(onboarding_date_parsed):
                    onboarding_date = onboarding_date_parsed.strftime('%d/%m/%Y')
            except:
                pass
        
        incorporation_date = get_clean_value(first_row,
                                            'company_company_incorporation_date',  # Del merge
                                            'company_incorporation_date')
        if incorporation_date != 'N/A':
            try:
                incorporation_date_parsed = pd.to_datetime(incorporation_date, format='%d.%m.%Y', errors='coerce')
                if pd.isna(incorporation_date_parsed):
                    incorporation_date_parsed = pd.to_datetime(incorporation_date, errors='coerce')
                if not pd.isna(incorporation_date_parsed):
                    incorporation_date = incorporation_date_parsed.strftime('%d/%m/%Y')
            except:
                pass
        
        director = get_clean_value(first_row, 
                                   'company_legal_representative_name',  # Del merge
                                   'legal_representative_name')
        
        legal_rep_id = get_clean_value(first_row,
                                       'company_legal_representative_id_number',  # Del merge
                                       'legal_representative_id_number',
                                       is_numeric=True)
        
        line_of_business = get_clean_value(first_row,
                                          'company_business_activity_line_of_business',  # Del merge
                                          'business_activity_line_of_business')
        
        city = get_clean_value(first_row, 
                              'company_registered_city',  # Del merge
                              'registered_city')
        
        address = get_clean_value(first_row, 
                                 'company_registered_address',  # Del merge
                                 'registered_address')

        # Estilo para celdas con texto que puede ser largo
        cell_style = ParagraphStyle(
            name='CellText',
            parent=self.styles['Normal'],
            fontSize=9,
            leading=11,
            alignment=0  # Left align
        )

        # Estilo para la celda de categoría de riesgo (centrada y en negrita)
        risk_category_style = ParagraphStyle(
            name='RiskCategoryCell',
            parent=cell_style,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )

        info_data = [
            ["Cliente:", Paragraph(cliente, cell_style)],
            ["Nit / Número de Registro:", Paragraph(company_id, cell_style)],
            ["Fecha de vinculación:", Paragraph(onboarding_date, cell_style)],
            ["Fecha de Incorporación:", Paragraph(incorporation_date, cell_style)],
            ["Representante Legal:", Paragraph(director, cell_style)],
            ["ID del Representante Legal:", Paragraph(legal_rep_id, cell_style)],
            ["Línea de Negocio:", Paragraph(line_of_business, cell_style)],
            ["Ciudad:", Paragraph(city, cell_style)],
            ["Dirección:", Paragraph(address, cell_style)],
            ["Score Actual:", Paragraph(f"{score_actual:.2f}" if not pd.isna(score_actual) else "N/A", cell_style)],
            ["Categoría de Riesgo:", Paragraph(cat, risk_category_style)],
        ]

        risk_color = RISK_COLORS.get(cat, RISK_COLORS["SIN DATOS"])
        table = Table(info_data, colWidths=[2.5 * inch, 4 * inch])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#ECF0F1")),
            ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#2C3E50")),
            ("ALIGN", (1, 0), (0, -1), "RIGHT"),
            ("ALIGN", (1, 0), (1, -1), "LEFT"),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),  # Alineación vertical superior
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("PADDING", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("BACKGROUND", (1, 10), (1, 10), risk_color),
            ("TEXTCOLOR", (1, 10), (1, 10), colors.white),
        ]))
        elements.append(table)
        elements.append(Spacer(1, 0.2 * inch))
        return elements

    def _create_transactions_table(self, df_cliente: pd.DataFrame, limit: int = None):
        """
        Crea tablas de transacciones agrupadas por wallet.
        Muestra TODO el historial de transacciones para cada wallet.
        """
        elements = []
        elements.append(PageBreak())  # Iniciar en nueva página
        elements.append(Paragraph("Consolidado De Transacciones", self.styles["SectionHeader"]))
        elements.append(Spacer(1, 0.1*inch))

        # Obtener diccionario de risk indicators si está disponible
        risk_indicators_dict = df_cliente.attrs.get('risk_indicators', {})
        if risk_indicators_dict:
            logger.info(f"✅ {len(risk_indicators_dict)} Risk Indicators disponibles")
        else:
            logger.warning("⚠️ No se encontró diccionario de Risk Indicators")

        # Verificar que existan las columnas necesarias
        if 'wallet_address' not in df_cliente.columns:
            logger.error("❌ La columna 'wallet_address' no existe en el DataFrame.")
            elements.append(Paragraph(
                "⚠️ No se pudo generar el historial de transacciones. Columna 'wallet_address' no encontrada.",
                self.styles['Normal']
            ))
            return elements

        score_col = self._find_score_column(df_cliente)
        
        # Estilo para celdas más legibles
        small_cell_style = ParagraphStyle(
            name='SmallCell',
            parent=self.styles['Normal'],
            fontSize=7,
            leading=9,
            alignment=1  # Center align
        )
        
        # Estilo para encabezados de tabla con texto blanco
        header_cell_style = ParagraphStyle(
            name='HeaderCell',
            parent=self.styles['Normal'],
            fontSize=7,
            leading=9,
            alignment=1,
            textColor=colors.white
        )
        
        # Limpiar datos y agrupar por wallet
        df_copy = df_cliente.copy()
        df_copy['wallet_address'] = df_copy['wallet_address'].astype(str).fillna('SIN_WALLET_ID')
        
        # Intentar ordenar por fecha si existe
        if 'monitoring_date' in df_copy.columns:
            df_copy['monitoring_date'] = pd.to_datetime(df_copy['monitoring_date'], errors='coerce')
            # Filtrar registros sin fecha válida
            df_copy = df_copy[df_copy['monitoring_date'].notna()]
            if df_copy.empty:
                logger.warning("⚠️ No hay registros con fechas válidas después de filtrar.")
                elements.append(Paragraph(
                    "⚠️ No hay transacciones con fechas válidas para mostrar.",
                    self.styles['Normal']
                ))
                return elements
            
            # Eliminar duplicados basándose en las columnas clave
            cols_para_duplicados = ['monitoring_date', 'wallet_address', 'blockchain_protocol', 
                                   'final_risk_score_monitoring', 'final_risk_level_monitoring']
            # Usar solo las columnas que existen
            cols_existentes = [col for col in cols_para_duplicados if col in df_copy.columns]
            if cols_existentes:
                filas_antes = len(df_copy)
                df_copy = df_copy.drop_duplicates(subset=cols_existentes, keep='first')
                filas_despues = len(df_copy)
                if filas_antes != filas_despues:
                    logger.info(f"✅ Eliminados {filas_antes - filas_despues} registros duplicados en transacciones")
            
            df_copy = df_copy.sort_values('monitoring_date', ascending=False)
        elif 'fecha' in df_copy.columns:
            try:
                df_copy = df_copy.sort_values('fecha', ascending=False)
            except:
                pass
        
        # Agrupar por wallet
        grouped_by_wallet = df_copy.groupby('wallet_address')
        total_wallets = grouped_by_wallet.ngroups
        
        logger.info(f"✅ Generando historial de transacciones para {total_wallets} wallets.")
        
        # Crear tabla para cada wallet
        for idx, (wallet_address, df_wallet) in enumerate(grouped_by_wallet, start=1):
            try:
                # Título de la wallet
                wallet_short = wallet_address[:30] + "..." if len(wallet_address) > 30 else wallet_address
                wallet_title = f"Wallet {idx}/{total_wallets}: {wallet_short}"
                elements.append(Paragraph(wallet_title, self.styles["ClientInfoSubHeader"]))
                elements.append(Paragraph(
                    f"<i>Resumen de Monitoreos de la Wallet Evaluada: {len(df_wallet)}</i>", 
                    self.styles["Normal"]
                ))
                elements.append(Spacer(1, 0.05*inch))
                
                # Encabezados de la tabla
                data = [[
                    Paragraph("<b>Fecha</b>", header_cell_style),
                    Paragraph("<b>Protocolo</b>", header_cell_style),
                    Paragraph("<b>Indicador<br/>SoF</b>", header_cell_style),
                    Paragraph("<b>SoF Total<br/>Cont. %</b>", header_cell_style),
                    Paragraph("<b>Indicador<br/>UoF</b>", header_cell_style),
                    Paragraph("<b>UoF Total<br/>Cont. %</b>", header_cell_style),
                    Paragraph("<b>Score<br/>Final</b>", header_cell_style),
                    Paragraph("<b>Riesgo<br/>Final</b>", header_cell_style),
                ]]
                
                # Agregar todas las transacciones de esta wallet
                for row_idx, row in df_wallet.iterrows():
                    # Fecha
                    fecha = "N/A"
                    if 'monitoring_date' in row.index:
                        fecha_val = row.get('monitoring_date')
                        if pd.notna(fecha_val):
                            try:
                                if isinstance(fecha_val, pd.Timestamp):
                                    # Formato: 12/12/20 (más compacto)
                                    fecha = fecha_val.strftime('%d/%m/%y')
                                else:
                                    fecha_dt = pd.to_datetime(fecha_val, dayfirst=True)
                                    fecha = fecha_dt.strftime('%d/%m/%y')
                            except:
                                fecha = str(fecha_val)[:10]
                    
                    # Protocolo
                    protocolo = str(row.get("blockchain___protocol", row.get("blockchain_protocol", "N/A")))[:10]
                    
                    # Indicador Source of Funds
                    sof_indicator = row.get("sof_risk_indicator", row.get("sof___risk_indicator", "N/A"))
                    if pd.notna(sof_indicator):
                        sof_indicator = str(sof_indicator).strip()
                    else:
                        sof_indicator = "N/A"
                    sof_indicator_short = sof_indicator[:15] + "..." if len(sof_indicator) > 15 else sof_indicator
                    
                    # SoF - Contaminación Total
                    sof_total = row.get("sof_total_contamination", row.get("sof___total_contamination", np.nan))
                    sof_total_str = f"{float(sof_total)*100:.2f}%" if pd.notna(sof_total) else "--"
                    
                    # Tipo SoF - DIRECTO DE EXCEL
                    sof_type_raw = str(row.get("sof_risk_level", row.get("sof___risk_level", "N/A"))).strip().upper()
                    type_map = {
                        'LOW': 'BAJO',
                        'MEDIUM': 'MEDIO',
                        'HIGH': 'ALTO',
                        'BAJO': 'BAJO',
                        'MEDIO': 'MEDIO',
                        'ALTO': 'ALTO'
                    }
                    sof_type_str = type_map.get(sof_type_raw, sof_type_raw if sof_type_raw not in ['N/A', 'NAN', ''] else "--")
                    
                    # Indicador Use of Funds
                    uof_indicator = row.get("uof_risk_indicator", row.get("uof___risk_indicator", "N/A"))
                    if pd.notna(uof_indicator):
                        uof_indicator = str(uof_indicator).strip()
                    else:
                        uof_indicator = "N/A"
                    uof_indicator_short = uof_indicator[:15] + "..." if len(uof_indicator) > 15 else uof_indicator
                    
                    # UoF - Contaminación Total
                    uof_total = row.get("uof_total_contamination", row.get("uof___total_contamination", np.nan))
                    uof_total_str = f"{float(uof_total)*100:.2f}%" if pd.notna(uof_total) else "--"
                    
                    # Tipo UoF - DIRECTO DE EXCEL
                    uof_type_raw = str(row.get("uof_risk_level", row.get("uof___risk_level", "N/A"))).strip().upper()
                    uof_type_str = type_map.get(uof_type_raw, uof_type_raw if uof_type_raw not in ['N/A', 'NAN', ''] else "--")
                    
                    # Score Final
                    score_val = row.get("final_risk_score__monitoring_", row.get("final_risk_score_monitoring", np.nan))
                    score_final = f"{float(score_val):.0f}" if pd.notna(score_val) else "N/A"
                    
                    # Riesgo Final
                    risk_level = str(row.get("final_risk_level__monitoring_", row.get("final_risk_level_monitoring", "N/A"))).strip().upper()
                    risk_level_map = {
                        'LOW': 'BAJO',
                        'MEDIUM': 'MEDIO',
                        'HIGH': 'ALTO',
                        'BAJO': 'BAJO',
                        'MEDIO': 'MEDIO',
                        'ALTO': 'ALTO'
                    }
                    riesgo_final = risk_level_map.get(risk_level, risk_level if risk_level != 'N/A' else 'N/A')
                    
                    data.append([
                        Paragraph(fecha, small_cell_style),
                        Paragraph(protocolo, small_cell_style),
                        Paragraph(sof_indicator_short, small_cell_style),
                        Paragraph(sof_total_str, small_cell_style),
                        Paragraph(uof_indicator_short, small_cell_style),
                        Paragraph(uof_total_str, small_cell_style),
                        Paragraph(score_final, small_cell_style),
                        Paragraph(riesgo_final, small_cell_style),
                    ])
                
                # Crear tabla con anchos ajustados para 8 columnas
                table = Table(data, colWidths=[
                    0.55*inch,  # Fecha
                    0.65*inch,  # Protocolo
                    1.2*inch,   # Indicador SoF
                    0.7*inch,   # SoF Total Cont.
                    1.2*inch,   # Indicador UoF
                    0.7*inch,   # UoF Total Cont.
                    0.6*inch,   # Score Final
                    0.9*inch,   # Riesgo Final
                ])
                
                # Estilo base con más padding para mejor legibilidad
                style_commands = [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2C3E50")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 7),
                    ("PADDING", (0, 0), (-1, -1), 4),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8F9FA")]),
                ]
                
                # Colorear Riesgo Final
                for i in range(1, len(data)):
                    # Riesgo Final (columna 7)
                    riesgo_final_para = data[i][7]
                    if hasattr(riesgo_final_para, 'text'):
                        riesgo_text = riesgo_final_para.text
                        for risk_cat in RISK_COLORS.keys():
                            if risk_cat in riesgo_text:
                                style_commands.append(("BACKGROUND", (7, i), (7, i), RISK_COLORS[risk_cat]))
                                style_commands.append(("TEXTCOLOR", (7, i), (7, i), colors.white))
                                break
                
                table.setStyle(TableStyle(style_commands))
                elements.append(table)
                
                # Agregar observaciones si existen
                obs_data = df_wallet[df_wallet['analyst_observations'].notna() & (df_wallet['analyst_observations'] != '')]
                if not obs_data.empty:
                    # Obtener la observación más reciente (último registro con observación)
                    observacion = str(obs_data.iloc[-1]['analyst_observations'])
                    obs_style = ParagraphStyle(
                        name='ObservacionStyle',
                        parent=self.styles['Normal'],
                        fontSize=8,
                        leading=11,
                        textColor=colors.HexColor("#000000"),
                        leftIndent=10,
                        spaceAfter=4,
                        spaceBefore=4
                    )
                    elements.append(Spacer(1, 0.1*inch))
                    elements.append(Paragraph("<b>Observaciones:</b>", obs_style))
                    elements.append(Paragraph(observacion, obs_style))
                
                elements.append(Spacer(1, 0.3*inch))
                
            except Exception as e:
                logger.error(f"❌ Error al procesar transacciones de wallet {wallet_address}: {e}", exc_info=True)
                elements.append(Paragraph(
                    f"⚠️ Error al procesar transacciones de la wallet {wallet_address[:20]}...", 
                    self.styles['Normal']
                ))
                elements.append(Spacer(1, 0.1*inch))
        
        logger.info(f"✅ Historial de transacciones completado para {total_wallets} wallets.")
        return elements

    def _create_risk_analysis(self, df_cliente: pd.DataFrame):
        """Crea sección de análisis de riesgo detallado con estadísticas mejoradas."""
        elements = []
        elements.append(Paragraph("ANÁLISIS DE RIESGO", self.styles["ClientInfoSubHeader"]))
        
        # Estilo para celdas
        cell_style = ParagraphStyle(
            name='RiskCell',
            parent=self.styles['Normal'],
            fontSize=9,
            leading=11,
            alignment=1  # Center
        )
        
        left_cell_style = ParagraphStyle(
            name='LeftRiskCell',
            parent=cell_style,
            alignment=0  # Left
        )
        
        # Buscar columna de score
        score_col = self._find_score_column(df_cliente)
        
        if score_col:
            # ==================== TABLA 1: DISTRIBUCIÓN DE NIVELES ====================
            categorias = df_cliente[score_col].apply(risk_category).value_counts()
            data_dist = [[
                Paragraph("<b>Nivel de Riesgo</b>", cell_style),
                Paragraph("<b>Cantidad</b>", cell_style),
                Paragraph("<b>Porcentaje</b>", cell_style),
                Paragraph("<b>Representación</b>", cell_style)
            ]]
            total = len(df_cliente)
            
            for cat in ["BAJO", "MEDIO", "ALTO"]:
                count = categorias.get(cat, 0)
                pct = (count / total * 100) if total > 0 else 0
                # Crear barra visual
                bar_length = int(pct / 5)  # Cada 5% = 1 cuadrado
                bar = "■" * bar_length
                data_dist.append([
                    Paragraph(cat, cell_style),
                    Paragraph(str(count), cell_style),
                    Paragraph(f"{pct:.1f}%", cell_style),
                    Paragraph(bar, left_cell_style)
                ])
            
            table_dist = Table(data_dist, colWidths=[1.5*inch, 1.2*inch, 1.2*inch, 2.6*inch])
            style_commands_dist = [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2C3E50")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("ALIGN", (0, 0), (2, -1), "CENTER"),
                ("ALIGN", (3, 0), (3, -1), "LEFT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("PADDING", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8F9FA")]),
            ]
            
            # Colorear niveles de riesgo
            for i, cat in enumerate(["BAJO", "MEDIO", "ALTO"], start=1):
                if cat in RISK_COLORS:
                    style_commands_dist.append(("BACKGROUND", (0, i), (0, i), RISK_COLORS[cat]))
                    style_commands_dist.append(("TEXTCOLOR", (0, i), (0, i), colors.white))
            
            table_dist.setStyle(TableStyle(style_commands_dist))
            elements.append(table_dist)
            elements.append(Spacer(1, 0.3*inch))
            
            # ==================== TABLA 2: ESTADÍSTICAS DETALLADAS ====================
            # Calcular estadísticas
            scores = df_cliente[score_col].dropna()
            score_promedio = scores.mean() if len(scores) > 0 else 0
            score_min = scores.min() if len(scores) > 0 else 0
            score_max = scores.max() if len(scores) > 0 else 0
            score_mediana = scores.median() if len(scores) > 0 else 0
            score_std = scores.std() if len(scores) > 0 else 0
            
            # Calcular contaminación promedio si existe
            cont_fuente = 0
            cont_uso = 0
            if 'pct_contaminacion_total_fuente' in df_cliente.columns:
                cont_fuente = df_cliente['pct_contaminacion_total_fuente'].mean()
            if 'pct_contaminacion_total_uso' in df_cliente.columns:
                cont_uso = df_cliente['pct_contaminacion_total_uso'].mean()
            cont_promedio = (cont_fuente + cont_uso) / 2
            
            # Calcular tendencia (comparar primera mitad vs segunda mitad)
            mid_point = len(scores) // 2
            if mid_point > 0:
                primera_mitad = scores.iloc[:mid_point].mean()
                segunda_mitad = scores.iloc[mid_point:].mean()
                tendencia_valor = segunda_mitad - primera_mitad
                if tendencia_valor > 5:
                    tendencia = "▲ Aumentando"
                    tendencia_color = colors.HexColor("#E74C3C")
                elif tendencia_valor < -5:
                    tendencia = "▼ Disminuyendo"
                    tendencia_color = colors.HexColor("#27AE60")
                else:
                    tendencia = "► Estable"
                    tendencia_color = colors.HexColor("#95A5A6")
            else:
                tendencia = "N/A"
                tendencia_color = colors.white
            
            # Nivel de riesgo predominante
            nivel_predominante = categorias.idxmax() if len(categorias) > 0 else "SIN DATOS"
            color_predominante = RISK_COLORS.get(nivel_predominante, RISK_COLORS["SIN DATOS"])
            
            data_stats = [
                [Paragraph("<b>Métrica</b>", cell_style), Paragraph("<b>Valor</b>", cell_style)],
                ["Score Promedio", f"{score_promedio:.2f}"],
                ["Score Mínimo", f"{score_min:.2f}"],
                ["Score Máximo", f"{score_max:.2f}"],
                ["Score Mediana", f"{score_mediana:.2f}"],
                ["Desviación Estándar", f"{score_std:.2f}"],
                ["Contaminación Promedio", f"{cont_promedio:.2f}%"],
                ["Nivel Predominante", nivel_predominante],
                ["Tendencia", tendencia],
                ["Total Registros", str(len(df_cliente))],
            ]
            
            table_stats = Table(data_stats, colWidths=[3.0*inch, 3.5*inch])
            style_commands_stats = [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2C3E50")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("ALIGN", (0, 0), (0, -1), "LEFT"),
                ("ALIGN", (1, 0), (1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
                ("PADDING", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8F9FA")]),
                ("BACKGROUND", (1, 7), (1, 7), color_predominante),  # Nivel Predominante
                ("TEXTCOLOR", (1, 7), (1, 7), colors.white),
                ("BACKGROUND", (1, 8), (1, 8), tendencia_color),  # Tendencia
                ("TEXTCOLOR", (1, 8), (1, 8), colors.white),
            ]
            
            table_stats.setStyle(TableStyle(style_commands_stats))
            elements.append(table_stats)
            elements.append(Spacer(1, 0.2*inch))
        
        return elements
    
    def _create_table_for_wallet_group(self, wallet_address: str, df_wallet_group: pd.DataFrame, idx: int, riesgo_map: dict):
        """
        Crea una tabla para un grupo de datos de una única wallet.
        Muestra el estado más reciente de la wallet de "Wallets Monitoring Clients".
        """
        elements_wallet = []

        # Ordenar por fecha para obtener el registro más reciente
        if 'monitoring_date' in df_wallet_group.columns:
            df_sorted = df_wallet_group.sort_values(by='monitoring_date', ascending=False, ignore_index=True)
        else:
            logger.warning("⚠️ No se encontró columna 'monitoring_date' para ordenar wallets")
            df_sorted = df_wallet_group
        
        # Obtener el último registro (más reciente)
        last_record = df_sorted.iloc[0]
        
        # Función auxiliar para obtener valores con múltiples variantes
        def get_value(row, *keys):
            for key in keys:
                val = row.get(key, None)
                if val is not None and not pd.isna(val):
                    val_str = str(val).strip()
                    if val_str not in ('', 'nan', 'None', 'NaT', 'N/A'):
                        return val_str
            return 'N/A'

        # Extraer valores usando nombres normalizados de "Wallets Monitoring Clients"
        
        # Fecha Monitoreo: la fecha más reciente del registro (columna "Monitoring Date")
        fecha_val = get_value(last_record, 'monitoring_date')
        if fecha_val != 'N/A':
            try:
                fecha_dt = pd.to_datetime(fecha_val, errors='coerce')
                fecha_val = fecha_dt.strftime('%d/%m/%Y') if pd.notna(fecha_dt) else fecha_val
            except:
                pass

        # Protocolo (columna "Blockchain / Protocol")
        protocolo_val = get_value(last_record, 'blockchain___protocol', 'blockchain_protocol')
        
        # Estado Wallet (columna "Wallet Status")
        wallet_status_val = get_value(last_record, 'wallet_status_active_inactive', 'wallet_status')
        
        # Risk indicator (Source of Funds)
        risk_fuente_raw = get_value(last_record, 
                                     'sof___risk_indicator',
                                     'sof_risk_indicator').upper()
        risk_fuente_val = riesgo_map.get(risk_fuente_raw, risk_fuente_raw)
        
        # SoF - Transaction Nature
        sof_nature = get_value(last_record, 'sof_transaction_nature', 'sof___transaction_nature')
        
        # SoF - Direct Contamination %
        sof_direct = last_record.get('sof_direct_contamination', last_record.get('sof___direct_contamination', np.nan))
        sof_direct_str = f"{float(sof_direct)*100:.2f}%" if pd.notna(sof_direct) else "N/A"
        
        # SoF - Indirect Contamination %
        sof_indirect = last_record.get('sof_indirect_contamination', last_record.get('sof___indirect_contamination', np.nan))
        sof_indirect_str = f"{float(sof_indirect)*100:.2f}%" if pd.notna(sof_indirect) else "N/A"
        
        # Risk indicator (Use of Funds)
        risk_uso_raw = get_value(last_record,
                                 'uof___risk_indicator',
                                 'uof_risk_indicator').upper()
        risk_uso_val = riesgo_map.get(risk_uso_raw, risk_uso_raw)
        
        # UoF - Transaction Nature
        uof_nature = get_value(last_record, 'uof_transaction_nature', 'uof___transaction_nature')
        
        # UoF - Direct Contamination %
        uof_direct = last_record.get('uof_direct_contamination', last_record.get('uof___direct_contamination', np.nan))
        uof_direct_str = f"{float(uof_direct)*100:.2f}%" if pd.notna(uof_direct) else "N/A"
        
        # UoF - Indirect Contamination %
        uof_indirect = last_record.get('uof_indirect_contamination', last_record.get('uof___indirect_contamination', np.nan))
        uof_indirect_str = f"{float(uof_indirect)*100:.2f}%" if pd.notna(uof_indirect) else "N/A"
        
        # Puntaje Wallet: usa columna "Final Risk Score (Monitoring)"
        score_val = last_record.get('final_risk_score__monitoring_', last_record.get('final_risk_score_monitoring', np.nan))
        score_str = f"{float(score_val):.2f}" if pd.notna(score_val) else "N/A"
        
        # Nivel de Riesgo Wallet: usa columna "Final Risk Level (Monitoring)"
        risk_final_raw = get_value(last_record, 'final_risk_level__monitoring_', 'final_risk_level_monitoring').upper()
        risk_final_val = riesgo_map.get(risk_final_raw, risk_final_raw)
        
        # Cantidad de Monitoreo: cantidad de registros de la wallet en el archivo
        cantidad_val = str(len(df_wallet_group))
        
        # PASO 4: Crear la tabla con los datos correctos.
        wallet_title = f"Wallet {idx}: {wallet_address[:20]}{'...' if len(wallet_address) > 20 else ''}"
        elements_wallet.append(Paragraph(wallet_title, self.styles["ClientInfoSubHeader"]))
        
        table_data = [
            ["Wallet:", wallet_address],
            ["Fecha Monitoreo:", fecha_val],
            ["Protocolo:", protocolo_val],
            ["Estado Wallet:", wallet_status_val],
            ["Indicador (Fuente de Fondos):", risk_fuente_val],
            ["Tipo de Contaminación (SoF):", sof_nature],
            ["SoF - Contaminación Directa %:", sof_direct_str],
            ["SoF - Contaminacion Indirecta %:", sof_indirect_str],
            ["Indicador (Uso de Fondos):", risk_uso_val],
            ["Tipo de Contaminación (UoF):", uof_nature],
            ["UoF - Contaminación Directa %:", uof_direct_str],
            ["UoF - Contaminación Indirecta %:", uof_indirect_str],
            ["Puntaje Wallet:", score_str],
            ["Nivel de Riesgo Wallet:", risk_final_val],
        ]
        
        table = Table(table_data, colWidths=[2.2*inch, 4.3*inch])
        
        color_risk_final = RISK_COLORS.get(risk_final_val, RISK_COLORS["SIN DATOS"])
        color_fuente = RISK_COLORS.get(risk_fuente_val, colors.white)
        color_uso = RISK_COLORS.get(risk_uso_val, colors.white)
        
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#ECF0F1")),
            ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#2C3E50")),
            ("ALIGN", (1, 0), (0, -1), "RIGHT"),
            ("ALIGN", (1, 0), (1, -1), "LEFT"),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("PADDING", (0, 0), (-1, -1), 6),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            
            # Colorear indicadores de riesgo
            ("BACKGROUND", (1, 4), (1, 4), color_fuente),
            ("TEXTCOLOR", (1, 4), (1, 4), colors.white if risk_fuente_val in RISK_COLORS else colors.black),
            ("BACKGROUND", (1, 8), (1, 8), color_uso),
            ("TEXTCOLOR", (1, 8), (1, 8), colors.white if risk_uso_val in RISK_COLORS else colors.black),
            
            # Puntaje Wallet: centrado
            ("ALIGN", (1, 12), (1, 12), "CENTER"),
            ("FONTNAME", (1, 12), (1, 12), "Helvetica-Bold"),
            
            # Nivel de Riesgo Wallet: toda la fila coloreada (ambas columnas)
            ("ALIGN", (1, 13), (1, 13), "CENTER"),
            ("BACKGROUND", (0, 13), (1, 13), color_risk_final),
            ("TEXTCOLOR", (0, 13), (1, 13), colors.white),
            ("FONTNAME", (1, 13), (1, 13), "Helvetica-Bold"),
        ]))
        
        elements_wallet.append(table)
        elements_wallet.append(Spacer(1, 0.25*inch))
        
        return elements_wallet
    def _create_funds_analysis(self, df_cliente: pd.DataFrame):
        """
        Crea una tabla individual por cada wallet única mostrando su estado más reciente.
        Usa solo datos de "Wallets Monitoring Clients".
        """
        elements = []
        elements.append(PageBreak())  # Iniciar en nueva página
        elements.append(Paragraph("Análisis Detallado Por Wallet", self.styles["SectionHeader"]))
        elements.append(Spacer(1, 0.1*inch))
        
        # Verificar que exista la columna wallet
        if 'wallet_address' not in df_cliente.columns:
            logger.error("❌ La columna 'wallet_address' no existe en el DataFrame.")
            logger.error(f"📋 Columnas disponibles: {df_cliente.columns.tolist()}")
            elements.append(Paragraph(
                "⚠️ No se pudo generar el análisis por wallet. Columna 'wallet_address' no encontrada.",
                self.styles['Normal']
            ))
            return elements

        # Verificar que exista columna de fecha (monitoring_date es el nombre normalizado)
        if 'monitoring_date' not in df_cliente.columns:
            logger.error("❌ No se encontró columna 'monitoring_date'.")
            logger.error(f"📋 Columnas disponibles: {df_cliente.columns.tolist()}")
            elements.append(Paragraph(
                "⚠️ No se pudo generar el análisis por wallet. Columna 'monitoring_date' no encontrada.",
                self.styles['Normal']
            ))
            return elements

        # Limpiar datos antes de agrupar
        df_copy = df_cliente.copy()
        df_copy['wallet_address'] = df_copy['wallet_address'].astype(str).fillna('SIN_WALLET_ID')
        df_copy['monitoring_date'] = pd.to_datetime(df_copy['monitoring_date'], errors='coerce')
        df_copy = df_copy.dropna(subset=['monitoring_date'])  # Eliminar filas sin fecha válida

        if df_copy.empty:
            logger.warning("⚠️ No hay datos válidos después de limpiar fechas.")
            elements.append(Paragraph(
                "⚠️ No hay datos válidos para generar el análisis por wallet.",
                self.styles['Normal']
            ))
            return elements
        
        # Eliminar duplicados basándose en las columnas clave
        cols_para_duplicados = ['monitoring_date', 'wallet_address', 'blockchain_protocol', 
                               'final_risk_score_monitoring', 'final_risk_level_monitoring']
        # Usar solo las columnas que existen
        cols_existentes = [col for col in cols_para_duplicados if col in df_copy.columns]
        if cols_existentes:
            filas_antes = len(df_copy)
            df_copy = df_copy.drop_duplicates(subset=cols_existentes, keep='first')
            filas_despues = len(df_copy)
            if filas_antes != filas_despues:
                logger.info(f"✅ Eliminados {filas_antes - filas_despues} registros duplicados en análisis por wallet")

        # Agrupar por wallet
        grouped_by_wallet = df_copy.groupby('wallet_address')
        
        riesgo_map = {
            'LOW': 'BAJO', 
            'MEDIUM': 'MEDIO', 
            'HIGH': 'ALTO',
            'BAJO': 'BAJO',
            'MEDIO': 'MEDIO', 
            'ALTO': 'ALTO',
            'N/A': 'N/A'
        }
        
        logger.info(f"✅ Iniciando análisis para {grouped_by_wallet.ngroups} wallets únicas.")
        
        # Iterar sobre cada grupo
        for idx, (wallet_address, df_group) in enumerate(grouped_by_wallet, start=1):
            try:
                wallet_elements = self._create_table_for_wallet_group(
                    wallet_address, 
                    df_group, 
                    idx, 
                    riesgo_map
                )
                elements.extend(wallet_elements)
            except Exception as e:
                logger.error(f"❌ Error al procesar wallet {wallet_address}: {e}", exc_info=True)
                elements.append(Paragraph(
                    f"⚠️ Error al procesar la wallet {wallet_address[:20]}...", 
                    self.styles['Normal']
                ))
                elements.append(Spacer(1, 0.1*inch))

        logger.info(f"✅ Análisis completado para {grouped_by_wallet.ngroups} wallets.")
        
        return elements
    
    def _create_recommendations(self, df_cliente: pd.DataFrame):
        """Crea sección de recomendaciones basadas en el análisis."""
        elements = []
#        elements.append(PageBreak())  # Iniciar en nueva página
        elements.append(Paragraph("Resumen Ejecutivo y Recomendaciones", self.styles["SectionHeader"]))
        elements.append(Spacer(1, 0.1*inch))
        
        elements.append(Paragraph("Resumen Ejecutivo", self.styles["ClientInfoSubHeader"]))

        # Buscar en toda la columna resumen_average_client_risk_score
        promedio_score = np.nan
        if 'resumen_average_client_risk_score' in df_cliente.columns:
            promedio_vals = df_cliente['resumen_average_client_risk_score'].dropna()
            if not promedio_vals.empty:
                promedio_score = float(promedio_vals.iloc[0])
        
        # Si no hay datos de resumen, calcular desde las transacciones
        if pd.isna(promedio_score):
            score_col = self._find_score_column(df_cliente)
            if score_col:
                promedio_score = df_cliente[score_col].mean()
        
        # Obtener nivel de riesgo de Resumen Clientes
        nivel_riesgo = 'N/A'
        if 'resumen_consolidated_client_risk_level' in df_cliente.columns:
            nivel_vals = df_cliente['resumen_consolidated_client_risk_level'].dropna()
            if not nivel_vals.empty:
                nivel_riesgo = str(nivel_vals.iloc[0])
        
        # Obtener número de monitoreos de Resumen Clientes
        num_monitoreos = 0
        if 'resumen_total_wallet_monitoring_events' in df_cliente.columns:
            monitoreos_vals = df_cliente['resumen_total_wallet_monitoring_events'].dropna()
            if not monitoreos_vals.empty:
                num_monitoreos = int(monitoreos_vals.iloc[0])
        
        # Si no hay número de monitoreos, contar registros
        if not num_monitoreos or num_monitoreos == 0:
            num_monitoreos = len(df_cliente)
        
        # Normalizar nivel de riesgo
        nivel_riesgo_str = str(nivel_riesgo).strip().upper()
        risk_map = {'LOW': 'BAJO', 'MEDIUM': 'MEDIO', 'HIGH': 'ALTO', 'BAJO': 'BAJO', 'MEDIO': 'MEDIO', 'ALTO': 'ALTO'}
        cat = risk_map.get(nivel_riesgo_str, nivel_riesgo_str if nivel_riesgo_str != 'N/A' else 'SIN DATOS')
        
        # Si no hay número de monitoreos, contar registros
        if not num_monitoreos or pd.isna(num_monitoreos) or num_monitoreos == 0:
            num_monitoreos = len(df_cliente)
        
        # Calcular estadísticas adicionales
        total_transacciones = len(df_cliente)
        total_wallets = df_cliente['wallet_address'].nunique() if 'wallet_address' in df_cliente.columns else 0
        
        # Contaminación promedio
        cont_promedio = 0
        if 'sof_total_contamination' in df_cliente.columns:
            cont_fuente_avg = df_cliente['sof_total_contamination'].mean() * 100
        else:
            cont_fuente_avg = 0
        
        if 'uof_total_contamination' in df_cliente.columns:
            cont_uso_avg = df_cliente['uof_total_contamination'].mean() * 100
        else:
            cont_uso_avg = 0
        
        cont_promedio = (cont_fuente_avg + cont_uso_avg) / 2
        
        # Convertir contaminación promedio a categoría con rango
        if cont_promedio <= 35:
            cont_categoria = "BAJO"
            cont_rango = "0% - 35%"
            interp_contaminacion = "Baja exposición histórica"
        elif cont_promedio <= 70:
            cont_categoria = "MEDIO"
            cont_rango = "36% - 70%"
            interp_contaminacion = "Exposición moderada"
        else:
            cont_categoria = "ALTO"
            cont_rango = "71% - 100%"
            interp_contaminacion = "Alta exposición histórica"
        
        # Resumen ejecutivo texto
        resumen_style = ParagraphStyle(
            name='ResumenText',
            parent=self.styles['Normal'],
            fontSize=10,
            leading=14,
            alignment=TA_JUSTIFY,
            spaceAfter=6
        )
        
        resumen_texto = f"""
        Se ha realizado un análisis integral de compliance sobre <b>{int(num_monitoreos)} monitoreos</b> 
        distribuidos en <b>{total_wallets} wallets</b>. El análisis revela un nivel de riesgo 
        <b style="color: {RISK_COLORS.get(cat, colors.black).hexval()};">{cat}</b> con un score promedio de 
        <b>{promedio_score:.2f}</b>.
        """
        elements.append(Paragraph(resumen_texto, resumen_style))
        elements.append(Spacer(1, 0.1*inch))
        
        # Evaluaciones inteligentes basadas en métricas
        interp_wallets = "Estructura concentrada" if total_wallets <= 2 else "Estructura diversificada" if total_wallets >= 5 else "Estructura balanceada"
        interp_monitoreos = "Bajo volumen operativo" if num_monitoreos < 20 else "Volumen operativo moderado" if num_monitoreos < 50 else "Alto volumen operativo"
        interp_score = "Riesgo bajo" if promedio_score < 30 else "Riesgo medio" if promedio_score < 60 else "Riesgo alto"
        interp_nivel = "Sin alertas críticas" if cat == "BAJO" else "Requiere atención" if cat == "MEDIO" else "Alerta crítica"
        
        # Estado de riesgo general
        if cat == "ALTO":
            estado_riesgo = "Crítico"
            interp_estado = "Requiere acción inmediata"
        elif cat == "MEDIO":
            estado_riesgo = "En monitoreo"
            interp_estado = "Seguimiento reforzado"
        else:
            estado_riesgo = "Controlado"
            interp_estado = "Sin escalamiento"
        
        # Tabla ejecutiva final (estructura de 3 columnas)
        hallazgos_data = [
            ["Indicador Clave", "Resultado", "Interpretación"],
            ["Wallets Analizadas", str(total_wallets), interp_wallets],
            ["Monitoreos Evaluados", str(int(num_monitoreos)), interp_monitoreos],
            ["Score Promedio", f"{promedio_score:.2f}" if not pd.isna(promedio_score) else "N/A", interp_score],
            ["Nivel de Riesgo Global", cat, interp_nivel],
            ["Rango de Contaminación", cont_rango, interp_contaminacion],
            ["Estado de Riesgo", estado_riesgo, interp_estado],
        ]
        
        table = Table(hallazgos_data, colWidths=[2.3*inch, 1.8*inch, 2.4*inch])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2C3E50")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
            ("ALIGN", (0, 0), (0, -1), "LEFT"),  # Columna 1 alineada a la izquierda
            ("ALIGN", (1, 0), (1, -1), "CENTER"),  # Columna 2 centrada
            ("ALIGN", (2, 0), (2, -1), "LEFT"),  # Columna 3 alineada a la izquierda
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),  # Columna de indicadores en negrita
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("PADDING", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8F9FA")]),
            # Colorear fila del nivel de riesgo global
            ("BACKGROUND", (1, 4), (1, 4), RISK_COLORS.get(cat, colors.white)),
            ("TEXTCOLOR", (1, 4), (1, 4), colors.white),
            ("FONTNAME", (1, 4), (1, 4), "Helvetica-Bold"),
            # Colorear fila del rango de contaminación
            ("BACKGROUND", (1, 5), (1, 5), RISK_COLORS.get(cont_categoria, colors.white)),
            ("TEXTCOLOR", (1, 5), (1, 5), colors.white),
            ("FONTNAME", (1, 5), (1, 5), "Helvetica-Bold"),
        ]))
        elements.append(table)
        elements.append(Spacer(1, 0.2*inch))
        
        # ==================== RECOMENDACIONES ESPECÍFICAS ====================
        elements.append(Paragraph("Acciones Recomendadas", self.styles["ClientInfoSubHeader"]))
        elements.append(Spacer(1, 0.1*inch))
        
        # Estilo para las categorías de recomendaciones
        categoria_style = ParagraphStyle(
            name='CategoriaRecomendacion',
            parent=self.styles['Normal'],
            fontSize=10,
            fontName='Helvetica-Bold',
            textColor=colors.HexColor("#2C3E50"),
            spaceAfter=6,
            spaceBefore=8
        )
        
        # Estilo para las recomendaciones individuales
        rec_style = ParagraphStyle(
            name='RecomendacionItem',
            parent=self.styles['Normal'],
            fontSize=9,
            leading=13,
            leftIndent=15,
            spaceAfter=4
        )
        
        if cat == "ALTO":
            # Banner de alerta para riesgo ALTO
            alert_data = [[Paragraph(
                "▲ <b>ALERTA DE RIESGO ALTO</b> - Acción Inmediata Requerida",
                ParagraphStyle(
                    name='AlertBanner',
                    parent=self.styles['Normal'],
                    fontSize=11,
                    fontName='Helvetica-Bold',
                    textColor=colors.white,
                    alignment=TA_CENTER
                )
            )]]
            alert_table = Table(alert_data, colWidths=[6.5*inch])
            alert_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), RISK_COLORS["ALTO"]),
                ("PADDING", (0, 0), (-1, -1), 10),
            ]))
            elements.append(alert_table)
            elements.append(Spacer(1, 0.15*inch))
            
            # Recomendaciones por categoría
            elements.append(Paragraph("■ Acciones Inmediatas - Contención del Riesgo (0 - 24 horas)", categoria_style))
            elements.append(Paragraph("• Suspender o limitar temporalmente las transacciones identificadas como de alto riesgo, conforme a las políticas internas.", rec_style))
            elements.append(Paragraph("• Notificar de manera inmediata al Oficial de Cumplimiento y al Comité de Riesgos, documentando los hallazgos preliminares.", rec_style))
            elements.append(Paragraph("• Realizar una revisión detallada de las transacciones más recientes asociadas a la(s) wallet(s) involucrada(s), priorizando aquellas con mayor nivel de contaminación.", rec_style))
            elements.append(Paragraph("• Evaluar la procedencia de un Reporte de Operación Sospechosa (ROS), de conformidad con la normativa aplicable.", rec_style))

            elements.append(Paragraph("♦ Debida Diligencia Reforzada - Análisis Profundizado (1-7 días)", categoria_style))
            elements.append(Paragraph("• Solicitar y validar documentación actualizada que sustente el origen de los fondos y la actividad económica declarada.", rec_style))
            elements.append(Paragraph("• Contrastar la información proporcionada con fuentes independientes y bases de datos públicas o especializadas.", rec_style))
            elements.append(Paragraph("• Verificar la identificación y consistencia de los beneficiarios finales, así como la estructura de control del cliente.", rec_style))
            elements.append(Paragraph("• Registrar de forma documentada las conclusiones del análisis y las decisiones adoptadas.", rec_style))

            elements.append(Paragraph("◆ Monitoreo Intensificado y Seguimiento (Permanente)", categoria_style))
            elements.append(Paragraph("• Implementar un esquema de monitoreo intensificado sobre las wallets asociadas, incluyendo alertas automáticas para patrones inusuales.", rec_style))
            elements.append(Paragraph("• Realizar revisiones periódicas del comportamiento transaccional, evaluando la recurrencia o escalamiento del riesgo.", rec_style))
            elements.append(Paragraph("• Reevaluar el nivel de riesgo del cliente y sus wallets ante cualquier cambio relevante identificado.", rec_style))
            
        elif cat == "MEDIO":
            # Banner de precaución para riesgo MEDIO
            alert_data = [[Paragraph(
                "♦ <b>PRECAUCIÓN - RIESGO MEDIO</b> - Monitoreo Reforzado Recomendado",
                ParagraphStyle(
                    name='AlertBanner',
                    parent=self.styles['Normal'],
                    fontSize=11,
                    fontName='Helvetica-Bold',
                    textColor=colors.white,
                    alignment=TA_CENTER
                )
            )]]
            alert_table = Table(alert_data, colWidths=[6.5*inch])
            alert_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), RISK_COLORS["MEDIO"]),
                ("PADDING", (0, 0), (-1, -1), 10),
            ]))
            elements.append(alert_table)
            elements.append(Spacer(1, 0.15*inch))

            elements.append(Paragraph("■ Verificación y Actualización de Información (1 - 15 días)", categoria_style))
            elements.append(Paragraph("• Actualizar y validar la información KYC/KYB del cliente, incluyendo datos generales, documentación vigente y revisión de listas restrictivas y PEPs.", rec_style))
            elements.append(Paragraph("• Revisar y, de ser necesario, ajustar el perfil de riesgo del cliente conforme a la información actualizada.", rec_style))
            elements.append(Paragraph("• Verificar la consistencia entre la actividad económica declarada y el comportamiento transaccional observado.", rec_style))
            elements.append(Paragraph("• Solicitar declaración de origen de fondos cuando la información disponible resulte insuficiente o desactualizada.", rec_style))            

            elements.append(Paragraph("♦ Análisis Periódico de Transacciones (Mensual)", categoria_style))
            elements.append(Paragraph("• Incrementar la frecuencia del análisis transaccional a revisiones mensuales sobre las wallets asociadas.", rec_style))
            elements.append(Paragraph("• Identificar y evaluar transacciones atípicas, inusuales o que se aparten del perfil esperado del cliente.", rec_style))
            elements.append(Paragraph("• Comparar los patrones transaccionales con períodos anteriores para detectar variaciones relevantes.", rec_style))
            elements.append(Paragraph("• Documentar los análisis realizados, los hallazgos identificados y las conclusiones alcanzadas.", rec_style))
            
            elements.append(Paragraph("◆ Controles Preventivos y Mitigación (Inmediato)", categoria_style))
            elements.append(Paragraph("• Establecer límites transaccionales preventivos acordes con el perfil de riesgo y el volumen esperado del cliente.", rec_style))
            elements.append(Paragraph("• Configurar alertas automáticas para operaciones que superen los umbrales definidos o presenten patrones inusuales.", rec_style))
            elements.append(Paragraph("• Aplicar revisión manual a transacciones relevantes o de monto significativo, cuando corresponda.", rec_style))
            
        else:  # BAJO
            # Banner positivo para riesgo BAJO
            alert_data = [[Paragraph(
                "✓ <b>RIESGO BAJO</b> - Mantener Monitoreo Regular",
                ParagraphStyle(
                    name='AlertBanner',
                    parent=self.styles['Normal'],
                    fontSize=11,
                    fontName='Helvetica-Bold',
                    textColor=colors.white,
                    alignment=TA_CENTER
                )
            )]]
            alert_table = Table(alert_data, colWidths=[6.5*inch])
            alert_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), RISK_COLORS["BAJO"]),
                ("PADDING", (0, 0), (-1, -1), 10),
            ]))

            elements.append(alert_table)
            elements.append(Spacer(1, 0.15*inch))

            elements.append(Paragraph("■ Monitoreo Regular del Cliente (Trimestral)", categoria_style))
            elements.append(Paragraph("• Realizar revisiones trimestrales del comportamiento transaccional de las wallets asociadas al cliente.", rec_style))
            elements.append(Paragraph("• Verificar que las operaciones se mantengan dentro del perfil de riesgo y la actividad económica declarada.", rec_style))
            elements.append(Paragraph("• Revisar y dar seguimiento a las alertas automáticas generadas por el sistema de monitoreo.", rec_style))

            elements.append(Paragraph("♦ Actualización Periódica de Información (Anual)", categoria_style))
            elements.append(Paragraph("• Actualizar la información KYC/KYB del cliente de forma anual o cuando se identifiquen cambios relevantes.", rec_style))
            elements.append(Paragraph("• Verificar la vigencia y consistencia de la documentación de respaldo disponible.", rec_style))
            elements.append(Paragraph("• Validar la vigencia de documentos legales, poderes y representación, cuando aplique.", rec_style))

            elements.append(Paragraph("◆ Control Básico y Mejora Continua (Permanente)", categoria_style))
            elements.append(Paragraph("• Mantener controles automáticos activos para la detección temprana de cambios en el perfil de riesgo.", rec_style))
            elements.append(Paragraph("• Documentar de forma adecuada cualquier operación inusual detectada, aun cuando no represente una alerta material.", rec_style))
            elements.append(Paragraph("• Promover la capacitación periódica del personal en señales de alerta tempranas y mejores prácticas ALA/CFT.", rec_style))
            elements.append(Paragraph("• Mantener seguimiento a actualizaciones normativas relevantes aplicables al modelo de prevención.", rec_style))


        
        return elements

    def _create_signature_section(self):
        """Crea la sección de firmas y aprobaciones."""
        elements = []
        elements.append(PageBreak())  # Iniciar en nueva página
        elements.append(Spacer(1, 0.4*inch))
        elements.append(Paragraph("Control y Aprobación del Reporte", self.styles["ClientInfoSubHeader"]))
        elements.append(Spacer(1, 0.2*inch))
        
        # Estilo para etiquetas
        label_style = ParagraphStyle(
            name='SignatureLabel',
            parent=self.styles['Normal'],
            fontSize=9,
            fontName='Helvetica-Bold',
            textColor=colors.HexColor("#2C3E50")
        )
        
        # Estilo para campos
        field_style = ParagraphStyle(
            name='SignatureField',
            parent=self.styles['Normal'],
            fontSize=9,
            textColor=colors.HexColor("#34495E")
        )
        
        # Estilo para firma (simulada con fuente cursiva)
        signature_style = ParagraphStyle(
            name='SignatureText',
            parent=self.styles['Normal'],
            fontSize=14,
            fontName='Times-Italic',
            textColor=colors.HexColor("#2C3E50"),
            alignment=0
        )
        
        # Fecha actual
        fecha_actual = datetime.now().strftime('%d/%m/%Y')
        
        # Información de firmas (puedes modificar estos datos)
        CARGO_ELABORADO = "Gerente de Compliance Holdings BPO"
        CARGO_APROBADO = "Director de Compliance Holdings BPO"
        
        # Tabla de firmas con tres niveles de aprobación
        signature_data = []
        
        # Fila 1: Elaborado por
        signature_data.append([
            Paragraph("<b>Elaborado por:</b>", label_style),
            "",
            Paragraph(f"<b>Fecha:</b> {fecha_actual}", label_style)
        ])
        
        # Fila 2: Analista de Cumplimiento
        signature_data.append([
            Paragraph(CARGO_ELABORADO, field_style),
            "",
            ""
        ])
        # Espaciador
        signature_data.append(["", "", ""])

        signature_data.append([
        Paragraph("_" * 40, field_style),
            "",
            ""
        ])
        
        # Espaciador
        signature_data.append(["", "", ""])
        
        # Fila: Aprobado por
        signature_data.append([
            Paragraph("<b>Aprobado por:</b>", label_style),
            "",
        ])
        
        signature_data.append([
            Paragraph(CARGO_APROBADO, field_style),
            "",
            ""
        ])
        # Espaciador
        signature_data.append(["", "", ""])
        
        signature_data.append([
            Paragraph("_" * 40, field_style),
            "",
            ""
        ])
        
        
        # Crear tabla
        sig_table = Table(signature_data, colWidths=[3.0*inch, 1.5*inch, 2.0*inch])
        sig_table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ALIGN", (0, 0), (0, -1), "LEFT"),
            ("ALIGN", (2, 0), (2, -1), "RIGHT"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        
        elements.append(sig_table)
        return elements

    def generate_client_report(self, cliente: str, df_cliente: pd.DataFrame) -> bytes:
        if df_cliente is None or df_cliente.empty:
            raise ValueError(f"No hay datos para el cliente: {cliente}")

        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf,
            pagesize=self.pagesize,
            rightMargin=0.75 * inch,
            leftMargin=0.75 * inch,
            topMargin=1.0 * inch,
            bottomMargin=0.75 * inch,
            title=f"Reporte - {cliente}",
        )

        story = []
        
        # Crear cada sección con validación
        logo_elements = self._create_logo_header()
        if logo_elements is not None:
            story.extend(logo_elements)
        
        title_elements = self._create_report_title()
        if title_elements is not None:
            story.extend(title_elements)
        
        info_elements = self._create_client_info(cliente, df_cliente)
        if info_elements is not None:
            story.extend(info_elements)
        
        summary_elements = self._create_client_summary(cliente, df_cliente)
        if summary_elements is not None:
            story.extend(summary_elements)
        
        funds_elements = self._create_funds_analysis(df_cliente)
        if funds_elements is not None:
            story.extend(funds_elements)
        else:
            logger.error("_create_funds_analysis retornó None!")
        
        # risk_elements = self._create_risk_analysis(df_cliente)
        # if risk_elements is not None:
        #     story.extend(risk_elements)
        
        transactions_elements = self._create_transactions_table(df_cliente)
        if transactions_elements is not None:
            story.extend(transactions_elements)
        
        recommendations_elements = self._create_recommendations(df_cliente)
        if recommendations_elements is not None:
            story.extend(recommendations_elements)
        
        # Sección de firmas
        signature_elements = self._create_signature_section()
        if signature_elements is not None:
            story.extend(signature_elements)

        story.append(Spacer(1, 0.3 * inch))
        story.append(Paragraph(
            "<b>NOTA:</b> Este reporte ha sido generado automáticamente con fines informativos y de compliance."
            "Los scores y niveles de riesgo presentados se calculan mediante algoritmos de análisis automatizado, conforme a una metodología interna de evaluación y monitoreo, y no constituyen por sí mismos una determinación definitiva de riesgo.",
            self.styles["Justified"]
        ))

        doc.build(story, onFirstPage=self._add_header_footer, onLaterPages=self._add_header_footer)
        pdf = buf.getvalue()
        buf.close()
        return pdf

def get_pdf_filename(cliente: str) -> str:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    clean = str(cliente).replace(" ", "_").replace("/", "-")
    return f"Reporte_Compliance_{clean}_{ts}.pdf"