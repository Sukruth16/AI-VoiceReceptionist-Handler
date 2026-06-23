"""
Webhook Tests
-------------
Tests the /webhook/booking endpoint using the exact sample payload
provided by the Korvo recruiter.

Run with:
  pytest tests/ -v
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock

from app.main import app

client = TestClient(app)

# ── Sample payload (exact copy from recruiter) ─────────────────────────────
SAMPLE_PAYLOAD = {
    "event": "call.completed",
    "event_id": "evt_9f3c1a7e2b6d4f80",
    "timestamp": "2026-06-12T02:17:43Z",
    "agent": {
        "id": "agent_afterhours_001",
        "name": "Korvo After-Hours Receptionist",
        "practice_id": "prac_rob_podiatry"
    },
    "call": {
        "id": "call_5d2e8b14c9a04711",
        "direction": "inbound",
        "from_number": "+13855550142",
        "to_number": "+18015550199",
        "started_at": "2026-06-12T02:14:09Z",
        "ended_at": "2026-06-12T02:17:41Z",
        "duration_seconds": 212,
        "recording_url": "https://api.trillet.example/recordings/call_5d2e8b14c9a04711.mp3",
        "disposition": "booked"
    },
    "caller": {
        "name": "Maria Delgado",
        "phone": "+13855550142",
        "is_new_patient": True
    },
    "booking": {
        "status": "confirmed",
        "appointment_id": "appt_7a1b9c3e",
        "service": "New patient consultation",
        "service_code": "NP-CONSULT",
        "provider": "Dr. Rob Halverson",
        "start_time": "2026-06-13T15:30:00-06:00",
        "end_time": "2026-06-13T16:00:00-06:00",
        "timezone": "America/Denver",
        "location": {
            "name": "Halverson Foot & Ankle",
            "address": "1450 S State St, Provo, UT 84606"
        },
        "estimated_value_usd": 250,
        "notes": "Caller reports heel pain when walking, worse in the mornings."
    },
    "transcript_summary": "After-hours caller booked a new-patient consultation.",
    "metadata": {
        "after_hours": True,
        "booking_source": "ai_agent",
        "confirmation_sms_sent": False
    }
}


# ── Tests ──────────────────────────────────────────────────────────────────

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@patch("app.main.create_calendar_event", return_value="https://calendar.google.com/event/mock")
@patch("app.main.log_booking_to_sheet", return_value=None)
@patch("app.main.send_confirmation_sms", return_value={"status": "stubbed", "to": "+13855550142", "body": "..."})
@patch("app.main.update_metrics", return_value={"total_bookings": 1, "total_value_usd": 250.0})
def test_booking_webhook_success(mock_metrics, mock_sms, mock_sheets, mock_calendar):
    """Full pipeline runs successfully on a valid confirmed booking."""
    response = client.post("/webhook/booking", json=SAMPLE_PAYLOAD)

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["appointment_id"] == "appt_7a1b9c3e"
    assert data["patient"] == "Maria Delgado"
    assert data["pipeline"]["calendar"]["status"] == "created"
    assert data["pipeline"]["sheets"]["status"] == "logged"
    assert data["pipeline"]["sms"]["status"] == "stubbed"
    assert data["pipeline"]["metrics"]["total_bookings"] == 1
    assert data["pipeline"]["metrics"]["total_value_usd"] == 250.0


@patch("app.main.create_calendar_event", return_value="")
@patch("app.main.log_booking_to_sheet", return_value=None)
@patch("app.main.send_confirmation_sms", return_value={"status": "stubbed"})
@patch("app.main.update_metrics", return_value={"total_bookings": 1, "total_value_usd": 250.0})
def test_booking_not_confirmed_is_ignored(mock_metrics, mock_sms, mock_sheets, mock_calendar):
    """Bookings with status != 'confirmed' are silently skipped."""
    payload = {**SAMPLE_PAYLOAD, "booking": {**SAMPLE_PAYLOAD["booking"], "status": "pending"}}
    response = client.post("/webhook/booking", json=payload)

    assert response.status_code == 200
    assert response.json()["status"] == "ignored"
    mock_calendar.assert_not_called()
    mock_sheets.assert_not_called()
    mock_sms.assert_not_called()


def test_invalid_payload_returns_422():
    """Missing required fields should return HTTP 422 Unprocessable Entity."""
    response = client.post("/webhook/booking", json={"event": "call.completed"})
    assert response.status_code == 422


def test_metrics_endpoint():
    """Metrics endpoint returns a valid structure."""
    response = client.get("/metrics")
    assert response.status_code == 200
    data = response.json()
    assert "total_bookings" in data
    assert "total_value_usd" in data
