# infra_poc

AWS 인프라 학습용으로 배포할 앱: 도장 찍는 공동 그림판.
200×200 캔버스에 여러 픽셀로 된 도장을 찍으면 모든 접속자 화면에 실시간으로 반영된다.

- `backend/` — FastAPI, Alembic, PostgreSQL
- `frontend/` — React SPA (Vite). AWS에서는 S3 + CloudFront로 배포하고 `/api`, `/ws`만 ALB로 보낸다

## 로컬 실행

```sh
docker compose up -d --build      # db → migrate → api (localhost:8000)
cd frontend && npm install && npm run dev   # localhost:5173, /api·/ws는 8000으로 프록시
```

## API

| | |
|---|---|
| `GET /api/canvas` | 전체 픽셀 색 (행 우선 순서) |
| `GET /api/shapes` | 도장 모양별 픽셀 오프셋 |
| `POST /api/stamps` | `{nickname, shape, x, y, color, text?}` 도장 찍기. deadlock이면 409 |
| `WS /ws` | `{color, pixels: [[x, y], ...]}` 변경분 수신 |
| `GET /healthz`, `GET /readyz` | 프로세스 생존 / DB 연결 확인 |

## 실습 출발점으로 일부러 남겨 둔 문제

- 도장의 픽셀을 그리는 순서대로 한 행씩 `UPDATE`한다. 겹치는 도장이 동시에 찍히면 deadlock이 난다 (로그의 `"msg": "deadlock"`으로 집계).
- WebSocket 접속자 목록이 프로세스 메모리에 있다. 워커나 인스턴스가 2개 이상이면 전달이 누락된다.
- 캔버스 전체를 JSON 배열로 보낸다.

## 확인

```sh
docker compose exec api python -m app.shapes   # 도장 좌표 계산 자체 검사
```
