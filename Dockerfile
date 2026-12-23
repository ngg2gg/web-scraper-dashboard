FROM node:22-alpine AS ui
WORKDIR /ui
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ .
RUN npm run build

FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m pilot

FROM base AS worker
RUN apt-get update && apt-get install -y --no-install-recommends chromium && rm -rf /var/lib/apt/lists/*
ENV CHROMIUM_PATH=/usr/bin/chromium
COPY backend/ .
USER pilot
CMD ["celery","-A","app.tasks:celery","worker","-l","INFO","--concurrency=2"]

FROM base AS web
COPY backend/ .
COPY --from=ui /ui/dist ./public
USER pilot
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8180"]
