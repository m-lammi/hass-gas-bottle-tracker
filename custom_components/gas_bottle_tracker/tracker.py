"""State and logic for the Gas Bottle Tracker.

Pure Python with no Home Assistant imports so the rules can be unit tested
outside HA. All datetimes are timezone-aware.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta

from .const import (
    DEFAULT_ORDER_LEAD_DAYS,
    DEFAULT_TYPICAL_DAYS,
    SIDES,
    STATUS_EMPTY,
    STATUS_FULL_RESERVE,
    STATUS_IN_USE,
    STATUS_ORDERED,
    UNDO_WINDOW_MINUTES,
)


@dataclass
class TrackerState:
    """Everything the tracker remembers between restarts."""

    active: str = "Left"
    left_status: str = STATUS_IN_USE
    right_status: str = STATUS_FULL_RESERVE
    active_since: str | None = None  # ISO datetime
    ordered_on: str | None = None
    typical_days: float = DEFAULT_TYPICAL_DAYS
    order_lead_days: float = DEFAULT_ORDER_LEAD_DAYS
    last_duration_days: float = 0.0
    bottles_completed: int = 0
    learn_from_current: bool = False
    undo_available: bool = False
    undo_expires: str | None = None
    snapshot: dict | None = field(default=None)

    def status(self, side: str) -> str:
        return self.left_status if side == "Left" else self.right_status

    def set_status(self, side: str, status: str) -> None:
        if side == "Left":
            self.left_status = status
        else:
            self.right_status = status

    @property
    def reserve_side(self) -> str:
        return "Right" if self.active == "Left" else "Left"

    @property
    def reserve_status(self) -> str:
        return self.status(self.reserve_side)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict | None) -> "TrackerState":
        if not data:
            return cls()
        known = {f for f in cls.__dataclass_fields__}  # type: ignore[attr-defined]
        return cls(**{k: v for k, v in data.items() if k in known})


def _parse(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


class GasBottleTracker:
    """Switch / order / refill / undo rules over a TrackerState."""

    def __init__(self, state: TrackerState | None = None) -> None:
        self.state = state or TrackerState()

    # -- derived values -------------------------------------------------
    def days_in_use(self, now: datetime) -> float:
        since = _parse(self.state.active_since)
        if since is None:
            return 0.0
        return max(0.0, (now - since).total_seconds() / 86400)

    def estimated_percent(self, now: datetime) -> float:
        if self.state.typical_days <= 0:
            return 100.0
        pct = 100.0 * (1.0 - self.days_in_use(now) / self.state.typical_days)
        return min(100.0, max(0.0, pct))

    def predicted_empty(self) -> datetime | None:
        since = _parse(self.state.active_since)
        if since is None:
            return None
        return since + timedelta(days=self.state.typical_days)

    def order_by(self) -> datetime | None:
        empty = self.predicted_empty()
        if empty is None or self.state.reserve_status != STATUS_FULL_RESERVE:
            return None
        return empty - timedelta(days=self.state.order_lead_days)

    @property
    def order_needed(self) -> bool:
        return STATUS_EMPTY in (self.state.left_status, self.state.right_status)

    def undo_live(self, now: datetime) -> bool:
        if not self.state.undo_available:
            return False
        expires = _parse(self.state.undo_expires)
        return expires is None or expires > now

    # -- actions ----------------------------------------------------------
    def switch_bottles(self, now: datetime) -> str:
        """Mark the active bottle empty and start the other assumed full."""
        s = self.state
        s.snapshot = {
            "active": s.active,
            "left_status": s.left_status,
            "right_status": s.right_status,
            "active_since": s.active_since,
            "typical_days": s.typical_days,
            "last_duration_days": s.last_duration_days,
            "bottles_completed": s.bottles_completed,
            "learn_from_current": s.learn_from_current,
        }
        s.undo_available = True
        s.undo_expires = (now + timedelta(minutes=UNDO_WINDOW_MINUTES)).isoformat()

        duration = self.days_in_use(now)
        if s.learn_from_current and 7 <= duration <= 365:
            if s.bottles_completed == 0:
                s.typical_days = round(duration, 1)
            else:
                s.typical_days = round(0.7 * s.typical_days + 0.3 * duration, 1)
            s.last_duration_days = round(duration, 1)
            s.bottles_completed += 1

        old, new = s.active, s.reserve_side
        s.set_status(old, STATUS_EMPTY)
        s.set_status(new, STATUS_IN_USE)
        s.active = new
        s.active_since = now.isoformat()
        s.learn_from_current = True
        return (
            f"Switched to the {new} bottle. The {old} bottle is empty — "
            "order a replacement, then tap Mark ordered."
        )

    def undo_switch(self, now: datetime) -> str | None:
        s = self.state
        if not self.undo_live(now) or not s.snapshot:
            return None
        snap = s.snapshot
        s.active = snap["active"]
        s.left_status = snap["left_status"]
        s.right_status = snap["right_status"]
        s.active_since = snap["active_since"]
        s.typical_days = snap["typical_days"]
        s.last_duration_days = snap["last_duration_days"]
        s.bottles_completed = snap["bottles_completed"]
        s.learn_from_current = snap["learn_from_current"]
        s.snapshot = None
        s.undo_available = False
        s.undo_expires = None
        return "Switch undone."

    def mark_ordered(self, now: datetime) -> str:
        s = self.state
        s.undo_available = False
        s.undo_expires = None
        for side in SIDES:
            if s.status(side) == STATUS_EMPTY:
                s.set_status(side, STATUS_ORDERED)
                s.ordered_on = now.isoformat()
                return f"Replacement for the {side} bottle marked as ordered."
        return "No empty bottle to mark as ordered."

    def mark_refilled(self, now: datetime) -> str:
        s = self.state
        s.undo_available = False
        s.undo_expires = None
        for wanted in (STATUS_ORDERED, STATUS_EMPTY):
            for side in SIDES:
                if s.status(side) == wanted:
                    s.set_status(side, STATUS_FULL_RESERVE)
                    s.ordered_on = None
                    return f"The {side} bottle is now a full reserve."
        return "No ordered or empty bottle to refill."

    def expire_undo(self) -> bool:
        if self.state.undo_available:
            self.state.undo_available = False
            self.state.undo_expires = None
            self.state.snapshot = None
            return True
        return False

    # -- daily check --------------------------------------------------------
    def daily_alert(self, now: datetime) -> tuple[str, str] | None:
        """Return (title, message) for the 9am check, or None."""
        s = self.state
        if self.order_needed:
            side = "Left" if s.left_status == STATUS_EMPTY else "Right"
            return (
                "Gas bottle order needed",
                f"The {side} bottle is empty and no replacement is on order yet.",
            )
        if s.reserve_status == STATUS_ORDERED:
            ordered = _parse(s.ordered_on)
            if ordered and (now - ordered).days > s.order_lead_days + 3:
                return (
                    "Gas bottle delivery overdue",
                    "The replacement bottle was ordered "
                    f"{(now - ordered).days} days ago and has not arrived.",
                )
            return None
        empty = self.predicted_empty()
        if empty is None:
            return None
        if now >= empty:
            return (
                "Gas bottle switch expected",
                "The active bottle has reached its typical duration. "
                "Check the changeover and tap Switch bottles when it flips.",
            )
        if empty - now <= timedelta(days=s.order_lead_days):
            return (
                "Gas bottle switch coming up",
                f"The active bottle is predicted empty around "
                f"{empty.strftime('%d %b')}.",
            )
        return None


def seed_initial_state(
    *,
    active: str,
    typical_days: float,
    order_lead_days: float,
    now: datetime,
    last_delivery: datetime | None = None,
    approx_percent: float | None = None,
) -> TrackerState:
    """Build starting state from the install questions.

    Either the date the active bottle was delivered/went on (assumed full
    then, so the first completed bottle can teach typical duration), or
    an approximate current level percent (e.g. from the hot-water trick:
    run hot water, feel for the cold line). Percent seeding back-dates
    active_since so the estimate starts at that percent, and learning is
    left off because the start was a guess.
    """
    state = TrackerState(
        active=active if active in SIDES else "Left",
        typical_days=typical_days,
        order_lead_days=order_lead_days,
    )
    state.set_status(state.active, STATUS_IN_USE)
    state.set_status(state.reserve_side, STATUS_FULL_RESERVE)
    if last_delivery is not None:
        state.active_since = last_delivery.isoformat()
        state.learn_from_current = True
    elif approx_percent is not None:
        pct = min(100.0, max(0.0, approx_percent))
        elapsed = typical_days * (1.0 - pct / 100.0)
        state.active_since = (now - timedelta(days=elapsed)).isoformat()
        state.learn_from_current = False
    else:
        state.active_since = now.isoformat()
        state.learn_from_current = True
    return state
