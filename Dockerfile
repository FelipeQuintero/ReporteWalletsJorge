FROM python:3.11-slim

WORKDIR /app

# Instalar dependencias
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código
COPY . .

# Puerto definido también en [`app.config.settings.DEFAULT_PORT`](app/config/settings.py)
ENV PORT=8055
EXPOSE 8055

# Ejecutar app Dash con Gunicorn
CMD gunicorn dash_app:server --bind 0.0.0.0:$PORT --workers 2 --timeout 120