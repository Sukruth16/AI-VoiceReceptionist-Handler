"""
Pydantic models that mirror the Trillet booking payload structure.
Every field is typed so FastAPI validates incoming data automatically.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class Agent(BaseModel):
    id: str
    name: str
    practice_id: str


class Call(BaseModel):
    id: str
    direction: str
    from_number: str
    to_number: str
    started_at: datetime
    ended_at: datetime
    duration_seconds: int
    recording_url: Optional[str] = None
    disposition: str


class Caller(BaseModel):
    name: str
    phone: str
    is_new_patient: bool


class Location(BaseModel):
    name: str
    address: str


class Booking(BaseModel):
    status: str
    appointment_id: str
    service: str
    service_code: str
    provider: str
    start_time: datetime
    end_time: datetime
    timezone: str
    location: Location
    estimated_value_usd: float
    notes: Optional[str] = None


class Metadata(BaseModel):
    after_hours: bool
    booking_source: str
    confirmation_sms_sent: bool


class BookingPayload(BaseModel):
    """
    Top-level model for the full Trillet post-call webhook payload.
    FastAPI uses this to validate and parse the incoming JSON body.
    """
    event: str
    event_id: str
    timestamp: datetime
    agent: Agent
    call: Call
    caller: Caller
    booking: Booking
    transcript_summary: Optional[str] = None
    metadata: Metadata
