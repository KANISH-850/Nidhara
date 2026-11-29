# Stage 1: Build React PWA
FROM node:22-alpine AS frontend-builder
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm install
COPY frontend/ .
RUN npm run build

# Stage 2: Self-contained Judge Image (Nginx + FastAPI + PostgreSQL + Tesseract OCR)
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_ENV=production

RUN apt-get update && apt-get install -y --no-install-recommends \
    nginx \
    postgresql \
    postgresql-contrib \
    tesseract-ocr \
    tesseract-ocr-tam \
    tesseract-ocr-hin \
    libgl1 \
    libglib2.0-0 \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app/backend
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ .

COPY --from=frontend-builder /app/frontend/dist /usr/share/nginx/html
COPY deploy/nginx-standalone.conf /etc/nginx/conf.d/default.conf
RUN rm -f /etc/nginx/sites-enabled/default

COPY deploy/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh && mkdir -p /data /var/run/postgresql && chown -R postgres:postgres /var/run/postgresql

EXPOSE 8080

HEALTHCHECK --interval=10s --timeout=5s --retries=5 \
    CMD curl -f http://localhost:8080/api/ready || exit 1

ENTRYPOINT ["/entrypoint.sh"]
