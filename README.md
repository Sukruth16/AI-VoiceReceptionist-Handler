# AI Voice Receptionist Handler

A FastAPI backend that receives post-call webhooks from the Trillet AI voice platform and automatically processes confirmed appointments — creating Google Calendar events, logging to Google Sheets, sending SMS confirmations, and tracking booking metrics.

---

## What It Does

When a patient calls and books an appointment through the Trillet AI voice agent, Trillet fires a JSON payload to this server. The handler then runs a 4-step pipeline automatically:

```
Trillet Voice Agent (call ends)
        ↓
POST /webhook/booking
        ↓
1. Create Google Calendar event
2. Log row to Google Sheets
3. Send SMS confirmation to patient (stubbed by default)
4. Update running revenue metrics
        ↓
Return success response
```

---

## Project Structure

```
korvo-booking-app/
├── app/
│   ├── main.py                  ← FastAPI app + webhook endpoint
│   ├── models.py                ← Pydantic models for payload validation
│   ├── config.py                ← Environment variable loader
│   └── services/
│       ├── calendar_service.py  ← Google Calendar integration
│       ├── sheets_service.py    ← Google Sheets logger
│       ├── sms_service.py       ← SMS confirmation (Twilio, stubbed by default)
│       └── metrics_service.py   ← Running booking tally
├── tests/
│   └── test_webhook.py          ← Automated tests
├── requirements.txt
├── .env.example                 ← Environment variable template
└── README.md
```

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/webhook/booking` | Main Trillet webhook receiver |
| GET | `/metrics` | View current booking totals |
| GET | `/health` | Server liveness check |
| GET | `/docs` | Auto-generated interactive API docs |

---

## Setup Instructions

Follow these steps exactly to get the project running on your machine.

### Prerequisites

Make sure you have these installed:
- Python 3.10 or higher
- pip
- git

Check your Python version:
```bash
python3 --version
```

---

### Step 1: Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/korvo-booking-app.git
cd korvo-booking-app
```

---

### Step 2: Create a Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
```

You should see `(venv)` appear in your terminal prompt.

---

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

---

### Step 4: Set Up Google Cloud Credentials

You need to enable two Google APIs and download credentials. This is a one-time setup.

**4.1 — Create a Google Cloud Project**
1. Go to [console.cloud.google.com](https://console.cloud.google.com)
2. Click the project dropdown (top left) → **New Project**
3. Name it `korvo-booking` → click **Create**

**4.2 — Enable the APIs**
1. Go to **APIs & Services → Enable APIs and Services**
2. Search for **Google Calendar API** → click **Enable**
3. Go back, search for **Google Sheets API** → click **Enable**

**4.3 — Configure OAuth Consent Screen**
1. Go to **APIs & Services → OAuth consent screen**
2. User Type → select **External** → click **Create**
3. Fill in:
   - App name: `Korvo Booking`
   - User support email: your Gmail address
   - Developer contact email: your Gmail address
4. Click **Save and Continue** through all remaining screens
5. On the **Test users** screen → click **+ Add Users** → add your Gmail → **Save**

**4.4 — Create OAuth Credentials**
1. Go to **APIs & Services → Credentials**
2. Click **+ Create Credentials → OAuth 2.0 Client ID**
3. Application type: **Desktop app**
4. Name: `korvo-booking`
5. Click **Create**
6. Click the **download icon** next to the credential
7. Save the downloaded file as `credentials.json`
8. Move it into the project root folder (same level as `requirements.txt`)

---

### Step 5: Create a Google Sheet

1. Go to [sheets.google.com](https://sheets.google.com)
2. Click **Blank spreadsheet**
3. Name it `Korvo Bookings`
4. Copy the Sheet ID from the URL — it's the long string between `/d/` and `/edit`:
   ```
   https://docs.google.com/spreadsheets/d/THIS_IS_YOUR_SHEET_ID/edit
   ```

---

### Step 6: Configure Environment Variables

Copy the example file and fill in your values:
```bash
cp .env.example .env
```

Open `.env` and update:
```env
GOOGLE_CREDENTIALS_FILE=credentials.json
GOOGLE_CALENDAR_ID=primary
GOOGLE_SHEET_ID=paste_your_sheet_id_here

TWILIO_ACCOUNT_SID=leave_blank_for_now
TWILIO_AUTH_TOKEN=leave_blank_for_now
TWILIO_FROM_NUMBER=leave_blank_for_now

SMS_STUB_MODE=true
METRICS_FILE=metrics.json
```

> **Note:** Leave Twilio fields blank and keep `SMS_STUB_MODE=true` for demo purposes. SMS will be logged to the console instead of actually sending.

---

### Step 7: Run the Server

```bash
uvicorn app.main:app --reload --port 8001
```

You should see:
```
INFO:     Uvicorn running on http://127.0.0.1:8001 (Press CTRL+C to quit)
INFO:     Started reloader process
```

---

### Step 8: Verify It's Running

Open a new terminal tab and run:
```bash
curl http://localhost:8001/health
```

Expected response:
```json
{"status": "ok"}
```

Or open your browser and go to:
```
http://localhost:8001/docs
```
You'll see the interactive API documentation.

---

### Step 9: Authorize Google (First Run Only)

The first time you fire the webhook, a browser window will open asking you to sign in with Google and grant permission to Calendar and Sheets. This only happens once — after approving, a `token.json` file is saved and all future requests are automatic.

---

### Step 10: Test the Webhook

Open a new terminal tab (keep uvicorn running in the first one) and fire a test booking:

```bash
curl -X POST http://localhost:8001/webhook/booking \
  -H "Content-Type: application/json" \
  -d @- << 'EOF'
{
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
    "is_new_patient": true
  },
  "booking": {
    "status": "confirmed",
    "appointment_id": "appt_7a1b9c3e",
    "service": "New patient consultation",
    "service_code": "NP-CONSULT",
    "provider": "Dr. Rob Halverson",
    "start_time": "2026-06-28T15:30:00-06:00",
    "end_time": "2026-06-28T16:00:00-06:00",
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
    "after_hours": true,
    "booking_source": "ai_agent",
    "confirmation_sms_sent": false
  }
}
EOF
```

**Expected response:**
```json
{
  "status": "success",
  "appointment_id": "appt_7a1b9c3e",
  "patient": "Maria Delgado",
  "pipeline": {
    "calendar": {"status": "created", "link": "https://www.google.com/calendar/event?eid=..."},
    "sheets":   {"status": "logged"},
    "sms":      {"status": "stubbed", "to": "+13855550142", "body": "Hi Maria Delgado..."},
    "metrics":  {"status": "updated", "total_bookings": 1, "total_value_usd": 250.0}
  }
}
```

After running: check your **Google Calendar** for the new event and your **Google Sheet** for the logged row.

---

### Step 11: Run the Automated Tests

```bash
pytest tests/ -v
```

Expected output:
```
tests/test_webhook.py::test_health_check                     PASSED
tests/test_webhook.py::test_booking_webhook_success          PASSED
tests/test_webhook.py::test_booking_not_confirmed_is_ignored PASSED
tests/test_webhook.py::test_invalid_payload_returns_422      PASSED
tests/test_webhook.py::test_metrics_endpoint                 PASSED

5 passed in 0.5s
```

---

### Step 12: View Metrics

Open in your browser:
```
http://localhost:8001/metrics
```

Example response after a few bookings:
```json
{
  "total_bookings": 3,
  "total_value_usd": 850.0,
  "last_updated": "2026-06-22T14:20:00Z",
  "bookings": [...]
}
```

---

## Connecting to Trillet (Production)

To have Trillet fire real webhooks at this server:

1. Install ngrok: `brew install ngrok`
2. Sign up at [ngrok.com](https://ngrok.com) and run: `ngrok config add-authtoken YOUR_TOKEN`
3. Start ngrok: `ngrok http 8001`
4. Copy the public URL (e.g., `https://abc123.ngrok-free.app`)
5. In your Trillet Call Flow settings, set the post-call webhook URL to:
   ```
   https://abc123.ngrok-free.app/webhook/booking
   ```

Now every completed Trillet call will automatically trigger your pipeline.

---

## Enabling Real SMS (Optional)

1. Create a free account at [twilio.com](https://twilio.com)
2. Get a phone number
3. Copy your Account SID, Auth Token, and phone number into `.env`
4. Set `SMS_STUB_MODE=false` in `.env`
5. Restart the server

---

## Tech Stack

| Technology | Purpose |
|---|---|
| FastAPI | Web framework + webhook endpoint |
| Pydantic | Payload validation and type safety |
| Google Calendar API | Appointment scheduling |
| Google Sheets API | Booking log and records |
| Twilio | SMS confirmation (stubbed by default) |
| uvicorn | ASGI server |
| pytest | Automated testing |
| ngrok | Local tunnel for Trillet integration |

---

## Important Notes

- Never commit `.env` or `credentials.json` to GitHub — they contain your secrets
- `token.json` and `token_sheets.json` are auto-generated on first Google auth — also excluded from git
- `metrics.json` is runtime-generated — also excluded from git
- All of the above are listed in `.gitignore`
