import asyncio
import json
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import text
from core.database import get_db
from core.security import decode_access_token

router = APIRouter(prefix="/api/v1/admin", tags=["Admin"])


async def generate_super_metrics(db):
    """Global metrics for Super Admins."""
    while True:
        try:
            total = await db.scalar(text("SELECT COUNT(*) FROM complaints"))
            routed = await db.scalar(text("SELECT COUNT(*) FROM complaints WHERE status != 'PENDING'"))
            unrouted = await db.scalar(text("SELECT COUNT(*) FROM complaints WHERE status = 'PENDING'"))
            yield f"data: {json.dumps({'total': total or 0, 'routed': routed or 0, 'unrouted': unrouted or 0})}\n\n"
            await asyncio.sleep(2)
        except asyncio.CancelledError:
            break


async def generate_dept_metrics(db, team: str):
    """Siloed metrics for Department Admins."""
    while True:
        try:
            # Only count complaints assigned to this specific admin's team
            team_total = await db.scalar(text("SELECT COUNT(*) FROM complaints WHERE routed_team = :team"),
                                         {"team": team})
            needs_review = await db.scalar(
                text("SELECT COUNT(*) FROM complaints WHERE routed_team = :team AND needs_review = true"),
                {"team": team})
            high_priority = await db.scalar(
                text("SELECT COUNT(*) FROM complaints WHERE routed_team = :team AND priority = 'High'"), {"team": team})
            yield f"data: {json.dumps({'team_total': team_total or 0, 'needs_review': needs_review or 0, 'high_priority': high_priority or 0})}\n\n"
            await asyncio.sleep(2)
        except asyncio.CancelledError:
            break


@router.get("/super-stream")
async def super_stream(token: str = Query(...), db=Depends(get_db)):
    payload = decode_access_token(token)
    if not payload or payload.get("role") != "super_admin":
        raise HTTPException(status_code=401, detail="Unauthorized")
    return StreamingResponse(generate_super_metrics(db), media_type="text/event-stream")


@router.get("/dept-stream")
async def dept_stream(token: str = Query(...), db=Depends(get_db)):
    payload = decode_access_token(token)
    if not payload or payload.get("role") != "dept_admin":
        raise HTTPException(status_code=401, detail="Unauthorized")

    # Extract the team from the token to silo the database query
    team = payload.get("team")
    return StreamingResponse(generate_dept_metrics(db, team), media_type="text/event-stream")