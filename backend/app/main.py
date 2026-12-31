"""Application entry point: creates the FastAPI app and attaches its routes."""

from fastapi import FastAPI

from app.api.health import router as health_router

app = FastAPI(title="AI CV Builder & Optimizer", version="0.1.0")
app.include_router(health_router)
