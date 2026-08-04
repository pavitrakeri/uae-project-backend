from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.config import settings
from app.database import engine, Base
from app.api.routes import router
from app.api.auth_routes import router as auth_router

from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
import traceback

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Click2Secure — Visa Image Validator",
    description=(
        "## AI-Powered ICAO Compliance Engine\n\n"
        "Automates UAE visa photo validation using a 9-layer AI pipeline — "
        "covering face detection, background analysis, ICAO standards, and GPT-4o Vision.\n\n"
        "### Key Features\n"
        "- **Photo Validation** — 9 strict ICAO compliance checks\n"
        "- **Passport OCR** — English & Arabic data extraction via GPT-4o\n"
        "- **Webhook Delivery** — Signed (HMAC-SHA256) results pushed to your CRM\n"
        "- **Auto-Correction** — AI automatically fixes fixable issues\n"
        "- **Batch Upload** — Process multiple documents concurrently"
    ),
    version="1.0.0",
    contact={
        "name": "Click2Secure Support",
        "email": "support@click2secure.com",
    },
    license_info={
        "name": "Proprietary",
    },
    openapi_tags=[
        {"name": "Images",    "description": "Upload and process visa photos."},
        {"name": "Jobs",      "description": "Retrieve and manage validation jobs."},
        {"name": "Analytics", "description": "Aggregate statistics across all submissions."},
        {"name": "Auth",      "description": "User registration and login."},
    ]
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

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    traceback.print_exc()
    origin = request.headers.get("origin", "*")
    headers = {}
    if "vercel.app" in origin or "localhost" in origin:
        headers["Access-Control-Allow-Origin"] = origin
        headers["Access-Control-Allow-Credentials"] = "true"
    return JSONResponse(
        status_code=500,
        content={"detail": f"Server Error: {str(exc)}"},
        headers=headers
    )

os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

from app.api.batch_routes import router as batch_router

app.include_router(auth_router)
app.include_router(router)
app.include_router(batch_router)

@app.get("/health")
def health_check():
    return {"status": "ok"}

