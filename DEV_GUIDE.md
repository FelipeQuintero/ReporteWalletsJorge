# 🔄 GUÍA RÁPIDA DE DESARROLLO

## Para aplicar cambios y verlos en la app:

### Método 1: Usando el script de desarrollo (RECOMENDADO)
```powershell
.\dev_run.ps1
```
Este script automáticamente:
- Detiene procesos Python anteriores
- Limpia el caché de Python
- Reinicia la aplicación

### Método 2: Manual
```powershell
# 1. Detener el servidor (Ctrl+C en la terminal)

# 2. Limpiar caché
Get-Process python* | Stop-Process -Force -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force app\__pycache__ -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force app\config\__pycache__ -ErrorAction SilentlyContinue

# 3. Reiniciar
.\.venv\Scripts\python.exe dash_app.py
```

### En el navegador:
1. **Recarga forzada**: `Ctrl + Shift + R` (o `Ctrl + F5`)
2. O usa modo incógnito: `Ctrl + Shift + N` (Chrome) / `Ctrl + Shift + P` (Firefox)

## Notas importantes:

- El layout ahora se genera como **función** (`create_layout()`) en lugar de variable estática
- Esto evita que Dash cachee el layout entre recargas
- Python 3.14 tiene caché agresivo - siempre limpia `__pycache__` antes de reiniciar
- Los cambios en `dash_app.py` requieren reiniciar el servidor
- Los cambios en módulos importados (`app/*`) también requieren reinicio por el caché

## Workflow típico:

1. Hacer cambios en el código
2. Ejecutar `.\dev_run.ps1`
3. Recargar la página en el navegador (F5 o Ctrl+Shift+R)
4. Verificar cambios

## Solución de problemas:

**Si no ves los cambios:**
- Cierra completamente el navegador y ábrelo de nuevo
- Verifica que no haya múltiples procesos Python corriendo: `Get-Process python*`
- Borra el caché del navegador (Ctrl+Shift+Delete)
- Usa una ventana de incógnito para probar

**Si hay errores de import:**
- Asegúrate de limpiar todos los `__pycache__`
- Reinicia VS Code si es necesario
- Verifica que el entorno virtual esté activado: `.\.venv\Scripts\Activate.ps1`
