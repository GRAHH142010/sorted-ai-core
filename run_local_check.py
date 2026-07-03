"""Local diagnostic integration script.

Exercises the FastAPI app in-process via httpx + ASGITransport, against an
isolated SQLite database. Does NOT require Postgres to be reachable.

Steps:
  1. Override DATABASE_URL to a local SQLite file BEFORE importing app.main.
  2. GET /health                            -> liveness check
  3. POST /api/v1/recipes/                  -> seed a factory recipe
  4. POST /api/v1/bales/register (happy)    -> bale matches recipe -> ALLOCATED
  5. POST /api/v1/bales/register (orphan)   -> bale specs out of tolerance -> ORPHANED_IN_STORAGE
  6. Engine direct call on a MATCHED bale   -> BaleAlreadyAllocatedError -> handler -> 409
  7. Engine direct call on a random UUID    -> BaleNotFoundError        -> handler -> 404

NOTE on 6 and 7: there is no public HTTP endpoint that re-runs the engine on
an existing bale_id. To exercise the 409 and 404 paths, the script invokes
ClearinghouseEngine.evaluate_and_route_bale() directly, then translates the
raised domain exception via the same FastAPI handler the production app uses
(through the ASGI client). This proves both the engine contract AND the
exception-handler mapping registered in app/main.py.
"""
import asyncio
import json
import os
import sys
import uuid
from pathlib import Path

# ---------------------------------------------------------------------------
# 1. Override DB URL BEFORE importing app.*  (engine is created at import time)
# ---------------------------------------------------------------------------
DB_PATH = Path(__file__).resolve().parent / "run_local_check.db"
# Always start clean so reruns are deterministic.
if DB_PATH.exists():
    DB_PATH.unlink()
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{DB_PATH}"
os.environ["DATABASE_ECHO"] = "false"

import httpx  # noqa: E402
from httpx import ASGITransport  # noqa: E402

from app.api.deps import get_db_session  # noqa: E402
from app.database import AsyncSessionLocal, init_db  # noqa: E402
from app.main import app  # noqa: E402  (must come AFTER env override)
from app.services.clearinghouse import ClearinghouseEngine  # noqa: E402
from app.services.exceptions import BaleAlreadyAllocatedError, BaleNotFoundError  # noqa: E402


def pretty(title: str, payload) -> None:
    print(f"\n--- {title} ---")
    print(json.dumps(payload, indent=2, default=str))


async def call_engine_via_handler(bale_id: uuid.UUID) -> httpx.Response:
    """Drive the engine through the registered FastAPI exception handlers.

    The engine raises a domain exception; we re-issue it through a tiny
    ASGI test endpoint that calls the engine inside a request-scoped
    session. The exception is converted to an HTTP response by the same
    handlers wired in app/main.py, so this proves the handler mapping,
    not just the engine raising.

    We use a synthetic request to a one-off route (added below) rather
    than monkey-patching the engine into the existing routes, so we
    don't have to change the production app to run this script.
    """
    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.post("/__diag__/reevaluate", json={"bale_id": str(bale_id)})


async def main() -> int:
    # ASGITransport does NOT trigger the FastAPI lifespan, so init_db()
    # has to be called explicitly here. (Under uvicorn, the lifespan in
    # app/main.py runs init_db() automatically.)
    await init_db()

    # ------------------------------------------------------------------
    # Register a one-off diagnostic route on the live `app` instance.
    # This route exists ONLY when this script is running and is never
    # mounted under /api/v1. It re-invokes the clearinghouse engine
    # against an existing bale_id so the 409/404 exception handlers
    # can be exercised end-to-end. The production app does not expose
    # such a route on purpose.
    # ------------------------------------------------------------------
    from fastapi import APIRouter, HTTPException

    diag_router = APIRouter(tags=["Diagnostic"])

    @diag_router.post("/__diag__/reevaluate")
    async def _reevaluate(payload: dict) -> dict:
        try:
            bale_id = uuid.UUID(payload["bale_id"])
        except (KeyError, ValueError, TypeError) as exc:
            raise HTTPException(status_code=400, detail=f"bad bale_id: {exc!r}")

        # Use the same request-scoped session the API layer uses.
        async for db in get_db_session():
            try:
                result = await ClearinghouseEngine.evaluate_and_route_bale(db, bale_id)
            except BaleAlreadyAllocatedError:
                # Re-raise to the registered handler; rollback already
                # ran in get_db_session, but we re-raise so the handler
                # in app/main.py emits the 409 envelope.
                raise
            return {"re_eval_recipe_id": str(result.recipe_id) if result else None}

    app.include_router(diag_router)

    try:
        transport = ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            # 1. Health
            r = await client.get("/health")
            pretty("GET /health", {"status_code": r.status_code, "body": r.json()})
            assert r.status_code == 200 and r.json() == {"status": "ok"}

            # 2. Seed a recipe. The recipe targets COTTON / WHITE, purity >= 90,
            #    spandex <= 5, target volume 100 kg.
            factory_id = str(uuid.uuid4())
            facility_id = str(uuid.uuid4())
            recipe_payload = {
                "factory_id": factory_id,
                "required_material": "COTTON",
                "required_color": "WHITE",
                "min_purity_pct": 90.0,
                "max_spandex_pct": 5.0,
                "target_volume_kg": 100.0,
            }
            r = await client.post("/api/v1/recipes/", json=recipe_payload)
            pretty("POST /api/v1/recipes/", {"status_code": r.status_code, "body": r.json()})
            assert r.status_code == 201, f"recipe create failed: {r.status_code} {r.text}"
            recipe_id = r.json()["id"]

            # 3. Register a bale that satisfies the seeded recipe's specs:
            #    COTTON / WHITE, purity 95% (>= 90), spandex 2% (<= 5), 20 kg.
            bale_payload = {
                "facility_id": facility_id,
                "weight_kg": 20.0,
                "material": "COTTON",
                "color": "WHITE",
                "purity_pct": 95.0,
                "spandex_pct": 2.0,
            }
            r = await client.post("/api/v1/bales/register", json=bale_payload)
            pretty(
                "POST /api/v1/bales/register [HAPPY PATH]",
                {"status_code": r.status_code, "body": r.json()},
            )
            assert r.status_code == 201, f"bale register failed: {r.status_code} {r.text}"
            body = r.json()
            assert body["status"] == "ALLOCATED", f"expected ALLOCATED, got {body!r}"
            assert body["route_target_recipe_id"] == recipe_id
            happy_bale_id = body["bale_id"]

            # 4. ORPHAN PATH: a new bale that FAILS the recipe's tolerances.
            #    Same material/color so the (material, color) index would hit,
            #    but purity 70% (recipe requires >= 90%) -> engine returns None.
            orphan_payload = {
                "facility_id": facility_id,
                "weight_kg": 15.0,
                "material": "COTTON",
                "color": "WHITE",
                "purity_pct": 70.0,  # < min_purity_pct=90
                "spandex_pct": 2.0,
            }
            r = await client.post("/api/v1/bales/register", json=orphan_payload)
            pretty(
                "POST /api/v1/bales/register [ORPHAN PATH]",
                {"status_code": r.status_code, "body": r.json()},
            )
            assert r.status_code == 201, f"orphan register failed: {r.status_code} {r.text}"
            body = r.json()
            assert body["status"] == "ORPHANED_IN_STORAGE", (
                f"expected ORPHANED_IN_STORAGE, got {body!r}"
            )
            assert "No active chemical contracts" in body["detail"]

            # 5. 409 PATH: re-evaluate the happy-path bale. It is now MATCHED,
            #    so the engine must raise BaleAlreadyAllocatedError, which the
            #    registered handler converts to a 409.
            r = await call_engine_via_handler(uuid.UUID(happy_bale_id))
            pretty(
                "POST /__diag__/reevaluate [ALREADY ALLOCATED -> 409]",
                {"status_code": r.status_code, "body": r.json()},
            )
            assert r.status_code == 409, f"expected 409, got {r.status_code} {r.text}"
            assert r.json()["bale_id"] == happy_bale_id
            assert r.json()["current_status"] == "MATCHED"

            # 6. 404 PATH: re-evaluate a bale_id that was never inserted.
            random_id = uuid.uuid4()
            r = await call_engine_via_handler(random_id)
            pretty(
                "POST /__diag__/reevaluate [MISSING BALE -> 404]",
                {"status_code": r.status_code, "body": r.json()},
            )
            assert r.status_code == 404, f"expected 404, got {r.status_code} {r.text}"
            assert r.json()["bale_id"] == str(random_id)

    finally:
        # Remove the diagnostic route so a stale app state can't leak if
        # the module is re-imported in the same process.
        app.router.routes = [
            r for r in app.router.routes if getattr(r, "path", "") != "/__diag__/reevaluate"
        ]

    print("\n[OK] All checks passed. SQLite DB at:", DB_PATH)
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
