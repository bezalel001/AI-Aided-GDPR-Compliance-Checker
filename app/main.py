from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.analysis_runs import router as analysis_runs_router
from app.api.routes.evidence_chunks import router as evidence_chunks_router
from app.api.routes.evidence_documents import router as evidence_documents_router
from app.api.routes.health import router as health_router
from app.api.routes.judgments import router as judgments_router
from app.api.routes.requirements import router as requirements_router
from app.api.routes.retrieval import router as retrieval_router
from app.core.config import settings
from app.db.session import init_db


def create_lifespan(init_database: bool):
    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        if init_database:
            init_db()
        yield

    return lifespan


def create_app(*, init_database: bool = True) -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Backend API for local GDPR transparency evidence checking.",
        lifespan=create_lifespan(init_database),
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router, prefix=settings.api_prefix)
    app.include_router(requirements_router, prefix=settings.api_prefix)
    app.include_router(evidence_documents_router, prefix=settings.api_prefix)
    app.include_router(evidence_chunks_router, prefix=settings.api_prefix)
    app.include_router(retrieval_router, prefix=settings.api_prefix)
    app.include_router(judgments_router, prefix=settings.api_prefix)
    app.include_router(analysis_runs_router, prefix=settings.api_prefix)
    return app


app = create_app()


def run() -> None:
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
