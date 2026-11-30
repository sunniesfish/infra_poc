import asyncio
import logging
import time
import uuid
from contextlib import asynccontextmanager
from typing import Literal, Self

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import insert, select, update
from sqlalchemy.exc import DBAPIError

from app.db import Session, engine
from app.health import router as health_router
from app.log import setup_logging
from app.models import Pixel, Stamp
from app.shapes import CANVAS_SIZE, COLOR_COUNT, GLYPHS, MAX_TEXT_LENGTH, SHAPES, stamp_pixels

DEADLOCK_SQLSTATE = "40P01"

setup_logging()
logger = logging.getLogger("app")


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()


app = FastAPI(lifespan=lifespan)
app.include_router(health_router)


@app.middleware("http")
async def access_log(request: Request, call_next):
    request_id = (
        request.headers.get("x-request-id")
        or request.headers.get("x-amzn-trace-id")
        or uuid.uuid4().hex
    )
    started = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        response.headers["x-request-id"] = request_id
        return response
    finally:
        logger.info(
            "request",
            extra={
                "fields": {
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status": status,
                    "duration_ms": round((time.perf_counter() - started) * 1000, 1),
                }
            },
        )


# ponytail: 접속자 목록이 프로세스 메모리에 있어 워커·인스턴스가 2개 이상이면 전달이 누락된다. 그때 LISTEN/NOTIFY로 교체
sockets: set[WebSocket] = set()


async def broadcast(message: dict) -> None:
    receivers = list(sockets)
    results = await asyncio.gather(
        *(socket.send_json(message) for socket in receivers), return_exceptions=True
    )
    for socket, result in zip(receivers, results):
        if isinstance(result, Exception):
            sockets.discard(socket)


@app.websocket("/ws")
async def canvas_socket(socket: WebSocket):
    await socket.accept()
    sockets.add(socket)
    try:
        while True:
            await socket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        sockets.discard(socket)


class StampIn(BaseModel):
    nickname: str = Field(min_length=1, max_length=20)
    shape: Literal["text", *SHAPES]
    text: str | None = Field(default=None, min_length=1, max_length=MAX_TEXT_LENGTH)
    x: int = Field(ge=-CANVAS_SIZE, lt=CANVAS_SIZE)
    y: int = Field(ge=-CANVAS_SIZE, lt=CANVAS_SIZE)
    color: int = Field(ge=0, lt=COLOR_COUNT)

    @model_validator(mode="after")
    def check_text(self) -> Self:
        if self.shape == "text":
            self.text = (self.text or "").upper()
            if not self.text or not set(self.text) <= set(GLYPHS):
                raise ValueError("text는 영문·숫자·공백만 쓸 수 있다")
        else:
            self.text = None
        return self


@app.get("/api/shapes")
def list_shapes():
    return SHAPES


@app.get("/api/canvas")
async def get_canvas():
    async with Session() as session:
        colors = await session.scalars(select(Pixel.color).order_by(Pixel.y, Pixel.x))
        return {"size": CANVAS_SIZE, "colors": colors.all()}


@app.post("/api/stamps", status_code=201)
async def create_stamp(body: StampIn):
    pixels = stamp_pixels(body.shape, body.x, body.y, body.text)
    if not pixels:
        raise HTTPException(422, "도장이 캔버스 밖에 있다")

    try:
        async with Session() as session, session.begin():
            stamp_id = await session.scalar(insert(Stamp).values(**body.model_dump()).returning(Stamp.id))
            # 실습 출발점: 그리는 순서대로 한 행씩 갱신한다. 겹치는 도장끼리 잠금 순서가 엇갈려 deadlock이 난다
            for pixel_x, pixel_y in pixels:
                await session.execute(
                    update(Pixel)
                    .where(Pixel.x == pixel_x, Pixel.y == pixel_y)
                    .values(color=body.color, stamp_id=stamp_id)
                )
    except DBAPIError as error:
        if getattr(error.orig, "sqlstate", None) == DEADLOCK_SQLSTATE:
            logger.warning("deadlock", extra={"fields": {"shape": body.shape, "x": body.x, "y": body.y}})
            raise HTTPException(409, "deadlock") from error
        raise

    await broadcast({"color": body.color, "pixels": pixels})
    return {"id": stamp_id, "pixels": len(pixels)}
