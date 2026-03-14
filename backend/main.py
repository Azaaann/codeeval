import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.routers import auth, prs, reviews, annotations, dataset

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

app = FastAPI(title="CodeEval", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/v1")
app.include_router(prs.router, prefix="/api/v1")
app.include_router(reviews.router, prefix="/api/v1")
app.include_router(annotations.router, prefix="/api/v1")
app.include_router(dataset.router, prefix="/api/v1")


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok"}
