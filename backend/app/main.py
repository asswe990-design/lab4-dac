from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import config
from .logging_conf import log
from .routers import auth, resources

config.check_config()

app = FastAPI(title="Lab 4 — DAC")
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(auth.router)
app.include_router(resources.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    """Стандартный ответ FastAPI содержит поле input (сырой пароль) — удаляем его."""
    fields, messages = [], []
    for err in exc.errors():
        loc = [str(p) for p in err["loc"] if p != "body"]
        fields.append(".".join(loc))
        msg = err["msg"].removeprefix("Value error, ")
        messages.append(f"{'.'.join(loc)}: {msg}")
    log.info("validation_error", extra={"path": request.url.path, "fields": ",".join(fields)})
    return JSONResponse(status_code=422, content={"detail": "; ".join(messages)})


@app.exception_handler(Exception)
async def internal_error(request: Request, exc: Exception):
    log.error("internal_error", extra={"path": request.url.path, "error": type(exc).__name__})
    return JSONResponse(status_code=500, content={"detail": "внутренняя ошибка сервера"})
