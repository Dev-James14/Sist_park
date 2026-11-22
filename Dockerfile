# Imagen de PRODUCCIÓN: API (Python) + frontend (React compilado) en un solo contenedor.
# Se construye desde la RAÍZ del proyecto:   docker build -t pleyling-park .

# ---------- Etapa 1: compilar el frontend ----------
FROM node:22-alpine AS frontend
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json* ./
RUN npm install --no-audit --no-fund
COPY frontend/ ./
# El frontend llamará a la API en la misma dirección, bajo /api
ARG VITE_API_URL=/api
ENV VITE_API_URL=$VITE_API_URL
RUN npm run build

# ---------- Etapa 2: API + frontend ya compilado ----------
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY --from=frontend /web/dist ./static
ENV STATIC_DIR=/srv/static
RUN useradd --create-home appuser
USER appuser
EXPOSE 8000
# Render (y otros) indican el puerto en la variable PORT
CMD ["sh", "-c", "uvicorn app.web:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
