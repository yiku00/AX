import asyncio

from fastapi import FastAPI
from pydantic import BaseModel, Field
from weather_api import router

app = FastAPI(title="1주차 언리얼 연동 실습")
app.include_router(router)

class EchoRequest(BaseModel):
    message: str = Field(min_length=1, max_length=100)


class EchoResponse(BaseModel):
    reply: str


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/echo", response_model=EchoResponse)
async def echo(payload: EchoRequest) -> EchoResponse:
    await asyncio.sleep(5)
    return EchoResponse(reply=f"서버 수신: {payload.message}")
