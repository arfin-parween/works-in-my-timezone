"""Billing helpers. Accounts have signed_up_at (aware datetime, UTC) and tz (IANA name)."""
from dataclasses import dataclass
from datetime import datetime


@dataclass
class Account:
    signed_up_at: datetime
    tz: str
    plan: str = "trial"


def plan_label(account):
    return {"trial": "Free trial", "pro": "Pro"}.get(account.plan, account.plan.title())
