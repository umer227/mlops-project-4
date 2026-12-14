# Fraud detection API: FastAPI + Random Forest model exported from the MLflow Model Registry
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 MODEL_DIR=/app/model
WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt && useradd --uid 10001 --no-create-home appuser

COPY app/ app/
# model.joblib + metadata.json, written by src/export_model.py (models:/fraud-detection-rf@champion)
COPY model/ model/

USER 10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=20s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--no-access-log"]
