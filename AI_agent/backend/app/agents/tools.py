from __future__ import annotations

from calendar import monthrange
from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import (
    Customer,
    DailyRoamingSales,
    EligibilityResult,
    Plan,
    RoamingPurchase,
    Subscription,
)


def reference_date() -> date:
    return date.fromisoformat(get_settings().seed_reference_date)


def previous_month_bounds(ref: date | None = None) -> tuple[date, date]:
    ref = ref or reference_date()
    first_this = ref.replace(day=1)
    last_prev = first_this.fromordinal(first_this.toordinal() - 1)
    first_prev = last_prev.replace(day=1)
    return first_prev, last_prev


def analytics_last_month(db: Session) -> dict[str, Any]:
    start, end = previous_month_bounds()
    rows = (
        db.query(RoamingPurchase)
        .filter(
            RoamingPurchase.purchase_date >= start,
            RoamingPurchase.purchase_date <= end,
        )
        .all()
    )
    purchase_count = len(rows)
    revenue = round(sum(r.revenue for r in rows), 2)
    unique_customers = len({r.customer_id for r in rows})
    daily = (
        db.query(DailyRoamingSales)
        .filter(DailyRoamingSales.date >= start, DailyRoamingSales.date <= end)
        .order_by(DailyRoamingSales.date)
        .all()
    )
    return {
        "period_start": start.isoformat(),
        "period_end": end.isoformat(),
        "purchase_count": purchase_count,
        "revenue": revenue,
        "unique_customers": unique_customers,
        "daily_series": [
            {
                "date": d.date.isoformat(),
                "country": d.country,
                "plan_id": d.plan_id,
                "purchase_count": d.purchase_count,
                "unique_customers": d.unique_customers,
                "revenue": d.revenue,
            }
            for d in daily
        ],
        "summary": (
            f"In the previous calendar month ({start.isoformat()} to {end.isoformat()}), "
            f"{purchase_count} roaming packages were sold to {unique_customers} unique customers "
            f"for EUR {revenue:.2f} total revenue. "
            "(Computed metric from purchase facts — not a document citation.)"
        ),
    }


def check_eligibility(
    db: Session, customer_id: str, destination: str = "EU"
) -> dict[str, Any]:
    customer = db.query(Customer).filter(Customer.customer_id == customer_id).first()
    if not customer:
        result = {
            "customer_id": customer_id,
            "destination": destination,
            "eligible": False,
            "reason": f"Unknown synthetic customer {customer_id}.",
        }
        _persist_eligibility(db, result)
        return result

    sub = (
        db.query(Subscription)
        .filter(
            Subscription.customer_id == customer_id,
            Subscription.status == "active",
        )
        .first()
    )
    if not sub:
        result = {
            "customer_id": customer_id,
            "destination": destination,
            "eligible": False,
            "reason": f"Customer {customer_id} has no active subscription.",
        }
        _persist_eligibility(db, result)
        return result

    plan = db.query(Plan).filter(Plan.plan_id == sub.plan_id).first()
    dest = destination.upper()
    if dest in {"EU", "EUROPE"}:
        eligible = bool(plan and plan.eu_roaming_gb > 0)
        reason = (
            f"Customer {customer_id} has active plan {sub.plan_id} with "
            f"{plan.eu_roaming_gb} GB EU roaming."
            if eligible
            else f"Plan {sub.plan_id} has no EU roaming allowance."
        )
    else:
        eligible = False
        reason = (
            f"Destination {destination} is non-EU; an additional roaming package is required "
            f"even with active plan {sub.plan_id}."
        )

    result = {
        "customer_id": customer_id,
        "destination": destination,
        "eligible": eligible,
        "reason": reason,
        "plan_id": sub.plan_id if sub else None,
    }
    _persist_eligibility(db, result)
    return result


def _persist_eligibility(db: Session, result: dict[str, Any]) -> None:
    db.add(
        EligibilityResult(
            customer_id=result["customer_id"],
            destination=result["destination"],
            eligible=result["eligible"],
            reason=result["reason"],
            checked_at=datetime.now(timezone.utc),
        )
    )
    db.commit()


def metrics_overview(db: Session) -> dict[str, Any]:
    data = analytics_last_month(db)
    return {
        "last_month_roaming_purchases": data["purchase_count"],
        "last_month_revenue": data["revenue"],
        "last_month_unique_customers": data["unique_customers"],
        "daily_series": data["daily_series"],
    }
