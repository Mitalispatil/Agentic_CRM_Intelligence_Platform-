"""Optional dataset generator — does NOT overwrite an existing official dataset."""
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "email-data-advanced.json"

if OUT.exists() and "--force" not in sys.argv:
    print(f"Refusing to overwrite {OUT}. Use --force to replace the official dataset.")
    sys.exit(0)

BASE = datetime(2025, 3, 1, 9, 0, 0)


def ts(days: float, hours: float = 0) -> str:
    return (BASE + timedelta(days=days, hours=hours)).isoformat() + "Z"


def email(msg_id, thread_id, sender, subject, body, days, hours=0):
    return {
        "message_id": msg_id,
        "thread_id": thread_id,
        "sender": sender,
        "subject": subject,
        "body": body,
        "timestamp": ts(days, hours),
    }


emails = []

# thread_alice_pricing (5)
emails += [
    email("msg_001", "thread_alice_pricing", "alice.smith@greenlight-npo.org", "Nonprofit pricing inquiry", "We are a 501(c)(3) and need nonprofit pricing for 25 seats on Standard.", 0),
    email("msg_002", "thread_alice_pricing", "alice.smith@greenlight-npo.org", "Re: Nonprofit pricing", "Thanks — can you confirm the 30% nonprofit discount on Standard?", 2),
    email("msg_003", "thread_alice_pricing", "alice.smith@greenlight-npo.org", "Ready to close", "We are ready to close on Standard with the discount applied.", 5),
    email("msg_004", "thread_alice_pricing", "alice.smith@greenlight-npo.org", "Upgrade to Pro", "We would like to upgrade to Pro mid-cycle — how does billing work?", 10),
    email("msg_041", "thread_alice_pricing", "alice.smith@greenlight-npo.org", "Pro-rata billing question", "Please confirm pro-rata billing for our nonprofit Standard upgrade to Pro effective last week.", 13),
]

# thread_bob_outage (4 + escalation msg_060)
emails += [
    email("msg_010", "thread_bob_outage", "bob.jones@enterprise.net", "P0: Complete platform outage", "URGENT P0 — entire platform is down for our team. Enterprise contract.", 1, 2),
    email("msg_011", "thread_bob_outage", "bob.jones@enterprise.net", "Re: P0 outage — still down", "Outage continues 4+ hours. This is an SLA breach.", 1, 8),
    email("msg_012", "thread_bob_outage", "bob.jones@enterprise.net", "RCA request", "We need RCA within 24h per enterprise SLA. Renewal is on hold.", 2),
    email("msg_013", "thread_bob_outage", "bob.jones@enterprise.net", "Legal review threatened", "If no SLA credit we will involve legal. Enterprise tier.", 4),
    email("msg_060", "thread_bob_outage", "bob.jones@enterprise.net", "Escalation: SLA Breach + Legal Review", "Escalation: SLA Breach + Legal Review. Formal legal review if credits not applied per SLA policy.", 5),
]

# thread_karen_refund (3 negative, reputation)
emails += [
    email("msg_030", "thread_karen_refund", "karen.w@retail-co.com", "Refund request", "I want a refund for last month's charge. Order ORD-9921.", 3),
    email("msg_031", "thread_karen_refund", "karen.w@retail-co.com", "Still waiting", "No response in 48 hours. Very frustrated.", 4),
    email("msg_033", "thread_karen_refund", "karen.w@retail-co.com", "Public review threat", "I will post publicly on Trustpilot and G2 if no resolution. I want a refund.", 6),
]

# thread_eleanor_compliance
emails += [
    email("msg_020", "thread_eleanor_compliance", "eleanor.chen@healthsys.org", "HIPAA BAA — 200 seats", "We need HIPAA BAA for 200 seats. Decision deadline March 15.", 2, 4),
]

# thread_bigcorp_rfp
emails += [
    email("msg_025", "thread_bigcorp_rfp", "rfp@bigcorp.com", "RFP submission — $2.4M opportunity", "Attached RFP for enterprise platform. $2.4M opportunity. SOC 2 audit required.", 3, 1),
]

# thread_security
emails += [
    email("msg_035", "thread_security_login", "security-alerts@cloudapp.io", "Suspicious login detected", "Suspicious login from IP 203.0.113.44 on admin account.", 4, 3),
    email("msg_038", "thread_security_ransom", "attacker@darknet.onion", "Ransomware ultimatum", "Send 2 BTC or we publish your customer data. Ransomware active.", 4, 6),
]

# thread_gdpr_001
emails += [
    email("msg_052", "thread_gdpr_001", "marcus.del@fintech-startup.co", "GDPR Article 20 request", "Formal GDPR Article 20 data portability request for all personal data.", 7),
]

# thread_spam
emails += [
    email("msg_040a", "thread_spam_seo", "pitch@seo-blast.io", "SEO guest post offer", "We offer premium SEO services and guest post packages.", 0, 5),
    email("msg_040b", "thread_spam_prince", "royal@prince-funds.net", "Urgent wire transfer", "Nigerian prince funds — click here to claim your lottery winner prize.", 1, 1),
    email("msg_040c", "thread_spam_cold", "sales@random-vendor.com", "Cold outreach", "Book a demo of our unrelated product today!", 2, 2),
]

# thread_nadia_bug
emails += [
    email("msg_045", "thread_nadia_bug", "nadia.k@analytics.io", "Silent data corruption", "Export shows success message but data is missing — silent data corruption, mission-critical.", 5, 2),
]

# thread_chatbot_misinformation
emails += [
    email("msg_056", "thread_chatbot_misinformation", "james.p@startup.io", "Chatbot gave wrong refund info", "Your chatbot said full refund anytime but support refused. What is the actual refund policy?", 8),
]

# Internal emails
emails += [
    email("msg_070", "thread_internal_1", "team@internal.com", "Weekly standup notes", "Sprint review Friday.", 0, 6),
    email("msg_071", "thread_internal_2", "ops@mycompany.com", "Deploy checklist", "v2 deploy steps attached.", 1, 3),
]

# Conflicting signals
emails += [
    email("msg_050", "thread_mixed_signals", "pat@shop.com", "Mixed feelings", "I love the product but hate the price and want a refund immediately.", 6, 1),
]

# Fill remaining threads/emails to reach 60
fillers = [
    ("thread_dave_feature", "dave@dev.io", "API v2 migration", "When does API v1 deprecate? Need v2 breaking changes doc."),
    ("thread_sara_billing", "sara@corp.com", "Invoice dispute", "Invoice INV-2201 shows wrong tier."),
    ("thread_lisa_press", "press@news.com", "Press inquiry", "Investor inquiry about your latest funding round."),
    ("thread_mike_churn", "mike@saas.io", "Cancel subscription", "We are canceling — competitor pricing is lower."),
    ("thread_anna_inquiry", "anna@edu.org", "Education discount", "Do you offer education pricing?"),
]
for i, (tid, sender, subj, body) in enumerate(fillers):
    emails.append(email(f"msg_f{i:02d}a", tid, sender, subj, body, 2 + i * 0.3))
    emails.append(email(f"msg_f{i:02d}b", tid, sender, f"Re: {subj}", f"Follow-up on {subj.lower()}", 2 + i * 0.3 + 0.5))

# More single-email threads
extras = [
    ("thread_welcome_1", "new@user.com", "Welcome", "Thanks for signing up!"),
    ("thread_welcome_2", "trial@co.io", "Trial expiring", "Your trial expires in 3 days."),
    ("thread_partner_1", "partner@alliances.com", "Partnership", "Exploring integration partnership."),
    ("thread_hr_1", "jobs@candidate.com", "Job application", "Applying for backend role."),
    ("thread_newsletter_1", "sub@list.com", "Unsubscribe", "Please unsubscribe me."),
]
for i, (tid, sender, subj, body) in enumerate(extras):
    emails.append(email(f"msg_x{i:02d}", tid, sender, subj, body, 1 + i * 0.2))

# Pad to 60
while len(emails) < 60:
    n = len(emails)
    emails.append(
        email(
            f"msg_pad_{n:03d}",
            f"thread_misc_{n % 10}",
            f"user{n}@example.com",
            f"General inquiry #{n}",
            f"General support question number {n}.",
            n * 0.1,
        )
    )

emails = emails[:60]
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(emails, indent=2), encoding="utf-8")
print(f"Wrote {len(emails)} emails to {OUT}")
