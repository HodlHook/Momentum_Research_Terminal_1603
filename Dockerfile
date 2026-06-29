FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src
RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir .

COPY hl-screener/hl_strength.py ./hl-screener/hl_strength.py
COPY hl-screener/hl_out ./hl-screener/hl_out
COPY reports/ui_live ./reports/ui_live
COPY reports/massive_binance ./reports/massive_binance

# A Render disk mounted at /app/data hides image contents at that path. Keep a
# compact seed beside it and copy it onto an empty disk on first boot.
COPY data/candles ./seed-data/candles
COPY data/raw ./seed-data/raw
COPY data/funding ./seed-data/funding
COPY data/binance_futures ./seed-data/binance_futures

COPY docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

EXPOSE 10000

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.getenv('PORT', '10000') + '/healthz', timeout=3)"

ENTRYPOINT ["docker-entrypoint.sh"]
