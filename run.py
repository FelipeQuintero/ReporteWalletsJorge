# Contenido para app.py

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AnalisisRiesgoApp – MVP con Generación de Reportes PDF
=======================================================
Versión Estable: Corregida la lógica de carga y merge de datos.
"""

# ... (todas tus importaciones) ...
import os, io, base64, traceback, importlib, logging
import numpy as np, pandas as pd
import dash
from dash import Dash, html, dcc, Input, Output, State
import dash_bootstrap_components as dbc
import plotly.express as px

from app.config.settings import WEIGHTS
from app.config.logging_config import setup_logging, get_logger
from app.config.settings import DEFAULT_PORT, DEBUG_MODE
from app.utils import read_uploaded
from app.data_processor import normalize_dataframe
from app.scoring import _calculator, f_contaminacion, f_riesgo, f_wallet_status, risk_category, color_for_category
from . import pdf_generator
from pdf_generator import generate_pdf_report, get_pdf_filename
importlib.reload(pdf_generator)

# --- Configuración / Logging ---
setup_logging(level="INFO")
logger = get_logger(__name__)

print("\n" + "="*80)
print("🚀 INICIANDO APLICACIÓN DE COMPLIANCE (VERSIÓN ESTABLE)")
print("="*80)

# --- App / Layout ---
app = Dash(__name__, external_stylesheets=[dbc.themes.FLATLY, "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css"], suppress_callback_exceptions=True)
server = app.server
app.session_data = {}

NAVBAR = dbc.Navbar(dbc.Container([dbc.NavbarBrand("🛡️ Compliance Report Generator", className="fw-bold")]), color="dark", dark=True, className="mb-4")

app.layout = html.Div([
    NAVBAR,
    dcc.Store(id='data-store'),
    dcc.Store(id='selected-client-store'),
    
    dbc.Container([
        dbc.Card([dbc.CardBody([
            html.H4("📁 Cargar Datos", className="mb-3"),
            dcc.Upload(id='upload-data', children=html.Div(['Arrastra y suelta o ', html.A('Selecciona un Archivo')]), style={'width': '100%','height': '60px','lineHeight': '60px','borderWidth': '1px','borderStyle': 'dashed','borderRadius': '5px','textAlign': 'center','margin': '10px'}, multiple=False),
            html.Div(id='upload-alert', className='mt-3'),
        ])], className="mb-4 shadow-sm"),
        html.Div(id='analysis-section', style={'display': 'none'}, children=[
            dbc.Row([
                dbc.Col(dbc.Card([dbc.CardBody([html.H4("📊 Dashboard"), html.Div(id='stats-summary')])]), md=12, className="mb-4"),
            ]),
            dbc.Row([
                dbc.Col(dbc.Card([dbc.CardHeader("👥 Cliente"), dbc.CardBody([dcc.Dropdown(id='client-dropdown', placeholder='Selecciona cliente...')])]), md=6),
                dbc.Col(dbc.Card([dbc.CardHeader("🎯 Riesgo"), dbc.CardBody(html.Div(id='risk-distribution'))]), md=6)
            ], className="mb-4"),
            dbc.Card([dbc.CardHeader("📈 Reporte"), dbc.CardBody([html.Div(id='report-area')])], className="shadow-sm"),
        ]),
    ], fluid=True),
    dbc.Modal(id="pdf-modal", size="xl", scrollable=True, children=[
        dbc.ModalHeader("📄 Reporte PDF"),
        dbc.ModalBody(html.Div(id='pdf-viewer-container')),
        dbc.ModalFooter([
            dbc.Button("Descargar", id='download-pdf-btn', color="success"),
            dbc.Button("Cerrar", id="close-pdf-modal", color="secondary"),
        ]),
    ]),
    dcc.Download(id="download-pdf-file"),
])

# --- Callbacks ---
@app.callback(
    Output('data-store', 'data'),
    Output('upload-alert', 'children'),
    Output('analysis-section', 'style'),
    Input('upload-data', 'contents'),
    State('upload-data', 'filename'),
    prevent_initial_call=True
)
def load_data(contents, filename):
    if not contents: return None, "", {'display': 'none'}
    try:
        df = read_uploaded(contents, filename)
        if df.empty:
            raise ValueError("El archivo está vacío o no se pudo leer correctamente.")
        
        if 'cliente' not in df.columns:
            available_cols = ", ".join(df.columns.tolist())
            raise ValueError(
                f"No se encontró la columna 'cliente' (o variantes como 'client', 'customer', 'wallet'). "
                f"Columnas disponibles: {available_cols}"
            )
        
        data_json = df.to_json(orient='records', date_format='iso')
        alert = dbc.Alert(f"✅ Archivo '{filename}' procesado. {len(df)} registros cargados.", color="success")
        return data_json, alert, {'display': 'block'}
    except Exception as e:
        logger.error(f"❌ ERROR EN CARGA: {e}", exc_info=True)
        return None, dbc.Alert(f"❌ Error: {e}", color="danger"), {'display': 'none'}

@app.callback(
    Output('stats-summary', 'children'),
    Output('client-dropdown', 'options'),
    Input('data-store', 'data')
)
def update_dashboard(data_json):
    if not data_json: return "", []
    df = pd.read_json(io.StringIO(data_json), orient='records')
    options = [{"label": c, "value": c} for c in sorted(df['cliente'].unique())]
    summary = f"Registros: {len(df)} | Clientes: {df['cliente'].nunique()}"
    return summary, options

@app.callback(
    Output('report-area', 'children'),
    Input('client-dropdown', 'value'),
    State('data-store', 'data')
)
def update_report(cliente, data_json):
    if not cliente or not data_json: return "Selecciona un cliente."
    df = pd.read_json(io.StringIO(data_json), orient='records')
    dfx = df[df['cliente'] == cliente]
    return html.Div([
        f"Mostrando {len(dfx)} registros para {cliente}.",
        dbc.Button("Generar Reporte PDF", id='generate-pdf-btn', color="danger", className="mt-2")
    ])

@app.callback(
    Output('pdf-modal', 'is_open'),
    Output('pdf-viewer-container', 'children'),
    Input('generate-pdf-btn', 'n_clicks'),
    State('client-dropdown', 'value'),
    State('data-store', 'data')
)
def handle_generate_pdf(n_clicks, cliente, data_json):
    if not n_clicks or not cliente or not data_json: raise dash.exceptions.PreventUpdate
    try:
        df = pd.read_json(io.StringIO(data_json), orient='records')
        df_cliente = df[df['cliente'] == cliente]
        pdf_bytes = generate_pdf_report(cliente, df_cliente)
        app.session_data = {'pdf_bytes': pdf_bytes, 'pdf_filename': get_pdf_filename(cliente)}
        pdf_base64 = base64.b64encode(pdf_bytes).decode('utf-8')
        pdf_viewer = html.Iframe(src=f"data:application/pdf;base64,{pdf_base64}", style={'width': '100%', 'height': '650px'})
        return True, pdf_viewer
    except Exception as e:
        logger.error(f"Error generando PDF: {e}", exc_info=True)
        return True, dbc.Alert(f"Error: {e}", color="danger")

@app.callback(Output('pdf-modal', 'is_open', allow_duplicate=True), Input('close-pdf-modal', 'n_clicks'), prevent_initial_call=True)
def close_modal(n): return False

@app.callback(Output('download-pdf-file', 'data'), Input('download-pdf-btn', 'n_clicks'), prevent_initial_call=True)
def download_pdf(n):
    return dcc.send_bytes(app.session_data.get('pdf_bytes'), app.session_data.get('pdf_filename'))

# --- Main ---
if __name__ == '__main__':
    port = int(os.getenv('PORT', str(DEFAULT_PORT)))
    app.run(host='0.0.0.0', port=port, debug=DEBUG_MODE)