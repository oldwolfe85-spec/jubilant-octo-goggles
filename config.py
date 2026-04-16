import os
from dotenv import load_dotenv
load_dotenv()

ADMIN_USER = os.getenv("ADMIN_USER", "admin")
ADMIN_PASS = os.getenv("ADMIN_PASS", "changeme")
TWILIO_SID = os.getenv("TWILIO_SID", "")
TWILIO_AUTH = os.getenv("TWILIO_AUTH", "")
TWILIO_WHATSAPP_FROM = os.getenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")
SECRET_KEY = os.getenv("SECRET_KEY", "devsecret123")
RADAR_INTERVAL = int(os.getenv("RADAR_CHECK_INTERVAL_MINUTES", "10"))
OFFICIAL_SITE_URL = os.getenv("OFFICIAL_SITE_URL", "https://baytAlwatanOnline.com")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./beit_watan.db")
ADMIN_PHONE = os.getenv("ADMIN_PHONE", "")

MT103_RULES = {
    "bank_swift": "NBEGEGCX",
    "currency": "USD",
    "details_keyword": "BAYT AL WATAN",
    "iban_prefix": "EG",
    "iban_length": 29,
    "amount_min": 5000,
}
