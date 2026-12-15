from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import Base, engine
from app.routers.auth import router as auth_router
from app.routers.alerts import router as alerts_router
from app.routers.assets import router as assets_router
from app.routers.dashboard import router as dashboard_router
from app.routers.readings import router as readings_router
from app.routers.scores import router as scores_router
from app.routers.users import router as users_router
from app.routers.work_orders import router as work_orders_router


settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth_router)
app.include_router(alerts_router)
app.include_router(assets_router)
app.include_router(dashboard_router)
app.include_router(readings_router)
app.include_router(scores_router)
app.include_router(users_router)
app.include_router(work_orders_router)


@app.on_event("startup")
def create_tables() -> None:
    # Migrations are the production setup path. create_all keeps local start.bat simple.
    Base.metadata.create_all(bind=engine)


def error_response(status_code: int, code: str, message: str, details: object = None) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message, "details": details}},
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    details = []
    for error in exc.errors():
        details.append(
            {
                "type": error.get("type"),
                "loc": [str(part) for part in error.get("loc", ())],
                "msg": str(error.get("msg")),
                "input": error.get("input"),
            }
        )
    return error_response(
        422,
        "VALIDATION_ERROR",
        "The request contains invalid fields.",
        details,
    )


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    codes = {
        400: "BAD_REQUEST",
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        409: "CONFLICT",
    }
    code = codes.get(exc.status_code, "HTTP_ERROR")
    return error_response(exc.status_code, code, str(exc.detail))


@app.get("/")
def root() -> dict:
    return {"name": settings.app_name, "status": "running"}


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "database": "connected"}
