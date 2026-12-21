FROM debian:bookworm-slim AS verify
WORKDIR /build

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml main.py ./
COPY src ./src
COPY dataset ./dataset

RUN python3 main.py --verify

FROM debian:bookworm-slim AS final
WORKDIR /app

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    SEARCH_ENVIRONMENT=Production \
    SEARCH_MODE=web \
    SEARCH_HOST=0.0.0.0 \
    SEARCH_PORT=8080

RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 python3-tk fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 appuser

COPY --from=verify --chown=appuser:appuser /build/main.py ./main.py
COPY --from=verify --chown=appuser:appuser /build/pyproject.toml ./pyproject.toml
COPY --from=verify --chown=appuser:appuser /build/src ./src
COPY --from=verify --chown=appuser:appuser /build/dataset ./dataset

USER appuser
EXPOSE 8080

HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
  CMD python3 -c "import urllib.request, json, sys; data = json.loads(urllib.request.urlopen('http://127.0.0.1:8080/api/health', timeout=2).read()); sys.exit(0 if data.get('indexed') else 1)"

ENTRYPOINT ["python3", "main.py"]
CMD ["--mode", "web", "--host", "0.0.0.0", "--port", "8080"]
