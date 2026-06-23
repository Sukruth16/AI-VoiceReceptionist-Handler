"""
Centralised settings — loaded once from the .env file.
Import `settings` anywhere in the app to access config values.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Google API
    google_credentials_file: str = "credentials.json"
    google_calendar_id: str = "primary"
    google_sheet_id: str = ""

    # Twilio (SMS)
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_from_number: str = ""

    # App behaviour
    sms_stub_mode: bool = True          # True = log instead of sending real SMS
    metrics_file: str = "metrics.json"  # Path to running tally file

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
