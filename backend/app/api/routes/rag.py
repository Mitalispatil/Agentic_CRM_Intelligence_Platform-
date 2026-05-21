"""Debug retrieval endpoint stub."""

from fastapi import APIRouter, Query

router = APIRouter()


@router.get("/rag/search", summary="Debug retrieval endpoint (stub)")
async def rag_search(q: str = Query(..., min_length=1, example="refund policy churn retention")):
    return {
        "query": q,
        "chunks": [],
        "message": "Retrieval pipeline not yet implemented.",
    }
