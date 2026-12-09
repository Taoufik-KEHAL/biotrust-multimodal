"""Point d'entrée FastAPI : montage des routes."""

from fastapi import FastAPI

from app.api.routes_access import router as access_router
from app.api.routes_audit import router as audit_router
from app.api.routes_auth import router as auth_router
from app.api.routes_enrollment import router as enrollment_router
from app.storage.db import init_db

app = FastAPI(
    title="biotrust-multimodal",
    description="Accès biométrique multimodal (visage + voix) — laboratoire pharmaceutique",
    version="0.1.0",
)

# Initialisation de la base de données au démarrage
init_db()

app.include_router(auth_router)
app.include_router(enrollment_router)
app.include_router(access_router)
app.include_router(audit_router)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok"}
