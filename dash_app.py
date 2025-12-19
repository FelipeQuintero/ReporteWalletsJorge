#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Aplicación Web Dash - Generador de Reportes de Compliance
===========================================================
Interfaz web interactiva para cargar datos y generar reportes PDF
"""

import os
import io
import base64
import sys
import pandas as pd
import dash
from dash import Dash, html, dcc, Input, Output, State
import dash_bootstrap_components as dbc
import plotly.express as px

# Forzar recarga de módulos
if 'app.utils' in sys.modules:
    del sys.modules['app.utils']
if 'app.config' in sys.modules:
    del sys.modules['app.config']

from app.config import (
    WEIGHTS, RIESGO_MAP, WALLET_STATUS_MAP, THRESHOLDS,
    DEFAULT_PORT, setup_logging, get_logger
)
from app.utils import read_uploaded
from app.scoring import _calculator, f_contaminacion, f_riesgo, f_wallet_status, risk_category, color_for_category
from pdf_generator import generate_pdf_report, get_pdf_filename

# --- Configuración / Logging ---
setup_logging(level="INFO")
logger = get_logger(__name__)

print("\n" + "="*80)
print("🚀 INICIANDO APLICACIÓN WEB DE COMPLIANCE - VERSIÓN ACTUALIZADA")
print("="*80)

# --- App / Layout ---
app = Dash(
    __name__, 
    external_stylesheets=[
        dbc.themes.FLATLY,
        "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css"
    ],
    suppress_callback_exceptions=True,
    serve_locally=False  # Forzar descarga de assets
)
server = app.server

# Desactivar caché de Dash
app.config.suppress_callback_exceptions = True

def create_layout():
    """Función que crea el layout - se regenera en cada petición para evitar caché."""
    NAVBAR = dbc.Navbar(
        dbc.Container([
            dbc.NavbarBrand("🛡️ Compliance Report Generator", className="fw-bold")
        ]),
        color="dark",
        dark=True,
        className="mb-4"
    )
    
    return html.Div([
        NAVBAR,
        dcc.Store(id='data-store'),
        
        dbc.Container([
            # Sección de carga de datos
            dbc.Card([
                dbc.CardBody([
                    html.H4("📁 Cargar Datos", className="mb-3"),
                dcc.Upload(
                    id='upload-data',
                    children=html.Div([
                        html.I(className="fas fa-cloud-upload-alt fa-3x mb-2"),
                        html.Br(),
                        'Arrastre archivos aquí o ',
                        html.A('seleccione un archivo', style={'textDecoration': 'underline', 'cursor': 'pointer'})
                    ]),
                    style={
                        'width': '100%',
                        'height': '120px',
                        'lineHeight': '120px',
                        'borderWidth': '2px',
                        'borderStyle': 'dashed',
                        'borderRadius': '10px',
                        'textAlign': 'center',
                        'backgroundColor': '#f8f9fa'
                    },
                    multiple=False
                ),
                html.Div(id='upload-alert', className="mt-3")
            ])
        ], className="mb-4"),
        
        # ========== MÓDULO 1: VISUALIZACIÓN GENERAL DE DATOS ==========
        html.Div(id='module-1-general-analytics', style={'display': 'none'}, children=[
            # Título del módulo
            html.H3([
                html.I(className="fas fa-chart-line me-2"),
                "Análisis General de Datos"
            ], className="mb-4 text-primary"),
            
            # Tarjetas de métricas principales
            html.Div(id='general-metrics-cards', className="mb-4"),
            
            # Gráficas principales
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H5("📊 Distribución de Riesgo", className="mb-3"),
                            dcc.Graph(id='risk-distribution-chart')
                        ])
                    ])
                ], width=6, className="mb-4"),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H5("📈 Tendencia Temporal", className="mb-3"),
                            dcc.Graph(id='temporal-trend-chart')
                        ])
                    ])
                ], width=6, className="mb-4"),
            ]),
            
            # Segunda fila de gráficas
            dbc.Row([
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H5("🎯 Top 10 Clientes por Riesgo", className="mb-3"),
                            dcc.Graph(id='top-clients-chart')
                        ])
                    ])
                ], width=6, className="mb-4"),
                dbc.Col([
                    dbc.Card([
                        dbc.CardBody([
                            html.H5("💰 Análisis por Protocolo", className="mb-3"),
                            dcc.Graph(id='protocol-analysis-chart')
                        ])
                    ])
                ], width=6, className="mb-4"),
            ]),
            
            html.Hr(className="my-4"),
        ]),
        
        # ========== MÓDULO 2: SELECTOR DE CLIENTE Y GENERACIÓN DE PDF ==========
        html.Div(id='module-2-client-selector', style={'display': 'none'}, children=[
            # Título del módulo
            html.H3([
                html.I(className="fas fa-user-tie me-2"),
                "Reporte Individual de Cliente"
            ], className="mb-4 text-success"),
            
            # Selector de cliente
            dbc.Card([
                dbc.CardBody([
                    html.H5("👤 Seleccionar Cliente", className="mb-3"),
                    dcc.Dropdown(
                        id='client-dropdown',
                        placeholder="Seleccione un cliente para ver su análisis detallado...",
                        className="mb-3"
                    ),
                ])
            ], className="mb-4"),
            
            # Vista previa del cliente seleccionado
            html.Div(id='client-preview-section'),
            
            # Botón para generar PDF (aparece solo cuando se selecciona un cliente)
            html.Div(id='pdf-generation-section')
        ])
    ])
    ])

# Asignar layout como función para evitar caché
app.layout = create_layout

# --- Callbacks ---
@app.callback(
    Output('data-store', 'data'),
    Output('upload-alert', 'children'),
    Output('module-1-general-analytics', 'style'),
    Output('module-2-client-selector', 'style'),
    Input('upload-data', 'contents'),
    State('upload-data', 'filename'),
    prevent_initial_call=True
)
def load_data(contents, filename):
    """Carga y procesa el archivo subido y muestra ambos módulos."""
    if not contents:
        return None, "", {'display': 'none'}, {'display': 'none'}
    
    try:
        logger.info(f"📥 Cargando archivo: {filename}")
        
        df = read_uploaded(contents, filename)
        
        if df.empty:
            raise ValueError("El archivo está vacío o no se pudo leer correctamente.")
        
        if 'cliente' not in df.columns:
            available_cols = ", ".join(df.columns.tolist())
            error_msg = (
                f"❌ ERROR: No se encontró la columna 'cliente' después del procesamiento.\n"
                f"Columnas disponibles: {available_cols}"
            )
            logger.error(error_msg)
            raise ValueError(error_msg)
        
        # Convertir a JSON para almacenar en dcc.Store
        data_json = df.to_json(orient='records', date_format='iso')
        
        alert = dbc.Alert(
            [
                html.I(className="fas fa-check-circle me-2"),
                f"Archivo '{filename}' procesado exitosamente. {len(df)} registros cargados."
            ],
            color="success",
            dismissable=True
        )
        
        logger.info(f"✅ Archivo cargado: {len(df)} registros")
        
        # Mostrar ambos módulos
        return data_json, alert, {'display': 'block'}, {'display': 'block'}
        
    except Exception as e:
        error_details = f"❌ ERROR EN CARGA: {str(e)}"
        logger.error(error_details, exc_info=True)
        alert = dbc.Alert(
            [
                html.I(className="fas fa-exclamation-triangle me-2"),
                f"Error al cargar archivo: {str(e)}"
            ],
            color="danger",
            dismissable=True
        )
        return None, alert, {'display': 'none'}, {'display': 'none'}


# ===== CALLBACKS MÓDULO 1: VISUALIZACIÓN GENERAL =====

@app.callback(
    Output('general-metrics-cards', 'children'),
    Input('data-store', 'data')
)
def update_general_metrics(data_json):
    """Genera tarjetas con métricas generales del dataset."""
    if not data_json:
        return html.Div()
    
    df = pd.read_json(io.StringIO(data_json), orient='records')
    
    # Calcular métricas
    total_records = len(df)
    total_clients = df['cliente'].dropna().nunique()
    
    # Calcular score promedio - usar las columnas disponibles
    avg_score = 0
    if 'global_score' in df.columns:
        avg_score = df['global_score'].dropna().mean()
    elif 'total_score_final' in df.columns:
        avg_score = df['total_score_final'].dropna().mean()
    elif 'score' in df.columns:
        avg_score = df['score'].dropna().mean()
    
    # Contar registros por nivel de riesgo - usar las columnas disponibles
    risk_counts = {}
    risk_col = None
    if 'final_risk_level' in df.columns:
        risk_col = 'final_risk_level'
    elif 'riesgo_nivel' in df.columns:
        risk_col = 'riesgo_nivel'
    elif 'risk_level' in df.columns:
        risk_col = 'risk_level'
    
    if risk_col:
        risk_counts = df[risk_col].dropna().str.upper().value_counts().to_dict()
    
    # Crear tarjetas
    cards = dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.Div([
                        html.I(className="fas fa-database fa-3x text-primary mb-3"),
                        html.H3(f"{total_records:,}", className="mb-0"),
                        html.P("Total Registros", className="text-muted mb-0")
                    ], className="text-center")
                ])
            ], className="shadow-sm")
        ], width=12, md=3, className="mb-3"),
        
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.Div([
                        html.I(className="fas fa-users fa-3x text-info mb-3"),
                        html.H3(f"{total_clients}", className="mb-0"),
                        html.P("Clientes Únicos", className="text-muted mb-0")
                    ], className="text-center")
                ])
            ], className="shadow-sm")
        ], width=12, md=3, className="mb-3"),
        
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.Div([
                        html.I(className="fas fa-chart-line fa-3x text-success mb-3"),
                        html.H3(f"{avg_score:.1f}", className="mb-0"),
                        html.P("Score Promedio", className="text-muted mb-0")
                    ], className="text-center")
                ])
            ], className="shadow-sm")
        ], width=12, md=3, className="mb-3"),
        
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.Div([
                        html.I(className="fas fa-exclamation-triangle fa-3x text-warning mb-3"),
                        html.H3(f"{risk_counts.get('ALTO', 0)}", className="mb-0"),
                        html.P("Registros Alto Riesgo", className="text-muted mb-0")
                    ], className="text-center")
                ])
            ], className="shadow-sm")
        ], width=12, md=3, className="mb-3")
    ], className="mb-4")
    
    return cards


@app.callback(
    Output('risk-distribution-chart', 'children'),
    Input('data-store', 'data')
)
def update_risk_distribution(data_json):
    """Gráfico de distribución de niveles de riesgo."""
    if not data_json:
        return html.Div()
    
    df = pd.read_json(io.StringIO(data_json), orient='records')
    
    # Buscar columna de nivel de riesgo
    risk_col = None
    if 'final_risk_level' in df.columns:
        risk_col = 'final_risk_level'
    elif 'riesgo_nivel' in df.columns:
        risk_col = 'riesgo_nivel'
    elif 'risk_level' in df.columns:
        risk_col = 'risk_level'
    
    if not risk_col:
        return dbc.Alert("ℹ️ No hay datos de nivel de riesgo disponibles", color="info")
    
    risk_counts = df[risk_col].dropna().str.upper().value_counts().reset_index()
    risk_counts.columns = ['nivel', 'cantidad']
    
    color_map = {'BAJO': '#28a745', 'LOW': '#28a745', 'MEDIO': '#ffc107', 'MEDIUM': '#ffc107', 'ALTO': '#dc3545', 'HIGH': '#dc3545'}
    
    fig = px.pie(
        risk_counts,
        values='cantidad',
        names='nivel',
        title='Distribución de Niveles de Riesgo',
        color='nivel',
        color_discrete_map=color_map,
        hole=0.4
    )
    fig.update_traces(textposition='inside', textinfo='percent+label')
    fig.update_layout(height=400)
    
    return dcc.Graph(figure=fig)


@app.callback(
    Output('temporal-trend-chart', 'children'),
    Input('data-store', 'data')
)
def update_temporal_trend(data_json):
    """Gráfico de tendencia temporal de registros."""
    if not data_json:
        return html.Div()
    
    df = pd.read_json(io.StringIO(data_json), orient='records')
    
    # Buscar columna de fecha
    date_cols = [col for col in df.columns if 'fecha' in col.lower() or 'date' in col.lower()]
    
    if not date_cols:
        return dbc.Alert("ℹ️ No hay columnas de fecha disponibles", color="info")
    
    date_col = date_cols[0]
    df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
    df = df.dropna(subset=[date_col])
    
    # Agrupar por fecha
    df_grouped = df.groupby(df[date_col].dt.date).size().reset_index()
    df_grouped.columns = ['fecha', 'cantidad']
    
    fig = px.line(
        df_grouped,
        x='fecha',
        y='cantidad',
        title='Tendencia Temporal de Registros',
        markers=True
    )
    fig.update_layout(
        xaxis_title='Fecha',
        yaxis_title='Cantidad de Registros',
        height=400
    )
    
    return dcc.Graph(figure=fig)


@app.callback(
    Output('top-clients-chart', 'children'),
    Input('data-store', 'data')
)
def update_top_clients(data_json):
    """Gráfico de top 10 clientes por cantidad de registros."""
    if not data_json:
        return html.Div()
    
    df = pd.read_json(io.StringIO(data_json), orient='records')
    
    client_counts = df['cliente'].value_counts().head(10).reset_index()
    client_counts.columns = ['cliente', 'registros']
    
    fig = px.bar(
        client_counts,
        x='registros',
        y='cliente',
        orientation='h',
        title='Top 10 Clientes por Cantidad de Registros',
        color='registros',
        color_continuous_scale='Blues'
    )
    fig.update_layout(
        xaxis_title='Cantidad de Registros',
        yaxis_title='Cliente',
        height=400,
        showlegend=False
    )
    
    return dcc.Graph(figure=fig)


@app.callback(
    Output('protocol-analysis-chart', 'children'),
    Input('data-store', 'data')
)
def update_protocol_analysis(data_json):
    """Gráfico de análisis de protocolos/tipo de transacción."""
    if not data_json:
        return html.Div()
    
    df = pd.read_json(io.StringIO(data_json), orient='records')
    
    # Buscar columna de protocolo
    protocol_cols = [col for col in df.columns if 'protocol' in col.lower() or 'tipo' in col.lower()]
    
    if not protocol_cols:
        return dbc.Alert("ℹ️ No hay columnas de protocolo disponibles", color="info")
    
    protocol_col = protocol_cols[0]
    protocol_counts = df[protocol_col].value_counts().head(10).reset_index()
    protocol_counts.columns = ['protocolo', 'cantidad']
    
    fig = px.bar(
        protocol_counts,
        x='protocolo',
        y='cantidad',
        title=f'Top 10 por {protocol_col.title()}',
        color='cantidad',
        color_continuous_scale='Viridis'
    )
    fig.update_layout(
        xaxis_title=protocol_col.title(),
        yaxis_title='Cantidad',
        height=400,
        showlegend=False
    )
    
    return dcc.Graph(figure=fig)


# ===== CALLBACKS MÓDULO 2: SELECTOR DE CLIENTE =====

@app.callback(
    Output('client-dropdown', 'options'),
    Input('data-store', 'data')
)
def update_client_dropdown(data_json):
    """Actualiza las opciones del dropdown de clientes."""
    if not data_json:
        return []
    
    try:
        df = pd.read_json(io.StringIO(data_json), orient='records')
        
        if 'cliente' not in df.columns:
            return []
        
        # Filtrar valores nulos y obtener únicos
        clientes_unicos = df['cliente'].dropna().unique()
        clientes = sorted([str(c) for c in clientes_unicos])
        
        options = [{"label": c, "value": c} for c in clientes]
        return options
        
    except Exception as e:
        logger.error(f"Error actualizando dropdown: {e}", exc_info=True)
        return []


@app.callback(
    Output('client-preview-section', 'children'),
    Input('client-dropdown', 'value'),
    State('data-store', 'data')
)
def update_client_preview(selected_client, data_json):
    """Muestra preview del cliente seleccionado."""
    if not selected_client or not data_json:
        return html.Div()
    
    df = pd.read_json(io.StringIO(data_json), orient='records')
    df_client = df[df['cliente'] == selected_client].copy()
    
    if df_client.empty:
        return dbc.Alert(f"⚠️ No hay datos para el cliente: {selected_client}", color="warning")
    
    # Calcular métricas del cliente
    total_records = len(df_client)
    
    # Calcular score promedio
    avg_score = 0
    if 'global_score' in df_client.columns:
        avg_score = df_client['global_score'].dropna().mean()
    elif 'total_score_final' in df_client.columns:
        avg_score = df_client['total_score_final'].dropna().mean()
    elif 'score' in df_client.columns:
        avg_score = df_client['score'].dropna().mean()
    
    # Determinar nivel de riesgo más común
    risk_level = "N/A"
    risk_col = None
    if 'final_risk_level' in df_client.columns:
        risk_col = 'final_risk_level'
    elif 'riesgo_nivel' in df_client.columns:
        risk_col = 'riesgo_nivel'
    elif 'risk_level' in df_client.columns:
        risk_col = 'risk_level'
    
    if risk_col:
        risk_series = df_client[risk_col].dropna().str.upper()
        if not risk_series.empty:
            risk_level = risk_series.mode()[0] if not risk_series.mode().empty else risk_series.iloc[0]
    
    # Color del badge según riesgo
    badge_color = {
        'BAJO': 'success',
        'MEDIO': 'warning',
        'ALTO': 'danger'
    }.get(risk_level, 'secondary')
    
    # Contar wallets únicos si existe la columna
    wallet_count = df_client['wallet'].nunique() if 'wallet' in df_client.columns else "N/A"
    
    preview_card = dbc.Card([
        dbc.CardHeader([
            html.H5([
                html.I(className="fas fa-user-circle me-2"),
                "Vista Previa del Cliente"
            ], className="mb-0")
        ]),
        dbc.CardBody([
            html.H4(selected_client, className="text-primary mb-3"),
            
            dbc.Row([
                dbc.Col([
                    html.Div([
                        html.I(className="fas fa-list-alt me-2 text-muted"),
                        html.Strong("Registros: "),
                        html.Span(f"{total_records:,}")
                    ], className="mb-2")
                ], width=6),
                
                dbc.Col([
                    html.Div([
                        html.I(className="fas fa-wallet me-2 text-muted"),
                        html.Strong("Wallets: "),
                        html.Span(str(wallet_count))
                    ], className="mb-2")
                ], width=6)
            ]),
            
            dbc.Row([
                dbc.Col([
                    html.Div([
                        html.I(className="fas fa-chart-line me-2 text-muted"),
                        html.Strong("Score Promedio: "),
                        html.Span(f"{avg_score:.2f}")
                    ], className="mb-2")
                ], width=6),
                
                dbc.Col([
                    html.Div([
                        html.I(className="fas fa-shield-alt me-2 text-muted"),
                        html.Strong("Nivel de Riesgo: "),
                        dbc.Badge(risk_level, color=badge_color, className="ms-1")
                    ], className="mb-2")
                ], width=6)
            ])
        ])
    ], className="shadow-sm mb-3")
    
    return preview_card


@app.callback(
    Output('pdf-generation-section', 'children'),
    Input('client-dropdown', 'value'),
    State('data-store', 'data')
)
def update_pdf_section(selected_client, data_json):
    """Muestra la sección de generación de PDF cuando hay un cliente seleccionado."""
    if not selected_client or not data_json:
        return html.Div()
    
    return dbc.Card([
        dbc.CardBody([
            html.H5([
                html.I(className="fas fa-file-pdf me-2 text-danger"),
                "Generar Reporte PDF"
            ], className="mb-3"),
            html.P(
                f"Haga clic en el botón para generar el reporte completo de compliance para {selected_client}.",
                className="text-muted mb-3"
            ),
            dbc.Button(
                [html.I(className="fas fa-download me-2"), "Generar Reporte PDF"],
                id="generate-pdf-btn",
                color="danger",
                size="lg",
                className="w-100"
            ),
            html.Div(id='report-area', className="mt-3")
        ])
    ], className="shadow-sm")


@app.callback(
    Output('report-area', 'children'),
    Input('generate-pdf-btn', 'n_clicks'),
    State('client-dropdown', 'value'),
    State('data-store', 'data'),
    prevent_initial_call=True
)
def generate_report(n_clicks, selected_client, data_json):
    """Genera el reporte PDF para el cliente seleccionado."""
    if not selected_client or not data_json:
        return dbc.Alert("⚠️ Por favor seleccione un cliente.", color="warning")
    
    try:
        df = pd.read_json(io.StringIO(data_json), orient='records')
        
        # Filtrar datos del cliente
        df_client = df[df['cliente'] == selected_client].copy()
        
        if df_client.empty:
            return dbc.Alert(
                f"⚠️ No se encontraron datos para el cliente: {selected_client}",
                color="warning"
            )
        
        logger.info(f"📄 Generando reporte para cliente: {selected_client}")
        
        # Generar PDF
        pdf_bytes = generate_pdf_report(selected_client, df_client)
        
        # Codificar en base64 para vista previa y descarga
        pdf_base64 = base64.b64encode(pdf_bytes).decode('utf-8')
        filename = get_pdf_filename(selected_client)
        
        # Crear URI de datos para el iframe
        pdf_data_uri = f"data:application/pdf;base64,{pdf_base64}"
        
        return dbc.Card([
            dbc.CardBody([
                # Header con información
                html.Div([
                    html.H5([
                        html.I(className="fas fa-check-circle text-success me-2"),
                        "Reporte generado exitosamente"
                    ], className="mb-2"),
                    html.P([
                        html.Strong("Cliente: "),
                        html.Span(selected_client, className="text-primary")
                    ], className="mb-1"),
                    html.P([
                        html.Strong("Registros procesados: "),
                        html.Span(f"{len(df_client):,}")
                    ], className="mb-3"),
                ]),
                
                # Botones de acción
                dbc.Row([
                    dbc.Col([
                        html.A(
                            dbc.Button(
                                [html.I(className="fas fa-download me-2"), "Descargar PDF"],
                                color="success",
                                size="lg",
                                className="w-100"
                            ),
                            href=pdf_data_uri,
                            download=filename
                        )
                    ], width=12, md=6, className="mb-2"),
                    
                    dbc.Col([
                        html.A(
                            dbc.Button(
                                [html.I(className="fas fa-external-link-alt me-2"), "Abrir en Nueva Pestaña"],
                                color="primary",
                                size="lg",
                                className="w-100",
                                outline=True
                            ),
                            href=pdf_data_uri,
                            target="_blank"
                        )
                    ], width=12, md=6, className="mb-2")
                ], className="mb-4"),
                
                # Vista previa del PDF
                html.Hr(),
                html.H5([
                    html.I(className="fas fa-eye me-2"),
                    "Vista Previa del Reporte"
                ], className="mb-3"),
                
                # Iframe con el PDF
                html.Iframe(
                    src=pdf_data_uri,
                    style={
                        'width': '100%',
                        'height': '800px',
                        'border': '1px solid #dee2e6',
                        'borderRadius': '5px',
                        'boxShadow': '0 2px 4px rgba(0,0,0,0.1)'
                    }
                ),
                
                # Nota informativa
                dbc.Alert([
                    html.I(className="fas fa-info-circle me-2"),
                    "Si no puede ver la vista previa, use los botones de arriba para descargar o abrir en una nueva pestaña."
                ], color="info", className="mt-3 mb-0")
            ])
        ], className="mt-3")
        
    except Exception as e:
        logger.error(f"❌ ERROR AL GENERAR REPORTE: {e}", exc_info=True)
        return dbc.Alert([
            html.H5([
                html.I(className="fas fa-exclamation-triangle me-2"),
                "Error al generar reporte"
            ], className="alert-heading"),
            html.Hr(),
            html.P(str(e), className="mb-0")
        ], color="danger")


# --- Ejecutar aplicación ---
if __name__ == '__main__':
    port = int(os.getenv('PORT', DEFAULT_PORT))
    print(f"\n🌐 Iniciando servidor en http://localhost:{port}")
    print(f"📱 Presiona CTRL+C para detener")
    print(f"💡 TIP: Para ver cambios, simplemente recarga la página (F5)\n")
    
    app.run(
        debug=False,  # Desactivado por compatibilidad con Python 3.14
        host='0.0.0.0',
        port=port,
        dev_tools_hot_reload=False,  # Desactivado por Python 3.14
        dev_tools_ui=False
    )
