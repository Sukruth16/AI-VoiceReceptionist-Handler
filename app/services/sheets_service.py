"""
Google Sheets Service
----------------------
Appends one row per confirmed booking to a designated Google Sheet.

Sheet columns (auto-created on first write if header row is missing):
  Timestamp | Appointment ID | Patient | Phone | Service | Provider |
  Location | Start Time | Duration (min) | Value (USD) | New Patient |
  Call ID | Booking Source | Calendar Link
"""

import logging
from datetime import timezone
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from pathlib import Path

from app.models import BookingPayload
from app.config import settings

logger = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
TOKEN_FILE = "token_sheets.json"

HEADERS = [
    "Timestamp",
    "Appointment ID",
    "Patient Name",
    "Patient Phone",
    "Service",
    "Service Code",
    "Provider",
    "Location",
    "Start Time",
    "End Time",
    "Duration (min)",
    "Value (USD)",
    "New Patient",
    "After Hours",
    "Call ID",
    "Booking Source",
    "Calendar Link",
    "Notes",
]


def _get_sheets_service():
    """Authenticate and return a Google Sheets service client."""
    creds = None

    if Path(TOKEN_FILE).exists():
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                settings.google_credentials_file, SCOPES
            )
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())

    return build("sheets", "v4", credentials=creds)


def _ensure_header_row(service, sheet_id: str) -> None:
    """Write the header row if the sheet is empty."""
    result = (
        service.spreadsheets()
        .values()
        .get(spreadsheetId=sheet_id, range="Sheet1!A1:A1")
        .execute()
    )
    if not result.get("values"):
        service.spreadsheets().values().update(
            spreadsheetId=sheet_id,
            range="Sheet1!A1",
            valueInputOption="RAW",
            body={"values": [HEADERS]},
        ).execute()
        logger.info("Header row written to Google Sheet.")


def log_booking_to_sheet(payload: BookingPayload, calendar_link: str = "") -> None:
    """Append one booking row to the Google Sheet."""
    booking = payload.booking
    caller = payload.caller
    call = payload.call

    # Duration in minutes
    duration_min = round(
        (booking.end_time - booking.start_time).total_seconds() / 60
    )

    row = [
        payload.timestamp.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        booking.appointment_id,
        caller.name,
        caller.phone,
        booking.service,
        booking.service_code,
        booking.provider,
        booking.location.address,
        booking.start_time.isoformat(),
        booking.end_time.isoformat(),
        duration_min,
        booking.estimated_value_usd,
        "Yes" if caller.is_new_patient else "No",
        "Yes" if payload.metadata.after_hours else "No",
        call.id,
        payload.metadata.booking_source,
        calendar_link,
        booking.notes or "",
    ]

    try:
        service = _get_sheets_service()
        _ensure_header_row(service, settings.google_sheet_id)
        service.spreadsheets().values().append(
            spreadsheetId=settings.google_sheet_id,
            range="Sheet1!A1",
            valueInputOption="USER_ENTERED",
            insertDataOption="INSERT_ROWS",
            body={"values": [row]},
        ).execute()
        logger.info(f"Booking {booking.appointment_id} logged to Google Sheet.")
    except HttpError as e:
        logger.error(f"Google Sheets API error: {e}")
        raise
