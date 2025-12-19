from app.data_processor import procesar_datos
from pdf_generator import generate_pdf_report
from app.config.settings import DATA_DIR, REPORTS_DIR
from pathlib import Path

def run_analysis():
    cliente = "Integral Arquitectura y Desarrollo SAS"
    data_path = DATA_DIR / "Wallets Monitoring Global Ledger.xlsx"

    df = procesar_datos(data_path)  # ← usa la nueva función robusta

    print(f"✅ Datos cargados correctamente ({len(df)} filas). Generando reporte...")

    pdf_bytes = generate_pdf_report(cliente, df)
    output_file = REPORTS_DIR / "Reporte_Compliance.pdf"

    with open(output_file, "wb") as f:
        f.write(pdf_bytes)

    print(f"📄 Reporte PDF guardado en: {output_file}")
