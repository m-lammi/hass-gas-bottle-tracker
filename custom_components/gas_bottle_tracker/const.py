"""Constants for the Gas Bottle Tracker integration."""

DOMAIN = "gas_bottle_tracker"
VERSION = "1.0.6"

CONF_NOTIFY_SERVICE = "notify_service"
CONF_TYPICAL_DAYS = "typical_days"
CONF_ORDER_LEAD_DAYS = "order_lead_days"

DEFAULT_TYPICAL_DAYS = 60.0
DEFAULT_ORDER_LEAD_DAYS = 7.0
UNDO_WINDOW_MINUTES = 5

STATUS_IN_USE = "In use"
STATUS_FULL_RESERVE = "Full reserve"
STATUS_EMPTY = "Empty - order needed"
STATUS_ORDERED = "Ordered"
STATUSES = [STATUS_IN_USE, STATUS_FULL_RESERVE, STATUS_EMPTY, STATUS_ORDERED]

SIDES = ["Left", "Right"]

SERVICE_SWITCH_BOTTLES = "switch_bottles"
SERVICE_MARK_ORDERED = "mark_ordered"
SERVICE_MARK_REFILLED = "mark_refilled"
SERVICE_UNDO_SWITCH = "undo_switch"

FRONTEND_URL = "/gas_bottle_tracker_frontend"

CONF_ACTIVE_BOTTLE = "active_bottle"
CONF_START_MODE = "start_mode"
CONF_LAST_DELIVERY = "last_delivery"
CONF_APPROX_PERCENT = "approx_percent"
START_MODE_DATE = "last_delivery_date"
START_MODE_PERCENT = "approx_percent"
