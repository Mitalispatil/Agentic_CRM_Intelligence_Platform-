"""Seed CRM contacts aligned with email-data-advanced.json key senders."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select

from app.database import AsyncSessionLocal, init_db
from app.models.tables import Contact

# VIP / scenario contacts from the official dataset
CONTACTS = [
    ("alice.smith@greenlight-npo.org", "Alice Smith", "Greenlight NPO", "Active", 12000, 0.2, "Standard", "current"),
    ("bob.jones@enterprise.net", "Bob Jones", "Enterprise Corp", "VIP", 240000, 0.85, "Enterprise", "renewal_on_hold"),
    ("karen.w@retail-co.com", "Karen Williams", "Retail Co", "Active", 8000, 0.92, "Standard", "current"),
    ("eleanor.voss@healthcare-group.org", "Eleanor Voss", "Healthcare Group", "VIP", 180000, 0.4, "Enterprise", "evaluation"),
    ("marcus.del@fintech-startup.co", "Marcus Del", "Fintech Startup", "Active", 45000, 0.35, "Pro", "current"),
    ("nadia.k@global-logistics.com", "Nadia K", "Global Logistics", "Active", 95000, 0.55, "Enterprise", "current"),
    ("user.confused@hotmail.com", "Confused User", None, "Active", 2400, 0.65, "Standard", "current"),
    ("procurement@bigcorp-global.com", "BigCorp Procurement", "BigCorp Global", "VIP", 2400000, 0.15, "Enterprise", "rfp_active"),
    ("legal@bigcorp-global.com", "BigCorp Legal", "BigCorp Global", "VIP", 2400000, 0.1, "Enterprise", "rfp_active"),
    ("charlie@fastlane-startup.com", "Charlie", "Fastlane Startup", "Active", 15000, 0.3, "Pro", "current"),
]


async def main():
    await init_db()
    async with AsyncSessionLocal() as session:
        for email, name, company, status, value, churn, tier, billing in CONTACTS:
            r = await session.execute(select(Contact).where(Contact.email == email))
            if r.scalar_one_or_none():
                continue
            session.add(
                Contact(
                    email=email,
                    name=name,
                    company=company,
                    status=status,
                    account_value=value,
                    churn_risk_score=churn,
                    subscription_tier=tier,
                    billing_status=billing,
                )
            )
        await session.commit()
    print(f"Seeded {len(CONTACTS)} contacts (dataset-aligned).")


if __name__ == "__main__":
    asyncio.run(main())
