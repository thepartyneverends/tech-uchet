import sys
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from starlette.middleware.sessions import SessionMiddleware

# При запуске файла из PyCharm добавляем корень проекта для импорта app.
if __name__ == "__main__" and not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import API_TITLE, API_DESCRIPTION, API_VERSION, API_V1_PREFIX, HOST, PORT, RELOAD
from app.api.routers import auth, sites, cabinets, devices, signals, ethernet, events
from app.config import LOCAL, SESSION_SECRET
from app.core.database import initialize, connect


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Создание таблиц и начальных данных перед обработкой запросов
    await run_in_threadpool(initialize)
    yield


app = FastAPI(
    title=API_TITLE, description=API_DESCRIPTION, version=API_VERSION,
    lifespan=lifespan, openapi_url="/openapi.json" if LOCAL else None
)

# Сессия пользователя после входа
app.add_middleware(
    SessionMiddleware, secret_key=SESSION_SECRET, session_cookie="tech_session",
    same_site="strict", https_only=not LOCAL, max_age=28800
)

# Подключение роутеров API
app.include_router(auth.router, prefix=API_V1_PREFIX)
app.include_router(sites.router, prefix=API_V1_PREFIX)
app.include_router(cabinets.router, prefix=API_V1_PREFIX)
app.include_router(devices.router, prefix=API_V1_PREFIX)
app.include_router(signals.router, prefix=API_V1_PREFIX)
app.include_router(ethernet.router, prefix=API_V1_PREFIX)
app.include_router(events.router, prefix=API_V1_PREFIX)

# Статические файлы (CSS, JS, страницы)
static_dir = Path(__file__).parent / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
    app.mount("/pages", StaticFiles(directory=str(static_dir / "pages")), name="pages")


@app.get("/", response_class=FileResponse, include_in_schema=False)
async def root(request: Request):
    # Ссылки из предыдущей версии курсовой
    for key, page in {
        "d": "device",
        "c": "cabinet",
        "s": "site",
        "list": "registry",
        "log": "events",
    }.items():
        value = request.query_params.get(key)
        if value and value.isdecimal():
            return RedirectResponse(f"/pages/{page}.html?id={value}")
    return FileResponse(static_dir / "pages" / "index.html")


@app.get("/health", include_in_schema=False)
async def health_check():
    return {"status": "ok", "service": API_TITLE}


@app.get("/healthz", include_in_schema=False)
def database_health_check():
    with connect() as connection:
        connection.execute("SELECT 1")
    return {"status": "ok", "service": API_TITLE}


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=HOST,
        port=PORT,
        reload=RELOAD,
        reload_dirs=[str(static_dir.parent)] if RELOAD else None,
        log_level="info"
    )
