from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import CORS_ORIGINS, STORAGE_DIR
from app.routes.materials import router as materials_router
from app.routes.projects import router as projects_router

app = FastAPI(
    title="AI-Based Exterior House Renovation & Cost Estimation API",
    version="0.1.0",
    description="MVP API for exterior house renovation planning, masked material preview, and cost estimation.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/storage", StaticFiles(directory=str(STORAGE_DIR)), name="storage")

app.include_router(projects_router)
app.include_router(materials_router)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "exterior-renovation-api"}
