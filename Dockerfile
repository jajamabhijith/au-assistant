# One image for the API and for the daily refresh task (different command).
#   docker build -t au-assistant .
#   docker run -p 8000:8000 --env-file .env au-assistant                     API
#   docker run --env-file .env au-assistant python -m ingest.refresh          (refresh task: see infra/aws)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 APP_ENV=prod
WORKDIR /app

# tesseract only for local OCR; production uses Textract (OCR_PROVIDER=textract)
RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY core core
COPY api api
COPY ingest ingest
COPY db db
COPY config config
COPY admin admin
COPY widget widget
COPY demo demo

RUN useradd --create-home --uid 10001 app && mkdir -p /app/data && chown -R app /app/data
USER app

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s CMD curl -fs http://localhost:8000/health || exit 1
# 2 processes per task (the load test: one process is CPU-bound at ~24 answers/s); ANSWER_THREADS=40 each
CMD ["uvicorn", "api.app:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2", "--proxy-headers", "--forwarded-allow-ips", "*"]