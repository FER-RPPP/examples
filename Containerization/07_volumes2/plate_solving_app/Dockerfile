FROM python:3.12-slim

WORKDIR /app

ENV GAIA_QUERY_RETRIES=5 \
    GAIA_RETRY_DELAY_SECONDS=10

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY solve.py .

ENTRYPOINT ["python", "solve.py"]
