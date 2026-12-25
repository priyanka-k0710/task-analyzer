FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY backend/requirements-demo.txt /app/requirements-demo.txt
RUN pip install --no-cache-dir -r /app/requirements-demo.txt \
    && useradd -m appuser
COPY backend /app/backend
COPY frontend /app/frontend
USER appuser
WORKDIR /app/backend
CMD ["sh", "-c", "exec gunicorn demo_wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers 1 --threads 2 --timeout 30"]
