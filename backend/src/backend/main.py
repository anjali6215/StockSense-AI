from fastapi import FastAPI

from backend.core.config import settings


app = FastAPI(
    title=settings.APP_NAME,
    description="Product Expiry and Demand Intelligence System",
    version=settings.APP_VERSION
)


@app.get("/")
def root():
    return {
        "message": f"Welcome to {settings.APP_NAME}"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }