FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    MPLCONFIGDIR=/tmp/matplotlib \
    MALLOC_ARENA_MAX=2 \
    TERRASCOPE_ENV=production \
    TERRASCOPE_CACHE_DIR=/var/cache/terrascope \
    PORT=8080

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY pyproject.toml .
COPY src src
RUN pip install --no-cache-dir --no-deps .

RUN useradd --create-home app \
    && install -d -o app "$TERRASCOPE_CACHE_DIR"
USER app

EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
    CMD ["python", "-c", "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/health', timeout=4)"]

# The request limit and the unit budget are counted in memory, so there is one worker process.
CMD ["sh", "-c", "exec gunicorn --workers 1 --threads 8 --timeout 180 --bind 0.0.0.0:$PORT terrascope.wsgi:app"]
