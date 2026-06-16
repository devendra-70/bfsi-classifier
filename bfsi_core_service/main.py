# main.py

import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.settings import settings
from api.routes_ingest import router as ingest_router
from api.routes_admin import router as admin_router
from pipeline.worker import ai_processing_loop
from core.database import engine
from models.domain import Base

# Import the UI mounting function
from ui.app import mount_gradio_app

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manages the application lifecycle.
    Auto-creates database tables and spawns the AI worker.
    """
    logger.info("Starting BFSI Core Service...")

    # 1. Auto-create database tables (For MVP/Local Testing)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables verified/created.")

    # 2. Spawn the isolated background task
    worker_task = asyncio.create_task(ai_processing_loop())

    yield

    # Graceful shutdown
    logger.info("Shutting down worker...")
    worker_task.cancel()
    try:
        await worker_task
    except asyncio.CancelledError:
        pass


# Initialize the API Gateway
app = FastAPI(
    title="BFSI Classification API",
    version="1.0.0",
    lifespan=lifespan
)

# Secure Cross-Origin Resource Sharing
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API Boundaries (Must happen BEFORE Gradio)
app.include_router(ingest_router)
app.include_router(admin_router)

# Mount the Gradio app onto FastAPI
app = mount_gradio_app(app)