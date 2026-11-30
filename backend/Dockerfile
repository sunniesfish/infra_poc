# syntax=docker/dockerfile:1
FROM python:3.13-slim AS build
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN useradd --system --uid 10001 app
WORKDIR /app
COPY --from=build /install /usr/local
COPY . .
USER app
EXPOSE 8000
# 워커는 1개: WebSocket 전달이 프로세스 메모리 안에서만 이뤄져서, 늘리려면 LISTEN/NOTIFY가 먼저 필요하다
# keep-alive 65초는 ALB 유휴 타임아웃(60초)보다 길게 잡은 값
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", \
     "--workers", "1", "--timeout-keep-alive", "65", "--timeout-graceful-shutdown", "25"]
