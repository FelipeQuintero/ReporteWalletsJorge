# Script de desarrollo para reiniciar la aplicación fácilmente
# Uso: .\dev_run.ps1

Write-Host "`n🔄 Deteniendo procesos de Python..." -ForegroundColor Yellow
Get-Process python* -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 1

Write-Host "🧹 Limpiando caché de Python..." -ForegroundColor Yellow
Remove-Item -Recurse -Force app\__pycache__ -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force app\config\__pycache__ -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force __pycache__ -ErrorAction SilentlyContinue

Write-Host "🚀 Iniciando aplicación...`n" -ForegroundColor Green
.\.venv\Scripts\python.exe dash_app.py
