# Aktenlage app: API, agent, OCR and the web screens in one image. Models run in their own containers (compose.yaml).
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-deu poppler-utils \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /usr/local/bin/uv
WORKDIR /srv/aktenlage-api
COPY aktenlage-api/pyproject.toml aktenlage-api/uv.lock* ./
RUN uv sync --no-install-project --python /usr/local/bin/python3
COPY aktenlage-api/aktenlage ./aktenlage
COPY aktenlage-web /srv/aktenlage-web
ENV AKTENLAGE_TARGET=local AKTENLAGE_WORK=/data/work AKTENLAGE_CORPUS=/data/corpus AKTENLAGE_KMS_KEY=/keys/master.key
EXPOSE 8787
CMD ["uv", "run", "--no-sync", "uvicorn", "aktenlage.api:app", "--host", "0.0.0.0", "--port", "8787"]
