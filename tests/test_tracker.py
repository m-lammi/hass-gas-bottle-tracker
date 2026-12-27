"""Unit tests for the tracker rules (no Home Assistant required)."""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "custom_components"))
# tracker.py imports .const; load as a package-free shim
import types
pkg = types.ModuleType("gas_bottle_tracker")
pkg.__path__ = [str(Path(__file__).parents[1] / "custom_components" / "gas_bottle_tracker")]
sys.modules["gas_bottle_tracker"] = pkg
from gas_bottle_tracker.tracker import GasBottleTracker, TrackerState  # noqa: E402

NOW = datetime(2026, 12, 27, 12, 0, tzinfo=timezone.utc)

def fresh(days_ago=60, learn=True):
    s = TrackerState(active_since=(NOW - timedelta(days=days_ago)).isoformat(),
                     learn_from_current=learn)
    return GasBottleTracker(s)

def test_switch_marks_empty_and_learns():
    t = fresh(58)
    t.switch_bottles(NOW)
    assert t.state.active == "Right"
    assert t.state.left_status == "Empty - order needed"
    assert t.state.typical_days == 58.0
    assert t.state.bottles_completed == 1
    assert t.estimated_percent(NOW) == 100.0

def test_undo_within_window_restores():
    t = fresh(58)
    t.switch_bottles(NOW)
    assert t.undo_switch(NOW + timedelta(minutes=4)) is not None
    assert t.state.active == "Left"
    assert t.state.typical_days == 60.0

def test_undo_expires_after_five_minutes():
    t = fresh(58)
    t.switch_bottles(NOW)
    assert t.undo_switch(NOW + timedelta(minutes=6)) is None

def test_order_refill_cycle():
    t = fresh(58)
    t.switch_bottles(NOW)
    assert t.order_needed
    t.mark_ordered(NOW)
    assert t.state.left_status == "Ordered"
    t.mark_refilled(NOW)
    assert t.state.left_status == "Full reserve"
    assert t.state.active == "Right"

def test_percent_and_prediction():
    t = fresh(30)
    assert t.estimated_percent(NOW) == 50.0
    assert t.predicted_empty() == NOW + timedelta(days=30)
    assert t.order_by() == NOW + timedelta(days=23)

def test_daily_alert_order_needed():
    t = fresh(58)
    t.switch_bottles(NOW)
    title, _ = t.daily_alert(NOW)
    assert title == "Gas bottle order needed"

from gas_bottle_tracker.tracker import seed_initial_state  # noqa: E402

def test_seed_from_delivery_date():
    s = seed_initial_state(active="Right", typical_days=60, order_lead_days=7,
                           now=NOW, last_delivery=NOW - timedelta(days=15))
    t = GasBottleTracker(s)
    assert s.active == "Right" and s.left_status == "Full reserve"
    assert t.estimated_percent(NOW) == 75.0
    assert s.learn_from_current is True

def test_seed_from_approx_percent():
    s = seed_initial_state(active="Left", typical_days=60, order_lead_days=7,
                           now=NOW, approx_percent=40)
    t = GasBottleTracker(s)
    assert round(t.estimated_percent(NOW)) == 40
    assert s.learn_from_current is False
