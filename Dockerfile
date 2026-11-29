FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 AUDITFORGE_DATA=/data/fabieworks.zip AUDITFORGE_STATE=/app/private
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home --uid 10001 auditforge && mkdir -p /app/private /data && chown -R auditforge:auditforge /app/private
COPY app.py engine.py intelligence.py integrations.py retrieval.py investigation.py product.py reports.py process_scans.py continuous.py workflow.py monitor.py synthetic_demo.py public_judge.py ./
COPY static ./static
USER auditforge
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
