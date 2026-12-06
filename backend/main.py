from fastapi import FastAPI

from infrastructure.database.connections.session import database_lifespan
from modules.health.routers import router as health_router

app = FastAPI(title="Кинозал API", version="0.1.0", lifespan=database_lifespan)
app.include_router(health_router, prefix="/api/v1")
