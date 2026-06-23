"""
Metrics Service
---------------
Maintains a running tally of bookings and total revenue in a local JSON file.

metrics.json structure:
{
  "total_bookings": 12,
  "total_value_usd": 2850.00,
  "last_updated": "2026-06-13T15:30:00Z",
  "bookings": [
    {
      "appointment_id": "appt_7a1b9c3e",
      "patient": "Maria Delgado",
      "service": "New patient consultation",
      "value_usd": 250.00,
      "booked_at": "2026-06-12T02:17:43Z"
    },
    ...
  ]
}
"""

import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from app.models import BookingPayload
from app.config import settings

logger = logging.getLogger(__name__)


def _load_metrics() -> dict:
    """Load existing metrics from file, or return a fresh empty structure."""
    path = Path(settings.metrics_file)
    if path.exists():
        with open(path, "r") as f:
            return json.load(f)
    return {
        "total_bookings": 0,
        "total_value_usd": 0.0,
        "last_updated": None,
        "bookings": [],
    }


def _save_metrics(data: dict) -> None:
    """Persist metrics dict to the JSON file."""
    with open(settings.metrics_file, "w") as f:
        json.dump(data, f, indent=2)


def update_metrics(payload: BookingPayload) -> dict:
    """
    Add this booking to the running tally.
    Returns the updated metrics snapshot.
    """
    metrics = _load_metrics()

    # Guard against duplicate entries
    existing_ids = {b["appointment_id"] for b in metrics["bookings"]}
    if payload.booking.appointment_id in existing_ids:
        logger.warning(
            "Duplicate booking %s — metrics not updated.", payload.booking.appointment_id
        )
        return metrics

    metrics["total_bookings"] += 1
    metrics["total_value_usd"] = round(
        metrics["total_value_usd"] + payload.booking.estimated_value_usd, 2
    )
    metrics["last_updated"] = datetime.now(timezone.utc).isoformat()
    metrics["bookings"].append(
        {
            "appointment_id": payload.booking.appointment_id,
            "patient": payload.caller.name,
            "service": payload.booking.service,
            "value_usd": payload.booking.estimated_value_usd,
            "booked_at": payload.timestamp.isoformat(),
        }
    )

    _save_metrics(metrics)

    logger.info(
        "Metrics updated — total bookings: %d, total value: $%.2f",
        metrics["total_bookings"],
        metrics["total_value_usd"],
    )
    return metrics


def get_metrics() -> dict:
    """Return the current metrics snapshot (used by the /metrics endpoint)."""
    return _load_metrics()
