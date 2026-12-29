FROM python:3.12-alpine
RUN apk upgrade --no-cache
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DB=/data/studio.db
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && mkdir /data && chown 10001:10001 /data
COPY failure_demo.py dispatch.py app.py worker.py store.py watcher.py ./
COPY web web
USER 10001:10001
CMD ["python","app.py"]
