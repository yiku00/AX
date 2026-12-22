import asyncio
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from fastapi import APIRouter, HTTPException
from pydantic import ValidationError

from weather_schema import InterpretRequest, WeatherResult
from weather_prompt import SYSTEM_PROMPT

router = APIRouter()
MODEL = os.getenv("OLLAMA_MODEL", "phi4-mini:3.8b")


def ask_ollama(messages):
    body = json.dumps({
        "model": MODEL,
        "messages": messages,
        "stream": False,
        "format": WeatherResult.model_json_schema(),
        "options": {"temperature": 0},
    }).encode("utf-8")
    request = Request(
        "http://127.0.0.1:11434/api/chat", data=body,
        headers={"Content-Type": "application/json"}, method="POST",
    )
    with urlopen(request, timeout=30) as response:
        return json.load(response)["message"]["content"]

@router.post("/api/interpret", response_model=WeatherResult)
async def interpret(payload: InterpretRequest):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": payload.message},
    ]
    for attempt in range(2):
        try:
            raw = await asyncio.to_thread(ask_ollama, messages)
        except HTTPError as exc:
            raise HTTPException(502, f"Ollama HTTP {exc.code}") from exc
        except TimeoutError as exc:
            raise HTTPException(504, "Ollama 응답 시간 초과") from exc
        except URLError as exc:
            if isinstance(exc.reason, TimeoutError):
                raise HTTPException(504, "Ollama 응답 시간 초과") from exc
            raise HTTPException(503, "Ollama에 연결할 수 없습니다.") from exc
        except (ValueError, KeyError, TypeError) as exc:
            raise HTTPException(502, "Ollama 응답 형식 오류") from exc

        try:
            return WeatherResult.model_validate_json(raw, strict=True)
        except (ValidationError, TypeError) as exc:
            if attempt == 1:
                raise HTTPException(502, "모델 출력 검증 실패") from exc
            messages += [
                {"role": "assistant", "content": str(raw)},
                {"role": "user", "content": (
                    "원래 요청을 필드 규칙에 맞는 JSON 하나로 다시 변환하세요."
                )},
            ]
