from fastapi import APIRouter

from app.api.routes import agent, analytics, audit, contacts, dashboard, drafts, ingest, intelligence, rag, respond, stream, threads

api_router = APIRouter()
api_router.include_router(ingest.router, tags=["ingest"])
api_router.include_router(stream.router, tags=["stream"])
api_router.include_router(dashboard.router, tags=["dashboard"])
api_router.include_router(threads.router, tags=["threads"])
api_router.include_router(respond.router, tags=["respond"])
api_router.include_router(drafts.router, tags=["drafts"])
api_router.include_router(analytics.router, tags=["analytics"])
api_router.include_router(contacts.router, tags=["contacts"])
api_router.include_router(rag.router, tags=["rag"])
api_router.include_router(intelligence.router, tags=["intelligence"])
api_router.include_router(agent.router, tags=["agent"])
api_router.include_router(audit.router, tags=["audit"])
