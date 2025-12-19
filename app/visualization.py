#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Visualizaciones - Compliance Report Generator
==============================================

Módulo para crear gráficos y visualizaciones interactivas
usando Plotly para el dashboard de compliance.
"""

import logging
from typing import Dict, List, Optional, Tuple, Any

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

from .utils import WEIGHTS, risk_category, color_for_category, f_contaminacion, f_riesgo, f_wallet_status

logger = logging.getLogger(__name__)


def create_trend_chart(df_cliente: pd.DataFrame, cliente: str) -> go.Figure:
    """
    Crea gráfico de tendencia de score a lo largo del tiempo.
    
    Args:
        df_cliente: DataFrame filtrado del cliente
        cliente: Nombre del cliente
        
    Returns:
        Figura de Plotly con la tendencia
    """
    if df_cliente.empty:
        # Gráfico vacío
        fig = go.Figure()
        fig.add_annotation(
            text="Sin datos disponibles",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False,
            font=dict(size=16, color="gray")
        )
        fig.update_layout(title=f"Evolución del Score - {cliente}")
        return fig
    
    # Agrupar por fecha y promediar scores
    df_sorted = df_cliente.sort_values('fecha')
    trend = df_sorted.groupby('fecha', as_index=False)['score_model_v1'].mean()
    
    # Crear gráfico de línea
    fig = px.line(
        trend, 
        x='fecha', 
        y='score_model_v1', 
        markers=True,
        title=f"🔄 Evolución del Score - {cliente}",
        labels={
            'fecha': 'Fecha',
            'score_model_v1': 'Score (0-100)'
        }
    )
    
    # Agregar líneas de umbral
    fig.add_hline(
        y=33, line_dash="dash", line_color="green",
        annotation_text="Umbral Bajo-Medio", annotation_position="left"
    )
    fig.add_hline(
        y=66, line_dash="dash", line_color="orange", 
        annotation_text="Umbral Medio-Alto", annotation_position="left"
    )
    
    # Personalizar layout
    fig.update_layout(
        yaxis_title="Score (0–100)",
        template="plotly_white",
        title_x=0.5,
        showlegend=False,
        hovermode='x unified'
    )
    
    # Personalizar colores según el último score
    if not trend.empty:
        last_score = trend.iloc[-1]['score_model_v1']
        cat = risk_category(last_score)
        color_map = {"BAJO": "green", "MEDIO": "orange", "ALTO": "red"}
        line_color = color_map.get(cat, "blue")
        
        fig.update_traces(
            line_color=line_color,
            marker_color=line_color
        )
    
    return fig


def create_score_breakdown_chart(last_record: pd.Series) -> go.Figure:
    """
    Crea gráfico de barras con el desglose de componentes del score.
    
    Args:
        last_record: Último registro del cliente
        
    Returns:
        Figura de Plotly con el desglose
    """
    # Calcular contribuciones de cada componente
    components = {
        "Contaminación": 100 * WEIGHTS["w1_contaminacion"] * f_contaminacion(
            last_record.get('pct_contaminacion_total_fuente', 0)
        ),
        "Riesgo Fuente": 100 * WEIGHTS["w2_riesgo_fuente"] * f_riesgo(
            last_record.get('riesgo_fuente_fondos', 'UNKNOWN')
        ),
        "Riesgo Uso": 100 * WEIGHTS["w3_riesgo_uso"] * f_riesgo(
            last_record.get('riesgo_uso_fondos', 'UNKNOWN')
        ),
        "Wallet Status": 100 * WEIGHTS["w4_wallet_status"] * f_wallet_status(
            last_record.get('wallet_status', 'UNKNOWN')
        )
    }
    
    comp_df = pd.DataFrame({
        "Componente": list(components.keys()),
        "Contribución": list(components.values())
    })
    
    # Crear gráfico de barras
    fig = px.bar(
        comp_df, 
        x='Componente', 
        y='Contribución',
        title="⚖️ Desglose de Score (Último Registro)",
        color='Contribución',
        color_continuous_scale='RdYlBu_r',
        text='Contribución'
    )
    
    # Personalizar
    fig.update_traces(
        texttemplate='%{text:.1f}',
        textposition='outside'
    )
    
    fig.update_layout(
        yaxis_title="Puntos sobre 100",
        template="plotly_white",
        title_x=0.5,
        showlegend=False
    )
    
    return fig


def create_contamination_chart(df_cliente: pd.DataFrame) -> go.Figure:
    """
    Crea gráfico de análisis de contaminación.
    
    Args:
        df_cliente: DataFrame del cliente
        
    Returns:
        Figura de Plotly con análisis de contaminación
    """
    if df_cliente.empty:
        fig = go.Figure()
        fig.add_annotation(
            text="Sin datos de contaminación",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
        return fig
    
    # Promedios de contaminación
    cont_data = {
        "Directa (Fuente)": df_cliente['pct_contaminacion_directa_fuente'].mean(),
        "Indirecta (Fuente)": df_cliente['pct_contaminacion_indirecta_fuente'].mean(), 
        "Total (Fuente)": df_cliente['pct_contaminacion_total_fuente'].mean(),
        "Uso de Fondos": df_cliente['pct_contaminacion_uso'].mean()
    }
    
    # Filtrar valores NaN
    cont_data = {k: v for k, v in cont_data.items() if not pd.isna(v)}
    
    if not cont_data:
        fig = go.Figure()
        fig.add_annotation(
            text="No hay datos válidos de contaminación",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
        return fig
    
    cont_df = pd.DataFrame({
        "Métrica": list(cont_data.keys()),
        "Porcentaje": list(cont_data.values())
    })
    
    # Crear gráfico de barras
    fig = px.bar(
        cont_df,
        x='Métrica',
        y='Porcentaje',
        title="🧪 Análisis de Contaminación (%)",
        color='Porcentaje',
        color_continuous_scale='Reds',
        text='Porcentaje'
    )
    
    fig.update_traces(
        texttemplate='%{text:.1f}%',
        textposition='outside'
    )
    
    fig.update_layout(
        yaxis_title="%",
        template="plotly_white", 
        title_x=0.5,
        showlegend=False
    )
    
    return fig


def create_amounts_chart(df_cliente: pd.DataFrame) -> go.Figure:
    """
    Crea gráfico de análisis de montos.
    
    Args:
        df_cliente: DataFrame del cliente
        
    Returns:
        Figura de Plotly con análisis de montos
    """
    if df_cliente.empty:
        fig = go.Figure()
        fig.add_annotation(
            text="Sin datos de montos",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
        return fig
    
    total_fuente = float(df_cliente['monto_fuente_fondos'].sum())
    total_uso = float(df_cliente['monto_uso_fondos'].sum())
    
    montos_df = pd.DataFrame({
        "Tipo": ["Fuente de Fondos", "Uso de Fondos"],
        "Monto Total": [total_fuente, total_uso],
        "Promedio": [
            df_cliente['monto_fuente_fondos'].mean(),
            df_cliente['monto_uso_fondos'].mean()
        ]
    })
    
    # Crear gráfico de barras
    fig = px.bar(
        montos_df,
        x='Tipo',
        y='Monto Total',
        title="💰 Análisis de Montos por Tipo",
        color='Monto Total',
        color_continuous_scale='Greens',
        text='Monto Total'
    )
    
    fig.update_traces(
        texttemplate='%{text:,.0f}',
        textposition='outside'
    )
    
    fig.update_layout(
        yaxis_title="Monto",
        template="plotly_white",
        title_x=0.5,
        showlegend=False
    )
    
    return fig


def create_risk_distribution_pie(df: pd.DataFrame) -> go.Figure:
    """
    Crea gráfico de pie con distribución de riesgo.
    
    Args:
        df: DataFrame completo
        
    Returns:
        Figura de Plotly con distribución de riesgo
    """
    if df.empty:
        fig = go.Figure()
        fig.add_annotation(
            text="Sin datos para distribución",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
        return fig
    
    risk_counts = df['categoria_riesgo'].value_counts()
    
    # Colores para cada categoría
    colors = {
        'BAJO': '#27AE60',    # Verde
        'MEDIO': '#F39C12',   # Naranja  
        'ALTO': '#E74C3C',    # Rojo
        'SIN DATOS': '#95A5A6' # Gris
    }
    
    fig = go.Figure(data=[go.Pie(
        labels=risk_counts.index,
        values=risk_counts.values,
        marker_colors=[colors.get(cat, '#95A5A6') for cat in risk_counts.index],
        textinfo='label+percent+value',
        textposition='auto'
    )])
    
    fig.update_layout(
        title="🎯 Distribución de Riesgo General",
        title_x=0.5,
        template="plotly_white"
    )
    
    return fig


def create_timeline_heatmap(df: pd.DataFrame) -> go.Figure:
    """
    Crea mapa de calor mostrando scores por cliente a lo largo del tiempo.
    
    Args:
        df: DataFrame completo
        
    Returns:
        Figura de Plotly con heatmap temporal
    """
    if df.empty or 'fecha' not in df.columns:
        fig = go.Figure()
        fig.add_annotation(
            text="Sin datos temporales",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
        return fig
    
    # Crear tabla pivote: fechas x clientes con scores promedio
    pivot = df.pivot_table(
        values='score_model_v1',
        index='fecha', 
        columns='cliente',
        aggfunc='mean'
    )
    
    if pivot.empty:
        fig = go.Figure()
        fig.add_annotation(
            text="Sin datos suficientes para heatmap",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
        return fig
    
    # Crear heatmap
    fig = go.Figure(data=go.Heatmap(
        z=pivot.values,
        x=pivot.columns,
        y=pivot.index,
        colorscale='RdYlGn_r',  # Rojo para alto riesgo, Verde para bajo
        zmid=50,  # Punto medio del score
        colorbar=dict(title="Score"),
        hoveronzaps=False,
        text=np.round(pivot.values, 1),
        texttemplate="%{text}",
        textfont={"size": 10}
    ))
    
    fig.update_layout(
        title="📅 Mapa de Calor: Scores por Cliente y Fecha",
        title_x=0.5,
        xaxis_title="Cliente",
        yaxis_title="Fecha",
        template="plotly_white"
    )
    
    return fig


def create_risk_charts(df_cliente: pd.DataFrame, cliente: str) -> Dict[str, go.Figure]:
    """
    Crea conjunto completo de gráficos para un cliente.
    
    Args:
        df_cliente: DataFrame filtrado del cliente
        cliente: Nombre del cliente
        
    Returns:
        Diccionario con todas las figuras
    """
    charts = {}
    
    try:
        # Gráfico de tendencia
        charts['trend'] = create_trend_chart(df_cliente, cliente)
        
        # Desglose de score (último registro)
        if not df_cliente.empty:
            last_record = df_cliente.sort_values('fecha').iloc[-1]
            charts['breakdown'] = create_score_breakdown_chart(last_record)
        else:
            charts['breakdown'] = go.Figure()
        
        # Análisis de contaminación
        charts['contamination'] = create_contamination_chart(df_cliente)
        
        # Análisis de montos
        charts['amounts'] = create_amounts_chart(df_cliente)
        
        logger.info(f"Gráficos creados para cliente: {cliente}")
        
    except Exception as e:
        logger.error(f"Error creando gráficos para {cliente}: {e}")
        # Crear gráficos vacíos en caso de error
        for chart_name in ['trend', 'breakdown', 'contamination', 'amounts']:
            if chart_name not in charts:
                charts[chart_name] = go.Figure()
                charts[chart_name].add_annotation(
                    text=f"Error generando gráfico: {chart_name}",
                    xref="paper", yref="paper",
                    x=0.5, y=0.5, showarrow=False
                )
    
    return charts


def create_general_charts(df: pd.DataFrame) -> Dict[str, go.Figure]:
    """
    Crea gráficos generales para el dashboard principal.
    
    Args:
        df: DataFrame completo
        
    Returns:
        Diccionario con gráficos generales
    """
    charts = {}
    
    try:
        # Distribución de riesgo
        charts['risk_distribution'] = create_risk_distribution_pie(df)
        
        # Mapa de calor temporal
        charts['timeline_heatmap'] = create_timeline_heatmap(df)
        
        # Gráfico de scores promedio por cliente
        if not df.empty and 'cliente' in df.columns:
            client_scores = df.groupby('cliente')['score_model_v1'].mean().reset_index()
            client_scores = client_scores.sort_values('score_model_v1', ascending=True)
            
            fig = px.bar(
                client_scores,
                x='score_model_v1',
                y='cliente',
                orientation='h',
                title="📊 Score Promedio por Cliente",
                color='score_model_v1',
                color_continuous_scale='RdYlGn_r'
            )
            
            fig.update_layout(
                template="plotly_white",
                title_x=0.5,
                xaxis_title="Score Promedio"
            )
            
            charts['client_scores'] = fig
        
        logger.info("Gráficos generales creados")
        
    except Exception as e:
        logger.error(f"Error creando gráficos generales: {e}")
        for chart_name in ['risk_distribution', 'timeline_heatmap', 'client_scores']:
            if chart_name not in charts:
                charts[chart_name] = go.Figure()
    
    return charts


# Funciones auxiliares para componentes específicos

def get_risk_color_discrete_map():
    """Retorna mapeo de colores para categorías de riesgo."""
    return {
        'BAJO': '#27AE60',
        'MEDIO': '#F39C12', 
        'ALTO': '#E74C3C',
        'SIN DATOS': '#95A5A6'
    }


def format_currency(value: float) -> str:
    """Formatea valores monetarios."""
    if pd.isna(value) or value == 0:
        return "$0"
    
    if value >= 1_000_000:
        return f"${value/1_000_000:.1f}M"
    elif value >= 1_000:
        return f"${value/1_000:.1f}K"
    else:
        return f"${value:.0f}"


def format_percentage(value: float) -> str:
    """Formatea porcentajes."""
    if pd.isna(value):
        return "N/A"
    return f"{value:.1f}%"