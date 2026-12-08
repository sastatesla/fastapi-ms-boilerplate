from fastapi import APIRouter, Depends

from app.api.deps import require_auth
from app.api.v1.items import router as items_router

# Attach router-level auth so all /api/v1/* endpoints require a Bearer token by default.
v1_router = APIRouter(
    prefix="/api/v1",
    dependencies=[Depends(require_auth)],
)
v1_router.include_router(items_router)
