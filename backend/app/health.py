from fastapi import APIRouter, Response
from sqlalchemy import text

from app.db import engine

router = APIRouter()


# ALB·ASG 교체 판단용. DB가 잠깐 흔들려도 인스턴스를 통째로 교체하지 않도록 DB를 보지 않는다
@router.get("/healthz")
def healthz():
    return {"status": "ok"}


# 트래픽 수신 가능 여부. DB 연결까지 확인한다
@router.get("/readyz")
async def readyz(response: Response):
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return {"db": "ok"}
    except Exception:
        response.status_code = 503
        return {"db": "unavailable"}
