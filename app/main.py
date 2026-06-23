"""
Korvo Booking Handler — FastAPI Application
--------------------------------------------
Receives the post-call webhook from Trillet, validates the payload,
and orchestrates the full booking pipeline:

  1. Parse & validate payload  (Pydantic)
  2. Create Google Calendar event
  3. Log row to Google Sheets
  4. Send SMS confirmation (stubbed by default)
  5. Update running metrics tally

Endpoints:
  POST /webhook/booking  — main Trillet webhook receiver
  GET  /metrics          — view current booking totals
  GET  /health           — liveness check
"""

import logging
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse

from app.models import BookingPayload
from app.services.calendar_service import create_calendar_event
from app.services.sheets_service import log_booking_to_sheet
from app.services.sms_service import send_confirmation_sms
from app.services.metrics_service import update_metrics, get_metrics

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)

# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Korvo Booking Handler",
    description="Receives Trillet post-call webhooks and processes confirmed bookings.",
    version="1.0.0",
)


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/health")
def health_check():
    """Simple liveness probe."""
    return {"status": "ok"}


@app.get("/metrics")
def read_metrics():
    """Return the current running tally of bookings and revenue."""
    return get_metrics()


@app.post("/webhook/booking", status_code=status.HTTP_200_OK)
async def handle_booking(payload: BookingPayload):
    """
    Main webhook endpoint — called by Trillet after a completed booking call.

    Pipeline:
      1. Validate payload (FastAPI/Pydantic does this automatically)
      2. Only process confirmed bookings — skip others silently
      3. Create Google Calendar event
      4. Log to Google Sheets
      5. Send SMS confirmation
      6. Update metrics
    """
    logger.info(
        "Webhook received — event: %s | appointment: %s | patient: %s",
        payload.event,
        payload.booking.appointment_id,
        payload.caller.name,
    )

    # Only act on confirmed bookings
    if payload.booking.status != "confirmed":
        logger.info(
            "Booking status is '%s' — skipping pipeline.", payload.booking.status
        )
        return {"status": "ignored", "reason": f"booking.status = {payload.booking.status}"}

    results = {}

    # ── Step 1: Google Calendar ───────────────────────────────────────────────
    try:
        calendar_link = create_calendar_event(payload)
        results["calendar"] = {"status": "created", "link": calendar_link}
        logger.info("✓ Calendar event created")
    except Exception as e:
        logger.error("✗ Calendar creation failed: %s", e)
        results["calendar"] = {"status": "error", "detail": str(e)}

    # ── Step 2: Google Sheets ─────────────────────────────────────────────────
    try:
        calendar_link_safe = results.get("calendar", {}).get("link", "")
        log_booking_to_sheet(payload, calendar_link=calendar_link_safe)
        results["sheets"] = {"status": "logged"}
        logger.info("✓ Booking logged to Google Sheets")
    except Exception as e:
        logger.error("✗ Sheets logging failed: %s", e)
        results["sheets"] = {"status": "error", "detail": str(e)}

    # ── Step 3: SMS Confirmation ──────────────────────────────────────────────
    try:
        sms_result = send_confirmation_sms(payload)
        results["sms"] = sms_result
        logger.info("✓ SMS confirmation sent (mode: %s)", sms_result["status"])
    except Exception as e:
        logger.error("✗ SMS failed: %s", e)
        results["sms"] = {"status": "error", "detail": str(e)}

    # ── Step 4: Metrics ───────────────────────────────────────────────────────
    try:
        metrics = update_metrics(payload)
        results["metrics"] = {
            "status": "updated",
            "total_bookings": metrics["total_bookings"],
            "total_value_usd": metrics["total_value_usd"],
        }
        logger.info(
            "✓ Metrics updated — %d bookings / $%.2f total",
            metrics["total_bookings"],
            metrics["total_value_usd"],
        )
    except Exception as e:
        logger.error("✗ Metrics update failed: %s", e)
        results["metrics"] = {"status": "error", "detail": str(e)}

    return {
        "status": "success",
        "appointment_id": payload.booking.appointment_id,
        "patient": payload.caller.name,
        "pipeline": results,
    }
