FROM python:3.14-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app/backend DATABASE_PATH=/data/profiler.sqlite
WORKDIR /app
COPY requirements.lock ./
RUN pip install --no-cache-dir -r requirements.lock && useradd --create-home --uid 10001 profiler && mkdir /data && chown profiler:profiler /data
COPY backend/profiler ./backend/profiler
USER profiler
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=10s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"
CMD ["uvicorn", "profiler.api:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
