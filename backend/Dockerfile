FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY eyes ./eyes
# Mount a persistent volume at /data: the 7-day baseline lives in this file.
ENV EYES_DB_PATH=/data/eyes.db
CMD ["sh", "-c", "uvicorn eyes.app:app --host 0.0.0.0 --port ${PORT:-8000}"]
