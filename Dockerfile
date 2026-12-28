FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

RUN useradd --create-home --uid 10001 appuser

# Install dependencies before copying the code to keep this layer cached.
COPY requirements.txt .
RUN pip install --upgrade pip==26.3.1 && pip install -r requirements.txt

COPY app/ app/
COPY model/ model/


# Used by the CI pipeline to run the tests, never deployed.
FROM base AS test
COPY requirements-dev.txt pytest.ini ./
RUN pip install -r requirements-dev.txt
COPY tests/ tests/
RUN mkdir reports && chown appuser:appuser reports
USER appuser
CMD ["pytest", "-p", "no:cacheprovider", "--junitxml=reports/junit.xml"]


FROM base AS runtime
USER appuser
EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=2)"

# One worker only: prometheus_client keeps metrics per process.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
