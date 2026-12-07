from fastapi import FastAPI

from infrastructure.api_errors import error_responses, register_error_handlers
from infrastructure.database.connections.session import database_lifespan
from modules.auth.routers import router as auth_router
from modules.comments.routers import router as comments_router
from modules.health.routers import router as health_router
from modules.movies.routers import router as movies_router

app = FastAPI(
    title="Кинозал API",
    version="0.1.0",
    description=(
        "Учебный API каталога и комментариев. "
        "Для защищённых операций передайте access_token как Bearer-токен."
    ),
    lifespan=database_lifespan,
    responses=error_responses(500),
)
register_error_handlers(app)
app.include_router(health_router, prefix="/api/v1")
app.include_router(movies_router, prefix="/api/v1")
app.include_router(comments_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
