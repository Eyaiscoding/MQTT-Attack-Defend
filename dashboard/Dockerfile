FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY dashboard/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt \
    && mkdir /data \
    && chown 1883:1883 /data
COPY dashboard /app/dashboard
USER 1883:1883
CMD ["python", "-m", "dashboard.server"]
