from fastapi import FastAPI
from app.config import settings
from app.database import engine, Base
from app.api.routes import router
from app.api.auth_routes import router as auth_router

from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.APP_NAME,
    description="AI-Powered UAE Visa Image Validation & Auto-Correction System",
    version="0.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",      # local Vite dev server
        "http://localhost:3000",      # alternative local port
        "https://uae-visa-validator.vercel.app", # Vercel production domain
        "https://uae-visa-validator-damewan-barehs-projects.vercel.app", # Vercel aliased domain
    ],
    allow_origin_regex="https://.*\\.vercel\\.app",  # regex match for all Vercel preview & production deployments
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

app.include_router(auth_router)
app.include_router(router)

@app.get("/health")
def health_check():
    return {"status": "ok"}
