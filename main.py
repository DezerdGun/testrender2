"""Matnchi — сервис разбора текста на FastAPI.

Форма работает без JavaScript: браузер шлёт POST, сервер рендерит страницу заново.
Тот же разбор доступен как JSON через /api/analyze.
"""

from __future__ import annotations

import os
import time
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

from analyzer import analyze

BASE_DIR = Path(__file__).parent
MAX_CHARS = int(os.getenv("MAX_CHARS", "20000"))
STARTED_AT = time.time()

SAMPLE = (
    "Matn tahlili — bu matnni so‘zlarga, gaplarga va abzatslarga ajratib, "
    "ulardan foydali statistika olish demakdir.\n\n"
    "Bu servis matnni ikki yozuvda ham tushunadi va kerak bo‘lsa transliteratsiya qiladi."
)

app = FastAPI(title="Matnchi", description="Разбор текста и транслитерация", version="1.0.0")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


class AnalyzeRequest(BaseModel):
    text: str = Field(default="", max_length=MAX_CHARS)


def render(request: Request, text: str, error: str | None = None) -> HTMLResponse:
    result = analyze(text) if text.strip() else None
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "text": text,
            "result": result,
            "error": error,
            "max_chars": MAX_CHARS,
            "sample": SAMPLE,
        },
    )


@app.get("/", response_class=HTMLResponse)
def index(request: Request) -> HTMLResponse:
    return render(request, "")


@app.post("/", response_class=HTMLResponse)
def index_post(request: Request, text: str = Form(default="")) -> HTMLResponse:
    if len(text) > MAX_CHARS:
        return render(request, text[:MAX_CHARS], f"Текст обрезан до {MAX_CHARS} символов")
    return render(request, text)


@app.post("/api/analyze")
def api_analyze(payload: AnalyzeRequest) -> JSONResponse:
    if not payload.text.strip():
        return JSONResponse({"error": "Текст пустой"}, status_code=400)
    return JSONResponse(analyze(payload.text).as_dict())


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "runtime": "fastapi",
        "uptime": round(time.time() - STARTED_AT),
        "max_chars": MAX_CHARS,
    }


if __name__ == "__main__":
    # Некоторые платформы (deployuz и подобные) генерируют Dockerfile с CMD ["python", "main.py"]
    # и игнорируют startCommand из blueprint. Без этого блока процесс просто завершался бы,
    # и health check упирался бы в ECONNREFUSED.
    import uvicorn

    uvicorn.run(
        app,
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8000")),
    )
