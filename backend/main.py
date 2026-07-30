"""
Main Entry Point for TruthLens AI FastAPI Backend.
"""

import os
import sys
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

from routes.health_routes import router as health_router
from routes.predict_routes import router as predict_router
from routes.auth_routes import router as auth_router
from services.db_service import init_db
from model.train import train_and_select_best_model


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("[Startup] Initializing SQLite database...")
    init_db()

    saved_models_dir = os.path.join(BASE_DIR, "saved_models")
    model_path = os.path.join(saved_models_dir, "fake_news_model.joblib")
    vectorizer_path = os.path.join(saved_models_dir, "tfidf_vectorizer.joblib")

    if not (os.path.exists(model_path) and os.path.exists(vectorizer_path)):
        print("[Startup] Trained model files missing. Executing auto-training pipeline...")
        try:
            train_and_select_best_model()
        except Exception as err:
            print(f"[Startup] Warning during auto-training: {err}")
    else:
        print("[Startup] Found pre-trained ML model and vectorizer assets.")

    yield


app = FastAPI(
    title="TruthLens AI - Intelligent Fake News Detection API",
    description="Multi-Modal Machine Learning & NLP API for news veracity classification, OCR, PDF extraction, URL scraping, and fact-checking.",
    version="2.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "message": "Internal Server Error",
            "detail": str(exc)
        }
    )

app.include_router(health_router)
app.include_router(auth_router)
app.include_router(predict_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
