"""Seed knowledge base chunks for retrieval and KB lookup."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select

from app.database import AsyncSessionLocal, init_db
from app.models.tables import KnowledgeChunk

KB_CHUNKS = [
    (
        "policy_overview",
        "Our customer support policy prioritizes urgent security and billing escalations, with human review for low-confidence cases.",
    ),
    (
        "refund_policy",
        "Refunds are issued for subscription changes within 30 days unless the contract specifies otherwise. Escalate to finance for enterprise accounts.",
    ),
    (
        "integration_guide",
        "The platform supports email ingestion, threaded classification, sentiment analytics, and draft generation via a REST API.",
    ),
]


async def main():
    await init_db()
    async with AsyncSessionLocal() as session:
        for source_doc, chunk_text in KB_CHUNKS:
            existing = await session.execute(
                select(KnowledgeChunk).where(KnowledgeChunk.source_doc == source_doc)
            )
            if existing.scalar_one_or_none():
                continue
            session.add(
                KnowledgeChunk(source_doc=source_doc, chunk_text=chunk_text, embedding=None)
            )
        await session.commit()
    print(f"Seeded {len(KB_CHUNKS)} knowledge chunks.")


if __name__ == "__main__":
    asyncio.run(main())
