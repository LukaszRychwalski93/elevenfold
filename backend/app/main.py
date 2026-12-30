"""Punkt startowy backendu Elevenfold (FastAPI).

Uruchomienie (w folderze backend):
    .venv/bin/uvicorn app.main:app --reload
Dokumentacja API generowana automatycznie: http://127.0.0.1:8000/docs
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import dictionary_routes, optimization_routes, player_routes, rating_routes, squad_routes
from app.core import config
from app.database.connection import DatabaseNotFoundError

app = FastAPI(
    title="Elevenfold API",
    description="API aplikacji wspomagającej decyzje transferowe i taktyczne.",
    version="0.1.0",
)

# Frontend (Vite) działa pod innym adresem – pozwalamy mu odczytywać dane z API
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.FRONTEND_ORIGINS,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

app.include_router(dictionary_routes.router)
app.include_router(player_routes.router)
app.include_router(rating_routes.router)
app.include_router(squad_routes.router)
app.include_router(optimization_routes.router)


@app.exception_handler(DatabaseNotFoundError)
def database_not_found(request: Request, error: DatabaseNotFoundError):
    """Czytelny komunikat zamiast błędu 500, gdy baza nie została jeszcze zbudowana."""
    return JSONResponse(status_code=503, content={"detail": str(error)})


@app.get("/api/health", tags=["System"], summary="Czy serwer działa")
def health():
    return {"status": "ok"}
